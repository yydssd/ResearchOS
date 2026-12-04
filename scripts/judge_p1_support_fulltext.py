"""Judge the 175 P1 report claims against the FULL parsed source text.

Why this exists: the P1 packet builder originally supplied a 900-character
window around the evidence sentence.  That window cannot carry a paper's full
setting, table columns or caveats, so a human (or a judge) cannot reliably
label claims whose support depends on the rest of the paper.  This script
groups claims by task + source, sends the entire parsed paper once, and asks
the judge to read the full text before labelling each claim.

It does not rebuild claim text or reports; it reuses the existing 175 packets
(ROS 60, Baseline A 60, Baseline B 55).

Usage::

    python scripts/judge_p1_support_fulltext.py --dry-run
    python scripts/judge_p1_support_fulltext.py --profile a_v6
    python scripts/judge_p1_support_fulltext.py --profile a_v2
    python scripts/judge_p1_support_fulltext.py --profile both
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from research_os.benchmark.tasks import REPO_ROOT, load_tasks  # noqa: E402
from research_os.documents.loader import load_document  # noqa: E402
from run_citation_judge_api import (  # noqa: E402
    STRICT_A_V2_PROMPT,
    STRICT_A_V6_PROMPT,
    _read_api_key_file,
    _sanitize_content,
)

SUPPORT_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support"
OUT_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
PACKETS = (
    ("ROS", "ResearchOS", "ros-packet"),
    ("BA", "Baseline A", "baseline_a"),
    ("BB", "Baseline B", "baseline_b"),
)
PROFILE_PROMPTS = {
    "a_v6": STRICT_A_V6_PROMPT,
    "a_v2": STRICT_A_V2_PROMPT,
}
LABELS = {"supported", "partial", "unsupported", "unclear"}

FULLTEXT_AMENDMENT = """

## Full-text packet (this run)

The user message has this shape:

{"source_title": "...", "source_excerpt": "<FULL parsed source text>", "claims": [{"claim_id": "...", "claim_text": "...", "evidence_text": "...", "section": "..."}]}

In this run `source_excerpt` is the ENTIRE parsed paper, not a local window.
Read the full `source_excerpt` before labelling every claim in `claims`.

- `evidence_text` is only the anchor sentence; a claim can be supported by a
  fact stated elsewhere in the full text.
- A claim can still be partial or unsupported if the full text contradicts it,
  omits a load-bearing setting, or shows that the quote is from a different
  source/method.
- Do not use outside knowledge and do not assume a claim is true because it is
  fluent or because the citation exists.
- Return one entry per claim in `claims`, in the same order.  `reason` may be
  up to 240 characters and must retain the four element verdicts.
"""


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _norm_title(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def _source_bodies() -> dict[tuple[str, str], str]:
    """Load every benchmark source once, keyed by (task_id, normalized title)."""
    tasks = load_tasks(REPO_ROOT / "benchmarks" / "tasks")
    bodies: dict[tuple[str, str], str] = {}
    for task in tasks:
        for spec in task.sources:
            path = spec.resolved(REPO_ROOT)
            pages = load_document(path, spec.source_type or "auto")
            text = "\n".join(page.text for page in pages).strip()
            if not text:
                raise ValueError(f"empty source text: {task.id}/{spec.key}")
            bodies[(task.id, _norm_title(spec.title))] = text
    return bodies


def build_groups(support_root: Path = SUPPORT_ROOT) -> list[dict[str, Any]]:
    bodies = _source_bodies()
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for prefix, system, folder in PACKETS:
        packet = _read_json(support_root / folder / "judge_A.json")
        for claim in packet["claims"]:
            task_id = str(claim["task_id"])
            title = str(claim["source_title"])
            key = (task_id, _norm_title(title))
            source_text = bodies.get(key)
            if source_text is None:
                local_path = claim.get("source_local_path")
                if not local_path:
                    raise ValueError(f"no full text for {task_id}/{title}")
                pages = load_document(Path(str(local_path)), "auto")
                source_text = "\n".join(page.text for page in pages).strip()
                if not source_text:
                    raise ValueError(f"empty local source: {local_path}")
                bodies[key] = source_text
            item_id = f"{prefix}:{claim['claim_id']}"
            if key not in groups:
                groups[key] = {
                    "task_id": task_id,
                    "source_title": title,
                    "source_text": source_text,
                    "claims": [],
                }
            groups[key]["claims"].append(
                {
                    "item_id": item_id,
                    "system": system,
                    "claim_id": claim["claim_id"],
                    "task_id": claim["task_id"],
                    "claim_text": claim["claim_text"],
                    "evidence_text": claim["evidence_text"],
                    "section": claim.get("section", ""),
                    "run_id": claim.get("run_id", ""),
                    "source_key": claim.get("source_key", ""),
                    "source_local_path": claim.get("source_local_path", ""),
                }
            )
    # Deterministic order and no duplicate item ids.
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for key in sorted(groups):
        group = groups[key]
        ids = [c["item_id"] for c in group["claims"]]
        if len(set(ids)) != len(ids):
            raise ValueError(f"duplicate item ids in group {key}")
        if any(i in seen for i in ids):
            raise ValueError(f"duplicate item id across groups: {key}")
        seen.update(ids)
        group["group_id"] = f"{key[0]}::{_norm_title(key[1])}"
        group["source_chars"] = len(group["source_text"])
        group["source_sha256"] = hashlib.sha256(
            group["source_text"].encode("utf-8")
        ).hexdigest()
        out.append(group)
    return out


def _prompt(profile: str) -> str:
    return PROFILE_PROMPTS[profile] + FULLTEXT_AMENDMENT


def _user_payload(group: dict[str, Any]) -> dict[str, Any]:
    return {
        "source_title": group["source_title"],
        "source_excerpt": group["source_text"],
        "claims": [
            {
                "claim_id": c["item_id"],
                "claim_text": c["claim_text"],
                "evidence_text": c["evidence_text"],
                "section": c["section"],
            }
            for c in group["claims"]
        ],
    }


def _parse_response(content: str, expected: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    parsed = json.loads(content)
    entries = parsed.get("labels")
    if not isinstance(entries, list):
        raise RuntimeError("judge answer missing labels array")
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
        reasons[cid] = reason[:240]
    if sorted(labels) != sorted(expected):
        missing = [cid for cid in expected if cid not in labels]
        extra = [cid for cid in labels if cid not in expected]
        raise RuntimeError(f"judge returned incomplete labels; missing={missing}; extra={extra}")
    return labels, reasons


def _call_group(
    group: dict[str, Any],
    *,
    profile: str,
    key: str,
    base_url: str,
    model: str,
    timeout: float,
) -> tuple[dict[str, str], dict[str, str], str, dict[str, Any]]:
    expected = [c["item_id"] for c in group["claims"]]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _prompt(profile)},
            {
                "role": "user",
                "content": json.dumps(_user_payload(group), ensure_ascii=False),
            },
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(
                    f"{base_url.rstrip('/')}/chat/completions",
                    json=payload,
                    headers=headers,
                )
            if response.status_code == 429 or response.status_code >= 500:
                raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
            if response.status_code != 200:
                raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
            body = response.json()
            content = _sanitize_content(
                body["choices"][0]["message"]["content"], key=key, base_url=base_url
            )
            labels, reasons = _parse_response(content, expected)
            usage = body.get("usage", {})
            return labels, reasons, content, usage
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < 2:
                import time

                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"group failed: {group['group_id']}: {last_error}")


def run_profile(
    groups: list[dict[str, Any]],
    *,
    profile: str,
    key: str,
    base_url: str,
    model: str,
    timeout: float,
    out_dir: Path,
    limit: int | None = None,
) -> dict[str, Any]:
    labels_path = out_dir / f"labels_{profile}.json"
    raw_path = out_dir / f"raw_{profile}.jsonl"
    existing: dict[str, str] = {}
    existing_reasons: dict[str, str] = {}
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0}
    if labels_path.exists():
        payload = _read_json(labels_path)
        existing = payload.get("labels", {})
        existing_reasons = payload.get("reasons", {})
        prior = payload.get("usage", {})
        for k in total_usage:
            total_usage[k] += int(prior.get(k, 0) or 0)
    selected = groups[:limit] if limit is not None else groups
    for index, group in enumerate(selected, 1):
        expected = [c["item_id"] for c in group["claims"]]
        if all(cid in existing for cid in expected):
            print(f"[{profile}] {index}/{len(selected)} skip {group['group_id']}")
            continue
        print(
            f"[{profile}] {index}/{len(selected)} {group['group_id']} "
            f"claims={len(expected)} chars={group['source_chars']}"
        )
        labels, reasons, content, usage = _call_group(
            group,
            profile=profile,
            key=key,
            base_url=base_url,
            model=model,
            timeout=timeout,
        )
        existing.update(labels)
        existing_reasons.update(reasons)
        for k in ("prompt_tokens", "completion_tokens"):
            total_usage[k] += int(usage.get(k, 0) or 0)
        record = {
            "profile": profile,
            "group_id": group["group_id"],
            "task_id": group["task_id"],
            "source_title": group["source_title"],
            "source_chars": group["source_chars"],
            "source_sha256": group["source_sha256"],
            "claim_ids": expected,
            "response_content": content,
            "usage": usage,
        }
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        with raw_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        # Persist after every group so a timeout is resumable.
        _write_json(
            labels_path,
            {
                "schema": "p1-support-fulltext-labels-v1",
                "profile": profile,
                "model": model,
                "labels": existing,
                "reasons": existing_reasons,
                "usage": total_usage,
                "groups": len(selected),
            },
        )
    _write_json(
        labels_path,
        {
            "schema": "p1-support-fulltext-labels-v1",
            "profile": profile,
            "model": model,
            "labels": existing,
            "reasons": existing_reasons,
            "usage": total_usage,
            "groups": len(selected),
        },
    )
    return {
        "profile": profile,
        "groups": len(selected),
        "labels": len(existing),
        "usage": total_usage,
        "labels_path": str(labels_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("a_v6", "a_v2", "both"), default="both")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--api-key-file", type=Path, default=Path("D:/whale.txt"))
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--out-dir", type=Path, default=OUT_ROOT)
    parser.add_argument("--support-root", type=Path, default=SUPPORT_ROOT)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    groups = build_groups(args.support_root)
    print(f"groups={len(groups)} claims={sum(len(g['claims']) for g in groups)}")
    for group in groups:
        print(
            f"  {group['group_id']}: claims={len(group['claims'])} "
            f"chars={group['source_chars']}"
        )
    if args.dry_run:
        return 0
    key = _read_api_key_file(args.api_key_file)
    profiles = ["a_v6", "a_v2"] if args.profile == "both" else [args.profile]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    _write_json(
        args.out_dir / "groups_manifest.json",
        {
            "schema": "p1-support-fulltext-groups-v1",
            "model": args.model,
            "profiles": profiles,
            "groups": [
                {
                    "group_id": g["group_id"],
                    "task_id": g["task_id"],
                    "source_title": g["source_title"],
                    "source_chars": g["source_chars"],
                    "source_sha256": g["source_sha256"],
                    "claim_ids": [c["item_id"] for c in g["claims"]],
                }
                for g in groups
            ],
        },
    )
    for profile in profiles:
        summary = run_profile(
            groups,
            profile=profile,
            key=key,
            base_url=args.base_url,
            model=args.model,
            timeout=args.timeout,
            out_dir=args.out_dir,
            limit=args.limit,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
