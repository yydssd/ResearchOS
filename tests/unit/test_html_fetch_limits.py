"""Boundary cases for the HTML preview fetch layer.

`fetch_html()` reuses the PDF streaming downloader, so the byte cap, the
total-time budget and the rolling rate floor all apply to HTML too; what it does
NOT inherit is the `%PDF` signature check (`magic=None`). The cases here pin
down those shared guards and the deliberately absent content check, plus the
address-keyed HTML cache.
"""

from __future__ import annotations

import httpx
import pytest

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceType, SourceVersion
from research_os.sources.fetch import PdfFetchError, _preview_name, fetch_html


def _version(arxiv_id: str = "2409.19479", url: str | None = None) -> SourceVersion:
    return SourceVersion(
        work_id="w1", source_type=SourceType.PDF, title="A paper", arxiv_id=arxiv_id, url=url
    )


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


class _Clock:
    """A clock the test moves by hand, so a 900 s stall costs no wall time."""

    def __init__(self):
        self.now = 0.0
        self.calls = 0

    def __call__(self) -> float:
        self.calls += 1
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class _TimedStream(httpx.SyncByteStream):
    """Yields chunks and advances the clock between them."""

    def __init__(self, chunks: list[bytes], clock: _Clock, seconds_per_chunk: float):
        self._chunks = chunks
        self._clock = clock
        self._seconds = seconds_per_chunk

    def __iter__(self):
        for chunk in self._chunks:
            yield chunk
            self._clock.advance(self._seconds)


def _streaming_client(
    clock: _Clock, chunks: list[bytes], seconds_per_chunk: float, content_length: int | None = None
) -> httpx.Client:
    def handler(request):
        headers = {"content-length": str(content_length)} if content_length is not None else {}
        return httpx.Response(
            200, headers=headers, stream=_TimedStream(chunks, clock, seconds_per_chunk)
        )

    return _client(handler)


def test_default_total_budget_stops_a_trickling_html_download(tmp_path):
    """The 900 s `MAX_SECONDS` backstop must reach the HTML path even when the
    caller does not pass `max_seconds`.

    Regression guarded: if the total-time check were dropped (or wired only into
    `fetch_pdf`), an HTML preview that trickled forever at a usable rate would
    hang the run instead of raising a typed failure. The rate floor must not
    fire first: each 20 s window carries ~120 KB (~6 KB/s, above the 5 000 B/s
    floor), and no `Content-Length` is sent, so the early ETA projection has
    nothing to extrapolate from.
    """
    clock = _Clock()
    # 120 KB every 20 s = 6 KB/s: slow enough to run past 900 s, fast enough to
    # stay above the rate floor in every window. The clock advances after a chunk
    # is yielded, so the Nth chunk is read at 20*(N-1) s; 48 chunks push the
    # budget past its 900 s boundary (`>`), not merely onto it.
    chunks = [b"<html>" + b"0" * 120_000] * 48
    with pytest.raises(PdfFetchError) as info:
        fetch_html(
            _version("2409.19491"),
            tmp_path,
            client=_streaming_client(clock, chunks, 20.0),
            clock=clock,
        )
    assert info.value.failure_type is FailureType.NETWORK_ERROR
    assert "gave up after" in str(info.value)
    assert info.value.bytes_read > 0
    # A failed download leaves neither the target nor a `.part` behind.
    expected = tmp_path / _preview_name("https://arxiv.org/html/2409.19491")
    assert not expected.exists()
    assert not expected.with_suffix(".part").exists()
    assert list(tmp_path.iterdir()) == []


def test_html_over_the_byte_cap_is_source_unavailable_and_leaves_nothing(tmp_path):
    """The 40 MB `max_bytes` cap is a document fact, not a link failure: an HTML
    body past the ceiling reports `SOURCE_UNAVAILABLE` with bytes already read.

    Regression guarded: if the cap were skipped on the HTML path, an oversized
    preview would be buffered/written until memory or disk ran out, and the
    failure would no longer be typed. The partial file must be cleaned up.
    """
    body = b"<html>" + b"0" * 4_000
    with pytest.raises(PdfFetchError) as info:
        fetch_html(
            _version("2409.19492"),
            tmp_path,
            client=_client(lambda r: httpx.Response(200, content=body)),
            max_bytes=1_000,
        )
    assert info.value.failure_type is FailureType.SOURCE_UNAVAILABLE
    # The body had started arriving before the cap was noticed.
    assert info.value.bytes_read > 0
    expected = tmp_path / _preview_name("https://arxiv.org/html/2409.19492")
    assert not expected.exists()
    assert not expected.with_suffix(".part").exists()
    assert list(tmp_path.iterdir()) == []


def test_html_trickling_below_the_rate_floor_is_a_network_error(tmp_path):
    """A link that has stopped making progress must abort the HTML download the
    same way it aborts a PDF. `min_rate` is left at its default constant on
    purpose: the case guards the default floor itself, not an override the test
    chose.

    Regression guarded: without the rolling-window rate check, a trickle that
    never pauses long enough to trip httpx's per-operation read timeout would
    hold the run open for the whole budget. `max_seconds` is pushed far out so
    only the rate floor can stop this stream.
    """
    clock = _Clock()
    chunks = [b"<html>" + b"0" * 1_000] + [b"0" * 1_024] * 8
    with pytest.raises(PdfFetchError) as info:
        fetch_html(
            _version("2409.19493"),
            tmp_path,
            client=_streaming_client(clock, chunks, 5.0),
            max_seconds=10_000,  # out of reach: only the rate guard can stop it
            clock=clock,
        )
    assert info.value.failure_type is FailureType.NETWORK_ERROR
    assert "B/s" in str(info.value)
    assert list(tmp_path.iterdir()) == []


def test_html_fetch_accepts_an_arxiv_landing_page_body(tmp_path):
    """`fetch_html` does not judge whether the body is the full text.

    The PDF path rejects an HTML landing page with a `%PDF` magic check; the
    HTML path passes `magic=None` by design, so an arXiv abstract-page body is
    still written to the preview cache. Deciding that the page yielded no paper
    belongs downstream to `_preview`: if no page can be extracted it is silently
    skipped (see `tests/integration/test_preview_semantics.py`). Re-checking the
    format here would duplicate that judgment at the wrong stage.
    """
    landing = (
        b"<html><head><title>arXiv:2409.19494 Abstract</title></head>"
        b"<body><h1>2409.19494</h1><p>Abstract of the paper.</p></body></html>"
    )
    out = fetch_html(
        _version("2409.19494"), tmp_path, client=_client(lambda r: httpx.Response(200, content=landing))
    )
    assert out.path.read_bytes() == landing


def test_html_fetch_accepts_a_non_html_body_without_magic_check(tmp_path):
    """A binary body (here a PDF-shaped byte string) must land on disk untouched.

    Regression guarded: re-introducing a signature check on the HTML path would
    reject preprints whose served bytes are anything other than markup; the
    format check is intentionally absent because HTML has no fixed magic, and
    the downstream preview handles an unparseable body as an empty preview.
    """
    binary = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\n" + b"\x00\x01\x02\xff" * 100
    out = fetch_html(
        _version("2409.19495"), tmp_path, client=_client(lambda r: httpx.Response(200, content=binary))
    )
    assert out.path.read_bytes() == binary


def test_two_rows_for_one_html_share_one_cache_file(tmp_path):
    """The HTML cache is keyed by address, not by the source-version row.

    Every run registers fresh `SourceVersion` rows for the same paper; two rows
    with the same `arxiv_id` but different `id` must resolve to the same preview
    file, and the second call must make no request at all. Regression guarded:
    keying the file on the row would re-download the same HTML on every rerun.
    """
    html = b"<html><body><h1>Method</h1><p>Our method achieves 39.18 dB.</p></body></html>"
    calls: list[str] = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, content=html)

    first = fetch_html(_version("2409.19496"), tmp_path, client=_client(handler))
    # Same arXiv id, a different row id, as a second run would create.
    second = fetch_html(_version("2409.19496"), tmp_path, client=_client(handler))
    assert first.path == second.path
    assert len(calls) == 1


def test_http_500_html_is_source_unavailable_and_leaves_nothing(tmp_path):
    """A 500 from the preview address is a source fact, not a network error: the
    server answered, it just would not serve the body.

    Regression guarded: if non-200 statuses were mapped to `NETWORK_ERROR`, the
    caller would retry a server-side failure as if it were a flaky link. No
    target file or `.part` may survive the failed attempt.
    """
    with pytest.raises(PdfFetchError) as info:
        fetch_html(
            _version("2409.19497"), tmp_path, client=_client(lambda r: httpx.Response(500))
        )
    assert info.value.failure_type is FailureType.SOURCE_UNAVAILABLE
    assert list(tmp_path.iterdir()) == []
