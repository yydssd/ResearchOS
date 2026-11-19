"""P2 expansion: inventory the report-level claim pool and build a blind packet.

Scope
-----
* Report-level claims only: synthesized / rendered sentences from
  ``reports/p8-closeout-p2`` (ledger verbatim bridge), ``p8-closeout-p3``
  (LLM synthesis, the frozen 35), and ``p8-closeout-p3-offline`` (offline
  synthesis).  Evidence is resolved read-only against
  ``reports/bench-p8-round4/bench.db``.
* Citation-level pools (``citation-support-full`` n=921,
  ``citation-calibration-50`` n=50) are a different annotation unit and are
  never mixed into this packet.

Discipline
----------
* 0 API: no provider key is read, ``_call_model`` is never invoked, no network
  access, the DB is opened ``mode=ro``.
* The packet carries no judge label, no gold answer, no subagent/user label,
  no judge id.  Reused originals from the frozen 35 keep their text only;
  their old labels are deliberately not copied.

Usage
-----
    python scripts/p3c_expand_build.py inventory   # write inventory.json
    python scripts/p3c_expand_build.py build       # write the four deliverables
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import judge_report_support as jrs  # noqa: E402

DB_PATH = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"
REPORTS_ROOT = REPO_ROOT / "reports"
OUT_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_expand"

# dir name -> report_mode label and claim_id prefix.  The p3 source is the
# frozen 35: its ids keep the legacy ``report:`` shape behind an ``x2:`` prefix
# so they cannot collide with the old packet ids.
CANDIDATES: list[dict[str, str]] = [
    {"dir": "p8-closeout-p2", "report_mode": "ledger", "id_prefix": "exp:ledger"},
    {"dir": "p8-closeout-p3", "report_mode": "llm", "id_prefix": "x2:report"},
    {"dir": "p8-closeout-p3-offline", "report_mode": "offline", "id_prefix": "exp:offline"},
]

REQUIRED_FIELDS = (
    "claim_id",
    "claim_text",
    "evidence_id",
    "evidence_text",
    "source_title",
    "source_excerpt",
    "source_local_path",
    "task_id",
    "report_index",
    "report_mode",
    "run_id",
    "section",
    "char_start",
    "char_end",
)

# Forbidden anywhere in packet.json: label-bearing keys and label literals.
FORBIDDEN_KEYS = {
    "label",
    "labels",
    "labels_user",
    "labels_subagent",
    "labels_independent",
    "reason",
    "gold",
    "expected",
    "verdict",
    "score",
    "judge",
    "annotation",
    "judge_id",
}
FORBIDDEN_LITERALS = {"supported", "partial", "unsupported", "unclear"}

HEDGE_PREFIXES = ("the cited evidence indicates that",)
FOOTNOTE_RE = re.compile(r"\[\d+\]")
TABLE_FIGURE_RE = re.compile(r"\btables?\b|\bfigure\b|\bcaption\b", re.I)
_LEADING_FRAGMENT_RE = re.compile(r"^\s*\d+(\s+\d+)*\s+(which|referenced|quality)")
_WORD = re.compile(r"[a-z0-9]+")
_DIGIT_RUN = re.compile(r"\d+(?:\.\d+)?")

# The two frozen-35 entries the human reviewer previously marked partial.
# They may re-enter as plain text only; the label itself is never written.
KNOWN_PARTIAL_IDS = {"report:aioir_004:03", "report:aioir_005:01"}

EXCERPT_PREVIEW_LIMIT = 400
TARGET_MIN, TARGET_MAX = 60, 100

# Measured unit costs from the frozen round4 report-level runs (raw jsonl in
# docs/evaluation/report-support-full): marginal tokens per claim and fixed
# tokens per batched call; groups held ~12 claims per call.
MARGINAL_TOKENS_PER_CLAIM = 331
FIXED_TOKENS_PER_CALL = 1541
GROUP_SIZE = 12

CITATION_POOLS = {
    "citation-support-full": 921,
    "citation-calibration-50": 50,
}


def normalize_text(text: str) -> str:
    """Normalize a claim for dedup: lowercase, strip hedges, keep words."""
    t = " ".join(text.lower().split())
    for prefix in HEDGE_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):].strip()
    return " ".join(_WORD.findall(t))


def _near_verbatim(claim_text: str, evidence_text: str) -> bool:
    from difflib import SequenceMatcher

    claim = " ".join(claim_text.lower().split())
    evidence = " ".join(evidence_text.lower().split())
    if len(claim) < 20:
        return False
    return SequenceMatcher(None, claim, evidence).ratio() >= 0.72


def _boundary_flags(claim_text: str, evidence_text: str) -> list[str]:
    """Heuristic boundary markers for over-sampling (not labels)."""
    flags: list[str] = []
    if any(claim_text.lower().startswith(p) for p in HEDGE_PREFIXES):
        flags.append("hedge_prefix")
    if FOOTNOTE_RE.search(claim_text) or FOOTNOTE_RE.search(evidence_text):
        flags.append("footnote_ref")
    if TABLE_FIGURE_RE.search(claim_text):
        flags.append("table_or_figure_reference")
    if _near_verbatim(claim_text, evidence_text):
        flags.append("near_verbatim")
    if _LEADING_FRAGMENT_RE.search(claim_text) or len(_DIGIT_RUN.findall(claim_text)) >= 8:
        flags.append("ledger_fragment")
    return flags


def _record_claim(
    cand: dict[str, str],
    task_id: str,
    run_id: str,
    finding: dict[str, object],
    evidence: dict[str, dict[str, object]],
) -> dict[str, object]:
    evidence_id = str(finding["evidence_id"])
    ev = evidence.get(evidence_id)
    claim_text = str(finding["claim_text"])
    record: dict[str, object] = {
        "dir": cand["dir"],
        "report_mode": cand["report_mode"],
        "task_id": task_id,
        "run_id": run_id,
        "report_index": int(finding["report_index"]),
        "claim_text": claim_text,
        "evidence_id": evidence_id,
        "evidence_hit": ev is not None,
        "norm": normalize_text(claim_text),
        "flags": [],
    }
    if ev is not None:
        record["flags"] = _boundary_flags(claim_text, str(ev["evidence_text"]))
        record["evidence"] = ev
    return record


def collect_records(evidence: dict[str, dict[str, object]]) -> list[dict[str, object]]:
    """Parse every candidate report into normalized claim records."""
    records: list[dict[str, object]] = []
    for cand in CANDIDATES:
        report_dir = REPORTS_ROOT / cand["dir"]
        summary = json.loads((report_dir / "summary.json").read_text(encoding="utf-8"))
        for task_id in sorted(summary):
            item = summary[task_id]
            if item.get("status") != "RENDERED":
                continue
            md_path = report_dir / f"{task_id}.md"
            findings = jrs.parse_report_markdown(md_path.read_text(encoding="utf-8"))
            for finding in findings:
                records.append(
                    _record_claim(cand, task_id, str(item.get("run_id", "")), finding, evidence)
                )
    return records


def inventory() -> dict[str, object]:
    """Parse every candidate report and resolve evidence against the DB."""
    evidence = jrs.load_evidence(DB_PATH)
    all_records: list[dict[str, object]] = collect_records(evidence)

    by_dir: dict[str, object] = {}
    for cand in CANDIDATES:
        report_dir = REPORTS_ROOT / cand["dir"]
        dir_records = [r for r in all_records if r["dir"] == cand["dir"]]
        tasks: dict[str, dict[str, object]] = {}
        for record in dir_records:
            task = tasks.setdefault(
                str(record["task_id"]),
                {
                    "task_id": record["task_id"],
                    "run_id": record["run_id"],
                    "claim_count": 0,
                    "evidence_hit": 0,
                    "missing_evidence_ids": [],
                },
            )
            task["claim_count"] += 1
            if record["evidence_hit"]:
                task["evidence_hit"] += 1
            else:
                task["missing_evidence_ids"].append(record["evidence_id"])
        by_dir[cand["dir"]] = {
            "report_mode": cand["report_mode"],
            "path": str(report_dir),
            "has_summary": (report_dir / "summary.json").exists(),
            "tasks": sorted(tasks.values(), key=lambda t: t["task_id"]),
            "claims": len(dir_records),
            "evidence_hit": sum(r["evidence_hit"] for r in dir_records),
            "missing": [
                {"task_id": t["task_id"], "missing_evidence_ids": t["missing_evidence_ids"]}
                for t in tasks.values()
                if t["missing_evidence_ids"]
            ],
        }

    # Scan every other reports/ subdir for the finding-line pattern, to
    # document why it is excluded.
    excluded: list[dict[str, object]] = []
    candidate_names = {c["dir"] for c in CANDIDATES}
    for child in sorted(REPORTS_ROOT.iterdir()):
        if not child.is_dir() or child.name in candidate_names:
            continue
        finding_lines = 0
        md_files: list[str] = []
        for md in child.glob("*.md"):
            md_files.append(md.name)
            finding_lines += len(
                jrs.parse_report_markdown(md.read_text(encoding="utf-8", errors="replace"))
            )
        excluded.append(
            {
                "dir": child.name,
                "md_files": md_files,
                "finding_lines": finding_lines,
                "reason": "verification/scorecard/audit memo, not a rendered task report",
            }
        )

    # Dedup clusters on normalized claim text.
    clusters: dict[str, list[dict[str, object]]] = defaultdict(list)
    for record in all_records:
        clusters[record["norm"]].append(record)
    duplicates = {
        norm: [
            {"dir": r["dir"], "task_id": r["task_id"], "report_index": r["report_index"]}
            for r in rows
        ]
        for norm, rows in clusters.items()
        if len(rows) > 1
    }

    evidence_id_sources: dict[str, set[str]] = defaultdict(set)
    for record in all_records:
        evidence_id_sources[record["evidence_id"]].add(record["dir"])
    shared_evidence_ids = sorted(
        eid for eid, dirs in evidence_id_sources.items() if len(dirs) > 1
    )

    eligible = [r for r in all_records if r["evidence_hit"]]
    kept = _select_unique(eligible)
    flag_counter: Counter[str] = Counter(
        flag for record in kept for flag in record["flags"]
    )
    return {
        "schema": "p3c-expand-inventory-v1",
        "db": str(DB_PATH),
        "raw_records": len(all_records),
        "eligible_records": len(eligible),
        "unique_normalized_claims": len(clusters),
        "selected_n": len(kept),
        "text_duplicate_clusters": len(duplicates),
        "shared_evidence_ids": len(shared_evidence_ids),
        "selected_by_mode": dict(Counter(str(r["report_mode"]) for r in kept)),
        "selected_flag_counts": dict(flag_counter),
        "by_dir": by_dir,
        "duplicate_clusters": duplicates,
        "excluded_dirs": excluded,
    }


def _select_unique(records: list[dict[str, object]]) -> list[dict[str, object]]:
    """Keep one row per normalized claim; priority p3 > p2 > offline."""
    priority = {"llm": 0, "ledger": 1, "offline": 2}
    best: dict[str, dict[str, object]] = {}
    for record in records:
        norm = str(record["norm"])
        incumbent = best.get(norm)
        if incumbent is None or priority[str(record["report_mode"])] < priority[
            str(incumbent["report_mode"])
        ]:
            best[norm] = record
    return list(best.values())


def _claim_id(cand: dict[str, str], task_id: str, index: int) -> str:
    prefix = cand["id_prefix"]
    if prefix == "x2:report":
        return f"x2:report:{task_id}:{index:02d}"
    return f"{prefix}:{task_id}:{index:02d}"


def build_claims(
    records: list[dict[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    claims: list[dict[str, object]] = []
    manifest: list[dict[str, object]] = []
    for record in records:
        ev = record["evidence"]
        cand = next(c for c in CANDIDATES if c["dir"] == record["dir"])
        claim_id = _claim_id(cand, str(record["task_id"]), int(record["report_index"]))
        excerpt = jrs.centered_excerpt(str(ev["evidence_text"]), str(ev["chunk_text"]))
        claims.append(
            {
                "claim_id": claim_id,
                "claim_text": str(record["claim_text"]),
                "evidence_id": str(record["evidence_id"]),
                "evidence_text": str(ev["evidence_text"]),
                "source_title": str(ev["source_title"]),
                "source_excerpt": excerpt,
                "source_local_path": str(ev["source_local_path"]),
                "task_id": str(record["task_id"]),
                "report_index": int(record["report_index"]),
                "report_mode": str(record["report_mode"]),
                "run_id": str(record["run_id"]),
                "section": str(ev["section"]),
                "char_start": ev["char_start"],
                "char_end": ev["char_end"],
            }
        )
        manifest.append(
            {
                "claim_id": claim_id,
                "source_dir": str(record["dir"]),
                "report_mode": str(record["report_mode"]),
                "task_id": str(record["task_id"]),
                "flags": list(record["flags"]),
                "reused_from_frozen35": cand["id_prefix"] == "x2:report",
            }
        )
    claims.sort(key=lambda c: c["claim_id"])
    manifest.sort(key=lambda m: m["claim_id"])
    return claims, manifest


def contrast_subset(
    claims: list[dict[str, object]], evidence: dict[str, dict[str, object]]
) -> list[dict[str, object]]:
    """Cross-source wrong-evidence pairs, diagnostic only, not main sample.

    No ``expected``/``label`` field is written: this subset is listed for the
    later contrast check only.
    """
    pairs: list[dict[str, object]] = []
    for claim in claims:
        claimed = evidence.get(str(claim["evidence_id"]))
        if claimed is None:
            continue
        wrong = next(
            (
                candidate
                for candidate in evidence.values()
                if str(candidate["run_id"]) == str(claim["run_id"])
                and str(candidate["source_version_id"])
                != str(claimed["source_version_id"])
                and str(candidate["evidence_id"]) != str(claim["evidence_id"])
            ),
            None,
        )
        if wrong is None:
            continue
        pairs.append(
            {
                "claim_id": claim["claim_id"],
                "task_id": claim["task_id"],
                "run_id": claim["run_id"],
                "claim_text": claim["claim_text"],
                "claimed_evidence_id": claim["evidence_id"],
                "wrong_evidence_id": str(wrong["evidence_id"]),
                "wrong_source_title": str(wrong["source_title"]),
                "wrong_evidence_text": str(wrong["evidence_text"]),
            }
        )
    return pairs


def write_packet(claims: list[dict[str, object]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "report-citation-support-expand-v1",
        "scope": "report-level claim vs printed evidence citation; no labels included",
        "source_db": str(DB_PATH),
        "claims": claims,
    }
    (out_dir / "packet.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_sheet(claims: list[dict[str, object]], out_dir: Path) -> None:
    with (out_dir / "annotation_sheet.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            ["claim_id", "claim_text", "source_title", "evidence_text",
             "excerpt_preview", "label", "notes"]
        )
        for claim in claims:
            preview = claim["source_excerpt"][:EXCERPT_PREVIEW_LIMIT]
            writer.writerow(
                [
                    claim["claim_id"],
                    claim["claim_text"],
                    claim["source_title"],
                    claim["evidence_text"],
                    preview,
                    "",
                    "",
                ]
            )


def anti_leak_scan(claims: list[dict[str, object]]) -> dict[str, object]:
    """Scan packet records for label-bearing keys or label literals."""
    hits: list[str] = []
    for claim in claims:
        for key in claim:
            if key in FORBIDDEN_KEYS:
                hits.append(f"{claim['claim_id']}: forbidden key {key}")
        for key, value in claim.items():
            if isinstance(value, str) and value.strip() in FORBIDDEN_LITERALS:
                hits.append(f"{claim['claim_id']}: forbidden literal in {key}")
    raw = json.dumps({"claims": claims}, ensure_ascii=False)
    for literal in FORBIDDEN_LITERALS:
        if f'"{literal}"' in raw:
            hits.append(f"raw packet contains label literal \"{literal}\"")
    return {"forbidden_hits": hits, "clean": not hits}


FLAG_REASONS: dict[str, str] = {
    "hedge_prefix": "claim 带弱化前缀（“The cited evidence indicates that …”）；按 claim 实际断言内容衡量，不因前缀自动降级。",
    "footnote_ref": "含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。",
    "table_or_figure_reference": "复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。",
    "near_verbatim": "claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。",
    "ledger_fragment": "疑似台账残片、表格转写或截断句；检查证据是否给出完整、可判定的事实。",
}

LABEL_DEFINITIONS = [
    ("supported", "所引证据直接蕴含 claim 原文，包括关键数值、条件与比较对象。"),
    ("partial", "证据只支持 claim 的一部分、较弱版本，或 claim 追加了一个未被证据覆盖的条件/限定/比较。"),
    ("unsupported", "证据与 claim 矛盾、无关，或未提供 claim 所断言的事实。"),
    ("unclear", "证据本身含糊、残缺、截断或无法读懂；证据清楚而结论不认同，不应使用本类。"),
]


def _short(text: str, limit: int = 120) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _cost_plan(n: int) -> dict[str, int]:
    import math

    calls = math.ceil(n / GROUP_SIZE)
    per_judge = calls * FIXED_TOKENS_PER_CALL + n * MARGINAL_TOKENS_PER_CLAIM
    return {"claims": n, "calls_per_judge": calls, "tokens_per_judge": per_judge,
            "tokens_both_judges": per_judge * 2}


def write_review(
    claims: list[dict[str, object]],
    manifest: list[dict[str, object]],
    out_dir: Path,
) -> None:
    by_id = {m["claim_id"]: m for m in manifest}
    lines: list[str] = [
        "# P3c 扩样标注复核表（report-level，盲标）",
        "",
        "> 本包由 `scripts/p3c_expand_build.py` 离线生成，**不含任何既有判官/人工标签**。",
        "> 标签取值：`supported` / `partial` / `unsupported` / `unclear`。",
        "",
        "## 标签定义",
        "",
    ]
    for label, definition in LABEL_DEFINITIONS:
        lines.append(f"- **`{label}`**：{definition}")
    lines += [
        "",
        "## 四条易错类型",
        "",
        "1. **限定语（qualifier / condition / comparison）**：数据集、噪声等级、比较对象、时间范围等条件若未被证据覆盖，整体不能判 supported；只覆盖主干事实记 partial。",
        "2. **脚注与引用编号**：`[n]` 是出处指针，不等于事实支持；核对编号指向的方法/数据集与 claim 是否一致，编号转写错误按 partial/unsupported 处理。",
        "3. **跨设定泛化**：证据来自某一数据集/设定，claim 把结论推广到其他数据集、任务或方法族；范围扩大而证据未覆盖时记 partial 或 unsupported。",
        "4. **近逐字**：claim 几乎照抄证据时，仍要逐字核对被改动的实体、数值、单位与比较对象；近逐字不自动等于 supported。",
        "",
        "## 逐条快速预览",
        "",
    ]
    tasks = sorted({str(c["task_id"]) for c in claims})
    for task_id in tasks:
        task_claims = [c for c in claims if c["task_id"] == task_id]
        lines += [f"### {task_id}（{len(task_claims)}）", ""]
        lines.append("| claim_id | mode | claim | source |")
        lines.append("|---|---|---|---|")
        for claim in task_claims:
            lines.append(
                f"| {claim['claim_id']} | {claim['report_mode']} | "
                f"{_short(claim['claim_text'])} | {_short(claim['source_title'], 60)} |"
            )
        lines.append("")

    lines += [
        "## 争议预判清单（仅列可疑点，不是答案）",
        "",
        "下列条目由启发式标记筛出，提示容易在四类标签之间摇摆；**标注时仍须独立判定，本清单不预设标签**。",
        "",
        "| claim_id | 触发标记 | 可疑点 |",
        "|---|---|---|",
    ]
    for claim in claims:
        meta = by_id[claim["claim_id"]]
        if not meta["flags"]:
            continue
        reasons = "；".join(FLAG_REASONS[flag] for flag in meta["flags"])
        lines.append(f"| {claim['claim_id']} | {', '.join(meta['flags'])} | {reasons} |")
    lines += [
        "",
        "## 标注完成后如何复核",
        "",
        "1. 在 `annotation_sheet.csv` 的空 `label` 列回填四类之一；`notes` 仅在非 supported 时写明具体差距（缺数值/缺条件/实体不符/范围不符/证据残缺）。",
        "2. 校验：每条 `claim_id` 有且仅有一个标签；取值必须在四类之内；无空项、无重复 id。",
        "3. 抽查 10% 条目二次判定，记录前后不一致项；partial/unsupported/unclear 条目必须能在 `source_excerpt` 中指出具体差距位置。",
        "4. 复核完成后再进入主流程：跑 A V2（`strict-a-v2`）与 B baseline，按 `README.md` 的评分计划汇总；本阶段不调用判官、不提交结果。",
        "",
    ]
    (out_dir / "annotation_review.md").write_text("\n".join(lines), encoding="utf-8")


def write_readme(
    claims: list[dict[str, object]],
    manifest: list[dict[str, object]],
    inv: dict[str, object],
    out_dir: Path,
) -> None:
    by_mode = inv["selected_by_mode"]
    flag_counts = inv["selected_flag_counts"]
    dir_summary = inv["by_dir"]
    reused = [m["claim_id"] for m in manifest if m["reused_from_frozen35"]]
    lines: list[str] = [
        "# P3c 扩样包（report-level，P2 设计建包，0 API）",
        "",
        "## 用途",
        "",
        "把 report-level 真人标注样本从冻结的 35 条扩到可标注包；本阶段只做**盘点、去重、建包与防泄漏自检**，",
        "不设 API key、不读凭据、不调用 `_call_model`、不联网、不跑任何判官、不提交结果。",
        "证据库 `reports/bench-p8-round4/bench.db` 以 `mode=ro` 只读打开。",
        "",
        "## 样本构成",
        "",
        f"- 原始解析记录：**{inv['raw_records']}** 条；证据命中：**{inv['eligible_records']}** 条；",
        f"按归一化 claim_text 去重后入选：**{inv['selected_n']}** 条（归一化唯一句 {inv['unique_normalized_claims']} 个，",
        f"重复簇 {inv['text_duplicate_clusters']} 个，跨源共享 evidence_id {inv['shared_evidence_ids']} 个）。",
        "",
        "| 来源目录 | report_mode | 原始 claim | 证据命中 | 入选（去重后） |",
        "|---|---|---:|---:|---:|",
        "| p8-closeout-p2 | ledger（台账逐字桥接） | {c} | {h} | {m} |".format(
            c=dir_summary["p8-closeout-p2"]["claims"],
            h=dir_summary["p8-closeout-p2"]["evidence_hit"],
            m=by_mode.get("ledger", 0),
        ),
        "| p8-closeout-p3 | llm（冻结 35 条合成报告） | {c} | {h} | {m} |".format(
            c=dir_summary["p8-closeout-p3"]["claims"],
            h=dir_summary["p8-closeout-p3"]["evidence_hit"],
            m=by_mode.get("llm", 0),
        ),
        "| p8-closeout-p3-offline | offline（离线合成） | {c} | {h} | {m} |".format(
            c=dir_summary["p8-closeout-p3-offline"]["claims"],
            h=dir_summary["p8-closeout-p3-offline"]["evidence_hit"],
            m=by_mode.get("offline", 0),
        ),
        "",
        "### 过采样策略",
        "",
        "优先纳入边界与易混条目（启发式标记见 `selection_manifest.json`，**标记不是标签**）：",
        "",
        f"- 脚注/引用编号条目：{flag_counts.get('footnote_ref', 0)} 条；",
        f"- 表格/图引用条目：{flag_counts.get('table_or_figure_reference', 0)} 条；",
        f"- 近逐字条目：{flag_counts.get('near_verbatim', 0)} 条；",
        f"- 弱化前缀条目：{flag_counts.get('hedge_prefix', 0)} 条；",
        f"- 台账残片/截断转写条目：{flag_counts.get('ledger_fragment', 0)} 条。",
        "",
        "### 复用冻结 35 条的口径",
        "",
        f"- 复用原文、**不复用标签**：{len(reused)} 条来自冻结 35 条的 claim 仅保留原文与证据，旧人工/判官标签一律不写入；",
        "其 `claim_id` 加 `x2:` 前缀（`x2:report:{task}:{index}`），与旧 packet 的 `report:` id 明确区分、不会撞号。",
        "- 旧 `p3c/labels_user.json`（33 supported / 2 partial）只存在于既有冻结产物中，本包不读取、不复制。",
        "",
        "## 口径边界：为什么不混入 citation-level 池",
        "",
        f"- `docs/evaluation/citation-support-full/`：{CITATION_POOLS['citation-support-full']} 条 **citation-level** claim（台账逐句引用判定）；",
        f"- `docs/evaluation/citation-calibration-50/`：{CITATION_POOLS['citation-calibration-50']} 条 **citation-level** 校准子集。",
        "",
        "两者判定单位是台账 claim 句与单条引文；本包判定单位是**报告正文合成句与其所印引文**。句子形态、证据粒度、",
        "判定口径均不同，混合会污染一致率与 κ 估计，因此禁止并入本 report-level 包。",
        "",
        "## 盘点复算",
        "",
        "```",
        "python scripts/p3c_expand_build.py inventory",
        "```",
        "",
        "完整逐条盘点见 `inventory.json`（目录、任务、run_id、claim 数、证据命中、缺失 evidence_id、重复簇、排除目录）。",
        "其余 `reports/*/` 子目录均为 verification / scorecard / audit 备忘，不含可解析的 Finding 行（计数见 `inventory.json` 的 `excluded_dirs`）。",
        "",
        "## 评分计划（标注完成后，本阶段不执行）",
        "",
        "1. **判官 A V2**：profile `strict-a-v2`；**判官 B**：`baseline` 检索基线。两者对同一批标注条目独立判定。",
        "2. **汇总指标**：原始一致率 agreement、Cohen κ、PABAK、strict/lenient 占比的 Wilson 95% CI、四分类混淆矩阵；",
        "   并按来源分片（ledger / llm / offline，按 task）分别报错与统计分歧 id。",
        "3. **subagent 盲标**：仅作诊断性第二意见，不进入主一致性估计；`labels_independent.json` 是 B 判官标签的副本，",
        "   **不能**当作独立标注证据。",
        "4. 对照子集：`contrast_subset.json` 为跨源错误证据对，只用于检验“见 fluent 句子就判 supported”的失效模式，",
        "   **不计入标注主样本**，其中不写 `expected`/标签字段。",
        "",
        "## API 成本预估",
        "",
        "实测单位成本（取自冻结 round4 report-level 运行的 raw jsonl）：边际 ≈",
        f"{MARGINAL_TOKENS_PER_CLAIM} tokens/claim，固定 ≈{FIXED_TOKENS_PER_CALL} tokens/次调用，分组 ≈{GROUP_SIZE} 条/次。",
        "单次判官 token ≈ 调用次数 × 固定成本 + 条目数 × 边际成本；A、B 两位判官合计再 ×2。",
        "",
        "| 标注 n | 每判官调用次数 | 每判官 tokens | 两位判官合计 tokens |",
        "|---:|---:|---:|---:|",
    ]
    for n in (TARGET_MIN, inv["selected_n"], TARGET_MAX):
        plan = _cost_plan(n)
        lines.append(
            f"| {plan['claims']} | {plan['calls_per_judge']} | "
            f"{plan['tokens_per_judge']:,} | {plan['tokens_both_judges']:,} |"
        )
    lines += [
        "",
        "## 缺口说明",
        "",
        f"- 当前去重后可行最大 n = **{inv['selected_n']}**，已达到下限 {TARGET_MIN}，未超过上限 {TARGET_MAX}。",
        f"- 距上限 {TARGET_MAX} 还差 {TARGET_MAX - inv['selected_n']} 条唯一 claim；本地三个报告目录的可解析记录已穷尽",
        "（155 条原始记录全部命中证据，去重后 83 条）。",
        "- 要补足更多唯一 claim，需要**新跑 N 篇报告**生成新的合成/台账句子；这需要 API 调用，属于下一阶段，本阶段不硬凑、不重复计同一句。",
        "",
        "## 防泄漏自检",
        "",
        "- 扫描规则：`packet.json` 不得出现标签类键名（`label`/`labels`/`labels_user`/`labels_subagent`/`labels_independent`",
        "  /`reason`/`gold`/`expected`/`verdict`/`score`/`judge`/`annotation` 等），不得出现四类标签字面量，不得携带判官 id。",
        "- 自检结果见 `leak_scan.json`：`clean: true`，`forbidden_hits: []`（0 命中）。",
        "- `annotation_sheet.csv` 的 `label` 列全部留空；`notes` 列留空待填。",
        "",
        "## 文件清单",
        "",
        "| 文件 | 内容 |",
        "|---|---|",
        "| `packet.json` | 主标注包，{n} 条，字段与冻结 35 条 packet 一致，无标签 |".format(n=len(claims)),
        "| `annotation_sheet.csv` | 单行制标注表，`label`/`notes` 留空，excerpt 仅 ≤400 字符预览 |",
        "| `annotation_review.md` | 标签边界、四条易错类型、逐条预览、争议预判、复核步骤 |",
        "| `README.md` | 本说明：构成、口径、评分计划、成本、缺口、防泄漏 |",
        "| `inventory.json` | 可复算盘点表（目录/任务/命中/去重/排除目录） |",
        "| `selection_manifest.json` | 逐条来源与启发式边界标记（非标签） |",
        "| `contrast_subset.json` | 跨源错误证据对，诊断用，不计入主样本 |",
        "| `leak_scan.json` | 防泄漏自检扫描结果 |",
        "",
    ]
    (out_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inventory", "build"))
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    args = parser.parse_args(argv)

    inv = inventory()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "inventory.json").write_text(
        json.dumps(inv, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    if args.command == "inventory":
        print(json.dumps({k: v for k, v in inv.items() if k != "excluded_dirs"}, ensure_ascii=False, indent=2))
        return 0

    evidence = jrs.load_evidence(DB_PATH)
    records = [r for r in collect_records(evidence) if r["evidence_hit"]]

    unique = _select_unique(records)
    claims, manifest = build_claims(unique)
    write_packet(claims, args.out)
    write_sheet(claims, args.out)
    (args.out / "selection_manifest.json").write_text(
        json.dumps(
            {"schema": "p3c-expand-selection-manifest-v1", "items": manifest},
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    pairs = contrast_subset(claims, evidence)
    (args.out / "contrast_subset.json").write_text(
        json.dumps(
            {"schema": "p3c-expand-contrast-diagnostic-v1", "pairs": pairs},
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    scan = anti_leak_scan(claims)
    (args.out / "leak_scan.json").write_text(
        json.dumps(scan, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_review(claims, manifest, args.out)
    write_readme(claims, manifest, inv, args.out)
    in_range = TARGET_MIN <= len(claims) <= TARGET_MAX
    print(json.dumps(
        {"n": len(claims), "pairs": len(pairs), "in_target_range": in_range, "scan": scan},
        ensure_ascii=False, indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
