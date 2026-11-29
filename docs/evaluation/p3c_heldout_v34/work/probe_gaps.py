# -*- coding: utf-8 -*-
"""Targeted gap probe: own-name sentences without abbrev, digit result sentences."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
mat = json.load(open(os.path.join(HERE, "materials_v34.json"), encoding="utf-8"))

OWN = re.compile(r"\b(our model|our method|our approach|our framework|ours|we propose|we present|we introduce|we design|the proposed method|the proposed model|our results)\b", re.I)

def split_sents(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“])", text)
    out, pos = [], 0
    for p in parts:
        idx = text.find(p, pos)
        if idx < 0: idx = pos
        out.append((idx, idx + len(p), p)); pos = idx + len(p)
    return out

def page_of(text, idx):
    marks = list(re.finditer(r"\[\[PAGE (\d+)\]\]", text)); n = 1
    for m in marks:
        if m.start() <= idx: n = int(m.group(1))
        else: break
    return n

for rec in mat["seeds"]:
    slug, abbr = rec["slug"], rec["method_abbrev"]
    text = open(os.path.join(ROOT, "text", slug + ".txt"), encoding="utf-8").read()
    sents = split_sents(text)
    print("#" * 100)
    print(slug, "| abbrev:", abbr)
    print("--- OWN-NAME WITHOUT ABBREV ---")
    for a, b, s in sents:
        if OWN.search(s) and abbr.lower() not in s.lower() and len(s) > 30:
            print("[p%d @%d] %s" % (page_of(text, a), a, s[:240]))
