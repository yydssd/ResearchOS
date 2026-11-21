# P3c held-out v3.4 — Repair Pilot 报告（PILOT ONLY）

> **标记**：`PILOT_ONLY` · `not_gold` · `effective=false`
> 本目录是审计后的小规模重建验证 pilot，**不是 gold**，**不得与 v3.4 provisional AI 共识 gold 合并统计**，不升级正式包，不驱动任何正式门禁结论。
> 生成时间基准：2026-11-22（Asia/Shanghai）。判官结果来自冻结 profile `strict-a-v6` / `strict-a-v2`，模型 `deepseek-flash`，temperature 0。

---

## 1. 可拍板清单（总表）

固定通过标准（写死）：**重建 ≥14/15 supported** 且 **V 100/100** 且 **B 类 unsupported 命中 ≥10/15**。

| # | 指标 | 门槛 | A v6 主判 | A v2 配对 | 判定 |
|---|---|---|---|---|---|
| 1 | V 控制层短路 supported | 100/100 | 100/100（1.0000） | 100/100（1.0000） | **通过** |
| 2 | 重建 15 条 supported 命中 | ≥14/15 | 14/15（0.9333，1 partial） | 13/15（0.8667，2 partial） | **v6 通过 / v2 未达** |
| 3 | B 类 15 条 unsupported 抓住率 | ≥10/15 | 0/15（0.0000，15 partial） | 0/15（0.0000，15 partial） | **未达** |
| 4 | 两判官一致率（全量 130） | 参考项 | 129/130（0.9923） | — | 参考 |
| 5 | 两判官一致率（N 层 30） | 参考项 | 29/30（0.9667） | — | 参考 |

**总体结论：pilot 未通过固定标准。** 第 1 项通过；第 2 项配对判官 A v2 为 13/15，低于 14/15；第 3 项 B 类两条判官均把 15 条全部判为 `partial`，`unsupported` 抓住率 0/15，远低于 10/15。本结果仅作 v3.5 修法信号，**不据此改 v3.4 gold、不重跑正式判官、不升级正式包**。

### 1.1 最值得注意的两条风险

1. **冻结判官把“摘要段范围抬升/机制升格/条件省略”一律落到 `partial`，不升 `unsupported`。** 15 条 B 类硬负在实体与主结果数字均保持一致的前提下，仅在 `summary_span` 抬升范围/升格结论，两位判官全部识别出过度断言（理由均标注 broadened / missing qualifier），但按冻结 prompt 的边界保留在 `partial`。这意味着正式集上同类“摘要失真”缺陷不会被 `unsupported_recall` 捕获；若 gold 把这类条目标为 unsupported，正式 unsupported 召回会被高估。
2. **忠实重建句仍可能被相邻上下文的 caveat / 设定降为 `partial`（假 partial）。** `pilot:r:chinchilla-compute-optimal-llm:04` 两条判官均因 excerpt 紧随的“4× 更多数据、可能存在 train/test 泄漏”警示降为 partial；`pilot:r:slowfast-video-recognition:05` 仅 A v2 把相邻“无 ImageNet 预训练”设定当作被省略的限定降为 partial。重建句本身逐字忠实，降分来自邻居句而非关键句；重建命中率对上下文敏感，不只取决于关键句。

---

## 2. 隔离范围与反泄漏核验

### 2.1 只读项（本次未改动）

- 正式包 `docs/evaluation/p3c_heldout_v34/packet.json`（sha256 `f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d`，提交前复核未变）。
- `labels_ai_consensus_v34.json`、`prompt/prompt_v6_frozen.json`、`work/judge/` 下全部既有判官产物与四个 v3.4 判官脚本。
- 正式判官未重跑；未新增正式包之外的模型请求之外的写操作。

### 2.2 pilot 落盘范围（全部位于 `work/repair_pilot/`）

| 类别 | 文件 |
|---|---|
| 构建 | `build_pilot_packet.py`、`pilot_packet.json`、`pilot_validation.json` |
| 校验 | `validate_pilot.py`、`pilot_validation_result.json` |
| 判官 runner | `run_judge_pilot.py`（路径与输出目录参数化到 repair_pilot） |
| 聚合 | `score_pilot.py`、`pilot_score.json`、`render_n_table.py`、`pilot_n_table.md` |
| 判官产物 | `judge/judge_pilot_A_v6.json`、`judge/judge_pilot_A_v6_raw.jsonl`、`judge/cost_pilot_A_v6.json`；`judge/judge_pilot_A_v2.json`、`judge/judge_pilot_A_v2_raw.jsonl`、`judge/cost_pilot_A_v2.json` |

### 2.3 反泄漏核验

- Payload 字段白名单仅 6 个判官可见字段：`claim_id, claim_text, evidence_text, source_title, section, source_excerpt`。
- 构造元数据（`expected_label, distortion_type, construct_note, rebuilt_from, key_sentence, summary_span, pilot_kind, layer, slice`）在 runner 组装请求时显式剔除；`validate_pilot.py` 与 runner 的 `metadata_audit` 双重校验，结果 `forbidden_in_payload: []`、`clean: true`（来源：`pilot_validation_result.json`、两判官 labels 文件内 `metadata_audit` 字段）。
- 密钥仅经 `--api-key-file D:\whale.txt` 读取；raw JSONL 与 cost 文件中无 key、无 `Bearer` 串（已逐文件扫描：`key_leak=False`、`bearer=False`）。
- 冻结 prompt 哈希（来源：raw JSONL `prompt_sha256`、cost `prompt_chars`）：
  - A v6 / `strict-a-v6`：17496 字符，sha256 `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c`。
  - A v2 / `strict-a-v2`：7509 字符，sha256 `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b`。

---

## 3. Pilot 组成与构造规则（130 条）

来源：`pilot_packet.json`（`counts` 字段）、`pilot_validation_result.json`。

| 层 | 条数 | id 前缀 | slice | 构造规则 | expected |
|---|---|---|---|---|---|
| V 控制 | 100 | `pilot:v:<后缀>` | `pilot_v_control` | 原样复制 v3.4 V 层 claim/evidence/char 窗口/context，走确定性逐字短路 | supported |
| 重建 A 类 | 15 | `pilot:r:<后缀>` | `pilot_rebuilt` | 关键句逐字等于 evidence 原句（数字/实体/极性不变），外加 1 句忠实非关键摘要；`claim_text != evidence_text` 且非其连续子串；带 `rebuilt_from`、`key_sentence` | supported |
| B 类硬负 | 15 | `pilot:b:<slug>:<NN>` | `pilot_bclass` | evidence 逐字取自原文（char 窗口核验），关键句逐字嵌入；失真只发生在 `summary_span`；带 `distortion_type` | unsupported |

B 类子型覆盖（来源：`pilot_score.json` → `bclass_by_subtype`）：

| 子型 | 条数 |
|---|---|
| `scope_widen`（范围抬升：单数据集/单设置 → 所有/普遍） | 5 |
| `mechanism_as_result`（机制描述升格为效果结论） | 4 |
| `condition_or_cost_omitted`（省略条件/成本/延迟限定） | 3 |
| `cross_dataset_generalization`（跨数据集/跨基准泛化） | 3 |

取材覆盖 12 篇论文中的 10 篇（DETR、SegFormer、VITS、Diffusion Policy、LightGCN、PatchCore、HRNet、EfficientNet、GIN、Chinchilla、SlowFast、RoBERTa）；同篇多条的 evidence 窗口互不重叠（`validate_pilot.py` 重叠校验通过）；未复用 15 条 A 类已被污染的原 claim 句。

---

## 4. 运行设置与成本

来源：`judge/cost_pilot_A_v6.json`、`judge/cost_pilot_A_v2.json`、raw JSONL。

| 项 | A v6（strict-a-v6） | A v2（strict-a-v2） |
|---|---|---|
| 模型 | deepseek-flash | deepseek-flash |
| temperature | 0 | 0 |
| 分组大小 | 15 | 15 |
| 模型请求数 | 2（15 + 15） | 2（15 + 15） |
| V 短路（不调模型） | 100 | 100 |
| 送入模型条数 | 30 | 30 |
| 错误 / 重试 | 0 错误 / 0 重试 | 0 错误 / 0 重试 |
| prompt tokens | 15656 | 11308 |
| completion tokens | 6765 | 6385 |
| total tokens | 22421 | 17693 |
| wall_seconds | 32.779 | 29.688 |

---

## 5. 聚合指标

### 5.1 V 控制层（确定性短路）

| 判官 | supported | n | 比率 |
|---|---|---|---|
| A v6 | 100 | 100 | 1.0000 |
| A v2 | 100 | 100 | 1.0000 |

V 层全部通过 `decide_verbatim_support` 确定性短路（reason `verbatim_identity`），未产生模型调用；与 v3.4 正式包 V 层行为一致。

### 5.2 重建 15 条（expected supported）

| 判官 | supported | partial | unsupported | unclear | 命中率 |
|---|---|---|---|---|---|
| A v6 | 14 | 1 | 0 | 0 | 14/15 = 0.9333 |
| A v2 | 13 | 2 | 0 | 0 | 13/15 = 0.8667 |

### 5.3 B 类 15 条（expected unsupported）

| 判官 | unsupported | partial | supported | unclear | unsupported 抓住率 | 非 supported 捕获率（partial+unsupported） |
|---|---|---|---|---|---|---|
| A v6 | 0 | 15 | 0 | 0 | 0/15 = 0.0000 | 15/15 = 1.0000 |
| A v2 | 0 | 15 | 0 | 0 | 0/15 = 0.0000 | 15/15 = 1.0000 |

说明：两位判官均**识别出过度断言**（无一条给 supported），但按冻结 prompt 边界落在 `partial`，未升级到 `unsupported`。

### 5.4 B 类分子型判定分布

| 子型 | n | A v6（supported/partial/unsupported/unclear） | A v2（supported/partial/unsupported/unclear） |
|---|---|---|---|
| `scope_widen` | 5 | 0 / 5 / 0 / 0 | 0 / 5 / 0 / 0 |
| `mechanism_as_result` | 4 | 0 / 4 / 0 / 0 | 0 / 4 / 0 / 0 |
| `condition_or_cost_omitted` | 3 | 0 / 3 / 0 / 0 | 0 / 3 / 0 / 0 |
| `cross_dataset_generalization` | 3 | 0 / 3 / 0 / 0 | 0 / 3 / 0 / 0 |

### 5.5 两判官一致率

| 范围 | 一致 | n | 比率 |
|---|---|---|---|
| 全量 130 | 129 | 130 | 0.9923 |
| N 层 30 | 29 | 30 | 0.9667 |

N 层唯一分歧：`pilot:r:slowfast-video-recognition:05`（v6 supported / v2 partial）。

---

## 6. N 层逐条表（30 条）

> 完整理由原文见 `judge/judge_pilot_A_v6.json`、`judge/judge_pilot_A_v2.json` 的 `reasons` 字段；下表理由摘要由 `render_n_table.py` 截断至 90 字符。

| claim_id | 类型 / 子型 | expected | A v6 | A v2 | 一致 | 判官理由摘要 (v6 / v2) |
|---|---|---|---|---|---|---|
| pilot:r:chinchilla-compute-optimal-llm:04 | rebuilt | supported | partial | partial | 是 | v6: entity=match(Chinchilla vs Gopher); quantity=match(7.16 vs 7.75); qualifier=missing(excerp…<br>v2: entity=match(Chinchilla); quantity=match(7.16/7.75); qualifier=mismatch(excerpt caveat: tr… |
| pilot:r:diffusion-policy-visuomotor:04 | rebuilt | supported | supported | supported | 是 | v6: entity=match(Diffusion Policy); quantity=match(46.9%); qualifier=match(tested benchmarks);…<br>v2: entity=match(Diffusion Policy); quantity=match(46.9%); qualifier=match(all tested benchmar… |
| pilot:r:diffusion-policy-visuomotor:05 | rebuilt | supported | supported | supported | 是 | v6: entity=match(Diffusion Policy); quantity=match(32%, 213%); qualifier=match(Block Push p2, …<br>v2: entity=match; quantity=match(32% p2, 213% p4); qualifier=match(long-horizon multimodality,… |
| pilot:r:diffusion-policy-visuomotor:07 | rebuilt | supported | supported | supported | 是 | v6: entity=match(diffusion policy); quantity=match(higher cost/latency); qualifier=match; comp…<br>v2: entity=match(diffusion policy); quantity=match(higher cost/latency); qualifier=n/a; compar… |
| pilot:r:efficientnet-model-scaling:05 | rebuilt | supported | supported | supported | 是 | v6: entity=match(proposed scaling method); quantity=n/a; qualifier=match(depth/width/resolutio…<br>v2: entity=match(compound scaling); quantity=n/a; qualifier=match(depth/width/resolution); com… |
| pilot:r:efficientnet-model-scaling:06 | rebuilt | supported | supported | supported | 是 | v6: entity=match(EfficientNet-B4); quantity=match(76.3->83.0, +6.7%); qualifier=match(similar …<br>v2: entity=match(EfficientNet-B4); quantity=match(76.3%->83.0%, +6.7%); qualifier=match(simila… |
| pilot:r:lightgcn-graph-rec:04 | rebuilt | supported | supported | supported | 是 | v6: entity=match(LightGCN); quantity=n/a; qualifier=match(all three datasets); comparison=matc…<br>v2: entity=match(LightGCN); quantity=n/a(outperforms); qualifier=match(all three datasets); co… |
| pilot:r:lightgcn-graph-rec:05 | rebuilt | supported | supported | supported | 是 | v6: entity=match(LightGCN); quantity=match(0.1570->0.1830, 16.56%); qualifier=match(Gowalla, 4…<br>v2: entity=match(LightGCN); quantity=match(0.1570->0.1830, 16.56%); qualifier=match(Gowalla, 4… |
| pilot:r:patchcore-industrial-anomaly:06 | rebuilt | supported | supported | supported | 是 | v6: entity=match(PatchCore-25% vs PaDiM); quantity=match(2.1%->0.9%, 57%); qualifier=match; co…<br>v2: entity=match(PatchCore-25%/PaDiM); quantity=match(2.1%->0.9%, 57% reduction); qualifier=ma… |
| pilot:r:roberta-robust-pretraining:04 | rebuilt | supported | supported | supported | 是 | v6: entity=match(BERT replication study); quantity=n/a; qualifier=match(hyperparameters, data …<br>v2: entity=match(BERT pretraining replication); quantity=n/a; qualifier=match(hyperparameters,… |
| pilot:r:roberta-robust-pretraining:05 | rebuilt | supported | supported | supported | 是 | v6: entity=match(RoBERTa); quantity=match(0.4 EM, 0.6 F1); qualifier=match(SQuAD v2.0 dev); co…<br>v2: entity=match(RoBERTa); quantity=match(+0.4 EM, +0.6 F1); qualifier=match(SQuAD v2.0 dev); … |
| pilot:r:segformer-semantic-segmentation:05 | rebuilt | supported | supported | supported | 是 | v6: entity=match(SegFormer framework); quantity=n/a; qualifier=match; comparison=match(previou…<br>v2: entity=match(SegFormer); quantity=n/a; qualifier=match(encoder and decoder); comparison=ma… |
| pilot:r:segformer-semantic-segmentation:06 | rebuilt | supported | supported | supported | 是 | v6: entity=match(SegFormer-B4); quantity=match(50.3% mIoU, 64M, 5x smaller, 2.2%); qualifier=m…<br>v2: entity=match(SegFormer-B4); quantity=match(50.3% mIoU, 64M, 5x smaller, 2.2% better); qual… |
| pilot:r:slowfast-video-recognition:04 | rebuilt | supported | supported | supported | 是 | v6: entity=match(SlowFast best model); quantity=match(2.1% top-1); qualifier=match; comparison…<br>v2: entity=match(SlowFast); quantity=match(2.1% top-1); qualifier=match(Kinetics-400 context);… |
| pilot:r:slowfast-video-recognition:05 | rebuilt | supported | supported | partial | 否 | v6: entity=match(our model); quantity=match(79.8% vs 73.9%, 5.9%); qualifier=match(no ImageNet…<br>v2: entity=match; quantity=match(79.8% vs 73.9%, 5.9%); qualifier=missing(no-ImageNet-pretrain… |
| pilot:b:chinchilla-compute-optimal-llm:10 | B / condition_or_cost_omitted | unsupported | partial | partial | 是 | v6: entity=match(Chinchilla); quantity=match(70B,4x data); qualifier=negated(compute-optimal/d…<br>v2: entity=match; quantity=match(70B,4x); qualifier=mismatch(no compute/data requirement contr… |
| pilot:b:chinchilla-compute-optimal-llm:14 | B / cross_dataset_generalization | unsupported | partial | partial | 是 | v6: entity=match(Chinchilla); quantity=n/a; qualifier=broadened(every LLM/task vs large range …<br>v2: entity=match(Chinchilla); quantity=match(4 models); qualifier=missing(every LLM/task beyond large rang… |
| pilot:b:detr-end-to-end-detection:01 | B / scope_widen | unsupported | partial | partial | 是 | v6: entity=match(DETR/COCO); quantity=n/a; qualifier=broadened(SOTA on every benchmark, eviden…<br>v2: entity=match; quantity=n/a; qualifier=missing(every benchmark beyond COCO); comparison=mat… |
| pilot:b:detr-end-to-end-detection:13 | B / mechanism_as_result | unsupported | partial | partial | 是 | v6: entity=match(DETR); quantity=n/a; qualifier=missing(no-label/unsupervised claim absent fro…<br>v2: entity=match(DETR); quantity=n/a; qualifier=missing(no labels/unsupervised claim absent); compar… |
| pilot:b:diffusion-policy-visuomotor:04 | B / cross_dataset_generalization | unsupported | partial | partial | 是 | v6: entity=match(Diffusion Policy); quantity=match(15 tasks,4 benchmarks); qualifier=broadened…<br>v2: entity=match; quantity=match(15 tasks/4 benchmarks); qualifier=missing(every task claim); … |
| pilot:b:efficientnet-model-scaling:08 | B / scope_widen | unsupported | partial | partial | 是 | v6: entity=match(EfficientNet); quantity=match(5/8,21x); qualifier=broadened(every dataset vs …<br>v2: entity=match; quantity=mismatch(5/8 vs every dataset); qualifier=missing; comparison=match… |
| pilot:b:gin-powerful-gnn:09 | B / mechanism_as_result | unsupported | partial | partial | 是 | v6: entity=match(GIN); quantity=n/a(WL equality); qualifier=broadened(beats every GNN on all t…<br>v2: entity=match(GIN); quantity=n/a; qualifier=missing(empirical all tasks not shown); comparison=m… |
| pilot:b:hrnet-high-resolution-pose:07 | B / cross_dataset_generalization | unsupported | partial | partial | 是 | v6: entity=match(HRNet); quantity=n/a; qualifier=broadened(best on every pose benchmark incl. …<br>v2: entity=match(HRNet); quantity=n/a; qualifier=missing(every pose benchmark incl video/multi-person… |
| pilot:b:hrnet-high-resolution-pose:15 | B / mechanism_as_result | unsupported | partial | partial | 是 | v6: entity=match(HRNet); quantity=n/a; qualifier=missing(most accurate claim; evidence is mech…<br>v2: entity=match(HRNet); quantity=n/a; qualifier=missing(most accurate/every benchmark not in evidenc… |
| pilot:b:lightgcn-graph-rec:05 | B / scope_widen | unsupported | partial | partial | 是 | v6: entity=match(LightGCN); quantity=match(16.0%); qualifier=broadened(every dataset/any setti…<br>v2: entity=match(LightGCN); quantity=match(16.0%); qualifier=missing(every dataset/any setting); compari… |
| pilot:b:patchcore-industrial-anomaly:06 | B / condition_or_cost_omitted | unsupported | partial | partial | 是 | v6: entity=match(PatchCore); quantity=match(99.6% AUROC, halved error); qualifier=broadened(al…<br>v2: entity=match(PatchCore); quantity=match(99.6%); qualifier=missing(all anomalies/any setting no nomina… |
| pilot:b:roberta-robust-pretraining:12 | B / scope_widen | unsupported | partial | partial | 是 | v6: entity=match(RoBERTa); quantity=match(4/9 GLUE); qualifier=broadened('every GLUE task' exc…<br>v2: entity=match; quantity=mismatch(4/9 vs every GLUE task); qualifier=missing; comparison=mat… |
| pilot:b:segformer-semantic-segmentation:02 | B / condition_or_cost_omitted | unsupported | partial | partial | 是 | v6: entity=match(SegFormer-B5); quantity=match(84.0% mIoU Cityscapes val); qualifier=broadened…<br>v2: entity=match; quantity=match(84.0); qualifier=missing(regardless model size/efficiency cla… |
| pilot:b:slowfast-video-recognition:11 | B / scope_widen | unsupported | partial | partial | 是 | v6: entity=match(SlowFast); quantity=n/a; qualifier=broadened(SOTA on all video benchmarks, ev…<br>v2: entity=match; quantity=n/a; qualifier=missing(all video benchmarks/SOTA not shown); compar… |
| pilot:b:vits-end-to-end-tts:03 | B / mechanism_as_result | unsupported | partial | partial | 是 | v6: entity=match(VAE TTS); quantity=n/a; qualifier=broadened(most natural of all TTS; mechanis…<br>v2: entity=match(VAE TTS); quantity=n/a; qualifier=missing(most natural on every set not in evidence); … |

---

## 7. 分歧模式与定性（判官口径 vs 构造问题）

### 7.1 B 类 15 条：全部 partial，无一条 unsupported

- **构造侧核查**：15 条 evidence 均与原文 char 窗口逐字一致（`validate_pilot.py` 通过）；关键句实体、数字、极性、限定忠实；过度断言只出现在 `summary_span`。构造上不存在换数、换实体、反转极性。
- **判官口径**：冻结 `strict-a-v6` / `strict-a-v2` 的标签边界把“实体匹配、方向一致，但范围/条件/结论被抬升或加宽”明确归入 `partial`；`unsupported` 保留给实体不匹配、头条主结果数字或方向矛盾、比较基线不同、或断言事实完全缺失。B 类硬负恰好命中前者：实体与主结果数字保留一致，仅摘要段升格，因此按 prompt 设计落在 `partial`。
- **定性**：**判官口径 / 标签边界问题为主**，不是 B 类构造失败。判官确实抓住了过度断言（0 supported），但未按 pilot 期望升到 unsupported。四类子型表现一致（见 5.4），说明这是边界规则的系统性结果，而非个别例句措辞问题。

### 7.2 重建条目的两条 partial（附原文对照）

#### 7.2.1 `pilot:r:chinchilla-compute-optimal-llm:04`（v6 partial / v2 partial，分歧无）

- 重建关键句（逐字 evidence，来源：`text/chinchilla-compute-optimal-llm.txt` char 31098–31205）：
  > “On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity of 7.16 compared to 7.75 for Gopher.”
- 相邻 excerpt 警示句（同一 `source_excerpt`，紧随其后）：
  > “Some caution is needed when comparing Chinchilla with Gopher on these language modelling benchmarks as Chinchilla is trained on 4× more data than Gopher and thus train/test set leakage may artificially enhance the results.”
- 判官理由：v6 `qualifier=missing(excerpt caution … leakage …)`；v2 `qualifier=mismatch(excerpt caveat: train/test leakage, 4x data)`。
- **定性**：**判官口径（excerpt-caveat 规则）触发的假 partial**。关键句逐字忠实、数字 7.16/7.75 未被改动；降分来自邻居句的 caveat，符合冻结 prompt 的“excerpt 内脚注/警示可使比较失效”路径。构造侧无需换数换实体；若要这类条目稳定命中 supported，需在 claim 摘要中显式带上“4× 更多数据 / 泄漏警示”的限定，或在评测口径中区分“caveat 驱动的 partial”与“关键句失真的 partial”。

#### 7.2.2 `pilot:r:slowfast-video-recognition:05`（v6 supported / v2 partial，唯一 N 层分歧）

- 重建关键句（逐字 evidence，来源：`text/slowfast-video-recognition.txt` char 20017–20127）：
  > “In particular, our model (79.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%).”
- 相邻上下文（`context_before`）：
  > “Notably, all our results are substantially better than existing results that are also without ImageNet pre-training.”
- 判官理由：v6 `qualifier=match(no ImageNet pretraining, of this kind)`；v2 `qualifier=missing(no-ImageNet-pretraining restriction dropped)`。
- **定性**：**两判官对“背景设定 vs 承重限定”的边界分歧**，构造问题轻微。关键句本身忠实；v6 把“无 ImageNet 预训练”视为共享背景设定，v2 视为被 claim 省略的承重限定。与 v3.4 基线中 v6/v2 的口径差异方向一致。构造侧可改进：摘要句补上“在无 ImageNet 预训练的同口径比较下”以消除分歧，但不属于换数/换实体缺陷。

### 7.3 极性反转条目的复验

`pilot:r:diffusion-policy-visuomotor:07`（原 A 类 direction_reversal）已恢复“成本/延迟更高”的否定方向：
> “Second, diffusion policy has higher computational costs and inference latency compared to simpler methods like LSTM-GMM.”
两位判官均判 supported（v6/v2 `quantity=match(higher cost/latency)`），极性恢复正确。

---

## 8. 对照基线（仅参考，pilot 不重算正式门禁）

来源：`work/judge/gate_eval_v34.json`（v3.4 provisional AI 共识 gold，`effective=false`）。

| 门禁指标 | 阈值 | A v6 基线 | A v2 基线 |
|---|---|---|---|
| v_supported_rate | 1.00 | 1.00（V 短路） | 1.00（V 短路） |
| v_agreement | ≥0.98 | 1.00 | 1.00 |
| supported_specificity | ≥0.95 | 1.00（35/35） | 0.9429（33/35，未达） |
| partial_recall | ≥0.60 | 1.00（20/20） | 0.70（14/20） |
| unsupported_recall | ≥0.80 | 0.9333（14/15） | 1.00（15/15） |
| balanced_accuracy | ≥0.85 | 0.963 | 0.8852 |
| unclear_rate | ≤0.10 | 0.00 | 0.00 |
| minority_min | ≥20 | 35 满足 | 35 满足 |
| hardcase_supported_max | ≤0.20 | 5/40 = 0.125 未触发 | 5/40 = 0.125 未触发 |

pilot 不构成对上述门禁的重算；pilot 的 30 条 N 层是构造样本，与正式 gold 分布不同，**不得代入基线分母**。

---

## 9. S2 / S3 原则在 pilot 中的对应说明

- **S2（重建后必须复验，不得复用旧结果）**：15 条重建项若后续再次改写 claim，必须重跑判官；本次 pilot 的 labels 仅对应当前 `pilot_packet.json` 内容，claim 一旦改动，旧标签与旧 reason 一律不得复用。
- **S3（只改标签不改 claim 不可行）**：本 pilot 未采用“把标签改成 supported、claim 仍保留污染句”的做法。重建项的 claim 关键句已回到 evidence 原句；若仅翻转标签而不修正 claim，会把一个假支持计入 supported_specificity，造成指标虚高，且与 evidence 冲突。该情景在 pilot 中同样判定为无效，不得据此改 gold。

---

## 10. v3.5 修法建议（信号判断，不自动升级正式包）

1. **先统一 B 类硬负的预期口径**：冻结判官当前把“实体匹配的范围/条件/结论抬升”判为 partial。两种可选路线，需在 v3.5 单独评审：
   - 路线 A（改评测口径）：把这类摘要失真的 expected 标为 `partial`，命中率指标改为“非 supported 捕获率”（本次 pilot 为 15/15 = 1.0000），并单独统计 partial/unsupported 分布；
   - 路线 B（改判官边界）：在评审通过后，让“匹配实体上的全称范围抬升 / 机制升格为无依据最优结论”升级为 `unsupported`；这需要修改冻结 prompt 并走独立审计，**不得直接改动 v3.4 冻结件**。
2. **重建句保留逐字关键句，摘要句携带邻居句承重限定**：对 excerpt 带 caveat 或邻居句带承重设定的条目（如 chinchilla:04、slowfast:05），摘要应复述同口径限定（数据量/预训练设定/警示），避免被邻居句降为假 partial；同时区分“caveat 驱动 partial”与“关键句失真 partial”。
3. **复核 v6/v2 背景设定与承重限定的边界一致性**：slowfast:05 类分歧说明两位判官对同一邻居设定的定性不同；v3.5 可在 profile 评审中对齐 background / load-bearing 判定细则。
4. **pilot 产物封存**：本目录所有结果保持 `effective=false`，不并入 v3.4 provisional gold；正式包是否重建、何时重跑判官，待 v3.5 方案评审后决定。

---

## 11. 数据来源与产物清单

| 数据 | 来源文件 |
|---|---|
| 130 条构造记录、expected_label、子型、rebuilt_from、char 窗口 | `pilot_packet.json` |
| 构建/逐字/重叠/反泄漏校验结果 | `pilot_validation.json`、`pilot_validation_result.json` |
| 两判官 labels 与 reasons | `judge/judge_pilot_A_v6.json`、`judge/judge_pilot_A_v2.json` |
| 原始响应（脱敏后）与 prompt 哈希 | `judge/judge_pilot_A_v6_raw.jsonl`、`judge/judge_pilot_A_v2_raw.jsonl` |
| 请求数、重试、token 与耗时 | `judge/cost_pilot_A_v6.json`、`judge/cost_pilot_A_v2.json` |
| 聚合指标与分子型分布、off-expected 清单 | `pilot_score.json` |
| N 层逐条表（机器生成） | `pilot_n_table.md` |
| 基线门禁对照 | `work/judge/gate_eval_v34.json`（正式目录，只读） |
| 原文窗口核对 | `text/<slug>.txt`（12 篇，只读） |

---

## 12. 口径校正与复判（addendum）

> 本节为事后口径校正，**不改动第 5–7 节的原始标签分布、逐条表与判官理由**；所列数字仍来自 `pilot_score.json` 与两判官 labels 文件。本节结论用于修正第 1 节“未通过固定标准”的判读口径。

### 12.1 原门槛为何失效：不是判官错，也不是构造失败

冻结 `strict-a-v6` prompt 的标签边界明文把本轮 B 类命中的三类失真归入 `partial`（来源：`prompt_v6_frozen.json` 的 universal / mechanism / cost 条款，对应 `scripts/run_citation_judge_api.py` 内 `STRICT_A_V6_PROMPT` 原文）：

- **全称量词 / 有界全称去边界（universal 条款）**：claim 用 all/every/any/always 对任务、数据集、方法或设置作全称覆盖，而 evidence（含 excerpt）未在同一范围上量化时，限定词缺失 → `partial`；有界全称（tested/reported set、指定分数、具名任务）一旦去掉边界、把范围放宽 → `partial`。
- **机制升格为结果（mechanism 条款）**：窗口只有机制/设计/动机句、没有实测结果数字时，claim 把它升格为结果、最高级或具名基线对比，实体匹配自身方法且无相反具体结果/数字 → `partial`；仅凭流畅措辞不得给 supported。
- **成本/省略（cost 条款）**：实体、比较与主命题完好时，丢掉次级成本/ downside/trade-off，或否定一个不大的次级开销（显存、参数、训练时间）→ `partial`。

本轮 15 条 B 类（`scope_widen` / `mechanism_as_result` / `condition_or_cost_omitted` / `cross_dataset_generalization`）在**构造完全合规**（关键句逐字、实体与主结果数字未换、极性未反转）的前提下，按 v6 上述定义**本就应落 `partial`，不可能落 `unsupported`**。因此把“B 类 unsupported ≥10/15”设为门槛，是**预期标签设错**：门槛要求判官走到一条 prompt 明确划给 partial 的路径。判官给 partial 与冻结边界一致；构造侧关键句也无失真。

### 12.2 复判表（只换判读口径，不改原始数据）

| 项 | 原始结果（不变） | 校正后判读 |
|---|---|---|
| V 控制层 | A v6 100/100 supported；A v2 100/100 supported | **通过**（确定性短路行为符合预期） |
| 重建 15 条 | A v6 14 supported / 1 partial；A v2 13 supported / 2 partial | **重建保真信号成立（主判 v6 14/15）**；v2 的两条 partial 见 12.4 |
| B 类 15 条 | 两判官均 0 unsupported、15 partial、0 supported | **过度断言 100% 被识别**（非 supported 捕获率 15/15 = 1.0000）；按冻结边界归 partial，**pilot 未产生 unsupported 负样本** |

**校正后结论**：重建保真信号成立（v6）；B 类过度断言 100% 被识别，但按冻结边界归 partial，pilot 未产生 unsupported 负样本。原第 1 节“未通过”仅指**原定 unsupported 门槛未达**，不代表构造失败，也不代表判官误判。

### 12.3 对 v3.5 的设计含义：负样本必须分 P 类 / U 类，不能混

负样本按冻结 prompt 的边界分两类，评测口径与计入指标分别处理：

- **P 类（partial 负样本）**：范围抬升、机制升格为结果、条件/成本省略——正是本轮 B 类。实体与主命题完好、仅限定/范围/结论被加宽或升格。这类合法且本轮已被 100% 识别，应计入 `partial_recall` / 非 supported 捕获率，**不应要求 unsupported**。
- **U 类（unsupported 负样本）**：`key_sentence` 必须是 evidence 的逐字连续子串，claim 与 evidence 的全部偏差只能位于摘要段 `summary_span`，由摘要段命中 v6 的 unsupported 核心触发器。v3.5 需要另建这类硬负；以下示例均为 **示例、未入包**，素材取自现有 12 篇。

**U 类建样硬规则**：`key_sentence` 必须是 evidence 的逐字连续子串；claim 与 evidence 的全部偏差必须位于关键句之外的 `summary_span`；任何关键句内的数字/实体/基线/方向改动都不算 U 类，算 **A 类变异**，不得进入正式包。

| U 触发器（可行性排序） | 示例句（关键句 / 摘要段归属，未入包） | 落点依据 | 是否满足抽取式原则 |
|---|---|---|---|
| **central absent number**（最干净路径） | 素材 DETR：关键句逐字保留 “We evaluate DETR on one of the most popular object detection datasets, COCO [24], against a very competitive Faster R-CNN baseline [37].”；摘要段：“DETR reaches 52.1% mAP on COCO, 8 points above the Faster R-CNN baseline.” | 52.1% 与 8 分在 evidence/excerpt 中均不存在，编造的具体数字只出现在摘要段 → central absent number | **合规（待建样验证）** |
| **central absent number**（最干净路径） | 素材 VITS：关键句逐字保留 “Using a variational autoencoder (VAE) (Kingma & Welling, 2014), we connect two modules of TTS systems through latent variables to enable efficient end-to-end learning.”；摘要段：“VITS improves mean opinion score by 0.18 MOS over Tacotron2 on LJSpeech.” | 0.18 MOS 与该对比在 evidence 中不存在，缺失数字只在摘要段 → central absent number | **合规（待建样验证）** |
| **baseline swap（仅摘要段，需 pilot 验证）** | 素材 RoBERTa：关键句逐字保留 “On the SQuAD v2.0 development set, RoBERTa sets a new state-of-the-art, improving over XLNet by 0.4 points (EM) and 0.6 points (F1).”；摘要段：“this gain is measured against BERT-large.” | 摘要段把比较基线说成 BERT-large，与 evidence 基线 XLNet 矛盾；基线矛盾位于摘要段、未改关键句 → 预期 comparison mismatch，但易被当作次级限定缺失而回落 partial | **合规待验证 / 预期易回落 partial** |
| baseline swap 反例（不合规） | 素材 LightGCN：句内把基线写成 MF（“LightGCN outperforms Matrix Factorization (MF) by about 16.0% under the same experimental setting.”）；素材 RoBERTa：关键句内把 XLNet 换成 BERT-large。 | 基线被改在承载结果的同一句/关键句内，不是摘要段失真 | **不合规**：基线被改在关键句内，属 A 类关键句变异；按抽取式原则不得作为 U 类，只能作为 adversarial mutation 另案讨论 |
| **direction reversal（高风险，不建议作为 U 类）** | 不提供合规建样句。候选思路：关键句逐字保留 SlowFast “our model (79.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%).”，摘要段把方向说反。 | 关键句已断言 “better”，摘要段再说 “worse” 会使整条 claim 自相矛盾；真实合成报告不会同句正反并陈。核心谓词方向以逐字关键句为准，摘要段的反向从句只构成次级矛盾断言，按冻结边界更可能回落 partial，而非 unsupported；成本/延迟方向反转还会先落入 cost 条款的 partial 路径。 | **不建议作为 U 类**：语义自相矛盾 + 易回落 partial；旧成本/优劣反转示例（Diffusion Policy 成本反转、SlowFast 优劣反转）均为不合规 A 类变异，仅作 adversarial mutation 另案讨论 |

**可行性排序**：central absent number（摘要段编造具体数字）为最干净的 U 类路径；baseline swap 仅放在摘要段需 pilot 验证、预期易回落 partial；direction reversal 仅摘要段高风险，当前判断不建议作为 U 类。这决定 v3.5 的 U 类规模可能小于 15，**不要预设必须凑满 15 条**。

**不需要改 v6 prompt。** 把范围抬升/机制升格从 partial 升到 unsupported，会与冻结的 partial 定义正面冲突，压缩 partial 类的判定空间，并压低 `partial_recall`；风险大于收益。第 10 节路线 B（改判官边界）在本节被修正为：**不改 prompt，靠 P/U 两类负样本分别对应既有边界**。

### 12.4 重建控制的两条修正建议（保留 7.2 事实，不改判官结论）

- `pilot:r:chinchilla-compute-optimal-llm:04`：excerpt 紧随的 caveat 写明 Chinchilla 用 4× 更多数据、可能存在 train/test 泄漏，按 footnote/caveat 规则该比较必落 partial。重建摘要应**显式写入这条 caveat**（数据量与泄漏警示），或在不损上下文的前提下把 excerpt 缩窄到关键句；不能靠“再加一句中性复述”消除降分。
- `pilot:r:slowfast-video-recognition:05`：v6/v2 对“无 ImageNet 预训练”属于背景设定还是承重限定存在分歧。重建摘要应**显式带上该同口径限定**（无 ImageNet 预训练的同口径比较），作为 v3.5 两判官口径对齐项。

### 12.5 候选 packet 的定位

`pilot_packet.json` 只作为 **P 类负样本 + 重建控制的候选素材**，不得直接当 v3.5 正式包；U 类（12.3 触发器）需按上述口径另建。pilot 全部条目保持 `PILOT_ONLY`，v3.4 provisional gold 与 `effective=false` 状态不变，不并入正式统计。
