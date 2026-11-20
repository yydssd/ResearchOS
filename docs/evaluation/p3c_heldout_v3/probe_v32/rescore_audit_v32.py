"""Re-score the P3c v3.2 N layer under the PROPOSED gold (15 adjudicated labels)
and re-apply the pre-registered gate rules mechanically.

Read-only inputs: packet.json, annotation_sheet_n_v3.csv, audit_15_v32.json,
judge_*_v32.json, score_v32.py, evaluate_gate_v32.py, v_layer_v32.json.

Metrics are NOT re-derived: ``score_v32.compare()`` is loaded via importlib and
reused directly; thresholds are read from ``evaluate_gate_v32.THRESHOLDS``.
No network access. Writes only:
  - labels_proposed_v32.json
  - rescore_audit_v32.json
  - rescore_audit_v32.md
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE_DIR = PACKET_DIR / "probe_v32"
SHEET = PACKET_DIR / "annotation_sheet_n_v3.csv"
AUDIT = PROBE_DIR / "audit_15_v32.json"
PACKET = PACKET_DIR / "packet.json"
V_LAYER = PROBE_DIR / "v_layer_v32.json"

LABELS_OUT = PROBE_DIR / "labels_proposed_v32.json"
JSON_OUT = PROBE_DIR / "rescore_audit_v32.json"
MD_OUT = PROBE_DIR / "rescore_audit_v32.md"

JUDGE_FILES = {
    "A_v2": "judge_A_v2_v32.json",
    "A_v3": "judge_A_v3_v32.json",
    "B": "judge_B_v32.json",
    "A_v4": "judge_A_v4_v32.json",
}
PRIMARY_JUDGE = "A_v2"
POST_HOC_JUDGES = {"A_v4"}

SECRET_PATTERNS = (
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
)


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_current_gold() -> dict[str, str]:
    rows = list(csv.DictReader(SHEET.open(encoding="utf-8-sig")))
    gold: dict[str, str] = {}
    for row in rows:
        cid = str(row["claim_id"]).strip()
        label = str(row.get("label") or "").strip().lower()
        if label in {"supported", "partial", "unsupported"}:
            gold[cid] = label
        else:
            raise SystemExit(f"invalid current gold label {label!r} for {cid}")
    return gold


def _confusion_3x3(block: dict[str, Any], gold_labels: tuple[str, ...]) -> dict[str, dict[str, int]]:
    conf = block["confusion"]
    return {h: {j: conf[h][j] for j in gold_labels} for h in gold_labels}


def _block_summary(block: dict[str, Any], gold_labels: tuple[str, ...]) -> dict[str, Any]:
    recalls = block["recalls"]
    return {
        "n": block["n"],
        "agreement": block["agreement"],
        "kappa": block["kappa"],
        "pabak": block.get("pabak"),
        "human_distribution": block["human_distribution"],
        "judge_distribution": block["judge_distribution"],
        "confusion": block["confusion"],
        "confusion_3x3": _confusion_3x3(block, gold_labels),
        "recalls": recalls,
        "balanced_accuracy": block["balanced_accuracy"],
        "supported_specificity": block["supported_specificity"],
        "false_negatives_on_supported": recalls["supported"]["ids_missed"],
    }


def _structural(gold: dict[str, str], ids: list[str], by_id: dict[str, dict[str, Any]],
                thresholds: dict[str, float]) -> dict[str, Any]:
    hard_ids = [c for c in ids if by_id[c].get("slice") == "hardcase"]
    natural_ids = [c for c in ids if by_id[c].get("slice") == "natural"]
    hard_supported = sum(1 for c in hard_ids if gold[c] == "supported")
    supported = sum(1 for c in ids if gold[c] == "supported")
    minority = len(ids) - supported
    hard_rate = hard_supported / len(hard_ids) if hard_ids else 0.0
    return {
        "n": len(ids),
        "supported": supported,
        "minority": minority,
        "minority_threshold_min": thresholds["minority_min"],
        "minority_threshold_met": minority >= thresholds["minority_min"],
        "hardcase_n": len(hard_ids),
        "hardcase_supported": hard_supported,
        "hardcase_rate": round(hard_rate, 4),
        "hardcase_supported_max": thresholds["hardcase_supported_max"],
        "hardcase_trigger": len(hard_ids) > 0 and hard_rate > thresholds["hardcase_supported_max"],
        "natural_n": len(natural_ids),
        "distribution": {l: sum(1 for c in ids if gold[c] == l)
                         for l in ("supported", "partial", "unsupported")},
    }


def _gate_checks(main_block: dict[str, Any], thresholds: dict[str, float]) -> dict[str, Any]:
    n = main_block["n"]
    unclear = main_block["judge_distribution"].get("unclear", 0)
    checks = {
        "supported_specificity": {
            "value": main_block["supported_specificity"]["ratio"],
            "threshold": thresholds["supported_specificity"],
            "pass": (main_block["supported_specificity"]["ratio"] or 0) >= thresholds["supported_specificity"],
        },
        "partial_recall": {
            "value": main_block["recalls"]["partial"]["recall"],
            "threshold": thresholds["partial_recall"],
            "pass": (main_block["recalls"]["partial"]["recall"] or 0) >= thresholds["partial_recall"],
        },
        "unsupported_recall": {
            "value": main_block["recalls"]["unsupported"]["recall"],
            "threshold": thresholds["unsupported_recall"],
            "pass": (main_block["recalls"]["unsupported"]["recall"] or 0) >= thresholds["unsupported_recall"],
        },
        "balanced_accuracy": {
            "value": main_block["balanced_accuracy"],
            "threshold": thresholds["balanced_accuracy"],
            "pass": (main_block["balanced_accuracy"] or 0) >= thresholds["balanced_accuracy"],
        },
        "unclear_rate": {
            "value": round(unclear / n, 4) if n else 0.0,
            "threshold_max": thresholds["unclear_rate_max"],
            "pass": (unclear / n if n else 0) <= thresholds["unclear_rate_max"],
        },
    }
    failures = [k for k, v in checks.items() if not v["pass"]]
    return {"checks": checks, "metric_failures": failures}


def main() -> int:
    score = _load_module("score_v32", PROBE_DIR / "score_v32.py")
    gate_mod = _load_module("evaluate_gate_v32", PROBE_DIR / "evaluate_gate_v32.py")
    THRESHOLDS = gate_mod.THRESHOLDS
    compare = score.compare
    GOLD_LABELS = score.GOLD_LABELS

    packet = _read_json(PACKET)
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    by_id = {c["claim_id"]: c for c in n_claims}
    ids = [c["claim_id"] for c in n_claims]

    current = _read_current_gold()
    audit = _read_json(AUDIT)
    audit_claims = audit["claims"]

    # --- Build proposed gold and run assertions -----------------------------
    proposed = dict(current)
    changed_ids: list[str] = []
    for entry in audit_claims:
        cid = entry["claim_id"]
        adj = entry["adjudicated_label"]
        if entry.get("current_gold") != current.get(cid):
            raise SystemExit(f"audit current_gold mismatch for {cid}: "
                             f"audit={entry.get('current_gold')} csv={current.get(cid)}")
        proposed[cid] = adj
        changed_ids.append(cid)

    inherited_ids = [cid for cid in ids if cid not in set(changed_ids)]

    assert len(ids) == 60, f"packet N layer != 60: {len(ids)}"
    assert len(changed_ids) == 15, f"audit changed count != 15: {len(changed_ids)}"
    assert len(inherited_ids) == 45, f"inherited count != 45: {len(inherited_ids)}"
    assert set(proposed.keys()) == set(ids), "proposed id set differs from packet N layer"
    for cid in inherited_ids:
        assert proposed[cid] == current[cid], f"inherited label altered for {cid}"
    for entry in audit_claims:
        cid = entry["claim_id"]
        assert proposed[cid] == entry["adjudicated_label"], f"adjudicated label mismatch for {cid}"

    def dist(gold: dict[str, str]) -> dict[str, int]:
        return {l: sum(1 for c in ids if gold[c] == l) for l in GOLD_LABELS}

    base_dist = dist(current)
    proposed_dist = dist(proposed)
    assert sum(base_dist.values()) == 60
    assert sum(proposed_dist.values()) == 60

    labels_doc = {
        "schema": "p3c-heldout-v3.2-labels-proposed-v1",
        "status": "PROPOSED_AWAITING_USER_CONFIRMATION",
        "effective": False,
        "source_gold": "annotation_sheet_n_v3.csv",
        "source_audit": "audit_15_v32.json",
        "note": "仅 15 条被裁决替换，其余 45 条原样继承用户 gold；确认前不生效。",
        "n": 60,
        "changed_ids": changed_ids,
        "inherited_count": 45,
        "base_distribution": base_dist,
        "proposed_distribution": proposed_dist,
        "labels": {cid: proposed[cid] for cid in ids},
    }
    LABELS_OUT.write_text(
        json.dumps(labels_doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")

    # --- Load judges ---------------------------------------------------------
    jmaps: dict[str, dict[str, str]] = {}
    judge_meta: dict[str, dict[str, Any]] = {}
    for side, fname in JUDGE_FILES.items():
        payload = _read_json(PROBE_DIR / fname)
        jmaps[side] = {str(k): str(v) for k, v in payload["labels"].items()}
        missing = [c for c in ids if c not in jmaps[side]]
        unknown = [c for c in jmaps[side] if c not in by_id]
        if missing or unknown:
            raise SystemExit(f"judge {side} validation: missing={missing} unknown={unknown}")
        judge_meta[side] = {"profile": payload.get("profile"), "model": payload.get("model")}

    hard_ids = [c for c in ids if by_id[c].get("slice") == "hardcase"]
    natural_ids = [c for c in ids if by_id[c].get("slice") == "natural"]

    def score_scenario(gold: dict[str, str]) -> dict[str, Any]:
        judges_out: dict[str, Any] = {}
        for side, jmap in jmaps.items():
            main_block = compare(gold, jmap, ids)
            hard_block = compare(gold, jmap, hard_ids)
            natural_block = compare(gold, jmap, natural_ids)
            judges_out[side] = {
                "profile": judge_meta[side]["profile"],
                "model": judge_meta[side]["model"],
                "gate_eligible": side not in POST_HOC_JUDGES,
                "post_hoc_diagnostic": side in POST_HOC_JUDGES,
                "main": _block_summary(main_block, GOLD_LABELS),
                "hardcase": _block_summary(hard_block, GOLD_LABELS),
                "natural": _block_summary(natural_block, GOLD_LABELS),
                "gate_checks": _gate_checks(main_block, THRESHOLDS),
            }
            # self-check: confusion row/column sums
            for block in (main_block, hard_block, natural_block):
                conf = block["confusion"]
                row_sum = sum(sum(conf[h].values()) for h in conf)
                col_sum = sum(conf[h][j] for h in conf for j in conf[h])
                assert row_sum == block["n"], f"{side} row sum != n"
                assert col_sum == block["n"], f"{side} col sum != n"
        structural = _structural(gold, ids, by_id, THRESHOLDS)
        primary = judges_out[PRIMARY_JUDGE]
        reasons: list[str] = []
        if structural["hardcase_trigger"]:
            reasons.append(
                f"hardcase supported {structural['hardcase_supported']}/{structural['hardcase_n']}="
                f"{structural['hardcase_rate']:.1%} > 20% 预注册上限")
        if not structural["minority_threshold_met"]:
            reasons.append(
                f"N minority {structural['minority']} < {THRESHOLDS['minority_min']} 预注册下限")
        if primary["gate_checks"]["metric_failures"]:
            checks = primary["gate_checks"]["checks"]
            details = ", ".join(f"{k}={checks[k]['value']}"
                                for k in primary["gate_checks"]["metric_failures"])
            reasons.append("A_v2 指标未达标: " + details)
        eligible = [s for s in judges_out if judges_out[s]["gate_eligible"]]
        verdict = {
            "primary_judge": PRIMARY_JUDGE,
            "eligible_judges": eligible,
            "post_hoc_excluded": sorted(POST_HOC_JUDGES),
            "structural_triggered": structural["hardcase_trigger"] or not structural["minority_threshold_met"],
            "a_v2_failures": primary["gate_checks"]["metric_failures"],
            "reasons": reasons,
            "status": "PROBE_ONLY" if reasons else "PASS_CANDIDATE_PENDING_USER_CONFIRMATION",
        }
        return {"judges": judges_out, "structural": structural, "gate_verdict": verdict}

    current_scenario = score_scenario(current)
    proposed_scenario = score_scenario(proposed)

    formal = proposed_scenario["gate_verdict"]
    formal["is_effective_pass"] = False
    formal["pending_note"] = (
        "不是 PASS：proposed gold 变更需用户确认后才生效；确认后仍须在全新 packet 上复核。"
        "当前结论仅为候选判定，不构成已生效门禁。")
    formal["basis"] = "proposed_gold"

    v_layer = _read_json(V_LAYER)
    v_checks = {
        "v_n": v_layer["counts"]["n"],
        "v_supported": v_layer["counts"]["supported"],
        "v_supported_rate": round(v_layer["counts"]["supported"] / v_layer["counts"]["n"], 4),
        "threshold_supported_rate": THRESHOLDS["v_supported_rate"],
        "note": "V 层为确定性短路构造检查，不经过语义判官；本次重算未改动 V 层。",
    }

    report = {
        "schema": "p3c-heldout-v3.2-rescore-audit-v1",
        "mode": "PROPOSED GOLD RESCORE / NOT AN EFFECTIVE GATE",
        "thresholds": THRESHOLDS,
        "v_layer": v_checks,
        "labels_reference": LABELS_OUT.name,
        "current_gold": {
            "source": str(SHEET.name),
            "structural": current_scenario["structural"],
            "gate_verdict": current_scenario["gate_verdict"],
            "judges": current_scenario["judges"],
        },
        "proposed_gold": {
            "source": "labels_proposed_v32.json (audit_15_v32.json 裁决替换 15 条，45 条继承)",
            "structural": proposed_scenario["structural"],
            "gate_verdict": formal,
            "judges": proposed_scenario["judges"],
        },
        "gate_verdict": formal,
        "current_gold_gate": {
            **current_scenario["gate_verdict"],
            "basis": "current_gold",
            "structural": current_scenario["structural"],
        },
        "a_v4_diagnostic_note": (
            "A_v4 为后验诊断判官（post-hoc diagnostic）：其三条证据-only 规则来自 v3.2 gold "
            "审计发现，且在与触发规则相同的 60 条标签上评测，不是留出集上的独立判官，"
            "gate_eligible=false；即使其全部指标达标，也不进入门禁结论，不能替代 A_v2。"
            "下表中 A_v4 的数字仅供诊断参考。"),
        "method_note": (
            "全部指标由本脚本从判官原始 labels 经 score_v32.compare() 重算得到，未抄用 "
            "gold_audit_v32.json 的 sensitivity 结果；阈值读取自 evaluate_gate_v32.THRESHOLDS，"
            "未做任何修改；balanced_accuracy = supported/partial/unsupported 三类 recall 算术平均；"
            "supported_specificity 仅在 gold 少数类（partial+unsupported）上计算。无联网调用。"),
    }
    JSON_OUT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")

    _write_md(report, current_scenario, proposed_scenario)

    # secret scan on newly written files
    hits: dict[str, list[str]] = {}
    for path in (LABELS_OUT, JSON_OUT, MD_OUT):
        text = path.read_text(encoding="utf-8")
        found = []
        for pat in SECRET_PATTERNS:
            found.extend(pat.findall(text))
        if found:
            hits[path.name] = sorted(set(found))

    print(json.dumps({
        "base_distribution": base_dist,
        "proposed_distribution": proposed_dist,
        "hardcase": {"current": current_scenario["structural"]["hardcase_supported"],
                     "proposed": proposed_scenario["structural"]["hardcase_supported"]},
        "minority": {"current": current_scenario["structural"]["minority"],
                     "proposed": proposed_scenario["structural"]["minority"]},
        "verdict": formal["status"],
        "reasons": formal["reasons"],
        "secret_hits": hits,
    }, ensure_ascii=False, indent=2))
    return 0


def _fmt_ratio(value: Any) -> str:
    return "—" if value is None else f"{value:.4f}"


def _write_md(report: dict[str, Any], current_scenario: dict[str, Any],
              proposed_scenario: dict[str, Any]) -> None:
    cur, prop = report["current_gold"], report["proposed_gold"]
    lines: list[str] = []

    lines += [
        "# P3c v3.2 — Proposed Gold 指标重算与门禁复判",
        "",
        "> **状态横幅**：本报告所有数字均由脚本从判官原始 labels 重算得到；proposed gold "
        "（15 条裁决替换）当前为 `PROPOSED_AWAITING_USER_CONFIRMATION`，**确认前不生效**；"
        "本报告**不构成已生效门禁结论**。A_v4 为后验诊断，不进入门禁判定。",
        "",
        "- 判定基准说明：`current_gold` 是已生效的用户 gold（其机械门禁结论见 "
        "`gate_eval_v32.json`，`PROBE_ONLY`）；`proposed_gold` 是待用户确认的敏感性基准。"
        "本文件在两套 gold 上按同一规则分别机械复判，两个结论均给出；两者都不构成已生效门禁。",
        f"- 复跑命令：`& D:\\Anaconda\\python.exe docs/evaluation/p3c_heldout_v3/probe_v32/rescore_audit_v32.py`",
        "",
        "## 1. 数据与分布",
        "",
        f"- 当前 gold（用户 `annotation_sheet_n_v3.csv`）：supported "
        f"{cur['structural']['distribution']['supported']} / partial "
        f"{cur['structural']['distribution']['partial']} / unsupported "
        f"{cur['structural']['distribution']['unsupported']}。",
        f"- Proposed gold（15 条裁决：0 supported / 9 partial / 6 unsupported；45 条继承）："
        f"supported {prop['structural']['distribution']['supported']} / partial "
        f"{prop['structural']['distribution']['partial']} / unsupported "
        f"{prop['structural']['distribution']['unsupported']}。",
        f"- 切片：hardcase {prop['structural']['hardcase_n']} 条，natural {prop['structural']['natural_n']} 条。",
        "",
    ]

    # comparison table
    lines += [
        "## 2. 当前 gold vs Proposed gold 逐判官对比（main, n=60）",
        "",
        "| 判官 | gold | 一致率 | κ | supported specificity | partial recall | unsupported recall | balanced acc |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for side in JUDGE_FILES:
        for tag, scenario in (("current", current_scenario), ("proposed", proposed_scenario)):
            b = scenario["judges"][side]["main"]
            lines.append(
                f"| {side} | {tag} | {b['agreement']['count']}/{b['n']} "
                f"({b['agreement']['ratio']:.4f}) | {b['kappa']} | "
                f"{b['supported_specificity']['correct']}/{b['supported_specificity']['total']} "
                f"({_fmt_ratio(b['supported_specificity']['ratio'])}) | "
                f"{b['recalls']['partial']['correct']}/{b['recalls']['partial']['total']} "
                f"({_fmt_ratio(b['recalls']['partial']['recall'])}) | "
                f"{b['recalls']['unsupported']['correct']}/{b['recalls']['unsupported']['total']} "
                f"({_fmt_ratio(b['recalls']['unsupported']['recall'])}) | "
                f"{_fmt_ratio(b['balanced_accuracy'])} |")
    lines.append("")

    # confusion matrices A_v2
    lines += ["## 3. 混淆矩阵（A_v2，3×3；行=gold，列=判官）", ""]
    for tag, scenario in (("current_gold", current_scenario), ("proposed_gold", proposed_scenario)):
        conf = scenario["judges"]["A_v2"]["main"]["confusion_3x3"]
        lines += [f"### A_v2 · {tag}", "",
                  "| gold \\ judge | supported | partial | unsupported | 行和 |",
                  "|---|---:|---:|---:|---:|"]
        for h in GOLD_LABELS_MD:
            row = conf[h]
            lines.append(f"| {h} | {row['supported']} | {row['partial']} | {row['unsupported']} | {sum(row.values())} |")
        col_sums = {j: sum(conf[h][j] for h in GOLD_LABELS_MD) for j in GOLD_LABELS_MD}
        lines.append(f"| 列和 | {col_sums['supported']} | {col_sums['partial']} | {col_sums['unsupported']} | {sum(col_sums.values())} |")
        lines.append("")

    cur_conf = current_scenario["judges"]["A_v2"]["main"]["confusion_3x3"]
    prop_conf = proposed_scenario["judges"]["A_v2"]["main"]["confusion_3x3"]
    delta_rows = [(h, j, cur_conf[h][j], prop_conf[h][j], prop_conf[h][j] - cur_conf[h][j])
                  for h in GOLD_LABELS_MD for j in GOLD_LABELS_MD
                  if cur_conf[h][j] != prop_conf[h][j]]
    lines += ["### 混淆矩阵 delta（A_v2，current → proposed；数值由两份 confusion 逐格计算）", "",
              "| gold → judge | current | proposed | delta |",
              "|---|---:|---:|---:|"]
    for h, j, a, b, d in delta_rows:
        lines.append(f"| {h} → {j} | {a} | {b} | {d:+d} |")
    if not delta_rows:
        lines.append("| （无变化格） | — | — | 0 |")
    lines.append("")

    # structural
    lines += [
        "## 4. 结构触发",
        "",
        "| 结构项 | 阈值 | current gold | proposed gold |",
        "|---|---:|---:|---:|",
        f"| hardcase supported 计数 | ≤ 20% | {cur['structural']['hardcase_supported']}/{cur['structural']['hardcase_n']} "
        f"({cur['structural']['hardcase_rate']:.1%}) | "
        f"{prop['structural']['hardcase_supported']}/{prop['structural']['hardcase_n']} "
        f"({prop['structural']['hardcase_rate']:.1%}) |",
        f"| N minority（60 − supported） | ≥ {report['thresholds']['minority_min']} | "
        f"{cur['structural']['minority']} | {prop['structural']['minority']} |",
        "",
    ]

    # gate checklist
    lines += ["## 5. 门禁逐项检查表（阈值未改动；两套 gold 分别复判）", "",
              "| 检查项 | 阈值 | current gold 值 / 判定 | proposed gold 值 / 判定 | 触发项 |",
              "|---|---:|---|---|---|"]
    a2_cur = current_scenario["judges"]["A_v2"]["gate_checks"]["checks"]
    a2_prop = proposed_scenario["judges"]["A_v2"]["gate_checks"]["checks"]
    label_map = [
        ("supported_specificity", "A_v2 supported specificity", "≥"),
        ("partial_recall", "A_v2 partial recall", "≥"),
        ("unsupported_recall", "A_v2 unsupported recall", "≥"),
        ("balanced_accuracy", "A_v2 balanced accuracy", "≥"),
        ("unclear_rate", "A_v2 unclear rate", "≤"),
    ]
    for key, name, op in label_map:
        cc, pc = a2_cur[key], a2_prop[key]
        thr = cc.get("threshold", cc.get("threshold_max"))
        cur_mark = "PASS" if cc["pass"] else "FAIL"
        prop_mark = "PASS" if pc["pass"] else "FAIL"
        trigger = "是" if not pc["pass"] else "否"
        lines.append(f"| {name} | {op} {thr} | {_fmt_ratio(cc['value'])} / {cur_mark} | "
                     f"{_fmt_ratio(pc['value'])} / {prop_mark} | {trigger} |")
    struct = prop["structural"]
    lines.append(f"| hardcase supported 比例 | > 20% 触发 | "
                 f"{cur['structural']['hardcase_rate']:.1%} / "
                 f"{'触发' if cur['structural']['hardcase_trigger'] else '未触发'} | "
                 f"{struct['hardcase_rate']:.1%} / {'触发' if struct['hardcase_trigger'] else '未触发'} | "
                 f"{'是' if struct['hardcase_trigger'] else '否'} |")
    lines.append(f"| N minority 下限 | ≥ 20 | {cur['structural']['minority']} / "
                 f"{'满足' if cur['structural']['minority_threshold_met'] else '不满足'} | "
                 f"{struct['minority']} / {'满足' if struct['minority_threshold_met'] else '不满足'} | "
                 f"{'是' if not struct['minority_threshold_met'] else '否'} |")
    lines.append("")

    # A_v4 note
    lines += ["## 6. A_v4 后验诊断说明", "", report["a_v4_diagnostic_note"], ""]
    v4 = proposed_scenario["judges"]["A_v4"]["main"]
    lines += [
        f"- A_v4（proposed gold，仅诊断）：一致率 {v4['agreement']['ratio']:.4f}，κ {v4['kappa']}，"
        f"specificity {_fmt_ratio(v4['supported_specificity']['ratio'])}，"
        f"partial recall {_fmt_ratio(v4['recalls']['partial']['recall'])}，"
        f"unsupported recall {_fmt_ratio(v4['recalls']['unsupported']['recall'])}，"
        f"balanced {_fmt_ratio(v4['balanced_accuracy'])}。",
        "- `gate_eligible=false`，上述数字不参与第 5 节门禁结论。",
        "",
    ]

    # conclusion
    cur_verdict = report["current_gold_gate"]
    verdict = report["gate_verdict"]
    cur_reasons = "；".join(cur_verdict["reasons"]) if cur_verdict["reasons"] else "无"
    prop_reasons = "；".join(verdict["reasons"]) if verdict["reasons"] else "无"
    lines += [
        "## 7. 结论",
        "",
        f"- **当前 gold（已生效用户 gold）：`{cur_verdict['status']}`**。触发/未达标项：{cur_reasons}。",
        f"- **Proposed gold（待用户确认的敏感性基准）：`{verdict['status']}`**。触发/未达标项：{prop_reasons}。",
        "",
        verdict["pending_note"],
        "",
        "## 8. 复跑命令",
        "",
        "```powershell",
        "& D:\\Anaconda\\python.exe docs/evaluation/p3c_heldout_v3/probe_v32/rescore_audit_v32.py",
        "```",
        "",
    ]
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")


GOLD_LABELS_MD = ("supported", "partial", "unsupported")


if __name__ == "__main__":
    raise SystemExit(main())
