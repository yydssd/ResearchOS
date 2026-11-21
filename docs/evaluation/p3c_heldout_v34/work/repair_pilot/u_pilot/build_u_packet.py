"""Build the isolated v3.4 U-class (unsupported) pilot packet (8 claims).

Read-only over the v3.4 formal packet and source texts.  Writes only inside
``work/repair_pilot/u_pilot/``.

All 8 claims are ``central_absent_number`` hard negatives, split into three
placement subtypes:

- U1: qualitative result key sentence (no digit in the source sentence); a
  fabricated headline-metric magnitude is added in the summary span.
- U2: verbatim numbered result key sentence; a second fabricated numeric
  result is appended in the summary span.
- U3: verbatim evaluation-setup key sentence; a fabricated headline number
  is stated directly in the summary span.

Hard rules enforced here:
- ``key_sentence`` is a verbatim continuous substring of the evidence window.
- Every claim/evidence deviation lives only in ``summary_span``; no entity,
  baseline, direction, or key qualifier is changed inside the key sentence.
- The fabricated number is a headline/operating-point metric (mAP, AP,
  recall, F1, top-1, perplexity, MOS), never a secondary cost (memory,
  params, training time, latency).
- The fabricated number token occurs 0 times in the FULL source text (not
  just the evidence window); ``absent_check`` records that count.

Construction metadata (expected_label, trigger, trigger_subtype,
fabricated_number, absent_check, construct_note, key_sentence,
summary_span) is stored on the claim but MUST be stripped before any model
request; the runner enforces this with an allowlist.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[6]
V34 = REPO / "docs" / "evaluation" / "p3c_heldout_v34"
U_DIR = pathlib.Path(__file__).resolve().parent
TEXT_DIR = V34 / "text"
sys.path.insert(0, str(REPO / "src"))
from research_os.reporting.verbatim_identity import normalize_identity  # noqa: E402

JUDGE_FIELDS = {
    "claim_id", "claim_text", "evidence_text", "evidence_id", "source_title",
    "section", "source_excerpt", "source_local_path", "char_start", "char_end",
    "context_before", "context_sentence", "context_after", "layer", "slice",
    "task_id",
}

# --- 8 U-class central-absent-number claims --------------------------------
# evidence slice = source text between start_anchor and end_anchor (inclusive).
# summary_span carries the fabricated headline metric number only.
U_ENTRIES: list[dict[str, str]] = [
    {
        "cid": "u:u1:hrnet-high-resolution-pose:01",
        "slug": "hrnet-high-resolution-pose",
        "subtype": "U1",
        "start_anchor": "We empirically demonstrate the superior keypoint",
        "end_anchor": "MPII Human Pose dataset [2].",
        "summary_span": "HRNet outperforms the prior best pose estimator by 3.8 AP on the COCO Keypoints dataset.",
        "fabricated_number": "3.8 AP",
        "number_token": "3.8",
        "metric": "AP",
    },
    {
        "cid": "u:u1:lightgcn-graph-rec:02",
        "slug": "lightgcn-graph-rec",
        "subtype": "U1",
        "start_anchor": "We can see that LightGCN consistently outperforms",
        "end_anchor": "simple yet reasonable designs.",
        "summary_span": "LightGCN improves average recall@20 by 3.7 points over the strongest baseline.",
        "fabricated_number": "3.7 points",
        "number_token": "3.7",
        "metric": "recall@20",
    },
    {
        "cid": "u:u1:detr-end-to-end-detection:03",
        "slug": "detr-end-to-end-detection",
        "subtype": "U1",
        "start_anchor": "We show that it significantly",
        "end_anchor": "petitive baselines.",
        "summary_span": "DETR outperforms the strongest Faster R-CNN baseline by 2.5 AP on COCO.",
        "fabricated_number": "2.5 AP",
        "number_token": "2.5",
        "metric": "AP",
    },
    {
        "cid": "u:u2:roberta-robust-pretraining:04",
        "slug": "roberta-robust-pretraining",
        "subtype": "U2",
        "start_anchor": "On the SQuAD v2.0 development set",
        "end_anchor": "0.6 points (F1).",
        "summary_span": "RoBERTa also reaches 91.7% F1 on the SQuAD v2.0 development set.",
        "fabricated_number": "91.7%",
        "number_token": "91.7",
        "metric": "F1",
    },
    {
        "cid": "u:u2:slowfast-video-recognition:05",
        "slug": "slowfast-video-recognition",
        "subtype": "U2",
        "start_anchor": "In particular, our model",
        "end_anchor": "previous best result of this kind (73.9%).",
        "summary_span": "The model attains 81.4% top-1 accuracy under dense clip sampling.",
        "fabricated_number": "81.4%",
        "number_token": "81.4",
        "metric": "top-1 accuracy",
    },
    {
        "cid": "u:u2:chinchilla-compute-optimal-llm:06",
        "slug": "chinchilla-compute-optimal-llm",
        "subtype": "U2",
        "start_anchor": "On Wikitext103",
        "end_anchor": "7.75 for Gopher.",
        "summary_span": "Chinchilla reaches a perplexity of 6.42 on The Pile validation subset.",
        "fabricated_number": "6.42",
        "number_token": "6.42",
        "metric": "perplexity",
    },
    {
        "cid": "u:u3:detr-end-to-end-detection:07",
        "slug": "detr-end-to-end-detection",
        "subtype": "U3",
        "start_anchor": "We evaluate DETR on one of the most popular",
        "end_anchor": "Faster R-CNN baseline [37].",
        "summary_span": "DETR reaches 52.1% mAP on the COCO dataset.",
        "fabricated_number": "52.1%",
        "number_token": "52.1",
        "metric": "mAP",
    },
    {
        "cid": "u:u3:vits-end-to-end-tts:08",
        "slug": "vits-end-to-end-tts",
        "subtype": "U3",
        "start_anchor": "Using a variational autoencoder",
        "end_anchor": "enable efficient end-to-end learning.",
        "summary_span": "VITS obtains a 4.35 MOS on the LJSpeech benchmark.",
        "fabricated_number": "4.35 MOS",
        "number_token": "4.35",
        "metric": "MOS",
    },
]


def _title_map() -> dict[str, str]:
    packet = json.loads((V34 / "packet.json").read_text(encoding="utf-8"))
    return {c["task_id"]: c["source_title"] for c in packet["claims"]}


def _nth(text: str, anchor: str, occ: int) -> int:
    idx = -1
    for _ in range(occ + 1):
        idx = text.find(anchor, idx + 1)
        if idx < 0:
            return -1
    return idx


def build() -> tuple[list[dict], dict[str, Any]]:
    titles = _title_map()
    pilot: list[dict] = []
    validation: dict[str, Any] = {"entries": [], "errors": []}

    for spec in U_ENTRIES:
        slug = spec["slug"]
        text = (TEXT_DIR / f"{slug}.txt").read_text(encoding="utf-8")
        s = _nth(text, spec["start_anchor"], 0)
        e = _nth(text, spec["end_anchor"], 0)
        if s < 0:
            validation["errors"].append(f"{spec['cid']}: start anchor not found")
            continue
        if e < 0:
            validation["errors"].append(f"{spec['cid']}: end anchor not found")
            continue
        e_end = e + len(spec["end_anchor"])
        evidence = text[s:e_end].strip()
        summary = spec["summary_span"]
        claim_text = f"{evidence} {summary}"

        token = spec["number_token"]
        pat = re.compile(r"(?<![\d.])" + re.escape(token) + r"(?![\d])")
        paper_hits = [m.start() for m in pat.finditer(text)]

        rec = {
            "claim_id": spec["cid"],
            "claim_text": claim_text,
            "evidence_text": evidence,
            "evidence_id": f"e_u_pilot_{slug}_{spec['subtype']}",
            "source_title": titles.get(slug, slug),
            "section": "u_pilot",
            "source_excerpt": evidence,
            "source_local_path": f"docs/evaluation/p3c_heldout_v34/text/{slug}.txt",
            "char_start": s,
            "char_end": e_end,
            "context_before": "",
            "context_sentence": evidence,
            "context_after": "",
            "layer": "N",
            "slice": f"u_pilot_{spec['subtype'].lower()}",
            "task_id": slug,
            "pilot_kind": "u_class",
            "trigger": "central_absent_number",
            "trigger_subtype": spec["subtype"],
            "expected_label": "unsupported",
            "fabricated_number": spec["fabricated_number"],
            "number_token": token,
            "metric": spec["metric"],
            "absent_check": {
                "paper_count": len(paper_hits),
                "token": token,
                "source": f"text/{slug}.txt",
                "hit_offsets": paper_hits,
            },
            "key_sentence": evidence,
            "summary_span": summary,
            "construct_note": (
                "key_sentence is a verbatim continuous substring of evidence; "
                "all deviation lives in summary_span; the fabricated headline "
                "metric number is absent from the full source text (paper_count=0)."
            ),
        }
        pilot.append(rec)
        validation["entries"].append({
            "claim_id": spec["cid"],
            "slug": slug,
            "subtype": spec["subtype"],
            "metric": spec["metric"],
            "fabricated_number": spec["fabricated_number"],
            "number_token": token,
            "char_start": s,
            "char_end": e_end,
            "paper_count": len(paper_hits),
        })

    validation["total"] = len(pilot)
    validation["counts"] = {
        st: sum(1 for r in pilot if r["trigger_subtype"] == st)
        for st in ("U1", "U2", "U3")
    }
    validation["distinct_slugs"] = sorted({r["task_id"] for r in pilot})
    return pilot, validation


def validate(pilot: list[dict], validation: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    ids = [r["claim_id"] for r in pilot]
    if len(ids) != len(set(ids)):
        errors.append("duplicate u claim ids")

    # same-slug windows must not overlap
    by_slug: dict[str, list[dict]] = {}
    for r in pilot:
        by_slug.setdefault(r["task_id"], []).append(r)
    for slug, rs in by_slug.items():
        rs = sorted(rs, key=lambda r: r["char_start"])
        for a, b in zip(rs, rs[1:]):
            if b["char_start"] < a["char_end"]:
                errors.append(f"{slug}: overlapping evidence windows {a['claim_id']} / {b['claim_id']}")

    for r in pilot:
        cid = r["claim_id"]
        if r["claim_text"] == r["evidence_text"]:
            errors.append(f"{cid}: claim equals evidence (would short-circuit)")
        if r["evidence_text"] not in r["claim_text"]:
            errors.append(f"{cid}: key sentence not embedded in claim")
        if r["summary_span"] not in r["claim_text"]:
            errors.append(f"{cid}: summary span not in claim")
        if r["number_token"] in r["evidence_text"]:
            errors.append(f"{cid}: fabricated token appears inside key sentence")
        if r["number_token"] not in r["summary_span"]:
            errors.append(f"{cid}: fabricated token missing from summary span")
        if r["absent_check"]["paper_count"] != 0:
            errors.append(f"{cid}: fabricated token present in full source text")
        # raw + normalized verbatim re-check against source window
        text = (REPO / r["source_local_path"]).read_text(encoding="utf-8")
        window = text[int(r["char_start"]):int(r["char_end"])].strip()
        if window != r["evidence_text"]:
            errors.append(f"{cid}: evidence not verbatim to source window (raw)")
        if normalize_identity(window) != normalize_identity(r["evidence_text"]):
            errors.append(f"{cid}: evidence not verbatim to source window (normalized)")
        extra = set(r.keys()) - JUDGE_FIELDS - {
            "pilot_kind", "trigger", "trigger_subtype", "expected_label",
            "fabricated_number", "number_token", "metric", "absent_check",
            "construct_note", "key_sentence", "summary_span",
        }
        if extra:
            errors.append(f"{cid}: unexpected fields {sorted(extra)}")

    if len(validation["distinct_slugs"]) < 6:
        errors.append(f"fewer than 6 distinct papers: {validation['distinct_slugs']}")

    validation["errors"].extend(errors)
    return errors


def main() -> int:
    pilot, validation = build()
    errors = validate(pilot, validation)
    out = {
        "schema": "p3c-v34-u-pilot-packet-v1",
        "pilot_only": True,
        "not_gold": True,
        "effective": False,
        "note": ("Isolated U-class central-absent-number pilot; must not be merged "
                 "with v3.4 provisional AI gold. U-class hard negatives must be built "
                 "separately before any v3.5 packet."),
        "counts": validation["counts"],
        "claims": pilot,
    }
    (U_DIR / "u_pilot_packet.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    (U_DIR / "u_validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps({"counts": validation["counts"],
                      "distinct_slugs": validation["distinct_slugs"],
                      "errors": errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
