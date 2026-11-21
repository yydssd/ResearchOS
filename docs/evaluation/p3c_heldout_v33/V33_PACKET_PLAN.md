# P3c held-out v3.3 构建计划

目标：在**全新题材**的 12 篇 OA 论文上重建 180 条 claim（V=100 / N=80），由用户本人盲标 80 条 N，再用**已冻结**的 `strict-a-v5` 做正式复验，替代在 v3.2 那 60 条上的 post-hoc 结论。

## 0. 已冻结的前置

| 项 | 值 |
|---|---|
| 判官 prompt | `strict-a-v5`，sha256 `434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591`，14864 字符 / 165 行 |
| diff | `docs/evaluation/p3c_heldout_v3/probe_v33/prompt_v5.diff`，sha256 `9b5c527331a180f1e1098c3825220587ac2f244963b47b9105d7c8a8f17b8c74` |
| 冻结记录 | `prompt_v5_frozen.json`（标注前生成；冻结后不改） |
| 门禁阈值 | 沿用 `gate_policy_proposal.md`，不改 |
| effective gold | `probe_v33/labels_effective_v33.json`，25/18/17，含用户确认的 017:04 纠正 |

## 1. 流程与顺序（严格串行）

1. **种子**：12 篇新论文，跨领域、OA、有数值结果、标题形态搭配（≥5 含方法缩写 / ≥4 不含）。
2. **题材去重审查**（独立子 agent）：核对 12 篇与 v3.2 十篇、v2 五篇、dev-83 零复用；核对题材不落在"去雾/复原/去雨/去噪/超分/低光"组；核对领域真正分散。
3. **claim 写作**：3 个子 agent 各 4 篇，按 `BUILD_SPEC_V33.md` 产出 180 条 + figure_table。
4. **装配**：合并、排序、生成 packet.json / build_summary_v33.json / 盲标 CSV / 标注说明。
5. **泄漏与配额审查**（独立子 agent）：配额精确、三路零重叠、盲表无泄漏、V 层逐字、截图齐全、prompt 冻结哈希一致、用户文件零改动、无密钥。
6. **停点**：交付盲标表，等用户标 80 条。**无 gold 不跑正式判官**。

## 2. 配额分配（三个写作 agent）

| 写作 agent | 论文 | V | natural | scope | alias_swap | alias_control | number_swap | caption | trade-off | 合计 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 4 | 33 | 13 | 3 | 2 | 1 | 3 | 2 | 2 | 59 |
| B | 4 | 33 | 13 | 3 | 2 | 2 | 3 | 2 | 2 | 60 |
| C | 4 | 34 | 14 | 4 | 2 | 1 | 2 | 2 | 2 | 61 |
| **合计** | **12** | **100** | **40** | **10** | **6** | **4** | **8** | **6** | **6** | **180** |

`alias_control` 只允许落在 `title_contains_abbrev=false` 的论文上（A、B、C 分配时按种子清单实际形态调整，但总数 4 不变）；`alias_swap` 只允许落在 `title_contains_abbrev=true` 的论文上。

## 3. 每篇论文的产出形态

- V 句：从 `result_sentences` 取，claim=evidence 逐字，≥15 词。
- natural：报告口吻改写结果句（数字/实体不动）。
- hardcase：按类型注入单一缺陷，`context_sentence` 保留原句，`evidence_text` 逐字。
- figure/table：每篇至多 1 条，总计 ≥4；claim_text=null，附页截图。

## 4. 风险与预案

| 风险 | 预案 |
|---|---|
| 12 篇凑不够 180（某些论文素材句不足） | 允许扩到 14 篇，但 V/N 数量与配额不变；不得降指标 |
| 新 claim 与旧 packet 归一化后撞句 | 换句或换论文；校验脚本红灯即返工，不放宽 |
| 某论文 PDF 闭源/扫描版 | 淘汰并补一篇，记入 `SEEDS_V33.md` 淘汰记录 |
| `alias_control` 论文标题其实含缩写 | 换到标题不含缩写的论文；对照组合法性优先 |
| 用户标完发现问题 | 作废整批重建，不改 packet 迁就判官 |

## 5. 验收清单（提交前必须全绿）

- [ ] 180 = 100 V + 80 N；natural 40；hardcase 40，六类配额精确。
- [ ] 三路零重叠：claim_text 归一化、evidence_text 归一化、evidence_id 命名空间。
- [ ] V 层 claim 与 evidence 归一化后完全一致；全部 evidence 在全文 `find == char_start`。
- [ ] 盲表 80 行、乱序、无 slice/hardcase_type/期望标签、label 与 notes 为空。
- [ ] figure_table ≥4，截图文件存在。
- [ ] `prompt_v5_frozen.json` 哈希与 live prompt 一致。
- [ ] 用户原文件（两套 annotation sheet、labels_user、v3.2 packet）sha256 零改动。
- [ ] 新增文件无密钥；测试通过。

## 6. 停点与入口

用户标注入口：`docs/evaluation/p3c_heldout_v33/annotation_sheet_n_v33.csv`（80 行，`label` 列填 `supported` / `partial` / `unsupported`，`notes` 可选）。标完后运行正式判官（A v5 主判 + A V2 配对），再按门禁判定。

## 7. 审查结果（2026-11-21）

- 种子独立审查 `SEED_AUDIT_V33.md`：**SEEDS ACCEPTED**，0 blocking；12 篇与三套旧 packet 标题/方法名/arXiv ID/作者线四路零复用；12 个不同任务形态；OA 与 PDF 指纹全部对齐；221 句全量 `find==char_start`，抽 36/36 保真。非阻塞 6 条（3 句缺陷句已在写作时禁用：swin 20457–20503 / 22689–22737、codet5 33155–33304）。
- packet 独立审查 `PACKET_AUDIT_V33.md` / `packet_audit_v33.json`：**PACKET ACCEPTED FOR BLIND LABELLING**，0 blocking。180 = 100+80，六类配额精确；盲表 80 行无泄漏、无预填、乱序（相邻同类型 23 对 vs 随机期望 23.3）；三路（dev-83/v2/v3.2）claim 与 evidence 归一化重叠均为 0，旧 id 零撞；全量 186 条逐字命中；20 条 hardcase 缺陷语义 20/20 PASS；6 条 alias_swap 全在含缩写标题、4 条 alias_control 全在不含缩写标题；6 张截图目检非空白；用户 4 个受保护文件与 HEAD `d3e495a` 内容零差异；prompt 冻结哈希与 live 一致；密钥 0 命中。
- 非阻塞观察项（不影响盲标，正式判官前可处理）：`evidence_id` 两种等价归一化口径（129 删标点 / 51 标点转空格，0 重复）；`v33:ft:gaussian-splatting:01` excerpt 尾部 24 字符未覆盖且无省略号（该条不进 80 行盲表）；v3 目录字节差异仅 CRLF/LF；9 条 natural 的数字差异均为"数字→单词/图表编号脱落"，无实测指标被改；2 条 `scope_widen` 顺带脱落引导句指标（数字与实体未改）。
