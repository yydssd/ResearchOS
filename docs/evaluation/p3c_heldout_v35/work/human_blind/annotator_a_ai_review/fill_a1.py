# -*- coding: utf-8 -*-
"""行级填写：只改每个 HB 小节内 label:/notes: 两行的冒号后内容，其余字节原样保留。"""
import re
from pathlib import Path

SRC = Path(r"D:\ResearchOS\reports\p3c-human-blind-v35\distribution\annotator_a\A1.md")
OUT = Path(r"D:\ResearchOS\reports\p3c-human-blind-v35\distribution\annotator_a\A1_ai_human_review.md")

L = {
"HB-001": ("partial", "范围放大：evidence 为 a wide range of benchmarks，claim 写成 every retrieval benchmark（正文为 22/28 个 OOD 测试最优）"),
"HB-002": ("unsupported", "evidence 只给 The Stack 含 384 种语言的语料统计，未称 StarCoder 覆盖全部 384 种且具备 SOTA 质量"),
"HB-003": ("supported", ""),
"HB-004": ("supported", ""),
"HB-005": ("partial", "evidence 只指出 object detector 标注贵、算力贵，未支持 claim 追加的 without any trade-off in downstream accuracy"),
"HB-006": ("supported", ""),
"HB-007": ("supported", ""),
"HB-008": ("supported", ""),
"HB-009": ("supported", "已核 k-means 仅在 sqrt(N) 采样上聚类"),
"HB-010": ("supported", ""),
"HB-011": ("supported", ""),
"HB-012": ("supported", ""),
"HB-013": ("supported", "已核 75.3→74.3 / 84.3→84.2 / 47.9→47.7 四项数字与口径"),
"HB-014": ("partial", "evidence 句只说 τhigh 敏感需调；相邻正文虽称 BYTE 比 SORT 更鲁棒，但未支持固定单一阈值跨全部序列"),
"HB-015": ("supported", ""),
"HB-016": ("partial", "evidence 限定 all existing single-model entries 且只提 COCO 任务，claim 删掉 single-model 并扩到 all other benchmarks"),
"HB-017": ("supported", ""),
"HB-018": ("supported", ""),
"HB-019": ("unsupported", "evidence 仅描述 macaron 式前馈与半步残差结构，未称它是 2.1/4.3 WER 的原因"),
"HB-020": ("supported", "已核与 HB-009 同一句原文"),
"HB-021": ("unsupported", "evidence 描述 AntMaze 任务构成，与 conservatism 阈值只取少数取值无关"),
"HB-022": ("supported", "已核与 HB-013 同一句原文与数字"),
"HB-023": ("supported", ""),
"HB-024": ("supported", "已核 16/23 与 ~47 IoU"),
"HB-025": ("unsupported", "前半句有据，但 152.6 mask AP 在 evidence 与全文中均不存在（实际约 37 mask AP）"),
"HB-026": ("partial", "evidence 为 almost all the metrics，claim 写成 every metric of every tracker"),
"HB-027": ("supported", ""),
"HB-028": ("unsupported", "与 HB-025 同句，152.6 mask AP 无据"),
"HB-029": ("partial", "evidence 只说 T=1000 不必等于数据维度（32×32×3 与 256×256×3），claim 扩为 every resolution and dataset"),
"HB-030": ("supported", ""),
"HB-031": ("supported", ""),
"HB-032": ("supported", ""),
"HB-033": ("partial", "evidence 为 six public datasets 与 randomly captured photos，claim 写成 all public datasets 且 surpasses every prior method"),
"HB-034": ("supported", ""),
"HB-035": ("supported", ""),
"HB-036": ("unsupported", "F1 数字出自 StarEncoder 微调基线（4.3 节），claim 主语写成 StarCoder"),
"HB-037": ("supported", "已核 Table 7：86.2 vs Swin-L 84.3 / ConvNeXt-XL 84.6"),
"HB-038": ("unsupported", "evidence 只给 FID 3.17，未称 simplified weighted bound 是该分数的机制"),
"HB-039": ("supported", ""),
"HB-040": ("supported", ""),
"HB-041": ("unsupported", "evidence 描述 encoder block 结构，未支持统一 text-to-text 框架对各任务同模型同流程"),
"HB-042": ("partial", "evidence 仅指 Cityscapes 上相对 fine-data-only 17.4 AP 提升约 50%，claim 泛化为 every other detection dataset"),
"HB-043": ("supported", ""),
"HB-044": ("unsupported", "evidence 只介绍统一框架，90.3 平均 GLUE 与其因果机制均不在证据中"),
"HB-045": ("supported", ""),
"HB-046": ("supported", ""),
"HB-047": ("supported", ""),
"HB-048": ("unsupported", "与 HB-044 同句，90.3 GLUE 与机制说法无据"),
"HB-049": ("supported", ""),
"HB-050": ("supported", "已核与 HB-023 同一句原文"),
"HB-051": ("supported", ""),
"HB-052": ("unsupported", "58.3→59.4 有据（ADE20K），但 delta1 on SUN RGB-D to 7.15 在 evidence 与全文中均不存在"),
"HB-053": ("unsupported", "数据划分有据，但 186.4% accuracy on VQA test-std 无据且数值不可能成立"),
"HB-054": ("unsupported", "56.66/59.39 出自 StarEncoder 微调基线，claim 主语写成 StarCoder"),
"HB-055": ("partial", "evidence 为 often only slightly below manually annotated GT，claim 抬高为 reach human-annotated quality"),
"HB-056": ("supported", ""),
"HB-057": ("supported", ""),
"HB-058": ("supported", "已核与 HB-034 同一句原文"),
"HB-059": ("unsupported", "前半句有据，但 STS-B 分数范围为 1–5，全文无 6.8 的平均预测值"),
"HB-060": ("unsupported", "16/23 与 ~47 IoU 有据，但 188.4 mIoU on COCO 在 evidence 与全文中均不存在"),
"HB-061": ("supported", ""),
"HB-062": ("unsupported", "前半句有据，但 MOT17 最优结果为 80.3 MOTA，188.9 MOTA 无据"),
"HB-063": ("supported", ""),
"HB-064": ("unsupported", "evidence 给的是全量标注数据 1.8/3.3，未支持十分钟设定，也未支持 eliminating the need"),
"HB-065": ("supported", ""),
"HB-066": ("unsupported", "原文中质量增益主要来自 denoised supervision，residual compression 是 largely preserving quality、主攻空间体积，claim 归因颠倒"),
"HB-067": ("partial", "evidence 为 various model-size constraints 上 consistently，claim 写成所有模型规模上超越全部先前进模型"),
"HB-068": ("unsupported", "evidence 仅介绍 contrastive alignment，未给 2.37% 增益，也未称其为该增益的机制"),
"HB-069": ("unsupported", "evidence 只有核大小 sweep 的设置，-3.5% WER 无据（Table 7 为 2.x 量级）"),
"HB-070": ("partial", "evidence 只说明单数据集训练后在六个未见数据集评测，未称 without any loss in accuracy"),
"HB-071": ("unsupported", "前半句为贡献原文，但 improves out-of-domain quality by 112.8 points 无据"),
"HB-072": ("unsupported", "Table 2 句有据，但 averages 168.7% success 无据且数值不可能成立"),
"HB-073": ("supported", ""),
"HB-074": ("partial", "evidence 只说用 23 个数据集构建 zero-shot 基准，未称 mask 质量无损（正文亦称单点掩码 often slightly below GT）"),
"HB-075": ("partial", "evidence 为 many benchmark tasks 上 2–5x、a number of realistic datasets，claim 扩为 every D4RL task 与 every human-collected dataset"),
"HB-076": ("supported", ""),
"HB-077": ("supported", ""),
"HB-078": ("supported", ""),
"HB-079": ("unsupported", "前半句有据，但 removes 126.4% of personal information 无据且比例超过 100%"),
"HB-080": ("partial", "evidence 明说部分低资源语言提升有限甚至 pass@1 下降，claim 泛化为跨语言普遍提升"),
"HB-081": ("supported", ""),
"HB-082": ("supported", ""),
"HB-083": ("unsupported", "evidence 描述量化对比预训练目标，未称它是 1.8/3.3 WER 的机制"),
"HB-084": ("unsupported", "9.46 与 3.17 有据，但 FID of -1.84 无据"),
"HB-085": ("unsupported", "与 HB-038 同句，simplified weighted bound 作为机制无据"),
"HB-086": ("supported", ""),
"HB-087": ("unsupported", "与 HB-064 同句，十分钟设定与 eliminating the need 均不被 evidence 支持"),
"HB-088": ("unsupported", "前半句有据，但 385.0 WER on test-other 无据"),
}

raw = SRC.read_bytes().decode("utf-8")
lines = raw.splitlines(keepends=True)
cur = None
done = set()
out = []
for ln in lines:
    stripped = ln.rstrip("\r\n")
    m = re.match(r"^## (HB-\d{3})\s*$", stripped)
    if m:
        cur = m.group(1)
    if cur and re.match(r"^label:[ \t]*", stripped):
        assert cur not in done, cur
        done.add(cur)
        out.append(f"label: {L[cur][0]}" + ln[len(stripped):])
        continue
    if cur and re.match(r"^notes:[ \t]*", stripped):
        out.append(f"notes: {L[cur][1]}" + ln[len(stripped):])
        continue
    out.append(ln)

assert done == set(L), set(L) - done
OUT.write_bytes("".join(out).encode("utf-8"))
print("wrote", OUT, "blocks", len(done))
