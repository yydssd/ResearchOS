"""Probe runner for P3c held-out v2 (specificity probe, NOT a gate).

Reuses the frozen internals of ``scripts/run_citation_judge_api.py``
(``_call_model``, ``_claim_items``, ``PROMPT_PROFILES``, sanitization) but loads
the v2 ``packet.json`` schema directly, because the frozen runner expects the
dev packet layout (judge_split.json / judge_A.json).

Three profiles, 113 claims each, group size 12 -> 10 groups per judge (30 calls).
Outputs land in ``docs/evaluation/p3c_heldout_v2/probe/``; dev artifacts are
never touched. The API key is read only from the key file and never printed or
persisted.

Usage::

    python docs/evaluation/p3c_heldout_v2/probe/run_probe_judges.py \
        --api-key-file <api-key-file>
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

import run_citation_judge_api as japi  # noqa: E402
import judge_citation_support as jcs  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v2"
PROBE_DIR = PACKET_DIR / "probe"

JUDGES: list[dict[str, str]] = [
    {"key": "A_v3", "profile": "strict-a-v3",
     "labels": "judge_A_v3_heldout.json", "raw": "judge_A_v3_heldout_raw.jsonl",
     "cost": "cost_A_v3.json"},
    {"key": "A_v2", "profile": "strict-a-v2",
     "labels": "judge_A_v2_heldout.json", "raw": "judge_A_v2_heldout_raw.jsonl",
     "cost": "cost_A_v2.json"},
    {"key": "B", "profile": "baseline",
     "labels": "judge_B_heldout.json", "raw": "judge_B_heldout_raw.jsonl",
     "cost": "cost_B.json"},
]

GROUP_SIZE = 12
MODEL = jcs.DEFAULT_JUDGE_MODEL


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class AuthFatal(RuntimeError):
    """401/403: stop immediately, no retry, no key swap."""


def _call_once(items: list[dict[str, Any]], *, key: str, base_url: str,
               model: str, profile: str) -> tuple[dict[str, str], dict[str, str],
                                                  dict[str, Any], dict[str, Any]]:
    """One judge call attempt, mirroring the frozen runner's payload, validation
    and sanitization. 401/403 raise ``AuthFatal``; transient/parse errors are
    retried by the caller with the identical frozen configuration.
    """
    import httpx

    system_prompt = japi.PROMPT_PROFILES[profile]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    with httpx.Client(timeout=900.0) as client:
        response = client.post(f"{base_url.rstrip('/')}/chat/completions",
                               json=payload, headers=headers)
    if response.status_code in (401, 403):
        raise AuthFatal(f"HTTP {response.status_code}: {response.text[:200]}")
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
    body = response.json()
    content = body["choices"][0]["message"]["content"]
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"non-JSON judge answer: {content[:200]}") from exc
    entries = parsed.get("labels")
    if not isinstance(entries, list):
        raise RuntimeError("judge answer missing labels array")
    expected = [item["claim_id"] for item in items]
    seen: list[str] = []
    labels: dict[str, str] = {}
    reasons: dict[str, str] = {}
    LABELS = set(jcs.LABELS)
    for entry in entries:
        if not isinstance(entry, dict):
            raise RuntimeError("judge label entry is not an object")
        cid = str(entry.get("claim_id", ""))
        label = str(entry.get("label", ""))
        reason = str(entry.get("reason", ""))
        if cid not in expected:
            raise RuntimeError(f"judge returned unknown claim id: {cid!r}")
        if cid in labels:
            raise RuntimeError(f"judge returned duplicate claim id: {cid!r}")
        if label not in LABELS:
            raise RuntimeError(f"judge returned invalid label for {cid}: {label!r}")
        labels[cid] = label
        reasons[cid] = reason[:120]
        seen.append(cid)
    if seen != expected:
        missing = [cid for cid in expected if cid not in labels]
        extra = [cid for cid in labels if cid not in expected]
        raise RuntimeError(
            f"judge answer id mismatch: missing={missing[:5]} extra={extra[:5]} "
            f"order_ok={seen == expected}"
        )
    usage = body.get("usage") or {}
    meta = {
        "response_content": japi._sanitize_content(content, key=key, base_url=base_url),
        "usage_raw": dict(usage),
    }
    return labels, reasons, {
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "model_returned": body.get("model"),
    }, meta


def _write_json(path: Path, payload: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
                   encoding="utf-8")
    tmp.replace(path)


def _append_raw(raw_out: Path, record: dict[str, Any]) -> None:
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    with raw_out.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_one(judge: dict[str, str], claims: list[dict[str, Any]], *,
            key: str, base_url: str, group_size: int) -> dict[str, Any]:
    profile = judge["profile"]
    labels_out = PROBE_DIR / judge["labels"]
    raw_out = PROBE_DIR / judge["raw"]
    cost_out = PROBE_DIR / judge["cost"]

    existing: dict[str, str] = {}
    existing_reasons: dict[str, str] = {}
    existing_calls: list[dict[str, Any]] = []
    if labels_out.exists():
        payload = _read_json(labels_out)
        existing = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
        existing_reasons = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
        existing_calls = list(payload.get("calls", []))

    selected = [c for c in claims if str(c["claim_id"]) not in existing]
    print(f"judge={judge['key']} profile={profile} selected={len(selected)} "
          f"already={len(existing)} total={len(claims)}", flush=True)

    labels = dict(existing)
    reasons = dict(existing_reasons)
    calls: list[dict[str, Any]] = list(existing_calls)
    errors: list[str] = []
    total_retries = sum(c.get("retries", 0) for c in existing_calls)
    started = _dt.datetime.now(_dt.timezone.utc)
    t0 = time.monotonic()
    system_prompt = japi.PROMPT_PROFILES[profile]

    def _fatal_cost(requests: int, msg: str, fatal: bool) -> None:
        cost = {
            "judge": judge["key"], "profile": profile, "model": MODEL,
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
            group = selected[start:start + group_size]
            items = japi._claim_items(group)
            group_no = (len(existing) + start) // group_size + 1
            print(f"judge={judge['key']} calling group {group_no} n={len(items)}", flush=True)
            got = got_reasons = usage = meta = None
            last_exc: Exception | None = None
            for attempt in range(3):
                try:
                    got, got_reasons, usage, meta = _call_once(
                        items, key=key, base_url=base_url, model=MODEL, profile=profile,
                    )
                    break
                except AuthFatal as exc:
                    last_exc = exc
                    errors.append(f"group {group_no} AUTH: {str(exc)[:300]}")
                    _fatal_cost(len(calls), str(exc), fatal=True)
                    raise SystemExit(f"FATAL AUTH judge={judge['key']} group {group_no}: {str(exc)[:200]}")
                except Exception as exc:  # noqa: BLE001
                    last_exc = exc
                    if attempt < 2:
                        time.sleep(5 * (attempt + 1))
                    else:
                        errors.append(f"group {group_no}: {str(exc)[:300]}")
            if got is None:
                _fatal_cost(len(calls), str(last_exc), fatal=True)
                raise SystemExit(f"FATAL judge={judge['key']} group {group_no}: {str(last_exc)[:200]}")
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
                "model": MODEL, "temperature": 0,
                "prompt_sha256": japi._prompt_sha256(system_prompt),
                "prompt_chars": len(system_prompt),
                "response_content": meta["response_content"],
                "usage": meta["usage_raw"],
            })
            _write_json(labels_out, {
                "model": MODEL, "annotator": jcs.ANNOTATOR_IDENTITY,
                "profile": profile, "labels": labels, "reasons": reasons, "calls": calls,
            })

    finished = _dt.datetime.now(_dt.timezone.utc)
    totals = {
        "prompt_tokens": sum(c["prompt_tokens"] or 0 for c in calls),
        "completion_tokens": sum(c["completion_tokens"] or 0 for c in calls),
        "total_tokens": sum(c["total_tokens"] or 0 for c in calls),
    }
    cost = {
        "judge": judge["key"], "profile": profile, "model": MODEL,
        "requests": len(calls), "retries": total_retries, "errors": errors,
        "started_at": started.isoformat(), "finished_at": finished.isoformat(),
        "wall_seconds": round(time.monotonic() - t0, 3),
        "calls": calls, "totals": totals,
        "prompt_chars": len(system_prompt),
        "note": ("held-out v2 specificity probe; PROBE_ONLY / NOT_A_GATE. "
                 "usage parsed from model usage field; temperature 0."),
    }
    _write_json(cost_out, cost)
    print(f"judge={judge['key']} wrote {labels_out.name} labels={len(labels)} "
          f"calls={len(calls)} tokens={totals['total_tokens']}", flush=True)
    return cost


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-key-file", type=Path, required=True)
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--group-size", type=int, default=GROUP_SIZE)
    args = parser.parse_args(argv)

    key = japi._read_api_key_file(args.api_key_file)
    if not key:
        print("NO_CREDENTIAL: key file empty")
        return 3

    packet = _read_json(PACKET_DIR / "packet.json")
    claims = packet["claims"]
    PROBE_DIR.mkdir(parents=True, exist_ok=True)

    costs: dict[str, Any] = {}
    for judge in JUDGES:
        costs[judge["key"]] = run_one(
            judge, claims, key=key, base_url=args.base_url,
            group_size=args.group_size,
        )

    summary = {
        "schema": "p3c-heldout-v2-probe-cost-v1",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "n_claims": len(claims), "group_size": args.group_size,
        "judges": {k: {"profile": v["profile"], "requests": v["requests"],
                       "wall_seconds": v["wall_seconds"], "totals": v["totals"]}
                  for k, v in costs.items()},
    }
    _write_json(PROBE_DIR / "cost_summary.json", summary)
    print(json.dumps({"judges": {k: v["requests"] for k, v in costs.items()}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
