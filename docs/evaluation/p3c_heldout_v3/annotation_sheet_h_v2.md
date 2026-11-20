# P3c v3 修订版：32 条新 hard case 标注表

> 这 32 条是新增的文本 hard case。28 条 natural 已复用你第一遍的标签，不需要重标。
> 只按 claim 与所引 evidence 判断，不使用论文常识补全。
> 标签：`supported` / `partial` / `unsupported` / `unclear`。

## w3b:n:aioir_011:08

- source: Vision Transformers for Single Image Dehazing
- claim: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 42 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.
- evidence: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.

- context: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods. We also collect a large-scale realistic remote sensing dehazing dataset for evaluating the method’s capability to remove highly non-homogeneous haze.

label:

notes:

---

## w3b:n:aioir_012:05

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.690 dB over OneRe- store [17], while being among the smallest models in size.
- evidence: 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.

- context: As shown in Tab. 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size. This further validates our effectiveness with adaptive model- ing capacity based on input complexity.

label:

notes:

---

## w3b:n:aioir_015:09

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.6 dB on FiveK [8]).
- evidence: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]).

- context: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]). resolution, dehazing, low-light enhancement, and so on. Given the increased availability of curated large-scale train- ing datasets, recent high-performing approaches [15, 17, 20, 22, 50, 52, 60, 61, 110, 111, 125] based on highly de- signed convolutional neural network (CNN) have demon- strated state-of-the-art (SOTA) performance on many tasks.

label:

notes:

---

## w3b:n:aioir_016:07

- source: Multi-Stage Progressive Image Restoration
- claim: A similar trend is observed for setting 2, where our gains over SRN [71] are 0.710 dB and 0.38 dB on RealBlur-R and RealBlur-J, respectively.
- evidence: A similar trend is observed for setting 2, where our gains over SRN [71] are 0.66 dB and 0.38 dB on RealBlur-R and RealBlur-J, respectively.

- context: For setting 1, our MPRNet obtains performance gains of 0.29 dB on the RealBlur-R subset and 0.28 dB on the RealBlur-J subset over the DMPHN algorithm [88]. A similar trend is observed for setting 2, where our gains over SRN [71] are 0.66 dB and 0.38 dB on RealBlur-R and RealBlur-J, respectively. Figure 6 shows some deblurred images by the evaluated approaches.

label:

notes:

---

## w3b:n:aioir_017:09

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: Surprisingly, using only 8.0% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.
- evidence: Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.

- context: The results are shown in Table 1 and Table 4. Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.

label:

notes:

---

## w3b:n:aioir_018:03

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: Specifically, our DGUNet+ outperforms MPRNet with 0.370 dB and 0.20 dB on DND and SIDD test sets, respectively.
- evidence: Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively.

- context: Method SIDD [2] DND [52] PSNR↑ SSIM↑ PSNR↑ SSIM↑ DnCNN [91] 23.66 0.583 32.43 0.790 MLP [8] 24.71 0.641 34.23 0.833 BM3D [12] 25.65 0.685 34.51 0.851 CBDNet [24] 30.78 0.801 38.06 0.942 RIDNet [3] 38.71 0.951 39.26 0.953 AINDNet [33] 38.95 0.952 39.37 0.951 VDN [75] 39.28 0.956 39.38 0.952 SADNet [10] 39.46 0.957 39.59 0.952 DANet+ [76] 39.47 0.957 39.58 0.955 MIRNet [78] 39.72 0.959 39.88 0.956 CycleISP [77] 39.52 0.957 39.56 0.956 DeamNet [53] 39.43 0.956 39.70 0.953 MPRNet [79] 39.71 0.958 39.80 0.954 DGUNet (Ours) 39.88 0.959 40.04 0.956 DGUNet+ (Ours) 39.91 0.960 40.12 0.957 can see that our method achieves the best performance on both SIDD and DND test sets. Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively. The visual comparison is presented in Fig.

label:

notes:

---

## w3b:n:aioir_019:03

- source: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- claim: The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art single image dehazing methods by a very large margin both quantitatively and quali- tatively, boosting the best published PSNR metric from 30.23 dB to 38 dB on the SOTS indoor test dataset.
- evidence: The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art single image dehazing methods by a very large margin both quantitatively and quali- tatively, boosting the best published PSNR metric from 30.23 dB to 36.39 dB on the SOTS indoor test dataset.

- context: This structure can also retain the information of shallow lay- ers and pass it into deep layers. The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art single image dehazing methods by a very large margin both quantitatively and quali- tatively, boosting the best published PSNR metric from 30.23 dB to 36.39 dB on the SOTS indoor test dataset. Code has been made available at GitHub.

label:

notes:

---

## w3b:n:aioir_020:05

- source: CycleISP: Real Image Restoration via Improved Data Synthesis
- claim: Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.860 dB on DND and SIDD datasets, respectively.
- evidence: Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.

- context: Overall, the proposed model performs favorably against the state-of- the-art. Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively. Fig.

label:

notes:

---

## w3b:n:aioir_012:06

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: In the heavy scale, OneRestore competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
- evidence: In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.

- context: In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness. All-in-One: Five Degradations.

label:

notes:

---

## w3b:n:aioir_015:10

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: On GoPro, our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- evidence: Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.

- context: 5. Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets. Fig.

label:

notes:

---

## w3b:n:aioir_016:08

- source: Multi-Stage Progressive Image Restoration
- claim: On DND, [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8 21.7 23.0 5.6 11.3 20.1 Time (s) 0.21 0.57 1.07 0.34 0.04 0.08 0.18 be prohibitively high.
- evidence: [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8 21.7 23.0 5.6 11.3 20.1 Time (s) 0.21 0.57 1.07 0.34 0.04 0.08 0.18 be prohibitively high.

- context: Method DeblurGAN-v2 SRN DMPHN Suin MPRNet (ours) [43] [71] [88] et al. [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8 21.7 23.0 5.6 11.3 20.1 Time (s) 0.21 0.57 1.07 0.34 0.04 0.08 0.18 be prohibitively high. As such, it is of great interest to de- velop resource-efﬁcient image restoration models.

label:

notes:

---

## w3b:n:aioir_017:10

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: On SIDD, hIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.
- evidence: HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.

- context: PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of the models with/without HIN on SIDD [1] dataset for denoising. HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively. It indicates HIN’s ef- fectiveness is robust to image restoration tasks and model size.

label:

notes:

---

## w3b:n:aioir_018:04

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: On DND, for instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.
- evidence: For instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.

- context: One can see that our DGUNet and DGUNet+ have obvious advan- tages over either classic methods [59, 83] and recent top- performing methods [41, 86, 97], and the margin becomes more obvious at low CS ratios. For instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%. An interesting finding is that DGUNet performs better than DGUNet+ in some cases.

label:

notes:

---

## w3b:n:aioir_020:06

- source: CycleISP: Real Image Restoration via Improved Data Synthesis
- claim: On SOTS indoor, our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15].
- evidence: Our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15].

- context: The trend is similar for the SIDD dataset, as shown in Table 2. Our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15]. A visual comparison of our result against the state-of- 6.

label:

notes:

---

## w3b:n:aioir_012:07

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: On GoPro, in the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].
- evidence: In the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].

- context: 1 show that our proposed model, MoCE-IR, consistently outperforms pre- vious works, both in light and heavy model scales. In the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].

label:

notes:

---

## w3b:n:aioir_015:11

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: On GoPro, the av- erage PSNR gain of our model over the previous best model HINet [16] is 0.24 dB.
- evidence: The av- erage PSNR gain of our model over the previous best model HINet [16] is 0.24 dB.

- context: As may be seen, our model im- proved over the SOTA performances on all datasets. The av- erage PSNR gain of our model over the previous best model HINet [16] is 0.24 dB. We demonstrate some challenging examples in Fig.

label:

notes:

---

## w3b:n:aioir_017:11

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of MPRNets with/without HIN on SIDD [1] dataset for denoising.
- evidence: PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of the models with/without HIN on SIDD [1] dataset for denoising.

- context: SIDD [1] Method HIN? PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of the models with/without HIN on SIDD [1] dataset for denoising. HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.

label:

notes:

---

## w3b:n:aioir_018:05

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: On DND, specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets.
- evidence: Specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets.

- context: 2, presenting that our DGUNet and DGUNet+ outperform other methods on these two test sets. Specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets. Table 2.

label:

notes:

---

## w3b:n:aioir_012:08

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: Our framework outperforms previous methods on the lightest model scale, with an average PSNR improvement of 4.8 dB over AirNet [24].
- evidence: Our framework outperforms previous methods on the lightest model scale, with an average PSNR improvement of 4.31 dB over AirNet [24].

- context: 2, our approach excels by learning specialized experts with input-adaptive complexity and maximizing synergies across degradations. Our framework outperforms previous methods on the lightest model scale, with an average PSNR improvement of 4.31 dB over AirNet [24]. Even compared to larger networks, our lightest model surpasses the VLM-based InstructIR [9] by 6.

label:

notes:

---

## w3b:n:aioir_015:12

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: On denoising, for example, MAXIM-3S has only 21% FLOPs and 72% parameters of MIRNet [110]; on deblurring, our MAXIM-3S model requires only 25% of the number of pa- rameters of the previous best model HINet [16], and merely 19% of the number of parameters of the Transformer model IPT [15].
- evidence: On denoising, for example, MAXIM-3S has only 21% FLOPs and 70% parameters of MIRNet [110]; on deblurring, our MAXIM-3S model requires only 25% of the number of pa- rameters of the previous best model HINet [16], and merely 19% of the number of parameters of the Transformer model IPT [15].

- context: On denoising, for example, MAXIM-3S has only 21% FLOPs and 70% parameters of MIRNet [110]; on deblurring, our MAXIM-3S model requires only 25% of the number of pa- rameters of the previous best model HINet [16], and merely 19% of the number of parameters of the Transformer model IPT [15]. It is also worth noting that unlike IPT, our model requires no large-scale pre-training to obtain leading per- formance, making it attractive for low-level tasks where datasets are often at limited scale.

label:

notes:

---

## w3b:n:aioir_017:12

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: HIN brings 0.140 dB and 0.06 dB boost in PSNR on PRMID and CycleISP respectively.
- evidence: HIN brings 0.09 dB and 0.06 dB boost in PSNR on PRMID and CycleISP respectively.

- context: Adam optimizer, cosine annealing strategy [27] and ﬂip/rotation as data augmentation are adopted in both cases. HIN brings 0.09 dB and 0.06 dB boost in PSNR on PRMID and CycleISP respectively. Since SIDD [1] and GoPro [31]/REDS [30] are different image restoration task datasets, it demonstrates that HIN is effective in different image restoration tasks.

label:

notes:

---

## w3b:n:aioir_018:06

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: Concretely, there are 2.4 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain100L, Rain100H, and average of these five test sets, respectively.
- evidence: Concretely, there are 1.85 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain100L, Rain100H, and average of these five test sets, respectively.

- context: One can see that our DGUNet and DGUNet+ can outper- form other methods on all test sets. Concretely, there are 1.85 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain100L, Rain100H, and average of these five test sets, respectively. The visual comparison is presented in Fig.

label:

notes:

---

## w3b:n:aioir_017:13

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: Our NAFNet achieves 0.3 dB absolute improvement in PSNR over the previous best method MPRNet [56].
- evidence: Our HINet achieves 0.3 dB absolute improvement in PSNR over the previous best method MPRNet [56].

- context: Our HINet achieves 0.3 dB absolute improvement in PSNR over the previous best method MPRNet [56]. Dataset Method PSNR MACs(G) Time(ms) speedup SIDD [1] MPRNet [56] 39.71 573.50 100% 78.8 1× HINet 0.5× 39.82 42.88 7.5% 11.6 6.8× HINet 39.99 170.71 29.8% 27.0 2.9× REDS [30] MPRNet [56] 28.81 760.11 100% 90.1 1× HINet 28.83 170.71 22.5% 27.0 3.3× GoPro [31] MPRNet [56] 32.66 760.11 100% 90.1 1× HINet 32.77 170.71 22.5% 27.0 3.3× Rain13k MPRNet [56] 32.73 141.28 100% 37.4 1× HINet 33.03 170.71 120.8% 27.0 1.4× Table 4: Comparing the PSNR and MACs of MPRNet [56] and ours.

label:

notes:

---

## w3b:n:aioir_017:14

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: On SIDD, our HINet achieves 0.11 dB absolute improvement in PSNR over the previous best method MPRNet [56].
- evidence: Our HINet achieves 0.11 dB absolute improvement in PSNR over the previous best method MPRNet [56].

- context: Best and second best scores are highlighted and underlined. Our HINet achieves 0.11 dB absolute improvement in PSNR over the previous best method MPRNet [56]. our models on 256 × 256 patches with a batch size of 64 for 4 × 105 iterations. We apply ﬂip and rotation as data augmentation.

label:

notes:

---

## w3b:n:aioir_017:15

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: For example, with the help of HIN, DMPHN [57] increased 0.470 dB in PSNR on GoPro [31] dataset.
- evidence: For example, with the help of HIN, DMPHN [57] increased 0.42 dB in PSNR on GoPro [31] dataset.

- context: In addition, we apply HIN to various models and various datasets, the results demon- strate the generalization ability of HIN. For example, with the help of HIN, DMPHN [57] increased 0.42 dB in PSNR on GoPro [31] dataset. Our contributions can be summarized as follows: • We carefully integrate Instance Normalization as building blocks and proposed a Half Instance Normal- ization Block.

label:

notes:

---

## w3b:n:aioir_011:09

- source: Vision Transformers for Single Image Dehazing
- claim: On DND, to the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.
- evidence: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.

- context: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods. We also collect a large-scale realistic remote sensing dehazing dataset for evaluating the method’s capability to remove highly non-homogeneous haze.

label:

notes:

---

## w3b:n:aioir_012:09

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: 3, OneRestore outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.
- evidence: 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.

- context: As shown in Tab. 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size. This further validates our effectiveness with adaptive model- ing capacity based on input complexity.

label:

notes:

---

## w3b:n:aioir_012:10

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 34 dB with 98% fewer parameters, validating our efficiency and effectiveness.
- evidence: In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.

- context: In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness. All-in-One: Five Degradations.

label:

notes:

---

## w3b:n:aioir_012:11

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: In the light category, OneRestore achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].
- evidence: In the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].

- context: 1 show that our proposed model, MoCE-IR, consistently outperforms pre- vious works, both in light and heavy model scales. In the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].

label:

notes:

---

## w3b:n:aioir_012:12

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: Our framework outperforms previous methods on the lightest model scale, with an average PSNR improvement of 4.31 dB over MoCE-IR [24].
- evidence: Our framework outperforms previous methods on the lightest model scale, with an average PSNR improvement of 4.31 dB over AirNet [24].

- context: 2, our approach excels by learning specialized experts with input-adaptive complexity and maximizing synergies across degradations. Our framework outperforms previous methods on the lightest model scale, with an average PSNR improvement of 4.31 dB over AirNet [24]. Even compared to larger networks, our lightest model surpasses the VLM-based InstructIR [9] by 6.

label:

notes:

---

## w3b:n:aioir_015:13

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: Our proposed MIRNet model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]).
- evidence: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]).

- context: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]). resolution, dehazing, low-light enhancement, and so on. Given the increased availability of curated large-scale train- ing datasets, recent high-performing approaches [15, 17, 20, 22, 50, 52, 60, 61, 110, 111, 125] based on highly de- signed convolutional neural network (CNN) have demon- strated state-of-the-art (SOTA) performance on many tasks.

label:

notes:

---
