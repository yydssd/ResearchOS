"""Build a corrected P1 full-text packet (v2) for C02 and C08.

This re-reads the 15 source papers through ``build_groups`` (no API) and writes
a NEW packet under ``p1-support-fulltext-v2``.  It does not overwrite the
official 175-claim v1 packet.

Corrections:
* C02: replace the ``11, which ...`` fragment with the full source sentence.
* C08: split the compound Baseline A claim into C08A (MIRNet 23.73 dB) and
  C08B (improves over DeepUPE 23.04 dB).

All other claims are copied verbatim.  The v2 denominator is expected to be
176 (175 - one C08 + two C08 splits), but this builder only reports it; it does
not score or call a model.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from judge_p1_support_fulltext import build_groups  # noqa: E402

OUT_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2"
GROUPS_OUT = OUT_ROOT / "groups_v2.json"
DIFF_OUT = OUT_ROOT / "v2_diff.md"
FIX_ITEMS = (
    REPO
    / "reports"
    / "full-paper-test-llm"
    / "p1-support-fulltext"
    / "spotcheck-changes"
    / "fix"
    / "fix_items.json"
)

C02 = "ROS:report:aioir_004:11"
C08 = "BA:baseline:aioir_004:r2:06"


def _fix_items() -> dict[str, dict]:
    payload = json.loads(FIX_ITEMS.read_text(encoding="utf-8"))
    return {item["fix_id"]: item for item in payload["items"]}


def _clone_claim(claim: dict, *, item_id: str, claim_text: str, evidence_text: str) -> dict:
    out = dict(claim)
    out["item_id"] = item_id
    out["claim_id"] = item_id.split(":", 1)[1]
    out["claim_text"] = claim_text
    out["evidence_text"] = evidence_text
    return out


def build() -> dict:
    fixes = _fix_items()
    groups = build_groups()
    changes = []
    total_before = 0
    total_after = 0
    for group in groups:
        claims = list(group["claims"])
        total_before += len(claims)
        c02 = next((c for c in claims if c["item_id"] == C02), None)
        c08 = next((c for c in claims if c["item_id"] == C08), None)
        if c02:
            idx = claims.index(c02)
            new = _clone_claim(
                c02,
                item_id=C02,
                claim_text=fixes["C02-FIX"]["claim_text"],
                evidence_text=fixes["C02-FIX"]["evidence_text"],
            )
            changes.append(
                {
                    "kind": "C02_replaced",
                    "group_id": group["group_id"],
                    "item_id": C02,
                    "old_claim_text": c02["claim_text"],
                    "new_claim_text": new["claim_text"],
                    "old_evidence_text": c02["evidence_text"],
                    "new_evidence_text": new["evidence_text"],
                }
            )
            claims[idx] = new
        if c08:
            idx = claims.index(c08)
            new_a = _clone_claim(
                c08,
                item_id=C08 + "A",
                claim_text=fixes["C08A"]["claim_text"],
                evidence_text=fixes["C08A"]["evidence_text"],
            )
            new_b = _clone_claim(
                c08,
                item_id=C08 + "B",
                claim_text=fixes["C08B"]["claim_text"],
                evidence_text=fixes["C08B"]["evidence_text"],
            )
            changes.append(
                {
                    "kind": "C08_split",
                    "group_id": group["group_id"],
                    "item_id": C08,
                    "old_claim_text": c08["claim_text"],
                    "new_claim_text": [new_a["claim_text"], new_b["claim_text"]],
                    "new_item_ids": [new_a["item_id"], new_b["item_id"]],
                }
            )
            claims[idx : idx + 1] = [new_a, new_b]
        group["claims"] = claims
        total_after += len(claims)
    assert total_before == 175, total_before
    assert total_after == 176, total_after

    systems = Counter(c["item_id"].split(":", 1)[0] for g in groups for c in g["claims"])
    payload = {
        "schema": "p1-support-fulltext-groups-v2",
        "scope": "C02 full sentence + C08 split; all other claims copied from v1",
        "n_groups": len(groups),
        "n_claims": total_after,
        "claim_delta": total_after - total_before,
        "system_claim_counts": dict(sorted(systems.items())),
        "changes": changes,
        "groups": groups,
    }
    GROUPS_OUT.parent.mkdir(parents=True, exist_ok=True)
    GROUPS_OUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# P1 full-text packet v2 diff",
        "",
        "本文件只声明 packet 改动；未调用模型、未替换 v1 官方分数。",
        "",
        f"- 组：**{len(groups)}**；claim：**{total_before} → {total_after}**"
        f"（{total_after - total_before:+d}）。",
        f"- 分系统 claim 数：`{dict(sorted(systems.items()))}`。",
        "",
        "## 改动",
        "",
    ]
    for change in changes:
        lines += [
            f"### {change['kind']} · `{change['item_id']}`",
            "",
            f"- group：`{change['group_id']}`",
            f"- old claim：{change['old_claim_text']}",
        ]
        if change["kind"] == "C02_replaced":
            lines += [
                f"- new claim：{change['new_claim_text']}",
                f"- old evidence：{change['old_evidence_text']}",
                f"- new evidence：{change['new_evidence_text']}",
            ]
        else:
            lines += [
                f"- new claim A：{change['new_claim_text'][0]}",
                f"- new claim B：{change['new_claim_text'][1]}",
                f"- new ids：{change['new_item_ids']}",
            ]
        lines.append("")
    lines += [
        "## 边界",
        "",
        "- 其余 173 条 claim 文本/evidence 原样复制。",
        "- v2 是单独 packet；不覆盖 `p1-support` 或 `p1-support-fulltext` 的 v1 产物。",
        "- 分母从 175 变为 176，因为 C08 一拆二；若要重跑，必须按 176 条解释。",
        "",
    ]
    DIFF_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {GROUPS_OUT}")
    print(f"wrote {DIFF_OUT}")
    print(json.dumps({"n_groups": len(groups), "n_claims": total_after, "systems": dict(sorted(systems.items()))}, ensure_ascii=False, indent=2))
    return payload


if __name__ == "__main__":
    build()
