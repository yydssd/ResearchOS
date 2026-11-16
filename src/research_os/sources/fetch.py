"""Fetch the full text of a discovered work (plan §14, §31 Week 2).

Only a source we can address by identifier is fetched: a provider-supplied
`pdf_url`, an arXiv id, or an explicit `.pdf` URL. Anything else returns None.
That `None` is the point — a DOI landing page is not a document, and pretending
otherwise would put a web page into the evidence chain.

Failures are typed, never swallowed: "we could not read this paper" and "we
read it and found nothing" must not look the same to the caller.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 1, D3/D4),
extended by docs/superpowers/plans/2026-11-16-hd020-live-fidelity.md (Task 1/3).
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

import httpx

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceVersion

CACHE_DIRNAME = "pdfs"
DEFAULT_CACHE = Path("data") / CACHE_DIRNAME
MAX_BYTES = 40_000_000
TIMEOUT = 30.0
_PDF_MAGIC = b"%PDF"
# arXiv registers its preprints under this DOI prefix. OpenAlex returns them in
# that form, so a run whose arXiv provider is down still holds readable ids (see
# `docs/evaluation/2026-11-16-p2-live-run.md` §7: 6 of 36 verified rows were
# `10.48550/arxiv.<id>` and the whole run ended unreadable without this).
_ARXIV_DOI_PREFIX = "10.48550/arxiv."
# Cache key format. Changing the key silently invalidated every existing file
# once (the old `sv_*.pdf` names were simply never looked at again); a version
# prefix makes that invalidation explicit, the way OxyMake tags its cache keys.
_CACHE_VERSION = "v1"


@dataclass(frozen=True)
class PdfFetched:
    """One readable PDF: where it is, what it is, and how to re-check it."""

    source_version_id: str
    url: str
    path: Path
    sha256: str
    size_bytes: int


class PdfFetchError(Exception):
    """A fetch that failed for a nameable reason (`failure_type`)."""

    def __init__(self, failure_type: FailureType, message: str) -> None:
        super().__init__(message)
        self.failure_type = failure_type


def _arxiv_id_from_doi(doi: str | None) -> str | None:
    """`10.48550/arXiv.2306.13090` -> `2306.13090`.

    A provider that reports the DOI is reporting the same preprint the arXiv
    provider would; refusing it would say "we cannot read this" about a paper
    whose id we are holding.
    """
    if not doi:
        return None
    lowered = doi.strip().lower()
    if not lowered.startswith(_ARXIV_DOI_PREFIX):
        return None
    return doi.strip()[len(_ARXIV_DOI_PREFIX) :] or None


def pdf_url_for(version: SourceVersion) -> str | None:
    """The one address we know how to read (D3).

    `arxiv_id` wins over `url` because the record's `url` may point at an
    abstract page while the id never does; an arXiv DOI is accepted as the same
    id spelled differently. A DOI landing page returns None: we would rather
    report "cannot read" than scrape a publisher's HTML.
    """
    if version.pdf_url:
        return version.pdf_url
    arxiv_id = version.arxiv_id or _arxiv_id_from_doi(version.doi)
    if arxiv_id:
        return f"https://arxiv.org/pdf/{arxiv_id}"
    if version.url and version.url.lower().endswith(".pdf"):
        return version.url
    return None


def _digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def _cache_name(url: str) -> str:
    """Cache by address, not by row.

    Every run registers fresh `SourceVersion` rows for the same paper, so keying
    the file on `version.id` re-downloaded the same 30 MB PDF on each rerun
    (measured in Task 6: two identical 30425655-byte files for arXiv 2501.12981).
    The address is what identifies the document; the row is only who pointed at
    it. Hashing keeps the name path-safe for any URL.
    """
    return f"{_CACHE_VERSION}-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:16]}.pdf"


def fetch_pdf(
    version: SourceVersion,
    cache_dir: Path | str = DEFAULT_CACHE,
    client: httpx.Client | None = None,
    max_bytes: int = MAX_BYTES,
    timeout: float = TIMEOUT,
) -> PdfFetched:
    """Fetch a version's PDF into `cache_dir`, keyed by its PDF URL (D4).

    A cache hit is decided by the file existing on disk, so a second call - of
    this version or of another row pointing at the same PDF - makes no request
    at all. Every failure raises `PdfFetchError` carrying the type the caller
    must persist; nothing here is silently skipped.
    """
    url = pdf_url_for(version)
    if url is None:
        raise PdfFetchError(
            FailureType.SOURCE_UNAVAILABLE,
            f"{version.id}: no addressable PDF (doi={version.doi}, url={version.url})",
        )
    destination = Path(cache_dir) / _cache_name(url)
    if destination.exists() and destination.stat().st_size > 0:
        return PdfFetched(
            source_version_id=version.id,
            url=url,
            path=destination,
            sha256=_digest(destination),
            size_bytes=destination.stat().st_size,
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    owned = client is None
    session = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        try:
            response = session.get(url)
        except httpx.HTTPError as exc:
            raise PdfFetchError(FailureType.NETWORK_ERROR, f"{version.id}: {exc}") from exc
        if response.status_code != 200:
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE, f"{version.id}: HTTP {response.status_code}"
            )
        body = response.content
        if len(body) > max_bytes:
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE,
                f"{version.id}: {len(body)} bytes over the {max_bytes} cap",
            )
        if not body.startswith(_PDF_MAGIC):
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE, f"{version.id}: body is not a PDF"
            )
        # Write beside the target and rename, so an interrupted download never
        # leaves a truncated `.pdf` that the cache would happily reuse.
        partial = destination.with_suffix(".part")
        partial.write_bytes(body)
        os.replace(partial, destination)
        return PdfFetched(
            source_version_id=version.id,
            url=url,
            path=destination,
            sha256=hashlib.sha256(body).hexdigest(),
            size_bytes=len(body),
        )
    finally:
        if owned:
            session.close()
