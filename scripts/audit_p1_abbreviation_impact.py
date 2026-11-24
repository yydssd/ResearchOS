"""Offline impact audit for the scholarly-abbreviation sentence splitter fix.

This does not call any API and does not modify packets.  It walks the 15 P1
source groups used by the full-text support run, compares the old
``(?<=[.!?])\\s+`` sentence split with the current ``sentence_spans``, and
records where a numeric-comma fragment such as ``11, which ...`` was merged
back into its full sentence.

Usage::

    python scripts/audit_p1_abbreviation_impact.py
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from judge_p1_support_fulltext import build_groups  # noqa: E402
from research_os.research.evidence_extractor import (  # noqa: E402
    _BOUNDARY,
    _is_abbreviation_boundary,
    sentence_spans,
)

OUT_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
JSON_OUT = OUT_ROOT / "fix_abbreviation_impact.json"
MD_OUT = OUT_ROOT / "fix_abbreviation_impact.md"

NUMERIC_COMMA = re.compile(r"^\d+\s*,")
MAX_EXAMPLES = 12


def _old_spans(text: str) -> list[tuple[int, int, str]]:
    spans: list[tuple[int, int, str]] = []
    start = 0
    for match in _BOUNDARY.finditer(text):
        raw = text[start : match.start()]
        stripped = raw.strip()
        if stripped:
            lead = len(raw) - len(raw.lstrip())
            spans.append((start + lead, start + lead + len(stripped), stripped))
        start = match.end()
    raw = text[start:]
    stripped = raw.strip()
    if stripped:
        lead = len(raw) - len(raw.lstrip())
        spans.append((start + lead, start + lead + len(stripped), stripped))
    return spans


def _token_at(text: str, whitespace_start: int) -> str:
    dot = whitespace_start - 1
    word_start = dot
    while (
        word_start > 0
        and not text[word_start - 1].isspace()
        and text[word_start - 1] not in "([{"
    ):
        word_start -= 1
    return text[word_start : dot + 1]


def _preview(value: str, limit: int = 110) -> str:
    clean = " ".join(value.split())
    return clean if len(clean) <= limit else clean[: limit - 1] + "…"


def audit_group(group: dict) -> dict:
    text = group["source_text"]
    old = _old_spans(text)
    new = sentence_spans(text)

    boundaries = []
    abbrev_ends: set[int] = set()
    for match in _BOUNDARY.finditer(text):
        if not _is_abbreviation_boundary(text, match.start()):
            continue
        abbrev_ends.add(match.end())
        boundaries.append(
            {
                "char": match.start(),
                "token": _token_at(text, match.start()),
                "left": _preview(text[max(0, match.start() - 70) : match.start()], 70),
                "right": _preview(text[match.start() : match.start() + 100], 100),
            }
        )

    repaired = []
    for start, _end, old_text in old:
        if not NUMERIC_COMMA.match(old_text):
            continue
        if start not in abbrev_ends:
            continue
        covering = next((span for span in new if span[0] <= start < span[1]), None)
        if covering is None or covering[0] >= start:
            continue
        repaired.append(
            {
                "old_char_start": start,
                "old_text": _preview(old_text, 150),
                "new_char_start": covering[0],
                "new_text": _preview(covering[2], 220),
            }
        )

    claim_fragments = []
    for claim in group["claims"]:
        evidence = str(claim.get("evidence_text") or "")
        if not NUMERIC_COMMA.match(evidence.strip()):
            continue
        pos = text.find(evidence)
        covering = next((span for span in new if span[0] <= pos < span[1]), None) if pos >= 0 else None
        claim_fragments.append(
            {
                "item_id": claim["item_id"],
                "evidence_text": _preview(evidence, 150),
                "source_pos": pos,
                "merged_char_start": covering[0] if covering else None,
                "merged_text": _preview(covering[2], 220) if covering else None,
                "repaired": bool(covering and covering[0] < pos),
            }
        )

    return {
        "group_id": group["group_id"],
        "task_id": group["task_id"],
        "source_title": group["source_title"],
        "source_chars": len(text),
        "claim_count": len(group["claims"]),
        "old_sentence_count": len(old),
        "new_sentence_count": len(new),
        "abbreviation_boundaries": len(boundaries),
        "abbreviation_examples": boundaries[:MAX_EXAMPLES],
        "numeric_comma_old_fragments": len(
            [s for s in old if NUMERIC_COMMA.match(s[2])]
        ),
        "abbreviation_numeric_fragments": len(
            [s for s in old if s[0] in abbrev_ends and NUMERIC_COMMA.match(s[2])]
        ),
        "repaired_fragments": repaired,
        "claim_fragments": claim_fragments,
    }


def main() -> None:
    groups = build_groups()
    rows = [audit_group(group) for group in groups]
    totals = {
        "groups": len(rows),
        "claims": sum(row["claim_count"] for row in rows),
        "abbreviation_boundaries": sum(row["abbreviation_boundaries"] for row in rows),
        "numeric_comma_old_fragments": sum(
            row["numeric_comma_old_fragments"] for row in rows
        ),
        "abbreviation_numeric_fragments": sum(
            row["abbreviation_numeric_fragments"] for row in rows
        ),
        "repaired_fragments": sum(len(row["repaired_fragments"]) for row in rows),
        "claim_fragments": sum(len(row["claim_fragments"]) for row in rows),
        "repaired_claim_fragments": sum(
            1 for row in rows for item in row["claim_fragments"] if item["repaired"]
        ),
    }
    payload = {
        "schema": "p1-abbreviation-impact-v1",
        "generated_at": date.today().isoformat(),
        "scope": "15 full-text source groups; offline; no API; no packet rewrite",
        "totals": totals,
        "groups": rows,
    }
    JSON_OUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# P1 缩写断句修复影响面（离线）",
        "",
        "不调用 API，不改 packet；只比较旧 `(?<=[.!?])\\s+` 与新 `sentence_spans`。",
        "",
        f"- 分组：**{totals['groups']}**；claim：**{totals['claims']}**。",
        f"- 被保护、旧版会误断的缩写边界：**{totals['abbreviation_boundaries']}** 处。",
        f"- 旧版所有数字逗号开头的句子：**{totals['numeric_comma_old_fragments']}** 条；"
        f"其中紧跟缩写边界（本修复的目标）：**{totals['abbreviation_numeric_fragments']}** 条；"
        f"被新切句合并修复：**{totals['repaired_fragments']}** 条。",
        f"- 175 条 claim 的 evidence 以数字逗号开头的：**{totals['claim_fragments']}** 条；"
        f"已被修复：**{totals['repaired_claim_fragments']}** 条。",
        "",
        "## 分组明细",
        "",
        "| 分组 | claims | 缩写边界 | 缩写数字残句 | 修复残句 | claim 残句 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['group_id']}` | {row['claim_count']} | "
            f"{row['abbreviation_boundaries']} | {row['abbreviation_numeric_fragments']} | "
            f"{len(row['repaired_fragments'])} | {len(row['claim_fragments'])} |"
        )

    lines += ["", "## 修复样例", ""]
    example_count = 0
    for row in rows:
        for item in row["repaired_fragments"]:
            if example_count >= MAX_EXAMPLES:
                break
            lines += [
                f"- `{row['group_id']}` @ {item['old_char_start']}",
                f"  - 旧：{item['old_text']}",
                f"  - 新：{item['new_text']}",
            ]
            example_count += 1
        if example_count >= MAX_EXAMPLES:
            break
    if example_count == 0:
        lines.append("- 没有发现数字逗号残句。")

    lines += ["", "## 边界", "", "- 这是离线影响面审计，不是重跑 175 条，也不改历史 packet/分母。", ""]
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {JSON_OUT}")
    print(f"wrote {MD_OUT}")
    print(json.dumps(totals, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
