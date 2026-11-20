# P3c v3.2 — Proposed Gold 指标重算与门禁复判

> **状态横幅**：本报告所有数字均由脚本从判官原始 labels 重算得到；proposed gold （15 条裁决替换）当前为 `PROPOSED_AWAITING_USER_CONFIRMATION`，**确认前不生效**；本报告**不构成已生效门禁结论**。A_v4 为后验诊断，不进入门禁判定。

- 判定基准说明：`current_gold` 是已生效的用户 gold（其机械门禁结论见 `gate_eval_v32.json`，`PROBE_ONLY`）；`proposed_gold` 是待用户确认的敏感性基准。本文件在两套 gold 上按同一规则分别机械复判，两个结论均给出；两者都不构成已生效门禁。
- 复跑命令：`& D:\Anaconda\python.exe docs/evaluation/p3c_heldout_v3/probe_v32/rescore_audit_v32.py`

## 1. 数据与分布

- 当前 gold（用户 `annotation_sheet_n_v3.csv`）：supported 41 / partial 9 / unsupported 10。
- Proposed gold（15 条裁决：0 supported / 9 partial / 6 unsupported；45 条继承）：supported 26 / partial 18 / unsupported 16。
- 切片：hardcase 31 条，natural 29 条。

## 2. 当前 gold vs Proposed gold 逐判官对比（main, n=60）

| 判官 | gold | 一致率 | κ | supported specificity | partial recall | unsupported recall | balanced acc |
|---|---|---:|---:|---:|---:|---:|---:|
| A_v2 | current | 44/60 (0.7333) | 0.5533 | 19/19 (1.0000) | 8/9 (0.8889) | 8/10 (0.8000) | 0.7906 |
| A_v2 | proposed | 52/60 (0.8667) | 0.7936 | 31/34 (0.9118) | 14/18 (0.7778) | 13/16 (0.8125) | 0.8506 |
| A_v3 | current | 42/60 (0.7000) | 0.5118 | 19/19 (1.0000) | 8/9 (0.8889) | 8/10 (0.8000) | 0.7743 |
| A_v3 | proposed | 52/60 (0.8667) | 0.7952 | 32/34 (0.9412) | 15/18 (0.8333) | 13/16 (0.8125) | 0.8563 |
| B | current | 35/60 (0.5833) | 0.3339 | 19/19 (1.0000) | 8/9 (0.8889) | 2/10 (0.2000) | 0.5662 |
| B | proposed | 48/60 (0.8000) | 0.6918 | 34/34 (1.0000) | 17/18 (0.9444) | 6/16 (0.3750) | 0.7603 |
| A_v4 | current | 40/60 (0.6667) | 0.4568 | 19/19 (1.0000) | 5/9 (0.5556) | 9/10 (0.9000) | 0.6966 |
| A_v4 | proposed | 52/60 (0.8667) | 0.7957 | 33/34 (0.9706) | 13/18 (0.7222) | 14/16 (0.8750) | 0.8529 |

## 3. 混淆矩阵（A_v2，3×3；行=gold，列=判官）

### A_v2 · current_gold

| gold \ judge | supported | partial | unsupported | 行和 |
|---|---:|---:|---:|---:|
| supported | 28 | 7 | 6 | 41 |
| partial | 0 | 8 | 1 | 9 |
| unsupported | 0 | 2 | 8 | 10 |
| 列和 | 28 | 17 | 15 | 60 |

### A_v2 · proposed_gold

| gold \ judge | supported | partial | unsupported | 行和 |
|---|---:|---:|---:|---:|
| supported | 25 | 0 | 1 | 26 |
| partial | 3 | 14 | 1 | 18 |
| unsupported | 0 | 3 | 13 | 16 |
| 列和 | 28 | 17 | 15 | 60 |

### 混淆矩阵 delta（A_v2，current → proposed；数值由两份 confusion 逐格计算）

| gold → judge | current | proposed | delta |
|---|---:|---:|---:|
| supported → supported | 28 | 25 | -3 |
| supported → partial | 7 | 0 | -7 |
| supported → unsupported | 6 | 1 | -5 |
| partial → supported | 0 | 3 | +3 |
| partial → partial | 8 | 14 | +6 |
| unsupported → partial | 2 | 3 | +1 |
| unsupported → unsupported | 8 | 13 | +5 |

## 4. 结构触发

| 结构项 | 阈值 | current gold | proposed gold |
|---|---:|---:|---:|
| hardcase supported 计数 | ≤ 20% | 13/31 (41.9%) | 1/31 (3.2%) |
| N minority（60 − supported） | ≥ 20 | 19 | 34 |

## 5. 门禁逐项检查表（阈值未改动；两套 gold 分别复判）

| 检查项 | 阈值 | current gold 值 / 判定 | proposed gold 值 / 判定 | 触发项 |
|---|---:|---|---|---|
| A_v2 supported specificity | ≥ 0.95 | 1.0000 / PASS | 0.9118 / FAIL | 是 |
| A_v2 partial recall | ≥ 0.6 | 0.8889 / PASS | 0.7778 / PASS | 否 |
| A_v2 unsupported recall | ≥ 0.8 | 0.8000 / PASS | 0.8125 / PASS | 否 |
| A_v2 balanced accuracy | ≥ 0.85 | 0.7906 / FAIL | 0.8506 / PASS | 否 |
| A_v2 unclear rate | ≤ 0.1 | 0.0000 / PASS | 0.0000 / PASS | 否 |
| hardcase supported 比例 | > 20% 触发 | 41.9% / 触发 | 3.2% / 未触发 | 否 |
| N minority 下限 | ≥ 20 | 19 / 不满足 | 34 / 满足 | 否 |

## 6. A_v4 后验诊断说明

A_v4 为后验诊断判官（post-hoc diagnostic）：其三条证据-only 规则来自 v3.2 gold 审计发现，且在与触发规则相同的 60 条标签上评测，不是留出集上的独立判官，gate_eligible=false；即使其全部指标达标，也不进入门禁结论，不能替代 A_v2。下表中 A_v4 的数字仅供诊断参考。

- A_v4（proposed gold，仅诊断）：一致率 0.8667，κ 0.7957，specificity 0.9706，partial recall 0.7222，unsupported recall 0.8750，balanced 0.8529。
- `gate_eligible=false`，上述数字不参与第 5 节门禁结论。

## 7. 结论

- **当前 gold（已生效用户 gold）：`PROBE_ONLY`**。触发/未达标项：hardcase supported 13/31=41.9% > 20% 预注册上限；N minority 19 < 20 预注册下限；A_v2 指标未达标: balanced_accuracy=0.7906。
- **Proposed gold（待用户确认的敏感性基准）：`PROBE_ONLY`**。触发/未达标项：A_v2 指标未达标: supported_specificity=0.9118。

不是 PASS：proposed gold 变更需用户确认后才生效；确认后仍须在全新 packet 上复核。当前结论仅为候选判定，不构成已生效门禁。

## 8. 复跑命令

```powershell
& D:\Anaconda\python.exe docs/evaluation/p3c_heldout_v3/probe_v32/rescore_audit_v32.py
```
