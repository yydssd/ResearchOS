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
) -> tuple[BaselineReport, Scorecard]:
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
    return report, card


def _write_report(out: Path, variant: str, task_id: str, report: BaselineReport) -> None:
    directory = out / variant
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{task_id}.json").write_text(
        report.model_dump_json(indent=2), encoding="utf-8"
    )


def _write_summary(out: Path, entries: list[dict[str, Any]]) -> None:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "results": entries,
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
                try:
                    report, card = _request_report(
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
