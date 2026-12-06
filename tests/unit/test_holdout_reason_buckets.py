"""The holdout report must say why a pair got its label, not just how many."""

from __future__ import annotations

from types import SimpleNamespace

from scripts.holdout_contradiction_quality import _comparability, _reason_bucket


def _claim(identity_key: str, claim_id: str = "c_x"):
    return SimpleNamespace(id=claim_id, identity_key=identity_key)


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


def test_comparability_counts_cells_and_cross_paper_readings_separately():
    a = _claim("adair|image restoration|rain100l|psnr|UP||psnr=30.5", "c_a")
    b = _claim("mlmir|image restoration|rain100l|psnr|UP||psnr=30.1", "c_b")
    c = _claim("adair|image restoration|rain100l|psnr|UP||psnr=29.9", "c_c")
    report = _comparability([a, b, c], {"c_a": "p1", "c_b": "p2", "c_c": "p2"})
    assert report["cross_subject_cells"] == 1
    assert report["named_scoped_subjects"] == 2
    assert report["methods_in_two_papers"] == 1


def test_comparability_does_not_count_the_papers_own_method_as_named():
    claim = _claim("self@sv_1234|image restoration|rain100l|psnr|UP||psnr=30.5")
    report = _comparability([claim], {claim.id: "1234"})
    assert report["named_scoped_subjects"] == 0
    assert report["methods_in_two_papers"] == 0


def test_comparability_counts_down_claims_that_can_never_pair():
    claim = _claim("adair|||psnr|DOWN||psnr=29.0")
    report = _comparability([claim], {claim.id: "p1"})
    assert report["down_without_dataset"] == 1
