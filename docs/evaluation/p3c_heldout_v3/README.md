# P3c Held-out v3（W3b 非逐字富集）

本批为 10 篇新论文（`aioir_011`–`aioir_020`）的 report-level claim。

- 语料：10 篇 arXiv OA PDF，task JSON 钉 sha256；PDF 本身不进 git。
- 生成：每篇一次 Supervisor run（extractive 报告 + 一次 LLM synthesis）。
- 去重：对 dev-83 与 held-out-v2 双路去重（归一化 claim_text OR evidence_id）。
- 分层：`V` = claim 与 evidence 归一化逐字相同且无 correction/retract 注释；`N` = 其余。
- `N` 内再分 `natural`（自然 LLM 改写，测 specificity）与 `hardcase`（受控改动一个数字/实体/范围/限定，测 minority recall）。`slice` 只在 packet 中，标注表不显示。
- 表/图数据转储从 N 文本层移出，标 `null`，单独进 `figure_table.json` 与 `FIGURE_TABLE.md`（含 PDF 页面截图）。
- `annotation_sheet_prefilled.csv` 将 V 层 100 条预填 `supported`（短路结果），N 层 60 条留空；实际只标 N 层。
- `annotation_sheet_n.csv` 是只含 60 条 N 的标注表；`ANNOTATION_GUIDE.md` 给出四类口径与盲标约束。

- 原始唯一：250；V=189，N=61。
- 风险候选：104。
- 目标：V=100，N=60（v3.2 实际 29 natural + 24 复用旧 hardcase + 7 新增 hardcase；7 条 table/figure `null` 另列）。

## v3.1 / v3.2 修订（第一遍标注后）

第一遍 60 条 N 标签为 40 supported / 6 partial / 7 unsupported / 7 null。据此：

1. 7 条 `null` 全部是表格转储；移到 `figure_table.json`，并在 `FIGURE_TABLE.md` 中逐条附 PDF 页面截图。
2. v3.1 曾把 31 条 hardcase 全部重建为结果句数字/实体/范围替换，去掉 `For every image restoration task` 模板；这要求重标 31 条。
3. v3.2 改为复用第一遍 md 里的 **24 条文本 hardcase 标签**（12 supported / 6 partial / 6 unsupported），只补 **7 条新增 hardcase**。因此 60 条 N 中 53 条已有标签，只有 7 条待标。
4. 代价：复用的旧 hardcase 中 12/31 被判 supported，hardcase supported rate = 38.7%，按预注册门禁已触发 `PROBE_ONLY`；本批不能作为 PASS 证据，只作判官诊断。

当前 canonical 文件：`packet.json`（v3.2）；`packet_v1.json` 与 `packet_v31.json` 仅作溯源，不再用于门禁。`build_summary_v3.json` 记录 v3.2 计数与 hash。待标文件是 `annotation_sheet_new7.csv` / `.md`；完整 N 表是 `annotation_sheet_n_v3.csv`（53 条已预填）。

配套文件：`ANNOTATION_GUIDE.md`（只标 N 60 条）、`gate_policy_proposal.md`（预注册门禁，待签字）、`SEEDS.md`（10 篇种子与成本）。

## 口径

- V 层由确定性 verbatim 短路直接判 supported，只作 specificity sanity；若人工判出非 supported，说明短路规则有漏。
- N 层全部交判官；本批的门禁只使用 N 层 per-class recall / balanced accuracy，不使用混合 160 条的单一 κ。
- 本包不含任何判官预测或人工标签；标注完成前不得用于门禁。

## 复现

```
PYTHONPATH=src python scripts/p3c_heldout_v3_build.py analyze
PYTHONPATH=src python scripts/p3c_heldout_v3_build.py build --allow-shortfall
```

短欠说明：无。
