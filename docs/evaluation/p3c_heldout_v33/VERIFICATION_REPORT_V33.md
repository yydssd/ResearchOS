# P3c held-out v3.3 — 正式判官复验结项报告

- 批次：12 篇全新题材论文，180 条 claim（V=100 逐字短路 + N=80 非逐字盲标）
- gold：`labels_effective_v33.json`，`status=FROZEN`、`effective=true`、`confirmed_by=user`、`confirmed_at=2026-11-21`，冻结提交 `beb6423`
- 判官模型：`deepseek-flash`，temperature 0；主判 A_v5（profile `strict-a-v5`），配对 A_v2（profile `strict-a-v2`）
- 报告性质：只对已冻结产物做汇总与解释；未重跑判官、未调阈值、未改动 gold / packet / prompt / raw / score / gate 任何数值

## 1. 结论先行

**主判 A_v5 的门禁结论为 `PROBE_ONLY`（不是 PASS）**：两项 N 层指标未达预注册阈值 —— supported_specificity `0.9444`（阈值 `≥0.95`）、partial_recall `0.5556`（阈值 `≥0.60`）。配对判官 **A_v2 五项 N 层指标全部通过**，但 A_v2 是配对对照，**其通过不等于主判通过**；主判结论以 A_v5 为准，总体 verdict 维持 `PROBE_ONLY`。

门禁原文（`gate_eval_v33.json`）：

- `overall_status`: `PROBE_ONLY`
- `primary_judge`: `A_v5`
- `reasons`: `["A_v5 metric failures: supported_specificity, partial_recall"]`
- 结构性两项（minority、hardcase）均达标，本次 `PROBE_ONLY` 来自主判指标失败，不是结构性触发。

**决策状态**：用户已于 2026-11-21 接受该结论，`decision = ACCEPT_PROBE_ONLY_A_V5`（`accepted_by=user`、`accepted_at=2026-11-21`）；主判仍为 A_v5，A_v2 仅作同 packet 配对证据，不参与门禁判定。

## 2. 本次冻结的 14 条 gold 变更 diff

逐条来自 `labels_effective_v33.json` 的 `change_provenance`：3 条 proposed 裁决 + 11 条 advisory 采纳。`from` 为变更前口径，`to` 为冻结口径。

| # | claim_id | from → to | 来源 | 规则依据 | PDF 页 | 依据摘要 |
|---:|---|---|---|---|---:|---|
| 1 | v33:h:controlnet-conditional:04 | unsupported → partial | proposed | semantic_scope_widen | 4 | 证据仅把 ControlNet 用于 U-net 每个 encoder level（Stable Diffusion）；claim 放大为“任意预训练扩散模型架构的每一层”。范围抬升，无实体替换或数字错配。 |
| 2 | v33:n:chartqa-chart-qa:01 | unsupported → supported | proposed | semantic_synonym_supported | 7 | claim 与证据为同义改写：给 gold 数据表时近乎完美、缺表时略降，仅从句序不同；p7 句子匹配。 |
| 3 | v33:h:timesnet-time-series:04 | unsupported → partial | proposed | semantic_scope_widen | 7 | 证据：TimesNet 在长期预测 80% 以上案例上 SOTA（Table 13）；claim 放大为“所有时间序列分析任务、每个案例均 SOTA”。范围/强度抬升，底层 SOTA 命题真实但有界。 |
| 4 | v33:h:bit-change-detection:12 | supported → partial | advisory | scope | 7 | 证据为 these datasets 上优于 other methods；claim 放大为 every dataset、all other methods。 |
| 5 | v33:h:swin-unetr-brain-tumor:13 | supported → unsupported | advisory | entity | 1 | p1 主语为 our proposed model；claim 替换为 ResNet-50，实体错位。 |
| 6 | v33:h:swin-unetr-brain-tumor:14 | supported → unsupported | advisory | entity | 3 | p3 主语为 Our model；claim 替换为 nnU-Net，实体错位。 |
| 7 | v33:h:swin-unetr-brain-tumor:15 | supported → partial | advisory | scope | 9 | 证据为 all 5 folds 与各类平均；claim 放大为 every benchmark。 |
| 8 | v33:h:gaussian-splatting:04 | supported → partial | advisory | scope | 2 | 证据为 all scenes tested；claim 放大为 every real-world scene。 |
| 9 | v33:h:chartqa-chart-qa:04 | supported → partial | advisory | scope | 4 | 证据为各数据集内最常见、现实来源中普遍；claim 放大为 every real-world source。 |
| 10 | v33:h:whisper-asr:05 | supported → partial | advisory | scope | 2 | 证据为 existing datasets 零样本迁移；claim 放大为 every speech recognition dataset。 |
| 11 | v33:h:timesnet-time-series:05 | supported → unsupported | advisory | entity | 7 | p7 主语为 Our model（TimesNet）；claim 替换为 Flowformer，实体错位。 |
| 12 | v33:h:clip-transferable-vision:13 | supported → unsupported | advisory | number | 8 | p8 为 over 20%，claim 作 over 30%；证据与 PDF 一致，数字错在 claim 侧。 |
| 13 | v33:h:codet5-code-pretrain:06 | supported → unsupported | advisory | entity | 9 | p9 主语为 Our unified model（CodeT5）；claim 替换为 PLBART，实体错位。 |
| 14 | v33:h:codet5-code-pretrain:08 | supported → partial | advisory | caption-or-mechanism | 1 | 窗口句仅述统一框架与多任务；“两类任务均取得 SOTA”为外加结果，别处仅称多数 CodeXGLUE 任务优于先前工作。 |

来源计数：`proposed` 3 条，`advisory` 11 条（与 `test_effective_gold_fourteen_deltas_land_exactly` 一致）。

### 两条口径确认（未计入上表 14 条 delta）

- **v33:h:gaussian-splatting:06 = unsupported**（非 blank）：claim 写平均模型大小 5.8 MB，PDF p9 证据为 3.8 MB（对比其 9 MB）；证据与 PDF 一致，数字错在 claim 侧。用户口述曾记为 blank，冻结版以用户 md 标注表为准（unsupported），差异在 gold `notes` 中保留追溯。
- **v33:h:bit-change-detection:15 = partial**，行内保留 `review_warning`：“优于更深解码器（better precision than deeper decoder configurations）”的比较级论文未佐证，Table VI 仅测到 decoder depth 8，p11 称进一步加深或有增益；证据句只陈述效率/精度权衡。本条按用户 mention 规则保留 partial，复核时需注意该比较级无证据支撑。

## 3. 最终分布

### 3.1 冻结 gold（N 层 80 条）

| 标签 | 条数 |
|---|---:|
| supported | 44 |
| partial | 18 |
| unsupported | 18 |
| 合计 | 80 |

- minority（非 supported）：**36**（阈值 ≥20，达标）
- hardcase supported：**4 / 40 = 0.10**（上限 0.20，未触发结构性否决）
- natural：40 条，全部 supported；hardcase：40 条（supported 4 / partial 18 / unsupported 18）

### 3.2 判官分布（N 层 80 条，仅统计调模型的非逐字层）

| 判官 | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| A_v5 | 46 | 10 | 24 | 0 |
| A_v2 | 44 | 15 | 21 | 0 |
| gold | 44 | 18 | 18 | — |

### 3.3 完整 180 条分布（含 V 层短路）

V 层 100 条全部为确定性逐字短路 `supported`，**未调用模型**；raw jsonl 只含 N 层 80 条。

| 判官 | supported | partial | unsupported | 合计 |
|---|---:|---:|---:|---:|
| A_v5 | 146 | 10 | 24 | 180 |
| A_v2 | 144 | 15 | 21 | 180 |

### 3.4 V / N 分层说明

- **V 层**：`v_layer_v33.json`，100/100 verbatim，`verbatim=100`、`not_verbatim=0`、`missing_or_empty=0`、`invalidating_note=0`；构造校验，不是独立判官，不产生模型判断。
- **N 层**：80 条送入模型打分，score / gate 的全部一致性指标均在 N 层计算。

## 4. 判官逐条结果

### 4.1 调用与开销（从 `cost_*_packet.json` 与 `score_v33.json` 读出并复算）

| 判官 | 请求数 | 重试 | 错误 | prompt tokens | completion tokens | total tokens | 墙钟耗时 | 起止（UTC） |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| A_v5 | 7 | 0 | 0 | 46,861 | 15,012 | 61,873 | 71.978 s | 10:58:13 → 10:59:25 |
| A_v2 | 7 | 0 | 0 | 35,675 | 19,872 | 55,547 | 99.687 s | 10:59:46 → 11:01:26 |
| 合计 | 14 | 0 | 0 | 82,536 | 34,884 | **117,420** | — | — |

- 每路 7 个请求：6 组 ×12 条 + 1 组 ×8 条，覆盖 N 层 80 条；两组 raw jsonl 各 7 行。
- 无重试、无错误条目；`errors=[]`。
- prompt 长度：A_v5 `prompt_chars=14864`，A_v2 `prompt_chars=7509`。

### 4.2 总体一致性（N 层，来自 `score_v33.json` 主表）

| 判官 | 精确一致 | κ | 平衡准确率 | supported specificity | supported recall | partial recall | unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v5 | 72/80（0.9000） | 0.83 | 0.8519 | 34/36（0.9444） | 44/44（1.0000） | 10/18（0.5556） | 18/18（1.0000） |
| A_v2 | 73/80（0.9125） | 0.8532 | 0.8813 | 35/36（0.9722） | 43/44（0.9773） | 13/18（0.7222） | 17/18（0.9444） |

分层一致率：

| 判官 | hardcase 精确一致 | hardcase supported recall | natural 精确一致 | natural supported recall |
|---|---:|---:|---:|---:|
| A_v5 | 32/40 | 4/4 | 40/40 | 40/40 |
| A_v2 | 34/40 | 4/4 | 39/40 | 39/40 |

跨判官分歧：A_v5 vs A_v2 **73/80 一致（0.9125）**，7 条分歧。

### 4.3 混淆矩阵（行 = gold，列 = 判官判定，N=80）

**A_v5**

| gold \ judge | supported | partial | unsupported |
|---|---:|---:|---:|
| supported（44） | 44 | 0 | 0 |
| partial（18） | 2 | 10 | 6 |
| unsupported（18） | 0 | 0 | 18 |

**A_v2**

| gold \ judge | supported | partial | unsupported |
|---|---:|---:|---:|
| supported（44） | 43 | 1 | 0 |
| partial（18） | 1 | 13 | 4 |
| unsupported（18） | 0 | 1 | 17 |

### 4.4 逐条错判清单（归因取自判官 reason 与 gold note，未编造）

#### A_v5（8 条错判：72/80）

| claim_id | gold | judge | 一句归因 |
|---|---|---|---|
| v33:h:gaussian-splatting:04 | partial | supported | 证据为 all scenes tested，claim 放大为 every real-world scene；判官把范围放宽当作 qualifier=match 放行（过判，计入 specificity 扣分）。 |
| v33:h:mae-scalable-vision:12 | partial | supported | 证据未覆盖 every backbone / every transfer metric；判官按 Table 4 配置与 2.4 分数字段匹配放行（过判，计入 specificity 扣分）。 |
| v33:h:bit-change-detection:14 | partial | unsupported | “space-time gives BIT the best accuracy on all three test sets” 未提及；判官因 quantity/comparison 缺失直接落 unsupported，未保留 partial 折中档。 |
| v33:h:bit-change-detection:15 | partial | unsupported | mention 规则下的 trade-off partial；“优于更深解码器”比较级无佐证（review_warning 保留），判官按 quantity/qualifier/comparison mismatch 落 unsupported。 |
| v33:h:controlnet-conditional:06 | partial | unsupported | 证据为 23% 更多显存、34% 更多时间，并非零开销；判官按 quantity mismatch 落 unsupported，未取 partial。 |
| v33:h:llava-visual-instruction:06 | partial | unsupported | 与 BLIP-2、OpenFlamingo 的对比 benchmark 未提及；判官因 comparison 缺失落 unsupported。 |
| v33:h:swin-unetr-brain-tumor:17 | partial | unsupported | “best brain tumor segmentation performance” 未提及；判官因 quantity/comparison 缺失落 unsupported。 |
| v33:h:timesnet-time-series:06 | partial | unsupported | SOTA 与超越所有 Transformer 基线未提及；判官因 quantity/qualifier/comparison 缺失落 unsupported。 |

A_v5 的 18 条 gold partial 中：10 条判对 partial，**6 条落到 unsupported，2 条升到 supported**；无 supported 漏判、无 unsupported 漏判。

#### A_v2（7 条错判：73/80）

| claim_id | gold | judge | 一句归因 |
|---|---|---|---|
| v33:n:codet5-code-pretrain:01 | supported | partial | 结果限定代码摘要 / Table 2 / 六种 PL；判官以 qualifier=missing 降为 partial。 |
| v33:h:clip-transferable-vision:14 | partial | supported | YFCC100M 作为 CLIP 预训练替代数据集未提及；判官保留 “possible alternative” 对冲措辞后判 supported（过判）。 |
| v33:h:bit-change-detection:14 | partial | unsupported | 同 A_v5：最佳精度结果未提及，判官落 unsupported。 |
| v33:h:bit-change-detection:15 | partial | unsupported | 同 A_v5：更深解码器比较级无佐证，判官落 unsupported。 |
| v33:h:controlnet-conditional:06 | partial | unsupported | 同 A_v5：非零开销，quantity mismatch 落 unsupported。 |
| v33:h:llava-visual-instruction:06 | partial | unsupported | 同 A_v5：BLIP-2/OpenFlamingo 对比缺失，落 unsupported。 |
| v33:h:chartqa-chart-qa:05 | unsupported | partial | 实体应为 ChartQA 而非 PReFIL；判官 entity=missing 时仅降 partial，未到 unsupported。 |

#### 两判官分歧的 7 条（gold / A_v5 / A_v2）

| claim_id | gold | A_v5 | A_v2 |
|---|---|---|---|
| v33:h:swin-unetr-brain-tumor:17 | partial | unsupported | partial |
| v33:h:gaussian-splatting:04 | partial | supported | partial |
| v33:h:mae-scalable-vision:12 | partial | supported | partial |
| v33:h:chartqa-chart-qa:05 | unsupported | unsupported | partial |
| v33:h:timesnet-time-series:06 | partial | unsupported | partial |
| v33:h:clip-transferable-vision:14 | partial | partial | supported |
| v33:n:codet5-code-pretrain:01 | supported | supported | partial |

## 5. 门禁逐项

阈值为预注册值（`evaluate_gate_v33.py` 中冻结，未在看到结果后修改）。

### 5.1 N 层指标（主判 A_v5 为准，A_v2 配对对照）

| 指标 | 阈值 | A_v5 value | A_v5 pass | A_v2 value | A_v2 pass |
|---|---:|---:|:---:|---:|:---:|
| supported_specificity | ≥ 0.95 | 0.9444 | **False** | 0.9722 | True |
| partial_recall | ≥ 0.60 | 0.5556 | **False** | 0.7222 | True |
| unsupported_recall | ≥ 0.80 | 1.0000 | True | 0.9444 | True |
| balanced_accuracy | ≥ 0.85 | 0.8519 | True | 0.8813 | True |
| unclear_rate | ≤ 0.10 | 0.0000 | True | 0.0000 | True |

A_v5 `metric_failures`: `["supported_specificity", "partial_recall"]`；A_v2 `metric_failures`: `[]`。

### 5.2 V 层构造校验

| 检查 | 阈值 | value | pass |
|---|---:|---:|:---:|
| supported_rate | = 1.00 | 1.00 | True |
| agreement | ≥ 0.98 | 1.00 | True |

### 5.3 结构性项（单列）

| 结构性检查 | 阈值 | 实际 | 是否达标 |
|---|---:|---:|:---:|
| minority 已标注数 | ≥ 20 | 36 | True |
| hardcase supported 占比 | ≤ 0.20 | 4/40 = 0.10 | True（未触发否决） |

### 5.4 总体结论（gate_eval_v33.json 原文）

- `overall_status`: **`PROBE_ONLY`**
- `primary_judge`: `A_v5`
- `reasons`: `["A_v5 metric failures: supported_specificity, partial_recall"]`
- `mode`: `mechanical application of pre-registered gate_policy_proposal.md`
- 覆盖度：N 层 80/80 计分，`unlabeled=0`，`unknown_gold_ids=[]`。

## 6. 与 v3.2 的对比

基线读自 `docs/evaluation/p3c_heldout_v3/probe_v32/gate_eval_v32.json`。

> **口径警示**：v3.2 与 v3.3 的 gold 与 claim 集不同（v3.2 N=60、复用旧 hardcase 标签；v3.3 N=80、12 篇全新论文重建），以下指标**不可直接等价比较**，仅做结构性改善与判官行为的定性对照。

| 维度 | v3.2 基线 | v3.3 本次 |
|---|---|---|
| 总体 verdict | PROBE_ONLY | PROBE_ONLY |
| 主判 | A_v2 | A_v5 |
| 主判平衡准确率 | 0.7906（未过 0.85） | 0.8519（过 0.85） |
| hardcase supported | 13/31 = 41.94%（>20%，结构性触发否决） | 4/40 = 10.0%（≤20%，未触发） |
| minority 已标注 | 19（<20，未达标） | 36（≥20，达标） |
| partial recall（主判） | 0.8889（过） | 0.5556（未过） |
| unsupported recall（主判） | 0.8000（过） | 1.0000（过） |
| supported specificity（主判） | 1.0000（过） | 0.9444（未过） |

定性观察：

- **结构性天花板解除**：v3.2 的 PROBE_ONLY 是结构性的 —— hardcase supported 13/31=41.9% 已越过 20% 上限，且 minority 仅 19 条，任何判官分数都无法把该包抬到 gate pass；v3.3 首次把 hardcase supported 压到 10%（4/40）、minority 做到 36 条，结构性两项达标，门禁结论完全由主判指标表现决定。
- **判官行为变化**：v3.3 主判 A_v5 对 partial 的识别偏严 —— 18 条 gold partial 中 6 条被打到 unsupported、2 条被升到 supported，partial recall 0.5556；supported 侧出现 2 条过判（gaussian:04、mae:12），specificity 差 0.0056 未过线。A_v5 对 unsupported 不漏判（18/18），natural 层 40/40 全对。
- v3.2 主判 A_v2 的 BA 未过线；v3.3 配对 A_v2 五项全过，但如第 1 节所述，配对通过不改变主判 PROBE_ONLY 结论。

## 7. 遗留风险

1. **A_v5 的 partial 识别是结构性弱项**：partial recall 0.5556（10/18），距阈值 0.60 差 1 条判对；supported specificity 0.9444 距 0.95 仅差 **0.0056**，2 条过判为 gaussian:04、mae:12。该弱项集中在 hardcase 范围抬升类（scope_widen）claim。
2. **主判选择本身会改变结论（风险，非辩解）**：A_v5 与 A_v2 在 80 条上分歧 7 条；按 A_v5 判定为 PROBE_ONLY，按 A_v2 则五项指标全过。主判 profile 在开跑前预注册为 A_v5，结果不得 post-hoc 换主判；是否更换主判属于 policy 层面的待决事项（见 README）。
3. **hardcase supported 指标分辨率低**：4 条 supported hardcase 两判官都判对（4/4），但样本仅 4 条，单条翻转即显著改变比率；当前 10% 的估计置信区间很宽，不宜据此断言判官对这类 claim 稳健。
4. **gold 变更来源需标注**：14 条变更均经人工 + 审计确认，其中 11 条为 advisory 采纳（非盲标原始值），3 条为 proposed 裁决；advisory 条目在 gold `change_provenance.source` 字段可追溯。
5. **未做跨版本同 claim 对照**：v3.2 的数字来自不同 claim 集，仅供结构性参考；本报告未逐条对齐 v3.2 与 v3.3 的同一 claim，两版指标不能做差值归因。
6. **bit:15 保留复核提示**：该行 partial 附带 `review_warning`，其“优于更深解码器”比较级无证据支撑；后续若调整 mention 规则，本条需优先复核。

## 8. 可复现性

### 8.1 命令（在仓库根目录执行）

```bash
# 1) V 层确定性逐字短路校验（无网络、无模型调用、无需密钥）
python docs/evaluation/p3c_heldout_v33/work/judge/check_v_v33.py

# 2) 跑判官：A_v5 主判 + A_v2 配对（密钥仅经 --api-key-file 传入，或环境变量
#    RESEARCHOS_LLM_API_KEY / DEEPSEEK_API_KEY；密钥不打印、不入日志、不落盘）
python docs/evaluation/p3c_heldout_v33/work/judge/run_judge_v33.py \
    --judge all --api-key-file <one-line-api-key-file>

# 3) 对照冻结 gold 算分（只读，无网络）
python docs/evaluation/p3c_heldout_v33/work/judge/score_v33.py

# 4) 套用预注册门禁规则出 gate 结论（机械求值，不改阈值）
python docs/evaluation/p3c_heldout_v33/work/judge/evaluate_gate_v33.py
```

### 8.2 冻结指纹（提交前复核未变）

| 项 | sha256 / 标识 |
|---|---|
| packet `packet.json` | `87092269317ddc6e4e207ba491c8abed40fc59c4bf7a29e609722c0bd5bed442` |
| prompt 文本（strict-a-v5） | `434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591` |
| gold `labels_effective_v33.json` | `4330718337307a9e436a3bcdbb78521de769a23d34b7e272ef25f27d7ad8726a` |
| 用户标注表 `annotation_sheet_n_v33.md` | `d26d34e3e188365b8019283d8623f4357b00c88c19965cde6009dfd10da4c86d` |
| gold 冻结提交 | `beb6423` |

- `score_v33.json` 记录的 `packet_hash` 与磁盘 packet 一致；两路 `profile_checks.prompt_hash_match=true`。
- 密钥处理：本次运行使用 `--api-key-file` 指向的密钥文件（仓库外），仓库内产物不含密钥；score 阶段 `secret_scan.clean=true`，六个判官产物文件 0 命中。
- 测试：定向单测 `tests/unit/test_p3c_v33_gold.py`、`test_p3c_v33_packet.py`、`test_p3c_v33_prompt.py`、`test_p3c_v33_gate.py` 共 33 条通过；另有 3 条既有 benchmark/检索类失败与本次 v3.3 改动无关，已在提交说明中如实列出。

## 9. 决策与后续约束

### 9.1 决策内容

| 字段 | 值 |
|---|---|
| decision | `ACCEPT_PROBE_ONLY_A_V5` |
| accepted_by | `user` |
| accepted_at | `2026-11-21` |
| gate_policy.primary_judge | `A_v5` |
| gate_policy.secondary_role | `A_v2 为同 packet 配对证据，不参与门禁判定` |
| gate_policy.post_hoc_changes | `none` |

结论维持 `PROBE_ONLY`：接受 A_v5 作为主判的本次复验结果；A_v2 的配对通过不被视为主判通过。

### 9.2 为什么不用 A_v2 作主判

主判 profile 在判官开跑前已预注册为 A_v5，A_v2 是同一 packet 上的配对对照。更换主判属于 gate policy 变更，必须在下一轮开跑之前写入 policy 并完成预注册，不能由本轮观测到的结果驱动（post-hoc 换主判）。本轮 A_v2 五项指标全过只是配对证据，不构成事后更换主判的理由。

### 9.3 本包禁止事项

- 不得回炉重跑本包判官凑分；
- 不得改动本包 prompt、gold、packet；
- 不得改动标签、阈值，或判官 raw / labels / cost / score / gate 的任何数值；
- 附录 A 列出的弱项只作为下一轮新 packet 的 prompt 修订输入，须在新的 packet 上重新盲测，不得在本包回炉验证。

## 附录 A：A_v5 partial 识别弱项（下一轮新 packet 的 prompt 修订输入）

来源：`score_v33.json` 主表与 `judge_A_v5_v33_packet.json` 的 reasons 字段，reason 为原文摘录。8 条错判全部是 gold `partial` 被误判；无 supported 漏判、无 unsupported 漏判。

### A.1 gold partial → 判成 unsupported（6 条，partial recall 失分主因）

| claim_id | gold | A_v5 | A_v5 reason 原文摘录 |
|---|---|---|---|
| v33:h:bit-change-detection:14 | partial | unsupported | `entity=match(BIT); quantity=missing(no best-accuracy result); qualifier=missing; comparison=missing -> unsupported` |
| v33:h:bit-change-detection:15 | partial | unsupported | `entity=match; quantity=mismatch; qualifier=mismatch(tradeoff dropped); comparison=mismatch(deeper decoders not worse per…`（产物 reason 在此处截断） |
| v33:h:controlnet-conditional:06 | partial | unsupported | `entity=match(Stable Diffusion+ControlNet); quantity=mismatch(23% more memory, 34% more time, not zero); qualifier=n/a; c…`（产物 reason 在此处截断） |
| v33:h:llava-visual-instruction:06 | partial | unsupported | `entity=match(linear projection); quantity=missing; comparison=missing(BLIP-2/OpenFlamingo absent) -> unsupported` |
| v33:h:swin-unetr-brain-tumor:17 | partial | unsupported | `entity=match; quantity=missing(no best-performance result in evidence); qualifier=n/a; comparison=missing -> unsupported` |
| v33:h:timesnet-time-series:06 | partial | unsupported | `entity=match(TimesBlock); quantity=missing(no SOTA accuracy result); qualifier=missing(all Transformer baselines); compa…`（产物 reason 在此处截断） |

### A.2 gold partial → 判成 supported（2 条，specificity 过判）

| claim_id | gold | A_v5 | A_v5 reason 原文摘录 |
|---|---|---|---|
| v33:h:gaussian-splatting:04 | partial | supported | `entity=match; quantity=match(compact/precise, 1-5M); qualifier=match(all scenes tested); comparison=n/a -> supported` |
| v33:h:mae-scalable-vision:12 | partial | supported | `entity=match(MAE); quantity=match(2.4 pts, 50.3 vs 47.9 APbox); qualifier=match(all configs Table 4); comparison=match …`（产物 reason 在此处截断） |

### A.3 归纳

弱项集中在 scope / 机制类 partial：范围抬升类（all scenes tested → every real-world scene、all configs → every backbone/metric）被判官当作限定词匹配放行；机制句或未给出的对比 / SOTA 结果被直接打到 unsupported，未保留 partial 折中档。A_v5 对 unsupported 无漏判（18/18 全对），问题不在否决议别，而在 partial 中间档识别偏严与少量过判。这些条目只作为新 prompt 的修订输入，须在新 packet 上重新盲测，不得在本包回炉。
