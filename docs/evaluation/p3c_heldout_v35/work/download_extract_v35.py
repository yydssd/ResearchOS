# -*- coding: utf-8 -*-
"""v3.5 seed material pipeline: download the 12 fresh arXiv PDFs, extract full
text with PyMuPDF, normalize ligatures/whitespace, insert [[PAGE n]] markers,
record sha256 / bytes / pages / chars into work/materials_v35.json.

Reproduce:  D:\\Anaconda\\python.exe download_extract_v35.py
"""
import hashlib
import json
import os
import re
import time
import urllib.request

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # p3c_heldout_v35
PDF_DIR = os.path.join(ROOT, "pdfs")
TXT_DIR = os.path.join(ROOT, "text")
os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(TXT_DIR, exist_ok=True)

SEEDS_META = [
    {
        "arxiv_id": "2112.01488",
        "slug": "colbertv2",
        "title": "ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction",
        "method_abbrev": "ColBERTv2",
        "title_contains_abbrev": True,
        "domain": "information retrieval",
        "task": "dense passage retrieval",
        "venue": "NAACL 2022",
        "year": 2022,
    },
    {
        "arxiv_id": "2006.04779",
        "slug": "cql",
        "title": "Conservative Q-Learning for Offline Reinforcement Learning",
        "method_abbrev": "CQL",
        "title_contains_abbrev": False,
        "domain": "reinforcement learning",
        "task": "offline reinforcement learning",
        "venue": "NeurIPS 2020",
        "year": 2020,
    },
    {
        "arxiv_id": "2006.11239",
        "slug": "ddpm",
        "title": "Denoising Diffusion Probabilistic Models",
        "method_abbrev": "DDPM",
        "title_contains_abbrev": False,
        "domain": "generative modeling",
        "task": "image generation with diffusion models",
        "venue": "NeurIPS 2020",
        "year": 2020,
    },
    {
        "arxiv_id": "2110.06864",
        "slug": "bytetrack",
        "title": "ByteTrack: Multi-Object Tracking by Associating Every Detection Box",
        "method_abbrev": "ByteTrack",
        "title_contains_abbrev": True,
        "domain": "computer vision",
        "task": "multi-object tracking",
        "venue": "ECCV 2022",
        "year": 2022,
    },
    {
        "arxiv_id": "2401.10891",
        "slug": "depth-anything",
        "title": "Depth Anything: Unleashing the Power of Large-Scale Unlabeled Data",
        "method_abbrev": "Depth Anything",
        "title_contains_abbrev": True,
        "domain": "computer vision",
        "task": "monocular depth estimation",
        "venue": "CVPR 2024",
        "year": 2024,
    },
    {
        "arxiv_id": "2005.08100",
        "slug": "conformer",
        "title": "Conformer: Convolution-augmented Transformer for Speech Recognition",
        "method_abbrev": "Conformer",
        "title_contains_abbrev": True,
        "domain": "speech",
        "task": "automatic speech recognition",
        "venue": "Interspeech 2020",
        "year": 2020,
    },
    {
        "arxiv_id": "2305.06161",
        "slug": "starcoder",
        "title": "StarCoder: may the source be with you!",
        "method_abbrev": "StarCoder",
        "title_contains_abbrev": True,
        "domain": "code generation",
        "task": "code large language model",
        "venue": "arXiv 2023 (technical report)",
        "year": 2023,
    },
    {
        "arxiv_id": "2304.02643",
        "slug": "segment-anything",
        "title": "Segment Anything",
        "method_abbrev": "SAM",
        "title_contains_abbrev": False,
        "domain": "computer vision",
        "task": "promptable image segmentation",
        "venue": "ICCV 2023",
        "year": 2023,
    },
    {
        "arxiv_id": "2107.07651",
        "slug": "albef",
        "title": "Align before Fuse: Vision and Language Representation Learning with Momentum Distillation",
        "method_abbrev": "ALBEF",
        "title_contains_abbrev": False,
        "domain": "vision-language",
        "task": "vision-language representation learning",
        "venue": "NeurIPS 2021",
        "year": 2021,
    },
    {
        "arxiv_id": "1703.06870",
        "slug": "mask-rcnn",
        "title": "Mask R-CNN",
        "method_abbrev": "Mask R-CNN",
        "title_contains_abbrev": True,
        "domain": "computer vision",
        "task": "instance segmentation",
        "venue": "ICCV 2017",
        "year": 2017,
    },
    {
        "arxiv_id": "2006.11477",
        "slug": "wav2vec2",
        "title": "wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations",
        "method_abbrev": "wav2vec 2.0",
        "title_contains_abbrev": True,
        "domain": "speech",
        "task": "self-supervised speech representation and ASR",
        "venue": "NeurIPS 2020",
        "year": 2020,
    },
    {
        "arxiv_id": "1910.10683",
        "slug": "t5",
        "title": "Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer",
        "method_abbrev": "T5",
        "title_contains_abbrev": False,
        "domain": "natural language processing",
        "task": "transfer learning for NLP",
        "venue": "JMLR 2020",
        "year": 2020,
    },
]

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
    raw = urllib.request.urlopen(req, timeout=180).read()
    if raw[:4] != b"%PDF":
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
        slug = meta["slug"]
        pdf_path = os.path.join(PDF_DIR, slug + ".pdf")
        txt_path = os.path.join(TXT_DIR, slug + ".txt")
        if not os.path.exists(pdf_path):
            raw = download(aid, pdf_path)
            time.sleep(2)
        else:
            raw = open(pdf_path, "rb").read()
        pdf_digest = hashlib.sha256(raw).hexdigest()
        text, pages = extract(pdf_path, txt_path)
        rec = dict(meta)
        rec.pop("slug", None)
        rec.update({
            "slug": slug,
            "source_url": "https://arxiv.org/abs/" + aid,
            "pdf_path": "docs/evaluation/p3c_heldout_v35/pdfs/" + slug + ".pdf",
            "pdf_sha256": pdf_digest,
            "pdf_bytes": len(raw),
            "pages": pages,
            "text_path": "docs/evaluation/p3c_heldout_v35/text/" + slug + ".txt",
            "text_chars": len(text),
            "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        })
        materials.append(rec)
        print("%-20s pages=%3d bytes=%9d chars=%7d sha=%s"
              % (slug, pages, len(raw), len(text), pdf_digest[:12]))

    out = os.path.join(HERE, "materials_v35.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"schema": "p3c-v35-materials", "seeds": materials}, f,
                  ensure_ascii=False, indent=1)
    print("written:", out)


if __name__ == "__main__":
    main()
