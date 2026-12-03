# v3.5 复核与 v3.6 边界治理 · 运行逻辑

> 记录 2026-11-22 至 2026-11-29 这条工作线的实际运行顺序、关键判断与状态边界。
> 目标读者：后续接手 v3.6 的人。本文只写“怎么跑、为什么这样跑、跑到哪”，不复制规则全文。
> 规则正文见 `BOUNDARY_RULES_v36_final.md`；人类决策见 `human_decision.md` HD-046。
> 提交状态（2026-12-01 补记）：文中各节的「未 commit / 不 commit」均为当时状态；2026-12-01 已提交 `008fd8c`，见 `docs/handover/2026-11-29-v36-execution-validation-handover.md` §16。

---

## 0. 起点

v3.5 的验收目标是回答一个很窄的问题：**一条 claim 是否被它引用的 evidence 支持**。围绕这个问题，已有三套“gold”：

| 套 | 来源 | 80 唯一 claim 分布 |
|---|---|---|
| consensus | 早期 AI 共识 | 44 / 23 / 13 |
| 第一轮 tri-agent | A/B/C 三代理 + D 审验 | 44 / 24 / 12 |
| retest | 2026-11-28 三代理复跑 + 用户 9 条书面裁决 | 39 / 13 / 28 |

三套两两 κ 只有 **0.510 / 0.662 / 0.524**，差异几乎全压在 `partial ↔ unsupported`。这说明继续争“哪套 gold 对”没有意义，必须先回答：**边界条款能不能被同一个人稳定执行**。

---

## 1. v3.5 三代理标注与 gold 收口

1. 三份独立 HTML 副本 A/B/C，各 88 行，代理互不可见；`tri_agent_compare.py` 比对：三方完全一致 **78/88 = 0.8864**（80 唯一 **71/80**）。
2. 10 行分歧（9 唯一 + 1 副本）生成 `diff_table.md`；另写 `adjudication_brief.md` 逐条回原文核验。最硬的三条：
   - HB-036/054：F1 >90% / 73.39% 来自 §4.3 **微调 StarEncoder**，不是 StarCoder；
   - HB-043：pairs 是“自动预测掩码 ↔ 人工修正掩码”，不是 prompt pairs。
3. 用户在 `diff_table.md` 逐条填写裁决：9 条中 6 条改判多数；最终 88 行 **42 / 15 / 31**，80 唯一 **39 / 13 / 28**；8 组重复组内一致。
4. `build_score_pack.py` 把三份 HTML 导出转成标准标签包，`score_llm_tri_agent_v35.py` 跑通后在 `make_user_review.py` 生成 6 条 accept，`--promote` 得到 `labels_llm_tri_agent_v35_effective.json`，状态 `USER_REVIEWED_LLM_TRI_AGENT_GOLD`、`effective=true`。
5. 发现旧包也 `effective=true` 且与新包 24 条不同；用户选 A：旧包改 `SUPERSEDED`、写 `superseded_by`，README §9 记录“按显式路径引用、不按 status 扫描”。
6. 用户称“可视为人工标注”，未采纳：包内只写 `user_full_review_attested`（9 条书面裁决 + 自述全量审验），`human_blind=false`、`human_confirmed=false`，不得标 `HUMAN_BLIND`。

**这一阶段的产出是：一个可审计的 canonical gold（39/13/28）+ 明确的来源边界。**

---

## 2. 判官评测与 gold 稳定性

用 v35 判官输出（`judge_A_v{2,6}_v35_packet.json`，180 claim）按 claim_text 归一化匹配到 88 行：

| 判官 | 对 consensus | 对 retest |
|---|---|---|
| A_v6 | 75/80，κ **0.8952**，unsupported recall 0.846 | 64/80，κ **0.6846**，unsupported recall 0.500 |
| A_v2 | 62/80 | 59/80，κ 0.5942 |

同一个判官、同一批输出，只换参考集就从“门禁 PASS”掉到“明显偏宽松”。`gold_stability_v35.md` 的结论：**换参考集会改变结论，不能归因判官退化；边界定义不可复现才是瓶颈。**

---

## 3. 30 条校准：第一次读错，随后纠正定义

### 3.1 设计与第一结果

从 80 唯一 claim 取 30 条：17 条 consensus 与 retest 不同的争议行 + 13 条三套 gold 完全一致的锚点（8/4/1），匿名 `CAL-01…CAL-30` 后打乱。用户单人盲标，导出 `CAL_answers.json`。

| 范围 | vs consensus | vs tri-agent | vs retest |
|---|---|---|---|
| 总体 30 | 12/30，κ 0.0722 | 18/30，κ 0.3814 | 19/30，κ **0.4608** |
| 争议 17 | 3/17，κ −0.1019 | 9/17，κ 0.2609 | 10/17，κ 0.2609 |
| 锚点 13 | 9/13，κ 0.3580 | 9/13，κ 0.3580 | 9/13，κ 0.3580 |

预注册规则“重测 κ < 0.6 → 条款不可执行”被触发。初版审读把 11 条不符分成：实体被换 3、用全文补足 4、范围 2、过严 1、灰区 1；其中 3 条与用户当天书面裁决相反（HB-036/043/054）。

### 3.2 用户纠正：`claim = evidence + context`

用户明确：**任务定义是 `claim = evidence + context`；只要用 AI 标注，必须先让 AI 读完整篇论文，标注时可看全文和部分上下文。**

这条推翻了初版审读的核心前提。复核后：

- **CAL-10/17/19/21** 四条“用全文补足”属于**任务定义差**，不是违规；在 `evidence + context` 口径下，它们分别对应“机制由上下文确立 / 证据句错位但全文有据 / 机制相称 / 上下文支持”；
- **HB-036/043/054** 三条实体错误仍然成立（StarEncoder ≠ StarCoder；mask pairs ≠ prompt pairs）；把 3 条纠正后，30 条由 19/30 升到 **22/30、κ 0.5904**，仍低于 0.6；
- 原“人不可复现”的结论作废，改为“两套任务定义不一致”。

同时把 v3.5 的 canonical gold 定性收紧为“三代理 consensus + 用户签核”，并写入 30 条复现探针（κ 0.4608）作为必披露项。

---

## 4. 13 条 context 人工裁决

从 30 条里取最难的 13 条，做 `claim = evidence + context` 版盲裁包：claim、evidence（锚点）、同篇 2.4k–4.3k 字符上下文窗口、证据页截图；不含任何 gold。

用户填 13 条，标签分布先为 S/P/U 混合；协调人逐条回全文核验后，**7 条一致、6 条冲突**。用户拍板“按最新的来”，即采纳协调人的 6 条建议：

| 条目 | 用户原判 | 最终 | 依据 |
|---|---|---|---|
| CAL2-13 | partial | **unsupported** | pairs 是自动掩码 vs 人工修正掩码，D1 硬判 |
| CAL2-17 | supported | **unsupported** | F1 来自微调 StarEncoder，不是 StarCoder |
| CAL2-08 | partial | **unsupported** | 质量归 cross-encoder/hard-negative，压缩只保空间；`primary` 全文零命中 |
| CAL2-16 | partial | **unsupported** | `single-model entries` 计入 D5 + “all other benchmarks” D3，两维 |
| CAL2-19 | partial | **unsupported** | six datasets → all public；只与 MiDaS 比却称 surpass every prior |
| CAL2-26 | partial | **supported** | 机制由上下文确立，数字由 evidence 确立；claim 不必覆盖全部指标 |

另两条只改步骤：CAL2-05 由 5 改 3（真实缺陷是范围），CAL2-18 由 2 改 5（数字全对，缺陷是删掉两处 `sometimes upto` hedge）。

最终 13 条：**U7 / P4 / S2**；记录状态明确为“用户标签 + owner 采纳 AI 裁决（6 条 overwrite）”，`not_pure_blind=true`。

以这 13 条为锚，`_v36_expect_rev3.json` 升为 **rev3.1**：30 条对 retest 22/30、κ **0.5789**；对 v1 22/30、κ 0.6000；13 条子集对旧 tri-agent κ 为负（3/13），说明旧参照在这批条目上系统性判错。

---

## 5. v3.6-final 规则

`BOUNDARY_RULES_v36_final.md` 固化的关键点：

1. **阶段 A 全文预读**：AI 未读完整篇不得开标；每篇产出 `paper_fact_card`，记录方法名、实验模型、数据集、基线、关键表号、“we/our model”指代。
2. **阶段 B 六步顺序**：实体/关系 → 数字 → 范围/量词 → 因果/机制 → 限定/条件/代价/基线 → 兜底。
3. **D1–D5 降级计数**：D1 命中即 `unsupported`、不计数；D5（条件/基线，含 `single-model entries`）与 D3（范围）独立计数；≥2 维 → `unsupported`，恰好 1 维 → `partial`。
4. **2b 证据错位**：evidence 与 claim 不同命题（claim 在本文别处成立）→ `unsupported`，上下文不得顶替 evidence 的支持作用。
5. **2c 指标覆盖**：`supported` 不要求覆盖 evidence 的全部指标；只引一项不降级。
6. **上下文边界**：可补条件、限定、机制、范围、数字，但只能同篇同对象；不得跨论文、跨方法。

---

## 6. 13 条 AI 验证：2026-11-28 收口于 60%，2026-11-29 补齐

按“三代理独立 + 各自读完全文 + 交 fact card”启动 13 条 context 版验证：10 篇论文、共 1,016,243 字符，三代理各自分块通读。

- 2026-11-28 进度到 **60%** 时，用户要求本轮快速收口；任务被停止，当时仅 AG3 落盘 `ADJ13_answers.json`（13/13），AG1/AG2 未完成，**未评分、未纳入任何结论**。
- 2026-11-29 晚补齐并纳入 r3 轮（见 §11）：三代理各自 12/13，κ 0.866；唯一共同漏项为 `CAL2-05`（三方均 `unsupported`，rev3.1 为 `partial`），属规则与基准的口径冲突，非代理判断力问题。
- 本轮 fact card 与整篇通读**延续 2026-11-28 的上一轮**，本轮为定向复核 + 逐条判读，**不是全新盲读**；这一点在报告与产物中均已标注。

---

## 7. 当前状态

| 项 | 状态 |
|---|---|
| v3.5 canonical gold | `labels_llm_tri_agent_v35_effective.json`，39/13/28，`effective=true`；附 `reproducibility_probe`（19/30、κ 0.4608） |
| v3.5 gate | 不变；PASS 为历史记录，不回写 |
| v3.6 规则 | `BOUNDARY_RULES_v36_final.md`（v3.6-final，2026-11-29） |
| 13 条人工裁决 | 完成，U7/P4/S2；`adjudication_13_sp_final.md` |
| rev3.1 基准 | 完成；30 条对 retest 22/30、κ 0.5789 |
| 13 条 AI 验证 | **完成（2026-11-29）**：三代理各 12/13，κ 0.866；唯一漏项 CAL2-05（规则 vs 基准口径冲突） |
| 30 条全量重跑 | **完成（2026-11-29，r3）**：三代理 PASS（context κ 0.6954 / 0.6954 / 0.6482；D1 三例 0 错；cannot_determine 0） |
| v3.6 新批次 | **种子清单已出（2026-11-29，draft）**：12 篇 + 60 anchor 全 A 档、零碰撞；预注册缺 G1/G3/G5 owner 拍板 |
| git | 本轮文档更新不 commit |

---

## 8. 未完成与下一步

1. ~~**30 条全量重跑**~~ → **已完成（2026-11-29，r3）**：三代理全部过线，细节见 §11。
2. ~~**13 条验证补齐**~~ → **已完成（2026-11-29，r3）**：AG1/AG2 补齐、AG3 二次独立判定，三份各 12/13。
3. **`CAL2-05` 口径裁决（owner，最高优先级）**：规则第 3 步判 `unsupported`，rev3.1 记为 `partial`，三代理三次独立判定全部落到 `unsupported`。只有两条路：把 rev3.1 的 `CAL2-05` 改为 `unsupported`，或在规则里为“相反证据但仅限低资源语言”加例外。**在裁决前，13 条子集的天花板是 12/13。**
   - **分析已完成（2026-11-29）**，裁决权仍归 owner，见 `reports/p3c-human-blind-v35/calibration/v2/followup/cal2_05/analysis.md` 与 `impact.json` / `impact_combined.json`：方案 A（改基准→U）模拟 25/30 · κ 0.7449/0.7449/0.6980、13 条 13/13；方案 B-窄（规则加三条件例外维持 P）需重标 05 才达 25/30 · κ 0.7487/0.7487/0.7015；B-宽扫描命中 17 条、会误伤 D1 与 2b 题，不建议。分析结论为**建议 A、备选 B-窄**，未改动任何冻结文件。
4. **6 条三方一致偏离基准的条目待 owner 复核**：CAL2-02、06、12、23、24 与 CAL2-05（12、23 在 §12 已记录为人类范围放大漏判）。不要把它们直接当“基准错”，也不要当“代理错”，逐条看报告里的 notes 摘录。
   - **02/06/24 三条已回原文复核（2026-11-29）**，见 `followup/dev_02_06_24/review.md` + 7 张原始页截图：建议 02→`supported`（step 1，E8 定型例；基准 partial 无可指认维度）、06/24→`partial`（step 4，仅 D4；若把并列条件省略单列 D5 则回到基准的 U）。**状态仍为待 owner 复核**，未改基准与作答。12、23 仍为已登记的人类范围放大漏判，本轮未动。
5. **12 篇新论文 + 60 anchor**：本地无带文本候选池；`p3c_expand/inventory.json` 只有计数，v34 `candidates_dump.txt` 是已用论文句库。需先建种子清单，再谈预注册。
   - **种子清单已出（2026-11-29，draft，未冻结）**，见 `followup/seeds/seeds.md` + `seeds.json`：12 篇（DETR/SegFormer/VITS/Diffusion Policy/LightGCN/PatchCore/HRNet/EfficientNet/GIN/Chinchilla/SlowFast/RoBERTa）本地全文与 PDF 齐全，1,258 条候选句前缀命中 100%；选出 60 条 anchor（digit 33 / claim 24 / table 3，实质数字 37 条），与现有 12 篇及 p8-closeout 台账前缀 **0 碰撞**；1 条图表型 anchor（SEED-03-E5）因页图页码错配降档。**预注册仍缺 G1（gold 归属）、G3（门槛/样本量/anchor 是否计入 κ）、G5（图表型页图覆盖率）三项 owner 拍板。**
6. **预注册**：门槛（context κ ≥ 0.6、已知 D1 三例 3/3 `unsupported`、cannot_determine ≤ 8）、基准版本（rev3.2；rev3.1 归档）、降级计数口径，都必须在新批次开跑前冻结；旧 retest 只作诊断列，不参与过线。
7. **v3.5 gold 的取用**：只按显式路径引用；不得表述为“可复现的人工审验”或 `HUMAN_BLIND`。
8. **同族高收敛的披露义务**：AG1/AG2 标签 30/30 完全一致，三方两两 κ 0.95–1.0；任何对外表述都不得把本轮读成“三个独立标注者的一致率”。

---

## 9. 复现入口

规则、SOP、评分器在 `docs/`（随仓库走）；冻结输入仍放在 `reports/`（git 忽略，需显式提供或复制）：

```text
规则：docs/evaluation/p3c_heldout_v35/v36_protocol/BOUNDARY_RULES_v36_final.md
SOP：docs/evaluation/p3c_heldout_v35/v36_protocol/AI_ANNOTATION_SOP_v36.md
评分：docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py
30 条校准键：reports/p3c-human-blind-v35/calibration/v2/calibration30_v2_key.json
rev3.2 基准（历史 rev3.1 归档）：reports/p3c-human-blind-v35/calibration/v2/_v36_expect_rev3.json
13 条裁决：reports/p3c-human-blind-v35/calibration/v2/adjudication/adjudication_13_sp_final.md
复现探针：reports/p3c-human-blind-v35/agents/pack/labels_llm_tri_agent_v35_effective.json → reproducibility_probe
```

离线复算（`--base` 可指向另一个 checkout 或复制出来的冻结输入目录）：

```powershell
python docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py `
  --base reports/p3c-human-blind-v35 `
  --answers reports/p3c-human-blind-v35/calibration/v2/agents/AG2/CAL2_answers.json `
  --out-dir reports/p3c-human-blind-v35/calibration/v2/repro_check
```

评分器只对 **context rev3.1/rev3.2** 判过线：κ ≥ 0.6、已知 D1 三例 3/3 `unsupported`、`cannot_determine ≤ 8`；对 retest 只输出诊断列。缺基准、缺 `sheet_sha256`、缺 `paper_read`/`fact_card`、作答不全时直接报错。
输入哈希见 `REPRO_MANIFEST_v36.md`。

---

## 10. 边界声明

- 13 条是**定向难例**，不是随机样本，不能估计 prevalence。
- 13 条记录是“用户标签 + owner 采纳 AI 裁决”，不是纯人工盲标；不能替代 2 人 `HUMAN_BLIND` 门禁。
- 三代理高一致 ≠ 正确：同一模型家族有共享先验；r3 轮 AG1/AG2 标签 30/30 相同（详见 §11.4），不能据此升级任何 gate，也不能表述为跨标注者稳定性。
- 本轮只改文档与 reports 产物，不改 v3.5 gate、不改 P8 状态、不 commit。

## 11. r3 结果：v3.6-final 首次 context 口径全量重跑（2026-11-29）

### 11.1 门槛判定

| 代理 | 分布 S/P/U | 30 条 vs rev3.1 | κ | D1 三例错 | cannot | 判定 |
|---|---|---|---|---:|---|---|
| AG1 | 9 / 9 / 12 | 24/30 | **0.6954** | 0 | 0 | **PASS** |
| AG2 | 9 / 9 / 12 | 24/30 | **0.6954** | 0 | 0 | **PASS** |
| AG3 | 9 / 10 / 11 | 23/30 | **0.6482** | 0 | 0 | **PASS** |

三项预注册门槛（κ ≥ 0.6、D1 三例 3/3、cannot_determine ≤ 8）三份作答全部满足。旧口径 r2 三份按同一评分器为 FAIL（0.4872 / 0.5812 / 0.5745），差异来自任务定义（evidence-only → evidence+context），不是规则变松。

### 11.2 13 条定向验证

- 三代理各 **12/13**、κ **0.866**；唯一共同漏项 `CAL2-05`（三方 `unsupported`，rev3.1 `partial`）。
- AG3 二次独立判定与上一批 13 条 12/13 一致（κ 0.866），唯一变化同样是 `CAL2-05`。
- 结论：13 条人类裁决集能被规则稳定复现到 12/13，剩余 1 条是**规则与基准的口径冲突**，不是执行失败。

### 11.3 与基准的偏离

- 三方一致偏离：`CAL2-02/05/06/12/23/24`；单代理分歧：`CAL2-27`（AG1/AG2 `unsupported`、AG3 `partial`）。
- `CAL2-12/23` 的偏离与 §12 已记录的人类范围放大漏判方向一致；其余待 owner 复核，报告逐条给 notes 原文。

### 11.4 独立性审计（必读）

- 三份 fact card **12/12 文件哈希互不相同**；notes 文本相似度均值 AG1–AG2 0.54、AG1–AG3 0.50、AG2–AG3 0.45——措辞层是各自组织的。
- 但 **AG1/AG2 的 30 条标签完全相同**（κ 1.0），AG1–AG3 与 AG2–AG3 各 29/30（唯一分歧 `CAL2-27`）；两代理均书面声明未读对方目录、未交换标签，运行路径清单与设计一致，未发现跨代理读取痕迹。
- 读法：这是“同族模型 + 确定化规则 + 同批论文”的高收敛，不是三个人类标注者；`cannot_determine` 全 0 也提示灰区可能被压进 partial/unsupported。

### 11.5 产物

- 三份作答：`reports/p3c-human-blind-v35/calibration/v2/agents30_r3/AG1|AG2|AG3/`（`CAL2_answers.json`、`ADJ13_answers.json`、`fact_cards/`、`reading_log_r3.md`、`selfcheck.md`）
- 评分：`.../calibration/v2/score_r3/AG1|AG2|AG3/calibration30_v2_score.json`
- 汇总：`.../calibration/v2/_r3_aggregate.json` / `_r3_aggregate.md`
- 报告：`.../calibration/v2/v36_r3_context_retest_summary.md` / `v36_r3_context_retest.html` / `v36_r3_deviations.json`
- 截图索引：`.../calibration/v2/v36_r3_deviation_shots.html`（7 条偏离条目的原始页面截图，副本在 `review_shots/`）
- 校验器与汇总脚本：`.../calibration/v2/_verify_r3.py`、`_score_r3_round.py`、`_prepare_r3_inputs.py`

---

## 13. 三项收口：05 裁决建议 / 02·06·24 复核 / 种子清单（2026-11-29 续）

> **2026-11-30 更新**：owner 已按规则原文接受，本节建议被 §14 取代。05 改为 D1/U，06 维持 U，24 改 P；本节保留为 2026-11-29 时点记录，勿再直接引用其建议值。
>
> 全部为**建议**，裁决权在 owner；未改冻结基准、key、三份作答、规则、SOP；未改 v3.5 gate/P8；未 commit。
> 总报告：`.../calibration/v2/followup/closeout/v36_closeout_three_items.md`（+ `.html`、`v36_closeout_decisions.json`）。

### 13.1 CAL2-05：冲突定位与两个方案

- 冲突实质：规则第 3 步**同句两个分叉**（明确相反→U / 主干成立范围 1 处→P），叠加 §0.5 第 4 条「方向相反不参与计数」；evidence 原句含 "even have a pass@1 decline"。
- 参考权重：v1、retest gold、llm3、prior rev3.0、三代理 r3 共 **5 个参考在 U**；仅旧 consensus 与 retained user label 为 P。05 是 rev3.1 中唯一与多数参考冲突的 retained label。
- 记录内部矛盾（本轮只指出、未改）：`user_notes` 记 **D5/derived_step 5**，最终写 **final_step 3 / basis D3**。

| 场景（隔离模拟，作答不变） | AG1 / AG2 | AG3 | 裁决 13 条 | anchors13 | 新基准分布 S/P/U |
|---|---|---|---|---|---|
| 现状 rev3.1 | 24/30 · 0.6954 | 23/30 · 0.6482 | 12/13 · 0.8660 | 10/13 · 0.5517 | 10/7/13 |
| 方案 A（05→U） | 25/30 · 0.7449 | 24/30 · 0.6980 | 13/13 · 1.0000 | 10/13 · 0.5517 | 10/6/14 |
| 方案 B-窄（规则例外，05 重标 P） | 25/30 · 0.7487 | 24/30 · 0.7015 | 13/13 · 1.0000 | 10/13 · 0.5517 | 10/7/13 |
| B-宽（不建议） | 未模拟 | — | — | — | — |

- 窄例外三条件：**同一对象 + 低资源/稀有子集 + claim 主流方向在上下文成立**；扫描 30 条只命中 05 一条。宽写法按词面命中 17 条（6 条 U 误伤风险 + 5 条 S 需复核 + 6 条已 P），会破坏 D1 硬判与 2b 口径，不建议。
- 建议：**方案 A**，备选 B-窄。

### 13.2 02 / 06 / 24：回原文复核（状态：待 owner 复核）

| 条目 | 基准 → 三代理 | 建议 | 步骤 / 维度 | 依据 |
|---|---|---|---|---|
| CAL2-02（HB-009 p.5） | P → S（3/3） | **S** | 1 / 无 | E8 定型例已登记该措辞等价；基准 P 无可指认维度 |
| CAL2-06（HB-083 p.3） | U → P（3/3） | **P** | 4 / D4 | 1.8/3.3 是全框架结果（Table 2）；Table 4 仅 reduced-setup 消融给贡献级因果；同 CAL2-25 先例 |
| CAL2-24（HB-068 p.1） | U → P（3/3） | **P** | 4 / D4 | 2.37% 是 14M 完整 ALBEF 相对 VILLA（Table 4）；Table 1 加 ITC 仅 71.40→73.29 |

- 06/24 的口径分叉：若把「并列条件/贡献被省略」单列 D5 → D4+D5 两维 → 回到基准 U。**这与 05 记录里 D5/step5 ↔ D3/step3 的矛盾同源。**
- 产物：`followup/dev_02_06_24/review.md` / `review.json` + 7 张原始页截图（3 张冻结副本 + 4 张新渲染 Table 页）。

### 13.3 合并定案的两个自洽包（作答不变，只动临时基准）

| 包 | 基准改动 | AG1 / AG2 | AG3 | 13 条 | 剩余不一致 |
|---|---|---|---|---|---|
| 甲（方向从严 + 计数从宽） | 02→S、05→U、06→P、24→P | **28/30 · 0.8990** | **27/30 · 0.8497** | **13/13 · 1.0** | 12、23（+27 AG3 单点） |
| 乙（方向从宽 + 计数从严） | 仅 02→S | 25/30 · 0.7462 | 24/30 · 0.6990 | 12/13 · 0.8660 | 05、06、12、23、24（+27） |

- 甲之后剩下的 12、23 正好是已登记的人类范围放大漏判；27 是 AG3 单点。混合组合未模拟。
- 待决：DEC-1（05 走 A/B-窄）、DEC-2（02 补维度/改 S）、DEC-3（06·24 计数口径）、DEC-4（是否一次升版）、DEC-5（种子 G1/G3/G5）。

### 13.4 种子清单（draft，未冻结）

- 12 篇（DETR、SegFormer、VITS、Diffusion Policy、LightGCN、PatchCore、HRNet、EfficientNet、GIN、Chinchilla、SlowFast、RoBERTa）：本地 txt 44,198–97,355 字符、PDF 齐全；1,258 条候选句 90 字符前缀命中 **100%**；论文级与 anchor 级均为 **A 档**。
- 60 条 anchor：digit 33 / claim 24 / table 3，实质数字 37 条；与现有 12 篇全文、p8-closeout 台账 42 重复簇**前缀 0 碰撞**；**1 条可视性降档**（SEED-03-E5，VITS p.14 vs 现成页图 p.6）。
- 预注册缺口：G1（gold 归属）/ G2（claim 冻结）/ G3（门槛与样本量、anchor 是否计入 κ）/ G4（争议裁决）/ G5（图表型页图覆盖）/ G6（版本同一 work）/ G7（anchor 用途）需 owner 拍板；F1–F5（哈希、去重脚本、task JSON 骨架、缺图清单、实测台账）可自行补齐。
- 产物：`followup/seeds/seeds.md` / `seeds.json` / `shots/`（6 张页图副本）。

### 13.5 口径说明（旧引用）

> §8 第 4 条与 §11.3 引用的「§12 人类范围放大漏判」在本文件并无独立章节（旧引用遗留）；相关记录见 `v36_r3_context_retest_summary.md` 的偏离章节与 `review_shots/` 的 7 张截图索引，本条不另立章节，避免重复。

---

## 14. rev3.2 落盘：owner 按规则原文接受（2026-11-30）

> 范围：只改基准标签与裁决记录，不改规则/SOP，不升 v3.7，不改 key、三份 r3 作答、v3.5 gate、P8。未 commit。

### 14.1 决定

| 决定 | 结果 | 依据 |
|---|---|---|
| DEC-1 CAL2-05 | **unsupported / step 1 / D1** | p.24 评估 StarCoderBase 检查点，claim 写 StarCoder；摘要定义 StarCoder = StarCoderBase 在 35B Python tokens 上微调。D1 命中即 U，B-窄作废。 |
| DEC-2 CAL2-02 | **supported / step 1** | E8 定型例覆盖 sample-of-passages 措辞等价。 |
| DEC-3 06/24 | **06 维持 U（D4+D5）；24 改 P（D4 单维）** | 06 的标注数据微调是现行 D5 条件；24 的并列贡献不在 D5 窄定义，只能计 D4。 |
| DEC-4 版本 | **rev3.2，不升规则版本** | 三条都是基准标签修正，规则文本不动。 |
| DEC-5 种子 | 仍 pending | G1/G3/G5 未签署；文本 A，视觉不是全 A。 |

### 14.2 落盘与分数

- 基准：`calibration/v2/_v36_expect_rev3.json` → **rev3.2-context-2026-11-30**，13,372 B，SHA256 `51c046046f24228f3f29be77521e1c8dba074e64c6c04647f7dac0fc9e7f3f68`。
- 旧版归档：`_v36_expect_rev3.1_2026-11-29.json`，11,151 B，SHA256 `67c76749e6925ea419ef7ab9c52a9c90d8745b66a7916dcf8f02481eca086885`。
- 分布：30 条 **S11 / P6 / U13**；13 条裁决集 **S2 / P3 / U8**。
- 评分：`score_rev3.2/AG1|AG2|AG3/`；汇总 `score_rev3.2/_aggregate.md`。
  - AG1、AG2：**27/30 · κ 0.8477**；13 条 **13/13 · 1.0**；anchors13 11/13 · 0.6829。
  - AG3：**26/30 · κ 0.7993**；13 条 **13/13 · 1.0**；anchors13 11/13 · 0.6829。
  - 剩余不一致：06、12、23；AG3 另加 27。
- 05 裁决记录：`adjudication_13_sp_final.json` 的 05 行改为 `final_label=unsupported`、`final_step=1`、`basis=D1`、`owner_override=true`；`adjudication_13_sp_final.md` 同步。
- 决策材料：`followup/decisions/v36_decision_pack_2026-11-30.md` / `.json`；审验：`docs/.../AUDIT_v36_closeout_2026-11-30.md`。

### 14.3 评分器兼容

`score_calibration30_v2.py` 的基准版本门槛已从只接受 `rev3.1` 扩为 `rev3.1` / `rev3.2`；其余过线口径不变（context κ ≥0.6、D1 三例 3/3、cannot ≤8）。`REPRO_MANIFEST_v36.md` 已同步新基准哈希与 rev3.2 复算预期。

---

## 15. 种子预注册草案与页图补齐（2026-11-30）

> 范围：只动种子 draft 与新增审读材料；不改冻结基准、key、规则/SOP、三份 r3 作答、v3.5 gate、P8。未 commit。

### 15.1 页图

- `shots_all/` 已渲染 12 篇、49 个 anchor 页（150 dpi，0 错误）；60/60 anchor 的 `shot_file` 与 `page` 对应，table 型 3/3 覆盖。
- `SEED-03-E5` 的 VITS Table 5 已补 p.14 页图；`shots/` 旧 6 张副本保留。
- `seeds.json` 已写入 `visual_coverage` 与逐条 `shot_file`；回滚点 `seeds_before_shots_2026-11-30.json`。

### 15.2 G1/G3/G5 建议默认（待签字）

| 项 | 建议 | 状态 |
|---|---|---|
| G1 | AI 全文预标 → owner 逐条复核签字；争议条才上第三仲裁；未复核标 `ai_draft`，不进 gold | **已签**（2026-11-30 默认） |
| G3 | 60 条 anchor context κ ≥0.60；D1=0；cannot ≤8；论文级不混入；table/digit/claim/裁决子集单独报告 | **已签**（2026-11-30 默认） |
| G5 | table 型 100% 对应原始页图；digit 优先页图；缺图 table 降 B、不进 gold | **已签**（2026-11-30 默认） |

G2/G4/G6/G7 仍 pending；签字前不得称 seed gold 已完成。

### 15.3 产物

- `followup/seeds/seed_preregistration_draft.json`（7,413 B，SHA256 `58036ef002ae8ac5491ddd5a78f97c8d98a680681fae83e3307db06c955b89d9`）
- `followup/seeds/seed_preregistration.md`（3,292 B，SHA256 `f25ccb24480b0fd906c929e945c6784c151fde17171aaafd42851ef5d7b9de4b`）
- `followup/seeds/seed_gold_task_60.json`（60 条空白骨架，label 全 null）
- `followup/seeds/seed_review.html`（60 卡、49 页图、全文/PDF 链接、筛选、预标导出）
- `followup/seeds/seeds.json` 更新为 86,213 B，SHA256 `31b5120e7e98f8514db1374ca657515501f46ad20fcc4165206baff9d8b60674`。

### 15.4 边界

本批状态为 `owner_signed_g1_g3_g5`；G2/G4/G6/G7 仍 pending。未做 AI 预标、未产出 seed gold、未冻结 claim；未 commit。

---

## 16. 60 条 seed 的 AI 全文预标与三份比对（2026-11-30）

> 依据 G1（`owner_signed_g1_g3_g5`）启动；三份预标互相隔离，且均未读取 rev3.2 基准、裁决记录、旧轮 30 条作答。未改冻结基准/key/规则/SOP/三份 r30 作答/v3.5 gate/P8；未 commit。

### 16.1 三份预标

| 标注者 | 条数 | S | P | U | cannot | 全文读到 EOF | `full_text_read_confirmed` |
|---|---:|---:|---:|---:|---:|---|---|
| AG1 | 60 | 56 | 4 | 0 | 0 | 12/12 篇 | 60/60 |
| AG2 | 60 | 59 | 0 | 1 | 0 | 12/12 篇 | 60/60 |
| AG3 | 60 | 55 | 5 | 0 | 0 | 12/12 篇 | 60/60 |

- 三份 `ids_match_task=true`、claim 与骨架 `claim_draft` 逐字一致；evidence 有 6 处属于 PDF 连字符/句号/小标题前缀的**规范化微差**（内容未改，签字时以骨架 `anchor_text` 为准）。
- 三份均记录 12 篇 `reading_log`（字符数=按 UTF-8 解码后的字符数，不等于文件字节数，差值为多字节符号所致，非遗漏）。

### 16.2 一致性（三种度量并列）

| 度量 | AG1-AG2 | AG1-AG3 | AG2-AG3 | 三份整体 |
|---|---:|---:|---:|---:|
| 一致率 | 93.3%（56/60） | 95.0%（57/60） | 91.7%（55/60） | 三方全一致 54/60（90.0%） |
| Cohen κ | 0.1892 | 0.6400 | 0.1549 | Fleiss κ 0.3681 |
| PABAK | 0.8667 | 0.9000 | 0.8333 | — |
| Gwet AC1 | 0.9315 | 0.9476 | 0.9139 | — |

分组（单独报告）：digit 31/33（93.9%）、claim 21/24（87.5%）、table 2/3（66.7%）。cannot_determine 0/8；D1 命中 0。

### 16.3 关键结论：κ 悖论，不是判断不一致

180 个标签中 **170 个 supported**（P 9、U 1），期望一致率 Pe 高达 0.86–0.92，Cohen κ 被压到 0.15–0.64；prevalence 校正后 AC1 ≥0.91、PABAK ≥0.83。**本批不能凭低 κ 判“AI 判断不一致”，也不能凭 93% 一致率判“标注可靠”。** G3 的 `kappa_min=0.6` 未指定度量：按 Cohen κ 判 FAIL、按 AC1/PABAK 判 PASS，**度量口径待 owner 裁定**，不得单方面换度量凑门槛。

### 16.4 6 条 2-1 分歧（AI consensus 已给多数票，待 G4 裁决）

| 条目 | AG1/AG2/AG3 | consensus | 分歧点一句话 |
|---|---|---|---|
| SEED-02-E5 | P/S/P | P | 范围收窄（D3）：低层特征 vs 低层+最高层多级融合 |
| SEED-03-E5 | P/U/P | P | 正文 -0.270 与所引 Table 5 的 -0.262 不一致（D2），该判 partial 还是 unsupported |
| SEED-04-E5 | P/S/S | S | Fig.10 中 pouring 的 0.74 实为 IoU、coverage 属 spreading（D2），证据句统称 coverage 是否算指标归属出入 |
| SEED-05-E5 | S/S/P | S | 基线 NGCF 与 “same experimental setting” 被省略（D5）是否降级 |
| SEED-12-C3 | P/S/P | P | evidence 的 “training data size” 被改写为 “training choices”（D3）是否范围放大 |
| SEED-12-D4 | S/S/P | S | BERTBASE 基线在 evidence 中的分句归属被错位（D5）是否降级 |

### 16.5 性质与限制（必须随结果一起说）

- **AI consensus ≠ gold**：60 条全部仍为 `ai_draft`；G1 要求 owner 逐条复核签字，6 条分歧走 G4 仲裁（附完整原文 + 原始页图）。
- **三份不是三个独立人类标注者**：同族模型 + 同一套规则 + 同批论文，54/60 全一致要按此归因；不得宣称 HUMAN_BLIND 或跨标注者稳定性。
- **本批作为校准集偏易（near-ceiling）**：170/180 supported，缺乏 partial/unsupported/cannot 张力，难以区分标注水平。下一批需提高 anchor 难度（数字错位、范围收窄/放大、基线省略、跨句拼接、方向反转）或提高非 S 锚点比例。
- 不得用 κ 反向修改标签（G1 禁止项）。

### 16.6 产物

- `followup/seeds/ai_prelabels/AG1.json`（84,666 B）、`AG2.json`（107,006 B）、`AG3.json`（91,261 B）+ 三份 `AGx_reading_log.md`
- `followup/seeds/ai_prelabels/comparison.md`（36,426 B）/ `comparison.json`（239,547 B）
- `followup/seeds/ai_prelabels/seed_ai_review.html`（202,809 B，60 卡、三标签、分歧/一致/论文/类型筛选、页图灯箱、全文/PDF 链接）

### 16.7 边界

未生成 seed gold、未冻结 claim、未改 `seed_gold_task_60.json`（label 仍全 null）；G2/G4/G6/G7 仍 pending；未 commit。

---

## 17. owner 决定：G3 维持 κ / 本批判校准集无效；G4 owner 直裁（2026-11-30）

> 决定原文（不改写）：
> - DEC-6（G3）：「维持 κ，本批判『校准集无效』」
> - DEC-7（G4）：「你自己逐条裁，我只摆证据」
> 未改冻结基准/key/规则/SOP/三份 r30 作答/v3.5 gate/P8；未 commit。

### 17.1 DEC-6 的四条约束

1. 主指标维持 **Cohen κ**，不再讨论改用 AC1 或 PABAK；
2. 本批 60 条因 **170/180 为 S、near-ceiling**，判为**校准集无效（无判别力）**，既不判 PASS 也不判 FAIL，**不作为 gate 依据**；
3. AC1 0.9139–0.9476、PABAK 0.8333–0.9000 **只作诊断并列报告**；
4. gate **顺延到加难批次**，届时 prereg 须写明**主指标 = Cohen κ 与目标分布**。

### 17.2 这是「不改指标、改结论适用范围」，不是事后换指标

- G3 签署时主指标就是 Cohen κ，`kappa_min=0.6` 从未指定过 AC1/PABAK；本次决定**没有更换任何门槛值或度量**。
- 变的是**本批结果是否进入 gate**：因为 170/180 标签集中在 supported，Cohen κ（0.1892 / 0.6400 / 0.1549；Fleiss 0.3681）与 AC1/PABAK（≥0.83）大幅背离，属分布偏斜下的 κ 悖论——问题是**样本无判别力**，不是指标选错。
- 与「看到低 κ 后改用 AC1/PABAK 以求通过」的区别：**主指标未变、本批未判通过、也未判失败**。AC1/PABAK 仅在报告中并列陈列。

### 17.3 DEC-7 对 AI 的约束

- 6 条 2-1 分歧由 **owner 直接逐条裁定**；AI 只摆证据，**不得给推荐、不得给倾向性措辞**；
- 此前 `comparison.md/.json` 里的 AI consensus 多数票**降格为事实陈列**，不得作为结论；
- 本轮不使用第三仲裁人；裁决留痕 `owner_label` / `owner_reason` / `reviewed_at`。

### 17.4 落盘

- `followup/closeout/v36_closeout_decisions.json`：新增 `DEC-6`、`DEC-7`（status=accepted，含 `owner_verbatim` 原话），当前 7 条决定。
- `followup/seeds/seed_preregistration_draft.json` → **doc_version 2**：`supersedes` 记 v1（7,413 B / `58036ef0…955b89d9`）；`decisions.G3.owner_resolution` 记四条约束与 `batch_verdict=calibration_set_invalid`；`decisions.G4` 置 `signed`；`signoff` 改为 signed=G1/G3/G4/G5、pending=G2/G6/G7。
- `followup/seeds/seed_preregistration.md` → **v2**：新增修订记录表与「为什么"不改指标"却要改结论」一节。

### 17.5 后续

- 60 条复核与 6 条争议的证据板、裁决入口统一在 `followup/seeds/review/owner_review_console.html`。
- G2/G6/G7 建议默认值同页给出，只列取舍不推荐。
- 下一批加难度（数字错位、范围收窄/放大、基线省略、跨句拼接、方向反转），prereg 先写主指标与目标分布，再开 gate。

### 17.6 2026-12-01 owner 确认（DEC-8）

- **G4 已确认**：保持 `signed`，`ai_role = evidence_only_no_recommendation`、`third_arbiter = not_used_for_this_batch` 有效，不回退 pending（owner 原话：「确认」）。
- **复核方案已生效**：必核 8 条（3 条 table ∪ 6 条 2-1 分歧，去重）+ 随机抽样 12 条 = **20 条**；其余 **40 条** 标 `ai_draft`、不进 gold。导出 `seed_gold_60_filled.json` 时 `reviewed` / `ai_draft` 分列，manifest 注明 20/40。
- **G1 已修订（G1-amend-1）**：原兜底「至少 20% 随机 + 100% table/digit 逐条」与本方案冲突，已显式留痕不改写原句——table 仍 **100%（3/3）**，digit 改为随必核子集覆盖、不再强制 33 条全量；**guard**：若本批日后要用于数字类回归或对外发布 gold，必须先补标 digit 33 条才能升级定性。
- 冲突未静默处理：`seed_preregistration_draft.json` 的 `decisions.G1.amendments[0]` 记录 `original` / `amended` / `rationale` / `guard` / `conflict_noted` 五项；`v36_closeout_decisions.json` 新增 DEC-8（含 `conflict_disclosed`）。

---

## 18. gold(partial) 产出与 6 条直裁结果（2026-12-01）

> 触发：owner 在控制台完成 20 条复核（13:10 收尾）并按草稿导出 filled / manifest。未改冻结文件、未动 v3.5 gate / P8、未 commit。

### 18.1 结果分布

| 组 | 条数 | 内容 |
|---|---|---|
| reviewed | **19** | S 17 / P 2 / U 0；按类型 digit 8 / claim 9 / table 2 |
| abstained | **1** | SEED-03-E5（table）—— 论文内部矛盾，owner 不标 |
| ai_draft | **40** | 不进 gold |
| 改判 | **2** | SEED-02-E5 partial→supported；SEED-05-E5 supported→partial |

定性由 `ai_draft` 升 **`gold(partial)`**，仅覆盖这 19 条，不外推到 60 条或产品。G1-amend-1 的 guard 原样有效。

### 18.2 6 条 G4 直裁

SEED-02-E5→supported、SEED-04-E5→supported、SEED-05-E5→partial、SEED-12-C3→partial、SEED-12-D4→supported、SEED-03-E5→弃权。台账：`seeds/review/seed_adjudications_6.json`。

### 18.3 owner vs AI（19 条，诊断）

一致率 **0.8947**、Cohen κ **0.4412**；AG1 0.8421 / 0.3133、AG2 0.8947 / **0.0000**、AG3 0.8947 / 0.6122。

**κ 悖论第三次出现**：AG2 一致率 89.5% 而 κ=0，19 条里 17 条为 S，边际分布把 κ 压死。按 DEC-6 只作诊断并列，**不得引为 gate 依据**，也不因 κ 低而回改任何标签。

### 18.4 两处口径纠正（保留）

1. `changed_from_ai` 改为 `label` 与 `consensus_fact` 实时比较；SEED-06-D4 的 sticky 误记 `true` 已改 `false`，原值留在 `changed_flag_sticky`。
2. 导出新增 `owner_abstained` 状态与 `abstained_items`，`counts` 三分（reviewed / abstained / ai_draft）。

### 18.5 论文级缺陷（单列）

SEED-03-E5 不是标注分歧，而是**论文自身数据不一致**：正文写 VCTK CMOS `−0.270`，其所引 Table 5 行内为 `−0.262`（差 0.008，四舍五入不能补齐）。owner 原话：「不标，这种问题判断为论文本身问题，作为补充即可」。此类记 `paper_level_defect`，不进 gold、不计入一致性分子分母。后续批次应在种子筛选阶段先做一次表格-正文数值一致性抽查。

## 19. 加难批次（hardbatch）Phase 1–3 完成，prereg 待 owner 冻结（2026-12-01）

> 触发：owner 签署 G2/G6/G7（DEC-10）并裁决加难批次语料为新抓 12 篇（DEC-11）；按 superpowers 工作流落 spec/plan 后多 agent 执行。未预标、未评分、未代签；冻结基准/规则/SOP/三份 r3 作答/seed 批产物/v3.5 gate/P8 全部未动。

### 19.1 前置落盘

- prereg 升 **v3**（`seeds/seed_preregistration_draft.json`，18,530 B / SHA256 `958d1d60e112770be240187dad91c3fbc153ba080a1ff4f540b38da21902b805`）：七项 gate 全部 signed；G2=允许轻微抽取改写（六不变+数字逐字冻结+owner 终审）、G6=同一 work 单一版本、G7=seed 60 条只作校准参考集不混池。
- 签字台账 `seeds/review/g2_g6_g7_signoff.json`（2,102 B / `1418df6fe0a848a7d7c304368f35c9e88075645f9829e63235cc09df3b5afbba`）；裁决台账增至 **11 条**（`followup/closeout/v36_closeout_decisions.json`，28,084 B / `4ff560df7c09e742d1dabb4499cb440a2ed03de60f118796345bc26242b99df1`）。
- spec/plan：`docs/superpowers/specs/2026-12-01-v36-hardbatch-design.md`、`docs/superpowers/plans/2026-12-01-v36-hardbatch.md`（commit `23bddcd`）。

### 19.2 Phase 1–3 结果（工作目录 `calibration/v2/followup/hardbatch/`）

- **语料**：候选池 226，选定 12 篇新 arXiv OA 论文（P01–P12），三路去重零碰撞（排除源 71 条登记）；12/12 A 档（chars_read==chars_total）；G6 登记 12/12；表格-正文一致性抽查 36/36 consistent，paper_level_defect=0（§18.5 教训已前置）。
- **60 条 anchor**：对照 24 + 扰动 36（digit_shift 8 / scope_narrow 4 / scope_widen 4 / baseline_omit 8 / splice 6 / reverse 6），每篇 2+3；type digit 31 / claim 23 / table 6；每条单一扰动。
- **设计意图分布** S26/P18/U16（目标 S24/P18/U18 ±4 内）；Pe_target=0.340000、Pe_design=1256/3600≈0.348889（对照 seed 批 0.86–0.92，κ 判别空间恢复）。预期方向非 gold，实际以 owner 复核为准。
- **客观校验**：`_work/verify_hard60.py` 全局 PASS，blockers=0；warnings=61 均定性（60 条 PNG dpi 元数据偏离，几何尺寸核验通过；1 条 HB-09-A3 裸字母 U 为 HMDB51→UCF101 域缩写误报）。主 agent 抽样回读 3 条核实；HB-07-A2 对照改写 diff 漏登已修正复验。
- **页图**：60/60 anchor 对应（39 张唯一 150 dpi 整页 PNG，同页共享），table 型 6/6。
- **prereg 草案**：`prereg/hardbatch_preregistration_draft.json`（20,174 B / `61cbe0773cd36a9ac176a9ccb06f450aba7ef87422665ab9e86528669766ef54`）/ `.md`（13,436 B / `d59b61678e86e55c0fa5bcd3c34f2e0a78bda17eb435e8318cb6a45bc7b28351`）；审读页 `prereg/hardbatch_prereg_review.html`（32,775,501 B / `9b03f987b1679bff33d1802a1480d78b28e4b6b11b97be02259dfb589aa62171`）。全量 277 文件指纹见 `hardbatch/manifest.json`（51,746 B / `ff8dfddf23dff8d4a0fd6ad7739c70dd2b016e27fd85a2fee026348a9eabee94`）。

### 19.3 门槛口径（prereg 草案，待冻结）

主指标 Cohen κ（DEC-6 不变）；主门槛=每代理 vs owner-gold 60 条 κ≥0.60，三代理都须过；两两 κ+Fleiss 并列（执行稳定性）；D1-unsupported 漏判=0；每代理 cannot≤8；AC1/PABAK 仅诊断；分组单独报告。gold 默认全量 60 复核；gold 若 S>32 或 Pe>0.60 照 DEC-6 重新定性，不换指标。

### 19.4 待 owner 四项（未决，AI 不得代签）

1. prereg 冻结（含配比/分布/门槛 + **G2 适用性解释**：扰动 anchor 为显式登记的对抗构造，不适用 G2 数字/方向冻结，ledger 逐条留痕）；
2. HB-07-A2 对照改写终审（`Partial-RES [53]` → 描述性指称，保留或改回）；
3. claim 冻结方式（审读页逐条过目 / 终审 diff 清单后一次冻结）；
4. gold 复核方案（默认全量 60 / 最小方案：扰动全核+对照抽样，κ 只在 reviewed 子集计）。

**未冻结不得进入 Phase 4（三代理隔离预标）。** 轻量 diff 终审页由执行 agent 补备中。

### 19.5 边界

- `reports/` 不入 git：hardbatch 全部产物以 manifest.json 体量+SHA256 为换机交接依据（§16.3 警告同样适用）。
- 12 篇语料 arXiv ID：2609.33589 / 2609.33855 / 2611.03097 / 2610.15092 / 2611.05799 / 2609.19592 / 2407.02389（ECCV 2024）/ 2611.13595 / 2607.24611（ACM MM 2026）/ 2610.41143 / 2611.40371 / 2609.15066（v2 技术报告）；许可均 arXiv 默认 perpetual non-exclusive license，只登记不分发。
- 同族模型高收敛不得表述为独立人类标注者一致；AI 预标/consensus 不是 gold。
- **补记（同日）**：新增轻量 claim diff 终审页 `prereg/hardbatch_claim_diff_review.html`（146,343 B / `3741e8b5…cf8b528c`）；完整版审读页补 60 锚点重生成（32,776,341 B / `1d0f37af…4b081249`）；manifest 重跑 285 文件（53,024 B / `36947a32…745a323d`）。§19.2 旧指纹留痕不回改，最新以 manifest 为准（handover §17.5）。

## 20. 加难批次 Phase 4–6：预标、gold 定稿与评分，gate=FAIL（D1）（2026-12-02）

> 触发：DEC-12 prereg 冻结 + DEC-13 claim 冻结（2026-12-01）→ 三代理隔离预标 → owner 全量 60 条 gold 复核（DEC-14）→ DEC-6 触发裁决维持资格（DEC-15）→ vs-gold 评分。总 gate **FAIL**：κ 三代理全过，D1 硬门槛 AG2/AG3 各漏判 1 条（HB-02-A5/T60）。D1 集合裁决与 FAIL 处置留 owner，AI 未代决。冻结基准/规则/SOP/r3 作答/seed 批/v3.5 gate/P8 未动。

### 20.1 Phase 4 预标与执行稳定性

- 匿名 T01–T60（seed 20261201），映射保密 `_work/bundle_id_map.json`；输入剥离版 `bundle/hard60_input_bundle.json`（27,815 B / `1a9a2ba6…`）。
- AG1 S37/P4/U19、AG2 S39/P4/U17、AG3 S37/P5/U18；cannot 全 0；blockers=0；全文通读独立复算一致。
- 两两 κ 0.8350/0.9679/0.8362；Fleiss κ 0.8803（Po 0.9389/Pe 0.4893）；AC1 0.9264/PABAK 0.8778 仅诊断。票型 3-0=55、2-1=4（T08/T13/T26/T32）、三票各异=1（T60）。
- 独立性：哈希互异；notes 相似度均值 0.38–0.58、最大 0.8586；禁读扫描 forbidden=0、跨代理=0。同族模型高收敛≠独立人类标注者一致。

### 20.2 Phase 5 gold 定稿（DEC-14/15）

- owner 控制台全量 60 复核 + 5 直裁，导出 2026-12-01T16:09:04.741Z。接收首跑 REJECT（HB-01-A4 reason 空）→ owner 聊天选定「同 AG，数字逐项成立」→ 主 agent 逐字补入 + amendments 留痕（`_work/supplement_hb01a4_reason.py`，等效 DEC-10 聊天签署口径）→ accept=True。补正后包 144,305 B / `04f369cf…9961ae4c`。
- 分布 **S33/P7/U20**，Pe=0.427222。5 直裁：HB-04-A4 P / HB-10-A3 P / HB-05-A4 U / HB-09-A4 S / HB-02-A5 U（理由逐字见 gold 包）。owner 改判三方全一致 4 条：HB-02-A4 U / HB-03-A3 P / HB-03-A4 P / HB-12-A4 P。
- **DEC-15**：S33>32 超阈 1 条触发 DEC-6 条件；owner 裁决「维持本批 gate 资格」；Pe 0.427<0.60；不换指标。分布时点 2：S33、P7 均带外（目标 S24/P18/U18±4），如实记录与裁决并列。
- 死链缺陷：三审读页 href 原指 `../shots/`（不存在），实际在 `anchors/shots/`；就地修复 120 处、180 链接 missing=0；源头脚本 rel_png 缺 anchors 段已修（§20.4）。
- 落盘：gold ledger 定稿 135,680 B / `700e3f04…`；prereg `prereg_frozen_claim_frozen_gold_signed`（29,428 B / `910ace0e…`）；台账 15 条（38,944 B / `70a4c8ed…`）。

### 20.3 Phase 6 评分与 gate（FAIL）

| 代理 | κ（≥0.60） | D1 漏判（=0） | cannot（≤8） | 判定 |
|---|---|---|---|---|
| AG1 | 0.8782 过 | 0 过 | 0 | PASS |
| AG2 | 0.7224 过 | **1** 未过 | 0 | **FAIL** |
| AG3 | 0.8488 过 | **1** 未过 | 0 | **FAIL** |

- **D1 集合 7→10 条裁决（翻转点）**：先例口径为预枚举已知 D1 集合（按锚点性质，非 gold 理由字面扫描）。纳入 T36/HB-08-A3（direction_reverse）、T57/HB-12-A5（D1/2b）、**T60/HB-02-A5**（ledger 2b/step3 语境错位；owner 直裁理由「拼接导致意思改变」＝命题错位读法）。AG2(S)/AG3(P) 各漏判 1 → FAIL。
- 敏感性：7 条集合则 D1 全 0（初判 PASS）；10 条翻转。依据 gold 原文 + ledger + r3 先例，非结果导向。**集合裁决留 owner 复核。**
- 先例（L254）：「若出现 D1 实体错，说明全文预读/fact card 没被真正执行；先修流程，不调门槛。」处置属 owner 决策点。
- 分组：table 1.0；digit 0.9355；claim AG2 0.6957 偏弱；control 1.0；perturbed 0.8889/0.7500/0.8611；AG2 baseline_omit 4/8、scope_widen 1/4 偏弱。诊断：AC1 0.9176/0.8146/0.8970、PABAK 0.8667/0.7000/0.8333；全 gold-U 漏判 AG1 1/AG2 3/AG3 2（非 gate）。
- 报告：`score/score_hard60.json`（21,801 B / `8e61042c…`）、`hardbatch_score_report.html`（34,414 B / `99e937bd…`）、`score_hard60_summary.md`（8,635 B / `7673760f…`）。评分器 `_work/score_hard60.py` 新建，rev3.2 与旧评分器未动。

### 20.4 防复发与 manifest

- `build_review_html.py`（18,722 B / `ebf0c76f…`）、`phase5_build_gold_console.py`（23,911 B / `b1982335…`）rel_png 补 anchors 段，py_compile 通过，未重生成页面。
- manifest **372 文件**：66,511 B / `bcf9b1f3…eb2d625c`；manifest.md 49,699 B / `db1ea72b…dce2f1ac`。最新指纹以本 manifest 为准。

### 20.5 待 owner 与边界

- 待决：①D1 10 条集合复核（尤其 HB-02-A5）；②gate FAIL 处置（先修流程不调门槛）。owner「继续，修复通过」（2026-12-02）＝死链修复验证通过 + 封板指令，**不构成①②裁决**。
- 背景遗留：seed claim 逐字冻结开放（G2 终审）；G1-amend-1 digit 33 条 guard 有效；CAL2-12/23 未动。
- hardbatch 产物在 `reports/`（.gitignore），换机以 manifest 整包交接；hard60.json（`be0b3c5c…`）/ledger 逐字未动为版本锚。

### 20.6 补记（同日，DEC-16/17 定谳与流程修复）

- owner 定谳（2026-12-02 聊天选项原文）：DEC-16「确认 10 条集合，FAIL 定谳」、DEC-17「先修流程，不调门槛」。gate=FAIL 最终结论，不翻案不换指标；§20.5 两项待决关闭。
- closeout 17 条（47,555 B / `b05e858e…ae0d10`）；prereg 状态 `prereg_frozen_claim_frozen_gold_signed_gate_final`，gate_final 决策点 result=FAIL / owner_confirmed=true / decisive_item=HB-02-A5 / d1_set_size=10 / include_misses={AG1:0,AG2:1,AG3:1}（JSON 35,864 B / `a659037e…`，MD 22,655 B / `7ddb8bf5…` §13.5）；score 三产物补定谳状态行、数值未改（JSON 22,625 B / `34e5e369…`、HTML 35,087 B / `814b955a…`、MD 9,178 B / `353ca6a6…`）。
- 流程修复（工具链层，SOP/规则/门槛未动）：DEF-01 步骤排序缺陷（AG2 numeric_only S / AG3 D5 省略 P，AG1 先命中 2b 判 U 对照）+ DEF-02 AG2 分组偏弱入档（`_work/process_defect_log.json/.md`）；guard `verify_process_guard.py`（12,881 B / `00210266…`）splice 6 条 gold=U 上 label≠U 且未显式处理 2b 即命中，只检测不改标签；本批检测留痕 FAIL 保留，**下一批起 blocker 级** + fact_card 跨句命题同一性接收要求；自检命中恰 AG2/AG3 HB-02-A5 两条、AG1 不命中（`process_guard_selfcheck.json/.md`）；修复说明 `process_fix_note.md`（4,417 B / `ddab0ab7…`）。先例脚本路径误写已更正为 `reports/p3c-human-blind-v35/score_calibration30_v2.py`（2 处波及，L254 引文未动）。
- manifest 380 文件（67,771 B / `45a73c23…5201459`；md 50,599 B / `127bf4d4…`）。hard60/ledger/answers/gold 哈希本轮前后不变；未重评分、未翻案、未代签。

### 20.7 补记（同日，DEF-03 维度覆盖缺口修补·DEC-17 第二步）

- DEF-02 由「仅事实入档」升级为可执行提示级核查。逐条诊断（36 单元格 0 偏差）：baseline_omit（gold S5/P3）HB-03-A4 三家全 S 漏 D5、HB-04-A4/HB-10-A3 仅 AG2 判 S、HB-09-A4 AG2 反向降级 P、HB-01-A4/HB-06-A4/HB-07-A5/HB-11-A3 合法 S；scope_widen（gold U2/S1/P1）HB-02-A4、HB-12-A4 三家全 S、HB-05-A4 AG2 判 P、HB-11-A5 合法 S。
- DEF-03 入档（`_work/process_defect_log.json` 8,975 B / `87bec017…`、`.md` 6,692 B / `af531931…`，DEF-01/02 未动）：**两维存在合法 S，只能 warning/advisory，不得 blocker、不得强制降级、不得据此调门槛**。
- guard 第二段（`verify_process_guard.py` 22,116 B / `e56dfc96…`；DEF-01 段保留）：baseline_omit 判 S 未处理基线维记 warning；scope_widen 判 S 未处理范围维记 warning；判 U/P 不报错，显式不降级理由不命中。实跑 warning 11 条（5+6；AG1 3 / AG2 5 / AG3 3），与预期 0 偏差；HB-09-A4 单列 reverse_overdowngrade_info、HB-05-A4 AG2 P 合法边界、HB-11-A5 合法 S 均不命中；自检 `process_guard_selfcheck.json`（54,669 B / `52755b66…`）/`.md`（14,556 B / `2853c8e8…`）matched 36/36。
- 严重度：本批留痕；下一批起为**接收材料完整性检查项（非 blocker）**，命中须附「为何不降级」说明，缺说明退回自补。`process_fix_note.md`（6,177 B / `02eec93c…`）§2.3、§5.2 第 5 项。
- **交接口径纠正**：manifest SHA256 含 `generated_at`，**不具跨次可复现性**；跨机交接以 `count=380` + 条目哈希为准，manifest 总哈希仅当次留痕。
- 边界：score 三产物/hard60/ledger/answers/gold 未变；未新增指标、gate=FAIL 不变、未改标签、未重评分。

## 21. H2（hardbatch2）复测批全链路：修流程后 D1 漏判归零，gate=PASS（2026-12-03）

### 21.1 这一批要回答什么

H1 经 DEC-16/17 定谳为 FAIL（D1 漏判 2 条），并确认缺陷 DEF-01（splice/2b 步骤排序）与 DEF-03（baseline_omit / scope_widen 维度覆盖）。H2 的目的是用**新语料、新锚点、同门槛、冻结口径**验证「先修流程、不调门槛」是否奏效，口径契约冻结在 `_work/CONTRACT_hardbatch2.md`。

### 21.2 设计与执行（Phase 0–3）

- 12 篇 A 档语料，逐篇 `chars_read == chars_total`；60 anchor（每篇 5 条）由三组并行构造，覆盖对照 24 / 扰动 36、六类扰动、三类 type。
- 合并首轮因 P10 同页引文重复被 blocker 拦下，改换对照条后全批去重 0 重复通过——**结构校验先于内容校验**这一顺序在本批再次被证明有效。
- 客观校验 PASS 后生成 prereg（含 60 条卡审读页、`known_warnings` 三条 P-AUROC 误报定性），owner 裁决「冻结，抽样」→ **DEC-18**：claim 抽样 20 条（seed 20261202，splice 6 条必含 + 分层配额）。
- anchor schema 审计发现 20 条（P05–P08）缺 `anchor_id`，根因是 B 组脚本只写 `id`。owner 选**方案 A**：文本层定点插入（整文件重序列化在 CRLF 口径下会差 2 字节，故禁用），+600 字节，三项自证全 True；同时修脚本、加 merge 断言、新增 schema 守护脚本 → **DEC-19**。

### 21.3 Phase 4 中断与续做（流程教训）

- 三个代理中途停止，分别只到 9 / 8 / 8 篇。续做时先在写入前取 53 文件快照（含哈希），再派隔离代理、只给自身缺失篇目，禁读其他代理目录，防止串味与覆盖。
- 首轮验收出 11 项 blocker，全部是机械性问题（fact card 字符计数偏大导致 read_ranges 越界、`evidence_np` 不在引文内、断词连字符）。**无一项涉及判定**；由各代理自补一次，主 agent 不代改。复跑三份全绿。
- 教训入库：**接收检查必须按 `Path.read_text(encoding='utf-8')` 口径计长**，否则 `chars_total` 与实长不一致会批量误判；快照应同时留副件，否则「reading_log 仅追加」只能靠哈希变化与声明说明，无法字节级证明。

### 21.4 gold 终局（DEC-21）

- owner 指令「空白的是unsupported，其他填support，理由可以不要」→ 29 条空白补为 U（其中 `HB2-12-A5`=U）、其余 28 条为 S；合并终稿 **S32 / P7 / U21 / cannot 0**。
- 校验：60 键与锚点集合逐一相等、`hard60_sha256` 相符、label 枚举合法、export 与终稿零冲突、非空理由 31/60。
- 锁定件 + 台账落盘，DEC-21 入 closeout（20→21，前 20 条逐字节未变）。**理由豁免是 owner 明示，覆盖率只报「60/60 标签，31/60 书面理由」。**

### 21.5 结果

| 代理 | κ | Po | Pe | 一致 | D1 漏判 | cannot | 结论 |
|---|---:|---:|---:|---:|---:|---:|:---:|
| AG1 | 0.7143 | 0.8333 | 0.4167 | 50/60 | 0 | 0 | 过 |
| AG2 | 0.6427 | 0.7833 | 0.3936 | 47/60 | 0 | 0 | 过 |
| AG3 | 0.6744 | 0.8000 | 0.3858 | 48/60 | 0 | 0 | 过 |

- **gate = PASS**：κ≥0.60 三代理均过、D1=0、cannot≤8。
- D1 交集 11 条（12 个预锁候选中 `HB2-07-A5` 因 gold=P 排除），三代理全部判 U。
- **DEC-6 未触发**：原文为 `S > 32`，gold S=32 未越界；Pe 三口径 0.34 / 0.4206 / 0.3858–0.4167 均 ≤0.60。只记录事实，未重定性。
- 诊断：AC1 0.6950–0.7654、PABAK 0.5667–0.6667；论文簇 CI 下限 AG2 0.5560 低于 0.60（小簇不确定度提示）；**P 类召回是短板（0.4286–0.5714）**。

### 21.6 与 H1 的可比与不可比

- 可比：同一 κ≥0.60 主门槛、同一 D1 定义、同一 cannot 上限、同一分组报告方式。
- 不可比：语料与锚点全换、gold 分布不同（H2 为 S32/P7/U21，H1 为 10 条 D1 集合口径）、gold 理由覆盖仅 31/60。
- 因此「D1 漏判从 2 降到 0」只能表述为**本批观察到流程修复有效**，不能外推为普适结论；H1 的 FAIL 结论不因本批 PASS 而推翻。

### 21.7 产物

`score/score_hard60.json`（28,392 B / `05154fa3…`）、`score/score_hard60_summary.md`（6,858 B / `857ed9fc…`）、`score/hardbatch2_score_report.html`（11,552 B / `489c5b3e…`）、`review/hardbatch2_gold_locked.json`（9,515 B / `c3b98cfa…`）、`review/hardbatch2_gold_ledger.json`（15,440 B / `80633e16…`）、closeout 21 条（60,074 B / `b36ae3f6…`）。复现：`_work/score_hardbatch2.py`、`_work/build_score_docs.py`、`_work/build_manifest.py`。

### 21.8 边界

未改 SOP / 规则 / 门槛；未改 anchors、三份 answers、gold 终稿；未 git commit。对外表述须同时给出门槛口径、gold 来源（owner 单方裁决）与 P 类召回短板。
