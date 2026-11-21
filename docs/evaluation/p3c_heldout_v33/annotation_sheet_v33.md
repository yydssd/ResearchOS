# fresh v3.3 盲标说明（80 条）

本表是 held-out v3.3 的 N 层盲标表，共 **80 条**（natural 40 + hardcase 40，顺序已用固定种子打乱，不按类型聚集）。

## 怎么标

逐行读 `claim_text`（报告里的一句话），再看它引用的 `evidence_text`（论文原文），给三选一：

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |
| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |

`notes` 可留空；有争议时写一句理由，便于复核。

## 不要做的事

- 不要参考任何"候选标签"或历史结论，本表不提供。
- 不要按行号猜类型；表里没有 slice / hardcase 类型字段。
- 不要改 `claim_text` 或 `evidence_text`，只填 `label` 和可选 `notes`。

## 冻结与顺序

- 判官 prompt（`strict-a-v5`）已在标注前冻结：sha256 `434aee46…20773591`，见 `prompt_v5_frozen.json`。
- 你标完这 80 条之后，才会跑正式判官（A v5 主判 + A V2 配对）；在此之前不产生任何正式分数。

## 表结构

`claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`

`context_sentence` 是论文里被引用/被改写的那句原文，`context_before` / `context_after` 是它的前后文；`risk_tags` 只为提示"这句来自表格/图注/权衡表述"，不指向具体缺陷类型。

## 关于原文里的排版痕迹

`evidence_text` / `context_*` 逐字保留 PDF 提取的痕迹：行尾断词连字符（如 `mod- els`、`perfor- mance`）、`ﬁ`/`ﬂ` 连字、页码断行。这是为了保真，不是拼写错误；判断时按字符如实读，不要因为断词本身改变标签。
