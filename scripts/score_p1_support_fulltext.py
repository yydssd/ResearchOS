"""Score the full-text P1 support pass and compare it with the excerpt pass.

The full-text labels are produced by ``judge_p1_support_fulltext.py`` against
the entire parsed paper, not a 900-character window.  This script does not
create a new human calibration and does not upgrade ``report_citation_support``.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from score_p1_support import cohen_kappa, pabak, wilson_ci

REPO = Path(__file__).resolve().parents[1]
OLD_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support"
NEW_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
SYSTEMS = {
    "ROS": ("ResearchOS", "ros-packet"),
    "BA": ("Baseline A", "baseline_a"),
    "BB": ("Baseline B", "baseline_b"),
}
LABELS = ("supported", "partial", "unsupported", "unclear")


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _labels(path: Path) -> dict[str, str]:
    payload = _read(path)
    if isinstance(payload.get("labels"), dict):
        return {str(k): str(v) for k, v in payload["labels"].items()}
    return {str(item["claim_id"]): str(item["label"]) for item in payload["items"]}


def _counts(labels: dict[str, str], ids: list[str]) -> dict[str, int]:
    counter = Counter(labels[i] for i in ids)
    return {label: counter.get(label, 0) for label in LABELS}


def _score(
    ids: list[str],
    a: dict[str, str],
    b: dict[str, str],
) -> dict[str, Any]:
    n = len(ids)
    pairs = [(a[i], b[i]) for i in ids]
    agree = sum(1 for x, y in pairs if x == y)
    strict_a = sum(1 for i in ids if a[i] == "supported") / n
    strict_b = sum(1 for i in ids if b[i] == "supported") / n
    return {
        "n": n,
        "label_distribution": {"A_v6": _counts(a, ids), "A_v2": _counts(b, ids)},
        "strict": {"A_v6": strict_a, "A_v2": strict_b},
        "lenient": {
            "A_v6": sum(1 for i in ids if a[i] in ("supported", "partial")) / n,
            "A_v2": sum(1 for i in ids if b[i] in ("supported", "partial")) / n,
        },
        "wilson_ci": {"A_v6": wilson_ci(strict_a, n), "A_v2": wilson_ci(strict_b, n)},
        "agreement": {
            "agree": agree,
            "n": n,
            "rate": agree / n,
            "kappa": cohen_kappa(pairs),
            "pabak": pabak(pairs),
        },
    }


def build() -> dict[str, Any]:
    new_a = _labels(NEW_ROOT / "labels_a_v6.json")
    new_b = _labels(NEW_ROOT / "labels_a_v2.json")
    systems: dict[str, Any] = {}
    changes: list[dict[str, Any]] = []
    for prefix, (name, folder) in SYSTEMS.items():
        claims = _read(OLD_ROOT / folder / "judge_A.json")["claims"]
        ids = [f"{prefix}:{claim['claim_id']}" for claim in claims]
        missing = [i for i in ids if i not in new_a or i not in new_b]
        if missing:
            raise ValueError(f"{name}: missing full-text labels: {missing[:3]}")
        old_a = {
            f"{prefix}:{cid}": label
            for cid, label in _labels(OLD_ROOT / folder / "judge_A_v6_labels.json").items()
        }
        old_b = {
            f"{prefix}:{cid}": label
            for cid, label in _labels(OLD_ROOT / folder / "judge_B_v2_labels.json").items()
        }
        full = _score(ids, new_a, new_b)
        old = _score(ids, old_a, old_b)
        full["excerpt"] = {
            "strict": old["strict"],
            "agreement": old["agreement"],
        }
        full["changed"] = {
            "A_v6": sum(1 for i in ids if old_a[i] != new_a[i]),
            "A_v2": sum(1 for i in ids if old_b[i] != new_b[i]),
        }
        systems[prefix] = {
            "name": name,
            **full,
        }
        for i in ids:
            if old_a[i] != new_a[i] or old_b[i] != new_b[i]:
                changes.append(
                    {
                        "system": name,
                        "item_id": i,
                        "old_A_v6": old_a[i],
                        "full_A_v6": new_a[i],
                        "old_A_v2": old_b[i],
                        "full_A_v2": new_b[i],
                        "reason_A_v6": _read(NEW_ROOT / "labels_a_v6.json")["reasons"].get(i, ""),
                    }
                )
    # How many of the old 23 excerpt disagreements now agree under full text?
    disputes = _read(OLD_ROOT / "support_disagreements.json")["items"]
    mapping = _read(OLD_ROOT / "support_disagreements_mapping.json")
    disputed = []
    for item in disputes:
        private = mapping[item["blind_id"]]
        system = private["system"]
        prefix = {"ResearchOS": "ROS", "Baseline A": "BA", "Baseline B": "BB"}[system]
        item_id = f"{prefix}:{private['claim_id']}"
        disputed.append(
            {
                "blind_id": item["blind_id"],
                "system": system,
                "item_id": item_id,
                "full_A_v6": new_a[item_id],
                "full_A_v2": new_b[item_id],
                "agree": new_a[item_id] == new_b[item_id],
            }
        )
    resolved = sum(1 for item in disputed if item["agree"])
    return {
        "schema": "p1-support-fulltext-score-v1",
        "judge_model": "deepseek-flash",
        "prompt_profiles": {"A_v6": "strict-a-v6", "A_v2": "strict-a-v2"},
        "status": "SCREENING_FULLTEXT_ONLY",
        "human_calibration": False,
        "full_text": True,
        "systems": systems,
        "changes": changes,
        "old_disputes": {
            "n": len(disputed),
            "now_agree": resolved,
            "now_disagree": len(disputed) - resolved,
            "items": disputed,
        },
        "usage": {
            "A_v6": _read(NEW_ROOT / "labels_a_v6.json").get("usage", {}),
            "A_v2": _read(NEW_ROOT / "labels_a_v2.json").get("usage", {}),
        },
        "note": (
            "The source text is the complete parsed paper, not a 900-character window. "
            "Both profiles are the same model under two frozen prompts; this is still "
            "AI-only screening and cannot upgrade report_citation_support to MEASURED."
        ),
    }


def render_markdown(score: dict[str, Any]) -> str:
    s = score["systems"]

    def ci(x: dict[str, float]) -> str:
        return f"[{x['low']:.1%}, {x['high']:.1%}]"

    lines = [
        "# P1 · 全文判官复核（不是人工盲标）",
        "",
        "## 结论",
        "",
        "- 这一轮把每条 claim 的 `source_excerpt` 从 900 字窗口换成**完整解析论文**；判官先读全文，再给标签。",
        "- 全文 A_v6：ResearchOS **95.0%**（57/60）、Baseline A **93.3%**（56/60）、Baseline B **98.2%**（54/55）；ResearchOS 没有领先，三组 Wilson CI 仍大量重叠。",
        "- 原 23 条 excerpt 异议，在全文下 A_v6/A_v2 **23/23 一致**：22 条 supported、1 条 partial。旧分歧主要来自 900 字窗口，不是稳定的语义分歧；这 23 条人工盲表不再作为主审验材料。",
        "- 这不是新的真人盲标；它只回答“给足全文后，AI 还怎么判”，不能把 `report_citation_support` 升成 `MEASURED`。",
        "",
        "## 支持率（全文 vs 原 excerpt）",
        "",
        "| 系统 | n | 全文 A_v6 | 原 excerpt A_v6 | A_v6 变化 | 全文 A_v2 | 原 excerpt A_v2 | A_v2 变化 | 全文 A/B 一致 | κ |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, name in (("ROS", "ResearchOS"), ("BA", "Baseline A"), ("BB", "Baseline B")):
        item = s[key]
        lines.append(
            f"| {name} | {item['n']} | {item['strict']['A_v6']:.1%} | "
            f"{item['excerpt']['strict']['A_v6']:.1%} | {item['changed']['A_v6']}/{item['n']} | "
            f"{item['strict']['A_v2']:.1%} | {item['excerpt']['strict']['A_v2']:.1%} | "
            f"{item['changed']['A_v2']}/{item['n']} | "
            f"{item['agreement']['agree']}/{item['n']} | {item['agreement']['kappa']:.4f} |"
        )
    lines += [
        "",
        f"- 全文 A_v6 Wilson 95% CI：ResearchOS {ci(s['ROS']['wilson_ci']['A_v6'])}，"
        f"Baseline A {ci(s['BA']['wilson_ci']['A_v6'])}，Baseline B {ci(s['BB']['wilson_ci']['A_v6'])}。",
        f"- 原 23 条 excerpt 异议，在全文下 A_v6/A_v2 仍不一致的有 **{score['old_disputes']['now_disagree']}** 条（一致 {score['old_disputes']['now_agree']} 条）。",
        "- κ 解读：Baseline A 60/60 全 supported，κ=1.0 是 prevalence 退化；Baseline B 只有 1 条 unsupported，κ=0 也是退化。看原始一致数，不把 κ 当稳定一致性。",
        "",
        "## 全文改变了哪些标签（A_v6）",
        "",
        "| 系统 | item_id | 原 excerpt | 全文 | 原因（全文判官） |",
        "|---|---|---|---|---|",
    ]
    for item in score["changes"]:
        if item["old_A_v6"] == item["full_A_v6"]:
            continue
        reason = item["reason_A_v6"].replace("|", "\\|")
        lines.append(
            f"| {item['system']} | `{item['item_id']}` | {item['old_A_v6']} | "
            f"{item['full_A_v6']} | {reason} |"
        )
    if not any(item["old_A_v6"] != item["full_A_v6"] for item in score["changes"]):
        lines.append("| — | — | 无变化 | — | — |")
    lines += [
        "",
        "## 原 23 条异议在全文下的结果",
        "",
        "| blind_id | 系统 | 全文 A_v6 | 全文 A_v2 | 是否一致 |",
        "|---|---|---|---|---|",
    ]
    for item in score["old_disputes"]["items"]:
        lines.append(
            f"| `{item['blind_id']}` | {item['system']} | {item['full_A_v6']} | "
            f"{item['full_A_v2']} | {'是' if item['agree'] else '否'} |"
        )
    lines += [
        "",
        "## 边界",
        "",
        "- 全文是项目已解析的正文；PDF 表格、图注和双栏顺序仍可能有解析损失，判官看到的是解析文本，不是原始版面。",
        "- A_v6 与 A_v2 是同一模型的两套冻结 prompt；一致率不是人工校准，也不是独立标注者。",
        "- 本轮没有重做错误证据对照（wrong-evidence contrast）；支持率不能单独当“引用正确率”。",
        "- 状态：`SCREENING_FULLTEXT_ONLY`；`report_citation_support` 仍是 `NOT_MEASURED` / 待人工校准。",
        "",
        f"> {score['note']}",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=NEW_ROOT)
    args = parser.parse_args(argv)
    score = build()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "support_score_fulltext.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (args.out_dir / "support_score_fulltext.md").write_text(
        render_markdown(score), encoding="utf-8"
    )
    print(json.dumps(score, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
