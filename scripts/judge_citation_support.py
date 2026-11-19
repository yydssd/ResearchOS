"""P1 citation-support judge packet builder for the frozen round-3 bench.

This module turns the read-only round-3 benchmark database into deterministic
judge packets, a double/single judging split, error-evidence contrast pairs,
and an aggregation report. It performs no network access and reads no provider
configuration: every input comes from the local SQLite database, every output
is a local JSON file.

Caliber lock
------------
The frozen bench holds 1,004 claims = 921 SUPPORTED + 83 UNSUPPORTED. The
``citation_support`` metric is claim-level with denominator **921**; the 1,007
SUPPORTS relations feed only the ``citation_locatability`` subtable and never
enter :func:`score`'s ``n``. Judging split is 200 double + 721 single.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path

ANNOTATOR_IDENTITY = "model-annotated, annotator model identity unavailable"
DEFAULT_JUDGE_MODEL = "deepseek-flash"
LABELS: tuple[str, ...] = ("supported", "partial", "unsupported", "unclear")
WILSON_Z = 1.96
RELATION_SUPPORTS = "SUPPORTS"


# --------------------------------------------------------------------------- #
# Database access (read-only everywhere)
# --------------------------------------------------------------------------- #


def _connect(db_path: str | Path) -> sqlite3.Connection:
    """Open the bench database through a read-only URI connection."""
    uri = f"file:{Path(db_path).resolve().as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


def _load_task_map(con: sqlite3.Connection) -> dict[str, str]:
    """Map each BUILD_CLAIM claim id to its originating task id."""
    mapping: dict[str, str] = {}
    rows = con.execute(
        "SELECT id, output_ids FROM tasks WHERE task_type = 'BUILD_CLAIM'"
    ).fetchall()
    for task_id, output_ids in rows:
        for claim_id in json.loads(output_ids or "[]"):
            mapping[claim_id] = task_id
    return mapping


def _load_evidence(con: sqlite3.Connection) -> dict[str, dict[str, object]]:
    """Load every evidence row joined to its source version and full chunk."""
    rows = con.execute(
        """
        SELECT e.id            AS evidence_id,
               e.source_version_id AS source_version_id,
               e.text          AS evidence_text,
               e.section       AS evidence_section,
               e.char_start    AS char_start,
               e.char_end      AS char_end,
               e.chunk_id      AS chunk_id,
               c.text          AS chunk_text,
               c.section       AS chunk_section,
               sv.title        AS source_title,
               sv.local_path   AS source_local_path,
               sv.run_id       AS run_id
        FROM evidence e
        LEFT JOIN chunks c ON c.id = e.chunk_id
        LEFT JOIN source_versions sv ON sv.id = e.source_version_id
        """
    ).fetchall()
    evidence: dict[str, dict[str, object]] = {}
    for row in rows:
        record = {
            "evidence_id": row[0],
            "source_version_id": row[1],
            "evidence_text": row[2] or "",
            "section": row[3] if row[3] is not None else (row[8] or ""),
            "char_start": row[4],
            "char_end": row[5],
            "chunk_id": row[6],
            "source_excerpt": row[7] or "",
            "source_title": row[9] or "",
            "source_local_path": row[10] or "",
            "run_id": row[11],
        }
        evidence[row[0]] = record
    return evidence


def _evidence_packet(evidence: dict[str, object]) -> dict[str, object]:
    """Project one evidence record into the judge-facing packet shape."""
    return {
        "evidence_id": evidence["evidence_id"],
        "evidence_text": evidence["evidence_text"],
        "source_title": evidence["source_title"],
        "section": evidence["section"],
        "char_start": evidence["char_start"],
        "char_end": evidence["char_end"],
        "source_local_path": evidence["source_local_path"],
        "source_excerpt": evidence["source_excerpt"],
    }


# --------------------------------------------------------------------------- #
# Packet assembly
# --------------------------------------------------------------------------- #


def collect_claims(db_path: str | Path) -> list[dict[str, object]]:
    """Return the 921 SUPPORTED claims as judge packets, stably sorted.

    Every packet carries the required judge fields; ``source_excerpt`` is the
    complete chunk (not a truncated window) and embeds the evidence text.
    UNSUPPORTED claims never enter the packet.
    """
    con = _connect(db_path)
    try:
        task_map = _load_task_map(con)
        evidence = _load_evidence(con)
        relations: dict[str, list[str]] = {}
        for claim_id, evidence_id, relation in con.execute(
            "SELECT claim_id, evidence_id, relation FROM claim_evidence_relations"
        ):
            if relation == RELATION_SUPPORTS:
                relations.setdefault(claim_id, []).append(evidence_id)

        rows = con.execute(
            """
            SELECT id, run_id, text, status
            FROM claims
            WHERE status = 'SUPPORTED'
            ORDER BY run_id, id
            """
        ).fetchall()

        packets: list[dict[str, object]] = []
        for claim_id, run_id, claim_text, status in rows:
            ev_ids = sorted(relations.get(claim_id, []))
            if not ev_ids:
                continue
            main_id = ev_ids[0]
            main = evidence[main_id]
            all_evidence = [_evidence_packet(evidence[ev_id]) for ev_id in ev_ids]
            packets.append(
                {
                    "run_id": run_id,
                    "task_id": task_map[claim_id],
                    "claim_id": claim_id,
                    "claim_text": claim_text or "",
                    "evidence_id": main_id,
                    "evidence_text": main["evidence_text"],
                    "source_title": main["source_title"],
                    "section": main["section"],
                    "char_start": main["char_start"],
                    "char_end": main["char_end"],
                    "source_local_path": main["source_local_path"],
                    "source_excerpt": main["source_excerpt"],
                    "status": status,
                    "all_evidence": all_evidence,
                }
            )
        return packets
    finally:
        con.close()


def collect_relations(db_path: str | Path) -> list[dict[str, str]]:
    """Return the 1,007-row locatability subtable (side table only).

    These relations do not widen the claim-level denominator used by
    :func:`score`; they exist solely for the citation_locatability view.
    """
    con = _connect(db_path)
    try:
        rows = con.execute(
            """
            SELECT claim_id, evidence_id, relation
            FROM claim_evidence_relations
            ORDER BY claim_id, evidence_id
            """
        ).fetchall()
        return [
            {"claim_id": claim_id, "evidence_id": evidence_id, "relation": relation}
            for claim_id, evidence_id, relation in rows
        ]
    finally:
        con.close()


def main_evidence(claim: dict[str, object]) -> str:
    """Return the main evidence id: the smallest id among SUPPORTS evidence.

    The smallest id is a stable, tie-free choice: evidence ids are unique and
    the relation set is fixed by the frozen bench, so repeated calls on the
    same packet return the same identifier.
    """
    all_evidence = claim.get("all_evidence") or []
    return min(str(item["evidence_id"]) for item in all_evidence)


# --------------------------------------------------------------------------- #
# Batch writing and judging split
# --------------------------------------------------------------------------- #


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _header() -> dict[str, str]:
    return {
        "annotator": ANNOTATOR_IDENTITY,
        "judge_model": DEFAULT_JUDGE_MODEL,
    }


def build_batches(
    db_path: str | Path,
    out_dir: str | Path,
    batch_size: int = 100,
) -> list[Path]:
    """Split the 921 packets into deterministic batches and blind copies.

    Writes ``batch_001.json`` ... under ``out_dir`` (each at most
    ``batch_size``, no loss or duplication) plus two identical blind copies
    ``judge_A.json`` and ``judge_B.json``. Two back-to-back runs produce
    byte-identical files.
    """
    claims = collect_claims(db_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    batch_paths: list[Path] = []
    for index, start in enumerate(range(0, len(claims), batch_size), start=1):
        batch = claims[start : start + batch_size]
        path = out / f"batch_{index:03d}.json"
        _write_json(path, {**_header(), "claims": batch})
        batch_paths.append(path)

    full_packet = {**_header(), "claims": claims}
    _write_json(out / "judge_A.json", full_packet)
    _write_json(out / "judge_B.json", full_packet)
    return batch_paths


def split_judging(
    claims: list[dict[str, object]], double_n: int = 200
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Partition packets into double-judged and single-judged lists.

    Deterministic on the stable claim order: the first ``double_n`` packets
    are judged by both annotators, the remainder by one. The two lists are
    disjoint, their union is the full packet set, and order is preserved.
    """
    double = claims[:double_n]
    single = claims[double_n:]
    return list(double), list(single)


# --------------------------------------------------------------------------- #
# Contrast pairs (wrong evidence from another source of the same task)
# --------------------------------------------------------------------------- #


def _evidence_pool_by_run(
    con: sqlite3.Connection,
) -> dict[str, list[dict[str, object]]]:
    pool: dict[str, list[dict[str, object]]] = {}
    rows = con.execute(
        """
        SELECT e.id, e.source_version_id, e.text, e.section,
               e.char_start, e.char_end, e.chunk_id,
               c.text AS chunk_text, c.section AS chunk_section,
               sv.title, sv.local_path, sv.run_id
        FROM evidence e
        LEFT JOIN chunks c ON c.id = e.chunk_id
        LEFT JOIN source_versions sv ON sv.id = e.source_version_id
        """
    ).fetchall()
    for row in rows:
        record = {
            "evidence_id": row[0],
            "source_version_id": row[1],
            "evidence_text": row[2] or "",
            "section": row[3] if row[3] is not None else (row[8] or ""),
            "char_start": row[4],
            "char_end": row[5],
            "source_excerpt": row[7] or "",
            "source_title": row[9] or "",
            "source_local_path": row[10] or "",
            "run_id": row[11],
        }
        pool.setdefault(row[11], []).append(record)
    for run_id in pool:
        pool[run_id].sort(key=lambda item: str(item["evidence_id"]))
    return pool


def build_contrast_pairs(
    db_path: str | Path, out_dir: str | Path, n: int = 50
) -> list[dict[str, object]]:
    """Build deterministic wrong-evidence contrast pairs.

    Each pair keeps the claim's claimed evidence and substitutes a wrong
    evidence drawn from the same task/run but a different source version;
    every pair is labelled ``expected="unsupported"``.
    """
    con = _connect(db_path)
    try:
        task_map = _load_task_map(con)
        pool = _evidence_pool_by_run(con)
        claims = collect_claims(db_path)

        pairs: list[dict[str, object]] = []
        for claim in claims:
            if len(pairs) >= n:
                break
            run_id = str(claim["run_id"])
            task_id = str(claim["task_id"])
            claimed_id = str(claim["evidence_id"])
            claimed_sv = None
            for candidate in pool.get(run_id, []):
                if candidate["evidence_id"] == claimed_id:
                    claimed_sv = candidate["source_version_id"]
                    break

            wrong = next(
                (
                    item
                    for item in pool.get(run_id, [])
                    if item["source_version_id"] != claimed_sv
                    and item["evidence_id"] != claimed_id
                ),
                None,
            )
            if wrong is None:
                continue

            claimed_packet = {
                "evidence_id": claimed_id,
                "task_id": task_id,
                "source_title": claim["source_title"],
                "source_local_path": claim["source_local_path"],
                "evidence_text": claim["evidence_text"],
                "section": claim["section"],
                "source_excerpt": claim["source_excerpt"],
            }
            wrong_packet = {
                "evidence_id": wrong["evidence_id"],
                "task_id": task_id,
                "source_title": wrong["source_title"],
                "source_local_path": wrong["source_local_path"],
                "evidence_text": wrong["evidence_text"],
                "section": wrong["section"],
                "source_excerpt": wrong["source_excerpt"],
            }
            pairs.append(
                {
                    "claim_id": claim["claim_id"],
                    "task_id": task_id,
                    "run_id": run_id,
                    "claim_text": claim["claim_text"],
                    "claimed_evidence": claimed_packet,
                    "wrong_evidence": wrong_packet,
                    "expected": "unsupported",
                }
            )

        out = Path(out_dir)
        _write_json(out / "contrast_pairs.json", {**_header(), "pairs": pairs})
        return pairs
    finally:
        con.close()


# --------------------------------------------------------------------------- #
# Aggregation
# --------------------------------------------------------------------------- #


def _wilson_ci(p: float, n: int, z: float = WILSON_Z) -> dict[str, float]:
    """Wilson 95% CI, no continuity correction."""
    if n == 0:
        return {"low": 0.0, "high": 0.0}
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return {"low": max(0.0, center - half), "high": min(1.0, center + half)}


def _cohens_kappa(pairs: list[tuple[str, str]]) -> float:
    """Cohen's kappa over the four judge labels.

    The class set is the four LABELS; marginal totals are counted only over
    the paired double-judged rows where both annotators returned a label.
    """
    if not pairs:
        return 0.0
    n = len(pairs)
    observed = sum(1 for a, b in pairs if a == b) / n
    left = {label: 0 for label in LABELS}
    right = {label: 0 for label in LABELS}
    for a, b in pairs:
        left[a] = left.get(a, 0) + 1
        right[b] = right.get(b, 0) + 1
    chance = sum(left[label] * right[label] for label in LABELS) / (n * n)
    if chance >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - chance) / (1 - chance)


def _strata(
    rows: list[dict[str, object]], key: str
) -> dict[str, dict[str, object]]:
    strata: dict[str, dict[str, object]] = {}
    for row in rows:
        slot = strata.setdefault(
            str(row[key]), {"n": 0, "supported": 0, "partial": 0}
        )
        slot["n"] += 1
        if row["label"] == "supported":
            slot["supported"] += 1
        elif row["label"] == "partial":
            slot["partial"] += 1
    for slot in strata.values():
        total = slot["n"]
        slot["strict"] = slot["supported"] / total if total else 0.0
        slot["lenient"] = (
            (slot["supported"] + slot["partial"]) / total if total else 0.0
        )
    return dict(sorted(strata.items()))


def score(
    judge_a: dict[str, str],
    judge_b: dict[str, str],
    labels: list[dict[str, object]],
) -> dict[str, object]:
    """Aggregate judge labels into the citation-support report.

    Denominator is the claim-level count in ``labels`` (921 for the frozen
    bench); relation rows never inflate it. Double-judged rows are merged by
    keeping A's label and recording agreement (disagreement keeps A and marks
    ``agree=False``); single-judged rows carry the unique label directly.
    """
    rows: list[dict[str, object]] = []
    paired: list[tuple[str, str]] = []

    for label in labels:
        claim_id = str(label["claim_id"])
        judging = str(label.get("judging", "single"))
        label_a = judge_a.get(claim_id)
        label_b = judge_b.get(claim_id)

        if judging == "double":
            agree = label_a is not None and label_a == label_b
            merged = label_a
            if label_a is not None and label_b is not None:
                paired.append((label_a, label_b))
        else:
            agree = None
            merged = label_a

        rows.append(
            {
                "claim_id": claim_id,
                "task_id": label.get("task_id"),
                "run_id": label.get("run_id"),
                "judging": judging,
                "label": merged,
                "agree": agree,
                "judge_b": label_b,
            }
        )

    n = len(rows)
    supported = sum(1 for row in rows if row["label"] == "supported")
    partial = sum(1 for row in rows if row["label"] == "partial")
    strict = supported / n if n else 0.0
    lenient = (supported + partial) / n if n else 0.0

    note_parts = [
        "Claim-level citation-support rate; the SUPPORTS relation subtable "
        "is excluded from the denominator."
    ]
    if n < 200:
        note_parts.append(
            f"Small sample (n={n} < 200): prevalence is low and unstable, so "
            "agreement and kappa estimates are sensitive to class mix; treat "
            "them as floor checks rather than precise rates."
        )

    return {
        "model": DEFAULT_JUDGE_MODEL,
        "n": n,
        "strict": strict,
        "lenient": lenient,
        "wilson_ci": _wilson_ci(strict, n),
        "kappa": _cohens_kappa(paired),
        "per_task": _strata(rows, "task_id"),
        "per_run": _strata(rows, "run_id"),
        "rows": rows,
        "note": " ".join(note_parts),
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build deterministic citation-support judge packets."
    )
    parser.add_argument("--db", type=Path, required=True, help="bench database (read-only)")
    parser.add_argument("--out", type=Path, required=True, help="output directory")
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--double-n", type=int, default=200)
    parser.add_argument("--contrast-n", type=int, default=50)
    parser.add_argument("--model", default=DEFAULT_JUDGE_MODEL)
    args = parser.parse_args(argv)

    args.out.mkdir(parents=True, exist_ok=True)

    claims = collect_claims(args.db)
    batch_paths = build_batches(args.db, args.out, batch_size=args.batch_size)
    double, single = split_judging(claims, double_n=args.double_n)
    pairs = build_contrast_pairs(args.db, args.out, n=args.contrast_n)

    split_payload = {
        **_header(),
        "judge_model": args.model,
        "double": [item["claim_id"] for item in double],
        "single": [item["claim_id"] for item in single],
    }
    _write_json(args.out / "judge_split.json", split_payload)

    print(f"claims={len(claims)} batches={len(batch_paths)} "
          f"double={len(double)} single={len(single)} pairs={len(pairs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
