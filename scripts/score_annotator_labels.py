"""Score an independent annotator's report-support labels against A/B/subagent.

Reads one label file (JSON or CSV; ``claim_id`` + ``label``) and compares it to
the frozen reference label files in the packet directory: ``judge_A_labels.json``,
``judge_B_labels.json``, ``labels_subagent.json``.  Reports raw agreement,
Cohen's kappa, PABAK and a Wilson CI per comparator.

Degenerate distributions (single-category side, chance agreement == 1, or no
paired labels) produce ``kappa: null`` plus a diagnostic note -- never a
fabricated ``0.0``.  Missing / unknown / duplicate ids are recorded
structurally instead of raising.  No network access and no provider
configuration are read here.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "report-support-full"
LABELS: tuple[str, ...] = ("supported", "partial", "unsupported", "unclear")

REFERENCE_FILES: dict[str, str] = {
    "A": "judge_A_labels.json",
    "B": "judge_B_labels.json",
    "subagent": "labels_subagent.json",
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_label_file(path: Path) -> list[tuple[str, str]]:
    """Return raw ``(claim_id, label)`` pairs from a JSON or CSV label file."""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".csv":
        rows = csv.DictReader(io.StringIO(text))
        pairs: list[tuple[str, str]] = []
        for row in rows:
            claim_id = str(row.get("claim_id") or "").strip()
            label = str(row.get("label") or "").strip()
            if claim_id:
                pairs.append((claim_id, label))
        return pairs

    payload = _read_json(path)
    if isinstance(payload, dict) and isinstance(payload.get("labels"), dict):
        return [(str(k).strip(), str(v).strip()) for k, v in payload["labels"].items()]
    if isinstance(payload, dict) and isinstance(payload.get("labels"), list):
        return [
            (str(item.get("claim_id") or "").strip(), str(item.get("label") or "").strip())
            for item in payload["labels"]
        ]
    if isinstance(payload, dict) and isinstance(payload.get("items"), list):
        return [
            (str(item.get("claim_id") or "").strip(), str(item.get("label") or "").strip())
            for item in payload["items"]
        ]
    if isinstance(payload, dict):
        return [(str(k).strip(), str(v).strip()) for k, v in payload.items()]
    if isinstance(payload, list):
        return [
            (str(item.get("claim_id") or "").strip(), str(item.get("label") or "").strip())
            for item in payload
        ]
    raise ValueError(f"{path}: unrecognized label file shape")


def _load_reference(path: Path) -> dict[str, str] | None:
    if not path.exists():
        return None
    try:
        pairs = parse_label_file(path)
    except (ValueError, KeyError, json.JSONDecodeError):
        return None
    return {cid: label for cid, label in pairs if cid}


def _canonical_ids(packet_dir: Path) -> list[str]:
    judge_a = packet_dir / "judge_A.json"
    if judge_a.exists():
        return [str(c["claim_id"]) for c in _read_json(judge_a)["claims"]]
    subset = packet_dir / "calibration_subset.json"
    if subset.exists():
        return [str(item["claim_id"]) for item in _read_json(subset)["items"]]
    return []


def wilson_ci(p: float, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [max(0.0, center - half), min(1.0, center + half)]


def compare(
    input_labels: dict[str, str], ref_labels: dict[str, str] | None, ids: list[str]
) -> dict[str, Any]:
    pairs = [
        (input_labels[cid], ref_labels[cid])
        for cid in ids
        if cid in input_labels and ref_labels and cid in ref_labels
    ]
    n_pair = len(pairs)
    if ref_labels is None:
        return {
            "n": 0,
            "agreement": 0.0,
            "kappa": None,
            "pabak": 0.0,
            "wilson_ci": [0.0, 0.0],
            "degenerate": True,
            "note": "reference label file unavailable; comparator metrics not computed.",
        }

    agreement = sum(1 for a, b in pairs if a == b) / n_pair if n_pair else 0.0
    pabak_value = 2.0 * agreement - 1.0 if n_pair else 0.0

    degenerate = False
    kappa: float | None = None
    note = ""
    if n_pair == 0:
        degenerate = True
        note = "no paired labels with this comparator; kappa undefined."
    else:
        left = Counter(a for a, _ in pairs)
        right = Counter(b for _, b in pairs)
        degenerate = len(left) <= 1 or len(right) <= 1
        chance = sum(left[label] * right[label] for label in LABELS) / (
            n_pair * n_pair
        )
        if chance >= 1.0:
            kappa = None
            note = "chance agreement is 1.0; kappa undefined."
        else:
            observed = agreement
            kappa = (observed - chance) / (1 - chance)
            if degenerate:
                note = (
                    "single-category distribution on one side; degenerate is a "
                    "prevalence diagnostic only and does not mean kappa is "
                    "incalculable. PABAK and raw agreement are reported alongside."
                )

    return {
        "n": n_pair,
        "agreement": round(agreement, 4),
        "kappa": None if kappa is None else round(kappa, 4),
        "pabak": round(pabak_value, 4),
        "wilson_ci": [round(x, 4) for x in wilson_ci(agreement, n_pair)],
        "degenerate": degenerate,
        "note": note,
    }


def compute_score(
    labels_path: Path,
    packet_dir: Path,
    annotator_kind: str,
    judge_a_path: Path | None = None,
) -> dict[str, Any]:
    canonical = _canonical_ids(packet_dir)
    raw = parse_label_file(labels_path)

    input_labels: dict[str, str] = {}
    duplicates: list[str] = []
    for cid, label in raw:
        if not cid:
            continue
        if cid in input_labels:
            duplicates.append(cid)
            continue
        input_labels[cid] = label

    canonical_set = set(canonical)
    ids_unknown = sorted(cid for cid in input_labels if cid not in canonical_set)
    labels_missing = sorted(cid for cid in canonical if cid not in input_labels)

    paired: list[str] = []
    invalid: dict[str, str] = {}
    for cid in canonical:
        label = input_labels.get(cid, "")
        if not label:
            continue
        if label not in LABELS:
            invalid[cid] = label
            continue
        paired.append(cid)

    dist = Counter(input_labels[cid] for cid in paired)
    label_dist = {label: dist.get(label, 0) for label in LABELS}

    ref_paths = {
        "A": judge_a_path
        if judge_a_path is not None
        else packet_dir / REFERENCE_FILES["A"],
        "B": packet_dir / REFERENCE_FILES["B"],
        "subagent": packet_dir / REFERENCE_FILES["subagent"],
    }
    references = {name: _load_reference(path) for name, path in ref_paths.items()}
    comparisons = {
        name: compare(
            {cid: input_labels[cid] for cid in paired}, references[name], paired
        )
        for name in REFERENCE_FILES
    }

    agreement = {name: comparisons[name]["agreement"] for name in REFERENCE_FILES}
    kappa = {name: comparisons[name]["kappa"] for name in REFERENCE_FILES}
    pabak = {name: comparisons[name]["pabak"] for name in REFERENCE_FILES}
    wilson = {name: comparisons[name]["wilson_ci"] for name in REFERENCE_FILES}
    degenerate = {name: comparisons[name]["degenerate"] for name in REFERENCE_FILES}

    a_kappa = kappa["A"]
    b_kappa = kappa["B"]
    consensus_kappa = (
        min(a_kappa, b_kappa)
        if a_kappa is not None and b_kappa is not None
        else None
    )
    consensus_basis = "min(kappa.A,kappa.B)"
    gate = (
        "MEASURED_CANDIDATE"
        if annotator_kind == "human"
        and len(paired) >= 30
        and a_kappa is not None
        and b_kappa is not None
        and consensus_kappa is not None
        and consensus_kappa >= 0.60
        else "SCREENING_ONLY"
    )
    human_calibration = gate == "MEASURED_CANDIDATE"

    notes: list[str] = [
        f"n={len(paired)} paired labels; denominator = canonical packet ids "
        "carrying a non-empty allowed label in the input file.",
        f"Annotator kind: {annotator_kind}. "
        + (
            "Human calibration candidate only when n>=30, kappa.A and kappa.B "
            "are both defined, and their minimum >= 0.60."
            if annotator_kind == "human"
            else "Model annotator: human_calibration is always false; this run "
            "can evidence reproducibility between model annotators only."
        ),
        "A computable kappa of 0.0 means no agreement beyond chance; it is "
        "not a missing-data or undefined result.",
        "`degenerate` marks a single-category prevalence on one side and is a "
        "diagnostic only; it does not mean kappa is incalculable.",
        "The gate uses the minimum of kappa.A and kappa.B; the subagent kappa "
        "is diagnostic only and does not enter the gate.",
    ]
    if labels_missing:
        notes.append(f"{len(labels_missing)} canonical ids missing a label: {labels_missing}")
    if ids_unknown:
        notes.append(f"{len(ids_unknown)} input ids not in the packet: {ids_unknown}")
    if duplicates:
        notes.append(f"duplicate ids kept first occurrence: {sorted(set(duplicates))}")
    if invalid:
        notes.append(f"non-allowed labels excluded from paired count: {invalid}")
    for name, item in comparisons.items():
        if item["note"]:
            notes.append(f"{name}: {item['note']}")
    if gate != "MEASURED_CANDIDATE":
        reasons = []
        if annotator_kind != "human":
            reasons.append("annotator is not human")
        if len(paired) < 30:
            reasons.append("n<30")
        if a_kappa is None or b_kappa is None:
            reasons.append("kappa.A or kappa.B is not defined")
        elif consensus_kappa is not None and consensus_kappa < 0.60:
            reasons.append(f"min(kappa.A,kappa.B) {consensus_kappa:.4f} < 0.60")
        notes.append("Gate SCREENING_ONLY: " + "; ".join(reasons) + ".")

    return {
        "schema": "p3c-annotation-score-v1",
        "n": len(paired),
        "annotator_kind": annotator_kind,
        "label_dist": label_dist,
        "agreement": agreement,
        "kappa": kappa,
        "pabak": pabak,
        "wilson_ci": wilson,
        "degenerate": degenerate,
        "consensus_kappa": consensus_kappa,
        "consensus_basis": consensus_basis,
        "labels_missing": labels_missing,
        "ids_unknown": ids_unknown,
        "ids_duplicate": sorted(set(duplicates)),
        "gate": gate,
        "human_calibration": human_calibration,
        "notes": notes,
    }


def render_markdown(score: dict[str, Any]) -> str:
    consensus = score.get("consensus_kappa")
    consensus_text = "null" if consensus is None else f"{consensus:.4f}"
    lines = [
        "# P3c 标注者标签评分",
        "",
        f"- **样本 n**：{score['n']}",
        f"- **标注者类型**：{score['annotator_kind']}",
        f"- **门禁**：**{score['gate']}**；**human_calibration**：{score['human_calibration']}",
        f"- **consensus κ**（{score.get('consensus_basis', 'min(kappa.A,kappa.B)')}）：{consensus_text}",
        "",
        "## 标签分布",
        "",
        "| label | count |",
        "|---|---:|",
    ]
    for label in LABELS:
        lines.append(f"| {label} | {score['label_dist'][label]} |")
    lines += [
        "",
        "## 与既有标注者对照",
        "",
        "| comparator | agreement | kappa | PABAK | Wilson CI | degenerate |",
        "|---|---:|---:|---:|---|---|",
    ]
    for name in ("A", "B", "subagent"):
        kappa_value = score["kappa"][name]
        kappa_text = "null" if kappa_value is None else f"{kappa_value:.4f}"
        ci = score["wilson_ci"][name]
        lines.append(
            f"| {name} | {score['agreement'][name]:.4f} | {kappa_text} | "
            f"{score['pabak'][name]:.4f} | [{ci[0]:.4f}, {ci[1]:.4f}] | "
            f"{score['degenerate'][name]} |"
        )
    lines += [
        "",
        "## 异常记录",
        "",
        f"- labels_missing（{len(score['labels_missing'])}）：{', '.join(score['labels_missing']) or '无'}",
        f"- ids_unknown（{len(score['ids_unknown'])}）：{', '.join(score['ids_unknown']) or '无'}",
        f"- ids_duplicate（{len(score['ids_duplicate'])}）：{', '.join(score['ids_duplicate']) or '无'}",
        "",
        "## 备注",
        "",
    ]
    lines.extend(f"- {note}" for note in score["notes"])
    lines += [
        "",
        "κ 仅在无配对或期望一致率为 1 时记为 null（不伪造 0.0）；单侧常数的 degenerate 只是诊断。",
    ]
    if score["annotator_kind"] == "human":
        if score["human_calibration"]:
            footer = (
                "本评分按 human 标签计算；gate=MEASURED_CANDIDATE，"
                "仍需独立复核/扩样后才能称为最终校准结论。"
            )
        else:
            footer = "本评分按 human 标签计算；gate 未通过，仍不是校准结论。"
    else:
        footer = "本评分只作筛查性证据，不构成人类校准结论。"
    lines += ["", footer]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--packet-dir", type=Path, default=DEFAULT_PACKET_DIR)
    parser.add_argument(
        "--annotator-kind", choices=("human", "model"), default="model"
    )
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument(
        "--judge-a",
        type=Path,
        default=None,
        help="override the A reference label file (default: judge_A_labels.json)",
    )
    args = parser.parse_args(argv)

    if args.judge_a is not None and not args.judge_a.exists():
        print(f"judge-a reference file not found: {args.judge_a}")
        return 3

    out_dir = args.out or (args.packet_dir / "p3c")
    score = compute_score(
        args.labels,
        args.packet_dir,
        args.annotator_kind,
        judge_a_path=args.judge_a,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "annotation_score.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out_dir / "annotation_score.md").write_text(
        render_markdown(score), encoding="utf-8"
    )
    print(json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
