# report-level 引用支持：用户裁决记录（4 条，第二轮复核）

- **日期**：2026-11-19（Asia/Shanghai）；第二轮复核
- **actor**：user（真人裁决，不是模型标注）
- **范围**：4 条 claim（2 条争议裁定 + 2 条确认 supported）
- **配套机器可读文件**：`docs/evaluation/report-support-full/user_adjudication.json`
- **本轮不重跑 judge、不调 API**；`calibration.json` / `score.json` 未被修改

## 1. 四条裁决

| claim_id | A | B | 独立子 agent | 用户裁决 | 依据 |
|---|---|---|---|---|---|
| `report:aioir_005:01` | supported | partial | supported | **partial** | 报告丢了 “reducing diffusion steps” 限定；24.75 dB 与该设置绑定 |
| `report:aioir_004:03` | supported | supported | partial | **partial** | 同段脚注明确说 DeepUPE5 的量化结果 [100] 有误，0.69 dB 不是干净比较 |
| `report:aioir_004:08` | supported | supported | supported | **supported** | claim 与论文原句一致；σ/数值串是 PDF 抽取重复伪影，不是数值不符；展示层清洗为 `σ=15, 25, 50` |
| `report:aioir_003:02` | supported | supported | supported | **supported** | 论文表格与所引基线论文的指标对照可直接确认；**属作者自报比较，非独立复现** |

后两条在 A/B 上本就是 supported，因此**总的分布不变**：33 supported / 2 partial / 0 unsupported / 0 unclear。`user_reviewed = 4`，`resolved_conflicts = 2`，`confirmed_supported = 2`。

## 2. 乱码只清洗展示层

`aioir_004:08` 与 `aioir_001:05` 共用同一条证据句，原文的 σ 与数值被 PDF 抽取重复粘连。展示层清洗后为 `(σ=15, 25, 50)`；原始串只保留在 JSON 的审计字段，不在本记录正文展示。

- **不改** `annotation_pack.json`、judge packet、P3 原件；
- 审计版本 `p3c/annotation_pack_clean.json` 同时保留 `original_evidence_text` 与 `evidence_display_note`，可回查原串；
- 清洗是渲染问题，不构成"数值被修正"，也不改变任何判定。

## 3. 裁决后的口径

| 口径 | 结果 | 说明 |
|---|---|---|
| strict（partial 记为不支持） | **33/35 = 0.9429** | 2 条 partial 扣分 |
| lenient（partial 记为可接受） | **1.0** | 无 unsupported |
| 标注来源 | `user-adjudicated (4 claims)` | 模型 A/B judge + 独立子 agent 盲标之上的一层真人确认 |
| 未解决争议 | 0 | 4/4 已裁决 |

## 4. coverage 口径等级（本轮补充）

| 指标 | 等级 | 值 | 说明 |
|---|---|---:|---|
| `report_critical_fact_coverage` (exact) | **主指标** | 10/15 = 0.6667 | 精确短语口径，保留不变 |
| `report_critical_fact_coverage_loose` (loose) | **副指标 / 诊断** | 12/15 = 0.8000 | paraphrase-robust 代理，**不替代 exact、不是语义支持判定、不用于升级 support** |

loose 的用途只有一个：暴露 exact 因改写而低估的部分（aioir_003 cf2、aioir_005 cf1）。它不是质量结论。

## 5. 这个文件**没有**证明什么

- **不等于**真人校准研究：升级 `report_citation_support` 需要 ≥30 条真人标签且 Cohen κ ≥ 0.60；本轮只有 4 条裁决，**门禁未满足**。
- 因此 `report_citation_support` 仍是 **`SCREENING_ONLY`**，P8 仍是 **`PARTIAL`**，本轮没有升级任何指标。
- `calibration.json` 既有的 `disputes` 是模型裁定链路记录；本文件补充**真人签字**这一层来源，两者并存、不互相覆盖。

## 6. 未改动声明

| 文件 | 状态 |
|---|---|
| `docs/evaluation/report-support-full/calibration.json` | 未改（sha256 `25f318993a3d9a5d…`） |
| `docs/evaluation/report-support-full/score.json` | 未改（sha256 `dc725bde8830e8c0…`） |
| `docs/evaluation/report-support-full/p3c/annotation_pack.json` / `annotation_sheet.csv` | 未改（审计版保留） |
| `judge_A.json` / `judge_B.json` / `contrast_pairs.json` / `packet_manifest.json` | 未改 |
| `reports/p8-closeout-p3/` 5 份 md + `summary.json` + `scorecard.json` | 未改 |
| P3 scorecard 的 per-task `report_citation_support` | 仍是生成时的 `NOT_MEASURED`，**不回填** 0.9429 |
