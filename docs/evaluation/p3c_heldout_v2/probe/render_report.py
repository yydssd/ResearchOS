"""Render PROBE_REPORT.md from score_probe.json (read-only over probe artifacts)."""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v2"
PROBE_DIR = PACKET_DIR / "probe"

LABELS = ("supported", "partial", "unsupported", "unclear")
SIDE_NAME = {"A_v3": "A v3 (strict-a-v3)", "A_v2": "A V2 (strict-a-v2)", "B": "B (baseline)"}
SIDE_ORDER = ("A_v3", "A_v2", "B")


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    score = _read(PROBE_DIR / "score_probe.json")
    pre = _read(PROBE_DIR / "precheck.json")
    packet = _read(PACKET_DIR / "packet.json")
    by_id = {c["claim_id"]: c for c in packet["claims"]}
    human = _read(PACKET_DIR / "labels_user.json")["labels"]

    judge_labels: dict[str, dict[str, str]] = {}
    cost_files = {"A_v3": "cost_A_v3.json", "A_v2": "cost_A_v2.json", "B": "cost_B.json"}
    raw_costs: dict[str, dict] = {}
    for side in SIDE_ORDER:
        payload = _read(PROBE_DIR / {
            "A_v3": "judge_A_v3_heldout.json", "A_v2": "judge_A_v2_heldout.json",
            "B": "judge_B_heldout.json"}[side])
        judge_labels[side] = {str(k): str(v) for k, v in payload["labels"].items()}
        raw_costs[side] = _read(PROBE_DIR / cost_files[side])

    L: list[str] = []
    w = L.append

    w("# P3c Held-out v2 · Specificity Probe 报告")
    w("")
    w("> **状态：`PROBE_ONLY / NOT_A_GATE`** — 本批仅作为 specificity / probe 运行，**不恢复门禁**，")
    w("> 不产出 `MEASURED_CANDIDATE` 结论；未因 probe 结果修改任何 prompt。")
    w("")
    w("- HEAD：`4526685`；模型：`deepseek-flash`，temperature 0；判官 profile 冻结未改。")
    w(f"- 样本：{score['packet_n']} 行 = {score['originals_n']} 条唯一原件 + {score['duplicates_n']} 条盲重复副本。")
    w(f"- 人标（全部 113 行）：supported {score['human_distribution_all']['supported']} / "
      f"partial {score['human_distribution_all']['partial']} / "
      f"unsupported {score['human_distribution_all']['unsupported']} / "
      f"unclear {score['human_distribution_all']['unclear']}。")
    w(f"- 人标（101 原件）：supported {score['human_distribution_originals']['supported']} / "
      f"partial {score['human_distribution_originals']['partial']} / "
      f"unsupported {score['human_distribution_originals']['unsupported']} / "
      f"unclear {score['human_distribution_originals']['unclear']}。")
    w("")

    # 1. Precheck
    w("## 1. 预检结果（第二遍独立核对）")
    w("")
    w(f"- `labels_user.json`：{pre['labels_n']}/113 全覆盖；id 唯一；无 unknown、无重复、无非法标签。")
    w(f"- packet 113 条与 CSV 113 行 id 集合一致：{'是' if pre['csv_packet_id_set_match'] else '否'}。")
    w(f"- 原件 {pre['originals_n']} 条，副本 {pre['duplicates_n']} 条；`duplicate_of` 映射与 `build_summary.json` 一致，副本文本/证据与原件逐字相同。")
    w("- 副本标签全部继承原件标签："
      f"{'一致' if not pre['duplicate_inheritance_mismatch'] else pre['duplicate_inheritance_mismatch']}。")
    w("")
    w("### 1.1 与 diff 表逐条核对")
    w("")
    w("| claim_id | diff 口径 | 人标 | 备注 |")
    w("|---|---|---|---|")
    diff_rows = [
        ("ho2:aioir_006:23", "supported", "实质 diff"),
        ("ho2:aioir_008:09", "unsupported", "实质 diff；内容完全不同"),
        ("ho2:aioir_010:11", "supported", "实质 diff（sheet 内写作 support，归一为 supported）"),
        ("ho2:aioir_010:25", "supported", "实质 diff"),
        ("ho2:aioir_007:20", "supported", "仅空白/换行差异，按 supported"),
        ("ho2:aioir_006:04", "supported", "仅空白/换行差异，按 supported"),
    ]
    for cid, expected, note in diff_rows:
        w(f"| {cid} | {expected} | {human[cid]} | {note} |")
    w("")
    w("### 1.2 原件风险标签计数（101 条口径）")
    w("")
    w("| tag | 条数 |")
    w("|---|---:|")
    for tag, n in pre["risk_tag_counts_originals"].items():
        w(f"| {tag} | {n} |")
    w("")
    w("> 注：41 条 `footnote` 标签经人工确认**全部是普通引用标记**，不是 correction / erroneous 脚注；")
    w("> 本报告不把它们当作 minority 证据。")
    w("")

    # 2. Run overview
    w("## 2. 跑批概况")
    w("")
    w("| 判官 | profile | prompt 字符数 | 分组 | 成功调用 |")
    w("|---|---|---:|---|---:|")
    for side in SIDE_ORDER:
        c = score["costs"][side]
        w(f"| {SIDE_NAME[side]} | `{c['profile']}` | "
          f"{raw_costs[side]['prompt_chars']} | 9×12 + 1×5 | {c['requests']} |")
    w("")
    w("- 三个判官各跑 113 行、10 组；**成功 group 调用共 30 次**。")
    w("- 首进程 A v3 第 3 组模型把 id `ho2:aioir_010:09` 误写为 `ho2:aioir_010:09b`（格式抖动，id 校验失败）；")
    w("  按纪律立即停止，未换 key、未换参数；续跑沿用同一 frozen 配置，该组一次通过。续跑后各判官 `retries=0`。")
    w("- 三个 raw 文件的 `prompt_sha256` 均与冻结 profile 哈希一致（每判官单一哈希）；secret 扫描 clean，raw 中无 key、无完整 system prompt。")
    val_ok = all(
        not v["labels_missing"] and not v["ids_unknown"] and not v["ids_duplicate"]
        and not v["invalid_labels"] and v["n_labeled"] == 113
        for v in score["validation"].values())
    w(f"- 判官标签校验：{'三方均 113/113，无缺失/unknown/重复/非法标签' if val_ok else '存在校验异常，见 score_probe.json'}。")
    w("")

    # 3. Main metrics
    w("## 3. 主指标（仅 101 条原件；副本不并入主 κ）")
    w("")
    w("| 判官 | agreement | p_o | p_e | κ | PABAK | Wilson 95% | 判官分布 S/P/U/Unc | supported recall | unsupported recall | FP |")
    w("|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|")
    for side in SIDE_ORDER:
        j = score["judges"][side]
        m = j["main"]
        dist = m["judge_distribution"]
        w(f"| {SIDE_NAME[side]} | {m['agreement']['count']}/{m['n']} "
          f"({m['agreement']['ratio']:.4f}) | {m['p_o']:.4f} | {m['p_e']:.4f} | "
          f"{m['kappa']:.4f} | {m['pabak']:.4f} | [{m['wilson95'][0]:.4f}, {m['wilson95'][1]:.4f}] | "
          f"{dist['supported']}/{dist['partial']}/{dist['unsupported']}/{dist['unclear']} | "
          f"{j['supported_recall']['correct']}/{j['supported_recall']['total']} "
          f"({j['supported_recall']['ratio']:.4f}) | "
          f"{j['unsupported_recall']['correct']}/{j['unsupported_recall']['total']} "
          f"({j['unsupported_recall']['ratio']:.4f}) | {j['false_positive_count']} |")
    w("")

    # 4. Degeneration
    w("## 4. prevalence 退化声明（κ 不可作门禁）")
    w("")
    w("- 原件人标为 **100 supported / 1 unsupported / 0 partial**，少数类仅 1 条。")
    w("- 三方 `p_e` 分别为 "
      f"{score['judges']['A_v3']['main']['p_e']:.4f} / "
      f"{score['judges']['A_v2']['main']['p_e']:.4f} / "
      f"{score['judges']['B']['main']['p_e']:.4f}，均接近 1；"
      "κ 的分母 `1 − p_e` 很小，少数类单条翻转即可令 κ 大幅摆动。")
    w("- 因此本批 κ **只能作描述性参考，不能作为门禁统计量**；Wilson 区间只对原始 agreement 有效。")
    w("- **partial 召回完全未测**：本批 0 条 partial 人标；任何 partial 识别能力的结论都不能从本批推出。")
    w("")

    # 5. Confusion matrices
    w("## 5. 混淆矩阵（行=人标，列=判官；101 原件）")
    w("")
    for side in SIDE_ORDER:
        m = score["judges"][side]["main"]
        w(f"### {SIDE_NAME[side]}")
        w("")
        w("| human \\ judge | supported | partial | unsupported | unclear |")
        w("|---|---:|---:|---:|---:|")
        for h in LABELS:
            row = m["confusion"][h]
            w(f"| {h} | {row['supported']} | {row['partial']} | {row['unsupported']} | {row['unclear']} |")
        w("")

    # 6. FP lists
    w("## 6. 误杀清单（人标 supported，判官判非 supported）")
    w("")
    for side in SIDE_ORDER:
        j = score["judges"][side]
        w(f"### {SIDE_NAME[side]} — {j['false_positive_count']} 条")
        w("")
        if not j["false_positives"]:
            w("- 无。")
            w("")
            continue
        w("| claim_id | 判官判定 | risk_tags | claim 首 80 字符 | reason 摘录 |")
        w("|---|---|---|---|---|")
        for fp in j["false_positives"]:
            tags = ",".join(fp["risk_tags"]) or "—"
            reason = fp["reason"].replace("|", "/")
            head = fp["claim_head"].replace("|", "/")
            w(f"| {fp['claim_id']} | {fp['judge']} | {tags} | {head} | {reason} |")
        w("")

    w("### 6.1 A v3 相对 A V2 的新增误杀")
    w("")
    new_fps = score["v3_new_fps_vs_v2"]
    if not new_fps:
        w("- 无新增。")
    else:
        w("| claim_id | A V2 | A v3 | risk_tags | claim 首 80 字符 | A v3 reason |")
        w("|---|---|---|---|---|---|")
        for x in new_fps:
            tags = ",".join(x["risk_tags"]) or "—"
            w(f"| {x['claim_id']} | {x['v2']} | {x['v3']} | {tags} | "
              f"{x['claim_head'].replace('|', '/')} | {x['reason_v3'].replace('|', '/')} |")
    w("")

    # 7. Slices
    w("## 7. 按 risk tag 分片（100 条 supported 原件上的误杀数）")
    w("")
    w("| 分片 | n | A v3 FP | A V2 FP | B FP |")
    w("|---|---:|---:|---:|---:|")
    slice_names = [("footnote", "footnote"), ("qualifier", "qualifier"), ("table", "table"),
                   ("trade-off", "trade-off"), ("verbatim", "verbatim"), ("no_tag", "无标签")]
    for key, label in slice_names:
        blk = score["tag_slices"][key]
        w(f"| {label} | {blk['n']} | {blk['judges']['A_v3']['fp_count']} | "
          f"{blk['judges']['A_v2']['fp_count']} | {blk['judges']['B']['fp_count']} |")
    w("")
    w("> 标签为多选；`verbatim` 与其他标签重叠。footnote 分片的 3 条误杀均挂普通引用标记，")
    w("> 不构成“脚注推翻数字”的真实 correction 场景。")
    w("")

    # 8. Target case
    t = score["target_008_09"]
    w("## 8. 唯一 unsupported 专项：`ho2:aioir_008:09`")
    w("")
    w(f"- **人标**：`{t['human']}`")
    w(f"- **Claim**：{t['claim']}")
    w(f"- **Evidence**：{t['evidence']}")
    w("")
    w("| 判官 | 判定 | reason |")
    w("|---|---|---|")
    for side in SIDE_ORDER:
        d = t["judges"][side]
        w(f"| {SIDE_NAME[side]} | {d['label']} | {d['reason'].replace('|', '/')} |")
    w("")
    w("- 三方均判 `unsupported`，**唯一少数类被全部抓到**（unsupported recall 1/1）；")
    w("  理由一致指向实体/主题不匹配：证据讲 prompt token 嵌入聚类，claim 讲深度学习方法泛化能力受限。")
    w("")

    # 9. Duplicate consistency
    w("## 9. 盲重复一致性（12 对，只算模型一致性，不进主 κ）")
    w("")
    w("| 判官 | 一致 / 12 | 比例 |")
    w("|---|---:|---:|")
    for side in SIDE_ORDER:
        c = score["duplicate_consistency"][side]
        w(f"| {SIDE_NAME[side]} | {c['matches']}/{c['total']} | {c['ratio']:.4f} |")
    w("")
    w("| 原件 | 原件判定 | 副本 | 副本判定 | A v3 | A V2 | B |")
    w("|---|---|---|---|---|---|---|")
    pairs = score["duplicate_consistency"]["A_v3"]["pairs"]
    for p in pairs:
        o, d = p["orig"], p["dup"]
        l3 = judge_labels["A_v3"][o], judge_labels["A_v3"][d]
        l2 = judge_labels["A_v2"][o], judge_labels["A_v2"][d]
        lb = judge_labels["B"][o], judge_labels["B"][d]
        mark = "✗" if not p["match"] else "✓"
        w(f"| {o} | {l3[0]} | {d} | {l3[1]} | {l3[0]}/{l3[1]} {mark} | "
          f"{l2[0]}/{l2[1]} | {lb[0]}/{lb[1]} |")
    w("")
    w("- 唯一不匹配对：`ho2:aioir_009:04`（原件 partial）↔ `ho2:aioir_009:26`（副本 supported），")
    w("  A v3 与 A V2 均在此对翻转；B 12/12 一致。该原件本身即一条误杀，翻转发生在边界条目上。")
    w("")

    # 10. Cost
    w("## 10. 成本")
    w("")
    w("| 判官 | profile | calls | prompt tokens | completion tokens | total tokens | wall s |")
    w("|---|---|---:|---:|---:|---:|---:|")
    tot = {"prompt": 0, "completion": 0, "total": 0, "wall": 0.0, "calls": 0}
    for side in SIDE_ORDER:
        c = score["costs"][side]
        t = c["totals"]
        w(f"| {SIDE_NAME[side]} | `{c['profile']}` | {c['requests']} | "
          f"{t['prompt_tokens']} | {t['completion_tokens']} | {t['total_tokens']} | "
          f"{c['wall_seconds']} |")
        tot["prompt"] += t["prompt_tokens"]
        tot["completion"] += t["completion_tokens"]
        tot["total"] += t["total_tokens"]
        tot["wall"] += c["wall_seconds"]
        tot["calls"] += c["requests"]
    w(f"| **合计** | — | {tot['calls']} | {tot['prompt']} | {tot['completion']} | "
      f"{tot['total']} | {tot['wall']:.3f} |")
    w("")
    w("> 注：A v3 的 wall 仅含续跑进程（86.312s）；首进程 2 组成功 + 1 组格式抖动，耗时约 51.7s，未计入 cost wall。")
    w("> token 口径为模型返回的 usage 字段；无错误批次。")
    w("")

    # 11. Conclusion
    w("## 11. 结论（PROBE_ONLY / NOT_A_GATE）")
    w("")
    v3 = score["judges"]["A_v3"]
    w(f"- **A v3 supported recall = {v3['supported_recall']['correct']}/{v3['supported_recall']['total']}"
      f"（{v3['supported_recall']['ratio']:.4f}），误杀 {v3['false_positive_count']} 条**，"
      "未达到“100 条 supported 全对”的 specificity 通过标准。")
    w("- A v3 抓到了唯一 unsupported `008:09`；但本批 0 条 partial，**这不代表 partial 召回通过**。")
    w("- 三方 supported recall：A v3 0.95 / A V2 0.96 / B 0.94；unsupported recall 均为 1/1。")
    w("- A v3 相对 A V2 新增 1 条误杀（`ho2:aioir_010:08`，verbatim，comparison baseline 被判 missing）；"
      "其余 4 条与 A V2 重合。")
    w("- 误杀结构：scope/数量口径争议 2 条（`010:11`、`010:25`）；表格/句子碎片 3 条（`006:08`、`007:24`、`006:04`，仅 B 或三方 unclear）；"
      "qualifier/comparison 过 flag 3 条（`010:08`、`009:04`、`006:02`）。")
    w("- 本批结果**不触发任何 prompt 调整**，gate 状态保持 `NOT_A_GATE`；不得写入 `MEASURED_CANDIDATE`。")
    w("")

    # 12. Hard-case recommendation
    w("## 12. 是否转 targeted hard-case set")
    w("")
    w("**建议：是。** 把三方误杀/分歧并集 8 条转入 targeted hard-case set 做人工深挖，不扩大为本批整体门禁结论。")
    w("")
    w("| 候选 claim_id | 类别 | 三方判定 (v3 / v2 / B) | 建议复核点 |")
    w("|---|---|---|---|")
    hard = [
        ("ho2:aioir_010:11", "scope/数量争议", "unsupported / unsupported / partial",
         "claim 列 4 个具名方法 + six benchmarks；证据仅 thirteen datasets。核对原文表格是否覆盖具名对比。"),
        ("ho2:aioir_010:25", "scope/数量争议", "partial / partial / partial",
         "claim 增加 LOL-v2-synthetic、SDSD-indoor；证据仅 SID/SDSD。核对图注是否含额外数据集。"),
        ("ho2:aioir_010:08", "comparison 过 flag", "partial / supported / supported",
         "claim==证据逐字（40% params / 59% FLOPs）；v3 以 baseline 缺失降级。判断比例陈述是否自带比较基准。"),
        ("ho2:aioir_009:04", "qualifier 过 flag", "partial / partial / supported",
         "训练 recipe 逐字；A 系以 ablation setting 缺失降级。核对该句是否需要 SIDD/GoPro 限定。"),
        ("ho2:aioir_006:02", "qualifier 过 flag（仅 B）", "supported / supported / partial",
         "“the recent 7”比较对象被截断；核对原文比较对象是否完整。"),
        ("ho2:aioir_006:08", "表格碎片", "unclear / unclear / unclear",
         "表格行数字与方法名混排，无完整断言；人工判断应判 unclear 还是 supported。"),
        ("ho2:aioir_007:24", "表格碎片（仅 B）", "supported / supported / unclear",
         "表头与方法名碎片；核对证据 chunk 是否含结果值。"),
        ("ho2:aioir_006:04", "句子碎片（仅 B）", "supported / supported / unclear",
         "句子在 “or” 后被 arXiv 戳记截断；核对上下文是否补齐备选项。"),
    ]
    for cid, cat, judges, note in hard:
        w(f"| {cid} | {cat} | {judges} | {note} |")
    w("")
    w("- 预计工作量：8 条 × 10–15 分钟 ≈ **1.5–2 小时**人工复核；复核结论再决定是否调整 qualifier/comparison 边界。")
    w("- 本批不新增 hard-negative 采样、不改 dev 包、不回改人标。")
    w("")

    # 13. Discipline
    w("## 13. 纪律留痕")
    w("")
    w("- 未修改任何判官 prompt；profile 哈希与冻结版本一致。")
    w("- 未覆盖 `docs/evaluation/p3c_expand/` 与 `docs/evaluation/report-support-full/` 下任何 dev 产物。")
    w("- 未 commit；checkpoint 建议信息：`test(eval): P3c heldout v2 probe (100/1, not a gate)`。")
    w("- raw 脱敏：无 key、无 Bearer、无 base-url；完整 system prompt 未落盘（仅 profile 名与字符数/哈希）。")
    w("")

    (PACKET_DIR / "PROBE_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", PACKET_DIR / "PROBE_REPORT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
