# v3.5 held-out LLM 三代理标注评分报告

- 生成时间：`2026-11-22T15:31:17.449563+00:00`
- 标注者：A, B, C；审验代理 D：是
- 行数：88；唯一 claim：80；重复组：8

## 执行摘要

本批次共 88 行（80 个唯一 claim，8 组同文本重复），由标注者 A, B, C 独立标注、审验代理 D 复核；三方完全一致 66/88（0.7500）。D 与 majority 一致 87/88，override 1 条。本批已经用户终审，状态 USER_REVIEWED_LLM_TRI_AGENT_GOLD、effective=true。

## 输入与哈希

| 输入 | 路径 | sha256 |
|---|---|---|
| 盲表 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v35\human_blind_sheet_v35.csv` | `ac4d012c0e0284c6ba3e58e41fc1a265997cce6c3242ecfaa49f38de20a926e0` |
| packet | `D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json` | `c623279ab0680b3676f2cd7242343317fc45f08f2bbd74033c4347362c49f2d9` |
| 标注者 A | `D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_A_labels.json` | `fc082267bf9e94bcf22840f8abfe8ea27764cc7e6bbea8cf75a874fa33090f98` |
| 标注者 B | `D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_B_labels.json` | `fc429a714df324567ae002a03a51c76caf1762ebacfc780b8b07b37cf097a7a5` |
| 标注者 C | `D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_C_labels.json` | `c0d604f995d6b4e35c8d404497cf3e5074c78df0d4cffded909bcb282d91d8b4` |
| 审验 D | `D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\reviewer_D_labels.json` | `9d7a93d08d107ecbbc5503cff0d0ddcf3bb9bc54942dbad0ed338484687b9b73` |

## 各标注者分布（88 行）

| 标注者 | supported | partial | unsupported | unclear 标记 |
|---|---:|---:|---:|---:|
| A | 48 | 11 | 29 | 0 |
| B | 48 | 25 | 15 | 0 |
| C | 48 | 30 | 10 | 0 |

## 重复组自身一致性

| 标注者 | 一致组数 | 合计 | 一致率 |
|---|---:|---:|---:|
| A | 8 | 8 | 1.0000 |
| B | 8 | 8 | 1.0000 |
| C | 8 | 8 | 1.0000 |

## 三方完全一致率

| 口径 | 一致 | 合计 | 比率 |
|---|---:|---:|---:|
| 88 行 | 66 | 88 | 0.7500 |
| 80 唯一 claim | 60 | 80 | 0.7500 |

## 两两一致性（88 行口径）

| 配对 | 一致 | 合计 | raw agreement | Cohen's κ | PABAK |
|---|---:|---:|---:|---:|---:|
| A-B | 72 | 88 | 0.8182 | 0.7023 | 0.7273 |
| A-C | 67 | 88 | 0.7614 | 0.6166 | 0.6420 |
| B-C | 81 | 88 | 0.9205 | 0.8643 | 0.8807 |

## Majority 分布（88 行）

| supported | partial | unsupported | split | 合计 |
|---:|---:|---:|---:|---:|
| 48 | 26 | 14 | 0 | 88 |

## Majority 分布（80 唯一 claim）

| supported | partial | unsupported | split | 合计 |
|---:|---:|---:|---:|---:|
| 44 | 25 | 11 | 0 | 80 |

## 审验代理 D

| 指标 | 分子 | 分母 | 比率 |
|---|---:|---:|---:|
| 与 majority 一致 | 87 | 88 | 0.9886 |
| 与三方一致行一致 | 66 | 66 | 1.0000 |
| override 条数 | 1 | — | — |

| claim_id | majority 标签 | 审验标签 | 理由 |
|---|---|---|---|
| HB-014 | partial | unsupported | evidence_text 仅称阈值敏感需调参；与 SORT 对比只在 excerpt 尾部截断暗示，固定阈值跨序列无依据。 \| override: evidence_text 原句仅称 τhigh 为敏感超参、需仔细调参；无对 SORT 的稳健性比较，也无 fixed threshold 跨序列表述，claim 两项核心断言均无对应，属背景陈述，应为 unsupported。 |

## 22 行分歧分流

- 分歧行 **22** = 唯一 claim **20** + 重复副本 **2**。
- 多数 partial / 少数 unsupported：**17** 行；多数 unsupported / 少数 partial：**5** 行。

## 终审状态与最终 counts

- 状态：`USER_REVIEWED_LLM_TRI_AGENT_GOLD`；`user_confirmed=True`；`effective=True`。
- 终审决策：**1** 条（accept 1 / reject 0）；终审 80 唯一 claim counts：supported 44 / partial 24 / unsupported 12。
- `human_confirmed=False`、`human_blind=False`、`comparable_to_v33_human_gold=False`、`p8_status=unchanged`。

## 如何复核

在仓库根目录执行以下完整命令行即可复算全部指标（输入只读，不修改任何标注文件）：

```
python scripts/score_llm_tri_agent_v35.py --sheet docs\evaluation\p3c_heldout_v35\human_blind_sheet_v35.csv --packet docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json --labels-dir docs\evaluation\p3c_heldout_v35\llm_tri_agent --reviewer docs\evaluation\p3c_heldout_v35\llm_tri_agent\reviewer_D_labels.json --out-json docs\evaluation\p3c_heldout_v35\llm_tri_agent\scoring_llm_tri_agent_v35.json --out-md docs\evaluation\p3c_heldout_v35\llm_tri_agent\scoring_llm_tri_agent_v35.md --reviewer-changes-csv docs\evaluation\p3c_heldout_v35\llm_tri_agent\reviewer_changes.csv --user-review-csv docs\evaluation\p3c_heldout_v35\llm_tri_agent\user_review.csv --labels-out docs\evaluation\p3c_heldout_v35\llm_tri_agent\labels_llm_tri_agent_v35.json --disagreements-md docs\evaluation\p3c_heldout_v35\llm_tri_agent\disagreements_22.md --disagreements-csv docs\evaluation\p3c_heldout_v35\llm_tri_agent\disagreements_22.csv --ai-consensus-gold docs\evaluation\p3c_heldout_v35\labels_ai_consensus_v35.json --promote
```

## 边界声明

- 状态：`USER_REVIEWED_LLM_TRI_AGENT_GOLD`；`user_confirmed=True`；`effective=True`，已经用户终审；但本批仍为 LLM 三代理证据类，非人工 blind 标注。
- 本批次 `human_blind=false`，不可与 v3.3 人工 gold 等价（`comparable_to_v33_human_gold=false`）。
- 所有比率均可在 out-json 中回溯到分子 / 分母；PABAK 按三分类公式 (3·Po−1)/2 计算。
