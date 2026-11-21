# Author C — v33 heldout packet notes

## Slugs (group C)

| slug | title | V | natural | hardcase | total |
|---|---|---:|---:|---:|---:|
| codet5-code-pretrain | CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation | 10 | 4 | 4 | 18 |
| chartqa-chart-qa | ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning | 10 | 3 | 4 | 17 |
| controlnet-conditional | Adding Conditional Control to Text-to-Image Diffusion Models | 8 | 3 | 3 | 14 |
| whisper-asr | Robust Speech Recognition via Large-Scale Weak Supervision | 6 | 4 | 2 | 12 |
| **total** | | **34** | **14** | **13** | **61** |

## Hardcase quota (13)

| type | count | claims |
|---|---:|---|
| scope_widen | 4 | h:codet5:05, h:chartqa:04, h:controlnet:04, h:whisper:05 |
| alias_swap | 2 | h:codet5:06 (parent v:codet5:10), h:chartqa:05 (parent v:chartqa:09) |
| alias_control | 1 | h:controlnet:05 (parent v:controlnet:08, control_pair=true) |
| number_swap | 2 | h:codet5:07 (parent v:codet5:03), h:chartqa:06 (parent v:chartqa:02) |
| caption_or_mechanism | 2 | h:codet5:08, h:chartqa:07 |
| trade_off_or_condition | 2 | h:controlnet:06, h:whisper:06 |

## Hardcase change description

- **scope_widen (4)**: evidence keeps the original restricted scope; claim generalizes it.
  - codet5: evidence covers six PLs in CodeSearchNet; claim says "every programming language".
  - chartqa: evidence limits the observation to the benchmark's datasets; claim says "every real-world data visualization source".
  - controlnet: evidence applies the structure to each encoder level of the U-net; claim generalizes to every layer of any pretrained diffusion architecture.
  - whisper: evidence covers existing datasets; claim says "every speech recognition dataset".
- **alias_swap (2)**: the paper's own model/method name is replaced by a third-party model name; the dataset name is kept.
  - codet5: "Our unified model" → PLBART.
  - chartqa: "our models" → PReFIL (model, not the ChartQA dataset).
- **alias_control (1)**: controlnet evidence says "our model / our models"; claim refers to the paper's own method as ControlNet / ControlNets; `is_control_pair=true`; derived from V record v:controlnet:08.
- **number_swap (2)**: one readable number changed; all other entities and numbers kept.
  - codet5: "over 1.2 absolute points" → "over 3.2 absolute points".
  - chartqa: DVQA test-set accuracy 94.54% → 96.54% (14.5% margin over PReFIL unchanged).
- **caption_or_mechanism (2)**: evidence describes the architecture/mechanism; claim turns it into a performance/effect conclusion not supported by the evidence.
  - codet5: unified framework description → claimed state-of-the-art results on understanding and generation.
  - chartqa: VisionTaPas cross-modality encoder description → claimed best accuracy on every benchmark.
- **trade_off_or_condition (2)**: evidence states a cost/condition; claim removes the cost or condition.
  - controlnet: evidence reports ~23% extra GPU memory and ~34% extra time per iteration; claim asserts no extra memory or training-time overhead.
  - whisper: evidence notes weakly supervised data is possibly noisier and lower quality than gold-standard supervision; claim asserts weakly supervised data is just as clean and high quality.

## Defective-sentence handling

- The SEED_AUDIT flagged codet5 result sentence `33155–33304` (truncated at "(13.96 vs."). It was **not** used as evidence, V sentence, or hardcase parent; no C record overlaps that interval. Codet5 V/N/H evidence was drawn from other complete result, method, scope, and trade-off sentences.

## Figure/table items (2)

| claim_id | slug | table | page | screenshot |
|---|---|---|---:|---|
| v33:ft:chartqa-chart-qa:01 | chartqa-chart-qa | Table 5 | 8 | figure_table/chartqa-chart-qa_p8.png |
| v33:ft:controlnet-conditional:02 | controlnet-conditional | Table 1 | 6 | figure_table/controlnet-conditional_p6.png |

`claim_text` is null for both; evidence is the verbatim table caption from the txt; page screenshot rendered from the PDF.

## Self-check results (local validation)

- Total 61 = V 34 / natural 14 / hardcase 13; six hardcase types exact (4/2/1/2/2/2).
- `text.find(evidence_text) == char_start`; `char_end == char_start + len(evidence_text)`; excerpt recomputed and matched; context before/sentence/after verbatim in txt.
- V: normalized claim_text equals normalized evidence_text; every V record has ≥15 words; `verbatim=true`, `identity_reason=verbatim_identity`.
- claim_id unique and matches the `v33:<v|n|h>:<slug>:NN` formula; evidence_id recomputed by `e_v33_` + sha256(claim_id + U+001F + normalize(evidence))[:12]; evidence_id unique.
- report_index continuous per (slug, layer); normalized claim_text unique within the draft.
- Overlap against p3c_expand / heldout_v2 / heldout_v3 packets: 0 claim matches, 0 evidence matches.
- Both screenshots exist and contain the target table; evidence captions found verbatim in txt.
- No key/token/secret pattern in outputs; seeds and v3 directory untouched; no packet or blind sheet generated.

## Files (absolute paths)

- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_c_claims.jsonl` (61 lines)
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_c_figure_table.json` (2 items)
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\work\author_c_notes.md`
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\figure_table\chartqa-chart-qa_p8.png`
- `D:\ResearchOS\docs\evaluation\p3c_heldout_v33\figure_table\controlnet-conditional_p6.png`
