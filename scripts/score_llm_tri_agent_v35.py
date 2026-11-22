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
USER_REVIEW_EXTRA = ["user_decision", "user_notes"]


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


def write_user_review_csv(report: dict[str, Any], path: Path) -> None:
    rows = [dict(row) for row in report["changes"]]
    for row in rows:
        row["user_decision"] = ""
        row["user_notes"] = ""
    _write_csv(path, rows, CHANGE_COLUMNS + USER_REVIEW_EXTRA)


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


def write_labels_out(path: Path, payload: dict[str, Any]) -> None:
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

    lines.extend(
        [
            "",
            "## 边界声明",
            "",
            "- 状态：`LLM_TRI_AGENT_REVIEWED_PENDING_USER`；`effective=false`，未终审前不得作为 gold。",
            "- 本批次 `human_blind=false`，不可与 v3.3 人工 gold 等价（`comparable_to_v33_human_gold=false`）。",
            "- 所有比率均可在 out-json 中回溯到分子 / 分母；PABAK 按三分类公式 (3·Po−1)/2 计算。",
        ]
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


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
    args = parser.parse_args(argv)

    annotators = [letter.strip() for letter in args.annotators.split(",") if letter.strip()]
    if len(annotators) != 3 or len(set(annotators)) != 3:
        raise ScoreError("--annotators must list three distinct letters")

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
    ):
        if value is not None:
            argv_parts.extend([flag, str(value)])
    repro_command = " ".join(f'"{part}"' if " " in part else part for part in argv_parts)

    report = build_report(
        sheet_path=args.sheet,
        packet_path=args.packet,
        labels_dir=args.labels_dir,
        annotators=annotators,
        reviewer_path=args.reviewer,
        repro_command=repro_command,
    )

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.write_text(render_markdown(report), encoding="utf-8")

    if args.reviewer_changes_csv:
        write_reviewer_changes(report, args.reviewer_changes_csv)
    if args.user_review_csv:
        write_user_review_csv(report, args.user_review_csv)
    if args.labels_out:
        packet_claims = _validate_packet(args.packet)
        # Rebuild label/reason maps from the validated inputs rather than the report.
        expected_ids = {claim["claim_id"] for claim in packet_claims}
        label_files: dict[str, dict[str, Any]] = {}
        for annotator in annotators:
            path = args.labels_dir / f"agent_{annotator}_labels.json"
            label_files[annotator] = _load_label_file(
                path,
                annotator,
                expected_ids,
                report["inputs"]["sheet"]["sha256"],
                report["inputs"]["packet"]["sha256"],
            )
        labels_map = {a: label_files[a]["labels"] for a in annotators}
        reasons_map = {a: label_files[a]["reasons"] for a in annotators}
        reviewer_entries: dict[str, dict[str, Any]] = {}
        if args.reviewer is not None:
            reviewer_entries = _load_reviewer(args.reviewer, expected_ids)["entries"]
        labels_out = build_labels_out(
            report,
            packet_claims,
            labels_map,
            reasons_map,
            reviewer_entries,
            annotators,
        )
        write_labels_out(args.labels_out, labels_out)

    print(
        json.dumps(
            {
                "status": report["guard"]["status"],
                "effective": report["guard"]["effective"],
                "unanimous_88": report["unanimous"]["rows_88"],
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
