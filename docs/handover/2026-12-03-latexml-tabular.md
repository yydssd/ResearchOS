# LaTeXML `span.ltx_tabular` 解析 — 2026-12-03

基线：`60a9f3f`（HTML `<table>` 表格纵切已提交，未推送）。本批仍只做 HTML，
不做 PDF 表格。

## 目标

真实 arXiv HTML 里 Table 2/3/4 常由 `<span class="ltx_tabular">` 承载，不是
`<table>`。上一批只承诺 `<table>`，导致这些结果表仍在正文里或直接缺失。本批把
同一种网格解析扩到 LaTeXML 的 span 形态，并顺手修掉一个由表格数值反推实验条件的
假条件。

## 改动

| 文件 | 改动 |
| --- | --- |
| `documents/tables.py` | 容器识别从 `tag == "table"` 扩为 `table` 或 class 含 `ltx_tabular`；行识别 `tr` 或 `ltx_tr`；单元格 `td/th` 或 `ltx_td/ltx_th`；表头看 `ltx_th`。 |
| `documents/tables.py` | 用元素栈记录每个开始标签在表中的角色（container / row / cell / other）。HTML 的结束标签不带 class，`</span>` 无法区分“单元格结束”还是“行结束”，只能靠开始标签压栈、结束标签弹栈来 flush。 |
| `research/claims.py` | `extract_identity` 新增 `from_table`；表格行不做 `extract_condition_map`。否则 `Params 3.46 M` 会把该行读成 `scale=3.46m`。 |
| `research/claim_builder.py` | 对 `EvidenceType.TABLE` 传 `from_table=True`。 |
| `research/scope.py` | section scope 只在正文 chunk 上收集 dataset 与 conditions；表格 chunk 仍分配 scope，但不贡献条件。否则一个 params 单元格会成为整节所有 claim 继承的 `scale=3.46m`。 |
| `README.md` | 表格能力写明覆盖 `<table>` 与 `span.ltx_tabular`；写明表格数值不反推实验条件。 |

## 夹具与验收

- 新夹具 `tests/fixtures/tables/latex_span_tables.html`：两张 LaTeXML 风格表
  （Table 2 方法 × Runtime/PSNR-Y，Table 3 消融 × PSNR-Y/Params），caption 在
  `</span>` 之后，`†` 脚注在表后。
- 本机代理 `127.0.0.1:7890` 不通、`web_fetch` 抓 arXiv 返回解析错误，本批没能取得
  新的真实页面快照；夹具是按已知 LaTeXML 结构合成的。真实页覆盖仍需联网复跑。
- 端到端：
  `research-os run --question 'Does FReSH-IR beat AdaIR on runtime and PSNR-Y?' --source tests/fixtures/tables/latex_span_tables.html`
  输出 Table 2 的四个数（11.42 ms / 31.11 dB vs 58.64 ms / 31.58 dB）、
  「联合比较不成立」、AdaIR† 脚注，以及 Table 3 的消融行。
- 新增测试 5 条：
  - `test_tables_parse.py`：span 表解析出 Table 2/3、列名与单位、行 marker、脚注；
  - `test_tables_parse.py`：span 表单元格从正文剥离且保长度，caption 保留；
  - `test_table_vertical.py`：span 表走完 supervisor → SQLite → memo，Table 2 四个
    fact 坐标与脚注、Table 3 行均落库；
  - `test_claim_conditions.py`：同一行文本按正文读会得到 `scale=3.46m`，按表格读
    不再产生条件；
  - `test_scope.py`：表格 chunk 不再向 section scope 注入条件。
- 相关回归：scope/claims/表格四文件 + 纵切共 **49 passed**。
- 全量 `pytest -q`：仍是同一组 **23 failed**（全部为 gitignored `reports/` 产物缺失），
  无新增失败。

## 未做 / 边界

- 仍是 HTML only：PDF 表格、`rowspan`、多级表头、图注数值未覆盖。
- LaTeXML 的 `<span class="ltx_tabular">` 若只是版式容器（无 caption、无数字），
  仍按无表处理；但它的文本会被 `strip_tables` 从正文剥离，这一点与 `<table>`
  版式表一致，未单独区分。
- Table 3 的 `Params 3.46 M` 仍会让 method profile 的 `Setup` 显示
  `scale=3.46m`。这是 method 抽取的 paper-level 取值，不是 claim 条件；本批没有
  改 method 抽取，留作后续。
- 多张表之间仍不保留原始文档顺序；表格页统一追加在正文之后。
- 表格行仍会生成 Claim，进入 claim 计数与矛盾候选。

## 复核入口

```powershell
$env:PYTHONPATH='src'
& 'D:\Anaconda\python.exe' -m pytest -q tests/unit/test_scope.py tests/unit/test_claim_conditions.py tests/unit/test_tables_parse.py tests/unit/test_table_evidence.py tests/unit/test_memo_table.py tests/integration/test_table_vertical.py
```
