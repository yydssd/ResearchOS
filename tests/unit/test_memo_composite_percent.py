from research_os.domain.models import QuantitativeEvidence
from research_os.reporting.memo import RunGraph, render_table_answer


def test_percent_measurements_preserve_scale_and_deltas_are_percentage_points():
    common = dict(metric="SSIM", table="Table 1", dataset="Set12", noise_sigma=15, col_index=2, unit="%")
    facts = [
        QuantitativeEvidence(evidence_id="a", method="AlphaNet", value=91.15, **common),
        QuantitativeEvidence(evidence_id="b", method="BetaNet", value=89.52, **common),
    ]
    graph = RunGraph(
        run_id="composite-percent", question_text="Compare AlphaNet and BetaNet SSIM on Set12 at sigma=15",
        sources=[], evidence=[], claims=[], quantitative={f.evidence_id: [f] for f in facts},
    )
    result = "\n".join(render_table_answer(graph))
    assert "91.15%" in result and "89.52%" in result
    assert "1.63 个百分点" in result
    assert "0.9115" not in result and "1.63%" not in result
