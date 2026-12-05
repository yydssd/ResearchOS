# 五题基准的成本账（2026-12-05）

> 目的：§36 要求 A / B / ResearchOS 三方对比，此前只比了答案质量，`cost`
> 字段是空的。这份记录补上每条臂的 token 与墙钟时间，并说明哪些数字能比、
> 哪些不能。
> 模型 `deepseek-flash`；五个任务（`aioir_001`–`aioir_005`）；基线各跑 3 轮
> （每轮 10 次调用，共 30 次），ResearchOS 为确定性管线（0 次模型调用）。
> 逐轮数字与事实覆盖见 `2026-12-05-bench-r3-variance.md`。

## 1. 实测（3 轮）

| 臂 | prompt tokens（每轮） | completion tokens（每轮） | 墙钟（每轮） | 每轮均值 |
|---|---:|---:|---:|---:|
| Baseline A（整篇语料） | 272,144 | 15,565–19,729（均值 17,288） | 69.4–86.9 s | 77.0 s |
| Baseline B（chunk 检索） | 11,019 | 10,064–13,487（均值 11,231） | 43.6–59.8 s | 49.1 s |
| ResearchOS（确定性） | 0 | 0 | 45.2–45.7 s | 45.4 s |

3 轮合计 30 次调用：prompt 849,489、completion 85,558、墙钟 378.3 s。

A 的 prompt 是 B 的 **24.7 倍**，且三轮完全不变——A 每次都把同样五篇整文
塞进请求，prompt 是常数；变化只在 completion。B 的 completion 从 10.1k 到
13.5k，是无检索配额下的自然波动。

上一版单轮测得：A 292,203 tokens / 80.6 s、B 25,121 / 60.0 s、ROS 51.9 s。
ROS 那个 51.9 s 包含评分与 memo 渲染的基准开销；本表改用 scorecard 的
`wall_clock_seconds`，只计管线本身。

## 2. 这次改了什么

1. `baseline_runner._request_report` 读取响应的 `usage`，并用
   `time.perf_counter()` 记墙钟，写进 `Scorecard.cost`：
   `model` / `base_url` / `prompt_tokens` / `completion_tokens` /
   `total_tokens` / `elapsed_ms`。provider 不返回 `usage` 时记 `None`，
   不猜 token 数。
2. `scorecards.json` 增加 `totals`（调用数、prompt/completion 合计、总墙钟）；
   `--runs N` 的合并文件也走同一个 `summarize_totals`——第一版只在单轮文件里
   有汇总，3 轮文件又把它丢了，这轮实测时才发现。
3. ResearchOS 不需要新字段：score_run 本来就写 `llm_calls` /
   `llm_total_tokens` / `wall_clock_seconds`。早先那张表用的是外部计时，
   含评分开销，现已改回 scorecard 自己的口径。
   API key 不落盘：成本里只有模型名与 base_url。

## 3. 不能说什么

- 这不是质量对比。质量口径仍是 `reports/mvp5b2/panel`，成本只回答“花了多少”。
- 3 轮只够看轮间波动，不够外推：5 个固定任务，换语料结论会变。
- 没有价格表就不折算美元：仓库默认不带价目，硬给一个 USD 上限等于编造。
  要折算时用当时官方价目单独记录（参见 `docs/evaluation/2026-11-22-p8-cost-usd.md`
  的做法）。
- ResearchOS 的 0 token 只说明这条臂不调模型，不说明它“免费”：墙钟 45.4 s
  是本机 CPU 时间，没有折算算力成本。

## 4. 复现

```powershell
$env:RESEARCHOS_LLM_API_KEY = (Get-Content D:\whale.txt -TotalCount 1).Trim()
D:\Anaconda\python.exe scripts\run_baseline_api.py `
  --task aioir_001 --task aioir_002 --task aioir_003 --task aioir_004 --task aioir_005 `
  --variant all --out reports\bench-p8-baseline5-r3 `
  --model deepseek-flash --base-url https://api.deepseek.com/v1 --runs 3

$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/bench-p8-ros5-r3/run1/bench.db'
D:\Anaconda\python.exe -m research_os.cli bench `
  --task aioir_001 --task aioir_002 --task aioir_003 --task aioir_004 --task aioir_005 `
  --out reports\bench-p8-ros5-r3\run1
```

ROS 换 `run2` / `run3` 目录与对应 db 重跑两遍即可。

产物：`reports/bench-p8-baseline5-r3/scorecards.json`（含 `totals`）、
`reports/bench-p8-ros5-r3/run{1,2,3}/scorecard.json`。都在 `.gitignore` 的
`reports/` 下，数字以本文件与方差文档为准。
