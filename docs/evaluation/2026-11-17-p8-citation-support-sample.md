# P8 `citation_support` 抽样实测（n=30）

> **SAMPLE n=30, not the full 1007 citations.** 标注模式：`model-annotated, annotator model identity unavailable`。

## 1. 口径

- 样本：reports/bench-p8-round3/final2-a/bench.db 的 5 个 ResearchOS run（`final2-a`），每任务 6 条带 SUPPORTS 证据的 claim，共 30 条
- 抽样规则：per task: claims with >=1 SUPPORTS evidence, sorted by claim id, random.Random(20261117).sample(6); 5 tasks -> 30 claims
- 两个独立标注 agent，互不可见；每行只见 claim 文本 + 被引证据 + 完整 chunk 片段 + 文件路径（路径仅用于核对引文位置）
- 标签集：`supported` / `partial` / `unsupported` / `unclear`

## 2. 结果

| 标注者 | supported | partial | unsupported | unclear | strict | strict 95% CI | lenient |
|---|---|---|---|---|---|---|---|
| A | 29 | 0 | 0 | 1 | 96.7% | [83.3%, 99.4%] | 96.7% |
| B | 30 | 0 | 0 | 0 | 100.0% | [88.6%, 100.0%] | 100.0% |
| 合并（60 标签） | 59 | 0 | 0 | 1 | 98.3% | [91.1%, 99.7%] | — |

- 两标注者原始一致率：**29/30 = 96.7%**
- Cohen's kappa：**κ = 0.00** —— 见下方说明，这个 0 不是“不可靠”，是 prevalence effect

## 3. 逐条标签（完整文本见同名 JSON）

| # | task | claim_id | claim（截断） | section | chars | A | B | 一致 |
|---|---|---|---|---|---|---|---|---|
| 1 | aioir_001 | `c_02e1dec12932` | We propose AnyIR , a unified and efficient all-in-one IR model that ac… | 1 Introduction | 0-183 | supported | supported | ✓ |
| 2 | aioir_001 | `c_1f663b9fc861` | Different restoration tasks often require separately trained models, m… | None | 734-986 | supported | supported | ✓ |
| 3 | aioir_001 | `c_374f0b8dff48` | (2025)), while still achieving superior restoration accuracy. | 3.4 Gated Degradation Adaption | 363-424 | supported | supported | ✓ |
| 4 | aioir_001 | `c_3c2ace259d1d` | 10, where our method produces visually favorable results with improved… | None | 276-489 | supported | supported | ✓ |
| 5 | aioir_001 | `c_40a2ac29b6ad` | Some studies have shown that a single architecture can handle multiple… | 1 Introduction | 383-567 | supported | supported | ✓ |
| 6 | aioir_001 | `c_633bdab319ef` | This highlights the diminishing returns of simply reducing complexity … | 4.2 Ablation Studies | 343-519 | supported | supported | ✓ |
| 7 | aioir_002 | `c_05ee334bc605` | Method Source T90 [4] LSUI [9] PSNR↑SSIM↑LPIPS↓UCIQE↑UIQM↑URanker↑PSNR… | None | 0-1721 | supported | supported | ✓ |
| 8 | aioir_002 | `c_2008af312f9c` | In contrast, our proposed method successfully eliminates raindrops and… | IV-D Comparisons with All-in-one Setting | 648-803 | supported | supported | ✓ |
| 9 | aioir_002 | `c_54c889e26a6d` | 8 demonstrate that our proposed approach (Index E) achieves the best v… | None | 1087-1171 | supported | supported | ✓ |
| 10 | aioir_002 | `c_851271c4be80` | Our proposed ADSM achieves the best metrical scores across the eight w… | IV-B Datasets and Evaluation Metrics | 63-158 | supported | supported | ✓ |
| 11 | aioir_002 | `c_8fa12446e73c` | Additionally, the caption prompt enhances the accuracy of image recons… | III-B Adaptive Degradation-aware Self-prompting Model | 328-407 | supported | supported | ✓ |
| 12 | aioir_002 | `c_c44e32a6d0f7` | Our proposed approach achieves the more visual pleasing desnowing resu… | IV-C Comparisons with Task-specific Setting | 161-268 | supported | supported | ✓ |
| 13 | aioir_003 | `c_59678bf1317f` | 32.66 32.79 32.82 32.95 32.5 32.6 32.7 32.8 32.9 33 w=4 w=8 w=16 Fusio… | None | 787-873 | unclear | supported | ✗ |
| 14 | aioir_003 | `c_5cd797bc7f8e` | The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with … | None | 563-722 | supported | supported | ✓ |
| 15 | aioir_003 | `c_6bfbaa85f03d` | In contrast, SASFormer presents a clearer encoder–decoder transition: … | None | 0-166 | supported | supported | ✓ |
| 16 | aioir_003 | `c_8a3800d69527` | Our SASFormer adopts a U-shaped architecture [15], as shown in Fig. | None | 349-416 | supported | supported | ✓ |
| 17 | aioir_003 | `c_ca75fda9b6f7` | Extensive experiments on 3- , 5-, and 11-degradation settings demonstr… | None | 0-162 | supported | supported | ✓ |
| 18 | aioir_003 | `c_d26dad14ae41` | Evidently, the down-sampling nature of DWT reduces the feature resolut… | III-C Wavelet-oriented Noise Estimating Network | 104-178 | supported | supported | ✓ |
| 19 | aioir_004 | `c_34e275d46516` | Rows = 1 Rows = 2 Rows = 3 Cols = 1 Cols = 2 Cols = 3 Cols = 1 Cols = … | None | 544-785 | supported | supported | ✓ |
| 20 | aioir_004 | `c_36a3355df3c1` | • We achieve state-of-the-art performance on multiple datasets. | None | 890-953 | supported | supported | ✓ |
| 21 | aioir_004 | `c_3f312741db3b` | We report PSNR/SSIM values of our method and several other techniques … | None | 0-160 | supported | supported | ✓ |
| 22 | aioir_004 | `c_9a273933fa12` | Here, α\alpha undergoes depthwise convolution with τadj\tau_{\text{adj… | 3.4 Gated Degradation Adaption | 461-715 | supported | supported | ✓ |
| 23 | aioir_004 | `c_b789fb5798af` | AnyIR -S achieves 16.78 dB PSNR and 0.770 SSIM, outperforming the best… | 4.1 State of the Art Comparisons | 437-571 | supported | supported | ✓ |
| 24 | aioir_004 | `c_c1189561c27a` | These phenomena are also validated in the channel activation distribut… | 5 Discussion | 586-687 | supported | supported | ✓ |
| 25 | aioir_005 | `c_2944126ba689` | Evidently, the down-sampling nature of DWT reduces the feature resolut… | III-C Wavelet-oriented Noise Estimating Network | 104-178 | supported | supported | ✓ |
| 26 | aioir_005 | `c_564888cbb25d` | Meanwhile, we present the visual samples and error maps of the dehazed… | IV-D Comparisons with All-in-one Setting | 217-350 | supported | supported | ✓ |
| 27 | aioir_005 | `c_cee0eb63ba55` | In contrast, our proposed UniUIR achieves the best overall visual resu… | None | 119-193 | supported | supported | ✓ |
| 28 | aioir_005 | `c_cf53fcdd5e62` | Extensive experiments demonstrate that UniUIR can produce more attract… | None | 761-954 | supported | supported | ✓ |
| 29 | aioir_005 | `c_e0dc6324ed8e` | Our proposed approach achieves the more visual pleasing raindrop remov… | IV-C Comparisons with Task-specific Setting | 162-276 | supported | supported | ✓ |
| 30 | aioir_005 | `c_fde1bb4a14d7` | The edge-aware depth loss enables the model to capture precise edge in… | None | 703-880 | supported | supported | ✓ |

## 4. 这些数字能说明什么 / 不能说明什么

**能说明**：在这 30 条抽样上，被引证据与被引 claim 对得上（A 29/30、B 30/30 supported）；引文位置（section/char 偏移）与 store 的片段一致。

**不能说明**：

- SAMPLE n=30, not the full 1007 citations; the CI is wide (A: 0.833-0.994).
- All 30 sampled claim_text values are byte-identical to their evidence_text (claims are verbatim evidence sentences). The high rate therefore measures 'citation is the quoted sentence', i.e. support by construction, not the metric's discriminative power.
- Annotators are platform sub-agents: model-annotated, annotator model identity unavailable. No human annotator, no kimi3.1pro or other named model.
- Only SUPPORTS relations were sampled; claims with no support (there are none in these runs, 0 unsupported major) are outside the frame.
- A table/OCR fragment (aioir_003/c_59678bf1317f) was labeled unclear by A and supported by B; low-information spans need a stated rule, not annotator discretion.

特别是：**30/30 支持率是“support 由构造保证”的直接后果**——claim 就是证据句本身，判定几乎不可能失败；它不能证明 `citation_support` 指标有判别力，也不能替代人工核验。

## 5. 计算与复现

- strict = supported / n；lenient = (supported + partial) / n
- Wilson 95% 区间：`z=1.96`，无连续性校正；逐条输入见 JSON 的 `labels` 字段，可用任意统计工具复算
- 首轮 packet 曾把 `source_excerpt` 截断到 1600 字符，`aioir_002/c_05ee334bc605` 末句被截掉、两名标注者均误判 partial；改用完整 chunk 后两人**只重判该行**，均改判 supported。该事件记在 JSON `annotation.packet_revisions`。

