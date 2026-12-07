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


def test_collapses_a_value_duplicated_by_html():
    """arXiv HTML often repeats a number as 30.3730.37; that is one value."""
    rows = EXTRACTOR.extract_from_text(
        "The L-H unit boosts the performance to 30.3730.37 dB PSNR.", evidence_id="e6"
    )

    assert len(rows) == 1
    assert rows[0].metric == "PSNR"
    assert rows[0].value == 30.37
    assert rows[0].delta is None


def test_collapses_a_duplicated_gain():
    rows = EXTRACTOR.extract_from_text(
        "Our method improves PSNR by 1.861.86 dB over PromptIR.", evidence_id="e7"
    )

    assert len(rows) == 1
    assert rows[0].value is None
    assert rows[0].delta == 1.86


def test_a_citation_number_is_not_a_metric_value():
    rows = EXTRACTOR.extract_from_text(
        "The best PSNR and SSIM [63] are highlighted.", evidence_id="e8"
    )

    assert rows == []


def test_score_of_is_not_a_gain():
    rows = EXTRACTOR.extract_from_text(
        "This strategy provides PSNR of 30.59, which is 0.65 dB lower.",
        evidence_id="e9",
    )

    assert len(rows) == 1
    assert rows[0].value == 30.59
    assert rows[0].delta is None


def test_a_dataset_name_is_not_a_metric_value():
    rows = EXTRACTOR.extract_from_text(
        "Our model achieves the best PSNR on Rain100L with improvements of 2.58 dB.",
        evidence_id="e10",
    )

    assert all(row.value != 100.0 for row in rows)
    assert any(row.delta == 2.58 for row in rows)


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
    stays unstructured and cannot be bucketed or compared at all. A gain in dB
    with no metric named is PSNR (dB is PSNR's unit), so the metric is inferred
    rather than left None."""
    rows = EXTRACTOR.extract_from_text(
        "The larger learning rate brings a gain of +0.44 dB (39.29 dB to 39.73 dB) on SIDD.",
        evidence_id="e1",
    )

    assert len(rows) == 1
    row = rows[0]
    assert row.metric == "PSNR"
    assert row.delta == 0.44
    assert row.unit == "dB"
    assert row.dataset == "SIDD"
    # the surrounding range is still recorded, as comparator -> value
    assert row.comparator_value == 39.29
    assert row.value == 39.73


def test_a_signed_ssim_gain_is_a_delta_not_a_score():
    """'+0.024 SSIM' is a gain over a baseline, not an absolute 0.024 score."""
    rows = EXTRACTOR.extract_from_text(
        "It also achieves clear gains in low-light enhancement, attaining "
        "+0.015 and +0.024 SSIM over AdaIR and DFPIR, respectively.",
        evidence_id="e1",
    )

    ssim = next(row for row in rows if row.metric == "SSIM")
    assert ssim.value is None
    assert ssim.delta == 0.024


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


def test_a_gain_word_does_not_turn_absolute_scores_into_deltas():
    """'improves ... 17.7 dB zero-shot' is a score, not a 17.7 dB gain."""
    rows = EXTRACTOR.extract_from_text(
        "It improves over the editor it is built on: on dehazing, Qwen-Image-Edit "
        "scores 17.7 dB zero-shot and 24.7 dB after adaptation.",
        evidence_id="e1",
    )
    margin = EXTRACTOR.extract_from_text(
        "The margin is largest on low-light, 21.3 against 16.3 dB.",
        evidence_id="e2",
    )

    assert [row for row in rows + margin if row.delta is not None] == []


def test_a_time_index_is_not_a_psnr_value():
    """'t = 600' is a sampling step, not a 600 dB PSNR."""
    rows = EXTRACTOR.extract_from_text(
        "When the sampling time reaches t = 600, the PSNR between the predicted "
        "X0 and the ground truth reaches a significant value.",
        evidence_id="e1",
    )

    assert rows == []


def test_an_ssim_above_one_is_not_a_score():
    rows = EXTRACTOR.extract_from_text(
        "PSNR ↑ 20.4513 20.1860 and SSIM ↑ 18.2891 18.2890.",
        evidence_id="e1",
    )

    assert rows == []


def test_a_slash_metric_pair_binds_each_value_to_its_metric():
    rows = EXTRACTOR.extract_from_text(
        "Using only the WTB provides an average PSNR/SSIM of 32.68/0.922.",
        evidence_id="e1",
    )

    assert [(row.metric, row.value) for row in rows] == [
        ("PSNR", 32.68),
        ("SSIM", 0.922),
    ]


def test_enumerated_gains_are_zipped_onto_their_datasets():
    """'on A, B, C, and D ... improvements of w, x, y, and z dB' is one gain per
    dataset. Keeping only the first number attributed the Rain100L gain to all
    four datasets and dropped the other three (CP-15, 2503.17915)."""
    rows = EXTRACTOR.extract_from_text(
        "Notably, our model achieves the best PSNR on Rain100L, SOTS, GoPro, and LOL "
        "datasets, with improvements of 2.58 dB, 5.64 dB, 1.04 dB, and 2.12 dB over "
        "the previous best model, IDR [65].",
        evidence_id="e1",
    )

    assert [(r.dataset, r.metric, r.delta) for r in rows] == [
        ("Rain100L", "PSNR", 2.58),
        ("SOTS", "PSNR", 5.64),
        ("GoPro", "PSNR", 1.04),
        ("LOL", "PSNR", 2.12),
    ]


def test_enumeration_zip_requires_matching_counts():
    """Three datasets but two gains is not a zip; the conservative single-value
    reading is kept rather than guessing which dataset each gain belongs to."""
    rows = EXTRACTOR.extract_from_text(
        "Our model improves PSNR on Rain100L, SOTS, and GoPro by 2.58 dB and 5.64 dB.",
        evidence_id="e1",
    )

    assert len(rows) == 1
    assert rows[0].delta == 2.58


def test_a_single_named_metric_is_attached_to_a_far_delta():
    """The metric pass needs the number near the metric word; an enumerated gain
    list sits far from 'PSNR'. One distinct metric word is an unambiguous
    attribution, so the delta is no longer stored as metric=None."""
    rows = EXTRACTOR.extract_from_text(
        "The best PSNR is achieved on SIDD, with an improvement of 0.44 dB.",
        evidence_id="e1",
    )

    assert len(rows) == 1
    assert rows[0].metric == "PSNR"
    assert rows[0].delta == 0.44


def test_two_named_metrics_leave_a_db_gain_ambiguous():
    """With two metric words named the dB gain cannot be attributed to one of
    them, so the metric stays None rather than guessing PSNR."""
    from research_os.research.quantitative import _delta_facts

    rows = _delta_facts(
        "Both PSNR and SSIM improve, with a gain of 0.44 dB.",
        evidence_id="e1",
        dataset="SIDD",
        comparator=None,
        method=None,
    )

    assert len(rows) == 1
    assert rows[0].metric is None
    assert rows[0].delta == 0.44

def test_values_before_the_dataset_list_are_zipped_in_order():
    """DVANet 2606.19097: "improves the PSNR by 0.87 dB, 0.55 dB, and 0.22 dB
    on the CSD, SRRS, and Snow100K datasets". The old reader kept one row
    (0.87 on CSD) while the claim still named all three datasets."""
    rows = EXTRACTOR.extract_from_text(
        "Compared with the best competing methods, DVANet improves the PSNR by "
        "0.87 dB, 0.55 dB, and 0.22 dB on the CSD, SRRS, and Snow100K datasets, "
        "respectively.",
        evidence_id="e1",
    )

    assert [(r.dataset, r.metric, r.delta, r.value) for r in rows] == [
        ("CSD", "PSNR", 0.87, None),
        ("SRRS", "PSNR", 0.55, None),
        ("Snow100K", "PSNR", 0.22, None),
    ]


def test_an_enumeration_with_mismatched_counts_keeps_one_row():
    """Two values, three datasets: the mapping is unknown, so the conservative
    single-value reading wins. A wrong pairing is worse than a missing one."""
    rows = EXTRACTOR.extract_from_text(
        "DVANet improves the PSNR by 0.87 dB and 0.55 dB on the CSD, SRRS, and "
        "Snow100K datasets.",
        evidence_id="e1",
    )

    assert len(rows) == 1

def test_a_per_setting_number_is_not_zipped_onto_a_benchmark_list():
    """FIT 2608.06832: three numbers, three benchmark names, but the numbers
    measure *settings* ("30.72 dB average PSNR on the five-degradation
    setting"), and the last is a span bound. Zipping them put 1.1 dB on GoPro."""
    rows = EXTRACTOR.extract_from_text(
        "On five standard benchmarks (BSD68, Rain100L, SOTS, GoPro, and LOLv1), "
        "FIT achieves 30.72 dB average PSNR on the five-degradation setting and "
        "32.83 dB on the three-degradation setting, outperforming recent methods "
        "by +0.5∼1.1 dB.",
        evidence_id="e1",
    )

    assert [(r.dataset, r.metric, r.value, r.delta) for r in rows] == [
        (None, "PSNR", 30.72, None)
    ]


def test_a_gain_span_is_not_read_as_its_upper_bound():
    """'by 0.48–0.57 dB' has no single value; storing 0.57 turned a bound into a
    measurement, and '+0.5∼1.1 dB' turned one into an absolute PSNR of 1.1."""
    rows = EXTRACTOR.extract_from_text(
        "Although the three degradations are absent from training, FIT improves "
        "over JIT by 0.48–0.57 dB on them.",
        evidence_id="e1",
    )

    assert rows == []


def test_a_from_to_absolute_range_keeps_both_ends():
    """'from 30.52 dB to 29.29 dB' is a before/after score, not a bound: the
    span guard must not eat it."""
    rows = EXTRACTOR.extract_from_text(
        "PSNR drops from 30.52 dB to 29.29 dB after removing the module.",
        evidence_id="e1",
    )

    assert [(r.value, r.comparator_value) for r in rows] == [(29.29, 30.52)]


def test_an_average_over_several_benchmarks_has_no_single_dataset():
    """A mean over benchmarks is not any one benchmark's score."""
    rows = EXTRACTOR.extract_from_text(
        "On SIDD and DND, average PSNR 30.7 dB across all settings.",
        evidence_id="e1",
    )

    assert [(r.dataset, r.value) for r in rows] == [(None, 30.7)]

def test_a_value_after_a_comma_belongs_to_the_next_metric():
    """'(32.24dB PSNR, 0.9392 SSIM)' used to give PSNR the SSIM score: the next
    cell's number was one character nearer than the value before the unit."""
    rows = EXTRACTOR.extract_from_text(
        "Employing LDRConv with a patch size of 2 results in similar outcomes "
        "(32.24dB PSNR, 0.9392 SSIM), indicating that limited context hinders "
        "dynamic range adaptation.",
        evidence_id="e1",
    )

    assert [(r.metric, r.value) for r in rows] == [("PSNR", 32.24), ("SSIM", 0.9392)]


def test_a_metric_without_a_number_in_its_own_cell_falls_back_to_distance():
    """The cell rule must not cut off the value-before order: 'PSNR by 0.42 dB'
    still binds, and a comparator before the comma stays out of the cell."""
    gain = EXTRACTOR.extract_from_text(
        "Compared with PromptIR, our method improves PSNR by 0.42 dB on SIDD.",
        evidence_id="e1",
    )
    score = EXTRACTOR.extract_from_text(
        "Compared with 39.01 dB, the proposed method reaches 39.18 dB PSNR on SIDD.",
        evidence_id="e1",
    )

    assert [(r.metric, r.delta) for r in gain] == [("PSNR", 0.42)]
    assert [(r.metric, r.value) for r in score] == [("PSNR", 39.18)]

def test_a_metric_respectively_list_binds_each_value_to_its_metric():
    """SSIM used to receive the PSNR gain: 0.42 dB was nearer than 0.013."""
    rows = EXTRACTOR.extract_from_text(
        "On SIDD, it improves PSNR and SSIM by 0.42 dB and 0.013, respectively.",
        evidence_id="e1",
    )

    assert [(r.metric, r.delta) for r in rows] == [("PSNR", 0.42), ("SSIM", 0.013)]


def test_a_metric_respectively_list_can_state_absolute_scores():
    rows = EXTRACTOR.extract_from_text(
        "PSNR and SSIM are 39.18 dB and 0.95, respectively, on SIDD.",
        evidence_id="e1",
    )

    assert [(r.metric, r.value) for r in rows] == [("PSNR", 39.18), ("SSIM", 0.95)]


def test_a_metric_respectively_list_requires_matching_counts():
    """Two metrics and one value is not a list; the old single-value reading
    stays rather than inventing a second number."""
    rows = EXTRACTOR.extract_from_text(
        "It improves PSNR and SSIM by 0.42 dB on SIDD.",
        evidence_id="e1",
    )

    assert [(r.metric, r.delta) for r in rows] == [("PSNR", 0.42), ("SSIM", 0.42)]

def test_a_table_or_figure_number_is_not_a_score():
    """'summarized in Table 1 and Table 2' used to zip PSNR=1, SSIM=2; the
    metric list must ignore pointers."""
    rows = EXTRACTOR.extract_from_text(
        "PSNR and SSIM metrics are summarized in Table 1 and Table 2 for SIDD "
        "and DND, respectively.",
        evidence_id="e1",
    )
    curve = EXTRACTOR.extract_from_text(
        "Fig. 7: validation PSNR curves of the ablation variants.",
        evidence_id="e1",
    )

    assert rows == []
    assert [(r.metric, r.value) for r in curve] == []


def test_a_real_gain_after_a_table_reference_still_binds():
    rows = EXTRACTOR.extract_from_text(
        "Table 7(b) demonstrates gains of 1.58 dB PSNR over the baseline.",
        evidence_id="e1",
    )

    assert [(r.metric, r.value, r.delta) for r in rows] == [("PSNR", None, 1.58)]
