# P3c 重校准计划 v2：D1=partial、G1 A 主判官、Path A 扩样（离线冻结，0 API）

- **日期**：2026-11-20（Asia/Shanghai）
- **仓库**：`D:\ResearchOS`；HEAD `2aa6dca`；工作树干净
- **状态**：**PLANNED**；W0 为离线口径冻结，本轮 0 API、不跑 prompt/API、不生成新报告、不 commit
- **2026-11-21 执行更新（0 API）**：W2 **STOPPED**；W3 实际只跑 101 条（5 篇新 OA，`PROBE_ONLY / NOT_A_GATE`，未达 n≥150 / minority≥30）；随后确定性 verbatim 短路（`src/research_os/reporting/verbatim_identity.py`）使 A V2/A v3 在 101 条上均 **101/101**、B **100/101**；dev 83 上 A v3 **83/83**、A V2 **81/83**；gate 仍 `SCREENING_ONLY`。详见 `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`。下一步 W3b 见 `docs/superpowers/plans/2026-11-21-p3c-w3b-non-verbatim.md`。
- **前置**：`docs/evaluation/2026-11-20-p8-p3c-expand-retest.md`（n=83 dev 收口，D1=supported 历史口径）、`docs/evaluation/p3c_expand/score/annotation_score.json`
- **配套规范**：`docs/evaluation/p3c_expand/annotation_spec_v2.md`（本计划 W0 同批产出的标注口径）
- **API/凭据**：W0–W1 全程 **0 API**；不读 `.env`、不读临时 key、不调用判官模型、不联网；W2 在 dev 上做离线口径复核，prompt 改动与 API 重跑排在 W3 之前并单独授权
- **commit**：验收前不 `git add`、不 commit；checkpoint 提交信息预设为 `feat(eval): freeze P3c rubric v2 (D1=partial) and A-primary gate; rescore n=83 dev`

---

## 0. 决策记录（D1 / D2 / D3）

### 0.1 D1：脚注 / 更正 / 撤回使被引数字失效 → `partial`

**裁定内容**：当 claim 引用的数字、比较或结论被同段脚注、注释、correction、retraction、erratum 明确声明有误（或仅对某一 claim 成立、其余比较失效）时，该条不得判 `supported`，记 **`partial`**；失效只波及部分被引比较时，按 partial 而非 unsupported。

**本轮具体落地**：以下两条在 v1 人标中为 `supported`，v2 改判 `partial`：

| claim_id | 被引比较 | 失效来源（`source_excerpt` 原句） | v1 标签 | v2 标签 |
|---|---|---|---|---|
| `x2:report:aioir_004:03` | MIRNet vs KinD 3.27 dB (LoL)；vs DeepUPE5 0.69 dB (Adobe-Fivek) | "Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors [link]." | supported | **partial** |
| `exp:ledger:aioir_004:03` | 同上（台账逐字条） | 同上脚注 [100] | supported | **partial** |

**推翻记录**：本裁定**推翻 2026-11-20 n=83 复测中把 `004:03` 两条判 `supported` 的复核结论**（见 retest 文档 §1.2 旧行"忽略句后 [100] 脚注；脚注更正不构成对本 claim 的失效"）。该旧裁定与 2026-11-19 冻结 35 时期的口径（`report:aioir_004:03=partial`）方向相反；v2 以"脚注使被引数字失效即 partial"为准，旧 supported 裁定废止。

**理由**：

1. 脚注不是出处指针，而是对被引数值本身的有效性声明；`[100] results incorrect` 直接否定了 0.69 dB 这一比较的有效性，claim 却把它作为有效结论印出。
2. 证据并未整体矛盾（3.27 dB vs KinD 一侧未被脚注否定，实体/主题仍匹配），因此不到 `unsupported`；"部分比较有效、部分失效"正是 `partial` 的定义区间。
3. v1 口径下 A V2 按脚注规则把两条标 partial、人标标 supported，被计入 A 的"过度标记"分歧；D1 生效后该分歧方向反转，A 的脚注规则在这两条上属于**正确抓取**而非误杀。

**代价**：

- 人标少数类由 3 条 partial 增至 5 条，dev 上 κ 对标签翻转更敏感；本裁定提高了脚注类条目的标注强度，要求标注时必须回读脚注与后句（见 spec v2 §5 证据窗口）。
- 旧 `labels_user.json`（79/3/1）**原样保留**作历史对照；v2 标签落到新文件 `labels_user.v2.json`，不覆盖旧文件。

### 0.2 D2：G1 门禁——A 主判官，B 仅诊断

**裁定内容**：门禁口径由 legacy `min(κA, κB)` 改为 **G1（`a_primary_b_diagnostic`）**：

- **consensus = κA**；`human_calibration` 只看 A 与人标的一致性；
- B 不再进入门禁聚合，仅输出诊断量：partial/unsupported recall、false positives、unclear 分布与逐条分歧；
- legacy `min` 口径保留在 scorer 中可复算历史，两条 policy 都必须能跑、都有测试覆盖。

**理由**：

1. n=83 dev 上 B 基线把三条 partial 全部 overcall 为 supported、另把一条可读残片判 unclear；B 与 A 的盲点不同质，用 `min` 聚合会让弱侧的结构性漏判单独压低门禁（v1 consensus 0.3211 = κB），掩盖 A 侧真实水平。
2. A 是经过 profile 迭代的主判官（`strict-a-v2`，四要素结构化 reason），承担校准判定；B 是检索基线，定位为"第二意见 + 失效模式探测器"，其诊断值在于暴露 A 没看到的分歧，不在于给门禁兜底。
3. G1 是**聚合口径**变更，不是替 B 放宽标准；B 的诊断量仍逐条理出，供 W2/W3 定位失效模式。

**代价**：

- 门禁不再有弱侧保护：A 单独过线即触发 `MEASURED_CANDIDATE`，因此 W3 必须配套 held-out 样本量、少数类覆盖与双人标注一致性门槛（见 §3.3）。
- 历史文档中 `consensus = min(κA, κB) = 0.3211` 的数字保留为 legacy 口径记录，不得改写；新报告同时并列两种口径。

### 0.3 D3：Path A——新报告扩到 150–200 条 held-out

**裁定内容**：样本扩充走 **Path A**：新跑 N 篇真实/离线报告，生成新的合成报告句与台账句，纳入 held-out 标注池，目标 **150–200 条**；不重复计入本地三个目录已穷尽的 83 条旧句。

**理由**：

1. 本地三个报告目录的可解析记录已穷尽（155 条原始记录去重后 83 条唯一句，见 `inventory.json`）；继续在旧句上换标签/换判官不增加样本独立性。
2. n=83 非 supported 仅 4–5 条，κ 对单条翻转高度敏感；少数类样本不足时，任何 κ 都不能作为校准结论。
3. Path A 的新句子来自新一轮报告合成，与 dev 83 条不同源，可充当真正的 held-out；Path B（在旧句上继续过采样边界类型）只作为补充采样手段，不替代新报告。

**代价**：

- 新报告生成本身需要 API（报告合成 + 判官双跑），成本与排期在 W3 单独估算；W0–W2 不提前调用。
- held-out 必须与 dev 83 条物理隔离：标注包、标签文件、评分目录分开，禁止把 dev 分歧条目写进 held-out prompt 作 few-shot。

### 0.4 决策汇总

| # | 决策 | 结果 | 影响面 |
|---|---|---|---|
| D1 | 脚注/更正/撤回使被引数字失效 | → `partial`；`004:03` 两条 v2 改 partial | 人标分布 79/3/1 → **77/5/1**；废止 2026-11-20 旧 supported 裁定 |
| D2 | 门禁结构 | **G1**：A 主判官进门禁，B 仅诊断；legacy `min` 保留可复算 | consensus = κA；B 输出 recall/FP/unclear 诊断 |
| D3 | 扩样路径 | **Path A**：新报告 150–200 条 held-out | W3 需 API；dev 83 条不进 held-out few-shot |

---

## 1. 为什么必须重来

### 1.1 n=83 只是 dev，不是最终 gate

- n=83 是当前本地语料能取出的最大开发集：44 ledger + 35 llm + 4 offline；其中 offline 仅 4 条，κ 在该分片退化，不具解释力。
- 非 supported 占比：v1 为 4/83（3 partial + 1 unsupported），v2 为 6/83（5 partial + 1 unsupported）；少数类样本量不足以支撑稳定的 κ 与混淆矩阵估计。
- 因此 n=83 上算出的任何 agreement / κ 都只是 **dev sensitivity（开发集敏感性）**，用于定位分歧类型与校准方向；**不能据此恢复 `MEASURED_CANDIDATE`，也不能据此宣布判官校准通过**。当前 gate 仍为 `SCREENING_ONLY`，最终 gate 等 held-out 150–200 复评。

### 1.2 判据漂移证据链（已证，出处 retest §5.1 与 `score/slices.json`）

同一批 35 条冻结 claim，判官预测未变，仅人标口径切换：

| 对照 | 人标口径 | A agreement / κ | B agreement / κ |
|---|---|---:|---:|
| 冻结 A V2 / B baseline | 旧人标（33 supported / 2 partial；`004:03=partial`） | 35/35 / **1.0000** | 34/35 / 0.6535 |
| 扩样 A / B 重判 | 新人标（`004:03` 改 supported、`003:04` 改 partial） | 33/35 / **0.4697** | 33/35 / **0.0000** |

- 同样 35 条、同一套判官预测，人标判据从旧口径换到 v1 新人标，A κ 从 1.0000 掉到 0.4697；这证明 n=35 时期的 κ=1.0 是 33/2 偏斜分布、两条 partial 与判官判定重合时的样本内刀刃结果，**包含判据口径耦合成分**，不可外推。
- v2（D1=partial）再次切换 `004:03` 两条方向：这是对判据本身的冻结，不是为抬分回改标签；冻结后 dev 重算数字见 §1.3，所有结论标注 n=83 dev。

### 1.3 dev 上的 D1 重算数字（敏感性参考，脚本复算为准）

用现有 A V2 / B baseline 的 83 条冻结标签，对 v2 人标（77/5/1）重算；手算预期：

| 判官 | agreement | p_o | p_e | κ（手算预期） | 口径角色 |
|---|---:|---:|---:|---:|---|
| A V2 (`strict-a-v2`) | 80/83 = 0.963855 | 0.963855 | 0.874873 | **≈0.7111** | G1 主判官，consensus=κA |
| B (`baseline`) | 77/83 = 0.927711 | 0.927711 | 0.905502 | **≈0.2350**（并行线记录 0.2340–0.2350，以脚本复算为准） | 仅诊断 |

- 算式：`p_e = Σ_c n_human,c · n_judge,c / n²`；`κ = (p_o − p_e)/(1 − p_e)`。
- **读法限制**：A κ≈0.7111 出现在 77/5/1 的 dev 偏斜分布上，少数类仅 6 条；它是"D1 口径 + G1 聚合"下的 dev 敏感性读数，**不构成门禁通过证据**。B κ≈0.2350 只作诊断，不参与 consensus。
- 与 v1 历史口径并列保留：A 0.4188 / B 0.3211（min consensus 0.3211），出处 `score/annotation_score.json`，字节不动。

### 1.4 真实泛化缺口（不能用判据漂移解释的部分）

- trade-off / 限定语类漏判在两套人标口径下都复现：`x2:report:aioir_003:04`、`exp:offline:aioir_001:03` 两条 partial，A/B 均 overcall supported；`x2:report:aioir_005:01` B 漏判。
- 这类条目标签方向在复核前后未翻转，属于判官把"邻句承载的工作点/条件权衡"读成 background 的真实缺口，是 W2 A v3 的主要修复对象。

---

## 2. 阶段表 W0–W3

| 阶段 | 输入 | 动作 | 产出 | 需要 API | 阶段门禁 |
|---|---|---|---|---|---|
| **W0 口径冻结** | n=83 冻结 packet、v1 人标、A/B 冻结标签、retest 文档 | 冻结 D1/D2/D3 口径；写计划与 spec v2；准备 v2 标签文件与 D1 partial 重算目录；scorer 增加 G1/legacy 双 policy | 本 plan；`annotation_spec_v2.md`；`labels_user.v2.json`（77/5/1）；`score_d1partial/`（json+md）；scorer `gate_policy` 参数 + 双 policy 测试 | **否（0 API）** | 分布 77/5/1 校验通过；双 policy 均可跑；预检 clean；旧 `labels_user.json` 与冻结产物 sha256 不变 |
| **W1 D1 重算 + G1 门禁** | W0 产物；现有 A/B 冻结标签 | 按 v2 人标重算 agreement/κ/混淆矩阵；G1 下 consensus=κA，B 输出诊断量；并列 legacy min 历史口径；落 dev 敏感性报告 | `docs/evaluation/2026-11-20-p8-p3c-d1-rescore.md`；`score_d1partial/` 可读报告；诊断量（B partial/U recall、FP、unclear） | **否（0 API）** | 重算可复现；dev 数字全部标注 n=83；gate 仍 `SCREENING_ONLY`；不恢复 `MEASURED_CANDIDATE` |
> **W2 状态（2026-11-20 收口）**：**已停止**。A v3 三条目标全部纠正（dev 83：`002:11`→supported、`offline:001:03`→partial、`003:04`→partial），但出现第 4 条非目标误杀 `exp:ledger:aioir_001:03`（人标 supported、v3 partial），超出"仅 3 目标可翻转"的硬判据，未继续迭代、未跑 held-out。见 `docs/evaluation/2026-11-20-p8-p3c-v3-stop.md`。

| **W2 A v3 限定语修复（dev 离线验证）** | W1 分歧清单；spec v2；三条目标条目 | 针对 trade-off 漏判与脚注误杀方向修订 A prompt 规则；在 dev 83 上离线复核；禁止按 83 条逐条记忆式调参 | A v3 prompt（预注册规则）；dev 复核标签 + 对比表；误杀/漏判对照 | **否（dev 复核阶段）**；prompt 定稿后重跑 A 需单独授权 | §3.2 判据：两条 trade-off 转 partial、`002:11` 转 supported、其余 80 条标签不变；不新增 supported→partial 误杀 |
| **W3 held-out 复评（Path A）** | 新报告 150–200 条；spec v2；双人盲标；A v3 + B 诊断 | 新报告合成 → 建包防泄漏 → 双人独立标注 → A v3/B 双跑 → G1 门禁复评 | held-out 标注包与双人标签；held-out 评分（κA、Wilson、混淆矩阵、少数类 recall）；门禁结论 | **是**（报告生成 + 判官调用，成本 §4 另估） | §3.3 判据：n≥150、少数类≥30、κA≥0.60 且 Wilson 下界≥0.50、双人标注 κ≥0.60，才可 `MEASURED_CANDIDATE` |

> **W3 实际执行（2026-11-21）**：没有达到 150–200。5 篇新 OA 在 `--max-claims 25` 下只产生 125 条原始、101 条新唯一；人标 98 supported / 1 partial / 2 unsupported。A V2 99/101（κ 0.7433）、A v3 98/101（κ 0.6572）、B 96/101（κ 0.4868），状态 **`PROBE_ONLY / NOT_A_GATE`**，gate 仍 `SCREENING_ONLY`。详见 `docs/evaluation/2026-11-21-p8-p3c-hardcase-closeout.md`。
>
> **W3b（2026-11-21 计划，0 API 先行）**：先用现有 5 个 run 以 `--max-claims 50` 重渲染，已实测 188 条 eligible（48/45/29/37/29），比 25 条口径多 63 条原始；但非逐字率仅约 4%，即使全部去重后也只能多约 2–3 条非逐字，**不足以凑 30 条少数类**。W3b 因此把“新 LLM 合成报告 + 非逐字预筛”作为主路径；0 API 扩渲染只作补充。详见 `docs/superpowers/plans/2026-11-21-p3c-w3b-non-verbatim.md`。

### 2.1 W0 明细（本轮范围）

1. 本计划文件：D1/D2/D3、W0–W3、验收、成本、停止条件；明确 83 条只是 dev，不是最终 gate。
2. `annotation_spec_v2.md`：四类定义、D1/trade-off/操作条件条款、证据窗口、边界类型正反例、盲重复与防泄漏流程、v1→v2 差异表。
3. `labels_user.v2.json`：从 v1 复制，`x2:report:aioir_004:03`、`exp:ledger:aioir_004:03` 改 partial；预期 **77 supported / 5 partial / 1 unsupported**；不覆盖旧 `labels_user.json`。
4. D1 partial 重算：scorer 读 v2 标签，输出 `score_d1partial/`（json + md）；G1 与 legacy 两种口径并列。
5. scorer 改造：`gate_policy` 字段/参数（`a_primary_b_diagnostic` / `min`）；G1 下 consensus=κA、human_calibration 只看 A；B 仅诊断；legacy `min` 可复算历史；双 policy 测试。
6. retest 文档 §7 改写为 D1=partial / G1 / Path A 指向；旧数字保留并标注历史口径。

### 2.2 不在 W0 范围

- 不改 A/B prompt；不重跑判官；不生成新报告；不补 citation-level 数字。
- 不回填 v1 评分 JSON；不改 `report-support-full/` 冻结 35 产物。
- 不在 dev 上宣布任何门禁升级；不把 W2/W3 目标写成已完成结论。

---

## 3. 验收标准（分层）

### 3.1 W0 / W1（离线，0 API）

| 项 | 通过条件 |
|---|---|
| v2 标签分布 | 77 supported / 5 partial / 1 unsupported / 0 unclear；id 与 packet 83 条完全对齐；无缺失、无重复、无未知 id、无非法标签 |
| 重算可复现 | 脚本对 v2 标签输出 A 80/83、B 77/83；κA≈0.7111、κB≈0.2350 量级；混淆矩阵行和=人标边际、列和=判官边际；手算算式与脚本一致 |
| G1 scorer | `a_primary_b_diagnostic`：consensus=κA，human_calibration 只取 A；B 块只含诊断量；`min` policy 复算 v1 历史数字不回归；两种 policy 测试均通过 |
| 隔离 | 旧 `labels_user.json`、packet、A/B 标签、raw jsonl、cost 文件、`report-support-full/` 冻结产物 sha256 不变；v2 标签与 D1 评分只写新目录/新文件 |
| 文档 | 所有 dev 数字标注 n=83 sensitivity；不出现 `MEASURED_CANDIDATE` 恢复结论；gate 字段 `SCREENING_ONLY`、`human_calibration=false` |

### 3.2 W2（A v3，dev 离线验证）

目标三条（当前分歧方向）：

| claim_id | 类型 | v2 人标 | A V2 现状 | A v3 目标 |
|---|---|---|---|---|
| `x2:report:aioir_003:04` | trade-off 漏判 | partial | supported（overcall） | **partial** |
| `exp:offline:aioir_001:03` | trade-off 漏判 | partial | supported（overcall） | **partial** |
| `exp:ledger:aioir_002:11` | 脚注/条件误杀 | supported | partial（over-flag） | **supported** |

判据：

1. 两条 trade-off 条目转为 partial；`002:11` 转回 supported。
2. 其余 80 条 A v3 标签与 A V2 保持一致；不允许为修这三条翻动无关条目。
3. 不新增 supported→partial 误杀：dev 上 supported 条目中被新规则降为 partial 的数量为 0（`002:11` 是唯一允许翻回 supported 的误杀条目）。
4. 规则预注册：prompt 改动只写 spec v2 已定义的条款方向（trade-off 识别、邻句工作点、脚注失效边界），禁止把 83 条逐条结论写进 few-shot 或规则备注。
5. W2 结果仍是 dev 读数；A v3 不在 dev 上宣称校准通过。

### 3.3 W3（held-out 门禁复评）

全部满足才可由 `SCREENING_ONLY` 升为 `MEASURED_CANDIDATE`：

| 门槛 | 数值/条件 |
|---|---|
| 样本量 | held-out n ≥ 150（目标 150–200）；与 dev 83 条不同源、物理隔离 |
| 少数类覆盖 | partial + unsupported ≥ 30 条；unclear 单列，不混入 supported 多数类 |
| 主判官一致性 | κA ≥ 0.60；agreement 的 Wilson 95% 下界 ≥ 0.50 |
| 双人标注 | 两名独立标注者 κ ≥ 0.60；不一致条目的裁决记录可查 |
| 诊断侧 | B 的 partial/unsupported recall、FP、unclear 分布落档；B 不进门禁聚合 |
| 稳定性 | 同模型温度 0 复跑一次无标签翻转；跨模型结论另测，不与本轮 κ 直接比较 |

任一不满足：维持 `SCREENING_ONLY`，记录缺口方向，不放宽阈值事后凑线。

---

## 4. 成本预算

### 4.1 实测单位成本（n=83 dev，出处 `cost_A.json` / `cost_B.json`）

| 判官 | calls | prompt tokens | completion tokens | total tokens | wall s | 单条混合 tokens |
|---|---:|---:|---:|---:|---:|---:|
| A V2 | 7 | 32,417 | 17,609 | 50,026 | 79.667 | ≈602.7 / claim |
| B baseline | 7 | 22,883 | 16,582 | 39,465 | 106.0 | ≈475.5 / claim |
| **合计** | 14 | 55,300 | 34,191 | **89,491** | 185.667 | **≈1,078.2 / claim（双判官）** |

- 0 重试、0 错误；模型 `deepseek-flash`、temperature=0；USD 未配价目表，本轮只报 token 与耗时。

### 4.2 held-out 150–200 条判官双跑估算

口径一（README 分组公式：固定 ≈1,541 tokens/次调用，边际 ≈331 tokens/条，≈12 条/次，每判官）：

| 标注 n | 每判官 calls | 每判官 tokens | 双判官合计 tokens |
|---:|---:|---:|---:|
| 150 | 13 | ≈69,683 | **≈139,366** |
| 200 | 17 | ≈92,397 | **≈184,794** |

口径二（实测混合单条成本外推：A 602.7 + B 475.5 = 1,078.2/条）：

| 标注 n | 双判官合计 tokens（混合外推） |
|---:|---:|
| 150 | ≈161,731 |
| 200 | ≈215,641 |

- 两口径区间：150 条 ≈ 13.9k–16.2 万 tokens；200 条 ≈ 18.5k–21.6 万 tokens。实际以 W3 落盘 usage 为准；分组大小、prompt 长度变化会移动固定/边际占比。

### 4.3 新报告生成成本（Path A，另行估算）

- 150–200 条新 claim 来自新一轮报告合成（P2 台账抽取 + P3 报告合成），该部分 API 调用**未计入**上表判官 token 估算。
- W3 启动前需单独登记：拟新跑报告篇数、每篇合成调用数、台账/报告两阶段 prompt 长度；报告生成失败重试与去重丢弃比例预留缓冲。
- 在 §4.3 估算落档之前，W3 不开 API；W0–W2 不产生任何判官/合成调用费用。

---

## 5. 停止条件

出现以下任一情况，停止实施并回报 MainAgent，不得自行绕过：

1. **dev 调参后 held-out 仍 < 0.60**：A v3 在 dev 上达标，但 W3 held-out κA < 0.60（或 Wilson 下界 < 0.50）；维持 `SCREENING_ONLY`，不得回退到 dev 数字申请升级。
2. **双人标注一致性不足**：两名独立标注者 κ < 0.60；说明 rubric 本身不稳，先修 spec v2 歧义，再重标，不强行择一标签当金标准。
3. **新增误杀超阈值**：W2/W3 中 supported→partial 的误杀条目占 supported 比例超过 dev 基线，或出现 unsupported 被降为 partial/supported 的实体级漏放；暂停 prompt 迭代，回看规则边界。
4. **鉴权/配额异常**：401 / 403 / 配额耗尽 / key 读取失败；停止调用，不换写 key、不绕过程序读取流程。
5. **样本独立性失效**：held-out 发现与 dev 同句重复、或 dev 分歧条目进入 held-out few-shot；该批样本作废重建。
6. **测试回归**：全量 `pytest` 出现失败且无法在 30 分钟内定位；scorer 双 policy 任一跑不通。
7. **需要改动冻结口径才能让数字过线**：包括回改 v2 标签、放宽 D1 条款、删除少数类条目；一律停止并上报。

---

## 6. 风险与不做的事

### 6.1 风险

1. **少数类仍不足**：v2 dev 仅 5 partial + 1 unsupported，κ 对单条翻转敏感；W0/W1 的 κA≈0.7111 可能在新标签/复跑后明显移动。缓解：所有 dev 数字带 n 与分布，不写单点结论；W3 强制少数类 ≥30。
2. **D1 条款被泛化过度**：脚注条款可能把普通引用编号、背景 caveat 误读为数值失效。缓解：spec v2 §2 限定为"脚注/更正/撤回明确否定被引数字或比较"；普通 `[n]` 出处指针不触发 partial；W2 盯 `002:11` 型误杀。
3. **G1 去掉弱侧保护后 A 单点过线**：A 的偏斜分布可能抬高 κ。缓解：W3 加 Wilson 下界、双人标注、复跑稳定性三道独立门槛；B 诊断量保留以暴露 A 盲点。
4. **dev 过拟合**：按 83 条失败条目反推规则，会重蹈"按 2 条 partial 过拟合"（2026-11-19 final §4.4）。缓解：规则预注册到条款方向；W2 要求其余 80 条标签不变；held-out 隔离验证。
5. **口径混用**：report-level 与 citation-level 样本、指标、κ 不可混池；citation-level n=921 结论本轮不动。

### 6.2 明确不做

- **不克隆 A V2 进 B**：B 保持 baseline 诊断角色；不把 A 的四要素规则搬进 B 来凑双判官一致性。
- **不为过门禁回改标签**：v2 标签是复核结论；任何"调整标签让 κ 过 0.60"的操作禁止。
- **不混 citation-level**：`citation-support-full/`（n=921）、`citation-calibration-50/`（n=50）是另一判定单位，不并入 report-level 包与门禁。
- **不在 dev 上把 prompt 调到"记住这 83 条"**：禁止逐条 few-shot 回填、禁止在规则备注里写具体 claim 结论。
- **不改冻结产物**：`report-support-full/` 35 条历史产物、v1 `labels_user.json`、A/B 冻结标签与 raw jsonl 字节不变。
- **不提前 commit**：checkpoint 提交在验收通过后由 MainAgent 执行；提交信息见文首。
- **不读 key / 不联网 / 不跑新报告**：W0–W2 全程 0 API。

---

## 7. 关联文档

- n=83 dev 收口（D1=supported 历史口径，数字原样保留）：`docs/evaluation/2026-11-20-p8-p3c-expand-retest.md`。
- 标注规范 v2：`docs/evaluation/p3c_expand/annotation_spec_v2.md`。
- v1 人标与判官标签：`docs/evaluation/p3c_expand/labels_user.json`、`judge_A_labels.expand.json`、`judge_B_labels.expand.json`。
- v1 评分（legacy min 口径）：`docs/evaluation/p3c_expand/score/annotation_score.json`、`score/slices.json`。
- 冻结 35 历史：`docs/evaluation/2026-11-19-p8-p3c-final.md`、`docs/evaluation/report-support-full/`。
- 判官机制：`docs/evaluation/2026-11-19-p8-judge-a-mechanism.md`、`docs/evaluation/2026-11-19-p8-judge-b-mechanism.md`。
- scorer：`scripts/score_p3c_expand.py`；定向单测：`tests/unit/test_p3c_expand_score.py`。
