"""The holdout report must say why a pair got its label, not just how many."""

from __future__ import annotations

from scripts.holdout_contradiction_quality import _reason_bucket


def test_opposite_direction_branches_are_counted_apart_from_scope_branches():
    assert _reason_bucket("opposite direction, but no condition kind is shared, so the setup cannot be the same one") == "opposite: no shared kind"
    assert _reason_bucket("opposite direction, but kind(s) arm not confirmed on both sides") == "opposite: kind not confirmed"
    assert _reason_bucket("opposite direction, but side A is an ablation variant whose arm referent is not resolved; cannot confirm the same arm") == "opposite: unresolved arm"


def test_the_common_scope_labels_keep_their_own_buckets():
    assert _reason_bucket("dataset differs: Rain100H vs SOTS") == "dataset differs"
    assert _reason_bucket("side A reports an average over tasks/settings, not a single benchmark") == "aggregate scope"
    assert _reason_bucket("conditions differ: arm=x vs arm=y") == "conditions differ"
    assert _reason_bucket("same scope, reported values differ: psnr=1 vs psnr=2; ...") == "value conflict, no direction"
    assert _reason_bucket("direction not stated on side A") == "direction not stated"


def test_an_unknown_explanation_is_never_silently_dropped():
    assert _reason_bucket("something new") == "other"
