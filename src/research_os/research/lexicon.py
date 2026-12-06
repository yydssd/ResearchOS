"""Shared domain lexicons for deterministic extraction.

Kept in one place so claim scope detection and quantitative extraction agree on
which dataset names exist; two copies would drift.
"""

from __future__ import annotations

import re

# Benchmarks commonly used in image restoration / low-level vision papers.
DATASETS: tuple[str, ...] = (
    "RealRain-1k-L",
    "RealRain-1k-H",
    "RealRain-1k",
    "SOTS-Indoor",
    "SOTS-Outdoor",
    "SOTS",
    "Rain100H",
    "Rain100L",
    "Rain13K",
    "SIDD",
    "CBSD68",
    "DND",
    "GoPro",
    "HIDE",
    "REDS",
    "Set5",
    "Set12",
    "Set14",
    "BSD100",
    "Urban100",
    "Manga109",
    "DIV2K",
    "Flickr2K",
    "ImageNet",
    "COCO",
    "CIFAR-10",
    "CIFAR-100",
    "Cityscapes",
    "LOL",
    "RESIDE",
)


# A sentence that puts benchmark names directly before the noun is naming them,
# even when the paper's domain sits outside the curated list above ("on
# SegSTRONG-C and CEC datasets", "on the ICVL and ARAD datasets"). Without this
# those numbers carry no scope; with it they carry exactly the names the authors
# wrote. The noun is required, so "on the deraining and desnowing datasets"
# (tasks, lowercase) and "on three datasets" (no name) add nothing.
_DATASET_LIST = re.compile(
    r"\b(?:on|over|across)\s+(?:the\s+)?"
    r"(?P<names>[A-Z][A-Za-z0-9\-]*"
    r"(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)[A-Z][A-Za-z0-9\-]*)*)"
    r"\s+(?:datasets?|benchmarks?)\b"
)
_LIST_STOPWORDS = frozenset(
    {
        "these", "this", "that", "those", "our", "the", "two", "three", "four",
        "five", "several", "all", "both", "public", "real", "synthetic", "large",
        "small", "standard", "image", "images", "video", "training", "test",
        "testing", "benchmark", "dataset", "datasets",
    }
)


def _listed_datasets(text: str) -> set[str]:
    out: set[str] = set()
    for match in _DATASET_LIST.finditer(text):
        for raw in re.split(r",|\band\b", match.group("names")):
            name = raw.strip()
            if name and name.lower() not in _LIST_STOPWORDS:
                out.add(name.lower())
    return out


def datasets_in(text: str) -> set[str]:
    """Datasets named in the text, keeping only the most specific variant.

    `RealRain-1k-L` must not also match the generic `RealRain-1k`, and a
    section heading mentioning both must not turn into three dataset filters.
    Names harvested from a "… datasets" list are kept as written (lowercased) so
    that `LOL-v2-Real` does not collapse back into `LOL`.
    """
    low = text.lower()
    known = {name.lower(): name for name in DATASETS if name.lower() in low}
    for name in _listed_datasets(text):
        known.setdefault(name, name)
    return {
        name
        for key, name in known.items()
        if not any(key != other and key in other for other in known)
    }

# Metrics whose values are comparable only within the same dataset + protocol.
METRICS: tuple[str, ...] = ("PSNR", "SSIM", "LPIPS", "FID", "MAE", "MSE")

# Heading phrase -> canonical task. Papers name the task in subsection headings
# ("Classical image SR.", "RGB Image Denoising") and then stop repeating it, so
# reading it from the sentence alone covers only 17% of result claims (P4 probe).
TASKS: tuple[tuple[str, str], ...] = (
    ("jpeg compression artifact reduction", "jpeg artifact reduction"),
    ("super-resolution", "super-resolution"),
    ("super resolution", "super-resolution"),
    ("image sr", "super-resolution"),
    ("denoising", "denoising"),
    ("deblurring", "deblurring"),
    ("deraining", "deraining"),
    ("inpainting", "inpainting"),
    ("restoration", "image restoration"),
)

# Sentences about someone else's method must not receive the implicit SELF
# subject, or a baseline's number would be attributed to the paper's own method.
THIRD_PARTY = re.compile(
    r"\b(previous|existing|prior|baselines?|compared methods|state-of-the-art|sota|"
    r"competitors?|recent methods?)\b",
    re.IGNORECASE,
)
