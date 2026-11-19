"""Offline audit of the P8 round4 memo artifacts.

Reads the five round4 memos and the scorecard, and reports the structural
facts that the scorecard alone hides: how much of the memo is a claim ledger,
how often a "claim" is literally the evidence sentence, how repetitive the
claims are, and how the conclusion is constructed.  Does not call any API.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCORECARD = DEFAULT_ROOT / "reports" / "bench-p8-round4" / "scorecard.json"
DEFAULT_MEMO_DIR = DEFAULT_ROOT / "reports" / "bench-p8-round4" / "memos"
DEFAULT_OUT = DEFAULT_ROOT / "reports" / "p8-closeout-p8-real" / "artifact_audit.json"

_CLAIM_RE = re.compile(r"^\*\*Claim:\*\*\s*(.*)$", re.M)
_EVIDENCE_HEAD_RE = re.compile(r"^\*\*Evidence:\*\*\s*$", re.M)
_FINDING_RE = re.compile(r"^## Finding\b", re.M)
_HEADING_RE = re.compile(r"^#{1,6}\s", re.M)
_SOURCE_SUFFIX_RE = re.compile(r"\s*_\(source .*$")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _sentence_count(text: str) -> int:
    if not text.strip():
        return 0
    # Split on sentence terminators, but keep decimals such as 84.0 intact.
    parts = re.split(r"(?<=[.!?。！？])\s+", text.strip())
    return len([p for p in parts if p.strip()])


def _extract_conclusion(markdown: str) -> str:
    match = re.search(
        r"^# Executive Conclusion\s*\n(.*?)(?=^#\s)",
        markdown,
        re.M | re.S,
    )
    return match.group(1).strip() if match else ""


def _extract_claims(markdown: str) -> list[str]:
    return [m.group(1).strip() for m in _CLAIM_RE.finditer(markdown)]


def _extract_first_evidence(markdown: str) -> list[str]:
    """Return the first evidence bullet for each `## Finding` block."""
    evidence: list[str] = []
    for block in re.split(r"^## Finding\b.*$", markdown, flags=re.M)[1:]:
        head = _EVIDENCE_HEAD_RE.search(block)
        if not head:
            evidence.append("")
            continue
        tail = block[head.end():]
        first = ""
        for line in tail.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("- "):
                first = line[2:].strip()
                break
            if line.startswith("#"):
                break
        first = _SOURCE_SUFFIX_RE.sub("", first).strip()
        if first in {"_None._", "None.", "_None_"}:
            first = ""
        evidence.append(first)
    return evidence


def _audit_memo(path: Path, facts_den: int | None) -> dict[str, Any]:
    markdown = path.read_text(encoding="utf-8")
    claims = _extract_claims(markdown)
    evidence = _extract_first_evidence(markdown)
    conclusion = _extract_conclusion(markdown)
    statuses = re.findall(r"^- Status:\s*(\w+)", markdown, flags=re.M)
    supported_claims = sum(1 for status in statuses if status == "SUPPORTED")
    unsupported_claims = sum(1 for status in statuses if status == "UNSUPPORTED")
    normalized_claims = [_norm(c) for c in claims if c]
    unique = len(set(normalized_claims))
    duplicate_rate = 1 - (unique / len(normalized_claims)) if normalized_claims else None

    paired = list(zip(claims, evidence))
    comparable = [(c, e) for c, e in paired if c and e]
    identical = sum(1 for c, e in comparable if _norm(c) == _norm(e))
    identity_rate = identical / len(comparable) if comparable else None
    identity_rate_all = identical / len(claims) if claims else None

    return {
        "task_id": path.parent.name,
        "run_id": path.stem,
        "path": str(path),
        "chars": len(markdown),
        "bytes": path.stat().st_size,
        "lines": len(markdown.splitlines()),
        "headings": len(_HEADING_RE.findall(markdown)),
        "findings": len(_FINDING_RE.findall(markdown)),
        "claims": len(claims),
        "supported_claims": supported_claims,
        "unsupported_claims": unsupported_claims,
        "evidence_blocks": len([e for e in evidence if e]),
        "claim_evidence_pairs": len(comparable),
        "claim_equals_evidence": identical,
        "claim_equals_evidence_rate": identity_rate,
        "claim_equals_evidence_rate_all_claims": identity_rate_all,
        "unique_claims": unique,
        "duplicate_claims": len(normalized_claims) - unique,
        "duplicate_claim_rate": duplicate_rate,
        "claims_per_fact": (len(claims) / facts_den) if facts_den else None,
        "conclusion": conclusion,
        "conclusion_sentences": _sentence_count(conclusion),
        "conclusion_claim_coverage": None,  # filled from scorecard if present
    }


def _load_scorecard(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scorecard", type=Path, default=DEFAULT_SCORECARD)
    parser.add_argument("--memo-dir", type=Path, default=DEFAULT_MEMO_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    scorecard = _load_scorecard(args.scorecard)
    results = scorecard.get("results", [])
    by_run: dict[str, dict[str, Any]] = {}
    for result in results:
        sc = result.get("scorecard", {})
        if sc.get("variant") != "researchos":
            continue
        run_id = result.get("run_id") or sc.get("run_id")
        if run_id:
            by_run[run_id] = result

    memos = sorted(args.memo_dir.glob("*/*.md"))
    records: list[dict[str, Any]] = []
    for path in memos:
        info = by_run.get(path.stem, {})
        sc = info.get("scorecard", {})
        completeness = sc.get("metrics", {}).get("citation_completeness", {})
        facts_den = completeness.get("denominator") if completeness else None
        record = _audit_memo(path, facts_den)
        coverage = sc.get("metrics", {}).get("conclusion_claim_coverage", {})
        record["conclusion_claim_coverage"] = coverage.get("value")
        record["memo_chars_scorecard"] = sc.get("cost", {}).get("memo_chars", {}).get("value")
        record["cost_usd"] = sc.get("cost", {}).get("cost_usd", {}).get("value")
        record["llm_calls"] = sc.get("cost", {}).get("llm_calls", {}).get("value")
        record["llm_total_tokens"] = sc.get("cost", {}).get("llm_total_tokens", {}).get("value")
        records.append(record)

    total_claims = sum(r["claims"] for r in records)
    total_pairs = sum(r["claim_evidence_pairs"] for r in records)
    total_identical = sum(r["claim_equals_evidence"] for r in records)
    total_unique = sum(r["unique_claims"] for r in records)
    total_duplicates = total_claims - total_unique

    aggregate = {
        "memo_count": len(records),
        "total_claims": total_claims,
        "total_supported_claims": sum(r["supported_claims"] for r in records),
        "total_unsupported_claims": sum(r["unsupported_claims"] for r in records),
        "total_claim_evidence_pairs": total_pairs,
        "claim_equals_evidence": total_identical,
        "claim_equals_evidence_rate": (total_identical / total_pairs) if total_pairs else None,
        "claim_equals_evidence_rate_all_claims": (total_identical / total_claims) if total_claims else None,
        "total_unique_claims": total_unique,
        "duplicate_claims": total_duplicates,
        "duplicate_claim_rate": (total_duplicates / total_claims) if total_claims else None,
        "total_chars": sum(r["chars"] for r in records),
        "avg_chars_per_memo": (sum(r["chars"] for r in records) / len(records)) if records else None,
        "total_conclusion_sentences": sum(r["conclusion_sentences"] for r in records),
        "scorecard_memo_chars_sum": sum((r["memo_chars_scorecard"] or 0) for r in records),
        "llm_calls_sum": sum((r["llm_calls"] or 0) for r in records),
        "llm_total_tokens_sum": sum((r["llm_total_tokens"] or 0) for r in records),
    }

    payload = {
        "schema_version": "1",
        "generated_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "scorecard_path": str(args.scorecard),
        "memo_dir": str(args.memo_dir),
        "aggregate": aggregate,
        "memos": records,
        "interpretation": {
            "claim_ledger_not_report": (
                "Each memo is a claim/evidence ledger: findings, claims, scope, "
                "conditions, status and evidence blocks. Do not read `memo_chars` "
                "as the length of a synthesized report."
            ),
            "constructional_identity": (
                "A high claim==evidence rate means citation_support is largely "
                "measuring that the quoted sentence is the cited sentence, not "
                "that a synthesized claim is supported."
            ),
            "conclusion_is_aggregate": (
                "The executive conclusion is two aggregate-count sentences in "
                "each round4 memo; conclusion_claim_coverage=2/2 is near-degenerate."
            ),
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["aggregate"], ensure_ascii=False, indent=2))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
