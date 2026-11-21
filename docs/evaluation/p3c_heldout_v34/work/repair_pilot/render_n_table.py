"""Render the 30-row N-layer pilot table as Markdown (no model call)."""
from __future__ import annotations

import json
import pathlib

PILOT_DIR = pathlib.Path(__file__).resolve().parent
pk = json.loads((PILOT_DIR / "pilot_packet.json").read_text(encoding="utf-8"))
s6 = json.loads((PILOT_DIR / "judge" / "judge_pilot_A_v6.json").read_text(encoding="utf-8"))
s2 = json.loads((PILOT_DIR / "judge" / "judge_pilot_A_v2.json").read_text(encoding="utf-8"))


def clean(text: str, limit: int = 90) -> str:
    text = (text or "").replace("|", "/").replace("\n", " ").strip()
    return text[:limit] + ("…" if len(text) > limit else "")


rows = [c for c in pk["claims"] if c["layer"] == "N"]
rows.sort(key=lambda c: (0 if c["pilot_kind"] == "rebuilt" else 1, c["claim_id"]))

lines = [
    "| claim_id | 类型 / 子型 | expected | A v6 | A v2 | 一致 | 判官理由摘要 (v6 / v2) |",
    "|---|---|---|---|---|---|---|",
]
for c in rows:
    cid = c["claim_id"]
    l6, l2 = s6["labels"][cid], s2["labels"][cid]
    r6 = clean(s6["reasons"].get(cid, ""))
    r2 = clean(s2["reasons"].get(cid, ""))
    kind = "rebuilt" if c["pilot_kind"] == "rebuilt" else f"B / {c.get('distortion_type', '')}"
    agree = "是" if l6 == l2 else "否"
    lines.append(
        f"| {cid} | {kind} | {c['expected_label']} | {l6} | {l2} | {agree} | v6: {r6}<br>v2: {r2} |"
    )

(PILOT_DIR / "pilot_n_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
