# P3c Held-out v3.4 — Provisional 判官复验报告

> 口径：**provisional AI 共识 gold**（`evidence_class=PROVISIONAL_AI_GOLD`），非人工盲标。
> 本报告所有数字仅在该 gold 口径下成立，**不得与 v3.3 人工 gold 结果等价比较**。

## 1. 结论先行

- **总体门禁 verdict：`PASS`（provisional）**，primary judge = **A v6**（profile `strict-a-v6`，冻结 prompt）。
- **主判 A v6 失败项：无**（5 项 N 层指标 + V 层 + 结构项全部通过）。
- 配对判官 **A V2**（`strict-a-v2`）作为配对证据，不参与门禁判定；其唯一未达标项为 `supported_specificity`（0.9429 < 0.95），已在下方双列中如实列出。
- 该 `PASS` 是 provisional 内部信号：gold 尚未经用户人工盲标复核，`effective=false`，不构成最终验收结论。

## 2. 运行与消耗（N 层 80 条；V 层 100 条确定性短路，不调模型）

| 判官 | profile | 模型 | 请求数 | 错误数 | 重试 | prompt tokens | completion tokens | total tokens | wall (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| A v6（主判） | strict-a-v6 | deepseek-flash | 7 | 0 | 0 | 51,423 | 18,157 | 69,580 | 119.669 |
| A V2（配对） | strict-a-v2 | deepseek-flash | 7 | 0 | 0 | 36,205 | 17,843 | 54,048 | 85.912 |

- 分组：group-size 12，80 条 → 6×12 + 8，共 7 组；每组一次请求，`attempts=1`。
- 无 401/403；未换 key、未降级模型、未改参数。
- 原始响应逐条落 `*_raw.jsonl`；prompt 哈希校验两判官均 `prompt_hash_match=true`（各 7 行 raw）；密钥扫描 `clean=true`，产物中无密钥落盘。

## 3. N 层分布与混淆矩阵（行 = AI 共识 gold，列 = 判官；n=80）

### 3.1 标签分布

| 来源 | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| AI 共识 gold | 45 | 20 | 15 | 0 |
| A v6 主判 | 43 | 23 | 14 | 0 |
| A V2 配对 | 45 | 16 | 19 | 0 |

### 3.2 A v6 主判混淆矩阵

| gold \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 43 | 2 | 0 | 0 |
| partial | 0 | 20 | 0 | 0 |
| unsupported | 0 | 1 | 14 | 0 |

- 一致率 77/80 = 0.9625，κ = 0.9368，balanced accuracy = 0.9630。
- supported recall 43/45 = 0.9556；partial recall 20/20 = 1.0000；unsupported recall 14/15 = 0.9333；specificity 35/35 = 1.0000。
- Hardcase：38/40 一致，supported recall 4/5；Natural：39/40 一致，supported recall 39/40。

### 3.3 A V2 配对混淆矩阵

| gold \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 43 | 2 | 0 | 0 |
| partial | 2 | 14 | 4 | 0 |
| unsupported | 0 | 0 | 15 | 0 |

- 一致率 72/80 = 0.9000，κ = 0.8302，balanced accuracy = 0.8852。
- supported recall 43/45 = 0.9556；partial recall 14/20 = 0.7000；unsupported recall 15/15 = 1.0000；specificity 33/35 = 0.9429。
- Hardcase：33/40 一致，supported recall 4/5；Natural：39/40 一致，supported recall 39/40。
- 跨判官一致性（A v6 vs A V2，N 层）：73/80 = 0.9125。

## 4. 门禁九项双列（阈值与 v3.3 逐项相同，冻结未改）

| # | 门禁项 | 阈值 | A v6 主判 value | A v6 pass | A V2 配对 value | A V2 pass |
|---:|---|---:|---:|:---:|---:|:---:|
| 1 | v_supported_rate | 1.00 | 1.000 (100/100) | ✓ | 1.000 (100/100) | ✓ |
| 2 | v_agreement | ≥ 0.98 | 1.000（确定性短路构造检查，非独立判官） | ✓ | 1.000（同左） | ✓ |
| 3 | supported_specificity | ≥ 0.95 | 1.000 (35/35) | ✓ | 0.9429 (33/35) | ✗ |
| 4 | partial_recall | ≥ 0.60 | 1.000 (20/20) | ✓ | 0.7000 (14/20) | ✓ |
| 5 | unsupported_recall | ≥ 0.80 | 0.9333 (14/15) | ✓ | 1.0000 (15/15) | ✓ |
| 6 | balanced_accuracy | ≥ 0.85 | 0.9630 | ✓ | 0.8852 | ✓ |
| 7 | unclear_rate | ≤ 0.10 | 0.000 (0/80) | ✓ | 0.000 (0/80) | ✓ |
| 8 | minority_min | ≥ 20 | 35（partial 20 + unsupported 15） | ✓ | 35 | ✓ |
| 9 | hardcase_supported_max | ≤ 0.20 | 0.125 (5/40) | ✓ | 0.125 (5/40) | ✓ |

- 覆盖：N 层 80/80 全部有 gold 标签，无未标注。
- 结构项：minority 35 ≥ 20；hardcase supported 5/40 = 0.125 ≤ 0.20，未触发上限。
- 判定口径沿用 v3.3：门禁理由只由**主判 A v6** 指标失败项与结构项驱动；A V2 的 `supported_specificity` 失败记入配对证据，不改变总体 verdict。

## 5. V 层确定性短路检查

- V 层 100 条：verbatim 100/100，短路 supported 100/100，`invalidating_note` 0，`not_verbatim` 0，缺失/空 0，失败 0。
- `all_supported = true`；该层为构造检查，不产生模型调用、不计入门禁语义一致率。

## 6. 明确声明（provisional 口径）

1. **Gold 性质**：本包 gold 是由两路独立 AI 标注 + 第三路裁决合成的 **AI 共识 gold**（`labeler=independent_agents`、`status=AI_CONSENSUS_PROVISIONAL`、`evidence_class=PROVISIONAL_AI_GOLD`、`human_confirmed=false`、`effective=false`），**不是用户人工盲标**。
2. **不可等价比较**：本包分数**不能与 v3.3 人工 gold（44 supported / 18 partial / 18 unsupported）的结果等价比较**；packet 内容、难度构成、标注主体与标注口径均不同。本包数字只能作为“新 packet + 新冻结 prompt”的内部信号，不得据此宣称相对 v3.3 提升或下降。
3. **首次真正盲测**：A v6 的机制 partial 规则来自 v3.3 dev 集校准；v3.4 冻结 prompt 在本包上的结果是其**第一次真正 held-out 盲测**，dev 校准经验不能外推为本包表现的保证。
4. **冻结与不改**：本次复验**不做 post-hoc 调参、不改 gold、不升 effective**；prompt 与阈值保持冻结。若后续人工复核推翻 AI 共识标签，本包全部指标需按复核后 gold 重算。

## 7. 溯源与产物清单

- packet sha256：`f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d`（未修改）。
- A v6 prompt：17,496 字符，sha256 `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c`。
- A V2 prompt：7,509 字符，sha256 `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b`。
- 判官配置：模型 `deepseek-flash`，temperature 0，group-size 12。

产物绝对路径（`D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\judge\`）：

- 脚本：`run_judge_v34.py`、`check_v_v34.py`、`score_v34.py`、`evaluate_gate_v34.py`
- A v6：`judge_A_v6_v34_packet.json`、`judge_A_v6_v34_packet_raw.jsonl`、`cost_A_v6_packet.json`
- A V2：`judge_A_v2_v34_packet.json`、`judge_A_v2_v34_packet_raw.jsonl`、`cost_A_v2_packet.json`
- 检查与评估：`v_layer_v34.json`、`score_v34.json`、`score_v34.md`、`gate_eval_v34.json`、`gate_eval_v34.md`
- 本报告：`PROVISIONAL_RESULT_V34.md`

## 8. 主要风险（最需注意一条）

**provisional AI gold 自带标注噪声，且判官与 gold 同属 LLM 族，可能共享系统性偏差**：两路 AI 标注一致率 78/80 = 0.975，另有 2 条经第三路裁决；gold 错误或共同偏好会同时抬高或压低双方指标。本次 `PASS` 仅在该 AI 共识口径下成立，**在用户人工盲标复核、gold 升为 effective 之前，不得视为最终门禁通过**。
