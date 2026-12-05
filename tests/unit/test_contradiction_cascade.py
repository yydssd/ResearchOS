"""The cascade classifies why two claims are not the same claim (P5 spec §5)."""

from __future__ import annotations

import pytest

from research_os.domain.enums import ClaimStatus, ConfidenceLabel, ContradictionType
from research_os.domain.models import Claim
from research_os.research.contradiction import assess_pair


def _claim(
    subject="restormer",
    dataset="sidd",
    metric="psnr",
    direction="UP",
    conditions="",
    bucket="psnr=39.18",
    text="x",
    tiers: dict[str, str] | None = None,
) -> Claim:
    key = "|".join([subject, "image restoration", dataset, metric, direction, conditions, bucket])
    flags = [f"condition_tier={kind}:{tier}" for kind, tier in sorted((tiers or {}).items())]
    return Claim(text=text, status=ClaimStatus.SUPPORTED, identity_key=key, conditions=flags)


def _relationship(a: Claim, b: Claim):
    result = assess_pair(a, b)
    return result.relationship if result else None


def test_missing_dataset_is_skipped_not_judged():
    assert assess_pair(_claim(dataset=""), _claim(dataset="")) is None


def test_missing_metric_is_skipped_not_judged():
    assert assess_pair(_claim(metric=""), _claim(metric="")) is None


def test_different_datasets_with_opposite_directions_are_a_scope_difference():
    """The plan's own example: same component, different benchmark, different
    conclusion. It must never become TRUE_CONTRADICTION."""
    a = _claim(dataset="rain100h", direction="UP", conditions="backbone=transformer")
    b = _claim(dataset="sidd", direction="LEVEL", conditions="backbone=cnn")

    assert _relationship(a, b) == ContradictionType.SCOPE_DIFFERENCE


def test_different_datasets_with_same_direction_are_complementary():
    a = _claim(dataset="rain100h", direction="UP", conditions="backbone=transformer")
    b = _claim(dataset="sidd", direction="UP", conditions="backbone=cnn")

    assert _relationship(a, b) == ContradictionType.COMPLEMENTARY


def test_different_conditions_are_a_scope_difference():
    a = _claim(direction="UP", conditions="backbone=transformer")
    b = _claim(direction="LEVEL", conditions="backbone=cnn")

    assert _relationship(a, b) == ContradictionType.SCOPE_DIFFERENCE


def test_metric_without_overlap_is_experimental_incompatibility():
    a = _claim(metric="psnr", conditions="backbone=cnn")
    b = _claim(metric="lpips", conditions="backbone=cnn")

    assert _relationship(a, b) == ContradictionType.EXPERIMENTAL_INCOMPATIBILITY


def test_same_scope_with_different_values_is_a_conflict_even_without_direction():
    """A ranking ("remains competitive") can still carry a conflicting value.

    Both sentences are MLMIR on Urban100 at sigma=100: 21.58 dB vs 20.71 dB.
    The second does not say UP/DOWN, but same method, dataset and condition with
    two values cannot both be right.
    """
    a = _claim(direction="UP", conditions="degradation=100", bucket="psnr=21.58")
    b = _claim(direction="", conditions="degradation=100", bucket="psnr=20.71")

    assert _relationship(a, b) == ContradictionType.EXPERIMENTAL_INCOMPATIBILITY


def test_unresolved_ablation_anaphora_cannot_form_a_value_conflict():
    """Two ablation arms named by demonstrative anaphora ("This ablation result
    ... 29.29", "This strategy ... 30.59") have unresolved referents. Without
    coreference they cannot be confirmed to be the same arm, so a same-scope
    value difference is INSUFFICIENT, not a false EXPERIMENTAL_INCOMPATIBILITY.
    Inferring PSNR from dB exposed exactly this pair (AdaIR Table 9)."""
    a = _claim(
        subject="self@sv_1", direction="DOWN", conditions="degradation=50",
        bucket="psnr=29.29",
        text="This ablation result in Table 9 shows a performance drop from 30.52 dB to 29.29 dB.",
    )
    b = _claim(
        subject="self@sv_1", direction="DOWN", conditions="degradation=50",
        bucket="psnr=30.59",
        text="This strategy provides PSNR of 30.59 (see column 1 in Table 9).",
    )

    result = assess_pair(a, b)
    assert result.relationship == ContradictionType.INSUFFICIENT_EVIDENCE
    assert "arm referent is not resolved" in result.explanation


def test_named_scope_value_conflict_is_still_experimental():
    """The guard must not over-fire: two plainly-stated results with no
    demonstrative anaphora still form an experimental incompatibility."""
    a = _claim(
        direction="DOWN", conditions="degradation=50", bucket="psnr=29.29",
        text="AdaIR achieves 29.29 dB PSNR on Rain100L at noise level 50.",
    )
    b = _claim(
        direction="DOWN", conditions="degradation=50", bucket="psnr=30.59",
        text="AdaIR achieves 30.59 dB PSNR on Rain100L at noise level 50.",
    )

    assert _relationship(a, b) == ContradictionType.EXPERIMENTAL_INCOMPATIBILITY


def test_a_gain_is_not_compared_with_an_absolute_score():
    """`psnr_delta=0.30` and `psnr=27.54` are different measures.

    Before the bucket key fix, P5 called this an experimental incompatibility:
    "improves PSNR by 0.30 dB" was stored as an absolute 0.30 dB value and then
    compared with a 27.54 dB score.
    """
    a = _claim(
        direction="UP",
        conditions="backbone=cnn",
        bucket="psnr_delta=0.3",
        tiers={"backbone": "sentence"},
    )
    b = _claim(
        direction="UP",
        conditions="backbone=cnn",
        bucket="psnr=27.54;lpips=0.37",
        tiers={"backbone": "sentence"},
    )

    assert _relationship(a, b) == ContradictionType.INSUFFICIENT_EVIDENCE


def test_different_conditions_with_the_same_direction_are_complementary():
    """Row 3 has two arms: opposite directions give SCOPE_DIFFERENCE (covered),
    same direction gives COMPLEMENTARY (not covered). Without this the
    same-direction arm could return anything."""
    a = _claim(direction="UP", conditions="backbone=transformer", tiers={"backbone": "sentence"})
    b = _claim(
        direction="UP", conditions="backbone=cnn", tiers={"backbone": "sentence"},
        bucket="psnr=38.5",
    )

    assert _relationship(a, b) == ContradictionType.COMPLEMENTARY


def test_missing_conditions_means_insufficient_evidence_not_a_contradiction():
    """Empty conditions on both sides only prove the extractor found nothing."""
    a = _claim(direction="UP", conditions="")
    b = _claim(direction="LEVEL", conditions="")

    result = assess_pair(a, b)

    assert result.relationship == ContradictionType.INSUFFICIENT_EVIDENCE
    assert result.confidence_label == ConfidenceLabel.LOW


def test_same_explicit_scope_and_opposite_direction_is_a_true_contradiction():
    # HD-014: TRUE_CONTRADICTION needs provenance that proves a shared setup.
    # "Explicit conditions" alone is not enough - both sides must be `sentence`.
    a = _claim(direction="UP", conditions="backbone=transformer", tiers={"backbone": "sentence"})
    b = _claim(direction="LEVEL", conditions="backbone=transformer", tiers={"backbone": "sentence"})

    result = assess_pair(a, b)

    assert result.relationship == ContradictionType.TRUE_CONTRADICTION
    assert result.confidence_label == ConfidenceLabel.DISPUTED


def test_reported_value_is_not_a_direction_so_it_cannot_contradict():
    a = _claim(direction="UP", conditions="backbone=cnn")
    b = _claim(direction="", conditions="backbone=cnn")

    assert assess_pair(a, b).relationship == ContradictionType.INSUFFICIENT_EVIDENCE


def test_same_direction_different_values_is_experimental_incompatibility():
    a = _claim(direction="UP", conditions="backbone=cnn", bucket="psnr=39.18")
    b = _claim(direction="UP", conditions="backbone=cnn", bucket="psnr=38.50")

    assert _relationship(a, b) == ContradictionType.EXPERIMENTAL_INCOMPATIBILITY


def test_same_direction_without_values_is_insufficient_evidence():
    a = _claim(direction="UP", conditions="backbone=cnn", bucket="")
    b = _claim(direction="UP", conditions="backbone=cnn", bucket="psnr=39.18")

    assert _relationship(a, b) == ContradictionType.INSUFFICIENT_EVIDENCE


def test_equal_but_inherited_conditions_do_not_prove_a_contradiction():
    """D13: "the section said so once" is an assumption, not evidence. Two claims
    whose setup was inherited from the first mention may well disagree, but the
    judgement cannot assert that their scopes are the same."""
    a = _claim(direction="UP", conditions="backbone=transformer", tiers={"backbone": "section-first-mention"})
    b = _claim(direction="LEVEL", conditions="backbone=transformer", tiers={"backbone": "section-first-mention"})

    result = assess_pair(a, b)

    assert result.relationship == ContradictionType.INSUFFICIENT_EVIDENCE
    assert result.confidence_label == ConfidenceLabel.LOW
    assert "backbone" in result.explanation and "not confirmed" in result.explanation


def test_heading_level_conditions_are_evidence():
    """A heading that names the setup governs the whole section, so it is
    confirmed rather than assumed."""
    a = _claim(direction="UP", conditions="backbone=transformer", tiers={"backbone": "heading"})
    b = _claim(direction="LEVEL", conditions="backbone=transformer", tiers={"backbone": "heading"})

    assert _relationship(a, b) == ContradictionType.TRUE_CONTRADICTION


def test_inherited_conditions_can_still_disprove_a_shared_setup():
    """The asymmetry is the point: inherited conditions that differ are real
    evidence that the two claims came from different experiments."""
    a = _claim(direction="UP", conditions="backbone=transformer", tiers={"backbone": "section-first-mention"})
    b = _claim(direction="LEVEL", conditions="backbone=cnn", tiers={"backbone": "section-first-mention"})

    assert _relationship(a, b) == ContradictionType.SCOPE_DIFFERENCE


@pytest.mark.parametrize(
    "a_dir,b_dir",
    [("UP", "LEVEL"), ("UP", "DOWN"), ("DOWN", "LEVEL")],
)
def test_every_opposite_pair_combination(a_dir, b_dir):
    # HD-014: every opposite pair is only a contradiction when both setups are
    # stated in the sentences; without the tier the cascade must answer LOW.
    a = _claim(direction=a_dir, conditions="backbone=cnn", bucket="psnr=39.18", tiers={"backbone": "sentence"})
    b = _claim(direction=b_dir, conditions="backbone=cnn", bucket="psnr=39.18", tiers={"backbone": "sentence"})

    assert _relationship(a, b) == ContradictionType.TRUE_CONTRADICTION


def test_explanation_names_the_dimension_and_the_values():
    a = _claim(dataset="rain100h", direction="UP", conditions="backbone=transformer")
    b = _claim(dataset="sidd", direction="LEVEL", conditions="backbone=cnn")

    result = assess_pair(a, b)

    assert "dataset differs" in result.explanation
    assert "rain100h" in result.explanation and "sidd" in result.explanation


def test_missing_provenance_cannot_prove_a_contradiction():
    """D13 is a whitelist, not a blacklist. A claim with no conditions_from tag
    says nothing about where its setup came from, so equal conditions cannot be
    promoted to "same experiment" - that is silence used as evidence (HD-014)."""
    a = _claim(direction="UP", conditions="backbone=cnn")
    b = _claim(direction="LEVEL", conditions="backbone=cnn")

    result = assess_pair(a, b)

    assert result.relationship == ContradictionType.INSUFFICIENT_EVIDENCE
    assert result.confidence_label == ConfidenceLabel.LOW
    assert "not confirmed" in result.explanation


def test_unknown_provenance_tier_cannot_prove_a_contradiction():
    """Legacy rows and future tier names are untrusted for the same reason: only
    `sentence` and `heading` were ever defined as evidence of a shared setup."""
    a = _claim(direction="UP", conditions="backbone=cnn", tiers={"backbone": "legacy-unknown"})
    b = _claim(direction="LEVEL", conditions="backbone=cnn", tiers={"backbone": "legacy-unknown"})

    assert _relationship(a, b) == ContradictionType.INSUFFICIENT_EVIDENCE


def test_sentence_level_conditions_are_evidence():
    """The strongest tier: both sentences state their own setup. This is the
    tier the fixtures must exercise before claiming TRUE_CONTRADICTION is tested."""
    a = _claim(direction="UP", conditions="backbone=cnn", tiers={"backbone": "sentence"})
    b = _claim(direction="LEVEL", conditions="backbone=cnn", tiers={"backbone": "sentence"})

    result = assess_pair(a, b)

    assert result.relationship == ContradictionType.TRUE_CONTRADICTION
    assert result.confidence_label == ConfidenceLabel.DISPUTED


def test_one_unconfirmed_kind_blocks_a_true_contradiction():
    """HD-014, per kind: a shared setup needs *every* shared kind confirmed. The
    inherited backbone makes "same setup" unproven even though the protocol was
    stated in both sentences."""
    a = _claim(direction="UP", conditions="backbone=transformer;protocol=5-shot",
               tiers={"backbone": "section-first-mention", "protocol": "sentence"})
    b = _claim(direction="DOWN", conditions="backbone=transformer;protocol=5-shot",
               tiers={"backbone": "sentence", "protocol": "sentence"})

    result = assess_pair(a, b)

    assert result.relationship is ContradictionType.INSUFFICIENT_EVIDENCE
    assert "backbone" in result.explanation
    assert "protocol" not in result.explanation  # 只点名未确认的 kind，正是「按 kind」的锁


def test_every_shared_kind_confirmed_still_reaches_a_true_contradiction():
    a = _claim(direction="UP", conditions="backbone=transformer", tiers={"backbone": "sentence"})
    b = _claim(direction="DOWN", conditions="backbone=transformer", tiers={"backbone": "heading"})

    result = assess_pair(a, b)

    assert result.relationship is ContradictionType.TRUE_CONTRADICTION


def test_assessment_orientation_is_content_canonical():
    """The same content pair must keep the same A/B slots however it is passed in.

    The endpoint order used to follow the call argument order, so swapping the
    two claims mirrored `claim_a_id`/`claim_b_id` and the side-bound copy
    ("dataset differs: X vs Y"); a later run that hit the pair the other way
    around then rendered a different memo. `relationship` is symmetric and
    cannot expose this, so the pin is on the endpoint ids and the explanation.
    """
    a = Claim(
        id="claim-rain100h",
        text="rain100h observation",
        status=ClaimStatus.SUPPORTED,
        identity_key="restormer|image restoration|rain100h|psnr|UP|backbone=transformer|psnr=39.18",
    )
    b = Claim(
        id="claim-sidd",
        text="sidd observation",
        status=ClaimStatus.SUPPORTED,
        identity_key="restormer|image restoration|sidd|psnr|LEVEL|backbone=cnn|psnr=38.50",
    )

    forward = assess_pair(a, b)
    reverse = assess_pair(b, a)

    assert forward is not None
    assert reverse is not None
    assert forward.claim_a_id == reverse.claim_a_id
    assert forward.claim_b_id == reverse.claim_b_id
    assert forward.explanation == reverse.explanation

def test_an_average_over_tasks_is_a_scope_difference_not_a_corroboration():
    """'improves the average PSNR by 1.52 dB' (average over four datasets) is not
    a per-dataset gain. Comparing it with the four per-dataset gains used to be
    COMPLEMENTARY, which reads as "the average confirms the four numbers"."""
    a = _claim(
        subject="self@sv_1", dataset="sots,rain100l,gopro,lol", direction="UP",
        conditions="aggregate=mean;baseline=airnet", bucket="psnr_delta=1.52",
        text="Notably, our model improves the average PSNR by 1.52 dB over AirNet.",
    )
    b = _claim(
        subject="self@sv_1", dataset="sots,rain100l,gopro,lol", direction="UP",
        conditions="baseline=idr", bucket="psnr_delta=5.64",
        text="Our model improves PSNR on all four datasets.",
    )

    result = assess_pair(a, b)
    assert result.relationship == ContradictionType.SCOPE_DIFFERENCE
    assert "average over tasks/settings" in result.explanation


def test_an_average_never_becomes_a_value_conflict():
    """Two averages over unknown task sets cannot be confirmed to cover the same
    tasks; same-scope value conflict would be a guess."""
    a = _claim(
        subject="self@sv_1", dataset="", direction="UP", conditions="aggregate=mean",
        bucket="psnr_delta=1.52", text="The average PSNR improves by 1.52 dB.",
    )
    b = _claim(
        subject="self@sv_1", dataset="", direction="UP", conditions="aggregate=mean",
        bucket="psnr_delta=0.14", text="The average PSNR improves by 0.14 dB.",
    )

    result = assess_pair(a, b)
    assert result.relationship == ContradictionType.SCOPE_DIFFERENCE

def test_metrics_without_overlap_need_a_value_on_both_sides():
    """PSNR vs SSIM is not an experimental incompatibility by itself: with no
    number on one side ("achieves the best or near-best performance") there is
    nothing to be incompatible with."""
    a = _claim(metric="psnr", bucket="psnr=+0.87")
    b = _claim(metric="ssim", bucket="")

    assert _relationship(a, b) == ContradictionType.INSUFFICIENT_EVIDENCE

def test_a_per_dataset_bucket_is_comparable_with_an_untagged_one():
    """`psnr_delta@csd=0.87` and `psnr_delta=0.5` are the same measure; the
    dataset tag exists to keep values apart inside one claim, and the dataset
    sets are compared before values. Treating them as different measures lost
    the comparison."""
    a = _claim(metric="psnr", direction="UP", conditions="backbone=cnn", bucket="psnr_delta@csd=0.87")
    b = _claim(metric="psnr", direction="UP", conditions="backbone=cnn", bucket="psnr_delta=0.5")

    assert _relationship(a, b) == ContradictionType.EXPERIMENTAL_INCOMPATIBILITY
