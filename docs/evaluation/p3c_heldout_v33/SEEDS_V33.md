# fresh v3.3 held-out 种子清单（p3c_heldout_v33）

- 用途：为 citation-support 判官 fresh v3.3 复验重建 claim packet 提供**种子论文与可引用句子素材**。本目录只交付种子、OA PDF、全文文本与句库；**不写 claim、不生成 packet、不打标签**。
- 句库全部逐字摘自对应 PDF 解析文本，`seeds_v33.json` 中每条记录含 `char_start/char_end` 偏移与 `locator`（页码/小节）；偏移由 `seed_selfcheck.py` 校验可被 `text.find()` 命中。
- 排除范围：v3.2 十篇、v2 held-out 五篇、p3c_expand 六篇（去雾 / 通用复原 / 去雨 / 去噪 / 超分 / 低光 / 水下 / 天气退化），自查脚本对旧 packet 的 `source_title` 做规范化标题 + 方法名双查，零命中。

## 1. 种子论文总表（12 篇）

| # | slug | 标题 | 方法缩写 | 标题含缩写 | 领域 / 任务 | venue / year | license | 页数 | sha256(前12) |
|---|------|------|----------|:--------:|-------------|--------------|---------|:---:|-------------|
| 1 | bit-change-detection | Remote Sensing Image Change Detection with Transformers | BIT | 否 | remote sensing / bi-temporal image change detection | IEEE Transactions on Geoscience and Remote Sensing 2022 | arXiv 公开预印本（页面无 CC 徽章） | 14 | 289dcedb0c7e |
| 2 | swin-unetr-brain-tumor | Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images | Swin UNETR | 是 | medical imaging / brain tumor MRI 3D semantic segmentation | BrainLes Workshop @ MICCAI 2022 | CC BY-NC-ND 4.0 | 13 | 02222608b645 |
| 3 | gaussian-splatting | 3D Gaussian Splatting for Real-Time Radiance Field Rendering | 3D Gaussian Splatting | 否 | 3D vision / novel view synthesis / radiance field rendering | ACM Transactions on Graphics (SIGGRAPH) 2023 | CC BY 4.0 | 14 | f4c0c9f27e2d |
| 4 | mae-scalable-vision | Masked Autoencoders Are Scalable Vision Learners | MAE | 否 | computer vision / self-supervised image representation pre-training | CVPR 2022 | CC BY 4.0 | 14 | 1b490443925c |
| 5 | llava-visual-instruction | Visual Instruction Tuning | LLaVA | 否 | multimodal / large multimodal model visual instruction tuning | NeurIPS (Oral) 2023 | CC BY 4.0 | 25 | dc8bace378a2 |
| 6 | chartqa-chart-qa | ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning | ChartQA | 是 | document understanding / chart question answering benchmark | Findings of ACL 2022 | CC BY 4.0 | 17 | 3b1d863e6f9c |
| 7 | controlnet-conditional | Adding Conditional Control to Text-to-Image Diffusion Models | ControlNet | 否 | generative AI / controllable text-to-image diffusion generation | ICCV 2023 | arXiv 公开预印本（页面无 CC 徽章） | 12 | 1539c841018c |
| 8 | pointnet-point-sets | PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation | PointNet | 是 | point cloud / 3D shape classification and point segmentation | CVPR 2017 | arXiv 公开预印本（页面无 CC 徽章） | 19 | f13e3b3c744a |
| 9 | whisper-asr | Robust Speech Recognition via Large-Scale Weak Supervision | Whisper | 否 | speech / audio / zero-shot multilingual automatic speech recognition | OpenAI technical report 2022 | arXiv 公开预印本（页面无 CC 徽章） | 28 | 6337bde031b2 |
| 10 | timesnet-time-series | TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis | TimesNet | 是 | time series / general time series analysis (forecasting / imputation / anomaly / classification) | ICLR 2023 | CC BY-NC-ND 4.0 | 23 | a45cb3d35c7b |
| 11 | clip-transferable-vision | Learning Transferable Visual Models From Natural Language Supervision | CLIP | 否 | multimodal / image-text contrastive representation learning / zero-shot transfer | ICML 2021 | arXiv 公开预印本（页面无 CC 徽章） | 48 | 6478b6e571a7 |
| 12 | codet5-code-pretrain | CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation | CodeT5 | 是 | code intelligence / code understanding and generation pre-training | EMNLP 2021 | CC BY-NC-SA 4.0 | 13 | 095c9374519e |

**标题形态计数**：标题含方法缩写 **5** 篇（要求 ≥5）；标题为通用描述型、不含缩写 **7** 篇（要求 ≥4）。

## 2. 与排除清单的差异说明 + 选题适用性

### bit-change-detection — Remote Sensing Image Change Detection with Transformers

- **题材差异**：遥感双时相影像变化检测：输入两期卫星影像、输出变化图，建模的是地物类别变化，不涉及雾/雨/噪/模糊/低光等退化因素，与排除清单的去雾、复原、去雨、去噪、超分、低光整组题材不同。
- **为什么适合做 claim 素材**：正文给出三个变化检测数据集上的 F1/IoU 点数对比（如 1.7/2.4/10.8 points）与参数量倍数，结果句自带基线方法与数值，脱离表格可读。
- 来源：https://arxiv.org/abs/2103.00208 ｜ 全文 69323 字符 ｜ PDF 6370521 字节 ｜ 14 页

### swin-unetr-brain-tumor — Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

- **题材差异**：医学影像 3D 语义分割：对象是 MRI 体数据中的脑肿瘤解剖结构划分，属体素级识别任务，不是对退化自然图像做像素修复。
- **为什么适合做 claim 素材**：含 5 折 Dice/Hausdorff 指标行与官方挑战榜单排名表述，量化结果与对比方法明确，可直接支撑 supported/partial 判定。
- 来源：https://arxiv.org/abs/2201.01266 ｜ 全文 34935 字符 ｜ PDF 844855 字节 ｜ 13 页

### gaussian-splatting — 3D Gaussian Splatting for Real-Time Radiance Field Rendering

- **题材差异**：3D 新视角合成 / 辐射场渲染：从标定相机与稀疏点云重建可实时渲染的 3D 高斯场景表示，研究视角合成质量与渲染效率，与图像退化复原无关。
- **为什么适合做 claim 素材**：PSNR 对比 Mip-NeRF360、渲染 FPS、高斯数量与模型大小等多组数值，同时覆盖质量、速度与表示规模的权衡句。
- 来源：https://arxiv.org/abs/2308.04079 ｜ 全文 78663 字符 ｜ PDF 35829709 字节 ｜ 14 页

### mae-scalable-vision — Masked Autoencoders Are Scalable Vision Learners

- **题材差异**：自监督视觉表征预训练：掩码自编码器学习可迁移视觉特征，研究预训练规模与表征能力，不属于任何复原/修复任务。
- **为什么适合做 claim 素材**：ImageNet 上 AP/Acc 点数对比监督预训练（2.4 / 3.7 points、87.8% 等），句子自带对照基线与数据集名。
- 来源：https://arxiv.org/abs/2111.06377 ｜ 全文 60852 字符 ｜ PDF 7445748 字节 ｜ 14 页

### llava-visual-instruction — Visual Instruction Tuning

- **题材差异**：多模态指令微调：图文对话大模型，研究视觉指令跟随与多轮问答能力，输出是语言而非复原像素。
- **为什么适合做 claim 素材**：含多模态能力的定性定量结论与指令微调数据规模表述，own_name 指代句充足，适合别名对照组取材。
- 来源：https://arxiv.org/abs/2304.08485 ｜ 全文 91196 字符 ｜ PDF 5906135 字节 ｜ 25 页

### chartqa-chart-qa — ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

- **题材差异**：文档与图表理解：输入图表图像 + 自然语言问题，输出答案文本，研究视觉与逻辑推理，不做图像增强或修复。
- **为什么适合做 claim 素材**：DVQA / ChartQA 准确率百分比与 margin（94.54%、14.5%、16.49%、41.56%→51.84%），对比 PReFIL、VLT5、VisionTaPas 等基线。
- 来源：https://arxiv.org/abs/2203.10244 ｜ 全文 61725 字符 ｜ PDF 2938574 字节 ｜ 17 页

### controlnet-conditional — Adding Conditional Control to Text-to-Image Diffusion Models

- **题材差异**：生成式可控文生图：从文本/空间条件生成新图像并约束结构，研究生成控制，方向是 synthesis 而非 restoration。
- **为什么适合做 claim 素材**：含用户偏好排名实验（12 名用户、20 组、100 次排名）与训练稳健性/可扩展性表述，条件生成场景的结果与权衡句齐备。
- 来源：https://arxiv.org/abs/2302.05543 ｜ 全文 53855 字符 ｜ PDF 16345157 字节 ｜ 12 页

### pointnet-point-sets — PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

- **题材差异**：点云 3D 分类与分割：操作无序三维点集，属几何深度学习，输入不是 2D 退化图像。
- **为什么适合做 claim 素材**：点云分类/分割准确率与输入变换增益（0.8%）等数值，指标体系独立于 2D 视觉，对比方法明确。
- 来源：https://arxiv.org/abs/1612.00593 ｜ 全文 67780 字符 ｜ PDF 9083131 字节 ｜ 19 页

### whisper-asr — Robust Speech Recognition via Large-Scale Weak Supervision

- **题材差异**：语音 / 音频模态：大规模弱监督多语自动语音识别，输出转写文本，与图像处理完全不同模态。
- **为什么适合做 claim 素材**：680,000 小时训练规模、LibriSpeech WER 2.5、CoVoST2 BLEU 6.7 等多语言多任务数值，范围表述与评测局限句丰富。
- 来源：https://arxiv.org/abs/2212.04356 ｜ 全文 112271 字符 ｜ PDF 1008644 字节 ｜ 28 页

### timesnet-time-series — TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

- **题材差异**：通用时序分析：覆盖预测、补全、异常检测、分类，对象是结构化时间序列，非图像信号。
- **为什么适合做 claim 素材**：五任务平均准确率 73.6%、80% cases 上 SOTA、异常检测 F1 76.88% 等跨基准对比，覆盖预测/分类/异常检测多形态。
- 来源：https://arxiv.org/abs/2210.02186 ｜ 全文 120267 字符 ｜ PDF 4106684 字节 ｜ 23 页

### clip-transferable-vision — Learning Transferable Visual Models From Natural Language Supervision

- **题材差异**：图文对比表征学习：研究自然语言监督下的跨模态对齐与零样本迁移，不是复原任务。
- **为什么适合做 claim 素材**：36 数据集平均表现、95% 错误率下降、超 20% 准确率、Kinetics700 14.5% 等零样本迁移数值，对比 ResNet-50 等基线。
- 来源：https://arxiv.org/abs/2103.00020 ｜ 全文 225102 字符 ｜ PDF 6813639 字节 ｜ 48 页

### codet5-code-pretrain — CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

- **题材差异**：代码智能：程序代码模态的统一编码器-解码器预训练，面向代码理解与生成，与视觉复原无关。
- **为什么适合做 claim 素材**：CodeBLEU +4.7、accuracy +2.6、EM +4.8、标识符 F1 99% 等代码任务指标，对比 PLBART、CodeBERT 等基线。
- 来源：https://arxiv.org/abs/2109.00859 ｜ 全文 56769 字符 ｜ PDF 495072 字节 ｜ 13 页

## 3. 文本提取特征说明

- `text/<slug>.txt` 为 UTF-8 全文：连字（ﬁ/ﬂ/ﬀ/ﬃ/ﬄ/ﬅ/ﬆ）已规范化为普通字母，连续空白折叠为单空格，并在页间插入 `[[PAGE n]]` 页码标记；选中句均不跨页码标记。
- PDF 行尾断词产生的连字符（如 `pre- training`、`token- based`）在 txt 中**逐字保留、未做词合并**；这是逐字保真产物，`text.find()` 可正常命中，与旧 packet 口径一致。
- 部分结果句直接取自 PDF 表格文本，方法名与指标数字同行；表格行句较短但含具体数值与对比对象。
- 许可：标注 CC 的论文按 arXiv 页面/出版社 OA 记录；无 CC 徽章的 arXiv 预印本记为“arXiv non-exclusive distribution license; publicly accessible preprint”，PDF 公开可下载、无需付费或登录。

## 4. 淘汰记录（筛选过程留痕）

1. **arXiv:2103.00254** — 候选 ID 记忆有误，实际指向 *How to Issue a Central Bank Digital Currency*（金融 / 数字货币），与遥感变化检测目标不符；弃用，改下 arXiv:2103.00208（BIT）。
2. **arXiv:2308.09713** — 候选 ID 记忆有误，实际指向 *Dynamic 3D Gaussians: Tracking by Persistent Dynamic View Synthesis*（动态场景追踪），非目标静态 3D 高斯泼溅；弃用，改下 arXiv:2308.04079。
3. **arXiv:2310.19512（VideoCrafter1）** — 可提取正文中带指标与对比对象的结果句不足，定量结论集中在图表内，不满足“正文有可引用数值结果”的硬约束，淘汰。
4. **备选未采用（PDF 存于工作区 scratch_backups，未进入交付目录）**：arXiv:2211.15664 Donut、2305.16291 Voyager、2211.09800 InstructPix2Pix、2211.14730 PatchTST、1710.10903 GAT、2003.08934 NeRF、2004.02349 TAPAS；部分因题材与已选篇重复，部分因正文量化句不足或形态不匹配。

## 5. 安全扫描

- 交付目录内非 PDF 文本文件已扫描：常见密钥短横线前缀（前缀后接长串字母数字的形态）、Authorization 令牌头、API 参数字段名、外部密钥文件名，**0 命中**；短横线加两个字母的子串仅出现在逐字摘录的断词复合词内部，不是密钥前缀。
- 未读取任务中指定路径的外部密钥文件；未执行 git commit；未改动 `docs/evaluation/p3c_heldout_v3/` 下任何文件。

## 6. 自查脚本输出（`seed_selfcheck.py`，原样粘贴）

```
== v3.3 seed self-check ==
seeds loaded: 12
excluded titles on file: 363
title contains abbrev: 5 ; plain title: 7

-- per-seed counts --
  bit-change-detection         R=5 M=3 T=2 S=2 O=3
  swin-unetr-brain-tumor       R=6 M=3 T=3 S=3 O=3
  gaussian-splatting           R=7 M=3 T=3 S=3 O=3
  mae-scalable-vision          R=6 M=3 T=3 S=3 O=3
  llava-visual-instruction     R=8 M=3 T=3 S=3 O=3
  chartqa-chart-qa             R=6 M=3 T=3 S=3 O=3
  controlnet-conditional       R=6 M=3 T=3 S=3 O=3
  pointnet-point-sets          R=7 M=3 T=3 S=3 O=3
  whisper-asr                  R=7 M=3 T=3 S=3 O=3
  timesnet-time-series         R=6 M=3 T=3 S=3 O=3
  clip-transferable-vision     R=8 M=3 T=3 S=3 O=3
  codet5-code-pretrain         R=7 M=3 T=3 S=3 O=3

-- result --
ALL CHECKS PASSED (12 seeds, 221 sentences)
```

## 7. 交付物指纹

- `seeds_v33.json` sha256：`81a486ab8378b43dcae9ff69ea94300c811b8aebea6632e6977b1ccf38c3c0e1`
- 目录：`D:\ResearchOS\docs\evaluation\p3c_heldout_v33\`（`pdfs/`、`text/` 已在 `.gitignore` 中排除，不进 git；仅保留 sha256 与摘录句）。
