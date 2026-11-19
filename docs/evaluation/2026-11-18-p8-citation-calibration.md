# Citation calibration 50：判官一致性校验

- **日期**：2026-11-18
- **输入**：`docs/evaluation/citation-calibration-50/packet.json`（50 条互盲项）
- **独立标注**：`docs/evaluation/citation-calibration-50/labels_subagent.json`（子 agent，`blind_to_judge=true`）
- **对照标签**：`reports/p8-closeout-p8-real/calibration_private_gold.json`（round3 `judge_A`）
- **比较结果**：`reports/p8-closeout-p8-real/calibration_comparison.json`
- **API 调用**：0

## 一句话结论

**判官与子 agent 的一致性未过门：agreement 68.0%，Cohen's κ = 0.3025（< 0.60）。** 但 P1b 的第三裁决显示：**judge A 更接近第三裁决（10/16 = 62.5%），子 agent 只有 2/16 = 12.5%**；16 条分歧**没有一条是干净的 supported claim-evidence 对**（14 条是片段/表格拼接，2 条是证据错配）。因此低 κ 的根因首先是 **claim 构造与标注对象质量**，不能反过来证明 judge A 整体不可靠。当前仍无真人裁决，`citation_support` 只能保持 **SCREENING ONLY**，不能升级为“科学支撑率”。

## 样本与标签

| 标签 | judge A（对照） | 独立子 agent |
|---|---:|---:|
| supported | 30 | 44 |
| partial | 8 | 1 |
| unclear | 7 | 0 |
| unsupported | 5 | 5 |
| **合计** | **50** | **50** |

样本是按任务与标签分层抽取的 50 条，不是随机总体样本；本报告只做**可靠性**比较，不估计 921 条总体支持率。

## 混淆矩阵

| judge A \ 子 agent | supported | partial | unclear | unsupported |
|---|---:|---:|---:|---:|
| supported | **30** | 0 | 0 | 0 |
| partial | 7 | 0 | 0 | 1 |
| unclear | 7 | 0 | 0 | 0 |
| unsupported | 0 | 1 | 0 | **4** |

## 关键模式

- **judge A 的 partial（8 条）→ 子 agent 7 条判 supported、1 条判 unsupported**；没有一条保留 partial。
- **judge A 的 unclear（7 条）→ 子 agent 全部判 supported**。
- judge A 的 supported（30 条）与 unsupported（5 条）基本稳定；主要分歧集中在 partial/unclear 的边界。
- 50 条 claim 中大部分 claim_text 与 evidence_text 逐字相同；在这个样本里，子 agent 倾向按“文本一致”判 supported，而 judge A 仍给出了 partial/unclear。两者对“支持”的操作定义不一致，而不是简单的谁对谁错。
- 这 16 条分歧所涉标签在 `judge_A_labels.json` 的 `reasons` 中没有可用理由（该字段只覆盖 916/921，且这些条目未命中）；无法从原判官理由复核其 partial/unclear 依据。这一点本身也是判官可审计性缺口。

## P1b：16 条第三裁决

第三裁决由 MainAgent 完成，**不是独立真人、也不是新的盲标注者**；它只用于诊断分歧来源，不作为 ground truth。包与标签：

- `docs/evaluation/citation-calibration-50/adjudication_packet.json`
- `docs/evaluation/citation-calibration-50/adjudication_labels.json`
- `reports/p8-closeout-p8-real/adjudication_comparison.json`

### 结果

| 第三裁决 vs | agreement | Cohen's κ |
|---|---:|---:|
| judge A | **10/16 = 62.5%** | **0.3143** |
| 独立子 agent | **2/16 = 12.5%** | **0.0857** |

第三裁决分布：**partial 10、unclear 5、unsupported 1、supported 0**。

### 分歧的构成

| 类型 | 条数 | 例子 |
|---|---:|---|
| 片段/截断/表格拼接，claim 不是完整命题 | **14** | `cal_007` 以 “2 for…” 开头；`cal_008` 以 “(2025)), while…” 开头；`cal_010`/`cal_030`/`cal_049` 是图表文字拼接 |
| 证据与 claim 不是同一关系（证据错配/只支持弱化版） | **2** | `cal_011` 只讲查询激活机制，未支持跨数据集显著提升；`cal_028` 只讲精度/参数/算力，未支持编解码阶段功能建模 |

关键事实：**16/16 都不是“干净 supported claim-evidence 对”，第三裁决没有给出任何 supported。** 子 agent 在这 16 条中给了 14 条 supported，说明它主要按“文本是否逐字相同”判断，而不是按“是否支持一个完整 claim”判断。judge A 虽更接近第三裁决，但 κ 仍只有 0.3143，说明它也不是可靠 ground truth。

### 对 P1 结论的修正

P1 的低 κ **不是**“judge A 被证明普遍判错”，而是：

1. **claim 构造失败**：大量 claim 是表格/图注/截断句，根本没有可判的完整命题；
2. **子 agent 过度 supported**：把字符串相同当成语义支持；
3. judge A 在 partial/unclear 上更保守，方向更接近第三裁决，但仍缺乏可复核理由与真人验证。

因此 `citation_support` 的 **SCREENING ONLY** 结论不变，但理由要从“判官不可靠”改成“**标注对象与标注协议都不支持把该数字当质量结论**”。

## 门禁判定

按 P8 计划的 P1 门槛：

| κ | 用途 |
|---|---|
| ≥ 0.70 | 可作主标签 |
| 0.60–0.69 | 只作筛查 |
| **< 0.60** | **不得作主指标** |

本次 **κ=0.3025**，属于第三档：

1. `citation_support=92.18%` 保留为“round3 模型判官结果”，但状态应降为 **SCREENING ONLY / NOT A QUALITY KPI**。
2. 不应再花 39 次判官调用把 round4 的 1,004 条 claim 补成同样的 92% 量级；这不仅会重复弱标注，还会把 claim 构造缺陷继续放大。
3. 若要继续使用 citation_support，必须先做：
   - 明确 supported / partial / unclear 的操作定义与边界例子；
   - 先清理 claim：拒绝表格/图注/截断句进入 support 分母；
   - 对 16 条分歧做**独立真人**裁决，统计判官错误方向（当前第三裁决只是 MainAgent 诊断，不是真人）；
   - 至少再有一个独立标注者，计算 inter-annotator agreement；
   - 把“claim 与 evidence 逐字相同”的条目单独分层，不混入“综合 claim”的支持率。

## 对 P8 的影响

- `citation_support` 仍是 **model-annotated**，现在有两条限制：**judge-vs-independent κ 只有 0.30**；**16 条分歧的第三裁决显示 14 条 claim 是片段/表格，2 条证据错配**。
- P8 不能因此宣布 DONE；反而应把 citation 口径从“质量指标”降级为“筛查/构造性上限”。
- 低 κ 首先应归因于 **claim 构造**，而不是给 judge A 判“普遍错误”；但 judge A 仍无真人验证，不能作主指标。
- P9 的 report-level citation support 必须重新设计：先保证 claim 是完整命题，再谈 judge prompt；不能复用当前 judge prompt 作为主判官。

## 复现

```powershell
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\build_citation_calibration_packet.py"
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\compare_citation_calibration.py"
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\build_citation_adjudication_packet.py"
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\compare_citation_adjudication.py"
```

脚本不读取或写入 API key，不调用外部服务。
