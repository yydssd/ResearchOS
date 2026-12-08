import pytest

from research_os.domain.enums import EvidenceType, SourceType
from research_os.domain.models import Evidence, QuantitativeEvidence, SourceVersion
from research_os.reporting.memo import RunGraph, render_table_answer


def graph_for_disagreement():
    sources = [
        SourceVersion(id="sv-later", work_id="w-later", title="RatUNet publication",
                      source_type=SourceType.PDF, arxiv_id="1000.0001v1"),
        SourceVersion(id="sv-original", work_id="w-original", title="IRCNN original",
                      source_type=SourceType.PDF, arxiv_id="1000.0002v1"),
    ]
    evidence = []
    facts = {}
    for key, source, page, table, method, value, column in [
        ("rat", sources[0], "p.12", "Table 2", "RatUNet", 34.20, 1),
        ("secondary", sources[0], "p.12", "Table 2", "IRCNN", 39.86, 1),
        ("primary", sources[1], "p.5", "Table 9", "IRCNN", 33.86, 4),
    ]:
        evidence.append(Evidence(
            id=key, source_version_id=source.id, chunk_id=f"ch-{source.id}", page_label=page,
            table=table, evidence_type=EvidenceType.TABLE, text=str(value),
            char_start=0, char_end=len(str(value)),
        ))
        facts[key] = [QuantitativeEvidence(
            evidence_id=key, dataset="CBSD68", table=table, metric="PSNR", column="PSNR", row=method,
            method=method, value=value, unit="dB", noise_sigma=15, col_index=column,
        )]
    return RunGraph(run_id="source-test", question_text="Compare RatUNet and IRCNN PSNR on CBSD68 at sigma=15",
                    sources=sources, evidence=evidence, claims=[], quantitative=facts)


def test_later_and_original_records_are_both_shown_without_a_winner():
    graph = graph_for_disagreement()
    answer = "\n".join(render_table_answer(graph))
    assert "Source disagreement for IRCNN" in answer
    assert "IRCNN original (p.5, Table 9) 33.86 dB" in answer
    assert "RatUNet publication (p.12, Table 2) 39.86 dB" in answer
    assert "Cannot declare a winner" in answer
    assert " vs " not in answer
    assert graph.quantitative["secondary"][0].value == 39.86


@pytest.mark.parametrize("different", [
    "dataset", "noise_sigma", "train_dataset", "metric", "unit", "protocol", "marker",
    "footnote", "unlocated", "same_work", "same_arxiv", "same_value",
])
def test_do_not_make_a_conflict_from_different_conditions_or_unverified_evidence(different):
    graph = graph_for_disagreement()
    primary = graph.quantitative["primary"][0]
    attrs = {
        "dataset": "BSD68", "noise_sigma": 50, "train_dataset": "DIV2K", "metric": "PSNR-Y",
        "unit": None, "protocol": "retrained", "marker": "*", "footnote": "different version",
    }
    if different in attrs:
        setattr(primary, different, attrs[different])
    elif different == "unlocated":
        graph.evidence[-1].char_end = None
    elif different == "same_work":
        graph.sources[1].work_id = graph.sources[0].work_id
    elif different == "same_arxiv":
        graph.sources[1].arxiv_id = "1000.0001v2"
    else:
        primary.value = 39.86
    answer = "\n".join(render_table_answer(graph))
    assert "Source disagreement" not in answer
    assert " vs " in answer


def test_two_baseline_records_do_not_prove_a_comparison_without_a_physical_anchor():
    graph = graph_for_disagreement()
    graph.quantitative["rat"][0].col_index = 7
    answer = "\n".join(render_table_answer(graph))
    assert "Source disagreement" not in answer
    assert " vs " not in answer
