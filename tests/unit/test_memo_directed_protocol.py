import pytest

from research_os.domain.models import QuantitativeEvidence
from research_os.reporting.memo import RunGraph, render_table_answer


def _answer(question):
    facts = {}
    for train, test, values in [
        ("OTS", "O-HAZE", (19.1,18.3)),
        ("ITS", "ITS", (33.3,32.0)),
        ("OTS", "OTS", (35.1,34.7)),
    ]:
        for method, value in zip(("AlphaNet", "BetaNet"), values):
            key = f"{method}:{train}:{test}"
            facts[key] = [QuantitativeEvidence(evidence_id=key,method=method,train_dataset=train,dataset=test,
                          metric="PSNR",table="Table 2",value=value,unit="dB",col_index=1)]
    graph = RunGraph(run_id="directed-qa",question_text="Compare AlphaNet and BetaNet PSNR " + question,
                     sources=[], evidence=[], claims=[], quantitative=facts)
    return "\n".join(render_table_answer(graph))


@pytest.mark.parametrize("question", ["on OTS\u2192O-HAZE","on OTS -> O-HAZE","trained on OTS, tested on O-HAZE"])
def test_exact_train_to_test_protocol(question):
    answer = _answer(question)
    assert "19.1 dB vs BetaNet 18.3 dB" in answer
    assert "trained on OTS" in answer and "35.1 dB" not in answer


@pytest.mark.parametrize("question", [
    "on O-HAZE\u2192OTS", "on ITS\u2192O-HAZE", "on UNKNOWN\u2192O-HAZE",
    "on OTS\u2192O-HAZE or ITS\u2192ITS", "trained on ITS with OTS\u2192O-HAZE",
])
def test_never_borrows_another_protocol(question):
    answer = _answer(question)
    assert "Cannot compare" in answer
    assert " vs " not in answer
