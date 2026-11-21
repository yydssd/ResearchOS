# P3c held-out v3.4（fresh 复验批次第二轮）

在 v3.3 `PROBE_ONLY` 收口之后，于 **12 篇全新题材论文**上重建 180 条 claim（100 逐字 + 80 非逐字），由用户本人盲标 80 条，再用**冻结**的 `strict-a-v6`（revision `v6.1`）跑正式复验。v3.3 包冻结不再改动（prompt / gold / packet / 判官产物 / 阈值均不回炉）。

## 状态

| 阶段 | 状态 |
|---|---|
| 种子 12 篇（arXiv 公开预印本，跨方向、有数值结果） | 完成，`SEEDS_V34.md` / `seeds_v34.json`；`seed_selfcheck_v34.json` 234 项检查 0 失败、0 告警，与 v3.3 + v3.2 共 22 篇零重叠 |
| 180 条 claim packet | **进行中（另一路维护）**：`packet.json`、`build_summary_v34.json`、`qa_report_v34.json`、`annotation_sheet_n_v34.csv/.md`；QA 尚未全绿，本轮 prompt 冻结工作未触碰这些产物 |
| prompt 冻结 | 完成，`prompt/prompt_v6_frozen.json`（`strict-a-v6` revision `v6.1`，status `FROZEN`，sha256 `0a99be22…0db46c`，17496 字符 / 200 行）；两路独立复核结论 `FREEZE_WITH_NOTED_RESIDUALS`，B1/B2/B3 阻断已关闭，残余项见 `known_residuals` |
| 80 条盲标 | **待开始**（标注表骨架已由另一路生成；盲标完成前不得跑判官） |
| 正式判官（A_v6 主判 + A_v2 配对） | **未跑**；gate 已在看结果前预注册：主判 `A_v6`，配对 `A_v2`（仅同 packet 配对证据，不参与门禁判定），阈值逐项沿用 v3.3，不得 post-hoc 调整 |

## 门槛预注册（开跑前锁定）

- `primary_judge = A_v6`，`secondary_judge = A_v2`；`post_hoc_changes = none`。
- N 层阈值（与 v3.3 完全相同）：supported specificity ≥ 0.95；partial recall ≥ 0.60；unsupported recall ≥ 0.80；balanced accuracy ≥ 0.85；unclear rate ≤ 0.10。
- V 层阈值：supported rate = 1.0；V vs short-circuit agreement ≥ 0.98。
- 结构约束：N 少数类（partial + unsupported）≥ 20；hardcase 切片 supported rate ≤ 20%。
- 换主判必须在下一轮开跑前写入 gate policy 完成预注册，不是看到分数再换。

## 现在要做的一件事

等用户完成 80 条盲标；盲标冻结后才按预注册配置跑 A_v6 主判与 A_v2 配对。盲测包必须包含 `known_residuals` 点名的对照形状：纯机制窗无正向结果的同形 unsupported 对照、效率数值（显存/参数/模型体积/速度）对照、靠 anaphor 解析维持同名限定的 natural 对照。

## 文件

| 文件 | 用途 |
|---|---|
| `prompt/prompt_v6_frozen.json` | **冻结 prompt**：全文、sha256、diff、双路复核记录（含报告 sha256）、8 条 known residuals、gate 预注册、8 条目标 case 与非回归条款 |
| `prompt/prompt_v6_candidate.json` | v6.1 候选草稿（`CANDIDATE_DRAFT`，冻结前身，只读存档） |
| `prompt/PROMPT_V6_DESIGN.md` | 修订说明、8 条错判逐条归因、三条边界决策树、与 v5 差异摘要、过拟合风险自评 |
| `prompt/work/diff_v6_vs_v5.txt` | v5 → v6.1 unified diff（59 行） |
| `prompt/work/reviews/r1_semantics.md` | R1 语义与一致性审查（含 v6.1 针对性复核段） |
| `prompt/work/reviews/r2_generalization.md` | R2 泛化性与泄漏审查（含 v6.1 复核段、chartqa:07 锚点走查、压缩审计） |
| `seeds_v34.json` / `SEEDS_V34.md` / `seed_selfcheck_v34.json` | 12 篇种子、sha256、素材句库与自检结果 |
| `packet.json` / `build_summary_v34.json` / `qa_report_v34.json` | packet 构建产物（另一路维护，QA 进行中） |
| `annotation_sheet_n_v34.csv` / `annotation_sheet_v34.md` | 80 条盲标表骨架与标注说明（另一路维护） |
| `EXCLUSION_LIST_V34.md` | 与历史批次的硬排除清单 |
| `work/` | packet 构建 / 探针脚本与中间产物（另一路维护） |

## 边界

- `pdfs/`、`text/` 不进 git，只留 sha256 与摘录（`.gitignore`）。
- v3.3 任何 packet / gold / 报告 / 判官产物 / 冻结 prompt 未改动；本轮未调用任何 LLM API，未跑判官。
- 阈值、主判/配对角色在盲标与跑分前锁定；盲测结果出来后不得 post-hoc 调阈值或换主判。
- packet 构建与标注产物归另一路，prompt 冻结侧不写入或修改 `packet.json`、标注表、`build_summary`、`qa_report`。
