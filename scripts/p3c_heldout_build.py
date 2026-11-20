"""P3c held-out packet builder (W3): build a blind annotation packet from
freshly rendered reports that were never used for dev / judge tuning.

Scope
-----
* Input: a directory of rendered task reports (``summary.json`` + ``{task_id}.md``
  finding lines, same shape consumed by ``judge_report_support``) and a read-only
  evidence DB.
* Output: ``packet.json`` / ``annotation_sheet.csv`` / ``overlap_report.json`` /
  ``leak_scan.json`` under ``docs/evaluation/p3c_heldout/``.

Discipline
----------
* 0 API: no provider key is read, no model call, no network; the DB is opened
  ``mode=ro``.  No judge output, no gold label, no annotator label is written.
* The 14 dev-packet fields are preserved verbatim; held-out-only fields are added
  on top.  Dev packet ``docs/evaluation/p3c_expand/packet.json`` is read only for
  dedup and is never modified.

Usage
-----
    python scripts/p3c_heldout_build.py build \
        --report-dir reports/p8-closeout-p3c \
        --db reports/bench-p8-round4/bench.db \
        --out docs/evaluation/p3c_heldout
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import judge_report_support as jrs  # noqa: E402

DB_PATH = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports" / "p8-closeout-p3c"
DEFAULT_OUT = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout"
DEV_PACKET = REPO_ROOT / "docs" / "evaluation" / "p3c_expand" / "packet.json"

# The 14 fields carried over from the dev packet, unchanged.
REQUIRED_FIELDS = (
    "claim_id",
    "claim_text",
    "evidence_id",
    "evidence_text",
    "source_title",
    "source_excerpt",
    "source_local_path",
    "task_id",
    "report_index",
    "report_mode",
    "run_id",
    "section",
    "char_start",
    "char_end",
)

# Held-out-only fields appended after the 14.
CONTEXT_FIELDS = ("context_before", "context_sentence", "context_after", "context_missing")
RISK_FIELDS = ("risk_tags", "risk_score")
DUPLICATE_FIELD = "duplicate_of"

# Forbidden anywhere in packet.json: label-bearing keys and label literals.
# Membership is exact-match on key names, so ``risk_score`` (a risk ranking, not
# a label) is permitted while a bare ``score`` key is not.
FORBIDDEN_KEYS = {
    "label",
    "labels",
    "labels_user",
    "labels_subagent",
    "labels_independent",
    "reason",
    "gold",
    "expected",
    "verdict",
    "score",
    "judge",
    "judge_id",
    "annotation",
}
FORBIDDEN_LITERALS = {"supported", "partial", "unsupported", "unclear"}

HEDGE_PREFIXES = ("the cited evidence indicates that",)
_WORD = re.compile(r"[a-z0-9]+")

# --- deterministic risk-tag rules -------------------------------------------
FOOTNOTE_RE = re.compile(r"\[\d+\]|\bcorrection\b|\berratum\b|\bincorrect\b|注", re.I)
TRADEOFF_RE = re.compile(
    r"trade[- ]off|at the cost of|at the expense of|\bexpense of\b"
    r"|however[^.]{0,100}degraded|degraded[^.]{0,100}however",
    re.I,
)
QUALIFIER_RE = re.compile(
    r"\b(?:steps|configuration|precision|split|noise|setting|settings)\b", re.I
)
TABLE_FIG_RE = re.compile(r"\b(?:table|fig(?:ure)?)\s*\d+", re.I)

RISK_TAG_WEIGHTS: dict[str, int] = {
    "footnote": 1,
    "trade-off": 1,
    "qualifier": 1,
    "table": 1,
    "cross-source": 1,
    "verbatim": 2,
}

VERBATIM_THRESHOLD = 0.90
CONTEXT_LIMIT = 300
DEFAULT_DUP_RATIO = 0.12
DEFAULT_SEED = 20261120


# --- text normalization / similarity ----------------------------------------
def normalize_text(text: str) -> str:
    """Normalize a claim for dedup: lowercase, strip hedges, keep words.

    Must stay compatible with ``p3c_expand_build.normalize_text`` so dev
    overlap detection matches the dev packet's own normalization.
    """
    t = " ".join(str(text).lower().split())
    for prefix in HEDGE_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):].strip()
    return " ".join(_WORD.findall(t))


def _similarity(a: str, b: str) -> float:
    na, nb = normalize_text(a), normalize_text(b)
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


# --- deterministic sentence splitting (no model) -----------------------------
def sentence_split(text: str) -> list[str]:
    """Split source prose into sentences on terminal punctuation / newlines.

    Deliberately simple and deterministic: lines first, then a lookbehind for
    ``.``/``!``/``?`` before a capital, digit, bracket or parenthesis.
    """
    if not text:
        return []
    out: list[str] = []
    for line in str(text).splitlines():
        line = line.strip()
        if not line:
            continue
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[\(])", line)
        out.extend(part.strip() for part in parts if part.strip())
    return out


def build_context_window(evidence_text: str, chunk_text: str) -> dict[str, Any]:
    """Return ``context_before`` / ``context_sentence`` / ``context_after``.

    The evidence sentence is located deterministically inside the source chunk;
    if it cannot be located, the sentence itself is still carried, before/after
    are ``null`` and ``context_missing`` is flagged with a reason.
    """
    sentences = sentence_split(chunk_text or evidence_text)
    needle = normalize_text(evidence_text)
    index: int | None = None

    for i, sentence in enumerate(sentences):
        if normalize_text(sentence) == needle:
            index = i
            break
    if index is None:
        for i, sentence in enumerate(sentences):
            words = set(_WORD.findall(sentence.lower()))
            if set(needle.split()) and set(needle.split()) <= words:
                index = i
                break
    if index is None and sentences:
        best_index, best_ratio = None, 0.0
        for i, sentence in enumerate(sentences):
            ratio = SequenceMatcher(None, needle, normalize_text(sentence)).ratio()
            if ratio > best_ratio:
                best_index, best_ratio = i, ratio
        if best_ratio >= 0.75:
            index = best_index

    if index is None:
        return {
            "context_before": None,
            "context_sentence": " ".join(str(evidence_text).split()),
            "context_after": None,
            "context_missing": True,
            "context_missing_reason": "evidence sentence not located in source chunk",
        }

    before = sentences[index - 1] if index > 0 else None
    after = sentences[index + 1] if index + 1 < len(sentences) else None
    return {
        "context_before": before,
        "context_sentence": sentences[index],
        "context_after": after,
        "context_missing": False,
    }


# --- risk tags ---------------------------------------------------------------
def detect_risk_tags(
    *,
    claim_text: str,
    evidence_text: str,
    context_before: str | None,
    claim_source_title: str,
    evidence_source_title: str,
) -> list[str]:
    """Deterministic multi-select risk tags. Tags are flags, not labels."""
    tags: list[str] = []

    if FOOTNOTE_RE.search(claim_text) or FOOTNOTE_RE.search(evidence_text) or (
        context_before and FOOTNOTE_RE.search(context_before)
    ):
        tags.append("footnote")

    if TRADEOFF_RE.search(claim_text) or TRADEOFF_RE.search(evidence_text):
        tags.append("trade-off")

    if context_before and QUALIFIER_RE.search(context_before):
        tags.append("qualifier")

    if TABLE_FIG_RE.search(claim_text) or TABLE_FIG_RE.search(evidence_text):
        tags.append("table")

    if (
        claim_source_title.strip()
        and evidence_source_title.strip()
        and claim_source_title.strip() != evidence_source_title.strip()
    ):
        tags.append("cross-source")

    if _similarity(claim_text, evidence_text) >= VERBATIM_THRESHOLD:
        tags.append("verbatim")

    return sorted(tags)


def risk_score(tags: list[str]) -> int:
    """Weighted risk score used for over-sampling ordering (not a label)."""
    return sum(RISK_TAG_WEIGHTS.get(tag, 0) for tag in tags)


# --- dev dedup ---------------------------------------------------------------
def index_dev_claims(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Index dev claims by normalized claim text and evidence id."""
    by_text: dict[str, list[str]] = {}
    by_evidence: dict[str, list[str]] = {}
    for claim in claims:
        norm = normalize_text(str(claim["claim_text"]))
        by_text.setdefault(norm, []).append(str(claim["claim_id"]))
        by_evidence.setdefault(str(claim["evidence_id"]), []).append(
            str(claim["claim_id"])
        )
    return {"by_text": by_text, "by_evidence": by_evidence, "count": len(claims)}


def load_dev_index(dev_packet_path: Path) -> dict[str, Any]:
    """Read the dev packet (read only) and build the dedup index."""
    payload = json.loads(dev_packet_path.read_text(encoding="utf-8"))
    return index_dev_claims(payload.get("claims", []))


def _norm_hash(text: str) -> str:
    return hashlib.sha1(normalize_text(text).encode("utf-8")).hexdigest()[:16]


def dedup_against_dev(
    records: list[dict[str, Any]], dev_index: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Exclude records matching dev on normalized text OR evidence id."""
    kept: list[dict[str, Any]] = []
    overlaps: list[dict[str, Any]] = []
    for record in records:
        norm = normalize_text(record["claim_text"])
        text_hits = dev_index["by_text"].get(norm, [])
        ev_hits = dev_index["by_evidence"].get(str(record["evidence_id"]), [])
        reasons: list[str] = []
        if text_hits:
            reasons.append("text_match")
        if ev_hits:
            reasons.append("evidence_id_match")
        if reasons:
            overlaps.append(
                {
                    "claim_text": record["claim_text"],
                    "norm_hash": _norm_hash(record["claim_text"]),
                    "evidence_id": str(record["evidence_id"]),
                    "hit_dev_text_ids": text_hits,
                    "hit_dev_evidence_ids": ev_hits,
                    "reasons": reasons,
                }
            )
        else:
            kept.append(record)
    return kept, overlaps


# --- record construction -----------------------------------------------------
def record_from_finding(
    finding: dict[str, Any],
    evidence: dict[str, Any],
    *,
    task_id: str,
    run_id: str,
    report_mode: str,
) -> dict[str, Any]:
    """Build one held-out record from a parsed finding and its resolved evidence."""
    evidence_id = str(finding["evidence_id"])
    claim_text = str(finding["claim_text"])
    excerpt = jrs.centered_excerpt(str(evidence["evidence_text"]), str(evidence.get("chunk_text", "")))
    context = build_context_window(
        str(evidence["evidence_text"]), str(evidence.get("chunk_text", ""))
    )
    tags = detect_risk_tags(
        claim_text=claim_text,
        evidence_text=str(evidence["evidence_text"]),
        context_before=context["context_before"],
        claim_source_title=str(finding.get("source_title_in_report", "")),
        evidence_source_title=str(evidence["source_title"]),
    )
    record: dict[str, Any] = {
        "claim_id": f"ho:{task_id}:{int(finding['report_index']):02d}",
        "claim_text": claim_text,
        "evidence_id": evidence_id,
        "evidence_text": str(evidence["evidence_text"]),
        "source_title": str(evidence["source_title"]),
        "source_excerpt": excerpt,
        "source_local_path": str(evidence.get("source_local_path", "")),
        "task_id": task_id,
        "report_index": int(finding["report_index"]),
        "report_mode": report_mode,
        "run_id": run_id,
        "section": str(evidence.get("section", "")),
        "char_start": evidence.get("char_start"),
        "char_end": evidence.get("char_end"),
        **context,
        "risk_tags": tags,
        "risk_score": risk_score(tags),
    }
    return record


def collect_records(
    report_dir: Path, evidence: dict[str, dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Parse every rendered report in ``report_dir`` and resolve evidence.

    Returns ``(records, missing_evidence)``: findings whose evidence id cannot
    be resolved are dropped and listed separately, they never enter the packet.
    """
    summary_path = report_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    records: list[dict[str, Any]] = []
    missing_evidence: list[dict[str, str]] = []
    for task_id in sorted(summary):
        item = summary[task_id]
        if item.get("status") != "RENDERED":
            continue
        md_path = report_dir / f"{task_id}.md"
        if not md_path.exists():
            continue
        findings = jrs.parse_report_markdown(md_path.read_text(encoding="utf-8"))
        for finding in findings:
            ev = evidence.get(str(finding["evidence_id"]))
            if ev is None:
                missing_evidence.append(
                    {"task_id": task_id, "evidence_id": str(finding["evidence_id"])}
                )
                continue
            records.append(
                record_from_finding(
                    finding,
                    ev,
                    task_id=task_id,
                    run_id=str(item.get("run_id", "")),
                    report_mode=str(item.get("mode", "llm")),
                )
            )
    return records, missing_evidence


# --- blind duplicates ---------------------------------------------------------
def select_blind_duplicates(
    claims: list[dict[str, Any]], *, ratio: float, seed: int
) -> list[dict[str, Any]]:
    """Deterministically clone ``ratio`` of claims as blind repeat entries.

    Packet-internal id is ``dup:<original id>`` with ``duplicate_of`` pointing
    back; the annotation CSV masks the duplicate so the repeat is not visible.
    """
    sample_size = min(len(claims), round(len(claims) * ratio))
    ordered = sorted(claims, key=lambda c: c["claim_id"])
    chosen = random.Random(seed).sample(ordered, sample_size)
    duplicates: list[dict[str, Any]] = []
    for original in chosen:
        clone = dict(original)
        clone["claim_id"] = f"dup:{original['claim_id']}"
        clone["duplicate_of"] = original["claim_id"]
        duplicates.append(clone)
    return duplicates


# --- output writers ----------------------------------------------------------
def write_packet(claims: list[dict[str, Any]], out_dir: Path, source_db: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "report-citation-support-heldout-v1",
        "scope": "held-out report-level claim vs printed evidence citation; no labels included",
        "source_db": str(source_db),
        "claims": claims,
    }
    (out_dir / "packet.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())[:CONTEXT_LIMIT]


def write_sheet(claims: list[dict[str, Any]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "annotation_sheet.csv").open(
        "w", encoding="utf-8", newline=""
    ) as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "claim_id",
                "claim_text",
                "source_title",
                "evidence_text",
                "context_before",
                "context_sentence",
                "context_after",
                "label",
                "notes",
            ]
        )
        for claim in claims:
            # Blind repeat: the duplicate's internal id is masked in the CSV and
            # ``duplicate_of`` is never emitted as a column.
            visible_id = claim.get("duplicate_of", claim["claim_id"])
            writer.writerow(
                [
                    visible_id,
                    claim["claim_text"],
                    claim["source_title"],
                    claim["evidence_text"],
                    _csv_cell(claim.get("context_before")),
                    _csv_cell(claim.get("context_sentence")),
                    _csv_cell(claim.get("context_after")),
                    "",
                    "",
                ]
            )


def anti_leak_scan(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Scan packet records for label-bearing keys or label literals."""
    hits: list[str] = []
    for claim in claims:
        for key in claim:
            if key in FORBIDDEN_KEYS:
                hits.append(f"{claim['claim_id']}: forbidden key {key}")
        for key, value in claim.items():
            if isinstance(value, str) and value.strip() in FORBIDDEN_LITERALS:
                hits.append(f"{claim['claim_id']}: forbidden literal in {key}")
    raw = json.dumps({"claims": claims}, ensure_ascii=False)
    for literal in FORBIDDEN_LITERALS:
        if f'"{literal}"' in raw:
            hits.append(f"raw packet contains label literal \"{literal}\"")
    return {"forbidden_hits": hits, "clean": not hits}


def write_overlap_report(overlaps: list[dict[str, Any]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "p3c-heldout-dev-overlap-v1",
        "excluded_count": len(overlaps),
        "items": overlaps,
    }
    (out_dir / "overlap_report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build(
    report_dir: Path,
    db_path: Path,
    out_dir: Path,
    dev_packet: Path,
    *,
    dup_ratio: float = DEFAULT_DUP_RATIO,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    evidence = jrs.load_evidence(db_path)
    records, missing_evidence = collect_records(report_dir, evidence)
    dev_index = load_dev_index(dev_packet)
    kept, overlaps = dedup_against_dev(records, dev_index)

    duplicates = select_blind_duplicates(kept, ratio=dup_ratio, seed=seed)
    claims = kept + duplicates

    write_packet(claims, out_dir, db_path)
    write_sheet(claims, out_dir)
    write_overlap_report(overlaps, out_dir)
    scan = anti_leak_scan(claims)
    (out_dir / "leak_scan.json").write_text(
        json.dumps(scan, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    tag_counts: dict[str, int] = {}
    for claim in kept:
        for tag in claim["risk_tags"]:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    return {
        "source_reports": str(report_dir),
        "evidence_db": str(db_path),
        "dev_packet": str(dev_packet),
        "original_claims": len(kept),
        "blind_duplicates": len(duplicates),
        "excluded_by_dev_overlap": len(overlaps),
        "unresolved_evidence": len(missing_evidence),
        "risk_tag_counts": dict(sorted(tag_counts.items())),
        "duplicate_ratio": dup_ratio,
        "seed": seed,
        "leak_scan": scan,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build",))
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--db", type=Path, default=DB_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--dev-packet", type=Path, default=DEV_PACKET)
    parser.add_argument("--dup-ratio", type=float, default=DEFAULT_DUP_RATIO)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)

    summary = build(
        args.report_dir,
        args.db,
        args.out,
        args.dev_packet,
        dup_ratio=args.dup_ratio,
        seed=args.seed,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
