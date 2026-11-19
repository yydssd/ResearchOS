# P3c 报告句支持性标注表（盲标）

> **源文件**：`annotation_sheet_clean.csv` ｜ **条目**：35 条 ｜ **任务**：5 个（aioir_001–aioir_005） ｜ **生成日期**：2026-11-19
> **文本口径**：claim / evidence 取自 `annotation_pack_clean.json` 的展示层清洗文本，逐字保留原字符（`❑`、`×`、`σ`、`’` 等）；原文另存于 `*_original` 字段。
> **盲标声明**：本表不含任何既有标注结果，`label` / `reason` 全部留空待填。

**标注者**：____________　｜　**标注日期**：____________

---

## 一、标注须知

### 1.1 判什么

只判一件事：**所给 evidence 这段引文，是否支持 claim 这句报告句的写法**。
不判断论文结论本身是否成立，不查阅原文或外部资料，也不因为 claim 与 evidence 出自同一篇论文就默认支持。

### 1.2 标签定义（每条必选且只选一个）

| 标签 | 判据 | 落到这一类的典型情形 |
| --- | --- | --- |
| `supported` | 引文直接蕴含 claim 的全部内容，包括关键数值和已写明的条件、限定 | 主体、比较对象、数据集、数值、单位、方向、限定语均能对上 |
| `partial` | 引文只支持 claim 的一部分、较弱版本，或某条附加条件 / 比较未被覆盖 | 数值对但漏了测试集或设置；方向对但程度被拔高；并列比较只覆盖其中一项 |
| `unsupported` | 引文与 claim 相反、与 claim 无关，或没有给出 claim 所断言的事实 | 数字不符、方向相反、模型或数据集不是同一个、只有笼统表述 |
| `unclear` | 引文本身含糊、残缺、截断，读不出可用于判断的内容 | 句子被截断、指代不明；**不用于「拿不准」或「不喜欢这个结论」** |

### 1.3 判定顺序（建议五步，逐条走完）

1. **对齐实体**：claim 的主体（模型 / 方法）、比较对象、任务是否与 evidence 同一。
2. **对齐数值**：数字、单位、方向（提升还是下降）、区间是否一致（dB、FPS、%、σ 等）。
3. **对齐条件**：数据集、测试集、退化类型与等级、分辨率、实验设置等限定是否被 evidence 覆盖。
4. **对齐强度**：claim 是否比 evidence 说得更满（「证明」vs「有助于」，「最优」vs「更优」）。
5. **落标签**：全部对上 → `supported`；缺条件或弱化 → `partial`；相反 / 无关 → `unsupported`；读不通 → `unclear`。

### 1.4 填写规范

- `label` 只写四个英文小写词之一，不留空、不写中文、不写组合值（如 `supported/partial`）。
- `reason`：`supported` 可留空；`partial` / `unsupported` / `unclear` **必填**，写清具体差距，例如「缺 ×3 设置的数值」「数据集 / 测试集不符」「方向相反（提升写成下降）」。
- `reason` 一句话即可（≤ 50 字），尽量引用 evidence 里的原词（数据集名、数字、限定语）。
- 不改写 claim / evidence；需要补充说明只写在 `reason`。
- 逐条独立判定；不要因为同属一个 task 就沿用上一条的标签。

### 1.5 几个容易踩的坑

- **主题相同 ≠ 支持**：共享模型名、数据集或任务名，但数值或条件不同，仍不是 `supported`。
- **细节多 ≠ 覆盖全**：引文里出现很多数字，不代表 claim 的那个数字被支持。
- **模糊限定要单独核**：`超过`、`接近`、`约`、`显著` 这类强度词按字面比对。
- **别用 `unclear` 回避**：证据清楚但与 claim 矛盾时判 `unsupported`；只有证据本身读不懂才用 `unclear`。
- **不判真假，只判文本**：引文是作者自述、没有给表格，不影响判定；只看这段文字是否蕴含 claim。

### 1.6 在哪里写、怎么回收

- 标注写在每条末尾的 `- **label**:` 与 `- **reason**:` 两行；其余行不要改动。
- 本表以 `#### <claim_id>` 分块，脚本按块回收，附录 A 给出了可直接使用的转换代码。
- 进度可在第二节索引表的「已标」列勾选（`☐` → `☑`），但**最终以条目内的 `label` 为准**。

---

## 二、索引与进度（35 条）

> 来源列为论文简称，完整标题见每条 `source_title`。

| # | claim_id | task | 来源 | 已标 |
| ---: | --- | --- | --- | :---: |
| 1 | `report:aioir_001:01` | aioir_001 | AnyIR | ☐ |
| 2 | `report:aioir_001:02` | aioir_001 | SASFormer | ☐ |
| 3 | `report:aioir_001:03` | aioir_001 | SASFormer | ☐ |
| 4 | `report:aioir_001:04` | aioir_001 | AnyIR | ☐ |
| 5 | `report:aioir_001:05` | aioir_001 | AnyIR | ☐ |
| 6 | `report:aioir_002:01` | aioir_002 | ADSM (Weather) | ☐ |
| 7 | `report:aioir_002:02` | aioir_002 | ADSM (Weather) | ☐ |
| 8 | `report:aioir_002:03` | aioir_002 | TransWeather | ☐ |
| 9 | `report:aioir_002:04` | aioir_002 | TransWeather | ☐ |
| 10 | `report:aioir_002:05` | aioir_002 | UniUIR | ☐ |
| 11 | `report:aioir_002:06` | aioir_002 | ADSM (Weather) | ☐ |
| 12 | `report:aioir_002:07` | aioir_002 | ADSM (Weather) | ☐ |
| 13 | `report:aioir_003:01` | aioir_003 | SASFormer | ☐ |
| 14 | `report:aioir_003:02` | aioir_003 | UniUIR | ☐ |
| 15 | `report:aioir_003:03` | aioir_003 | ADSM (Weather) | ☐ |
| 16 | `report:aioir_003:04` | aioir_003 | SASFormer | ☐ |
| 17 | `report:aioir_003:05` | aioir_003 | SASFormer | ☐ |
| 18 | `report:aioir_003:06` | aioir_003 | UniUIR | ☐ |
| 19 | `report:aioir_003:07` | aioir_003 | SASFormer | ☐ |
| 20 | `report:aioir_004:01` | aioir_004 | MIRNet | ☐ |
| 21 | `report:aioir_004:02` | aioir_004 | MIRNet | ☐ |
| 22 | `report:aioir_004:03` | aioir_004 | MIRNet | ☐ |
| 23 | `report:aioir_004:04` | aioir_004 | MIRNet | ☐ |
| 24 | `report:aioir_004:05` | aioir_004 | TransWeather | ☐ |
| 25 | `report:aioir_004:06` | aioir_004 | AnyIR | ☐ |
| 26 | `report:aioir_004:07` | aioir_004 | TransWeather | ☐ |
| 27 | `report:aioir_004:08` | aioir_004 | AnyIR | ☐ |
| 28 | `report:aioir_005:01` | aioir_005 | UniUIR | ☐ |
| 29 | `report:aioir_005:02` | aioir_005 | ADSM (Weather) | ☐ |
| 30 | `report:aioir_005:03` | aioir_005 | TransWeather | ☐ |
| 31 | `report:aioir_005:04` | aioir_005 | TransWeather | ☐ |
| 32 | `report:aioir_005:05` | aioir_005 | UniUIR | ☐ |
| 33 | `report:aioir_005:06` | aioir_005 | ADSM (Weather) | ☐ |
| 34 | `report:aioir_005:07` | aioir_005 | UniUIR | ☐ |
| 35 | `report:aioir_005:08` | aioir_005 | UniUIR | ☐ |

---

## 三、标注条目

> 每条顺序固定为：元数据 → Claim → Evidence → 标注位。`Claim` / `Evidence` 均为原文，未做改写；标签只取 `supported` / `partial` / `unsupported` / `unclear`。

### aioir_001（5 条）

#### report:aioir_001:01

- task_id: aioir_001
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline.

**Evidence**

> Comprehensive evaluations across four all-in-one restoration benchmarks demonstrate that AnyIR attains state-of-the-art performance while reducing model parameters by 84% and FLOPs by 80% relative to the baseline.

- **label**:
- **reason**:

#### report:aioir_001:02

- task_id: aioir_001
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> Compared with MEASNet, the model improves average PSNR by 0.30 dB while reducing parameters by 24.1%, highlighting superior efficiency and performance.

**Evidence**

> Compared with MEASNet [26], our model achieves an average PSNR improvement of 0.30 dB while reducing parameters by 24.1%, highlighting its superior efficiency and performance.

- **label**:
- **reason**:

#### report:aioir_001:03

- task_id: aioir_001
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The reported trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

**Evidence**

> This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

- **label**:
- **reason**:

#### report:aioir_001:04

- task_id: aioir_001
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> For frames per second, AnyIR records 1.97 FPS and PromptIR 1.34 FPS, a nearly 50% advantage for AnyIR.

**Evidence**

> In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%.

- **label**:
- **reason**:

#### report:aioir_001:05

- task_id: aioir_001
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> For denoising at varying noise levels, AnyIR reduces inference time from 41-42 seconds to 30 seconds, which represents over a 25% improvement.

**Evidence**

> For denoising tasks with varying noise levels (σ=15, 25, 50), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement.

- **label**:
- **reason**:

### aioir_002（7 条）

#### report:aioir_002:01

- task_id: aioir_002
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The proposed ADSM reports a 0.37 dB gain relative to DehazeFormer on the RESIDE-6K dataset.

**Evidence**

> Specifically, our proposed ADSM shows a performance gain of 0.37 dB over DehazeFormer [7] on RESIDE-6K dataset.

- **label**:
- **reason**:

#### report:aioir_002:02

- task_id: aioir_002
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The proposed approach obtains a 1.13 dB improvement over WeatherDiff when tested on the Raindrop-A dataset.

**Evidence**

> Our approach obtains a performance improvement by 1.13 dB over WeatherDiff [34] on Raindrop-A dataset.

- **label**:
- **reason**:

#### report:aioir_002:03

- task_id: aioir_002
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> The authors evaluate quantitative PSNR and SSIM results in Tables 1, 2, and 3 on Test1 for fog plus rain removal, Snow100K-L for snow removal, and RainDrop for raindrop removal.

**Evidence**

> We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow removal) and RainDrop (rain drop removal) test datasets, respectively.

- **label**:
- **reason**:

#### report:aioir_002:04

- task_id: aioir_002
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> Inference time in the table is measured by feeding a 256 × 256 image through each model during the inference stage.

**Evidence**

> The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.

- **label**:
- **reason**:

#### report:aioir_002:05

- task_id: aioir_002
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> The method outperforms competing approaches on UIF and UIQI scores across five benchmark datasets: U45, EUVP-330, SQUID-16, Challenge-60, and UCCS.

**Evidence**

> 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS).

- **label**:
- **reason**:

#### report:aioir_002:06

- task_id: aioir_002
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> The proposed method produces more visually pleasing raindrop removal results than the other evaluated methods.

**Evidence**

> Our proposed approach achieves the more visual pleasing raindrop removal results over the other evaluated methods.

- **label**:
- **reason**:

#### report:aioir_002:07

- task_id: aioir_002
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> Latent prompt generators allow the model to focus on the targeted restoration task without extra image pairs or prompts, simplifying comprehensive weather degradation removal.

**Evidence**

> Our proposed latent prompt generators enables our model to focus on the targeted restoration task without relying on extra image pairs [16] or prompts [20], thereby simplifying comprehensive weather degradation removal.

- **label**:
- **reason**:

### aioir_003（7 条）

#### report:aioir_003:01

- task_id: aioir_003
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> The comparison with MoCE-IR shows a 1.60 dB average PSNR improvement, which is presented as superior cross-degradation generalization.

**Evidence**

> Compared with MoCE-IR, our method improves the average PSNR by 1.60 dB, highlighting its superior cross-degradation generalization capability.

- **label**:
- **reason**:

#### report:aioir_003:02

- task_id: aioir_003
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> In extensive qualitative and quantitative evaluations, UniUIR outperforms state-of-the-art underwater image restoration methods.

**Evidence**

> ❑Compared to state-of-the-art underwater image restoration methods, UniUIR achieves superior results in extensive qualitative and quantitative evaluations.

- **label**:
- **reason**:

#### report:aioir_003:03

- task_id: aioir_003
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> An adaptive degradation-aware self-prompting model achieves all-in-one weather-degraded image restoration by using latent prompts for degradation type, degradation property, and image caption.

**Evidence**

> We achieve all-in-one weather-degraded image restoration via an adaptive degradation-aware self-prompting model, which is prompted by the latent prompts of degradation type, degradation property and image caption.

- **label**:
- **reason**:

#### report:aioir_003:04

- task_id: aioir_003
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> Relative to MoCE-IR, average PSNR gains are 0.22, 0.36, and 1.01 dB on the 3-, 5-, and 11-degradation test sets, respectively.

**Evidence**

> This trade-off is accompanied by average PSNR gains of 0.22, 0.36, and 1.01 dB over MoCE-IR on the 3-, 5-, and 11-degradation test sets, respectively.

- **label**:
- **reason**:

#### report:aioir_003:05

- task_id: aioir_003
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> When the decoder’s CSA+SSA is replaced by ASSSA and ASCSA, PSNR rises by 0.51 dB and 1.17 dB, respectively, supporting the adaptive selection mechanism’s effectiveness.

**Evidence**

> Replacing the decoder’s CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism.

- **label**:
- **reason**:

#### report:aioir_003:06

- task_id: aioir_003
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> The method reports higher UIF and UIQI scores than competing approaches on five benchmark datasets: U45, EUVP-330, SQUID-16, Challenge-60, and UCCS.

**Evidence**

> 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS).

- **label**:
- **reason**:

#### report:aioir_003:07

- task_id: aioir_003
- source_title: SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration

**Claim**

> PSNR rises from 29.6924 dB without prompts to 30.0593 dB with three prompts, and adding more prompts produces only marginal gains.

**Evidence**

> The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains.

- **label**:
- **reason**:

### aioir_004（8 条）

#### report:aioir_004:01

- task_id: aioir_004
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> Compared with VDN, the algorithm attains a 0.44 dB gain on SIDD and a 0.50 dB gain on DND.

**Evidence**

> Specifically, when compared to the recent best method VDN [118], our algorithm demonstrates a performance gain of 0.44 dB on SIDD and 0.50 dB on DND.

- **label**:
- **reason**:

#### report:aioir_004:02

- task_id: aioir_004
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> Against CBDNet, the approach improves by 8.94 dB on SIDD and 1.82 dB on DND.

**Evidence**

> For instance, our method achieves 8.94 dB improvement over CBDNet [39] on the SIDD dataset and 1.82 dB on DND.

- **label**:
- **reason**:

#### report:aioir_004:03

- task_id: aioir_004
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek.

**Evidence**

> Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset.

- **label**:
- **reason**:

#### report:aioir_004:04

- task_id: aioir_004
- source_title: Learning Enriched Features for Real Image Restoration and Enhancement

**Claim**

> Compared with LP-KPN, the method yields performance gains of 0.45 dB, 0.74 dB, and 0.22 dB at scaling factors ×2, ×3, and ×4.

**Evidence**

> Particularly, compared to LP-KPN [14], our method provides performance gains of 0.45 dB, 0.74 dB, and 0.22 dB for scaling factors ×2, ×3 and ×4, respectively.

- **label**:
- **reason**:

#### report:aioir_004:05

- task_id: aioir_004
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> PSNR and SSIM results are tabulated in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and RainDrop (rain drop removal), respectively.

**Evidence**

> We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow removal) and RainDrop (rain drop removal) test datasets, respectively.

- **label**:
- **reason**:

#### report:aioir_004:06

- task_id: aioir_004
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> AnyIR reaches 1.97 FPS, while PromptIR reaches 1.34 FPS, a nearly 50% advantage for AnyIR.

**Evidence**

> In terms of frames per second (FPS), AnyIR achieves 1.97 FPS, outperforming PromptIR’s 1.34 FPS by nearly 50%.

- **label**:
- **reason**:

#### report:aioir_004:07

- task_id: aioir_004
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> For inference on 256 × 256 images, the table reports the feed-forward time for each model.

**Evidence**

> The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.

- **label**:
- **reason**:

#### report:aioir_004:08

- task_id: aioir_004
- source_title: Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation

**Claim**

> For denoising at noise levels σ=15, 25, and 50, AnyIR reduces inference time from 41-42 seconds to 30 seconds, exceeding a 25% improvement.

**Evidence**

> For denoising tasks with varying noise levels (σ=15, 25, 50), AnyIR reduces the inference time from 41-42 seconds to just 30 seconds, achieving over a 25% improvement.

- **label**:
- **reason**:

### aioir_005（8 条）

#### report:aioir_005:01

- task_id: aioir_005
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB.

**Evidence**

> However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB.

- **label**:
- **reason**:

#### report:aioir_005:02

- task_id: aioir_005
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> Compared with the recent state-of-the-art DRSformer, the proposed ADSM reports a 0.06 dB PSNR gain.

**Evidence**

> As illustrated, our proposed ADSM advances the recent state-of-the-art DRSformer [56] by 0.06 dB in PSNR.

- **label**:
- **reason**:

#### report:aioir_005:03

- task_id: aioir_005
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> Quantitative PSNR and SSIM results appear in Tables 1, 2, and 3 for Test1 (fog+rain removal), Snow100K-L (snow removal), and RainDrop (rain drop removal), respectively.

**Evidence**

> We tabulate the quantitative results in terms of PSNR and SSIM in Tables 1, 2, and 3 while evaluating on the Test1 (fog+rain removal), Snow100K-L (snow removal) and RainDrop (rain drop removal) test datasets, respectively.

- **label**:
- **reason**:

#### report:aioir_005:04

- task_id: aioir_005
- source_title: TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions

**Claim**

> Inference time in the table measures how long each model takes to process a 256 × 256 image during the inference stage.

**Evidence**

> The time reported in the table corresponds to the time taken by each model feed forward an image of dimensions 256 × 256 during the inference stage.

- **label**:
- **reason**:

#### report:aioir_005:05

- task_id: aioir_005
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> Across five benchmarks (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS), the method records higher UIF and UIQI scores than competing approaches.

**Evidence**

> 7 demonstrates that our method achieves superior UIF and UIQI scores compared to competing approaches across five benchmark datasets (U45, EUVP-330, SQUID-16, Challenge-60, and UCCS).

- **label**:
- **reason**:

#### report:aioir_005:06

- task_id: aioir_005
- source_title: All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model

**Claim**

> For rain-by-raindrop removal, the proposed approach produces visually more pleasing results than the other evaluated methods.

**Evidence**

> Our proposed approach achieves the more visual pleasing rain-by-raindrop removal results over the other evaluated methods.

- **label**:
- **reason**:

#### report:aioir_005:07

- task_id: aioir_005
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> A module gathers degradation prior information in spatial and frequency domains and adaptively chooses task-specific prompts according to image content to improve restoration accuracy.

**Evidence**

> This module extracts degradation prior information in both spatial and frequency domains, and adaptively selects the most appropriate task-specific prompts based on image content, thereby improving the accuracy of image restoration.

- **label**:
- **reason**:

#### report:aioir_005:08

- task_id: aioir_005
- source_title: UniUIR: Considering Underwater Image Restoration as An All-in-One Learner

**Claim**

> The Spatial-Frequency Prior Generator (SFPG) extracts a compact prior Z from Xlq and Xgt, then injects it into MMoE-UIR to help restore lost details.

**Evidence**

> To achieve this, we use a Spatial-Frequency Prior Generator (SFPG) to extract a compact prior Z from Xlq and Xgt, injecting it into MMoE-UIR to provide correct information for restoring the lost details.

- **label**:
- **reason**:

---

## 四、提交前自检

- [ ] 35 条 `label` 均已填写，无空值。
- [ ] 取值只出现 `supported` / `partial` / `unsupported` / `unclear`。
- [ ] 所有非 `supported` 的条目都写了 `reason`，且指明具体差距（不是「证据不足」这类空话）。
- [ ] 未修改 claim / evidence 原文。
- [ ] 未参照任何既有标注结果或其他标注者的标签。

---

## 附录 A：把本表回收成 JSON（可选）

把本文件与下面脚本放在同一目录，运行后得到 `annotation_labels.json`；未填的条目会保留空值，便于先检查漏标。

```python
import json, pathlib, re

md = pathlib.Path("annotation_sheet_clean.md").read_text(encoding="utf-8")
items, cur = [], None
for line in md.splitlines():
    head = re.match(r"^####\s+(report:\S+)\s*$", line)
    if head:
        cur = {"claim_id": head.group(1), "label": "", "reason": ""}
        items.append(cur)
        continue
    field = re.match(r"^-\s+\*\*(label|reason)\*\*:\s*(.*)$", line)
    if cur and field:
        cur[field.group(1)] = field.group(2).strip()

pathlib.Path("annotation_labels.json").write_text(
    json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
print(len(items), "items ->", "annotation_labels.json")
```

