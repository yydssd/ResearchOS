"""L3 coverage is a measurable number, not a call counter.

The 2026-12-04 real-model run reported `llm_calls=3` per task while DeepSeek
answered every call with 402 Insufficient Balance: three failed calls and three
successful ones produced the same scorecard. This metric counts papers whose
`missing_layers` no longer contains `L3`, i.e. descriptions that passed the four
defences, and names the failure kind when the number is short.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from research_os.benchmark.metrics import _method_description_coverage, method_description_coverage
from research_os.domain.enums import EventType, FailureType
from research_os.llm.base import DescriptionAttempt
from research_os.orchestration.supervisor import Supervisor, _provider_error_kind
from research_os.storage.database import session_scope
from research_os.storage.repositories import SqlEventRepository, SqlRunRepository

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def _profile(missing: list[str]):
    return SimpleNamespace(missing_layers=missing)


def _failure(failure_type: FailureType, message: str, **payload):
    return SimpleNamespace(
        event_type=EventType.FAILURE,
        failure_type=failure_type,
        message=message,
        payload=payload,
    )


def test_a_billing_error_is_visible_as_missing_coverage():
    profiles = [_profile([]), _profile(["L3"]), _profile(["L3"])]
    events = [
        _failure(
            FailureType.METHOD_DESCRIPTION_REJECTED,
            "L3 description failed: HTTP 402: Insufficient Balance",
            error_kind="billing",
        ),
        _failure(FailureType.METHOD_DESCRIPTION_SKIPPED, "budget", error_kind="billing"),
        _failure(FailureType.METHOD_DESCRIPTION_SKIPPED, "budget", error_kind="billing"),
    ]

    metric = _method_description_coverage(profiles, events, llm_calls=3)

    assert metric.status.value == "MEASURED"
    assert (metric.numerator, metric.denominator) == (1, 3)
    assert metric.value == 1 / 3
    assert "billing" in metric.note
    assert "402" in metric.note
    assert metric.details["rejected_calls"] == 1
    assert metric.details["skipped_profiles"] == 2


def test_no_describer_is_not_applicable_not_zero():
    metric = _method_description_coverage([_profile(["L3"])], [], llm_calls=0)

    assert metric.status.value == "NOT_APPLICABLE"
    assert metric.value is None


def test_no_profiles_is_not_applicable():
    metric = _method_description_coverage([], [], llm_calls=0)

    assert metric.status.value == "NOT_APPLICABLE"
    assert metric.denominator is None or metric.denominator == 0


def test_provider_errors_are_classified_without_vendor_prose():
    assert _provider_error_kind("HTTP 402: Insufficient Balance") == "billing"
    assert _provider_error_kind("Error code: 401 - invalid api key") == "auth"
    assert _provider_error_kind("429 Too Many Requests") == "rate_limit"
    assert _provider_error_kind("timeout talking to the model") == "timeout"
    assert _provider_error_kind("model returned invalid JSON") == "other"
    assert _provider_error_kind(None) == "other"


class DeadKeyDescriber:
    """Answers every call with the real 402 body; counts how often it is asked."""

    def __init__(self) -> None:
        self.calls = 0

    def describe(self, chunks):
        self.calls += 1
        return DescriptionAttempt(
            response=None,
            error="Error code: 402 - {'message': 'Insufficient Balance'}",
        )


def test_a_billing_failure_stops_the_remaining_papers(db, tmp_path):
    describer = DeadKeyDescriber()
    sources = [(str(FIXTURES / "named_paper.md"), f"p{i}", "markdown") for i in range(3)]
    with session_scope() as session:
        supervisor = Supervisor(session, method_describer=describer)
        run = supervisor.create_run(question_text="Does reuse help?", domain=None)
        supervisor.run_vertical_slice(run_id=run.id, sources=sources, reports_dir=tmp_path)
        run_id = run.id

    # One call proves the key is dead; the other two never reach the network.
    assert describer.calls == 1
    with session_scope() as session:
        events = SqlEventRepository(session).list_by_run(run_id)
        metric = method_description_coverage(session, run_id, SqlRunRepository(session).get(run_id).budget.llm_calls)
        stored = SqlRunRepository(session).get(run_id)

    assert stored.budget.llm_calls == 1
    assert metric.status.value == "MEASURED"
    assert metric.details["error_kinds"] == ["billing"]
    rejected = [e for e in events if e.failure_type == FailureType.METHOD_DESCRIPTION_REJECTED]
    skipped = [e for e in events if e.failure_type == FailureType.METHOD_DESCRIPTION_SKIPPED]
    assert len(rejected) == 1
    assert len(skipped) == 2
    assert all(e.payload.get("error_kind") == "billing" for e in rejected + skipped)
