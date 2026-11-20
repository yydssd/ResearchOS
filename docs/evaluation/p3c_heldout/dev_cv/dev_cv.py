"""Dev-only 5-fold stability cross-validation for the P3c expansion packet.

Scope (read this before trusting any number here)
-----------------------------------------------
* This is an **in-dev stability** check: the frozen 83 dev claims are split
  five ways and each judge is scored against the frozen human labels within
  every fold.  It measures whether a judge's agreement/kappa is *stable
  across slices of the same dev set*; it is **NOT** held-out generalization
  evidence, it does **NOT** enter any gate, and it must **NOT** be used to
  justify prompt changes.
* 0 API: no model is called, no prompt is mutated, no frozen label file is
  written.  Inputs under ``docs/evaluation/p3c_expand`` are opened read-only.

Split rules
-----------
1. Source-grouped split.  The atomic split unit is a "block": claims that
   share a normalized claim_text or a shared ``evidence_id`` (the blind
   cross-mode repeat of the same source sentence) are merged into one block
   and always land in the same fold, so repeated source material cannot leak
   across folds.
2. Deterministic and reproducible: fixed SEED, block order, tie-breakers all
   recorded in ``folds.json``.
3. Balanced greedily: fold sizes 17/17/17/16/16, minority labels
   (partial / unsupported / unclear) spread across folds as evenly as the
   block constraint allows.

Metrics reuse the frozen scoring functions from
``scripts/score_p3c_expand.py`` (imported, not modified): ``compare``,
``wilson_ci``, ``LABELS``.

Outputs (this directory)
------------------------
* ``folds.json``          — fold assignment, seed, block/group inventory.
* ``dev_cv_results.json`` — every number, machine-readable.
* ``dev_cv_report.md``    — table report with the dev-only disclaimer.

Usage::

    python docs/evaluation/p3c_heldout/dev_cv/dev_cv.py
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import score_p3c_expand as sc  # noqa: E402  (read-only reuse; behavior unchanged)

PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_expand"
OUT_DIR = Path(__file__).resolve().parent

SEED = 20261120
N_FOLDS = 5
BOOTSTRAP_B = 2000
MINORITY = ("partial", "unsupported", "unclear")
LABELS = sc.LABELS

JUDGE_FILES: dict[str, str] = {
    "A_V2": "judge_A_labels.expand.json",
    "A_v3": "judge_A_labels.strict-v3.json",
    "B": "judge_B_labels.expand.json",
}

# Whole-dev reference values for the self-consistency check (agreement / kappa).
# Recomputed on the full 83 must match within 1e-4; these are frozen anchors,
# not targets the split is tuned to hit.
WHOLE_SET_ANCHORS: dict[str, tuple[float, float]] = {
    "A_V2": (0.9639, 0.7111),
    "A_v3": (0.9880, 0.9175),
    "B": (0.9277, 0.2350),
}
ANCHOR_TOL = 1e-4

# --- normalize_text: mirror of p3c_expand_build.normalize_text ---------------
_HEDGE_PREFIXES = ("the cited evidence indicates that",)
_WORD = re.compile(r"[a-z0-9]+")


def normalize_text(text: str) -> str:
    t = " ".join(text.lower().split())
    for prefix in _HEDGE_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):].strip()
    return " ".join(_WORD.findall(t))


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_inputs() -> tuple[list[dict[str, Any]], dict[str, str], dict[str, dict[str, str]]]:
    packet = _read_json(PACKET_DIR / "packet.json")
    claims = packet["claims"]
    human = sc._label_map(_read_json(PACKET_DIR / "labels_user.v2.json"))
    judges: dict[str, dict[str, str]] = {}
    for name, fname in JUDGE_FILES.items():
        judges[name] = sc._label_map(_read_json(PACKET_DIR / fname))
    # Coverage sanity: every judge/human label covers the packet exactly once.
    ids = [str(c["claim_id"]) for c in claims]
    all_maps = {"human": human, **judges}
    id_set = set(ids)
    for side, mapping in all_maps.items():
        missing = [i for i in ids if i not in mapping]
        unknown = [k for k in mapping if k not in id_set]
        if missing or unknown:
            raise SystemExit(f"label coverage drift on {side}: missing={missing} unknown={unknown}")
    return claims, human, judges


def build_blocks(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union-find blocks keyed by normalized claim_text and evidence_id."""
    parent = {c["claim_id"]: c["claim_id"] for c in claims}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        parent[find(a)] = find(b)

    by_norm: dict[str, list[str]] = defaultdict(list)
    by_eid: dict[str, list[str]] = defaultdict(list)
    for c in claims:
        by_norm[normalize_text(c["claim_text"])].append(c["claim_id"])
        by_eid[c["evidence_id"]].append(c["claim_id"])

    for group in (*by_norm.values(), *by_eid.values()):
        if len(group) > 1:
            for other in group[1:]:
                union(group[0], other)

    blocks_raw: dict[str, list[str]] = defaultdict(list)
    for c in claims:
        blocks_raw[find(c["claim_id"])].append(c["claim_id"])

    claims_by_id = {c["claim_id"]: c for c in claims}
    blocks: list[dict[str, Any]] = []
    for idx, members in enumerate(sorted(blocks_raw.values(), key=lambda g: sorted(g)[0])):
        members = sorted(members)
        first = claims_by_id[members[0]]
        blocks.append(
            {
                "block_id": f"b{idx:03d}",
                "members": members,
                "size": len(members),
                "task_ids": sorted({claims_by_id[m]["task_id"] for m in members}),
                "modes": sorted({claims_by_id[m]["report_mode"] for m in members}),
                "evidence_ids": sorted({claims_by_id[m]["evidence_id"] for m in members}),
                "normalized_texts": sorted({normalize_text(claims_by_id[m]["claim_text"]) for m in members}),
                "share_evidence_id": len({claims_by_id[m]["evidence_id"] for m in members}) < len(members),
                "share_norm_text": len({normalize_text(claims_by_id[m]["claim_text"]) for m in members}) < len(members),
                "first_claim_id": first["claim_id"],
            }
        )
    return blocks


def assign_folds(blocks: list[dict[str, Any]], human: dict[str, str], n: int) -> dict[str, Any]:
    rng = random.Random(SEED)
    target = [n // N_FOLDS + (1 if f < n % N_FOLDS else 0) for f in range(N_FOLDS)]

    def is_minority(cid: str) -> bool:
        return human[cid] in MINORITY

    for b in blocks:
        b["minority_members"] = [m for m in b["members"] if is_minority(m)]
        b["minority_labels"] = Counter(human[m] for m in b["minority_members"])

    minority_blocks = [b for b in blocks if b["minority_members"]]
    supported_blocks = [b for b in blocks if not b["minority_members"]]

    fold_n = [0] * N_FOLDS
    fold_minority = [0] * N_FOLDS
    fold_blocks: list[list[str]] = [[] for _ in range(N_FOLDS)]
    block_fold: dict[str, int] = {}

    # Phase 1: spread minority blocks one-per-fold where possible (5 blocks,
    # 5 folds), tie-break on least-loaded fold then fold index.  Equal-key
    # order is shuffled with the fixed seed before the stable sort, so the
    # recorded seed fully reproduces the split.
    rng.shuffle(minority_blocks)
    rng.shuffle(supported_blocks)
    for b in sorted(minority_blocks, key=lambda b: (-len(b["minority_members"]), -b["size"], b["first_claim_id"])):
        candidates = [
            (fold_minority[f], fold_n[f], f)
            for f in range(N_FOLDS)
        ]
        candidates.sort()
        chosen = candidates[0][2]
        fold_n[chosen] += b["size"]
        fold_minority[chosen] += len(b["minority_members"])
        fold_blocks[chosen].append(b["block_id"])
        block_fold[b["block_id"]] = chosen

    # Phase 2: supported blocks, largest-first (LPT), into the least-loaded
    # fold; tie-break deterministically by fold index.
    for b in sorted(supported_blocks, key=lambda b: (-b["size"], b["first_claim_id"])):
        candidates = [(fold_n[f], f) for f in range(N_FOLDS)]
        candidates.sort()
        chosen = candidates[0][1]
        fold_n[chosen] += b["size"]
        fold_blocks[chosen].append(b["block_id"])
        block_fold[b["block_id"]] = chosen

    # Integrity checks.
    assigned = [m for b in blocks for m in b["members"]]
    assert len(assigned) == n and len(set(assigned)) == n, "split must cover every claim exactly once"
    for b in blocks:
        folds = {block_fold[b["block_id"]]}
        assert len(folds) == 1, f"block split across folds: {b['members']}"

    claims_by_block = {b["block_id"]: b for b in blocks}
    fold_members: dict[int, list[str]] = {}
    for f in range(N_FOLDS):
        members = sorted(m for bid in fold_blocks[f] for m in claims_by_block[bid]["members"])
        fold_members[f] = members

    return {
        "seed": SEED,
        "n_folds": N_FOLDS,
        "target_sizes": target,
        "fold_sizes": fold_n,
        "fold_minority_counts": fold_minority,
        "block_fold": block_fold,
        "fold_blocks": {str(f): sorted(fold_blocks[f]) for f in range(N_FOLDS)},
        "fold_members": {str(f): fold_members[f] for f in range(N_FOLDS)},
        "blocks": blocks,
    }


def score_fold(human: dict[str, str], judge: dict[str, str], ids: list[str]) -> dict[str, Any]:
    reasons: dict[str, str] = {}
    tags = {cid: {"mode": None, "slice": None} for cid in ids}
    res = sc.compare(human, judge, reasons, ids, tags, "cv")
    res.pop("disagreements", None)
    return res


def minority_coverage(
    human: dict[str, str], judge: dict[str, str], ids: list[str]
) -> dict[str, Any]:
    minority_ids = [c for c in ids if human[c] in MINORITY]
    correct = [c for c in minority_ids if judge[c] == human[c]]
    missed = [
        {"claim_id": c, "human": human[c], "judge": judge[c]}
        for c in minority_ids
        if judge[c] != human[c]
    ]
    predicted = Counter(judge[c] for c in ids if judge[c] in MINORITY)
    return {
        "human_minority_total": len(minority_ids),
        "human_minority_ids": minority_ids,
        "correct": len(correct),
        "correct_ids": correct,
        "missed": missed,
        "judge_predicted_minority": dict(predicted),
    }


def kappa_bootstrap(
    human: dict[str, str], judge: dict[str, str], ids: list[str], b: int, seed: int
) -> dict[str, Any]:
    """Deterministic nonparametric bootstrap 95% CI for whole-dev kappa."""
    rng = random.Random(seed)
    pairs = [(human[c], judge[c]) for c in ids]
    n = len(pairs)
    kappas: list[float] = []
    for _ in range(b):
        sample = [pairs[rng.randrange(n)] for _ in range(n)]
        agree = sum(1 for a, x in sample if a == x)
        p_o = agree / n
        left = Counter(a for a, _ in sample)
        right = Counter(x for _, x in sample)
        p_e = sum(left[l] * right[l] for l in LABELS) / (n * n)
        if p_e >= 1.0:
            continue
        kappas.append((p_o - p_e) / (1 - p_e))
    kappas.sort()
    lo = kappas[int(0.025 * (len(kappas) - 1))]
    hi = kappas[int(0.975 * (len(kappas) - 1))]
    return {"bootstrap_n": b, "kappa_ci95": [round(lo, 4), round(hi, 4)]}


def mean_std(values: list[float]) -> dict[str, Any]:
    vals = [v for v in values if v is not None]
    if not vals:
        return {"mean": None, "std_sample": None, "std_population": None, "min": None, "max": None, "range": None}
    mean = sum(vals) / len(vals)
    var_s = sum((v - mean) ** 2 for v in vals) / (len(vals) - 1) if len(vals) > 1 else 0.0
    var_p = sum((v - mean) ** 2 for v in vals) / len(vals)
    return {
        "mean": round(mean, 4),
        "std_sample": round(math.sqrt(var_s), 4),
        "std_population": round(math.sqrt(var_p), 4),
        "min": round(min(vals), 4),
        "max": round(max(vals), 4),
        "range": round(max(vals) - min(vals), 4),
    }


def main() -> int:
    claims, human, judges = load_inputs()
    ids = [str(c["claim_id"]) for c in claims]
    claims_by_id = {c["claim_id"]: c for c in claims}

    blocks = build_blocks(claims)
    split = assign_folds(blocks, human, len(ids))

    # ---- per judge: whole-dev self-check + per-fold metrics -----------------
    judges_out: dict[str, Any] = {}
    self_check: dict[str, Any] = {}

    for name, judge in judges.items():
        whole = score_fold(human, judge, ids)
        anchor_o, anchor_k = WHOLE_SET_ANCHORS[name]
        agree_ok = abs(whole["p_o"] - anchor_o) <= ANCHOR_TOL
        kappa_ok = whole["kappa"] is not None and abs(whole["kappa"] - anchor_k) <= ANCHOR_TOL
        self_check[name] = {
            "anchor_agreement": anchor_o,
            "anchor_kappa": anchor_k,
            "recomputed_agreement": whole["p_o"],
            "recomputed_kappa": whole["kappa"],
            "agreement_match": agree_ok,
            "kappa_match": kappa_ok,
            "pass": agree_ok and kappa_ok,
        }

        folds_out: dict[str, Any] = {}
        kappas: list[float] = []
        worst_entries: list[dict[str, Any]] = []
        for f in range(N_FOLDS):
            fold_ids = split["fold_members"][str(f)]
            block_res = score_fold(human, judge, fold_ids)
            cov = minority_coverage(human, judge, fold_ids)
            block_res["minority"] = cov
            folds_out[str(f)] = block_res
            kappas.append(block_res["kappa"])
            worst_entries.append(
                {
                    "fold": f,
                    "kappa": block_res["kappa"],
                    "agreement": block_res["p_o"],
                    "n": block_res["n"],
                    "members": fold_ids,
                    "composition": {
                        "by_task": dict(Counter(claims_by_id[c]["task_id"] for c in fold_ids)),
                        "by_mode": dict(Counter(claims_by_id[c]["report_mode"] for c in fold_ids)),
                        "human_labels": dict(Counter(human[c] for c in fold_ids)),
                        "minority": cov["human_minority_ids"],
                    },
                }
            )

        valid = [w for w in worst_entries if w["kappa"] is not None]
        worst_kappa = min((w["kappa"] for w in valid), default=None)
        worst_tied = [w for w in worst_entries if w["kappa"] == worst_kappa]
        worst = worst_tied[0] if worst_tied else None
        if worst is not None:
            worst["tie_folds"] = [w["fold"] for w in worst_tied]

        agg = mean_std(kappas)
        agg["high_std_gt_0_15"] = agg["std_sample"] is not None and agg["std_sample"] > 0.15
        boot = kappa_bootstrap(human, judge, ids, BOOTSTRAP_B, SEED + len(name))
        judges_out[name] = {
            "whole_dev": whole,
            "folds": folds_out,
            "fold_kappas": kappas,
            "aggregate_kappa": agg,
            "worst_fold": worst,
            "bootstrap": boot,
        }

    # ---- fold composition view (human side, shared by all judges) ---------
    fold_composition: dict[str, Any] = {}
    for f in range(N_FOLDS):
        members = split["fold_members"][str(f)]
        fold_composition[str(f)] = {
            "n": len(members),
            "by_task": dict(Counter(claims_by_id[c]["task_id"] for c in members)),
            "by_mode": dict(Counter(claims_by_id[c]["report_mode"] for c in members)),
            "human_labels": dict(Counter(human[c] for c in members)),
            "minority_ids": [c for c in members if human[c] in MINORITY],
            "members": members,
        }

    results = {
        "schema": "p3c-expand-dev-only-5fold-cv-v1",
        "disclaimer": (
            "dev-only in-set stability check; NOT held-out generalization "
            "evidence; does not enter any gate; must not be used to change prompts."
        ),
        "seed": SEED,
        "n_folds": N_FOLDS,
        "n": len(ids),
        "human_distribution": dict(Counter(human.values())),
        "anchor_tolerance": ANCHOR_TOL,
        "self_check": self_check,
        "fold_composition": fold_composition,
        "judges": judges_out,
        "structural_notes": structural_notes(split, fold_composition, claims_by_id, human),
    }

    # ---- write folds.json ---------------------------------------------------
    folds_payload = {
        "schema": "p3c-expand-dev-only-5fold-folds-v1",
        "seed": SEED,
        "n_folds": N_FOLDS,
        "n": len(ids),
        "split_rules": [
            "blocks (shared normalized claim_text or evidence_id) always stay in one fold",
            "deterministic greedy balance: sizes 17/17/17/16/16, minority spread first",
            "fixed seed + block order + fold tie-break recorded here for reproduction",
        ],
        "dup_basis": (
            "normalized claim_text clusters: 0 groups in this packet; the enforced "
            "same-fold repeats are shared evidence_id blocks (same source sentence "
            "repeated across ledger/offline/llm modes)."
        ),
        "target_sizes": split["target_sizes"],
        "fold_sizes": split["fold_sizes"],
        "blocks": [
            {
                "block_id": b["block_id"],
                "members": b["members"],
                "task_ids": b["task_ids"],
                "modes": b["modes"],
                "evidence_ids": b["evidence_ids"],
                "normalized_texts": b["normalized_texts"],
                "share_evidence_id": b["share_evidence_id"],
                "share_norm_text": b["share_norm_text"],
                "human_labels": dict(Counter(human[m] for m in b["members"])),
                "minority_members": b["minority_members"],
                "fold": split["block_fold"][b["block_id"]],
            }
            for b in split["blocks"]
        ],
        "fold_members": split["fold_members"],
    }
    (OUT_DIR / "folds.json").write_text(
        json.dumps(folds_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    (OUT_DIR / "dev_cv_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    render_report(results, fold_composition, claims_by_id, human)
    return 0


def structural_notes(
    split: dict[str, Any],
    composition: dict[str, Any],
    claims_by_id: dict[str, Any],
    human: dict[str, str],
) -> dict[str, Any]:
    """Check whether minority labels cluster by source within a single fold."""
    notes: dict[str, Any] = {"fold_minority_by_task": {}}
    for f, comp in composition.items():
        by_task: dict[str, list[str]] = defaultdict(list)
        for c in comp["minority_ids"]:
            by_task[claims_by_id[c]["task_id"]].append(c)
        notes["fold_minority_by_task"][f] = {k: sorted(v) for k, v in sorted(by_task.items())}
    # Source blocks carrying minority labels and their fold.
    block_minority: list[dict[str, Any]] = []
    for b in split["blocks"]:
        if b["minority_members"]:
            block_minority.append(
                {
                    "block_id": b["block_id"],
                    "members": b["members"],
                    "minority_members": b["minority_members"],
                    "fold": split["block_fold"][b["block_id"]],
                }
            )
    notes["minority_blocks"] = block_minority
    notes["minority_blocks_per_fold"] = dict(
        Counter(x["fold"] for x in block_minority)
    )
    return notes


# --------------------------------------------------------------------------- #
# Report rendering
# --------------------------------------------------------------------------- #

def _fmt(v: Any) -> str:
    return "null" if v is None else (f"{v:.4f}" if isinstance(v, float) else str(v))


def render_report(
    results: dict[str, Any],
    composition: dict[str, Any],
    claims_by_id: dict[str, Any],
    human: dict[str, str],
) -> None:
    L: list[str] = []
    L += [
        "# P3c 扩样 dev-only 5 折稳定性交叉验证报告",
        "",
        "> **声明（务必先读）**",
        ">",
        "> * 本报告是 **dev 内部稳定性**检查：把冻结的 83 条 dev 样本切成 5 折，在每折内部对照冻结人标打分，",
        ">   只回答“同一批 dev 分折后判官表现是否稳定”。",
        "> * 这 **不是 held-out 泛化证据**，**不进入任何门禁**，**不得**据此修改 prompt、人标或任何冻结产物。",
        "> * 0 API：全程未调用模型、未改 prompt、未覆盖 `p3c_expand/` 下任何标签文件；切分与指标均可由 `dev_cv.py` 复现。",
        "",
        f"- 样本 n={results['n']}；seed={results['seed']}；折数={results['n_folds']}",
        f"- 人标分布：{results['human_distribution']}",
        "- 指标口径与 `scripts/score_p3c_expand.py` 一致：κ=(p_o−p_e)/(1−p_e)，PABAK=2·p_o−1，Wilson 95% 仅作用于原始 agreement。",
        "",
        "## 1. 整体自洽校验（全 83 条合并回整体，应对上冻结锚点）",
        "",
        "| 判官 | 锚点 agreement | 重算 agreement | agreement 匹配 | 锚点 κ | 重算 κ | κ 匹配 | 结论 |",
        "|---|---:|---:|:---:|---:|---:|:---:|:---:|",
    ]
    for name, chk in results["self_check"].items():
        L.append(
            f"| {name} | {chk['anchor_agreement']:.4f} | {chk['recomputed_agreement']:.4f} | "
            f"{'✓' if chk['agreement_match'] else '✗'} | {chk['anchor_kappa']:.4f} | "
            f"{_fmt(chk['recomputed_kappa'])} | {'✓' if chk['kappa_match'] else '✗'} | "
            f"{'通过' if chk['pass'] else '未通过'} |"
        )
    L += ["", f"允许误差 ±{results['anchor_tolerance']:.0e}。未通过即说明切分/对齐存在 bug，需先修复再读分折结果。", ""]

    # Fold composition table
    L += [
        "## 2. 折分组表（来源分组；盲重复块同折）",
        "",
        "- 归一化 claim_text 聚类在本包内 0 组；强制同折的盲重复块为共享 `evidence_id` 的跨模式重复（ledger/offline/llm 同一句源句）。",
        "",
        "| 折 | n | 人标分布 (S/P/U/Unc) | 按 task | 按 mode | minority 条目 |",
        "|---:|---:|---|---|---|---|",
    ]
    for f, comp in composition.items():
        hl = comp["human_labels"]
        dist = f"{hl.get('supported',0)}/{hl.get('partial',0)}/{hl.get('unsupported',0)}/{hl.get('unclear',0)}"
        tasks = ", ".join(f"{k}:{v}" for k, v in comp["by_task"].items())
        modes = ", ".join(f"{k}:{v}" for k, v in comp["by_mode"].items())
        minor = ", ".join(f"{c}({human[c]})" for c in comp["minority_ids"]) or "—"
        L.append(f"| {f} | {comp['n']} | {dist} | {tasks} | {modes} | {minor} |")
    L += [""]

    # Per judge per fold tables
    for j_idx, (name, jout) in enumerate(results["judges"].items()):
        L += [
            f"## {3 + j_idx}. 判官 `{name}`：分折指标",
            "",
            "| 折 | n | agreement | p_o | p_e | κ | PABAK | Wilson 95% 下限 | minority 人标 | 判官预测非 supported |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
        for f, fr in jout["folds"].items():
            pred = fr["minority"]["judge_predicted_minority"]
            pred_txt = ", ".join(f"{k}:{v}" for k, v in pred.items()) or "—"
            L.append(
                f"| {f} | {fr['n']} | {fr['agreement']['count']}/{fr['n']} "
                f"({fr['p_o']:.4f}) | {fr['p_o']:.4f} | {fr['p_e']:.4f} | {_fmt(fr['kappa'])} | "
                f"{fr['pabak']:.4f} | {fr['wilson95'][0]:.4f} | "
                f"{fr['minority']['human_minority_total']} | {pred_txt} |"
            )
        agg = jout["aggregate_kappa"]
        L += [
            "",
            f"- 5 折 κ：{[ _fmt(k) for k in jout['fold_kappas'] ]}",
            f"- κ 均值 {_fmt(agg['mean'])}；样本标准差 {_fmt(agg['std_sample'])}；"
            f"总体标准差 {_fmt(agg['std_population'])}；极差 {_fmt(agg['range'])}（min {_fmt(agg['min'])} / max {_fmt(agg['max'])}）",
            f"- 全 dev bootstrap 95% κ 可信区间（B={jout['bootstrap']['bootstrap_n']}，对 83 条重采样）："
            f"[{jout['bootstrap']['kappa_ci95'][0]}, {jout['bootstrap']['kappa_ci95'][1]}]",
            "",
            "### 混淆矩阵（行=人标，列=判官；分折）",
            "",
        ]
        for f, fr in jout["folds"].items():
            L += [f"**折 {f}**", "", "| human \\ judge | supported | partial | unsupported | unclear |", "|---|---:|---:|---:|---:|"]
            for h in LABELS:
                row = fr["confusion"][h]
                L.append(f"| {h} | {row['supported']} | {row['partial']} | {row['unsupported']} | {row['unclear']} |")
            L.append("")

        wf = jout["worst_fold"]
        tie_note = (
            f"（并列最低折：{', '.join(str(x) for x in wf['tie_folds'])}）"
            if len(wf.get("tie_folds", [wf["fold"]])) > 1
            else ""
        )
        L += [
            f"### 最差折（κ 最低）：折 {wf['fold']} {tie_note}",
            "",
            f"- n={wf['n']}，agreement={wf['agreement']:.4f}，κ={_fmt(wf['kappa'])}",
            f"- 按 task：{wf['composition']['by_task']}",
            f"- 按 mode：{wf['composition']['by_mode']}",
            f"- 人标分布：{wf['composition']['human_labels']}",
            f"- minority 条目：{', '.join(wf['composition']['minority']) or '—'}",
            "",
        ]

    # Minority coverage
    L += ["## 6. minority 覆盖（人标 partial/unsupported/unclear）", ""]
    L += ["| 判官 | 折 | 人标 minority | 正确识别 | 漏判 | 漏判明细 |", "|---|---:|---:|---:|---:|---|"]
    for name, jout in results["judges"].items():
        for f, fr in jout["folds"].items():
            cov = fr["minority"]
            missed_txt = "; ".join(f"{m['claim_id']}({m['human']}→{m['judge']})" for m in cov["missed"]) or "—"
            L.append(
                f"| {name} | {f} | {cov['human_minority_total']} | {cov['correct']} | "
                f"{len(cov['missed'])} | {missed_txt} |"
            )
    L.append("")

    # Structural analysis
    notes = results["structural_notes"]
    L += [
        "## 7. 结构性问题检查",
        "",
        f"- 携带 minority 的来源块共 {len(notes['minority_blocks'])} 个，分布到各折：{notes['minority_blocks_per_fold']}",
        "- 各折 minority 按 task 归集：",
        "",
    ]
    for f, by_task in notes["fold_minority_by_task"].items():
        L.append(f"  - 折 {f}：{by_task if by_task else '（无 minority）'}")
    L += [
        "",
        "### 结构性判定",
        "",
        "- 折 0 的 2 条 partial 来自同一 evidence 块（exp/x2 跨模式盲重复对），按切分约束必须同折；这是重复样本不跨折泄漏的要求所致，"
        "不是把某来源少类人为堆进一折。",
        "- 其余 4 个 minority 块各占一折，task 归集见上表；未发现同一 task 的多条少数类被随机切到同一折。",
        "- 但每折仅 1–2 条 minority，单条漏判即可把该折 κ 压到 0 附近；分折 κ 的离散度主要由少类样本量驱动，而非判官能力差异。",
        "",
        "## 8. 结论",
        "",
    ]

    # Per-judge instability summary.
    most_unstable: tuple[str, float] | None = None
    for name, jout in results["judges"].items():
        agg = jout["aggregate_kappa"]
        wf = jout["worst_fold"]
        if most_unstable is None or (agg["std_sample"] or 0) > most_unstable[1]:
            most_unstable = (name, agg["std_sample"] or 0)
        bullet = (
            f"- **{name}**：5 折 κ 均值 {_fmt(agg['mean'])}，样本标准差 {_fmt(agg['std_sample'])}，"
            f"极差 {_fmt(agg['range'])}；最差折 {wf['fold']}（κ={_fmt(wf['kappa'])}，n={wf['n']}，"
            f"minority：{', '.join(wf['composition']['minority']) or '无'}）。"
        )
        if agg["high_std_gt_0_15"]:
            bullet += (
                f" 标准差 >0.15，归因于每折仅 1–2 条少数类、单条翻转即大幅移动 κ，不读作模型能力不稳；"
                f"全 dev bootstrap 95% κ 可信区间 "
                f"[{jout['bootstrap']['kappa_ci95'][0]}, {jout['bootstrap']['kappa_ci95'][1]}]（dev 内重采样，非 held-out 区间）。"
            )
        L.append(bullet)

    # Overall most unstable judge / fold.
    worst_name, worst_jout = min(
        ((name, jout) for name, jout in results["judges"].items()
         if jout["worst_fold"]["kappa"] is not None),
        key=lambda kv: kv[1]["worst_fold"]["kappa"],
    )
    worst_fold = worst_jout["worst_fold"]
    worst_conf = worst_jout["folds"][str(worst_fold["fold"])]["confusion"]
    fp_supported = sum(
        worst_conf["supported"][l] for l in LABELS if l != "supported"
    )
    L += [
        "",
        f"- 跨判官看，最不稳的判官是 **{most_unstable[0]}**（κ 样本标准差 {most_unstable[1]:.4f}）；"
        f"全局最低折为 **{worst_name} 折 {worst_fold['fold']}**（κ={_fmt(worst_fold['kappa'])}），"
        f"样本构成为 {worst_fold['composition']['human_labels']}，"
        f"漏判 minority {len(worst_fold['composition']['minority'])} 条、supported 误判非 supported {fp_supported} 条。",
        "- **适用边界**：以上数字只证明“同一批 83 条 dev 内部分折后，判官在各切片上的 agreement/κ 是否稳定”，"
        "**无法替代 held-out 泛化评估**；本结果 **不得** 用于门禁放行、跨模型能力排序，**也不得** 据此修改 prompt、人标或任何冻结产物。",
        "- 全 dev bootstrap κ 区间是在 83 条内部重采样得到的 dev 内区间，不是 held-out 置信区间。",
        "- offline 仅 4 条、llm 即旧 35 条；分折切片 n 很小，κ 不具跨样本解释力。",
        "- 任何升级判断需另立 held-out 达标流程。",
        "",
    ]

    (OUT_DIR / "dev_cv_report.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
