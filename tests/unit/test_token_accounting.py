"""Red tests for P3 (token accounting).

Pins the frozen contract for LLM usage capture end to end:

1. ``ResearchBudget`` carries optional ``llm_input_tokens`` / ``llm_output_tokens``
   that default to ``None`` (never ``0``) and survive legacy JSON rows.
2. ``DescriptionAttempt`` carries optional per-call prompt/completion tokens.
3. ``OpenAICompatibleProvider`` exposes the last call's usage after ``generate()``.
4. ``Supervisor._spend_llm`` accumulates only non-None token counts and persists
   the budget JSON; a missing usage must leave the stored counters untouched.
5. ``cost_report`` reports the three-state token metrics plus a total, following
   the NOT_APPLICABLE / NOT_MEASURED / MEASURED rules.
6. No DDL: the ``runs`` table keeps its original six columns and a JSON budget.

Only ``tests/`` is touched in this round; ``src/`` and ``scripts/`` stay as-is,
so every feature assertion below fails against the current implementation.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx

from research_os.benchmark.metrics import MetricStatus, cost_report
from research_os.domain.enums import FailureType
from research_os.domain.models import (
    ResearchBudget,
    ResearchQuestion,
    new_id,
)
from research_os.llm.base import DescriptionAttempt, Message, MethodDescriptionResponse
from research_os.llm.describer import AsyncProviderDescriber
from research_os.llm.openai_compat import OpenAICompatibleProvider
from research_os.orchestration.supervisor import Supervisor
from research_os.reporting.memo import RunGraph
from research_os.storage import tables
from research_os.storage.database import get_engine, session_scope
from research_os.storage.repositories import (
    SqlEventRepository,
    SqlQuestionRepository,
    SqlRunRepository,
)

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"

MESSAGES = [Message(role="system", content="s"), Message(role="user", content="u")]


def _provider(handler) -> OpenAICompatibleProvider:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        api_key="k",
        model="m",
        client=client,
    )


def _completions_response(usage: dict | None) -> httpx.Response:
    body: dict = {"choices": [{"message": {"content": json.dumps({"points": []})}}]}
    if usage is not None:
        body["usage"] = usage
    return httpx.Response(200, json=body)


def _seed_run(session, budget: dict) -> str:
    """Persist a run row with an explicit budget dict, bypassing the pydantic model."""
    question = ResearchQuestion(question="Token accounting seed question")
    SqlQuestionRepository(session).create(question)
    run_id = new_id("run")
    session.add(
        tables.RunRow(
            id=run_id,
            question_id=question.id,
            status="COMPLETED",
            current_phase="completed",
            warnings=[],
            budget=budget,
        )
    )
    session.flush()
    return run_id


def _empty_graph() -> RunGraph:
    return RunGraph(run_id="seed", question_text="q", sources=[], evidence=[], claims=[])


# --------------------------------------------------------------------------- #
# T1: budget defaults and legacy JSON deserialization
# --------------------------------------------------------------------------- #


def test_budget_token_fields_default_to_none_not_zero():
    budget = ResearchBudget()
    assert budget.llm_input_tokens is None
    assert budget.llm_output_tokens is None

    legacy = ResearchBudget.model_validate({"llm_calls": 3})
    assert legacy.llm_input_tokens is None
    assert legacy.llm_output_tokens is None
    assert legacy.llm_input_tokens != 0
    assert legacy.llm_output_tokens != 0


# --------------------------------------------------------------------------- #
# T2: three-state cost_report token metrics
# --------------------------------------------------------------------------- #


def test_cost_report_token_states_not_applicable_not_measured_measured(db):
    with session_scope() as session:
        run_zero = _seed_run(session, {"llm_calls": 0})
        run_none = _seed_run(
            session,
            {"llm_calls": 3, "llm_input_tokens": None, "llm_output_tokens": None},
        )
        run_measured = _seed_run(
            session,
            {"llm_calls": 3, "llm_input_tokens": 12, "llm_output_tokens": 5},
        )

        graph = _empty_graph()
        report_zero = cost_report(session, graph, run_zero)
        report_none = cost_report(session, graph, run_none)
        report_measured = cost_report(session, graph, run_measured)

    # llm_calls == 0 -> NOT_APPLICABLE, value None.
    for key in ("llm_input_tokens", "llm_output_tokens", "llm_total_tokens"):
        assert report_zero[key]["status"] == MetricStatus.NOT_APPLICABLE.value
        assert report_zero[key]["value"] is None

    # llm_calls > 0 but either token missing -> NOT_MEASURED, value None.
    for key in ("llm_input_tokens", "llm_output_tokens", "llm_total_tokens"):
        assert report_none[key]["status"] == MetricStatus.NOT_MEASURED.value
        assert report_none[key]["value"] is None

    # Both present -> MEASURED; total is the integer sum.
    assert report_measured["llm_input_tokens"]["status"] == MetricStatus.MEASURED.value
    assert report_measured["llm_input_tokens"]["value"] == 12
    assert isinstance(report_measured["llm_input_tokens"]["value"], int)
    assert report_measured["llm_output_tokens"]["status"] == MetricStatus.MEASURED.value
    assert report_measured["llm_output_tokens"]["value"] == 5
    assert isinstance(report_measured["llm_output_tokens"]["value"], int)
    assert report_measured["llm_total_tokens"]["status"] == MetricStatus.MEASURED.value
    assert report_measured["llm_total_tokens"]["value"] == 17
    assert isinstance(report_measured["llm_total_tokens"]["value"], int)


# --------------------------------------------------------------------------- #
# T3: provider usage capture
# --------------------------------------------------------------------------- #


def test_provider_captures_usage_tokens_or_reports_none():
    full = _provider(lambda request: _completions_response({"prompt_tokens": 12, "completion_tokens": 5}))
    asyncio.run(full.generate(MESSAGES))
    assert full.last_prompt_tokens == 12
    assert full.last_completion_tokens == 5
    # No price table configured: cost stays None even when usage is present.
    assert full.last_cost_usd is None

    empty_usage = _provider(lambda request: _completions_response({}))
    asyncio.run(empty_usage.generate(MESSAGES))
    assert empty_usage.last_prompt_tokens is None
    assert empty_usage.last_completion_tokens is None

    no_usage = _provider(lambda request: _completions_response(None))
    asyncio.run(no_usage.generate(MESSAGES))
    assert no_usage.last_prompt_tokens is None
    assert no_usage.last_completion_tokens is None


# --------------------------------------------------------------------------- #
# T4: supervisor accumulation and persistence
# --------------------------------------------------------------------------- #


def test_supervisor_accumulates_only_non_none_tokens_and_persists(db):
    with session_scope() as session:
        supervisor = Supervisor(session)
        run = supervisor.create_run(question_text="Token accumulation question", domain=None)

        supervisor._spend_llm(run, None, prompt_tokens=12, completion_tokens=5)
        assert run.budget.llm_input_tokens == 12
        assert run.budget.llm_output_tokens == 5

        # A call with no usage must keep the existing counters, not zero them.
        supervisor._spend_llm(run, None, prompt_tokens=None, completion_tokens=None)
        assert run.budget.llm_input_tokens == 12
        assert run.budget.llm_output_tokens == 5

        supervisor._spend_llm(run, None, prompt_tokens=7, completion_tokens=3)
        assert run.budget.llm_input_tokens == 19
        assert run.budget.llm_output_tokens == 8

        stored = SqlRunRepository(session).get(run.id)
        assert stored.budget.llm_input_tokens == 19
        assert stored.budget.llm_output_tokens == 8


# --------------------------------------------------------------------------- #
# T5: zero DDL on the runs table
# --------------------------------------------------------------------------- #


def test_runs_table_schema_is_unchanged(db):
    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.exec_driver_sql("PRAGMA table_info(runs)").fetchall()

    columns = {row[1] for row in rows}
    assert columns == {
        "id",
        "question_id",
        "status",
        "current_phase",
        "warnings",
        "budget",
    }
    budget_type = next(row[2] for row in rows if row[1] == "budget")
    assert "JSON" in budget_type.upper()


# --------------------------------------------------------------------------- #
# T6: DescriptionAttempt carries usage tokens
# --------------------------------------------------------------------------- #


def test_description_attempt_carries_prompt_and_completion_tokens():
    attempt = DescriptionAttempt(
        response=MethodDescriptionResponse(), prompt_tokens=3, completion_tokens=2
    )

    assert attempt.prompt_tokens == 3
    assert attempt.completion_tokens == 2

    default = DescriptionAttempt(response=None)
    assert default.prompt_tokens is None
    assert default.completion_tokens is None


# --------------------------------------------------------------------------- #
# T7: end-to-end wiring — the describer call chain carries usage into budget
# --------------------------------------------------------------------------- #


def test_describer_call_chain_carries_usage_to_budget(db, tmp_path):
    """Real provider behind the supervisor's describer injection point.

    Chain under test: Supervisor L3 loop -> ``AsyncProviderDescriber.describe``
    -> ``OpenAICompatibleProvider.generate`` (MockTransport, usage 120/30) ->
    ``DescriptionAttempt`` tokens -> ``Supervisor._spend_llm`` -> ``run.budget``,
    persisted to the ``runs.budget`` JSON row. Only the method-acquisition stage
    is exercised; the local vertical slice ingests one fixture markdown, the
    same bring-up as ``tests/integration/test_method_description_run.py``.
    """
    provider = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        api_key="k",
        model="m",
        client=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: _completions_response(
                    {"prompt_tokens": 120, "completion_tokens": 30}
                )
            )
        ),
    )
    describer = AsyncProviderDescriber(provider)

    with session_scope() as session:
        supervisor = Supervisor(session, method_describer=describer)
        run = supervisor.create_run(question_text="Does reuse help?", domain=None)
        supervisor.run_vertical_slice(
            run_id=run.id,
            sources=[(str(FIXTURES / "named_paper.md"), "named", "markdown")],
            reports_dir=tmp_path,
        )

        run = SqlRunRepository(session).get(run.id)
        assert run.budget.llm_calls == 1
        assert run.budget.llm_input_tokens == 120
        assert run.budget.llm_output_tokens == 30

        stored = SqlRunRepository(session).get(run.id)
        assert stored.budget.llm_calls == 1
        assert stored.budget.llm_input_tokens == 120
        assert stored.budget.llm_output_tokens == 30


# --------------------------------------------------------------------------- #
# T8: mixed usage marks NOT_MEASURED but keeps the retained numbers
# --------------------------------------------------------------------------- #


def test_mixed_usage_marks_not_measured_but_keeps_numbers(db):
    """One complete call followed by one usage-less call.

    The retained counters (12/5) must not be zeroed; only the completeness flag
    flips to False, which drives the report to NOT_MEASURED/None. A fresh run
    with a single complete call is the positive control: MEASURED with the sum.
    """
    with session_scope() as session:
        supervisor = Supervisor(session)
        run = supervisor.create_run(question_text="Mixed usage accounting question", domain=None)

        supervisor._spend_llm(run, None, prompt_tokens=12, completion_tokens=5)
        supervisor._spend_llm(run, None, prompt_tokens=None, completion_tokens=None)

        run = SqlRunRepository(session).get(run.id)
        assert run.budget.llm_calls == 2
        assert run.budget.llm_input_tokens == 12
        assert run.budget.llm_output_tokens == 5
        assert run.budget.llm_token_usage_complete is False

        report = cost_report(session, _empty_graph(), run.id)
        for key in ("llm_input_tokens", "llm_output_tokens", "llm_total_tokens"):
            assert report[key]["status"] == MetricStatus.NOT_MEASURED.value
            assert report[key]["value"] is None

        # Positive control: one complete call -> complete, MEASURED, total 17.
        good = supervisor.create_run(question_text="Complete usage control question", domain=None)
        supervisor._spend_llm(good, None, prompt_tokens=12, completion_tokens=5)
        good = SqlRunRepository(session).get(good.id)
        assert good.budget.llm_token_usage_complete is True

        report_good = cost_report(session, _empty_graph(), good.id)
        assert report_good["llm_input_tokens"]["status"] == MetricStatus.MEASURED.value
        assert report_good["llm_input_tokens"]["value"] == 12
        assert report_good["llm_output_tokens"]["status"] == MetricStatus.MEASURED.value
        assert report_good["llm_output_tokens"]["value"] == 5
        assert report_good["llm_total_tokens"]["status"] == MetricStatus.MEASURED.value
        assert report_good["llm_total_tokens"]["value"] == 17


# --------------------------------------------------------------------------- #
# T9: a schema-failed call still accounts its usage; no value leaks between calls
# --------------------------------------------------------------------------- #


def _invalid_schema_response(usage: dict | None) -> httpx.Response:
    body: dict = {
        "choices": [{"message": {"content": json.dumps({"points": "not-a-list"})}}]
    }
    if usage is not None:
        body["usage"] = usage
    return httpx.Response(200, json=body)


def test_schema_failure_still_accounts_usage(db, tmp_path):
    """A rejected (schema-invalid) answer must still book the reported usage.

    The provider returns a syntactically valid JSON body that fails
    ``MethodDescriptionResponse`` validation; the adapter's failure branch must
    forward ``last_prompt_tokens/last_completion_tokens`` onto the attempt, and
    the supervisor must count them into the budget. A ``METHOD_DESCRIPTION_REJECTED``
    event proves the response really took the failure branch, not a silent success.
    """
    provider = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        api_key="k",
        model="m",
        client=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: _invalid_schema_response(
                    {"prompt_tokens": 120, "completion_tokens": 30}
                )
            )
        ),
    )
    describer = AsyncProviderDescriber(provider)

    with session_scope() as session:
        supervisor = Supervisor(session, method_describer=describer)
        run = supervisor.create_run(question_text="Schema failure accounting question", domain=None)
        supervisor.run_vertical_slice(
            run_id=run.id,
            sources=[(str(FIXTURES / "named_paper.md"), "named", "markdown")],
            reports_dir=tmp_path,
        )

        run = SqlRunRepository(session).get(run.id)
        assert run.budget.llm_calls == 1
        assert run.budget.llm_input_tokens == 120
        assert run.budget.llm_output_tokens == 30
        assert run.budget.llm_token_usage_complete is True

        events = SqlEventRepository(session).list_by_run(run.id)
        assert any(
            event.failure_type == FailureType.METHOD_DESCRIPTION_REJECTED for event in events
        )

        stored = SqlRunRepository(session).get(run.id)
        assert stored.budget.llm_input_tokens == 120
        assert stored.budget.llm_output_tokens == 30
        assert stored.budget.llm_token_usage_complete is True

    # Leak counterexample: same provider, first a complete success, then an
    # usage-less invalid schema. The second attempt's tokens must be None, not
    # the previous call's 120/30.
    calls = {"n": 0}

    def leak_handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return _completions_response({"prompt_tokens": 120, "completion_tokens": 30})
        return _invalid_schema_response(None)

    leak_provider = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        api_key="k",
        model="m",
        client=httpx.AsyncClient(transport=httpx.MockTransport(leak_handler)),
    )
    leak_describer = AsyncProviderDescriber(leak_provider)

    first = leak_describer.describe([])
    second = leak_describer.describe([])
    assert first.prompt_tokens == 120
    assert first.completion_tokens == 30
    assert second.prompt_tokens is None
    assert second.completion_tokens is None


# --------------------------------------------------------------------------- #
# T10: early HTTP failure must not leak the previous call's usage (reset guard)
# --------------------------------------------------------------------------- #


def test_early_http_failure_after_success_does_not_leak_usage(db):
    """Mutant guard for the start-of-call reset in ``generate()``.

    ``OpenAICompatibleProvider.generate`` resets ``last_cost_usd`` /
    ``last_prompt_tokens`` / ``last_completion_tokens`` at the top of every call
    (``src/research_os/llm/openai_compat.py:51-53``). A call that fails BEFORE
    the usage block runs here - non-200 status, unparseable JSON, or timeout -
    must therefore surface ``None`` on the attempt, not the previous call's
    stale 120/30. The adapter's failure branch forwards whatever the provider
    left behind (``src/research_os/llm/describer.py:132-138``).

    Mutant kill check: delete the three reset lines above. The second call below
    returns HTTP 500 and raises before touching ``usage``; without the reset the
    provider still holds the first call's 120/30, the adapter copies them onto
    the failed attempt, and ``second.prompt_tokens is None`` fails.
    """
    calls = {"n": 0}

    def early_failure_handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return _completions_response({"prompt_tokens": 120, "completion_tokens": 30})
        # Non-200: generate() raises before the usage block is reached at all.
        return httpx.Response(500, json={"error": "boom"})

    provider = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        api_key="k",
        model="m",
        client=httpx.AsyncClient(transport=httpx.MockTransport(early_failure_handler)),
    )
    describer = AsyncProviderDescriber(provider)

    first = describer.describe([])
    second = describer.describe([])

    assert first.response is not None
    assert first.prompt_tokens == 120
    assert first.completion_tokens == 30

    # The 500 attempt is a failure branch; its three usage facts must be None,
    # not the previous call's 120/30.
    assert second.response is None
    assert second.error
    assert second.prompt_tokens is None
    assert second.completion_tokens is None
    assert second.cost_usd is None

    # Book both calls through the supervisor: the failed call counts toward
    # llm_calls, leaves the retained 120/30 untouched, flips completeness to
    # False, and drives the report to NOT_MEASURED/None.
    with session_scope() as session:
        supervisor = Supervisor(session)
        run = supervisor.create_run(question_text="Early failure leak guard question", domain=None)
        supervisor._spend_llm(
            run,
            first.cost_usd,
            prompt_tokens=first.prompt_tokens,
            completion_tokens=first.completion_tokens,
        )
        supervisor._spend_llm(
            run,
            second.cost_usd,
            prompt_tokens=second.prompt_tokens,
            completion_tokens=second.completion_tokens,
        )

        run = SqlRunRepository(session).get(run.id)
        assert run.budget.llm_calls == 2
        assert run.budget.llm_input_tokens == 120
        assert run.budget.llm_output_tokens == 30
        assert run.budget.llm_token_usage_complete is False

        report = cost_report(session, _empty_graph(), run.id)
        for key in ("llm_input_tokens", "llm_output_tokens", "llm_total_tokens"):
            assert report[key]["status"] == MetricStatus.NOT_MEASURED.value
            assert report[key]["value"] is None
