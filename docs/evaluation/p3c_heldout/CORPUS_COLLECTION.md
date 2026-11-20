# P3c Held-out · OA 新语料采集台账（checkpoint 1 · 0 API）

- 采集时间：2026-11-20（UTC，见下表逐篇时间戳）
- 仓库 HEAD：`9d73cef`
- 纪律：**0 API**——未跑 Supervisor / judge、未读任何 key、未联网调用模型；仅普通 HTTP 下载 arXiv 开放端点。未 commit、未改任何 prompt、未改 `aioir_001…005.json`。
- 端点白名单：`arxiv.org`（abs / pdf）；本批 5 篇全部取自 arXiv，未触碰 CVF / ECVA / NeurIPS 站点，未使用任何付费墙、镜像站或 Sci-Hub 类来源，未伪装 UA 绕过封锁。
- 限速：相邻请求间隔 ≥3.5 秒；UA `ResearchOS-corpus-collection/1.0 (research corpus collection)`。

## 1. 采集结果总表

5 篇优先候选全部一次取得可用 OA 全文，**无需顺延**。

| task_id | 题名 | arXiv | 版本 | 端点 PDF URL | HTTP | 下载 UTC | 字节数 | 页数 | sha256 | license | 本地文件 |
|---|---|---|---|---|---:|---|---:|---:|---|---|---|
| aioir_006 | Restormer: Efficient Transformer for High-Resolution Image Restoration | 2111.09881 | v2 | https://arxiv.org/pdf/2111.09881 | 200 | 2026-11-20T08:54:34+00:00 | 7,574,282 | 12 | `fed6eabacf50fb5f4159ed49ff8f0da1632e3fbc9ef0ff0c19c995e0b50c185d` | CC BY-NC-SA 4.0 (`http://creativecommons.org/licenses/by-nc-sa/4.0/`) | `data/pdfs/v1-fed6eabacf50.pdf` |
| aioir_007 | Uformer: A General U-Shaped Transformer for Image Restoration | 2106.03106 | v2 | https://arxiv.org/pdf/2106.03106 | 200 | 2026-11-20T09:01:42+00:00 | 31,632,855 | 17 | `d558950eb9f8376754c88512687528858ad1a9e5bd7b2ed619b46bf6b684b13d` | arXiv 非独占分发许可 1.0 (`http://arxiv.org/licenses/nonexclusive-distrib/1.0/`) | `data/pdfs/v1-d558950eb9f8.pdf` |
| aioir_008 | PromptIR: Prompting for All-in-One Blind Image Restoration | 2306.13090 | v1 | https://arxiv.org/pdf/2306.13090 | 200 | 2026-11-20T09:01:54+00:00 | 36,375,615 | 18 | `864f6546fefc5299c48fb68a4ee75be6bfe007ec9f356bbfe068923c6dbd5c4b` | CC BY 4.0 (`http://creativecommons.org/licenses/by/4.0/`) | `data/pdfs/v1-864f6546fefc.pdf` |
| aioir_009 | Simple Baselines for Image Restoration (NAFNet) | 2204.04676 | v4 | https://arxiv.org/pdf/2204.04676 | 200 | 2026-11-20T09:05:08+00:00 | 16,772,640 | 21 | `18c5926879e4f2a193b4a58386a3e24075ee96a34ee22969d0b7a9c74bf538ca` | arXiv 非独占分发许可 1.0 (`http://arxiv.org/licenses/nonexclusive-distrib/1.0/`) | `data/pdfs/v1-18c5926879e4.pdf` |
| aioir_010 | Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement | 2303.06705 | v4 | https://arxiv.org/pdf/2303.06705 | 200 | 2026-11-20T09:05:20+00:00 | 18,532,127 | 10 | `bc2f72ef7d4acd723174be7f25b3b887d00ac2336116b5ad26ba892864d245b9` | arXiv 非独占分发许可 1.0 (`http://arxiv.org/licenses/nonexclusive-distrib/1.0/`) | `data/pdfs/v1-bc2f72ef7d4a.pdf` |

abs 页（元数据 / license 来源）：

| arXiv | abs URL | 作者（arXiv 元数据） | 提交日期 |
|---|---|---|---|
| 2111.09881 | https://arxiv.org/abs/2111.09881 | Syed Waqas Zamir, Aditya Arora, Salman Khan, Munawar Hayat, Fahad Shahbaz Khan, Ming-Hsuan Yang | 2021/11/18 |
| 2106.03106 | https://arxiv.org/abs/2106.03106 | Zhendong Wang, Xiaodong Cun, Jianmin Bao, Wengang Zhou, Jianzhuang Liu, Houqiang Li | 2021/06/06 |
| 2306.13090 | https://arxiv.org/abs/2306.13090 | Vaishnav Potlapalli, Syed Waqas Zamir, Salman Khan, Fahad Shahbaz Khan | 2023/06/22 |
| 2204.04676 | https://arxiv.org/abs/2204.04676 | Liangyu Chen, Xiaojie Chu, Xiangyu Zhang, Jian Sun | 2022/04/10 |
| 2303.06705 | https://arxiv.org/abs/2303.06705 | Yuanhao Cai, Hao Bian, Jing Lin, Haoqian Wang, Radu Timofte, Yulun Zhang | 2023/03/12 |

> license 照 abs 页标注抄录；arXiv 非独占分发许可 1.0 即 arXiv 仓库默认的 perpetual non-exclusive distribution license。PDF 为采集时 arXiv 提供的最新版本（版本号见上表）。

## 2. 方法族与退化覆盖（分散性核对）

| task | 方法族 | 主要退化类型 |
|---|---|---|
| aioir_006 Restormer | 全局通道注意力 Transformer（MDTA + GDFN） | 去雨 / 运动去模糊 / 散焦去模糊 / 灰度与彩色去噪、真实噪声 |
| aioir_007 Uformer | LeWin 非重叠窗口自注意力 + 可学习多尺度空间偏置调制器 | 去噪 / 运动去模糊 / 散焦去模糊 / 去雨 |
| aioir_008 PromptIR | 轻量可学习提示模块（PGM/PIM），UNet + Transformer 块 | 盲 AIO：去噪 / 去雨 / 去雾 |
| aioir_009 NAFNet | 无激活简单 CNN（SimpleGate + SCA） | 去噪 SIDD / 去模糊 GoPro |
| aioir_010 Retinexformer | 一阶段 Retinex 框架 ORF + 光照引导 Transformer（IGT） | 低光增强（LOL-v1/v2、SID、SMID、SDSD、FiveK） |

5 篇覆盖通道注意力 Transformer、窗口注意力 Transformer、提示型 AIO、简单 CNN、Retinex 引导 Transformer 五个不同族；退化类型含去雨/去模糊/去噪/去雾/低光，与现有 6 篇（天气 AIO、水下 AIO、多尺度残差 CNN 等）不构成同骨干小改型。

## 3. 顺延记录

- **未发生顺延。** 优先顺序 Restormer → Uformer → PromptIR → NAFNet → Retinexformer，5 篇均在 arXiv 开放端点一次性取得 `application/pdf`、可被 PyMuPDF 解析、前 2 页标题关键词命中。
- 顺延候选未下载、未登记：DehazeFormer 2204.03883、MoCE-IR 2411.18466、DiffBIR 2308.15070。
- 失败模式留档（本批均未触发）：404 / 403 / 仅摘要页 / PDF 损坏 / 落地 HTML 页。

## 4. 采集与校验流程（每篇）

1. GET `https://arxiv.org/abs/<id>`，记录 HTTP 状态、标题、作者、DOI（本批均无 DOI 元数据）、license 链接、最新版本号；请求间隔 ≥3.5 秒。
2. GET `https://arxiv.org/pdf/<id>`，跟随重定向；记录最终 URL、Content-Type、下载 UTC 时间、字节数。
3. 魔数校验：前 5 字节必须为 `%PDF-`；字节数 <50,000 判为落地页并中止。
4. 落盘 `data/pdfs/`，命名 `v1-<sha256 前 12 位>.pdf`（`v1-` 为缓存键版本段，与既有 `v1-<hex12>.pdf` 惯例一致，不代表论文版本；论文版本见 §1）。
5. 立即计算 sha256；与 `data/pdfs`、`data/html` 既有全部文件哈希比对，重复即中止。
6. PyMuPDF 打开全文：记录页数；抽前 2 页文本，要求非空（≥300 字符）且标题关键词命中（Restormer / Uformer / PromptIR / Simple Baselines 或 NAFNet / Retinexformer）。
7. 登记 task JSON：`sources[].path/sha256/arxiv_id/title/source_type` 钉死，附 `url/pdf_url/license/license_href/version` 溯源字段；只登记，不跑 Supervisor。

## 5. 自检结果（4 项，全部通过）

自检脚本在仓库 `src` 环境下调用 `research_os.benchmark.tasks` 真实加载器执行；`check_corpus=True` 同时校验文件存在、sha256 命中与 critical-fact 的 loose_match 数字/锚点可在本地语料中找到。

| # | 检查项 | 结果 |
|---|---|---|
| 1 | `load_tasks(benchmarks/tasks)` 加载全部 task 无异常 | **通过**：共加载 **10** 个 task（001–005 既有 + 006–010 新增），`check_corpus=True` 下无 `CORPUS_MISSING` / 哈希不符 / loose-fact 缺失 |
| 2 | 新 sources 逐份校验：文件存在、sha256 命中、身份与现有 6 篇 distinct works 互不命中 | **通过**：5 个新 task 的 `corpus_issues=[]`；新 5 篇 × 既有 10 条 source 记录双向 `source_matches`（DOI > arXiv ID > 规范化标题 ≥0.92）全部不命中；与缓存非任务论文 arXiv 2205.08839（高光谱复原综述）亦不命中 |
| 3 | 全库 sha256 唯一性：新 5 份与 `data/pdfs`+`data/html` 现有全部文件不重复 | **通过**：新 5 个哈希互不相同，且均不在既有 **11** 个 distinct 哈希集合内；既有重复仅为 UniUIR 三份同文缓存（`949875e6…` ×3），属采集前已存在状态，本次未新增重复 |
| 4 | `aioir_001…005.json` 未被改动 | **通过**：`git diff --name-only` 对 001–005 为空 |

### 5.1 身份互斥对照集（既有 6 篇 distinct works + 1 篇缓存综述）

| 题名 | arXiv / 标识 | 本地文件 |
|---|---|---|
| Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation | 2504.14249 | `data/html/v1h-127e9934096c691c.html` |
| SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration | — | `data/pdfs/sv_f06d5bbb7e4e.pdf` |
| TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions | — | `data/pdfs/v1-090e76182503c55a.pdf` |
| All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model | 2411.07445 | `data/html/v1h-783e90937e71b9ac.html` |
| UniUIR: Considering Underwater Image Restoration as An All-in-One Learner | 2501.12981 | `data/pdfs/sv_0dc6f4b68fe5.pdf`（另两份同文缓存） |
| Learning Enriched Features for Real Image Restoration and Enhancement (MIRNet/LERF) | 2003.06792 | `data/pdfs/v1-438c5c0e00eaed3f.pdf` |
| A Survey on Hyperspectral Image Restoration: From the View of Low-Rank Tensor（缓存，非任务语料） | 2205.08839 | `data/pdfs/v1-563c7ae95b1e3aaa.pdf` |

### 5.2 新 task question 与既有 5 问的语义区分

| task | question |
|---|---|
| aioir_006 | Does Restormer's global channel-attention Transformer match or beat task-specific restoration backbones on deraining, deblurring, and denoising without per-task modeling? |
| aioir_007 | Do non-overlapping LeWin window self-attention with a learnable multi-scale modulator outperform CNN/UNet-family backbones on denoising, deblurring, defocus deblurring, and deraining? |
| aioir_008 | Can a few lightweight learnable prompts encode the degradation type so one blind all-in-one model stays competitive on denoising, deraining, and dehazing without prior corruption knowledge? |
| aioir_009 | Can an activation-free simple CNN (SimpleGate + SCA) reach PSNR competitive with attention restorers on SIDD and GoPro at a fraction of the compute? |
| aioir_010 | Does a one-stage illumination-guided Transformer outperform multi-stage Retinex CNNs across low-light benchmarks? |

既有 5 问（参数/FLOPs 权衡、天气提示、跨退化泛化、多尺度聚合、水下/天气域适配）与上列 5 问不重复语义；008 虽涉及 prompting，但语料为独立论文 2306.13090，口径是 denoise/derain/dehaze 盲 AIO，不等同于既有 002 的天气自提示。

## 6. 产物清单

- 全文：`data/pdfs/v1-fed6eabacf50.pdf`、`v1-d558950eb9f8.pdf`、`v1-864f6546fefc.pdf`、`v1-18c5926879e4.pdf`、`v1-bc2f72ef7d4a.pdf`（`data/` 被 gitignore，内容以 task JSON 内 sha256 钉死）。
- 任务登记：`benchmarks/tasks/aioir_006.json` … `aioir_010.json`。
- 本台账：`docs/evaluation/p3c_heldout/CORPUS_COLLECTION.md`。

## 7. 未做事项（边界）

- 未执行 `research-os bench` / 任何 Supervisor 调用；未跑 A/B judge；未改任何 judge prompt。
- 未 commit；未读取 `D:\whale.txt` 或任何密钥文件。
- 未生成报告、claim、packet；下一步（checkpoint 2）按授权再跑 5 run × `--max-claims 25`。
