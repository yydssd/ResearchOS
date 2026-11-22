"""Provisional judge runner for P3c held-out v3.4 (A v6 primary + A V2 paired).

Covers the full v3.4 packet: V=100 verbatim layer + N=80 non-verbatim layer.
V claims that pass the deterministic verbatim short-circuit are pre-filled
``supported`` without a model call; only the remaining claims are sent to the
model.  Re-runs are resumable: an existing labels file keeps its prior claim
ids, so no claim is paid for twice.

The frozen v3.4 gold is an AI-consensus provisional gold (not a human blind
label); this runner only produces judge labels.  Gold-side guards live in
``score_v35.py``.

Reused frozen infrastructure (prompt constants are NOT modified here):
- ``scripts/run_citation_judge_api.py``: PROMPT_PROFILES, payload construction,
  response validation, content sanitization, key-file reader.
- ``scripts/judge_citation_support.py``: annotator identity, label set, model pin.

The API key is resolved in the frozen order:
``RESEARCHOS_LLM_API_KEY`` -> ``DEEPSEEK_API_KEY`` -> ``--api-key-file``.
It is never printed, logged, or persisted.  ``--dry-run`` builds the request
plan in memory, issues no HTTP call, and writes no output artifact.

Usage::

    python docs/evaluation/p3c_heldout_v35/work/judge/run_judge_v35.py \
        --judge all --api-key-file <one-line-api-key-file>
    python docs/evaluation/p3c_heldout_v35/work/judge/run_judge_v35.py \
        --judge A_v6 --dry-run
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[5]
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REPO / "src"))

import run_citation_judge_api as japi  # noqa: E402
import judge_citation_support as jcs  # noqa: E402
from research_os.reporting.verbatim_identity import decide_verbatim_support  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v35"
JUDGE_DIR = PACKET_DIR / "work" / "judge"
PACKET_FILE = PACKET_DIR / "packet.json"

JUDGES: list[dict[str, str]] = [
    {
        "key": "A_v6",
        "profile": "strict-a-v6",
        "labels": "judge_A_v6_v35_packet.json",
        "raw": "judge_A_v6_v35_packet_raw.jsonl",
        "cost": "cost_A_v6_packet.json",
    },
    {
        "key": "A_v2",
        "profile": "strict-a-v2",
        "labels": "judge_A_v2_v35_packet.json",
        "raw": "judge_A_v2_v35_packet_raw.jsonl",
        "cost": "cost_A_v2_packet.json",
    },
]
JUDGE_BY_KEY = {j["key"]: j for j in JUDGES}

GROUP_SIZE = 12
MODEL = jcs.DEFAULT_JUDGE_MODEL

# Token estimate basis: the historical 60-claim N-layer A v5 probe
# (probe_v33/cost_A_v5.json): 33,423 prompt / 14,621 completion / 48,044 total.
# Per-claim averages are used only for a pre-run cost estimate; real usage is
# parsed from the model ``usage`` field after the run.
HIST_N = 60
HIST_PROMPT_TOKENS = 33423
HIST_COMPLETION_TOKENS = 14621
HIST_TOTAL_TOKENS = 48044


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    tmp.replace(path)


def _append_raw(raw_out: Path, record: dict[str, Any]) -> None:
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    with raw_out.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def _load_existing(labels_out: Path) -> tuple[dict[str, str], dict[str, str], list[dict[str, Any]]]:
    if not labels_out.exists():
        return {}, {}, []
    payload = _read_json(labels_out)
    labels = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
    reasons = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
    calls = list(payload.get("calls", []))
    return labels, reasons, calls


class AuthFatal(RuntimeError):
    """401/403: stop immediately, no outer retry, no key swap."""


def _plan_groups(selected: list[dict[str, Any]], group_size: int) -> list[list[dict[str, Any]]]:
    return [selected[start : start + group_size] for start in range(0, len(selected), group_size)]


def _estimate_tokens(n_selected: int) -> dict[str, float]:
    if n_selected <= 0:
        return {"prompt_tokens": 0.0, "completion_tokens": 0.0, "total_tokens": 0.0}
    return {
        "prompt_tokens": round(HIST_PROMPT_TOKENS / HIST_N * n_selected, 1),
        "completion_tokens": round(HIST_COMPLETION_TOKENS / HIST_N * n_selected, 1),
        "total_tokens": round(HIST_TOTAL_TOKENS / HIST_N * n_selected, 1),
    }


def _dry_run_plan(
    judge: dict[str, str],
    claims: list[dict[str, Any]],
    *,
    key: str,
    group_size: int,
    model: str,
    bypass_enabled: bool,
) -> dict[str, Any]:
    profile = judge["profile"]
    system_prompt = japi.PROMPT_PROFILES[profile]
    labels_out = JUDGE_DIR / judge["labels"]
    existing, _existing_reasons, _existing_calls = _load_existing(labels_out)

    bypass_labels: dict[str, str] = {}
    bypass_reasons: dict[str, str] = {}
    withheld: list[str] = []
    if bypass_enabled:
        for claim in claims:
            decision = decide_verbatim_support(claim)
            if decision.label == "supported":
                bypass_labels[str(claim["claim_id"])] = "supported"
                bypass_reasons[str(claim["claim_id"])] = "verbatim_identity"
            elif decision.reason == "invalidating_note":
                withheld.append(str(claim["claim_id"]))

    selected = [
        c for c in claims
        if str(c["claim_id"]) not in existing and str(c["claim_id"]) not in bypass_labels
    ]
    groups = _plan_groups(selected, group_size)

    sample_items = japi._claim_items(groups[0]) if groups else []
    user_content = json.dumps({"items": sample_items}, ensure_ascii=False)
    payload_skeleton = {
        "model": model,
        "messages": [
            {"role": "system", "content": f"<system prompt: {len(system_prompt)} chars>"},
            {"role": "user", "content": f"<items payload: {len(user_content)} chars>"},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
    }
    skeleton_text = json.dumps(payload_skeleton, ensure_ascii=False)

    secret_leak = False
    if key:
        secret_leak = key in skeleton_text or key in user_content or key in system_prompt
    estimate = _estimate_tokens(len(selected))

    plan = {
        "judge": judge["key"],
        "profile": profile,
        "model": model,
        "dry_run": True,
        "prompt_chars": len(system_prompt),
        "prompt_sha256": japi._prompt_sha256(system_prompt),
        "total_claims": len(claims),
        "already_labeled": len(existing),
        "verbatim_bypass": len(bypass_labels),
        "withheld_invalidating_note": len(withheld),
        "to_call": len(selected),
        "group_size": group_size,
        "requests": len(groups),
        "group_sizes": [len(g) for g in groups],
        "payload_skeleton": payload_skeleton,
        "payload_user_chars_sample": len(user_content),
        "secret_leak_in_plan": secret_leak,
        "token_estimate": {
            "basis": f"historical {HIST_N}-claim N-layer A v5 probe per-claim averages",
            **estimate,
        },
        "outputs": {
            "labels": judge["labels"],
            "raw": judge["raw"],
            "cost": judge["cost"],
        },
    }
    return plan


def run_judge(
    judge: dict[str, str],
    claims: list[dict[str, Any]],
    *,
    key: str,
    base_url: str,
    group_size: int,
    model: str,
    limit: int | None,
    bypass_enabled: bool,
    dry_run: bool,
) -> dict[str, Any]:
    profile = judge["profile"]
    labels_out = JUDGE_DIR / judge["labels"]
    raw_out = JUDGE_DIR / judge["raw"]
    cost_out = JUDGE_DIR / judge["cost"]
    labels_out.parent.mkdir(parents=True, exist_ok=True)

    existing, existing_reasons, existing_calls = _load_existing(labels_out)

    bypass_labels: dict[str, str] = {}
    bypass_reasons: dict[str, str] = {}
    if bypass_enabled:
        for claim in claims:
            decision = decide_verbatim_support(claim)
            if decision.label == "supported":
                bypass_labels[str(claim["claim_id"])] = "supported"
                bypass_reasons[str(claim["claim_id"])] = "verbatim_identity"

    selected = [
        c for c in claims
        if str(c["claim_id"]) not in existing and str(c["claim_id"]) not in bypass_labels
    ]
    if limit is not None:
        selected = selected[:limit]

    if dry_run:
        plan = _dry_run_plan(
            judge, claims, key=key, group_size=group_size, model=model,
            bypass_enabled=bypass_enabled,
        )
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return plan

    print(
        f"judge={judge['key']} profile={profile} selected={len(selected)} "
        f"already={len(existing)} verbatim_bypass={len(bypass_labels)} total={len(claims)}",
        flush=True,
    )

    labels = dict(existing)
    labels.update(bypass_labels)
    reasons = dict(existing_reasons)
    reasons.update(bypass_reasons)
    calls: list[dict[str, Any]] = list(existing_calls)
    errors: list[str] = []
    total_retries = sum(c.get("retries", 0) for c in existing_calls)
    started = _dt.datetime.now(_dt.timezone.utc)
    t0 = time.monotonic()
    system_prompt = japi.PROMPT_PROFILES[profile]

    def _fatal_cost(requests: int, msg: str, fatal: bool) -> None:
        cost = {
            "judge": judge["key"], "profile": profile, "model": model,
            "requests": requests, "retries": total_retries, "errors": errors,
            "started_at": started.isoformat(),
            "finished_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "wall_seconds": round(time.monotonic() - t0, 3),
            "calls": calls, "totals": {},
            "note": "FATAL: run stopped before completion; no backup key or param swap.",
            "fatal": fatal,
        }
        _write_json(cost_out, cost)

    if selected:
        for start in range(0, len(selected), group_size):
            group = selected[start : start + group_size]
            items = japi._claim_items(group)
            group_no = (len(existing) + start) // group_size + 1
            print(f"judge={judge['key']} calling group {group_no} n={len(items)}", flush=True)
            got = got_reasons = usage = meta = None
            last_exc: Exception | None = None
            attempt = 0
            for attempt in range(3):
                try:
                    got, got_reasons, usage, meta = japi._call_model(
                        items, key=key, base_url=base_url, model=model,
                        timeout=900.0, profile=profile,
                    )
                    break
                except Exception as exc:  # noqa: BLE001
                    last_exc = exc
                    if "HTTP 401" in str(exc) or "HTTP 403" in str(exc):
                        errors.append(f"group {group_no} AUTH: {str(exc)[:300]}")
                        _fatal_cost(len(calls), str(exc), fatal=True)
                        raise SystemExit(
                            f"AUTH_FAIL judge={judge['key']} group {group_no}: "
                            f"{str(exc)[:200]}; no retry, no key swap."
                        )
                    if attempt < 2:
                        time.sleep(5 * (attempt + 1))
                    else:
                        errors.append(f"group {group_no}: {str(exc)[:300]}")
            if got is None:
                _fatal_cost(len(calls), str(last_exc), fatal=True)
                raise SystemExit(
                    f"FATAL judge={judge['key']} group {group_no}: {str(last_exc)[:200]}"
                )
            group_retries = attempt
            total_retries += group_retries

            labels.update(got)
            reasons.update(got_reasons)
            prompt_tokens = usage.get("prompt_tokens")
            completion_tokens = usage.get("completion_tokens")
            total = (prompt_tokens or 0) + (completion_tokens or 0)
            calls.append({
                "index": group_no, "n": len(items), "attempts": attempt + 1,
                "retries": group_retries,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total,
                "model_returned": usage.get("model_returned"),
            })
            _append_raw(raw_out, {
                "ts_iso": _dt.datetime.now(_dt.timezone.utc).isoformat(),
                "judge": judge["key"], "profile": profile,
                "group": group_no, "n": len(items),
                "claim_ids": [item["claim_id"] for item in items],
                "model": model, "temperature": 0,
                "prompt_sha256": japi._prompt_sha256(system_prompt),
                "prompt_chars": len(system_prompt),
                "response_content": meta["response_content"],
                "usage": meta["usage_raw"],
            })
            _write_json(labels_out, {
                "model": model, "annotator": jcs.ANNOTATOR_IDENTITY,
                "profile": profile, "labels": labels, "reasons": reasons,
                "calls": calls, "verbatim_bypass": bypass_enabled,
                "verbatim_bypass_labels": len(bypass_labels),
            })

    finished = _dt.datetime.now(_dt.timezone.utc)
    totals = {
        "prompt_tokens": sum(c["prompt_tokens"] or 0 for c in calls),
        "completion_tokens": sum(c["completion_tokens"] or 0 for c in calls),
        "total_tokens": sum(c["total_tokens"] or 0 for c in calls),
    }
    cost = {
        "judge": judge["key"], "profile": profile, "model": model,
        "requests": len(calls), "retries": total_retries, "errors": errors,
        "started_at": started.isoformat(), "finished_at": finished.isoformat(),
        "wall_seconds": round(time.monotonic() - t0, 3),
        "calls": calls, "totals": totals,
        "prompt_chars": len(system_prompt),
        "note": ("held-out v3.4 provisional re-verification against AI-consensus "
                 "provisional gold; usage parsed from model usage field; temperature 0."),
    }
    _write_json(cost_out, cost)
    print(
        f"judge={judge['key']} wrote {labels_out.name} labels={len(labels)} "
        f"calls={len(calls)} tokens={totals['total_tokens']}", flush=True,
    )
    return cost


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", choices=("A_v6", "A_v2", "all"), default="all")
    parser.add_argument("--api-key-file", type=Path, default=None,
                        help="read the API key from a one-line file instead of the environment")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--group-size", type=int, default=GROUP_SIZE)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--limit", type=int, default=None,
                        help="cap selected claims per judge (smoke test only)")
    parser.add_argument("--no-verbatim-bypass", action="store_true",
                        help="diagnostic: send every claim to the model, no V short-circuit")
    parser.add_argument("--dry-run", action="store_true",
                        help="build the request plan only; no HTTP call, no output writes")
    args = parser.parse_args(argv)

    if args.model != MODEL:
        print(f"refusing model {args.model!r}: this evaluation is pinned to {MODEL}")
        return 2

    key = os.environ.get("RESEARCHOS_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
    if args.api_key_file is not None:
        try:
            key = japi._read_api_key_file(args.api_key_file)
        except OSError as exc:
            print(f"cannot read api key file {args.api_key_file}: {exc}")
            return 3
    if not key and not args.dry_run:
        print("NO_CREDENTIAL: set RESEARCHOS_LLM_API_KEY or DEEPSEEK_API_KEY, or pass --api-key-file")
        return 3

    packet = _read_json(PACKET_FILE)
    claims = list(packet["claims"])
    JUDGE_DIR.mkdir(parents=True, exist_ok=True)

    selected_judges = JUDGES if args.judge == "all" else [JUDGE_BY_KEY[args.judge]]
    bypass_enabled = not args.no_verbatim_bypass

    summary: dict[str, Any] = {"dry_run": args.dry_run, "judges": {}}
    for judge in selected_judges:
        result = run_judge(
            judge, claims, key=key, base_url=args.base_url,
            group_size=args.group_size, model=args.model, limit=args.limit,
            bypass_enabled=bypass_enabled, dry_run=args.dry_run,
        )
        if args.dry_run:
            summary["judges"][judge["key"]] = {
                "requests": result["requests"], "to_call": result["to_call"],
                "verbatim_bypass": result["verbatim_bypass"],
                "token_estimate": result["token_estimate"],
                "secret_leak_in_plan": result["secret_leak_in_plan"],
            }
        else:
            summary["judges"][judge["key"]] = {
                "profile": result["profile"], "requests": result["requests"],
                "wall_seconds": result["wall_seconds"], "totals": result["totals"],
            }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
