# MVP 可读简报与结论追溯 — 2026-12-04

基线：`7208e70`（P8 五题基准已提交，未推送）。

## 问题

`research-os run` 只写 `RUN_ID.md`，这是完整 claim/evidence 账本；五题基准里单份
raw memo 约 30 万字符。它可审计，但不是 MVP 的“一条命令给出研究报告”。结论段也只有
两条计数句，没有结论句 → claim 的显式映射。

## 改动

1. **`run` 同时写 `RUN_ID.brief.md`**。`supervisor._synthesize` 在写完 raw memo 后调用
   `build_briefing_from_run` + `render_briefing`。brief 是预算内的 3–8 个 finding，每条
   claim 带 `claim id`，每条 evidence 带 `source version / location`。
   `run` 的退出对象新增 `brief_path`，CLI 打印 `brief:`；`brief` 命令仍可单独重生。
2. **brief 的 Executive Conclusion 增加 `Selected findings`**：F1/F2… 各自列出
   `claim id`。这样 brief 从结论句就能跳到 claim，再到 Key Findings 的 evidence 与 location。
3. **新增 `research-os inspect-conclusion RUN_ID`**。读取 `CONCLUSION_BASIS` 事件，
   把每个结论句映射到 claim，再用与 `inspect-claim` 相同的 `_trace_chain` 展开
   claim → evidence → source version → location；支持 `--db` 指向独立 SQLite。
4. `_trace_chain` 从 `inspect_claim` 抽出，两个 inspect 命令共用，避免两套定位逻辑。

## 验收

- `test_vertical_slice`：`run` 后 `.brief.md` 存在，含 `# Key Findings`、claim id，
  且短于 raw memo。
- `test_report_briefing`：Executive Conclusion 必须包含 F1–F4 对应的 `claim id`。
- `test_conclusion_basis` 新增：
  - `inspect_conclusion` 返回 `MEASURED`，2 个结论句，每个 claim 的 chain 都有
    `source_version_id / source_location / char_range / content_hash`；
  - 没有 `CONCLUSION_BASIS` 事件的 run 返回 `NOT_MEASURED`，不伪造链路。
- 单任务实测（`reports/bench-brief-probe`）：raw memo **297,190 B**，brief **22,355 B**
  （7.5%）；brief 结论列出 6 个 finding、18 个 claim id。
- `inspect-conclusion run_3dba1a79dca5 --db ...` 返回 2 句 / 204 个 raw ledger claim，
  首个 claim 链定位到 `p.5 · chars 62-221`。
- 本地一条命令实测：`run --question ... --source tests/fixtures/sample_paper.md`
  打印 `report:` 与 `brief:`；raw memo 5,872 B，brief 4,959 B，结论列出 2 个 finding、
  4 个 claim id；`inspect-conclusion` 返回 2 句 / 4 个 claim，首条定位
  `md · Results · chars 0-94`。
- 全量回归：同一组 23 failed，全部为 `reports/` 产物缺失，无新增失败。

## 边界

- brief 的 finding 仍由现有 `build_briefing` 规则选择，不调用模型；它不会凭空生成
  结论。没有 eligible finding 时明确写“未选出”，不是零质量。
- `inspect-conclusion` 映射的是 raw memo 的计数结论，两个句子都挂到全部 204 个
  SUPPORTED claim，属于“可追溯但粒度粗”；真正可读的结论→claim 粒度在 brief 的
  `Selected findings` 里。要彻底解决，需要让 raw memo 的结论段本身写成事实句，
  这会改变冻结的 memo 字节契约。
- 未修正 baseline citation support、未跑 live source coverage；MVP DoD 仍未全绿。
- 未调用付费模型；未推送。
