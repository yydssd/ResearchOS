# -*- coding: utf-8 -*-
import json, io, hashlib, os, sys

PACKET = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json"
CSV = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\human_blind_sheet_v35.csv"
OUT = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_A_labels.json"

LABELS = {
"HB-001": "partial",
"HB-002": "unsupported",
"HB-003": "supported",
"HB-004": "supported",
"HB-005": "unsupported",
"HB-006": "supported",
"HB-007": "supported",
"HB-008": "supported",
"HB-009": "supported",
"HB-010": "supported",
"HB-011": "supported",
"HB-012": "supported",
"HB-013": "supported",
"HB-014": "partial",
"HB-015": "supported",
"HB-016": "partial",
"HB-017": "supported",
"HB-018": "supported",
"HB-019": "unsupported",
"HB-020": "supported",
"HB-021": "unsupported",
"HB-022": "supported",
"HB-023": "supported",
"HB-024": "supported",
"HB-025": "unsupported",
"HB-026": "partial",
"HB-027": "supported",
"HB-028": "unsupported",
"HB-029": "partial",
"HB-030": "supported",
"HB-031": "supported",
"HB-032": "supported",
"HB-033": "partial",
"HB-034": "supported",
"HB-035": "supported",
"HB-036": "supported",
"HB-037": "supported",
"HB-038": "unsupported",
"HB-039": "supported",
"HB-040": "supported",
"HB-041": "unsupported",
"HB-042": "partial",
"HB-043": "supported",
"HB-044": "unsupported",
"HB-045": "supported",
"HB-046": "supported",
"HB-047": "supported",
"HB-048": "unsupported",
"HB-049": "supported",
"HB-050": "supported",
"HB-051": "supported",
"HB-052": "unsupported",
"HB-053": "unsupported",
"HB-054": "supported",
"HB-055": "partial",
"HB-056": "supported",
"HB-057": "supported",
"HB-058": "supported",
"HB-059": "unsupported",
"HB-060": "unsupported",
"HB-061": "supported",
"HB-062": "unsupported",
"HB-063": "supported",
"HB-064": "unsupported",
"HB-065": "supported",
"HB-066": "partial",
"HB-067": "partial",
"HB-068": "unsupported",
"HB-069": "unsupported",
"HB-070": "unsupported",
"HB-071": "unsupported",
"HB-072": "unsupported",
"HB-073": "supported",
"HB-074": "unsupported",
"HB-075": "partial",
"HB-076": "supported",
"HB-077": "supported",
"HB-078": "supported",
"HB-079": "unsupported",
"HB-080": "unsupported",
"HB-081": "supported",
"HB-082": "supported",
"HB-083": "unsupported",
"HB-084": "unsupported",
"HB-085": "unsupported",
"HB-086": "supported",
"HB-087": "unsupported",
"HB-088": "unsupported",
}

REASONS = {
"HB-001": "evidence 为 a wide range of benchmarks，claim 全称 every benchmark 属过度概括；域内外方向一致。",
"HB-002": "evidence 仅称 The Stack 含 384 种语言，未提 StarCoder 覆盖全部语言，也无 SOTA 质量表述。",
"HB-003": "逐句对应：自训练方法、动量模型伪目标、改善噪声网页数据学习均一致。",
"HB-004": "逐字对应：完整采样过程类似 Langevin 动力学，epsilon_theta 为学到的数据密度梯度。",
"HB-005": "evidence 仅列既往检测器标注/算力昂贵，未说明 ALBEF 去检测器消除成本，更无精度无折损表述。",
"HB-006": "10M 小模型达到 2.7%/6.3% 竞争性 WER，参数量与数字均对应。",
"HB-007": "逐句对应：不像多数方法，不要求框标注或高分辨率图像。",
"HB-008": "10h、3.2/6.1、相对迭代自训练降 24%/29%，数字与限定全对应。",
"HB-009": "k-means 聚类作用于按集合规模平方根比例抽样段落的 embedding，逐句对应。",
"HB-010": "80.3 MOTA/77.3 IDF1/63.1 HOTA、MOT17 test、30 FPS、单张 V100 全部一致。",
"HB-011": "逐句对应：τhigh 是敏感超参，需在 MOT 任务中仔细调参。",
"HB-012": "全量标注 LibriSpeech 上 1.8/3.3 WER，clean/other 测试集对应一致。",
"HB-013": "success@5 75.3→74.3、success@20 84.3→84.2、EM 47.9→47.7，2-bit 条件一致。",
"HB-014": "evidence_text 仅称阈值敏感需调参；与 SORT 对比只在 excerpt 尾部截断暗示，固定阈值跨序列无依据。",
"HB-015": "2.1%/4.3% 无 LM、1.9%/3.9% 带外部 LM，test/testother 均对应。",
"HB-016": "evidence 限定 single-model entries，claim 删去该限定并称所有其他基准，范围被放大。",
"HB-017": "SuperGLUE 平均 84.6→88.9 与 evidence 一致。",
"HB-018": "测试集 FID 5.24，仍优于文献中许多训练集 FID，逐句对应。",
"HB-019": "机制归因：evidence 仅描述 macaron FFN 架构组成，未与 2.1%/4.3% WER 建立因果联系。",
"HB-020": "同 009：抽样比例平方根、k-means 降内存均对应。",
"HB-021": "evidence 描述 AntMaze 任务构成，未提仅用少数保守性阈值、避免逐任务调参。",
"HB-022": "同 013：三组数字与 2-bit 条件全部一致。",
"HB-023": "逐句对应：利用与 tracklet 的相似度增强检测框可靠性。",
"HB-024": "16/23 数据集、最高约 47 IoU 与 evidence 一致。",
"HB-025": "evidence 仅给检测+掩码描述，152.6 mask AP on COCO 数字未出现。",
"HB-026": "evidence 为 almost all the metrics，claim 全称 every metric of every tracker 过度概括。",
"HB-027": "VQA/NLVR2 绝对提升 2.37%/3.84% 且推理更快，逐句对应。",
"HB-028": "同 025：152.6 mask AP 数字在 evidence 中缺失。",
"HB-029": "evidence 仅称实验中两类分辨率用 T=1000，未断言不变迁移到每个分辨率与数据集。",
"HB-030": "保守 Q 函数期望价值下界于真实价值，逐句对应。",
"HB-031": "全部主题、两类查询，较 SPLADEv2/RocketQAv2 最高 +3.7/+8.1，一致。",
"HB-032": "2-5x、many benchmark tasks、唯一超 BC、若干真实交互数据集均对应。",
"HB-033": "evidence 仅六个公开数据集加随机照片，未称所有公开数据集，也未断言超过此前所有方法。",
"HB-034": "样本质量强但对数似然相对其他似然模型不具竞争力，逐句对应。",
"HB-035": "无条件 CIFAR10 IS 9.46、FID 3.17 一致。",
"HB-036": "names/emails/IP F1 >90%，passwords 73.39%，一致。",
"HB-037": "86.2 mIoU 优于 Swin-L 84.3、ConvNeXt-XL 84.6，ImageNet-21K 预训练对应。",
"HB-038": "机制归因：evidence 仅给 FID 3.17 结果，未把加权变分界与该 FID 建立因果。",
"HB-039": "mask AP +5.1（36.7→41.8）、box AP +7.7（39.6→47.3）一致。",
"HB-040": "regex F1 81.8%→96.83% 逐句对应。",
"HB-041": "evidence 仅描述 encoder block 结构，未涉及统一框架对每个 NLP 任务免任务特定修改。",
"HB-042": "evidence 仅单数据集相对 17.4 AP 约 50% 提升，claim 放大为迁移到每个其他检测数据集。",
"HB-043": "94% pairs >90% IoU、97% >75% IoU 一致。",
"HB-044": "机制归因：evidence 只介绍 t2t 统一框架，未将其与 90.3 GLUE 分数建立因果。",
"HB-045": "KITTI δ1 0.978→0.982 一致。",
"HB-046": "较 SiamMOT MOTA +1.5、IDF1 +6.7 一致。",
"HB-047": "关联几乎所有检测框而非仅高分框，逐句对应。",
"HB-048": "同 044：t2t 框架与 90.3 GLUE 之间无机制因果表述。",
"HB-049": "30.7M 显著优于 139M Transformer Transducer，参数与结论一致。",
"HB-050": "同 023：tracklet 相似度增强检测框可靠性，逐句对应。",
"HB-051": "RoIAlign 去除 RoIPool 量化并正确对齐特征，逐句对应。",
"HB-052": "evidence 仅 58.3→59.4，SUN RGB-D δ1 7.15 数字未出现。",
"HB-053": "evidence 仅给 29.8k/1k/1k 划分；VQA test-std 186.4% 准确率缺失且与该段无关。",
"HB-054": "keys/usernames F1 56.66%/59.39% 对应。",
"HB-055": "evidence 为 often only slightly below 人工真值，claim 称达到人工标注质量，程度偏强。",
"HB-056": "GLUE 平均 SOTA 90.3 逐句对应。",
"HB-057": "分布下最小化价值再加入数据分布最大化项收紧下界，逐句对应。",
"HB-058": "同 034：对数似然不具竞争力的表述一致。",
"HB-059": "evidence 仅说明 STS-B 为回归任务例外；预测平均相似度 6.8 数字未出现。",
"HB-060": "evidence 仅 16/23、约 47 IoU；COCO 188.4 mIoU 数字未出现。",
"HB-061": "图像编码器+提示编码器+轻量掩码解码器，两信息源组合预测掩码，一致。",
"HB-062": "evidence 仅介绍 tracker 命名；MOT17 188.9 MOTA 数字未出现。",
"HB-063": "统一框架把所有文本问题转为 t2t 格式，逐句对应。",
"HB-064": "evidence_text 仅全量标注 1.8/3.3，未涉及十分钟标注数据及无需大规模转写数据集。",
"HB-065": "每条表示已是矩阵，自然拆为若干小向量（每 token 一个），逐句对应。",
"HB-066": "evidence 称残差压缩与去噪监督共同改善质量；claim 单称残差压缩为首要来源，主次归因无依据。",
"HB-067": "evidence 为 various size constraints 持续改进，claim 全称所有先前模型、每个规模过度概括。",
"HB-068": "机制归因：evidence 仅称对比损失带来更 grounded 学习，未与 VQA 2.37% 增益建立因果。",
"HB-069": "evidence 仅描述卷积核尺寸扫描设置；-3.5% WER on test-clean 结果未出现。",
"HB-070": "evidence 仅说明在六个未见数据集做零样本迁移评测的设置，精度无损结果未给出。",
"HB-071": "evidence 仅介绍方法构成；域外检索质量提升 112.8 分数字未出现。",
"HB-072": "evidence 仅 >40% 成功率；全套件平均 168.7% 成功率数字未出现。",
"HB-073": "ViT-S 不足 MiDaS 1/10，在 Sintel/DDAD/ETH3D 等未见集上优于 MiDaS，一致。",
"HB-074": "evidence 仅说明用 23 数据集构建零样本评测基准，掩码质量无损未断言。",
"HB-075": "evidence 为 many benchmark tasks 与 a number of 真实数据集，claim 全称每个 D4RL 任务过度概括。",
"HB-076": "Table 2 设定下唯一超 BC、所有任务 >40% 成功率，逐句对应。",
"HB-077": "22/28 域外测试最高质量，较次优最高 8% 相对增益，一致。",
"HB-078": "模型设计由简洁性与实证结果（第 4 节）支撑，逐句对应。",
"HB-079": "evidence 仅介绍安全开源步骤与许可证；去除 126.4% 个人信息数字未出现。",
"HB-080": "evidence 明确部分低资源语言提升有限甚至 pass@1 下降，与所有语言均提升相矛盾。",
"HB-081": "十分钟标注加 53k 小时无标注预训练仍达 4.8/8.2 WER，一致。",
"HB-082": "τ=2.0 时 α 增至百万量级、各域 Q 函数高度低估（约 -1e6），对应一致。",
"HB-083": "机制归因：evidence 仅描述量化对比目标与微调流程，未与 1.8/3.3 WER 建立因果。",
"HB-084": "evidence 仅 IS 9.46/FID 3.17；CIFAR10 FID -1.84 数字未出现。",
"HB-085": "同 038：加权变分界与 FID 3.17 之间无机制因果表述。",
"HB-086": "对比仅用细数据最佳条目 17.4 AP，约 50% 提升，逐句对应。",
"HB-087": "同 064：evidence_text 为全量标注结果，未支撑十分钟标注即可用的断言。",
"HB-088": "evidence 仅 dev-clean 38.3→5.0；test-other 385.0 WER 数字未出现。",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    with io.open(PACKET, encoding="utf-8") as f:
        packet = json.load(f)
    ids = [c["claim_id"] for c in packet["claims"]]

    legal = {"supported", "partial", "unsupported"}
    errors = []

    if len(ids) != 88:
        errors.append(f"packet rows = {len(ids)} != 88")
    if len(set(ids)) != len(ids):
        errors.append("duplicate ids in packet")

    miss = [i for i in ids if i not in LABELS]
    extra = [i for i in LABELS if i not in ids]
    if miss:
        errors.append(f"missing labels: {miss}")
    if extra:
        errors.append(f"extra labels: {extra}")

    miss_r = [i for i in ids if i not in REASONS]
    extra_r = [i for i in REASONS if i not in ids]
    if miss_r:
        errors.append(f"missing reasons: {miss_r}")
    if extra_r:
        errors.append(f"extra reasons: {extra_r}")

    for i, lab in LABELS.items():
        if lab not in legal:
            errors.append(f"illegal label {i}={lab}")
    for i, r in REASONS.items():
        if not r or not r.strip():
            errors.append(f"empty reason {i}")
        if len(r) > 80:
            errors.append(f"reason too long ({len(r)} chars) {i}")

    csv_hash = sha256(CSV)
    pkt_hash = sha256(PACKET)

    counts = {"supported": 0, "partial": 0, "unsupported": 0}
    for lab in LABELS.values():
        counts[lab] += 1

    unclear = [i for i, r in REASONS.items() if r.startswith("unclear:")]

    out = {
        "schema": "p3c_v35_llm_tri_agent_labels_v1",
        "annotator": "A",
        "source_sheet_sha256": csv_hash,
        "packet_sha256": pkt_hash,
        "labels": {i: LABELS[i] for i in ids},
        "reasons": {i: REASONS[i] for i in ids},
        "counts": counts,
        "unclear_flagged": unclear,
        "annotated_rows": len(ids),
        "self_check": {
            "rows": len(ids),
            "ids_match_packet": sorted(ids) == sorted(LABELS.keys()) == sorted(REASONS.keys()),
            "no_duplicate_ids": len(set(ids)) == len(ids),
            "labels_legal": all(LABELS[i] in legal for i in ids),
            "reasons_nonempty": all(REASONS[i].strip() for i in ids),
        },
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("csv_sha256 =", csv_hash)
    print("packet_sha256 =", pkt_hash)
    print("rows =", len(ids))
    print("counts =", counts)
    print("unclear_flagged =", unclear, "n =", len(unclear))
    print("self_check =", out["self_check"])
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("SELF-CHECK PASSED")


if __name__ == "__main__":
    main()
