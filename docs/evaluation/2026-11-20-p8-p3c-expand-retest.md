# P8 / P3c report-level 扩样复测收口（n=83，2026-11-20）

- **日期**：2026-11-20（Asia/Shanghai）
- **仓库**：`D:\ResearchOS`；本轮为 0 API 文档收口，未发起任何模型 / 网络调用、未改代码、未 `git add`、未 commit
- **口径范围**：report-level 判官对真人标签的一致性复测，样本 n=83（旧冻结 35 条复用 + 新增 48 条）；`citation-support-full/`（n=921）是另一轮评估，数字与结论本轮不动
- **权威产物目录**：`docs/evaluation/p3c_expand/`；冻结 35 条历史产物在 `docs/evaluation/report-support-full/`，本轮零改动
- **历史对照**：2026-11-19 n=35 收口记录见 `docs/evaluation/2026-11-19-p8-p3c-final.md`（其 §1–§8 历史数字原样保留，本文件只做状态覆盖与降级指引）

> **一句话结论**：n=83 复测把 P3c report-level 从 `MEASURED_CANDIDATE`（n=35、consensus 0.6535）**实质降级**为 `SCREENING_ONLY`（consensus 0.3211、`human_calibration=false`）；n=35 的 κA=1.0 是样本内刀刃结果，不可外推。当前证据仅支持把 report-level 判官用作筛查定位，不能升为主质量指标。

---

## 0. 断言分级约定

本文件所有结论按两级证据强度书写，不混用：

- **已证**：本地标签文件 / 评分 JSON / usage 计数 / 算式 / 混淆矩阵可直接复算（复现命令见 §8.3）；数值取自 `docs/evaluation/p3c_expand/score/annotation_score.json` 与 `score/slices.json`。
- **推断**：在已证数字之上做的归因与路径判断（如“判据漂移占一部分、泛化缺口占一部分”）；这类条目在正文中显式标注为推断，不与已证事实混写。

数字一律落到具体文件路径；`p_o` / `p_e` / κ 算式逐条列出，不用“大概 / 可能”替代数值。

---

## 1. 样本构成（已证）

### 1.1 来源与前缀

- **n=83**，按 `report_mode` 分三片：**ledger 44**（台账逐字桥接，`p8-closeout-p2`）、**llm 35**（冻结 35 条合成报告，`p8-closeout-p3`）、**offline 4**（离线合成，`p8-closeout-p3-offline`）。
- 按 claim_id 前缀分两组：**`x2:` 35 条**（复用冻结 35 条原文，仅复用原文、不复用旧标签）与 **`exp:` 48 条**（本轮新增扩样）。
- 人标分布（`labels_user.json`，`annotator_kind=human`）：**79 supported / 3 partial / 1 unsupported / 0 unclear**。
  - partial：`x2:report:aioir_005:01`、`x2:report:aioir_003:04`、`exp:offline:aioir_001:03`；
  - unsupported：`exp:ledger:aioir_003:10`。

### 1.2 四条裁定条目（已证，出处 `labels_user.json` 与 `score/slices.json` 的 `old35_label_basis`）

| claim_id | 旧人标（冻结 35 口径） | 新人标（n=83 口径） | 裁定说明 |
|---|---|---|---|
| `x2:report:aioir_004:03` | partial | **supported** | 忽略句后 `[100]` 脚注；脚注更正不构成对本 claim 的失效，按新标准判 supported |
| `x2:report:aioir_005:01` | partial | **partial** | 维持 partial：邻句承载 reducing diffusion steps 工作点限定语 |
| `x2:report:aioir_003:04` | supported | **partial** | trade-off 限定语此前被漏标，复核改 partial |
| `x2:report:aioir_004:06` | supported | **supported** | 三方一致 supported，复核维持 |

### 1.3 裁定后分布变化（已证）

- 旧 35 条在新人标下仍为 **33 supported / 2 partial**：`004:03` partial→supported、`003:04` supported→partial，一进一出净不变；两条 partial 变为 `005:01`、`003:04`。
- 新增 48 条 `exp:` 人标：**46 supported / 1 partial**（`exp:offline:aioir_001:03`）**/ 1 unsupported**（`exp:ledger:aioir_003:10`）。
- 合计：79 supported / 3 partial / 1 unsupported / 0 unclear。
- 与冻结 35 条旧人标（33 supported / 2 partial）相比，本轮人标没有回改任何判官预测来抬分；标签变化仅来自上述四条复核裁定。

---

## 2. 总体指标（n=83，已证）

### 2.1 头条表

| 判官 | profile | n | 分布 (S/P/U/Unc) | agreement | `p_o` | `p_e` | κ | PABAK | Wilson 95% CI |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| A V2 | `strict-a-v2` | 83 | 78 / 4 / 1 / 0 | 78/83 = 0.939759 | 0.939759 | 0.896357 | **0.4188**（0.418768） | 0.8795 | [0.8666, 0.9740] |
| B baseline | `baseline` | 83 | 81 / 0 / 1 / 1 | 79/83 = 0.951807 | 0.951807 | 0.929017 | **0.3211**（0.321063） | 0.9036 | [0.8825, 0.9811] |

- 判官模型均为 `deepseek-flash`、`temperature=0`；A 标签 `judge_A_labels.expand.json`，B 标签 `judge_B_labels.expand.json`。
- `consensus = min(κA, κB) = min(0.4188, 0.3211) = 0.3211`。

### 2.2 κ 算式（四标签口径，与 `scripts/score_p3c_expand.py` 同公式）

`p_o` = 逐条一致比例；`p_e = Σ_c (n_judge(c) · n_human(c)) / n²`；`κ = (p_o − p_e)/(1 − p_e)`；`PABAK = 2·p_o − 1`。

- **A V2**：`p_o = 78/83 = 0.939759`；`p_e = (79·78 + 3·4 + 1·1) / 83² = (6162 + 12 + 1)/6889 = 6175/6889 = 0.896357`；`κ = (0.939759 − 0.896357)/(1 − 0.896357) = 0.043402/0.103643 = 0.418768 ≈ 0.4188`；PABAK `2·0.939759 − 1 = 0.879518 ≈ 0.8795`。
- **B baseline**：`p_o = 79/83 = 0.951807`；`p_e = (79·81 + 3·0 + 1·1 + 0·1)/6889 = (6399 + 0 + 1)/6889 = 6400/6889 = 0.929017`；`κ = (0.951807 − 0.929017)/(1 − 0.929017) = 0.022790/0.070983 = 0.321063 ≈ 0.3211`；PABAK `2·0.951807 − 1 = 0.903614 ≈ 0.9036`。

### 2.3 混淆矩阵（行 = 人标，列 = 判官；已证，出处 `score/annotation_score.json`）

**A V2**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 76 | 3 | 0 | 0 |
| partial | 2 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**B baseline**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 78 | 0 | 0 | 1 |
| partial | 3 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### 2.4 Wilson 口径说明

- Wilson 95% CI 只对**原始 agreement** 有效，**不适用于 κ 或 PABAK**；上表区间为 agreement 的区间，不要读成 κ 的区间。
- n=83、非 supported 仅 4 条（3 partial + 1 unsupported），κ 对单条翻转高度敏感，少数类估计不稳定；offline 分片仅 4 条，其 κ 不具解释力（见 §3）。

---

## 3. 分片结果（已证，出处 `score/slices.json`）

### 3.1 分片表

| 分片 | n | A agreement | A κ | A PABAK | B agreement | B κ | B PABAK |
|---|---:|---:|---:|---:|---:|---:|---:|
| old35（`x2:`，llm） | 35 | 33/35 (0.9429) | 0.4697 | 0.8857 | 33/35 (0.9429) | 0.0000 | 0.8857 |
| new48（`exp:`） | 48 | 45/48 (0.9375) | 0.3766 | 0.8750 | 46/48 (0.9583) | 0.4866 | 0.9167 |
| ledger | 44 | 42/44 (0.9545) | 0.4884 | 0.9091 | 43/44 (0.9773) | 0.6589 | 0.9545 |
| offline | 4 | 3/4 (0.7500) | 0.0000 | 0.5000 | 3/4 (0.7500) | 0.0000 | 0.5000 |

- llm 分片即 old35（`x2:report:`），与上表 old35 同口径；ledger 44 = `exp:` ledger 全部条目。
- offline n=4，双侧 κ 退化（prevalence 单侧常数），`κ=0.0` 是 prevalence 诊断位，不代表判官在该分片“完全不一致”。
- ledger 分片 B κ=0.6589 是唯一接近 0.60 的分片，但该分片非 supported 仅 1 条（`003:10` unsupported），少数类覆盖不足，不能据此把 B 判为校准通过。

### 3.2 少数类 4 条明细（人标 partial / unsupported）

| claim_id | mode | 人标 | A | B | A 对 | B 对 |
|---|---|---|---|---|---|---|
| `exp:ledger:aioir_003:10` | ledger | unsupported | unsupported | unsupported | ✓ | ✓ |
| `x2:report:aioir_005:01` | llm | partial | partial | supported | ✓ | ✗ |
| `x2:report:aioir_003:04` | llm | partial | supported | supported | ✗ | ✗ |
| `exp:offline:aioir_001:03` | offline | partial | supported | supported | ✗ | ✗ |

- **A 抓对 2/4**：`005:01` partial ✓、`003:10` unsupported ✓；漏 `003:04`、`offline:001:03`。
- **B 抓对 1/4**：仅 `003:10` unsupported ✓；三条 partial 全部 overcall supported。
- 判官非 supported 预测核对：A 预测 partial 4 条（1 条与人标一致）、unsupported 1 条（1 条一致）；B 预测非 supported 2 条（unsupported / unclear 各 1），其中 1 条与人标一致。

---

## 4. 失败 case 清单（7 条，A/B 分歧并集；已证）

错因归类沿用评分 JSON 的 `error_class`，归因方向不改写；reason 摘录为判官落盘 reason 的节选。

| # | claim_id | mode | 人标 | A | B | 错因（归因） |
|---:|---|---|---|---|---|---|
| 1 | `x2:report:aioir_004:03` | llm | supported | partial | supported | A 按 `[100]` 脚注过度标记为 partial（over-flagged a qualifier/footnote as partial）；人标明确忽略该脚注，B 与人标一致 |
| 2 | `exp:ledger:aioir_004:03` | ledger | supported | partial | supported | 同一脚注型过度标记：A 把 `[100] results incorrect per footnote` 判为 qualifier mismatch，人标 supported |
| 3 | `x2:report:aioir_005:01` | llm | partial | partial | supported | B 漏判 reducing diffusion steps 限定语（missed a dropped qualifier/scope and overcalled supported）；A 抓对 |
| 4 | `x2:report:aioir_003:04` | llm | partial | supported | supported | 双方把 trade-off 限定语当 background，overcall supported（missed a dropped qualifier/scope and overcalled supported） |
| 5 | `exp:offline:aioir_001:03` | offline | partial | supported | supported | 同 trade-off / scope 限定语漏判，双方 overcall supported |
| 6 | `exp:ledger:aioir_002:11` | ledger | supported | partial | supported | A 过度标记扩散步数限定语（qualifier=missing(reducing diffusion steps)），人标 supported；B 与人标一致 |
| 7 | `exp:ledger:aioir_004:09` | ledger | supported | supported | unclear | B 把表格 + 截断残片判为 unclear（treated a readable fragment as unclear）；A 与人标一致 |

- A 侧失败 5 条：3 条脚注 / 限定语过度标记（#1、#2、#6），2 条限定语漏判 overcall supported（#4、#5）。
- B 侧失败 4 条：3 条限定语漏判 overcall supported（#3、#4、#5），1 条可读残片判 unclear（#7）。
- #4、#5 为 A/B 共同失败；#1、#2、#6 仅 A 错；#3、#7 仅 B 错。

---

## 5. 判据漂移 vs 泛化缺口

### 5.1 已证事实：同一 35 条、两种人标口径下的 κ 对照

出处 `score/slices.json` → `old35_label_basis`；冻结 35 条 packet 的旧评分见 `docs/evaluation/report-support-full/p3c/strict_v2_score/annotation_score.json`（历史记录，本轮未改）。

| 对照 | 人标口径 | A agreement / κ | B agreement / κ |
|---|---|---:|---:|
| 冻结 A V2 / B baseline | 旧人标（33 supported / 2 partial；`004:03=partial`） | 35/35 / **1.0000** | 34/35 / 0.6535 |
| 扩样 A / B 重判 | 新人标（`004:03` 改 supported、`003:04` 改 partial） | 33/35 / **0.4697** | 33/35 / **0.0000** |
| 冻结 A / B 预测 | 新人标 | 33/35 / 0.4697 | 34/35 / 0.6535 |

- **已证**：同样这 35 条，用旧人标评分时 A V2 是 35/35、κ=1.0000；换成新人标（`004:03` 由 partial 改 supported）后，同 35 条立即变 33/35、κ=0.4697。判官预测未变，变化的是人标判据。
- **已证**：冻结 B 预测在新人标下仍为 34/35、κ=0.6535（B 漏的是 `005:01`）；扩样轮 B 重判同 35 条为 33/35、κ=0.0000（B 两条 partial 全漏，单侧全 supported 退化）。

### 5.2 判据漂移成分（已证 + 推断）

- **已证**：`004:03` 在旧标准下被标 partial（句后 `[100]` 脚注称结果有误），A V2 的脚注规则按旧标准**正确**抓到 partial；新标准裁定该条**忽略脚注**、判 supported，A 同一条仍按脚注判 partial，按新标准**错误**。
- **推断**：A 的脚注条款是从旧标准下的 `004:03` 型失败条目反推的事后规则；新标准把脚注失效情形收窄后，这条规则在 `004:03`、`exp:ledger:004:03`、`002:11` 上表现为过度标记。κ 掉落中有一部分来自**判据口径更新**，而不是判官能力回退。

### 5.3 真实泛化缺口（已证 + 推断）

- **已证**：trade-off / 限定语类条目在两套人标口径下都被判官漏判：`003:04`、`offline:001:03` 两条 partial，A/B 均 overcall supported；`005:01` B 漏判。这类条目的人标在复核前后都指向 partial，标签没有翻转。
- **推断**：trade-off 类限定语方向不稳是判官在更杂样本上暴露的**真实泛化缺口**——判官倾向于把“邻句承载的工作点 / 条件权衡”读成 background，只看主句实体与数字是否命中。这部分缺口不能用“标签漂移”解释。
- **拆分结论（推断）**：n=35 → n=83 的 κ 下降是**判据漂移与泛化缺口叠加**的结果：脚注型分歧随新标准消解 / 反转，限定语型分歧在新样本上持续复现；两者不可混为一谈。

---

## 6. 门禁与结论

### 6.1 门禁判定（已证）

冻结门禁规则（`scripts/score_annotator_labels.py` / `scripts/score_p3c_expand.py` 同口径）：`annotator_kind=="human"` 且 `n≥30` 且 κA / κB 均非 null 且 `min(κA,κB)≥0.60` → `MEASURED_CANDIDATE`；否则 `SCREENING_ONLY`。

- 实测：`annotator_kind="human"`、`n=83`、双侧 κ 均定义；`consensus = min(0.4188, 0.3211) = 0.3211 < 0.60`。
- **gate = `SCREENING_ONLY`**；**`human_calibration = false`**。出处 `docs/evaluation/p3c_expand/score/annotation_score.json`（`consensus_kappa=0.3211`、`gate=SCREENING_ONLY`、`human_calibration=false`）。

### 6.2 结论指向

- **不支持**把冻结 35 条的 A V2 κ=1.0 当泛化证据：那是 33/2 偏斜分布、且两条 partial 与判官判定重合时的样本内刀刃结果；同一批预测换到新人标即掉到 κ=0.4697，扩到 83 条后 κA=0.4188、κB=0.3211。
- **没有**通过改 prompt、回改人标或重跑 API 抬分：本轮 0 API；人标四条裁定是复核结论，判官预测与标签文件均未为抬分而回填；冻结 35 条产物（`report-support-full/`）字节不变。
- report-level 判官当前只能作**筛查定位**线索；`MEASURED_CANDIDATE` 是 n=35 时期的**历史状态**，当前权威口径以本文件为准。
- **P8 整体仍 `PARTIAL`**：本降级只作用于 report-level `report_citation_support`；citation-level n=921 仍是 SCREENING ONLY（50 条互盲校准 κ=0.3025 < 0.60），`contradiction_recall` 仍 NOT_ESTIMABLE，主指标 `unsupported_claim_rate` 主口径 0/110 不变。

---

## 7. 下一步的正确路径

> **口径更新（2026-11-20）**：本节原始五条为 **D1=supported 历史口径**下的下一步建议，已被同日重校准计划取代；当前有效方向为 **D1=partial / G1（A 主判官、B 仅诊断）/ Path A（新报告扩到 150–200）**。计划见 `docs/superpowers/plans/2026-11-20-p3c-recalibration-v2.md`，标注口径见 `docs/evaluation/p3c_expand/annotation_spec_v2.md`。本节其余数字与结论均为 v1 历史口径，原样保留，未作改写。

### 7.1 当前有效方向（D1=partial / G1 / Path A）

1. **D1 口径冻结**：脚注 / 更正 / 撤回使被引数字失效 → `partial`；`x2:report:aioir_004:03`、`exp:ledger:aioir_004:03` 由 supported 改 partial，v2 人标分布 77 supported / 5 partial / 1 unsupported。n=83 仅为 dev 敏感性样本，**不能据此恢复 `MEASURED_CANDIDATE`**；当前 gate 仍 `SCREENING_ONLY`，最终 gate 等 held-out 150–200 复评。
2. **G1 门禁**：A 为主判官进入门禁（consensus=κA，human_calibration 只看 A）；B 仅输出诊断量（partial/unsupported recall、false positives、unclear 分布），不参与聚合；legacy `min(κA,κB)` 口径保留可复算历史。
3. **Path A 扩样**：新跑 N 篇报告生成新的合成 / 台账句子，held-out 目标 150–200 条，与 dev 83 条不同源、物理隔离；少数类（partial+unsupported）≥30 条后再评 κ。
4. **W2 A v3 限定语修复（dev 离线验证）**：针对 `x2:report:aioir_003:04`、`exp:offline:aioir_001:03`（trade-off 漏判）与 `exp:ledger:aioir_002:11`（条件误杀）修订规则；dev 上其余 80 条标签不变，不新增 supported→partial 误杀；不在 dev 上按 83 条逐条过拟合。
5. **W3 held-out 复评门槛**：n≥150、少数类≥30、κA≥0.60 且 agreement Wilson 下界≥0.50、双人标注 κ≥0.60，才可升 `MEASURED_CANDIDATE`；详见计划 §3.3。

### 7.2 历史口径下一步建议（D1=supported，已废止，原文保留）

以下五条写于 D1=supported 口径下，仅作历史轨迹留档；其前提（`004:03` 判 supported、`min` 聚合门禁、非 supported 4 条）已被 §7.1 取代。

1. **扩样到 150–200 条**：当前 n=83 已穷尽本地三个报告目录的可解析记录（155 条原始记录去重后 83 条唯一句）；要继续扩样本，需要先新跑 N 篇报告生成新的合成 / 台账句子，**这一步需要 API**，属下一阶段。
2. **partial / unsupported 过采样到 ≥30 条**：当前非 supported 仅 4 条（3 partial + 1 unsupported），κ 对单条翻转高度敏感；下一轮标注应定向纳入脚注失效、trade-off 限定语、表格残片、跨源错证据等边界类型，把少数类样本量提到 ≥30 条后再评 κ。
3. **本轮不做 prompt 微调**：在少数类样本不足、判据口径刚更新的情况下继续按失败条目反推规则，会重蹈“按 2 条 partial 过拟合”的覆辙（见 2026-11-19 final §4.4）；prompt 档位调整排在扩样与二次标注之后，且需预注册判据。
4. **补样本需新跑报告**：新增 claim 必须来自新一轮真实 / 离线报告合成；复用旧句、重复计同一句不增加样本独立性。新样本落档后需用冻结评分脚本重跑 A/B 对人标评分，再按门禁规则重判 gate。
5. **跨模型稳定性未测**：本轮双侧判官同为 `deepseek-flash`、温度 0；换模型 / 换 prompt 即另一份数据，不能与本轮 κ 直接比较。

---

## 8. 成本、产物清单与复现命令

### 8.1 成本表（已证，出处 `cost_A.json` / `cost_B.json` / `score/annotation_score.json`）

| 判官 | profile | calls | prompt tokens | completion tokens | total tokens | wall s | retries | errors |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A V2 | `strict-a-v2` | 7 | 32,417 | 17,609 | 50,026 | 79.667 | 0 | 0 |
| B baseline | `baseline` | 7 | 22,883 | 16,582 | 39,465 | 106.0 | 0 | 0 |
| **合计** | — | **14** | **55,300** | **34,191** | **89,491** | 185.667 | **0** | **0** |

- 模型：`deepseek-flash`；A 7 组（n=12/12/12/12/12/12/11），B 7 组（同分组）；0 重试、0 错误、exit=0、stderr 为空。
- USD 未配价目表，`cost_usd` 仍为 NOT_APPLICABLE，本表只报 token 与耗时。

### 8.2 产物清单（相对 `D:\ResearchOS\`，本轮零改动历史冻结产物）

| 文件 | 用途 |
|---|---|
| `docs/evaluation/p3c_expand/labels_user.json` | 人标 83 条（79/3/1/0，`annotator_kind=human`） |
| `docs/evaluation/p3c_expand/judge_A_labels.expand.json` | A V2 判官标签 + reasons（83 条，78/4/1/0） |
| `docs/evaluation/p3c_expand/judge_A_expand_raw.jsonl` | A 原始调用记录（profile 哈希、usage、response） |
| `docs/evaluation/p3c_expand/judge_B_labels.expand.json` | B baseline 判官标签 + reasons（83 条，81/0/1/1） |
| `docs/evaluation/p3c_expand/judge_B_expand_raw.jsonl` | B 原始调用记录 |
| `docs/evaluation/p3c_expand/cost_A.json` / `cost_B.json` | 分判官 token 用量、耗时、重试与错误记录 |
| `docs/evaluation/p3c_expand/score/annotation_score.json` | 总体评分：agreement / κ / PABAK / Wilson / 混淆矩阵 / 分歧清单 / 预检 / 成本 |
| `docs/evaluation/p3c_expand/score/slices.json` | 分片指标 + 少数类子集 + 旧 35 三口径对照 |
| `docs/evaluation/p3c_expand/score/annotation_score.md` | 可读评分报告 |
| `docs/evaluation/p3c_expand/packet.json` / `annotation_sheet.csv` / `inventory.json` / `selection_manifest.json` / `contrast_subset.json` / `leak_scan.json` | 建包、盘点、防泄漏与对照子集（诊断用，不进主样本） |

### 8.3 复现命令（PowerShell，仓库根 `D:\ResearchOS`；只读本地标签，不联网、0 API）

```powershell
Set-Location D:\ResearchOS

# 1) 总体指标 / 混淆矩阵 / κ（只读本地标签文件）
python -c @"
import json
from collections import Counter
d = r'docs/evaluation/p3c_expand/'
H = json.load(open(d+'labels_user.json', encoding='utf-8'))['labels']
A = json.load(open(d+'judge_A_labels.expand.json', encoding='utf-8'))['labels']
B = json.load(open(d+'judge_B_labels.expand.json', encoding='utf-8'))['labels']
ids = list(H); n = len(ids)
for name, X in [('A', A), ('B', B)]:
    po = sum(X[i] == H[i] for i in ids) / n
    pe = sum(Counter(X.values())[c] * Counter(H.values())[c] for c in set(X.values())) / n**2
    k = (po - pe) / (1 - pe) if pe < 1 else float('nan')
    print(name, 'n=%d po=%.6f pe=%.6f kappa=%.6f pabak=%.4f' % (n, po, pe, k, 2*po-1))
"@

# 2) 分片与旧 35 三口径对照（直接读已落盘评分）
python -c @"
import json
s = json.load(open(r'docs/evaluation/p3c_expand/score/slices.json', encoding='utf-8'))
for k, v in s['by_prefix'].items():
    print(k, 'n=%d' % v['n'], 'A kappa=%.4f' % v['A']['kappa'], 'B kappa=%.4f' % v['B']['kappa'])
"@

# 3) 门禁字段核对
python -c @"
import json
sc = json.load(open(r'docs/evaluation/p3c_expand/score/annotation_score.json', encoding='utf-8'))
print('gate=', sc['gate'], 'human_calibration=', sc['human_calibration'],
      'consensus=', sc['consensus_kappa'], 'n=', sc['n'])
"@
```

### 8.4 未做事项（硬边界）

- 0 API：未发起任何模型 / 网络调用；未读 key、未设 key 环境变量。
- 未 `git add`、未 commit（提交由用户统一执行）。
- 未改 labels / packet / 脚本 / 冻结产物；`docs/evaluation/report-support-full/` 零改动；未回填旧评分 JSON。
- 本文件不重算历史 n=35 数字；旧值一律按 2026-11-19 final 文档口径引用为历史对照。

---

## 9. 关联文档

- 历史收口（n=35，历史状态 `MEASURED_CANDIDATE`）：`docs/evaluation/2026-11-19-p8-p3c-final.md`。
- 首轮验收与第二轮复核：`docs/evaluation/2026-11-19-p8-p3c-acceptance.md`、`docs/evaluation/2026-11-19-p8-p3c-review-decisions.md`。
- 判官机制：`docs/evaluation/2026-11-19-p8-judge-a-mechanism.md`、`docs/evaluation/2026-11-19-p8-judge-b-mechanism.md`。
- 扩样包说明与缺口：`docs/evaluation/p3c_expand/README.md`。
- citation-level（n=921，另一口径，本轮不动）：`docs/evaluation/citation-support-full/citation_support_full.md`、`docs/evaluation/2026-11-18-p8-citation-calibration.md`。
