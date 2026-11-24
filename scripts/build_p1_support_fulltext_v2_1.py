"""Build v2.1: enrich C08B's anchor evidence with LERF footnote 5.

The v2 packet and labels are left untouched.  Only C08B evidence_text changes;
claim texts, claim ids, group membership, and the 176-claim denominator stay
identical to v2.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
V2 = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2"
OUT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2-1"
C08B = "BA:baseline:aioir_004:r2:06B"
FOOTNOTE = (
    "5 Note that the quantitative results reported in [100] are incorrect. "
    "The correct scores are later released by the original authors [link]."
)


def main() -> int:
    source = json.loads((V2 / "groups_v2.json").read_text(encoding="utf-8"))
    payload = copy.deepcopy(source)
    changed = None
    for group in payload["groups"]:
        for claim in group["claims"]:
            if claim["item_id"] != C08B:
                continue
            old = claim["evidence_text"]
            normalized = " ".join(FOOTNOTE.split())
            if normalized not in " ".join(old.split()):
                claim["evidence_text"] = old.rstrip() + "\n" + FOOTNOTE
            changed = {
                "kind": "C08B_evidence_enriched",
                "group_id": group["group_id"],
                "item_id": C08B,
                "old_evidence_text": old,
                "new_evidence_text": claim["evidence_text"],
            }
    assert changed is not None, C08B
    payload["schema"] = "p1-support-fulltext-groups-v2-1"
    payload["scope"] = "v2 + C08B anchor evidence enriched with LERF footnote 5"
    payload["changes"] = [changed]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "groups_v2_1.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# P1 full-text packet v2.1 diff",
        "",
        "v2.1 只补 C08B 的锚点证据，不改 claim 文本、id、分组或 176 分母。",
        "",
        f"- group：`{changed['group_id']}`",
        f"- claim：`{C08B}`",
        f"- old evidence：{changed['old_evidence_text']}",
        f"- new evidence：{changed['new_evidence_text']}",
        "",
        "配套判官补丁：单一核心断言若依赖原文明示 incorrect/wrong 的数值，判 `unsupported`；复合句或多值表格中只有一部分被否定时仍判 `partial`，并区分有效与无效组件。",
        "",
        "v2 历史产物保持不变；v2.1 只重跑受影响的 LERF group。",
        "",
        "根目录的 labels/raw/prompt_patch 是初版过严规则的弃用 probe；最终只使用 `refined/` 下的标签与补丁，详见 `README.md`。",
        "",
    ]
    (OUT / "v2_1_diff.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT / 'groups_v2_1.json'}")
    print(f"wrote {OUT / 'v2_1_diff.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
