"""Isolated U-class unsupported-pilot judge runner for P3c held-out v3.4.

Pilot-only artifact. Reads ``u_pilot_packet.json`` in this directory and
writes labels / raw JSONL / cost only under ``u_pilot/judge/``. The v3.4
formal packet, gold, frozen prompts, ``work/judge`` artifacts, and the
existing repair_pilot packet/labels are read-only and are never touched.

Reused frozen infrastructure (prompt constants and payload validation are NOT
modified here):
- ``scripts/run_citation_judge_api.py``: PROMPT_PROFILES (strict-a-v6 /
  strict-a-v2), response validation, content sanitization, key-file reader,
  ``_call_model``.
- ``scripts/judge_citation_support.py``: annotator identity, label set, model pin.
- ``src/research_os/reporting/verbatim_identity.py``: deterministic V short-circuit.

Anti-leak: the model payload keeps a six-field judge-facing allowlist. Every
construction metadata field (expected_label, trigger, trigger_subtype,
fabricated_number, number_token, metric, absent_check, construct_note,
key_sentence, summary_span, pilot_kind, layer, slice) is stripped before the
request and the runner asserts none of them appears in the payload.

The API key is resolved in the frozen order:
``RESEARCHOS_LLM_API_KEY`` -> ``DEEPSEEK_API_KEY`` -> ``--api-key-file``.
It is never printed, logged, or persisted. ``--dry-run`` builds the request
plan in memory, issues no HTTP call and writes no output artifact.

Usage::

    python docs/evaluation/p3c_heldout_v34/work/repair_pilot/u_pilot/run_judge_u.py \
        --judge all --dry-run
    python docs/evaluation/p3c_heldout_v34/work/repair_pilot/u_pilot/run_judge_u.py \
        --judge all --api-key-file D:\\whale.txt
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

REPO = Path(__file__).resolve().parents[6]
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REPO / "src"))

import run_citation_judge_api as japi  # noqa: E402
import judge_citation_support as jcs  # noqa: E402
from research_os.reporting.verbatim_identity import decide_verbatim_support  # noqa: E402

U_DIR = Path(__file__).resolve().parent
JUDGE_DIR = U_DIR / "judge"
PACKET_FILE = U_DIR / "u_pilot_packet.json"

JUDGES: list[dict[str, str]] = [
    {
        "key": "A_v6",
        "profile": "strict-a-v6",
        "labels": "judge_u_A_v6.json",
        "raw": "judge_u_A_v6_raw.jsonl",
        "cost": "cost_u_A_v6.json",
    },
    {
        "key": "A_v2",
        "profile": "strict-a-v2",
        "labels": "judge_u_A_v2.json",
        "raw": "judge_u_A_v2_raw.jsonl",
        "cost": "cost_u_A_v2.json",
    },
]
JUDGE_BY_KEY = {j["key"]: j for j in JUDGES}

GROUP_SIZE = 15
MODEL = jcs.DEFAULT_JUDGE_MODEL

# Judge-facing allowlist. Everything else on a U pilot record is construction
# metadata and MUST NOT reach the model request.
PAYLOAD_FIELDS = (
    "claim_id", "claim_text", "evidence_text",
    "source_title", "section", "source_excerpt",
)
FORBIDDEN_METADATA = (
    "expected_label", "trigger", "trigger_subtype", "fabricated_number",
    "number_token", "metric", "absent_check", "construct_note",
    "key_sentence", "summary_span", "pilot_kind", "layer", "slice",
)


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


def pilot_items(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build the judge payload with an explicit six-field allowlist.

    Raises if any forbidden construction metadata survives into an item.
    """
    items: list[dict[str, Any]] = []
    for packet in claims:
        item = {field: packet.get(field, "") for field in PAYLOAD_FIELDS}
        leaked = [f for f in FORBIDDEN_METADATA if f in item]
        if leaked:
            raise RuntimeError(f"metadata leak in {packet.get('claim_id')}: {leaked}")
        items.append(item)
    return items


def _metadata_audit(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Confirm no forbidden field key survives into the payload allowlist view."""
    items = pilot_items(claims)
    keys = {key for item in items for key in item.keys()}
    present = sorted(keys & set(FORBIDDEN_METADATA))
    return {
        "payload_fields": list(PAYLOAD_FIELDS),
        "forbidden_fields_checked": list(FORBIDDEN_METADATA),
        "forbidden_in_payload": present,
        "clean": not present,
    }


def _plan_groups(selected: list[dict[str, Any]], group_size: int) -> list[list[dict[str, Any]]]:
    return [selected[start : start + group_size] for start in range(0, len(selected), group_size)]


def _kind_counts(claims: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for c in claims:
        kind = str(c.get("pilot_kind", "?"))
        counts[kind] = counts.get(kind, 0) + 1
    return counts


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
    withheld: list[str] = []
    if bypass_enabled:
        for claim in claims:
            decision = decide_verbatim_support(claim)
            if decision.label == "supported":
                bypass_labels[str(claim["claim_id"])] = "supported"
            elif decision.reason == "invalidating_note":
                withheld.append(str(claim["claim_id"]))

    selected = [
        c for c in claims
        if str(c["claim_id"]) not in existing and str(c["claim_id"]) not in bypass_labels
    ]
    groups = _plan_groups(selected, group_size)
    sample_items = pilot_items(groups[0]) if groups else []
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
    secret_leak = bool(key) and (key in skeleton_text or key in user_content or key in system_prompt)

    plan = {
        "judge": judge["key"],
        "profile": profile,
        "model": model,
        "dry_run": True,
        "prompt_chars": len(system_prompt),
        "prompt_sha256": japi._prompt_sha256(system_prompt),
        "total_claims": len(claims),
        "kind_counts": _kind_counts(claims),
        "already_labeled": len(existing),
        "verbatim_bypass": len(bypass_labels),
        "withheld_invalidating_note": len(withheld),
        "to_call": len(selected),
        "group_size": group_size,
        "requests": len(groups),
        "group_sizes": [len(g) for g in groups],
        "payload_user_chars_sample": len(user_content),
        "secret_leak_in_plan": secret_leak,
        "metadata_audit": _metadata_audit(claims),
        "outputs": {
            "labels": str(JUDGE_DIR / judge["labels"]),
            "raw": str(JUDGE_DIR / judge["raw"]),
            "cost": str(JUDGE_DIR / judge["cost"]),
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
    meta_audit = _metadata_audit(claims)
    if not meta_audit["clean"]:
        raise SystemExit(f"FATAL: construction metadata leaked into payload: {meta_audit}")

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
            items = pilot_items(group)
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
                "pilot_only": True, "not_gold": True, "effective": False,
                "metadata_audit": meta_audit,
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
        "pilot_only": True, "not_gold": True, "effective": False,
        "note": ("Isolated U-class unsupported pilot; usage parsed from model "
                 "usage field; temperature 0; must not be merged with v3.4 "
                 "provisional gold."),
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

    summary: dict[str, Any] = {"dry_run": args.dry_run, "pilot_only": True, "judges": {}}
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
                "kind_counts": result["kind_counts"],
                "group_sizes": result["group_sizes"],
                "secret_leak_in_plan": result["secret_leak_in_plan"],
                "metadata_audit": result["metadata_audit"],
                "prompt_chars": result["prompt_chars"],
                "prompt_sha256": result["prompt_sha256"],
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
