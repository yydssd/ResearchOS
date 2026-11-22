# P3c v3.5 种子候选清单（fresh held-out，规划轮）

- **日期**：2026-11-22（Asia/Shanghai）
- **性质**：**候选清单，不是冻结种子**。本文件只证明「12 篇主选 + 12 篇备选」在**标题/arXiv id 层面**与历史批次零重叠，且 PDF 可取；文本级素材（15 锚点/篇）与姊妹篇人工复核留到建包阶段，通过后才写入 `seeds_v35.json`。
- **筛选方式**：`work/screen_seeds_v35.py`，只用 arXiv 公开元数据（`export.arxiv.org` API，0 模型 API），与 `docs/evaluation/p3c_heldout_v34/work/exclusion_pool_v34.json` 的 22 条硬排除 + 265 条 advisory，加 v3.4 的 12 篇逐项比对。
- **机器产物**：`work/seed_screen_v35.json`（sha256 `0e766b269d4b12b6b67239786143f2768e1e0a6b6c7da724f228f76c43c9f6e3`，15,489 bytes）。

---

## 1. 排除口径

| 集合 | 规模 | 判定 |
|---|---:|---|
| hard（v3.3 12 + v3.2 10） | 22 | 标题归一化 key 或 arXiv id 命中即 **blocked** |
| advisory（holdout-cache / local-pdfs / p3c_expand / p3c_heldout_v2 / v33-backup） | 265 条 | 命中记 warning；选种时按**直接排除**处理（更严）。本批 24 篇均未命中 |
| v3.4 种子 | 12 | 命中即 **blocked**（fresh held-out 不复用） |
| 各 pilot 素材 | 7 篇（v3.4 子集） | 已被 v3.4 覆盖，自动 blocked |

归一化 key：`re.sub(r"[^a-z0-9]+", "", title.lower())`。姊妹篇（同方法不同缩写/同谱系续作）机器不判，留建包阶段人工复核。

## 2. 主选 12 篇

方向覆盖：检索、联邦学习、生成扩散、多目标跟踪、单目深度、音频分离、代码生成、可提示分割、视觉语言、时间序列、语音识别、表格学习；与 v3.3（遥感/医学分割/3DGS/MAE/LLaVA/图表问答/ControlNet/PointNet/Whisper/TimesNet/CLIP/CodeT5）和 v3.4（检测/分割/TTS/机器人/推荐/异常检测/姿态/分类/GNN/LLM/视频/NLP）无同篇复用。

| # | slug | 方向 | arXiv | 标题 | 发布 | 许可 | 摘要数字 token |
|---:|---|---|---|---|---|---|---:|
| 1 | `colbertv2` | dense retrieval | 2112.01488 | ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction | 2021-12-02 | CC BY 4.0 | 4 |
| 2 | `fedprox` | federated learning | 1812.06127 | Federated Optimization in Heterogeneous Networks | 2018-12-14 | arXiv default | 3 |
| 3 | `ddpm` | generative diffusion | 2006.11239 | Denoising Diffusion Probabilistic Models | 2020-06-19 | arXiv default | 4 |
| 4 | `bytetrack` | multi-object tracking | 2110.06864 | ByteTrack: Multi-Object Tracking by Associating Every Detection Box | 2021-10-13 | arXiv default | 13 |
| 5 | `depth-anything` | monocular depth | 2401.10891 | Depth Anything: Unleashing the Power of Large-Scale Unlabeled Data | 2024-01-19 | arXiv default | 2 |
| 6 | `hybrid-demucs` | audio source separation | 2111.03600 | Hybrid Spectrogram and Waveform Source Separation | 2021-11-05 | arXiv default | 8 |
| 7 | `starcoder` | code generation | 2305.06161 | StarCoder: may the source be with you! | 2023-05-09 | CC BY-SA 4.0 | 7 |
| 8 | `segment-anything` | promptable segmentation | 2304.02643 | Segment Anything | 2023-04-05 | arXiv default | 5 |
| 9 | `blip2` | vision-language pretraining | 2301.12597 | BLIP-2: Bootstrapping Language-Image Pre-training with Frozen Image Encoders and Large Language Models | 2023-01-30 | CC BY 4.0 | 7 |
| 10 | `patchtst` | time series forecasting | 2211.14730 | A Time Series is Worth 64 Words: Long-term Forecasting with Transformers | 2022-11-27 | arXiv default | 1 |
| 11 | `wav2vec2` | speech recognition | 2006.11477 | wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations | 2020-06-20 | arXiv default | 11 |
| 12 | `tabnet` | tabular learning | 1908.07442 | TabNet: Attentive Interpretable Tabular Learning | 2019-08-20 | arXiv default | 0 |

**机器结论**：12/12 `hard=false`、`advisory=false`、`v34=false`；12/12 PDF HEAD 200 `application/pdf`（2026-11-22 实查）。许可口径沿用 v3.4：arXiv 默认 non-exclusive distribution 可用；CC BY / CC BY-SA 仅更宽松，不构成阻塞。

## 3. 备选 12 篇（替换池）

同一方向优先用于「主选某篇在素材复核被淘汰」时的**同向替换**；跨方向替换也可用。

| # | slug | 方向 | arXiv | 标题 | 发布 | 许可 | 摘要数字 token | 可替换 |
|---:|---|---|---|---|---|---|---:|---|
| 1 | `decision-transformer` | offline RL | 2106.01345 | Decision Transformer: Reinforcement Learning via Sequence Modeling | 2021-06-02 | arXiv default | 0 | 新增方向 |
| 2 | `dpr` | dense retrieval | 2004.04906 | Dense Passage Retrieval for Open-Domain Question Answering | 2020-04-10 | arXiv default | 5 | colbertv2 |
| 3 | `cql` | offline RL | 2006.04779 | Conservative Q-Learning for Offline Reinforcement Learning | 2020-06-08 | arXiv default | 2 | decision-transformer |
| 4 | `latent-diffusion` | generative diffusion | 2112.10752 | High-Resolution Image Synthesis with Latent Diffusion Models | 2021-12-20 | arXiv default | 0 | ddpm |
| 5 | `codegen` | code generation | 2203.13474 | CodeGen: An Open Large Language Model for Code with Multi-Turn Program Synthesis | 2022-03-25 | arXiv default | 2 | starcoder |
| 6 | `albef` | vision-language | 2107.07651 | Align before Fuse: Vision and Language Representation Learning with Momentum Distillation | 2021-07-16 | CC BY 4.0 | 3 | blip2 |
| 7 | `mask-rcnn` | instance segmentation | 1703.06870 | Mask R-CNN | 2017-03-20 | arXiv default | 2 | segment-anything（同 CV）；bytetrack 需跨向替换 |
| 8 | `nnunet` | medical segmentation | 1809.10486 | nnU-Net: Self-adapting Framework for U-Net-Based Medical Image Segmentation | 2018-09-27 | arXiv default | 4 | segment-anything |
| 9 | `conformer` | speech recognition | 2005.08100 | Conformer: Convolution-augmented Transformer for Speech Recognition | 2020-05-16 | arXiv default | 7 | wav2vec2 |
| 10 | `ft-transformer` | tabular learning | 2106.11959 | Revisiting Deep Learning Models for Tabular Data | 2021-06-22 | arXiv default | 0 | tabnet |
| 11 | `bert4rec` | sequential recommendation | 1904.06690 | BERT4Rec: Sequential Recommendation with Bidirectional Encoder Representations from Transformer | 2019-04-14 | arXiv default | 1 | 新增方向 |
| 12 | `t5` | sequence-to-sequence NLP | 1910.10683 | Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer | 2019-10-23 | arXiv default | 0 | 新增方向 |

未入表的 5 个候选（`deepfilternet`、`sasrec`、`medsam`、`gat`、`graphsage`）保留在 `seed_screen_v35.json` 里，属**二级备选**：`medsam` 与 `segment-anything` 同谱系、`gat`/`graphsage` 与 v3.4 `gin` 同族，只在主选/备选都不够时才考虑，且须过姊妹篇复核。

> 作废记录：`esmfold`（计划用 arXiv `2206.14220`）元数据实际返回 Astropy 项目，id 不对应蛋白质论文；该条已从筛选脚本移除，蛋白质方向本批不用。

## 4. 建包前必须逐篇通过的复核（12/12 才冻结种子）

1. PDF 可下载并抽取全文，`text_sha256` 入库；PDF/文本不进 git（沿用 `.gitignore`）。
2. 每篇 ≥ **5 条带数字的结果句**（`result_sentences`）。
3. 每篇 ≥ 3 条机制/图注句、≥ 2 条限定/成本句、≥ 3 条范围句、≥ 2 条 own-name 句（不含方法缩写）。
4. 锚点句不得跨 `[[PAGE n]]` 标记；跨页句改写或弃用。
5. 姊妹篇人工复核：与 22 篇硬排除、v3.4 12 篇、本表其余 11 篇做方法缩写/谱系比对；同谱系即换。
6. 复核 arXiv abs 页许可标识（本表已查一轮，建包时再查，防页面变更）。
7. 入包前再次用 `screen_seeds_v35.py` 的同一归一化口径比对排除池；若排除池在期间扩容，以扩容后为准。
8. 每篇至少 1 条**头条数值结果句**可支撑 U 类构造（编造数字须全文 `paper_count=0`）。
9. V 层单篇 ≥ 6 条逐字句；N 层单篇 ≥ 5 条。
10. 上述 9 项任一不过 → 从备选同向替换；替换后重新过 1–9，不得「先入库后补检查」。

## 5. 已知风险

- **bytetrack** 篇幅偏短，`tradeoff_or_condition`/`own_name` 两类锚点可能不足 2 条；建包前的第 3 项会先暴露，必要时换 `mask-rcnn`。
- **tabnet / patchtst / decision-transformer / latent-diffusion / ft-transformer / t5** 摘要数字 token 为 0–1，摘要层面看不出数值结果；这类论文的数值在表格与实验节，必须靠第 2 项（全文抽取）确认，不能只看摘要。
- **starcoder** 是长技术报告，章节多、表格多，文本切分与锚点去重成本高于其他篇；若抽取质量差，换 `codegen`。
- **segment-anything** 图表注极多，U 类编造数字必须扫全文含图注，构建期 `paper_count=0` 校验要单独留意。
- 12 篇均为公开预印本、非新发表；「fresh」指**未被任何历史批次使用**，不是「最近发表」。

## 6. 复现

```powershell
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\screen_seeds_v35.py"
```

脚本只读 `work/exclusion_pool_v34.json` 与 `seeds_v34.json`，只写 `work/seed_screen_v35.json`；不读 `.env`、不读密钥、不调用模型。
