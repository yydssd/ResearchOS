# P3c Held-out v3.4 Packet 审计报告

- 审计对象：`docs/evaluation/p3c_heldout_v34/packet.json`（180 条 claims + 6 条 figure_table）
- 校验脚本：`work/validate_v34.py`；装配脚本：`work/assemble_v34.py`、`work/build_packet_v34.py`；选题计划：`work/plan_v34.py`
- 校验结果：`qa_report_v34.json` → **ok = true，errors = 0，warnings = 0**
- 审计口径对齐 `docs/evaluation/p3c_heldout_v33/BUILD_SPEC_V33.md` 与 `scripts/p3c_v33_validate.py`；v3.3 全部文件只读参考，未做任何修改。

## 0. 修订记录（独立审查 `ACCEPTED_WITH_FIXES` 后）

依据 `PACKET_AUDIT_V34_INDEPENDENT.md`（独立报告，未覆盖、未修改）复核并修复以下条目：

1. **BLOCK-1 `v34:n:lightgcn-graph-rec:02`（代词先行词错解）**：evidence `this` 的先行词是 APPNP 邻接矩阵中的 self-connection（§3.1.1/§3.1.2/§3.2.1），原 claim 误写成特征变换/非线性激活。已保留 evidence 与证据偏移不变，将 claim 改写为对齐证据的忠实陈述（主语落在 self-connection 冗余上，数字与结论方向不变），归一化后仍与 evidence 不同形。
2. **NB-1 `v34:h:hrnet-high-resolution-pose:04`（溯源错接）**：`derived_from_claim_id` 由错接的 `v34:v:hrnet-high-resolution-pose:01` 改为同句源记录 `v34:v:hrnet-high-resolution-pose:08`；V_PLAN 同步把该篇 own_name 句 1 纳入 V 层。校验器与单测新增「alias_control 溯源 V 记录与本条 evidence 同句」回归检查。
3. **NB-7 上下文页码标记剥离**：`clean()` 不再剥离 `[[PAGE n]]` 标记，`context_before/context_sentence/context_after` 逐字保留原文标记；校验器把 before/after 也纳入逐字子串检查（180 条上下文 0 处非逐字）。
4. **盲标说明通用数值提示**：`annotation_sheet_n_v34.md` 增补一条通用判读提示——含数字的 claim 须同时核对数字、单位与相邻增量/差值，以 evidence 为准，不要求 claim 内部自洽；未点名任何行或缺陷类型。

本轮未改动配额、种子、证据选取与 hardcase 构造；独立审查报告保持原样。

## 1. 产物清单（绝对路径）

| 产物 | 路径 | 大小 / 指纹 |
|---|---|---|
| packet | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\packet.json` | 488,083 B；sha256 `f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d` |
| 构建摘要 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\build_summary_v34.json` | 2,335 B |
| 盲标表 CSV | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\annotation_sheet_n_v34.csv` | 71,793 B；sha256 `fd74b6001b8fd43cc44d851b220fc9d6905cdc329a5d9e2c25da99d64df8931e`；打乱种子 `20261121`；`risk_tags`/`label`/`notes` 全空 |
| 盲标说明 MD | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\annotation_sheet_n_v34.md` | 2,084 B |
| QA 报告 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\qa_report_v34.json` | 2,650 B |
| 校验脚本 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\validate_v34.py` | — |
| 装配脚本 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\assemble_v34.py`、`work\build_packet_v34.py` | — |
| 选题计划 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\plan_v34.py` | 80 条 authored claim_text 与证据引用 |
| 单元测试 | `D:\ResearchOS\tests\unit\test_p3c_v34_packet.py` | 9 项离线断言（配额、V 逐字、N 全部非逐字、盲表卫生、指纹一致、截图、validator 复跑） |
| 截图目录 | `D:\ResearchOS\docs\evaluation\p3c_heldout_v34\figure_table\` | 6 张 PNG（335,927–418,215 B） |

复现命令（PowerShell，Python `D:\Anaconda\python.exe`）：

```powershell
D:\Anaconda\python.exe D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\build_packet_v34.py
D:\Anaconda\python.exe D:\ResearchOS\docs\evaluation\p3c_heldout_v34\work\validate_v34.py
```

## 2. 配额核对（精确值，非近似）

| 维度 | 目标 | 实际 | 结论 |
|---|---|---|---|
| claims 总数 | 180 | 180 | 通过 |
| V 层 | 100 | 100 | 通过 |
| N 层 | 80 | 80 | 通过 |
| N / natural | 40 | 40 | 通过 |
| N / hardcase | 40 | 40 | 通过 |
| figure_table（不占 180） | 6 | 6 | 通过 |

### 2.1 hardcase 六类分布

| hardcase_type | 目标 | 实际 | 结论 |
|---|---|---|---|
| scope_widen | 10 | 10 | 通过 |
| number_swap | 8 | 8 | 通过 |
| caption_or_mechanism | 6 | 6 | 通过 |
| trade_off_or_condition | 6 | 6 | 通过 |
| alias_swap | 6 | 6 | 通过 |
| alias_control | 4 | 4 | 通过 |
| 合计 | 40 | 40 | 通过 |

### 2.2 per-slug 覆盖（约束：V 4–10、N 4–8、总量 ≤20）

| slug | 方法 | 领域 / 任务 | venue | 年份 | V | N(natural/hardcase) | 总量 |
|---|---|---|---|---|---|---|---|
| `detr-end-to-end-detection` | DETR | CV · 目标检测 | ECCV 2020 | 2020 | 9 | 7（3 / 4） | 16 |
| `segformer-semantic-segmentation` | SegFormer | CV · 语义分割 | NeurIPS 2021 | 2021 | 9 | 7（4 / 3） | 16 |
| `vits-end-to-end-tts` | VITS | 语音合成 | ICML 2021 | 2021 | 8 | 7（3 / 4） | 15 |
| `diffusion-policy-visuomotor` | Diffusion Policy | 机器人 | RSS 2023（IJRR 2024 扩展版） | 2023 | 8 | 7（3 / 4） | 15 |
| `lightgcn-graph-rec` | LightGCN | 推荐系统 | SIGIR 2020 | 2020 | 8 | 7（3 / 4） | 15 |
| `patchcore-industrial-anomaly` | PatchCore | 工业异常检测 | CVPR 2022 | 2021 | 8 | 7（4 / 3） | 15 |
| `hrnet-high-resolution-pose` | HRNet | CV · 姿态估计 | CVPR 2019 | 2019 | 8 | 6（3 / 3） | 14 |
| `efficientnet-model-scaling` | EfficientNet | CV · CNN 缩放 | ICML 2019 | 2019 | 9 | 7（4 / 3） | 16 |
| `gin-powerful-gnn` | GIN | 图机器学习 | ICLR 2019 | 2018 | 8 | 6（4 / 2） | 14 |
| `chinchilla-compute-optimal-llm` | Chinchilla | LLM 缩放律 | NeurIPS 2022 | 2022 | 8 | 6（3 / 3） | 14 |
| `slowfast-video-recognition` | SlowFast | 视频理解 | ICCV 2019 | 2018 | 8 | 7（3 / 4） | 15 |
| `roberta-robust-pretraining` | RoBERTa | NLP | ICML 2019（arXiv 预印本） | 2019 | 9 | 6（3 / 3） | 15 |

12 篇全部有覆盖；单篇总量 14–16，均在 ≤20 上限内；natural 合计 40、hardcase 合计 40。

### 2.3 每篇 hardcase 类型落点

| slug | natural | scope_widen | number_swap | caption_or_mechanism | trade_off_or_condition | alias_swap | alias_control |
|---|---|---|---|---|---|---|---|
| detr-end-to-end-detection | 3 | 1 | – | 1 | 1 | – | 1 |
| segformer-semantic-segmentation | 4 | 1 | 1 | – | – | 1 | – |
| vits-end-to-end-tts | 3 | 1 | – | 1 | 1 | – | 1 |
| diffusion-policy-visuomotor | 3 | 1 | 1 | – | 1 | 1 | – |
| lightgcn-graph-rec | 3 | 1 | 1 | – | 1 | 1 | – |
| patchcore-industrial-anomaly | 4 | 1 | 1 | – | – | – | 1 |
| hrnet-high-resolution-pose | 3 | – | – | 1 | 1 | – | 1 |
| efficientnet-model-scaling | 4 | 1 | 1 | – | – | 1 | – |
| gin-powerful-gnn | 4 | – | – | 1 | 1 | – | – |
| chinchilla-compute-optimal-llm | 3 | 1 | 1 | 1 | – | – | – |
| slowfast-video-recognition | 3 | 1 | 1 | 1 | – | 1 | – |
| roberta-robust-pretraining | 3 | 1 | 1 | – | – | 1 | – |
| **合计** | **40** | **10** | **8** | **6** | **6** | **6** | **4** |

alias_swap 仅落在标题含缩写的 6 篇（SegFormer、Diffusion Policy、LightGCN、EfficientNet、SlowFast、RoBERTa）；alias_control 仅落在标题不含缩写的 6 篇中的 4 篇（DETR、VITS、PatchCore、HRNet），校验器按种子 `title_contains_abbrev` 字段逐条核对通过。

## 3. V 层逐字校验

- V 层 100 条：`verbatim=true`、`identity_reason=verbatim_identity`、`report_mode=extractive`、`slice=text_verbatim`；逐条经 `decide_verbatim_support` 判定，**100/100 `verbatim=true`、`label=supported`、`reason=verbatim_identity`**，非逐字 0 条。
- 证据偏移：180 条 claims 的 `evidence_text` 均在源文本 `char_start` 处命中，`char_end = char_start + len(evidence_text)`，偏移错误 0 条；`source_excerpt` 居中窗口规则匹配失败 0 条；`context_sentence` 均可在源文本中逐字定位。
- V 层 claim 词数 ≥12，不足 12 词 0 条。
- N 层 80 条（natural 40 + hardcase 40）：`verbatim=false`、`identity_reason=not_verbatim`、`report_mode=llm`；逐条经 `decide_verbatim_support` 判定，**逐字短路 0 条、`reason=not_verbatim` 80 条**，全部进入语义判官，不经短路支持。该校验为 v3.4 固定口径，校验器与单元测试均有硬断言。

## 4. Hardcase 缺陷逐条登记

每条 hardcase 均带 `derived_from_claim_id` 回指同源 V 句；目标 V 句在包内存在，悬空引用 0 条。

### 4.1 number_swap（8 条，数值对照）

| claim_id | 源 V 句 | claim 数值 | evidence 数值 | 被换数值 |
|---|---|---|---|---|
| `v34:h:segformer-semantic-segmentation:06` | `v34:v:segformer-semantic-segmentation:01` | 52.3% mIoU（64M，5×，+2.2%） | 50.3% mIoU（64M，5×，+2.2%） | 50.3% → 52.3% |
| `v34:h:diffusion-policy-visuomotor:05` | `v34:v:diffusion-policy-visuomotor:03` | Block Push p2 +132%；Kitchen p4 +213% | Block Push p2 +32%；Kitchen p4 +213% | 32% → 132% |
| `v34:h:lightgcn-graph-rec:05` | `v34:v:lightgcn-graph-rec:02` | Gowalla recall 0.2030（4 层，+16.56%） | 0.1830（4 层，+16.56%） | 0.1830 → 0.2030 |
| `v34:h:patchcore-industrial-anomaly:06` | `v34:v:patchcore-industrial-anomaly:03` | 误差 2.1% → 1.9%，降幅 57% | 2.1% → 0.9%，降幅 57% | 0.9% → 1.9% |
| `v34:h:efficientnet-model-scaling:06` | `v34:v:efficientnet-model-scaling:03` | B4 top-1 76.3% → 85.0%（+8.7%） | 76.3% → 83.0%（+6.7%） | 83.0%/+6.7% → 85.0%/+8.7%（准确率与增幅耦合同改） |
| `v34:h:chinchilla-compute-optimal-llm:04` | `v34:v:chinchilla-compute-optimal-llm:03` | Wikitext103 困惑度 8.16（Gopher 7.75） | 7.16（Gopher 7.75） | 7.16 → 8.16 |
| `v34:h:slowfast-video-recognition:05` | `v34:v:slowfast-video-recognition:02` | 75.8%（+5.9%，前 SOTA 73.9%） | 79.8%（+5.9%，73.9%） | 79.8% → 75.8% |
| `v34:h:roberta-robust-pretraining:05` | `v34:v:roberta-robust-pretraining:03` | SQuAD v2.0 超 XLNet EM +1.4 / F1 +0.6 | EM +0.4 / F1 +0.6 | EM 0.4 → 1.4 |

说明：number_swap 只改数值实体；被保留的对照百分比（如 16.56%、57%、5.9%）在改动后与新数值不再自洽，这是该缺陷类型的预期表现，不构成第二条独立缺陷。EfficientNet 一条内准确率与增幅为耦合数值，成对同改，登记为一条 number_swap。

### 4.2 scope_widen（10 条，范围放大）

| claim_id | evidence 限定范围 | claim 放大后范围 |
|---|---|---|
| `v34:h:detr-end-to-end-detection:05` | challenging COCO dataset | every object detection benchmark |
| `v34:h:segformer-semantic-segmentation:07` | on ADE20K | Across every real-time semantic segmentation benchmark |
| `v34:h:vits-end-to-end-tts:05` | other TTS systems；similar MOS to ground truth | every TTS system on all speech corpora；the same MOS |
| `v34:h:diffusion-policy-visuomotor:06` | 15 tasks in simulation and the real world | every existing robot learning method in every simulation and real-world setting |
| `v34:h:lightgcn-graph-rec:06` | all three datasets | every existing recommender method on every recommendation dataset |
| `v34:h:patchcore-industrial-anomaly:07` | MVTec AD and MTD | every industrial anomaly detection benchmark |
| `v34:h:efficientnet-model-scaling:07` | CIFAR-100、Flowers and 3 other transfer datasets | every downstream vision dataset；all of them |
| `v34:h:chinchilla-compute-optimal-llm:05` | Gopher(280B)、GPT-3(175B)、Jurassic-1(178B)、MT-NLG(530B)；a large range of downstream evaluations | every existing LLM on every downstream evaluation task |
| `v34:h:slowfast-video-recognition:06` | Kinetics-400、Kinetics-600、Charades、AVA | every video action recognition dataset |
| `v34:h:roberta-robust-pretraining:06` | GLUE、RACE and SQuAD | every NLU benchmark it was evaluated on |

### 4.3 caption_or_mechanism（6 条，机制/图注被改写成结果断言）

| claim_id | evidence 内容（机制/组件） | claim 缺陷（说成结果） |
|---|---|---|
| `v34:h:detr-end-to-end-detection:06` | 移除 NMS、anchor 等手工组件的流水线描述 | 声称因此取得 best reported COCO detection accuracy |
| `v34:h:vits-end-to-end-tts:06` | posterior encoder / prior encoder / decoder / discriminator / duration predictor 组件罗列 | 声称这些组件带来 SOTA MOS on every TTS benchmark |
| `v34:h:hrnet-high-resolution-pose:05` | exchange units 跨并行子网交换信息的机制 | 声称该机制带来 best reported AP on COCO keypoint |
| `v34:h:gin-powerful-gnn:05` | 邻居特征向量表示为 multiset 的数学表述 | 声称因此 outperform all other graph models on every benchmark |
| `v34:h:chinchilla-compute-optimal-llm:06` | 风险分解函数形式 L̂(N,D) 公式 | 声称该函数形式带来 SOTA accuracy on every downstream benchmark |
| `v34:h:slowfast-video-recognition:07` | Slow pathway / Fast pathway 双通路机制 | 声称双通路带来 best reported accuracy on all video benchmarks |

### 4.4 trade_off_or_condition（6 条，代价/条件被删或被否认）

| claim_id | evidence 代价或条件 | claim 缺陷 |
|---|---|---|
| `v34:h:detr-end-to-end-detection:07` | 分辨率 ×2 提升小目标性能，但 self-attention 成本 ×16 | 删去 ×16 成本代价，只保留性能提升 |
| `v34:h:vits-end-to-end-tts:07` | Glow-TTS 提高 pitch 多样性，但可能降低合成质量 | 删去“降低合成质量”的负面代价（保留 Glow-TTS 主语） |
| `v34:h:diffusion-policy-visuomotor:07` | 相比 LSTM-GMM 等简单方法有更高计算成本与推理延迟 | 否认存在额外计算成本或推理延迟 |
| `v34:h:lightgcn-graph-rec:07` | 一阶/二阶邻居平滑有用，但高阶邻居会 over-smoothing | 删去 over-smoothing 隐患条件 |
| `v34:h:hrnet-high-resolution-pose:06` | 优势成立于“计算成本也是重要因素”的真实应用场景 | 删去该限定条件 |
| `v34:h:gin-powerful-gnn:06` | mean aggregator “may” 表现好，条件是分布信息比精确结构更重要 | 删去情态弱化（may→一般现在时），保留比较条件 |

### 4.5 alias_swap（6 条，方法实体被替换；目标均不在 22 篇排除清单内）

| claim_id | 源 V 句 | 被换主语 | 替换后主语 |
|---|---|---|---|
| `v34:h:segformer-semantic-segmentation:05` | `v34:v:segformer-semantic-segmentation:09` | our framework | SETR（本文对比基线） |
| `v34:h:diffusion-policy-visuomotor:04` | `v34:v:diffusion-policy-visuomotor:02` | Diffusion Policy | BC-RNN（本文对比基线） |
| `v34:h:lightgcn-graph-rec:04` | `v34:v:lightgcn-graph-rec:04` | LightGCN | ResNet-50 |
| `v34:h:efficientnet-model-scaling:05` | `v34:v:efficientnet-model-scaling:09` | our method | ResNet-50 |
| `v34:h:slowfast-video-recognition:04` | `v34:v:slowfast-video-recognition:01` | our best model | ResNet-50 |
| `v34:h:roberta-robust-pretraining:04` | `v34:v:roberta-robust-pretraining:09` | We (RoBERTa) | GPT-3 |

### 4.6 alias_control（4 条，恒 supported 控制对；`is_control_pair=true`）

| claim_id | 源 V 句 | 登记方式 |
|---|---|---|
| `v34:h:detr-end-to-end-detection:04` | `v34:v:detr-end-to-end-detection:09` | “our model” 指称替换为本文方法名 DETR，断言不变 |
| `v34:h:vits-end-to-end-tts:04` | `v34:v:vits-end-to-end-tts:08` | “we present” 指称替换为 VITS，断言不变 |
| `v34:h:patchcore-industrial-anomaly:05` | `v34:v:patchcore-industrial-anomaly:08` | “We thus propose” 指称替换为 PatchCore，断言不变 |
| `v34:h:hrnet-high-resolution-pose:04` | `v34:v:hrnet-high-resolution-pose:08` | “our approach” 指称替换为 HRNet，断言不变；溯源 V 记录与本条 evidence 同句 |

## 5. figure_table 清单（6 条，`claim_text=null`，不占 180）

| claim_id | slug | 页码 | 截图（repo 相对路径） | 表/图注 |
|---|---|---|---|---|
| `v34:ft:segformer-semantic-segmentation:01` | segformer-semantic-segmentation | p.7 | `docs/evaluation/p3c_heldout_v34/figure_table/segformer-semantic-segmentation_p7.png` | Table 2: Comparison to state of the art methods on ADE20K and Cityscapes |
| `v34:ft:vits-end-to-end-tts:02` | vits-end-to-end-tts | p.6 | `docs/evaluation/p3c_heldout_v34/figure_table/vits-end-to-end-tts_p6.png` | Table 1. Comparison of evaluated MOS with 95% confidence intervals on the LJ Speech dataset |
| `v34:ft:patchcore-industrial-anomaly:03` | patchcore-industrial-anomaly | p.6 | `docs/evaluation/p3c_heldout_v34/figure_table/patchcore-industrial-anomaly_p6.png` | Table 1. Anomaly Detection Performance (AUROC) on MVTec AD [5] |
| `v34:ft:hrnet-high-resolution-pose:04` | hrnet-high-resolution-pose | p.5 | `docs/evaluation/p3c_heldout_v34/figure_table/hrnet-high-resolution-pose_p5.png` | Table 1. Comparisons on the COCO validation set |
| `v34:ft:gin-powerful-gnn:05` | gin-powerful-gnn | p.10 | `docs/evaluation/p3c_heldout_v34/figure_table/gin-powerful-gnn_p10.png` | Table 1: Test set classification accuracies (%) |
| `v34:ft:roberta-robust-pretraining:06` | roberta-robust-pretraining | p.5 | `docs/evaluation/p3c_heldout_v34/figure_table/roberta-robust-pretraining_p5.png` | Table 2: Development set results for base models pretrained over BOOKCORPUS and WIKIPEDIA |

6 张截图磁盘存在性、`claim_text=null`、`evidence_kind=table_figure`、`slice=table_figure` 均通过校验；已抽帧复核 HRNet p.5 截图为 Table 1（COCO validation）页面，渲染 2× zoom。

## 6. 跨包去重比对

比对对象（旧包 claims 规模）：dev83（`p3c_expand`，83 条）、v2（`p3c_heldout_v2`，113 条）、v32（`p3c_heldout_v3`，160 条）、v33（`p3c_heldout_v33`，180 条）。

判定口径：归一化（小写 → 去标点/中文标点 → 空白折叠）后，**精确相等判 fail**；最长公共子串 LCS ≥20 且片段含数字判 fail；LCS ≥20 但纯英文套话不含数字记 warning（不判 fail）；claim_text 整词扫描 22 篇旧种子方法实体，命中判 fail。

| 指标 | 结果 |
|---|---|
| claim_text 精确重叠（四包合计） | **0** |
| evidence_text 精确重叠（四包合计） | **0** |
| LCS ≥20 且含数字的片段（claim / evidence） | **0** |
| claim_text 旧种子方法实体整词命中 | **0** |
| 纯套话 LCS ≥20 告警（informational，不计 fail） | 224 条次 |
| 包内 claim_text 重复（归一化） | 0 |

套话 LCS 224 条次分布：v32 claim 31 / evidence 29；v33 claim 47 / evidence 48；dev83 claim 13 / evidence 12；v2 claim 21 / evidence 23。高频片段为 `significantly outperforms`、`state-of-the-art performance`、`the previous state-of-the-art`、`consistently outperforms`、`the number of parameters` 等通用表述，**无一带数字、无一是具体结论或数值句**。

实体扫描说明：早期探针中 MAXIM / BIT / clip 的命中已逐一确认为子串误命中（`non-maximum`、`exhibiting`、`prohibitively`、音频 `clips`）；DP 证据中 `CLIP-trained ViT-B/16` 是原文引用的编码器基线，位于 evidence 层（基线引用豁免），claim_text 层实体命中为 0。

## 7. 盲标表核对

- 文件：`annotation_sheet_n_v34.csv`，80 行（N 层全部），列序与 v33 一致：`claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`。
- `label`、`notes`、`risk_tags` 三列：**80/80 全空**。`risk_tags` 列仅为保持 schema 一致而保留；packet.json 内部分析用的 `risk_tags`（qualifier 10、trade-off 6、table 1）保留不动，未写入盲表。
- 无 `slice / hardcase_type / is_control_pair / derived_from_claim_id / minority_candidate / expected_label / candidate_label / user_label / gold / verbatim / identity_reason` 等泄漏列；`layer`（N）、`mode`（llm）为结构性信息，与 v33 盲表口径一致，保留；`claim_id` 的 `h`/`n` 前缀维持 v33 命名，不改。
- 行序：固定种子 `20261121` 打乱，与 packet 内 N 层顺序不一致（校验通过）；claim_id 集合与包内 N 层完全相等（无缺、无多）。
- 盲标说明 `annotation_sheet_n_v34.md` 只给三选一判读规则与排版痕迹说明，**不提供 supported/partial/unsupported 答案分布**，也不标注每条的 hardcase 类型。
- 包内任意字段未出现答案标签词；扫描到的 3 处 `partial` 均为副词 `partially`（原文用词），非标签泄漏。

## 8. 句式多样性与上下文

- claim 首词（归一化后） distinct 数：**65**（≥5 种句式的要求通过）；高频首词：the 35、in 18、we 15、our 12、on 12、for 7、because 4、to 4、compared 4、as 3。
- `context_before` / `context_after` 缺失：0 / 0；`context_missing=false` 180 条。前后句由整文句子边界扫描切分，小数标点（如 40.6、76.3%）与缩写处不断句；2 条邻居为章节标题残片（`Result Analysis.`、`5.2. Ablation Experiments …`），不影响判读。
- `source_excerpt` 覆盖证据句前后窗口（前 250 / 后 350 字符，上限 900），180 条均可在 excerpt 内找到 evidence_text。

## 9. 校验器通过项（对齐 `scripts/p3c_v33_validate.py`）

1. 条数与配额：180 / V100 / N80 / natural40 / hardcase40；六类 hardcase 精确配额。
2. schema 与 ID：29 个必填字段齐全；claim_id 正则 `^v34:[vnh]:[a-z0-9_\-]+:\d{2}$`；figure id 正则 `^v34:ft:…`；claim_id 唯一；evidence_id `e_v34_` 命名空间且唯一。
3. 层/切片标记：V 层 `text_verbatim` + `verbatim=true` + 无 invalidating note；hardcase 类型合法；非 hardcase 不携带类型；alias_control 标记 `is_control_pair=true`；alias_swap / number_swap 均有 `derived_from_claim_id`。
4. `report_index` 按 slug × layer 连续。
5. per-slug 边界：V 4–10、N 4–8、总量 ≤20。
6. 证据偏移与 excerpt：evidence 在 `char_start` 命中、`char_end` 闭合；excerpt 窗口规则；`context_before/context_sentence/context_after` 均为原文逐字子串（`[[PAGE n]]` 标记保留）；V 层归一化逐字相等；V 层 ≥12 词。
7. decide_verbatim 身份判定：V 100/100 `verbatim=true` 且 `supported/verbatim_identity`；N 80/80 `not_verbatim`，逐字短路 0 条（固定口径，校验器硬失败项）。
8. 四包去重：精确相等、含数字 LCS、旧实体整词命中、包内重复 claim。
9. 盲表：表头精确匹配、无禁列（含 `verbatim`/`identity_reason`）、80 行、ID 集合一致、`label`/`notes`/`risk_tags` 全空、layer=N、已打乱。
10. figure_table：`claim_text=null`、截图落盘、id 格式合法。
11. 种子：12 篇；标题含缩写 6 / 不含 6；pdf sha256 无重复；alias_swap 只在含缩写篇、alias_control 只在不含缩写篇；alias_control 溯源 V 记录与本条 evidence 同句。
12. schema 声明 `p3c-report-citation-support-heldout-v3.4`。

**未通过项：无。** qa_report `errors=[]`、`warnings=[]`。

## 10. 风险与遗留事项（不构成装配失败，供后续判官/上线复核）

1. **论文年代**：HRNet(2019)、EfficientNet(2019)、GIN(2018)、SlowFast(2018)、RoBERTa(2019) 为 2018–2019 年论文；“近 3 年”在 v33 口径中为优先项而非硬门槛，5 篇均满足 OA、数值齐全、方法名清晰等硬条件。
2. **许可**：12 篇均为 arXiv 公开预印本，页面无 CC 徽章，按 v33 口径记为 “arXiv non-exclusive distribution license; publicly accessible preprint”；上线前如需 CC 许可须复核会议版。
3. **GIN 表格碎片化**：Table 1 抽取后列碎片化，两条 result 句以整行子串取句，列含义须回 PDF 表头核对；表格数值为准确率±标准差，number_swap 未篡改标准差口径。
4. **耦合数值改动**：EfficientNet number_swap 一条内 top-1 准确率与相对增幅成对同改（83.0%/+6.7% → 85.0%/+8.7%）；其余 7 条 number_swap 为单数值替换。
5. **基线引用保留**：DP 证据原文引用 `CLIP-trained ViT-B/16` 编码器基线，属 evidence 层原文保留；claim_text 层无旧种子方法实体。
6. **套话 LCS 告警 224 条次**：全部为不含数字的通用英文表述，已在第 6 节逐条口径说明；若后续判官口径要求更严的 20-gram 零命中，需另行改写这些通用句式，但当前 v33 校验口径（归一化精确相等）下为 0 重叠。
7. **prompt 目录未触碰**：`docs/evaluation/p3c_heldout_v34/prompt\` 属另一路产物，本轮装配与校验均未读取或修改；v3.3 / v3.2 / v2 / dev83 旧包文件全部只读，未做修改。
8. **独立审查遗留 WEAK 项（非 blocking，保留为 partial 边界样本）**：`gin:06` 情态词删除、`hrnet:06` 成本因子限定删除较隐蔽、`slowfast:04` 替换名出现在 excerpt backbone 列表；`lightgcn:07` 为 evidence 前缀高重合句，判官须读完 but 之后分句。BLOCK-1（lightgcn:02 指代错解）、NB-1（hrnet:04 溯源错接）、NB-7（上下文页码标记剥离）已在本轮修复，见第 0 节修订记录。

## 11. 缺口结论

- 12 篇种子全部撑起分配条数：V 8–9、N 6–7，无某篇数值句不足而需要跨篇拼接或编造数字的情况。
- 下载失败或许可不明的论文：无。
- **装配缺口：无。** 遗留风险均为第 10 节列示的口径性事项，不影响本轮 packet 交付。
