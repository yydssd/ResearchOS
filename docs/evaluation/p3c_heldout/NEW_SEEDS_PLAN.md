# P3c Held-out · 新 seed / 新语料计划（W3 · 0 API · 不执行下载与 Supervisor）

- HEAD：`6e4b60e`（工作区未 commit）
- 生成时间：2026-11-20 (+08:00)
- 纪律：**0 API**——未下载 PDF/全文、未跑 Supervisor/judge、未读 key、未联网模型调用；文献检索仅核实标题/编号/会议/开放获取状态；未改 prompt、未动既有文档、未 commit。
- 配套机器可读数据：`docs/evaluation/p3c_heldout/new_seeds_plan.json`。
- 口径：标“实测”的数字来自仓库台账/既有 summary；标“估算”的条目写明依据，未冒充实测。

---

## 0. 结论摘要

| 项 | 结果 |
|---|---|
| 候选数 | **8** 篇新论文 / 新 task seed（`aioir_006`–`aioir_013`），全部 arXiv 开放获取，元数据已联网核实 |
| 新唯一 claim 区间（5 run，extractive） | 保守 **15–27**；乐观 **42–54**（原始上限 60） |
| 新唯一 claim 区间（8 run，extractive） | 保守 **24–43**；乐观 **67–86**（原始上限 96） |
| minority 候选区间（8 run） | 保守 **5–13**；乐观 **13–26** |
| 是否够 ≥100 新唯一 | **不够。** 原始上限 96 < 100；两条保留率带均低于 100 |
| 是否够 ≥30 minority | **不够。** 乐观带上限 26 < 30；minority 随保留池联动 |
| 最小可行批次 | **4 run**（Restormer / PromptIR / Retinexformer / MoCE-IR），Supervisor 仅管线 **68.0k–157.1k token**（均值 110.8k）；加 llm 合成 **81.1k–177.7k**（均值 127.5k）；离线渲染 0 token |
| 需要用户做什么 | ① 授权 OA 自收集或由用户提供付费版全文；② 同意新建 task JSON 钉哈希（仍不跑 run）；③ 确认 MVP 口径与未达标时的替代路线 |

> 根因复述：本批 13 篇 extractive 渲染 156 条，114 条撞 dev 文本、跨篇重复 3 条，仅余 **39** 条新唯一；本地只有 5 个 seed / 6 篇 distinct works，9 个 DB 是同构快照。重复跑同一批文档只会让新增事实递减，必须引入独立语料。

---

## 1. 现有基线（去重参照集）

### 1.1 既有 5 个 question seed

| task_id | question |
|---|---|
| aioir_001 | Can unified all-in-one image restoration models reduce parameters or FLOPs while keeping PSNR competitive? |
| aioir_002 | Does degradation-aware prompting improve adverse-weather image restoration? |
| aioir_003 | Do all-in-one image restoration models generalize to unseen or mixed degradation types? |
| aioir_004 | Is multi-scale feature aggregation effective for real image restoration? |
| aioir_005 | How do all-in-one restoration models handle domain-specific degradations such as underwater and adverse weather? |

### 1.2 本地已见 works（6 篇 distinct）

| 标题 | arXiv / 标识 | 本地文件 |
|---|---|---|
| Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation | 2504.14249 | `data/html/v1h-127e9934096c691c.html` |
| SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration | — | `data/pdfs/sv_f06d5bbb7e4e.pdf` |
| TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions | — | `data/pdfs/v1-090e76182503c55a.pdf` |
| All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model | 2411.07445 | `data/html/v1h-783e90937e71b9ac.html` |
| UniUIR: Considering Underwater Image Restoration as An All-in-One Learner | 2501.12981 | `sv_0dc6…` / `sv_2bdf…` / `v1-6a2…`（同文三份缓存） |
| Learning Enriched Features for Real Image Restoration and Enhancement (MIRNet/LERF) | 2003.06792 | `v1-438c…pdf` + `v1h-b9e7…html`（预览） |

另有旧 run 缓存的非任务论文 **arXiv 2205.08839**（高光谱复原综述，39.2 MiB），虽不属 p8 任务语料，但本地已存在，候选一并避开。

### 1.3 实测产出与成本（沿用台账）

| 口径 | 数值 | 来源 |
|---|---|---|
| extractive/offline 每篇 Finding | 12（5 篇全 12） | report markdown 实测解析 |
| llm 合成每篇 claim | 5–8，均值 7.0 | `p8-closeout-p3/summary.json` |
| Supervisor 每 run token | min 17,006 / mean 27,690 / max 39,273（3 次 LLM 调用） | round4 `runs.budget` |
| llm 合成每篇 token | min 3,278 / mean 4,180 / max 5,159 | 同上 |
| 离线渲染 | 0 token | 确定性改写 |
| 本批实测保留率 | 39/156 = **25.0%**；minority 10/39 = **25.6%** | `RESULT_1ST_BATCH.md` |

---

## 2. “新 seed 且不重叠”判据清单

判据落到代码：任务身份匹配顺序 **DOI > arXiv ID > 规范化标题（相似度 ≥0.92）**（`src/research_os/benchmark/tasks.py::source_matches`）；建包双重去重 **归一化 claim_text OR evidence_id 命中 dev 即剔除**（`p3c_heldout_build.py`，与 `p3c_expand_build.normalize_text` 兼容）。

| # | 判据 | 规则 |
|---|---|---|
| C1 | 论文身份 | arXiv ID 或 DOI 与现有 6 篇及缓存非任务论文全部不同；标识符缺失时回退标题规范化相等 / 相似度 ≥0.92 |
| C2 | 方法族 | 与现有 6 篇可区分；同一骨干的小改型不算独立方法族 |
| C3 | 语料哈希 | 新文件 sha256 与所有钉死哈希不同；哈希不同但身份相同 = 重复缓存副本，不算新语料 |
| C4 | 问题 vs 文档 | 问题不同但**文档相同**：不算新 seed；问题相同但文档不同：语料可接受、多样性弱，优先配不同问题 |
| C5 | 包内去重 | 新 run 入库后不得复现 dev 的 58 个 evidence_id 与 83 条归一化句 |
| C6 | 本地缓存排除 | `data/pdfs`、`data/html` 全部已存在文件（含旧命名缓存与预览 HTML）视为已见语料 |

### 任务书直接回答的四个边界情形

- **同论文不同版本**：不算新语料。同一 arXiv ID 的 v1/v2/v3、同一 DOI 的预印本/会议版都判为同一 work；新版本不能当第二个独立候选。
- **同子领域不同方法**：可以入选，但仅同领域不够；必须同时满足不同论文身份、不同方法族、不同语料（C1/C2/C3 同时成立）。
- **语料 hash 不同**：是必要条件但不充分。hash 不同而 arXiv ID/DOI/标题相同，仍是同一论文的重复缓存。
- **question 不同但文档相同**：不算新 seed；语料碰撞仍会被 text / evidence_id 双重去重剔除。

---

## 3. 候选清单（8 篇）

> 每篇按一个新 task seed / 一个新 Supervisor run 估算；extractive 每篇原始 Finding **12 条**。保留率两档：**保守 25–45%**（锚定本批实测 25%）；**乐观 70–90%**（INVENTORY §4.4 新语料假设，未实测，仅作敏感性对照）。单篇新唯一：保守 **3.0–5.4**，乐观 **8.4–10.8**。成本为估算，按 round4 实测区间。

### 3.1 总表

| ID | 论文 | 编号 / 会议 | OA | 方法族 | 退化类型 |
|---|---|---|---|---|---|
| aioir_006 | Restormer: Efficient Transformer for High-Resolution Image Restoration | arXiv 2111.09881 · CVPR 2022 | arXiv + CVF | 全局通道注意力 Transformer（MDTA + GDFN） | 去雨 / 去模糊 / 去噪 |
| aioir_007 | Uformer: A General U-Shaped Transformer for Image Restoration | arXiv 2106.03106 · CVPR 2022 | arXiv + CVF | U 形 LeWin 窗口注意力 + 多尺度调制器 | 去噪 / 去雨 / 去模糊 / 去摩尔纹 |
| aioir_008 | PromptIR: Prompting for All-in-One Blind Image Restoration | arXiv 2306.13090 · NeurIPS 2023 · DOI 10.52202/075280-3121 | arXiv + NeurIPS | 可学习提示模块 PGM/PIM（UNet + Transformer 块） | 去噪 / 去雨 / 去雾 · 盲 AIO |
| aioir_009 | Simple Baselines for Image Restoration (NAFNet) | arXiv 2204.04676 · ECCV 2022 | arXiv + ECVA | 无激活简单 CNN（SimpleGate + SCA） | 去噪 SIDD / 去模糊 GoPro |
| aioir_010 | Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement | arXiv 2303.06705 · ICCV 2023 | arXiv 预印本 | 一阶段 Retinex 框架 ORF + 光照引导 Transformer IGT | 低光增强 |
| aioir_011 | Vision Transformers for Single Image Dehazing (DehazeFormer) | arXiv 2204.03883 · IEEE TIP 2023 | arXiv 预印本 | Swin 派生去雾 Transformer | 单图去雾 / 遥感去雾 |
| aioir_012 | Complexity Experts are Task-Discriminative Learners for Any Image Restoration (MoCE-IR) | arXiv 2411.18466 · 预印本 | arXiv | 复杂度 MoE + 复杂度感知路由 | 孤立 + 组合退化 AIO |
| aioir_013 | DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior | arXiv 2308.15070 · ECCV 2024 | arXiv 预印本 | 两阶段复原 + IRControlNet 扩散先验 | 盲超分 / 盲人脸复原 / 盲去噪 |

### 3.2 逐候选卡片

#### aioir_006 · Restormer（2111.09881, CVPR 2022）
- **来源与获取**：arXiv 开放 PDF/HTML；CVF Open Access 亦有；IEEE Xplore 会议版可能付费。管线按 ADR-038 优先 arXiv 直链；本轮不下载。
- **不重叠理由**：不在现有 6 篇清单；MDTA 通道维转置注意力与 SASFormer 的 stage-aware selective attention 属不同注意力设计；16 个 derain/deblur/denoise 基准语料与现有天气/水下清单不重叠。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：通道注意力 MDTA 编解码 Transformer 是否在 deraining/deblurring/denoising 上匹配或超过任务专用 CNN 复原器，且不需要逐任务建模？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）；若加 llm 合成 +3.3k–5.2k/篇。

#### aioir_007 · Uformer（2106.03106, CVPR 2022）
- **来源与获取**：arXiv 开放 PDF + CVF 论文集；本轮不下载。
- **不重叠理由**：独立论文；LeWin 非重叠窗口注意力 + 可学习多尺度空间偏置调制器，区别于 MIRNet 多尺度残差 CNN 与 Restormer 全局通道注意力；demoireing 是现有语料未覆盖的退化类型。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：非重叠窗口自注意力加多尺度偏置调制器，是否在 denoise/derain/deblur/demoire 上以更少参数与计算量复原细节，超过 UNet 族骨干？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

#### aioir_008 · PromptIR（2306.13090, NeurIPS 2023）
- **来源与获取**：arXiv 开放 PDF/HTML + NeurIPS Proceedings OA；ACM DL 版付费。本轮不下载。
- **不重叠理由**：与现有 weatherprompt（2411.07445，自适应退化自提示、仅天气）是不同论文/不同 arXiv ID/不同语料；PromptIR 为 denoise/derain/dehaze 盲 AIO 的轻量可学习提示；问题框架避开 weather-only prompting 口径。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：少量轻量可学习提示能否编码退化类型，使单个盲 AIO 模型在 denoising/deraining/dehazing 上保持有竞争力，且无需事先知道腐蚀类型？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

#### aioir_009 · NAFNet / Simple Baselines（2204.04676, ECCV 2022）
- **来源与获取**：arXiv 开放 PDF + ECVA OA；Springer 版付费。本轮不下载。
- **不重叠理由**：独立论文；无激活简单 CNN 族，与 MIRNet（多尺度残差 + 注意力 CNN）不同；语料 SIDD/GoPro；现有 MIRNet 条目虽引 SIDD/DND/LoL，但 NAFNet 全文不在本地。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：去掉非线性激活（SimpleGate + SCA）后，能否在 SIDD/GoPro 上取得与注意力复原器竞争的 PSNR，而计算成本仅为其一小部分？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

#### aioir_010 · Retinexformer（2303.06705, ICCV 2023）
- **来源与获取**：arXiv 开放 PDF/HTML；IEEE Xplore 会议版付费，如需 camera-ready 须用户提供。本轮不下载。
- **不重叠理由**：独立论文；低光增强在现有清单中仅作为 MIRNet 条目内的 LoL 数字出现，Retinexformer 全文不在本地；语料 LOL-v1/v2、SID、SMID、SDSD、FiveK 不重叠。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：一阶段光照引导 Transformer 是否在多个低光基准上超过多阶段 Retinex CNN，同时参数/FLOPs 更低？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

#### aioir_011 · DehazeFormer（2204.03883, IEEE TIP 2023）
- **来源与获取**：arXiv 开放 PDF；IEEE Xplore 期刊版付费，如需由用户提供。本轮不下载。
- **不重叠理由**：独立论文；现有 TransWeather/weatherprompt 为多天气 AIO，DehazeFormer 是单任务去雾架构研究；语料 RESIDE ITS/OTS、SOTS、遥感去雾集不重叠。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：Swin 派生的归一化/激活/空间聚合改造，是否以更小参数与计算量在 SOTS indoor 上超过既往 CNN 去雾器？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

#### aioir_012 · MoCE-IR（2411.18466, 预印本）
- **来源与获取**：arXiv 开放 PDF/HTML；无会议/期刊版本登记。本轮不下载。
- **不重叠理由**：独立论文；SASFormer 文中把 MoCE-IR 列为基线引用，但 MoCE-IR 全文不在本地语料；MoE 路由族与现有 6 篇均不同；语料含组合退化（至多三类）设定。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：复杂度感知 MoE 路由是否把简单退化分给轻量专家，在孤立与组合退化上都不损失 AIO 复原质量，并降低推理计算量？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

#### aioir_013 · DiffBIR（2308.15070, ECCV 2024）
- **来源与获取**：arXiv 开放 PDF/HTML；Springer 正式版付费，如需由用户提供。本轮不下载。
- **不重叠理由**：扩散先验生成式族在现有 6 篇中完全缺失；独立论文；盲超分/人脸复原/真实噪声语料与现有清单不重叠。
- **预计 claim**：原始 12；新唯一保守 3.0–5.4 / 乐观 8.4–10.8。
- **question 形态**：复原 + 扩散先验两阶段管线是否以保真度换取感知真实感，该平衡在采样步数与计算成本上代价多大？
- **Supervisor 成本（估算）**：17.0k–39.3k token/run（均值 27.7k）。

---

## 4. 达标估算：够不够 ≥100 / ≥30

### 4.1 产出区间（extractive 路线）

| run 数 | 原始 Finding | 新唯一（保守 25–45%） | 新唯一（乐观 70–90%） | minority（保守，20–30%） | minority（乐观，20–30%） |
|---:|---:|---:|---:|---:|---:|
| 5 | 60 | **15.0 – 27.0** | **42.0 – 54.0** | 3.0 – 8.1 | 8.4 – 16.2 |
| 8 | 96 | **24.0 – 43.2** | **67.2 – 86.4** | **4.8 – 13.0** | **13.4 – 25.9** |

### 4.2 判定

- **≥100 新唯一：达不到。** 8 run 原始上限 96 已低于 100；保守带 24–43、乐观带 67–86 均在 100 以下。5 run 更不足。
- **≥30 minority：达不到。** 乐观带上限 25.9 < 30；minority = 保留池 × 20–30%，要 30 条 minority，保留池需约 **100–150** 条，即 minority 目标随新唯一目标联动，不能在小池内单独加密采样解决。

### 4.3 达到 100 条所需 run / 篇数（估算）

| 路线 | 保守 | 乐观 | 依据 |
|---|---:|---:|---|
| extractive/offline | **19–34 run** | **10–12 run** | 100 ÷（12/篇 × 保留率）向上取整 |
| llm 合成 | — | **16–18 篇** | 7.0/篇 × 80–95% 保留率 |
| Baseline A / B | 不在本计划路线 | — | 单篇产出更低（6.0 / 5.4），已在 INVENTORY §6.2 排除 |

> 保留率为区间假设，未经实测；以第一批真实去重结果为准。

---

## 5. 成本表（估算）

### 5.1 单 run / 单篇

| 路线 | min | mean | max | 说明 |
|---|---:|---:|---:|---|
| Supervisor 竖切管线 / run | 17,006 | 27,690 | 39,273 | round4 实测区间；3 次 LLM 调用 |
| llm 合成 / 篇 | 3,278 | 4,180 | 5,159 | 既有 summary 实测 |
| 离线 extractive 渲染 | 0 | 0 | 0 | 确定性改写 |

### 5.2 分批合计 token

| 批次 | Supervisor 仅管线 | Supervisor + llm 合成 |
|---|---:|---:|
| MVP 4 run | **68.0k – 157.1k**（均值 110.8k） | **81.1k – 177.7k**（均值 127.5k） |
| 5 run | 85.0k – 196.4k（均值 138.5k） | 101.4k – 222.2k（均值 159.4k） |
| 8 run | 136.0k – 314.2k（均值 221.5k） | 162.3k – 355.5k（均值 255.0k） |

- 抽取 / 建包 / 去重 / 上下文窗口 / risk tag / 盲重复：**0 API**。
- 墙钟：仓库内无逐 run 墙钟实测；按端点速度估算 **5–15 分钟/run**，4 run 约 20–60 分钟；离线渲染秒级。以当次网络/端点为准。
- 判官阶段成本不计入本阶段（dev n=83 实测：判官 A ≈602 token/条、B ≈475 token/条，第三阶段再按常数复算）。

---

## 6. 替代方案（若 4–8 run 仍未达标）

| # | 方案 | 机制 | 代价 | 是否可接受 |
|---|---|---|---|---|
| ALT1 | **抬高单篇 claim 抽取上限** | render `--max-claims` 12 → 18–24；既有台账 eligible pool 每 run 119–147 条可用 | extractive 渲染仍 0 API；长报告重复句/边角句增多，需过 eligibility 过滤与人工复核；双重去重不变 | **优先尝试**，代价可接受，不损语料独立性 |
| ALT2 | **混入 llm 合成路径** | Supervisor 台账之上跑 llm 一次 JSON 合成，5–8 条/篇，文本复发低于 extractive | 每篇 3.3k–5.2k token；额外 LLM 依赖；单篇产出更低，单独撑 100 需 16–18 篇 | 可作补充路线，不能单独达标；需 key 授权 |
| ALT3 | **扩到更多论文** | 按候选清单继续加 seed 与 hash-pinned 语料，线性加 run | Supervisor token 与收集量线性增长；extractive 达 100 需 10–12（乐观）/19–34（保守）run | 最直接但成本最高；先 MVP 实测保留率再决定 |
| ALT4 | **改用 citation-level 口径** | 证据单元从 report-level 句降到引用/条目级 | 与 dev report-level 口径不可比；判官 schema/解析需改；须明确标注口径偏移 | **不默认采用**；须用户同意接受口径不可比 |
| ALT5 | **既有 DB 第二梯队离线切片**（0 API 后备） | round4 库内 535 条文本未撞 dev 的可入选台账 claim 离线切片 | 与 dev 同图同语料，独立性弱；须再过双重去重与复发检查；不计入独立新 seed | 仅应急补充，启用须另行授权 |

---

## 7. 需要用户做什么

### 7.1 需用户提供 PDF / 全文（付费版才需要）

| 候选 | 情况 |
|---|---|
| aioir_010 Retinexformer | arXiv 预印本已开放；若要求 ICCV camera-ready / IEEE 版本，需用户提供付费全文 |
| aioir_011 DehazeFormer | arXiv 预印本已开放；TIP / IEEE 版本付费，如需期刊版由用户提供 |
| aioir_013 DiffBIR | arXiv 预印本已开放；ECCV / Springer 正式版付费，如需由用户提供 |

### 7.2 授权我自己收集（仍需用户点头后才开始）

- 仅开放获取端点：arXiv abs/pdf/html、CVF / ECVA / NeurIPS 开放论文集；**不碰付费墙、不绕过 DRM**。
- 收集后为每份全文计算 sha256，写入新 task JSON 的 `sources[].sha256/path/arxiv_id`；缺文件报 `CORPUS_MISSING`，哈希不一致报 mismatch。
- 即使全部为 OA，开始收集前仍需用户点头；本轮计划阶段不下载。

### 7.3 最小可行批次（MVP）

| 项 | 安排 |
|---|---|
| 批次 | **4 run**：aioir_006 Restormer、aioir_008 PromptIR、aioir_010 Retinexformer、aioir_012 MoCE-IR |
| 选择理由 | 覆盖全局通道注意力 Transformer / 提示 AIO / Retinex 低光 / MoE 路由四个不同方法族；退化类型含 derain/deblur/denoise、denoise/derain/dehaze、low-light、孤立+组合退化 |
| 延后批次 | aioir_007 Uformer、aioir_009 NAFNet、aioir_011 DehazeFormer、aioir_013 DiffBIR |
| token | Supervisor 仅管线 68.0k–157.1k（均值 110.8k）；加 llm 合成 81.1k–177.7k（均值 127.5k）；离线渲染 0 |
| 墙钟估算 | 4 run 约 20–60 分钟 Supervisor + 离线渲染秒级（估算，以当次端点为准） |
| Gate | 4 run 跑完离线渲染与双重去重后，报告原始 Finding、新唯一数、实测保留率、minority 候选数；达标再扩到 8 run 或启用替代方案；未达门槛停下报告，不硬凑 |

### 7.4 待用户决策项

1. 授权 OA 自收集 8 篇全文，还是改为用户提供 PDF？
2. 是否同意新建 `benchmarks/tasks/aioir_006…013.json`（仅登记与钉哈希，**不跑 run**）？
3. MVP 口径：extractive 离线渲染优先；llm 合成是否并行开启？
4. 若 4 run 未达 ≥100 / ≥30，选择哪条替代方案（ALT1 抬上限 / ALT2 混 llm / ALT3 扩论文 / ALT4 口径偏移）？
5. minority 采样：在新语料实测 risk-tag 覆盖前，**不擅自过采样或改抽样比例**（沿用 `RESULT_1ST_BATCH.md` §4.3 结论）。

---

## 8. 口径与不确定项

- 保留率 25–45%（保守）锚定本批实测 25.0%；70–90%（乐观）为 INVENTORY §4.4 新语料假设；两档均未在新语料上实测，第一批真实去重后校准。
- minority 20–30% 取自本批 25.6%；新论文表格/数值密度未知，table/cross-source 标签占比可能变化。
- 候选元数据（标题、编号、会议、OA 状态）来自联网检索核实；arXiv 版本以收集时钉哈希的具体版本为准，同 ID 不同版本不计为第二候选。
- 本计划未生成 `packet.json` / `annotation_sheet.csv`，未跑 A/B judge，未读取任何 key，未修改 dev 包与既有 `reports/`，未 commit。

---

## 9. 补充核查（跨线，2026-11-20）：12 条/篇是**参数**不是语料上限

§0 与 §4 的“原始上限 96／8 run 达不到 100”是以“每篇 12 条”为前提推出的。独立核查后确认：**12 不是语料事实，而是一个默认参数**，因此 ALT1 比 §6 里估的更乐观。

**代码事实（已读源码核对）**
- `src/research_os/reporting/artifacts.py:226` `def select_report_claims(graph, *, max_claims: int = 12, task=None)`；`:258` `def render_research_report(graph, *, max_claims: int = 12, task=None)`。
- `scripts/render_p8_reports.py:53` 调用 `render_research_report(graph, task=task)` —— **没传 `max_claims`，走默认 12**；该脚本当前**没有** `--max-claims` 开关。

**每 run 的可用台账池（只读查库实测，`claims` 表按 run_id 计数）**

| DB | run | claims（可用池） |
|---|---|---:|
| bench-p8-round2 | `run_07a02126c1ae` | 217 |
| bench-p8-round2 | `run_06f37fb4ef51` | 182 |
| bench-p8-round2 | `run_ea9cd3c040fb` | 180 |
| round3/final-a | `run_0ef4872760a6` | 243 |
| round3/final-a | `run_a946360729c8` | 182 |
| round3/final-a | `run_78d6fc421297` | 217 |
| round3/final2-a | `run_484d45633b4a` / `run_74465498b8b5` | 217 / 180 |
| round3/run1 | `run_3f97c8b19ced` / `run_f9d6c7f9d231` | 217 / 243 |
| round3/final-b | `run_ddd99514ea87` | 217 |
| bench-p8（旧库，第二遍抽取） | `run_94b5b540d88d` / `run_c55a512222df` | 0（claims 落旧 schema，本表计 0） |

即每 run 有 **180–243 条** claim，报告只取前 12 条。**抬到 20–25 时，200 条以内的池子完全撑得住。**

**对结论的修正**
- 8 篇 × 12 = 96 的天花板，**只在 `max_claims=12` 下成立**。改 20 后 8 篇原始上限 **160**，改 25 后 **200**——≥100 在**新语料**上变得可达，且**不需要跑更多 run、不需要 key、不改任何判官 prompt**。
- 但抬上限只在**新语料**上有意义：既有 5 问的第 13–40 名 claim 主要是 figure_caption / table_fragment / truncated（本批 39 条残余即此构成，verbatim 100%），抬上限等于把边角句灌进 held-out，会放大“100% verbatim”问题而不是缓解。§6 ALT1 的“优先尝试”应加限定：**先有新语料，再抬上限**。
- 代价与可接受性：`select_report_claims` 是确定性排序 + 可选 critical-fact 补齐，抬上限不引入随机性；但单篇报告变长（12→20–25 Finding），与 dev“12 条/篇”在**篇幅**上不可比——claim 级标注仍是逐句独立判定，可比性不受影响，**但必须在 README 里声明篇幅口径差异**。
- 实施成本（0 API）：给 `scripts/render_p8_reports.py` 加 `--max-claims` 透传（1 处 argparse + 1 处调用），不改 `artifacts.py` 默认值，避免影响既有产物的可复现性。

**据此推荐的 MVP 口径（替换 §7.3 的“extractive 12 条/篇”）**
- 4 run × `--max-claims 25` = 原始 100；新语料与 dev 零语料重叠、跨论文重复预计很低 → 新唯一预计 **80–95**，仍略差；**5 run × 25 = 125 → 新唯一预计 100–120**，正好落在目标区间。
- 若 5 run × 25 实测 n<100，再抬到 30 或补第 6 篇，**不先扩 run 数**。
