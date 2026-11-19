# P3：Report Synthesis（真实 `deepseek-flash` + 离线基线）

- **日期**：2026-11-18
- **状态**：**LLM RUN 5/5（real `deepseek-flash`）；`report_citation_support` 仍 `NOT_MEASURED`**
- **代码**：`src/research_os/reporting/synthesis.py`、`src/research_os/reporting/artifacts.py`
- **脚本**：`scripts/render_p3_synthesis.py`
- **测试**：`tests/unit/test_report_synthesis.py`（5 passed）、`test_openai_compat.py` 新增 generic `response_model` 用例
- **真实产物**：`reports/p8-closeout-p3/`（LLM，5 个 round4 run）；`reports/p8-closeout-p3-offline/`（离线基线，独立目录）
- **模型/成本**：5 次调用，prompt **6,763** / completion **14,138** / total **20,901** tokens；`cost_usd=None`（未配价目，不写 0）

## 做了什么

1. `ReportClaim`：一条报告句 + `evidence_ids` + `claim_ids` + `mode`；渲染器不再假设报告句一定来自某个 ledger claim。
2. `render_report_claims()`：从已选/已合成的 `ReportClaim` 渲染短报告；`render_research_report()` 保留为 P2 抽取式路径。
3. `synthesis.py`：
   - `SynthesisResponse` / `SynthesisClaimDraft` 严格 schema；
   - `validate_synthesis()`：拒绝未知 evidence/claim id、未知数字、逐字复制、过短/过长/重复句；
   - `ReportSynthesizer`：一次 JSON-mode LLM 调用；
   - `synthesize_offline()`：无 API 的确定性归因/改写基线；
   - `synthesis_metrics()`：report 层指标，`report_citation_support` 固定 `NOT_MEASURED`。
4. `OpenAICompatibleProvider.generate()` 现在尊重调用方传入的 `response_model`；默认仍解析为 `MethodDescriptionResponse`，旧链路不变。
5. `scripts/render_p3_synthesis.py`：`--mode offline|llm`、`--base-url`、`--api-key-file`、`--task`；`llm` 无 key 时**直接失败**，不静默回退。

## 真实 LLM 结果（round4 5/5）

| task | report claims | verbatim | synthesis rate | fact coverage | source coverage | locatability | concision | prompt/completion |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| aioir_001 | 5 | 0.0 | 1.0 | 0.667 | 0.667 | 1.0 | 429.0 | 1,418 / 2,389 |
| aioir_002 | 7 | 0.0 | 1.0 | 0.667 | 1.0 | 1.0 | 367.7 | 1,267 / 2,738 |
| aioir_003 | 7 | 0.0 | 1.0 | 0.667 | 1.0 | 1.0 | 380.6 | 1,322 / 1,956 |
| aioir_004 | 8 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 293.1 | 1,444 / 3,208 |
| aioir_005 | 8 | 0.0 | 1.0 | 0.333 | 1.0 | 1.0 | 359.3 | 1,312 / 3,847 |

`rejected` 5/5 为 **0**；`report_citation_support` 5/5 `NOT_MEASURED`；`report_unsupported_rate` 5/5 `NOT_MEASURED`。

### 质量观察

- 模型确实改写了句子，例如 aioir_001：
  > “Across four all-in-one restoration benchmarks, AnyIR reaches state-of-the-art performance while decreasing model parameters by 84% and FLOPs by 80% relative to the baseline.”
- 报告从 P2 的 12 条引文变成 **5–8 条综合句**，且每条仍带 evidence id。
- aioir_001 的 `report_source_coverage=0.667` 是因为模型只引用了 2/3 sources；这是真实的覆盖缺口，不是渲染 bug。

### 必须说清的 metric 限制

`report_critical_fact_coverage` 仍沿用 P2 的**逐字短语**匹配（`must_match` 子串）。真实综合句会改写措辞，所以该指标**低估**了语义覆盖：

- aioir_005 的 report 第 1 句已写 “PSNR drop to 24.75 dB”，语义覆盖 cf1，但因 `must_match` 是 `"PSNR dropping to 24.75 dB"`，被判未覆盖；报告因此显示 `0.333`，不是模型完全漏掉。
- 这不是把 0.333 改高，而是说明：**P3 需要 paraphrase-robust fact coverage，不能直接沿用 P2 的 exact-phrase 指标做主分**。

## 离线基线结果（独立目录，0 API）

| task | claims | verbatim | fact coverage | source coverage | concision |
|---|---:|---:|---:|---:|---:|
| aioir_001 | 12 | 0.0 | 0.667 | 1.0 | 388.8 |
| aioir_002 | 12 | 0.0 | 0.667 | 1.0 | 369.5 |
| aioir_003 | 12 | 0.0 | 1.0 | 1.0 | 373.9 |
| aioir_004 | 12 | 0.0 | 1.0 | 1.0 | 346.3 |
| aioir_005 | 12 | 0.0 | 0.667 | 1.0 | 367.5 |

离线基线只是“归因 + 少量安全改写”，不是抽象综合；保留它用于对照“结构通了但质量未证”的起点。

## 边界

- `report_verbatim_rate=0.0` 只证明不是 evidence 原句，**不证明语义保真或质量**；真正的支持判定仍要 report-level judge + 真人校准。
- `report_synthesis_rate=1.0` 只表示使用了非 extractive 模式，不是质量分。
- `report_citation_support` / `report_unsupported_rate` 全 `NOT_MEASURED`，不能拿 `0.0` 或“0 rejected”冒充质量。
- 真实 LLM 调用用了临时 key 文件；脚本只读取、不打印 key，key 未写入仓库。
- `render_memo` 未改动。

## 复现

```powershell
$env:PYTHONPATH="D:\ResearchOS\src"

# 离线基线，0 API
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\render_p3_synthesis.py" --mode offline `
  --out "D:\ResearchOS\reports\p8-closeout-p3-offline"

# 真实 LLM（key 文件一行，脚本只读不打印）
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\render_p3_synthesis.py" `
  --mode llm --model deepseek-flash --base-url "https://api.deepseek.com" `
  --api-key-file "C:\Users\11453\AppData\Local\Temp\researchos_deepseek_key.txt"
```

## Report-level judge（P3b）

真实 35 条 report claim 已全部双判，并加同任务、不同来源的错误证据对照：

| 项 | 结果 |
|---|---|
| n | 35 |
| A / B 标签 | A 35 supported；B 34 supported + 1 partial |
| A/B 原始一致率 | **0.9714**（34/35） |
| Cohen κ | **0.0**（A 只用 supported，prevalence-degenerate） |
| PABAK | **0.9429** |
| 错误证据对照 | A **35/35** unsupported；B **35/35** unsupported |
| A/B 调用 | 8 次（judge 4 + contrast 4） |
| tokens | prompt **43,402** / completion **13,819** / total **57,221** |
| 状态 | **SCREENING_ONLY**（κ<0.60，不能当主指标） |

独立子 agent 盲标：**34 supported / 1 partial**。两条争议做了证据裁决，不按多数票掩盖：

| claim | A | B | subagent | 裁决 | 依据 |
|---|---|---|---|---|---|
| `report:aioir_005:01` | supported | partial | supported | **partial** | 报告丢了 “reducing diffusion steps” 限定；24.75 dB 是与该设置绑定的 |
| `report:aioir_004:03` | supported | supported | partial | **partial** | 同段脚注明确说 DeepUPE5 的量化结果 [100] 是错的，0.69 dB 不是干净的支持 |

证据裁决后：**33 supported / 2 partial**；strict **0.9429**，lenient **1.0**。这不是人类校准；`SCREENING_ONLY` 的 κ 门禁仍未满足。

产物：`docs/evaluation/report-support-full/{judge_A_labels.json,judge_B_labels.json,contrast_*_labels.json,score.json,score.md,labels_subagent.json,calibration.json,calibration.md}`；脚本 `scripts/judge_report_support.py`、`scripts/score_report_support.py`、`scripts/calibrate_report_support.py`；测试 `tests/unit/test_report_support_packet.py`（6 passed）。

## 下一步

1. 对 `aioir_005:01` 和 `aioir_004:03` 做真人确认；若确认 partial，把 report-level strict 固定为 **33/35**，并保留 lenient 1.0。
2. 若要升级为 `MEASURED`，需要 ≥30 条真人标签且 κ≥0.60；当前只有模型 judge + 子 agent，不能替代。
3. 把 `report_critical_fact_coverage` 换成 paraphrase-robust 口径（数字+来源+关键实体），并保留 exact-phrase 版本作对照。
4. 若 judge 仍出现全 supported 的退化分布，先收紧 judge prompt/增加负类对照，而不是直接采信 strict=1.0。

