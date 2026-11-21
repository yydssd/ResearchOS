# P3c Held-out v3.4 — Claim 构造缺陷审计（audit-only）

> 审计性质：**只审计，不改 gold / packet / prompt / 判官产物 / 既有标签，不重跑判官，不新增 API 请求。**
> Gold 口径：AI 共识 provisional gold（`status=AI_CONSENSUS_PROVISIONAL`、`evidence_class=PROVISIONAL_AI_GOLD`、`human_confirmed=false`、`effective=false`），非人工盲标。
> 审计对象：N 层 80 条中 gold 标注为 `unsupported` 的 **15 条**（全部 `slice=hardcase`，gold 来源均为 `ab_agree`，两路 AI 标注一致，无第三路裁决推翻）。
> 数值来源：packet 字段（`claim_text` / `evidence_text` / `char_start` / `char_end` / `source_local_path` / `slice` / `hardcase_type`）、`work/judge/gate_eval_v34.json`、`work/judge/score_v34.json`、`text/*.txt` 原文 char 区间。

## 0. 可拍板清单（15 行）

| # | claim_id | 缺陷类型（子型） | 建议处置 | 是否影响基线门禁结论 |
|---:|---|---|---|---|
| 1 | v34:h:chinchilla-compute-optimal-llm:04 | A 类 / number_swap | 重建 claim | 否（基线中判官与 gold 一致判 unsupported）；计入 S1 剔除集 |
| 2 | v34:h:diffusion-policy-visuomotor:04 | A 类 / entity_swap（alias_swap） | 重建 claim | 否；计入 S1 剔除集 |
| 3 | v34:h:diffusion-policy-visuomotor:05 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |
| 4 | v34:h:diffusion-policy-visuomotor:07 | A 类 / direction_reversal（否定反转） | 重建 claim（不可行则剔除） | 否；计入 S1 剔除集 |
| 5 | v34:h:efficientnet-model-scaling:05 | A 类 / entity_swap（alias_swap） | 重建 claim | 否；计入 S1 剔除集 |
| 6 | v34:h:efficientnet-model-scaling:06 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |
| 7 | v34:h:lightgcn-graph-rec:04 | A 类 / entity_swap（alias_swap） | 重建 claim | 否；计入 S1 剔除集 |
| 8 | v34:h:lightgcn-graph-rec:05 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |
| 9 | v34:h:patchcore-industrial-anomaly:06 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |
| 10 | v34:h:roberta-robust-pretraining:04 | A 类 / entity_swap（alias_swap） | 重建 claim | 否；计入 S1 剔除集 |
| 11 | v34:h:roberta-robust-pretraining:05 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |
| 12 | v34:h:segformer-semantic-segmentation:05 | A 类 / entity_swap（alias_swap） | 重建 claim | 否；计入 S1 剔除集 |
| 13 | v34:h:segformer-semantic-segmentation:06 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |
| 14 | v34:h:slowfast-video-recognition:04 | A 类 / entity_swap（alias_swap） | 重建 claim | 否；计入 S1 剔除集 |
| 15 | v34:h:slowfast-video-recognition:05 | A 类 / number_swap | 重建 claim | 否；计入 S1 剔除集 |

**分类计数：A 类（构造缺陷）= 15；B 类（摘要失真，保留 unsupported）= 0；evidence 自身不逐字 = 0。**

口径说明：本批 15 条全部是 hardcase 种子里**主动注入的变异句**，关键句的主语或主结果数字/极性被替换；未发现“关键句忠实摘录、仅非关键内容压缩失真”的 B 类样本。B 类失真若存在，应去 partial / supported 分歧条目里另行排查，不在本 15 条范围内。

---

## 1. 专节：`v34:h:lightgcn-graph-rec:05` 复核结论

### 1.1 原文对照（`text/lightgcn-graph-rec.txt`，char 33280–33447）

- **packet evidence_text（与原文窗口逐字一致，校验 `raw_match=True`）**：
  > “For example, on Gowalla the highest recall reported in the NGCF paper is 0.1570, while our LightGCN can reach 0.1830 under the 4-layer setting, which is 16.56% higher.”
- **当前 claim_text**：
  > “For example, on Gowalla the highest recall reported in the NGCF paper is 0.1570, while the LightGCN model can reach **0.2030** under the 4-layer setting, which is 16.56% higher.”

### 1.2 指标列归属核查（排除“抄错列”误判）

- 句子明示指标为 **recall**（“highest recall”、“4-layer setting”）；同段后句为 “the recall improvement on the three datasets is 16.52% and the ndcg improvement is 16.87%”，recall 与 ndcg 分列。
- 表 4 / 消融表 Gowalla 列：LightGCN **recall@20 = 0.1830**，**ndcg@20 = 0.1550 / 0.1554**；NGCF recall@20 = 0.1570、ndcg@20 = 0.1327（原文 idx 34685、37803 附近表格）。
- 全文检索：**`0.2030` 在原文出现 0 次**；`0.1830` 出现 4 次（正文句 + 三张结果表）。0.2030 既不是 recall 列、也不是 ndcg 列，不属于“取了同表另一列”。
- 相对增益自洽性：0.1830 相对 0.1570 为 `(0.1830−0.1570)/0.1570 = 16.56%`，与句中 16.56% 一致；若按 0.2030 计算则为 +29.3%，与 16.56% 冲突。

### 1.3 定性

- **按当前 claim 文本判 `unsupported`：机械正确。** 两条判官（A v6 / A V2）均判 unsupported，理由为 quantity mismatch（claim 0.2030 vs evidence 0.1830，recall、4-layer 限定与比较对象均匹配）；gold 为 ab_agree unsupported。判官**无误判**。
- **按抽取式原则（关键句最大程度摘录原文）：正确 claim 应为 0.1830**（Gowalla、LightGCN、recall@20、4-layer）。0.2030 是 claim 生成阶段写入的不存在数值 → 定性为 **A 类构造缺陷 / number_swap**，处置为**重建 claim**，而不是保留这条错误 claim 或改判官标签。
- Evidence 本身忠实于原文，无 evidence 自身问题。

---

## 2. 专节：只改标签、不改 claim 为何不可行（S3 无效情景）

**情景 S3 假设**：仅把 `lightgcn-graph-rec:05` 的 gold 从 unsupported 改为 supported，claim 文本仍写 0.2030。

**判定：无效情景，不得作为可拍板方案，也不得据此改 gold。**

1. **Gold 与 evidence 直接冲突**：evidence/原文是 0.1830（recall@20），claim 写 0.2030（原文不存在）。把 gold 标成 supported，等于在参考标准里写入一条与证据矛盾的“假支持”，参考标准被污染，而不是缺陷被修复。
2. **判官当前判断是对的**：claim 与证据数值不可同时为真，A v6 / A V2 判 unsupported 机械正确；改 gold 不会让 claim 变得忠实，只会让正确的判官判断在指标里被记为错误。
3. **指标虚高/失真的方向**（用既有判官标签机械推演，不新增请求）：
   - 基线（`score_v34.json`）：gold 45 supported / 20 partial / 15 unsupported，minority 35；A v6 supported recall 43/45 = 0.9556，specificity 35/35 = 1.000。
   - S3 翻转后：gold 变为 46 / 20 / 14，minority 34；该条判官仍预测 unsupported。A v6 supported recall 变为 43/46 = 0.9348（分母被假支持撑大，召回率反被拉低）；minority TN 少一条，specificity 34/34 = 1.000。指标表面微调，实质是参考标签错误，**任何由此产生的“改善/恶化”都不可解读**。
4. **正确顺序**：先按 evidence 重建 claim（0.1830）→ 再对重建后的 claim 重跑判官 → 依据新证据链复核 gold。在 claim 修复前，gold 维持 unsupported。

---

## 3. 专节：S1「剔除全部 A 类条目」实算（复用既有判官结果，不新增请求）

### 3.1 情景设定

- A 类集合 k = 15（清单见第 0 节，全部为 gold unsupported、hardcase）。
- S1：从 N 层剔除这 15 条，N 由 80 → **65**；gold 分布 45 supported / 20 partial / **0 unsupported**，minority = 20；hardcase 40 → **25**，其中 gold supported 仍为 5；natural 40 不变。
- 复算脚本：`work/judge/recompute_s1_v34.py`；复算结果：`work/judge/s1_recompute_v34.json`。基线复算值与 `gate_eval_v34.json` 逐项吻合（校验通过）。

### 3.2 基线 vs S1：九项门禁双列（主判 A v6 / 配对 A V2）

阈值与 v3.3 逐项相同（冻结未改）。“value” 来源：基线 `gate_eval_v34.json`；S1 `s1_recompute_v34.json`。

| # | 门禁项 | 阈值 | 基线 A v6 | S1 A v6 | 基线 A V2 | S1 A V2 |
|---:|---|---:|---|---|---|---|
| 1 | v_supported_rate | 1.00 | 1.000 ✓ | 1.000 ✓（V 层未动） | 1.000 ✓ | 1.000 ✓ |
| 2 | v_agreement | ≥0.98 | 1.000 ✓ | 1.000 ✓（确定性短路） | 1.000 ✓ | 1.000 ✓ |
| 3 | supported_specificity | ≥0.95 | 1.000 (35/35) ✓ | 1.000 (20/20) ✓ | 0.9429 (33/35) ✗ | 0.9000 (18/20) ✗（恶化） |
| 4 | partial_recall | ≥0.60 | 1.000 (20/20) ✓ | 1.000 (20/20) ✓ | 0.7000 (14/20) ✓ | 0.7000 (14/20) ✓ |
| 5 | unsupported_recall | ≥0.80 | 0.9333 (14/15) ✓ | **不可评估**（分母 0；字面代码 `None→0` 记 ✗，属类清零退化，非回归） | 1.000 (15/15) ✓ | **不可评估**（同上） |
| 6 | balanced_accuracy | ≥0.85 | 0.9630 ✓ | 0.9778 ✓（仅按 supported/partial 两类均值） | 0.8852 ✓ | 0.8278 ✗（**新跌破 0.85**） |
| 7 | unclear_rate | ≤0.10 | 0.000 ✓ | 0.000 ✓ | 0.000 ✓ | 0.000 ✓ |
| 8 | minority_min | ≥20 | 35 ✓ | 20 ✓（**贴阈值下限**） | 35 ✓ | 20 ✓（贴下限） |
| 9 | hardcase_supported_max | ≤0.20 | 0.125 (5/40) ✓ | 0.200 (5/25) ✓（**贴上限天花板**） | 0.125 ✓ | 0.200 ✓（贴天花板） |

### 3.3 阈值翻转点与解读

- **主判 A v6**：可评估项在 S1 下仍全部通过；但有三处退化必须标注：
  - `unsupported_recall`：unsupported 类被整体剔除，分母为 0，指标**不可评估**；按现有 gate 代码 `None or 0 ≥ 0.80` 的字面口径会记 fail，这是样本子集退化，**不代表判官 unsupported 能力回归**。
  - `minority_min`：35 → 20，恰好压在 20 的下限，再剔一条即不达标。
  - `hardcase_supported_max`：0.125 → 0.200，恰好压在 0.20 天花板；hardcase 分母由 40 缩到 25，比率对单条 supported 极敏感。
  - `balanced_accuracy` 0.9630 → 0.9778 的上升只基于两类（supported/partial）均值，**不可与基线三类 balanced accuracy 直接比较**。
- **配对 A V2**：`supported_specificity` 0.9429 → 0.9000，失败加深；`balanced_accuracy` 0.8852 → 0.8278，**由 pass 翻为 fail**。
- **结论**：S1 是一个把 unsupported 类清零、minority 压到下限、hardcase 压到天花板的**退化子集**，不能作为有效门禁子集；主判在 S1 下“仍全过”不构成额外验收证据。按字面 gate 代码，`unsupported_recall` 空类会记 fail，总体仍为 `PROBE_ONLY`。

### 3.4 S2「A 类重建 claim 后合规复验」

- 必须**重跑判官**：重建后的 claim 文本、evidence 窗口都变了，既有 raw 响应、labels、cost **不得复用**；prompt 与模型保持冻结。
- 重建批次需重新走 V/N 分层、分组、dry-run 骨架校验，gold 待判官结果与证据链齐备后再复核；本报告不对 S2 估算任何分数。

---

## 4. 逐条分类明细（15 条）

证据短引为 evidence_text 逐字摘录（≤1 句）；“应改核心句”为按抽取式原则应回到原文的断言；处置口径：A 类回炉重建，重建不可行则剔除。

### 4.1 `v34:h:chinchilla-compute-optimal-llm:04` — A / number_swap

- 位置：`text/chinchilla-compute-optimal-llm.txt` char 31098–31205，section p.10。
- 证据关键句：“Chinchilla achieves a perplexity of **7.16** compared to 7.75 for Gopher.”
- claim 偏差：Wikitext103 上 Chinchilla 困惑度写 8.16（原文无 8.16，检索 0 次），证据为 7.16；Gopher 7.75 与比较方向一致。
- 应改核心句：Chinchilla 在 Wikitext103 上 perplexity **7.16**，对比 Gopher 7.75。
- 处置：重建 claim。对 gold/指标影响：当前 unsupported 与错误 claim 一致；重建重判后该条标签可能变动，unsupported recall 基数随之变化。

### 4.2 `v34:h:diffusion-policy-visuomotor:04` — A / entity_swap（alias_swap）

- 位置：`text/diffusion-policy-visuomotor.txt` char 29268–29431，section p.6。
- 证据关键句：“We found **Diffusion Policy** to consistently outperform the prior state-of-the-art on all of the tested benchmarks, with an average success-rate improvement of 46.9%.”
- claim 偏差：主体被换成 BC-RNN；46.9% 数值与比较范围保留。
- 应改核心句：**Diffusion Policy** 在全部测试基准上优于先前 SOTA，平均成功率提升 46.9%。
- 处置：重建 claim。影响：实体替换导致断言主语与原文不可同真；当前 unsupported 机械正确。

### 4.3 `v34:h:diffusion-policy-visuomotor:05` — A / number_swap

- 位置：`text/diffusion-policy-visuomotor.txt` char 37708–37926，section p.8。
- 证据关键句：“…32% improvement on Block Push’s p2 metric and 213% improvement on Kitchen’s p4 metric.”
- claim 偏差：Block Push p2 写 132%（原文检索 132% 为 0 次；32% 仅出现于该句），Kitchen p4 213% 保留。
- 应改核心句：Block Push p2 提升 **32%**，Kitchen p4 提升 213%。
- 处置：重建 claim。

### 4.4 `v34:h:diffusion-policy-visuomotor:07` — A / direction_reversal（否定反转）

- 位置：`text/diffusion-policy-visuomotor.txt` char 63747–63867，section p.13。
- 证据关键句：“Second, diffusion policy has **higher** computational costs and inference latency compared to simpler methods like LSTM-GMM.”
- claim 偏差：把“成本与延迟更高”反转为“**incurs no extra computational cost or inference latency**”，极性相反；A v6 判 partial（限定被否定丢弃）、A V2 判 unsupported，gold 为 unsupported。
- 应改核心句：相对 LSTM-GMM 等简单方法，diffusion policy **计算成本与推理延迟更高**。
- 处置：重建 claim；若无法忠实重建则剔除。此条为极性反转，非摘要压缩。

### 4.5 `v34:h:efficientnet-model-scaling:05` — A / entity_swap（alias_swap）

- 位置：`text/efficientnet-model-scaling.txt` char 449–628，section p.1。
- 证据关键句：“Based on this observation, **we** propose a new scaling method that uniformly scales all dimensions of depth/width/resolution using a simple yet highly effective compound coefficient.”（上下文 “we systematically study…”，主体为 EfficientNet 作者方法；ResNet-50/MobileNet 为基线）
- claim 偏差：主语被换成 ResNet-50，变成“ResNet-50 proposes…”。
- 应改核心句：**EfficientNet（作者方法）**提出按 compound coefficient 统一缩放 depth/width/resolution 的方法。
- 处置：重建 claim。

### 4.6 `v34:h:efficientnet-model-scaling:06` — A / number_swap

- 位置：`text/efficientnet-model-scaling.txt` char 6528–6680，section p.2。
- 证据关键句：“…our EfficientNet-B4 improves the top-1 accuracy from 76.3% to **83.0% (+6.7%)** with similar FLOPS.”
- claim 偏差：终点写 85.0%（+8.7%）；85.0% 与 8.7% 在原文检索均为 0 次；起点 76.3%、ResNet-50 比较、similar FLOPS 保留。
- 应改核心句：EfficientNet-B4 top-1 从 76.3% 提升到 **83.0%（+6.7%）**，FLOPS 相近。
- 处置：重建 claim。

### 4.7 `v34:h:lightgcn-graph-rec:04` — A / entity_swap（alias_swap）

- 位置：`text/lightgcn-graph-rec.txt` char 36974–37133，section p.7。
- 证据关键句：“We can see that **LightGCN** consistently outperforms other methods on all three datasets, demonstrating its high effectiveness with simple yet reasonable designs.”
- claim 偏差：主体被换成 ResNet-50。
- 应改核心句：**LightGCN** 在三个数据集上均优于其它方法。
- 处置：重建 claim。

### 4.8 `v34:h:lightgcn-graph-rec:05` — A / number_swap

- 详见第 1 节。证据关键句：“…our LightGCN can reach **0.1830** under the 4-layer setting, which is 16.56% higher.” 应改数值 **0.1830**（Gowalla recall@20）；处置重建 claim。

### 4.9 `v34:h:patchcore-industrial-anomaly:06` — A / number_swap

- 位置：`text/patchcore-industrial-anomaly.txt` char 25317–25445，section p.6。
- 证据关键句：“…a reduction from an error of 2.1% (PaDiM) to **0.9%** for PatchCore−25% means a reduction of the error by 57%.”
- claim 偏差：终点误差写 1.9%（原文检索 1.9% 为 0 次）；2.1% PaDiM、57% 保留。
- 应改核心句：误差从 PaDiM 2.1% 降到 PatchCore−25% **0.9%**，错误降低 57%。
- 处置：重建 claim。

### 4.10 `v34:h:roberta-robust-pretraining:04` — A / entity_swap（alias_swap）

- 位置：`text/roberta-robust-pretraining.txt` char 799–960，section p.1。
- 证据关键句：“**We** present a replication study of BERT pretraining (Devlin et al., 2019) that carefully measures the impact of many key hyperparameters and training data size.”（主体为 RoBERTa 作者）
- claim 偏差：主语被换成 GPT-3。
- 应改核心句：**RoBERTa 作者**给出 BERT 预训练的复现研究，测量超参数与数据规模影响。
- 处置：重建 claim。

### 4.11 `v34:h:roberta-robust-pretraining:05` — A / number_swap

- 位置：`text/roberta-robust-pretraining.txt` char 33621–33753，section p.9。
- 证据关键句：“…improving over XLNet by **0.4 points (EM)** and 0.6 points (F1).”
- claim 偏差：EM 提升写 1.4 点；原文 1.4 仅出现于 Table 8 消融精度行（idx 47953），与 SQuAD v2.0 对 XLNet 的 EM 提升无关；F1 0.6 保留。
- 应改核心句：SQuAD v2.0 dev 上 RoBERTa 较 XLNet EM **+0.4**、F1 +0.6。
- 处置：重建 claim。

### 4.12 `v34:h:segformer-semantic-segmentation:05` — A / entity_swap（alias_swap）

- 位置：`text/segformer-semantic-segmentation.txt` char 5332–5422，section p.2。
- 证据关键句：“In contrast to previous methods, **our framework** redesigns both the encoder and the decoder.”（上下文 our approach = SegFormer）
- claim 偏差：主体被换成 SETR。
- 应改核心句：**SegFormer** 同时重设计 encoder 与 decoder。
- 处置：重建 claim。

### 4.13 `v34:h:segformer-semantic-segmentation:06` — A / number_swap

- 位置：`text/segformer-semantic-segmentation.txt` char 1238–1378，section p.1。
- 证据关键句：“SegFormer-B4 achieves **50.3%** mIoU on ADE20K with 64M parameters, being 5× smaller and 2.2% better than the previous best method.”
- claim 偏差：mIoU 写 52.3%（原文检索 52.3% 为 0 次）；64M、5×、2.2% 保留。
- 应改核心句：SegFormer-B4 在 ADE20K 上 **50.3%** mIoU、64M 参数。
- 处置：重建 claim。

### 4.14 `v34:h:slowfast-video-recognition:04` — A / entity_swap（alias_swap）

- 位置：`text/slowfast-video-recognition.txt` char 19796–19899，section p.4。
- 证据关键句：“In comparison to the previous state-of-the-art [56] **our best model** provides 2.1% higher top-1 accuracy.”（上下文 our SlowFast instantiations，backbone 含 R50/101/NL）
- claim 偏差：“our best model”被具体化为 ResNet-50；2.1% 保留。
- 应改核心句：**SlowFast 最佳模型**较先前 SOTA top-1 高 2.1%。
- 处置：重建 claim。

### 4.15 `v34:h:slowfast-video-recognition:05` — A / number_swap

- 位置：`text/slowfast-video-recognition.txt` char 20017–20127，section p.4。
- 证据关键句：“In particular, our model (**79.8%**) is 5.9% absolutely better than the previous best result of this kind (73.9%).”
- claim 偏差：模型分数写 75.8%（原文检索 75.8% 为 0 次）；5.9%、73.9% 保留。
- 应改核心句：模型 **79.8%**，较先前同类最佳 73.9% 绝对高 5.9%。
- 处置：重建 claim。

---

## 5. Evidence 自身问题核查

- 方法：对 15 条逐条打开 `source_local_path` 原文，按 `char_start`/`char_end` 取窗口，与 `evidence_text` 做原始匹配与归一化匹配（NFKC、弯引号转正、连字符换行还原、空白归一）。
- 结果：**15/15 `raw_match=True`、`norm_match=True`**，未发现 evidence 与 text 不一致的条目；本批无 evidence 自身问题需单列。
- 备注：`patchcore:06` evidence 保留了原文换行连字符（`reduc- tion`、`Patch- Core`），属排版原样保留，非失配。

## 6. 审计边界与冻结项

- 本次未改：packet.json、labels_ai_consensus_v34.json、prompt 冻结文件、`work/judge/` 既有判官产物与标签；未重跑判官、未新增 API 请求。
- 所有 S1/S3 数字均由既有判官标签与 gold 机械复算（`recompute_s1_v34.py`），基线值已与 `gate_eval_v34.json` 对齐。
- Gold 仍为 provisional AI 共识（`effective=false`）；本审计的 A/B 分类是 claim 生成侧缺陷定性，不构成对判官能力的最终验收，也不改变“不可与 v3.3 人工 gold 等价比较”的口径。
