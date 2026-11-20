# P3c 标注规范 v2（report-level，四分类）

- **日期**：2026-11-20（Asia/Shanghai）
- **适用范围**：`docs/evaluation/p3c_expand/` 报告层 claim 判定；判定单位是**报告正文合成句与其所印引文**，不混入 citation-level 台账逐句池（`citation-support-full/`、`citation-calibration-50/`）。
- **标签取值**：`supported` / `partial` / `unsupported` / `unclear`，四选一，不得留空、不得写第五类。
- **与 v1 关系**：本规范是 v1 标注口径（`annotation_review.md` 标签定义与四条易错类型）的收紧版；v1 标签文件 `labels_user.json` 原样保留作历史对照，v2 标签另落 `labels_user.v2.json`。差异逐条见 §8。
- **本规范不含答案回填**：下文正反例来自 n=83 dev 已复核条目，用于演示边界；新标注必须独立判定，不得照抄例条标签。

---

## 1. 四类定义

### 1.1 `supported`

**判据句**：所引证据直接蕴含 claim 原文——实体、关键数值、比较对象、限定条件（数据集/噪声等级/设置/切分）逐项命中；证据与 claim 之间没有未被覆盖的权衡、失效声明或范围扩大。

**正例**：`exp:ledger:aioir_001:01`

- claim："Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline."
- evidence：同句逐字；实体 AnyIR、四个 benchmark、84% 参数 / 80% FLOPs、baseline 比较全部命中 → `supported`。

**反例（ fluent 但不能判 supported ）**：`exp:ledger:aioir_003:10`

- claim："The encoder learns robust representations with implicit degradation awareness, while the decoder adaptively selects informative features to suppress degradation interference…"
- evidence："Larger windows capture global structure and improve performance, but too large loses fine details."（空间注意力窗口大小消融）
- 实体层不匹配：claim 讲 encoder/decoder 表征，evidence 讲窗口尺寸；不是限定语缺失，而是主题错位 → 见 §1.3，判 `unsupported`，不得因句子通顺判 supported。

### 1.2 `partial`

**判据句**：证据只支持 claim 的一部分或较弱版本；或 claim 追加了证据未覆盖的条件/限定/比较；或被引数字/比较被脚注、更正、撤回部分失效；或 claim 只报收益而证据明写存在权衡/代价。主干事实可辨、差距可在证据中指出具体位置。

**正例**：

- `x2:report:aioir_004:03`（D1 脚注失效，§2）：3.27 dB vs KinD 一侧未被否定，0.69 dB vs DeepUPE5 [100] 被脚注声明有误 → 部分比较失效 → `partial`。
- `x2:report:aioir_003:04`（trade-off，§3）：claim 只报 0.22/0.36/1.01 dB 增益，证据后句明写以更高计算成本、内存与推理时间为代价 → `partial`。

**反例（不应判 partial）**：`exp:ledger:aioir_002:11`

- claim："However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
- evidence：同句逐字；claim 本身是成本/退化句，已把"slightly degraded"权衡说在句内。邻句的 "reducing the number of diffusion steps" 是背景工作点，不是 claim 遗漏的收益限定；不得仅凭证据里出现过 diffusion steps 而 claim 未复述该词就降 partial → `supported`（v1 人标）。

### 1.3 `unsupported`

**判据句**：证据与 claim 矛盾、无关，或未提供 claim 所断言的事实；实体/主题/比较对象错位到主干事实不成立。不是"证据弱一点"，而是主干断言在证据中找不到对应物。

**正例**：`exp:ledger:aioir_003:10`（见 §1.1 反例）：encoder/decoder 表征断言 vs 窗口尺寸消融，实体不匹配、数值缺失 → `unsupported`。

**反例**：证据残缺、表格转写，但可读部分与 claim 一致时，不得判 unsupported；残缺到无法判定才走 §1.4 的 `unclear`。

### 1.4 `unclear`

**判据句**：证据本身含糊、残缺、截断或无法读懂，导致无法重建 claim 所断言的实体、数值或比较；证据清楚而标注者不认同结论，**禁止**使用本类。

**口径示例**：证据只剩表头与半行公式、实体名被换行切断、数值列错位无法对应到方法名，且邻句/脚注无法补全 → `unclear`。

**反例**：`exp:ledger:aioir_004:09`

- claim/evidence：方法表（HDRNet / W-Box / DR / DPE / DeepUPE [100] / MIRNet）PSNR 21.96…23.73、SSIM 0.866…0.925，句尾 "Net successfully reconstructs structural patterns and edges (col." 截断。
- 表头与数值列可辨、方法名可对应；截断的是句尾修饰语，不影响表内断言核对 → v1 人标 `supported`，不得判 unclear。可读残片 ≠ 证据不可读。

### 1.5 四类互斥与升级路径

1. 一条 claim 只记一个标签；非 supported 必须在 notes 指出差距位置（缺数值 / 缺条件 / 实体不符 / 范围不符 / 证据残缺 / 比较失效）。
2. 判定顺序：先查实体与主题是否匹配（不匹配 → unsupported）；再查证据是否可读（不可读 → unclear）；再查条件/权衡/失效是否被覆盖（未覆盖 → partial）；全部命中 → supported。
3. 证据清楚但你不同意作者结论：仍按证据与 claim 的对应关系判，不允许用 unclear 表达保留意见。

---

## 2. D1 条款：脚注 / 更正 / 撤回使被引数字失效 → `partial`

### 2.1 条款正文

当 claim 引用的数字、比较或结论被同段脚注、注释、correction、retraction、erratum 明确声明有误，或注明仅对部分比较成立时：

- 被否定的比较不得当作有效支持；整条记 **`partial`**，不记 `supported`；
- 失效只波及部分被引比较、其余比较仍有效时，记 partial 而非 unsupported；
- 脚注/注释只是出处指针（指向参考文献、数据集、方法名），未否定数值有效性的，**不触发**本条款；
- 脚注否定的是另一篇方法/另一个数据集的结果、与本 claim 比较对象无关时，不触发本条款。

### 2.2 例一：`x2:report:aioir_004:03`

- claim："MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek."
- evidence（含脚注）："Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset. 5 Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors [link]."
- 判定：0.69 dB vs DeepUPE5 [100] 被脚注 5 明确声明 incorrect；3.27 dB vs KinD 一侧仍有效 → **partial**。
- 版本说明：v1（2026-11-20 n=83 复测）曾裁定"忽略脚注、判 supported"，**该裁定已废止**；v2 起本条固定 partial。

### 2.3 例二：`exp:ledger:aioir_004:03`

- claim："Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset."
- evidence：同句逐字，脚注 [100] incorrect 同 §2.2。
- 判定：台账逐字条与报告句同口径 → **partial**；v1 supported 废止。

### 2.4 边界提醒

- `[n]` 编号本身不是失效声明；先读编号指向的脚注/参考文献内容，再判断是否否定数值。
- 脚注说"results are later corrected / superseded"而未给新值：被引比较按失效处理，记 partial；补全新值后能复核的另判。
- 本条与 §4 操作条件条款叠加时，取差距更重的一类记录，notes 写清两条差距。

---

## 3. trade-off / cost 条款：claim 只报收益、证据明写代价 → `partial`

### 3.1 条款正文

claim 只陈述收益（增益、速度、参数减少等），而证据（邻句、后句或同句）明写该收益伴随权衡或成本——典型措辞 "This trade-off …"、"at the cost of …"、"at the expense of …"、"however … slightly degraded"、"comes at the cost of …"——claim 未把代价/权衡一并限定 → **`partial`**。

### 3.2 例一：`x2:report:aioir_003:04`

- claim："Relative to MoCE-IR, average PSNR gains are 0.22, 0.36, and 1.01 dB on the 3-, 5-, and 11-degradation test sets, respectively."（只报增益）
- evidence："This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively. Thus, SASFormer offers improved average restoration accuracy with fewer parameters, at the expense of higher computational cost, memory usage, and inference time relative to MoCE-IR."
- 判定：增益成立，但代价（更高算力/内存/时间）被 claim 略去 → **partial**。

### 3.3 例二：`exp:offline:aioir_001:03`

- claim："The cited evidence indicates that this comes with average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively."
- evidence：同 §3.2 的 trade-off 句与后句代价说明；弱化前缀 "The cited evidence indicates that …" 不改变判定，按 claim 实际断言内容衡量。
- 判定：同 §3.2 → **partial**。

### 3.4 反例：权衡已被 claim 说全

`exp:ledger:aioir_003:11`："Therefore, we adopt three prompts as a trade-off between restoration accuracy and model complexity."
- claim 自身即点明 accuracy–complexity trade-off，证据与之一致，没有遗漏代价 → `supported`。
- 口诀：**代价在证据里、claim 没说 → partial；claim 把权衡写全 → supported。**

---

## 4. 操作条件条款：省略工作点且 claim 未限定范围 → `partial`

### 4.1 条款正文

收益性断言绑定特定操作条件——diffusion steps、采样步数、配置/精度、数据切分、噪声等级、训练/测试设置——而该条件在证据邻句中承载、claim 未复述也未限定范围，读者会把结论误读为通用设定下成立 → **`partial`**。

### 4.2 正例：`x2:report:aioir_005:01`

- claim："Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB."
- evidence："Conversely, reducing the number of diffusion steps can drastically reduce the inference time. However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
- 判定：24.75 dB 绑定减少 diffusion steps 的工作点；claim 未提该设定，"the approach" 指代被泛化 → **partial**。

### 4.3 反例：条件是背景而非 claim 遗漏

`exp:ledger:aioir_002:11`（见 §1.2 反例）：claim 是成本/退化句，句内已含 "slightly degraded"；diffusion steps 出现在前句背景，claim 断言的是代价本身、不是无条件收益。不得因证据含条件词而 claim 未复述就降 partial → `supported`。

### 4.4 边界提醒

- 数据集/比较对象写明在 claim 中、仅噪声等级等次要背景缺省，不触发本条款；先判断缺失条件是否改变结论成立范围。
- 条件缺失同时伴随实体错位时，按 §1.3 unsupported 处理，不记 partial。
- 表格内数值自带行列设定（某 dataset、某 scaling factor）时，核对 claim 是否保留了行列范围；范围被扩大到全表 → partial。

---

## 5. 证据窗口：前一句 + 当前句 + 后一句/脚注

### 5.1 标注时必须展示的窗口

每条 claim 判定前，标注包必须提供并核对：

1. **前一句**：工作点、方法名、设定与比较对象的来源；
2. **当前句**：claim 所引 evidence_text；
3. **后一句 / 脚注**：代价、权衡、更正、撤回、限定补充；脚注编号必须回读到脚注内容，不得只看编号。

### 5.2 单句窗口的局限

- 标注包只给一句 evidence 时，trade-off（§3）、操作条件（§4）、脚注失效（§2）三类差距可能落在邻句；窗口不足导致无法判定时，记 `unclear` 并在 notes 写明缺哪一句，**不得**在单句上猜 partial/supported。
- 台账残片与表格转写条目，前句/后句常是表头、表注或图题；缺表头上下文时数值无法对应方法名，按 unclear 处理。
- 标注记录中应保留引用窗口摘要（前句关键词 / 脚注结论），便于复核定位。

---

## 6. 边界类型判定

### 6.1 表格 / 图引用

- **正例方向**：claim 复述表内数值或图号；核对表内数字、行列设定、方法名与 claim 一致 → supported（如 `exp:ledger:aioir_004:09`，表头数值可读即不判 unclear）。
- **反例方向**：只引图号/表号不给结论，或数值列与方法名错位；行列范围被 claim 扩大 → partial；表内无 claim 所述比较 → unsupported。
- **口诀**：表号是指针，数值要对齐；行列范围不能搬。

### 6.2 跨源错证据（contrast 子集）

- 诊断子集 `contrast_subset.json` 为跨源错误证据对：句子 fluent，但 evidence 来自另一篇论文/另一任务。
- **正例方向（unsupported）**：`exp:ledger:aioir_003:10`，encoder/decoder 断言 vs 窗口尺寸消融，实体主题错位。
- **反例方向**：不得因 claim 与 evidence 共享若干通用词（model / performance / dataset）就判匹配；先比对方法名、任务、数值三件套。
- **口诀**：fluent 不等于支持；换论文即错位。contrast 子集只作失效模式诊断，不计入主样本 κ。

### 6.3 近逐字改写

- **正例方向**：claim 几乎照抄证据时，仍逐字核对被改动的实体、数值、单位、比较对象；逐项未改 → supported。
- **反例方向**：改写中换了比较对象、单位或数据集名称（如 dB 与百分比互换、baseline 名字改动）→ partial 或 unsupported，视主干是否成立。
- **口诀**：近逐字不自动 supported；改一个词也要对一遍。

### 6.4 台账残片 / 截断转写

- **正例方向**：残片含完整可辨的方法名 + 数值 + 比较，截断的只是句尾修饰 → 按可读部分判（`004:09` 方向）。
- **反例方向**：残片只有半行、主语缺失、数值无对应方法，邻句/脚注补不全 → unclear。
- **口诀**：残片看三件套；缺主语缺数值不硬判。

### 6.5 unclear 的克制使用

- 证据清楚而结论不认同 → 回到 supported/partial/unsupported，禁止 unclear 兜底。
- 单条证据矛盾但其余上下文清楚 → 按可核验部分判 partial，notes 记录矛盾点。
- 整批包内 unclear 比例异常升高时，先检查建包截断设置，不要把标注流程问题记成证据质量问题。

---

## 7. 标注流程与防泄漏

### 7.1 盲标规则

1. **禁止查看**判官标签与 reason：`judge_A_labels.expand.json`、`judge_B_labels.expand.json`、`judge_A_expand_raw.jsonl`、`judge_B_expand_raw.jsonl`、任何 `contrast_*` 判官输出。
2. **禁止参考评分产物**：`score/` 目录下所有 json/md、`slices.json`、历史 κ 与混淆矩阵；标注阶段不读一致性结果。
3. **禁止参考**他人标签文件（`labels_user.json`、`labels_subagent.json`、`labels_independent.json`）与历史裁决文档中的标签结论。
4. 标注包只允许包含：`claim_id`、`claim_text`、`evidence_text`、`source_excerpt`（前句/当前句/后句窗口）、来源标题、`labels_allowed` 与本规范；不得出现标签类键名与四类字面量。

### 7.2 盲重复与自检

1. **10–15% 盲重复**：从本批样本随机抽 10–15% 条目二次独立判定；两次标签不一致的条目记录分歧点，进入复核，不预先对齐。
2. **每 20 条自检**：检查标签取值合法、id 无重复无缺失、非 supported 条目 notes 已指出差距位置；supported 条目能说出命中的实体/数值/比较。
3. 非 supported 条目必须在 `source_excerpt` 中指出具体差距位置（脚注编号、邻句措辞、行列设定、实体名）；指不出位置的降级为 unclear 并补窗口。
4. 标注完成后校验：83 条 id 与 packet 完全对齐；四类分布落档；盲重复一致率单列，不并入主 κ。

### 7.3 身份与口径留痕

- 真人标注 `annotator_kind=human`；子 agent/模型标注一律记 `model-annotated, annotator model identity unavailable`，不得升级为 human。
- 每条非 supported 标签记录条款来源（§2 脚注失效 / §3 trade-off / §4 操作条件 / §6 边界类型），便于 W2 按条款聚合分歧。
- 标注口径变更必须走 spec 版本记录（§8）；不得在标签文件里夹带未登记的新规则。

---

## 8. v1 → v2 差异表

| 条目 | v1 口径 | v2 口径 | 类型 |
|---|---|---|---|
| 脚注/更正/撤回否定被引数字 | 未单列条款；n=83 复测曾裁 `004:03` 两条 supported | 明确记 partial；`x2:report:aioir_004:03`、`exp:ledger:aioir_004:03` 固定 partial | **新增条款 + 推翻旧裁定** |
| trade-off / cost | 含在"限定语未覆盖"笼统描述中 | 单列 §3：claim 只报收益、证据明写代价 → partial；权衡写全 → supported | **收紧/细化** |
| 操作条件省略 | 限定语条款未区分收益句与成本句 | 单列 §4：收益句绑定工作点而 claim 未限定 → partial；成本句内已含权衡 → 不误降 | **收紧边界 + 防误杀** |
| 证据窗口 | 要求核对脚注编号，未规定前后句 | 强制前一句 + 当前句 + 后一句/脚注；窗口不足记 unclear | **收紧流程** |
| 近逐字 | 提示逐字核对实体/数值/单位 | 保留并明确比较对象、单位互换的处置方向 | 维持 |
| 跨源错证据 | contrast 子集诊断用途 | 维持：fluent 不等于支持，不计入主样本 κ | 维持 |
| unclear | 证据残缺/截断/无法读懂 | 维持定义；补充"结论不认同禁止用 unclear 兜底"与残片三件套判据 | **收紧滥用边界** |
| 人标分布 | 79 supported / 3 partial / 1 unsupported | 77 supported / 5 partial / 1 unsupported（两条 004:03 转 partial） | 标签重算，旧文件保留 |
| 门禁聚合 | legacy `min(κA, κB)` | G1：consensus=κA，B 仅诊断；legacy `min` 保留可复算历史 | 口径变更（见 plan §0.2，不在本规范标注动作内） |

### 8.1 废止条目记录

- 2026-11-20 n=83 复测中"`004:03` 忽略 `[100]` 脚注、脚注更正不构成失效、判 supported"的复核结论，自 v2 起废止；后续引用该两条以本规范 §2 为准。
- v1 `annotation_review.md` 作为历史标注包说明保留；新标注与 W2/W3 复核一律以本规范 v2 为准。
