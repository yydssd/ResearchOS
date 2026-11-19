# P3c 标注可读性观察（用户口述，2026-11-19）

- **观察**：用户通读 35 条 claim 后认为，claim 相比 evidence 阅读难度略高，但意思不变；若无其他问题，35 条均可标 `supported`。
- **性质**：这是**可读性/风格**问题，不是支持判定缺陷；不改变 claim 文本、packet、A/B 标签。
- **量化对照**（35 对，粗粒度诊断）：claim 平均 18.4 词 vs evidence 22.4 词；长词比例 0.268 vs 0.286；但 claim 的抽象指代（`the approach` / `the model`）更多（0.26 vs 0.14）。难度来自压缩、名词化和主语抽象化，不是长度。
- **已确认（2026-11-19）**：用户选择 **B**——此前 `report:aioir_005:01`、`report:aioir_004:03` 的 `partial` 裁决保留；其余 33 条为 `supported`。因此 `user_adjudication` 维持 **33 supported / 2 partial**，strict **33/35=0.9429**、lenient **1.0**。可读性只作风格记录，不覆盖任何 support 判定。
- **门禁影响**：即使真人 35/35 全 `supported`，当前 judge A 也是全 `supported`（`p_e=1`，κ 无定义），judge B 对该输入 κ=**0.0**；A/B 各需定义的门禁仍失败，`report_citation_support` 仍 **`SCREENING_ONLY`**。这不是标签问题，是 judge 退化；下一步应修 judge A 的 prompt 或换 judge，而不是为 κ 改标签。
- **真人 33/2 实测（2026-11-19）**：`labels_user.json` 按 B 落档；n=35。vs judge A κ=**0.0**（A 全 supported）、vs judge B κ=**0.6535**、vs 既有子 agent κ=0.6535；consensus=min(A,B)=**0.0** → gate `SCREENING_ONLY`。**B 单独已过 0.60，瓶颈明确是 A**；下一步应修 judge A 的 prompt，而不是改标签。
- **未改动**：`user_adjudication.*`、`annotation_score.*`、`calibration.json`、`score.json`、judge packet、P3 原件。
- **后续可选**：P3 合成层加“可读性 lint”（保留源句主谓顺序、具体方法名不换成 `the approach`、一句一个命题、少名词化），只作诊断，不作 support 门禁。
