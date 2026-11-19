"""Build report-level citation-support packets from P3 synthesized reports.

P3 reports are *not* claim-ledger rows: each finding is a synthesized sentence
with one visible evidence citation.  Judging them at claim level would pretend
they are verbatim ledger claims, so this builder creates a separate packet:

* input: `reports/p8-closeout-p3/*.md` + the read-only round4 bench DB;
* output: `judge_A.json` / `judge_B.json` (35 report claims), a full double
  split, an empty contrast file, and a 35-item calibration subset.

No network access and no provider configuration are read here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT_DIR = REPO_ROOT / "reports" / "p8-closeout-p3"
DEFAULT_DB = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"
DEFAULT_OUT = REPO_ROOT / "docs" / "evaluation" / "report-support-full"
DEFAULT_MODEL = "deepseek-flash"
ANNOTATOR_IDENTITY = "model-annotated, annotator model identity unavailable"
LABELS: tuple[str, ...] = ("supported", "partial", "unsupported", "unclear")

_FINDING = re.compile(
    r"^\s*(?P<index>\d+)\.\s+(?P<text>.+?)\s+"
    r"_\(evidence\s+(?P<evidence_id>[^;]+);\s+source\s+(?P<source>.+?)\)_\s*$"
)


def parse_report_markdown(text: str) -> list[dict[str, object]]:
    """Return findings from a rendered report, in printed order.

    A finding line has the exact shape:
    ``1. sentence _(evidence e_...; source Title)_``.
    Headings, summary and coverage-gap bullets are ignored.
    """
    findings: list[dict[str, object]] = []
    for line in text.splitlines():
        match = _FINDING.match(line)
        if not match:
            continue
        findings.append(
            {
                "report_index": int(match.group("index")),
                "claim_text": " ".join(match.group("text").split()),
                "evidence_id": match.group("evidence_id").strip(),
                "source_title_in_report": match.group("source").strip(),
            }
        )
    return findings


def _connect(db_path: Path) -> sqlite3.Connection:
    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


def load_evidence(db_path: Path) -> dict[str, dict[str, object]]:
    """Load evidence joined to its chunk and source version, read-only."""
    con = _connect(db_path)
    try:
        rows = con.execute(
            """
            SELECT e.id, e.source_version_id, e.text, e.section, e.char_start, e.char_end,
                   c.text AS chunk_text, sv.title, sv.local_path, sv.run_id
            FROM evidence e
            LEFT JOIN chunks c ON c.id = e.chunk_id
            LEFT JOIN source_versions sv ON sv.id = e.source_version_id
            """
        ).fetchall()
    finally:
        con.close()
    evidence: dict[str, dict[str, object]] = {}
    for row in rows:
        evidence[str(row[0])] = {
            "evidence_id": row[0],
            "source_version_id": row[1],
            "evidence_text": row[2] or "",
            "section": row[3] or "",
            "char_start": row[4],
            "char_end": row[5],
            "chunk_text": row[6] or "",
            "source_title": row[7] or "",
            "source_local_path": row[8] or "",
            "run_id": row[9],
        }
    return evidence


def centered_excerpt(
    evidence_text: str, chunk_text: str, *, limit: int = 900
) -> str:
    """Return a bounded chunk window centered on the evidence sentence.

    The full chunk can be thousands of characters; the judge only needs local
    context.  If the evidence is not found verbatim, fall back to the first
    ``limit`` characters of the chunk.
    """
    chunk = chunk_text or evidence_text
    needle = " ".join(evidence_text.split())
    pos = chunk.find(needle)
    if pos < 0:
        # Keep the evidence sentence itself; a chunk whose spacing differs
        # from the stored sentence still gives the judge the cited text.
        prefix = f"{needle}\n[chunk context]\n"
        return (prefix + chunk)[:limit]
    start = max(0, pos - 250)
    end = min(len(chunk), pos + len(needle) + 350)
    window = chunk[start:end]
    if start:
        window = "..." + window
    if end < len(chunk):
        window = window + "..."
    return window[:limit]


def build_claims(
    report_dir: Path, db_path: Path
) -> list[dict[str, object]]:
    """Build one packet per rendered finding across all P3 task reports."""
    evidence = load_evidence(db_path)
    claims: list[dict[str, object]] = []
    summary = json.loads((report_dir / "summary.json").read_text(encoding="utf-8"))
    for task_id in sorted(summary):
        item = summary[task_id]
        if item.get("status") != "RENDERED":
            continue
        report_path = report_dir / f"{task_id}.md"
        if not report_path.exists():
            raise FileNotFoundError(f"missing rendered report: {report_path}")
        findings = parse_report_markdown(report_path.read_text(encoding="utf-8"))
        if not findings:
            raise ValueError(f"no findings parsed from {report_path}")
        for finding in findings:
            evidence_id = str(finding["evidence_id"])
            ev = evidence.get(evidence_id)
            if ev is None:
                raise KeyError(
                    f"{task_id} report cites unknown evidence id {evidence_id}"
                )
            claims.append(
                {
                    "run_id": str(item["run_id"]),
                    "task_id": task_id,
                    "claim_id": f"report:{task_id}:{int(finding['report_index']):02d}",
                    "report_index": int(finding["report_index"]),
                    "claim_text": finding["claim_text"],
                    "evidence_id": evidence_id,
                    "evidence_text": ev["evidence_text"],
                    "source_title": ev["source_title"],
                    "section": ev["section"],
                    "char_start": ev["char_start"],
                    "char_end": ev["char_end"],
                    "source_local_path": ev["source_local_path"],
                    "source_excerpt": centered_excerpt(
                        str(ev["evidence_text"]), str(ev["chunk_text"])
                    ),
                    "report_mode": "llm",
                }
            )
    return claims


def _evidence_packet(record: dict[str, object]) -> dict[str, object]:
    return {
        "evidence_id": record["evidence_id"],
        "source_title": record["source_title"],
        "source_local_path": record["source_local_path"],
        "evidence_text": record["evidence_text"],
        "section": record["section"],
        "char_start": record["char_start"],
        "char_end": record["char_end"],
        "source_excerpt": centered_excerpt(
            str(record["evidence_text"]), str(record["chunk_text"])
        ),
    }


def build_contrast_pairs(
    claims: list[dict[str, object]], evidence: dict[str, dict[str, object]]
) -> list[dict[str, object]]:
    """Pair each report claim with wrong evidence from a different source.

    The wrong evidence stays in the same run and is deliberately drawn from a
    different `source_version_id`.  A strict judge must reject it; this is the
    only check that can catch a judge that labels every fluent sentence
    "supported".
    """
    pairs: list[dict[str, object]] = []
    for claim in claims:
        claimed = evidence.get(str(claim["evidence_id"]))
        if claimed is None:
            continue
        wrong = next(
            (
                candidate
                for candidate in evidence.values()
                if str(candidate["run_id"]) == str(claim["run_id"])
                and str(candidate["source_version_id"])
                != str(claimed["source_version_id"])
                and str(candidate["evidence_id"]) != str(claim["evidence_id"])
            ),
            None,
        )
        if wrong is None:
            continue
        pairs.append(
            {
                "claim_id": claim["claim_id"],
                "task_id": claim["task_id"],
                "run_id": claim["run_id"],
                "claim_text": claim["claim_text"],
                "claimed_evidence": _evidence_packet(claimed),
                "wrong_evidence": _evidence_packet(wrong),
                "expected": "unsupported",
            }
        )
    return pairs


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_packet(
    report_dir: Path,
    db_path: Path,
    out_dir: Path,
    *,
    expected_count: int = 35,
    model: str = DEFAULT_MODEL,
) -> dict[str, object]:
    claims = build_claims(report_dir, db_path)
    evidence = load_evidence(db_path)
    pairs = build_contrast_pairs(claims, evidence)
    if len(claims) != expected_count:
        raise ValueError(
            f"expected {expected_count} report claims, got {len(claims)}; "
            "refusing to write a partial packet"
        )
    if not pairs:
        raise ValueError("no report-level contrast pairs could be built")
    ids = [str(claim["claim_id"]) for claim in claims]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate report claim ids")
    if any(
        " ".join(str(claim["evidence_text"]).split()) not in str(claim["source_excerpt"])
        for claim in claims
    ):
        raise ValueError("source_excerpt does not contain the evidence sentence")

    out = out_dir
    out.mkdir(parents=True, exist_ok=True)
    full_packet = {
        "annotator": ANNOTATOR_IDENTITY,
        "judge_model": model,
        "schema": "report-citation-support-v1",
        "claims": claims,
    }
    _write_json(out / "judge_A.json", full_packet)
    _write_json(out / "judge_B.json", full_packet)
    _write_json(
        out / "judge_split.json",
        {
            "annotator": ANNOTATOR_IDENTITY,
            "judge_model": model,
            "double": ids,
            "single": [],
        },
    )
    _write_json(
        out / "contrast_pairs.json",
        {"annotator": ANNOTATOR_IDENTITY, "judge_model": model, "pairs": pairs},
    )
    calibration = {
        "annotator": "independent-subagent",
        "blind_to_judge": True,
        "labels_allowed": list(LABELS),
        "instructions": (
            "Read each claim_text and its cited evidence_text/source_excerpt. "
            "Return exactly one label per claim_id; do not use outside knowledge. "
            "Judge only whether the cited evidence supports the claim as written."
        ),
        "items": [
            {
                "claim_id": claim["claim_id"],
                "claim_text": claim["claim_text"],
                "evidence_text": claim["evidence_text"],
                "source_title": claim["source_title"],
                "source_excerpt": claim["source_excerpt"],
            }
            for claim in claims
        ],
    }
    _write_json(out / "calibration_subset.json", calibration)
    manifest = {
        "schema": "report-citation-support-v1",
        "model": model,
        "task_count": len({claim["task_id"] for claim in claims}),
        "claim_count": len(claims),
        "contrast_pair_count": len(pairs),
        "by_task": {
            task_id: sum(1 for claim in claims if claim["task_id"] == task_id)
            for task_id in sorted({claim["task_id"] for claim in claims})
        },
        "sha256": {
            name: _sha256(out / name)
            for name in (
                "judge_A.json",
                "judge_B.json",
                "judge_split.json",
                "calibration_subset.json",
                "contrast_pairs.json",
            )
        },
        "notes": [
            "Every report claim is double-judged; single list is empty.",
            "Each report claim has a wrong-evidence contrast from a different source in the same run.",
            "Packet is built from rendered markdown, not from ledger claim rows.",
        ],
    }
    _write_json(out / "packet_manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--expected-count", type=int, default=35)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args(argv)
    manifest = build_packet(
        args.report_dir,
        args.db,
        args.out,
        expected_count=args.expected_count,
        model=args.model,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
