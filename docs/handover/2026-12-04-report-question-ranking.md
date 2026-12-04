# 2026-12-04 — report/brief 按问题排序，并先给一句可回查的答案

## 问题

单命令实时跑通后（`run_101a97ac89dc`，5 候选 / 1 篇全文），memo 的 12 条
"Key Findings" 里第一条是扩散模型背景句，第三条是学习率衰减；真正回答
runtime 的 "our compact model is ×5 faster than DISCNet" 反而排在后面。
原因是 PDF 来源没有章节标签，`_section_rank` 对全部 claim 都返回"未知"，
排序退化成类型 + 命中结果动词 + id。简报的 Executive Conclusion 也只有
计数，不回答研究问题。

同一轮还有三个可见的脏 claim：

- 575 字符的 runtime 表格被当成 quantitative finding；
- "As we will show in Table 4, ..." 因为出现 "Table 4" 被判成 table fragment；
- 参考文献行和"页眉 + 页码 + 章节标题 + 正文"的粘连文本进入报告。

## 改了什么

`reporting/artifacts.py`

- `_question_scores()`：按问题内容词给 claim 打分；在超过一半 claim 中出现的
  词（如 "image restoration"）自动降权；runtime / lightweight / accuracy
  三组指标词做同义扩展（faster、FLOPs、params、PSNR 等）。
- `_priority()` 改为 `(-relevance, section_rank, result_verb, kind, id)`，
  问题相关性优先于缺失的章节标签。
- 方法类问句（"What method does the paper propose?"）额外给 METHOD claim
  +4；以 "We propose / In this paper, we present / Our method is ..." 开头的
  提案句再 +3，避免消融句靠 "our approach" 尾巴抢到第一。
- 新增 `ClaimKind.META`（"As we will prove..."、"results are reported for..."）
  和 `ClaimKind.REFERENCE`（会议/期刊引用行），二者不进报告。
- `_TABLE_HINT` 只把行首的 "Table N." 当表格；正文里引用 "Table 4" 不再误杀。
- 新增 `_TABLE_DUMP`（表头箭头/✗ 等）和"长文本 + 高数字密度"两条表格转储判据。
- 新增 `_RUNNING_HEADER`：识别"论文标题 + 页码 + Method/Loss/Experiments..."
  粘连的 PDF 页眉。
- `_GENERIC_BACKGROUND` / `_HYPERPARAMETER` 降权背景句与训练超参句。

`reporting/memo.py`

- Executive Conclusion 在计数后增加 `**Lead statement (extractive)**`：
  引用排序第一的 claim 原文 + claim id + 状态；带表格回答的问题不显示，
  由 Table Answer 直接开头。
- 来源计数改为 "N candidate source(s) (M metadata-verified), of which K was/were
  read in full"，不再把未读候选说成已读来源。
- `_conclusion_prose` 跳过 Lead statement，避免把一句带 claim id 的引文
  算进 conclusion_claim_coverage 的分母。

`reporting/briefing.py`

- 同一来源计数口径；`Briefing` 增加 `read_source_count`（默认 0，兼容旧构造）。
- Brief 的 Lead statement 用 `select_report_claims(graph, 1)` 选，而不是
  "第一条 finding 的第一条 claim"，否则方法问题会引到数字组里的消融句。
- 有表格回答时 Lead statement 让位给 Table Answer。

## 实测

实时 run `run_101a97ac89dc`（问题 "Does lightweight image restoration reduce
runtime?"，1 篇全文）：

改前前四条：扩散背景 → "We show the performance..." → 学习率 → ×5 faster。

改后前四条：

1. "We optimize our model ... thus being able to achieve real-time performance
   on current smartphone GPUs at Full-HD input image resolution."
2. "Efficiency analysis shows that our compact model is ×5 faster than DISCNet."
3. "As this model is designed to perform UDC image restoration in real-time..."
4. "In this paper, we aim to solve this image restoration problem using
   efficient deep learning methods..."

学习率、参考文献、页眉粘连、575 字符表格转储均不再出现；Brief 的 Lead
statement 是 "under 1 second per image" 那句。

FReSH-IR 两个问题：

- 比较问题：Executive Conclusion 下直接是 Table Answer（四个数 + AdaIR†
  脚注 + 证据 id），没有多余 prose lead。
- 方法问题：Lead statement 是 "In this paper, we present Frequency
  Reconstruction via Spectral Harmonization..."，Table Answer 仍不出现，
  Table Evidence 保留。

## 测试

新增/更新：

- `test_report_selection.py`：问题相关性压过学习率句；方法问句提升提案句；
  引用 Table 4 的正文不是表格；表格 caption 仍是表格；参考文献行不可入报告；
  页眉粘连文本判 TRUNCATED。
- `test_report_ledger_metrics.py`：真实 runtime 表头判 TABLE_FRAGMENT；
  "As we will prove..." 与 "results are reported for..." 判 META。
- `test_report_briefing.py`：候选数与已读数分开表述。
- `test_memo_scope.py`：33 候选 / 1 已读的新口径。

全量回归仍只应剩 `reports/` 产物缺失导致的 23 条失败（本轮新增的
conclusion_claim_coverage 分母问题已修）。

## 边界

- 这是阅读排序启发式，不是语义判断；它只决定 12 条里先看到谁，不改
  claim 的 SUPPORTED 状态，也不改 `citation_support` 的 NOT_MEASURED。
- 同义扩展是手写表，换领域（医学、材料）需要补词；没有做 embedding。
- 参考文献识别可能误伤"作者, 年份"开头的正文句；命中时只影响展示，
  claim 仍在 ledger。
