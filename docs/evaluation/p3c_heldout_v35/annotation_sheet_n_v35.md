# fresh v3.5 N 层盲标说明（80 条）

本表是 held-out v3.5 的 N 层盲标表，共 **80 条**（natural 40 + hardcase 40，顺序已用固定种子 20261122 打乱，不按类型聚集）。

## 可见字段（严格 6 项）

`claim_id`、`claim_text`、`evidence_text`、`source_title`、`section`、`source_excerpt`。`source_excerpt` 是以 evidence 句为中心的原文窗口（约 900 字符），保留 PDF 抽取痕迹。

## 怎么标

逐行读 `claim_text`（报告里的一句话），再对照 `evidence_text` 与 `source_excerpt`，三选一：

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |
| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |

`notes` 可留空；有争议时写一句理由，便于复核。含数字的 claim 请逐项对照 evidence 的数字、单位与差值；判断以 evidence 为准，不要求 claim 内部各项互相自洽。

## 不要做的事

- 不要参考任何候选标签或历史结论，本表不提供。
- 不要按 claim_id 猜类型；`n` / `h` 只区分 natural / hardcase 两层，不暴露具体缺陷。
- 不要改 `claim_text` / `evidence_text`，只填 `label` 与可选 `notes`。

## 表结构

`claim_id,claim_text,evidence_text,source_title,section,source_excerpt,label,notes`
