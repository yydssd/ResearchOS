# P3c Held-out v3（W3b 非逐字富集）

本批为 10 篇新论文（`aioir_011`–`aioir_020`）的 report-level claim。

- 语料：10 篇 arXiv OA PDF，task JSON 钉 sha256；PDF 本身不进 git。
- 生成：每篇一次 Supervisor run（extractive 报告 + 一次 LLM synthesis）。
- 去重：对 dev-83 与 held-out-v2 双路去重（归一化 claim_text OR evidence_id）。
- 分层：`V` = claim 与 evidence 归一化逐字相同且无 correction/retract 注释；`N` = 其余。
- `N` 内再分 `natural`（自然 LLM 改写，测 specificity）与 `hardcase`（受控改动一个数字/实体/范围/限定，测 minority recall）。`slice` 只在 packet 中，标注表不显示。
- 表/图数据转储从 N 文本层移出，标 `null`，单独进 `figure_table.json` 与 `FIGURE_TABLE.md`（含 PDF 页面截图）。
- `annotation_sheet_prefilled.csv` 将 V 层 100 条预填 `supported`（短路结果），N 层 60 条留空；实际只标 N 层。
- `annotation_sheet_n.csv` 是只含 60 条 N 的标注表；`ANNOTATION_GUIDE.md` 给出四类口径与盲标约束。

- 原始唯一：250；V=189，N=61。
- 风险候选：104。
- 目标：V=100，N=60（v3.2 实际 29 natural + 24 复用旧 hardcase + 7 新增 hardcase；7 条 table/figure `null` 另列）。

## v3.1 / v3.2 修订（第一遍标注后）

第一遍 60 条 N 标签为 40 supported / 6 partial / 7 unsupported / 7 null。据此：

1. 7 条 `null` 全部是表格转储；移到 `figure_table.json`，并在 `FIGURE_TABLE.md` 中逐条附 PDF 页面截图。
2. v3.1 曾把 31 条 hardcase 全部重建为结果句数字/实体/范围替换，去掉 `For every image restoration task` 模板；这要求重标 31 条。
3. v3.2 改为复用第一遍 md 里的 **24 条文本 hardcase 标签**（12 supported / 6 partial / 6 unsupported），只补 **7 条新增 hardcase**。因此 60 条 N 中 53 条已有标签，只有 7 条待标。
4. 代价：复用的旧 hardcase 中 **12/24 已标 hardcase 被判 supported，hardcase supported rate = 50.0%**；把 7 条未标按非 supported 计入时全量下界仍 12/31 = 38.7%。按预注册门禁已触发 `PROBE_ONLY`；本批不能作为 PASS 证据，只作判官诊断。

当前 canonical 文件：`packet.json`（v3.2）；`packet_v1.json` 与 `packet_v31.json` 仅作溯源，不再用于门禁。`build_summary_v3.json` 记录 v3.2 计数与 hash。待标文件是 `annotation_sheet_new7.csv` / `.md`；完整 N 表是 `annotation_sheet_n_v3.csv`（53 条已预填）。

配套文件：`ANNOTATION_GUIDE.md`（只标 N 60 条）、`gate_policy_proposal.md`（预注册门禁，待签字）、`SEEDS.md`（10 篇种子与成本）。

## v3.2 执行结果（2026-11-20）

完整报告：`CALIBRATION_REPORT_V32.md`。要点：

- V 层 100/100 逐字短路通过；N 层 60/60 已标（41 supported / 9 partial / 10 unsupported）。
- A V2 44/60、κ 0.5533、specificity 1.000、supported recall 28/41、partial 8/9、unsupported 8/10、balanced 0.7906；A v3 42/60；B 35/60。
- 机械门禁：`probe_v32/gate_eval_v32.json` -> `PROBE_ONLY`；触发项为 hardcase supported 13/31 = 41.9%、minority 19 < 20、A V2 balanced 0.7906 < 0.85。
- `probe_v32/gold_audit_v32.md` 列出 15 条 `supported` 与 evidence-only 规则不一致的候选（12 hard + 3 natural）；未自动改标。若按候选修正，gold 变为 26/18/16，hardcase supported 13/31 -> 1/31。
- A v4（`strict-a-v4`）为 post-hoc 候选；当前 gold 40/60，候选修正 gold 52/60 且指标过阈值，但不得作为本批门禁证据，只能在全新 v3.3 packet 复验。

## v3.2 复核（2026-11-20，待用户确认）

15 条「当前 supported 但可能与 evidence-only 规则不一致」的候选已做独立双审 + 裁决，全部落在新文件里，**既有标签一个未改**：

- `probe_v32/audit_15/`：盲包（只给 claim/evidence/excerpt）、输出 schema、两路互不可见的审计产物。
- `probe_v32/AUDIT_15_V32.md` / `audit_15_v32.json` / `audit_15_disagreements.json`：两路 14/15 一致，唯一分歧 `012:04` 裁为 partial；裁决分布 0 supported / 9 partial / 6 unsupported（`PROPOSED_AWAITING_USER_CONFIRMATION`）。
- `probe_v32/labels_proposed_v32.json`：proposed gold（26 supported / 18 partial / 16 unsupported），45 条继承用户 gold，15 条替换；`effective=false`。
- `probe_v32/rescore_audit_v32.md` / `rescore_audit_v32.json`：两套 gold 分别机械复判，**均为 `PROBE_ONLY`**。当前 gold 仍由 hardcase 13/31、minority 19、A V2 balanced 0.7906 触发；proposed gold 下结构项转为达标（hardcase 1/31、minority 34），但 A V2 supported specificity 31/34 = 0.9118 < 0.95 仍触发。A v4 仍为 post-hoc 诊断，`gate_eligible=false`。

## v3.3 候选：范围守恒 prompt（2026-11-21，post-hoc，未生效）

- `probe_v33/V33_SCOPE_PROMPT_PLAN.md`：`strict-a-v5` 在 A v4 之后**纯追加**（+64 行、0 删除）双向范围守恒 + 单一身份锚（标题只解析指代），prompt sha256 `434aee46…20773591`。
- 60 条 post-hoc 回归（proposed gold）：A v5 **55/60**、κ 0.8726、balanced 0.9085、specificity **34/34**；3 条目标 `012:01`/`012:03`/`017:01` 由 supported 修正为 partial；**over_fire 0**。同 prompt 重跑两遍 58/60 一致（翻转 `018:05`、`020:05`，partial↔unsupported 边界）。
- 关键发现：`017:04` 并非“实体正确”——标题是 HINet、`NAFNet` 全 packet 只在该 claim 出现、证据用 “our model”，实为**第 16 条 gold 候选**（敏感性 25/18/17 下 A v5 56/60、specificity 35/35）。
- `probe_v33/fresh_v33_requirements.json`：fresh v3.3 packet 最小复验要求（V=100 / N=80、hardcase 40 且含指代对照组、阈值原样、gold 由用户盲标、prompt 先冻结、A V2 同 packet 配对对照）。
- 本批仍为 **post-hoc 候选**：不得宣布 PASS，不得当门禁证据；`017:04` 归属与是否冻结 prompt 需用户拍板。

## 口径

- V 层由确定性 verbatim 短路直接判 supported，只作 specificity sanity；若人工判出非 supported，说明短路规则有漏。
- N 层全部交判官；本批的门禁只使用 N 层 per-class recall / balanced accuracy，不使用混合 160 条的单一 κ。
- 本包不含任何判官预测或人工标签；标注完成前不得用于门禁。

## 复现

```
PYTHONPATH=src python scripts/p3c_heldout_v3_build.py analyze
PYTHONPATH=src python scripts/p3c_heldout_v3_build.py build --allow-shortfall
```

短欠说明：无。
