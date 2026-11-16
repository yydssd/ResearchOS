"""The fetch layer exists so a verified work can be read, and so that "we could
not read it" stays a typed outcome instead of an empty memo section."""

import hashlib

import httpx
import pytest

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceType, SourceVersion
from research_os.sources.fetch import _cache_name, PdfFetchError, fetch_pdf, pdf_url_for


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


def test_arxiv_id_maps_to_its_pdf_url():
    assert pdf_url_for(_version()) == "https://arxiv.org/pdf/2409.19479"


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


def test_an_oversized_body_is_rejected_before_it_is_written(tmp_path):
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
    # that the next run would never clean up.
    assert list(tmp_path.iterdir()) == []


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
