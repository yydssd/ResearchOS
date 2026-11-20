# P3c Held-out v2 标注复核表（report-level，盲标）

> 本包由 `scripts/p3c_heldout_v2_build.py` 离线生成，**不含任何既有判官/人工标签**。
> 标签取值：`supported` / `partial` / `unsupported` / `unclear`（仅为口径定义，表内未预填）。

## 标签定义（四类边界）

- **`supported`**：所引证据直接蕴含 claim 原文，包括关键数值、条件与比较对象。
- **`partial`**：证据只支持 claim 的一部分、较弱版本，或 claim 追加了一个未被证据覆盖的条件/限定/比较。
- **`unsupported`**：证据与 claim 矛盾、无关，或未提供 claim 所断言的事实。
- **`unclear`**：证据本身含糊、残缺、截断或无法读懂；证据清楚而结论不认同，不应使用本类。

## 四条易错类型

**限定语（qualifier / condition / comparison）**：数据集、噪声等级、比较对象、时间范围等条件若未被证据覆盖，整体不能判 supported；只覆盖主干事实记 partial。
**脚注与引用编号**：`[n]` 是出处指针，不等于事实支持；核对编号指向的方法/数据集与 claim 是否一致，编号转写错误按 partial/unsupported 处理。
**跨设定泛化**：证据来自某一数据集/设定，claim 把结论推广到其他数据集、任务或方法族；范围扩大而证据未覆盖时记 partial 或 unsupported。
**近逐字**：claim 几乎照抄证据时，仍要逐字核对被改动的实体、数值、单位与比较对象；近逐字不自动等于 supported。

## 逐条快速预览

### aioir_006（24）

| claim_id | mode | claim | source |
|---|---|---|---|
| ho2:aioir_006:15 | extractive | This is achieved via pixel-wise aggregation of cross- channel context using 1×1 convoluti… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:10 | extractive | Transformers have shown state-of- the-art performance on natural language tasks [10,19,49… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:19 | extractive | Since training on large patches comes at the cost of longer time, we reduce the batch siz… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:09 | extractive | Extensive experiments on 16 benchmark datasets demonstrate that Restormer achieves the st… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:21 | extractive | On indi- vidual datasets, the gain can be as large as 2.06 dB, e.g., Rain100L. | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:17 | extractive | Furthermore, we provide extensive ablations to show the effectiveness of architectural de… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:08 | extractive | PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al. | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:11 | extractive | Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant pe… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:07 | extractive | Similarly, skip connection based approaches have been shown to be effective for restorati… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:06 | extractive | Notably, on the SIDD dataset our Restormer obtains PSNR gains of 0.3 dB and 0.25 dB over… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:25 | extractive | To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convo… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:23 | extractive | These design choices yield quality improvements as we shall see in the experiment section… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:16 | extractive | 6 (bottom row) shows that our Restormer gener- ates clean image without compromising ﬁne… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:12 | extractive | It uses two 1×1 convolutions, one to expand the feature channels (usually by factor γ=4)… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:05 | extractive | FLOPs Params PSNR Network Component (B) (M) σ=15 σ=25 σ=50 Baseline (a) UNet with Resbloc… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:24 | extractive | The concatenation operation is followed by a 1×1 convolution to reduce channels (by half)… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:01 | extractive | Com- pared to the Transformer model Uformer [80], our method provides a substantial gain… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:03 | extractive | On Urban dataset [29] for noise level 50, Restormer yields 0.41 dB gain over CNN- based D… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:13 | extractive | In progressive learning [28], we reduce batch size (as patch size increases) to have simi… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:20 | extractive | Since the proposed GDFN performs more operations as compared to the regu- lar FN [17], we… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:18 | extractive | We train models with AdamW optimizer (β1=0.9, β2=0.999, weight decay 1e−4) and L1 loss fo… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:02 | extractive | Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset [29],… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:04 | extractive | To reduce the com- putational loads, these methods either apply SA on small spatial windo… | Restormer: Efficient Transformer for Hi… |
| ho2:aioir_006:22 | extractive | It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context… | Restormer: Efficient Transformer for Hi… |

### aioir_007（21）

| claim_id | mode | claim | source |
|---|---|---|---|
| ho2:aioir_007:20 | extractive | We report the performance of PSNR on the whole test image and show the zoomed region only… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:19 | extractive | As shown in Fig- ure 8(b), we ﬁrst add an additional attention module into the ﬁrst LeWin… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:06 | extractive | Our Uformer-B achieves 39.89 dB on PSNR, surpassing all the other methods by at least 0.1… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:04 | extractive | Recent state-of-the-art meth- ods [9, 44, 71, 73, 74] are mostly ConvNets-based, which ac… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:03 | extractive | Also, on the SPAD dataset [58] for deraining, it obtains 47.84 dB on PSNR, an improvement… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:13 | extractive | We observe that the vanilla ViT structure gets an unsatisfactory result compared with UNe… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:12 | extractive | It signiﬁcantly reduces the computational complexity on high resolution feature map while… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:14 | extractive | This layer reduces half of the feature channels and doubles the size of the feature maps. | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:10 | extractive | For a fair com- parison, we increase the channels in Uformer-S from 32 to 44 in variants… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:25 | extractive | These results show that our multi-scale restoration modulator truly helps to recover rest… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:15 | extractive | We also compare the results of Uformer-B with/without the modulator on SIDD and SPAD, and… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:21 | extractive | Ex- tensive experiments demonstrate that Uformer achieves state- of-the art performance o… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:05 | extractive | We observe that Uformer-T achieves 39.66 dB and outperforms UNet- T by 0.04 dB with fewer… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:18 | extractive | • Extensive experiments show that Uformer establishes new state-of-the-arts on various da… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:08 | extractive | Our Uformer outperforms other methods by at least 0.23 dB and 0.36 dB on RealBlur-R and R… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:11 | extractive | We adopt the commonly-used PSNR and SSIM [61] metrics to evaluate the restoration perfor-… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:24 | extractive | GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:07 | extractive | Uformer-S achieves 39.77 dB and outperforms UNet-S by 0.12 dB with fewer parameters and a… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:02 | extractive | Uformer also shows the potential on the defocus deblurring task [3] and outperforms the p… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:01 | extractive | For de- noising, Uformer outperforms the previous state-of-the- art method (NBNet [9]) by… | Uformer: A General U-Shaped Transformer… |
| ho2:aioir_007:09 | extractive | Following the ofﬁcial patch segmen- tation algorithm [3] of DPD, we crop the training and… | Uformer: A General U-Shaped Transformer… |

### aioir_008（19）

| claim_id | mode | claim | source |
|---|---|---|---|
| ho2:aioir_008:05 | extractive | It shows that our PromptIR achieves 8.13 dB improvement over AirNet [29], and 0.44 dB gai… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:03 | extractive | For the challenging noise level of σ = 50 on Urban100 [22], our PromptIR obtains 0.51 dB… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:22 | extractive | We show that it is important the prompt block is only used on the decoder side. | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:17 | extractive | We demonstrated the utility of prompt block for all-in-one image restoration by integrati… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:04 | extractive | Starting from the high-resolution input, the goal of the encoder is to progressively redu… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:15 | extractive | Compared to the AirNet [29] algorithm, the proposed method yields 2.13 dB PSNR improvemen… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:02 | extractive | Specifically, the proposed PromptIR significantly advances state-of-the-art by providing… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:07 | extractive | To achieve this channel-wise attention calculation, the Q and K projections are reshaped… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:11 | extractive | This is to show that content-adaptive prompting via prompt block is also useful for singl… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:01 | extractive | When averaged across different restoration tasks, our algorithm yields 0.86 dB performanc… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:23 | extractive | 3.1.2 Prompt Interaction Module (PIM) The primary goal of PIM is to enable interaction be… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:09 | extractive | Deep learning-based methods have significantly improved image restora- tion performance,… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:19 | extractive | Specifically, SwinIR [35] uses windowed self-attention blocks along with convolutional la… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:13 | extractive | 4 show that PromptIR effectively removes haze from the input images, and generates cleane… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:16 | extractive | When averaged across different tasks, our PromptIR provides a significant gain of 0.86 dB… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:18 | extractive | • Our comprehensive experiments demonstrate the dynamic adaptation behavior of PromptIR b… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:06 | extractive | Model PSNR Airnet [29] 31.42 PromptIR (Ours) 31.65 Performance on spatially variant degra… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:21 | extractive | Interestingly, a model trained on the combination of rainy and noisy images achieves good… | PromptIR: Prompting for All-in-One Blin… |
| ho2:aioir_008:24 | extractive | Further, it demonstrates that generating dynamic prompts conditioned on input content via… | PromptIR: Prompting for All-in-One Blin… |

### aioir_009（17）

| claim_id | mode | claim | source |
|---|---|---|---|
| ho2:aioir_009:09 | extractive | As for the applications, the hidden dimension of the baseline’s first skip connection is… | Simple Baselines for Image Restoration |
| ho2:aioir_009:18 | extractive | Ioffe, S., Szegedy, C.: Batch normalization: Accelerating deep network training by reduci… | Simple Baselines for Image Restoration |
| ho2:aioir_009:06 | extractive | The details of these components are shown in Fig 4 3.4 Activation The activation function… | Simple Baselines for Image Restoration |
| ho2:aioir_009:02 | extractive | In PSNR, LN brings 0.46 dB and 3.39 dB on SIDD and GoPro respectively. | Simple Baselines for Image Restoration |
| ho2:aioir_009:03 | extractive | Instead, the PSNR boosts 0.11 dB and 0.50 dB in SIDD and GoPro respectively. | Simple Baselines for Image Restoration |
| ho2:aioir_009:07 | extractive | The performance stays comparable on SIDD (from 39.73 dB to 39.71 dB) which is consistent… | Simple Baselines for Image Restoration |
| ho2:aioir_009:08 | extractive | Moreover, we achieve SOTA result (40.15 dB) on the online benchmark, exceed previous top-… | Simple Baselines for Image Restoration |
| ho2:aioir_009:13 | extractive | [39] reduces the memory and time complexity of self-attention[34] by channelwise attentio… | Simple Baselines for Image Restoration |
| ho2:aioir_009:23 | extractive | As an alternative, we reduce the learning rate (lr) by a factor of 10 to make the model t… | Simple Baselines for Image Restoration |
| ho2:aioir_009:17 | extractive | Differently, [7,25] adopt the single-stage design and achieve competitive results, but th… | Simple Baselines for Image Restoration |
| ho2:aioir_009:05 | extractive | The larger learning rate brings sig- nificant performance gain: +0.44 dB (39.29 dB to 39.… | Simple Baselines for Image Restoration |
| ho2:aioir_009:10 | extractive | In addition, this work has the potential to influence fu- ture computer vision model desi… | Simple Baselines for Image Restoration |
| ho2:aioir_009:04 | extractive | We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total… | Simple Baselines for Image Restoration |
| ho2:aioir_009:25 | extractive | From the plain block, we add/replace components of SOTA meth- ods and verify how much per… | Simple Baselines for Image Restoration |
| ho2:aioir_009:01 | extractive | 33.69 dB PSNR on GoPro (for image deblurring), exceeding the pre- vious SOTA 0.38 dB with… | Simple Baselines for Image Restoration |
| ho2:aioir_009:12 | extractive | Nonlinear Activation Free Network 7 replace ReLU with GELU in the plain block, because it… | Simple Baselines for Image Restoration |
| ho2:aioir_009:15 | extractive | To the best of our knowledge, it is the first computer vision model achieves SOTA perform… | Simple Baselines for Image Restoration |

### aioir_010（20）

| claim_id | mode | claim | source |
|---|---|---|---|
| ho2:aioir_010:08 | extractive | However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS. | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:23 | extractive | In addition, these CNN-based methods show limitations in capturing long-range dependencie… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:09 | extractive | In recent years, Transformer and its variants have been applied in many computer vision t… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:01 | extractive | Method Ilu = I Ilu = I./L Ilu = I ⊙¯L +Flu PSNR 28.86 28.97 29.26 29.84 SSIM 0.868 0.868… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:06 | extractive | When we respectively apply ORF and IG-MSA, baseline-1 achieves 1.45 and 2.39 dB improveme… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:21 | extractive | They overlook the esti- mation error on the illumination map, i.e., ˆL in Eq. | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:03 | extractive | When compared with the recent best method SNR-Net, our method achieves 0.55, 1.32, 1.53,… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:20 | extractive | Comprehensive quantitative and qualitative experiments demonstrate that our Retinexformer… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:11 | extractive | Our Retinexformer significantly outperforms state-of- the-art Retinex-based deep learning… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:16 | extractive | Yet, Retinexformer only requires 1.4% and 6.2% Params, 0.2% and 10.9% FLOPS of IPT and Re… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:12 | extractive | We set ¯L as a three-channel RGB tensor instead of a single-channel one like [15, 18] to… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:17 | extractive | We adopt the peak signal-to-noise ratio (PSNR) and structural similarity (SSIM) [51] as t… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:19 | extractive | In ad- dition, these CNN-based methods also show limitations in capturing long-range depe… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:13 | extractive | The training objective is to minimize the mean absolute error (MAE) between the enhanced… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:25 | extractive | Especially on SID [9], SDSD [48]-indoor, and LOL-v2 [59]-synthetic, the improvements are… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:04 | extractive | Our Retinexformer achieves the high- est result on average, 66.1 AP, which is 0.5 AP high… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:15 | extractive | Illumination-Guided Transformer Previous deep learning methods mainly rely on CNNs, showi… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:02 | extractive | Method Baseline-2 G-MSA W-MSA IG-MSA PSNR 27.92 28.43 28.65 29.84 SSIM 0.857 0.841 0.845… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:05 | extractive | After using Flu to direct R, the model continues to achieve an improvement of 0.58 dB in… | Retinexformer: One-stage Retinex-based… |
| ho2:aioir_010:24 | extractive | It aims to improve the poor visibility and low contrast of low-light images and restore t… | Retinexformer: One-stage Retinex-based… |

## 争议预判清单（仅列可疑点，不是答案）

下列条目由确定性风险标记筛出，提示容易在四类标签之间摇摆；**标注时仍须独立判定，本清单不预设标签**。

| claim_id | 触发标记 | 可疑点 |
|---|---|---|
| ho2:aioir_007:20 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。；证据句未能在源 chunk 中定位，上下文前后句缺失；先核对证据文本本身是否完整可读。 |
| ho2:aioir_006:15 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:19 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:05 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:08 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:10 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:19 | trade-off, verbatim | 代价/折中表述；核对 claim 是否把退化或代价写成纯收益。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:09 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:09 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:18 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:06 | footnote, table, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；复述表/图编号或表内数值；核对行列设定、数字与 claim 是否一致。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:21 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:17 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:06 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:23 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:02 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:03 | footnote, qualifier, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:04 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:22 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:03 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:17 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:04 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:13 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:15 | footnote, qualifier, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:12 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:08 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:02 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:14 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:07 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:10 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:11 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:03 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:09 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:07 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:06 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:07 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:25 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:11 | footnote, qualifier, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:01 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:06 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:01 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:08 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:13 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:23 | qualifier, verbatim | 前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:23 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:25 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:23 | table | 复述表/图编号或表内数值；核对行列设定、数字与 claim 是否一致。 |
| ho2:aioir_007:15 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:16 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:21 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:12 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:05 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:24 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:03 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:21 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:05 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:20 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:18 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:08 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:01 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:03 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:11 | footnote | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| ho2:aioir_009:17 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:16 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:19 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:05 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:12 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:11 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:13 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:17 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:20 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:19 | qualifier, verbatim | 前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:13 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:10 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:18 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:16 | footnote, qualifier, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:13 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:25 | footnote | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。 |
| ho2:aioir_008:18 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:02 | footnote, qualifier, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；前句含条件设定词（步数/配置/精度/划分/噪声/设定）；核对限定范围是否被证据覆盖。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:04 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:06 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:21 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:04 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:24 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:04 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_008:24 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:07 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:15 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:02 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_006:22 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:02 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:25 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:05 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:01 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_007:09 | footnote, verbatim | 含脚注/引用编号 [n]；核对编号指向的方法、数据集与 claim 是否一致，编号本身不算支持。；近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:01 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_010:24 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:12 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |
| ho2:aioir_009:15 | verbatim | 近逐字条目；仍须逐字核对被改动的实体、数值、单位与比较对象。 |

## 标注完成后如何复核

1. 在 `annotation_sheet.csv` 的空 `label` 列回填四类之一；`notes` 仅在非 supported 时写明具体差距（缺数值/缺条件/实体不符/范围不符/证据残缺）。
2. 校验：每条 `claim_id` 有且仅有一个标签；取值必须在四类之内；无空项、无重复 id。
3. 抽查 10% 条目二次判定，记录前后不一致项；partial/unsupported/unclear 条目必须能在 `source_excerpt` 中指出具体差距位置。
4. 盲重复行用于一致性复检：同一条目的两次判定应一致。复核完成后再进入主流程；本阶段不调用判官、不提交结果。
