# v3.5 复核与 v3.6 边界治理 · 运行逻辑

> 记录 2026-11-22 至 2026-11-29 这条工作线的实际运行顺序、关键判断与状态边界。
> 目标读者：后续接手 v3.6 的人。本文只写“怎么跑、为什么这样跑、跑到哪”，不复制规则全文。
> 规则正文见 `BOUNDARY_RULES_v36_final.md`；人类决策见 `human_decision.md` HD-046。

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

## 6. 13 条 AI 验证：启动后在 60% 收口

按“三代理独立 + 各自读完全文 + 交 fact card”启动 13 条 context 版验证：10 篇论文、共 1,016,243 字符，三代理各自分块通读。

- 进度到 **60%** 时，用户要求本轮快速收口；任务被停止。
- 已落盘：AG3 的 `ADJ13_answers.json`（13/13）+ 10 张 fact card + reading log；AG1/AG2 未完成。
- **未评分、未纳入任何结论**；不能据此说规则“可复现”或“不可复现”。

---

## 7. 当前状态

| 项 | 状态 |
|---|---|
| v3.5 canonical gold | `labels_llm_tri_agent_v35_effective.json`，39/13/28，`effective=true`；附 `reproducibility_probe`（19/30、κ 0.4608） |
| v3.5 gate | 不变；PASS 为历史记录，不回写 |
| v3.6 规则 | `BOUNDARY_RULES_v36_final.md`（v3.6-final，2026-11-29） |
| 13 条人工裁决 | 完成，U7/P4/S2；`adjudication_13_sp_final.md` |
| rev3.1 基准 | 完成；30 条对 retest 22/30、κ 0.5789 |
| 13 条 AI 验证 | 收口于 60%，仅 AG3 落盘；不纳入结论 |
| 30 条全量重跑 | 未启动 |
| v3.6 新批次 | 未启动；缺 12 篇新论文 + 60 anchor 的种子清单 |
| git | 本轮文档更新不 commit |

---

## 8. 未完成与下一步

1. **30 条全量重跑**：用 v3.6-final + 三代理全文预读，检验 30 条能否稳定到 κ ≥ 0.6、D1 错误 = 0；这是 v3.6 能不能开新批次的前置。
2. **13 条验证补齐**：AG1/AG2 未完成；若要复用，需补读完 10 篇并各自交 fact card，不能拿半程结果充数。
3. **12 篇新论文 + 60 anchor**：本地无带文本候选池；`p3c_expand/inventory.json` 只有计数，v34 `candidates_dump.txt` 是已用论文句库。需先建种子清单，再谈预注册。
4. **预注册**：门槛（context κ ≥ 0.6、已知 D1 三例 3/3 `unsupported`、cannot_determine ≤ 8）、基准版本（rev3.1）、降级计数口径，都必须在新批次开跑前冻结；旧 retest 只作诊断列，不参与过线。
5. **v3.5 gold 的取用**：只按显式路径引用；不得表述为“可复现的人工审验”或 `HUMAN_BLIND`。

---

## 9. 复现入口

规则、SOP、评分器在 `docs/`（随仓库走）；冻结输入仍放在 `reports/`（git 忽略，需显式提供或复制）：

```text
规则：docs/evaluation/p3c_heldout_v35/v36_protocol/BOUNDARY_RULES_v36_final.md
SOP：docs/evaluation/p3c_heldout_v35/v36_protocol/AI_ANNOTATION_SOP_v36.md
评分：docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py
30 条校准键：reports/p3c-human-blind-v35/calibration/v2/calibration30_v2_key.json
rev3.1 基准：reports/p3c-human-blind-v35/calibration/v2/_v36_expect_rev3.json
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

评分器只对 **context rev3.1** 判过线：κ ≥ 0.6、已知 D1 三例 3/3 `unsupported`、`cannot_determine ≤ 8`；对 retest 只输出诊断列。缺基准、缺 `sheet_sha256`、缺 `paper_read`/`fact_card`、作答不全时直接报错。
输入哈希见 `REPRO_MANIFEST_v36.md`。

---

## 10. 边界声明

- 13 条是**定向难例**，不是随机样本，不能估计 prevalence。
- 13 条记录是“用户标签 + owner 采纳 AI 裁决”，不是纯人工盲标；不能替代 2 人 `HUMAN_BLIND` 门禁。
- 三代理高一致 ≠ 正确：同一模型家族有共享先验；13 条验证又未完成，不能据此升级任何 gate。
- 本轮只改文档与 reports 产物，不改 v3.5 gate、不改 P8 状态、不 commit。
