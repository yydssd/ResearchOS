# 五题基准的三轮重跑：轮间波动（2026-12-05）

> 上一版 panel 只有基线 2 轮、ResearchOS 1 轮，只能看到“有波动”，给不出
> 幅度。这份记录把三方各重跑 3 轮，用同一套打分函数，回答三个具体问题：
> 基线的事实覆盖稳不稳、ResearchOS 的确定性管线是否可复现、每轮花多少。
> 质量的主结论仍是 `2026-12-04-mvp5-panel.md` 的“不能宣称 ResearchOS 更
> 优”；这里只补波动，不改判词。

## 1. 设置

- 任务：`aioir_001`–`aioir_005`，每题 3 个关键事实、3 个指定来源。
- Baseline A：整篇语料一次请求；Baseline B：chunk 检索后一次请求。
  两者 `deepseek-flash`，`temperature` 未显式设置（服务端默认），各 3 轮。
- ResearchOS：本地 `bench` 路径，确定性管线，无模型调用（`llm_calls=0`），
  3 轮重复。
- 输出目录：`reports/bench-p8-baseline5-r3/run{1,2,3}`、
  `reports/bench-p8-ros5-r3/run{1,2,3}`。与已裁决的
  `reports/mvp5b2/panel` 所用目录分开，不覆盖旧数据。
- 打分：基线的录制报告用 `comparison.score_baseline_report` 重算，与 panel
  同一函数；ResearchOS 用 `researchos_report_summary`。事实分母仍是每轮
  15（5 题 × 3 事实），不是把两轮并成 30。

## 2. 结果

| 臂 | 严格事实覆盖（每轮 /15） | 均值±sd | 来源覆盖 | 引用可定位 | 报告 claim |
|---|---|---|---|---|---|
| Baseline A | 2 · 3 · 3 | 2.67 ± 0.58 | 12 · 11 · 11 | 29 · 29 · 28（/30） | 30 · 29 · 30 |
| Baseline B | 1 · 1 · 1 | 1.00 ± 0.00 | 9 · 9 · 9 | 29 · 29 · 30（/30） | 29 · 30 · 30 |
| ResearchOS | 12 · 12 · 12 | 12.00 ± 0.00 | 13 · 13 · 13 | 60 · 60 · 60（/60） | 60 · 60 · 60 |

| 臂 | prompt tokens（每轮） | completion tokens（每轮） | 墙钟（每轮） |
|---|---:|---:|---:|
| Baseline A | 272,144（恒定） | 15,565 · 19,729 · 16,571 | 74.8 · 86.9 · 69.4 s |
| Baseline B | 11,019（恒定） | 13,487 · 10,142 · 10,064 | 59.8 · 43.6 · 43.8 s |
| ResearchOS | 0 | 0 | 45.7 · 45.2 · 45.4 s |

3 轮合计 30 次调用：849,489 prompt + 85,558 completion tokens，378.3 s。

## 3. 怎么读

**基线的事实覆盖确实在跳。** A 三轮拿到 2 / 3 / 3 个事实，B 三轮都是 1 个。
逐题看，A 的三轮是 `001:1 004:1`、`001:1 003:1 004:1`、`001:2 004:1`——同样
的输入，`aioir_003` 从 0 跳到 1 又掉回 0，`aioir_001` 从 1 变到 2。任务级
归属会整格翻转，所以单轮 2/15 与 3/15 的差别不该读成“模型变好了”。

**ResearchOS 的 sd=0 是构造性的，不是稳定性的证据。** 这条臂不采样：给定
同一语料，抽取与配对是确定性的，重复三轮本来就应该一模一样。它能说明的
只有“可复现”——同一输入不漂移；不能说明换语料还稳。要测后一件事，需要
另一批任务，而不是同一批重跑。

**三轮的极值仍不重叠。** 基线 A 三轮最高 3/15，ResearchOS 三轮最低
12/15。这个差距远大于观察到的轮间波动（±0.58 个事实）。但样本是 5 个
固定任务、3 轮，不做显著性检验，也不外推到别的任务集；而且事实匹配用的是
`must_match` 短语，抽取式 claim 天然占优（详见 panel 的口径说明）。

**时间不要读到最后一位。** A 的墙钟 69.4–86.9 s（sd 9.0 s）、B 43.6–59.8 s
（sd 9.3 s），波动主要来自网络与服务端排队，不是本地算力；ResearchOS
45.2–45.7 s（sd 0.3 s）才是本机 CPU 时间的真实重复精度。

**prompt 恒定是结构性的。** A 每轮都把同样五篇整文塞进去，B 每轮都是同样
的 chunk 检索，所以 prompt 三轮完全一致；变化只在 completion（A 15.6k–
19.7k，B 10.1k–13.5k）。拿 prompt 的倍数（24.7×）当成本差距是成立的，拿
completion 的单轮差值当结论则不成立。

## 4. 复现

```powershell
$env:RESEARCHOS_LLM_API_KEY = (Get-Content D:\whale.txt -TotalCount 1).Trim()
D:\Anaconda\python.exe scripts\run_baseline_api.py `
  --task aioir_001 --task aioir_002 --task aioir_003 --task aioir_004 --task aioir_005 `
  --variant all --out reports\bench-p8-baseline5-r3 `
  --model deepseek-flash --base-url https://api.deepseek.com/v1 --runs 3
```

ResearchOS 三轮各用独立目录与 sqlite：

```powershell
$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/bench-p8-ros5-r3/run1/bench.db'
D:\Anaconda\python.exe -m research_os.cli bench `
  --task aioir_001 --task aioir_002 --task aioir_003 --task aioir_004 --task aioir_005 `
  --out reports\bench-p8-ros5-r3\run1
```

汇总：`D:\Anaconda\python.exe scripts\bench_r3_summary.py`（读上面两组
`reports/` 目录，按 panel 同一套函数重算并打印每轮与均值±sd）。
