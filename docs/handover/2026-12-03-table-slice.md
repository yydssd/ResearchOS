# HTML 表格纵切 — 2026-12-03

基线：`6b4bdcc`（版本绑定 + 预算边界修复已提交，未推送）。本批只做 HTML 表格，
不做 PDF 表格。

> 落盘经过：本切片的代码与夹具最初由另一执行体在 `6b4bdcc` 之上写入工作树，未提交、
> 全量日志只跑到 7%。主 agent 接管后复核了实现，补上「不同数据集列不得比较」的守门与
> 对应用例，重跑相关与全量回归，然后提交。

## 目标

把 HTML 表格读进证据链，使「问题 → 表格事实 → 回答」可回查：

- 每个数据行是一条证据，保留表号、行/列、单位、脚注 marker 与源偏移；
- 能回答跨指标取舍（更快但精度更低），而不是只数主张；
- 表格存在但解析不出数值时，明确记缺证，不用 0 条事实冒充答案。

## 改动

| 文件 | 改动 |
| --- | --- |
| `documents/tables.py`（新） | `parse_tables` / `strip_tables`。解析 `<table>` 的 caption（支持 LaTeXML 放在 `</table>` 之后的 `<figcaption>`）、section、header、行标签、单位、`<sup>` marker、`colspan`；表后 `†/‡/*/∗` 行延迟绑定为脚注。复合单元格按 caption 拆分（`3.46/8.32/11.42` → Params/MACs/Runtime；`31.11/0.90` → PSNR-Y/SSIM）。公式表（`ltx_equation`）与无 caption/无数字的版式表跳过，避免伪造表号。`strip_tables` 把表格 span 替换为等长空格，避免 `<td>` 变成正文假证据。 |
| `documents/html.py` | `html_to_pages` 先解析表格，再用 `strip_tables` 跑正文；每个表追加一个 `PageText(table=TableBlock)`。 |
| `documents/chunks.py` | 表格页自成一个 chunk，不再按字符切分，避免同一 `TableBlock` 复制到多个 chunk。 |
| `documents/loader.py` | `PageText.table`。 |
| `domain/models.py` | `TableCell/TableColumn/TableRow/TableBlock`；`DocumentChunk.table_block`；`QuantitativeEvidence` 增加 `table/row/column/row_index/col_index/marker/footnote`。 |
| `research/table_evidence.py`（新） | 每个数值行生成一条 `Evidence`（`EvidenceType.TABLE`，偏移精确切回 `row_line`）；每个数值单元格生成一条 `QuantitativeEvidence`。行标签 `Ours/Proposed` 替换为方法名。无法产出行时写入 `unparsed`。 |
| `orchestration/supervisor.py` | 正文证据抽取排除表格 chunk；表格行证据落库；表格事实并入定量事实；未解析表记 `TABLE_UNPARSEABLE` 事件与 warning。 |
| `storage/tables.py`、`database.py`、`repositories.py` | 定量证据表新增表格坐标列（nullable），SQLite `_ADDED_COLUMNS` 注册迁移；读写双向映射。 |
| `reporting/memo.py` | 新增 `# Table Answer`（指标比较、取舍结论、脚注）与 `# Table Evidence`（表/行/列/值/marker/脚注/证据 id）；`table_gaps` 从事件读回；**同一指标的两个值若来自不同数据集列，记「不足以判断」，不比较** |
| `README.md` | 更正「表格数值抽不到」，写明只覆盖 HTML、不覆盖 PDF/rowspan。 |

## 验收

- 本地夹具 `tests/fixtures/tables/fresh_v3_table.html` 与仿 LaTeXML 的
  `tests/fixtures/tables/fresh_v3_real_table1.html`。
- 端到端命令：
  `research-os run --question 'Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?' --source tests/fixtures/tables/fresh_v3_table.html`
- 报告输出四个数：FReSH-IR 11.42 ms / 31.11 dB，AdaIR† 58.64 ms / 31.58 dB；
  结论「联合比较不成立」（前者更快、后者平均 PSNR-Y 高 0.47 dB）；
  AdaIR† 脚注 `The values for † methods are collected from [18].` 可回查。
- 另用真实 `https://arxiv.org/html/2609.02839v3`（本地临时快照，不入库）复跑同一问题，
  Table Answer 输出同一组四个数与同一结论；Table Evidence 保留 Table 1 的
  Snow100K / OutdoorData / Raindrop A / Average 数据集列和 † 脚注。
- 新增测试 15 条：
  - `tests/unit/test_tables_parse.py`：表号/caption/列单位/行 marker/脚注/`row_line`/strip 保偏移/单 chunk。
  - `tests/unit/test_table_evidence.py`：每行一条证据、偏移切回原文、事实坐标与脚注、无数字行记 `unparsed`、真实 LaTeXML 复合单元格拆分。
  - `tests/unit/test_memo_table.py`：取舍结论 + 脚注 + 单行不足以判断 + 未解析表缺证 + **不同数据集列不比较**。
  - `tests/integration/test_table_vertical.py`：真实流程走 supervisor → SQLite → memo。
- 复核（主 agent 接管后重跑）：新增 4 个文件 **15 passed**；memo/表格/仓储/迁移/深读/发现相关合计 **75 passed**；
  全量 `pytest -q` 仍为同一组 23 个 `reports/` 产物缺失失败，无新增失败。

## 未做 / 边界

- PDF 表格、图注数值、复杂 `rowspan` / 多级表头仍未覆盖；`colspan` 已按逻辑列展开并记录 parse note。
- 表格页统一追加在正文之后，多个表格之间的原始文档顺序不保留；表号仍可定位。
- 表格行会生成 Claim（因此进入 claim 计数与矛盾候选）。如果只要「事实」不污染 claim 统计，需要后续拆开。
- 复合单元格的拆分依赖 caption 明确写出子指标（本批识别 `params/MACs/runtime` 与 `PSNR/SSIM` 两种）；其他形状不拆，宁缺不猜。
- 数据集优先取列头（`Snow100K` / `Average`），列头不是数据集时再按 caption 的 lexicon 命中。
- 真实页 Table 2/3/4 等由 `<span class="ltx_tabular">` 而非 `<table>` 承载，本批不解析，
  会留在正文或缺失；本批只承诺 `<table>`。后续批次已补上，见
  `docs/handover/2026-12-03-latexml-tabular.md`。
- 未推送；`6b4bdcc` 与本批都还在本地。

## 复核入口

```powershell
$env:PYTHONPATH='src'
& 'D:\Anaconda\python.exe' -m pytest -q tests/unit/test_tables_parse.py tests/unit/test_table_evidence.py tests/unit/test_memo_table.py tests/integration/test_table_vertical.py
```
