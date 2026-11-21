# P3c v3.3 — Effective Gold 三判官重算（POST-HOC PROBE，非门禁 PASS）

> 生成日期：2026-11-21；离线运行，API 调用 0 次。
> **状态：`PROBE_ONLY`。** effective gold 已经用户确认（仅纠正 017:04 一条），但 A_v4/A_v5 的规则形成与评测都在同一批 60 条上，属 **post-hoc**；本报告任何数字都不是门禁证据，**不得写成 PASS**。正式门禁待 fresh v3.3 packet 按 `fresh_v33_requirements.json` 盲标复验。

## 1. Gold 变化与归因

- Proposed gold：`docs/evaluation/p3c_heldout_v3/probe_v32/labels_proposed_v32.json`（sha256 `d4de4b1b9eeeb02b…`），26 supported / 18 partial / 16 unsupported。
- Effective gold：`docs/evaluation/p3c_heldout_v3/probe_v33/labels_effective_v33.json`，25 supported / 18 partial / 17 unsupported。
- 唯一变化：`w3b:n:aioir_017:04`，supported → unsupported。
- 用户决定：用户确认 017:04 为 gold 错误：source_title 为 "HINet: Half Instance Normalization Network for Image Restoration"，claim 写 NAFNet；该 packet 中 NAFNet 仅出现在这一条 claim，evidence 以 "our model" 指代 HINet，属实体替换（与 020:01 claim DnCNN / 标题 CycleISP 同构），piece 改判 unsupported；该条不进入“要保护的样本”。
- 归因：proposed → effective 的全部指标 delta 仅来自这一条 gold 纠正；三份判官预测未发生任何变化。017:04 三位判官均判 unsupported，因此纠正后该条由「gold supported / 判官 unsupported」的漏判变为「gold unsupported / 判官 unsupported」的命中。

## 2. 口径（与 gate_policy_proposal.md / CALIBRATION_REPORT_V32.md 对齐）

- 标签集合：supported / partial / unsupported / unclear；gold 仅用前三类，unclear 为判官输出。
- Agreement：60 条完全一致比例。
- Cohen κ：四类上计算，机会一致 p_e = Σ_l P_gold(l)·P_judge(l)。
- 单类 recall：gold 为该类且判官同该类的比例；gold 空类记 null，不进 balanced。
- Balanced accuracy：supported/partial/unsupported 三类 recall 的算术平均（**不是** (specificity+recall)/2）。
- Supported specificity：gold 少数类（partial+unsupported）中判官未判 supported 的比例。
- Unclear rate：判官 unclear 数 / 60；unclear 不进 gold recall 分母。
- Minority：60 − gold supported 数。
- 口径一致性核对：policy 与校准报告均定义 balanced 为三类 recall 均值；v3.2 校准报告 A_v2 balanced 0.7906 可由 28/41、8/9、8/10 复现，未发现历史口径分歧，无需第二套口径并算。

## 3. Effective gold 下逐判官指标（main, n=60）

| 判官 | 角色 | 一致率 | κ | balanced | specificity | sup recall | partial recall | unsup recall | unclear |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A_v2 | eligible | 53/60 (0.8833) | 0.8204 | 0.8671 | 32/35 (0.9143) | 25/25 | 14/18 | 14/17 | 0 |
| A_v4 | post-hoc | 53/60 (0.8833) | 0.8218 | 0.8682 | 34/35 (0.9714) | 25/25 | 13/18 | 15/17 | 0 |
| A_v5 | post-hoc | 56/60 (0.9333) | 0.8984 | 0.9238 | 35/35 (1.0000) | 25/25 | 16/18 | 15/17 | 0 |

## 4. 3×3 混淆矩阵（effective gold；行=gold，列=判官）

### A_v2 · effective gold

| gold \ judge | supported | partial | unsupported | 行和 |
|---|---:|---:|---:|---:|
| supported | 25 | 0 | 0 | 25 |
| partial | 3 | 14 | 1 | 18 |
| unsupported | 0 | 3 | 14 | 17 |
| 列和 | 28 | 17 | 15 | 60 |

### A_v4 · effective gold

| gold \ judge | supported | partial | unsupported | 行和 |
|---|---:|---:|---:|---:|
| supported | 25 | 0 | 0 | 25 |
| partial | 1 | 13 | 4 | 18 |
| unsupported | 0 | 2 | 15 | 17 |
| 列和 | 26 | 15 | 19 | 60 |

### A_v5 · effective gold

| gold \ judge | supported | partial | unsupported | 行和 |
|---|---:|---:|---:|---:|
| supported | 25 | 0 | 0 | 25 |
| partial | 0 | 16 | 2 | 18 |
| unsupported | 0 | 2 | 15 | 17 |
| 列和 | 25 | 18 | 17 | 60 |

## 5. Proposed gold → Effective gold 指标 delta

| 判官 | 指标 | proposed | effective | delta |
|---|---|---:|---:|---:|
| A_v2 | 一致条数 | 52 | 53 | +1 |
| A_v2 | κ | 0.7936 | 0.8204 | +0.0268 |
| A_v2 | balanced acc | 0.8506 | 0.8671 | +0.0165 |
| A_v2 | specificity 命中 | 31 | 32 | +1 |
| A_v2 | supported recall 命中 | 25 | 25 | +0 |
| A_v2 | partial recall 命中 | 14 | 14 | +0 |
| A_v2 | unsupported recall 命中 | 13 | 14 | +1 |
| A_v4 | 一致条数 | 52 | 53 | +1 |
| A_v4 | κ | 0.7957 | 0.8218 | +0.0261 |
| A_v4 | balanced acc | 0.8529 | 0.8682 | +0.0153 |
| A_v4 | specificity 命中 | 33 | 34 | +1 |
| A_v4 | supported recall 命中 | 25 | 25 | +0 |
| A_v4 | partial recall 命中 | 13 | 13 | +0 |
| A_v4 | unsupported recall 命中 | 14 | 15 | +1 |
| A_v5 | 一致条数 | 55 | 56 | +1 |
| A_v5 | κ | 0.8726 | 0.8984 | +0.0258 |
| A_v5 | balanced acc | 0.9085 | 0.9238 | +0.0153 |
| A_v5 | specificity 命中 | 34 | 35 | +1 |
| A_v5 | supported recall 命中 | 25 | 25 | +0 |
| A_v5 | partial recall 命中 | 16 | 16 | +0 |
| A_v5 | unsupported recall 命中 | 14 | 15 | +1 |

分母变化：specificity 分母 34 → 35；supported recall 分母 26 → 25；unsupported recall 分母 16 → 17；partial 分母不变（18）。

## 6. 结构项

| 结构项 | 阈值 | proposed gold | effective gold |
|---|---:|---:|---:|
| hardcase supported | ≤ 20% | 1/31 (3.2%) | 0/31 (0.0%) |
| N minority（60 − supported） | ≥ 20 | 34 | 35 |
| gold 分布 | — | 26/18/16 | 25/18/17 |

## 7. 门禁逐项检查（effective gold；阈值冻结未改）

| 检查项 | 阈值 | A_v2 | A_v4 | A_v5 |
|---|---:|---|---|---|
| supported specificity | ≥ 0.95 | 0.9143 / FAIL | 0.9714 / PASS | 1.0000 / PASS |
| partial recall | ≥ 0.6 | 0.7778 / PASS | 0.7222 / PASS | 0.8889 / PASS |
| unsupported recall | ≥ 0.8 | 0.8235 / PASS | 0.8824 / PASS | 0.8824 / PASS |
| balanced accuracy | ≥ 0.85 | 0.8671 / PASS | 0.8682 / PASS | 0.9238 / PASS |
| unclear rate | ≤ 0.1 | 0.0000 / PASS | 0.0000 / PASS | 0.0000 / PASS |

- V 层：supported rate 1.00 （100/100），agreement 1.00；确定性短路，本轮未改动。
- Minority：35（≥20 满足）；hardcase supported 0/31（≤20% 满足）。
- A_v4/A_v5 `gate_eligible=false`：上表其指标仅作 post-hoc 诊断，不参与门禁结论。

## 8. 独立重算交叉验证

- 换回 proposed gold 时，本脚本独立算子复现已公布基线（A_v2 52/60 κ0.7936 balanced 0.8506 spec 31/34；A_v4 52/60 κ0.7957 balanced 0.8529 spec 33/34；A_v5 55/60 κ0.8726 balanced 0.9085 spec 34/34），误差 0。
- Effective gold 与 v3.3 敏感性记录逐项比对：全部一致。
- 受保护文件运行前后 sha256 一致：是 （annotation_sheet_n_v3.csv、annotation_sheet_new7.csv、labels_user_v3_all60.json、packet.json；明细见 rescore_effective_v33.json）。

## 9. 结论

- **`gate_verdict.status = PROBE_ONLY`**；`is_effective_pass = False`。
- 触发/保留 PROBE_ONLY 的理由：
  - A_v2 指标未达标: supported_specificity=0.9143
  - A_v4/A_v5 为 post-hoc：规则形成与评测都在同一批 60 条上，gate_eligible=false，其分数不得作为门禁证据。
  - 正式门禁待 fresh v3.3 packet（见 fresh_v33_requirements.json）复验；本批结论保持 PROBE_ONLY，不得报 PASS。

effective gold 已由用户确认（仅 017:04 一条纠正），但本批 60 条同时是 A_v4/A_v5 的规则来源与评测集，属 post-hoc；即使 N 层指标全部达阈值，也只能报 PROBE_ONLY，必须在全新 v3.3 packet 上按 fresh requirements 盲标复验后才可讨论 PASS。

## 10. 复跑命令

```powershell
& D:\Anaconda\python.exe docs/evaluation/p3c_heldout_v3/probe_v33/rescore_effective_v33.py
```
