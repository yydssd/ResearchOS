# -*- coding: utf-8 -*-
"""Dump candidate sentences with char offsets / page markers for manual curation."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
mat = json.load(open(os.path.join(HERE, "materials_v34.json"), encoding="utf-8"))

DIGIT_KW = re.compile(r"(\d+\.?\d*\s*(%|x|×|points?|mAP|AUROC|AP|F1|IoU|mIoU|BLEU|MOS|NDCG|Recall|Accuracy|accuracy|top-1|top-5|success rate|parameters?|FLOPs?|hours?|billion|million|GB|MB|fps|FPS)|outperform|achiev|improv|better than|state-of-the-art|SOTA|relative improvement)")
OWN_RE = re.compile(r"\b(our model|our method|our approach|our framework|ours|we propose|we present|we introduce|we design|the proposed method|the proposed model)\b", re.I)
MECH_RE = re.compile(r"(consist of|comprise|module|encoder|decoder|branch|block|mechanism|consists|we propose|our (model|method|framework|approach) (is|uses|employs|adopts|consists))", re.I)
TRADE_RE = re.compile(r"(cost|trade-?off|at the expense|however|limitation|only when|requires|while|but|despite|compromise|memory|latency|inference speed|computational (cost|complexity|budget)|under the setting|when trained|for fair comparison)", re.I)

def split_sents(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“])", text)
    out = []
    pos = 0
    for p in parts:
        idx = text.find(p, pos)
        if idx < 0:
            idx = pos
        out.append((idx, idx + len(p), p))
        pos = idx + len(p)
    return out

def page_of(text, idx):
    marks = list(re.finditer(r"\[\[PAGE (\d+)\]\]", text))
    n = 1
    for m in marks:
        if m.start() <= idx:
            n = int(m.group(1))
        else:
            break
    return n

for rec in mat["seeds"]:
    slug = rec["slug"]
    text = open(os.path.join(ROOT, "text", slug + ".txt"), encoding="utf-8").read()
    sents = split_sents(text)
    print("#" * 110)
    print("SLUG:", slug, "|", rec["title"])
    print("=" * 110)
    print("--- RESULT (digit/keyword, len>45) ---")
    for i, (a, b, s) in enumerate(sents):
        if len(s) > 45 and DIGIT_KW.search(s):
            print("[p%d @%d-%d] %s" % (page_of(text, a), a, b, s[:300]))
    print("--- OWN-NAME ---")
    for a, b, s in sents:
        if OWN_RE.search(s) and len(s) > 35:
            print("[p%d @%d-%d] %s" % (page_of(text, a), a, b, s[:260]))
    print("--- TRADEOFF/CONDITION ---")
    for a, b, s in sents:
        if TRADE_RE.search(s) and len(s) > 45 and not DIGIT_KW.search(s):
            print("[p%d @%d-%d] %s" % (page_of(text, a), a, b, s[:260]))
