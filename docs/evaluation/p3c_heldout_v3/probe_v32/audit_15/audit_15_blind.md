# P3c v3.2 — 15 条 blind audit input

只读本节列出的 15 条，逐条判 `supported` / `partial` / `unsupported`。
判定只看 `claim_text` 与 `evidence_text`（`source_excerpt` 是前句+当前句+后句窗口，可用于核对工作点、对比对象与脚注）。

- 不得使用论文常识、外部知识、领域先验补全 evidence 没有写的事实。
- `claim_text` / `evidence_text` / `source_excerpt` 一律原样引用，不得改写、不得翻译。
- `unclear` 只在证据本身残缺/截断到无法核对时使用；证据清楚但不认同结论时不得用它兜底。
- 判定顺序（annotation_spec_v2 §1.5）：实体/主题是否匹配（不匹配→unsupported）→ 证据是否可读（不可读→unclear）→ 条件/权衡/失效是否被覆盖（未覆盖→partial）→ 全部命中→supported。
- 全称量词（all / every / any / always）在 claim 中出现而 evidence 没有同 scope 的全称 → 属于 claim 追加未被证据覆盖的范围 → `partial`。
- claim 中出现的具体数值（dB、%、超参、operating point）若 evidence 与 excerpt 都没有，且无法从证据唯一对应 → 主干数值缺失 → `unsupported`。
- 方法名/实体被替换（claim 写 A，evidence 写 B）→ 主干实体错位 → `unsupported`。
- evidence 只是图注/表注「展示了什么」，而 claim 断言「更好/超过/有增益」→ 结果不在 evidence → `unsupported`。

## 1. `w3b:n:aioir_020:01`

source_title: CycleISP: Real Image Restoration via Improved Data Synthesis

claim_text:
```text
When compared with RIDNet, DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD.
```

evidence_text:
```text
Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.
```

source_excerpt:
```text
...e sRGB domain. We compare the denoising results of different methods on sRGB images from the DND and SIDD datasets. Table 3 and 4 show the scores of image quality metrics. Overall, the proposed model performs favorably against the state-of- the-art. Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively. Fig. 6 and 7 illustrate the sRGB denoising results on DND and SIDD, respectively.
```

## 2. `w3b:n:aioir_012:06`

source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

claim_text:
```text
In the heavy scale, OneRestore competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
```

evidence_text:
```text
In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
```

source_excerpt:
```text
In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness. All-in-One: Five Degradations. Based upon [24, 66], we expand the three-degradation setting to include deblurring and low-light image enhancement, further validating our method’s effectiveness. As shown in Tab. 2, our approach excels by learning specialized experts with input-adaptive complexity and maximizing synergies across degradations. Our fr...
```

## 3. `w3b:n:aioir_013:01`

source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

claim_text:
```text
Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants.
```

evidence_text:
```text
We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.
```

source_excerpt:
```text
...scale and shift transformation. Both γ and β are pro- duced by zero-conv, thus they are initialized to zero at the beginning of training. Figure 11. Architectures of our IRControlNet and two model variants. Table 9 presents the quantitative results. We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet. Variant 5 applies more control on the pretrained model, which enhances the fidelity but damages generation quality. As for Variant 6, it utilizes SFT layer to modulate the skipped features. As SFT layer brings more precise control, which also improves the fidelity. In conclusion, both Variant 5,6 trade the quality for fidelity. IRControlNet achiev...
```

## 4. `w3b:n:aioir_018:02`

source_title: Deep Generalized Unfolding Networks for Image Restoration

claim_text:
```text
Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets.
```

evidence_text:
```text
Visual comparison of compressive sensing with the CS ratio being 10%.
```

source_excerpt:
```text
Visual comparison of compressive sensing with the CS ratio being 10%. Our method can produce results with higher quality. Table 5. Ablation study of the number of stages and number of feature fusion scales in our method on Rain100H test set. Stages 9 7 5 3 Scales 3 3 2 1 3 3 PSNR 31.27 31.06 30.87 30.68 30.43 29.67 Table 6. Ablation study of different components in our method. Mode DGUNet+ w/o FGDM w/o SP w/o ISFF P...
```

## 5. `w3b:n:aioir_012:01`

source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

claim_text:
```text
For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage.
```

evidence_text:
```text
5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage.
```

source_excerpt:
```text
...xity Bias (ours) E1 30.45 30.21 29.73 24.65 Noise E4 33.92 33.93 33.93 34.00 of higher capacity experts to escalate uncontrollably, thus excluding them from the gating mechanism. Impact of Complexity-aware Routing. Building on the findings from Tab. 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage. As shown in Tab. 5b, our MoCE-IR framework achieves superior performance by preferentially routing to lower-complexity experts, activating higher-complexity ex- perts only when their added capacity provides clear ben- efits. This efficient model utilization not only boosts im- age restoration performance, consistently surpassing related adaptive r...
```

## 6. `w3b:n:aioir_020:02`

source_title: CycleISP: Real Image Restoration via Improved Data Synthesis

claim_text:
```text
For every image restoration task, for denoising RAW and sRGB images, training a novel network delivers state-of-the-art performance on the real-noise DND and SIDD benchmarks.
```

evidence_text:
```text
By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]).
```

source_excerpt:
```text
By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]). Further- more, we demonstrate that the CycleISP model can be ap- plied to the color matching problem in stereoscopic cinema. Our future work includes exploring and extending the Cy- cleISP model for other low-level vision problems such as super-resolution and deblurring. Acknowledgments. Ming-Hsuan Yang is supported by the NSF CAREER Grant 149783....
```

## 7. `w3b:n:aioir_011:05`

source_title: Vision Transformers for Single Image Dehazing

claim_text:
```text
The authors' large model is presented as the first method to surpass 40 dB PSNR across all dehazing benchmarks, dramatically outperforming prior state-of-the-art approaches.
```

evidence_text:
```text
To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.
```

source_excerpt:
```text
To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods. We also collect a large-scale realistic remote sensing dehazing dataset for evaluating the method’s capability to remove highly non-homogeneous haze. We share our code and dataset at https://github.com/IDKiro/DehazeFormer. Index Terms—Image Processing, Image Dehazing, Deep Learn- ing, Vision Transformer. I. INTRODUCTION H AZE is a common atmospher...
```

## 8. `w3b:n:aioir_019:03`

source_title: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing

claim_text:
```text
For all image restoration tasks, MSE or L2 loss is reported to be the most common loss function choice.
```

evidence_text:
```text
Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing.
```

source_excerpt:
```text
...anism. From this, we can retain the low-level in- formation and pass it into deep layers, we let FFA-Net pay more attention to effective information such as thick haze region, high-frequency texture and color ﬁdelity because of the weight mechanism. Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing. However (Lim et al.
```

## 9. `w3b:n:aioir_012:03`

source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

claim_text:
```text
For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods.
```

evidence_text:
```text
Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.
```

source_excerpt:
```text
...with suitable resources, MoCE-IR overcomes limitations of prior methods. Its built- in bias toward simpler paths enhances task-discriminative learning, enabling swift inference by bypassing irrelevant experts without sacrificing restoration quality. Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods. While MoCE-IR shows substantial improvements, oppor- tunities remain. The current image-level routing imposes scalability constraints.
```

## 10. `w3b:n:aioir_012:04`

source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

claim_text:
```text
The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and practi- cal applicability.
```

evidence_text:
```text
While MoCE-IR shows substantial improvements, oppor- tunities remain.
```

source_excerpt:
```text
... across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods. While MoCE-IR shows substantial improvements, oppor- tunities remain. The current image-level routing imposes scalability constraints.
```

## 11. `w3b:n:aioir_012:05`

source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

claim_text:
```text
The proposed method improves over previous all-in-one restorers by an average of 0.690 dB over OneRestore while ranking among the smallest models.
```

evidence_text:
```text
3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.
```

source_excerpt:
```text
...xtend the previous AIO settings by including rain, haze, snow, and low illumination as individual degradation types, along with various composite degradation scenarios, result- ing in a total of eleven distinct restoration settings. As shown in Tab. 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size. This further validates our effectiveness with adaptive model- ing capacity based on input complexity. Visual Results. We show visual results obtained under the three degradation settings in Fig. 3. In certain demand- ing hazy scenarios, both AirNet [24] and PromptIR [36] reveal constraints in completely eradicating haziness, re- sulting in noticea...
```

## 12. `w3b:n:aioir_014:03`

source_title: SwinIR: Image Restoration Using Swin Transformer

claim_text:
```text
For every image restoration task, regular and shifted window partitioning are alternated to create cross-window connections, with the shift applied by (floor M/2, floor M/2) pixels before partitioning.
```

evidence_text:
```text
There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning.
```

source_excerpt:
```text
...d MLP, and the residual connection is employed for both modules. The whole process is formulated as X = MSA(LN(X)) + X, X = MLP(LN(X)) + X. (12) However, when the partition is ﬁxed for different lay- ers, there is no connection across local windows. There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning. 4. Experiments 4.1. Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively. One exception is that the win- dow size is set to 7 for JPEG compres...
```

## 13. `w3b:n:aioir_017:07`

source_title: HINet: Half Instance Normalization Network for Image Restoration

claim_text:
```text
By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.
```

evidence_text:
```text
By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4).
```

source_excerpt:
```text
...t in both training and inference. Further, IN re-calibrates the mean and variance of features without the inﬂuence of batch di- mension, which can keep more scale information than BN. We use IN to build Half Instance Normalization Block (HIN block). By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4). Moreover, the extra parameters and computational cost introduced by IN can be ignored. As shown in Figure 3 a. HIN block ﬁrstly takes the input features Fin ∈RCin×H×W and generates intermediate fea- tures Fmid ∈RCout×H×W with 3 × 3 convolution, where Cin/Cout is the number of input/output channels for HIN block. Then, the features Fmid are divided...
```

## 14. `w3b:n:aioir_018:01`

source_title: Deep Generalized Unfolding Networks for Image Restoration

claim_text:
```text
On DND and SIDD test sets, DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB, respectively, according to the reported comparison.
```

evidence_text:
```text
Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively.
```

source_excerpt:
```text
...7 39.56 0.956 DeamNet [53] 39.43 0.956 39.70 0.953 MPRNet [79] 39.71 0.958 39.80 0.954 DGUNet (Ours) 39.88 0.959 40.04 0.956 DGUNet+ (Ours) 39.91 0.960 40.12 0.957 can see that our method achieves the best performance on both SIDD and DND test sets. Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively. The visual comparison is presented in Fig. 6, including two samples from DND (the first row) and SIDD (the second row) test sets. Clearly, our method has good robustness to both high-intensity and low- intensity noise to recover the actual texture and structures, e.g., the pattern of wood and the edge of letters. 4.5.
```

## 15. `w3b:n:aioir_017:01`

source_title: HINet: Half Instance Normalization Network for Image Restoration

claim_text:
```text
For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP.
```

evidence_text:
```text
HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.
```

source_excerpt:
```text
...icates HIN’s effectiveness is robust to datasets and models. SIDD [1] Method HIN? PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of the models with/without HIN on SIDD [1] dataset for denoising. HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively. It indicates HIN’s ef- fectiveness is robust to image restoration tasks and model size. Table 5: To demonstrate the effectiveness of HIN, we con- duct experiments on various datasets and models. 4 × 105 iterations. For CycleISP, we set the initial learn- ing rate to 2 × 10−4 with a batch size of 16 for 3 × 105 iterations.
```
