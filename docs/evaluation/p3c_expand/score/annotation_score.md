# P3c 扩样评分（n=83，2026-11-19）

- **样本 n**：83（旧 35 条 `x2:` + 新增 48 条 `exp:`）
- **标注者类型**：human
- **门禁**：**SCREENING_ONLY**；**human_calibration**：False
- **consensus κ**（min(kappa.A,kappa.B)）：0.3211

## 头条表

| 判官 | profile | n | 分布 (S/P/U/Unc) | agreement | p_o | p_e | κ | PABAK | Wilson 95% |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| A V2 | strict-a-v2 | 83 | 78/4/1/0 | 78/83 (0.9398) | 0.9398 | 0.8964 | 0.4188 | 0.8795 | [0.8666, 0.9740] |
| B baseline | baseline | 83 | 81/0/1/1 | 79/83 (0.9518) | 0.9518 | 0.9290 | 0.3211 | 0.9036 | [0.8825, 0.9811] |

人标分布：supported 79 / partial 3 / unsupported 1 / unclear 0。

## 混淆矩阵（行=人标，列=判官）

### A V2

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 76 | 3 | 0 | 0 |
| partial | 2 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### B baseline

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 78 | 0 | 0 | 1 |
| partial | 3 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

## 分片结果

| 分片 | n | A agreement | A κ | A PABAK | B agreement | B κ | B PABAK |
|---|---:|---:|---:|---:|---:|---:|---:|
| 旧 35（x2:） | 35 | 33/35 (0.9429) | 0.4697 | 0.8857 | 33/35 (0.9429) | 0.0000 | 0.8857 |
| 新 48（exp:） | 48 | 45/48 (0.9375) | 0.3766 | 0.8750 | 46/48 (0.9583) | 0.4866 | 0.9167 |
| report_mode=ledger | 44 | 42/44 (0.9545) | 0.4884 | 0.9091 | 43/44 (0.9773) | 0.6589 | 0.9545 |
| report_mode=offline | 4 | 3/4 (0.7500) | 0.0000 | 0.5000 | 3/4 (0.7500) | 0.0000 | 0.5000 |
| report_mode=llm | 35 | 33/35 (0.9429) | 0.4697 | 0.8857 | 33/35 (0.9429) | 0.0000 | 0.8857 |

### 人标 partial/unsupported 子集（4 条）

- A 抓对：2/4；B 抓对：1/4

| claim_id | 人标 | A | B | A 对 | B 对 | mode |
|---|---|---|---|---|---|---|
| exp:ledger:aioir_003:10 | unsupported | unsupported | unsupported | ✓ | ✓ | ledger |
| exp:offline:aioir_001:03 | partial | supported | supported | ✗ | ✗ | offline |
| x2:report:aioir_003:04 | partial | supported | supported | ✗ | ✗ | llm |
| x2:report:aioir_005:01 | partial | partial | supported | ✓ | ✗ | llm |

### 判官非 supported 预测逐条核对

- A 预测 partial 4 条（1 条与人标一致）、unsupported 1 条（1 条一致）；
- B 预测非 supported 2 条（unsupported/unclear），其中 1 条与人标一致。

## 失败 case 清单（A/B 分歧并集）

| claim_id | 分片 | mode | 人标 | A | B | 关键 reason 摘录 | 错在哪一类 |
|---|---|---|---|---|---|---|---|
| exp:ledger:aioir_002:11 | new48 | ledger | supported | partial | — | A: entity=match; quantity=match(24.75 dB); qualifier=missing(reducing diffusion steps); comparison=n/a -> partial | over-flagged a qualifier/footnote as partial |
| exp:ledger:aioir_004:03 | new48 | ledger | supported | partial | — | A: entity=match; quantity=match(3.27/0.69 dB); qualifier=mismatch([100] results incorrect per footnote); comparison=match - | over-flagged a qualifier/footnote as partial |
| exp:ledger:aioir_004:09 | new48 | ledger | supported | — | unclear | B: Evidence is a table plus truncated fragment, not a complete assertion to verify. | treated a readable fragment as unclear |
| exp:offline:aioir_001:03 | new48 | offline | partial | supported | supported | A: entity=match(SASFormer); quantity=match(0.22/0.36/1.01 dB, 3/5/11-deg); qualifier=match; comparison=match(MoCE-IR) -> su；B: Evidence gives the same PSNR gain | missed a dropped qualifier/scope and overcalled supported |
| x2:report:aioir_003:04 | old35 | llm | partial | supported | supported | A: entity=match(SASFormer); quantity=match(0.22/0.36/1.01 dB); qualifier=match(3-,5-,11-degradation sets); comparison=match；B: Evidence directly reports average | missed a dropped qualifier/scope and overcalled supported |
| x2:report:aioir_004:03 | old35 | llm | supported | partial | — | A: entity=match; quantity=match(3.27/0.69 dB); qualifier=mismatch(footnote: [100] results incorrect, valid only for one cla | over-flagged a qualifier/footnote as partial |
| x2:report:aioir_005:01 | old35 | llm | partial | — | supported | B: Evidence says this costs slightly degraded performance, with PSNR dropping to 24.75 dB. | missed a dropped qualifier/scope and overcalled supported |

### 重点裁定条目核对

| claim_id | 人标 | A | B | 说明 |
|---|---|---|---|---|
| x2:report:aioir_004:03 | supported | partial | supported | 人标明确忽略脚注；A 仍按 [100] 脚注判 partial，B 与人标一致 |
| x2:report:aioir_005:01 | partial | partial | supported | A 抓对 qualifier missing（扩散步数设定）；B 漏判为 supported |
| x2:report:aioir_003:04 | partial | supported | supported | 两位判官均漏判 “trade-off” 限定语，overcall supported |
| x2:report:aioir_004:06 | supported | supported | supported | 三方一致 supported |
| exp:ledger:aioir_003:10 | unsupported | unsupported | unsupported | 三方一致 unsupported（实体/主题不匹配） |

## 与冻结 35 条的对比

| 对照 | 人标口径 | A agreement / κ | B agreement / κ |
|---|---|---|---|
| 冻结 A strict-v2 / B baseline | 旧人标（33 supported / 2 partial） | 35/35 / 1.0000 | 34/35 / 0.6535 |
| 扩样 A / B 重判 | 新人标（33 supported / 2 partial；004:03 改 supported，003:04 改 partial） | 33/35 / 0.4697 | 33/35 / 0.0000 |
| 冻结 A / B 预测 | 新人标 | 33/35 / 0.4697 | 34/35 / 0.6535 |

- 冻结 35 条上 A V2 的 κ=1.0 是在 33/2 的偏斜分布、且两条 partial 与判官判定重合时得到的；
  扩样到 83 条后 A κ=0.4188、B κ=0.3211，共识 κ=0.3211，未过 0.60 门禁。
- 3 条人标 partial 中 A 只抓对 1 条（005:01），B 抓对 0 条；1 条 unsupported 两位判官均抓对。
- 这一下降是泛化边界在更杂样本上的暴露，不是标签错误；本阶段未回改人标、未改 prompt、未重跑 API 抬分。
- **结论**：不能再把冻结 35 条的 κ=1.0 当作泛化证据；当前证据仅支持 SCREENING_ONLY 筛查定位。

## 成本

| 判官 | calls | prompt tokens | completion tokens | total tokens | wall s | retries | errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| A (strict-a-v2) | 7 | 32417 | 17609 | 50026 | 79.667 | 0 | 0 |
| B (baseline) | 7 | 22883 | 16582 | 39465 | 106.0 | 0 | 0 |
| 合计 | 14 | 55300 | 34191 | 89491 | 185.667 | 0 | 0 |

## 局限

- n=83，非 supported 仅 4 条（3 partial + 1 unsupported），κ 对单条翻转高度敏感；少数类估计不稳定。
- Wilson 95% 区间只对原始 agreement 有效，不适用于 κ 或 PABAK。
- offline 分片仅 4 条，κ 在该分片不具解释力；llm 分片即旧 35 条。
- 判官模型同一为 deepseek-flash，温度 0；本评分不评估跨模型稳定性。
