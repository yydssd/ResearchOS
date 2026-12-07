# MVP-1 8/8 独立复核（2026-12-07 更新）

对象：`reports/mvp1-flowtest-17-pdf-tables/flow.db`，run `run_d8cd44eb896a`。
这是数值硬约束、PDF 表格文本隔离与第一版 PDF 表格行 schema 后的 **8 篇本地
缓存 PDF** 复跑；不是实时检索复跑。

## 结论

- **机械验收 PASS**：`scripts/mvp1_acceptance.py` 12/12；8 个来源全部有本地
  PDF，3,106/3,106 evidence 偏移可逐字切回，12/12 report claim 有完整链。
- **不可能数值的 claim 已从 15 条降到 0 条**（按 PSNR 绝对值 5–100、
  SSIM 0–1、时间/σ/level 上下文做脚本筛查）。19 个 PDF 整表文本被隔离为
  TABLE evidence，不再生成 prose claim；claims 1,062 / 1,032 supported，
  判定 72 条，仍为 **0 EXPERIMENTAL**。
- **第一版 PDF 表格行 schema 只解析出 22 行**（Uformer Table 1/2/8，116 条
  table facts）。ClusIR Table 3 的“逐列最优方法”排行榜、转置表、跨行合并
  表头都明确标为 unparsed；表格行只进 evidence / quantitative facts，不生成
  claim，所以 claims 与判定数不变。
- **但 72 条判定仍然全部是同源配对，跨来源为 0**。因此 `contradiction_recall`
  仍是 `NOT_MEASURED`，不是 0%。
- 表格型 claim 在隔离前有 15 条；已按“原始页面截图优先”生成
  `reports/mvp1-flowtest-15-hygiene-local/table-screenshot-review.html`，逐条附
  PDF 页面截图。截图是对隔离前表格 claim 的审验材料，不是当前 run 的 claim。

## 复核数字

| 项目 | 结果 |
|---|---|
| sources | 8 / 8 有 `local_path` |
| evidence | 3,106（19 隔离 TABLE + 22 结构化 TABLE 行 + 3,065 TEXT）；偏移 3,106/3,106 |
| claims | 1,062 total / 1,032 SUPPORTED |
| assessments | 72（48 SCOPE / 16 COMPL / 8 INSUFF / 0 EXP） |
| report claims | 12/12 可追溯 |
| memo | 67,812 字符 |
| 硬约束后不可能数值 claim | 0 |
| 表格文本隔离 | 19 chunks → TABLE evidence；0 个表格 claim |
| PDF 表格行 | 22 行 / 116 facts；表格 claim 0 |

全量回归：**1168 passed / 25 skipped / 2 xfailed，exit 0**（497.34 s；这是 PDF 表格行 schema 引入前的基线，当前工作树的全量尚未跑完，见 `docs/handover/2026-12-07-pdf-table-row-schema.md`）。

八篇来源的 evidence / supported-claim 覆盖：

| 来源 | evidence | claims |
|---|---:|---:|
| WaveDM | 495 | 153 |
| Plug-and-Play | 462 | 162 |
| Group-Based Sparse | 432 | 180 |
| ClusIR | 417 | 142 |
| Learning Continuous Wasserstein | 394 | 138 |
| Uformer | 396 | 132 |
| ImIR | 303 | 77 |
| WeatherBench | 207 | 48 |

## 发现 1：判定集仍是同源为主

用 `claim → evidence → source_version` 回查 72 条判定：

- **72 条全部**的双方 evidence 来自同一个 `source_version_id`；跨来源 0 条。
- 上一轮唯一的跨来源配对（表格文本 vs BaryIR prose）在数值硬约束后已不再
  形成判定，因为它本身不是同一测量。
- 因此本轮没有可用的“跨论文同 scope 两次读数”分母；`contradiction_recall`
  仍是 `NOT_MEASURED`，不能把“0 EXPERIMENTAL”说成跨论文矛盾能力已验证。

原因在 identity 设计：本文方法写成 `self@sv_<version>`，不同论文的 self
claim 天然不会同组；只有显式第三方方法名（如 `baryir`、`promptir`）才可能
跨来源配对。本轮没有一对形成同 scope 的跨来源数值冲突。

## 发现 2：数值硬约束已生效

新增提取层约束：

- PSNR 绝对值必须在 5–100；SSIM 绝对值必须在 0–1；PSNR delta 上限 50，
  SSIM delta 上限 1。
- `t=` / `σ=` / `level` / `step` / `scale` 等时间、噪声级、层级数字不作为
  指标值；一个 evidence 里只要出现一个不可能值，整条 evidence 的 facts
  被丢弃，避免 `psnr=20.45;ssim=18.289` 这类表格行只丢掉一半。
- `PSNR/SSIM of 32.68/0.922` 这类斜杠配对按两个指标拆开，不再把 PSNR 值
  重复给 SSIM。

合入前该 DB 的对应版本命中 15 条不可能数值；合入后为 **0 条**。新增 3 条
回归测试（时间索引不是 PSNR、SSIM>1 不是分数、斜杠配对绑定），并把一条旧
用例从“1.58 dB 绝对值”修正为 delta（原文是 “gains of 1.58 dB”）。

## 发现 3：PDF 整表文本已隔离

`documents/tables.py` 只解析 HTML 表；PDF 表被 PyMuPDF 读成一段 TEXT。
`claim_builder.looks_like_table_dump()` 现在识别这种整表文本，supervisor 在
claim 构建前把它改成 TABLE evidence，因此它仍保留在 evidence/截图中，但
不进入 prose claim 或定量提取。当前 8/8 run `run_d8cd44eb896a` 仍隔离了
**19 个 flattened table chunk**，表格 evidence 的 claim 数为 **0**。

这不是行级解析：19 条表仍没有 `subject + dataset + metric + value`。它只是
把“整表文本不能当 claim”变成系统边界，避免 `σ=25` 继续变成 `psnr=25.0`。

## 发现 4：PDF 行 schema 第一版只覆盖可对齐的表

`pymupdf4llm` 把 PDF 表渲染成 pipe grid；新增的 `documents/pdf_tables.py`
只在这种条件成立时产出 `TableRow`：

- 有 method/algorithm 列，数据行首格是方法名；
- 表头能给每列一个指标（`PSNR`、`SSIM`、`PSNR/SSIM` 等）；
- 行值与列数一一对齐，单元格只有一个数（或一个 `PSNR/SSIM` 对）；
- 跨列表头能合并成已知数据集（`SI`+`DD` → SIDD）。

8/8 复跑结果：**Uformer Table 1（9 行）、Table 2（11 行）、Table 8（2 行）
共 22 行，116 条 table facts**；表格证据仍不生成 claim，所以 claims 1,062 /
1,032 与 72 条判定不变，memo 从 57,261 增到 67,812 字符。

明确拒绝的表：

- **ClusIR Table 3**：视觉行是“每个数据集当前最优方法”的排行榜，一行里
  依次是 DnCNN、DehazeNet、UMR 等不同方法，不是一个方法的完整读数；解析
  器建出 5 列但 0 行，标为 unparsed。
- **转置表**（Uformer Table 5/6/9）：方法在列、指标在行；把 `PSNR` 行读成
  方法会发明一个叫 PSNR 的方法，直接跳过。
- **跨行合并表头/多值单元格**（WaveDM、Learning Continuous、ImIR、
  Group-Based Sparse 的大部分表）：不猜行，保留整表文本与截图审验。

所以这一步的正确说法是“可对齐表开始有行级 facts”，不是“PDF 表格语义
已完成”。剩余表需要专用表格 OCR/视觉模型，或逐表人工建立 ground truth。

## 表格截图包

以下 15 条表格型 claim 来自**隔离前**的 `run_adc2b5b5ce02`，用于说明为什么
需要隔离，不是当前 run 的有效 claim：

`reports/mvp1-flowtest-15-hygiene-local/table-screenshot-review.html`

页面截图覆盖 WaveDM、Plug-and-Play、Learning Continuous、WeatherBench、
Group-Based Sparse、ClusIR、Uformer 等表格；每条卡片同时给出 claim 文本和
identity，数字以截图为准。截图是审验材料，不是新的自动判定。

逐表核对后的结论：**15/15 都不是可用的行级 claim**。它们要么是整表/表头/
多行拼接，要么把任务、数据集或表头值绑成了单个读数。

| claim | 页面 | 判定 | 原因 |
|---|---|---|---|
| `c_0b350fe3127b` | WaveDM p.10 | `TABLE_DUMP` | 多任务整表，identity 为 `method` |
| `c_62fcbf5d9928` | WaveDM p.12 | `TABLE_DUMP` | Implementation/Testing 表，identity 为 `testing` |
| `c_c877aaae302b` | Plug-and-Play p.10 | `TABLE_DUMP` | 多列 PSNR 表，identity 为 `bicubic` |
| `c_2e629549d31e` | Learning Continuous p.7 | `TABLE_DUMP` | identity 为任务 `dehazing`，不是方法 |
| `c_3a52ac2acc8f` | Learning Continuous p.7 | `HEADER_AS_VALUE` | `psnr=25.0` 来自表头 `σ=25` |
| `c_d29949a325f4` | WeatherBench p.4 | `TABLE_DUMP` | 多任务整表，identity 为 `method` |
| `c_72bd64486efe` | GSR p.17 | `NOT_A_RESULT` | Table 1 是算法流程说明，不是结果表 |
| `c_d885649cb80c` | GSR p.22 | `TABLE_DUMP` | identity 为 `kernel`，整表多方法 |
| `c_9cde86dd3ea0` | GSR p.24 | `TABLE_DUMP` | Table 5 整表，identity 为 `comparison` |
| `c_387014585e93` | GSR p.25 | `TABLE_DUMP` | identity 为 `dwt`，整表多方法 |
| `c_5955914ca787` | ClusIR p.6 | `DATASET_MISBOUND` | identity 为 `kodak24`，表覆盖多个数据集 |
| `c_70c03425a5d0` | ClusIR p.6 | `DATASET_MISBOUND` | identity 为 `airnet/cbsd68`，表是组合退化矩阵 |
| `c_d7fcc3f9c3fa` | ClusIR p.7 | `TABLE_DUMP` | 多任务整表，identity 为 `restormer` |
| `c_6fe5b7aa4b23` | Uformer p.5 | `TABLE_DUMP` | SIDD/DND 整表，identity 为 `method` |
| `c_ab5789598077` | Uformer p.6 | `DATASET_MISBOUND` | identity 为 `realblur-r`，表覆盖 GoPro/HIDE |

结论不是“截图不可靠”，而是：**隔离前的 15 条表格 claim 没有一条是行级数据**。
当前系统已把这类整表文本隔离出 claim 层；行 schema 第一版只解析出 22 行
（Uformer），其余表仍只作为截图审验材料，不作为可直接引用的数值结论。

## 判定

| 项 | 状态 |
|---|---|
| MVP-1 §36 机械验收 | **PASS** |
| 8/8 本地缓存证据扩容 | **PASS** |
| 假 EXPERIMENTAL 清零（本 DB） | **PASS** |
| 数值硬约束（不可能值） | **PASS**（0 条命中） |
| PDF 整表文本隔离 | **PASS**（19 chunks，表格 claim 0） |
| 跨论文矛盾能力 | **NOT_MEASURED**（0 个跨来源同 scope 配对） |
| 表格行 schema | **PARTIAL**（22 行 / 116 facts；Uformer 可对齐表；ClusIR 排行榜等标 unparsed） |

## 不能说什么

- 不能说“0 条 EXPERIMENTAL”等于“系统能正确判断跨论文矛盾”；本轮 72 条
  判定全部是同源配对。
- 不能说 8/8 全文等于“表格语义已验收”；截图包只保证可回看原始页面，
  不代表每个表格 claim 都已经被人工确认。
- 不能把 48 条 SCOPE_DIFFERENCE 当作 48 个真实范围差异；其中仍有平均 vs
  单基准、不同任务或表格文本造成的差异。

## 检索端备注

数值约束合入后，实时检索连续两次（`run_dd5f9f66b4fc`、`run_33c5887ef475`）
返回 0 candidates，未形成有效 run。上面的 8/8 是缓存 PDF 的本地复跑，
用于验证提取层约束；不能当作实时发现链已恢复。
