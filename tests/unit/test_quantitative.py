"""Deterministic quantitative evidence extraction (plan §15).

Numbers only become structured when a metric word and a value appear together;
guessing is worse than returning nothing, because these rows later gate
cross-paper comparisons.
"""

from __future__ import annotations

from research_os.documents.chunks import chunk_pages
from research_os.documents.loader import load_markdown
from research_os.research.evidence_extractor import HeuristicEvidenceExtractor
from research_os.research.quantitative import HeuristicQuantitativeExtractor

EXTRACTOR = HeuristicQuantitativeExtractor()


def test_extracts_metric_value_and_comparator():
    facts = EXTRACTOR.extract_from_text(
        "On SIDD, the method achieves 39.18 dB PSNR compared with 39.01 dB for the baseline.",
        evidence_id="e1",
    )

    assert len(facts) == 1
    fact = facts[0]
    assert fact.metric == "PSNR"
    assert fact.value == 39.18
    assert fact.comparator_value == 39.01
    assert fact.dataset == "SIDD"
    assert fact.unit == "dB"
    assert fact.protocol is None  # the unit is moved, not copied


def test_extracts_one_fact_per_metric_in_the_same_sentence():
    facts = EXTRACTOR.extract_from_text(
        "On the Rain100H benchmark, our method improves the baseline PSNR by 0.42 dB "
        "and SSIM by 0.013.",
        evidence_id="e2",
    )

    metrics = {f.metric for f in facts}
    assert {"PSNR", "SSIM"} <= metrics
    psnr = next(f for f in facts if f.metric == "PSNR")
    # "by 0.42 dB" is a gain, not an absolute 0.42 dB PSNR score.
    assert psnr.value is None
    assert psnr.delta == 0.42
    assert psnr.dataset == "Rain100H"
    assert psnr.unit == "dB"
    # SSIM is unitless here even though the sentence also mentions dB.
    ssim = next(f for f in facts if f.metric == "SSIM")
    assert ssim.unit is None
    assert ssim.delta == 0.013
    assert [f.seq for f in facts] == list(range(len(facts)))


def test_extracts_percent_unit():
    facts = EXTRACTOR.extract_from_text(
        "The method improves FID by 12.5% on the COCO dataset.", evidence_id="e3"
    )
    assert facts[0].metric == "FID"
    assert facts[0].value is None
    assert facts[0].delta == 12.5
    assert facts[0].unit == "percent"


def test_ignores_text_without_metric_or_value():
    assert EXTRACTOR.extract_from_text("We propose a gated attention block.", evidence_id="e4") == []
    assert EXTRACTOR.extract_from_text("PSNR is important for restoration.", evidence_id="e5") == []


def test_extract_from_evidence_links_back_to_evidence_id(tmp_path):
    fixture = tmp_path / "paper.md"
    fixture.write_text(
        "# Results\n\nOn SIDD our method achieves 39.18 dB PSNR compared with 39.01 dB for the baseline model.",
        encoding="utf-8",
    )
    chunks = chunk_pages(load_markdown(fixture), source_version_id="sv_q")
    evidence = HeuristicEvidenceExtractor().extract(chunks)

    facts = EXTRACTOR.extract(evidence)

    assert facts
    assert all(f.evidence_id == evidence[0].id for f in facts)


def test_delta_value_without_metric_is_captured():
    """78% of value statements never name a metric; without this pass the number
    stays unstructured and cannot be bucketed or compared at all."""
    rows = EXTRACTOR.extract_from_text(
        "The larger learning rate brings a gain of +0.44 dB (39.29 dB to 39.73 dB) on SIDD.",
        evidence_id="e1",
    )

    assert len(rows) == 1
    row = rows[0]
    assert row.metric is None
    assert row.delta == 0.44
    assert row.unit == "dB"
    assert row.dataset == "SIDD"
    # the surrounding range is still recorded, as comparator -> value
    assert row.comparator_value == 39.29
    assert row.value == 39.73


def test_delta_pass_does_not_duplicate_metric_rows():
    rows = EXTRACTOR.extract_from_text(
        "On Rain100H, our method improves PSNR by 0.42 dB.", evidence_id="e1"
    )

    assert len(rows) == 1
    assert rows[0].metric == "PSNR"
    assert rows[0].value is None
    assert rows[0].delta == 0.42


def test_delta_requires_a_gain_word():
    """'0.42 dB' alone is an absolute measurement, not a delta; guessing would
    invent gains that the paper never claimed."""
    rows = EXTRACTOR.extract_from_text(
        "The measured noise floor of the sensor is 0.42 dB on the calibration set.",
        evidence_id="e1",
    )

    assert rows == []
