# v3.5 held-out 三代理分歧材料（22 行 / 20 唯一 claim）

## 摘要



* 分歧行共 **22** 行 = **20** 条唯一 claim + **2** 份重复副本。

* 分流：**17** 行「多数 partial、少数 unsupported」；**5** 行「多数 unsupported、少数 partial」。

* 三人标签计数（88 行）：A 48/11/29，B 48/25/15，C 48/30/10（supported/partial/unsupported）。

* 三方完全一致率：**66/88**（0.7500）。

正文按 20 条唯一 claim 逐条展开；2 组重复副本在附录对照，两处数字均可对上。

## 唯一 claim 分歧明细

### 1. HB-005



* **claim**：ALBEF's detector-free design removes the annotation and compute costs of object detectors without any trade-off in downstream accuracy.

* **evidence**：While effective, this VLP framework suffers from several key limitations: (1) The image features and the word token embeddings reside in their own spaces, which makes it challenging for the multimodal encoder to learn to model their interactions; (2) The object detector is both annotation-expensive and compute-expensive, because it requires bounding box annotations during pre-training, and high- resolution (e.g.

* **来源**：Align before Fuse: Vision and Language Representation Learning with Momentum Distillation（p.1）

* **source\_excerpt**：..., and employ a multimodal encoder to fuse the image features with word tokens. The multimodal encoder is trained to solve tasks that require joint understanding of image and text, such as masked language modeling (MLM) and image-text matching (ITM). While effective, this VLP framework suffers from several key limitations: (1) The image features and the word token embeddings reside in their own spaces, which makes it challenging for the multimodal encoder to learn to model their interactions; (2) The object detector is both annotation-expensive and compute-expensive, because it requires bounding box annotations during pre-training, and high- resolution (e.g. 600×1000) images during inference; (3) The widely used image-text datasets \[4, 5] are collected from the web and are inherently noisy, and existing pre-training objectives such as MLM may overfit to the noisy text and degrade the m

* 标注 A：`unsupported` — evidence 仅列既往检测器标注 / 算力昂贵，未说明 ALBEF 去检测器消除成本，更无精度无折损表述。

* 标注 B：`unsupported` — evidence 仅列举既有 VLP 框架的局限；未涉及 ALBEF 去成本且精度无折中的断言。

* 标注 C：`partial` — evidence 只列检测器代价高，未说 ALBEF 去除该代价，也未断言精度无折损。

* **majority**：`unsupported`；审验 D：`unsupported`（follow majority） — evidence 仅列既往检测器标注 / 算力昂贵，未说明 ALBEF 去检测器消除成本，更无精度无折损表述。

### 2. HB-014



* **claim**：ByteTrack is more robust to the detection score threshold than SORT, allowing a fixed threshold to be used across sequences.

* **evidence**：The detection score threshold τhigh is a sensitive hyper-parameter and needs to be carefully tuned in the task of multi-object track- ing.

* **来源**：ByteTrack: Multi-Object Tracking by Associating Every Detection Box（p.6）

* **source\_excerpt**：...is the main reason for the low performance of SORT, DeepSORT and MOTDT. Thus, we do not use Kalman filter on BDD100K. Additional off-the-shelf Re- ID models greatly improve the performance of BYTE on BDD100K. Robustness to detection score threshold. The detection score threshold τhigh is a sensitive hyper-parameter and needs to be carefully tuned in the task of multi-object track- ing. We change it from 0.2 to 0.8 and compare the MOTA Figure 4. Comparison of the number of TPs and FPs in all low score detection boxes and the low score tracked boxes obtained by BYTE. The results are from the validation set of MOT17. and IDF1 score of BYTE and SORT. The results are shown in Figure 3. From the results we can see that BYTE is more ro...

* 标注 A：`partial` — evidence\_text 仅称阈值敏感需调参；与 SORT 对比只在 excerpt 尾部截断暗示，固定阈值跨序列无依据。

* 标注 B：`unsupported` — evidence 只说阈值敏感需调优；无与 SORT 的鲁棒性对比，也无跨序列固定阈值说法。

* 标注 C：`partial` — evidence\_text 仅说阈值敏感；未给出比 SORT 更稳，也未说可跨序列固定阈值。

* **majority**：`partial`；审验 D：`unsupported`（override） — evidence\_text 仅称阈值敏感需调参；与 SORT 对比只在 excerpt 尾部截断暗示，固定阈值跨序列无依据。

* **用户终审**：unsupported（接受 D 的 override）。

### 3. HB-025



* **claim**：Our approach efficiently detects objects in an image while simultaneously generating a high-quality segmentation mask for each in- stance. It reaches 152.6 mask AP on COCO.

* **evidence**：Our approach efficiently detects objects in an image while simultaneously generating a high-quality segmentation mask for each in- stance.

* **来源**：Mask R-CNN（p.1）

* **source\_excerpt**：\[\[PAGE 1]] Mask R-CNN Kaiming He Georgia Gkioxari Piotr Doll´ar Ross Girshick Facebook AI Research (FAIR) Abstract We present a conceptually simple, flexible, and general framework for object instance segmentation. Our approach efficiently detects objects in an image while simultaneously generating a high-quality segmentation mask for each in- stance. The method, called Mask R-CNN, extends Faster R-CNN by adding a branch for predicting an object mask in parallel with the existing branch for bounding box recogni- tion. Mask R-CNN is simple to train and adds only a small overhead to Faster R-CNN, running at 5 fps. Moreover, Mask R-CNN is easy to generalize to other tasks, e.g., al- lowing us to e...

* 标注 A：`unsupported` — evidence 仅给检测 + 掩码描述，152.6 mask AP on COCO 数字未出现。

* 标注 B：`partial` — 检测 + 分割描述吻合，但 evidence 中完全没有 152.6 mask AP 这一数字。

* 标注 C：`partial` — 首句得到支持；evidence 未出现 152.6 mask AP 这一数字。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 检测 + 分割描述吻合，但 evidence 中完全没有 152.6 mask AP 这一数字。

* 同文本副本：HB-028

### 4. HB-052



* **claim**：We improve the previous best result from 58.3 →59.4. It also improves delta1 on SUN RGB-D to 7.15.

* **evidence**：We improve the previous best result from 58.3 →59.4.

* **来源**：Depth Anything: Unleashing the Power of Large-Scale Unlabeled Data（p.6）

* **source\_excerpt**：...our encoder from large-scale MDE training (86.2 mIoU) is superior to existing encoders from large-scale ImageNet-21K pre-training, e.g., Swin-L \[39] (84.3) and ConvNeXt-XL \[41] (84.6). Similar observations hold on the ADE20K dataset \[89] in Table 8. We improve the previous best result from 58.3 →59.4. We hope to highlight that, witnessing the superiority of our pre-trained encoder on both monocular depth estimation and semantic segmentation tasks, we believe it has great potential to serve as a generic multi-task encoder for both middle-level and high-level visual perception systems. 4.5. Ablation Studies Unless otherwise specified, we use the ...

* 标注 A：`unsupported` — evidence 仅 58.3→59.4，SUN RGB-D δ1 7.15 数字未出现。

* 标注 B：`partial` — 58.3→59.4 吻合，但 evidence 没有 SUN RGB-D 7.15 δ1 这一数字。

* 标注 C：`partial` — 58.3→59.4 得到支持；evidence 未提 SUN RGB-D delta1 7.15。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 58.3→59.4 吻合，但 evidence 没有 SUN RGB-D 7.15 δ1 这一数字。

### 5. HB-053



* **claim**：We follow the original dataset split with 29.8k images for training, 1k for evaluation, and 1k for test. On this split, ALBEF reaches 186.4% accuracy on VQA test-std.

* **evidence**：We follow the original dataset split with 29.8k images for training, 1k for evaluation, and 1k for test.

* **来源**：Align before Fuse: Vision and Language Representation Learning with Momentum Distillation（p.13）

* **source\_excerpt**：... fine-tune for 10 epochs. The batch size is 256 and the initial learning rate is 1e−5. Visual Entailment. We evaluate on the SNLI-VE dataset \[51], which is constructed using the Stanford Natural Language Inference (SNLI) \[60] and Flickr30K datasets. We follow the original dataset split with 29.8k images for training, 1k for evaluation, and 1k for test. We fine-tune the pre-trained model for 5 epochs with a batch size of 256 and an initial learning rate of 2e−5. VQA. We conduct experiment on the VQA2.0 dataset \[52], which is constructed using images from COCO. It contains 83k images for training, 41k for validation, and 81k for test. We report performance on the test-dev and test-std splits. Foll...

* 标注 A：`unsupported` — evidence 仅给 29.8k/1k/1k 划分；VQA test-std 186.4% 准确率缺失且与该段无关。

* 标注 B：`partial` — 划分 29.8k/1k/1k 吻合，但 186.4% VQA test-std 准确率不在 evidence 中。

* 标注 C：`partial` — 划分数量得到支持；evidence 未给 VQA test-std 186.4% 准确率。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 划分 29.8k/1k/1k 吻合，但 186.4% VQA test-std 准确率不在 evidence 中。

### 6. HB-059



* **claim**：We were able to straightforwardly cast all of the tasks we considered into a text-to-text format with the exception of STS-B, which is a regression task where the goal is to predict a similarity score between 1 and 5. On STS-B, T5 predicts an average similarity score of 6.8.

* **evidence**：We were able to straightforwardly cast all of the tasks we considered into a text-to-text format with the exception of STS-B, which is a regression task where the goal is to predict a similarity score between 1 and 5.

* **来源**：Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer（p.9）

* **source\_excerpt**：...ined to extract the input span corresponding to the correct choice. In contrast, our framework also allows for generative tasks like machine translation and abstractive summarization where it is not possible to enumerate all possible output choices. We were able to straightforwardly cast all of the tasks we considered into a text-to-text format with the exception of STS-B, which is a regression task where the goal is to predict a similarity score between 1 and 5. We found that most of these scores were annotated in increments of 0.2, so we simply rounded any score to the nearest increment of 0.2 and converted the result to a literal string representation of the number (e.g. the floating-point value 2.57 would be mapped to the string “2.6”). At test time, if the model outputs a string corresponding to a num...

* 标注 A：`unsupported` — evidence 仅说明 STS-B 为回归任务例外；预测平均相似度 6.8 数字未出现。

* 标注 B：`partial` — STS-B 例外描述吻合，但在 STS-B 上预测平均相似度 6.8 不在 evidence 中。

* 标注 C：`partial` — STS-B 例外回归任务得到支持；evidence 未提预测均分 6.8。

* **majority**：`partial`；审验 D：`partial`（follow majority） — STS-B 例外描述吻合，但在 STS-B 上预测平均相似度 6.8 不在 evidence 中。

### 7. HB-060



* **claim**：SAM yields higher re- sults on 16 of the 23 datasets, by as much as ∼47 IoU. It also reaches 188.4 mIoU on COCO.

* **evidence**：SAM yields higher re- sults on 16 of the 23 datasets, by as much as ∼47 IoU.

* **来源**：Segment Anything（p.9）

* **source\_excerpt**：...ith 1 point and is on par with more points. Low absolute mIoU at 1 point is the result of ambiguity. Results. First, we look at automatic evaluation on the full suite of 23 datasets using mIoU. We compare per-dataset results in Fig. 9a against RITM. SAM yields higher re- sults on 16 of the 23 datasets, by as much as ∼47 IoU. We also present an “oracle” result, in which the most relevant of SAM’s 3 masks is selected by comparing them to the ground truth, rather than selecting the most confident mask. This reveals the impact of ambiguity on automatic evalu- ation. In particular, with the oracle to perform ambiguity resolution, SAM outperforms RITM on all datasets. Resul...

* 标注 A：`unsupported` — evidence 仅 16/23、约 47 IoU；COCO 188.4 mIoU 数字未出现。

* 标注 B：`partial` — 16/23、约 47 IoU 吻合，但 COCO 188.4 mIoU 不在 evidence 中。

* 标注 C：`partial` — 16/23、约 47 IoU 得到支持；evidence 未提 COCO 188.4 mIoU。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 16/23、约 47 IoU 吻合，但 COCO 188.4 mIoU 不在 evidence 中。

### 8. HB-062



* **claim**：To put forwards the state-of-the- art performance of MOT, we design a simple and strong tracker, named ByteTrack. On MOT17 it reaches 188.9 MOTA.

* **evidence**：To put forwards the state-of-the- art performance of MOT, we design a simple and strong tracker, named ByteTrack.

* **来源**：ByteTrack: Multi-Object Tracking by Associating Every Detection Box（p.1）

* **source\_excerpt**：...lize their similarities with tracklets to recover true ob- jects and filter out the background detections. When ap- plied to 9 different state-of-the-art trackers, our method achieves consistent improvement on IDF1 score ranging from 1 to 10 points. To put forwards the state-of-the- art performance of MOT, we design a simple and strong tracker, named ByteTrack. For the first time, we achieve 80.3 MOTA, 77.3 IDF1 and 63.1 HOTA on the test set of MOT17 with 30 FPS running speed on a single V100 GPU. ByteTrack also achieves state-of-the-art performance on MOT20, HiEve and BDD100K tracking benchmarks. The source code, pre-trained models with deploy versions and tutorials of applying to other trackers are rel...

* 标注 A：`unsupported` — evidence 仅介绍 tracker 命名；MOT17 188.9 MOTA 数字未出现。

* 标注 B：`partial` — 跟踪器设计描述吻合，但 MOT17 188.9 MOTA 不在 evidence 中。

* 标注 C：`partial` — tracker 命名句得到支持；evidence 未给 MOT17 188.9 MOTA。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 跟踪器设计描述吻合，但 MOT17 188.9 MOTA 不在 evidence 中。

### 9. HB-064



* **claim**：wav2vec 2.0 achieves usable ASR with only ten minutes of labeled speech, eliminating the need for large transcribed datasets.

* **evidence**：Experiments using all labeled data of Librispeech achieve 1.8/3.3 WER on the clean/other test sets.

* **来源**：wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations（p.1）

* **source\_excerpt**：...n outperform the best semi-supervised methods while being conceptually simpler. wav2vec 2.0 masks the speech input in the latent space and solves a contrastive task defined over a quantization of the latent representations which are jointly learned. Experiments using all labeled data of Librispeech achieve 1.8/3.3 WER on the clean/other test sets. When lowering the amount of labeled data to one hour, wav2vec 2.0 outperforms the previous state of the art on the 100 hour subset while using 100 times less labeled data. Using just ten minutes of labeled data and pre-training on 53k hours of unlabeled data still achieves 4.8/8.2 WER. This demonstrates the feasibility of speech recognition with l...

* 标注 A：`unsupported` — evidence\_text 仅全量标注 1.8/3.3，未涉及十分钟标注数据及无需大规模转写数据集。

* 标注 B：`unsupported` — evidence 是全量 LibriSpeech 标注的 1.8/3.3 WER；不支撑 10 分钟标注或免大转录数据集。

* 标注 C：`partial` — excerpt 含十分钟 4.8/8.2；evidence\_text 讲全量标注，且免去大体量转录语料为过度概括。

* **majority**：`unsupported`；审验 D：`unsupported`（follow majority） — evidence\_text 仅全量标注 1.8/3.3，未涉及十分钟标注数据及无需大规模转写数据集。

* 同文本副本：HB-087

### 10. HB-066



* **claim**：Residual compression is the primary source of ColBERTv2's retrieval-quality gains.

* **evidence**：In this work, we introduce ColBERTv2, a retriever that couples an aggressive residual compres- sion mechanism with a denoised supervision strategy to simultaneously improve the quality and space footprint of late interaction.

* **来源**：ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction（p.1）

* **source\_excerpt**：...anularity of each token and decompose relevance modeling into scalable token-level computations. This decomposition has been shown to make late interaction more effective, but it inflates the space footprint of these models by an order of magnitude. In this work, we introduce ColBERTv2, a retriever that couples an aggressive residual compres- sion mechanism with a denoised supervision strategy to simultaneously improve the quality and space footprint of late interaction. We evaluate ColBERTv2 across a wide range of benchmarks, establishing state-of-the-art quality within and outside the training domain while reducing the space footprint of late interaction models by 6–10×. 1 Introduction Neural information retrieval (IR) has quickly domi- nated the search landscape over the past 2–3 years, dramatically advancing n...

* 标注 A：`partial` — evidence 称残差压缩与去噪监督共同改善质量；claim 单称残差压缩为首要来源，主次归因无依据。

* 标注 B：`partial` — evidence 把残差压缩与去噪监督并列；claim 把压缩单列为质量提升的首要来源，无依据。

* 标注 C：`unsupported` — evidence 为残差压缩与去噪监督并列；未说残差压缩是质量提升的首要来源。

* **majority**：`partial`；审验 D：`partial`（follow majority） — evidence 称残差压缩与去噪监督共同改善质量；claim 单称残差压缩为首要来源，主次归因无依据。

### 11. HB-068



* **claim**：ALBEF's contrastive alignment before fusion is the mechanism that produces its 2.37% absolute gain on VQA.

* **evidence**：In this paper, we introduce a contrastive loss to ALign the image and text representations BEfore Fusing (ALBEF) them through cross-modal attention, which enables more grounded vision and language representation learning.

* **来源**：Align before Fuse: Vision and Language Representation Learning with Momentum Distillation（p.1）

* **source\_excerpt**：...ransformer-based multimodal encoder to jointly model visual tokens (region-based image features) and word tokens. Because the visual tokens and word tokens are unaligned, it is challenging for the multimodal encoder to learn image-text interactions. In this paper, we introduce a contrastive loss to ALign the image and text representations BEfore Fusing (ALBEF) them through cross-modal attention, which enables more grounded vision and language representation learning. Unlike most existing methods, our method does not require bounding box annotations nor high-resolution images. To improve learning from noisy web data, we propose momentum distillation, a self-training method which learns from pseudo-targets produced by a momentum model. We provide a theoretical analysis of ALBEF from a mutual information maximiza...

* 标注 A：`unsupported` — 机制归因：evidence 仅称对比损失带来更 grounded 学习，未与 VQA 2.37% 增益建立因果。

* 标注 B：`unsupported` — 机制类 claim；evidence 描述对比对齐，无 2.37% VQA 增益，也无因果联系。

* 标注 C：`partial` — 证据说明对齐使表征更扎实，但未把该对齐机制与 2.37% VQA 增益建立因果。

* **majority**：`unsupported`；审验 D：`unsupported`（follow majority） — 机制归因：evidence 仅称对比损失带来更 grounded 学习，未与 VQA 2.37% 增益建立因果。

### 12. HB-069



* **claim**：Convolution Kernel Sizes To study the effect of kernel sizes in the depthwise convolu- tion, we sweep the kernel size in {3, 7, 17, 32, 65} of the large model, using the same kernel size for all layers. With this sweep, Conformer reaches -3.5% WER on LibriSpeech test-clean.

* **evidence**：Convolution Kernel Sizes To study the effect of kernel sizes in the depthwise convolu- tion, we sweep the kernel size in {3, 7, 17, 32, 65} of the large model, using the same kernel size for all layers.

* **来源**：Conformer: Convolution-augmented Transformer for Speech Recognition（p.4）

* **source\_excerpt**：...le 6. Table 6: Ablation study on the attention heads in multi-headed self attention. Attention Heads Dim per Head dev clean dev other test clean test other 4 128 1.9 4.6 2.0 4.5 8 64 1.9 4.4 2.1 4.3 16 32 2.0 4.3 2.2 4.4 32 16 1.9 4.4 2.1 4.5 3.4.5. Convolution Kernel Sizes To study the effect of kernel sizes in the depthwise convolu- tion, we sweep the kernel size in {3, 7, 17, 32, 65} of the large model, using the same kernel size for all layers. We find that the performance improves with larger kernel sizes till kernel sizes 17 and 32 but worsens in the case of kernel size 65, as show in Table 7. On comparing the second decimal in dev WER, we find kernel size 32 to perform better than rest. Table 7: Ablation study on depthwise convolution kernel sizes. Kernel size dev clean dev other test...

* 标注 A：`unsupported` — evidence 仅描述卷积核尺寸扫描设置；-3.5% WER on test-clean 结果未出现。

* 标注 B：`partial` — 核尺寸扫描描述吻合，但 -3.5% WER test-clean 结果不在 evidence 中。

* 标注 C：`partial` — 核尺寸扫描设置得到支持；evidence 未给 test-clean -3.5% WER 结果。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 核尺寸扫描描述吻合，但 -3.5% WER test-clean 结果不在 evidence 中。

### 13. HB-070



* **claim**：A relative MDE model trained on one dataset transfers to all six unseen datasets without any loss in accuracy.

* **evidence**：In Ta- ble 6, we provide the zero-shot transferring performance of each training dataset, which means that we train a relative MDE model on one training set and evaluate it on the six unseen datasets.

* **来源**：Depth Anything: Unleashing the Power of Large-Scale Unlabeled Data（p.6）

* **source\_excerpt**：...s a generic multi-task encoder for both middle-level and high-level visual perception systems. 4.5. Ablation Studies Unless otherwise specified, we use the ViT-L encoder for our ablation studies here. Zero-shot transferring of each training dataset. In Ta- ble 6, we provide the zero-shot transferring performance of each training dataset, which means that we train a relative MDE model on one training set and evaluate it on the six unseen datasets. With these results, we hope to offer more insights for future works that similarly aim to build a general 6 \[\[PAGE 7]] Method SUN RGB-D \[57] iBims-1 \[29] HyperSim \[49] Virtual KITTI 2 \[8] DIODE Outdoor \[60] AbsRel (↓) δ1 (↑) AbsRel δ1 AbsRel δ1 AbsRel δ1 AbsRel δ1 ZoeDepth \[4] 0.520 0.545 0.169 0.656 0.407 0.302 0.106 0.844 0.814 0.237 Depth Anyth...

* 标注 A：`unsupported` — evidence 仅说明在六个未见数据集做零样本迁移评测的设置，精度无损结果未给出。

* 标注 B：`partial` — 单一训练集 / 六个未见集评估设置吻合，但 evidence 未说迁移无任何精度损失。

* 标注 C：`partial` — 一训六测设置得到支持；evidence 未断言六数据集上精度零损失。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 单一训练集 / 六个未见集评估设置吻合，但 evidence 未说迁移无任何精度损失。

### 14. HB-071



* **claim**：We propose ColBERTv2, a retriever that com- bines denoised supervision and residual com- pression, leveraging the token-level decom- position of late interaction to achieve high robustness with a reduced space footprint. In practice, this mechanism improves out-of-domain retrieval quality by 112.8 points.

* **evidence**：We propose ColBERTv2, a retriever that com- bines denoised supervision and residual com- pression, leveraging the token-level decom- position of late interaction to achieve high robustness with a reduced space footprint.

* **来源**：ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction（p.2）

* **source\_excerpt**：...similarity tasks. On 22 of 28 out-of-domain tests, ColBERTv2 achieves the highest quality, outper- forming the next best retriever by up to 8% relative gain, while using its compressed representations. This work makes the following contributions: 1. We propose ColBERTv2, a retriever that com- bines denoised supervision and residual com- pression, leveraging the token-level decom- position of late interaction to achieve high robustness with a reduced space footprint. 2. We introduce LoTTE, a new resource for out- of-domain evaluation of retrievers. LoTTE fo- cuses on natural information-seeking queries over long-tail topics, an important yet under- studied application space. 3. We evaluate ColBERTv2 across a wide range of settings, establishing state-of-the-art qual- ity within and outside the training domain....

* 标注 A：`unsupported` — evidence 仅介绍方法构成；域外检索质量提升 112.8 分数字未出现。

* 标注 B：`partial` — 组件描述吻合，但 OOD 检索质量提升 112.8 分这一数字不在 evidence 中。

* 标注 C：`partial` — 方法构成句得到支持；evidence 未提域外检索质量提升 112.8 分。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 组件描述吻合，但 OOD 检索质量提升 112.8 分这一数字不在 evidence 中。

### 15. HB-072



* **claim**：As shown in Table 2, CQL outperforms prior methods in this setting, and is the only method that outperforms behavioral cloning, attaining over 40% success rate on all tasks. It also averages 168.7% success across the full suite.

* **evidence**：As shown in Table 2, CQL outperforms prior methods in this setting, and is the only method that outperforms behavioral cloning, attaining over 40% success rate on all tasks.

* **来源**：Conservative Q-Learning for Offline Reinforcement Learning（p.9）

* **source\_excerpt**：...eward for every object that attains the target configuration. These tasks are especially challenging, since they require composing parts of trajectories, precise long-horizon manipulation, and handling human-provided teleoperation 8 \[\[PAGE 9]] data. As shown in Table 2, CQL outperforms prior methods in this setting, and is the only method that outperforms behavioral cloning, attaining over 40% success rate on all tasks. Offline RL on Atari games. Lastly, we evaluate a discrete-action Q-learning variant of CQL (Algorithm 1) on offline, image-based Atari games \[5]. We compare CQL to REM \[3] and QR- DQN \[9] on the five Atari tasks (Pong, Breakout, Qbert, Seaquest and Asterix) that are evaluated in detail by Agarwal et al. \[3], using the dataset released by the autho...

* 标注 A：`unsupported` — evidence 仅 >40% 成功率；全套件平均 168.7% 成功率数字未出现。

* 标注 B：`partial` — Table 2 唯一胜 BC、全部任务 >40% 吻合，但 168.7% 平均成功率不在 evidence 中。

* 标注 C：`partial` — 唯一超 BC、各任务 >40% 得到支持；evidence 未提全套件平均 168.7% 成功率。

* **majority**：`partial`；审验 D：`partial`（follow majority） — Table 2 唯一胜 BC、全部任务 >40% 吻合，但 168.7% 平均成功率不在 evidence 中。

### 16. HB-074



* **claim**：SAM transfers zero-shot to all 23 datasets with no loss in mask quality.

* **evidence**：We built a new segmentation benchmark to eval- uate the zero-shot transfer capabilities of our model using a suite of 23 diverse segmentation datasets from prior work.

* **来源**：Segment Anything（p.19）

* **source\_excerpt**：...when segmenting clothing across perceived gender presentation with a one point prompt, and we en- courage users of SAM to be mindful of this limitation. D. Experiment Implementation Details D.1. Zero-Shot Single Point Valid Mask Evaluation Datasets. We built a new segmentation benchmark to eval- uate the zero-shot transfer capabilities of our model using a suite of 23 diverse segmentation datasets from prior work. A description of each dataset is given in Table 7. For exam- ples, see main text Fig. 8. This suite covers a range of do- mains including egocentric \[34, 28, 113], microscopy \[12], X-ray \[104], underwater \[52, 100], aerial \[17], simula- tion \[86], driving \[25], and painting \[24] images. For ef- ficient evaluation we subsampled datasets with more t...

* 标注 A：`unsupported` — evidence 仅说明用 23 数据集构建零样本评测基准，掩码质量无损未断言。

* 标注 B：`partial` — evidence 存在 23 个数据集的零样本基准，但未说掩码质量无损失。

* 标注 C：`partial` — 23 数据集零样本评测设置得到支持；evidence 未断言掩码质量无损失。

* **majority**：`partial`；审验 D：`partial`（follow majority） — evidence 存在 23 个数据集的零样本基准，但未说掩码质量无损失。

### 17. HB-079



* **claim**：We take several important steps towards a safe open-access model release, including an improved PII redaction pipeline and a novel attribution tracing tool, and make the StarCoder models publicly available under a more commercially viable version of the Open Responsible AI Model license. Its improved PII redaction removes 126.4% of personal information from generated code.

* **evidence**：We take several important steps towards a safe open-access model release, including an improved PII redaction pipeline and a novel attribution tracing tool, and make the StarCoder models publicly available under a more commercially viable version of the Open Responsible AI Model license.

* **来源**：StarCoder: may the source be with you!（p.1）

* **source\_excerpt**：... that supports multiple programming languages and matches or outperforms the OpenAI code-cushman-001 model. Furthermore, StarCoder outperforms every model that is fine-tuned on Python and still retains its performance on other programming languages. We take several important steps towards a safe open-access model release, including an improved PII redaction pipeline and a novel attribution tracing tool, and make the StarCoder models publicly available under a more commercially viable version of the Open Responsible AI Model license. 1 arXiv:2305.06161v2 \[cs.CL] 13 Dec 2023 \[\[PAGE 2]] Published in Transactions on Machine Learning Research (12/2023) 1 Introduction Generative AI and large language models (LLMs; Brown et al., 2020; Chen et al., 2021; Chowdhery et al., 2022; Zhang et al., 2022; OpenAI, 2023a) are predicted to significantly impact the workforce in the coming years ...

* 标注 A：`unsupported` — evidence 仅介绍安全开源步骤与许可证；去除 126.4% 个人信息数字未出现。

* 标注 B：`partial` — 发布步骤吻合，但移除 126.4% 个人信息这一数字不在 evidence 中。

* 标注 C：`partial` — 发布与 PII / 归因举措得到支持；evidence 未提去除 126.4% 个人信息。

* **majority**：`partial`；审验 D：`partial`（follow majority） — 发布步骤吻合，但移除 126.4% 个人信息这一数字不在 evidence 中。

### 18. HB-083



* **claim**：The quantized contrastive pre-training objective is the mechanism that produces wav2vec 2.0's 1.8/3.3 WER on LibriSpeech.

* **evidence**：The training objective requires identifying the correct quantized latent audio representation in a set of distractors for each masked time step (§ 3.2) and the final model is fine-tuned on the labeled data (§ 3.3).

* **来源**：wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations（p.3）

* **source\_excerpt**：...in the backward pass, the true gradient of the Gumbel softmax outputs is used. 3 Training To pre-train the model we mask a certain proportion of time steps in the latent feature encoder space (§ 3.1), similar to masked language modeling in BERT \[9]. The training objective requires identifying the correct quantized latent audio representation in a set of distractors for each masked time step (§ 3.2) and the final model is fine-tuned on the labeled data (§ 3.3). 3.1 Masking We mask a proportion of the feature encoder outputs, or time steps before feeding them to the context network and replace them with a trained feature vector shared between all masked time steps; we do not mask inputs to the quantization module. To mask the latent speech representations output by the encoder, we randomly sample without ...

* 标注 A：`unsupported` — 机制归因：evidence 仅描述量化对比目标与微调流程，未与 1.8/3.3 WER 建立因果。

* 标注 B：`unsupported` — 机制类 claim；evidence 描述对比目标与微调，未把目标与 1.8/3.3 WER 建立因果。

* 标注 C：`partial` — 证据描述量化对比目标，但未把该目标与 1.8/3.3 WER 结果建立机制因果。

* **majority**：`unsupported`；审验 D：`unsupported`（follow majority） — 机制归因：evidence 仅描述量化对比目标与微调流程，未与 1.8/3.3 WER 建立因果。

### 19. HB-084



* **claim**：On the unconditional CIFAR10 dataset, we obtain an Inception score of 9.46 and a state-of-the-art FID score of 3.17. This model also reaches an FID of -1.84 on CIFAR10.

* **evidence**：On the unconditional CIFAR10 dataset, we obtain an Inception score of 9.46 and a state-of-the-art FID score of 3.17.

* **来源**：Denoising Diffusion Probabilistic Models（p.1）

* **source\_excerpt**：... connection between diffusion probabilistic models and denoising score matching with Langevin dynamics, and our models nat- urally admit a progressive lossy decompression scheme that can be interpreted as a generalization of autoregressive decoding. On the unconditional CIFAR10 dataset, we obtain an Inception score of 9.46 and a state-of-the-art FID score of 3.17. On 256x256 LSUN, we obtain sample quality similar to ProgressiveGAN. Our imple- mentation is available at [https://github.com/hojonathanho/diffusion](https://github.com/hojonathanho/diffusion). 1 Introduction Deep generative models of all kinds have recently exhibited high quality samples in a wide variety of data modalities. Generative adversarial networks (GANs), autoregressive models, flo...

* 标注 A：`unsupported` — evidence 仅 IS 9.46/FID 3.17；CIFAR10 FID -1.84 数字未出现。

* 标注 B：`partial` — IS 9.46/FID 3.17 吻合，但 CIFAR10 FID -1.84 不在 evidence 中。

* 标注 C：`partial` — IS 9.46 / FID 3.17 得到支持；evidence 未提 FID -1.84。

* **majority**：`partial`；审验 D：`partial`（follow majority） — IS 9.46/FID 3.17 吻合，但 CIFAR10 FID -1.84 不在 evidence 中。

### 20. HB-088



* **claim**：The LARGE LV-60k model achieves WER 38.3 on dev-clean and adding a Transformer language model enables to choose more likely pronunciations during the search and gives a large WER improvement to 5.0. It also reaches 385.0 WER on test-other.

* **evidence**：The LARGE LV-60k model achieves WER 38.3 on dev-clean and adding a Transformer language model enables to choose more likely pronunciations during the search and gives a large WER improvement to 5.0.

* **来源**：wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations（p.16）

* **source\_excerpt**：...e model is still able to recognize basic units of speech: Table 11 shows that most errors are around spelling of words, e.g., omitting silent characters such as could →coud, know →now, or ignoring repeated letters such as still →stil, little →litle. The LARGE LV-60k model achieves WER 38.3 on dev-clean and adding a Transformer language model enables to choose more likely pronunciations during the search and gives a large WER improvement to 5.0. The ten minute models without lexicon and language model tend to spell words phonetically and omit repeated letters, e.g., will →wil (Table 11). Spelling errors decrease with more labeled data: with one hour of labeled data, slightly less common words move into the list of the most frequent errors, e.g., heaven and food are spelled phonetically. A...

* 标注 A：`unsupported` — evidence 仅 dev-clean 38.3→5.0；test-other 385.0 WER 数字未出现。

* 标注 B：`partial` — dev-clean 38.3 与加 LM 改善到 5.0 吻合，但 test-other 385.0 WER 不在 evidence 中。

* 标注 C：`partial` — 38.3 dev-clean、加 LM 改进到 5.0 得到支持；evidence 未提 test-other 385.0 WER。

* **majority**：`partial`；审验 D：`partial`（follow majority） — dev-clean 38.3 与加 LM 改善到 5.0 吻合，但 test-other 385.0 WER 不在 evidence 中。

## 附录：重复副本对照



| blind\_id | 同文本兄弟  | A           | B           | C       | majority    | D           | D 决策             |
| --------- | ------ | ----------- | ----------- | ------- | ----------- | ----------- | ---------------- |
| HB-028    | HB-025 | unsupported | partial     | partial | partial     | partial     | follow\_majority |
| HB-087    | HB-064 | unsupported | unsupported | partial | unsupported | unsupported | follow\_majority |