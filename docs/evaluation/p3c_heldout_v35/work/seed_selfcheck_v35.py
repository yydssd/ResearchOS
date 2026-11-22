# -*- coding: utf-8 -*-
"""v3.5 seed self-check (P1 gate).

Covers checks 1-4 and 7-9 of SEED_CANDIDATES_V35.md §4 mechanically; the
sister-paper review (5) and license recheck (6) are separate artifacts and are
cross-checked here if present. Checks 9 (V/N counts) are packet-level and are
reported as pending, not passed.

Run:  python seed_selfcheck_v35.py
"""
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parents[2]
SEEDS = ROOT / "seeds_v35.json"
EXCL = REPO / "docs/evaluation/p3c_heldout_v34/work/exclusion_pool_v34.json"
V34 = REPO / "docs/evaluation/p3c_heldout_v34/seeds_v34.json"
LICENSE = HERE / "license_check_v35.json"
SISTER = ROOT / "SISTER_REVIEW_V35.md"
REPORT = ROOT / "seed_selfcheck_v35.json"

BUCKETS = ["result_sentences", "mechanism_or_caption", "tradeoff_or_condition",
           "scope_statements", "own_name_sentences"]
MIN = {"mechanism_or_caption": 3, "tradeoff_or_condition": 2,
       "scope_statements": 3, "own_name_sentences": 2}
DIGIT = re.compile(r"\d")
PAGE = re.compile(r"\[\[PAGE (\d+)\]\]")
ARXIV = re.compile(r"(\d{4}\.\d{4,5})")
HEADLINE = re.compile(
    r"MRR@|MOTA|HOTA|IDF1|WER|FID|Inception|mIoU|IoU|F1|pass@1|GLUE|SuperGLUE|"
    r"AP50|AP75|APkp|\bAP\b|EM\b|exact match|success rate|NDCG|HR@|accuracy|AbsRel|δ1|top-1", re.I)


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", "", (t or "").lower())


def main():
    doc = json.loads(SEEDS.read_text(encoding="utf-8"))
    seeds = doc["seeds"]
    excl = json.loads(EXCL.read_text(encoding="utf-8"))
    v34 = json.loads(V34.read_text(encoding="utf-8"))["seeds"]

    checks, failures, warnings = [], [], []

    def add(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        if not ok:
            failures.append("%s: %s" % (name, detail))

    add("seed_count_12", len(seeds) == 12, "seeds=%d" % len(seeds))
    add("anchor_count_180", doc["anchor_count"] == 180, str(doc["anchor_count"]))
    add("slug_unique", len({s["slug"] for s in seeds}) == len(seeds))
    add("title_unique", len({norm_title(s["title"]) for s in seeds}) == len(seeds))
    add("arxiv_unique", len({s["arxiv_id"] for s in seeds}) == len(seeds))

    hard_keys = {h["title_key"] for h in excl["hard"] if h.get("title_key")}
    hard_ids = {h["arxiv_id"] for h in excl["hard"] if h.get("arxiv_id")}
    adv_keys = {a["title_key"] for a in excl["advisory"] if a.get("title_key")}
    adv_ids = {a["arxiv_id"] for a in excl["advisory"] if a.get("arxiv_id")}
    v34_keys = {norm_title(s["title"]) for s in v34}
    v34_ids = {ARXIV.search(s["source_url"]).group(1) for s in v34}

    seen_tasks, domains = {}, {}
    true_ab = false_ab = 0
    headline = {}

    for s in seeds:
        slug = s["slug"]
        pdf = REPO.joinpath(*s["pdf_path"].split("/"))
        txt = REPO.joinpath(*s["text_path"].split("/"))
        add("pdf_exists:" + slug, pdf.exists(), s["pdf_path"])
        add("text_exists:" + slug, txt.exists(), s["text_path"])
        if pdf.exists():
            raw = pdf.read_bytes()
            add("pdf_sha:" + slug, hashlib.sha256(raw).hexdigest() == s["pdf_sha256"])
            add("pdf_bytes:" + slug, len(raw) == s["pdf_bytes"])
        if txt.exists():
            text = txt.read_text(encoding="utf-8")
            add("text_chars:" + slug, len(text) == s["text_chars"])
            add("text_sha:" + slug,
                hashlib.sha256(text.encode("utf-8")).hexdigest() == s["text_sha256"])
        else:
            continue

        verbatim = marker = locator = True
        bad = []
        for b in BUCKETS:
            for x in s[b]:
                if text[x["char_start"]:x["char_end"]] != x["text"]:
                    verbatim = False
                if PAGE.search(x["text"]):
                    marker = False
                page = int(x["locator"].split(".")[1])
                expected = 1
                for m in PAGE.finditer(text):
                    if m.start() <= x["char_start"]:
                        expected = int(m.group(1))
                    else:
                        break
                if expected != page:
                    locator = False
                    bad.append("%s p.%d!=p.%d" % (b, expected, page))
        add("verbatim:" + slug, verbatim)
        add("no_page_marker:" + slug, marker)
        add("locator:" + slug, locator, "; ".join(bad[:3]))

        rs = s["result_sentences"]
        add("result_count:" + slug, len(rs) >= 5, "n=%d" % len(rs))
        add("result_all_numeric:" + slug, all(DIGIT.search(x["text"]) for x in rs),
            "numeric=%d/%d" % (sum(bool(DIGIT.search(x["text"])) for x in rs), len(rs)))
        for b, m in MIN.items():
            add("bucket_min:%s/%s" % (slug, b), len(s[b]) >= m,
                "n=%d min=%d" % (len(s[b]), m))
        ab = s["method_abbrev"]
        own_bad = [x["text"][:50] for x in s["own_name_sentences"]
                   if ab and ab.lower() in x["text"].lower()]
        add("own_no_abbrev:" + slug, not own_bad, "; ".join(own_bad))
        flat = [(b, x["text"]) for b in BUCKETS for x in s[b]]
        dup = []
        for i in range(len(flat)):
            for j in range(i + 1, len(flat)):
                if flat[i][1] == flat[j][1]:
                    dup.append("%s/%s" % (flat[i][0], flat[j][0]))
        add("no_dup:" + slug, not dup, "; ".join(dup[:2]))

        head = [x["text"][:90] for x in rs if HEADLINE.search(x["text"])]
        headline[slug] = head[0] if head else ""
        add("headline_numeric:" + slug, bool(head), "none")

        tk = norm_title(s["title"])
        add("overlap_hard_title:" + slug, tk not in hard_keys, s["title"])
        add("overlap_hard_id:" + slug, s["arxiv_id"] not in hard_ids, s["arxiv_id"])
        add("overlap_v34_title:" + slug, tk not in v34_keys)
        add("overlap_v34_id:" + slug, s["arxiv_id"] not in v34_ids)
        if tk in adv_keys:
            warnings.append("advisory title match: " + slug)
        if s["arxiv_id"] in adv_ids:
            warnings.append("advisory id match: %s (%s)" % (slug, s["arxiv_id"]))

        if s["task"] in seen_tasks:
            add("task_unique:" + slug, False, s["task"])
        seen_tasks[s["task"]] = slug
        domains.setdefault(s["domain"], []).append(slug)

        if s["title_contains_abbrev"]:
            true_ab += 1
        else:
            false_ab += 1
        add("oa_url:" + slug, s["source_url"].startswith("https://arxiv.org/"))

    add("task_unique_global", len(seen_tasks) == len(seeds), "tasks=%d" % len(seen_tasks))
    add("abbrev_balance", true_ab >= 5 and false_ab >= 4,
        "true=%d false=%d" % (true_ab, false_ab))

    # license recheck artifact
    if LICENSE.exists():
        lic = json.loads(LICENSE.read_text(encoding="utf-8"))["records"]
        add("license_records_12", len(lic) == 12, str(len(lic)))
        ok = all(r.get("http_status") == 200 and r.get("license_hrefs") for r in lic)
        add("license_http_and_href", ok)
    else:
        add("license_artifact", False, "license_check_v35.json missing")

    # sister manual review artifact
    if SISTER.exists():
        passes = SISTER.read_text(encoding="utf-8").count("PASS")
        add("sister_review_12_pass", passes >= 12, "PASS lines=%d" % passes)
    else:
        add("sister_review_artifact", False, "SISTER_REVIEW_V35.md missing")

    report = {
        "schema": "p3c-v35-seed-selfcheck",
        "seeds": len(seeds),
        "anchors": doc["anchor_count"],
        "passed": not failures,
        "failures": failures,
        "warnings": warnings,
        "domains": domains,
        "headline_numeric": headline,
        "pending_packet_level": [
            "V layer >= 6 verbatim claims per paper",
            "N layer >= 5 claims per paper",
            "U-class fabricated numbers paper_count=0",
        ],
        "checks": checks,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("PASSED:", report["passed"])
    print("checks=%d failures=%d warnings=%d" % (len(checks), len(failures), len(warnings)))
    for f in failures:
        print("FAIL:", f)
    for w in warnings:
        print("WARN:", w)
    print("written:", REPORT)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
