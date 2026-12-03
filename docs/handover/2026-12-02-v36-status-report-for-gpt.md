# ResearchOS v3.6 执行验证 · 项目状态报告（供外部评审）

- 生成日期：2026-12-02
- 用途：交给 GPT 做「项目的进一步计划」与「修正建议」的输入。本报告自包含，不依赖本地文件即可理解现状。
- 对应主交接文档：`docs/handover/2026-11-29-v36-execution-validation-handover.md`（§17–§19 为过程细节）
- 项目根：`D:\ResearchOS`（Windows 本机）

---

## 0. 一页摘要

ResearchOS 的 v3.6 线是「执行验证」：不问结论对不对，而问**AI 标注管道本身是否可靠**。做法是构造 60 条已知真值的 anchor（24 条忠实对照 + 36 条六类定向扰动），让三个隔离的标注代理在不知道真值的情况下作答，再用 Cohen κ 与 D1 硬门槛判定管道是否可信。

第一批（hardbatch）已完成并定谳 **gate=FAIL**：三个代理 κ 分别为 0.8782 / 0.7224 / 0.8488（门槛 0.60 全过），但 D1 硬门槛上 AG2、AG3 各漏判 1 条，根因是把「跨句拼接（splice）」误走省略读法，而非命题错位。owner 用 DEC-16 确认 10 条判定集合、FAIL 定谳，DEC-17 决定「先修流程，不调门槛」。

两段流程修复已落地：DEF-01（splice 步骤排序缺陷，本批留痕、下一批升为作答接收 blocker）与 DEF-03（baseline_omit / scope_widen 维度覆盖缺口，advisory）。

第二批（hardbatch2）是本轮复测：12 篇全新论文（三重排除，与上批 12 篇 / seed 12 篇 / v3.5 packet 12 篇零碰撞），60 条 anchor 配比精确，客观校验 PASS（blockers=0，warnings=3，均为已知 `P-AUROC` 裸 P 误报）。prereg 已于 2026-12-02 冻结（`status=FROZEN`），claim 冻结按 owner 指令改为**抽样 20 条**（6 条 splice 全含 + 14 条分层随机，seed 20261202），gold 复核按**全量 60 条**待执行。期间发现并修复一处 schema 漂移：20 条 anchor 缺 `anchor_id` 冗余字段，按方案 A 文本层定点补齐（+600 B，新 SHA256 `5238bb75…`），并同步 prereg 引用哈希与 DEC-19。

**当前卡点**：claim 抽样 20 条待 owner 过目；未过目前不得启动三代理预标；gold 全量待复核。**本次请求 GPT 的核心**是审查 gate 方法论、抽样效力、流程修复设计，以及 v3.6 FAIL 之后的项目路线。

---

## 1. 项目背景与两条验证线

ResearchOS 是一个证据支持度判定系统：给定论文中的一条 claim（论断）与原文证据，判定其支持状态（S 支持 / P 部分支持 / U 不支持）。系统有冻结的判定规则 `BOUNDARY_RULES_v36_final.md`、标注 SOP `AI_ANNOTATION_SOP_v36.md`、期望结果配置 `_v36_expect_rev3.json`（rev3.2）。

两条**不同**的验证线，不要混淆：

| 线 | 验证对象 | 状态 |
|---|---|---|
| v3.5 A_v6 gate | 判定规则与 pipeline 在固定 packet 上的表现 | **PASS**（已定谳，不受 v3.6 影响） |
| v3.6 执行验证 | AI 标注执行链（代理是否按 SOP 正确执行） | hardbatch **FAIL**；hardbatch2 进行中 |

v3.6 FAIL 不改变 v3.5 的 PASS；`report_citation_support` 能力仍为 `SCREENING_ONLY`，P8 里程碑仍为 `PARTIAL`。

---

## 2. 治理与工作流

采用 superpowers 工作流：

```
spec（设计规格）→ plan（分阶段计划）→ 多 agent 隔离执行
→ 主 agent 审验（不代改）→ handover + RUN_LOGIC 文档
→ closeout 裁决台账（DEC-*）→ git 提交封板
```

角色分工：

- **owner（用户）**：唯一裁决人。冻结、门槛、定谳、口径变更均需其明确表态，逐字记录 `owner_verbatim`。
- **主 agent（MainAgent）**：编排、审验、收口提交；不代改代理作答。
- **organizer**：本任务执行体，调度子代理、落盘、核验。
- **标注代理（AG1/AG2/AG3）**：隔离预标，互相不可见，只拿匿名 T01–T60。

关键治理规则：

1. **冻结件不可变**。规则、SOP、rev3.2、seed 作答、v3.5 gate、P8 任何字节不得改。
2. **代理作答不可代改**。发现缺陷只能要求代理补做后重交。
3. **所有裁决进 closeout 台账**（`followup/closeout/v36_closeout_decisions.json`），DEC-1 起连续编号。
4. **主 agent 独立复核**，不采信子代理自述；哈希必须自己复算。
5. **manifest 自身 SHA256 含 `generated_at`，不具跨次可复现性**；跨机交接以 `count` + 条目哈希为准。

---

## 3. 第一批 hardbatch：设计与结果

### 3.1 设计

- 语料：12 篇新 arXiv OA 论文，A 档全文核验（`chars_read == chars_total`，0 乱码）。
- anchor：60 条 = 24 条忠实对照 + 36 条扰动。
- 扰动配比：`digit_shift` 8 / `scope_narrow` 4 / `scope_widen` 4 / `baseline_omit` 8 / `cross_sentence_splice` 6 / `direction_reverse` 6。
- 类型：digit 31 / claim 23 / table 6；设计意图 S24 / P18 / U18；Pe=0.34。
- 盲化：三代理拿匿名 T01–T60，不知道真值与扰动类型。

### 3.2 结果（已定谳）

| 代理 | Cohen κ（vs gold） | 门槛 0.60 | D1 漏判 |
|---|---:|---|---:|
| AG1 | 0.8782 | 通过 | 0 |
| AG2 | 0.7224 | 通过 | 1 |
| AG3 | 0.8488 | 通过 | 1 |

- cannot 全为 0。
- 决定性条目：**HB-02-A5 / T60**（splice）。gold=U，AG2 票 U/S/P、AG3 票 U/S/P，均把跨句拼接误走 step5 省略读法。
- 主 agent 把 D1 判定集合从 7 条扩到 10 条（纳入 T36/HB-08-A3、T57/HB-12-A5、T60/HB-02-A5），gate 翻转为 **FAIL**。
- owner 裁决：DEC-16「确认 10 条集合，FAIL 定谳」；DEC-17「先修流程，不调门槛」。

### 3.3 暴露的流程缺陷

**DEF-01（splice / 2b 步骤排序缺陷）**：代理没有先做 step2b 命题归属核查，直接走 step5 省略读法。

- 修复：新增 `_work/verify_process_guard.py`，对 6 条 splice 做检测。
- 本批只留痕；**下一批起升为作答接收 blocker 级**：代理须自行补做 2b 核查后重交，主 agent 不得代改。
- 自检：命中恰 2 条（AG2/AG3 在 HB-02-A5），AG1 不命中。

**DEF-03（baseline_omit / scope_widen 维度覆盖缺口）**：guard 第二段提示级扫描，命中 11 条 warning（AG1 3 / AG2 5 / AG3 3），36 单元格 0 偏差。

- 因这两维存在规则允许的合法 S（HB-01-A4、HB-06-A4、HB-07-A5、HB-11-A3、HB-11-A5），只做 advisory，不强制降级。

### 3.4 第一批的工程遗留

- manifest 不可复现规则已写入 handover §18.7 与 RUN_LOGIC §20.7。
- 计划文件 §20.1 已回填 v3.6 段。
- git 提交链：`23bddcd`（spec/plan）→ `aa19657`/`2897be1`（Phase 1–3）→ `ac4e7cc`（Phase 4–6 + gate FAIL）→ `81c5641`（DEC-16/17 + DEF-01）→ `a75b1b0`（DEF-03 + manifest 规则）→ `b46aac1`（计划回填）。

---

## 4. 第二批 hardbatch2：本批现状

### 4.1 语料（12 篇，三重排除）

| ID | arXiv | 标题（简） |
|---|---|---|
| P01 | 2510.00037 | RobustVLA：VLA 多模态扰动鲁棒性 |
| P02 | 2510.00069 | OIG-Bench：多智能体标注单图指南基准 |
| P03 | 2601.00222 | LooC：组合向量量化低维码本 |
| P04 | 2607.00125 | Decompose, Compare, and Decide：MLLM 少样本 |
| P05 | 2602.00117 | IC-EO：地球观测代码助手 |
| P06 | 2604.00313 | 冻结基础模型嵌入的水下物种分类 |
| P07 | 2604.00276 | EASe：域无关细粒度掩码发现 |
| P08 | 2605.00362 | 时序复杂运动建模的多目标跟踪预测器 |
| P09 | 2605.00242 | MAEPose：毫米波视频姿态估计 |
| P10 | 2610.00294 | LENS-GRF：痤疮分级 lesion 证据网络 |
| P11 | 2611.19862 | Bioformer-RetroMAE：生物医学检索预训练 |
| P12 | 2611.37333 | Reg4AD：多类别 3D 异常检测 |

排除规则：与上批 12 篇、seed 12 篇、v3.5 packet 12 篇按 slug / 题名 / arXiv ID 三键零碰撞（证据在 `corpus/excluded.json`）。

### 4.2 anchor 设计

- 60 条 = 24 对照 + 36 扰动。
- 扰动配比：`digit_shift` 8 / `scope_narrow` 4 / `scope_widen` 4 / `baseline_omit` 8 / `cross_sentence_splice` 6 / `direction_reverse` 6。
- 类型：digit 31 / claim 23 / table 6；设计意图 S24 / P18 / U18；Pe=0.34。
- 页图：60 张 150 dpi PNG，审阅页图链逐条实测 missing=0。
- splice 6 条（措辞终审对象）：
  - HB2-02-A5（P02，Qwen2.5-VL-72B 优于 GPT-5 的 2.6% 被挂到 multi-agent annotation system）
  - HB2-03-A5（P03，codebook usage 100% 与 VQ-VAE 24.12% 归属对调）
  - HB2-05-A5（P05，UnivEarth 33% task accuracy / 58% execution failures 挂到烧伤疤痕 VLM）
  - HB2-07-A5（P07，RSDD 7 damage categories 挂到 PartImageNet）
  - HB2-10-A5（P10，PLSBRACNE01 35.14% 挂到 ACNE04）
  - HB2-12-A4（P12，Real3D-AD 83.27%→92.01% 上升曲线挂到 Anomaly-ShapeNet）

### 4.3 客观校验

`_work/verify_hardbatch2.py`：**PASS，blockers=0，warnings=3**。

- 3 条 warning 均为 `P-AUROC` 裸 P 误报（HB2-12-A2/A3/A5），已写入 prereg `known_warnings`。
- 计数逐项：60/60、24·36、8-8-8-6-4-4-6、31/23/6、S24/P18/U18、splice 6、table_shots 6/6。
- 40 张页图 dpi 元数据从 96 补成 150（像素未动），warnings 从 43 降到 3。

### 4.4 prereg 冻结

- 文件：`prereg/hardbatch2_preregistration_draft.json`，45,843 B，SHA256 `03ea8ff6fdeffdf17df8a398a2fe85f7dd610cefb8f3679cfb8ba303aa6a95d9`。
- `status=FROZEN`、`frozen=true`、date=2026-12-02，四个 decision point 均带 `owner_verbatim="冻结，抽样"`：
  - prereg_freeze = signed
  - splice_wording = accepted（6 条按现稿）
  - claim_freeze = sampled（n=20，seed 20261202，待 owner 过目）
  - gold_review = full_60（注明"默认同口径，可改"）
- 门槛原样：κ≥0.60 对 60 条 gold、三代理都过；D1 漏判=0；cannot≤8；AC1/PABAK 诊断；分组单独报告；DEC-6（S>32 或 Pe>0.60 重定性）。
- `reclassification` 栏位仍 pending，未代签。

### 4.5 claim 抽样 20 条

算法：6 条 splice 全部必含；其余 54 条按扰动类型分层，配额按层规模比例用最大余数法分配，层内 `random.Random(20261202)` 对升序 anchor_id 打乱取前 k，可完整复现。

| 扰动类型 | 条数 | 抽中 |
|---|---:|---|
| cross_sentence_splice | 6（必含） | HB2-02-A5 / 03-A5 / 05-A5 / 07-A5 / 10-A5 / 12-A4 |
| faithful（对照） | 6 | 01-A1、03-A1、03-A2、09-A2、10-A1、11-A1 |
| digit_shift | 2 | 06-A5、08-A3 |
| baseline_omit | 2 | 05-A4、09-A4 |
| direction_reverse | 2 | 09-A5、12-A5 |
| scope_widen | 1 | 07-A3 |
| scope_narrow | 1 | 08-A4 |

- 分布：对照 6 / 扰动 14；type digit 8 / claim 11 / table 1；方向 S6 / P4 / U10。
- 已知偏薄：table 型只进 1 条（配额约束，非疏漏）。
- 审阅页 `prereg/hardbatch2_claim_sample_review.html`：65,763 B，20 卡与清单严格一一对应，20 条图链 missing=0，6 条 splice 展开双命题。

### 4.6 schema 漂移与方案 A 修复

- 发现：`hard60.json` 中 P05–P08 共 **20 条**缺 `anchor_id` 冗余字段（只有等价的 `id`）。上批 hardbatch 60/60 只有 `id`。
- 根因：`build_groupB.py:335` 只写 `"id"`，A/C 组双写 `id + anchor_id`；`merge_hardbatch2.py` 不做字段规范化。
- 消费方审计：仓库 `.py` 与 `.md` 中 `anchor_id` 命中 0 次；主链逐行核过，全部读 `id`，无触发点。回退点 6 处，覆盖完整。
- owner 拍板方案 A，执行结果：
  - 文本层定点插入 20 行，112,337 → **112,937 B**（+600），新 SHA256 `5238bb752e9d40a9b79315e18b60dd491da8ad87b42717e48c6b59dfb195d47a`。
  - 三项自证全 True：60/60 有 `anchor_id` 且等于 `id`；删掉新增 20 行后与原文件逐字节相等；除 `anchor_id` 外 60 条字段深度相等、顺序不变。
  - 根因修复：`build_groupB.py:335` 补 `anchor_id`；`merge_hardbatch2.py` 加 warning 级一致性断言；新增 `_work/check_anchor_schema.py` 守护脚本。
  - 连带同步：prereg 只改 `referenced_inputs.hard60.sha256` 并新增 `amendments[0]`（门槛/裁决/status 全部未动）；closeout 追加 **DEC-19**（19 条，56,232 B，`9df6df27…`）；manifest 259 条，`4db1303e…`。
  - 测试：verify PASS（0 blockers / 3 warnings）；抽样 20 条全命中、字段零漂移；审阅页图链 missing=0；prereg 校验收窄到只允许哈希与 amendment 行变化；单测 10 个文件 **126 passed / 0 failed**。

### 4.7 当前状态

| 项 | 状态 |
|---|---|
| Phase 1–3（语料 / anchor / prereg 草案 + 审阅页） | 完成 |
| prereg 冻结 | 完成（FROZEN，2026-12-02） |
| claim 冻结 | 抽样 20 条，**待 owner 过目** |
| gold 复核 | 全量 60 条，**待执行** |
| 三代理预标（Phase 4–6） | **未启动**（claim 未过目，禁止进入） |
| handover / RUN_LOGIC hardbatch2 续章 | **未写** |
| git 提交 | **未做** |

---

## 5. 关键工程规则与踩坑（对后续计划有约束）

1. **manifest 自带时间戳，SHA 不可复现**。跨次核对用 `count` + 条目哈希，不要拿整文件哈希做断言。
2. **`anchor_id` 只是 ledger 侧字段**。锚点主键统一 `id`；bundle 期用 `bundle_id_map.json` 映射。
3. **HTML 发布不能引用上级目录**。发布根 = 入口文件目录，`../anchors/shots/` 会被拒；需在发布副本内平铺 `shots/`。
4. **本机 lark-cli 需显式代理**。默认直连 fake-IP（198.18.0.41）会超时；`HTTPS_PROXY=http://127.0.0.1:7890` 可解。
5. **冻结件改动必须留 amendment + 新 DEC 编号 + 可逐字节还原证据**，不能静默改哈希。
6. **pytest 全量 `tests/unit` 有既有 sqlite 环境失败**，与本链路无关；只跑相关文件。

---

## 6. 资产与指纹（可直接引用）

| 资产 | 路径（相对 `reports/p3c-human-blind-v35/calibration/v2/followup/`） | 指针 |
|---|---|---|
| hardbatch anchors | `hardbatch/anchors/hard60.json` | 56,750 B / `be0b3c5c…`（未动） |
| hardbatch gold | `hardbatch/review/hardbatch_gold_export.json` | 144,305 B / `04f369cf…`（未动） |
| hardbatch2 anchors | `hardbatch2/anchors/hard60.json` | 112,937 B / `5238bb75…` |
| hardbatch2 ledger | `hardbatch2/anchors/perturbation_ledger.json` | `829761de…`（未动） |
| hardbatch2 prereg | `hardbatch2/prereg/hardbatch2_preregistration_draft.json` | 45,843 B / `03ea8ff6…` |
| hardbatch2 抽样清单 | `hardbatch2/prereg/claim_sample_20.json` | 7,719 B / `d817dfa4…` |
| hardbatch2 抽样页 | `hardbatch2/prereg/hardbatch2_claim_sample_review.html` | 65,763 B / `d42536fd…` |
| hardbatch2 manifest | `hardbatch2/manifest.json` | 259 条 / 51,890 B / `4db1303e…` |
| 裁决台账 | `closeout/v36_closeout_decisions.json` | 19 条 / 56,232 B / `9df6df27…` |
| 流程守卫 | `hardbatch/_work/verify_process_guard.py` | 22,116 B / `e56dfc96…` |
| 缺陷台账 | `hardbatch/_work/process_defect_log.json` | 8,975 B / `87bec017…` |
| 人类盲标盲表（v3.5 线） | `docs/evaluation/p3c_heldout_v35/human_blind_sheet_v35.csv` | 88 行 / `ac4d012c…` |
| 人类盲标评分脚本 | `scripts/score_human_blind_v35.py` | 23,327 B（R1/R4 已修） |

---

## 7. 开放问题（请 GPT 重点回答）

### A. gate 方法论

1. 第一批把 D1 判定集合从 7 条 post-hoc 扩到 10 条，程序上是否成立？下一批是否应在 prereg 里**预先登记 D1 判定集合**（或登记"判定集合的构造规则"），避免结果出来后再扩张的合法性质疑？
2. 60 条 anchor、κ 门槛 0.60、要求三代理都过——这个设计对"真实 κ 0.55 vs 0.65"的区分力如何？是否应改用 bootstrap CI 下界（如 95% CI 下限 ≥0.60）而不是点估计？
3. D1=0 是绝对门槛，但 D1 集合的定义本身会漂移。是否应改为"D1 漏判率 ≤ 1/10"这类带容差的表述？

### B. 抽样效力

4. claim 冻结从全量 60 改为抽样 20（6 splice + 14 分层随机）：这在方法上能支撑"claim 已审阅"的声明吗？还是必须表述为"抽样审阅，覆盖率 33%"？
5. 若 gold 仍全量 60、claim 只抽样 20，κ 与 D1 的计算分母应取 60 还是 20？两种口径的结论会差多少？
6. 抽样 20 条里 table 型只有 1 条（全批 6 条），是否应强制追加 1–2 条 table 以保证类型覆盖？

### C. 流程修复设计

7. DEF-01 下一批升为"作答接收 blocker"：代理必须自行补做 2b 核查后重交。这个机制的验收标准应该怎么定（guard 命中即拒收？还是要求代理在作答里显式附 2b 核查记录）？
8. DEF-03 的根因是"某些维度天然存在合法 S"，导致无法用统一规则强制降级。系统性解法应该是调整扰动构造（让每个维度都有无歧义的 U 例），还是接受 advisory？
9. splice 的判定标准（step2b 命题错位 vs step5 省略）在 SOP 里是否足够可操作？6 条 splice 是否应作为固定校准集，每批复用？

### D. 第二批之后

10. 如果 hardbatch2 的 gate 仍然 FAIL，项目应该：继续修流程跑第三批、降低门槛、还是承认当前管道只能做 SCREENING_ONLY 并封版？判断依据应该是什么？
11. 人类盲标线（v3.5 工具链已就绪但 `NOT_EXECUTED`）与 AI 标注线（v3.6）的优先级如何排？两条线是否共享同一套 anchor，还是各做各的？
12. v3.6 FAIL 已写进计划文件，但 `report_citation_support` 仍 `SCREENING_ONLY`、P8 仍 `PARTIAL`。从项目治理角度，v3.6 应该以什么形态收口（封版报告 / 重跑 / 转为长期监控）？

### E. 工程细节

13. `anchor_id` 与 `id` 双字段冗余已确认无消费方，但方案 A 仍补齐了。长期看应该统一为单字段，还是保留双字段作为 bundle 期映射锚点？
14. manifest 含时间戳导致不可复现，是否值得改成"内容哈希 + 单独时间戳文件"的结构？

---

## 8. 希望 GPT 输出的内容

请按以下结构给建议，不要泛泛而谈：

1. **对 gate 方法论的修正**：哪几条设计需要改、改成什么、为什么；区分"必须改"与"可选优化"。
2. **对 hardbatch2 当前状态的处理建议**：claim 抽样 20 条是否够、gold 是否必须全量、是否可以先跑三代理再用结果反推。
3. **对流程修复（DEF-01/03）的验收设计**：具体到可执行的判定条件。
4. **对 v3.6 收口路线的建议**：FAIL 之后的最优路径，含时间与成本权衡。
5. **对下一批（若继续）的设计建议**：样本量、扰动配比、是否需要新扰动类型。
6. **风险清单**：你认为当前方案最可能在哪个环节失效。

---

## 9. 附：本项目已固化的术语

- **anchor**：一条待判定 claim + 其原文证据 + 已知真值（S/P/U）。
- **对照（faithful）**：忠实改写，真值应为 S。
- **扰动**：定向制造的错误，六类：`digit_shift`（数字位移）、`scope_narrow`（范围收窄）、`scope_widen`（范围放宽）、`baseline_omit`（基线省略）、`cross_sentence_splice`（跨句拼接）、`direction_reverse`（方向反转）。
- **D1**：硬门槛，指"代理把 U 判成 S/P"的漏判条数，必须为 0。
- **gate**：某批次的总体判定，PASS / FAIL。
- **prereg**：预注册文件，冻结门槛、判定集合、抽样方案与裁决记录。
- **DEC-***：closeout 裁决台账条目，owner 决策的唯一权威记录。
- **Pe**：预期一致率，用于 κ 的基准校正。
