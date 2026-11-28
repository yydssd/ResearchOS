# LLM 三代理标注 + 审验代理：协议与边界说明（v3.5 held-out）

本文件说明 `docs/evaluation/p3c_heldout_v35/llm_tri_agent/` 本批次的任务定位、角色隔离、冻结口径、评分定义、状态边界、已知限制与用户终审流程。所有量化指标以同目录 `scoring_llm_tri_agent_v35.json` 为准，本文件不重复手写统计数字。

## 1. 任务定位

- 本批次是 **AI 三代理独立标注 + 一名审验代理复核** 的标注流水线，**不是人工盲标（human blind）**。
- 三名标注代理（A、B、C）各自对 88 条 held-out claim 给出三分类标签（`supported` / `partial` / `unsupported`）与理由；审验代理 D 在三方结果之上做全量复核，可跟随多数（`follow_majority`）或推翻多数（`override`）。
- 本批次标签包经历三个状态：用户终审前 `LLM_TRI_AGENT_REVIEWED_PENDING_USER`、`effective=false`；终审后 `USER_REVIEWED_LLM_TRI_AGENT_GOLD`、`effective=true`、`user_confirmed=true`；**2026-11-28 起转为 `SUPERSEDED_LLM_TRI_AGENT_GOLD`、`effective=false`**（被同表重跑批取代，见 §9）。
- 即便终审通过，本批仍属 LLM 三代理证据类：`human_confirmed=false`、`human_blind=false`，**不等于 v3.3 人工 gold**，也不覆盖任何既有 AI gold 或人工 gold；P8 状态不因本批升级。

## 2. 角色与隔离方式

| 角色 | 文件 | 职责 | 隔离口径 |
|---|---|---|---|
| 标注代理 A | `agent_A_labels.json` | 独立打标 + 理由 | 不读取 B/C 标签，不读取审验结论 |
| 标注代理 B | `agent_B_labels.json` | 独立打标 + 理由 | 不读取 A/C 标签，不读取审验结论 |
| 标注代理 C | `agent_C_labels.json` | 独立打标 + 理由 | 不读取 A/B 标签，不读取审验结论 |
| 审验代理 D | `reviewer_D_labels.json` | 全量复核 88 条，输出最终标签与裁决理由 | 输入仅为 A/B/C 三份标签及其哈希；`inputs` 记录三份输入 sha256 |

- 三方标注在输入层面互相盲隔；审验代理只在三方结果齐备后介入，不回写、不修改三份原始标注文件。
- 评分脚本对每份标注文件做 schema、annotator 字段、标签集合、标签取值、理由非空、sheet/packet 哈希一致性校验；任一不满足即报错退出，不做静默降级。

## 3. 输入哈希与冻结口径

评分脚本在 `scoring_llm_tri_agent_v35.json` 的 `inputs` 中记录每个输入文件的绝对路径与 sha256。本批次冻结输入：

| 输入 | sha256 |
|---|---|
| 盲表 `human_blind_sheet_v35.csv` | `ac4d012c0e0284c6ba3e58e41fc1a265997cce6c3242ecfaa49f38de20a926e0` |
| packet `judge_A.json` | `c623279ab0680b3676f2cd7242343317fc45f08f2bbd74033c4347362c49f2d9` |
| 标注 A `agent_A_labels.json` | `fc082267bf9e94bcf22840f8abfe8ea27764cc7e6bbea8cf75a874fa33090f98` |
| 标注 B `agent_B_labels.json` | `fc429a714df324567ae002a03a51c76caf1762ebacfc780b8b07b37cf097a7a5` |
| 标注 C `agent_C_labels.json` | `c0d604f995d6b4e35c8d404497cf3e5074c78df0d4cffded909bcb282d91d8b4` |
| 审验 D `reviewer_D_labels.json` | `9d7a93d08d107ecbbc5503cff0d0ddcf3bb9bc54942dbad0ed338484687b9b73` |

- 盲表 88 行，其中 8 组（16 行）为同文本重复；重复组由程序按 `claim_text` 归一化（strip + 折叠空白）后自动推断，不写死 claim_id；唯一 claim 为 80 条。
- 标注文件内的 `source_sheet_sha256`、`packet_sha256` 必须与上述冻结值一致，否则校验失败。

## 4. 评分定义

全部比率在 JSON 中均保留分子 / 分母，可逐项回溯。

- **raw agreement（Po）**：配对两代理标签相同的行数 / 配对总行数。
- **Cohen's κ**：κ = (Po − Pe) / (1 − Pe)，其中 Pe 为边际分布乘积估计的机遇一致率；三分类未加权。
- **PABAK（三分类公式）**：PABAK = (3·Po − 1) / 2。注意这是三分类口径，**不要**套用二分类公式 2·Po − 1。
- **unanimous rate**：三人在同一行标签完全相同的占比；分别给出 88 行口径与 80 唯一 claim 口径。
- **majority**：三人中两人及以上相同即取该标签；三人标签互异记为 `split`。本批次 `split` 计数为 0。
- **自身一致性**：8 组重复行内，同一代理在两行标签相同的组数 / 8；JSON 中给出每组 claim_ids、三人各自标签与是否一致。
- **审验一致性**：D 与 majority 一致数 / 有确定多数的行数；D 与三方一致行的一致率；override 逐条列出。

## 5. 证据类与状态边界

标签包 `labels_llm_tri_agent_v35.json` 的固定字段及其含义：

| 字段 | 取值 | 含义 |
|---|---|---|
| `status` | 终审前 `LLM_TRI_AGENT_REVIEWED_PENDING_USER`；终审后 `USER_REVIEWED_LLM_TRI_AGENT_GOLD`；2026-11-28 起 `SUPERSEDED_LLM_TRI_AGENT_GOLD` | 待终审 / 已用户终审 / 已被同表重跑批取代；取代后不得再改回 |
| `effective` | 终审前 `false`；终审后 `true` | 未终审前不是生效 gold；只有 `USER_REVIEWED_LLM_TRI_AGENT_GOLD` 且 `user_confirmed=true` 才允许 `effective=true`，脚本硬守卫拒绝其它组合 |
| `user_confirmed` | 终审前 `false`；终审后 `true` | 是否经过用户在 `user_review.csv` 中逐条终审验收 |
| `evidence_class` | `LLM_TRI_AGENT_GOLD` | 证据类别为 LLM 三代理 gold 候选，非人工标注 |
| `human_confirmed` | `false` | 未经人工逐条确认；本批无人工标注 |
| `human_blind` | `false` | 本批次不是人工盲标；标签包内禁止出现 `HUMAN_BLIND` 标记 |
| `comparable_to_v33_human_gold` | `false` | 不可与 v3.3 人工 gold 等价或混用 |
| `p8_status` | `unchanged` | P8 不因本批次升级；本批结果不触发任何 P8 状态变更 |

- 脚本在写出标签包前执行硬守卫：未终审即置 `effective=true`、状态与 `user_confirmed` 不匹配、含 `HUMAN_BLIND` 标记、置为 v3.3 等价等情形一律拒绝写出并报错。
- 终审决策校验：`accept` 时 `user_final_label` 必须等于审验 `reviewer_label`；`reject` 时必须回落等于 `majority_label`；缺决策、重复 id 或非法标签均报错。
- 用户终审只验收 `user_review.csv` 中列出的改动条目；升级为人工 gold 或并入对外数据集的动作不在本批次脚本职责范围内。

## 6. 已知限制

- **模型同族**：三名标注代理来自同一模型家族，独立性弱于异构模型或人工标注；一致率不能等同于跨方法稳健性。
- **无三方全分歧**：本批次没有出现三人标签互异的 `split` 行；分歧主要落在 `partial` 与 `unsupported` 之间，`supported` 口径三方高度一致。
- **分歧结构集中**：A 对 `unsupported` 更激进，B/C 更倾向 `partial`； pairwise 一致率以 B-C 最高、A-C 最低，解读 κ/PABAK 时需结合边际分布。
- **旧 API 残留未参与本批**：目录下 `agent_a.json`（40/88 条，中断稿）与 `agent_a_raw.jsonl`（2 条原始返回）是早期旧 API 调用的残留草稿，**未进入**本批次三份正式标注，也未参与任何指标计算；不得作为输入引用。
- 重复行的标签一致性只作为代理稳定性诊断，不替代对唯一 claim 的逐条终审。

## 7. 用户终审流程

1. 只打开 `user_review.csv`；该表仅列出需要人工过目的改动条目（本批次为审验 D 推翻多数的 1 条：HB-014）。
2. 逐条核对 `claim_text`、`evidence_text`、三方标签、majority 标签、审验标签与理由。
3. 在末尾三列回填：
   - `user_decision`：`accept`（采纳审验 D 的结论）或 `reject`（回落多数标签）；
   - `user_final_label`：终审最终标签（`supported` / `partial` / `unsupported`）；`accept` 时须等于审验标签，`reject` 时须等于多数标签；
   - `user_notes`：终审备注与依据。
4. 未列入本表的条目默认跟随当前 `majority_label` / 审验结论；如需调整，需在备注中说明。
5. 本批 HB-014 已终审为 `accept` / `unsupported`；终审完成前标签包保持 `effective=false`，终审通过后由脚本推进为 `USER_REVIEWED_LLM_TRI_AGENT_GOLD`、`effective=true`，但仍不得与 v3.3 人工 gold 合并使用。

## 8. 文件清单与复核命令

| 文件 | 内容 |
|---|---|
| `scoring_llm_tri_agent_v35.json` | 全量指标（双口径）、输入路径与哈希、override 列表、分子 / 分母、终审溯源块 |
| `scoring_llm_tri_agent_v35.md` | 中文可读报告，数字取自上述 JSON |
| `reviewer_changes.csv` | 审验改动 / 三方分歧条目（冻结列） |
| `user_review.csv` | 同表追加 `user_decision`、`user_final_label`、`user_notes` 三列；本批 HB-014 已回填 |
| `labels_llm_tri_agent_v35.json` | 80 个唯一 claim 的标签包；**2026-11-28 起为 `SUPERSEDED_LLM_TRI_AGENT_GOLD` / `effective=false`**，仅作历史留存（canonical 见 §9） |
| `disagreements_22.md` / `disagreements_22.csv` | 22 行分歧可读材料（20 唯一 claim + 2 份重复副本） |
| `README_protocol_boundary.md` | 本协议与边界说明 |
| `../ANNOTATION_MEMORY.md` | 可复用的载体与协作规范（HTML 单文件载体、三份副本隔离、人工只审差异、状态边界） |

在仓库根目录可复算全部指标并推进已审版（输入只读，不修改任何标注文件）：

> ⚠️ 下面这条 `--promote` 命令是**历史复算命令**，会把本目录标签包重新写成 `USER_REVIEWED_LLM_TRI_AGENT_GOLD` / `effective=true`。本文件已于 2026-11-28 转为 `SUPERSEDED`，**不要照原样重跑 promote**；如需复算历史指标，去掉 `--promote` 与 `--user-review-csv`，并另指定 `--labels-out` 到临时路径。

```
python scripts/score_llm_tri_agent_v35.py --sheet docs/evaluation/p3c_heldout_v35/human_blind_sheet_v35.csv --packet docs/evaluation/p3c_heldout_v35/work/llm_tri_agent/packet/judge_A.json --labels-dir docs/evaluation/p3c_heldout_v35/llm_tri_agent --reviewer docs/evaluation/p3c_heldout_v35/llm_tri_agent/reviewer_D_labels.json --promote --user-review-csv docs/evaluation/p3c_heldout_v35/llm_tri_agent/user_review.csv --ai-consensus-gold docs/evaluation/p3c_heldout_v35/labels_ai_consensus_v35.json --out-json docs/evaluation/p3c_heldout_v35/llm_tri_agent/scoring_llm_tri_agent_v35.json --out-md docs/evaluation/p3c_heldout_v35/llm_tri_agent/scoring_llm_tri_agent_v35.md --reviewer-changes-csv docs/evaluation/p3c_heldout_v35/llm_tri_agent/reviewer_changes.csv --labels-out docs/evaluation/p3c_heldout_v35/llm_tri_agent/labels_llm_tri_agent_v35.json --disagreements-md docs/evaluation/p3c_heldout_v35/llm_tri_agent/disagreements_22.md --disagreements-csv docs/evaluation/p3c_heldout_v35/llm_tri_agent/disagreements_22.csv
```

## 9. 2026-11-28 状态变更：本目录批次被重跑批取代

- **结论**：v3.5 同一张 88 行冻结表只保留**一个 canonical LLM gold**，即重跑批
  `D:\ResearchOS\reports\p3c-human-blind-v35\agents\pack\labels_llm_tri_agent_v35_effective.json`
  （sha256 `c15c9db4d112aff88856f7cb4a9b2c9ae0d3f3f44309135c336b600024ff274f`；脚本原样输出为 `e6753235…ef5c5e`，其后追加了用户审验 attestation 块与 2026-11-28 复现探针块）。
- **本目录文件**：`labels_llm_tri_agent_v35.json` 改为 `SUPERSEDED_LLM_TRI_AGENT_GOLD`、`effective=false`，内容（80 条标签）原样保留供审计，不再作为下游取用对象。原 sha256 `f3fac8c2…` 记录在此以便追溯；变更后哈希见 `git log`。
- **取代原因**：两份标签包对同一 80 个唯一 claim 有 **24 条不同**（16 条本目录 partial → 新包 unsupported，3 条反向，3 条 supported → unsupported，2 条 supported → partial）。新包纠正了实体主语被换（StarCoder / StarEncoder）、被测对象被换（mask pairs 被写成 prompt pairs）等硬错，并经用户逐条裁决 9 个唯一 claim 后 promote。
- **新包边界（同样适用）**：`human_blind=false`、`human_confirmed=false`、`comparable_to_v33_human_gold=false`、`p8_status=unchanged`；包内 `user_full_review_attested` 记录"用户自述已全量审验 88 行并接受"（2026-11-28），其中 9 个唯一 claim 有书面裁决，其余 71 条唯一 claim 为三代理一致且**无逐条书面记录**。该 attestation **不改变标签来源**，不得据此表述为"88 条人工标注"或冒充 `HUMAN_BLIND`。
- **2026-11-28 复现探针（必须同时披露）**：同一审阅者在 30 条匿名重测中，对本源 19/30、**κ 0.4608**（预注册阈值 0.6），其中 HB-036/043/054 三条与本人同日书面裁决相反。故本源**只能**表述为“三代理 consensus + 用户签核”，**不得**表述为“可复现的人工审验”。探针明细见 `reports/p3c-human-blind-v35/calibration/calibration30_review.md`，包内字段 `reproducibility_probe`。
- **取用规则**：下游必须按**显式路径**引用标签包，不得按 `status=effective` 扫描目录；两份并存正是为了避免删除历史，但只有 `reports/…/labels_llm_tri_agent_v35_effective.json` 可被当作现行 gold。
- **登记文件**：`reports/p3c-human-blind-v35/agents/pack/EFFECTIVE_REGISTRY.md`（含两份包的状态、哈希、24 条差异明细与处置选项）。
