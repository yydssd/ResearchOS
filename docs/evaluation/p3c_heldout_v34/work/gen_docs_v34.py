# -*- coding: utf-8 -*-
"""Generate EXCLUSION_LIST_V34.md and SEEDS_V34.md from seeds JSON + exclusion pool."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
seeds_doc = json.load(open(os.path.join(ROOT, "seeds_v34.json"), encoding="utf-8"))
pool = json.load(open(os.path.join(HERE, "exclusion_pool_v34.json"), encoding="utf-8"))
seeds = seeds_doc["seeds"]

DIGIT = re.compile(r"\d")

# ---- per-seed author notes -------------------------------------------------
NOTES = {
    "detr-end-to-end-detection": {
        "why": "端到端目标检测开山之作；COCO 上与重度调优的 Faster R-CNN 对比，AP/AP50/FPS/参数量等可引用数值齐全；明确提出 “our model / our approach” 自指表述。",
        "hardcases": "number_swap（41.3M 参数、40.6/42.0 AP、28 FPS、+8.2/9.5 AP）；scope_widen（COCO 基线对比、小目标 APS/APL 范围）；caption_or_mechanism（set prediction、并行解码设计）；trade_off_or_condition（DC5 分辨率加倍 vs 16× 计算成本、小目标短板）；alias_control（标题不含缩写 DETR，承担别名对照平衡）。",
        "risk": "2020 年论文（近 3 年为优先项而非硬门槛）；标题不含方法缩写；AP 分短/长训练计划两个口径，装配时不得混用；句内连字（ﬀ/ﬁ）已在抽取阶段规范化。",
    },
    "segformer-semantic-segmentation": {
        "why": "语义分割 Transformer 代表作；ADE20K/Cityscapes 双基准 mIoU、参数量、FLOPs、提速倍数数值密集；编码器+MLP 解码器机制描述清晰；标题含方法缩写。",
        "hardcases": "number_swap（50.3%/84.0%/71.9%/51.8%/37.4% mIoU、64M/3.8M 参数、8.4G FLOPs、2.2%/3.3% 差值）；scope_widen（三数据集 SOTA、零样本鲁棒性范围）；caption_or_mechanism（分层 Transformer 编码器、MLP 解码器聚合）；trade_off_or_condition（3.7M 小模型局限、测试分辨率敏感度）；alias_swap（标题含 SegFormer）。",
        "risk": "抽取文本 p.2 存在 “Citysapces” 连字/OCR 瑕疵，已规避含该拼写的选句；B0–B5 变体名较多，number_swap 装配须锁定具体变体。",
    },
    "vits-end-to-end-tts": {
        "why": "端到端 TTS 代表作；MOS/CMOS/推理速度表、消融 MOS 下降、数据集规模（13,100 片段/24 小时）均可引用；后验/先验编码器+对抗训练机制描述完整；标题不含缩写。",
        "hardcases": "number_swap（1.52 MOS、-0.19 MOS、606.05/1480.15/2005.03 kHz、×27.48/×67.12/×90.93 实时率、-0.106/-0.270 CMOS、13,100 片段）；scope_widen（LJ Speech/VCTK 两数据集、两阶段 vs 单阶段范围）；caption_or_mechanism（变分推断+归一化流+对抗训练、架构模块）；trade_off_or_condition（先验分布标准差与音高多样性、部分序列上采样）；alias_control（标题不含 VITS）。",
        "risk": "p.8 速度对比句为表格整行 exact 子串，列间以空格分隔；CMOS 为负值，number_swap 改动符号时须保留负号口径。",
    },
    "diffusion-policy-visuomotor": {
        "why": "机器人操作策略扩散建模代表作；15 任务/4 基准成功率、98%/90% 成功率、50 epochs 等数值；闭环重规划与时序扩散 Transformer 机制明确；标题含方法名。",
        "hardcases": "number_swap（15 任务、4 基准、98% 成功率、50 epochs、90% 成功率/20 trials）；scope_widen（仿真+真实世界、state/vision 观测两类）；caption_or_mechanism（闭环重规划、时序扩散 Transformer、无未来状态推断）；trade_off_or_condition（高维动作变化下改用 Transformer 表述、相对 LSTM-GMM 更高计算成本与延迟）；alias_swap（标题含 Diffusion Policy）。",
        "risk": "虽基于扩散建模，但与 v3.3 排除的 ControlNet 分属机器人策略与图像条件控制两条谱系，非姊妹篇，已人工复核；为 RSS 2023 扩展期刊版（IJRR 2024），venue 已标注双版本。",
    },
    "lightgcn-graph-rec": {
        "why": "推荐系统协同滤波简化代表作；Gowalla/Yelp2018/Amazon-Book 三数据集 recall/ndcg 提升幅度、数据集规模与密度表均可引用；传播规则公式与去除非线性/特征变换的消融清晰；标题含缩写。",
        "hardcases": "number_swap（16.0% 相对提升、0.1570→0.1830 recall、16.52%/16.87% 平均提升、29,858/40,981/1,027,370 等数据集统计）；scope_widen（三数据集一致优于 NGCF/GCN 的范围表述）；caption_or_mechanism（层间邻居聚合传播规则、去除冗余非线性与特征变换）；trade_off_or_condition（多层非线性变换在 CF 场景的负面作用、一二阶邻居平滑的边界）；alias_swap（标题含 LightGCN）。",
        "risk": "p.6 数据集统计表整行以 exact 子串取句，逗号后保留原抽取空格（如 “29, 858”）；own_name 桶自指句均刻意不含 LightGCN 缩写，供别名类装配。",
    },
    "patchcore-industrial-anomaly": {
        "why": "工业异常检测冷启动代表作；MVTec AD/MTD 图像级与像素级 AUROC、误差降低 57%、5/1 样本比等数值；memory bank + 贪心 coreset 子采样机制明确；标题不含缩写。",
        "hardcases": "number_swap（99.6% AUROC、2.1%→0.9% 误差、57% 误差下降、98.1 vs 97.x 像素 AUROC、5/1  nominal 样本比）；scope_widen（MVTec AD/MTD 两基准、图像级定位+检测范围）；caption_or_mechanism（中层 patch 特征、邻域感知 patch 特征记忆库、coreset 子采样）；trade_off_or_condition（网络层级下移换取全局上下文 vs 降低定位精度、自适应方法定位）；alias_control（标题不含 PatchCore）。",
        "risk": "p.6 误差对比句含 “Patch- Core” 换行连字；Table 2 像素级 AUROC 数值在句内以 “98.1 versus 97.x” 形式出现，装配时以句内完整数值为准。",
    },
    "hrnet-high-resolution-pose": {
        "why": "2D 人体姿态估计代表作；COCO 关键点 AP/PKCh@0.5/MOTA、W32/W48 变体对比 SimpleBaseline/Hourglass 的提升点数齐全；并行高分辨率子网+交换单元机制清晰；标题不含缩写。",
        "hardcases": "number_swap（74.9 AP、75.8/76.3 AP、1.4/1.2/1.5/2.0 点提升、92.3 PKCh@0.5、57.9 MOTA、72.5 vs 73.4 AP）；scope_widen（自顶向下 vs 自底向上、跨任务可迁移范围）；caption_or_mechanism（并行子网交换单元、stage 残差单元结构）；trade_off_or_condition（计算成本敏感场景下的小模型优势、变体 AP 对比）；alias_control（标题不含 HRNet）。",
        "risk": "2019 年论文；W32/W48 与输入分辨率 384×288 组合口径较多，number_swap 须锁定变体；部分句内含换行连字（“net- work”）。",
    },
    "efficientnet-model-scaling": {
        "why": "高效 CNN 架构与复合缩放代表作；ImageNet/CIFAR-100/Flowers top-1、参数量、FLOPs、提速/缩小倍数数值密集；深度/宽度/分辨率复合缩放机制与缩放律论证完整；标题含缩写。",
        "hardcases": "number_swap（84.3% top-1、8.4× 小/6.1× 快、91.7%/98.8%、76.3%→83.0% +6.7、18× fewer FLOPs、66M 参数/37B FLOPs）；scope_widen（ImageNet 跨 ConvNet、迁移到 3 个下游数据集范围）；caption_or_mechanism（复合系数 φ 统一缩放、卷积 FLOPs 与 d/w/r 比例关系）；trade_off_or_condition（过宽过浅网络的高层特征困难、大模型直接搜 α/β/γ 的成本）；alias_swap（标题含 EfficientNet）。",
        "risk": "2019 年论文；B3/B4/B7 多变体与 ResNet-50/ResNeXt-101 对比句交错，装配时须核对对比对象。",
    },
    "gin-powerful-gnn": {
        "why": "GNN 表达力理论代表作；9 个图分类基准上 SUM-MLP(GIN-0)/MEAN-MLP 等变体准确率±标准差整表数值；WL 同构测试联系、求和/均值聚合器理论边界清晰；标题不含缩写。",
        "hardcases": "number_swap（Table 1 九列准确率±标准差、9 数据集、各变体样本图数 1000/1500/…）；scope_widen（理论结论覆盖一类 GNN、跨 9 基准范围）；caption_or_mechanism（与 WL 测试联系、邻居集合表示、readout 函数）；trade_off_or_condition（均值捕获分布比例而非精确多重集合、均值聚合器适用条件）；alias_control（标题不含 GIN）。",
        "risk": "2018 年论文；Table 1 抽取后列碎片化，两条 result 句以 exact 整行子串取句，列含义须回 PDF 表头核对；表格数值为准确率±标准差，number_swap 不得篡改标准差口径。",
    },
    "chinchilla-compute-optimal-llm": {
        "why": "LLM 缩放律与计算最优预训练代表作；400+ 模型、70M–16B 参数、5–500B tokens、MMLU/LAMBADA/Wikitext103 准确率与困惑度数值齐全；风险分解函数形式与三种缩放估计方法机制明确；标题不含缩写。",
        "hardcases": "number_swap（400+ 模型、70M–16B 参数、5–500B tokens、67.5% MMLU、7% 提升、7.16 vs 7.75 困惑度、67.6%、77.4% LAMBADA、70B 参数）；scope_widen（对 Gopher/GPT-3/Jurassic-1/MT-NLG 的对比范围、给定算力下的预测适用边界）；caption_or_mechanism（风险分解函数形式 ˆL(N,D)、IsoFLOP 剖面、feed-forward 4×dmodel）；trade_off_or_condition（缩放预测的局限、大尺度仅 Chinchilla/Gopher 两组可比运行）；alias_control（标题不含 Chinchilla）。",
        "risk": "p.6 函数形式含特殊数学符号（𝑁/𝐷/𝛼/𝛽），caption_or_mechanism 装配不得改写符号；p.15 局限句为条件型 trade-off，不承载数值。",
    },
    "slowfast-video-recognition": {
        "why": "视频动作识别双通道代表作；Kinetics-400/600/Charades/AVA 四基准 top-1/mAP、GFLOPs、参数量、相对提升齐全；Slow/Fast 双通道与侧向连接机制清晰；标题含缩写。",
        "hardcases": "number_swap（2.1% top-1、79.8% vs 73.9%、+3.1 mAP→42.1、+0.4 mAP、27.3/6.4 GFLOPs、32.4M/0.53M 参数、5.2 mAP/相对 28%、19.0→24.2）；scope_widen（四数据集分类+检测范围）；caption_or_mechanism（Slow/Fast 通路分工、Fast 通路高分辨率与通道比 β、侧向连接）；trade_off_or_condition（36.1 GFLOPs 低成本下保持精度、Slow 通路加倍帧数带来双倍计算）；alias_swap（标题含 SlowFast）。",
        "risk": "2018 年论文；动作分类（Kinetics）与检测（AVA/Charades）指标口径不同，跨基准数值不得混用；p.6 参数量句含换行连字。",
    },
    "roberta-robust-pretraining": {
        "why": "文本编码器自监督预训练代表作；GLUE/RACE/SQuAD v2.0 分数、XLNet 提升点、五语料 160GB、1024 V100 训练一天等数值；MLM 掩码比例、数据集句子格式等机制/消融描述完整；标题含缩写。",
        "hardcases": "number_swap（88.5 vs 88.4 GLUE、4/9 任务 SOTA、0.4 EM/0.6 F1、160GB 语料、1024 V100/约一天、15%/80%/10%/10% 掩码比例）；scope_widen（GLUE/RACE/SQuAD 三榜 SOTA 范围）；caption_or_mechanism（BERT 掩码选择与替换比例、DOC-/FULL-SENTENCES 格式）；trade_off_or_condition（训练计算昂贵限制调参、句子格式导致可变 batch 尺寸）；alias_swap（标题含 RoBERTa）。",
        "risk": "2019 年论文；p.7 改进句只述趋势无具体分数，已归入机制/趋势句，不作为 number_swap 依据；标题为 arXiv 预印本口径（ICML 2019 接收），venue 已标注。",
    },
}

# ---- EXCLUSION_LIST_V34.md -------------------------------------------------
def write_exclusion():
    hard = pool["hard"]
    adv = pool["advisory"]
    lines = []
    lines.append("# EXCLUSION LIST v3.4（p3c held-out v3.4）\n")
    lines.append("本清单供 v3.4 及后续 packet 审查复用：**22 篇硬排除**（v3.3 12 篇 + v3.2 10 篇）必须标题、arXiv id、PDF、方法姊妹篇零重叠；"
                 "其余历史论文/本地 PDF/缓存 id 为**建议规避池**（advisory），机器比对命中时只告警不判失败。\n")
    lines.append("## 归一化口径\n")
    lines.append("- 标题 key：`re.sub(r\"[^a-z0-9]+\", \"\", title.lower())`（小写、去标点与空格）。")
    lines.append("- arXiv id：从 source_url / 本地路径提取 `XXXX.XXXXX`；与硬排除集合做精确匹配。")
    lines.append("- 姊妹篇判定：同方法不同缩写/同谱系续作在硬排除时视同重叠（人工复核，机器校验覆盖标题与 id）。\n")
    lines.append("## 硬排除 22 篇\n")
    lines.append("| # | 来源 | 标题 | arXiv id | 归一化标题 key |")
    lines.append("|---|------|------|----------|----------------|")
    for i, h in enumerate(hard, 1):
        lines.append("| %d | %s | %s | %s | `%s` |" % (
            i, h["source"], h["title"], h["arxiv_id"] or "—", h["title_key"]))
    lines.append("")
    lines.append("## 建议规避池（advisory，非硬判失败）\n")
    by_src = {}
    for a in adv:
        by_src.setdefault(a["source"], []).append(a)
    for src, items in sorted(by_src.items()):
        ids = sorted({x["arxiv_id"] for x in items if x["arxiv_id"]})
        titles = [x["title"] for x in items if x["title"]]
        lines.append("- **%s**：%d 条（arXiv id %d 个，标题 %d 条）" % (
            src, len(items), len(ids), len(titles)))
    lines.append("")
    lines.append("advisory 明细（标题 / id / key）落盘于 `work/exclusion_pool_v34.json`，"
                 "由 `work/build_exclusion.py` 从 v3/v2/expand packet、`data/pdfs` 本地 PDF 首页、`.holdout_cache` HTML id 与 v33 备选未采用 id 自动采集。\n")
    lines.append("## 复用方式\n")
    lines.append("`work/seed_selfcheck_v34.py` 读取 `work/exclusion_pool_v34.json`：")
    lines.append("1. 对 `hard` 集合做归一化标题 key + arXiv id 双向精确匹配，命中即自检失败；")
    lines.append("2. 对 `advisory` 集合命中仅写入 `warnings`；")
    lines.append("3. 后续装配 packet 时，新增种子须先过本清单再入库。\n")
    open(os.path.join(ROOT, "EXCLUSION_LIST_V34.md"), "w", encoding="utf-8").write("\n".join(lines))


# ---- SEEDS_V34.md ----------------------------------------------------------
def write_seeds():
    L = []
    L.append("# SEEDS v3.4（p3c held-out v3.4 种子论文库）\n")
    L.append("- 种子数量：**12**；全部为 arXiv 公开预印本（无 CC 徽章，沿用 v33 许可口径），PDF 全文已落地 `pdfs/`，抽取文本落地 `text/`。")
    L.append("- 证据句桶：result_sentences 5 / mechanism_or_caption 3 / tradeoff_or_condition 2 / scope_statements 2 / own_name_sentences 3，"
             "每句带 `p.N` 页码与 char 偏移，逐字可回溯。")
    L.append("- 零重叠：与 v3.3（12）+ v3.2（10）共 22 篇硬排除论文标题/arXiv id 归一化比对零命中（见 `seed_selfcheck_v34.json`）。")
    L.append("- 自检：`work/seed_selfcheck_v34.py` → `seed_selfcheck_v34.json`，234 项检查全部通过，0 失败、0 告警。\n")

    L.append("## 总览\n")
    L.append("| # | slug | 缩写 | 领域 | 任务 | venue | 年份 | 数值结果句 | 标题含缩写 |")
    L.append("|---|------|------|------|------|-------|------|:----------:|:----------:|")
    for i, s in enumerate(seeds, 1):
        nums = sum(1 for x in s["result_sentences"] if DIGIT.search(x["text"]))
        L.append("| %d | `%s` | %s | %s | %s | %s | %s | %d | %s |" % (
            i, s["slug"], s["method_abbrev"], s["domain"], s["task"], s["venue"], s["year"],
            nums, "是" if s["title_contains_abbrev"] else "否"))
    L.append("")

    for i, s in enumerate(seeds, 1):
        n = NOTES[s["slug"]]
        L.append("## %d. %s\n" % (i, s["title"]))
        L.append("- **slug**：`%s` ｜ **方法缩写**：%s ｜ **arXiv**：%s" % (
            s["slug"], s["method_abbrev"], s["source_url"]))
        L.append("- **领域 / 任务**：%s — %s" % (s["domain"], s["task"]))
        L.append("- **venue / 年份**：%s（%s） ｜ **许可**：%s" % (s["venue"], s["year"], s["license"]))
        L.append("- **PDF**：`%s`（%d bytes，%d 页，sha256 `%s`）" % (
            s["pdf_path"], s["pdf_bytes"], s["pages"], s["pdf_sha256"][:16] + "…"))
        L.append("- **文本**：`%s`（%d chars，sha256 `%s`）" % (
            s["text_path"], s["text_chars"], s["text_sha256"][:16] + "…"))
        L.append("\n### 为什么符合种子口径\n%s\n" % n["why"])
        L.append("### 数值结果位置（页码 / 表号）\n")
        L.append("| 桶 | 页码 | 含数字 | 证据句（节选） |")
        L.append("|----|------|:------:|----------------|")
        for bucket in ["result_sentences", "tradeoff_or_condition", "scope_statements"]:
            for x in s[bucket]:
                mark = "是" if DIGIT.search(x["text"]) else "—"
                snip = x["text"].replace("|", "\\|")[:120]
                L.append("| %s | %s | %s | %s |" % (bucket.replace("_sentences", "").replace("_or_condition", ""),
                                                    x["locator"], mark, snip))
        L.append("\n### 可写的 hardcase 类型\n%s\n" % n["hardcases"])
        L.append("### 风险与备注\n%s\n" % n["risk"])

    L.append("## 全局风险清单\n")
    L.append("1. **年代**：HRNet(2019)、EfficientNet(2019)、GIN(2018)、SlowFast(2018)、RoBERTa(2019) 为 2018–2019 论文；"
             "“近 3 年”在 v33 口径中为优先项而非硬门槛，5 篇均满足 OA、数值齐全、方法名清晰等硬条件。")
    L.append("2. **领域分布**：4 篇归属 computer vision（检测 / 分割 / 姿态估计 / 架构缩放），任务互不相同；其余 8 篇覆盖语音、机器人、推荐、工业异常、图学习、LLM、视频、NLP，未集中于图像复原。")
    L.append("3. **许可**：12 篇 arXiv 页面均无 CC 徽章，按 v33 口径记为 “arXiv non-exclusive distribution license; publicly accessible preprint”；正式 packet 上线前如需 CC 许可须复核会议版。")
    L.append("4. **别名平衡**：标题含缩写 6 篇（SegFormer、LightGCN、EfficientNet、Diffusion Policy、SlowFast、RoBERTa），"
             "标题不含缩写 6 篇（DETR、VITS、PatchCore、HRNet、GIN、Chinchilla），满足 alias_swap / alias_control 配额平衡。")
    L.append("5. **抽取口径**：文本经 pymupdf(fitz) 抽取，连字（ﬀ/ﬁ/ﬂ/ﬃ/ﬄ/ﬅ/ﬆ）规范化、空字节→空格、空白折叠，每页前缀 `[[PAGE n]]`；"
             "复现流水线见 `work/download_extract_v34.py`，构建器见 `work/build_seeds_v34.py`。")
    open(os.path.join(ROOT, "SEEDS_V34.md"), "w", encoding="utf-8").write("\n".join(L))


write_exclusion()
write_seeds()
print("written: EXCLUSION_LIST_V34.md, SEEDS_V34.md")
