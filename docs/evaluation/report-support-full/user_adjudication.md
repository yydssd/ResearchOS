# report-level 引用支持：用户裁决记录（2 条争议）

- **日期**：2026-11-19（Asia/Shanghai）
- **actor**：user（真人裁决，不是模型标注）
- **范围**：仅 2 条争议 claim；不做全量真人校准
- **配套机器可读文件**：`docs/evaluation/report-support-full/user_adjudication.json`
- **本次不重跑 judge、不调 API**；`calibration.json` / `score.json` 未被修改

## 1. 两条裁决

| claim_id | A | B | 独立子 agent | 既有 calibration.json | **用户裁决** | 依据 |
|---|---|---|---|---|---|---|
| `report:aioir_005:01` | supported | partial | supported | partial | **partial** | 报告丢了 “reducing diffusion steps” 这一限定；24.75 dB 与该设置绑定，印出的句子不等于所引段落全额支持 |
| `report:aioir_004:03` | supported | supported | partial | partial | **partial** | 同段脚注明确说明 DeepUPE5 的量化结果 [100] 有误，0.69 dB 的差距不是干净比较 |

两条都基于**所引段落本身的证据**裁定，不是按 A/B/子 agent 的多数票洗掉。

## 2. 裁决后的口径

| 口径 | 结果 | 说明 |
|---|---|---|
| strict（partial 记为不支持） | **33/35 = 0.9429** | 2 条 partial 扣分 |
| lenient（partial 记为可接受） | **1.0** | 无 unsupported |
| 标注来源 | `user-adjudicated (2 claims)` | 现有 A/B 模型 judge + 独立子 agent 盲标之上的一层真人确认 |
| 未解决争议 | 0 | 2/2 已裁决 |

## 3. 这个文件**没有**证明什么

- **不等于**真人校准研究：`report_citation_support` 升级为 `MEASURED` 的门槛是 ≥30 条真人标签且 Cohen κ ≥ 0.60，本轮只有 2 条真人裁决，**门禁未满足**。
- 因此 `report_citation_support` 仍是 **`SCREENING_ONLY`**，P8 仍是 **`PARTIAL`**，本轮没有升级任何指标。
- `calibration.json` 既有的 `disputes` 是模型裁定链路的记录；本文件只补充**真人签字**这一层来源，两者并存、不互相覆盖。

## 4. 未改动声明

| 文件 | 状态 |
|---|---|
| `docs/evaluation/report-support-full/calibration.json` | 未改（sha256 `25f318993a3d9a5d…`） |
| `docs/evaluation/report-support-full/score.json` | 未改（sha256 `dc725bde8830e8c0…`） |
| `reports/p8-closeout-p3/` 5 份 md + `summary.json` + `scorecard.json` | 未改 |
| P3 scorecard 的 per-task `report_citation_support` | 仍是生成时的 `NOT_MEASURED`，**不回填** 0.9429 |
