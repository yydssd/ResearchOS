# P3c Held-out v3 · N 层标注表（60 条）

标签：`supported` ｜ `partial` ｜ `unsupported` ｜ `unclear`

## w3b:n:aioir_011:01

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> Results showing improvement over the DehazeFormer-A baseline are marked red, while degradations are marked blue.

**Evidence**

> We mark the results in red if there is an improvement compared to the baseline (DehazeFormer-A) and in blue if there is a degradation.

<details>
<summary>context</summary>

- context_before: Note that we ﬁnd that the results of ablation studies on different datasets are not always consistent, e.g., RESIDE-6K prefers DehazeFormer with a high attention ratio compared to the RESIDE-Full indoor set.
- context_sentence: We mark the results in red if there is an improvement compared to the baseline (DehazeFormer-A) and in blue if there is a degradation.
- context_after: 1) Normalization layer: We study normalization layers and their placements on the performance, and the results are shown in TABLE VII.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_011:02

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> In certain experimental setups, DehazeFormer-B sometimes exceeds DehazeFormer-M, which the authors read as showing that attention is more critical than convolution.

**Evidence**

> Notably, DehazeFormer-B sometimes outperforms DehazeFormer-M, indicating that the attention mechanism is more critical than convolution in these experimental setups.

<details>
<summary>context</summary>

- context_before: RS- Haze measures the network’s capability to extract semantic features.
- context_sentence: Notably, DehazeFormer-B sometimes outperforms DehazeFormer-M, indicating that the attention mechanism is more critical than convolution in these experimental setups.
- context_after: 1) RESIDE-Full: Training on ITS and testing on SOTS indoor set should be the most widely used experimental setup.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_011:03

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> On the most frequently used SOTS indoor set, the authors' small model is reported to outperform FFA-Net while using only 27% of the parameters and 5% of the computational cost.

**Evidence**

> Speciﬁcally, on the most frequently used SOTS indoor set, our small model outperforms FFA-Net with only 25% #Param and 5% computational cost.

<details>
<summary>context</summary>

- context_before: We train multiple variants of DehazeFormer on various datasets to demonstrate its effective- ness.
- context_sentence: Speciﬁcally, on the most frequently used SOTS indoor set, our small model outperforms FFA-Net with only 25% #Param and 5% computational cost.

</details>

- **label**:"unsupported"
- **notes**:"'25'->'27' is wrong"

## w3b:n:aioir_011:04

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> Testing PSNR and SSIM is done on gamma-corrected RGB images, as the authors note.

**Evidence**

> Note that we compute PSNR and SSIM on the gamma-corrected RGB images when testing.

<details>
<summary>context</summary>

- context_before: It aims to analyze the properties of MS and RGB images for image dehazing.
- context_sentence: Note that we compute PSNR and SSIM on the gamma-corrected RGB images when testing.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_011:05

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> The authors' large model is presented as the first method to surpass 40 dB PSNR across all dehazing benchmarks, dramatically outperforming prior state-of-the-art approaches.

**Evidence**

> To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.

<details>
<summary>context</summary>

- context_sentence: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.
- context_after: We also collect a large-scale realistic remote sensing dehazing dataset for evaluating the method’s capability to remove highly non-homogeneous haze.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_011:06

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> For every image restoration task, according to the authors, their proposed scheme yields a moderate performance gain for the network.

**Evidence**

> Finally, our proposed scheme gives a moderate performance improvement to the network.

<details>
<summary>context</summary>

- context_before: In contrast, cyclic shift without mask also introduces unreasonable interactions between tokens but has a less negative impact.
- context_sentence: Finally, our proposed scheme gives a moderate performance improvement to the network.
- context_after: Considering that it only introduces a negligible additional computational cost on 256 × 256 images, it is worthwhile.

</details>

- **label**:"unsupported"
- **notes**:"the model is used to dehaze(the title),not 'every image restoration task'"

## w3b:n:aioir_011:07

- source_title: Vision Transformers for Single Image Dehazing

**Claim**

> DehazeFormer-B is reported to surpass all baseline methods in terms of PSNR and SSIM.

**Evidence**

> However, our proposed DehazeFormer-B surpasses all baseline methods in terms of PSNR and SSIM.

<details>
<summary>context</summary>

- context_before: The former mainly relies on the large network, and the latter may also beneﬁt from the proposed contrastive loss function.
- context_sentence: However, our proposed DehazeFormer-B surpasses all baseline methods in terms of PSNR and SSIM.
- context_after: Further, the PSNR of DehazeFormer-L exceeds 40 dB.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_012:01

- source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

**Claim**

> For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage.

**Evidence**

> 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage.

<details>
<summary>context</summary>

- context_before: Building on the findings from Tab.
- context_sentence: 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage.
- context_after: As shown in Tab.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_012:02

- source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

**Claim**

> Recent all-in-one restoration models can manage multiple degradation types in one model, avoiding extensive retraining for each new degradation type compared with task-specific approaches.

**Evidence**

> Recent all-in-onerestoration models [9, 12, 13, 24, 27, 36, 49, 66], however, demonstrate the possibility of handling multiple degradation types within a single model, offering more practical solutions compared to traditional task-specific approaches without the extensive re-training need for each new degradation type.

<details>
<summary>context</summary>

- context_before: field, particularly for task-specific image restoration prob- lems [6, 8, 16, 28, 52, 65].
- context_sentence: Recent all-in-onerestoration models [9, 12, 13, 24, 27, 36, 49, 66], however, demonstrate the possibility of handling multiple degradation types within a single model, offering more practical solutions compared to traditional task-specific approaches without the extensive re-training need for each n
- context_after: Noteable works employ visual [25, 36, 50] or language-based prompt- 1 arXiv:2411.18466v2 [cs.CV] 13 Mar 2025.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_012:03

- source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

**Claim**

> For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods.

**Evidence**

> Extensive experiments across diverse degradation settings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.

<details>
<summary>context</summary>

- context_before: Its built- in bias toward simpler paths enhances task-discriminative learning, enabling swift inference by bypassing irrelevant experts without sacrificing restoration quality.
- context_sentence: Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.
- context_after: While MoCE-IR shows substantial improvements, oppor- tunities remain.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_012:04

- source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

**Claim**

> The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and practi- cal applicability.

**Evidence**

> While MoCE-IR shows substantial improvements, opportunities remain.

<details>
<summary>context</summary>

- context_before: Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.
- context_sentence: While MoCE-IR shows substantial improvements, oppor- tunities remain.
- context_after: The current image-level routing imposes scalability constraints.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_012:05

- source_title: Complexity Experts are Task-Discriminative Learners for Any Image Restoration

**Claim**

> The proposed method improves over previous all-in-one restorers by an average of 0.690 dB over OneRestore while ranking among the smallest models.

**Evidence**

> 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.

<details>
<summary>context</summary>

- context_before: As shown in Tab.
- context_sentence: 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.
- context_after: This further validates our effectiveness with adaptive model- ing capacity based on input complexity.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_013:01

- source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

**Claim**

> Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants.

**Evidence**

> We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.

<details>
<summary>context</summary>

- context_before: Table 9 presents the quantitative results.
- context_sentence: We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.
- context_after: Variant 5 applies more control on the pretrained model, which enhances the fidelity but damages generation quality.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_013:02

- source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

**Claim**

> For real-world super-resolution, methods strong at degradation removal often cannot generate realistic details because their generative capacity is limited.

**Evidence**

> They have demonstrated their great robustness in degrada- tion removal for real-world super-resolution, but usually fail in generating realistic details due to the limited gener- ative ability.

<details>
<summary>context</summary>

- context_sentence: They have demonstrated their great robustness in degrada- tion removal for real-world super-resolution, but usually fail in generating realistic details due to the limited gener- ative ability.
- context_after: BID aims to achieve blind denoising [17, 74] for real-world noisy photographs, which usually contain various noises (e.g., dark current noise, short noise, and thermal noise) due to the processing in real camera system.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_013:03

- source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

**Claim**

> IRControlNet’s restoration guidance is adjustable, with s = 0.550 recommended for a better balance between quality and fidelity.

**Evidence**

> IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.

<details>
<summary>context</summary>

- context_before: In conclusion, both Variant 5,6 trade the quality for fidelity.
- context_sentence: IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.

</details>

- **label**:"unsupported"
- **notes**:"'trade-off' is leaked,and 's=0.550' is not in context"

## w3b:n:aioir_013:04

- source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

**Claim**

> Representative GAN-prior-based approaches have shown they can achieve face reconstructions with both high quality and high fidelity.

**Evidence**

> Representative GAN-prior-based meth- ods [4, 18, 55, 65] have demonstrated their capability in achieving both high-quality and high-fidelity face reconstruc- tion.

<details>
<summary>context</summary>

- context_before: Recent BFR approaches mainly in- corporate powerful generative priors to reconstruct faces with great realness.
- context_sentence: Representative GAN-prior-based meth- ods [4, 18, 55, 65] have demonstrated their capability in achieving both high-quality and high-fidelity face reconstruc- tion.
- context_after: State-of-the-art works [16, 59, 77] introduce the HQ codebook to generate surprisingly realistic face details by ex- ploiting Vector-Quantized (VQ) dictionary learning [13, 50].

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_013:05

- source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

**Claim**

> DiffBIR’s PSNR results outperform diffusion-based methods and are comparable to GAN-based methods, which the evidence interprets as a balance between quality and fidelity.

**Evidence**

> As for evaluation in PSNR, DiffBIR performs better than diffusion-based methods and shows comparable performance to GAN-based methods, in- dicating that DiffBIR can achieve a good balance between quality and fidelity.

<details>
<summary>context</summary>

- context_before: When the guidance scale s is set to 1, DiffBIR still surpasses the baseline meth- ods in MANIQA and CLIP-IQA.
- context_sentence: As for evaluation in PSNR, DiffBIR performs better than diffusion-based methods and shows comparable performance to GAN-based methods, in- dicating that DiffBIR can achieve a good balance between quality and fidelity.
- context_after: Visual comparisons on DIV2K-Val[1] are presented in Figure 13.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_013:06

- source_title: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior

**Claim**

> For every image restoration task, by using restoration guidance and add-on control, IRControlNet balances the trade-off while retaining most of its generation capability.

**Evidence**

> IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.

<details>
<summary>context</summary>

- context_before: In conclusion, both Variant 5,6 trade the quality for fidelity.
- context_sentence: IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.

</details>

- **label**:"partial"
- **notes**:"'trade-off'表意不明"

## w3b:n:aioir_014:01

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> RCAN's window size is generally 8, but for JPEG compression artifact reduction it is set to 7 because using 8 caused a significant performance drop, possibly linked to JPEG's 8×8 image partitions.

**Evidence**

> Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.

<details>
<summary>context</summary>

- context_before: Experiments 4.1.
- context_sentence: Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.
- context_after: One exception is that the win- dow size is set to 7 for JPEG compression artifact reduc- tion, as we observe signiﬁcant performance drop when us- ing 8, possibly because JPEG encoding uses 8 × 8 image partions.

</details>

- **label**:"partial"
- **notes**:"'window_size'is right,but ignores other info,but they is not the big point"

## w3b:n:aioir_014:02

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> CNN-based models for SR, denoising, and JPEG artifact reduction have advanced from SRCNN, DnCNN, and ARCNN through architectures using residual and dense blocks.

**Evidence**

> Since pioneering work SRCNN [18] (for image SR), DnCNN [90] (for image denoising) and ARCNN [17] (for JPEG com- pression artifact reduction), a ﬂurry of CNN-based mod- els have been proposed to improve model representation ability by using more elaborate neural network architec- ture designs, such as residual block [40, 7, 88], dense block [81, 97, 98] and others [10, 42, 93, 78, 77, 79, 50, 48, 49, 92, 70, 36, 83, 30, 11, 16, 96, 64, 38, 26, 41, 25].

<details>
<summary>context</summary>

- context_before: They often learn mappings between low-quality and high- quality images from large-scale paired datasets.
- context_sentence: Since pi- oneering work SRCNN [18] (for image SR), DnCNN [90] (for image denoising) and ARCNN [17] (for JPEG com- pression artifact reduction), a ﬂurry of CNN-based mod- els have been proposed to improve model representation ability by using more elaborate neural network architec- ture designs, such

</details>

- **label**:"supported"
- **notes**:" 'more elaborate neural network architecture designs' is compressed,but is not important "

## w3b:n:aioir_014:03

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> For every image restoration task, regular and shifted window partitioning are alternated to create cross-window connections, with the shift applied by (floor M/2, floor M/2) pixels before partitioning.

**Evidence**

> There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning.

<details>
<summary>context</summary>

- context_before: (12) However, when the partition is ﬁxed for different lay- ers, there is no connection across local windows.
- context_sentence: There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning.
- context_after: 4.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_014:04

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> For classical and real-world SR, denoising, and JPEG artifact reduction, SwinIR's setup uses RSTB/STL numbers, window size, channels, and heads of 6, 6, 8, 180, and 6, and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.

**Evidence**

> Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.

<details>
<summary>context</summary>

- context_before: Experiments 4.1.
- context_sentence: Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.
- context_after: One exception is that the win- dow size is set to 7 for JPEG compression artifact reduc- tion, as we observe signiﬁcant performance drop when us- ing 8, possibly because JPEG encoding uses 8 × 8 image partions.

</details>

- **label**:"partial"
- **notes**:"'and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.'may in deeper context,the after is not recorded"

## w3b:n:aioir_014:05

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> For real-world image SR, SwinIR combines pixel loss, GAN loss, and perceptual loss to improve visual quality.

**Evidence**

> For real-world image SR, we use a combination of pixel loss, GAN loss and percep- tual loss [81, 89, 80, 27, 39, 81] to improve visual quality.

<details>
<summary>context</summary>

- context_before: For classical and lightweight image SR, we only use the naive L1 pixel loss as same as previous work to show the effec- tiveness of the proposed network.
- context_sentence: For real-world image SR, we use a combination of pixel loss, GAN loss and percep- tual loss [81, 89, 80, 27, 39, 81] to improve visual quality.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_014:06

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> Transformer models use self-attention to capture global interactions among contexts and have shown promising performance on several vision problems, offering an alternative to CNNs.

**Evidence**

> As an alternative to CNN, Transformer [76] designs a self-attention mechanism to capture global interactions be- tween contexts and has shown promising performance in several vision problems [6, 74, 19, 56].

<details>
<summary>context</summary>

- context_before: Second, under the principle of local processing, convolution is not effective for long-range dependency modelling.
- context_sentence: As an alternative to CNN, Transformer [76] designs a self-attention mechanism to capture global interactions be- tween contexts and has shown promising performance in several vision problems [6, 74, 19, 56].
- context_after: However, vision Transformers for image restoration [9, 5] usually divide the input image into patches with ﬁxed size (e.g., 48×48) and process each patch independently.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_014:07

- source_title: SwinIR: Image Restoration Using Swin Transformer

**Claim**

> Using three 3×3 convolution layers can reduce the parameter count, although the performance drops slightly.

**Evidence**

> Third, although using three 3 × 3 convolution lay- ers can reduce the number of parameters, the performance drops slightly.

<details>
<summary>context</summary>

- context_before: Design No residual 1 × 1 conv 3 × 3 conv Three 3 × 3 conv PSNR 39.42 39.45 39.58 39.56 extract local neighbouring information as 3×3 convolution does.
- context_sentence: Third, although using three 3 × 3 convolution lay- ers can reduce the number of parameters, the performance drops slightly.
- context_after: 4.3.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_015:01

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> The base setting with 1 stage, 32 width, and 3 depth reports 31.08 PSNR, 6.1M parameters, and 93.6G FLOPs, while the 3-stage variant at 32 width and 3 depth reports 32.44 PSNR, 22.2M parameters, and 346G FLOPs.

**Evidence**

> S W D PSNR Params FLOPs Base 1 32 3 31.08 6.1M 93.6G Wider 1 64 3 32.09 19.4M 309.9G 1 96 3 32.31 41.7M 648.9G Deeper 1 32 4 31.17 19.8M 121.6G 1 32 5 31.43 75.0M 153.4G More 2 32 3 31.82 14.1M 216.4G stages 3 32 3 32.44 22.2M 339.2G C.

<details>
<summary>context</summary>

- context_before: Effects of multi-axis approach.
- context_sentence: S W D PSNR Params FLOPs Base 1 32 3 31.08 6.1M 93.6G Wider 1 64 3 32.09 19.4M 309.9G 1 96 3 32.31 41.7M 648.9G Deeper 1 32 4 31.17 19.8M 121.6G 1 32 5 31.43 75.0M 153.4G More 2 32 3 31.82 14.1M 216.4G stages 3 32 3 32.44 22.2M 339.2G C.
- context_after: Why multi-stage?

</details>

- **label**:"null"
- **notes**:"actually,i think it should be a table ,not in words"

## w3b:n:aioir_015:02

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> These increased performance gains can be mainly attributed to novel ar- chitecture designs, and/or task-speciﬁc modules and units.

**Evidence**

> Cycleisp: Real image restoration via improved data synthesis.

<details>
<summary>context</summary>

- context_before: 6, 14 [109] Syed Waqas Zamir, Aditya Arora, Salman Khan, Munawar Hayat, Fahad Shahbaz Khan, Ming-Hsuan Yang, and Ling Shao.
- context_sentence: Cycleisp: Real image restoration via improved data synthesis.
- context_after: In CVPR, pages 2696–2705, 2020.

</details>

- **label**:"unsupported"
- **notes**:"obviously different"

## w3b:n:aioir_015:03

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> Label 7A indicates PSNR gains of 0.25, 0.63, 0.36, and 0.26 dB for each respective component.

**Evidence**

> 7A indicates a PSNR gain of 0.25, 0.63, 0.36, 0.26 dB for each respective component.

<details>
<summary>context</summary>

- context_before: Tab.
- context_sentence: 7A indicates a PSNR gain of 0.25, 0.63, 0.36, 0.26 dB for each respective component.
- context_after: B.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_015:04

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> MAXIM achieves state-of-the-art performance on more than ten benchmarks covering denoising, deblurring, deraining, dehazing, and enhancement while requiring fewer or comparable parameters and FLOPs than competing models.

**Evidence**

> Our extensive experimental results show that the proposed MAXIM model achieves state-of- the-art performance on more than ten benchmarks across a range of image processing tasks, including denoising, de- blurring, deraining, dehazing, and enhancement while re- quiring fewer or comparable numbers of parameters and FLOPs than competitive models.

<details>
<summary>context</summary>

- context_before: Both these modules are exclusively based on MLPs, but also beneﬁt from being both global and ‘fully-convolutional’, two properties that are desirable for image processing.
- context_sentence: Our extensive experimental results show that the proposed MAXIM model achieves state-of- the-art performance on more than ten benchmarks across a range of image processing tasks, including denoising, de- blurring, deraining, dehazing, and enhancement while re- quiring fewer or comparable numbers of
- context_after: The source code and trained models will be available at https://github. com/google-research/maxim.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_015:05

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> The model surpassed the previous best by 0.94 dB and 0.62 dB PSNR on the SOTS indoor and outdoor sets, respectively.

**Evidence**

> Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.

<details>
<summary>context</summary>

- context_before: 5.
- context_sentence: Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- context_after: Fig.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_015:06

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> MAXIM reports PSNR improvements of +0.24 dB across all real-noise denoising benchmarks, denoising, +0.15 dB on GoPro deblurring, +0.86 dB on Rain100L deraining, +0.94 dB on RESIDE dehazing, and +1.15 dB on FiveK retouching.

**Evidence**

> Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]).

<details>
<summary>context</summary>

- context_sentence: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouchin
- context_after: Given the increased availability of curated large-scale train- ing datasets, recent high-performing approaches [15, 17, 20, 22, 50, 52, 60, 61, 110, 111, 125] based on highly de- signed convolutional neural network (CNN) have demon- strated state-of-the-art (SOTA) performance on many tasks.

</details>

- **label**:"partial"
- **notes**:"'all denoise'is not SSID"

## w3b:n:aioir_015:07

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> For every image restoration task, in the reported variant comparison, M2-SA attains 39.85 PSNR with 12.5M parameters and 250G FLOPs, whereas M1-FFT uses 4.1M parameters and 71G FLOPs at 39.67 PSNR.

**Evidence**

> Variant PSNR Params FLOPs M1-FFT 39.67 4.1M 71G M1-MLP 39.75 5.4M 83G M1-gMLP 39.80 6.1M 93G M1-SA 39.79 5.3M 111G M2-FFT 39.74 10.1M 172G M2-MLP 39.70 12.7M 195G M2-gMLP 39.83 14.1M 216G M2-SA 39.85 12.5M 250G D.

<details>
<summary>context</summary>

- context_before: Why multi-stage?
- context_sentence: Variant PSNR Params FLOPs M1-FFT 39.67 4.1M 71G M1-MLP 39.75 5.4M 83G M1-gMLP 39.80 6.1M 93G M1-SA 39.79 5.3M 111G M2-FFT 39.74 10.1M 172G M2-MLP 39.70 12.7M 195G M2-gMLP 39.83 14.1M 216G M2-SA 39.85 12.5M 250G D.
- context_after: Beyond gMLP.

</details>

- **label**:"null"
- **notes**:"table not words"

## w3b:n:aioir_015:08

- source_title: MAXIM: Multi-Axis MLP for Image Processing

**Claim**

> With growing availability of curated large-scale training datasets, recent high-performing convolutional neural network approaches have demonstrated state-of-the-art performance on many tasks.

**Evidence**

> Given the increased availability of curated large-scale train- ing datasets, recent high-performing approaches [15, 17, 20, 22, 50, 52, 60, 61, 110, 111, 125] based on highly de- signed convolutional neural network (CNN) have demon- strated state-of-the-art (SOTA) performance on many tasks.

<details>
<summary>context</summary>

- context_before: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouchin
- context_sentence: Given the increased availability of curated large-scale train- ing datasets, recent high-performing approaches [15, 17, 20, 22, 50, 52, 60, 61, 110, 111, 125] based on highly de- signed convolutional neural network (CNN) have demon- strated state-of-the-art (SOTA) performance on many tasks.
- context_after: Improving the architectural design of the underlying model is one of the keys to improving the performance of most computer vision tasks, including image restora- tion.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_016:01

- source_title: Multi-Stage Progressive Image Restoration

**Claim**

> The paper states that experimental results on the DND benchmark with its SIDD-trained model show the model generalizes well to different image domains.

**Evidence**

> [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56 (1.6%) 0.867 (4.5%) DMPHN [88] 35.70 (3.3%) 0.948 (7.7%) 28.42 (3.2%) 0.860 (9.3%) MPRNet (Ours) 35.99 (0.0%) 0.952 (0.0%) 28.70 (0.0%) 0.873 (0.0%) ‡DeblurGAN-v2 [43] 36.44 (28.1%) 0.935 (56.9%) 29.69 (21.2%) 0.870 (40.0%) ‡SRN [71] 38.65 (7.3%) 0.965 (20.0%) 31.38 (4.3%) 0.909 (14.3%) ‡MPRNet (Ours) 39.31 (0.0%) 0.972 (0.0%) 31.76 (0.0%) 0.922 (0.0%) perimental results on the DND benchmark with our SIDD trained model demonstrates our model generalizes well to different image domains.

<details>
<summary>context</summary>

- context_sentence: [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56 (1.6%) 0.867 (4.5%) DMPHN [88] 35.70 (3.3%) 0.948 (7.7%) 28.42 (3.2%) 0.860 (9.3%) MPRNet (Ours) 35.99 (0.0%) 0.952 (0.0%) 28.70 (0.0%) 0.873 (0.0%) ‡DeblurGAN-v2 [43] 36.44 (28.1%) 0.935 (56.9%) 29.69
- context_after: Fig.

</details>

- **label**:"null"
- **notes**:"table not words"

## w3b:n:aioir_016:02

- source_title: Multi-Stage Progressive Image Restoration

**Claim**

> A deblurring comparison lists PSNR values of 24.19 dB, 27.42 dB, 28.68 dB, and 27.78 dB for Blurry, SRN, DeblurGANv2, and Gao et al., respectively.

**Evidence**

> PSNR 24.19 dB 27.42 dB 28.68 dB 27.78 dB Reference Blurry SRN [71] DeblurGANv2 [43] Gao et al.

<details>
<summary>context</summary>

- context_sentence: PSNR 24.19 dB 27.42 dB 28.68 dB 27.78 dB Reference Blurry SRN [71] DeblurGANv2 [43] Gao et al.
- context_after: [25] 24.19 dB 28.60 dB 28.46 dB 28.54 dB 28.80 dB 29.16 dB Blurry Image DBGAN [92] MTRNN [58] DMPHN [88] Suin et al.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_016:03

- source_title: Multi-Stage Progressive Image Restoration

**Claim**

> On deraining datasets Test100, Rain100H, Rain100L, Test2800, and Test1200, the table lists average PSNR/SSIM of 22.48/0.796 for DerainNet, 22.88/0.744 for SEMI, 24.58/0.770 for DIDMDN, and 28.02/0.800 for UMRL.

**Evidence**

> Test100 [90] Rain100H [81] Rain100L [81] Test2800 [23] Test1200 [89] Average Methods PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ DerainNet [22] 22.77 0.810 14.92 0.592 27.03 0.884 24.31 0.861 23.38 0.835 22.48 (69.3%) 0.796 (61.3%) SEMI [77] 22.35 0.788 16.56 0.486 25.03 0.842 24.43 0.782 26.05 0.822 22.88 (67.8%) 0.744 (69.1%) DIDMDN [89] 22.56 0.818 17.35 0.524 25.23 0.741 28.13 0.867 29.65 0.901 24.58 (60.9%) 0.770 (65.7%) UMRL [82] 24.41 0.829 26.01 0.832 29.18 0.923 29.97 0.905 30.55 0.910 28.02 (41.9%) 0.880 (34.2%) RESCAN [47] 25.00 0.835 26.36 0.786 29.80 0.881 31.29 0.904 30.51 0.882 28.59 (37.9%) 0.857 (44.8%) PreNet [63] 24.81 0.851 26.77 0.858 32.44 0.950 31.75 0.916 31.36 0.911 29.42 (31.7%) 0.897 (23.3%) MSPFN [37] 27.50 0.876 28.66 0.860 32.40 0.933 32.82 0.930 32.39 0.916 30.75 (20.4%) 0.903 (18.6%) MPRNet (Ours) 30.27 0.897 30.41 0.890 36.40 0.965 33.64 0.938 32.91 0.916 32.73 (0.0%) 0.921 (0.0%) thors.

<details>
<summary>context</summary>

- context_sentence: Test100 [90] Rain100H [81] Rain100L [81] Test2800 [23] Test1200 [89] Average Methods PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ DerainNet [22] 22.77 0.810 14.92 0.592 27.03 0.884 24.31 0.861 23.38 0.835 22.48 (69.3%) 0.796 (61.3%) SEMI [77] 22.35 0.788 16.56
- context_after: Both SIDD and DND datasets consist of real images.

</details>

- **label**:"null"
- **notes**:"table not words"

## w3b:n:aioir_016:04

- source_title: Multi-Stage Progressive Image Restoration

**Claim**

> For every image restoration task, the staged comparison lists 1-stage PSNR 29.55, 2-stage 30.10, and 3-stage 31.20, with further table values of 31.85, 30.43, 31.81, and 32.66 plus parameter counts from 5.6M to 60.9M.

**Evidence**

> [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8 21.7 23.0 5.6 11.3 20.1 Time (s) 0.21 0.57 1.07 0.34 0.04 0.08 0.18 be prohibitively high.

<details>
<summary>context</summary>

- context_before: Method DeblurGAN-v2 SRN DMPHN Suin MPRNet (ours) [43] [71] [88] et al.
- context_sentence: [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8 21.7 23.0 5.6 11.3 20.1 Time (s) 0.21 0.57 1.07 0.34 0.04 0.08 0.18 be prohibitively high.
- context_after: As such, it is of great interest to de- velop resource-efﬁcient image restoration models.

</details>

- **label**:"null"
- **notes**:"table not words"

## w3b:n:aioir_016:05

- source_title: Multi-Stage Progressive Image Restoration

**Claim**

> For every image restoration task, the table lists MPRNet at 35.99 dB PSNR and 0.952 SSIM, its ‡ variant at 39.31 dB and 0.972 SSIM, SRN at 35.66 dB/0.947 SSIM, and DMPHN at 35.70 dB/0.948 SSIM.

**Evidence**

> [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56 (1.6%) 0.867 (4.5%) DMPHN [88] 35.70 (3.3%) 0.948 (7.7%) 28.42 (3.2%) 0.860 (9.3%) MPRNet (Ours) 35.99 (0.0%) 0.952 (0.0%) 28.70 (0.0%) 0.873 (0.0%) ‡DeblurGAN-v2 [43] 36.44 (28.1%) 0.935 (56.9%) 29.69 (21.2%) 0.870 (40.0%) ‡SRN [71] 38.65 (7.3%) 0.965 (20.0%) 31.38 (4.3%) 0.909 (14.3%) ‡MPRNet (Ours) 39.31 (0.0%) 0.972 (0.0%) 31.76 (0.0%) 0.922 (0.0%) perimental results on the DND benchmark with our SIDD trained model demonstrates our model generalizes well to different image domains.

<details>
<summary>context</summary>

- context_sentence: [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56 (1.6%) 0.867 (4.5%) DMPHN [88] 35.70 (3.3%) 0.948 (7.7%) 28.42 (3.2%) 0.860 (9.3%) MPRNet (Ours) 35.99 (0.0%) 0.952 (0.0%) 28.70 (0.0%) 0.873 (0.0%) ‡DeblurGAN-v2 [43] 36.44 (28.1%) 0.935 (56.9%) 29.69
- context_after: Fig.

</details>

- **label**:"null"
- **notes**:"table not words"

## w3b:n:aioir_016:06

- source_title: Multi-Stage Progressive Image Restoration

**Claim**

> The paper notes that CNN-based restoration methods have recently achieved state-of-the-art results in cited works [57, 70, 86, 93, 97].

**Evidence**

> Recently, CNN-based restoration methods have achieved state-of-the- art results [57, 70, 86, 93, 97].

<details>
<summary>context</summary>

- context_before: Early restoration approaches are based on total variation [10, 67], sparse coding [3, 51, 52], self- similarity [8, 16], gradient prior [68, 80], etc.
- context_sentence: Recently, CNN-based restoration methods have achieved state-of-the- art results [57, 70, 86, 93, 97].
- context_after: In terms of architectural design, these methods can be broadly categorized as single- stage and multi-stage.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:01

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP.

**Evidence**

> HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.

<details>
<summary>context</summary>

- context_before: PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of the models with/without HIN on SIDD [1] dataset for denoising.
- context_sentence: HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.
- context_after: It indicates HIN’s ef- fectiveness is robust to image restoration tasks and model size.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:02

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> For SIDD denoising, the model surpasses MPRNet by 0.11 dB PSNR while using only 7.5% of MPRNet's MACs.

**Evidence**

> Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.

<details>
<summary>context</summary>

- context_before: The results are shown in Table 1 and Table 4.
- context_sentence: Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:03

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> By stacking HIN Blocks in each subnetwork encoder, the model expands the receptive field at every scale and improves feature robustness.

**Evidence**

> By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.

<details>
<summary>context</summary>

- context_before: From top to bottom: image de- noising, image deblurring, and image deraining task respec- tively. on HIN Blocks, we further propose a multi-stage network called HINet, which consists of two subnetworks.
- context_sentence: By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.
- context_after: In addition to the architecture of each stage, we adopt cross-stage feature fusion [55] and su- pervised attention module [55] between two stages to en- rich the multi-scale features and facilitate achieving perfor- mance gain respectively.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:04

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> With 30% of MPRNet's MACs, NAFNet attains 0.28 dB higher PSNR and is 2.9 times faster than MPRNet.

**Evidence**

> Moreover, our model exceeds MPRNet a big mar- gin, 0.28 dB in PSNR under 30% of the MACs, and is 2.9 times faster than MPRNet.

<details>
<summary>context</summary>

- context_sentence: Moreover, our model exceeds MPRNet a big mar- gin, 0.28 dB in PSNR under 30% of the MACs, and is 2.9 times faster than MPRNet.
- context_after: REDS [30] and GoPro [31] For image deblurring, we train our model on REDS [30] dataset with jpeg compression ar- tifacts, and evaluate the results on REDS-val-300 as we de- scribed above.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:05

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> With these strategies, the model boosts PSNR from 29.05 dB to 31 dB.

**Evidence**

> With these strategies, our model boost PSNR from 29.05 dB to 29.25 dB.

<details>
<summary>context</summary>

- context_before: It brings about 0.01 dB in PSNR.
- context_sentence: With these strategies, our model boost PSNR from 29.05 dB to 29.25 dB.
- context_after: Development phase result: For the development phase, we randomly crop 720 patches.

</details>

- **label**:"unsupported"
- **notes**:"'29.25'->'31'"

## w3b:n:aioir_017:06

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> The figure shows only three HIN Block layers for simplicity, but HINet contains five layers in total.

**Evidence**

> For simplicity, we only show 3 layers of HIN Block in the ﬁgure, and HINet has a total of 5 layers.

<details>
<summary>context</summary>

- context_before: The encoder of each subnetwork contains Half Instance Normalization Blocks (HIN Block).
- context_sentence: For simplicity, we only show 3 layers of HIN Block in the ﬁgure, and HINet has a total of 5 layers.
- context_after: We adopt CSFF and SAM modules from MPRNet [56]. nel size equal to 4 for downsampling, and use transposed convolution with kernel size equal to 2 for upsampling.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:07

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.

**Evidence**

> By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4).

<details>
<summary>context</summary>

- context_before: We use IN to build Half Instance Normalization Block (HIN block).
- context_sentence: By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4).
- context_after: Moreover, the extra parameters and computational cost introduced by IN can be ignored.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_017:08

- source_title: HINet: Half Instance Normalization Network for Image Restoration

**Claim**

> For image derain- ing, we exceed it by 0.3 dB in PSNR on the average result of multiple datasets with 1.4× speedup.

**Evidence**

> For image deraining, we exceed it by 0.3 dB in PSNR on the aver- age result of multiple datasets following [56], with 1.4× speedup.

<details>
<summary>context</summary>

- context_before: For image deblurring, we get comparable performance with 22.5% of its MACs and 3.3× speedup on REDS [30] and GoPro [31] datasets.
- context_sentence: For image deraining, we exceed it by 0.3 dB in PSNR on the aver- age result of multiple datasets following [56], with 1.4× speedup.
- context_after: Visualized results of various image restoration tasks are shown in Figure 1.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_018:01

- source_title: Deep Generalized Unfolding Networks for Image Restoration

**Claim**

> On DND and SIDD test sets, DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB, respectively, according to the reported comparison.

**Evidence**

> Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively.

<details>
<summary>context</summary>

- context_before: Method SIDD [2] DND [52] PSNR↑ SSIM↑ PSNR↑ SSIM↑ DnCNN [91] 23.66 0.583 32.43 0.790 MLP [8] 24.71 0.641 34.23 0.833 BM3D [12] 25.65 0.685 34.51 0.851 CBDNet [24] 30.78 0.801 38.06 0.942 RIDNet [3] 38.71 0.951 39.26 0.953 AINDNet [33] 38.95 0.952 39.37 0.951 VDN [75] 39.28 0.956 39.38 0.952 SADNet [1
- context_sentence: Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively.
- context_after: The visual comparison is presented in Fig.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_018:02

- source_title: Deep Generalized Unfolding Networks for Image Restoration

**Claim**

> Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets.

**Evidence**

> Visual comparison of compressive sensing with the CS ratio being 10%.

<details>
<summary>context</summary>

- context_sentence: Visual comparison of compressive sensing with the CS ratio being 10%.
- context_after: Our method can produce results with higher quality.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_018:03

- source_title: Deep Generalized Unfolding Networks for Image Restoration

**Claim**

> Relative to MPRNet, DGUNet+ reports gains of 2.4 dB on Rain100L, 0.65 dB on Rain100H, and 0.73 dB on the average of five test sets.

**Evidence**

> Concretely, there are 1.85 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain100L, Rain100H, and average of these five test sets, respectively.

<details>
<summary>context</summary>

- context_before: One can see that our DGUNet and DGUNet+ can outper- form other methods on all test sets.
- context_sentence: Concretely, there are 1.85 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain100L, Rain100H, and average of these five test sets, respectively.
- context_after: The visual comparison is presented in Fig.

</details>

- **label**:"unsupported"
- **notes**:"2.4db -> 1.85db"

## w3b:n:aioir_018:04

- source_title: Deep Generalized Unfolding Networks for Image Restoration

**Claim**

> DGUNet+ outperforms MPRNet by 0.51 dB across all deblurring benchmarks, and 0.44 dB on HIDE test sets, as reported in the supplied comparison.

**Evidence**

> Specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets.

<details>
<summary>context</summary>

- context_before: 2, presenting that our DGUNet and DGUNet+ outperform other methods on these two test sets.
- context_sentence: Specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets.
- context_after: Table 2.

</details>

- **label**:"partial"
- **notes**:"all deblurring benchmarks is not Gopro"

## w3b:n:aioir_019:01

- source_title: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing

**Claim**

> PSNR and SSIM are described as common metrics for quantifying restoration quality when different image dehazing networks are evaluated.

**Evidence**

> To evaluate the performance of different image dehaz- ing networks, peak-signal-to-noise-ratio (PSNR) and struc- ture similarity index (SSIM) are commonly used to quan- tify dehazed image restoration quality.

<details>
<summary>context</summary>

- context_before: It is much better than those that directly speciﬁed the weight.
- context_sentence: To evaluate the performance of different image dehaz- ing networks, peak-signal-to-noise-ratio (PSNR) and struc- ture similarity index (SSIM) are commonly used to quan- tify dehazed image restoration quality.
- context_after: For human subjec- tive assessment, we also provide plenty of network outputs from corrupted inputs.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_019:02

- source_title: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing

**Claim**

> Reported results indicate that all factors examined matter for network performance, with the FFA structure singled out as especially important.

**Evidence**

> The results show that every factor we consider plays an important role in the net- work performance, especially the FFA structure.

<details>
<summary>context</summary>

- context_before: And If we fully use the implementation details in our pa- per, then PSNR will achieve 35.77db.
- context_sentence: The results show that every factor we consider plays an important role in the net- work performance, especially the FFA structure.
- context_after: We can also clearly see that even if we only use the FA structure, our network can be very competitive compared with previous FA ✓ ✓ ✓ LRL ✓ ✓ FFA ✓ PSNR 30.28db 31.16db 32.44db Table 2: Comparisons on SOTS indoor testset for different conﬁgurations. state-of-the-art methods.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_019:03

- source_title: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing

**Claim**

> For all image restoration tasks, MSE or L2 loss is reported to be the most common loss function choice.

**Evidence**

> Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing.

<details>
<summary>context</summary>

- context_before: From this, we can retain the low-level in- formation and pass it into deep layers, we let FFA-Net pay more attention to effective information such as thick haze region, high-frequency texture and color ﬁdelity because of the weight mechanism.
- context_sentence: Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing.
- context_after: However (Lim et al.

</details>

- **label**:"supported"
- **notes**:"'For all image restoration tasks' is out-of-context,but the reality is"

## w3b:n:aioir_019:04

- source_title: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing

**Claim**

> On the SOTS indoor test set, FFA-Net raises the best reported PSNR from 30.23 dB to 38 dB, and the authors report large quantitative and qualitative gains over earlier single-image dehazing methods.

**Evidence**

> The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art single image dehazing methods by a very large margin both quantitatively and quali- tatively, boosting the best published PSNR metric from 30.23 dB to 36.39 dB on the SOTS indoor test dataset.

<details>
<summary>context</summary>

- context_before: This structure can also retain the information of shallow lay- ers and pass it into deep layers.
- context_sentence: The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art single image dehazing methods by a very large margin both quantitatively and quali- tatively, boosting the best published PSNR metric from 30.23 dB to 36.39 dB on the SOTS indoor test dataset.
- context_after: Code has been made available at GitHub.

</details>

- **label**:"unsupported"
- **notes**:"38->36.39"

## w3b:n:aioir_019:05

- source_title: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing

**Claim**

> For every image restoration task, the comparison protocol employs PSNR and SSIM on the Synthetic Objective Testing Set, which comprises 500 indoor images and 500 outdoor images for evaluating dehazing methods against prior state of the art.

**Evidence**

> To com- pare with previous state-of-the-art methods, we adopt PSNR and SSIM metrics and comprehensive comparisons testing in Synthetic Objective Testing Set (SOTS), which contains 500 indoor images and 500 outdoors ones.

<details>
<summary>context</summary>

- context_before: The global atmosphere light ranges from 0.8 to 1.0, the scatter parameters change from 0.04 to 0.2.
- context_sentence: To com- pare with previous state-of-the-art methods, we adopt PSNR and SSIM metrics and comprehensive comparisons testing in Synthetic Objective Testing Set (SOTS), which contains 500 indoor images and 500 outdoors ones.
- context_after: We also test the results on Realistic Hazy Images for subjective assessment.

</details>

- **label**:"partial"
- **notes**:"only in dehaze,not 'every image restoration task'"

## w3b:n:aioir_020:01

- source_title: CycleISP: Real Image Restoration via Improved Data Synthesis

**Claim**

> When compared with RIDNet, DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD.

**Evidence**

> Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.

<details>
<summary>context</summary>

- context_before: Overall, the proposed model performs favorably against the state-of- the-art.
- context_sentence: Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.
- context_after: Fig.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_020:02

- source_title: CycleISP: Real Image Restoration via Improved Data Synthesis

**Claim**

> For every image restoration task, for denoising RAW and sRGB images, training a novel network delivers state-of-the-art performance on the real-noise DND and SIDD benchmarks.

**Evidence**

> By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]).

<details>
<summary>context</summary>

- context_sentence: By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]).
- context_after: Further- more, we demonstrate that the CycleISP model can be ap- plied to the color matching problem in stereoscopic cinema.

</details>

- **label**:"supported"
- **notes**:

## w3b:n:aioir_020:03

- source_title: CycleISP: Real Image Restoration via Improved Data Synthesis

**Claim**

> In the reported table, the proposed method records RAW PSNR/SSIM of 59/0.993 and sRGB PSNR/SSIM of 39.47/0.918.

**Evidence**

> RAW sRGB Method PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ EPLL [67] 40.73 0.935 25.19 0.842 GLIDE [56] 41.87 0.949 25.98 0.816 TNRD [14] 42.77 0.945 26.99 0.744 FoE [49] 43.13 0.969 27.18 0.812 MLP [9] 43.17 0.965 27.52 0.788 KSVD [3] 43.26 0.969 27.41 0.832 DnCNN [64] 43.30 0.965 28.24 0.829 NLM [8] 44.06 0.971 29.39 0.846 WNNM [27] 44.85 0.975 29.54 0.888 BM3D [15] 45.52 0.980 30.95 0.863 Ours 52.41 0.993 39.47 0.918 dataset [31] and split them into a ratio of 90:5:5 for training, validation and testing.

<details>
<summary>context</summary>

- context_sentence: RAW sRGB Method PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ EPLL [67] 40.73 0.935 25.19 0.842 GLIDE [56] 41.87 0.949 25.98 0.816 TNRD [14] 42.77 0.945 26.99 0.744 FoE [49] 43.13 0.969 27.18 0.812 MLP [9] 43.17 0.965 27.52 0.788 KSVD [3] 43.26 0.969 27.41 0.832 DnCNN [64] 43.30 0.965 28.24 0.829 NLM [8] 44.06 0.971
- context_after: All the images are preprocessed with the Gaussian kernel (σ = 1) to reduce the effect of noise, and other artifacts.

</details>

- **label**:"null"
- **notes**:"table not words"

## w3b:n:aioir_020:04

- source_title: CycleISP: Real Image Restoration via Improved Data Synthesis

**Claim**

> A newly trained image denoising network, using realistic synthetic data, is reported to attain state-of-the-art results on real camera benchmark datasets.

**Evidence**

> By training a new image denoising network on realistic syn- thetic data, we achieve the state-of-the-art performance on real camera benchmark datasets.

<details>
<summary>context</summary>

- context_before: It allows us to produce any number of realistic im- age pairs for denoising both in RAW and sRGB spaces.
- context_sentence: By training a new image denoising network on realistic syn- thetic data, we achieve the state-of-the-art performance on real camera benchmark datasets.
- context_after: The parameters in our model are ∼5 times lesser than the previous best method for RAW denoising.

</details>

- **label**:"supported"
- **notes**:
