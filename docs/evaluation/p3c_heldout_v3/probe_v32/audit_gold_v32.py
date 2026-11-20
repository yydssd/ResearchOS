"""Gold-vs-evidence audit for the P3c held-out v3.2 N layer.

This does NOT overwrite user labels. It lists claims whose current ``supported``
label appears inconsistent with the annotation spec's evidence-only rule, so the
label owner can confirm or reject each one. It also reports a sensitivity
scenario under those candidate corrections and the existing judge outputs.

Writes ``probe_v32/gold_audit_v32.json`` and ``gold_audit_v32.md``.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE_DIR = PACKET_DIR / "probe_v32"
SHEET = PACKET_DIR / "annotation_sheet_n_v3.csv"

# Candidate corrections, based only on the supplied claim/evidence and the
# spec's evidence-only rule. "current" is what the label owner wrote.
CANDIDATES: list[dict[str, str]] = [
    {"claim_id": "w3b:n:aioir_011:05", "proposed": "partial",
     "issue": "scope",
     "basis": "claim says 'across all dehazing benchmarks'; evidence says only 'on the SOTS indoor set'."},
    {"claim_id": "w3b:n:aioir_012:01", "proposed": "partial",
     "issue": "scope",
     "basis": "claim adds 'For every image restoration task'; evidence has no universal scope."},
    {"claim_id": "w3b:n:aioir_012:03", "proposed": "partial",
     "issue": "scope",
     "basis": "claim adds 'For every image restoration task'; evidence says only 'across diverse degradation settings'."},
    {"claim_id": "w3b:n:aioir_012:04", "proposed": "partial",
     "issue": "result_strength",
     "basis": "evidence says 'substantial improvements, opportunities remain'; it does not assert 'outperforms state-of-the-art'."},
    {"claim_id": "w3b:n:aioir_012:05", "proposed": "unsupported",
     "issue": "number",
     "basis": "claim says 0.690 dB; evidence says 0.64 dB."},
    {"claim_id": "w3b:n:aioir_013:01", "proposed": "partial",
     "issue": "comparison",
     "basis": "claim adds DiffBIR as a baseline; evidence compares the variants only to IRControlNet."},
    {"claim_id": "w3b:n:aioir_014:03", "proposed": "partial",
     "issue": "scope",
     "basis": "claim adds 'For every image restoration task'; evidence describes the method without that scope."},
    {"claim_id": "w3b:n:aioir_017:01", "proposed": "partial",
     "issue": "scope",
     "basis": "claim adds 'For every image restoration task'; evidence only reports the SIDD comparison."},
    {"claim_id": "w3b:n:aioir_017:07", "proposed": "unsupported",
     "issue": "mechanism",
     "basis": "evidence says the HIN block improves 'modeling capacity'; it does not state receptive-field expansion or feature robustness."},
    {"claim_id": "w3b:n:aioir_018:01", "proposed": "unsupported",
     "issue": "entity",
     "basis": "claim names DnCNN+; evidence names DGUNet+ as the method with the 0.32/0.20 dB gains."},
    {"claim_id": "w3b:n:aioir_018:02", "proposed": "unsupported",
     "issue": "result_absent",
     "basis": "evidence is only a figure caption ('Visual comparison ... 10%'); it does not state that DGUNet/DGUNet+ outperform others."},
    {"claim_id": "w3b:n:aioir_019:03", "proposed": "partial",
     "issue": "scope",
     "basis": "claim says 'For all image restoration tasks'; evidence says 'single image dehazing'."},
    {"claim_id": "w3b:n:aioir_020:01", "proposed": "unsupported",
     "issue": "entity",
     "basis": "claim names DnCNN; evidence refers to 'our approach', i.e. the paper's own method, with those gains over RIDNet."},
    {"claim_id": "w3b:n:aioir_020:02", "proposed": "partial",
     "issue": "scope",
     "basis": "claim adds 'For every image restoration task'; evidence only covers denoising RAW and sRGB images."},
    {"claim_id": "w3b:n:aioir_012:06", "proposed": "unsupported",
     "issue": "entity",
     "basis": "claim names OneRestore as the method competing with UniProcessor; evidence names MoCE-IR, the paper's own method."},
]

JUDGE_UNDERCALLS: list[dict[str, str]] = [
    {"claim_id": "w3b:n:aioir_011:06", "current": "unsupported", "judge": "partial",
     "basis": "claim adds 'For every image restoration task'; the evidence has no universal scope. The judge's partial under-calls the label owner's unsupported."},
    {"claim_id": "w3b:n:aioir_013:03", "current": "unsupported", "judge": "partial",
     "basis": "claim asserts 's = 0.550'; the cited evidence never states s=0.550. A central absent number should be unsupported, not partial."},
]

LABELS = ("supported", "partial", "unsupported")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _score(gold: dict[str, str], judge: dict[str, str], ids: list[str]) -> dict[str, Any]:
    n = len(ids)
    agree = sum(1 for cid in ids if gold[cid] == judge[cid])
    recalls = {}
    for label in LABELS:
        ids_l = [cid for cid in ids if gold[cid] == label]
        correct = [cid for cid in ids_l if judge[cid] == label]
        recalls[label] = {"correct": len(correct), "total": len(ids_l),
                          "recall": round(len(correct) / len(ids_l), 4) if ids_l else None}
    minority = [cid for cid in ids if gold[cid] != "supported"]
    spec_correct = [cid for cid in minority if judge[cid] != "supported"]
    measured = [v["recall"] for v in recalls.values() if v["recall"] is not None]
    return {
        "n": n,
        "agreement": {"count": agree, "ratio": round(agree / n, 4)},
        "recalls": recalls,
        "supported_specificity": {"correct": len(spec_correct), "total": len(minority),
                                  "ratio": round(len(spec_correct) / len(minority), 4) if minority else None},
        "balanced_accuracy": round(sum(measured) / len(measured), 4) if measured else None,
    }


def main() -> int:
    packet = _read_json(PACKET_DIR / "packet.json")
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    by_id = {c["claim_id"]: c for c in n_claims}
    rows = {r["claim_id"]: r for r in csv.DictReader(SHEET.open(encoding="utf-8-sig"))}
    current = {cid: r["label"].strip().lower() for cid, r in rows.items()
               if r["label"].strip().lower() in LABELS}
    scored_ids = [c["claim_id"] for c in n_claims if c["claim_id"] in current]

    missing = [cid for cid in CANDIDATES if cid["claim_id"] not in by_id]
    wrong_current = [cid for cid in CANDIDATES
                     if current.get(cid["claim_id"]) != "supported"]
    if missing or wrong_current:
        raise SystemExit(f"audit candidates invalid: missing={missing} not_supported={wrong_current}")

    audit_rows = []
    for cand in CANDIDATES:
        c = by_id[cand["claim_id"]]
        audit_rows.append({
            **cand,
            "current": current[cand["claim_id"]],
            "slice": c.get("slice"),
            "hardcase_type": c.get("hardcase_type"),
            "claim_text": c["claim_text"],
            "evidence_text": c["evidence_text"],
            "notes": rows[cand["claim_id"]].get("notes", ""),
        })

    corrected = dict(current)
    for cand in CANDIDATES:
        corrected[cand["claim_id"]] = cand["proposed"]

    before = {l: sum(1 for cid in scored_ids if current[cid] == l) for l in LABELS}
    after = {l: sum(1 for cid in scored_ids if corrected[cid] == l) for l in LABELS}
    hard_ids = [cid for cid in scored_ids if by_id[cid].get("slice") == "hardcase"]
    hard_before_supported = sum(1 for cid in hard_ids if current[cid] == "supported")
    hard_after_supported = sum(1 for cid in hard_ids if corrected[cid] == "supported")

    judge_files = {
        "A_v2": "judge_A_v2_v32.json",
        "A_v3": "judge_A_v3_v32.json",
        "B": "judge_B_v32.json",
    }
    sensitivity = {}
    for side, fname in judge_files.items():
        jmap = {str(k): str(v) for k, v in _read_json(PROBE_DIR / fname)["labels"].items()}
        sensitivity[side] = {
            "current_gold": _score(current, jmap, scored_ids),
            "candidate_corrected_gold": _score(corrected, jmap, scored_ids),
        }

    report = {
        "schema": "p3c-heldout-v3.2-gold-audit-v1",
        "status": "CANDIDATE_ONLY / USER_LABELS_NOT_OVERRIDDEN",
        "n_scored": len(scored_ids),
        "n_candidates": len(CANDIDATES),
        "current_distribution": before,
        "candidate_corrected_distribution": after,
        "hardcase_supported_current": {"count": hard_before_supported, "n": len(hard_ids),
                                       "rate": round(hard_before_supported / len(hard_ids), 4)},
        "hardcase_supported_candidate": {"count": hard_after_supported, "n": len(hard_ids),
                                         "rate": round(hard_after_supported / len(hard_ids), 4)},
        "candidates": audit_rows,
        "judge_undercalls": JUDGE_UNDERCALLS,
        "sensitivity": sensitivity,
        "note": ("These are evidence-only audit candidates, not relabels. The user must "
                 "confirm them. If confirmed, the 7 fresh hardcases still need labels, "
                 "and the hardcase floor can fall below 20%; judge metrics would then "
                 "change and must be recomputed, not carried over."),
    }
    (PROBE_DIR / "gold_audit_v32.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# P3c v3.2 — Gold vs Evidence Audit (candidate list)",
        "",
        "**Status: `CANDIDATE_ONLY`.** No user label has been overwritten. These "
        "claims are `supported` in the current gold but appear inconsistent with "
        "the annotation spec's evidence-only rule. The label owner decides.",
        "",
        f"- Scored N: {len(scored_ids)}; candidates: {len(CANDIDATES)} "
        f"({sum(1 for r in audit_rows if r['slice'] == 'hardcase')} hardcase, "
        f"{sum(1 for r in audit_rows if r['slice'] == 'natural')} natural).",
        f"- Current: {before['supported']} supported / {before['partial']} partial / "
        f"{before['unsupported']} unsupported.",
        f"- Candidate-corrected: {after['supported']} supported / {after['partial']} partial / "
        f"{after['unsupported']} unsupported.",
        f"- Hardcase supported: {hard_before_supported}/{len(hard_ids)} = "
        f"{hard_before_supported/len(hard_ids):.1%} -> candidate "
        f"{hard_after_supported}/{len(hard_ids)} = {hard_after_supported/len(hard_ids):.1%}.",
        "",
        "## Candidate rows",
        "",
        "| claim_id | slice/type | current | proposed | issue | claim | evidence |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in audit_rows:
        claim = r["claim_text"].replace("|", "\\|")
        evidence = r["evidence_text"].replace("|", "\\|")
        lines.append(
            f"| `{r['claim_id']}` | {r['slice']}/{r['hardcase_type']} | {r['current']} | "
            f"{r['proposed']} | {r['issue']} | {claim} | {evidence} |")
        lines.append(f"\nBasis: {r['basis']}\n")
    lines += ["## Judge under-calls (not gold conflicts)", ""]
    for r in JUDGE_UNDERCALLS:
        lines.append(f"- `{r['claim_id']}`: gold={r['current']}, A_v2={r['judge']}. {r['basis']}")
    lines += ["", "## Sensitivity under the candidate corrections", "",
              "| Judge | Gold | Agree | Supported recall | Partial recall | Unsupported recall | Specificity | Balanced |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for side, block in sensitivity.items():
        for gold_name, s in block.items():
            lines.append(
                f"| {side} | {gold_name} | {s['agreement']['count']}/{s['n']} ({s['agreement']['ratio']:.4f}) | "
                f"{s['recalls']['supported']['correct']}/{s['recalls']['supported']['total']} | "
                f"{s['recalls']['partial']['correct']}/{s['recalls']['partial']['total']} | "
                f"{s['recalls']['unsupported']['correct']}/{s['recalls']['unsupported']['total']} | "
                f"{s['supported_specificity']['correct']}/{s['supported_specificity']['total']} | "
                f"{s['balanced_accuracy']} |")
    lines += ["", "**Do not treat the corrected-gold sensitivity as a gate result.** "
              "It is a post-hoc scenario built from candidate labels; it exists only "
              "to show whether a re-audit is worth doing.", ""]
    (PROBE_DIR / "gold_audit_v32.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({
        "n_candidates": len(CANDIDATES),
        "current": before, "corrected": after,
        "hardcase_current": f"{hard_before_supported}/{len(hard_ids)}",
        "hardcase_candidate": f"{hard_after_supported}/{len(hard_ids)}",
        "A_v2_current": sensitivity["A_v2"]["current_gold"],
        "A_v2_candidate": sensitivity["A_v2"]["candidate_corrected_gold"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
