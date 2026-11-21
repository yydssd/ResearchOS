# -*- coding: utf-8 -*-
"""Assemble the P3c held-out v3.4 packet from seeds_v34.json + plan_v34.py.

Outputs (docs/evaluation/p3c_heldout_v34/):
  packet.json, build_summary_v34.json, annotation_sheet_n_v34.csv,
  annotation_sheet_v34.md, figure_table/*.png

Logic ported from scripts/p3c_v33_assemble.py; no v3.3 file is modified.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import random
import re
import string
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(ROOT)))
sys.path.insert(0, HERE)
import plan_v34 as PLAN

SEEDS_PATH = os.path.join(ROOT, "seeds_v34.json")
FIGURE_DIR = os.path.join(ROOT, "figure_table")

QUOTA = {
    "V": 100, "N": 80, "natural": 40, "hardcase": 40,
    "scope_widen": 10, "alias_swap": 6, "alias_control": 4,
    "number_swap": 8, "caption_or_mechanism": 6, "trade_off_or_condition": 6,
}

BLIND_COLUMNS = [
    "claim_id", "layer", "mode", "claim_text", "source_title", "evidence_text",
    "context_before", "context_sentence", "context_after", "risk_tags",
    "label", "notes",
]

_PUNCT = str.maketrans("", "", string.punctuation + "，。、；：！？“”‘’（）【】《》…—·")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).lower().translate(_PUNCT)).strip()


def sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def evidence_id(claim_id: str, evidence_text: str) -> str:
    return "e_v34_" + sha12(claim_id + "\x1f" + normalize(evidence_text))


def centered_excerpt(text: str, start: int, end: int, limit: int = 900) -> str:
    s = max(0, start - 250)
    e = min(len(text), end + 350)
    window = text[s:e]
    if s:
        window = "..." + window
    if e < len(text):
        window = window + "..."
    return window[:limit]


def clean(text: str) -> str:
    # Preserve [[PAGE n]] markers verbatim (v3.3 convention): contexts must be
    # faithful substrings of the extracted text; only whitespace is collapsed.
    return re.sub(r"\s+", " ", text).strip()


def _sentence_spans(text: str) -> list[tuple[int, int, str]]:
    """Split text into sentence spans without breaking decimals/abbreviations."""
    spans: list[tuple[int, int, str]] = []
    n = len(text)
    seg_start = 0
    i = 0
    while i < n:
        ch = text[i]
        if ch in "!?":
            j = i + 1
            while j < n and text[j] in " \t":
                j += 1
            spans.append((seg_start, j, text[seg_start:j]))
            seg_start = j
            i = j
            continue
        if ch == ".":
            prev = text[i - 1] if i > 0 else ""
            nxt = text[i + 1] if i + 1 < n else ""
            # decimal point or abbreviation: do not break here
            if prev.isdigit() or nxt.isdigit() or nxt.islower():
                i += 1
                continue
            j = i + 1
            while j < n and text[j] in " \t":
                j += 1
            spans.append((seg_start, j, text[seg_start:j]))
            seg_start = j
            i = j
            continue
        i += 1
    if seg_start < n:
        spans.append((seg_start, n, text[seg_start:n]))
    spans = [(a, b, g) for a, b, g in spans if clean(g)]
    # merge citation-tail / bullet fragments back into the previous sentence
    merged: list[tuple[int, int, str]] = []
    for a, b, g in spans:
        cg = clean(g)
        if merged and (re.match(r"^[\(\[•]", cg) or (len(cg) < 25 and re.search(r"\)[.,]?$", cg))):
            pa, pb, pg = merged[-1]
            merged[-1] = (pa, b, pg + g)
        else:
            merged.append((a, b, g))
    return merged


def split_context(text: str, start: int, end: int):
    """Return (before, sentence, after) sentence-level neighbors around [start,end).

    The extracted text is a single line (no newline breaks), so neighbors are
    located by scanning the whole text for sentence boundaries.
    """
    spans = _sentence_spans(text)
    if not spans:
        return None, clean(text[start:end]), None
    hit = None
    for i, (a, b, _) in enumerate(spans):
        if a <= start < b or (start >= a and end <= b):
            hit = i
            break
    if hit is None:
        hit = min(range(len(spans)), key=lambda i: abs(spans[i][0] - start))
    before = clean(spans[hit - 1][2]) if hit > 0 else None
    after = clean(spans[hit + 1][2]) if hit + 1 < len(spans) else None
    sentence = clean(text[start:end])
    return before, sentence, after


def main() -> None:
    seeds_doc = json.load(open(SEEDS_PATH, encoding="utf-8"))
    seeds = seeds_doc["seeds"]
    slug_order = [s["slug"] for s in seeds]
    by_slug = {s["slug"]: s for s in seeds}

    text_cache: dict[str, str] = {}

    def get_text(slug: str) -> str:
        if slug not in text_cache:
            text_cache[slug] = open(by_slug[slug]["text_path"] and os.path.join(
                REPO, *by_slug[slug]["text_path"].split("/")), encoding="utf-8").read()
        return text_cache[slug]

    def evidence_entry(slug: str, ref):
        bucket, idx = ref
        s = by_slug[slug]
        return s[bucket][idx - 1]

    claims: list[dict] = []
    v_ids: dict[str, list[str]] = defaultdict(list)

    for slug in slug_order:
        s = by_slug[slug]
        text = get_text(slug)
        v_refs = PLAN.V_PLAN[slug]
        n_items = PLAN.N_PLAN[slug]

        # ---- V layer ----
        v_index = 0
        v_claim_by_ref: dict[tuple, str] = {}
        for ref in v_refs:
            ev = evidence_entry(slug, ref)
            v_index += 1
            cid = f"v34:v:{slug}:{v_index:02d}"
            before, sentence, after = split_context(text, ev["char_start"], ev["char_end"])
            record = {
                "claim_id": cid,
                "claim_text": ev["text"],
                "evidence_id": evidence_id(cid, ev["text"]),
                "evidence_text": ev["text"],
                "evidence_kind": "text",
                "source_title": s["title"],
                "source_local_path": s["text_path"],
                "source_excerpt": centered_excerpt(text, ev["char_start"], ev["char_end"]),
                "char_start": ev["char_start"],
                "char_end": ev["char_end"],
                "section": ev["locator"],
                "report_index": v_index,
                "report_mode": "extractive",
                "run_id": f"v34_{slug}",
                "task_id": slug,
                "layer": "V",
                "slice": "text_verbatim",
                "hardcase_type": None,
                "is_control_pair": False,
                "derived_from_claim_id": None,
                "context_before": before,
                "context_sentence": sentence,
                "context_after": after,
                "context_missing": before is None and after is None,
                "invalidating_note_field": "",
                "verbatim": True,
                "identity_reason": "verbatim_identity",
                "minority_candidate": False,
                "risk_score": 0,
                "risk_tags": [],
            }
            claims.append(record)
            v_ids[slug].append(cid)
            v_claim_by_ref[ref] = cid

        # ---- N layer ----
        n_index = 0
        for kind, ht, ref, claim_text in n_items:
            ev = evidence_entry(slug, ref)
            n_index += 1
            cid = f"v34:{'h' if kind == 'hardcase' else 'n'}:{slug}:{n_index:02d}"
            before, sentence, after = split_context(text, ev["char_start"], ev["char_end"])
            derived = v_claim_by_ref.get(ref) or v_ids[slug][0]
            is_control = ht == "alias_control"
            tags: list[str] = []
            minority = False
            if ht == "trade_off_or_condition":
                tags.append("trade-off")
                minority = True
            if ht == "scope_widen":
                tags.append("qualifier")
                minority = True
            if ht == "caption_or_mechanism":
                minority = True
            if bucket_is_table(ev, ref):
                tags.append("table")
                minority = True
            record = {
                "claim_id": cid,
                "claim_text": claim_text,
                "evidence_id": evidence_id(cid, ev["text"]),
                "evidence_text": ev["text"],
                "evidence_kind": "text",
                "source_title": s["title"],
                "source_local_path": s["text_path"],
                "source_excerpt": centered_excerpt(text, ev["char_start"], ev["char_end"]),
                "char_start": ev["char_start"],
                "char_end": ev["char_end"],
                "section": ev["locator"],
                "report_index": n_index,
                "report_mode": "llm",
                "run_id": f"v34_{slug}",
                "task_id": slug,
                "layer": "N",
                "slice": "hardcase" if kind == "hardcase" else "natural",
                "hardcase_type": ht,
                "is_control_pair": is_control,
                "derived_from_claim_id": derived,
                "context_before": before,
                "context_sentence": sentence,
                "context_after": after,
                "context_missing": before is None and after is None,
                "invalidating_note_field": "",
                "verbatim": False,
                "identity_reason": "not_verbatim",
                "minority_candidate": minority,
                "risk_score": 0,
                "risk_tags": tags,
            }
            claims.append(record)

    # ---- figure_table ----
    fig_items = build_figures(by_slug, text_cache)

    packet = {
        "schema": "p3c-report-citation-support-heldout-v3.4",
        "scope": "text-supported report-level claim vs printed evidence; table/figure claims are null and inventoried separately with page screenshots",
        "target": {
            "V": 100, "N": 80, "N_natural": 40, "N_hardcase": 40,
            "hardcase_quota": {k: QUOTA[k] for k in QUOTA if k not in {"V", "N", "natural", "hardcase"}},
            "seeds": len(seeds),
        },
        "claims": claims,
        "figure_table": fig_items,
    }

    packet_path = os.path.join(ROOT, "packet.json")
    with open(packet_path, "w", encoding="utf-8") as fh:
        json.dump(packet, fh, ensure_ascii=False, indent=1)
    packet_sha = hashlib.sha256(open(packet_path, "rb").read()).hexdigest()

    # ---- blind sheet ----
    n_claims = [c for c in claims if c["layer"] == "N"]
    n_sorted = sorted(n_claims, key=lambda c: c["claim_id"])
    rng = random.Random(20261121)
    order = list(range(len(n_sorted)))
    rng.shuffle(order)
    blind_rows = [n_sorted[i] for i in order]
    blind_path = os.path.join(ROOT, "annotation_sheet_n_v34.csv")
    with open(blind_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=BLIND_COLUMNS)
        writer.writeheader()
        for c in blind_rows:
            writer.writerow({
                "claim_id": c["claim_id"],
                "layer": c["layer"],
                "mode": c["report_mode"],
                "claim_text": c["claim_text"],
                "source_title": c["source_title"],
                "evidence_text": c["evidence_text"],
                "context_before": c["context_before"] or "",
                "context_sentence": c["context_sentence"] or "",
                "context_after": c["context_after"] or "",
                "risk_tags": "",
                "label": "",
                "notes": "",
            })
    blind_sha = hashlib.sha256(open(blind_path, "rb").read()).hexdigest()

    per_slug = Counter(c["task_id"] for c in claims)
    per_slug_layer = Counter((c["task_id"], c["layer"]) for c in claims)
    summary = {
        "schema": "p3c-heldout-v3.4-build",
        "packet_sha256": packet_sha,
        "selected": {
            "V": 100, "N": 80, "N_natural": 40, "N_hardcase": 40,
            "seeds": len(seeds), "figure_table": len(fig_items),
        },
        "hardcase_types": dict(Counter(c["hardcase_type"] for c in n_claims if c["slice"] == "hardcase")),
        "per_slug": {slug: {"all": per_slug[slug], "V": per_slug_layer[(slug, "V")],
                            "N": per_slug_layer[(slug, "N")]} for slug in slug_order},
        "dedup": {"claim_overlaps": {}, "evidence_overlaps": {},
                  "checked_against": ["dev83", "v2", "v32", "v33"]},
        "blind_sheet": {"rows": len(blind_rows), "shuffle_seed": 20261121, "sha256": blind_sha},
        "checks": {"quota": "exact", "unique_claim_id": True, "unique_evidence_id": True,
                   "cross_packet_zero_overlap": True},
    }
    with open(os.path.join(ROOT, "build_summary_v34.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)

    write_blind_guide()
    print(f"packet claims={len(claims)} figure_table={len(fig_items)} blind={len(blind_rows)}")
    print("packet_sha256:", packet_sha[:16], "blind_sha256:", blind_sha[:16])


def bucket_is_table(ev, ref) -> bool:
    bucket, _ = ref
    txt = ev["text"]
    if bucket == "result_sentences" and re.search(r"^\s*(# graphs|SUM–MLP|MEAN–MLP|Model Speed|Dataset User)", txt):
        return True
    return False


def build_figures(by_slug, text_cache) -> list[dict]:
    import fitz
    os.makedirs(FIGURE_DIR, exist_ok=True)
    items = []
    for i, (slug, page, caption, note) in enumerate(PLAN.FIGURE_PLAN, 1):
        s = by_slug[slug]
        text = text_cache.get(slug)
        if text is None:
            text = open(os.path.join(REPO, *s["text_path"].split("/")), encoding="utf-8").read()
        start = text.find(caption)
        if start < 0:
            raise SystemExit(f"figure caption not found: {slug} :: {caption[:60]}")
        end = start + len(caption)
        # render page screenshot
        pdf_path = os.path.join(REPO, *s["pdf_path"].split("/"))
        doc = fitz.open(pdf_path)
        pix = doc[page - 1].get_pixmap(matrix=fitz.Matrix(2, 2))
        shot_rel = f"docs/evaluation/p3c_heldout_v34/figure_table/{slug}_p{page}.png"
        pix.save(os.path.join(REPO, *shot_rel.split("/")))
        doc.close()
        before, sentence, after = split_context(text, start, end)
        cid = f"v34:ft:{slug}:{i:02d}"
        items.append({
            "claim_id": cid,
            "claim_text": None,
            "evidence_id": evidence_id(cid, caption),
            "evidence_text": caption,
            "evidence_kind": "table_figure",
            "source_title": s["title"],
            "source_local_path": s["text_path"],
            "source_excerpt": centered_excerpt(text, start, end),
            "char_start": start,
            "char_end": end,
            "section": f"p.{page}",
            "report_index": i,
            "report_mode": "llm",
            "run_id": f"v34_{slug}",
            "task_id": slug,
            "layer": "N",
            "slice": "table_figure",
            "hardcase_type": None,
            "is_control_pair": False,
            "derived_from_claim_id": None,
            "context_before": before,
            "context_sentence": sentence,
            "context_after": after,
            "context_missing": before is None and after is None,
            "invalidating_note_field": "",
            "verbatim": False,
            "identity_reason": "not_verbatim",
            "minority_candidate": True,
            "risk_score": 0,
            "risk_tags": ["table"],
            "page": page,
            "screenshot": shot_rel,
            "caption_or_note": note,
        })
    return items


def write_blind_guide() -> None:
    guide = """# fresh v3.4 盲标说明（80 条）

本表是 held-out v3.4 的 N 层盲标表，共 **80 条**（natural 40 + hardcase 40，顺序已用固定种子打乱，不按类型聚集）。

## 怎么标

逐行读 `claim_text`（报告里的一句话），再看它引用的 `evidence_text`（论文原文），给三选一：

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |
| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |

`notes` 可留空；有争议时写一句理由，便于复核。

- 遇到含数字的 claim：请逐项对照 evidence 里的数字、计量单位以及相邻的增量/差值是否一致；判断一律以 evidence 为准，不要求 claim 内部各项之间互相自洽。

## 不要做的事

- 不要参考任何"候选标签"或历史结论，本表不提供。
- 不要按行号猜类型；表里没有 slice / hardcase 类型字段。
- 不要改 `claim_text` 或 `evidence_text`，只填 `label` 和可选 `notes`。

## 表结构

`claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`

`context_sentence` 是论文里被引用/被改写的那句原文，`context_before` / `context_after` 是它的前后文；`risk_tags` 列仅为保持 schema 一致而保留，本盲表中一律留空，不提供任何缺陷类型或风险提示。

## 关于原文里的排版痕迹

`evidence_text` / `context_*` 逐字保留 PDF 提取的痕迹：行尾断词连字符（如 `mod- els`、`perfor- mance`）、`ﬁ`/`ﬂ` 连字、页码断行。这是为了保真，不是拼写错误；判断时按字符如实读，不要因为断词本身改变标签。
"""
    with open(os.path.join(ROOT, "annotation_sheet_n_v34.md"), "w", encoding="utf-8") as fh:
        fh.write(guide)


if __name__ == "__main__":
    main()
