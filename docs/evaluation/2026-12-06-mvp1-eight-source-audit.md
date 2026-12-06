# MVP-1 8/8 独立复核（2026-12-06）

对象：`reports/mvp1-flowtest-12-eight-final2/flow.db`，run `run_4e5c90b987d2`。

## 结论

- **机械验收 PASS**：`scripts/mvp1_acceptance.py` 12/12；8 个来源全部有本地
  PDF，3,084/3,084 evidence 偏移可逐字切回，12/12 report claim 有完整链。
- **“0 条 EXPERIMENTAL_INCOMPATIBILITY”对本 DB 为真**，81 条判定的分布是
  55 SCOPE / 16 COMPLEMENTARY / 10 INSUFFICIENT / 0 EXPERIMENTAL。
- **但不能据此说“跨论文矛盾比较是干净的”**：81 条里 80 条是同一篇论文内部的
  claim 互比；唯一 1 条跨来源配对还是“表格文本 vs prose”，双方不是同一测量。
  本轮跨来源、同 scope 的可判配对实际为 **0**。
- **claim 数值卫生仍有缺口**：15 条 claim 的 identity 包含不可能的数值或明显
  从表格/时间轴误读的数字，20 条判定触及这些 claim；它们没有造成本轮
  EXPERIMENTAL，但不能当作高质量数值证据。

## 复核数字

| 项目 | 结果 |
|---|---|
| sources | 8 / 8 有 `local_path` |
| evidence | 3,084；偏移 3,084/3,084 |
| claims | 1,080 total / 1,050 SUPPORTED |
| assessments | 81（55 SCOPE / 16 COMPL / 10 INSUFF / 0 EXP） |
| report claims | 12/12 可追溯 |
| memo | 76,079 字符 |

八篇来源的 evidence / supported-claim 覆盖：

| 来源 | evidence | claims |
|---|---:|---:|
| WaveDM | 495 | 154 |
| Plug-and-Play | 461 | 162 |
| Group-Based Sparse | 433 | 190 |
| ClusIR | 417 | 144 |
| Learning Continuous Wasserstein | 394 | 141 |
| Uformer | 374 | 133 |
| ImIR | 303 | 77 |
| WeatherBench | 207 | 49 |

## 发现 1：判定集几乎全是同源配对

用 `claim → evidence → source_version` 回查 81 条判定：

- **80 条**的双方 evidence 来自同一个 `source_version_id`。
- **1 条**跨来源：`con_9319a58d484317a0`，一方是 BaryIR 的平均 PSNR 增益
  prose，另一方是表格文本（`psnr=20.45;ssim=18.289`），不是同一基准、同一
  方法的两次读数。
- 因此本轮没有可用的“跨论文同 scope 两次读数”分母；`contradiction_recall`
  仍是 `NOT_MEASURED`，不是 0%。

原因之一在 identity 设计：本文方法写成 `self@sv_<version>`，不同论文的
self claim 天然不会同组；只有显式第三方方法名（如 `baryir`、`promptir`）才
可能跨来源配对。本轮这样的配对很少，且没有一对形成同 scope 数值冲突。

## 发现 2：数值误读仍会制造“非结果 claim”

按“SSIM 绝对值 > 1、PSNR 绝对值 < 5 或 > 100”做脚本筛查，命中 **15 条
claim**；其中 20 条判定涉及这些 claim（16 SCOPE / 2 COMPL / 2 INSUFF）。
它们没有进入 EXPERIMENTAL，但会污染 scope/complementary 的解释。

代表例子：

| claim | identity 数值 | 原文问题 |
|---|---|---|
| `c_c80cf53da78e` | `psnr=600.0` | 把 `t = 600` 的采样时刻当成 PSNR |
| `c_32526c69e173` | `psnr=600.0` | 同上，`t < 600` 的时间条件 |
| `c_e1fec03ce131` | `psnr=50.0;ssim=50.0` | 把表格的 `σ=50` 噪声级当成分数 |
| `c_02e5f8ec8e89` | `psnr=20.45;ssim=18.289` | 把 SSIM 行的 18.289 当 SSIM 分数 |
| `c_b52a4a8bdb6d` | `ssim=32.68` | 把 `PSNR/SSIM` 的 PSNR 值同时给了 SSIM |
| `c_9ec78f8d1b13` | `psnr=32.68;ssim=32.68` | `32.68/0.922` 的斜杠配对未拆开 |

这属于 P5/表格读取层的已知风险，不是本轮 delta 修复能覆盖的；若要做“效果
结论可发布”，需要先加数值硬约束或表格行结构化，而不是继续扩大篇数。

## 判定

| 项 | 状态 |
|---|---|
| MVP-1 §36 机械验收 | **PASS** |
| 8/8 全文证据扩容 | **PASS** |
| 假 EXPERIMENTAL 清零（本 DB） | **PASS** |
| 跨论文矛盾能力 | **NOT_MEASURED**（0 个可用跨来源同 scope 配对） |
| claim 数值卫生 | **OPEN**（15 条不可能/误读数值） |

## 不能说什么

- 不能说“0 条 EXPERIMENTAL”等于“系统能正确判断跨论文矛盾”；本轮实际没有
  跨论文同 scope 的数值对。
- 不能说 8/8 全文等于“证据质量已验收”；表格/时间轴误读仍会产生非结果 claim。
- 不能把 55 条 SCOPE_DIFFERENCE 当作 55 个真实范围差异；其中不少是平均 vs
  单基准、不同任务或表格文本造成的。

原始逐对审计材料：`reports/mvp1-flowtest-12-eight-final2/assessment-audit.md`
（本地 gitignored）。
