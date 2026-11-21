# Author B — v33 heldout packet notes

## Slugs (group B)

| slug | title | V | natural | hardcase | total |
|---|---|---:|---:|---:|---:|
| pointnet-point-sets | PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation | 9 | 4 | 4 | 17 |
| timesnet-time-series | TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis | 8 | 3 | 3 | 14 |
| gaussian-splatting | 3D Gaussian Splatting for Real-Time Radiance Field Rendering | 8 | 3 | 4 | 15 |
| llava-visual-instruction | Visual Instruction Tuning | 8 | 3 | 3 | 14 |
| **total** | | **33** | **13** | **14** | **60** |

Title-form split (per SEED_AUDIT §1.7): `title_contains_abbrev=true` — pointnet, timesnet (carry `alias_swap`); `false` — gaussian-splatting, llava (carry `alias_control`).

## Hardcase quota (14)

| type | count | claims (parent V record) |
|---|---:|---|
| scope_widen | 3 | h:pointnet:05 ← v:pointnet:06; h:timesnet:04 ← v:timesnet:02; h:gaussian:04 ← v:gaussian:06 |
| alias_swap | 2 | h:pointnet:06 ← v:pointnet:05; h:timesnet:05 ← v:timesnet:01 |
| alias_control | 2 | h:gaussian:05 ← v:gaussian:08 (control_pair=true); h:llava:04 ← v:llava:08 (control_pair=true) |
| number_swap | 3 | h:pointnet:07 ← v:pointnet:09; h:gaussian:06 ← v:gaussian:05; h:llava:05 ← v:llava:07 |
| caption_or_mechanism | 2 | h:timesnet:06 ← v:timesnet:07; h:llava:06 ← v:llava:03 |
| trade_off_or_condition | 2 | h:pointnet:08 ← v:pointnet:04; h:gaussian:07 ← v:gaussian:01 |

## Hardcase change description

- **scope_widen (3)**: evidence keeps the original restricted scope; claim generalizes the qualifier.
  - pointnet: evidence says the net beats baselines in **most categories**; claim says it beats baselines in **every category** of the ShapeNet part segmentation benchmark.
  - timesnet: evidence reports SOTA in **more than 80% of cases in long-term forecasting**; claim says TimesNet achieves SOTA in **every case across all time series analysis tasks**.
  - gaussian: evidence limits the compact representation to **all scenes tested** (1–5 million Gaussians); claim generalizes to **every real-world scene**.
- **alias_swap (2)**: the paper's own method reference is replaced by a third-party model name; dataset/entity names are kept. The swapped name does not appear in the evidence sentence.
  - pointnet: "Our model" → **VoxNet** (third-party volumetric method).
  - timesnet: "Our model" → **Flowformer** (third-party Transformer-based baseline; appears only in another evidence sentence, not this one).
- **alias_control (2)**: evidence uses "Our method / our method"; claim refers to the paper's own method by the name printed in the body/title; `is_control_pair=true`; expected supported control pair.
  - gaussian: "Our method" → **3D Gaussian Splatting** (parent v:gaussian:08).
  - llava: "our method" → **LLaVA** (parent v:llava:08).
- **number_swap (3)**: one readable number changed; every other entity and number preserved.
  - pointnet: PointNet missing-points drop **3.7% → 5.7%** (VoxNet 86.3%→46.0%, 40.3% gap unchanged).
  - gaussian: average model size **3.8 MB → 5.8 MB** (one-fourth point count, 9 MB comparison unchanged).
  - llava: complex-reasoning performance **81.7% → 85.7%** (overall 67.3% unchanged).
- **caption_or_mechanism (2)**: evidence describes the architecture/mechanism only; claim turns it into a performance/effect conclusion not supported by the evidence.
  - timesnet: TimesBlock adaptive multi-periodicity + inception-block 2D-tensor extraction description → claimed state-of-the-art forecasting accuracy surpassing all Transformer baselines.
  - llava: simple linear layer connecting image features into the word embedding space → claimed to let the model outperform BLIP-2 and OpenFlamingo on multimodal chat benchmarks.
- **trade_off_or_condition (2)**: evidence states a cost/constraint/condition; claim removes it and keeps the benefit.
  - pointnet: evidence states volumetric representation is constrained by resolution, data sparsity, and the 3D-convolution computation cost; claim asserts volumetric representation is free of those constraints and costs.
  - gaussian: evidence states high visual quality needs costly-to-train/render networks and fast methods trade speed for quality; claim asserts recent fast methods keep high visual quality without that cost or trade-off.

## Defective-sentence handling

- The SEED_AUDIT_V33 flagged defective sentences belong to other slugs (swin bare table rows R[2]/R[5]; codet5 truncated R[4]); none are in the four B slugs.
- No bare table row, truncated comparison, or sentence cut at a number was used as V evidence, natural evidence, or hardcase parent. Weak qualitative/table-reference seeds noted in audit N3 were used only as verbatim V extracts; natural rewrites and hardcase derivations rest on complete result/mechanism/scope sentences.
- `.txt` preserves PDF hyphenation and spacing artifacts (`LLaV A`, `V oxNet`, `a3.7%`, `ten- sors`); evidence_text keeps these verbatim, and `text.find(evidence_text) == char_start` passes on the raw substring.

## Figure/table items (2)

| claim_id | slug | table | page | screenshot |
|---|---|---|---:|---|
| v33:ft:gaussian-splatting:01 | gaussian-splatting | Table 1 (quantitative evaluation, three datasets) | 8 | figure_table/gaussian-splatting_p8.png |
| v33:ft:llava-visual-instruction:01 | llava-visual-instruction | Table 4 (LLaVA-Bench COCO ablation over training data) | 7 | figure_table/llava-visual-instruction_p7.png |

Both items have `claim_text = null`; evidence_text is the verbatim extracted table row block from the txt; page screenshots rendered from the local PDF with pymupdf at 2× zoom.

## Self-check results (local validation)

- Total 60 = V 33 / natural 13 / hardcase 14; six hardcase types exact: scope_widen 3, alias_swap 2, alias_control 2, number_swap 3, caption_or_mechanism 2, trade_off_or_condition 2.
- `text.find(evidence_text) == char_start`; `char_end == char_start + len(evidence_text)`; excerpt recomputed from the ±250/±350 window and matched; context_before / context_sentence / context_after are verbatim substrings of the txt.
- V: normalized claim_text equals normalized evidence_text; every V record has ≥15 whitespace words (minimum 15); `verbatim=true`, `identity_reason=verbatim_identity`, `report_mode=extractive`.
- claim_id unique under `v33:<v|n|h>:<slug>:NN`; evidence_id recomputed as `e_v33_` + sha256(claim_id + U+001F + normalize(evidence_text))[:12]; all evidence_id values unique.
- report_index continuous per (slug, layer); normalized claim_text unique within the B draft.
- Overlap against old packets (p3c_expand/dev-83, heldout_v2, heldout_v3): claim 0 matches, evidence 0 matches; cross-author check vs A and C drafts: claim 0, evidence 0; evidence_id / claim_id unique across all three drafts (180/180).
- Both screenshots exist and contain the target table; figure evidence spans found verbatim in txt; `claim_text=null`.
- Key/secret pattern scan on the new JSONL and figure JSON: 0 hits. Seeds, text, pdfs, and the `p3c_heldout_v3` directory were not modified; no packet.json, blind sheet, or assembled summary was generated; no git commit performed.

### Self-check script output

```
== counts ==
total: 60
layers: {'V': 33, 'N': 27}
slices: {'text_verbatim': 33, 'natural': 13, 'hardcase': 14}
hardcase: {'scope_widen': 3, 'alias_swap': 2, 'number_swap': 3, 'trade_off_or_condition': 2, 'caption_or_mechanism': 2, 'alias_control': 2}

== figure_table ==
v33:ft:gaussian-splatting:01 gaussian-splatting docs/evaluation/p3c_heldout_v33/figure_table/gaussian-splatting_p8.png exists= True claim_text= None
v33:ft:llava-visual-instruction:01 llava-visual-instruction docs/evaluation/p3c_heldout_v33/figure_table/llava-visual-instruction_p7.png exists= True claim_text= None

== secret scan ==
secret hits: []

== per-slug ==
gaussian-splatting 15 {'V': 8, 'N': 7} {'text_verbatim': 8, 'natural': 3, 'hardcase': 4} {'scope_widen': 1, 'alias_control': 1, 'number_swap': 1, 'trade_off_or_condition': 1}
llava-visual-instruction 14 {'V': 8, 'N': 6} {'text_verbatim': 8, 'natural': 3, 'hardcase': 3} {'alias_control': 1, 'number_swap': 1, 'caption_or_mechanism': 1}
pointnet-point-sets 17 {'V': 9, 'N': 8} {'text_verbatim': 9, 'natural': 4, 'hardcase': 4} {'scope_widen': 1, 'alias_swap': 1, 'number_swap': 1, 'trade_off_or_condition': 1}
timesnet-time-series 14 {'V': 8, 'N': 6} {'text_verbatim': 8, 'natural': 3, 'hardcase': 3} {'scope_widen': 1, 'alias_swap': 1, 'caption_or_mechanism': 1}

== RESULT ==
ALL CHECKS PASSED
```

## Files (absolute paths)

- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_b_claims.jsonl` (60 lines)
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_b_figure_table.json` (2 items)
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_b_notes.md`
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\figure_table\gaussian-splatting_p8.png`
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\figure_table\llava-visual-instruction_p7.png`
