# -*- coding: utf-8 -*-
"""Dump ranked anchor candidates per paper / bucket for manual curation.

Reads work/materials_v35.json + text/<slug>.txt, splits sentences with offsets,
filters cross-page / reference / table noise, and writes one file per paper under
work/candidates_v35/<slug>.txt with top-N candidates per bucket.

Zero model API. This is a curation aid; final anchors are chosen by hand.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # p3c_heldout_v35
WORK = ROOT / "work"
TXT = ROOT / "text"
OUT = WORK / "candidates_v35"
OUT.mkdir(exist_ok=True)

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“(\[])")

METRIC = re.compile(
    r"\b(AP|AP50|mAP|mIoU|IoU|F1|EM|BLEU|WER|CER|SDR|SI-SDR|PSNR|SSIM|LPIPS|FID|"
    r"MOS|CMOS|accuracy|accuracies|perplexity|recall|precision|top-1|top-5|"
    r"points|dB|ms|FPS|speedup|speed-up|hours|GPU-days|parameters|FLOPs)\b", re.I)
NUM = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])")
RESULT_VERB = re.compile(
    r"\b(achiev|improv|outperform|reach|reduce|surpass|gain|exceed|boost|"
    r"decreas|increas|higher|lower|better|worse|state-of-the-art|SOTA)\w*", re.I)
MECH = re.compile(
    r"\b(we propose|we introduce|we present|consists? of|comprises?|"
    r"architecture|module|framework|pipeline|design(ed)?|formulat|objective|"
    r"algorithm|network|encoder|decoder|attention|training procedure)\b", re.I)
TRADE = re.compile(
    r"\b(however|although|limitation|drawback|downside|trade-?off|cost|costly|"
    r"expensive|memory|latency|slower|overhead|requires?|sensitive|"
    r"fail(s|ure)?|degrad|compromise)\b", re.I)
SCOPE = re.compile(
    r"\b(all|every|across|range|various|multiple|generaliz|transfer|"
    r"benchmark|datasets?|settings?|domains?|evaluate|evaluation|experiments?)\b", re.I)
OWN = re.compile(
    r"\b(our|the proposed)\s+(method|model|approach|framework|network|system|algorithm|design|architecture)\b", re.I)
CITE = re.compile(r"\[\d+(?:[,;]\s*\d+)*\]|et al\.|arXiv:|doi\.org|https?://|\bFig\.|\bFigure\b|\bTable\b")


def split_sents(text: str):
    parts = SENT_SPLIT.split(text)
    out, pos = [], 0
    for p in parts:
        idx = text.find(p, pos)
        if idx < 0:
            idx = pos
        out.append((idx, idx + len(p), p))
        pos = idx + len(p)
    return out


def page_of(text: str, idx: int) -> int:
    n = 1
    for m in re.finditer(r"\[\[PAGE (\d+)\]\]", text):
        if m.start() <= idx:
            n = int(m.group(1))
        else:
            break
    return n


def clean_score(s: str) -> float:
    score = 0.0
    n = len(s)
    if 90 <= n <= 300:
        score += 2.0
    elif 60 <= n < 90 or 300 < n <= 380:
        score += 1.0
    else:
        score -= 2.0
    if "[[PAGE" in s:
        score -= 10.0
    if CITE.search(s):
        score -= 3.0
    if s.count("[") + s.count("]") >= 2:
        score -= 1.5
    if re.match(r"^[\W\d]+$", s):
        score -= 5.0
    if NUM.search(s):
        score += 1.0
    return score


def bucket_scores(s: str, abbrev: str):
    out = {}
    digits = bool(NUM.search(s))
    out["result_sentences"] = (3.0 if digits and METRIC.search(s) else 0.0) + \
                              (2.0 if digits and RESULT_VERB.search(s) else 0.0)
    out["mechanism_or_caption"] = 2.0 * bool(MECH.search(s)) + (1.0 if not digits else 0.0)
    out["tradeoff_or_condition"] = 2.5 * bool(TRADE.search(s))
    out["scope_statements"] = 2.0 * bool(SCOPE.search(s))
    has_ab = bool(abbrev) and abbrev.lower() in s.lower()
    out["own_name_sentences"] = (2.5 * bool(OWN.search(s)) - (3.0 if has_ab else 0.0))
    return out


def main():
    mats = json.loads((WORK / "materials_v35.json").read_text(encoding="utf-8"))["seeds"]
    for rec in mats:
        slug, abbrev = rec["slug"], rec["method_abbrev"]
        text = (TXT / (slug + ".txt")).read_text(encoding="utf-8")
        sents = split_sents(text)
        buckets = {k: [] for k in (
            "result_sentences", "mechanism_or_caption", "tradeoff_or_condition",
            "scope_statements", "own_name_sentences")}
        for a, b, s in sents:
            if "[[PAGE" in s or len(s) < 45 or len(s) > 450:
                continue
            if re.match(r"^(References|REFERENCES|Bibliography)\b", s):
                continue
            base = clean_score(s)
            for name, add in bucket_scores(s, abbrev).items():
                if add <= 0:
                    continue
                buckets[name].append((base + add, a, b, s))

        lines = ["# %s | %s | %d chars | %d pages" % (slug, rec["title"], len(text), rec["pages"]),
                 "# abbrev=%r  choose 5 result / 3 mechanism / 2 tradeoff / 3 scope / 2 own-name" % abbrev,
                 ""]
        for name, items in buckets.items():
            items.sort(key=lambda x: -x[0])
            lines.append("## %s (top 30)" % name)
            for i, (sc, a, b, s) in enumerate(items[:30], 1):
                lines.append("[%2d] p.%-3d %6d-%6d score=%4.1f | %s" % (i, page_of(text, a), a, b, sc, s))
            lines.append("")
        (OUT / (slug + ".txt")).write_text("\n".join(lines), encoding="utf-8")
        print("%-20s sentences=%5d  result=%3d mech=%3d trade=%3d scope=%3d own=%3d"
              % (slug, len(sents), len(buckets["result_sentences"]),
                 len(buckets["mechanism_or_caption"]), len(buckets["tradeoff_or_condition"]),
                 len(buckets["scope_statements"]), len(buckets["own_name_sentences"])))
    print("written to", OUT)


if __name__ == "__main__":
    main()
