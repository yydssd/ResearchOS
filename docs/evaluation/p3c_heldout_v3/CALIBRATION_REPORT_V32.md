# P3c Held-out v3.2 — 判官校准与门禁结论

日期：2026-11-20
状态：`PROBE_ONLY / NOT_A_GATE`；系统门禁仍 `SCREENING_ONLY`，P8 仍 `PARTIAL`。

## 结论

v3.2 的 N 层 60 条已全部有标签，三判官全部跑完，V 层 100 条逐字短路全部通过。门禁结论仍是 **`PROBE_ONLY`**，由三个结构性问题共同触发：

1. **hardcase supported 13/31 = 41.9%**，超过预注册 20% 上限。其中 12 条来自旧 hardcase，1 条来自新增 `012:06`。
2. **少数类只有 19 条**（9 partial + 10 unsupported），低于预注册最低 20 条。
3. **A V2 的 balanced accuracy = 0.7906 < 0.85**；specificity、partial recall、unsupported recall 均已达阈值。

另一个关键发现：当前 gold 里 **15 条 `supported` 与 evidence-only 规则不一致**（12 条 hardcase + 3 条 natural）。判官在这些点上并非“误杀”，而是在标记 claim 相对所引 evidence 的真实实体、数字、scope 或结果强度变化。若按 evidence-only 复核这 15 条，hardcase supported 会从 13/31 降到 1/31，少数类升到 34；但 gold 一变，所有判官指标必须重算，不能沿用本次分数。

## 本次实际跑了什么

- packet：`packet.json`，schema `report-citation-support-heldout-v3.2`，sha256 `7c3270c6fa88567c0581800a38c60f362a37141572ad2f8920fec2ef20d1e48b`，V=100 / N=60。
- N 层：29 natural + 24 旧 hardcase + 7 新 hardcase，60/60 已有标签。
- V 层：不调语义判官，走 `verbatim_identity` 确定性短路。
- 判官：A V2（`strict-a-v2`，主判官）、A v3（`strict-a-v3`，challenger）、B（`baseline`，diagnostic）。各 5 次调用，温度 0。
- 后验候选：A v4（`strict-a-v4`）另跑 5 次，只作诊断，不作门禁。

## 结果

V 层：100/100 归一化逐字相等，0 条 invalidating note，确定性短路全部 `supported`；supported rate = 1.00，构造一致性 = 1.00。

N 层（60 条）：

| 判官 | 完全一致 | κ（仅描述） | supported specificity | supported recall | partial recall | unsupported recall | balanced acc |
|---|---:|---:|---:|---:|---:|---:|---:|
| A V2 | 44/60 (0.733) | 0.5533 | 19/19 (1.000) | 28/41 (0.683) | 8/9 (0.889) | 8/10 (0.800) | 0.7906 |
| A v3 | 42/60 (0.700) | 0.5118 | 19/19 (1.000) | 26/41 (0.634) | 8/9 (0.889) | 8/10 (0.800) | 0.7743 |
| B | 35/60 (0.583) | 0.3339 | 19/19 (1.000) | 25/41 (0.610) | 8/9 (0.889) | 2/10 (0.200) | 0.5662 |

切片：

- 29 条 natural：A V2/A v3/B 都是 26/29，supported recall 25/28。
- 31 条 hardcase：A V2 18/31，A v3 16/31，B 9/31；hardcase supported recall 分别 3/13、1/13、0/13。
- 三个判官在 60 条上的两两一致率：A V2 vs A v3 = 56/60，A V2 vs B = 50/60，A v3 vs B = 50/60。

## 门禁判定

`evaluate_gate_v32.py` 按预注册阈值机械判定：

- `overall_status = PROBE_ONLY`
- 触发项：
  1. hardcase supported 13/31 = 41.9% > 20%
  2. N minority 19 < 20
  3. A V2 balanced accuracy 0.7906 < 0.85
- A V2 其余指标：specificity 1.000 ≥ 0.95，partial 0.889 ≥ 0.60，unsupported 0.800 ≥ 0.80。
- V 层 supported rate 1.00、一致性 1.00 均通过。

因此本批不能报 `PASS`，也不构成 `FAIL`；只能报 `PROBE_ONLY`。A V2 仍是三者中最优，但没有达到门禁。

## 关键发现：15 条 supported 与 evidence-only 冲突

完整逐条表见 `probe_v32/gold_audit_v32.md`，机器可读版 `gold_audit_v32.json`。这不是自动改标，用户仍是 gold 所有者。

典型例：

- `012:06`（用户本轮标 supported）：claim 写 **OneRestore** 与 UniProcessor 竞争，evidence 写 **MoCE-IR**；实体被换，按 spec 应为 `unsupported`。
- `012:05`：claim 写 **0.690 dB**，evidence 写 **0.64 dB** → 核心数字被改，`unsupported`。
- `018:01`：claim 写 **DnCNN+**，evidence 写 **DGUNet+** → `unsupported`。
- `020:01`：claim 写 **DnCNN**，evidence 是 “our approach”（论文自身方法）→ `unsupported`。
- `018:02`：evidence 只是 “Visual comparison ... 10%” 的图注，claim 却断言 DGUNet/DGUNet+ 更好 → 结果不在 evidence，`unsupported`。
- `017:07`：evidence 只说 HIN block 提升 modeling capacity，claim 加了 receptive field 扩大和 robustness 提升 → 机制无依据，`unsupported`。
- `011:05`：claim 说 “across all dehazing benchmarks”，evidence 只说 SOTS indoor → scope 放大，`partial`。
- `012:01`、`012:03`、`014:03`、`017:01`、`019:03`、`020:02`：claim 加 “For every image restoration task” 或 “all tasks”，evidence 没有对应全称 scope → `partial`。
- `013:01`：claim 多加了 DiffBIR 作为比较基线，evidence 只比较 variants 与 IRControlNet → `partial`。
- `012:04`：evidence 说 “substantial improvements, opportunities remain”，claim 升级为 “outperforms state-of-the-art” → `partial`。

按这些候选修正后，60 条 gold 变为 **26 supported / 18 partial / 16 unsupported**；hardcase supported 从 13/31 降到 **1/31 = 3.2%**。但这只是 sensitivity，不是已生效标签。

另有 2 条判官 under-call，不属于 gold 冲突：

- `011:06`：gold `unsupported`，A V2 判 `partial`；claim 的 “For every image restoration task” 没有 evidence 支撑。
- `013:03`：gold `unsupported`，A V2 判 `partial`；claim 的 “s = 0.550” 在 evidence 中完全不存在。

## A v4 后验候选

A v4 在 A v3 之后追加三条 evidence-only 规则：

1. claim 使用 all/every/any/always 的全称量词，而 evidence 没有同 scope 的全称 → `partial`，不得 `supported`。
2. claim 写了一个 evidence/excerpt 中不存在、也无法从图表读出的具体数值 operating point（如 `s=0.550`）→ `unsupported`，不得 `partial`。
3. evidence 只是图注/表注说明“展示了什么”，claim 却断言“更好/超过/增益” → `unsupported`。

结果：

| Gold | 一致 | supported | partial | unsupported | specificity | balanced |
|---|---:|---:|---:|---:|---:|---:|
| 当前 60 条 | 40/60 (0.667) | 26/41 | 5/9 | 9/10 | 19/19 | 0.6966 |
| 候选修正后 60 条 | 52/60 (0.867) | 25/26 | 13/18 | 14/16 | 33/34 | 0.8529 |

在候选修正 gold 下，A v4 **全部达到 N 层阈值**：specificity 0.971 ≥ 0.95、partial 0.722 ≥ 0.60、unsupported 0.875 ≥ 0.80、balanced 0.853 ≥ 0.85。但在当前 gold 下它只有 0.6966，并会新增错误（`014:01`、`014:04`、`017:04` 被降为 unsupported）。

**这不是门禁 PASS。** A v4 的三条规则是看过这 60 条后写的，属于 post-hoc；它只能作为 v3.3 的候选 prompt，必须在全新 packet 上复验。

## 下一步

1. **先复核 15 条 gold 候选**：按 evidence-only 规则确认或拒绝；这是当前唯一能解除 hardcase 41.9% 结构降级的动作。若只把 `012:06` 改为 unsupported，minority 正好到 20，但 hardcase 仍 12/31 = 38.7% > 20%，仍不能进门禁。
2. **复算 A V2/A v3/B**：用复核后的 gold，不要沿用本次 κ 或 recall。
3. **A v4 只在全新 v3.3 packet 上验证**；若通过，才讨论它取代 A V2；不能拿本次 60 条的后验结果当门禁。
4. **阈值不动**。本批的失败是数据包构成和 gold 口径问题，不是把阈值调低就能解决。

## 产物

- `probe_v32/run_probe_judges.py`：三判官 probe runner。
- `probe_v32/judge_A_v2_v32.json`、`judge_A_v3_v32.json`、`judge_B_v32.json`：60 条 N 标签、reasons、raw、cost。
- `probe_v32/score_v32.json` / `score_v32.md`：60 条评分。
- `probe_v32/v_layer_v32.json`：V 100/100 确定性检查。
- `probe_v32/gate_eval_v32.json` / `gate_eval_v32.md`：门禁机械判定。
- `probe_v32/audit_gold_v32.py`、`gold_audit_v32.json` / `.md`：15 条 gold 候选与 sensitivity。
- `probe_v32/judge_A_v4_v32.json`、`score_v4_v32.json` / `.md`：A v4 后验诊断。
- `annotation_sheet_new7.md` / `.csv`：用户填写的 7 条新 hardcase 标签。

## 复核结果（追加，2026-11-20；待用户确认）

上文「下一步」第 1 条所述 15 条候选已按 evidence-only 口径复核，结论如下（全部落 new files，既有标签未改）：

- **双审 + 裁决**：两路独立盲审（盲包只含 claim/evidence/excerpt）14/15 一致；唯一分歧 `012:04` 裁为 `partial`（前句窗口支持效率与 SOTA 改进主干，`practical applicability` 无证据且后句 scalability 局限被略去）。裁决分布 **0 supported / 9 partial / 6 unsupported**；无裁决人 override。
- **proposed gold**：`labels_proposed_v32.json`，26 supported / 18 partial / 16 unsupported，状态 `PROPOSED_AWAITING_USER_CONFIRMATION`，**确认前不生效**。
- **复判结论：两套 gold 都是 `PROBE_ONLY`**。当前 gold 仍由 hardcase 13/31 = 41.9%、minority 19、A V2 balanced 0.7906 触发；proposed gold 下结构项转为达标（hardcase 1/31 = 3.2%、minority 34），但 **A V2 supported specificity 31/34 = 0.9118 < 0.95** 成为唯一触发项（过判 3 条：`012:01`、`012:03`、`017:01`）。A V2 其余指标：partial 0.7778、unsupported 0.8125、balanced 0.8506。
- A v4 在 proposed gold 下 52/60、四项指标均过阈值，但仍为 post-hoc（规则来自本批 15 条审计），`gate_eligible=false`，不得作为门禁证据，只能在全新 v3.3 packet 复验。
- 复现：`& D:\Anaconda\python.exe docs/evaluation/p3c_heldout_v3/probe_v32/rescore_audit_v32.py`；详见 `probe_v32/AUDIT_15_V32.md` 与 `probe_v32/rescore_audit_v32.md`。
