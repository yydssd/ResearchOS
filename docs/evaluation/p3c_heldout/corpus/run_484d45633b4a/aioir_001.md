# Research Report

## Question

Can unified all-in-one image restoration models reduce parameters or FLOPs while keeping PSNR competitive?

## Summary

This report states 12 eligible claim(s) selected from a claim ledger of 217 claim(s); 205 non-report claim(s) remain in the ledger and are not treated as report statements.

## Findings

1. Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline. _(evidence e_d75f42cb7819; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

2. Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance. _(evidence e_9019659f92e7; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

3. This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively. _(evidence e_b66f2837a022; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

4. The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage. _(evidence e_74f05b929921; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

5. For denoising tasks with varying noise levels (σ=15\sigma=15, 2525, 5050), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement. _(evidence e_1063033a8e1f; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

6. The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains. _(evidence e_6536fcac6908; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

7. Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism. _(evidence e_67730bdf88a0; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

8. The encoder gradually reduces spatial resolution and expands channel capacity, yielding a compact latent representation Fe4 ∈R8C× H 8 × W 8 . _(evidence e_d1d999880bce; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

9. In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%. _(evidence e_6a7b88c70204; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

10. We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, re- spectively. _(evidence e_ba7362287ea2; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

11. These maps show that α\alpha, β\beta, and γ\gamma consistently focus on various aspects of the degraded regions, each specializing in different levels or types of degradation. _(evidence e_db758a9c98b9; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

12. This distinction separates SASFormer from the above approaches, which primarily improve degrada- tion or task adaptivity without explicitly modeling the different functional requirements of encoding and decoding stages. _(evidence e_905257c9b7cc; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

## Coverage Gaps

- Table fragments, figure captions and truncated sentences stay in the ledger; they are not report claims.
- 1/3 critical fact(s) are not covered by a selected report claim: TransWeather achieves significant improvements across multiple test datasets over all-in-one and task-specific methods.
- This report is not a citation-support judgment; `report_citation_support` remains NOT_MEASURED until calibrated.
