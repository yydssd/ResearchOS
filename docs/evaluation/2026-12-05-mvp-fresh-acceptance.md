# MVP-1 规范题端到端复核（FReSH-IR，2026-12-05）

> 目的：用当前代码重跑外部审验（基线 `fd87b94`）指定的 §36 规范验收题，
> 确认“问题 → 阅读 → 表格事实 → 可追溯 memo”这条链在真实论文上成立。
> 这是机械可追溯性 + 表格事实正确性的复核，**不是**语义 citation_support
> 的测量（后者仍 `NOT_MEASURED`）。

## 1. 验收题与运行

- 问题：`Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?`
- 来源：锁定版本 `https://arxiv.org/html/2609.02839v3` 的本地缓存
  `.holdout_cache/2609.02839.html`（gitignored，可重新下载）。
- run：`run_cb19f2ba4012`，DB `reports/mvp-fresh/check7.db`（gitignored）。
- 单命令、固定本地源、无联机检索、未调用付费模型。

## 2. Table Answer（brief 原文）

```text
- Table 1 · PSNR-Y（Average）：AdaIR† 31.58 dB vs FReSH-IR 31.11 dB；AdaIR† 更高 0.47 dB。
- Table 1 · Runtime：FReSH-IR 11.42 ms vs AdaIR† 58.64 ms；FReSH-IR 更低 47.22 ms。
- 结论：问题要求的联合比较不成立——AdaIR† 在 1 项领先, FReSH-IR 在 1 项领先。

Footnotes:
- AdaIR†：The values for † methods are collected from [18].
```

这正是审验要求的取舍答案：FReSH-IR 更快（11.42 vs 58.64 ms），但平均
PSNR-Y 更低（31.11 vs 31.58 dB），不能宣称“全面胜过 AdaIR”。AdaIR 带 †、
数值取自引用 [18] 的脚注被保留，没有把整张表说成作者同条件复跑。

## 3. 四个数字的结构化证据

`quantitative_evidence` 中（Table 1，section `4.2 Quantitative Results`）：

| method | metric | value | unit | dataset |
|---|---|---:|---|---|
| AdaIR† | Runtime | 58.64 | ms | — |
| AdaIR† | PSNR-Y | 31.58 | dB | Average |
| FReSH-IR | Runtime | 11.42 | ms | — |
| FReSH-IR | PSNR-Y | 31.11 | dB | Average |

两条 Table Answer 引用的证据 `e_dbd4b44c5804`（AdaIR† 行）、
`e_65d71cd33f95`（FReSH-IR 行）的字符偏移都能逐字切回原表格行文本。

## 4. 可追溯性复核

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\verify_run_traceability.py --db reports\mvp-fresh\check7.db
```

输出：`evidence total 277 / offset_ok 277 / mismatch 0 / no_chunk 0 / no_offsets 0`。
全部 277 条证据的存储偏移都能切回其 chunk 原文。该脚本只证明“引文找得到”，
不证明“引文支持结论”。

## 5. 复现整条链

```powershell
$env:PYTHONPATH='src'
$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/mvp-fresh/check7.db'
D:\Anaconda\python.exe -m research_os.cli run `
    --question "Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?" `
    --source .holdout_cache\2609.02839.html
D:\Anaconda\python.exe -m research_os.cli report run_cb19f2ba4012
```

## 6. 边界与已知瑕疵

- 单一本地源、无联机检索；brief 明确写“author-reported and source-local”，
  不声称跨源排名或独立复现。
- L3 方法描述缺失（`missing layers: L3`），memo 不推断机制 prose。
- `citation_support` 仍 `NOT_MEASURED`；本复核不升级该主指标。
- Appendix C 的消融表 Table 7 用配置数（`Channels` 超参，行标签 `24`、`48`）
  作行标签。此前 quantitative ledger 把行标签 `24` 存成 `method='24'`，
  等于虚构了一个叫 24 的方法。已修：`table_facts` 识别纯数字行标签为配置索引，
  `method` 置空、配置仍保留在 `row`；`ResNet50`/`3D-UNet`/`AdaIR†` 这类含数字
  的真实方法名不受影响。本题 Table 1 答案不变（用的是 FReSH-IR 行）。
  回归：`tests/unit/test_table_evidence.py` 的
  `test_numeric_row_label_is_a_config_index_not_a_method`、
  `test_named_methods_with_digits_are_not_config_indices`。
- 本复核只覆盖这一道规范题；五题三方基准见
  `docs/evaluation/2026-12-04-mvp5-panel.md`。