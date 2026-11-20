# P3c Held-out · 第二批结果（5 篇新 seed · Gate 通过 · 已建包）

- 生成时间：2026-11-20 (+08:00)
- 范围：`aioir_006`…`aioir_010` 五个新登记 task，各 1 次 Supervisor；渲染 `--max-claims 25`；建包 0 API。
- 纪律：未跑 A/B judge、未改 judge prompt；key 仅在进程环境变量内使用，未回显/落盘/进 git；raw 脱敏；未 commit；未改 `p3c_heldout/`、`p3c_expand/`、task JSON 与 prompt。
- 判定口径：去重后新唯一 **n = 101**，达到 gate 下限 **100**；minority 候选 **45 ≥ 30**，按门槛**正常建包**，无需补第 6 篇。

## 1. 跑批逐 run 实测（成本为实测值，非估算）

| task | run_id | scorecard | run 状态 | LLM calls | input tokens | output tokens | total tokens | 墙钟 (s) | 重试 | 错误 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| aioir_006 | `run_f4f5ebac6b5a` | MEASURED | COMPLETED | 1 | 2,668 | 9,029 | 11,697 | 68.38 | 0 | — |
| aioir_007 | `run_0af2d13b5558` | MEASURED | COMPLETED | 1 | 2,435 | 6,978 | 9,413 | 49.92 | 0 | — |
| aioir_008 | `run_8635ec5b1ffc` | MEASURED | COMPLETED | 1 | 2,239 | 4,663 | 6,902 | 33.72 | 0 | — |
| aioir_009 | `run_fbf790abaaf7` | MEASURED | COMPLETED | 1 | 2,523 | 6,167 | 8,690 | 31.34 | 0 | — |
| aioir_010 | `run_624468876493` | MEASURED | COMPLETED | 1 | 2,444 | 8,674 | 11,118 | 41.03 | 0 | — |
| **合计** | — | — | — | **5** | **12,309** | **35,511** | **47,820** | **224.39** | **0** | — |

- 5/5 run `COMPLETED` / `MEASURED`；每条预算 `llm_token_usage_complete = true`，token 双项齐全可核。
- 重试次数 0：provider 为单次尝试，客户端与 describer 均无重试循环；一次失败记为 L3 事件，不重跑。
- 每篇各有 1 条 L3 防守层部分拒绝事件（`METHOD_DESCRIPTION_REJECTED` / `METHOD_POINT_UNLOCATABLE`），属要点被四道防线丢弃，**不是 run 失败**；不影响证据/claim 落库。
- 成本说明：provider 价格表未配置，`cost_usd` 为 N/A（未折算美元）；上表为实测 token 用量。search_calls 全部 0（本地切片，未联网检索）。
- 与锚点对比：实测 47,820 tokens / 5 run（均值 9,564/run），落在预估区间 85k–196k 之内偏下限。

## 2. 去重各阶段

| 阶段 | 条数 | 说明 |
|---|---:|---|
| 原始 Finding | 125 | 5 篇 × 25（真实条数从 md Finding 列表解析，非 summary 指标） |
| 无效剔除 | 24 | 全部为 `too_short`（归一化后 <15 词）；无证据不可解析、无证据空文本 |
| dev 重叠剔除 | 0 | 归一化文本命中 **0**；evidence_id 命中 **0** |
| 跨篇重复剔除 | 0 | 5 篇之间归一化文本 / evidence_id 均无复发 |
| **最终新唯一 n** | **101** | 对 dev 83 条双路重叠 = 0 |

### 2.1 逐篇贡献

| task | 论文 | 原始 | 无效 | 保留 |
|---|---|---:|---:|---:|
| aioir_006 | Restormer | 25 | 1 | 24 |
| aioir_007 | Uformer | 25 | 4 | 21 |
| aioir_008 | PromptIR | 25 | 6 | 19 |
| aioir_009 | Simple Baselines (NAFNet) | 25 | 8 | 17 |
| aioir_010 | Retinexformer | 25 | 5 | 20 |

## 3. 分布统计（101 条原条目）

### 3.1 风险标签条数（多选，一条可多标）

| risk_tag | 条数 |
|---|---:|
| footnote | 41 |
| qualifier | 7 |
| table | 2 |
| trade-off | 1 |
| cross-source | 0 |
| verbatim | 97 |

- **verbatim 占比**：97/101 = **96.04%**（按 101 条唯一条目；抽取式近逐字复述）。
- **minority 候选数**（含 footnote / trade-off / qualifier / table / cross-source 任一）：**45**（按唯一条目），≥ 30 门槛。
- **计数口径声明**：上表全部按 101 条唯一条目统计，12 条盲重复副本不重复计入。若误用含副本的 113 条为分母，会得到 verbatim 109/113 = 96.46%、minority 49、footnote 45；这些含副本的数字**不是**本包口径，不得对外报告。
- `context_missing`：**1** 条（`ho2:aioir_007:20`，证据句未在源 chunk 定位，前后句置 null 并如实标注原因）。

### 3.2 来源分布

| 来源标题 | 条数 |
|---|---:|
| Restormer: Efficient Transformer for High-Resolution Image Restoration | 24 |
| Uformer: A General U-Shaped Transformer for Image Restoration | 21 |
| Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement | 20 |
| PromptIR: Prompting for All-in-One Blind Image Restoration | 19 |
| Simple Baselines for Image Restoration | 17 |

### 3.3 盲重复

- `--dup-ratio 0.12 --seed 20261121`：从 101 条抽取 **12** 条盲重复（`round(101 × 0.12) = 12`）；包内总数 **113**（101 原条目 + 12 重复）。
- 副本在 CSV 中持有全新 `ho2:<task>:<NN>` 编号（接该 task 序号之后），形状与普通条目一致；无 `dup:` 前缀、无 `duplicate_of` 列、无后缀标记。
- 行序按 `--shuffle-seed 20261121` 确定性打乱（满足约束后有效种子 `20261134`）：副本与原件最小行距 **12** 行（要求 ≥10），副本之间无相邻成块；行序与来源无对应关系。
- 映射仅存内部产物：`packet.json` 副本 `duplicate_of` = 新 CSV id → 原件 id；完整映射见 `build_summary.json` 的 `dup_mapping`。CSV 内无线索。

## 4. 口径与已知坑（复现时必读）

1. **篇幅口径**：本批每篇上限 25 条；dev 包与第一批为 12 条/篇。跨批比较须先对齐该口径。
2. **`summary.json` 指标不可信**：`report_claim_count`、`report_verbatim_rate` 等 `report_*` 字段由 `report_metrics` 按默认 12 条重算；本批 5 份 summary 均显示 `report_claim_count = 12`，而真实 Finding 为 25。真实条数以 md 解析为准。
3. 本批报告 `report_mode = extractive`（台账确定性选句），不含 LLM 合成句。
4. **统计分母**：标签/verbatim/minority 一律按 101 条唯一条目；12 条副本只用于一致性复检，不进任何计数。

## 5. 产物清单（`docs/evaluation/p3c_heldout_v2/`）

| 文件 | 说明 |
|---|---|
| `packet.json` | 113 条（101 + 12 盲重复），`ho2:` 前缀，无 `x2:`、无标签字面量 |
| `annotation_sheet.csv` | 113 数据行 + 表头；`label` / `notes` 全空 |
| `annotation_review.md` | 四类边界、四条易错类型、逐条预览、可疑点清单（无答案） |
| `overlap_report.json` | 阶段计数、无效明细、dev 双路重叠、跨篇重复、分布与实测预算 |
| `leak_scan.json` | 防泄漏自检 `clean: true` |
| `build_summary.json` | 建包参数（dup 比例、抽取/shuffle 种子）、`dup_mapping` 内部映射与唯一条目风险汇总 |
| `reports/<run_id>/` | 5 份渲染 md + summary（gitignore） |

跑批台账：`reports/bench-p8-seeds/_manifest/runs.json`（run_id / 状态 / token / 墙钟 / 重试）；渲染盘点：`reports/bench-p8-seeds/_manifest/render_inventory.json`。

## 6. 标注入口与预计工时

- 入口：`annotation_sheet.csv`；标签四类 `supported` / `partial` / `unsupported` / `unclear`，定义见 `annotation_review.md`。
- 预计工时：原条目 101 条 × 40–60 秒 ≈ **67–101 分钟**；12 条盲重复一致性复检 ≈ **6 分钟**；合计约 **1.2–1.8 小时**（不含争议复核与 10% 二次抽检）。

## 7. 未做事项 / 限制

- 未跑任何 A/B judge，未授权 report-level 评分；包内无 gold / 判官 / 人工标签。
- 未追加第 6 篇，未从第一批旧语料回捞补数；n=101 仅略高于 100 下限，风险池以 verbatim 为主，后续加密采样空间有限。
- 美元成本未折算（价格表未配置）；token 为实测值。
- W3 gate（第一批 n=39 失败记录）状态不变，本批不恢复旧 gate。
