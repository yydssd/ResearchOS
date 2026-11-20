# Research Report

## Question

Can unified all-in-one image restoration models reduce parameters or FLOPs while keeping PSNR competitive?

## Summary

This report states 12 eligible claim(s) selected from a claim ledger of 217 claim(s); 205 non-report claim(s) remain in the ledger and are not treated as report statements.

## Findings

1. Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline. _(evidence e_644f53ec7bc9; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

2. Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance. _(evidence e_c7a5bda03bbe; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

3. The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage. _(evidence e_70fdf66f9605; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

4. In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%. _(evidence e_d8a435e2bebb; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

5. For denoising tasks with varying noise levels (σ=15\sigma=15, 2525, 5050), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement. _(evidence e_8d99431d14de; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

6. We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, re- spectively. _(evidence e_231b022ef904; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

7. The encoder gradually reduces spatial resolution and expands channel capacity, yielding a compact latent representation Fe4 ∈R8C× H 8 × W 8 . _(evidence e_515f3dfb23d7; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

8. Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism. _(evidence e_8f9f4edbbc50; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

9. The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains. _(evidence e_2537fc51215e; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

10. This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively. _(evidence e_7849af6dae9b; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

11. In contrast, our AnyIR validates that a careful balance between network capacity and architectural innovation can achieve SOTA results. _(evidence e_129dd560dc8c; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

12. Stage-wise repre- sentation analysis and ablation studies further support the proposed stage-aware design, while cross-degradation evaluations demonstrate its generalization across diverse degradation scenarios. _(evidence e_232003eb3520; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

## Coverage Gaps

- Table fragments, figure captions and truncated sentences stay in the ledger; they are not report claims.
- 1/3 critical fact(s) are not covered by a selected report claim: TransWeather achieves significant improvements across multiple test datasets over all-in-one and task-specific methods.
- This report is not a citation-support judgment; `report_citation_support` remains NOT_MEASURED until calibrated.
