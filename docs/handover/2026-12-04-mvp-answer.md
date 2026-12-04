# 2026-12-04 · MVP-1 单命令与表格回答

## 一、`run --question` 成为真正的单命令

§36 的验收命令没有 `--live`，但此前 `run --question` 只建一条 CREATED 记录，
提示用户再传 `--source`。现在：

- 不给 `--source` 时默认走实时检索链（`--live` 仍可显式写）。
- `--source` 仍走本地垂直切片；两者同时给仍然拒绝。
- 没有配置 provider 时在 `init_db()` 之前拒绝，不会留下空 run。
- README 的入口改成不带 `--live` 的命令。

## 二、表格问题在 brief 里也得到回答

FReSH-IR 实测（`.holdout_cache/2609.02839.html`，问题
"Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?"）：

```
# Table Answer

- Table 1 · PSNR-Y（Average）：AdaIR† 31.58 dB vs FReSH-IR 31.11 dB；AdaIR† 更高 0.47 dB。
- Table 1 · Runtime：FReSH-IR 11.42 ms vs AdaIR† 58.64 ms；FReSH-IR 更低 47.22 ms。
- 结论：问题要求的联合比较不成立——AdaIR† 在 1 项领先, FReSH-IR 在 1 项领先。

**Footnotes:**
- AdaIR†：The values for † methods are collected from [18].
```

每条比较后面还带两行证据的 id（`e_8247442bf700`, `e_b5ba1c2ec49c`），
可以回到 memo 的 Table Evidence 查到行列与来源。

brief 只在**问题点名了某个指标、且至少两个方法在该指标上都有值**时输出 Table Answer；
"better / faster / compare / beat / vs" 这类比较问句也算点名。否则表格再全也不往简报里
塞一段没人问的比较。完整 memo 用同一道门，但只要求"问题点名指标或比较"——没有可比数值时
仍会打印"不足以判断"，把缺口说清楚；方法类问题的 memo 不再出现无关的表格结论。

之前有两处问题：

1. **假缺口**：已经比较了 PSNR-Y，却又打印"问题中的 PSNR 没有两个方法的可比数值"。
   原因是 missing 检查比较精确指标名，另一张表里只有单方法的 "PSNR" 列就算成缺口。
   现在按指标 token 判断：同一指标族（PSNR / PSNR-Y）已比较就不再报缺；真正没回答的
   指标（如 SSIM）仍会列一次。
2. **brief 不回答**：完整 memo 有 Table Answer，但 `.brief.md` 只有文字 finding。
   `render_briefing` 现在在解析到表格数值时输出同一个 Table Answer 块；`brief` 命令
   也把 graph 传进去。没有表格数值时不输出该块。

## 三、测试

- `test_memo_table.py`
  - `test_same_metric_family_is_not_reported_missing`：PSNR-Y 已比较时不再报 PSNR 缺口。
  - `test_a_metric_the_question_asked_for_and_no_table_compares_is_listed_once`：SSIM 真缺，
    只报一次。
  - `test_brief_prints_the_same_table_answer_as_the_memo` / `..._omits_...`。
  - `test_brief_omits_table_answer_when_question_names_no_metric`：问方法、不问指标时不输出。
  - `test_table_answer_lines_cite_the_two_rows_they_compared`：比较行带两条证据 id。
- `test_cli_run_live.py::test_question_alone_is_the_one_command_and_refuses_without_a_provider`：
  单命令默认 live，无 provider 时在建 run 前退出。
- 相关套件：`test_memo_table`、`test_report_briefing`、`test_vertical_slice`、
  `test_cli_run_live` 全过。

## 四、边界

- 实时链仍需要网络与 provider；本次没有在真实网络下重跑 discovery。
- Table Answer 只在解析到表格数值时出现；PDF 复杂表格仍未覆盖（既定限制）。
- §36 的三方基准与人工校准仍未完成，仍是"本地可追溯原型"。
