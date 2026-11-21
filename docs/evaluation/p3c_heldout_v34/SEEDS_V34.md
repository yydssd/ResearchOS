# SEEDS v3.4（p3c held-out v3.4 种子论文库）

- 种子数量：**12**；全部为 arXiv 公开预印本（无 CC 徽章，沿用 v33 许可口径），PDF 全文已落地 `pdfs/`，抽取文本落地 `text/`。
- 证据句桶：result_sentences 5 / mechanism_or_caption 3 / tradeoff_or_condition 2 / scope_statements 2 / own_name_sentences 3，每句带 `p.N` 页码与 char 偏移，逐字可回溯。
- 零重叠：与 v3.3（12）+ v3.2（10）共 22 篇硬排除论文标题/arXiv id 归一化比对零命中（见 `seed_selfcheck_v34.json`）。
- 自检：`work/seed_selfcheck_v34.py` → `seed_selfcheck_v34.json`，234 项检查全部通过，0 失败、0 告警。

## 总览

| # | slug | 缩写 | 领域 | 任务 | venue | 年份 | 数值结果句 | 标题含缩写 |
|---|------|------|------|------|-------|------|:----------:|:----------:|
| 1 | `detr-end-to-end-detection` | DETR | computer vision | end-to-end object detection | ECCV 2020 | 2020 | 4 | 否 |
| 2 | `segformer-semantic-segmentation` | SegFormer | computer vision | semantic segmentation | NeurIPS 2021 | 2021 | 5 | 是 |
| 3 | `vits-end-to-end-tts` | VITS | speech synthesis | end-to-end text-to-speech | ICML 2021 | 2021 | 5 | 否 |
| 4 | `diffusion-policy-visuomotor` | Diffusion Policy | robotics | visuomotor policy learning for manipulation | RSS 2023 (extended journal version, IJRR 2024) | 2023 | 5 | 是 |
| 5 | `lightgcn-graph-rec` | LightGCN | recommender systems | collaborative filtering recommendation | SIGIR 2020 | 2020 | 4 | 是 |
| 6 | `patchcore-industrial-anomaly` | PatchCore | industrial anomaly detection | unsupervised anomaly / defect detection | CVPR 2022 | 2021 | 5 | 否 |
| 7 | `hrnet-high-resolution-pose` | HRNet | computer vision | 2D human pose estimation | CVPR 2019 | 2019 | 5 | 否 |
| 8 | `efficientnet-model-scaling` | EfficientNet | computer vision | efficient CNN architecture and compound scaling | ICML 2019 | 2019 | 5 | 是 |
| 9 | `gin-powerful-gnn` | GIN | graph machine learning | graph representation learning and GNN expressive power | ICLR 2019 | 2018 | 5 | 否 |
| 10 | `chinchilla-compute-optimal-llm` | Chinchilla | large language models | compute-optimal pretraining and scaling laws | NeurIPS 2022 | 2022 | 5 | 否 |
| 11 | `slowfast-video-recognition` | SlowFast | video understanding | video action recognition | ICCV 2019 | 2018 | 5 | 是 |
| 12 | `roberta-robust-pretraining` | RoBERTa | natural language processing | self-supervised text encoder pretraining | ICML 2019 (arXiv preprint) | 2019 | 5 | 是 |

## 1. End-to-End Object Detection with Transformers

- **slug**：`detr-end-to-end-detection` ｜ **方法缩写**：DETR ｜ **arXiv**：https://arxiv.org/abs/2005.12872
- **领域 / 任务**：computer vision — end-to-end object detection
- **venue / 年份**：ECCV 2020（2020） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/detr-end-to-end-detection.pdf`（7634041 bytes，26 页，sha256 `d4b846bd44896e1d…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/detr-end-to-end-detection.txt`（66271 chars，sha256 `0d41333b1cc287e2…`）

### 为什么符合种子口径
端到端目标检测开山之作；COCO 上与重度调优的 Faster R-CNN 对比，AP/AP50/FPS/参数量等可引用数值齐全；明确提出 “our model / our approach” 自指表述。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.10 | 是 | Even though both Faster R-CNN and DETR are still likely to further improve with longer training, we can conclude that DE |
| result | p.10 | 是 | The model has 41.3M parameters, achieves 40.6 and 42.0 AP on short and long schedules respectively, and runs at 28 FPS,  |
| result | p.9 | — | DETR models achieve comparable results to heavily tuned Faster R-CNN baselines, having lower APS but greatly improved AP |
| result | p.11 | 是 | Both AP and AP50 improve after every layer, totalling into a very significant +8.2/9.5 AP improvement between the first  |
| result | p.10 | 是 | DETR-DC5 with the same number of parameters and similar FLOP count has higher AP, but is still significantly behind in A |
| tradeoff | p.8 | 是 | This modification increases the resolution by a factor of two, thus improving performance for small objects, at the cost |
| tradeoff | p.2 | — | It obtains, however, lower perfor- mances on small objects. |
| scope_statements | p.1 | — | We show that it significantly outperforms com- petitive baselines. |
| scope_statements | p.17 | — | The approach achieves comparable results to an optimized Faster R-CNN baseline on the chal- lenging COCO dataset. |

### 可写的 hardcase 类型
number_swap（41.3M 参数、40.6/42.0 AP、28 FPS、+8.2/9.5 AP）；scope_widen（COCO 基线对比、小目标 APS/APL 范围）；caption_or_mechanism（set prediction、并行解码设计）；trade_off_or_condition（DC5 分辨率加倍 vs 16× 计算成本、小目标短板）；alias_control（标题不含缩写 DETR，承担别名对照平衡）。

### 风险与备注
2020 年论文（近 3 年为优先项而非硬门槛）；标题不含方法缩写；AP 分短/长训练计划两个口径，装配时不得混用；句内连字（ﬀ/ﬁ）已在抽取阶段规范化。

## 2. SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers

- **slug**：`segformer-semantic-segmentation` ｜ **方法缩写**：SegFormer ｜ **arXiv**：https://arxiv.org/abs/2105.15203
- **领域 / 任务**：computer vision — semantic segmentation
- **venue / 年份**：NeurIPS 2021（2021） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/segformer-semantic-segmentation.pdf`（5780677 bytes，18 页，sha256 `6f8867c9600277fe…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/segformer-semantic-segmentation.txt`（54826 chars，sha256 `bf332b91f6699a73…`）

### 为什么符合种子口径
语义分割 Transformer 代表作；ADE20K/Cityscapes 双基准 mIoU、参数量、FLOPs、提速倍数数值密集；编码器+MLP 解码器机制描述清晰；标题含方法缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | For example, SegFormer-B4 achieves 50.3% mIoU on ADE20K with 64M parameters, being 5× smaller and 2.2% better than the p |
| result | p.1 | 是 | Our best model, SegFormer-B5, achieves 84.0% mIoU on Cityscapes validation set and shows excellent zero-shot robustness  |
| result | p.2 | 是 | On Citysapces, our lightweight model, SegFormer-B0, without accelerated implementations such as TensorRT, yields 71.9% m |
| result | p.2 | 是 | On ADE20K, this model sets a new state-of-the-art of 51.8% mIoU while being 4 × smaller than SETR. |
| result | p.8 | 是 | As shown, on ADE20K, SegFormer-B0 yields 37.4% mIoU using only 3.8M parameters and 8.4G FLOPs, outperforming all other r |
| tradeoff | p.9 | 是 | One limitation is that although our smallest 3.7M parameters model is smaller than the known CNN’s model, it is unclear  |
| tradeoff | p.7 | 是 | Moreover, our approach is less sensitive to differences in the test resolution: the accuracy drops 3.3% when using a pos |
| scope_statements | p.6 | 是 | On the other hand, our SegFormer-B5, the largest model, achieves state-of-the-art results on all three datasets, showing |
| scope_statements | p.1 | 是 | SegFormer achieves a new state-of-the-art 51.0% mIoU while being significantly more efficient than previous methods. |

### 可写的 hardcase 类型
number_swap（50.3%/84.0%/71.9%/51.8%/37.4% mIoU、64M/3.8M 参数、8.4G FLOPs、2.2%/3.3% 差值）；scope_widen（三数据集 SOTA、零样本鲁棒性范围）；caption_or_mechanism（分层 Transformer 编码器、MLP 解码器聚合）；trade_off_or_condition（3.7M 小模型局限、测试分辨率敏感度）；alias_swap（标题含 SegFormer）。

### 风险与备注
抽取文本 p.2 存在 “Citysapces” 连字/OCR 瑕疵，已规避含该拼写的选句；B0–B5 变体名较多，number_swap 装配须锁定具体变体。

## 3. Conditional Variational Autoencoder with Adversarial Learning for End-to-End Text-to-Speech

- **slug**：`vits-end-to-end-tts` ｜ **方法缩写**：VITS ｜ **arXiv**：https://arxiv.org/abs/2106.06103
- **领域 / 任务**：speech synthesis — end-to-end text-to-speech
- **venue / 年份**：ICML 2021（2021） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/vits-end-to-end-tts.pdf`（1973458 bytes，15 页，sha256 `53508ad4c9208cae…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/vits-end-to-end-tts.txt`（53473 chars，sha256 `c02b859b610b8e6d…`）

### 为什么符合种子口径
端到端 TTS 代表作；MOS/CMOS/推理速度表、消融 MOS 下降、数据集规模（13,100 片段/24 小时）均可引用；后验/先验编码器+对抗训练机制描述完整；标题不含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.6 | 是 | Removing the normalizing flow in the prior encoder results in a 1.52 MOS decrease from the baseline, demonstrating that  |
| result | p.6 | 是 | Replacing the linear-scale spectrogram for posterior input with the mel-spectrogram results in a quality degradation (-0 |
| result | p.8 | 是 | Model Speed (kHz) Real-time Glow-TTS + HiFi-GAN 606.05 ×27.48 VITS 1480.15 ×67.12 VITS (DDP) 2005.03 ×90.93 Recently, si |
| result | p.14 | 是 | Our model achieved -0.106 and -0.270 CMOS on the LJ Speech and the VCTK datasets, respectively, as in Table 5. |
| result | p.5 | 是 | The LJ Speech dataset consists of 13,100 short audio clips of a single speaker with a total length of approximately 24 h |
| tradeoff | p.7 | — | Note that Glow-TTS could increase the diversity of pitch by increasing the standard deviation of the prior distribution, |
| tradeoff | p.2 | 是 | In practice, we do not upsam- ple the whole latent variables z but use partial sequences as an input for the decoder, wh |
| scope_statements | p.6 | — | VITS outper- forms other TTS systems and achieves a similar MOS to that of ground truth. |
| scope_statements | p.8 | — | Our experimental results show that our method outperforms two-stage TTS systems and achieves close to human quality. |

### 可写的 hardcase 类型
number_swap（1.52 MOS、-0.19 MOS、606.05/1480.15/2005.03 kHz、×27.48/×67.12/×90.93 实时率、-0.106/-0.270 CMOS、13,100 片段）；scope_widen（LJ Speech/VCTK 两数据集、两阶段 vs 单阶段范围）；caption_or_mechanism（变分推断+归一化流+对抗训练、架构模块）；trade_off_or_condition（先验分布标准差与音高多样性、部分序列上采样）；alias_control（标题不含 VITS）。

### 风险与备注
p.8 速度对比句为表格整行 exact 子串，列间以空格分隔；CMOS 为负值，number_swap 改动符号时须保留负号口径。

## 4. Diffusion Policy: Visuomotor Policy Learning via Action Diffusion

- **slug**：`diffusion-policy-visuomotor` ｜ **方法缩写**：Diffusion Policy ｜ **arXiv**：https://arxiv.org/abs/2303.04137
- **领域 / 任务**：robotics — visuomotor policy learning for manipulation
- **venue / 年份**：RSS 2023 (extended journal version, IJRR 2024)（2023） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/diffusion-policy-visuomotor.pdf`（6192199 bytes，19 页，sha256 `b65c474b696a4802…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/diffusion-policy-visuomotor.txt`（93383 chars，sha256 `508a5bedc1b58a1f…`）

### 为什么符合种子口径
机器人操作策略扩散建模代表作；15 任务/4 基准成功率、98%/90% 成功率、50 epochs 等数值；闭环重规划与时序扩散 Transformer 机制明确；标题含方法名。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | We benchmark Diffusion Policy across 15 different tasks from 4 different robot manipulation benchmarks and find that it  |
| result | p.6 | 是 | We found Diffusion Policy to consistently outperform the prior state-of-the-art on all of the tested benchmarks, with an |
| result | p.8 | 是 | We find that Diffusion Policy copes well with this type of multimodality; it outperforms baselines on both tasks by a la |
| result | p.8 | 是 | This is especially true for the CLIP-trained ViT-B/16, which reaches 98% success rate with only 50 epochs of training. |
| result | p.10 | 是 | Diffusion policy is able to complete this task with 90% success rate over 20 trials. |
| tradeoff | p.4 | — | If performance is low due to task complexity or high-rate action changes, then the Time-series Diffusion Transformer for |
| tradeoff | p.13 | — | Second, diffusion policy has higher computational costs and inference latency compared to simpler methods like LSTM-GMM. |
| scope_statements | p.8 | 是 | 5.3 Key Findings Diffusion Policy outperforms alternative methods on all tasks and variants, with both state and vision  |
| scope_statements | p.13 | 是 | Through a comprehensive evaluation of 15 tasks in simulation and the real world, we demonstrate that diffusion-based vis |

### 可写的 hardcase 类型
number_swap（15 任务、4 基准、98% 成功率、50 epochs、90% 成功率/20 trials）；scope_widen（仿真+真实世界、state/vision 观测两类）；caption_or_mechanism（闭环重规划、时序扩散 Transformer、无未来状态推断）；trade_off_or_condition（高维动作变化下改用 Transformer 表述、相对 LSTM-GMM 更高计算成本与延迟）；alias_swap（标题含 Diffusion Policy）。

### 风险与备注
虽基于扩散建模，但与 v3.3 排除的 ControlNet 分属机器人策略与图像条件控制两条谱系，非姊妹篇，已人工复核；为 RSS 2023 扩展期刊版（IJRR 2024），venue 已标注双版本。

## 5. LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation

- **slug**：`lightgcn-graph-rec` ｜ **方法缩写**：LightGCN ｜ **arXiv**：https://arxiv.org/abs/2002.02126
- **领域 / 任务**：recommender systems — collaborative filtering recommendation
- **venue / 年份**：SIGIR 2020（2020） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/lightgcn-graph-rec.pdf`（1294898 bytes，10 页，sha256 `e48e4c27e4dc9ffd…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/lightgcn-graph-rec.txt`（59114 chars，sha256 `e29a6cde58b667f7…`）

### 为什么符合种子口径
推荐系统协同滤波简化代表作；Gowalla/Yelp2018/Amazon-Book 三数据集 recall/ndcg 提升幅度、数据集规模与密度表均可引用；传播规则公式与去除非线性/特征变换的消融清晰；标题含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | Such simple, linear, and neat model is much easier to implement and train, exhibiting substantial improvements (about 16 |
| result | p.6 | 是 | For example, on Gowalla the highest recall reported in the NGCF paper is 0.1570, while our LightGCN can reach 0.1830 und |
| result | p.6 | 是 | On average, the recall improvement on the three datasets is 16.52% and the ndcg improvement is 16.87%, which are rather  |
| result | p.7 | — | We can see that LightGCN consistently outperforms other methods on all three datasets, demonstrating its high effectiven |
| result | p.6 | 是 | Dataset User # Item # Interaction # Density Gowalla 29, 858 40, 981 1, 027, 370 0.00084 Yelp2018 31, 668 38, 048 1, 561, |
| tradeoff | p.2 | 是 | In such a case, given the ID embedding as the input, performing multiple layers of nonlinear feature transformation — wh |
| tradeoff | p.8 | — | This indicates that smoothing a node’s embedding with its first-order and second- order neighbors is very useful for CF, |
| scope_statements | p.6 | — | The main observations are as follows: • In all cases, LightGCN outperforms NGCF by a large margin. |
| scope_statements | p.9 | 是 | While for CF accuracy, LightGCN outperforms GCN by a large margin (over 15% improvement over NGCF). |

### 可写的 hardcase 类型
number_swap（16.0% 相对提升、0.1570→0.1830 recall、16.52%/16.87% 平均提升、29,858/40,981/1,027,370 等数据集统计）；scope_widen（三数据集一致优于 NGCF/GCN 的范围表述）；caption_or_mechanism（层间邻居聚合传播规则、去除冗余非线性与特征变换）；trade_off_or_condition（多层非线性变换在 CF 场景的负面作用、一二阶邻居平滑的边界）；alias_swap（标题含 LightGCN）。

### 风险与备注
p.6 数据集统计表整行以 exact 子串取句，逗号后保留原抽取空格（如 “29, 858”）；own_name 桶自指句均刻意不含 LightGCN 缩写，供别名类装配。

## 6. Towards Total Recall in Industrial Anomaly Detection

- **slug**：`patchcore-industrial-anomaly` ｜ **方法缩写**：PatchCore ｜ **arXiv**：https://arxiv.org/abs/2106.08265
- **领域 / 任务**：industrial anomaly detection — unsupervised anomaly / defect detection
- **venue / 年份**：CVPR 2022（2021） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/patchcore-industrial-anomaly.pdf`（15850530 bytes，18 页，sha256 `371ef2388859aa2a…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/patchcore-industrial-anomaly.txt`（63687 chars，sha256 `bc0586916070d4e4…`）

### 为什么符合种子口径
工业异常检测冷启动代表作；MVTec AD/MTD 图像级与像素级 AUROC、误差降低 57%、5/1 样本比等数值；memory bank + 贪心 coreset 子采样机制明确；标题不含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | On the challenging, widely used MVTec AD benchmark PatchCore achieves an image-level anomaly detection AUROC score of up |
| result | p.2 | 是 | It achieves state-of-the-art image-level detection scores on MVTec AD and MTD, with nearly perfect scores on MVTec AD (u |
| result | p.6 | 是 | Please note, that a reduc- tion from an error of 2.1% (PaDiM) to 0.9% for Patch- Core−25% means a reduction of the error |
| result | p.6 | 是 | In addition, PatchCore achieves state-of-the-art anomaly segmentation, both measured by pixelwise AUROC (Table 2, 98.1 v |
| result | p.8 | 是 | Compared to image-level memory approaches in [10], we find matching localization and detection performance with only 5/1 |
| tradeoff | p.7 | 是 | More global context can also be achieved by moving down the network hierarchy (see e.g. [10, 14]), however at the cost o |
| tradeoff | p.13 | — | However, as PatchCore outperforms adaptive methods, such adaptation would show most promise operating alongside pretrain |
| scope_statements | p.2 | 是 | Relying on the fact that an image can be already classified as anomalous as soon as a single patch is anomalous [14, 56] |
| scope_statements | p.8 | — | The result is a state-of-the-art cold-start image anomaly detection and lo- calization system with low computational cos |

### 可写的 hardcase 类型
number_swap（99.6% AUROC、2.1%→0.9% 误差、57% 误差下降、98.1 vs 97.x 像素 AUROC、5/1  nominal 样本比）；scope_widen（MVTec AD/MTD 两基准、图像级定位+检测范围）；caption_or_mechanism（中层 patch 特征、邻域感知 patch 特征记忆库、coreset 子采样）；trade_off_or_condition（网络层级下移换取全局上下文 vs 降低定位精度、自适应方法定位）；alias_control（标题不含 PatchCore）。

### 风险与备注
p.6 误差对比句含 “Patch- Core” 换行连字；Table 2 像素级 AUROC 数值在句内以 “98.1 versus 97.x” 形式出现，装配时以句内完整数值为准。

## 7. Deep High-Resolution Representation Learning for Human Pose Estimation

- **slug**：`hrnet-high-resolution-pose` ｜ **方法缩写**：HRNet ｜ **arXiv**：https://arxiv.org/abs/1902.09212
- **领域 / 任务**：computer vision — 2D human pose estimation
- **venue / 年份**：CVPR 2019（2019） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/hrnet-high-resolution-pose.pdf`（1815326 bytes，12 页，sha256 `a940b9a5799981a9…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/hrnet-high-resolution-pose.txt`（53409 chars，sha256 `39e0e328c4668a37…`）

### 为什么符合种子口径
2D 人体姿态估计代表作；COCO 关键点 AP/PKCh@0.5/MOTA、W32/W48 变体对比 SimpleBaseline/Hourglass 的提升点数齐全；并行高分辨率子网+交换单元机制清晰；标题不含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.6 | 是 | On the other hand, our small net- work, HRNet-W32, achieves an AP of 74.9. |
| result | p.6 | 是 | Considering the input size 384 × 288, our HRNet-W32 and HRNet-W48, get the 75.8 and 76.3 AP, which have 1.4 and 1.2 impr |
| result | p.6 | 是 | In comparison to the SimpleBaseline [72] that uses ResNet-152 as the backbone, our HRNet-W32 and HRNet- W48 attain 1.5 a |
| result | p.6 | 是 | Our HRNet-W32 achieves a 92.3 PKCh@0.5 score, and outperforms the stacked hourglass approach [40] and its extensions [58 |
| result | p.7 | 是 | Our big network - HRNet-W48 achieves the su- perior result, a 74.9 mAP score and a 57.9 MOTA score. |
| tradeoff | p.8 | — | This implies that our ap- proach is more advantageous in the real applications where the computation cost is also an imp |
| tradeoff | p.8 | 是 | The variant achieves an AP of 72.5, which is lower than the 73.4 AP of our small net, HRNet-W32. |
| scope_statements | p.6 | — | Our approach is significantly better than bottom-up approaches. |
| scope_statements | p.9 | 是 | Our models can achieve comparable performance as those networks specifically designed for image classifi- cation, such a |

### 可写的 hardcase 类型
number_swap（74.9 AP、75.8/76.3 AP、1.4/1.2/1.5/2.0 点提升、92.3 PKCh@0.5、57.9 MOTA、72.5 vs 73.4 AP）；scope_widen（自顶向下 vs 自底向上、跨任务可迁移范围）；caption_or_mechanism（并行子网交换单元、stage 残差单元结构）；trade_off_or_condition（计算成本敏感场景下的小模型优势、变体 AP 对比）；alias_control（标题不含 HRNet）。

### 风险与备注
2019 年论文；W32/W48 与输入分辨率 384×288 组合口径较多，number_swap 须锁定变体；部分句内含换行连字（“net- work”）。

## 8. EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks

- **slug**：`efficientnet-model-scaling` ｜ **方法缩写**：EfficientNet ｜ **arXiv**：https://arxiv.org/abs/1905.11946
- **领域 / 任务**：computer vision — efficient CNN architecture and compound scaling
- **venue / 年份**：ICML 2019（2019） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/efficientnet-model-scaling.pdf`（933600 bytes，11 页，sha256 `af6b1bd620f81bfa…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/efficientnet-model-scaling.txt`（44198 chars，sha256 `ecbda82e4a7339b7…`）

### 为什么符合种子口径
高效 CNN 架构与复合缩放代表作；ImageNet/CIFAR-100/Flowers top-1、参数量、FLOPs、提速/缩小倍数数值密集；深度/宽度/分辨率复合缩放机制与缩放律论证完整；标题含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | In particular, our EfficientNet-B7 achieves state-of-the-art 84.3% top-1 accuracy on ImageNet, while being 8.4x smaller  |
| result | p.1 | 是 | Our EfficientNets also transfer well and achieve state-of-the-art accuracy on CIFAR-100 (91.7%), Flowers (98.8%), and 3  |
| result | p.2 | 是 | Compared to the widely used ResNet-50 (He et al., 2016), our EfficientNet-B4 improves the top-1 accuracy from 76.3% to 8 |
| result | p.7 | 是 | For example, our EfficientNet-B3 achieves higher accuracy than ResNeXt- 101 (Xie et al., 2017) using 18x fewer FLOPS. |
| result | p.7 | 是 | In particular, our EfficientNet-B7 achieves 84.3% top1 accuracy with 66M parameters and 37B FLOPS, being more accurate b |
| tradeoff | p.4 | — | However, extremely wide but shallow networks tend to have difficul- ties in capturing higher level features. |
| tradeoff | p.5 | — | Notably, it is possible to achieve even better performance by searching for α, β, γ directly around a large model, but t |
| scope_statements | p.2 | 是 | Figure 1 summarizes the ImageNet perfor- mance, where our EfficientNets significantly outperform other ConvNets. |
| scope_statements | p.9 | — | Powered by this compound scaling method, we demonstrate that a mobile- size EfficientNet model can be scaled up very eff |

### 可写的 hardcase 类型
number_swap（84.3% top-1、8.4× 小/6.1× 快、91.7%/98.8%、76.3%→83.0% +6.7、18× fewer FLOPs、66M 参数/37B FLOPs）；scope_widen（ImageNet 跨 ConvNet、迁移到 3 个下游数据集范围）；caption_or_mechanism（复合系数 φ 统一缩放、卷积 FLOPs 与 d/w/r 比例关系）；trade_off_or_condition（过宽过浅网络的高层特征困难、大模型直接搜 α/β/γ 的成本）；alias_swap（标题含 EfficientNet）。

### 风险与备注
2019 年论文；B3/B4/B7 多变体与 ResNet-50/ResNeXt-101 对比句交错，装配时须核对对比对象。

## 9. How Powerful are Graph Neural Networks?

- **slug**：`gin-powerful-gnn` ｜ **方法缩写**：GIN ｜ **arXiv**：https://arxiv.org/abs/1810.00826
- **领域 / 任务**：graph machine learning — graph representation learning and GNN expressive power
- **venue / 年份**：ICLR 2019（2018） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/gin-powerful-gnn.pdf`（819821 bytes，17 页，sha256 `a6ebf80c2790b8ba…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/gin-powerful-gnn.txt`（62838 chars，sha256 `5cc7b2b4c5f65dfc…`）

### 为什么符合种子口径
GNN 表达力理论代表作；9 个图分类基准上 SUM-MLP(GIN-0)/MEAN-MLP 等变体准确率±标准差整表数值；WL 同构测试联系、求和/均值聚合器理论边界清晰；标题不含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.10 | 是 | SUM–MLP (GIN-0) 75.1 ± 5.1 52.3 ± 2.8 92.4 ± 2.5 57.5 ± 1.5 80.2 ± 1.9 89.4 ± 5.6 76.2 ± 2.8 64.6 ± 7.0 82.7 ± 1.7 |
| result | p.10 | 是 | MEAN–MLP 73.7 ± 3.7 52.3 ± 3.1 50.0 ± 0.0 20.0 ± 0.0 79.2 ± 2.3 83.5 ± 6.3 75.5 ± 3.4 66.6 ± 6.9 80.9 ± 1.8 |
| result | p.10 | 是 | Even if node degrees are provided as input features, mean-based GNNs perform much worse than sum-based GNNs (the accurac |
| result | p.10 | 是 | First, GINs, especially GIN-0, outperform (or achieve comparable performance as) the less powerful GNN variants on all t |
| result | p.10 | 是 | # graphs 1000 1500 2000 5000 5000 188 1113 344 4110 |
| tradeoff | p.7 | — | Thus, the mean captures the distribution (proportions) of elements in a multiset, but not the exact multiset. |
| tradeoff | p.7 | — | The mean aggregator may perform well if, for the task, the statistical and distributional information in the graph is mo |
| scope_statements | p.1 | — | We empirically validate our theoretical findings on a number of graph classification benchmarks, and demonstrate that ou |
| scope_statements | p.8 | — | In contrast, our results above provide a general framework for analyzing and characterizing the expressive power of a br |

### 可写的 hardcase 类型
number_swap（Table 1 九列准确率±标准差、9 数据集、各变体样本图数 1000/1500/…）；scope_widen（理论结论覆盖一类 GNN、跨 9 基准范围）；caption_or_mechanism（与 WL 测试联系、邻居集合表示、readout 函数）；trade_off_or_condition（均值捕获分布比例而非精确多重集合、均值聚合器适用条件）；alias_control（标题不含 GIN）。

### 风险与备注
2018 年论文；Table 1 抽取后列碎片化，两条 result 句以 exact 整行子串取句，列含义须回 PDF 表头核对；表格数值为准确率±标准差，number_swap 不得篡改标准差口径。

## 10. Training Compute-Optimal Large Language Models

- **slug**：`chinchilla-compute-optimal-llm` ｜ **方法缩写**：Chinchilla ｜ **arXiv**：https://arxiv.org/abs/2203.15556
- **领域 / 任务**：large language models — compute-optimal pretraining and scaling laws
- **venue / 年份**：NeurIPS 2022（2022） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/chinchilla-compute-optimal-llm.pdf`（6004349 bytes，36 页，sha256 `3fd3632a8ef48171…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/chinchilla-compute-optimal-llm.txt`（97355 chars，sha256 `f8fde472ef8f3530…`）

### 为什么符合种子口径
LLM 缩放律与计算最优预训练代表作；400+ 模型、70M–16B 参数、5–500B tokens、MMLU/LAMBADA/Wikitext103 准确率与困惑度数值齐全；风险分解函数形式与三种缩放估计方法机制明确；标题不含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | By training over 400 language models ranging from 70 million to over 16 billion parameters on 5 to 500 billion tokens, w |
| result | p.1 | 是 | As a highlight, Chinchilla reaches a state-of-the-art average accuracy of 67.5% on the MMLU benchmark, greater than a 7% |
| result | p.10 | 是 | On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity of 7.16 compared to 7.75 for Gopher. |
| result | p.11 | 是 | On this benchmark, Chinchilla significantly outperforms Gopher despite being much smaller, with an average accuracy of 6 |
| result | p.11 | 是 | Reading comprehension On the final word prediction dataset LAMBADA (Paperno et al., 2016), Chinchilla achieves 77.4% acc |
| tradeoff | p.15 | — | Whilst our method allows us to make predictions on how to scale large models when given additional compute, there are se |
| tradeoff | p.15 | — | Due to the cost of training large models, we only have two comparable training runs at large scale (Chinchilla and Gophe |
| scope_statements | p.1 | 是 | Chinchilla uniformly and significantly outperforms Gopher (280B), GPT-3 (175B), Jurassic-1 (178B), and Megatron-Turing N |
| scope_statements | p.15 | 是 | We directly test this hypothesis by training Chinchilla, a 70B parameter model, and show that it outperforms Gopher and  |

### 可写的 hardcase 类型
number_swap（400+ 模型、70M–16B 参数、5–500B tokens、67.5% MMLU、7% 提升、7.16 vs 7.75 困惑度、67.6%、77.4% LAMBADA、70B 参数）；scope_widen（对 Gopher/GPT-3/Jurassic-1/MT-NLG 的对比范围、给定算力下的预测适用边界）；caption_or_mechanism（风险分解函数形式 ˆL(N,D)、IsoFLOP 剖面、feed-forward 4×dmodel）；trade_off_or_condition（缩放预测的局限、大尺度仅 Chinchilla/Gopher 两组可比运行）；alias_control（标题不含 Chinchilla）。

### 风险与备注
p.6 函数形式含特殊数学符号（𝑁/𝐷/𝛼/𝛽），caption_or_mechanism 装配不得改写符号；p.15 局限句为条件型 trade-off，不承载数值。

## 11. SlowFast Networks for Video Recognition

- **slug**：`slowfast-video-recognition` ｜ **方法缩写**：SlowFast ｜ **arXiv**：https://arxiv.org/abs/1812.03982
- **领域 / 任务**：video understanding — video action recognition
- **venue / 年份**：ICCV 2019（2018） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/slowfast-video-recognition.pdf`（1459255 bytes，10 页，sha256 `0061172db8517452…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/slowfast-video-recognition.txt`（52103 chars，sha256 `f4d2a8192115e006…`）

### 为什么符合种子口径
视频动作识别双通道代表作；Kinetics-400/600/Charades/AVA 四基准 top-1/mAP、GFLOPs、参数量、相对提升齐全；Slow/Fast 双通道与侧向连接机制清晰；标题含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.4 | 是 | In comparison to the previous state-of-the-art [56] our best model provides 2.1% higher top-1 accuracy. |
| result | p.4 | 是 | In particular, our model (79.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%). |
| result | p.5 | 是 | SlowFast increases over this baseline by 3.1 mAP (to 42.1), while the extra NL leads to an additional 0.4 mAP. |
| result | p.6 | 是 | The default instantiations of the Slow and Fast path- way are very lightweight with only 27.3 and 6.4 GFLOPs, 32.4M and  |
| result | p.8 | 是 | Our method improves massively by 5.2 mAP (relative 28%) from 19.0 to 24.2. |
| tradeoff | p.4 | 是 | Our cost per spacetime view can be low (e.g., 36.1 GFLOPs), while still being accurate. |
| tradeoff | p.5 | — | It is seen that doubling the num- ber of frames in the Slow pathway increases performance (vertical axis) at double comp |
| scope_statements | p.2 | 是 | We evaluate our method on the Kinetics-400 [30], Kinetics-600 [3], Charades [43] and AVA [20] datasets. |
| scope_statements | p.8 | — | It achieves state-of-the-art accuracy for video ac- tion classification and detection. |

### 可写的 hardcase 类型
number_swap（2.1% top-1、79.8% vs 73.9%、+3.1 mAP→42.1、+0.4 mAP、27.3/6.4 GFLOPs、32.4M/0.53M 参数、5.2 mAP/相对 28%、19.0→24.2）；scope_widen（四数据集分类+检测范围）；caption_or_mechanism（Slow/Fast 通路分工、Fast 通路高分辨率与通道比 β、侧向连接）；trade_off_or_condition（36.1 GFLOPs 低成本下保持精度、Slow 通路加倍帧数带来双倍计算）；alias_swap（标题含 SlowFast）。

### 风险与备注
2018 年论文；动作分类（Kinetics）与检测（AVA/Charades）指标口径不同，跨基准数值不得混用；p.6 参数量句含换行连字。

## 12. RoBERTa: A Robustly Optimized BERT Pretraining Approach

- **slug**：`roberta-robust-pretraining` ｜ **方法缩写**：RoBERTa ｜ **arXiv**：https://arxiv.org/abs/1907.11692
- **领域 / 任务**：natural language processing — self-supervised text encoder pretraining
- **venue / 年份**：ICML 2019 (arXiv preprint)（2019） ｜ **许可**：arXiv non-exclusive distribution license; publicly accessible preprint (no CC badge on arXiv page)
- **PDF**：`docs/evaluation/p3c_heldout_v34/pdfs/roberta-robust-pretraining.pdf`（209675 bytes，13 页，sha256 `76a3872d24479356…`）
- **文本**：`docs/evaluation/p3c_heldout_v34/text/roberta-robust-pretraining.txt`（48962 chars，sha256 `8d6acd93fdd4cd69…`）

### 为什么符合种子口径
文本编码器自监督预训练代表作；GLUE/RACE/SQuAD v2.0 分数、XLNet 提升点、五语料 160GB、1024 V100 训练一天等数值；MLM 掩码比例、数据集句子格式等机制/消融描述完整；标题含缩写。

### 数值结果位置（页码 / 表号）

| 桶 | 页码 | 含数字 | 证据句（节选） |
|----|------|:------:|----------------|
| result | p.1 | 是 | When trained for longer over additional data, our model achieves a score of 88.5 on the public GLUE leaderboard, matchin |
| result | p.1 | 是 | Our model establishes a new state-of-the-art on 4/9 of the GLUE tasks: MNLI, QNLI, RTE and STS-B. |
| result | p.9 | 是 | On the SQuAD v2.0 development set, RoBERTa sets a new state-of-the-art, improving over XLNet by 0.4 points (EM) and 0.6  |
| result | p.7 | 是 | We ob- serve further improvements in performance across all downstream tasks, validating the importance of data size and |
| result | p.3 | 是 | We consider five English-language corpora of varying sizes and domains, totaling over 160GB of uncompressed text. |
| tradeoff | p.1 | — | Training is computationally expensive, limiting the amount of tuning that can be done, and is often done with private tr |
| tradeoff | p.5 | — | However, because the DOC-SENTENCES format results in variable batch sizes, we use FULL- SENTENCES in the remainder of ou |
| scope_statements | p.1 | — | Our best model achieves state-of-the-art results on GLUE, RACE and SQuAD. |
| scope_statements | p.8 | — | Crucially, RoBERTa uses the same masked language modeling pretrain- ing objective and architecture as BERTLARGE, yet con |

### 可写的 hardcase 类型
number_swap（88.5 vs 88.4 GLUE、4/9 任务 SOTA、0.4 EM/0.6 F1、160GB 语料、1024 V100/约一天、15%/80%/10%/10% 掩码比例）；scope_widen（GLUE/RACE/SQuAD 三榜 SOTA 范围）；caption_or_mechanism（BERT 掩码选择与替换比例、DOC-/FULL-SENTENCES 格式）；trade_off_or_condition（训练计算昂贵限制调参、句子格式导致可变 batch 尺寸）；alias_swap（标题含 RoBERTa）。

### 风险与备注
2019 年论文；p.7 改进句只述趋势无具体分数，已归入机制/趋势句，不作为 number_swap 依据；标题为 arXiv 预印本口径（ICML 2019 接收），venue 已标注。

## 全局风险清单

1. **年代**：HRNet(2019)、EfficientNet(2019)、GIN(2018)、SlowFast(2018)、RoBERTa(2019) 为 2018–2019 论文；“近 3 年”在 v33 口径中为优先项而非硬门槛，5 篇均满足 OA、数值齐全、方法名清晰等硬条件。
2. **领域分布**：4 篇归属 computer vision（检测 / 分割 / 姿态估计 / 架构缩放），任务互不相同；其余 8 篇覆盖语音、机器人、推荐、工业异常、图学习、LLM、视频、NLP，未集中于图像复原。
3. **许可**：12 篇 arXiv 页面均无 CC 徽章，按 v33 口径记为 “arXiv non-exclusive distribution license; publicly accessible preprint”；正式 packet 上线前如需 CC 许可须复核会议版。
4. **别名平衡**：标题含缩写 6 篇（SegFormer、LightGCN、EfficientNet、Diffusion Policy、SlowFast、RoBERTa），标题不含缩写 6 篇（DETR、VITS、PatchCore、HRNet、GIN、Chinchilla），满足 alias_swap / alias_control 配额平衡。
5. **抽取口径**：文本经 pymupdf(fitz) 抽取，连字（ﬀ/ﬁ/ﬂ/ﬃ/ﬄ/ﬅ/ﬆ）规范化、空字节→空格、空白折叠，每页前缀 `[[PAGE n]]`；复现流水线见 `work/download_extract_v34.py`，构建器见 `work/build_seeds_v34.py`。