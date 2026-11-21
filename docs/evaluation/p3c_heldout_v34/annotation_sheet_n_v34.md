# fresh v3.4 盲标说明（80 条）

本表是 held-out v3.4 的 N 层盲标表，共 **80 条**（natural 40 + hardcase 40，顺序已用固定种子打乱，不按类型聚集）。

## 怎么标

逐行读 `claim_text`（报告里的一句话），再看它引用的 `evidence_text`（论文原文），给三选一：

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |
| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |

`notes` 可留空；有争议时写一句理由，便于复核。

- 遇到含数字的 claim：请逐项对照 evidence 里的数字、计量单位以及相邻的增量/差值是否一致；判断一律以 evidence 为准，不要求 claim 内部各项之间互相自洽。

## 不要做的事

- 不要参考任何"候选标签"或历史结论，本表不提供。
- 不要按行号猜类型；表里没有 slice / hardcase 类型字段。
- 不要改 `claim_text` 或 `evidence_text`，只填 `label` 和可选 `notes`。

## 表结构

`claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`

`context_sentence` 是论文里被引用/被改写的那句原文，`context_before` / `context_after` 是它的前后文；`risk_tags` 列仅为保持 schema 一致而保留，本盲表中一律留空，不提供任何缺陷类型或风险提示。

## 关于原文里的排版痕迹

`evidence_text` / `context_*` 逐字保留 PDF 提取的痕迹：行尾断词连字符（如 `mod- els`、`perfor- mance`）、`ﬁ`/`ﬂ` 连字、页码断行。这是为了保真，不是拼写错误；判断时按字符如实读，不要因为断词本身改变标签。
