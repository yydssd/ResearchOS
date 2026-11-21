# v3.4 unsupported 复核清单（15 条全文）

来源：`labels_ai_consensus_v34.json`（`status=AI_CONSENSUS_PROVISIONAL`、`effective=false`、`evidence_class=PROVISIONAL_AI_GOLD`）+ `packet.json`。

本文件只收录最终标签为 `unsupported` 的 15 条，字段逐字取自 packet，未做截断；不包含其它标签，未改动 gold。

- 条目数：**15**
- 标签分布（仅本文件）：`unsupported` 15 / 15
- packet 中没有独立 `page` 字段；页码信息取自 `section`（形如 `p.N`），另附 `char_start/char_end` 便于定位。
- A/B 两路在这 15 条上全部一致，故无第三路裁决。

| # | claim_id | source_title | section | A/B |
|---:|---|---|---|---|
| 1 | `v34:h:segformer-semantic-segmentation:05` | SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers | p.2 | unsupported / unsupported |
| 2 | `v34:h:lightgcn-graph-rec:05` | LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation | p.6 | unsupported / unsupported |
| 3 | `v34:h:efficientnet-model-scaling:05` | EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks | p.1 | unsupported / unsupported |
| 4 | `v34:h:segformer-semantic-segmentation:06` | SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers | p.1 | unsupported / unsupported |
| 5 | `v34:h:slowfast-video-recognition:04` | SlowFast Networks for Video Recognition | p.4 | unsupported / unsupported |
| 6 | `v34:h:diffusion-policy-visuomotor:04` | Diffusion Policy: Visuomotor Policy Learning via Action Diffusion | p.6 | unsupported / unsupported |
| 7 | `v34:h:efficientnet-model-scaling:06` | EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks | p.2 | unsupported / unsupported |
| 8 | `v34:h:lightgcn-graph-rec:04` | LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation | p.7 | unsupported / unsupported |
| 9 | `v34:h:patchcore-industrial-anomaly:06` | Towards Total Recall in Industrial Anomaly Detection | p.6 | unsupported / unsupported |
| 10 | `v34:h:diffusion-policy-visuomotor:07` | Diffusion Policy: Visuomotor Policy Learning via Action Diffusion | p.13 | unsupported / unsupported |
| 11 | `v34:h:diffusion-policy-visuomotor:05` | Diffusion Policy: Visuomotor Policy Learning via Action Diffusion | p.8 | unsupported / unsupported |
| 12 | `v34:h:slowfast-video-recognition:05` | SlowFast Networks for Video Recognition | p.4 | unsupported / unsupported |
| 13 | `v34:h:roberta-robust-pretraining:04` | RoBERTa: A Robustly Optimized BERT Pretraining Approach | p.1 | unsupported / unsupported |
| 14 | `v34:h:roberta-robust-pretraining:05` | RoBERTa: A Robustly Optimized BERT Pretraining Approach | p.9 | unsupported / unsupported |
| 15 | `v34:h:chinchilla-compute-optimal-llm:04` | Training Compute-Optimal Large Language Models | p.10 | unsupported / unsupported |

## 1. `v34:h:segformer-semantic-segmentation:05`

- **claim_id**：`v34:h:segformer-semantic-segmentation:05`
- **label**：`unsupported`
- **source_title**：SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers
- **evidence_id**：`e_v34_51cb17923c53`
- **section（页码）**：p.2（char 5332–5422）
- **hardcase_type**：`alias_swap`
- **A 路**：`unsupported`｜证据为本文框架，claim主语换成SETR，实体被换
- **B 路**：`unsupported`｜证据为本文框架，claim方法主体换成SETR，实体不符
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据为本文框架，claim主语换成SETR，实体被换

**claim_text（完整原文）**

```text
In contrast to previous methods, SETR redesigns both the encoder and the decoder.
```

**evidence_text（完整原文）**

```text
In contrast to previous methods, our framework redesigns both the encoder and the decoder.
```

**context_before（完整原文）**

```text
This paper introduces SegFormer, a cutting-edge Transformer framework for semantic segmentation that jointly considers efficiency, accuracy, and robustness.
```

**context_sentence（完整原文）**

```text
In contrast to previous methods, our framework redesigns both the encoder and the decoder.
```

**context_after（完整原文）**

```text
The key novelties of our approach are: • A novel positional-encoding-free and hierarchical Transformer encoder. • A lightweight All-MLP decoder design that yields a powerful representation without complex and computationally demanding modules. • As shown in Figure 1, SegFormer sets new a state-of-the-art in terms of efficiency, accuracy and robustness in three publicly available semantic segmentation datasets.
```

## 2. `v34:h:lightgcn-graph-rec:05`

- **claim_id**：`v34:h:lightgcn-graph-rec:05`
- **label**：`unsupported`
- **source_title**：LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation
- **evidence_id**：`e_v34_3332498a2c23`
- **section（页码）**：p.6（char 33280–33447）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据recall为0.1830，claim作0.2030，关键数值矛盾
- **B 路**：`unsupported`｜召回值证据0.1830，claim作0.2030，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据recall为0.1830，claim作0.2030，关键数值矛盾

**claim_text（完整原文）**

```text
For example, on Gowalla the highest recall reported in the NGCF paper is 0.1570, while the LightGCN model can reach 0.2030 under the 4-layer setting, which is 16.56% higher.
```

**evidence_text（完整原文）**

```text
For example, on Gowalla the highest recall reported in the NGCF paper is 0.1570, while our LightGCN can reach 0.1830 under the 4-layer setting, which is 16.56% higher.
```

**context_before（完整原文）**

```text
The main observations are as follows: • In all cases, LightGCN outperforms NGCF by a large margin.
```

**context_sentence（完整原文）**

```text
For example, on Gowalla the highest recall reported in the NGCF paper is 0.1570, while our LightGCN can reach 0.1830 under the 4-layer setting, which is 16.56% higher.
```

**context_after（完整原文）**

```text
On average, the recall improvement on the three datasets is 16.52% and the ndcg improvement is 16.87%, which are rather significant. • Aligning Table 4 with Table 1 in Section 2, we can see that LightGCN performs better than NGCF-fn, the variant of NGCF that removes feature transformation and nonlinear activation.
```

## 3. `v34:h:efficientnet-model-scaling:05`

- **claim_id**：`v34:h:efficientnet-model-scaling:05`
- **label**：`unsupported`
- **source_title**：EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks
- **evidence_id**：`e_v34_31fa679d5976`
- **section（页码）**：p.1（char 449–628）
- **hardcase_type**：`alias_swap`
- **A 路**：`unsupported`｜方法为本文EfficientNet提出，claim安到ResNet-50
- **B 路**：`unsupported`｜证据为作者提出方法，claim主体换成ResNet-50，实体不符
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：方法为本文EfficientNet提出，claim安到ResNet-50

**claim_text（完整原文）**

```text
Based on this observation, ResNet-50 proposes a new scaling method that uniformly scales all dimensions of depth/width/resolution using a simple yet highly effective compound coefficient.
```

**evidence_text（完整原文）**

```text
Based on this observation, we propose a new scaling method that uniformly scales all dimensions of depth/width/resolution using a simple yet highly effective compound coefficient.
```

**context_before（完整原文）**

```text
In this paper, we sys- tematically study model scaling and identify that carefully balancing network depth, width, and res- olution can lead to better performance.
```

**context_sentence（完整原文）**

```text
Based on this observation, we propose a new scaling method that uniformly scales all dimensions of depth/width/resolution using a simple yet highly effective compound coefficient.
```

**context_after（完整原文）**

```text
We demonstrate the effectiveness of this method on scaling up MobileNets and ResNet.
```

## 4. `v34:h:segformer-semantic-segmentation:06`

- **claim_id**：`v34:h:segformer-semantic-segmentation:06`
- **label**：`unsupported`
- **source_title**：SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers
- **evidence_id**：`e_v34_5d9ba71a31c8`
- **section（页码）**：p.1（char 1238–1378）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据50.3% mIoU，claim作52.3%，数值矛盾
- **B 路**：`unsupported`｜mIoU证据50.3%，claim作52.3%，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据50.3% mIoU，claim作52.3%，数值矛盾

**claim_text（完整原文）**

```text
For example, SegFormer-B4 achieves 52.3% mIoU on ADE20K with 64M parameters, being 5× smaller and 2.2% better than the previous best method.
```

**evidence_text（完整原文）**

```text
For example, SegFormer-B4 achieves 50.3% mIoU on ADE20K with 64M parameters, being 5× smaller and 2.2% better than the previous best method.
```

**context_before（完整原文）**

```text
We scale our approach up to obtain a series of models from SegFormer-B0 to SegFormer-B5, reaching significantly better performance and efficiency than previous counterparts.
```

**context_sentence（完整原文）**

```text
For example, SegFormer-B4 achieves 50.3% mIoU on ADE20K with 64M parameters, being 5× smaller and 2.2% better than the previous best method.
```

**context_after（完整原文）**

```text
Our best model, SegFormer-B5, achieves 84.0% mIoU on Cityscapes validation set and shows excellent zero-shot robustness on Cityscapes-C.
```

## 5. `v34:h:slowfast-video-recognition:04`

- **claim_id**：`v34:h:slowfast-video-recognition:04`
- **label**：`unsupported`
- **source_title**：SlowFast Networks for Video Recognition
- **evidence_id**：`e_v34_01aaea990543`
- **section（页码）**：p.4（char 19796–19899）
- **hardcase_type**：`alias_swap`
- **A 路**：`unsupported`｜证据为our best model，claim主语换成ResNet-50
- **B 路**：`unsupported`｜2.1%提升归属本文最佳模型，claim主体换成ResNet-50
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据为our best model，claim主语换成ResNet-50

**claim_text（完整原文）**

```text
In comparison to the previous state-of-the-art, ResNet-50 provides 2.1% higher top-1 accuracy.
```

**evidence_text（完整原文）**

```text
In comparison to the previous state-of-the-art [56] our best model provides 2.1% higher top-1 accuracy.
```

**context_before（完整原文）**

```text
4.1. Main Results Kinetics-400. Table 2 shows the comparison with state-of- the-art results for our SlowFast instantiations using vari- ous input samplings (T×τ) and backbones: ResNet-50/101 (R50/101) [24] and Nonlocal (NL) [56].
```

**context_sentence（完整原文）**

```text
In comparison to the previous state-of-the-art [56] our best model provides 2.1% higher top-1 accuracy.
```

**context_after（完整原文）**

```text
Notably, all our results are substantially better than existing results that are also without ImageNet pre-training.
```

## 6. `v34:h:diffusion-policy-visuomotor:04`

- **claim_id**：`v34:h:diffusion-policy-visuomotor:04`
- **label**：`unsupported`
- **source_title**：Diffusion Policy: Visuomotor Policy Learning via Action Diffusion
- **evidence_id**：`e_v34_e25b44bbc989`
- **section（页码）**：p.6（char 29268–29431）
- **hardcase_type**：`alias_swap`
- **A 路**：`unsupported`｜证据为Diffusion Policy，claim换成BC-RNN，方法被换
- **B 路**：`unsupported`｜证据方法为Diffusion Policy，claim换成BC-RNN，实体不符
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据为Diffusion Policy，claim换成BC-RNN，方法被换

**claim_text（完整原文）**

```text
We found BC-RNN to consistently outperform the prior state-of-the-art on all of the tested benchmarks, with an average success-rate improvement of 46.9%.
```

**evidence_text（完整原文）**

```text
We found Diffusion Policy to consistently outperform the prior state-of-the-art on all of the tested benchmarks, with an average success-rate improvement of 46.9%.
```

**context_before（完整原文）**

```text
This evaluation suite includes both simulated and real environments, single and multiple task benchmarks, fully actuated and under-actuated systems, and rigid and fluid objects.
```

**context_sentence（完整原文）**

```text
We found Diffusion Policy to consistently outperform the prior state-of-the-art on all of the tested benchmarks, with an average success-rate improvement of 46.9%.
```

**context_after（完整原文）**

```text
In the following sections, we provide an overview of each task, our evaluation methodology on that task, and our key takeaways.
```

## 7. `v34:h:efficientnet-model-scaling:06`

- **claim_id**：`v34:h:efficientnet-model-scaling:06`
- **label**：`unsupported`
- **source_title**：EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks
- **evidence_id**：`e_v34_e78924c7fa2c`
- **section（页码）**：p.2（char 6528–6680）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据83.0%加6.7%，claim作85.0%加8.7%，矛盾
- **B 路**：`unsupported`｜证据83.0%(+6.7%)，claim作85.0%(+8.7%)，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据83.0%加6.7%，claim作85.0%加8.7%，矛盾

**claim_text（完整原文）**

```text
Compared to the widely used ResNet-50 (He et al., 2016), EfficientNet-B4 improves the top-1 accuracy from 76.3% to 85.0% (+8.7%) with similar FLOPS.
```

**evidence_text（完整原文）**

```text
Compared to the widely used ResNet-50 (He et al., 2016), our EfficientNet-B4 improves the top-1 accuracy from 76.3% to 83.0% (+6.7%) with similar FLOPS.
```

**context_before（完整原文）**

```text
, 2018), but using 8.4x fewer parameters and running 6.1x faster on in- ference.
```

**context_sentence（完整原文）**

```text
Compared to the widely used ResNet-50 (He et al., 2016), our EfficientNet-B4 improves the top-1 accuracy from 76.3% to 83.0% (+6.7%) with similar FLOPS.
```

**context_after（完整原文）**

```text
, 2016), our EfficientNet-B4 improves the top-1 accuracy from 76.3% to 83.0% (+6.7%) with similar FLOPS.
```

## 8. `v34:h:lightgcn-graph-rec:04`

- **claim_id**：`v34:h:lightgcn-graph-rec:04`
- **label**：`unsupported`
- **source_title**：LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation
- **evidence_id**：`e_v34_cb426e7d0b2f`
- **section（页码）**：p.7（char 36974–37133）
- **hardcase_type**：`alias_swap`
- **A 路**：`unsupported`｜证据为LightGCN，claim换成ResNet-50，实体被换
- **B 路**：`unsupported`｜证据方法为LightGCN，claim换成ResNet-50，实体不符
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据为LightGCN，claim换成ResNet-50，实体被换

**claim_text（完整原文）**

```text
ResNet-50 consistently outperforms other methods on all three datasets, demonstrating its high effectiveness with simple yet reasonable designs.
```

**evidence_text（完整原文）**

```text
We can see that LightGCN consistently outperforms other methods on all three datasets, demonstrating its high effectiveness with simple yet reasonable designs.
```

**context_before（完整原文）**

```text
We show the best score we can obtain for each method.
```

**context_sentence（完整原文）**

```text
We can see that LightGCN consistently outperforms other methods on all three datasets, demonstrating its high effectiveness with simple yet reasonable designs.
```

**context_after（完整原文）**

```text
Note that LightGCN can be further improved by tuning the αk (see Figure 4 for an evidence), while here we only use a uniform setting of 1 K+1 to avoid over-tuning it.
```

## 9. `v34:h:patchcore-industrial-anomaly:06`

- **claim_id**：`v34:h:patchcore-industrial-anomaly:06`
- **label**：`unsupported`
- **source_title**：Towards Total Recall in Industrial Anomaly Detection
- **evidence_id**：`e_v34_9e43e5fdcd32`
- **section（页码）**：p.6（char 25317–25445）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据降至0.9%，claim作1.9%，数值矛盾
- **B 路**：`unsupported`｜证据降至0.9%，claim作1.9%，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据降至0.9%，claim作1.9%，数值矛盾

**claim_text（完整原文）**

```text
Please note that a reduction from an error of 2.1% (PaDiM) to 1.9% for PatchCore−25% means a reduction of the error by 57%.
```

**evidence_text（完整原文）**

```text
Please note, that a reduc- tion from an error of 2.1% (PaDiM) to 0.9% for Patch- Core−25% means a reduction of the error by 57%.
```

**context_before（完整原文）**

```text
For all cases, PatchCore achieves significantly higher mean image anomaly detection performance with consis- tently high performance on all sub-datasets (see supplemen- tary B for detailed comparison).
```

**context_sentence（完整原文）**

```text
Please note, that a reduc- tion from an error of 2.1% (PaDiM) to 0.9% for Patch- Core−25% means a reduction of the error by 57%.
```

**context_after（完整原文）**

```text
In in- dustrial inspection settings this is a relevant and significant reduction.
```

## 10. `v34:h:diffusion-policy-visuomotor:07`

- **claim_id**：`v34:h:diffusion-policy-visuomotor:07`
- **label**：`unsupported`
- **source_title**：Diffusion Policy: Visuomotor Policy Learning via Action Diffusion
- **evidence_id**：`e_v34_272a2214acb7`
- **section（页码）**：p.13（char 63747–63867）
- **hardcase_type**：`trade_off_or_condition`
- **A 路**：`unsupported`｜证据称成本延迟更高，claim称无额外成本，方向矛盾
- **B 路**：`unsupported`｜证据称成本延迟更高，claim称无额外成本，方向矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据称成本延迟更高，claim称无额外成本，方向矛盾

**claim_text（完整原文）**

```text
Compared with simpler methods like LSTM-GMM, the diffusion policy incurs no extra computational cost or inference latency.
```

**evidence_text（完整原文）**

```text
Second, diffusion policy has higher computational costs and inference latency compared to simpler methods like LSTM-GMM.
```

**context_before（完整原文）**

```text
Diffusion policy can be applied to other paradigms, such as reinforcement learning Wang et al. (2023); Hansen-Estruch et al. (2023), to take advantage of suboptimal and negative data.
```

**context_sentence（完整原文）**

```text
Second, diffusion policy has higher computational costs and inference latency compared to simpler methods like LSTM-GMM.
```

**context_after（完整原文）**

```text
Our action sequence prediction approach partially mitigates this issue, but may not suffice for tasks requiring high rate control.
```

## 11. `v34:h:diffusion-policy-visuomotor:05`

- **claim_id**：`v34:h:diffusion-policy-visuomotor:05`
- **label**：`unsupported`
- **source_title**：Diffusion Policy: Visuomotor Policy Learning via Action Diffusion
- **evidence_id**：`e_v34_6c0aeca0fe73`
- **section（页码）**：p.8（char 37708–37926）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据Block Push为32%，claim作132%，数值矛盾
- **B 路**：`unsupported`｜Block Push提升证据32%，claim作132%，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据Block Push为32%，claim作132%，数值矛盾

**claim_text（完整原文）**

```text
Diffusion Policy copes well with this type of multimodality; it outperforms baselines on both tasks by a large margin: 132% improvement on Block Push's p2 metric and 213% improvement on Kitchen's p4 metric.
```

**evidence_text（完整原文）**

```text
We find that Diffusion Policy copes well with this type of multimodality; it outperforms baselines on both tasks by a large margin: 32% improvement on Block Push’s p2 metric and 213% improvement on Kitchen’s p4 metric.
```

**context_before（完整原文）**

```text
For example, the order of pushing a particular block in the Block Push task or the order of interacting with 7 possible objects in the Kitchen task are arbitrary.
```

**context_sentence（完整原文）**

```text
We find that Diffusion Policy copes well with this type of multimodality; it outperforms baselines on both tasks by a large margin: 32% improvement on Block Push’s p2 metric and 213% improvement on Kitchen’s p4 metric.
```

**context_after（完整原文）**

```text
Diffusion Policy can better leverage position control.
```

## 12. `v34:h:slowfast-video-recognition:05`

- **claim_id**：`v34:h:slowfast-video-recognition:05`
- **label**：`unsupported`
- **source_title**：SlowFast Networks for Video Recognition
- **evidence_id**：`e_v34_4fc2b8934427`
- **section（页码）**：p.4（char 20017–20127）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据79.8%，claim作75.8%，数值矛盾
- **B 路**：`unsupported`｜证据模型精度79.8%，claim作75.8%，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据79.8%，claim作75.8%，数值矛盾

**claim_text（完整原文）**

```text
In particular, the model (75.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%).
```

**evidence_text（完整原文）**

```text
In particular, our model (79.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%).
```

**context_before（完整原文）**

```text
Notably, all our results are substantially better than existing results that are also without ImageNet pre-training.
```

**context_sentence（完整原文）**

```text
In particular, our model (79.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%).
```

**context_after（完整原文）**

```text
We have experimented with ImageNet pretraining for SlowFast networks and found that they perform similar (±0.3%) for both the pre-trained and the train from scratch (random initialization) variants.
```

## 13. `v34:h:roberta-robust-pretraining:04`

- **claim_id**：`v34:h:roberta-robust-pretraining:04`
- **label**：`unsupported`
- **source_title**：RoBERTa: A Robustly Optimized BERT Pretraining Approach
- **evidence_id**：`e_v34_ee8a488474c8`
- **section（页码）**：p.1（char 799–960）
- **hardcase_type**：`alias_swap`
- **A 路**：`unsupported`｜研究为RoBERTa本文，claim安到GPT-3，实体被换
- **B 路**：`unsupported`｜证据为本文复现研究，claim主体换成GPT-3，实体不符
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：研究为RoBERTa本文，claim安到GPT-3，实体被换

**claim_text（完整原文）**

```text
GPT-3 presents a replication study of BERT pretraining that carefully measures the impact of many key hyperparameters and training data size.
```

**evidence_text（完整原文）**

```text
We present a replication study of BERT pretraining (Devlin et al., 2019) that carefully measures the impact of many key hyperparam- eters and training data size.
```

**context_before（完整原文）**

```text
Training is computationally expen- sive, often done on private datasets of different sizes, and, as we will show, hyperparameter choices have significant impact on the final re- sults.
```

**context_sentence（完整原文）**

```text
We present a replication study of BERT pretraining (Devlin et al., 2019) that carefully measures the impact of many key hyperparam- eters and training data size.
```

**context_after（完整原文）**

```text
, 2019) that carefully measures the impact of many key hyperparam- eters and training data size.
```

## 14. `v34:h:roberta-robust-pretraining:05`

- **claim_id**：`v34:h:roberta-robust-pretraining:05`
- **label**：`unsupported`
- **source_title**：RoBERTa: A Robustly Optimized BERT Pretraining Approach
- **evidence_id**：`e_v34_f39d2a06c190`
- **section（页码）**：p.9（char 33621–33753）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据EM提升0.4，claim作1.4，数值矛盾
- **B 路**：`unsupported`｜EM提升证据0.4点，claim作1.4点，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据EM提升0.4，claim作1.4，数值矛盾

**claim_text（完整原文）**

```text
On the SQuAD v2.0 development set, RoBERTa sets a new state-of-the-art, improving over XLNet by 1.4 points (EM) and 0.6 points (F1).
```

**evidence_text（完整原文）**

```text
On the SQuAD v2.0 development set, RoBERTa sets a new state-of-the-art, improving over XLNet by 0.4 points (EM) and 0.6 points (F1).
```

**context_before（完整原文）**

```text
Results We present our results in Table 6. On the SQuAD v1.1 development set, RoBERTa matches the state-of-the-art set by XLNet.
```

**context_sentence（完整原文）**

```text
On the SQuAD v2.0 development set, RoBERTa sets a new state-of-the-art, improving over XLNet by 0.4 points (EM) and 0.6 points (F1).
```

**context_after（完整原文）**

```text
We also submit RoBERTa to the public SQuAD 2.0 leaderboard and evaluate its performance rel- ative to other systems.
```

## 15. `v34:h:chinchilla-compute-optimal-llm:04`

- **claim_id**：`v34:h:chinchilla-compute-optimal-llm:04`
- **label**：`unsupported`
- **source_title**：Training Compute-Optimal Large Language Models
- **evidence_id**：`e_v34_934a516ee048`
- **section（页码）**：p.10（char 31098–31205）
- **hardcase_type**：`number_swap`
- **A 路**：`unsupported`｜证据7.16，claim作8.16，数值且方向矛盾
- **B 路**：`unsupported`｜困惑度证据7.16，claim作8.16，数值矛盾
- **第三路裁决**：无（A/B 一致）
- **最终 unsupported 理由（简短）**：证据7.16，claim作8.16，数值且方向矛盾

**claim_text（完整原文）**

```text
On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity of 8.16 compared to 7.75 for Gopher.
```

**evidence_text（完整原文）**

```text
On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity of 7.16 compared to 7.75 for Gopher.
```

**context_before（完整原文）**

```text
, 2020), as shown in Figure 5. Compared to Jurassic-1 (178B) Lieber et al. (2021), Chinchilla is more performant on all but two subsets– dm_mathematics and ubuntu_irc– see Table A5 for a raw bits-per-byte comparison.
```

**context_sentence（完整原文）**

```text
On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity of 7.16 compared to 7.75 for Gopher.
```

**context_after（完整原文）**

```text
, 2017), Chinchilla achieves a perplexity of 7.16 compared to 7.75 for Gopher.
```
