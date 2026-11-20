# P3c Held-out v2 — 8 条 hard-case 复核表

> 本表仅供人工复核。逐条阅读 Claim 与 Evidence（含上下文）后，在
> `label`
> 处填写标签；模型侧预测与理由单独存放在同目录
> `adjudication_key.json`
> ，
> **标完后再打开对照**
> ，避免先入为主。
>
> **2026-11-21 已填完**：canonical 标签见 `labels_user.v2_hardcase.json`；重评分与口径结论见 `HARDCASE_RESCORE.md`。

## 两个待裁口径问题（本表不预设答案）



1. **范围宽于证据（scope）**：claim 的范围比 evidence 宽（例如 benchmark 数量不符、数据集名单多出或少掉）→ 应判 `supported` 还是 `partial`？

2. **逐字句但比较对象未点名（verbatim /comparison object）**：claim 与 evidence 逐字相同，但比较对象（baseline / 对照方法）在引句中未点名，只出现在相邻句 → 应判 `supported`（V2 口径）还是 `partial`（v3 口径）？

## 填表说明



* `label` 四选一：`supported` / `partial` / `unsupported` / `unclear`；`notes` 可选，记录判断依据或存疑点。

* 上下文（context\_before /context\_sentence/context\_after）原样摘自 packet；`context_missing` 为 true 时已如实标注。

* 本表 8 条之外的其余 hard-case 暂按当前 `supported` 保留，**待用户复核后更新**。

## ho2:aioir\_010:11



* source\_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

* risk\_tags: footnote

**Claim**

> Our Retinexformer significantly outperforms state-of- the-art Retinex-based deep learning methods including DUPE (DeepUPE [49]), ReNet (RetinexNet [54]), KinD [66], and RUAS [30] on six low-light image enhancement benchmarks.

**Evidence**

> Exten- sive quantitative and qualitative experiments show that our Retinexformer dramatically outperforms SOTA methods on thirteen datasets.



* context\_before: Finally, our Retinexformer is derived by plugging IGT into ORF.

* context\_sentence: Exten- sive quantitative and qualitative experiments show that our Retinexformer dramatically outperforms SOTA methods on thirteen datasets.

* context\_after: The results of user study and low-light de- tection also demonstrate the practical values of our method.

* **label**:  ”unsupported“

* **notes**:” 一个是‘six-lowlight’，一个是‘thirteen datasets’“

## ho2:aioir\_010:25



* source\_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

* risk\_tags: footnote

**Claim**

> Especially on SID [9], SDSD [48]-indoor, and LOL-v2 [59]-synthetic, the improvements are over 6 dB.

**Evidence**

> Especially on SID and SDSD datasets that are severely corrupted by noise and arti- facts, the improvements are over 6 dB, as plotted in Fig.



* context\_before: 1.

* context\_sentence: Especially on SID and SDSD datasets that are severely corrupted by noise and arti- facts, the improvements are over 6 dB, as plotted in Fig.

* context\_after: 1.

* **label**:"partial"

* **notes**:

## ho2:aioir\_010:08



* source\_title: Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement

* risk\_tags: verbatim

**Claim**

> However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.

**Evidence**

> However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.



* context\_before: When compared with the recent best method SNR-Net, our method achieves 0.55, 1.32, 1.53, 1.57, 0.66, 0.33, 1.18, and 1.13 dB improvements on LOL-v1, LOL-v2-real, LOL- v2-synthetic, SID, SMID, SDSD-indoor, SDSD-outdoor, and FiveK datasets.

* context\_sentence: However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35) FLOPS.

* context\_after: (无)

* **label**:"supported"

* **notes**:

## ho2:aioir\_009:04



* source\_title: Simple Baselines for Image Restoration

* risk\_tags: footnote, verbatim

**Claim**

> We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].

**Evidence**

> We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule[24].



* context\_before: 16 GMACs of computational budget, gradient clip, and PSNR loss.

* context\_sentence: We train mod- els with Adam\[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) for total 200K iterations with the initial learning rate 1e−3 gradually reduced to 1e−6 with the cosine annealing schedule\[24].

* context\_after: The training patch size is 256 × 256 and batch size is 32.

* **label**:"supported"

* **notes**:

## ho2:aioir\_006:02



* source\_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

* risk\_tags: footnote, qualifier, verbatim

**Claim**

> Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset [29], Restormer achieves 0.37 dB gain over the previous best CNN-based method DRUNet [99], and 0.31 dB boost over the recent 7.

**Evidence**

> Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset [29], Restormer achieves 0.37 dB gain over the previous best CNN-based method DRUNet [99], and 0.31 dB boost over the recent 7.



* context\_before: Our Restormer achieves state-of-the-art performance un- der both experimental settings on different datasets and noise levels.

* context\_sentence: Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 dataset \[29], Restormer achieves 0.37 dB gain over the previous best CNN-based method DRUNet \[99], and 0.31 dB boost over the recent 7.

* context\_after: (无)

* **label**:"supported"

* **notes**:

## ho2:aioir\_006:08



* source\_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

* risk\_tags: verbatim

**Claim**

> PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al.

**Evidence**

> PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al.



* context\_before: (无)

* context\_sentence: PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al.

* context\_after: \[23] DBGAN \[100] MTRNN \[58] 19.45 dB 24.85 dB 25.20 dB 25.67 dB 24.33 dB 26.96 dB Blurry Image DMPHN \[94] Suin et al.

* **label**:"supported"

* **notes**:

## ho2:aioir\_007:24



* source\_title: Uformer: A General U-Shaped Transformer for Image Restoration

* risk\_tags: verbatim

**Claim**

> GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.

**Evidence**

> GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.



* context\_before: The top sample comes from SIDD while the bottom one is from DND.

* context\_sentence: GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑ Nah et al.

* context\_after: \[42] 29.08 0.914 25.73 0.874 32.51 0.841 27.87 0.827 DeblurGAN \[27] 28.70 0.858 24.51 0.871 33.79 0.903 27.97 0.834 Xu et al.

* **label**:"supported"

* **notes**:

## ho2:aioir\_006:04



* source\_title: Restormer: Efficient Transformer for High-Resolution Image Restoration

* risk\_tags: verbatim

**Claim**

> To reduce the com- putational loads, these methods either apply SA on small spatial windows of size 8×8 around each pixel [44, 80], or 1 arXiv:2111.09881v2 [
> cs.CV
> ] 11 Mar 2022.

**Evidence**

> To reduce the com- putational loads, these methods either apply SA on small spatial windows of size 8×8 around each pixel [44, 80], or 1 arXiv:2111.09881v2  [
> cs.CV
> ]  11 Mar 2022.



* context\_before: Recently, few efforts have been made to tailor Transformers for image restoration tasks \[13,44,80].

* context\_sentence: To reduce the com- putational loads, these methods either apply SA on small spatial windows of size 8×8 around each pixel \[44, 80], or 1 arXiv:2111.09881v2  \[cs.CV]  11 Mar 2022.

* context\_after: (无)

* **label**:""supported

* **notes**: