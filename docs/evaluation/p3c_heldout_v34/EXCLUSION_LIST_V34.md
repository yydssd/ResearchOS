# EXCLUSION LIST v3.4（p3c held-out v3.4）

本清单供 v3.4 及后续 packet 审查复用：**22 篇硬排除**（v3.3 12 篇 + v3.2 10 篇）必须标题、arXiv id、PDF、方法姊妹篇零重叠；其余历史论文/本地 PDF/缓存 id 为**建议规避池**（advisory），机器比对命中时只告警不判失败。

## 归一化口径

- 标题 key：`re.sub(r"[^a-z0-9]+", "", title.lower())`（小写、去标点与空格）。
- arXiv id：从 source_url / 本地路径提取 `XXXX.XXXXX`；与硬排除集合做精确匹配。
- 姊妹篇判定：同方法不同缩写/同谱系续作在硬排除时视同重叠（人工复核，机器校验覆盖标题与 id）。

## 硬排除 22 篇

| # | 来源 | 标题 | arXiv id | 归一化标题 key |
|---|------|------|----------|----------------|
| 1 | v3.3 | Remote Sensing Image Change Detection with Transformers | 2103.00208 | `remotesensingimagechangedetectionwithtransformers` |
| 2 | v3.3 | Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images | 2201.01266 | `swinunetrswintransformersforsemanticsegmentationofbraintumorsinmriimages` |
| 3 | v3.3 | 3D Gaussian Splatting for Real-Time Radiance Field Rendering | 2308.04079 | `3dgaussiansplattingforrealtimeradiancefieldrendering` |
| 4 | v3.3 | Masked Autoencoders Are Scalable Vision Learners | 2111.06377 | `maskedautoencodersarescalablevisionlearners` |
| 5 | v3.3 | Visual Instruction Tuning | 2304.08485 | `visualinstructiontuning` |
| 6 | v3.3 | ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning | 2203.10244 | `chartqaabenchmarkforquestionansweringaboutchartswithvisualandlogicalreasoning` |
| 7 | v3.3 | Adding Conditional Control to Text-to-Image Diffusion Models | 2302.05543 | `addingconditionalcontroltotexttoimagediffusionmodels` |
| 8 | v3.3 | PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation | 1612.00593 | `pointnetdeeplearningonpointsetsfor3dclassificationandsegmentation` |
| 9 | v3.3 | Robust Speech Recognition via Large-Scale Weak Supervision | 2212.04356 | `robustspeechrecognitionvialargescaleweaksupervision` |
| 10 | v3.3 | TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis | 2210.02186 | `timesnettemporal2dvariationmodelingforgeneraltimeseriesanalysis` |
| 11 | v3.3 | Learning Transferable Visual Models From Natural Language Supervision | 2103.00020 | `learningtransferablevisualmodelsfromnaturallanguagesupervision` |
| 12 | v3.3 | CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation | 2109.00859 | `codet5identifierawareunifiedpretrainedencoderdecodermodelsforcodeunderstandingandgeneration` |
| 13 | v3.2 | Vision Transformers for Single Image Dehazing | — | `visiontransformersforsingleimagedehazing` |
| 14 | v3.2 | Complexity Experts are Task-Discriminative Learners for Any Image Restoration | — | `complexityexpertsaretaskdiscriminativelearnersforanyimagerestoration` |
| 15 | v3.2 | DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior | — | `diffbirtowardsblindimagerestorationwithgenerativediffusionprior` |
| 16 | v3.2 | SwinIR: Image Restoration Using Swin Transformer | — | `swinirimagerestorationusingswintransformer` |
| 17 | v3.2 | MAXIM: Multi-Axis MLP for Image Processing | — | `maximmultiaxismlpforimageprocessing` |
| 18 | v3.2 | Multi-Stage Progressive Image Restoration | — | `multistageprogressiveimagerestoration` |
| 19 | v3.2 | HINet: Half Instance Normalization Network for Image Restoration | — | `hinethalfinstancenormalizationnetworkforimagerestoration` |
| 20 | v3.2 | Deep Generalized Unfolding Networks for Image Restoration | — | `deepgeneralizedunfoldingnetworksforimagerestoration` |
| 21 | v3.2 | FFA-Net: Feature Fusion Attention Network for Single Image Dehazing | — | `ffanetfeaturefusionattentionnetworkforsingleimagedehazing` |
| 22 | v3.2 | CycleISP: Real Image Restoration via Improved Data Synthesis | — | `cycleisprealimagerestorationviaimproveddatasynthesis` |

## 建议规避池（advisory，非硬判失败）

- **holdout-cache**：40 条（arXiv id 40 个，标题 0 条）
- **local-pdfs**：22 条（arXiv id 0 个，标题 22 条）
- **p3c_expand**：83 条（arXiv id 0 个，标题 83 条）
- **p3c_heldout_v2**：113 条（arXiv id 0 个，标题 113 条）
- **v33-backup**：7 条（arXiv id 7 个，标题 0 条）

advisory 明细（标题 / id / key）落盘于 `work/exclusion_pool_v34.json`，由 `work/build_exclusion.py` 从 v3/v2/expand packet、`data/pdfs` 本地 PDF 首页、`.holdout_cache` HTML id 与 v33 备选未采用 id 自动采集。

## 复用方式

`work/seed_selfcheck_v34.py` 读取 `work/exclusion_pool_v34.json`：
1. 对 `hard` 集合做归一化标题 key + arXiv id 双向精确匹配，命中即自检失败；
2. 对 `advisory` 集合命中仅写入 `warnings`；
3. 后续装配 packet 时，新增种子须先过本清单再入库。
