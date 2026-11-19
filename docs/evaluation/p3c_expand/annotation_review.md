# P3c 扩样标注复核表（report-level，盲标）

> 本包由 `scripts/p3c_expand_build.py` 离线生成，**不含任何既有判官/人工标签**。
> 标签取值：`supported` / `partial` / `unsupported` / `unclear`。

## 标签定义

- **`supported`**：所引证据直接蕴含 claim 原文，包括关键数值、条件与比较对象。
- **`partial`**：证据只支持 claim 的一部分、较弱版本，或 claim 追加了一个未被证据覆盖的条件/限定/比较。
- **`unsupported`**：证据与 claim 矛盾、无关，或未提供 claim 所断言的事实。
- **`unclear`**：证据本身含糊、残缺、截断或无法读懂；证据清楚而结论不认同，不应使用本类。

## 四条易错类型

1. **限定语（qualifier / condition / comparison）**：数据集、噪声等级、比较对象、时间范围等条件若未被证据覆盖，整体不能判 supported；只覆盖主干事实记 partial。
2. **脚注与引用编号**：`[n]` 是出处指针，不等于事实支持；核对编号指向的方法/数据集与 claim 是否一致，编号转写错误按 partial/unsupported 处理。
3. **跨设定泛化**：证据来自某一数据集/设定，claim 把结论推广到其他数据集、任务或方法族；范围扩大而证据未覆盖时记 partial 或 unsupported。
4. **近逐字**：claim 几乎照抄证据时，仍要逐字核对被改动的实体、数值、单位与比较对象；近逐字不自动等于 supported。

## 逐条快速预览

### aioir_001（19）

| claim_id | mode | claim | source |
|---|---|---|---|
| exp:ledger:aioir_001:01 | ledger | Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art… | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| exp:ledger:aioir_001:02 | ledger | Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_001:03 | ledger | This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degra… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_001:04 | ledger | The encoder gradually reduces spatial resolution and expands channel capacity, yielding a compact latent representation… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_001:05 | ledger | The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 25… | TransWeather: Transformer-based Restoration of Images Degra… |
| exp:ledger:aioir_001:06 | ledger | In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%. | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| exp:ledger:aioir_001:07 | ledger | For denoising tasks with varying noise levels (σ=15\sigma=15, 2525, 5050), AnyIR reduces the inference time from 41-42 … | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| exp:ledger:aioir_001:08 | ledger | We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog… | TransWeather: Transformer-based Restoration of Images Degra… |
| exp:ledger:aioir_001:09 | ledger | Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_001:10 | ledger | The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the numbe… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_001:11 | ledger | By achieving an effective balance between accuracy and speed, AnyIR provides a compelling solution for efficient, high-… | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| exp:ledger:aioir_001:12 | ledger | Despite promising results, these approaches significantly increase model size, inference time, or rely on degradation-s… | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| exp:offline:aioir_001:02 | offline | The cited evidence indicates that compared with MEASNet [26], the proposed model achieves an average PSNR improvement o… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:offline:aioir_001:03 | offline | The cited evidence indicates that this comes with average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-,… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| x2:report:aioir_001:01 | llm | Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performa… | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| x2:report:aioir_001:02 | llm | Compared with MEASNet, the model improves average PSNR by 0.30 dB while reducing parameters by 24.1%, highlighting supe… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| x2:report:aioir_001:03 | llm | The reported trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and … | SASFormer: Stage-Aware Selective Attention Transformer for … |
| x2:report:aioir_001:04 | llm | For frames per second, AnyIR records 1.97 FPS and PromptIR 1.34 FPS, a nearly 50% advantage for AnyIR. | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| x2:report:aioir_001:05 | llm | For denoising at varying noise levels, AnyIR reduces inference time from 41-42 seconds to 30 seconds, which represents … | Any Image Restoration via Efficient Spatial-Frequency Degra… |

### aioir_002（19）

| claim_id | mode | claim | source |
|---|---|---|---|
| exp:ledger:aioir_002:01 | ledger | Specifically, our proposed ADSM shows a performance gain of 0.37 dB over DehazeFormer [7] on RESIDE-6K dataset. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_002:02 | ledger | Our approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_002:05 | ledger | 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five bench… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_002:06 | ledger | Our proposed approach achieves the more visual pleasing raindrop removal results over the other evaluated methods. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_002:07 | ledger | Quantitative comparison on the RainDrop test dataset based on PSNR and SSIM. | TransWeather: Transformer-based Restoration of Images Degra… |
| exp:ledger:aioir_002:08 | ledger | Our proposed latent prompt generators enables our model to focus on the targeted restoration task without relying on ex… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_002:09 | ledger | The scarcity of such samples not only limits the model’s exposure to severe degradation patterns but also biases the tr… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_002:10 | ledger | 4.3.1 Referenced Quality Metrics We use PSNR and SSIM to evaluate the performance of dif- ferent models. | TransWeather: Transformer-based Restoration of Images Degra… |
| exp:ledger:aioir_002:11 | ledger | However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_002:12 | ledger | Our proposed approach achieves the more visual pleasing desnowing results over the other evaluated methods. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:offline:aioir_002:02 | offline | The cited evidence indicates that the proposed approach obtains a performance improvement by 1.13 dB over WeatherDiff [… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:offline:aioir_002:08 | offline | The cited evidence indicates that our proposed latent prompt generators enables the proposed model to focus on the targ… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_002:01 | llm | The proposed ADSM reports a 0.37 dB gain relative to DehazeFormer on the RESIDE-6K dataset. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_002:02 | llm | The proposed approach obtains a 1.13 dB improvement over WeatherDiff when tested on the Raindrop-A dataset. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_002:03 | llm | The authors evaluate quantitative PSNR and SSIM results in Tables 1, 2, and 3 on Test1 for fog plus rain removal, Snow1… | TransWeather: Transformer-based Restoration of Images Degra… |
| x2:report:aioir_002:04 | llm | Inference time in the table is measured by feeding a 256 × 256 image through each model during the inference stage. | TransWeather: Transformer-based Restoration of Images Degra… |
| x2:report:aioir_002:05 | llm | The method outperforms competing approaches on UIF and UIQI scores across five benchmark datasets: U45, EUVP-330, SQUID… | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_002:06 | llm | The proposed method produces more visually pleasing raindrop removal results than the other evaluated methods. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_002:07 | llm | Latent prompt generators allow the model to focus on the targeted restoration task without extra image pairs or prompts… | All-in-one Weather-degraded Image Restoration via Adaptive … |

### aioir_003（14）

| claim_id | mode | claim | source |
|---|---|---|---|
| exp:ledger:aioir_003:01 | ledger | Compared with MoCE-IR, our method improves the average PSNR by 1.60 dB, highlighting its superior cross-degradation gen… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_003:02 | ledger | ❑Compared to state-of-the-art underwater image restora- tion methods, UniUIR achieves superior results in extensive qua… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_003:03 | ledger | We achieve all-in-one weather-degraded image restoration via an adaptive degradation-aware self-prompting model, which … | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_003:09 | ledger | The removal of key components, including DAM V2, SFPG, or LCDM, or their substitution with lighter alternatives such as… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_003:10 | ledger | The encoder learns robust representations with implicit degradation awareness, while the decoder adaptively selects inf… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_003:11 | ledger | Therefore, we adopt three prompts as a trade-off between restoration accuracy and model complexity. | SASFormer: Stage-Aware Selective Attention Transformer for … |
| exp:ledger:aioir_003:12 | ledger | These prompts enable our restoration model to understand prevalent weather distortions and effectively aid in reconstru… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_003:01 | llm | The comparison with MoCE-IR shows a 1.60 dB average PSNR improvement, which is presented as superior cross-degradation … | SASFormer: Stage-Aware Selective Attention Transformer for … |
| x2:report:aioir_003:02 | llm | In extensive qualitative and quantitative evaluations, UniUIR outperforms state-of-the-art underwater image restoration… | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_003:03 | llm | An adaptive degradation-aware self-prompting model achieves all-in-one weather-degraded image restoration by using late… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_003:04 | llm | Relative to MoCE-IR, average PSNR gains are 0.22, 0.36, and 1.01 dB on the 3-, 5-, and 11-degradation test sets, respec… | SASFormer: Stage-Aware Selective Attention Transformer for … |
| x2:report:aioir_003:05 | llm | When the decoder’s CSA+SSA is replaced by ASSSA and ASCSA, PSNR rises by 0.51 dB and 1.17 dB, respectively, supporting … | SASFormer: Stage-Aware Selective Attention Transformer for … |
| x2:report:aioir_003:06 | llm | The method reports higher UIF and UIQI scores than competing approaches on five benchmark datasets: U45, EUVP-330, SQUI… | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_003:07 | llm | PSNR rises from 29.6924 dB without prompts to 30.0593 dB with three prompts, and adding more prompts produces only marg… | SASFormer: Stage-Aware Selective Attention Transformer for … |

### aioir_004（16）

| claim_id | mode | claim | source |
|---|---|---|---|
| exp:ledger:aioir_004:01 | ledger | Speciﬁcally, when compared to the recent best method VDN [118], our algorithm demonstrates a performance gain of 0.44 d… | Learning Enriched Features for Real Image Restoration and E… |
| exp:ledger:aioir_004:02 | ledger | For instance, our method achieves 8.94 dB improvement over CBDNet [39] on the SIDD dataset and 1.82 dB on DND. | Learning Enriched Features for Real Image Restoration and E… |
| exp:ledger:aioir_004:03 | ledger | Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL d… | Learning Enriched Features for Real Image Restoration and E… |
| exp:ledger:aioir_004:04 | ledger | Partic- ularly, compared to LP-KPN [14], our method provides performance gains of 0.45 dB, 0.74 dB, and 0.22 dB for sca… | Learning Enriched Features for Real Image Restoration and E… |
| exp:ledger:aioir_004:09 | ledger | Method HDRNet [36] W-Box [45] DR [75] DPE [19] DeepUPE [100] MIRNet (Ours) PSNR 21.96 18.57 20.97 22.15 23.04 23.73 SSI… | Learning Enriched Features for Real Image Restoration and E… |
| exp:ledger:aioir_004:10 | ledger | • We achieve state-of-the-art performance on multiple datasets. | TransWeather: Transformer-based Restoration of Images Degra… |
| exp:ledger:aioir_004:11 | ledger | 11, which demonstrate the complementary nature of the two modules. | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| exp:ledger:aioir_004:12 | ledger | It shows that the proposed AnyIR can effectively restore the clean image from its degraded counterparts compared to oth… | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| x2:report:aioir_004:01 | llm | Compared with VDN, the algorithm attains a 0.44 dB gain on SIDD and a 0.50 dB gain on DND. | Learning Enriched Features for Real Image Restoration and E… |
| x2:report:aioir_004:02 | llm | Against CBDNet, the approach improves by 8.94 dB on SIDD and 1.82 dB on DND. | Learning Enriched Features for Real Image Restoration and E… |
| x2:report:aioir_004:03 | llm | MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek. | Learning Enriched Features for Real Image Restoration and E… |
| x2:report:aioir_004:04 | llm | Compared with LP-KPN, the method yields performance gains of 0.45 dB, 0.74 dB, and 0.22 dB at scaling factors ×2, ×3, a… | Learning Enriched Features for Real Image Restoration and E… |
| x2:report:aioir_004:05 | llm | PSNR and SSIM results are tabulated in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and … | TransWeather: Transformer-based Restoration of Images Degra… |
| x2:report:aioir_004:06 | llm | AnyIR reaches 1.97 FPS, while PromptIR reaches 1.34 FPS, a nearly 50% advantage for AnyIR. | Any Image Restoration via Efficient Spatial-Frequency Degra… |
| x2:report:aioir_004:07 | llm | For inference on 256 × 256 images, the table reports the feed-forward time for each model. | TransWeather: Transformer-based Restoration of Images Degra… |
| x2:report:aioir_004:08 | llm | For denoising at noise levels σ=15, 25, and 50, AnyIR reduces inference time from 41-42 seconds to 30 seconds, exceedin… | Any Image Restoration via Efficient Spatial-Frequency Degra… |

### aioir_005（15）

| claim_id | mode | claim | source |
|---|---|---|---|
| exp:ledger:aioir_005:02 | ledger | As illustrated, our proposed ADSM advances the recent state-of-the-art DRSformer [56] by 0.06 dB in PSNR. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_005:06 | ledger | Our proposed approach achieves the more visual pleasing rain-by-raindrop removal results over the other evaluated metho… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_005:07 | ledger | This module extracts degradation prior information in both spatial and frequency domains, and adaptively selects the mo… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_005:08 | ledger | To achieve this, we use a Spatial- Frequency Prior Generator (SFPG) to extract a compact prior Z from Xlq and Xgt, inje… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_005:09 | ledger | This design enables collaborative prior extraction and preserves global context, all within linear computational comple… | UniUIR: Considering Underwater Image Restoration as An All-… |
| exp:ledger:aioir_005:10 | ledger | Our proposed approach achieves the more visual pleasing deraining results over the other evaluated methods. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| exp:ledger:aioir_005:12 | ledger | For instance, the 4-Step→8-Step setting achieves the highest PSNR but requires 154 ms for inference, which is considera… | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_005:01 | llm | Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB. | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_005:02 | llm | Compared with the recent state-of-the-art DRSformer, the proposed ADSM reports a 0.06 dB PSNR gain. | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_005:03 | llm | Quantitative PSNR and SSIM results appear in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal)… | TransWeather: Transformer-based Restoration of Images Degra… |
| x2:report:aioir_005:04 | llm | Inference time in the table measures how long each model takes to process a 256 × 256 image during the inference stage. | TransWeather: Transformer-based Restoration of Images Degra… |
| x2:report:aioir_005:05 | llm | Across five benchmarks (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS), the method records higher UIF and UIQI scores… | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_005:06 | llm | For rain-by-raindrop removal, the proposed approach produces visually more pleasing results than the other evaluated me… | All-in-one Weather-degraded Image Restoration via Adaptive … |
| x2:report:aioir_005:07 | llm | A module gathers degradation prior information in spatial and frequency domains and adaptively chooses task-specific pr… | UniUIR: Considering Underwater Image Restoration as An All-… |
| x2:report:aioir_005:08 | llm | The Spatial-Frequency Prior Generator (SFPG) extracts a compact prior Z from Xlq and Xgt, then injects it into MMoE-UIR… | UniUIR: Considering Underwater Image Restoration as An All-… |

## 争议预判清单（仅列可疑点，不是答案）

下列条目由启发式标记筛出，提示容易在四类标签之间摇摆；**标注时仍须独立判定，本清单不预设标签**。

| claim_id | 触发标记 | 可疑点 |
|---|---|---|
| exp:ledger:aioir_001:01 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:02 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:03 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:04 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:05 | table_or_figure_reference, near_verbatim | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:06 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:07 | near_verbatim, ledger_fragment | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。；疑似台账残片、表格转写或截断句；检查证据是否给出完整、可判定的事实。 |
| exp:ledger:aioir_001:08 | table_or_figure_reference, near_verbatim | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:09 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:10 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:11 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_001:12 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:01 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:02 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:05 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:06 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:07 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:08 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:09 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:10 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:11 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_002:12 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_003:01 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_003:02 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_003:03 | table_or_figure_reference, near_verbatim | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_003:09 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_003:11 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_003:12 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:01 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:02 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:03 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:04 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:09 | footnote_ref, near_verbatim, ledger_fragment | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。；疑似台账残片、表格转写或截断句；检查证据是否给出完整、可判定的事实。 |
| exp:ledger:aioir_004:10 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:11 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_004:12 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:02 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:06 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:07 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:08 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:09 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:10 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:ledger:aioir_005:12 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:offline:aioir_001:02 | hedge_prefix, footnote_ref, near_verbatim | claim 带弱化前缀（“The cited evidence indicates that …”）；按 claim 实际断言内容衡量，不因前缀自动降级。；含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:offline:aioir_001:03 | hedge_prefix, near_verbatim | claim 带弱化前缀（“The cited evidence indicates that …”）；按 claim 实际断言内容衡量，不因前缀自动降级。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:offline:aioir_002:02 | hedge_prefix, footnote_ref, near_verbatim | claim 带弱化前缀（“The cited evidence indicates that …”）；按 claim 实际断言内容衡量，不因前缀自动降级。；含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| exp:offline:aioir_002:08 | hedge_prefix, footnote_ref, near_verbatim | claim 带弱化前缀（“The cited evidence indicates that …”）；按 claim 实际断言内容衡量，不因前缀自动降级。；含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_001:02 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_001:03 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_001:05 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_002:01 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_002:02 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_002:03 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_002:04 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_002:06 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_002:07 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_003:03 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_003:04 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_003:05 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_003:06 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_003:07 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_004:01 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_004:02 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_004:03 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_004:04 | footnote_ref, near_verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_004:05 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_004:07 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_004:08 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |
| x2:report:aioir_005:02 | footnote_ref | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| x2:report:aioir_005:03 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_005:04 | table_or_figure_reference | 复述表格/图编号或表内数值；核对表内数字、行列设定与 claim 是否一致。 |
| x2:report:aioir_005:08 | near_verbatim | claim 与证据高度重合；逐字核对被改写的实体、数值与比较对象。 |

## 标注完成后如何复核

1. 在 `annotation_sheet.csv` 的空 `label` 列回填四类之一；`notes` 仅在非 supported 时写明具体差距（缺数值/缺条件/实体不符/范围不符/证据残缺）。
2. 校验：每条 `claim_id` 有且仅有一个标签；取值必须在四类之内；无空项、无重复 id。
3. 抽查 10% 条目二次判定，记录前后不一致项；partial/unsupported/unclear 条目必须能在 `source_excerpt` 中指出具体差距位置。
4. 复核完成后再进入主流程：跑 A V2（`strict-a-v2`）与 B baseline，按 `README.md` 的评分计划汇总；本阶段不调用判官、不提交结果。
