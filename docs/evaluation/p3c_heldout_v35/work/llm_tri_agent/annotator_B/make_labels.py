# -*- coding: utf-8 -*-
import json, io, os, hashlib

PACKET = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json"
OUT = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_B_labels.json"

labels = {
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
"HB-014": "unsupported",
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
"HB-025": "partial",
"HB-026": "partial",
"HB-027": "supported",
"HB-028": "partial",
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
"HB-052": "partial",
"HB-053": "partial",
"HB-054": "supported",
"HB-055": "partial",
"HB-056": "supported",
"HB-057": "supported",
"HB-058": "supported",
"HB-059": "partial",
"HB-060": "partial",
"HB-061": "supported",
"HB-062": "partial",
"HB-063": "supported",
"HB-064": "unsupported",
"HB-065": "supported",
"HB-066": "partial",
"HB-067": "partial",
"HB-068": "unsupported",
"HB-069": "partial",
"HB-070": "partial",
"HB-071": "partial",
"HB-072": "partial",
"HB-073": "supported",
"HB-074": "partial",
"HB-075": "partial",
"HB-076": "supported",
"HB-077": "supported",
"HB-078": "supported",
"HB-079": "partial",
"HB-080": "unsupported",
"HB-081": "supported",
"HB-082": "supported",
"HB-083": "unsupported",
"HB-084": "partial",
"HB-085": "unsupported",
"HB-086": "supported",
"HB-087": "unsupported",
"HB-088": "partial",
}

reasons = {
"HB-001": "evidence 仅说 wide range of benchmarks，claim 扩大为 every benchmark，全称过度概括。",
"HB-002": "evidence 只描述 The Stack 含 384 种语言；未说 StarCoder 覆盖全部，也无 SOTA 质量断言。",
"HB-003": "evidence 逐句吻合：自训练方法，从动量模型产生的伪目标学习，用于改善噪声网页数据。",
"HB-004": "evidence 逐句吻合：完整采样过程类似 Langevin 动力学，εθ 作为学到的数据密度梯度。",
"HB-005": "evidence 仅列举既有 VLP 框架的局限；未涉及 ALBEF 去成本且精度无折中的断言。",
"HB-006": "evidence 吻合：仅 10M 参数小模型取得 2.7%/6.3% 的竞争性 WER。",
"HB-007": "evidence 逐句吻合：与多数方法不同，不需要 bbox 标注或高分辨率图像。",
"HB-008": "数字吻合：10h 标注、WER 3.2/6.1、相对迭代自训练降 24%/29%。",
"HB-009": "吻合：为降内存，对样本段落嵌入做 k-means，样本量正比于集合大小平方根。",
"HB-010": "指标与设置吻合：MOT17 test，80.3 MOTA/77.3 IDF1/63.1 HOTA，30 FPS，单 V100。",
"HB-011": "evidence 逐句吻合：τhigh 是敏感超参，在多目标跟踪中需仔细调优。",
"HB-012": "吻合：全部 LibriSpeech 标注数据下 clean/other 测试集 1.8/3.3 WER。",
"HB-013": "数字吻合：success@5 75.3→74.3、EM 47.9→47.7、success@20 84.3→84.2，2-bit 压缩。",
"HB-014": "evidence 只说阈值敏感需调优；无与 SORT 的鲁棒性对比，也无跨序列固定阈值说法。",
"HB-015": "吻合：无 LM 2.1/4.3 WER，外部 LM 1.9/3.9 WER，LibriSpeech。",
"HB-016": "evidence 范围是所有既有单模型条目/每项任务；claim 扩到每个分割模型与所有其它基准。",
"HB-017": "吻合：SuperGLUE 平均分由 84.6 提升到 88.9。",
"HB-018": "吻合：对测试集 FID 5.24，仍优于文献中许多训练集 FID 分数。",
"HB-019": "evidence 仅描述 macaron FFN 结构；未把该结构与 2.1/4.3 WER 结果建立因果归因。",
"HB-020": "同 009：evidence 吻合按集合大小平方根抽样做 k-means 聚类。",
"HB-021": "evidence 描述 D4RL Ant 轨迹拼接；无保守阈值取值数量或免逐任务调优的信息。",
"HB-022": "同 013：各项数字与 evidence 完全吻合。",
"HB-023": "evidence 逐句吻合：方法利用与轨迹的相似度增强检测框可靠性。",
"HB-024": "吻合：23 个数据集中 16 个更高，IoU 最多约 47。",
"HB-025": "检测+分割描述吻合，但 evidence 中完全没有 152.6 mask AP 这一数字。",
"HB-026": "evidence 说几乎所有指标提升；claim 强化为每个跟踪器的每项指标都提升。",
"HB-027": "吻合：VQA/NLVR2 相对 SOTA 绝对提升 2.37%/3.84%，推理更快。",
"HB-028": "同 025：核心描述吻合，但 152.6 mask AP 无 evidence 支撑。",
"HB-029": "T=1000 出现，但 evidence 未说该调度不变地迁移到每种分辨率和每个数据集。",
"HB-030": "吻合：保守 Q 函数使策略期望价值下界约束其真实价值。",
"HB-031": "吻合：全部主题两类查询，比 SPLADEv2/RocketQAv2 最多高 3.7/8.1 分。",
"HB-032": "吻合：许多任务领先 2-5x，且是唯一在多个人类交互数据集上胜过 BC 的方法。",
"HB-033": "evidence 仅六个公开数据集加随机照片；claim 称全部公开数据集且胜过所有先前方法。",
"HB-034": "吻合：尽管样本质量好，对数似然不及其它基于似然的模型。",
"HB-035": "吻合：无条件 CIFAR10，IS 9.46，FID 3.17。",
"HB-036": "吻合：姓名/邮箱/IP 的 F1 超 90%，密码 73.39%。",
"HB-037": "吻合：Cityscapes 上 86.2 mIoU，优于 ImageNet-21K 预训练 Swin-L 84.3、ConvNeXt-XL 84.6。",
"HB-038": "机制类 claim；evidence 仅给 FID 3.17 结果，未把加权变分界与该结果联系起来。",
"HB-039": "数字吻合：mask AP +5.1（36.7→41.8），box AP +7.7（39.6→47.3）。",
"HB-040": "吻合：该改动把正则表达式 F1 从 81.8% 提升到 96.83%。",
"HB-041": "evidence 描述编码器块内部结构；未说同一模型/流程适用每个 NLP 任务且无任务特定修改。",
"HB-042": "约 50% 提升（相对 17.4 AP 条目）吻合，但 evidence 未覆盖所有其它检测数据集。",
"HB-043": "吻合：94% 配对 IoU>90%，97% 配对 IoU>75%。",
"HB-044": "机制类 claim；evidence 仅描述统一框架，无 90.3 GLUE 分数，也无因果联系。",
"HB-045": "吻合：KITTI 上 δ1 由 0.978 提升到 0.982。",
"HB-046": "吻合：相对 SiamMOT，MOTA 高 1.5 分，IDF1 高 6.7 分。",
"HB-047": "吻合：关联几乎每个检测框，而非仅高置信度框。",
"HB-048": "机制类 claim；evidence 仅框架描述，无 90.3 GLUE 分数，也无因果归因。",
"HB-049": "吻合：30.7M 参数已显著优于 139M 参数的 Transformer Transducer。",
"HB-050": "同 023：evidence 逐句吻合轨迹相似度增强检测框可靠性。",
"HB-051": "吻合：RoIAlign 去除 RoIPool 粗量化，并把提取特征与输入正确对齐。",
"HB-052": "58.3→59.4 吻合，但 evidence 没有 SUN RGB-D 7.15 δ1 这一数字。",
"HB-053": "划分 29.8k/1k/1k 吻合，但 186.4% VQA test-std 准确率不在 evidence 中。",
"HB-054": "吻合：密钥/用户名表现较低，F1 仅 56.66%/59.39%。",
"HB-055": "evidence 称常仅略低于人工标注真值；claim 断言达到人工标注质量，程度不一致。",
"HB-056": "吻合：GLUE 平均分 90.3 的 SOTA 结果。",
"HB-057": "吻合：核心思想为在选定状态-动作分布下最小化价值，再加最大化项收紧界。",
"HB-058": "同 034：evidence 吻合样本质量好但似然不具竞争力。",
"HB-059": "STS-B 例外描述吻合，但在 STS-B 上预测平均相似度 6.8 不在 evidence 中。",
"HB-060": "16/23、约 47 IoU 吻合，但 COCO 188.4 mIoU 不在 evidence 中。",
"HB-061": "吻合：图像编码器、提示编码器、轻量掩码解码器融合两类信息源预测掩码。",
"HB-062": "跟踪器设计描述吻合，但 MOT17 188.9 MOTA 不在 evidence 中。",
"HB-063": "吻合：统一框架把所有文本问题转成 text-to-text 格式。",
"HB-064": "evidence 是全量 LibriSpeech 标注的 1.8/3.3 WER；不支撑 10 分钟标注或免大转录数据集。",
"HB-065": "吻合：每个表示是矩阵，自然拆成若干小向量（每 token 一个）。",
"HB-066": "evidence 把残差压缩与去噪监督并列；claim 把压缩单列为质量提升的首要来源，无依据。",
"HB-067": "evidence 说在多种规模约束下改进；claim 称超越所有先前模型、横跨每种规模约束。",
"HB-068": "机制类 claim；evidence 描述对比对齐，无 2.37% VQA 增益，也无因果联系。",
"HB-069": "核尺寸扫描描述吻合，但 -3.5% WER test-clean 结果不在 evidence 中。",
"HB-070": "单一训练集/六个未见集评估设置吻合，但 evidence 未说迁移无任何精度损失。",
"HB-071": "组件描述吻合，但 OOD 检索质量提升 112.8 分这一数字不在 evidence 中。",
"HB-072": "Table 2 唯一胜 BC、全部任务 >40% 吻合，但 168.7% 平均成功率不在 evidence 中。",
"HB-073": "吻合：ViT-S 规模不足 MiDaS 1/10，在 Sintel/DDAD/ETH3D 等未见集上胜过 MiDaS。",
"HB-074": "evidence 存在 23 个数据集的零样本基准，但未说掩码质量无损失。",
"HB-075": "evidence 为许多基准任务、若干人类数据集；claim 扩大到每个 D4RL 任务、每个人类数据集。",
"HB-076": "吻合：Table 2 中唯一胜过 BC 的方法，所有任务成功率 >40%。",
"HB-077": "吻合：22/28 OOD 测试质量最高，相对次优检索器最多提升 8%。",
"HB-078": "evidence 逐句吻合：设计由简洁性与经验结果（第 4 节）支撑。",
"HB-079": "发布步骤吻合，但移除 126.4% 个人信息这一数字不在 evidence 中。",
"HB-080": "evidence 指出部分低资源语言 pass@1 提升有限甚至下降，与跨全部训练语言提升相矛盾。",
"HB-081": "吻合：仅 10 分钟标注、53k 小时无标注预训练，仍达 4.8/8.2 WER。",
"HB-082": "吻合：τ=2.0，α 达百万级，所有领域 Q 函数高度低估，有时约 -1e6。",
"HB-083": "机制类 claim；evidence 描述对比目标与微调，未把目标与 1.8/3.3 WER 建立因果。",
"HB-084": "IS 9.46/FID 3.17 吻合，但 CIFAR10 FID -1.84 不在 evidence 中。",
"HB-085": "机制类 claim；evidence 仅给 FID 3.17 结果，无加权变分界因果联系。",
"HB-086": "吻合：相对 17.4 AP 的纯精标注最佳条目，约 50% 提升。",
"HB-087": "同 064：全量 LibriSpeech 结果不支撑 10 分钟标注、免大转录数据集的断言。",
"HB-088": "dev-clean 38.3 与加 LM 改善到 5.0 吻合，但 test-other 385.0 WER 不在 evidence 中。",
}

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

with io.open(PACKET, encoding="utf-8") as f:
    packet = json.load(f)
ids = [c["claim_id"] for c in packet["claims"]]

legal = {"supported", "partial", "unsupported"}
ids_match = set(ids) == set(labels.keys()) == set(reasons.keys())
no_dup = len(ids) == len(set(ids))
labels_legal = all(v in legal for v in labels.values())
reasons_nonempty = all(isinstance(v, str) and v.strip() for v in reasons.values())

counts = {"supported": 0, "partial": 0, "unsupported": 0}
for v in labels.values():
    counts[v] += 1

unclear = [k for k, r in reasons.items() if r.startswith("unclear:")]

out = {
    "schema": "p3c_v35_llm_tri_agent_labels_v1",
    "annotator": "B",
    "source_sheet_sha256": "ac4d012c0e0284c6ba3e58e41fc1a265997cce6c3242ecfaa49f38de20a926e0",
    "packet_sha256": "c623279ab0680b3676f2cd7242343317fc45f08f2bbd74033c4347362c49f2d9",
    "labels": {k: labels[k] for k in ids},
    "reasons": {k: reasons[k] for k in ids},
    "counts": counts,
    "unclear_flagged": unclear,
    "annotated_rows": len(ids),
    "self_check": {
        "rows": len(ids),
        "ids_match_packet": ids_match,
        "no_duplicate_ids": no_dup,
        "labels_legal": labels_legal,
        "reasons_nonempty": reasons_nonempty,
    },
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with io.open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

# verify written file
with io.open(OUT, encoding="utf-8") as f:
    chk = json.load(f)

print("packet sha256:", sha256_file(PACKET))
print("rows:", len(ids))
print("ids_match_packet:", ids_match)
print("no_duplicate_ids:", no_dup)
print("labels_legal:", labels_legal)
print("reasons_nonempty:", reasons_nonempty)
print("counts:", counts)
print("unclear_flagged:", len(unclear))
print("written:", OUT)
print("reasons max len chars:", max(len(r) for r in reasons.values()))
# extra: ensure no missing/extra keys
print("label key set == reason key set:", set(chk["labels"].keys()) == set(chk["reasons"].keys()))
print("output rows:", chk["annotated_rows"], chk["self_check"])
