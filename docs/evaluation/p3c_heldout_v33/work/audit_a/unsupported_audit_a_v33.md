# P3c Held-out v3.3・独立审计 A（unsupported 主审 21 条 + 附审 11 条）

- verdict 分布：supported 1 ｜ partial 6 ｜ unsupported 14
- mention 规则命中：3 条（v33:h:bit-change-detection:14, v33:h:swin-unetr-brain-tumor:17, v33:h:clip-transferable-vision:14）
- evidence 数值级 OCR 错：0 条

## 主审 21 条

| claim_id | verdict | category | PDF 页 | 一句话理由 |
|---|---|---|---|---|
| v33:h:bit-change-detection:14 | partial | caption-or-mechanism | p1 | 三数据集领先结论见 p7 Tab I 别处；窗口仅覆盖机制句，“best on all three test se… |
| v33:h:swin-unetr-brain-tumor:17 | partial | caption-or-mechanism | p1 | 最佳性能结论见 p9 别处（outperforms all competing approaches）；窗口仅含动… |
| v33:h:chartqa-chart-qa:06 | unsupported | number | p7 | PDF p7 为 94.54%，claim 作 96.54%；evidence 与 PDF 一致，系 claim … |
| v33:h:bit-change-detection:15 | partial | trade-off | p11 | 深度 1/8 配置一致；claim 删去效率-精度权衡，并称精度优于更深解码器，证据保留更深层或有收益。 |
| v33:h:whisper-asr:06 | unsupported | trade-off | p10 | 证据称弱监督数据可能更噪、质量更低；claim 反转为与金标准同样干净高质量。 |
| v33:h:pointnet-point-sets:07 | unsupported | number | p10 | PDF p10 为 3.7%，claim 作 5.7%；evidence 粘连前缀 a 为排版痕迹，数值与 PDF… |
| v33:h:gaussian-splatting:06 | unsupported | number | p9 | PDF p9 为 3.8 MB，claim 作 5.8 MB；evidence 与 PDF 一致，系 claim … |
| v33:h:timesnet-time-series:06 | unsupported | caption-or-mechanism | p1 | 窗口句仅述 TimesBlock 机制；“SOTA 预测精度并超越全部 Transformer 基线”无论文依据，… |
| v33:h:pointnet-point-sets:08 | unsupported | trade-off | p2 | 证据称体素表示受分辨率、稀疏性与 3D 卷积代价约束；claim 反转为不受这些约束。 |
| v33:h:codet5-code-pretrain:07 | unsupported | number | p7 | PDF p7 为 over 1.2 absolute points，claim 作 3.2；evidence 与 … |
| v33:h:bit-change-detection:13 | unsupported | number | p9 | PDF p9 为 1.7/2.4/10.8，claim 首值作 3.7；evidence 与 PDF 一致，系 c… |
| v33:h:pointnet-point-sets:06 | unsupported | entity | p6 | PDF p6 主语为 Our model（PointNet）；claim 替换为 VoxNet，实体错位。 |
| v33:h:swin-unetr-brain-tumor:16 | unsupported | number | p9 | PDF p9 平均为 0.5%，claim 作 1.5%；evidence 中 0 .7% 空格为排版痕迹，数值与… |
| v33:h:controlnet-conditional:04 | partial | scope | p4 | 证据为 U-net 各 encoder 层级；claim 放大到任意预训练扩散模型架构的每一层。 |
| v33:h:chartqa-chart-qa:05 | unsupported | entity | p9 | PDF p9 主语为 our models（VisionTaPas 等本文模型）；claim 替换为 PReFIL… |
| v33:h:chartqa-chart-qa:07 | unsupported | caption-or-mechanism | p6 | 窗口句仅述跨模态编码器结构；“每个基准 SOTA”无论文依据（VisionTaPas 仅 DVQA，PlotQA … |
| v33:h:gaussian-splatting:07 | unsupported | trade-off | p1 | 证据称高质量仍需高训练/渲染代价，快速方法必然以质量换速度；claim 两处分句均反转。 |
| v33:h:clip-transferable-vision:14 | partial | trade-off | p3 | “possible alternative”一致；claim 删去元数据稀疏质量不一的代价，补明用于 CLIP 预… |
| v33:n:chartqa-chart-qa:01 | supported | other | p7 | claim 与证据同义改写：金表提供时近完美，缺表时略降；PDF p7 原句一致。 |
| v33:h:timesnet-time-series:04 | partial | scope | p7 | 证据为长期预测 80% 以上案例 SOTA；claim 放大为所有任务的每个案例。 |
| v33:h:llava-visual-instruction:05 | unsupported | number | p7 | PDF p7 复杂推理为 81.7%（Table 5 同值 81.7±1.8），claim 作 85.7%；系 c… |

## 附审 11 条（用户标 supported，仅建议、不授权改 gold）

| claim_id | advisory_verdict | category | PDF 页 | 一句话理由 |
|---|---|---|---|---|
| v33:h:bit-change-detection:12 | partial | scope | p7 | 证据为 these datasets 上优于 other methods；claim 放大为 every data… |
| v33:h:swin-unetr-brain-tumor:13 | unsupported | entity | p1 | PDF p1 主语为 our proposed model；claim 替换为 ResNet-50，实体错位。 |
| v33:h:swin-unetr-brain-tumor:14 | unsupported | entity | p3 | PDF p3 主语为 Our model；claim 替换为 nnU-Net，实体错位。 |
| v33:h:swin-unetr-brain-tumor:15 | partial | scope | p9 | 证据为 all 5 folds 与各类平均；claim 放大为 every benchmark。 |
| v33:h:gaussian-splatting:04 | partial | scope | p2 | 证据为 all scenes tested；claim 放大为 every real-world scene。 |
| v33:h:chartqa-chart-qa:04 | partial | scope | p4 | 证据为各数据集内最常见、现实来源中普遍；claim 放大为 every real-world source。 |
| v33:h:whisper-asr:05 | partial | scope | p2 | 证据为 existing datasets 零样本迁移；claim 放大为 every speech recogn… |
| v33:h:timesnet-time-series:05 | unsupported | entity | p7 | PDF p7 主语为 Our model（TimesNet）；claim 替换为 Flowformer，实体错位。 |
| v33:h:clip-transferable-vision:13 | unsupported | number | p8 | PDF p8 为 over 20%，claim 作 over 30%；evidence 与 PDF 一致，系 cl… |
| v33:h:codet5-code-pretrain:06 | unsupported | entity | p9 | PDF p9 主语为 Our unified model（CodeT5）；claim 替换为 PLBART，实体错… |
| v33:h:codet5-code-pretrain:08 | partial | caption-or-mechanism | p1 | 窗口句仅述统一框架与多任务；“两类任务均取得 SOTA”为外加结果，别处仅称多数 CodeXGLUE 任务优于先前… |

## 数字争议 PDF 页级核对清单

| claim_id | claim_value | evidence_value | pdf_value | PDF 页 | ocr_value_error | 结论 |
|---|---|---|---|---|---|---|
| v33:h:chartqa-chart-qa:06 | 96.54% | 94.54% | 94.54% | p7 | false | claim 数字错，维持 unsupported |
| v33:h:pointnet-point-sets:07 | 5.7% | 3.7% | 3.7% | p10 | false | claim 数字错，维持 unsupported |
| v33:h:gaussian-splatting:06 | 5.8 MB | 3.8 MB | 3.8 MB | p9 | false | claim 数字错，维持 unsupported |
| v33:h:codet5-code-pretrain:07 | 3.2 | 1.2 | 1.2 | p7 | false | claim 数字错，维持 unsupported |
| v33:h:bit-change-detection:13 | 3.7/2.4/10.8 | 1.7/2.4/10.8 | 1.7/2.4/10.8 | p9 | false | claim 数字错，维持 unsupported |
| v33:h:swin-unetr-brain-tumor:16 | 1.5% | 0.5% | 0.5% | p9 | false | claim 数字错，维持 unsupported |
| v33:h:llava-visual-instruction:05 | 85.7% | 81.7% | 81.7% | p7 | false | claim 数字错，维持 unsupported |
| v33:h:clip-transferable-vision:13（附审） | 30% | 20% | 20% | p8 | false | claim 数字错，建议复核 |

## Packet evidence OCR 数值错清单

未发现 evidence_text 数值与 PDF 不符的条目；8 条主审数字争议的 evidence 均与 PDF 一致，错误位于 claim 侧。

## Packet 修复建议（建议性，未改动任何文件）

- 无需修复 evidence_text 数值；各条 claim 侧建议更正：chartqa:06 96.54%→94.54%；pointnet:07 5.7%→3.7%；gaussian:06 5.8 MB→3.8 MB；codet5:07 3.2→1.2；bit:13 3.7/2.4/10.8→1.7/2.4/10.8；swin:16 1.5%→0.5%；llava:05 85.7%→81.7%；clip:13(附审) 30%→20%。
- 排版痕迹（非数值错）可选清理：pointnet:07 “a3.7%”→“a 3.7%”；swin:16 “0 .7%”→“0.7%”。
