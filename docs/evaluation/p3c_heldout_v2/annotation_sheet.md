# P3c Held-out v2 标注表（113 条）

逐字相同 107 ｜ 仅空白差异 2 ｜ 实质不同 4　｜　标签：`supported` ｜ `partial` ｜ `unsupported` ｜ `unclear`

## ho2:aioir_006:31

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convolution (that reduces channels by half) af- ter concatenation operation.

**Evidence**

> To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convolution (that reduces channels by half) af- ter concatenation operation.

<details>
<summary>context</summary>

- context_before: Design choices for decoder at level-1.
- context_sentence: To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convolution (that reduces channels by half) af- ter concatenation operation.
- context_after: It is helpful in preserving ﬁne textural details coming from the encoder, as shown in Ta- ble 8.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:20

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> We report the performance of PSNR on the whole test image and show the zoomed region only for visual comparison.

**Evidence**

> We report the performance of PSNR on the whole test image and show
> the zoomed region only for visual comparison.

<details>
<summary>context</summary>

- context_sentence: We report the performance of PSNR on the whole test image and show the zoomed region only for visual comparison.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:15

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> This is achieved via pixel-wise aggregation of cross- channel context using 1×1 convolution and channel-wise aggregation of local context using efﬁcient depth-wise con- volutions.

**Evidence**

> This is achieved via pixel-wise aggregation of cross- channel context using 1×1 convolution and channel-wise aggregation of local context using efﬁcient depth-wise con- volutions.

<details>
<summary>context</summary>

- context_before: An important feature of our MDTA block is the local context mixing before feature covariance compu- tation.
- context_sentence: This is achieved via pixel-wise aggregation of cross- channel context using 1×1 convolution and channel-wise aggregation of local context using efﬁcient depth-wise con- volutions.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:19

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> As shown in Fig- ure 8(b), we ﬁrst add an additional attention module into the ﬁrst LeWin Transformer block in each decoder stage.

**Evidence**

> As shown in Fig- ure 8(b), we ﬁrst add an additional attention module into the ﬁrst LeWin Transformer block in each decoder stage.

<details>
<summary>context</summary>

- context_before: Instead of directly concatenating features from the encoder and the decoder, we design Cross-Skip inspired by the decoder struc- ture in the language Transformer [56].
- context_sentence: As shown in Fig- ure 8(b), we ﬁrst add an additional attention module into the ﬁrst LeWin Transformer block in each decoder stage.
- context_after: The ﬁrst self-attention module in this block (the shaded one) is used to seek the self-similarity pixel-wisely from the decoder features DK−l+1, and the second attention module in this block takes the features El from the encoder as the keys and values, and uses the features from the ﬁrst module as

</details>

- **label**:
- **notes**:

## ho2:aioir_008:05

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> It shows that our PromptIR achieves 8.13 dB improvement over AirNet [29], and 0.44 dB gain over the baseline method Restormer [67].

**Evidence**

> It shows that our PromptIR achieves 8.13 dB improvement over AirNet [29], and 0.44 dB gain over the baseline method Restormer [67].

<details>
<summary>context</summary>

- context_sentence: It shows that our PromptIR achieves 8.13 dB improvement over AirNet [29], and 0.44 dB gain over the baseline method Restormer [67].
- context_after: Similar trends can be observed for deraining and denoising tasks.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:08

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.

**Evidence**

> However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.

<details>
<summary>context</summary>

- context_before: When compared with the recent best method SNR-Net, our method achieves 0.55, 1.32, 1.53, 1.57, 0.66, 0.33, 1.18, and 1.13 dB improvements on LOL-v1, LOL-v2-real, LOL- v2-synthetic, SID, SMID, SDSD-indoor, SDSD-outdoor, and FiveK datasets.
- context_sentence: However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:10

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Transformers have shown state-of- the-art performance on natural language tasks [10,19,49,62] and on high-level vision problems [11,17,76,78].

**Evidence**

> Transformers have shown state-of- the-art performance on natural language tasks [10,19,49,62] and on high-level vision problems [11,17,76,78].

<details>
<summary>context</summary>

- context_before: Self-attention is a core component in Transformer mod- els [34, 77] but with a unique implementation, i.e., multi- head SA that is optimized for parallelization and effective representation learning.
- context_sentence: Transformers have shown state-of- the-art performance on natural language tasks [10,19,49,62] and on high-level vision problems [11,17,76,78].

</details>

- **label**:
- **notes**:

## ho2:aioir_006:19

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Since training on large patches comes at the cost of longer time, we reduce the batch size as the patch size increases to maintain a similar time per optimization step as of the ﬁxed patch training.

**Evidence**

> Since training on large patches comes at the cost of longer time, we reduce the batch size as the patch size increases to maintain a similar time per optimization step as of the ﬁxed patch training.

<details>
<summary>context</summary>

- context_before: The progressive learning strategy behaves in a similar fashion to the curriculum learning process where the network starts with a simpler task and gradually moves to learning a more complex one (where the preservation of ﬁne image structure/textures is required).
- context_sentence: Since training on large patches comes at the cost of longer time, we reduce the batch size as the patch size increases to maintain a similar time per optimization step as of the ﬁxed patch training.
- context_after: 4.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:09

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Extensive experiments on 16 benchmark datasets demonstrate that Restormer achieves the state-of- the-art performance for numerous image restoration tasks.

**Evidence**

> Extensive experiments on 16 benchmark datasets demonstrate that Restormer achieves the state-of- the-art performance for numerous image restoration tasks.

<details>
<summary>context</summary>

- context_sentence: Extensive experiments on 16 benchmark datasets demonstrate that Restormer achieves the state-of- the-art performance for numerous image restoration tasks.
- context_after: Table 8.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:26

- source_title: Simple Baselines for Image Restoration

**Claim**

> We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].

**Evidence**

> We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].

<details>
<summary>context</summary>

- context_before: 16 GMACs of computational budget, gradient clip, and PSNR loss.
- context_sentence: We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].
- context_after: The training patch size is 256 × 256 and batch size is 32.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:09

- source_title: Simple Baselines for Image Restoration

**Claim**

> As for the applications, the hidden dimension of the baseline’s first skip connection is expanded to achieve better results.

**Evidence**

> As for the applications, the hidden dimension of the baseline’s first skip connection is expanded to achieve better results.

<details>
<summary>context</summary>

- context_before: The advantage of this is that the baseline and NAFNet can share hyperparameters, such as the number of blocks, learning rate, etc.
- context_sentence: As for the applications, the hidden dimension of the baseline’s first skip connection is expanded to achieve better results.
- context_after: In addition, it should be noted that the above discussion omits the computation of some modules, e.g. layer normalization, GELU, channel attention, and etc., as their computational cost is negligible compared to convolution.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:18

- source_title: Simple Baselines for Image Restoration

**Claim**

> Ioffe, S., Szegedy, C.: Batch normalization: Accelerating deep network training by reducing internal covariate shift.

**Evidence**

> Ioffe, S., Szegedy, C.: Batch normalization: Accelerating deep network training by reducing internal covariate shift.

<details>
<summary>context</summary>

- context_before: 20 18.
- context_sentence: Ioffe, S., Szegedy, C.: Batch normalization: Accelerating deep network training by reducing internal covariate shift.
- context_after: In: International conference on machine learning. pp.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:06

- source_title: Simple Baselines for Image Restoration

**Claim**

> The details of these components are shown in Fig 4 3.4 Activation The activation function in the plain block, Rectified Linear Unit[28] (ReLU), is extensively used in computer vision.

**Evidence**

> The details of these components are shown in Fig 4 3.4 Activation The activation function in the plain block, Rectified Linear Unit[28] (ReLU), is extensively used in computer vision.

<details>
<summary>context</summary>

- context_before: It replaces CA/GELU with Simplified Channel Attention(SCA) and SimpleGate respectively.
- context_sentence: The details of these components are shown in Fig 4 3.4 Activation The activation function in the plain block, Rectified Linear Unit[28] (ReLU), is extensively used in computer vision.
- context_after: However, there is a tendency to replace ReLU with GELU[15] in SOTA methods[23,39,32,22,12].

</details>

- **label**:
- **notes**:

## ho2:aioir_006:21

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> On indi- vidual datasets, the gain can be as large as 2.06 dB, e.g., Rain100L.

**Evidence**

> On indi- vidual datasets, the gain can be as large as 2.06 dB, e.g., Rain100L.

<details>
<summary>context</summary>

- context_before: Compared to the recent best method SPAIR [61], Restormer achieves 1.05 dB im- provement when averaged across all datasets.
- context_sentence: On indi- vidual datasets, the gain can be as large as 2.06 dB, e.g., Rain100L.
- context_after: Figure 3 shows a challenging visual example.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:17

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Furthermore, we provide extensive ablations to show the effectiveness of architectural designs and experimental choices.

**Evidence**

> Furthermore, we provide extensive ablations to show the effectiveness of architectural designs and experimental choices.

<details>
<summary>context</summary>

- context_before: 1.
- context_sentence: Furthermore, we provide extensive ablations to show the effectiveness of architectural designs and experimental choices.
- context_after: The main contributions of this work are summarized below: • We propose Restormer, an encoder-decoder Transformer for multi-scale local-global representation learning on high-resolution images without disintegrating them into local windows, thereby exploiting distant image context.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:06

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Our Uformer-B achieves 39.89 dB on PSNR, surpassing all the other methods by at least 0.14 dB.

**Evidence**

> Our Uformer-B achieves 39.89 dB on PSNR, surpassing all the other methods by at least 0.14 dB.

<details>
<summary>context</summary>

- context_before: We compare Uformer with 8 state-of-the-art denoising methods, including the feature- based BM3D [12] and seven learning-based methods: RID- Net [4], VDN [70], CycleISP [72], NBNet [9], DANet [71], MIRNet [73], and MPRNet [74].
- context_sentence: Our Uformer-B achieves 39.89 dB on PSNR, surpassing all the other methods by at least 0.14 dB.
- context_after: As for the DND dataset, we follow the common evaluation strategy and test our model trained on SIDD via the online server testing.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:23

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> In addition, these CNN-based methods show limitations in capturing long-range dependencies and non-local self- similarity, which are critical for image restoration.

**Evidence**

> In addition, these CNN-based methods show limitations in capturing long-range dependencies and non-local self- similarity, which are critical for image restoration.

<details>
<summary>context</summary>

- context_sentence: In addition, these CNN-based methods show limitations in capturing long-range dependencies and non-local self- similarity, which are critical for image restoration.
- context_after: The re- cently rising deep learning model, Transformer, may pro- vide a possibility to address this drawback of CNN-based methods.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:02

- source_title: Simple Baselines for Image Restoration

**Claim**

> In PSNR, LN brings 0.46 dB and 3.39 dB on SIDD and GoPro respectively.

**Evidence**

> In PSNR, LN brings 0.46 dB and 3.39 dB on SIDD and GoPro respectively.

<details>
<summary>context</summary>

- context_before: This issue is solved by introducing Layer Normalization (LN): the learning rate can be increased from 1e−4 to 1e−3 with a more stable training process.
- context_sentence: In PSNR, LN brings 0.46 dB and 3.39 dB on SIDD and GoPro respectively.
- context_after: Besides, GELU and Channel Attention (CA) also demonstrated their effectiveness in Table 1.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:03

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> For the challenging noise level of σ = 50 on Urban100 [22], our PromptIR obtains 0.51 dB gain compared to AirNet [29].

**Evidence**

> For the challenging noise level of σ = 50 on Urban100 [22], our PromptIR obtains 0.51 dB gain compared to AirNet [29].

<details>
<summary>context</summary>

- context_before: Method DIDMDN[71] UMR[65] SIRR[62] MSPFN[24] LPNet[17] AirNet[29] Restormer[67] PromptIR(Ours) PSNR 23.79 32.39 32.37 33.50 33.61 34.90 36.74 37.04 SSIM 0.773 0.921 0.926 0.948 0.958 0.977 0.978 0.979 Table 4: Denoising comparisons in the single-task setting on BSD68 [41] and Urban100 [22] datasets.
- context_sentence: For the challenging noise level of σ = 50 on Urban100 [22], our PromptIR obtains 0.51 dB gain compared to AirNet [29].

</details>

- **label**:
- **notes**:

## ho2:aioir_007:04

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Recent state-of-the-art meth- ods [9, 44, 71, 73, 74] are mostly ConvNets-based, which achieve impressive results but show a limitation in capturing long-range dependencies.

**Evidence**

> Recent state-of-the-art meth- ods [9, 44, 71, 73, 74] are mostly ConvNets-based, which achieve impressive results but show a limitation in capturing long-range dependencies.

<details>
<summary>context</summary>

- context_before: Recovering genuine images from their degraded versions, i.e., image restoration, is a classic task in computer vision.
- context_sentence: Recent state-of-the-art meth- ods [9, 44, 71, 73, 74] are mostly ConvNets-based, which achieve impressive results but show a limitation in capturing long-range dependencies.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:22

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> We show that it is important the prompt block is only used on the decoder side.

**Evidence**

> We show that it is important the prompt block is only used on the decoder side.

<details>
<summary>context</summary>

- context_before: Method Dehazing Deraining Denoising on BSD68 dataset [41]) Average on SOTS [31] on Rain100L [16] σ = 15 σ = 25 σ = 50 CBDE+PromptIR 23.92/0.881 32.03/0.0.972 32.96/0.910 30.36/0.860 26.93/0.732 29.24/0.875 PromptIR (Ours) 30.58/0.974 36.37/0.972 33.98/0.933 31.31/0.888 28.06/0.799 32.06/0.913 A.2 Pr
- context_sentence: We show that it is important the prompt block is only used on the decoder side.
- context_after: Table A.2: Comparisons under the all-in-one setting: between the usage of the Prompt-block on both the encoder branch and encoder branch with using the prompt block only on the decoder branch.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:27

- source_title: Simple Baselines for Image Restoration

**Claim**

> Differently, [7,25] adopt the single-stage design and achieve competitive results, but they introduce complicated connections between various sized feature maps.

**Evidence**

> Differently, [7,25] adopt the single-stage design and achieve competitive results, but they introduce complicated connections between various sized feature maps.

<details>
<summary>context</summary>

- context_before: This design is based on the assumption that breaking down the difficult image restoration task into several subtasks contributes to performance.
- context_sentence: Differently, [7,25] adopt the single-stage design and achieve competitive results, but they introduce complicated connections between various sized feature maps.
- context_after: Some methods adopt the above strategies both, e.g.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:03

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Also, on the SPAD dataset [58] for deraining, it obtains 47.84 dB on PSNR, an improvement of 3.74 dB over the previous state-of-the-art method [44].

**Evidence**

> Also, on the SPAD dataset [58] for deraining, it obtains 47.84 dB on PSNR, an improvement of 3.74 dB over the previous state-of-the-art method [44].

<details>
<summary>context</summary>

- context_before: Uformer also shows the potential on the defocus deblurring task [3] and outperforms the previous best model [51] by 1.04 dB.
- context_sentence: Also, on the SPAD dataset [58] for deraining, it obtains 47.84 dB on PSNR, an improvement of 3.74 dB over the previous state-of-the-art method [44].
- context_after: We expect our work will encourage further research to explore Transformer-based architectures for image restoration.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:17

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> We demonstrated the utility of prompt block for all-in-one image restoration by integrating it within a SoTA restoration model that leads to significant improvements on image denoising, deraining, and dehazing tasks.

**Evidence**

> We demonstrated the utility of prompt block for all-in-one image restoration by integrating it within a SoTA restoration model that leads to significant improvements on image denoising, deraining, and dehazing tasks.

<details>
<summary>context</summary>

- context_before: relevant degradation.
- context_sentence: We demonstrated the utility of prompt block for all-in-one image restoration by integrating it within a SoTA restoration model that leads to significant improvements on image denoising, deraining, and dehazing tasks.
- context_after: In the future, we will extend the model for a broader set of corruptions toward the goal of universal models for better generalization in image restoration tasks.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:04

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Starting from the high-resolution input, the goal of the encoder is to progressively reduce the spatial resolution while increasing channel capacity, thereby yielding low-resolution latent representation Fl ∈R H 8 × W 8 ×8C.

**Evidence**

> Starting from the high-resolution input, the goal of the encoder is to progressively reduce the spatial resolution while increasing channel capacity, thereby yielding low-resolution latent representation Fl ∈R H 8 × W 8 ×8C.

<details>
<summary>context</summary>

- context_before: Each level of the encoder-decoder employs several Transformer blocks, with the number of blocks gradually increasing from the top level to the bottom level to maintain computational efficiency.
- context_sentence: Starting from the high-resolution input, the goal of the encoder is to progressively reduce the spatial resolution while increasing channel capacity, thereby yielding low-resolution latent representation Fl ∈R H 8 × W 8 ×8C.
- context_after: From the low-resolution latent features Fl, the aim of the decoder is to gradually recover the high- resolution clean output.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:13

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> We observe that the vanilla ViT structure gets an unsatisfactory result compared with UNet, while our Uformer signiﬁcantly outperforms both the ViT-based and UNet architectures, which demonstrates the effectiveness of hierarchical structure for image restoration.

**Evidence**

> We observe that the vanilla ViT structure gets an unsatisfactory result compared with UNet, while our Uformer signiﬁcantly outperforms both the ViT-based and UNet architectures, which demonstrates the effectiveness of hierarchical structure for image restoration.

<details>
<summary>context</summary>

- context_before: The results are presented in Table 5.
- context_sentence: We observe that the vanilla ViT structure gets an unsatisfactory result compared with UNet, while our Uformer signiﬁcantly outperforms both the ViT-based and UNet architectures, which demonstrates the effectiveness of hierarchical structure for image restoration.
- context_after: Where to enhance locality?

</details>

- **label**:
- **notes**:

## ho2:aioir_008:15

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Compared to the AirNet [29] algorithm, the proposed method yields 2.13 dB PSNR improvement.

**Evidence**

> Compared to the AirNet [29] algorithm, the proposed method yields 2.13 dB PSNR improvement.

<details>
<summary>context</summary>

- context_before: Method DehazeNet[4] MSCNN[46] AODNet[30] EPDN[44] FDGAN[14] AirNet[29] Restormer[67] PromptIR (Ours) PSNR 22.46 22.06 20.29 22.57 23.15 23.18 30.87 31.31 SSIM 0.851 0.908 0.877 0.863 0.921 0.900 0.969 0.973 Table 3: Deraining results in the single-task setting on Rain100L [16].
- context_sentence: Compared to the AirNet [29] algorithm, the proposed method yields 2.13 dB PSNR improvement.
- context_after: Method DIDMDN[71] UMR[65] SIRR[62] MSPFN[24] LPNet[17] AirNet[29] Restormer[67] PromptIR(Ours) PSNR 23.79 32.39 32.37 33.50 33.61 34.90 36.74 37.04 SSIM 0.773 0.921 0.926 0.948 0.958 0.977 0.978 0.979 Table 4: Denoising comparisons in the single-task setting on BSD68 [41] and Urban100 [22] datasets.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:12

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> It signiﬁcantly reduces the computational complexity on high resolution feature map while capturing local context.

**Evidence**

> It signiﬁcantly reduces the computational complexity on high resolution feature map while capturing local context.

<details>
<summary>context</summary>

- context_before: First, we introduce a novel locally-enhanced window (LeWin) Transformer block, which performs non- overlapping window-based self-attention instead of global self-attention.
- context_sentence: It signiﬁcantly reduces the computational complexity on high resolution feature map while capturing local context.
- context_after: Second, we propose a learnable multi-scale restoration modulator in the form of a multi-scale spatial bias to adjust features in multiple layers of the Uformer decoder.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:08

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al.

**Evidence**

> PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al.

<details>
<summary>context</summary>

- context_sentence: PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al.
- context_after: [23] DBGAN [100] MTRNN [58] 19.45 dB 24.85 dB 25.20 dB 25.67 dB 24.33 dB 26.96 dB Blurry Image DMPHN [94] Suin et al.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:02

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.

**Evidence**

> Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.

<details>
<summary>context</summary>

- context_before: When averaged across different restoration tasks, our algorithm yields 0.86 dB performance gain over the previous best method AirNet [29], and 2.08 dB over the second best approach DL [16].
- context_sentence: Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.
- context_after: The visual examples provided in Fig.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:14

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> This layer reduces half of the feature channels and doubles the size of the feature maps.

**Evidence**

> This layer reduces half of the feature channels and doubles the size of the feature maps.

<details>
<summary>context</summary>

- context_before: We use 2 × 2 transposed convolution with stride 2 for the up- sampling.
- context_sentence: This layer reduces half of the feature channels and doubles the size of the feature maps.
- context_after: After that, the features input to the LeWin Transformer blocks are concatenation of the up-sampled features and the corresponding features from the encoder through skip-connection.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:07

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> To achieve this channel-wise attention calculation, the Q and K projections are reshaped from Hl × Wl × Cl to HlWl × Cl and Cl × HlWl respectively, 14.

**Evidence**

> To achieve this channel-wise attention calculation, the Q and K projections are reshaped from Hl × Wl × Cl to HlWl × Cl and Cl × HlWl respectively, 14.

<details>
<summary>context</summary>

- context_sentence: To achieve this channel-wise attention calculation, the Q and K projections are reshaped from Hl × Wl × Cl to HlWl × Cl and Cl × HlWl respectively, 14.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:10

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> For a fair com- parison, we increase the channels in Uformer-S from 32 to 44 in variants Cross and ConcatCross.

**Evidence**

> For a fair com- parison, we increase the channels in Uformer-S from 32 to 44 in variants Cross and ConcatCross.

<details>
<summary>context</summary>

- context_before: Different skip-connections. values for cross-attention (ConcatCross).
- context_sentence: For a fair com- parison, we increase the channels in Uformer-S from 32 to 44 in variants Cross and ConcatCross.
- context_after: These three skip- connections achieve similar results, and concatenating fea- tures gets slightly better performance.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:11

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant performance gains on natural language and high-level vision tasks.

**Evidence**

> Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant performance gains on natural language and high-level vision tasks.

<details>
<summary>context</summary>

- context_before: Restormer: Efﬁcient Transformer for High-Resolution Image Restoration Syed Waqas Zamir1 Aditya Arora1 Salman Khan2 Munawar Hayat3 Fahad Shahbaz Khan2 Ming-Hsuan Yang4,5,6 1Inception Institute of AI 2Mohamed bin Zayed University of AI 3Monash University 4University of California, Merced 5Yonsei Unive
- context_sentence: Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant performance gains on natural language and high-level vision tasks.
- context_after: While the Transformer model mitigates the shortcomings of CNNs (i.e., limited receptive ﬁeld and in- adaptability to input content), its computational complex- ity grows quadratically with the spatial resolution, there- fore making it infeasible to apply to most image restora- tion tasks involving h

</details>

- **label**:
- **notes**:

## ho2:aioir_009:03

- source_title: Simple Baselines for Image Restoration

**Claim**

> Instead, the PSNR boosts 0.11 dB and 0.50 dB in SIDD and GoPro respectively.

**Evidence**

> Instead, the PSNR boosts 0.11 dB and 0.50 dB in SIDD and GoPro respectively.

<details>
<summary>context</summary>

- context_sentence: Instead, the PSNR boosts 0.11 dB and 0.50 dB in SIDD and GoPro respectively.
- context_after: The computational complexity 1 SIDD test on 256 × 256 patches avoid the inconsistent issue.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:09

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> In recent years, Transformer and its variants have been applied in many computer vision tasks and achieved impressive results in high-level vision (e.g., image classification [2, 4, 14], se- mantic segmentation [7, 55, 67], object detection [3, 13, 62], etc.) and low-level vision (e.g., image restoration [6, 11, 60], image synthesis [20, 21, 64], etc.).

**Evidence**

> In recent years, Transformer and its variants have been applied in many computer vision tasks and achieved impressive results in high-level vision (e.g., image classification [2, 4, 14], se- mantic segmentation [7, 55, 67], object detection [3, 13, 62], etc.) and low-level vision (e.g., image restoration [6, 11, 60], image synthesis [20, 21, 64], etc.).

<details>
<summary>context</summary>

- context_before: Vision Transformer The natural language processing model, Transformer, is proposed in [46] for machine translation.
- context_sentence: In recent years, Transformer and its variants have been applied in many computer vision tasks and achieved impressive results in high-level vision (e.g., image classification [2, 4, 14], se- mantic segmentation [7, 55, 67], object detection [3, 13, 62], etc.) and low-level vision (e.g., image restor
- context_after: For example, Xu et al.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:07

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Similarly, skip connection based approaches have been shown to be effective for restoration due to speciﬁc focus on learning residual signals [24, 48, 92, 106].

**Evidence**

> Similarly, skip connection based approaches have been shown to be effective for restoration due to speciﬁc focus on learning residual signals [24, 48, 92, 106].

<details>
<summary>context</summary>

- context_before: Among convolutional designs, encoder-decoder based U- Net architectures [3, 14, 39, 80, 90, 93, 99] have been pre- dominantly studied for restoration due to their hierarchical multi-scale representation while remaining computationally efﬁcient.
- context_sentence: Similarly, skip connection based approaches have been shown to be effective for restoration due to speciﬁc focus on learning residual signals [24, 48, 92, 106].
- context_after: Spatial and channel attention modules have also been incorporated to selectively attend to relevant information [43,92,93].

</details>

- **label**:
- **notes**:

## ho2:aioir_006:06

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Notably, on the SIDD dataset our Restormer obtains PSNR gains of 0.3 dB and 0.25 dB over the previous best CNN method MIRNet [92] and Transformer model Uformer [80], respec- tively.

**Evidence**

> Notably, on the SIDD dataset our Restormer obtains PSNR gains of 0.3 dB and 0.25 dB over the previous best CNN method MIRNet [92] and Transformer model Uformer [80], respec- tively.

<details>
<summary>context</summary>

- context_before: Table 6 shows that our method is the only one surpassing 40 dB PSNR on both datasets.
- context_sentence: Notably, on the SIDD dataset our Restormer obtains PSNR gains of 0.3 dB and 0.25 dB over the previous best CNN method MIRNet [92] and Transformer model Uformer [80], respec- tively.
- context_after: Fig.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:07

- source_title: Simple Baselines for Image Restoration

**Claim**

> The performance stays comparable on SIDD (from 39.73 dB to 39.71 dB) which is consistent with the conclusion of [23], yet it brings 0.21 dB performance gain (31.90 dB to 32.11 dB) on GoPro.

**Evidence**

> The performance stays comparable on SIDD (from 39.73 dB to 39.71 dB) which is consistent with the conclusion of [23], yet it brings 0.21 dB performance gain (31.90 dB to 32.11 dB) on GoPro.

<details>
<summary>context</summary>

- context_sentence: The performance stays comparable on SIDD (from 39.73 dB to 39.71 dB) which is consistent with the conclusion of [23], yet it brings 0.21 dB performance gain (31.90 dB to 32.11 dB) on GoPro.
- context_after: In short, we.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:27

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.

**Evidence**

> GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.

<details>
<summary>context</summary>

- context_before: The top sample comes from SIDD while the bottom one is from DND.
- context_sentence: GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.
- context_after: [42] 29.08 0.914 25.73 0.874 32.51 0.841 27.87 0.827 DeblurGAN [27] 28.70 0.858 24.51 0.871 33.79 0.903 27.97 0.834 Xu et al.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:25

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> These results show that our multi-scale restoration modulator truly helps to recover restoration details with little computation cost.

**Evidence**

> These results show that our multi-scale restoration modulator truly helps to recover restoration details with little computation cost.

<details>
<summary>context</summary>

- context_before: Compared with (d), the image restored by Uformer w/ Modulator (e) is closer to the target with more details. image.
- context_sentence: These results show that our multi-scale restoration modulator truly helps to recover restoration details with little computation cost.
- context_after: One possible explanation is that adding modulators at each stage of the decoder enables a ﬂexible ad- justment of the feature maps that boosts the performance for restoring details.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:26

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> It signiﬁcantly reduces the computational complexity on high resolution feature map while capturing local context.

**Evidence**

> It signiﬁcantly reduces the computational complexity on high resolution feature map while capturing local context.

<details>
<summary>context</summary>

- context_before: First, we introduce a novel locally-enhanced window (LeWin) Transformer block, which performs non- overlapping window-based self-attention instead of global self-attention.
- context_sentence: It signiﬁcantly reduces the computational complexity on high resolution feature map while capturing local context.
- context_after: Second, we propose a learnable multi-scale restoration modulator in the form of a multi-scale spatial bias to adjust features in multiple layers of the Uformer decoder.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:11

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> This is to show that content-adaptive prompting via prompt block is also useful for single-task networks.

**Evidence**

> This is to show that content-adaptive prompting via prompt block is also useful for single-task networks.

<details>
<summary>context</summary>

- context_before: BSD68 [41] Urban100 [22] Method σ = 15 σ = 25 σ = 50 σ = 15 σ = 25 σ = 50 CBM3D [11] 33.50/0.922 30.69/0.868 27.36/0.763 33.93/0.941 31.36/0.909 27.93/0.840 DnCNN [74] 33.89/0.930 31.23/0.883 27.92/0.789 32.98/0.931 30.81/0.902 27.59/0.833 IRCNN [75] 33.87/0.929 31.18/0.882 27.88/0.790 27.59/0.833 3
- context_sentence: This is to show that content-adaptive prompting via prompt block is also useful for single-task networks.
- context_after: Table 2 presents dehazing results.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:01

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Method Ilu = I Ilu = I./L Ilu = I ⊙¯L +Flu PSNR 28.86 28.97 29.26 29.84 SSIM 0.868 0.868 0.870 0.877 Params (M) 1.34 1.61 1.61 1.61 FLOPS (G) 13.38 14.01 14.01 15.57 (b) Ablation of the proposed ORF.

**Evidence**

> Method Ilu = I Ilu = I./L Ilu = I ⊙¯L +Flu PSNR 28.86 28.97 29.26 29.84 SSIM 0.868 0.868 0.870 0.877 Params (M) 1.34 1.61 1.61 1.61 FLOPS (G) 13.38 14.01 14.01 15.57 (b) Ablation of the proposed ORF.

<details>
<summary>context</summary>

- context_before: Baseline-1 ORF IG-MSA PSNR SSIM Params (M) FLOPS (G) ✓ 26.47 0.843 1.01 9.18 ✓ ✓ 27.92 0.857 1.27 11.37 ✓ ✓ 28.86 0.868 1.34 13.38 ✓ ✓ ✓ 29.84 0.877 1.61 15.57 (a) Break-down ablation to higher performance.
- context_sentence: Method Ilu = I Ilu = I./L Ilu = I ⊙¯L +Flu PSNR 28.86 28.97 29.26 29.84 SSIM 0.868 0.868 0.870 0.877 Params (M) 1.34 1.61 1.61 1.61 FLOPS (G) 13.38 14.01 14.01 15.57 (b) Ablation of the proposed ORF.
- context_after: Method Baseline-2 G-MSA W-MSA IG-MSA PSNR 27.92 28.43 28.65 29.84 SSIM 0.857 0.841 0.845 0.877 Params (M) 1.27 1.61 1.61 1.61 FLOPS (G) 11.37 17.65 16.43 15.57 (c) Ablation of self-attention schemes.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:06

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> When we respectively apply ORF and IG-MSA, baseline-1 achieves 1.45 and 2.39 dB improvements.

**Evidence**

> When we respectively apply ORF and IG-MSA, baseline-1 achieves 1.45 and 2.39 dB improvements.

<details>
<summary>context</summary>

- context_before: Baseline-1 is derived by re- moving ORF and IG-MSA from Retinexformer.
- context_sentence: When we respectively apply ORF and IG-MSA, baseline-1 achieves 1.45 and 2.39 dB improvements.
- context_after: When jointly exploiting the two techniques, baseline-1 gains by 3.37 dB.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:01

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> When averaged across different restoration tasks, our algorithm yields 0.86 dB performance gain over the previous best method AirNet [29], and 2.08 dB over the second best approach DL [16].

**Evidence**

> When averaged across different restoration tasks, our algorithm yields 0.86 dB performance gain over the previous best method AirNet [29], and 2.08 dB over the second best approach DL [16].

<details>
<summary>context</summary>

- context_before: Results are reported in Table 1.
- context_sentence: When averaged across different restoration tasks, our algorithm yields 0.86 dB performance gain over the previous best method AirNet [29], and 2.08 dB over the second best approach DL [16].
- context_after: Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:08

- source_title: Simple Baselines for Image Restoration

**Claim**

> Moreover, we achieve SOTA result (40.15 dB) on the online benchmark, exceed previous top-ranked methods 0.23 dB.

**Evidence**

> Moreover, we achieve SOTA result (40.15 dB) on the online benchmark, exceed previous top-ranked methods 0.23 dB.

<details>
<summary>context</summary>

- context_before: Our proposed baselines can restore more fine details compared to other methods.
- context_sentence: Moreover, we achieve SOTA result (40.15 dB) on the online benchmark, exceed previous top-ranked methods 0.23 dB.
- context_after: Image Deblurring We compare the deblurring results of SOTA methods on GoPro[26] dataset, flip and rotate augmentations are adopted.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:13

- source_title: Simple Baselines for Image Restoration

**Claim**

> [39] reduces the memory and time complexity of self-attention[34] by channelwise attention map rather than spatialwise.

**Evidence**

> [39] reduces the memory and time complexity of self-attention[34] by channelwise attention map rather than spatialwise.

<details>
<summary>context</summary>

- context_before: Intra-block Complexity There are numerous different intra-block design schemes, we pick a few examples here.
- context_sentence: [39] reduces the memory and time complexity of self-attention[34] by channelwise attention map rather than spatialwise.
- context_after: Besides, gated linear units[10] and depthwise convolution are adopted in the feed-forward network.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:23

- source_title: Simple Baselines for Image Restoration

**Claim**

> As an alternative, we reduce the learning rate (lr) by a factor of 10 to make the model trainable.

**Evidence**

> As an alternative, we reduce the learning rate (lr) by a factor of 10 to make the model trainable.

<details>
<summary>context</summary>

- context_before: We find that the training of PlainNet is unstable under the default settings.
- context_sentence: As an alternative, we reduce the learning rate (lr) by a factor of 10 to make the model trainable.
- context_after: This issue is solved by introducing Layer Normalization (LN): the learning rate can be increased from 1e−4 to 1e−3 with a more stable training process.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:23

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> 3.1.2 Prompt Interaction Module (PIM) The primary goal of PIM is to enable interaction between the input features Fl and prompts P for a guided restoration.

**Evidence**

> 3.1.2 Prompt Interaction Module (PIM) The primary goal of PIM is to enable interaction between the input features Fl and prompts P for a guided restoration.

<details>
<summary>context</summary>

- context_before: Therefore, we apply the bilinear upsampling operation to upscale the prompt components to the same size as the incoming input features.
- context_sentence: 3.1.2 Prompt Interaction Module (PIM) The primary goal of PIM is to enable interaction between the input features Fl and prompts P for a guided restoration.
- context_after: In PIM, we concatenate the generated prompts with the input features along the channel dimension.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:25

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convolution (that reduces channels by half) af- ter concatenation operation.

**Evidence**

> To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convolution (that reduces channels by half) af- ter concatenation operation.

<details>
<summary>context</summary>

- context_before: Design choices for decoder at level-1.
- context_sentence: To aggregate en- coder features with the decoder at level-1, we do not em- ploy 1×1 convolution (that reduces channels by half) af- ter concatenation operation.
- context_after: It is helpful in preserving ﬁne textural details coming from the encoder, as shown in Ta- ble 8.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:23

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> These design choices yield quality improvements as we shall see in the experiment section (Sec.

**Evidence**

> Table 7-10 show that our contributions yield quality performance improvements.

<details>
<summary>context</summary>

- context_before: FLOPs and inference time are computed on image size 256×256.
- context_sentence: Table 7-10 show that our contributions yield quality performance improvements.
- context_after: Next, we describe the inﬂuence of each component individually.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:09

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Deep learning-based methods have significantly improved image restora- tion performance, however, they have limited generalization ability to different degradation types and levels.

**Evidence**

> In our case, the embeddings for each task are better clus- tered, showing the effectiveness of prompt tokens to learn discriminative degradation context that helps in restoration.

<details>
<summary>context</summary>

- context_before: Distinct colors denote dif- ferent degradation types.
- context_sentence: In our case, the embeddings for each task are better clus- tered, showing the effectiveness of prompt tokens to learn discriminative degradation context that helps in restoration.
- context_after: 2.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:15

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> We also compare the results of Uformer-B with/without the modulator on SIDD and SPAD, and the comparisons indicate that the proposed modulator introduces 0.03 dB improvement (SIDD)/0.41 dB improve- ment (SPAD).

**Evidence**

> We also compare the results of Uformer-B with/without the modulator on SIDD and SPAD, and the comparisons indicate that the proposed modulator introduces 0.03 dB improvement (SIDD)/0.41 dB improve- ment (SPAD).

<details>
<summary>context</summary>

- context_before: For deblurring, we observe that w/ modulator can bring a performance im- provement of 0.46 dB, which reveals the effectiveness of the modulator for deblurring.
- context_sentence: We also compare the results of Uformer-B with/without the modulator on SIDD and SPAD, and the comparisons indicate that the proposed modulator introduces 0.03 dB improvement (SIDD)/0.41 dB improve- ment (SPAD).
- context_after: In Figure 4, we have provided visual com- parisons of Uformer w/ and wo/ the modulator.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:16

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> 6 (bottom row) shows that our Restormer gener- ates clean image without compromising ﬁne texture.

**Evidence**

> 6 (bottom row) shows that our Restormer gener- ates clean image without compromising ﬁne texture.

<details>
<summary>context</summary>

- context_before: Fig.
- context_sentence: 6 (bottom row) shows that our Restormer gener- ates clean image without compromising ﬁne texture.
- context_after: 4.5.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:21

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> They overlook the esti- mation error on the illumination map, i.e., ˆL in Eq.

**Evidence**

> They overlook the esti- mation error on the illumination map, i.e., ˆL in Eq.

<details>
<summary>context</summary>

- context_before: (2).
- context_sentence: They overlook the esti- mation error on the illumination map, i.e., ˆL in Eq.
- context_after: (2), thus easily leading to under-/over-exposure and color distortion during the light up process.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:28

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> These results show that our multi-scale restoration modulator truly helps to recover restoration details with little computation cost.

**Evidence**

> These results show that our multi-scale restoration modulator truly helps to recover restoration details with little computation cost.

<details>
<summary>context</summary>

- context_before: Compared with (d), the image restored by Uformer w/ Modulator (e) is closer to the target with more details. image.
- context_sentence: These results show that our multi-scale restoration modulator truly helps to recover restoration details with little computation cost.
- context_after: One possible explanation is that adding modulators at each stage of the decoder enables a ﬂexible ad- justment of the feature maps that boosts the performance for restoring details.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:12

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> It uses two 1×1 convolutions, one to expand the feature channels (usually by factor γ=4) and second to reduce channels back to the original input dimension.

**Evidence**

> It uses two 1×1 convolutions, one to expand the feature channels (usually by factor γ=4) and second to reduce channels back to the original input dimension.

<details>
<summary>context</summary>

- context_before: Gated-Dconv Feed-Forward Network To transform features, the regular feed-forward network (FN) [17,77] operates on each pixel location separately and identically.
- context_sentence: It uses two 1×1 convolutions, one to expand the feature channels (usually by factor γ=4) and second to reduce channels back to the original input dimension.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:28

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant performance gains on natural language and high-level vision tasks.

**Evidence**

> Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant performance gains on natural language and high-level vision tasks.

<details>
<summary>context</summary>

- context_before: Restormer: Efﬁcient Transformer for High-Resolution Image Restoration Syed Waqas Zamir1 Aditya Arora1 Salman Khan2 Munawar Hayat3 Fahad Shahbaz Khan2 Ming-Hsuan Yang4,5,6 1Inception Institute of AI 2Mohamed bin Zayed University of AI 3Monash University 4University of California, Merced 5Yonsei Unive
- context_sentence: Recently, another class of neural architectures, Transformers, have shown signiﬁ- cant performance gains on natural language and high-level vision tasks.
- context_after: While the Transformer model mitigates the shortcomings of CNNs (i.e., limited receptive ﬁeld and in- adaptability to input content), its computational complex- ity grows quadratically with the spatial resolution, there- fore making it infeasible to apply to most image restora- tion tasks involving h

</details>

- **label**:
- **notes**:

## ho2:aioir_006:05

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> FLOPs Params PSNR Network Component (B) (M) σ=15 σ=25 σ=50 Baseline (a) UNet with Resblocks [45] 83.4 24.53 34.42 32.18 29.11 Multi-head (b) MTA + FN [77] 83.7 24.84 34.66 32.39 29.28 attention (c) MDTA + FN [77] 85.3 25.02 34.72 32.48 29.43 Feed-forward (d) MTA + GFN 83.5 24.79 34.70 32.43 32.40 network (e) MTA + DFN 85.8 25.08 34.68 32.45 29.42 (f) MTA + GDFN 86.2 25.12 34.77 32.56 29.54 Overall (g) MDTA + GDFN 87.7 25.31 34.82 32.61 29.62 transformer-based network SwinIR [44], as shown in Ta- ble 4.

**Evidence**

> FLOPs Params PSNR Network Component (B) (M) σ=15 σ=25 σ=50 Baseline (a) UNet with Resblocks [45] 83.4 24.53 34.42 32.18 29.11 Multi-head (b) MTA + FN [77] 83.7 24.84 34.66 32.39 29.28 attention (c) MDTA + FN [77] 85.3 25.02 34.72 32.48 29.43 Feed-forward (d) MTA + GFN 83.5 24.79 34.70 32.43 32.40 network (e) MTA + DFN 85.8 25.08 34.68 32.45 29.42 (f) MTA + GDFN 86.2 25.12 34.77 32.56 29.54 Overall (g) MDTA + GDFN 87.7 25.31 34.82 32.61 29.62 transformer-based network SwinIR [44], as shown in Ta- ble 4.

<details>
<summary>context</summary>

- context_before: PSNR is computed on a high-resolution Urban100 dataset [29].
- context_sentence: FLOPs Params PSNR Network Component (B) (M) σ=15 σ=25 σ=50 Baseline (a) UNet with Resblocks [45] 83.4 24.53 34.42 32.18 29.11 Multi-head (b) MTA + FN [77] 83.7 24.84 34.66 32.39 29.28 attention (c) MDTA + FN [77] 85.3 25.02 34.72 32.48 29.43 Feed-forward (d) MTA + GFN 83.5 24.79 34.70 32.43 32.40 ne
- context_after: Similar performance gains can be observed for the Gaussian color denoising in Table 5.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:24

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> The concatenation operation is followed by a 1×1 convolution to reduce channels (by half) at all levels, except the top one.

**Evidence**

> The concatenation operation is followed by a 1×1 convolution to reduce channels (by half) at all levels, except the top one.

<details>
<summary>context</summary>

- context_before: To assist the recovery process, the encoder features are concatenated with the decoder features via skip connections [66].
- context_sentence: The concatenation operation is followed by a 1×1 convolution to reduce channels (by half) at all levels, except the top one.
- context_after: At level-1, we let Transformer blocks to aggregate the low-level image features of the encoder with the high-level features of the decoder.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:03

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> When compared with the recent best method SNR-Net, our method achieves 0.55, 1.32, 1.53, 1.57, 0.66, 0.33, 1.18, and 1.13 dB improvements on LOL-v1, LOL-v2-real, LOL- v2-synthetic, SID, SMID, SDSD-indoor, SDSD-outdoor, and FiveK datasets.

**Evidence**

> When compared with the recent best method SNR-Net, our method achieves 0.55, 1.32, 1.53, 1.57, 0.66, 0.33, 1.18, and 1.13 dB improvements on LOL-v1, LOL-v2-real, LOL- v2-synthetic, SID, SMID, SDSD-indoor, SDSD-outdoor, and FiveK datasets.

<details>
<summary>context</summary>

- context_before: Results on the FiveK [5] dataset with sRGB output mode. requiring moderate computational and memory costs.
- context_sentence: When compared with the recent best method SNR-Net, our method achieves 0.55, 1.32, 1.53, 1.57, 0.66, 0.33, 1.18, and 1.13 dB improvements on LOL-v1, LOL-v2-real, LOL- v2-synthetic, SID, SMID, SDSD-indoor, SDSD-outdoor, and FiveK datasets.
- context_after: However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:21

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Ex- tensive experiments demonstrate that Uformer achieves state- of-the art performance on several tasks, including denois- ing, motion deblurring, defocus deblurring, and deraining.

**Evidence**

> Ex- tensive experiments demonstrate that Uformer achieves state- of-the art performance on several tasks, including denois- ing, motion deblurring, defocus deblurring, and deraining.

<details>
<summary>context</summary>

- context_before: To handle various image restoration degradation and en- hance restoration quality, we propose a learnable multi-scale restoration modulator inserted into the Uformer decoder.
- context_sentence: Ex- tensive experiments demonstrate that Uformer achieves state- of-the art performance on several tasks, including denois- ing, motion deblurring, defocus deblurring, and deraining.
- context_after: Uformer also surpasses the UNet family by a large margin with less computation cost and fewer model parameters.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:05

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> We observe that Uformer-T achieves 39.66 dB and outperforms UNet- T by 0.04 dB with fewer parameters and less computation.

**Evidence**

> We observe that Uformer-T achieves 39.66 dB and outperforms UNet- T by 0.04 dB with fewer parameters and less computation.

<details>
<summary>context</summary>

- context_before: Table 5 reports the comparison results.
- context_sentence: We observe that Uformer-T achieves 39.66 dB and outperforms UNet- T by 0.04 dB with fewer parameters and less computation.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:20

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Comprehensive quantitative and qualitative experiments demonstrate that our Retinexformer significantly outperforms state-of-the-art methods on thir- teen benchmarks.

**Evidence**

> Comprehensive quantitative and qualitative experiments demonstrate that our Retinexformer significantly outperforms state-of-the-art methods on thir- teen benchmarks.

<details>
<summary>context</summary>

- context_sentence: Comprehensive quantitative and qualitative experiments demonstrate that our Retinexformer significantly outperforms state-of-the-art methods on thir- teen benchmarks.
- context_after: The user study and application on low- light object detection also reveal the latent practical values of our method.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:18

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> • Extensive experiments show that Uformer establishes new state-of-the-arts on various datasets for image restoration tasks.

**Evidence**

> • Extensive experiments show that Uformer establishes new state-of-the-arts on various datasets for image restoration tasks.

<details>
<summary>context</summary>

- context_before: Uformer is built on the basic LeWin Transformer block that is both efﬁcient and effective. • We present an extra light-weight learnable multi-scale restoration modulator to adjust on multi-scale features.
- context_sentence: This simple design signiﬁcantly improves the restora- tion quality. • Extensive experiments show that Uformer establishes new state-of-the-arts on various datasets for image restoration tasks.
- context_after: 2.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:27

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Transformers have shown state-of- the-art performance on natural language tasks [10,19,49,62] and on high-level vision problems [11,17,76,78].

**Evidence**

> Transformers have shown state-of- the-art performance on natural language tasks [10,19,49,62] and on high-level vision problems [11,17,76,78].

<details>
<summary>context</summary>

- context_before: Self-attention is a core component in Transformer mod- els [34, 77] but with a unique implementation, i.e., multi- head SA that is optimized for parallelization and effective representation learning.
- context_sentence: Transformers have shown state-of- the-art performance on natural language tasks [10,19,49,62] and on high-level vision problems [11,17,76,78].

</details>

- **label**:
- **notes**:

## ho2:aioir_007:08

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Our Uformer outperforms other methods by at least 0.23 dB and 0.36 dB on RealBlur-R and RealBlur-J, respectively, showing a strong generalization ability.

**Evidence**

> Our Uformer outperforms other methods by at least 0.23 dB and 0.36 dB on RealBlur-R and RealBlur-J, respectively, showing a strong generalization ability.

<details>
<summary>context</summary>

- context_before: As for real-world deblurring, the causes of blur are compli- cated so the task is usually more challenging.
- context_sentence: Our Uformer outperforms other methods by at least 0.23 dB and 0.36 dB on RealBlur-R and RealBlur-J, respectively, showing a strong generalization ability.
- context_after: Besides, we show some visual results in Figure 6.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:01

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Com- pared to the Transformer model Uformer [80], our method provides a substantial gain of 1.01 dB PSNR.

**Evidence**

> Com- pared to the Transformer model Uformer [80], our method provides a substantial gain of 1.01 dB PSNR.

<details>
<summary>context</summary>

- context_sentence: Com- pared to the Transformer model Uformer [80], our method provides a substantial gain of 1.01 dB PSNR.
- context_after: Figure 5 il- lustrates that our method is more effective in removing spa- tially varying defocus blur than other approaches.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:03

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> On Urban dataset [29] for noise level 50, Restormer yields 0.41 dB gain over CNN- based DRUNet [99], and 0.2 dB over Transformer model SwinIR [44].

**Evidence**

> On Urban dataset [29] for noise level 50, Restormer yields 0.41 dB gain over CNN- based DRUNet [99], and 0.2 dB over Transformer model SwinIR [44].

<details>
<summary>context</summary>

- context_before: Our Restormer demonstrates favorable performance among both categories of methods.
- context_sentence: On Urban dataset [29] for noise level 50, Restormer yields 0.41 dB gain over CNN- based DRUNet [99], and 0.2 dB over Transformer model SwinIR [44].

</details>

- **label**:
- **notes**:

## ho2:aioir_010:11

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Our Retinexformer significantly outperforms state-of- the-art Retinex-based deep learning methods including DUPE (DeepUPE [49]), ReNet (RetinexNet [54]), KinD [66], and RUAS [30] on six low-light image enhancement benchmarks.

**Evidence**

> Exten- sive quantitative and qualitative experiments show that our Retinexformer dramatically outperforms SOTA methods on thirteen datasets.

<details>
<summary>context</summary>

- context_before: Finally, our Retinexformer is derived by plugging IGT into ORF.
- context_sentence: Exten- sive quantitative and qualitative experiments show that our Retinexformer dramatically outperforms SOTA methods on thirteen datasets.
- context_after: The results of user study and low-light de- tection also demonstrate the practical values of our method.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:17

- source_title: Simple Baselines for Image Restoration

**Claim**

> Differently, [7,25] adopt the single-stage design and achieve competitive results, but they introduce complicated connections between various sized feature maps.

**Evidence**

> Differently, [7,25] adopt the single-stage design and achieve competitive results, but they introduce complicated connections between various sized feature maps.

<details>
<summary>context</summary>

- context_before: This design is based on the assumption that breaking down the difficult image restoration task into several subtasks contributes to performance.
- context_sentence: Differently, [7,25] adopt the single-stage design and achieve competitive results, but they introduce complicated connections between various sized feature maps.
- context_after: Some methods adopt the above strategies both, e.g.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:16

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Yet, Retinexformer only requires 1.4% and 6.2% Params, 0.2% and 10.9% FLOPS of IPT and Restormer.

**Evidence**

> Yet, Retinexformer only requires 1.4% and 6.2% Params, 0.2% and 10.9% FLOPS of IPT and Restormer.

<details>
<summary>context</summary>

- context_before: 1.
- context_sentence: Yet, Retinexformer only requires 1.4% and 6.2% Params, 0.2% and 10.9% FLOPS of IPT and Restormer.
- context_after: All these results clearly suggest the outstanding effec- tiveness and efficiency advantage of our Retinexformer.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:29

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context followed by 3×3 depth-wise con- volutions to encode channel-wise spatial context, yielding Q=W Q d W Q p Y, K=W K d W K p Y and V=W V d W V p Y.

**Evidence**

> It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context followed by 3×3 depth-wise con- volutions to encode channel-wise spatial context, yielding Q=W Q d W Q p Y, K=W K d W K p Y and V=W V d W V p Y.

<details>
<summary>context</summary>

- context_before: From a layer normalized tensor Y ∈R ˆ H× ˆ W × ˆ C, our MDTA ﬁrst generates query (Q), key (K) and value (V) projections, enriched with local context.
- context_sentence: It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context followed by 3×3 depth-wise con- volutions to encode channel-wise spatial context, yielding Q=W Q d W Q p Y, K=W K d W K p Y and V=W V d W V p Y.
- context_after: Where W (·) p is the 1×1 point-wise convolution and W (·) d is the 3×3 depth-wise convolution.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:19

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Specifically, SwinIR [35] uses windowed self-attention blocks along with convolutional layers to improve the efficiency of the model.

**Evidence**

> Specifically, SwinIR [35] uses windowed self-attention blocks along with convolutional layers to improve the efficiency of the model.

<details>
<summary>context</summary>

- context_before: To address this, some works have proposed efficient transformer architectures [33, 67, 35] to reduce the computational costs.
- context_sentence: Specifically, SwinIR [35] uses windowed self-attention blocks along with convolutional layers to improve the efficiency of the model.
- context_after: Restormer [67] uses multi-depth convolution head attention to reduce the number of operations.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:05

- source_title: Simple Baselines for Image Restoration

**Claim**

> The larger learning rate brings sig- nificant performance gain: +0.44 dB (39.29 dB to 39.73 dB) on SIDD[1], +3.39 dB (28.51 dB to 31.90 dB) on GoPro[26] dataset.

**Evidence**

> The larger learning rate brings sig- nificant performance gain: +0.44 dB (39.29 dB to 39.73 dB) on SIDD[1], +3.39 dB (28.51 dB to 31.90 dB) on GoPro[26] dataset.

<details>
<summary>context</summary>

- context_sentence: The larger learning rate brings sig- nificant performance gain: +0.44 dB (39.29 dB to 39.73 dB) on SIDD[1], +3.39 dB (28.51 dB to 31.90 dB) on GoPro[26] dataset.
- context_after: To sum up, we add Layer Normalization to the plain block as it can stabilize the training process.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:12

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> We set ¯L as a three-channel RGB tensor instead of a single-channel one like [15, 18] to improve its representation capacity in sim- ulating the nonlinearity across RGB channels for color en- hancement.

**Evidence**

> We set ¯L as a three-channel RGB tensor instead of a single-channel one like [15, 18] to improve its representation capacity in sim- ulating the nonlinearity across RGB channels for color en- hancement.

<details>
<summary>context</summary>

- context_before: Then E uses a conv1×1 to aggregate Flu to produce the light-up map ¯L ∈RH×W ×3.
- context_sentence: We set ¯L as a three-channel RGB tensor instead of a single-channel one like [15, 18] to improve its representation capacity in sim- ulating the nonlinearity across RGB channels for color en- hancement.
- context_after: Then ¯L is used to light up I in Eq.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:11

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> We adopt the commonly-used PSNR and SSIM [61] metrics to evaluate the restoration perfor- mance.

**Evidence**

> We adopt the commonly-used PSNR and SSIM [61] metrics to evaluate the restoration perfor- mance.

<details>
<summary>context</summary>

- context_before: Evaluation metrics.
- context_sentence: We adopt the commonly-used PSNR and SSIM [61] metrics to evaluate the restoration perfor- mance.
- context_after: These metrics are calculated in the RGB color space except for deraining where we evaluate the PSNR and SSIM on the Y channel in the YCbCr color space, following the previous work [57].

</details>

- **label**:
- **notes**:

## ho2:aioir_006:13

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> In progressive learning [28], we reduce batch size (as patch size increases) to have similar time per optimization step as of ﬁxed patch training.

**Evidence**

> In progressive learning [28], we reduce batch size (as patch size increases) to have similar time per optimization step as of ﬁxed patch training.

<details>
<summary>context</summary>

- context_before: Results of training Restormer on ﬁxed patch size and progressively large patch sizes.
- context_sentence: In progressive learning [28], we reduce batch size (as patch size increases) to have similar time per optimization step as of ﬁxed patch training.
- context_after: Patch Size PSNR (σ=50) Train Time (h) Fixed (1282) 29.71 22.5 Progressive (1282 to 3842) 29.78 23.1 Table 10.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:17

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> We adopt the peak signal-to-noise ratio (PSNR) and structural similarity (SSIM) [51] as the evaluation metrics.

**Evidence**

> We adopt the peak signal-to-noise ratio (PSNR) and structural similarity (SSIM) [51] as the evaluation metrics.

<details>
<summary>context</summary>

- context_sentence: We adopt the peak signal-to-noise ratio (PSNR) and structural similarity (SSIM) [51] as the evaluation metrics.
- context_after: 4.2.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:26

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Com- pared to the Transformer model Uformer [80], our method provides a substantial gain of 1.01 dB PSNR.

**Evidence**

> Com- pared to the Transformer model Uformer [80], our method provides a substantial gain of 1.01 dB PSNR.

<details>
<summary>context</summary>

- context_sentence: Com- pared to the Transformer model Uformer [80], our method provides a substantial gain of 1.01 dB PSNR.
- context_after: Figure 5 il- lustrates that our method is more effective in removing spa- tially varying defocus blur than other approaches.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:20

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Since the proposed GDFN performs more operations as compared to the regu- lar FN [17], we reduce the expansion ratio γ so as to have similar parameters and compute burden.

**Evidence**

> Since the proposed GDFN performs more operations as compared to the regu- lar FN [17], we reduce the expansion ratio γ so as to have similar parameters and compute burden.

<details>
<summary>context</summary>

- context_before: That is, GDFN offers a distinct role compared to MDTA (focused on enriching features with contextual information).
- context_sentence: Since the proposed GDFN performs more operations as compared to the regu- lar FN [17], we reduce the expansion ratio γ so as to have similar parameters and compute burden.
- context_after: 3.3.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:19

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> In ad- dition, these CNN-based methods also show limitations in capturing long-range dependencies of different regions.

**Evidence**

> In ad- dition, these CNN-based methods also show limitations in capturing long-range dependencies of different regions.

<details>
<summary>context</summary>

- context_before: Nonetheless, DeepUPE does not consider the corruption factors, leading to amplified noise and color distortion when lighting up under-exposed photos.
- context_sentence: In ad- dition, these CNN-based methods also show limitations in capturing long-range dependencies of different regions.
- context_after: 2.2.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:13

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> 4 show that PromptIR effectively removes haze from the input images, and generates cleaner results than AirNet [29].

**Evidence**

> 4 show that PromptIR effectively removes haze from the input images, and generates cleaner results than AirNet [29].

<details>
<summary>context</summary>

- context_before: The visual examples provided in Fig.
- context_sentence: 4 show that PromptIR effectively removes haze from the input images, and generates cleaner results than AirNet [29].

</details>

- **label**:
- **notes**:

## ho2:aioir_009:10

- source_title: Simple Baselines for Image Restoration

**Claim**

> In addition, this work has the potential to influence fu- ture computer vision model design, as we demonstrate that nonlinear activation functions are not necessary to achieve SOTA performance.

**Evidence**

> In addition, this work has the potential to influence fu- ture computer vision model design, as we demonstrate that nonlinear activation functions are not necessary to achieve SOTA performance.

<details>
<summary>context</summary>

- context_before: Our proposed baselines may facilitate the researchers to evaluate their ideas.
- context_sentence: In addition, this work has the potential to influence fu- ture computer vision model design, as we demonstrate that nonlinear activation functions are not necessary to achieve SOTA performance.
- context_after: Acknowledgements: This research was supported by National Key R&D Pro- gram of China (No.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:18

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> We train models with AdamW optimizer (β1=0.9, β2=0.999, weight decay 1e−4) and L1 loss for 300K iterations with the initial learning rate 3e−4 gradually reduced to 1e−6 with the cosine annealing [51].

**Evidence**

> We train models with AdamW optimizer (β1=0.9, β2=0.999, weight decay 1e−4) and L1 loss for 300K iterations with the initial learning rate 3e−4 gradually reduced to 1e−6 with the cosine annealing [51].

<details>
<summary>context</summary>

- context_before: The channel expansion factor in GDFN is γ=2.66.
- context_sentence: We train models with AdamW optimizer (β1=0.9, β2=0.999, weight decay 1e−4) and L1 loss for 300K iterations with the initial learning rate 3e−4 gradually reduced to 1e−6 with the cosine annealing [51].
- context_after: For pro- gressive learning, we start training with patch size 128×128 and batch size 64.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:16

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> When averaged across different tasks, our PromptIR provides a significant gain of 0.86 dB over the previous all-in-one method AirNet [29].

**Evidence**

> When averaged across different tasks, our PromptIR provides a significant gain of 0.86 dB over the previous all-in-one method AirNet [29].

<details>
<summary>context</summary>

- context_before: Table 1: Comparisons under All-in-one restoration setting: single model trained on a combined set of images originating from different degradation types.
- context_sentence: When averaged across different tasks, our PromptIR provides a significant gain of 0.86 dB over the previous all-in-one method AirNet [29].
- context_after: Method Dehazing Deraining Denoising on BSD68 dataset [41]) Average on SOTS [31] on Rain100L [16] σ = 15 σ = 25 σ = 50 BRDNet [51] 23.23/0.895 27.42/0.895 32.26/0.898 29.76/0.836 26.34/0.836 27.80/0.843 LPNet [17] 20.84/0.828 24.88/0.784 26.47/0.7782 24.77/0.748 21.26/0.552 23.64/0.738 FDGAN [14] 24.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:13

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> The training objective is to minimize the mean absolute error (MAE) between the enhanced image and ground truth.

**Evidence**

> The training objective is to minimize the mean absolute error (MAE) between the enhanced image and ground truth.

<details>
<summary>context</summary>

- context_before: The training data is augmented with random rotation and flipping.
- context_sentence: The training objective is to minimize the mean absolute error (MAE) between the enhanced image and ground truth.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:25

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Especially on SID [9], SDSD [48]-indoor, and LOL-v2 [59]-synthetic, the improvements are over 6 dB.

**Evidence**

> Especially on SID and SDSD datasets that are severely corrupted by noise and arti- facts, the improvements are over 6 dB, as plotted in Fig.

<details>
<summary>context</summary>

- context_before: 1.
- context_sentence: Especially on SID and SDSD datasets that are severely corrupted by noise and arti- facts, the improvements are over 6 dB, as plotted in Fig.
- context_after: 1.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:18

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> • Our comprehensive experiments demonstrate the dynamic adaptation behavior of PromptIR by achieving state-of-the-art performance on various image restoration tasks, including image denoising, deraining, and dehazing using only a unified PromptIR model.

**Evidence**

> • Our comprehensive experiments demonstrate the dynamic adaptation behavior of PromptIR by achieving state-of-the-art performance on various image restoration tasks, including image denoising, deraining, and dehazing using only a unified PromptIR model.

<details>
<summary>context</summary>

- context_sentence: • Our comprehensive experiments demonstrate the dynamic adaptation behavior of PromptIR by achieving state-of-the-art performance on various image restoration tasks, including image denoising, deraining, and dehazing using only a unified PromptIR model.
- context_after: 2 Related Works Multi-degradation Image Restoration: While single degradation image restoration methods [67, 47, 12, 68, 45, 75, 54, 43, 73] have received significant interest, multi-degradation image restoration is relatively under-explored in the literature.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:02

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset [29], Restormer achieves 0.37 dB gain over the previous best CNN-based method DRUNet [99], and 0.31 dB boost over the recent 7.

**Evidence**

> Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset [29], Restormer achieves 0.37 dB gain over the previous best CNN-based method DRUNet [99], and 0.31 dB boost over the recent 7.

<details>
<summary>context</summary>

- context_before: Our Restormer achieves state-of-the-art performance un- der both experimental settings on different datasets and noise levels.
- context_sentence: Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset [29], Restormer achieves 0.37 dB gain over the previous best CNN-based method DRUNet [99], and 0.31 dB boost over the recent 7.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:04

- source_title: Simple Baselines for Image Restoration

**Claim**

> We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].

**Evidence**

> We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].

<details>
<summary>context</summary>

- context_before: 16 GMACs of computational budget, gradient clip, and PSNR loss.
- context_sentence: We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].
- context_after: The training patch size is 256 × 256 and batch size is 32.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:06

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Model PSNR Airnet [29] 31.42 PromptIR (Ours) 31.65 Performance on spatially variant degradation.

**Evidence**

> Model PSNR Airnet [29] 31.42 PromptIR (Ours) 31.65 Performance on spatially variant degradation.

<details>
<summary>context</summary>

- context_before: BSD68 [41] Urban100 [22] Method PSNR PSNR Airnet [29] 13.64 13.72 PromptIR (Ours) 21.03 20.50 Table 8: Evaluation on Spatially Variant Degradation on BSD68 [41] test set.
- context_sentence: Model PSNR Airnet [29] 31.42 PromptIR (Ours) 31.65 Performance on spatially variant degradation.
- context_after: Here we evaluate PromptIR performance on images that are corrupted with varying degradations.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:21

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Interestingly, a model trained on the combination of rainy and noisy images achieves good performance, indicating a positive correlation between the deraining and denoising tasks.

**Evidence**

> Interestingly, a model trained on the combination of rainy and noisy images achieves good performance, indicating a positive correlation between the deraining and denoising tasks.

<details>
<summary>context</summary>

- context_before: Specifically, the presence of hazy images in the combined dataset seems to negatively affect the model.
- context_sentence: Interestingly, a model trained on the combination of rainy and noisy images achieves good performance, indicating a positive correlation between the deraining and denoising tasks.
- context_after: Such phenomenon is also observed in the AirNet work [29].

</details>

- **label**:
- **notes**:

## ho2:aioir_006:04

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> To reduce the com- putational loads, these methods either apply SA on small spatial windows of size 8×8 around each pixel [44, 80], or 1 arXiv:2111.09881v2 [cs.CV] 11 Mar 2022.

**Evidence**

> To reduce the com- putational loads, these methods either apply SA on small spatial windows of size 8×8 around each pixel [44, 80], or 1 arXiv:2111.09881v2  [cs.CV]  11 Mar 2022.

<details>
<summary>context</summary>

- context_before: Recently, few efforts have been made to tailor Transformers for image restoration tasks [13,44,80].
- context_sentence: To reduce the com- putational loads, these methods either apply SA on small spatial windows of size 8×8 around each pixel [44, 80], or 1 arXiv:2111.09881v2 [cs.CV] 11 Mar 2022.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:24

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.

**Evidence**

> GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.

<details>
<summary>context</summary>

- context_before: The top sample comes from SIDD while the bottom one is from DND.
- context_sentence: GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.
- context_after: [42] 29.08 0.914 25.73 0.874 32.51 0.841 27.87 0.827 DeblurGAN [27] 28.70 0.858 24.51 0.871 33.79 0.903 27.97 0.834 Xu et al.

</details>

- **label**:
- **notes**:

## ho2:aioir_006:30

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> The concatenation operation is followed by a 1×1 convolution to reduce channels (by half) at all levels, except the top one.

**Evidence**

> The concatenation operation is followed by a 1×1 convolution to reduce channels (by half) at all levels, except the top one.

<details>
<summary>context</summary>

- context_before: To assist the recovery process, the encoder features are concatenated with the decoder features via skip connections [66].
- context_sentence: The concatenation operation is followed by a 1×1 convolution to reduce channels (by half) at all levels, except the top one.
- context_after: At level-1, we let Transformer blocks to aggregate the low-level image features of the encoder with the high-level features of the decoder.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:04

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Our Retinexformer achieves the high- est result on average, 66.1 AP, which is 0.5 AP higher than the recent best self-supervised method SCI [37] and 0.8 AP higher than the recent best fully-supervised method SNR- Net [57].

**Evidence**

> Our Retinexformer achieves the high- est result on average, 66.1 AP, which is 0.5 AP higher than the recent best self-supervised method SCI [37] and 0.8 AP higher than the recent best fully-supervised method SNR- Net [57].

<details>
<summary>context</summary>

- context_before: 3b.
- context_sentence: Our Retinexformer achieves the high- est result on average, 66.1 AP, which is 0.5 AP higher than the recent best self-supervised method SCI [37] and 0.8 AP higher than the recent best fully-supervised method SNR- Net [57].
- context_after: Besides, Retinexformer yields the best results on five object categories: bicycle, boat, bottle, cat, and dog.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:24

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Further, it demonstrates that generating dynamic prompts conditioned on input content via PGM provides a favorable gain of 0.19 dB over the fixed prompt components.

**Evidence**

> Further, it demonstrates that generating dynamic prompts conditioned on input content via PGM provides a favorable gain of 0.19 dB over the fixed prompt components.

<details>
<summary>context</summary>

- context_before: Table 5 shows that the prompt block in our PromptIR network brings performance gains of 0.3 dB over the baseline [67].
- context_sentence: Further, it demonstrates that generating dynamic prompts conditioned on input content via PGM provides a favorable gain of 0.19 dB over the fixed prompt components.
- context_after: Position of prompt blocks.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:07

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Uformer-S achieves 39.77 dB and outperforms UNet-S by 0.12 dB with fewer parameters and a slightly higher com- putation cost.

**Evidence**

> Uformer-S achieves 39.77 dB and outperforms UNet-S by 0.12 dB with fewer parameters and a slightly higher com- putation cost.

<details>
<summary>context</summary>

- context_before: Effect of enhancing locality in different modules.
- context_sentence: Uformer-S achieves 39.77 dB and outperforms UNet-S by 0.12 dB with fewer parameters and a slightly higher com- putation cost.
- context_after: And Uformer-B achieves 39.89 dB which outperforms UNet-B by 0.18 dB.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:15

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Illumination-Guided Transformer Previous deep learning methods mainly rely on CNNs, showing limitations in capturing long-range dependencies.

**Evidence**

> Illumination-Guided Transformer Previous deep learning methods mainly rely on CNNs, showing limitations in capturing long-range dependencies.

<details>
<summary>context</summary>

- context_before: 3.2.
- context_sentence: Illumination-Guided Transformer Previous deep learning methods mainly rely on CNNs, showing limitations in capturing long-range dependencies.
- context_after: Some CNN-Transformer hybrid works like SNR-Net [57] only employ a global Transformer layer at the lowest resolu- tion of a U-shaped CNN due to the enormous computational complexity of global multi-head self-attention (MSA).

</details>

- **label**:
- **notes**:

## ho2:aioir_007:02

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Uformer also shows the potential on the defocus deblurring task [3] and outperforms the previous best model [51] by 1.04 dB.

**Evidence**

> Uformer also shows the potential on the defocus deblurring task [3] and outperforms the previous best model [51] by 1.04 dB.

<details>
<summary>context</summary>

- context_sentence: Uformer also shows the potential on the defocus deblurring task [3] and outperforms the previous best model [51] by 1.04 dB.
- context_after: Also, on the SPAD dataset [58] for deraining, it obtains 47.84 dB on PSNR, an improvement of 3.74 dB over the previous state-of-the-art method [44].

</details>

- **label**:
- **notes**:

## ho2:aioir_006:22

- source_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

**Claim**

> It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context followed by 3×3 depth-wise con- volutions to encode channel-wise spatial context, yielding Q=W Q d W Q p Y, K=W K d W K p Y and V=W V d W V p Y.

**Evidence**

> It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context followed by 3×3 depth-wise con- volutions to encode channel-wise spatial context, yielding Q=W Q d W Q p Y, K=W K d W K p Y and V=W V d W V p Y.

<details>
<summary>context</summary>

- context_before: From a layer normalized tensor Y ∈R ˆ H× ˆ W × ˆ C, our MDTA ﬁrst generates query (Q), key (K) and value (V) projections, enriched with local context.
- context_sentence: It is achieved by applying 1×1 convolutions to aggregate pixel-wise cross-channel context followed by 3×3 depth-wise con- volutions to encode channel-wise spatial context, yielding Q=W Q d W Q p Y, K=W K d W K p Y and V=W V d W V p Y.
- context_after: Where W (·) p is the 1×1 point-wise convolution and W (·) d is the 3×3 depth-wise convolution.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:02

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> Method Baseline-2 G-MSA W-MSA IG-MSA PSNR 27.92 28.43 28.65 29.84 SSIM 0.857 0.841 0.845 0.877 Params (M) 1.27 1.61 1.61 1.61 FLOPS (G) 11.37 17.65 16.43 15.57 (c) Ablation of self-attention schemes.

**Evidence**

> Method Baseline-2 G-MSA W-MSA IG-MSA PSNR 27.92 28.43 28.65 29.84 SSIM 0.857 0.841 0.845 0.877 Params (M) 1.27 1.61 1.61 1.61 FLOPS (G) 11.37 17.65 16.43 15.57 (c) Ablation of self-attention schemes.

<details>
<summary>context</summary>

- context_before: Method Ilu = I Ilu = I./L Ilu = I ⊙¯L +Flu PSNR 28.86 28.97 29.26 29.84 SSIM 0.868 0.868 0.870 0.877 Params (M) 1.34 1.61 1.61 1.61 FLOPS (G) 13.38 14.01 14.01 15.57 (b) Ablation of the proposed ORF.
- context_sentence: Method Baseline-2 G-MSA W-MSA IG-MSA PSNR 27.92 28.43 28.65 29.84 SSIM 0.857 0.841 0.845 0.877 Params (M) 1.27 1.61 1.61 1.61 FLOPS (G) 11.37 17.65 16.43 15.57 (c) Ablation of self-attention schemes.
- context_after: Table 4.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:25

- source_title: Simple Baselines for Image Restoration

**Claim**

> From the plain block, we add/replace components of SOTA meth- ods and verify how much performance gain do these components bring.

**Evidence**

> From the plain block, we add/replace components of SOTA meth- ods and verify how much performance gain do these components bring.

<details>
<summary>context</summary>

- context_before: To this end, we start with a plain block with the most common components, i.e. convolution, ReLU, and shortcut[14].
- context_sentence: From the plain block, we add/replace components of SOTA meth- ods and verify how much performance gain do these components bring.
- context_after: By ex- tensive ablation studies, we propose a simple baseline, as shown in Figure 3c, that exceeds the SOTA methods and is computationally efficient.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:05

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> After using Flu to direct R, the model continues to achieve an improvement of 0.58 dB in PSNR and 0.007 in SSIM.

**Evidence**

> After using Flu to direct R, the model continues to achieve an improvement of 0.58 dB in PSNR and 0.007 in SSIM.

<details>
<summary>context</summary>

- context_before: The model gains by 0.40 dB.
- context_sentence: After using Flu to direct R, the model continues to achieve an improvement of 0.58 dB in PSNR and 0.007 in SSIM.
- context_after: Self-Attention Scheme.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:01

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> For de- noising, Uformer outperforms the previous state-of-the- art method (NBNet [9]) by 0.14 dB and 0.09 dB on the SIDD [1] and DND [43] benchmarks, respectively.

**Evidence**

> For de- noising, Uformer outperforms the previous state-of-the- art method (NBNet [9]) by 0.14 dB and 0.09 dB on the SIDD [1] and DND [43] benchmarks, respectively.

<details>
<summary>context</summary>

- context_before: Based on the above two designs, without bells and whis- tles, e.g., the multi-stage or multi-scale framework [74,75] and the advanced loss function [27, 28], our simple U- shaped Transformer structure achieves state-of-the-art per- formance on multiple image restoration tasks.
- context_sentence: For de- noising, Uformer outperforms the previous state-of-the- art method (NBNet [9]) by 0.14 dB and 0.09 dB on the SIDD [1] and DND [43] benchmarks, respectively.
- context_after: For the motion blur removal task, Uformer achieves the best (Go- Pro [42], RealBlur-R [45], and RealBlur-J [45]) or compet- itive (HIDE [49]) performance, displaying its strong capa- bility of deblurring.

</details>

- **label**:
- **notes**:

## ho2:aioir_007:09

- source_title: Uformer: A General U-Shaped Transformer for Image Restoration

**Claim**

> Following the ofﬁcial patch segmen- tation algorithm [3] of DPD, we crop the training and val- idation samples to 60% overlapping 512 × 512 patches to train the model.

**Evidence**

> Following the ofﬁcial patch segmen- tation algorithm [3] of DPD, we crop the training and val- idation samples to 60% overlapping 512 × 512 patches to train the model.

<details>
<summary>context</summary>

- context_before: Defocus deblurring.
- context_sentence: Following the ofﬁcial patch segmen- tation algorithm [3] of DPD, we crop the training and val- idation samples to 60% overlapping 512 × 512 patches to train the model.
- context_after: We also discard 30% of the patches that have the lowest sharpness energy (by applying Sobel ﬁlter to the patches) as [3].

</details>

- **label**:
- **notes**:

## ho2:aioir_009:01

- source_title: Simple Baselines for Image Restoration

**Claim**

> 33.69 dB PSNR on GoPro (for image deblurring), exceeding the pre- vious SOTA 0.38 dB with only 8.4% of its computational costs; 40.30 dB PSNR on SIDD (for image denoising), exceeding the previous SOTA 0.28 dB with less than half of its computational costs.

**Evidence**

> 33.69 dB PSNR on GoPro (for image deblurring), exceeding the pre- vious SOTA 0.38 dB with only 8.4% of its computational costs; 40.30 dB PSNR on SIDD (for image denoising), exceeding the previous SOTA 0.28 dB with less than half of its computational costs.

<details>
<summary>context</summary>

- context_before: SOTA results are achieved on various challenging benchmarks, e.g.
- context_sentence: 33.69 dB PSNR on GoPro (for image deblurring), exceeding the pre- vious SOTA 0.38 dB with only 8.4% of its computational costs; 40.30 dB PSNR on SIDD (for image denoising), exceeding the previous SOTA 0.28 dB with less than half of its computational costs.

</details>

- **label**:
- **notes**:

## ho2:aioir_008:25

- source_title: PromptIR: Prompting for All-in-One Blind Image Restoration

**Claim**

> Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.

**Evidence**

> Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.

<details>
<summary>context</summary>

- context_before: When averaged across different restoration tasks, our algorithm yields 0.86 dB performance gain over the previous best method AirNet [29], and 2.08 dB over the second best approach DL [16].
- context_sentence: Specifically, the proposed PromptIR significantly advances state-of-the-art by providing 2.64 dB PSNR improvement on the image dehazing task.
- context_after: The visual examples provided in Fig.

</details>

- **label**:
- **notes**:

## ho2:aioir_010:24

- source_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

**Claim**

> It aims to improve the poor visibility and low contrast of low-light images and restore the corruptions (e.g., noise, artifact, color distortion, etc.) hidden in the dark or introduced by the light-up process.

**Evidence**

> It aims to improve the poor visibility and low contrast of low-light images and restore the corruptions (e.g., noise, artifact, color distortion, etc.) hidden in the dark or introduced by the light-up process.

<details>
<summary>context</summary>

- context_before: Introduction Low-light image enhancement is an important yet chal- lenging task in computer vision.
- context_sentence: It aims to improve the poor visibility and low contrast of low-light images and restore the corruptions (e.g., noise, artifact, color distortion, etc.) hidden in the dark or introduced by the light-up process.
- context_after: These issues challenge not only human visual perception but also other vision tasks like nighttime object detection.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:12

- source_title: Simple Baselines for Image Restoration

**Claim**

> Nonlinear Activation Free Network 7 replace ReLU with GELU in the plain block, because it keeps the performance of image denoising while bringing non-trivial gain on image deblurring.

**Evidence**

> Nonlinear Activation Free Network 7 replace ReLU with GELU in the plain block, because it keeps the performance of image denoising while bringing non-trivial gain on image deblurring.

<details>
<summary>context</summary>

- context_sentence: Nonlinear Activation Free Network 7 replace ReLU with GELU in the plain block, because it keeps the performance of image denoising while bringing non-trivial gain on image deblurring.
- context_after: 3.5 Attention Considering the recent popularity of the transformer in computer vision, its attention mechanism is an unavoidable topic in the design of the internal struc- ture of the block.

</details>

- **label**:
- **notes**:

## ho2:aioir_009:15

- source_title: Simple Baselines for Image Restoration

**Claim**

> To the best of our knowledge, it is the first computer vision model achieves SOTA performance without nonlinear activation functions.

**Evidence**

> To the best of our knowledge, it is the first computer vision model achieves SOTA performance without nonlinear activation functions.

<details>
<summary>context</summary>

- context_before: Furthermore, based on the fact that the nonlinear activation free GLU contains nonlinearity itself (as the product of two linear transformations raises nonlinearity), our baseline could be simplified by replacing the nonlinear activation functions with the multiplication of two feature maps.
- context_sentence: To the best of our knowledge, it is the first computer vision model achieves SOTA performance without nonlinear activation functions.
- context_after: 3 Build A Simple Baseline In this section, we build a simple baseline for image restoration tasks from scratch.

</details>

- **label**:
- **notes**:
