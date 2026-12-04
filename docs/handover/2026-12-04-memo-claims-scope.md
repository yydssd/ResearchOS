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

## 测试

新增 `tests/unit/test_memo_findings_scope.py`：

- 20 条 supported claim 的图上，memo 恰好展开 12 条 `## Finding`，至少一条留在账本里不展开。
- memo 写明总数 20、并指向 `research-os claims` / `inspect-claim`。

相关单测：`test_memo_scope`、`test_memo_table`、`test_report_ledger_metrics`、
`test_table_claims`、`test_memo_findings_scope` 全过（`test_t4` 的
`len(report) < len(memo)` 仍成立）。全量回归仍是那 23 条 `reports/` 产物缺失，
`test_claim_synthesis` 两条已随 identity 修复转绿。

## 仍未做

- `Table Evidence` / `Quantitative Evidence` 仍是全量表格，合计约 93 KB；是否按
  `Table Answer` 引用收缩，未定。
- `Key Findings` 的选择质量沿用报告选择器，`aioir_003` 的第一条是一条公式类
  claim——报告选择器本身的问题，不在本次范围。
