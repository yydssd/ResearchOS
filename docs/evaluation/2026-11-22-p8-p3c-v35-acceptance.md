# P3c v3.5 验收记录（原计划 T7/T8 口径）

- 日期：2026-11-22
- 验收对象：`docs/evaluation/p3c_heldout_v35/` report-level citation-support 判官校准
- 当前 HEAD（验收时）：`719a55c`（v3.5 人工盲标方案）；effective 升级提交为 `6eab5eb`
- 结论：**P1–P6 全部完成；gate PASS accepted；gold `effective=true`；P8 仍 `PARTIAL`**
- 原始计划 T7/T8 要求：用户裁决落档、状态表/`architect.md`/`human_decision.md` 同步、验收记录、数字一致、无 key 泄漏、P8 边界不冒充 DONE。本记录即该 T7/T8 对 v3.5 的收口。

---

## 1. 版本与冻结件

| 项 | 值 |
|---|---|
| 批次 | v3.5 fresh held-out，12 篇 arXiv OA，180 claims = V100 + N80 |
| 预注册 policy | `GATE_POLICY_V35.json`，sha `d565537763cb834d4d39ec9665448b4071b7f5815f145877830f0b01284ff44c`，14,761 bytes |
| packet | `packet.json`，sha `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9`，180 claims |
| v6 prompt | sha `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c` |
| v2 prompt（仅配对诊断） | sha `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b` |
| gold（effective） | `labels_ai_consensus_v35.json`，sha `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5` |
| gold items canonical | sha `423da177167e22c55480502df95c00f39ea263ed793e8cf078e2e27d4f72caff` |
| 用户审验记录 | `USER_REVIEW_V35.json`，sha `80d372fed62c29a887a2b59da7a30e36fd1b86094842c7e2e55999887c861931` |
| score | `work/judge/score_v35.json`，sha `7bc1cfdf0764bd554ce7efa6f9a73509d12fead1650a6d3eebf4cd0a01a4bc00` |
| gate | `work/judge/gate_eval_v35.json`，sha `ccb811c865a2c0686856a5f37b2e5ff630f687fb280e2f299714b304e59b4f29` |
| 验收报告 | `PROVISIONAL_RESULT_V35.md`，sha `00b4f45ab2f707cd52d90f0eeaf0209cc2d8223ce5d18b8d13552c0f614cc009` |
| 审计 addendum | `GOLD_AUDIT_ADDENDUM_V35.md`，sha `efd3d09947db374ebc74024d27931eecb5eb3bc776070c648fe15d35c74f5c32` |

备注：`GATE_POLICY_V35.json` 的产物契约仍写 `effective=false`；本次 `effective=true` 是用户验收后的 **post-registration acceptance**，没有改预注册文件、阈值、prompt、packet 或标签。

---

## 2. 构造与分布

| 检查 | 结果 |
|---|---|
| 总 claims | 180 = V100 + N80 |
| 每篇配额 | 4 篇 large 各 17 条；8 篇 small 各 14 条 |
| N 层切片 | natural 40；P 24（scope_widen 8 / mechanism_as_result 6 / condition_or_cost_omitted 5 / cross_dataset_generalization 5）；U 12（U1/U2/U3 各 4）；alias_control 4 |
| 标签分布 | **44 supported / 23 partial / 13 unsupported** |
| minority | 36 ≥ 20 |
| hardcase supported | 4/40 = **0.10** ≤ 0.20 |
| V 层 | 100/100 supported，0 failure |
| gold coverage | 80/80 |
| judge coverage | A_v6 180/180；A_v2 180/180 |
| 跨批重叠 | 与 v3.2/v3.3/v3.4/pilot 零文本重叠 |
| secret 扫描 | clean |

与预注册期望 44/24/12 的差异：`v35:h:cql:06` 三路均判 `unsupported`，P 类少 1 条 partial、多 1 条 unsupported。未改阈值、未改配额、未事后调整标签。

---

## 3. 主判官指标

### 3.1 A_v6（主判，strict-a-v6）

| 指标 | 结果 | 门槛 | 判定 |
|---|---:|---:|---|
| exact agreement | 75/80 = **0.9375** | — | — |
| Cohen's κ | **0.8952** | — | — |
| balanced accuracy | **0.9191** | ≥0.85 | PASS |
| supported specificity | 36/36 = **1.0000** | ≥0.95 | PASS |
| supported recall | 42/44 | — | — |
| partial recall | 22/23 | ≥0.60 | PASS |
| unsupported recall | 11/13 | ≥0.80 | PASS |
| unclear | 0 | ≤0.10 | PASS |
| hardcase exact | 37/40 | — | — |
| natural exact | 38/40 | — | — |

成本：7 请求，51,623 prompt + 21,686 completion = **73,309 tokens**，wall 93.03 s。

### 3.2 A_v2（配对诊断，不入主门禁）

| 指标 | 结果 |
|---|---:|
| exact agreement | 62/80 = 0.7750 |
| Cohen's κ | 0.625 |
| balanced accuracy | 0.6665 |
| supported specificity | 36/36 = 1.0000 |
| partial recall | 18/23 |
| unsupported recall | 4/13 = 0.3077 |
| 失败项 | `unsupported_recall`、`balanced_accuracy` |

按路线 1（v6 单口径），A_v2 只作配对诊断，不参与 gate。跨判官一致 65/80 = 0.8125。

---

## 4. 门禁与验收

`work/judge/gate_eval_v35.json`：

- `overall_status = PASS`
- `primary_judge = A_v6`
- `reasons = []`
- `provisional = false`
- `acceptance = ACCEPT_A_V6_HUMAN_REVIEWED_GOLD`
- `effective = true`
- `comparable_to_v33_human_gold = false`

原计划 §4 验收项：

| 验收项 | 结果 |
|---|---|
| packet 结构算术自洽 | PASS（180 = V100 + N80） |
| 类计数满足 35/20/10 | PASS（44/23/13） |
| minority ≥ 20 | PASS（36） |
| hardcase supported ≤ 0.20 | PASS（0.10） |
| gold / judge coverage | PASS（80/80；180/180） |
| packet/gold/prompt hash | PASS |
| 无 key / secret 泄漏 | PASS |
| A_v6 五项 N 指标 | PASS |
| A_v2 失败但仅诊断 | 记录，不阻断 |
| 用户审验 AI 标注 | PASS（`USER_REVIEW_V35.json`） |
| `effective` 升级仅 metadata | PASS（items sha 未变） |

---

## 5. 用户验收与 effective 升级

用户原话：「我审验过那份AI标注，是正确的」，随后明确回复「确认」升级 `effective`。

升级只改 metadata：

- `human_confirmed = true`
- `effective = true`
- `status = HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`
- `evidence_class = HUMAN_REVIEWED_AI_GOLD`
- `confirmed_by = user`、`confirmed_at = 2026-11-22`
- 增加 `review_record`、`items_sha256`
- 记录升级前 gold sha `98414e3ba3df7227ae9a5055ee06cd741811ae4fab096af64598efb4e8b194be`

未改 80 条 items、44/23/13 标签、minority 36、hardcase supported 4/40。`score_v35.py` 与 `evaluate_gate_v35.py` 已改为同时接受 provisional 与 human-reviewed 两种 gold 状态；重跑指标不变。

---

## 6. 两条 StarCoder 回指歧义

`GOLD_AUDIT_ADDENDUM_V35.md` 记录：A_v6 对 `v35:n:starcoder:01`、`v35:n:starcoder:03` 判 unsupported；回看原文发现指标主体是 PII 分类器 **StarEncoder**，natural claim 写成了 **StarCoder**。

用户已审验并确认该批 AI 标注正确，因此两条仍按 `supported` 计入冻结 gold，不阻塞验收。敏感性口径下把两条改为 unsupported，A_v6 仍满足全部门禁（42/42 supported、22/23 partial、13/15 unsupported、BA 0.9411），A_v2 仍失败。该审计不触发 v3.6；若未来要修正构造，必须新建预注册批次，不能回写 v3.5 标签。

---

## 7. 人工盲标复核方案

P6 要求的人工盲标复核方案已补：

- `HUMAN_BLIND_REVIEW_PLAN_V35.md`，sha `306ca2760ffdfc125cb3861a9fde844a9c15dea6b35cb9dbe54e9319cb16b022`
- `human_blind_sheet_v35.csv`，sha `ac4d012c0e0284c6ba3e58e41fc1a265997cce6c3242ecfaa49f38de20a926e0`，88 行 = 80 N + 8 隐藏重复，无原始 id/layer/gold
- `human_blind_manifest_v35.json`，sha `86c2a9efc3f503cd2d5ce75fb1d261092d73da0517fd8ffb88165b7c2d9bda08`
- 构建器 `work/human_blind/build_human_blind_sheet_v35.py`，`--check` 通过

状态：**`PLANNED / TOOLING_READY / NOT_EXECUTED`**；评分与裁决工具 `scripts/score_human_blind_v35.py` 已补齐（5 tests passed），但两名标注者尚未回收真实标签。不改变当前 `HUMAN_REVIEWED_AI_GOLD` / `effective=true`，也不把本批升为独立人工 blind gold。

---

## 8. 测试

- 全量 `pytest tests -q --tb=short`：**887 passed / 2 skipped / 889 collected / 1 warning**，exit 0。
- 盲表构建器 `--check`：`passed=true`，88 行、无预填标签、manifest sha 匹配。
- 未改源码、prompt、packet、gold items 或 gate 阈值；本轮新增为文档与离线盲表工具。

---

## 9. 边界（不冒充）

- `HUMAN_REVIEWED_AI_GOLD` **不是独立人工盲标**，不能与 v3.3 人工 gold 等价比较。
- v3.5 的 gate PASS 只证明 A_v6 与当前 v6 规则一致，不证明 v6 边界本身有效。
- `report_citation_support` 仍 **`SCREENING_ONLY`**，不因本次 effective 升级而升 `MEASURED`。
- P8 仍 **`PARTIAL`**；`cost_usd` 已于 2026-11-22 后续成本批次收口为官方 list-price 估算（$0.067984，非账单，见 `docs/evaluation/2026-11-22-p8-cost-usd.md`）；`contradiction_recall`、citation-level 真人校准仍未收口。
- `GATE_POLICY_V35` 仍是 provisional 预注册原文；`provisional=false` 与 acceptance 块是 post-registration 记录。

---

## 10. 相关文件

- `docs/evaluation/p3c_heldout_v35/P3C_PLAN_V35.md`
- `docs/evaluation/p3c_heldout_v35/GATE_POLICY_V35.json`
- `docs/evaluation/p3c_heldout_v35/packet.json`
- `docs/evaluation/p3c_heldout_v35/labels_ai_consensus_v35.json`
- `docs/evaluation/p3c_heldout_v35/USER_REVIEW_V35.json`
- `docs/evaluation/p3c_heldout_v35/PROVISIONAL_RESULT_V35.md`
- `docs/evaluation/p3c_heldout_v35/GOLD_AUDIT_ADDENDUM_V35.md`
- `docs/evaluation/p3c_heldout_v35/HUMAN_BLIND_REVIEW_PLAN_V35.md`
- `docs/evaluation/p3c_heldout_v35/work/judge/score_v35.json`
- `docs/evaluation/p3c_heldout_v35/work/judge/gate_eval_v35.json`
- `docs/evaluation/p3c_heldout/P3C_HANDOFF.md`
