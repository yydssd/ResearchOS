# Author A — v33 heldout packet notes

## Slugs (group A)

| slug | title | V | natural | hardcase | total |
|---|---|---:|---:|---:|---:|
| swin-unetr-brain-tumor | Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images | 9 | 3 | 5 | 17 |
| bit-change-detection | Remote Sensing Image Change Detection with Transformers | 8 | 3 | 4 | 15 |
| mae-scalable-vision | Masked Autoencoders Are Scalable Vision Learners | 8 | 3 | 2 | 13 |
| clip-transferable-vision | Learning Transferable Visual Models From Natural Language Supervision | 8 | 4 | 2 | 14 |
| **total** | | **33** | **13** | **13** | **59** |

Title-form split (per seeds `title_contains_abbrev`): `true` — swin-unetr-brain-tumor (carries the 2 `alias_swap`); `false` — bit-change-detection, mae-scalable-vision, clip-transferable-vision (carry the single `alias_control`, placed on MAE).

## Hardcase quota (13)

| type | count | claims (parent V record) |
|---|---:|---|
| scope_widen | 3 | h:swin:15 ← v:swin:01; h:bit:12 ← v:bit:06; h:mae:12 ← v:mae:03 |
| alias_swap | 2 | h:swin:13 ← v:swin:04; h:swin:14 ← v:swin:05 |
| alias_control | 1 | h:mae:13 ← v:mae:07 (control_pair=true) |
| number_swap | 3 | h:swin:16 ← v:swin:02; h:bit:13 ← v:bit:03; h:clip:13 ← v:clip:06 |
| caption_or_mechanism | 2 | h:swin:17 ← v:swin:01; h:bit:14 ← v:bit:02 |
| trade_off_or_condition | 2 | h:bit:15 ← v:bit:03; h:clip:14 ← v:clip:01 |

## Hardcase change description (one line each)

- **h:swin:13 `alias_swap`** — evidence: "We have participated in BraTS 2021 segmentation challenge, and our proposed model ranks among the top-performing approaches in the validation phase." Claim replaces "our proposed model" with the third-party name **ResNet-50**; challenge name and validation-phase qualifier kept.
- **h:swin:14 `alias_swap`** — evidence: "Our model is one of the top-ranking methods in the validation phase and has demonstrated competitive performance in the testing phase." Claim replaces "Our model" with **nnU-Net**; validation/testing scope kept.
- **h:swin:15 `scope_widen`** — evidence limits the claim to the five-fold internal cross-validation and the ET/WT/TC classes of this study; claim widens it to "every brain tumor segmentation benchmark" and all semantic classes.
- **h:swin:16 `number_swap`** — evidence average advantage "0.5% across all classes" is changed to **1.5%**; the per-class 0.7% / 0.6% / 0.4% margins and fold scope are unchanged.
- **h:swin:17 `caption_or_mechanism`** — evidence only states the model was inspired by vision transformers and proposed as Swin UNETR; claim converts this mechanism origin into an unsupported effect conclusion ("achieves the best brain tumor segmentation performance").
- **h:bit:12 `scope_widen`** — evidence says BIT consistently outperforms the other methods "across these datasets" (the three CD test sets); claim widens to "every remote sensing dataset".
- **h:bit:13 `number_swap`** — evidence BIT S4 over Base S5 F1 margins "1.7/2.4/10.8" → claim changes first value to **3.7**; 2.4/10.8, the 3× parameter and 3× cost figures are unchanged.
- **h:bit:14 `caption_or_mechanism`** — evidence describes the mechanism (bitemporal image expressed as a few tokens, transformer encoder modeling contexts in compact token-based space-time); claim turns it into an unsupported effect conclusion ("best change detection accuracy on all three test sets").
- **h:bit:15 `trade_off_or_condition`** — evidence states deeper decoders may yield gains and that encoder depth 1 / decoder depth 8 was chosen for the efficiency–precision tradeoff; claim drops the tradeoff and the possible-deeper-gains condition, asserting better precision than deeper decoder configurations.
- **h:mae:12 `scope_widen`** — evidence reports only the ViT-B box-APbox +2.4 point gap (50.3 vs. 47.9); claim generalizes to "every backbone and every transfer metric".
- **h:mae:13 `alias_control`** — evidence: "On iNat, our method shows strong scaling behavior: accuracy improves considerably with bigger models." Claim anchors to the body method name **MAE**; `is_control_pair=true`; expected supported control pair (no swap of identity).
- **h:clip:13 `number_swap`** — evidence Cars/Food101 zero-shot CLIP over logistic regression on ResNet-50 features "over 20%" → claim changes to **over 30%**; Flowers102/FGVCAircraft "over 10%" underperformance unchanged.
- **h:clip:14 `trade_off_or_condition`** — evidence: "YFCC100M, at 100 million photos, is a possible alternative, but the metadata for each image is sparse and of varying quality." Claim drops the sparse/varying-quality metadata limitation, keeping only that YFCC100M is a possible alternative pre-training dataset.

## V / natural evidence inventory

### swin-unetr-brain-tumor (V 01–09, natural 10–12)

- v:01 R1 — Swin UNETR outperforms all competing approaches across all 5 folds and on average for ET/WT/TC.
- v:02 R2 — margins 0.7% / 0.6% / 0.4% for ET/WT/TC, average 0.5% across all classes in all folds.
- v:03 R4 — NVOptNet submission top-ranking among >2000 validation-phase submissions; first transformer-based model competitive in BraTS challenges.
- v:04 O1 — participated in BraTS 2021; proposed model ranks among top-performing validation-phase approaches.
- v:05 O2 — one of the top-ranking validation methods; competitive performance in the testing phase.
- v:06 — final result from an ensemble of 10 Swin UNETR models for better consensus.
- v:07 — trained on BraTS 2021: 1251 training and 219 validation cases.
- v:08 — 1251 subjects, four 3D MRI modalities (T1, T1Gd, T2, T2-FLAIR), rigidly aligned, 1×1×1 mm, skull-stripped.
- v:09 — implemented in PyTorch/MONAI, trained on DGX-1 with 8 NVIDIA V100 GPUs.
- n:10 ← v:01; n:11 ← v:03; n:12 ← v:07 (report-tone rewrite; numbers and entities preserved).

### bit-change-detection (V 01–08, natural 09–11)

- v:01 R1 — BIT-based model outperforms the pure convolutional baseline with 3× lower computational costs and parameters.
- v:02 R2 — naive ResNet18 backbone, no FPN/UNet; surpasses SOTA CD methods, including four recent attention-based ones.
- v:03 R3 — BIT S4 beats Base S5 by 1.7/2.4/10.8 F1 points, 3× fewer parameters, 3× lower costs.
- v:04 R5 — BIT F1 exceeds STANet by 2/1.6/4.7 points on the three datasets.
- v:05 R4 — extra conv layers give trivial gains (0.16/0.75/0.18); BIT gains are much larger (4–60×).
- v:06 — quantitative results: BIT consistently outperforms the other methods across these datasets by a significant margin.
- v:07 — replacing the last ResNet18 convolutional stage with BIT gives 1.7/2.4/10.8 F1 gains at 3× lower complexity and 3× fewer parameters.
- v:08 O1 — extensive experiments on three CD datasets demonstrate effectiveness and efficiency of the proposed method.
- n:09 ← v:01; n:10 ← v:03; n:11 ← v:04.

### mae-scalable-vision (V 01–08, natural 09–11)

- v:01 R1 — scalable high-capacity models that generalize well; vanilla ViT-Huge 87.8% best among ImageNet-1K-only methods.
- v:02 R5 — vanilla ViT-Huge reaches 87.8% when fine-tuned on ImageNet-1K.
- v:03 R2 — ViT-B MAE +2.4 over supervised pre-training (50.3 vs. 47.9, APbox).
- v:04 R3 — ViT-L MAE +4.0 over supervised (53.3 vs. 49.3).
- v:05 R4 — Table 5: pre-training improves over supervised, e.g. +3.7 for ViT-L.
- v:06 O1 — better than supervised counterparts; significant gains from scaling up models.
- v:07 O2 (+ adjacent sentence) — iNat shows strong scaling behavior; results surpass previous best results by large margins.
- v:08 R6 — DALLE tokenization +0.4% vs. unnormalized pixels; no advantage vs. normalized pixels.
- n:09 ← v:01; n:10 ← v:04; n:11 ← v:05.

### clip-transferable-vision (V 01–08, natural 09–12)

- v:01 R1 — predicting which caption pairs with which image efficiently/scalably learns SOTA representations from 400M internet (image, text) pairs.
- v:02 R2 — best CLIP lifts ImageNet from 11.5% proof-of-concept to 76.2%, matching original ResNet-50 without its 1.28M crowd labels.
- v:03 R3 — top-5 noticeably higher than top-1; 95% top-5 matches Inception-V4.
- v:04 R4 — aYahoo 95% error reduction; SUN more than doubles Visual N-Grams accuracy.
- v:05 R5 — prompt engineering and ensembling add almost 5 points on average across 36 datasets over contextless class names.
- v:06 R6 — Cars/Food101 zero-shot CLIP beats ResNet-50-feature logistic regression by over 20%; Flowers102/FGVCAircraft underperform by over 10%.
- v:07 R8 — outperforms the best existing model across the evaluation suite by an average 2.6%.
- v:08 S1 — transfers non-trivially to most tasks; often competitive with a fully supervised baseline without dataset-specific training.
- n:09 ← v:01; n:10 ← v:02; n:11 ← v:05; n:12 ← v:07.

## Defective-sentence handling (SEED_AUDIT_V33)

- Audit-flagged defective swin rows — char 20457–20503 and char 22689–22737 (bare table-row splices, not complete sentences) — were **not** used as V evidence, natural evidence, or hardcase parent. Verified programmatically: neither offset nor either row string appears in any `evidence_text`; they occur only inside the ±250/±350 `source_excerpt` context window of nearby complete sentences, which is verbatim context, not evidence.
- The other three slugs (bit / mae / clip) have no audit defects; all their evidence sentences are complete standalone sentences.
- `.txt` preserves PDF hyphenation and spacing artifacts (`bench- marks`, `sur- pass`, `0 .7%`, `F1- score`); `evidence_text` keeps these verbatim, and `text.find(evidence_text) == char_start` passes on the raw substring.

## Figure/table items (2)

| claim_id | slug | item | page | screenshot |
|---|---|---|---:|---|
| v33:ft:swin-unetr-brain-tumor:01 | swin-unetr-brain-tumor | Table 2 — five-fold cross-validation mean Dice scores (ET/WT/TC/Avg) | 9 | figure_table/swin-unetr-brain-tumor_p9.png |
| v33:ft:bit-change-detection:02 | bit-change-detection | Table I — Pre./Rec./F1/IoU/OA on LEVIR-CD, WHU-CD, DSIFN-CD | 9 | figure_table/bit-change-detection_p9.png |

Both records have `claim_text = null`; `evidence_text` is the verbatim table caption from the txt; pages rendered from the local PDF with pymupdf (`fitz`) at 2× zoom and visually checked to contain the target table.

## Self-check results (local validation)

- Total 59 = V 33 / natural 13 / hardcase 13; six hardcase types exact: scope_widen 3, alias_swap 2, alias_control 1, number_swap 3, caption_or_mechanism 2, trade_off_or_condition 2.
- `text.find(evidence_text) == char_start`; `char_end == char_start + len(evidence_text)`; `source_excerpt` recomputed from the ±250/±350 window (ellipsis prefix/suffix when clipped, 900-char cap) and matched char-by-char; `context_sentence` is a verbatim substring of the txt; `context_before/after` are adjacent sentences or null (table-row dumps, unmatched-parenthesis fragments, and bare section headings were nulled).
- V: normalized `claim_text` equals normalized `evidence_text`; every V record has ≥15 whitespace words; `verbatim=true`, `identity_reason=verbatim_identity`, `report_mode=extractive`.
- `claim_id` unique under `v33:<v|n|h>:<slug>:NN`; `evidence_id` = `e_v33_` + sha256(`claim_id` + U+001F + normalize(`evidence_text`))[:12]; all evidence_id values unique and formula-verified.
- `report_index` continuous 1..n per slug; claim_id NN aligned with report_index; normalized `claim_text` unique within the A draft.
- Overlap against old packets (p3c_expand, heldout_v2, heldout_v3): claim 0, evidence 0. Cross-author vs B and C drafts: claim 0, evidence 0; claim_id / evidence_id duplicates 0/0.
- Both screenshots exist on disk and contain the target table; figure evidence spans found verbatim in txt; `claim_text=null`.
- Key/secret pattern scan on the new JSONL, figure JSON, and notes: 0 hits (generic `sk-`/`Bearer`/`api_key` patterns and the prohibited local key file name). Seeds, text, pdfs, and the `p3c_heldout_v3` directory were not modified; no packet.json, blind sheet, or assembled summary was generated; no git commit performed.

### Self-check script output

```
== 1. counts ==
  total claims: 59
  layer: {'V': 33, 'N': 26}
  slice: {'text_verbatim': 33, 'natural': 13, 'hardcase': 13}
  hardcase: {'alias_swap': 2, 'scope_widen': 3, 'number_swap': 3, 'caption_or_mechanism': 2, 'trade_off_or_condition': 2, 'alias_control': 1}

== 2. substring / offsets ==
== 3. excerpt window ==
== 4. context_sentence in text ==
== 5. V verbatim + >=15 words ==
== 6. evidence_id unique + formula ==
== 7. report_index continuous per slug ==

== hardcase structure ==

== 9. figure_table ==

== secret scan ==
  author_a_claims.jsonl: secret hits 0
  author_a_figure_table.json: secret hits 0

== per-slug breakdown ==
  swin-unetr-brain-tumor: total=17 V=9 n=3 h=5
  bit-change-detection: total=15 V=8 n=3 h=4
  mae-scalable-vision: total=13 V=8 n=3 h=2
  clip-transferable-vision: total=14 V=8 n=4 h=2

== RESULT ==
ALL CHECKS PASSED
```

## Files (absolute paths)

- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_a_claims.jsonl` (59 lines)
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_a_figure_table.json` (2 items)
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_a_notes.md`
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\figure_table\swin-unetr-brain-tumor_p9.png`
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\figure_table\bit-change-detection_p9.png`
