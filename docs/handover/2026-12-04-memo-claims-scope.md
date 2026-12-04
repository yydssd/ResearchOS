# 2026-12-04 · memo 只展开报告选中的 claim

## 问题

方法动词进 claim 后，20 题整跑的 memo 合计 3.95 MB、单篇最大 569 KB（`aioir_003`）。
其中 `Key Findings` 占 422 KB（76%）：`render_memo` 把账本里每一条 claim 连同其证据、
反证全部展开，而账本已经涨到每篇 100+ 条（三篇论文的 run 到 502 条）。

报告（`artifacts.py`）本来就只选 12 条，memo 却全量展开，两份产物说的不是一件事。

## 改动

`src/research_os/reporting/memo.py`：

- `render_memo` 先 `select_report_claims(graph, max_claims=12)`，`# Key Findings` 只渲染这 12 条及其证据、反证。
  （`artifacts` 顶层 import 本模块的 `RunGraph`，所以选择器在函数内导入，避免循环。）
- 新增 `# Claim Ledger`：总数、SUPPORTED / unsupported 计数、展开条数，以及
  `research-os claims RUN_ID` / `research-os inspect-claim RUN_ID CLAIM_ID` 的入口。
- `Executive Conclusion` 从 "reports N claims" 改为
  "expands K report claim(s) selected from an N-claim ledger"，与只展开 12 条一致。

没有删除任何 claim：账本、`claims` 命令、单条 trace 都不变，memo 只是不再把所有条目铺开。

## 实测（`reports/bench-p8-methodverbs20/`）

| 指标 | 改前 | 改后 |
| --- | --- | --- |
| 20 篇 memo 合计 | 3,952,846 字符 | 926,401 字符（-77%） |
| 单篇最大（`aioir_003`） | ~569 KB | 141,256 字符 |
| 平均 | ~198 KB | 46,320 字符 |
| 单篇 `## Finding` | 全量（该 run 502 条 claim） | 12 |

分节（`aioir_003`）：`Key Findings` 422 KB → 11 KB；剩下的体积在
`Table Evidence` 51 KB、`Quantitative Evidence` 42 KB、`Contradictions` 20 KB。

## 连带修掉的 identity 冲突

方法动词进 claim 后，集成夹具多出一条 "We propose a lightweight conditioning
module..." 的支持 claim，`test_claims_carry_an_identity_key` 随即发现两条不同的
无数据集 claim 共用 `self@sv|task|||||` 这个 key——身份向量没有可区分的槽位。

`extract_identity` 现在在「无 dataset、无 metric、无 value」时，把文本 sha1 前 10 位
写进 value 槽（`text=<digest>`）。七段布局不变（读取方按位置解析，第八段会被当成数据），
这类 claim 本来也不满足 `may_merge` 的门槛，所以不影响合并与矛盾配对。
夹具的 supported/unsupported 期望从 4/2 改为 5/2：那条方法句是被原文直接支持的。

## 选择器排序

`Key Findings` 展开的是 `select_report_claims` 的选择，改动前它按 claim 种类排序
（QUANTITATIVE → FINDING → METHOD），于是 `aioir_003` 的 12 条里 11 条是数字句，
第一条是扩散模型后验公式（eqs. 14–15），还有一条期刊页眉
"14, NO. 8, AUGUST 2021…"。

`reporting/artifacts.py`：

- 新增 `ClaimKind.EQUATION`：含 `=` 且带希腊字母、公式编号或 `Zt−1` 这类下标变量
  的句子不再算 quantitative，也不进报告。裸的 "PSNR = 31.11 dB" 仍是 quantitative。
- 新增 `ClaimKind.FRONT_MATTER`：期刊卷期页眉、DOI/ISSN、版权行不进报告。
- `_priority` 改为 `(section_rank, result_verb, kind, id)`：按支撑句所在章节排序，
  comparisons/ablation/experiments/results 在前，abstract/conclusion 次之，
  introduction/related/limitation/references 最后；同章节内优先带
  achieve/improve/outperform/gain 等结果动词的句子。
  `_fact_matching_claims` 也走同一排序。

改后 `aioir_003` 的前 12 条全部来自 `IV-C Comparisons`、`IV-D`、`IV-E Ablation`
等章节，例如 "Specifically, our model obtains a performance gain of 0.72 dB in
PSNR over PromptIR"；公式与页眉只留在账本里（10 条 equation、3 条 front_matter）。
20 篇 memo 合计 891,812 字符（再降 3.5%），单篇最大 137,291。

## 测试

新增 `tests/unit/test_memo_findings_scope.py`：

- 20 条 supported claim 的图上，memo 恰好展开 12 条 `## Finding`，至少一条留在账本里不展开。
- memo 写明总数 20、并指向 `research-os claims` / `inspect-claim`。

相关单测：`test_memo_scope`、`test_memo_table`、`test_report_ledger_metrics`、
`test_table_claims`、`test_memo_findings_scope`、`test_report_selection` 全过
（`test_t4` 的 `len(report) < len(memo)` 仍成立）。全量回归仍是那 23 条
`reports/` 产物缺失，`test_claim_synthesis` 两条已随 identity 修复转绿。

`test_report_selection.py` 新增 3 条：公式不是 quantitative；期刊页眉是
front_matter；结果章节的方法句排在引言里的 finding 之前。

`test_render_p8_reports_max_claims` 的 3 条 golden hash 现在 `xfail(strict=True)`：
`docs/evaluation/p3c_heldout/corpus` 是 P3c 人工评审用的冻结语料，不能为了迎合新
排序重渲染。另加一条 `test_default_render_selects_twelve_findings_after_policy_change`
锁住「默认仍是 12 条、编号 1..12、Summary 一致」，不锁字节。

## 仍未做

- `Table Evidence` / `Quantitative Evidence` 仍是全量表格，合计约 93 KB；是否按
  `Table Answer` 引用收缩，未定。
- 章节标签本身很脏（`IV-B Datasets and Evaluation Metrics` 也命中 evaluation），
  排序仍是启发式，不是语义判断。

## 仍未做

- `Table Evidence` / `Quantitative Evidence` 仍是全量表格，合计约 93 KB；是否按
  `Table Answer` 引用收缩，未定。
- `Key Findings` 的选择质量沿用报告选择器，`aioir_003` 的第一条是一条公式类
  claim——报告选择器本身的问题，不在本次范围。
