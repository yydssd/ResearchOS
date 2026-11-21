# -*- coding: utf-8 -*-
"""
v3.4 seed material pipeline: download OA PDFs from arXiv, extract full text
with PyMuPDF, normalize ligatures / whitespace, insert [[PAGE n]] markers,
record sha256 / bytes / pages / chars into work/materials_v34.json.

Reproduce:  D:\\Anaconda\\python.exe download_extract_v34.py
"""
import hashlib
import json
import os
import re
import time
import urllib.request

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # p3c_heldout_v34
PDF_DIR = os.path.join(ROOT, "pdfs")
TXT_DIR = os.path.join(ROOT, "text")
os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(TXT_DIR, exist_ok=True)

# slug -> metadata (title / abbrev / domain / task / venue / year verified via arXiv API)
SEEDS_META = [
    {
        "arxiv_id": "2005.12872",
        "title": "End-to-End Object Detection with Transformers",
        "method_abbrev": "DETR",
        "title_contains_abbrev": False,
        "domain": "computer vision",
        "task": "end-to-end object detection",
        "venue": "ECCV 2020",
        "year": 2020,
    },
    {
        "arxiv_id": "2105.15203",
        "title": "SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers",
        "method_abbrev": "SegFormer",
        "title_contains_abbrev": True,
        "domain": "computer vision",
        "task": "semantic segmentation",
        "venue": "NeurIPS 2021",
        "year": 2021,
    },
    {
        "arxiv_id": "2106.06103",
        "title": "Conditional Variational Autoencoder with Adversarial Learning for End-to-End Text-to-Speech",
        "method_abbrev": "VITS",
        "title_contains_abbrev": False,
        "domain": "speech synthesis",
        "task": "end-to-end text-to-speech",
        "venue": "ICML 2021",
        "year": 2021,
    },
    {
        "arxiv_id": "2303.04137",
        "title": "Diffusion Policy: Visuomotor Policy Learning via Action Diffusion",
        "method_abbrev": "Diffusion Policy",
        "title_contains_abbrev": True,
        "domain": "robotics",
        "task": "visuomotor policy learning for manipulation",
        "venue": "RSS 2023 (extended journal version, IJRR 2024)",
        "year": 2023,
    },
    {
        "arxiv_id": "2002.02126",
        "title": "LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation",
        "method_abbrev": "LightGCN",
        "title_contains_abbrev": True,
        "domain": "recommender systems",
        "task": "collaborative filtering recommendation",
        "venue": "SIGIR 2020",
        "year": 2020,
    },
    {
        "arxiv_id": "2106.08265",
        "title": "Towards Total Recall in Industrial Anomaly Detection",
        "method_abbrev": "PatchCore",
        "title_contains_abbrev": False,
        "domain": "industrial anomaly detection",
        "task": "unsupervised anomaly / defect detection",
        "venue": "CVPR 2022",
        "year": 2021,
    },
    {
        "arxiv_id": "1902.09212",
        "title": "Deep High-Resolution Representation Learning for Human Pose Estimation",
        "method_abbrev": "HRNet",
        "title_contains_abbrev": False,
        "domain": "computer vision",
        "task": "2D human pose estimation",
        "venue": "CVPR 2019",
        "year": 2019,
    },
    {
        "arxiv_id": "1905.11946",
        "title": "EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks",
        "method_abbrev": "EfficientNet",
        "title_contains_abbrev": True,
        "domain": "computer vision",
        "task": "efficient CNN architecture and compound scaling",
        "venue": "ICML 2019",
        "year": 2019,
    },
    {
        "arxiv_id": "1810.00826",
        "title": "How Powerful are Graph Neural Networks?",
        "method_abbrev": "GIN",
        "title_contains_abbrev": False,
        "domain": "graph machine learning",
        "task": "graph representation learning and GNN expressive power",
        "venue": "ICLR 2019",
        "year": 2018,
    },
    {
        "arxiv_id": "2203.15556",
        "title": "Training Compute-Optimal Large Language Models",
        "method_abbrev": "Chinchilla",
        "title_contains_abbrev": False,
        "domain": "large language models",
        "task": "compute-optimal pretraining and scaling laws",
        "venue": "NeurIPS 2022",
        "year": 2022,
    },
    {
        "arxiv_id": "1812.03982",
        "title": "SlowFast Networks for Video Recognition",
        "method_abbrev": "SlowFast",
        "title_contains_abbrev": True,
        "domain": "video understanding",
        "task": "video action recognition",
        "venue": "ICCV 2019",
        "year": 2018,
    },
    {
        "arxiv_id": "1907.11692",
        "title": "RoBERTa: A Robustly Optimized BERT Pretraining Approach",
        "method_abbrev": "RoBERTa",
        "title_contains_abbrev": True,
        "domain": "natural language processing",
        "task": "self-supervised text encoder pretraining",
        "venue": "ICML 2019 (arXiv preprint)",
        "year": 2019,
    },
]

SLUGS = {
    "2005.12872": "detr-end-to-end-detection",
    "2105.15203": "segformer-semantic-segmentation",
    "2106.06103": "vits-end-to-end-tts",
    "2303.04137": "diffusion-policy-visuomotor",
    "2002.02126": "lightgcn-graph-rec",
    "2106.08265": "patchcore-industrial-anomaly",
    "1902.09212": "hrnet-high-resolution-pose",
    "1905.11946": "efficientnet-model-scaling",
    "1810.00826": "gin-powerful-gnn",
    "2203.15556": "chinchilla-compute-optimal-llm",
    "1812.03982": "slowfast-video-recognition",
    "1907.11692": "roberta-robust-pretraining",
}

LIGATURES = {
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl",
    "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st",
}

WS = re.compile(r"\s+")


def normalize(text: str) -> str:
    text = text.replace("\x00", " ")
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    return WS.sub(" ", text).strip()


def download(aid: str, pdf_path: str) -> bytes:
    url = "https://arxiv.org/pdf/" + aid
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=120).read()
    if not raw[:4] == b"%PDF":
        raise ValueError("not a PDF: %s (%d bytes head=%r)" % (aid, len(raw), raw[:20]))
    with open(pdf_path, "wb") as f:
        f.write(raw)
    return raw


def extract(pdf_path: str, txt_path: str):
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc, start=1):
        t = normalize(page.get_text("text"))
        pages.append("[[PAGE %d]] %s" % (i, t))
    text = " ".join(pages)
    doc.close()
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(text)
    return text, len(pages)


def main():
    materials = []
    for meta in SEEDS_META:
        aid = meta["arxiv_id"]
        slug = SLUGS[aid]
        pdf_path = os.path.join(PDF_DIR, slug + ".pdf")
        txt_path = os.path.join(TXT_DIR, slug + ".txt")
        if not os.path.exists(pdf_path):
            raw = download(aid, pdf_path)
            time.sleep(2)
        else:
            raw = open(pdf_path, "rb").read()
        digest = hashlib.sha256(raw).hexdigest()
        text, pages = extract(pdf_path, txt_path)
        rec = dict(meta)
        rec.update({
            "slug": slug,
            "source_url": "https://arxiv.org/abs/" + aid,
            "pdf_path": "docs/evaluation/p3c_heldout_v34/pdfs/" + slug + ".pdf",
            "pdf_sha256": digest,
            "pdf_bytes": len(raw),
            "pages": pages,
            "text_path": "docs/evaluation/p3c_heldout_v34/text/" + slug + ".txt",
            "text_chars": len(text),
        })
        materials.append(rec)
        print("%-34s pages=%2d bytes=%8d chars=%6d sha=%s"
              % (slug, pages, len(raw), len(text), digest[:12]))

    out = os.path.join(HERE, "materials_v34.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"schema": "p3c-v34-materials", "seeds": materials}, f,
                  ensure_ascii=False, indent=1)
    print("written:", out)


if __name__ == "__main__":
    main()
