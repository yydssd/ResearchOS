# 标注记忆 · 载体与协作方式（v3.5 起）

本文件记录**可复用的标注载体与协作流程**，是方法记忆，不是结果记录。一次性数字（agreement/κ/counts）一律写进各批 `scoring_*.json`，此处只引用指针，避免两处数字漂移。

---

## 1. 为什么用自包含 HTML，而不是 CSV / 纯 MD

历史教训（本项目已实际踩过）：

- **CSV**：88 行 × 8 列，填写易串列、易被另存为 xlsx、回收要做列级机检；且表格/脚注类判断在纯文本窗口里看不见证据位置。
- **纯 MD**：可读性好，但 88 条 × 900 字符冻结窗口仍需人工另开 PDF 翻页；截图、页码、锚点与作答不在同一屏。
- **自包含 HTML 单文件**：把 claim、evidence、冻结窗口、PDF 页码+锚点+红框截图、±3000 字符扩展窗口、全文、规则与训练示例放在同一屏；点选作答，导出结构化 JSON 供机检。

2026-11-27 实测（`A2.html`/`B2.html`，19.2MB）：88 卡片、88 图、88 红框、零控制台错误；导出 JSON 回收后与已回收 CSV 逐字节一致；sha 不符、缺标签、非法标签均被拒绝。

---

## 2. 载体规范（冻结列只读）

- **生成器**：`reports/p3c-human-blind-v35/build_html_v35.py`；`--variants AG1,AG2,AG3` 生成 N 份代理副本。
- **页面图**：按 `(slug, page)` 去重（88 条 → 51 页），宽 1400px、WebP q80；红框用**百分比 overlay**绘制，放大不失真。
- **四层材料**（每条的阅读深度递增）：
  1. 冻结窗口（约 900 字符，原样，不重写）；
  2. 原文定位与截图：PDF 页码 + 证据锚点句 + 该页红框图（点击放大）；
  3. 扩展上下文：证据前后约 3000 字符；
  4. 全文：12 篇解析全文（`[[PAGE n]]` 页标记，可 Ctrl+F）+ arXiv 链接。
- **作答区**：三分类点选 + `notes` + `cannot_determine` 勾选；localStorage 自动保存（键含 `WHO` 与冻结表 sha 前 8 位，换机用导出/导入迁移）。
- **导出 schema**（`ros-human-blind-v35-answers-1`）：

```json
{"schema":"ros-human-blind-v35-answers-1","sheet_sha256":"<冻结表 sha>","annotator":"AG1",
 "exported_at":"…","filled":88,"answers":{"HB-001":{"label":"supported","notes":""}}}
```

- **回收**：`md_sheet_tools.py collect-answers --json <answers.json> --out <csv>`。
  关键设计：**六个冻结文本列一律取自冻结件，不从作答文件读取**——作答方结构上无法篡改正文，只需对 label/notes 负责。schema 不符、sheet sha 不符、缺标签、非法标签一律硬拒绝。

---

## 3. 子代理协作（N=3，可扩）

1. **一份副本一个代理**：`AG1.html` / `AG2.html` / `AG3.html`，嵌入材料字节相同，仅 `WHO` 标识不同 → localStorage 键不同、导出文件名不同（`AG1_answers.json`…），三人产物互不覆盖。
2. **输入隔离**：每份副本自包含，不附仓库路径。代理不得读取 `labels_*` / `judge_*` / `score_*` / `gate_*` / addendum / 分布统计 / 其他代理产物。
3. **产物落盘**：`reports/p3c-human-blind-v35/agents/AGx/AGx_answers.json`（坐标与原始副本一并留存 sha）。
4. **汇总比对**：三份 JSON 逐条比对 → 生成**差异表**（只列不一致行，含三方标签与各自理由）→ 人工**只审差异**；一致行记为 consensus，**不称人工复核**。
5. **分歧裁决**：逐条给理由，采纳或回落二选一；裁决结果随标签包一起冻结。

**派发机制（平台约束）**：本环境**每次用户请求只能创建 1 个 organizer**，多代理必须由多轮请求依次派发。绝不能让同一个代理产出两份及以上标注——那会破坏独立性，等于自评；审验（reviewer）也不得由标注代理兼任。

---

## 4. 状态与边界（硬约束）

- **3 个子代理 ≠ 3 名真人**：`human_blind=false`，标签包内禁止出现 `HUMAN_BLIND` 标记。
- 只有 `USER_REVIEWED_LLM_TRI_AGENT_GOLD` 且 `user_confirmed=true` 才允许 `effective=true`（`scripts/score_llm_tri_agent_v35.py` 有硬守卫，其它组合拒绝写出）。
- 不得与 v3.3 人工 gold 合并或等价（`comparable_to_v33_human_gold=false`）；P8 不因本类批次升级。
- **人工审验量必须如实披露**：只审了分歧就写“只审分歧”，不得表述为“全量人工复核”。报告须给出「分歧条数 / 人工实审条数 / 一致条数」三个数。
- **同族模型相关性高**：v3.5 实测三方完全一致 60/80；本会话 dry-run 中两路 AI 曾 88/88 全同。因此“差异人工审”的样本量可能极小，必须写清实际审了几条，不能把 consensus 当作人工证据。

---

## 5. v3.5 已执行批次（事实指针）

**2026-11-28 更新：v3.5 已实际完成第二轮独立复跑，并取代第一轮成为唯一 canonical。** 本节原"不重跑"的结论已被用户在 2026-11-28 的决定推翻（原因：复跑批经原文核验纠正了实体主语与对象被换等硬错，且明确只保留一个 canonical；见 `llm_tri_agent/README_protocol_boundary.md` §9）。

### 现行 canonical（2026-11-28 起）

| 项 | 值 |
|---|---|
| 标签包 | `reports/p3c-human-blind-v35/agents/pack/labels_llm_tri_agent_v35_effective.json` |
| sha256 | `c15c9db4d112aff88856f7cb4a9b2c9ae0d3f3f44309135c336b600024ff274f`（脚本原样 `e6753235…` + 用户审验 attestation + 复现探针块） |
| 状态 / effective / user_confirmed | `USER_REVIEWED_LLM_TRI_AGENT_GOLD` / `true` / `true` |
| 三方完全一致 | 78/88 = 0.8864（唯一 71/80） |
| 两两 κ（A-B / A-C / B-C） | 0.8863 / 0.9068 / 0.8323 |
| 分歧 / 用户裁决 | 10 行（9 唯一 + 1 副本）；用户裁 9 条、6 条改判多数 |
| 80 唯一 claim 终态 | supported 39 / partial 13 / unsupported 28 |
| 人工实质审阅 | **9 个唯一 claim**（不得表述为 88 条人工复核） |
| 复现探针（2026-11-28） | 30 条匿名重测 19/30、κ **0.4608**（<0.6）；3 条与本人书面裁决相反；只能表述为“三代理 consensus + 用户签核”，不得表述为“可复现人工审验” |

### 第一轮批次（已降级留存）

`docs/evaluation/p3c_heldout_v35/llm_tri_agent/`（A/B/C 独立 + D 审验）：

| 项 | 值 |
|---|---|
| 行数 / 唯一 claim / 重复组 | 88 / 80 / 8 |
| 三方完全一致 | 66/88 = 0.7500 |
| 两两 κ（A-B / A-C / B-C） | 0.7023 / 0.6166 / 0.8643 |
| 分歧行 | 22（20 唯一 + 2 重复副本） |
| D override | 1 条（HB-014 partial→unsupported） |
| 用户终审 | accept 1 / reject 0 |
| 状态 / effective | `SUPERSEDED_LLM_TRI_AGENT_GOLD` / `false`（2026-11-28 起） |
| 80 唯一 claim 终态 | supported 44 / partial 24 / unsupported 12 |

两轮 80 唯一 claim 有 **24 条标签不同**；取用时必须按显式路径引用现行 canonical，不得按 `status=effective` 扫描目录。

---

## 6. 复用清单

```powershell
# 1) 生成 N 份代理副本（自带冻结列回读核验）
& D:\Anaconda\python.exe reports\p3c-human-blind-v35\build_html_v35.py --variants AG1,AG2,AG3

# 2) 回收单份作答（文本列取自冻结件）
& D:\Anaconda\python.exe reports\p3c-human-blind-v35\md_sheet_tools.py collect-answers `
  --json "AG1_answers.json" --out "reports\p3c-human-blind-v35\agents\AG1\annotator.csv"
```

**转换器已补（2026-11-28）**：`reports/p3c-human-blind-v35/build_score_pack.py` 把 `AGx_answers.json`（HTML 导出）转成 `agent_A/B/C_labels.json`（`p3c_v35_llm_tri_agent_labels_v1`，含 `source_sheet_sha256` / `packet_sha256` / 逐条 reason；理由为空时显式写"未附具体理由"）；同时把人工差异裁决写成 `reviewer_D_labels.json`（`decision=override/follow_majority`）。packet 用 88 条版 `docs/evaluation/p3c_heldout_v35/work/llm_tri_agent/packet/judge_A.json`（sha `c623279a…`），**不是** 180 条的 `packet.json`（后者会被 `_validate_packet` 拒）。产物在 `agents/pack/`，已跑通 `score_llm_tri_agent_v35.py`，状态停在 `LLM_TRI_AGENT_REVIEWED_PENDING_USER`。

---

## 7. AI 标注前置：全文预读（2026-11-28）

用户明确要求：**只要使用 AI 标注，必须先让 AI 读完整篇论文再开标**；只给 claim + evidence 句会导致实体/条件误判（v3.5 的 StarCoder↔StarEncoder、mask pairs↔prompt pairs 均属此类）。

- 强制顺序：读完全文 → 产出 `paper_fact_card`（方法名/模块名、实验模型、数据集、比较基线、关键表号、"we/our model" 指代）→ 才允许标该篇。
- 全文只用于解析指代、确认条件与基线、核对数字来源，并可补足条件、限定、机制与范围；**不得**用全文别处的结论替代 evidence 句对 finding 的支持（2b 证据错位）。
- 三代理各自独立读、各自产出 fact card，不得共享或复用他人的阅读结果。
- 标注 JSON 必须带 `paper_read: true`、`fact_card` 路径、`rule_step`（命中第几步）、`evidence_quote`（证据原词）；缺一项拒收。
- 规则全文：`docs/evaluation/p3c_heldout_v35/v36_protocol/BOUNDARY_RULES_v36_final.md`；操作流程：`AI_ANNOTATION_SOP_v36.md`。复现清单：`REPRO_MANIFEST_v36.md`。

---

## 8. 变更记录

- **2026-11-27** 建立。用户要求在 v3.5 标注收口中固化「HTML 载体 + 三份副本 + 子代理独立标注 + 人工只审差异」方式；同时据此确认 v3.5 已有等价批次，不再重跑。
- **2026-11-29** 定义纠正为 **`claim = evidence + context`**；§7 区分「上下文可补条件/机制/范围」与「不得用全文别处结论替代 evidence（2b）」，规则指针改到 `BOUNDARY_RULES_v36_final.md`。13 条 context 人工裁决（U7/P4/S2，含 6 条 owner 采纳 AI overwrite）与 rev3.1 基准见 `calibration/v2/adjudication/`、`_v36_expect_rev3.json`；13 条三代理验证在 60% 收口，仅 AG3 落盘，不纳入结论。