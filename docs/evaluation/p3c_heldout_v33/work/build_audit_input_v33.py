"""Build the mention-fixed gold, distributions, and the blind audit package.

Reads only: user's md sheet (via user_labels_parsed_v33.json), packet.json,
seeds_v33.json. Writes: labels_gold_v33_mention_fixed.json,
work/unsupported_audit_input_v33.json, work/gold_distributions_v33.json.
Never touches the user's md/csv.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

V33 = Path(__file__).resolve().parents[1]
WORK = V33 / "work"

MENTION_RE = re.compile(r"mention", re.IGNORECASE)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


parsed = json.loads((WORK / "user_labels_parsed_v33.json").read_text(encoding="utf-8"))["rows"]
packet = json.loads((V33 / "packet.json").read_text(encoding="utf-8"))
seeds_doc = json.loads((V33 / "seeds_v33.json").read_text(encoding="utf-8"))
seeds = {s["slug"]: s for s in seeds_doc["seeds"]}
by_id = {c["claim_id"]: c for c in packet["claims"]}

rows = []
for r in parsed:
    label = r["label"]
    if label is None and r["label_token"] in {"unsupport", "unsupported"}:
        label = "unsupported"
    rows.append({**r, "label_user": label, "label": label})

unresolved = [r for r in rows if r["label"] is None]
assert not unresolved, unresolved

mention_rows = [r for r in rows if MENTION_RE.search(r["notes"] or "")]
mention_unsupported = [r for r in mention_rows if r["label_user"] == "unsupported"]

fixed = []
changes = []
for r in rows:
    label = r["label_user"]
    applied = ""
    if r in mention_unsupported:
        label = "partial"
        applied = "user_rule: mention/not-mention note + currently unsupported -> partial"
        changes.append(
            {
                "claim_id": r["claim_id"],
                "from": r["label_user"],
                "to": label,
                "note": r["notes"],
                "hardcase_type": by_id[r["claim_id"]].get("hardcase_type"),
            }
        )
    fixed.append({"claim_id": r["claim_id"], "label": label, "rule_applied": applied, "note": r["notes"]})


def distribution(labels: dict[str, str]) -> dict:
    dist = Counter(labels.values())
    n_supported = dist.get("supported", 0)
    hc = Counter()
    hc_by_label: dict[str, dict[str, int]] = {}
    for c in packet["claims"]:
        if c["layer"] != "N":
            continue
        lab = labels[c["claim_id"]]
        htype = c.get("hardcase_type") or "natural"
        hc_by_label.setdefault(htype, Counter())[lab] += 1
        hc[htype] += 1
    return {
        "counts": {k: dist.get(k, 0) for k in ("supported", "partial", "unsupported")},
        "total": sum(dist.values()),
        "minority": sum(dist.values()) - n_supported,
        "hardcase_by_label": {k: dict(v) for k, v in sorted(hc_by_label.items())},
    }


user_labels = {r["claim_id"]: r["label_user"] for r in rows}
fixed_labels = {r["claim_id"]: r["label"] for r in fixed}
dist_user = distribution(user_labels)
dist_fixed = distribution(fixed_labels)

gold = {
    "schema": "p3c-v33-gold-mention-fixed",
    "effective": True,
    "effective_scope": "mention_rule_only: only the user-authorized mention/not-mention rule is applied; every other label is verbatim the user's 80-row sheet",
    "confirmed_by": "user_rule",
    "confirmed_at": "2026-11-21",
    "derived_from": {
        "user_sheet_md": "docs/evaluation/p3c_heldout_v33/annotation_sheet_n_v33.md",
        "user_sheet_md_sha256": sha256(V33 / "annotation_sheet_n_v33.md"),
        "packet": "docs/evaluation/p3c_heldout_v33/packet.json",
        "packet_sha256": sha256(V33 / "packet.json"),
    },
    "user_label_normalization": {
        "raw_counts": {"supported": 54, "unsupported": 19, "partial": 5, "unsupport": 2, "blank": 0},
        "note": "the two literal 'unsupport' tokens are normalized to unsupported; no blank row exists in the sheet (v33:h:gaussian-splatting:06 is labelled unsupported)",
    },
    "rule_changes": changes,
    "distribution": dist_fixed,
    "distribution_before_rule": dist_user,
    "rows": fixed,
}
(V33 / "labels_gold_v33_mention_fixed.json").write_text(
    json.dumps(gold, ensure_ascii=False, indent=1), encoding="utf-8"
)

# ---- blind audit package (21 unsupported rows) -------------------------
audit_rows = []
for r in rows:
    if r["label_user"] != "unsupported":
        continue
    c = by_id[r["claim_id"]]
    slug = c["task_id"]
    seed = seeds.get(slug, {})
    audit_rows.append(
        {
            "claim_id": c["claim_id"],
            "hardcase_type": c.get("hardcase_type"),
            "user_note": r["notes"],
            "claim_text": c["claim_text"],
            "evidence_text": c["evidence_text"],
            "context_before": c.get("context_before"),
            "context_sentence": c.get("context_sentence"),
            "context_after": c.get("context_after"),
            "source_excerpt": c["source_excerpt"],
            "source_title": c["source_title"],
            "source_local_path": c["source_local_path"],
            "pdf_path": f"docs/evaluation/p3c_heldout_v33/pdfs/{slug}.pdf",
            "char_start": c["char_start"],
            "char_end": c["char_end"],
            "title_contains_abbrev": seed.get("title_contains_abbrev"),
            "method_abbrev": seed.get("method_abbrev"),
        }
    )

audit_input = {
    "schema": "p3c-v33-unsupported-audit-input",
    "rows": audit_rows,
    "digital_dispute_ids": [
        r["claim_id"]
        for r in audit_rows
        if re.search(r"\d", r["claim_text"]) and re.search(r"\d", r["evidence_text"])
        and r["claim_text"] != r["evidence_text"]
    ],
}
(WORK / "unsupported_audit_input_v33.json").write_text(
    json.dumps(audit_input, ensure_ascii=False, indent=1), encoding="utf-8"
)

dists = {"user": dist_user, "mention_fixed": dist_fixed}
(WORK / "gold_distributions_v33.json").write_text(
    json.dumps(dists, ensure_ascii=False, indent=1), encoding="utf-8"
)

print("user:", dist_user["counts"], "minority", dist_user["minority"])
print("mention_fixed:", dist_fixed["counts"], "minority", dist_fixed["minority"])
print("rule changes:", len(changes))
for ch in changes:
    print("  ", ch["claim_id"], ch["from"], "->", ch["to"], "|", ch["note"][:80])
print("audit rows:", len(audit_rows), "digit disputes:", len(audit_input["digital_dispute_ids"]))
print("digit ids:", audit_input["digital_dispute_ids"])
print("hardcase_by_label (fixed):", json.dumps(dist_fixed["hardcase_by_label"], ensure_ascii=False))
