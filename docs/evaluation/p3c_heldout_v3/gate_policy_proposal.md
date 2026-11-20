# P3c Held-out v3 门禁提案（预注册，待签字）

状态：`PROPOSED / NOT_ACTIVE`。标注开始前冻结；签字后不得按结果改阈值。

- 数据：`docs/evaluation/p3c_heldout_v3/packet.json`
- packet sha256：`eefdb8b2b7d9422cf6b6904fe2130bffcb55010d1e2900b53ce811f8e85d32d8`（v3.1）
- 组成：V=100（逐字，短路预填 supported）；N=60 文本（29 natural + 31 controlled hardcase，标注表不显示切片）；另有 7 条 table/figure 证据标 `null`，单独进 `figure_table.json`，不计入 N 门禁。
- 真值：用户盲标 N 60；独立 subagent 标签只作 inter-annotator agreement，不作 gold。
- 判官：A V2 主判官；A v3 challenger；B diagnostic。三者都只跑 N 60（V 层走短路不调模型）。

## `null` 的处理

表/图数据转储无法由文本判官可靠判断，统一标 `null` 并移出 N 层。`null` 不是第五类，也不进入 supported/partial/unsupported 的分母；它只进入 `FIGURE_TABLE.md` 的人工截图核对清单。若未来要评“图表证据支持性”，需单独设计视觉/表格判官与门禁，不能复用本门禁。

## 指标（N 层）

以 `supported` 为正类，`partial` / `unsupported` 为少数类：

- `supported_specificity` = 非 supported 真值中，判官未判 supported 的比例；分母为 `n_partial + n_unsupported`。
- `partial_recall` = 真值 partial 中被判 partial 的比例。
- `unsupported_recall` = 真值 unsupported 中被判 unsupported 的比例。
- `balanced_accuracy` = `(supported_recall + partial_recall + unsupported_recall) / 3`；若某类 gold 为 0，该类的 recall 记 `null`，balanced accuracy 只在有样本的类上平均并注明。
- `unclear_rate` = 判官输出 unclear 的比例。
- 同时报告 3×3 confusion、agreement、κ（仅描述，不作门禁）。

## 阈值（任一不满足即 FAIL）

| 条件 | 阈值 |
|---|---:|
| V 层 supported rate | = 1.00（100/100） |
| V 层 agreement（V vs 短路） | >= 0.98 |
| N 层 supported specificity | >= 0.95 |
| N 层 partial recall | >= 0.60 |
| N 层 unsupported recall | >= 0.80 |
| N 层 balanced accuracy | >= 0.85 |
| N 层 unclear rate | <= 0.10 |

补充：

- N 层少数类样本数必须 >= 20（partial + unsupported）；否则本批只报 `PROBE_ONLY`，不进门禁。
- 若 hardcase 切片中有 >20% 被人工判为 supported，说明受控改动未形成少数类，N 层结论降级为 `PROBE_ONLY`。
- V 层包含逐字表格转储，但这些 claim 只走确定性 verbatim 短路，不交语义判官；V 层任一条非 supported，先修 verbatim 短路，不进入 N 层门禁。
- 不用混合 160 条的单一 κ 作门禁；κ 只作描述。
- 不用 mean/max 事后改 consensus；A v3 若想取代 A V2，必须在 N 层同时满足上表且 supported specificity 不低于 A V2，另走一次签字。
- 本门禁只覆盖 report-level citation support；P8 总状态不因本门禁自动升级。

## 结果后的状态

- PASS：`citation_support_gate=PASS`，P8 仍按其他 Phase 8 条件决定，不自动 `MEASURED`。
- FAIL：`citation_support_gate=FAIL`，保持 `SCREENING_ONLY`，记录失败类别与样本。
- 样本不足：`PROBE_ONLY / NOT_A_GATE`，不调阈值。
