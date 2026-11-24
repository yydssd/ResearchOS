"""Render the 23 support disagreements into a human-readable Markdown review sheet.

CSV is deliberately not produced here: the user reviews in Markdown.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
DEFAULT_JSON = REPO / "reports" / "full-paper-test-llm" / "p1-support" / "support_disagreements.json"
DEFAULT_OUT = REPO / "reports" / "full-paper-test-llm" / "p1-support" / "support_disagreements_review.md"
DEFAULT_BLIND_OUT = REPO / "reports" / "full-paper-test-llm" / "p1-support" / "support_disagreements_blind.md"

LABEL_ZH = {
    "supported": "完整支持",
    "partial": "部分支持",
    "unsupported": "不支持",
}


def esc(text: object) -> str:
    value = str(text)
    return value.replace("|", "\\|").replace("\n", " ").strip()


def short(text: object, limit: int = 110) -> str:
    value = " ".join(str(text).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def short_context(item: dict[str, Any], limit: int = 220) -> str:
    """Keep only a genuinely short source excerpt.

    Packet excerpts are usually 650-780 character table/paragraph windows.  The
    reviewer asked for full claim + evidence, not a wall of paper text, so long
    excerpts are omitted; only excerpts already <=220 characters are shown.
    """
    excerpt = " ".join(str(item.get("source_excerpt") or "").split())
    if not excerpt:
        return ""
    if len(excerpt) <= limit:
        return excerpt
    return ""


def render(payload: dict[str, Any]) -> str:
    items = payload["items"]
    pairs = payload["pair_distribution"]
    total = len(items)
    n_sup_par = sum(1 for item in items if item["label_1"] == "supported" and item["label_2"] == "partial")
    n_par_sup = sum(1 for item in items if item["label_1"] == "partial" and item["label_2"] == "supported")
    n_uns_par = sum(1 for item in items if {item["label_1"], item["label_2"]} == {"unsupported", "partial"})

    lines = [
        "# 引用支持 · 23 条异议审验表",
        "",
        "> 用途：两路判官在 175 条报告 claim 中有 23 条不一致；本表把每条完整 claim、引文和两路理由放在一起，供历史对照。",
        ">",
        "> **2026-11-23 全文复核**：给足完整解析论文后，这 23 条 A_v6/A_v2 已 23/23 一致（22 条 supported、1 条 partial）。本表不再作为主审验材料。",
        ">",
        "> 本表不含系统名、模型名、原始 claim id；判官甲/乙的 profile 顺序已按固定种子随机化。",
        "",
        "## 先说怎么填",
        "",
        "- 每条先读 **Claim（全文）** → **Cited evidence**，自己判一次；再看两路理由，最后在 `裁决` 行勾选一个。",
        "- `supported`（完整支持）：实体、数值、范围、结论强度都被 evidence 完整支持，没有夸大、没有漏关键限定。",
        "- `partial`（部分支持）：主干对，但范围/条件/代价/结论强度有一处实质降级；数字只对一半也算这里。",
        "- `unsupported`（不支持）：核心断言不被 evidence 支持，实体/方法被换、关键数值不符、把机制说成结果。",
        "- 如果一条实在无法判断，写 `备注：cannot_determine`，不要硬选。",
        "",
        "### 理由缩写",
        "",
        "| 缩写 | 含义 |",
        "|---|---|",
        "| `entity=match` / `entity=partial` | 实体（方法、数据集、模块）一致 / 只有部分一致 |",
        "| `quantity=match` | 数字、单位、差值一致 |",
        "| `qualifier=match` / `missing(...)` / `narrowed(...)` | 限定条件一致 / 被省略 / 被缩窄 |",
        "| `comparison=match` | 对比对象一致 |",
        "| `-> supported` / `-> partial` | 判官给出的结论 |",
        "",
        "## 一览",
        "",
        f"共 **{total}** 条：`{n_sup_par}` 条 supported/partial、`{n_par_sup}` 条 partial/supported、`{n_uns_par}` 条 unsupported/partial。",
        "",
        "> 每条独立判断；不要跨条比较。原文只保留本身 ≤220 字的短段，650–780 字的长段不贴。",
        "",
        "---",
        "",
        "## 逐条审验",
        "",
    ]

    for index, item in enumerate(items, 1):
        reason1 = esc(item["reason_1"])
        reason2 = esc(item["reason_2"])
        section = f" · {esc(item['section'])}" if item.get("section") else ""
        context = short_context(item)
        lines += [
            f"### {index:02d}. `{item['blind_id']}` · {item['label_1']} vs {item['label_2']}",
            "",
            "**Claim（全文）**",
            "",
            f"> {esc(item['claim_text'])}",
            "",
            "**Cited evidence**",
            "",
            f"> {esc(item['evidence_text'])}",
            "",
            f"**Source** · {esc(item['source_title'])}{section}",
            "",
        ]
        if context:
            lines += [
                "**Source context（短）**",
                "",
                f"> {esc(context)}",
                "",
            ]
        lines += [
            f"- **判官甲（{item['label_1']} / {LABEL_ZH.get(item['label_1'], '')}）**：{reason1}",
            f"- **判官乙（{item['label_2']} / {LABEL_ZH.get(item['label_2'], '')}）**：{reason2}",
            "",
            "**裁决**：☐ supported　☐ partial　☐ unsupported",
            "",
            "**备注**：",
            "",
            "---",
            "",
        ]

    lines += [
        "## 回收",
        "",
        "1. 本表已由全文复核取代；23 条在完整论文下 A_v6/A_v2 已 23/23 一致，不再作为人工裁决主表。",
        "2. 若仍要人工校准，应给审阅者完整论文/全文 Markdown；不要沿用 900 字窗口。",
        "3. 这 23 条只保留为历史问题现场，不能直接升级 `report_citation_support`；它仍是 `SCREENING_ONLY`。",
        "",
        "## 边界",
        "",
        "- 23 条为分歧富集样本，不是 175 条的分层随机样本；任何比例都不能外推为总体支持率。",
        "- 判官甲/乙标签可见、系统不可见；这是第三裁决表，不是新的两人盲标。",
        "",
        f"> 生成源：`{payload.get('schema', 'p1-support-disagreement-v1')}` · seed `{payload.get('seed', '')}` · items `{total}`",
        "",
    ]
    return "\n".join(lines)


def render_blind(payload: dict[str, Any]) -> str:
    """Render a compact blank blind sheet without labels, reasons, or long excerpts."""
    items = payload["items"]
    lines = [
        f"# 引用支持 · {len(items)} 条异议盲判表（紧凑版）",
        "",
        "> 用途：只给**完整 claim + 原文引文 evidence**，供历史对照；两路标签和理由已全部移除。",
        ">",
        "> **2026-11-23 全文复核**：这 23 条在完整论文下 A_v6/A_v2 已 23/23 一致；本表不再要求真人逐条盲标，保留为历史材料。",
        ">",
        "> 默认只给**完整 claim + 原文引文 evidence**；只有本身 ≤220 字的短原文才附，长表格段不贴。",
        "> 本表不含系统名、模型名、原始 claim id，也不含判官标签、理由和分歧分布。",
        "> 状态：`SUPERSEDED_BY_FULLTEXT`；需要审阅某条时直接看完整论文，不要用 900 字窗口。",
        "",
        "## 怎么填",
        "",
        "- 每条只读 **Claim（全文）** → **Cited evidence**；需要看原文某条时，把 ID 发我单独展开。",
        "- `supported`（完整支持）：实体、数值、范围、结论强度都被 evidence 完整支持，没有夸大、没有漏关键限定。",
        "- `partial`（部分支持）：主干对，但范围/条件/代价/结论强度有一处实质降级；数字只对一半也算这里。",
        "- `unsupported`（不支持）：核心断言不被 evidence 支持，实体/方法被换、关键数值不符、把机制说成结果。",
        "- 无法判断时写 `备注：cannot_determine`，不要硬选。",
        "",
        f"共 **{len(items)}** 条，逐条独立判断；不要跨条比较。",
        "",
        "---",
        "",
        "## 逐条盲判",
        "",
    ]
    for index, item in enumerate(items, 1):
        section = f" · {esc(item['section'])}" if item.get("section") else ""
        context = short_context(item)
        lines += [
            f"### {index:02d}. `{item['blind_id']}`",
            "",
            "**Claim（全文）**",
            "",
            f"> {esc(item['claim_text'])}",
            "",
            "**Cited evidence**",
            "",
            f"> {esc(item['evidence_text'])}",
            "",
            f"**Source** · {esc(item['source_title'])}{section}",
            "",
        ]
        if context:
            lines += [
                "**Source context（短）**",
                "",
                f"> {esc(context)}",
                "",
            ]
        lines += [
            "**裁决**：☐ supported　☐ partial　☐ unsupported",
            "",
            "**备注**：",
            "",
            "---",
            "",
        ]
    lines += [
        "## 回收",
        "",
        "1. 本表已由全文复核取代，不再按 23 条逐条盲标。",
        "2. 若仍要做人工校准，应直接给审阅者完整论文或全文 Markdown，而不是 900 字窗口/本表。",
        "3. 23 条只保留为历史问题现场；不能直接升级 `report_citation_support`。",
        "",
        "## 边界",
        "",
        "- 23 条为分歧富集样本，不是 175 条的分层随机样本；任何比例都不能外推为总体支持率。",
        "- 本表不含判官标签、理由、系统或模型；这是纯盲判版。",
        "",
        f"> 生成源：`{payload.get('schema', 'p1-support-disagreement-v1')}` · seed `{payload.get('seed', '')}` · items `{len(items)}`",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--blind-out", type=Path, default=DEFAULT_BLIND_OUT)
    args = parser.parse_args(argv)
    payload = json.loads(args.json.read_text(encoding="utf-8"))
    text = render(payload)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    blind = render_blind(payload)
    args.blind_out.write_text(blind, encoding="utf-8")
    print(f"wrote {args.out} ({len(text):,} chars)")
    print(f"wrote {args.blind_out} ({len(blind):,} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
