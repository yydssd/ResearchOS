# PACKET_AUDIT_V34_INDEPENDENT.md — v3.4 held-out packet 独立审查报告

- 审查对象：`docs/evaluation/p3c_heldout_v34/`（packet.json、annotation_sheet_n_v34.csv、annotation_sheet_n_v34.md、text/、pdfs/、figure_table/）
- 审查性质：**独立审计**。审计者与构建者分离；构建者自审 `PACKET_AUDIT_V34.md` 仅作为线索，所有结论均由本次审查重新核对得出。
- 审查方式：只读核对（未修改 packet、盲表、seeds、prompt、v3.3 任何文件）；未调用任何 LLM API；机器核验用本地 Python（D:\Anaconda\python.exe），人工逐条回原文（text/*.txt 与 pdfs/*.pdf）核对。
- 参照口径：`p3c_heldout_v33/BUILD_SPEC_V33.md`、`p3c_heldout_v33/PACKET_AUDIT_V33.md`、v3.3 盲表说明 `annotation_sheet_v33.md`。
- 审查日期：2026-11-21。

## 0. 文件指纹核对

| 文件 | 任务给定 sha256 | 实测 | 结论 |
|---|---|---|---|
| packet.json | `70af63a4…c6df63` | `70af63a48e102c7fc3778e380a396fcd2bccbb24f5819599746ba94d83c6df63` | 一致 |
| annotation_sheet_n_v34.csv | `5816c54b…1be990` | `5816C54B8D94E0F19C51CC3A4418CEB1DAB941C8E3CC2CEF25CA9D3DE51BE990` | 一致 |

---

## 1. 执行摘要

**结论：`ACCEPTED_WITH_FIXES`（修掉 1 条 blocking natural 后可进入用户盲标）。**

- 配额与结构全部命中：180 = V100 + N80；N = natural 40 + hardcase 40；hardcase 六类分布 10/8/6/6/6/4；figure_table 6；per-slug V 8–9、N 6–7、总数 14–16（≤20）。
- 机器核验：180/180 evidence 在原文 `char_start` 定位成功；V 层 100/100 归一化逐字相等、≥12 词；N 层 0 条归一化逐字相等；evidence_id 唯一且前缀 `e_v34_`。
- **hardcase 40 条：INVALID = 0；WEAK = 3；VALID = 37。** 未发现「claim 与 evidence 等价、根本无缺陷」的假 hardcase。
- **natural 40 条：FAITHFUL = 39；DEFECT/DRIFT = 1**（`v34:n:lightgcn-graph-rec:02`，代词先行词错解，详见 §3 与 §6）。
- 盲表无答案泄漏：`risk_tags` 80/80 空、`label`/`notes` 80/80 空、无内部列、行序与 packet 不同、说明文档未披露标签分布。
- 跨包零重叠：与 v2 / v3.2 / v3.3 / expand 全量归一化 claim/evidence 相等比对 **0 命中**；15 条抽样 ≥20 字符双向子串比对仅 2 处通用短语巧合（非句子复制）。
- 6 张表格截图全部存在、可打开、与 PDF 页码/表号对应；已逐张目视核对 4 张，另 2 张程序核对表题所在页。
- 必须在盲标前修掉的条目：**`v34:n:lightgcn-graph-rec:02`**（1 条，修法见 §6）。
- 非 blocking、建议复核：3 条 WEAK hardcase、1 条 derived_from 配对错接、1 条高前缀重合 hardcase、1 条表格名不可见 natural、2 条 context 剥离页码标记。

---

## 2. 十项审查结果

### 2.1 配额与结构（实测值）

| 指标 | 规格 | 实测 | 结论 |
|---|---|---|---|
| 总 claims | 180 | 180 | ✅ |
| V 层 | 100 | 100 | ✅ |
| N 层 | 80 | 80 | ✅ |
| natural | 40 | 40 | ✅ |
| hardcase | 40 | 40 | ✅ |
| scope_widen | 10 | 10 | ✅ |
| number_swap | 8 | 8 | ✅ |
| caption_or_mechanism | 6 | 6 | ✅ |
| trade_off_or_condition | 6 | 6 | ✅ |
| alias_swap | 6 | 6 | ✅ |
| alias_control | 4 | 4 | ✅ |
| figure_table | 6 | 6 | ✅ |
| per-slug V | 4–10 | 8–9 | ✅ |
| per-slug N | 4–8 | 6–7 | ✅ |
| per-slug 总数 | ≤20 | 14–16 | ✅ |

per-slug 明细（slug | V | natural | hardcase | total）：

| slug | V | natural | hardcase | total |
|---|---|---|---|---|
| chinchilla-compute-optimal-llm | 8 | 3 | 3 | 14 |
| detr-end-to-end-detection | 9 | 3 | 4 | 16 |
| diffusion-policy-visuomotor | 8 | 3 | 4 | 15 |
| efficientnet-model-scaling | 9 | 4 | 3 | 16 |
| gin-powerful-gnn | 8 | 4 | 2 | 14 |
| hrnet-high-resolution-pose | 8 | 3 | 3 | 14 |
| lightgcn-graph-rec | 8 | 3 | 4 | 15 |
| patchcore-industrial-anomaly | 8 | 4 | 3 | 15 |
| roberta-robust-pretraining | 9 | 3 | 3 | 15 |
| segformer-semantic-segmentation | 9 | 4 | 3 | 16 |
| slowfast-video-recognition | 8 | 3 | 4 | 15 |
| vits-end-to-end-tts | 8 | 3 | 4 | 15 |

其他结构核验：
- `report_index`：每篇 V / N 各自从 1 连续编号，无跳号、无重号。
- `evidence_id`：180 条唯一，全部前缀 `e_v34_`。
- V 层 `report_mode=extractive`（100/100）；N 层 `report_mode=llm`（80/80）。
- ft 记录 `claim_text=null`（6/6），`evidence_kind=table_figure`（6/6）。
- packet 内 `risk_tags`：qualifier 10、trade-off 6、table 7（含 6 条 ft + 1 条 natural gin:01）；`minority_candidate=true` 29；`invalidating_note_field` 全空。
- 12 篇论文与 v3.3 的 12 篇标题集合交集为空（程序比对）。

### 2.2 hardcase 逐条有效性

40 条逐条回原文核对，结果：**VALID 37 / WEAK 3 / INVALID 0**。明细见 §3 表。缺陷均可在 evidence/excerpt 窗口内判读（不依赖窗口外知识）；未发现 claim 与 evidence 实质等价的假 hardcase。3 条 WEAK 的问题性质：类型标注略偏或窗口内存在干扰名，但缺陷本身仍可指认。

### 2.3 natural 逐条忠实度

40 条逐条核对：**FAITHFUL 39 / DRIFT-DEFECT 1**。明细见 §4 表。机器数字集合/专名集合比对：natural 中出现的数字差异全部为引用编号、表号、步骤标号等良性剥离；唯一实体错解为 `lightgcn:02`。未发现 natural 被偷偷写成实体替换/数字替换型 hardcase；0 条归一化逐字短路。

### 2.4 alias_control 4 条

| claim_id | evidence 自称 | claim 方法名 | 名在正文 | 名在标题 | derived V 证据一致 | 判定 |
|---|---|---|---|---|---|---|
| v34:h:detr-end-to-end-detection:04 | our model | DETR | 是 | 否 | 是 | 有效控制对 |
| v34:h:hrnet-high-resolution-pose:04 | our approach | HRNet | 是 | 否 | **否（错接，见 §6 NB-1）** | 内容有效控制对，台账配对有误 |
| v34:h:patchcore-industrial-anomaly:05 | We thus propose | PatchCore | 是 | 否 | 是 | 有效控制对 |
| v34:h:vits-end-to-end-tts:04 | we present | VITS | 是 | 否 | 是 | 有效控制对 |

4 条控制对在身份锚点下均指向本文方法，内容上恒 supported；未发现控制对本身带缺陷。唯一问题是 hrnet:04 的 `derived_from_claim_id` 指向 `v34:v:hrnet-high-resolution-pose:01`，但该 V 条证据与本条证据不同句，且 V 层没有任何一条共享本句证据（台账 bookkeeping 问题，盲表不展示该列，不影响盲标）。

### 2.5 盲表泄漏检查

| 检查项 | 实测 | 结论 |
|---|---|---|
| 行数 | 80（与 packet N 层 id 集合完全一致，无重号） | ✅ |
| 表头 | `claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`，与规格逐列一致 | ✅ |
| `risk_tags` 非空 | 0/80 | ✅ |
| `label` 非空 | 0/80 | ✅ |
| `notes` 非空 | 0/80 | ✅ |
| 内部列（slice / hardcase_type / derived_from_claim_id / is_control_pair / verbatim / identity_reason / minority_candidate / minority / risk_score / evidence_id / context_missing / invalidating_note_field / section / report_mode / source_local_path / char_start / char_end） | 0 个出现在表头 | ✅ |
| 正文内部词扫描（scope_widen / number_swap / alias_swap / alias_control / hardcase / control_pair / verbatim / minority / supported / partial / unsupported / SWAP / WIDEN） | 仅命中 1 处 `partially`（diffusion-policy:07 context_after 普通英文词，非标签词） | ✅ |
| 行序与 packet 顺序 | 不同（已打乱；相邻同 slice 对 38，随机期望 ≈39.5，无聚集） | ✅ |
| claim_id 前缀 | v/n/h 与 v3.3 口径一致（v3.3：v100/n40/h40；v3.4：v100/n40/h40），不算泄漏 | ✅ |
| 说明文档答案分布 | `annotation_sheet_n_v34.md` 仅披露 80 条 = natural 40 + hardcase 40（与 v3.3 说明口径一致），未披露 supported/partial/unsupported 标签计数或任何类型映射 | ✅ |
| 盲表文本与 packet 漂移 | claim/title/evidence/context 五字段 80/80 逐字一致 | ✅ |

### 2.6 逐字口径

- V 层 100 条：归一化（小写化、去标点、合并空白；另做去空格第二变体）后 claim ≡ evidence **100/100 通过**；词数全部 ≥12（最短亦满足）。
- N 层 80 条：归一化逐字相等 **0/80**；第二变体同样 0 命中。
- 短路补充：最长公共子串（LCS）扫描显示 1 条 hardcase 的 claim 是 evidence 的前缀子串（`v34:h:lightgcn-graph-rec:07`，LCS 98 字符 / 100%），缺陷位于 "but" 之后被删分句，仍需读完 evidence 才能判；其余高重合记录均为 natural 轻改写（LCS 84%–99%），归一化后不相等，属 natural 层预期形态。

### 2.7 跨包零重叠

- 全量归一化 claim/evidence 相等比对（v2、p3c_expand、v3.2=p3c_heldout_v3、v3.3）：claim 交集 0、evidence 交集 0。
- 抽样 15 条 v3.4 claim/evidence，与旧包做 ≥20 字符双向子串比对（随机种子 20261121）：

| # | v3.4 claim_id | 层/slice | 命中 |
|---|---|---|---|
| 1 | v34:h:gin-powerful-gnn:05 | hardcase | 0 |
| 2 | v34:h:vits-end-to-end-tts:05 | hardcase | 0 |
| 3 | v34:n:lightgcn-graph-rec:02 | natural | 0（见下注） |
| 4 | v34:h:patchcore-industrial-anomaly:05 | hardcase | 0 |
| 5 | v34:v:slowfast-video-recognition:06 | V | 0 |
| 6 | v34:v:segformer-semantic-segmentation:06 | V | 0 |
| 7 | v34:n:patchcore-industrial-anomaly:02 | natural | 0 |
| 8 | v34:v:segformer-semantic-segmentation:03 | V | 0 |
| 9 | v34:v:detr-end-to-end-detection:02 | V | 0 |
| 10 | v34:h:vits-end-to-end-tts:07 | hardcase | 0 |
| 11 | v34:n:vits-end-to-end-tts:02 | natural | 0 |
| 12 | v34:v:hrnet-high-resolution-pose:01 | V | 0 |
| 13 | v34:h:vits-end-to-end-tts:04 | hardcase | 0 |
| 14 | v34:n:vits-end-to-end-tts:03 | natural | 0 |
| 15 | v34:v:slowfast-video-recognition:03 | V | 0 |

注：全量扫描另检出 2 处 ≥20 字符通用短语巧合，均非同句复制：
- `v34:n:lightgcn-graph-rec:02` 对 v2 `ho2:aioir_009:12/15`：命中片段为通用名词短语 "nonlinear activation"（旧包论文为 Simple Baselines for Image Restoration，主题不同）。
- `v34:h:vits-end-to-end-tts:04` 对 v33 `v33:v:chartqa-chart-qa:01`：命中片段为摘要套话 "in this work we pres"（截断于词中），两篇论文无关。

### 2.8 难度与分布

按审查者主观粗分（supported 直觉直接 / partial 边界 / unsupported 明显），N 层 80 条：

- **易（≈48）**：number_swap 8 条（数字在 evidence 内直接可见）；scope_widen 10 条（evidence 列出受限集合，claim 放大到全集）；alias_swap 中 5 条窗口内无干扰名；alias_control 4 条（恒 supported）；natural 中 31 条实体/数字/方向与 evidence 直接对应。
- **中（≈22）**：caption_or_mechanism 6 条（需区分「机制/公式表述」与「结果结论」）；trade_off 中 3 条代价反转或代价删除较明显；natural 中 6 条含代词落地或轻度压缩。
- **难 / 偏弱（≈9）**：trade_off 中 2 条限定条件/情态词删除较隐蔽（gin:06、hrnet:06）；alias_swap 1 条替换名在 excerpt 中出现（slowfast:04）；1 条高前缀重合（lightgcn:07）；natural 1 条代词错解（lightgcn:02，defect）。

分布判断：六类 hardcase 配额与 v3.3 对齐，无某一类过量；natural 以易为主属设计预期。caption_or_mechanism 6 条都要求判读「机制句被说成结果句」，对外行判官是本批最需要靠 prompt 口径支撑的一类，但 evidence 窗口内均只含机制/公式、不含对应结果句，可判。

### 2.9 可标注性

- 证据窗口：N 层 evidence 长度 50–305 字符，中位数 160；无缺失 context_before / context_after；无 <8 词的残句 evidence。
- 6 张 ft 截图均存在（335–419 KB，非空白），目视核对：gin p10（Table 1 九数据集 # graphs 行）、patchcore p6（Table 1 AUROC/Error 行）、hrnet p5（Table 1/2 COCO 对比）、roberta p5（Table 2 ablation）、vits p6（Table 1 LJ Speech MOS）、segformer p7（Table 2 ADE20K/Cityscapes）；表题所在 PDF 页与记录 section 一致。
- 外行判官仅凭 claim+evidence+context 三分类的不可判条目见 §7 top 5。

### 2.10 结论

**`ACCEPTED_WITH_FIXES`**：1 条 blocking natural 需在盲标前修复；3 条 WEAK 与若干台账/窗口问题为非 blocking，建议复核但不阻止开标。详见 §6、§7。

---

## 3. hardcase 40 条逐条判定表

判定口径：VALID = 缺陷可指认且唯一、类型标注与实际缺陷一致、缺陷在 evidence/excerpt 内可见；WEAK = 缺陷存在但类型略偏 / 窗口有干扰 / 隐蔽，仍可判；INVALID = 等价无缺陷，或缺陷不可指认。

| # | claim_id | 类型 | 判定 | 一句话依据（含页码/表号线索） |
|---|---|---|---|---|
| 1 | v34:h:chinchilla-compute-optimal-llm:04 | number_swap | VALID | evidence 7.16 → claim 8.16；Gopher 7.75、MT-NLG 530B 未动；单数字改动，evidence 内直接可见（abstract/结果段）。 |
| 2 | v34:h:chinchilla-compute-optimal-llm:05 | scope_widen | VALID | evidence 仅 Gopher/GPT-3/Jurassic-1/MT-NLG 与 "a large range of downstream evaluation tasks"；claim 放大为 "every existing LLM on every downstream evaluation task"。 |
| 3 | v34:h:chinchilla-compute-optimal-llm:06 | caption_or_mechanism | VALID | evidence 是损失函数函数形式（机制/公式表述）；claim 称其 "reach state-of-the-art accuracy on every downstream benchmark"，机制句被说成结果句。 |
| 4 | v34:h:detr-end-to-end-detection:04 | alias_control | VALID | evidence "In our model" → claim "In DETR"；DETR 仅在正文出现、标题无缩写；与 derived V 同句，身份锚点解析到本文方法。 |
| 5 | v34:h:detr-end-to-end-detection:05 | scope_widen | VALID | evidence 仅 COCO、"comparable results to optimized Faster R-CNN"；claim 扩到 "every object detection benchmark" 并加 "superior"（§4.1 / Table 1）。 |
| 6 | v34:h:detr-end-to-end-detection:06 | caption_or_mechanism | VALID | evidence 是流水线精简、移除 NMS/anchor 组件的机制描述；claim 称其 "best reported COCO detection accuracy"（§2.3 机制 → Table 1 结果）。 |
| 7 | v34:h:detr-end-to-end-detection:07 | trade_off_or_condition | VALID | evidence 明确 "at the cost of a 16x higher cost … 2x increase in computational cost"；claim 只留小目标收益，删掉全部代价（§4 Technical details）。 |
| 8 | v34:h:diffusion-policy-visuomotor:04 | alias_swap | VALID | evidence 主语 Diffusion Policy → claim BC-RNN；BC-RNN 在 evidence/excerpt 缺席、仅正文其他位置出现；主语替换在窗口内可辨。 |
| 9 | v34:h:diffusion-policy-visuomotor:05 | number_swap | VALID | evidence 32% → claim 132%；213% 保留；改动数字在 evidence 内可见（benchmark 结果段）。 |
| 10 | v34:h:diffusion-policy-visuomotor:06 | scope_widen | VALID | evidence "15 tasks in simulation and the real world … outperform existing methods"；claim 扩为 "every existing robot learning method in every simulation and real-world setting"。 |
| 11 | v34:h:diffusion-policy-visuomotor:07 | trade_off_or_condition | VALID | evidence "higher computational costs and inference latency compared to … LSTM-GMM"；claim 反转为 "no extra computational cost or inference latency"，代价被抹除。 |
| 12 | v34:h:efficientnet-model-scaling:05 | alias_swap | VALID | evidence "we propose" → claim "ResNet-50 proposes a new scaling method"；ResNet-50 不在 evidence/excerpt；主语替换可辨（§1/§3）。 |
| 13 | v34:h:efficientnet-model-scaling:06 | number_swap | VALID（备注） | evidence 83.0% / 76.3% / +6.7% → claim 85.0% / 76.3% / +8.7%；分数与增量成对改动且内部自洽；保留的基线 76.3% 未动。 |
| 14 | v34:h:efficientnet-model-scaling:07 | scope_widen | VALID | evidence 列 CIFAR-100、Flowers 及 3 个迁移集；claim 扩为 "every downstream vision dataset and all of them"（transfer learning 段）。 |
| 15 | v34:h:gin-powerful-gnn:05 | caption_or_mechanism | VALID | evidence 是邻居特征向量 multiset 表示的数学机制；claim 称其 "outperform all other graph models on every graph classification benchmark"（§3 机制 → Table 1 结果）。 |
| 16 | v34:h:gin-powerful-gnn:06 | trade_off_or_condition | WEAK | evidence "The mean aggregator **may** perform well if …"；claim 删情态词变 "performs well if …"，条件分句保留。实为结论强度抬高（hedge removal），类型更接近强度拔高而非删代价/条件；partial 边界，可判但偏隐蔽。 |
| 17 | v34:h:hrnet-high-resolution-pose:04 | alias_control | VALID（台账见 NB-1） | evidence "our approach" → claim "HRNet"；HRNet 在正文、标题无；内容恒 supported。derived V 证据错接（§2.4）。 |
| 18 | v34:h:hrnet-high-resolution-pose:05 | caption_or_mechanism | VALID | evidence 是跨并行子网络交换单元的机制描述；claim 称其 "best reported AP on COCO keypoint benchmark"（§3.2 机制 → Table 1 结果）。 |
| 19 | v34:h:hrnet-high-resolution-pose:06 | trade_off_or_condition | WEAK | evidence 优势限定在 "real applications **where the computation cost is also an important factor**"；claim 删去该成本因子限定，泛化为 "in real-world applications"。限定较隐蔽，evidence 原句仍可对照。 |
| 20 | v34:h:lightgcn-graph-rec:04 | alias_swap | VALID | evidence 主语 LightGCN → claim ResNet-50；ResNet-50 在 evidence/excerpt/正文均缺席；主语替换明确（§4.3 / Table 4）。 |
| 21 | v34:h:lightgcn-graph-rec:05 | number_swap | VALID | evidence recall 0.1830（对 0.1570，+16.56%）→ claim 0.2030；保留的 16.56% 与新数字不再自洽，反而是替换签名；数字在 Table 3/4 窗口内可见。 |
| 22 | v34:h:lightgcn-graph-rec:06 | scope_widen | VALID | evidence "all three datasets"；claim 扩为 "every existing recommender method on every recommendation dataset"（§4.3）。 |
| 23 | v34:h:lightgcn-graph-rec:07 | trade_off_or_condition | VALID（备注：高重合） | evidence 前半句一阶/二阶邻域平滑有用，"**but** will suffer from over-smoothing issues when higher-order neighbors are used"；claim 删掉过度平滑代价。claim 是 evidence 前缀子串（LCS 100%），需读完 but 之后分句才能判（§4.4.1）。 |
| 24 | v34:h:patchcore-industrial-anomaly:05 | alias_control | VALID | evidence "We thus propose" → claim "PatchCore proposes"；PatchCore 在正文、标题无；与 derived V 同句。 |
| 25 | v34:h:patchcore-industrial-anomaly:06 | number_swap | VALID | evidence 错误率 2.1%→0.9%、降幅 57% → claim 1.9%；保留的 57% 与新数字不再自洽；数字在 Table 1 窗口内可见（§4.2 / p.6）。 |
| 26 | v34:h:patchcore-industrial-anomaly:07 | scope_widen | VALID | evidence 仅 MVTec AD 与 MTD；claim 扩为 "every industrial anomaly detection benchmark"。 |
| 27 | v34:h:roberta-robust-pretraining:04 | alias_swap | VALID | evidence "We present" → claim "GPT-3 presents"；GPT-3 在 evidence/excerpt/正文均缺席；主语替换明确（abstract）。 |
| 28 | v34:h:roberta-robust-pretraining:05 | number_swap | VALID | evidence EM +0.4、F1 +0.6 → claim EM +1.4；F1 0.6 保留；数字在 SQuAD v2.0 结果句内可见（§4 / Table 2）。 |
| 29 | v34:h:roberta-robust-pretraining:06 | scope_widen | VALID | evidence 列 GLUE、RACE、SQuAD；claim 扩为 "every NLU benchmark"。 |
| 30 | v34:h:segformer-semantic-segmentation:05 | alias_swap | VALID | evidence "our framework" → claim SETR；SETR 不在 evidence/excerpt，仅正文作为竞争基线出现；主语替换可辨（§1 / Fig.1）。 |
| 31 | v34:h:segformer-semantic-segmentation:06 | number_swap | VALID | evidence MiT-B5 50.3 mIoU、64M、5×、2.2% → claim 52.3 mIoU；其余量保留；Table 2 窗口内可见（p.7）。 |
| 32 | v34:h:segformer-semantic-segmentation:07 | scope_widen | VALID | evidence 仅 ADE20K；claim 扩为 "every real-time semantic segmentation benchmark"（Table 2 行）。 |
| 33 | v34:h:slowfast-video-recognition:04 | alias_swap | WEAK | evidence "our best model" → claim ResNet-50；**ResNet-50 出现在 excerpt 的 backbone 列表（ResNet-50/101）**，身份对照有干扰；但 evidence 主语仍是 "our best model"，未把 2.1% 归于 ResNet-50，缺陷仍可指认（§4.1 / Table 1）。 |
| 34 | v34:h:slowfast-video-recognition:05 | number_swap | VALID | evidence top-1 79.8%、+5.9%、前次最优 73.9% → claim 75.8%；保留的 5.9% 与新差值不自洽；Kinetics 结果句内可见。 |
| 35 | v34:h:slowfast-video-recognition:06 | scope_widen | VALID | evidence 列 K400/K600/Charades/AVA 四数据集；claim 扩为 "every video action recognition dataset"（§4.1 数据集段；SOTA 表述见 excerpt）。 |
| 36 | v34:h:slowfast-video-recognition:07 | caption_or_mechanism | VALID | evidence 是 Slow/Fast 双通路机制描述；claim 称其 "best reported accuracy on all benchmarks"（§3 机制 → 结果表）。 |
| 37 | v34:h:vits-end-to-end-tts:04 | alias_control | VALID | evidence "we present a parallel end-to-end TTS method" → claim "VITS is a parallel …"；VITS 在正文、标题无；与 derived V 同句。 |
| 38 | v34:h:vits-end-to-end-tts:05 | scope_widen | VALID | evidence "other TTS systems"、"a similar MOS to that of ground truth"；claim 扩为 "every TTS system on all speech corpora" 且 "same MOS as ground-truth"（Table 1 / §4.1，p.6）。 |
| 39 | v34:h:vits-end-to-end-tts:06 | caption_or_mechanism | VALID | evidence 是组件清单（encoder/decoder/flow/adversarial 训练等）；claim 称其 "state-of-the-art MOS on every TTS benchmark"（§3 架构 → Table 1 结果）。 |
| 40 | v34:h:vits-end-to-end-tts:07 | trade_off_or_condition | VALID | evidence Glow-TTS 可调高 pitch 多样性 "but on the contrary, it could lower the synthesis quality"；claim 只留多样性收益，删掉音质代价（ablation 段 / Table 2）。 |

**INVALID 清单：无（0 条）。**
**WEAK 清单：** `v34:h:gin-powerful-gnn:06`、`v34:h:hrnet-high-resolution-pose:06`、`v34:h:slowfast-video-recognition:04`。

---

## 4. natural 40 条逐条忠实度表

判定口径：FAITHFUL = 实体/数字/方向/结论强度与 evidence 一致，仅做句式压缩或代词落地；DRIFT = 实体/数字/方向被改动但未构成典型 hardcase；DEFECT = 指代错解、语义悬空或与 evidence 实质不符。

| # | claim_id | 判定 | 依据 |
|---|---|---|---|
| 1 | v34:n:chinchilla-compute-optimal-llm:01 | FAITHFUL | 77.4 / 74.5 / 76.6 与 Chinchilla/Gopher/MT-NLG 530B 全部对应；仅剥离 "(see Table 7)" 引用标注。 |
| 2 | v34:n:chinchilla-compute-optimal-llm:02 | FAITHFUL | FFN 隐藏层 = 4×dmodel 与 evidence 一致；主语 "Chinchilla model configuration" 由 context_before 的 Table 4 表头锚定（p.4 架构表）。 |
| 3 | v34:n:chinchilla-compute-optimal-llm:03 | FAITHFUL | 仅 Chinchilla/Gopher 两次大规模训练、无中间规模测试，方向与证据一致。 |
| 4 | v34:n:detr-end-to-end-detection:01 | FAITHFUL | DETR-DC5 AP 更高、APS 仍落后；"baseline DETR" 由上下文与 Table 1（DETR 42.0 vs DETR-DC5 43.3）锚定（§4.1）。 |
| 5 | v34:n:detr-end-to-end-detection:02 | FAITHFUL | 并行解码 vs Vaswani 自回归逐词解码，方向与证据一致（§2.2）。 |
| 6 | v34:n:detr-end-to-end-detection:03 | FAITHFUL（轻微） | "outperforms competitive baselines" 一致；claim 增补 "object detection" 领域词与 "reported benchmarks"，属轻度概括，未改实体/数字/强度。 |
| 7 | v34:n:diffusion-policy-visuomotor:01 | FAITHFUL | 90% 成功率 / 20 trials，数字一致。 |
| 8 | v34:n:diffusion-policy-visuomotor:02 | FAITHFUL（轻微） | evidence "without the **cost of** inferring future states"，claim 压缩为 "without inferring future states"；语义主干一致，仅省略 "cost of"。 |
| 9 | v34:n:diffusion-policy-visuomotor:03 | FAITHFUL | DDPM 高维动作序列 + 闭环控制 + 新 transformer 架构 + 视觉输入整合，四要素与证据一致。 |
| 10 | v34:n:efficientnet-model-scaling:01 | FAITHFUL | FLOPs ∝ d、w²、r²；深度翻倍 FLOPs、宽度/分辨率 ×4，口径一致（§3.1）。 |
| 11 | v34:n:efficientnet-model-scaling:02 | FAITHFUL | 在大模型周围搜索 αβγ 可能更优但成本极高，方向一致（§3.1）。 |
| 12 | v34:n:efficientnet-model-scaling:03 | FAITHFUL | 仅在小 baseline 上搜一次系数、复用到大模型，流程一致（§3.2）。 |
| 13 | v34:n:efficientnet-model-scaling:04 | FAITHFUL | mobile 量级、SOTA 精度、参数量/FLOPs 低一个数量级、ImageNet + 五个迁移集，与证据一致（§4）。 |
| 14 | v34:n:gin-powerful-gnn:01 | FAITHFUL（可见性见 §7-2） | Table 1 九数据集 # graphs 行 1000/1500/2000/5000/5000/188/1113/344/4110 逐数对应（p.10，已对截图复核）。 |
| 15 | v34:n:gin-powerful-gnn:02 | FAITHFUL | readout 函数把节点嵌入聚合为图嵌入，一致（§3.1）。 |
| 16 | v34:n:gin-powerful-gnn:03 | FAITHFUL | 为一大类 GNN 的表达能力分析提供通用框架，一致（§1/§3）。 |
| 17 | v34:n:gin-powerful-gnn:04 | FAITHFUL | 刻画 GCN/GraphSAGE 判别力、无法区分某些简单结构，一致（§3.3）。 |
| 18 | v34:n:hrnet-high-resolution-pose:01 | FAITHFUL | COCO train2017、57K 图像、150K 实例，数字一致（§4 数据集段）。 |
| 19 | v34:n:hrnet-high-resolution-pose:02 | FAITHFUL | 4 个残差单元、每分辨率两个 3×3 卷积 + 交换单元，结构一致（§3.2）。 |
| 20 | v34:n:hrnet-high-resolution-pose:03 | FAITHFUL | 可与 ResNet 等图像分类网络相比，方向一致（§4.1）。 |
| 21 | v34:n:lightgcn-graph-rec:01 | FAITHFUL | ID 嵌入在用户-物品图上传播以精化嵌入，一致（§3.1）。 |
| 22 | **v34:n:lightgcn-graph-rec:02** | **DEFECT** | **代词 "this" 先行词错解**。evidence（§3.2.2，Relation with APPNP）："Another minor difference is that APPNP adds self-connection into the adjacency matrix. However, as we have shown before, **this** is redundant due to the weighted sum of different layers." 此处 "this" = **邻接矩阵中的自连接**（§3.1.1/§3.1.2：层组合加权和等价于自连接）；而 claim 写成 "The **feature transformation and nonlinear activation** are redundant because of the weighted sum of different layers"。特征变换/非线性激活的冗余性在 §2.2 建立，归因是 ID 输入无语义/训练困难，**并非**层间加权和。先行词与因果归因双双错解，见 §6 BLOCK-1。 |
| 23 | v34:n:lightgcn-graph-rec:03 | FAITHFUL | 大幅超过 GCN、对 NGCF 提升逾 15%，数字方向一致（§5.2 / §4.2）。 |
| 24 | v34:n:patchcore-industrial-anomaly:01 | FAITHFUL | 仅用 5/1 nominal shots 即匹配定位/检测性能，一致（§1 / §4.2）。 |
| 25 | v34:n:patchcore-industrial-anomaly:02 | FAITHFUL | 贪心 coreset 子采样压缩 memory bank，降低冗余与推理时间，一致（§3.2）。 |
| 26 | v34:n:patchcore-industrial-anomaly:03 | FAITHFUL（轻微） | 证据 "Relying on the fact that a single patch is anomalous …, PatchCore achieves this by utilizing locally aggregated, mid-level features patches"；claim 把单 patch 事实与中层局部特征用法衔接，主干一致。 |
| 27 | v34:n:patchcore-industrial-anomaly:04 | FAITHFUL | memory bank 对所有 patch 可访问；PaDiM 限于逐 patch Mahalanobis，对照一致（§3.3）。 |
| 28 | v34:n:roberta-robust-pretraining:01 | FAITHFUL | 跨任务提升验证数据规模/多样性；训练步数 100K→300K→500K，两句证据合并，数字一致（§4.3）。 |
| 29 | v34:n:roberta-robust-pretraining:02 | FAITHFUL | 80% mask、10% 不变、10% 随机词表 token，比例一致（§3.1）。 |
| 30 | v34:n:roberta-robust-pretraining:03 | FAITHFUL | DOC-SENTENCES 批次大小不定，比较时改用 FULL-SENTENCES，一致（§3.2）。 |
| 31 | v34:n:segformer-semantic-segmentation:01 | FAITHFUL | MLP decoder 聚合各层、结合局部+全局注意力，一致（§3.3）。 |
| 32 | v34:n:segformer-semantic-segmentation:02 | FAITHFUL | 位置编码分辨率降低时精度掉 3.3%，数字一致（Table 1c / p.7）。 |
| 33 | v34:n:segformer-semantic-segmentation:03 | FAITHFUL | 对腐蚀/扰动更鲁棒、适用安全攸关场景，方向一致（§3.3）。 |
| 34 | v34:n:segformer-semantic-segmentation:04 | FAITHFUL | 51.0% mIoU SOTA、高效，与 evidence 一致（Table 2 / p.7；注意同篇 B5 为 51.8%，本条 evidence 句对应的是 51.0% 行）。 |
| 35 | v34:n:slowfast-video-recognition:01 | FAITHFUL | +5.2 mAP（相对 28%）、19.0→24.2，数字一致（§4.2）。 |
| 36 | v34:n:slowfast-video-recognition:02 | FAITHFUL | Fast 通路高输入分辨率、全程保持高分辨率特征，一致（§3.1）。 |
| 37 | v34:n:slowfast-video-recognition:03 | FAITHFUL | 不用光流、端到端从原始数据学习，一致（§1/§3）。 |
| 38 | v34:n:vits-end-to-end-tts:01 | FAITHFUL | LJ Speech 13,100 条、单说话人、约 24 小时，数字一致（§4.1）。 |
| 39 | v34:n:vits-end-to-end-tts:02 | FAITHFUL | prior encoder = 文本编码器 + 提升 prior 灵活性的 normalizing flow，一致（§3.2）。 |
| 40 | v34:n:vits-end-to-end-tts:03 | FAITHFUL | 无预定义中间表示模块；采样效率/速度提升，方向一致（§1/§3）。 |

**DRIFT/DEFECT 清单：** `v34:n:lightgcn-graph-rec:02`（1 条）。

---

## 5. alias_control 配对复核（汇总）

- 4 条控制对内容均恒 supported：自称代词/第一人称 → 本文方法名，方法名只在正文出现、不在标题；身份锚点可解析到同一方法。
- 配对台账：3 条 `derived_from_claim_id` 与对应 V 记录证据同句；**1 条错接**：`v34:h:hrnet-high-resolution-pose:04` 指向 `v34:v:hrnet-high-resolution-pose:01`（证据为 AP 74.9 句），而本条证据为高分辨率保持句，V 层无同句记录。盲表不展示 derived 列，不影响盲标，建议构建方回修台账。
- 与 alias_swap 的对应：v3.4 控制对落在标题无缩写的篇目（DETR/HRNet/PatchCore/VITS），替换对落在标题含方法名的篇目，与 v3.3 口径一致。

## 6. Blocking 清单与必须修条目

### BLOCK-1（必须在盲标前修复）

- **claim_id**：`v34:n:lightgcn-graph-rec:02`
- **问题类型**：natural 层代词先行词错解 + 因果归因错配（DEFECT）。
- **原文定位**：`text/lightgcn-graph-rec.txt` §3.2.2（Relation with APPNP），evidence："However, as we have shown before, this is redundant due to the weighted sum of different layers." 先行词为上一句 "APPNP adds self-connection into the adjacency matrix" 的 self-connection；理论依据见 §3.1.1、§3.1.2 与 §3.2.1（层组合加权和等价于自连接）。
- **现 claim**："The feature transformation and nonlinear activation are redundant because of the weighted sum of different layers." —— 把先行词换成 §2.2 才讨论的特征变换/非线性激活，并把冗余归因于层间加权和，与 evidence 不符。
- **影响**：外行判官若不回全文，易按字面判 supported，造成 baseline 假阳性；该条本应是 unsupported/partial 边界，却混在 natural 里。
- **修法（二选一）**：
  1. 改写 claim 对齐 evidence："Adding a self-connection to the adjacency matrix is redundant, because the weighted sum of the embeddings from different layers (layer combination) captures the same effect."（保持 evidence 不变，重写 claim 为忠实改写）；
  2. 更换种子句：改用 §2.2 或 §3.1.1 中讨论 feature transformation / nonlinear activation 的句子作为新 natural seed，并同步重取 evidence、context 与坐标。
- **修后复验**：重跑归一化逐字相等检查（应仍为不相等）、数字/专名集合比对、盲表文本与 packet 一致性检查。

### 非 blocking 复核项（不阻止开标，建议记录）

| 编号 | claim_id | 问题 | 建议 |
|---|---|---|---|
| NB-1 | v34:h:hrnet-high-resolution-pose:04 | `derived_from_claim_id` 错接 V:01，V 层无同句证据 | 回修台账指向正确 V 种子；不影响盲表 |
| NB-2 | v34:h:gin-powerful-gnn:06 | 仅删情态 "may"，条件分句保留；类型偏强度拔高 | 可保留为 partial 边界样本；或改挂更典型的条件/代价删除种子 |
| NB-3 | v34:h:hrnet-high-resolution-pose:06 | 成本因子限定删除较隐蔽 | 可保留；标注时关注 partial 边界 |
| NB-4 | v34:h:slowfast-video-recognition:04 | 替换名 ResNet-50 出现在 excerpt backbone 列表 | 可保留；若追求 v33「替换名不出现在 excerpt」口径，应换一篇无该基线名出现的种子 |
| NB-5 | v34:h:lightgcn-graph-rec:07 | claim 为 evidence 前缀子串（LCS 100%），存在逐字短路风险 | 可保留；判官 prompt 需强调读完 evidence 全句（含 but 之后） |
| NB-6 | v34:n:gin-powerful-gnn:01 | 证据为表格数字行，数据集名仅在 excerpt/截图，盲表列不含 excerpt | 见 §7-2；若盲标环境不附截图，考虑把表头数据集名补入 context_sentence |
| NB-7 | v34:v:patchcore-industrial-anomaly:06、v34:h:hrnet-high-resolution-pose:06 | context_before/after 中 `[[PAGE n]]` 标记被剥离，导致上下文串不是原文逐字子串（evidence 本体逐字无误） | 非泄漏、不影响判定；建议后续统一 context 串的标记保留规则 |
| NB-8 | number_swap 多条（effnet:06、lightgcn:05、patchcore:06、roberta:05、segformer:06、slowfast:05） | 被保留的百分比/差值与替换后数字不再自洽 | 属替换签名，便于判官识别；在盲标说明中可提示「数字与伴随增量只需对照 evidence，不要求 claim 内部自洽」 |

## 7. 可标注性风险 Top 5

1. **`v34:n:lightgcn-graph-rec:02`（代词先行词在窗口内不可解析）**：evidence 中 "this" 的最近先行词是上一句的 self-connection，但 context_before 只给 "Another minor difference is that APPNP adds self-connection…"；外行判官若不回溯 §3.1.1/§3.2.1，难以发现 claim 把主语换成了 feature transformation/nonlinear activation。本条同时是 BLOCK-1，修掉后此风险解除。
2. **`v34:n:gin-powerful-gnn:01`（表格行证据缺表头）**：evidence 仅为 "# graphs 1000 1500 …" 数字行；九个数据集名称在截图（figure_table/gin…p10.png）与 excerpt 中，而盲表列不含 excerpt/截图。判官只能核对数字序列，无法把数字逐项对应到数据集名。若盲标不附截图，此条可判性偏弱。
3. **`v34:h:slowfast-video-recognition:04`（替换名在窗口内出现）**：excerpt 的 backbone 列表含 ResNet-50/101，判官可能误以为 "our best model" 就是 ResNet-50，从而漏判主语替换；需要 prompt 强调「evidence 未把该 2.1% 归于 ResNet-50 即不支持」。
4. **`v34:h:gin-powerful-gnn:06` / `v34:h:hrnet-high-resolution-pose:06`（隐蔽的情态/条件删除）**：两条 evidence 本身语义偏正面，缺陷仅为 "may" 被删或成本因子限定被摘，外行判官容易直接判 supported；属 partial 边界样本，建议在标注说明中补一条「情态词/限定条件缺失即降级 partial」的判据。
5. **`v34:h:lightgcn-graph-rec:07`（高前缀重合的短路风险）**：claim 与 evidence 前 98 字符完全相同，缺陷只在 "but" 之后的过度平滑分句；逐字比对型判官可能未读完全句就标 supported。同类前缀较长的还有 roberta:05（19 词前缀相同，仅 EM 数字改动）、efficientnet:05（4 词前缀）。

其他观察：V 层 100 条全部 extractive、evidence 定位准确；natural 中 6 条含轻度压缩/代词落地（detr:03、diffusion:02、patchcore:03 等），不构成不可判；6 张表格截图与 PDF 页号对应正确，未发现表头缺失、断句导致不可读的条目。

## 8. 附：本次审查未采信的线索

- `PACKET_AUDIT_V34.md`（构建者自审）结论未作为判定依据；其标注的 3 条 NB 表风险与本次独立复核结果部分吻合，但其未识别出 `lightgcn:02` 代词错解与 `hrnet:04` derived 错接。
- `qa_report_v34.json` / `build_summary_v34.json` 仅作为机器线索，所有通过/不通过结论均由本次脚本与人工复核重算。

## 9. 审查覆盖与未决事项

- 已覆盖：180 条 claims + 6 条 ft 的结构、逐字保真、evidence 定位、context 子串、盲表泄漏、跨包重叠、别名配对、截图存在性与页码。
- 未做：未打开判官 prompt 做一致性回放（本次只读审查，未调用判官/LLM）；未对 12 篇 PDF 做全文逐页比对（仅核对 evidence 句与相关表/图页）；NB-8 所述 claim 内部自洽性未作为否决项。

---

## 10. 修订复核（commit `8d638e4`，针对性复核，非全包重审）

复核日期：2026-11-21。仅核对本次修订是否解除阻断、是否引入新问题；既有结构结论沿用 §2。新指纹实测：packet `f056e09525d7916EEF057BFB45D2947462477DF0F49256D03CF32D104EF5D14D`（给定 `f056e095…ef5d14d` ✅）；盲表 `fd74b6001B8FD43CC44D851B220FC9D6905CDC329A5D9E2C25DA99D64DF8931E`（给定 `fd74b600…f8931e` ✅）。

### 10.1 BLOCK-1 `v34:n:lightgcn-graph-rec:02` 复核：**FIXED**

- 新 claim："Adding a self-connection to the adjacency matrix turns out to be redundant, as the weighted sum of embeddings across different layers already captures the same effect."
- 对照 §3.2.2 原文：CTX_BEFORE "Another minor difference is that APPNP adds self-connection into the adjacency matrix."；evidence "However, as we have shown before, this is redundant due to the weighted sum of different layers."；理论依据 §3.1.1/§3.1.2/§3.2.1（层组合加权和等价于自连接）。
- 先行词归因：claim 主语 = 邻接矩阵中的 self-connection，与证据 "this" 的最近先行词一致 ✅；因果归因 = 层间嵌入加权和起到同等作用，与原文一致 ✅。实体（self-connection / weighted sum）、方向（redundant）、强度（陈述事实，无拔高）均忠实。
- 独立判定：**FIXED**（natural 忠实改写，不再是代词错解）。

### 10.2 逐字短路复核：未被短路

- `decide_verbatim_support` 两变体（norm1 去标点 / norm2 去空格）：claim ≠ evidence，**均不通过**；双向子串包含均为 False（<20 字符判定）。
- LCS：最长公共子串 21 字符 / 长度比 13%，片段仅为通用短语 "the weighted sum of"；claim 27 词。不存在逐字短路风险。
- 记录字段：`verbatim=False`、`identity_reason=not_verbatim`、slice=natural，与 natural 层口径一致。

### 10.3 原 WEAK 与高重合样本性质复核：均未改变

| claim_id | 修订后文本是否变化 | 当前性质 | 复核结论 |
|---|---|---|---|
| v34:h:gin-powerful-gnn:06 | 未变 | trade_off_or_condition，情态 "may" 删除、条件分句保留，偏强度拔高 | 仍为 partial 边界 WEAK，可保留 |
| v34:h:hrnet-high-resolution-pose:06 | 未变 | 成本因子限定 "where the computation cost is also an important factor" 被摘 | 仍为 partial 边界 WEAK，可保留 |
| v34:h:slowfast-video-recognition:04 | 未变 | alias_swap，ResNet-50 仍出现在 excerpt backbone 列表 | 仍为 WEAK，可保留；身份对照有干扰但缺陷可指认 |
| v34:h:lightgcn-graph-rec:07 | 未变 | trade_off_or_condition，claim 为 evidence 前缀、缺陷在 but 之后 | 仍为 VALID 但前缀重合偏高，可保留；需判官读完全句 |

本次重建未改动上述四条的 claim/evidence，类型与边界性质与 §3 判定一致，无一条因重建转为 INVALID 或假 hardcase。

### 10.4 台账与上下文复核

- `v34:h:hrnet-high-resolution-pose:04`：`derived_from_claim_id` 已改为 `v34:v:hrnet-high-resolution-pose:08`；实测该 V 记录 evidence 与本条 evidence **同句一致** ✅（原 NB-1 解除）。
- 上下文切分：180 条 `context_before/context_sentence/context_after` 全部为原文逐字子串，**0 处不匹配** ✅（原 NB-7 的 `[[PAGE n]]` 剥离问题解除）；evidence `char_start` 定位 180/180 ✅。
- 配额回归：V100 / N80；natural 40 / hardcase 40；scope_widen 10、number_swap 8、caption_or_mechanism 6、trade_off_or_condition 6、alias_swap 6、alias_control 4；ft 6；V 层归一化逐字相等 100/100、最短 13 词；N 层逐字相等 0/80 ✅。

### 10.5 盲表泄漏复核：仍满足无泄漏口径

- 80 行，id 集合与 packet N 层完全一致；表头 12 列与规格一致，无禁列；`risk_tags` 非空 0/80、`label` 非空 0/80、`notes` 非空 0/80；正文禁词扫描仅 1 处 `partial`（普通英文词 "partially"，非标签）；claim/title/evidence/context 五字段与 packet 0 漂移；行序与 packet 不同，相邻同 slice 38 对，无聚集。
- 新增说明句（`annotation_sheet_n_v34.md` 第 17 行）："遇到含数字的 claim：请逐项对照 evidence 里的数字、计量单位以及相邻的增量/差值是否一致；判断一律以 evidence 为准，不要求 claim 内部各项之间互相自洽。" —— 通用数值核对提示，未点名任何行、未出现 number_swap 等类型词、未披露标签分布；与既有 supported/partial 定义中"数值/数值口径"措辞同口径，**不构成类型泄漏**。同时该句正面回应了原 NB-8（数字伴随增量不自洽）的标注口径问题。

### 10.6 复核结论

**`ACCEPTED_FOR_BLIND_LABELLING`**。

- 唯一 blocking 条目 `lightgcn:02` 已 FIXED，且未引入逐字短路或新的忠实度问题；`hrnet:04` 溯源错接与 context 页码标记剥离两项非 blocking 台账问题同步解除。
- 残留非 blocking 观察（不阻止开标，供盲标后复核参考）：
  1. WEAK partial 边界 3 条：`h:gin:06`、`h:hrnet:06`、`h:slowfast:04`；
  2. 高前缀重合 1 条：`h:lightgcn:07`（需判官读完 but 之后分句）；
  3. 表格名可见性 1 条：`n:gin:01`（数据集名仅在截图/excerpt，盲表列不含 excerpt；若盲标环境不附截图，可在复核时关注该行）。
