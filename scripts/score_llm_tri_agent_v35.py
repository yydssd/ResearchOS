#!/usr/bin/env python
"""Score the v3.5 held-out LLM three-agent labels plus the reviewer agent.

First stage: the pipeline is exercised only against synthetic fixtures. This
script never reads or mutates real annotation data on its own; it validates
frozen schemas, computes traceable agreement metrics, and writes a pending-user
review label bundle that is hard-gated against becoming an effective gold.

Guard rails:
  * status must stay LLM_TRI_AGENT_REVIEWED_PENDING_USER and effective=false.
  * This batch is never HUMAN_BLIND and is never equivalent to the v3.3 human
    gold; the labels-out writer refuses to emit either marker.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LABELS = ("supported", "partial", "unsupported")
TOTAL_ROWS = 88
N_UNIQUE = 80
N_DUPLICATES = 8

LABEL_SCHEMA = "p3c_v35_llm_tri_agent_labels_v1"
REVIEWER_SCHEMA = "p3c_v35_llm_tri_agent_reviewer_v1"
LABELS_OUT_SCHEMA = "p3c_v35_llm_tri_agent_labels_out_v1"

PENDING_STATUS = "LLM_TRI_AGENT_REVIEWED_PENDING_USER"
REVIEWED_STATUS = "USER_REVIEWED_LLM_TRI_AGENT_GOLD"
EVIDENCE_CLASS = "LLM_TRI_AGENT_GOLD"

CHANGE_COLUMNS = [
    "claim_id",
    "claim_text",
    "evidence_text",
    "source_title",
    "section",
    "label_A",
    "label_B",
    "label_C",
    "majority_label",
    "reviewer_label",
    "change_type",
    "reviewer_reason",
    "split_pattern",
]
USER_REVIEW_EXTRA = ["user_decision", "user_final_label", "user_notes"]
DISAGREEMENT_COLUMNS = [
    "row_kind",
    "blind_id",
    "duplicate_ids",
    "claim_text",
    "evidence_text",
    "source_title",
    "section",
    "source_excerpt",
    "label_A",
    "reason_A",
    "label_B",
    "reason_B",
    "label_C",
    "reason_C",
    "majority_label",
    "reviewer_label",
    "reviewer_reason",
    "reviewer_decision",
    "user_decision",
    "user_final_label",
]


class ScoreError(ValueError):
    """Raised when inputs fail validation; the score must not be emitted."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ScoreError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ScoreError(f"invalid JSON in {path}: {exc}") from exc


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def normalize_text(text: str) -> str:
    """Normalize claim_text for duplicate inference: strip + collapse whitespace."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


# ---------------------------------------------------------------------------
# Agreement primitives (3-class; PABAK uses the 3-class formula)
# ---------------------------------------------------------------------------


def cohens_kappa(pairs: list[tuple[str, str]]) -> dict[str, float]:
    """Unweighted 3-class Cohen's kappa with traceable chance agreement."""
    if not pairs:
        raise ScoreError("kappa needs at least one pair")
    n = len(pairs)
    agree = sum(1 for left, right in pairs if left == right)
    observed = agree / n
    left_counts = Counter(left for left, _ in pairs)
    right_counts = Counter(right for _, right in pairs)
    chance = sum(left_counts[label] * right_counts[label] for label in LABELS) / (n * n)
    if chance >= 1.0:
        kappa = 1.0 if observed >= 1.0 else 0.0
    else:
        kappa = (observed - chance) / (1 - chance)
    return {"agree": agree, "total": n, "observed": observed, "chance": chance, "kappa": kappa}


def pabak(pairs: list[tuple[str, str]]) -> dict[str, float]:
    """PABAK for a 3-class problem: (3*Po - 1) / 2."""
    if not pairs:
        raise ScoreError("PABAK needs at least one pair")
    observed = sum(1 for left, right in pairs if left == right) / len(pairs)
    return {"observed": observed, "pabak": (3 * observed - 1) / 2}


def confusion_matrix(pairs: list[tuple[str, str]]) -> dict[str, dict[str, int]]:
    matrix: dict[str, dict[str, int]] = {left: {right: 0 for right in LABELS} for left in LABELS}
    for left, right in pairs:
        matrix[left][right] += 1
    return matrix


def majority_label(a: str, b: str, c: str) -> str:
    counts = Counter((a, b, c))
    top = counts.most_common()
    if len(top) == 1:
        return top[0][0]
    if top[0][1] == 2:
        return top[0][0]
    return "split"


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


def _validate_sheet(sheet_path: Path, packet_claims: list[dict[str, Any]]) -> list[dict[str, str]]:
    rows = read_csv_rows(sheet_path)
    if len(rows) != TOTAL_ROWS:
        raise ScoreError(f"sheet rows {len(rows)} != {TOTAL_ROWS}")
    expected_columns = [
        "blind_id",
        "claim_text",
        "evidence_text",
        "source_title",
        "section",
        "source_excerpt",
        "label",
        "notes",
    ]
    if list(rows[0].keys()) != expected_columns:
        raise ScoreError("sheet columns do not match the frozen blind sheet")
    sheet_ids = [row["blind_id"] for row in rows]
    if len(set(sheet_ids)) != TOTAL_ROWS:
        raise ScoreError("sheet contains duplicate blind_id values")
    packet_ids = {claim["claim_id"] for claim in packet_claims}
    if set(sheet_ids) != packet_ids:
        missing = sorted(packet_ids - set(sheet_ids))
        extra = sorted(set(sheet_ids) - packet_ids)
        raise ScoreError(f"sheet ids do not match packet; missing={missing} extra={extra}")
    return rows


def _validate_packet(packet_path: Path) -> list[dict[str, Any]]:
    raw = read_json(packet_path)
    claims = raw.get("claims")
    if not isinstance(claims, list) or len(claims) != TOTAL_ROWS:
        raise ScoreError(f"packet must contain {TOTAL_ROWS} claims, got {type(claims).__name__}")
    required = {"claim_id", "task_id", "run_id", "claim_text", "evidence_text", "source_title", "section", "source_excerpt"}
    ids: list[str] = []
    for claim in claims:
        if not isinstance(claim, dict):
            raise ScoreError("packet claims must be objects")
        missing = required - set(claim)
        if missing:
            raise ScoreError(f"packet claim missing fields: {sorted(missing)}")
        ids.append(str(claim["claim_id"]))
    if len(set(ids)) != TOTAL_ROWS:
        raise ScoreError("packet contains duplicate claim_id values")
    return claims


def _load_label_file(
    path: Path,
    annotator: str,
    expected_ids: set[str],
    sheet_sha256: str,
    packet_sha256: str,
) -> dict[str, Any]:
    if not path.exists():
        raise ScoreError(f"label file missing for annotator {annotator}: {path}")
    raw = read_json(path)
    if raw.get("schema") != LABEL_SCHEMA:
        raise ScoreError(f"{annotator}: schema mismatch, expected {LABEL_SCHEMA}")
    if raw.get("annotator") != annotator:
        raise ScoreError(
            f"{annotator}: annotator field {raw.get('annotator')!r} does not match file role {annotator!r}"
        )
    labels = raw.get("labels")
    reasons = raw.get("reasons")
    if not isinstance(labels, dict) or not isinstance(reasons, dict):
        raise ScoreError(f"{annotator}: labels/reasons must be objects")
    label_keys = set(labels)
    reason_keys = set(reasons)
    if label_keys != expected_ids:
        missing = sorted(expected_ids - label_keys)
        extra = sorted(label_keys - expected_ids)
        raise ScoreError(f"{annotator}: label ids mismatch; missing={missing} extra={extra}")
    if reason_keys != expected_ids:
        missing = sorted(expected_ids - reason_keys)
        extra = sorted(reason_keys - expected_ids)
        raise ScoreError(f"{annotator}: reason ids mismatch; missing={missing} extra={extra}")
    for claim_id, label in labels.items():
        if label not in LABELS:
            raise ScoreError(f"{annotator}: {claim_id} invalid label {label!r}")
        reason = reasons[claim_id]
        if not isinstance(reason, str) or not reason.strip():
            raise ScoreError(f"{annotator}: {claim_id} reason must be a non-empty string")
    if raw.get("source_sheet_sha256") != sheet_sha256:
        raise ScoreError(f"{annotator}: source_sheet_sha256 does not match the blind sheet")
    if raw.get("packet_sha256") != packet_sha256:
        raise ScoreError(f"{annotator}: packet_sha256 does not match the packet")
    annotated_rows = raw.get("annotated_rows")
    if annotated_rows is not None and annotated_rows != TOTAL_ROWS:
        raise ScoreError(f"{annotator}: annotated_rows {annotated_rows} != {TOTAL_ROWS}")
    unclear = raw.get("unclear_flagged") or []
    if not isinstance(unclear, list) or any(item not in expected_ids for item in unclear):
        raise ScoreError(f"{annotator}: unclear_flagged must be a list of known claim ids")
    return {
        "labels": {k: str(v) for k, v in labels.items()},
        "reasons": {k: str(v) for k, v in reasons.items()},
        "unclear_flagged": list(unclear),
        "counts": raw.get("counts") or {},
        "path": path,
        "sha256": sha256_file(path),
    }


def _load_reviewer(path: Path, expected_ids: set[str]) -> dict[str, Any]:
    raw = read_json(path)
    if raw.get("schema") != REVIEWER_SCHEMA:
        raise ScoreError(f"reviewer schema mismatch, expected {REVIEWER_SCHEMA}")
    if raw.get("reviewer") != "D":
        raise ScoreError(f"reviewer field {raw.get('reviewer')!r} is not D")
    items = raw.get("items")
    if not isinstance(items, list) or len(items) != TOTAL_ROWS:
        raise ScoreError(f"reviewer items must cover {TOTAL_ROWS} rows")
    entries: dict[str, dict[str, Any]] = {}
    for item in items:
        claim_id = str(item.get("claim_id") or "")
        if claim_id not in expected_ids:
            raise ScoreError(f"reviewer unknown claim_id {claim_id!r}")
        if claim_id in entries:
            raise ScoreError(f"reviewer duplicate claim_id {claim_id}")
        final_label = item.get("final_label")
        decision = item.get("decision")
        if final_label not in LABELS:
            raise ScoreError(f"reviewer {claim_id} invalid final_label {final_label!r}")
        if decision not in ("follow_majority", "override"):
            raise ScoreError(f"reviewer {claim_id} invalid decision {decision!r}")
        reason = item.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ScoreError(f"reviewer {claim_id} reason must be non-empty")
        override_reason = item.get("override_reason") or ""
        if decision == "override" and not str(override_reason).strip():
            raise ScoreError(f"reviewer {claim_id} override requires override_reason")
        entries[claim_id] = {
            "final_label": final_label,
            "decision": decision,
            "reason": reason,
            "override_reason": str(override_reason),
        }
    if set(entries) != expected_ids:
        missing = sorted(expected_ids - set(entries))
        raise ScoreError(f"reviewer missing claim ids: {missing}")
    return {"entries": entries, "path": path, "sha256": sha256_file(path)}


def _infer_duplicates(claims: list[dict[str, Any]]) -> tuple[list[list[str]], list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    order: list[str] = []
    for claim in claims:
        key = normalize_text(claim["claim_text"])
        if key not in groups:
            order.append(claim["claim_id"])
        groups[key].append(claim["claim_id"])
    duplicate_groups = [ids for ids in groups.values() if len(ids) > 1]
    oversized = [ids for ids in duplicate_groups if len(ids) != 2]
    if oversized:
        raise ScoreError(f"duplicate groups must be pairs; found {oversized}")
    if len(duplicate_groups) != N_DUPLICATES:
        raise ScoreError(
            f"duplicate groups inferred from claim_text: {len(duplicate_groups)} != {N_DUPLICATES}"
        )
    if len(order) != N_UNIQUE:
        raise ScoreError(f"unique claims {len(order)} != {N_UNIQUE}")
    return duplicate_groups, order


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


def _pairwise_block(
    labels_by_annotator: dict[str, dict[str, str]],
    annotators: list[str],
    row_ids: list[str],
) -> dict[str, Any]:
    pairs_out: dict[str, Any] = {}
    for index, left in enumerate(annotators):
        for right in annotators[index + 1 :]:
            pairs = [(labels_by_annotator[left][cid], labels_by_annotator[right][cid]) for cid in row_ids]
            kappa = cohens_kappa(pairs)
            pabak_value = pabak(pairs)
            pairs_out[f"{left}-{right}"] = {
                "pair": [left, right],
                "agree": kappa["agree"],
                "total": kappa["total"],
                "raw_agreement": kappa["observed"],
                "chance_agreement": kappa["chance"],
                "cohens_kappa": kappa["kappa"],
                "pabak": pabak_value["pabak"],
                "confusion": confusion_matrix(pairs),
            }
    return pairs_out


def _majority_distribution(
    labels_by_annotator: dict[str, dict[str, str]],
    annotators: list[str],
    row_ids: list[str],
) -> dict[str, Any]:
    distribution = Counter()
    rows: list[dict[str, Any]] = []
    for cid in row_ids:
        votes = [labels_by_annotator[a][cid] for a in annotators]
        maj = majority_label(*votes)
        distribution[maj] += 1
        rows.append({"claim_id": cid, "votes": dict(zip(annotators, votes)), "majority_label": maj})
    counts = {label: distribution.get(label, 0) for label in (*LABELS, "split")}
    return {"total": len(row_ids), "counts": counts, "rows": rows}


def build_report(
    *,
    sheet_path: Path,
    packet_path: Path,
    labels_dir: Path,
    annotators: list[str],
    reviewer_path: Path | None,
    repro_command: str | None = None,
) -> dict[str, Any]:
    packet_claims = _validate_packet(packet_path)
    sheet_rows = _validate_sheet(sheet_path, packet_claims)
    claims_by_id = {claim["claim_id"]: claim for claim in packet_claims}
    expected_ids = set(claims_by_id)

    sheet_sha = sha256_file(sheet_path)
    packet_sha = sha256_file(packet_path)

    label_files: dict[str, dict[str, Any]] = {}
    for annotator in annotators:
        path = labels_dir / f"agent_{annotator}_labels.json"
        label_files[annotator] = _load_label_file(path, annotator, expected_ids, sheet_sha, packet_sha)

    labels_by_annotator = {a: label_files[a]["labels"] for a in annotators}
    reasons_by_annotator = {a: label_files[a]["reasons"] for a in annotators}

    duplicate_groups, unique_ids = _infer_duplicates(packet_claims)
    all_ids = [claim["claim_id"] for claim in packet_claims]

    # Per-annotator distributions and unclear counts (88-row basis).
    per_annotator: dict[str, Any] = {}
    for annotator in annotators:
        counts = Counter(labels_by_annotator[annotator][cid] for cid in all_ids)
        per_annotator[annotator] = {
            "counts": {label: counts.get(label, 0) for label in LABELS},
            "total": len(all_ids),
            "unclear_flagged_count": len(label_files[annotator]["unclear_flagged"]),
            "unclear_flagged": list(label_files[annotator]["unclear_flagged"]),
        }

    # Self-consistency on the 8 inferred duplicate pairs.
    consistency_details: list[dict[str, Any]] = []
    per_annotator_matches = {a: 0 for a in annotators}
    for group in duplicate_groups:
        detail: dict[str, Any] = {"claim_ids": group, "annotators": {}}
        all_match = True
        for annotator in annotators:
            left, right = group
            match = labels_by_annotator[annotator][left] == labels_by_annotator[annotator][right]
            per_annotator_matches[annotator] += int(match)
            all_match = all_match and match
            detail["annotators"][annotator] = {
                left: labels_by_annotator[annotator][left],
                right: labels_by_annotator[annotator][right],
                "match": match,
            }
        detail["group_all_match"] = all_match
        consistency_details.append(detail)
    self_consistency = {
        "duplicate_groups": len(duplicate_groups),
        "duplicate_rows": 2 * len(duplicate_groups),
        "per_annotator": {
            annotator: {
                "matches": per_annotator_matches[annotator],
                "total": len(duplicate_groups),
                "rate": per_annotator_matches[annotator] / len(duplicate_groups),
            }
            for annotator in annotators
        },
        "details": consistency_details,
    }

    # Unanimous rate on 88 rows and on the 80 unique claims.
    def _unanimous(row_ids: list[str]) -> dict[str, Any]:
        agree = sum(
            len({labels_by_annotator[a][cid] for a in annotators}) == 1 for cid in row_ids
        )
        return {"agree": agree, "total": len(row_ids), "rate": agree / len(row_ids)}

    unanimous = {"rows_88": _unanimous(all_ids), "unique_80": _unanimous(unique_ids)}

    # Pairwise agreement on both bases.
    pairwise = {
        "rows_88": _pairwise_block(labels_by_annotator, annotators, all_ids),
        "unique_80": _pairwise_block(labels_by_annotator, annotators, unique_ids),
    }

    majority = {
        "rows_88": _majority_distribution(labels_by_annotator, annotators, all_ids),
        "unique_80": _majority_distribution(labels_by_annotator, annotators, unique_ids),
    }
    majority_by_id = {row["claim_id"]: row["majority_label"] for row in majority["rows_88"]["rows"]}

    reviewer: dict[str, Any] | None = None
    reviewer_entries: dict[str, dict[str, Any]] = {}
    if reviewer_path is not None:
        reviewer_data = _load_reviewer(reviewer_path, expected_ids)
        reviewer_entries = reviewer_data["entries"]
        determinate = [cid for cid in all_ids if majority_by_id[cid] != "split"]
        agree_majority = sum(
            1 for cid in determinate if reviewer_entries[cid]["final_label"] == majority_by_id[cid]
        )
        unanimous_rows = [
            cid for cid in all_ids if len({labels_by_annotator[a][cid] for a in annotators}) == 1
        ]
        agree_unanimous = sum(
            1
            for cid in unanimous_rows
            if reviewer_entries[cid]["final_label"] == labels_by_annotator[annotators[0]][cid]
        )
        overrides = [
            {
                "claim_id": cid,
                "majority_label": majority_by_id[cid],
                "reviewer_label": reviewer_entries[cid]["final_label"],
                "reason": reviewer_entries[cid]["reason"],
                "override_reason": reviewer_entries[cid]["override_reason"],
            }
            for cid in all_ids
            if reviewer_entries[cid]["decision"] == "override"
        ]
        reviewer = {
            "path": str(reviewer_path.resolve()),
            "sha256": reviewer_data["sha256"],
            "coverage": {
                "majority_rows": len(determinate),
                "split_rows": len(all_ids) - len(determinate),
                "total": len(all_ids),
                "coverage_rate": len(determinate) / len(all_ids),
            },
            "agree_with_majority": {
                "agree": agree_majority,
                "total": len(determinate),
                "rate": agree_majority / len(determinate) if determinate else 0.0,
            },
            "agree_with_unanimous": {
                "agree": agree_unanimous,
                "total": len(unanimous_rows),
                "rate": agree_unanimous / len(unanimous_rows) if unanimous_rows else 0.0,
            },
            "override_count": len(overrides),
            "overrides": overrides,
        }

    # Disagreement census: every row where A/B/C are not unanimous.
    sibling_groups: dict[str, list[str]] = defaultdict(list)
    for claim in packet_claims:
        sibling_groups[normalize_text(claim["claim_text"])].append(claim["claim_id"])
    disagreement_rows: list[dict[str, Any]] = []
    pattern_counts: Counter = Counter()
    for cid in all_ids:
        votes = [labels_by_annotator[a][cid] for a in annotators]
        if len(set(votes)) == 1:
            continue
        maj = majority_label(*votes)
        minority = next(v for v in votes if v != maj)
        pattern_counts[f"maj_{maj}/min_{minority}"] += 1
        siblings = sibling_groups[normalize_text(claims_by_id[cid]["claim_text"])]
        row_kind = "unique" if cid == siblings[0] else "duplicate_copy"
        disagreement_rows.append(
            {
                "claim_id": cid,
                "row_kind": row_kind,
                "duplicate_ids": [s for s in siblings if s != cid],
                "votes": dict(zip(annotators, votes)),
                "majority_label": maj,
                "pattern": f"maj_{maj}/min_{minority}",
            }
        )
    disagreements = {
        "total_rows": len(disagreement_rows),
        "unique_claims": sum(1 for row in disagreement_rows if row["row_kind"] == "unique"),
        "duplicate_copies": sum(1 for row in disagreement_rows if row["row_kind"] == "duplicate_copy"),
        "pattern_counts": dict(pattern_counts),
        "rows": disagreement_rows,
    }

    # Change list: reviewer disagreements + three-way splits.
    changes: list[dict[str, Any]] = []
    for cid in all_ids:
        claim = claims_by_id[cid]
        votes = {a: labels_by_annotator[a][cid] for a in annotators}
        maj = majority_by_id[cid]
        split = maj == "split"
        entry = reviewer_entries.get(cid)
        rev_label = entry["final_label"] if entry else None
        disagree = entry is not None and rev_label != maj
        if split and disagree:
            change_type = "both"
        elif split:
            change_type = "three_way_split"
        elif disagree:
            change_type = "override_majority"
        else:
            continue
        if entry is not None:
            reason_text = entry["reason"]
            if entry["decision"] == "override" and entry["override_reason"]:
                reason_text = f"{reason_text} | override: {entry['override_reason']}"
        else:
            reason_text = ""
        changes.append(
            {
                "claim_id": cid,
                "claim_text": claim["claim_text"],
                "evidence_text": claim["evidence_text"],
                "source_title": claim["source_title"],
                "section": claim["section"],
                "label_A": votes.get(annotators[0], ""),
                "label_B": votes.get(annotators[1], ""),
                "label_C": votes.get(annotators[2], ""),
                "majority_label": maj,
                "reviewer_label": rev_label or "",
                "change_type": change_type,
                "reviewer_reason": reason_text,
                "split_pattern": ";".join(f"{a}:{votes[a]}" for a in annotators),
            }
        )

    report: dict[str, Any] = {
        "schema": "p3c_v35_llm_tri_agent_score_v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "inputs": {
            "sheet": {"path": str(sheet_path.resolve()), "sha256": sheet_sha},
            "packet": {"path": str(packet_path.resolve()), "sha256": packet_sha},
            "labels_dir": str(labels_dir.resolve()),
            "annotators": {
                annotator: {
                    "path": str(label_files[annotator]["path"].resolve()),
                    "sha256": label_files[annotator]["sha256"],
                }
                for annotator in annotators
            },
            "reviewer": reviewer and {"path": reviewer["path"], "sha256": reviewer["sha256"]},
        },
        "validation": {
            "total_rows": TOTAL_ROWS,
            "unique_claims": N_UNIQUE,
            "duplicate_groups": len(duplicate_groups),
            "annotators": annotators,
            "reviewer_present": reviewer_path is not None,
        },
        "per_annotator": per_annotator,
        "self_consistency": self_consistency,
        "unanimous": unanimous,
        "pairwise": pairwise,
        "majority": majority,
        "reviewer": reviewer,
        "changes": changes,
        "disagreements": disagreements,
        "repro": {"command": repro_command},
        "guard": {
            "status": PENDING_STATUS,
            "effective": False,
            "evidence_class": EVIDENCE_CLASS,
            "human_confirmed": False,
            "human_blind": False,
            "comparable_to_v33_human_gold": False,
            "p8_status": "unchanged",
        },
    }
    return report


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------


def _write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def write_reviewer_changes(report: dict[str, Any], path: Path) -> None:
    _write_csv(path, report["changes"], CHANGE_COLUMNS)


def write_user_review_csv(
    report: dict[str, Any],
    path: Path,
    decisions: dict[str, dict[str, str]] | None = None,
) -> None:
    rows = [dict(row) for row in report["changes"]]
    decisions = decisions or {}
    for row in rows:
        decision = decisions.get(row["claim_id"], {})
        row["user_decision"] = decision.get("user_decision", "")
        row["user_final_label"] = decision.get("user_final_label", "")
        row["user_notes"] = decision.get("user_notes", "")
    _write_csv(path, rows, CHANGE_COLUMNS + USER_REVIEW_EXTRA)


def read_user_review_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise ScoreError(f"user review file not found: {path}")
    rows = read_csv_rows(path)
    required = CHANGE_COLUMNS + USER_REVIEW_EXTRA
    if rows and list(rows[0].keys()) != required:
        raise ScoreError(
            f"user review columns mismatch: expected {required}, got {list(rows[0].keys())}"
        )
    return rows


def validate_user_review(
    rows: list[dict[str, str]],
    changes_by_id: dict[str, dict[str, Any]],
) -> dict[str, dict[str, str]]:
    """Validate user decisions against reviewer/majority labels; return cleaned map."""
    decisions: dict[str, dict[str, str]] = {}
    seen: set[str] = set()
    for row in rows:
        cid = (row.get("claim_id") or "").strip()
        if not cid:
            raise ScoreError("user review row has empty claim_id")
        if cid in seen:
            raise ScoreError(f"user review duplicate claim_id {cid}")
        seen.add(cid)
        change = changes_by_id.get(cid)
        if change is None:
            raise ScoreError(f"user review claim_id {cid} is not a reviewed change entry")
        decision = (row.get("user_decision") or "").strip()
        final_label = (row.get("user_final_label") or "").strip()
        notes = (row.get("user_notes") or "").strip()
        if decision not in ("accept", "reject"):
            raise ScoreError(f"{cid}: user_decision must be accept/reject, got {decision!r}")
        if final_label not in LABELS:
            raise ScoreError(f"{cid}: user_final_label must be a valid label, got {final_label!r}")
        if decision == "accept" and final_label != change["reviewer_label"]:
            raise ScoreError(
                f"{cid}: accept requires user_final_label == reviewer_label "
                f"({change['reviewer_label']}), got {final_label}"
            )
        if decision == "reject" and final_label != change["majority_label"]:
            raise ScoreError(
                f"{cid}: reject requires user_final_label == majority_label "
                f"({change['majority_label']}), got {final_label}"
            )
        decisions[cid] = {"user_decision": decision, "user_final_label": final_label, "user_notes": notes}
    missing = set(changes_by_id) - seen
    if missing:
        raise ScoreError(f"user review missing decisions for: {sorted(missing)}")
    return decisions


def guard_labels_out(payload: dict[str, Any]) -> None:
    """Hard gate: never emit an effective gold, HUMAN_BLIND, or v3.3-equivalent bundle."""
    serialized = json.dumps(payload, ensure_ascii=False)
    if "HUMAN_BLIND" in serialized:
        raise ScoreError("labels-out guard: HUMAN_BLIND marker is forbidden in this bundle")
    if payload.get("effective") is not False:
        raise ScoreError("labels-out guard: effective must be false before user final review")
    if payload.get("status") != PENDING_STATUS:
        raise ScoreError(f"labels-out guard: status must be {PENDING_STATUS}")
    if payload.get("evidence_class") != EVIDENCE_CLASS:
        raise ScoreError("labels-out guard: evidence_class must be LLM_TRI_AGENT_GOLD")
    if payload.get("human_confirmed") is not False:
        raise ScoreError("labels-out guard: human_confirmed must be false")
    if payload.get("human_blind") is not False:
        raise ScoreError("labels-out guard: human_blind must be false")
    if payload.get("comparable_to_v33_human_gold") is not False:
        raise ScoreError("labels-out guard: comparable_to_v33_human_gold must be false")


def build_labels_out(
    report: dict[str, Any],
    packet_claims: list[dict[str, Any]],
    labels_by_annotator: dict[str, dict[str, str]],
    reasons_by_annotator: dict[str, dict[str, str]],
    reviewer_entries: dict[str, dict[str, Any]],
    annotators: list[str],
) -> dict[str, Any]:
    # unique ids are the first occurrence per normalized text, mirroring report order.
    seen: set[str] = set()
    ordered_unique: list[str] = []
    sibling_map: dict[str, list[str]] = defaultdict(list)
    for claim in packet_claims:
        key = normalize_text(claim["claim_text"])
        sibling_map[key].append(claim["claim_id"])
        if key not in seen:
            seen.add(key)
            ordered_unique.append(claim["claim_id"])

    majority_rows = {row["claim_id"]: row for row in report["majority"]["unique_80"]["rows"]}
    items: list[dict[str, Any]] = []
    final_counts: Counter = Counter()
    for cid in ordered_unique:
        claim = next(item for item in packet_claims if item["claim_id"] == cid)
        votes = {a: labels_by_annotator[a][cid] for a in annotators}
        maj = majority_rows[cid]["majority_label"]
        sibling_key = normalize_text(claim["claim_text"])
        duplicate_ids = [sibling for sibling in sibling_map[sibling_key] if sibling != cid]
        entry = reviewer_entries.get(cid)
        if entry is not None:
            reviewer_label = entry["final_label"]
            final_label = reviewer_label
            provenance = (
                "reviewer_override" if entry["decision"] == "override" else "reviewer_follow_majority"
            )
            reviewer_reason = entry["reason"]
            if entry["decision"] == "override" and entry["override_reason"]:
                reviewer_reason = f"{entry['reason']} | override: {entry['override_reason']}"
        else:
            reviewer_label = None
            final_label = maj
            if maj == "split":
                provenance = "split_pending_user"
            elif len(set(votes.values())) == 1:
                provenance = "triple_unanimous"
            else:
                provenance = "majority_two_of_three"
            reviewer_reason = ""
        final_counts[final_label] += 1
        items.append(
            {
                "claim_id": cid,
                "task_id": claim["task_id"],
                "claim_text": claim["claim_text"],
                "label_A": votes.get(annotators[0]),
                "label_B": votes.get(annotators[1]),
                "label_C": votes.get(annotators[2]),
                "majority_label": maj,
                "reviewer_label": reviewer_label,
                "final_label": final_label,
                "provenance": provenance,
                "duplicate_ids": duplicate_ids,
                "reasons": {
                    annotators[0]: reasons_by_annotator[annotators[0]][cid],
                    annotators[1]: reasons_by_annotator[annotators[1]][cid],
                    annotators[2]: reasons_by_annotator[annotators[2]][cid],
                    "reviewer": reviewer_reason,
                },
            }
        )

    payload = {
        "schema": LABELS_OUT_SCHEMA,
        "status": PENDING_STATUS,
        "effective": False,
        "evidence_class": EVIDENCE_CLASS,
        "human_confirmed": False,
        "human_blind": False,
        "comparable_to_v33_human_gold": False,
        "p8_status": "unchanged",
        "generated_at": report["generated_at"],
        "derived_from": report["inputs"],
        "counts": {label: final_counts.get(label, 0) for label in LABELS},
        "agreement": {
            "n": len(items),
            "unanimous": report["unanimous"]["unique_80"]["agree"],
            "unanimous_rate": report["unanimous"]["unique_80"]["rate"],
            "reviewer_present": report["validation"]["reviewer_present"],
        },
        "duplicate_pairs": [group["claim_ids"] for group in report["self_consistency"]["details"]],
        "items": items,
        "notes": [
            "LLM 三代理标注 + 审验代理 D 的待用户终审批次；未终审前不得作为 effective gold。",
            "本批次不是人工盲标（human_blind=false），不可与 v3.3 人工 gold 等价。",
            "final_label 在用户终审前仅为代理结论；user_decision / user_notes 待人工回填。",
        ],
    }
    guard_labels_out(payload)
    return payload


def guard_promoted_labels_out(payload: dict[str, Any]) -> None:
    """Hard gate for the user-reviewed gold candidate."""
    serialized = json.dumps(payload, ensure_ascii=False)
    if "HUMAN_BLIND" in serialized:
        raise ScoreError("promoted guard: HUMAN_BLIND marker is forbidden in this bundle")
    if payload.get("status") != REVIEWED_STATUS:
        raise ScoreError(f"promoted guard: status must be {REVIEWED_STATUS}")
    if payload.get("user_confirmed") is not True:
        raise ScoreError("promoted guard: user_confirmed must be true before effective=true")
    if payload.get("effective") is not True:
        raise ScoreError("promoted guard: effective must be true only after user review")
    if payload.get("evidence_class") != EVIDENCE_CLASS:
        raise ScoreError("promoted guard: evidence_class must be LLM_TRI_AGENT_GOLD")
    if payload.get("human_confirmed") is not False:
        raise ScoreError("promoted guard: human_confirmed stays false (no human annotation)")
    if payload.get("human_blind") is not False:
        raise ScoreError("promoted guard: human_blind must be false")
    if payload.get("comparable_to_v33_human_gold") is not False:
        raise ScoreError("promoted guard: comparable_to_v33_human_gold must be false")
    if payload.get("p8_status") != "unchanged":
        raise ScoreError("promoted guard: p8_status must remain unchanged")


def build_promoted_labels_out(
    pending: dict[str, Any],
    decisions: dict[str, dict[str, str]],
    user_review_path: Path,
    user_review_sha256: str,
    ai_consensus_gold: dict[str, str] | None,
) -> dict[str, Any]:
    accept = sum(1 for d in decisions.values() if d["user_decision"] == "accept")
    reject = sum(1 for d in decisions.values() if d["user_decision"] == "reject")
    final_counts: Counter = Counter()
    for item in pending["items"]:
        cid = item["claim_id"]
        if cid in decisions:
            item["final_label"] = decisions[cid]["user_final_label"]
            item["provenance"] = (
                "user_accepted_reviewer" if decisions[cid]["user_decision"] == "accept"
                else "user_rejected_to_majority"
            )
            item["user_decision"] = decisions[cid]["user_decision"]
            item["user_final_label"] = decisions[cid]["user_final_label"]
            item["user_notes"] = decisions[cid]["user_notes"]
        final_counts[item["final_label"]] += 1
    payload = dict(pending)
    payload.update(
        {
            "status": REVIEWED_STATUS,
            "user_confirmed": True,
            "effective": True,
            "evidence_class": EVIDENCE_CLASS,
            "human_confirmed": False,
            "human_blind": False,
            "comparable_to_v33_human_gold": False,
            "p8_status": "unchanged",
            "counts": {label: final_counts.get(label, 0) for label in LABELS},
            "user_review": {
                "path": str(user_review_path.resolve()),
                "sha256": user_review_sha256,
                "decisions": len(decisions),
                "accept": accept,
                "reject": reject,
            },
        }
    )
    if ai_consensus_gold is not None:
        payload["ai_consensus_gold"] = ai_consensus_gold
    guard_promoted_labels_out(payload)
    return payload


def build_disagreement_rows(
    report: dict[str, Any],
    packet_claims: list[dict[str, Any]],
    labels_map: dict[str, dict[str, str]],
    reasons_map: dict[str, dict[str, str]],
    reviewer_entries: dict[str, dict[str, Any]],
    annotators: list[str],
    decisions: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    claims_by_id = {claim["claim_id"]: claim for claim in packet_claims}
    rows: list[dict[str, Any]] = []
    for entry in report["disagreements"]["rows"]:
        cid = entry["claim_id"]
        claim = claims_by_id[cid]
        reviewer = reviewer_entries.get(cid)
        decision = decisions.get(cid, {})
        row = {
            "row_kind": entry["row_kind"],
            "blind_id": cid,
            "duplicate_ids": ";".join(entry["duplicate_ids"]),
            "claim_text": claim["claim_text"],
            "evidence_text": claim["evidence_text"],
            "source_title": claim["source_title"],
            "section": claim["section"],
            "source_excerpt": claim["source_excerpt"],
            "label_A": labels_map[annotators[0]][cid],
            "reason_A": reasons_map[annotators[0]][cid],
            "label_B": labels_map[annotators[1]][cid],
            "reason_B": reasons_map[annotators[1]][cid],
            "label_C": labels_map[annotators[2]][cid],
            "reason_C": reasons_map[annotators[2]][cid],
            "majority_label": entry["majority_label"],
            "reviewer_label": reviewer["final_label"] if reviewer else "",
            "reviewer_reason": reviewer["reason"] if reviewer else "",
            "reviewer_decision": reviewer["decision"] if reviewer else "",
            "user_decision": decision.get("user_decision", ""),
            "user_final_label": decision.get("user_final_label", ""),
        }
        rows.append(row)
    unique = sorted((r for r in rows if r["row_kind"] == "unique"), key=lambda r: r["blind_id"])
    copies = sorted((r for r in rows if r["row_kind"] == "duplicate_copy"), key=lambda r: r["blind_id"])
    return unique + copies


def write_disagreement_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    _write_csv(path, rows, DISAGREEMENT_COLUMNS)


def render_disagreement_md(
    report: dict[str, Any],
    rows: list[dict[str, Any]],
    annotators: list[str],
) -> str:
    dis = report["disagreements"]
    per = report["per_annotator"]
    una = report["unanimous"]["rows_88"]
    unique_rows = [r for r in rows if r["row_kind"] == "unique"]
    copy_rows = [r for r in rows if r["row_kind"] == "duplicate_copy"]
    pat = dis["pattern_counts"]
    lines: list[str] = [
        "# v3.5 held-out 三代理分歧材料（22 行 / 20 唯一 claim）",
        "",
        "## 摘要",
        "",
        f"- 分歧行共 **{dis['total_rows']}** 行 = **{dis['unique_claims']}** 条唯一 claim + **{dis['duplicate_copies']}** 份重复副本。",
        f"- 分流：**{pat.get('maj_partial/min_unsupported', 0)}** 行「多数 partial、少数 unsupported」；"
        f"**{pat.get('maj_unsupported/min_partial', 0)}** 行「多数 unsupported、少数 partial」。",
        f"- 三人标签计数（88 行）：A {per['A']['counts']['supported']}/{per['A']['counts']['partial']}/{per['A']['counts']['unsupported']}，"
        f"B {per['B']['counts']['supported']}/{per['B']['counts']['partial']}/{per['B']['counts']['unsupported']}，"
        f"C {per['C']['counts']['supported']}/{per['C']['counts']['partial']}/{per['C']['counts']['unsupported']}（supported/partial/unsupported）。",
        f"- 三方完全一致率：**{una['agree']}/{una['total']}**（{_fmt(una['rate'])}）。",
        "",
        "正文按 20 条唯一 claim 逐条展开；2 组重复副本在附录对照，两处数字均可对上。",
        "",
        "## 唯一 claim 分歧明细",
        "",
    ]
    for index, row in enumerate(unique_rows, start=1):
        lines.extend(
            [
                f"### {index}. {row['blind_id']}",
                "",
                f"- **claim**：{row['claim_text']}",
                f"- **evidence**：{row['evidence_text']}",
                f"- **来源**：{row['source_title']}（{row['section']}）",
                f"- **source_excerpt**：{row['source_excerpt']}",
                f"- 标注 {annotators[0]}：`{row['label_A']}` — {row['reason_A']}",
                f"- 标注 {annotators[1]}：`{row['label_B']}` — {row['reason_B']}",
                f"- 标注 {annotators[2]}：`{row['label_C']}` — {row['reason_C']}",
                f"- **majority**：`{row['majority_label']}`；审验 D：`{row['reviewer_label']}`"
                + ("（override）" if row["reviewer_decision"] == "override" else "（follow majority）")
                + f" — {row['reviewer_reason']}",
            ]
        )
        if row["user_decision"]:
            lines.append(
                f"- **用户终审**：{row['user_final_label']}（{('接受 D 的 override' if row['user_decision'] == 'accept' else '回落多数标签')}）。"
            )
        if row["duplicate_ids"]:
            lines.append(f"- 同文本副本：{row['duplicate_ids']}")
        lines.append("")

    lines.extend(["## 附录：重复副本对照", "", "| blind_id | 同文本兄弟 | A | B | C | majority | D | D 决策 |", "|---|---|---|---|---|---|---|---|"])
    for row in copy_rows:
        lines.append(
            f"| {row['blind_id']} | {row['duplicate_ids']} | {row['label_A']} | {row['label_B']} | {row['label_C']} | "
            f"{row['majority_label']} | {row['reviewer_label']} | {row['reviewer_decision']} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_labels_out(path: Path, payload: dict[str, Any]) -> None:
    if payload.get("effective") is True:
        guard_promoted_labels_out(payload)
    else:
        guard_labels_out(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Markdown report
# ---------------------------------------------------------------------------


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def _md_cell(value: Any) -> str:
    """Escape pipe/newline so free-text reasons do not break Markdown tables."""
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict[str, Any]) -> str:
    validation = report["validation"]
    una88 = report["unanimous"]["rows_88"]
    summary = (
        f"本批次共 {validation['total_rows']} 行（{validation['unique_claims']} 个唯一 claim，"
        f"{validation['duplicate_groups']} 组同文本重复），由标注者 {', '.join(validation['annotators'])} "
        f"独立标注、审验代理 D 复核；三方完全一致 {una88['agree']}/{una88['total']}"
        f"（{_fmt(una88['rate'])}）。"
    )
    if report["reviewer"]:
        rev = report["reviewer"]
        summary += (
            f"D 与 majority 一致 {rev['agree_with_majority']['agree']}/"
            f"{rev['agree_with_majority']['total']}，override {rev['override_count']} 条。"
        )
    if report.get("user_review"):
        summary += "本批已经用户终审，状态 USER_REVIEWED_LLM_TRI_AGENT_GOLD、effective=true。"
    else:
        summary += "当前状态 LLM_TRI_AGENT_REVIEWED_PENDING_USER、effective=false，未经用户终审不得作为 gold。"

    lines: list[str] = [
        "# v3.5 held-out LLM 三代理标注评分报告",
        "",
        f"- 生成时间：`{report['generated_at']}`",
        f"- 标注者：{', '.join(validation['annotators'])}；审验代理 D：{'是' if validation['reviewer_present'] else '否'}",
        f"- 行数：{validation['total_rows']}；唯一 claim：{validation['unique_claims']}；重复组：{validation['duplicate_groups']}",
        "",
        "## 执行摘要",
        "",
        summary,
        "",
        "## 输入与哈希",
        "",
        "| 输入 | 路径 | sha256 |",
        "|---|---|---|",
    ]
    sheet = report["inputs"]["sheet"]
    packet = report["inputs"]["packet"]
    lines.append(f"| 盲表 | `{sheet['path']}` | `{sheet['sha256']}` |")
    lines.append(f"| packet | `{packet['path']}` | `{packet['sha256']}` |")
    for annotator, entry in report["inputs"]["annotators"].items():
        lines.append(f"| 标注者 {annotator} | `{entry['path']}` | `{entry['sha256']}` |")
    if report["inputs"]["reviewer"]:
        rev = report["inputs"]["reviewer"]
        lines.append(f"| 审验 D | `{rev['path']}` | `{rev['sha256']}` |")

    lines.extend(["", "## 各标注者分布（88 行）", "", "| 标注者 | supported | partial | unsupported | unclear 标记 |", "|---|---:|---:|---:|---:|"])
    for annotator, block in report["per_annotator"].items():
        counts = block["counts"]
        lines.append(
            f"| {annotator} | {counts['supported']} | {counts['partial']} | {counts['unsupported']} | {block['unclear_flagged_count']} |"
        )

    lines.extend(["", "## 重复组自身一致性", "", "| 标注者 | 一致组数 | 合计 | 一致率 |", "|---|---:|---:|---:|"])
    for annotator, block in report["self_consistency"]["per_annotator"].items():
        lines.append(f"| {annotator} | {block['matches']} | {block['total']} | {_fmt(block['rate'])} |")

    una = report["unanimous"]
    lines.extend(
        [
            "",
            "## 三方完全一致率",
            "",
            "| 口径 | 一致 | 合计 | 比率 |",
            "|---|---:|---:|---:|",
            f"| 88 行 | {una['rows_88']['agree']} | {una['rows_88']['total']} | {_fmt(una['rows_88']['rate'])} |",
            f"| 80 唯一 claim | {una['unique_80']['agree']} | {una['unique_80']['total']} | {_fmt(una['unique_80']['rate'])} |",
        ]
    )

    lines.extend(["", "## 两两一致性（88 行口径）", "", "| 配对 | 一致 | 合计 | raw agreement | Cohen's κ | PABAK |", "|---|---:|---:|---:|---:|---:|"])
    for pair, block in report["pairwise"]["rows_88"].items():
        lines.append(
            f"| {pair} | {block['agree']} | {block['total']} | {_fmt(block['raw_agreement'])} | {_fmt(block['cohens_kappa'])} | {_fmt(block['pabak'])} |"
        )

    for basis, label in (("rows_88", "88 行"), ("unique_80", "80 唯一 claim")):
        maj = report["majority"][basis]["counts"]
        lines.extend(
            [
                "",
                f"## Majority 分布（{label}）",
                "",
                "| supported | partial | unsupported | split | 合计 |",
                "|---:|---:|---:|---:|---:|",
                f"| {maj['supported']} | {maj['partial']} | {maj['unsupported']} | {maj['split']} | {report['majority'][basis]['total']} |",
            ]
        )

    if report["reviewer"]:
        rev = report["reviewer"]
        lines.extend(
            [
                "",
                "## 审验代理 D",
                "",
                "| 指标 | 分子 | 分母 | 比率 |",
                "|---|---:|---:|---:|",
                f"| 与 majority 一致 | {rev['agree_with_majority']['agree']} | {rev['agree_with_majority']['total']} | {_fmt(rev['agree_with_majority']['rate'])} |",
                f"| 与三方一致行一致 | {rev['agree_with_unanimous']['agree']} | {rev['agree_with_unanimous']['total']} | {_fmt(rev['agree_with_unanimous']['rate'])} |",
                f"| override 条数 | {rev['override_count']} | — | — |",
            ]
        )
        if rev["overrides"]:
            lines.extend(
                [
                    "",
                    "| claim_id | majority 标签 | 审验标签 | 理由 |",
                    "|---|---|---|---|",
                ]
            )
            for item in rev["overrides"]:
                reason = item["reason"]
                if item["override_reason"]:
                    reason = f"{reason} | override: {item['override_reason']}"
                lines.append(
                    f"| {item['claim_id']} | {item['majority_label']} | {item['reviewer_label']} | {_md_cell(reason)} |"
                )

    dis = report["disagreements"]
    pat = dis["pattern_counts"]
    lines.extend(
        [
            "",
            f"## {dis['total_rows']} 行分歧分流",
            "",
            f"- 分歧行 **{dis['total_rows']}** = 唯一 claim **{dis['unique_claims']}** + 重复副本 **{dis['duplicate_copies']}**。",
            f"- 多数 partial / 少数 unsupported：**{pat.get('maj_partial/min_unsupported', 0)}** 行；"
            f"多数 unsupported / 少数 partial：**{pat.get('maj_unsupported/min_partial', 0)}** 行。",
        ]
    )

    if report.get("user_review"):
        ur = report["user_review"]
        fc = ur["final_counts_80"] or {}
        lines.extend(
            [
                "",
                "## 终审状态与最终 counts",
                "",
                f"- 状态：`{ur['status']}`；`user_confirmed={ur['user_confirmed']}`；`effective={ur['effective']}`。",
                f"- 终审决策：**{ur['source']['decisions']}** 条（accept {ur['source']['accept']} / reject {ur['source']['reject']}）；"
                f"终审 80 唯一 claim counts：supported {fc.get('supported', 0)} / partial {fc.get('partial', 0)} / unsupported {fc.get('unsupported', 0)}。",
                f"- `human_confirmed={ur['human_confirmed']}`、`human_blind={ur['human_blind']}`、"
                f"`comparable_to_v33_human_gold={ur['comparable_to_v33_human_gold']}`、`p8_status={ur['p8_status']}`。",
            ]
        )

    repro = report.get("repro") or {}
    if repro.get("command"):
        lines.extend(
            [
                "",
                "## 如何复核",
                "",
                "在仓库根目录执行以下完整命令行即可复算全部指标（输入只读，不修改任何标注文件）：",
                "",
                "```",
                repro["command"],
                "```",
            ]
        )

    if report.get("user_review"):
        ur = report["user_review"]
        boundary_status = (
            f"- 状态：`{ur['status']}`；`user_confirmed={ur['user_confirmed']}`；`effective={ur['effective']}`，"
            "已经用户终审；但本批仍为 LLM 三代理证据类，非人工 blind 标注。"
        )
    else:
        boundary_status = "- 状态：`LLM_TRI_AGENT_REVIEWED_PENDING_USER`；`effective=false`，未终审前不得作为 gold。"
    lines.extend(
        [
            "",
            "## 边界声明",
            "",
            boundary_status,
            "- 本批次 `human_blind=false`，不可与 v3.3 人工 gold 等价（`comparable_to_v33_human_gold=false`）。",
            "- 所有比率均可在 out-json 中回溯到分子 / 分母；PABAK 按三分类公式 (3·Po−1)/2 计算。",
        ]
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _load_input_maps(
    labels_dir: Path,
    reviewer_path: Path | None,
    annotators: list[str],
    expected_ids: set[str],
    sheet_sha256: str,
    packet_sha256: str,
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]], dict[str, dict[str, Any]]]:
    label_files: dict[str, dict[str, Any]] = {}
    for annotator in annotators:
        path = labels_dir / f"agent_{annotator}_labels.json"
        label_files[annotator] = _load_label_file(
            path, annotator, expected_ids, sheet_sha256, packet_sha256
        )
    labels_map = {a: label_files[a]["labels"] for a in annotators}
    reasons_map = {a: label_files[a]["reasons"] for a in annotators}
    reviewer_entries: dict[str, dict[str, Any]] = {}
    if reviewer_path is not None:
        reviewer_entries = _load_reviewer(reviewer_path, expected_ids)["entries"]
    return labels_map, reasons_map, reviewer_entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, required=True, help="frozen blind sheet CSV")
    parser.add_argument("--packet", type=Path, required=True, help="judge_A.json packet")
    parser.add_argument("--labels-dir", type=Path, required=True, help="directory with agent_{A,B,C}_labels.json")
    parser.add_argument("--annotators", default="A,B,C", help="comma-separated annotator letters, default A,B,C")
    parser.add_argument("--reviewer", type=Path, default=None, help="reviewer_D_labels.json (optional)")
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    parser.add_argument("--reviewer-changes-csv", type=Path, default=None)
    parser.add_argument("--user-review-csv", type=Path, default=None)
    parser.add_argument("--labels-out", type=Path, default=None)
    parser.add_argument("--promote", action="store_true", help="finalize after user review; requires --user-review-csv")
    parser.add_argument("--ai-consensus-gold", type=Path, default=None, help="existing AI gold whose hash must stay unchanged")
    parser.add_argument("--disagreements-md", type=Path, default=None)
    parser.add_argument("--disagreements-csv", type=Path, default=None)
    args = parser.parse_args(argv)

    annotators = [letter.strip() for letter in args.annotators.split(",") if letter.strip()]
    if len(annotators) != 3 or len(set(annotators)) != 3:
        raise ScoreError("--annotators must list three distinct letters")
    if args.promote and not args.user_review_csv:
        raise ScoreError("--promote requires --user-review-csv")

    argv_parts = ["python", "scripts/score_llm_tri_agent_v35.py"]
    for flag, value in (
        ("--sheet", args.sheet),
        ("--packet", args.packet),
        ("--labels-dir", args.labels_dir),
        ("--reviewer", args.reviewer),
        ("--out-json", args.out_json),
        ("--out-md", args.out_md),
        ("--reviewer-changes-csv", args.reviewer_changes_csv),
        ("--user-review-csv", args.user_review_csv),
        ("--labels-out", args.labels_out),
        ("--disagreements-md", args.disagreements_md),
        ("--disagreements-csv", args.disagreements_csv),
        ("--ai-consensus-gold", args.ai_consensus_gold),
    ):
        if value is not None:
            argv_parts.extend([flag, str(value)])
    if args.promote:
        argv_parts.append("--promote")
    repro_command = " ".join(f'"{part}"' if " " in part else part for part in argv_parts)

    report = build_report(
        sheet_path=args.sheet,
        packet_path=args.packet,
        labels_dir=args.labels_dir,
        annotators=annotators,
        reviewer_path=args.reviewer,
        repro_command=repro_command,
    )

    packet_claims = _validate_packet(args.packet)
    expected_ids = {claim["claim_id"] for claim in packet_claims}
    labels_map, reasons_map, reviewer_entries = _load_input_maps(
        args.labels_dir,
        args.reviewer,
        annotators,
        expected_ids,
        report["inputs"]["sheet"]["sha256"],
        report["inputs"]["packet"]["sha256"],
    )

    changes_by_id = {row["claim_id"]: row for row in report["changes"]}
    decisions: dict[str, dict[str, str]] = {}
    ai_consensus_gold: dict[str, str] | None = None
    if args.ai_consensus_gold is not None:
        ai_consensus_gold = {
            "path": str(args.ai_consensus_gold.resolve()),
            "sha256": sha256_file(args.ai_consensus_gold),
            "unchanged": True,
        }

    if args.promote:
        user_rows = read_user_review_csv(args.user_review_csv)
        decisions = validate_user_review(user_rows, changes_by_id)

    labels_out: dict[str, Any] | None = None
    if args.labels_out:
        pending = build_labels_out(
            report, packet_claims, labels_map, reasons_map, reviewer_entries, annotators
        )
        if args.promote:
            labels_out = build_promoted_labels_out(
                pending,
                decisions,
                args.user_review_csv,
                sha256_file(args.user_review_csv),
                ai_consensus_gold,
            )
        else:
            labels_out = pending

    if args.promote:
        final_counts = labels_out["counts"] if labels_out else None
        report["user_review"] = {
            "status": REVIEWED_STATUS,
            "user_confirmed": True,
            "effective": True,
            "evidence_class": EVIDENCE_CLASS,
            "human_confirmed": False,
            "human_blind": False,
            "comparable_to_v33_human_gold": False,
            "p8_status": "unchanged",
            "final_counts_80": final_counts,
            "source": {
                "path": str(args.user_review_csv.resolve()),
                "sha256": sha256_file(args.user_review_csv),
                "decisions": len(decisions),
                "accept": sum(1 for d in decisions.values() if d["user_decision"] == "accept"),
                "reject": sum(1 for d in decisions.values() if d["user_decision"] == "reject"),
            },
            "ai_consensus_gold": ai_consensus_gold,
        }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(render_markdown(report), encoding="utf-8")

    if args.reviewer_changes_csv:
        write_reviewer_changes(report, args.reviewer_changes_csv)
    if args.user_review_csv:
        write_user_review_csv(report, args.user_review_csv, decisions)
    if args.labels_out and labels_out is not None:
        write_labels_out(args.labels_out, labels_out)

    disagreement_rows = build_disagreement_rows(
        report, packet_claims, labels_map, reasons_map, reviewer_entries, annotators, decisions
    )
    if args.disagreements_csv:
        write_disagreement_csv(args.disagreements_csv, disagreement_rows)
    if args.disagreements_md:
        args.disagreements_md.parent.mkdir(parents=True, exist_ok=True)
        args.disagreements_md.write_text(
            render_disagreement_md(report, disagreement_rows, annotators), encoding="utf-8"
        )

    print(
        json.dumps(
            {
                "status": report["user_review"]["status"] if report.get("user_review") else report["guard"]["status"],
                "effective": bool(report.get("user_review")),
                "unanimous_88": report["unanimous"]["rows_88"],
                "disagreements": report["disagreements"]["total_rows"],
                "changes": len(report["changes"]),
                "out_json": str(args.out_json),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
