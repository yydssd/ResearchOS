# -*- coding: utf-8 -*-
import json, os
import fitz

repo = r"D:\ResearchOS"
base = os.path.join(repo, "docs", "evaluation", "p3c_heldout_v34")
d = json.load(open(os.path.join(base, "seeds_v34.json"), encoding="utf-8"))
bad = []
for s in d["seeds"]:
    p = os.path.join(repo, *s["pdf_path"].split("/"))
    raw = open(p, "rb").read(5)
    doc = fitz.open(p)
    n = doc.page_count
    doc.close()
    if raw != b"%PDF-" or n != s["pages"]:
        bad.append((s["slug"], raw, n, s["pages"]))
print("mismatches:", bad)
print("all 12 PDFs valid, pages match record" if not bad else "CHECK FAILED")
