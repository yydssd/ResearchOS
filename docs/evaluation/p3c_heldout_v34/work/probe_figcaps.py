# -*- coding: utf-8 -*-
import json, os, re

base = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v34"
d = json.load(open(os.path.join(base, "seeds_v34.json"), encoding="utf-8"))
targets = {
    "segformer-semantic-segmentation": [r"Table\s*\d+[^\n]{0,100}", r"Figure 1:[^\n]{0,100}"],
    "vits-end-to-end-tts": [r"Table 1\.[^\n]{0,100}"],
    "patchcore-industrial-anomaly": [r"Table 1\.[^\n]{0,100}"],
    "hrnet-high-resolution-pose": [r"Table\s*\d+[^\n]{0,100}"],
    "gin-powerful-gnn": [r"Table\s*\d+[^\n]{0,100}"],
    "roberta-robust-pretraining": [r"Table 2:[^\n]{0,100}"],
}
for s in d["seeds"]:
    if s["slug"] not in targets:
        continue
    t = open(os.path.join(base, "text", s["slug"] + ".txt"), encoding="utf-8").read()
    print("=" * 90)
    print(s["slug"])
    for pat in targets[s["slug"]]:
        for m in re.finditer(pat, t):
            page = 1
            for mk in re.finditer(r"\[\[PAGE (\d+)\]\]", t):
                if mk.start() <= m.start():
                    page = int(mk.group(1))
                else:
                    break
            print("  p.%d @%d-%d | %s" % (page, m.start(), m.end(), m.group(0)[:110]))
