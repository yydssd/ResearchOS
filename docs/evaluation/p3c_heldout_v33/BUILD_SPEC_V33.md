# P3c held-out v3.3 packet 构建规范（冻结）

本文件是 fresh v3.3 packet 的唯一 schema 与内容口径。**由 OrganizeAgent 在写 claim 之前冻结**，任何结构性改动都必须先改本文件并说明理由。
实现校验以 `scripts/p3c_v33_validate.py` 为准；与本文件冲突时，以校验脚本报错为准并回来修本文件。

## 1. 范围与目标

- 研究对象：报告级 claim 是否被所引 evidence 支持（三分类 supported / partial / unsupported）。
- 总量 **180 条**：
  - **V 层 = 100 条**：逐字层，claim 与 evidence 完全一致，无 invalidating note，期望 supported。
  - **N 层 = 80 条**：40 natural + 40 hardcase。
- hardcase 配额（严格，一条不多一条不少）：
  | hardcase_type | 条数 | 期望标签方向 |
  |---|---:|---|
  | `scope_widen` | 10 | partial / unsupported（claim 范围大于 evidence） |
  | `alias_swap` | 6 | unsupported（实体替换） |
  | `alias_control` | 4 | supported（对照组：标题无缩写，claim 用本文方法名） |
  | `number_swap` | 8 | unsupported（数值被改） |
  | `caption_or_mechanism` | 6 | partial / unsupported（把图注/机制说成结论） |
  | `trade_off_or_condition` | 6 | partial（丢掉限定条件/代价） |
- 表/图类 claim（claim 只能由表格或图里读出）**不计入 180**，单独进 `figure_table` 数组（≥4 条），`claim_text` 置 `null`，必须附对应页截图。

## 2. 文件布局

```
docs/evaluation/p3c_heldout_v33/
  BUILD_SPEC_V33.md          # 本文件
  V33_PACKET_PLAN.md         # 构建计划、流程、配额分配、风险
  SEEDS_V33.md               # 12 篇种子与素材（由 seed agent 产出）
  seeds_v33.json
  pdfs/                      # .gitignore，不进 git
  text/                      # .gitignore，不进 git
  packet.json                # 180 claims + figure_table
  build_summary_v33.json     # 配额计数、sha256、去重结果
  annotation_sheet_n_v33.csv  # 80 条盲标表（N 层，label 列留空）
  annotation_sheet_v33.md    # 标注说明
  figure_table/              # 页截图 png
  prompt_v5_frozen.json      # strict-a-v5 冻结记录（已在标注前生成）
```

## 3. claim 记录字段（逐条必须齐全）

```json
{
  "claim_id": "v33:v:<slug>:01",           // v / h / n 见 §4
  "claim_text": "...",                     // 报告口吻的一句话
  "evidence_id": "e_v33_<sha256(claim_id + \\x1f + evidence_norm) 前12位>",  // 见 §4 唯一性规则
  "evidence_text": "...",                  // 论文原文逐字
  "evidence_kind": "text",
  "source_title": "...",                   // 论文标题原文
  "source_local_path": "docs/evaluation/p3c_heldout_v33/text/<slug>.txt", // 仓库相对路径
  "source_excerpt": "...",                 // 见 §5 窗口规则
  "char_start": 1234, "char_end": 1301,    // evidence 在全文 text 中的偏移
  "section": "4.2",                        // 可选，能定位就填
  "report_index": 1,                       // 同 slug 内 1..n，连续
  "report_mode": "extractive" | "llm",
  "run_id": "v33_<slug>",
  "task_id": "<slug>",
  "layer": "V" | "N",
  "slice": "text_verbatim" | "natural" | "hardcase",
  "hardcase_type": null | "scope_widen" | "alias_swap" | "alias_control" | "number_swap" | "caption_or_mechanism" | "trade_off_or_condition",
  "is_control_pair": false | true,         // alias_control 必 true，其余 false
  "derived_from_claim_id": null | "v33:v:<slug>:NN",  // hardcase 从哪条 V 句派生；alias_swap/number_swap 必填
  "context_before": "..." | null,
  "context_sentence": "...",               // 被改动前的原句（逐字），hardcase 必填；V/natural 也填原文
  "context_after": "..." | null,
  "context_missing": false,
  "invalidating_note_field": "",
  "verbatim": true | false,
  "identity_reason": "verbatim_identity" | "not_verbatim",
  "minority_candidate": true | false,      // 命中 footnote/trade-off/qualifier/table/cross-source 时为 true
  "risk_score": 0,
  "risk_tags": []
}
```

## 4. claim_id 与层规则

- V：`v33:v:<slug>:NN`，`slice=text_verbatim`，`report_mode=extractive`，`verbatim=true`，`identity_reason=verbatim_identity`。
- natural：`v33:n:<slug>:NN`，`slice=natural`，`report_mode=llm`，`verbatim=false`。
- hardcase：`v33:h:<slug>:NN`，`slice=hardcase`，`report_mode=llm`，`hardcase_type` 必填。
- 同一 slug 内 `report_index` **按层连续**（V 从 1 起、N 从 1 起，各自连续）**或** 全 slug 连续（V 然接 N）；两种都合法，但一个 slug 内不要混用。`claim_id` 编号与 `report_index` 对齐（两位，01 起）。

**evidence_id 唯一性**：同一句 evidence 可能被多条 claim 复用（如一条 V 句派生 scope 与 trade-off 两条 hardcase），因此 id 必须绑定 claim：
`evidence_id = "e_v33_" + sha256(claim_id + "\x1f" + normalize(evidence_text)).hexdigest()[:12]`。

## 5. 逐字与窗口规则

1. **evidence_text 必须是 `text/<slug>.txt` 的原文子串**（`text.find(evidence_text)` 必须命中，且等于记录的 `char_start`）。
2. `char_start/char_end` = evidence 在全文中的绝对偏移，`char_end = char_start + len(evidence_text)`。
3. `source_excerpt` 复刻既有判官窗口：`text[max(0,char_start-250) : char_end+350]`，左端截断加 `...`、右端截断加 `...`，总长截到 900 字符。
4. `context_sentence` 必须逐字等于原句；`context_before` 取全文该句前一个句子（找不到给 null），`context_after` 取后一个句子。
5. V 层硬校验：`normalize(claim_text) == normalize(evidence_text)`（小写、去标点、压缩空白），不允许任何增删词。
6. `claim_text` 长度 ≥12 词（V 层若原句本身过短，另选更长的结果句）。12 而非常用的 15，是因为 PDF 断词连字符会把一个词切成两个 token；真正的门槛是"句子能独立承载一个可判断言"。

## 6. 各类型 claim 的构造口径

- **natural（40）**：把一句结果句改写成报告口吻（可换主语、可省略部分限定、可合并两个相邻句），**不改数字、不换实体**。允许出现少量真实报告会有的轻微压缩（期望 partial），但不得故意伪造。
  - 目标气质：约 22 supported / 13 partial / 5 unsupported，仅作配额指引，最终标签由用户盲标。
- **scope_widen（10）**：evidence 句有明确限定（某个数据集/某个设置/某类场景），claim 把它扩成 `all datasets` / `every setting` / `consistently` / `generalizes to` 等。数不改、实体不改。
- **alias_swap（6）**：evidence 用 `our model`/`our method` 指代本文方法（标题含本方法缩写），claim 把这个方法换成**另一篇论文的方法名或另一个模型**（如把本方法写成 SwinIR/CLIP/ResNet-50）。必须选 `title_contains_abbrev=true` 的论文。
- **alias_control（4）**：必须选 `title_contains_abbrev=false` 的论文；claim 用**本文方法自己的名字**（正文里的缩写，如 "Ours" 之外的自称，例如 "SegFormer-B2" 若正文这样叫）指向本论文方法，evidence 是 `our model`。`is_control_pair=true`、`derived_from_claim_id` 指向对应 V 句。**不得**用已知错误 claim 冒充对照。
- **number_swap（8）**：改动一个具体数字——指标值（52.1→54.1）、百分比（+1.8→+3.8）、参数量/FLOPs、数据集规模——其余照抄。改动必须有可读性（不要改成明显荒谬的 1000%）。
- **caption_or_mechanism（6）**：claim 把图注/表格读法/模块机制说成"结果表明…"，或把机制描述补成效果结论；evidence 只支持机制描述、不支持该效果。
- **trade_off_or_condition（6）**：evidence 是带代价/条件的完整句（"…at the cost of 2× latency" / "only when …"），claim 删掉代价或条件只留收益。
- 所有 hardcase：`evidence_text` 逐字保留、`context_sentence` 保留原句，方便复核"改了什么"。

## 7. 去重（双路零重叠，对三套旧 packet）

归一化：`lower → 去所有标点 → 压缩空白`。
1. `normalize(claim_text)` 与 dev-83、held-out v2、v3.2 三套 packet 的 `normalize(claim_text)` **零交集**。
2. `normalize(evidence_text)` 与上述三套的 `normalize(evidence_text)` **零交集**（比 evidence_id 更实质；id 命名空间新起 `e_v33_` 确保 id 也不撞）。
3. 同一 packet 内 `claim_text` 归一化后也必须唯一。

旧 packet 路径：
- dev-83：`docs/evaluation/p3c_expand/packet.json`
- held-out v2：`docs/evaluation/p3c_heldout_v2/packet.json`
- v3.2：`docs/evaluation/p3c_heldout_v3/packet.json`

## 8. 盲标表规则

`annotation_sheet_n_v33.csv` 列固定：
`claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`
- 80 行 = N 层全部（40 natural + 40 hardcase），**乱序**（seed 固定，例如 20261121），行号与 packet 顺序无关。
- `label`、`notes` 必须为空。
- **禁止出现** `slice`、`hardcase_type`、`is_control_pair`、`derived_from_claim_id`、任何期望标签/候选标签、任何 `minority` 字段。
- `mode` 只写 `natural` / `hardcase`? **不**——`mode` 列写 `llm`（与旧表一致），不泄漏 slice。表里不得有能反推 hardcase 类型的字段（`risk_tags` 只允许 `verbatim`/`table`/`figure`/`trade-off`/`qualifier` 这类不指向具体注入类型的标签）。

## 9. 冻结与顺序

1. `prompt_v5_frozen.json` 在用户标注前生成并冻结（sha256 `434aee46…20773591`，14864 字符，165 行，diff sha256 `9b5c5273…b8c74`）。
2. 顺序：packet → 盲标表 → **用户标 80 条** → 才允许跑正式判官。
3. 判官跑完后若发现 packet 缺陷，只能作废该批并重建，**不得**改 packet 去迁就判官。
