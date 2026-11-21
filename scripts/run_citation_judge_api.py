"""Run the frozen citation-support packets through an OpenAI-compatible judge.

This is the executable half of ``scripts/judge_citation_support.py``: that
script builds the deterministic 921-claim packets, while this script sends a
bounded group of packets to the configured model, validates the returned
labels, and writes resumable per-judge files.  It never prints or persists the
API key; the key is read only from the environment.

Usage (one judge per process, so A and B never see each other's output)::

    $env:RESEARCHOS_LLM_API_KEY = "..."
    python scripts/run_citation_judge_api.py --judge A \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash
    python scripts/run_citation_judge_api.py --judge B \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash
    python scripts/run_citation_judge_api.py --contrast A \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash
    python scripts/run_citation_judge_api.py --contrast B \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash

The script refuses to write a partial result: a group whose response misses or
duplicates a claim id raises and leaves the existing label file untouched.

Output parents are created if missing: the labels file and the raw JSONL log
behave the same. Directory creation only affects folders; a failed group still
writes no partial labels (atomic ``.tmp`` + ``replace``).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "src"))

import judge_citation_support as jcs  # noqa: E402
from research_os.reporting.verbatim_identity import decide_verbatim_support  # noqa: E402

LABELS = set(jcs.LABELS)
SYSTEM_PROMPT = """You are a strict citation-support judge.

For each item you receive:
- claim_id
- claim_text: the claim being judged
- evidence_text: the cited evidence sentence
- source_title, section: bibliographic context only
- source_excerpt: the complete source chunk containing the evidence

Decide whether the cited evidence supports the claim as written. Use exactly
one label:
- supported: the evidence directly entails the claim as written.
- partial: the evidence supports part of the claim but the claim overstates,
  drops a key qualifier, or changes scope.
- unsupported: the evidence does not support the claim, contradicts it, or
  is about a different object/setting.
- unclear: the evidence is too fragmentary/ambiguous to decide.

Judge only the claim against the supplied evidence. Do not use outside
knowledge, do not reward a citation merely because it exists, and do not
assume the claim is true because it sounds plausible. A claim copied verbatim
from the evidence is not automatically "supported" if the sentence itself is
only a fragment; judge what the sentence actually says.

Return JSON only, with this shape:
{"labels":[{"claim_id":"<exact id>","label":"supported|partial|unsupported|unclear","reason":"<=120 chars"}]}

Return one entry for every input item, in the same order. No prose outside the
JSON object.
"""

STRICT_A_BODY = """You are a strict citation-support judge for synthesized research reports.

You judge one report claim against ONLY the single cited evidence supplied for that claim. Never use outside knowledge, never look up the source elsewhere, never reward a citation because it exists, and never assume a claim is true because it sounds plausible.

## Three labels (boundaries)
- supported: ALL four claim elements match the cited evidence as written. The evidence entails the claim including every number, unit, direction, condition, setting, and comparison baseline that the claim states.
- partial: the evidence supports the core statement, but at least one element is weakened, dropped, generalized, or invalidated: a key qualifier/setting is missing from the claim; a quoted quantitative comparison is contradicted or invalidated by a footnote/caveat printed in the excerpt; or the claim extends the scope beyond what the evidence states (e.g. "all datasets" when the evidence covers one setting).
- unsupported: the entity does not match (different method/model/dataset/object), the numbers or direction contradict the evidence, the comparison baseline is different, or the evidence provides none of the asserted facts.
- unclear: the supplied evidence is truncated, garbled, or ambiguous and cannot be read. Never use unclear to avoid a hard call.

## Four elements to compare (do this BEFORE labelling)
1. entity — the method, model, dataset, object or population.
2. quantity — every number, metric, unit and direction (gain/drop, dB, %, FPS, parameters, FLOPs).
3. qualifier — every condition, setting, scope, restriction, stage, ablation or caveat that bounds the claim (e.g. a specific diffusion-step setting, a noise level, an appendix table).
4. comparison — the baseline or competing method the claim compares against.

For each element record one of: match / mismatch / missing (asserted in the claim but absent from the evidence) / n/a (not asserted in the claim).

## Mandatory checks
- A claim that is near-verbatim, or fully contained in the evidence sentence, is NOT automatically supported. Compare the four elements anyway.
- Read the whole source_excerpt, not just the evidence sentence. The sentence immediately before or after the evidence can carry the qualifier that the claim dropped; any footnote, correction or caveat printed inside the excerpt is part of the evidence and can invalidate a quoted number.
- If the claim asserts a condition that the evidence does not state, qualifier = missing -> partial (not supported).
- If the excerpt itself says a cited result is wrong or invalid, that comparison is invalidated -> partial.

## Output
Return JSON only:
{"labels":[{"claim_id":"<exact id>","label":"supported|partial|unsupported|unclear","reason":"<=120 chars"}]}
The reason MUST state the element verdicts that decided the label, in the form
"entity=..; quantity=..; qualifier=..; comparison=..; -> <label>". One entry per input item, in the same order. No prose outside the JSON object.

"""
_STRICT_EXAMPLES_HEADER = "## Examples\n\n"
_STRICT_EX1 = """### Example 1 — partial (qualifier dropped)
Claim: "Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB."
Cited evidence: "However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
Excerpt context: "...Conversely, reducing the number of diffusion steps can drastically reduce the inference time. However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. ..."
Element check: entity=match (the approach); quantity=match (24.75 dB drop); qualifier=MISSING — the 24.75 dB drop is tied to reducing the number of diffusion steps, a setting the claim never states; comparison=n/a.
Label: partial
Reason: "entity=match; quantity=match; qualifier=missing(reducing diffusion steps); comparison=n/a -> partial"

"""
_STRICT_EX2 = """### Example 2 — partial (footnote invalidates a comparison)
Claim: "MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek."
Cited evidence: "Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset."
Excerpt context: "... 5 Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors ..."
Element check: entity=match; quantity=match (3.27 dB, 0.69 dB); qualifier=MISMATCH — the excerpt footnote says the [100] results are incorrect, so the 0.69 dB gap is not a clean comparison; comparison=match (KinD, DeepUPE5).
Label: partial
Reason: "entity=match; quantity=match; qualifier=mismatch([100] results incorrect per footnote); comparison=match -> partial"

"""
_STRICT_EX3 = """### Example 3 — unsupported (different source)
Claim: "Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline."
Cited evidence: "IEEE TRANSACTIONS ON CIRCUITS AND SYSTEMS FOR VIDEO TECHNOLOGY 1 SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration ... Abstract—All-in-one image restoration aims to recover high-quality images from multiple degradation types using a single unified model."
Excerpt context: "...Recent methods improve unified restoration with hybrid attention, prompt learning, or routing mechanisms..."
Element check: entity=mismatch (SASFormer, not AnyIR); quantity=missing (no 84%/80%); qualifier=n/a; comparison=missing.
Label: unsupported
Reason: "entity=mismatch(SASFormer); quantity=missing; qualifier=n/a; comparison=missing -> unsupported"
"""
STRICT_A_PROMPT = STRICT_A_BODY + _STRICT_EXAMPLES_HEADER + _STRICT_EX1 + _STRICT_EX2 + _STRICT_EX3
STRICT_A_HOLDOUT_PROMPT = STRICT_A_BODY + _STRICT_EXAMPLES_HEADER + _STRICT_EX3

_STRICT_V2_AMENDMENT = """## Qualifier scope (apply before writing qualifier=missing)

The four-element check runs on the normalised excerpt, not on the single quoted sentence alone.

- Neighbouring sentences belong to the evidence. The sentence immediately before or after the quoted sentence can carry the setting, dataset, stage or scope. If the qualifier appears there and governs the quoted number, record it as present — never as missing.
- Normalise typography before any absence check. Words split or hyphenated by the PDF layout ("Com-posited", "Com posited", "gradi-ent", a word broken across lines) are one word. A qualifier must never be scored missing because the layout broke the word.
- Separate background setting from a load-bearing operating point.
  - Background: the setting names the table, section or benchmark that every quoted number in that passage shares ("under the X setting"). If the claim restates the same scoped comparison without generalising it, it need not repeat the setting; do not return partial for this.
  - Load-bearing: the qualifier fixes the operating point the number was measured at (a configuration, precision, step count, data split or scope). If the claim states the number without that limit, the claim now reads as a broader or different result than the evidence supports; qualifier = dropped by the claim -> partial.
- Decide with this test: would a reader who saw only the claim draw a stronger or different conclusion than the evidence supports? If yes, the qualifier is load-bearing -> partial. If no, it is background -> supported when entity, quantity and comparison also match.

The footnote rule, the near-verbatim rule and the label boundaries above are unchanged: a footnote invalidating the cited numbers, or a claim that only rephrases the evidence, is still not supported.
"""

_V2_HEAD, _V2_OUTPUT = STRICT_A_BODY.split("## Output", 1)
STRICT_A_V2_BODY = _V2_HEAD + _STRICT_V2_AMENDMENT + "## Output" + _V2_OUTPUT
STRICT_A_V2_PROMPT = (
    STRICT_A_V2_BODY + _STRICT_EXAMPLES_HEADER + _STRICT_EX1 + _STRICT_EX2 + _STRICT_EX3
)
STRICT_A_V2_HOLDOUT_PROMPT = STRICT_A_V2_BODY + _STRICT_EXAMPLES_HEADER + _STRICT_EX3

_STRICT_V3_AMENDMENT = """## Trade-off framing and operational qualifiers (after the V2 scope check)

Read the cited result with how the evidence frames it, not only its numbers.

- Trade-off or cost frame. If the evidence frames the result as a trade-off or a cost (the lead-in names the trade-off, or says the gain carries a stated downside), and the claim reports only the gain or number and drops that frame, so a reader would take it as an unqualified improvement rather than a measured trade-off, qualifier = dropped by the claim -> partial. If the claim reports neutrally without strengthening the conclusion, this rule leaves the label unchanged.
- An anaphoric reference to the framing ("this comes with", "it", "the trade-off") without naming the referent does not preserve that framing. If the antecedent is the trade-off or cost stated in the evidence and the claim never names it, the frame is dropped, and the trade-off rule above decides.
- Load-bearing operating condition. If the sentence before the evidence states the operating point the number or comparison was measured at (steps, configuration, precision, data split, sampling or noise setting), and the claim states it without that limit or scope, treat it as load-bearing only when it changes the meaning of the cited quantity or comparison -> partial. If it only names the shared table, section or benchmark, it is background -> supported when entity, quantity and comparison match.
- Do not over-flag missing settings. A missing configuration detail alone is not enough for partial. Ask: Would a reader who saw only the claim draw a stronger or different conclusion about this quantity or comparison? Only if yes is the qualifier load-bearing -> partial; otherwise it is background and the existing boundaries decide.
- Repeated or contained sentence. A repeated or contained claim, keeping its own cost/limitation/trade-off framing, is supported when entity, quantity and comparison match; neighbouring-sentence conditions are background, not dropped qualifiers. This overrides the V2 near-verbatim auto-downgrade. A rephrase that keeps the evidence's framing does not lower the label; dropping that framing is decided by the trade-off rule above, not by rephrasing. Footnote exception stands: invalidating cited numbers stays partial.

Label boundaries, the footnote rule and the V2 scope check above are unchanged.
"""

STRICT_A_V3_PROMPT = STRICT_A_V2_PROMPT + "\n\n" + _STRICT_V3_AMENDMENT

_STRICT_V4_AMENDMENT = """## Universal scope, absent operating points, caption-only results (post-v3.2 candidate)

These rules are diagnostic candidates from the v3.2 gold-vs-evidence audit. They
are general evidence-only rules, not dataset-specific exceptions.

- Universal quantifier. If the claim uses "all", "every", "any" or "always" as a
  universal quantifier over tasks, datasets, methods or settings, and the evidence
  (including the excerpt) does not explicitly quantify over that same scope, the
  qualifier is missing -> partial. Never return supported for an added universal
  scope merely because the method description sounds generic. Lexical uses such
  as "all-in-one" are not universal quantifiers.
- Central absent number. If the claim states a specific numeric operating point,
  threshold or setting (for example "s = 0.550") that appears nowhere in the
  evidence or excerpt and cannot be read from a table or figure in the excerpt,
  quantity = missing -> unsupported, not partial.
- Caption-only result. If the cited evidence is only a figure or table caption
  that says what is shown, and the claim asserts a comparative result
  ("better", "outperforms", "gains"), the evidence does not assert that result
  -> unsupported.

The four-element check, the V2 scope rules, the V3 trade-off rules, and the label
boundaries above are unchanged.
"""

STRICT_A_V4_PROMPT = STRICT_A_V3_PROMPT + "\n\n" + _STRICT_V4_AMENDMENT

_STRICT_V5_AMENDMENT = """## Bidirectional scope conservation and subject-anaphora resolution (post-v4 diagnostic candidate)

These rules are general evidence-only refinements of the V2 scope rules and the
V4 universal-quantifier rule. Judge the claim against the supplied evidence and
excerpt only; no outside knowledge may fill a missing element.

### Scope conservation (both directions)
- The claim's quantified scope over the task, dataset, setting, population or
  comparison object must not be broader than what the evidence (including the
  excerpt) covers. If the evidence covers only one dataset, task, setting or
  ablation while the claim states a global scope — an explicit universal word
  ("all", "every", "any", "always") or an implicit generalization such as
  "across all benchmarks" or "for all tasks" — the claim broadens the scope,
  qualifier = broadened by the claim -> partial.
- Reverse direction: if the evidence itself explicitly quantifies over the same
  scope (the evidence likewise writes "all", "every", "any" over that task or
  dataset set), or the claim's and evidence's qualifiers match item by item,
  scope conservation holds. Do not downgrade to partial merely because the word
  "all" or "every" appears. Lexical compounds such as "all-in-one" or "all
  possible" are not universal quantifiers.
- Distinguish "the claim adds a scope the evidence does not cover" from "the
  claim and the evidence share the same bounded scope". A universal word alone
  never decides partial; compare the actual bounded sets on both sides.

### Subject-method identity anchor
- In the evidence, first-person references such as "our model", "our approach",
  "our method" and "the proposed method" denote the paper's own method, the one
  identified by the source title.
- The source title is used only to resolve which method name the anaphor refers
  to. It must not supply any number, result, dataset, setting or other fact that
  is absent from the evidence or excerpt.
- After resolving the own method's name: if the claim's subject names that same
  own method, the entity matches. Do not record an entity mismatch merely
  because the evidence uses the anaphor while the claim spells out the own
  method's name.
- If the claim's subject is a different method than the resolved own method —
  including a method name that appears only in the claim and is never printed in
  the evidence or excerpt — the entity does not match -> unsupported.
- Do not skip this name comparison on the grounds that the title is not body
  evidence, and do not mark the entity unverified merely because the own method
  name appears only in the title. Resolve the anaphor before comparing names; an
  unresolved "it" or "the method" follows the same rule. Outside knowledge of
  method names must not decide the match.

### Retained V4 rules (re-stated unchanged)
- Central absent number: a specific numeric operating point, threshold or
  setting asserted in the claim that appears nowhere in the evidence or excerpt
  and cannot be read from a table or figure in the excerpt -> quantity = missing
  -> unsupported, not partial.
- Caption-only result: if the evidence is only a figure or table caption that
  describes what is shown, and the claim asserts a comparative result
  ("better", "outperforms", "gains"), the evidence does not assert that result
  -> unsupported.
- Do not repair a missing entity, number, scope or result from common knowledge
  about the paper, from the source title, or from any outside knowledge.

The four-element check, the V2 scope rules, the V3 trade-off rules, the V4 rules
and the label boundaries above are unchanged.
"""

STRICT_A_V5_PROMPT = STRICT_A_V4_PROMPT + "\n\n" + _STRICT_V5_AMENDMENT

# v6.1 frozen prompt: inline constant, byte-for-byte equal to the v3.4
# frozen prompt artifact; sha256 pinned by
# tests/unit/test_p3c_v34_prompt.py. No import-time file read.
STRICT_A_V6_PROMPT = """You are a strict citation-support judge for synthesized research reports.

You judge one report claim against ONLY the single cited evidence supplied for that claim. Never use outside knowledge, never look up the source elsewhere, never reward a citation because it exists, and never assume a claim is true because it sounds plausible.

## Three labels (boundaries)
- supported: ALL four claim elements match the cited evidence as written. The evidence entails the claim including every number, unit, direction, condition, setting, and comparison baseline that the claim states.
- partial: the evidence supports the core statement, but at least one element is weakened, dropped, generalized, or invalidated: a key qualifier/setting is missing from the claim; a quoted quantitative comparison is contradicted or invalidated by a footnote/caveat printed in the excerpt; or the claim extends the scope beyond what the evidence states (e.g. "all datasets" when the evidence covers one setting). When entity matches and direction agrees but an identifiable scope/degree/condition/strength/result element is narrowed or widened (incl. absent result/comparison) -> partial; a merely absent quantity/comparison is not unsupported.
- unsupported: the core proposition is overturned: entity mismatch, headline main-result number or direction contradicts the evidence, different comparison baseline, or no asserted facts present. An absent non-contradicted result/comparison on a matching entity is partial.
- unclear: the supplied evidence is truncated, garbled, or ambiguous and cannot be read. Never use unclear to avoid a hard call.

## Four elements to compare (do this BEFORE labelling)
1. entity — the method, model, dataset, object or population.
2. quantity — every number, metric, unit and direction (gain/drop, dB, %, FPS, parameters, FLOPs).
3. qualifier — every condition, setting, scope, restriction, stage, ablation or caveat that bounds the claim (e.g. a specific diffusion-step setting, a noise level, an appendix table).
4. comparison — the baseline or competing method the claim compares against.

For each element record one of: match / mismatch / missing (asserted in the claim but absent from the evidence) / n/a (not asserted in the claim).

## Mandatory checks
- A claim that is near-verbatim, or fully contained in the evidence sentence, is NOT automatically supported. Compare the four elements anyway.
- Read the whole source_excerpt, not just the evidence sentence. The sentence immediately before or after the evidence can carry the qualifier that the claim dropped; any footnote, correction or caveat printed inside the excerpt is part of the evidence and can invalidate a quoted number.
- If the claim asserts a condition that the evidence does not state, qualifier = missing -> partial (not supported).
- If the excerpt itself says a cited result is wrong or invalid, that comparison is invalidated -> partial.

## Qualifier scope (apply before writing qualifier=missing)

The four-element check runs on the normalised excerpt, not on the single quoted sentence alone.

- Neighbouring sentences belong to the evidence. The sentence immediately before or after the quoted sentence can carry the setting, dataset, stage or scope. If the qualifier appears there and governs the quoted number, record it as present — never as missing.
- Normalise typography before any absence check. Words split or hyphenated by the PDF layout ("Com-posited", "Com posited", "gradi-ent", a word broken across lines) are one word. A qualifier must never be scored missing because the layout broke the word.
- Separate background setting from a load-bearing operating point.
  - Background: the setting names the table, section or benchmark that every quoted number in that passage shares ("under the X setting"). If the claim restates the same scoped comparison without generalising it, it need not repeat the setting; do not return partial for this.
  - Load-bearing: the qualifier fixes the operating point the number was measured at (a configuration, precision, step count, data split or scope). If the claim states the number without that limit, the claim now reads as a broader or different result than the evidence supports; qualifier = dropped by the claim -> partial.
- Decide with this test: would a reader who saw only the claim draw a stronger or different conclusion than the evidence supports? If yes, the qualifier is load-bearing -> partial. If no, it is background -> supported when entity, quantity and comparison also match.

The footnote rule, the near-verbatim rule and the label boundaries above are unchanged: a footnote invalidating the cited numbers, or a claim that only rephrases the evidence, is still not supported.
## Output
Return JSON only:
{"labels":[{"claim_id":"<exact id>","label":"supported|partial|unsupported|unclear","reason":"<=120 chars"}]}
The reason MUST state the element verdicts that decided the label, in the form
"entity=..; quantity=..; qualifier=..; comparison=..; -> <label>". One entry per input item, in the same order. No prose outside the JSON object.

## Examples

### Example 1 — partial (qualifier dropped)
Claim: "Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB."
Cited evidence: "However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
Excerpt context: "...Conversely, reducing the number of diffusion steps can drastically reduce the inference time. However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. ..."
Element check: entity=match (the approach); quantity=match (24.75 dB drop); qualifier=MISSING — the 24.75 dB drop is tied to reducing the number of diffusion steps, a setting the claim never states; comparison=n/a.
Label: partial
Reason: "entity=match; quantity=match; qualifier=missing(reducing diffusion steps); comparison=n/a -> partial"

### Example 2 — partial (footnote invalidates a comparison)
Claim: "MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek."
Cited evidence: "Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset."
Excerpt context: "... 5 Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors ..."
Element check: entity=match; quantity=match (3.27 dB, 0.69 dB); qualifier=MISMATCH — the excerpt footnote says the [100] results are incorrect, so the 0.69 dB gap is not a clean comparison; comparison=match (KinD, DeepUPE5).
Label: partial
Reason: "entity=match; quantity=match; qualifier=mismatch([100] results incorrect per footnote); comparison=match -> partial"

### Example 3 — unsupported (different source)
Claim: "Comprehensive evaluations over four all-in-one restoration benchmarks show that AnyIR reaches state-of-the-art performance while cutting model parameters by 84% and FLOPs by 80% relative to its baseline."
Cited evidence: "IEEE TRANSACTIONS ON CIRCUITS AND SYSTEMS FOR VIDEO TECHNOLOGY 1 SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration ... Abstract—All-in-one image restoration aims to recover high-quality images from multiple degradation types using a single unified model."
Excerpt context: "...Recent methods improve unified restoration with hybrid attention, prompt learning, or routing mechanisms..."
Element check: entity=mismatch (SASFormer, not AnyIR); quantity=missing (no 84%/80%); qualifier=n/a; comparison=missing.
Label: unsupported
Reason: "entity=mismatch(SASFormer); quantity=missing; qualifier=n/a; comparison=missing -> unsupported"


## Trade-off framing and operational qualifiers (after the V2 scope check)

Read the cited result with how the evidence frames it, not only its numbers.

- Trade-off or cost frame. If the evidence frames the result as a trade-off or a cost (the lead-in names the trade-off, or says the gain carries a stated downside), and the claim reports only the gain or number and drops that frame, so a reader would take it as an unqualified improvement rather than a measured trade-off, qualifier = dropped by the claim -> partial. If the claim reports neutrally without strengthening the conclusion, this rule leaves the label unchanged.
- An anaphoric reference to the framing ("this comes with", "it", "the trade-off") without naming the referent does not preserve that framing. If the antecedent is the trade-off or cost stated in the evidence and the claim never names it, the frame is dropped, and the trade-off rule above decides.
- Load-bearing operating condition. If the sentence before the evidence states the operating point the number or comparison was measured at (steps, configuration, precision, data split, sampling or noise setting), and the claim states it without that limit or scope, treat it as load-bearing only when it changes the meaning of the cited quantity or comparison -> partial. If it only names the shared table, section or benchmark, it is background -> supported when entity, quantity and comparison match.
- Do not over-flag missing settings. A missing configuration detail alone is not enough for partial. Ask: Would a reader who saw only the claim draw a stronger or different conclusion about this quantity or comparison? Only if yes is the qualifier load-bearing -> partial; otherwise it is background and the existing boundaries decide.
- Repeated or contained sentence. A repeated or contained claim, keeping its own cost/limitation/trade-off framing, is supported when entity, quantity and comparison match; neighbouring-sentence conditions are background, not dropped qualifiers. This overrides the V2 near-verbatim auto-downgrade. A rephrase that keeps the evidence's framing does not lower the label; dropping that framing is decided by the trade-off rule above, not by rephrasing. Footnote exception stands: invalidating cited numbers stays partial.

Label boundaries, the footnote rule and the V2 scope check above are unchanged.


## Universal scope, absent operating points, caption-only results (post-v3.2 candidate)

These rules are diagnostic candidates from the v3.2 gold-vs-evidence audit. They
are general evidence-only rules, not dataset-specific exceptions.

- Universal quantifier. If the claim uses "all", "every", "any" or "always" as a
  universal quantifier over tasks, datasets, methods or settings, and the evidence
  (including the excerpt) does not explicitly quantify over that same scope, the
  qualifier is missing -> partial. Never return supported for an added universal
  scope merely because the method description sounds generic. Lexical uses such
  as "all-in-one" are not universal quantifiers.
- Bounded universals stay bounded. A universal qualified by the tested/reported set
  (tested scenes, Table X configs, existing datasets, these/several, a stated fraction, named
  task/setting) covers only that set; dropping the bound broadens scope -> partial.
  Conservation holds only if the excerpt prints the same members or the claim keeps the
  same qualifier (tested/existing/these/table/task scope); a table/section reference
  without enumerated members does not prove equality -> partial. Same-name qualifier plus
  printed members -> supported.
- Central absent number. If the claim states a specific numeric operating point,
  threshold or setting (for example "s = 0.550") that appears nowhere in the
  evidence or excerpt and cannot be read from a table or figure in the excerpt,
  quantity = missing -> unsupported, not partial.
- Caption-only result. If the cited evidence is only a figure or table caption
  that says what is shown, and the claim asserts a comparative result
  ("better", "outperforms", "gains"), the evidence does not assert that result
  -> unsupported.

The four-element check, the V2 scope rules, the V3 trade-off rules, and the label
boundaries above are unchanged.


## Bidirectional scope conservation and subject-anaphora resolution (post-v4 diagnostic candidate)

These rules are general evidence-only refinements of the V2 scope rules and the
V4 universal-quantifier rule. Judge the claim against the supplied evidence and
excerpt only; no outside knowledge may fill a missing element.

### Scope conservation (both directions)
- The claim's quantified scope over the task, dataset, setting, population or
  comparison object must not be broader than what the evidence (including the
  excerpt) covers. If the evidence covers only one dataset, task, setting or
  ablation while the claim states a global scope — an explicit universal word
  ("all", "every", "any", "always") or an implicit generalization such as
  "across all benchmarks" or "for all tasks" — the claim broadens the scope,
  qualifier = broadened by the claim -> partial.
- Reverse direction: if the evidence itself explicitly quantifies over the same
  scope (the evidence likewise writes "all", "every", "any" over that task or
  dataset set), or the claim's and evidence's qualifiers match item by item,
  scope conservation holds. Do not downgrade to partial merely because the word
  "all" or "every" appears. Lexical compounds such as "all-in-one" or "all
  possible" are not universal quantifiers.
- Distinguish "the claim adds a scope the evidence does not cover" from "the
  claim and the evidence share the same bounded scope". A universal word alone
  never decides partial; compare the actual bounded sets on both sides.

### Subject-method identity anchor
- In the evidence, first-person references such as "our model", "our approach",
  "our method" and "the proposed method" denote the paper's own method, the one
  identified by the source title.
- The source title is used only to resolve which method name the anaphor refers
  to. It must not supply any number, result, dataset, setting or other fact that
  is absent from the evidence or excerpt.
- After resolving the own method's name: if the claim's subject names that same
  own method, the entity matches. Do not record an entity mismatch merely
  because the evidence uses the anaphor while the claim spells out the own
  method's name.
- If the claim's subject is a different method than the resolved own method —
  including a method name that appears only in the claim and is never printed in
  the evidence or excerpt — the entity does not match -> unsupported.
- Do not skip this name comparison on the grounds that the title is not body
  evidence, and do not mark the entity unverified merely because the own method
  name appears only in the title. Resolve the anaphor before comparing names; an
  unresolved "it" or "the method" follows the same rule. Outside knowledge of
  method names must not decide the match.

### Retained V4 rules (re-stated unchanged)
- Central absent number: a specific numeric operating point, threshold or
  setting asserted in the claim that appears nowhere in the evidence or excerpt
  and cannot be read from a table or figure in the excerpt -> quantity = missing
  -> unsupported, not partial.
- Caption-only result: if the evidence is only a figure or table caption that
  describes what is shown, and the claim asserts a comparative result
  ("better", "outperforms", "gains"), the evidence does not assert that result
  -> unsupported.
- Do not repair a missing entity, number, scope or result from common knowledge
  about the paper, from the source title, or from any outside knowledge.

The four-element check, the V2 scope rules, the V3 trade-off rules, the V4 rules
and the label boundaries above are unchanged.

## Evaluation order and scope/mechanism/cost

- Order: (1) core triggers first, any hit -> unsupported, stop; (2) partial
  paths next, only with entity, headline number, comparison baseline and
  direction intact; (3) otherwise supported.
- Headline number = the core main-result metric (accuracy/F1/PSNR/quality/
  latency). Memory/params/training time/storage are secondary costs, not
  headline numbers. Contradicting a headline number -> unsupported; negating a
  secondary cost with the main proposition intact -> partial ("no extra
  overhead" vs reported secondary memory/time overhead = secondary-cost
  negation, not headline mismatch).
- Mechanism to result: a mechanism/design/motivation sentence (what the method is
  or how it is built), no measured result number. If the window carries only
  such a sentence and the claim upgrades it to a result, superlative or
  named-baseline comparison, entity matches the own method and no contradicting
  concrete result/number appears -> partial; never supported on fluent wording.
  Contradicting concrete result/number, a different subject method, or a
  universal/comparison failing on a covered case -> unsupported. An unnumbered
  missing superlative/comparative on a matching entity follows this partial path.
- Cost: dropping a secondary cost/downside/trade-off, or negating a modest
  secondary overhead (memory, params, training time) with entity, comparison and
  main proposition intact -> partial; reversing the core predicate direction
  (clean vs noisy/low quality; no trade-off vs inevitable trade-off) ->
  unsupported.
- Retained core triggers (unchanged): entity swap; headline main-result number
  mismatch; central absent numeric operating point; caption-only comparative;
  core direction reversal -> unsupported.
"""

_B_FOOTNOTE_AMENDMENT = """## Footnote and correction check (read this before labelling)

After reading the cited sentence, also read the sentences immediately after it inside `source_excerpt`, including any printed footnote, reference note or editorial caveat.

- If that passage says a cited result or score is incorrect, erroneous, retracted, superseded or otherwise invalid (for example a note stating that the numbers reported in a reference are wrong), the quantitative comparison that depends on it does not hold: return `partial`, even when the numbers in the cited sentence match the claim.
- A note that only explains a definition, a dataset, or a table layout is not a correction; do not change the label for it.
- If no footnote, correction or caveat follows the cited sentence, label exactly as before.

Only claims whose cited numbers or comparisons are invalidated by such a note are affected; every other labelling behaviour stays unchanged.
"""

_B_FOOTNOTE_HEAD, _B_FOOTNOTE_TAIL = SYSTEM_PROMPT.split("Return JSON only, with this shape:", 1)
B_STRICT_FOOTNOTE_PROMPT = (
    _B_FOOTNOTE_HEAD
    + _B_FOOTNOTE_AMENDMENT
    + "Return JSON only, with this shape:"
    + _B_FOOTNOTE_TAIL
)

PROMPT_PROFILES = {
    "baseline": SYSTEM_PROMPT,
    "strict-a": STRICT_A_PROMPT,
    "strict-a-holdout": STRICT_A_HOLDOUT_PROMPT,
    "strict-a-v2": STRICT_A_V2_PROMPT,
    "strict-a-v2-holdout": STRICT_A_V2_HOLDOUT_PROMPT,
    "strict-a-v3": STRICT_A_V3_PROMPT,
    "strict-a-v4": STRICT_A_V4_PROMPT,
    "strict-a-v5": STRICT_A_V5_PROMPT,
    "strict-a-v6": STRICT_A_V6_PROMPT,
    "b-strict-footnote": B_STRICT_FOOTNOTE_PROMPT,
}
PROFILE_SUFFIXES = {
    "baseline": "",
    "strict-a": ".strict",
    "strict-a-holdout": ".strict-holdout",
    "strict-a-v2": ".strict-v2",
    "strict-a-v2-holdout": ".strict-v2-holdout",
    "strict-a-v3": ".strict-v3",
    "strict-a-v4": ".strict-v4",
    "strict-a-v5": ".strict-v5",
    "strict-a-v6": ".strict-v6",
    "b-strict-footnote": ".strict-footnote",
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_api_key_file(path: Path) -> str:
    """Return the first non-empty line; trailing lines never enter the key."""
    raw = path.read_text(encoding="utf-8")
    return next((line.strip() for line in raw.splitlines() if line.strip()), "")


def _write_json(path: Path, payload: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    tmp.replace(path)


def _claim_items(packets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the judge-facing fields; drop all_evidence to bound prompt size."""
    items = []
    for packet in packets:
        items.append(
            {
                "claim_id": packet["claim_id"],
                "claim_text": packet["claim_text"],
                "evidence_text": packet["evidence_text"],
                "source_title": packet.get("source_title", ""),
                "section": packet.get("section", ""),
                "source_excerpt": packet.get("source_excerpt", ""),
            }
        )
    return items


def _contrast_items(pairs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items = []
    for pair in pairs:
        wrong = pair["wrong_evidence"]
        items.append(
            {
                "claim_id": pair["claim_id"],
                "claim_text": pair["claim_text"],
                "evidence_text": wrong["evidence_text"],
                "source_title": wrong.get("source_title", ""),
                "section": wrong.get("section", ""),
                "source_excerpt": wrong.get("source_excerpt", ""),
            }
        )
    return items


def _sanitize_content(content: str, *, key: str, base_url: str) -> str:
    """Strip any credential that leaked into the model response before raw logging."""
    out = content
    if key:
        out = out.replace(key, "<redacted-key>")
    if base_url:
        out = out.replace(base_url, "<redacted-base-url>")
    out = re.sub(r"Bearer\s+\S+", "<redacted-bearer>", out)
    return out


def _prompt_sha256(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _ensure_parent(path: Path) -> None:
    """Create the output parent if missing; labels and raw logs behave the same."""
    path.parent.mkdir(parents=True, exist_ok=True)


def _append_raw(raw_out: Path, record: dict[str, Any]) -> None:
    _ensure_parent(raw_out)
    with raw_out.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _call_model(
    items: list[dict[str, Any]],
    *,
    key: str,
    base_url: str,
    model: str,
    timeout: float,
    profile: str = "baseline",
) -> tuple[dict[str, str], dict[str, str], dict[str, Any], dict[str, Any]]:
    system_prompt = PROMPT_PROFILES[profile]
    if not items:
        return {}, {}, {"prompt_tokens": 0, "completion_tokens": 0}, {
            "response_content": "",
            "usage_raw": {},
        }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(f"{base_url.rstrip('/')}/chat/completions", json=payload, headers=headers)
            if response.status_code == 429 or response.status_code >= 500:
                raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
            if response.status_code != 200:
                raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"non-JSON judge answer: {content[:200]}") from exc
            entries = parsed.get("labels")
            if not isinstance(entries, list):
                raise RuntimeError("judge answer missing labels array")
            expected = [item["claim_id"] for item in items]
            seen: list[str] = []
            labels: dict[str, str] = {}
            reasons: dict[str, str] = {}
            for entry in entries:
                if not isinstance(entry, dict):
                    raise RuntimeError("judge label entry is not an object")
                cid = str(entry.get("claim_id", ""))
                label = str(entry.get("label", ""))
                reason = str(entry.get("reason", ""))
                if cid not in expected:
                    raise RuntimeError(f"judge returned unknown claim id: {cid!r}")
                if cid in labels:
                    raise RuntimeError(f"judge returned duplicate claim id: {cid!r}")
                if label not in LABELS:
                    raise RuntimeError(f"judge returned invalid label for {cid}: {label!r}")
                labels[cid] = label
                reasons[cid] = reason[:120]
                seen.append(cid)
            if seen != expected:
                missing = [cid for cid in expected if cid not in labels]
                extra = [cid for cid in labels if cid not in expected]
                raise RuntimeError(
                    f"judge answer id mismatch: missing={missing[:5]} extra={extra[:5]} "
                    f"order_ok={seen == expected}"
                )
            usage = body.get("usage") or {}
            meta = {
                "response_content": _sanitize_content(content, key=key, base_url=base_url),
                "usage_raw": dict(usage),
            }
            return labels, reasons, {
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "model_returned": body.get("model"),
            }, meta
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"judge call failed after retries: {last_error}")


def _load_items(
    packet_dir: Path,
) -> tuple[list[dict[str, Any]], dict[str, str], list[dict[str, Any]], list[dict[str, Any]]]:
    split = _read_json(packet_dir / "judge_split.json")
    full_packet = _read_json(packet_dir / "judge_A.json")
    claims = full_packet["claims"]
    by_id = {str(claim["claim_id"]): claim for claim in claims}
    judging = {str(cid): "double" for cid in split["double"]}
    judging.update({str(cid): "single" for cid in split["single"]})
    labels_for_score = [
        {
            "claim_id": str(claim["claim_id"]),
            "task_id": claim["task_id"],
            "run_id": claim["run_id"],
            "judging": judging[str(claim["claim_id"])],
        }
        for claim in claims
    ]
    pairs = _read_json(packet_dir / "contrast_pairs.json")["pairs"]
    return claims, judging, labels_for_score, pairs


def _load_existing(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    payload = _read_json(path)
    labels = payload.get("labels", {})
    return {str(k): str(v) for k, v in labels.items()}


def _resolve_labels_path(
    *,
    mode: str,
    judge: str,
    packet_dir: Path,
    profile: str,
    labels_out: Path | None,
) -> Path:
    if labels_out is not None:
        return labels_out
    suffix = PROFILE_SUFFIXES[profile]
    name = f"{mode}_{judge}_labels{suffix}.json"
    return packet_dir / name


def _run_claims(
    *,
    judge: str,
    packet_dir: Path,
    model: str,
    base_url: str,
    key: str,
    group_size: int,
    limit: int | None,
    profile: str,
    labels_out: Path | None,
    raw_out: Path | None,
    verbatim_bypass: bool = False,
) -> int | None:
    claims, judging, _labels_for_score, _pairs = _load_items(packet_dir)
    out_path = _resolve_labels_path(
        mode="judge", judge=judge, packet_dir=packet_dir, profile=profile, labels_out=labels_out
    )
    _ensure_parent(out_path)
    existing = _load_existing(out_path)
    if judge == "B":
        selected = [claim for claim in claims if judging[str(claim["claim_id"])] == "double"]
    else:
        selected = list(claims)
    if limit is not None:
        selected = selected[:limit]

    bypass_labels: dict[str, str] = {}
    if verbatim_bypass:
        for claim in selected:
            decision = decide_verbatim_support(claim)
            if decision.label == "supported":
                bypass_labels[str(claim["claim_id"])] = "supported"

    selected = [
        claim
        for claim in selected
        if str(claim["claim_id"]) not in existing
        and str(claim["claim_id"]) not in bypass_labels
    ]
    print(
        f"judge={judge} selected={len(selected)} already={len(existing)} "
        f"verbatim_bypass={len(bypass_labels)} total={len(claims)}"
    )
    labels = dict(existing)
    labels.update(bypass_labels)
    reasons: dict[str, str] = {cid: "verbatim_identity" for cid in bypass_labels}
    calls: list[dict[str, Any]] = []
    if not selected:
        if bypass_labels:
            _write_json(
                out_path,
                {
                    "model": model,
                    "annotator": jcs.ANNOTATOR_IDENTITY,
                    "labels": labels,
                    "reasons": reasons,
                    "calls": calls,
                    "verbatim_bypass": True,
                    "verbatim_bypass_labels": len(bypass_labels),
                },
            )
            print(f"judge={judge} wrote {out_path} labels={len(labels)}")
        return None

    system_prompt = PROMPT_PROFILES[profile]
    for start in range(0, len(selected), group_size):
        group = selected[start : start + group_size]
        items = _claim_items(group)
        group_no = start // group_size + 1
        print(f"judge={judge} calling group {group_no} n={len(items)}", flush=True)
        call_result = _call_model(
            items,
            key=key,
            base_url=base_url,
            model=model,
            timeout=900.0,
            profile=profile,
        )
        got, got_reasons, usage = call_result[:3]
        meta = call_result[3] if len(call_result) > 3 else {
            "response_content": "",
            "usage_raw": {},
        }
        labels.update(got)
        reasons.update(got_reasons)
        calls.append({"group": group_no, "n": len(items), **usage})
        if raw_out is not None:
            _append_raw(
                raw_out,
                {
                    "ts_iso": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "judge": judge,
                    "profile": profile,
                    "group": group_no,
                    "n": len(items),
                    "claim_ids": [item["claim_id"] for item in items],
                    "model": model,
                    "temperature": 0,
                    "prompt_sha256": _prompt_sha256(system_prompt),
                    "response_content": meta["response_content"],
                    "usage": meta["usage_raw"],
                },
            )
        _write_json(
            out_path,
            {
                "model": model,
                "annotator": jcs.ANNOTATOR_IDENTITY,
                "labels": labels,
                "reasons": reasons,
                "calls": calls,
                "verbatim_bypass": verbatim_bypass,
                "verbatim_bypass_labels": len(bypass_labels),
            },
        )
    print(f"judge={judge} wrote {out_path} labels={len(labels)}")
    return None


def _run_contrast(
    *,
    judge: str,
    packet_dir: Path,
    model: str,
    base_url: str,
    key: str,
    group_size: int,
    limit: int | None,
    profile: str,
    labels_out: Path | None,
    raw_out: Path | None,
) -> int | None:
    _claims, _judging, _labels_for_score, pairs = _load_items(packet_dir)
    if limit is not None:
        pairs = pairs[:limit]
    out_path = _resolve_labels_path(
        mode="contrast", judge=judge, packet_dir=packet_dir, profile=profile, labels_out=labels_out
    )
    _ensure_parent(out_path)
    existing = _load_existing(out_path)
    selected = [pair for pair in pairs if str(pair["claim_id"]) not in existing]
    print(f"contrast={judge} selected={len(selected)} already={len(existing)} total={len(pairs)}")
    if not selected:
        return None
    labels = dict(existing)
    reasons: dict[str, str] = {}
    calls: list[dict[str, Any]] = []
    system_prompt = PROMPT_PROFILES[profile]
    for start in range(0, len(selected), group_size):
        group = selected[start : start + group_size]
        items = _contrast_items(group)
        group_no = start // group_size + 1
        print(f"contrast={judge} calling group {group_no} n={len(items)}", flush=True)
        call_result = _call_model(
            items,
            key=key,
            base_url=base_url,
            model=model,
            timeout=900.0,
            profile=profile,
        )
        got, got_reasons, usage = call_result[:3]
        meta = call_result[3] if len(call_result) > 3 else {
            "response_content": "",
            "usage_raw": {},
        }
        labels.update(got)
        reasons.update(got_reasons)
        calls.append({"group": group_no, "n": len(items), **usage})
        if raw_out is not None:
            _append_raw(
                raw_out,
                {
                    "ts_iso": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "judge": judge,
                    "profile": profile,
                    "group": group_no,
                    "n": len(items),
                    "claim_ids": [item["claim_id"] for item in items],
                    "model": model,
                    "temperature": 0,
                    "prompt_sha256": _prompt_sha256(system_prompt),
                    "response_content": meta["response_content"],
                    "usage": meta["usage_raw"],
                },
            )
        _write_json(
            out_path,
            {
                "model": model,
                "annotator": jcs.ANNOTATOR_IDENTITY,
                "expected": "unsupported",
                "labels": labels,
                "reasons": reasons,
                "calls": calls,
            },
        )
    print(f"contrast={judge} wrote {out_path} labels={len(labels)}")
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run citation-support packets through a model.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--judge", choices=("A", "B"))
    mode.add_argument("--contrast", choices=("A", "B"))
    parser.add_argument("--packet-dir", type=Path, required=True)
    parser.add_argument("--model", default=jcs.DEFAULT_JUDGE_MODEL)
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--group-size", type=int, default=40)
    parser.add_argument("--limit", type=int, default=None, help="cap selected claims for a smoke test")
    parser.add_argument(
        "--prompt-profile",
        choices=tuple(PROMPT_PROFILES),
        default="baseline",
        help="system prompt profile; baseline keeps the frozen judge prompt",
    )
    parser.add_argument(
        "--labels-out",
        type=Path,
        default=None,
        help="explicit label output path; default follows the prompt profile; "
        "output parents are created if missing (labels and raw logs behave the same)",
    )
    parser.add_argument(
        "--raw-out",
        type=Path,
        default=None,
        help="optional JSONL append of one record per successful model response; "
        "output parents are created if missing (labels and raw logs behave the same)",
    )
    parser.add_argument(
        "--api-key-file",
        type=Path,
        default=None,
        help="read the API key from a one-line file instead of the environment",
    )
    parser.add_argument(
        "--verbatim-bypass",
        action="store_true",
        help="label verbatim claim/evidence pairs as supported without a model call; "
        "claims with an invalidating correction/retraction note are still sent to the model",
    )
    args = parser.parse_args(argv)

    key = os.environ.get("RESEARCHOS_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
    if args.api_key_file is not None:
        try:
            key = _read_api_key_file(args.api_key_file)
        except OSError as exc:
            print(f"cannot read api key file {args.api_key_file}: {exc}")
            return 3
    if not key:
        print("NO_CREDENTIAL: set RESEARCHOS_LLM_API_KEY or DEEPSEEK_API_KEY")
        return 3
    if args.model != "deepseek-flash":
        print(f"refusing model {args.model!r}: this evaluation is pinned to deepseek-flash")
        return 2
    common = {
        "packet_dir": args.packet_dir,
        "model": args.model,
        "base_url": args.base_url,
        "key": key,
        "group_size": args.group_size,
        "limit": args.limit,
        "profile": args.prompt_profile,
        "labels_out": args.labels_out,
        "raw_out": args.raw_out,
    }
    if args.judge:
        result = _run_claims(
            judge=args.judge, verbatim_bypass=args.verbatim_bypass, **common
        )
    else:
        result = _run_contrast(judge=args.contrast, **common)
    return result or 0


if __name__ == "__main__":
    raise SystemExit(main())
