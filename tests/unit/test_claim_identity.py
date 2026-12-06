"""Claim identity: what makes two claims "the same claim" (P4 spec §5, plan §16).

Every assertion here exists because the naive version failed on real papers:
multi-metric sentences lost the metric dimension, full-sentence subject search
took the object for the subject, and "our method" from two papers merged.
"""

from __future__ import annotations

from research_os.domain.models import QuantitativeEvidence
from research_os.research.claims import ClaimIdentity, extract_identity, may_merge
from research_os.research.scope import BlockScope, datasets_for_offset


def _identity(
    text: str,
    sv: str = "sv_1",
    scope=None,
    quantitative=None,
    local_datasets=None,
) -> ClaimIdentity:
    return extract_identity(
        text,
        source_version_id=sv,
        scope=scope,
        quantitative=quantitative or [],
        local_datasets=local_datasets,
    )


def test_dataset_makes_two_claims_different():
    """Plan §16 acceptance: Rain100H and SIDD must never collapse into one."""
    a = _identity("On the Rain100H benchmark, our method improves PSNR by 0.42 dB.")
    b = _identity("On the SIDD dataset, our method improves PSNR by 0.42 dB.")

    assert a.dataset == frozenset({"Rain100H"})
    assert b.dataset == frozenset({"SIDD"})
    assert a.key() != b.key()
    assert not may_merge(a, b)


def test_dataset_inherits_from_the_nearest_sentence_not_the_section():
    """A results paragraph can switch benchmarks without a new heading.

    "On CBSD68 ... At sigma=100 ... 20.71 dB" is a CBSD68 number; only the next
    sentence says Urban100. Section scope keeps one dataset for the whole
    section, which made the 20.71 dB sentence look like an Urban100 result and
    turned a table-reading ambiguity into a fake P5 conflict.
    """
    text = (
        "On the CBSD68 dataset, MLMIR achieves 27.17 dB PSNR at sigma=60. "
        "At the more challenging noise level sigma=100, MLMIR remains competitive "
        "with 20.71 dB PSNR. "
        "On the Urban100 dataset, MLMIR achieves 21.58 dB PSNR at sigma=100."
    )

    assert datasets_for_offset(text, text.index("At the more")) == frozenset({"CBSD68"})
    # The next sentence names Urban100 itself, so the helper only needs to say
    # what was in force *before* it; extract_identity prefers the sentence.
    assert datasets_for_offset(text, text.index("On the Urban100")) == frozenset({"CBSD68"})


def test_local_dataset_beats_section_scope_but_not_the_sentence():
    text = "At the more challenging noise level sigma=100, MLMIR reaches 20.71 dB PSNR."
    scope = BlockScope(task="image restoration", datasets=frozenset({"Urban100"}))

    inherited = _identity(text, scope=scope, local_datasets=frozenset({"CBSD68"}))
    explicit = _identity(
        "On the Urban100 dataset, MLMIR reaches 21.58 dB PSNR.",
        scope=scope,
        local_datasets=frozenset({"CBSD68"}),
    )

    assert inherited.dataset == frozenset({"CBSD68"})
    assert explicit.dataset == frozenset({"Urban100"})


def test_setting_level_gain_does_not_inherit_the_section_dataset():
    """'under three- and five-degradation settings' is not a Rain100L row."""
    scope = BlockScope(
        task="image restoration",
        datasets=frozenset({"Rain100L", "SOTS"}),
        inherited_from={},
    )
    text = (
        "As reported in Tab. 1 and 2, BaryIR yields notable gains of 1.08 dB "
        "and 1.33 dB over the original PromptIR under three- and five-degradation "
        "settings, respectively."
    )

    identity = _identity(text, scope=scope)

    assert identity.dataset == frozenset()


def test_an_explicit_dataset_still_wins_for_a_setting_sentence():
    scope = BlockScope(
        task="image restoration",
        datasets=frozenset({"SOTS"}),
        inherited_from={},
    )
    text = "On Rain100L under three-degradation settings, our method gains 1.08 dB."

    identity = _identity(text, scope=scope)

    assert identity.dataset == frozenset({"Rain100L"})


def test_set12_is_a_dataset_not_a_subject():
    identity = _identity(
        "For noise level sigma = 50, our method achieves 28.44 dB PSNR on Set12."
    )

    assert identity.dataset == frozenset({"Set12"})


def test_multiple_metrics_are_kept_as_a_set():
    """'PSNR ... and SSIM ...' is the most common result sentence; returning None
    for 'ambiguous' throws the whole dimension away."""
    identity = _identity("On Rain100H, our method improves PSNR by 0.42 dB and SSIM by 0.013.")

    assert identity.metric == frozenset({"PSNR", "SSIM"})


def test_subject_comes_from_the_clause_before_the_predicate():
    """'the model' after the verb is the object, not the subject."""
    identity = _identity("The gating mechanism enables the model to weight cues.")

    assert identity.subject is None


def test_proper_noun_subject_is_normalised():
    identity = _identity("On Rain100H, Restormer improves PSNR by 0.42 dB.")

    assert identity.subject == "restormer"


def test_self_subject_is_bound_to_its_source():
    a = _identity("Our method improves PSNR by 0.42 dB on Rain100H.", sv="sv_a")
    b = _identity("Our method improves PSNR by 0.42 dB on Rain100H.", sv="sv_b")

    assert a.subject == "self@sv_a"
    assert b.subject == "self@sv_b"
    assert a.key() != b.key()


def test_third_party_sentence_gets_no_implicit_self_subject():
    """A baseline's number must not be recorded as this paper's own result."""
    identity = _identity("On Rain100H, the previous method improves PSNR by 0.42 dB.")

    assert identity.subject is None


def test_scope_fills_in_what_the_sentence_omits():
    scope = BlockScope(task="super-resolution", datasets=frozenset({"Set5"}), inherited_from={})

    identity = _identity("The maximum gain reaches 0.26 dB here.", scope=scope)

    assert identity.task == "super-resolution"
    assert identity.dataset == frozenset({"Set5"})


def test_latex_duplication_does_not_split_one_condition():
    """The display quote keeps the duplicate, but the identity must not.

    "σ=25\\sigma=25" and "σ=25" are the same sentence rendered twice by the
    HTML/MathML pair. The old key read 25 on one side and 50 (inherited from a
    previous paragraph) on the other, so P4 kept two claims and P5 paired them.
    """
    a = _identity("On Urban100, AdaIR gains 0.39 dB at noise level σ=25\\sigma=25.")
    b = _identity("On Urban100, AdaIR gains 0.39 dB at noise level σ=25.")

    assert a.key() == b.key()
    assert may_merge(a, b)


def test_latex_sigma_is_read_as_the_same_condition():
    a = _identity("At \\sigma=25, our method improves PSNR by 0.4 dB on SIDD.")
    b = _identity("At σ=25, our method improves PSNR by 0.4 dB on SIDD.")

    assert a.key() == b.key()


def test_a_dataset_name_is_not_the_subject():
    """`RealRain-1k-L` is the benchmark, not the method that reports 27.54 dB."""
    identity = _identity(
        "On the RealRain-1k-L dataset, MLMIR achieves 27.54 dB PSNR."
    )

    assert identity.subject == "mlmir"
    assert identity.dataset == frozenset({"RealRain-1k-L"})


def test_an_explicit_dataset_wins_over_an_inherited_scope():
    """The section inherited SIDD; the sentence names RealRain-1k-L."""
    scope = BlockScope(task="image restoration", datasets=frozenset({"SIDD"}), inherited_from={})
    identity = _identity(
        "On RealRain-1k-L, Perceive-IRG improves PSNR by 0.30 dB.",
        scope=scope,
    )

    assert identity.subject == "perceive-irg"
    assert identity.dataset == frozenset({"RealRain-1k-L"})


def test_the_specific_dataset_variant_does_not_also_match_the_generic_one():
    identity = _identity("On SOTS-Indoor, our method improves PSNR by 0.2 dB.")

    assert identity.dataset == frozenset({"SOTS-Indoor"})


def test_sentence_wins_over_inherited_dataset():
    scope = BlockScope(task="denoising", datasets=frozenset({"Set5"}), inherited_from={})

    identity = _identity("On SIDD the method improves PSNR by 0.42 dB.", scope=scope)

    assert identity.dataset == frozenset({"SIDD"})
    assert identity.task == "denoising"


def test_value_bucket_differs_when_values_differ():
    low = _identity(
        "On Rain100H, Restormer improves PSNR by 0.42 dB.",
        quantitative=[QuantitativeEvidence(evidence_id="e", metric="PSNR", value=39.18)],
    )
    high = _identity(
        "On Rain100H, Restormer improves PSNR by 0.42 dB.",
        quantitative=[QuantitativeEvidence(evidence_id="e", metric="PSNR", value=39.5)],
    )

    assert low.value_bucket != high.value_bucket
    assert not may_merge(low, high)


def test_merge_requires_a_fully_determined_scope():
    """'unknown' is not 'identical': two bare claims must not merge."""
    a = _identity("The gating mechanism enables better weighting of cues.")
    b = _identity("The gating mechanism enables better weighting of cues.")

    assert a.key() == b.key()
    assert not may_merge(a, b)


def test_label_is_human_readable():
    identity = _identity("On Rain100H, our method improves PSNR by 0.42 dB.")

    assert "Rain100H" in identity.label()
    assert "PSNR" in identity.label()


def test_key_uses_empty_fields_not_the_string_none():
    """`str(None)` in a key makes it unparseable: '' and 'None' would collide and
    every reader has to special-case the literal string."""
    identity = ClaimIdentity(
        subject=None, task=None, dataset=frozenset(), metric=frozenset(),
        direction=None, conditions=(), value_bucket=(),
    )

    assert identity.key() == "||||||"
    assert "None" not in identity.key()


def test_key_round_trips_through_split():
    identity = _identity("On Rain100H, Restormer improves PSNR by 0.42 dB.")
    parts = identity.key().split("|")

    assert len(parts) == 7
    assert parts[0] == "restormer"
    assert parts[2] == "rain100h"
    assert parts[3] == "psnr"


def test_sentence_initial_word_is_not_a_method_name():
    """Capitalisation at the start of a sentence is grammar, not a proper noun.

    On real full text this rule is what keeps 'Motivated', 'Extensive' and
    'Recently' out of the subject slot; without it they doubled as method names.
    """
    for opener in ("Motivated", "Extensive", "Recently"):
        identity = _identity(
            f"{opener} experiments on the benchmark show that the model improves PSNR by 0.4 dB."
        )
        assert identity.subject != opener.lower(), opener


def test_proposed_method_is_the_papers_own_method():
    identity = _identity("Proposed method significantly outperforms the SOTA methods on SIDD.")

    assert identity.subject == "self@sv_1"


def test_method_name_inside_a_sentence_is_still_found():
    identity = _identity("The results show that Restormer improves PSNR by 0.42 dB on Rain100H.")

    assert identity.subject == "restormer"


def test_implicit_self_is_marked_as_inferred():
    """A sentence with no self-reference still gets `self` when the scope is
    known ("the reported gains reach 0.4 dB"). That default is useful but weak:
    on the hold-out 10 of 12 sampled `self` claims were mechanism prose or
    figure captions, so downstream must be able to tell the two apart."""
    identity = _identity("The reported gains on SIDD reach 0.4 dB in our study.")

    assert identity.subject == "self@sv_1"
    assert identity.subject_inferred is True


def test_explicit_self_reference_is_not_marked_as_inferred():
    identity = _identity("Our method improves PSNR by 0.42 dB on Rain100H.")

    assert identity.subject == "self@sv_1"
    assert identity.subject_inferred is False


def test_inferred_subject_does_not_change_the_key():
    """The flag is provenance, not identity: same scope must still merge."""
    implicit = _identity("The reported gains on SIDD reach 0.4 dB in this study.")
    explicit = _identity("Our model gains 0.4 dB on SIDD in this study.")

    assert implicit.subject_inferred is True
    assert implicit.key() == explicit.key()


def test_unit_words_are_not_method_names():
    """'dB' has an inner capital, so the proper-noun rule accepted it and `db`
    became the most repeated named subject across the hold-out (9 papers)."""
    for text in (
        "The performance improvement is over 55 dB on dehazing.",
        "The gain reaches 0.42 dB on Rain100H compared with the previous work.",
        "It improves 3.1 % over the strongest competitor.",
    ):
        identity = _identity(text)
        assert identity.subject not in {"db", "psnr", "ssim"}, text


def test_delta_bucket_label_survives_the_unit_split():
    """The bucket label is part of the identity key (ADR-021). Moving the unit out
    of `protocol` must not rename it: `dB:0.44` and `unit:0.44` would never merge,
    so a re-run after the migration would split every delta claim from its history."""
    identity = _identity(
        "Our method brings a gain of +0.44 dB on SIDD.",
        quantitative=[
            QuantitativeEvidence(evidence_id="e", unit="dB", delta=0.44, comparator_value=39.29)
        ],
    )

    assert identity.value_bucket == ("dB:0.44",)


def test_delta_without_a_unit_falls_back_to_the_unit_label():
    """`_buckets` uses `row.unit or 'unit'`, so a delta row with no unit still gets a
    stable label. The fallback predates the split - `protocol` was empty in the same
    case - but pinning it stops a later tidy-up from dropping the branch and
    collapsing every unit-less delta onto an empty bucket."""
    identity = _identity(
        "Our method brings a gain of +0.44 on SIDD.",
        quantitative=[QuantitativeEvidence(evidence_id="e", delta=0.44)],
    )

    assert identity.value_bucket == ("unit:0.44",)


def test_enumerated_per_dataset_buckets_are_tagged():
    """One row per dataset must not collapse into an untagged bucket that says
    the first gain applies to every dataset, nor intersect an unscoped average
    gain in P5. The tag keeps the measure per-dataset."""
    rows = [
        QuantitativeEvidence(evidence_id="e", seq=0, dataset="Rain100L", metric="PSNR", delta=2.58),
        QuantitativeEvidence(evidence_id="e", seq=1, dataset="GoPro", metric="PSNR", delta=1.04),
    ]
    identity = _identity(
        "Our model achieves the best PSNR on Rain100L and GoPro, with improvements "
        "of 2.58 dB and 1.04 dB.",
        quantitative=rows,
    )

    assert identity.value_bucket == ("psnr_delta@gopro=1.04", "psnr_delta@rain100l=2.58")


def test_inferred_psnr_metric_fills_the_identity_metric_slot():
    """'2.27 dB gain over PromptIR' names no metric word, so the surface scan
    finds nothing. The quantitative pass infers PSNR from the dB unit; the
    identity must fold that in, or the metric slot stays empty and P5 skips the
    claim for a missing metric even though the measure is unambiguous."""
    identity = _identity(
        "On Rain100L for image deraining, AdaIR yields 2.27 dB gain over PromptIR.",
        quantitative=[
            QuantitativeEvidence(
                evidence_id="e", dataset="Rain100L", metric="PSNR", unit="dB", delta=2.27
            )
        ],
    )

    assert identity.metric == frozenset({"PSNR"})
    assert identity.value_bucket == ("psnr_delta=2.27",)
    assert "psnr" in identity.key().split("|")[3]


def test_a_table_only_metric_label_does_not_leak_into_prose_identity():
    """The fold is restricted to the known prose vocabulary: a table-only metric
    label such as 'Runtime' must not become a prose claim's metric."""
    identity = _identity(
        "On Rain100L, AdaIR yields 2.27 dB gain over PromptIR.",
        quantitative=[
            QuantitativeEvidence(
                evidence_id="e", dataset="Rain100L", metric="Runtime", unit="ms", value=11.42
            )
        ],
    )

    assert identity.metric == frozenset()
