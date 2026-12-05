"""Batch runner for Baseline A/B against an OpenAI-compatible endpoint (P8).

Credential hygiene: the api_key is used only in the in-process httpx
``Authorization`` header. It is never written into a report, scorecard or
summary, and it is never echoed. When ``api_key is None`` no request is sent and
every entry is recorded as ``NOT_MEASURED``.

One failed task/variant is marked ``RUN_FAILED`` with the failing stage and
exception type; the rest of the batch keeps running.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import httpx

from research_os.benchmark.baselines import (
    BaselineClaim,
    BaselineReport,
    build_baseline_a_prompt,
    build_baseline_b_prompt,
    score_recorded_baseline,
)
from research_os.benchmark.metrics import MetricStatus, Scorecard
from research_os.benchmark.tasks import BenchmarkTask, REPO_ROOT

_PROMPT_BUILDERS = {
    "baseline_a": build_baseline_a_prompt,
    "baseline_b": build_baseline_b_prompt,
}


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        if text.endswith("```"):
            text = text[:-3]
    return text.strip()


def _not_measured_card(task: BenchmarkTask, variant: str) -> Scorecard:
    return Scorecard(
        task_id=task.id,
        run_id=None,
        variant=variant,
        mode="recorded",
        status=MetricStatus.NOT_MEASURED,
        notes=["no credential: api_key is None; the model was not called"],
    )


class _StageFailure(Exception):
    """Carries the failing stage so a batch entry can record it in the note."""

    def __init__(self, stage: str, exc: Exception) -> None:
        super().__init__(f"{stage}: {type(exc).__name__}: {exc}")
        self.stage = stage
        self.exc = exc


def _failed_card(task: BenchmarkTask, variant: str, failure: _StageFailure) -> Scorecard:
    return Scorecard(
        task_id=task.id,
        run_id=None,
        variant=variant,
        mode="recorded",
        status=MetricStatus.RUN_FAILED,
        notes=[str(failure)],
    )


def _request_report(
    task: BenchmarkTask,
    variant: str,
    *,
    client: httpx.Client,
    model: str,
    base_url: str,
    api_key: str,
    temperature: float,
    root: Path,
) -> tuple[BaselineReport, Scorecard, dict[str, Any]]:
    """One recorded report plus what the call cost.

    The panel compares ResearchOS with A and B on answer quality only; §36 also
    asks for the price of each arm, so the response `usage` and the wall time are
    returned beside the scorecard. A provider that omits `usage` yields None
    rather than a guessed token count.
    """
    builder = _PROMPT_BUILDERS[variant]
    messages = builder(task, root=root)
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"}
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }

    stage = "http"
    started = time.perf_counter()
    usage: dict[str, Any] = {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None}
    try:
        response = client.post(url, json=payload, headers=headers)
        if response.status_code in (400, 422):
            # Some endpoints reject JSON mode; retry once without it rather than
            # failing the whole variant on a formatting flag.
            payload.pop("response_format", None)
            response = client.post(url, json=payload, headers=headers)
        if response.status_code >= 400:
            raise RuntimeError(f"http {response.status_code}: {response.text[:200]}")

        stage = "decode"
        data = response.json()
        reported = data.get("usage") or {}
        usage = {
            "prompt_tokens": reported.get("prompt_tokens"),
            "completion_tokens": reported.get("completion_tokens"),
            "total_tokens": reported.get("total_tokens"),
        }
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(_strip_fences(content))

        stage = "schema"
        claims = [BaselineClaim.model_validate(item) for item in parsed.get("claims", [])]
        report = BaselineReport(
            task_id=task.id,
            variant=variant,
            model=model,
            created_at=datetime.now(timezone.utc).isoformat(),
            claims=claims,
        )

        stage = "score"
        card = score_recorded_baseline(task, report, root=root)
    except Exception as exc:  # noqa: BLE001 - re-raise with stage attached
        raise _StageFailure(stage, exc) from exc
    cost = {
        "model": model,
        "base_url": base_url,
        "prompt_tokens": usage["prompt_tokens"],
        "completion_tokens": usage["completion_tokens"],
        "total_tokens": usage["total_tokens"],
        "elapsed_ms": round((time.perf_counter() - started) * 1000),
    }
    return report, card, cost


def _write_report(out: Path, variant: str, task_id: str, report: BaselineReport) -> None:
    directory = out / variant
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{task_id}.json").write_text(
        report.model_dump_json(indent=2), encoding="utf-8"
    )


def summarize_totals(entries: list[dict[str, Any]]) -> dict[str, int]:
    """Token and wall-clock totals over a batch of scorecard entries.

    Used by both the single-run summary and the multi-run merge; a `--runs 3`
    file without `totals` would silently reintroduce the unbooked-cost defect.
    """
    def _cost(entry: dict[str, Any]) -> dict[str, Any]:
        card = entry.get("scorecard") or {}
        return card.get("cost") or {}

    return {
        "calls": len(entries),
        "prompt_tokens": sum(_cost(entry).get("prompt_tokens") or 0 for entry in entries),
        "completion_tokens": sum(
            _cost(entry).get("completion_tokens") or 0 for entry in entries
        ),
        "elapsed_ms": sum(_cost(entry).get("elapsed_ms") or 0 for entry in entries),
    }


def _write_summary(out: Path, entries: list[dict[str, Any]]) -> None:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "results": entries,
        "totals": summarize_totals(entries),
    }
    (out / "scorecards.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def run_baseline_batch(
    tasks: Iterable[BenchmarkTask],
    variants: Iterable[str],
    *,
    out: str | Path,
    model: str,
    base_url: str,
    api_key: str | None,
    transport: Any = None,
    temperature: float = 0.0,
    timeout: float = 180.0,
) -> list[dict[str, Any]]:
    """Run every task/variant pair and write reports plus a scorecard summary.

    Returns one entry per pair: ``{"task_id", "variant", "scorecard"}`` where the
    scorecard is a deterministic ``Scorecard`` dict.
    """
    task_list = list(tasks)
    variant_list = list(variants)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)

    entries: list[dict[str, Any]] = []

    if api_key is None:
        for task in task_list:
            for variant in variant_list:
                card = _not_measured_card(task, variant)
                entries.append(
                    {
                        "task_id": task.id,
                        "variant": variant,
                        "status": card.status.value,
                        "scorecard": card.to_dict(),
                    }
                )
        _write_summary(out_dir, entries)
        return entries

    client = httpx.Client(transport=transport, timeout=timeout)
    try:
        for task in task_list:
            for variant in variant_list:
                cost: dict[str, Any] | None = None
                started = time.perf_counter()
                try:
                    report, card, cost = _request_report(
                        task,
                        variant,
                        client=client,
                        model=model,
                        base_url=base_url,
                        api_key=api_key,
                        temperature=temperature,
                        root=REPO_ROOT,
                    )
                    _write_report(out_dir, variant, task.id, report)
                except _StageFailure as failure:
                    card = _failed_card(task, variant, failure)
                except Exception as exc:  # noqa: BLE001 - isolate one pair
                    card = _failed_card(task, variant, _StageFailure("run", exc))
                if cost is None:
                    cost = {
                        "model": model,
                        "base_url": base_url,
                        "prompt_tokens": None,
                        "completion_tokens": None,
                        "total_tokens": None,
                        "elapsed_ms": round((time.perf_counter() - started) * 1000),
                    }
                card.cost = cost
                entries.append(
                    {
                        "task_id": task.id,
                        "variant": variant,
                        "status": card.status.value,
                        "scorecard": card.to_dict(),
                    }
                )
    finally:
        client.close()

    _write_summary(out_dir, entries)
    return entries
