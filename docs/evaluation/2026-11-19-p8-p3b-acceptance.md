# P3b 完整测试与验收记录

- **日期**：2026-11-19（Asia/Shanghai）
- **范围**：P3 report synthesis（真实 `deepseek-flash`，5/5）+ P3b report-level judge（35 条，A/B 双判 + 错误证据对照 + 独立子 agent 校准）
- **仓库**：`D:\ResearchOS`；HEAD `c3db117`；工作树未 commit
- **结论**：**P3/P3b 链路验收通过；`report_citation_support` 仍为 `SCREENING_ONLY`，P8 仍为 `PARTIAL`**

## 1. 测试

### 全量

```powershell
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest "D:\ResearchOS\tests" --tb=short --disable-warnings
```

结果：**688 passed, 2 skipped, 1 warning in 195.85s**（Python 3.12.15 / pytest 9.1.1）。2 个 skip 是 opt-in 在线网络用例；1 条 warning 是 `fastapi/starlette` 的 `httpx` 弃用提示，不是失败。

### P3/P3b 定向

```powershell
& "D:\Anaconda\envs\reOS\python.exe" -m pytest -q `
  "D:\ResearchOS\tests\unit\test_report_support_packet.py" `
  "D:\ResearchOS\tests\unit\test_report_synthesis.py"
```

结果：**11 passed**（report-support 6 + report-synthesis 5）。

覆盖点：
- markdown finding 解析、35 条唯一 id；
- A/B packet 字节相同、35 条全 double、35 对错误证据；
- 证据 excerpt 必须包含 evidence 句子；
- 标签 id 对齐与 score 的 κ/PABAK/退化提示；
- LLM 合成 schema/数字/逐字复制校验。

## 2. 产物独立校验

| 检查 | 结果 |
|---|---|
| P3 报告数 | 5 个任务，35 条 finding |
| report claim 数 | 5/7/7/8/8 = **35** |
| packet claim 数 / 唯一 id | 35 / 35 |
| A/B packet | 字节相同，sha256 与 manifest 一致 |
| 双判拆分 | 35 double / 0 single |
| 错误证据对照 | 35 对；**0** 条同源、**0** 条跨 run |
| 标签集合 | A/B/contrast A/contrast B/子 agent 均与 35 个 claim_id 完全一致 |
| A 标签 | 35 supported |
| B 标签 | 34 supported + 1 partial |
| 错误证据拒绝 | A **35/35** unsupported；B **35/35** unsupported |
| 子 agent | 34 supported + 1 partial，35 条顺序/集合一致 |
| score | n=35、agreement **0.9714**、κ **0.0**、PABAK **0.9429**、`SCREENING_ONLY` |
| 校准 | 裁决后 **33 supported / 2 partial**，strict **0.9429**、lenient **1.0** |
| 密钥 | 仓库文本文件 `sk-...` 命中 **0**；`.env` 不存在；key 未入仓库 |

## 3. 指标口径

### P3 合成（真实 `deepseek-flash`）

| task | claims | verbatim | fact coverage | source coverage | prompt/completion |
|---|---:|---:|---:|---:|---:|
| aioir_001 | 5 | 0.0 | 0.667 | 0.667 | 1,418 / 2,389 |
| aioir_002 | 7 | 0.0 | 0.667 | 1.0 | 1,267 / 2,738 |
| aioir_003 | 7 | 0.0 | 0.667 | 1.0 | 1,322 / 1,956 |
| aioir_004 | 8 | 0.0 | 1.0 | 1.0 | 1,444 / 3,208 |
| aioir_005 | 8 | 0.0 | 0.333 | 1.0 | 1,312 / 3,847 |

合计 **20,901 tokens**；`rejected=0`；`cost_usd=None`（未配价目）。  
`report_verbatim_rate=0` 只证明“不是原句”，不是质量分；`report_critical_fact_coverage` 仍是 exact-phrase 口径，对改写句低估（aioir_005 的 cf1 语义已覆盖但显示未覆盖）。

### P3b report-level judge

- 35 条全部双判；A/B raw agreement **0.9714**，但 κ=**0.0**（A 只用 supported，prevalence-degenerate）；
- PABAK **0.9429** 只作诊断；
- 错误证据 A/B 各 **35/35** unsupported，说明判官不是“全 supported”；
- 8 次 judge/contrast 调用：**43,402 prompt / 13,819 completion / 57,221 total tokens**；
- 两条争议：`aioir_005:01`（丢 “reducing diffusion steps” 限定）、`aioir_004:03`（源脚注称 DeepUPE5 分数有误）；
- 裁决后 **33/35 supported**，strict **0.9429**，lenient **1.0**。

## 4. 验收判定

### 通过

- P3 合成链路：真实 LLM 5/5、0 rejected、引用 id 全部可追溯、`render_memo` 未改；
- P3b packet：35 条、A/B 字节相同、全双判、35 对异源错误证据；
- judge 负类对照：A/B 均 35/35 unsupported；
- 子 agent 盲标与证据裁决：两条真实争议被记录，不用多数票掩盖；
- 测试：全量 688 passed / 2 skipped，P3/P3b 定向 11 passed；
- 文档/产物/密钥：路径完整、口径一致、仓库无 key。

### 不通过 / 不能升级为主指标

- `report_citation_support` **仍是 SCREENING_ONLY**：κ=0，且只有模型 judge + 子 agent，**没有真人校准**；
- `report_unsupported_rate` 仍 `NOT_MEASURED`；
- `report_critical_fact_coverage` 的 exact-phrase 口径对改写句不适用；
- `cost_usd=None`，USD 实价未测；
- P3 scorecard 里的每任务 `report_citation_support` 仍是生成时的 `NOT_MEASURED`；外部 `score.json` 的筛查值不能回填成 per-task `MEASURED`。

## 5. 接受的状态

**P3/P3b = 通过（screening）**；**P8 = PARTIAL**。  
可以用于内部诊断、错误分析和下一轮 prompt/指标设计；不能用于对外宣称“报告引用支持率 94.29%”或“P8 已完成”。

## 6. 交付物

- `docs/evaluation/report-support-full/score.md` / `score.json`
- `docs/evaluation/report-support-full/calibration.md` / `calibration.json`
- `docs/evaluation/report-support-full/packet_manifest.json`
- `docs/evaluation/report-support-full/labels_subagent.json`
- `docs/evaluation/2026-11-18-p8-p3-report-synthesis.md`
- `docs/evaluation/2026-11-19-p8-p3b-acceptance.md`（本文件）
