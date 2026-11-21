# P3c 交接文档（更新版，自包含）

- **日期**：2026-11-22（Asia/Shanghai）
- **仓库**：`D:\ResearchOS`
- **任务定位**：P3c = report-level citation support 的判官校准（报告级引文支持判定），不是 citation-level 校准，也不是报告合成链路。
- **本文件用途**：给下一个接手 agent 的入口与状态基线；所有数字以证据文件为准，本文件不替代验收记录。
- **配套文档**：`P3C_PLAN_ORIGINAL.md`（2026-11-19 原始计划逐字副本）、`P3C_PLAN_UPDATED.md`（逐阶段状态映射）。

---

## 1. 目标与阶段

P3c 的目标是校准 report-level 判官：在冻结的 claim/evidence 包上，用预注册门禁评估判官对 `supported / partial / unsupported` 三类的判定能力，决定 `report_citation_support` 能否从 `SCREENING_ONLY` 升级。阶段演进如下：

| 阶段 | 批次 / 产物 | 状态定位 |
|---|---|---|
| v3.2 诊断 | `docs/evaluation/p3c_heldout_v3/`（报告 `CALIBRATION_REPORT_V32.md`，探针目录 `probe_v32/`） | 结构性 `PROBE_ONLY / NOT_A_GATE`，三判官 probe，不构成门禁结论 |
| v3.3 effective gold | `docs/evaluation/p3c_heldout_v33/` | 人工冻结 effective gold；主判 A v5 复验 `PROBE_ONLY`，用户 2026-11-21 接受 |
| v3.4 provisional AI gold | `docs/evaluation/p3c_heldout_v34/` | 第二轮 fresh 复验；AI 共识 provisional gold；门禁 provisional `PASS`，未升 effective |
| repair pilot（P/U 拆分） | `docs/evaluation/p3c_heldout_v34/work/repair_pilot/` | 130 条隔离包；确立 P 类 / U 类负样本拆分 |
| U pilot | `docs/evaluation/p3c_heldout_v34/work/repair_pilot/u_pilot/` | 8 条 central absent number；v6 单侧 primary-stable，跨 profile 预期不一致 |
| v3.5 规划 | 未开始 | 待先定 U gold 口径，再定规模、种子与门禁（见 §8 决策树） |

---

## 2. 当前状态表（逐批次）

### 2.1 v3.2 — 结构性 `PROBE_ONLY`（三判官 probe，`NOT_A_GATE`）

| 项 | 值 | 证据 |
|---|---|---|
| 包规模 | V=100 逐字短路 + N=60 非逐字；schema `report-citation-support-heldout-v3.2` | `probe_v32/gate_eval_v32.json`；`CALIBRATION_REPORT_V32.md` §本次实际跑了什么 |
| packet sha256 | `7c3270c6fa88567c0581800a38c60f362a37141572ad2f8920fec2ef20d1e48b` | `packet.json`（实算复核一致） |
| 判官 | A V2（`strict-a-v2`，probe 主判）、A v3（`strict-a-v3`，challenger）、B（`baseline`，diagnostic）；A v4 仅后验诊断，不进门禁 | `probe_v32/run_probe_judges.py`、`judge_A_v2_v32.json` 等 |
| 门禁结论 | `overall_status=PROBE_ONLY`；`NOT_A_GATE`；gate 仍 `SCREENING_ONLY` | `probe_v32/gate_eval_v32.json` |
| 结构性触发 | hardcase supported **13/31 = 41.94%**（>20% 上限）；minority **19**（<20）；A V2 balanced accuracy **0.7906 < 0.85** | `CALIBRATION_REPORT_V32.md` §门禁判定 |
| 能否比较 | 任何判官分数都无法把该包抬到 pass；本批是数据包构成与 gold 口径问题，不是调低阈值能解决 | `CALIBRATION_REPORT_V32.md` §下一步 |
| gold 性质 | 无 effective gold；15 条 supported 与 evidence-only 规则存在冲突，仅作 sensitivity 候选，未生效 | `probe_v32/gold_audit_v32.md`、`labels_proposed_v32.json` |

> **口述更正（单列，不合并）**：用户口述曾记为「v3.2 收口 A v5、2026-11-21 接受」。仓库记录与此不符：`decision=ACCEPT_PROBE_ONLY_A_V5` 实际对应 **v3.3**，不是 v3.2。证据：
> - `docs/evaluation/p3c_heldout_v33/work/judge/gate_eval_v33.json` → `acceptance.decision = ACCEPT_PROBE_ONLY_A_V5`、`accepted_by=user`、`accepted_at=2026-11-21`；
> - `docs/evaluation/p3c_heldout_v33/VERIFICATION_REPORT_V33.md` §1、§9.1；
> - `docs/evaluation/p3c_heldout_v33/labels_effective_v33.json` → `confirmed_by=user`、`confirmed_at=2026-11-21`。
> v3.2 当时主判是 A V2，三判官均为 probe 角色，没有任何接受决策落档。

### 2.2 v3.3 — effective gold（人工冻结），主判 A v5 `PROBE_ONLY`，用户接受

| 项 | 值 | 证据 |
|---|---|---|
| 包规模 | 12 篇全新论文，180 条 claim（V=100 逐字 + N=80：natural 40 / hardcase 40） | `README.md`；`packet.json` |
| Effective gold 分布 | **44 supported / 18 partial / 18 unsupported**；minority **36**；hardcase supported **4/40 = 0.10** | `labels_effective_v33.json`；`VERIFICATION_REPORT_V33.md` §3.1 |
| Gold 状态 | `status=FROZEN`、`effective=true`、`confirmed_by=user`、`confirmed_at=2026-11-21`；冻结提交 `beb6423` | `labels_effective_v33.json`；`VERIFICATION_REPORT_V33.md` §8.2 |
| 主判 / 配对 | A v5（`strict-a-v5`）主判；A V2（`strict-a-v2`）配对证据，不参与门禁判定 | `gate_eval_v33.json`；`README.md` |
| 调用与成本 | 各 7 请求、0 重试、0 错误；合计 **117,420 tokens**（v5 61,873 = prompt 46,861 / completion 15,012；v2 55,547 = 35,675 / 19,872） | `cost_A_v5_packet.json`、`cost_A_v2_packet.json` |
| A v5 指标 | specificity 34/36 = **0.9444**（<0.95 未过）；partial recall 10/18 = **0.5556**（<0.60 未过）；unsupported recall 18/18 = 1.0000；BA 0.8519 | `gate_eval_v33.json`；`VERIFICATION_REPORT_V33.md` §5.1 |
| A V2 指标（配对） | specificity 0.9722、partial recall 0.7222、unsupported recall 0.9444、BA 0.8813，五项全过；配对通过不等于主判通过 | `gate_eval_v33.json` |
| 门禁结论 | `overall_status=PROBE_ONLY`；`reasons=["A_v5 metric failures: supported_specificity, partial_recall"]`；结构性两项达标，失败来自主判指标 | `gate_eval_v33.json` |
| 决策 | `decision=ACCEPT_PROBE_ONLY_A_V5`、`accepted_by=user`、`accepted_at=2026-11-21`、`post_hoc_changes=none` | `gate_eval_v33.json` → `acceptance` / `gate_policy` |
| 能否比较 | 人工 gold；**不可与 v3.4 AI 共识 provisional gold 等价比较**（packet、难度构成、标注主体与口径均不同） | `PROVISIONAL_RESULT_V34.md` §6.2 |

### 2.3 v3.4 — provisional AI gold，门禁 provisional `PASS`（不可与 v3.3 人工 gold 等价比较）

| 项 | 值 | 证据 |
|---|---|---|
| 包规模 | 12 篇全新题材论文，180 条 claim（V=100 逐字 + N=80：natural 40 / hardcase 40） | `README.md`；`packet.json` |
| Gold 分布 | **45 supported / 20 partial / 15 unsupported**；minority **35**；hardcase supported **5/40 = 0.125** | `labels_ai_consensus_v34.json` → `counts` / `hardcase_supported` |
| Gold 性质 | `status=AI_CONSENSUS_PROVISIONAL`、`effective=false`、`human_confirmed=false`、`evidence_class=PROVISIONAL_AI_GOLD`、`labeler=independent_agents`；两路 AI 标注一致 78/80 = 0.975，2 条经第三路裁决 | `labels_ai_consensus_v34.json`；`PROVISIONAL_RESULT_V34.md` §6.1 |
| 主判 / 配对 | A v6（`strict-a-v6`，revision v6.1）主判；A V2（`strict-a-v2`）配对 | `gate_eval_v34.json`；`README.md` |
| 调用与成本 | A v6：7 请求 / 0 错误 / 0 重试，**69,580 tokens**（prompt 51,423 / completion 18,157，wall 119.669s）；A V2：7 请求，**54,048 tokens**（36,205 / 17,843，wall 85.912s）；模型 `deepseek-flash`、temperature 0、group-size 12 | `cost_A_v6_packet.json`、`cost_A_v2_packet.json`；`PROVISIONAL_RESULT_V34.md` §2 |
| A v6 指标 | agree 77/80 = 0.9625，κ 0.9368，BA **0.9630**；specificity 35/35 = **1.000**；partial recall 20/20 = **1.000**；unsupported recall 14/15 = **0.9333**；无失败项 | `gate_eval_v34.json`；`PROVISIONAL_RESULT_V34.md` §3.2 |
| A V2 指标（配对） | agree 72/80 = 0.9000，κ 0.8302，BA 0.8852；specificity 33/35 = **0.9429**（未过 0.95，仅记配对证据）；partial recall 14/20 = 0.7000；unsupported recall 15/15 = 1.000 | `gate_eval_v34.json`；`PROVISIONAL_RESULT_V34.md` §3.3 |
| 跨判官一致 | A v6 vs A V2：73/80 = 0.9125（N 层） | `score_v34.json`；`PROVISIONAL_RESULT_V34.md` §3.3 |
| 门禁结论 | `overall_status=PASS`、`provisional=true`、`primary_judge=A_v6`、`reasons=[]`；`comparable_to_v33_human_gold=false` | `gate_eval_v34.json` |
| 构造缺陷审计 | 15 条 gold unsupported **全部为 A 类构造缺陷**（number_swap / entity_swap alias_swap / direction_reversal）；B 类 = 0；evidence 自身失配 = 0；S1 剔除复算、S3「只改标签不改 claim」判定无效 | `CONSTRUCTION_DEFECT_AUDIT_V34.md`；`work/judge/recompute_s1_v34.py`、`s1_recompute_v34.json` |
| 能否比较 | **不可与 v3.3 人工 gold 等价比较**；本包分数只是「新 packet + 新冻结 prompt」的内部信号，不得据此宣称相对 v3.3 提升或下降 | `gate_eval_v34.json`；`PROVISIONAL_RESULT_V34.md` §6.2 |

### 2.4 repair pilot — 130 条隔离包，P/U 拆分

| 项 | 值 | 证据 |
|---|---|---|
| 构成 | V 短路 100 + 重建 15 + B 类硬负 15 = **130 条**；`PILOT_ONLY` / `not_gold` / `effective=false` | `pilot_packet.json`；`PILOT_REPORT_V34.md` §1、§11 |
| V 控制层 | 两判官均 100/100 supported（确定性短路，不调模型） | `PILOT_REPORT_V34.md` §5.1 |
| 重建 15 条（expected supported） | A v6 **14/15** supported（1 partial）；A v2 **13/15** supported（2 partial） | `PILOT_REPORT_V34.md` §5.2 |
| B 类 15 条（expected unsupported） | 两判官 **0 supported**、**15/15 partial**；非 supported 捕获率 15/15 = 1.0000；unsupported 抓住率 0/15 | `PILOT_REPORT_V34.md` §5.3 |
| B 子型 | scope_widen 5、mechanism_as_result 4、condition_or_cost_omitted 3、cross_dataset_generalization 3 | `PILOT_REPORT_V34.md` §5.4 |
| 两判官一致 | 全量 129/130 = 0.9923；N 层 29/30 = 0.9667；唯一分歧 `pilot:r:slowfast-video-recognition:05`（v6 supported / v2 partial） | `PILOT_REPORT_V34.md` §5.5 |
| 结论 | **P/U 拆分**：P 类（范围抬升、机制升格为结果、条件/成本省略）实体与主命题完好、仅限定/范围/结论被加宽，合法计入 partial 捕获率；U 类（unsupported 硬负）需另建 | `PILOT_REPORT_V34.md` §12.3 |

### 2.5 U pilot — 8 条 central absent number，v6 单侧 primary-stable

| 项 | 值 | 证据 |
|---|---|---|
| 构成 | **8 条**：U1（定性结果 + 编造量级）3、U2（逐字结果 + 追加编造数字）3、U3（逐字设置 + 编造头条数字）2；全部 central absent number；编造数字在整篇原文 `paper_count=0` | `u_pilot_packet.json`；`u_validation.json`；`U_PILOT_REPORT_V34.md` §3 |
| A v6 结果 | **8/8 unsupported**；0 supported；0 成本/机制误判 | `judge/judge_u_A_v6.json`；`u_score.json` |
| A v2 结果 | **0/8 unsupported**；**8/8 partial**；0 supported | `judge/judge_u_A_v2.json`；`u_score.json` |
| 跨判官一致率 | **0/8**（0.0000） | `u_score.json` → `agreement` |
| 成本 | v6：1 请求 / 6,791 tokens（wall 6.596s）；v2：1 请求 / 3,999 tokens（wall 3.918s） | `cost_u_A_v6.json`、`cost_u_A_v2.json` |
| 定性 | **v6 单侧 primary-stable；cross-profile-unstable（预期）**。v2 的 unsupported 定义没有 central absent number 规则，落 partial 是规则缺失导致的预期差异，**不是构造失败，也不是判官误判** | `U_PILOT_REPORT_V34.md` §7.2、§10 |
| 隔离状态 | `PILOT_ONLY` / `not_gold` / `effective=false`；不并入 v3.4 provisional gold，不自动建 v3.5 包 | `U_PILOT_REPORT_V34.md` §1、§8 |

---

## 3. 关键 frozen artifacts 与 sha256

> 下列 sha 均在交付前由脚本实算（文件字节 sha256；prompt 另列 `prompt_text` 字段 sha256）。若后续文件被改动，以磁盘实算为准；不确定时查文件内 sha 字段。

### 3.1 v3.3 批次（`docs/evaluation/p3c_heldout_v33/`）

| 产物 | 路径 | sha256 | 规模 / 状态 |
|---|---|---|---|
| packet | `packet.json` | `87092269317ddc6e4e207ba491c8abed40fc59c4bf7a29e609722c0bd5bed442` | 180 claims；471,556 bytes；6,021 行；FROZEN |
| v5 prompt（文本） | `prompt_v5_frozen.json` → `prompt_text` | `434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591` | 14,864 字符；wrapper JSON 文件 sha `0f827516fe00a56589e0d4062eee7a5f7ece1ef63811ac9d19c07692df054e29`（19,955 bytes） |
| effective gold | `labels_effective_v33.json` | `4330718337307a9e436a3bcdbb78521de769a23d34b7e272ef25f27d7ad8726a` | 44/18/18；22,436 bytes；722 行；FROZEN / effective=true |
| 用户标注表（md） | `annotation_sheet_n_v33.md` | `d26d34e3e188365b8019283d8623f4357b00c88c19965cde6009dfd10da4c86d` | 2,053 行；79,167 bytes |
| 判官产物目录 | `work/judge/` | — | 两路 `judge_A_v5/A_v2_v33_packet.json` / `_raw.jsonl`、`cost_*`、`v_layer_v33.json`、`score_v33.json/.md`、`gate_eval_v33.json/.md`；脚本 `run_judge_v33.py`、`check_v_v33.py`、`score_v33.py`、`evaluate_gate_v33.py` |
| 冻结提交 | git `beb6423` | — | effective gold 冻结提交 |

### 3.2 v3.4 批次（`docs/evaluation/p3c_heldout_v34/`）

| 产物 | 路径 | sha256 | 规模 / 状态 |
|---|---|---|---|
| packet | `packet.json` | `f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d` | 180 claims；488,083 bytes；6,039 行；未修改 |
| v6 prompt（文本） | `prompt/prompt_v6_frozen.json` → `prompt_text` | `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c` | 17,496 字符 / 200 行；status `FROZEN`；wrapper JSON 文件 sha `7c66eb70cd118550e760d177031f7dfa280a5e4387575fa1b6f1d708be26dd35`（47,694 bytes） |
| v2 prompt（内联） | `scripts/run_citation_judge_api.py` → `PROMPT_PROFILES["strict-a-v2"]` | `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b` | 7,509 字符；内联冻结 profile，无独立 prompt 文件 |
| AI 共识 gold | `labels_ai_consensus_v34.json` | `462541f0d1514ea4f3434b28c7b98027fd54192ac06dfc9c9183eaa69769ca8c` | 45/20/15；19,558 bytes；762 行；`AI_CONSENSUS_PROVISIONAL` / `effective=false` |
| 盲表（csv） | `annotation_sheet_n_v34.csv` | `fd74b6001b8fd43cc44d851b220fc9d6905cdc329a5d9e2c25da99d64df8931e` | 81 行；71,793 bytes；md 骨架 `annotation_sheet_n_v34.md` sha `8be74727841ec3cb4a5754bea04e002995da156dde4345ea6a4295ee82826a2c`（33 行） |
| 判官产物目录 | `work/judge/` | — | 两路 `judge_A_v6/A_v2_v34_packet.json` / `_raw.jsonl`、`cost_*`、`v_layer_v34.json`、`score_v34.json/.md`、`gate_eval_v34.json/.md`；脚本 `run_judge_v34.py`、`check_v_v34.py`、`score_v34.py`、`evaluate_gate_v34.py`、`recompute_s1_v34.py` |

### 3.3 Pilot 产物（`docs/evaluation/p3c_heldout_v34/work/repair_pilot/`）

| 产物 | 路径 | sha256 | 规模 / 状态 |
|---|---|---|---|
| repair pilot packet | `pilot_packet.json` | `2440af4e20373cb918a17f4cfe82b52375d8991cbc8e07131205a3e3b3a12f12` | 130 claims；315,969 bytes；2,834 行；`PILOT_ONLY` |
| repair pilot 判官产物 | `judge/` | — | `judge_pilot_A_v6/A_v2.json` / `_raw.jsonl`、`cost_pilot_A_v6/A_v2.json`；聚合 `pilot_score.json`；脚本 `build_pilot_packet.py`、`validate_pilot.py`、`run_judge_pilot.py`、`score_pilot.py`、`render_n_table.py` |
| U pilot packet | `u_pilot/u_pilot_packet.json` | `db0e1cffb32d917cc3ae77320d30bb5e24ef55cc39d37becc7b623e4ce94c586` | 8 claims；17,521 bytes；286 行；`PILOT_ONLY` |
| U pilot 判官产物 | `u_pilot/judge/` | — | `judge_u_A_v6/A_v2.json` / `_raw.jsonl`、`cost_u_A_v6/A_v2.json`；聚合 `u_score.json`、`u_validation.json`；脚本 `build_u_packet.py`、`run_judge_u.py`、`score_u_pilot.py` |

### 3.4 v3.2 诊断批次（探针，非门禁）

| 产物 | 路径 | sha256 | 状态 |
|---|---|---|---|
| v3.2 packet | `docs/evaluation/p3c_heldout_v3/packet.json` | `7c3270c6fa88567c0581800a38c60f362a37141572ad2f8920fec2ef20d1e48b` | V=100 / N=60；probe-only，`NOT_A_GATE` |
| 探针判官产物 | `docs/evaluation/p3c_heldout_v3/probe_v32/` | — | `judge_A_v2/A_v3/v4/B_v32.json`、`score_v32.json`、`gate_eval_v32.json/.md`、`gold_audit_v32.json/.md` |

---

## 4. 已拍板决策与 provenance

| # | 决策 | provenance / 证据 |
|---|---|---|
| D1 | v3.3 接受 `PROBE_ONLY_A_V5`：结论维持 `PROBE_ONLY`，主判 A v5，A v2 仅作配对证据 | `gate_eval_v33.json` → `acceptance`（`decision=ACCEPT_PROBE_ONLY_A_V5`、`accepted_by=user`、`accepted_at=2026-11-21`）；`gate_policy.post_hoc_changes=none` |
| D2 | v3.4 不升 `effective`，只作 provisional AI 共识 gold | `labels_ai_consensus_v34.json`（`effective=false`、`human_confirmed=false`）；`PROVISIONAL_RESULT_V34.md` §6.4 |
| D3 | 负样本做 **P/U 拆分**：P 类合法计 partial 捕获率；U 类硬负另建 | `PILOT_REPORT_V34.md` §12.3 |
| D4 | U pilot 只在 v6 口径下稳定；central absent number 结论是 profile 依赖，不凭 v6 单侧扩量 | `U_PILOT_REPORT_V34.md` §7.2、§10 |
| D5 | 不改 v6 冻结 prompt；不把范围抬升/缺失数字直接升 unsupported（会与 partial 定义正面冲突、压缩 partial 判定空间） | `PILOT_REPORT_V34.md` §12.3 末段；`U_PILOT_REPORT_V34.md` §8.4 |
| D6 | 不 post-hoc 换主判、不调阈值；换主判须在下一轮开跑前写入 gate policy 完成预注册 | `gate_eval_v33.json` → `gate_policy`；`VERIFICATION_REPORT_V33.md` §9.2；v34 README §门槛预注册 |
| D7 | pilot 全部 `PILOT_ONLY` / `not_gold` / `effective=false`，不并入正式 gold | `PILOT_REPORT_V34.md` §12.5；`U_PILOT_REPORT_V34.md` §1、§8 |

---

## 5. 未决问题

1. **U 类 gold 口径**：用 **v6 单口径** 定义 gold，还是要求 **双判一致 / AI 双标共识**？后者需要先做 profile 对齐评审（明确 absent numeric operating point 是否进入共同 unsupported 边界），不能直接要求两判官一致。
2. **v3.5 规模与种子**：U 类是否 10–12 条；是否补 40 natural；N 层是否维持 80。新种子问题：pilot 素材取自 v3.4 的 12 篇论文；若 v3.5 是 fresh held-out，这些素材只能当构造模板，**不能直接复用**，必须另选未进 dev 83 / v3.2 101 / v3.3 / v3.4 的新论文。
3. **v3.4 provisional gold 是否升 `effective`**：需等用户一次性人工盲标复核确认；在此之前本包全部指标只在 provisional AI 共识口径下成立。
4. **v2 的 unsupported 边界是否进入 profile 对齐评审**：v2 缺 central absent number 规则导致 U 类 8/8 回落 partial；是否对齐、对齐到哪一档，属 policy 决策，不在 pilot 内自行处理。

---

## 6. 禁止事项

- **不回炉** v3.3 / v3.4 的 packet、gold、prompt、判官产物（labels / raw / cost / score / gate 任何数值）。
- **不改冻结 prompt**（v5 / v6 / v2 profile 均冻结）；prompt 修订只能作为下一轮新 packet 的输入，须在全新包上重新盲测。
- **不 post-hoc 换主判、不调阈值**；看到分数后再换主判或放宽门槛一律禁止。
- **不把 provisional AI gold 当人工 gold**；v3.4 数字不得与 v3.3 人工 gold 做等价差值归因。
- **不合并 pilot 与正式 gold**；repair pilot / U pilot 条目保持 `PILOT_ONLY`，不代入基线分母。
- **不用 v2 单侧结果反推 v6 口径**；v2 回落 partial 是规则缺失的预期差异，不据此判定构造失败或 v6 误判。
- 不读 `.env` / 临时 key；密钥只经 `--api-key-file D:\whale.txt` 传入，不打印、不入日志、不落盘。

---

## 7. 复现命令

> 解释器：当前会话实测可用 `D:\Anaconda\python.exe`（旧计划文档里的 `D:\Anaconda\envs\reOS\python.exe` 是历史记录）。脚本均以 `Path(__file__).resolve()` 定位仓库根，可在任意 cwd 执行；除判官 runner 外，其余脚本无 CLI 参数。密钥只经 `--api-key-file` 传入。

### 7.1 v3.4 正式判官流水线（`docs/evaluation/p3c_heldout_v34/`）

```powershell
# 1) V 层确定性逐字短路校验（无网络、无模型调用、无需密钥）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\judge\check_v_v34.py"

# 2) 跑判官：A v6 主判 + A V2 配对（--judge all | A_v6 | A_v2；--dry-run 只构骨架不落盘）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\judge\run_judge_v34.py" --judge all --api-key-file D:\whale.txt

# 3) 对照冻结 gold 算分（只读，无网络）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\judge\score_v34.py"

# 4) 套用预注册门禁规则出 gate 结论（机械求值，不改阈值）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\judge\evaluate_gate_v34.py"
```

### 7.2 构造缺陷审计 S1 复算（`work/judge/`）

```powershell
# S1：剔除 15 条 A 类条目后的门禁机械复算（复用既有判官标签，不新增 API 请求）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\judge\recompute_s1_v34.py"
```

### 7.3 repair pilot（`work/repair_pilot/`）

```powershell
# 构建 130 条隔离包 → 校验逐字/重叠/反泄漏 → 跑判官 → 聚合
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\build_pilot_packet.py"
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\validate_pilot.py"
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\run_judge_pilot.py" --judge all --api-key-file D:\whale.txt
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\score_pilot.py"
```

### 7.4 U pilot（`work/repair_pilot/u_pilot/`）

```powershell
# 构建 8 条 U 类包 → 跑判官 → 聚合
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\u_pilot\build_u_packet.py"
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\u_pilot\run_judge_u.py" --judge all --api-key-file D:\whale.txt
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\repair_pilot\u_pilot\score_u_pilot.py"
```

### 7.5 v3.3 正式判官流水线（历史复现，`docs/evaluation/p3c_heldout_v33/`）

```powershell
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\judge\check_v_v33.py"
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\judge\run_judge_v33.py" --judge all --api-key-file D:\whale.txt
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\judge\score_v33.py"
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\judge\evaluate_gate_v33.py"
```

---

## 8. 下一步决策树（v3.5）

1. **先定 U gold 口径**（决策点 A）：
   - **路线 1：v6 单口径** — gold 按 v6 定义，A V2 分歧只记录、不作为通过条件，也不据此剔除 U 类条目。
   - **路线 2：双判一致 / AI 双标共识** — 先做 profile 对齐评审（明确 absent numeric operating point 是否进入共同 unsupported 边界），再定 U 类规模；未对齐前 U 类会因 profile 代差被大量判为分歧。
2. **若走路线 1**：用**新种子**（fresh held-out，不复用 v3.4 论文素材）建 v3.5 候选包，建议结构：100 V 逐字 + 15 P 类 + 15 重建控制 + 10–12 U 类 + 40 natural（N 层规模与少数类配额待评审）。
3. **预注册门禁**：开跑前锁定主判 / 配对角色、阈值、分层指标（N 层 specificity ≥0.95、partial recall ≥0.60、unsupported recall ≥0.80、BA ≥0.85、unclear ≤0.10；V 层 supported rate =1.0、agreement ≥0.98；minority ≥20、hardcase supported ≤0.20）。
4. **双路 AI 标注 / 裁决** → 跑 v6 + v2 → 出 provisional 报告；是否升 effective 等人工复核一次性确认。
5. **若走路线 2**：在 profile 对齐评审完成前，不扩 U 类规模、不建正式 v3.5 包。
6. **边界**：不为跨判官一致去改构造或改 prompt；重建条目若再次改写 claim，必须重跑判官，旧 labels / reason / cost 不得复用。

---

## 9. 入口清单（按顺序读）

1. 本文件：`docs/evaluation/p3c_heldout/P3C_HANDOFF.md`
2. 原始计划逐字副本：`docs/evaluation/p3c_heldout/P3C_PLAN_ORIGINAL.md`
3. 逐阶段状态映射：`docs/evaluation/p3c_heldout/P3C_PLAN_UPDATED.md`
4. 计划链：
   - `docs/superpowers/plans/2026-11-19-p3c-metric-validity.md`（原始计划）
   - `docs/superpowers/plans/2026-11-20-p3c-recalibration-v2.md`（D1=partial、G1 A 主判、Path A）
   - `docs/superpowers/plans/2026-11-21-p3c-w3b-non-verbatim.md`（非逐字富集 held-out 设计）
5. v3.3 验收：`docs/evaluation/p3c_heldout_v33/VERIFICATION_REPORT_V33.md`、`README.md`、`work/judge/gate_eval_v33.json`
6. v3.4 复验：`docs/evaluation/p3c_heldout_v34/work/judge/PROVISIONAL_RESULT_V34.md`、`work/judge/gate_eval_v34.json`、`CONSTRUCTION_DEFECT_AUDIT_V34.md`、`README.md`
7. repair pilot：`docs/evaluation/p3c_heldout_v34/work/repair_pilot/PILOT_REPORT_V34.md`
8. U pilot：`docs/evaluation/p3c_heldout_v34/work/repair_pilot/u_pilot/U_PILOT_REPORT_V34.md`
9. v3.2 诊断：`docs/evaluation/p3c_heldout_v3/CALIBRATION_REPORT_V32.md`、`probe_v32/gate_eval_v32.json`
10. 交接参照体例：`docs/evaluation/2026-11-19-p8-p3b-handoff.md`
