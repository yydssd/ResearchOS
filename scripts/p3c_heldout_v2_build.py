"""P3c held-out v2 packet builder: fresh 5-seed Supervisor runs, multi-DB merge.

Offline (0 API). Reuses the deterministic helpers from ``p3c_heldout_build`` but
merges five separate per-run bench databases into one held-out packet.

Stages: invalid filter -> dev double dedup (text OR evidence_id) -> cross-run
dedup -> risk tags / context window -> (gate) packet + blind duplicates.

Usage:
    # analysis only: write overlap_report.json + build_summary.json, no packet
    python scripts/p3c_heldout_v2_build.py analyze

    # commit packet only when gate passed (n >= 100)
    python scripts/p3c_heldout_v2_build.py build --dup-ratio 0.12 --seed 20261121
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import judge_report_support as jrs  # noqa: E402
import p3c_heldout_build as hb  # noqa: E402

MANIFEST = REPO_ROOT / "reports" / "bench-p8-seeds" / "_manifest" / "runs.json"
REPORT_ROOT = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v2" / "reports"
DEV_PACKET = REPO_ROOT / "docs" / "evaluation" / "p3c_expand" / "packet.json"
OUT_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v2"

MIN_CLAIM_WORDS = 15
MINORITY_TAGS = ("footnote", "trade-off", "qualifier", "table", "cross-source")
MIN_DUP_ORIGINAL_GAP = 10


def _load_plan() -> list[dict[str, Any]]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    plan: list[dict[str, Any]] = []
    for task_id, meta in sorted(manifest.items()):
        run_id = meta["run_id"]
        report_dir = REPORT_ROOT / run_id
        db_path = REPO_ROOT / "reports" / "bench-p8-seeds" / task_id / "bench.db"
        plan.append(
            {
                "task_id": task_id,
                "run_id": run_id,
                "report_dir": report_dir,
                "db_path": db_path,
                "db_budget": {
                    "llm_calls": meta["llm_calls"],
                    "input_tokens": meta["input_tokens"],
                    "output_tokens": meta["output_tokens"],
                    "total_tokens": meta["total_tokens"],
                    "usage_complete": meta["usage_complete"],
                    "scorecard_status": meta["scorecard_status"],
                    "run_status": meta["run_status"],
                },
            }
        )
    return plan


def _is_invalid(claim_text: str, evidence: dict[str, Any] | None) -> tuple[bool, str]:
    norm = hb.normalize_text(claim_text)
    if not norm:
        return True, "blank_claim"
    if len(norm.split()) < MIN_CLAIM_WORDS:
        return True, "too_short"
    if evidence is None:
        return True, "evidence_unresolved"
    if not str(evidence.get("evidence_text", "")).strip():
        return True, "evidence_empty"
    return False, ""


def collect(plan: list[dict[str, Any]]):
    """Build records per run; return (records, invalid_items, raw_count, per_run)."""
    records: list[dict[str, Any]] = []
    invalid_items: list[dict[str, Any]] = []
    per_run: dict[str, Any] = {}
    raw_count = 0

    for entry in plan:
        task_id, run_id = entry["task_id"], entry["run_id"]
        evidence = jrs.load_evidence(entry["db_path"])
        summary = json.loads((entry["report_dir"] / "summary.json").read_text(encoding="utf-8"))
        item = summary[task_id]
        md_path = entry["report_dir"] / f"{task_id}.md"
        findings = jrs.parse_report_markdown(md_path.read_text(encoding="utf-8"))
        raw_count += len(findings)
        kept_here = 0
        for finding in findings:
            ev = evidence.get(str(finding["evidence_id"]))
            bad, reason = _is_invalid(str(finding["claim_text"]), ev)
            if bad:
                invalid_items.append(
                    {
                        "task_id": task_id,
                        "run_id": run_id,
                        "report_index": finding["report_index"],
                        "claim_text": str(finding["claim_text"]),
                        "evidence_id": str(finding["evidence_id"]),
                        "reason": reason,
                    }
                )
                continue
            record = hb.record_from_finding(
                finding,
                ev,
                task_id=task_id,
                run_id=run_id,
                report_mode="extractive",
            )
            record["claim_id"] = f"ho2:{task_id}:{int(finding['report_index']):02d}"
            records.append(record)
            kept_here += 1
        per_run[task_id] = {
            "run_id": run_id,
            "raw_findings": len(findings),
            "after_invalid": kept_here,
            "summary_report_claim_count": item.get("report_claim_count"),
            "summary_verbatim_rate": item.get("report_verbatim_rate"),
        }
    return records, invalid_items, raw_count, per_run


def cross_dedup(records: list[dict[str, Any]]):
    """Drop repeated normalized text OR evidence_id across runs; first wins."""
    kept: list[dict[str, Any]] = []
    dups: list[dict[str, Any]] = []
    seen_text: dict[str, str] = {}
    seen_ev: dict[str, str] = {}
    for record in records:
        norm = hb.normalize_text(record["claim_text"])
        ev_id = str(record["evidence_id"])
        reasons: list[str] = []
        if norm in seen_text:
            reasons.append(f"cross_dup_text(first={seen_text[norm]})")
        if ev_id in seen_ev:
            reasons.append(f"cross_dup_evidence_id(first={seen_ev[ev_id]})")
        if reasons:
            dups.append(
                {
                    "claim_id": record["claim_id"],
                    "claim_text": record["claim_text"],
                    "evidence_id": ev_id,
                    "run_id": record["run_id"],
                    "task_id": record["task_id"],
                    "reasons": reasons,
                }
            )
            continue
        seen_text[norm] = record["claim_id"]
        seen_ev[ev_id] = record["claim_id"]
        kept.append(record)
    return kept, dups


def summarize(kept: list[dict[str, Any]]) -> dict[str, Any]:
    tag_counts: dict[str, int] = {}
    verbatim = 0
    minority = 0
    context_missing = 0
    sources: dict[str, int] = {}
    by_task: dict[str, int] = {}
    for claim in kept:
        for tag in claim["risk_tags"]:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        if "verbatim" in claim["risk_tags"]:
            verbatim += 1
        if any(t in claim["risk_tags"] for t in MINORITY_TAGS):
            minority += 1
        if claim.get("context_missing"):
            context_missing += 1
        src = claim["source_title"]
        sources[src] = sources.get(src, 0) + 1
        by_task[claim["task_id"]] = by_task.get(claim["task_id"], 0) + 1
    n = len(kept)
    return {
        "n": n,
        "by_task": dict(sorted(by_task.items())),
        "source_distribution": dict(sorted(sources.items(), key=lambda kv: -kv[1])),
        "risk_tag_counts": dict(sorted(tag_counts.items())),
        "verbatim_count": verbatim,
        "verbatim_rate": round(verbatim / n, 4) if n else 0.0,
        "minority_count": minority,
        "context_missing": context_missing,
    }


def run_pipeline() -> dict[str, Any]:
    plan = _load_plan()
    records, invalid_items, raw_count, per_run = collect(plan)

    dev_index = hb.load_dev_index(DEV_PACKET)
    after_invalid = len(records)
    kept_dev, overlaps = hb.dedup_against_dev(records, dev_index)

    text_hits = sum(1 for o in overlaps if "text_match" in o["reasons"])
    ev_hits = sum(1 for o in overlaps if "evidence_id_match" in o["reasons"])

    kept, cross_dups = cross_dedup(kept_dev)
    stats = summarize(kept)

    # Verify kept set has zero dev overlap on both paths.
    dev_text_kept = {hb.normalize_text(c["claim_text"]) for c in kept} & set(
        dev_index["by_text"].keys()
    )
    dev_ev_kept = {str(c["evidence_id"]) for c in kept} & set(
        dev_index["by_evidence"].keys()
    )

    stage_counts = {
        "raw_findings": raw_count,
        "invalid": len(invalid_items),
        "after_invalid": after_invalid,
        "dev_overlap": len(overlaps),
        "dev_text_only": text_hits,
        "dev_evidence_only": ev_hits,
        "cross_report_dup": len(cross_dups),
        "final_unique": stats["n"],
    }

    overlap = {
        "schema": "p3c-heldout-v2-overlap-v1",
        "dev_n": dev_index["count"],
        "stage_counts": stage_counts,
        "per_run": per_run,
        "invalid_items": invalid_items,
        "items": overlaps,
        "cross_dup_items": cross_dups,
        "kept_dev_text_overlap": len(dev_text_kept),
        "kept_dev_evidence_overlap": len(dev_ev_kept),
        "stats": stats,
        "budget": {
            e["task_id"]: e["db_budget"] for e in plan
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "overlap_report.json").write_text(
        json.dumps(overlap, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return overlap


def mint_dup_ids(
    kept: list[dict[str, Any]], duplicates: list[dict[str, Any]]
) -> dict[str, str]:
    """Mint new ``ho2:<task>:<NN>`` CSV ids for blind duplicates, continuing each
    task's index after its originals. Returns ``{new_id: original_id}``.
    """
    next_index: dict[str, int] = {}
    for claim in kept:
        task = claim["task_id"]
        next_index[task] = max(next_index.get(task, 0), int(claim["report_index"]))
    counters = {task: value + 1 for task, value in next_index.items()}
    mapping: dict[str, str] = {}
    for dup in sorted(duplicates, key=lambda d: d["claim_id"]):
        task = dup["task_id"]
        new_num = counters[task]
        counters[task] += 1
        new_id = f"ho2:{task}:{new_num:02d}"
        dup["claim_id"] = new_id
        mapping[new_id] = dup["duplicate_of"]
    return mapping


def shuffle_packet(
    claims: list[dict[str, Any]],
    mapping: dict[str, str],
    *,
    seed: int,
    min_gap: int = MIN_DUP_ORIGINAL_GAP,
    max_tries: int = 2000,
) -> tuple[list[dict[str, Any]], int]:
    """Deterministic shuffle. Constraints:

    - duplicate vs its original: row distance >= ``min_gap``;
    - no two duplicates adjacent (no block of repeats).

    Returns ``(shuffled_claims, effective_seed)``.
    """
    ids = [claim["claim_id"] for claim in claims]
    for attempt in range(max_tries):
        rng = random.Random(seed + attempt)
        order = list(range(len(claims)))
        rng.shuffle(order)
        position = {ids[old]: new for new, old in enumerate(order)}
        dup_positions = [position[new_id] for new_id in mapping]
        gap_ok = all(
            abs(position[new_id] - position[orig_id]) >= min_gap
            for new_id, orig_id in mapping.items()
        )
        adjacency_ok = not any(
            abs(a - b) == 1 for a, b in combinations(dup_positions, 2)
        )
        if gap_ok and adjacency_ok:
            return [claims[i] for i in order], seed + attempt
    raise RuntimeError("could not satisfy duplicate placement constraints")


def write_sheet_v2(claims: list[dict[str, Any]], out_dir: Path) -> None:
    """CSV writer that keeps the record's own claim_id (no duplicate masking)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "annotation_sheet.csv").open(
        "w", encoding="utf-8", newline=""
    ) as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "claim_id", "claim_text", "source_title", "evidence_text",
                "context_before", "context_sentence", "context_after",
                "label", "notes",
            ]
        )
        for claim in claims:
            writer.writerow(
                [
                    claim["claim_id"],
                    claim["claim_text"],
                    claim["source_title"],
                    claim["evidence_text"],
                    hb._csv_cell(claim.get("context_before")),
                    hb._csv_cell(claim.get("context_sentence")),
                    hb._csv_cell(claim.get("context_after")),
                    "",
                    "",
                ]
            )


def build_packet(
    overlap: dict[str, Any], *, dup_ratio: float, seed: int, shuffle_seed: int
) -> dict[str, Any]:
    plan = _load_plan()
    records, _invalid, _raw, _per_run = collect(plan)
    dev_index = hb.load_dev_index(DEV_PACKET)
    kept_dev, _overlaps = hb.dedup_against_dev(records, dev_index)
    kept, _cross = cross_dedup(kept_dev)

    duplicates = hb.select_blind_duplicates(kept, ratio=dup_ratio, seed=seed)
    mapping = mint_dup_ids(kept, duplicates)
    claims = kept + duplicates

    shuffled, effective_shuffle_seed = shuffle_packet(
        claims, mapping, seed=shuffle_seed
    )

    payload = {
        "schema": "report-citation-support-heldout-v2",
        "scope": "held-out report-level claim vs printed evidence citation; no labels included",
        "source_dbs": [str(e["db_path"].relative_to(REPO_ROOT)) for e in plan],
        "claims": shuffled,
    }
    (OUT_DIR / "packet.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_sheet_v2(shuffled, OUT_DIR)

    scan = hb.anti_leak_scan(shuffled)
    (OUT_DIR / "leak_scan.json").write_text(
        json.dumps(scan, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    stats = summarize(kept)
    return {
        "original_claims": len(kept),
        "blind_duplicates": len(duplicates),
        "csv_rows": len(shuffled),
        "dup_ratio": dup_ratio,
        "dup_selection_seed": seed,
        "shuffle_seed": effective_shuffle_seed,
        "dup_mapping": mapping,
        "mapping_location": [
            "build_summary.json:dup_mapping",
            "packet.json:claims[].duplicate_of",
        ],
        "stats_basis": "originals_only",
        "risk_tag_counts": stats["risk_tag_counts"],
        "minority_count": stats["minority_count"],
        "verbatim_count": stats["verbatim_count"],
        "verbatim_rate": stats["verbatim_rate"],
        "context_missing": stats["context_missing"],
        "leak_scan": scan,
    }


TAG_NOTES = {
    "footnote": "含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。",
    "trade-off": "代价/折中表述；核对 claim 是否把退化或代价写成纯收益。",
    "qualifier": "前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。",
    "table": "复述表/图编号或表内数值；核对行列设定、数字与 claim 是否一致。",
    "cross-source": "报告所印标题与证据来源不一致；核对证据是否真来自 claim 所指来源。",
    "verbatim": "近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。",
}

REVIEW_BOUNDARIES = [
    ("`supported`", "所引证据直接蕴含 claim 原文，包括关键数值、条件与比较对象。"),
    ("`partial`", "证据只支持 claim 的一部分、较弱版本，或 claim 追加了一个未被证据覆盖的条件/限定/比较。"),
    ("`unsupported`", "证据与 claim 矛盾、无关，或未提供 claim 所断言的事实。"),
    ("`unclear`", "证据本身含糊、残缺、截断或无法读懂；证据清楚而结论不认同，不应使用本类。"),
]

REVIEW_PITFALLS = [
    "**限定语（qualifier / condition / comparison）**：数据集、噪声等级、比较对象、时间范围等条件若未被证据覆盖，整体不能判 supported；只覆盖主干事实记 partial。",
    "**脚注与引用编号**：`[n]` 是出处指针，不等于事实支持；核对编号指向的方法/数据集与 claim 是否一致，编号转写错误按 partial/unsupported 处理。",
    "**跨设定泛化**：证据来自某一数据集/设定，claim 把结论推广到其他数据集、任务或方法族；范围扩大而证据未覆盖时记 partial 或 unsupported。",
    "**近逐字**：claim 几乎照抄证据时，仍要逐字核对被改动的实体、数值、单位与比较对象；近逐字不自动等于 supported。",
]


def _truncate(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def write_review() -> None:
    payload = json.loads((OUT_DIR / "packet.json").read_text(encoding="utf-8"))
    claims = [c for c in payload["claims"] if not c.get("duplicate_of")]
    by_task: dict[str, list[dict[str, Any]]] = {}
    for claim in claims:
        by_task.setdefault(claim["task_id"], []).append(claim)

    lines: list[str] = [
        "# P3c Held-out v2 标注复核表（report-level，盲标）",
        "",
        "> 本包由 `scripts/p3c_heldout_v2_build.py` 离线生成，**不含任何既有判官/人工标签**。",
        "> 标签取值：`supported` / `partial` / `unsupported` / `unclear`（仅为口径定义，表内未预填）。",
        "",
        "## 标签定义（四类边界）",
        "",
    ]
    for label, definition in REVIEW_BOUNDARIES:
        lines.append(f"- **{label}**：{definition}")
    lines.extend(["", "## 四条易错类型", ""])
    for pitfall in REVIEW_PITFALLS:
        lines.append(f"{pitfall}")

    lines.extend(["", "## 逐条快速预览", ""])
    for task_id in sorted(by_task):
        rows = by_task[task_id]
        lines.append(f"### {task_id}（{len(rows)}）")
        lines.append("")
        lines.append("| claim_id | mode | claim | source |")
        lines.append("|---|---|---|---|")
        for claim in rows:
            lines.append(
                "| {id} | {mode} | {claim} | {src} |".format(
                    id=claim["claim_id"],
                    mode=claim["report_mode"],
                    claim=_truncate(claim["claim_text"], 90).replace("|", "/"),
                    src=_truncate(claim["source_title"], 40).replace("|", "/"),
                )
            )
        lines.append("")

    lines.extend(["## 争议预判清单（仅列可疑点，不是答案）", "",
                  "下列条目由确定性风险标记筛出，提示容易在四类标签之间摇摆；**标注时仍须独立判定，本清单不预设标签**。", "",
                  "| claim_id | 触发标记 | 可疑点 |", "|---|---|---|"])
    for claim in claims:
        tags = claim["risk_tags"]
        if not tags and not claim.get("context_missing"):
            continue
        notes = [TAG_NOTES[t] for t in tags if t in TAG_NOTES]
        if claim.get("context_missing"):
            notes.append("证据句未能在源 chunk 中定位，上下文前后句缺失；先核对证据文本本身是否完整可读。")
        lines.append(
            "| {id} | {tags} | {note} |".format(
                id=claim["claim_id"],
                tags=", ".join(tags) if tags else "context_missing",
                note="；".join(notes),
            )
        )

    lines.extend(
        [
            "",
            "## 标注完成后如何复核",
            "",
            "1. 在 `annotation_sheet.csv` 的空 `label` 列回填四类之一；`notes` 仅在非 supported 时写明具体差距（缺数值/缺条件/实体不符/范围不符/证据残缺）。",
            "2. 校验：每条 `claim_id` 有且仅有一个标签；取值必须在四类之内；无空项、无重复 id。",
            "3. 抽查 10% 条目二次判定，记录前后不一致项；partial/unsupported/unclear 条目必须能在 `source_excerpt` 中指出具体差距位置。",
            "4. 盲重复行用于一致性复检：同一条目的两次判定应一致。复核完成后再进入主流程；本阶段不调用判官、不提交结果。",
            "",
        ]
    )
    (OUT_DIR / "annotation_review.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("analyze")
    p_build = sub.add_parser("build")
    p_build.add_argument("--dup-ratio", type=float, default=0.12)
    p_build.add_argument("--seed", type=int, default=20261121)
    p_build.add_argument("--shuffle-seed", type=int, default=20261121)
    args = parser.parse_args(argv)

    overlap = run_pipeline()
    stats = overlap["stats"]
    print(json.dumps({"stage_counts": overlap["stage_counts"], "stats": stats},
                     ensure_ascii=False, indent=2))

    if args.command == "build":
        if stats["n"] < 100:
            print("GATE FAIL: n < 100; packet not written.", file=sys.stderr)
            return 1
        summary = build_packet(
            overlap,
            dup_ratio=args.dup_ratio,
            seed=args.seed,
            shuffle_seed=args.shuffle_seed,
        )
        write_review()
        (OUT_DIR / "build_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
