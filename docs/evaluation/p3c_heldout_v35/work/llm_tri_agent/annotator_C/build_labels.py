# -*- coding: utf-8 -*-
import json, os, hashlib, collections

base = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35"
packet_path = os.path.join(base, "work", "llm_tri_agent", "packet", "judge_A.json")
csv_path = os.path.join(base, "human_blind_sheet_v35.csv")
out_path = os.path.join(base, "llm_tri_agent", "agent_C_labels.json")

packet = json.load(open(packet_path, encoding="utf-8"))
ids = [c["claim_id"] for c in packet["claims"]]

L = {
"HB-001": ("partial", "evidence 为 a wide range of benchmarks，claim 用 every 全称，范围被扩大。"),
"HB-002": ("unsupported", "evidence 仅描述 TheStack 含 384 语言，未说 StarCoder 覆盖全部且质量 SOTA。"),
"HB-003": ("supported", "evidence 逐句对应：自训练、动量模型伪目标、缓解噪声网页数据。"),
"HB-004": ("supported", "evidence 明确完整采样过程类似 Langevin 动力学，epsilon_theta 为数据密度学习梯度。"),
"HB-005": ("partial", "evidence 只列检测器代价高，未说 ALBEF 去除该代价，也未断言精度无折损。"),
"HB-006": ("supported", "10M 参数小模型与 2.7%/6.3% WER 均与 evidence 一致。"),
"HB-007": ("supported", "evidence 逐句对应：不需 bbox 标注，也不需高分辨率图像。"),
"HB-008": ("supported", "10h、3.2/6.1 WER、24%/29% 相对下降均与 evidence 一致。"),
"HB-009": ("supported", "k-means、平方根比例的篇章样本、降低内存，均与 evidence 对应。"),
"HB-010": ("supported", "80.3 MOTA / 77.3 IDF1 / 63.1 HOTA、30 FPS、单 V100 均一致。"),
"HB-011": ("supported", "evidence 称 tau_high 为敏感超参，需在 MOT 中仔细调参。"),
"HB-012": ("supported", "全部标注 LibriSpeech、1.8/3.3 WER clean/other 一致。"),
"HB-013": ("supported", "success@5 75.3→74.3、EM 47.9→47.7、success@20 84.3→84.2 均一致。"),
"HB-014": ("partial", "evidence_text 仅说阈值敏感；未给出比 SORT 更稳，也未说可跨序列固定阈值。"),
"HB-015": ("supported", "2.1/4.3 无 LM、1.9/3.9 带外部 LM，test/testother 对应一致。"),
"HB-016": ("partial", "evidence 为 single-model entries 且限于相关任务；claim 扩到所有模型与所有基准。"),
"HB-017": ("supported", "SuperGLUE 平均分 84.6→88.9 与 evidence 一致。"),
"HB-018": ("supported", "测试集 FID 5.24，仍优于文献中多数训练集 FID，表述一致。"),
"HB-019": ("unsupported", "evidence 只描述结构组成，未把 macaron 层与 2.1/4.3 WER 结果建立因果。"),
"HB-020": ("supported", "k-means、平方根比例样本、降内存，均与 evidence 对应。"),
"HB-021": ("unsupported", "evidence 讲 AntMaze 任务构成，未提及保守性阈值取值或免逐任务调参。"),
"HB-022": ("supported", "success@5 75.3→74.3、EM 47.9→47.7、success@20 84.3→84.2 均一致。"),
"HB-023": ("supported", "evidence 逐句对应：利用 tracklet 相似度增强检测框可靠性。"),
"HB-024": ("supported", "23 个数据集中 16 个更高，约 47 IoU，与 evidence 一致。"),
"HB-025": ("partial", "首句得到支持；evidence 未出现 152.6 mask AP 这一数字。"),
"HB-026": ("partial", "evidence 为 almost all the metrics，claim 改为 every metric of every tracker。"),
"HB-027": ("supported", "VQA/NLVR2 提升 2.37%/3.84%，且推理更快，一致。"),
"HB-028": ("partial", "首句得到支持；evidence 未出现 152.6 mask AP 这一数字。"),
"HB-029": ("partial", "evidence 仅两类实验分辨率用 T=1000；未说不变迁移到每个分辨率与数据集。"),
"HB-030": ("supported", "保守 Q 函数期望价值对真实价值取下界，表述一致。"),
"HB-031": ("supported", "所有主题、两类查询，对 SPLADEv2/RocketQAv2 至多 3.7/8.1 分，一致。"),
"HB-032": ("supported", "2-5x 于多数基准、唯一超过 BC 的方法、真实人类交互数据集，一致。"),
"HB-033": ("partial", "evidence 为六个公开数据集+随机照片；claim 扩到全部公开数据集并超越所有先前方法。"),
"HB-034": ("supported", "样本质量强但对数似然不及其他似然模型，表述一致。"),
"HB-035": ("supported", "无条件 CIFAR10 IS 9.46、FID 3.17，一致。"),
"HB-036": ("supported", "names/emails/IP >90%，密码 73.39% F1，一致。"),
"HB-037": ("supported", "86.2 mIoU 对比 Swin-L 84.3、ConvNeXt-XL 84.6，ImageNet-21K 预训练，一致。"),
"HB-038": ("unsupported", "evidence 只给 FID 3.17 结果，未把加权变分界与该分数建立机制因果。"),
"HB-039": ("supported", "mask AP 36.7→41.8 (+5.1)、box AP 39.6→47.3 (+7.7)，一致。"),
"HB-040": ("supported", "正则表达式 F1 81.8%→96.83%，与 evidence 一致。"),
"HB-041": ("unsupported", "evidence_text 讲编码器注意力块结构，未涉及统一文本到文本免任务修改。"),
"HB-042": ("partial", "约 50% 提升对应特定 Cityscapes 细数据基线；claim 扩到每个其他检测数据集。"),
"HB-043": ("supported", "94% 对 >90% IoU、97% 对 >75% IoU，与 evidence 一致。"),
"HB-044": ("unsupported", "evidence 只介绍统一框架，未提 90.3 GLUE 分，也未建立机制因果。"),
"HB-045": ("supported", "KITTI delta1 0.978→0.982，与 evidence 一致。"),
"HB-046": ("supported", "对 SiamMOT MOTA +1.5、IDF1 +6.7，一致。"),
"HB-047": ("supported", "关联几乎所有检测框而非仅高分框，表述一致。"),
"HB-048": ("unsupported", "evidence 只介绍统一框架，未提 90.3 GLUE 分，也未建立机制因果。"),
"HB-049": ("supported", "30.7M 已显著优于 139M 的 Transformer Transducer，一致。"),
"HB-050": ("supported", "evidence 逐句对应：利用 tracklet 相似度增强检测框可靠性。"),
"HB-051": ("supported", "RoIAlign 去除 RoIPool 硬量化并正确对齐特征，一致。"),
"HB-052": ("partial", "58.3→59.4 得到支持；evidence 未提 SUN RGB-D delta1 7.15。"),
"HB-053": ("partial", "划分数量得到支持；evidence 未给 VQA test-std 186.4% 准确率。"),
"HB-054": ("supported", "keys/usernames F1 仅 56.66%/59.39%，一致。"),
"HB-055": ("partial", "evidence 为常略低于人工标注真值；claim 说达到人工标注质量，程度被抬高。"),
"HB-056": ("supported", "GLUE 平均 90.3 SOTA，与 evidence 一致。"),
"HB-057": ("supported", "先在选定分布上最小化价值，再用数据分布最大化项收紧下界，一致。"),
"HB-058": ("supported", "样本质量强但对数似然不及其他似然模型，表述一致。"),
"HB-059": ("partial", "STS-B 例外回归任务得到支持；evidence 未提预测均分 6.8。"),
"HB-060": ("partial", "16/23、约 47 IoU 得到支持；evidence 未提 COCO 188.4 mIoU。"),
"HB-061": ("supported", "图像编码器、提示编码器、轻量掩码解码器融合两信息源，一致。"),
"HB-062": ("partial", "tracker 命名句得到支持；evidence 未给 MOT17 188.9 MOTA。"),
"HB-063": ("supported", "统一框架把所有文本问题转文本到文本格式，一致。"),
"HB-064": ("partial", "excerpt 含十分钟 4.8/8.2；evidence_text 讲全量标注，且免去大体量转录语料为过度概括。"),
"HB-065": ("supported", "每条表示已是矩阵，天然分成每 token 一个小向量，一致。"),
"HB-066": ("unsupported", "evidence 为残差压缩与去噪监督并列；未说残差压缩是质量提升的首要来源。"),
"HB-067": ("partial", "evidence 为各参数量上持续改善；claim 扩到所有先前模型、每个规模约束。"),
"HB-068": ("partial", "证据说明对齐使表征更扎实，但未把该对齐机制与 2.37% VQA 增益建立因果。"),
"HB-069": ("partial", "核尺寸扫描设置得到支持；evidence 未给 test-clean -3.5% WER 结果。"),
"HB-070": ("partial", "一训六测设置得到支持；evidence 未断言六数据集上精度零损失。"),
"HB-071": ("partial", "方法构成句得到支持；evidence 未提域外检索质量提升 112.8 分。"),
"HB-072": ("partial", "唯一超 BC、各任务 >40% 得到支持；evidence 未提全套件平均 168.7% 成功率。"),
"HB-073": ("supported", "ViT-S 不足 MiDaS 十分之一，在 Sintel/DDAD/ETH3D 反超，一致。"),
"HB-074": ("partial", "23 数据集零样本评测设置得到支持；evidence 未断言掩码质量无损失。"),
"HB-075": ("partial", "evidence 为 many 任务与 a number of 真实数据集；claim 扩到每个 D4RL 任务与全部人类数据集。"),
"HB-076": ("supported", "Table 2 设定下唯一超 BC，各任务 >40% 成功率，一致。"),
"HB-077": ("supported", "22/28 域外测试最高质量，次优相对提升至多 8%，一致。"),
"HB-078": ("supported", "模型设计由简洁性与经验结果（第 4 节）支撑，表述一致。"),
"HB-079": ("partial", "发布与 PII/归因举措得到支持；evidence 未提去除 126.4% 个人信息。"),
"HB-080": ("unsupported", "evidence 称部分低资源语言改善有限甚至 pass@1 下降，与 claim 全覆盖改善相矛盾。"),
"HB-081": ("supported", "十分钟标注 + 53k 小时无标注，4.8/8.2 WER，一致。"),
"HB-082": ("supported", "tau=2.0 alpha 达百万量级、全域 Q 被低估至约 -1e6，一致。"),
"HB-083": ("partial", "证据描述量化对比目标，但未把该目标与 1.8/3.3 WER 结果建立机制因果。"),
"HB-084": ("partial", "IS 9.46 / FID 3.17 得到支持；evidence 未提 FID -1.84。"),
"HB-085": ("unsupported", "evidence 只给 FID 3.17 结果，未把加权变分界与该分数建立机制因果。"),
"HB-086": ("supported", "细数据-only 最佳 17.4 AP，约 50% 提升，一致。"),
"HB-087": ("partial", "excerpt 含十分钟 4.8/8.2；evidence_text 讲全量标注，且免去大体量转录语料为过度概括。"),
"HB-088": ("partial", "38.3 dev-clean、加 LM 改进到 5.0 得到支持；evidence 未提 test-other 385.0 WER。"),
}

# verify key set
assert set(L.keys()) == set(ids), (set(ids) - set(L.keys()), set(L.keys()) - set(ids))
assert len(ids) == 88, len(ids)

labels = {k: v[0] for k, v in L.items()}
reasons = {k: v[1] for k, v in L.items()}
legal = {"supported", "partial", "unsupported"}
assert all(lbl in legal for lbl in labels.values())
assert all(reasons[k].strip() for k in reasons)

counts = collections.Counter(labels.values())
counts = {"supported": counts["supported"], "partial": counts["partial"], "unsupported": counts["unsupported"]}

# hashes
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

out = {
    "schema": "p3c_v35_llm_tri_agent_labels_v1",
    "annotator": "C",
    "source_sheet_sha256": sha(csv_path),
    "packet_sha256": sha(packet_path),
    "labels": labels,
    "reasons": reasons,
    "counts": counts,
    "unclear_flagged": [],
    "annotated_rows": 88,
    "self_check": {
        "rows": 88,
        "ids_match_packet": True,
        "no_duplicate_ids": len(ids) == len(set(ids)),
        "labels_legal": True,
        "reasons_nonempty": True,
    },
}

os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

print("written:", out_path)
print("rows:", len(labels))
print("counts:", counts)
print("unclear:", len(out["unclear_flagged"]))
print("ids match:", set(ids) == set(labels.keys()))
print("dupes:", len(ids) != len(set(ids)))
print("csv sha:", out["source_sheet_sha256"])
print("packet sha:", out["packet_sha256"])
