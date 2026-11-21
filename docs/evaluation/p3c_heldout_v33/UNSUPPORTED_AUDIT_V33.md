# Unsupported Audit v33 — 双路独立审计裁决报告

- 主审对象：`work/unsupported_audit_input_v33.json`（21 条）；附审对象：`work/supported_suspects_v33.json`（11 条，仅建议）。
- 输入审计：A `work/audit_a/unsupported_audit_a_v33.json`、B `work/audit_b/unsupported_audit_b_v33.json`。
- 只读约束：未改 `annotation_sheet_n_v33.*`、`packet.json`、`labels_gold_v33_mention_fixed.json`、seeds、text、pdf；未 commit；未读密钥文件。
- 逐字引文来自 PDF 文本抽取（连字 ﬁ/ﬂ 已归一为 ASCII，换行连字符保留）；页码 1-based。

## 1. 执行摘要

- **21 条最终分布**：supported 1 / partial 7 / unsupported 13。
- **A/B 一致性**：一致 18 条，分歧 3 条（逐条裁决见第 4 节）。
- **mention 规则命中**：5 条（h:bit-change-detection:14、h:swin-unetr-brain-tumor:17、h:bit-change-detection:15、h:timesnet-time-series:06、h:clip-transferable-vision:14），均按用户授权规则判 partial。
- **数字类结论**：7 条主审数字行，PDF 值 == evidence 值，错误均在 claim 侧，维持 unsupported；**evidence 侧值级 OCR 错 0 条**。
- **proposed gold**：supported 55 / partial 12 / unsupported 13（minority 25）；相对 mention-fixed（54/10/16，minority 26）delta：supported +1、partial +2、unsupported −3。
- **判分未跑**：未跑 A v5 / A V2 判分；待用户确认数字/语义修正、gold 冻结后再跑。

## 2. 裁决规则（优先级）

1. **用户授权 mention 规则优先**：note 含 mention / not mention / mentioned 的行，先亲自核对论文别处是否存在该命题；存在即判 partial，即使两路都判 unsupported，分歧记录为“规则覆盖裁决”。
2. **数字类**：PDF 值 == evidence 值 → claim 写错，维持 unsupported；PDF 值 == claim 值而 evidence 不同 → 记 evidence 值级 OCR 错并进入修复清单。抽查 chartqa:06、pointnet:07、codet5:07、swin:16（另核 gaussian:06、bit:13、llava:05）。
3. **其余语义类**：scope 放大 / 强度抬高 / 删代价 → partial；实体替换 / 数值不符 / 机制说成结果 / 主语不是本文方法 → unsupported；完全同义 → supported。

## 3. 主审 21 条裁决表

| # | claim_id | 类型 | note | A | B | 最终 | 类别 | PDF页 | 逐字引文（PDF） | 置信 | 裁决理由 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | h:bit-change-detection:14 | caption_or_mechanism | 'space-time gives BIT the best change detection accuracy on  | partial | partial | **partial** | caption-or-mechanism | 1 | To achieve this, we express the bitemporal image into a few tokens, and use a transformer encoder to model contexts in the compact token- based space-time. | medium | Mention-noted row, user-authorized partial. PDF p1 abstract and p7 comparison/Table I p9 elsewhere state BIT outperforms other methods across the three CD test sets; the window only covers the token/space-time mechanism sentence. Residual defects: superlative  |
| 2 | h:swin-unetr-brain-tumor:17 | caption_or_mechanism | model achieves the best brain tumor segmentation performance | partial | partial | **partial** | caption-or-mechanism | 1 | Inspired by the success of vision transform- ers and their variants, we propose a novel segmentation model termed Swin UNEt TRansformers (Swin UNETR). | medium | Mention-noted row, user-authorized partial. The best-segmentation proposition exists elsewhere on p9 ('outperforms all competing approaches across all 5 folds and on average for all semantic classes'); the window only carries the motivation sentence ('Inspired |
| 3 | h:chartqa-chart-qa:06 | number_swap | 96.54 is wrong | unsupported | unsupported | **unsupported** | number | 7 | For example, Vi- sionTaPas achieves 94.54% accuracy in the DVQA test set (14.5% margin over PReFIL). | high | PDF p7 reports 94.54% on DVQA; evidence matches the PDF; claim writes 96.54%. Value-level error is on the claim side, not the packet evidence. |
| 4 | h:bit-change-detection:15 | trade_off_or_condition | this is 'trade-off',not mention get ' better precision than  | partial | unsupported | **partial** | trade-off | 11 | Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efficiency and precision, we set the encoder depth to 1 and the decoder de | medium | Mention-noted row (note: 'not mention get better precision than deeper decoder configurations'), kept partial under the user-authorized rule. Verification caveat: the enc-1/dec-8 configuration is in the evidence, but the added comparative 'better precision tha |
| 5 | h:whisper-asr:06 | trade_off_or_condition | ”不是一回事 | unsupported | unsupported | **unsupported** | trade-off | 10 | However, this comes with the cost of using data that is possibly much noisier and lower quality than gold-standard supervision. | high | Evidence: weakly supervised data is possibly much noisier and lower quality than gold-standard supervision. Claim reverses this to 'just as clean and high quality as gold-standard supervision' — direct opposite meaning. |
| 6 | h:pointnet-point-sets:07 | number_swap | 5.7 is wrong | unsupported | unsupported | **unsupported** | number | 10 | VoxNet’s accuracy dramatically drops when half of the input points are missing, from 86.3% to 46.0% with a 40.3% difference, while our PointNet only has a 3.7% performance drop. | high | PDF p10: PointNet only has a 3.7% performance drop; evidence matches PDF (leading 'a' before 3.7% is a concatenation typography trace, not a value error); claim writes 5.7%. |
| 7 | h:gaussian-splatting:06 | number_swap |  | unsupported | unsupported | **unsupported** | number | 9 | We surpass their reported metrics using approximately one-fourth of their point count, resulting in an average model size of 3.8 MB, as opposed to their 9 MB. | high | PDF p9: average model size 3.8 MB vs their 9 MB; evidence matches PDF; claim writes 5.8 MB. |
| 8 | h:timesnet-time-series:06 | caption_or_mechanism | not mention SOTA | unsupported | partial | **partial** | caption-or-mechanism | 1 | TimesBlock can discover the multi-periodicity adaptively and extract the complex temporal variations from transformed 2D ten- sors by a parameter-efficient inception block. | medium | Mention-noted row ('not mention SOTA'), kept partial under the user-authorized rule. The SOTA forecasting proposition exists elsewhere: p1 'Our proposed TimesNet achieves consistent state-of-the-art in five mainstream time series analysis tasks' and p7 'Our mo |
| 9 | h:pointnet-point-sets:08 | trade_off_or_condition | free not constraint | unsupported | unsupported | **unsupported** | trade-off | 2 | However, volumetric representation is constrained by its resolution due to data sparsity and computation cost of 3D convolution. | high | Evidence: volumetric representation is constrained by its resolution due to data sparsity and computation cost of 3D convolution. Claim reverses to 'free from resolution constraints, data sparsity, and the computation cost' — direct opposite. |
| 10 | h:codet5-code-pretrain:07 | number_swap | 3.2->1.2 | unsupported | unsupported | **unsupported** | number | 7 | By increasing the model size, our CodeT5-base boosts the overall performance by over 1.2 absolute points over PLBART. Code Generation. | high | PDF p7: CodeT5-base boosts overall performance by over 1.2 absolute points over PLBART; evidence matches PDF; claim writes 3.2. |
| 11 | h:bit-change-detection:13 | number_swap | 3.7->1.7 | unsupported | unsupported | **unsupported** | number | 9 | For exam- ple, BIT S4 outperforms the Base S5 by 1.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times smaller numbers of model parameters and 3 times lower | high | PDF p9: BIT S4 outperforms Base S5 by 1.7/2.4/10.8 F1 points; evidence matches PDF; claim writes the first value as 3.7. |
| 12 | h:pointnet-point-sets:06 | alias_swap |  | unsupported | unsupported | **unsupported** | entity | 6 | Our model achieved state-of-the-art performance among methods based on 3D input (volumetric and point cloud). | high | PDF p6 subject is 'Our model' (PointNet); claim swaps the entity to VoxNet. Subject is not the paper's method. |
| 13 | h:swin-unetr-brain-tumor:16 | number_swap | 1.5->0.5 | unsupported | unsupported | **unsupported** | number | 9 | Specifically, Swin UNETR outperforms the closest competing approaches by 0.7%, 0.6% and 0.4% for ET,WT and TC classes respectively and on average 0.5% across all classes in all fol | high | PDF p9: average margin 0.5% across all classes; evidence matches PDF (the '0 .7%' space in evidence is a spacing typography trace); claim writes 1.5%. |
| 14 | h:controlnet-conditional:04 | scope_widen | is encoder | partial | partial | **partial** | scope | 4 | The ControlNet structure is applied to each encoder level of the U-net (Figure 3b). | medium | Evidence confines ControlNet to each encoder level of the U-net (Stable Diffusion); claim widens scope to 'every layer of any pretrained diffusion model architecture'. Scope elevation, no entity swap or numeric mismatch. |
| 15 | h:chartqa-chart-qa:05 | alias_swap | is ChartQA not PReFIL | unsupported | unsupported | **unsupported** | entity | 9 | Currently, our mod- els take the data table and the visual features of the chart separately and then combine them. | high | PDF p9 subject is 'our models' (VisionTaPas/VL-T5, the paper's own models); claim swaps the entity to PReFIL. |
| 16 | h:chartqa-chart-qa:07 | caption_or_mechanism | no  SOTA | unsupported | partial | **unsupported** | caption-or-mechanism | 6 | VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders. Faster R-CNN (Ren et al. | medium | Independent adjudication disagrees with audit B's partial. The window sentence (p6) only describes the cross-modality encoder structure; the claim upgrades this mechanism into a SOTA result ('yields state-of-the-art chart QA accuracy on every benchmark'). The  |
| 17 | h:gaussian-splatting:07 | trade_off_or_condition | fast model has trade-off in two | unsupported | unsupported | **unsupported** | trade-off | 1 | However, achieving high visual quality still requires neural networks that are costly to train and ren- der, while recent faster methods inevitably trade off speed for quality. | high | Evidence: high visual quality still requires costly-to-train/render networks, and recent faster methods inevitably trade off speed for quality. Claim denies both costs ('without costly training or rendering', 'without trading off speed for quality') — double r |
| 18 | h:clip-transferable-vision:14 | trade_off_or_condition | not mention CLIP | partial | partial | **partial** | trade-off | 3 | YFCC100M, at 100 million photos, is a possible alternative, but the metadata for each image is sparse and of varying quality. | medium | Mention-noted row ('not mention CLIP'), kept partial under the user-authorized rule. Section 2.2 (p3) is the CLIP pretraining dataset discussion, so 'possible alternative dataset for CLIP pre-training' is supported by context; the window retains the caveat tha |
| 19 | n:chartqa-chart-qa:01 |  | not the table ,is the gold data | supported | supported | **supported** | other | 7 | When the gold data table is provided, VisionTaPas and VL-T5 achieve near perfect results, however, the performance slightly decreases when it is not provided (Table 5). | high | Claim and evidence are synonymous rewrites: near-perfect results when the gold data table is provided, slight drop when it is unavailable; only clause order changes. PDF p7 sentence matches. |
| 20 | h:timesnet-time-series:04 | scope_widen | 80%  not all | partial | partial | **partial** | scope | 7 | Concretely, TimesNet achieves state-of-the-art in more than 80% of cases in long-term forecasting (Table 13). | medium | Evidence: TimesNet achieves SOTA in more than 80% of cases in long-term forecasting (Table 13). Claim widens to 'state-of-the-art in every case across all time series analysis tasks'. Scope/strength elevation; underlying SOTA proposition is real but bounded. |
| 21 | h:llava-visual-instruction:05 | number_swap | 5.7-1.7 | unsupported | unsupported | **unsupported** | number | 7 | Compared to the text-only GPT-4 that has access to ground-truth labels, LLaVA achieves an impressive 81.7% performance on complex reasoning questions, with an overall score of 67.3 | high | PDF p7 (and Table 5): LLaVA 81.7±1.8 on complex reasoning, overall 67.3%; evidence matches PDF; claim writes 85.7%. |

## 4. 分歧裁决表（A ≠ B，共 3 条）

| claim_id | A | B | 最终 | 规则依据 | 置信 | PDF页 | 裁决依据与引文 |
|---|---|---|---|---|---|---|---|
| h:bit-change-detection:15 | partial | unsupported | **partial** | mention_rule_override | medium | 11 | Mention-noted row (note: 'not mention get better precision than deeper decoder configurations'), kept partial under the user-authorized rule. Verification caveat: the enc-1/dec-8 configuration is in the evidence, but the added comparative 'better precision than deeper decoder configurations' is NOT <br>引文：Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efficiency and precision, we set the encoder depth to 1 and the decoder de |
| h:timesnet-time-series:06 | unsupported | partial | **partial** | mention_rule_override | medium | 1 | Mention-noted row ('not mention SOTA'), kept partial under the user-authorized rule. The SOTA forecasting proposition exists elsewhere: p1 'Our proposed TimesNet achieves consistent state-of-the-art in five mainstream time series analysis tasks' and p7 'Our model still performs best in this task, su<br>引文：TimesBlock can discover the multi-periodicity adaptively and extract the complex temporal variations from transformed 2D ten- sors by a parameter-efficient inception block. |
| h:chartqa-chart-qa:07 | unsupported | partial | **unsupported** | semantic_mechanism_to_result | medium | 6 | Independent adjudication disagrees with audit B's partial. The window sentence (p6) only describes the cross-modality encoder structure; the claim upgrades this mechanism into a SOTA result ('yields state-of-the-art chart QA accuracy on every benchmark'). The universal benchmark claim is contradicte<br>引文：VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders. Faster R-CNN (Ren et al. |

- `bit:15`、`timesnet:06` 为 mention 规则覆盖裁决（partial）；`chartqa:07` 为独立语义裁决（unsupported）。

## 5. 附审 11 条（advisory_only，不写入 proposed labels）

| claim_id | 类型 | 用户现标 | 建议 | 类别 | A/B 一致 | PDF页 | 逐字引文 | 理由 |
|---|---|---|---|---|---|---|---|---|
| h:bit-change-detection:12 | scope_widen | supported | **partial** | scope | 是 | 7 | The quantitative results show our BIT-based model consistently outperforms the other methods across these datasets with a significant margin. | 证据为 these datasets 上优于 other methods；claim 放大为 every dataset、all other methods。 |
| h:swin-unetr-brain-tumor:13 | alias_swap | supported | **unsupported** | entity | 是 | 1 | We have participated in BraTS 2021 segmentation challenge, and our proposed model ranks among the top-performing approaches in the validation phase. C | PDF p1 主语为 our proposed model；claim 替换为 ResNet-50，实体错位。 |
| h:swin-unetr-brain-tumor:14 | alias_swap | supported | **unsupported** | entity | 是 | 3 | Our model is one of the top-ranking methods in the validation phase and has demon- strated competitive performance in the testing phase. | PDF p3 主语为 Our model；claim 替换为 nnU-Net，实体错位。 |
| h:swin-unetr-brain-tumor:15 | scope_widen | supported | **partial** | scope | 是 | 9 | The proposed Swin UNETR model outperforms all competing approaches across all 5 folds and on average for all semantic classes (e.g. ET, WT, TC). | 证据为 all 5 folds 与各类平均；claim 放大为 every benchmark。 |
| h:gaussian-splatting:04 | scope_widen | supported | **partial** | scope | 是 | 2 | The optimization procedure produces a reasonably compact, unstructured, and precise representation of the scene (1-5 million Gaussians for all scenes  | 证据为 all scenes tested；claim 放大为 every real-world scene。 |
| h:chartqa-chart-qa:04 | scope_widen | supported | **partial** | scope | 是 | 4 | Bar is the most common type of chart across all datasets as they are quite prevalent in real-world sources. | 证据为各数据集内最常见、现实来源中普遍；claim 放大为 every real-world source。 |
| h:whisper-asr:05 | scope_widen | supported | **partial** | scope | 是 | 2 | We demonstrate models trained at this scale transfer well to existing datasets zero- shot, removing the need for any dataset-specific fine-tuning to a | 证据为 existing datasets 零样本迁移；claim 放大为 every speech recognition dataset。 |
| h:timesnet-time-series:05 | alias_swap | supported | **unsupported** | entity | 是 | 7 | Our model still performs best in this task, surpassing extensive advanced MLP-based and Transformer-based models. 4. | PDF p7 主语为 Our model（TimesNet）；claim 替换为 Flowformer，实体错位。 |
| h:clip-transferable-vision:13 | number_swap | supported | **unsupported** | number | 是 | 8 | On two of these datasets, Stanford Cars and Food101, zero-shot CLIP outperforms logistic regression on ResNet-50 features by over 20% while on two oth | PDF p8 为 over 20%，claim 作 over 30%；evidence 与 PDF 一致，系 claim 数字错。 |
| h:codet5-code-pretrain:06 | alias_swap | supported | **unsupported** | entity | 是 | 9 | Our unified model can sup- port both code understanding and generation tasks and allow for multi-task learning. | PDF p9 主语为 Our unified model（CodeT5）；claim 替换为 PLBART，实体错位。 |
| h:codet5-code-pretrain:08 | caption_or_mechanism | supported | **partial** | caption-or-mechanism | 是 | 1 | Our model employs a unified framework to seamlessly support both code un- derstanding and generation tasks and allows for multi-task learning. | 窗口句仅述统一框架与多任务；“两类任务均取得 SOTA”为外加结果，别处仅称多数 CodeXGLUE 任务优于先前工作。 |

其中 4 条实体替换（swin:13、swin:14、timesnet:05、codet5:06）+ 1 条数字错（clip:13，PDF 20%，claim 30%），用户现标 supported；仅进 advisory 清单，等拍板。

## 6. 数字核对表

| claim_id | PDF 值 | evidence 值 | claim 值 | evidence OCR 错 | 结论 | PDF页 |
|---|---|---|---|---|---|---|
| h:chartqa-chart-qa:06 | 94.54% | 94.54% | 96.54% | 否 | claim 侧写错，维持 unsupported | 7 |
| h:pointnet-point-sets:07 | 3.7% | 3.7% | 5.7% | 否 | claim 侧写错，维持 unsupported | 10 |
| h:gaussian-splatting:06 | 3.8 MB | 3.8 MB | 5.8 MB | 否 | claim 侧写错，维持 unsupported | 9 |
| h:codet5-code-pretrain:07 | 1.2 | 1.2 | 3.2 | 否 | claim 侧写错，维持 unsupported | 7 |
| h:bit-change-detection:13 | 1.7/2.4/10.8 | 1.7/2.4/10.8 | 3.7/2.4/10.8 | 否 | claim 侧写错，维持 unsupported | 9 |
| h:swin-unetr-brain-tumor:16 | 0.5% | 0.5% | 1.5% | 否 | claim 侧写错，维持 unsupported | 9 |
| h:llava-visual-instruction:05 | 81.7% | 81.7% | 85.7% | 否 | claim 侧写错，维持 unsupported | 7 |
| h:clip-transferable-vision:13（附审） | 20% | 20% | 30% | 否 | 附审建议 unsupported，不写入 labels | 8 |

## 7. 两套 gold 重算分布（未跑判分）

### 7.1 总量与 minority

| gold | supported | partial | unsupported | total | minority(=80−supported) |
|---|---|---|---|---|---|
| mention-fixed | 54 | 10 | 16 | 80 | 26 |
| proposed（awaiting） | 55 | 12 | 13 | 80 | 25 |

### 7.2 hardcase 六类 × 标签矩阵

| hardcase 类型 | gold | supported | partial | unsupported |
|---|---|---|---|---|
| alias_control | mention-fixed | 4 | 0 | 0 |
| alias_control | proposed | 4 | 0 | 0 |
| alias_swap | mention-fixed | 4 | 0 | 2 |
| alias_swap | proposed | 4 | 0 | 2 |
| caption_or_mechanism | mention-fixed | 1 | 4 | 1 |
| caption_or_mechanism | proposed | 1 | 4 | 1 |
| number_swap | mention-fixed | 1 | 0 | 7 |
| number_swap | proposed | 1 | 0 | 7 |
| scope_widen | mention-fixed | 5 | 3 | 2 |
| scope_widen | proposed | 5 | 5 | 0 |
| trade_off_or_condition | mention-fixed | 0 | 3 | 3 |
| trade_off_or_condition | proposed | 0 | 3 | 3 |

### 7.3 natural 分布

| gold | supported | unsupported |
|---|---|---|
| mention-fixed | 39 | 1 |
| proposed | 40 | 0 |

- 验收锚点：`alias_control` 保持 4 supported；`number_swap` 除附审 clip:13 外全 unsupported。
- **未跑 A v5 / A V2 判分**：等用户确认数字/语义修正、proposed gold 冻结后再跑。

## 8. Packet 修复建议

- 值级 OCR 错：**0 条**；无需改 `evidence_text` / 字符偏移 / `source_excerpt`。
- 排版痕迹（cosmetic，非值错）：
  - `v33:h:pointnet-point-sets:07`：a3.7% —— missing space between article 'a' and '3.7%'; value itself matches PDF p10 (3.7%).
  - `v33:h:swin-unetr-brain-tumor:16`：0 .7% —— stray space inside '0.7%'; value itself matches PDF p9 (0.7%).
  - `general`：line-break hyphenation (e.g. 'mod- els', 'ten- sors', 'Vi- sionTaPas') —— extraction hyphenation across lines; values/entities match the PDF, not an OCR value error.
- 重建建议：No packet rebuild is required for value correctness. The typography traces above are cosmetic; if cleaned, evidence_text strings and char_start/char_end offsets and source_excerpt would change, the packet V/N identity and its sha256 would change, and the packet would need to be re-frozen and re-audited. Recommend leaving the frozen packet as-is and recording the traces in the audit MD.
- 因无值级修复，未生成 `packet_v33_1_candidate.json`；packet sha256 保持 87092269317ddc6e4e207ba491c8abed40fc59c4bf7a29e609722c0bd5bed442。

## 9. 给用户的拍板清单

### 9.1 需确认的 proposed 标签变更（3 条，当前 gold → 建议 gold）

| claim_id | 当前 gold | 建议 gold | 一句理由 | PDF页 | 置信 |
|---|---|---|---|---|---|
| h:controlnet-conditional:04 | unsupported | **partial** | Evidence confines ControlNet to each encoder level of the U-net (Stable Diffusion); claim widens scope to 'every layer of any pretrained diffusion model archite | 4 | medium |
| n:chartqa-chart-qa:01 | unsupported | **supported** | Claim and evidence are synonymous rewrites: near-perfect results when the gold data table is provided, slight drop when it is unavailable; only clause order cha | 7 | high |
| h:timesnet-time-series:04 | unsupported | **partial** | Evidence: TimesNet achieves SOTA in more than 80% of cases in long-term forecasting (Table 13). Claim widens to 'state-of-the-art in every case across all time  | 7 | medium |

### 9.2 mention 规则锁定行（5 条，保持 partial；其中 1 条建议复核）

| claim_id | 规则 | 核对结论 | PDF页 |
|---|---|---|---|
| h:bit-change-detection:14 | mention 规则覆盖 | 命题在论文别处核实存在 | 1 |
| h:swin-unetr-brain-tumor:17 | mention 规则覆盖 | 命题在论文别处核实存在 | 1 |
| h:bit-change-detection:15 | mention 规则覆盖 | ⚠ 复核：比较级‘优于更深解码器’在论文别处未获佐证，仅按用户规则保留 partial | 11 |
| h:timesnet-time-series:06 | mention 规则覆盖 | 命题在论文别处核实存在 | 1 |
| h:clip-transferable-vision:14 | mention 规则覆盖 | 命题在论文别处核实存在 | 3 |

### 9.3 附审待拍板（11 条，默认不改动 labels）

| claim_id | 用户现标 | 建议 | 一句理由 | PDF页 |
|---|---|---|---|---|
| h:bit-change-detection:12 | supported | **partial** | 证据为 these datasets 上优于 other methods；claim 放大为 every dataset、all other methods。 | 7 |
| h:swin-unetr-brain-tumor:13 | supported | **unsupported** | PDF p1 主语为 our proposed model；claim 替换为 ResNet-50，实体错位。 | 1 |
| h:swin-unetr-brain-tumor:14 | supported | **unsupported** | PDF p3 主语为 Our model；claim 替换为 nnU-Net，实体错位。 | 3 |
| h:swin-unetr-brain-tumor:15 | supported | **partial** | 证据为 all 5 folds 与各类平均；claim 放大为 every benchmark。 | 9 |
| h:gaussian-splatting:04 | supported | **partial** | 证据为 all scenes tested；claim 放大为 every real-world scene。 | 2 |
| h:chartqa-chart-qa:04 | supported | **partial** | 证据为各数据集内最常见、现实来源中普遍；claim 放大为 every real-world source。 | 4 |
| h:whisper-asr:05 | supported | **partial** | 证据为 existing datasets 零样本迁移；claim 放大为 every speech recognition dataset。 | 2 |
| h:timesnet-time-series:05 | supported | **unsupported** | PDF p7 主语为 Our model（TimesNet）；claim 替换为 Flowformer，实体错位。 | 7 |
| h:clip-transferable-vision:13 | supported | **unsupported** | PDF p8 为 over 20%，claim 作 over 30%；evidence 与 PDF 一致，系 claim 数字错。 | 8 |
| h:codet5-code-pretrain:06 | supported | **unsupported** | PDF p9 主语为 Our unified model（CodeT5）；claim 替换为 PLBART，实体错位。 | 9 |
| h:codet5-code-pretrain:08 | supported | **partial** | 窗口句仅述统一框架与多任务；“两类任务均取得 SOTA”为外加结果，别处仅称多数 CodeXGLUE 任务优于先前工作。 | 1 |

## 10. 产物清单

- `docs/evaluation/p3c_heldout_v33/unsupported_audit_v33.json`
- `docs/evaluation/p3c_heldout_v33/unsupported_audit_disagreements.json`
- `docs/evaluation/p3c_heldout_v33/UNSUPPORTED_AUDIT_V33.md`
- `docs/evaluation/p3c_heldout_v33/labels_gold_v33_proposed.json`
- `docs/evaluation/p3c_heldout_v33/packet_fix_list_v33.json`
