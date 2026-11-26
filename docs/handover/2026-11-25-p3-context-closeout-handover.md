# P3 context rubric · 交接收口文档（2026-11-25）

> 面向：接手本分支的下一个会话。读完这份应知道「今天做到哪、哪些结论能引、哪些不能引、下一步敲什么命令、该读哪些文件」，不需要回读前序对话。
>
> 权威文档（与本文冲突时以它们为准，并回来改本文）：
> - 评估记录 `docs/evaluation/2026-11-25-p3-context-evidence-next.md`
> - 人类决策 `human_decision.md` 的 **HD-036–HD-043**
> - 架构与进度 `architect.md` 的阶段表与「维护记录」2026-11-25 行
> - 指标口径 `README.md` 的 P3 段

---

## 0. 一句话状态

**P3 context rubric 已收口为 `CLOSED_DESCRIPTIVE`：只保留 `grounded` + `context_quality` 描述，`strong` / `load-bearing` 不作为 gate。** `report_citation_support` 仍是 `NOT_MEASURED`，P8 仍是 `PARTIAL`。

- HEAD：`f99b25c` 之后一次文档交接提交；以 `git log -1` 为准（本地 `master`，未 push）
- 工作树：已跟踪文件干净；未跟踪只剩 `.pytest_logs/` 与 `docs/evaluation/p3c_heldout_v34/work/`、`v35/work/llm_tri_agent/` 过程目录
- 最后一次全量：**982 passed / 2 skipped / 984 collected**；本轮提交前 P1/P6 定向 **13 passed**

---

## 1. 接手第一步

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
& 'D:\Git\cmd\git.exe' log --oneline -5
& 'D:\Git\cmd\git.exe' status --short
$env:PYTHONPATH='D:\ResearchOS\src;D:\ResearchOS\scripts'
& 'D:\Anaconda\python.exe' -m pytest -q
```

预期 `git log` 顶部是本次“交接文档”提交，其后依次为 `f99b25c` / `acd6e9f` / `1a667c4` / `e72684f`；`git` 不在 PATH 时用 `D:\Git\cmd\git.exe`。全量约 8 分钟；只改文档时不必重跑。

---

## 2. 先读什么

按顺序：

1. `docs/evaluation/2026-11-25-p3-context-evidence-next.md`（今天完整的生成端 v2、A/B、a2/a3、抽检与收口记录）
2. `human_decision.md` 的 **HD-036–HD-043**（尤其 HD-042 抽检、HD-043 收口）
3. `reports/p8-closeout-p3-context-v2/context-review/context_v1_v2_compare.md`（v1→v2 对比与输入对齐复评）
4. `reports/p8-closeout-p3-context-v2/context-review/context_v2_spotcheck_score.md`（12 条人工抽检负结果）
5. `architect.md` 的 P3 段与 2026-11-25 维护记录；`README.md` 的 P3 摘要
6. 代码：`src/research_os/reporting/memo.py`、`synthesis.py`、`scripts/judge_p3_context.py`、`compare_p3_context.py`、`tests/unit/test_report_synthesis.py`、`test_p3_context_review.py`

---

## 3. 今天完成了什么

| 环节 | 结果 |
|---|---|
| 生成端 v2 | `RunGraph.evidence_excerpts` + `memo.centered_evidence_excerpt`（900 字符窗口，仅 supporting evidence）；payload 附 `DOCUMENT CONTEXT (section, page)`；prompt 要求 context 给出被引句之外的文档级信息；数字白名单扩到 excerpt + 位置标签；预算 24k。重跑 **5/5 RENDERED、28 claims、0 rejected、40,035 tokens**；attempt1 因页码误拒存档 `-v2-attempt1/` |
| A rubric | v2 初评 28 条：strong 20 / adequate 1 / weak 7，grounded 23/28，load 23/28 |
| a2 | packet 补 `section`/`page_label`，prompt 只加位置规则；5 条中 3 条位置类改判 grounded，但仍暴露窗口宽度不一致 |
| a3 | packet 用生成端同一窗口函数重建 excerpt；**28/28 grounded、28/28 可接受、strong 24（85.7%）、weak 0、load 24/28**；a2/a3 一致率 85.7%、κ 0.6056 |
| 输入不对称核查 | **v2 的 5 条 grounded=no 全部是评审输入不对称，0 条捏造**；逐条对 chunk 原文验证 |
| 人工抽检 | 12 条盲表：4 条位置-only + 8 条 strong。用户统一判 **grounded=yes / load-bearing=no**；grounded 12/12 一致，load 仅 4/12；**a3 定向 strong 8/8 被判 no** |
| 收口 | HD-043：`grounded` + `context_quality` 描述保留；`strong`/`load-bearing` 不进 gate；位置/条件说明句统一 adequate、不承重 |

**提交**

- `1a667c4` P3 context rubric：v2 生成、输入对齐复评、人工抽检与收口
- `acd6e9f` P6 briefing + P1 5-task 对比与人工审阅工具链（补提交此前未跟踪代码）
- `f99b25c` v3.5 LLM tri-agent 标签与 packet 构建脚本

---

## 4. 关键数字

| 指标 | v1 | v2 |
|---|---:|---:|
| claims | 34 | 28 |
| exact `context+evidence` | 1/34（2.9%） | 4/28（14.3%） |
| 有 context 从句 | 34/34 | 28/28 |
| grounded | 34/34 | 28/28（构造性成立，见 §5） |
| 可接受（strong+adequate） | 30/34（A） | 28/28（a3） |
| strong | 15/34（A） | 24/28（a3） |
| load-bearing yes | 15/34（A） | 24/28（a3，**不进 gate**） |
| critical fact coverage | 11/15 | 12/15（002 source_coverage 2/3→1/3、004 3/3→1/3；2026-11-26 按 scorecard 勘误） |
| tokens | 32,440 | 40,035（attempt2）；attempt1 39,139；初评 24,480；a2+a3 33,226；本轮累计 136,880 |

人工抽检：grounded **12/12**；load-bearing **4/12**；a3 strong 定向样本 load-bearing=yes **0/8** 获支持。

---

## 5. 已定边界（不要重新讨论）

| 项 | 结论 | 理由 |
|---|---|---|
| rubric 定位 | `judge_p3_context` 只判 context，不判 citation support | 不改 `report_citation_support`，不改 P8 gate |
| 保留指标 | `grounded` + `context_quality` 描述 | 12/12 人工 grounded 稳定；A/B 的 5 类 quality 不收敛，不能当 gate |
| 不保留指标 | `strong` / `load-bearing` 不作为 gate 证据 | a3 定向 strong 8/8 被人工否定；不能外推为 24/28 全错，也不能机械 overlay 成 16/28 |
| 位置/条件句 | 位置/章节/条件说明 = grounded、adequate、**不承重** | 删掉不改变 finding 的范围；4 条位置-only 与 a3 4/4 一致 |
| grounded=100% | 部分构造性成立 | 生成端被限制只用同一窗口 + validator 数字白名单，judge 看同一窗口自然全过；真正有信息量的是 strong/load 比例与人工抽检 |
| 抽检样本 | 确定性、strong 富集、非随机 | 0/8 是对这 8 条的证伪，不是 prevalence 估计 |
| 5 条 grounded=no | 全是评审输入不对称，0 条捏造 | 位置元数据缺口 + judge 窗口前 250 字符 vs 生成端前 350 字符 |

---

## 6. 复现命令

环境：

```powershell
$env:PYTHONPATH='D:\ResearchOS\src;D:\ResearchOS\scripts'
```

重跑生成端 v2（会调用 DeepSeek；覆盖前先改 `--out` 到新目录）：

```powershell
& 'D:\Anaconda\python.exe' scripts\render_p3_synthesis.py `
  --mode llm --model deepseek-flash `
  --api-key-file D:\whale.txt `
  --out reports\p8-closeout-p3-context-v2
```

a3 复评（build → run → score；默认 report dir 是 v1，必须显式指定 v2）：

```powershell
& 'D:\Anaconda\python.exe' scripts\judge_p3_context.py `
  --report-dir reports\p8-closeout-p3-context-v2 `
  --out reports\p8-closeout-p3-context-v2\context-review `
  --prompt-profile a3 --stage build --expected-count 28
& 'D:\Anaconda\python.exe' scripts\judge_p3_context.py `
  --report-dir reports\p8-closeout-p3-context-v2 `
  --out reports\p8-closeout-p3-context-v2\context-review `
  --prompt-profile a3 --stage run --api-key-file D:\whale.txt
& 'D:\Anaconda\python.exe' scripts\judge_p3_context.py `
  --report-dir reports\p8-closeout-p3-context-v2 `
  --out reports\p8-closeout-p3-context-v2\context-review `
  --prompt-profile a3 --stage score --expected-count 28
```

a2/a3 对比（a3 是输入窗口敏感性复评，必须带 `--status`/`--note` 覆盖，否则落盘为默认的 `MODEL_MODEL_STABILITY_ONLY` 语义，与已有产物不一致；2026-11-26 复现时验证）：

```powershell
& 'D:\Anaconda\python.exe' scripts\compare_p3_context.py `
  --packet reports\p8-closeout-p3-context-v2\context-review\context_packet.json `
  --labels-a reports\p8-closeout-p3-context-v2\context-review\context_labels_a2.json `
  --labels-b reports\p8-closeout-p3-context-v2\context-review\context_labels_a3.json `
  --out reports\p8-closeout-p3-context-v2\context-review\context_compare_a3.json `
  --status MODEL_MODEL_INPUT_WINDOW_RECHECK `
  --note "Same model and same prompt text (a2=a3 sha); a3 packet rebuilds excerpts with the generator window function. Measures input-window sensitivity, not human calibration; no gate change."
```

v1 的 12 条 load-bearing 人工盲裁评分用 `scripts/score_p3_context_human.py`；v2 的 12 条抽检评分已落盘在 `context_v2_spotcheck_human_labels.json` / `context_v2_spotcheck_score.json` / `.md`，重算只需逐条对照两份标签，不另设 gate 脚本。

定向测试：

```powershell
& 'D:\Anaconda\python.exe' -m pytest tests\unit\test_report_synthesis.py tests\unit\test_p3_context_review.py -q
```

---

## 7. 下一步（按优先级）

1. ~~**002/004 source_coverage 取舍**~~ **已收口（HD-044，2026-11-26）**：接受 v2 10/15（v1 13/15）——缺失项均为表格指针碎片/偏题句/两版共缺，critical fact 无损失（11/15→12/15）；v1 的 13/15 含名义覆盖，引用须注明口径。不重跑、不加任务级规则。分析与决策见 `docs/evaluation/2026-11-26-p3-source-coverage-tradeoff.md`、`human_decision.md` HD-044。
2. ~~**P1 第二审阅者或停止**~~ **已收口（HD-045，2026-11-26）**：用户裁完剩余 3 条硬例（H01 unsupported / H02 partial / H03 supported），**A_v6 假支持 2/3 被证伪**；13 条硬例全部人工裁过，累计 50/175。P1 停在 `SCREENING_FULLTEXT_ONLY`，`report_citation_support` 保持 `NOT_MEASURED`。产物 `reports/full-paper-test-llm/p1-support-fulltext/spotcheck-hard3/`；重启 gate 升级需第二独立审阅者 + 含负例随机样本 + 范围限定规则冻结复测。
3. **v2.1 任务级规则**（P1 线全文判定补丁）：作为候选，需先冻结再复测。**已按 HD-045 封存**——属 gate 升级重启条件（第二审阅者 + 负例随机样本 + 规则冻结），未启动。
4. **若重启 load-bearing**：必须改 rubric 为「删掉后 finding 明显变宽/失真才算 yes」，并用随机（非 strong 富集）样本；否则不要再跑 API。
5. **不动的项**：P8 gate、`report_citation_support`、citation support 判官口径。

**2026-11-26 状态**：§7 第 1/2 项已收口（HD-044/045），第 3/4 项封存。剩余活线均在 W3b/P8 侧：v3.5 人工盲标（`PLANNED / TOOLING_READY / NOT_EXECUTED`，需 2 名未接触过本批 AI gold 的新标注者 + 第三裁决，约 12–18 人时；用户本人已审验 AI 标注，按方案 §3 不可担任本批盲标标注者）；round4 `citation_support` / `method_acquisition` 补测（需 API）；`contradiction_recall` 需真实矛盾正例标注。实施计划 §20.1 已同步至 v3.5 状态。

---

## 8. 文件地图

- v2 报告：`reports/p8-closeout-p3-context-v2/aioir_001.md`…`aioir_005.md`、`summary.json`、`scorecard.json`
- v2 评审：`reports/p8-closeout-p3-context-v2/context-review/context_packet.json`（v3 对齐窗口；旧窗口存档 `context_packet_v2window.json`）、`context_labels_a2/a3.json`、`context_score_a2/a3.json` / `.md`、`context_compare_a2/a3.json` / `.md`
- v2 抽检：`context_v2_spotcheck_blind.md`、`context_v2_spotcheck_position_only_score.md`、`context_v2_spotcheck_human_labels.json`、`context_v2_spotcheck_score.json` / `.md`
- v1：`reports/p8-closeout-p3-context/context-review/`（A/B、人工盲裁、`context_human_score.md`）
- 代码：`src/research_os/reporting/memo.py`、`synthesis.py`、`scripts/judge_p3_context.py`、`compare_p3_context.py`、`score_p3_context_human.py`、`tests/unit/test_report_synthesis.py`、`test_p3_context_review.py`
- 文档：`docs/evaluation/2026-11-25-p3-context-evidence-next.md`、`human_decision.md`（HD-036–043）、`architect.md`、`README.md`

---

## 9. 剩余未提交

只有 `docs/evaluation/p3c_heldout_v34/work/`、`v35/work/llm_tri_agent/` 过程目录；属日志/草稿，未纳入提交。`.pytest_logs/` 已于 2026-11-26 加入 `.gitignore`。
