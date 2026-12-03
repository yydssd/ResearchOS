"""The fetch layer exists so a verified work can be read, and so that "we could
not read it" stays a typed outcome instead of an empty memo section."""

import hashlib

import httpx
import pytest

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceType, SourceVersion
from research_os.sources.fetch import (
    _cache_name,
    arxiv_html_url,
    PdfFetchError,
    fetch_html,
    fetch_pdf,
    pdf_url_for,
)


def _version(arxiv_id: str = "2409.19479", url: str | None = None) -> SourceVersion:
    return SourceVersion(
        work_id="w1", source_type=SourceType.PDF, title="A paper", arxiv_id=arxiv_id, url=url
    )


def _pdf_bytes(text: str = "Our method achieves 39.18 dB PSNR on SIDD.") -> bytes:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


class _Clock:
    """A clock the test moves by hand, so a 20 s stall costs no wall time."""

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


def test_arxiv_id_maps_to_its_pdf_url():
    assert pdf_url_for(_version()) == "https://arxiv.org/pdf/2409.19479"


def test_a_version_label_reaches_both_readable_routes():
    """The bare route serves whatever is latest. A v3 row that downloads the
    latest text is only right by accident, and a v1 row never is."""
    version = SourceVersion(
        work_id="w1", source_type=SourceType.PDF, title="A paper",
        arxiv_id="2409.19479", version="3",
    )
    assert pdf_url_for(version) == "https://arxiv.org/pdf/2409.19479v3"
    assert arxiv_html_url(version) == "https://arxiv.org/html/2409.19479v3"


def test_a_version_with_no_pdf_route_reports_none():
    """A DOI landing page is not a PDF. Returning a URL here would make the
    caller believe it can read the work."""
    assert pdf_url_for(SourceVersion(work_id="w", source_type=SourceType.WEB, title="t")) is None


def test_the_provider_pdf_url_wins_over_doi_guessing():
    """A publisher DOI is unreadable by us, but OpenAlex may know a repository
    PDF for it. Preferring the given address is what turns 18/33 into more."""
    version = SourceVersion(
        work_id="w",
        source_type=SourceType.WEB,
        title="t",
        doi="10.1109/cvpr52688.2022.00239",
        pdf_url="https://repository.example/paper.pdf",
    )
    assert pdf_url_for(version) == "https://repository.example/paper.pdf"


def test_an_arxiv_doi_is_a_readable_route():
    """OpenAlex reports arXiv preprints as DOI 10.48550/arXiv.<id>. When the arXiv
    provider times out, those rows are the only readable ids left (measured:
    6 of 36 verified rows, whole run unreadable before this)."""
    version = SourceVersion(
        work_id="w", source_type=SourceType.WEB, title="t", doi="10.48550/arXiv.2306.13090"
    )
    assert pdf_url_for(version) == "https://arxiv.org/pdf/2306.13090"
    # A publisher DOI stays unreadable — the point is not "any DOI works".
    publisher = SourceVersion(
        work_id="w2", source_type=SourceType.WEB, title="t", doi="10.1109/cvpr52688.2022.00239"
    )
    assert pdf_url_for(publisher) is None


def test_fetch_writes_the_file_and_returns_the_digest(tmp_path):
    payload = _pdf_bytes()
    out = fetch_pdf(
        _version(), tmp_path, client=_client(lambda r: httpx.Response(200, content=payload))
    )
    assert out.path.read_bytes() == payload
    assert out.sha256 == hashlib.sha256(payload).hexdigest()
    assert out.size_bytes == len(payload)


def test_second_fetch_reuses_the_cache_without_touching_the_network(tmp_path):
    """If the cache is not observable from outside, it is decoration."""
    payload = _pdf_bytes()
    # Bind one version: a second `_version()` mints a new id, which is a different
    # cache key — a miss, and a test that would pass only by accident.
    version = _version()
    first = fetch_pdf(version, tmp_path, client=_client(lambda r: httpx.Response(200, content=payload)))

    def no_network(request):
        raise AssertionError(f"network hit for a cached file: {request.url}")

    second = fetch_pdf(version, tmp_path, client=_client(no_network))
    assert second.sha256 == first.sha256


def test_a_404_is_source_unavailable_not_network_error(tmp_path):
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(_version("0000.00000"), tmp_path, client=_client(lambda r: httpx.Response(404)))
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE


def test_html_instead_of_pdf_is_rejected(tmp_path):
    """arXiv answers some ids with an HTML landing page. Saving it as a `.pdf`
    makes the loader fail later with a parse error, blaming the wrong stage."""
    body = b"<!doctype html><html><body>not a paper</body></html>"
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(_version(), tmp_path, client=_client(lambda r: httpx.Response(200, content=body)))
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE


def test_an_oversized_body_is_rejected_and_leaves_nothing_behind(tmp_path):
    payload = b"%PDF" + b"0" * 4_000
    version = _version()  # bind it: every `_version()` call mints a fresh id
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(
            version,
            tmp_path,
            client=_client(lambda r: httpx.Response(200, content=payload)),
            max_bytes=1_000,
        )
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE
    # Nothing may be left behind: a `.pdf` the cache would reuse, or a `.part`
    # that the next run would never clean up. The body is streamed now, so part
    # of it does reach the `.part` file before the cap is noticed — deleting it
    # is what this asserts.
    assert list(tmp_path.iterdir()) == []


def test_a_stalled_transfer_gives_up_on_the_rate_floor(tmp_path):
    """The hole this closes: httpx's `timeout` is per-operation, so a trickle that
    keeps arriving never trips it. 1 KB every 5 s is 0.2 KB/s — measured 16 KB/s
    on this machine, so this is a link that has stopped making progress."""
    clock = _Clock()
    chunks = [b"%PDF" + b"0" * 1_000] + [b"0" * 1_024] * 8
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(
            _version("2409.19480"),
            tmp_path,
            client=_streaming_client(clock, chunks, 5.0),
            max_seconds=10_000,  # far beyond reach: only the rate guard can stop it
            clock=clock,  # min_rate left at its default, so the constant is covered too
        )
    assert info.value.failure_type == FailureType.NETWORK_ERROR
    assert "B/s" in str(info.value)
    assert list(tmp_path.iterdir()) == []


def test_a_slow_but_steady_transfer_is_not_aborted(tmp_path):
    """16 KB/s is what this machine actually gets. Slow is not stalled, and a
    guard tight enough to reject it would reject the only paper the ninth run
    managed to read (5 520 551 bytes, ~353 s at that rate)."""
    clock = _Clock()
    payload = b"%PDF" + b"0" * 400_000
    chunks = [payload[:4]] + [payload[4:][i : i + 4_096] for i in range(0, len(payload) - 4, 4_096)]
    out = fetch_pdf(
        _version("2409.19481"),
        tmp_path,
        # The declared length is real here: an ETA that killed an achievable
        # download would be worse than the wait it saves.
        client=_streaming_client(clock, chunks, 0.25, content_length=len(payload)),
        max_seconds=10_000,
        min_rate=5_000,
        clock=clock,
    )
    assert out.size_bytes == len(payload)
    assert out.path.read_bytes() == payload


def test_a_file_that_cannot_finish_within_the_budget_fails_early(tmp_path):
    """40 MB and 900 s cannot both hold at 16-21 KB/s: 40 MB is ~32 minutes. Waiting
    the full budget to discover that is the waste this removes - at the first full
    rate window the projection already says the budget cannot cover the rest."""
    clock = _Clock()
    chunks = [b"%PDF" + b"0" * 4_092] + [b"0" * 4_096] * 120
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(
            _version("2409.19486"),
            tmp_path,
            # 4 KB every 0.2 s = 20 KB/s; 50 MB needs ~2500 s.
            client=_streaming_client(clock, chunks, 0.2, content_length=50_000_000),
            clock=clock,
        )
    assert info.value.failure_type == FailureType.NETWORK_ERROR
    assert "would need" in str(info.value)
    # It gives up on the first window (20 s of fake time), not at 900 s.
    assert clock.now < 60
    assert list(tmp_path.iterdir()) == []


def test_a_transfer_that_never_ends_is_stopped_by_the_total_budget(tmp_path):
    """The rate floor catches a stalled link; this catches one that keeps trickling
    forever at a rate just above the floor."""
    clock = _Clock()
    chunks = [b"%PDF" + b"0" * 1_000] * 10
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(
            _version("2409.19482"),
            tmp_path,
            client=_streaming_client(clock, chunks, 0.5),
            max_seconds=2.0,
            min_rate=1,  # out of the way: only the total budget can stop it
            clock=clock,
        )
    assert info.value.failure_type == FailureType.NETWORK_ERROR
    assert "gave up after" in str(info.value)
    assert list(tmp_path.iterdir()) == []


def test_an_unreachable_host_falls_back_to_the_other_arxiv_hostname(tmp_path):
    """Measured 16.75 s on a cold handshake, and two live runs lost the whole arXiv
    leg to TLS timeouts. A second hostname is a second way in, not a faster one -
    both answered `Server: Google Frontend` at 18-20 KB/s."""
    payload = _pdf_bytes()
    seen: list[str] = []

    def handler(request):
        seen.append(request.url.host)
        if request.url.host == "arxiv.org":
            raise httpx.ConnectError("handshake timed out", request=request)
        return httpx.Response(200, content=payload)

    out = fetch_pdf(_version("2409.19484"), tmp_path, client=_client(handler))
    assert seen == ["arxiv.org", "export.arxiv.org"]
    assert out.url == "https://export.arxiv.org/pdf/2409.19484"
    # The cache key stays the canonical address, so a later call that starts from
    # arxiv.org finds the file instead of downloading it again.
    assert (tmp_path / _cache_name("https://arxiv.org/pdf/2409.19484")).exists()


def test_a_stalled_transfer_is_not_retried_on_the_other_host(tmp_path):
    """Failover is for a connection that never delivered a byte. A transfer that
    stalled halfway would only download the same bytes twice."""
    clock = _Clock()
    chunks = [b"%PDF" + b"0" * 1_000] + [b"0" * 1_024] * 8
    calls: list[str] = []

    def handler(request):
        calls.append(request.url.host)
        return httpx.Response(200, stream=_TimedStream(chunks, clock, 5.0))

    with pytest.raises(PdfFetchError):
        fetch_pdf(
            _version("2409.19485"),
            tmp_path,
            client=_client(handler),
            max_seconds=10_000,
            clock=clock,
        )
    assert calls == ["arxiv.org"]


def test_a_cache_hit_does_not_touch_the_clock(tmp_path):
    """A hit must stay a file existence check; running the guards on it would make
    a cached read depend on how long ago the file was written."""
    payload = _pdf_bytes()
    version = _version("2409.19483")
    fetch_pdf(version, tmp_path, client=_client(lambda r: httpx.Response(200, content=payload)))
    clock = _Clock()
    hit = fetch_pdf(
        version, tmp_path, client=_client(lambda r: httpx.Response(200, content=payload)), clock=clock
    )
    assert hit.size_bytes == len(payload)
    assert clock.calls == 0


def test_two_rows_for_one_pdf_share_one_cache_file(tmp_path):
    """Every run registers fresh rows for the same paper. Keying the file on the
    row downloaded the same 30 MB again on each rerun (measured in Task 6)."""
    payload = _pdf_bytes()
    calls: list[str] = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, content=payload)

    first = fetch_pdf(_version(), tmp_path, client=_client(handler))
    # Same arXiv id, different row (as a second run would create).
    second = fetch_pdf(_version(), tmp_path, client=_client(handler))
    assert first.path == second.path
    assert len(calls) == 1


def test_a_transport_error_is_a_network_error(tmp_path):
    def boom(request):
        raise httpx.ConnectError("offline", request=request)

    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(_version(), tmp_path, client=_client(boom))
    assert info.value.failure_type == FailureType.NETWORK_ERROR


def test_html_preview_has_its_own_cache_and_skips_the_pdf_magic_check(tmp_path):
    """A preview must never collide with a PDF cache entry, and HTML has no %PDF
    magic to check — only its own name space."""
    html = b"<html><body><h1>Method</h1><p>Our method achieves 39.18 dB.</p></body></html>"
    out = fetch_html(
        _version("2409.19487"), tmp_path, client=_client(lambda r: httpx.Response(200, content=html))
    )
    assert out.path.name.startswith("v1h-") and out.path.suffix == ".html"
    assert out.path.read_bytes() == html

    calls: list[str] = []

    def no_network(request):
        calls.append(str(request.url))
        raise AssertionError(f"network hit for a cached preview: {request.url}")

    fetch_html(_version("2409.19487"), tmp_path, client=_client(no_network))
    assert calls == []


def test_the_html_address_is_found_through_a_pdf_url_too():
    """The papers most worth previewing are the ones whose PDF we already know is
    readable — and those often have no `arxiv_id`, only a publisher DOI plus a
    `pdf_url` pointing at arXiv (LeRF 2020 is exactly this shape)."""
    version = SourceVersion(
        work_id="w",
        source_type=SourceType.CONFERENCE,
        title="LeRF",
        doi="10.1007/978-3-030-58595-2_30",
        pdf_url="https://arxiv.org/pdf/2003.06792",
    )
    assert arxiv_html_url(version) == "https://arxiv.org/html/2003.06792"


def test_a_version_without_an_arxiv_id_has_no_html_preview(tmp_path):
    version = SourceVersion(
        work_id="w", source_type=SourceType.WEB, title="t", doi="10.1109/cvpr52688.2022.00239"
    )
    with pytest.raises(PdfFetchError) as info:
        fetch_html(version, tmp_path)
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE


def test_a_missing_html_version_is_source_unavailable(tmp_path):
    """Not every paper has an HTML version; that is a fact about the paper, not a
    network failure, and the caller falls back to the PDF either way."""
    with pytest.raises(PdfFetchError) as info:
        fetch_html(
            _version("2409.19488"), tmp_path, client=_client(lambda r: httpx.Response(404))
        )
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE


def test_html_falls_back_to_the_alternate_host_only_when_no_byte_arrived(tmp_path):
    """`export.arxiv.org/html/<id>` serves byte-identical HTML (measured on a real
    paper), so a hostname that delivered nothing can be swapped. The cache key
    stays canonical, so the file fetched through the alternate is a hit later."""
    calls: list[str] = []

    def handler(request):
        calls.append(str(request.url))
        if "export.arxiv.org" in str(request.url):
            return httpx.Response(
                200, content=b"<html><body><h2>Method</h2><p>x</p></body></html>"
            )
        raise httpx.ConnectError("no route to host")

    out = fetch_html(_version("2409.19487"), tmp_path, client=_client(handler))
    assert any("export.arxiv.org" in c for c in calls), "never tried the alternate host"
    assert out.url == "https://export.arxiv.org/html/2409.19487"

    def only_if_missing(request):
        raise AssertionError(f"cache miss for a preview already on disk: {request.url}")

    same = fetch_html(_version("2409.19487"), tmp_path, client=_client(only_if_missing))
    assert same.path == out.path and same.size_bytes == out.size_bytes


def test_the_cache_name_carries_a_format_version():
    """Changing the key format once made every existing file unreachable with no
    signal at all. A version prefix makes that invalidation explicit."""
    name = _cache_name("https://arxiv.org/pdf/2501.12981")
    assert name.startswith("v1-")
    assert name.endswith(".pdf")

    import research_os.sources.fetch as fetch_module

    original = fetch_module._CACHE_VERSION
    try:
        fetch_module._CACHE_VERSION = "v2"
        assert _cache_name("https://arxiv.org/pdf/2501.12981") != name
    finally:
        fetch_module._CACHE_VERSION = original
