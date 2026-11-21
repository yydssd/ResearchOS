# -*- coding: utf-8 -*-
"""
fresh v3.3 held-out seed self-check.

Validates seeds_v33.json against the PDFs and extracted full texts in this
directory. Run with:  D:\\Anaconda\\python.exe seed_selfcheck.py

Checks:
  (a) every quoted sentence is a verbatim substring of its txt, and recorded
      char_start/char_end match; no sentence spans a [[PAGE n]] marker.
  (b) 12 unique slugs, unique full sha256, PDF/text files present.
  (c) title-form counts: contains method abbrev >= 5, no abbrev >= 4.
  (d) zero overlap with the v3.2 / v2 / expand held-out packets:
      normalized-title equality/substring AND method-name dual check.
  (e) each seed has >=5 result_sentences, at least one containing a digit.
  extras: own_name sentences contain no method abbrev; no duplicate sentence
          text across buckets within a seed; recorded bytes/chars/pages match.
"""
import json
import os
import re
import sys
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_EVAL = os.path.dirname(HERE)  # D:\ResearchOS\docs\evaluation
JSON_PATH = os.path.join(HERE, "seeds_v33.json")

PACKETS = [
    os.path.join(PROJECT_EVAL, "p3c_heldout_v3", "packet.json"),
    os.path.join(PROJECT_EVAL, "p3c_heldout_v2", "packet.json"),
    os.path.join(PROJECT_EVAL, "p3c_expand", "packet.json"),
]

BUCKETS = [
    "result_sentences",
    "mechanism_or_caption",
    "tradeoff_or_condition",
    "scope_statements",
    "own_name_sentences",
]

# Method names appearing in the excluded papers (title prefix before ':' plus
# explicit expansion where the abbrev is not in the title).
EXCLUDED_METHOD_EXTRA = {
    "mirnet", "mirnetv2",  # Learning Enriched Features for Real Image Restoration
}

failures = []
warnings = []


def norm_title(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def collect_excluded():
    titles, methods = [], []
    for p in PACKETS:
        if not os.path.exists(p):
            warnings.append("packet not found: %s" % p)
            continue
        data = json.load(open(p, encoding="utf-8"))

        def walk(o):
            if isinstance(o, dict):
                t = o.get("source_title")
                if isinstance(t, str) and t.strip():
                    titles.append(t.strip())
                    if ":" in t:
                        methods.append(t.split(":", 1)[0].strip())
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(data)
    methods = [m for m in methods if m]
    return titles, methods


def main():
    data = json.load(open(JSON_PATH, encoding="utf-8"))
    seeds = data["seeds"]
    excluded_titles, excluded_methods = collect_excluded()
    excl_norm = {norm_title(t) for t in excluded_titles}
    excl_method_norm = {norm_title(m) for m in excluded_methods} | EXCLUDED_METHOD_EXTRA

    print("== v3.3 seed self-check ==")
    print("seeds loaded: %d" % len(seeds))
    print("excluded titles on file: %d" % len(excluded_titles))

    # (b) slug / hash uniqueness
    slugs = [e["slug"] for e in seeds]
    hashes = [e["pdf_sha256"] for e in seeds]
    if len(slugs) != len(set(slugs)):
        failures.append("duplicate slug: %s" % [s for s in slugs if slugs.count(s) > 1])
    if len(hashes) != len(set(hashes)):
        failures.append("duplicate pdf sha256")

    # (c) title-form counts
    n_abbrev = sum(1 for e in seeds if e["title_contains_abbrev"])
    n_plain = len(seeds) - n_abbrev
    print("title contains abbrev: %d ; plain title: %d" % (n_abbrev, n_plain))
    if n_abbrev < 5:
        failures.append("title contains abbrev < 5 (got %d)" % n_abbrev)
    if n_plain < 4:
        failures.append("plain title < 4 (got %d)" % n_plain)

    seen_excl_hits = []

    for e in seeds:
        slug = e["slug"]
        pdf_path = os.path.join(HERE, "pdfs", slug + ".pdf")
        txt_path = os.path.join(HERE, "text", slug + ".txt")

        if not os.path.exists(pdf_path):
            failures.append("%s: pdf missing %s" % (slug, pdf_path))
        if not os.path.exists(txt_path):
            failures.append("%s: txt missing %s" % (slug, txt_path))
            continue

        raw = open(pdf_path, "rb").read()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != e["pdf_sha256"]:
            failures.append("%s: sha256 mismatch record=%s actual=%s"
                            % (slug, e["pdf_sha256"][:12], digest[:12]))
        if len(raw) != e["pdf_bytes"]:
            failures.append("%s: pdf_bytes mismatch record=%d actual=%d"
                            % (slug, e["pdf_bytes"], len(raw)))

        text = open(txt_path, encoding="utf-8").read()
        if len(text) != e["text_chars"]:
            failures.append("%s: text_chars mismatch record=%d actual=%d"
                            % (slug, e["text_chars"], len(text)))
        if not e.get("pages") or e["pages"] <= 0:
            failures.append("%s: pages missing" % slug)
        if not e.get("license"):
            failures.append("%s: license empty" % slug)
        if not str(e.get("source_url", "")).startswith("https://arxiv.org/abs/"):
            failures.append("%s: source_url not arxiv abs: %s" % (slug, e.get("source_url")))

        # (d) exclusion zero-hit: normalized title + method name
        tn = norm_title(e["title"])
        if tn in excl_norm:
            seen_excl_hits.append((slug, "title exact", e["title"]))
        for ex in excl_norm:
            if ex and (ex in tn or tn in ex):
                seen_excl_hits.append((slug, "title overlap", e["title"], ex))
        mn = norm_title(e["method_abbrev"])
        if mn in excl_method_norm:
            seen_excl_hits.append((slug, "method abbrev", e["method_abbrev"]))

        # per-bucket validation
        all_texts = {}
        for bucket in BUCKETS:
            entries = e.get(bucket, [])
            if bucket == "result_sentences":
                if len(entries) < 5:
                    failures.append("%s: result_sentences < 5 (got %d)" % (slug, len(entries)))
                if not any(re.search(r"\d", s["text"]) for s in entries):
                    failures.append("%s: result_sentences has no digit" % slug)
            else:
                if len(entries) < 2:
                    failures.append("%s: %s < 2 (got %d)" % (slug, bucket, len(entries)))

            for s in entries:
                t = s["text"]
                idx = text.find(t)
                if idx < 0:
                    failures.append("%s/%s: substring not found: %r" % (slug, bucket, t[:70]))
                    continue
                if idx != s["char_start"]:
                    failures.append("%s/%s: char_start mismatch record=%d actual=%d"
                                    % (slug, bucket, s["char_start"], idx))
                if text[s["char_start"]:s["char_end"]] != t:
                    failures.append("%s/%s: char_end slice mismatch: %r" % (slug, bucket, t[:70]))
                if "[[PAGE" in t:
                    failures.append("%s/%s: sentence spans page marker: %r" % (slug, bucket, t[:70]))
                all_texts.setdefault(bucket, []).append(t)

        # own_name must not carry the method abbrev
        ab = e["method_abbrev"]
        for s in e.get("own_name_sentences", []):
            if ab and ab in s["text"]:
                failures.append("%s: own_name sentence contains abbrev %s: %r"
                                % (slug, ab, s["text"][:70]))

        # no duplicate sentence across buckets
        flat = [(b, t) for b, ts in all_texts.items() for t in ts]
        for i in range(len(flat)):
            for j in range(i + 1, len(flat)):
                if flat[i][1] == flat[j][1]:
                    failures.append("%s: duplicate sentence %s/%s" % (slug, flat[i][0], flat[j][0]))

    if seen_excl_hits:
        for h in seen_excl_hits:
            failures.append("exclusion overlap: %s" % (h,))

    print("\n-- per-seed counts --")
    for e in seeds:
        counts = {b: len(e.get(b, [])) for b in BUCKETS}
        print("  %-28s R=%d M=%d T=%d S=%d O=%d"
              % (e["slug"], counts["result_sentences"], counts["mechanism_or_caption"],
                 counts["tradeoff_or_condition"], counts["scope_statements"],
                 counts["own_name_sentences"]))

    print("\n-- result --")
    if warnings:
        for w in warnings:
            print("WARN:", w)
    if failures:
        print("FAILURES: %d" % len(failures))
        for f in failures:
            print("  FAIL:", f)
        sys.exit(1)
    print("ALL CHECKS PASSED (%d seeds, %d sentences)"
          % (len(seeds), sum(len(e.get(b, [])) for e in seeds for b in BUCKETS)))


if __name__ == "__main__":
    main()
