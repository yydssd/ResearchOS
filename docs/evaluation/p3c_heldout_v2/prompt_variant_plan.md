# P3c Held-out v2 — Prompt 变体计划（预案，不执行）

> **状态：0 API 预案。本文件只规划“如果人工裁成某一口径，prompt 需要动哪里”，当前不改任何 prompt、不跑 judge、不动 gate、不覆盖 `probe/` 既有产物。**
>
> **前置顺序：先等 8 条人工标签回来（见 `adjudication_sheet.md` / `adjudication_key.json`），再谈改 prompt；任何 prompt 改动都需要用户单独授权后才执行。在此之前不得据本计划提前改规则。**

## 1. 待裁口径与对应条目

| 待裁问题 | 涉及条目 | 两种取向 |
|---|---|---|
| Q1. claim 范围宽于 evidence（benchmark 数量不符 / 数据集名单多出或少掉） | `ho2:aioir_010:11`（six benchmarks / 具名方法 vs thirteen datasets）；`ho2:aioir_010:25`（SID、SDSD、LOL-v2-synthetic vs SID、SDSD） | scope=supported（S 侧）或 scope=partial（P 侧） |
| Q2. verbatim 逐字句但比较对象（baseline / 对照方法）未在引句点名，只出现在相邻句 | `ho2:aioir_010:08`（40% / 59% Params、FLOPS；baseline SNR-Net 在前一句） | comparison object=supported（V2 侧）或 comparison object=partial（V3 侧） |

四个变体即两组取向的组合：

| 变体 | Q1 scope | Q2 comparison object |
|---|---|---|
| **S/V2** | supported | supported |
| **S/V3** | supported | partial |
| **P/V2** | partial | supported |
| **P/V3** | partial | partial |

其余 5 条 hard-case（`009:04`、`006:02`、`006:08`、`007:24`、`006:04`）暂按当前 `supported` 保留，**待用户复核后更新**；本计划不为它们预设规则改动。

## 2. 现有 prompt profile 结构与位置线索

规则文本集中在 `scripts/run_citation_judge_api.py`。以下按段落结构描述，**行号需在该文件内按标题定位，不在此臆造**；`PROMPT_PROFILES` 注册表在文件后部。

- **`STRICT_A_BODY`（strict 基底）**
  - “Three labels (boundaries)” 段：`supported` / `partial` / `unsupported` / `unclear` 定义；`partial` 边界含“claim extends the scope beyond what the evidence states”。
  - “Four elements to compare” 段：entity / quantity / qualifier / comparison 四元素与 match / mismatch / missing / n/a 取值。
  - “Mandatory checks” 段：near-verbatim 不自动 supported、相邻 `source_excerpt` 需通读、claim 断言而 evidence 未述的条件记 `qualifier=missing -> partial`、脚注/纠正使比较失效记 partial。
  - “Output” 段：JSON 形状与 reason 格式（`entity=..; quantity=..; qualifier=..; comparison=..; -> <label>`）。
- **`_STRICT_V2_AMENDMENT`（V2 口径附加段，拼入 `STRICT_A_V2_BODY`）**
  - “Neighbouring sentences belong to the evidence”：相邻句可承载 setting / dataset / stage / scope。
  - “Normalise typography”：PDF 断词归一化。
  - “Background vs load-bearing” 与 reader test：共享表/节/benchmark 名为 background；改变测量点的 operating point 为 load-bearing。
  - 段末声明：footnote 规则、near-verbatim 规则、label 边界不变。
- **`_STRICT_V3_AMENDMENT`（V3 附加段，追加在 V2 之后构成 `STRICT_A_V3_PROMPT`）**
  - Trade-off / cost frame 条款；anaphoric reference 条款；load-bearing operating condition 条款；“Do not over-flag missing settings” 条款。
  - “Repeated or contained sentence” 条款：重复/包含句保留自身框架时，entity、quantity、comparison 匹配即 supported，覆盖 V2 的 near-verbatim 自动降级。
- **`_B_FOOTNOTE_AMENDMENT`（B / baseline 侧附加段）**：脚注与纠正检查；普通定义/数据集/表布局注释不算 correction。
- **示例段 `_STRICT_EX1 / _STRICT_EX2 / _STRICT_EX3`**：qualifier dropped、footnote invalidates comparison、unsupported 三个样例。
- **`PROMPT_PROFILES` 注册表**：`baseline` / `strict-a-v2` / `strict-a-v3` 等 key 与文本的映射；新口径建议**新增 profile key**，不要覆写现有冻结文本（`probe/` 既有输出对应旧 hash，需可回溯）。

已确认事实（改规则时不得违背）：41 条 footnote 是普通引用标记，**不是** correction / erroneous 脚注；脚注规则只能针对真正纠正/作废引用数字的注释，不得把普通引用当 minority 证据。

## 3. 各变体需要动的规则（预案）

### 3.1 S/V2（scope=supported；comparison object=supported）

- **目标口径**：概括性的数量 / 数据集名单差异，只要核心实体、数量方向与断言对象匹配，不压 partial；逐字句中比较对象由相邻句承载，不算 missing。
- **规则改动点**
  - scope 模板：在 `STRICT_A_BODY` 的 partial 边界或 V2 background 条款里写明——概括性 benchmark 计数 / 名单列举与 evidence 不完全一致，但未改变实体与结论方向时，记 background 差异，不判 partial。
  - comparison object：在四元素 comparison 定义或 V2 “Neighbouring sentences” 条款里写明——baseline 可由紧邻上下文定位，引句未重复点名不记 missing。
- **需核对的冲突段落**
  - `STRICT_A_BODY` partial 边界中 “extends the scope beyond what the evidence states” 是否会把概括性差异压成 partial。
  - V2 amendment 的 reader test 是否把名单 / 计数差异误判为 load-bearing。
  - V3 amendment 的 trade-off 与 repeated-sentence 段是否引入额外降级。
- **示例**：现有示例未覆盖“名单 / 计数概括差异”情形；若落地，需在示例段补一条 supported 样例。
- **备注**：该取向对应现有 `strict-a-v2` 读数口径；优先核对现有文本是否已与口径一致，而非新增条款。

### 3.2 S/V3（scope=supported；comparison object=partial）

- **目标口径**：scope 侧同 S/V2；逐字句中比较对象只在相邻句出现、引句未点名 → `comparison=missing -> partial`。
- **规则改动点**
  - scope 侧：同 3.1 的 scope 模板放宽。
  - comparison object：在 comparison 元素定义 / mandatory checks 中写明——baseline 必须由引句本身承载；仅相邻句提及而引句未点名时，记 `comparison=missing -> partial`。
- **需核对的冲突段落**
  - V2 “Neighbouring sentences belong to the evidence”：当前允许相邻句承载 comparison，与本取向冲突，需定位该条加例外或改写。
  - V3 “Repeated or contained sentence” 段：当前要求 entity、quantity、comparison 匹配即 supported，会把相邻句 baseline 算作 present，需核对其 comparison 认定部分。
  - `_STRICT_EX1` 一类样例的 comparison=n/a 表述是否需要补 comparison=missing 分支。
- **示例**：需补一条“逐字句、baseline 仅见于相邻句 → partial”的样例。

### 3.3 P/V2（scope=partial；comparison object=supported）

- **目标口径**：benchmark 数量 / 数据集名单不符 → partial；比较对象由相邻句承载不算 missing（保持 V2 现状）。
- **规则改动点**
  - scope 模板：在 partial 边界与 V2 background / load-bearing 条款中写明——claim 多出数据集、改变 benchmark 计数或替换名单，属于 load-bearing scope 扩张 → partial。
  - comparison object：保留现状，相邻句 baseline 记 present；不新增 comparison 降级条款。
- **需核对的冲突段落**
  - V2 background 条款（“共享 benchmark 名不必重复”）可能把名单 / 计数差异判成 background，需收紧其适用范围。
  - `STRICT_A_BODY` scope 条款与新收紧口径是否一致。
- **示例**：需补一条“名单 / 计数扩张 → partial”的样例；comparison 侧不加样例。

### 3.4 P/V3（scope=partial；comparison object=partial）

- **目标口径**：两侧都收紧——scope 名单 / 计数不符 → partial；comparison object 未在引句点名 → partial。
- **规则改动点**：合并 3.2 与 3.3 的 scope 收紧与 comparison object 收紧条款。
- **需核对的冲突段落**（冲突面最大，逐条核对）
  - V2 “Neighbouring sentences” 条款：相邻句承载 scope 与 comparison 的部分都需要限定。
  - V2 background / load-bearing reader test：名单 / 计数差异归入 load-bearing。
  - V3 “Repeated or contained sentence” 覆盖段：其 comparison 认定与本取向冲突，需改写或加例外。
  - 段末“label boundaries / footnote / near-verbatim 不变”声明需同步更新，避免新旧条款互相抵消。
- **示例**：同时补 scope 扩张 → partial 与 comparison=missing → partial 两类样例。

## 4. Smoke 规模与成本预案（授权后执行，当前不跑）

### 4.1 样本设计

- **靶向集 12 条（最小一轮）**：8 条已裁 hard-case + 4 条 tag 对照（scope / benchmark 计数类、verbatim comparison 类、table 残片类、qualifier 类各一，从 packet 同 tag 切片内选取）。
- **靶向集 20 条（加大一轮）**：上述 8 条 + 12 条同 tag 对照，覆盖 footnote / verbatim / qualifier / table / trade-off 切片。
- **不跑全量**：101 条原件 / 113 条全批留待 smoke 口径稳定后再评估；smoke 只验证新规则在靶向条目上的标签走向。
- 分组沿用现有 group size=12：12 条 = 1 组，20 条 = 2 组。

### 4.2 成本估算（按现有 probe 实测的每 12 条一组口径）

| 判官 / profile | 每 12 条 tokens（实测口径） | 12 条 smoke | 20 条 smoke（2 组） |
|---|---|---|---|
| A v3（strict-a-v3） | ≈ 7.7k | ≈ 7.7k | ≈ 15.4k |
| A V2（strict-a-v2） | ≈ 8.6k | ≈ 8.6k | ≈ 17.2k |
| B（baseline） | ≈ 5.2k | ≈ 5.2k | ≈ 10.4k |

- 三判官同跑一轮 12 条 smoke：合计 ≈ 21.5k tokens；20 条：合计 ≈ 43.0k tokens（按两组线性估算，不含重试与异常补跑；实际以新 `cost_summary` 为准）。
- 若某变体只改 A 侧规则，B 可不重跑；反之同理。成本表只覆盖被改动的 profile。
- token 为 prompt + completion 合计；重试、长 reason、分组失败补跑会另计。

### 4.3 执行顺序（授权后）

1. 8 条人工标签落定，确认归属哪个变体（或混合口径）。
2. 在 `PROMPT_PROFILES` 新增对应 profile key，保留现有冻结文本与 hash 可回溯。
3. 先跑 12 条靶向 smoke，对照人工标签看走向；需要时扩到 20 条。
4. smoke 读数只作规则调参参考；gate 口径与全量评估另议，本计划不预设通过 / 不通过结论。

## 5. 未决事项

- 8 条标签回来前，本计划中的变体归类、条款取舍与样例增补均为预案，不作定论。
- 若人工标签落在四个变体之外（例如某条判 `unsupported` / `unclear`），需另开口径分支，不在本计划覆盖范围内。
- 本文件不包含任何 API 调用、密钥读取或 prompt 改动；矩阵读数见 `rubric_matrix.{json,md}`。
