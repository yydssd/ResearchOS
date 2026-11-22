# -*- coding: utf-8 -*-
"""Resolve curated anchors into seeds_v35.json.

For every paper: load text, split into sentences with offsets, resolve each
pick to the sentence containing the anchor (verbatim substring, unique),
enforce bucket minimums / numeric result / own-name rules / no page marker /
no cross-bucket reuse, then write seeds_v35.json.

Run:  D:\\Anaconda\\python.exe build_seeds_v35.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from picks_v35 import PICKS, BUCKETS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
TXT = ROOT / "text"
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“‘(\[])")


def norm_for_match(s):
    """Absorb PDF line-break artifacts: 'ob- tains' -> 'obtains', any spaces."""
    s = re.sub(r"-\s+", "", s)
    s = re.sub(r"\s+", "", s)
    return s.lower()
PAGE_MARK = re.compile(r"\[\[PAGE (\d+)\]\]")
DIGIT = re.compile(r"\d")


def split_sents(text):
    out, pos = [], 0
    for p in SENT_SPLIT.split(text):
        i = text.find(p, pos)
        if i < 0:
            i = pos
        out.append((i, i + len(p), p))
        pos = i + len(p)
    return out


def page_of(text, idx):
    page = 1
    for m in PAGE_MARK.finditer(text):
        if m.start() <= idx:
            page = int(m.group(1))
        else:
            break
    return page


def main():
    mats = json.loads((WORK / "materials_v35.json").read_text(encoding="utf-8"))["seeds"]
    by_slug = {m["slug"]: m for m in mats}
    errors, warnings = [], []
    seeds = []

    for slug, picks in PICKS.items():
        rec = by_slug[slug]
        text = (TXT / (slug + ".txt")).read_text(encoding="utf-8")
        sents = split_sents(text)
        spans = {}
        seed = {k: rec[k] for k in (
            "slug", "title", "method_abbrev", "title_contains_abbrev", "domain",
            "task", "venue", "year", "arxiv_id", "source_url", "pdf_path",
            "pdf_sha256", "pdf_bytes", "pages", "text_path", "text_chars", "text_sha256")}

        for bucket in BUCKETS:
            items = []
            for anchor in picks[bucket]:
                na = norm_for_match(anchor)
                hits = [s for s in sents if na in norm_for_match(s[2])]
                if not hits:
                    errors.append("%s/%s: anchor not found: %r" % (slug, bucket, anchor[:80]))
                    continue
                uniq = []
                for s in hits:
                    if s not in uniq:
                        uniq.append(s)
                if len(uniq) > 1:
                    errors.append("%s/%s: anchor ambiguous (%d sentences): %r"
                                  % (slug, bucket, len(uniq), anchor[:80]))
                    continue
                a, b, t = uniq[0]
                if "[[PAGE" in t:
                    errors.append("%s/%s: resolved sentence crosses page marker: %r"
                                  % (slug, bucket, t[:80]))
                    continue
                if (a, b) in spans:
                    errors.append("%s/%s: sentence already used in %s: %r"
                                  % (slug, bucket, spans[(a, b)], t[:80]))
                    continue
                spans[(a, b)] = bucket
                items.append({
                    "mode": "sentence",
                    "anchor": anchor,
                    "text": t,
                    "char_start": a,
                    "char_end": b,
                    "locator": "p.%d" % page_of(text, a),
                    "has_number": bool(DIGIT.search(t)),
                    "length": len(t),
                })
            seed[bucket] = items

        # rules
        rs = seed["result_sentences"]
        if len(rs) < 5:
            errors.append("%s: result_sentences=%d < 5" % (slug, len(rs)))
        nonnum = [x["text"][:60] for x in rs if not x["has_number"]]
        if nonnum:
            errors.append("%s: result anchors without number: %s" % (slug, nonnum))
        for bucket, minimum in (("mechanism_or_caption", 3), ("tradeoff_or_condition", 2),
                                ("scope_statements", 3), ("own_name_sentences", 2)):
            if len(seed[bucket]) < minimum:
                errors.append("%s: %s=%d < %d" % (slug, bucket, len(seed[bucket]), minimum))
        ab = rec["method_abbrev"]
        for x in seed["own_name_sentences"]:
            if ab and ab.lower() in x["text"].lower():
                errors.append("%s: own_name contains abbrev %r: %s" % (slug, ab, x["text"][:60]))
        if len(seed["result_sentences"]) and sum(x["has_number"] for x in seed["result_sentences"]) < 5:
            warnings.append("%s: numeric result anchors < 5" % slug)

        seeds.append(seed)

    doc = {
        "schema": "p3c-v35-seeds",
        "seed_count": len(seeds),
        "anchor_count": sum(len(s[b]) for s in seeds for b in BUCKETS),
        "bucket_totals": {b: sum(len(s[b]) for s in seeds) for b in BUCKETS},
        "generator": "work/build_seeds_v35.py",
        "picks_sha256": hashlib.sha256(
            (WORK / "picks_v35.py").read_bytes()).hexdigest(),
        "errors": errors,
        "warnings": warnings,
        "seeds": seeds,
    }
    out = ROOT / "seeds_v35.json"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("seeds=%d anchors=%d" % (len(seeds), doc["anchor_count"]))
    print("bucket totals:", doc["bucket_totals"])
    print("written:", out)
    for w in warnings:
        print("WARN:", w)
    for e in errors:
        print("ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
