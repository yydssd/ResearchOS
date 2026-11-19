"""Run the frozen citation-support packets through an OpenAI-compatible judge.

This is the executable half of ``scripts/judge_citation_support.py``: that
script builds the deterministic 921-claim packets, while this script sends a
bounded group of packets to the configured model, validates the returned
labels, and writes resumable per-judge files.  It never prints or persists the
API key; the key is read only from the environment.

Usage (one judge per process, so A and B never see each other's output)::

    $env:RESEARCHOS_LLM_API_KEY = "..."
    python scripts/run_citation_judge_api.py --judge A \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash
    python scripts/run_citation_judge_api.py --judge B \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash
    python scripts/run_citation_judge_api.py --contrast A \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash
    python scripts/run_citation_judge_api.py --contrast B \
        --packet-dir docs/evaluation/citation-support-full --model deepseek-flash

The script refuses to write a partial result: a group whose response misses or
duplicates a claim id raises and leaves the existing label file untouched.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import httpx

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import judge_citation_support as jcs  # noqa: E402

LABELS = set(jcs.LABELS)
SYSTEM_PROMPT = """You are a strict citation-support judge.

For each item you receive:
- claim_id
- claim_text: the claim being judged
- evidence_text: the cited evidence sentence
- source_title, section: bibliographic context only
- source_excerpt: the complete source chunk containing the evidence

Decide whether the cited evidence supports the claim as written. Use exactly
one label:
- supported: the evidence directly entails the claim as written.
- partial: the evidence supports part of the claim but the claim overstates,
  drops a key qualifier, or changes scope.
- unsupported: the evidence does not support the claim, contradicts it, or
  is about a different object/setting.
- unclear: the evidence is too fragmentary/ambiguous to decide.

Judge only the claim against the supplied evidence. Do not use outside
knowledge, do not reward a citation merely because it exists, and do not
assume the claim is true because it sounds plausible. A claim copied verbatim
from the evidence is not automatically "supported" if the sentence itself is
only a fragment; judge what the sentence actually says.

Return JSON only, with this shape:
{"labels":[{"claim_id":"<exact id>","label":"supported|partial|unsupported|unclear","reason":"<=120 chars"}]}

Return one entry for every input item, in the same order. No prose outside the
JSON object.
"""


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    tmp.replace(path)


def _claim_items(packets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the judge-facing fields; drop all_evidence to bound prompt size."""
    items = []
    for packet in packets:
        items.append(
            {
                "claim_id": packet["claim_id"],
                "claim_text": packet["claim_text"],
                "evidence_text": packet["evidence_text"],
                "source_title": packet.get("source_title", ""),
                "section": packet.get("section", ""),
                "source_excerpt": packet.get("source_excerpt", ""),
            }
        )
    return items


def _contrast_items(pairs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items = []
    for pair in pairs:
        wrong = pair["wrong_evidence"]
        items.append(
            {
                "claim_id": pair["claim_id"],
                "claim_text": pair["claim_text"],
                "evidence_text": wrong["evidence_text"],
                "source_title": wrong.get("source_title", ""),
                "section": wrong.get("section", ""),
                "source_excerpt": wrong.get("source_excerpt", ""),
            }
        )
    return items


def _call_model(
    items: list[dict[str, Any]],
    *,
    key: str,
    base_url: str,
    model: str,
    timeout: float,
) -> tuple[dict[str, str], dict[str, str], dict[str, Any]]:
    if not items:
        return {}, {}, {"prompt_tokens": 0, "completion_tokens": 0}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(f"{base_url.rstrip('/')}/chat/completions", json=payload, headers=headers)
            if response.status_code == 429 or response.status_code >= 500:
                raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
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
            return labels, reasons, {
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "model_returned": body.get("model"),
            }
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"judge call failed after retries: {last_error}")


def _load_items(
    packet_dir: Path,
) -> tuple[list[dict[str, Any]], dict[str, str], list[dict[str, Any]], list[dict[str, Any]]]:
    split = _read_json(packet_dir / "judge_split.json")
    full_packet = _read_json(packet_dir / "judge_A.json")
    claims = full_packet["claims"]
    by_id = {str(claim["claim_id"]): claim for claim in claims}
    judging = {str(cid): "double" for cid in split["double"]}
    judging.update({str(cid): "single" for cid in split["single"]})
    labels_for_score = [
        {
            "claim_id": str(claim["claim_id"]),
            "task_id": claim["task_id"],
            "run_id": claim["run_id"],
            "judging": judging[str(claim["claim_id"])],
        }
        for claim in claims
    ]
    pairs = _read_json(packet_dir / "contrast_pairs.json")["pairs"]
    return claims, judging, labels_for_score, pairs


def _load_existing(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    payload = _read_json(path)
    labels = payload.get("labels", {})
    return {str(k): str(v) for k, v in labels.items()}


def _run_claims(
    *,
    judge: str,
    packet_dir: Path,
    model: str,
    base_url: str,
    key: str,
    group_size: int,
    limit: int | None,
) -> None:
    claims, judging, _labels_for_score, _pairs = _load_items(packet_dir)
    out_path = packet_dir / f"judge_{judge}_labels.json"
    existing = _load_existing(out_path)
    if judge == "B":
        selected = [claim for claim in claims if judging[str(claim["claim_id"])] == "double"]
    else:
        selected = list(claims)
    if limit is not None:
        selected = selected[:limit]
    selected = [claim for claim in selected if str(claim["claim_id"]) not in existing]
    print(f"judge={judge} selected={len(selected)} already={len(existing)} total={len(claims)}")
    if not selected:
        return

    labels = dict(existing)
    reasons: dict[str, str] = {}
    calls: list[dict[str, Any]] = []
    for start in range(0, len(selected), group_size):
        group = selected[start : start + group_size]
        items = _claim_items(group)
        print(f"judge={judge} calling group {start // group_size + 1} n={len(items)}", flush=True)
        got, got_reasons, usage = _call_model(
            items, key=key, base_url=base_url, model=model, timeout=900.0
        )
        labels.update(got)
        reasons.update(got_reasons)
        calls.append({"group": start // group_size + 1, "n": len(items), **usage})
        _write_json(
            out_path,
            {
                "model": model,
                "annotator": jcs.ANNOTATOR_IDENTITY,
                "labels": labels,
                "reasons": reasons,
                "calls": calls,
            },
        )
    print(f"judge={judge} wrote {out_path} labels={len(labels)}")


def _run_contrast(
    *,
    judge: str,
    packet_dir: Path,
    model: str,
    base_url: str,
    key: str,
    group_size: int,
    limit: int | None,
) -> None:
    _claims, _judging, _labels_for_score, pairs = _load_items(packet_dir)
    if limit is not None:
        pairs = pairs[:limit]
    out_path = packet_dir / f"contrast_{judge}_labels.json"
    existing = _load_existing(out_path)
    selected = [pair for pair in pairs if str(pair["claim_id"]) not in existing]
    print(f"contrast={judge} selected={len(selected)} already={len(existing)} total={len(pairs)}")
    if not selected:
        return
    labels = dict(existing)
    reasons: dict[str, str] = {}
    calls: list[dict[str, Any]] = []
    for start in range(0, len(selected), group_size):
        group = selected[start : start + group_size]
        items = _contrast_items(group)
        print(f"contrast={judge} calling group {start // group_size + 1} n={len(items)}", flush=True)
        got, got_reasons, usage = _call_model(
            items, key=key, base_url=base_url, model=model, timeout=900.0
        )
        labels.update(got)
        reasons.update(got_reasons)
        calls.append({"group": start // group_size + 1, "n": len(items), **usage})
        _write_json(
            out_path,
            {
                "model": model,
                "annotator": jcs.ANNOTATOR_IDENTITY,
                "expected": "unsupported",
                "labels": labels,
                "reasons": reasons,
                "calls": calls,
            },
        )
    print(f"contrast={judge} wrote {out_path} labels={len(labels)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run citation-support packets through a model.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--judge", choices=("A", "B"))
    mode.add_argument("--contrast", choices=("A", "B"))
    parser.add_argument("--packet-dir", type=Path, required=True)
    parser.add_argument("--model", default=jcs.DEFAULT_JUDGE_MODEL)
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--group-size", type=int, default=40)
    parser.add_argument("--limit", type=int, default=None, help="cap selected claims for a smoke test")
    parser.add_argument(
        "--api-key-file",
        type=Path,
        default=None,
        help="read the API key from a one-line file instead of the environment",
    )
    args = parser.parse_args(argv)

    key = os.environ.get("RESEARCHOS_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
    if args.api_key_file is not None:
        try:
            key = args.api_key_file.read_text(encoding="utf-8").strip()
        except OSError as exc:
            print(f"cannot read api key file {args.api_key_file}: {exc}")
            return 3
    if not key:
        print("NO_CREDENTIAL: set RESEARCHOS_LLM_API_KEY or DEEPSEEK_API_KEY")
        return 3
    if args.model != "deepseek-flash":
        print(f"refusing model {args.model!r}: this evaluation is pinned to deepseek-flash")
        return 2
    common = {
        "packet_dir": args.packet_dir,
        "model": args.model,
        "base_url": args.base_url,
        "key": key,
        "group_size": args.group_size,
        "limit": args.limit,
    }
    if args.judge:
        _run_claims(judge=args.judge, **common)
    else:
        _run_contrast(judge=args.contrast, **common)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
