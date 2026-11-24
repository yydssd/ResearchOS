"""C02-only corrected-claim sensitivity score for the P1 full-text pass.

This does NOT re-run the 175 claims and does NOT replace the official score.
It only asks: if C02's broken fragment were replaced by the full sentence and
the C02-FIX label were used, what would the 175-denominator strict rate look
like?

Input: the existing full-text labels.
Override: C02 A_v6 -> supported (A_v2 was already supported; C02-FIX both
profiles are supported).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from score_p1_support import wilson_ci  # noqa: E402
from score_p1_support_fulltext import (  # noqa: E402
    LABELS,
    NEW_ROOT,
    OLD_ROOT,
    SYSTEMS,
    _labels,
    _read,
    _score,
)

C02 = "ROS:report:aioir_004:11"
FIX_LABELS = NEW_ROOT / "spotcheck-changes" / "fix" / "labels_a_v6.json"
OUT_ROOT = NEW_ROOT / "sensitivity"


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _ci_text(value: dict) -> str:
    return f"{value['low'] * 100:.1f}–{value['high'] * 100:.1f}%"


def build() -> dict:
    full_a = _labels(NEW_ROOT / "labels_a_v6.json")
    full_b = _labels(NEW_ROOT / "labels_a_v2.json")
    fix_a = json.loads(FIX_LABELS.read_text(encoding="utf-8"))["labels"]

    if fix_a.get("C02-FIX") != "supported":
        raise ValueError("C02-FIX is not supported in labels_a_v6.json")

    corrected_a = dict(full_a)
    corrected_b = dict(full_b)
    corrected_a[C02] = "supported"
    # A_v2 already supported C02; keep it explicit for auditability.
    if corrected_b[C02] != "supported":
        corrected_b[C02] = "supported"

    systems = {}
    all_ids: list[str] = []
    for prefix, (name, folder) in SYSTEMS.items():
        claims = _read(OLD_ROOT / folder / "judge_A.json")["claims"]
        ids = [f"{prefix}:{claim['claim_id']}" for claim in claims]
        all_ids.extend(ids)
        original = _score(ids, full_a, full_b)
        corrected = _score(ids, corrected_a, corrected_b)
        systems[prefix] = {
            "name": name,
            "n": original["n"],
            "original": {
                "strict": original["strict"],
                "wilson_ci": original["wilson_ci"],
                "label_distribution": original["label_distribution"],
            },
            "corrected": {
                "strict": corrected["strict"],
                "wilson_ci": corrected["wilson_ci"],
                "label_distribution": corrected["label_distribution"],
            },
            "delta": {
                "A_v6_supported": round(
                    (corrected["strict"]["A_v6"] - original["strict"]["A_v6"]) * original["n"]
                ),
                "A_v6_pp": round(
                    (corrected["strict"]["A_v6"] - original["strict"]["A_v6"]) * 100, 2
                ),
                "A_v2_supported": round(
                    (corrected["strict"]["A_v2"] - original["strict"]["A_v2"]) * original["n"]
                ),
            },
        }

    original_all = _score(all_ids, full_a, full_b)
    corrected_all = _score(all_ids, corrected_a, corrected_b)
    return {
        "schema": "p1-support-fulltext-c02-sensitivity-v1",
        "scope": "C02-only corrected-claim sensitivity; 175-claim denominator kept",
        "official": False,
        "reason": (
            "C02 is a sentence-split artifact. Replacing it with the full sentence and "
            "using C02-FIX would change A_v6 from unclear to supported; this table is a "
            "sensitivity preview, not a new official score."
        ),
        "c02": {
            "item_id": C02,
            "original_A_v6": full_a[C02],
            "original_A_v2": full_b[C02],
            "corrected_A_v6": corrected_a[C02],
            "corrected_A_v2": corrected_b[C02],
            "source": "spotcheck-changes/fix/labels_a_v6.json C02-FIX",
        },
        "systems": systems,
        "overall": {
            "n": original_all["n"],
            "original": {
                "strict": original_all["strict"],
                "wilson_ci": original_all["wilson_ci"],
                "label_distribution": original_all["label_distribution"],
            },
            "corrected": {
                "strict": corrected_all["strict"],
                "wilson_ci": corrected_all["wilson_ci"],
                "label_distribution": corrected_all["label_distribution"],
            },
            "delta": {
                "A_v6_supported": round(
                    (corrected_all["strict"]["A_v6"] - original_all["strict"]["A_v6"])
                    * original_all["n"]
                ),
                "A_v6_pp": round(
                    (corrected_all["strict"]["A_v6"] - original_all["strict"]["A_v6"]) * 100,
                    2,
                ),
                "A_v2_supported": round(
                    (corrected_all["strict"]["A_v2"] - original_all["strict"]["A_v2"])
                    * original_all["n"]
                ),
            },
        },
    }


def render_markdown(score: dict) -> str:
    lines = [
        "# P1 全文支持 · C02 修正 claim 敏感性",
        "",
        "> 这不是重跑 175 条，也不替换官方分数。只回答：如果 C02 的残句换成完整句、"
        "采用 `C02-FIX` 的标签，175 分母下的 strict 会怎样。",
        "",
        "C02 原标签：A_v6 `unclear` / A_v2 `supported`；修正后：两边均 `supported`"
        "（`C02-FIX`，修复复核见 `spotcheck-changes/fix/fix_review.md`）。",
        "",
        "## 分系统",
        "",
        "| 系统 | n | A_v6 原 | A_v6 修正 | Δ | A_v2 原 | A_v2 修正 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for prefix, row in score["systems"].items():
        lines.append(
            f"| {row['name']} | {row['n']} | {_pct(row['original']['strict']['A_v6'])} | "
            f"{_pct(row['corrected']['strict']['A_v6'])} | "
            f"+{row['delta']['A_v6_supported']} 条 / {row['delta']['A_v6_pp']:+.2f} pp | "
            f"{_pct(row['original']['strict']['A_v2'])} | "
            f"{_pct(row['corrected']['strict']['A_v2'])} |"
        )
    overall = score["overall"]
    lines += [
        "",
        "## 总体（175 条）",
        "",
        f"- A_v6 strict：{_pct(overall['original']['strict']['A_v6'])} → "
        f"{_pct(overall['corrected']['strict']['A_v6'])}"
        f"（+{overall['delta']['A_v6_supported']} 条 / "
        f"{overall['delta']['A_v6_pp']:+.2f} pp）。",
        f"- A_v6 Wilson 95% CI：{_ci_text(overall['original']['wilson_ci']['A_v6'])} → "
        f"{_ci_text(overall['corrected']['wilson_ci']['A_v6'])}。",
        f"- A_v2 strict：{_pct(overall['original']['strict']['A_v2'])} → "
        f"{_pct(overall['corrected']['strict']['A_v2'])}（C02 原本已 supported）。",
        "",
        "## 边界",
        "",
        "- 只有 C02 一条被替换；C08 仍是 `partial`，没有拆成两条，也没有改分母。",
        "- 这是“修正 claim 后的敏感性预览”，不是新的官方 175 条分数；"
        "`report_citation_support` 仍是 `NOT_MEASURED`。",
        "- 若要让修正 claim 正式进入总体，必须重新 ingest 并重建 packet，再重跑 A_v6/A_v2。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    score = build()
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "support_score_c02_corrected.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT_ROOT / "support_score_c02_corrected.md").write_text(
        render_markdown(score), encoding="utf-8"
    )
    print(f"wrote {OUT_ROOT / 'support_score_c02_corrected.json'}")
    print(f"wrote {OUT_ROOT / 'support_score_c02_corrected.md'}")
    print(json.dumps(score["overall"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
