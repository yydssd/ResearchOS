# -*- coding: utf-8 -*-
import re, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
mat = json.load(open(os.path.join(HERE, "materials_v34.json"), encoding="utf-8"))

def sents(t):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“])", t)
    out, pos = [], 0
    for p in parts:
        i = t.find(p, pos)
        if i < 0: i = pos
        out.append((i, i + len(p), p)); pos = i + len(p)
    return out

def show(slug, kws):
    t = open(os.path.join(ROOT, "text", slug + ".txt"), encoding="utf-8").read()
    print("=" * 90); print(slug)
    for a, b, s in sents(t):
        if any(k in s for k in kws) and "[[PAGE" not in s:
            print("@%d" % a, "|", s[:230])

show("detr-end-to-end-detection", ["however", "but", "requires", "limitation", "tradeoff", "slow", "small object", "long training", "extra-long"])
show("efficientnet-model-scaling", ["Intuitively", "compound coefficient", "α"])
show("roberta-robust-pretraining", ["further improvements", "ob- serve further", "across all downstream"])
show("chinchilla-compute-optimal-llm", ["LAMBADA", "77.4"])
