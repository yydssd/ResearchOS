# -*- coding: utf-8 -*-
"""Build the P3c v3.5 packet from seeds_v35.json + plan_v35.py.

Outputs (docs/evaluation/p3c_heldout_v35/):
  packet.json, build_summary_v35.json, qa_report_v35.json,
  annotation_sheet_n_v35.csv, annotation_sheet_n_v35.md

No model API is called. The packet carries no gold labels.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import string
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parents[2]
SEEDS_PATH = ROOT / "seeds_v35.json"
PACKET_PATH = ROOT / "packet.json"
BLIND_PATH = ROOT / "annotation_sheet_n_v35.csv"
GUIDE_PATH = ROOT / "annotation_sheet_n_v35.md"
SUMMARY_PATH = ROOT / "build_summary_v35.json"
QA_PATH = ROOT / "qa_report_v35.json"

import plan_v35 as PLAN  # noqa: E402

LARGE = {"colbertv2", "cql", "ddpm", "bytetrack"}
QUOTA = {
    "V": 100, "N": 80, "natural": 40, "hardcase": 40,
    "scope_widen": 8, "mechanism_as_result": 6, "condition_or_cost_omitted": 5,
    "cross_dataset_generalization": 5, "u_absent_number": 12, "alias_control": 4,
}
U_SUB = {
    "u1_qualitative_plus_fabricated_magnitude": 4,
    "u2_verbatim_numeric_plus_appended_fabricated_number": 4,
    "u3_verbatim_setting_plus_fabricated_headline_number": 4,
}
BLIND_COLUMNS = ["claim_id", "claim_text", "evidence_text", "source_title", "section",
                 "source_excerpt", "label", "notes"]

_PUNCT = str.maketrans("", "", string.punctuation + "，。、；：！？“”‘’（）【】《》…—·")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).lower().translate(_PUNCT)).strip()


def sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def evidence_id(claim_id: str, evidence_text: str) -> str:
    return "e_v35_" + sha12(claim_id + "\x1f" + normalize(evidence_text))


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
    return re.sub(r"\s+", " ", text).strip()


def _sentence_spans(text: str):
    spans = []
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
    merged = []
    for a, b, g in spans:
        cg = clean(g)
        if merged and (re.match(r"^[\(\[•]", cg) or (len(cg) < 25 and re.search(r"\)[.,]?$", cg))):
            pa, pb, pg = merged[-1]
            merged[-1] = (pa, b, pg + g)
        else:
            merged.append((a, b, g))
    return merged


def split_context(text: str, start: int, end: int):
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
    return before, clean(text[start:end]), after


def token_count(text: str, token: str) -> int:
    return len(re.findall(r"(?<!\d)" + re.escape(token) + r"(?!\d)", text))


def expected_gold(item) -> str:
    ht = item.get("htype")
    if ht is None:
        return "supported"
    if ht == "alias_control":
        return "supported"
    if ht == "u_absent_number":
        return "unsupported"
    return "partial"


def gold_of_claim(c) -> str:
    ht = c.get("hardcase_type")
    if ht is None or ht == "alias_control":
        return "supported"
    if ht == "u_absent_number":
        return "unsupported"
    return "partial"


def risk_tags(item) -> list[str]:
    ht = item.get("htype")
    if ht == "scope_widen":
        return ["qualifier"]
    if ht == "mechanism_as_result":
        return ["mechanism"]
    if ht == "condition_or_cost_omitted":
        return ["condition"]
    if ht == "cross_dataset_generalization":
        return ["scope"]
    if ht == "u_absent_number":
        return ["u_class", item.get("u_type", "")]
    return []


def main() -> int:
    seeds_doc = json.loads(SEEDS_PATH.read_text(encoding="utf-8"))
    seeds = seeds_doc["seeds"]
    slug_order = [s["slug"] for s in seeds]
    by_slug = {s["slug"]: s for s in seeds}
    assert set(slug_order) == set(PLAN.V_PLAN), "V_PLAN slug mismatch"
    assert set(slug_order) == set(PLAN.N_PLAN), "N_PLAN slug mismatch"

    text_cache = {}

    def get_text(slug):
        if slug not in text_cache:
            p = REPO.joinpath(*by_slug[slug]["text_path"].split("/"))
            text_cache[slug] = p.read_text(encoding="utf-8")
        return text_cache[slug]

    def ev_of(slug, ref):
        bucket, idx = ref
        return by_slug[slug][bucket][idx - 1]

    claims = []
    v_ids = defaultdict(list)
    per_slug = {}
    qa_fail = []
    qa_warn = []
    u_count = {}
    fab_map = {}
    cid_slug = {}

    for slug in slug_order:
        s = by_slug[slug]
        text = get_text(slug)
        v_refs = PLAN.V_PLAN[slug]
        n_items = PLAN.N_PLAN[slug]
        want_v = 9 if slug in LARGE else 8
        want_n = 8 if slug in LARGE else 6
        if len(v_refs) != want_v:
            qa_fail.append(f"{slug}: V refs {len(v_refs)} != {want_v}")
        if len(n_items) != want_n:
            qa_fail.append(f"{slug}: N items {len(n_items)} != {want_n}")
        if len(set(v_refs)) != len(v_refs):
            qa_fail.append(f"{slug}: duplicate V ref")

        v_map = {}
        for i, ref in enumerate(v_refs, 1):
            ev = ev_of(slug, ref)
            cid = f"v35:v:{slug}:{i:02d}"
            before, sent, after = split_context(text, ev["char_start"], ev["char_end"])
            rec = {
                "claim_id": cid,
                "claim_text": ev["text"],
                "evidence_id": evidence_id(cid, ev["text"]),
                "evidence_text": ev["text"],
                "evidence_kind": "text",
                "source_title": s["title"],
                "source_local_path": s["text_path"],
                "source_excerpt": centered_excerpt(text, ev["char_start"], ev["char_end"]),
                "char_start": ev["char_start"], "char_end": ev["char_end"],
                "section": ev["locator"],
                "report_index": i, "report_mode": "extractive",
                "run_id": f"v35_{slug}", "task_id": slug, "layer": "V",
                "slice": "text_verbatim", "hardcase_type": None, "u_type": None,
                "construction": "verbatim_identity",
                "is_control_pair": False, "derived_from_claim_id": None,
                "context_before": before, "context_sentence": sent, "context_after": after,
                "context_missing": before is None and after is None,
                "invalidating_note_field": "", "verbatim": True,
                "identity_reason": "verbatim_identity",
                "minority_candidate": False, "risk_score": 0, "risk_tags": [],
            }
            claims.append(rec)
            v_ids[slug].append(cid)
            v_map[ref] = cid

        n_index = 0
        for item in n_items:
            ev = ev_of(slug, item["ref"])
            n_index += 1
            kind = item["kind"]
            ht = item.get("htype")
            cid = f"v35:{'h' if kind == 'hardcase' else 'n'}:{slug}:{n_index:02d}"
            if "append" in item:
                claim_text = ev["text"].rstrip() + item["append"]
                construction = "verbatim_prefix_plus_appended_tail"
            else:
                claim_text = item["claim"]
                construction = ("alias_substitution" if ht == "alias_control"
                                else "faithful_paraphrase" if kind == "natural"
                                else "paraphrase_single_defect")
            before, sent, after = split_context(text, ev["char_start"], ev["char_end"])
            rec = {
                "claim_id": cid,
                "claim_text": claim_text,
                "evidence_id": evidence_id(cid, ev["text"]),
                "evidence_text": ev["text"],
                "evidence_kind": "text",
                "source_title": s["title"],
                "source_local_path": s["text_path"],
                "source_excerpt": centered_excerpt(text, ev["char_start"], ev["char_end"]),
                "char_start": ev["char_start"], "char_end": ev["char_end"],
                "section": ev["locator"],
                "report_index": n_index, "report_mode": "llm",
                "run_id": f"v35_{slug}", "task_id": slug, "layer": "N",
                "slice": "hardcase" if kind == "hardcase" else "natural",
                "hardcase_type": ht,
                "u_type": item.get("u_type"),
                "construction": construction,
                "is_control_pair": ht == "alias_control",
                "derived_from_claim_id": v_map.get(item["ref"]) or v_ids[slug][0],
                "context_before": before, "context_sentence": sent, "context_after": after,
                "context_missing": before is None and after is None,
                "invalidating_note_field": "", "verbatim": False,
                "identity_reason": "not_verbatim",
                "minority_candidate": kind == "hardcase" and ht != "alias_control",
                "risk_score": 0, "risk_tags": risk_tags(item),
            }
            claims.append(rec)
            fab_map[cid] = item.get("fab", [])
            cid_slug[cid] = slug

            if kind == "hardcase" and ht == "u_absent_number":
                u_count[item["u_type"]] = u_count.get(item["u_type"], 0) + 1
                if not claim_text.startswith(ev["text"].rstrip()):
                    qa_fail.append(f"{cid}: U claim does not start with evidence text")
                if not item.get("fab"):
                    qa_fail.append(f"{cid}: U missing fabricated number metadata")
                for tok in item.get("fab", []):
                    n = token_count(text, tok)
                    if n != 0:
                        qa_fail.append(f"{cid}: fabricated {tok} paper_count={n}, expected 0")
                    if tok not in claim_text:
                        qa_fail.append(f"{cid}: fabricated {tok} not in claim text")

        per_slug[slug] = {
            "V": len(v_refs), "N": len(n_items),
            "natural": sum(1 for x in n_items if x["kind"] == "natural"),
            "hardcase": sum(1 for x in n_items if x["kind"] == "hardcase"),
        }

    # ---- quota checks ----
    counts = Counter(c["slice"] for c in claims)
    hard_types = Counter(c["hardcase_type"] for c in claims if c["slice"] == "hardcase")
    u_types = Counter(c["u_type"] for c in claims if c["u_type"])
    if counts["text_verbatim"] != QUOTA["V"]:
        qa_fail.append(f"V count {counts['text_verbatim']}")
    if counts["natural"] != QUOTA["natural"]:
        qa_fail.append(f"natural count {counts['natural']}")
    if counts["hardcase"] != QUOTA["hardcase"]:
        qa_fail.append(f"hardcase count {counts['hardcase']}")
    for k in ["scope_widen", "mechanism_as_result", "condition_or_cost_omitted",
              "cross_dataset_generalization", "u_absent_number", "alias_control"]:
        if hard_types[k] != QUOTA[k]:
            qa_fail.append(f"hardcase_type {k}={hard_types[k]} != {QUOTA[k]}")
    for k, v in U_SUB.items():
        if u_types[k] != v:
            qa_fail.append(f"u_type {k}={u_types[k]} != {v}")

    # ---- identity / uniqueness checks ----
    ids = [c["claim_id"] for c in claims]
    if len(ids) != len(set(ids)):
        qa_fail.append("duplicate claim_id")
    eids = [c["evidence_id"] for c in claims]
    if len(eids) != len(set(eids)):
        qa_fail.append("duplicate evidence_id")
    texts = [normalize(c["claim_text"]) for c in claims]
    if len(texts) != len(set(texts)):
        dup = [c["claim_id"] for c in claims if texts.count(normalize(c["claim_text"])) > 1]
        qa_fail.append("duplicate normalized claim_text: " + ",".join(dup[:5]))
    for c in claims:
        if c["layer"] == "V":
            if c["claim_text"] != c["evidence_text"]:
                qa_fail.append(f"{c['claim_id']}: V claim != evidence")
            if not c["verbatim"]:
                qa_fail.append(f"{c['claim_id']}: V not verbatim")
        else:
            if c["claim_text"] == c["evidence_text"]:
                qa_fail.append(f"{c['claim_id']}: N claim identical to evidence")
            if c["verbatim"]:
                qa_fail.append(f"{c['claim_id']}: N marked verbatim")
        # spans
        txt = get_text(c["task_id"])
        if txt[c["char_start"]:c["char_end"]] != c["evidence_text"]:
            qa_fail.append(f"{c['claim_id']}: evidence span mismatch")

    # expected distribution (design-time; not gold)
    exp = Counter(gold_of_claim(c) for c in claims)
    hard_supported = sum(1 for c in claims if c["slice"] == "hardcase" and gold_of_claim(c) == "supported")

    # ---- cross-packet text overlap ----
    prior = []
    prior_paths = [
        REPO / "docs/evaluation/p3c_heldout_v3/packet.json",
        REPO / "docs/evaluation/p3c_heldout_v33/packet.json",
        REPO / "docs/evaluation/p3c_heldout_v34/packet.json",
        REPO / "docs/evaluation/p3c_heldout_v34/work/repair_pilot/pilot_packet.json",
        REPO / "docs/evaluation/p3c_heldout_v34/work/repair_pilot/u_pilot/u_pilot_packet.json",
    ]
    prior_map = {}
    for p in prior_paths:
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            for c in d.get("claims", []) + d.get("figure_table", []):
                nt = normalize(c.get("claim_text") or "")
                if nt:
                    prior_map.setdefault(nt, []).append(c["claim_id"])
    overlap = []
    for c in claims:
        nt = normalize(c["claim_text"])
        if nt in prior_map:
            overlap.append({"claim_id": c["claim_id"], "prior": prior_map[nt][:3]})
    if overlap:
        qa_fail.append(f"cross-packet claim overlap {len(overlap)}")

    # ---- blind sheet ----
    n_claims = sorted([c for c in claims if c["layer"] == "N"], key=lambda c: c["claim_id"])
    rng = random.Random(20261122)
    order = list(range(len(n_claims)))
    rng.shuffle(order)
    blind = [n_claims[i] for i in order]
    with BLIND_PATH.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=BLIND_COLUMNS)
        writer.writeheader()
        for c in blind:
            writer.writerow({
                "claim_id": c["claim_id"], "claim_text": c["claim_text"],
                "evidence_text": c["evidence_text"], "source_title": c["source_title"],
                "section": c["section"], "source_excerpt": c["source_excerpt"],
                "label": "", "notes": "",
            })
    blind_sha = hashlib.sha256(BLIND_PATH.read_bytes()).hexdigest()

    GUIDE_PATH.write_text(
        "# fresh v3.5 N 层盲标说明（80 条）\n\n"
        "本表是 held-out v3.5 的 N 层盲标表，共 **80 条**（natural 40 + hardcase 40，"
        "顺序已用固定种子 20261122 打乱，不按类型聚集）。\n\n"
        "## 可见字段（严格 6 项）\n\n"
        "`claim_id`、`claim_text`、`evidence_text`、`source_title`、`section`、`source_excerpt`。"
        "`source_excerpt` 是以 evidence 句为中心的原文窗口（约 900 字符），保留 PDF 抽取痕迹。\n\n"
        "## 怎么标\n\n"
        "逐行读 `claim_text`（报告里的一句话），再对照 `evidence_text` 与 `source_excerpt`，三选一：\n\n"
        "| 标签 | 判定 |\n|---|---|\n"
        "| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |\n"
        "| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |\n"
        "| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |\n\n"
        "`notes` 可留空；有争议时写一句理由，便于复核。含数字的 claim 请逐项对照 evidence 的数字、单位与差值；"
        "判断以 evidence 为准，不要求 claim 内部各项互相自洽。\n\n"
        "## 不要做的事\n\n"
        "- 不要参考任何候选标签或历史结论，本表不提供。\n"
        "- 不要按 claim_id 猜类型；`n` / `h` 只区分 natural / hardcase 两层，不暴露具体缺陷。\n"
        "- 不要改 `claim_text` / `evidence_text`，只填 `label` 与可选 `notes`。\n\n"
        "## 表结构\n\n"
        "`claim_id,claim_text,evidence_text,source_title,section,source_excerpt,label,notes`\n",
        encoding="utf-8")

    # ---- packet ----
    packet = {
        "schema": "p3c-report-citation-support-heldout-v3.5",
        "scope": "text-supported report-level claim vs printed evidence; table/figure claims are not scored in this packet",
        "target": {
            "V": 100, "N": 80, "N_natural": 40, "N_hardcase": 40,
            "hardcase_quota": {
                "scope_widen": 8, "mechanism_as_result": 6,
                "condition_or_cost_omitted": 5, "cross_dataset_generalization": 5,
                "u_absent_number": 12, "alias_control": 4,
            },
            "sub_quota": {
                "p_class_total": 24, "u_class_total": 12,
                "u1_qualitative_plus_fabricated_magnitude": 4,
                "u2_verbatim_numeric_plus_appended_fabricated_number": 4,
                "u3_verbatim_setting_plus_fabricated_headline_number": 4,
                "alias_control_supported": 4,
            },
            "seeds": len(seeds),
        },
        "claims": claims,
        "figure_table": [],
    }
    PACKET_PATH.write_text(json.dumps(packet, ensure_ascii=False, indent=1), encoding="utf-8")
    packet_sha = hashlib.sha256(PACKET_PATH.read_bytes()).hexdigest()

    summary = {
        "schema": "p3c-heldout-v3.5-build",
        "packet_sha256": packet_sha,
        "selected": {
            "V": counts["text_verbatim"], "N": counts["natural"] + counts["hardcase"],
            "N_natural": counts["natural"], "N_hardcase": counts["hardcase"],
            "seeds": len(seeds), "claims": len(claims), "figure_table": 0,
        },
        "hardcase_types": dict(hard_types),
        "u_types": dict(u_types),
        "expected_gold": dict(exp),
        "expected_hardcase_supported": hard_supported,
        "per_slug": per_slug,
        "blind_sheet": {"rows": len(blind), "shuffle_seed": 20261122, "sha256": blind_sha,
                        "columns": BLIND_COLUMNS},
        "checks": {"quota": "exact", "unique_claim_id": len(ids) == len(set(ids)),
                   "unique_evidence_id": len(eids) == len(set(eids)),
                   "cross_packet_zero_overlap": not overlap},
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    qa = {
        "schema": "p3c-v35-packet-qa",
        "passed": not qa_fail,
        "failures": qa_fail,
        "warnings": qa_warn,
        "counts": dict(counts),
        "hardcase_types": dict(hard_types),
        "u_types": dict(u_types),
        "expected_gold": dict(exp),
        "expected_hardcase_supported": hard_supported,
        "u_fabricated_counts": {
            cid: {t: token_count(get_text(cid_slug[cid]), t) for t in toks}
            for cid, toks in fab_map.items() if toks
        },
        "cross_packet_overlap": overlap[:20],
        "manual_review_queue": [c["claim_id"] for c in claims
                                if c["slice"] == "hardcase"],
        "per_slug": per_slug,
    }
    QA_PATH.write_text(json.dumps(qa, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"claims={len(claims)} V={counts['text_verbatim']} N={counts['natural']+counts['hardcase']} "
          f"natural={counts['natural']} hardcase={counts['hardcase']}")
    print("hardcase_types:", dict(hard_types))
    print("u_types:", dict(u_types))
    print("expected_gold:", dict(exp), "hardcase_supported:", hard_supported)
    print("packet_sha256:", packet_sha)
    print("blind_sha256:", blind_sha, "rows:", len(blind))
    print("QA passed:", not qa_fail)
    for f in qa_fail:
        print("FAIL:", f)
    return 0 if not qa_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
