# -*- coding: utf-8 -*-
import json, io
OUT = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\annotator_B\reason_len_check.py"
p = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_B_labels.json"
d = json.load(io.open(p, encoding="utf-8"))
for k, r in d["reasons"].items():
    if len(r) > 80:
        print(k, len(r), r)
