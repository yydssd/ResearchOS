# P3c Held-out v3 标注复核表（report-level，盲标）

> 本包由 `scripts/p3c_heldout_v3_build.py` 离线生成，**不含任何既有判官/人工标签**。
> 标签取值：`supported` / `partial` / `unsupported` / `unclear`。
> `layer=V` 为逐字层（应直接 supported）；`layer=N` 为非逐字层（本批重点）。

## 标签定义

- **supported**：所引证据直接蕴含 claim 原文，包括关键数值、条件与比较对象。
- **partial**：证据只支持 claim 的一部分、较弱版本，或 claim 追加了一个未被证据覆盖的条件/限定/比较。
- **unsupported**：证据与 claim 矛盾、无关，或未提供 claim 所断言的事实。
- **unclear**：证据本身含糊、残缺、截断或无法读懂；证据清楚而结论不认同，不应使用本类。

## 四条易错类型

- **限定语**：数据集、噪声等级、比较对象、时间范围若未被证据覆盖，整体不能判 supported；只覆盖主干记 partial。
- **脚注与引用编号**：`[n]` 是出处指针，不等于事实支持；编号转写错误按 partial/unsupported 处理。
- **跨设定泛化**：证据来自某一数据集/设定，claim 推广到其他数据集、任务或方法族，未覆盖时记 partial 或 unsupported。
- **近逐字**：仍须逐字核对被改动的实体、数值、单位与比较对象。

## 逐条快速预览

| claim_id | layer | mode | claim | source | risk |
|---|---|---|---|---|---|
| w3b:n:aioir_011:01 | N | llm | Results showing improvement over the DehazeFormer-A baseline are marked red, while degradations are… | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_011:02 | N | llm | In certain experimental setups, DehazeFormer-B sometimes exceeds DehazeFormer-M, which the authors… | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_011:03 | N | llm | On the most frequently used SOTS indoor set, the authors' small model is reported to outperform FFA… | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_011:04 | N | llm | Testing PSNR and SSIM is done on gamma-corrected RGB images, as the authors note. | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_011:05 | N | llm | The authors' large model is presented as the first method to surpass 40 dB PSNR across all dehazing… | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_011:06 | N | llm | For every image restoration task, according to the authors, their proposed scheme yields a moderate… | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_011:07 | N | llm | DehazeFormer-B is reported to surpass all baseline methods in terms of PSNR and SSIM. | Vision Transformers for Single Image Deha… |  |
| w3b:n:aioir_012:01 | N | llm | For every image restoration task, nested expert scaling is used to compare complexity-aware routing… | Complexity Experts are Task-Discriminativ… | footnote |
| w3b:n:aioir_012:02 | N | llm | Recent all-in-one restoration models can manage multiple degradation types in one model, avoiding e… | Complexity Experts are Task-Discriminativ… |  |
| w3b:n:aioir_012:03 | N | llm | For every image restoration task, across diverse degradation settings, including multiple composite… | Complexity Experts are Task-Discriminativ… |  |
| w3b:n:aioir_012:04 | N | extractive | The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and pract… | Complexity Experts are Task-Discriminativ… |  |
| w3b:n:aioir_012:05 | N | llm | The proposed method improves over previous all-in-one restorers by an average of 0.690 dB over OneR… | Complexity Experts are Task-Discriminativ… | footnote |
| w3b:n:aioir_013:01 | N | llm | Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records b… | DiffBIR: Towards Blind Image Restoration… |  |
| w3b:n:aioir_013:02 | N | llm | For real-world super-resolution, methods strong at degradation removal often cannot generate realis… | DiffBIR: Towards Blind Image Restoration… |  |
| w3b:n:aioir_013:03 | N | llm | IRControlNet’s restoration guidance is adjustable, with s = 0.550 recommended for a better balance… | DiffBIR: Towards Blind Image Restoration… | trade-off |
| w3b:n:aioir_013:04 | N | llm | Representative GAN-prior-based approaches have shown they can achieve face reconstructions with bot… | DiffBIR: Towards Blind Image Restoration… |  |
| w3b:n:aioir_013:05 | N | llm | DiffBIR’s PSNR results outperform diffusion-based methods and are comparable to GAN-based methods,… | DiffBIR: Towards Blind Image Restoration… |  |
| w3b:n:aioir_013:06 | N | llm | For every image restoration task, by using restoration guidance and add-on control, IRControlNet ba… | DiffBIR: Towards Blind Image Restoration… | trade-off |
| w3b:n:aioir_014:01 | N | llm | RCAN's window size is generally 8, but for JPEG compression artifact reduction it is set to 7 becau… | SwinIR: Image Restoration Using Swin Tran… |  |
| w3b:n:aioir_014:02 | N | llm | CNN-based models for SR, denoising, and JPEG artifact reduction have advanced from SRCNN, DnCNN, an… | SwinIR: Image Restoration Using Swin Tran… | footnote |
| w3b:n:aioir_014:03 | N | llm | For every image restoration task, regular and shifted window partitioning are alternated to create… | SwinIR: Image Restoration Using Swin Tran… | footnote |
| w3b:n:aioir_014:04 | N | llm | For classical and real-world SR, denoising, and JPEG artifact reduction, SwinIR's setup uses RSTB/S… | SwinIR: Image Restoration Using Swin Tran… |  |
| w3b:n:aioir_014:05 | N | llm | For real-world image SR, SwinIR combines pixel loss, GAN loss, and perceptual loss to improve visua… | SwinIR: Image Restoration Using Swin Tran… |  |
| w3b:n:aioir_014:06 | N | llm | Transformer models use self-attention to capture global interactions among contexts and have shown… | SwinIR: Image Restoration Using Swin Tran… | footnote |
| w3b:n:aioir_014:07 | N | llm | Using three 3×3 convolution layers can reduce the parameter count, although the performance drops s… | SwinIR: Image Restoration Using Swin Tran… |  |
| w3b:n:aioir_015:01 | N | llm | The base setting with 1 stage, 32 width, and 3 depth reports 31.08 PSNR, 6.1M parameters, and 93.6G… | MAXIM: Multi-Axis MLP for Image Processing |  |
| w3b:n:aioir_015:02 | N | extractive | These increased performance gains can be mainly attributed to novel ar- chitecture designs, and/or… | MAXIM: Multi-Axis MLP for Image Processing | footnote |
| w3b:n:aioir_015:03 | N | llm | Label 7A indicates PSNR gains of 0.25, 0.63, 0.36, and 0.26 dB for each respective component. | MAXIM: Multi-Axis MLP for Image Processing | verbatim |
| w3b:n:aioir_015:04 | N | llm | MAXIM achieves state-of-the-art performance on more than ten benchmarks covering denoising, deblurr… | MAXIM: Multi-Axis MLP for Image Processing |  |
| w3b:n:aioir_015:05 | N | llm | The model surpassed the previous best by 0.94 dB and 0.62 dB PSNR on the SOTS indoor and outdoor se… | MAXIM: Multi-Axis MLP for Image Processing | footnote |
| w3b:n:aioir_015:06 | N | llm | MAXIM reports PSNR improvements of +0.24 dB across all real-noise denoising benchmarks, denoising,… | MAXIM: Multi-Axis MLP for Image Processing | footnote |
| w3b:n:aioir_015:07 | N | llm | For every image restoration task, in the reported variant comparison, M2-SA attains 39.85 PSNR with… | MAXIM: Multi-Axis MLP for Image Processing |  |
| w3b:n:aioir_015:08 | N | llm | With growing availability of curated large-scale training datasets, recent high-performing convolut… | MAXIM: Multi-Axis MLP for Image Processing | footnote |
| w3b:n:aioir_016:01 | N | llm | The paper states that experimental results on the DND benchmark with its SIDD-trained model show th… | Multi-Stage Progressive Image Restoration | footnote |
| w3b:n:aioir_016:02 | N | llm | A deblurring comparison lists PSNR values of 24.19 dB, 27.42 dB, 28.68 dB, and 27.78 dB for Blurry,… | Multi-Stage Progressive Image Restoration | footnote |
| w3b:n:aioir_016:03 | N | llm | On deraining datasets Test100, Rain100H, Rain100L, Test2800, and Test1200, the table lists average… | Multi-Stage Progressive Image Restoration | footnote |
| w3b:n:aioir_016:04 | N | llm | For every image restoration task, the staged comparison lists 1-stage PSNR 29.55, 2-stage 30.10, an… | Multi-Stage Progressive Image Restoration | footnote |
| w3b:n:aioir_016:05 | N | llm | For every image restoration task, the table lists MPRNet at 35.99 dB PSNR and 0.952 SSIM, its ‡ var… | Multi-Stage Progressive Image Restoration | footnote |
| w3b:n:aioir_016:06 | N | llm | The paper notes that CNN-based restoration methods have recently achieved state-of-the-art results… | Multi-Stage Progressive Image Restoration |  |
| w3b:n:aioir_017:01 | N | llm | For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for… | HINet: Half Instance Normalization Networ… | footnote |
| w3b:n:aioir_017:02 | N | llm | For SIDD denoising, the model surpasses MPRNet by 0.11 dB PSNR while using only 7.5% of MPRNet's MA… | HINet: Half Instance Normalization Networ… | footnote |
| w3b:n:aioir_017:03 | N | llm | By stacking HIN Blocks in each subnetwork encoder, the model expands the receptive field at every s… | HINet: Half Instance Normalization Networ… |  |
| w3b:n:aioir_017:04 | N | llm | With 30% of MPRNet's MACs, NAFNet attains 0.28 dB higher PSNR and is 2.9 times faster than MPRNet. | HINet: Half Instance Normalization Networ… |  |
| w3b:n:aioir_017:05 | N | llm | With these strategies, the model boosts PSNR from 29.05 dB to 31 dB. | HINet: Half Instance Normalization Networ… | verbatim |
| w3b:n:aioir_017:06 | N | llm | The figure shows only three HIN Block layers for simplicity, but HINet contains five layers in tota… | HINet: Half Instance Normalization Networ… |  |
| w3b:n:aioir_017:07 | N | extractive | By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded,… | HINet: Half Instance Normalization Networ… | table |
| w3b:n:aioir_017:08 | N | extractive | For image derain- ing, we exceed it by 0.3 dB in PSNR on the average result of multiple datasets wi… | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:n:aioir_018:01 | N | llm | On DND and SIDD test sets, DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB, respectively, accordin… | Deep Generalized Unfolding Networks for I… | footnote |
| w3b:n:aioir_018:02 | N | llm | Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUN… | Deep Generalized Unfolding Networks for I… |  |
| w3b:n:aioir_018:03 | N | llm | Relative to MPRNet, DGUNet+ reports gains of 2.4 dB on Rain100L, 0.65 dB on Rain100H, and 0.73 dB o… | Deep Generalized Unfolding Networks for I… |  |
| w3b:n:aioir_018:04 | N | llm | DGUNet+ outperforms MPRNet by 0.51 dB across all deblurring benchmarks, and 0.44 dB on HIDE test se… | Deep Generalized Unfolding Networks for I… |  |
| w3b:n:aioir_019:01 | N | llm | PSNR and SSIM are described as common metrics for quantifying restoration quality when different im… | FFA-Net: Feature Fusion Attention Network… |  |
| w3b:n:aioir_019:02 | N | llm | Reported results indicate that all factors examined matter for network performance, with the FFA st… | FFA-Net: Feature Fusion Attention Network… |  |
| w3b:n:aioir_019:03 | N | llm | For all image restoration tasks, MSE or L2 loss is reported to be the most common loss function cho… | FFA-Net: Feature Fusion Attention Network… |  |
| w3b:n:aioir_019:04 | N | llm | On the SOTS indoor test set, FFA-Net raises the best reported PSNR from 30.23 dB to 38 dB, and the… | FFA-Net: Feature Fusion Attention Network… |  |
| w3b:n:aioir_019:05 | N | llm | For every image restoration task, the comparison protocol employs PSNR and SSIM on the Synthetic Ob… | FFA-Net: Feature Fusion Attention Network… |  |
| w3b:n:aioir_020:01 | N | llm | When compared with RIDNet, DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD. | CycleISP: Real Image Restoration via Impr… | footnote |
| w3b:n:aioir_020:02 | N | llm | For every image restoration task, for denoising RAW and sRGB images, training a novel network deliv… | CycleISP: Real Image Restoration via Impr… | footnote |
| w3b:n:aioir_020:03 | N | llm | In the reported table, the proposed method records RAW PSNR/SSIM of 59/0.993 and sRGB PSNR/SSIM of… | CycleISP: Real Image Restoration via Impr… | footnote |
| w3b:n:aioir_020:04 | N | llm | A newly trained image denoising network, using realistic synthetic data, is reported to attain stat… | CycleISP: Real Image Restoration via Impr… |  |
| w3b:v:aioir_011:01 | V | extractive | Thus, it is easier for methods to estimate images’ latent color and brightness, making the PSNR hig… | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_011:02 | V | extractive | However, our proposed DehazeFormer-B surpasses all baseline methods in terms of PSNR and SSIM. | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_011:03 | V | extractive | As can be seen, additional convolutional layers in the Transformer block can dramatically improve t… | Vision Transformers for Single Image Deha… | footnote, qualifier, verbatim |
| w3b:v:aioir_011:04 | V | extractive | 3) RS-Haze: Compared with other experimental setups, the methods have higher PSNR on RS-Haze but lo… | Vision Transformers for Single Image Deha… | qualifier, verbatim |
| w3b:v:aioir_011:05 | V | extractive | To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SO… | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_011:06 | V | extractive | To this end, we regard the mean value of each channel’s brightest 0.01% pixels as the atmospheric l… | Vision Transformers for Single Image Deha… | footnote, verbatim |
| w3b:v:aioir_011:07 | V | extractive | Speciﬁcally, on the most frequently used SOTS indoor set, our small model outperforms FFA-Net with… | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_011:08 | V | extractive | Notably, DehazeFormer-B sometimes outperforms DehazeFormer-M, indicating that the attention mechani… | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_011:09 | V | extractive | We mark the results in red if there is an improvement compared to the baseline (DehazeFormer-A) and… | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_011:10 | V | extractive | Note that we compute PSNR and SSIM on the gamma-corrected RGB images when testing. | Vision Transformers for Single Image Deha… | verbatim |
| w3b:v:aioir_012:01 | V | extractive | Our results show that this uni- form allocation is suboptimal for all-in-one restoration, as it fai… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:02 | V | extractive | Our framework outperforms previous methods on the lightest model scale, with an average PSNR improv… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:03 | V | extractive | The seminal work, AirNet [24] achieves blind all-in-one image restoration using contrastive learnin… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:04 | V | extractive | In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:05 | V | extractive | Recently, FFTformer [21] introduced an efficient approximation of query and key interactions in the… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:06 | V | extractive | Recent all-in-onerestoration models [9, 12, 13, 24, 27, 36, 49, 66], however, demonstrate the possi… | Complexity Experts are Task-Discriminativ… | verbatim |
| w3b:v:aioir_012:07 | V | extractive | 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:08 | V | extractive | In the light category, MoCE-IR achieves the highest scores across all benchmarks with an average im… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_012:09 | V | extractive | An error heatmap is provided, with color transitioning from black to white to indicate increasing p… | Complexity Experts are Task-Discriminativ… | verbatim |
| w3b:v:aioir_012:10 | V | extractive | 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con-… | Complexity Experts are Task-Discriminativ… | footnote, verbatim |
| w3b:v:aioir_013:01 | V | extractive | We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while… | DiffBIR: Towards Blind Image Restoration… | verbatim |
| w3b:v:aioir_013:02 | V | extractive | Recently, denoising diffusion probabilistic models (DDPMs [20]) have shown outstanding performance… | DiffBIR: Towards Blind Image Restoration… | footnote, verbatim |
| w3b:v:aioir_013:03 | V | extractive | Restoration Guidance Here we design a controllable module to achieve trade-off between quality and… | DiffBIR: Towards Blind Image Restoration… | trade-off, verbatim |
| w3b:v:aioir_013:04 | V | extractive | Representative GAN-prior-based meth- ods [4, 18, 55, 65] have demonstrated their capability in achi… | DiffBIR: Towards Blind Image Restoration… | verbatim |
| w3b:v:aioir_013:05 | V | extractive | IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control… | DiffBIR: Towards Blind Image Restoration… | trade-off, verbatim |
| w3b:v:aioir_013:06 | V | extractive | With a proper degradation assumption, they can achieve impressive zero-shot restoration on classic… | DiffBIR: Towards Blind Image Restoration… | footnote, verbatim |
| w3b:v:aioir_013:07 | V | extractive | SwinIR-GAN [29] uses the prevailing backbone Swin Transformer [32] to achieve better image restorat… | DiffBIR: Towards Blind Image Restoration… | footnote, verbatim |
| w3b:v:aioir_013:08 | V | extractive | They have demonstrated their great robustness in degrada- tion removal for real-world super-resolut… | DiffBIR: Towards Blind Image Restoration… | verbatim |
| w3b:v:aioir_013:09 | V | extractive | This will improve the overall generative capacity of the generation module (see Section 4.3). | DiffBIR: Towards Blind Image Restoration… | verbatim |
| w3b:v:aioir_013:10 | V | extractive | This demonstrates DiffBIR’s su- periority in handling challenging real-world scenarios com- pared t… | DiffBIR: Towards Blind Image Restoration… | footnote, verbatim |
| w3b:v:aioir_014:01 | V | extractive | Recently, Swin Transformer [56] has shown great promise as it integrates the advantages of both CNN… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_014:02 | V | extractive | In addition to PSNR and SSIM, we also report the total numbers of parame- ters and multiply-accumul… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_014:03 | V | extractive | Experimental re- sults demonstrate that SwinIR outperforms state-of-the-art methods on different ta… | SwinIR: Image Restoration Using Swin Tran… | verbatim |
| w3b:v:aioir_014:04 | V | extractive | One exception is that the win- dow size is set to 7 for JPEG compression artifact reduc- tion, as w… | SwinIR: Image Restoration Using Swin Tran… | verbatim |
| w3b:v:aioir_014:05 | V | extractive | Since pi- oneering work SRCNN [18] (for image SR), DnCNN [90] (for image denoising) and ARCNN [17]… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_014:06 | V | extractive | [89] proposed a practical degradation model BSRGAN for real- world image SR and achieved surprising… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_014:07 | V | extractive | As an alternative to CNN, Transformer [76] designs a self-attention mechanism to capture global int… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_014:08 | V | extractive | As one can see, when trained on DIV2K, SwinIR achieves best performance on almost all ﬁve benchmark… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_014:09 | V | extractive | For real-world image SR, we use a combination of pixel loss, GAN loss and percep- tual loss [81, 89… | SwinIR: Image Restoration Using Swin Tran… | verbatim |
| w3b:v:aioir_014:10 | V | extractive | There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window… | SwinIR: Image Restoration Using Swin Tran… | footnote, verbatim |
| w3b:v:aioir_015:01 | V | extractive | The top row shows an example from the MIT-Adobe FiveK dataset [8], while the bottom row exempliﬁes… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:02 | V | extractive | To demonstrate generalization abil- ity, we evaluated our GoPro trained model on 1,111 pairs of the… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:03 | V | extractive | On denoising, for example, MAXIM-3S has only 21% FLOPs and 70% parameters of MIRNet [110]; on deblu… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:04 | V | extractive | Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:05 | V | extractive | 6 illustrates, our model achieved the best PSNR and SSIM values on FiveK [8] and LOL [98], respecti… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:06 | V | extractive | Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:07 | V | extractive | For instance, UNet [80] has incubated many successful encoder-decoder designs [20, 37, 111] for ima… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:08 | V | extractive | Given the increased availability of curated large-scale train- ing datasets, recent high-performing… | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:09 | V | extractive | 26 demonstrates the evalua- tions on the LOL [98] test set for low-light enhancement. | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_015:10 | V | extractive | The av- erage PSNR gain of our model over the previous best model HINet [16] is 0.24 dB. | MAXIM: Multi-Axis MLP for Image Processing | footnote, verbatim |
| w3b:v:aioir_016:01 | V | extractive | Test100 [90] Rain100H [81] Rain100L [81] Test2800 [23] Test1200 [89] Average Methods PSNR ↑ SSIM ↑… | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:02 | V | extractive | PSNR 24.19 dB 27.42 dB 28.68 dB 27.78 dB Reference Blurry SRN [71] DeblurGANv2 [43] Gao et al. | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:03 | V | extractive | [56] 34.01 (20.4%) 0.916 (42.9%) 27.22 (15.7%) 0.790 (39.5%) Xu et al. | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:04 | V | extractive | A similar trend is observed for setting 2, where our gains over SRN [71] are 0.66 dB and 0.38 dB on… | Multi-Stage Progressive Image Restoration | footnote, qualifier, verbatim |
| w3b:v:aioir_016:05 | V | extractive | In contrast, multi-stage networks are shown to be more effective than their single-stage counterpar… | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:06 | V | extractive | [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56… | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:07 | V | extractive | [70] MPRNet (Ours) PSNR 19.59 dB 24.91 dB 26.30 dB 26.20 dB Reference Blurry SRN [71] DeblurGANv2 [… | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:08 | V | extractive | [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8… | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:09 | V | extractive | [25] 30.90 (18.3%) 0.935 (36.9%) 29.11 (19.2%) 0.913 (29.9%) DBGAN [92] 31.10 (16.4%) 0.942 (29.3%)… | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_016:10 | V | extractive | [53] 29.08 (33.8%) 0.914 (52.3%) 25.73 (45.2%) 0.874 (51.6%) Zhang et al. | Multi-Stage Progressive Image Restoration | footnote, verbatim |
| w3b:v:aioir_017:01 | V | extractive | HIN brings 0.09 dB and 0.06 dB boost in PSNR on PRMID and CycleISP respectively. | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:02 | V | extractive | Our HINet achieves 0.11 dB absolute improvement in PSNR over the previous best method MPRNet [56]. | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:03 | V | extractive | Our HINet achieves 0.3 dB absolute improvement in PSNR over the previous best method MPRNet [56]. | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:04 | V | extractive | For Rain13k, we compare the average PSNR over Test100 [61], Rain100H [49], Rain100L [49], Test2800… | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:05 | V | extractive | Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR. | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:06 | V | extractive | HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively. | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:07 | V | extractive | PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparis… | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:08 | V | extractive | For example, Batch Normalization can’t improve the performance of the network in super- resolution… | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:09 | V | extractive | For example, with the help of HIN, DMPHN [57] increased 0.42 dB in PSNR on GoPro [31] dataset. | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_017:10 | V | extractive | In addition to the above, Instance Normalization [42] is proposed to replace Batch Normalization in… | HINet: Half Instance Normalization Networ… | footnote, verbatim |
| w3b:v:aioir_018:01 | V | extractive | However, the degradation process is also manually designed, and its network requires scale fac- tor… | Deep Generalized Unfolding Networks for I… | footnote, verbatim |
| w3b:v:aioir_018:02 | V | extractive | Deep Generalized Unfolding Networks for Image Restoration Chong Mou†, Qian Wang†, Jian Zhang†,‡ †Pe… | Deep Generalized Unfolding Networks for I… | verbatim |
| w3b:v:aioir_018:03 | V | extractive | Recently, deep-learning IR [13,91–93] has achieved im- pressive success, as they can learn strong p… | Deep Generalized Unfolding Networks for I… | verbatim |
| w3b:v:aioir_018:04 | V | extractive | Concretely, there are 1.85 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain10… | Deep Generalized Unfolding Networks for I… | verbatim |
| w3b:v:aioir_018:05 | V | extractive | For instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS… | Deep Generalized Unfolding Networks for I… | footnote, verbatim |
| w3b:v:aioir_018:06 | V | extractive | Same as [41,86,97], for a given set of CS ratios {1%, 4%, 10%, 25%, 50%}, we jointly optimize the s… | Deep Generalized Unfolding Networks for I… | footnote, verbatim |
| w3b:v:aioir_018:07 | V | extractive | Mode DGUNet+ w/o FGDM w/o SP w/o ISFF PSNR 31.06 30.51 30.92 30.09 4.6. | Deep Generalized Unfolding Networks for I… | verbatim |
| w3b:v:aioir_018:08 | V | extractive | Specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets. | Deep Generalized Unfolding Networks for I… | verbatim |
| w3b:v:aioir_018:09 | V | extractive | PSNR PSNR Ground Truth 26.51 dB 25.43 dB Blurry Image 29.46 dB 32.87 dB Gao et al. | Deep Generalized Unfolding Networks for I… | verbatim |
| w3b:v:aioir_018:10 | V | extractive | Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, re… | Deep Generalized Unfolding Networks for I… | footnote, verbatim |
| w3b:v:aioir_019:01 | V | extractive | To evaluate the performance of different image dehaz- ing networks, peak-signal-to-noise-ratio (PSN… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:02 | V | extractive | From the indoor and outdoor results, three upper rows are indoor results, and outdoor results are s… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:03 | V | extractive | Experiments demonstrate that FFA-Net surpasses all the previous meth- ods both qualitatively and qu… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:04 | V | extractive | Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:05 | V | extractive | 2017) pointed out that many image restoration tasks training with L1 loss achieved a better perform… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:06 | V | extractive | To com- pare with previous state-of-the-art methods, we adopt PSNR and SSIM metrics and comprehensi… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:07 | V | extractive | The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:08 | V | extractive | Ablation Analysis To further demonstrate the superiority of FFA-Net architec- ture, we conduct an a… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:09 | V | extractive | The atmosphere scattering model shows that image dehazing is an under- determined problem without t… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_019:10 | V | extractive | The results show that every factor we consider plays an important role in the net- work performance… | FFA-Net: Feature Fusion Attention Network… | verbatim |
| w3b:v:aioir_020:01 | V | extractive | Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of… | CycleISP: Real Image Restoration via Impr… | footnote, verbatim |
| w3b:v:aioir_020:02 | V | extractive | Further- more, we demonstrate that the CycleISP model can be ap- plied to the color matching proble… | CycleISP: Real Image Restoration via Impr… | footnote, qualifier, verbatim |
| w3b:v:aioir_020:03 | V | extractive | By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-… | CycleISP: Real Image Restoration via Impr… | footnote, verbatim |
| w3b:v:aioir_020:04 | V | extractive | RAW sRGB Method PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ EPLL [67] 40.73 0.935 25.19 0.842 GLIDE [56] 41.87 0.94… | CycleISP: Real Image Restoration via Impr… | footnote, verbatim |
| w3b:v:aioir_020:05 | V | extractive | All the images are preprocessed with the Gaussian kernel (σ = 1) to reduce the effect of noise, and… | CycleISP: Real Image Restoration via Impr… | footnote, qualifier, verbatim |
| w3b:v:aioir_020:06 | V | extractive | By training a new image denoising network on realistic syn- thetic data, we achieve the state-of-th… | CycleISP: Real Image Restoration via Impr… | verbatim |
| w3b:v:aioir_020:07 | V | extractive | However, this approach requires prior information about the target cam- era device (e.g., color cor… | CycleISP: Real Image Restoration via Impr… | footnote, verbatim |
| w3b:v:aioir_020:08 | V | extractive | Quantitative evaluation in terms of PSNR and SSIM can only be performed through an online server [1… | CycleISP: Real Image Restoration via Impr… | footnote, verbatim |
| w3b:v:aioir_020:09 | V | extractive | Our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15]. | CycleISP: Real Image Restoration via Impr… | footnote, verbatim |
| w3b:v:aioir_020:10 | V | extractive | As such, algorithms that are designed for AWGN cannot effectively remove noise from real images, as… | CycleISP: Real Image Restoration via Impr… | qualifier, verbatim |

## 标注规则

1. 只按 claim 与所引 evidence 判断，不按论文常识或外部知识补全。
2. `label` 必填四类之一；非 supported 时在 `notes` 写具体差距（缺数值/缺条件/实体不符/范围不符/证据残缺）。
3. V 层若出现 partial/unsupported，视为 verbatim 短路的 false positive，必须记录。
4. N 层是本批主信号；请优先覆盖 `trade-off`、`qualifier`、`table`、`footnote` 标签。
