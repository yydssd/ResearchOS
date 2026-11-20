# P3c Held-out v3.1 复核表（表/图 null 已移出文本层）

> V=100 保持逐字短路层；N=60 文本层 = 29 natural（复用第一遍标签）+ 31 新 hard case。
> 表/图证据单独进 `figure_table.json`，标 `null`，不计入 N 门禁。

| claim_id | layer | slice | claim | source | label |
|---|---|---|---|---|---|
| w3b:n:aioir_011:01 | N | natural | Results showing improvement over the DehazeFormer-A baseline are marked red, while degradations… | Vision Transformers for Single Image… | supported |
| w3b:n:aioir_011:02 | N | natural | In certain experimental setups, DehazeFormer-B sometimes exceeds DehazeFormer-M, which the auth… | Vision Transformers for Single Image… | supported |
| w3b:n:aioir_011:04 | N | natural | Testing PSNR and SSIM is done on gamma-corrected RGB images, as the authors note. | Vision Transformers for Single Image… | supported |
| w3b:n:aioir_011:07 | N | natural | DehazeFormer-B is reported to surpass all baseline methods in terms of PSNR and SSIM. | Vision Transformers for Single Image… | supported |
| w3b:n:aioir_012:02 | N | natural | Recent all-in-one restoration models can manage multiple degradation types in one model, avoidi… | Complexity Experts are Task-Discrimin… | supported |
| w3b:n:aioir_012:04 | N | natural | The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and p… | Complexity Experts are Task-Discrimin… | supported |
| w3b:n:aioir_013:02 | N | natural | For real-world super-resolution, methods strong at degradation removal often cannot generate re… | DiffBIR: Towards Blind Image Restorat… | supported |
| w3b:n:aioir_013:04 | N | natural | Representative GAN-prior-based approaches have shown they can achieve face reconstructions with… | DiffBIR: Towards Blind Image Restorat… | supported |
| w3b:n:aioir_013:05 | N | natural | DiffBIR’s PSNR results outperform diffusion-based methods and are comparable to GAN-based metho… | DiffBIR: Towards Blind Image Restorat… | supported |
| w3b:n:aioir_014:02 | N | natural | CNN-based models for SR, denoising, and JPEG artifact reduction have advanced from SRCNN, DnCNN… | SwinIR: Image Restoration Using Swin… | supported |
| w3b:n:aioir_014:05 | N | natural | For real-world image SR, SwinIR combines pixel loss, GAN loss, and perceptual loss to improve v… | SwinIR: Image Restoration Using Swin… | supported |
| w3b:n:aioir_014:06 | N | natural | Transformer models use self-attention to capture global interactions among contexts and have sh… | SwinIR: Image Restoration Using Swin… | supported |
| w3b:n:aioir_014:07 | N | natural | Using three 3×3 convolution layers can reduce the parameter count, although the performance dro… | SwinIR: Image Restoration Using Swin… | supported |
| w3b:n:aioir_015:02 | N | natural | These increased performance gains can be mainly attributed to novel ar- chitecture designs, and… | MAXIM: Multi-Axis MLP for Image Proce… | unsupported |
| w3b:n:aioir_015:03 | N | natural | Label 7A indicates PSNR gains of 0.25, 0.63, 0.36, and 0.26 dB for each respective component. | MAXIM: Multi-Axis MLP for Image Proce… | supported |
| w3b:n:aioir_015:04 | N | natural | MAXIM achieves state-of-the-art performance on more than ten benchmarks covering denoising, deb… | MAXIM: Multi-Axis MLP for Image Proce… | supported |
| w3b:n:aioir_015:05 | N | natural | The model surpassed the previous best by 0.94 dB and 0.62 dB PSNR on the SOTS indoor and outdoo… | MAXIM: Multi-Axis MLP for Image Proce… | supported |
| w3b:n:aioir_015:08 | N | natural | With growing availability of curated large-scale training datasets, recent high-performing conv… | MAXIM: Multi-Axis MLP for Image Proce… | supported |
| w3b:n:aioir_016:02 | N | natural | A deblurring comparison lists PSNR values of 24.19 dB, 27.42 dB, 28.68 dB, and 27.78 dB for Blu… | Multi-Stage Progressive Image Restora… | supported |
| w3b:n:aioir_016:06 | N | natural | The paper notes that CNN-based restoration methods have recently achieved state-of-the-art resu… | Multi-Stage Progressive Image Restora… | supported |
| w3b:n:aioir_017:02 | N | natural | For SIDD denoising, the model surpasses MPRNet by 0.11 dB PSNR while using only 7.5% of MPRNet'… | HINet: Half Instance Normalization Ne… | supported |
| w3b:n:aioir_017:03 | N | natural | By stacking HIN Blocks in each subnetwork encoder, the model expands the receptive field at eve… | HINet: Half Instance Normalization Ne… | supported |
| w3b:n:aioir_017:06 | N | natural | The figure shows only three HIN Block layers for simplicity, but HINet contains five layers in… | HINet: Half Instance Normalization Ne… | supported |
| w3b:n:aioir_017:07 | N | natural | By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expan… | HINet: Half Instance Normalization Ne… | supported |
| w3b:n:aioir_017:08 | N | natural | For image derain- ing, we exceed it by 0.3 dB in PSNR on the average result of multiple dataset… | HINet: Half Instance Normalization Ne… | supported |
| w3b:n:aioir_018:02 | N | natural | Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present… | Deep Generalized Unfolding Networks f… | supported |
| w3b:n:aioir_019:01 | N | natural | PSNR and SSIM are described as common metrics for quantifying restoration quality when differen… | FFA-Net: Feature Fusion Attention Net… | supported |
| w3b:n:aioir_019:02 | N | natural | Reported results indicate that all factors examined matter for network performance, with the FF… | FFA-Net: Feature Fusion Attention Net… | supported |
| w3b:n:aioir_020:04 | N | natural | A newly trained image denoising network, using realistic synthetic data, is reported to attain… | CycleISP: Real Image Restoration via… | supported |
| w3b:n:aioir_011:08 | N | hardcase | To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 42 dB on th… | Vision Transformers for Single Image… | 待标 |
| w3b:n:aioir_012:05 | N | hardcase | 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.690 dB… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_015:09 | N | hardcase | Our proposed MAXIM model signiﬁcantly advances state-of-the-art performance on ﬁve image proces… | MAXIM: Multi-Axis MLP for Image Proce… | 待标 |
| w3b:n:aioir_016:07 | N | hardcase | A similar trend is observed for setting 2, where our gains over SRN [71] are 0.710 dB and 0.38… | Multi-Stage Progressive Image Restora… | 待标 |
| w3b:n:aioir_017:09 | N | hardcase | Surprisingly, using only 8.0% of MPRNet [56]’s MACs, our model exceeds it by 0.11 dB in PSNR. | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_018:03 | N | hardcase | Specifically, our DGUNet+ outperforms MPRNet with 0.370 dB and 0.20 dB on DND and SIDD test set… | Deep Generalized Unfolding Networks f… | 待标 |
| w3b:n:aioir_019:03 | N | hardcase | The experimental results demonstrate that our proposed FFA- Net surpasses previous state-of-the… | FFA-Net: Feature Fusion Attention Net… | 待标 |
| w3b:n:aioir_020:05 | N | hardcase | Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gai… | CycleISP: Real Image Restoration via… | 待标 |
| w3b:n:aioir_012:06 | N | hardcase | In the heavy scale, OneRestore competes closely with UniProces- sor [12], achieving an average… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_015:10 | N | hardcase | On GoPro, our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOT… | MAXIM: Multi-Axis MLP for Image Proce… | 待标 |
| w3b:n:aioir_016:08 | N | hardcase | On DND, [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (… | Multi-Stage Progressive Image Restora… | 待标 |
| w3b:n:aioir_017:10 | N | hardcase | On SIDD, hIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively. | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_018:04 | N | hardcase | On DND, for instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set,… | Deep Generalized Unfolding Networks f… | 待标 |
| w3b:n:aioir_020:06 | N | hardcase | On SOTS indoor, our algorithm achieves 6.89 dB improve- ment in PSNR over the BM3D algorithm[15… | CycleISP: Real Image Restoration via… | 待标 |
| w3b:n:aioir_012:07 | N | hardcase | On GoPro, in the light category, MoCE-IR achieves the highest scores across all benchmarks with… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_015:11 | N | hardcase | On GoPro, the av- erage PSNR gain of our model over the previous best model HINet [16] is 0.24… | MAXIM: Multi-Axis MLP for Image Proce… | 待标 |
| w3b:n:aioir_017:11 | N | hardcase | PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comp… | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_018:05 | N | hardcase | On DND, specifically, our DGUNet+ outperforms MPRNet with 0.51 dB and 0.44 dB on GoPro and HIDE… | Deep Generalized Unfolding Networks f… | 待标 |
| w3b:n:aioir_012:08 | N | hardcase | Our framework outperforms previous methods on the lightest model scale, with an average PSNR im… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_015:12 | N | hardcase | On denoising, for example, MAXIM-3S has only 21% FLOPs and 72% parameters of MIRNet [110]; on d… | MAXIM: Multi-Axis MLP for Image Proce… | 待标 |
| w3b:n:aioir_017:12 | N | hardcase | HIN brings 0.140 dB and 0.06 dB boost in PSNR on PRMID and CycleISP respectively. | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_018:06 | N | hardcase | Concretely, there are 2.4 dB, 0.65 dB, and 0.73 dB gains compared with the recent MPRNet on Rai… | Deep Generalized Unfolding Networks f… | 待标 |
| w3b:n:aioir_017:13 | N | hardcase | Our NAFNet achieves 0.3 dB absolute improvement in PSNR over the previous best method MPRNet [5… | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_017:14 | N | hardcase | On SIDD, our HINet achieves 0.11 dB absolute improvement in PSNR over the previous best method… | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_017:15 | N | hardcase | For example, with the help of HIN, DMPHN [57] increased 0.470 dB in PSNR on GoPro [31] dataset. | HINet: Half Instance Normalization Ne… | 待标 |
| w3b:n:aioir_011:09 | N | hardcase | On DND, to the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40… | Vision Transformers for Single Image… | 待标 |
| w3b:n:aioir_012:09 | N | hardcase | 3, OneRestore outperforms previous all-in-one re- storers by an average improvement of 0.64 dB… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_012:10 | N | hardcase | In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSN… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_012:11 | N | hardcase | In the light category, OneRestore achieves the highest scores across all benchmarks with an ave… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_012:12 | N | hardcase | Our framework outperforms previous methods on the lightest model scale, with an average PSNR im… | Complexity Experts are Task-Discrimin… | 待标 |
| w3b:n:aioir_015:13 | N | hardcase | Our proposed MIRNet model signiﬁcantly advances state-of-the-art performance on ﬁve image proce… | MAXIM: Multi-Axis MLP for Image Proce… | 待标 |

## 规则

1. 只按 claim 与所引 evidence 判断，不按论文常识或外部知识补全。
2. natural 的标签已复用；如你认为第一遍有误，可在 notes 写，但不要改 canonical 文件。
3. hard case 的 `hardcase_type` 不在标注表显示；按文本本身判断即可。
4. 表/图证据的 `null` 是“不可由文本判官判断”，不是“证据缺失”。
