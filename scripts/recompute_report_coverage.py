"""Offline recompute of report-level critical-fact coverage (exact + loose).

Reads the frozen P3b packet (``judge_A.json``) and the benchmark task files,
then recomputes per-fact exact phrase coverage and paraphrase-robust loose
coverage without touching the database or the network.  Source identity is
checked through a title-only shim because the packet carries only the printed
citation's source title (doi/arxiv_id are None).

The loose path reuses the shared ``loose_fact_details`` helper so this JSON
stays the same shape as the in-pipeline metric.  This is a coverage proxy,
not a semantic support judgment.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from research_os.benchmark.metrics import loose_fact_details, normalize_match_text
from research_os.benchmark.tasks import REPO_ROOT, load_tasks, source_matches

DEFAULT_PACKET = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "judge_A.json"
DEFAULT_TASKS = REPO_ROOT / "benchmarks" / "tasks"
DEFAULT_OUT = REPO_ROOT / "reports" / "p8-closeout-p3c"

LOOSE_COVERAGE_NOTE = (
    "paraphrase-robust coverage proxy (all numbers + one anchor term + named "
    "source); not a semantic support judgment"
)


def _source_shim(title: str) -> SimpleNamespace:
    return SimpleNamespace(title=title, doi=None, arxiv_id=None)


def _exact_fact(
    fact: Any, spec: Any, claims: list[dict[str, Any]]
) -> tuple[bool, list[str], str]:
    phrases = [normalize_match_text(phrase) for phrase in fact.must_match]
    phrases = [phrase for phrase in phrases if phrase]
    candidates = [
        claim
        for claim in claims
        if all(phrase in normalize_match_text(claim["claim_text"]) for phrase in phrases)
    ]
    if not candidates:
        return False, [], "no report claim contains all required phrases"
    matched_ids = [
        claim["claim_id"]
        for claim in candidates
        if source_matches(spec, _source_shim(str(claim["source_title"])))
    ]
    if not matched_ids:
        return (
            False,
            [c["claim_id"] for c in candidates],
            f"matching claim's cited evidence does not come from {fact.source_key}",
        )
    return True, matched_ids, "all required phrases present in a claim backed by the named source"


def _coverage_block(covered: int, total: int) -> dict[str, Any]:
    value = round(covered / total, 4) if total else None
    return {"covered": covered, "total": total, "value": value}


def recompute(
    packet_path: Path, tasks_dir: Path
) -> dict[str, Any]:
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    packet_claims = packet["claims"]
    claims_by_task: dict[str, list[dict[str, Any]]] = {}
    for claim in packet_claims:
        claims_by_task.setdefault(str(claim["task_id"]), []).append(claim)

    tasks = {task.id: task for task in load_tasks(tasks_dir, root=REPO_ROOT)}
    task_results: list[dict[str, Any]] = []
    missing_spec: list[str] = []
    total_claims = 0
    total_facts = 0
    exact_total = 0
    loose_total = 0

    for task_id in sorted(claims_by_task):
        task = tasks.get(task_id)
        if task is None:
            raise KeyError(f"packet task {task_id!r} not found in {tasks_dir}")
        claims = claims_by_task[task_id]
        total_claims += len(claims)
        fact_entries: list[dict[str, Any]] = []
        for fact in task.critical_facts:
            spec = task.source(fact.source_key)
            source_flags = [
                source_matches(spec, _source_shim(str(claim["source_title"])))
                for claim in claims
            ]
            loose = loose_fact_details(
                fact,
                [
                    (str(claim["claim_id"]), str(claim["claim_text"]), source_flag)
                    for claim, source_flag in zip(claims, source_flags)
                ],
            )
            exact_ok, exact_ids, exact_reason = _exact_fact(fact, spec, claims)
            if fact.loose_match is None:
                missing_spec.append(f"{task_id}:{fact.id}")
            fact_entries.append(
                {
                    **loose,
                    "exact": exact_ok,
                    "loose": loose["covered"],
                    "exact_claim_ids": exact_ids,
                    "exact_reason": exact_reason,
                }
            )

        exact_covered = sum(1 for entry in fact_entries if entry["exact"])
        loose_covered = sum(1 for entry in fact_entries if entry["loose"])
        total_facts += len(fact_entries)
        exact_total += exact_covered
        loose_total += loose_covered
        task_results.append(
            {
                "task_id": task_id,
                "claim_count": len(claims),
                "facts": fact_entries,
                "exact": _coverage_block(exact_covered, len(fact_entries)),
                "loose": _coverage_block(loose_covered, len(fact_entries)),
            }
        )

    return {
        "schema": "p3c-report-coverage-v1",
        "packet": str(packet_path),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "tasks": task_results,
        "totals": {
            "tasks": len(task_results),
            "claims": total_claims,
            "facts": total_facts,
            "exact": _coverage_block(exact_total, total_facts),
            "loose": _coverage_block(loose_total, total_facts),
            "tasks_missing_loose_spec": missing_spec,
        },
    }


def render_markdown(coverage: dict[str, Any]) -> str:
    lines = [
        "# P3c report-level coverage 复算（exact / loose，离线）",
        "",
        "| task | claims | exact | loose |",
        "|---|---:|---:|---:|",
    ]
    for task in coverage["tasks"]:
        lines.append(
            f"| {task['task_id']} | {task['claim_count']} | "
            f"{task['exact']['covered']}/{task['exact']['total']} "
            f"({task['exact']['value']:.4f}) | "
            f"{task['loose']['covered']}/{task['loose']['total']} "
            f"({task['loose']['value']:.4f}) |"
        )
    totals = coverage["totals"]
    lines.append(
        f"| **合计** | {totals['claims']} | "
        f"**{totals['exact']['covered']}/{totals['exact']['total']}** "
        f"({totals['exact']['value']:.4f}) | "
        f"**{totals['loose']['covered']}/{totals['loose']['total']}** "
        f"({totals['loose']['value']:.4f}) |"
    )
    lines += [
        "",
        "## 口径限制",
        "",
        "- **exact 为主指标；loose 为副指标（诊断）**：loose 不替代 exact，不称为语义支持，也不用于升级 `report_citation_support`。",
        "- 本 packet 只含报告实际印出的那一条引文；每条 claim 的来源判定只能用所印引文的标题（doi / arxiv_id 为空，走 title 归一比对）。",
        "- exact：`must_match` 全部短语在 claim 归一化文本中全子串命中，且来源匹配。",
        f"- loose：{LOOSE_COVERAGE_NOTE}。",
        "- 本复算不读数据库、不联网，也不做语义支持判定；`report_citation_support` 状态不变。",
    ]
    if totals["tasks_missing_loose_spec"]:
        lines.append(
            f"- 缺 loose_match 规格的 fact：{', '.join(totals['tasks_missing_loose_spec'])}"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    coverage = recompute(args.packet, args.tasks)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "coverage.json").write_text(
        json.dumps(coverage, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (args.out / "coverage.md").write_text(render_markdown(coverage), encoding="utf-8")
    print(json.dumps(coverage["totals"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
