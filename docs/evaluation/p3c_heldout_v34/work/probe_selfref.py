# -*- coding: utf-8 -*-
import os, re, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
mat = json.load(open(os.path.join(HERE, "materials_v34.json"), encoding="utf-8"))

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

SELF = re.compile(r"\b(we|our|proposed|ours)\b", re.I)
for slug in ["lightgcn-graph-rec", "patchcore-industrial-anomaly"]:
    text = open(os.path.join(ROOT, "text", slug + ".txt"), encoding="utf-8").read()
    print("#" * 100); print(slug)
    for a, b, s in split_sents(text):
        if SELF.search(s) and len(s) > 40:
            print("[p%d @%d] %s" % (page_of(text, a), a, s[:230]))
