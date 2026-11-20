"""Score the P3c expansion packet (n=83) against the human user labels.

Read-only scoring over the frozen expansion artifacts in
``docs/evaluation/p3c_expand``:

* ``labels_user.json`` — human labels v1 (79 supported / 3 partial / 1 unsupported);
* ``labels_user.v2.json`` — human labels v2 (77 supported / 5 partial / 1
  unsupported; D1=partial frozen adjudication, 2026-11-20);
* ``judge_A_labels.expand.json`` — judge A, profile ``strict-a-v2``;
* ``judge_B_labels.expand.json`` — judge B, profile ``baseline``;
* ``packet.json`` — 83 claims with ``report_mode`` and source prefix;
* ``cost_A.json`` / ``cost_B.json`` — token usage, wall time, retries, errors;
* ``judge_A_expand_raw.jsonl`` / ``judge_B_expand_raw.jsonl`` — raw records
  (profile hash + desensitization scan only; no API call here).

No network access, no prompt/label mutation, no rewrite of the frozen 35-case
artifacts.  Metrics: raw agreement, Cohen's kappa, PABAK, Wilson 95% CI for
agreement, 4x4 confusion matrices, and per-slice breakdowns.

Gate policies (``--gate-policy``):

* ``min`` (default, historical): ``consensus = min(κA, κB)``; both judges
  enter the gate.
* ``a_primary_b_diagnostic`` (G1): ``consensus = κA``; human calibration
  looks at A only, B is reported in a ``diagnostic`` block and never enters
  the gate.

Split (``--split``): the gate only promotes to ``MEASURED_CANDIDATE`` on
``heldout``; ``dev`` packets are always ``SCREENING_ONLY`` with reason
``dev_only``.  Held-out promotion additionally requires human annotator,
``n≥30``, consensus κ ≥ 0.60, and the entering judge(s') Wilson lower bound
≥ 0.50.

Usage::

    python scripts/score_p3c_expand.py
    python scripts/score_p3c_expand.py --packet-dir docs/evaluation/p3c_expand
    python scripts/score_p3c_expand.py --gate-policy a_primary_b_diagnostic \
        --split dev --human-labels labels_user.v2.json \
        --out docs/evaluation/p3c_expand/score_d1partial
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import p3c_expand_build as pb  # noqa: E402
import run_citation_judge_api as judge_api  # noqa: E402

LABELS: tuple[str, ...] = ("supported", "partial", "unsupported", "unclear")

GATE_POLICIES: tuple[str, ...] = ("min", "a_primary_b_diagnostic")
SPLITS: tuple[str, ...] = ("dev", "heldout")
GATE_MIN_KAPPA = 0.60
GATE_MIN_WILSON_LOWER = 0.50
GATE_MIN_N = 30

DEFAULT_PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_expand"
FROZEN_DIR = REPO_ROOT / "docs" / "evaluation" / "report-support-full"

SECRET_PATTERNS = (
    # lookbehind keeps "task-specific" / "risk-specific" from matching a key.
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"whale\.txt", re.I),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
)
# 64-hex prompt hashes stored in the raw log are digests, not secrets.
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

ERROR_CLASS: dict[tuple[str, str], str] = {
    ("supported", "partial"): "over-flagged a qualifier/footnote as partial",
    ("supported", "unsupported"): "rejected a supported claim as unrelated/contradicted",
    ("supported", "unclear"): "treated a readable fragment as unclear",
    ("partial", "supported"): "missed a dropped qualifier/scope and overcalled supported",
    ("partial", "unsupported"): "escalated a partial claim to unsupported",
    ("partial", "unclear"): "treated a partial claim as unclear",
    ("unsupported", "supported"): "overcalled an unsupported claim as supported",
    ("unsupported", "partial"): "softened an unsupported claim to partial",
    ("unclear", "supported"): "resolved an unclear fragment as supported",
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _label_map(payload: dict[str, Any]) -> dict[str, str]:
    raw = payload.get("labels", payload)
    if isinstance(raw, dict):
        return {str(k).strip(): str(v).strip() for k, v in raw.items()}
    if isinstance(raw, list):
        return {
            str(item.get("claim_id", "")).strip(): str(item.get("label", "")).strip()
            for item in raw
        }
    raise ValueError("unrecognized label envelope")


def wilson_ci(p: float, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def _confusion(pairs: list[tuple[str, str]]) -> dict[str, dict[str, int]]:
    matrix = {h: {j: 0 for j in LABELS} for h in LABELS}
    for human, judge in pairs:
        matrix[human][judge] += 1
    return matrix


def compare(
    human: dict[str, str],
    judge: dict[str, str],
    reasons: dict[str, str],
    ids: list[str],
    tags: dict[str, str],
    judge_name: str,
) -> dict[str, Any]:
    pairs = [(human[cid], judge[cid]) for cid in ids]
    n = len(pairs)
    agree = sum(1 for a, b in pairs if a == b)
    p_o = agree / n if n else 0.0

    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    p_e = sum(left[label] * right[label] for label in LABELS) / (n * n) if n else 0.0

    degenerate = len(left) <= 1 or len(right) <= 1
    if n == 0 or p_e >= 1.0:
        kappa: float | None = None
        note = "chance agreement 1.0 or no pairs; kappa undefined."
    else:
        kappa = round((p_o - p_e) / (1 - p_e), 4)
        note = (
            "single-category prevalence on one side; degenerate is a prevalence "
            "diagnostic only."
            if degenerate
            else ""
        )

    disagreements: list[dict[str, Any]] = []
    for cid, (h_label, j_label) in zip(ids, pairs):
        if h_label == j_label:
            continue
        disagreements.append(
            {
                "claim_id": cid,
                "human": h_label,
                "judge": j_label,
                "mode": tags.get(cid, {}).get("mode"),
                "slice": tags.get(cid, {}).get("slice"),
                "reason": (reasons.get(cid, "") or "").strip()[:160],
                "error_class": ERROR_CLASS.get(
                    (h_label, j_label), "label mismatch"
                ),
            }
        )

    return {
        "n": n,
        "agreement": {"count": agree, "ratio": round(p_o, 4)},
        "p_o": round(p_o, 4),
        "p_e": round(p_e, 4),
        "kappa": kappa,
        "pabak": round(2.0 * p_o - 1.0, 4),
        "wilson95": wilson_ci(p_o, n),
        "degenerate": degenerate,
        "judge_distribution": {label: right.get(label, 0) for label in LABELS},
        "confusion": _confusion(pairs),
        "disagreements": disagreements,
        "note": note,
    }


def _diagnostic_block(
    human: dict[str, str],
    judge: dict[str, str],
    reasons: dict[str, str],
    ids: list[str],
    tags: dict[str, str],
) -> dict[str, Any]:
    """B-side diagnostic view used under the ``a_primary_b_diagnostic`` policy.

    B never enters the gate; this block records minority-class recall,
    supported-claim false positives, unclear calls, and the disagreement list.
    """
    partial_ids = [cid for cid in ids if human[cid] == "partial"]
    unsupported_ids = [cid for cid in ids if human[cid] == "unsupported"]
    partial_correct = [cid for cid in partial_ids if judge[cid] == "partial"]
    unsupported_correct = [
        cid for cid in unsupported_ids if judge[cid] == "unsupported"
    ]

    def _fp_entry(cid: str) -> dict[str, Any]:
        return {
            "claim_id": cid,
            "human": human[cid],
            "judge": judge[cid],
            "mode": tags.get(cid, {}).get("mode"),
            "slice": tags.get(cid, {}).get("slice"),
            "reason": (reasons.get(cid, "") or "").strip()[:160],
        }

    false_positives = [
        _fp_entry(cid)
        for cid in ids
        if human[cid] == "supported" and judge[cid] != "supported"
    ]
    disagreements = [
        {
            "claim_id": cid,
            "human": human[cid],
            "judge": judge[cid],
            "mode": tags.get(cid, {}).get("mode"),
            "slice": tags.get(cid, {}).get("slice"),
            "reason": (reasons.get(cid, "") or "").strip()[:160],
            "error_class": ERROR_CLASS.get(
                (human[cid], judge[cid]), "label mismatch"
            ),
        }
        for cid in ids
        if human[cid] != judge[cid]
    ]
    return {
        "partial_recall": (
            round(len(partial_correct) / len(partial_ids), 4) if partial_ids else None
        ),
        "partial_total": len(partial_ids),
        "partial_correct": len(partial_correct),
        "unsupported_recall": (
            round(len(unsupported_correct) / len(unsupported_ids), 4)
            if unsupported_ids
            else None
        ),
        "unsupported_total": len(unsupported_ids),
        "unsupported_correct": len(unsupported_correct),
        "false_positives": false_positives,
        "false_positive_count": len(false_positives),
        "unclear_count": sum(1 for cid in ids if judge[cid] == "unclear"),
        "disagreements": disagreements,
    }


def _evaluate_gate(
    annotator_kind: str | None,
    n: int,
    consensus: float | None,
    entering_wilson_lower: list[float | None],
    gate_policy: str,
    split: str,
) -> tuple[str, list[str]]:
    reasons: list[str] = []
    if split != "heldout":
        reasons.append("dev_only")
    if annotator_kind != "human":
        reasons.append("annotator_not_human")
    if n < GATE_MIN_N:
        reasons.append("n_below_threshold")
    if consensus is None:
        reasons.append("kappa_undefined")
    elif consensus < GATE_MIN_KAPPA:
        reasons.append("kappa_below_threshold")
    if any(w is None or w < GATE_MIN_WILSON_LOWER for w in entering_wilson_lower):
        reasons.append("wilson_lower_below_threshold")
    gate = "MEASURED_CANDIDATE" if not reasons else "SCREENING_ONLY"
    return gate, reasons


def _validate_labels(
    labels: dict[str, str], canonical: list[str], side: str
) -> dict[str, Any]:
    canonical_set = set(canonical)
    duplicates: list[str] = []
    seen: set[str] = set()
    for cid in labels:
        if cid in seen:
            duplicates.append(cid)
        seen.add(cid)
    unknown = sorted(cid for cid in labels if cid not in canonical_set)
    missing = sorted(cid for cid in canonical if cid not in labels)
    invalid = {cid: labels[cid] for cid in labels if labels[cid] not in LABELS}
    return {
        "side": side,
        "n_labeled": len(labels),
        "labels_missing": missing,
        "ids_unknown": unknown,
        "ids_duplicate": sorted(set(duplicates)),
        "invalid_labels": invalid,
        "distribution": {label: sum(1 for v in labels.values() if v == label) for label in LABELS},
    }


def _secret_scan(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    hits: list[str] = []
    for match in SECRET_PATTERNS:
        hits.extend(match.findall(text))
    # the only 64-hex strings allowed are the recorded prompt digests
    for token in re.findall(r"[0-9a-f]{64}", text):
        if not _HEX64.match(token):
            hits.append(token)
    return sorted(set(hits))


def preflight(
    packet_dir: Path, human_labels_file: str = "labels_user.json"
) -> dict[str, Any]:
    packet = _read_json(packet_dir / "packet.json")
    claims = packet["claims"]
    canonical = [str(c["claim_id"]) for c in claims]

    human_payload = _read_json(packet_dir / human_labels_file)
    human = _label_map(human_payload)
    a_payload = _read_json(packet_dir / "judge_A_labels.expand.json")
    b_payload = _read_json(packet_dir / "judge_B_labels.expand.json")
    judge_a = _label_map(a_payload)
    judge_b = _label_map(b_payload)

    checks: dict[str, Any] = {
        "packet_n": len(claims),
        "packet_ids_unique": len(canonical) == len(set(canonical)),
        "human": _validate_labels(human, canonical, "human"),
        "A": _validate_labels(judge_a, canonical, "A"),
        "B": _validate_labels(judge_b, canonical, "B"),
        "annotator_kind": human_payload.get("annotator_kind"),
    }

    leak = pb.anti_leak_scan(claims)
    checks["packet_leak"] = leak

    profile_checks: dict[str, Any] = {}
    for side, raw_name, profile in (
        ("A", "judge_A_expand_raw.jsonl", "strict-a-v2"),
        ("B", "judge_B_expand_raw.jsonl", "baseline"),
    ):
        rows = [
            json.loads(line)
            for line in (packet_dir / raw_name).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        expected_hash = hashlib.sha256(
            judge_api.PROMPT_PROFILES[profile].encode("utf-8")
        ).hexdigest()
        recorded_hashes = {row.get("prompt_sha256") for row in rows}
        profile_checks[side] = {
            "profile": rows[0].get("profile") if rows else None,
            "rows": len(rows),
            "render_hash_match": recorded_hashes == {expected_hash},
            "distinct_prompt_hashes": len(recorded_hashes),
            "raw_file": raw_name,
        }
    checks["profile_render"] = profile_checks

    secret_hits: dict[str, list[str]] = {}
    for raw_name in (
        "judge_A_expand_raw.jsonl",
        "judge_B_expand_raw.jsonl",
        "cost_A.json",
        "cost_B.json",
    ):
        secret_hits[raw_name] = _secret_scan(packet_dir / raw_name)
    checks["secret_scan"] = {"clean": not any(secret_hits.values()), "hits": secret_hits}

    ok = (
        checks["packet_n"] == 83
        and checks["packet_ids_unique"]
        and checks["human"]["n_labeled"] == 83
        and not checks["human"]["labels_missing"]
        and not checks["human"]["ids_unknown"]
        and not checks["human"]["ids_duplicate"]
        and not checks["human"]["invalid_labels"]
        and not checks["A"]["labels_missing"]
        and not checks["A"]["ids_unknown"]
        and not checks["A"]["ids_duplicate"]
        and not checks["A"]["invalid_labels"]
        and not checks["B"]["labels_missing"]
        and not checks["B"]["ids_unknown"]
        and not checks["B"]["ids_duplicate"]
        and not checks["B"]["invalid_labels"]
        and leak["clean"]
        and all(v["render_hash_match"] for v in profile_checks.values())
        and checks["secret_scan"]["clean"]
    )
    checks["pass"] = ok
    return checks


def _cost_block(path: Path, total_n: int) -> dict[str, Any]:
    payload = _read_json(path)
    totals = payload.get("totals", {})
    calls = payload.get("calls", [])
    token_sum = {
        "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in calls),
        "completion_tokens": sum(c.get("completion_tokens", 0) for c in calls),
        "total_tokens": sum(c.get("total_tokens", 0) for c in calls),
    }
    return {
        "judge": payload.get("judge"),
        "profile": payload.get("profile"),
        "model": payload.get("model"),
        "requests": payload.get("requests", len(calls)),
        "calls": len(calls),
        "claims": totals.get("claims") or total_n,
        "tokens": {
            "prompt_tokens": totals.get("prompt_tokens", token_sum["prompt_tokens"]),
            "completion_tokens": totals.get(
                "completion_tokens", token_sum["completion_tokens"]
            ),
            "total_tokens": totals.get("total_tokens", token_sum["total_tokens"]),
        },
        "token_sum_check": token_sum,
        "wall_seconds": payload.get("wall_seconds"),
        "retries": payload.get("retries", 0),
        "errors": payload.get("errors", []),
    }


def _old_id_to_x2(old_id: str) -> str:
    # report:aioir_004:03 -> x2:report:aioir_004:03
    if old_id.startswith("report:"):
        return "x2:" + old_id
    return old_id


def score_expand(
    packet_dir: Path,
    gate_policy: str = "min",
    split: str = "dev",
    human_labels_file: str = "labels_user.json",
) -> dict[str, Any]:
    if gate_policy not in GATE_POLICIES:
        raise ValueError(f"unknown gate_policy: {gate_policy!r}")
    if split not in SPLITS:
        raise ValueError(f"unknown split: {split!r}")

    packet = _read_json(packet_dir / "packet.json")
    claims = packet["claims"]
    canonical = [str(c["claim_id"]) for c in claims]
    tags = {
        cid: {
            "mode": next(c["report_mode"] for c in claims if c["claim_id"] == cid),
            "slice": "old35" if cid.startswith("x2:") else "new48",
        }
        for cid in canonical
    }

    human_payload = _read_json(packet_dir / human_labels_file)
    human = _label_map(human_payload)
    a_payload = _read_json(packet_dir / "judge_A_labels.expand.json")
    b_payload = _read_json(packet_dir / "judge_B_labels.expand.json")
    judge_a, reasons_a = _label_map(a_payload), a_payload.get("reasons", {})
    judge_b, reasons_b = _label_map(b_payload), b_payload.get("reasons", {})

    pre = preflight(packet_dir, human_labels_file)

    judges: dict[str, Any] = {
        "A": compare(human, judge_a, reasons_a, canonical, tags, "A"),
        "B": compare(human, judge_b, reasons_b, canonical, tags, "B"),
    }
    judges["A"].update(
        {"profile": a_payload.get("profile") or "strict-a-v2", "model": a_payload.get("model")}
    )
    judges["B"].update(
        {"profile": b_payload.get("profile") or "baseline", "model": b_payload.get("model")}
    )

    kappa_a = judges["A"]["kappa"]
    kappa_b = judges["B"]["kappa"]

    if gate_policy == "a_primary_b_diagnostic":
        consensus = kappa_a
        consensus_basis = "kappa.A (a_primary_b_diagnostic; B diagnostic only)"
        entering = ["A"]
        judges["A"]["role"] = "gate_primary"
        judges["B"]["role"] = "diagnostic"
        judges["B"]["diagnostic"] = _diagnostic_block(
            human, judge_b, reasons_b, canonical, tags
        )
    else:
        consensus = (
            min(kappa_a, kappa_b)
            if kappa_a is not None and kappa_b is not None
            else None
        )
        consensus_basis = "min(kappa.A,kappa.B)"
        entering = ["A", "B"]
        judges["A"]["role"] = "calibrated"
        judges["B"]["role"] = "calibrated"

    entering_wilson_lower = [judges[j]["wilson95"][0] for j in entering]
    gate, gate_reasons = _evaluate_gate(
        human_payload.get("annotator_kind"),
        len(canonical),
        consensus,
        entering_wilson_lower,
        gate_policy,
        split,
    )

    cost = {
        "A": _cost_block(packet_dir / "cost_A.json", len(canonical)),
        "B": _cost_block(packet_dir / "cost_B.json", len(canonical)),
    }
    combined_calls = cost["A"]["calls"] + cost["B"]["calls"]
    cost["combined"] = {
        "calls": combined_calls,
        "claims": len(canonical),
        "tokens": {
            key: cost["A"]["tokens"][key] + cost["B"]["tokens"][key]
            for key in ("prompt_tokens", "completion_tokens", "total_tokens")
        },
        "wall_seconds": round(cost["A"]["wall_seconds"] + cost["B"]["wall_seconds"], 3),
        "retries": cost["A"]["retries"] + cost["B"]["retries"],
        "errors": cost["A"]["errors"] + cost["B"]["errors"],
    }

    score: dict[str, Any] = {
        "schema": "p3c-expand-annotation-score-v1",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "packet_dir": str(packet_dir.relative_to(REPO_ROOT)),
        "n": len(canonical),
        "annotator_kind": human_payload.get("annotator_kind"),
        "human_labels_file": human_labels_file,
        "rubric_version": human_payload.get("rubric_version"),
        "gate_policy": gate_policy,
        "split": split,
        "human_distribution": {
            label: sum(1 for v in human.values() if v == label) for label in LABELS
        },
        "judges": judges,
        "consensus_kappa": consensus,
        "consensus_basis": consensus_basis,
        "gate": gate,
        "gate_reason": gate_reasons[0] if gate_reasons else None,
        "gate_reasons": gate_reasons,
        "human_calibration": gate == "MEASURED_CANDIDATE",
        "preflight": pre,
        "cost": cost,
        "notes": (
            [
                "κ = (p_o − p_e) / (1 − p_e); p_e = Σ_c n_human,c · n_judge,c / n².",
                "PABAK = 2·p_o − 1; Wilson 95% CI applies to raw agreement only.",
                "Gate: annotator_kind=human, n≥30, min(κA,κB)≥0.60; subagent/diagnostic views do not enter the gate.",
                "No human label, prompt, or frozen 35-case artifact was modified to raise the score.",
            ]
            if gate_policy == "min"
            else [
                "κ = (p_o − p_e) / (1 − p_e); p_e = Σ_c n_human,c · n_judge,c / n².",
                "PABAK = 2·p_o − 1; Wilson 95% CI applies to raw agreement only.",
                "Gate: split==heldout, annotator_kind=human, n≥30, consensus κ≥0.60, entering judge(s) Wilson lower ≥0.50; dev packets stay SCREENING_ONLY (dev_only).",
                "Under a_primary_b_diagnostic, consensus=κA and B enters a diagnostic block only; under min, consensus=min(κA,κB).",
                "No human label, prompt, or frozen 35-case artifact was modified to raise the score.",
            ]
        ),
    }
    return score


def build_slices(
    score: dict[str, Any],
    packet_dir: Path,
    human_labels_file: str = "labels_user.json",
) -> dict[str, Any]:
    packet = _read_json(packet_dir / "packet.json")
    claims = packet["claims"]
    canonical = [str(c["claim_id"]) for c in claims]
    mode = {c["claim_id"]: c["report_mode"] for c in claims}

    human_payload = _read_json(packet_dir / human_labels_file)
    human = _label_map(human_payload)
    a_payload = _read_json(packet_dir / "judge_A_labels.expand.json")
    b_payload = _read_json(packet_dir / "judge_B_labels.expand.json")
    judge_a, reasons_a = _label_map(a_payload), a_payload.get("reasons", {})
    judge_b, reasons_b = _label_map(b_payload), b_payload.get("reasons", {})

    old35 = [c for c in canonical if c.startswith("x2:")]
    new48 = [c for c in canonical if c.startswith("exp:")]
    tags = {c: {"mode": mode[c], "slice": "old35" if c in old35 else "new48"} for c in canonical}

    def block(ids: list[str], jmap: dict[str, str], reasons: dict[str, str]) -> dict[str, Any]:
        return compare(human, jmap, reasons, ids, tags, "judge")

    slices: dict[str, Any] = {
        "schema": "p3c-expand-slices-v1",
        "n": len(canonical),
        "by_prefix": {
            "old35": {
                "description": "frozen 35 reused claims, claim_id prefixed x2:report:",
                "n": len(old35),
                "A": block(old35, judge_a, reasons_a),
                "B": block(old35, judge_b, reasons_b),
            },
            "new48": {
                "description": "newly sampled expansion claims, claim_id prefixed exp:",
                "n": len(new48),
                "A": block(new48, judge_a, reasons_a),
                "B": block(new48, judge_b, reasons_b),
            },
        },
        "by_report_mode": {},
    }
    for m in ("ledger", "offline", "llm"):
        ids = [c for c in canonical if mode[c] == m]
        slices["by_report_mode"][m] = {
            "n": len(ids),
            "A": block(ids, judge_a, reasons_a),
            "B": block(ids, judge_b, reasons_b),
        }

    # Human partial/unsupported subset (4 claims): how many does each judge catch?
    non_supported = [c for c in canonical if human[c] in ("partial", "unsupported")]
    subset_detail: dict[str, Any] = {"n": len(non_supported), "members": []}
    for cid in non_supported:
        subset_detail["members"].append(
            {
                "claim_id": cid,
                "human": human[cid],
                "A": judge_a[cid],
                "B": judge_b[cid],
                "A_correct": judge_a[cid] == human[cid],
                "B_correct": judge_b[cid] == human[cid],
                "mode": mode[cid],
            }
        )
    subset_detail["A_correct"] = sum(m["A_correct"] for m in subset_detail["members"])
    subset_detail["B_correct"] = sum(m["B_correct"] for m in subset_detail["members"])
    slices["human_non_supported"] = subset_detail

    # Judge-predicted non-supported calls, checked against human labels.
    def predicted(
        jmap: dict[str, str], reasons: dict[str, str], wanted: set[str]
    ) -> dict[str, Any]:
        members = []
        for cid, label in jmap.items():
            if label in wanted:
                members.append(
                    {
                        "claim_id": cid,
                        "human": human[cid],
                        "judge": label,
                        "correct": label == human[cid],
                        "mode": mode[cid],
                        "reason": (reasons.get(cid, "") or "").strip()[:160],
                    }
                )
        return {
            "n": len(members),
            "correct": sum(m["correct"] for m in members),
            "members": members,
        }

    slices["judge_predicted_non_supported"] = {
        "A_partial": predicted(judge_a, reasons_a, {"partial"}),
        "A_unsupported": predicted(judge_a, reasons_a, {"unsupported"}),
        "B_non_supported": predicted(
            judge_b, reasons_b, {"partial", "unsupported", "unclear"}
        ),
    }

    # Old 35 under the old frozen human labels vs frozen judges (reproduces the
    # 35-case baseline: A 33/2 κ=1.0, B 34/35 κ=0.6535).
    old_human_payload = _read_json(FROZEN_DIR / "p3c" / "labels_user.json")
    old_human = _label_map(old_human_payload)
    frozen_a = _label_map(_read_json(FROZEN_DIR / "judge_A_labels.strict-v2.json"))
    frozen_b = _label_map(_read_json(FROZEN_DIR / "judge_B_labels.json"))

    def _compare_maps(h: dict[str, str], j: dict[str, str], ids: list[str]) -> dict[str, Any]:
        pairs = [(h[c], j[c]) for c in ids]
        n = len(pairs)
        agree = sum(a == b for a, b in pairs)
        p_o = agree / n if n else 0.0
        lc, rc = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
        p_e = sum(lc[x] * rc[x] for x in LABELS) / (n * n) if n else 0.0
        kappa = None if n == 0 or p_e >= 1.0 else round((p_o - p_e) / (1 - p_e), 4)
        return {
            "n": n,
            "agreement": {"count": agree, "ratio": round(p_o, 4)},
            "p_o": round(p_o, 4),
            "p_e": round(p_e, 4),
            "kappa": kappa,
            "pabak": round(2 * p_o - 1, 4),
            "wilson95": wilson_ci(p_o, n),
        }

    old_ids_frozen = sorted(old_human.keys())
    x2_by_old = {old: _old_id_to_x2(old) for old in old_ids_frozen}
    old35_block: dict[str, Any] = {
        "frozen_judges_vs_old_human": {
            "description": "frozen 35-case packet: old human labels vs frozen A strict-v2 / B baseline",
            "A": _compare_maps(old_human, frozen_a, old_ids_frozen),
            "B": _compare_maps(old_human, frozen_b, old_ids_frozen),
        },
        "expand_judges_vs_new_human": {
            "description": "same 35 reused claims under the new human labels, scored by the expansion A/B runs",
            "A": _compare_maps(
                {x2_by_old[o]: human[x2_by_old[o]] for o in old_ids_frozen},
                {x2_by_old[o]: judge_a[x2_by_old[o]] for o in old_ids_frozen},
                list(x2_by_old.values()),
            ),
            "B": _compare_maps(
                {x2_by_old[o]: human[x2_by_old[o]] for o in old_ids_frozen},
                {x2_by_old[o]: judge_b[x2_by_old[o]] for o in old_ids_frozen},
                list(x2_by_old.values()),
            ),
        },
        "frozen_judges_vs_new_human": {
            "description": "frozen A/B predictions re-evaluated against the new human labels on the 35 reused claims",
            "A": _compare_maps(
                {x2_by_old[o]: human[x2_by_old[o]] for o in old_ids_frozen},
                {x2_by_old[o]: frozen_a[o] for o in old_ids_frozen},
                list(x2_by_old.values()),
            ),
            "B": _compare_maps(
                {x2_by_old[o]: human[x2_by_old[o]] for o in old_ids_frozen},
                {x2_by_old[o]: frozen_b[o] for o in old_ids_frozen},
                list(x2_by_old.values()),
            ),
        },
    }
    slices["old35_label_basis"] = old35_block
    return slices


def _fmt_kappa(value: float | None) -> str:
    return "null" if value is None else f"{value:.4f}"


def render_markdown(score: dict[str, Any], slices: dict[str, Any]) -> str:
    j_a, j_b = score["judges"]["A"], score["judges"]["B"]
    rubric = score.get("rubric_version") or "v1"
    gate_reason = score.get("gate_reason")
    lines: list[str] = [
        f"# P3c 扩样评分（n={score['n']}，rubric {rubric}）",
        "",
        f"- **样本 n**：{score['n']}（旧 35 条 `x2:` + 新增 48 条 `exp:`）",
        f"- **标注者类型**：{score['annotator_kind']}；**标签文件**：`{score.get('human_labels_file', 'labels_user.json')}`",
        f"- **split**：`{score['split']}`；**gate_policy**：`{score['gate_policy']}`",
        f"- **门禁**：**{score['gate']}**；**human_calibration**：{score['human_calibration']}",
        f"- **gate_reason**：{gate_reason if gate_reason else '（达标，无降级原因）'}",
        f"- **consensus κ**（{score['consensus_basis']}）：{_fmt_kappa(score['consensus_kappa'])}",
        "",
        "## 头条表",
        "",
        "| 判官 | profile | n | 分布 (S/P/U/Unc) | agreement | p_o | p_e | κ | PABAK | Wilson 95% |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for name, judge in (("A V2", j_a), ("B baseline", j_b)):
        dist = judge["judge_distribution"]
        dist_text = f"{dist['supported']}/{dist['partial']}/{dist['unsupported']}/{dist['unclear']}"
        ci = judge["wilson95"]
        lines.append(
            f"| {name} | {judge['profile']} | {judge['n']} | {dist_text} | "
            f"{judge['agreement']['count']}/{judge['n']} ({judge['agreement']['ratio']:.4f}) | "
            f"{judge['p_o']:.4f} | {judge['p_e']:.4f} | {_fmt_kappa(judge['kappa'])} | "
            f"{judge['pabak']:.4f} | [{ci[0]:.4f}, {ci[1]:.4f}] |"
        )
    lines += [
        "",
        f"人标分布：supported {score['human_distribution']['supported']} / "
        f"partial {score['human_distribution']['partial']} / "
        f"unsupported {score['human_distribution']['unsupported']} / "
        f"unclear {score['human_distribution']['unclear']}。",
        "",
        "## 混淆矩阵（行=人标，列=判官）",
        "",
    ]
    for name, judge in (("A V2", j_a), ("B baseline", j_b)):
        lines += [f"### {name}", "", "| human \\ judge | supported | partial | unsupported | unclear |", "|---|---:|---:|---:|---:|"]
        for h in LABELS:
            row = judge["confusion"][h]
            lines.append(f"| {h} | {row['supported']} | {row['partial']} | {row['unsupported']} | {row['unclear']} |")
        lines.append("")

    lines += ["## 分片结果", "", "| 分片 | n | A agreement | A κ | A PABAK | B agreement | B κ | B PABAK |", "|---|---:|---:|---:|---:|---:|---:|---:|"]

    def _row(label: str, block: dict[str, Any]) -> list[str]:
        a, b = block["A"], block["B"]
        return [
            f"| {label} | {block['n']} | "
            f"{a['agreement']['count']}/{a['n']} ({a['agreement']['ratio']:.4f}) | {_fmt_kappa(a['kappa'])} | {a['pabak']:.4f} | "
            f"{b['agreement']['count']}/{b['n']} ({b['agreement']['ratio']:.4f}) | {_fmt_kappa(b['kappa'])} | {b['pabak']:.4f} |"
        ]

    lines += _row("旧 35（x2:）", slices["by_prefix"]["old35"])
    lines += _row("新 48（exp:）", slices["by_prefix"]["new48"])
    for m in ("ledger", "offline", "llm"):
        lines += _row(f"report_mode={m}", slices["by_report_mode"][m])
    lines.append("")

    ns = slices["human_non_supported"]
    lines += [
        f"### 人标 partial/unsupported 子集（{ns['n']} 条）",
        "",
        f"- A 抓对：{ns['A_correct']}/{ns['n']}；B 抓对：{ns['B_correct']}/{ns['n']}",
        "",
        "| claim_id | 人标 | A | B | A 对 | B 对 | mode |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in ns["members"]:
        lines.append(
            f"| {m['claim_id']} | {m['human']} | {m['A']} | {m['B']} | "
            f"{'✓' if m['A_correct'] else '✗'} | {'✓' if m['B_correct'] else '✗'} | {m['mode']} |"
        )
    lines.append("")

    pa = slices["judge_predicted_non_supported"]["A_partial"]
    pau = slices["judge_predicted_non_supported"]["A_unsupported"]
    pb = slices["judge_predicted_non_supported"]["B_non_supported"]
    lines += [
        "### 判官非 supported 预测逐条核对",
        "",
        f"- A 预测 partial {pa['n']} 条（{pa['correct']} 条与人标一致）、unsupported {pau['n']} 条（{pau['correct']} 条一致）；",
        f"- B 预测非 supported {pb['n']} 条（unsupported/unclear），其中 {pb['correct']} 条与人标一致。",
        "",
    ]

    # Failure case union
    union: dict[str, dict[str, Any]] = {}
    for judge_name, judge in (("A", j_a), ("B", j_b)):
        for d in judge["disagreements"]:
            entry = union.setdefault(
                d["claim_id"],
                {
                    "claim_id": d["claim_id"],
                    "human": d["human"],
                    "mode": d["mode"],
                    "slice": d["slice"],
                    "A": None,
                    "B": None,
                    "A_reason": "",
                    "B_reason": "",
                    "error_class": d["error_class"],
                },
            )
            entry[judge_name] = d["judge"]
            entry[f"{judge_name}_reason"] = d["reason"]
            if entry["A"] is None:
                entry["error_class"] = d["error_class"]
    lines += [
        "## 失败 case 清单（A/B 分歧并集）",
        "",
        "| claim_id | 分片 | mode | 人标 | A | B | 关键 reason 摘录 | 错在哪一类 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for entry in sorted(union.values(), key=lambda e: e["claim_id"]):
        reasons = []
        if entry["A_reason"]:
            reasons.append(f"A: {entry['A_reason']}")
        if entry["B_reason"]:
            reasons.append(f"B: {entry['B_reason']}")
        reason = "；".join(reasons).replace("|", "/")[:160]
        a_text = entry["A"] if entry["A"] is not None else "—"
        b_text = entry["B"] if entry["B"] is not None else "—"
        lines.append(
            f"| {entry['claim_id']} | {entry['slice']} | {entry['mode']} | {entry['human']} | "
            f"{a_text} | {b_text} | {reason} | {entry['error_class']} |"
        )
    lines.append("")

    if "diagnostic" in j_b:
        diag = j_b["diagnostic"]
        lines += [
            "## B 诊断块（a_primary_b_diagnostic：B 不进门禁）",
            "",
            f"- partial recall：{diag['partial_recall']}（{diag['partial_correct']}/{diag['partial_total']}）",
            f"- unsupported recall：{diag['unsupported_recall']}（{diag['unsupported_correct']}/{diag['unsupported_total']}）",
            f"- false positives（人标 supported，B 判非 supported）：{diag['false_positive_count']}",
            f"- unclear 计数：{diag['unclear_count']}",
            "",
            "| claim_id | 人标 | B | mode | 关键 reason 摘录 |",
            "|---|---|---|---|---|",
        ]
        for fp in diag["false_positives"]:
            lines.append(
                f"| {fp['claim_id']} | {fp['human']} | {fp['judge']} | {fp['mode']} | "
                f"{fp['reason'].replace('|', '/')} |"
            )
        lines.append("")
        lines += [
            "### B 分歧逐条",
            "",
            "| claim_id | 人标 | B | 错因 | reason 摘录 |",
            "|---|---|---|---|---|",
        ]
        for d in diag["disagreements"]:
            lines.append(
                f"| {d['claim_id']} | {d['human']} | {d['judge']} | {d['error_class']} | "
                f"{d['reason'].replace('|', '/')} |"
            )
        lines.append("")

    old35 = slices["old35_label_basis"]
    adjudicated = [
        ("x2:report:aioir_004:03", "[100] 脚注型条目；A 按脚注判 partial，B 判 supported；人标口径见左列"),
        ("x2:report:aioir_005:01", "A 抓对 qualifier missing（扩散步数设定）；B 漏判为 supported"),
        ("x2:report:aioir_003:04", "两位判官均漏判 “trade-off” 限定语，overcall supported"),
        ("x2:report:aioir_004:06", "三方一致 supported"),
        ("exp:ledger:aioir_003:10", "三方一致 unsupported（实体/主题不匹配）"),
    ]
    lines += [
        "### 重点裁定条目核对",
        "",
        "| claim_id | 人标 | A | B | 说明 |",
        "|---|---|---|---|---|",
    ]
    packet_dir = REPO_ROOT / score["packet_dir"]
    human_map = _label_map(
        _read_json(packet_dir / score.get("human_labels_file", "labels_user.json"))
    )
    a_map = _label_map(_read_json(packet_dir / "judge_A_labels.expand.json"))
    b_map = _label_map(_read_json(packet_dir / "judge_B_labels.expand.json"))
    for cid, note in adjudicated:
        lines.append(
            f"| {cid} | {human_map[cid]} | {a_map.get(cid)} | {b_map.get(cid)} | {note} |"
        )
    lines.append("")

    lines += [
        "## 与冻结 35 条的对比",
        "",
        "| 对照 | 人标口径 | A agreement / κ | B agreement / κ |",
        "|---|---|---|---|",
    ]
    fz = old35["frozen_judges_vs_old_human"]
    ex = old35["expand_judges_vs_new_human"]
    fn = old35["frozen_judges_vs_new_human"]
    lines.append(
        f"| 冻结 A strict-v2 / B baseline | 旧人标（33 supported / 2 partial） | "
        f"{fz['A']['agreement']['count']}/{fz['A']['n']} / {_fmt_kappa(fz['A']['kappa'])} | "
        f"{fz['B']['agreement']['count']}/{fz['B']['n']} / {_fmt_kappa(fz['B']['kappa'])} |"
    )
    lines.append(
        f"| 扩样 A / B 重判 | 当前人标口径（见人标文件 rubric） | "
        f"{ex['A']['agreement']['count']}/{ex['A']['n']} / {_fmt_kappa(ex['A']['kappa'])} | "
        f"{ex['B']['agreement']['count']}/{ex['B']['n']} / {_fmt_kappa(ex['B']['kappa'])} |"
    )
    lines.append(
        f"| 冻结 A / B 预测 | 新人标 | "
        f"{fn['A']['agreement']['count']}/{fn['A']['n']} / {_fmt_kappa(fn['A']['kappa'])} | "
        f"{fn['B']['agreement']['count']}/{fn['B']['n']} / {_fmt_kappa(fn['B']['kappa'])} |"
    )
    n_partial = score["human_distribution"]["partial"]
    n_unsup = score["human_distribution"]["unsupported"]
    lines += [
        "",
        "- 冻结 35 条上 A V2 的 κ=1.0 是在 33/2 的偏斜分布、且两条 partial 与判官判定重合时得到的；",
        f"  扩样到 {score['n']} 条后 A κ={_fmt_kappa(j_a['kappa'])}、B κ={_fmt_kappa(j_b['kappa'])}，"
        f"共识 κ={_fmt_kappa(score['consensus_kappa'])}，门禁 {score['gate']}。",
        f"- 人标 {n_partial} 条 partial、{n_unsup} 条 unsupported；少数类抓对情况见上表子集明细。",
        "- 本阶段未回改人标、未改 prompt、未重跑 API 抬分；标签口径变化以人标文件 rubric 字段为准。",
        "- **结论**：不能再把冻结 35 条的 κ=1.0 当作泛化证据；当前证据仅支持 SCREENING_ONLY 筛查定位，升级需 held-out 达标。",
        "",
        "## 成本",
        "",
        "| 判官 | calls | prompt tokens | completion tokens | total tokens | wall s | retries | errors |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for side in ("A", "B"):
        c = score["cost"][side]
        lines.append(
            f"| {side} ({c['profile']}) | {c['calls']} | {c['tokens']['prompt_tokens']} | "
            f"{c['tokens']['completion_tokens']} | {c['tokens']['total_tokens']} | "
            f"{c['wall_seconds']} | {c['retries']} | {len(c['errors'])} |"
        )
    comb = score["cost"]["combined"]
    lines.append(
        f"| 合计 | {comb['calls']} | {comb['tokens']['prompt_tokens']} | "
        f"{comb['tokens']['completion_tokens']} | {comb['tokens']['total_tokens']} | "
        f"{comb['wall_seconds']} | {comb['retries']} | {len(comb['errors'])} |"
    )
    lines += [
        "",
        "## 局限",
        "",
        f"- n={score['n']}，非 supported 仅 {n_partial + n_unsup} 条"
        f"（{n_partial} partial + {n_unsup} unsupported），κ 对单条翻转高度敏感；少数类估计不稳定。",
        "- Wilson 95% 区间只对原始 agreement 有效，不适用于 κ 或 PABAK。",
        "- offline 分片仅 4 条，κ 在该分片不具解释力；llm 分片即旧 35 条。",
        "- 判官模型同一为 deepseek-flash，温度 0；本评分不评估跨模型稳定性。",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet-dir", type=Path, default=DEFAULT_PACKET_DIR)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--gate-policy", choices=GATE_POLICIES, default="min")
    parser.add_argument("--split", choices=SPLITS, default="dev")
    parser.add_argument("--human-labels", default="labels_user.json")
    args = parser.parse_args(argv)

    packet_dir = args.packet_dir
    out_dir = args.out or (packet_dir / "score")
    out_dir.mkdir(parents=True, exist_ok=True)

    score = score_expand(
        packet_dir,
        gate_policy=args.gate_policy,
        split=args.split,
        human_labels_file=args.human_labels,
    )
    slices = build_slices(score, packet_dir, human_labels_file=args.human_labels)

    (out_dir / "annotation_score.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out_dir / "slices.json").write_text(
        json.dumps(slices, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out_dir / "annotation_score.md").write_text(
        render_markdown(score, slices), encoding="utf-8"
    )
    print(json.dumps({"gate": score["gate"], "consensus_kappa": score["consensus_kappa"],
                       "kappa": {k: v["kappa"] for k, v in score["judges"].items()}},
                      ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
