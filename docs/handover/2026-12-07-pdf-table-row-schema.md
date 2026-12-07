# PDF 表格行 schema 与 8 篇 MVP-1 复跑交接（2026-12-07）

基线：`f1b5377`（已提交，未推送）。本轮 PDF 表格行 schema 的代码、测试与文档
仍在工作树，**未提交**。

对象：`reports/mvp1-flowtest-17-pdf-tables/flow.db`，run `run_d8cd44eb896a`。

性质：8 篇**本地缓存 PDF** 的复跑，不是实时检索复跑；机械验收 12/12，不等于
效果结论已验收。

## 0. 一眼状态

| 维度 | 状态 |
| --- | --- |
| §36 机械验收 | **12/12 PASS** |
| 备忘录可交付 | **PASS** |
| 效果结论可发布 | **不通过**：`citation_support` / `contradiction_recall` 仍是 `NOT_MEASURED` |
| PDF 表格行 schema | **PARTIAL**：22 行 / 116 条 table facts，只覆盖可对齐表 |
| 表格行是否生成 claim | 否；只进 evidence / quantitative facts |
| 当前 8 篇 claims | 1,062 total / 1,032 supported，和隔离后 run 相同 |
| 当前判定 | 72 条：48 SCOPE / 16 COMPL / 8 INSUFF / 0 EXPERIMENTAL；72/72 同源，跨来源 0 |
| 全量回归 | 行 schema 前为 **1168 passed / 25 skipped / 2 xfailed（497.34 s）**；行 schema 后的全量尚未跑完 |
| 提交状态 | 本批未提交；临时日志 `unit_pytest.log`、`table_full_pytest.log` 未跟踪 |

## 1. 本轮做了什么

目标不是“把 PDF 表格全部解析”，而是先把**能严格对齐的行**变成可回查事实，
同时保留原表文本和截图，宁可少解析，不可把数据集/方法绑错。

### 1.1 新增 PDF 行解析器

`src/research_os/documents/pdf_tables.py`（新）：

- 用 `pymupdf4llm.to_markdown(path, page_chunks=True)` 一次读全 PDF，按页解析
  pipe grid；没有 caption 的 pipe block（作者单位、版式表）直接跳过。
- 只处理带 `Table N` / `TABLE V` 类 caption 的表。
- `_parse_block` 支持：
  - 普通一级表头；
  - `||SI|DD|DN|D|` + `Method|PSNR|SSIM...` 的二级表头，合并为
    `SI+DD → SIDD`、`DN+D → DND`；
  - `Kodak24 | σ=15 | PSNR | σ=25 | σ=50 | SOTS | PSNR/SSIM...` 的嵌套表头；
  - 缺少方法表头但首列表头是数据集时，插入隐式方法列。
- `_parse_row` 要求：方法名非空、非指标名、行值与列数严格相等；单元格多数字
  （如 `24.83/0.778 24.21/0.951`）直接拒绝整行；`PSNR/SSIM` 复合列拆成两个
  `TableValue`。
- 不适合的表返回 `TableBlock` 但 `rows=[]`，附 `parse_notes`；不会猜行。
- `extract_pdf_tables` 按 resolved path 做 `lru_cache(64)`，避免同一 PDF 在
  benchmark/unit 中反复渲染。

明确没有采用的路：PyMuPDF `page.find_tables()`。实测 ClusIR p.6 虽能返回表，
但单元格文字交错/错列，不能作为通用 row extractor。PaddleOCR/PPStructure 未采用。

### 1.2 接入 loader 与领域模型

- `src/research_os/documents/loader.py`：`load_pdf` 在原有 plain-text page 之后
  追加 table `PageText`；原页文本保留。表格 pass 失败时，扁平表文本仍在，
  后续会被 quarantine，不会静默丢失来源。
- `src/research_os/domain/models.py`：`TableColumn` 新增 `dataset: str | None`，
  用于跨列数据集（SIDD/DND），而不是只靠 caption。
- `src/research_os/research/table_evidence.py`：
  `dataset = column.dataset or _DATASET_NAMES.get(column.label.lower())`，让每列
  数据集进入 facts。

### 1.3 依赖与测试

- `pyproject.toml` 新增 `pymupdf4llm>=0.0.17`。
- `tests/unit/test_pdf_tables.py`（新）5 条：
  - 二级表头保留 SIDD/DND 到列；
  - table facts 携带列数据集；
  - ClusIR 排行榜式表 0 行；
  - 转置表 0 行；
  - 真实 Uformer Table 1 有 9 行。
- 相关表格/ memo 套件合计 43 passed：
  `test_pdf_tables.py`、`test_table_claims.py`、`test_table_evidence.py`、
  `test_tables_parse.py`、`test_memo_table.py`。

## 2. 8/8 实测数字

`run_d8cd44eb896a`：

- 来源：8/8 有 `local_path`，8/8 fetched，0 failed。
- evidence：**3,106** = 19 条隔离的扁平 TABLE + 22 条结构化 TABLE 行 +
  3,065 条 TEXT。
- table facts：**116**（Table 1：36；Table 2：78；Table 8：2）；另有 52 条
  prose quantitative facts，总 quantitative facts 168。
- claims：**1,062 total / 1,032 supported**；表格 evidence 的 claim 链接为 0。
- assessments：**72**（48 SCOPE / 16 COMPL / 8 INSUFF / 0 EXPERIMENTAL）。
- memo：**67,812 字符**；隔离前是 57,261，增量来自 `# Table Evidence` 表。
- 验收：`scripts/mvp1_acceptance.py` **12/12**；3,106/3,106 偏移可逐字切回；
  12/12 report claim 可追溯。
- 表格行只进 evidence/facts，不生成 claim，所以 claims 与判定数不变。

解析成功的表：

| 表 | 数据集 | 行数 | 方法示例 |
| --- | --- | ---: | --- |
| Uformer Table 1 | SIDD / DND | 9 | BM3D、RIDNet、VDN、DANet、CycleISP、MIRNet、MPRNet、NBNet、Uformer-B |
| Uformer Table 2 | GoPro / HIDE / RealBlur-R / RealBlur-J | 11 | Nah et al、DeblurGAN、Xu et al、DBGAN、SPAIR、MPRNet、Uformer-B 等 |
| Uformer Table 8 | window shift 消融 | 2 | w/o window shift、w window shift |

注意：`run_d8` 的输出早于方法名 `†` 清理，所以 DB 里仍有
`† Zhang et al`、`† SRN`、`† DMPHN`。当前代码 `_method` 已去掉首部 `†/‡/*`，
重跑后应为 `Zhang et al`、`SRN`、`DMPHN`；行数与 facts 预期不变，但 **run id
会变，文档数字要按新 run 复核**。

## 3. 明确未解析的表

当前 run 有 **8 条 `TABLE_UNPARSEABLE`** 事件，表号包括
`Table II`、`Table 12`、`Table 3`、`Table 5`、`Table 6`、`Table 7`、`Table 2`、
`Table 9`。表号在多篇论文中重复，逐条定位不能只看表号，要结合事件 payload /
来源或重跑日志。

主要类别：

- **逐列最优方法排行榜**：ClusIR Table 3。视觉一行里依次是 DnCNN、DehazeNet、
  UMR 等不同方法，一行不是同一方法的完整读数；解析器建出 5 列但 0 行。
- **转置表**：Uformer Table 5/6/9，方法在列、指标在行；把 `PSNR` 行读成方法
  会发明一个叫 PSNR 的方法。
- **跨行合并表头 / 多值单元格**：WaveDM、Learning Continuous、ImIR、
  Group-Based Sparse 的大部分表；不猜行，保留整表文本与截图审验。

这一步的正确说法是“可对齐表开始有行级 facts”，不是“PDF 表格语义完成”。
剩余表需要专用表格 OCR/视觉模型，或逐表人工 ground truth；继续扩正则很容易
把排行榜/转置表解析成假事实。

## 4. 测试与已知阻塞

### 已确认通过

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe -m pytest tests\unit\test_pdf_tables.py `
  tests\unit\test_table_claims.py tests\unit\test_table_evidence.py `
  tests\unit\test_tables_parse.py tests\unit\test_memo_table.py -q
# 43 passed
```

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\mvp1_acceptance.py `
  --db reports\mvp1-flowtest-17-pdf-tables\flow.db
# 12/12 checks passed
```

### 全量回归未完成

`tests/unit` 收集 1,085 条；本次跑到
`test_b_retrieval_eval.py` 时，`t1`–`t4` 虽通过，但每次 `evaluate()` 都重新
加载/规范化同一批 benchmark PDF，单条测试约数分钟，整个文件会把全量拖到
不可接受的长度；在 `t4` 后停止了进程。因此**行 schema 后的全量通过数尚未取得**。

`README` 与 `docs/evaluation/2026-12-06-mvp1-eight-source-audit.md` 里的
“1168 passed / 25 skipped / 2 xfailed，497.34 s”是**行 schema 之前**的全量基线，
不要把它当成当前工作树的结果。

根因方向：

- `scripts/eval_baseline_b_retrieval.py` 的 `_BODY_CACHE` 只在该脚本进程内生效；
  `build_baseline_b_bundle` 仍会按 k / 按测试反复调用 `load_document`。
- `load_pdf` 现在每次都走一遍 `pymupdf4llm`；`extract_pdf_tables` 的 cache 只缓存
  解析结果，不缓存 page text 读取。
- 解决优先级：先给 `load_document` 增加按 `path + mtime_ns + source_type` 的缓存，
  或加 `RESEARCHOS_PDF_TABLES=0` 之类的测试开关；不要靠“等它跑完”。

## 5. 工作树与提交状态

最新提交仍是 `f1b5377 fix: quarantine flattened PDF tables from prose claims`。
本批未提交文件：

| 文件 | 状态 |
| --- | --- |
| `src/research_os/documents/pdf_tables.py` | 新，未提交 |
| `tests/unit/test_pdf_tables.py` | 新，未提交 |
| `src/research_os/documents/loader.py` | 改，未提交 |
| `src/research_os/domain/models.py` | 改，未提交 |
| `src/research_os/research/table_evidence.py` | 改，未提交 |
| `pyproject.toml` | 改，未提交 |
| `README.md` | 改，未提交 |
| `docs/evaluation/2026-12-06-mvp1-completion.md` | 改，未提交 |
| `docs/evaluation/2026-12-06-mvp1-eight-source-audit.md` | 改，未提交 |
| `table_full_pytest.log` | 0 B 临时日志，未跟踪 |
| `unit_pytest.log` | 部分全量日志，未跟踪 |

提交前必须做：

1. 先解决上面的全量测试阻塞，拿到当前工作树的真实通过数。
2. 复跑 8/8，拿到去掉 `†` 后的新 run id，更新 README / audit / completion 里的
   run id 与表格 facts 方法名。
3. README 测试行、audit 第 39 行与 completion 第 90 行已注明“行 schema 前基线”；
   提交前复核措辞。
4. 确认 `table_full_pytest.log` / `unit_pytest.log` 不进入提交。

## 6. 复跑命令

机械验收：

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\mvp1_acceptance.py `
  --db reports\mvp1-flowtest-17-pdf-tables\flow.db
```

8 篇本地缓存 PDF 复跑（LLM 环境变量沿用现有配置；不要把 key 写进仓库）：

```powershell
$env:PYTHONPATH='src'
$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/mvp1-flowtest-18-pdf-tables-clean/flow.db'
$env:RESEARCHOS_LLM_PROVIDER='openai'
$env:RESEARCHOS_LLM_BASE_URL='https://api.deepseek.com/v1'
$env:RESEARCHOS_LLM_MODEL='deepseek-flash'
$env:RESEARCHOS_LLM_API_KEY='<从本机密钥来源读取，不写入仓库>'
$env:RESEARCHOS_MAX_LLM_CALLS='40'

D:\Anaconda\python.exe -m research_os.cli run `
  --question "Do all-in-one image restoration models reduce parameters while keeping PSNR competitive?" `
  --max-candidates 8 --max-sources 8 `
  --source data\pdfs\v1-f63eda30c055d9fa.pdf `
  --source data\pdfs\v1-4704cd3b20b80290.pdf `
  --source data\pdfs\v1-4299d7692def2110.pdf `
  --source data\pdfs\v1-942a67cdfc929809.pdf `
  --source data\pdfs\v1-e357ba6fb944d987.pdf `
  --source data\pdfs\v1-75fedfc608971ed5.pdf `
  --source data\pdfs\v1-c11ca22514f75029.pdf `
  --source data\pdfs\v1-01774d34117ffeec.pdf
```

注意：`--source` 是 repeatable；不要同时加 `--live`。这条命令是本地缓存复跑，
不是实时发现链恢复的证明。

## 7. 下一步建议（按优先级）

1. **P0 — 测试性能/可跑性**：给 `load_document` 加缓存，或给 PDF table pass 加
   测试默认关闭的环境开关；先让全量回归能在可接受时间内跑完，再提交本批。
2. **P1 — 复跑并更新文档**：用当前 `_method` 清理后的代码重跑 8/8，确认 22 行 /
   116 facts 不变、方法名干净，更新 run id 与文档中的时态/数字。
3. **P2 — 表格行是否升级 claim**：当前 PDF 行只进 evidence/facts，不生成 claim。
   若要把行升级成正式 claim，会改变 claims 账、矛盾分母和 identity 设计；这是
   产品决策，不是解析器小修，需单独 spec。
4. **P3 — 未解析表**：ClusIR 排行榜、转置表、跨行合并表头需要专用表格 OCR /
   视觉模型或逐表人工 ground truth；不要继续用通用正则硬解。
5. **P4 — 跨来源矛盾**：`contradiction_recall` 仍 `NOT_MEASURED`，当前 72 条判定
   全部同源。补跨来源同 scope 的两次独立读数，才有分母；这不是行 schema 能
   解决的问题。

## 8. 不要误读的边界

- **12/12 是机械验收**，不是“结论语义正确”。`citation_support` 与
  `contradiction_recall` 仍未测量。
- **0 EXPERIMENTAL** 只表示当前判定里没有实验型冲突，不是“跨论文矛盾召回 0%”。
- **15 条表格截图 claim 是隔离前 `run_adc2b5b5ce02` 的审验包**，不是当前
  `run_d8` 的有效 claim；截图用于说明为什么需要隔离，不是新的自动判定。
- **表格行证据 claim 链接为 0** 是当前 PDF 路径的设计；不要把它和 HTML 表格
  路径混为一谈，后者已有“行可生成 claim”的旧行为。
- **不要重渲染 P3c 冻结语料**；已有 golden hash 用 `xfail(strict=True)` 锁住。
- **不要把 `pymupdf4llm` 的表格输出直接当 ground truth**；缺行可恢复，错绑数据集
  会穿过后续所有检查。

## 9. 关键文件索引

| 用途 | 路径 |
| --- | --- |
| 本轮行解析器 | `src/research_os/documents/pdf_tables.py` |
| loader 接入 | `src/research_os/documents/loader.py` |
| 列数据集字段 | `src/research_os/domain/models.py`（`TableColumn.dataset`） |
| 表格 facts | `src/research_os/research/table_evidence.py` |
| 行解析测试 | `tests/unit/test_pdf_tables.py` |
| 8/8 最新 DB | `reports/mvp1-flowtest-17-pdf-tables/flow.db` |
| 最新 memo | `reports/run_d8cd44eb896a.md` |
| 最新 brief | `reports/run_d8cd44eb896a.brief.md` |
| 隔离前截图审验包 | `reports/mvp1-flowtest-15-hygiene-local/table-screenshot-review.html` |
| 8 篇独立复核 | `docs/evaluation/2026-12-06-mvp1-eight-source-audit.md` |
| MVP-1 完成核对 | `docs/evaluation/2026-12-06-mvp1-completion.md`（§5.5） |
| 表格隔离提交 | `f1b5377` |
| 上一轮隔离 run | `reports/mvp1-flowtest-16-quarantine/flow.db`（`run_a6a8be909fc0`） |
