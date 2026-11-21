"""Independent recompute / self-consistency check for the frozen v3.3 effective gold.

Reads only the produced effective gold plus the read-only inputs (md sheet,
mention-fixed gold, proposed gold, packet). Recomputes counts, minority,
hardcase_supported and the 14-row delta from the md baseline, then writes
work/effective_gold_check_v33.json. Does not modify any input.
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
EFFECTIVE = V33 / "labels_effective_v33.json"
OUT = WORK / "effective_gold_check_v33.json"

VALID_LABELS = {"supported", "partial", "unsupported"}
EXPECTED_COUNTS = {"supported": 44, "partial": 18, "unsupported": 18}

SECTION = re.compile(r"^## (v33:[^\n]+)\n", re.M)
LABEL = re.compile(r"\*\*label\*\*:(.*)")
NOTES = re.compile(r"\*\*notes\*\*:(.*)")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_sheet() -> dict[str, str]:
    text = SHEET.read_text(encoding="utf-8")
    heads = list(SECTION.finditer(text))
    labels: dict[str, str] = {}
    for i, m in enumerate(heads):
        cid = m.group(1).strip()
        body = text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        raw = ""
        for line in body.splitlines():
            lm = LABEL.search(line)
            if lm:
                raw = lm.group(1).strip()
        token = re.sub(r"[^A-Za-z]", "", raw).lower()
        if token == "unsupport":
            token = "unsupported"
        if token not in VALID_LABELS:
            raise SystemExit(f"unresolved md label {cid}: {raw!r}")
        labels[cid] = token
    return labels


def main() -> None:
    eff = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    mention = json.loads(MENTION.read_text(encoding="utf-8"))
    proposed = json.loads(PROPOSED.read_text(encoding="utf-8"))

    packet_n = {c["claim_id"] for c in packet["claims"] if c["layer"] == "N"}
    packet_by_id = {c["claim_id"]: c for c in packet["claims"]}
    eff_labels = {r["claim_id"]: r["label"] for r in eff["rows"]}
    eff_rows = {r["claim_id"]: r for r in eff["rows"]}

    checks: list[dict] = []

    def check(name: str, ok: bool, detail: object) -> None:
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    # --- header invariants ---
    check("header_status_frozen", eff["status"] == "FROZEN", eff["status"])
    check("header_effective_true", eff["effective"] is True, eff["effective"])
    check("header_confirmed_by_user", eff["confirmed_by"] == "user", eff["confirmed_by"])
    check("header_confirmed_at", eff["confirmed_at"] == "2026-11-21", eff["confirmed_at"])

    # --- derived_from hashes match bytes on disk ---
    df = eff["derived_from"]
    check("sha_md", df["user_sheet_md_sha256"] == sha256(SHEET), df["user_sheet_md_sha256"])
    check("sha_mention_fixed", df["mention_fixed_sha256"] == sha256(MENTION), df["mention_fixed_sha256"])
    check("sha_proposed", df["proposed_sha256"] == sha256(PROPOSED), df["proposed_sha256"])
    check("sha_packet", df["packet_sha256"] == sha256(PACKET), df["packet_sha256"])

    # --- row completeness / uniqueness / unknown ids ---
    eff_ids = list(eff_labels)
    check("rows_80", len(eff_ids) == 80, len(eff_ids))
    check("rows_unique", len(set(eff_ids)) == 80, len(set(eff_ids)))
    check("rows_match_packet_n", set(eff_ids) == packet_n,
          {"missing": sorted(packet_n - set(eff_ids)), "unknown": sorted(set(eff_ids) - packet_n)})

    # --- md baseline: normalized md + five mention-rule flips ---
    md_labels = parse_sheet()
    baseline = dict(md_labels)
    for ch in mention["rule_changes"]:
        baseline[ch["claim_id"]] = ch["to"]
    check("md_basis_80", len(baseline) == 80, len(baseline))

    # --- recompute counts / minority / hardcase ---
    counts = Counter(eff_labels.values())
    counts = {k: counts.get(k, 0) for k in ("supported", "partial", "unsupported")}
    minority = counts["partial"] + counts["unsupported"]
    hardcase_ids = [c["claim_id"] for c in packet["claims"] if c.get("slice") == "hardcase"]
    hc_supported = sum(eff_labels[c] == "supported" for c in hardcase_ids)
    declared_counts = {k: eff["counts"][k] for k in ("supported", "partial", "unsupported")}
    check("counts_match_declared", counts == declared_counts, {"recomputed": counts, "declared": eff["counts"]})
    check("counts_expected", counts == EXPECTED_COUNTS, counts)
    check("minority_match", minority == eff["minority_count"] == 36,
          {"recomputed": minority, "declared": eff["minority_count"]})
    hc_decl = eff["hardcase_supported"]
    check("hardcase_supported_match",
          hc_supported == hc_decl["count"] == 4 and len(hardcase_ids) == hc_decl["total"] == 40,
          {"recomputed": hc_supported, "declared": hc_decl})

    # --- 14 provenance deltas: baseline==from, effective==to; rest equal baseline ---
    prov = eff["change_provenance"]
    check("provenance_14", len(prov) == 14, len(prov))
    prov_ids = [p["claim_id"] for p in prov]
    check("provenance_unique", len(set(prov_ids)) == 14, len(set(prov_ids)))
    src_counts = Counter(p["source"] for p in prov)
    check("provenance_sources", dict(src_counts) == {"proposed": 3, "advisory": 11}, dict(src_counts))

    delta_ok = True
    delta_detail = []
    for p in prov:
        cid = p["claim_id"]
        ok = baseline[cid] == p["from"] and eff_labels[cid] == p["to"]
        delta_ok &= ok
        delta_detail.append({"claim_id": cid, "from": p["from"], "to": p["to"],
                             "baseline": baseline[cid], "effective": eff_labels[cid], "ok": ok})
    check("delta_from_to_self_consistent", delta_ok, delta_detail)

    unchanged = {cid for cid in eff_labels if cid not in set(prov_ids)}
    mismatched = {cid: (baseline[cid], eff_labels[cid]) for cid in unchanged if baseline[cid] != eff_labels[cid]}
    check("non_delta_rows_equal_baseline", not mismatched, mismatched)

    # --- two user confirmations ---
    check("gaussian06_unsupported", eff_labels["v33:h:gaussian-splatting:06"] == "unsupported",
          eff_labels["v33:h:gaussian-splatting:06"])
    bit15 = eff_rows["v33:h:bit-change-detection:15"]
    check("bit15_partial_with_warning",
          bit15["label"] == "partial" and bool(bit15.get("review_warning")),
          {"label": bit15["label"], "has_warning": bool(bit15.get("review_warning"))})

    # --- alias controls stay supported ---
    controls = {c["claim_id"] for c in packet["claims"] if c.get("hardcase_type") == "alias_control"}
    check("alias_control_supported", all(eff_labels[c] == "supported" for c in controls),
          {c: eff_labels[c] for c in sorted(controls)})

    # --- protected inputs untouched vs proposed/mention declared hashes ---
    mf_labels = {r["claim_id"]: r["label"] for r in mention["rows"]}
    pro_labels = {r["claim_id"]: r["label"] for r in proposed["rows"]}
    mf_counts = {k: Counter(mf_labels.values()).get(k, 0) for k in EXPECTED_COUNTS}
    pro_counts = {k: Counter(pro_labels.values()).get(k, 0) for k in EXPECTED_COUNTS}
    check("mention_fixed_counts_intact", mf_counts == {"supported": 54, "partial": 10, "unsupported": 16}, mf_counts)
    check("proposed_counts_intact", pro_counts == {"supported": 55, "partial": 12, "unsupported": 13}, pro_counts)

    all_pass = all(c["pass"] for c in checks)
    report = {
        "schema": "p3c-v33-effective-gold-check",
        "effective_gold": "docs/evaluation/p3c_heldout_v33/labels_effective_v33.json",
        "all_pass": all_pass,
        "recomputed": {
            "counts": counts,
            "minority": minority,
            "hardcase_supported": {"count": hc_supported, "total": len(hardcase_ids),
                                   "proportion": round(hc_supported / len(hardcase_ids), 4)},
        },
        "checks": checks,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("all_pass:", all_pass)
    print("counts:", counts, "minority:", minority, "hardcase_supported:", hc_supported)
    for c in checks:
        if not c["pass"]:
            print("FAIL:", c["check"], c["detail"])
    print("written", OUT)
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
