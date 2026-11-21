# P3c held-out v3.3（fresh 复验批次）

用于替代 v3.2 那 60 条上的 post-hoc 结论：在 **12 篇全新题材论文**上重建 180 条 claim（100 逐字 + 80 非逐字），由用户本人盲标 80 条，再用**冻结**的 `strict-a-v5` 跑正式复验。

## 状态

| 阶段 | 状态 |
|---|---|
| 种子 12 篇（OA、有数值结果、跨 12 个方向） | 完成，`SEED_AUDIT_V33.md` = **SEEDS ACCEPTED**（0 blocking） |
| 180 条 claim + 6 条图表 | 完成，`packet.json` |
| 独立泄漏/配额/逐字审查 | 完成，`PACKET_AUDIT_V33.md` = **PACKET ACCEPTED FOR BLIND LABELLING**（0 blocking） |
| prompt 冻结 | 完成，`prompt_v5_frozen.json`（sha256 `434aee46…20773591`） |
| 80 条盲标 | **等用户标注** |
| 正式判官（A v5 主判 + A V2 配对） | **未开跑**，必须先有人工 gold |

## 现在要做的一件事

打开 `annotation_sheet_n_v33.csv`，给 80 行的 `label` 列填 `supported` / `partial` / `unsupported`；规则见 `annotation_sheet_v33.md`。`notes` 可留空。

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
| `figure_table/*.png` | 表/图页截图 |
| `work/` | 三位写作 agent 的草稿与自查（保留以便复核） |

复现：`python scripts/p3c_v33_assemble.py && python scripts/p3c_v33_validate.py`。

## 边界

- `pdfs/`、`text/` 不进 git，只留 sha256 与摘录（`.gitignore`）。
- 阈值、`annotation_sheet_n_v3.csv`、`annotation_sheet_new7.csv`、`labels_user_v3_all60.json`、v3.2 `packet.json` 全部未改动。
- 已知非阻塞项（正式判官前可处理）：6 条图表里 1 条的 excerpt 尾部未加省略号；2 条 `scope_widen` 顺带脱落了引导句指标；`evidence_id` 有两种等价归一化口径。
