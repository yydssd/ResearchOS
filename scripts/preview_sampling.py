"""Real-link sampling for the arXiv HTML preview path (evaluation 2026-11-16).

Only HTML is ever fetched — never a PDF. The PDF leg of `run_deep_read` is
patched to fail on purpose so the memo's "(preview only: ...)" line can be
observed end to end.

What the script measures, per sampled source version:

* (a) row carries an explicit `arxiv_id`;
* (b) no `arxiv_id`, but the arXiv id is recovered from a publisher DOI
      (`10.48550/arXiv.<id>`) or from a `pdf_url`/`url` pointing at arXiv;
* (c) an arXiv id that resolves, but arXiv serves no HTML conversion (404);
* (d) no arXiv identity at all — `fetch_html` must refuse *without* a network
      call.

Each successful sample gets a cold pass into an empty cache directory and a
second hot pass against that same directory: the hot pass must make zero
requests and take roughly zero seconds. A third pass runs against the real
production cache (`--cache-dir`, default `data/html`) to record whether it was
already warm.

Reproducible: `--db`, `--limit`, `--ids`, `--cache-dir`, `--out`,
`--max-seconds`. No production code under `src/` is modified; the real
`research_os.db` is opened read-only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

# Make `research_os` importable when the script is run straight from a shell.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
os.chdir(PROJECT_ROOT)  # so the relative `data/html` default resolves here

import httpx  # noqa: E402

from research_os.domain.enums import FailureType, SourceType  # noqa: E402
from research_os.domain.models import ResearchWork, SourceVersion  # noqa: E402
from research_os.documents.html import html_to_pages  # noqa: E402
from research_os.orchestration import supervisor as supervisor_mod  # noqa: E402
from research_os.sources.fetch import (  # noqa: E402
    DEFAULT_HTML_CACHE,
    PdfFetchError,
    arxiv_html_url,
    fetch_html,
    _preview_name,
)
from research_os.storage.database import init_db, session_factory  # noqa: E402
from research_os.storage.repositories import (  # noqa: E402
    SqlSourceVersionRepository,
    SqlWorkRepository,
)

DEFAULT_DB_URL = f"sqlite:///{(PROJECT_ROOT / 'research_os.db').as_posix()}"
DEFAULT_OUT = PROJECT_ROOT / "docs" / "evaluation" / "2026-11-16-preview-sampling.json"
# Probed 2026-11-16: arXiv serves no HTML conversion for this id (HTTP 404).
DEFAULT_C_ID = "1801.04012"
# Probe-paper for the memo run: its HTML preview is already in `data/html`.
DEFAULT_MEMO_ID = "2003.06792"


# ---------------------------------------------------------------------------
# Network instrumentation
# ---------------------------------------------------------------------------


class CountingClient:
    """Count the requests a wrapped httpx client makes; delegate everything else."""

    def __init__(self, inner: httpx.Client) -> None:
        self._inner = inner
        self.requests: list[dict[str, str]] = []

    def stream(self, method: str, url: str, **kwargs: Any):
        self.requests.append({"method": method, "url": url})
        return self._inner.stream(method, url, **kwargs)

    def close(self) -> None:
        self._inner.close()


class GuardClient:
    """Fail loudly if any network call is attempted (bucket d proof)."""

    def __init__(self) -> None:
        self.requests: list[dict[str, str]] = []

    def stream(self, method: str, url: str, **kwargs: Any):
        self.requests.append({"method": method, "url": url})
        raise AssertionError(f"network must not be called for an arXiv-identity-less source: {url}")

    def close(self) -> None:
        pass


def _classify(version: SourceVersion, resolved_url: str | None) -> str:
    if version.arxiv_id:
        return "a_has_arxiv_id"
    if resolved_url:
        return "b_resolved_from_doi_or_url"
    return "d_no_arxiv_identity"


def _failure_reason(exc: PdfFetchError) -> str:
    message = str(exc)
    if "HTTP 404" in message:
        return "HTTP_404"
    if "HTTP 403" in message:
        return "HTTP_403"
    if "no arXiv id" in message:
        return "NO_ARXIV_IDENTITY"
    return exc.failure_type.value


def _cache_hit(cache_dir: Path, url: str) -> bool:
    dest = Path(cache_dir) / _preview_name(url)
    return dest.exists() and dest.stat().st_size > 0


def _extract_text(html_path: Path) -> dict[str, Any]:
    """Mirror `Supervisor._preview`: read HTML, convert to blocks, write `.txt`."""
    raw = html_path.read_text(encoding="utf-8", errors="replace")
    pages = html_to_pages(raw)
    chars = sum(len(p.text) for p in pages)
    blocks = len(pages)
    text_path = html_path.with_suffix(".txt")
    text_path.write_text(
        "\n\n".join(
            f"## {p.section}\n{p.text}" if p.section else p.text for p in pages
        ),
        encoding="utf-8",
    )
    head = text_path.read_text(encoding="utf-8", errors="replace")[:200]
    return {"chars": chars, "blocks": blocks, "txt_head_200": head, "txt_path": str(text_path)}


def _one_pass(
    version: SourceVersion,
    resolved_url: str | None,
    cache_dir: Path,
    *,
    pass_name: str,
    max_seconds: float,
    client: CountingClient | GuardClient | None,
    retries: int = 1,
) -> dict[str, Any]:
    cache_hit = bool(resolved_url and _cache_hit(cache_dir, resolved_url))
    record: dict[str, Any] = {
        "pass": pass_name,
        "cache_dir": str(cache_dir),
        "cache_hit": cache_hit,
        "request_count": len(client.requests) if client is not None else 0,
        "elapsed_s": 0.0,
        "bytes": 0,
        "rate_b_s": None,
        "status": "success",
        "failure_type": None,
        "reason": None,
        "message": None,
        "chars": None,
        "blocks": None,
        "txt_head_200": None,
        "attempts": [],
    }
    total_elapsed = 0.0
    for attempt in range(1, retries + 2):
        before = time.monotonic()
        try:
            if resolved_url is None:
                # Refusal happens before any client is touched; call the real
                # `fetch_html` so the guard proves the refusal did not open a socket.
                fetch_html(version, cache_dir=cache_dir, client=client, max_seconds=max_seconds)
                record["status"] = "unexpected_success"
            else:
                fetched = fetch_html(
                    version,
                    cache_dir=cache_dir,
                    client=client,
                    max_seconds=max_seconds,
                )
                record["bytes"] = fetched.size_bytes
                elapsed = time.monotonic() - before
                total_elapsed += elapsed
                record["elapsed_s"] = round(total_elapsed, 4)
                record["rate_b_s"] = round(fetched.size_bytes / elapsed, 1) if elapsed > 0 else None
                text = _extract_text(fetched.path)
                record["chars"] = text["chars"]
                record["blocks"] = text["blocks"]
                record["txt_head_200"] = text["txt_head_200"]
            break
        except PdfFetchError as exc:
            elapsed = time.monotonic() - before
            total_elapsed += elapsed
            record["attempts"].append(
                {
                    "attempt": attempt,
                    "elapsed_s": round(elapsed, 4),
                    "failure_type": exc.failure_type.value,
                    "reason": _failure_reason(exc),
                    "message": str(exc),
                }
            )
            # Only a network-level failure is worth a second try; a 404 or a
            # missing arXiv identity is deterministic and repeats the same way.
            if exc.failure_type is not FailureType.NETWORK_ERROR or attempt > retries:
                record["elapsed_s"] = round(total_elapsed, 4)
                record["status"] = "failure"
                record["failure_type"] = exc.failure_type.value
                record["reason"] = _failure_reason(exc)
                record["message"] = str(exc)
                break
        except AssertionError as exc:  # guard client tripped -> a network call happened
            record["elapsed_s"] = round(time.monotonic() - before, 4)
            record["status"] = "guard_tripped"
            record["message"] = str(exc)
            break
    record["request_count"] = len(client.requests) if client is not None else 0
    return record


# ---------------------------------------------------------------------------
# Sample selection
# ---------------------------------------------------------------------------


def load_verified(db_url: str) -> list[SourceVersion]:
    """Open the DB read-only through the ORM; no migrations, no writes."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    engine = create_engine(
        db_url, connect_args={"check_same_thread": False} if db_url.startswith("sqlite") else {}
    )
    session = Session(engine, expire_on_commit=False)
    try:
        return [v for v in SqlSourceVersionRepository(session).list_all() if v.verified]
    finally:
        session.close()


def _matches(token: str, sv: SourceVersion) -> bool:
    token = token.strip()
    return token in {sv.id, sv.arxiv_id or "", sv.doi or "", sv.pdf_url or "", sv.url or ""}


def select_samples(
    rows: list[SourceVersion],
    ids: list[str] | None,
    limit: int,
    c_id: str,
) -> list[dict[str, Any]]:
    """Pick one representative per shape; `--ids` pins explicit rows instead."""
    if ids:
        picked: list[tuple[SourceVersion, str | None]] = []
        for token in ids:
            match = next((r for r in rows if _matches(token, r)), None)
            if match is not None:
                picked.append((match, None))
            else:
                # Token is an arXiv id not stored as a row: build a synthetic
                # version (bucket c probe).
                synth = SourceVersion(
                    work_id="w_synthetic",
                    source_type=SourceType.WEB,
                    title=f"synthetic probe: {token}",
                    arxiv_id=token,
                    verified=True,
                )
                picked.append((synth, "c_arxiv_id_without_html"))
        samples = [_sample_record(v, label) for v, label in picked]
        return samples[:limit]

    by_url: dict[str, SourceVersion] = {}
    for row in rows:
        url = arxiv_html_url(row)
        by_url.setdefault(url or f"local::{row.id}", row)
    unique = list(by_url.values())

    a = next((r for r in unique if r.arxiv_id), None)
    # b: no arxiv_id, recovered via arXiv pdf_url/url (the historical leak shape:
    # publisher DOI + arXiv pdf_url), preferred over DOI-only arXiv DOI.
    b_pdf = next(
        (
            r
            for r in unique
            if not r.arxiv_id and r.pdf_url and "arxiv.org" in (r.pdf_url or "")
        ),
        None,
    )
    b_doi = next(
        (
            r
            for r in unique
            if not r.arxiv_id and not r.pdf_url and arxiv_html_url(r)
        ),
        None,
    )
    b = b_pdf or b_doi
    # d: unresolved, not a local markdown fixture.
    d = next(
        (
            r
            for r in unique
            if not arxiv_html_url(r)
            and r.source_type != SourceType.MARKDOWN
            and not (r.local_path and "fixture" in r.local_path)
        ),
        None,
    )
    c = SourceVersion(
        work_id="w_synthetic",
        source_type=SourceType.WEB,
        title=f"synthetic probe: {c_id}",
        arxiv_id=c_id,
        verified=True,
    )

    chosen: list[tuple[SourceVersion, str | None]] = [
        (a, None), (b, None), (c, "c_arxiv_id_without_html"), (d, None)
    ]
    samples = [_sample_record(v, label) for v, label in chosen if v is not None]
    return samples[:limit]


def _sample_record(version: SourceVersion, label: str | None = None) -> dict[str, Any]:
    resolved = arxiv_html_url(version)
    return {
        "version": version,
        "label": label or _classify(version, resolved),
        "synthetic": version.work_id == "w_synthetic",
        "source_version_id": version.id,
        "title": version.title,
        "arxiv_id": version.arxiv_id,
        "doi": version.doi,
        "pdf_url": version.pdf_url,
        "url": version.url,
        "resolved_html_url": resolved,
    }


# ---------------------------------------------------------------------------
# Memo preview-only run (temp sqlite, PDF patched to fail)
# ---------------------------------------------------------------------------


def run_memo_preview(
    memo_id: str,
    reports_dir: Path,
) -> dict[str, Any]:
    tmp = Path(tempfile.mkdtemp(prefix="preview_eval_"))
    db_path = tmp / "eval.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    init_db(url=db_url)
    session = session_factory()()

    html_url = f"https://arxiv.org/html/{memo_id}"
    html_cache_hit = _cache_hit(DEFAULT_HTML_CACHE, html_url)
    result: dict[str, Any] = {
        "db_path": str(db_path),
        "reports_dir": str(reports_dir),
        "html_url": html_url,
        "html_cache_hit": html_cache_hit,
    }
    try:
        sup = supervisor_mod.Supervisor(session)
        run = sup.create_run(
            "probe: does a preview-only source show in the memo Sources list?",
            domain="image_restoration",
        )
        work = ResearchWork(
            canonical_title="Learning Enriched Features for Real Image Restoration and Enhancement",
            authors=[],
        )
        SqlWorkRepository(session).create(work)
        sv = SourceVersion(
            work_id=work.id,
            source_type=SourceType.CONFERENCE,
            title="Learning Enriched Features for Real Image Restoration and Enhancement",
            url=f"https://arxiv.org/abs/{memo_id}",
            doi="10.1007/978-3-030-58595-2_30",
            arxiv_id=memo_id,
            pdf_url=f"https://arxiv.org/pdf/{memo_id}",
            verified=True,
        )
        SqlSourceVersionRepository(session).create(sv, run_id=run.id)
        session.commit()

        # The PDF leg is forced to fail: HTML goes through the real fetch path.
        def fake_pdf(*_args: Any, **_kwargs: Any) -> Any:
            raise PdfFetchError(FailureType.NETWORK_ERROR, "stalled")

        original_fetch_pdf = supervisor_mod.fetch_pdf
        supervisor_mod.fetch_pdf = fake_pdf
        counting = CountingClient(httpx.Client(timeout=30.0, follow_redirects=True))
        try:
            deep = sup.run_deep_read(
                run.id,
                [sv.id],
                reports_dir=reports_dir,
                preview=True,
                client=counting,
            )
        finally:
            supervisor_mod.fetch_pdf = original_fetch_pdf
            counting.close()

        stored = SqlSourceVersionRepository(session).get(sv.id)
        run_row = supervisor_mod.SqlRunRepository(session).get(run.id)
        events = supervisor_mod.SqlEventRepository(session).list_by_run(run.id)
        previewed = [
            {"event_type": e.event_type.value, "message": e.message, "payload": e.payload}
            for e in events
            if e.event_type.value == "SOURCE_PREVIEWED"
        ]
        fetch_failures = [
            {"event_type": e.event_type.value, "message": e.message, "failure_type": e.failure_type.value if e.failure_type else None}
            for e in events
            if e.event_type.value == "FAILURE" and (e.payload or {}).get("stage") == "fetch"
        ]

        memo = deep.get("memo", "")
        sources_section = _extract_sources_section(memo)

        result.update(
            {
                "run_id": run.id,
                "status": deep.get("status"),
                "fetched": deep.get("fetched"),
                "failed": deep.get("failed"),
                "html_request_count": len(counting.requests),
                "html_requests": counting.requests,
                "stored_preview_path": stored.preview_path if stored else None,
                "stored_local_path": stored.local_path if stored else None,
                "previewed_events": previewed,
                "fetch_failures": fetch_failures,
                "warnings": run_row.warnings if run_row else [],
                "report_path": deep.get("report_path"),
                "sources_section_memo": sources_section,
            }
        )
        return result
    finally:
        session.close()


def _extract_sources_section(memo: str) -> str:
    """Verbatim `# Sources` block from the memo, heading through end of file."""
    marker = "# Sources"
    idx = memo.find(marker)
    if idx < 0:
        return ""
    return memo[idx:].rstrip("\n") + "\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description="Sample the arXiv HTML preview link end to end.")
    parser.add_argument("--db", default=DEFAULT_DB_URL, help="SQLAlchemy URL for the source DB (read-only).")
    parser.add_argument("--limit", type=int, default=4, help="Max sampled versions.")
    parser.add_argument("--ids", default="", help="Comma-separated row ids / arXiv ids / DOIs to pin samples.")
    parser.add_argument("--cache-dir", default=str(DEFAULT_HTML_CACHE), help="Production HTML cache directory.")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="JSON report path.")
    parser.add_argument("--max-seconds", type=float, default=180.0, help="Per-fetch total budget (<=180 s).")
    parser.add_argument("--c-id", default=DEFAULT_C_ID, help="Synthetic arXiv id for the no-HTML (404) bucket.")
    parser.add_argument("--memo-id", default=DEFAULT_MEMO_ID, help="arXiv id used for the memo preview-only run.")
    parser.add_argument("--skip-memo-run", action="store_true", help="Do not run the temp-DB deep-read memo probe.")
    args = parser.parse_args()

    if args.max_seconds > 180.0:
        raise SystemExit("--max-seconds must not exceed 180 s")

    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    rows = load_verified(args.db)
    tokens = [t for t in args.ids.split(",") if t.strip()]
    samples = select_samples(rows, tokens, args.limit, args.c_id)

    started = time.monotonic()
    report_samples: list[dict[str, Any]] = []
    cold_dir = Path(tempfile.mkdtemp(prefix="preview_cold_"))

    for sample in samples:
        version: SourceVersion = sample["version"]
        resolved = sample["resolved_html_url"]
        passes: list[dict[str, Any]] = []

        if sample["label"] == "d_no_arxiv_identity":
            client: Any = GuardClient()
            # No identity: a single guarded pass must refuse without a socket.
            passes.append(
                _one_pass(
                    version, resolved, cache_dir, pass_name="guarded",
                    max_seconds=args.max_seconds, client=client,
                )
            )
        else:
            cold_client = CountingClient(httpx.Client(timeout=30.0, follow_redirects=True))
            cold = _one_pass(
                version, resolved, cold_dir, pass_name="cold",
                max_seconds=args.max_seconds, client=cold_client,
            )
            passes.append(cold)
            cold_client.close()
            # A failure leaves no cache file, so a second pass would just repeat
            # the same network leg; only successful cold passes earn a hot/recheck.
            if cold["status"] == "success":
                # Hot pass: same directory, cache file must already exist.
                hot_client = CountingClient(httpx.Client(timeout=30.0, follow_redirects=True))
                passes.append(
                    _one_pass(
                        version, resolved, cold_dir, pass_name="hot",
                        max_seconds=args.max_seconds, client=hot_client,
                    )
                )
                hot_client.close()
                # Production cache pass: record whether it was already warm.
                prod_client = CountingClient(httpx.Client(timeout=30.0, follow_redirects=True))
                passes.append(
                    _one_pass(
                        version, resolved, cache_dir, pass_name="production_cache",
                        max_seconds=args.max_seconds, client=prod_client,
                    )
                )
                prod_client.close()

        report_samples.append(
            {
                "label": sample["label"],
                "synthetic": sample["synthetic"],
                "source_version_id": sample["source_version_id"],
                "title": sample["title"],
                "arxiv_id": sample["arxiv_id"],
                "doi": sample["doi"],
                "pdf_url": sample["pdf_url"],
                "url": sample["url"],
                "resolved_html_url": resolved,
                "passes": passes,
            }
        )

    memo_result: dict[str, Any] | None = None
    if not args.skip_memo_run:
        memo_dir = Path(tempfile.mkdtemp(prefix="preview_memo_"))
        memo_result = run_memo_preview(args.memo_id, memo_dir)

    total_elapsed = round(time.monotonic() - started, 4)

    # Summary: failure type distribution and cold/hot cost shape. Bytes and
    # throughput are counted from cold passes only: hot/production passes are
    # cache reads with zero network leg, so their bytes must not inflate the rate.
    failures: dict[str, dict[str, int]] = {}
    cold_elapsed: list[float] = []
    hot_elapsed: list[float] = []
    cold_bytes = 0
    cold_success_elapsed = 0.0
    cold_success = 0
    hot_success = 0
    successes = 0
    for item in report_samples:
        for p in item["passes"]:
            if p["status"] == "success":
                successes += 1
                if p["pass"] == "cold":
                    cold_success += 1
                    cold_bytes += p["bytes"]
                    cold_success_elapsed += p["elapsed_s"]
                if p["pass"] == "hot":
                    hot_success += 1
            elif p["status"] == "failure":
                bucket = failures.setdefault(p["failure_type"] or "UNKNOWN", {})
                bucket[p["reason"] or "UNKNOWN"] = bucket.get(p["reason"] or "UNKNOWN", 0) + 1
            if p["pass"] == "cold":
                cold_elapsed.append(p["elapsed_s"])
            if p["pass"] == "hot":
                hot_elapsed.append(p["elapsed_s"])

    report = {
        "meta": {
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S %z"),
            "script": str(Path(__file__).resolve()),
            "db": args.db,
            "cache_dir": str(cache_dir),
            "cold_cache_dir": str(cold_dir),
            "total_elapsed_s": total_elapsed,
            "python": sys.executable,
            "max_seconds_per_fetch": args.max_seconds,
            "note": "HTML only; PDFs are never downloaded. Hot passes must show request_count=0 and ~0.0 s.",
        },
        "samples": report_samples,
        "memo_preview_run": memo_result,
        "summary": {
            "n_samples": len(report_samples),
            "success_passes": successes,
            "cold_success": cold_success,
            "hot_success": hot_success,
            "failures": failures,
            "cold_pass_elapsed_s": cold_elapsed,
            "hot_pass_elapsed_s": hot_elapsed,
            "cold_total_s": round(sum(cold_elapsed), 4),
            "cold_success_elapsed_s": round(cold_success_elapsed, 4),
            "hot_total_s": round(sum(hot_elapsed), 4),
            "cold_bytes": cold_bytes,
            "average_rate_b_s": round(cold_bytes / cold_success_elapsed, 1) if cold_success_elapsed else None,
            "linearity_note": (
                "Per-paper cold elapsed vs bytes is reported in samples[].passes; "
                "hot passes are cache reads with no network leg. Cold throughput "
                "varies per paper, so cost scales with bytes but not at a fixed rate."
            ),
        },
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # Console summary.
    print(f"samples: {len(report_samples)}  total elapsed: {total_elapsed:.2f} s")
    for item in report_samples:
        for p in item["passes"]:
            print(
                f"  [{item['label']}] {item['arxiv_id'] or item['doi'] or item['source_version_id']} "
                f"{p['pass']}: {p['status']} {p['elapsed_s']}s "
                f"bytes={p['bytes']} req={p['request_count']} "
                f"reason={p['reason']}"
            )
    if memo_result:
        print(f"memo run: status={memo_result['status']} fetched={memo_result['fetched']} "
              f"failed={memo_result['failed']} html_requests={memo_result['html_request_count']}")
    print(f"report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
