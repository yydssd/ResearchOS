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
| v3.5 执行（P1–P6 + 用户验收） | **P1 种子 + P2 建包 + P3 AI 共识 gold + P4 双判官 + P5 gate PASS + P6 报告与盲标方案 + 用户验收 effective（2026-11-22）** | `docs/evaluation/p3c_heldout_v35/`：`packet.json`（180 条）、`labels_ai_consensus_v35.json`（44/23/13，`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`，`effective=true`）、`gate_eval_v35.json`（A_v6 全过，PASS，`provisional=false`）、`PROVISIONAL_RESULT_V35.md`、`USER_REVIEW_V35.json`、`HUMAN_BLIND_REVIEW_PLAN_V35.md`、`human_blind_sheet_v35.csv` |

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

### 2.6 v3.5 — P1–P6 完成，用户验收 `effective=true`

| 项 | 值 | 证据 |
|---|---|---|
| 决策 | U gold 口径 = **路线 1 / v6 单口径**；A_v2 分歧只记录，不做 profile 对齐评审 | `p3c_heldout_v35/GATE_POLICY_V35.json` → `decisions.D8` |
| 包结构 | 180 = V100 + N80（natural 40 + hardcase 40：P 24 + U 12 + alias_control 4） | 同上 → `packet_spec` |
| 预期分布 | 44 supported / 24 partial / 12 unsupported；minority 36；hardcase supported 4/40 = 0.10（设计期望，非 gold） | 同上 |
| 门禁 | 阈值逐项沿用 v3.3/v3.4；新增三类最小计数 35/20/10 与 `CLASS_EMPTY` 显式失败 | 同上 → `thresholds` / `coverage_and_validity.zero_denominator_policy` |
| **P1 种子（已冻结）** | **12 篇**：colbertv2、cql、ddpm、bytetrack、depth-anything、conformer、starcoder、segment-anything、albef、mask-rcnn、wav2vec2、t5；**180 锚点**；12/12 通过 286 项 selfcheck | `seeds_v35.json`；`seed_selfcheck_v35.json`（`passed=true`、`failures=0`） |
| 种子替换记录 | 主选复核淘汰 fedprox→cql、hybrid-demucs→conformer、blip2→albef、tabnet→t5；PatchTST 因命中 v33-backup advisory id（`2211.14730`，标题为空未被 screen 捕获）替换为 **mask-rcnn**；最终以 `seeds_v35.json` 为准 | `SEED_CANDIDATES_V35.md` §4；`seed_selfcheck_v35.json` |
| 许可 | CC BY 4.0 = colbertv2、albef；CC BY-SA 4.0 = starcoder；其余 9 篇 arXiv non-exclusive；12/12 HTTP 200 | `work/license_check_v35.json` |
| 姊妹篇 | 人工复核 12/12 PASS；机器辅助对 22 hard + v3.4 12 的 max Jaccard 均为 0.00 | `SISTER_REVIEW_V35.md`；`work/sister_review_v35.json` |
| 素材 | 12 篇 PDF 全文抽取完成，记录 `pdf_sha256/pdf_bytes/pages/text_sha256/text_chars` | `work/materials_v35.json` |
| **P2 建包（已完成）** | **180 条** = V100 + N80（natural 40 + hardcase 40：P24 + U12 + alias 4）；packet sha `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9`；机械 QA `passed=true` / 0 failure；U 类 12 个编造数字全文 `paper_count=0`；跨 v3.2/v3.3/v3.4/pilot 零文本重叠 | `packet.json`；`qa_report_v35.json`；`build_summary_v35.json`；`PACKET_QA_V35.md` |
| **P3 标注（已完成）** | 两路独立 AI 标注 A/B + 第三路盲标 C（deepseek-flash，temperature 0，strict-a-v6 prompt sha `0a99be…db46c`）；A/B 一致 **74/80 = 0.925**，6 条经 C 裁决；最终 **44 supported / 23 partial / 13 unsupported**；minority 36；hardcase supported 4/40 = 0.10；满足最小类计数 35/20/10 | `labels_a.json`、`labels_b.json`、`labels_c.json`；`labels_ai_consensus_v35.json`；`PACKET_QA_V35.md` |
| **构造修订记录** | 首轮语义复核发现 5 条 P 方向反转、9 条 U 落 partial；经两轮改写 P/U 关键句外措辞并重跑 A/B，最终 U12 全部 unsupported、P23 partial + 1 unsupported（`v35:h:cql:06`）；分布由设计期望 44/24/12 变为 44/23/13，属于构造措辞与模型边界交互，不是改阈值 | `PACKET_QA_V35.md` §构造修订；`labels_ai_consensus_v35.json` |
| **P4 判官（已完成）** | A_v6 7 请求 / 73,309 tokens；A_v2 7 请求 / 68,120 tokens；A_v6 精确一致 75/80 = 0.9375、κ 0.8952、BA 0.9191、specificity 36/36、partial recall 22/23、unsupported recall 11/13；A_v2 失败 unsupported_recall 与 BA（配对诊断，不进门禁） | `work/judge/judge_A_v6_v35_packet.json`、`judge_A_v2_v35_packet.json`、`cost_A_v6_packet.json`、`cost_A_v2_packet.json`、`score_v35.json` |
| **P5 门禁（已完成）** | `gate_eval_v35.json`：`overall_status=PASS`、`primary_judge=A_v6`、`reasons=[]`、`provisional=false`；V 100/100；class counts 44/23/13 全过 35/20/10；hardcase supported 4/40；gold/judge coverage 80/80、180/180；hash/prompt/secret 全过；含用户验收块 | `gate_eval_v35.json`、`gate_eval_v35.md` |
| **P6 报告（验收版）** | `PROVISIONAL_RESULT_V35.md`：gate PASS accepted；gold 为 human-reviewed AI gold，不可与 v3.3 人工 gold 等价；`effective=true`；§7 与 `HUMAN_BLIND_REVIEW_PLAN_V35.md` 补齐人工盲标复核方案（`PLANNED / NOT_EXECUTED`） | `PROVISIONAL_RESULT_V35.md`、`USER_REVIEW_V35.json`、`HUMAN_BLIND_REVIEW_PLAN_V35.md` |
| **post-hoc gold addendum** | 两条 StarCoder natural 被 A_v6 判 unsupported；回看原文存在实体回指歧义（evidence 为 **StarEncoder**）；用户已审验并确认 AI 标注正确，按 `supported` 计入；gold 仅升级 metadata，标签 items 未改；addendum 仅作 provenance | `GOLD_AUDIT_ADDENDUM_V35.md`；`USER_REVIEW_V35.json`；`score_v35.json` |
| **本轮状态** | P1–P6 已完成；用户 2026-11-22 审验 AI 标注并确认 `effective=true`；`USER_REVIEW_V35.json` 已落档；P6 人工盲标方案与 88 行去标识盲表已生成但未执行；T7/T8 验收已落 `docs/evaluation/2026-11-22-p8-p3c-v35-acceptance.md`；P8 cost_usd 重算后全量 pytest 921 passed / 2 skipped / 923 collected（v3.5 验收时为 887/889）；人工盲标评分/裁决工具已补齐（`scripts/score_human_blind_v35.py`，5 tests passed），当前全量 **926 passed / 2 skipped / 928 collected**；仍未回收两名标注者的真实标签；本轮已提交 | `effective=true`；`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`；非独立人工 blind gold |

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

### 3.5 v3.5 批次（`docs/evaluation/p3c_heldout_v35/`，P1–P6 完成）

| 产物 | 路径 | sha256 | 规模 / 状态 |
|---|---|---|---|
| packet | `packet.json` | `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9` | 180 claims；V100 + N80；机械 QA `passed=true` |
| AI 共识 gold | `labels_ai_consensus_v35.json` | `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5` | 80 N items；44/23/13；`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY` / `effective=true` / `human_confirmed=true`；metadata-only 升级，items sha `423da177…caff` |
| A 路标签 | `work/labeling/labels_a.json` | `bef6e88b8cbb772359d6d1a2129d4e017da88b81db61c3012f9606767231c0ba` | 80 条；deepseek-flash；4 请求 |
| B 路标签 | `work/labeling/labels_b.json` | `a7375521425aa56d1ac38e32a44c215ce2bd13df8b4578e2650ce2b472570610` | 80 条；deepseek-flash；2 请求 |
| C 路裁决 | `work/labeling/labels_c.json` | `56f72236d08bf8eeee90a864e9ed3285f5f173afc28129bcc5337937aadc02c8` | 6 条分歧；1 请求 |
| 机械 QA | `qa_report_v35.json` | `681f0b26c89968a285814ae408701165664e98077fb51d7ab94a507123c74dff` | `passed=true`；0 failure；U 编造数字 12/12 `paper_count=0` |
| P3 成本 | `work/labeling/cost_labels_v35.json` | `40194656e22ec30d14aa21eb52a33dba417431d3abf3dc3b98412cc02bb0ac20` | 最终冻结轮 7 请求 / 118,611 tokens |
| P4 判官标签 | `work/judge/judge_A_v6_v35_packet.json`；`judge_A_v2_v35_packet.json` | `a7892c8c333aee1364c7b8c2a721a007dfbe30115428a2a5d92d1922ec26b9e8`；`4e2e2f8adb562b42392d8926751d4097264adf8b6bc4d7004e3b122a94d7a9e3` | 各 180/180；A_v6 7 请求 / 73,309 tokens；A_v2 7 请求 / 68,120 tokens |
| P4 分数 | `work/judge/score_v35.json`；`score_v35.md` | `7bc1cfdf0764bd554ce7efa6f9a73509d12fead1650a6d3eebf4cd0a01a4bc00` | A_v6 75/80 = 0.9375、κ 0.8952、BA 0.9191；A_v2 62/80、BA 0.6665；provenance 已指向 effective gold |
| P5 门禁 | `work/judge/gate_eval_v35.json`；`gate_eval_v35.md` | `ccb811c865a2c0686856a5f37b2e5ff630f687fb280e2f299714b304e59b4f29` | `PASS`；A_v6 五项全过；class counts 44/23/13；coverage/hash/secret 全过；`provisional=false`，含验收块 |
| P6 报告 | `PROVISIONAL_RESULT_V35.md` | `00b4f45ab2f707cd52d90f0eeaf0209cc2d8223ce5d18b8d13552c0f614cc009` | gate PASS accepted；human-reviewed AI gold；`effective=true`；§7 补人工盲标方案 |
| v3.5 验收 | `docs/evaluation/2026-11-22-p8-p3c-v35-acceptance.md` | `23a269f803e1b7d1bb037f6a2b1a90c9df7a440316a4a6e0195b62734f7018a5` | 原计划 T7/T8 口径；16 项验收；v3.5 验收时全量 pytest 887 passed / 2 skipped / 889 collected；文末补 P8 cost 收口指向；§7 盲标状态补 `TOOLING_READY` |
| 人工盲标方案 | `HUMAN_BLIND_REVIEW_PLAN_V35.md` | `bfe84603db7a2d77f3e29e4118d4f9aa174e8c03cc1e0563397010a91a535c0d` | P6 补充；`TOOLING_READY / NOT_EXECUTED`；两名人工、80 N + 8 重复、κ/agreement 验收；不改变当前 gold |
| 人工盲表 | `human_blind_sheet_v35.csv` | `ac4d012c0e0284c6ba3e58e41fc1a265997cce6c3242ecfaa49f38de20a926e0` | 88 行 = 80 N + 8 隐藏重复；`HB-001…HB-088`；无原始 id/layer/gold |
| 人工盲表清单 | `human_blind_manifest_v35.json` | `86c2a9efc3f503cd2d5ce75fb1d261092d73da0517fd8ffb88165b7c2d9bda08` | packet sha、88 行、种子 20261123、分层计数、表 sha；不含映射 |
| 盲表构建器 | `work/human_blind/build_human_blind_sheet_v35.py` | `6d2ea0fe3f45761df0feeba8e04ea1b00a162dca99bf008f02519e9694f859a8` | 可重建；`--check` 已过；`--write-mapping` 仅协调人 |
| 盲标评分器 | `scripts/score_human_blind_v35.py` | `b04794636103745675228dc389d8ebfb138204fc901bb5ef842450400bd990d2` | 88 行校验、8 对重复一致性、80 条 agreement/κ/PABAK/10k bootstrap、裁决模板；不生成标签 |
| 盲标评分测试 | `tests/unit/test_human_blind_scoring.py` | `630f9efdf56c55a401f6453c044a135fdc9c90112f70fab4a4dcd3f30cee756c` | 5 passed；待裁决/裁决完成/零分歧/非法标签/重复不一致 |
| 用户审验记录 | `USER_REVIEW_V35.json` | `80d372fed62c29a887a2b59da7a30e36fd1b86094842c7e2e55999887c861931` | 用户 2026-11-22 审验 80 条 AI 标注并确认正确；明确确认 effective 升级；gold items 未改 |
| gold addendum | `GOLD_AUDIT_ADDENDUM_V35.md` | `efd3d09947db374ebc74024d27931eecb5eb3bc776070c648fe15d35c74f5c32` | 两条 StarCoder natural 的实体回指审计；用户审验确认正确，按 supported 计入；不阻塞 |
| P3 旧盲表 | `annotation_sheet_n_v35.csv` | `5adbb35a9d716fa7f28eb38f490aae62cb40dc60aa17f3f69300fc467b700eff` | 80 行；含原始 `claim_id`，会泄露 n/h 层；仅作 P3 历史材料 |
| P1 自检 | `seed_selfcheck_v35.json` | `9bcd334895993c3cc2721e23feef79a8194a426e9e9d94a11db26b096e9cfe62` | 286 checks；`passed=true`；`failures=[]`；29,482 bytes |
| 姊妹篇人工复核 | `SISTER_REVIEW_V35.md` | `1c5d85c1b0b0e603f2ee8a0dbe56cbe63f6186b9463720e6e0912e5aa235cab1` | 12/12 PASS；3,464 bytes |
| 姊妹篇机器辅助 | `work/sister_review_v35.json` | `15c5be5c1d05d3b28bffedddd051adb80bc6a0c10e7eefd391e26cace7b44f3e` | 12 条；max Jaccard 全部 0.00 |
| 许可复核 | `work/license_check_v35.json` | `d2bab4122e658a6942fedcbe1bb5c78b53341910ff283e15778a0fcda4e870a8` | 12 条；12/12 HTTP 200 |
| 素材清单 | `work/materials_v35.json` | `83dce18bf4b6ebcff7ae6d11587a2228cfce90570f3e2a10cbcd199a0a672c9a` | 12 篇；`pdf_sha256/pdf_bytes/pages/text_sha256/text_chars` |
| 锚点选择链 | `work/picks_index_v35.py` → `materialize_picks_v35.py` → `picks_v35.py` → `build_seeds_v35.py` | picks index `879049b7…31a2a5`；picks `188e89e4…492bec8` | 可复现 12×15 精确原句选择；构建器 0 error / 0 warning |
| 种子候选与筛选 | `SEED_CANDIDATES_V35.md`；`work/seed_screen_v35.json` | 规划轮文档未改 | 主选表为预注册版本，实际替换见 §2.6 |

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
| D8 | 用户 2026-11-22 审验 P3 AI 标注并确认正确，随后明确确认 `effective=true`；A_v6 gate `PASS` accepted，记录 `USER_REVIEW_V35.json`；gold 仅改 metadata，标签 44/23/13 与 items 未改；两条 StarCoder natural 按 `supported` 计入；不触发 v3.6；`HUMAN_REVIEWED_AI_GOLD` 不等于独立人工 blind gold；预注册 `GATE_POLICY_V35` 的 provisional 契约保留，本次升级为 post-registration acceptance | `USER_REVIEW_V35.json`；`GOLD_AUDIT_ADDENDUM_V35.md`；`PROVISIONAL_RESULT_V35.md` §4/§6 |

---

## 5. 未决问题

1. **U 类 gold 口径（2026-11-22 已定：路线 1 / v6 单口径）**：按 v6 定义 gold，A_v2 分歧只记录；不做 profile 对齐评审，不要求两判官一致。原备选「双判一致 / AI 双标共识」未采用。
2. **v3.5 规模与种子（2026-11-22 已定，P1/P2 已完成）**：V=100；N=80（natural 40 + hardcase 40：P 24 / U 12 / alias_control 4）。最终 12 篇为 colbertv2、cql、ddpm、bytetrack、depth-anything、conformer、starcoder、segment-anything、albef、mask-rcnn、wav2vec2、t5；`seeds_v35.json` 12/12 通过 286 项 selfcheck，许可 12/12 HTTP 200，姊妹篇 12/12 PASS。`packet.json` 已按该 JSON 建包并通过机械 QA。
3. **v3.4 provisional gold 是否升 `effective`**：需等用户一次性人工盲标复核确认；在此之前本包全部指标只在 provisional AI 共识口径下成立。
4. **v2 的 unsupported 边界（2026-11-22 已定：不进对齐评审）**：路线 1 下 v2 分歧只记录、不作通过条件；v2 冻结 profile 不改、不对齐。
5. **v3.5 判官 API 授权（2026-11-22 已授权并执行）**：P4 已跑 A_v6 主判与 A_v2 配对；A_v6 五项全过，`gate_eval_v35.json` = `PASS`。P4 只使用 `--api-key-file D:\whale.txt`，未读/未打印密钥。
6. **v3.5 gold addendum（已由用户审验，不阻塞）**：两条 StarCoder natural 的实体回指歧义已在 `GOLD_AUDIT_ADDENDUM_V35.md` 单列；用户 2026-11-22 审验 AI 标注并确认正确，按 gold 的 `supported` 计入；标签 items 保持 44/23/13，不做 v3.6 返工，除非用户另行要求。
7. **v3.5 用户验收（2026-11-22 已定）**：用户审验 80 条 AI 标注并确认正确，随后明确确认 `effective=true`；`USER_REVIEW_V35.json` 落档。gold 仅改 metadata，标签 items 未改；`HUMAN_REVIEWED_AI_GOLD` 不是独立人工 blind gold，不能与 v3.3 等价比较，也不把本次审验记作 blind label。
8. **v3.5 人工盲标复核是否启动（2026-11-22 方案与评分工具已就绪，仍未执行）**：`HUMAN_BLIND_REVIEW_PLAN_V35.md`、88 行去标识盲表 `human_blind_sheet_v35.csv` 与 `scripts/score_human_blind_v35.py` 已生成；评分工具覆盖完整性、8 对重复自身一致性、80 条 agreement/κ/PABAK/bootstrap 与裁决模板，5 tests passed；但仍需组织两名独立人工标注者回收真实标签。不启动则维持当前 `HUMAN_REVIEWED_AI_GOLD` / `effective=true`；启动后也只形成 `HUMAN_BLIND_N80_V100_DETERMINISTIC` 新 gold，不覆盖本批 AI gold。

---

## 6. 禁止事项

- **不回炉** v3.3 / v3.4 的 packet、gold、prompt、判官产物（labels / raw / cost / score / gate 任何数值）。
- **不改冻结 prompt**（v5 / v6 / v2 profile 均冻结）；prompt 修订只能作为下一轮新 packet 的输入，须在全新包上重新盲测。
- **不 post-hoc 换主判、不调阈值**；看到分数后再换主判或放宽门槛一律禁止。
- **不把 human-reviewed AI gold 当独立人工 blind gold**；v3.5 的 `effective=true` 只表示用户验收 AI 标注，v3.5/v3.4 数字仍不得与 v3.3 人工 gold 做等价差值归因。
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

### 7.6 v3.5 建包与 P3 标注（`docs/evaluation/p3c_heldout_v35/`）

```powershell
# 1) 建包 + 机械 QA（无网络）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\build_packet_v35.py"

# 2) 生成 A/B 输入（N-only，盲化字段）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\build_label_input_v35.py"

# 3) A/B 双路独立标注（deepseek-flash，temperature 0，v6 冻结 prompt）
& D:\Anaconda\python.exe "D:\ResearchOS\scripts\run_citation_judge_api.py" --judge A --packet-dir "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling\run_a" --model deepseek-flash --prompt-profile strict-a-v6 --group-size 20 --api-key-file D:\whale.txt --labels-out "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling\labels_a.json" --raw-out "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling\raw_a.jsonl"
& D:\Anaconda\python.exe "D:\ResearchOS\scripts\run_citation_judge_api.py" --judge B --packet-dir "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling\run_b" --model deepseek-flash --prompt-profile strict-a-v6 --group-size 40 --api-key-file D:\whale.txt --labels-out "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling\labels_b.json" --raw-out "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling\raw_b.jsonl"

# 4) 仅对 A/B 分歧建 C 盲标输入并裁决
cd "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\labeling"
& D:\Anaconda\python.exe build_run_c.py
& D:\Anaconda\python.exe "D:\ResearchOS\scripts\run_citation_judge_api.py" --judge A --packet-dir run_c --model deepseek-flash --prompt-profile strict-a-v6 --group-size 6 --api-key-file D:\whale.txt --labels-out labels_c.json --raw-out raw_c.jsonl

# 5) 冻结 AI 共识 gold
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\freeze_consensus_v35.py"

# 6) V 层确定性逐字短路检查（无模型调用）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\judge\check_v_v35.py"

# 7) P4 判官：A_v6 主判 + A_v2 配对（判官 API 已授权）
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\judge\run_judge_v35.py" --judge all --api-key-file D:\whale.txt

# 8) 算分
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\judge\score_v35.py"

# 9) 机械套用预注册门禁
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\judge\evaluate_gate_v35.py"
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

1. **U gold 口径（决策点 A，2026-11-22 已定：路线 1 / v6 单口径）**：
   - **已采用：路线 1（v6 单口径）** — gold 按 v6 定义，A V2 分歧只记录、不作为通过条件，也不据此剔除 U 类条目。
   - **未采用：路线 2（双判一致 / AI 双标共识）** — 需先做 profile 对齐评审；当前不启动。
2. **按路线 1 的已预注册结构建包**（见 `docs/evaluation/p3c_heldout_v35/`）：180 = V100 + natural 40 + hardcase 40（P 24：scope_widen 8 / mechanism_as_result 6 / condition_or_cost_omitted 5 / cross_dataset_generalization 5；U 12：U1/U2/U3 各 4；alias_control 4）。用 fresh 新种子，不复用 v3.4 论文素材；不设 15 条「重建控制」进门禁（理由见计划 §3.2）。
3. **预注册门禁**：开跑前锁定主判 / 配对角色、阈值、分层指标（N 层 specificity ≥0.95、partial recall ≥0.60、unsupported recall ≥0.80、BA ≥0.85、unclear ≤0.10；V 层 supported rate =1.0、agreement ≥0.98；minority ≥20、hardcase supported ≤0.20）；v3.5 另加三类最小计数 35/20/10 与 `CLASS_EMPTY` 显式失败。
4. **P3/P4/P5/P6 已完成并验收**：A_v6 主判 + A_v2 配对已跑，`score_v35.json` / `gate_eval_v35.json` 落档，`gate_eval_v35.json` = `PASS`，报告 `PROVISIONAL_RESULT_V35.md` 已出；用户 2026-11-22 审验 AI 标注并确认正确，随后明确确认 `effective=true`（`USER_REVIEW_V35.json`）。gold 仅改 metadata，标签 44/23/13 与 items 未改；仍不可与 v3.3 人工 gold 等价。两条 StarCoder natural 回指歧义已单列 addendum，按 `supported` 计入，不触发 v3.6。P6 要求的人工盲标复核方案已补 `HUMAN_BLIND_REVIEW_PLAN_V35.md` 与 88 行去标识盲表，状态 `PLANNED / NOT_EXECUTED`，不改变本轮结论。
5. **路线 2（未采用）**：双判一致 / AI 双标共识；若未来重启，须先完成 profile 对齐评审，未对齐前不扩 U 类规模、不建正式包。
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
9. **v3.5 执行入口**：`docs/evaluation/p3c_heldout_v35/P3C_PLAN_V35.md`、`GATE_POLICY_V35.json`、`packet.json`、`labels_ai_consensus_v35.json`、`PACKET_QA_V35.md`、`PROVISIONAL_RESULT_V35.md`、`GOLD_AUDIT_ADDENDUM_V35.md`、`HUMAN_BLIND_REVIEW_PLAN_V35.md`、`human_blind_sheet_v35.csv`、`work/judge/gate_eval_v35.json`
10. v3.2 诊断：`docs/evaluation/p3c_heldout_v3/CALIBRATION_REPORT_V32.md`、`probe_v32/gate_eval_v32.json`
11. 交接参照体例：`docs/evaluation/2026-11-19-p8-p3b-handoff.md`
