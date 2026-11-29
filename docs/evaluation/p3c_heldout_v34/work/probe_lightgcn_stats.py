# -*- coding: utf-8 -*-
import re, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
t = open(os.path.join(ROOT, "text", "lightgcn-graph-rec.txt"), encoding="utf-8").read()
for kw in ["Gowalla", "users", "Yelp2018", "Amazon-Book", "interactions"]:
    for m in re.finditer(kw, t):
        i = m.start()
        seg = t[max(0, i-120):i+180]
        if re.search(r"\d", seg):
            print("@%d" % i, "|", seg.replace("\n", " ")[:280])
            break
