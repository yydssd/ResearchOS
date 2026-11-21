# -*- coding: utf-8 -*-
"""Verify downloaded materials: title match, digit-sentence density, page markers."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
mat = json.load(open(os.path.join(HERE, "materials_v34.json"), encoding="utf-8"))

def page_of(text, idx):
    marks = [m.start() for m in re.finditer(r"\[\[PAGE \d+\]\]", text)]
    n = sum(1 for m in marks if m <= idx)
    return n

for rec in mat["seeds"]:
    txt = open(os.path.join(ROOT, "text", rec["slug"] + ".txt"), encoding="utf-8").read()
    head = txt[:260]
    # digit-bearing sentences (rough split on '. ')
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", txt)
    digit = [s for s in sents if re.search(r"\d", s) and len(s) > 40]
    own = [s for s in sents if re.search(r"\b(our model|our method|our approach|ours|we propose|we present)\b", s, re.I)]
    print("=" * 100)
    print(rec["slug"], "| pages", rec["pages"], "| chars", rec["text_chars"],
          "| digit-sents", len(digit), "| own-name", len(own))
    print("HEAD:", head[:220])
    # abstract area digit sentences (first 6000 chars)
    ab = txt[:6000]
    absents = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", ab) if re.search(r"\d", s)]
    for s in absents[:4]:
        print("  ABS-D:", s[:180])
