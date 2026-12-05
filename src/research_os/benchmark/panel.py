"""Five-task P1 panel: ResearchOS vs recorded Baseline A/B.

The panel uses one ResearchOS report per task and two recorded Baseline reports
per task. Counts are per report instance, not per task-average: ResearchOS has
15 report instances (5 tasks x 1), each baseline has 30 (5 tasks x 2). This
makes the denominators explicit and prevents a "5/5 tasks" statement from
hiding a 0/3 fact report.

No semantic citation support is inferred from quote locatability.
"""

from __future__ import annotations

from typing import Any

from research_os.benchmark.comparison import BaselineRun, researchos_report_summary
from research_os.benchmark.tasks import BenchmarkTask

_SCREENING_PREFIXES = {
    "ROS": "researchos",
    "BA": "baseline_a",
    "BB": "baseline_b",
}


def summarize_support_screening(
    labels: dict[str, str],
    *,
    profile: str = "",
    anchors: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Count full-text judge labels without upgrading them to a calibrated metric.

    Human anchors are prior user adjudications that map exactly to a current
    item. They override the AI label for that item only; they are not a
    population sample and do not make the rate a human-blind estimate.
    """
    raw = dict(labels)
    anchors = anchors or {}
    labels = dict(labels)
    disagreements = {
        item_id: {"ai": raw.get(item_id), "human": label}
        for item_id, label in anchors.items()
        if raw.get(item_id) != label
    }
    labels.update(anchors)
    buckets = {
        system: {"n": 0, "supported": 0, "partial": 0, "unsupported": 0, "unclear": 0, "other": 0}
        for system in _SCREENING_PREFIXES.values()
    }
    unknown: list[str] = []
    for item_id, label in labels.items():
        prefix = item_id.split(":", 1)[0]
        system = _SCREENING_PREFIXES.get(prefix)
        if system is None:
            unknown.append(item_id)
            continue
        bucket = buckets[system]
        bucket["n"] += 1
        if label in ("supported", "partial", "unsupported", "unclear"):
            bucket[label] += 1
        else:
            bucket["other"] += 1
    for bucket in buckets.values():
        strict = bucket["supported"] / bucket["n"] if bucket["n"] else 0.0
        lenient = (bucket["supported"] + bucket["partial"]) / bucket["n"] if bucket["n"] else 0.0
        bucket["strict_rate"] = round(strict, 4)
        bucket["lenient_rate"] = round(lenient, 4)
    return {
        "status": "HUMAN_ANCHORED_SCREENING" if anchors else "SCREENING_ONLY",
        "profile": profile,
        "systems": buckets,
        "human_anchors": {
            "n": len(anchors),
            "items": sorted(anchors),
            "disagreements": disagreements,
        },
        "unknown_item_ids": unknown,
        "note": (
            "AI full-text judge labels plus prior user adjudications for exactly matched items. "
            "Single model family, no independent human blind sample; do not replace "
            "citation_support=NOT_MEASURED."
        ),
    }


def _sum_runs(runs: list[BaselineRun]) -> dict[str, Any]:
    if not runs:
        return {
            "status": "NOT_MEASURED",
            "model": None,
            "recorded_at": None,
            "runs": [],
            "claims": 0,
            "locatable": 0,
            "unsupported": 0,
            "facts": 0,
            "fact_total": 0,
            "sources": 0,
            "source_total": 0,
        }
    return {
        "status": "MEASURED" if all(run.status == "MEASURED" for run in runs) else "RUN_FAILED",
        "model": runs[0].model if len({run.model for run in runs}) == 1 else sorted({run.model for run in runs}),
        "recorded_at": min(run.created_at for run in runs),
        "runs": [run.to_dict() for run in runs],
        "claims": sum(run.claims for run in runs),
        "locatable": sum(run.locatable for run in runs),
        "unsupported": sum(run.unsupported for run in runs),
        "facts": sum(run.facts for run in runs),
        "fact_total": sum(run.fact_total for run in runs),
        "sources": sum(run.sources for run in runs),
        "source_total": sum(run.source_total for run in runs),
    }


def _task_row(
    task: BenchmarkTask,
    researchos_card: dict[str, Any],
    baseline_runs: dict[str, list[BaselineRun]],
) -> dict[str, Any]:
    ros = researchos_report_summary(researchos_card)
    a = _sum_runs(baseline_runs.get("baseline_a", []))
    b = _sum_runs(baseline_runs.get("baseline_b", []))
    return {
        "task_id": task.id,
        "question": task.question,
        "researchos": ros,
        "baseline_a": a,
        "baseline_b": b,
    }


def _report_facts(row: dict[str, Any]) -> dict[str, Any]:
    """Facts covered by the rendered report, not by the full claim ledger."""
    researchos = row["researchos"]
    return researchos.get("report_strict_facts") or researchos["strict_facts"]


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def total(section: str, key: str) -> int:
        return sum(int(row[section].get(key) or 0) for row in rows)

    ros_tokens = sum(int(row["researchos"].get("cost", {}).get("llm_total_tokens") or 0) for row in rows)
    ros_calls = sum(int(row["researchos"].get("cost", {}).get("llm_calls") or 0) for row in rows)
    ros_seconds = sum(float(row["researchos"].get("cost", {}).get("wall_clock_seconds") or 0) for row in rows)
    return {
        "tasks": len(rows),
        "researchos": {
            "status": "MEASURED" if rows and all(row["researchos"]["status"] == "MEASURED" for row in rows) else "NOT_MEASURED",
            "reports": len(rows),
            "claims": total("researchos", "report_claims"),
            "facts": sum(_report_facts(row)["covered"] for row in rows),
            "fact_total": sum(_report_facts(row)["total"] for row in rows),
            "ledger_facts": sum(
                (row["researchos"].get("ledger_facts") or row["researchos"]["strict_facts"])["covered"]
                for row in rows
            ),
            "ledger_fact_total": sum(
                (row["researchos"].get("ledger_facts") or row["researchos"]["strict_facts"])["total"]
                for row in rows
            ),
            "reports_with_2plus": sum(
                1 for row in rows if _report_facts(row)["covered"] >= 2
            ),
            "reports_with_all": sum(
                1
                for row in rows
                if _report_facts(row)["covered"] == _report_facts(row)["total"]
            ),
            "sources": sum(row["researchos"]["source_coverage"]["covered"] for row in rows),
            "source_total": sum(row["researchos"]["source_coverage"]["total"] for row in rows),
            "source_reports_full": sum(
                1
                for row in rows
                if row["researchos"]["source_coverage"]["total"]
                and row["researchos"]["source_coverage"]["covered"]
                == row["researchos"]["source_coverage"]["total"]
            ),
            "locatable": sum(row["researchos"]["locatable"]["covered"] for row in rows),
            "locatable_total": sum(row["researchos"]["locatable"]["total"] for row in rows),
            "unsupported": sum(row["researchos"]["unsupported"]["count"] for row in rows),
            "unsupported_total": sum(row["researchos"]["unsupported"]["total"] for row in rows),
            "llm_calls": ros_calls,
            "llm_total_tokens": ros_tokens,
            "wall_clock_seconds": round(ros_seconds, 2),
            "model": next(
                (row["researchos"].get("model") for row in rows if row["researchos"].get("model")),
                "not recorded in scorecard",
            ),
        },
        "baseline_a": {
            "status": "MEASURED" if rows and all(row["baseline_a"]["status"] == "MEASURED" for row in rows) else "NOT_MEASURED",
            "reports": sum(len(row["baseline_a"]["runs"]) for row in rows),
            "claims": total("baseline_a", "claims"),
            "facts": total("baseline_a", "facts"),
            "fact_total": total("baseline_a", "fact_total"),
            "reports_with_2plus": sum(
                1
                for row in rows
                for run in row["baseline_a"]["runs"]
                if run["facts"] >= 2
            ),
            "reports_with_all": sum(
                1
                for row in rows
                for run in row["baseline_a"]["runs"]
                if run["facts"] == run["fact_total"]
            ),
            "sources": total("baseline_a", "sources"),
            "source_total": total("baseline_a", "source_total"),
            "source_reports_full": sum(
                1
                for row in rows
                for run in row["baseline_a"]["runs"]
                if run["source_total"] and run["sources"] == run["source_total"]
            ),
            "locatable": total("baseline_a", "locatable"),
            "locatable_total": total("baseline_a", "claims"),
            "unsupported": total("baseline_a", "unsupported"),
            "unsupported_total": total("baseline_a", "claims"),
            "model": next((row["baseline_a"]["model"] for row in rows if row["baseline_a"]["model"]), None),
        },
        "baseline_b": {
            "status": "MEASURED" if rows and all(row["baseline_b"]["status"] == "MEASURED" for row in rows) else "NOT_MEASURED",
            "reports": sum(len(row["baseline_b"]["runs"]) for row in rows),
            "claims": total("baseline_b", "claims"),
            "facts": total("baseline_b", "facts"),
            "fact_total": total("baseline_b", "fact_total"),
            "reports_with_2plus": sum(
                1
                for row in rows
                for run in row["baseline_b"]["runs"]
                if run["facts"] >= 2
            ),
            "reports_with_all": sum(
                1
                for row in rows
                for run in row["baseline_b"]["runs"]
                if run["facts"] == run["fact_total"]
            ),
            "sources": total("baseline_b", "sources"),
            "source_total": total("baseline_b", "source_total"),
            "source_reports_full": sum(
                1
                for row in rows
                for run in row["baseline_b"]["runs"]
                if run["source_total"] and run["sources"] == run["source_total"]
            ),
            "locatable": total("baseline_b", "locatable"),
            "locatable_total": total("baseline_b", "claims"),
            "unsupported": total("baseline_b", "unsupported"),
            "unsupported_total": total("baseline_b", "claims"),
            "model": next((row["baseline_b"]["model"] for row in rows if row["baseline_b"]["model"]), None),
        },
    }


def build_panel(
    tasks: list[BenchmarkTask],
    researchos_cards: dict[str, dict[str, Any]],
    baseline_runs_by_task: dict[str, dict[str, list[BaselineRun]]],
    *,
    generated_from: dict[str, str] | None = None,
    support_labels: dict[str, str] | None = None,
    support_anchors: dict[str, str] | None = None,
    human_review: dict[str, Any] | None = None,
    user_adjudication: dict[str, Any] | None = None,
    support_profile: str = "",
) -> dict[str, Any]:
    rows = [
        _task_row(task, researchos_cards[task.id], baseline_runs_by_task[task.id])
        for task in tasks
    ]
    agg = _aggregate(rows)
    ros = agg["researchos"]
    a = agg["baseline_a"]
    b = agg["baseline_b"]

    def pct(value: int, total: int) -> str:
        return f"{value / total:.1%}" if total else "—"

    def avg_claims(section: dict[str, Any]) -> float:
        return section["claims"] / section["reports"] if section["reports"] else 0.0

    model_values = {str(a["model"]), str(b["model"]), str(ros["model"])}
    same_model = (
        len(model_values) == 1
        and None not in {a["model"], b["model"], ros["model"]}
        and "not recorded" not in model_values
    )
    if same_model:
        model_note = f"三者均为 `{ros['model']}`，模型同名；未验证服务端权重快照"
    else:
        model_note = (
            f"Baseline 为 {a['model']} / {b['model']}；ResearchOS 为 {ros['model']}；"
            "不能视为同模型对比"
        )

    screening = (
        summarize_support_screening(
            support_labels,
            profile=support_profile,
            anchors=support_anchors,
        )
        if support_labels
        else None
    )
    if screening:
        support_tail = (
            "语义引用支持主指标仍未测；附带的全文 AI 筛查只作 SCREENING_ONLY，"
            "不能写成正确率领先。"
        )
    else:
        support_tail = "覆盖率更高，但三者语义引用支持均未测，不能写成正确率领先。"

    payload = {
        "task_count": len(tasks),
        "generated_from": generated_from or {},
        "tasks": rows,
        "aggregate": agg,
        "support_screening": screening,
        "human_review": human_review,
        "user_adjudication": user_adjudication,
        "verdict": {
            "headline": (
                "5 个任务上，ResearchOS 报告内的严格事实覆盖为 "
                f"{ros['facts']}/{ros['fact_total']}（{pct(ros['facts'], ros['fact_total'])}），"
                f"Baseline A 为 {a['facts']}/{a['fact_total']}（{pct(a['facts'], a['fact_total'])}），"
                f"Baseline B 为 {b['facts']}/{b['fact_total']}（{pct(b['facts'], b['fact_total'])}）。"
                + support_tail
            ),
            "can_claim_researchos_better": False,
            "readings": [
                (
                    f"ResearchOS 账本覆盖为 {ros['ledger_facts']}/{ros['ledger_fact_total']}，"
                    f"报告选中的 claim 覆盖为 {ros['facts']}/{ros['fact_total']}；"
                    "panel 用后者与 Baseline 的报告对齐，账本覆盖不能当报告覆盖。"
                ),
                (
                    f"报告来源覆盖：ResearchOS {ros['sources']}/{ros['source_total']}；"
                    f"Baseline A {a['sources']}/{a['source_total']}；Baseline B {b['sources']}/{b['source_total']}。"
                    f"完整覆盖来源的报告：ResearchOS {ros['source_reports_full']}/{ros['reports']}，"
                    f"Baseline A {a['source_reports_full']}/{a['reports']}，"
                    f"Baseline B {b['source_reports_full']}/{b['reports']}。"
                ),
                (
                    f"引用可定位：ResearchOS {ros['locatable']}/{ros['locatable_total']}（字符偏移）；"
                    f"Baseline A {a['locatable']}/{a['locatable_total']}（quote 子串）；"
                    f"Baseline B {b['locatable']}/{b['locatable_total']}（quote 子串）。"
                ),
                (
                    f"报告 claim 数：ResearchOS {ros['claims']}（单份平均 {avg_claims(ros):.1f}）；"
                    f"Baseline A {a['claims']}（{avg_claims(a):.1f}）；Baseline B {b['claims']}（{avg_claims(b):.1f}）。"
                    "单份报告预算不同，覆盖率仍需谨慎读。"
                ),
                (
                    f"覆盖分布：ResearchOS {ros['reports_with_2plus']}/{ros['reports']} 份报告达到 ≥2/3，"
                    f"{ros['reports_with_all']}/{ros['reports']} 份达到 3/3；"
                    f"Baseline A {a['reports_with_2plus']}/{a['reports']}、{a['reports_with_all']}/{a['reports']}；"
                    f"Baseline B {b['reports_with_2plus']}/{b['reports']}、{b['reports_with_all']}/{b['reports']}。"
                ),
                (
                    "三者的 citation_support 主指标仍为 NOT_MEASURED；"
                    "单独列出的全文 AI 筛查只作 SCREENING_ONLY，不能当主指标或正确率领先。"
                ),
            ],
            "not_comparable": [
                "citation_support / citation correctness：主指标三者仍 NOT_MEASURED；30 条人工复核未过 κ 门禁，用户复审接受 AI 标签但非盲",
                "contradiction recall：ResearchOS NOT_MEASURED；Baseline NOT_APPLICABLE",
                (
                    f"cost：ResearchOS {ros['llm_calls']} calls / {ros['llm_total_tokens']:,} tokens / "
                    f"{ros['wall_clock_seconds']}s；Baseline 录制报告无 token/time 记录"
                ),
                (
                    f"model matching：{model_note}"
                ),
                (
                    f"unsupported rate：ResearchOS {ros['unsupported']}/{ros['unsupported_total']}（构造性）；"
                    f"Baseline A {a['unsupported']}/{a['unsupported_total']}、"
                    f"Baseline B {b['unsupported']}/{b['unsupported_total']}（quote 未命中），口径不同"
                ),
                (
                    f"claim budget：ResearchOS 每任务 {avg_claims(ros):.1f} 条；"
                    f"Baseline A 每轮 {avg_claims(a):.1f} 条；Baseline B 每轮 {avg_claims(b):.1f} 条；"
                    "总 claim 接近，但单份报告预算不同"
                ),
            ],
        },
    }
    if screening and screening.get("human_anchors", {}).get("n"):
        anchors = screening["human_anchors"]
        payload["verdict"]["readings"].insert(
            1,
            (
                f"人工锚点 {anchors['n']} 条来自此前用户裁决，只覆盖能精确对上的当前 item；"
                f"与 AI 标签分歧 {len(anchors['disagreements'])} 条。"
                "这不是 30 条盲标，不能把筛查率升级为总体正确率。"
            ),
        )
    return payload


def render_panel_markdown(payload: dict[str, Any]) -> str:
    agg = payload["aggregate"]
    ros = agg["researchos"]
    a = agg["baseline_a"]
    b = agg["baseline_b"]

    def pct(value: int, total: int) -> str:
        return f"{value / total:.1%}" if total else "—"

    task_count = payload["task_count"]
    a_runs = a["reports"] / task_count if task_count else 0
    b_runs = b["reports"] / task_count if task_count else 0
    lines = [
        "# P8 · 5 任务 Baseline A/B 复测",
        "",
        "## 先给结论",
        "",
        payload["verdict"]["headline"],
        "",
        *[f"- {item}" for item in payload["verdict"]["readings"]],
        "",
        "> 这不是语义正确率结论。覆盖率更高只能说明报告写到了更多任务事实和来源；三者的 citation_support 主指标仍未测，独立筛查页只给出 SCREENING_ONLY 值。",
        "",
        "## 汇总",
        "",
        "| 指标 | ResearchOS | Baseline A | Baseline B |",
        "|---|---|---|---|",
        f"| 报告实例 | {ros['reports']}（{task_count} 任务 ×1） | {a['reports']}（{task_count} 任务 ×{a_runs:g}） | {b['reports']}（{task_count} 任务 ×{b_runs:g}） |",
        f"| 报告 claim | {ros['claims']} | {a['claims']} | {b['claims']} |",
        f"| 报告内严格事实覆盖 | {ros['facts']}/{ros['fact_total']}（{pct(ros['facts'], ros['fact_total'])}） | {a['facts']}/{a['fact_total']}（{pct(a['facts'], a['fact_total'])}） | {b['facts']}/{b['fact_total']}（{pct(b['facts'], b['fact_total'])}） |",
        f"| 报告覆盖 ≥2/3 事实 | {ros['reports_with_2plus']}/{ros['reports']} | {a['reports_with_2plus']}/{a['reports']} | {b['reports_with_2plus']}/{b['reports']} |",
        f"| 报告覆盖 3/3 事实 | {ros['reports_with_all']}/{ros['reports']} | {a['reports_with_all']}/{a['reports']} | {b['reports_with_all']}/{b['reports']} |",
        f"| 报告来源覆盖 | {ros['sources']}/{ros['source_total']} | {a['sources']}/{a['source_total']} | {b['sources']}/{b['source_total']} |",
        f"| 引用可定位 | {ros['locatable']}/{ros['locatable_total']}（偏移） | {a['locatable']}/{a['locatable_total']}（子串） | {b['locatable']}/{b['locatable_total']}（子串） |",
        f"| 语义引用支持 | `NOT_MEASURED` | `NOT_MEASURED` | `NOT_MEASURED` |",
    ]
    screening = payload.get("support_screening")
    if screening:
        def screen_cell(system: str) -> str:
            bucket = screening["systems"][system]
            return (
                f"{bucket['strict_rate']:.1%}（{bucket['supported']}/{bucket['n']} strict；"
                f"{bucket['lenient_rate']:.1%} lenient）"
            )

        anchor_n = screening.get("human_anchors", {}).get("n", 0)
        screening_label = (
            "语义引用支持（AI 全文筛查 + 人工锚点，`SCREENING_ONLY`）"
            if anchor_n
            else "语义引用支持（AI 全文筛查，`SCREENING_ONLY`）"
        )
        lines.append(
            f"| {screening_label} | "
            f"{screen_cell('researchos')} | {screen_cell('baseline_a')} | {screen_cell('baseline_b')} |"
        )
    lines.extend([
        f"| 成本 | {ros['llm_calls']} calls / {ros['llm_total_tokens']:,} tokens / {ros['wall_clock_seconds']}s | `NOT_MEASURED` | `NOT_MEASURED` |",
        "",
        "## 逐任务",
        "",
        "> ResearchOS 每任务 1 份报告；Baseline A/B 每任务 "
        f"{a_runs:g}/{b_runs:g} 轮，来源列显示各轮合计（每轮分母 3）。",
        "",
        "| task | ROS 严格事实 | A 各轮 | B 各轮 | ROS 来源 | A 来源 | B 来源 |",
        "|---|---|---|---|---|---|---|",
    ])
    for row in payload["tasks"]:
        r = row["researchos"]
        ra = row["baseline_a"]
        rb = row["baseline_b"]
        a_facts = " · ".join(
            f"r{run['run_index']} {run['facts']}/{run['fact_total']}" for run in ra["runs"]
        )
        b_facts = " · ".join(
            f"r{run['run_index']} {run['facts']}/{run['fact_total']}" for run in rb["runs"]
        )
        lines.append(
            f"| {row['task_id']} | {_report_facts(row)['covered']}/{_report_facts(row)['total']} | "
            f"{a_facts} | {b_facts} | "
            f"{r['source_coverage']['covered']}/{r['source_coverage']['total']} | "
            f"{ra['sources']}/{ra['source_total']} | {rb['sources']}/{rb['source_total']} |"
        )
    lines.extend(
        [
            "",
            "## 不能下的结论",
            "",
        ]
    )
    lines.extend(f"- {item}" for item in payload["verdict"]["not_comparable"])
    human_review = payload.get("human_review")
    if human_review:
        overall = human_review.get("overall", {})
        lines.extend(
            [
                "",
                "## 30 条人工复核",
                "",
                f"- 状态：**{human_review.get('status')}**",
                f"- exact：{overall.get('observed', 0):.1%}；"
                f"Cohen's κ：{overall.get('kappa')}；PABAK：{overall.get('pabak')}",
                f"- 门禁：{human_review.get('gate', '')}",
                "- 该批为 boundary-enriched，不能估计总体比例；未通过门禁，"
                "不用于校准 `citation_support`。",
            ]
        )
        conflicts = human_review.get("prior_anchor_conflicts") or {}
        if conflicts:
            lines.append(f"- 与旧人工锚点冲突（原人工标签）：{len(conflicts)} 条")
            for item, conflict in conflicts.items():
                lines.append(
                    f"  - `{item}`：本次 `{conflict.get('human')}`，"
                    f"旧裁决 `{conflict.get('prior')}`"
                )
    adjudication = payload.get("user_adjudication")
    if adjudication:
        disagreements = adjudication.get("disagreements") or []
        lines.extend(
            [
                "",
                "## 用户复审裁决",
                "",
                f"- 状态：**{adjudication.get('status')}**",
                f"- 人工/AI 分歧：{len(disagreements)} 条，全部按 AI 标签裁决",
                "- 非盲裁决：用户已看过 AI 标签，不能用于校准 `citation_support`",
                "  或估计 AI 正确率。",
            ]
        )
    lines.extend(["", "## 复现", "", "```text"])
    generated = payload.get("generated_from") or {}
    if generated.get("researchos"):
        lines.extend(
            [
                "python scripts/build_mvp_panel.py \\",
                f"  --researchos {generated['researchos']} \\",
                f"  --baseline-root {generated.get('baselines', '<baseline_root>')} \\",
                f"  --out {generated.get('panel_out', '<panel_out>')}",
            ]
        )
    else:
        lines.extend(
            [
                "python scripts/compare_p1_5task.py \\",
                f"  --baseline-root {generated.get('baseline_root', '<baseline_root>')} \\",
                f"  --round4 {generated.get('round4', '<round4>')} \\",
                f"  --out-dir {generated.get('out_dir', '<out_dir>')}",
            ]
        )
    lines.extend(["```", ""])
    return "\n".join(lines)
