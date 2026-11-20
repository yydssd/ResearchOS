# P3c Held-out · 第一批结果（W3 · 0 API · Gate 未过，停建包）

- HEAD：`f7f0b2f`（未 commit；本轮工作区新增内容见末节清单）
- 生成时间：2026-11-20 (+08:00)
- 纪律：**0 API**——未读 key、未设 key、未联网、未调用任何模型；证据库以 `sqlite mode=ro` 只读打开；未跑 A/B judge；未改 dev 包、未改既有 `reports/`、未改 prompt。
- 判定口径：去重后新唯一 claim **n = 39**，低于 gate 下限 **100**；按任务书**停止**，不建包、不硬凑、不扩篇数。

## 1. 结论摘要

- 渲染 extractive 报告：**13** 篇，覆盖 **6** 个 bench DB、4 个 task（`aioir_001/002/003/004`；`aioir_005` 本批未选，仓库内也无未用新 seed）。
- 原始 Finding：**156** 条（13 × 12）。
- 三重去重后新唯一：**39** 条；距 100 条下限缺口 **61** 条。
- 与 dev（83 条）重叠：**114** 条被剔除（文本命中 **114**、evidence_id 命中 **0**）；保留集合对 dev 的文本/evidence 重叠均为 **0**。
- 跨篇重复：**3** 条；无效（空白/过短/无证据/证据空文本）：**0** 条。
- **未生成** `packet.json` / `annotation_sheet.csv` / `annotation_review.md`；本批不进入人工标注。

## 2. 13 篇渲染清单与逐篇贡献

| # | DB 目录 | run_id | task | Finding | dev 剔除 | 跨篇剔除 | 保留 |
|---:|---|---|---|---:|---:|---:|---:|
| 1 | `reports/bench-p8` | `run_94b5b540d88d` | aioir_001 | 12 | 10 | 0 | 2 |
| 2 | `reports/bench-p8` | `run_c55a512222df` | aioir_003 | 12 | 8 | 0 | 4 |
| 3 | `reports/bench-p8-round2` | `run_07a02126c1ae` | aioir_001 | 12 | 10 | 0 | 2 |
| 4 | `reports/bench-p8-round2` | `run_06f37fb4ef51` | aioir_002 | 12 | 6 | 0 | 6 |
| 5 | `reports/bench-p8-round2` | `run_ea9cd3c040fb` | aioir_004 | 12 | 9 | 0 | 3 |
| 6 | `reports/bench-p8-round3/final-a` | `run_78d6fc421297` | aioir_001 | 12 | 10 | 0 | 2 |
| 7 | `reports/bench-p8-round3/final-a` | `run_a946360729c8` | aioir_002 | 12 | 6 | 0 | 6 |
| 8 | `reports/bench-p8-round3/final-a` | `run_0ef4872760a6` | aioir_003 | 12 | 8 | 1 | 3 |
| 9 | `reports/bench-p8-round3/final2-a` | `run_484d45633b4a` | aioir_001 | 12 | 10 | 0 | 2 |
| 10 | `reports/bench-p8-round3/final2-a` | `run_74465498b8b5` | aioir_004 | 12 | 9 | 0 | 3 |
| 11 | `reports/bench-p8-round3/run1` | `run_3f97c8b19ced` | aioir_001 | 12 | 10 | 0 | 2 |
| 12 | `reports/bench-p8-round3/run1` | `run_f9d6c7f9d231` | aioir_003 | 12 | 8 | 1 | 3 |
| 13 | `reports/bench-p8-round3/final-b` | `run_ddd99514ea87` | aioir_001 | 12 | 10 | 1 | 1 |

任务问题映射：

- `aioir_001`：Can unified all-in-one image restoration models reduce parameters or FLOPs while keeping PSNR competitive?
- `aioir_002`：Does degradation-aware prompting improve adverse-weather image restoration?
- `aioir_003`：Do all-in-one image restoration models generalize to unseen or mixed degradation types?
- `aioir_004`：Is multi-scale feature aggregation effective for real image restoration?
- `aioir_005`：How do all-in-one restoration models handle domain-specific degradations such as underwater and adverse weather?

## 3. 去重明细（顺序：无效 → dev 双重去重 → 跨篇去重）

| 阶段 | 条数 | 说明 |
|---|---:|---|
| 原始 Finding | 156 | 13 篇离线渲染，每篇 12 条 |
| 无效剔除 | 0 | 空白 / 过短(<15 词) / evidence 不可解析 / 证据空文本 |
| dev 重叠剔除 | 114 | 归一化文本命中 **114**；evidence_id 命中 **0** |
| 跨篇重复剔除 | 3 | 同一句跨 run 复发（归一化文本或 evidence_id） |
| **最终新唯一 n** | **39** | 与 dev 零重叠（文本、evidence_id 双路核验） |

去重判据与建包器一致：归一化 = 小写 → 去 hedge 前缀 → 仅保留 `[a-z0-9]` 词元；文本 OR evidence_id 任一命中即剔除。明细见 `overlap_report.json`。

## 4. 分布统计

### 4.1 按 task / DB / mode

| 维度 | 分布 |
|---|---|
| task | {"aioir_001": 11, "aioir_003": 10, "aioir_002": 12, "aioir_004": 6} |
| DB | {"reports/bench-p8": 6, "reports/bench-p8-round2": 11, "reports/bench-p8-round3/final-a": 11, "reports/bench-p8-round3/final2-a": 5, "reports/bench-p8-round3/run1": 5, "reports/bench-p8-round3/final-b": 1} |
| mode | {"extractive": 39} |

### 4.2 来源（source_title）分布

| 来源标题 | 条数 |
|---|---:|
| SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration | 11 |
| Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation | 10 |
| All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model | 8 |
| UniUIR: Considering Underwater Image Restoration as An All-in-One Learner | 5 |
| TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions | 4 |
| Learning Enriched Features for Real Image Restoration and Enhancement | 1 |

### 4.3 Risk 标签与 verbatim 占比

| risk_tag | 条数 |
|---|---:|
| footnote | 7 |
| trade-off | 1 |
| qualifier | 3 |
| table | 0 |
| cross-source | 0 |
| verbatim | 39 |

- **verbatim 占比**：39/39 = **100.0%**（extractive 近逐字复述，符合本地抽取式口径）。
- **minority 候选数**（含 footnote / trade-off / qualifier / table / cross-source 任一）：**10**。
- context_missing：**0** 条。

> **minority 候选 < 30 提示**：本批 minority 候选仅 10 条，低于 30。本轮**不擅自改变抽样比例**，也未对 minority 做加密采样。 若后续在新 seed / 新语料上重建包，应先评估风险标签覆盖是否仍偏薄，再决定是否对 minority 定向过采样；当前残余条目以 verbatim 为主，风险标签池本身偏薄，加密采样空间有限。

## 5. 盲重复与标注工作量（仅估算，未建包）

- 若按 `--dup-ratio 0.12 --seed 20261120` 建包，39 条原条目预计抽取盲重复 **5** 条（`round(39 × 0.12)`）；本轮未生成 `dup:` 条目。
- 标注工作量估算：按每条约 40–60 秒，39 条约 **26–39 分钟**（**0.43–0.65 小时**）；该估算不包含盲重复复检与争议复核时间。
- 本批不进入标注；标注入口待新包建成后由 `annotation_sheet.csv` 提供（本轮不存在该文件）。

## 6. 为什么停在这里、不硬凑

1. **产出上限问题，不是标注损耗问题**：本地仅 5 个 seed、15 份 hash-pinned 文档；各轮次 DB 是同一批图的同构快照（evidence/claims 规模一致），本地抽取式渲染按确定性规则从同一台账选句。
2. **canonical 报告句已被 dev 覆盖**：dev 83 条中 44 条为 ledger 抽取句；新报告每篇选出的高显著度 finding 句大多与 dev 归一化文本整句相同（114/156 文本命中，evidence_id 因快照重新哈希而 0 命中）。
3. **残余条目质量偏弱**：去重后留下的 39 条多为台账边角句——图题、表切片、参考文献行、断词残句等；即便不进一步按 eligibility 过滤，数量也已低于 100；严格过滤只会让 n 更低。
4. **纪律约束**：任务书规定 n<100 时停止，报告实际 n 与缺口，不扩篇数、不硬凑、不从 dev 池回捞；本轮未追加渲染，未改抽样比例。

## 7. 结构性限制与下一步建议

- 要稳定支撑 100–120（乃至 150–200）条独立 held-out，前提是**新增 task seed 与 hash-pinned 本地语料**；重复跑同一 5 问，新增事实会继续递减。
- 后备池（仅供离线参考，独立性弱于新 run）：既有 round4 库内尚有文本未撞 dev 的可入选台账句，需再过双重去重与复发检查；是否启用须另行授权。
- llm 合成 / Baseline A/B 路线本轮未尝试；其单篇产出更低（见 `INVENTORY.md` §3 实测），在无新 seed 情况下不构成突破 100 的可行路径。

## 8. 本轮产物与未做事项

### 已写入仓库（`docs/evaluation/p3c_heldout/`）

- `overlap_report.json`：dev 重叠 114 条明细、跨篇重复 3 条、无效 0 条、各阶段计数；保留集合 dev 双路重叠 = 0。
- `RESULT_1ST_BATCH.md`：本文件。
- `reports/<run_id>/`：13 篇离线渲染的 `{task_id}.md` 与 `summary.json`（目录名 `reports/` 被 `.gitignore` 忽略，未跟踪）。

### 未生成 / 未执行

- 未生成 `packet.json`、`annotation_sheet.csv`、`annotation_review.md`、`leak_scan.json`（停在 gate 前）。
- 未跑 `run_baseline_api.py`、未跑 A/B judge、未读取任何 key、未联网。
- 未修改 `docs/evaluation/p3c_expand/`、未修改既有 `reports/` 目录、未修改 prompt、未 commit。

