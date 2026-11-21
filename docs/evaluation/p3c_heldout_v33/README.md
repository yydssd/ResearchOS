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
| proposed gold | 历史存档，`labels_gold_v33_proposed.json`（55/12/13，awaiting user confirmation，未直接生效） |
| **effective gold 冻结** | 完成，`labels_effective_v33.json`（**44 supported / 18 partial / 18 unsupported**，minority 36，hardcase supported 4/40，status=FROZEN，confirmed_by=user）；3 条 proposed + 11 条 supported 侧建议全部采纳，14 条 delta 见 `change_provenance` |
| 正式判官（A v5 主判 + A V2 配对） | **ACCEPTED — PROBE_ONLY (A_v5 主判, user 2026-11-21)**：两路各 7 请求 / 0 重试 / 0 错误 / 合计 117,420 tokens；主判 A_v5 supported_specificity 0.9444<0.95、partial_recall 0.5556<0.60，配对 A_v2 五项全过（仅作配对证据，不参与门禁判定）；决策 `ACCEPT_PROBE_ONLY_A_V5`，详见 `VERIFICATION_REPORT_V33.md` |

## 现在要做的一件事

下一轮：基于报告**附录 A** 的 A_v5 partial 弱项修订 prompt，并在**新 packet** 上重新盲测；**本包冻结不再改动**（prompt / gold / packet / 判官产物 / 阈值均不得回炉）。A_v2 仅为同 packet 配对证据；如未来要换主判，须在下一轮开跑前写入 gate policy 完成预注册，不得 post-hoc 更换。口径备查：`gaussian:06` = unsupported（claim 5.8 MB，PDF p9 证据 3.8 MB）；`bit:15` 维持 partial，行内 `review_warning` 保留“优于更深解码器”未获佐证的复核提示。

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
| `labels_gold_v33_mention_fixed.json` | mention→partial 规则生效后的 gold（effective，作用域仅该规则，只读存档） |
| `labels_gold_v33_proposed.json` | 数字/语义复核后的建议 gold（awaiting，只读存档，未直接生效） |
| `labels_effective_v33.json` | **冻结版 effective gold**（44/18/18，FROZEN，14 条 delta 溯源见 `change_provenance`） |
| `VERIFICATION_REPORT_V33.md` | 正式判官复验结项报告（结论先行、14 条 gold diff、最终分布、逐条错判清单、门禁逐项、v3.2 定性对比、遗留风险、可复现性） |
| `work/judge/` | 判官产物与脚本：两路 `judge_*_packet.json` / `_raw.jsonl`、`cost_*_packet.json`、`v_layer_v33.json`、`score_v33.json/.md`、`gate_eval_v33.json/.md`；`run_judge_v33.py` / `check_v_v33.py` / `score_v33.py` / `evaluate_gate_v33.py` |
| `work/build_effective_gold_v33.py` | 脚本化构建 effective gold（从 proposed 出发应用 14 条变更，独立解析 md 校验） |
| `work/verify_effective_gold_v33.py` / `work/effective_gold_check_v33.json` | 独立重算校验脚本及其结果（counts / minority / hardcase_supported / 14 条 delta 自洽） |
| `UNSUPPORTED_AUDIT_V33.md` / `unsupported_audit_v33.json` / `unsupported_audit_disagreements.json` | 21 条 unsupported 双路审计与裁决 |
| `packet_fix_list_v33.json` | packet 修复清单（值级 OCR 错 0 条，仅排版痕迹） |
| `figure_table/*.png` | 表/图页截图 |
| `work/` | 写作草稿、标注解析、两路审计原始输出（保留以便复核） |

复现：`python scripts/p3c_v33_assemble.py && python scripts/p3c_v33_validate.py`；冻结 gold：`python work/build_effective_gold_v33.py && python work/verify_effective_gold_v33.py`。判官流水线：`python work/judge/check_v_v33.py` → `python work/judge/run_judge_v33.py --judge all --api-key-file <key-file>` → `python work/judge/score_v33.py` → `python work/judge/evaluate_gate_v33.py`（密钥仅经 `--api-key-file` 传入，不落盘）。

## 边界

- `pdfs/`、`text/` 不进 git，只留 sha256 与摘录（`.gitignore`）。
- 阈值、`annotation_sheet_n_v3.csv`、`annotation_sheet_new7.csv`、`labels_user_v3_all60.json`、v3.2 `packet.json` 全部未改动。
- 已知非阻塞项（正式判官前可处理）：6 条图表里 1 条的 excerpt 尾部未加省略号；2 条 `scope_widen` 顺带脱落了引导句指标；`evidence_id` 有两种等价归一化口径。
