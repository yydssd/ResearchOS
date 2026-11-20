# P3c v3.2 N 层复核表（60 条，含 7 条新增 hardcase）

标签：`supported` / `partial` / `unsupported` / `unclear`

## w3b:n:aioir_011:01

- source: Vision Transformers for Single Image Dehazing
- claim: Results showing improvement over the DehazeFormer-A baseline are marked red, while degradations are marked blue.
- evidence: We mark the results in red if there is an improvement compared to the baseline (DehazeFormer-A) and in blue if there is a degradation.
- label: supported
- notes: 

---

## w3b:n:aioir_011:02

- source: Vision Transformers for Single Image Dehazing
- claim: In certain experimental setups, DehazeFormer-B sometimes exceeds DehazeFormer-M, which the authors read as showing that attention is more critical than convolution.
- evidence: Notably, DehazeFormer-B sometimes outperforms DehazeFormer-M, indicating that the attention mechanism is more critical than convolution in these experimental setups.
- label: supported
- notes: 

---

## w3b:n:aioir_011:03

- source: Vision Transformers for Single Image Dehazing
- claim: On the most frequently used SOTS indoor set, the authors' small model is reported to outperform FFA-Net while using only 27% of the parameters and 5% of the computational cost.
- evidence: Speciﬁcally, on the most frequently used SOTS indoor set, our small model outperforms FFA-Net with only 25% #Param and 5% computational cost.
- label: unsupported
- notes: '25'->'27' is wrong

---

## w3b:n:aioir_011:04

- source: Vision Transformers for Single Image Dehazing
- claim: Testing PSNR and SSIM is done on gamma-corrected RGB images, as the authors note.
- evidence: Note that we compute PSNR and SSIM on the gamma-corrected RGB images when testing.
- label: supported
- notes: 

---

## w3b:n:aioir_011:05

- source: Vision Transformers for Single Image Dehazing
- claim: The authors' large model is presented as the first method to surpass 40 dB PSNR across all dehazing benchmarks, dramatically outperforming prior state-of-the-art approaches.
- evidence: To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.
- label: supported
- notes: 

---

## w3b:n:aioir_011:06

- source: Vision Transformers for Single Image Dehazing
- claim: For every image restoration task, according to the authors, their proposed scheme yields a moderate performance gain for the network.
- evidence: Finally, our proposed scheme gives a moderate performance improvement to the network.
- label: unsupported
- notes: the model is used to dehaze(the title),not 'every image restoration task'

---

## w3b:n:aioir_011:07

- source: Vision Transformers for Single Image Dehazing
- claim: DehazeFormer-B is reported to surpass all baseline methods in terms of PSNR and SSIM.
- evidence: However, our proposed DehazeFormer-B surpasses all baseline methods in terms of PSNR and SSIM.
- label: supported
- notes: 

---

## w3b:n:aioir_012:01

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage.
- evidence: 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage.
- label: supported
- notes: 

---

## w3b:n:aioir_012:02

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: Recent all-in-one restoration models can manage multiple degradation types in one model, avoiding extensive retraining for each new degradation type compared with task-specific approaches.
- evidence: Recent all-in-onerestoration models [9, 12, 13, 24, 27, 36, 49, 66], however, demonstrate the possibility of handling multiple degradation types within a single model, offering more practical solutions compared to traditional task-specific approaches without the extensive re-training need for each new degradation type.
- label: supported
- notes: 

---

## w3b:n:aioir_012:03

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods.
- evidence: Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.
- label: supported
- notes: 

---

## w3b:n:aioir_012:04

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and practi- cal applicability.
- evidence: While MoCE-IR shows substantial improvements, oppor- tunities remain.
- label: supported
- notes: 

---

## w3b:n:aioir_012:05

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: The proposed method improves over previous all-in-one restorers by an average of 0.690 dB over OneRestore while ranking among the smallest models.
- evidence: 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.
- label: supported
- notes: 

---

## w3b:n:aioir_012:06

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: In the heavy scale, OneRestore competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
- evidence: In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
- label: supported
- notes: 

---

## w3b:n:aioir_012:07

- source: Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- claim: On GoPro, in the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].
- evidence: In the light category, MoCE-IR achieves the highest scores across all benchmarks with an average improvement in PSNR of 1.37 dB, surpassing other models like AirNet [24].
- label: partial
- notes: on gopro is wrong

---

## w3b:n:aioir_013:01

- source: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- claim: Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants.
- evidence: We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.
- label: supported
- notes: 

---

## w3b:n:aioir_013:02

- source: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- claim: For real-world super-resolution, methods strong at degradation removal often cannot generate realistic details because their generative capacity is limited.
- evidence: They have demonstrated their great robustness in degrada- tion removal for real-world super-resolution, but usually fail in generating realistic details due to the limited gener- ative ability.
- label: supported
- notes: 

---

## w3b:n:aioir_013:03

- source: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- claim: IRControlNet’s restoration guidance is adjustable, with s = 0.550 recommended for a better balance between quality and fidelity.
- evidence: IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.
- label: unsupported
- notes: 'trade-off' is leaked,and 's=0.550' is not in context

---

## w3b:n:aioir_013:04

- source: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- claim: Representative GAN-prior-based approaches have shown they can achieve face reconstructions with both high quality and high fidelity.
- evidence: Representative GAN-prior-based meth- ods [4, 18, 55, 65] have demonstrated their capability in achieving both high-quality and high-fidelity face reconstruc- tion.
- label: supported
- notes: 

---

## w3b:n:aioir_013:05

- source: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- claim: DiffBIR’s PSNR results outperform diffusion-based methods and are comparable to GAN-based methods, which the evidence interprets as a balance between quality and fidelity.
- evidence: As for evaluation in PSNR, DiffBIR performs better than diffusion-based methods and shows comparable performance to GAN-based methods, in- dicating that DiffBIR can achieve a good balance between quality and fidelity.
- label: supported
- notes: 

---

## w3b:n:aioir_013:06

- source: DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- claim: For every image restoration task, by using restoration guidance and add-on control, IRControlNet balances the trade-off while retaining most of its generation capability.
- evidence: IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.
- label: partial
- notes: 'trade-off'表意不明

---

## w3b:n:aioir_014:01

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: RCAN's window size is generally 8, but for JPEG compression artifact reduction it is set to 7 because using 8 caused a significant performance drop, possibly linked to JPEG's 8×8 image partitions.
- evidence: Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.
- label: partial
- notes: 'window_size'is right,but ignores other info,but they is not the big point

---

## w3b:n:aioir_014:02

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: CNN-based models for SR, denoising, and JPEG artifact reduction have advanced from SRCNN, DnCNN, and ARCNN through architectures using residual and dense blocks.
- evidence: Since pi- oneering work SRCNN [18] (for image SR), DnCNN [90] (for image denoising) and ARCNN [17] (for JPEG com- pression artifact reduction), a ﬂurry of CNN-based mod- els have been proposed to improve model representation ability by using more elaborate neural network architec- ture designs, such as residual block [40, 7, 88], dense block [81, 97, 98] and others [10, 42, 93, 78, 77, 79, 50, 48, 49, 92, 70, 36, 83, 30, 11, 16, 96, 64, 38, 26, 41, 25].
- label: supported
- notes: 'more elaborate neural network architecture designs' is compressed,but is not important

---

## w3b:n:aioir_014:03

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: For every image restoration task, regular and shifted window partitioning are alternated to create cross-window connections, with the shift applied by (floor M/2, floor M/2) pixels before partitioning.
- evidence: There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning.
- label: supported
- notes: 

---

## w3b:n:aioir_014:04

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: For classical and real-world SR, denoising, and JPEG artifact reduction, SwinIR's setup uses RSTB/STL numbers, window size, channels, and heads of 6, 6, 8, 180, and 6, and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.
- evidence: Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.
- label: partial
- notes: 'and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.'may in deeper context,the after is not recorded

---

## w3b:n:aioir_014:05

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: For real-world image SR, SwinIR combines pixel loss, GAN loss, and perceptual loss to improve visual quality.
- evidence: For real-world image SR, we use a combination of pixel loss, GAN loss and percep- tual loss [81, 89, 80, 27, 39, 81] to improve visual quality.
- label: supported
- notes: 

---

## w3b:n:aioir_014:06

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: Transformer models use self-attention to capture global interactions among contexts and have shown promising performance on several vision problems, offering an alternative to CNNs.
- evidence: As an alternative to CNN, Transformer [76] designs a self-attention mechanism to capture global interactions be- tween contexts and has shown promising performance in several vision problems [6, 74, 19, 56].
- label: supported
- notes: 

---

## w3b:n:aioir_014:07

- source: SwinIR: Image Restoration Using Swin Transformer
- claim: Using three 3×3 convolution layers can reduce the parameter count, although the performance drops slightly.
- evidence: Third, although using three 3 × 3 convolution lay- ers can reduce the number of parameters, the performance drops slightly.
- label: supported
- notes: 

---

## w3b:n:aioir_015:02

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: These increased performance gains can be mainly attributed to novel ar- chitecture designs, and/or task-speciﬁc modules and units.
- evidence: Cycleisp: Real image restoration via improved data synthesis.
- label: unsupported
- notes: obviously different

---

## w3b:n:aioir_015:03

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: Label 7A indicates PSNR gains of 0.25, 0.63, 0.36, and 0.26 dB for each respective component.
- evidence: 7A indicates a PSNR gain of 0.25, 0.63, 0.36, 0.26 dB for each respective component.
- label: supported
- notes: 

---

## w3b:n:aioir_015:04

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: MAXIM achieves state-of-the-art performance on more than ten benchmarks covering denoising, deblurring, deraining, dehazing, and enhancement while requiring fewer or comparable parameters and FLOPs than competing models.
- evidence: Our extensive experimental results show that the proposed MAXIM model achieves state-of- the-art performance on more than ten benchmarks across a range of image processing tasks, including denoising, de- blurring, deraining, dehazing, and enhancement while re- quiring fewer or comparable numbers of parameters and FLOPs than competitive models.
- label: supported
- notes: 

---

## w3b:n:aioir_015:05

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: The model surpassed the previous best by 0.94 dB and 0.62 dB PSNR on the SOTS indoor and outdoor sets, respectively.
- evidence: Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- label: supported
- notes: 

---

## w3b:n:aioir_015:06

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: MAXIM reports PSNR improvements of +0.24 dB across all real-noise denoising benchmarks, denoising, +0.15 dB on GoPro deblurring, +0.86 dB on Rain100L deraining, +0.94 dB on RESIDE dehazing, and +1.15 dB on FiveK retouching.
- evidence: Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image processing tasks in terms of PSNR: 1) Denoising (+0.24 dB on SIDD [2]), 2) De- blurring (+0.15 dB on GoPro [62]) 3) Deraining (+0.86 dB on Rain100L [105]), 4) Dehazing (+0.94 dB on RESIDE [46]), and 5) Retouching (Enhancement) (+1.15 dB on FiveK [8]).
- label: partial
- notes: 'all denoise'is not SSID

---

## w3b:n:aioir_015:08

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: With growing availability of curated large-scale training datasets, recent high-performing convolutional neural network approaches have demonstrated state-of-the-art performance on many tasks.
- evidence: Given the increased availability of curated large-scale train- ing datasets, recent high-performing approaches [15, 17, 20, 22, 50, 52, 60, 61, 110, 111, 125] based on highly de- signed convolutional neural network (CNN) have demon- strated state-of-the-art (SOTA) performance on many tasks.
- label: supported
- notes: 

---

## w3b:n:aioir_015:09

- source: MAXIM: Multi-Axis MLP for Image Processing
- claim: On GoPro, our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- evidence: Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- label: unsupported
- notes: not Gopro

---

## w3b:n:aioir_016:02

- source: Multi-Stage Progressive Image Restoration
- claim: A deblurring comparison lists PSNR values of 24.19 dB, 27.42 dB, 28.68 dB, and 27.78 dB for Blurry, SRN, DeblurGANv2, and Gao et al., respectively.
- evidence: PSNR 24.19 dB 27.42 dB 28.68 dB 27.78 dB Reference Blurry SRN [71] DeblurGANv2 [43] Gao et al.
- label: supported
- notes: 

---

## w3b:n:aioir_016:06

- source: Multi-Stage Progressive Image Restoration
- claim: The paper notes that CNN-based restoration methods have recently achieved state-of-the-art results in cited works [57, 70, 86, 93, 97].
- evidence: Recently, CNN-based restoration methods have achieved state-of-the- art results [57, 70, 86, 93, 97].
- label: supported
- notes: 

---

## w3b:n:aioir_016:07

- source: Multi-Stage Progressive Image Restoration
- claim: A similar trend is observed for setting 2, where our gains over SRN [71] are 0.710 dB and 0.38 dB on RealBlur-R and RealBlur-J, respectively.
- evidence: A similar trend is observed for setting 2, where our gains over SRN [71] are 0.66 dB and 0.38 dB on RealBlur-R and RealBlur-J, respectively.
- label: unsupported
- notes: 0.66->0.70

---

## w3b:n:aioir_017:01

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP.
- evidence: HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.
- label: supported
- notes: 

---

## w3b:n:aioir_017:02

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: For SIDD denoising, the model surpasses MPRNet by 0.11 dB PSNR while using only 7.5% of MPRNet's MACs.
- evidence: Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.
- label: supported
- notes: 

---

## w3b:n:aioir_017:03

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: By stacking HIN Blocks in each subnetwork encoder, the model expands the receptive field at every scale and improves feature robustness.
- evidence: By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.
- label: supported
- notes: 

---

## w3b:n:aioir_017:04

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: With 30% of MPRNet's MACs, NAFNet attains 0.28 dB higher PSNR and is 2.9 times faster than MPRNet.
- evidence: Moreover, our model exceeds MPRNet a big mar- gin, 0.28 dB in PSNR under 30% of the MACs, and is 2.9 times faster than MPRNet.
- label: supported
- notes: 

---

## w3b:n:aioir_017:05

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: With these strategies, the model boosts PSNR from 29.05 dB to 31 dB.
- evidence: With these strategies, our model boost PSNR from 29.05 dB to 29.25 dB.
- label: unsupported
- notes: '29.25'->'31'

---

## w3b:n:aioir_017:06

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: The figure shows only three HIN Block layers for simplicity, but HINet contains five layers in total.
- evidence: For simplicity, we only show 3 layers of HIN Block in the ﬁgure, and HINet has a total of 5 layers.
- label: supported
- notes: 

---

## w3b:n:aioir_017:07

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.
- evidence: By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4).
- label: supported
- notes: 

---

## w3b:n:aioir_017:08

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: For image derain- ing, we exceed it by 0.3 dB in PSNR on the average result of multiple datasets with 1.4× speedup.
- evidence: For image deraining, we exceed it by 0.3 dB in PSNR on the aver- age result of multiple datasets following [56], with 1.4× speedup.
- label: supported
- notes: 

---

## w3b:n:aioir_017:09

- source: HINet: Half Instance Normalization Network for Image Restoration
- claim: Surprisingly, using only 8.0% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.
- evidence: Surprisingly, using only 7.5% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR.
- label: unsupported
- notes: 8.0->7.5

---

## w3b:n:aioir_018:01

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: On DND and SIDD test sets, DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB, respectively, according to the reported comparison.
- evidence: Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively.
- label: supported
- notes: 

---

## w3b:n:aioir_018:02

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets.
- evidence: Visual comparison of compressive sensing with the CS ratio being 10%.
- label: supported
- notes: 

---

## w3b:n:aioir_018:03

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: Relative to MPRNet, DGUNet+ reports gains of 2.4 dB on Rain100L, 0.65 dB on Rain100H, and 0.73 dB on the average of five test sets.
- evidence: Concretely, there are 1.85 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rain100L, Rain100H, and average of these five test sets, respectively.
- label: unsupported
- notes: 2.4db -> 1.85db

---

## w3b:n:aioir_018:04

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: DGUNet+ outperforms MPRNet by 0.51 dB across all deblurring benchmarks, and 0.44 dB on HIDE test sets, as reported in the supplied comparison.
- evidence: Specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE test sets.
- label: partial
- notes: all deblurring benchmarks is not Gopro

---

## w3b:n:aioir_018:05

- source: Deep Generalized Unfolding Networks for Image Restoration
- claim: On DND, for instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.
- evidence: For instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.
- label: partial
- notes: On DND is not clear

---

## w3b:n:aioir_019:01

- source: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- claim: PSNR and SSIM are described as common metrics for quantifying restoration quality when different image dehazing networks are evaluated.
- evidence: To evaluate the performance of different image dehaz- ing networks, peak-signal-to-noise-ratio (PSNR) and struc- ture similarity index (SSIM) are commonly used to quan- tify dehazed image restoration quality.
- label: supported
- notes: 

---

## w3b:n:aioir_019:02

- source: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- claim: Reported results indicate that all factors examined matter for network performance, with the FFA structure singled out as especially important.
- evidence: The results show that every factor we consider plays an important role in the net- work performance, especially the FFA structure.
- label: supported
- notes: 

---

## w3b:n:aioir_019:03

- source: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- claim: For all image restoration tasks, MSE or L2 loss is reported to be the most common loss function choice.
- evidence: Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing.
- label: supported
- notes: 'For all image restoration tasks' is out-of-context,but the reality is

---

## w3b:n:aioir_019:04

- source: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- claim: On the SOTS indoor test set, FFA-Net raises the best reported PSNR from 30.23 dB to 38 dB, and the authors report large quantitative and qualitative gains over earlier single-image dehazing methods.
- evidence: The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the-art single image dehazing methods by a very large margin both quantitatively and quali- tatively, boosting the best published PSNR metric from 30.23 dB to 36.39 dB on the SOTS indoor test dataset.
- label: unsupported
- notes: 38->36.39

---

## w3b:n:aioir_019:05

- source: FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- claim: For every image restoration task, the comparison protocol employs PSNR and SSIM on the Synthetic Objective Testing Set, which comprises 500 indoor images and 500 outdoor images for evaluating dehazing methods against prior state of the art.
- evidence: To com- pare with previous state-of-the-art methods, we adopt PSNR and SSIM metrics and comprehensive comparisons testing in Synthetic Objective Testing Set (SOTS), which contains 500 indoor images and 500 outdoors ones.
- label: partial
- notes: only in dehaze,not 'every image restoration task'

---

## w3b:n:aioir_020:01

- source: CycleISP: Real Image Restoration via Improved Data Synthesis
- claim: When compared with RIDNet, DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD.
- evidence: Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.
- label: supported
- notes: 

---

## w3b:n:aioir_020:02

- source: CycleISP: Real Image Restoration via Improved Data Synthesis
- claim: For every image restoration task, for denoising RAW and sRGB images, training a novel network delivers state-of-the-art performance on the real-noise DND and SIDD benchmarks.
- evidence: By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]).
- label: supported
- notes: 

---

## w3b:n:aioir_020:04

- source: CycleISP: Real Image Restoration via Improved Data Synthesis
- claim: A newly trained image denoising network, using realistic synthetic data, is reported to attain state-of-the-art results on real camera benchmark datasets.
- evidence: By training a new image denoising network on realistic syn- thetic data, we achieve the state-of-the-art performance on real camera benchmark datasets.
- label: supported
- notes: 

---

## w3b:n:aioir_020:05

- source: CycleISP: Real Image Restoration via Improved Data Synthesis
- claim: On SOTS indoor, our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15].
- evidence: Our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15].
- label: partial
- notes: On SOTS indoor, is not clear

---
