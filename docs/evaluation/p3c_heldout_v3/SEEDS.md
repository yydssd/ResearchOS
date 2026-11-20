# W3b seed 清单（aioir_011–020）

10 篇新论文，均为 arXiv OA PDF；task JSON 钉 sha256，PDF 在 `data/pdfs/`（gitignore）。与 dev-83、held-out-v2 双路去重为零重叠。

| task | paper | arXiv | sha256 前 12 | run_id | extractive findings | LLM claims | LLM tokens (prompt/completion) |
|---|---|---|---|---:|---:|---:|---:|
| aioir_011 | Vision Transformers for Single Image Dehazing | 2204.03883 | 351affc292ee | run_d390af2a8e33 | 25 | 7 | 1,229 / 3,520 |
| aioir_012 | Complexity Experts are Task-Discriminative Learners for Any Image Restoration | 2411.18466 | c5a202440e35 | run_8365a778483e | 25 | 5 | 1,302 / 2,425 |
| aioir_013 | DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior | 2308.15070 | c07f82ca86d5 | run_a3ee5cf6e3c6 | 25 | 6 | 1,407 / 5,193 |
| aioir_014 | SwinIR: Image Restoration Using Swin Transformer | 2108.10257 | 67876a31b61d | run_4eb85c54d47e | 25 | 7 | 1,687 / 3,729 |
| aioir_015 | MAXIM: Multi-Axis MLP for Image Processing | 2201.02973 | 21ea164802dc | run_28d4cf386543 | 25 | 8 | 2,105 / 5,307 |
| aioir_016 | Multi-Stage Progressive Image Restoration | 2102.02808 | b6ec438d934b | run_0b3fbb7c328a | 25 | 6 | 2,793 / 6,414 |
| aioir_017 | HINet: Half Instance Normalization Network for Image Restoration | 2105.06086 | 31f6c2fabcbd | run_f9aca6936c67 | 25 | 6 | 1,419 / 6,358 |
| aioir_018 | Deep Generalized Unfolding Networks for Image Restoration | 2204.13348 | 3e63cda29430 | run_216c8f24dd45 | 22 | 5 | 1,223 / 4,113 |
| aioir_019 | FFA-Net: Feature Fusion Attention Network for Single Image Dehazing | 1911.07559 | 39326da30e4e | run_773dc692a413 | 17 | 6 | 1,245 / 2,475 |
| aioir_020 | CycleISP: Real Image Restoration via Improved Data Synthesis | 2003.07761 | e790bc319923 | run_ebf95c7161ed | 19 | 7 | 1,654 / 3,083 |

- LLM synthesis 合计：prompt 17,064 + completion 42,617 = 59,681 tokens；10 次调用，0 重试。
- Supervisor 运行：10 个 run 全部 `MEASURED`；每个任务 25 条 max-claims 渲染（aioir_018 因 PDF 结构只出 22 条，aioir_019/020 分别 17/19）。
- 原始唯一：250 条（invalid 46）；V=189、N=61；选取 V=100、N=60（natural 30 + hardcase 30）。
