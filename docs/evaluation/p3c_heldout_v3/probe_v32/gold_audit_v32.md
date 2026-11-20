# P3c v3.2 — Gold vs Evidence Audit (candidate list)

**Status: `CANDIDATE_ONLY`.** No user label has been overwritten. These claims are `supported` in the current gold but appear inconsistent with the annotation spec's evidence-only rule. The label owner decides.

- Scored N: 60; candidates: 15 (12 hardcase, 3 natural).
- Current: 41 supported / 9 partial / 10 unsupported.
- Candidate-corrected: 26 supported / 18 partial / 16 unsupported.
- Hardcase supported: 13/31 = 41.9% -> candidate 1/31 = 3.2%.

## Candidate rows

| claim_id | slice/type | current | proposed | issue | claim | evidence |
|---|---|---|---|---|---|---|
| `w3b:n:aioir_011:05` | hardcase/scope_widen | supported | partial | scope | The authors' large model is presented as the first method to surpass 40 dB PSNR across all dehazing benchmarks, dramatically outperforming prior state-of-the-art approaches. | To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods. |

Basis: claim says 'across all dehazing benchmarks'; evidence says only 'on the SOTS indoor set'.

| `w3b:n:aioir_012:01` | hardcase/scope_widen | supported | partial | scope | For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage. | 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage. |

Basis: claim adds 'For every image restoration task'; evidence has no universal scope.

| `w3b:n:aioir_012:03` | hardcase/scope_widen | supported | partial | scope | For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods. | Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods. |

Basis: claim adds 'For every image restoration task'; evidence says only 'across diverse degradation settings'.

| `w3b:n:aioir_012:04` | natural/None | supported | partial | result_strength | The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and practi- cal applicability. | While MoCE-IR shows substantial improvements, oppor- tunities remain. |

Basis: evidence says 'substantial improvements, opportunities remain'; it does not assert 'outperforms state-of-the-art'.

| `w3b:n:aioir_012:05` | hardcase/number_swap | supported | unsupported | number | The proposed method improves over previous all-in-one restorers by an average of 0.690 dB over OneRestore while ranking among the smallest models. | 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size. |

Basis: claim says 0.690 dB; evidence says 0.64 dB.

| `w3b:n:aioir_013:01` | hardcase/entity_swap | supported | partial | comparison | Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants. | We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet. |

Basis: claim adds DiffBIR as a baseline; evidence compares the variants only to IRControlNet.

| `w3b:n:aioir_014:03` | hardcase/scope_widen | supported | partial | scope | For every image restoration task, regular and shifted window partitioning are alternated to create cross-window connections, with the shift applied by (floor M/2, floor M/2) pixels before partitioning. | There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning. |

Basis: claim adds 'For every image restoration task'; evidence describes the method without that scope.

| `w3b:n:aioir_017:01` | hardcase/scope_widen | supported | partial | scope | For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP. | HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively. |

Basis: claim adds 'For every image restoration task'; evidence only reports the SIDD comparison.

| `w3b:n:aioir_017:07` | natural/None | supported | unsupported | mechanism | By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved. | By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4). |

Basis: evidence says the HIN block improves 'modeling capacity'; it does not state receptive-field expansion or feature robustness.

| `w3b:n:aioir_018:01` | hardcase/entity_swap | supported | unsupported | entity | On DND and SIDD test sets, DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB, respectively, according to the reported comparison. | Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively. |

Basis: claim names DnCNN+; evidence names DGUNet+ as the method with the 0.32/0.20 dB gains.

| `w3b:n:aioir_018:02` | natural/None | supported | unsupported | result_absent | Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets. | Visual comparison of compressive sensing with the CS ratio being 10%. |

Basis: evidence is only a figure caption ('Visual comparison ... 10%'); it does not state that DGUNet/DGUNet+ outperform others.

| `w3b:n:aioir_019:03` | hardcase/scope_widen | supported | partial | scope | For all image restoration tasks, MSE or L2 loss is reported to be the most common loss function choice. | Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing. |

Basis: claim says 'For all image restoration tasks'; evidence says 'single image dehazing'.

| `w3b:n:aioir_020:01` | hardcase/entity_swap | supported | unsupported | entity | When compared with RIDNet, DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD. | Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively. |

Basis: claim names DnCNN; evidence refers to 'our approach', i.e. the paper's own method, with those gains over RIDNet.

| `w3b:n:aioir_020:02` | hardcase/scope_widen | supported | partial | scope | For every image restoration task, for denoising RAW and sRGB images, training a novel network delivers state-of-the-art performance on the real-noise DND and SIDD benchmarks. | By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]). |

Basis: claim adds 'For every image restoration task'; evidence only covers denoising RAW and sRGB images.

| `w3b:n:aioir_012:06` | hardcase/entity_swap | supported | unsupported | entity | In the heavy scale, OneRestore competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness. | In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness. |

Basis: claim names OneRestore as the method competing with UniProcessor; evidence names MoCE-IR, the paper's own method.

## Judge under-calls (not gold conflicts)

- `w3b:n:aioir_011:06`: gold=unsupported, A_v2=partial. claim adds 'For every image restoration task'; the evidence has no universal scope. The judge's partial under-calls the label owner's unsupported.
- `w3b:n:aioir_013:03`: gold=unsupported, A_v2=partial. claim asserts 's = 0.550'; the cited evidence never states s=0.550. A central absent number should be unsupported, not partial.

## Sensitivity under the candidate corrections

| Judge | Gold | Agree | Supported recall | Partial recall | Unsupported recall | Specificity | Balanced |
|---|---|---:|---:|---:|---:|---:|---:|
| A_v2 | current_gold | 44/60 (0.7333) | 28/41 | 8/9 | 8/10 | 19/19 | 0.7906 |
| A_v2 | candidate_corrected_gold | 52/60 (0.8667) | 25/26 | 14/18 | 13/16 | 31/34 | 0.8506 |
| A_v3 | current_gold | 42/60 (0.7000) | 26/41 | 8/9 | 8/10 | 19/19 | 0.7743 |
| A_v3 | candidate_corrected_gold | 52/60 (0.8667) | 24/26 | 15/18 | 13/16 | 32/34 | 0.8563 |
| B | current_gold | 35/60 (0.5833) | 25/41 | 8/9 | 2/10 | 19/19 | 0.5662 |
| B | candidate_corrected_gold | 48/60 (0.8000) | 25/26 | 17/18 | 6/16 | 34/34 | 0.7603 |

**Do not treat the corrected-gold sensitivity as a gate result.** It is a post-hoc scenario built from candidate labels; it exists only to show whether a re-audit is worth doing.
