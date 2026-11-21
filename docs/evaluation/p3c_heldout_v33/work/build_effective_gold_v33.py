"""Build the FROZEN effective gold for P3c held-out v3.3.

Pipeline (fully scripted, no hand editing of labels):
  1. Parse the user's blind markdown sheet independently; verify 80 rows,
     unique ids, and every id exists in the packet N-layer set.
  2. Reproduce the mention-fixed baseline from the normalized md labels plus
     the five user-authorized mention-rule changes; cross-check against the
     read-only mention-fixed gold file.
  3. Start from the proposed gold. Confirm the 3 proposed changes (already
     written into proposed rows; from must match mention-fixed baseline).
  4. Apply the 11 user-adopted supported-side advisory changes.
  5. Record two user confirmations: gaussian:06 stays unsupported (3.8 MB vs
     claim 5.8 MB); bit:15 stays partial under the mention rule and keeps a
     review_warning about the unsupported deeper-decoder comparative.

Output: labels_effective_v33.json (status FROZEN, effective=true).

Read-only inputs are never modified.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

V33 = Path(__file__).resolve().parents[1]
WORK = V33 / "work"
PACKET = V33 / "packet.json"
MENTION = V33 / "labels_gold_v33_mention_fixed.json"
PROPOSED = V33 / "labels_gold_v33_proposed.json"
SHEET = V33 / "annotation_sheet_n_v33.md"
OUT = V33 / "labels_effective_v33.json"

VALID_LABELS = {"supported", "partial", "unsupported"}

# Explicit adopted change plan (claim_id -> expected from/to). The actual
# reason/quote/page are copied from the proposed gold's own change lists.
EXPECTED_PROPOSED = {
    "v33:h:controlnet-conditional:04": ("unsupported", "partial"),
    "v33:n:chartqa-chart-qa:01": ("unsupported", "supported"),
    "v33:h:timesnet-time-series:04": ("unsupported", "partial"),
}

EXPECTED_ADVISORY = {
    "v33:h:bit-change-detection:12": ("supported", "partial"),
    "v33:h:swin-unetr-brain-tumor:13": ("supported", "unsupported"),
    "v33:h:swin-unetr-brain-tumor:14": ("supported", "unsupported"),
    "v33:h:swin-unetr-brain-tumor:15": ("supported", "partial"),
    "v33:h:gaussian-splatting:04": ("supported", "partial"),
    "v33:h:chartqa-chart-qa:04": ("supported", "partial"),
    "v33:h:whisper-asr:05": ("supported", "partial"),
    "v33:h:timesnet-time-series:05": ("supported", "unsupported"),
    "v33:h:clip-transferable-vision:13": ("supported", "unsupported"),
    "v33:h:codet5-code-pretrain:06": ("supported", "unsupported"),
    "v33:h:codet5-code-pretrain:08": ("supported", "partial"),
}

# User confirmations that are NOT label flips but must be recorded.
GAUSSIAN_06 = "v33:h:gaussian-splatting:06"
BIT_15 = "v33:h:bit-change-detection:15"

BIT15_REVIEW_WARNING = (
    "论文未佐证 claim 中“优于更深解码器（better precision than deeper decoder "
    "configurations）”的比较级：Table VI 仅测到 decoder depth 8；PDF p11 仅称"
    "进一步加深解码器或有性能增益，证据句只陈述效率/精度权衡。本条按用户 "
    "mention 规则保留 partial，正式判官复核时需注意该比较级无证据支撑。"
)

SECTION = re.compile(r"^## (v33:[^\n]+)\n", re.M)
LABEL = re.compile(r"\*\*label\*\*:(.*)")
NOTES = re.compile(r"\*\*notes\*\*:(.*)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_sheet() -> list[dict]:
    text = SHEET.read_text(encoding="utf-8")
    heads = list(SECTION.finditer(text))
    rows: list[dict] = []
    for i, m in enumerate(heads):
        cid = m.group(1).strip()
        body = text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        raw = ""
        notes = ""
        for line in body.splitlines():
            lm = LABEL.search(line)
            nm = NOTES.search(line)
            if lm:
                raw = lm.group(1).strip()
            if nm:
                notes = nm.group(1).strip().strip('"').strip("“”").strip()
        token = re.sub(r"[^A-Za-z]", "", raw).lower()
        if token == "unsupport":
            token = "unsupported"
        label = token if token in VALID_LABELS else None
        rows.append({"claim_id": cid, "label_raw": raw, "label": label, "notes": notes})
    return rows


def main() -> None:
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    packet_by_id = {c["claim_id"]: c for c in packet["claims"]}
    packet_n = {c["claim_id"] for c in packet["claims"] if c["layer"] == "N"}

    mention = json.loads(MENTION.read_text(encoding="utf-8"))
    proposed = json.loads(PROPOSED.read_text(encoding="utf-8"))

    # --- 1. independent md parse + completeness/uniqueness/unknown-id checks ---
    sheet_rows = parse_sheet()
    sheet_ids = [r["claim_id"] for r in sheet_rows]
    if len(sheet_rows) != 80:
        raise SystemExit(f"md sections != 80: {len(sheet_rows)}")
    if len(set(sheet_ids)) != 80:
        dupes = [x for x, n in Counter(sheet_ids).items() if n > 1]
        raise SystemExit(f"duplicate md ids: {dupes}")
    unknown = [x for x in sheet_ids if x not in packet_n]
    if unknown:
        raise SystemExit(f"md ids unknown to packet: {unknown}")
    missing = sorted(packet_n - set(sheet_ids))
    if missing:
        raise SystemExit(f"packet N ids missing from md: {missing}")
    unresolved = [r["claim_id"] for r in sheet_rows if r["label"] is None]
    if unresolved:
        raise SystemExit(f"unresolved md labels: {unresolved}")

    md_labels = {r["claim_id"]: r["label"] for r in sheet_rows}
    md_notes = {r["claim_id"]: r["notes"] for r in sheet_rows}

    # --- 2. reproduce mention-fixed baseline: md labels + 5 mention-rule flips ---
    baseline = dict(md_labels)
    for ch in mention["rule_changes"]:
        baseline[ch["claim_id"]] = ch["to"]
    mf_labels = {r["claim_id"]: r["label"] for r in mention["rows"]}
    if baseline != mf_labels:
        diff = {cid: (baseline[cid], mf_labels[cid]) for cid in baseline if baseline[cid] != mf_labels[cid]}
        raise SystemExit(f"mention-fixed baseline mismatch: {diff}")

    pro_labels = {r["claim_id"]: r["label"] for r in proposed["rows"]}
    pro_rows = {r["claim_id"]: dict(r) for r in proposed["rows"]}

    # --- 3. confirm the 3 proposed changes (from must equal mention-fixed) ---
    changes: list[dict] = []
    prop_by_id = {c["claim_id"]: c for c in proposed["changes"]}
    for cid, (frm, to) in EXPECTED_PROPOSED.items():
        entry = prop_by_id[cid]
        if mf_labels[cid] != frm:
            raise SystemExit(f"proposed {cid}: mention-fixed {mf_labels[cid]} != expected from {frm}")
        if pro_labels[cid] != to:
            raise SystemExit(f"proposed {cid}: proposed row {pro_labels[cid]} != expected to {to}")
        if (entry["from"], entry["to"]) != (frm, to):
            raise SystemExit(f"proposed entry mismatch {cid}: {entry['from']}->{entry['to']}")
        changes.append({
            "claim_id": cid,
            "hardcase_type": entry.get("hardcase_type"),
            "from": frm,
            "to": to,
            "source": "proposed",
            "reason": entry["reason"],
            "rule_basis": entry.get("rule_basis"),
            "pdf_page": entry.get("pdf_page"),
            "pdf_quote": entry.get("pdf_quote"),
            "confidence": entry.get("confidence"),
        })

    # --- 4. apply the 11 adopted advisory supported-side changes ---
    adv_by_id = {c["claim_id"]: c for c in proposed["advisory_supported_side_changes"]}
    for cid, (frm, to) in EXPECTED_ADVISORY.items():
        entry = adv_by_id[cid]
        if pro_labels[cid] != frm:
            raise SystemExit(f"advisory {cid}: proposed row {pro_labels[cid]} != expected from {frm}")
        if (entry["from"], entry["to"]) != (frm, to):
            raise SystemExit(f"advisory entry mismatch {cid}: {entry['from']}->{entry['to']}")
        pro_rows[cid]["label"] = to
        pro_rows[cid]["rule_applied"] = f"advisory: {entry.get('category') or entry.get('rule_basis')} -> {to}"
        changes.append({
            "claim_id": cid,
            "hardcase_type": entry.get("hardcase_type"),
            "from": frm,
            "to": to,
            "source": "advisory",
            "reason": entry["reason"],
            "rule_basis": entry.get("category"),
            "pdf_page": entry.get("pdf_page"),
            "pdf_quote": entry.get("pdf_quote"),
            "confidence": entry.get("confidence"),
        })

    # --- 5. user confirmations on the two non-flip rows ---
    if pro_rows[GAUSSIAN_06]["label"] != "unsupported":
        raise SystemExit(f"gaussian:06 expected unsupported, got {pro_rows[GAUSSIAN_06]['label']}")
    pro_rows[GAUSSIAN_06]["note"] = (
        "claim 写 5.8 MB；PDF p9 证据为 3.8 MB（对比其 9 MB），数字错在 claim 侧，"
        "判 unsupported。用户口述曾记为 blank，md 表内标注 unsupported，冻结版以 md 为准。"
    )
    if pro_rows[BIT_15]["label"] != "partial":
        raise SystemExit(f"bit:15 expected partial, got {pro_rows[BIT_15]['label']}")
    pro_rows[BIT_15]["review_warning"] = BIT15_REVIEW_WARNING

    # --- recompute distributions from packet slice/hardcase_type ---
    final_labels = {cid: r["label"] for cid, r in pro_rows.items()}
    counts = Counter(final_labels.values())
    counts = {k: counts.get(k, 0) for k in ("supported", "partial", "unsupported")}
    if len(final_labels) != 80:
        raise SystemExit(f"effective rows != 80: {len(final_labels)}")
    minority = counts["partial"] + counts["unsupported"]

    hardcase_ids = [c["claim_id"] for c in packet["claims"] if c.get("slice") == "hardcase"]
    natural_ids = [c["claim_id"] for c in packet["claims"] if c.get("slice") == "natural"]
    hc_supported = sum(final_labels[c] == "supported" for c in hardcase_ids)

    matrix: dict[str, Counter] = {}
    for cid in hardcase_ids:
        htype = packet_by_id[cid].get("hardcase_type") or "natural"
        matrix.setdefault(htype, Counter())[final_labels[cid]] += 1
    matrix["natural"] = Counter(final_labels[c] for c in natural_ids)
    matrix_out = {k: dict(v) for k, v in sorted(matrix.items())}

    out = {
        "schema": "p3c-v33-gold-effective",
        "effective": True,
        "confirmed_by": "user",
        "confirmed_at": "2026-11-21",
        "status": "FROZEN",
        "derived_from": {
            "user_sheet_md": "docs/evaluation/p3c_heldout_v33/annotation_sheet_n_v33.md",
            "user_sheet_md_sha256": sha256(SHEET),
            "mention_fixed_gold": "docs/evaluation/p3c_heldout_v33/labels_gold_v33_mention_fixed.json",
            "mention_fixed_sha256": sha256(MENTION),
            "proposed_gold": "docs/evaluation/p3c_heldout_v33/labels_gold_v33_proposed.json",
            "proposed_sha256": sha256(PROPOSED),
            "packet": "docs/evaluation/p3c_heldout_v33/packet.json",
            "packet_sha256": sha256(PACKET),
        },
        "construction": (
            "Starting from the proposed gold, the 3 proposed adjudications are confirmed "
            "against the mention-fixed baseline, then the 11 user-adopted supported-side "
            "advisory changes are applied. The five mention-rule partials are preserved. "
            "gaussian:06 is confirmed unsupported; bit:15 stays partial under the mention "
            "rule with a retained review_warning."
        ),
        "change_provenance": changes,
        "counts": {
            "supported": counts["supported"],
            "partial": counts["partial"],
            "unsupported": counts["unsupported"],
            "total": 80,
        },
        "minority_count": minority,
        "hardcase_supported": {
            "count": hc_supported,
            "total": len(hardcase_ids),
            "proportion": round(hc_supported / len(hardcase_ids), 4),
        },
        "distribution": {
            "counts": counts,
            "total": 80,
            "minority": minority,
            "hardcase_by_label": matrix_out,
        },
        "notes": [
            "gaussian-splatting:06 最终口径为 unsupported（非 blank）：claim 写平均模型大小 "
            "5.8 MB，PDF p9 证据为 3.8 MB（对比其 9 MB）；evidence 与 PDF 一致，数字错在 "
            "claim 侧。",
            "bit-change-detection:15 维持 partial（mention 规则覆盖），行内保留 review_warning："
            "“优于更深解码器”的比较级论文未佐证，Table VI 仅测到 decoder depth 8，p11 称进一步"
            "加深或有增益；证据句仅为效率/精度权衡。",
            "口径差异说明：用户口述曾将 gaussian-splatting:06 记为 blank，但 md 标注表内该条标注为 "
            "unsupported；冻结版以用户 md 表为准（unsupported），此处保留差异记录以备追溯。",
        ],
        "rows": [pro_rows[cid] for cid in sorted(pro_rows)],
    }

    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", OUT)
    print("counts", counts, "minority", minority, "hardcase_supported", out["hardcase_supported"])
    print("changes", len(changes))


if __name__ == "__main__":
    main()
