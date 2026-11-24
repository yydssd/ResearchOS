"""Summarise the 16-item A_v6 full-text change audit.

Reads the filled ``change_audit_items.json`` and the raw
``change_audit_verdicts.json``, computes agreement statistics, and writes a
human-readable Markdown review plus a machine-readable JSON summary.

The 16 items are *all* A_v6 label changes, not a random sample.  The output
must not be used as a population estimate for the 175 claims.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FULLTEXT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
OUT = FULLTEXT / "spotcheck-changes"
SPOT5 = FULLTEXT / "spotcheck-5" / "user_adjudication.json"

ITEMS = OUT / "change_audit_items.json"
VERDICTS = OUT / "change_audit_verdicts.json"
REVIEW_JSON = OUT / "change_audit_review.json"
REVIEW_MD = OUT / "change_audit_review.md"

LABELS = ["supported", "partial", "unclear", "unsupported"]

SUMMARIES = {
    "C01": "SASFormer 编码器/解码器的阶段感知选择注意力（Fig.1 caption）",
    "C02": "Fig.11 残句：两个模块互补",
    "C03": "UniUIR 24.75 dB；扩散步数减少导致轻微下降",
    "C04": "TransWeather 31M vs All-in-One 44M",
    "C05": "TransWeather 27.96 dB / 0.9509，Test1 rain+fog；单一编解码器",
    "C06": "ADSM 三类 prompt 都进入 diffusion model",
    "C07": "ADSM Table III(i)：30.52 / 0.9282 / 0.0795 / 3.780，八数据集平均最优",
    "C08": "LERF Table 6：MIRNet 23.73 vs DeepUPE 23.04",
    "C09": "TransWeather 单一 encoder-decoder + weather type queries",
    "C10": "AnyIR 参数 -84% / FLOPs -80%",
    "C11": "AnyIR-T 32.80 dB / 5.74M / 26G；AnyIR-S 32.86 / 8.51M / 39G",
    "C12": "ADSM degradation-aware prompt 增强分类并描述特征",
    "C13": "Prompt learning 增强 all-in-one 模型适应性（负向句证据）",
    "C14": "LERF 多尺度聚合 / SKFF",
    "C15": "LERF 增加 streams 带来显著提升",
    "C16": "WeatherPrompt 的 latent caption prompt + cross-attention（来源实为 ADSM）",
}


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _pct(value: float) -> str:
    # Display half-up so 13/16 reads as 81.3%, not 81.2% from binary rounding.
    return f"{value * 100 + 1e-9:.1f}%"


def _kappa(ai: Counter, user: Counter, n: int, po: float) -> float:
    pe = sum(ai[label] * user[label] for label in LABELS) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 0.0


def main() -> int:
    payload = _read(ITEMS)
    items = payload["items"]
    verdicts = _read(VERDICTS)["items"]
    by_sid = {v["sid"]: v for v in verdicts}

    assert len(items) == 16, f"expected 16 items, got {len(items)}"
    assert all(v["user_label"] for v in by_sid.values()), "not all verdicts filled"

    # Keep the item file as the source of truth for claim/label metadata, but
    # overlay the captured verdicts so the summary is reproducible.
    for item in items:
        verdict = by_sid[item["sid"]]
        item["user_label"] = verdict["user_label"]
        # Prefer the enriched note already written into change_audit_items.json;
        # the raw browser export may only carry a generic placeholder.
        item["user_note"] = item.get("user_note") or verdict.get("note", "")

    n = len(items)
    ai = Counter(item["full_label"] for item in items)
    user = Counter(item["user_label"] for item in items)
    agree = sum(1 for item in items if item["full_label"] == item["user_label"])
    old_agree = sum(1 for item in items if item["old_label"] == item["user_label"])
    po = agree / n
    pabak = 2 * po - 1
    kappa = _kappa(ai, user, n, po)

    strict_ai = ai["supported"]
    strict_user = user["supported"]
    lenient_ai = ai["supported"] + ai["partial"]
    lenient_user = user["supported"] + user["partial"]

    upgrade_sids = {
        "C01", "C03", "C04", "C05", "C07", "C09", "C10",
        "C11", "C12", "C13", "C14", "C15",
    }
    downgrade_sids = {"C02", "C06", "C08", "C16"}
    assert upgrade_sids | downgrade_sids == {item["sid"] for item in items}
    up_agree = sum(
        1 for item in items
        if item["sid"] in upgrade_sids and item["full_label"] == item["user_label"]
    )
    down_agree = sum(
        1 for item in items
        if item["sid"] in downgrade_sids and item["full_label"] == item["user_label"]
    )

    confusion = {
        label: {user_label: 0 for user_label in LABELS}
        for label in LABELS
    }
    for item in items:
        confusion[item["full_label"]][item["user_label"]] += 1

    disagreements = [
        {
            "sid": item["sid"],
            "item_id": item["item_id"],
            "claim": item["claim_text"],
            "old_label": item["old_label"],
            "ai_label": item["full_label"],
            "user_label": item["user_label"],
            "note": item["user_note"],
        }
        for item in items
        if item["full_label"] != item["user_label"]
    ]

    # Combine the 5-item pack with the 16-item change set, deduplicating the
    # three overlapping items (S03/C01, S04/C16, S05/C08).
    spot5 = _read(SPOT5)
    from build_p1_fulltext_spotcheck import ITEMS as SPOT5_ITEMS

    combined: dict[str, dict] = {}
    for index, item_id in enumerate(SPOT5_ITEMS, 1):
        sid = f"S{index:02d}"
        record = spot5["items"][sid]
        combined[item_id] = {
            "sid": sid,
            "item_id": item_id,
            "ai_label": record["ai_a_v6"],
            "user_label": record["user_label"],
        }
    for item in items:
        combined.setdefault(
            item["item_id"],
            {
                "sid": item["sid"],
                "item_id": item["item_id"],
                "ai_label": item["full_label"],
                "user_label": item["user_label"],
            },
        )

    combined_n = len(combined)
    combined_agree = sum(
        1 for record in combined.values()
        if record["ai_label"] == record["user_label"]
    )
    combined_disagreements = [
        record for record in combined.values()
        if record["ai_label"] != record["user_label"]
    ]

    summary = {
        "schema": "p1-change-audit-review-v1",
        "reviewed_at": "2026-11-24",
        "scope": "all 16 A_v6 full-text label changes; not a random sample",
        "n": n,
        "agreement": {
            "n_agree": agree,
            "raw_rate": round(po, 4),
            "pabak": round(pabak, 4),
            "cohen_kappa": round(kappa, 4),
        },
        "labels": {
            "ai_full": dict(ai),
            "user": dict(user),
        },
        "strict_supported": {
            "ai_full": strict_ai,
            "user": strict_user,
            "ai_rate": round(strict_ai / n, 4),
            "user_rate": round(strict_user / n, 4),
        },
        "lenient_supported": {
            "ai_full": lenient_ai,
            "user": lenient_user,
            "ai_rate": round(lenient_ai / n, 4),
            "user_rate": round(lenient_user / n, 4),
        },
        "old_window_agreement": {
            "n_agree": old_agree,
            "rate": round(old_agree / n, 4),
        },
        "direction": {
            "upgraded": len(upgrade_sids),
            "upgraded_agree": up_agree,
            "downgraded": len(downgrade_sids),
            "downgraded_agree": down_agree,
        },
        "confusion": confusion,
        "disagreements": disagreements,
        "combined_with_spot5": {
            "n": combined_n,
            "n_agree": combined_agree,
            "rate": round(combined_agree / combined_n, 4),
            "disagreements": combined_disagreements,
        },
        "status": {
            "human_calibration": False,
            "report_citation_support": "NOT_MEASURED",
            "screening": "SCREENING_FULLTEXT_ONLY",
        },
    }
    REVIEW_JSON.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# P1 全文改判复核 · 16 条审计结论",
        "",
        "**结论**：16 条已全部回填。用户判定与 A_v6 全文标签 **14/16 一致**，"
        "2 条不一致；**12 条“上调”全部被接受**，分歧只出现在 4 条“下调”中的 2 条"
        "（`C02`、`C08`）。这轮改判的主体方向站得住，但两条下调分别暴露了 claim 构造"
        "和外部数据核验问题。",
        "",
        "> 这不是随机抽样，而是 A_v6 **全部 16 条改判项**的全检；不能用来估计 175 条"
        "总体支持率，也不能替代 30–50 条真人盲标校准。",
        "",
        "## 判定矩阵",
        "",
        "| ID | 这条 claim 在说什么 | 旧 900 字 | 全文 A_v6 | 你的判定 | 对全文 |",
        "|---|---|---|---|---|---|",
    ]
    for item in items:
        mark = "✓" if item["full_label"] == item["user_label"] else "✗"
        lines.append(
            f"| `{item['sid']}` | {SUMMARIES[item['sid']]} | "
            f"`{item['old_label']}` | `{item['full_label']}` | "
            f"`{item['user_label']}` | {mark} |"
        )

    lines += [
        "",
        "## 两条不一致",
        "",
        "### `C02` · 不是证据不足，是 claim 被截断",
        "",
        "claim 原文是 `11, which demonstrate the complementary nature of the two modules.`，"
        "开头的 `Fig.` 和主语都丢了。源文是 “Further evidence is provided by the SVD and "
        "cumulative variance curves in **Fig. 11**, which demonstrate the complementary "
        "nature of the two modules.”。按 claim 语义，用户判 `supported` 合理；按 A_v6 的"
        " fragment 规则，判 `unclear` 也合理。根因是 claim 抽取，不是证据本身。",
        "",
        "**处理建议**：修 claim 抽取，把 `Fig. 11` 和主语补回；修好后这条应回到 "
        "`supported`，A_v6 的 `unclear` 也随之消失。",
        "",
        "### `C08` · 不是标注太严，是比较前提被脚注否定",
        "",
        "claim 同时包含两个断言：MIRNet 在 FiveK 上 23.73 dB（Table 6 可支持），以及"
        " “improving over DeepUPE (23.04 dB)”（脚注 5 明确称 `[100]` 的 23.04 是 "
        "incorrect，正确分数由原作者另行发布）。因此整句不能判 `supported`；用户判 "
        "`unsupported` 比 A_v6 的 `partial` 更严格，符合“比较结论不可用”。",
        "",
        "**处理建议**：拆成原子 claim。`MIRNet 23.73 dB` 可保留 `supported`；"
        "`improving over DeepUPE 23.04` 应记 `unsupported/unclear`，直到拿到原作者"
        "更正分数。",
        "",
        "## 计数",
        "",
        "| 指标 | A_v6 全文 | 你的判定 |",
        "|---|---:|---:|",
        f"| strict supported（只算 `supported`） | {strict_ai}/{n}（{_pct(strict_ai / n)}） | "
        f"{strict_user}/{n}（{_pct(strict_user / n)}） |",
        f"| lenient supported（`supported` + `partial`） | {lenient_ai}/{n}（{_pct(lenient_ai / n)}） | "
        f"{lenient_user}/{n}（{_pct(lenient_user / n)}） |",
        f"| 与用户一致 | — | {agree}/{n}（{_pct(po)}） |",
        "",
        f"- 原始一致率 **{_pct(po)}**；PABAK **{pabak:.4f}**；Cohen's κ **{kappa:.4f}**"
        "（标签分布高度偏斜，κ 只作参考）。",
        f"- 与旧 900 字窗口标签一致 **{old_agree}/{n}**；与全文标签一致 **{agree}/{n}**。"
        "在这批“被改判”的条目上，用户明显更接受全文标签。",
        f"- 12 条上调：**{up_agree}/12** 被接受；4 条下调：**{down_agree}/4** 被接受。"
        "没有系统性放宽或收紧：一条下调被拒（C02 维持 supported）、一条下调被加严"
        "（C08 从 partial 到 unsupported），lenient 口径仍是 14/16。",
        "",
        "### 混淆矩阵",
        "",
        "| A_v6 \\ 你 | supported | partial | unsupported | unclear |",
        "|---|---:|---:|---:|---:|",
    ]
    for label in LABELS:
        row = confusion[label]
        lines.append(
            f"| `{label}` | {row['supported']} | {row['partial']} | "
            f"{row['unsupported']} | {row['unclear']} |"
        )

    lines += [
        "",
        "## 与 5 条抽查合并",
        "",
        f"5 条抽查 + 16 条改判，去重后 **{combined_n} 条**："
        f"**{combined_agree} 同意 / {combined_n - combined_agree} 不同意**"
        f"（{_pct(combined_agree / combined_n)}）。三条不一致是 `S01`（AI partial / 你 "
        "supported）、`C02`（AI unclear / 你 supported）、`C08`=`S05`（AI partial / 你 "
        "unsupported）。`S03`=`C01`、`S04`=`C16` 两对重合项均一致。",
        "",
        "## 修复复核（C02 / C08）",
        "",
        "修复项不进入 175 条分母，只验证“修 claim 后标签会怎样”：",
        "",
        "- `C02-FIX`：补回 `Fig. 11` 和主语后，A_v6/A_v2 均 `supported`；旧 `unclear` 是残句伪影。",
        "- `C08A`：只保留 MIRNet 23.73 dB，A_v6/A_v2 均 `supported`；Table 6 可核。",
        "- `C08B`：只保留“优于 DeepUPE 23.04 dB”，A_v6/A_v2 均 `partial`；严格人工口径应为 "
        "`unsupported`，因为脚注 5 否定比较基线。",
        "",
        "详见 `fix/fix_review.md`。",
        "",
        "## 残余风险",
        "",
        "1. **C02 已修**：`sentence_spans` 不再在 `Fig.` / `Table` / `Eq.` / `Sec.` / `e.g.` / "
        "`i.e.` / `et al.` 的句点后断句，回归测试已加；原始 16 条保留作历史审计。",
        "2. **C08 已拆**：`C08A` 支持数值，`C08B` 支持比较但被脚注 5 削弱；A_v6/A_v2 的 "
        "`partial` 仍比严格人工口径宽，后续应把 `C08B` 记 `unsupported`。",
        "3. **C13 的证据是负向/反事实句**：原文是 “without incorporating prompts to "
        "enhance the adaptability…”，用户仍判 `supported`；记录为残余风险，严格口径下"
        "可能是 `partial`。",
        "4. 全文解析仍可能漏表格、脚注、双栏；C08 正是靠截图 + 脚注才发现。其余 175 条"
        "没有逐条做 PDF 对照。",
        "5. 16 条是改判全检，不是随机样本；不能据此宣称 A_v6 整体支持率，也不能替代"
        "真人盲标校准。",
        "",
        "## 下一步",
        "",
        "1. **已修但未回灌**：用新的 `sentence_spans` 重新生成 P2/P3 报告，确认不再产生 `11, which…` "
        "这类残句；把 C08 的原子化规则回灌到 baseline packet，而不是只留在修复 supplement。",
        "2. **若要纳入主分母**：重跑 175 条并重新对齐 claim ID；当前修复项不进入总体分数，避免"
        "“改了 claim 还沿用旧分母”。",
        "3. 把 `C13` 加入“负向/反事实证据”观察名单；如果后续要做严格审验，单独复核。",
        "4. 若需要总体估计，另做 30–50 条随机盲标（按任务/来源分层），不要用这 18 条"
        "非随机样本外推。",
        "",
        "## 状态",
        "",
        "`human_calibration=false`；`report_citation_support=NOT_MEASURED`；"
        "`SCREENING_FULLTEXT_ONLY`。这 16 条只是全文改判的局部审计，不是最终主指标。",
        "",
    ]
    REVIEW_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"wrote {REVIEW_JSON}")
    print(f"wrote {REVIEW_MD}")
    print(
        f"agreement {agree}/{n} ({_pct(po)}), PABAK {pabak:.4f}, "
        f"kappa {kappa:.4f}; upgrades {up_agree}/12, downgrades {down_agree}/4"
    )
    print(
        f"strict {strict_ai}->{strict_user}; lenient {lenient_ai}->{lenient_user}; "
        f"old-window agreement {old_agree}/{n}; combined {combined_agree}/{combined_n}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
