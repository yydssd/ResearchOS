# P3c Held-out 建包器说明（W3，0 API）

本目录的标注包由 `scripts/p3c_heldout_build.py` 离线生成。本文只描述**建包器**的用法、字段、风险标签规则、盲重复机制与去重/防泄漏口径；样本盘点结论（可用 seed/task、claim 数、成本等）由另一条盘点线单独给出，不在此预设。

## 纪律

- **0 API**：不读取任何 provider key，不调用模型，不联网；证据库以 `mode=ro` 只读打开。
- **不写判定结果**：包内不含判官输出、gold 答案、人工/子代理标签；`label`/`notes` 列全部留空待标。
- **不改 dev 包**：`docs/evaluation/p3c_expand/` 下任何文件只读引用，不修改、不复制其标签。
- 本阶段不跑 A/B judge；held-out 评分须等人工标注完成后另行授权。

## 输入目录约定

`--report-dir` 指向一批**新渲染**的任务报告目录，结构与既有 P3 报告一致：

| 条目 | 要求 |
|---|---|
| `summary.json` | 顶层映射 `task_id -> {status, run_id, mode, ...}`；仅 `status == "RENDERED"` 的任务进入解析 |
| `{task_id}.md` | 每条 Finding 一行：`N. 断言句 _(evidence e_...; source 报告所印标题)_`；行解析复用 `judge_report_support.parse_report_markdown`，标题、摘要、缺口 bullet 忽略 |
| `--db` | 只读 SQLite 证据库；`evidence` / `chunks` / `source_versions` 三表 join，字段含 `evidence_text`、`chunk_text`、`source_title`、`section`、`char_start/end`、`source_local_path`、`run_id` |
| `--dev-packet` | dev 包 `packet.json`，仅读取其 `claim_text` 与 `evidence_id` 做双重去重 |

Finding 引用的 evidence id 在库中无法解析时，该条被丢弃并计入输出摘要的 `unresolved_evidence`，不进入包。

## CLI

```bash
python scripts/p3c_heldout_build.py build \
    --report-dir reports/p8-closeout-p3c \
    --db reports/bench-p8-round4/bench.db \
    --out docs/evaluation/p3c_heldout \
    --dev-packet docs/evaluation/p3c_expand/packet.json \
    --dup-ratio 0.12 \
    --seed 20261120
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--report-dir` | `reports/p8-closeout-p3c` | 新渲染报告目录（`summary.json` + `*.md`） |
| `--db` | `reports/bench-p8-round4/bench.db` | 只读证据库 |
| `--out` | `docs/evaluation/p3c_heldout` | 输出目录 |
| `--dev-packet` | `docs/evaluation/p3c_expand/packet.json` | 只读 dev 包，用于去重 |
| `--dup-ratio` | `0.12` | 盲重复比例（按入选原条目数四舍五入取整） |
| `--seed` | `20261120` | 盲重复抽样随机种子，保证可复现 |

## 输出文件

| 文件 | 内容 |
|---|---|
| `packet.json` | 主标注包；top-level 为 `{claims, schema, scope, source_db}` |
| `annotation_sheet.csv` | 单行制标注表；`label`/`notes` 留空；盲重复在表中不可辨认 |
| `overlap_report.json` | 与 dev 包撞车被排除的条目：归一化文本哈希、命中的 dev id、排除原因 |
| `leak_scan.json` | 防泄漏自检结果：`clean` 与 `forbidden_hits` |

## 字段

### 兼容 dev 包的 14 个原字段

`claim_id`、`claim_text`、`evidence_id`、`evidence_text`、`source_title`、`source_excerpt`、`source_local_path`、`task_id`、`report_index`、`report_mode`、`run_id`、`section`、`char_start`、`char_end`。

- 新条目 `claim_id` 前缀为 `ho:`（形如 `ho:{task_id}:{index:02d}`）。

### held-out 新增字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `context_before` | string \| null | evidence 句的前一句；不足为 `null` |
| `context_sentence` | string | 命中的 evidence 本句 |
| `context_after` | string \| null | 后一句（脚注/表注随句子保留）；不足为 `null` |
| `context_missing` | bool | 证据句未能在源 chunk 中定位时为 `true` |
| `context_missing_reason` | string | 仅 `context_missing=true` 时给出定位失败原因 |
| `risk_tags` | list[string] | 确定性风险标记（多选，**不是标签**） |
| `risk_score` | int | 风险权重和，供过采样排序，**不是评分/标签** |
| `duplicate_of` | string | 仅盲重复条目存在，指向原条目 `claim_id`；CSV 不输出此列 |

上下文窗口用**确定性句子切分**（换行 + 句末标点 `. ! ?` 后空白），不调用模型；定位顺序为：归一化全等 → 词集合包含 → 模糊相似度 ≥0.75；均失败则置 `context_missing`。

## 风险标签规则表

规则全部为离线确定性启发式；标签是“易混提示”，不预设判定结论。

| `risk_tags` | 触发规则（claim / evidence / 前句） | 权重 | 说明 |
|---|---|---:|---|
| `footnote` | claim、evidence 或前句出现 `[n]`、`correction`、`erratum`、`incorrect`、`注` | 1 | 脚注/勘误指针不等于事实支持，需核对编号指向 |
| `trade-off` | 出现 `trade-off`、`at the cost of`、`at the expense of`、`expense of`，或 `however … degraded` / `degraded … however` | 1 | 代价/退化表述，注意 claim 是否把折中写成纯收益 |
| `qualifier` | **前一句**出现 `steps`、`configuration`、`precision`、`split`、`noise`、`setting(s)` | 1 | 条件/设定限定，核对限定范围是否被证据覆盖 |
| `table` | claim 或 evidence 出现 `Table N`、`Fig. N` / `Figure N` | 1 | 复述表/图编号或数值，核对行列设定与数字 |
| `cross-source` | 报告所印标题与证据库解析出的 `source_title` 不一致 | 1 | 跨源错引风险，核对证据是否真来自 claim 所指来源 |
| `verbatim` | 归一化后 claim 与 evidence 相似度 ≥ **0.90**（`SequenceMatcher`） | 2 | 近逐字条目，仍需逐字核对被改写的实体/数值/比较对象 |

`risk_score = Σ RISK_TAG_WEIGHTS[tag]`；`verbatim` 权重 2，其余 1。排序用于过采样风险候选，不进入标注判定。

## 盲重复机制

1. 入选原条目按 `claim_id` 排序后，用固定 `--seed` 的 `random.Random` 抽取 `round(n × dup-ratio)` 条（默认 12%）。
2. 每个被抽中原条目复制一份：文本、证据、上下文完全相同；包内 `claim_id = "dup:<原 id>"`，`duplicate_of = <原 id>` 可回溯。
3. **CSV 脱敏**：重复行在 `annotation_sheet.csv` 中写回原条目 id，不输出 `duplicate_of` 列，行内不出现 `dup:` 前缀；标注者无法从表内辨认哪两条是重复，用于检验标注一致性。
4. 抽样与比例可由 `--dup-ratio` / `--seed` 复现。

## 与 dev 包双重去重

逐条与 dev 包 83 条比对，命中任一路径即排除：

- **文本命中**：归一化 `claim_text`（小写、去弱化前缀、仅保留词）与 dev 某条相同 → 原因 `text_match`；
- **证据命中**：`evidence_id` 与 dev 某条相同 → 原因 `evidence_id_match`；
- 两者同时命中时两条原因都记录。

被排除条目写入 `overlap_report.json`：`claim_text`、`norm_hash`（归一化文本 SHA1 前 16 位）、`evidence_id`、`hit_dev_text_ids`、`hit_dev_evidence_ids`、`reasons`。dev 条目本身不进入 held-out 包，也不携带其旧标签。

## 防泄漏自检

- 包内禁止键名：`label`、`labels`、`labels_user`、`labels_subagent`、`labels_independent`、`reason`、`gold`、`expected`、`verdict`、`score`、`judge`、`judge_id`、`annotation`（精确匹配；`risk_score` 是风险排序字段，不属禁止键）。
- 禁止四类标签字面量以 JSON 字符串形式出现在包内。
- 扫描结果落 `leak_scan.json`：`clean: true`、`forbidden_hits: []` 为通过。

## CSV 列约定

表头固定为：

```
claim_id,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,label,notes
```

- `label`、`notes` 每行留空；
- `context_*` 单元格截断到 ≤300 字符，空值写空串；
- 单行制：任何单元格不含换行/回车；
- 盲重复行不出现可辨认标记。
