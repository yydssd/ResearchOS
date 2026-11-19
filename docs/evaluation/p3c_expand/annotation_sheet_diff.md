# P3c 扩样标注表 · 差异子集（40 条）

非逐字相同的 40 条（ledger 1 ｜ offline 4 ｜ report 35）　｜　标签：`supported` ｜ `partial` ｜ `unsupported` ｜ `unclear`

## exp:ledger:aioir_003:10

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The encoder learns robust representations with implicit degradation awareness, while the decoder adaptively selects informative features to suppress degradation interference and improve restoration quality.

**Evidence**

> Larger windows capture global struc- ture and improve performance, but too large loses fine details.

- **label**:"unsupport"
- **notes**:"讲的完全不是一个东西"

## exp:offline:aioir_001:02

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The cited evidence indicates that compared with MEASNet [26], the proposed model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance.

**Evidence**

> Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance.

- **label**:"support"
- **notes**:

## exp:offline:aioir_001:03

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The cited evidence indicates that this comes with average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

**Evidence**

> This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

- **label**:"partial"
- **notes**:"'trade-off'is important" 

## exp:offline:aioir_002:02

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The cited evidence indicates that the proposed approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset.

**Evidence**

> Our approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset.

- **label**:"support"
- **notes**:

## exp:offline:aioir_002:08

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The cited evidence indicates that our proposed latent prompt generators enables the proposed model to focus on the targeted restoration task without relying on extra image pairs [16] or prompts [20], thereby simplifying comprehensive weather degradation removal.

**Evidence**

> Our proposed latent prompt generators enables our model to focus on the targeted restoration task without relying on extra image pairs [16] or prompts [20], thereby simplifying comprehensive weather degradation removal.

- **label**:"support"
- **notes**:

## x2:report:aioir_001:01

- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline.

**Evidence**

> Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline.

- **label**:"support"
- **notes**:

## x2:report:aioir_001:02

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> Compared with MEASNet, the model improves average PSNR by 0.30 dB while reducing parameters by 24.1%, highlighting superior efficiency and performance.

**Evidence**

> Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance.

- **label**:"support"
- **notes**:

## x2:report:aioir_001:03

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The reported trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

**Evidence**

> This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

- **label**:"support"
- **notes**:

## x2:report:aioir_001:04

- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> For frames per second, AnyIR records 1.97 FPS and PromptIR 1.34 FPS, a nearly 50% advantage for AnyIR.

**Evidence**

> In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%.

- **label**:"support"
- **notes**:

## x2:report:aioir_001:05

- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> For denoising at varying noise levels, AnyIR reduces inference time from 41-42 seconds to 30 seconds, which represents over a 25% improvement.

**Evidence**

> For denoising tasks with varying noise levels (σ=15\sigma=15, 25, 50), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement.

- **label**:"support"
- **notes**:"σ

## x2:report:aioir_002:01

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The proposed ADSM reports a 0.37 dB gain relative to DehazeFormer on the RESIDE-6K dataset.

**Evidence**

> Specifically, our proposed ADSM shows a performance gain of 0.37 dB over DehazeFormer [7] on RESIDE-6K dataset.

- **label**:"support"
- **notes**:

## x2:report:aioir_002:02

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The proposed approach obtains a 1.13 dB improvement over WeatherDiff when tested on the Raindrop-A dataset.

**Evidence**

> Our approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset.

- **label**:"support"
- **notes**:

## x2:report:aioir_002:03

- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> The authors evaluate quantitative PSNR and SSIM results in Tables 1, 2, and 3 on Test1 for fog plus rain removal, Snow100K-L for snow removal, and RainDrop for raindrop removal.

**Evidence**

> We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, re- spectively.

- **label**:"suppport"
- **notes**:

## x2:report:aioir_002:04

- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> Inference time in the table is measured by feeding a 256 × 256 image through each model during the inference stage.

**Evidence**

> The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.

- **label**:"support"
- **notes**:

## x2:report:aioir_002:05

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> The method outperforms competing approaches on UIF and UIQI scores across five benchmark datasets: U45, EUVP-330, SQUID-16, Challenge-60, and UCCS.

**Evidence**

> 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge- 60, and UCCS).

- **label**:"support"
- **notes**:

## x2:report:aioir_002:06

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The proposed method produces more visually pleasing raindrop removal results than the other evaluated methods.

**Evidence**

> Our proposed approach achieves the more visual pleasing raindrop removal results over the other evaluated methods.

- **label**:"support"
- **notes**:

## x2:report:aioir_002:07

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> Latent prompt generators allow the model to focus on the targeted restoration task without extra image pairs or prompts, simplifying comprehensive weather degradation removal.

**Evidence**

> Our proposed latent prompt generators enables our model to focus on the targeted restoration task without relying on extra image pairs [16] or prompts [20], thereby simplifying comprehensive weather degradation removal.

- **label**:"support"
- **notes**:

## x2:report:aioir_003:01

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The comparison with MoCE-IR shows a 1.60 dB average PSNR improvement, which is presented as superior cross-degradation generalization.

**Evidence**

> Compared with MoCE-IR, our method improves the average PSNR by 1.60 dB, highlighting its superior cross-degradation generalization capability.

- **label**:"support"
- **notes**:

## x2:report:aioir_003:02

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> In extensive qualitative and quantitative evaluations, UniUIR outperforms state-of-the-art underwater image restoration methods.

**Evidence**

> ❑Compared to state-of-the-art underwater image restoration methods, UniUIR achieves superior results in extensive qualitative and quantitative evaluations.

- **label**:"support"
- **notes**:

## x2:report:aioir_003:03

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> An adaptive degradation-aware self-prompting model achieves all-in-one weather-degraded image restoration by using latent prompts for degradation type, degradation property, and image caption.

**Evidence**

> We achieve all-in-one weather-degraded image restoration via an adaptive degradation-aware self-prompting model, which is prompted by the latent prompts of degradation type, degradation property and image caption.

- **label**:"support"
- **notes**:

## x2:report:aioir_003:04

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> Relative to MoCE-IR, average PSNR gains are 0.22, 0.36, and 1.01 dB on the 3-, 5-, and 11-degradation test sets, respectively.

**Evidence**

> This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

- **label**:"partial"
- **notes**:"'trade-off'"

## x2:report:aioir_003:05

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> When the decoder’s CSA+SSA is replaced by ASSSA and ASCSA, PSNR rises by 0.51 dB and 1.17 dB, respectively, supporting the adaptive selection mechanism’s effectiveness.

**Evidence**

> Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism.

- **label**:"support"
- **notes**:

## x2:report:aioir_003:06

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> The method reports higher UIF and UIQI scores than competing approaches on five benchmark datasets: U45, EUVP-330, SQUID-16, Challenge-60, and UCCS.

**Evidence**

> 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge- 60, and UCCS).

- **label**:"support"
- **notes**:

## x2:report:aioir_003:07

- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> PSNR rises from 29.6924 dB without prompts to 30.0593 dB with three prompts, and adding more prompts produces only marginal gains.

**Evidence**

> The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:01

- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> Compared with VDN, the algorithm attains a 0.44 dB gain on SIDD and a 0.50 dB gain on DND.

**Evidence**

> Speciﬁcally, when compared to the recent best method VDN [118], our algorithm demonstrates a performance gain of 0.44 dB on SIDD and 0.50 dB on DND.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:02

- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> Against CBDNet, the approach improves by 8.94 dB on SIDD and 1.82 dB on DND.

**Evidence**

> For instance, our method achieves 8.94 dB improvement over CBDNet [39] on the SIDD dataset and 1.82 dB on DND.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:03

- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek.

**Evidence**

> Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:04

- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> Compared with LP-KPN, the method yields performance gains of 0.45 dB, 0.74 dB, and 0.22 dB at scaling factors ×2, ×3, and ×4.

**Evidence**

> Particularly, compared to LP-KPN [14], our method provides performance gains of 0.45 dB, 0.74 dB, and 0.22 dB for scaling factors ×2, ×3 and ×4, respectively.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:05

- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> PSNR and SSIM results are tabulated in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and RainDrop (rain drop removal), respectively.

**Evidence**

> We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, respectively.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:06

- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> AnyIR reaches 1.97 FPS, while PromptIR reaches 1.34 FPS, a nearly 50% advantage for AnyIR.

**Evidence**

> In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%.

- **label**:""support
- **notes**:

## x2:report:aioir_004:07

- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> For inference on 256 × 256 images, the table reports the feed-forward time for each model.

**Evidence**

> The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.

- **label**:"support"
- **notes**:

## x2:report:aioir_004:08

- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> For denoising at noise levels σ=15, 25, and 50, AnyIR reduces inference time from 41-42 seconds to 30 seconds, exceeding a 25% improvement.

**Evidence**

> For denoising tasks with varying noise levels (σ=15\sigma=15, 2525, 5050), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement.

- **label**:"support"
- **notes**:"(σ=15\sigma=15, 2525, 5050)生成问题"

## x2:report:aioir_005:01

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB.

**Evidence**

> However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB.

- **label**:"support"
- **notes**:

## x2:report:aioir_005:02

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> Compared with the recent state-of-the-art DRSformer, the proposed ADSM reports a 0.06 dB PSNR gain.

**Evidence**

> As illustrated, our proposed ADSM advances the recent state-of-the-art DRSformer [56] by 0.06 dB in PSNR.

- **label**:"support"
- **notes**:

## x2:report:aioir_005:03

- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> Quantitative PSNR and SSIM results appear in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and RainDrop (rain drop removal), respectively.

**Evidence**

> We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, re- spectively.

- **label**:"support"
- **notes**:

## x2:report:aioir_005:04

- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> Inference time in the table measures how long each model takes to process a 256 × 256 image during the inference stage.

**Evidence**

> The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.

- **label**:"support"
- **notes**:

## x2:report:aioir_005:05

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> Across five benchmarks (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS), the method records higher UIF and UIQI scores than competing approaches.

**Evidence**

> 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge- 60, and UCCS).

- **label**:"support"
- **notes**:

## x2:report:aioir_005:06

- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> For rain-by-raindrop removal, the proposed approach produces visually more pleasing results than the other evaluated methods.

**Evidence**

> Our proposed approach achieves the more visual pleasing rain-by-raindrop removal results over the other evaluated methods.

- **label**:"support"
- **notes**:

## x2:report:aioir_005:07

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> A module gathers degradation prior information in spatial and frequency domains and adaptively chooses task-specific prompts according to image content to improve restoration accuracy.

**Evidence**

> This module extracts degradation prior information in both spatial and frequency domains, and adaptively selects the most appropriate task-specific prompts based on image content, thereby improving the accuracy of image restoration.

- **label**:"support"
- **notes**:

## x2:report:aioir_005:08

- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> The Spatial-Frequency Prior Generator (SFPG) extracts a compact prior Z from Xlq and Xgt, then injects it into MMoE-UIR to help restore lost details.

**Evidence**

> To achieve this, we use a Spatial- Frequency Prior Generator (SFPG) to extract a compact prior Z from Xlq and Xgt, injecting it into MMoE-UIR to provide correct information for restoring the lost details.

- **label**:"support"
- **notes**:
