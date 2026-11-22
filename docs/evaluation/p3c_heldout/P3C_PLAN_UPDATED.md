# P3c 逐阶段更新计划（状态映射版）

- **日期**：2026-11-22（Asia/Shanghai）
- **用途**：以 2026-11-19 原始计划章节结构为骨架，逐阶段标注状态；后续新增阶段单列在 §2。
- **历史未被改写**：原始目标、设计、阈值与拍板口径一律以 `P3C_PLAN_ORIGINAL.md`（源 `docs/superpowers/plans/2026-11-19-p3c-metric-validity.md`）为准；本文件只做状态映射与结果对照，不改写历史结论。
- **状态图例**：`已完成` / `变更（原因）` / `新增（原因）` / `未开始`。
- **配套**：`P3C_HANDOFF.md`（自包含交接文档，含 frozen artifacts sha、决策 provenance、复现命令、决策树）。

---

## 1. 原始计划（2026-11-19）章节状态映射

### 1.1 §0 一句话目标

| 项 | 内容 |
|---|---|
| 原计划摘要 | 0 API 前提下，把 report-level critical fact 覆盖从 exact-phrase 扩为可复核的 paraphrase-robust 口径（exact 保留对照），建独立标注包 + κ 计算器 + hard-negative 候选包；`report_citation_support` 不升级、不宣称 P8 DONE。 |
| 实际结果 | 离线 loose 覆盖口径、标注包/κ 计算器、hard-negative 候选包在早期 `report-support-full` 阶段落地；report-level 语义支持判定后续转入 held-out 判官校准线（v3.2 → v3.4）。 |
| 状态 | **已完成**（离线工具链部分）；**变更（原因）**：语义支持校准从「离线覆盖口径」演进为「冻结 packet + 双判官 + 预注册门禁」的 held-out 复验范式，见 §2。 |
| 证据路径 | `docs/evaluation/report-support-full/`（`judge_A.json`、`score.md`、`user_adjudication.md`、`p3c/`）；`scripts/recompute_report_coverage.py`、`scripts/build_report_calibration_pack.py`、`scripts/build_report_hard_negatives.py`、`scripts/score_report_support.py` |

### 1.2 §1.1 做（5 项）

| # | 原计划产出 | 实际结果 | 状态 | 变更原因 / 证据 |
|---|---|---|---|---|
| 1 | `loose_match` schema + 15 条 fact 规格 + 匹配 helper + 新指标 + 负例测试 | 早期 src/benchmark 与合成指标侧落地（实现以 `src/research_os/benchmark/tasks.py`、`metrics.py`、`src/research_os/reporting/synthesis.py` 现状为准） | **已完成** | 原始 T1/T2；负例测试见 `tests/unit/` 对应报告合成/benchmark 任务用例 |
| 2 | 离线复算脚本：从 P3b packet 复算 exact/loose 覆盖 | `scripts/recompute_report_coverage.py` 存在；复算产物在 `reports/p8-closeout-p3c/`（若目录已归档以仓库现状为准） | **已完成** | 原始 T3；P3 原始产物 sha 不变的隔离口径沿用 |
| 3 | 独立标注包 + κ 计算器 + 一轮独立子 agent 盲标 | `scripts/build_report_calibration_pack.py`、`scripts/score_report_support.py`；盲标包与独立标签落 `docs/evaluation/report-support-full/p3c/`（`annotation_pack.json`、`labels_independent.json`、`annotation_score.json/.md`） | **已完成** | 独立子 agent 身份记 `model-annotated`，未升级 `MEASURED` |
| 4 | hard-negative 候选包（只构建，不判定） | `scripts/build_report_hard_negatives.py`；`docs/evaluation/report-support-full/p3c/hard_negatives.json` | **已完成** | 候选负例 `needs_adjudication=true`，未冒充真值 |
| 5 | 用户裁决落档 + 文档同步 + 验收记录 | `docs/evaluation/report-support-full/user_adjudication.json/.md` | **变更（原因）** | 原计划记 2 条争议；实际第二轮复核覆盖 4 条（2 条争议裁 partial + 2 条确认 supported），总分布仍 33 supported / 2 partial；裁决口径以落档文件为准 |

### 1.3 §1.2 不做清单

| 原计划约束 | 后续执行情况 | 状态 |
|---|---|---|
| 不调 API / 不重跑 judge / 不重跑 P3 合成 / 不跑 Baseline | 早期离线阶段遵守；后续 W3 起判官复验在用户单独授权后调 API（deepseek-flash，temperature 0），属阶段演进，不违反当时离线约束 | **变更（原因）**：API 调用在后续阶段单独授权，见 §2.3–2.7 |
| 不改 P3 原始产物；复算写新目录 | 遵守；P3/P3b 既有 `reports/` 与 `judge_*`、`labels_*`、`score.json`、`calibration.json` 未回炉 | **已完成 / 保持** |
| 不补 `report_unsupported_rate`、USD 实价等 | 这些仍 `NOT_MEASURED` / `NOT_ESTIMABLE`，未在 held-out 线补齐 | **保持** |
| 不把独立子 agent 标成 human；不升 `MEASURED` | 遵守；独立标注一律 `model-annotated` | **已完成 / 保持** |
| 验收前不 commit | 早期阶段遵守；后续 checkpoint 提交在验收通过后由 MainAgent 执行 | **保持** |

### 1.4 §2 冻结契约（2.1–2.8）

| 小节 | 原计划契约 | 实际状态 | 状态 / 证据 |
|---|---|---|---|
| 2.1 `LooseMatch` schema | numbers 纯数字 token、numbers/any_of 至少一个非空、语料锚词可查 | 早期 schema 与 validator 落地；具体字段以 src 现状为准 | **已完成** |
| 2.2 15 条 fact 的 loose_match 值 | 表中值为施工起点，语料校验失败可换等价锚词并记录理由 | 按早期任务 JSON 落地；替换理由记录在对应任务文件 | **已完成** |
| 2.3 匹配算法 | 归一化（NFKC、换行连字符、空白、小写）；数字完整 token 命中；any_of 子串；来源匹配；逐 fact details | 匹配 helper 在 metrics 侧实现；details 字段口径沿用 | **已完成** |
| 2.4 指标命名与状态 | exact 不变；loose 新增；`report_citation_support` 保持 `NOT_MEASURED` | 指标状态规则在 synthesis/metrics 落地；语义支持本轮未升级 | **已完成 / 保持** |
| 2.5 离线复算脚本 | `--packet/--tasks/--out`；不读 DB、不联网；coverage.json/.md | `scripts/recompute_report_coverage.py` 存在 | **已完成** |
| 2.6 标注包 + κ 计算器 | 盲标包字段白名单；κ/PABAK/Wilson；退化分布诊断；非 human 不升级 | `build_report_calibration_pack.py`、`score_report_support.py`；退化分布处理在 scorer 内 | **已完成** |
| 2.7 hard-negative 候选包 | 同 run evidence 共享 ≥2 内容词；非被引 evidence；`needs_adjudication: true` | `hard_negatives.json`；无候选单列 `no_candidate` | **已完成** |
| 2.8 用户裁决落档 | `actor: user`；两条 partial；不改 calibration/score | `user_adjudication.json/.md`；既有 calibration/score 字节未动 | **变更（原因）**：实际裁决范围 4 条，见 §1.2 第 5 项 |

### 1.5 §3 任务顺序（P0 / T1–T8）

| 阶段 | 原计划门禁 | 实际结果 | 状态 |
|---|---|---|---|
| P0 计划 | 获用户范围确认 | 原始计划经用户确认后实施 | **已完成** |
| T1 任务 schema | 15/15 有 spec；非法 spec 被拒；锚词可查 | 早期 schema/validator 落地 | **已完成** |
| T2 匹配与指标 | 四类负例全红；同义改写 True；exact 不变 | 匹配 helper 与负例测试落地 | **已完成** |
| T3 复算脚本 | 5 任务/35 claim 全覆盖；P3 原件 sha 不变 | 复算脚本与产物落地 | **已完成** |
| T4 标注包/κ | 35 条盲标、无 A/B；κ 退化有诊断 | 标注包与 scorer 落地 | **已完成** |
| T5 独立标注 | 35 条 id 对齐、无重复；不看 A/B | `labels_independent.json`，身份 `model-annotated` | **已完成** |
| T6 hard-negative | 每条共享 ≥2 词；不冒充真值 | `hard_negatives.json` | **已完成** |
| T7 裁决与文档 | 两条 partial；strict 33/35；既有 calibration/score sha 不变 | 裁决落档（4 条复核，分布 33/2）；既有文件未改 | **已完成（范围微调）** |
| T8 验收 | §4 全过；P8 仍 PARTIAL；无 key 泄漏 | 早期验收收口；`report_citation_support` 仍筛查值 | **已完成** |

### 1.6 §4 验收标准 / §5 风险 / §6 预计改动文件 / §7 拍板 D1–D4 / §8 停止条件

| 小节 | 状态 | 说明 |
|---|---|---|
| §4 验收标准（全量 pytest、结论只允许 MEASURED / NOT_MEASURED / NOT_APPLICABLE、标注来源可查） | **已完成 / 保持** | 离线阶段按此验收；后续 held-out 批次沿用「来源可查、不冒充未测」原则 |
| §5 风险与边界（loose 抬高覆盖、标题弱身份、packet 单 evidence、子 agent 非真人、hard negative 非真值、不动 P3 原件、不调 API） | **保持** | 风险缓解口径沿用；「不调 API」在后续授权阶段被明确解除，见 §2 |
| §6 预计改动文件（src 3、data 5、scripts 4 新、tests 2–4、docs/reports） | **已完成** | 实际落地以仓库现状为准；未在本映射中逐项反查字节 |
| §7 拍板 D1–D4（仅离线工具链；两条争议 partial；独立标注 model-annotated；验收后授权 commit） | **已完成 / 保持** | 早期决策；后续 held-out 线另有 D1–D7 拍板，见 `P3C_HANDOFF.md` §4 |
| §8 停止条件（需 API/key、改 render_memo、改 P3/P3b 原件、测试失败超时、锚词校验失败、标注 agent 看 A/B、commit 请求） | **保持** | 作为红线沿用；API 例外需单独授权，不属绕过停止条件 |

---

## 2. 后续阶段（计划链新增与执行）

### 2.1 recalibration v2 计划（2026-11-20，`2026-11-20-p3c-recalibration-v2.md`）

**背景**：n=83 dev 只是开发集，κ 受偏斜分布与判据口径耦合影响；需冻结 D1/D2/D3 三条决策，重校准门禁结构与扩样路径。

| 阶段 | 原计划内容 | 实际结果 | 状态 | 变更原因 / 证据 |
|---|---|---|---|---|
| W0 口径冻结 | 冻结 D1（脚注/更正/撤回使被引数字失效 → partial）、D2（G1：A 主判官进门禁，B 仅诊断）、D3（Path A：新报告扩 150–200 条 held-out）；写 spec v2、v2 标签、scorer 双 policy | 三条决策冻结；spec v2 与 scorer G1/legacy 双 policy 落地；v2 标签 77/5/1 落新文件，旧 `labels_user.json` 原样保留 | **已完成** | 计划 §0、§2.1；证据 `docs/evaluation/p3c_expand/annotation_spec_v2.md`、`scripts/score_p3c_expand.py` |
| W1 D1 重算 + G1 门禁 | 按 v2 人标重算 agreement/κ/混淆矩阵；G1 consensus=κA；B 输出诊断量；并列 legacy min 历史口径 | dev 重算落 `score_d1partial/`；dev 数字全部标注 n=83 sensitivity；gate 仍 `SCREENING_ONLY`，未恢复 `MEASURED_CANDIDATE` | **已完成** | 计划 §1.3、§3.1；dev 读数不构成门禁通过证据 |
| W2 A v3 限定语修复（dev 离线验证） | 三条 trade-off/脚注目标条目翻转；其余 80 条标签不变；不新增 supported→partial 误杀 | **STOPPED**：三条目标全部纠正，但出现第 4 条非目标误杀 `exp:ledger:aioir_001:03`，超出「仅 3 目标可翻转」硬判据，未继续迭代、未跑 held-out | **变更（原因）**：见 `docs/evaluation/2026-11-20-p8-p3c-v3-stop.md`；A v3 未成为主判 |
| W3 held-out 复评（Path A） | 新报告 150–200 条；双人盲标；A v3 + B 诊断；κA≥0.60 且 Wilson 下界≥0.50、双人 κ≥0.60 才可 `MEASURED_CANDIDATE` | **未达规模**：5 篇新 OA 在 `--max-claims 25` 下仅 101 条新唯一；人标 98/1/2；A V2 99/101、A v3 98/101、B 96/101；状态 `PROBE_ONLY / NOT_A_GATE`，gate 仍 `SCREENING_ONLY` | **变更（原因）**：样本量与少数类不足；证据 `docs/evaluation/2026-11-21-p8-p3c-hardcase-closeout.md`；确定性 verbatim 短路见 `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md` |

### 2.2 W3b 非逐字富集计划（2026-11-21，`2026-11-21-p3c-w3b-non-verbatim.md`）

| 项 | 原计划 | 实际结果 | 状态 |
|---|---|---|---|
| 动机 | 0 API 扩渲染（188 eligible）只能多约 2 条非逐字，凑不出 30 条少数类；少数类富集只能从非逐字 claim 找 | 诊断成立：held-out v2 非逐字率 4/101 = 4.0% | **已完成（诊断）** |
| 采样设计 | 8 篇新 seed；V 逐字层 100 + N 非逐字层 60；分层门禁；双人盲标；spec v3 五条新增款 | 设计落档；本轮未跑 API、未改 prompt、未动 gate | **新增（原因）**：作为后续 held-out 包的分层设计基线；实际 v3.3/v3.4 采用 V100 + N80（natural 40 / hardcase 40）结构，规模与切片按新包调整 |
| 判官比较提案 | A V2+短路 默认主判；A v3+短路 challenger；B+短路仅诊断 | 后续主判 profile 演进为 A v5（v3.3）→ A v6（v3.4）；A v3 未进入正式门禁 | **变更（原因）**：见 §2.4、§2.5 |

### 2.3 v3.2 诊断批次（结构性 `PROBE_ONLY`）

| 项 | 内容 | 状态 / 证据 |
|---|---|---|
| 定位 | 替代旧 60 条上的 post-hoc 结论；三判官 probe，`NOT_A_GATE` | **已完成（诊断批次）**；`docs/evaluation/p3c_heldout_v3/CALIBRATION_REPORT_V32.md`、`probe_v32/gate_eval_v32.json` |
| 结果 | hardcase supported 13/31 = 41.94%（>20%）；minority 19（<20）；A V2 BA 0.7906 <0.85；结构性触发，任何判官分数都无法抬到 pass | 三判官 A V2 / A v3 / B 跑完；A v4 仅后验诊断，`gate_eligible=false` |
| 关键发现 | 15 条 supported 与 evidence-only 规则冲突；proposed gold 26/18/16 为 sensitivity 候选，确认前不生效 | `probe_v32/gold_audit_v32.md`、`labels_proposed_v32.json` |

### 2.4 v3.3 effective gold 批次（人工冻结，`PROBE_ONLY` 收口）

| 项 | 内容 | 状态 / 证据 |
|---|---|---|
| 包 | 12 篇全新论文，180 条（V100 + N80）；packet sha `87092269…bed442` | **已完成**；`docs/evaluation/p3c_heldout_v33/packet.json` |
| Gold | **44/18/18**；minority 36；hardcase supported 4/40 = 0.10；`FROZEN`、`effective=true`、`confirmed_by=user`、`confirmed_at=2026-11-21`；冻结提交 `beb6423` | `labels_effective_v33.json`；`VERIFICATION_REPORT_V33.md` §3.1、§8.2 |
| 判官 | A v5 主判 + A V2 配对；各 7 请求 / 0 重试 / 0 错误；合计 117,420 tokens | `cost_A_v5/A_v2_packet.json` |
| 门禁 | A v5：specificity 0.9444（未过）、partial recall 0.5556（未过）、unsupported recall 1.0、BA 0.8519 → `PROBE_ONLY`；A V2 五项全过，仅配对 | `gate_eval_v33.json`；`VERIFICATION_REPORT_V33.md` §5 |
| 决策 | `ACCEPT_PROBE_ONLY_A_V5`，`accepted_by=user`，`post_hoc_changes=none`；主判 A v5，A v2 不进门禁 | `gate_eval_v33.json` → `acceptance` |
| 遗留 | A v5 partial 识别偏严（弱项集中 scope/机制类）；不回炉本包，弱项仅作下一轮新 packet 的 prompt 修订输入 | `VERIFICATION_REPORT_V33.md` §7、附录 A |

### 2.5 v3.4 provisional AI gold 批次（第二轮 fresh 复验，provisional `PASS`）

| 项 | 内容 | 状态 / 证据 |
|---|---|---|
| 包 | 12 篇全新题材论文，180 条（V100 + N80）；packet sha `f056e095…ef5d14d` | **已完成**；`docs/evaluation/p3c_heldout_v34/packet.json` |
| Gold | **45/20/15**；minority 35；hardcase 5/40 = 0.125；`AI_CONSENSUS_PROVISIONAL`、`effective=false`、`human_confirmed=false`、`PROVISIONAL_AI_GOLD`；两路 AI 一致 78/80 = 0.975，2 条裁决 | `labels_ai_consensus_v34.json`；`PROVISIONAL_RESULT_V34.md` §6.1 |
| 判官 | A v6 主判（7 请求 / 69,580 tokens）+ A V2 配对（7 请求 / 54,048 tokens）；0 错误 / 0 重试；deepseek-flash、temp 0、group-size 12 | `cost_A_v6/A_v2_packet.json` |
| 门禁 | A v6：BA 0.9630、specificity 1.0、partial recall 1.0、unsupported recall 0.9333，无失败项；A V2 specificity 0.9429 未过（仅配对）；总体 provisional `PASS`，`comparable_to_v33_human_gold=false` | `gate_eval_v34.json`；`PROVISIONAL_RESULT_V34.md` §3、§4 |
| 构造缺陷审计 | 15 条 gold unsupported 全为 A 类构造缺陷（number_swap / entity_swap alias_swap / direction_reversal）；B 类 0、evidence 失配 0；S1 剔除复算、S3 只改标签不改 claim 判定无效 | `CONSTRUCTION_DEFECT_AUDIT_V34.md`；`work/judge/recompute_s1_v34.py` |
| 边界 | 不升 effective；不可与 v3.3 人工 gold 等价比较；gold 若被人工复核推翻，全部指标按复核后 gold 重算 | `PROVISIONAL_RESULT_V34.md` §6 |

### 2.6 repair pilot（P/U 拆分，130 条隔离包）

| 项 | 内容 | 状态 / 证据 |
|---|---|---|
| 构成 | V100 短路 + 重建 15 + B 类硬负 15；`PILOT_ONLY` / `not_gold` / `effective=false` | **已完成**；`work/repair_pilot/pilot_packet.json`（sha `2440af4e…12f12`） |
| 结果 | V 双判官 100/100；重建 v6 14/15、v2 13/15；B 类两判官 0 supported、15/15 partial（非 supported 捕获 15/15）；全量一致 129/130，N 层 29/30 | `PILOT_REPORT_V34.md` §5 |
| 结论 | **P/U 拆分**：P 类（scope_widen / mechanism_as_result / condition_or_cost_omitted / cross_dataset_generalization）合法计 partial 捕获率；U 类硬负需另建 | `PILOT_REPORT_V34.md` §12.3 |
| 口径校正 | B 类按冻结边界本就应落 partial，不可能落 unsupported；原定「B 类 unsupported ≥10/15」门槛是预期标签设错；判官无误判、构造无失败 | `PILOT_REPORT_V34.md` §12.1–12.2 |

### 2.7 U pilot（8 条 central absent number）

| 项 | 内容 | 状态 / 证据 |
|---|---|---|
| 构成 | U1×3 / U2×3 / U3×2；关键句逐字、偏差只在摘要段；编造数字全文 `paper_count=0`；`PILOT_ONLY` | **已完成**；`u_pilot/u_pilot_packet.json`（sha `db0e1cff…4c586`） |
| 结果 | v6 **8/8 unsupported**，0 supported，0 成本/机制误判；v2 **0/8 unsupported、8/8 partial**；跨判官一致率 0/8 | `u_score.json`；`U_PILOT_REPORT_V34.md` §5 |
| 定性 | **v6 单侧 primary-stable；cross-profile-unstable（预期）**：v2 冻结定义没有 central absent number 规则，落 partial 是规则缺失导致的预期差异，不是构造失败，也不是判官误判 | `U_PILOT_REPORT_V34.md` §7.2、§10 |
| 边界 | 不凭 v6 单侧扩量；不改 v6/v2 冻结 prompt；不并入 provisional gold；U 类规模不预设凑满 15 | `U_PILOT_REPORT_V34.md` §8 |

### 2.8 v3.5 规划（2026-11-22 已预注册，本节转为历史记录）

> **更新**：路线 1（v6 单口径）已定；正式结构与门禁见 `docs/evaluation/p3c_heldout_v35/P3C_PLAN_V35.md`、`GATE_POLICY_V35.json`。实际结构为 **180 = V100 + N80（natural 40 + hardcase 40：P 24 / U 12 / alias_control 4）**，不设 15 条重建控制进门禁。下表保留 2026-11-22 之前的规划记录，不再作为执行口径；实际执行见 §2.9。

| 项 | 内容 | 状态 |
|---|---|---|
| 待决策 | U gold 口径：v6 单口径 vs 双判一致/AI 双标共识（后者需先做 profile 对齐评审） | **已定：路线 1 / v6 单口径** |
| 待规划 | 规模：U 类 10–12、是否补 40 natural、N 是否维持 80；新种子须 fresh held-out，pilot 素材只作模板不复用 | **已定并执行：180 = V100 + N80** |
| 待确认 | v3.4 provisional gold 是否升 effective（等用户一次性人工复核）；v2 unsupported 边界是否进对齐评审 | **v3.4 仍 provisional；v2 不进对齐评审** |
| 路径 | 定口径 → 新种子建候选包 → 预注册门禁 → 双路 AI 标注/裁决 → 跑 v6+v2 → gate 报告 → 用户验收 | **P1–P6 完成；用户验收 + `effective=true`**；见 §2.9 |

### 2.9 v3.5 执行（P1–P6 完成）

| 阶段 | 状态 | 证据 |
|---|---|---|
| P1 种子 | **完成**：12 篇 / 180 锚点；286 checks / 0 fail；许可 12/12；姊妹篇 12/12 | `seeds_v35.json`、`seed_selfcheck_v35.json`、`SISTER_REVIEW_V35.md` |
| P2 建包 | **完成**：180 = V100 + N80；机械 QA `passed=true`；U 编造数字 12/12 `paper_count=0` | `packet.json`（sha `b93ae5…f151d9`）、`qa_report_v35.json` |
| P3 标注 | **完成**：A/B 一致 74/80；6 条 C 裁决；gold 44/23/13；满足最小类计数 35/20/10 | `labels_ai_consensus_v35.json`、`PACKET_QA_V35.md` |
| P4 判官 | **完成**：A_v6 7 请求 / 73,309 tokens；A_v2 7 请求 / 68,120 tokens；A_v6 75/80、κ 0.8952、BA 0.9191；A_v2 失败 unsupported_recall + BA | `judge_A_v6_v35_packet.json`、`judge_A_v2_v35_packet.json`、`score_v35.json` |
| P5 门禁 | **完成**：`overall_status=PASS`；A_v6 五项全过；class counts 44/23/13；coverage/hash/secret 全过 | `gate_eval_v35.json` |
| P6 报告 | **完成**：gate PASS accepted；human-reviewed AI gold，不可与 v3.3 等价；`effective=true`；两条 StarCoder 回指歧义单列 addendum；人工盲标复核方案与 88 行去标识盲表已补；T7/T8 验收记录已落 | `PROVISIONAL_RESULT_V35.md`、`GOLD_AUDIT_ADDENDUM_V35.md`、`HUMAN_BLIND_REVIEW_PLAN_V35.md`、`human_blind_sheet_v35.csv`、`docs/evaluation/2026-11-22-p8-p3c-v35-acceptance.md` |
| 用户验收 | **完成（2026-11-22）**：用户审验 80 条 AI 标注并确认正确，明确确认 `effective=true`；gold 仅改 metadata，标签 44/23/13 与 items 未改 | `USER_REVIEW_V35.json`、`gate_eval_v35.json` acceptance |

---

## 3. 阶段 → 状态 → 关键产物 总表

| # | 阶段 | 状态 | 关键产物 / 证据 |
|---:|---|---|---|
| 1 | 原始离线工具链（2026-11-19 计划 T1–T8） | 已完成 | `report-support-full/`（标注包、κ 分数、hard negatives、独立标签、用户裁决）；`scripts/recompute_report_coverage.py`、`build_report_calibration_pack.py`、`build_report_hard_negatives.py`、`score_report_support.py` |
| 2 | recalibration v2 W0/W1（D1=partial、G1 A 主判、Path A） | 已完成 | `p3c_expand/annotation_spec_v2.md`；scorer 双 policy；dev 重算 `score_d1partial/` |
| 3 | recalibration v2 W2（A v3 限定语修复） | 变更 / STOPPED | 第 4 条非目标误杀超限；`2026-11-20-p8-p3c-v3-stop.md` |
| 4 | recalibration v2 W3（101 条 held-out 复评） | 变更 / PROBE_ONLY | 5 篇新 OA 101 条；`2026-11-21-p8-p3c-hardcase-closeout.md`；verbatim 短路 `2026-11-21-p3c-verbatim-bypass.md` |
| 5 | W3b 非逐字富集设计 | 新增（设计落地，未跑 API） | `2026-11-21-p3c-w3b-non-verbatim.md`；V100/N60 分层提案 |
| 6 | v3.2 诊断批次 | 已完成（结构性 PROBE_ONLY） | `p3c_heldout_v3/CALIBRATION_REPORT_V32.md`、`probe_v32/gate_eval_v32.json` |
| 7 | v3.3 effective gold 批次 | 已完成 / 接受 PROBE_ONLY | `p3c_heldout_v33/`：`labels_effective_v33.json`（44/18/18）、`gate_eval_v33.json`、`VERIFICATION_REPORT_V33.md`；冻结提交 `beb6423` |
| 8 | v3.4 provisional AI gold 批次 | 已完成 / provisional PASS | `p3c_heldout_v34/`：`labels_ai_consensus_v34.json`（45/20/15）、`gate_eval_v34.json`、`PROVISIONAL_RESULT_V34.md`、`CONSTRUCTION_DEFECT_AUDIT_V34.md` |
| 9 | repair pilot（P/U 拆分） | 已完成 / PILOT_ONLY | `work/repair_pilot/`：`pilot_packet.json`（130）、`PILOT_REPORT_V34.md`、`pilot_score.json` |
| 10 | U pilot（central absent number） | 已完成 / PILOT_ONLY；v6 单侧 primary-stable | `work/repair_pilot/u_pilot/`：`u_pilot_packet.json`（8）、`U_PILOT_REPORT_V34.md`、`u_score.json` |
| 11 | v3.5 执行 | **P1–P6 完成；gate PASS accepted，effective=true** | `docs/evaluation/p3c_heldout_v35/`：`packet.json`（sha `b93ae5…f151d9`）、`labels_ai_consensus_v35.json`（44/23/13，`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`）、`gate_eval_v35.json`（A_v6 全过）、`PROVISIONAL_RESULT_V35.md`、`USER_REVIEW_V35.json`；`GOLD_AUDIT_ADDENDUM_V35.md` 单列两条 StarCoder 回指歧义；`HUMAN_BLIND_REVIEW_PLAN_V35.md` + `human_blind_sheet_v35.csv` 补 P6 盲标方案（未执行） |

> 备注：表中「已完成」指该阶段产物与结论已落档冻结；不代表对应门禁已通过。v3.3 为 `PROBE_ONLY` 收口，v3.4 为 provisional `PASS`（非人工 gold 验收），v3.5 为用户验收的 `effective=true`（human-reviewed AI gold）；三者均不构成 `report_citation_support` 升级为 `MEASURED` 的最终结论。
