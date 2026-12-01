# v3.6 遗留三项收口 · 审验记录

> 日期：2026-11-30。审验对象：`reports/p3c-human-blind-v35/calibration/v2/followup/closeout/v36_closeout_three_items.md`、`v36_closeout_decisions.json`、`seeds/seeds.json` 与 16 张页图。
> 边界：本轮只审验，不改冻结基准、key、三份 r3 作答、规则/SOP、v3.5 gate 或 P8；未 commit。
> 提交状态（2026-12-01 补记）：文中「未 commit」均为当时状态；2026-12-01 已提交 `008fd8c`（handover §16）。

## 0. 审验结论

**数值可复现，但两个前提没有闭合，暂不宜按「包甲」一次性改 4 条基准。**

1. **CAL2-05 的 D1 尚未裁决**：p.24 明写评估对象是 **StarCoderBase** 的检查点，claim 写 **StarCoder**；论文定义 StarCoder = StarCoderBase 在 Python 上微调后的模型。若按规则第 1 步严格同对象，05 是 D1 → `unsupported`（step 1），不是 step 3 的“范围降级”。这会让方案 A 的结论仍为 U，但**理由要改**；同时**方案 B-窄不能成立**，因为它保留 P。
2. **D5 不是“从未定义”**：规则 §0.5 已把 D5 定义为“条件、代价、trade-off、基线限定被省略”。真正没写死的是**“并列贡献/组件被省略算不算 D5”**。06/24 的 D4/D5 分歧是规则文本缺口，不是基准标签错误；在补这条之前，不能把 06/24 的 P 作为定案。
3. **“五个参考在 U 一侧”有伪重复风险**：v1 与 rev3.1 都源自同一用户，retest 是 evidence-only 诊断列，llm3/r3 是同一模型家族。不能把 5 个条目当作 5 张独立选票；05 的裁决应以原文和规则为先，不以票数或 κ 提升为先。
4. **包甲把 4 条 retained 标签一起改，再用 κ 上升证明其正确，存在 gold-fitting 风险**。κ 只能作结果，不能作修改基准的理由；四条应逐条独立裁决，再做一次复算。
5. **种子清单的“全 A”只对文本层成立**：12 篇 txt/PDF 齐全、1,258/1,258 句可定位、60 条 anchor 与旧 12 篇全文前缀 0 碰撞，这些都已复核。但 6/12 篇没有现成页图；3 条 table 型 anchor 中 1 条页码错配（SEED-03-E5）。按“表格/图表 claim 要原始页图”的口径，视觉层不是 60/60 A。

---

## 1. 独立复算：报告数字全部对上

用 Python 直接读取 `_v36_expect_rev3.json`、`agents30_r3/AG*/CAL2_answers.json` 与 13 条裁决键，重算 agreement / κ；不依赖报告的模拟输出。

| 场景 | AG1 | AG2 | AG3 |
|---|---|---|---|
| 现状 rev3.1（30 条） | 24/30 · 0.6954 | 24/30 · 0.6954 | 23/30 · 0.6482 |
| 现状 rev3.1（13 条） | 12/13 · 0.8660 | 12/13 · 0.8660 | 12/13 · 0.8660 |
| 方案 A：05→U（30 条） | 25/30 · 0.7449 | 25/30 · 0.7449 | 24/30 · 0.6980 |
| 方案 A：05→U（13 条） | 13/13 · 1.0000 | 13/13 · 1.0000 | 13/13 · 1.0000 |
| B-窄：05 重标 P（30 条） | 25/30 · 0.7487 | 25/30 · 0.7487 | 24/30 · 0.7015 |
| 包甲：02→S、05→U、06/24→P（30 条） | 28/30 · 0.8990 | 28/30 · 0.8990 | 27/30 · 0.8497 |
| 包乙：仅 02→S（30 条） | 25/30 · 0.7462 | 25/30 · 0.7462 | 24/30 · 0.6990 |

D1 三例（HB-036/043/054）三份均 3/3 `unsupported`；cannot_determine 均为 0；三份 r3 的 canonical gate 均为 PASS。上述数字与报告一致。

---

## 2. CAL2-05：报告结论 U 可成立，但理由不完整

### 2.1 页图核对

`followup/cal2_05/shots/HB-080_p24.png` 的红框句：

> “We evaluate the performance of **StarCoderBase** at several training checkpoints after every 200B tokens seen out of the total 1000B.”

同一页的 Figure 2 讨论也是 StarCoderBase 的 pass@1 曲线。claim 的主语是 **StarCoder**。

论文摘要定义：

> “We fine-tuned StarCoderBase on 35B Python tokens, resulting in the creation of StarCoder.”

所以：
- 若规则第 1 步按“被测对象必须同一”严格读，05 命中 **D1**，`unsupported` 在 step 1 就成立；不需要第 3 步的“方向相反/范围”论证。
- 若把 StarCoder/StarCoderBase 视为同一模型族，05 才回到 step 3 的“子集方向反转 vs 范围放大”争议。

**审验结论**：报告在 §9.4 已提到“05 的潜在 D1 未裁”，但主建议仍按 step 3 处理，未把 D1 纳入方案选择。应先做这项裁决；否则 B-窄保留 P 的方案在 D1 成立时是错的。

### 2.2 记录内部矛盾已确认

`adjudication_13_sp_final.json` 的 CAL2-05：
- `user_notes`: `D5   claim缺失信息`
- `user_rule_step`: 空
- `final_label`: `partial`
- `final_step`: 3
- `derived_step`: 5
- `basis`: “范围降级 1 维”

同一缺陷在 D5/step5 与 D3/step3 之间没有对齐。报告指出的这一点成立；但这本身也说明：**在 D1 未裁之前，不应把 05 的 P 当作“可保留的合法基准”**。

### 2.3 方案 A 的额外代价

报告说方案 A 只动 1 条基准、κ 上升，这是真的；但它同时把一条 `retained user label` 改成 `owner_override`，并会改变 13 条子集分布（P4→P3、U7→U8）。这不是“无代价的纯技术修正”，必须按 owner override 留痕，并说明是 **D1 纠正**还是 **step 3 口径变更**。

---

## 3. 02/06/24：02 可 S；06/24 是规则缺口，不是基准错

### 3.1 CAL2-02

`calibration30_v2_sheet.csv` 的 claim/evidence 两侧都保留：
- “a sample of all passages”
- “proportional to the square root of the collection size”
- “to reduce memory consumption”
- k-means / BERT encoder / embeddings 的对象与动作一致。

规则 E8 的原文明确把 “sample of passages 的 embeddings” vs “embeddings over a sample of passages” 登记为 `supported`，并指到 CAL-22 / HB-009。**02→S 有规则原文支撑**；若 owner 坚持 P，必须补登唯一降级维度与原文锚点，报告这一点正确。

### 3.2 CAL2-06 / 24

页图核对：
- `CAL2-06...p7_table2.png`：Table 2 的 LARGE LV-60k 为 **1.8/3.3**；正文 5.2 明说 “our approach achieves WER 1.8/3.3 ... on the full Librispeech benchmark”。这是**全框架**结果，不是单一预训练目标的结果；Table 4 是 reduced-setup 消融。报告对 06 的 D4 判断有原文依据。
- `CAL2-24...p7_table1.png`：Table 1 的 MLM+ITM 71.40 → ITC+... 73.29；14M 的 2.37% 是相对 VILLA 的整体增益（Table 4：73.67→76.04）。报告对 24 的“组件贡献被抬为唯一机制”判断有原文依据。

但 **D5 的现有定义只覆盖“条件、代价、trade-off、基线限定”**，没有说“并列贡献/组件省略”也计 D5。因此：
- 06 的“标注数据微调被省略”可以读作 D5 条件；
- 24 的“ITC 之外的 MLM/ITM/MoD/14M 被省略”更像并列贡献，规则没有明文。
报告说“D5 在 v3.6 里从未写清”并不准确；准确说法是：**D5 已定义，但“并列贡献”是否纳入 D5 未定义**。这需要规则文本先补，而不是先改基准。

---

## 4. 种子清单：文本层复核通过，视觉层不是全 A

独立核验 `followup/seeds/seeds.json`：

| 检查 | 结果 |
|---|---|
| 12 篇 `text_path` 存在 | 12/12 |
| 12 篇 `sha256` 与文件一致 | 12/12 |
| 60 条 anchor `local_hit=true` / `tier=A` | 60/60 |
| 12 篇候选句总数 / 命中 | 1,258 / 1,258（100%） |
| 60 条 anchor 对旧 12 篇全文 90 字符前缀碰撞 | 0 |
| 类型分布 | digit 33 / claim 24 / table 3 |
| digit-bearing | 37 |
| 页图降档 | SEED-03-E5（VITS Table 5 在 p.14，现成页图 p.6） |

**但“论文级 A 档 12/12”不等于“视觉审验 A 档 12/12”**：12 篇里只有 6 篇各有 1 张现成页图；6 篇无页图。3 条 table 型 anchor 中，2 条页图匹配，1 条降档。按用户“表格/图表类 claim 优先原始页面截图”的口径，视觉层应单列，不能把 60 条全标成可截图审验。

G1（gold 归属）、G3（门槛与 anchor 是否计入 κ）、G5（图表页图覆盖要求）仍未拍板；G2/G4/G6/G7 也未定。种子清单可进入预注册讨论，但不能直接开跑。

---

## 5. 页图与资产核对

- 16 张 PNG 全部存在（合计 6.2 MB）；已抽看 05 p.24、06 p.7 Table 2、24 p.7 Table 1、02 p.5，引文与数字与报告一致。
- `v36_closeout_three_items.html` 存在（110,541 B）；`v36_closeout_decisions.json` 状态为 `pending_owner`。
- 报告的 §7 截图索引与文件路径一致；未发现缺图或错页（SEED-03-E5 的降档已如实标注）。

---

## 6. 审验建议（不是决定）

1. **先裁 CAL2-05 的 D1**：回 p.24 与论文摘要确认 StarCoder/StarCoderBase 是否按同一对象处理。若 D1 成立，05 走 `unsupported`（step 1），按 D1 记录，不要再用 step 3/范围叙事；B-窄作废。若不成立，再在 A 与 B-窄之间选，且必须先把 05 的 D5/step5 与 D3/step3 统一。
2. **补 D5 规则文本**：明确“并列贡献/组件省略”是否计 D5；在此之前不要定 06/24 的 P/U。02 可按 E8 走 S，或由 owner 补登 P 的唯一维度。
3. **不要把包甲当一次“开关”**：它是 4 条独立 owner override。逐条给理由、逐条留痕，再复算 κ；κ 上升只作为结果披露，不作为修改基准的论据。
4. **种子清单分层**：文本层 A（12/60）可进预注册；视觉层另行统计（6 篇有页图、1 条 table 降档）。先拍 G1/G3/G5，再谈冻结。
5. **若要验证泛化**：改完 05/02/06/24 后，另开一批未参与本次裁决的 held-out 条目复测；不要在同一批 30 条上反复调参后宣称 gate 通过。

---

## 7. 审验时未做（2026-11-30 落盘前）

- 未改 `_v36_expect_rev3.json`、key、三份 r3 作答、规则/SOP、v3.5 gate、P8 状态。
- 未 commit。
- 未对 05 的 D1 作最终裁决；未补 D5 的“并列贡献”条款；未冻结种子清单。

## 8. 审验后补充（2026-11-30 决策包）

进一步按规则原文逐条拆开后，06 与 24 不是同一种缺口，不能合并成“D4 单维 vs D5 单列”一个开关：

- **06 的 D5 是现行定义内的条件省略**：evidence 明写 “the final model is fine-tuned on the labeled data”；claim 把量化对比目标抬为“产生 1.8/3.3 的唯一机制”。D4 + D5 两维 → 按 §0.5 应 `unsupported`。**基准 U 是对的，三代理 P 漏了 D5**。不需要扩 D5。
- **24 才是 D5 的定义缺口**：claim 把 ITC 抬为产生 2.37% 的唯一机制；上下文显示 MLM/ITM/MoD/14M 等并列贡献，但 §0.5 D5 只写条件、代价、trade-off、基线限定，没有写“并列贡献/组件”。按规则原文，24 只能计 D4 一处 → `partial`。若 owner 要维持 U，必须先扩 D5，不能先改标签。
- 因此，包甲“06→P、24→P”不成立：06→P 与 D5 条件冲突；24→P 只在 D5 窄定义下成立，而包甲没有把这条写进规则。
- 规则原文候选（05→U / 02→S / 24→P，06 维持 U）已用 canonical scorer 复算：AG1/AG2 27/30 · κ **0.8477**，AG3 26/30 · κ **0.7993**，13 条裁决子集 13/13 · 1.0。详见 `reports/p3c-human-blind-v35/calibration/v2/followup/decisions/v36_decision_pack_2026-11-30.md`。

**落盘（2026-11-30）**：owner 回复“按原文”，已把上述候选写入 **rev3.2-context-2026-11-30**；旧版归档 `_v36_expect_rev3.1_2026-11-29.json`。05 裁决记录改为 `unsupported / step 1 / D1`；canonical scorer 已接受 rev3.2 版本号并重跑，结果与候选一致。未 commit。

## 9. 种子页图补充（2026-11-30）

- §5 的“6 篇无页图、SEED-03-E5 降档”是补充前状态；现已渲染 12 篇、49 个 anchor 页（150 dpi，0 错误），60/60 anchor 有对应页图，table 型 3/3 覆盖。
- `SEED-03-E5` 的 VITS Table 5 已补 p.14；`seeds.json` 已写入 `visual_coverage`，旧 `shots/` 保留。
- 状态：`owner_signed_g1_g3_g5`（owner 2026-11-30 回复“默认”）；G2/G4/G6/G7 仍 pending；未做 AI 预标，未产出 seed gold，未 commit。

---

## 10. 审验：60 条 AI 全文预标的独立复核（2026-11-30）

> 审验人视角：主 Agent 独立复算，不依赖三份预标或比对报告的结论。审验对象 `followup/seeds/ai_prelabels/AG1|AG2|AG3.json`、`comparison.md/.json`、`seed_ai_review.html`。

### 10.1 复算结果（与比对报告一致）

| 指标 | 我复算 | 比对报告 | 判定 |
|---|---|---|---|
| 一致率 AG1-AG2 / AG1-AG3 / AG2-AG3 | 93.3% / 95.0% / 91.7% | 同 | 一致 |
| 三方全一致 | 54/60 | 54/60 | 一致 |
| Cohen κ | 0.1892 / 0.6400 / 0.1549 | 同 | 一致 |
| Fleiss κ | 0.3681 | 0.3681 | 一致 |
| PABAK | 0.8667 / 0.9000 / 0.8333 | 同 | 一致 |
| Gwet AC1 | 0.9315 / 0.9476 / 0.9139 | 同 | 一致 |
| 分组一致 | digit 31/33、claim 21/24、table 2/3 | 同 | 一致 |
| cannot / D1 | 0 / 0 | 0 / 0 | 一致 |

### 10.2 独立发现

1. **claim 无漂移**：三份 60 条 `claim` 与骨架 `claim_draft` 逐字相同；页码全部一致。
2. **evidence 有 6 处规范化微差**：AG1 3 处、AG3 3 处，均为 PDF 换行连字符合并（path- way→pathway、vo- cabulary→vocabulary、hyperparam- eters→hyperparameters）、补句号、去掉小标题前缀（SEED-04-D4 的 “Visual observation conditioning: ”）。语义未变，但严格说不是逐字；**owner 签字时应以骨架 `anchor_text` 为准**。
3. **reading_log 的 chars ≠ 文件字节数**：三份记录的是 UTF-8 解码后的字符数（如 DETR 66,271 vs 字节 66,612），差值来自多字节符号，不是漏读；12 篇 `read_to_eof=true` 全部为真。
4. **AG2 过程叙述里出现过一次错误论文名（“AlphaFold2”）**，但其 `reading_log` 是正确 12 篇、60 条 rationale 无该词，判定为过程叙述笔误，不影响产物；已在 §16.5 以「同族模型、非独立人类标注者」提示。
5. **κ 悖论成立**：180 标签中 170 为 supported，Pe 0.86–0.92；低 κ 是分布偏斜导致，不是标注者分歧。G3 的 `kappa_min=0.6` 未指定度量，**必须由 owner 裁定主指标**，不得先换度量再说通过。
6. **HTML 抽查**：202,809 B、单文件、`http(s)://` 0 处；60 卡、仅分歧 6、仅一致 54、partial 共识 3、12 篇各 5、类型 33/24/3；灯箱与 file:// 全文/PDF 链接可点。

### 10.3 结论

预标产物可作为 **owner 复核输入**；数字与比对报告一致，无 gold 化表述。作为**校准集**，本批难度偏低（170/180 supported），不宜用来区分标注水平——建议下一批加难度后再用门槛判定。

### 10.4 未做

- 未生成 seed gold、未冻结 claim、未改 `seed_gold_task_60.json`（label 全 null）。
- 未改冻结基准/key/规则/SOP/三份 r30 作答/v3.5 gate/P8；未 commit。

---

## 11. 审验：DEC-6 / DEC-7 落盘与预注册 v2（2026-11-30）

> 审验对象：`followup/closeout/v36_closeout_decisions.json`、`followup/seeds/seed_preregistration_draft.json`、`seed_preregistration.md`。审验方式：读文件、核字段、核哈希，不依赖作者叙述。

### 11.1 字段核对

| 检查项 | 结果 |
|---|---|
| `v36_closeout_decisions.json` 含 DEC-1…DEC-7 | 通过（7 条，顺序连续） |
| DEC-6 `status` / `accepted_value` | `accepted` / 「维持 κ，本批判『校准集无效』」（与 owner 原话逐字一致） |
| DEC-7 `status` / `accepted_value` | `accepted` / 「你自己逐条裁，我只摆证据」 |
| DEC-6 `scope_of_change` / `not_a_metric_swap` | 两字段均写明「指标未变、变的是本批是否进 gate」；`metric_change=false` 落在 prereg `decisions.G3.owner_resolution` |
| prereg JSON `doc_version` | 2；`supersedes.sha256` = v1 的 `58036ef0…955b89d9` |
| prereg JSON `decisions.G3` | 保留 `kappa_min=0.6`、`main_metric=Cohen kappa`、`ac1_pabak_role=diagnostic_only` |
| prereg JSON `batch_verdict` | `calibration_set_invalid`（在 `decisions.G3.owner_resolution` 内，附 `batch_verdict_meaning`：既不判 PASS 也不判 FAIL，不作 gate 依据） |
| prereg JSON `decisions.G4.status` | `signed`，policy 含 `ai_role=evidence_only_no_recommendation` |
| prereg JSON `signoff` | signed = G1/G3/G4/G5；pending = G2/G6/G7 |
| prereg MD | 已升 v2，含修订记录表与「不改指标却改结论」说明 |

### 11.2 需要提请 owner 注意的两点

1. **G4 的状态变化**：G4 原为 pending，本轮按 DEC-7 置为 `signed`（裁决人=owner、AI 只摆证据、不用第三仲裁）。若 owner 认为 G4 尚未正式签署，只需把该字段改回 pending，不影响其他口径。
2. **闸门时点**：DEC-6 把 gate 顺延到加难批次，因此本批 60 条**不再产生 PASS/FAIL 结论**；此前报告中任何“接近门槛/未达门槛”的表述都不应再被引用为结果。

### 11.3 未做

- 未改 `_v36_expect_rev3.json`、key、三份 r30 作答、规则/SOP、v3.5 gate、P8；未改三份 AG 预标与 comparison；未 commit。
- 未替 owner 裁 6 条分歧，也未在任何新产物中给出推荐标签。

### 11.4 2026-12-01 补充审验：DEC-8 / G1-amend-1

- **G4 已确认**：保持 `signed`，未回退 pending（`third_arbiter = not_used_for_this_batch` 仍有效）。
- **复核方案已生效**：必核 8 + 抽样 12 = 20 条，其余 40 条 `ai_draft`；导出分列 `reviewed` / `ai_draft`，manifest 注明 20/40。
- **G1 已修订（含 guard）**：`decisions.G1.amendments[0] = G1-amend-1`，`original` 保留「100% table/digit 逐条」，`amended` 为 table 100%（3/3）+ digit 随必核子集；guard 为「用于数字类回归或对外发布 gold 前必须补标 digit 33 条」。原 fallback 句未被删改，冲突以留痕方式处理。
- 核验：冲突两条同时存在且可对读（原句 + amend），不存在「原句被覆盖却无记录」的情况。

---

## 12. 审验：gold(partial) 与 6 条直裁（2026-12-01）

> 审验对象：`review/seed_gold_60_filled.json`、`review/seed_gold_60_manifest.json`、`review/seed_adjudications_6.json`、`seeds/seed_preregistration_draft.json`。方式：读文件、重算统计、核哈希。

### 12.1 文件核对

| 检查项 | 结果 |
|---|---|
| `seed_gold_60_filled.json` | 204,335 B · `d564a12acbe7b56963d6bb717b3efb6ff1b19b78731748599c5cc2952218209c`（与交付声明一致） |
| `seed_gold_60_manifest.json` | 26,287 B · `d48cd39586e682d01e8f33b5979513f8dc027c535fb3c1bac23eb2d622bfc234`（一致） |
| `counts` 三分 | total 60 / reviewed 19 / abstained 1 / ai_draft 40；by_type digit 33 · claim 24 · table 3 |
| 数组长度 | `reviewed_items` 19、`abstained_items` 1、`ai_draft_items` 40、`items` 60 |
| 6 条归属 | 5 条 in reviewed、1 条 in abstained（SEED-03-E5），无遗漏、无重复 |
| changed | 2 条（02-E5、05-E5）；SEED-06-D4 `changed_from_ai=false` 且 `changed_flag_sticky=true` |

### 12.2 统计重算（独立复算，非引用）

用 `reviewed_items` 的 `label` 与 `consensus_fact` / 三票重算 Cohen κ（多类别、无加权）：owner vs 共识 0.8947 / 0.4412；vs AG1 0.8421 / 0.3133；vs AG2 0.8947 / 0.0000；vs AG3 0.8947 / 0.6122 —— **与 manifest 的 `owner_vs_ai` 完全一致**，说明导出文件的统计未被手改。

### 12.3 需要留意的三点

1. **κ 悖论第三次出现**：19 条中 17 条 S，AG2 κ=0 而一致率 89.5%。这是分布问题，不是标注质量骤降；按 DEC-6 只作诊断。
2. **弃权不计入分母**：19 是 κ 与一致率的 n；若把 03-E5 算成 U 或 P，四个 κ 都会变，因此弃权必须单列，不能默默补一个标签。
3. **manifest 的 `signoff` 是「待正式签」**：`signed_at=2026-12-01`、`requires_formal_sign=true`，依据是 owner 在对话中确认完成；若要作为对外凭据，需在控制台重导一次带签名的 manifest。

### 12.4 未做

- 未改任何冻结文件、未改三份 AG 预标、未动 v3.5 gate / P8、未 commit。
- 未替 owner 补 SEED-03-E5 的标签；未把 κ 用于任何通过/不通过判定。
