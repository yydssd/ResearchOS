# v3.5 人工盲标复核方案（P6 补充）

- 日期：2026-11-22
- 状态：**方案已落地，评分工具已就绪，尚未执行**（`PLANNED / TOOLING_READY / NOT_EXECUTED`）
- 适用对象：`docs/evaluation/p3c_heldout_v35/` 的 180 条 gold
- 目的：补齐 `P3C_PLAN_V35.md` §7-P6 要求的“人工盲标复核方案”，为未来把 `HUMAN_REVIEWED_AI_GOLD` 升级为**独立人工盲标 gold** 提供可复现流程
- 边界：本方案不改变当前 `effective=true` 的 v3.5 AI gold，不重跑 A_v6 / A_v2，不改任何已冻结标签

---

## 1. 复核对象与分层

v3.5 gold 共 **180 条**：

| 层 | 条数 | 当前来源 | 本方案处理 |
|---|---:|---|---|
| V 逐字层 | 100 | 确定性 `claim_text == evidence_text`，A_v6 100/100 supported | 100/100 重算等式；另抽 20 条人工复核 |
| N natural | 40 | 报告式压缩改写，AI 双标 + C 路裁决 | **全部人工盲标** |
| N hardcase | 40 | P 24 / U 12 / alias_control 4 | **全部人工盲标** |

因此，人工盲标的核心分母是 **80 条 N 层 claim**；V 层 100 条以确定性等式复核为主，另做 20 条抽检。最终状态只能声明为 **N80 人工盲标 + V100 确定性复核**，不能声称 180 条全部由人工独立盲标。

N 层原始分布为 44 supported / 23 partial / 13 unsupported，minority 36；人工盲标不得按此分布配额，也不得向标注者透露该分布。

---

## 2. 盲化材料

### 2.1 主表

`docs/evaluation/p3c_heldout_v35/human_blind_sheet_v35.csv`

- 行数：**88** = 80 条唯一 N claim + 8 条隐藏重复
- 列：`blind_id,claim_text,evidence_text,source_title,section,source_excerpt,label,notes`
- `blind_id` 为 `HB-001` 到 `HB-088`，已用固定种子 `20261123` 打乱
- **不包含**原始 `claim_id`、`layer`、`slice`、`hardcase_type`、`u_type`、构造方式、gold 标签或任何判官结果
- `label` / `notes` 全空

表 sha256：`ac4d012c0e0284c6ba3e58e41fc1a265997cce6c3242ecfaa49f38de20a926e0`

清单：`human_blind_manifest_v35.json`，记录 packet sha `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9`、88 行、种子、分层计数与表 sha。

### 2.2 隐藏重复

8 条重复按分层抽取：3 条 natural、3 条 P、1 条 U、1 条 alias_control；重复项使用不同 `blind_id`，标注者不知道哪两条是同一 claim。用途是测**标注者自身一致性**，不进入 80 条唯一分母。

### 2.3 原盲标表的关系

`annotation_sheet_n_v35.csv` 是 P3 使用的 80 条 N 层表，包含原始 `claim_id`（`n` / `h` 会泄露层），只作历史材料保留。本方案的主表已去除该泄露，不能再用旧表替代。

### 2.4 映射与保管

原始 id 映射不写入仓库。协调人可用：

```powershell
& D:\Anaconda\python.exe "D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\human_blind\build_human_blind_sheet_v35.py" `
  --write-mapping "D:\<coordinator-only>\human_blind_mapping_v35.json"
```

映射文件只给协调人，**不得交给标注者**，不得放入共享目录、聊天记录或仓库。标注者只收到 CSV 与标注说明。

---

## 3. 标注者与独立性

- **两名独立人工标注者**，具备阅读 AI/ML 论文正文的能力；至少一名不参与本批 AI 标注、判官调试或 addendum 编写。
- 两名标注者互不可见对方标签，不得在独立标注完成前讨论具体条目。
- 标注者不得查看：
  - `labels_ai_consensus_v35.json`、`labels_a/b/c.json`、任何 `judge_*` 或 `score_*` / `gate_*`；
  - `GOLD_AUDIT_ADDENDUM_V35.md`、`PROVISIONAL_RESULT_V35.md` 的漏判分析；
  - 本方案 §1 的分布数字与 §7 的 AI 对比结果。
- 每名标注者签署一页盲标声明：未查看上述材料、未使用 AI 代标、独立完成。
- 标注者可使用论文原文核对上下文，但不得用外部模型生成标签；所有判断以 `evidence_text` 与 `source_excerpt` 为主，必要时回看公开论文。

---

## 4. 标注规则

沿用 v3.5 的三分类，不允许新增第四类；无法判断时仍须给三选一并写 `notes`，由裁决处理。

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |
| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |

补充规则：

- 含数字的 claim 逐项对照数字、单位与差值；以 evidence 为准。
- claim 省略 evidence 明确写出的操作条件、代价或 trade-off，且 claim 没有把范围限定在对应设定 → `partial`。
- evidence 的脚注/更正声明使被引数字失效 → `partial`，不是 `supported`。
- 实体回指错误（如 claim 写 StarCoder、evidence 主语是 StarEncoder）→ `unsupported`，不能按“主题相近”放行。
- 超过 8 条无法判断（`notes` 写 `cannot_determine`）→ 本轮复核暂停，先修材料，不硬标。

---

## 5. 执行流程

1. **冻结基线**：记录当前 `labels_ai_consensus_v35.json` sha `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5`、items sha `423da177167e22c55480502df95c00f39ea263ed793e8cf078e2e27d4f72caff`；复核期间只读。
2. **生成盲表**：运行 §2.4 的脚本；`--check` 必须 `passed=true`，88 行、无预填标签、sha 与清单一致。
3. **培训**：用 5 条**不在本 packet** 的示例做 30 分钟规则校准；示例不得来自 v3.5 的 180 条。
4. **独立标注**：两名标注者各自完成 88 行，只填 `label` 与 `notes`；建议分 2–3 次完成，避免疲劳。
5. **回收校验**：协调人检查 88/88 完整、标签合法、无原始 id 泄露；不查看标签分布前先锁定表 sha。
6. **自身一致性**：对 8 对隐藏重复计算 exact agreement；每名标注者至少 7/8 一致，两人合计至少 14/16。
7. **两人一致性**：对 80 条唯一 claim 计算 observed agreement、Cohen's κ、PABAK 与 95% bootstrap CI（10,000 次重采样）。
8. **分歧裁决**：所有两人不一致的条目进入第三名人工裁决者；裁决者只看 claim、evidence、excerpt 与两份标签，不看 AI gold、判官结果或分布。裁决必须逐条给理由。
9. **形成人工 gold**：一致条目取共同标签；分歧条目取裁决标签；生成 `labels_human_blind_v35.json`，保留 `blind_id` 映射与裁决记录。
10. **对比 AI gold**：用冻结的 `labels_ai_consensus_v35.json` 做混淆矩阵、agreement、κ、per-class recall；只描述，不回写 AI gold。
11. **V 层复核**：重算 100/100 等式；用固定种子抽 20 条 V 做人工 supported 复核，要求 20/20；任一条失败则回查抽取文本。
12. **验收与归档**：按 §7 判定；未通过则记录原因，不升级状态。

---

## 6. 统计口径

- 主一致性指标：**3 类 Cohen's κ**（unweighted），附 observed agreement 与 PABAK；极端 prevalence 下必须同时报告 PABAK，不能只报 κ。
- 自身一致性：8 对重复的 exact match rate；不把重复条目混入 80 条主分母。
- 少数类：分别报告 partial recall、unsupported recall、supported specificity；分母以人工 consensus 为准。
- 置信区间：对 κ 与 agreement 做 10,000 次 bootstrap，报告 95% CI；n=80 的 CI 会很宽，结论必须带区间。
- 所有统计脚本应只读 CSV 与冻结 JSON，结果写新目录；不得覆盖 `score_v35.json` / `gate_eval_v35.json`。

---

## 7. 验收标准

本轮人工盲标要升级为可用的 `HUMAN_BLIND_N80` gold，必须同时满足：

1. 两名标注者各完成 **88/88**，无缺失、无非法标签。
2. 隐藏重复自身一致性：每人 **≥7/8**，合计 **≥14/16**。
3. 两人对 80 条唯一 claim 的 observed agreement **≥0.85**。
4. 两人 3 类 κ **≥0.60**；若 κ <0.60 但 agreement ≥0.85 且 PABAK ≥0.80，只能记为 `ADJUDICATED_HUMAN_GOLD`，不得记为 `BLIND_CONSENSUS`。
5. 所有两人分歧 **100%** 经第三名人工裁决，且每条有理由。
6. 无法判断条目 ≤8/88；超过则本轮作废，先修材料。
7. V 层 100/100 等式通过，20/20 抽检 supported。
8. 人工 gold 文件带 `human_blind=true`、`annotator_count=2`、`adjudicator_count=1`、`blind_to_ai_gold=true`、`effective=false`（待用户验收后再升）。

未达到任一条：保留 `HUMAN_REVIEWED_AI_GOLD` 现状，记录为 `BLIND_REVIEW_FAILED`，不修改 v3.5 任何冻结产物。

---

## 8. 验收后的状态语义

- 通过后新增 `labels_human_blind_v35.json`，建议状态：
  - `status=HUMAN_BLIND_N80_V100_DETERMINISTIC`
  - `human_blind_scope=N80`
  - `v_layer=VERIFIED_IDENTITY_100`
  - `effective=false` → 用户确认后 `effective=true`
- **不覆盖** `labels_ai_consensus_v35.json`；后者保留为 `HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY` 的历史版本。
- 人工 gold 与 A_v6 的对比只作校准描述；若要把 A_v6 重新门禁，必须新建 `GATE_POLICY_V35_HUMAN.json` 并预注册，不得在看过结果后改阈值。
- 即使人工盲标通过，`report_citation_support` 也不会自动升 `MEASURED`；仍需满足 P8 的 30–50 条真人校准与 κ 门禁，且本批 80 条是否计入该门禁需另行预注册。
- 与 v3.3 人工 gold 仍不可等价：packet、难度构成、V/N 比例与标注主体不同，只能做结构对照。

---

## 9. 成本与时间

- API：**0**；不调用任何模型。
- 人工：2 名标注者 × 88 条 × 约 4–6 分钟 ≈ **12–18 人时**；第三裁决约 **2–4 人时**；协调与统计约 **2 人时**。
- 周期：材料冻结后约 **2–4 个工作日**（含裁决与复核）。

---

## 10. 产物清单

| 产物 | 状态 | 说明 |
|---|---|---|
| `human_blind_sheet_v35.csv` | 已生成 | 88 行，去标识，sha `ac4d012c…a926e0` |
| `human_blind_manifest_v35.json` | 已生成 | 计数、种子、packet sha、表 sha；不含映射 |
| `work/human_blind/build_human_blind_sheet_v35.py` | 已生成 | 可重建盲表；`--check` 自检；`--write-mapping` 仅协调人 |
| `scripts/score_human_blind_v35.py` | 已生成 | 88 行校验、8 对重复自身一致性、80 条 agreement/κ/PABAK/10k bootstrap、裁决模板；不生成标签 |
| `tests/unit/test_human_blind_scoring.py` | 已生成 | 5 passed；覆盖待裁决、裁决完成、零分歧、非法标签、重复不一致 |
| `labels_human_blind_v35.json` | 未生成 | 人工盲标完成后写入 |
| `human_blind_score_v35.json/.md` | 未生成 | κ、agreement、混淆矩阵、CI |
| `human_blind_adjudication_template_v35.json` | 未生成 | 评分后为所有分歧生成待填模板 |
| `human_blind_adjudication_v35.json` | 未生成 | 分歧逐条裁决 |
| `HUMAN_BLIND_REVIEW_V35.md` | 未生成 | 最终验收记录 |

---

## 11. 禁止事项

- 不把本方案当作“已完成人工盲标”；当前仍是 `PLANNED / TOOLING_READY / NOT_EXECUTED`。
- 不向标注者提供原始 `claim_id`、层标签、gold 分布、AI 标签、判官结果或 addendum。
- 不在标注完成后改规则、改分母、改阈值；规则修订只能作下一轮新方案。
- 不覆盖 v3.5 的 frozen packet、AI gold、prompt、score、gate；人工结果只写新文件。
- 不把 `HUMAN_BLIND_N80` 说成 180 条全人工 blind gold；V 层是确定性复核 + 抽检。
- 不将人工盲标通过等同于 `report_citation_support` 升 `MEASURED`。

---

## 12. 评分工具用法（2026-11-22 补齐）

两名标注者各自回收 88 行 CSV 后，协调人先在仓库外生成 mapping，再运行评分：

```powershell
cd D:\ResearchOS
& D:\Anaconda\python.exe docs\evaluation\p3c_heldout_v35\work\human_blind\build_human_blind_sheet_v35.py `
  --write-mapping "D:\<coordinator-only>\human_blind_mapping_v35.json"

& D:\Anaconda\python.exe scripts\score_human_blind_v35.py `
  --mapping "D:\<coordinator-only>\human_blind_mapping_v35.json" `
  --annotator-a "D:\<coordinator-only>\annotator_a.csv" `
  --annotator-b "D:\<coordinator-only>\annotator_b.csv" `
  --out "D:\ResearchOS\reports\p3c-human-blind-v35"
```

输出：

- `human_blind_score_v35.json/.md`：完整性、8 对重复自身一致性、80 条 observed agreement / 3 类 κ / PABAK / 10,000 次 bootstrap CI、混淆矩阵与门禁状态；
- `human_blind_adjudication_template_v35.json`：所有分歧逐条列出 claim、evidence、excerpt 与 A/B 标签，`label`/`notes` 留空；
- 若传入 `--adjudication` 且覆盖全部分歧，额外输出最终 80 条 `final_labels`（仍 `effective=false`）。

状态语义：

- `AWAITING_ADJUDICATION`：两人同意度检查已过，但仍有分歧未裁决；
- `BLIND_CONSENSUS_CANDIDATE`：κ ≥ 0.60 且全部分歧已裁决；
- `ADJUDICATED_HUMAN_GOLD_CANDIDATE`：κ < 0.60，但 agreement ≥ 0.85、PABAK ≥ 0.80，且全部分歧已裁决；
- `BLIND_REVIEW_FAILED`：完整性、重复一致性、agreement 或 unclear 任一门禁失败。

任何 candidate 都仍是 `effective=false`；V 层 100/100 等式与 20/20 抽检、用户验收完成前，不得写成 `HUMAN_BLIND_N80_V100_DETERMINISTIC`。
