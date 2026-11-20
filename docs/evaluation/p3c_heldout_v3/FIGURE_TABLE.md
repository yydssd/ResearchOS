# P3c v3 Table / Figure 证据清单（`null`）

> 这些 claim 的证据是表格/图数据转储，文本判官无法可靠判断；统一标 `null`，不计入 N 门禁。
> 每条 claim 后面直接接对应 PDF 页面截图，便于人工核对。

## w3b:n:aioir_015:01

- task: `aioir_015`
- label: `null`（table/figure evidence）
- source: `w3b_maxim.pdf` page 8

**claim**: The base setting with 1 stage, 32 width, and 3 depth reports 31.08 PSNR, 6.1M parameters, and 93.6G FLOPs, while the 3-stage variant at 32 width and 3 depth reports 32.44 PSNR, 22.2M parameters, and 346G FLOPs.

**evidence**: S W D PSNR Params FLOPs Base 1 32 3 31.08 6.1M 93.6G Wider 1 64 3 32.09 19.4M 309.9G 1 96 3 32.31 41.7M 648.9G Deeper 1 32 4 31.17 19.8M 121.6G 1 32 5 31.43 75.0M 153.4G More 2 32 3 31.82 14.1M 216.4G stages 3 32 3 32.44 22.2M 339.2G C.

![w3b:n:aioir_015:01](figure_table/w3b_n_aioir_015_01.png)

---

## w3b:n:aioir_015:07

- task: `aioir_015`
- label: `null`（table/figure evidence）
- source: `w3b_maxim.pdf` page 8

**claim**: In the reported variant comparison, M2-SA attains 39.85 PSNR with 12.5M parameters and 250G FLOPs, whereas M1-FFT uses 4.1M parameters and 71G FLOPs at 39.67 PSNR.

**evidence**: Variant PSNR Params FLOPs M1-FFT 39.67 4.1M 71G M1-MLP 39.75 5.4M 83G M1-gMLP 39.80 6.1M 93G M1-SA 39.79 5.3M 111G M2-FFT 39.74 10.1M 172G M2-MLP 39.70 12.7M 195G M2-gMLP 39.83 14.1M 216G M2-SA 39.85 12.5M 250G D.

![w3b:n:aioir_015:07](figure_table/w3b_n_aioir_015_07.png)

---

## w3b:n:aioir_016:01

- task: `aioir_016`
- label: `null`（table/figure evidence）
- source: `w3b_mprnet.pdf` page 6

**claim**: The paper states that experimental results on the DND benchmark with its SIDD-trained model show the model generalizes well to different image domains.

**evidence**: [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56 (1.6%) 0.867 (4.5%) DMPHN [88] 35.70 (3.3%) 0.948 (7.7%) 28.42 (3.2%) 0.860 (9.3%) MPRNet (Ours) 35.99 (0.0%) 0.952 (0.0%) 28.70 (0.0%) 0.873 (0.0%) ‡DeblurGAN-v2 [43] 36.44 (28.1%) 0.935 (56.9%) 29.69 (21.2%) 0.870 (40.0%) ‡SRN [71] 38.65 (7.3%) 0.965 (20.0%) 31.38 (4.3%) 0.909 (14.3%) ‡MPRNet (Ours) 39.31 (0.0%) 0.972 (0.0%) 31.76 (0.0%) 0.922 (0.0%) perimental results on the DND benchmark with our SIDD trained model demonstrates our model generalizes well to different image domains.

![w3b:n:aioir_016:01](figure_table/w3b_n_aioir_016_01.png)

---

## w3b:n:aioir_016:03

- task: `aioir_016`
- label: `null`（table/figure evidence）
- source: `w3b_mprnet.pdf` page 5

**claim**: On deraining datasets Test100, Rain100H, Rain100L, Test2800, and Test1200, the table lists average PSNR/SSIM of 22.48/0.796 for DerainNet, 22.88/0.744 for SEMI, 24.58/0.770 for DIDMDN, and 28.02/0.800 for UMRL.

**evidence**: Test100 [90] Rain100H [81] Rain100L [81] Test2800 [23] Test1200 [89] Average Methods PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ DerainNet [22] 22.77 0.810 14.92 0.592 27.03 0.884 24.31 0.861 23.38 0.835 22.48 (69.3%) 0.796 (61.3%) SEMI [77] 22.35 0.788 16.56 0.486 25.03 0.842 24.43 0.782 26.05 0.822 22.88 (67.8%) 0.744 (69.1%) DIDMDN [89] 22.56 0.818 17.35 0.524 25.23 0.741 28.13 0.867 29.65 0.901 24.58 (60.9%) 0.770 (65.7%) UMRL [82] 24.41 0.829 26.01 0.832 29.18 0.923 29.97 0.905 30.55 0.910 28.02 (41.9%) 0.880 (34.2%) RESCAN [47] 25.00 0.835 26.36 0.786 29.80 0.881 31.29 0.904 30.51 0.882 28.59 (37.9%) 0.857 (44.8%) PreNet [63] 24.81 0.851 26.77 0.858 32.44 0.950 31.75 0.916 31.36 0.911 29.42 (31.7%) 0.897 (23.3%) MSPFN [37] 27.50 0.876 28.66 0.860 32.40 0.933 32.82 0.930 32.39 0.916 30.75 (20.4%) 0.903 (18.6%) MPRNet (Ours) 30.27 0.897 30.41 0.890 36.40 0.965 33.64 0.938 32.91 0.916 32.73 (0.0%) 0.921 (0.0%) thors.

![w3b:n:aioir_016:03](figure_table/w3b_n_aioir_016_03.png)

---

## w3b:n:aioir_016:04

- task: `aioir_016`
- label: `null`（table/figure evidence）
- source: `w3b_mprnet.pdf` page 8

**claim**: The staged comparison lists 1-stage PSNR 29.55, 2-stage 30.10, and 3-stage 31.20, with further table values of 31.85, 30.43, 31.81, and 32.66 plus parameter counts from 5.6M to 60.9M.

**evidence**: [70] 1-stage 2-stages 3-stages PSNR 29.55 30.10 31.20 31.85 30.43 31.81 32.66 #Params (M) 60.9 6.8 21.7 23.0 5.6 11.3 20.1 Time (s) 0.21 0.57 1.07 0.34 0.04 0.08 0.18 be prohibitively high.

![w3b:n:aioir_016:04](figure_table/w3b_n_aioir_016_04.png)

---

## w3b:n:aioir_016:05

- task: `aioir_016`
- label: `null`（table/figure evidence）
- source: `w3b_mprnet.pdf` page 6

**claim**: The table lists MPRNet at 35.99 dB PSNR and 0.952 SSIM, its ‡ variant at 39.31 dB and 0.972 SSIM, SRN at 35.66 dB/0.947 SSIM, and DMPHN at 35.70 dB/0.948 SSIM.

**evidence**: [91] 35.48 (5.7%) 0.947 (9.4%) 27.80 (9.8%) 0.847 (17.0%) SRN [71] 35.66 (3.7%) 0.947 (9.4%) 28.56 (1.6%) 0.867 (4.5%) DMPHN [88] 35.70 (3.3%) 0.948 (7.7%) 28.42 (3.2%) 0.860 (9.3%) MPRNet (Ours) 35.99 (0.0%) 0.952 (0.0%) 28.70 (0.0%) 0.873 (0.0%) ‡DeblurGAN-v2 [43] 36.44 (28.1%) 0.935 (56.9%) 29.69 (21.2%) 0.870 (40.0%) ‡SRN [71] 38.65 (7.3%) 0.965 (20.0%) 31.38 (4.3%) 0.909 (14.3%) ‡MPRNet (Ours) 39.31 (0.0%) 0.972 (0.0%) 31.76 (0.0%) 0.922 (0.0%) perimental results on the DND benchmark with our SIDD trained model demonstrates our model generalizes well to different image domains.

![w3b:n:aioir_016:05](figure_table/w3b_n_aioir_016_05.png)

---

## w3b:n:aioir_020:03

- task: `aioir_020`
- label: `null`（table/figure evidence）
- source: `w3b_cycleisp.pdf` page 6

**claim**: In the reported table, the proposed method records RAW PSNR/SSIM of 59/0.993 and sRGB PSNR/SSIM of 39.47/0.918.

**evidence**: RAW sRGB Method PSNR ↑ SSIM ↑ PSNR ↑ SSIM ↑ EPLL [67] 40.73 0.935 25.19 0.842 GLIDE [56] 41.87 0.949 25.98 0.816 TNRD [14] 42.77 0.945 26.99 0.744 FoE [49] 43.13 0.969 27.18 0.812 MLP [9] 43.17 0.965 27.52 0.788 KSVD [3] 43.26 0.969 27.41 0.832 DnCNN [64] 43.30 0.965 28.24 0.829 NLM [8] 44.06 0.971 29.39 0.846 WNNM [27] 44.85 0.975 29.54 0.888 BM3D [15] 45.52 0.980 30.95 0.863 Ours 52.41 0.993 39.47 0.918 dataset [31] and split them into a ratio of 90:5:5 for training, validation and testing.

![w3b:n:aioir_020:03](figure_table/w3b_n_aioir_020_03.png)

---
