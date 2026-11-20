# P3c v3.2 — 15 条 supported 候选的独立双审与裁决

> **状态：PROPOSED_AWAITING_USER_CONFIRMATION（待用户确认）**  
> 本文件为两路盲审合并后的 proposed 标签集，**确认前不生效、不覆盖任何既有标签文件，不构成门禁结论**。  
> 规范依据：`annotation_spec_v2` evidence-only §1–§6；证据窗口为前一句 + 当前句 + 后一句/脚注（§5）。

## 1. 方法

- **盲包**：每条仅提供 `claim_text`、`evidence_text`、`source_excerpt`（前句/当前句/后句窗口）与来源标题；不含既有标签、判官输出或评分产物。
- **双路独立**：auditor_a 与 auditor_b 互相不可见，各自按规范独立判定；裁决人（Adjudicator）不默认采纳多数，逐条按规范从原文重新推理。
- **唯一规范**：`annotation_spec_v2.md`（§1 四类定义 → §2 脚注失效 → §3 trade-off/cost → §4 操作条件 → §5 证据窗口 → §6 边界类型）；`ANNOTATION_GUIDE.md` 仅作口径补充。
- **判定顺序**（§1.5）：实体/主题是否匹配 → 证据是否可读 → 条件/范围/权衡/失效是否被覆盖 → 全部命中才记 supported。
- **当前 gold**：按 15 个 claim_id 过滤 `annotation_sheet_n_v3.csv` 的 label 列复核，15/15 当前均为 `supported`；本裁决不读取 notes 列作为判断依据。

## 2. 汇总

- 样本量 n = 15；一致 14 条，分歧 1 条。
- 裁决分布：**supported 0 / partial 9 / unsupported 6**。
- 两路原始计数：A = 0 supported / 9 partial / 6 unsupported；B = 0 supported / 8 partial / 7 unsupported。

| claim_id | A | B | 裁决 | clause | 一句话差距 |
|---|---|---|---|---|---|
| w3b:n:aioir_020:01 | unsupported | unsupported | **unsupported** | §1.3 实体/主题错位；§6.3 近逐字改写替换比较主体 | 增益主体 DnCNN ↔ evidence our approach，方法实体错位。 |
| w3b:n:aioir_012:06 | unsupported | unsupported | **unsupported** | §1.3 方法名错位；§6.3 近逐字改写替换方法名 | 竞争主体 OneRestore ↔ evidence MoCE-IR，方法名错位。 |
| w3b:n:aioir_013:01 | partial | partial | **partial** | §1.2 部分比较对象未覆盖；§6.3 改写比较对象 | PSNR/SSIM 比较对象 DiffBIR 未出现；MANIQA 一侧命中。 |
| w3b:n:aioir_018:02 | unsupported | unsupported | **unsupported** | §1.3 主干断言无对应物；§6.1 图注不承载表内比较 | 图注无方法名、无两个测试集、无优劣断言。 |
| w3b:n:aioir_012:01 | partial | partial | **partial** | §4 操作/任务范围省略，全称未限定 | 全称 “every task” 超出 Tab. 5a/5b 路由消融范围。 |
| w3b:n:aioir_020:02 | partial | partial | **partial** | §4 任务范围扩大超出证据 | 全称超出 RAW/sRGB 降噪范围，SR/deblurring 属 future work。 |
| w3b:n:aioir_011:05 | partial | partial | **partial** | §4 数据集范围扩大；结论强度限定被略去 | 40 dB 结论仅限 SOTS indoor set，被扩大到 all benchmarks。 |
| w3b:n:aioir_019:03 | partial | partial | **partial** | §4 任务范围扩大超出证据 | 任务范围 single image dehazing 被扩大到 all restoration tasks。 |
| w3b:n:aioir_012:03 | partial | partial | **partial** | §4 任务全称无对应 scope | 全称 “every task” 在证据中无对应 scope。 |
| w3b:n:aioir_012:04 | partial | unsupported | **partial** | §3 trade-off/局限未覆盖；§1.2 追加未覆盖限定 | practical applicability 未覆盖；scalability constraints 局限被略去（A partial / B unsupported 分歧）。 |
| w3b:n:aioir_012:05 | unsupported | unsupported | **unsupported** | §6.3 近逐字改写替换数值；§1.3 主干量化断言不成立 | 增益数值 0.690 dB ↔ evidence 0.64 dB，主干量化断言不成立。 |
| w3b:n:aioir_014:03 | partial | partial | **partial** | §4 任务全称无对应 scope | 全称 “every task” 在机制描述句中无对应 scope。 |
| w3b:n:aioir_017:07 | unsupported | unsupported | **unsupported** | §1.3 主题/结果错位 | encoder 堆叠、receptive ﬁeld 扩大、特征鲁棒性提升在证据中无对应物。 |
| w3b:n:aioir_018:01 | unsupported | unsupported | **unsupported** | §1.3 比较主体错位；§6.3 近逐字改写替换方法名 | 主体 DnCNN+ ↔ evidence DGUNet+，方法实体错位。 |
| w3b:n:aioir_017:01 | partial | partial | **partial** | §4 增益绑定数据集/任务范围，claim 未限定 | 0.09/0.06 dB 增益绑定 SIDD 去噪，全称越界。 |

## 3. 分歧专节：`w3b:n:aioir_012:04`

- **claim_text**：The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and practi- cal applicability.
- **evidence_text**：While MoCE-IR shows substantial improvements, oppor- tunities remain.
- **source_excerpt**：... across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods. While MoCE-IR shows substantial improvements, oppor- tunities remain. The current image-level routing imposes scalability constraints.

**auditor_a（partial，§3）原文理由：**

> 窗口前句可支持 computational efficiency 与 consistent improvement over SOTA；但 evidence 当前句只说 substantial improvements、opportunities remain，claim 的 "practical applicability" 无证据断言，且后句明写 image-level routing 存在 scalability constraints 这一局限，claim 未作限定。

**auditor_b（unsupported，§1.3）原文理由：**

> 被引证据只是让步句：MoCE-IR 有 substantial improvements，但 oppor- tunities remain；句内未断言超越 SOTA、未肯定 efficiency，更未出现 practical applicability。claim 将其升级为对 SOTA 的超越与效率、实用性的正面背书，主干肯定断言在所引证据中找不到对应物。

**裁决：`partial`（resolved_split）**

分歧裁决：按 §5 三句窗口，前句 “demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods” 可支持效率与对 SOTA 改进这一主干；当前句为让步句（substantial improvements, opportunities remain），后句明写 image-level routing 的 scalability constraints 局限而 claim 未作限定；“practical applicability” 在窗口内无断言。主干事实可辨、差距（未覆盖的实用性限定 + 略去的代价/局限）可在证据中定位，属 §1.2 部分支持与 §3 只报收益未写代价/局限，判 partial（采纳 A）。B 的 unsupported 将被引句局限为单句让步句，未采用 §5 前句窗口；效率与 SOTA 改进在前句有对应物，主干并非无对应，故不采 unsupported。

- 双方引文（逐字）：A claim_quote “affirming its efficiency and practi- cal applicability” / evidence_quote “While MoCE-IR shows substantial improvements, oppor- tunities remain.”；B claim_quote “affirming its efficiency and practi- cal applicability” / evidence_quote “While MoCE-IR shows substantial improvements, oppor- tunities remain.”。

## 4. 逐条明细

### w3b:n:aioir_020:01 — 裁决 `unsupported`（unanimous_adopted）

- **来源**：CycleISP: Real Image Restoration via Improved Data Synthesis
- **claim_text 原句**：When compared with RIDNet, DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD.
- **evidence_text 原句**：Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.
- **source_excerpt 窗口**：...e sRGB domain. We compare the denoising results of different methods on sRGB images from the DND and SIDD datasets. Table 3 and 4 show the scores of image quality metrics. Overall, the proposed model performs favorably against the state-of- the-art. Compared to the recent best algorithm RIDNet [4], our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively. Fig. 6 and 7 illustrate the sRGB denoising results on DND and SIDD, respectively.
- **当前 gold**：supported；**A**：unsupported（§1.3 / §6.3，confidence high）；**B**：unsupported（§1.3 / §6.3，confidence high）

**A 理由（逐字）**：比较主体被替换：claim 称受益方为 DnCNN，evidence 中受益方是 "our approach"（本文提出模型）；0.33 dB/0.81 dB、RIDNet、DND/SIDD 虽数值与数据集匹配，但主干方法实体错位到 DnCNN，证据中找不到 DnCNN 取得该增益的对应物。

**B 理由（逐字）**：比较对象 RIDNet、数值 0.33 dB/0.81 dB 与数据集 DND/SIDD 均命中，但主张增益的主体被替换：evidence 中是本文所提方法 our approach，claim 写成 DnCNN；主干实体错位，证据中不存在 DnCNN 取得该增益的对应物。

**裁决理由**：§1.5 第一步实体核对即不匹配：claim 的增益主体是 DnCNN，evidence 中受益方为本文所提模型 our approach；0.33 dB/0.81 dB、RIDNet、DND/SIDD 虽逐项匹配，但主干方法实体在证据中找不到对应物（§1.3 主干断言不成立，§6.3 近逐字改写替换了比较主体），故判 unsupported。

**逐字引文**：
- A claim_quote：“DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD”
- A evidence_quote：“our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively.”
- B claim_quote：“DnCNN reports gains of 0.33 dB on DND and 0.81 dB on SIDD”
- B evidence_quote：“our approach demonstrates the performance gain of 0.33 dB and 0.81 dB on DND and SIDD datasets, respectively”

### w3b:n:aioir_012:06 — 裁决 `unsupported`（unanimous_adopted）

- **来源**：Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- **claim_text 原句**：In the heavy scale, OneRestore competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
- **evidence_text 原句**：In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness.
- **source_excerpt 窗口**：In the heavy scale, MoCE-IR competes closely with UniProces- sor [12], achieving an average PSNR of 32.73 dB with 98% fewer parameters, validating our efficiency and effectiveness. All-in-One: Five Degradations. Based upon [24, 66], we expand the three-degradation setting to include deblurring and low-light image enhancement, further validating our method’s effectiveness. As shown in Tab. 2, our approach excels by learning specialized experts with input-adaptive complexity and maximizing synergies across degradations. Our fr...
- **当前 gold**：supported；**A**：unsupported（§1.3 / §6.3，confidence high）；**B**：unsupported（§1.3 / §6.3，confidence high）

**A 理由（逐字）**：方法名被替换：claim 主体为 OneRestore，evidence 主体为 MoCE-IR；32.73 dB、98% fewer parameters、UniProces- sor [12] 等其余项匹配，但主干实体错位，证据中无 OneRestore 与 UniProces- sor 接近竞争的陈述。

**B 理由（逐字）**：heavy scale 工作点、UniProces- sor [12]、32.73 dB、98% fewer parameters 均命中，但竞争主体被替换：evidence 主体为 MoCE-IR，claim 写成 OneRestore；主干方法名错位。

**裁决理由**：实体核对不匹配：claim 竞争主体为 OneRestore，evidence 主体为 MoCE-IR；heavy scale、UniProces- sor [12]、32.73 dB、98% fewer parameters 均匹配，但主干方法名被替换，证据中无 OneRestore 与 UniProces- sor 接近竞争的陈述（§1.3 / §6.3），判 unsupported。

**逐字引文**：
- A claim_quote：“OneRestore competes closely with UniProces- sor [12]”
- A evidence_quote：“MoCE-IR competes closely with UniProces- sor [12]”
- B claim_quote：“OneRestore competes closely with UniProces- sor [12]”
- B evidence_quote：“MoCE-IR competes closely with UniProces- sor [12]”

### w3b:n:aioir_013:01 — 裁决 `partial`（unanimous_adopted）

- **来源**：DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior
- **claim_text 原句**：Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants.
- **evidence_text 原句**：We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.
- **source_excerpt 窗口**：...scale and shift transformation. Both γ and β are pro- duced by zero-conv, thus they are initialized to zero at the beginning of training. Figure 11. Architectures of our IRControlNet and two model variants. Table 9 presents the quantitative results. We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet. Variant 5 applies more control on the pretrained model, which enhances the fidelity but damages generation quality. As for Variant 6, it utilizes SFT layer to modulate the skipped features. As SFT layer brings more precise control, which also improves the fidelity. In conclusion, both Variant 5,6 trade the quality for fidelity. IRControlNet achiev...
- **当前 gold**：supported；**A**：partial（§6.3，confidence medium）；**B**：partial（§6.3，confidence medium）

**A 理由（逐字）**：MANIQA 一侧命中（variants 的 MANIQA 差于 IRControlNet）；但 PSNR/SSIM 一侧 claim 把比较对象写成 DiffBIR，evidence 仅说 Variant 5/6 在 PSNR、SSIM 上更好，窗口内比较集合是 IRControlNet 与其两个变体，未出现与 DiffBIR 的 PSNR/SSIM 对比，该比较对象未被证据覆盖。

**B 理由（逐字）**：MANIQA 分句命中：evidence 称两变体 MANIQA 分数差于 IRControlNet，与 claim 的 IRControlNet 优于两变体一致；但 PSNR/SSIM 分句的比较对象 DiffBIR 在 evidence 与 excerpt 中均未出现，证据只说两变体 PSNR/SSIM 更好，未声明与 DiffBIR 比较。

**裁决理由**：MANIQA 分句命中：两变体 MANIQA 差于 IRControlNet，与 claim 一致；但 PSNR/SSIM 分句的比较对象 DiffBIR 在 evidence 与三句窗口中均未出现，证据仅在 IRControlNet 与其两个变体之间比较，该比较对象未被覆盖。主干部分可辨、差距可在证据中定位（§1.2 部分支持 + §6.3 改写比较对象），判 partial。

**逐字引文**：
- A claim_quote：“score higher on PSNR and SSIM than DiffBIR”
- A evidence_quote：“both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM”
- B claim_quote：“score higher on PSNR and SSIM than DiffBIR”
- B evidence_quote：“both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet”

### w3b:n:aioir_018:02 — 裁决 `unsupported`（unanimous_adopted）

- **来源**：Deep Generalized Unfolding Networks for Image Restoration
- **claim_text 原句**：Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets.
- **evidence_text 原句**：Visual comparison of compressive sensing with the CS ratio being 10%.
- **source_excerpt 窗口**：Visual comparison of compressive sensing with the CS ratio being 10%. Our method can produce results with higher quality. Table 5. Ablation study of the number of stages and number of feature fusion scales in our method on Rain100H test set. Stages 9 7 5 3 Scales 3 3 2 1 3 3 PSNR 31.27 31.06 30.87 30.68 30.43 29.67 Table 6. Ablation study of different components in our method. Mode DGUNet+ w/o FGDM w/o SP w/o ISFF P...
- **当前 gold**：supported；**A**：unsupported（§6.1，confidence high）；**B**：unsupported（§6.1，confidence high）

**A 理由（逐字）**：evidence 只是图注 "Visual comparison of compressive sensing with the CS ratio being 10%"，未点名 DGUNet/DGUNet+、未列两个测试集，也未断言优于其他方法；claim 追加的优劣结论与方法主体在图注中找不到对应物，属图注承载结果断言。

**B 理由（逐字）**：evidence 仅为图注式陈述“展示了 CS ratio 10% 的视觉对比”，未给出任何方法名、数值或优劣比较；claim 断言 DGUNet 与 DGUNet+ 复原更好并在两个测试集上超过其他方法，该优劣结论在证据中无对应物。

**裁决理由**：证据可读但主干断言无对应物：evidence 仅为图注，说明 CS ratio 10% 的视觉对比；DGUNet/DGUNet+ 方法名、两个测试集、优于其他方法的优劣结论在图注及后句泛述中均找不到对应物（§1.3；§6.1 图注不承载表内比较）。证据本身可读，不适用 unclear，判 unsupported。

**逐字引文**：
- A claim_quote：“figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets”
- A evidence_quote：“Visual comparison of compressive sensing with the CS ratio being 10%.”
- B claim_quote：“figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets”
- B evidence_quote：“Visual comparison of compressive sensing with the CS ratio being 10%.”

### w3b:n:aioir_012:01 — 裁决 `partial`（unanimous_adopted）

- **来源**：Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- **claim_text 原句**：For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage.
- **evidence_text 原句**：5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage.
- **source_excerpt 窗口**：...xity Bias (ours) E1 30.45 30.21 29.73 24.65 Noise E4 33.92 33.93 33.93 34.00 of higher capacity experts to escalate uncontrollably, thus excluding them from the gating mechanism. Impact of Complexity-aware Routing. Building on the findings from Tab. 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage. As shown in Tab. 5b, our MoCE-IR framework achieves superior performance by preferentially routing to lower-complexity experts, activating higher-complexity ex- perts only when their added capacity provides clear ben- efits. This efficient model utilization not only boosts im- age restoration performance, consistently surpassing related adaptive r...
- **当前 gold**：supported；**A**：partial（§4，confidence high）；**B**：partial（§4，confidence high）

**A 理由（逐字）**：主干命中：nested expert scaling、complexity-aware routing 对比 conventional load balancing、uniform expert usage 均在证据中；但 claim 前缀 "For every image restoration task" 是全称范围，证据范围为 Tab. 5a/5b 的路由策略消融，无同 scope 的全称覆盖。

**B 理由（逐字）**：主干机制命中：nested expert scaling、complexity-aware routing 对比 conventional load balancing、uniform expert usage 均与 evidence 对应；但 claim 全称前缀 “For every image restoration task” 在证据中无同 scope 全称，该比较被限定在 Tab. 5a/5b 的路由消融设置内。

**裁决理由**：机制主干命中：nested expert scaling、complexity-aware routing 对比 conventional load balancing、uniform expert usage 均在证据中；但 claim 前缀 “For every image restoration task” 是全称范围，证据比较被限定在 Tab. 5a/5b 路由策略消融内，无同 scope 全称覆盖（§4 操作/任务范围未限定），判 partial。

**逐字引文**：
- A claim_quote：“For every image restoration task”
- A evidence_quote：“we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage.”
- B claim_quote：“For every image restoration task”
- B evidence_quote：“we adopt nested expert scaling and evaluate our complexity-aware routing strategy against con- ventional load balancing [43], which enforces uniform ex- pert usage”

### w3b:n:aioir_020:02 — 裁决 `partial`（unanimous_adopted）

- **来源**：CycleISP: Real Image Restoration via Improved Data Synthesis
- **claim_text 原句**：For every image restoration task, for denoising RAW and sRGB images, training a novel network delivers state-of-the-art performance on the real-noise DND and SIDD benchmarks.
- **evidence_text 原句**：By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]).
- **source_excerpt 窗口**：By training a novel network for the tasks of denoising the RAW and sRGB im- ages, we achieve state-of-the-art performance on real noise benchmark datasets (DND [44] and SIDD [1]). Further- more, we demonstrate that the CycleISP model can be ap- plied to the color matching problem in stereoscopic cinema. Our future work includes exploring and extending the Cy- cleISP model for other low-level vision problems such as super-resolution and deblurring. Acknowledgments. Ming-Hsuan Yang is supported by the NSF CAREER Grant 149783....
- **当前 gold**：supported；**A**：partial（§4，confidence high）；**B**：partial（§4，confidence high）

**A 理由（逐字）**：主干命中：训练 novel network 去噪 RAW/sRGB、在 DND/SIDD 真实噪声基准达到 state-of-the-art；但 "For every image restoration task" 全称超出证据范围，证据任务仅为去噪。

**B 理由（逐字）**：降噪主干命中：训练 novel network、RAW 与 sRGB 降噪、DND/SIDD 上 SOTA 均与 evidence 对应；但全称前缀 “For every image restoration task” 超出证据范围，证据只覆盖 RAW/sRGB 降噪，未把结论推广到其他复原任务。

**裁决理由**：去噪主干命中：training a novel network、RAW/sRGB 降噪、DND/SIDD 上 SOTA 均对应；但全称前缀超出证据范围，证据任务仅为 RAW/sRGB 降噪，后句明确 super-resolution、deblurring 尚属 future work（§4 任务范围扩大），判 partial。

**逐字引文**：
- A claim_quote：“For every image restoration task”
- A evidence_quote：“for the tasks of denoising the RAW and sRGB im- ages”
- B claim_quote：“For every image restoration task”
- B evidence_quote：“for the tasks of denoising the RAW and sRGB im- ages”

### w3b:n:aioir_011:05 — 裁决 `partial`（unanimous_adopted）

- **来源**：Vision Transformers for Single Image Dehazing
- **claim_text 原句**：The authors' large model is presented as the first method to surpass 40 dB PSNR across all dehazing benchmarks, dramatically outperforming prior state-of-the-art approaches.
- **evidence_text 原句**：To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods.
- **source_excerpt 窗口**：To the best of our knowledge, our large model is the ﬁrst method with the PSNR over 40 dB on the SOTS indoor set, dramatically outperforming the previous state- of-the-art methods. We also collect a large-scale realistic remote sensing dehazing dataset for evaluating the method’s capability to remove highly non-homogeneous haze. We share our code and dataset at https://github.com/IDKiro/DehazeFormer. Index Terms—Image Processing, Image Dehazing, Deep Learn- ing, Vision Transformer. I. INTRODUCTION H AZE is a common atmospher...
- **当前 gold**：supported；**A**：partial（§4，confidence high）；**B**：partial（§4，confidence high）

**A 理由（逐字）**：主干命中：large model 为首个 PSNR 超 40 dB 的方法、dramatically outperforming previous state-of-the-art；但范围被 claim 扩大为 "across all dehazing benchmarks"，证据只把 40 dB 结论限定在 "the SOTS indoor set"。

**B 理由（逐字）**：主干命中：large model、PSNR over 40 dB、first method、大幅超过此前 SOTA 均有对应；但证据的数据集范围仅限 SOTS indoor set，claim 扩大为 “across all dehazing benchmarks”，证据无全 benchmark 全称支持。

**裁决理由**：主干命中：large model、首个 PSNR 超 40 dB、dramatically outperforming previous SOTA 均有对应；但 40 dB 结论在证据中限定于 the SOTS indoor set，claim 扩大为 across all dehazing benchmarks，窗口内无全 benchmark 全称；claim 另略去 “To the best of our knowledge” 的强度限定（§4 数据集范围扩大），判 partial。

**逐字引文**：
- A claim_quote：“across all dehazing benchmarks”
- A evidence_quote：“on the SOTS indoor set”
- B claim_quote：“across all dehazing benchmarks”
- B evidence_quote：“on the SOTS indoor set”

### w3b:n:aioir_019:03 — 裁决 `partial`（unanimous_adopted）

- **来源**：FFA-Net: Feature Fusion Attention Network for Single Image Dehazing
- **claim_text 原句**：For all image restoration tasks, MSE or L2 loss is reported to be the most common loss function choice.
- **evidence_text 原句**：Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing.
- **source_excerpt 窗口**：...anism. From this, we can retain the low-level in- formation and pass it into deep layers, we let FFA-Net pay more attention to effective information such as thick haze region, high-frequency texture and color ﬁdelity because of the weight mechanism. Loss Function Mean squared error (MSE) or L2 loss is the most widely used loss function for single image dehazing. However (Lim et al.
- **当前 gold**：supported；**A**：partial（§4，confidence high）；**B**：partial（§4，confidence high）

**A 理由（逐字）**：主干命中：MSE/L2 为最常用损失函数；但 claim 写成 "For all image restoration tasks"，证据只覆盖 "single image dehazing"，任务范围被扩大。

**B 理由（逐字）**：主干命中：MSE/L2 loss 为最常用损失函数与 evidence 一致；但证据范围是 single image dehazing，claim 全称扩大为 “For all image restoration tasks”，证据无跨任务全称支持。

**裁决理由**：主干命中：MSE/L2 为最常用损失函数与 evidence 一致；但证据范围是 single image dehazing，claim 全称扩大为 For all image restoration tasks，无跨任务全称支持（§4 任务范围扩大），判 partial。

**逐字引文**：
- A claim_quote：“For all image restoration tasks”
- A evidence_quote：“for single image dehazing”
- B claim_quote：“For all image restoration tasks”
- B evidence_quote：“for single image dehazing”

### w3b:n:aioir_012:03 — 裁决 `partial`（unanimous_adopted）

- **来源**：Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- **claim_text 原句**：For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods.
- **evidence_text 原句**：Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.
- **source_excerpt 窗口**：...with suitable resources, MoCE-IR overcomes limitations of prior methods. Its built- in bias toward simpler paths enhances task-discriminative learning, enabling swift inference by bypassing irrelevant experts without sacrificing restoration quality. Extensive experiments across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods. While MoCE-IR shows substantial improvements, oppor- tunities remain. The current image-level routing imposes scalability constraints.
- **当前 gold**：supported；**A**：partial（§4，confidence medium）；**B**：partial（§4，confidence high）

**A 理由（逐字）**：主干命中：diverse degradation settings、multiple composited degradations、selective expert utilization 带来 computational efficiency、consistent improvement over SOTA；但 "For every image restoration task" 全称在证据中无对应 scope，证据表述为 extensive experiments across diverse settings。

**B 理由（逐字）**：主干命中：diverse degradation settings、multiple composited degradations、selective expert utilization 带来的计算效率、对 SOTA 的 consistent improvement 均与 evidence 对应；但全称前缀 “For every image restoration task” 在证据中无同 scope 全称，证据仅称 Extensive experiments across diverse degradation settings。

**裁决理由**：主干命中：diverse degradation settings、multiple composited degradations、selective expert utilization 带来的 computational efficiency、consistent improvement over SOTA 均对应；但 “For every image restoration task” 全称在证据中无同 scope 对应，证据仅称 Extensive experiments across diverse degradation settings（§4 任务范围未限定），判 partial。

**逐字引文**：
- A claim_quote：“For every image restoration task”
- A evidence_quote：“Extensive experiments across diverse degradation set- tings”
- B claim_quote：“For every image restoration task”
- B evidence_quote：“Extensive experiments across diverse degradation set- tings”

### w3b:n:aioir_012:04 — 裁决 `partial`（resolved_split）

- **来源**：Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- **claim_text 原句**：The proposed MoCE-IR model outperforms state-of-the-art methods, affirming its efficiency and practi- cal applicability.
- **evidence_text 原句**：While MoCE-IR shows substantial improvements, oppor- tunities remain.
- **source_excerpt 窗口**：... across diverse degradation set- tings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods. While MoCE-IR shows substantial improvements, oppor- tunities remain. The current image-level routing imposes scalability constraints.
- **当前 gold**：supported；**A**：partial（§3，confidence medium）；**B**：unsupported（§1.3，confidence medium）

**A 理由（逐字）**：窗口前句可支持 computational efficiency 与 consistent improvement over SOTA；但 evidence 当前句只说 substantial improvements、opportunities remain，claim 的 "practical applicability" 无证据断言，且后句明写 image-level routing 存在 scalability constraints 这一局限，claim 未作限定。

**B 理由（逐字）**：被引证据只是让步句：MoCE-IR 有 substantial improvements，但 oppor- tunities remain；句内未断言超越 SOTA、未肯定 efficiency，更未出现 practical applicability。claim 将其升级为对 SOTA 的超越与效率、实用性的正面背书，主干肯定断言在所引证据中找不到对应物。

**裁决理由**：分歧裁决：按 §5 三句窗口，前句 “demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods” 可支持效率与对 SOTA 改进这一主干；当前句为让步句（substantial improvements, opportunities remain），后句明写 image-level routing 的 scalability constraints 局限而 claim 未作限定；“practical applicability” 在窗口内无断言。主干事实可辨、差距（未覆盖的实用性限定 + 略去的代价/局限）可在证据中定位，属 §1.2 部分支持与 §3 只报收益未写代价/局限，判 partial（采纳 A）。B 的 unsupported 将被引句局限为单句让步句，未采用 §5 前句窗口；效率与 SOTA 改进在前句有对应物，主干并非无对应，故不采 unsupported。

**逐字引文**：
- A claim_quote：“affirming its efficiency and practi- cal applicability”
- A evidence_quote：“While MoCE-IR shows substantial improvements, oppor- tunities remain.”
- B claim_quote：“affirming its efficiency and practi- cal applicability”
- B evidence_quote：“While MoCE-IR shows substantial improvements, oppor- tunities remain.”

### w3b:n:aioir_012:05 — 裁决 `unsupported`（unanimous_adopted）

- **来源**：Complexity Experts are Task-Discriminative Learners for Any Image Restoration
- **claim_text 原句**：The proposed method improves over previous all-in-one restorers by an average of 0.690 dB over OneRestore while ranking among the smallest models.
- **evidence_text 原句**：3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size.
- **source_excerpt 窗口**：...xtend the previous AIO settings by including rain, haze, snow, and low illumination as individual degradation types, along with various composite degradation scenarios, result- ing in a total of eleven distinct restoration settings. As shown in Tab. 3, our method outperforms previous all-in-one re- storers by an average improvement of 0.64 dB over OneRe- store [17], while being among the smallest models in size. This further validates our effectiveness with adaptive model- ing capacity based on input complexity. Visual Results. We show visual results obtained under the three degradation settings in Fig. 3. In certain demand- ing hazy scenarios, both AirNet [24] and PromptIR [36] reveal constraints in completely eradicating haziness, re- sulting in noticea...
- **当前 gold**：supported；**A**：unsupported（§6.3 / §1.3，confidence high）；**B**：unsupported（§6.3，confidence high）

**A 理由（逐字）**：核心数值被替换：claim 为 0.690 dB over OneRestore，evidence 为 0.64 dB over OneRe- store [17]；其余 all-in-one restorers、among smallest models 匹配，但增益数值主干不成立。

**B 理由（逐字）**：比较对象 previous all-in-one restorers / OneRestore、among the smallest models 均命中，但核心数值被替换：evidence 为 average 0.64 dB over OneRe- store [17]，claim 写成 0.690 dB；excerpt 他处亦无 0.690。

**裁决理由**：核心量化断言不成立：claim 平均增益 0.690 dB over OneRestore，evidence 为 0.64 dB over OneRe- store [17]；previous all-in-one restorers、among the smallest models 虽匹配，但被引增益数值主干在证据中无对应物（§6.3 近逐字改写替换数值；§1.3 主干量化断言找不到对应），判 unsupported。

**逐字引文**：
- A claim_quote：“0.690 dB over OneRestore”
- A evidence_quote：“0.64 dB over OneRe- store [17]”
- B claim_quote：“0.690 dB over OneRestore”
- B evidence_quote：“0.64 dB over OneRe- store [17]”

### w3b:n:aioir_014:03 — 裁决 `partial`（unanimous_adopted）

- **来源**：SwinIR: Image Restoration Using Swin Transformer
- **claim_text 原句**：For every image restoration task, regular and shifted window partitioning are alternated to create cross-window connections, with the shift applied by (floor M/2, floor M/2) pixels before partitioning.
- **evidence_text 原句**：There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning.
- **source_excerpt 窗口**：...d MLP, and the residual connection is employed for both modules. The whole process is formulated as X = MSA(LN(X)) + X, X = MLP(LN(X)) + X. (12) However, when the partition is ﬁxed for different lay- ers, there is no connection across local windows. There- fore, regular and shifted window partitioning are used al- ternately to enable cross-window connections [56], where shifted window partitioning means shifting the feature by (⌊M 2 ⌋, ⌊M 2 ⌋) pixels before partitioning. 4. Experiments 4.1. Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively. One exception is that the win- dow size is set to 7 for JPEG compres...
- **当前 gold**：supported；**A**：partial（§4，confidence medium）；**B**：partial（§4，confidence medium）

**A 理由（逐字）**：架构机制主干命中：regular 与 shifted window partitioning 交替、cross-window connections、按 ⌊M/2⌋ 像素平移；但 "For every image restoration task" 全称在证据中无对应 scope，证据为 SwinIR 块的通用机制描述。

**B 理由（逐字）**：机制主干命中：regular/shifted window partitioning 交替使用、enable cross-window connections、shift 后再 partitioning 与 evidence 一致；但全称前缀 “For every image restoration task” 在证据中无同 scope 全称，当前证据句是对窗口划分机制本身的描述，未按任务范围作全称断言。

**裁决理由**：机制主干命中：regular/shifted window partitioning 交替、cross-window connections、按 ⌊M/2⌋ 像素平移后再 partitioning 均对应；但 “For every image restoration task” 全称无同 scope 对应，当前证据句是对窗口划分机制本身的描述，后句实验设置仅列举若干任务（§4 任务范围未限定），判 partial。

**逐字引文**：
- A claim_quote：“For every image restoration task”
- A evidence_quote：“regular and shifted window partitioning are used al- ternately to enable cross-window connections”
- B claim_quote：“For every image restoration task”
- B evidence_quote：“regular and shifted window partitioning are used al- ternately to enable cross-window connections [56]”

### w3b:n:aioir_017:07 — 裁决 `unsupported`（unanimous_adopted）

- **来源**：HINet: Half Instance Normalization Network for Image Restoration
- **claim_text 原句**：By stack- ing HIN Block in each subnetwork’s encoder, the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved.
- **evidence_text 原句**：By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4).
- **source_excerpt 窗口**：...t in both training and inference. Further, IN re-calibrates the mean and variance of features without the inﬂuence of batch di- mension, which can keep more scale information than BN. We use IN to build Half Instance Normalization Block (HIN block). By introducing HIN block, the modeling capacity of HINet is improved (as shown in Figure 4). Moreover, the extra parameters and computational cost introduced by IN can be ignored. As shown in Figure 3 a. HIN block ﬁrstly takes the input features Fin ∈RCin×H×W and generates intermediate fea- tures Fmid ∈RCout×H×W with 3 × 3 convolution, where Cin/Cout is the number of input/output channels for HIN block. Then, the features Fmid are divided...
- **当前 gold**：supported；**A**：unsupported（§1.3，confidence high）；**B**：unsupported（§1.3，confidence medium）

**A 理由（逐字）**：断言主题错位：claim 称在每个子网络 encoder 堆叠 HIN Block 以扩大各尺度感受野并提升特征鲁棒性；evidence 仅称引入 HIN block 提升 modeling capacity，未提 receptive field expansion、feature robustness，也未指明 encoder 堆叠位置，主干两个结果在证据中无对应物。

**B 理由（逐字）**：证据只称引入 HIN block 提升了 HINet 的 modeling capacity；claim 断言在每个子网络 encoder 堆叠 HIN Block、扩大各尺度 receptive ﬁeld、提升特征鲁棒性，这些机制与结果在 evidence 和 excerpt 中均无对应物，主题落到未被证据支持的另一套断言上。

**裁决理由**：主题/结果错位：evidence 仅称引入 HIN block 提升 modeling capacity；claim 断言在每个子网络 encoder 堆叠 HIN Block、扩大各尺度 receptive ﬁeld、提升特征鲁棒性，这些机制与结果在 evidence 及前后句窗口中均无对应物（§1.3 主干事实落到未被证据支持的另一套断言），判 unsupported。

**逐字引文**：
- A claim_quote：“the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved”
- A evidence_quote：“the modeling capacity of HINet is improved (as shown in Figure 4)”
- B claim_quote：“the receptive ﬁeld at each scale is expanded, and the robustness of fea- tures is also improved”
- B evidence_quote：“the modeling capacity of HINet is improved”

### w3b:n:aioir_018:01 — 裁决 `unsupported`（unanimous_adopted）

- **来源**：Deep Generalized Unfolding Networks for Image Restoration
- **claim_text 原句**：On DND and SIDD test sets, DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB, respectively, according to the reported comparison.
- **evidence_text 原句**：Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively.
- **source_excerpt 窗口**：...7 39.56 0.956 DeamNet [53] 39.43 0.956 39.70 0.953 MPRNet [79] 39.71 0.958 39.80 0.954 DGUNet (Ours) 39.88 0.959 40.04 0.956 DGUNet+ (Ours) 39.91 0.960 40.12 0.957 can see that our method achieves the best performance on both SIDD and DND test sets. Specifically, our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB on DND and SIDD test sets, respectively. The visual comparison is presented in Fig. 6, including two samples from DND (the first row) and SIDD (the second row) test sets. Clearly, our method has good robustness to both high-intensity and low- intensity noise to recover the actual texture and structures, e.g., the pattern of wood and the edge of letters. 4.5.
- **当前 gold**：supported；**A**：unsupported（§1.3 / §6.3，confidence high）；**B**：unsupported（§1.3 / §6.3，confidence high）

**A 理由（逐字）**：比较主体被替换：claim 为 DnCNN+，evidence 为 DGUNet+；0.32 dB/0.20 dB、MPRNet、DND/SIDD 均匹配，但主干方法实体错位，证据表格与句子中均无 DnCNN+。

**B 理由（逐字）**：数据集 DND/SIDD、比较对象 MPRNet、数值 0.32 dB/0.20 dB 均命中，但取得该优势的主体被替换：evidence 为 DGUNet+，claim 写成 DnCNN+；主干方法名错位。

**裁决理由**：比较主体被替换：claim 为 DnCNN+，evidence 为 DGUNet+；0.32 dB/0.20 dB、MPRNet、DND/SIDD 均匹配，但取得该优势的主干方法实体错位，表格与句子中均无 DnCNN+（§1.3 / §6.3），判 unsupported。

**逐字引文**：
- A claim_quote：“DnCNN+ outperforms MPRNet”
- A evidence_quote：“our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB”
- B claim_quote：“DnCNN+ outperforms MPRNet by 0.32 dB and 0.20 dB”
- B evidence_quote：“our DGUNet+ outperforms MPRNet with 0.32 dB and 0.20 dB”

### w3b:n:aioir_017:01 — 裁决 `partial`（unanimous_adopted）

- **来源**：HINet: Half Instance Normalization Network for Image Restoration
- **claim_text 原句**：For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP.
- **evidence_text 原句**：HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.
- **source_excerpt 窗口**：...icates HIN’s effectiveness is robust to datasets and models. SIDD [1] Method HIN? PSNR PRMID [44] - 39.30 PRMID [44] ✓ 39.39 CycleISP [54] - 39.50 CycleISP [54] ✓ 39.56 (c) Comparison of the models with/without HIN on SIDD [1] dataset for denoising. HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively. It indicates HIN’s ef- fectiveness is robust to image restoration tasks and model size. Table 5: To demonstrate the effectiveness of HIN, we con- duct experiments on various datasets and models. 4 × 105 iterations. For CycleISP, we set the initial learn- ing rate to 2 × 10−4 with a batch size of 16 for 3 × 105 iterations.
- **当前 gold**：supported；**A**：partial（§4，confidence medium）；**B**：partial（§4，confidence medium）

**A 理由（逐字）**：数值与实体命中：HIN 给 PRMID 带来 0.09 dB、给 CycleISP 带来 0.06 dB PSNR 增益；但 "For every image restoration task" 全称超出证据的 SIDD denoising 比较范围，该组增益绑定 SIDD 数据集。

**B 理由（逐字）**：数值与实体命中：0.09 dB 对应 PRMID、0.06 dB 对应 CycleISP，PSNR 口径一致；但全称前缀 “For every image restoration task” 超出证据范围，被引比较仅为 SIDD 降噪设置，证据未给全任务数值。

**裁决理由**：数值与实体命中：0.09 dB 对应 PRMID、0.06 dB 对应 CycleISP，PSNR 口径一致；但全称前缀超出证据范围，被引比较仅为 SIDD denoising 设置，0.09/0.06 dB 增益绑定该数据集与任务（§4 增益绑定工作点而 claim 未限定范围），判 partial。

**逐字引文**：
- A claim_quote：“For every image restoration task”
- A evidence_quote：“HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.”
- B claim_quote：“For every image restoration task”
- B evidence_quote：“HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.”

## 5. 对指标的预期影响

- 本批 15 条当前 gold 均为 `supported`；proposed 裁决为 **0 supported / 9 partial / 6 unsupported**，即本批无一条维持 `supported`。
- 若用户确认后，整体口径预计：supported 41→N、minority 19→N、hardcase supported 13→N。**上述 N 须由重算脚本按确认后的标签集产出；本文件不宣布门禁结果，不计算 κ、通过率或切片指标。**
- 分歧条目 `012:04` 若用户不认可裁决，可改判 `unsupported`，届时分布变为 0 supported / 8 partial / 7 unsupported（与 B 一致）。

## 6. 影响范围声明

- 本次仅在 `probe_v32/` 下新增三份 proposed 文件：`audit_15_v32.json`、`audit_15_disagreements.json`、本 `AUDIT_15_V32.md`。
- **未修改** `annotation_sheet_n_v3.csv`、`annotation_sheet_new7.csv`、`labels_user_v3_all60.json` 及任何既有标签文件；`auditor_a/`、`auditor_b/` 目录只读。
- 未执行 git commit；未联网检索；未打开任何 PDF；未读取 gold_audit_v32、score_v32、gate_eval_v32、judge_*、*_raw.jsonl、labels_user_v3* 等禁止文件。
- 所有标签结论在用户确认前均为 proposed，gold 所有者有权逐条推翻或改判。
