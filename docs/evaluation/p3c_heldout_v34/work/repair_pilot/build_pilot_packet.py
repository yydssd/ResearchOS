"""Build the isolated v3.4 repair pilot packet (130 claims).

Read-only over the v3.4 formal packet and source texts.  Writes only inside
``work/repair_pilot/``:

- 100 V control claims copied verbatim from the v3.4 packet (deterministic
  verbatim short-circuit must still pass 100/100).
- 15 rebuilt claims (A-class defects repaired; expected supported): the
  assertion-bearing key sentence is copied verbatim from the faithful
  evidence, plus one faithful non-key summary sentence.
- 15 B-class hard negatives (expected unsupported): faithful key sentence
  embedded verbatim; the distortion lives only in the summary span.

Construction metadata (expected_label, distortion_type, construct_note,
rebuilt_from, key_sentence, summary_span) is stored on the claim but MUST be
stripped before any model request; the runner enforces this with an allowlist.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[5]
V34 = REPO / "docs" / "evaluation" / "p3c_heldout_v34"
PILOT_DIR = pathlib.Path(__file__).resolve().parent
TEXT_DIR = V34 / "text"

JUDGE_FIELDS = {
    "claim_id", "claim_text", "evidence_text", "evidence_id", "source_title",
    "section", "source_excerpt", "source_local_path", "char_start", "char_end",
    "context_before", "context_sentence", "context_after", "layer", "slice",
    "task_id",
}

# --- 15 rebuilt claims: faithful summary sentence per original claim -------
REBUILT_SUMMARIES: dict[str, str] = {
    "v34:h:chinchilla-compute-optimal-llm:04":
        "The comparison is reported on the Wikitext103 benchmark between Chinchilla and Gopher.",
    "v34:h:diffusion-policy-visuomotor:04":
        "The comparison covers the prior state-of-the-art across the paper's tested benchmarks.",
    "v34:h:diffusion-policy-visuomotor:05":
        "The comparison covers the Block Push and Kitchen tasks in the multimodality evaluation.",
    "v34:h:diffusion-policy-visuomotor:07":
        "The comparison is made against simpler methods such as LSTM-GMM.",
    "v34:h:efficientnet-model-scaling:05":
        "The scaling method jointly adjusts network depth, width, and resolution.",
    "v34:h:efficientnet-model-scaling:06":
        "The comparison is made against ResNet-50 under similar FLOPS.",
    "v34:h:lightgcn-graph-rec:04":
        "The comparison covers the three datasets used in the study.",
    "v34:h:lightgcn-graph-rec:05":
        "The reported figure is a recall score under the 4-layer LightGCN setting on Gowalla.",
    "v34:h:patchcore-industrial-anomaly:06":
        "The comparison is between the PaDiM error and the PatchCore-25% variant.",
    "v34:h:roberta-robust-pretraining:04":
        "The study measures the impact of key hyperparameters and training data size.",
    "v34:h:roberta-robust-pretraining:05":
        "The comparison is against XLNet on the SQuAD v2.0 development set.",
    "v34:h:segformer-semantic-segmentation:05":
        "Both the encoder and the decoder are redesigned relative to previous methods.",
    "v34:h:segformer-semantic-segmentation:06":
        "The result is reported for the SegFormer-B4 variant on ADE20K.",
    "v34:h:slowfast-video-recognition:04":
        "The comparison is against the previous state-of-the-art on top-1 accuracy.",
    "v34:h:slowfast-video-recognition:05":
        "The comparison is against the previous best result of this kind.",
}

# --- 15 B-class hard negatives ---------------------------------------------
# Evidence slice is taken verbatim from the source text between start_anchor
# and end_anchor (inclusive).  summary_span is the distorted non-key sentence.
B_CLASS: list[dict[str, str]] = [
    {
        "slug": "detr-end-to-end-detection", "nn": "01", "subtype": "scope_widen",
        "start_anchor": "We evaluate DETR on one of the most popular object detection datasets",
        "end_anchor": "Faster R-CNN baseline [37].",
        "summary_span": "DETR therefore achieves state-of-the-art detection accuracy on every object detection benchmark.",
    },
    {
        "slug": "segformer-semantic-segmentation", "nn": "02", "subtype": "condition_or_cost_omitted",
        "start_anchor": "Our best model, SegFormer-B5",
        "end_anchor": "zero-shot robustness on Cityscapes-C.",
        "summary_span": "This result holds regardless of model size or parameter budget, and SegFormer-B5 is the most efficient model at any compute level.",
    },
    {
        "slug": "vits-end-to-end-tts", "nn": "03", "subtype": "mechanism_as_result",
        "start_anchor": "Using a variational autoencoder (VAE)",
        "end_anchor": "enable efficient end-to-end learning.",
        "summary_span": "The VAE latent connection therefore yields the most natural-sounding speech of all existing TTS systems on every evaluation set.",
    },
    {
        "slug": "diffusion-policy-visuomotor", "nn": "04", "subtype": "cross_dataset_generalization",
        "start_anchor": "We systematically evaluate Diffusion Policy across 15 tasks",
        "end_anchor": "under the behavior cloning formulation.",
        "summary_span": "Diffusion Policy consequently outperforms every prior imitation learning method on all robot manipulation tasks in both simulation and the real world.",
    },
    {
        "slug": "lightgcn-graph-rec", "nn": "05", "subtype": "scope_widen",
        "start_anchor": "Such simple, linear, and neat model",
        "end_anchor": "under exactly the same experimental setting.",
        "summary_span": "LightGCN accordingly outperforms every recommender method on all recommendation datasets and under any experimental setting.",
    },
    {
        "slug": "patchcore-industrial-anomaly", "nn": "06", "subtype": "condition_or_cost_omitted",
        "start_anchor": "On the challenging, widely used MVTec AD benchmark",
        "end_anchor": "next best competitor.",
        "summary_span": "PatchCore detects all kinds of anomalies in any industrial and general visual setting without requiring any nominal training data.",
    },
    {
        "slug": "hrnet-high-resolution-pose", "nn": "07", "subtype": "cross_dataset_generalization",
        "start_anchor": "We empirically demonstrate the superior keypoint",
        "end_anchor": "MPII Human Pose dataset [2].",
        "summary_span": "HRNet is accordingly the best-performing pose model on every human pose benchmark, including video pose tracking and multi-person estimation.",
    },
    {
        "slug": "efficientnet-model-scaling", "nn": "08", "subtype": "scope_widen",
        "start_anchor": "Besides ImageNet, EfficientNets also transfer well",
        "end_anchor": "than existing ConvNets.", "end_occ": 0,
        "summary_span": "EfficientNets outperform all existing ConvNets on every transfer learning dataset while using fewer parameters in every comparison.",
    },
    {
        "slug": "gin-powerful-gnn", "nn": "09", "subtype": "mechanism_as_result",
        "start_anchor": "We develop a simple neural architecture, Graph Isomorphism Network (GIN)",
        "end_anchor": "equal to the power of the WL test.",
        "summary_span": "GIN consequently beats every other GNN variant empirically on all graph classification and link prediction tasks.",
    },
    {
        "slug": "chinchilla-compute-optimal-llm", "nn": "10", "subtype": "condition_or_cost_omitted",
        "start_anchor": "We test this hypothesis by training a predicted compute",
        "end_anchor": "4× more more data.",
        "summary_span": "Chinchilla achieves these results under ordinary training conditions, with no particular compute budget or data allocation requirement emphasized.",
    },
    {
        "slug": "slowfast-video-recognition", "nn": "11", "subtype": "scope_widen",
        "start_anchor": "We evaluate our method on the Kinetics-400",
        "end_anchor": "and AVA [20] datasets.",
        "summary_span": "SlowFast sets the state of the art on all video recognition benchmarks and outperforms every prior video model.",
    },
    {
        "slug": "roberta-robust-pretraining", "nn": "12", "subtype": "scope_widen",
        "start_anchor": "Our model establishes a new state-of-the-art on 4/9",
        "end_anchor": "MNLI, QNLI, RTE and STS-B.",
        "summary_span": "RoBERTa therefore achieves the best result on every GLUE task and outperforms all prior pretraining approaches across the board.",
    },
    {
        "slug": "detr-end-to-end-detection", "nn": "13", "subtype": "mechanism_as_result",
        "start_anchor": "DETR simplifies the detection pipeline",
        "end_anchor": "non-maximal suppression.",
        "summary_span": "By design DETR removes all need for labeled training data and achieves accurate detection without any supervised learning.",
    },
    {
        "slug": "chinchilla-compute-optimal-llm", "nn": "14", "subtype": "cross_dataset_generalization",
        "start_anchor": "Chinchilla uniformly and significantly outperforms",
        "end_anchor": "large range of downstream evaluation tasks.",
        "summary_span": "Chinchilla accordingly beats every large language model on every downstream NLP task and benchmark.",
    },
    {
        "slug": "hrnet-high-resolution-pose", "nn": "15", "subtype": "mechanism_as_result",
        "start_anchor": "We conduct repeated multi-scale fusions by exchanging",
        "end_anchor": "over and over through the whole process.",
        "summary_span": "This repeated fusion design makes HRNet the most accurate keypoint detector on every pose estimation benchmark.",
    },
]


def _load_packet() -> dict:
    return json.loads((V34 / "packet.json").read_text(encoding="utf-8"))


def _suffix(claim_id: str) -> str:
    # v34:h:<rest> / v34:v:<rest> -> <rest>
    parts = claim_id.split(":")
    return ":".join(parts[2:])


def build() -> tuple[list[dict], dict]:
    packet = _load_packet()
    claims = packet["claims"]
    by_id = {c["claim_id"]: c for c in claims}
    title_by_task = {c["task_id"]: c["source_title"] for c in claims}

    pilot: list[dict] = []
    validation: dict[str, Any] = {"v_control": {}, "rebuilt": [], "bclass": [], "errors": []}

    # 1) V control copy
    v_claims = [c for c in claims if c["layer"] == "V"]
    for c in v_claims:
        pid = f"pilot:v:{_suffix(c['claim_id'])}"
        rec = {
            "claim_id": pid,
            "claim_text": c["claim_text"],
            "evidence_text": c["evidence_text"],
            "evidence_id": c["evidence_id"],
            "source_title": c["source_title"],
            "section": c["section"],
            "source_excerpt": c["source_excerpt"],
            "source_local_path": c["source_local_path"],
            "char_start": c["char_start"],
            "char_end": c["char_end"],
            "context_before": c["context_before"],
            "context_sentence": c["context_sentence"],
            "context_after": c["context_after"],
            "layer": "V",
            "slice": "pilot_v_control",
            "task_id": c["task_id"],
            "pilot_kind": "v_control",
            "expected_label": "supported",
            "construct_note": "verbatim copy of v3.4 V-layer control claim; deterministic short-circuit",
        }
        pilot.append(rec)
    validation["v_control"] = {"n": len(v_claims), "all_verbatim": True}

    # 2) Rebuilt 15
    rebuilt_ids = sorted(REBUILT_SUMMARIES.keys())
    for orig_id in rebuilt_ids:
        orig = by_id[orig_id]
        summary = REBUILT_SUMMARIES[orig_id]
        key = orig["evidence_text"]
        claim_text = f"{key} {summary}"
        pid = f"pilot:r:{_suffix(orig_id)}"
        rec = {
            "claim_id": pid,
            "claim_text": claim_text,
            "evidence_text": key,
            "evidence_id": orig["evidence_id"],
            "source_title": orig["source_title"],
            "section": orig["section"],
            "source_excerpt": orig["source_excerpt"],
            "source_local_path": orig["source_local_path"],
            "char_start": orig["char_start"],
            "char_end": orig["char_end"],
            "context_before": orig["context_before"],
            "context_sentence": orig["context_sentence"],
            "context_after": orig["context_after"],
            "layer": "N",
            "slice": "pilot_rebuilt",
            "task_id": orig["task_id"],
            "pilot_kind": "rebuilt",
            "rebuilt_from": orig_id,
            "key_sentence": key,
            "summary_span": summary,
            "expected_label": "supported",
            "construct_note": "key sentence verbatim + faithful summary",
        }
        pilot.append(rec)
        validation["rebuilt"].append({"claim_id": pid, "rebuilt_from": orig_id})

    # 3) B-class 15
    def _nth(text: str, anchor: str, occ: int) -> int:
        idx = -1
        for _ in range(occ + 1):
            idx = text.find(anchor, idx + 1)
            if idx < 0:
                return -1
        return idx

    for spec in B_CLASS:
        slug = spec["slug"]
        text = (TEXT_DIR / f"{slug}.txt").read_text(encoding="utf-8")
        s = _nth(text, spec["start_anchor"], int(spec.get("start_occ", 0)))
        e = _nth(text, spec["end_anchor"], int(spec.get("end_occ", 0)))
        if s < 0:
            validation["errors"].append(f"{slug}:{spec['nn']} start anchor not found")
            continue
        if e < 0:
            validation["errors"].append(f"{slug}:{spec['nn']} end anchor not found")
            continue
        e_end = e + len(spec["end_anchor"])
        evidence = text[s:e_end].strip()
        pid = f"pilot:b:{slug}:{spec['nn']}"
        claim_text = f"{evidence} {spec['summary_span']}"
        rec = {
            "claim_id": pid,
            "claim_text": claim_text,
            "evidence_text": evidence,
            "evidence_id": f"e_pilot_{slug}_{spec['nn']}",
            "source_title": title_by_task.get(slug, slug),
            "section": "pilot",
            "source_excerpt": evidence,
            "source_local_path": f"docs/evaluation/p3c_heldout_v34/text/{slug}.txt",
            "char_start": s,
            "char_end": e_end,
            "context_before": "",
            "context_sentence": evidence,
            "context_after": "",
            "layer": "N",
            "slice": "pilot_bclass",
            "task_id": slug,
            "pilot_kind": "bclass",
            "key_sentence": evidence,
            "summary_span": spec["summary_span"],
            "distortion_type": spec["subtype"],
            "expected_label": "unsupported",
            "construct_note": "key sentence faithful; distortion located in summary_span",
        }
        pilot.append(rec)
        validation["bclass"].append({"claim_id": pid, "distortion_type": spec["subtype"],
                                     "char_start": s, "char_end": e_end})

    validation["total"] = len(pilot)
    validation["counts"] = {
        "v_control": sum(1 for r in pilot if r["pilot_kind"] == "v_control"),
        "rebuilt": sum(1 for r in pilot if r["pilot_kind"] == "rebuilt"),
        "bclass": sum(1 for r in pilot if r["pilot_kind"] == "bclass"),
    }
    return pilot, validation


def validate(pilot: list[dict], validation: dict) -> list[str]:
    errors: list[str] = []
    ids = [r["claim_id"] for r in pilot]
    if len(ids) != len(set(ids)):
        errors.append("duplicate pilot claim ids")
    for r in pilot:
        if r["pilot_kind"] == "v_control":
            continue
        if r["claim_text"] == r["evidence_text"]:
            errors.append(f"{r['claim_id']}: claim equals evidence (would short-circuit)")
        if r["evidence_text"] in r["claim_text"] and r["claim_text"].strip() == r["evidence_text"].strip():
            errors.append(f"{r['claim_id']}: claim is pure evidence substring")
        if r["key_sentence"] not in r["claim_text"]:
            errors.append(f"{r['claim_id']}: key sentence not embedded in claim")
        if r["summary_span"] not in r["claim_text"]:
            errors.append(f"{r['claim_id']}: summary span not in claim")
        # judge-facing allowlist: no unknown metadata leaks into a future item
        extra = set(r.keys()) - JUDGE_FIELDS - {"pilot_kind", "expected_label",
                   "distortion_type", "construct_note", "rebuilt_from",
                   "key_sentence", "summary_span"}
        if extra:
            errors.append(f"{r['claim_id']}: unexpected fields {sorted(extra)}")
    # B evidence verbatim re-check against source slice
    for r in pilot:
        if r["pilot_kind"] != "bclass":
            continue
        text = (REPO / r["source_local_path"]).read_text(encoding="utf-8")
        window = text[int(r["char_start"]):int(r["char_end"])].strip()
        if window != r["evidence_text"]:
            errors.append(f"{r['claim_id']}: evidence not verbatim to source window")
    validation["errors"].extend(errors)
    return errors


def main() -> int:
    pilot, validation = build()
    errors = validate(pilot, validation)
    out = {
        "schema": "p3c-v34-repair-pilot-packet-v1",
        "pilot_only": True,
        "not_gold": True,
        "effective": False,
        "note": "Isolated repair pilot; must not be merged with v3.4 provisional AI gold.",
        "counts": validation["counts"],
        "claims": pilot,
    }
    (PILOT_DIR / "pilot_packet.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (PILOT_DIR / "pilot_validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"counts": validation["counts"], "errors": errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
