# P3c Held-out v2 标注包说明（第二批 · 5 篇新 seed）

本目录是第二批 held-out 标注包，由 5 个**新登记、未进入 dev 池**的图像 restoration 论文各跑 1 次 Supervisor 后离线渲染、双重去重建包。建包全程 **0 API**（建包阶段不读 key、不调模型、不联网；证据库只读打开）。

> **2026-11-21 结果**：probe + 8 条 hard-case 人工裁定已完成。按 `labels_user.v2_hardcase.json`（101 条：98 supported / 1 partial / 2 unsupported）：**A V2 99/101、κ 0.7433；A v3 98/101、κ 0.6572；B 96/101、κ 0.4868**。A V2 为当前最优描述性判官，但本批仍 **`PROBE_ONLY / NOT_A_GATE`**，gate 维持 `SCREENING_ONLY`。详见 `HARDCASE_RESCORE.md` 与 `PROBE_REPORT.md`。
>
> **2026-11-21 verbatim 短路（0 API）**：97/101 逐字 claim 由 `src/research_os/reporting/verbatim_identity.py` 直接判 supported（脚注 correction 例外则 abstain）；A V2/A v3 均 **101/101**、B **100/101**；dev 83 上 A v3 **83/83**、A V2 **81/83**。这不是 gate 通过，详见 `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`。

## 纪律

- 包内**不含**判官输出、gold 答案、人工/子代理标签；`annotation_sheet.csv` 的 `label` / `notes` 列全部留空待标。
- 未跑 A/B judge，未改任何 judge prompt；held-out 评分须等人工标注完成后另行授权。
- `docs/evaluation/p3c_expand/`（dev 包）与 `docs/evaluation/p3c_heldout/`（第一批）只读引用，未修改、未复制其标签。
- 本批产物不覆盖第一批 `p3c_heldout/` 下任何文件。

## 1. 本批来源表（OA 可得，哈希钉死）

| task | 论文 | arXiv | URL | License | 本地路径 | sha256 |
|---|---|---|---|---|---|---|
| aioir_006 | Restormer: Efficient Transformer for High-Resolution Image Restoration | 2111.09881 | https://arxiv.org/abs/2111.09881 | CC BY-NC-SA 4.0 | `data/pdfs/v1-fed6eabacf50.pdf` | `fed6eabacf50fb5f4159ed49ff8f0da1632e3fbc9ef0ff0c19c995e0b50c185d` |
| aioir_007 | Uformer: A General U-Shaped Transformer for Image Restoration | 2106.03106 | https://arxiv.org/abs/2106.03106 | arXiv non-exclusive distribution license 1.0 | `data/pdfs/v1-d558950eb9f8.pdf` | `d558950eb9f8376754c88512687528858ad1a9e5bd7b2ed619b46bf6b684b13d` |
| aioir_008 | PromptIR: Prompting for All-in-One Blind Image Restoration | 2306.13090 | https://arxiv.org/abs/2306.13090 | CC BY 4.0 | `data/pdfs/v1-864f6546fefc.pdf` | `864f6546fefc5299c48fb68a4ee75be6bfe007ec9f356bbfe068923c6dbd5c4b` |
| aioir_009 | Simple Baselines for Image Restoration | 2204.04676 | https://arxiv.org/abs/2204.04676 | arXiv non-exclusive distribution license 1.0 | `data/pdfs/v1-18c5926879e4.pdf` | `18c5926879e4f2a193b4a58386a3e24075ee96a34ee22969d0b7a9c74bf538ca` |
| aioir_010 | Retinexformer: One-stage Retinex-based Transformer for Low-light Image Enhancement | 2303.06705 | https://arxiv.org/abs/2303.06705 | arXiv non-exclusive distribution license 1.0 | `data/pdfs/v1-bc2f72ef7d4a.pdf` | `bc2f72ef7d4acd723174be7f25b3b887d00ac2336116b5ad26ba892864d245b9` |

采集来源仅限 arXiv / CVF / ECVA / NeurIPS 开放获取版本；未使用付费墙版本。`data/` 被 gitignore，内容由 task JSON 内钉死的 sha256 校验。

## 2. 篇幅口径声明（与 dev 包不同）

- 本批渲染使用 `scripts/render_p8_reports.py --max-claims 25`：每篇报告最多保留 **25** 条 eligible claim；dev 包（`p3c_expand`）与第一批 held-out 的口径是 **12** 条/篇。两者 claim 密度不同，跨批比较条数/覆盖率时须先对齐该口径。
- **`summary.json` 内的报告指标不可信**：`report_claim_count`、`report_verbatim_rate` 及其他 `report_*` 字段由 `report_metrics` 内部按默认 **12** 条重算，`--max-claims 25` 下仍停留在 12 条口径。真实 claim 条数必须从对应 `.md` 的 Finding 列表解析（本批每篇真实 25 条），不要引用 `summary.json` 的 `report_claim_count` / `report_verbatim_rate`。

## 3. 包内文件

| 文件 | 内容 |
|---|---|
| `packet.json` | 主标注包；101 条原条目 + 12 条盲重复，schema `report-citation-support-heldout-v2` |
| `annotation_sheet.csv` | 单行制标注表；`label` / `notes` 留空；盲重复行不可辨认 |
| `annotation_review.md` | 四类边界定义、四条易错类型、逐条预览、可疑点清单（不写答案） |
| `overlap_report.json` | 去重各阶段计数、无效条目、dev 重叠明细、跨篇重复、按 task/来源分布与实测预算 |
| `leak_scan.json` | 防泄漏自检：`clean: true`、`forbidden_hits: []` |
| `build_summary.json` | 建包参数（dup 比例、抽取/shuffle 种子）、`dup_mapping` 内部映射与唯一条目风险汇总 |
| `reports/<run_id>/` | 5 份离线渲染的 `{task_id}.md` 与 `summary.json`（`reports/` 被 gitignore） |

## 4. 字段

兼容 dev 包的 14 个原字段：`claim_id`、`claim_text`、`evidence_id`、`evidence_text`、`source_title`、`source_excerpt`、`source_local_path`、`task_id`、`report_index`、`report_mode`、`run_id`、`section`、`char_start`、`char_end`。

- 本批条目（含盲重复副本）`claim_id` 前缀均为 **`ho2:`**（形如 `ho2:aioir_006:01`）；包内**不出现** `x2:` 前缀，也不出现 `dup:` 前缀。
- held-out 新增字段：`context_before` / `context_sentence` / `context_after` / `context_missing`（及定位失败时的 `context_missing_reason`）、`risk_tags`、`risk_score`、盲重复的 `duplicate_of`（仅存于 `packet.json` 内部，不进 CSV）。
- 上下文窗口为确定性句子切分；证据句在源 chunk 中定位失败时，前后句置 `null` 并把 `context_missing` 如实标为 `true`（本批 1 条）。

## 5. 风险标签（易混提示，不是标签）

确定性离线启发式，多选：`footnote`、`trade-off`、`qualifier`、`table`、`cross-source`、`verbatim`。规则与权重同第一批建包器；`risk_score` 仅用于过采样排序，不是评分、不是判定标签。

## 6. 盲重复机制

- 按 `--dup-ratio 0.12 --seed 20261121` 从 101 条原条目抽取 **12** 条复制为盲重复；文本、证据、上下文与原件逐字相同。
- **副本 id 为全新编号**：每条副本分配与普通条目形状完全一致的 `ho2:<task>:<NN>` 编号，序号接在该 task 现有条目之后（如 `ho2:aioir_006:26`）；CSV 内**不**出现 `dup:` 前缀、`duplicate_of` 列、后缀标记或任何映射线索，标注者无法从表内辨认哪行是副本。
- **行序已确定性打乱**：`--shuffle-seed 20261121`（满足约束后有效种子 `20261134`）重排全表；副本与其原件行距 ≥10 行，副本之间不相邻成块；行序与来源、task、抽取顺序均无对应关系。
- **映射只留在内部产物**：`packet.json` 副本条目的 `duplicate_of` 记录「新 CSV id → 原件 id」；完整映射见 `build_summary.json` 的 `dup_mapping`。CSV 不输出该映射。
- **统计口径**：风险标签、verbatim、minority 等计数只按 101 条唯一条目计算，12 条副本不重复计入（不要用含副本的 113 条分母）。

## 7. 与 dev 包双重去重

逐条与 dev 包 83 条比对，归一化文本 **OR** `evidence_id` 任一命中即排除。本批结果：文本命中 0、evidence_id 命中 0；保留集合对 dev 双路重叠均为 0。明细见 `overlap_report.json`。

## 8. 标注入口与工作量

- 入口：`annotation_sheet.csv`；在空 `label` 列回填四类之一（`supported` / `partial` / `unsupported` / `unclear`），`notes` 仅在非 supported 时写明具体差距。
- 工作量估算：101 条原条目，按每条 40–60 秒，约 **67–101 分钟**；12 条盲重复用于一致性复检，另约 **6 分钟**；合计约 **1.2–1.8 小时**（不含争议复核与二次抽检）。
- 复核步骤见 `annotation_review.md` 末节。

## 9. 执行状态（2026-11-21）

- 已跑 A v3 / A V2 / B 三方 probe（30 次 group 调用、215,254 tokens），见 `PROBE_REPORT.md`；**未因结果修改任何 prompt**。
- 已完成 8 条 hard-case 人工裁定与本地重评分，见 `HARDCASE_RESCORE.md` 与 `probe/hardcase_rescore.json`。
- 未追加第 6 篇 seed；未用第一批旧语料回捞补数；**gate 未动，仍 `SCREENING_ONLY`**。
