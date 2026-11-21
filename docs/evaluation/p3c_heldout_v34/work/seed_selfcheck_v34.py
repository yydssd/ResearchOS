# -*- coding: utf-8 -*-
"""
v3.4 seed self-check.

Checks:
  1. 12 seeds present; slug / title / source_url unique.
  2. PDF + text files exist; pdf_sha256 / pdf_bytes / text_sha256 / text_chars match disk.
  3. Every evidence sentence is a verbatim substring of its text, offsets align,
     no [[PAGE n]] marker inside the sentence, locator page consistent.
  4. Bucket counts: result >=5 (>=1 digit, >=2 numeric result sentences),
     mechanism / tradeoff / scope / own_name >=2; own_name must not contain abbrev;
     no duplicate sentence across buckets within a seed.
  5. Zero overlap vs the 22 hard-excluded papers (normalized title key + arXiv id);
     advisory historical ids produce warnings only.
  6. Tasks are pairwise unique; domains reported (repeated CV domains allowed when
     tasks differ).
  7. title_contains_abbrev balance: >=5 true and >=4 false.
  8. source_url points to a public arXiv OA record.

Output: seed_selfcheck_v34.json next to seeds_v34.json.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(ROOT)))
SEEDS_PATH = os.path.join(ROOT, "seeds_v34.json")
EXCL_PATH = os.path.join(HERE, "exclusion_pool_v34.json")
REPORT_PATH = os.path.join(ROOT, "seed_selfcheck_v34.json")

BUCKETS = ["result_sentences", "mechanism_or_caption", "tradeoff_or_condition",
           "scope_statements", "own_name_sentences"]
DIGIT = re.compile(r"\d")
PAGE_MARK = re.compile(r"\[\[PAGE (\d+)\]\]")
ARXIV_ID = re.compile(r"(\d{4}\.\d{4,5})")


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", "", (t or "").lower())


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def main():
    seeds_doc = json.load(open(SEEDS_PATH, encoding="utf-8"))
    excl = json.load(open(EXCL_PATH, encoding="utf-8"))
    seeds = seeds_doc["seeds"]

    checks = []
    failures = []
    warnings = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        if not ok:
            failures.append("%s: %s" % (name, detail))

    # 1. count + uniqueness
    add("seed_count_12", len(seeds) == 12, "seeds=%d" % len(seeds))
    slugs = [s["slug"] for s in seeds]
    titles = [s["title"] for s in seeds]
    urls = [s["source_url"] for s in seeds]
    add("slug_unique", len(set(slugs)) == len(slugs), str(slugs))
    add("title_unique", len(set(norm_title(t) for t in titles)) == len(titles))
    add("url_unique", len(set(urls)) == len(urls))

    # exclusion keys
    hard_keys = {h["title_key"] for h in excl["hard"] if h["title_key"]}
    hard_ids = {h["arxiv_id"] for h in excl["hard"] if h["arxiv_id"]}
    adv_ids = {a["arxiv_id"] for a in excl["advisory"] if a["arxiv_id"]}
    adv_keys = {a["title_key"] for a in excl["advisory"] if a["title_key"]}

    seen_tasks = {}
    seen_domains = {}
    true_abbrev = false_abbrev = 0

    for s in seeds:
        slug = s["slug"]
        pdf_path = os.path.join(REPO, *s["pdf_path"].split("/"))
        txt_path = os.path.join(REPO, *s["text_path"].split("/"))

        # 2. files + fingerprints
        if not os.path.exists(pdf_path):
            add("pdf_exists:" + slug, False, s["pdf_path"])
            continue
        raw = open(pdf_path, "rb").read()
        add("pdf_sha256:" + slug, sha256_bytes(raw) == s["pdf_sha256"],
            "bytes=%d expected=%d" % (len(raw), s["pdf_bytes"]))
        add("pdf_bytes:" + slug, len(raw) == s["pdf_bytes"])
        if not os.path.exists(txt_path):
            add("text_exists:" + slug, False, s["text_path"])
            continue
        text = open(txt_path, encoding="utf-8").read()
        add("text_chars:" + slug, len(text) == s["text_chars"],
            "chars=%d expected=%d" % (len(text), s["text_chars"]))
        add("text_sha256:" + slug,
            hashlib.sha256(text.encode("utf-8")).hexdigest() == s["text_sha256"])

        # 3. evidence sentences
        verbatim_ok = True
        marker_ok = True
        locator_ok = True
        locator_bad = []
        for bucket in BUCKETS:
            for item in s[bucket]:
                a, b, t = item["char_start"], item["char_end"], item["text"]
                if text[a:b] != t:
                    verbatim_ok = False
                if PAGE_MARK.search(t):
                    marker_ok = False
                m = re.match(r"p\.(\d+)$", item["locator"])
                if not m:
                    locator_ok = False
                    locator_bad.append(item["locator"])
                    continue
                page = int(m.group(1))
                expected = 1
                for mk in PAGE_MARK.finditer(text):
                    if mk.start() <= a:
                        expected = int(mk.group(1))
                    else:
                        break
                if expected != page:
                    locator_ok = False
                    locator_bad.append("%s p.%d!=p.%d" % (bucket, expected, page))
        add("verbatim:" + slug, verbatim_ok)
        add("no_page_marker:" + slug, marker_ok)
        add("locator:" + slug, locator_ok, "; ".join(locator_bad[:3]))

        # 4. bucket counts / rules
        rs = s["result_sentences"]
        add("result_count:" + slug, len(rs) >= 5, "n=%d" % len(rs))
        digit_rs = [x for x in rs if DIGIT.search(x["text"])]
        add("result_has_digit:" + slug, len(digit_rs) >= 1)
        add("result_two_numeric:" + slug, len(digit_rs) >= 2, "numeric=%d" % len(digit_rs))
        for bucket in BUCKETS[1:]:
            add("bucket_count:%s/%s" % (slug, bucket), len(s[bucket]) >= 2,
                "n=%d" % len(s[bucket]))
        ab = s["method_abbrev"]
        own_bad = [x["text"][:60] for x in s["own_name_sentences"] if ab and ab in x["text"]]
        add("own_name_no_abbrev:" + slug, len(own_bad) == 0, "; ".join(own_bad[:2]))
        # cross-bucket duplicates
        flat = [(b, x["text"]) for b in BUCKETS for x in s[b]]
        dup_pairs = []
        for i in range(len(flat)):
            for j in range(i + 1, len(flat)):
                if flat[i][1] == flat[j][1]:
                    dup_pairs.append("%s/%s" % (flat[i][0], flat[j][0]))
        add("no_dup:" + slug, len(dup_pairs) == 0, "; ".join(dup_pairs[:2]))

        # 5. overlap
        tk = norm_title(s["title"])
        aid = ARXIV_ID.search(s["source_url"] or "")
        aid = aid.group(1) if aid else ""
        add("overlap_title:" + slug, tk not in hard_keys, s["title"])
        add("overlap_id:" + slug, not (aid and aid in hard_ids), aid)
        if tk in adv_keys:
            warnings.append("advisory title match: %s" % slug)
        if aid and aid in adv_ids:
            warnings.append("advisory id match: %s (%s)" % (slug, aid))

        # 6. task / domain dedup
        if s["task"] in seen_tasks:
            add("task_unique:" + slug, False, s["task"])
        seen_tasks[s["task"]] = slug
        seen_domains.setdefault(s["domain"], []).append(slug)

        # 7. abbrev balance
        if s["title_contains_abbrev"]:
            true_abbrev += 1
        else:
            false_abbrev += 1

        # 8. OA url
        add("oa_url:" + slug, s["source_url"].startswith("https://arxiv.org/"), s["source_url"])

    add("task_unique_global", len(seen_tasks) == len(seeds),
        "tasks=%d" % len(seen_tasks))
    add("abbrev_balance", true_abbrev >= 5 and false_abbrev >= 4,
        "title_contains=true:%d false:%d" % (true_abbrev, false_abbrev))

    report = {
        "schema": "p3c-v34-selfcheck",
        "seeds": len(seeds),
        "hard_excluded": len(excl["hard"]),
        "passed": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
        "domains": {k: v for k, v in seen_domains.items()},
        "checks": checks,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    print("PASSED:", report["passed"])
    print("checks:", len(checks), "| failures:", len(failures), "| warnings:", len(warnings))
    for w in warnings:
        print("  WARN:", w)
    for f in failures:
        print("  FAIL:", f)
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
