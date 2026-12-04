"""Three-way P1 comparison: ResearchOS vs recorded Baseline A/B.

The comparison is deliberately surface-level. Baseline A/B are recorded
one-shot reports from an external model; ResearchOS here is an extractive
report over a persisted claim ledger. Both produce report-level claims, but
only citation *locatability* can be checked deterministically. Semantic
citation support is not measured for any of the three, so the renderer must not
turn "quote found" into "claim supported".

The module reads existing artifacts only. It does not call a model and does not
invent token usage for recorded baseline reports.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from research_os.benchmark.baselines import (
    BaselineReport,
    read_recorded_report,
    score_recorded_baseline,
)
from research_os.benchmark.metrics import MetricStatus, Scorecard
from research_os.benchmark.tasks import BenchmarkTask, REPO_ROOT

_RUN_DIR = re.compile(r"run(\d+)")


@dataclass(frozen=True)
class BaselineRun:
    """One recorded baseline report, scored against the current task."""

    variant: str
    run_index: int
    report_path: str
    model: str
    created_at: str
    status: str
    claims: int
    chars: int
    locatable: int
    unsupported: int
    facts: int
    fact_total: int
    fact_ids: tuple[str, ...]
    sources: int
    source_total: int
    source_keys: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "variant": self.variant,
            "run_index": self.run_index,
            "report_path": self.report_path,
            "model": self.model,
            "created_at": self.created_at,
            "status": self.status,
            "claims": self.claims,
            "chars": self.chars,
            "locatable": self.locatable,
            "unsupported": self.unsupported,
            "facts": self.facts,
            "fact_total": self.fact_total,
            "fact_ids": list(self.fact_ids),
            "sources": self.sources,
            "source_total": self.source_total,
            "source_keys": list(self.source_keys),
        }


def _run_index(path: Path) -> int:
    for parent in path.parents:
        match = _RUN_DIR.search(parent.name)
        if match:
            return int(match.group(1))
    return 1


def _required_source_keys(task: BenchmarkTask) -> tuple[str, ...]:
    if task.required_source_keys:
        return tuple(task.required_source_keys)
    return tuple(spec.key for spec in task.sources)


def score_baseline_report(
    task: BenchmarkTask,
    report_path: str | Path,
    *,
    root: Path = REPO_ROOT,
) -> BaselineRun:
    path = Path(report_path)
    report: BaselineReport = read_recorded_report(path)
    card: Scorecard = score_recorded_baseline(task, report, root=root)
    if card.status != MetricStatus.MEASURED:
        return BaselineRun(
            variant=report.variant,
            run_index=_run_index(path),
            report_path=str(path),
            model=report.model,
            created_at=report.created_at,
            status=card.status.value,
            claims=len(report.claims),
            chars=sum(len(claim.text) for claim in report.claims),
            locatable=0,
            unsupported=len(report.claims),
            facts=0,
            fact_total=len(task.critical_facts),
            fact_ids=(),
            sources=0,
            source_total=len(_required_source_keys(task)),
            source_keys=(),
        )

    locatable = card.metrics["citation_locatability"]
    unsupported = card.metrics["unsupported_claim_rate"]
    facts = card.metrics["citation_completeness"]
    fact_details = facts.details.get("facts", [])
    fact_ids = tuple(item["fact_id"] for item in fact_details if item.get("covered"))
    required = set(_required_source_keys(task))
    source_keys = tuple(
        sorted({claim.source_key for claim in report.claims if claim.source_key in required})
    )
    return BaselineRun(
        variant=report.variant,
        run_index=_run_index(path),
        report_path=str(path),
        model=report.model,
        created_at=report.created_at,
        status=card.status.value,
        claims=len(report.claims),
        chars=int(card.cost.get("chars", {}).get("value", 0)),
        locatable=int(locatable.numerator or 0),
        unsupported=int(unsupported.numerator or 0),
        facts=int(facts.numerator or 0),
        fact_total=int(facts.denominator or 0),
        fact_ids=fact_ids,
        sources=len(source_keys),
        source_total=len(required),
        source_keys=source_keys,
    )


def discover_baseline_reports(
    baseline_root: str | Path,
    task_id: str,
    variant: str,
) -> list[Path]:
    """Both `<root>/<variant>/<task>.json` and `<root>/run*/<variant>/<task>.json`."""
    root = Path(baseline_root)
    paths: list[Path] = []
    direct = root / variant / f"{task_id}.json"
    if direct.exists():
        paths.append(direct)
    paths.extend(sorted(root.glob(f"run*/{variant}/{task_id}.json")))
    return sorted(set(paths), key=lambda path: (_run_index(path), str(path)))


def collect_baseline_runs(
    task: BenchmarkTask,
    baseline_root: str | Path,
    *,
    root: Path = REPO_ROOT,
) -> dict[str, list[BaselineRun]]:
    result: dict[str, list[BaselineRun]] = {}
    for variant in ("baseline_a", "baseline_b"):
        paths = discover_baseline_reports(baseline_root, task.id, variant)
        result[variant] = [
            score_baseline_report(task, path, root=root) for path in paths
        ]
    return result


def _metric(scorecard: dict[str, Any], name: str) -> dict[str, Any]:
    return scorecard.get("metrics", {}).get(name, {})


def researchos_report_summary(scorecard: dict[str, Any]) -> dict[str, Any]:
    """Report-level values only; ledger size is kept separate from report claims.

    `report_completeness` / `report_critical_fact_coverage` count facts covered by
    the rendered report, which is the same scope as a Baseline report. The
    ledger-wide `citation_completeness` is kept separately as `ledger_facts`; it
    must not be compared to a Baseline report without saying so.
    """
    completeness = _metric(scorecard, "citation_completeness")
    report_facts = _metric(scorecard, "report_completeness")
    if str(report_facts.get("status")) != "MEASURED":
        report_facts = _metric(scorecard, "report_critical_fact_coverage")
    strict = (
        report_facts
        if str(report_facts.get("status")) == "MEASURED"
        else completeness
    )
    loose = _metric(scorecard, "report_critical_fact_coverage_loose")
    sources = _metric(scorecard, "report_source_coverage")
    locatable = _metric(scorecard, "report_citation_locatability")
    claims = _metric(scorecard, "report_claim_count")
    unsupported = _metric(scorecard, "report_unsupported_rate")
    support = _metric(scorecard, "report_citation_support")
    contradiction = _metric(scorecard, "contradiction_recall")
    ledger = _metric(scorecard, "ledger_claim_count")
    cost = scorecard.get("cost", {})
    return {
        "variant": str(scorecard.get("variant", "researchos")),
        "run_id": scorecard.get("run_id"),
        "model": scorecard.get("model"),
        "status": str(scorecard.get("status")),
        "report_claims": int(claims.get("value") or 0),
        "strict_facts": {
            "covered": int(strict.get("numerator") or 0),
            "total": int(strict.get("denominator") or 0),
            "note": strict.get("note", ""),
        },
        "report_strict_facts": {
            "covered": int(strict.get("numerator") or 0),
            "total": int(strict.get("denominator") or 0),
            "note": strict.get("note", ""),
        },
        "ledger_facts": {
            "covered": int(completeness.get("numerator") or 0),
            "total": int(completeness.get("denominator") or 0),
            "note": completeness.get("note", ""),
        },
        "loose_facts": {
            "covered": int(loose.get("numerator") or 0),
            "total": int(loose.get("denominator") or 0),
            "note": loose.get("note", ""),
        },
        "source_coverage": {
            "covered": int(sources.get("numerator") or 0),
            "total": int(sources.get("denominator") or 0),
            "note": sources.get("note", ""),
        },
        "locatable": {
            "covered": int(locatable.get("numerator") or 0),
            "total": int(locatable.get("denominator") or 0),
            "note": locatable.get("note", ""),
        },
        "unsupported": {
            "count": int(unsupported.get("numerator") or 0),
            "total": int(unsupported.get("denominator") or 0),
            "note": unsupported.get("note", ""),
        },
        "semantic_support": {
            "status": str(support.get("status", "NOT_MEASURED")),
            "note": support.get("note", ""),
        },
        "contradiction_recall": {
            "status": str(contradiction.get("status", "NOT_MEASURED")),
            "note": contradiction.get("note", ""),
        },
        "ledger_claims": int(ledger.get("value") or 0),
        "cost": {
            "llm_calls": cost.get("llm_calls", {}).get("value"),
            "llm_total_tokens": cost.get("llm_total_tokens", {}).get("value"),
            "wall_clock_seconds": cost.get("wall_clock_seconds", {}).get("value"),
            "cost_usd": cost.get("cost_usd", {}).get("value"),
            "cost_usd_status": cost.get("cost_usd", {}).get("status", "NOT_APPLICABLE"),
        },
    }


def _baseline_aggregate(runs: list[BaselineRun]) -> dict[str, Any]:
    if not runs:
        return {
            "status": "NOT_MEASURED",
            "model": None,
            "runs": [],
            "claims_total": 0,
            "locatable_total": 0,
            "unsupported_total": 0,
            "fact_coverage": [],
            "source_coverage": [],
            "recorded_at": None,
            "token_accounting": "NOT_MEASURED",
        }
    return {
        "status": "MEASURED" if all(run.status == "MEASURED" for run in runs) else "RUN_FAILED",
        "model": runs[0].model if len({run.model for run in runs}) == 1 else sorted({run.model for run in runs}),
        "recorded_at": min(run.created_at for run in runs),
        "runs": [run.to_dict() for run in runs],
        "claims_total": sum(run.claims for run in runs),
        "locatable_total": sum(run.locatable for run in runs),
        "unsupported_total": sum(run.unsupported for run in runs),
        "fact_coverage": [
            {"run_index": run.run_index, "covered": run.facts, "total": run.fact_total, "fact_ids": list(run.fact_ids)}
            for run in runs
        ],
        "source_coverage": [
            {"run_index": run.run_index, "covered": run.sources, "total": run.source_total, "source_keys": list(run.source_keys)}
            for run in runs
        ],
        "token_accounting": "NOT_MEASURED",
        "note": "recorded reports carry claim text and quotes, not token usage or wall-clock cost",
    }


def _baseline_summary(runs: list[BaselineRun]) -> dict[str, Any]:
    return _baseline_aggregate(runs)


def build_comparison(
    task: BenchmarkTask,
    researchos_scorecard: dict[str, Any],
    baseline_runs: dict[str, list[BaselineRun]],
    *,
    generated_from: dict[str, str] | None = None,
) -> dict[str, Any]:
    """JSON-ready three-way comparison with an explicit non-superiority verdict."""
    researchos = researchos_report_summary(researchos_scorecard)
    baselines = {
        variant: _baseline_summary(baseline_runs.get(variant, []))
        for variant in ("baseline_a", "baseline_b")
    }

    strict_ros = researchos["strict_facts"]
    strict_a = baselines["baseline_a"]["fact_coverage"]
    strict_b = baselines["baseline_b"]["fact_coverage"]
    source_ros = researchos["source_coverage"]
    source_a = baselines["baseline_a"]["source_coverage"]
    source_b = baselines["baseline_b"]["source_coverage"]

    def coverage_text(values: list[dict[str, Any]]) -> str:
        return ", ".join(f"{item['covered']}/{item['total']}" for item in values) or "—"

    payload = {
        "task_id": task.id,
        "question": task.question,
        "generated_from": generated_from or {},
        "researchos": researchos,
        "baselines": baselines,
        "verdict": {
            "headline": (
                "三向对比在报告层的 claim 数、严格关键事实覆盖、来源覆盖、引用可定位四个面上成立；"
                "citation_support 与矛盾召回仍不可比，因此不能得出 ResearchOS 优于 Baseline 的结论。"
            ),
            "can_claim_researchos_better": False,
            "readings": [
                (
                    f"严格关键事实覆盖：ResearchOS {strict_ros['covered']}/{strict_ros['total']}；"
                    f"Baseline A {coverage_text(strict_a)}；"
                    f"Baseline B {coverage_text(strict_b)}。"
                    "Baseline A 与 ResearchOS 在这一口径上打平。"
                ),
                (
                    f"报告来源覆盖：ResearchOS {source_ros['covered']}/{source_ros['total']}；"
                    f"Baseline A {coverage_text(source_a)}；"
                    f"Baseline B {coverage_text(source_b)}。"
                    "Baseline B 两轮都只引用 AnyIR。"
                ),
                (
                    f"引用可定位：ResearchOS {researchos['locatable']['covered']}/{researchos['locatable']['total']}（字符偏移）；"
                    f"Baseline A {baselines['baseline_a']['locatable_total']}/{baselines['baseline_a']['claims_total']}；"
                    f"Baseline B {baselines['baseline_b']['locatable_total']}/{baselines['baseline_b']['claims_total']}。"
                    "Baseline 两个数字是 quote 子串命中，不是字符偏移。"
                ),
                (
                    "三者的 citation_support 均为 NOT_MEASURED；"
                    "“quote 能在原文找到”不等于“原文支持这句话”。"
                ),
                (
                    "ResearchOS 的 0/12 unsupported 是构造性的（报告 claim 只从 SUPPORTED 选）；"
                    "Baseline 的 quote 未命中不能与它当作同一指标。"
                ),
            ],
            "not_comparable": [
                "citation_support / citation correctness：三者均 NOT_MEASURED",
                "contradiction recall：ResearchOS NOT_MEASURED；Baseline NOT_APPLICABLE",
                "cost：ResearchOS 有 3 calls / 27,258 tokens / 94.97s；Baseline 录制报告无 token/time 记录",
                f"model matching：Baseline 为 {baselines['baseline_a']['model']}；ResearchOS scorecard 未记录模型名，不能视为同模型对比",
                "unsupported rate：ResearchOS 为构造性 0/12；Baseline 为 quote 未命中，口径不同",
            ],
        },
    }
    return payload


def render_markdown(payload: dict[str, Any]) -> str:
    """Human-readable P1 memo; numbers are copied from the JSON payload."""
    ros = payload["researchos"]
    a = payload["baselines"]["baseline_a"]
    b = payload["baselines"]["baseline_b"]

    def ratio(value: dict[str, Any]) -> str:
        return f"{value['covered']}/{value['total']}"

    def per_run(values: list[dict[str, Any]]) -> str:
        return " · ".join(f"run{x['run_index']} {x['covered']}/{x['total']}" for x in values) or "—"

    def claim_counts(baseline: dict[str, Any]) -> str:
        per = " · ".join(f"run{run['run_index']} {run['claims']}" for run in baseline["runs"])
        return f"{per}（总 {baseline['claims_total']}）" if per else "—"

    lines = [
        f"# P1 Baseline A/B — {payload['task_id']}",
        "",
        "## 先给结论",
        "",
        payload["verdict"]["headline"],
        "",
        *[f"- {item}" for item in payload["verdict"]["readings"]],
        "",
        "> 这不是“ResearchOS 胜出”的证明。Baseline A 在严格关键事实覆盖上与 ResearchOS 打平；"
        "三者的语义引用支持都没有测。",
        "",
        "## 同一任务与同一来源",
        "",
        f"- task: `{payload['task_id']}`",
        f"- question: {payload['question']}",
        f"- ResearchOS run: `{ros['run_id']}`，报告 claim {ros['report_claims']} 条；账本 claim {ros['ledger_claims']} 条",
        f"- Baseline 模型: `{a['model']}`；录制于 {str(a.get('recorded_at') or '—')[:10]}；每变体 {len(a['runs'])} 个录制 run",
        "",
        "## 共同可测面",
        "",
        "| 指标 | ResearchOS | Baseline A | Baseline B | 口径 |",
        "|---|---|---|---|---|",
        f"| 报告 claim 数 | {ros['report_claims']} | {claim_counts(a)} | {claim_counts(b)} | 只算报告 claim，不算账本 |",
        f"| 严格关键事实覆盖 | {ratio(ros['strict_facts'])} | {per_run(a['fact_coverage'])} | {per_run(b['fact_coverage'])} | task 的 `must_match` 短语 |",
        f"| 报告来源覆盖 | {ratio(ros['source_coverage'])} | {per_run(a['source_coverage'])} | {per_run(b['source_coverage'])} | 报告 claim 引用到的 required sources |",
        f"| 引用可定位 | {ratio(ros['locatable'])}（偏移） | {a['locatable_total']}/{a['claims_total']}（子串） | {b['locatable_total']}/{b['claims_total']}（子串） | 两者不是同一强度的证据 |",
        f"| 报告 claim 不支持 | {ros['unsupported']['count']}/{ros['unsupported']['total']}（构造性） | "
        f"{a['unsupported_total']}/{a['claims_total']}（quote 未命中） | {b['unsupported_total']}/{b['claims_total']}（quote 未命中） | 口径不同，不能横比 |",
        "| 语义引用支持 | `NOT_MEASURED` | `NOT_MEASURED` | `NOT_MEASURED` | 没有校准 judge |",
        "| 矛盾召回 | `NOT_MEASURED` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | 一对一报告没有结构化反证评估 |",
        "",
        "## 成本与模型",
        "",
        "| 变体 | 模型 | LLM calls | tokens | wall clock | 输出 claim |",
        "|---|---|---|---|---|---|",
        f"| ResearchOS | scorecard 未记录 | {ros['cost']['llm_calls']} | {ros['cost']['llm_total_tokens']:,} | {ros['cost']['wall_clock_seconds']}s | {ros['report_claims']} |",
        f"| Baseline A | `{a['model']}` | `NOT_MEASURED` | `NOT_MEASURED` | `NOT_MEASURED` | {a['claims_total']} |",
        f"| Baseline B | `{b['model']}` | `NOT_MEASURED` | `NOT_MEASURED` | `NOT_MEASURED` | {b['claims_total']} |",
        "",
        "成本不可直接比较：录制报告只有 claim 文本与字符数，没有 token usage；ResearchOS 的 27,258 tokens 是 L3 调用，不是报告生成本身。",
        "",
        "## 每个 run 的明细",
        "",
    ]
    for variant in ("baseline_a", "baseline_b"):
        lines.append(f"### {variant}")
        lines.append("")
        lines.append("| run | claims | 可定位 | quote 未命中 | 严格事实 | 来源 |")
        lines.append("|---|---|---|---|---|---|")
        for run in payload["baselines"][variant]["runs"]:
            lines.append(
                f"| {run['run_index']} | {run['claims']} | {run['locatable']} | {run['unsupported']} | "
                f"{run['facts']}/{run['fact_total']} | {run['sources']}/{run['source_total']} |"
            )
        lines.append("")
        lines.append("覆盖到的关键事实: " + (", ".join(sorted({fid for run in payload["baselines"][variant]["runs"] for fid in run["fact_ids"]})) or "—"))
        lines.append("")
        lines.append("引用到的来源: " + (", ".join(sorted({key for run in payload["baselines"][variant]["runs"] for key in run["source_keys"]})) or "—"))
        lines.append("")

    lines.extend(
        [
            "## 不能下的结论",
            "",
        ]
    )
    lines.extend(f"- {item}" for item in payload["verdict"]["not_comparable"])
    lines.extend(
        [
            "",
            "## 复现",
            "",
            "```text",
            "python scripts/compare_p1_baseline.py \\",
            f"  --run-dir {payload['generated_from'].get('run_dir', '<run_dir>')} \\",
            f"  --baseline-root {payload['generated_from'].get('baseline_root', '<baseline_root>')} \\",
            f"  --out-dir {payload['generated_from'].get('out_dir', '<out_dir>')}",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def load_comparison_inputs(
    task_path: str | Path,
    run_dir: str | Path,
    baseline_root: str | Path,
    *,
    root: Path = REPO_ROOT,
) -> tuple[BenchmarkTask, dict[str, Any], dict[str, list[BaselineRun]]]:
    from research_os.benchmark.tasks import load_task

    task = load_task(task_path, root=root)
    scorecard = json.loads((Path(run_dir) / "scorecard.json").read_text(encoding="utf-8"))
    runs = collect_baseline_runs(task, baseline_root, root=root)
    return task, scorecard, runs


def write_comparison(
    task_path: str | Path,
    run_dir: str | Path,
    baseline_root: str | Path,
    out_dir: str | Path,
    *,
    root: Path = REPO_ROOT,
) -> tuple[Path, Path]:
    task, scorecard, runs = load_comparison_inputs(task_path, run_dir, baseline_root, root=root)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = build_comparison(
        task,
        scorecard,
        runs,
        generated_from={
            "run_dir": str(Path(run_dir)),
            "baseline_root": str(Path(baseline_root)),
            "out_dir": str(out),
        },
    )
    json_path = out / "comparison.json"
    markdown_path = out / "comparison.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(render_markdown(payload), encoding="utf-8")
    return json_path, markdown_path
