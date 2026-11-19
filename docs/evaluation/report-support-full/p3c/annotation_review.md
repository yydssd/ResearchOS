# P3c 标注复核表（展示层清洗版）

> 由 `scripts/build_annotation_views.py` 从冻结版 `annotation_pack.json` 离线生成。
> claim / evidence 为清洗后展示文本；原文保留在 `annotation_pack_clean.json` 的
> `claim_text_original` / `original_evidence_text` 字段。
> 标签取值：`supported` / `partial` / `unsupported` / `unclear`。

## aioir_001（5）

### report:aioir_001:01

- claim: Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline.
- evidence: Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline.
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation
- label:
- reason:

### report:aioir_001:02

- claim: Compared with MEASNet, the model improves average PSNR by 0.30 dB while reducing parameters by 24.1%, highlighting superior efficiency and performance.
- evidence: Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance.
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration
- label:
- reason:

### report:aioir_001:03

- claim: The reported trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.
- evidence: This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration
- label:
- reason:

### report:aioir_001:04

- claim: For frames per second, AnyIR records 1.97 FPS and PromptIR 1.34 FPS, a nearly 50% advantage for AnyIR.
- evidence: In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%.
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation
- label:
- reason:

### report:aioir_001:05

- claim: For denoising at varying noise levels, AnyIR reduces inference time from 41-42 seconds to 30 seconds, which represents over a 25% improvement.
- evidence: For denoising tasks with varying noise levels (σ=15, 25, 50), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement.
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation
- label:
- reason:

## aioir_002（7）

### report:aioir_002:01

- claim: The proposed ADSM reports a 0.37 dB gain relative to DehazeFormer on the RESIDE-6K dataset.
- evidence: Specifically, our proposed ADSM shows a performance gain of 0.37 dB over DehazeFormer [7] on RESIDE-6K dataset.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

### report:aioir_002:02

- claim: The proposed approach obtains a 1.13 dB improvement over WeatherDiff when tested on the Raindrop-A dataset.
- evidence: Our approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

### report:aioir_002:03

- claim: The authors evaluate quantitative PSNR and SSIM results in Tables 1, 2, and 3 on Test1 for fog plus rain removal, Snow100K-L for snow removal, and RainDrop for raindrop removal.
- evidence: We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow removal) and RainDrop (rain drop removal) test datasets, respectively.
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions
- label:
- reason:

### report:aioir_002:04

- claim: Inference time in the table is measured by feeding a 256 × 256 image through each model during the inference stage.
- evidence: The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions
- label:
- reason:

### report:aioir_002:05

- claim: The method outperforms competing approaches on UIF and UIQI scores across five benchmark datasets: U45, EUVP-330, SQUID-16, Challenge-60, and UCCS.
- evidence: 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS).
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:

### report:aioir_002:06

- claim: The proposed method produces more visually pleasing raindrop removal results than the other evaluated methods.
- evidence: Our proposed approach achieves the more visual pleasing raindrop removal results over the other evaluated methods.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

### report:aioir_002:07

- claim: Latent prompt generators allow the model to focus on the targeted restoration task without extra image pairs or prompts, simplifying comprehensive weather degradation removal.
- evidence: Our proposed latent prompt generators enables our model to focus on the targeted restoration task without relying on extra image pairs [16] or prompts [20], thereby simplifying comprehensive weather degradation removal.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

## aioir_003（7）

### report:aioir_003:01

- claim: The comparison with MoCE-IR shows a 1.60 dB average PSNR improvement, which is presented as superior cross-degradation generalization.
- evidence: Compared with MoCE-IR, our method improves the average PSNR by 1.60 dB, highlighting its superior cross-degradation generalization capability.
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration
- label:
- reason:

### report:aioir_003:02

- claim: In extensive qualitative and quantitative evaluations, UniUIR outperforms state-of-the-art underwater image restoration methods.
- evidence: ❑Compared to state-of-the-art underwater image restoration methods, UniUIR achieves superior results in extensive qualitative and quantitative evaluations.
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:

### report:aioir_003:03

- claim: An adaptive degradation-aware self-prompting model achieves all-in-one weather-degraded image restoration by using latent prompts for degradation type, degradation property, and image caption.
- evidence: We achieve all-in-one weather-degraded image restoration via an adaptive degradation-aware self-prompting model, which is prompted by the latent prompts of degradation type, degradation property and image caption.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

### report:aioir_003:04

- claim: Relative to MoCE-IR, average PSNR gains are 0.22, 0.36, and 1.01 dB on the 3-, 5-, and 11-degradation test sets, respectively.
- evidence: This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration
- label:
- reason:

### report:aioir_003:05

- claim: When the decoder’s CSA+SSA is replaced by ASSSA and ASCSA, PSNR rises by 0.51 dB and 1.17 dB, respectively, supporting the adaptive selection mechanism’s effectiveness.
- evidence: Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism.
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration
- label:
- reason:

### report:aioir_003:06

- claim: The method reports higher UIF and UIQI scores than competing approaches on five benchmark datasets: U45, EUVP-330, SQUID-16, Challenge-60, and UCCS.
- evidence: 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS).
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:

### report:aioir_003:07

- claim: PSNR rises from 29.6924 dB without prompts to 30.0593 dB with three prompts, and adding more prompts produces only marginal gains.
- evidence: The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains.
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration
- label:
- reason:

## aioir_004（8）

### report:aioir_004:01

- claim: Compared with VDN, the algorithm attains a 0.44 dB gain on SIDD and a 0.50 dB gain on DND.
- evidence: Specifically, when compared to the recent best method VDN [118], our algorithm demonstrates a performance gain of 0.44 dB on SIDD and 0.50 dB on DND.
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement
- label:
- reason:

### report:aioir_004:02

- claim: Against CBDNet, the approach improves by 8.94 dB on SIDD and 1.82 dB on DND.
- evidence: For instance, our method achieves 8.94 dB improvement over CBDNet [39] on the SIDD dataset and 1.82 dB on DND.
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement
- label:
- reason:

### report:aioir_004:03

- claim: MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek.
- evidence: Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset.
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement
- label:
- reason:

### report:aioir_004:04

- claim: Compared with LP-KPN, the method yields performance gains of 0.45 dB, 0.74 dB, and 0.22 dB at scaling factors ×2, ×3, and ×4.
- evidence: Particularly, compared to LP-KPN [14], our method provides performance gains of 0.45 dB, 0.74 dB, and 0.22 dB for scaling factors ×2, ×3 and ×4, respectively.
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement
- label:
- reason:

### report:aioir_004:05

- claim: PSNR and SSIM results are tabulated in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and RainDrop (rain drop removal), respectively.
- evidence: We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow removal) and RainDrop (rain drop removal) test datasets, respectively.
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions
- label:
- reason:

### report:aioir_004:06

- claim: AnyIR reaches 1.97 FPS, while PromptIR reaches 1.34 FPS, a nearly 50% advantage for AnyIR.
- evidence: In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%.
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation
- label:
- reason:

### report:aioir_004:07

- claim: For inference on 256 × 256 images, the table reports the feed-forward time for each model.
- evidence: The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions
- label:
- reason:

### report:aioir_004:08

- claim: For denoising at noise levels σ=15, 25, and 50, AnyIR reduces inference time from 41-42 seconds to 30 seconds, exceeding a 25% improvement.
- evidence: For denoising tasks with varying noise levels (σ=15, 25, 50), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement.
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation
- label:
- reason:

## aioir_005（8）

### report:aioir_005:01

- claim: Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB.
- evidence: However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB.
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:

### report:aioir_005:02

- claim: Compared with the recent state-of-the-art DRSformer, the proposed ADSM reports a 0.06 dB PSNR gain.
- evidence: As illustrated, our proposed ADSM advances the recent state-of-the-art DRSformer [56] by 0.06 dB in PSNR.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

### report:aioir_005:03

- claim: Quantitative PSNR and SSIM results appear in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and RainDrop (rain drop removal), respectively.
- evidence: We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow removal) and RainDrop (rain drop removal) test datasets, respectively.
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions
- label:
- reason:

### report:aioir_005:04

- claim: Inference time in the table measures how long each model takes to process a 256 × 256 image during the inference stage.
- evidence: The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions
- label:
- reason:

### report:aioir_005:05

- claim: Across five benchmarks (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS), the method records higher UIF and UIQI scores than competing approaches.
- evidence: 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS).
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:

### report:aioir_005:06

- claim: For rain-by-raindrop removal, the proposed approach produces visually more pleasing results than the other evaluated methods.
- evidence: Our proposed approach achieves the more visual pleasing rain-by-raindrop removal results over the other evaluated methods.
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model
- label:
- reason:

### report:aioir_005:07

- claim: A module gathers degradation prior information in spatial and frequency domains and adaptively chooses task-specific prompts according to image content to improve restoration accuracy.
- evidence: This module extracts degradation prior information in both spatial and frequency domains, and adaptively selects the most appropriate task-specific prompts based on image content, thereby improving the accuracy of image restoration.
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:

### report:aioir_005:08

- claim: The Spatial-Frequency Prior Generator (SFPG) extracts a compact prior Z from Xlq and Xgt, then injects it into MMoE-UIR to help restore lost details.
- evidence: To achieve this, we use a Spatial-Frequency Prior Generator (SFPG) to extract a compact prior Z from Xlq and Xgt, injecting it into MMoE-UIR to provide correct information for restoring the lost details.
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner
- label:
- reason:
