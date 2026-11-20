# Research Report

## Question

Can unified all-in-one image restoration models reduce parameters or FLOPs while keeping PSNR competitive?

## Summary

This report states 12 eligible claim(s) selected from a claim ledger of 217 claim(s); 205 non-report claim(s) remain in the ledger and are not treated as report statements.

## Findings

1. Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline. _(evidence e_937356264064; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

2. Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance. _(evidence e_6773ac70ef00; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

3. The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage. _(evidence e_7fff3eb24087; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

4. The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains. _(evidence e_1e074d6d857d; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

5. Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism. _(evidence e_186120a16f0e; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

6. For denoising tasks with varying noise levels (σ=15\sigma=15, 2525, 5050), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement. _(evidence e_8a55bac9a3c1; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

7. The encoder gradually reduces spatial resolution and expands channel capacity, yielding a compact latent representation Fe4 ∈R8C× H 8 × W 8 . _(evidence e_971012b84e51; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

8. In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%. _(evidence e_6f21c671df79; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

9. This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively. _(evidence e_db3a523eae38; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

10. We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow re- moval) and RainDrop (rain drop removal) test datasets, re- spectively. _(evidence e_b08df8f32043; source TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions)_

11. 12, demonstrate that training AnyIR with this revised set of samples, even when using only 90% of the original total training samples, yields significant performance improvements. _(evidence e_ae91b420aefe; source Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation)_

12. The preceding comparison analyzes SASFormer against general restoration backbones. _(evidence e_8cc82039e1a6; source SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration)_

## Coverage Gaps

- Table fragments, figure captions and truncated sentences stay in the ledger; they are not report claims.
- 1/3 critical fact(s) are not covered by a selected report claim: TransWeather achieves significant improvements across multiple test datasets over all-in-one and task-specific methods.
- This report is not a citation-support judgment; `report_citation_support` remains NOT_MEASURED until calibrated.
