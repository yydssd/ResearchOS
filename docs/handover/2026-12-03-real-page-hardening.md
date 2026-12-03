# 真实 arXiv 页面表格加固 — 2026-12-03

基线：`f2a74b2`（`span.ltx_tabular` 解析已提交、已推送）。本批仍只做 HTML 表格。

## 真页复跑

网络恢复后下载 `https://arxiv.org/html/2609.02839v3`（282,104 B，存 `%TEMP%`，
不入库）复跑。**修前**：只解析出 1 张表、68 行、9 列，caption 是 `†`——第一张版式表
（teaser 的 `<table>`）里的 `<img>` 没有结束标签，把解析栈卡住，整篇文档被当成一张表。
**修后**：8 张表，Table 1 五列十二行、Table 2 四列六行、Table 6 九列七行；端到端
`research-os run --question 'Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?' --source ...`
仍输出四个数（11.42 ms / 31.11 dB vs 58.64 ms / 31.58 dB）、联合比较不成立、AdaIR† 脚注。

## 改动

| 文件 | 改动 |
| --- | --- |
| `documents/tables.py` | HTML void 元素（`img`/`br`/`hr`/...）不再压入表格元素栈。否则没有 `</img>`，容器永远关不掉，后面的真表全被吞掉。 |
| `documents/tables.py` | `annotation` 加入跳过标签。LaTeXML 的 `<math>` 里 `annotation` 是源码，不是可见文本；不跳过会把 `\uparrow` 拼进列名。 |
| `documents/tables.py` | 显式打开的空单元格保留。两级表头左上角空格是列位置，丢掉会让后面每个表头左移一列。 |
| `documents/tables.py` | 两级表头：用“是否含小数”判断表头行，避免把 `RTX 4090`、`360p` 当成数据；`colspan` 表头在逻辑列上复制组名（virtual cell），数据行不重复产出数值。 |
| `documents/tables.py` | 表后的 caption 只归刚结束的表，不再留在 `_last_caption` 给下一张版式表继承（否则出现重复的 “Table 5/6/7”）。 |
| `reporting/memo.py` | Table Answer 的“缺失指标”按指标名去重，不再把三张表的 `PSNR` 各报一遍。 |

## 验收

- 新增 5 条回归：
  - 版式表里有 `<img>` 时，后面的真表仍能解析；
  - `<annotation>\uparrow</annotation>` 不进入列名；
  - 两级表头得到 `RTX 4090 360p` / `RTX 4090 720p`；
  - 表后 caption 不被下一张版式表继承；
  - Table Answer 的同一缺失指标跨表只报一次。
- `test_tables_parse.py` 12 passed；scope/claims/表格/纵切相关合计 **54 passed**。
- 真页 Table 1 的 12 行、每行五列（Params/MACs/Runtime + 四个数据集 PSNR/SSIM）
  全部进入 Table Evidence；Table 2/3/4/5/6 也都有行证据。
- 全量 `pytest -q` 仍是同一组 **23 failed**（`reports/` 产物缺失），无新增失败。

## 未做 / 边界

- Table 7 是 LaTeXML 的 flex 双面板（(a)/(b) 各一个 `ltx_tabular`），共用一个 caption；
  现在解析成两张都叫 Table 7 的表，第一张无 caption。尚未做子表编号（7a/7b）。
- 超过两级表头、`rowspan` 仍未覆盖；本批只处理“组名 + 子列名”两级。
- Table 1 末尾 `Ours vs. SSGFormer` 的 `↓80%` 行按规则不产出数值（相对变化不是测量），
  这是预期行为。
- 真页快照只在 `%TEMP%`，没有入库；CI 仍用合成夹具。

## 复核入口

```powershell
$env:PYTHONPATH='src'
& 'D:\Anaconda\python.exe' -m pytest -q tests/unit/test_tables_parse.py tests/unit/test_table_evidence.py tests/unit/test_memo_table.py tests/integration/test_table_vertical.py
```
