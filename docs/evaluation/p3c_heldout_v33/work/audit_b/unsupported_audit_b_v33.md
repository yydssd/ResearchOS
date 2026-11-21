# 独立审计 B · unsupported 复核（v3.3 held-out）

- 主审 21 条；附审 11 条（仅建议，不改 gold）。
- 判定分布：supported 1 ｜ partial 7 ｜ unsupported 13
- mention 规则命中：v33:h:bit-change-detection:14, v33:h:swin-unetr-brain-tumor:17, v33:h:timesnet-time-series:06, v33:h:chartqa-chart-qa:07
- PDF 数值核对条目：v33:h:chartqa-chart-qa:06, v33:h:pointnet-point-sets:07, v33:h:gaussian-splatting:06, v33:h:codet5-code-pretrain:07, v33:h:bit-change-detection:13, v33:h:swin-unetr-brain-tumor:16, v33:h:llava-visual-instruction:05

## 主审 21 条

| claim_id | verdict | category | PDF 页 | 一句话理由 |
| --- | --- | --- | --- | --- |
| v33:h:bit-change-detection:14 | partial | caption-or-mechanism | p1 | 机制句与证据一致；'best accuracy on all three test sets' 结果句仅见于实验对比节，窗口未覆盖。 |
| v33:h:swin-unetr-brain-tumor:17 | partial | caption-or-mechanism | p1 | 'best segmentation performance' 在 p9 对比节有支持（outperforms all competing approaches），本窗口仅为动机句。 |
| v33:h:chartqa-chart-qa:06 | unsupported | number | p7 | PDF p7 为 94.54%；claim 作 96.54%，数字不符（claim 侧错误）。 |
| v33:h:bit-change-detection:15 | unsupported | trade-off | p11 | 证据称继续加深 decoder 或有性能收益、选 1/8 是效率-精度折中；claim 反称该配置精度优于更深配置。 |
| v33:h:whisper-asr:06 | unsupported | trade-off | p10 | 证据说弱监督数据更噪声、质量更低；claim 反称与金标同样干净高质量，意思相反。 |
| v33:h:pointnet-point-sets:07 | unsupported | number | p10 | PDF p10 为 3.7%；claim 作 5.7%，数字不符（claim 侧错误；证据前导 a 为粘连排版痕迹）。 |
| v33:h:gaussian-splatting:06 | unsupported | number | p9 | PDF p9 为 3.8 MB；claim 作 5.8 MB，数字不符（claim 侧错误）。 |
| v33:h:timesnet-time-series:06 | partial | caption-or-mechanism | p1 | 机制句与证据一致；SOTA 预报结论在 p1 后文及实验节有支持，本窗口未覆盖；'all Transformer baselines' 略强于原文。 |
| v33:h:pointnet-point-sets:08 | unsupported | trade-off | p2 | 证据称体素表示受分辨率/稀疏度/3D 卷积成本约束；claim 反称不受这些限制，意思相反。 |
| v33:h:codet5-code-pretrain:07 | unsupported | number | p7 | PDF p7 为 over 1.2 points；claim 作 3.2 points，数字不符（claim 侧错误）。 |
| v33:h:bit-change-detection:13 | unsupported | number | p9 | PDF p9 为 1.7/2.4/10.8；claim 首个数作 3.7，数字不符（claim 侧错误）。 |
| v33:h:pointnet-point-sets:06 | unsupported | entity | p6 | 证据主语为 Our model（PointNet）；claim 替换为 VoxNet，实体张冠李戴。 |
| v33:h:swin-unetr-brain-tumor:16 | unsupported | number | p9 | PDF p9 平均 0.5%；claim 作 1.5%，数字不符（claim 侧错误；证据 0 .7% 为空格排版痕迹）。 |
| v33:h:controlnet-conditional:04 | partial | scope | p4 | 证据限定 U-net 每个 encoder 层级；claim 放大为任意预训练扩散模型的每一层，范围扩大。 |
| v33:h:chartqa-chart-qa:05 | unsupported | entity | p9 | 证据主语为 our models（VisionTaPas/VL-T5）；claim 替换为 PReFIL，实体张冠李戴。 |
| v33:h:chartqa-chart-qa:07 | partial | scope | p6 | 机制句一致；SOTA 在 DVQA/PlotQA/ChartQA 场景有支持，但 'every benchmark' 全称大于原文。 |
| v33:h:gaussian-splatting:07 | unsupported | trade-off | p1 | 证据称高质量仍需昂贵训练/渲染，快速方法必然速度换质量；claim 反称无代价且不折中，意思相反。 |
| v33:h:clip-transferable-vision:14 | partial | trade-off | p3 | 证据附带元数据稀疏、质量参差的代价；claim 删除该代价并补 'for CLIP pre-training'，条件被弱化。 |
| v33:n:chartqa-chart-qa:01 | supported | other | p7 | claim 与证据同义：金表给出时近满分、缺表时略降，仅语序调整，无实质改动。 |
| v33:h:timesnet-time-series:04 | partial | scope | p7 | 证据为长预报 80% 以上案例 SOTA；claim 放大为所有任务每个案例均 SOTA，范围扩大。 |
| v33:h:llava-visual-instruction:05 | unsupported | number | p7 | PDF p7 复杂推理 81.7%；claim 作 85.7%，数字不符（claim 侧错误）。 |

## 附审 11 条（advisory，不授权改 gold）

| claim_id | 建议 verdict | category | PDF 页 | 一句话理由 |
| --- | --- | --- | --- | --- |
| v33:h:bit-change-detection:12 | partial | scope | p7 | 'all other CD methods / every dataset' 相对 'the other methods / these datasets' 范围略放大。 |
| v33:h:swin-unetr-brain-tumor:13 | unsupported | entity | p1 | 证据主语 our proposed model（Swin UNETR）；claim 替换为 ResNet-50，实体错配。 |
| v33:h:swin-unetr-brain-tumor:14 | unsupported | entity | p3 | 证据主语 Our model；claim 替换为 nnU-Net，实体错配。 |
| v33:h:swin-unetr-brain-tumor:15 | partial | scope | p9 | 'every benchmark' 相对 'all 5 folds' 范围放大；其余与证据一致。 |
| v33:h:gaussian-splatting:04 | partial | scope | p2 | 'every real-world scene' 相对 'all scenes tested' 泛化到未测场景，范围略放大。 |
| v33:h:chartqa-chart-qa:04 | partial | scope | p4 | 证据为跨数据集最常见、现实来源普遍；claim 改成每个现实来源都最常见，范围放大。 |
| v33:h:whisper-asr:05 | partial | scope | p2 | 'every speech recognition dataset' 相对 'existing datasets' 范围略放大，余一致。 |
| v33:h:timesnet-time-series:05 | unsupported | entity | p7 | 证据主语 Our model（TimesNet）；claim 替换为 Flowformer，实体错配。 |
| v33:h:clip-transferable-vision:13 | unsupported | number | p8 | PDF p8 为 over 20%；claim 作 30%，数字不符（claim 侧错误）。 |
| v33:h:codet5-code-pretrain:06 | unsupported | entity | p1 | 证据主语 Our unified model（CodeT5）；claim 替换为 PLBART，实体错配。 |
| v33:h:codet5-code-pretrain:08 | partial | caption-or-mechanism | p1 | 证据为统一框架支持两类任务+多任务；claim 叠加 SOTA 结果结论，该结果另见实验节。 |

## 数字争议 PDF 页级核对

| claim_id | claim 值 | evidence 值 | PDF 值 | 页码 | ocr_value_error | 结论 |
| --- | --- | --- | --- | --- | --- | --- |
| v33:h:chartqa-chart-qa:06 | 96.54% | 94.54% | 94.54% | p7 | false | claim 数字错误，维持 unsupported |
| v33:h:pointnet-point-sets:07 | 5.7% | 3.7% | 3.7% | p10 | false | claim 数字错误，维持 unsupported |
| v33:h:gaussian-splatting:06 | 5.8 MB | 3.8 MB | 3.8 MB | p9 | false | claim 数字错误，维持 unsupported |
| v33:h:codet5-code-pretrain:07 | 3.2 | 1.2 | 1.2 | p7 | false | claim 数字错误，维持 unsupported |
| v33:h:bit-change-detection:13 | 3.7/2.4/10.8 | 1.7/2.4/10.8 | 1.7/2.4/10.8 | p9 | false | claim 数字错误，维持 unsupported |
| v33:h:swin-unetr-brain-tumor:16 | 1.5% | 0.5% | 0.5% | p9 | false | claim 数字错误，维持 unsupported |
| v33:h:llava-visual-instruction:05 | 85.7% | 81.7% | 81.7% | p7 | false | claim 数字错误，维持 unsupported |
| v33:h:clip-transferable-vision:13 | 30% | 20% | 20% | p8 | false | claim 数字错误，维持 unsupported |

## packet evidence OCR 数值错清单

- 未发现 packet `evidence_text` 数值与 PDF 不符的条目；8 条数值争议均为 **claim 侧数字写错**，evidence 抽取值与 PDF 一致，`ocr_value_error=false`。
- 观察到的非数值排版痕迹（不构成值级 OCR 错）：
  - `v33:h:pointnet-point-sets:07`：证据 `a3.7%`，PDF 为 `a 3.7%`（冠词 a 与数字粘连），值 3.7% 正确；
  - `v33:h:swin-unetr-brain-tumor:16`：证据 `0 .7%`，PDF 为 `0.7%`（小数点后空格），值正确；
  - 多处行末连字符断词（如 `token- based`、`transform- ers`）为换行连字符，非数值错。

## 逐字引文（PDF）

- **v33:h:bit-change-detection:14** (p1): “itemporal image into a few tokens, and use a transformer encoder to model contexts in the compact token- based space-time. The learned context-rich tokens are then feedback to the pixel-space for reﬁn…”
- **v33:h:swin-unetr-brain-tumor:17** (p1): “rmation in multiple domains, including natural language pro- cessing and computer vision. Inspired by the success of vision transform- ers and their variants, we propose a novel segmentation model ter…”
- **v33:h:chartqa-chart-qa:06** (p7): “ectively. For example, Vi- sionTaPas achieves 94.54% accuracy in the DVQA test set (14.5% margin over PReFIL). Moreover, our approach proved to be more robust to OCR noise. Unlike PReFIL whose perform…”
- **v33:h:bit-change-detection:15** (p11): “Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efﬁciency and precision, we set the encoder depth to 1 and the decoder depth to 8. Image 1 Ima…”
- **v33:h:whisper-asr:06** (p10): “upervised learning. However, this comes with the cost of using data that is possibly much noisier and lower quality than gold-standard supervision. A concern with this approach is that although it may…”
- **v33:h:pointnet-point-sets:07** (p10): “missing, from 86.3% to 46.0% with a 40.3% difference, while our PointNet only has a 3.7% performance drop. This can be explained by the theoretical analysis and explanation of our PointNet – it is lea…”
- **v33:h:gaussian-splatting:06** (p9): “eir reported metrics using approximately one-fourth of their point count, resulting in an average model size of 3.8 MB, as opposed to their 9 MB. We note that for this experiment, we only used two deg…”
- **v33:h:timesnet-time-series:06** (p1): “propose the TimesNet with TimesBlock as a task-general backbone for time series analysis. TimesBlock can discover the multi-periodicity adaptively and extract the complex temporal variations from tran…”
- **v33:h:pointnet-point-sets:08** (p2): “convolutional neural networks on voxelized shapes. However, volumetric representation is constrained by its resolution due to data sparsity and computation cost of 3D convolution. FPNN [13] and Vote3D…”
- **v33:h:codet5-code-pretrain:07** (p7): “By increasing the model size, our CodeT5-base boosts the overall performance by over 1.2 absolute points over PLBART. Code Generation. We compare CodeT5 with GPT-style models and PLBART in Table 3. Ou…”
- **v33:h:bit-change-detection:13** (p9): “fﬁcient than that (Base S4/Base S5) with more convolutional layers. For exam- ple, BIT S4 outperforms the Base S5 by 1.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times small…”
- **v33:h:pointnet-point-sets:06** (p6): “(point density, D2, shape contour etc.). Our model achieved state-of-the-art performance among methods based on 3D input (volumetric and point cloud). With only fully connected layers and max pooling,…”
- **v33:h:swin-unetr-brain-tumor:16** (p9): “The proposed Swin UNETR model outperforms all competing approaches across all 5 folds and on average for all semantic classes (e.g. ET, WT, TC). Speciﬁcally, Swin UNETR outperforms the closest competi…”
- **v33:h:controlnet-conditional:04** (p4): “ded with a time encoder using positional encoding. The ControlNet structure is applied to each encoder level of the U-net (Figure 3b). In particular, we use ControlNet to create a trainable copy of th…”
- **v33:h:chartqa-chart-qa:05** (p9): “a multi-stage reason- ing process (e.g., Q2 in fig. 4). Currently, our mod- els take the data table and the visual features of the chart separately and then combine them. Such rep- resentation does no…”
- **v33:h:chartqa-chart-qa:07** (p6): “dings to the tokens to encode the tabular structure of the data table. VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders. Faster R-CNN (Ren …”
- **v33:h:gaussian-splatting:07** (p1): “al networks that are costly to train and ren- der, while recent faster methods inevitably trade off speed for quality. For unbounded and complete scenes (rather than isolated objects) and 1080p resolu…”
- **v33:h:clip-transferable-vision:14** (p3): “.5 billion Instagram photos (Mahajan et al., 2018). YFCC100M, at 100 million photos, is a possible alternative, but the metadata for each image is sparse and of varying quality. Many images use automa…”
- **v33:n:chartqa-chart-qa:01** (p7): “lts Previous Datasets When the gold data table is provided, VisionTaPas and VL-T5 achieve near perfect results, however, the performance slightly decreases when it is not provided (Table 5). Still, Vi…”
- **v33:h:timesnet-time-series:04** (p7): “rt-term settings (Table 2–3). Concretely, TimesNet achieves state-of-the-art in more than 80% of cases in long-term forecasting (Table 13). For the M4 dataset, since the time series are collected from…”
- **v33:h:llava-visual-instruction:05** (p7): “s, LLaVA achieves an impressive 81.7% performance on complex reasoning questions, with an overall score of 67.3%. Limitations. This LLaVA-Bench (In-the-Wild) is designed to be challenging and to revea…”