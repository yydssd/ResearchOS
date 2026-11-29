# -*- coding: utf-8 -*-
"""Probe candidate arXiv ids: title / year / comment(venue) / authors."""
import urllib.request, re, sys, time
import xml.etree.ElementTree as ET

CANDIDATES = {
    "2005.12872": "DETR",
    "2105.15203": "SegFormer",
    "2106.06103": "VITS",
    "2303.04137": "DiffusionPolicy",
    "2002.02126": "LightGCN",
    "2106.08265": "PatchCore",
    "1902.09212": "HRNet",
    "1905.11946": "EfficientNet",
    "1810.00826": "GIN",
    "2203.15556": "Chinchilla",
    "1812.03982": "SlowFast",
    "1907.11692": "RoBERTa",
    "1902.10193": "RotatE-backup",
    "1801.04381": "MobileNetV2-backup",
    "2201.03545": "ConvNeXt-backup",
    "1801.07698": "ArcFace-backup",
    "2103.13413": "DPT-backup",
    "1912.10211": "PANNs-backup",
    "1602.05629": "FedAvg-backup",
    "1711.05225": "CheXNet-backup",
}

ids = ",".join(CANDIDATES.keys())
url = "http://export.arxiv.org/api/query?id_list=%s&max_results=30" % ids
req = urllib.request.Request(url, headers={"User-Agent": "researchos-seed-probe/1.0"})
data = urllib.request.urlopen(req, timeout=60).read()
ns = {"a": "http://www.w3.org/2005/Atom"}
root = ET.fromstring(data)
for e in root.findall("a:entry", ns):
    aid = e.find("a:id", ns).text.strip().rsplit("/abs/", 1)[-1]
    title = re.sub(r"\s+", " ", e.find("a:title", ns).text).strip()
    year = e.find("a:published", ns).text[:4]
    comment = e.find("a:comment", ns)
    comment = re.sub(r"\s+", " ", comment.text).strip() if comment is not None and comment.text else ""
    authors = [a.find("a:name", ns).text for a in e.findall("a:author", ns)]
    print("ID:", aid)
    print("  abbrev:", CANDIDATES.get(aid, "?"))
    print("  title:", title)
    print("  year:", year, "| comment:", comment[:120])
    print("  authors:", ", ".join(authors[:4]))
    print()
