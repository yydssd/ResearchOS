# PACKET_QA_V35 — v3.5 建包与 P3 标注复核

- 日期：2026-11-22
- 批次：`docs/evaluation/p3c_heldout_v35/`
- 最终 packet：`packet.json`，sha256 `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9`
- 最终 gold（建包/P3 冻结时）：`labels_ai_consensus_v35.json`，sha256 `98414e3ba3df7227ae9a5055ee06cd741811ae4fab096af64598efb4e8b194be`
- 2026-11-22 验收后：同一 gold 仅升级 metadata 为 `HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY` / `effective=true`，现 sha256 `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5`；标签 items 未改（canonical sha `423da177…caff`）。

## 1. 机械 QA 结论

`qa_report_v35.json`：`passed=true`，`failures=[]`，`warnings=[]`。

| 检查 | 结果 |
|---|---|
| 总量 | 180 = V100 + N80（natural 40 + hardcase 40） |
| hardcase 配额 | scope_widen 8 / mechanism_as_result 6 / condition_or_cost_omitted 5 / cross_dataset_generalization 5 / u_absent_number 12 / alias_control 4 |
| U 子型 | U1/U2/U3 各 4 |
| V 层逐字 | 100/100 `claim_text == evidence_text` |
| U 编造数字 | 12/12 在整篇原文 `paper_count=0`（含表格、图注、附录全文扫描） |
| 唯一性 | claim id / evidence id 均唯一 |
| 跨包重叠 | 对 v3.2 / v3.3 / v3.4 / repair pilot / U pilot 零文本重叠 |
| gold 泄露 | packet 不含 `expected_gold` / `fabricated_numbers` / `hardcase_type` / `u_type` |

`build_summary_v35.json` 记录 packet sha `b93ae5…f151d9`、blind sheet sha `5adbb35a9d716fa7f28eb38f490aae62cb40dc60aa17f3f69300fc467b700eff`、80 行盲表、shuffle seed 20261122。

## 2. 构造修订记录

首轮建包后的语义复核发现两类构造问题，均已在不改关键句、不改 V 层、不改配额的前提下修正：

1. **P 类方向反转 5 条**：`bytetrack:06`、`cql:06`、`colbertv2:06`、`segment-anything:04`、`starcoder:05` 的首版措辞把 evidence 的“需要调参/只是部分成立/略有下降”写成了“无需调参/全部达到/全面提升”，A/B 一致判 unsupported。修订为“省略条件或范围放大、但不反转方向”的表述。
2. **U 类落 partial 9 条**：首版“追加编造结果数字”在 v6 边界下常被读作 absent non-contradicted result，A/C 判 partial。修订为“逐字锚点 + 明确不可能/相反量级”的追加句，使 12 条 U 全部落 unsupported；“编造数字全文 `paper_count=0`”约束保持不变。
3. **二次 P 修订**：`colbertv2:06`、`ddpm:05`、`cql:06`、`bytetrack:06`、`wav2vec2:05`、`t5:05` 进一步改为“机制/条件/成本被省略，但核心命题方向不反”的表述；`starcoder:04/:05` 保留为 scope/condition 型 partial。
4. **重跑范围**：每次改动 P/U 后重建 packet，重新生成 A/B 输入并重跑两路标注；C 只对当轮 A/B 分歧重跑。旧标签与旧 raw 日志不作为最终证据。

修订后 packet 与首版 sha 不同，任何引用必须以 `b93ae5…f151d9` 为准；首版标签不可复用。

## 3. P3 标注与裁决

- 标注载体：`scripts/run_citation_judge_api.py`，模型 `deepseek-flash`，temperature 0，prompt profile `strict-a-v6`（prompt sha `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c`）。
- A 路：4 请求 / 80 条，`labels_a.json`。
- B 路：2 请求 / 80 条，`labels_b.json`。
- A/B 一致：**74/80 = 0.925**；6 条分歧进入 C 路盲标。
- C 路：1 请求 / 6 条，`labels_c.json`；4 条 unsupported、2 条 partial。
- 最终多数票：**44 supported / 23 partial / 13 unsupported**；minority 36；hardcase supported 4/40 = 0.10。
- 最终分布与预注册设计期望 44/24/12 的差异：`v35:h:cql:06` 三路均判 unsupported，导致 P 类少 1 条 partial、U 类外多 1 条 unsupported；未改阈值、未改配额、未事后调整标签。

按 hardcase 类型：

| 类型 | 最终标签 |
|---|---|
| scope_widen | 8 partial |
| mechanism_as_result | 6 partial |
| condition_or_cost_omitted | 4 partial + 1 unsupported（cql:06） |
| cross_dataset_generalization | 5 partial |
| u_absent_number | 12 unsupported |
| alias_control | 4 supported |

## 4. 成本（最终冻结轮）

`work/labeling/cost_labels_v35.json`：7 请求 / 78,003 prompt tokens / 40,608 completion tokens / **118,611 tokens**；其中 A 59,401、B 52,135、C 7,075。此文件只统计最终冻结轮；前两轮探索性标注已被覆盖，不计入。

## 5. 门禁可用性

本 gold 满足 v3.5 的最小类计数：

- supported 44 ≥ 35
- partial 23 ≥ 20
- unsupported 13 ≥ 10
- hardcase supported 4/40 = 0.10 ≤ 0.20

因此 P4 可以进入判官评分。P4 已在用户授权后完成：A_v6 7 请求 / 73,309 tokens，A_v2 7 请求 / 68,120 tokens；`gate_eval_v35.json` 机械结论为 **PASS**，A_v6 五项指标全过。两条 StarCoder natural 的实体问题单列 `GOLD_AUDIT_ADDENDUM_V35.md`，不回写标签；验收后 gold 仅升级 metadata，见 §6.1。

## 6. 解释边界

- `status=AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY`、`effective=false`、`human_confirmed=false`、`evidence_class=PROVISIONAL_AI_GOLD`、`label_mode=V6_SINGLE_PROFILE`。
- 这是两路独立 AI 标注 + 第三路 AI 裁决，不是人工盲标；不得与 v3.3 人工 gold 等价比较。
- gold 与 A_v6 同边界，属 rule-aligned independent labeling；后续若门禁 PASS，只证明判官实现与 v6 边界一致，不证明 v6 边界本身有效。
- A_v2 只作诊断配对，不参与 gold 或门禁。

## 6.1 验收后状态（2026-11-22）

- 用户审验 80 条 AI 标注并确认正确，随后明确确认 `effective=true`；见 `USER_REVIEW_V35.json`。
- gold 仅改 metadata：`status=HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`、`human_confirmed=true`、`effective=true`、`evidence_class=HUMAN_REVIEWED_AI_GOLD`；现 sha256 `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5`。
- 标签仍为 44/23/13，items canonical sha `423da177…caff`；第 6 节为建包时的 provisional 状态，保留作历史。
- `HUMAN_REVIEWED_AI_GOLD` 不是独立人工盲标；与 v3.3 人工 gold 仍不可等价比较。
- P6 补充的独立人工盲标复核方案见 `HUMAN_BLIND_REVIEW_PLAN_V35.md`；88 行去标识盲表为 `human_blind_sheet_v35.csv`。状态 `PLANNED / NOT_EXECUTED`，不改变上述 gold 状态。

## 7. 复现

见 `P3C_HANDOFF.md` §7.6；关键脚本为 `work/build_packet_v35.py`、`work/build_label_input_v35.py`、`work/labeling/build_run_c.py`、`work/freeze_consensus_v35.py`。
