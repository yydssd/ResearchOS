# -*- coding: utf-8 -*-
import re, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
p = os.path.join(ROOT, "text", "segformer-semantic-segmentation.txt")
t = open(p, encoding="utf-8").read()
sents = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“])", t)
for s in sents:
    if len(s) > 40 and (re.search(r"mIoU|FPS|parameters|FLOPS", s) or "decoder" in s.lower() or "encoder" in s.lower()):
        print("-", s[:240])
