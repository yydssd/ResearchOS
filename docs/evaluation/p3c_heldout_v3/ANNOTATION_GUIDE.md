# P3c Held-out v3 标注说明（N 层 60 条）

本包已离线建好：`packet.json` 160 条 = V 层 100 + N 层 60。V 层是逐字句，已按确定性 verbatim 短路预填 `supported`；**你只需要标 N 层 60 条**。

## 用哪个文件

打开 `annotation_sheet_n.csv`（只有 60 条 N 层，最省事），填：

- `label`：`supported` / `partial` / `unsupported` / `unclear` 四选一。
- `notes`：非 `supported` 时写一句差距（缺数值 / 缺条件 / 实体不符 / 范围不符 / 证据残缺）。

也可以打开 `annotation_sheet_prefilled.csv`（160 行，V 层已预填 `supported`），只改 `layer=N` 的 60 行。V 层 100 行已预填 `supported`；若你发现某条逐字句其实不该 supported，把该行改成实际标签并在 `notes` 写原因。

`annotation_sheet.csv` 是同样的 160 行但全空，供需要完全盲标时使用。

## 盲标约束

- 只看本行的 `claim_text` 与 `evidence_text`（以及 context 列），不要看论文常识补全，不要看任何判官输出。
- 表里不标 `natural` / `hardcase` 切片；60 条 N 中两者混排，按同一口径判。
- 同一 claim 的副本/近重复若出现，按同一口径独立判；不要因为“前面判过”而改答案。
- `unclear` 只用于证据本身残缺、截断、读不懂；证据清楚但你不认同结论，用 `unsupported` 或 `partial`。

## 口径

- `supported`：证据直接蕴含 claim 的关键数值、条件、比较对象。
- `partial`：证据只支持主干，claim 追加了未被证据覆盖的条件/范围/比较；或只支持较弱版本。
- `unsupported`：证据与 claim 矛盾、无关，或没有提供 claim 断言的事实。
- 逐字同一性是主锚点，但只适用于 V 层；N 层必须逐项核对被改动的实体、数值、单位、数据集和比较对象。

## 完成后

保存为 `labels_user_v3.csv`（同列结构，`label` 全部填满），或直接回传填好的 `annotation_sheet_prefilled.csv`。下一步才会跑 A V2 / A v3 / B 的 60 条 N 层判官，并按 `gate_policy_proposal.md` 评分；标注完成前不碰门禁。
