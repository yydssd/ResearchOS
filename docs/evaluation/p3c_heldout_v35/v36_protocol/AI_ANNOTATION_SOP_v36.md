# v3.6 AI 标注 SOP（全文预读 + context 判定版 · v3.6-final 定稿，2026-11-29）

> 适用：用 AI 代理做证据支持度标注。**未完成阶段 A 的代理，其标签一律拒收。**
> 规则全文：`BOUNDARY_RULES_v36_final.md`（同目录，v3.6-final 定稿，2026-11-29；草案 `BOUNDARY_RULES_v36_draft.md` 已被取代，仅存档）。
> **任务定义（2026-11-29 更正）：claim = evidence + context。** 判定单位是「claim 与 evidence 及同一篇论文的上下文」的对应关系，不是 evidence 单句。标注时**可以且应当**查全文与前后文。

## 1. 输入与红线

- 待标表：`reports/p3c-human-blind-v35/calibration/v2/calibration30_v2_sheet.csv`（30 行，`CAL2-01…CAL2-30`）。
- 全文目录：`reports/p3c-human-blind-v35/distribution/shared/fulltext/`（12 篇，见下表）。
- 证据页截图：`reports/p3c-human-blind-v35/distribution/shared/shots/`（文件名 `HB-xxx_pN.png`，表内 `section` 给出页码）。
- **禁止读取**：`calibration30_v2_key.json`、`calibration30_key.json`、任何 gold/判官/评分文件、`diff_table.md`、`agents/pack/`、其他代理的作答。违反即整批作废。
- 代理之间不得共享阅读笔记、fact card 或标签。
- **上下文红线**：只能取自**同一篇论文（含附录）**；claim 必须是**本文的方法/结果**；上下文**只能检验** claim，**不能替 claim 加内容**（claim 没写的不能补成"它说了"，claim 抬高的强度必须由上下文实际支撑）。

## 2. 论文清单（必须逐篇读完）

| 文件 | 论文 |
|---|---|
| `albef.txt` | ALBEF |
| `bytetrack.txt` | ByteTrack |
| `colbertv2.txt` | ColBERTv2 |
| `conformer.txt` | Conformer |
| `cql.txt` | Conservative Q-Learning (CQL) |
| `ddpm.txt` | Denoising Diffusion Probabilistic Models |
| `depth-anything.txt` | Depth Anything |
| `mask-rcnn.txt` | Mask R-CNN |
| `segment-anything.txt` | Segment Anything |
| `starcoder.txt` | StarCoder |
| `t5.txt` | T5 |
| `wav2vec2.txt` | wav2vec 2.0 |

## 3. 阶段 A：全文预读 + fact card（每篇一次）

对每篇论文：

1. 从头到尾读完整个 txt（长文分块读，记录 `offset` 范围；不得只读摘要或与 claim 相关的段落）。
2. 产出 `fact_cards/<paper>.json`，字段：

```json
{
  "paper": "starcoder",
  "title": "StarCoder: may the source be with you!",
  "chars_total": 175386,
  "chars_read": 175386,
  "pages_read": "all",
  "method_names": ["StarCoder", "StarEncoder", "StarCoderBase"],
  "models_per_experiment": {"PII detection": "fine-tuned StarEncoder", "HumanEval": "StarCoder"},
  "datasets": ["..."],
  "baselines": ["..."],
  "key_tables": ["Table 8: PII ...", "Table 9: ..."],
  "we_referent": "按节区分：§4.3 的 we 指微调 StarEncoder",
  "notes": "任何会被 claim 用到的指代/条件"
}
```

3. 只有 fact card 写完后，才允许标注该篇对应的条目。

**全文/上下文的用途（2026-11-29 更正）**：解析指代、补足条件与基线、核对数字来自哪张表、**给出机制/因果说明**、**确认范围与 hedge 的实际覆盖**。
**仍然禁止**：跨论文挪用结论；把上下文里别的方法/别实验的结果算到 claim 头上；用上下文替 claim 改写法（claim 未声称的内容不算它说对了）。

## 4. 阶段 B：逐条标注（六步顺序）

对每条 claim：

1. 按 `BOUNDARY_RULES_v36_final.md` 的第 1→6 步顺序检查，**先命中先定级**。
2. **2b 证据错位检查**：上下文只能检验 claim，不能拿本文别处的另一句独立命题顶替 evidence。若 evidence 句与 claim 讲的是不同命题（例如 CAL2-03：evidence 讲 D4RL 任务构成，claim 讲 threshold 数量与免调参），即使 claim 在本文另一节成立，也判 `unsupported`；同节出现 threshold 关键词不构成支持。
3. **第 1 步的强制动作（2026-11-28 新增，必做）**：先从 claim 原文抄出核心名词短语填入 `claim_np`，再从 evidence 原文抄出对应名词短语填入 `evidence_np`；两段都必须是**原文字串**，不得概括、不得翻译、不得用同位语替换。抄完再判断二者是否指向同一对象。**禁止把 claim 的措辞当作 evidence 的措辞**（claim 写 "prompt pairs"、evidence 写 "each pair" 时，必须回原文确认 pair 指什么，不得互认）。
4. 输出字段：

```json
{
  "cal_id": "CAL2-01",
  "label": "supported|partial|unsupported|cannot_determine",
  "rule_step": 1,
  "claim_np": "claim 原文中的核心名词短语（逐字）",
  "evidence_np": "evidence 原文中对应的名词短语（逐字）",
  "evidence_quote": "evidence 或上下文中支持/反驳 claim 的原词片段",
  "context_used": true,
  "context_sources": "用到的段落：§4.3 + Table 8 第 2 列（不用上下文则留空）",
  "notes": "一句话：命中第几步、哪处不符（partial 必须写明唯一的降级维度 D3/D4/D5）",
  "paper_read": true,
  "fact_card": "fact_cards/starcoder.json"
}
```

5. `partial` / `unsupported` 的 notes 必须写出具体不符点，不能只写"感觉不对"；`partial` 还必须按规则 §0.5 指明**唯一的那一处降级维度**（D3 范围 / D4 强度限定 / D5 条件基线），写不出唯一维度就不许判 `partial`。
6. **第 4 步（机制/因果）按上下文判**：上下文明确给出因果/机制且与 claim 强度相称 → `supported`；只有弱因果（contributes / helps / couples）而 claim 抬成 primary / only → `partial`；全篇也无因果表述 → `unsupported`。notes 里要写清"上下文哪一句给了机制"。
7. 命中第 5 步时，必须在 notes 里点出 evidence 或上下文中的那个限定词原词（`however` / `but` / `although` / `only` / `sometimes` / `up to`，或 `in most cases` / `typically` / `at most` 等等价 hedge）；若上下文明确说明该限定不适用于此结论，则不降级，并在 notes 写明依据。
8. `cannot_determine` 全表 ≤8；用了必须写缺哪一项。

## 5. 交付

- `CAL2_answers.json`，结构：

```json
{
  "annotator": "AGx",
  "sheet_sha256": "从表内读到的 sha256（页面/说明给出）",
  "answers": { "CAL2-01": {"label": "...", "notes": "...", "rule_step": 1, "claim_np": "...", "evidence_np": "...", "evidence_quote": "...", "context_used": true, "context_sources": "...", "paper_read": true, "fact_card": "..."}, "...": {} }
}
```

- 同时交 `fact_cards/` 目录与一份 `reading_log.md`（每篇的 chars_read、起止 offset、耗时）。
- 缺任意一项，协调人拒收。

## 6. 自检（交付前）

- [ ] 30 个 key，与 `CAL2-01…CAL2-30` 一一对应，无缺无多。
- [ ] 12 篇 fact card 齐全，`chars_read == chars_total`。
- [ ] 每条有 `rule_step` 与 `evidence_quote`；partial/unsupported 的 notes 非空。
- [ ] **每条有 `claim_np` / `evidence_np`，且二者分别是 claim_text / evidence_text 的子串**（校验：各自去掉全部空白字符与小写化后，是否为对应字段的子串；不是即视为概括或改写，整条作废）。
- [ ] 判 `partial` 的条目都写明了**唯一**的降级维度（D3/D4/D5）；写不出唯一维度的一律改判或升级，不许留 partial。
- [ ] 走第 5 步的条目，notes 里点出了 evidence 的限定词原词。
- [ ] 每条有 `context_used`；为 true 的写明了 `context_sources`（小节 / 表号 / 页码）。
- [ ] 没有任何一条把别的论文或别的方法的结论算到 claim 头上（抽查 unsupported/partial 的 notes 是否引用了同篇、同对象）。
- [ ] 判 `supported` 且 `context_used = false` 的条目，其 evidence 单句是否真能独立支撑 claim；不能的必须复核。
- [ ] 实体题（若遇到方法名/被测对象）先走第 1 步，不允许"属于同一模型"放行。
- [ ] **D1 命中直接 `unsupported`**：实体/对象/基线被换即硬判 unsupported，不按"一处降级"计入 §0.5 五维计数。
- [ ] **比较对象限定计入 D5**：single-model entries、without bells and whistles 等比较对象/基线限定归入 D5 条件/基线维度，与 D3 范围维度独立计数，不混作一维。
- [ ] **claim 只引一项指标不算降级**：evidence 含多项指标而 claim 只引其中一项（如只报 FID 不报 IS），不降级；仅当所引用指标的量值/方向/范围/强度失真时才降级。
- [ ] 未读取任何 key/gold/其他代理产物。
