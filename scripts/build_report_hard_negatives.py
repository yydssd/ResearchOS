"""Build hard-negative *candidates* for report claims (T6).

For every claim in ``judge_A.json`` this script searches the same benchmark
run in the read-only round4 ``bench.db`` for evidence sentences that are not
the cited evidence and share at least two content words with the claim.
Same source-version candidates are preferred; cross-source-version sentences
are used only as a fallback within the same run.

These are **candidates only**.  Sharing topic vocabulary does not establish
that the sentence is insufficient, contradictory, or otherwise a true
negative: every item carries ``needs_adjudication: true`` and
``expected: "insufficient"`` as a hypothesis for human review.  No judgment
is made here, no API is called, and the database is opened read-only.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "judge_A.json"
DEFAULT_DB = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"
DEFAULT_OUT = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "p3c" / "hard_negatives.json"

_STOPWORDS = {
    "this", "that", "these", "those", "there", "their", "which", "while",
    "into", "than", "then", "with", "from", "using", "based", "method",
    "results", "result", "shows", "shown", "table", "figure", "paper",
    "study", "approach", "proposed", "performance", "however", "therefore",
    "between", "where", "when", "also", "such", "both", "each", "more",
}

_WORD = re.compile(r"[A-Za-z0-9]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
MIN_SHARED_TERMS = 2
MIN_TERM_LEN = 4
UPPER_ABBREV_LEN = 3


def _connect(db_path: Path) -> sqlite3.Connection:
    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


def _tokens(text: str) -> set[str]:
    """Content terms: len>=4, or len==3 uppercase abbreviation (checked on
    the original cased text); stopwords removed; len<=2 dropped."""
    tokens: set[str] = set()
    for raw in _WORD.findall(text or ""):
        lowered = raw.lower()
        if lowered in _STOPWORDS:
            continue
        if len(lowered) >= MIN_TERM_LEN:
            tokens.add(lowered)
        elif len(lowered) == UPPER_ABBREV_LEN and raw.isupper():
            tokens.add(lowered)
    return tokens


def _sentences(text: str) -> list[str]:
    return [
        " ".join(sentence.split())
        for sentence in _SENTENCE.split(text or "")
        if sentence.strip()
    ]


def load_evidence(db_path: Path) -> dict[str, dict[str, Any]]:
    con = _connect(db_path)
    try:
        rows = con.execute(
            """
            SELECT e.id, e.source_version_id, e.text, e.section,
                   sv.run_id, sv.title
            FROM evidence e
            LEFT JOIN source_versions sv ON sv.id = e.source_version_id
            """
        ).fetchall()
    finally:
        con.close()
    evidence: dict[str, dict[str, Any]] = {}
    for row in rows:
        evidence[str(row[0])] = {
            "evidence_id": str(row[0]),
            "source_version_id": str(row[1]) if row[1] is not None else None,
            "text": row[2] or "",
            "section": row[3] or "",
            "run_id": str(row[4]) if row[4] is not None else None,
            "title": row[5] or "",
        }
    return evidence


def _best_candidate(
    claim_tokens: set[str],
    pool: list[dict[str, Any]],
) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    for item in pool:
        shared = sorted(claim_tokens & item["tokens"])
        if len(shared) < MIN_SHARED_TERMS:
            continue
        candidate = {**item, "shared_terms": shared}
        if best is None:
            best = candidate
            continue
        if (len(shared), ) > (len(best["shared_terms"]), ):
            best = candidate
        elif len(shared) == len(best["shared_terms"]):
            if (item["evidence_id"], item["sentence_index"]) < (
                best["evidence_id"],
                best["sentence_index"],
            ):
                best = candidate
    return best


def build_hard_negatives(
    packet_path: Path, db_path: Path
) -> dict[str, Any]:
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    claims = packet["claims"]
    evidence = load_evidence(db_path)

    candidates: list[dict[str, Any]] = []
    no_candidate: list[dict[str, Any]] = []
    by_task: dict[str, dict[str, int]] = {}

    for claim in claims:
        claim_id = str(claim["claim_id"])
        task_id = str(claim["task_id"])
        run_id = str(claim["run_id"])
        claimed_id = str(claim["evidence_id"])
        claimed = evidence.get(claimed_id)

        task_bucket = by_task.setdefault(task_id, {"claims": 0, "with_candidate": 0, "no_candidate": 0})
        task_bucket["claims"] += 1

        if claimed is None:
            no_candidate.append(
                {
                    "claim_id": claim_id,
                    "task_id": task_id,
                    "reason": "cited evidence id not found in the read-only database",
                }
            )
            task_bucket["no_candidate"] += 1
            continue

        claim_tokens = _tokens(str(claim["claim_text"]))
        same_sv_pool: list[dict[str, Any]] = []
        cross_sv_pool: list[dict[str, Any]] = []
        for row in evidence.values():
            if row["run_id"] != run_id:
                continue
            if row["evidence_id"] == claimed_id:
                continue
            sentences = _sentences(row["text"])
            for index, sentence in enumerate(sentences):
                entry = {
                    "evidence_id": row["evidence_id"],
                    "source_version_id": row["source_version_id"],
                    "source_title": row["title"],
                    "sentence_index": index,
                    "sentence": sentence,
                    "tokens": _tokens(sentence),
                }
                if row["source_version_id"] == claimed["source_version_id"]:
                    same_sv_pool.append(entry)
                else:
                    cross_sv_pool.append(entry)

        chosen = _best_candidate(claim_tokens, same_sv_pool)
        selection_rule = (
            "same-source-version: same run, cited evidence excluded, "
            "shared >= 2 content terms (preferred tier)"
        )
        if chosen is None:
            chosen = _best_candidate(claim_tokens, cross_sv_pool)
            selection_rule = (
                "cross-source-version fallback: same run, cited evidence "
                "excluded, shared >= 2 content terms"
            )

        if chosen is None:
            no_candidate.append(
                {
                    "claim_id": claim_id,
                    "task_id": task_id,
                    "reason": "no same-run evidence sentence outside the cited "
                    "evidence shares >= 2 content terms with the claim",
                }
            )
            task_bucket["no_candidate"] += 1
            continue

        candidates.append(
            {
                "claim_id": claim_id,
                "task_id": task_id,
                "claim_text": claim["claim_text"],
                "claimed_evidence": {
                    "evidence_id": claimed_id,
                    "evidence_text": claim["evidence_text"],
                    "source_title": claim["source_title"],
                },
                "hard_negative_evidence": chosen["sentence"],
                "hard_negative_evidence_id": chosen["evidence_id"],
                "hard_negative_source_title": chosen["source_title"],
                "shared_terms": chosen["shared_terms"],
                "selection_rule": selection_rule,
                "expected": "insufficient",
                "needs_adjudication": True,
            }
        )
        task_bucket["with_candidate"] += 1

    shared_counts = [len(item["shared_terms"]) for item in candidates]
    stats = {
        "shared_terms_min": min(shared_counts) if shared_counts else None,
        "shared_terms_max": max(shared_counts) if shared_counts else None,
        "shared_terms_mean": round(sum(shared_counts) / len(shared_counts), 2)
        if shared_counts
        else None,
    }
    notes = [
        "Candidates are same-run sentences that share topic vocabulary with "
        "the claim; shared terms indicate topical overlap only, not that the "
        "sentence is insufficient or contradictory.",
        "Every item needs human adjudication (needs_adjudication=true); do "
        "not treat these as proven negatives and do not compute precision or "
        "recall from this file.",
        "The cited evidence sentence itself is excluded; same source-version "
        "candidates are preferred, cross-source-version sentences used as a "
        "fallback within the same run.",
        "No API call and no support judgment were made while building this "
        "file; the database was opened read-only.",
        f"{len(no_candidate)} claim(s) had no qualifying candidate and are "
        "listed under no_candidate; weak candidates were not substituted.",
    ]

    return {
        "schema": "p3c-hard-negatives-v1",
        "n": len(candidates),
        "no_candidate": no_candidate,
        "by_task": dict(sorted(by_task.items())),
        "stats": stats,
        "notes": notes,
        "items": candidates,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    result = build_hard_negatives(args.packet, args.db)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary = {
        "schema": result["schema"],
        "n": result["n"],
        "no_candidate": len(result["no_candidate"]),
        "by_task": result["by_task"],
        "stats": result["stats"],
        "out": str(args.out),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
