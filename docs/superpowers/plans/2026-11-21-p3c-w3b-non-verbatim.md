# P3c W3b：非逐字富集的新 held-out 计划

- **日期**：2026-11-21（Asia/Shanghai）
- **状态**：**PLANNED**；本文件只做设计，**未跑 API、未改 prompt、未动 gate**
- **前置**：`docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`、`docs/evaluation/2026-11-21-p8-p3c-hardcase-closeout.md`
- **目标**：解决 W3 的少数类不足，给 A V2+verbatim 短路 / A v3+verbatim 短路一个**新鲜、非逐字、少数类≥30**的 held-out

## 1. 为什么不能只靠 0 API 扩渲染

现有 5 个新 seed run 的 DB 仍可离线重渲染。2026-11-21 实测 `--max-claims 50`：

| task | eligible claims |
|---|---:|
| aioir_006 Restormer | 48 |
| aioir_007 Uformer | 45 |
| aioir_008 PromptIR | 29 |
| aioir_009 NAFNet | 37 |
| aioir_010 Retinexformer | 29 |
| **合计** | **188** |

比 `--max-claims 25` 的 125 条多 63 条原始；扣掉 too_short、dev 重叠与跨篇重复，预计新增约 50 条。但 held-out v2 的非逐字率只有 **4/101 = 4%**，新增 50 条大约只多 **2 条非逐字**，远不够 30 条少数类。

结论：**0 API 扩渲染只能做补充，不能解决少数类不足。**

## 2. 为什么改用 LLM 合成报告

同一套 P3c 口径下：

| 来源 | report_mode | n | 非逐字 | 非逐字率 |
|---|---|---:|---:|---:|
| dev 83 | 混合（ledger/offline/llm） | 83 | 40 | 48.2% |
| held-out v2 | extractive | 101 | 4 | 4.0% |

逐字率不是判官能力问题，是**报告构造方式**问题：extractive 报告把证据句直接搬进 report，claim 与 evidence 必然高度重合；LLM 合成报告会改写、合并、加范围，才会产生 scope/trade-off/qualifier 类非逐字 claim。held-out v2 的 3 条少数类全部落在 4 条非逐字 claim 上，说明**少数类富集只能从非逐字 claim 里找**。

## 3. 采样设计（预注册）

### 3.1 新 seed

- 选 **8 篇**未进入 dev 83 / held-out v2 的 OA 论文；优先图像 restoration / low-level vision，与现有 5 篇同领域但不同论文。
- 每篇 1 次 Supervisor run，`report_mode=llm`，`max-claims 25`；预计 raw 200 条，扣 invalid/重复后 **150–180 条**。
- 若 LLM 合成非逐字率接近 dev 的 48%，则非逐字约 **70–85 条**，足够选 60 条非逐字 + 100 条逐字对照。

### 3.2 分层

| 层 | 规模 | 选择规则 | 用途 |
|---|---:|---|---|
| **V 逐字层** | 100 条 | 所有 claim/evidence 归一化后完全相同；随机抽 100 | 测 supported specificity；短路应全 supported |
| **N 非逐字层** | 60 条 | 所有非逐字 claim；按数字/实体/范围/qualifier/trade-off 风险标签分层，**不看判官预测** | 测 partial/unsupported recall；承载少数类 |
| **合计** | 160 条 | n≥150 | 满足 W3 样本量下限 |

- 非逐字层先选**所有**候选；若超过 60，按预注册风险标签配额抽（数字矛盾、范围外扩、trade-off、qualifier、表格各占上限），不按判官对错挑。
- 逐字层随机抽，禁止从判官误杀里挑。
- 与 dev 83 / held-out v2 101 双路去重（归一化文本 + evidence_id），零重叠才入包。

### 3.3 标注

- 用户 + 独立 subagent 双人盲标；两人都看不到对方标签与判官预测。
- 分歧交用户 adjudication；记录 `annotation_spec_v3`（见 §5）。
- 预计 160 条 × 40–60 秒 ≈ **1.8–2.7 小时**，不含分歧复核。

## 4. 评分与门禁（提案，需用户签字）

当前 W3 的 `κ≥0.60` 在自然报告上不可用：少数类只有 3 条，κ 对单条翻转极敏感。W3b 改为**分层报告**，不把 160 条混成一个 κ：

### 4.1 主指标（非逐字层 N=60）

| 指标 | 门槛 | 说明 |
|---|---:|---|
| supported specificity | ≥0.95 | 人标 supported 中判 supported 的比例 |
| partial recall | ≥0.60，且 partial 例数 ≥15 | 不允许靠 1–2 条撑 |
| unsupported recall | ≥0.80，且 unsupported 例数 ≥15 | 数字/实体矛盾必须抓到 |
| balanced accuracy | ≥0.85 | 三类 recall 的宏平均 |
| unclear rate | ≤0.10 | 不允许用 unclear 逃避 |

### 4.2 辅助指标（逐字层 V=100）

| 指标 | 门槛 | 说明 |
|---|---:|---|
| verbatim supported rate | =1.00 | 短路规则应 100% supported；任何非 supported 都是规则/解析 bug |
| agreement with human | ≥0.98 | 逐字层只做 sanity check |

### 4.3 判官比较

- **A V2 + 短路**：默认主判官。
- **A v3 + 短路**： challenger；dev 上 83/83，held-out v2 与 A V2 打平 101/101；在 N 层看 trade-off/qualifier 是否真的更好。
- B + 短路：仅诊断，不进 gate；重点看 unsupported recall。

### 4.4 门禁结论

- 只有 N 层三类门槛 + V 层 sanity 全过，才可 `MEASURED_CANDIDATE`；否则仍 `SCREENING_ONLY`。
- 不再用“总样本 κ”作为唯一门槛；κ 在 N 层可作辅助，但 N 层是分层富集，κ 的 prevalence 不代表自然分布。
- 任何“160 条全对”都不等于 gate 通过：必须报告 N/V 分层、少数类例数与 Wilson 下界。

## 5. 规范 v3（本轮要补的条款）

在 `annotation_spec_v2.md` 基础上新增：

1. **逐字同一性主锚点**：claim 与 evidence 归一化后完全相同 → supported；相邻句比较对象/qualifier 缺失不降级，除非有显式数字/实体矛盾。
2. **scope 两分**：核心数字被推翻 → unsupported；核心成立、范围多出 → partial。
3. **表格碎片**：逐字相同且数字/方法名可读 → supported，不判 unclear；只有无法读出任何可核对事实才 unclear。
4. **训练 recipe**：逐字相同且超参齐全 → supported；相邻 ablation setting 不作为必要条件。
5. **脚注例外**：逐字 claim 若证据窗口含 “results ... incorrect / retract / erratum / correction to paper” → 不短路，按 D1 判 partial。

规范 v3 只写规则与反例，不写 101/83 的具体 claim id，避免过拟合。

## 6. 成本与排期

| 项 | 估算 |
|---|---:|
| 8 篇 LLM 合成 run | 8 × 15k–20k tokens ≈ **120k–160k** |
| 非逐字层 judge 调用 | 60 条 × 2 判官 × 2 次（A V2/A v3）≈ 240 条；按 12 条/组约 20 组/判官 |
| 判官 token | 约 **60k–90k**（只跑非逐字，短路掉 100 条逐字） |
| 人工标注 | 1.8–2.7 小时 |
| 0 API 扩渲染 | 已有 188 eligible，可先做补充，不替代新 run |

- 成本以实际价格表为准；未配置价格表时只记 token。
- API 只在用户明确授权后跑；key 只从 `D:\whale.txt` 首行读，`--api-key-file` 传入，不打印、不提交。
- 判官 CLI 已支持 `--verbatim-bypass`：W3b 的 100 条逐字层不调用模型，只有 60 条非逐字层进判官。

## 7. 停止条件

- 8 篇跑完，非逐字 <40 或 N 层少数类 <30：加 4 篇同领域新论文；不调 prompt。
- N 层 partial <15 或 unsupported <15：扩大非逐字候选池，优先数字/范围矛盾；不从判官错误里挑。
- 任何 prompt 改动必须单独授权；不得用 W3b 标签反推 prompt 规则。
- 若 12 篇后仍 <30 少数类：停止 W3b，回到“改变报告构造/claim 类型”的产品决策，而不是继续堆论文。

## 8. 交付物

- 新 seed/task 登记与 run 清单；
- `docs/evaluation/p3c_heldout_v3/` packet、annotation sheet、双人标签、adjudication；
- N/V 分层评分与门禁结论；
- A V2+短路 vs A v3+短路的对比；
- 一句话结论：gate 升级或仍 `SCREENING_ONLY`。
