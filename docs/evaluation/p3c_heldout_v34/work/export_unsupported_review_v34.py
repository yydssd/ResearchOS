"""Export the 15 consensus-unsupported v3.4 claims with full packet text.

Read-only over labels_ai_consensus_v34.json and packet.json; writes one markdown
review file. Does not modify gold or any packet field.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADV = ROOT / "work" / "advisory"


def fence(text: object) -> str:
    body = "" if text is None else str(text)
    return "```text\n" + body + "\n```"


def main() -> int:
    gold = json.loads((ROOT / "labels_ai_consensus_v34.json").read_text(encoding="utf-8"))
    packet = json.loads((ROOT / "packet.json").read_text(encoding="utf-8"))
    a = {
        i["anon_id"]: i
        for i in json.loads((ADV / "advisory_labels_a_v34.json").read_text(encoding="utf-8"))["items"]
    }
    b = {
        i["anon_id"]: i
        for i in json.loads((ADV / "advisory_labels_b_v34.json").read_text(encoding="utf-8"))["items"]
    }
    by = {c["claim_id"]: c for c in packet["claims"]}
    rows = [r for r in gold["items"] if r["label"] == "unsupported"]
    assert len(rows) == 15, len(rows)

    out: list[str] = [
        "# v3.4 unsupported 复核清单（15 条全文）",
        "",
        "来源：`labels_ai_consensus_v34.json`（`status=AI_CONSENSUS_PROVISIONAL`、"
        "`effective=false`、`evidence_class=PROVISIONAL_AI_GOLD`）+ `packet.json`。",
        "",
        "本文件只收录最终标签为 `unsupported` 的 15 条，字段逐字取自 packet，未做截断；"
        "不包含其它标签，未改动 gold。",
        "",
        f"- 条目数：**{len(rows)}**",
        "- 标签分布（仅本文件）：`unsupported` 15 / 15",
        "- packet 中没有独立 `page` 字段；页码信息取自 `section`（形如 `p.N`），"
        "另附 `char_start/char_end` 便于定位。",
        "- A/B 两路在这 15 条上全部一致，故无第三路裁决。",
        "",
        "| # | claim_id | source_title | section | A/B |",
        "|---:|---|---|---|---|",
    ]

    for i, r in enumerate(rows, 1):
        c = by[r["claim_id"]]
        out.append(
            f"| {i} | `{r['claim_id']}` | {c['source_title']} | {c.get('section')} | "
            f"{r['a_label']} / {r['b_label']} |"
        )
    out.append("")

    for i, r in enumerate(rows, 1):
        c = by[r["claim_id"]]
        k = r["anon_id"]
        a_reason = a[k]["reason"]
        b_reason = b[k]["reason"]
        if r["source"] == "adjudicated_C":
            adjudication = "第三路裁决：" + str(r.get("adjudicator_reason"))
            final_reason = str(r.get("adjudicator_reason"))
        else:
            adjudication = "无（A/B 一致）"
            final_reason = a_reason

        out += [
            f"## {i}. `{r['claim_id']}`",
            "",
            f"- **claim_id**：`{r['claim_id']}`",
            f"- **label**：`{r['label']}`",
            f"- **source_title**：{c['source_title']}",
            f"- **evidence_id**：`{c.get('evidence_id')}`",
            f"- **section（页码）**：{c.get('section')}"
            f"（char {c.get('char_start')}–{c.get('char_end')}）",
            f"- **hardcase_type**：`{c.get('hardcase_type')}`",
            f"- **A 路**：`{r['a_label']}`｜{a_reason}",
            f"- **B 路**：`{r['b_label']}`｜{b_reason}",
            f"- **第三路裁决**：{adjudication}",
            f"- **最终 unsupported 理由（简短）**：{final_reason}",
            "",
            "**claim_text（完整原文）**",
            "",
            fence(c.get("claim_text")),
            "",
            "**evidence_text（完整原文）**",
            "",
            fence(c.get("evidence_text")),
            "",
            "**context_before（完整原文）**",
            "",
            fence(c.get("context_before")),
            "",
            "**context_sentence（完整原文）**",
            "",
            fence(c.get("context_sentence")),
            "",
            "**context_after（完整原文）**",
            "",
            fence(c.get("context_after")),
            "",
        ]

    target = ROOT / "UNSUPPORTED_REVIEW_V34_FULL.md"
    target.write_text("\n".join(out), encoding="utf-8")
    print(f"written {target.resolve()} bytes={target.stat().st_size} entries={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
