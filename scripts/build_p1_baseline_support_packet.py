"""Build report-level citation-support packets for recorded Baseline A/B.

Each claim is judged against only the quote printed in the recorded report.  The
source excerpt is a bounded window around that quote in the task's source text.
No model is called and no label is produced here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from research_os.benchmark.tasks import REPO_ROOT, BenchmarkTask, load_tasks
from research_os.documents.loader import load_document

LABELS = ("supported", "partial", "unsupported", "unclear")
ANNOTATOR = "model-annotated, annotator model identity unavailable"


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _source_bodies(task: BenchmarkTask, root: Path) -> dict[str, str]:
    bodies: dict[str, str] = {}
    for spec in task.sources:
        pages = load_document(spec.resolved(root), spec.source_type or "auto")
        bodies[spec.key] = "\n".join(page.text for page in pages)
    return bodies


def _window(body: str, quote: str, *, limit: int = 900) -> str:
    """Return a local excerpt around the quote; quote alone if not found."""
    if not body:
        return quote
    direct = body.lower().find(quote.lower())
    if direct < 0:
        # Table rows often differ only in whitespace; retry on single spaces.
        compact = " ".join(body.split())
        needle = " ".join(quote.split())
        pos = compact.lower().find(needle.lower())
        if pos < 0:
            return quote
        body = compact
        direct = pos
    start = max(0, direct - 250)
    end = min(len(body), direct + len(quote) + 350)
    excerpt = body[start:end]
    if start:
        excerpt = "..." + excerpt
    if end < len(body):
        excerpt = excerpt + "..."
    return excerpt[:limit]


def _source_with_quote(
    task: BenchmarkTask, source_key: str, quote: str, bodies: dict[str, str]
) -> tuple[str, str]:
    body = bodies.get(source_key, "")
    return body, _window(body, quote)


def _wrong_source(
    task: BenchmarkTask, source_key: str, bodies: dict[str, str]
) -> tuple[str, str]:
    for spec in task.sources:
        if spec.key != source_key:
            body = bodies.get(spec.key, "")
            return spec.key, body
    return source_key, bodies.get(source_key, "")


def _claim_packet(
    task: BenchmarkTask,
    report: dict[str, Any],
    bodies: dict[str, str],
    *,
    run_index: int,
    index: int,
) -> dict[str, Any]:
    claim = report["claims"][index]
    source_key = str(claim["source_key"])
    body, excerpt = _source_with_quote(task, source_key, str(claim["quote"]), bodies)
    if not body:
        raise ValueError(f"{task.id}: missing source body {source_key}")
    if not excerpt:
        raise ValueError(f"{task.id}: empty excerpt for {source_key}")
    return {
        "run_id": f"baseline:{task.id}:r{run_index}",
        "task_id": task.id,
        "claim_id": f"baseline:{task.id}:r{run_index}:{index + 1:02d}",
        "claim_text": " ".join(str(claim["text"]).split()),
        "evidence_text": " ".join(str(claim["quote"]).split()),
        "source_key": source_key,
        "source_title": next(
            (spec.title for spec in task.sources if spec.key == source_key), source_key
        ),
        "section": "",
        "source_excerpt": excerpt,
        "report_mode": "recorded_baseline",
        "run_index": run_index,
    }


def _wrong_packet(
    task: BenchmarkTask,
    claim: dict[str, Any],
    bodies: dict[str, str],
) -> dict[str, Any]:
    wrong_key, wrong_body = _wrong_source(task, str(claim["source_key"]), bodies)
    if not wrong_body:
        raise ValueError(f"{task.id}: missing wrong source body {wrong_key}")
    return {
        "source_key": wrong_key,
        "source_title": next(
            (spec.title for spec in task.sources if spec.key == wrong_key), wrong_key
        ),
        "evidence_text": wrong_body[:900],
        "section": "",
        "source_excerpt": wrong_body[:900],
    }


def build_variant_packet(
    tasks: list[BenchmarkTask],
    baseline_root: Path,
    variant: str,
    out_dir: Path,
    *,
    expected_count: int,
) -> dict[str, object]:
    bodies_by_task = {task.id: _source_bodies(task, REPO_ROOT) for task in tasks}
    claims: list[dict[str, Any]] = []
    pairs: list[dict[str, Any]] = []
    for task in tasks:
        for run_dir in sorted(baseline_root.glob("run*"), key=lambda p: p.name):
            path = run_dir / variant / f"{task.id}.json"
            if not path.exists():
                raise FileNotFoundError(f"missing recorded report: {path}")
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload.get("task_id") != task.id or payload.get("variant") != variant:
                raise ValueError(f"report identity mismatch: {path}")
            for index in range(len(payload["claims"])):
                claim = _claim_packet(
                    task,
                    payload,
                    bodies_by_task[task.id],
                    run_index=int(run_dir.name.replace("run", "")),
                    index=index,
                )
                claims.append(claim)
                pairs.append(
                    {
                        "claim_id": claim["claim_id"],
                        "task_id": claim["task_id"],
                        "run_id": claim["run_id"],
                        "claim_text": claim["claim_text"],
                        "claimed_evidence": {
                            "source_key": claim["source_key"],
                            "source_title": claim["source_title"],
                            "evidence_text": claim["evidence_text"],
                            "section": "",
                            "source_excerpt": claim["source_excerpt"],
                        },
                        "wrong_evidence": _wrong_packet(task, claim, bodies_by_task[task.id]),
                        "expected": "unsupported",
                    }
                )
    if len(claims) != expected_count:
        raise ValueError(
            f"{variant}: expected {expected_count} claims, got {len(claims)}; "
            "refusing to write a partial packet"
        )
    ids = [str(claim["claim_id"]) for claim in claims]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{variant}: duplicate claim ids")

    packet = {
        "annotator": ANNOTATOR,
        "judge_model": "deepseek-flash",
        "schema": "report-citation-support-v1",
        "claims": claims,
    }
    _write_json(out_dir / "judge_A.json", packet)
    _write_json(out_dir / "judge_B.json", packet)
    _write_json(
        out_dir / "judge_split.json",
        {
            "annotator": ANNOTATOR,
            "judge_model": "deepseek-flash",
            "double": ids,
            "single": [],
        },
    )
    _write_json(
        out_dir / "contrast_pairs.json",
        {"annotator": ANNOTATOR, "judge_model": "deepseek-flash", "pairs": pairs},
    )
    _write_json(
        out_dir / "calibration_subset.json",
        {
            "annotator": "independent-subagent",
            "blind_to_judge": True,
            "labels_allowed": list(LABELS),
            "items": [
                {
                    "claim_id": claim["claim_id"],
                    "claim_text": claim["claim_text"],
                    "evidence_text": claim["evidence_text"],
                    "source_title": claim["source_title"],
                    "source_excerpt": claim["source_excerpt"],
                }
                for claim in claims
            ],
        },
    )
    manifest = {
        "schema": "report-citation-support-v1",
        "variant": variant,
        "task_count": len(tasks),
        "claim_count": len(claims),
        "contrast_pair_count": len(pairs),
        "by_task": {
            task_id: sum(1 for claim in claims if claim["task_id"] == task_id)
            for task_id in sorted({str(claim["task_id"]) for claim in claims})
        },
        "sha256": {
            name: _sha256(out_dir / name)
            for name in (
                "judge_A.json",
                "judge_B.json",
                "judge_split.json",
                "calibration_subset.json",
                "contrast_pairs.json",
            )
        },
        "notes": [
            "Every recorded report claim is double-judged.",
            "Each claim has a wrong-evidence contrast from a different source in the same task.",
            "The packet is built from recorded JSON, not from a new model call.",
        ],
    }
    _write_json(out_dir / "packet_manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-root", type=Path, default=REPO_ROOT / "reports" / "p8-baseline-full")
    parser.add_argument("--tasks", type=Path, default=REPO_ROOT / "benchmarks" / "tasks")
    parser.add_argument("--task-ids", default="aioir_001,aioir_002,aioir_003,aioir_004,aioir_005")
    parser.add_argument("--out-root", type=Path, default=REPO_ROOT / "reports" / "full-paper-test-llm" / "p1-support")
    parser.add_argument("--expected-baseline-a", type=int, default=60)
    parser.add_argument("--expected-baseline-b", type=int, default=55)
    args = parser.parse_args(argv)
    ids = {item.strip() for item in args.task_ids.split(",") if item.strip()}
    tasks = [task for task in load_tasks(args.tasks) if task.id in ids]
    if len(tasks) != 5:
        raise ValueError(f"expected 5 tasks, got {[task.id for task in tasks]}")
    for variant, expected in (
        ("baseline_a", args.expected_baseline_a),
        ("baseline_b", args.expected_baseline_b),
    ):
        manifest = build_variant_packet(
            tasks, args.baseline_root, variant, args.out_root / variant, expected_count=expected
        )
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
