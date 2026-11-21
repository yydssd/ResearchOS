# P3c held-out v3.3（fresh 复验批次）

用于替代 v3.2 那 60 条上的 post-hoc 结论：在 **12 篇全新题材论文**上重建 180 条 claim（100 逐字 + 80 非逐字），由用户本人盲标 80 条，再用**冻结**的 `strict-a-v5` 跑正式复验。

## 状态

| 阶段 | 状态 |
|---|---|
| 种子 12 篇（OA、有数值结果、跨 12 个方向） | 完成，`SEED_AUDIT_V33.md` = **SEEDS ACCEPTED**（0 blocking） |
| 180 条 claim + 6 条图表 | 完成，`packet.json` |
| 独立泄漏/配额/逐字审查 | 完成，`PACKET_AUDIT_V33.md` = **PACKET ACCEPTED FOR BLIND LABELLING**（0 blocking） |
| prompt 冻结 | 完成，`prompt_v5_frozen.json`（sha256 `434aee46…20773591`） |
| 80 条盲标 | 完成（用户手标 md），原始分布 54 supported / 5 partial / 21 unsupported（其中 2 条拼写为 `unsupport`） |
| mention 规则修正 | 完成，`labels_gold_v33_mention_fixed.json`（54/10/16，effective 仅覆盖 mention 规则） |
| 21 条 unsupported 双路审计 + 裁决 | 完成，`UNSUPPORTED_AUDIT_V33.md`（A/B 一致 18、分歧 3） |
| proposed gold | 完成但**未生效**，`labels_gold_v33_proposed.json`（55/12/13，awaiting user confirmation） |
| 正式判官（A v5 主判 + A V2 配对） | **未开跑**，等 gold 冻结 |

## 现在要做的一件事

把 `UNSUPPORTED_AUDIT_V33.md` §9 的拍板清单过一遍：确认 3 条 proposed 变更、11 条 supported 侧建议是否采纳，以及 `gaussian:06` 到底该是 blank 还是 unsupported（md 原文写的是 unsupported）。确认后再冻结 gold、跑 A v5 / A V2。

## 文件

| 文件 | 用途 |
|---|---|
| `V33_PACKET_PLAN.md` | 流程、配额分配、风险、验收清单 |
| `BUILD_SPEC_V33.md` | 冻结的 packet schema 与写作口径 |
| `SEEDS_V33.md` / `seeds_v33.json` | 12 篇种子、sha256、素材句库 |
| `packet.json` | 180 claims + 6 figure_table（sha256 见 `build_summary_v33.json`） |
| `annotation_sheet_n_v33.csv` / `.md` | 80 条盲标表 / 标注说明 |
| `prompt_v5_frozen.json` | 冻结 prompt 全文、哈希、diff |
| `SEED_AUDIT_V33.md` / `PACKET_AUDIT_V33.md` / `packet_audit_v33.json` | 两轮独立审查 |
| `qa_report_v33.json` | `scripts/p3c_v33_validate.py` 的机器校验结果 |
| `labels_gold_v33_mention_fixed.json` | mention→partial 规则生效后的 gold（effective，作用域仅该规则） |
| `labels_gold_v33_proposed.json` | 数字/语义复核后的建议 gold（awaiting，未生效） |
| `UNSUPPORTED_AUDIT_V33.md` / `unsupported_audit_v33.json` / `unsupported_audit_disagreements.json` | 21 条 unsupported 双路审计与裁决 |
| `packet_fix_list_v33.json` | packet 修复清单（值级 OCR 错 0 条，仅排版痕迹） |
| `figure_table/*.png` | 表/图页截图 |
| `work/` | 写作草稿、标注解析、两路审计原始输出（保留以便复核） |

复现：`python scripts/p3c_v33_assemble.py && python scripts/p3c_v33_validate.py`。

## 边界

- `pdfs/`、`text/` 不进 git，只留 sha256 与摘录（`.gitignore`）。
- 阈值、`annotation_sheet_n_v3.csv`、`annotation_sheet_new7.csv`、`labels_user_v3_all60.json`、v3.2 `packet.json` 全部未改动。
- 已知非阻塞项（正式判官前可处理）：6 条图表里 1 条的 excerpt 尾部未加省略号；2 条 `scope_widen` 顺带脱落了引导句指标；`evidence_id` 有两种等价归一化口径。
