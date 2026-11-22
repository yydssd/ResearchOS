#!/usr/bin/env python
"""Recompute P8 round4 USD cost from recorded token usage and a committed price table.

This is an offline, read-only pass. It does not mutate the original evidence or
scorecard, and it never treats a missing price as zero.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from research_os.pricing import (
    estimate_cost_usd,
    load_price_table,
    model_entry,
    sha256_file,
)

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = DEFAULT_ROOT / "reports" / "p8-closeout-p8-real" / "evidence.json"
DEFAULT_PRICE_TABLE = DEFAULT_ROOT / "config" / "pricing" / "deepseek_2026-09-10.json"
DEFAULT_OUT = DEFAULT_ROOT / "reports" / "p8-closeout-cost"


def recompute(
    evidence_path: Path,
    price_table_path: Path,
    *,
    model: str,
    tier: str,
    cache: str,
    tier_basis: str = "explicit tier supplied by the caller",
    run_generated_at: str | None = None,
) -> dict[str, Any]:
    evidence_bytes = evidence_path.read_bytes()
    evidence = json.loads(evidence_bytes.decode("utf-8"))
    table = load_price_table(price_table_path)
    tasks = evidence.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("evidence.tasks must be a non-empty list")

    rows: list[dict[str, Any]] = []
    for task in tasks:
        input_tokens = task.get("input_tokens")
        output_tokens = task.get("output_tokens")
        if not isinstance(input_tokens, int) or not isinstance(output_tokens, int):
            raise ValueError(f"{task.get('task_id')}: token counts must be integers")
        cost = estimate_cost_usd(
            table,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            tier=tier,
            cache=cache,
        )
        rows.append(
            {
                "task_id": task["task_id"],
                "run_id": task["run_id"],
                "llm_calls": task.get("llm_calls"),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
                "cost_usd": cost,
            }
        )

    total_input = sum(row["input_tokens"] for row in rows)
    total_output = sum(row["output_tokens"] for row in rows)
    total_cost = estimate_cost_usd(
        table,
        model=model,
        input_tokens=total_input,
        output_tokens=total_output,
        tier=tier,
        cache=cache,
    )
    sum_of_rounded_task_costs = round(sum(row["cost_usd"] for row in rows), 6)

    def _cost_at(bound_tier: str, bound_cache: str) -> float:
        return estimate_cost_usd(
            table,
            model=model,
            input_tokens=total_input,
            output_tokens=total_output,
            tier=bound_tier,
            cache=bound_cache,
        )

    lower = _cost_at("off_peak", "hit")
    upper = _cost_at("peak", "miss")

    entry = model_entry(table, model)
    return {
        "schema": "p8-cost-usd-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "evidence": str(evidence_path.relative_to(DEFAULT_ROOT)).replace("\\", "/"),
        "evidence_sha256": sha256_file(evidence_path),
        "price_table": str(price_table_path.relative_to(DEFAULT_ROOT)).replace("\\", "/"),
        "price_table_sha256": sha256_file(price_table_path),
        "provider": table.get("provider"),
        "model": model,
        "model_version": entry.get("model_version"),
        "currency": "USD",
        "unit": "per_million_tokens",
        "tier": tier,
        "tier_basis": tier_basis,
        "run_generated_at": run_generated_at or evidence.get("generated_at"),
        "cache": cache,
        "cost_usd_status": "MEASURED_ESTIMATE",
        "source_url": table.get("source_url"),
        "effective_date": table.get("effective_date"),
        "task_count": len(rows),
        "tasks": rows,
        "totals": {
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "cost_usd": total_cost,
        },
        "rounding": {
            "sum_of_rounded_task_costs_usd": sum_of_rounded_task_costs,
            "note": "total is computed from aggregate tokens, so it can differ by <$0.000001 from summing per-task rounded rows",
        },
        "cost_usd_bounds": {
            "lower_off_peak_cache_hit": lower,
            "upper_peak_cache_miss": upper,
            "note": "range covers off-peak/cache-hit to peak/cache-miss list prices; the point estimate uses the stated tier/cache assumption",
        },
        "notes": [
            "List-price estimate, not an invoice. DeepSeek usage records do not expose cache-hit telemetry here, so cache_miss is the conservative default.",
            "Tier is explicit and must be justified from the recorded run time; this script never infers a tier from the current clock.",
            "The original evidence.json and scorecard.json are not modified; this report is an additive audit artifact.",
        ],
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# P8 round4 cost_usd（实价口径估算）",
        "",
        f"- 模型：`{report['model']}`（{report['model_version']}）",
        f"- 价格表：`{report['price_table']}`，sha256 `{report['price_table_sha256']}`",
        f"- 价格来源：{report['source_url']}（生效 {report['effective_date']}）",
        f"- 计费假设：`{report['tier']}` / `cache_{report['cache']}`",
        f"- 时段依据：{report['tier_basis']}",
        f"- 原始记录时间：`{report.get('run_generated_at')}`",
        f"- 口径：**{report['cost_usd_status']}**（官方 list price 估算，不是账单）",
        f"- 记录：{report['task_count']} 个 run，{report['totals']['total_tokens']:,} tokens",
        f"- **合计：${report['totals']['cost_usd']:.6f}**",
        "",
        "| task | run | input | output | total | cost_usd |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in report["tasks"]:
        lines.append(
            f"| {row['task_id']} | `{row['run_id']}` | {row['input_tokens']:,} | "
            f"{row['output_tokens']:,} | {row['total_tokens']:,} | ${row['cost_usd']:.6f} |"
        )
    bounds = report["cost_usd_bounds"]
    lines.extend(
        [
            "",
            "## 区间",
            "",
            f"- 下限（off-peak / cache-hit）：${bounds['lower_off_peak_cache_hit']:.6f}",
            f"- 上限（peak / cache-miss）：${bounds['upper_peak_cache_miss']:.6f}",
            f"- {bounds['note']}",
            "",
            "## 边界",
            "",
            *[f"- {note}" for note in report["notes"]],
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--price-table", type=Path, default=DEFAULT_PRICE_TABLE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--tier", choices=("peak", "off_peak"), default="off_peak")
    parser.add_argument("--cache", choices=("hit", "miss"), default="miss")
    parser.add_argument(
        "--tier-basis",
        default="explicit tier supplied by the caller",
        help="human-readable justification for the tier, e.g. the recorded run timestamp",
    )
    parser.add_argument(
        "--run-generated-at",
        default=None,
        help="recorded run timestamp from scorecard.json; used only as provenance",
    )
    args = parser.parse_args(argv)

    report = recompute(
        args.evidence,
        args.price_table,
        model=args.model,
        tier=args.tier,
        cache=args.cache,
        tier_basis=args.tier_basis,
        run_generated_at=args.run_generated_at,
    )
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "cost.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.out / "cost.md").write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps(report["totals"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
