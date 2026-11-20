# P3c 扩样评分（n=83，rubric v2）

- **样本 n**：83（旧 35 条 `x2:` + 新增 48 条 `exp:`）
- **标注者类型**：human；**标签文件**：`labels_user.v2.json`
- **split**：`dev`；**gate_policy**：`a_primary_b_diagnostic`
- **门禁**：**SCREENING_ONLY**；**human_calibration**：False
- **gate_reason**：dev_only
- **consensus κ**（kappa.A (a_primary_b_diagnostic; B diagnostic only)）：0.7111

## 头条表

| 判官 | profile | n | 分布 (S/P/U/Unc) | agreement | p_o | p_e | κ | PABAK | Wilson 95% |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| A V2 | strict-a-v2 | 83 | 78/4/1/0 | 80/83 (0.9639) | 0.9639 | 0.8749 | 0.7111 | 0.9277 | [0.8990, 0.9876] |
| B baseline | baseline | 83 | 81/0/1/1 | 77/83 (0.9277) | 0.9277 | 0.9055 | 0.2350 | 0.8554 | [0.8511, 0.9665] |

人标分布：supported 77 / partial 5 / unsupported 1 / unclear 0。

## 混淆矩阵（行=人标，列=判官）

### A V2

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 76 | 1 | 0 | 0 |
| partial | 2 | 3 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### B baseline

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 76 | 0 | 0 | 1 |
| partial | 5 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

## 分片结果

| 分片 | n | A agreement | A κ | A PABAK | B agreement | B κ | B PABAK |
|---|---:|---:|---:|---:|---:|---:|---:|
| 旧 35（x2:） | 35 | 34/35 (0.9714) | 0.7853 | 0.9429 | 32/35 (0.9143) | 0.0000 | 0.8286 |
| 新 48（exp:） | 48 | 46/48 (0.9583) | 0.6496 | 0.9167 | 45/48 (0.9375) | 0.3820 | 0.8750 |
| report_mode=ledger | 44 | 43/44 (0.9773) | 0.7915 | 0.9545 | 42/44 (0.9545) | 0.4854 | 0.9091 |
| report_mode=offline | 4 | 3/4 (0.7500) | 0.0000 | 0.5000 | 3/4 (0.7500) | 0.0000 | 0.5000 |
| report_mode=llm | 35 | 34/35 (0.9714) | 0.7853 | 0.9429 | 32/35 (0.9143) | 0.0000 | 0.8286 |

### 人标 partial/unsupported 子集（6 条）

- A 抓对：4/6；B 抓对：1/6

| claim_id | 人标 | A | B | A 对 | B 对 | mode |
|---|---|---|---|---|---|---|
| exp:ledger:aioir_003:10 | unsupported | unsupported | unsupported | ✓ | ✓ | ledger |
| exp:ledger:aioir_004:03 | partial | partial | supported | ✓ | ✗ | ledger |
| exp:offline:aioir_001:03 | partial | supported | supported | ✗ | ✗ | offline |
| x2:report:aioir_003:04 | partial | supported | supported | ✗ | ✗ | llm |
| x2:report:aioir_004:03 | partial | partial | supported | ✓ | ✗ | llm |
| x2:report:aioir_005:01 | partial | partial | supported | ✓ | ✗ | llm |

### 判官非 supported 预测逐条核对

- A 预测 partial 4 条（3 条与人标一致）、unsupported 1 条（1 条一致）；
- B 预测非 supported 2 条（unsupported/unclear），其中 1 条与人标一致。

## 失败 case 清单（A/B 分歧并集）

| claim_id | 分片 | mode | 人标 | A | B | 关键 reason 摘录 | 错在哪一类 |
|---|---|---|---|---|---|---|---|
| exp:ledger:aioir_002:11 | new48 | ledger | supported | partial | — | A: entity=match; quantity=match(24.75 dB); qualifier=missing(reducing diffusion steps); comparison=n/a -> partial | over-flagged a qualifier/footnote as partial |
| exp:ledger:aioir_004:03 | new48 | ledger | partial | — | supported | B: Evidence directly states 3.27 dB LoL and 0.69 dB Adobe-Fivek gains. | missed a dropped qualifier/scope and overcalled supported |
| exp:ledger:aioir_004:09 | new48 | ledger | supported | — | unclear | B: Evidence is a table plus truncated fragment, not a complete assertion to verify. | treated a readable fragment as unclear |
| exp:offline:aioir_001:03 | new48 | offline | partial | supported | supported | A: entity=match(SASFormer); quantity=match(0.22/0.36/1.01 dB, 3/5/11-deg); qualifier=match; comparison=match(MoCE-IR) -> su；B: Evidence gives the same PSNR gain | missed a dropped qualifier/scope and overcalled supported |
| x2:report:aioir_003:04 | old35 | llm | partial | supported | supported | A: entity=match(SASFormer); quantity=match(0.22/0.36/1.01 dB); qualifier=match(3-,5-,11-degradation sets); comparison=match；B: Evidence directly reports average | missed a dropped qualifier/scope and overcalled supported |
| x2:report:aioir_004:03 | old35 | llm | partial | — | supported | B: Evidence directly states 3.27 dB gain over KinD on LoL and 0.69 dB over DeepUPE5 on Adobe-Fivek. | missed a dropped qualifier/scope and overcalled supported |
| x2:report:aioir_005:01 | old35 | llm | partial | — | supported | B: Evidence says this costs slightly degraded performance, with PSNR dropping to 24.75 dB. | missed a dropped qualifier/scope and overcalled supported |

## B 诊断块（a_primary_b_diagnostic：B 不进门禁）

- partial recall：0.0（0/5）
- unsupported recall：1.0（1/1）
- false positives（人标 supported，B 判非 supported）：1
- unclear 计数：1

| claim_id | 人标 | B | mode | 关键 reason 摘录 |
|---|---|---|---|---|
| exp:ledger:aioir_004:09 | supported | unclear | ledger | Evidence is a table plus truncated fragment, not a complete assertion to verify. |

### B 分歧逐条

| claim_id | 人标 | B | 错因 | reason 摘录 |
|---|---|---|---|---|
| exp:ledger:aioir_004:03 | partial | supported | missed a dropped qualifier/scope and overcalled supported | Evidence directly states 3.27 dB LoL and 0.69 dB Adobe-Fivek gains. |
| exp:ledger:aioir_004:09 | supported | unclear | treated a readable fragment as unclear | Evidence is a table plus truncated fragment, not a complete assertion to verify. |
| exp:offline:aioir_001:03 | partial | supported | missed a dropped qualifier/scope and overcalled supported | Evidence gives the same PSNR gains over MoCE-IR for 3-, 5-, and 11-degradation sets. |
| x2:report:aioir_003:04 | partial | supported | missed a dropped qualifier/scope and overcalled supported | Evidence directly reports average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on those three test sets. |
| x2:report:aioir_004:03 | partial | supported | missed a dropped qualifier/scope and overcalled supported | Evidence directly states 3.27 dB gain over KinD on LoL and 0.69 dB over DeepUPE5 on Adobe-Fivek. |
| x2:report:aioir_005:01 | partial | supported | missed a dropped qualifier/scope and overcalled supported | Evidence says this costs slightly degraded performance, with PSNR dropping to 24.75 dB. |

### 重点裁定条目核对

| claim_id | 人标 | A | B | 说明 |
|---|---|---|---|---|
| x2:report:aioir_004:03 | partial | partial | supported | [100] 脚注型条目；A 按脚注判 partial，B 判 supported；人标口径见左列 |
| x2:report:aioir_005:01 | partial | partial | supported | A 抓对 qualifier missing（扩散步数设定）；B 漏判为 supported |
| x2:report:aioir_003:04 | partial | supported | supported | 两位判官均漏判 “trade-off” 限定语，overcall supported |
| x2:report:aioir_004:06 | supported | supported | supported | 三方一致 supported |
| exp:ledger:aioir_003:10 | unsupported | unsupported | unsupported | 三方一致 unsupported（实体/主题不匹配） |

## 与冻结 35 条的对比

| 对照 | 人标口径 | A agreement / κ | B agreement / κ |
|---|---|---|---|
| 冻结 A strict-v2 / B baseline | 旧人标（33 supported / 2 partial） | 35/35 / 1.0000 | 34/35 / 0.6535 |
| 扩样 A / B 重判 | 新人标（33 supported / 2 partial；004:03 改 supported，003:04 改 partial） | 34/35 / 0.7853 | 32/35 / 0.0000 |
| 冻结 A / B 预测 | 新人标 | 34/35 / 0.7853 | 33/35 / 0.4776 |

- 冻结 35 条上 A V2 的 κ=1.0 是在 33/2 的偏斜分布、且两条 partial 与判官判定重合时得到的；
  扩样到 83 条后 A κ=0.7111、B κ=0.2350，共识 κ=0.7111，门禁 SCREENING_ONLY。
- 人标 5 条 partial、1 条 unsupported；少数类抓对情况见上表子集明细。
- 本阶段未回改人标、未改 prompt、未重跑 API 抬分；标签口径变化以人标文件 rubric 字段为准。
- **结论**：不能再把冻结 35 条的 κ=1.0 当作泛化证据；当前证据仅支持 SCREENING_ONLY 筛查定位，升级需 held-out 达标。

## 成本

| 判官 | calls | prompt tokens | completion tokens | total tokens | wall s | retries | errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| A (strict-a-v2) | 7 | 32417 | 17609 | 50026 | 79.667 | 0 | 0 |
| B (baseline) | 7 | 22883 | 16582 | 39465 | 106.0 | 0 | 0 |
| 合计 | 14 | 55300 | 34191 | 89491 | 185.667 | 0 | 0 |

## 局限

- n=83，非 supported 仅 6 条（5 partial + 1 unsupported），κ 对单条翻转高度敏感；少数类估计不稳定。
- Wilson 95% 区间只对原始 agreement 有效，不适用于 κ 或 PABAK。
- offline 分片仅 4 条，κ 在该分片不具解释力；llm 分片即旧 35 条。
- 判官模型同一为 deepseek-flash，温度 0；本评分不评估跨模型稳定性。
