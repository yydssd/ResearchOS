# P1 全文复核：为什么不再让真人看 900 字窗口

日期：2026-11-23

## 问题

上一版 `p1-support` 把每条 claim 的 `source_excerpt` 构造成 evidence 前后约 900 字的窗口。对只靠一句摘要或一行表格就能判断的 claim，这个窗口够用；但对依赖全文设定、表格列头、脚注、附录或相邻段落的 claim，窗口不足以判断。

这直接导致两个后果：

1. 真人盲标看到的上下文和判官一样少，无法可靠判断“全文是否支持”；
2. A_v6/A_v2 的分歧里有相当一部分不是语义分歧，而是窗口截断造成的假分歧。

因此，23 条人工盲表不再作为主审验材料。正确做法是让 AI 读完整解析论文后再标；本复核就是这条路径。

## 输入

- 175 条 report claim：ResearchOS 60、Baseline A 60、Baseline B 55。
- 按 `(task_id, source_title)` 聚合为 **15 个 source 组**；每组只放一次完整解析正文，组内 claim 一次判完。
- 全文来源：ResearchOS 用 `source_local_path`，Baseline 用 benchmark task 的 source 解析结果；每组正文 48,998–88,424 字符。
- 判官模型：`deepseek-flash`；两套冻结 prompt：A_v6（主判）与 A_v2（敏感性）；temperature 0。
- 输入把 `source_excerpt` 设为整篇解析正文，`claims` 数组列出该来源下的所有 claim；prompt 明确要求先读完整正文。

## 结果

| 系统 | n | 全文 A_v6 | 原 900 字 A_v6 | 全文 A_v2 | 原 900 字 A_v2 | 全文 A/B 一致 |
|---|---:|---:|---:|---:|---:|---:|
| ResearchOS | 60 | **95.0%**（57/60） | 93.3% | 88.3% | 93.3% | 54/60 |
| Baseline A | 60 | **93.3%**（56/60） | 90.0% | 93.3% | 71.7% | 60/60 |
| Baseline B | 55 | **98.2%**（54/55） | 89.1% | 100.0% | 94.5% | 54/55 |

- 全文 A_v6 Wilson 95% CI：ResearchOS [86.3%, 98.3%]、Baseline A [84.1%, 97.4%]、Baseline B [90.4%, 99.7%]；三组仍大量重叠，不能写“ResearchOS 引用更正确”。
- A_v6 相对 900 字窗口改变：ResearchOS 3/60、Baseline A 6/60、Baseline B 7/55。
- A_v2 相对 900 字窗口改变：ResearchOS 5/60、Baseline A 19/60、Baseline B 3/55；Baseline A 的 A_v2 支持率从 71.7% 升到 93.3%，说明旧窗口对 A_v2 的误判更明显。
- 原 23 条 excerpt 异议在全文下 **23/23 一致**：22 条 supported、1 条 partial（`CSD-001`）。旧 23 条分歧主要是上下文不足，不是稳定的语义分歧。

## 5 条抽查与截图材料

为了让用户只抽查少量样本，另做了一个**分层、非随机**的 5 条包，覆盖：旧异议仍 partial、旧异议变 supported、unsupported→supported、supported→unsupported、supported→partial（脚注）。每条附完整解析论文 Markdown；表格/图表类 claim 另附**原 PDF 页面截图**（300 dpi，红框标关键证据），而不是让真人从解析文本里猜表头/脚注。

- 文本版：`reports/full-paper-test-llm/p1-support-fulltext/spotcheck-5/spotcheck_5.md`
- 截图版（表格/图表直接看原页面）：`reports/full-paper-test-llm/p1-support-fulltext/spotcheck-5/spotcheck_5_screens.html`（1400px 宽屏、点击截图看原图、每条附整页上下文）
- 截图：`spotcheck-5/shots/S01_adsm_table4.png`、`S02_uniuir_table3.png`、`S03_sasformer_fig1.png`、`S04_adsm_title_abstract.png`、`S05_lerf_table6_footnote.png`
- 这 5 条只校准抽查样本，不用于估计 175 条总体支持率，也不升级主指标。
- **用户回填（2026-11-24）**：S01/S02/S03 判 `supported`，S04/S05 判 `unsupported`。其中 S04 与 A_v6 一致；S05 按“脚注 5 明确称 [100] 的 23.04 为 incorrect”判 `unsupported`，脚注的 Google Drive 更正值在当前环境连接超时，未取到真实数值。AI 原标签保留，不覆盖，只记录人工裁决。

## 第二批：16 条改判全检

第一批 5 条只覆盖了 A_v6 全部 16 条改判中的 3 条。为了把“全文到底改了哪些、改得对不对”一次看完，另建了 16 条改判全检包：

- 文本版：`reports/full-paper-test-llm/p1-support-fulltext/spotcheck-changes/change_audit.md`
- 截图版：`reports/full-paper-test-llm/p1-support-fulltext/spotcheck-changes/change_audit_screens.html`（1400px、截图优先、完整上下文可折叠、判定已回填）
- 审计结论：`reports/full-paper-test-llm/p1-support-fulltext/spotcheck-changes/change_audit_review.md`（机器可读版 `change_audit_review.json`）
- **用户回填（2026-11-24）**：16 条全部判定。与 A_v6 全文标签 **14/16 一致**，2 条不一致：`C02`（A_v6 `unclear` / 用户 `supported`）、`C08`（A_v6 `partial` / 用户 `unsupported`）。12 条“上调”全部被接受；4 条“下调”中 2 条被接受（`C06`/`C16`），2 条有分歧（`C02`/`C08`）。
- 计数：strict supported 12/16（75.0%）→ 13/16（81.3%）；lenient（supported+partial）14/16→14/16；原始一致率 87.5%，PABAK 0.75，κ 0.667（标签偏斜，仅参考）。这 16 条与旧 900 字窗口标签只有 1/16 一致，与全文标签 14/16 一致。
- `C02` 的根因是句子切分在 `Fig.` 的句点后误断，丢了 `Fig.` 和主语，不是证据不足；`C08` 的根因是脚注 5 明确称 `[100]` DeepUPE 的 23.04 为 incorrect，整句比较失效；`C13` 的证据是负向/反事实句，用户虽判 `supported`，仍列入残余风险。
- 这是**改判全检**，不是随机抽样；不能用来估计 175 条总体支持率，也不能替代 30–50 条真人盲标校准。

## C02 / C08 修复复核（2026-11-24）

- **C02 代码修复**：`src/research_os/research/evidence_extractor.py` 的 `sentence_spans` 原来在 `Fig.` 的句点后断句，把 “Further evidence … in Fig. 11, which demonstrate …” 切成以 “11, which…” 开头的残句。现在 `Fig.` / `Table` / `Eq.` / `Sec.` / `e.g.` / `i.e.` / `et al.` 等缩写不再触发断句。回归测试 `tests/unit/test_evidence_offsets.py` 与 `tests/unit/test_report_ledger_metrics.py` 共 21 passed；3 个 P8 golden 回归也通过；全量 pytest exit 0。数字残句分类规则未改，避免把 “1, an image…” 这类正常句误判为 `TRUNCATED`。
- **实际抽取验证**：`reports/bench-p8-round2/bench.db` 的 `chunk_0ddef155236d`（`sv_bfcdaff7f7c5`）经 `HeuristicEvidenceExtractor` 抽取，C02 目标句 chars 0–145，`chunk.text[start:end] == text`，同一 chunk 数字逗号残句 0 条。说明修复在真实抽取路径生效，不只是单测；历史 packet 不会被自动改写，需下次重新 ingest 才生效。
- **影响面（离线）**：15 个 source group、175 条 claim 上，旧切句会误断的缩写边界 988 处；其中紧跟缩写边界的数字逗号残句 175 条，全部被合并回完整句；但 claim evidence 只有 C02 这一条受影响。明细见 `reports/full-paper-test-llm/p1-support-fulltext/fix_abbreviation_impact.md` / `.json`。
- **C02-FIX**：补回完整句后，A_v6/A_v2 均判 `supported`；旧 `C02` 的 `unclear` 是残句伪影，不是模型分歧。
- **C08 拆分**：`C08A`（MIRNet 23.73 dB）A_v6/A_v2 均 `supported`；`C08B`（优于 DeepUPE 23.04 dB）A_v6/A_v2 均 `partial`，严格人工口径应为 `unsupported`，因为脚注 5 否定比较基线。
- 修复项不进入 175 条分母，也不改变 `report_citation_support=NOT_MEASURED`；产物 `spotcheck-changes/fix/fix_review.md` / `.json`、`fix_items.json`、`labels_a_v6.json` / `labels_a_v2.json`、`raw_a_v6.jsonl` / `raw_a_v2.jsonl`。
- **C02-only 敏感性（保留 175 分母）**：只把 C02 换成完整句并采用 `C02-FIX`，A_v6 strict 167/175（95.4%）→168/175（96.0%），ResearchOS 57/60（95.0%）→58/60（96.7%）；A_v2 原本已 supported，维持 164/175（93.7%）。这是敏感性预览，不是新的官方分数；C08 未拆、分母未改。详见 `reports/full-paper-test-llm/p1-support-fulltext/sensitivity/support_score_c02_corrected.md` / `.json`。

## v2 修正 packet 重跑（2026-11-24）

C02 换完整句、C08 一拆二后，重建了独立的 176 条 v2 packet，并按同一冻结 prompt 重跑 A_v6/A_v2：

- v2 实际：A_v6 **169/176（96.0%）**、A_v2 **169/176（96.0%）**；A_v6/A_v2 一致 172/176（97.7%），κ 0.703。
- 分系统：ResearchOS 57/60（95.0%）两边；Baseline A 58/61（95.1%）/ 57/61（93.4%）；Baseline B 54/55（98.2%）/ 55/55（100.0%）。
- C08A 两边 `supported`；C08B 两边 `partial`（严格人工口径 `unsupported`）。
- **漂移警告**：174 条共有 claim 中 7 条标签变化，其中 5 条所在 group 的 packet 没改，属于重跑噪声。按“v1 其他标签 + C02/C08 修正”的修复-only 口径，A_v6 169/176（96.0%）、A_v2 165/176（93.8%）；v2 实际 A_v2 的 +4 条来自漂移，不是修复本身。
- **稳定性复查**：重跑 3 个未改 group / 48 条，v2 vs repeat 的 A_v6 变化 2 条、A_v2 变化 0 条；repeat 校正后 A_v6 **167/176（94.9%）**、A_v2 **169/176（96.0%）**。A_v6 的 96.0% 不稳定；A_v2 的 96.0% 稳定，但相对 v1 的 4 条偏移是持续性的模型状态差，仍不能归因于 C02/C08 修复。
- v2 是独立候选 packet，不替换 v1 官方 175 条分数；`report_citation_support` 仍是 `NOT_MEASURED`。产物 `reports/full-paper-test-llm/p1-support-fulltext-v2/support_score_v2.md` / `.json`、`groups_v2.json`、`v2_diff.md`、`repeat_drift/repeat_comparison.md` / `.json`。

## v2.1 C08B 明确否定规则（2026-11-24）

只补 C08B 的锚点证据脚注后，A_v6/A_v2 仍判 `partial`，因此继续修了任务级全文判定补丁，冻结的 A_v6/A_v2 基础 prompt 未改：

- 单一核心断言若依赖原文明示 `incorrect` 的数值，判 `unsupported`；复合句或多值表格只有一部分被否定时仍判 `partial`。
- 只重跑 LERF **1 组 / 29 条**，其余 147 条沿用 v2。C08B 在两个判官下均为 **`unsupported`**；`ROS:report:aioir_004:09` 在 A_v2 从 `supported` 降为 `partial`，A_v6 保持 `partial`。
- 两条 KinD 3.27 dB 有效、DeepUPE 0.69 dB 无效的复合 claim 均保持 `partial`，初版过严规则已弃用。
- 仅 C08B 修正时 strict 不变（A_v6/A_v2 均 169/176，96.0%）；refined 合并口径 A_v6 **169/176（96.0%）**、A_v2 **168/176（95.5%）**。该下降来自同组表格 claim 的规则修正，不是全量重跑漂移。
- A/B 一致从 **172/176（97.7%）** 提升到 **173/176（98.3%）**，κ 从 **0.703** 变为 **0.793**。
- 产物 `reports/full-paper-test-llm/p1-support-fulltext-v2-1/support_score_v2_1.md` / `.json`、`groups_v2_1.json`、`v2_1_diff.md`、`refined/labels_a_v6.json` / `labels_a_v2.json`。v1 官方分数与 `NOT_MEASURED` 状态不变。

## 复现

```powershell
$env:PYTHONPATH='D:\ResearchOS\src'
python scripts\judge_p1_support_fulltext.py --profile both --timeout 300
python scripts\score_p1_support_fulltext.py
$env:PYTHONPATH='D:\ResearchOS\src;D:\ResearchOS\scripts'
python scripts\build_p1_fulltext_change_audit.py
python scripts\build_p1_fulltext_change_review.py
python scripts\judge_p1_support_fix.py --profile a_v6
python scripts\judge_p1_support_fix.py --profile a_v2
python scripts\build_p1_fulltext_fix_review.py
python scripts\audit_p1_abbreviation_impact.py
python scripts\score_p1_support_fulltext_c02_sensitivity.py
python scripts\build_p1_support_fulltext_v2.py
python scripts\judge_p1_support_fulltext_v2.py --profile both --timeout 300
python scripts\score_p1_support_fulltext_v2.py
python scripts\repeat_p1_support_fulltext_v2_drift.py --profile both --timeout 300
python scripts\build_p1_support_fulltext_v2_1.py
python scripts\judge_p1_support_fulltext_v2_1.py --profile both --out-subdir refined --timeout 300
python scripts\score_p1_support_fulltext_v2_1.py
```

产物：

- `reports/full-paper-test-llm/p1-support-fulltext/groups_manifest.json`
- `labels_a_v6.json` / `labels_a_v2.json`（175 条标签 + 完整 reason）
- `raw_a_v6.jsonl` / `raw_a_v2.jsonl`（30 个 group 原始响应与 token）
- `support_score_fulltext.json` / `support_score_fulltext.md`
- 判官调用：15 组 × 2 profile = 30 calls；prompt 632,156 tokens + completion 61,169 tokens = **693,325 tokens**
- v2 修正 packet：`p1-support-fulltext-v2/support_score_v2.json` / `.md`、`groups_v2.json`、`v2_diff.md`、`labels_a_v6.json` / `labels_a_v2.json`（176 条）
- v2.1 规则修复：`p1-support-fulltext-v2-1/support_score_v2_1.json` / `.md`、`groups_v2_1.json`、`v2_1_diff.md`、`refined/labels_a_v6.json` / `labels_a_v2.json`（LERF 29 条）
- 影响面 / 敏感性：`fix_abbreviation_impact.md` / `.json`、`sensitivity/support_score_c02_corrected.md` / `.json`

## 30 条单审阅者盲标（2026-11-24）

从 v1 175 条中排掉 16 条已人工审验的改判项，按 11 ROS / 10 BA / 9 BB 分层抽 30 条；纳入 4 条未暴露过的 `partial` 边界。审阅页内联完整论文全文，证据句高亮，可跳转 PDF 页；页面不显示系统名、模型标签和原始 item id。

**结果（用户口述全判 supported，助手原样落盘，未补写逐条理由）**：

- A_v6 exact **26/30（86.7%）**、PABAK **0.7333**；A_v2 **25/30（83.3%）**、PABAK **0.6667**。
- 4 条分歧全部是 A_v6 `partial` / 用户 `supported`：`P19`、`P26`、`P29`、`P30`。
- 分系统 vs A_v6：Baseline A 8/10、Baseline B 9/9、ResearchOS 9/11。
- 人工 30/30 单一 `supported`，Cohen's κ 公式值为 0，但标记 `NOT_INTERPRETABLE_CONSTANT_RATER`；本批只能看 exact 与 PABAK，不能把 κ 0 当成判官失效。
- 11/30 证据句与 claim 字面相同（全量 175 条中 60 条，34.3%）。按用户口径 `claim = context + evidence`，字面相同不是缺陷，可直接判 `supported`；评分把“证据句=claim / 独立”仅作描述性分层，不作扣分。
- 样本 0 条 `unsupported`，不能估计 A_v6 的假支持率；仍是单审阅者，不是 human-human gate，`report_citation_support` 保持 `NOT_MEASURED`。

复现：

```powershell
$env:PYTHONPATH='D:\ResearchOS\src;D:\ResearchOS\scripts'
python scripts/build_p1_human_review.py
python scripts/score_p1_human_review.py --labels reports\full-paper-test-llm\p1-human-review\p1_human_labels_p1-fulltext-human-30-v1.json
```

产物：`reports/full-paper-test-llm/p1-human-review/p1_human_review.html`、`private_key.json`、`private_sample_manifest.json`、`p1_human_labels_p1-fulltext-human-30-v1.json`、`human_review_score.json` / `.md`（本地 git 忽略）。

## 边界

- 全文是项目已解析的正文，不是原始 PDF 版面；表格列头、双栏顺序、图注仍可能有解析损失。
- 这是同一模型的两套冻结 prompt，不是独立标注者，也不是真人校准；`report_citation_support` 仍是 `NOT_MEASURED`，状态 `SCREENING_FULLTEXT_ONLY`。
- 本轮没有重做 wrong-evidence contrast；支持率不能单独当“引用正确率”。
- 23 条旧盲表保留为历史材料，不再要求真人逐条盲标；若后续要做人工校准，应直接给审阅者完整论文/全文 Markdown，而不是 900 字窗口。

## 剩余 3 条硬例裁决与 P1 收口（2026-11-26，HD-045）

离线盘点：175 条中 46 条已人工审验（30 盲标 + 16 改判），13 条硬例（任一全文判官非 supported）仅剩 3 条未裁，全部为 A_v6 `supported` / A_v2 `partial` 方向。用户选择「裁完 3 条硬例后收口」，不找第二审阅者、不再跑 API。

审验包 `spotcheck-hard3/`（全文 + 300 dpi 原 PDF 截图 + 整页上下文，格式沿 spotcheck-5）：

| sid | item | A_v6 | A_v2 | 人工 |
|---|---|---|---|---|
| H01 | ROS:report:aioir_001:02（+0.30 dB/−24.1% 未写 5D 设定，3D 仅 +0.10） | supported | partial | **unsupported** |
| H02 | ROS:report:aioir_001:10（29.6924→30.0593 dB 未写 composited 设定） | supported | partial | **partial** |
| H03 | ROS:report:aioir_005:11（“SOTA on multiple datasets”） | supported | partial | **supported** |

- **A_v6 假支持被证伪**：本批 2/3 判官 `supported` 被人工否定；95.4% 全文支持率不能读作校准后的引用正确率。A_v2 exact 也仅 1/3，两套 prompt 均非免校准判官。
- 人工口径：缺设定改变结论量级 → `unsupported`；数字成立但范围未限定 → `partial`；作者贡献宣称口径 → `supported`。
- 13 条硬例全部人工裁过；累计 **50/175** 条人工审验（去重）。3 条为确定性收尾，非随机、不估 prevalence。
- **P1 线收口在 `SCREENING_FULLTEXT_ONLY`**；`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。重启 gate 升级需第二独立审阅者 + 含足量负例的随机样本 + 范围限定规则先冻结再复测。
- 产物：`spotcheck-hard3/hard3_review.md` / `hard3_screens.html`、`shots/`、`hard3_user_labels.json`、`hard3_score.json` / `.md`、`private_key.json`、两份全文 Markdown；构建脚本 `build_hard3.py`（过程脚本，随 reports/ 忽略）。
