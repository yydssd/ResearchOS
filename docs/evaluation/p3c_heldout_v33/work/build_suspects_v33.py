"""Advisory list: rows the user labelled supported though the construction type implies a defect."""

import json
from pathlib import Path

V33 = Path(__file__).resolve().parents[1]
packet = json.loads((V33 / "packet.json").read_text(encoding="utf-8"))
parsed = json.loads((V33 / "work/user_labels_parsed_v33.json").read_text(encoding="utf-8"))["rows"]
seeds = {s["slug"]: s for s in json.loads((V33 / "seeds_v33.json").read_text(encoding="utf-8"))["seeds"]}
labels = {}
for r in parsed:
    labels[r["claim_id"]] = r["label"] or (
        "unsupported" if r["label_token"] in {"unsupport", "unsupported"} else None
    )

rows = []
for c in packet["claims"]:
    if c["layer"] != "N" or c.get("slice") != "hardcase":
        continue
    if c.get("hardcase_type") == "alias_control":
        continue  # controls are expected to be supported; not a suspect
    if labels.get(c["claim_id"]) != "supported":
        continue
    slug = c["task_id"]
    rows.append(
        {
            "claim_id": c["claim_id"],
            "hardcase_type": c["hardcase_type"],
            "user_label": "supported",
            "claim_text": c["claim_text"],
            "evidence_text": c["evidence_text"],
            "context_before": c.get("context_before"),
            "context_sentence": c.get("context_sentence"),
            "context_after": c.get("context_after"),
            "source_title": c["source_title"],
            "source_excerpt": c["source_excerpt"],
            "source_local_path": c["source_local_path"],
            "pdf_path": f"docs/evaluation/p3c_heldout_v33/pdfs/{slug}.pdf",
            "title_contains_abbrev": seeds[slug]["title_contains_abbrev"],
            "method_abbrev": seeds[slug]["method_abbrev"],
        }
    )

out = {
    "schema": "p3c-v33-supported-side-suspects",
    "note": "rows the user labelled supported although the construction type implies a defect; advisory only, not authorised for a gold change",
    "count": len(rows),
    "rows": rows,
}
(V33 / "work/supported_suspects_v33.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
)
print(len(rows), [r["hardcase_type"] for r in rows])
