"""Independent second-pass precheck for the P3c held-out v2 probe.

Read-only over the frozen annotation packet; writes probe/precheck.json.
No network access, no prompt mutation, no key read into output.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v2"
PROBE_DIR = PACKET_DIR / "probe"

LABELS = ("supported", "partial", "unsupported", "unclear")

# Substantive diffs recorded in annotation_sheet_diff.md.
EXPECTED_DIFF = {
    "ho2:aioir_006:23": "supported",
    "ho2:aioir_008:09": "unsupported",
    "ho2:aioir_010:11": "supported",
    "ho2:aioir_010:25": "supported",
}
# Whitespace-only diffs -> supported per annotator decision.
WHITESPACE_DIFF = {"ho2:aioir_007:20": "supported", "ho2:aioir_006:04": "supported"}


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    packet = _read_json(PACKET_DIR / "packet.json")
    claims = packet["claims"]
    packet_ids = [str(c["claim_id"]) for c in claims]
    packet_set = set(packet_ids)

    labels_payload = _read_json(PACKET_DIR / "labels_user.json")
    human = {str(k): str(v) for k, v in labels_payload["labels"].items()}

    # CSV id set.
    with (PACKET_DIR / "annotation_sheet.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    csv_ids = [str(r["claim_id"]) for r in rows]

    summary = _read_json(PACKET_DIR / "build_summary.json")

    problems: list[str] = []

    # 1. label coverage / validity / duplicates.
    dup_labels = [cid for cid, n in Counter(human.keys()).items() if n > 1]
    unknown = sorted(cid for cid in human if cid not in packet_set)
    missing = sorted(cid for cid in packet_ids if cid not in human)
    invalid = {cid: human[cid] for cid in human if human[cid] not in LABELS}
    if len(human) != 113:
        problems.append(f"label count {len(human)} != 113")
    if dup_labels:
        problems.append(f"duplicate label ids: {dup_labels}")
    if unknown:
        problems.append(f"unknown label ids: {unknown}")
    if missing:
        problems.append(f"missing label ids: {missing}")
    if invalid:
        problems.append(f"invalid labels: {invalid}")

    label_dist = Counter(human.values())

    # 2. diff consistency.
    diff_mismatches = {}
    for cid, expected in {**EXPECTED_DIFF, **WHITESPACE_DIFF}.items():
        actual = human.get(cid)
        if actual != expected:
            diff_mismatches[cid] = {"expected": expected, "actual": actual}
    if diff_mismatches:
        problems.append(f"diff mismatches: {diff_mismatches}")

    # 3. CSV vs packet id set.
    if set(csv_ids) != packet_set:
        problems.append(
            f"csv/packet id set mismatch: only_csv={sorted(set(csv_ids)-packet_set)} "
            f"only_packet={sorted(packet_set-set(csv_ids))}"
        )
    if len(csv_ids) != len(set(csv_ids)):
        problems.append("csv ids duplicated")

    # 4. originals vs duplicates.
    dup_map = summary["dup_mapping"]
    originals = [c for c in claims if not c.get("duplicate_of")]
    duplicates = [c for c in claims if c.get("duplicate_of")]
    if len(originals) != 101:
        problems.append(f"originals {len(originals)} != 101")
    if len(duplicates) != 12:
        problems.append(f"duplicates {len(duplicates)} != 12")
    mapping_mismatch = []
    for c in duplicates:
        if c["duplicate_of"] != dup_map.get(c["claim_id"]):
            mapping_mismatch.append(c["claim_id"])
    if mapping_mismatch:
        problems.append(f"duplicate_of mismatches: {mapping_mismatch}")
    # every duplicate's original must exist and share text/evidence.
    by_id = {c["claim_id"]: c for c in claims}
    text_mismatch = []
    for c in duplicates:
        orig = by_id.get(c["duplicate_of"])
        if orig is None:
            text_mismatch.append((c["claim_id"], "missing original"))
        elif orig["claim_text"] != c["claim_text"] or orig["evidence_text"] != c["evidence_text"]:
            text_mismatch.append(c["claim_id"])
    if text_mismatch:
        problems.append(f"duplicate text mismatch: {text_mismatch}")

    # 5. risk tag counts on originals only (cross-check build_summary).
    tag_counter: Counter[str] = Counter()
    for c in originals:
        for tag in c.get("risk_tags", []):
            tag_counter[tag] += 1
    tag_check = {tag: tag_counter.get(tag, 0) for tag in ("footnote", "qualifier", "table", "trade-off", "verbatim")}
    for tag, expected in summary["risk_tag_counts"].items():
        if tag_counter.get(tag, 0) != expected:
            problems.append(f"risk tag {tag}: observed {tag_counter.get(tag, 0)} != summary {expected}")

    # 6. duplicate inherited labels equal their original labels.
    dup_inherit_mismatch = []
    for c in duplicates:
        orig_label = human.get(c["duplicate_of"])
        if human.get(c["claim_id"]) != orig_label:
            dup_inherit_mismatch.append({"dup": c["claim_id"], "orig": c["duplicate_of"],
                                         "dup_label": human.get(c["claim_id"]),
                                         "orig_label": orig_label})
    if dup_inherit_mismatch:
        problems.append(f"duplicate inheritance mismatch: {dup_inherit_mismatch}")

    out = {
        "packet_n": len(claims),
        "csv_rows": len(rows),
        "labels_n": len(human),
        "label_distribution": {l: label_dist.get(l, 0) for l in LABELS},
        "unknown_ids": unknown,
        "missing_ids": missing,
        "duplicate_label_ids": dup_labels,
        "invalid_labels": invalid,
        "diff_check": {
            "expected_substantive": EXPECTED_DIFF,
            "whitespace_only": WHITESPACE_DIFF,
            "mismatches": diff_mismatches,
        },
        "csv_packet_id_set_match": set(csv_ids) == packet_set,
        "originals_n": len(originals),
        "duplicates_n": len(duplicates),
        "duplicate_of_mapping": {c["claim_id"]: c["duplicate_of"] for c in duplicates},
        "risk_tag_counts_originals": tag_check,
        "duplicate_inheritance_mismatch": dup_inherit_mismatch,
        "problems": problems,
        "pass": not problems,
    }
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    (PROBE_DIR / "precheck.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"pass": out["pass"], "problems": problems,
                      "labels_n": len(human), "originals": len(originals),
                      "duplicates": len(duplicates), "dist": out["label_distribution"],
                      "tags": tag_check}, ensure_ascii=False, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
