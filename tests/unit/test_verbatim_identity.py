"""Contract tests for the deterministic verbatim-support pre-pass."""

from __future__ import annotations

from research_os.reporting.verbatim_identity import (
    apply_verbatim_support,
    decide_verbatim_support,
    invalidating_note_text,
    normalize_identity,
)


def _claim(
    claim_id: str = "c1",
    claim_text: str = "MIRNet obtains a 3.27 dB gain over KinD.",
    evidence_text: str | None = None,
    **extra: object,
) -> dict[str, object]:
    return {
        "claim_id": claim_id,
        "claim_text": claim_text,
        "evidence_text": claim_text if evidence_text is None else evidence_text,
        **extra,
    }


def test_exact_match_is_supported_without_note() -> None:
    decision = decide_verbatim_support(_claim())
    assert decision.label == "supported"
    assert decision.reason == "verbatim_identity"
    assert decision.verbatim is True


def test_whitespace_and_linebreak_are_ignored() -> None:
    claim = _claim(
        claim_text="MIRNet obtains a 3.27 dB gain\nover KinD.",
        evidence_text="MIRNet obtains a 3.27 dB gain over KinD.",
    )
    decision = decide_verbatim_support(claim)
    assert decision.label == "supported"


def test_pdf_hyphen_join_is_normalized() -> None:
    claim = _claim(
        claim_text="Partic- ularly, the model is robust.",
        evidence_text="Particularly, the model is robust.",
    )
    decision = decide_verbatim_support(claim)
    assert decision.label == "supported"


def test_ligature_is_normalized() -> None:
    claim = _claim(
        claim_text="The signiﬁcant gain is stable.",
        evidence_text="The significant gain is stable.",
    )
    decision = decide_verbatim_support(claim)
    assert decision.label == "supported"


def test_changed_number_is_not_verbatim() -> None:
    decision = decide_verbatim_support(
        _claim(
            claim_text="MIRNet obtains a 3.27 dB gain over KinD.",
            evidence_text="MIRNet obtains a 3.29 dB gain over KinD.",
        )
    )
    assert decision.label is None
    assert decision.reason == "not_verbatim"


def test_changed_entity_is_not_verbatim() -> None:
    decision = decide_verbatim_support(
        _claim(
            claim_text="MIRNet obtains a 3.27 dB gain over KinD.",
            evidence_text="MIRNet obtains a 3.27 dB gain over DeepUPE.",
        )
    )
    assert decision.label is None
    assert decision.reason == "not_verbatim"


def test_invalidating_note_abstains() -> None:
    claim = _claim(
        claim_text=(
            "MIRNet obtains a 3.27 dB performance gain over KinD [124] on the LoL dataset "
            "and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset."
        ),
        source_excerpt=(
            "Note that the quantitative results reported in [100] are incorrect. "
            "The correct scores are later released by the original authors."
        ),
    )
    decision = decide_verbatim_support(claim)
    assert decision.label is None
    assert decision.reason == "invalidating_note"
    assert decision.invalidating_note_field == "source_excerpt"
    assert invalidating_note_text(claim) == "source_excerpt"


def test_ordinary_reference_note_does_not_abstain() -> None:
    claim = _claim(
        claim_text="MIRNet obtains a 3.27 dB gain over KinD.",
        source_excerpt="See [124] for the full experimental protocol.",
    )
    decision = decide_verbatim_support(claim)
    assert decision.label == "supported"
    assert decision.reason == "verbatim_identity"


def test_color_correction_does_not_abstain() -> None:
    claim = _claim(
        claim_text="We apply color correction to the input image.",
        source_excerpt="We apply color correction to the input image before evaluation.",
    )
    decision = decide_verbatim_support(claim)
    assert decision.label == "supported"
    assert decision.reason == "verbatim_identity"


def test_empty_text_abstains() -> None:
    decision = decide_verbatim_support(_claim(claim_text="", evidence_text=""))
    assert decision.label is None
    assert decision.reason == "empty_text"


def test_apply_verbatim_support_changes_only_verbatim_claims() -> None:
    labels = {"c1": "partial", "c2": "unclear", "c3": "supported"}
    claims = [
        _claim("c1"),
        _claim(
            "c2",
            claim_text="The result is 3.27 dB.",
            evidence_text="The result is 3.29 dB.",
        ),
        _claim("c3"),
    ]
    updated, report = apply_verbatim_support(labels, claims)
    assert updated["c1"] == "supported"
    assert updated["c2"] == "unclear"
    assert updated["c3"] == "supported"
    assert report["counts"]["changed_from_judge"] == 1
    assert report["counts"]["already_supported"] == 1
    assert report["changed"] == [{"claim_id": "c1", "from": "partial", "to": "supported"}]


def test_apply_verbatim_support_withholds_invalidating_note() -> None:
    labels = {"c1": "partial"}
    claims = [
        _claim(
            "c1",
            claim_text="MIRNet obtains 0.69 dB over DeepUPE5 [100].",
            source_excerpt="Note that the quantitative results reported in [100] are incorrect.",
        )
    ]
    updated, report = apply_verbatim_support(labels, claims)
    assert updated["c1"] == "partial"
    assert report["counts"]["withheld_invalidating_note"] == 1
    assert report["changed"] == []


def test_apply_verbatim_support_adds_label_for_prefiltered_claim() -> None:
    labels: dict[str, str] = {}
    claims = [_claim("c1")]
    updated, report = apply_verbatim_support(labels, claims)
    assert updated["c1"] == "supported"
    assert report["counts"]["added_without_label"] == 1


def test_digit_pair_collapse_does_not_create_false_verbatim() -> None:
    """Display cleaning collapses 2020 -> 20; identity must not."""

    decision = decide_verbatim_support(
        _claim(
            claim_text="The model was evaluated on 2020 images.",
            evidence_text="The model was evaluated on 20 images.",
        )
    )
    assert decision.label is None
    assert decision.reason == "not_verbatim"


def test_normalize_identity_keeps_number_difference() -> None:
    assert normalize_identity("3.27 dB") != normalize_identity("3.29 dB")
