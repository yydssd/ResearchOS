"""Review P3 claims for context presence, grounding and necessity.

This is deliberately **not** a citation-support judge.  It answers one narrow
question per synthesized report sentence: does the sentence carry a context
clause before its finding, is that context grounded in the cited excerpt, and
would removing it change the scope or comparison a reader sees?

The packet is built from the rendered reports (one citation per finding), using
the same read-only round4 bench DB as the report-support packet builder.  The
model returns one rubric row per claim; scoring is descriptive and never sets
``report_citation_support``.

Usage::

    python scripts/judge_p3_context.py --stage build \
        --report-dir reports/p8-closeout-p3-context
    python scripts/judge_p3_context.py --stage run \
        --api-key-file D:\\whale.txt
    python scripts/judge_p3_context.py --stage score

``--stage all`` runs build, then the model call, then scoring.  The API key is
read from ``RESEARCHOS_LLM_API_KEY`` / ``DEEPSEEK_API_KEY`` or a one-line file;
it is never printed or written into the output.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import judge_report_support as jrs  # noqa: E402

DEFAULT_REPORT_DIR = REPO_ROOT / "reports" / "p8-closeout-p3-context"
DEFAULT_DB = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"
DEFAULT_OUT = DEFAULT_REPORT_DIR / "context-review"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_BASE_URL = "https://api.deepseek.com"
ANNOTATOR_IDENTITY = "model-annotated context rubric, annotator model identity unavailable"

QUALITIES = ("strong", "adequate", "weak", "none", "unclear")
GROUNDED_VALUES = ("yes", "no", "unclear")
LOAD_BEARING_VALUES = ("yes", "no", "unclear")
PRESENT_QUALITIES = ("strong", "adequate", "weak")
ACCEPTABLE_QUALITIES = ("strong", "adequate")

SYSTEM_PROMPT = """You evaluate the CONTEXT CLAUSE of a synthesized research-report sentence.

Do NOT judge whether the finding is supported by the citation. That is a separate
judge. Judge only whether the sentence has a usable context clause before the
finding, whether that context is grounded in the supplied evidence, and whether
the context is necessary for the finding's scope.

Input fields:
- claim_id
- claim_text: one synthesized sentence
- evidence_text: the single cited evidence sentence
- source_title, section: bibliographic context
- source_excerpt: the source window around the evidence

Definitions:
- context clause: the part of claim_text before the finding that names a
  setting, task, dataset, population, comparison, condition, stage or scope.
- finding: the result, comparison or statement about the method/evidence.
- grounded: every factual element in the context clause (dataset, task,
  setting, number, comparison) appears in evidence_text or source_excerpt.
  Do not use outside knowledge to fill a missing element.
- load_bearing: removing the context clause would make the finding broader,
  ambiguous, or a different comparison. A context that merely names the paper,
  repeats the finding, or only says "the proposed method" is not load-bearing.
- generic context: "In this paper", "The study reports", "Experimental results
  show", "The proposed method" without a specific dataset/task/setting. It is
  present text but not usable context.

Labels for context_quality:
- strong: a context clause is present, grounded in the excerpt, and
  load-bearing (it narrows or qualifies the finding in a way a reader needs).
- adequate: a context clause is present and grounded, but it is only
  descriptive/background; acceptable, but not load-bearing.
- weak: a context clause is present but generic, merely repeats the finding or
  evidence, or asserts a setting/dataset/scope that the excerpt does not support.
- none: no separable context clause; the sentence begins directly with the
  finding.
- unclear: the source_excerpt is missing/truncated so grounding cannot be read.

For every item also return:
- grounded: yes | no | unclear
- load_bearing: yes | no | unclear
- context_clause: the exact span of claim_text you treat as the context clause,
  or "" for none/unclear

Return JSON only:
{"labels":[{"claim_id":"<exact id>","context_clause":"...","context_quality":"strong|adequate|weak|none|unclear","grounded":"yes|no|unclear","load_bearing":"yes|no|unclear","reason":"<=160 chars"}]}

One entry for every input item, in the same order. No prose outside the JSON.

Examples:
1. Claim: "For adverse-weather image restoration on RESIDE-6K, the proposed method improves PSNR by 0.44 dB over the baseline."
   Excerpt names RESIDE-6K and the adverse-weather task.
   -> context_clause="For adverse-weather image restoration on RESIDE-6K";
      grounded=yes; load_bearing=yes; context_quality=strong.
2. Claim: "In this paper, the method achieves 30.52 dB on SOTS."
   Excerpt may mention SOTS, but "In this paper" adds no usable scope.
   -> context_clause="In this paper"; grounded=yes; load_bearing=no;
      context_quality=weak.
3. Claim: "Across five benchmark datasets, the method outperforms the baseline."
   Excerpt reports only one dataset.
   -> context_clause="Across five benchmark datasets"; grounded=no;
      load_bearing=yes; context_quality=weak (the scope is not supported).
4. Claim: "The proposed method achieves 30.52 dB on SOTS."
   -> context_clause=""; grounded=unclear; load_bearing=unclear;
      context_quality=none.
"""

SYSTEM_PROMPT_B = """You are an independent second reviewer of context clauses in synthesized research-report sentences.

This is NOT a citation-support judgment. Do not label the finding as supported or unsupported. Judge only the context clause before the finding.

Input fields: claim_id, claim_text, evidence_text, source_title, section, source_excerpt.

A context clause is the pre-finding span that names a setting, task, dataset, population, comparison, condition, stage or scope. The finding is the result/comparison/statement after it.

Decide these three things:
- grounded: every dataset, task, setting, number or comparison named by the context clause is printed in evidence_text or source_excerpt. If the clause adds a specific element not printed there, grounded=no. Do not use outside knowledge.
- load_bearing: if the clause is removed, the finding becomes broader, ambiguous, or a different comparison. If the clause only repeats information already fully present in the finding, it is not load-bearing.
- context_quality:
  * strong = a concrete context clause is present, grounded, and load-bearing.
  * adequate = a concrete context clause is present and grounded, but the finding itself already carries the same scoping information; acceptable but not load-bearing.
  * weak = the clause is generic ("In this paper", "The study", "Experimental results"), merely repeats the evidence, is ungrounded, or omits a load-bearing condition that the excerpt makes necessary to interpret the number/comparison.
  * none = no separable pre-finding clause; the sentence starts with the finding.
  * unclear = the excerpt is missing/truncated so grounding cannot be read.

Boundary rules:
- If a specific dataset/task is named in the context and then repeated verbatim in the finding, mark adequate, not strong, unless the context adds a condition or comparison not in the finding.
- If a load-bearing condition (e.g. fewer diffusion steps, noise level, table-specific setting) is omitted from the context, mark weak, not adequate, even if the rest of the finding is specific.
- A generic pointer to "the table" or "the comparison" is weak.
- A context with no factual element can still be weak because it is generic; grounded may be yes by vacuity, but the quality label must reflect the generic wording.

Return JSON only:
{"labels":[{"claim_id":"<exact id>","context_clause":"...","context_quality":"strong|adequate|weak|none|unclear","grounded":"yes|no|unclear","load_bearing":"yes|no|unclear","reason":"<=160 chars"}]}

One entry per item, in input order. No prose outside the JSON.
"""

PROMPT_PROFILES = {"a": SYSTEM_PROMPT, "b": SYSTEM_PROMPT_B}
PROFILE_SUFFIXES = {"a": "", "b": "_b"}

# a2 = A's wording with the location-metadata input gap fixed: the generator
# sees each evidence's section/page label, so the judge must see them too.
# Only the input-field list and the grounded definition change.
SYSTEM_PROMPT_A2 = SYSTEM_PROMPT.replace(
    "- source_title, section: bibliographic context",
    "- source_title, section, page_label: bibliographic context plus the\n"
    "  evidence's printed location (section/appendix and page) in the source",
).replace(
    "  setting, number, comparison) appears in evidence_text or source_excerpt.\n"
    "  Do not use outside knowledge to fill a missing element.",
    "  setting, number, comparison) appears in evidence_text, source_excerpt, or\n"
    "  the evidence's section/page_label location metadata. A page number or\n"
    "  section/appendix label matching that printed location is grounded.\n"
    "  Do not use outside knowledge to fill a missing element.",
)
if SYSTEM_PROMPT_A2 == SYSTEM_PROMPT:
    raise RuntimeError("a2 prompt derivation failed: replacements did not apply")
PROMPT_PROFILES["a2"] = SYSTEM_PROMPT_A2
PROFILE_SUFFIXES["a2"] = "_a2"
# a3 = a2 prompt, but the packet excerpt is rebuilt with the generator's own
# window function (memo.centered_evidence_excerpt), so judge and generator see
# exactly the same text. Same prompt sha as a2; the input packet differs.
PROMPT_PROFILES["a3"] = SYSTEM_PROMPT_A2
PROFILE_SUFFIXES["a3"] = "_a3"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _compact(text: str) -> str:
    return " ".join((text or "").split())


def _read_api_key_file(path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    return next((line.strip() for line in raw.splitlines() if line.strip()), "")


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sanitize(content: str, *, key: str, base_url: str) -> str:
    out = content
    if key:
        out = out.replace(key, "<redacted-key>")
    if base_url:
        out = out.replace(base_url.rstrip("/"), "<redacted-base-url>")
    out = re.sub(r"Bearer\s+\S+", "<redacted-bearer>", out)
    return out


def _page_labels(db_path: Path) -> dict[str, str]:
    con = jrs._connect(db_path)
    try:
        rows = con.execute("SELECT id, page_label FROM evidence").fetchall()
    finally:
        con.close()
    return {str(row[0]): str(row[1] or "") for row in rows}


def build_context_packet(
    report_dir: Path,
    db_path: Path,
    *,
    expected_count: int = 34,
    model: str = DEFAULT_MODEL,
) -> dict[str, object]:
    """Build one review packet from rendered P3 reports.

    The packet is intentionally claim-only: no support labels, no system
    identity, no hidden model output.  The excerpt is the same local window used
    by the report-support packet builder.  Section/page location metadata is
    included so the judge sees the same printed location the generator saw.
    """
    claims = jrs.build_claims(report_dir, db_path)
    if len(claims) != expected_count:
        raise ValueError(
            f"expected {expected_count} report claims, got {len(claims)}; "
            "refusing to write a partial context packet"
        )
    ids = [str(claim["claim_id"]) for claim in claims]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate report claim ids in context packet")
    pages = _page_labels(db_path)
    # Rebuild the excerpt with the generator's own window function so the judge
    # sees exactly the text the generator saw (jrs.centered_excerpt keeps 250
    # chars before the evidence; the generator keeps 350).
    from research_os.reporting.memo import centered_evidence_excerpt

    ev_meta = jrs.load_evidence(db_path)
    packet = {
        "schema": "p3-context-quality-v3",
        "judge_model": model,
        "annotator": ANNOTATOR_IDENTITY,
        "claim_count": len(claims),
        "by_task": {
            task_id: sum(1 for claim in claims if claim["task_id"] == task_id)
            for task_id in sorted({str(claim["task_id"]) for claim in claims})
        },
        "claims": [
            {
                "claim_id": claim["claim_id"],
                "task_id": claim["task_id"],
                "run_id": claim["run_id"],
                "report_index": claim["report_index"],
                "claim_text": _compact(str(claim["claim_text"])),
                "evidence_id": claim["evidence_id"],
                "evidence_text": _compact(str(claim["evidence_text"])),
                "source_title": claim["source_title"],
                "section": claim.get("section", ""),
                "page_label": pages.get(str(claim["evidence_id"]), ""),
                "source_excerpt": centered_evidence_excerpt(
                    str(ev_meta[str(claim["evidence_id"])]["evidence_text"]),
                    str(ev_meta[str(claim["evidence_id"])]["chunk_text"]),
                    char_start=ev_meta[str(claim["evidence_id"])]["char_start"],
                    char_end=ev_meta[str(claim["evidence_id"])]["char_end"],
                ),
            }
            for claim in claims
        ],
    }
    return packet


def _claim_items(packet: dict[str, object]) -> list[dict[str, object]]:
    return [
        {
            "claim_id": claim["claim_id"],
            "claim_text": claim["claim_text"],
            "evidence_text": claim["evidence_text"],
            "source_title": claim["source_title"],
            "section": claim.get("section", ""),
            "page_label": claim.get("page_label", ""),
            "source_excerpt": claim["source_excerpt"],
        }
        for claim in packet["claims"]
    ]


def _validate_label_rows(
    rows: object, expected_ids: list[str]
) -> dict[str, dict[str, object]]:
    if not isinstance(rows, list):
        raise ValueError("context judge answer missing labels array")
    labels: dict[str, dict[str, object]] = {}
    seen: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("context judge label row is not an object")
        cid = str(row.get("claim_id", ""))
        if cid not in expected_ids:
            raise ValueError(f"context judge returned unknown claim id: {cid!r}")
        if cid in labels:
            raise ValueError(f"context judge returned duplicate claim id: {cid!r}")
        quality = str(row.get("context_quality", ""))
        grounded = str(row.get("grounded", ""))
        load_bearing = str(row.get("load_bearing", ""))
        context_clause = str(row.get("context_clause", ""))[:240]
        if quality not in QUALITIES:
            raise ValueError(f"invalid context_quality for {cid}: {quality!r}")
        if grounded not in GROUNDED_VALUES:
            raise ValueError(f"invalid grounded for {cid}: {grounded!r}")
        if load_bearing not in LOAD_BEARING_VALUES:
            raise ValueError(f"invalid load_bearing for {cid}: {load_bearing!r}")
        if quality in ACCEPTABLE_QUALITIES and grounded != "yes":
            raise ValueError(
                f"{cid}: {quality} requires grounded=yes, got {grounded!r}"
            )
        if quality == "strong" and load_bearing != "yes":
            raise ValueError(
                f"{cid}: strong requires load_bearing=yes, got {load_bearing!r}"
            )
        if quality in PRESENT_QUALITIES and not context_clause.strip():
            raise ValueError(f"{cid}: {quality} requires a non-empty context_clause")
        labels[cid] = {
            "claim_id": cid,
            "context_clause": context_clause,
            "context_quality": quality,
            "grounded": grounded,
            "load_bearing": load_bearing,
            "reason": str(row.get("reason", ""))[:160],
        }
        seen.append(cid)
    if seen != expected_ids:
        missing = [cid for cid in expected_ids if cid not in labels]
        extra = [cid for cid in labels if cid not in expected_ids]
        raise ValueError(
            "context judge answer id mismatch: "
            f"missing={missing[:5]} extra={extra[:5]} order_ok={seen == expected_ids}"
        )
    return labels


def _call_model(
    items: list[dict[str, object]],
    *,
    key: str,
    base_url: str,
    model: str,
    prompt: str,
    timeout: float = 600.0,
) -> tuple[dict[str, dict[str, object]], dict[str, Any], dict[str, Any]]:
    expected_ids = [str(item["claim_id"]) for item in items]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": prompt},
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
                response = client.post(
                    f"{base_url.rstrip('/')}/chat/completions",
                    json=payload,
                    headers=headers,
                )
            if response.status_code != 200:
                raise RuntimeError(f"HTTP {response.status_code}: {response.text[:200]}")
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"non-JSON context judge answer: {content[:200]}") from exc
            labels = _validate_label_rows(parsed.get("labels"), expected_ids)
            usage = body.get("usage") or {}
            meta = {
                "response_content": _sanitize(content, key=key, base_url=base_url),
                "usage_raw": dict(usage),
            }
            return labels, {
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "model_returned": body.get("model"),
            }, meta
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"context judge call failed after retries: {last_error}")


def _labels_from(path: Path) -> dict[str, dict[str, object]]:
    payload = _read_json(path)
    labels = payload.get("labels")
    if not isinstance(labels, dict):
        raise ValueError(f"{path}: no labels mapping")
    return {str(k): dict(v) for k, v in labels.items()}


def summarize(
    claims: list[dict[str, object]],
    labels: dict[str, dict[str, object]],
) -> dict[str, object]:
    """Aggregate context-rubric labels into descriptive rates."""
    ids = [str(claim["claim_id"]) for claim in claims]
    missing = sorted(set(ids) - set(labels))
    extra = sorted(set(labels) - set(ids))
    if missing or extra:
        raise ValueError(
            f"context label/id mismatch: missing={missing[:5]} extra={extra[:5]}"
        )
    n = len(ids)
    quality = Counter(str(labels[cid]["context_quality"]) for cid in ids)
    present = sum(quality[q] for q in PRESENT_QUALITIES)
    acceptable = sum(quality[q] for q in ACCEPTABLE_QUALITIES)
    grounded_pairs = [
        (str(labels[cid]["grounded"]), str(labels[cid]["load_bearing"]))
        for cid in ids
        if labels[cid]["context_quality"] in PRESENT_QUALITIES
    ]
    grounded_yes = sum(1 for g, _ in grounded_pairs if g == "yes")
    grounded_no = sum(1 for g, _ in grounded_pairs if g == "no")
    load_yes = sum(1 for _, lb in grounded_pairs if lb == "yes")
    load_no = sum(1 for _, lb in grounded_pairs if lb == "no")

    by_task: dict[str, dict[str, int]] = {}
    for task_id in sorted({str(claim["task_id"]) for claim in claims}):
        task_ids = [str(claim["claim_id"]) for claim in claims if claim["task_id"] == task_id]
        task_quality = Counter(str(labels[cid]["context_quality"]) for cid in task_ids)
        by_task[task_id] = {
            "n": len(task_ids),
            "strong": task_quality["strong"],
            "adequate": task_quality["adequate"],
            "weak": task_quality["weak"],
            "none": task_quality["none"],
            "unclear": task_quality["unclear"],
        }

    weak_or_none = [
        cid
        for cid in ids
        if labels[cid]["context_quality"] in ("weak", "none", "unclear")
    ]
    return {
        "schema": "p3-context-quality-score-v1",
        "n": n,
        "quality_distribution": {q: quality[q] for q in QUALITIES},
        "context_presence_rate": present / n if n else None,
        "context_acceptable_rate": acceptable / n if n else None,
        "context_strong_rate": quality["strong"] / n if n else None,
        "context_weak_rate": (quality["weak"] + quality["none"]) / n if n else None,
        "context_unclear_rate": quality["unclear"] / n if n else None,
        "grounded_yes": grounded_yes,
        "grounded_no": grounded_no,
        "grounded_unclear": len(grounded_pairs) - grounded_yes - grounded_no,
        "grounded_rate": grounded_yes / (grounded_yes + grounded_no)
        if (grounded_yes + grounded_no)
        else None,
        "load_bearing_yes": load_yes,
        "load_bearing_no": load_no,
        "load_bearing_unclear": len(grounded_pairs) - load_yes - load_no,
        "load_bearing_rate": load_yes / (load_yes + load_no)
        if (load_yes + load_no)
        else None,
        "by_task": by_task,
        "weak_or_none_ids": weak_or_none,
        "status": "DESCRIPTIVE_ONLY",
        "note": (
            "Single model judge over a context rubric; no human calibration. "
            "The rubric is descriptive, not a citation-support judgment; it does "
            "not change report_citation_support."
        ),
    }


def _fmt_rate(value: object) -> str:
    if value is None:
        return "NOT_MEASURED"
    return f"{float(value):.4f}"


def render_markdown(score: dict[str, object], labels: dict[str, dict[str, object]], claims: list[dict[str, object]]) -> str:
    dist = score["quality_distribution"]
    lines = [
        "# P3 context quality review",
        "",
        f"- **样本**：{score['n']} 条合成 claim（5 个任务）",
        f"- **状态**：**{score['status']}**，不是 citation support",
        f"- **有 context 从句**：{_fmt_rate(score['context_presence_rate'])}（{sum(dist[q] for q in PRESENT_QUALITIES)}/{score['n']}）",
        f"- **可接受（strong+adequate）**：{_fmt_rate(score['context_acceptable_rate'])}（{sum(dist[q] for q in ACCEPTABLE_QUALITIES)}/{score['n']}）",
        f"- **strong**：{_fmt_rate(score['context_strong_rate'])}（{dist['strong']}/{score['n']}）",
        f"- **weak/none**：{_fmt_rate(score['context_weak_rate'])}",
        f"- **grounded**：{_fmt_rate(score['grounded_rate'])}（yes {score['grounded_yes']} / no {score['grounded_no']}）",
        f"- **load-bearing**：{_fmt_rate(score['load_bearing_rate'])}（yes {score['load_bearing_yes']} / no {score['load_bearing_no']}）",
        "",
        "## 分布",
        "",
        "| quality | n |",
        "|---|---:|",
    ]
    for q in QUALITIES:
        lines.append(f"| {q} | {dist[q]} |")
    lines += [
        "",
        "## 每任务",
        "",
        "| task | n | strong | adequate | weak | none | unclear |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for task_id, item in score["by_task"].items():
        lines.append(
            f"| {task_id} | {item['n']} | {item['strong']} | {item['adequate']} | "
            f"{item['weak']} | {item['none']} | {item['unclear']} |"
        )
    lines += [
        "",
        "## weak / none / unclear 样例",
        "",
    ]
    shown = 0
    for claim in claims:
        cid = str(claim["claim_id"])
        label = labels[cid]
        if label["context_quality"] not in ("weak", "none", "unclear"):
            continue
        lines.append(
            f"- `{cid}` **{label['context_quality']}** — {label['reason']} "
            f"（context: {label['context_clause'] or '∅'}）"
        )
        shown += 1
        if shown >= 8:
            break
    if shown == 0:
        lines.append("- 无。")
    lines += [
        "",
        "## 口径与边界",
        "",
        "- 该评审只判断 context 是否存在、是否 grounded、是否 load-bearing；不判断 finding 是否被证据支持。",
        "- 单模型评审，没有 human calibration；不能替代 `report_citation_support`，也不改变 P8 gate。",
        "- exact `context+evidence` 指标测的是“完整证据句复用”，不是 context 质量；两者不要混用。",
    ]
    return "\n".join(lines) + "\n"


def run_packet(
    packet: dict[str, object],
    *,
    out_dir: Path,
    key: str,
    base_url: str,
    model: str,
    prompt_profile: str = "a",
    labels_out: Path | None = None,
    group_size: int = 40,
    limit: int | None = None,
) -> dict[str, object]:
    if prompt_profile not in PROMPT_PROFILES:
        raise ValueError(f"unknown prompt profile: {prompt_profile}")
    prompt = PROMPT_PROFILES[prompt_profile]
    suffix = PROFILE_SUFFIXES[prompt_profile]
    claims = packet["claims"]
    if limit is not None:
        claims = claims[:limit]
    items = _claim_items({"claims": claims})
    out_dir.mkdir(parents=True, exist_ok=True)
    labels_path = labels_out or out_dir / f"context_labels{suffix}.json"
    raw_path = out_dir / f"context_raw{suffix}.jsonl"
    existing = _labels_from(labels_path) if labels_path.exists() else {}
    selected = [item for item in items if str(item["claim_id"]) not in existing]
    labels = dict(existing)
    calls: list[dict[str, Any]] = []
    if not selected:
        return {"labels": labels, "calls": calls, "labels_path": labels_path}
    for start in range(0, len(selected), group_size):
        group = selected[start : start + group_size]
        group_no = start // group_size + 1
        print(f"context judge[{prompt_profile}] calling group {group_no} n={len(group)}", flush=True)
        got, usage, meta = _call_model(
            group,
            key=key,
            base_url=base_url,
            model=model,
            prompt=prompt,
        )
        labels.update(got)
        calls.append({"group": group_no, "n": len(group), **usage})
        with raw_path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "ts_iso": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        "group": group_no,
                        "n": len(group),
                        "claim_ids": [item["claim_id"] for item in group],
                        "model": model,
                        "temperature": 0,
                        "prompt_profile": prompt_profile,
                        "prompt_sha256": _sha256(prompt),
                        "response_content": meta["response_content"],
                        "usage": meta["usage_raw"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
        _write_json(
            labels_path,
            {
                "schema": "p3-context-quality-v1",
                "model": model,
                "annotator": ANNOTATOR_IDENTITY,
                "prompt_profile": prompt_profile,
                "prompt_sha256": _sha256(prompt),
                "labels": labels,
                "calls": calls,
            },
        )
    return {"labels": labels, "calls": calls, "labels_path": labels_path}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--stage", choices=("build", "run", "score", "all"), default="all")
    parser.add_argument(
        "--prompt-profile",
        choices=tuple(PROMPT_PROFILES),
        default="a",
        help="a = primary rubric; b = independent second-review rubric",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--api-key-file", type=Path, default=None)
    parser.add_argument("--labels-out", type=Path, default=None)
    parser.add_argument("--group-size", type=int, default=40)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--expected-count", type=int, default=34)
    args = parser.parse_args(argv)

    out = args.out
    suffix = PROFILE_SUFFIXES[args.prompt_profile]
    packet_path = out / "context_packet.json"
    labels_path = args.labels_out or out / f"context_labels{suffix}.json"
    score_json = out / f"context_score{suffix}.json"
    score_md = out / f"context_score{suffix}.md"

    if args.stage in ("build", "all"):
        packet = build_context_packet(
            args.report_dir,
            args.db,
            expected_count=args.expected_count,
            model=args.model,
        )
        _write_json(packet_path, packet)
        print(
            f"context packet wrote {packet_path} claims={packet['claim_count']} "
            f"tasks={len(packet['by_task'])}"
        )

    if args.stage in ("run", "all"):
        key = os.environ.get("RESEARCHOS_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")
        if args.api_key_file is not None:
            try:
                key = _read_api_key_file(args.api_key_file)
            except OSError as exc:
                print(f"cannot read api key file {args.api_key_file}: {exc}")
                return 3
        if not key:
            print("NO_CREDENTIAL: set RESEARCHOS_LLM_API_KEY or DEEPSEEK_API_KEY")
            return 3
        if args.model != DEFAULT_MODEL:
            print(f"refusing model {args.model!r}: this evaluation is pinned to {DEFAULT_MODEL}")
            return 2
        if not packet_path.exists():
            print(f"missing context packet: {packet_path}; run --stage build first")
            return 2
        packet = _read_json(packet_path)
        result = run_packet(
            packet,
            out_dir=out,
            key=key,
            base_url=args.base_url,
            model=args.model,
            prompt_profile=args.prompt_profile,
            labels_out=args.labels_out,
            group_size=args.group_size,
            limit=args.limit,
        )
        print(
            f"context labels wrote {result['labels_path']} "
            f"labels={len(result['labels'])} profile={args.prompt_profile}"
        )

    if args.stage in ("score", "all"):
        if not packet_path.exists() or not labels_path.exists():
            print("missing context packet or labels; run build/run first")
            return 2
        packet = _read_json(packet_path)
        labels = _labels_from(labels_path)
        score = summarize(packet["claims"], labels)
        score["model"] = _read_json(labels_path).get("model", args.model)
        score["prompt_profile"] = _read_json(labels_path).get(
            "prompt_profile", args.prompt_profile
        )
        score["prompt_sha256"] = _read_json(labels_path).get("prompt_sha256", "")
        _write_json(score_json, score)
        score_md.write_text(
            render_markdown(score, labels, packet["claims"]), encoding="utf-8"
        )
        print(json.dumps(score, ensure_ascii=False, indent=2))
        print(f"context score wrote {score_json} and {score_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
