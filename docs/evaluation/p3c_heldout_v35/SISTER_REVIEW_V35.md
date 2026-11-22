# P3c v3.5 姊妹篇人工复核（P1 门禁第 5 项）

- **日期**：2026-11-22
- **复核对象**：`seeds_v35.json` 的 12 篇；对照 22 篇 hard 排除、v3.4 的 12 篇、以及本批其余 11 篇。
- **机器辅助**：`work/sister_review_v35.py` → `work/sister_review_v35.json`。标题 token Jaccard 对 22 hard + 12 v3.4 的**最高值均为 0.00**（无 ≥0.25 邻居，无缩写互相包含）。
- **判定口径**：同方法不同缩写、同谱系续作（v1→v2、同团队同方法改名）、或同一方法换数据集再发，均视为姊妹篇；同任务但不同方法**不**视为姊妹篇。

| # | slug | 方法 | 最近的同任务/同族论文 | 关系判断 | 结论 |
|---:|---|---|---|---|---|
| 1 | colbertv2 | ColBERTv2（晚期交互检索） | v3.4 无检索论文；本批无第二篇检索 | 不同方法、不同任务线 | PASS |
| 2 | cql | CQL（离线 RL） | v3.4 Diffusion Policy（机器人模仿/扩散策略） | 离线 RL vs 扩散策略模仿，不同方法谱系 | PASS |
| 3 | ddpm | DDPM（扩散生成） | v3.4 无生成扩散；本批无第二篇扩散 | 独立方法 | PASS |
| 4 | bytetrack | ByteTrack（多目标跟踪） | v3.4 SlowFast（视频动作识别） | MOT vs 动作识别，不同任务与方法 | PASS |
| 5 | depth-anything | Depth Anything（单目深度） | v3.3/v3.4 无深度估计 | 独立任务 | PASS |
| 6 | conformer | Conformer（卷积增强 ASR） | v3.3 Whisper（ASR）；本批 wav2vec2（语音） | Whisper 为 seq2seq 监督 ASR，Conformer 为 conv-augmented 架构；非同谱系 | PASS |
| 7 | starcoder | StarCoder（代码 LLM） | v3.3 CodeT5（代码模型） | CodeT5 为 encoder-decoder，StarCoder 为 decoder-only 代码 LLM；不同方法 | PASS |
| 8 | segment-anything | SAM（可提示分割） | v3.4 SegFormer（语义分割）、DETR（检测） | 任务相邻但方法不同；SAM 为 promptable 分割基础模型 | PASS |
| 9 | albef | ALBEF（视觉语言预训练） | v3.3 LLaVA/CLIP 相关；本批无第二篇 VLP | ALBEF 为 dual-encoder + fusion + momentum distillation；非 CLIP/LLaVA 谱系 | PASS |
| 10 | mask-rcnn | Mask R-CNN（实例分割） | v3.4 DETR（检测）、SegFormer（语义分割） | 任务相邻但方法不同：Mask R-CNN 为两阶段实例分割，DETR 为端到端集合检测，SegFormer 为语义分割 | PASS |
| 11 | wav2vec2 | wav2vec 2.0（自监督语音） | v3.3 Whisper；本批 conformer | 自监督表征 vs 监督 ASR；与 Conformer 任务相邻但方法不同 | PASS |
| 12 | t5 | T5（NLP 迁移） | v3.4 Gopher/Chinchilla（LLM 缩放） | T5 为 encoder-decoder 统一 text-to-text；Gopher/Chinchilla 为 decoder-only 缩放研究；非同谱系 | PASS |

## 批内相邻对说明

- `wav2vec2` / `conformer`：两者都落在语音，但一篇是自监督表征 + 微调，一篇是卷积增强的 ASR 架构；不是同方法不同缩写，也不是续作。
- `starcoder` / v3.3 `codeT5`：代码领域相邻，模型族与训练目标不同。
- `t5` / v3.4 `gopher`、`chinchilla`：都属于语言模型缩放叙事，但 T5 是 2019 年的 encoder-decoder 统一框架，后两者是 decoder-only 缩放实证；不构成同谱系。
- `segment-anything` / v3.4 `segformer`、`detr`：分割/检测任务相邻，方法谱系不同。

## 结论

12/12 PASS。未发现同方法不同缩写、同谱系续作或同方法换数据集再发的情况；本批可进入 P2 建包。
