# P5 claim hygiene：表格行与“增益/绝对值”混用（2026-12-05）

> 目的：解释为什么当前 20 篇留出集上的 P5 判定数从 1,876 降到 10，以及
> 为什么 `TRUE_CONTRADICTION` 仍然是 0、`contradiction_recall` 仍不能测。
> 所有数字都在同一份 `.holdout_cache/` 20 篇缓存上、用当前代码重跑得到；
> 不是对 `docs/evaluation/2026-11-13-p5-contradiction.md` 历史数字的改写。

## 1. 三个版本的同一语料对照

| 版本 | claims | supported | assessments | SCOPE | COMPLEM | EXPERIM | INSUFF | TRUE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 过滤前 | 3,015 | 2,917 | 1,876 | 844 | 3 | 13 | 1,016 | 0 |
| 只过滤表格行 | 2,282 | 2,184 | 23 | 13 | 3 | 2 | 5 | 0 |
| 再区分 delta/绝对值 | 2,282 | 2,184 | 23 | 13 | 3 | 0 | 7 | 0 |
| 再加结果句门槛 | 2,282 | 2,184 | 13 | 5 | 3 | 0 | 5 | 0 |
| 再合并 LaTeX 重复 | 2,281 | 2,183 | 11 | 4 | 2 | 0 | 5 | 0 |
| 再把排名句算结果 | 2,281 | 2,183 | 10 | 4 | 2 | 0 | 4 | 0 |

过滤前有 733 条（24.3%）claim 是 HTML 表格被压平后的 TEXT 行，例如：

```text
Restormer | Column 1 29.37 | Snow PSNR 0.881 | Snow SSIM 29.22 | ...
```

它们带着 PSNR/SSIM、列标签和大量数字，进入 claim ledger 后又被 P5 当作
可比事实，制造了 1,876 条判定中的绝大多数。`EvidenceType.TABLE` 检查没有
覆盖这种“先被 HTML loader 压成 TEXT”的行。

## 2. 两个修复

### 2.1 表格行的文本形态也过滤

`claim_builder.py` 新增 `_looks_like_table_row()`：重复的 `Column N`，或至少
两个 `|` 加两个指标名，或至少三个 `|` 加一个指标名和三个数字，视为表格行。
prose 句子即使带一个 `|` 和一个指标也保留。

回归：`tests/unit/test_table_claims.py` 新增 TEXT 表格行与单竖线 prose 两条。

### 2.2 “提升 0.30 dB”不再存成“PSNR=0.30”

`quantitative.py` 的 metric pass 原来把 `improves PSNR by 0.30 dB` 的 0.30
存成绝对 PSNR 值。P5 随后拿它和 `achieves 27.54 dB PSNR` 比较，判成
`EXPERIMENTAL_INCOMPATIBILITY`。现在数字紧跟 `by/of` 或附近有 gain 词时，
写入 `delta` 而不是 `value`；`claims.py` 的 bucket 写成 `psnr_delta=0.30`，
与 `psnr=27.54` 分开。`assess_pair()` 只在两侧 bucket 的 measure 有交集时
才比较数值，否则给 `INSUFFICIENT_EVIDENCE`，不再把“增益 vs 绝对值”当冲突。

回归：`tests/unit/test_quantitative.py`、`tests/unit/test_contradiction_cascade.py`。

### 2.3 数字提取的三个守卫

同一轮还修了三类把“非数值”当成结果的错误：

- `30.3730.37` 这种 HTML/MathML 重复数字先折叠成 `30.37`，不再切成两个分数。
- `[63]` 这种引用编号不再被当作 PSNR/SSIM 的值；`Rain100L` 里的 `100`
  也不再被当作指标值。
- `PSNR of 30.59` 是绝对值，不是增益；只有 `by 0.42`、`gain of 0.44` 或
  `0.42 dB improvement` 才写 `delta`。

这三条一起把 review pack 里此前出现的 `psnr=63.0`、`psnr=100.0`、`psnr_delta=30.59`
清掉。回归在 `tests/unit/test_quantitative.py`。

### 2.4 不把 meta/方法句当结果句配对

`In tables, the best and second-best scores ... are highlighted` 和
`We report PSNR on benchmark datasets ...` 没有方向、也没有数值，却能从章节
scope 继承 dataset，再和一条真实结果句配成 `SCOPE_DIFFERENCE`。`pair_candidates`
现在要求两侧都是结果句：每一侧都必须有方向、数值 bucket 或排名
（`best/highest/second-best`），且不是 `In tables / We report / We use` 这类
meta 句；否则记入 `skipped_non_result`。

同一语料上：候选对 3,959 → 556，跳过 non-result 3,292；判定 23 → 10
（4 scope / 2 complementary / 4 insufficient / 0 experimental）。

### 2.5 同一句的 LaTeX 重复不再拆成两条 claim

`On Urban100 ... σ=25\sigma=25` 与 `... σ=25` 是同一句的 HTML/MathML 双份
渲染。显示文本保留原文（便于回查），但 identity 提取前先把 `\sigma` 归一为
`σ`、去掉简单花括号、折叠重复小数和 `σ=25`/`5×5` 重复 token。两边的
condition 现在都读 25，P4 合并成一条，P5 不再把它们配成
`SCOPE_DIFFERENCE`。语料上只合并了 1 条，但正是 review pack 里 CP-08
的重复对。

回归：`tests/unit/test_claim_identity.py`。

## 3. 仍然不能说什么

- `TRUE_CONTRADICTION` 仍是 **0**。本语料没有可观测的正例，不能算召回；
  `contradiction_recall` 继续是 `NOT_MEASURED`，不能拿 10 条判定当分母。
- 10 条判定里仍有把方法描述当结果句配对的案例。它们是 P4 的
  identity/condition 提取问题，不是 P5 规则放宽就能解决的。
- 过滤表格行让“带 dataset 的 claim”从表格行回落到 prose：180/2,183
  （8.2%）有 dataset，159（7.3%）有 metric。这个下降是诚实的代价：这些
  事实仍在 Table Evidence / quantitative ledger，只是不再冒充 prose claim。
- 本文件只覆盖 20 篇图像复原缓存；没有覆盖 PDF 表格、扫描件或第二领域。

## 4. 复现

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\holdout_contradiction_quality.py `
    --ids-file docs\evaluation\holdout-ids-2026-11-12.txt
```

输出应显示 `claims 2281`、`assessments 10`、`EXPERIMENTAL_INCOMPATIBILITY 0`、
`TRUE_CONTRADICTION` 不出现。

## 5. 冻结的复核入口

`scripts/build_contradiction_review.py` 把当前 10 条判定写成盲审包
（`reports/contradiction-review/review_pack.md`），系统标签只放在
`private_key.json`，审阅者看不到。`scripts/score_contradiction_review.py`
在回填 `labels_filled.json` 后计算 exact、κ、分关系精确率和
`TRUE_CONTRADICTION` 召回；本包没有人工真矛盾时，召回明确写
`NOT_MEASURED`，不把 0 当成 0% 召回。

这 10 条只覆盖系统已经判定的对，不是候选对的随机样本，因此仍不能估计
总体 precision 或 recall；它先把错误类型固定下来，供下一轮扩大候选集。
