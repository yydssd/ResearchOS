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
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import httpx

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceVersion

CACHE_DIRNAME = "pdfs"
DEFAULT_CACHE = Path("data") / CACHE_DIRNAME
# Previews live apart from the PDFs on purpose: `data/pdfs` is what `local_path`
# points at, and a preview must never be mistaken for a read (HD-022-E).
DEFAULT_HTML_CACHE = Path("data") / "html"
MAX_BYTES = 40_000_000
TIMEOUT = 30.0
# A download gets two guards, and the rate is the one that matters.
#
# httpx's `timeout` is per-operation (connect/read/write/pool); `read` is the
# longest wait for the *next* block, not for the whole body. A trickle at 16 KB/s
# never pauses long enough to trip it — measured on this machine: 983 040 bytes
# in 60 s, with the process spending 4.2 s of CPU (`docs/evaluation/
# 2026-11-16-p2-live-run.md` §9.3). What that measurement also showed is that
# "slow" and "stalled" are different: 16 KB/s is a usable link, and a budget
# tight enough to reject it would reject the only paper the ninth run managed to
# read (5 520 551 bytes, ~353 s at that rate).
#
# So the floor rejects a link that has stopped making progress, and the total
# budget is only a backstop for a download that never ends at all.
MIN_RATE_BYTES_PER_S = 5_000
RATE_WINDOW_SECONDS = 20.0
MAX_SECONDS = 900.0
# arXiv's own second hostname, as a retry address - never the default.
#
# Measured on this machine (2026-11-16, two 20 s reads of the same 10 MB PDF):
# 20.0 KB/s via export.arxiv.org against 18.1 KB/s via arxiv.org, and both
# answered `Server: Google Frontend` - the same backend, so "mirror" buys no
# speed. What it does buy is a second way in when the first one cannot be
# reached: the same probe spent 16.75 s on a cold handshake to arxiv.org, and two
# earlier live runs lost their whole arXiv leg to TLS timeouts (§7 of the
# evaluation). arXiv's public mirror network, by contrast, was shut down on
# 2024-09-15 (https://info.arxiv.org/help/mirrors.html) - there is no other host
# to prefer.
ARXIV_PDF_ALT_HOSTS = ("https://export.arxiv.org",)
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


@dataclass(frozen=True)
class HtmlFetched:
    """A lightweight preview of a paper: the HTML full text, not a read."""

    source_version_id: str
    url: str
    path: Path
    size_bytes: int


class PdfFetchError(Exception):
    """A fetch that failed for a nameable reason (`failure_type`).

    `bytes_read` says whether the body had started arriving. It is what makes a
    retry against another hostname honest: a connection that died before the
    first byte can be tried elsewhere, a transfer that stalled halfway cannot -
    that would just download the same bytes twice.
    """

    def __init__(self, failure_type: FailureType, message: str, bytes_read: int = 0) -> None:
        super().__init__(message)
        self.failure_type = failure_type
        self.bytes_read = bytes_read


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
        # A version label belongs in the address: the bare route serves
        # whatever is latest, so a v1 record would download v3's text and then
        # store it under the v1 row.
        label = (version.version or "").strip()
        suffix = f"v{label}" if label.isdigit() else ""
        base = _VERSION_SUFFIX.sub("", arxiv_id)
        return f"https://arxiv.org/pdf/{base}{suffix}"
    if version.url and version.url.lower().endswith(".pdf"):
        return version.url
    return None


def _digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def _cache_name(url: str, tag: str | None = None) -> str:
    """Cache by address, not by row.

    Every run registers fresh `SourceVersion` rows for the same paper, so keying
    the file on `version.id` re-downloaded the same 30 MB PDF on each rerun
    (measured in Task 6: two identical 30425655-byte files for arXiv 2501.12981).
    The address is what identifies the document; the row is only who pointed at
    it. Hashing keeps the name path-safe for any URL.

    `tag` separates the HTML preview cache from the PDF cache: the two have the
    same shape of name but must never collide (`v1-` vs `v1h-`). Read at call
    time, not bound as a default, so patching `_CACHE_VERSION` still takes effect.
    """
    tag = tag or _CACHE_VERSION
    return f"{tag}-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:16]}.pdf"


def _preview_name(url: str) -> str:
    """`v1h-<hash>.html` — same key, different tag and extension than a PDF."""
    return _cache_name(url, tag=f"{_CACHE_VERSION}h").removesuffix(".pdf") + ".html"


_ARXIV_URL_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html)/(?P<id>[^/?#]+)", re.IGNORECASE)
_VERSION_SUFFIX = re.compile(r"v\d+$", re.IGNORECASE)


def _arxiv_id_from_url(url: str | None) -> str | None:
    """`https://arxiv.org/pdf/2003.06792v2` -> `2003.06792v2`.

    A publisher DOI often arrives with a `pdf_url` that already points at arXiv
    (LeRF 2020 has no `arxiv_id` at all, only `10.1007/...` plus a `pdf_url`).
    Without this the HTML preview would be skipped for exactly the papers whose
    PDF is known to be readable.
    """
    if not url:
        return None
    match = _ARXIV_URL_RE.search(url)
    return match.group("id") if match else None


def arxiv_html_url(version: SourceVersion) -> str | None:
    """The HTML full text of an arXiv paper, when the paper has one.

    Only arXiv serves it, and only as a preview: the conversion drops tables
    often enough that its numbers cannot be trusted (measured 87% of the PDF's
    distinct numbers on one paper, 12% on another - see the evaluation §9.8).
    """
    arxiv_id = (
        version.arxiv_id
        or _arxiv_id_from_doi(version.doi)
        or _arxiv_id_from_url(version.pdf_url)
        or _arxiv_id_from_url(version.url)
    )
    if not arxiv_id:
        return None
    label = (version.version or "").strip()
    suffix = f"v{label}" if label.isdigit() else ""
    return f"https://arxiv.org/html/{_VERSION_SUFFIX.sub('', arxiv_id)}{suffix}"


def _alternate_urls(url: str) -> list[str]:
    """The other hostnames arXiv serves the same bytes from, tried after `url`.

    Both `/pdf/` and `/html/` routes exist on `export.arxiv.org` with identical
    bytes, so one rule covers either. A provider-supplied `pdf_url` that points
    somewhere else has no alternate: inventing a second address would be guessing.
    """
    canonical = "https://arxiv.org/"
    if not url.startswith(canonical):
        return []
    tail = url[len(canonical) :]
    return [f"{host}/{tail}" for host in ARXIV_PDF_ALT_HOSTS]


def fetch_pdf(
    version: SourceVersion,
    cache_dir: Path | str = DEFAULT_CACHE,
    client: httpx.Client | None = None,
    max_bytes: int = MAX_BYTES,
    timeout: float = TIMEOUT,
    max_seconds: float = MAX_SECONDS,
    min_rate: float = MIN_RATE_BYTES_PER_S,
    clock: Callable[[], float] = time.monotonic,
) -> PdfFetched:
    """Fetch a version's PDF into `cache_dir`, keyed by its PDF URL (D4).

    A cache hit is decided by the file existing on disk, so a second call - of
    this version or of another row pointing at the same PDF - makes no request
    at all. Every failure raises `PdfFetchError` carrying the type the caller
    must persist; nothing here is silently skipped.

    The body is streamed, not buffered: a 40 MB ceiling in memory was the lesser
    problem, but only a stream can be watched while it arrives. Two guards run
    during the read - a rate floor over rolling windows (the real one) and a
    total-time backstop. Both abort into `NETWORK_ERROR`; a body that is too
    large or is not a PDF stays `SOURCE_UNAVAILABLE`, because that is a fact
    about the document, not about the link.

    Failover lives here rather than inside the read: when a hostname cannot be
    reached at all (no byte arrived), the next one in `_alternate_urls(url)` is
    tried. The cache key stays the canonical address, so a file read through the
    alternate is still a hit for a later call that starts from the canonical one.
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
    last: PdfFetchError | None = None
    try:
        for candidate in [url, *_alternate_urls(url)]:
            try:
                size, sha = _download_to(
                    version,
                    candidate,
                    destination,
                    session=session,
                    max_bytes=max_bytes,
                    max_seconds=max_seconds,
                    min_rate=min_rate,
                    clock=clock,
                )
                return PdfFetched(
                    source_version_id=version.id,
                    url=candidate,
                    path=destination,
                    sha256=sha,
                    size_bytes=size,
                )
            except PdfFetchError as exc:
                last = exc
                # Retry only what a different hostname could plausibly fix: a
                # connection that never delivered a byte. A stalled or truncated
                # transfer would just be downloaded twice.
                if exc.failure_type is not FailureType.NETWORK_ERROR or exc.bytes_read:
                    raise
    finally:
        if owned:
            session.close()
    assert last is not None  # the loop either returned or raised
    raise last


def fetch_html(
    version: SourceVersion,
    cache_dir: Path | str = DEFAULT_HTML_CACHE,
    client: httpx.Client | None = None,
    max_bytes: int = MAX_BYTES,
    timeout: float = TIMEOUT,
    max_seconds: float = MAX_SECONDS,
    min_rate: float = MIN_RATE_BYTES_PER_S,
    clock: Callable[[], float] = time.monotonic,
) -> HtmlFetched:
    """Fetch a paper's HTML full text as a preview, never as evidence.

    Same guards as the PDF path but a different cache tag and directory: a
    preview that could be mistaken for a read is worse than no preview.
    """
    url = arxiv_html_url(version)
    if url is None:
        raise PdfFetchError(
            FailureType.SOURCE_UNAVAILABLE, f"{version.id}: no arXiv id, so no HTML full text"
        )
    destination = Path(cache_dir) / _preview_name(url)
    if destination.exists() and destination.stat().st_size > 0:
        return HtmlFetched(
            source_version_id=version.id,
            url=url,
            path=destination,
            size_bytes=destination.stat().st_size,
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    owned = client is None
    session = client or httpx.Client(timeout=timeout, follow_redirects=True)
    last: PdfFetchError | None = None
    try:
        # Failover is the same rule as the PDF path, because it is the same fact:
        # `export.arxiv.org/html/<id>` serves byte-identical HTML (measured 591 904
        # B, 1 090 blocks, 71 769 chars on 2504.14249, 1.1 s against 3.0 s), so a
        # hostname that never delivered a byte can be swapped without changing what
        # a preview means. A stalled transfer is not retried.
        for candidate in [url, *_alternate_urls(url)]:
            try:
                size, _ = _download_to(
                    version,
                    candidate,
                    destination,
                    session=session,
                    max_bytes=max_bytes,
                    max_seconds=max_seconds,
                    min_rate=min_rate,
                    clock=clock,
                    magic=None,
                )
                return HtmlFetched(
                    source_version_id=version.id,
                    url=candidate,
                    path=destination,
                    size_bytes=size,
                )
            except PdfFetchError as exc:
                last = exc
                if exc.failure_type is not FailureType.NETWORK_ERROR or exc.bytes_read:
                    raise
    finally:
        if owned:
            session.close()
    assert last is not None  # the loop either returned or raised
    raise last


def prune_html_cache(
    cache_dir: Path | str = DEFAULT_HTML_CACHE, keep: int = 50
) -> list[Path]:
    """Delete all but the newest `keep` previews; returns the files removed.

    Previews are re-downloadable derivatives, but deleting a file is not
    reversible, so this never runs on its own — it is an explicit command
    (`prune-html`), not a side effect of fetching. A preview's `.txt` goes with
    its `.html`: keeping the text of a deleted HTML would leave a preview that
    can never be regenerated from cache.
    """
    root = Path(cache_dir)
    if not root.is_dir() or keep < 0:
        return []
    previews = sorted(
        root.glob("v1h-*.html"), key=lambda p: p.stat().st_mtime, reverse=True
    )
    removed: list[Path] = []
    for candidate in previews[keep:]:
        for path in (candidate, candidate.with_suffix(".txt")):
            try:
                path.unlink()
            except FileNotFoundError:
                continue
            removed.append(path)
    return removed


def _download_to(
    version: SourceVersion,
    url: str,
    destination: Path,
    *,
    session: httpx.Client,
    max_bytes: int,
    max_seconds: float,
    min_rate: float,
    clock: Callable[[], float],
    magic: bytes | None = b"%PDF",
) -> tuple[int, str]:
    """Stream one address to `destination`; returns (size, sha256).

    Shared by the PDF and HTML paths so both get the same guards: a rate floor,
    a total budget, an early ETA projection, and a `.part` file that is deleted
    on any failure. `magic` is the expected prefix, or None for a format that has
    none (HTML).
    """
    # Write beside the target and rename, so an interrupted download never leaves
    # a truncated `.pdf` that the cache would happily reuse.
    partial = destination.with_suffix(".part")
    kept = False
    try:
        started = clock()
        with session.stream("GET", url) as response:
            if response.status_code != 200:
                raise PdfFetchError(
                    FailureType.SOURCE_UNAVAILABLE, f"{version.id}: HTTP {response.status_code}"
                )
            total = 0
            digest = hashlib.sha256()
            # `Content-Length` is advisory: it can be absent, or wrong behind a
            # proxy. Used only to *fail early* (see the ETA check), never to
            # decide success.
            declared = response.headers.get("content-length")
            # The rate window starts at the first byte: time spent connecting
            # belongs to the total budget, not to the throughput measurement.
            window_start: float | None = None
            window_bytes = 0
            with partial.open("wb") as handle:
                for block in response.iter_bytes():
                    handle.write(block)
                    digest.update(block)
                    total += len(block)
                    if window_start is None:
                        window_start = clock()
                    if total > max_bytes:
                        raise PdfFetchError(
                            FailureType.SOURCE_UNAVAILABLE,
                            f"{version.id}: {total} bytes over the {max_bytes} cap",
                            bytes_read=total,
                        )
                    elapsed = clock() - started
                    if elapsed > max_seconds:
                        raise PdfFetchError(
                            FailureType.NETWORK_ERROR,
                            f"{version.id}: gave up after {elapsed:.0f}s with {total} bytes",
                            bytes_read=total,
                        )
                    window_elapsed = clock() - window_start
                    # A fake clock that does not advance must not divide by zero.
                    if window_elapsed > 0 and window_elapsed >= RATE_WINDOW_SECONDS:
                        rate = (total - window_bytes) / window_elapsed
                        if rate < min_rate:
                            raise PdfFetchError(
                                FailureType.NETWORK_ERROR,
                                f"{version.id}: {rate:.0f} B/s over {window_elapsed:.0f}s "
                                f"({total} bytes read)",
                                bytes_read=total,
                            )
                        # A 40 MB cap and a 900 s budget cannot both hold at the
                        # rates this link actually delivers: 40 MB at 21 KB/s is
                        # 32 minutes. Rather than wait the full budget to find
                        # that out, extrapolate from the rate just measured and
                        # give up as soon as the arithmetic says the budget cannot
                        # cover the rest. Measured at 20 s, not 900 s.
                        if declared is not None and declared.isdigit():
                            remaining = max(int(declared) - total, 0)
                            eta = elapsed + remaining / rate
                            if eta > max_seconds:
                                raise PdfFetchError(
                                    FailureType.NETWORK_ERROR,
                                    f"{version.id}: would need ~{eta:.0f}s at {rate:.0f} B/s "
                                    f"for {declared} bytes, budget {max_seconds:.0f}s",
                                    bytes_read=total,
                                )
                        window_start = clock()
                        window_bytes = total
        # The magic check happens after the write because it needs the first
        # bytes; a failure still leaves no `.pdf` behind (see `finally`).
        with partial.open("rb") as handle:
            head = handle.read(4)
        if magic is not None and head[: len(magic)] != magic:
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE, f"{version.id}: body does not start with {magic!r}"
            )
        os.replace(partial, destination)
        kept = True
        return total, digest.hexdigest()
    except httpx.HTTPError as exc:
        raise PdfFetchError(FailureType.NETWORK_ERROR, f"{version.id}: {exc}") from exc
    finally:
        if not kept:
            partial.unlink(missing_ok=True)
