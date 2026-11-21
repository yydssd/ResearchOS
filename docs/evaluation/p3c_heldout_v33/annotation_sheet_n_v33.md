# P3c Held-out v3.3・N 层标注表（80 条）

标签：`supported` ｜ `partial` ｜ `unsupported`

## v33:h:mae-scalable-vision:13



* source\_title: Masked Autoencoders Are Scalable Vision Learners

**Claim**

> On iNat, MAE shows strong scaling behavior: accuracy improves considerably with bigger models.

**Evidence**

> On iNat, our method shows strong scaling behavior: accuracy improves considerably with bigger models.



* context\_sentence: On iNat, our method shows strong scaling behavior: accuracy improves considerably with bigger models.

* context\_after: Our results sur- pass the previous best results by large margins.

* **label**:“supported”

* **notes**:

## v33:n:controlnet-conditional:03



* source\_title: Adding Conditional Control to Text-to-Image Diffusion Models

**Claim**

> ControlNet robustly handles a variety of conditioning images and produces sharp, clean results.

**Evidence**

> We observe that ControlNet can robustly handle diverse conditioning images and achieves sharp and clean results.



* context\_before: Specifically, we show the results of PITI \[89], Sketch-Guided Diffusion \[88], and Taming Transformers \[19].

* context\_sentence: We observe that ControlNet can robustly handle diverse conditioning images and achieves sharp and clean results.

* context\_after: Discussion Influence of training dataset sizes.

* **label**:"supported"

* **notes**:

## v33:n:pointnet-point-sets:01



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> When 50% of the points are missing, PointNet's accuracy drops by only 2.4% and 3.8% under furthest and random input sampling, respectively.

**Evidence**

> As to missing points, when there are50% points missing, the accuracy only drops by 2.4% and 3.8% w.r.t. furthest and random input sampling.



* context\_before: Results are in Fig 6.

* context\_sentence: As to missing points, when there are50% points missing, the accuracy only drops by 2.4% and 3.8% w.r.t. furthest and random input sampling.

* context\_after: Our net is also robust to outlier Transform accuracy none 87.1 input (3x3) 87.9 feature (64x64) 86.9 feature (64x64) + reg.

* **label**:"supported"

* **notes**:

## v33:h:swin-unetr-brain-tumor:14



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> nnU-Net is one of the top-ranking methods in the validation phase and has demonstrated competitive performance in the testing phase.

**Evidence**

> Our model is one of the top-ranking methods in the validation phase and has demon- strated competitive performance in the testing phase.



* context\_before: In this work, we propose a novel architecture termed Swin UNEt TRansformers (Swin UNETR), which utilizes a U-shaped network with a Swin transformer as the encoder and connects it to a CNN-based decoder at different resolutions via skip connections.

* context\_sentence: Our model is one of the top-ranking methods in the validation phase and has demon- strated competitive performance in the testing phase.

* context\_after: 2 Related work In the previous BraTS challenges, ensembles of U-Net shaped architectures have achieved promising results for multi-modal brain tumor segmentation.

* **label**:"supported"

* **notes**:

## v33:h:swin-unetr-brain-tumor:15



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> Swin UNETR outperforms all competing approaches on every brain tumor segmentation benchmark and for all semantic classes.

**Evidence**

> The proposed Swin UNETR model outperforms all competing approaches across all 5 folds and on average for all semantic classes (e.g. ET, WT, TC).



* context\_before: ET, WT and TC denote Enhancing Tumor, Whole Tumor and Tumor Core respectively.

* context\_sentence: The proposed Swin UNETR model outperforms all competing approaches across all 5 folds and on average for all semantic classes (e.g. ET, WT, TC).

* context\_after: Specifically, Swin UNETR outperforms the closest competing approaches by 0 .7%, 0.6% and 0.4% for ET,WT and TC classes respectively and on average 0.5% across all classes in all folds.

* **label**:"supported"

* **notes**:

## v33:h:gaussian-splatting:04



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> The optimization procedure produces a reasonably compact, unstructured, and precise representation for every real-world scene.

**Evidence**

> The optimization procedure produces a reasonably compact, unstructured, and precise representation of the scene (1-5 million Gaussians for all scenes tested).



* context\_before: The second component of our method is optimization of the properties of the 3D Gaussians – 3D position, opacity𝛼, anisotropic covariance, and spherical har- monic (SH) coefficients – interleaved with adaptive density control steps, where we add and occasionally remove 3D Gaussians during optimization.

* context\_sentence: The optimization procedure produces a reasonably compact, unstructured, and precise representation of the scene (1-5 million Gaussians for all scenes tested).

* context\_after: The third and final element of our method is our real-time rendering solution that uses fast GPU sorting algorithms and is inspired by tile-based rasterization, fol- lowing recent work \[Lassner and Zollhofer 2021].

* **label**:"supported"

* **notes**:

## v33:h:bit-change-detection:14



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> Expressing the bitemporal image as a few tokens and modeling contexts in the compact token-based space-time gives BIT the best change detection accuracy on all three test sets.

**Evidence**

> To achieve this, we express the bitemporal image into a few tokens, and use a transformer encoder to model contexts in the compact token- based space-time.



* context\_before: Here, we propose a bitemporal image transformer (BIT) to efficiently and effectively model contexts within the spatial-temporal domain.

* context\_sentence: To achieve this, we express the bitemporal image into a few tokens, and use a transformer encoder to model contexts in the compact token- based space-time.

* context\_after: The learned context-rich tokens are then feedback to the pixel-space for refining the original features via a transformer decoder.

* **label**:"unsupported"

* **notes**:"'space-time gives BIT the best change detection accuracy on all three test sets.' is not mentioned"

## v33:h:swin-unetr-brain-tumor:17



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> The Swin UNETR segmentation model achieves the best brain tumor segmentation performance, as it was inspired by the success of vision transformers and their variants.

**Evidence**

> Inspired by the success of vision transform- ers and their variants, we propose a novel segmentation model termed Swin UNEt TRansformers (Swin UNETR).



* context\_before: However, due to the limited kernel size of convolution layers in FCNNs, their performance of modeling long-range information is sub-optimal, and this can lead to deficiencies in the seg- mentation of tumors with variable sizes.

* context\_sentence: Inspired by the success of vision transform- ers and their variants, we propose a novel segmentation model termed Swin UNEt TRansformers (Swin UNETR).

* context\_after: Specifically, the task of 3D brain tumor semantic segmentation is reformulated as a sequence to se- quence prediction problem wherein multi-modal input data is projected into a 1D sequence of embedding and used as an input to a hierar- chical Swin transformer as the encoder.

* **label**:"unsupported"

* **notes**:" model achieves the best brain tumor segmentation performance,  not mention"

## v33:n:timesnet-time-series:03



* source\_title: TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

**Claim**

> These results verify that the proposed design bridges 1D time series analysis with 2D computer vision backbones.

**Evidence**

> These results also verify that our design bridges the 1D time series analysis with 2D computer vision backbones.



* context\_before: Considering the efficiency and model performance, we choose the parameter-efficient inception block as our final solution.

* context\_sentence: These results also verify that our design bridges the 1D time series analysis with 2D computer vision backbones.

* context\_after: Table 8: Ablations on the representation leaning in 2D space, where we replace the parameter-efficient inception with other well-acknowledged vision backbones.

* **label**: "supported"

* **notes**:

## v33:h:chartqa-chart-qa:06



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> For example, VisionTaPas achieves 96.54% accuracy in the DVQA test set (14.5% margin over PReFIL).

**Evidence**

> For example, Vi- sionTaPas achieves 94.54% accuracy in the DVQA test set (14.5% margin over PReFIL).



* context\_sentence: For example, Vi- sionTaPas achieves 94.54% accuracy in the DVQA test set (14.5% margin over PReFIL).

* **label**:"unsupported"

* **notes**:"96.54 is wrong"

## v33:n:clip-transferable-vision:12



* source\_title: Learning Transferable Visual Models From Natural Language Supervision

**Claim**

> This model outperforms the best existing model across the evaluation suite by an average of 2.6%.

**Evidence**

> This model outperforms the best existing model across this evaluation suite by an average of 2.6%.



* context\_before: These results qualitatively replicate the findings of Dosovitskiy et al. (2020) which reported that vision transformers are more compute efficient than con- vnets when trained on sufficiently large datasets.

* context\_sentence: This model outperforms the best existing model across this evaluation suite by an average of 2.6%.

* context\_after: As Figure 21 qualitatively shows, CLIP models learn a wider set of tasks than has previously been demonstrated in a sin- gle computer vision model trained end-to-end from random initialization.

* **label**:"supported"

* **notes**:

## v33:n:controlnet-conditional:02



* source\_title: Adding Conditional Control to Text-to-Image Diffusion Models

**Claim**

> Replacing the zero convolutions drops ControlNet performance to roughly the ControlNet-lite level, indicating that the pretrained backbone of the trainable copy is destroyed during finetuning.

**Evidence**

> When zero convolutions are replaced, the performance of ControlNet drops to about the same as ControlNet-lite, indicating that the pretrained backbone of the trainable copy is destroyed during finetuning (Figure 8b).



* context\_before: The lightweight ControlNet-lite (Figure 8c) is not strong enough to interpret the conditioning images and fails in the insufficient and no prompt conditions.

* context\_sentence: When zero convolutions are replaced, the performance of ControlNet drops to about the same as ControlNet-lite, indicating that the pretrained backbone of the trainable copy is destroyed during finetuning (Figure 8b).

* context\_after: 2), the aforementioned ControlNet-lite, and ControlNet.

* **label**:"supported"

* **notes**:

## v33:n:codet5-code-pretrain:02



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> CodeT5 demonstrates good generalization ability rather than simply memorizing and repeating examples it has seen during training.

**Evidence**

> This reveals that CodeT5 has a good generalization ability instead of memorizing and re- peating what it has seen before.



* context\_before: In this case, despite the poor BLEU score, CodeT5 is able to gener- ate a function that reserves the same functionality and even has better readability compared to the ground-truth.

* context\_sentence: This reveals that CodeT5 has a good generalization ability instead of memorizing and re- peating what it has seen before.

* context\_after: On the other hand, it also suggests that BLEU score is not a perfect evaluation metric for code generation tasks, where sometimes a higher score can instead reflect the problematic copy issues of neural models.

* **label**:"supported"

* **notes**:

## v33:n:llava-visual-instruction:02



* source\_title: Visual Instruction Tuning

**Claim**

> Adding a small amount of detailed description and complex reasoning questions improves the model's overall capability by 7 points.

**Evidence**

> Second, adding a small amount of detailed description and complex reasoning questions contributes to a considerable improvement of the model’s overall capability by 7 points.



* context\_before: First, with instruction tuning, the model’s ability of following user instructions improves significantly by over 50 points.

* context\_sentence: Second, adding a small amount of detailed description and complex reasoning questions contributes to a considerable improvement of the model’s overall capability by 7 points.

* context\_after: Furthermore, it also improves the model’s performance on conversational questions, suggesting that improvements in reasoning capabilities complement conversational abilities.

* **label**:"supported"

* **notes**:

## v33:n:codet5-code-pretrain:03



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> The results show that the encoder-decoder CodeT5 framework also adapts well to code understanding tasks.

**Evidence**

> These results demonstrate that with an encode-decoder framework, our CodeT5 can still be adapted well for understanding tasks.



* context\_before: For the clone detection task, our CodeT5 models achieve comparable re- sults to the SOTA GraphCodeBERT and PLBART models.

* context\_sentence: These results demonstrate that with an encode-decoder framework, our CodeT5 can still be adapted well for understanding tasks.

* context\_after: 2 Effects of Bimodal Dual Generation and Multi-task Learning We examine the effects of bimodal dual genera- tion at pre-training and multi-task learning at fine- tuning.

* **label**:"supported"

* **notes**:

## v33:h:gaussian-splatting:05



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> 3D Gaussian Splatting starts by splitting the screen into 16×16 tiles, and then proceeds to cull 3D Gaussians against the view frustum and each tile.

**Evidence**

> Our method starts by splitting the screen into 16×16 tiles, and then proceeds to cull 3D Gaussians against the view frustum and each tile.



* context\_before: 2021].

* context\_sentence: Our method starts by splitting the screen into 16×16 tiles, and then proceeds to cull 3D Gaussians against the view frustum and each tile.

* context\_after: Specifically, we only keep Gaussians with a 99% confi- dence interval intersecting the view frustum.

* **label**:"supported"

* **notes**:

## v33:h:bit-change-detection:15



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> We set the encoder depth to 1 and the decoder depth to 8, and this configuration achieves better precision than deeper decoder configurations.

**Evidence**

> Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efficiency and precision, we set the encoder depth to 1 and the decoder depth to 8.



* context\_before: It may because image features are refined after each layer of the transformer decoder by considering the context- rich tokens.

* context\_sentence: Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efficiency and precision, we set the encoder depth to 1 and the decoder depth to 8.

* context\_after: Image 1 Image 2Attention Maps of Image 1 Attention Maps of Image 2 LEVIR-CD WHU-CD (a) (b) (c) (d) (f) (e) (g) (i) (h) DSIFN-CD Fig. 7.

* **label**:"unsupported"

* **notes**:"this is 'trade-off',not mention get ' better precision than deeper decoder configurations.'"

## v33:n:mae-scalable-vision:09



* source\_title: Masked Autoencoders Are Scalable Vision Learners

**Claim**

> The scalable approach learns high-capacity models that generalize well; for example, a vanilla ViT-Huge model achieves the best accuracy (87.8%) among methods using only ImageNet-1K data.

**Evidence**

> Our scalable approach allows for learning high-capacity models that generalize well: e.g., a vanilla ViT-Huge model achieves the best accuracy (87.8%) among methods that use only ImageNet-1K data.



* context\_before: Second, we find that masking a high proportion of the input image, e.g., 75%, yields a nontrivial and meaningful self-supervisory task.

* context\_sentence: Our scalable approach allows for learning high-capacity models that generalize well: e.g., a vanilla ViT-Huge model achieves the best accuracy (87.8%) among methods that use only ImageNet-1K data.

* context\_after: Transfer per- formance in downstream tasks outperforms supervised pre- training and shows promising scaling behavior.

* **label**: "supported"

* **notes**:

## v33:n:codet5-code-pretrain:04



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> CodeT5-base further achieves consistent improvements over PLBART across various metrics for Java-to-C# and C#-to-Java translation.

**Evidence**

> Our CodeT5-base further achieves consistent improve- ments over PLBART across various metrics for translating from Java to C# and vice versa.



* context\_before: In the code translation task, our CodeT5-small outperforms most of base- lines and obtains comparable results with PLBART, which shows the advantages of encoder-decoder models in the code-to-code generation setting.

* context\_sentence: Our CodeT5-base further achieves consistent improve- ments over PLBART across various metrics for translating from Java to C# and vice versa.

* context\_after: Here we show one CodeT5’s output of translat- ing C# to Java in Figure 3.

* **label**:"supported"

* **notes**:

## v33:h:whisper-asr:06



* source\_title: Robust Speech Recognition via Large-Scale Weak Supervision

**Claim**

> Weakly supervised pre-training provides training data that is just as clean and high quality as gold-standard supervision.

**Evidence**

> However, this comes with the cost of using data that is possibly much noisier and lower quality than gold-standard supervision.



* context\_before: Model Scaling A large amount of the promise in weakly supervised train- ing approaches is their potential to use datasets much larger than those in traditional supervised learning.

* context\_sentence: However, this comes with the cost of using data that is possibly much noisier and lower quality than gold-standard supervision.

* context\_after: A concern with this approach is that although it may look promising to begin with, the performance of models trained on this kind of data may saturate at the inherent quality level of the dataset, which could be far below human level.

* **label**:"unsupported"

* **notes**:”不是一回事"

## v33:n:gaussian-splatting:02



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> The method surpasses the reported metrics of the comparison method at roughly one quarter of its point count, giving an average model size of 3.8 MB versus 9 MB.

**Evidence**

> We surpass their reported metrics using approximately one-fourth of their point count, resulting in an average model size of 3.8 MB, as opposed to their 9 MB.



* context\_before: This usually happens within 2–4 minutes.

* context\_sentence: We surpass their reported metrics using approximately one-fourth of their point count, resulting in an average model size of 3.8 MB, as opposed to their 9 MB.

* context\_after: We note that for this experiment, we only used two degrees of our spherical harmonics, similar to theirs.

* **label**:"supported"

* **notes**:

## v33:h:pointnet-point-sets:07



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> V oxNet’s accuracy dramatically drops when half of the input points are missing, from 86.3% to 46.0% with a 40.3% difference, while our PointNet only has a 5.7% performance drop.

**Evidence**

> V oxNet’s accuracy dramatically drops when half of the input points are missing, from 86.3% to 46.0% with a 40.3% difference, while our PointNet only has a3.7% performance drop.



* context\_before: As shown in Fig 8, we see that our PointNet is much more robust to missing points.

* context\_sentence: V oxNet’s accuracy dramatically drops when half of the input points are missing, from 86.3% to 46.0% with a 40.3% difference, while our PointNet only has a3.7% performance drop.

* context\_after: This can be explained by the theoretical analysis and explanation of our PointNet – it is learning to use a collection ofcritical points to summarize the shape, thus it is very robust to missing data.

* **label**:"unsupported"

* **notes**:"5.7 is wrong"

## v33:n:mae-scalable-vision:10



* source\_title: Masked Autoencoders Are Scalable Vision Learners

**Claim**

> With the larger ViT-L, MAE pre-training outperforms supervised pre-training by 4.0 points (53.3 vs. 49.3).

**Evidence**

> More significantly, with the larger ViT-L, our MAE pre-training outperforms supervised pre-training by 4.0 points (53.3 vs. 49.3).



* context\_before: Compared to supervised pre-training, our MAE performs better under all configurations (Table 4).

* context\_sentence: More significantly, with the larger ViT-L, our MAE pre-training outperforms supervised pre-training by 4.0 points (53.3 vs. 49.3).

* context\_after: The pixel-based MAE is better than or on par with the token-based BEiT, while MAE is much simpler and faster.

* **label**:"supported"

* **notes**:

## v33:n:llava-visual-instruction:01



* source\_title: Visual Instruction Tuning

**Claim**

> LLaVA demonstrates strong multimodal chat abilities, sometimes exhibiting multimodal GPT-4 behaviors on unseen images and instructions, and scores an 85.1% relative score versus GPT-4 on a synthetic multimodal instruction-following dataset.

**Evidence**

> Our experiments show that LLaV A demon- strates impressive multimodal chat abilities, sometimes exhibiting the behaviors of multimodal GPT-4 on unseen images/instructions, and yields a 85.1% rela- tive score compared with GPT-4 on a synthetic multimodal instruction-following dataset.



* context\_before: To facilitate future research on visual instruction following, we construct two evaluation benchmarks with diverse and challenging application-oriented tasks.

* context\_sentence: Our experiments show that LLaV A demon- strates impressive multimodal chat abilities, sometimes exhibiting the behaviors of multimodal GPT-4 on unseen images/instructions, and yields a 85.1% rela- tive score compared with GPT-4 on a synthetic multimodal instruction-following dataset.

* context\_after: When fine-tuned on Science QA, the synergy of LLaV A and GPT-4 achieves a new state-of-the-art accuracy of 92.53%.

* **label**:"supported"

* **notes**:

## v33:n:chartqa-chart-qa:03



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> Although TaPas achieves the best results on FigureQA under the gold-table setup, it performs poorly on DVQA and PlotQA.

**Evidence**

> Finally, while the TaPas model achieves the best results on FigureQA (Gold Table setup), it does not perform very well on DVQA and PlotQA.



* context\_before: In fact, the performance of both models is quite similar on PlotQA V2 test set where the majority of the questions are not visual.

* context\_sentence: Finally, while the TaPas model achieves the best results on FigureQA (Gold Table setup), it does not perform very well on DVQA and PlotQA.

* context\_after: This is likely because most questions in FigureQA are answerable from the data table alone.

* **label**:"supported"

* **notes**:

## v33:h:gaussian-splatting:06



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> We surpass their reported metrics using approximately one-fourth of their point count, resulting in an average model size of 5.8 MB, as opposed to their 9 MB.

**Evidence**

> We surpass their reported metrics using approximately one-fourth of their point count, resulting in an average model size of 3.8 MB, as opposed to their 9 MB.



* context\_before: This usually happens within 2–4 minutes.

* context\_sentence: We surpass their reported metrics using approximately one-fourth of their point count, resulting in an average model size of 3.8 MB, as opposed to their 9 MB.

* context\_after: We note that for this experiment, we only used two degrees of our spherical harmonics, similar to theirs.

* **label**:“"unsupported"”

* **notes**:

## v33:n:gaussian-splatting:03



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> The method tends to preserve visual detail in well-covered regions even from far away, which previous methods do not always do.

**Evidence**

> Our method tends to preserve visual detail of well- covered regions even from far away, which is not always the case for previous methods.



* context\_before: In the supplemental video and web page we provide comparisons of paths from a distance.

* context\_sentence: Our method tends to preserve visual detail of well- covered regions even from far away, which is not always the case for previous methods.

* context\_after: Synthetic Bounded Scenes.

* **label**:"supported"

* **notes**:

## v33:n:mae-scalable-vision:11



* source\_title: Masked Autoencoders Are Scalable Vision Learners

**Claim**

> Table 5 shows that the pre-training significantly improves results over supervised pre-training, for example by 3.7 points for ViT-L.

**Evidence**

> Table 5 shows that our pre- training significantly improves results over supervised pre- training, e.g., by 3.7 points for ViT-L.



* context\_sentence: Table 5 shows that our pre- training significantly improves results over supervised pre- training, e.g., by 3.7 points for ViT-L.

* context\_after: Our pixel-based MAE also outperforms the token-based BEiT.

* **label**:"supported"

* **notes**:

## v33:h:timesnet-time-series:05



* source\_title: TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

**Claim**

> Flowformer still performs best in this task, surpassing extensive advanced MLP-based and Transformer-based models.

**Evidence**

> Our model still performs best in this task, surpassing extensive advanced MLP-based and Transformer-based models.



* context\_before: For the M4 dataset, since the time series are collected from different sources, the temporal variations can be quite diverse, making forecasting much more challenging.

* context\_sentence: Our model still performs best in this task, surpassing extensive advanced MLP-based and Transformer-based models.

* context\_after: 4.3 I MPUTATION Setups Real-world systems always work continuously and are monitored by automatic observation equipment.

* **label**:"supported"

* **notes**:

## v33:h:timesnet-time-series:06



* source\_title: TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

**Claim**

> TimesBlock's adaptive multi-periodicity discovery and inception-block extraction yield state-of-the-art forecasting accuracy that surpasses all Transformer baselines.

**Evidence**

> TimesBlock can discover the multi-periodicity adaptively and extract the complex temporal variations from transformed 2D ten- sors by a parameter-efficient inception block.



* context\_before: Technically, we propose the TimesNet with TimesBlock as a task-general backbone for time series analysis.

* context\_sentence: TimesBlock can discover the multi-periodicity adaptively and extract the complex temporal variations from transformed 2D ten- sors by a parameter-efficient inception block.

* context\_after: Our proposed TimesNet achieves consistent state-of-the-art in five mainstream time series analysis tasks, including short- and long-term forecasting, imputation, classification, and anomaly detection.

* **label**:"unsupported"

* **notes**:"not mention SOTA"

## v33:n:bit-change-detection:09



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> The BIT-based model significantly outperforms the purely convolutional baseline while using only three times lower computational costs and model parameters.

**Evidence**

> Notably, our BIT-based model significantly outperforms the purely convolutional baseline using only 3 times lower computational costs and model parameters.



* context\_before: We incorporate BIT in a deep feature differencing-based CD framework.

* context\_sentence: Notably, our BIT-based model significantly outperforms the purely convolutional baseline using only 3 times lower computational costs and model parameters.

* context\_after: Based on a naive backbone (ResNet18) without sophisticated structures (e.g., FPN, UNet), our model surpasses several state-of-the-art CD methods, including better than four recent attention-based methods in terms of efficiency and accuracy.

* **label**:"supported"

* **notes**:

## v33:h:pointnet-point-sets:08



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> Volumetric representation is free from resolution constraints, data sparsity, and the computation cost of 3D convolution.

**Evidence**

> However, volumetric representation is constrained by its resolution due to data sparsity and computation cost of 3D convolution.



* context\_before: Volumetric CNNs: \[28, 17, 18] are the pioneers applying 3D convolutional neural networks on voxelized shapes.

* context\_sentence: However, volumetric representation is constrained by its resolution due to data sparsity and computation cost of 3D convolution.

* context\_after: FPNN \[13] and V ote3D \[26] proposed special methods to deal with the sparsity problem; however, their operations are still on sparse volumes, it’s challenging for them to process very large point clouds.

* **label**:"unsupported"

* **notes**:"free not constraint"

## v33:n:bit-change-detection:11



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> On the three datasets, the F1-score of BIT exceeds the recent STANet by 2/1.6/4.7 points, respectively.

**Evidence**

> For example, the F1-score of our BIT exceeds the recent STANet by 2/1.6/4.7 points on the three datasets, respectively.



* context\_before: Tab. I reports the overall comparison results on LEVIR-CD, WHU-CD and DSIFN-CD test sets.

* context\_sentence: For example, the F1-score of our BIT exceeds the recent STANet by 2/1.6/4.7 points on the three datasets, respectively.

* context\_after: Please note that our CNN backbone is only the pure ResNet and we do not apply the sophisticated structures such as FPN in \[2] or UNet in \[9, 10, 14, 22], which are powerful for pixel- wise prediction tasks by fusing the low-level features with high spatial accuracy and high-level semantic features.

* **label**:"supported"

* **notes**:

## v33:h:mae-scalable-vision:12



* source\_title: Masked Autoencoders Are Scalable Vision Learners

**Claim**

> MAE outperforms supervised pre-training on every backbone and every transfer metric, including by 2.4 points for ViT-B (50.3 vs. 47.9, APbox).

**Evidence**

> With the smaller ViT-B, our MAE is 2.4 points higher than supervised pre- training (50.3 vs. 47.9, APbox).



* context\_before: We report box AP for object detection and mask AP for instance segmentation.

* context\_sentence: With the smaller ViT-B, our MAE is 2.4 points higher than supervised pre- training (50.3 vs. 47.9, APbox).

* context\_after: More significantly, with the larger ViT-L, our MAE pre-training outperforms supervised pre-training by 4.0 points (53.3 vs. 49.3).

* **label**:"partial"

* **notes**:"not mention pre-training on every backbone and every transfer metric"

## v33:n:whisper-asr:02



* source\_title: Robust Speech Recognition via Large-Scale Weak Supervision

**Claim**

> Whisper remains competitive with state-of-the-art commercial and open-source ASR systems on long-form transcription.

**Evidence**

> Whisper is competitive with state-of-the-art commercial and open-source ASR systems in long-form transcription.



* context\_before: The results are sum- marized in Figure 6, showing the distribution of word error rates from Whisper and the 4 commercial ASR services, TED-LIUM3 Meanwhile Kincaid46 Rev16 Earnings-21 Earnings-22 CORAAL 0 5 10 15 20 25 30 35 40Word Error Rate (%) Whisper Company A Company B Company C Company D NVIDIA STT (CTC large) Figure 6.

* context\_sentence: Whisper is competitive with state-of-the-art commercial and open-source ASR systems in long-form transcription.

* context\_after: The distribution of word error rates from six ASR systems on seven long-form datasets are compared, where the input lengths range from a few minutes to a few hours.

* **label**:"supported"

* **notes**:

## v33:n:clip-transferable-vision:10



* source\_title: Learning Transferable Visual Models From Natural Language Supervision

**Claim**

> The best CLIP model improves ImageNet accuracy from a proof of concept 11.5% to 76.2% and matches the original ResNet-50 despite using none of the 1.28 million crowd-labeled training examples available for this dataset.

**Evidence**

> The best CLIP model improves accuracy on ImageNet from a proof of concept 11.5% to 76.2% and matches the performance of the original ResNet-50 despite using none of the 1.28 million crowd-labeled training examples available for this dataset.



* context\_sentence: The best CLIP model improves accuracy on ImageNet from a proof of concept 11.5% to 76.2% and matches the performance of the original ResNet-50 despite using none of the 1.28 million crowd-labeled training examples available for this dataset.

* context\_after: Additionally, the top-5 accuracy of CLIP models are noticeably higher than their top-1, and this model has a 95% top-5 accuracy, matching Inception-V4 (Szegedy et al., 2016).

* **label**:"supported"

* **notes**:

## v33:h:controlnet-conditional:06



* source\_title: Adding Conditional Control to Text-to-Image Diffusion Models

**Claim**

> Optimizing Stable Diffusion with ControlNet introduces no extra GPU memory or training-time overhead compared with optimizing Stable Diffusion without ControlNet.

**Evidence**

> As tested on a single NVIDIA A100 PCIE 40GB, optimizing Stable Diffusion with Control- Net requires only about 23% more GPU memory and 34% [[PAGE 5]] more time in each training iteration, compared to optimizing Stable Diffusion without ControlNet.



* context\_before: This approach speeds up train- ing and saves GPU memory.

* context\_sentence: As tested on a single NVIDIA A100 PCIE 40GB, optimizing Stable Diffusion with Control- Net requires only about 23% more GPU memory and 34% \[\[PAGE 5]] more time in each training iteration, compared to optimizing Stable Diffusion without ControlNet.

* context\_after: Image diffusion models learn to progressively denoise images and generate samples from the training domain.

* **label**:"partial"

* **notes**:"no number benchmark"

## v33:h:clip-transferable-vision:13



* source\_title: Learning Transferable Visual Models From Natural Language Supervision

**Claim**

> On two of these datasets, Stanford Cars and Food101, zero-shot CLIP outperforms logistic regression on ResNet-50 features by over 30% while on two others, Flowers102 and FGVCAircraft, zero-shot CLIP underperforms by over 10%.

**Evidence**

> On two of these datasets, Stanford Cars and Food101, zero-shot CLIP outperforms logistic regression on ResNet-50 features by over 20% while on two others, Flowers102 and FGVCAircraft, zero-shot CLIP underper- forms by over 10%.



* context\_before: Looking at individual datasets reveals some interesting behavior.

* context\_sentence: On two of these datasets, Stanford Cars and Food101, zero-shot CLIP outperforms logistic regression on ResNet-50 features by over 20% while on two others, Flowers102 and FGVCAircraft, zero-shot CLIP underper- forms by over 10%.

* context\_after: On OxfordPets and Birdsnap, per- formance is much closer.

* **label**:"supported"

* **notes**:

## v33:h:codet5-code-pretrain:06



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> PLBART can support both code understanding and generation tasks and allow for multi-task learning.

**Evidence**

> Our unified model can sup- port both code understanding and generation tasks and allow for multi-task learning.



* context\_before: We propose a novel identifier- aware pre-training objective to better leverage the identifiers and propose a bimodal dual generation task to learn a better NL-PL alignment using code and its comments.

* context\_sentence: Our unified model can sup- port both code understanding and generation tasks and allow for multi-task learning.

* context\_after: Experiments show that CodeT5 significantly outperforms all prior work in most CodeXGLUE tasks.

* **label**:"supported"

* **notes**:

## v33:h:codet5-code-pretrain:07



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> By increasing the model size, our CodeT5-base boosts the overall performance by over 3.2 absolute points over PLBART.

**Evidence**

> By increasing the model size, our CodeT5-base boosts the overall performance by over 1.2 absolute points over PLBART.



* context\_sentence: By increasing the model size, our CodeT5-base boosts the overall performance by over 1.2 absolute points over PLBART.

* **label**:"unsupported"

* **notes**:"3.2->1.2"

## v33:n:clip-transferable-vision:11



* source\_title: Learning Transferable Visual Models From Natural Language Supervision

**Claim**

> Compared with the contextless class-name baseline, prompt engineering and ensembling boost zero-shot classification performance by almost 5 points on average across 36 datasets.

**Evidence**

> Compared to the baseline of using contextless class names, prompt engineering and ensembling boost zero-shot classification performance by almost 5 points on average across 36 datasets.



* context\_sentence: Compared to the baseline of using contextless class names, prompt engineering and ensembling boost zero-shot classification performance by almost 5 points on average across 36 datasets.

* **label**:"supported"

* **notes**:

## v33:h:bit-change-detection:13



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> For example, BIT S4 outperforms the Base S5 by 3.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times smaller numbers of model parameters and 3 times lower computational costs.

**Evidence**

> For exam- ple, BIT S4 outperforms the Base S5 by 1.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times smaller numbers of model parameters and 3 times lower computational costs.



* context\_sentence: For exam- ple, BIT S4 outperforms the Base S5 by 1.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times smaller numbers of model parameters and 3 times lower computational costs.

* context\_after: Moreover, we can observe that compared to Base S4, adding more convolutional layers only introduce trivial improvements (i.e., 0.16/0.75/0.18 points of the F1- score on the three test sets) while the improvements by BIT is much more (i.e., 4∼60 times) than that of the CNN.

* **label**:"unsupported"

* **notes**:"3.7->1.7"

## v33:h:pointnet-point-sets:06



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> VoxNet achieved state-of-the-art performance among methods based on 3D input (volumetric and point cloud).

**Evidence**

> Our model achieved state-of-the-art performance among methods based on 3D input (volumetric and point cloud).



* context\_before: In Table 1, we compare our model with previous works as well as our baseline using MLP on traditional features extracted from point cloud (point density, D2, shape contour etc.).

* context\_sentence: Our model achieved state-of-the-art performance among methods based on 3D input (volumetric and point cloud).

* context\_after: With only fully connected layers and max pooling, our net gains a strong lead in inference speed and can be easily parallelized in CPU as well.

* **label**:"unsupported"

* **notes:"not VoxNet,is PointNet"**

## v33:n:bit-change-detection:10



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> BIT S4 outperforms Base S5 by 1.7/2.4/10.8 points of F1-score on the three test sets, with three times fewer model parameters and three times lower computational costs.

**Evidence**

> For exam- ple, BIT S4 outperforms the Base S5 by 1.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times smaller numbers of model parameters and 3 times lower computational costs.



* context\_sentence: For exam- ple, BIT S4 outperforms the Base S5 by 1.7/2.4/10.8 points of the F1-score on the three test sets while with 3 times smaller numbers of model parameters and 3 times lower computational costs.

* context\_after: Moreover, we can observe that compared to Base S4, adding more convolutional layers only introduce trivial improvements (i.e., 0.16/0.75/0.18 points of the F1- score on the three test sets) while the improvements by BIT is much more (i.e., 4∼60 times) than that of the CNN.

* **label**:"supported"

* **notes**:

## v33:h:swin-unetr-brain-tumor:16



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> Specifically, Swin UNETR outperforms the closest competing approaches by 0.7%, 0.6% and 0.4% for ET, WT and TC classes respectively and on average 1.5% across all classes in all folds.

**Evidence**

> Specifically, Swin UNETR outperforms the closest competing approaches by 0 .7%, 0.6% and 0.4% for ET,WT and TC classes respectively and on average 0.5% across all classes in all folds.



* context\_sentence: Specifically, Swin UNETR outperforms the closest competing approaches by 0 .7%, 0.6% and 0.4% for ET,WT and TC classes respectively and on average 0.5% across all classes in all folds.

* **label**:"unsupported"

* **notes**:"1.5->0.5"

## v33:n:llava-visual-instruction:03



* source\_title: Visual Instruction Tuning

**Claim**

> Thanks to visual instruction tuning, LLaVA performs significantly better than BLIP-2 (+29%) and OpenFlamingo (+48%).

**Evidence**

> Thanks to visual instruction tuning, LLaV A achieves significantly better performance compared with BLIP-2 (+29%) and OpenFlamingo (+48%).



* context\_before: We compare LLaV A, BLIP, and OpenFlamingo in Table 5.

* context\_sentence: Thanks to visual instruction tuning, LLaV A achieves significantly better performance compared with BLIP-2 (+29%) and OpenFlamingo (+48%).

* context\_after: Compared to the text-only GPT-4 that has access to ground-truth labels, LLaV A achieves an impressive 81.7% performance on complex reasoning questions, with an overall score of 67.3%.

* **label**:"supported"

* **notes**:

## v33:n:swin-unetr-brain-tumor:12



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> The models were trained on the BraTS 2021 dataset, with 1251 cases in the training set and 219 cases in the validation set.

**Evidence**

> Our models were trained on BraTS 2021 dataset with 1251 and 219 cases in the training and validation sets, respectively.



* context\_before: The validation dataset, which is designed for intermediate model evaluations, consists of 219 cases.

* context\_sentence: Our models were trained on BraTS 2021 dataset with 1251 and 219 cases in the training and validation sets, respectively.

* context\_after: Semantic segmentation labels corresponding to validation cases are not publicly available, and performance benchmarks were obtained by making submissions to the official server of BraTS 2021 challenge.

* **label**:"supported"

* **notes**:

## v33:n:swin-unetr-brain-tumor:11



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> In the BraTS 2021 validation phase, the NVOptNet submission ranks among the top-ranking methodologies across more than 2000 submissions, and is the first transformer-based model to place competitively in the BraTS challenges.

**Evidence**

> According to the official challenge results5, our bench- marks (Team: NVOptNet) are considered as one of the top-ranking methodolo- gies across more than 2000 submissions during the validation phase, hence being the first transformer-based model to place competitively in BraTS challenges.



* context\_before: The sub-optimal perfor- mance of TransBTS could be attributed to its inefficient architecture in which the ViT is only utilized in the bottleneck as a standalone attention module, and without any connection to the decoder in different resolutions.

* context\_sentence: According to the official challenge results5, our bench- marks (Team: NVOptNet) are considered as one of the top-ranking methodolo- gies across more than 2000 submissions during the validation phase, hence being the first transformer-based model to place competitively in BraTS challenges.

* context\_after: In addition, the segmentation outputs of Swin UNETR for several cases in the validation set are illustrated in Fig. 3.

* **label**:"supported"

* **notes**:

## v33:h:codet5-code-pretrain:08



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> The unified framework of CodeT5 achieves state-of-the-art results on both code understanding and generation tasks through multi-task learning.

**Evidence**

> Our model employs a unified framework to seamlessly support both code un- derstanding and generation tasks and allows for multi-task learning.



* context\_before: We present CodeT5, a unified pre-trained encoder-decoder Trans- former model that better leverages the code se- mantics conveyed from the developer-assigned identifiers.

* context\_sentence: Our model employs a unified framework to seamlessly support both code un- derstanding and generation tasks and allows for multi-task learning.

* context\_after: Besides, we propose a novel identifier-aware pre-training task that en- ables the model to distinguish which code to- kens are identifiers and to recover them when they are masked.

* **label**:"supported"

* **notes**:

## v33:n:timesnet-time-series:02



* source\_title: TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

**Claim**

> TimesNet performs best in anomaly detection, outperforming advanced Transformer-based models FEDformer (2022) and Autoformer (2021).

**Evidence**

> Table 5 demonstrates that TimesNet still achieves the best performance in anomaly detec- tion, outperforming the advanced Transformer-based models FEDformer (2022) and Autoformer (2021).



* context\_before: For a fair comparison, we only change the base models for reconstruction and use the classical reconstruction error as the shared anomaly criterion for all experiments.

* context\_sentence: Table 5 demonstrates that TimesNet still achieves the best performance in anomaly detec- tion, outperforming the advanced Transformer-based models FEDformer (2022) and Autoformer (2021).

* context\_after: The canonical Transformer performs worse in this task (averaged F1-score 76.88%).

* **label**:"supported"

* **notes**:

## v33:h:controlnet-conditional:04



* source\_title: Adding Conditional Control to Text-to-Image Diffusion Models

**Claim**

> The ControlNet structure can be applied to every layer of any pretrained diffusion model architecture.

**Evidence**

> The ControlNet structure is applied to each encoder level of the U-net (Figure 3b).



* context\_before: CLIP text encoder \[66], and diffusion timesteps are encoded with a time encoder using positional encoding.

* context\_sentence: The ControlNet structure is applied to each encoder level of the U-net (Figure 3b).

* context\_after: In particular, we use ControlNet to create a trainable copy of the 12 encoding blocks and 1 middle block of Stable Diffusion.

* **label**:"unsupported"

* **notes**:"is encoder "

## v33:n:controlnet-conditional:01



* source\_title: Adding Conditional Control to Text-to-Image Diffusion Models

**Claim**

> The lightweight ControlNet-lite variant is too weak to interpret conditioning images and fails under insufficient-prompt and no-prompt conditions.

**Evidence**

> The lightweight ControlNet-lite (Figure 8c) is not strong enough to interpret the conditioning images and fails in the insufficient and no prompt conditions.



* context\_before: 14 Table 2: Evaluation of semantic segmentation label recon- struction (ADE20K) with Intersection over Union (IoU↑).

* context\_sentence: The lightweight ControlNet-lite (Figure 8c) is not strong enough to interpret the conditioning images and fails in the insufficient and no prompt conditions.

* context\_after: When zero convolutions are replaced, the performance of ControlNet drops to about the same as ControlNet-lite, indicating that the pretrained backbone of the trainable copy is destroyed during finetuning (Figure 8b).

* **label**:"supported"

* **notes**:

## v33:n:timesnet-time-series:01



* source\_title: TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

**Claim**

> TimesNet reaches the best average accuracy of 73.6%, ahead of the classical Rocket (72.5%) and the deep Flowformer (73.0%).

**Evidence**

> As shown in Figure 5, TimesNet achieves the best perfor- mance with an average accuracy of 73.6%, surpassing the previous state-of-the-art classical method Rocket (72.5%) and deep model Flowformer (73.0%).



* context\_before: See Table 17 in Appendix for full results.

* context\_sentence: As shown in Figure 5, TimesNet achieves the best perfor- mance with an average accuracy of 73.6%, surpassing the previous state-of-the-art classical method Rocket (72.5%) and deep model Flowformer (73.0%).

* context\_after: It is also no- table that the MLP-based model DLinear fails in this classification task (67.5%), which performs well in some time series forecasting datasets.

* **label**:"supported"

* **notes**:

## v33:n:swin-unetr-brain-tumor:10



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> Across all five folds and on average over the ET, WT, and TC semantic classes, the proposed Swin UNETR model outperforms every competing approach.

**Evidence**

> The proposed Swin UNETR model outperforms all competing approaches across all 5 folds and on average for all semantic classes (e.g. ET, WT, TC).



* context\_before: ET, WT and TC denote Enhancing Tumor, Whole Tumor and Tumor Core respectively.

* context\_sentence: The proposed Swin UNETR model outperforms all competing approaches across all 5 folds and on average for all semantic classes (e.g. ET, WT, TC).

* context\_after: Specifically, Swin UNETR outperforms the closest competing approaches by 0 .7%, 0.6% and 0.4% for ET,WT and TC classes respectively and on average 0.5% across all classes in all folds.

* **label**:"supported"

* **notes**:

## v33:h:chartqa-chart-qa:05



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> Currently, PReFIL takes the data table and the visual features of the chart separately and then combines them.

**Evidence**

> Currently, our mod- els take the data table and the visual features of the chart separately and then combine them.



* context\_before: , 2018)) to address the issue.

* context\_sentence: Currently, our mod- els take the data table and the visual features of the chart separately and then combine them.

* context\_after: Such rep- resentation does not fully capture the chart struc- ture.

* **label**:"unsupported"

* **notes**:"is ChartQA not PReFIL"

## v33:h:swin-unetr-brain-tumor:13



* source\_title: Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images

**Claim**

> ResNet-50 participated in the BraTS 2021 segmentation challenge and ranks among the top-performing approaches in the validation phase.

**Evidence**

> We have participated in BraTS 2021 segmentation challenge, and our proposed model ranks among the top-performing approaches in the validation phase.



* context\_before: Specifically, the task of 3D brain tumor semantic segmentation is reformulated as a sequence to se- quence prediction problem wherein multi-modal input data is projected into a 1D sequence of embedding and used as an input to a hierar- chical Swin transformer as the encoder.

* context\_sentence: We have participated in BraTS 2021 segmentation challenge, and our proposed model ranks among the top-performing approaches in the validation phase.

* context\_after: Code: [https://monai.io/research/swin-unetr](https://monai.io/research/swin-unetr) Keywords: Image Segmentation · Vision Transformer · Swin Trans- former · UNETR · Swin UNETR · BRATS · Brain Tumor Segmentation 1 Introduction There are over 120 types of brain tumors that affect the human brain \[28].

* **label**:"supported"

* **notes**:

## v33:h:chartqa-chart-qa:04



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> Bar charts are the most common chart type in every real-world data visualization source.

**Evidence**

> Bar is the most common type of chart across all datasets as they are quite prevalent in real-world sources.



* context\_before: 3 Dataset Analysis Our dataset has three commonly used chart types: bar, line, and pie charts (Table 3).

* context\_sentence: Bar is the most common type of chart across all datasets as they are quite prevalent in real-world sources.

* context\_after: , stacked or grouped bars and multi-line charts).

* **label**:"supported"

* **notes**:

## v33:h:pointnet-point-sets:05



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> PointNet beats the baseline methods in every category of the ShapeNet part segmentation benchmark.

**Evidence**

> We observe a 2.3% mean IoU improvement and our net beats the baseline methods in most categories.



* context\_before: In Table 2, we report per-category and mean IoU(%) scores.

* context\_sentence: We observe a 2.3% mean IoU improvement and our net beats the baseline methods in most categories.

* context\_after: We also perform experiments on simulated Kinect scans to test the robustness of these methods.

* **label**:"partial"

* **notes**:"no detailed benchmark"

## v33:h:controlnet-conditional:05



* source\_title: Adding Conditional Control to Text-to-Image Diffusion Models

**Claim**

> Finally, we conduct ablative studies to investigate the contribution of each component of ControlNet, and compare ControlNets to several strong conditional image generation baselines with user studies.

**Evidence**

> Finally, we conduct ablative studies to investigate the contribution of each component of our model, and compare our models to several strong conditional image generation baselines with user studies.



* context\_before: Additionally, we report that the training of ControlNet is robust and scalable on datasets of different sizes, and that for some tasks like depth-to-image conditioning, training Con- trolNets on a single NVIDIA RTX 3090Ti GPU can achieve results competitive with industrial models trained on large computation clusters.

* context\_sentence: Finally, we conduct ablative studies to investigate the contribution of each component of our model, and compare our models to several strong conditional image generation baselines with user studies.

* context\_after: In summary, (1) we propose ControlNet, a neural network architecture that can add spatially localized input conditions to a pretrained text-to-image diffusion model via efficient finetuning, (2) we present pretrained ControlNets to control Stable Diffusion, conditioned on Canny edges, Hough lines, user scribbles, human key points, segmentation maps, shape normals, depths, and cartoon line drawings, and (3) we val- idate the method with ablative experiments comparing to several alternative architectures, and conduct user studies focused on several previous baselines across different tasks.

* **label**:"supported"

* **notes**:

## v33:h:chartqa-chart-qa:07



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> VisionTaPas's cross-modality encoder yields state-of-the-art chart question answering accuracy on every benchmark.

**Evidence**

> VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders.



* context\_before: TaPas adds positional embeddings to the tokens to encode the tabular structure of the data table.

* context\_sentence: VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders.

* context\_after: The model is pre-trained on multiple multimodal tasks such as language modeling, visual QA, and visual ground- ing.

* **label**:"unsupported"

* **notes**:"no  SOTA"

## v33:n:gaussian-splatting:01



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> The method achieves quality comparable to InstantNGP and Plenoxels after 5-10 minutes of training, and longer training yields SOTA quality that the other fast methods do not reach.

**Evidence**

> We achieve comparable quality to InstantNGP and Plenoxels after 5-10m of training, but additional training time allows us to achieve SOTA quality which is not the case for the other fast methods.



* context\_before: The table shows that our fully converged model achieves qual- ity that is on par and sometimes slightly better than the SOTA Mip-NeRF360 method; note that on the same hardware, their aver- age training time was 48 hours 2, compared to our 35-45min, and their rendering time is 10s/frame.

* context\_sentence: We achieve comparable quality to InstantNGP and Plenoxels after 5-10m of training, but additional training time allows us to achieve SOTA quality which is not the case for the other fast methods.

* context\_after: For Tanks & Temples, we achieve similar quality as the basic InstantNGP at a similar training time (∼7min in our case).

* **label**:"supported"

* **notes**:

## v33:h:whisper-asr:05



* source\_title: Robust Speech Recognition via Large-Scale Weak Supervision

**Claim**

> Models trained at this scale transfer well to every speech recognition dataset zero-shot, with no need for any dataset-specific fine-tuning to achieve high-quality results.

**Evidence**

> We demonstrate models trained at this scale transfer well to existing datasets zero- shot, removing the need for any dataset-specific fine-tuning to achieve high-quality results.



* context\_before: We call our approach Whisper 2.

* context\_sentence: We demonstrate models trained at this scale transfer well to existing datasets zero- shot, removing the need for any dataset-specific fine-tuning to achieve high-quality results.

* context\_after: In addition to scale, our work also focuses on broaden- ing the scope of weakly supervised pre-training beyond English-only speech recognition to be both multilingual and multitask.

* **label**:"supported"

* **notes**:

## v33:n:whisper-asr:03



* source\_title: Robust Speech Recognition via Large-Scale Weak Supervision

**Claim**

> Zero-shot Whisper performance scales reliably across tasks and languages as the model size grows.

**Evidence**

> Zero-shot Whisper performance scales reliably across tasks and languages with increasing model size.



* context\_before: 0WER on 12 datasets (%) English Speech Recognition Average Large V2 38M 73M 244M 768M 1549M1549M Model parameters 0 20 40 60 80 100WER on 67 languages (%) Multilingual Speech Recognition (Fleurs) Average Large V2 38M 73M 244M 768M 1549M1549M Model parameters 0 10 20 30 40 50BLEU on 21 languages X->En Translation (CoVoST2) Average Large V2 38M 73M 244M 768M 1549M1549M Model parameters 30 40 50 60 70 80Accuracy on 102 languages (%) Language Identification (Fleurs) Average Large V2 Figure 8.

* context\_sentence: Zero-shot Whisper performance scales reliably across tasks and languages with increasing model size.

* context\_after: Lightly shaded lines represent individual datasets or languages, showing that performance is more varied than the smooth trends in aggregate performance.

* **label**:"supported"

* **notes**:

## v33:n:pointnet-point-sets:03



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> A small gap remains between the proposed method and the multi-view MVCNN [23], which the authors attribute to the loss of fine geometry details that rendered images can capture.

**Evidence**

> There is still a small gap between our method and multi-view based method (MVCNN [23]), which we think is due to the loss of fine geometry details that can be captured by rendered images.



* context\_before: With only fully connected layers and max pooling, our net gains a strong lead in inference speed and can be easily parallelized in CPU as well.

* context\_sentence: There is still a small gap between our method and multi-view based method (MVCNN \[23]), which we think is due to the loss of fine geometry details that can be captured by rendered images.

* context\_after: 3D Object Part Segmentation Part segmentation is a challenging fine-grained 3D recognition task.

* **label**:"supported"

* **notes**:

## v33:n:codet5-code-pretrain:01



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> All CodeT5 model variants significantly outperform prior work, whether those use an encoder-only framework such as RoBERTa, CodeBERT, and DOBF or an encoder-decoder framework such as PLBART.

**Evidence**

> We observe all our model vari- ants significantly outperform prior work with either an encode-only (RoBERTa, CodeBERT, DOBF) or encoder-decoder framework (PLBART).



* context\_before: We show code summa- rization results of smoothed BLEU-4 on six PL data in Table 2.

* context\_sentence: We observe all our model vari- ants significantly outperform prior work with either an encode-only (RoBERTa, CodeBERT, DOBF) or encoder-decoder framework (PLBART).

* context\_after: More- over, the salient performance gap between these two groups of models confirms that encode-only frameworks are suboptimal for generation tasks.

* **label**:"supported"

* **notes**:

## v33:n:pointnet-point-sets:04



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> On a 1080X GPU running TensorFlow, PointNet processes more than one million points per second, roughly 1K objects per second for point cloud classification or 2 rooms per second for semantic segmentation.

**Evidence**

> Empirically, PointNet is able to process more than one million points per second for point cloud classifica- tion (around 1K objects/second) or semantic segmentation (around 2 rooms/second) with a 1080X GPU on Tensor- Flow, showing great potential for real-time applications.



* context\_before: However, since convolution dominates computing time, multi-view method’s time complexity grows squarely on image resolution and volumetric convolution based method grows cubically with the volume size.

* context\_sentence: Empirically, PointNet is able to process more than one million points per second for point cloud classifica- tion (around 1K objects/second) or semantic segmentation (around 2 rooms/second) with a 1080X GPU on Tensor- Flow, showing great potential for real-time applications.

* context\_after: #params FLOPs/sample PointNet (vanilla) 0.8M 148M PointNet 3.5M 440M Subvolume \[18] 16.6M 3633M MVCNN \[23] 60.0M 62057M Table 6.

* **label**:"supported"

* **notes**:

## v33:n:whisper-asr:04



* source\_title: Robust Speech Recognition via Large-Scale Weak Supervision

**Claim**

> The results indicate that Whisper's English ASR performance, while not perfect, is very close to human-level accuracy.

**Evidence**

> These results indicate that Whisper’s English ASR performance is not perfect but very close to human-level accuracy.



* context\_before: 15% point better than Whis- per’s, and the pure-human performance is only a fraction of a percentage point better than Whisper’s.

* context\_sentence: These results indicate that Whisper’s English ASR performance is not perfect but very close to human-level accuracy.

* context\_after: Model Scaling A large amount of the promise in weakly supervised train- ing approaches is their potential to use datasets much larger than those in traditional supervised learning.

* **label**:"supported"

* **notes**:

## v33:h:llava-visual-instruction:04



* source\_title: Visual Instruction Tuning

**Claim**

> We study LLaVA on the ScienceQA benchmark [ 34], the first large-scale multimodal science question dataset that annotates the answers with detailed lectures and explanations.

**Evidence**

> We study our method on the ScienceQA benchmark [ 34], the first large-scale multimodal science question dataset that annotates the answers with detailed lectures and explanations.



* context\_before: • Science QA.

* context\_sentence: We study our method on the ScienceQA benchmark \[ 34], the first large-scale multimodal science question dataset that annotates the answers with detailed lectures and explanations.

* context\_after: Each question is provided a context in the form of natural language or an image.

* **label**:"supported"

* **notes**:

## v33:n:whisper-asr:01



* source\_title: Robust Speech Recognition via Large-Scale Weak Supervision

**Claim**

> Compared against a human in Figure 2, the best zero-shot Whisper models roughly match human accuracy and robustness.

**Evidence**

> When compared to a human in Figure 2, the best zero-shot Whisper models roughly match their accuracy and robustness.



* context\_before: 7 WER on LibriSpeech test-clean is roughly competitive with the best supervised LibriSpeech model when evaluated on other datasets.

* context\_sentence: When compared to a human in Figure 2, the best zero-shot Whisper models roughly match their accuracy and robustness.

* context\_after: For a detailed breakdown of this large improvement in robustness, Table 2 compares the performance of the best zero-shot Whisper model with a supervised LibriSpeech model that has the closest performance to it on LibriSpeech test-clean.

* **label**:"supported"

* **notes**:

## v33:n:clip-transferable-vision:09



* source\_title: Learning Transferable Visual Models From Natural Language Supervision

**Claim**

> The simple pre-training task of predicting which caption goes with which image is an efficient and scalable way to learn SOTA image representations from scratch on a dataset of 400 million (image, text) pairs collected from the internet.

**Evidence**

> We demonstrate that the simple pre-training task of predicting which caption goes with which im- age is an efficient and scalable way to learn SOTA image representations from scratch on a dataset of 400 million (image, text) pairs collected from the internet.



* context\_before: This restricted form of super- vision limits their generality and usability since additional labeled data is needed to specify any other visual concept.

* context\_sentence: We demonstrate that the simple pre-training task of predicting which caption goes with which im- age is an efficient and scalable way to learn SOTA image representations from scratch on a dataset of 400 million (image, text) pairs collected from the internet.

* context\_after: After pre-training, natural language is used to reference learned visual concepts (or describe new ones) enabling zero-shot transfer of the model to downstream tasks.

* **label**:"supported"

* **notes**:"supported"

## v33:h:gaussian-splatting:07



* source\_title: 3D Gaussian Splatting for Real-Time Radiance Field Rendering

**Claim**

> Recent fast neural rendering methods achieve high visual quality without costly training or rendering and without trading off speed for quality.

**Evidence**

> However, achieving high visual quality still requires neural networks that are costly to train and ren- der, while recent faster methods inevitably trade off speed for quality.



* context\_before: Radiance Field methods have recently revolutionized novel-view synthesis of scenes captured with multiple photos or videos.

* context\_sentence: However, achieving high visual quality still requires neural networks that are costly to train and ren- der, while recent faster methods inevitably trade off speed for quality.

* context\_after: For unbounded and complete scenes (rather than isolated objects) and 1080p resolution rendering, no current method can achieve real-time display rates.

* **label**:"unsupported"

* **notes**:"fast model has trade-off in two"

## v33:h:llava-visual-instruction:06



* source\_title: Visual Instruction Tuning

**Claim**

> The simple linear layer connecting image features into the word embedding space lets the model outperform BLIP-2 and OpenFlamingo on multimodal chat benchmarks.

**Evidence**

> We consider a simple linear layer to connect image features into the word embedding space.



* context\_before: The grid features before and after the last Transformer layer are considered in our experiments.

* context\_sentence: We consider a simple linear layer to connect image features into the word embedding space.

* context\_after: Specifically, we apply a trainable projection matrix W to convert Zv into language embedding tokens Hv, which have the same dimensionality as the word embedding space in the language model: Hv = W· Zv, with Zv = g(Xv) (1) Thus, we have a sequence of visual tokens Hv.

* **label**:"partial"

* **notes**:"the model outperform BLIP-2 and OpenFlamingo on multimodal chat benchmarks . not mention"

## v33:h:bit-change-detection:12



* source\_title: Remote Sensing Image Change Detection with Transformers

**Claim**

> The BIT-based model consistently outperforms all other change detection methods on every remote sensing dataset with a significant margin.

**Evidence**

> The quantitative results show our BIT-based model consistently outperforms the other methods across these datasets with a significant margin.



* context\_before: We implement the above CD networks using their public codes with default hyperparameters.

* context\_sentence: The quantitative results show our BIT-based model consistently outperforms the other methods across these datasets with a significant margin.

* context\_after: For example, the F1-score of our BIT exceeds the recent STANet by 2/1.6/4.7 points on the three datasets, respectively.

* **label**:"supported"

* **notes**:

## v33:h:clip-transferable-vision:14



* source\_title: Learning Transferable Visual Models From Natural Language Supervision

**Claim**

> YFCC100M, at 100 million photos, is a possible alternative dataset for CLIP pre-training.

**Evidence**

> YFCC100M, at 100 million photos, is a possible alternative, but the metadata for each image is sparse and of varying quality.



* context\_before: While MS-COCO and Visual Genome are high quality crowd-labeled datasets, they are small by modern standards with approximately 100,000 training photos each.

* context\_sentence: YFCC100M, at 100 million photos, is a possible alternative, but the metadata for each image is sparse and of varying quality.

* context\_after: Many images use automati- cally generated filenames like 20160716 113957.

* **label**:"unsupported"

* **notes**:"not mention CLIP"

## v33:n:chartqa-chart-qa:01



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> VisionTaPas and VL-T5 achieve near-perfect results when the gold data table is provided, while their performance drops slightly when the table is unavailable.

**Evidence**

> When the gold data table is provided, VisionTaPas and VL-T5 achieve near perfect results, however, the performance slightly decreases when it is not provided (Table 5).



* context\_before: For non-numeric answers, we still need an exact match to consider an answer to be correct.

* context\_sentence: When the gold data table is provided, VisionTaPas and VL-T5 achieve near perfect results, however, the performance slightly decreases when it is not provided (Table 5).

* context\_after: Still, VisionTaPas and VL-T5 achieve state-of-the-art results on DVQA (fully-automated setup) and PlotQA V1 datasets, respectively.

* **label**:"unsupported"

* **notes**:"not the table ,is the gold data"

## v33:h:codet5-code-pretrain:05



* source\_title: CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation

**Claim**

> CodeT5 was pre-trained on CodeSearchNet data covering both unimodal PL-only and bimodal PL-NL data for every programming language.

**Evidence**

> We pre-train CodeT5 on the CodeSearchNet data (Husain et al., 2019) following (Feng et al., 2020) that consists of both unimodal (PL-only) and bimodal (PL-NL) data on six PLs.



* context\_sentence: We pre-train CodeT5 on the CodeSearchNet data (Husain et al., 2019) following (Feng et al., 2020) that consists of both unimodal (PL-only) and bimodal (PL-NL) data on six PLs.

* **label**:"partial"

* **notes**:"on six PLs is leaked"

## v33:n:chartqa-chart-qa:02



* source\_title: ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning

**Claim**

> The newly created ChartQA dataset supports the hypothesis that it introduces more challenging visual and compositional questions and more lexical variations than previous datasets.

**Evidence**

> This supports our hypothesis that our newly created dataset, ChartQA, introduces more challenging vi- sual and compositional questions and more lexical variations which the previous datasets lack.



* context\_before: We also performed an another experiment in which we train the VL-T5 and VisionTaPas on the PlotQA dataset and evaluate directly on the ChartQA dataset without any fine-tuning.

* context\_sentence: This supports our hypothesis that our newly created dataset, ChartQA, introduces more challenging vi- sual and compositional questions and more lexical variations which the previous datasets lack.

* context\_after: 3 Ablation Studies To assess the importance of extensions we made in the VisionTaPas model, we conducted an abla- tion study in which we remove the supervision for ‘difference’ and ‘ratio’ operations from the model.

* **label**:"supported"

* **notes**:

## v33:h:timesnet-time-series:04



* source\_title: TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis

**Claim**

> TimesNet achieves state-of-the-art in every case across all time series analysis tasks.

**Evidence**

> Concretely, TimesNet achieves state-of-the-art in more than 80% of cases in long-term forecasting (Table 13).



* context\_before: Models TimesNet N-HiTS N-BEATS ETSformer LightTS DLinear FEDformer Stationary Autoformer Pyraformer Informer LogTrans Reformer (Ours) (2022) (2019) (2022) (2022) (2023) (2022) (2022a) (2021) (2021a) (2021) (2019) (2020) SMAPE 11.829 11.927 11.851 14.718 13.525 13.639 12.840 12.780 12.909 16.987 14.086 16.018 18.200 MASE 1.585 1.613 1.599 2.408 2.111 2.095 1.701 1.756 1.771 3.265 2.718 3.010 4.223 OW A 0.851 0.861 0.855 1.172 1.051 1.051 0.918 0.930 0.939 1.480 1.230 1.378 1.775 Results TimesNet shows great performance in both long-term and short-term settings (Table 2–3).

* context\_sentence: Concretely, TimesNet achieves state-of-the-art in more than 80% of cases in long-term forecasting (Table 13).

* context\_after: For the M4 dataset, since the time series are collected from different sources, the temporal variations can be quite diverse, making forecasting much more challenging.

* **label**:"unsupport"

* **notes**:"80%  not all"

## v33:h:llava-visual-instruction:05



* source\_title: Visual Instruction Tuning

**Claim**

> Compared to the text-only GPT-4 that has access to ground-truth labels, LLaV A achieves an impressive 85.7% performance on complex reasoning questions, with an overall score of 67.3%.

**Evidence**

> Compared to the text-only GPT-4 that has access to ground-truth labels, LLaV A achieves an impressive 81.7% performance on complex reasoning questions, with an overall score of 67.3%.



* context\_before: Thanks to visual instruction tuning, LLaV A achieves significantly better performance compared with BLIP-2 (+29%) and OpenFlamingo (+48%).

* context\_sentence: Compared to the text-only GPT-4 that has access to ground-truth labels, LLaV A achieves an impressive 81.7% performance on complex reasoning questions, with an overall score of 67.3%.

* context\_after: Limitations.

* **label**:"unsupport"

* **notes**:"5.7-1.7"

## v33:n:pointnet-point-sets:02



* source\_title: PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation

**Claim**

> PointNet obtains a 2.3% mean IoU improvement and outperforms the baseline methods in most categories.

**Evidence**

> We observe a 2.3% mean IoU improvement and our net beats the baseline methods in most categories.



* context\_before: In Table 2, we report per-category and mean IoU(%) scores.

* context\_sentence: We observe a 2.3% mean IoU improvement and our net beats the baseline methods in most categories.

* context\_after: We also perform experiments on simulated Kinect scans to test the robustness of these methods.

* **label**:"supported"

* **notes**: