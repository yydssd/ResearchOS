# Judge A 生成机制调查报告（report-level citation support）

- **日期**：2026-11-19
- **范围**：`docs/evaluation/report-support-full/` 下的 judge A / judge B（35 条 report claim 的 supports 判定）
- **方式**：只读代码与冻结产物，**0 API**、未改任何代码与产物、未 commit；报告本身为本次新增文件
- **仓库状态**：调查期间 MainAgent 有 4 个 docs 提交（`5c2e9b7` 15:33、`4fde034` 16:21、`e45003f` 16:22、`581576a` 16:25），HEAD 现为 `581576a`；本报告引用的代码行号以当前工作树为准

---

## 0. 一页结论

**A 的 35/35 supported 是模型真实输出，不是代码默认值；但它不是"随机盖章"，而是"看得见区分、看不见细微"。**

三条原因，按证据强度排序：

1. **任务被构造得接近同义改写判定**：packet 只放报告行内自引的**那一条**证据，而 claim 正是 LLM 依据该句合成的（claim 中位 130 字符、evidence 中位 159 字符；**claim 内容词被 evidence 覆盖的比例** 均值 **0.823**（去停用词口径）、0.778（全词元口径），35/35 ≥0.50，23/35 ≥0.80；口径与复算见附录 A）。判定退化成"这句改写是否被原句许可"，天然高 supported。
2. **判定粒度只到句子、不核 excerpt**：两条 partial 的决定性信息都在 `source_excerpt` 而不是 `evidence_text` 句内——`005:01` 的限定条件在前一句，`004:03` 的更正脚注在句后（实测该脚注**确实在** excerpt 里）。A 的 reason 35/35 都是 "Evidence states …" 式复述，没有一次要素比对。
3. **单次采样，温度 0 但服务端非确定**：A、B 同 prompt、同模型、同温度、同顺序、**输入逐字节相同**（sha256 `09d361a3…`）。B 唯一那条 partial 是 `005:01`，属于同一配置下的一次抖动，不是"B 更严"的角色差异。

**反证 A 不是"无脑 supported"**：同一模型、同一 prompt、同一校验链，对 35 条**跨源错误证据**判 **35/35 unsupported**（A、B 都是）。它能拒绝"换了论文"，只是不拒绝"同一句里丢了限定"。

**对真人标签的表现**：用户 33 supported / 2 partial；A 一致率 **0.9429**、κ **0.0**；B 一致率 **0.9714**、κ **0.6535**。A 的瓶颈不是"判得太松导致一致率低"（它只错 2 条），而是**一次都没落在少数类**，κ 被 prevalence 压到 0。

---

## 1. 完整链路（packet → prompt → 模型 → 解析 → 归一化 → 落盘）

链路分三段，**建包离线、判定在线、评分离线**：

| 段 | 脚本 | 是否联网 | 产物 |
|---|---|---|---|
| 建包 | `scripts/judge_report_support.py` | 否（DB `mode=ro`） | `judge_A.json`、`judge_B.json`、`judge_split.json`、`contrast_pairs.json`、`calibration_subset.json`、`packet_manifest.json` |
| 判定 | `scripts/run_citation_judge_api.py` | **是**（DeepSeek 兼容端点） | `judge_A_labels.json`、`judge_B_labels.json`、`contrast_A/B_labels.json` |
| 评分 | `scripts/score_report_support.py` / `score_annotator_labels.py` | 否 | `score.json`、`p3c/annotation_score.json`、`p3c/user_score/annotation_score.json` |

### 1.1 packet 构造

- 入口常量：`judge_report_support.py:23-27`（报告目录 `reports/p8-closeout-p3/`、DB `reports/bench-p8-round4/bench.db`、输出 `docs/evaluation/report-support-full/`、`DEFAULT_MODEL="deepseek-flash"`）。
- 报告行解析：正则 `_FINDING`（`:31-34`），要求行形如 `N. 句子 _(evidence e_…; source 标题)_`；`parse_report_markdown()`（`:37-57`）只收这种行，标题/Summary/Coverage Gaps 全部跳过。
- claim ↔ evidence 配对：**只按报告行内印出的 evidence id**，`build_claims()`（`:124-168`）查不到直接 `raise KeyError`（`:143-147`）；**不做语义检索、不给候选、不重排**。
- 证据读取：`load_evidence()`（`:65-94`），`mode=ro` URI（`:60-62`），联表 `evidence ⟕ chunks ⟕ source_versions`（`:69-77`）。
- 上下文窗口：`centered_excerpt()`（`:97-121`）以证据句为中心，左取 250 字符、右取 350 字符、总上限 900；证据句不在 chunk 里时退化为"证据句 + chunk 前 900 字符"。
- 建包自检：`build_packet()`（`:240-265`）强制 35 条、id 唯一、excerpt 必须包含证据句原文。
- 落盘：`judge_A.json` 与 `judge_B.json` 是**同一个 dict 写两遍**（`:275-276`），结构 `{annotator, judge_model, schema, claims}`（`:269-274`）；`judge_split.json` 为 35 条 double、`single: []`（`:277-285`）。

### 1.2 prompt（逐字，唯一一份，A/B 共用）

**文件**：`scripts/run_citation_judge_api.py`，常量 `SYSTEM_PROMPT`（`:43-72`）。

```text
You are a strict citation-support judge.

For each item you receive:
- claim_id
- claim_text: the claim being judged
- evidence_text: the cited evidence sentence
- source_title, section: bibliographic context only
- source_excerpt: the complete source chunk containing the evidence

Decide whether the cited evidence supports the claim as written. Use exactly
one label:
- supported: the evidence directly entails the claim as written.
- partial: the evidence supports part of the claim but the claim overstates,
  drops a key qualifier, or changes scope.
- unsupported: the evidence does not support the claim, contradicts it, or
  is about a different object/setting.
- unclear: the evidence is too fragmentary/ambiguous to decide.

Judge only the claim against the supplied evidence. Do not use outside
knowledge, do not reward a citation merely because it exists, and do not
assume the claim is true because it sounds plausible. A claim copied verbatim
from the evidence is not automatically "supported" if the sentence itself is
only a fragment; judge what the sentence actually says.

Return JSON only, with this shape:
{"labels":[{"claim_id":"<exact id>","label":"supported|partial|unsupported|unclear","reason":"<=120 chars"}]}

Return one entry for every input item, in the same order. No prose outside the
JSON object.
```

**User 消息**（`:136`）无散文模板，直接 JSON 序列化：

```python
{"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)}
```

**每条 item 的字段**（`_claim_items()`，`:88-102`）：`claim_id, claim_text, evidence_text, source_title, section, source_excerpt`；注释明确 "drop all_evidence to bound prompt size"（`:89`）。仓库里的 report 包**没有** `all_evidence` 字段（与 P1 的 921 条链路不同，后者见 `judge_citation_support.py:148,164`）。

**few-shot：无**（全脚本无示例）。**独立 schema 文件：无**，只有 system prompt 内联的 JSON 形状（`:67-68`）。

### 1.3 模型与参数

| 项 | 值 | 出处 |
|---|---|---|
| 端点 | OpenAI 兼容 `{base_url}/chat/completions`，默认 `https://api.deepseek.com` | `run_citation_judge_api.py:146`、`:332` |
| 模型 | `deepseek-flash`，**强制锁定**（其它值直接 `return 2`） | `:331`、`:353-355`；`judge_citation_support.py:26` |
| temperature | **0**（写死） | `:139` |
| response_format | `{"type": "json_object"}` | `:138` |
| max_tokens / top_p / seed / thinking | **均未设置**（payload 只有 4 个键） | `:132-140` |
| 流式 | 否（同步 `httpx.Client`） | `:145-146` |
| 超时 | 900 s | `:261`、`:306` |
| 重试 | 3 次，退避 5/10 s | `:143`、`:195` |
| 并发 | 无，按 group 串行 | `:256-257` |
| 分组 | CLI 默认 40；**实际落盘为 20 + 15** | `:333`；`judge_A_labels.json` 的 `calls` |
| 凭证 | `RESEARCHOS_LLM_API_KEY` → `DEEPSEEK_API_KEY` → 可选 `--api-key-file`；**不解析 .env** | `:343-352` |

### 1.4 响应解析与校验（无容错、无默认值）

`_call_model()`（`:122-196`）：

- 严格 `json.loads(content)`（`:154`）；非 JSON 直接抛错（`:155-156`），**没有正则抽 JSON、没有容错修补**。
- 必须 `parsed["labels"]` 是 list（`:157-159`）；每条目：
  - 必须是对象（`:165-166`）；
  - `claim_id` 必须在预期集合（`:170-171`）；
  - 不可重复（`:172-173`）；
  - `label` 必须精确命中四标签（`:174-175`）；
  - `reason` 截断 120 字符（`:177`）。
- 最终要求 `seen == expected`（**:顺序也必须一致**，`:179-185`）。
- 失败：重试 3 次后 `raise RuntimeError`（`:196`）；**不写半成品**（`.tmp` + `replace`，`:79-85`；`_run_claims` 成功一组才写盘，`:266-275`）。

### 1.5 标签归一化

- 合法集合：`("supported", "partial", "unsupported", "unclear")`（`judge_citation_support.py:27`；`judge_report_support.py:29`）。
- **无大小写归一、无同义词映射、无空格清洗**：`label = str(entry.get("label",""))` 后直接成员判断（`:168`、`:174`）。
- 非法值 → `RuntimeError`（`:175`）；**没有默认标签、没有把 unclear 并入 supported 的分支**。
- 本次 70 条判定（A 35 + B 35）中 `unclear` = 0、`unsupported` = 0。

### 1.6 落盘

`_run_claims()`（`:229-276`）写 `judge_{A|B}_labels.json`：

```json
{"model":"deepseek-flash","annotator":"model-annotated, annotator model identity unavailable",
 "labels":{claim_id:label},"reasons":{claim_id:reason},"calls":[{group,n,prompt_tokens,completion_tokens,model_returned}]}
```

（字段见 `:266-275`；`ANNOTATOR_IDENTITY` 定义在 `judge_citation_support.py:25`。）
对照实验写 `contrast_{A|B}_labels.json`，多一个 `"expected":"unsupported"`（`:279-322`、`:316`）。

**文件名澄清**（用户提到的两个名字都真实存在，但角色不同）：

| 文件 | 是什么 | 大小 / sha |
|---|---|---|
| `judge_A.json` / `judge_B.json` | **无标签的盲输入包**（A、B 内容完全相同） | 50,534 B，sha256 `09d361a3d26fa2f5e2bf059a…` |
| `judge_A_labels.json` / `judge_B_labels.json` | **模型标签 + reason + calls 记账** | 6,140 / 6,076 B |

---

## 2. A 与 B 的差异

### 2.1 逐项对照

| 维度 | A | B | 相同？ |
|---|---|---|---|
| 读取的 packet | `judge_A.json`（`:203` 写死） | 同样读 `judge_A.json`（不读 `judge_B.json`） | **相同** |
| packet 字节 | — | — | **完全相同**（`A==B` 为 True，sha256 一致；`packet_manifest.json` 两值相同；`tests/unit/test_report_support_packet.py:60-62` 断言 `a==b`） |
| prompt | `SYSTEM_PROMPT` | 同一常量 | **相同** |
| 模型 / 温度 / response_format | deepseek-flash / 0 / json_object | 同 | **相同** |
| 证据顺序 | `selected = list(claims)` 原序（`:245`） | 过滤 double 后仍原序（`:242-243`） | **相同**（本包 35 条全 double、`single=[]`） |
| instruction / few-shot / schema | — | — | **相同** |
| 后处理与校验 | `_call_model` 同一校验链 | 同 | **相同** |
| 唯一代码差异 | `judge=="B"` 时只取 `judging=="double"` 的条目 | — | **空操作**（`judge_split.json` 的 `double` = 全部 35、`single` = 空） |
| 输出文件名 | `judge_A_labels.json` | `judge_B_labels.json` | 不同 |

### 2.2 为什么 A 全 supported、B 有一条 partial

**结论：这是同一配置两次独立批次运行的采样差异，不是 prompt/模型/角色的差异。**

支撑：

1. 配置逐项相同（上表），输入逐字节相同。
2. 两次调用的 prompt token 完全一样（5,344 + 4,262），说明送入内容一致；completion token A 4,753、B 3,283，说明输出侧文本不同。
3. 温度设为 0 **不保证确定性**（服务端批处理/MoE 路由等因素），本地无法判定具体来源——这一点只能写成"推断"，不能写成事实。
4. B 那一条 partial 是 `report:aioir_005:01`，且它的 reason 明确引用了限定条件（见 §4.2）——说明模型**有能力**读到 excerpt 里的前一句，只是 A 那次没读。
5. 旁证：B 与 `labels_independent.json`（独立子 agent）**35/35 完全一致**；A 与它 34/35（差 `005:01`）。

**含义**：A/B 之间 0.9714 的一致率只度量"重复稳定性"，**不**度量"严格 vs 宽松"两种口径；把 A/B κ=0.0 读成"两个评判者意见毫不相干"是误读（真实原因是 A 单标签分布退化）。

---

## 3. 输入呈现

### 3.1 送进模型的到底是什么

每条 item 只有 6 个字段（`_claim_items()`，`:88-102`）：

| 要素 | 有/无 | 说明 |
|---|---|---|
| `claim_text` | 有 | 报告印出的合成句 |
| `evidence_text` | 有 | 报告引用的**那一条**证据句 |
| `source_title` | 有 | 35/35 非空；prompt 定性为 "bibliographic context only" |
| `section` | 有 | 章节名，如 "4.1 State of the Art Comparisons" |
| `source_excerpt` | 有 | 围绕证据句的窗口（≤900 字符，实测均值 563 字符） |
| `task_id` / `run_id` | **无** | `_claim_items` 丢弃（packet 里有，但未发） |
| 任务/领域上下文 | **无** | prompt 没有任何领域简介 |
| "这是被引证据"的逐条标注 | **弱** | 仅在 system prompt 里写 "the cited evidence sentence"；item 内无标记 |
| 多个候选证据 | **无** | 单证据；错误证据在**另一轮** contrast 实验里 |
| 基线/对照的结构化字段 | **无** | 只存在于自由文本里 |
| 置信度/先验/标签提示 | **无** | 任何 item 都不带 |

### 3.2 claim 与 evidence 的关系（关键）

| 指标 | 值 | 计算方式 |
|---|---:|---|
| claim 原样作为 evidence 子串 | **0/35** | `claim_text in evidence_text` |
| 归一化后相等 | **0/35** | 小写+去标点空白+连字符，只留 `[a-z0-9%]` |
| 内容词被证据覆盖（containment，去停用词） | **均值 0.823 / 中位 0.824 / 最小 0.600；≥0.80 23/35；≥0.50 35/35** | `\|claim∩evid\| / \|claim\|` |
| 内容词被证据覆盖（全词元，不删停用词） | 均值 0.778 / 中位 0.773 / 最小 0.571；≥0.80 13/35；≥0.50 35/35 | 同上 |
| overlap 系数（去停用词） | 均值 0.825 / 中位 0.824 / 最小 0.600；≥0.80 23/35 | `\|∩\| / min(\|A\|,\|B\|)`，因 claim 几乎总短于 evidence，与 containment 几乎相等 |
| Jaccard（去停用词，**仅作参照**） | 均值 0.606 / 中位 0.600 / 最小 0.400；≥0.80 2/35；≥0.50 29/35 | `\|∩\| / \|∪\|`；claim 更短会系统性压低该值，**不适合**衡量"改写被原句许可" |
| claim 字符数 min/中位/max | 76 / **130** / 203 | 离线统计 |
| evidence 字符数 min/中位/max | 97 / **159** / 232 | 离线统计 |
| claim 数字在 evidence 中命中 | **87/89**（34/35 全命中） | 正则 `\d+(.\d+)?%?`；缺的 2 个是 `004:08` 的 `25`、`50`，被 PDF 伪影 `2525`/`5050` 吃掉（展示层清洗后 89/89） |

**所以"claim 与 evidence 逐字相同"这条捷径假设可以排除**（0/35）；真正的机制是**高度同源的改写**：claim 比 evidence 更短（中位少 29 字符 ≈ 5 词），删掉的往往正是限定语。

### 3.3 两条 partial 的信息在不在输入里

| claim | 决定性信息 | 在 evidence 句内？ | 在 excerpt 内？ |
|---|---|---|---|
| `005:01` | 24.75 dB 跌幅绑定 "reducing the number of diffusion steps" 设定 | **否**（在前一句） | **是**（excerpt 起点即该句） |
| `004:03` | 脚注 "Note that the quantitative results reported in [100] are incorrect" | **否**（在句后） | **是**（实测 excerpt 含该串，长度 590） |

**结论：模型不缺信息，缺的是"去用 excerpt"的强制步骤。**

---

## 4. 系统性偏置

### 4.1 构造性偏置（强）

1. **单证据自引**：只给被引那一条，无备选、无反证；模型无法"换个证据试试"。
2. **合成血缘**：claim 由该证据句生成，claim 的内容词有 0.82 被证据句覆盖（去停用词口径）；任务退化为"改写是否被原句许可"。
3. **长度差方向固定**：claim 中位比 evidence 短 29 字符——删的通常就是限定/范围，而 prompt 只说"drops a key qualifier"算 partial，**没有要求主动去找被删的部分**。
4. **excerpt 默认被视为背景**：prompt 里 excerpt 是 "the complete source chunk containing the evidence"，但没有任何一句要求"检查 excerpt 里的脚注/前文是否改变结论"。

### 4.2 语言层面的偏置（中）

- **标签枚举顺序**：system prompt 的四标签列表与 schema 里 `supported` 都在**第一位**（`:52-59`、`:68`）。这是弱顺序效应，不是决定性的。
- **reason 是复述而非比对**：A 的 35 条 reason 全部以 "Evidence" 开头（29 条 "states"、2 条 "gives"、1 条 "lists"、3 条其它动词），中位 87 字符。以 `005:01` 为例——
  - A：`Evidence states slightly degraded performance with PSNR dropping to 24.75 dB.`（**纯复述**，没提限定）
  - B：`Evidence ties the 24.75 dB PSNR drop to reducing diffusion steps; claim drops that qualifier.`（**做了比对**）

  这说明差别不在"看了没看"，而在"有没有把比对写出来"。

### 4.3 没有的偏置（要写清楚，避免误判）

- **无默认值**：非法标签直接报错，不存在 fallback 到 supported。
- **无"不确定就判 supported"话术**：prompt 反而写了 strict、不因引用存在或通顺而支持、逐字相同也不算自动 supported（`:61-65`）。
- **无 few-shot**：不存在示例诱导。
- **不是谄媚**：对 35 条跨源错误证据，A、B 均 **35/35 unsupported**；A 的 reason 还能指出"这是作者单位/标题摘要，没有声称的数字"。

### 4.4 "A 是否几乎必然判 supported"——回答

**部分成立，但不是逐字机制。**

- 逐字机制被数据否证（0/35 逐字相同）。
- 高同源 + 单证据 + 无 excerpt 检查，使 **34–35/35 落在 supported 成为大概率事件**；A 恰好是那条"全落"的采样。
- 但同一配置下 B 能判出 1 条 partial，说明这不是"必然"，而是"宽松采样 + 无强制比对"。
- 更强的证据：A 对用户 33/35 一致、对 subagent 34/35、对 independent 34/35——它**逐条跟随证据句**，只是不接受"句外信息改变结论"。

### 4.5 κ 为什么会是 0

| 参照 | 一致率 | κ | PABAK |
|---|---:|---:|---:|
| A vs 用户 33/2 | 33/35 = 0.9429 | **0.0000** | 0.8857 |
| B vs 用户 33/2 | 34/35 = 0.9714 | **0.6535** | 0.9429 |
| A vs B | 34/35 = 0.9714 | **0.0000** | 0.9429 |

A 的 `p_o = p_e = 33/35`（它全判 supported，参照也几乎全 supported），κ = 0 是数学结果，不是"判得差"：**一致率 94.3% 却 κ=0** 正是 prevalence 极端（supported 占 94.3%）的典型形态。B 因为多抓到 1 条 partial，`p_e` 降到 0.9176，κ 才有 0.6535。κ 对 2 条少数类极度敏感：**错 1 条，κ 就大幅摆动**。

---

## 5. 修复候选

### 5.1 修复登记表

| 编号 | 修复 | 预期效果 | 风险 | 需 API 重跑 | 成本量级（估算） |
|---|---|---|---|---|---|
| **F1** | V1 prompt：三分类判据 + 实体/数值/限定/比较对象四要素先比对 | 让"丢限定"变成可命中的 mismatch；两条 partial 有望被识别 | 要素清单可能过粗；few-shot 泄漏需控制 | 是（≥1 轮 35 条） | input ≈9.4k、output ≈4.6–5.3k tokens/轮 |
| **F2** | V2 prompt：要素抽取 → 对齐 → R1–R7 显式规则 | 判定路径可审计、可离线复核 | 输出更长、解析面更大 | 是 | input ≈9.5k、output ≈6.0–6.7k tokens/轮 |
| **F3** | 证据呈现：并列排版 + "唯一被引证据"声明 + 脚注属于证据 + 中性 task 上下文 | 降低"主题词即支持"；让脚注可被读到 | task 上下文若带同报告其他内容会锚定 | 随 F1/F2 | input 增量 <5% |
| **F4** | A/B 改严格/宽松双角色，门禁取 min(κ) | 区分保守/宽松口径，交集抑制假 supported | A/B 一致率按设计下降；需参照校准 | 是（双角色各 1 轮） | ≈30–34k tokens/轮 |
| **F5** | 后处理：不设逐字捷径；unresolved 不落 supported；对照对判 supported 即整批失败 | 防止解析吞掉 partial/unsupported | 过严会增加复核量 | 离线实现，随下轮验证 | 0 API |
| **F6** | few-shot 留出/分离 + 泄漏审计 | 避免示例行抬高 κ | 留出后少数类更少 | 否 | 0 API |
| **F7** | 离线 harness：特征独立性、渲染、解析 fallback、κ 复算、哈希完整性 | 0 API 先排除脚本/包/解析问题 | 不能替代模型质量判定 | 否 | 0 API |
| **F8** | 补 ≥10 条分布内 unsupported 样本 | 让 unsupported 召回可测量 | 标注周期长 | 样本就绪后再跑 | 标注成本为主 |

建议顺序：**F6/F7（0 API）→ F1+F3 的 10 条 smoke → 35 条全量 → F8 扩样 → 再谈脱离 SCREENING_ONLY**。

### 5.2 V1（最小改动，完整可粘贴）

**System**

```text
You are a strict citation-support judge for synthesized research reports.

You judge one report claim against ONLY the single cited evidence supplied for that claim. Do not use outside knowledge, do not look up the source elsewhere, do not reward a citation merely because it exists, and do not assume the claim is true because it sounds plausible.

## Four claim elements to compare
Before labeling, decompose the claim into these four elements and compare each one against the evidence:
1. Entity: the method, model, dataset, object, or population the claim is about.
2. Quantity: every number, metric, unit, percentage, dB/FPS/parameter/FLOP value, and its direction.
3. Qualifier: every condition, setting, scope, restriction, ablation, stage, or caveat that bounds the claim (e.g. a specific diffusion-step setting, a noise level, an appendix table).
4. Comparison object: the baseline, competing method, or counterpart the claim compares against.

## Label criteria (three primary classes + one escape)
- supported: ALL four elements match the evidence as written. The evidence directly entails the claim, including every stated value, condition, and comparison baseline.
- partial: the evidence supports the core statement, but at least one element is not covered, is weakened, is dropped, or has a scope mismatch: e.g. a key qualifier/setting is missing from the claim, one cited quantitative comparison is invalidated by a footnote or caveat in the passage, or the claim generalizes beyond what the evidence states.
- unsupported: the entity does not match, the evidence is about a different object/setting, the numbers or direction contradict the evidence, or the evidence provides none of the facts the claim asserts.
- unclear: use ONLY when the supplied evidence itself is truncated, garbled, or ambiguous and cannot be read; never use unclear to avoid a difficult support call.

## Procedure (mandatory order)
1. Read the claim; list its four elements.
2. Read the cited evidence sentence and its excerpt; list the corresponding evidence elements.
3. Compare element by element. Do not decide the label before this comparison is done.
4. Apply the label criteria above. A near-verbatim sentence is NOT automatically supported: check the dropped qualifier and any footnote inside the excerpt.

## Few-shot examples

### Example 1 (partial: qualifier dropped)
Claim: "Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB."
Evidence source title: "UniUIR: Considering Underwater Image Restoration as An All-in-One Learner"
Evidence sentence: "However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
Evidence excerpt: "...Conversely, reducing the number of diffusion steps can drastically reduce the inference time. However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. Interestingly, the DAM V2→Depth-Pro [69] setting offers a balance between performance and efficiency..."
Element check: Entity match (UniUIR / the approach); Quantity match (24.75 dB PSNR drop); Qualifier MISMATCH — the 24.75 dB drop is bound to the setting of reducing diffusion steps, which the claim omits; Comparison object match (implicit vs baseline).
Label: partial
Reason: "PSNR 24.75 dB drop is tied to the reduced-diffusion-steps setting; the claim drops that qualifier."

### Example 2 (unsupported: different object/source)
Claim: "Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline."
Evidence source title: "SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration"
Evidence sentence: "IEEE TRANSACTIONS ON CIRCUITS AND SYSTEMS FOR VIDEO TECHNOLOGY 1 SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration Xiangpeng Tian, Mingyang Li, Fajing Liu, Xiaofeng Wang, Xiaohai He, Chao Ren, Member, IEEE Abstract—All-in-one image restoration aims to recover high-quality images from multiple degradation types using a single unified model."
Evidence excerpt: "...Recent methods improve unified restoration with hybrid attention, prompt learning, or routing mechanisms, but generally focus on enhancing degradation adaptivity while employing similar feature modeling strategies across network stages..."
Element check: Entity MISMATCH — the cited passage describes SASFormer, not AnyIR; Quantity MISSING — no 84% parameter or 80% FLOP cut appears; Comparison object MISSING.
Label: unsupported
Reason: "Cited passage is about a different method (SASFormer) and contains none of the claimed 84%/80% figures."
```

**User**

```text
Judge the following items. For each item, compare the four claim elements (entity, quantity, qualifier, comparison object) against the cited evidence before choosing the label.

{{items}}
```

**输出 schema**（仅 JSON，顺序与输入一致）

```json
{"labels": [{"claim_id": "<exact id>", "label": "supported|partial|unsupported|unclear", "entity": "match|mismatch|missing", "quantity": "match|mismatch|missing", "qualifier": "match|mismatch|missing", "comparison": "match|mismatch|missing", "reason": "<=120 chars"}]}
```

**可选第三个 few-shot**（脚注使量化对比失效，真实条目 `004:03`）

```text
### Example 3 (partial: footnote invalidates a quantitative comparison)
Claim: "MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek."
Evidence source title: "Learning Enriched Features for Real Image Restoration and Enhancement"
Evidence sentence: "Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset."
Evidence excerpt: "...It can be seen that our MIRNet achieves significant improvements over previous approaches. Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset. 5 Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors [link]."
Element check: Entity match; Quantity match for KinD 3.27 dB, but the DeepUPE5 0.69 dB comparison is invalidated by the printed footnote; Qualifier/caveat MISMATCH.
Label: partial
Reason: "Footnote states the [100] DeepUPE5 quantitative results are incorrect; the 0.69 dB gap is not a clean supported comparison."
```

### 5.3 V2（结构化，完整可粘贴）

**System**

```text
You are a strict citation-support judge for synthesized research reports. You work in three ordered stages: extract elements, align elements, then map to a label using the explicit rules below.

You judge one report claim against ONLY the single cited evidence supplied for that claim. Do not use outside knowledge, do not look up the source elsewhere, do not reward a citation merely because it exists, and do not assume the claim is true because it sounds plausible.

## Stage 1: Extract claim elements
Decompose the claim into:
- entity: method/model/dataset/object/population.
- quantity: each number, metric, unit, and direction (higher/lower/gain/drop).
- qualifier: each condition, setting, scope, restriction, ablation, stage, or caveat bounding the claim.
- comparison: the baseline or competing method the claim compares against.
Record "none stated" when an element is absent from the claim.

## Stage 2: Extract evidence elements
From the cited evidence sentence and excerpt, record the same four element types. Include any footnote, caveat, or correction printed inside the excerpt that qualifies a reported number.

## Stage 3: Per-element alignment
For each element, mark:
- match: evidence states the same entity/value/condition/baseline.
- mismatch: evidence states a different entity, value, direction, condition, or baseline.
- missing: the element is asserted in the claim but absent from the evidence.
- n/a: the element was not stated in the claim.

## Explicit mapping rules (apply in this order)
R1. If entity is mismatch → unsupported.
R2. If quantity is mismatch (different number, unit, or direction) → unsupported.
R3. If comparison is mismatch (different baseline) → unsupported.
R4. If entity/quantity/comparison are match or n/a, but qualifier is mismatch or missing, OR a quoted quantitative comparison is invalidated by a footnote/caveat in the excerpt → partial.
R5. If every asserted element is match → supported.
R6. If the excerpt itself is truncated/garbled/unreadable so alignment cannot be performed → unclear.
R7. Never upgrade a partial or unsupported to supported based on fluency, shared topic words, or citation existence. A near-verbatim claim still passes R1–R5; check dropped qualifiers and excerpt footnotes.

## Few-shot examples

### Example A (partial: qualifier missing; R4)
Claim: "Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB."
Evidence source title: "UniUIR: Considering Underwater Image Restoration as An All-in-One Learner"
Evidence sentence: "However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
Evidence excerpt: "...Conversely, reducing the number of diffusion steps can drastically reduce the inference time. However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. Interestingly, the DAM V2→Depth-Pro [69] setting offers a balance..."
Claim elements: entity=the approach (UniUIR); quantity=PSNR 24.75 dB drop; qualifier=reducing diffusion steps (present in evidence, omitted in claim); comparison=none stated.
Evidence elements: entity=UniUIR; quantity=24.75 dB drop; qualifier=reduced number of diffusion steps; comparison=baseline implied.
Alignment: entity=match; quantity=match; qualifier=missing (claim omits the evidence setting); comparison=n/a.
Rule hit: R4. Label: partial.
Reason: "24.75 dB drop is bound to the reduced-diffusion-steps setting; claim drops the qualifier."

### Example B (unsupported: entity mismatch; R1)
Claim: "Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline."
Evidence source title: "SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration"
Evidence sentence: "IEEE TRANSACTIONS ON CIRCUITS AND SYSTEMS FOR VIDEO TECHNOLOGY 1 SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration Xiangpeng Tian, Mingyang Li, Fajing Liu, Xiaofeng Wang, Xiaohai He, Chao Ren, Member, IEEE Abstract—All-in-one image restoration aims to recover high-quality images from multiple degradation types using a single unified model."
Alignment: entity=mismatch (SASFormer vs AnyIR); quantity=missing (no 84%/80% figures); comparison=missing.
Rule hit: R1 (also quantity missing). Label: unsupported.
Reason: "Passage describes a different method and contains none of the claimed parameter/FLOP reductions."
```

**User**

```text
Judge the following items. Follow Stage 1 → Stage 2 → Stage 3 and the mapping rules in the system instructions.

{{items}}
```

**输出 schema**

```json
{"labels": [{"claim_id": "<exact id>", "label": "supported|partial|unsupported|unclear", "claim_elements": {"entity": "...", "quantity": "...", "qualifier": "...", "comparison": "..."}, "evidence_elements": {"entity": "...", "quantity": "...", "qualifier": "...", "comparison": "..."}, "alignment": {"entity": "match|mismatch|missing|n/a", "quantity": "match|mismatch|missing|n/a", "qualifier": "match|mismatch|missing|n/a", "comparison": "match|mismatch|missing|n/a"}, "rule": "R1|R2|R3|R4|R5|R6", "reason": "<=120 chars"}]}
```

### 5.4 三个 few-shot 的真实性与泄漏

- 全部取自冻结 packet：`005:01`、`004:03`（partial）、`contrast_pairs.json` 第 1 对（unsupported，claim `001:01` 配 wrong evidence）。未编造。
- **会泄漏**：`005:01`、`004:03` 本身就在 35 条待判条目内，把 gold 写进 few-shot 等于给答案。
- 缓解（推荐顺序）：① **留出法**——被打分的行不得出现在 few-shot，两条 partial 用无示例 prompt 单独判；② 开发/冻结分离——few-shot 只用于 smoke；③ 泄漏审计——列出 few-shot 里的 scored id，分"含/不含"两个 κ 口径。

### 5.5 证据呈现改造（排版草案）

```text
[Item {{claim_id}}]
Task context: {{task_id}} (neutral context only; do not infer the answer from the task id)

Claim (as printed in the synthesized report):
{{claim_text}}

Cited evidence — this is the single evidence the report citation points to.
This item contains no other candidate evidence and no other passage from the source paper:
- Source title: {{source_title}}
- Section: {{section}}
- Evidence sentence: {{evidence_text}}
- Local excerpt around the evidence sentence (ends truncated with "..."; footnotes printed inside the excerpt are part of the evidence):
{{source_excerpt}}
```

要点：claim/evidence 上下堆叠而非 JSON 兄弟字段；显式声明"唯一被引 + 不含其他候选"；脚注属于证据；task_id 只作中性上下文（**不得**附带同报告其他 findings，否则会互相锚定）；judge 输入**保持原始文本**，不经过 `display_clean`（否则改变基线）。

### 5.6 后处理规则（建议集）

1. 严格 JSON；429/5xx/非 JSON 重试一次；仍失败标 `unresolved`，**禁止默认 supported**，并计入失败判据。
2. 标签精确四选一，不做近义词模糊映射；非法值进复核队列。
3. id 缺失/重复/多余 → 整批失败，不部分落盘（沿用现状）。
4. 非 supported 必须有非空 reason 指出具体差距；为空则复核。
5. 对照门禁：任何对照对判 supported → 该批失败重跑，不得摊入支持率。
6. **不设逐字捷径**（现状没有，也不要加）：`005:01` 近乎逐字但丢限定，加了捷径会直接盖章。
7. 审计留痕：V2 的要素块与规则 id（R1–R6）逐行落盘。

---

## 6. 最小实验设计

### 6.1 0 API 能验证什么（全部离线）

| 编号 | 假设 | 检验 | 产出 |
|---|---|---|---|
| H1 | A 的标签与输入内容无关 | 逐条算 claim/evidence 词元 Jaccard、数字/单位重叠、限定词数、excerpt 长度、标题匹配；A 全 supported 时标签侧退化，改核 reason 与内容一致性 | 特征–标签关联表 + 退化说明 |
| H2 | 新 prompt 可正确渲染 | 拼装 system+user+schema，检查占位符替换、schema 合法、token 预算 | 渲染校验报告 |
| H3 | 解析 fallback 不会吞 partial | 喂坏输出（缺行/重复 id/非法标签/非 JSON），断言浮出为 unresolved | 解析器测试 |
| H4 | 包确定性 | 哈希冻结、A/B 输入逐字节相同、excerpt 含证据句、35 id 唯一 | 完整性核对 |
| H5 | κ 可复算 | 对用户标签重算，复现 0.0000 / 0.6535 | 复算对照表 |
| H6 | 泄漏审计 | 列出 few-shot 里的 scored id | 泄漏清单 |

**0 API 的硬边界**：能证伪"代码默认值/解析吞标签/包被改"，**不能**证明新 prompt 能判出 partial——那需要模型真的跑一次。

### 6.2 一次批量（35 calls）

**成功判据**（建议）

1. 对用户 33/2 标签的 **κ ≥ 0.60**（四标签，仓库公式，见 6.3）；
2. `005:01`、`004:03` **均不得**判 supported；
3. 对照实验拒绝率维持 35/35（若重跑）；
4. 无 unresolved。

**失败判据**：κ < 0.60；或两条关键行任一 supported；或对照对出现 supported；或存在 unresolved。

**参照局限**：35 条中只有 4 条经人工复核，其余继承自模型/subagent 标签；本批只作 go/no-go，不构成人类校准结论。

### 6.3 κ 口径与统计

- 公式：四标签，`p_o = 一致/n`，`p_e = Σ L_x R_x / n²`，`κ = (p_o − p_e)/(1 − p_e)`；`p_e ≥ 1` 走退化分支。
- **bootstrap**：按 claim_id 重抽 1000 次给区间；n=35 且支持率 94.3% 时，区间半宽容易超过 ±0.30，点估计 ≥0.60 不代表稳定过线。
- **样本量**：要声称"κ 显著 >0"，需 CI 下界 >0；当前只有 2 条 partial、0 条 unsupported，`unsupported` 类召回**根本不可测**。
- 补样建议：每类少数类 ≥10–20 条；若 unsupported 占 10–20%，需要 n≈50–200。**在那之前维持 `SCREENING_ONLY`。**

### 6.4 最小调用次数

| 方案 | 构成 | 能检出 | 不能检出 |
|---|---|---|---|
| **10 条 smoke** | 2 条 partial（`005:01`、`004:03`）+ ≥3 条 supported + 1 条对照 | schema 崩溃、塌缩到单类、关键行回归 | κ 估计、unsupported 区分、窄 CI |
| **35 条全量** | 全部 + 可选 35 对照 | 对参照的 κ 门禁、逐任务分布 | 仍无 unsupported 证据（gold=0） |

建议：先 10 条 smoke 跑通，再 35 条全量；对照可后置（基线已 35/35 拒绝）。

### 6.5 Token 预估（估算，依据字符数/4 + 基线真实 usage 反推）

- 基线实测：35 条 prompt 9,606 tokens（摊销 274.5/条）；固定 intercept ≈1,016、边际 ≈216.4/条；completion 按组合计为 A 132.1 / 140.8、B 81.3 / 110.5 tokens 每条目（两组合并均值 A 135.8、B 93.8）。
- 草稿字符：V1 system ≈4,737 字符（≈1,184 tokens）；V2 ≈4,989（≈1,247）；旧 system 1,329（≈332）；包装层 ≈684 tokens。

| 口径 | V1 | V2 |
|---|---:|---:|
| 固定 prompt | ≈1,868 | ≈1,931 |
| 条目 prompt（35×216.4） | ≈7,574 | ≈7,574 |
| **input/批** | **≈9.4k** | **≈9.5k** |
| output/批 | ≈4.6–5.3k | ≈6.0–6.7k |
| **单批评判者总量** | **≈14–15k** | **≈16–17k** |
| 双评判者 | ≈28–30k | ≈31–34k |

10 条 smoke：input ≈3.1k，output ≈1.3–1.9k。注：chars/4 近似，偏差可能 ±20%。

---

## 7. 证据清单（含缺口）

### 7.1 已取证

| 证据 | 值 |
|---|---|
| `judge_A.json` == `judge_B.json` 字节 | True，sha256 `09d361a3d26fa2f5e2bf059a6a324d7590cbfab93db2d0991be82e2951d0f86a` |
| `judge_A_labels.json` 分布 | 35 supported |
| `judge_B_labels.json` 分布 | 34 supported + 1 partial（`005:01`） |
| `contrast_A_labels.json` / `contrast_B_labels.json` | 各 35/35 unsupported |
| 调用记账 | A：2 组（20+15），prompt 5,344+4,262，completion 2,641+2,112；B：prompt 同，completion 1,626+1,657；`model_returned=deepseek-flash` |
| 用户真人标签 | `p3c/labels_user.json`：33 supported / 2 partial（`005:01`、`004:03`），`annotator_kind="human"` |
| 对用户 κ | A 0.0（一致率 0.9429、PABAK 0.8857）；B 0.6535（0.9714、0.9429）；`p3c/user_score/annotation_score.json` |
| A vs B | 一致率 0.9714、κ 0.0、PABAK 0.9429 |
| A/B 与 subagent/independent | A vs subagent 34/35（差 `004:03`）；A vs independent 34/35（差 `005:01`）；**B vs independent 35/35 全同** |
| claim/evidence 重合 | 逐字 0/35；内容词覆盖 0.823 均值（去停用词）、0.778（全词元）；≥0.80 为 23/35；≥0.50 为 35/35；Jaccard 0.606（仅参照） |
| 数字命中 | 原始 87/89；展示清洗后 89/89 |
| evidence 短于 120 字符 | 8/35（`001:04, 002:01, 002:02, 002:06, 004:02, 004:06, 005:01, 005:02`）；最短 97 = `005:01` |
| `004:03` excerpt 含更正脚注 | True（"Note that the quantitative results reported in [100] are incorrect"，excerpt 590 字符） |
| A 的 reason 形态 | 35/35 以 "Evidence" 开头（states 29 / gives 2 / lists 1 / 其他 3），中位 87 字符 |

### 7.2 未取证（明确写明，不推断）

- **原始响应正文：未落盘**。`_call_model` 只保留 labels/reasons/usage（`:186-191`），content 与完整 body 不写盘；仓库内无 raw/dump/response 目录。
- **wall-clock 耗时：未记录**（calls 结构无 elapsed）。
- **USD 成本：未记录**（无价目表）。
- **实际命令行：未落盘**（handoff 文档只记离线重建/重算命令）；`--group-size 20` 由 calls 的 `n=20/15` 反推，CLI 默认 40。
- **A/B 采样差异的服务端原因：本地无法判定**——只能确认"同配置、非结果一致"，不能断言具体机制。
- **A 的 reason 是否事后合理化**：无法判定；只能观察到它 35/35 为复述式。

### 7.3 复现方式（只读，0 API）

```powershell
$env:PYTHONPATH="D:\ResearchOS\src"
# 分布与一致
D:\Anaconda\envs\reOS\python.exe -c "import json,collections; a=json.load(open(r'D:\ResearchOS\docs\evaluation\report-support-full\judge_A_labels.json',encoding='utf-8')); print(collections.Counter(a['labels'].values()))"
# A/B 包同一性
D:\Anaconda\envs\reOS\python.exe -c "import hashlib; p=r'D:\ResearchOS\docs\evaluation\report-support-full\'; print(hashlib.sha256(open(p+'judge_A.json','rb').read()).hexdigest()==hashlib.sha256(open(p+'judge_B.json','rb').read()).hexdigest())"
```

---

## 8. 结论摘要（可直接验收）

**A 为什么全 supported**：不是代码默认值（非法标签直接报错、无 fallback），也不是"无脑谄媚"（跨源错误证据 35/35 被拒）。它是**单次采样**在一次**结构性偏宽**的判定任务里落在了最宽松的一侧：packet 只给被引那一条证据、claim 是它的改写（claim 内容词 0.82 被证据覆盖）、判定只到句子层而不核 excerpt；A 的 35 条 reason 全部是 "Evidence states …" 式复述，没有一次要素比对。

**最可能的 2–3 个原因**：

1. **同源改写 + 单证据**：claim 的内容词 0.82 被 evidence 覆盖、claim 比 evidence 短 29 字符（130 vs 159 字符中位），任务接近"改写是否被原句许可"，结构性偏 supported。
2. **句级判定、跳过 excerpt**：两条 partial 的决定信息都在 excerpt（`005:01` 的限定在前一句、`004:03` 的更正脚注在句后且确实存在），A 一次都没用；B 只偶然用上一次。
3. **单次采样不稳**：同 prompt/同模型/同温度/同输入，A 35/0、B 34/1，说明当前配置没有稳定区分能力，"A 全 supported"是采样结果而非能力定位。

**最小修复实验**：V1（四要素比对 + 强制先比对后下结论 + excerpt 脚注属于证据 + 两条真实 partial few-shot）→ 10 条 smoke（2 partial + ≥3 supported + 1 对照）→ 35 条全量，判据 **κ ≥ 0.60 且两条关键行不得 supported**；few-shot 需留出这两条或分口径审计；同步做 F7 离线 harness（0 API）。预计单轮 input ≈9.4k、output ≈4.6–5.3k tokens，双跑 ≈28–30k。

**一句话给 MainAgent**：A 的 35/35 是"能拒绝错论文、但看不出同句里少了限定"的模型输出，根因是单证据改写任务 + 句级判定 + 单次采样；当前 κ=0 是极端 prevalence 下的必然形态（一致率 94.3% 却一次没落到少数类），修 prompt 并强制要素比对后需重跑 35 条，κ≥0.60 才算过线。

---

## 附录 A：重合度口径与复算（对应 §3.2）

**词元化**（全部小写后）：正则 `[a-z0-9]+(?:\.[0-9]+)?%?` 取串，丢弃长度 ≤1 的串。

**停用词表**（46 词，去停用词口径使用）：

```text
a an the of to and or in on for with by from as at is are was were be been being
that this these those its their it we our they he she his her which who whom whose
than then also such can could may might should would will not no but if while when
where how what all any both each more most other some very into over under about
across using used use based via per between within without
```

**三个度量**（A = claim 词元集，B = evidence 词元集）：

| 度量 | 公式 | 含义 |
|---|---|---|
| containment | `|A∩B| / |A|` | claim 的内容有多少被证据覆盖（**主口径**） |
| overlap | `|A∩B| / min(|A|,|B|)` | 两集合较短一侧的覆盖；因 claim 几乎总更短，与 containment 近似相等 |
| Jaccard | `|A∩B| / |A∪B|` | 对称相似度；claim 短于 evidence 时会系统性偏低，**不用于结论** |

**实测（n=35，evidence_text）**

| 度量 | 均值 | 中位 | 最小 | 最大 | ≥0.80 | ≥0.50 |
|---|---:|---:|---:|---:|---:|---:|
| containment（去停用词） | 0.823 | 0.824 | 0.600 | 0.944 | 23/35 | 35/35 |
| overlap（去停用词） | 0.825 | 0.824 | 0.600 | 1.000 | 23/35 | 35/35 |
| Jaccard（去停用词） | 0.606 | 0.600 | 0.400 | 0.944 | 2/35 | 29/35 |
| containment（全词元） | 0.778 | 0.773 | 0.571 | 0.960 | 13/35 | 35/35 |
| overlap（全词元） | 0.779 | 0.773 | 0.571 | 0.960 | 13/35 | 35/35 |
| Jaccard（全词元） | 0.538 | 0.526 | 0.350 | 0.923 | 1/35 | 24/35 |

**解释与边界**：

- 报告采用 **containment（去停用词）** 作为"同源改写程度"的主口径：0.823 表示 claim 的内容词约八成能在被引句中直接找到。
- Jaccard 明显更低（0.606），是因为 claim 平均更短（词元中位 14 vs 17），并非"两段无关"。
- `005:01` 的 containment 为 **0.600，是 35 条中最低**；方向与"它丢了限定条件、改写幅度最大"一致，但 containment 只反映词面覆盖，**不能单独当作缺限定的证据**——真正的证据是 excerpt 前一句的设定语。
- 任何口径下"逐字相同"都是 0/35，因此不存在"逐字捷径"。

**复算命令**（只读，0 API）：

```powershell
& "D:\Anaconda\envs\reOS\python.exe" -c @"
import json,re,statistics
p=json.load(open(r'D:\ResearchOS\docs\evaluation\report-support-full\judge_A.json',encoding='utf-8'))
STOP=set('a an the of to and or in on for with by from as at is are was were be been being that this these those its their it we our they he she his her which who whom whose than then also such can could may might should would will not no but if while when where how what all any both each more most other some very into over under about across using used use based via per between within without'.split())
def t(s): return {x for x in re.findall(r'[a-z0-9]+(?:\.[0-9]+)?%?', s.lower()) if len(x)>1 and x not in STOP}
v=[]
for c in p['claims']:
    A,B=t(c['claim_text']),t(c['evidence_text'])
    v.append(len(A&B)/len(A))
print('mean=%.3f median=%.3f min=%.3f ge0.80=%d/35 ge0.50=%d/35' % (statistics.mean(v), statistics.median(v), min(v), sum(x>=0.8 for x in v), sum(x>=0.5 for x in v)))
"@
```

**口径变更记录**：本报告初版曾把该值写成"集合交并比 0.840 / ≥0.80 25/35"，验证方按 Jaccard 复算无法复现（Jaccard 实为 0.606）。已更正：主口径改为 containment 并披露停用词表；原 0.840 系另一套停用词表下的 overlap 值（已弃用，正文不再引用）。
