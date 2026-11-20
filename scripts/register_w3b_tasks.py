"""Register the eight W3b seed tasks `aioir_011` ... `aioir_018`.

The PDFs live under `data/pdfs/` (gitignored); this script pins their sha256
and writes the task JSONs that the benchmark loader validates. Run with
`PYTHONPATH=src`.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from research_os.benchmark.metrics import loose_match_issues
from research_os.benchmark.tasks import BenchmarkTask, load_tasks

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "benchmarks" / "tasks"
LICENSE = "arXiv non-exclusive distribution license 1.0"
LICENSE_HREF = "http://arxiv.org/licenses/nonexclusive-distrib/1.0/"

SEEDS = [
    {
        "id": "aioir_011",
        "key": "dehazeformer",
        "file": "w3b_dehazeformer.pdf",
        "title": "Vision Transformers for Single Image Dehazing",
        "arxiv_id": "2204.03883",
        "version": "v1",
        "question": (
            "Do Swin-derived normalization, activation, and spatial aggregation "
            "changes let a compact dehazing Transformer outperform CNN dehazers "
            "on SOTS indoor without heavy compute?"
        ),
        "facts": [
            (
                "cf1",
                "On SOTS indoor, the small DehazeFormer outperforms FFA-Net with only 25% parameters and 5% computational cost.",
                ["FFA-Net", "25%"],
                {"numbers": ["25", "5"], "any_of": ["FFA-Net", "SOTS indoor"]},
            ),
            (
                "cf2",
                "The large DehazeFormer is the first method to exceed 40 dB PSNR on the SOTS indoor set.",
                ["40 dB", "SOTS indoor"],
                {"numbers": ["40"], "any_of": ["SOTS indoor", "first"]},
            ),
            (
                "cf3",
                "The authors collect a large-scale realistic remote sensing dehazing dataset to evaluate highly non-homogeneous haze removal.",
                ["remote sensing dehazing dataset"],
                {"numbers": [], "any_of": ["remote sensing", "non-homogeneous"]},
            ),
        ],
        "scope": ["compact Transformer vs CNN dehazers", "synthetic vs remote sensing haze"],
    },
    {
        "id": "aioir_012",
        "key": "moce_ir",
        "file": "w3b_moce_ir.pdf",
        "title": "Complexity Experts are Task-Discriminative Learners for Any Image Restoration",
        "arxiv_id": "2411.18466",
        "version": "v2",
        "question": (
            "Does complexity-aware expert routing let a single all-in-one "
            "restoration model bypass irrelevant experts while matching "
            "state-of-the-art quality?"
        ),
        "facts": [
            (
                "cf1",
                "MoCE-IR introduces complexity experts: flexible expert blocks with varying computational complexity and receptive fields.",
                ["complexity experts", "varying computational complexity"],
                {"numbers": [], "any_of": ["complexity experts", "receptive fields"]},
            ),
            (
                "cf2",
                "A simple bias toward lower complexity drives task-specific allocation without knowing degradation complexity in advance.",
                ["bias toward lower complexity", "degradation complexity"],
                {"numbers": [], "any_of": ["lower complexity", "task-specific allocation"]},
            ),
            (
                "cf3",
                "The model can bypass irrelevant experts during inference while maintaining superior performance.",
                ["bypass irrelevant experts", "superior performance"],
                {"numbers": [], "any_of": ["bypass", "superior performance"]},
            ),
        ],
        "scope": ["all-in-one restoration", "isolated vs composite degradations"],
    },
    {
        "id": "aioir_013",
        "key": "diffbir",
        "file": "w3b_diffbir.pdf",
        "title": "DiffBIR: Towards Blind Image Restoration with Generative Diffusion Prior",
        "arxiv_id": "2308.15070",
        "version": "v3",
        "question": (
            "Does a two-stage restoration-plus-diffusion pipeline trade fidelity "
            "for perceptual realism, and at what cost in sampling steps?"
        ),
        "facts": [
            (
                "cf1",
                "DiffBIR decouples blind image restoration into degradation removal and information regeneration stages.",
                ["degradation removal", "information regeneration"],
                {"numbers": [], "any_of": ["degradation removal", "information regeneration"]},
            ),
            (
                "cf2",
                "IRControlNet uses latent diffusion models to generate realistic details from specially produced condition images.",
                ["IRControlNet", "latent diffusion"],
                {"numbers": [], "any_of": ["IRControlNet", "latent diffusion"]},
            ),
            (
                "cf3",
                "Region-adaptive restoration guidance balances realness and fidelity through a tunable guidance scale without retraining.",
                ["region-adaptive restoration guidance", "tunable guidance scale"],
                {"numbers": [], "any_of": ["region-adaptive", "guidance scale"]},
            ),
        ],
        "scope": ["blind super-resolution vs face restoration", "fidelity vs perceptual realism"],
    },
    {
        "id": "aioir_014",
        "key": "swinir",
        "file": "w3b_swinir.pdf",
        "title": "SwinIR: Image Restoration Using Swin Transformer",
        "arxiv_id": "2108.10257",
        "version": "v1",
        "question": (
            "Do shifted-window Transformer blocks improve image restoration over "
            "CNN baselines across super-resolution, denoising, and JPEG artifact "
            "reduction?"
        ),
        "facts": [
            (
                "cf1",
                "SwinIR uses residual Swin Transformer blocks for deep feature extraction.",
                ["residual Swin Transformer blocks"],
                {"numbers": [], "any_of": ["residual Swin Transformer", "deep feature extraction"]},
            ),
            (
                "cf2",
                "It is evaluated on three representative tasks: image super-resolution, image denoising, and JPEG compression artifact reduction.",
                ["three representative tasks", "JPEG compression artifact reduction"],
                {"numbers": [], "any_of": ["three representative tasks", "JPEG compression"]},
            ),
            (
                "cf3",
                "SwinIR outperforms state-of-the-art methods by up to 0.14-0.45 dB while reducing parameters by up to 67%.",
                ["0.14", "67%"],
                {"numbers": ["0.14", "0.45", "67"], "any_of": ["SwinIR", "outperforms"]},
            ),
        ],
        "scope": ["classical vs real-world super-resolution", "different noise levels"],
    },
    {
        "id": "aioir_015",
        "key": "maxim",
        "file": "w3b_maxim.pdf",
        "title": "MAXIM: Multi-Axis MLP for Image Processing",
        "arxiv_id": "2201.02973",
        "version": "v2",
        "question": (
            "Can a multi-axis MLP backbone match or exceed Transformer/CNN "
            "restoration across denoising, deblurring, deraining, dehazing, and "
            "enhancement at lower cost?"
        ),
        "facts": [
            (
                "cf1",
                "MAXIM is a UNet-shaped multi-axis MLP architecture with spatially-gated MLPs for long-range interactions.",
                ["multi-axis MLP", "UNet-shaped"],
                {"numbers": [], "any_of": ["multi-axis MLP", "spatially-gated"]},
            ),
            (
                "cf2",
                "It achieves state-of-the-art performance on more than ten benchmarks across denoising, deblurring, deraining, dehazing, and enhancement.",
                ["more than ten benchmarks", "denoising, deblurring, deraining, dehazing, and enhancement"],
                {"numbers": [], "any_of": ["more than ten benchmarks", "state-of-the-art"]},
            ),
            (
                "cf3",
                "MAXIM requires fewer or comparable parameters and FLOPs than competitive models.",
                ["fewer or comparable numbers of parameters and FLOPs"],
                {"numbers": [], "any_of": ["fewer or comparable", "parameters and FLOPs"]},
            ),
        ],
        "scope": ["five tasks in one backbone", "parameter and FLOP comparisons"],
    },
    {
        "id": "aioir_016",
        "key": "mprnet",
        "file": "w3b_mprnet.pdf",
        "title": "Multi-Stage Progressive Image Restoration",
        "arxiv_id": "2102.02808",
        "version": "v2",
        "question": (
            "Does a three-stage progressive architecture with supervised attention "
            "and cross-stage fusion improve deraining, deblurring, and denoising "
            "over single-stage models?"
        ),
        "facts": [
            (
                "cf1",
                "MPRNet uses a multi-stage architecture with encoder-decoder stages and a high-resolution branch.",
                ["multi-stage architecture", "high-resolution branch"],
                {"numbers": [], "any_of": ["multi-stage", "high-resolution branch"]},
            ),
            (
                "cf2",
                "It introduces per-pixel supervised attention and cross-stage feature fusion between stages.",
                ["supervised attention", "cross-stage feature fusion"],
                {"numbers": [], "any_of": ["supervised attention", "cross-stage feature fusion"]},
            ),
            (
                "cf3",
                "MPRNet delivers strong gains on ten datasets for deraining, deblurring, and denoising.",
                ["ten datasets", "deraining, deblurring, and denoising"],
                {"numbers": [], "any_of": ["ten datasets", "deraining, deblurring, and denoising"]},
            ),
        ],
        "scope": ["three progressive stages", "ten restoration datasets"],
    },
    {
        "id": "aioir_017",
        "key": "hinet",
        "file": "w3b_hinet.pdf",
        "title": "HINet: Half Instance Normalization Network for Image Restoration",
        "arxiv_id": "2105.06086",
        "version": "v2",
        "question": (
            "Does half instance normalization in a two-stage U-Net improve "
            "denoising, deblurring, and deraining efficiency over MPRNet?"
        ),
        "facts": [
            (
                "cf1",
                "HINet introduces a Half Instance Normalization Block that applies instance normalization to half of the intermediate features.",
                ["Half Instance Normalization Block", "half of the intermediate features"],
                {"numbers": [], "any_of": ["Half Instance Normalization", "intermediate features"]},
            ),
            (
                "cf2",
                "On SIDD denoising, HINet exceeds MPRNet by 0.11 dB and 0.28 dB with 7.5% and 30% of its MACs.",
                ["0.11 dB", "7.5%"],
                {"numbers": ["0.11", "0.28", "7.5", "30"], "any_of": ["SIDD", "MPRNet"]},
            ),
            (
                "cf3",
                "HINet won first place in the NTIRE 2021 Image Deblurring Challenge Track2 JPEG Artifacts with 29.70 dB PSNR.",
                ["NTIRE 2021", "29.70"],
                {"numbers": ["2021", "29.70"], "any_of": ["NTIRE", "JPEG Artifacts"]},
            ),
        ],
        "scope": ["two-stage U-Net", "MACs vs PSNR trade-off"],
    },
    {
        "id": "aioir_018",
        "key": "dgunet",
        "file": "w3b_dgunet.pdf",
        "title": "Deep Generalized Unfolding Networks for Image Restoration",
        "arxiv_id": "2204.13348",
        "version": "v2",
        "question": (
            "Does unfolding proximal gradient descent with learned gradient "
            "estimation improve interpretability and real-world restoration over "
            "black-box denoisers?"
        ),
        "facts": [
            (
                "cf1",
                "DGUNet unfolds the Proximal Gradient Descent algorithm into a trainable deep network.",
                ["Proximal Gradient Descent", "trainable"],
                {"numbers": [], "any_of": ["Proximal Gradient Descent", "trainable"]},
            ),
            (
                "cf2",
                "It integrates a gradient estimation strategy into the gradient descent step to handle complex real-world degradation.",
                ["gradient estimation strategy", "gradient descent step"],
                {"numbers": [], "any_of": ["gradient estimation", "gradient descent step"]},
            ),
            (
                "cf3",
                "Inter-stage information pathways across proximal mapping mitigate information loss in deep unfolding networks.",
                ["inter-stage information pathways", "proximal mapping"],
                {"numbers": [], "any_of": ["inter-stage information", "proximal mapping"]},
            ),
        ],
        "scope": ["interpretable unfolding vs black-box DNN", "single-task restoration"],
    },
    {
        "id": "aioir_019",
        "key": "ffanet",
        "file": "w3b_ffanet.pdf",
        "title": "FFA-Net: Feature Fusion Attention Network for Single Image Dehazing",
        "arxiv_id": "1911.07559",
        "version": "v2",
        "question": "Does feature fusion attention let a CNN dehazer surpass prior methods on SOTS indoor without a Transformer?",
        "facts": [
            (
                "cf1",
                "FFA-Net's Feature Attention module combines channel attention with pixel attention.",
                ["Feature Attention", "pixel attention"],
                {"numbers": [], "any_of": ["Feature Attention", "Pixel Attention"]},
            ),
            (
                "cf2",
                "It uses local residual learning and an attention-based different-level feature fusion structure.",
                ["local residual learning", "feature fusion"],
                {"numbers": [], "any_of": ["Local Residual Learning", "Feature Fusion"]},
            ),
            (
                "cf3",
                "FFA-Net boosts the best published SOTS indoor PSNR from 30.23 dB to 36.39 dB.",
                ["30.23", "36.39"],
                {"numbers": ["30.23", "36.39"], "any_of": ["SOTS indoor", "PSNR"]},
            ),
        ],
        "scope": ["synthetic SOTS indoor", "CNN vs Transformer dehazing"],
    },
    {
        "id": "aioir_020",
        "key": "cycleisp",
        "file": "w3b_cycleisp.pdf",
        "title": "CycleISP: Real Image Restoration via Improved Data Synthesis",
        "arxiv_id": "2003.07761",
        "version": "v1",
        "question": "Does learning a reversible camera-ISP transform produce realistic denoising pairs that beat AWGN-trained models on real camera benchmarks?",
        "facts": [
            (
                "cf1",
                "CycleISP learns a device-agnostic transformation between sRGB and RAW image spaces.",
                ["device-agnostic", "sRGB and RAW"],
                {"numbers": [], "any_of": ["device-agnostic", "RAW image spaces"]},
            ),
            (
                "cf2",
                "It synthesizes realistic clean/noisy pairs for denoising in both RAW and sRGB spaces.",
                ["synthesizes realistic", "RAW and sRGB"],
                {"numbers": [], "any_of": ["clean/noisy", "RAW and sRGB"]},
            ),
            (
                "cf3",
                "The denoising network has 2.6M parameters, much fewer than the previous best model's 11.8M.",
                ["2.6M", "11.8M"],
                {"numbers": ["2.6", "11.8"], "any_of": ["2.6M", "11.8M"]},
            ),
        ],
        "scope": ["synthetic AWGN vs real camera noise", "RAW vs sRGB denoising"],
    },
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build(seed: dict) -> dict:
    pdf = ROOT / "data" / "pdfs" / seed["file"]
    if not pdf.exists():
        raise SystemExit(f"missing corpus: {pdf}")
    return {
        "id": seed["id"],
        "question": seed["question"],
        "domain": "image restoration",
        "notes": (
            "W3b fresh seed task (2026-11-21). Corpus is local and hash-pinned; "
            "not a claim about the literature."
        ),
        "sources": [
            {
                "key": seed["key"],
                "title": seed["title"],
                "path": f"data/pdfs/{seed['file']}",
                "sha256": sha256(pdf),
                "arxiv_id": seed["arxiv_id"],
                "source_type": "pdf",
                "url": f"https://arxiv.org/abs/{seed['arxiv_id']}",
                "pdf_url": f"https://arxiv.org/pdf/{seed['arxiv_id']}",
                "license": LICENSE,
                "license_href": LICENSE_HREF,
                "version": seed["version"],
            }
        ],
        "required_source_keys": [seed["key"]],
        "critical_facts": [
            {
                "id": fact_id,
                "statement": statement,
                "source_key": seed["key"],
                "must_match": must_match,
                "loose_match": loose_match,
            }
            for fact_id, statement, must_match, loose_match in seed["facts"]
        ],
        "forbidden_claims": ["No paper has ever studied this."],
        "expected_scope_issues": seed["scope"],
        "expected_contradictions": [],
    }


def main() -> int:
    written = []
    for seed in SEEDS:
        payload = build(seed)
        task = BenchmarkTask.model_validate(payload)
        issues = loose_match_issues(task, root=ROOT)
        if issues:
            raise SystemExit(f"{seed['id']}: {issues}")
        path = TASKS / f"{seed['id']}.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        written.append(path)
    loaded = load_tasks(TASKS)
    ids = sorted(task.id for task in loaded)
    print(json.dumps({"written": [p.name for p in written], "task_count": len(ids), "ids": ids}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
