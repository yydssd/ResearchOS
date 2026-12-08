from dataclasses import replace

import pytest

from research_os.domain.enums import EvidenceType
from research_os.domain.models import Evidence, QuantitativeEvidence
from research_os.research.publication_corrections import (
    NoticeLocator, ReviewedCorrection, TableLocator, link_reviewed_correction,
)


def _inputs():
    spec = ReviewedCorrection(
        "Model-A", "TestSet", "PSNR",
        TableLocator("paper", "p.2", "Table 1", "Ours"),
        TableLocator("comparison", "p.4", "Table 7", "Model-A"),
        NoticeLocator("erratum", "md", "PSNR calculation bug"),
        NoticeLocator("comparison", "p.4", "authors released corrected scores"),
    )
    anchors = [
        Evidence(id="old", source_version_id="paper", page_label="p.2", table="Table 1",
                 evidence_type=EvidenceType.TABLE, text="Ours | PSNR 29.1"),
        Evidence(id="new", source_version_id="comparison", page_label="p.4", table="Table 7",
                 evidence_type=EvidenceType.TABLE, text="Model-A | PSNR 22.6"),
        Evidence(id="notice", source_version_id="erratum", page_label="md",
                 text="We found a PSNR calculation bug."),
        Evidence(id="note", source_version_id="comparison", page_label="p.4",
                 text="The authors released corrected scores."),
    ]
    anchors = [e.model_copy(update={"chunk_id": e.id, "char_start": 0, "char_end": len(e.text)})
               for e in anchors]
    facts = [
        QuantitativeEvidence(evidence_id="old", dataset="TestSet", metric="PSNR", value=29.1,
                             table="Table 1", row="Ours"),
        QuantitativeEvidence(evidence_id="new", dataset="TestSet", metric="PSNR", value=22.6,
                             method="model-a", table="Table 7", row="Model-A"),
    ]
    return spec, facts, anchors


def test_reviewed_revision_is_directed_and_preserves_original_cell():
    spec, facts, evidence = _inputs()
    result = link_reviewed_correction(spec, reversed(facts), reversed(evidence))
    assert result is not None
    assert (result.original_fact.value, result.corrected_fact.value) == (29.1, 22.6)
    assert result.original_fact.method is None
    assert result.authority.id == "notice"
    assert result.comparator_note.id == "note"


@pytest.mark.parametrize("update", [
    {"method": "Other"}, {"dataset": "Other"}, {"metric": "PSNR-Y"},
    {"protocol": "zero-shot"}, {"value": 29.1}, {"row": "Model-A-lite"},
])
def test_reviewed_revision_abstains_on_different_scope(update):
    spec, facts, evidence = _inputs()
    facts[1] = facts[1].model_copy(update=update)
    assert link_reviewed_correction(spec, facts, evidence) is None


def test_revision_requires_both_located_notices_and_unique_cells():
    spec, facts, evidence = _inputs()
    for items in (evidence[:-1], evidence[:2] + evidence[3:]):
        assert link_reviewed_correction(spec, facts, items) is None
    assert link_reviewed_correction(spec, facts + facts[:1], evidence) is None
    evidence[-1] = evidence[-1].model_copy(update={"char_end": None})
    assert link_reviewed_correction(spec, facts, evidence) is None


def test_reviewed_mapping_cannot_override_a_conflicting_original_subject():
    spec, facts, evidence = _inputs()
    facts[0] = facts[0].model_copy(update={"method": "Other"})
    assert link_reviewed_correction(spec, facts, evidence) is None
    assert link_reviewed_correction(replace(spec, method=""), facts, evidence) is None

