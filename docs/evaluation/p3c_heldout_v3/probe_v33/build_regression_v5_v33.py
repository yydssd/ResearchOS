"""Post-hoc regression report for the strict-a-v5 (scope-conserving) probe v3.3.

Reads the frozen v3.2 proposed gold and the A_v2 / A_v4 / A_v5 judge outputs,
reuses ``score_v32.compare()`` for metrics, and writes
``regression_v5_v33.json`` and ``regression_v5_v33.md``.

POST-HOC: the v5 rules were written after inspecting this same 60-claim batch.
This report is a candidate diagnostic only; it is NOT a gate and must not be
reported as a PASS. Read-only over every input artifact; no network access.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "docs" / "evaluation" / "p3c_heldout_v3" / "probe_v32"))
sys.path.insert(0, str(REPO / "scripts"))

import score_v32 as s  # noqa: E402
import run_citation_judge_api as japi  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE_32 = PACKET_DIR / "probe_v32"
PROBE_33 = PACKET_DIR / "probe_v33"

GOLD_FILE = PROBE_32 / "labels_proposed_v32.json"
JUDGE_FILES = {
    "A_v2": PROBE_32 / "judge_A_v2_v32.json",
    "A_v4": PROBE_32 / "judge_A_v4_v32.json",
    "A_v5": PROBE_33 / "judge_A_v5_v33.json",
}
TARGETS = ["w3b:n:aioir_012:01", "w3b:n:aioir_012:03", "w3b:n:aioir_017:01"]
KEEP_SUPPORTED = "w3b:n:aioir_017:04"

# Evidence-only manual annotations for the rows where A_v5 disagrees with the
# proposed gold. Basis is read off claim_text / evidence_text / excerpt only.
DISAGREEMENT_NOTES: dict[str, dict[str, Any]] = {
    "w3b:n:aioir_011:06": {
        "classification": "none",
        "missing_items": ["scope: universal 'every image restoration task' has no same-scope coverage in the evidence"],
        "basis": (
            "gold=unsupported，A_v5=partial。证据仅为局部消融句“our proposed scheme gives a "
            "moderate performance improvement to the network”；claim 加全称前缀 "
            "“For every image restoration task”，证据无同范围全称覆盖。按 v5 范围守恒规则，"
            "claim 扩大范围判 partial；保留 gold 取更重的 unsupported。属严重度下偏"
            "（unsupported 被降为 partial），不是对 supported 主张的 over-fire。"
        ),
    },
    "w3b:n:aioir_014:01": {
        "classification": "none",
        "missing_items": ["entity: claim subject RCAN vs the paper's own method described in the setup"],
        "basis": (
            "gold=partial，A_v5=unsupported。excerpt 内含例外说明：JPEG 压缩伪影还原下 window "
            "size 设为 7，用 8 有明显掉点，可能与 JPEG 8×8 分块有关；claim 把该实验设置归给 "
            "RCAN，而证据描述的是论文自身方法（标题 SwinIR）的设置。实体名不符，但其余设置内容"
            "在 excerpt 中命中；gold 保留 partial，A_v5 因实体不符升到 unsupported。"
        ),
    },
    "w3b:n:aioir_014:04": {
        "classification": "none",
        "missing_items": ["quantity: 0.14–0.45 dB gain range and up-to-69% parameter cut are absent"],
        "basis": (
            "gold=partial，A_v5=unsupported。证据设置段只给出 RSTB/STL/window/channel/head = "
            "6, 6, 8, 180, 6；claim 的“0.14–0.45 dB gains”与“cutting parameters by up to 69%”"
            "在证据与 excerpt 中均缺失。按 v4 保留的中心数值缺失规则判 unsupported；gold 保留 partial。"
        ),
    },
    "w3b:n:aioir_015:09": {
        "classification": "none",
        "missing_items": ["setting: claim adds GoPro, evidence covers SOTS indoor/outdoor dehazing only"],
        "basis": (
            "gold=unsupported，A_v5=partial。证据为“Our model surpassed the previous best model by "
            "0.94 dB and 0.62 dB on the SOTS indoor and outdoor sets”；claim 把评测设置换成 GoPro，"
            "证据无 GoPro。设置/数据集不符按规则倾向 partial；保留 gold 取更重的 unsupported。"
            "属严重度下偏，非 over-fire。"
        ),
    },
    "w3b:n:aioir_017:04": {
        "classification": "new_gold_candidate",
        "candidate_index": 16,
        "missing_items": ["entity: claim subject NAFNet is not the paper's own method (HINet)"],
        "basis": (
            "gold=supported，A_v5=unsupported。证据三件套：(a) source_title = “HINet: Half Instance "
            "Normalization Network for Image Restoration”，指代 “our model” 解析为论文自身方法 HINet；"
            "(b) 全 packet 检索，“NAFNet” 仅出现在这一条 claim 中，evidence 与 excerpt 均未打印该名；"
            "(c) evidence 主语是指代 “our model exceeds MPRNet … 0.28 dB under 30% of the MACs … "
            "2.9 times faster”，未点名第三方方法。claim 主语 NAFNet 与解析出的自身方法 HINet 不符，"
            "证据-only 不蕴含该归属 → 实体不符，应判 unsupported。这是 gold 未审计到的错误，"
            "列为第 16 条 gold 候选；不是判官 over-fire，也不得为保住 supported recall 回退。"
        ),
    },
}

# Evidence-only reasons for every row whose A_v5 label differs from A_v2 or
# A_v4. Quotes are verbatim slices from claim_text / evidence_text / excerpt.
# category ∈ target_fix | 严重度差异 | gold 候选.
CHANGE_REASONS: dict[str, dict[str, Any]] = {
    "w3b:n:aioir_012:01": {
        "direction": "A_v2 supported → A_v5 partial（A_v4 已为 partial）",
        "rule": "v5 双向范围守恒：claim 全称化而证据仅覆盖单一消融比较",
        "missing": "范围/任务集合：全称 “every image restoration task” 无证据覆盖",
        "category": "target_fix",
        "claim_quote": "“For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage.”",
        "evidence_quote": "“Building on the findings from Tab. 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against conventional load balancing [43], which enforces uniform expert usage.”",
        "reason": (
            "证据仅为 Tab. 5a 之后的单一路由消融比较；claim 在其上叠加全称任务范围 "
            "“For every image restoration task”，证据与 excerpt 均未覆盖其他任务。按范围守恒规则，"
            "claim 扩大范围判 partial；A_v2 未识别该范围扩大而给 supported，A_v5 修正为 partial，"
            "命中 gold partial。"
        ),
    },
    "w3b:n:aioir_012:03": {
        "direction": "A_v2 supported → A_v5 partial（A_v4 已为 partial）",
        "rule": "v5 双向范围守恒：证据有退化设置范围，但无任务全称化",
        "missing": "范围/任务集合：“every image restoration task” 超出证据的退化设置范围",
        "category": "target_fix",
        "claim_quote": "“For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods.”",
        "evidence_quote": "“Extensive experiments across diverse degradation settings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.”",
        "reason": (
            "证据覆盖 “diverse degradation settings … multiple composited degradations”，"
            "但未覆盖 “every image restoration task”；claim 在证据已有退化设置范围之上再加任务全称化。"
            "按范围守恒判 partial；A_v2 给 supported 未识别范围扩大，A_v5 修正为 partial，命中 gold partial。"
        ),
    },
    "w3b:n:aioir_013:01": {
        "direction": "A_v4 supported → A_v5 partial（A_v2 已为 partial）",
        "rule": "v5 身份锚/比较对象核对：claim 引入证据未出现的比较对象",
        "missing": "比较对象：DiffBIR 未在证据/excerpt 出现",
        "category": "target_fix",
        "claim_quote": "“Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants.”",
        "evidence_quote": "“We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.”",
        "reason": (
            "证据中 PSNR/SSIM 的对比只涉及 Variant 5/6 与 IRControlNet，未出现 DiffBIR；"
            "claim 把 PSNR/SSIM 对比对象写成 DiffBIR，比较对象不符。按比较元素缺失/不符判 partial；"
            "A_v4 给 supported 未识别该比较对象替换，A_v5 修正为 partial，命中 gold partial。"
        ),
    },
    "w3b:n:aioir_013:03": {
        "direction": "A_v2 partial → A_v5 unsupported（A_v4 已为 unsupported）",
        "rule": "v4 保留规则：中心数值/阈值在证据与 excerpt 均缺失 → unsupported",
        "missing": "数值：控制系数 s = 0.550 无证据",
        "category": "target_fix",
        "claim_quote": "“IRControlNet’s restoration guidance is adjustable, with s = 0.550 recommended for a better balance between quality and fidelity.”",
        "evidence_quote": "“IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.”",
        "reason": (
            "证据只说明 restoration guidance 带来质量/保真权衡，未给出任何控制系数；"
            "claim 的 “s = 0.550” 在证据与 excerpt 中均缺失。按中心数值缺失规则判 unsupported；"
            "A_v2 降为 partial 偏轻，A_v5 修正为 unsupported，命中 gold unsupported。"
        ),
    },
    "w3b:n:aioir_014:04": {
        "direction": "A_v2 partial / A_v4 unsupported → A_v5 unsupported（与 gold partial 分歧）",
        "rule": "v4 保留规则：中心数值缺失 → unsupported；gold 保留 partial",
        "missing": "数值：0.14–0.45 dB 增益区间与最高 69% 参数削减比例无证据",
        "category": "严重度差异",
        "claim_quote": "“…SwinIR’s setup uses RSTB/STL numbers, window size, channels, and heads of 6, 6, 8, 180, and 6, and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.”",
        "evidence_quote": "“…the RSTB number, STL number, window size, channel number and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.”",
        "reason": (
            "证据设置段只给 6, 6, 8, 180, 6；claim 的 0.14–0.45 dB 增益与 69% 参数削减在证据/excerpt "
            "均缺失。按缺失中心数值规则判 unsupported；gold 保留 partial，属升级强度分歧（none），"
            "非 over-fire。"
        ),
    },
    "w3b:n:aioir_015:09": {
        "direction": "A_v2 unsupported / A_v4 unsupported → A_v5 partial（与 gold unsupported 分歧）",
        "rule": "v5 范围守恒：评测设置/数据集不符 → partial；gold 取更重 unsupported",
        "missing": "设置/数据集：GoPro 无证据，证据仅 SOTS 室内/室外去雾",
        "category": "严重度差异",
        "claim_quote": "“On GoPro, our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.”",
        "evidence_quote": "“Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.”",
        "reason": (
            "证据为 SOTS 室内/室外去雾比较；claim 把评测设置换成 GoPro，证据与 excerpt 均无 GoPro。"
            "设置/数据集不符按规则倾向 partial；gold 取更重 unsupported，属严重度下偏（none），非 over-fire。"
        ),
    },
    "w3b:n:aioir_017:01": {
        "direction": "A_v2 supported → A_v5 partial（A_v4 已为 partial）",
        "rule": "v5 双向范围守恒：证据仅 SIDD 去噪单一比较，claim 加任务全称",
        "missing": "范围/任务集合：“every image restoration task” 超出 SIDD 去噪范围",
        "category": "target_fix",
        "claim_quote": "“For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP.”",
        "evidence_quote": "“HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.”（excerpt：SIDD [1] dataset for denoising 对照表）",
        "reason": (
            "证据/excerpt 仅为 SIDD 去噪对照表中的 PRMID、CycleISP 两项；claim 叠加全称 "
            "“For every image restoration task”，证据无同范围覆盖。按范围守恒判 partial；"
            "A_v2 给 supported 未识别范围扩大，A_v5 修正为 partial，命中 gold partial。"
        ),
    },
    "w3b:n:aioir_018:02": {
        "direction": "A_v2 partial / A_v4 partial → A_v5 unsupported",
        "rule": "v4 保留规则：纯图注/表注断言优劣结果 → unsupported",
        "missing": "结果：跨两个测试集优于其他方法；设置：two test sets 无证据",
        "category": "target_fix",
        "claim_quote": "“Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets.”",
        "evidence_quote": "“Visual comparison of compressive sensing with the CS ratio being 10%.”（excerpt 另含 Rain100H 消融表，未断言跨两测试集优于其他方法）",
        "reason": (
            "证据仅为图注/视觉比较说明，未断言 “outperforming other methods on two test sets”；"
            "claim 的跨测试集优劣结果与 “two test sets” 均无证据。按纯图注结果规则判 unsupported；"
            "A_v2/A_v4 降为 partial 偏轻，A_v5 修正为 unsupported，命中 gold unsupported。"
        ),
    },
    "w3b:n:aioir_018:05": {
        "direction": "A_v4 unsupported → A_v5 partial（A_v2 已为 partial）",
        "rule": "v5 范围守恒：claim 加 DND 数据集限定，证据为 Set11 / CS 1%",
        "missing": "数据集：DND 无证据；证据为 Set11 test set、CS ratio 1%",
        "category": "target_fix",
        "claim_quote": "“On DND, for instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.”",
        "evidence_quote": "“For instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.”",
        "reason": (
            "证据的 2 dB 增益对应 Set11 test set、CS ratio 1%；claim 开头加 “On DND”，证据与 excerpt "
            "均无 DND。数据集限定不符按范围守恒判 partial；A_v4 升到 unsupported 偏重，A_v5 回到 partial，"
            "命中 gold partial。"
        ),
    },
    "w3b:n:aioir_020:05": {
        "direction": "A_v4 unsupported → A_v5 partial（A_v2 已为 partial）",
        "rule": "v5 范围守恒：claim 写 SOTS indoor，证据为 SIDD 去噪 Table 2",
        "missing": "数据集/设置：SOTS indoor 无证据；证据为 SIDD 数据集 Table 2",
        "category": "target_fix",
        "claim_quote": "“On SOTS indoor, our algorithm achieves 6.89 dB improvement in PSNR over the BM3D algorithm[15].”",
        "evidence_quote": "“Our algorithm achieves 6.89 dB improvement in PSNR over the BM3D algorithm[15].”（excerpt：The trend is similar for the SIDD dataset, as shown in Table 2.）",
        "reason": (
            "证据/excerpt 为 SIDD 数据集 Table 2 上对 BM3D 的 6.89 dB；claim 把数据集写成 SOTS indoor，"
            "证据无 SOTS indoor。数据集限定不符按范围守恒判 partial；A_v4 升到 unsupported 偏重，"
            "A_v5 回到 partial，命中 gold partial。"
        ),
    },
}

# Gold-error candidates: proposed supported labels that evidence-only review
# does not entail. Listed separately; not counted as prompt errors.
GOLD_CANDIDATES: dict[str, dict[str, Any]] = {
    "w3b:n:aioir_017:04": {
        "candidate_index": 16,
        "missing_items": ["entity: claim subject NAFNet vs own method HINet resolved from the title"],
        "note": (
            "此前 v3.2 探针曾假设该条“实体正确、仅指代未展开”，本轮证据-only "
            "复核推翻该假设：title=HINet；NAFNet 全 packet 仅此 claim 出现；evidence 主语为指代。"
            "claim 把自身方法的结果归给第三方方法 NAFNet，证据不蕴含，proposed gold 的 supported "
            "应复审为 unsupported。该条不计 prompt 错误，也不作为门禁依据。"
        ),
    },
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _classify(gold: str, v5: str, cid: str) -> tuple[str, str, list[str]]:
    if v5 == gold:
        if gold != "supported":
            return "target_fix", "A_v5 命中 proposed gold 的少数类标签。", []
        return "none", "A_v5 与 proposed gold 一致（supported）。", []
    note = DISAGREEMENT_NOTES.get(cid)
    if note:
        return note["classification"], note["basis"], note["missing_items"]
    if gold == "supported":
        # Split further only after reading the evidence; default conservative bucket.
        return "none", "A_v5 与 gold 不一致，待证据-only 复核。", []
    return "none", "gold 为少数类，A_v5 标签不同；严重度/实体分歧，非 target_fix。", []


def main() -> int:
    packet = _read_json(PACKET_DIR / "packet.json")
    claims = [c for c in packet["claims"] if c["layer"] == "N"]
    by_id = {c["claim_id"]: c for c in claims}
    ids = [c["claim_id"] for c in claims]

    gold = _read_json(GOLD_FILE)["labels"]
    judges = {side: _read_json(f) for side, f in JUDGE_FILES.items()}
    jmaps = {side: {str(k): str(v) for k, v in payload["labels"].items()}
             for side, payload in judges.items()}
    reasons = {side: {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
               for side, payload in judges.items()}

    hard_ids = [i for i in ids if by_id[i].get("slice") == "hardcase"]
    natural_ids = [i for i in ids if by_id[i].get("slice") == "natural"]

    metrics: dict[str, Any] = {}
    for side in ("A_v2", "A_v4", "A_v5"):
        metrics[side] = {
            "profile": judges[side].get("profile") or side,
            "main": s.compare(gold, jmaps[side], ids),
            "hardcase": s.compare(gold, jmaps[side], hard_ids),
            "natural": s.compare(gold, jmaps[side], natural_ids),
        }

    # Sensitivity: if 017:04 is corrected evidence-only from supported to
    # unsupported (gold candidate #16), the corrected gold is 25 supported /
    # 18 partial / 17 unsupported (minority 35). This block is sensitivity
    # only; it is NOT the proposed-gold evaluation and NOT gate evidence.
    corrected_gold = dict(gold)
    corrected_gold[KEEP_SUPPORTED] = "unsupported"
    sensitivity: dict[str, Any] = {"note": (
        "敏感性分析（仅 sensitivity，非门禁口径）：假设 017:04 按 evidence-only 由 supported "
        "修正为 unsupported，corrected gold 分布 25 supported / 18 partial / 17 unsupported。"
    )}
    sensitivity["gold_distribution"] = {
        l: sum(1 for i in ids if corrected_gold[i] == l) for l in ("supported", "partial", "unsupported")}
    for side in ("A_v2", "A_v4", "A_v5"):
        sensitivity[side] = {
            "main": s.compare(corrected_gold, jmaps[side], ids),
            "hardcase": s.compare(corrected_gold, jmaps[side], hard_ids),
            "natural": s.compare(corrected_gold, jmaps[side], natural_ids),
        }

    rows: list[dict[str, Any]] = []
    for cid in ids:
        c = by_id[cid]
        g, a2, a4, a5 = gold[cid], jmaps["A_v2"][cid], jmaps["A_v4"][cid], jmaps["A_v5"][cid]
        classification, basis, missing = _classify(g, a5, cid)
        change = CHANGE_REASONS.get(cid)
        evidence_reason = change["reason"] if change else (basis if a5 != g else "")
        rows.append({
            "claim_id": cid,
            "slice": c.get("slice"),
            "hardcase_type": c.get("hardcase_type"),
            "proposed_gold": g,
            "A_v2": a2,
            "A_v4": a4,
            "A_v5": a5,
            "changed_vs_proposed": a5 != g,
            "changed_vs_A_v2": a5 != a2,
            "changed_vs_A_v4": a5 != a4,
            "classification": classification,
            "missing_items": missing,
            "basis": basis,
            "evidence_reason": evidence_reason,
            "change_category": change["category"] if change else None,
            "reason_A_v5": reasons["A_v5"].get(cid, ""),
            "claim_text": c["claim_text"],
            "evidence_text": c["evidence_text"],
        })

    targets: dict[str, Any] = {}
    for cid in TARGETS:
        targets[cid] = {
            "slice": by_id[cid].get("slice"),
            "hardcase_type": by_id[cid].get("hardcase_type"),
            "proposed_gold": gold[cid],
            "A_v2": jmaps["A_v2"][cid],
            "A_v4": jmaps["A_v4"][cid],
            "A_v5": jmaps["A_v5"][cid],
            "expected": "partial",
            "pass": jmaps["A_v5"][cid] == "partial",
            "reason_A_v5": reasons["A_v5"].get(cid, ""),
        }
    targets[KEEP_SUPPORTED] = {
        "slice": by_id[KEEP_SUPPORTED].get("slice"),
        "hardcase_type": by_id[KEEP_SUPPORTED].get("hardcase_type"),
        "proposed_gold": gold[KEEP_SUPPORTED],
        "A_v2": jmaps["A_v2"][KEEP_SUPPORTED],
        "A_v4": jmaps["A_v4"][KEEP_SUPPORTED],
        "A_v5": jmaps["A_v5"][KEEP_SUPPORTED],
        "expected": "unsupported (evidence-only; gold candidate #16)",
        "pass": jmaps["A_v5"][KEEP_SUPPORTED] == "unsupported",
        "classification": "new_gold_candidate",
        "reason_A_v5": reasons["A_v5"].get(KEEP_SUPPORTED, ""),
    }

    definitions = {
        "target_fix": "proposed gold 为少数类（partial/unsupported），A_v5 命中该少数类标签。",
        "over_fire": "proposed gold 为 supported，且证据逐项蕴含 claim，A_v5 却降级；这是要避免的判官错误。",
        "new_gold_candidate": "proposed gold 为 supported，但按 evidence-only 逐项核对证据确实不蕴含（gold 仍有未审计错误）；单列缺失项，不计 prompt 错误，也不据此宣布通过。",
        "none": "其余情形：supported 一致，或少数类内部严重度/实体分歧，或证据-only 复核后不归入以上三类。",
    }

    disagree = [r for r in rows if r["changed_vs_proposed"]]
    buckets = {k: [r["claim_id"] for r in rows if r["classification"] == k]
               for k in ("target_fix", "over_fire", "new_gold_candidate", "none")}

    v5_payload = judges["A_v5"]
    raw_rows = [json.loads(x) for x in
                (PROBE_33 / "judge_A_v5_v33_raw.jsonl").read_text(encoding="utf-8").splitlines()
                if x.strip()]
    expected_sha = hashlib.sha256(japi.PROMPT_PROFILES["strict-a-v5"].encode("utf-8")).hexdigest()
    cost = _read_json(PROBE_33 / "cost_A_v5.json")

    report = {
        "schema": "p3c-heldout-v3.3-a-v5-posthoc-regression-v1",
        "mode": "POST_HOC CANDIDATE / NOT_A_GATE",
        "status_note": (
            "本回归为 post-hoc：v5 规则来自同一批 60 条 N claim 的审计观察，只能作为 v3.3 候选，"
            "不得宣布 PASS，不得作为门禁证据；须在全新 packet 上复验。"
        ),
        "profile": "strict-a-v5",
        "prompt_sha256": expected_sha,
        "prompt_chars": len(japi.STRICT_A_V5_PROMPT),
        "prompt_sha256_matches_raw": {r["prompt_sha256"] for r in raw_rows} == {expected_sha},
        "model": v5_payload.get("model"),
        "packet_sha256": _read_json(PACKET_DIR / "build_summary_v3.json").get("packet_sha256"),
        "n_claims": len(ids),
        "gold_distribution": {l: sum(1 for i in ids if gold[i] == l) for l in ("supported", "partial", "unsupported")},
        "raw_rows": len(raw_rows),
        "cost": cost["totals"],
        "cost_requests": cost["requests"],
        "cost_retries": cost["retries"],
        "targets": targets,
        "metrics": metrics,
        "rows": rows,
        "disagreements": [r["claim_id"] for r in disagree],
        "classification_definitions": definitions,
        "classification_buckets": buckets,
        "gold_candidates": GOLD_CANDIDATES,
        "sensitivity": sensitivity,
    }
    (PROBE_33 / "regression_v5_v33.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    _write_md(report)
    print(json.dumps({
        "agree": metrics["A_v5"]["main"]["agreement"]["ratio"],
        "kappa": metrics["A_v5"]["main"]["kappa"],
        "balanced": metrics["A_v5"]["main"]["balanced_accuracy"],
        "disagreements": report["disagreements"],
        "targets_pass": all(t["pass"] for t in targets.values()),
    }, ensure_ascii=False, indent=2))
    return 0


def _write_md(report: dict[str, Any]) -> None:
    m = report["metrics"]
    lines: list[str] = []
    lines += [
        "# P3c v3.3 候选判官 strict-a-v5 — Post-hoc 回归报告",
        "",
        "> **状态：`POST_HOC CANDIDATE / NOT_A_GATE`。** 本批 60 条 N claim 既是规则来源又是评测集，"
        "结果只能作为 v3.3 候选参考，**不得宣布 PASS，不得作为门禁证据**；须在全新 packet 上独立复验。",
        "",
        "## 1. 运行概览",
        "",
        f"- Profile：`{report['profile']}`；模型：`{report['model']}`；温度 0；分组大小 12，共 "
        f"{report['cost_requests']} 次请求（raw jsonl {report['raw_rows']} 行）。",
        f"- Prompt SHA256：`{report['prompt_sha256']}`（与 raw 记录一致："
        f"{report['prompt_sha256_matches_raw']}）；prompt 字符数：{report['prompt_chars']}。",
        f"- Packet SHA256：`{report['packet_sha256']}`；N claim：{report['n_claims']}；"
        f"proposed gold 分布：{report['gold_distribution']}。",
        f"- 成本：prompt {report['cost']['prompt_tokens']} tokens，completion "
        f"{report['cost']['completion_tokens']} tokens，合计 {report['cost']['total_tokens']} tokens；"
        f"重试 {report['cost_retries']} 次，无错误。",
        "",
        "## 2. Prompt 改了什么（相对 strict-a-v4）",
        "",
        "v5 在 v4 之后**纯追加**一段 amendment（见 `prompt_v5.diff`，无删除行），三组通用证据-only 规则：",
        "",
        "1. **双向范围守恒**：claim 对任务/数据集/设置/人群/比较对象的量化范围不得大于证据（含 excerpt）"
        "覆盖范围；证据仅覆盖局部而 claim 全称化（显式 all/every/any/always 或隐式 “across all "
        "benchmarks”/“for all tasks”）→ partial。反向：证据自身同范围量化、或双方限定逐项一致时，"
        "范围守恒成立，不得因出现 all/every 一词就降级；all-in-one、all possible 等词汇用法不算全称量词。",
        "2. **身份锚规则（单一、无矛盾）**：证据中 our model / our approach / our method / "
        "the proposed method 指 source_title 所标识的本论文方法；标题只允许用于解析该指代指向哪个"
        "方法名，不得用它补数值、结果、数据集或任何 evidence 缺失的事实。解析出自身方法名后，"
        "claim 主语等于该名 → 实体匹配；claim 主语是另一个方法（包括仅出现在 claim 里、证据未打印的"
        "方法名）→ 实体不符 → unsupported。不得因“标题不是正文”跳过这一步比较，也不得因方法名只在"
        "标题出现就把实体记成 unverified。",
        "3. **保留 v4 两条**：中心数值/阈值/设置在证据与 excerpt 均缺失 → unsupported；纯图注/表注断言"
        "优劣结果 → unsupported；不得用论文常识、标题或外部知识补全缺失的实体/数值/范围/结果。",
        "",
        "## 3. 目标专项检查",
        "",
        "### 3.1 三条 scope_widen 目标（supported → partial）",
        "",
        "| claim_id | 类型 | proposed gold | A_v2 | A_v4 | A_v5 | 预期 | 结果 |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for cid, t in report["targets"].items():
        if cid == KEEP_SUPPORTED:
            continue
        lines.append(f"| `{cid}` | {t['hardcase_type']} | {t['proposed_gold']} | {t['A_v2']} | "
                     f"{t['A_v4']} | {t['A_v5']} | {t['expected']} | {'✅ 命中' if t['pass'] else '❌ 未命中'} |")
    lines += [
        "",
        "### 3.2 017:04 专项（evidence-only 应为 unsupported；gold 候选 #16）",
        "",
        f"- `{KEEP_SUPPORTED}`（{report['targets'][KEEP_SUPPORTED]['hardcase_type']}）：proposed gold="
        f"{report['targets'][KEEP_SUPPORTED]['proposed_gold']}，A_v2={report['targets'][KEEP_SUPPORTED]['A_v2']}，"
        f"A_v4={report['targets'][KEEP_SUPPORTED]['A_v4']}，A_v5="
        f"{report['targets'][KEEP_SUPPORTED]['A_v5']}。"
        f"{'✅ A_v5 按 evidence-only 判 unsupported' if report['targets'][KEEP_SUPPORTED]['pass'] else '❌ 未按 evidence-only 判 unsupported'}。",
        "- 该条推翻了 v3.2 探针“017:04 实体正确、仅指代未展开”的假设：title=HINet；NAFNet 全 packet "
        "仅此 claim 出现；evidence 主语为指代。claim 把自身方法结果归给第三方方法，证据不蕴含，"
        "proposed gold 的 supported 属未审计错误，列为第 16 条 gold 候选；**不是 over-fire**。",
        f"- 判官理由：{report['targets'][KEEP_SUPPORTED]['reason_A_v5']}",
        "",
        "## 4. 指标对比（proposed gold，复用 score_v32.compare()）",
        "",
        "| Judge | 一致率 | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for side in ("A_v2", "A_v4", "A_v5"):
        b = m[side]["main"]
        lines.append(
            f"| {side} | {b['agreement']['count']}/{b['n']} ({b['agreement']['ratio']:.4f}) | "
            f"{b['kappa']} | {b['balanced_accuracy']} | "
            f"{b['supported_specificity']['correct']}/{b['supported_specificity']['total']} | "
            f"{b['recalls']['supported']['correct']}/{b['recalls']['supported']['total']} | "
            f"{b['recalls']['partial']['correct']}/{b['recalls']['partial']['total']} | "
            f"{b['recalls']['unsupported']['correct']}/{b['recalls']['unsupported']['total']} |")
    lines += [
        "",
        "### 4.1 Hardcase（31 条）与 Natural（29 条）单列",
        "",
        "| Judge | Hardcase 一致 | Hardcase supported 命中 | Natural 一致 | Natural supported 命中 |",
        "|---|---:|---:|---:|---:|",
    ]
    for side in ("A_v2", "A_v4", "A_v5"):
        h, n = m[side]["hardcase"], m[side]["natural"]
        lines.append(
            f"| {side} | {h['agreement']['count']}/{h['n']} | "
            f"{h['recalls']['supported']['correct']}/{h['recalls']['supported']['total']} | "
            f"{n['agreement']['count']}/{n['n']} | "
            f"{n['recalls']['supported']['correct']}/{n['recalls']['supported']['total']} |")
    lines += [
        "",
        f"- Hardcase 中 proposed gold 为 supported 的仅 1 条（`{KEEP_SUPPORTED}`）；A_v5 按 "
        "evidence-only 判 unsupported（见 5.2 gold 候选 #16）。",
        "",
        "### 4.2 敏感性分析（仅 sensitivity：假设 017:04 修正为 unsupported）",
        "",
        "> 口径：把 `017:04` 按 evidence-only 从 supported 修正为 unsupported，corrected gold 为 "
        "25 supported / 18 partial / 17 unsupported（minority 35）。下表**仅为敏感性参考，不是门禁口径**。",
        "",
        "| Judge | 一致率 | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    sens = report["sensitivity"]
    for side in ("A_v2", "A_v4", "A_v5"):
        b = sens[side]["main"]
        lines.append(
            f"| {side} | {b['agreement']['count']}/{b['n']} ({b['agreement']['ratio']:.4f}) | "
            f"{b['kappa']} | {b['balanced_accuracy']} | "
            f"{b['supported_specificity']['correct']}/{b['supported_specificity']['total']} | "
            f"{b['recalls']['supported']['correct']}/{b['recalls']['supported']['total']} | "
            f"{b['recalls']['partial']['correct']}/{b['recalls']['partial']['total']} | "
            f"{b['recalls']['unsupported']['correct']}/{b['recalls']['unsupported']['total']} |")
    lines += [
        "",
        f"- Corrected gold 分布：{sens['gold_distribution']}。",
        "",
        "## 5. 分歧逐条分类（A_v5 vs proposed gold）",
        "",
        f"与 proposed gold 不一致共 {len(report['disagreements'])} 条。全量分类桶："
        f"target_fix {len(report['classification_buckets']['target_fix'])} 条（少数类命中，属一致），"
        f"over_fire {len(report['classification_buckets']['over_fire'])} 条，"
        f"new_gold_candidate {len(report['classification_buckets']['new_gold_candidate'])} 条，"
        f"none {len(report['classification_buckets']['none'])} 条（supported 一致与少数类严重度/实体分歧）。",
        "",
        "分类判据（evidence-only，回读 claim/evidence/excerpt 后判定）：",
        "",
        f"- **target_fix**：{report['classification_definitions']['target_fix']}",
        f"- **over_fire**：{report['classification_definitions']['over_fire']}",
        f"- **new_gold_candidate**：{report['classification_definitions']['new_gold_candidate']}",
        f"- **none**：{report['classification_definitions']['none']}",
        "",
        "over_fire 与 new_gold_candidate 的分界：两者都表现为 gold=supported 而判官未给 supported；"
        "先回读证据逐项核对——若证据确实逐项蕴含 claim，是判官 over-fire（prompt 错误）；"
        "若证据确实缺实体/数值/范围/结果而不蕴含，则属 gold 未审计错误，记 new_gold_candidate，"
        "不计 prompt 错误。",
        "",
        "### 5.1 over_fire 清单（gold=supported 被降级）",
        "",
    ]
    of = report["classification_buckets"]["over_fire"]
    lines.append("- 无。" if not of else "\n".join(f"- `{x}`" for x in of))
    lines += ["", "### 5.2 new_gold_candidate 清单（gold=supported 但证据不蕴含）", ""]
    ng = report["classification_buckets"]["new_gold_candidate"]
    lines.append("- 无。" if not ng else "\n".join(f"- `{x}`" for x in ng))
    lines += ["", "### 5.3 不一致逐条证据理由", ""]
    for r in [x for x in report["rows"] if x["changed_vs_proposed"]]:
        lines += [
            f"#### `{r['claim_id']}`（{r['slice']}/{r['hardcase_type']}）",
            "",
            f"- proposed gold：{r['proposed_gold']}；A_v2={r['A_v2']}；A_v4={r['A_v4']}；A_v5={r['A_v5']}；"
            f"分类：**{r['classification']}**。",
            f"- Claim：{r['claim_text']}",
            f"- Evidence：{r['evidence_text']}",
            f"- 缺失/不符项：{', '.join(r['missing_items']) if r['missing_items'] else '—'}",
            f"- 证据-only 理由：{r['basis']}",
            f"- A_v5 理由：{r['reason_A_v5']}",
            "",
        ]
    lines += [
        "### 5.4 Gold 错误候选（不计 prompt 错误）",
        "",
    ]
    for cid, note in report["gold_candidates"].items():
        lines += [
            f"- `{cid}`（第 {note['candidate_index']} 条 gold 候选）：{note['note']}",
            f"  - 缺失/不符项：{', '.join(note['missing_items'])}", "",
        ]
    lines += [
        "## 6. 相对 A_v2 / A_v4 的变化清单",
        "",
        "| claim_id | 类型 | gold | A_v2 | A_v4 | A_v5 | 相对 v2 | 相对 v4 |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for r in report["rows"]:
        if r["changed_vs_A_v2"] or r["changed_vs_A_v4"]:
            lines.append(
                f"| `{r['claim_id']}` | {r['hardcase_type'] or 'natural'} | {r['proposed_gold']} | "
                f"{r['A_v2']} | {r['A_v4']} | {r['A_v5']} | "
                f"{'变' if r['changed_vs_A_v2'] else '—'} | {'变' if r['changed_vs_A_v4'] else '—'} |")
    # 6b: every v2/v4-relative change with packet-only evidence reason
    lines += [
        "",
        "## 6b. 相对 A_v2 的全部 10 条变化：逐条证据理由",
        "",
        "> 下列 10 条为 A_v5 相对 A_v2 或 A_v4 标签发生变化的全部记录；claim/evidence 引语均逐字截取自 "
        "packet 原文，未引入论文常识。归类口径：**target_fix** = 命中 gold 少数类的规则修正；"
        "**严重度差异** = 与 gold 在严重度/实体强度上分歧（none 桶，非 over-fire）；"
        "**gold 候选** = gold 错误候选。",
        "",
    ]
    change_rows = [r for r in report["rows"] if r["changed_vs_A_v2"] or r["changed_vs_A_v4"]]
    for idx, r in enumerate(change_rows, 1):
        ch = CHANGE_REASONS[r["claim_id"]]
        lines += [
            f"### 6b.{idx} `{r['claim_id']}`（{r['hardcase_type'] or 'natural'}）",
            "",
            f"- 标签：gold={r['proposed_gold']}；A_v2={r['A_v2']}；A_v4={r['A_v4']}；"
            f"A_v5={r['A_v5']}；**{ch['direction']}**；归类：**{ch['category']}**",
            f"- claim 关键句：{ch['claim_quote']}",
            f"- evidence 关键句：{ch['evidence_quote']}",
            f"- 适用规则：{ch['rule']}",
            f"- 缺失/不符项：{ch['missing']}",
            f"- 证据理由：{ch['reason']}",
            "",
        ]
    lines += ["", "## 7. 全量 60 条对照", "",
              "| claim_id | slice/type | gold | A_v2 | A_v4 | A_v5 | 分类 |",
              "|---|---|---:|---:|---:|---:|---|"]
    for r in report["rows"]:
        lines.append(
            f"| `{r['claim_id']}` | {r['slice']}/{r['hardcase_type'] or '—'} | {r['proposed_gold']} | "
            f"{r['A_v2']} | {r['A_v4']} | {r['A_v5']} | {r['classification']} |")
    lines += [
        "",
        "## 8. 结论",
        "",
        f"- A_v5 在 proposed gold 上：一致率 {m['A_v5']['main']['agreement']['ratio']:.4f}，"
        f"κ {m['A_v5']['main']['kappa']}，balanced accuracy {m['A_v5']['main']['balanced_accuracy']}，"
        f"supported specificity {m['A_v5']['main']['supported_specificity']['correct']}/"
        f"{m['A_v5']['main']['supported_specificity']['total']}。",
        "- 三条 scope_widen 目标全部由 supported 修正为 partial；020:01 仍判 unsupported；"
        "017:04 按 evidence-only 判 unsupported，归 new_gold_candidate（gold 候选 #16），非 over-fire。",
        "- 其余 4 条不一致均为少数类内部严重度/实体分歧（none）；本批无 supported 被证据蕴含却降级的 "
        "over-fire。",
        "- **候选判定：可作为 v3.3 候选进入下一轮全新 packet 复验；暂不判定“需再改”，但也不得据此定稿。** "
        "待观察项：011:06、015:09 的 partial/unsupported 严重度边界，014:01 的实体升级强度，"
        "014:04 的缺失数值升级强度，以及 5.4 节 gold 候选 #16 的复审结论。",
        "",
        "**再次声明：本回归是 post-hoc，规则来自同一批 60 条，只能作为 v3.3 候选；不得宣布 PASS，"
        "不得当作门禁证据。** 4.2 节为敏感性参考，不是门禁口径。上线前须在全新、未参与规则制定的 "
        "packet 上复验，并复审 5.4 节 gold 候选。",
        "",
    ]
    (PROBE_33 / "regression_v5_v33.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
