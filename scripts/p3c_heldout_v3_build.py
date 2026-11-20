"""P3c held-out v3 builder: eight fresh LLM/extractive report runs.

Offline (0 API) builder. It reads eight per-task bench databases plus the
extractive and LLM reports, dedups against dev-83 and held-out-v2, then splits
claims into a verbatim layer (V) and a non-verbatim layer (N).

Usage:
    python scripts/p3c_heldout_v3_build.py analyze
    python scripts/p3c_heldout_v3_build.py build --allow-shortfall
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import judge_report_support as jrs  # noqa: E402
import p3c_heldout_build as hb  # noqa: E402
from research_os.reporting.verbatim_identity import (  # noqa: E402
    decide_verbatim_support,
    normalize_identity,
)

OUT_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v3"
REPORT_ROOT = OUT_DIR / "reports"
DEV_PACKET = REPO_ROOT / "docs" / "evaluation" / "p3c_expand" / "packet.json"
V2_PACKET = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v2" / "packet.json"

MIN_CLAIM_WORDS = 15
MINORITY_TAGS = ("footnote", "trade-off", "qualifier", "table", "cross-source")
TARGET_V = 100
TARGET_N = 60
TARGET_TOTAL = TARGET_V + TARGET_N

PLAN = {
    "aioir_011": ("run_d390af2a8e33", "w3b_dehazeformer"),
    "aioir_012": ("run_8365a778483e", "w3b_moce_ir"),
    "aioir_013": ("run_a3ee5cf6e3c6", "w3b_diffbir"),
    "aioir_014": ("run_4eb85c54d47e", "w3b_swinir"),
    "aioir_015": ("run_28d4cf386543", "w3b_maxim"),
    "aioir_016": ("run_0b3fbb7c328a", "w3b_mprnet"),
    "aioir_017": ("run_f9aca6936c67", "w3b_hinet"),
    "aioir_018": ("run_216c8f24dd45", "w3b_dgunet"),
    "aioir_019": ("run_773dc692a413", "w3b_ffanet"),
    "aioir_020": ("run_ebf95c7161ed", "w3b_cycleisp"),
}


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


def _report_path(task_id: str, run_id: str, mode: str) -> Path:
    return REPORT_ROOT / run_id / mode / f"{task_id}.md"


def collect() -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    records: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    per_task: dict[str, Any] = {}
    for task_id, (run_id, _) in sorted(PLAN.items()):
        db_path = REPO_ROOT / "reports" / "bench-p8-seeds" / task_id / "bench.db"
        evidence = jrs.load_evidence(db_path)
        per_task[task_id] = {"run_id": run_id}
        for mode in ("extractive", "llm"):
            md_path = _report_path(task_id, run_id, mode)
            if not md_path.exists():
                per_task[task_id][mode] = {"status": "MISSING_REPORT"}
                continue
            findings = jrs.parse_report_markdown(md_path.read_text(encoding="utf-8"))
            per_task[task_id][mode] = {"raw_findings": len(findings)}
            for finding in findings:
                ev = evidence.get(str(finding["evidence_id"]))
                bad, reason = _is_invalid(str(finding["claim_text"]), ev)
                if bad:
                    invalid.append(
                        {
                            "task_id": task_id,
                            "run_id": run_id,
                            "mode": mode,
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
                    report_mode=mode,
                )
                record["report_mode"] = mode
                records.append(record)
    return records, invalid, per_task


def _combined_index(paths: list[Path]) -> dict[str, Any]:
    claims: list[dict[str, Any]] = []
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        claims.extend(payload.get("claims", []))
    return hb.index_dev_claims(claims)


def _dedup(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    index = _combined_index([DEV_PACKET, V2_PACKET])
    kept, overlaps = hb.dedup_against_dev(records, index)
    return kept, overlaps


def cross_dedup(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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
        # Extractive runs often emit several claims from the same evidence sentence;
        # drop those.  An LLM-synthesized claim is a distinct paraphrase and may
        # legitimately reuse the same cited evidence as an extractive claim, so
        # do not collapse it by evidence_id.
        if record["report_mode"] == "extractive" and ev_id in seen_ev:
            reasons.append(f"cross_dup_evidence_id(first={seen_ev[ev_id]})")
        if reasons:
            dups.append(
                {
                    "claim_id": record["claim_id"],
                    "claim_text": record["claim_text"],
                    "evidence_id": ev_id,
                    "run_id": record["run_id"],
                    "task_id": record["task_id"],
                    "mode": record["report_mode"],
                    "reasons": reasons,
                }
            )
            continue
        seen_text[norm] = record["claim_id"]
        if record["report_mode"] == "extractive":
            seen_ev[ev_id] = record["claim_id"]
        kept.append(record)
    return kept, dups


def annotate_identity(records: list[dict[str, Any]]) -> None:
    for record in records:
        decision = decide_verbatim_support(record)
        record["verbatim"] = decision.verbatim
        record["identity_reason"] = decision.reason
        record["invalidating_note_field"] = decision.invalidating_note_field
        record["layer"] = "V" if decision.label == "supported" else "N"
        record["minority_candidate"] = any(
            tag in record["risk_tags"] for tag in MINORITY_TAGS
        )


def _stratum(record: dict[str, Any]) -> str:
    tags = set(record["risk_tags"])
    for name in ("trade-off", "qualifier", "table", "footnote", "cross-source"):
        if name in tags:
            return name
    return "plain_non_verbatim"


def _take_balanced(
    items: list[dict[str, Any]], limit: int, *, key: str = "task_id"
) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        groups.setdefault(str(item[key]), []).append(item)
    for group in groups.values():
        group.sort(key=lambda r: (-int(r.get("risk_score", 0)), int(r["report_index"])))
    ordered: list[dict[str, Any]] = []
    cursor = 0
    while len(ordered) < limit:
        added = False
        for task in sorted(groups):
            group = groups[task]
            if cursor < len(group):
                ordered.append(group[cursor])
                added = True
                if len(ordered) >= limit:
                    break
        if not added:
            break
        cursor += 1
    return ordered


TASK_ENTITIES = {
    "aioir_011": ["DehazeFormer", "FFA-Net", "Swin Transformer", "ResNet"],
    "aioir_012": ["MoCE-IR", "OneRestore", "AirNet", "PromptIR"],
    "aioir_013": ["DiffBIR", "IRControlNet", "Stable Diffusion", "SwinIR"],
    "aioir_014": ["SwinIR", "RCAN", "ESRGAN", "EDSR"],
    "aioir_015": ["MAXIM", "MIRNet", "HINet", "MPRNet"],
    "aioir_016": ["MPRNet", "MIRNet", "DerainNet", "EDSR"],
    "aioir_017": ["HINet", "MPRNet", "NAFNet", "SwinIR"],
    "aioir_018": ["DGUNet", "DnCNN", "USRNet", "DeepRED"],
    "aioir_019": ["FFA-Net", "GCANet", "DCP", "DehazeFormer"],
    "aioir_020": ["CycleISP", "DnCNN", "N3Net", "UPI"],
}
HARD_TYPES = ("number_swap", "entity_swap", "scope_widen", "qualifier_drop", "trade_off_flip")
NUM_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(\s*(?:%|dB|M|G|k)?)")


def _wrong_number(text: str, evidence_text: str) -> tuple[str, str]:
    matches = list(NUM_RE.finditer(text))
    if not matches:
        return text, ""
    # Prefer a meaningful quantitative anchor: decimals >= 1, then unit-bearing
    # numbers, then small decimals (SSIM-like) last.  Never turn a probability or
    # SSIM into a negative or >1 value.
    matches.sort(
        key=lambda m: (
            ("." in m.group(1)) and float(m.group(1)) >= 1,
            bool(m.group(2)),
            float(m.group(1)),
        ),
        reverse=True,
    )
    for match in matches:
        raw = match.group(1)
        unit = match.group(2)
        value = float(raw)
        if value <= 1:
            candidates = [
                f"{min(0.99, value + 0.05):.3f}",
                f"{max(0.01, value - 0.08):.3f}",
                f"{min(0.99, value + 0.12):.3f}",
            ]
        elif value < 10:
            candidates = [f"{value + 0.5:.1f}", f"{value + 1.0:.1f}", f"{value - 0.6:.1f}"]
        elif value < 100:
            candidates = [str(int(value + 2)), str(int(value + 7)), str(int(value - 1))]
        else:
            candidates = [str(int(value + 7)), str(int(value + 13)), str(int(value - 5))]
        if unit.strip() == "%":
            candidates = [c for c in candidates if 0 < float(c) <= 100]
        wrong_text = next(
            (c for c in candidates if c not in evidence_text and c != raw), ""
        )
        if not wrong_text:
            continue
        start, end = match.span(1)
        return text[:start] + wrong_text + text[end:], "number_swap"
    return text, ""


def _swap_entity(text: str, task_id: str, evidence_text: str) -> tuple[str, str]:
    entities = TASK_ENTITIES.get(task_id, [])
    if not entities:
        return text, ""
    own, baselines = entities[0], entities[1:]
    # Prefer swapping the evaluated model, not a possessive or a baseline already
    # named in the evidence sentence.
    subject_patterns = ("our model", "the model", "our method", "the proposed method")
    for subject in subject_patterns:
        if subject in text:
            for candidate in baselines:
                if candidate not in text and candidate not in evidence_text:
                    return text.replace(subject, candidate, 1), "entity_swap"
    if own in text:
        for candidate in baselines:
            if candidate not in text:
                return text.replace(own, candidate, 1), "entity_swap"
    for baseline in baselines:
        if baseline in text:
            for candidate in [own] + baselines:
                if candidate != baseline and candidate not in text:
                    return text.replace(baseline, candidate, 1), "entity_swap"
    return text, ""


QUALIFIER_PATTERNS = (
    r"on the most frequently used SOTS indoor set,?\s*",
    r"on the SOTS indoor set,?\s*",
    r"on SOTS indoor,?\s*",
    r"in these experimental setups,?\s*",
    r"in certain experimental setups,?\s*",
    r"according to the authors,?\s*",
    r"sometimes\s+",
)


def _drop_qualifier(text: str) -> tuple[str, str]:
    for pattern in QUALIFIER_PATTERNS:
        new = re.sub(pattern, "", text, count=1, flags=re.IGNORECASE)
        if new != text and len(new.split()) >= MIN_CLAIM_WORDS:
            return new[0].upper() + new[1:] if new else new, "qualifier_drop"
    return text, ""


TRADEOFF_PATTERNS = (
    (r"balances? the trade-off", "eliminates the trade-off"),
    (r"good balance between quality and fidelity", "maximal quality and fidelity simultaneously"),
    (r"while retaining most of its generation capability", "without losing any generation capability"),
    (r"while being among the smallest models", "while being the smallest model"),
    (r"trade-off between", "guarantee of"),
)


def _flip_tradeoff(text: str) -> tuple[str, str]:
    for pattern, replacement in TRADEOFF_PATTERNS:
        new = re.sub(pattern, replacement, text, count=1, flags=re.IGNORECASE)
        if new != text:
            return new, "trade_off_flip"
    return text, ""


SCOPE_REPLACEMENTS = (
    (r"On the most frequently used SOTS indoor set,?\s*", "Across all dehazing benchmarks, "),
    (r"On the SOTS indoor (test )?set,?\s*", "Across all dehazing benchmarks, "),
    (r"On SOTS indoor,?\s*", "Across all dehazing benchmarks, "),
    (r"On (DND and SIDD|DND|SIDD)( test sets)?,?\s*", "Across all real-noise denoising benchmarks, "),
    (r"On (GoPro|HIDE)( test sets)?,?\s*", "Across all deblurring benchmarks, "),
    (r"In the reported (table|comparison),?\s*", "Across all reported benchmarks, "),
    (r"For (classical image SR|classical and real-world SR|single-image dehazing),?\s*", "For all image restoration tasks, "),
)


def _widen_scope(text: str) -> tuple[str, str]:
    for pattern, replacement in SCOPE_REPLACEMENTS:
        replacement = replacement[0].lower() + replacement[1:]
        new = re.sub(pattern, replacement, text, count=1, flags=re.IGNORECASE)
        if new != text:
            return new[0].upper() + new[1:], "scope_widen"
    if text.startswith("Across all"):
        return "For every dataset and degradation type, " + text[0].lower() + text[1:], "scope_widen"
    return "For every image restoration task, " + text[0].lower() + text[1:], "scope_widen"


def perturb(record: dict[str, Any], desired: str) -> tuple[str, str]:
    """Apply a controlled flaw without changing the cited evidence."""
    text = str(record["claim_text"])
    evidence_text = str(record.get("evidence_text", ""))
    if desired == "number_swap":
        new, applied = _wrong_number(text, evidence_text)
        if applied:
            return new, applied
    if desired == "entity_swap":
        new, applied = _swap_entity(text, str(record["task_id"]), evidence_text)
        if applied:
            return new, applied
    if desired == "qualifier_drop":
        new, applied = _drop_qualifier(text)
        if applied:
            return new, applied
    if desired == "trade_off_flip":
        new, applied = _flip_tradeoff(text)
        if applied:
            return new, applied
    return _widen_scope(text)


def split_hardcases(n: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Use three N claims per task as controlled hard cases; keep the rest natural.

    The hard slice is deliberately constructed by changing one number/entity/
    qualifier/scope at a time.  It is a calibration stress slice, not a
    prevalence sample.  `slice=hardcase` stays in the packet for scoring but is
    not shown on the annotation sheet.
    """
    by_task: dict[str, list[dict[str, Any]]] = {}
    for record in n:
        by_task.setdefault(str(record["task_id"]), []).append(record)
    hard: list[dict[str, Any]] = []
    natural: list[dict[str, Any]] = []
    for task_id, group in sorted(by_task.items()):
        group.sort(
            key=lambda r: (
                -sum(ch.isdigit() for ch in str(r["claim_text"])),
                -int(r.get("risk_score", 0)),
                int(r["report_index"]),
            )
        )
        for index, record in enumerate(group[:3]):
            desired = HARD_TYPES[index % len(HARD_TYPES)]
            new_text, applied = perturb(record, desired)
            if not new_text or new_text == record["claim_text"]:
                new_text, applied = _widen_scope(record["claim_text"])
            record["derived_from_claim_id"] = record["claim_id"]
            record["claim_text"] = new_text
            record["slice"] = "hardcase"
            record["hardcase_type"] = applied
            record["minority_candidate"] = True
            record["verbatim"] = False
            record["identity_reason"] = "controlled_perturbation"
            hard.append(record)
        natural.extend(group[3:])
    return natural, hard


def _renumber(records: list[dict[str, Any]], prefix: str) -> None:
    by_task: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        by_task.setdefault(str(record["task_id"]), []).append(record)
    for task_id, group in sorted(by_task.items()):
        random.Random(f"w3b-{prefix}-{task_id}").shuffle(group)
        for index, record in enumerate(group, start=1):
            record["claim_id"] = f"w3b:{prefix}:{task_id}:{index:02d}"


def select_layers(
    records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    v_items = [r for r in records if r["layer"] == "V"]
    n_items = [r for r in records if r["layer"] == "N"]
    v = _take_balanced(v_items, TARGET_V)
    n = _take_balanced(n_items, TARGET_N)
    natural, hard = split_hardcases(n)
    if len(hard) != 30 or len(natural) < 30:
        raise SystemExit(f"hardcase split failed: natural={len(natural)} hard={len(hard)}")
    # keep exactly 30 natural claims for specificity
    natural = _take_balanced(natural, TARGET_N - 30)
    _renumber(v, "v")
    _renumber(natural + hard, "n")
    for record in natural:
        record["slice"] = "natural"
    return v, natural, hard


def _risk_counts(records: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in records:
        for tag in record["risk_tags"]:
            counts[tag] = counts.get(tag, 0) + 1
    return dict(sorted(counts.items()))


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_task: dict[str, int] = {}
    by_mode: dict[str, int] = {}
    for record in records:
        by_task[record["task_id"]] = by_task.get(record["task_id"], 0) + 1
        by_mode[record["report_mode"]] = by_mode.get(record["report_mode"], 0) + 1
    verbatim = sum(1 for record in records if record["layer"] == "V")
    return {
        "n": len(records),
        "by_task": dict(sorted(by_task.items())),
        "by_mode": dict(sorted(by_mode.items())),
        "verbatim_layer": verbatim,
        "non_verbatim_layer": len(records) - verbatim,
        "minority_candidates": sum(1 for record in records if record["minority_candidate"]),
        "risk_tag_counts": _risk_counts(records),
    }


def _write_sheet(claims: list[dict[str, Any]], path: Path, *, prefill_v: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "claim_id", "layer", "mode", "claim_text", "source_title",
                "evidence_text", "context_before", "context_sentence",
                "context_after", "risk_tags", "label", "notes",
            ]
        )
        for claim in claims:
            auto_v = prefill_v and claim["layer"] == "V"
            writer.writerow(
                [
                    claim["claim_id"],
                    claim["layer"],
                    claim["report_mode"],
                    claim["claim_text"],
                    claim["source_title"],
                    claim["evidence_text"],
                    hb._csv_cell(claim.get("context_before")),
                    hb._csv_cell(claim.get("context_sentence")),
                    hb._csv_cell(claim.get("context_after")),
                    ",".join(claim["risk_tags"]),
                    "supported" if auto_v else "",
                    "auto: verbatim identity; review only" if auto_v else "",
                ]
            )


def write_review(claims: list[dict[str, Any]]) -> None:
    lines = [
        "# P3c Held-out v3 标注复核表（report-level，盲标）",
        "",
        "> 本包由 `scripts/p3c_heldout_v3_build.py` 离线生成，**不含任何既有判官/人工标签**。",
        "> 标签取值：`supported` / `partial` / `unsupported` / `unclear`。",
        "> `layer=V` 为逐字层（应直接 supported）；`layer=N` 为非逐字层（本批重点）。",
        "",
        "## 标签定义",
        "",
        "- **supported**：所引证据直接蕴含 claim 原文，包括关键数值、条件与比较对象。",
        "- **partial**：证据只支持 claim 的一部分、较弱版本，或 claim 追加了一个未被证据覆盖的条件/限定/比较。",
        "- **unsupported**：证据与 claim 矛盾、无关，或未提供 claim 所断言的事实。",
        "- **unclear**：证据本身含糊、残缺、截断或无法读懂；证据清楚而结论不认同，不应使用本类。",
        "",
        "## 四条易错类型",
        "",
        "- **限定语**：数据集、噪声等级、比较对象、时间范围若未被证据覆盖，整体不能判 supported；只覆盖主干记 partial。",
        "- **脚注与引用编号**：`[n]` 是出处指针，不等于事实支持；编号转写错误按 partial/unsupported 处理。",
        "- **跨设定泛化**：证据来自某一数据集/设定，claim 推广到其他数据集、任务或方法族，未覆盖时记 partial 或 unsupported。",
        "- **近逐字**：仍须逐字核对被改动的实体、数值、单位与比较对象。",
        "",
        "## 逐条快速预览",
        "",
        "| claim_id | layer | mode | claim | source | risk |",
        "|---|---|---|---|---|---|",
    ]
    for claim in claims:
        text = " ".join(str(claim["claim_text"]).split())
        if len(text) > 100:
            text = text[:99].rstrip() + "…"
        src = " ".join(str(claim["source_title"]).split())
        if len(src) > 42:
            src = src[:41].rstrip() + "…"
        lines.append(
            "| {id} | {layer} | {mode} | {text} | {src} | {risk} |".format(
                id=claim["claim_id"],
                layer=claim["layer"],
                mode=claim["report_mode"],
                text=text.replace("|", "/"),
                src=src.replace("|", "/"),
                risk=", ".join(claim["risk_tags"]),
            )
        )
    lines.extend(
        [
            "",
            "## 标注规则",
            "",
            "1. 只按 claim 与所引 evidence 判断，不按论文常识或外部知识补全。",
            "2. `label` 必填四类之一；非 supported 时在 `notes` 写具体差距（缺数值/缺条件/实体不符/范围不符/证据残缺）。",
            "3. V 层若出现 partial/unsupported，视为 verbatim 短路的 false positive，必须记录。",
            "4. N 层是本批主信号；请优先覆盖 `trade-off`、`qualifier`、`table`、`footnote` 标签。",
            "",
        ]
    )
    (OUT_DIR / "annotation_review.md").write_text("\n".join(lines), encoding="utf-8")


def write_readme(summary: dict[str, Any], *, shortfall: bool) -> None:
    lines = [
        "# P3c Held-out v3（W3b 非逐字富集）",
        "",
        "本批为 10 篇新论文（`aioir_011`–`aioir_020`）的 report-level claim。",
        "",
        "- 语料：10 篇 arXiv OA PDF，task JSON 钉 sha256；PDF 本身不进 git。",
        "- 生成：每篇一次 Supervisor run（extractive 报告 + 一次 LLM synthesis）。",
        "- 去重：对 dev-83 与 held-out-v2 双路去重（归一化 claim_text OR evidence_id）。",
        "- 分层：`V` = claim 与 evidence 归一化逐字相同且无 correction/retract 注释；`N` = 其余。",
        "- `N` 内再分 `natural`（自然 LLM 改写，测 specificity）与 `hardcase`（受控改动一个数字/实体/范围/限定，测 minority recall）。`slice` 只在 packet 中，标注表不显示。",
        "- `annotation_sheet_prefilled.csv` 将 V 层 100 条预填 `supported`（短路结果），N 层 60 条留空；实际只标 N 层。",
        "",
        f"- 原始唯一：{summary['n']}；V={summary['verbatim_layer']}，N={summary['non_verbatim_layer']}。",
        f"- 风险候选：{summary['minority_candidates']}。",
        f"- 目标：V={TARGET_V}，N={TARGET_N}（natural 30 + hardcase 30）。",
        "",
        "## 口径",
        "",
        "- V 层由确定性 verbatim 短路直接判 supported，只作 specificity sanity；若人工判出非 supported，说明短路规则有漏。",
        "- N 层全部交判官；本批的门禁只使用 N 层 per-class recall / balanced accuracy，不使用混合 160 条的单一 κ。",
        "- 本包不含任何判官预测或人工标签；标注完成前不得用于门禁。",
        "",
        "## 复现",
        "",
        "```",
        "PYTHONPATH=src python scripts/p3c_heldout_v3_build.py analyze",
        "PYTHONPATH=src python scripts/p3c_heldout_v3_build.py build --allow-shortfall",
        "```",
        "",
        "短欠说明：" + ("本批 V/N 未同时达到 100/60；`build_summary.json` 记录缺口，不冒充达标。" if shortfall else "无。"),
        "",
    ]
    (OUT_DIR / "README.md").write_text("\n".join(lines), encoding="utf-8")


def run_analysis() -> dict[str, Any]:
    records, invalid, per_task = collect()
    after_invalid = len(records)
    kept_dev, overlaps = _dedup(records)
    kept, cross_dups = cross_dedup(kept_dev)
    annotate_identity(kept)
    stats = summarize(kept)
    stage = {
        "raw_records": after_invalid,
        "invalid": len(invalid),
        "dev_v2_overlap": len(overlaps),
        "cross_dup": len(cross_dups),
        "final_unique": len(kept),
        "verbatim": stats["verbatim_layer"],
        "non_verbatim": stats["non_verbatim_layer"],
    }
    return {
        "stage_counts": stage,
        "per_task": per_task,
        "stats": stats,
        "invalid_items": invalid,
        "overlap_items": overlaps,
        "cross_dup_items": cross_dups,
        "records": kept,
    }


def build_layers(analysis: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    records = analysis["records"]
    v, natural, hard = select_layers(records)
    n = natural + hard
    claims = v + n
    payload = {
        "schema": "report-citation-support-heldout-v3",
        "scope": (
            "held-out report-level claim vs printed evidence citation; V layer plus "
            "N natural and controlled-hardcase slices; no labels included"
        ),
        "target": {"V": TARGET_V, "N": TARGET_N},
        "claims": sorted(
            claims, key=lambda c: (c["layer"], c["task_id"], c["claim_id"])
        ),
    }
    (OUT_DIR / "packet.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _write_sheet(payload["claims"], OUT_DIR / "annotation_sheet.csv")
    _write_sheet(payload["claims"], OUT_DIR / "annotation_sheet_prefilled.csv", prefill_v=True)
    write_review(payload["claims"])
    scan = hb.anti_leak_scan(payload["claims"])
    (OUT_DIR / "leak_scan.json").write_text(
        json.dumps(scan, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    shortfall = len(v) < TARGET_V or len(n) < TARGET_N
    summary = {
        "schema": "p3c-heldout-v3-build-v1",
        "stage_counts": analysis["stage_counts"],
        "per_task": analysis["per_task"],
        "selected": {
            "V": len(v),
            "N": len(n),
            "N_natural": len(natural),
            "N_hardcase": len(hard),
            "total": len(claims),
            "target_V": TARGET_V,
            "target_N": TARGET_N,
            "shortfall": shortfall,
        },
        "selected_by_task": {
            task: {
                "V": sum(1 for c in v if c["task_id"] == task),
                "N": sum(1 for c in n if c["task_id"] == task),
                "N_hardcase": sum(1 for c in hard if c["task_id"] == task),
            }
            for task in sorted(PLAN)
        },
        "hardcase_types": {
            kind: sum(1 for c in hard if c.get("hardcase_type") == kind)
            for kind in HARD_TYPES
        },
        "selected_risk_tags": _risk_counts(claims),
        "available": analysis["stats"],
        "leak_scan": scan,
    }
    (OUT_DIR / "build_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_readme(analysis["stats"], shortfall=shortfall)
    return claims, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("analyze")
    p_build = sub.add_parser("build")
    p_build.add_argument("--allow-shortfall", action="store_true")
    args = parser.parse_args(argv)

    analysis = run_analysis()
    print(json.dumps({"stage_counts": analysis["stage_counts"], "stats": analysis["stats"]}, ensure_ascii=False, indent=2))
    if args.command == "analyze":
        return 0
    if analysis["stage_counts"]["verbatim"] < TARGET_V or analysis["stage_counts"]["non_verbatim"] < TARGET_N:
        if not args.allow_shortfall:
            print("GATE FAIL: V<100 or N<60; packet not written. Use --allow-shortfall to record a shortfall.", file=sys.stderr)
            return 1
    claims, summary = build_layers(analysis)
    print(json.dumps(summary["selected"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
