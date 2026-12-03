# v3.6 执行性验证交接（2026-11-29）

> 一条线：把 v3.6-final 边界规则从“文档定稿”推进到“三代理可稳定执行”的实证判定。
> 上游状态文档：`docs/evaluation/p3c_heldout_v35/v36_protocol/RUN_LOGIC_v36.md`（§6–§8、§11 已按本轮更新）。
> 本轮最初**未 commit**；2026-12-01 已提交 `008fd8c`（见 §16）。v3.5 gate 与 P8 状态始终未改。

## 1. 本轮做完的两件未完成工作

| 未完成项（上一轮遗留） | 本轮结果 |
|---|---|
| 13 条 context 验证只到 60%（AG1/AG2 未落 `ADJ13_answers.json`） | 补齐：AG1/AG2 各 13/13，AG3 做第二次独立判定；三份各 **12/13**、κ **0.866** |
| 30 条全量重跑未启动 | 完成（r3）：三代理全部 **PASS** |

## 2. 门槛判定（预注册口径：只认 rev3.1 context 基准）

| 代理 | 分布 S/P/U | 30 条一致 | κ | D1 三例 | cannot | 判定 |
|---|---|---|---:|---|---|---|
| AG1 | 9/9/12 | 24/30 | 0.6954 | 0 错 | 0 | PASS |
| AG2 | 9/9/12 | 24/30 | 0.6954 | 0 错 | 0 | PASS |
| AG3 | 9/10/11 | 23/30 | 0.6482 | 0 错 | 0 | PASS |

三项门槛（κ ≥ 0.6；HB-036/043/054 全 `unsupported`；`cannot_determine` ≤ 8）全部满足。
对照：旧轮 r2（evidence-only 口径）同评分器为 FAIL（0.4872 / 0.5812 / 0.5745，AG1 另有 1 个 D1 错）。

## 3. 13 条定向验证

- 三代理各 12/13、κ 0.866；唯一共同漏项 `CAL2-05`（三方 `unsupported`，rev3.1 `partial`）。
- 这是**规则与基准的口径冲突**：规则第 3 步写“evidence 明确相反 → unsupported”，owner 当时裁 `partial`。
- AG3 两次独立判定 12/13 一致（κ 0.866），唯一变化也是 `CAL2-05`——说明分歧稳定、可定位。

## 4. 与基准不一致的条目（待 owner 复核）

- 三方一致偏离：`CAL2-02`（基准 P / 代理 S）、`CAL2-05`（P / U）、`CAL2-06`（U / P）、`CAL2-12`（S / P）、`CAL2-23`（S / P）、`CAL2-24`（U / P）。
- 单代理分歧：`CAL2-27`（AG1/AG2 `unsupported`、AG3 `partial`）。
- 其中 `CAL2-12`/`CAL2-23` 与 RUN_LOGIC §12 已记录的人类“范围放大漏判”方向一致；其余 4 条没有既有裁决，需 owner 逐条看报告里的 notes 原文再定。

## 5. 独立性审计（对外表述前必读）

- fact card：三份 12/12 哈希互不相同，无共享。
- notes 文本相似度均值：AG1–AG2 0.54、AG1–AG3 0.50、AG2–AG3 0.45。
- 但 **AG1/AG2 30 条标签完全相同**；AG1–AG3 与 AG2–AG3 各 29/30（唯一分歧 CAL2-27）。
- 两代理均书面声明未读对方目录、未交换标签；路径清单与设计一致，未发现跨代理读取痕迹。
- 结论口径：这是同族模型 + 确定化规则造成的高收敛，**不能**表述为“三个独立标注者的一致率”，也不能宣称 `HUMAN_BLIND`。

## 6. 方法披露（必须随结果一起说）

- 本轮 fact card 与整篇通读**延续 2026-11-28 上一轮**（12 篇、逐篇 `chars_read == chars_total`），本轮为定向复核 + 逐条判读，**不是全新盲读**。
- 输入包 `agents30_r3/_input/items30_bundle.json` 不含任何标签/gold；三代理只看规则、SOP、bundle、全文与自己目录。
- `claim_np` / `evidence_np` 逐字子串、`evidence_quote` 全文命中、`partial` 唯一维度、`rule_step` 1–6 均由 `_verify_r3.py` 客观校验，三份 blockers=0。

## 7. 产物与复现入口

```text
作答：reports/p3c-human-blind-v35/calibration/v2/agents30_r3/AG1|AG2|AG3/
      ├─ CAL2_answers.json（30）
      ├─ ADJ13_answers.json（13）
      ├─ fact_cards/（12 张 json）
      ├─ reading_log_carried_2026-11-28.md + reading_log_r3.md
      └─ selfcheck.md / progress.md
评分：.../calibration/v2/score_r3/AG1|AG2|AG3/calibration30_v2_score.json
汇总：.../calibration/v2/_r3_aggregate.json / _r3_aggregate.md
报告：.../calibration/v2/v36_r3_context_retest_summary.md
      .../calibration/v2/v36_r3_context_retest.html（单文件交互版）
      .../calibration/v2/v36_r3_deviations.json
      .../calibration/v2/v36_r3_deviation_shots.html（7 条偏离条目的证据页截图索引）
      .../calibration/v2/review_shots/（截图副本）
工具：.../calibration/v2/_prepare_r3_inputs.py、_verify_r3.py、_score_r3_round.py
```

复现（PowerShell，任意一份作答）：

```powershell
& 'D:\Anaconda\python.exe' D:\ResearchOS\docs\evaluation\p3c_heldout_v35\v36_protocol\score_calibration30_v2.py `
  --base D:\ResearchOS\reports\p3c-human-blind-v35 `
  --answers D:\ResearchOS\reports\p3c-human-blind-v35\calibration\v2\agents30_r3\AG2\CAL2_answers.json `
  --out-dir D:\ResearchOS\reports\p3c-human-blind-v35\calibration\v2\score_r3\AG2
```

## 8. 下一步（按优先级）

1. **`CAL2-05` 口径裁决（owner）**：改 rev3.1 为 `unsupported`，或给规则加“仅低资源语言的反向证据”例外。裁决前 13 条子集上限 12/13。
2. **复核 4 条无既有裁决的偏离**：CAL2-02、06、24（+05 同 1）。
3. **新批次前置**：12 篇新论文 + 60 anchor 的种子清单（本地无候选池，需先建清单再预注册）。
4. 预注册冻结：门槛、rev3.1、五维计数口径；旧 retest 只作诊断列。
5. v3.5 gold 只按显式路径引用；不得表述为可复现人工审验。

## 9. 边界声明

- 13 条是定向难例，不是随机样本，不能估 prevalence。
- rev3.1 是“用户标签 + owner 采纳 AI 裁决（6 条覆盖）”，非纯人工盲标。
- 三代理同为一家族模型实例；本轮结论只证明“规则可被稳定执行”，不证明“规则正确”。

---

## 10. 续：三项收口（同日第二轮，2026-11-29 晚）

> 全部为建议，裁决权在 owner。未改冻结基准/key/三份作答/规则/SOP，未改 v3.5 gate/P8，未 commit。
> 主报告：`reports/p3c-human-blind-v35/calibration/v2/followup/closeout/v36_closeout_three_items.md` / `.html` / `v36_closeout_decisions.json`。

### 10.1 做完的三项

1. **CAL2-05 冲突分析（不改结论，只给方案）**：冲突实质是规则第 3 步同句两个分叉 + §0.5 第 4 条「方向相反不参与计数」；5 个参考在 U、1 个 retained user label 在 P。隔离模拟：方案 A（05→U）AG1/2 25/30 · κ 0.7449、AG3 24/30 · 0.6980、13 条 13/13；B-窄（规则三条件例外 + 05 重标 P）κ 0.7487/0.7487/0.7015；B-宽按词面命中 17 条、会误伤 D1 与 2b 题，不建议。建议 A、备选 B-窄。
2. **02/06/24 回原文复核（待 owner 复核）**：02 → `supported`（step 1，E8 定型例，基准 partial 无可指认维度）；06 → `partial`（step 4，D4）；24 → `partial`（step 4，D4）。06/24 若把并列条件省略单列 D5 则回到 U——这与 05 记录里 D5/step5 ↔ D3/step3 的矛盾同源。附 7 张原始页截图（3 冻结副本 + 4 新渲染 Table 页）。
3. **种子清单（draft，未冻结）**：12 篇全 A 档、PDF 齐全；1,258 条候选句前缀命中 100%；60 条 anchor（digit 33/claim 24/table 3，实质数字 37）与旧语料 0 碰撞；1 条可视性降档（SEED-03-E5）。预注册缺 G1/G3/G5 三项 owner 拍板。

### 10.2 关键新结论：四项只依赖两个开关

- 开关 1「子集方向反转算 U 还是 P」→ 只决定 CAL2-05；
- 开关 2「并列条件/贡献省略是否单列 D5」→ 同时决定 CAL2-06 与 CAL2-24；
- CAL2-02 不依赖开关（基准记录缺维度）。
- 两个自洽包：**甲**（方向从严 + 计数从宽：02→S、05→U、06→P、24→P）→ AG1/2 28/30 · κ 0.8990、AG3 27/30 · 0.8497、13 条 13/13，剩余不一致只剩 12、23（+27）；**乙**（方向从宽 + 计数从严：仅 02→S）→ 25/30 · 0.7462、24/30 · 0.6990，剩 5–6 条。混合组合未模拟。

### 10.3 本轮到期的决定（按顺序）

DEC-1 CAL2-05（A / B-窄）→ DEC-2 CAL2-02（补维度 / 改 S）→ DEC-3 06·24 计数（D4 单维 / D5 单列）→ DEC-4 是否一次升版 → DEC-5 种子 G1/G3/G5。定案时顺手修 05 记录的 D5/step5 ↔ D3/step3 不一致；05 的潜在 D1（StarCoderBase vs StarCoder）另立条目复核。

### 10.4 边界

- 所有 κ 来自隔离模拟（临时 base 副本），不是已发生的正式评分；本报告不改基准也未宣称通过。
- 种子 60 条 claim 为草案、未经冻结，G1/G3/G5 未定前不进入校准。

---

## 11. 续：rev3.2 落盘（2026-11-30）

> owner 回复“按原文”，接受规则原文口径。已改基准与 05 裁决记录；未改规则/SOP，未升 v3.7，未 commit。

### 11.1 落盘内容

| 条目 | rev3.1 | rev3.2 | 依据 |
|---|---|---|---|
| CAL2-05 | partial | **unsupported**（step 1 / D1） | p.24 评估 StarCoderBase 检查点，claim 写 StarCoder；摘要定义 StarCoder = StarCoderBase 在 35B Python tokens 上微调 |
| CAL2-02 | partial | **supported**（step 1） | E8 定型例 |
| CAL2-24 | unsupported | **partial**（step 4 / D4） | D5 窄定义不覆盖并列贡献 |
| CAL2-06 | unsupported | **unsupported**（D4+D5） | 标注数据微调条件被省略；未动 |

- 基准：`_v36_expect_rev3.json` → `rev3.2-context-2026-11-30`，13,372 B，SHA256 `51c046046f24228f3f29be77521e1c8dba074e64c6c04647f7dac0fc9e7f3f68`。
- 旧版：`_v36_expect_rev3.1_2026-11-29.json`，11,151 B，SHA256 `67c76749e6925ea419ef7ab9c52a9c90d8745b66a7916dcf8f02481eca086885`。
- 05 裁决：`adjudication_13_sp_final.json` 改为 `final_label=unsupported`、`final_step=1`、`basis=D1`、`owner_override=true`；`adjudication_13_sp_final.md` 同步。
- 评分器：`score_calibration30_v2.py` 接受 rev3.1/rev3.2；`REPRO_MANIFEST_v36.md` 已同步新哈希。

### 11.2 复算

- AG1、AG2：**27/30 · κ 0.8477**；13 条 **13/13 · 1.0**；anchors13 11/13 · 0.6829。
- AG3：**26/30 · κ 0.7993**；13 条 **13/13 · 1.0**；anchors13 11/13 · 0.6829。
- 剩余不一致：06、12、23；AG3 另加 27。
- 汇总：`calibration/v2/score_rev3.2/_aggregate.md`。

### 11.3 仍未闭合

- 种子 G1/G3/G5 未签署；6 篇页图、SEED-03-E5 页码未补。
- 12、23 两条人类漏判未动；若要修，单独一轮。
- 未 commit。

---

## 12. 种子预注册草案与页图补齐（2026-11-30）

> 范围：只动种子 draft 与新增审读材料；不改冻结基准、key、规则/SOP、三份 r3 作答、v3.5 gate、P8。未 commit。

### 12.1 页图

- `shots_all/` 已渲染 12 篇、49 个 anchor 页（150 dpi，0 错误）；60/60 anchor 的 `shot_file` 与 `page` 对应，table 型 3/3 覆盖。
- `SEED-03-E5` 的 VITS Table 5 已补 p.14；旧 `shots/` 6 张副本保留；回滚点 `seeds_before_shots_2026-11-30.json`。

### 12.2 G1/G3/G5 已签默认（2026-11-30）

- **G1（已签）**：AI 全文预标 → owner 逐条复核签字；争议条才上第三仲裁；未复核标 `ai_draft`，不进 gold。
- **G3（已签）**：60 条 anchor context κ ≥0.60；D1=0；cannot ≤8；论文级不混入；table/digit/claim/裁决子集单独报告。
- **G5（已签）**：table 型 100% 对应原始页图；digit 优先页图；缺图 table 降 B、不进 gold。
- G2/G4/G6/G7 仍 pending；G1/G3/G5 已生效，AI 预标可启动；AI 预标仍不得直接称 gold。

### 12.3 产物

- `followup/seeds/seed_preregistration_draft.json`（7,413 B，SHA256 `58036ef002ae8ac5491ddd5a78f97c8d98a680681fae83e3307db06c955b89d9`）
- `followup/seeds/seed_preregistration.md`（3,292 B，SHA256 `f25ccb24480b0fd906c929e945c6784c151fde17171aaafd42851ef5d7b9de4b`）
- `followup/seeds/seed_gold_task_60.json`（60 条空白骨架，label 全 null）
- `followup/seeds/seed_review.html`（60 卡、49 页图、全文/PDF 链接、筛选、预标导出）
- `followup/seeds/seeds.json` 更新为 86,213 B，SHA256 `31b5120e7e98f8514db1374ca657515501f46ad20fcc4165206baff9d8b60674`。

### 12.4 边界

预注册状态为 `owner_signed_g1_g3_g5`；G2/G4/G6/G7 仍 pending。未做 AI 预标、未产出 seed gold、未冻结 claim；未 commit。


---

## 13. 续：60 条 seed 的 AI 全文预标（2026-11-30）

> 依据 G1（`owner_signed_g1_g3_g5`）。三份预标互相隔离，均未读 rev3.2 基准、裁决记录、旧轮 30 条作答。未改冻结基准/key/规则/SOP/三份 r30 作答/v3.5 gate/P8；未 commit。

### 13.1 做了什么

- 三个独立标注者 AG1/AG2/AG3，各对 60 条 seed anchor 做全文预标；每条先读该论文完整 `fulltext_path`（12 篇，44k–99k 字符；txt 为单行文件，按字符分块读到 EOF），再按 v3.6-final 规则五步判定。
- 标签限定四类：supported / partial / unsupported / cannot_determine；每条写 `label_step`、`dimensions`、`basis`、`rationale`（引用逐字原文 + 页码）。
- 输出 `seeds/ai_prelabels/AG1.json`、`AG2.json`、`AG3.json`（各 60 条）+ 三份 `AGx_reading_log.md`。

### 13.2 结果

| 标注者 | S | P | U | cannot | 全文 EOF |
|---|---:|---:|---:|---:|---|
| AG1 | 56 | 4 | 0 | 0 | 12/12 |
| AG2 | 59 | 0 | 1 | 0 | 12/12 |
| AG3 | 55 | 5 | 0 | 0 | 12/12 |

- 一致率：93.3% / 95.0% / 91.7%；三方全一致 **54/60（90.0%）**，6 条 2-1。
- Cohen κ：0.1892 / 0.6400 / 0.1549；Fleiss κ 0.3681。PABAK 0.8667/0.9000/0.8333；Gwet AC1 0.9315/0.9476/0.9139。
- 分组：digit 31/33、claim 21/24、table 2/3。cannot 0、D1 0。

### 13.3 关键判断：κ 悖论

170/180 个标签是 supported，Pe 0.86–0.92，Cohen κ 被 prevalence 压到 0.15–0.64；AC1/PABAK 校正后 ≥0.83。**G3 的 `kappa_min=0.6` 未指定度量：按 Cohen κ FAIL，按 AC1/PABAK PASS——度量口径需 owner 裁定，不许单方面换度量。** 同时本批作为校准集偏易（near-ceiling），下一批要加难度（数字错位、范围收窄/放大、基线省略、跨句拼接、方向反转）或提高非 S 锚点比例。

### 13.4 6 条分歧（待 G4）

SEED-02-E5（范围收窄 D3）、SEED-03-E5（正文 -0.270 vs Table 5 -0.262）、SEED-04-E5（pour 指标实为 IoU）、SEED-05-E5（NGCF 基线与同设置被省略）、SEED-12-C3（training data size→choices）、SEED-12-D4（BERTBASE 基线分句错位）。AI consensus 多数票已给：P 3 / S 3。

### 13.5 下一步

1. owner 逐条复核 60 条并签字（未签的仍为 `ai_draft`，不进 gold）；6 条按 G4 走第三仲裁。
2. 先裁定 G3 的度量口径（Cohen κ / AC1 / PABAK 主指标），再重算门槛。
3. 补 G2（claim 冻结）、G6（版本/许可）、G7（anchor 用途）签字。
4. 下一批 anchor 提高难度，避免 near-ceiling。

### 13.6 边界

AI consensus 不是 gold；同族模型高收敛不得表述为独立人类标注者一致；未 commit。

---

## 14. 续：G3 定性（校准集无效）与 G4 直裁落盘（2026-11-30）

> owner 决定原文：「维持 κ，本批判『校准集无效』」/「你自己逐条裁，我只摆证据」。未 commit，未改冻结文件。

### 14.1 决定要点

- **G3（DEC-6）**：主指标仍 **Cohen κ**（kappa_min 0.60 未变）；本批因 170/180 为 supported、near-ceiling，判**校准集无效（无判别力）**——不判 PASS 也不判 FAIL，**不作 gate 依据**；AC1 0.9139–0.9476、PABAK 0.8333–0.9000 仅诊断并列；gate 顺延到加难批次，届时 prereg 写明主指标与目标分布。
- **G4（DEC-7）**：6 条 2-1 分歧由 owner 直接逐条裁定；AI 只摆证据，不给推荐、不用倾向性措辞；consensus 只作事实陈列；不用第三仲裁人。

### 14.2 为什么这不是「事后换指标」

主指标签字时就是 Cohen κ，本次没有更换门槛或度量；变的是**本批结果是否进入 gate**。低 κ 来自分布偏斜（Pe 0.86–0.92）而非判断分歧，所以结论是「样本无判别力」，不是「换 AC1 让它通过」。

### 14.3 落盘清单

- `followup/closeout/v36_closeout_decisions.json`：DEC-6 / DEC-7（accepted，含 owner 原话）。
- `followup/seeds/seed_preregistration_draft.json`：doc_version 2，G3 `owner_resolution` + `batch_verdict`，G4 置 signed，signoff = signed G1/G3/G4/G5 / pending G2/G6/G7。
- `followup/seeds/seed_preregistration.md`：v2，含修订记录与「不改指标却改结论」说明。

### 14.4 下一步

1. 在 `followup/seeds/review/owner_review_console.html` 里逐条复核 60 条（未复核保持 `ai_draft`）。
2. 同页 6 条争议证据板逐条裁定 P/S/U，导出 JSON。
3. 签 G2/G6/G7（同页给建议默认值与取舍，不推荐）。
4. 下一批加难度后重开 gate（主指标 = Cohen κ，prereg 写目标分布）。

### 14.5 2026-12-01 确认与 G1 修订

- **G4 已确认**：保持 signed，不回退 pending。
- **复核方案已生效**：必核 8 + 抽样 12 = 20 条，其余 40 条 `ai_draft`；导出与 manifest 分列 20/40。
- **G1 已修订（含 guard）**：G1-amend-1 —— table 100%（3/3）不变，digit 随必核子集覆盖、不再强制 33 条；**若日后用于数字类回归或对外发布 gold，必须先补标 digit 33 条才能升级定性**。
- 下一步链路：判完 20 条 → 导出 `seed_gold_60_filled.json`（reviewed / ai_draft 分列）→ 签 manifest → 定性由 `ai_draft` 升 **`gold(partial)`**（仅覆盖 20 条）。

---

## 15. gold(partial) 收口（2026-12-01）

### 15.1 结果

19 reviewed（S 17 / P 2 / U 0）+ 1 abstained（SEED-03-E5）+ 40 ai_draft；改判 2 条（02-E5 P→S、05-E5 S→P）。定性 `gold(partial)`，仅覆盖 19 条。

### 15.2 owner vs AI（19 条，诊断）

一致率 0.8947、κ 0.4412；AG1 0.8421/0.3133、AG2 0.8947/0.0、AG3 0.8947/0.6122。**κ 悖论第三次出现**（17S/2P 边际），照 DEC-6 只作诊断、不作 gate。

### 15.3 6 条直裁

02-E5→S、04-E5→S、05-E5→P、12-C3→P、12-D4→S、03-E5→弃权。台账 `review/seed_adjudications_6.json`（8,158 B）。

### 15.4 论文级缺陷

SEED-03-E5：正文 `−0.270` vs Table 5 `−0.262` 自相矛盾，属论文自身问题，记 `paper_level_defect`，不进 gold。下一批种子筛选要加「表格-正文数值一致性」抽查。

### 15.5 下一步

1. 签 G2 / G6 / G7（控制台第 ④ 页，仍 pending）。
2. 设计加难批次：数字错位、范围收窄/放大、基线省略、跨句拼接、方向反转；prereg 先写主指标 = Cohen κ 与目标分布。
3. 若要对外发布 gold 或做数字类回归：先补标 digit 33 条（G1-amend-1 guard）。

---

## 16. 提交封板与当前状态（2026-12-01）

### 16.1 提交

- `008fd8c` — `docs(p3c-v36): land rev3.2 baseline, seed batch 60 and gold(partial)`
- 6 files changed, +1549 / −24。
- 自此，§14 与 §15 里所有「未 commit」的表述失效；正文按时间留痕，不回改旧句。

### 16.2 进了 git 的

| 文件 | 变更 |
|---|---|
| `v36_protocol/REPRO_MANIFEST_v36.md` | 基准换 rev3.2（13,372 B / `51c04604…`），旧 rev3.1 归档；评分器 12,185 B / `13f0a78d…`；补 rev3.2 复算预期（AG1 27/30 κ 0.8477、AG3 26/30 κ 0.7993、13 条 13/13） |
| `v36_protocol/score_calibration30_v2.py` | 版本闸接受 `rev3.1` / `rev3.2`，定义文案同步 |
| `v36_protocol/RUN_LOGIC_v36.md` | §14–§18（rev3.2 落盘、种子预注册与页图、G3/G4 定性、gold(partial)） |
| `v36_protocol/AUDIT_v36_closeout_2026-11-30.md` | 新增；§8–§12 独立复算与发现 |
| `docs/handover/2026-11-29-v36-execution-validation-handover.md` | 本文 |
| `docs/handover/2026-11-30-researchos-project-tour.html` | 新增；给同事的项目导览单页 |

### 16.3 没进 git 的（`reports/` 被 `.gitignore` 第 23 行忽略）

| 产物 | 体量 / 哈希 |
|---|---|
| `seeds/review/seed_gold_60_filled.json` | 204,335 B / `d564a12acbe7b56963d6bb717b3efb6ff1b19b78731748599c5cc2952218209c` |
| `seeds/review/seed_gold_60_manifest.json` | 26,287 B / `d48cd39586e682d01e8f33b5979513f8dc027c535fb3c1bac23eb2d622bfc234` |
| `seeds/review/seed_adjudications_6.json` | 8,158 B |
| `seeds/review/owner_review_console.html` / `gold_partial_results.html` / `.md` | 控制台与结果单 |
| `seeds/shots_all/` | 49 张 150 dpi 页图，约 20.4 MB |
| 基准、预注册、台账等 | `_v36_expect_rev3.json`、`seed_preregistration_draft.json`（v2）、`seeds.json` 等 |

**接手警告**：这些**不在 clone 里**。换机器或换人时要么整包拷贝 `reports/p3c-human-blind-v35`，要么按 `_work/` 里的脚本重跑生成；单看 git 会以为这批数据不存在。

### 16.4 当前状态

| 项 | 状态 | 备注 |
|---|---|---|
| 基准 | rev3.2（2026-11-30） | 已提交；评分器兼容 rev3.1/rev3.2 |
| 30 条校准 gate | PASS（v3.5 口径） | 未动；旧报告里「接近门槛」的说法不得再引为结果 |
| 60 条种子批 | `calibration_set_invalid` | 不作 gate；170/180 为 S，near-ceiling |
| 60 条 gold | `gold(partial)` 19 reviewed / 1 abstained / 40 ai_draft | 改判 2 条；digit 仅覆盖 8 条（G1-amend-1 guard） |
| 预注册 | G1/G3/G4/G5 已签；**G2/G6/G7 待签** | 控制台第 ④ 页可导出签署 JSON |
| P8 | 未动 | — |

### 16.5 接手第一件事

1. **签 G2/G6/G7**：claim 改写幅度与数字冻结、arXiv/会议版同一 work 认定、anchor 是否只作校准参考集；控制台第 ④ 页导出 `g2_g6_g7_signoff.json`。
2. **设计加难批次**：数字错位、范围收窄/放大、基线省略、跨句拼接、方向反转五类配比先写死；prereg 先定主指标 = Cohen κ 与目标分布（避免再次 near-ceiling）。
3. **对外或数字回归前**：补标 digit 33 条，才能把定性从 `gold(partial)` 升级（G1-amend-1 guard）。
---
## 17. 续：G2/G6/G7 签署与加难批次 Phase 1–3（2026-12-01 第二轮）
> owner 四项裁决落盘（DEC-10/DEC-11）；superpowers spec/plan 已提交（`23bddcd`）；多 agent 执行 Phase 1–3 完成并通过客观校验。**prereg 未冻结、未预标、未评分、未代签**；冻结基准/规则/SOP/三份 r3 作答/seed 批产物/v3.5 gate/P8 全部未动。
### 17.1 G2/G6/G7 签署（DEC-10）与语料裁决（DEC-11）
- owner 选项原文：G2=「允许轻微抽取改写」（六不变+数字单位逐字冻结+owner 终审）；G6=「认定同一 work，只留一个版本」（本地 PDF 首页为准）；G7=「只作校准参考集，不与 30 条混池」。加难批次语料=「新抓 12 篇论文」。
- prereg 升 **v3**：`seeds/seed_preregistration_draft.json`（18,530 B / SHA256 `958d1d60e112770be240187dad91c3fbc153ba080a1ff4f540b38da21902b805`），七项 gate 全签；`seeds/seed_preregistration.md` 同步 v3。
- 签字台账 `seeds/review/g2_g6_g7_signoff.json`（2,102 B / `1418df6fe0a848a7d7c304368f35c9e88075645f9829e63235cc09df3b5afbba`）；裁决台账 11 条（`followup/closeout/v36_closeout_decisions.json`，28,084 B / `4ff560df7c09e742d1dabb4499cb440a2ed03de60f118796345bc26242b99df1`）。
- **仍开放**：60 条 seed claim 的逐字冻结（G2 owner 终审）；G1-amend-1 guard 原样有效。
### 17.2 加难批次 Phase 1–3 结果（`calibration/v2/followup/hardbatch/`）
- 语料：候选池 226 → 选定 12 篇新 arXiv OA 论文，三路去重**零碰撞**；12/12 A 档；G6 登记 12/12；表格-正文一致性抽查 **36/36 consistent**（§15.4 教训前置），paper_level_defect=0。
- 60 条 anchor：对照 24 + 扰动 36（数字错位 8 / 范围收窄 4 / 范围放大 4 / 基线省略 8 / 跨句拼接 6 / 方向反转 6），每篇 2+3；digit 31 / claim 23 / table 6；每条单一扰动。
- 设计意图分布 **S26/P18/U16**（目标 S24/P18/U18 ±4 内）；Pe_design≈**0.3489**（seed 批 0.86–0.92 → κ 判别空间恢复）。预期方向非 gold。
- 客观校验全局 **PASS，blockers=0**；warnings=61 均定性（60 条 dpi 元数据偏离以几何核验为准；1 条域缩写误报）。页图 60/60（39 张唯一 150 dpi 整页），table 6/6。
- 核心指纹：`anchors/hard60.json` 56,750 B / `be0b3c5c…6942a235`；`anchors/perturbation_ledger.json` 67,054 B / `4cf396b2…7e4f5ae18`；`prereg/hardbatch_preregistration_draft.json` 20,174 B / `61cbe077…766ef54`；审读页 32,775,501 B / `9b03f987…aa62171`；全量 277 文件见 `hardbatch/manifest.json`（51,746 B / `ff8dfddf…8a9eabee94`）。
### 17.3 待 owner 四项（prereg 冻结点，AI 不得代签）
1. **prereg 冻结**：配比/目标分布/门槛 + G2 适用性解释（扰动 anchor 为显式登记的对抗构造，不适用 G2 数字/方向冻结，ledger 逐条留痕）+ splice 两段登记口径。
2. **HB-07-A2 对照改写终审**：`Partial-RES [53]` → 描述性指称，保留或改回。
3. **claim 冻结方式**：审读页逐条过目 / 终审 diff 清单后一次冻结（轻量 diff 页备料中）。
4. **gold 复核方案**：默认全量 60 / 最小方案（扰动全核+对照抽样，κ 只在 reviewed 子集计并写明覆盖率）。
**未冻结不得进入 Phase 4（三代理隔离预标）。** 门槛口径：主指标 Cohen κ≥0.60（每代理 vs owner-gold，三代理都须过）；D1 漏判=0；cannot≤8；AC1/PABAK 仅诊断；gold 若 S>32 或 Pe>0.60 照 DEC-6 重新定性，不换指标。
### 17.4 提交与边界
- `23bddcd` — spec/plan 两份设计文档（docs/superpowers/）。
- 本节与 RUN_LOGIC §19 随后续 docs 提交入库；hardbatch 全部产物在 `reports/`（.gitignore），**不在 clone 里**，换机以 manifest.json 体量+SHA256 整包交接（§16.3 警告适用）。
- 12 篇语料 arXiv ID 与许可登记见 RUN_LOGIC §19.5 / `corpus/selected12.json`；只登记不分发。
- 同族模型高收敛不得表述为独立人类标注者一致；AI 预标/consensus 不是 gold。
### 17.5 补记（同日，§17.2 指纹更新）
- 轻量 claim diff 终审页新增：`prereg/hardbatch_claim_diff_review.html`（146,343 B / SHA256 `3741e8b52d3efdd7507244e8e143a2461f89672a2786491d6c818d24cf8b528c`），60 卡纯文本、HB-07-A2 置顶中性并列、四项待决摘要、可跳转完整版对应卡。
- 完整版审读页补 60 个 id 锚点后重生成：32,776,341 B / `1d0f37afa9435e3438a1f2718b733b4bf6bb85feba2b4674e7ecaf214b081249`（§17.2 所记 32,775,501 B / `9b03f987…` 为锚点补齐前版本，留痕不回改）。
- manifest 重跑纳入新增脚本与自检产物，共 **285 文件**：53,024 B / `36947a32956d833d9070983bde2cda69e9e0e38ef75ab701fa746e47745a323d`（替代 §17.2 所记 277 文件版本）。最新指纹一律以本 manifest 为准。

---
## 18. 续：加难批次 Phase 4–6 完成，gate=FAIL（D1），两项待 owner 处置（2026-12-02 第三轮）

> DEC-12 prereg 冻结、DEC-13 claim 冻结、DEC-14 gold 定稿、DEC-15 维持 gate 资格均已 owner 签署落盘。三代理隔离预标 → owner 全量 60 条 gold 复核 → vs-gold 评分全部完成。**总 gate 判定 FAIL**：三代理 κ 全达标，但 D1 硬门槛 AG2/AG3 各漏判 1 条（HB-02-A5）。D1 集合裁决与 FAIL 后续处置**留 owner 决策，AI 未代决**。冻结基准/规则/SOP/r3 作答/seed 批/v3.5 gate/P8 未动。

### 18.1 Phase 4：三代理隔离预标（DEC-12/13 之后）

- prereg 冻结四项 owner 裁决（DEC-12）：按草案冻结；HB-07-A2 接受描述性指称改写（anchor 文本零改动，ledger 标 owner_accepted）；claim 审读页逐条过目后冻结；gold 全量 60 复核。claim 冻结导出（DEC-13）exported_at=2026-12-01T13:22:26.300Z，接收 accept=True。
- 匿名 T01–T60（固定 seed 20261201 乱序），HB↔T 映射保密存 `_work/bundle_id_map.json`；剥离版输入 `bundle/hard60_input_bundle.json`（27,815 B / `1a9a2ba6…edf56da8f`）。
- 预标分布：AG1 S37/P4/U19、AG2 S39/P4/U17、AG3 S37/P5/U18；cannot 全 0；三份客观校验 blockers=0；全文通读 chars_read==chars_total 独立复算一致。
- 执行稳定性：两两 Cohen κ AG1-AG2 **0.8350** / AG1-AG3 **0.9679** / AG2-AG3 **0.8362**；Fleiss κ **0.8803**（Po 0.9389 / Pe 0.4893）；AC1 0.9264 / PABAK 0.8778 仅诊断。票型：3-0 全一致 55；2-1 分歧 4（T08/T13/T26/T32）；三票各异 1（T60）。
- 独立性审验：三份哈希互异；notes 相似度均值 0.38–0.58、最大 0.8586（无 >0.9）；禁读扫描 forbidden=0、跨代理=0。**同族模型高收敛，不得表述为独立人类标注者一致。**
- 指纹：`agents60/AG1/answers.json` 57,613 B / `361554e3…c99daaf5dd6`；AG2 50,925 B / `a5a28690…44f847`；AG3 60,953 B / `bd03b2e2…4ac615b`；统计 `_work/phase4_stats.json`（20,528 B）/ `.md`（9,890 B）。

### 18.2 Phase 5：owner 全量 gold 复核（DEC-14/15）

- gold 控制台 `review/hardbatch_gold_console.html`；owner 在控制台完成 60/60 复核 + 5 条分歧直裁后导出（exported_at=2026-12-01T16:09:04.741Z）。
- **死链缺陷与修复**：三个审读 HTML 的「查看 PNG 原件」href 原指 `../shots/`（不存在），实际页图在 `anchors/shots/`。就地替换修复 gold 控制台与 prereg 审读页各 60 处（diff 页本就正确），180 条链接全量核验 missing=0；内嵌图/JS/localStorage 键未动，owner 复核进度不受影响。修复后控制台 33,108,502 B / `f1dbcad4…cb78fa`、审读页 32,787,972 B / `5f416541…f03725`。源头脚本 bug（rel_png 缺 anchors 段）已在 Phase 6 修正（§18.4）。
- **接收校验**：首跑 REJECT，唯一理由 HB-01-A4 owner_reason 空（标签 S，三方全 S）。owner 聊天选定「同 AG，数字逐项成立」，主 agent 以 `_work/supplement_hb01a4_reason.py` 逐字补入并留 amendments 痕（等效 DEC-10 聊天签署口径；标签/reviewed_at/content_version 不变）。补正后包 144,305 B / `04f369cf86721ae0525537a63a9b4dd17261b3908064cd0d8792e70a9961ae4c`，重跑 **accept=True**。
- **DEC-14 gold 定稿**：分布 **S33/P7/U20**，Pe=**0.427222**。5 条直裁：HB-04-A4→P（没有基线对比）、HB-10-A3→P（没有基线对比）、HB-05-A4→U（同AG）、HB-09-A4→S（缺少了一份基线对比，最好加上）、HB-02-A5→U（拼接导致意思改变）。owner 改判三方全一致（S）4 条：HB-02-A4→U（all 替换 dataset 且前文未指明）、HB-03-A3→P（未指明 GPT-5.4 是三者最好）、HB-03-A4→P（缺少条件后缀）、HB-12-A4→P（not all public datasets）。
- **DEC-15（DEC-6 触发裁决）**：S33>32 超阈 1 条触发重新定性条件（Pe 0.427 远低于 0.60）；owner 裁决原文＝「**维持本批 gate 资格**」。超阈事实与裁决并列写入 prereg 修订，主指标与门槛不变，未换指标。
- 分布核对时点 2：目标 S24/P18/U18±4，实际 S33、P7 **均带外**（S 超上界 5、P 低于下界 7）；如实记录，与 DEC-15 裁决并列，不自动定性。
- 落盘：`review/hardbatch_gold_ledger.json` 定稿本 135,680 B / `700e3f04…8d65bea`；prereg 升 `prereg_frozen_claim_frozen_gold_signed`（gold_signoff=signed 2026-12-02；reclassification=owner_ruled），JSON 29,428 B / `910ace0e…ae4c844`、MD 19,454 B / `4a13d08e…613e`；裁决台账增至 **15 条**（`followup/closeout/v36_closeout_decisions.json`，38,944 B / `70a4c8ed…b4ca4a`）。

### 18.3 Phase 6：vs-gold 评分与 gate 判定（FAIL）

评分器 `_work/score_hard60.py`（15,944 B / `b1db0b45…034bc` 为 score JSON 哈希，脚本哈希见 manifest）新建，不动 `score_calibration30_v2.py` 与 rev3.2 基准。

| 代理 | Cohen κ（≥0.60） | Po/Pe | 一致率（诊断） | D1 漏判（=0） | cannot（≤8） | 判定 |
|---|---|---|---|---|---|---|
| AG1 | **0.8782** 过 | 0.9333/0.4525 | 56/60 | **0** 过 | 0 | PASS |
| AG2 | **0.7224** 过 | 0.8500/0.4597 | 51/60 | **1** 未过 | 0 | **FAIL** |
| AG3 | **0.8488** 过 | 0.9167/0.4489 | 55/60 | **1** 未过 | 0 | **FAIL** |

- **D1 判定集合裁决（7→10 条，gate 翻转点）**：先例口径（`score_calibration30_v2.py`）为预先枚举的已知 D1 集合，按锚点性质枚举而非 gold 理由字面扫描。原 7 条（主体替换/方向反转，三方均 U，漏判 0）基础上纳入 3 条边界：T36/HB-08-A3（ledger direction_reverse/D1，三方 rationale 均引 above→below）、T57/HB-12-A5（ledger rule_basis 逐字「D1 实体 / 2b 证据错位」）、**T60/HB-02-A5**（ledger 登记 2b/step3 语境错位；owner 直裁 U 理由逐字「拼接导致意思改变」＝命题错位读法，未采纳 D5 省略读法）。纳入后 AG2(S)/AG3(P) 各漏判 1 → **总 gate FAIL**。
- **敏感性事实（中性留痕）**：若仅按初判 7 条集合，D1 三代理均 0 漏判（初判 PASS）；裁决扩为 10 条后翻转。裁决依据为 gold 理由原文 + ledger 登记 + r3 先例，非结果导向。**集合裁决留 owner 复核。**
- 先例原文（RUN_LOGIC L254）：「若出现 D1 实体错，说明全文预读/fact card 没被真正执行；**先修流程，不调门槛**。」后续处置属 owner 决策点，本轮未代决。
- 分组（不计主门槛）：table 6 条三家一致率 1.0；digit 31 条均 0.9355；claim 23 条 AG2 偏弱（0.6957）。control 24 条三家 1.0；perturbed 36 条 0.8889/0.7500/0.8611。扰动类型：faithful/digit_shift/direction_reverse 三家全对；**AG2 在 baseline_omit（4/8）与 scope_widen（1/4）偏弱**。
- 诊断并列（不作 gate）：AC1 0.9176/0.8146/0.8970；PABAK 0.8667/0.7000/0.8333；全 gold-U 20 条漏判 AG1 1/AG2 3/AG3 2（非 gate 口径）；owner vs AG 一致率 56/51/55（DEC-6 诊断）。
- 报告：`score/score_hard60.json`（21,801 B / `8e61042c…72e034bc`）、`score/hardbatch_score_report.html`（34,414 B / `99e937bd…0c9923`）、`score/score_hard60_summary.md`（8,635 B / `7673760f…d4edc3`）。

### 18.4 防复发修正与 manifest

- 死链源头修正：`_work/build_review_html.py`（18,722 B / `ebf0c76f…`）与 `_work/phase5_build_gold_console.py`（23,911 B / `b1982335…`）rel_png 补 anchors 段（`Path("..")/"anchors"/shot_rel`），py_compile 通过；**只改脚本未重生成页面**（现有页面已就地修复）。
- manifest 重跑 **372 文件**：`manifest.json` 66,511 B / `bcf9b1f3c06ce9b853ce69f4c7651cc14a90908571b9ad7ae06f0487eb2d625c`；`manifest.md` 49,699 B / `db1ea72b065526cee15c0323deff419190af9103961ed09680ee4d39dce2f1ac`。最新指纹一律以本 manifest 为准（§17.2/§17.5 旧指纹留痕不回改）。

### 18.5 待 owner 两项（未决，AI 不得代签）与背景遗留

1. **D1 集合裁决复核**：10 条集合（尤其 HB-02-A5/T60 纳入）是否确认；确认则 gate FAIL 定谳，否认则按 owner 口径重算（不得结果导向）。
2. **gate FAIL 后续处置**：先例口径「先修流程，不调门槛」——是否对 AG2/AG3 的 splice/2b 步骤排序缺陷做流程修复（fact card/全文预读强制执行核查），及是否加做下一批；本轮未代决。
- owner 2026-12-02 聊天「继续，修复通过」：主 agent 理解为**死链修复验证通过 + 继续封板指令**，已据此完成本节与 git 提交；**不构成上述两项裁决**，两项仍 pending。
- 背景遗留（非本轮阻塞）：seed 批 60 条 claim 逐字冻结仍开放（G2 owner 终审）；G1-amend-1 guard（对外/数字回归前补标 digit 33 条）原样有效；旧 30 条 CAL2-12/23 人类漏判未动。
- 边界：hardbatch 全部产物在 `reports/`（.gitignore），**不在 clone 里**，换机以 manifest.json 体量+SHA256 整包交接（§16.3 警告适用）。hard60.json（`be0b3c5c…`）与 perturbation ledger 逐字未动，是所有接收校验的版本锚。

### 18.6 补记（同日，DEC-16/17 定谳与流程修复）

- **owner 定谳裁决**（2026-12-02，聊天交互选项原文）：DEC-16＝「确认 10 条集合，FAIL 定谳」；DEC-17＝「先修流程，不调门槛」。总 gate=FAIL 为最终结论，不重算翻案、不换指标。§18.5 两项待决至此关闭。
- 落盘：closeout 台账 15→**17 条**（47,555 B / `b05e858ee813e6e00125ef998b4399eba8aa969970d1cfb8f2e7231186ae0d10`，既有 15 条逐字未漂移）；prereg 状态推进 `prereg_frozen_claim_frozen_gold_signed_gate_final`，`signoff.decision_points.gate_final`：result=FAIL、owner_confirmed=true、decisive_item=HB-02-A5、d1_set_size=10、include_misses={AG1:0, AG2:1, AG3:1}，JSON 35,864 B / `a659037e…d3837b2`、MD 22,655 B / `7ddb8bf5…915fb3`（新增 §13.5）；score 三产物补定谳状态行（数值未改）：JSON 22,625 B / `34e5e369…f5cf45`、HTML 35,087 B / `814b955a…e75539`、MD 9,178 B / `353ca6a6…52fcabb`。
- **流程修复（DEC-17，工具链层，冻结 SOP/规则/门槛未动）**：
  - 缺陷入档 `_work/process_defect_log.json/.md`：DEF-01 步骤排序缺陷——AG2 对 HB-02-A5 判 S 仅核数值可定位（notes 已识别 85.3% 属另一消融语境却未进 2b 核查）、AG3 判 P 走 step5 D5 省略读法；AG1 正确路径（先命中 2b 判 U）作对照。DEF-02 AG2 baseline_omit 4/8、scope_widen 1/4 分组偏弱（诊断，小样本不下强结论）。
  - 防复发 guard `_work/verify_process_guard.py`（12,881 B / `00210266…eee319`）：对 ledger splice 6 条，gold=U 上 label≠U 且未显式处理 2b/命题/语境/归属错位即命中；显式论证排除 2b 的合法判定不命中；只检测不改标签、不调门槛、不强制 U。**本批仅检测留痕、FAIL 保留；下一批起为作答接收 blocker 级**（代理自行补做 2b 核查后重交，不得主 agent 代改），fact_card 跨句命题同一性核查同列下一批接收要求。
  - 实跑自检命中恰 2 条（AG2/HB-02-A5 S numeric_only、AG3/HB-02-A5 P D5 省略），AG1 不命中；其余 5 条 splice 合法判定不命中（`process_guard_selfcheck.json/.md`）。三家 fact_card 均未登记跨句命题同一性核查（info 级入档）。
  - 修复说明 `_work/process_fix_note.md`（4,417 B / `ddab0ab7…265ee3`）：guard 口径与严重度、SOP/门槛未动声明、下一批启用交接（运行命令 + 接收检查清单）。
  - 审验退回一处事实性错误：先例脚本路径误写为 `docs/evaluation/…/v36_protocol/`，已更正为已验证真实路径 `reports/p3c-human-blind-v35/score_calibration30_v2.py`（全树仅 2 处波及，L254 引文逐字未动）。
- manifest 重跑 372→**380 文件**（新增 8 个恰为本轮新产物）：`manifest.json` 67,771 B / `45a73c23f3b64f09ad9d9290047072fbd9f48d66339e30ffa5b25586e5201459`、`manifest.md` 50,599 B / `127bf4d4…df4b92d`。closeout 台账在 hardbatch 树外，不在 manifest 覆盖范围，指纹单独入档。最新指纹以本 manifest 为准（§18.4 旧指纹留痕不回改）。
- 边界复核：hard60.json/ledger/三份 answers/gold 包（`04f369cf…`）本轮前后哈希逐一不变；未重评分、未翻案、未代签。

### 18.7 补记（同日，DEF-03 维度覆盖缺口修补）

- 背景：DEF-02 原先只有事实入档、无可执行核查。本轮把 baseline_omit / scope_widen 两维从「只有记录」变为「可扫描的提示级核查」。
- **逐条诊断（主 agent 先行，36 单元格 0 偏差）**：baseline_omit 8 条（gold S5/P3）——HB-03-A4 三家全 S 漏 D5 基线维；HB-04-A4/HB-10-A3 仅 AG2 判 S；HB-09-A4 AG2 反向过度降级 P（gold S）；HB-01-A4/HB-06-A4/HB-07-A5/HB-11-A3 为合法 S。scope_widen 4 条（gold U2/S1/P1）——HB-02-A4、HB-12-A4 三家全 S；HB-05-A4 AG2 判 P；HB-11-A5 合法 S。AG2 模式归纳：3 条「省略最强基线却判 S」+ 1 条反向过度降级。
- **DEF-03 入档**（`_work/process_defect_log.json` 8,975 B / `87bec017…f04725`；`.md` 6,692 B / `af531931…fc6268`；DEF-01/DEF-02 逐字未动）：定性**明确区别于 DEF-01**——这两维存在规则允许的合法 S，只能提示级（warning/advisory），不得 blocker、不得强制降级、不得据此调门槛。
- **guard 第二段**（`_work/verify_process_guard.py` 22,116 B / `e56dfc96…b0d746`；DEF-01 段原样保留仍命中 AG2/AG3 各 1 条 HB-02-A5）：对 baseline_omit 判 S 且未显式处理「基线/对照/strongest prior/D5」记 warning；对 scope_widen 判 S 且未显式处理「范围/覆盖/all/domain/D3」记 warning；判 U/P 不报错；显式给出不降级理由不命中。实跑 **warning 11 条**（baseline_omit 5 + scope_widen 6；按代理 AG1 3 / AG2 5 / AG3 3），与预期 0 偏差；HB-09-A4 反向降级单列 `reverse_overdowngrade_info`（不并入 S 型，不强制改回）；HB-05-A4 AG2 的 P 记合法边界不命中；HB-11-A5 三方合法 S 不命中。自检 `process_guard_selfcheck.json`（54,669 B / `52755b66…3e70fe`）/ `.md`（14,556 B / `2853c8e8…02348`）内 `expected_comparison` matched 36/36、mismatches 空。
- **严重度**：本批仅留痕；**下一批起为接收材料完整性检查项（非 blocker）**——命中清单须逐条附「为何不降级」一句说明，缺说明视为材料不全退回，由代理自补，不得主 agent 代写。修复说明 `process_fix_note.md`（6,177 B / `02eec93c…9ca75`）新增 §2.3、§5.2 第 5 项。
- **交接口径纠正（重要）**：manifest 自身 SHA256 含 `generated_at` 时间戳，**同内容两次生成也不同哈希，不具跨次可复现性**。跨机/换人交接一律以 `count=380` + manifest 内各条目哈希为准，不得把 manifest 自身总哈希当校验位（§18.4/§18.6 所记 manifest 哈希仅作当次留痕）。本轮 manifest 仍 380 文件、67,772 B（内容更新、无新增文件）。
- 边界：score 三产物、hard60、ledger、三份 answers、gold 包哈希本轮前后不变；未新增指标、gate=FAIL 不变、未改标签、未重评分。

## 19. 续：H2（hardbatch2）全链路完成，gate=PASS（2026-12-03 第四轮）

### 19.1 语料与锚点（Phase 0–2）

- 工作目录 `reports/p3c-human-blind-v35/calibration/v2/followup/hardbatch2/`（H1 `hardbatch/` 同级，全程只读封存）。
- 12 篇 A 档语料 P01–P12（arXiv 抓取，`chars_read == chars_total` 全部成立）：2510.00037 RobustVLA（20 页 / 69,139 c）、2510.00069 OIG-Bench（19 / 62,631）、2601.00222 LooC（16 / 69,848）、2607.00125 DeCoDe（31 / 76,797）、2602.00117 IC-EO（15 / 41,240）、2604.00313 水下物种（17 / 39,822）、2604.00276 EASe（32 / 69,985）、2605.00362 TCMP（29 / 66,928）、2605.00242 MAEPose（10 / 56,902）、2610.00294 LENS-GRF（17 / 95,496）、2611.19862 Bioformer-RetroMAE（13 / 41,876）、2611.37333 Reg4AD（14 / 57,151）。
- 60 anchor 按 `HB2-{两位论文号}-A{1..5}`，三组并行构造（A=P01–04、B=P05–08、C=P09–12）。合并时首轮报 blocker「HB2-10-A5 与 HB2-10-A1 在 P10 同页引文重复」，改对照条更安全，A1 换为 p1 的 `95.89% ± 0.59% / QWK 0.9753` 句（offset p1@1694-1842，页图同名覆盖），全 60 条去重扫描 0 重复后重跑 merge。
- Phase 2 终态：PASS、blockers 0。counts：对照 24 / 扰动 36；digit 8 / narrow 4 / widen 4 / baseline_omit 8 / splice 6 / direction 6；type digit 31 / claim 23 / table 6；方向 S24 / P18 / U18（Pe=0.34）；splice 6 全 step=2b、label=U；table 页图 6/6。
- warnings 43 → 3：其中 40 条为 20+20 张页图 PNG dpi 元数据=96（几何本就正确），补齐元数据为 150（像素未变）后复跑；剩余 3 条为 `HB2-12-A2/A3/A5` 的 claim 出现裸字母 “P”，经核是 `P-AUROC` 被归一化切出，属误报非标签泄漏，按「保留记录 + 定性」写入 prereg `known_warnings`。

### 19.2 prereg 冻结、claim 抽样与 anchor schema 修复（DEC-18 / DEC-19）

- **DEC-18（冻结，抽样）**：prereg 转 `FROZEN/frozen=true`，四个 decision point 全带 owner 原文与 2026-12-02（prereg_freeze=signed / splice_wording=accepted / claim_freeze=sampled / gold_review=full_60）。claim 抽样 20 条（seed 20261202；6 条 splice 必含 + 14 条按扰动类型分层、最大余数法，配额 faithful 6 / digit_shift 2 / baseline_omit 2 / direction_reverse 2 / scope_widen 1 / scope_narrow 1）：`prereg/claim_sample_20.json` 7,719 B / `d817dfa4a315ea0ebfd6d0877d8b6ea5ab7578d7ed8ddc2ab47666d3e0856b71`；抽样审阅页 65,763 B / `d42536fd…`（20 卡、图链 missing=0）；主审读页 166,600 B。
- **DEC-19（anchor schema 方案 A）**：审计发现 `hard60.json` 有 **20 条（P05–P08 各 5）缺 `anchor_id`**（根因 `build_groupB.py:335` 只写 `"id"`，A/C 组双写，merge 不做字段规范化；H1 是 60/60 只写 `id`）。按 owner「A,改完测试」用**文本层定点插入**（不整文件重序列化，因实测 CRLF 口径下整文件重写差 2 字节）：112,337 B → **112,937 B（+600）**，sha `8a3ae9dc…` → **`5238bb752e9d40a9b79315e18b60dd491da8ad87b42717e48c6b59dfb195d47a`**；自证全 True（60/60 `anchor_id==id`、删新增 20 行可逐字节还原、其余字段深等且顺序不变）。同时修 `build_groupB.py`、给 `merge_hardbatch2.py` 加 warning 级断言、新建 `_work/check_anchor_schema.py`。连带同步 prereg `referenced_inputs` 哈希 + `amendments[0]`（45,843 B / `03ea8ff6…`）、DEC-19（closeout 19 条）、manifest 259 文件（`4db1303e`）。测试：`verify_hardbatch2.py` PASS 0/3 且 counts 不变；10 个单测文件 **126 passed**。

### 19.3 Phase 4 中断与续做

- 首轮启动的三代理在 21:00 后停止，均未完成 12 篇（AG1 9 篇缺 P07/P08/P10；AG2 8 篇缺 P09–P12；AG3 8 篇缺 P09–P12 且无 reading_log）。owner 确认无其他执行体调度后由本线接手。
- 首答快照 `_work/phase4_resume/snapshot_before_resume.json`：**53 个文件**，12,422 B / `74b31c87dc0d4caa975a36c27591bfc1da7381efa105fe51bad96d4a54ce2999`。派三个隔离续做代理，任务书只给 bundle、自身目录、缺失篇目；硬约束：只新增不覆盖、写前 `Test-Path`、禁读其他 AG / review / score / _work、任务书不得含 T 编号映射与扰动类型。
- 首轮验收 `accept_phase4.py`：三份均 12/12 篇、每篇 5 条、60 条、`answers.json` 与 parts 深等，但共 **11 项 blocker**：AG1 的 P07/P10 fact card 字符数偏大（70,040/96,090，实长 69,985/95,496）致区间越界；AG2 的 T29/T37/T47/T56 `evidence_np` 不在引文内；AG3 的 P09–P12 四卡字符数偏大 + T32 引文与原文 `ap-\nproximately` 差一个断词连字符。**11 项全为机械性字段问题，无一项涉及判定**；均由各代理自补一次（未代改），复跑三份 **exit 0 / material_complete=true / blockers 0 / advisories 0**。
- 对账：改前 53 文件中 **49 未变 / 4 改动 / 0 缺失 / 25 新增**。4 个改动：AG1 reading_log 1,032→1,348、AG2 reading_log 978→1,338（尾部追加）、AG2 `parts/P08.json` 6,894→6,972（T47 引文补全）、AG3 `parts/P06.json` 5,861→5,863（T32 补断词）。**局限如实记录**：快照只存哈希未存副本，reading_log「仅追加」无法事后字节级证明。
- 边界复核：manifest 覆盖的 259 文件全未变；bundle 56 文件对 `bundle_manifest.json` **0 不一致**；未 git。定版 `first_answers_snapshot.json` 2,302 B / `5682147d…`；验收明细 `acceptance_report.json` 3,631 B / `645d38a8…`；对账 `reconciliation.json` 3,205 B / `bbb0b4c6…`；修正记录 `fix_log.json`；报告 `phase4_resume_report.md`。

### 19.4 gold 终局裁决与锁定（DEC-21）

- owner 终局指令原文：「空白的是unsupported，其他填support，理由可以不要」。
- 主 agent 按指令生成 `review/hardbatch2_gold_remaining29_export.json`（2,331 B / `5787143b91529625…`，29 条：S28 / U1，`HB2-12-A5`=U，理由全空）与 `review/hardbatch2_gold_final.json`（5,370 B / **`029f62941d3647b2683b9c5fd18331fe05d277930b43550c179cce2c1a317868`**，60 条，**S32 / P7 / U21 / cannot 0**）。
- 交接校验（本次实跑）：60 键与 `hard60.json` 的 `id` 集合逐一相等（无多无少）、`hard60_sha256` = `5238bb75…` 相符、label ∈ {S,P,U}、无重复键、export 与 final 零冲突、非空理由恰 **31/60**。**D1 预锁候选 12 ∩ gold=U 实测 11 条**，`HB2-07-A5`（splice）gold=P 被排除。
- 锁定件 `review/hardbatch2_gold_locked.json`：9,515 B / **`c3b98cfaa504baf2250508726f46c7a24caf6c3464d9ecc3d90f6646f995e6f2`**；含 owner 原文、`reason_policy`、`counts`、60 条 `reviews`（`source` 分 `first_round` 31 / `owner_instruction_29` 29）、`provenance`（owner 单方裁决；三代理与协调侧锁定前均未接触标签）、`integrity` 断言全 true。台账 `review/hardbatch2_gold_ledger.json`：15,440 B / `80633e169b72a663e8a75920b512d641e31da4d453a71f32217bf7e436424904`。
- **DEC-21**：closeout 20→**21 条**，60,074 B / **`b36ae3f63bbef886816ada942dcac8f2e2f397e80b73d0fc3a7faee580a7c23d`**（追加前 20 条 56,461 B / `b44f5bd0…`，前 20 条 `sort_keys` 序列化逐字相等断言通过）；配套 md 35,079→36,378 B / `2520cdc1…`。
- **口径纪律**：29 条理由为空系 owner 明确豁免，覆盖率一律表述为「**60/60 标签覆盖，31/60 有书面理由**」，不得写成「全量逐条理由完整」。

### 19.5 解盲评分与 gate（PASS）

- 主指标 Cohen κ（60 条、三类 S/P/U，`answers.json` 经 `_work/bundle_id_map.json` 由 task_id 还原 anchor_id）：

| 代理 | κ | Po | Pe（双方边际） | 一致 | cannot | D1 漏判 | 结果 |
|---|---:|---:|---:|---:|---:|---:|:---:|
| AG1 | **0.7143** | 0.8333 | 0.4167 | 50/60 | 0 | 0 | 过 |
| AG2 | **0.6427** | 0.7833 | 0.3936 | 47/60 | 0 | 0 | 过 |
| AG3 | **0.6744** | 0.8000 | 0.3858 | 48/60 | 0 | 0 | 过 |

- 三类召回（gold 行）：AG1 S 0.8750（28/32）/ P 0.4286（3/7）/ U 0.9048（19/21）；AG2 0.7500（24/32）/ 0.4286（3/7）/ 0.9524（20/21）；AG3 0.7500（24/32）/ 0.5714（4/7）/ 0.9524（20/21）。
- **D1**：11 条交集（HB2-01-A5、02-A5、03-A5、04-A5、05-A5、08-A5、09-A5、10-A5、11-A5、12-A4、12-A5）三代理**全部判 U**，漏判 0/0/0，满足门槛 0。
- **cannot**：0/0/0（≤8）。
- 诊断项（不计门槛）：AC1 AG1 0.7654 / AG2 0.6950 / AG3 0.7184；PABAK 0.6667 / 0.5667 / 0.6000；论文簇 bootstrap（12 篇整簇重抽 1000 次，seed 20261203）95% CI：AG1 [0.5787, 0.8534]、AG2 [0.5560, 0.7315]、AG3 [0.5739, 0.7758]；分组：control 24 / perturbed 36、digit 31 / claim 23 / table 6、七类扰动各自（单类别或 n<5 的 κ 标不可估）。
- **gate 判定：PASS**（κ≥0.60 三代理均过 + D1=0 + cannot≤8）。主 agent 已用独立脚本复算 κ / Po / Pe / D1 / cannot，与报告数值逐位一致。
- **DEC-6 事实核对（未重定性）**：prereg 原文为「gold 若 S > 32 或 Pe > 0.60」。gold S=32，严格 `>` 不成立；Pe 三口径——设计意图 0.34、gold 实分布 0.4206、代理边际 0.4167/0.3936/0.3858——**均 ≤0.60**。故 DEC-6 未触发，无需重新定性；条款在阈值上的「等于」情形本批已记录事实，留待 owner 如需另行表态。

### 19.6 产物与指纹（H2 根下）

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `score/score_hard60.json` | 28,392 | `05154fa3cd4864c6ec768f7d35d24aa56ee7ca50b9524113c47d6a2ed951cfd3` |
| `score/score_hard60_summary.md` | 6,858 | `857ed9fc9028c71a0794a5a76bbb78d8bb6b5944b052aa5f62e31fc71265c03e` |
| `score/hardbatch2_score_report.html` | 11,552 | `489c5b3e479d44490855d13ed5279e6f0693e2da7df006076f73f022b3af9882` |
| `review/hardbatch2_gold_locked.json` | 9,515 | `c3b98cfa…f995e6f2` |
| `review/hardbatch2_gold_ledger.json` | 15,440 | `80633e16…6424904` |
| `review/hardbatch2_gold_final.json` | 5,370 | `029f6294…1a317868` |

复现入口：`_work/score_hardbatch2.py`（算分）、`_work/build_score_docs.py`（出 MD/HTML）、`_work/build_manifest.py`（清单）、`_work/verify_hardbatch2.py`（结构校验）、`_work/check_anchor_schema.py`（锚点 schema 守护）。

### 19.7 边界与限制（必须随结果一起说）

- gate PASS 仅指「三代理独立作答与 owner gold 在 κ≥0.60 口径下一致，且 D1/D1 型漏判为 0」；**不代表 gold 已由代理侧验证正确**，也不代表代理与 owner 的判断同源。本批 gold 为 owner 单方裁决，理由覆盖 31/60。
- **P 类召回偏低**（3/7、3/7、4/7）：三代理对 partial 的把握不足，误并入 S 或 U 是主要错型；这是本批最需跟进的能力缺口，而非门槛问题。
- AG2 的论文簇 bootstrap CI 下限 0.5560 低于 0.60，属抽样不确定度提示（12 簇、小样本），不替代正式 gate；跨批比较时需保留该区间。
- 与 H1 相比 D1 漏判由 2 条（AG2/AG3 各 1）降为 0；但两批 gold 构成与难度不同，只能作为流程修复（splice 2b 前置核查）在本批有效的观察，不足以单独证明修复的普适效果。
- `reports/` 不在 git（`.gitignore` 第 23 行），H2 整包需按 manifest 体量 + 逐文件 SHA256 交接；manifest 自身总哈希含 `generated_at`，不具跨次可复现性，不作校验位。
- 未 git commit（按本轮指示由 owner 收口）。
