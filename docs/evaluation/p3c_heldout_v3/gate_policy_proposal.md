# P3c Held-out v3 门禁提案（预注册，待签字）

状态：`PROPOSED / NOT_ACTIVE`。标注开始前冻结；签字后不得按结果改阈值。

- 数据：`docs/evaluation/p3c_heldout_v3/packet.json`
- packet sha256：`3b1e5dbe60439972c897ed50b9b7ee7be257b84ea140d1d0d8d194e9ce937a69`
- 组成：V=100（逐字，短路预填 supported）；N=60（30 natural + 30 controlled hardcase，标注表不显示切片）。
- 真值：用户盲标 N 60；独立 subagent 标签只作 inter-annotator agreement，不作 gold。
- 判官：A V2 主判官；A v3 challenger；B diagnostic。三者都只跑 N 60（V 层走短路不调模型）。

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
- V 层任一条非 supported，先修 verbatim 短路，不进入 N 层门禁。
- 不用混合 160 条的单一 κ 作门禁；κ 只作描述。
- 不用 mean/max 事后改 consensus；A v3 若想取代 A V2，必须在 N 层同时满足上表且 supported specificity 不低于 A V2，另走一次签字。
- 本门禁只覆盖 report-level citation support；P8 总状态不因本门禁自动升级。

## 结果后的状态

- PASS：`citation_support_gate=PASS`，P8 仍按其他 Phase 8 条件决定，不自动 `MEASURED`。
- FAIL：`citation_support_gate=FAIL`，保持 `SCREENING_ONLY`，记录失败类别与样本。
- 样本不足：`PROBE_ONLY / NOT_A_GATE`，不调阈值。
