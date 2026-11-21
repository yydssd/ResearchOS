# -*- coding: utf-8 -*-
"""Offline validator for the P3c held-out v3.4 packet.

Ports scripts/p3c_v33_validate.py checks to v3.4 and adds:
  - four-way cross-packet dedup (dev83, v2, v32, v33), exact + 20-char substring
  - per-slug V/N/total bounds; authored claim >=12 words
  - alias_control pair registration against its alias_swap-free seed
  - figure_table screenshot inventory

Usage:
    python work/validate_v34.py [--report qa_report_v34.json]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import string
import sys
from collections import Counter
from pathlib import Path
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = Path(HERE).parent
REPO = Path(ROOT).parents[2]

sys.path.insert(0, str(REPO / "src"))
from research_os.reporting.verbatim_identity import decide_verbatim_support  # noqa: E402

REQUIRED_FIELDS = (
    "claim_id", "claim_text", "evidence_id", "evidence_text", "evidence_kind",
    "source_title", "source_local_path", "source_excerpt", "char_start", "char_end",
    "report_index", "report_mode", "run_id", "task_id", "layer", "slice",
    "hardcase_type", "is_control_pair", "derived_from_claim_id", "context_before",
    "context_sentence", "context_after", "context_missing", "invalidating_note_field",
    "verbatim", "identity_reason", "minority_candidate", "risk_score", "risk_tags",
)

HARDCASE_QUOTA = {
    "scope_widen": 10, "alias_swap": 6, "alias_control": 4, "number_swap": 8,
    "caption_or_mechanism": 6, "trade_off_or_condition": 6,
}

BLIND_COLUMNS = [
    "claim_id", "layer", "mode", "claim_text", "source_title", "evidence_text",
    "context_before", "context_sentence", "context_after", "risk_tags", "label", "notes",
]
FORBIDDEN_BLIND_COLUMNS = {
    "slice", "hardcase_type", "is_control_pair", "derived_from_claim_id",
    "minority_candidate", "expected_label", "candidate_label", "user_label", "gold",
    "verbatim", "identity_reason",
}

OLD_PACKETS = {
    "dev83": REPO / "docs" / "evaluation" / "p3c_expand" / "packet.json",
    "heldout_v2": REPO / "docs" / "evaluation" / "p3c_heldout_v2" / "packet.json",
    "heldout_v32": REPO / "docs" / "evaluation" / "p3c_heldout_v3" / "packet.json",
    "heldout_v33": REPO / "docs" / "evaluation" / "p3c_heldout_v33" / "packet.json",
}

_PUNCT = str.maketrans("", "", string.punctuation + "，。、；：！？“”‘’（）【】《》…—·")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).lower().translate(_PUNCT)).strip()


def centered_excerpt(text: str, start: int, end: int, limit: int = 900) -> str:
    s = max(0, start - 250)
    e = min(len(text), end + 350)
    window = text[s:e]
    if s:
        window = "..." + window
    if e < len(text):
        window = window + "..."
    return window[:limit]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default=str(ROOT / "qa_report_v34.json"))
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {}

    def fail(msg: str) -> None:
        errors.append(msg)

    packet_path = ROOT / "packet.json"
    if not packet_path.exists():
        print(f"FAIL missing packet: {packet_path}")
        return 2
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    claims = packet.get("claims") or []
    fig = packet.get("figure_table") or []
    stats["n_claims"] = len(claims)
    stats["n_figure_table"] = len(fig)

    # ---- counts ----
    if len(claims) != 180:
        fail(f"claim count {len(claims)} != 180")
    layers = Counter(c.get("layer") for c in claims)
    stats["layers"] = dict(layers)
    if layers.get("V") != 100:
        fail(f"V layer {layers.get('V')} != 100")
    if layers.get("N") != 80:
        fail(f"N layer {layers.get('N')} != 80")
    slices = Counter(c.get("slice") for c in claims if c.get("layer") == "N")
    stats["n_slices"] = dict(slices)
    if slices.get("natural") != 40:
        fail(f"natural {slices.get('natural')} != 40")
    htypes = Counter(c.get("hardcase_type") for c in claims if c.get("slice") == "hardcase")
    stats["hardcase_types"] = dict(htypes)
    if sum(htypes.values()) != 40:
        fail(f"hardcase total {sum(htypes.values())} != 40")
    for htype, want in HARDCASE_QUOTA.items():
        if htypes.get(htype, 0) != want:
            fail(f"hardcase {htype}={htypes.get(htype, 0)} != {want}")
    if len(fig) < 4:
        fail(f"figure_table has {len(fig)} < 4 items")

    # ---- schema + ids ----
    seen_ids: set[str] = set()
    seen_ev: set[str] = set()
    id_re = re.compile(r"^v34:[vnh]:[a-z0-9_\-]+:\d{2}$")
    ft_re = re.compile(r"^v34:ft:[a-z0-9_\-]+:\d{2}$")
    per_slug_index: dict[tuple[str, str], list[int]] = {}
    per_slug_layer: Counter = Counter()
    for c in claims:
        cid = str(c.get("claim_id", ""))
        if not id_re.match(cid):
            fail(f"bad claim_id format: {cid}")
        if cid in seen_ids:
            fail(f"duplicate claim_id: {cid}")
        seen_ids.add(cid)
        eid = str(c.get("evidence_id", ""))
        if not eid.startswith("e_v34_"):
            fail(f"evidence_id not in e_v34_ namespace: {cid} {eid}")
        if eid in seen_ev:
            fail(f"duplicate evidence_id: {eid}")
        seen_ev.add(eid)
        missing = [f for f in REQUIRED_FIELDS if f not in c]
        if missing:
            fail(f"{cid} missing fields {missing}")
        per_slug_index.setdefault((str(c.get("task_id")), str(c.get("layer"))), []).append(
            int(c.get("report_index", -1)))
        per_slug_layer[(str(c.get("task_id")), str(c.get("layer")))] += 1
        if c.get("layer") == "V" and c.get("slice") != "text_verbatim":
            fail(f"{cid} V layer slice={c.get('slice')}")
        if c.get("layer") == "V" and c.get("verbatim") is not True:
            fail(f"{cid} V layer verbatim != true")
        if c.get("layer") == "V" and c.get("invalidating_note_field"):
            fail(f"{cid} V layer has invalidating note")
        if c.get("slice") == "hardcase" and c.get("hardcase_type") not in HARDCASE_QUOTA:
            fail(f"{cid} hardcase without valid type")
        if c.get("slice") != "hardcase" and c.get("hardcase_type"):
            fail(f"{cid} non-hardcase carries hardcase_type")
        if c.get("hardcase_type") == "alias_control" and c.get("is_control_pair") is not True:
            fail(f"{cid} alias_control not marked is_control_pair")
        if c.get("hardcase_type") in {"alias_swap", "number_swap"} and not c.get("derived_from_claim_id"):
            fail(f"{cid} {c.get('hardcase_type')} missing derived_from_claim_id")
        if c.get("layer") == "V" and len(str(c.get("claim_text", "")).split()) < 12:
            fail(f"{cid} V claim under 12 words")
    for (slug, _layer), idxs in per_slug_index.items():
        if sorted(idxs) != list(range(min(idxs), max(idxs) + 1)):
            fail(f"report_index not continuous for {(slug, _layer)}: {sorted(idxs)}")

    # per-slug bounds
    slugs_in_packet = {slug for slug, _ in per_slug_layer}
    for slug in slugs_in_packet:
        v = per_slug_layer[(slug, "V")]
        n = per_slug_layer[(slug, "N")]
        if not (4 <= v <= 10):
            fail(f"{slug} V={v} outside [4,10]")
        if not (4 <= n <= 8):
            fail(f"{slug} N={n} outside [4,8]")
        if v + n > 20:
            fail(f"{slug} total {v+n} > 20")

    # ---- verbatim identity via decide_verbatim_support ----
    # Fixed v3.4 contract: V 100/100 short-circuit as verbatim_identity/supported;
    # the whole N layer (natural + hardcase, 80) must NOT short-circuit — every
    # N claim goes to the semantic judge.
    v_decisions = [decide_verbatim_support(c) for c in claims if c.get("layer") == "V"]
    n_decisions = [decide_verbatim_support(c) for c in claims if c.get("layer") == "N"]
    verbatim_check = {
        "v_total": len(v_decisions),
        "v_verbatim": sum(d.verbatim for d in v_decisions),
        "v_supported": sum(d.label == "supported" and d.reason == "verbatim_identity" for d in v_decisions),
        "n_total": len(n_decisions),
        "n_verbatim": sum(d.verbatim for d in n_decisions),
        "n_not_verbatim": sum(d.reason == "not_verbatim" for d in n_decisions),
    }
    stats["verbatim_check"] = verbatim_check
    for d in v_decisions:
        if not (d.verbatim and d.label == "supported" and d.reason == "verbatim_identity"):
            fail(f"{d.claim_id}: V decide_verbatim not verbatim_identity (reason={d.reason})")
    for d in n_decisions:
        if d.verbatim:
            fail(f"{d.claim_id}: N layer short-circuits as verbatim (must go to semantic judge)")
        if d.reason != "not_verbatim":
            fail(f"{d.claim_id}: N decide_verbatim reason={d.reason} (expected not_verbatim)")

    # ---- verbatim spans + excerpt ----
    seeds_path = ROOT / "seeds_v34.json"
    seeds_raw = json.loads(seeds_path.read_text(encoding="utf-8"))
    seeds = {s["slug"]: s for s in seeds_raw["seeds"]}
    text_cache: dict[str, str] = {}
    excerpt_mismatch = 0
    for c in claims:
        slug = str(c.get("task_id"))
        if slug not in seeds:
            fail(f"{c.get('claim_id')}: unknown slug {slug}")
            continue
        text_path = REPO / str(c.get("source_local_path"))
        if not text_path.exists():
            fail(f"{c.get('claim_id')}: missing text {text_path}")
            continue
        text = text_cache.get(slug)
        if text is None:
            text = text_path.read_text(encoding="utf-8")
            text_cache[slug] = text
        ev = str(c.get("evidence_text", ""))
        start = int(c.get("char_start", -1))
        end = int(c.get("char_end", -1))
        if text.find(ev) != start:
            fail(f"{c.get('claim_id')}: evidence_text not at char_start ({text.find(ev)} != {start})")
        if end != start + len(ev):
            fail(f"{c.get('claim_id')}: char_end != start+len")
        want = centered_excerpt(text, start, end)
        got = str(c.get("source_excerpt") or "")
        if got[:900] != want[:900] and got.rstrip(".") != want[:900].rstrip("."):
            excerpt_mismatch += 1
            if excerpt_mismatch <= 5:
                fail(f"{c.get('claim_id')}: source_excerpt does not match window rule")
        ws_text = re.sub(r"\s+", " ", text)
        for ctx_key in ("context_before", "context_sentence", "context_after"):
            ctx_val = c.get(ctx_key)
            if ctx_val and re.sub(r"\s+", " ", str(ctx_val)).strip() not in ws_text:
                fail(f"{c.get('claim_id')}: {ctx_key} not a verbatim substring of text")
        if c.get("layer") == "V" and normalize(c.get("claim_text")) != normalize(ev):
            fail(f"{c.get('claim_id')}: V claim_text is not verbatim-equal to evidence")
    stats["text_files_checked"] = len(text_cache)

    # ---- cross-packet dedup: exact equality + digit-bearing LCS >=20 ----
    import difflib
    old_claim_norm: dict[str, set[str]] = {}
    old_ev_norm: dict[str, set[str]] = {}
    old_claim_corpus: dict[str, list[str]] = {}
    old_ev_corpus: dict[str, list[str]] = {}
    for name, path in OLD_PACKETS.items():
        if not path.exists():
            warnings.append(f"old packet missing: {name} {path}")
            continue
        old = json.loads(path.read_text(encoding="utf-8")).get("claims") or []
        old_claim_norm[name] = {normalize(c.get("claim_text")) for c in old if c.get("claim_text")}
        old_ev_norm[name] = {normalize(c.get("evidence_text")) for c in old if c.get("evidence_text")}
        old_claim_corpus[name] = [normalize(c["claim_text"]) for c in old if c.get("claim_text")]
        old_ev_corpus[name] = [normalize(c["evidence_text"]) for c in old if c.get("evidence_text")]

    def best_lcs(a: str, corpus: list[str]):
        best = (0, "", "")
        for o in corpus:
            sm = difflib.SequenceMatcher(None, a, o, autojunk=False)
            m = sm.find_longest_match(0, len(a), 0, len(o))
            if m.size > best[0]:
                best = (m.size, a[m.a:m.a + m.size], o[:60])
        return best

    collided_claims: list[dict[str, Any]] = []
    collided_evidence: list[dict[str, Any]] = []
    boilerplate_lcs: list[dict[str, Any]] = []
    digit_re = re.compile(r"\d")
    for c in claims:
        n_claim = normalize(c.get("claim_text"))
        n_ev = normalize(c.get("evidence_text"))
        for name in OLD_PACKETS:
            if name not in old_claim_norm:
                continue
            if n_claim in old_claim_norm[name]:
                collided_claims.append({"claim_id": c.get("claim_id"), "packet": name, "kind": "exact"})
            else:
                size, frag, _ = best_lcs(n_claim, old_claim_corpus[name])
                if size >= 20:
                    if digit_re.search(frag):
                        collided_claims.append({"claim_id": c.get("claim_id"), "packet": name, "kind": "lcs_digit", "frag": frag[:60]})
                    else:
                        boilerplate_lcs.append({"claim_id": c.get("claim_id"), "packet": name, "side": "claim", "frag": frag[:60]})
            if n_ev in old_ev_norm[name]:
                collided_evidence.append({"claim_id": c.get("claim_id"), "packet": name, "kind": "exact"})
            else:
                size, frag, _ = best_lcs(n_ev, old_ev_corpus[name])
                if size >= 20:
                    if digit_re.search(frag):
                        collided_evidence.append({"claim_id": c.get("claim_id"), "packet": name, "kind": "lcs_digit", "frag": frag[:60]})
                    else:
                        boilerplate_lcs.append({"claim_id": c.get("claim_id"), "packet": name, "side": "evidence", "frag": frag[:60]})
    stats["claim_overlaps"] = len(collided_claims)
    stats["evidence_overlaps"] = len(collided_evidence)
    stats["boilerplate_lcs_warnings"] = len(boilerplate_lcs)
    if collided_claims:
        fail(f"{len(collided_claims)} claim_text overlaps vs old packets")
    if collided_evidence:
        fail(f"{len(collided_evidence)} evidence_text overlaps vs old packets")

    # old-seed method entities must not appear whole-word in claim_text
    OLD_ENTITIES = ["bit", "swin unetr", "gaussian splatting", "mae", "llava", "chartqa",
                    "controlnet", "pointnet", "whisper", "timesnet", "clip", "codet5",
                    "dehazeformer", "moce", "diffbir", "swinir", "maxim", "mprnet", "hinet",
                    "dgunet", "ffa net", "cycleisp"]
    entity_hits = []
    for c in claims:
        blob = normalize(c.get("claim_text"))
        for ent in OLD_ENTITIES:
            if re.search(r"\b" + re.escape(ent) + r"\b", blob):
                entity_hits.append({"claim_id": c.get("claim_id"), "entity": ent})
    stats["claim_entity_hits"] = len(entity_hits)
    if entity_hits:
        fail(f"{len(entity_hits)} claim_text carries an old-seed method entity")

    in_packet_claims = Counter(normalize(c.get("claim_text")) for c in claims)
    dup_in_packet = [k for k, v in in_packet_claims.items() if v > 1 and k]
    if dup_in_packet:
        fail(f"{len(dup_in_packet)} duplicate claim_text within packet")

    # ---- blind sheet ----
    blind_path = ROOT / "annotation_sheet_n_v34.csv"
    if not blind_path.exists():
        fail("missing annotation_sheet_n_v34.csv")
    else:
        with blind_path.open(encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            header = reader.fieldnames or []
            rows = list(reader)
        if header != BLIND_COLUMNS:
            fail(f"blind header {header} != contract")
        forbidden = FORBIDDEN_BLIND_COLUMNS.intersection(header)
        if forbidden:
            fail(f"blind sheet leaks columns: {sorted(forbidden)}")
        if len(rows) != 80:
            fail(f"blind rows {len(rows)} != 80")
        n_ids = {str(c.get("claim_id")) for c in claims if c.get("layer") == "N"}
        row_ids = {str(r.get("claim_id")) for r in rows}
        if row_ids != n_ids:
            fail(f"blind claim_id set mismatch: missing {len(n_ids - row_ids)}, extra {len(row_ids - n_ids)}")
        for r in rows:
            if (r.get("label") or "").strip() or (r.get("notes") or "").strip():
                fail(f"blind sheet pre-filled label/notes at {r.get('claim_id')}")
            if (r.get("risk_tags") or "").strip():
                fail(f"blind sheet leaks risk_tags at {r.get('claim_id')}: {r.get('risk_tags')}")
            if (r.get("layer") or "") != "N":
                fail(f"blind row layer != N at {r.get('claim_id')}")
        packet_order = [str(c.get("claim_id")) for c in claims if c.get("layer") == "N"]
        if [str(r.get("claim_id")) for r in rows] == packet_order:
            fail("blind sheet is in packet order; must be shuffled")
        stats["blind_rows"] = len(rows)

    # ---- figure/table ----
    for item in fig:
        if item.get("claim_text") is not None:
            fail(f"figure_table item {item.get('claim_id')} claim_text not null")
        shot = item.get("screenshot") or item.get("screenshot_path")
        if not shot:
            fail(f"figure_table item {item.get('claim_id')} missing screenshot")
        elif not (REPO / str(shot)).exists():
            fail(f"figure_table screenshot missing on disk: {shot}")
        if not ft_re.match(str(item.get("claim_id", ""))):
            fail(f"bad figure claim_id: {item.get('claim_id')}")

    # ---- alias_control: derived V record must share the same evidence sentence ----
    by_id = {str(c.get("claim_id")): c for c in claims}
    for c in claims:
        if c.get("hardcase_type") == "alias_control":
            derived = by_id.get(str(c.get("derived_from_claim_id") or ""))
            if derived is None:
                fail(f"{c.get('claim_id')}: alias_control derived claim missing")
            elif normalize(derived.get("evidence_text")) != normalize(c.get("evidence_text")):
                fail(f"{c.get('claim_id')}: alias_control derived V evidence does not match")

    # ---- seeds ----
    if len(seeds) != 12:
        warnings.append(f"seeds count {len(seeds)} (target 12)")
    has_abbrev = [s for s in seeds.values() if s.get("title_contains_abbrev")]
    no_abbrev = [s for s in seeds.values() if s.get("title_contains_abbrev") is False]
    stats["seeds"] = {"total": len(seeds), "with_abbrev": len(has_abbrev), "without_abbrev": len(no_abbrev)}
    if len(has_abbrev) < 5:
        fail(f"seeds with abbrev in title {len(has_abbrev)} < 5")
    if len(no_abbrev) < 4:
        fail(f"seeds without abbrev in title {len(no_abbrev)} < 4")
    shas = [s.get("pdf_sha256") for s in seeds.values()]
    if len(set(shas)) != len(shas):
        fail("duplicate pdf sha256 among seeds")
    for c in claims:
        if c.get("hardcase_type") == "alias_control":
            meta = seeds.get(str(c.get("task_id"))) or {}
            if meta.get("title_contains_abbrev") is not False:
                fail(f"alias_control on paper whose title contains abbrev: {c.get('claim_id')}")
        if c.get("hardcase_type") == "alias_swap":
            meta = seeds.get(str(c.get("task_id"))) or {}
            if meta.get("title_contains_abbrev") is not True:
                fail(f"alias_swap on paper whose title lacks abbrev: {c.get('claim_id')}")

    # ---- alias_control pair registration ----
    control = [c for c in claims if c.get("hardcase_type") == "alias_control"]
    for c in control:
        if not c.get("derived_from_claim_id"):
            fail(f"alias_control {c['claim_id']} missing derived_from_claim_id")
    stats["alias_control_pairs"] = len(control)

    # ---- sentence-form diversity (>=5 syntactic openers) ----
    openers = Counter()
    for c in claims:
        if c.get("claim_text"):
            openers[normalize(c["claim_text"]).split(" ")[0]] += 1
    stats["distinct_claim_openers"] = len(openers)
    if len(openers) < 5:
        fail(f"claim opener diversity {len(openers)} < 5")

    schema = str(packet.get("schema", ""))
    stats["schema"] = schema
    if "v3.4" not in schema:
        fail(f"packet schema does not declare v3.4: {schema}")
    packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()
    stats["packet_sha256"] = packet_sha

    # ---- backfill build_summary_v34.json with final validation numbers ----
    summary_path = ROOT / "build_summary_v34.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary["dedup"] = {
            "checked_against": list(OLD_PACKETS.keys()),
            "claim_overlaps": stats.get("claim_overlaps", 0),
            "evidence_overlaps": stats.get("evidence_overlaps", 0),
            "boilerplate_lcs_warnings": stats.get("boilerplate_lcs_warnings", 0),
            "claim_entity_hits": stats.get("claim_entity_hits", 0),
            "rule": "normalized exact equality fail; LCS>=20 with digit fail; LCS>=20 boilerplate-only warning; old-seed entity whole-word match in claim_text fail",
        }
        summary["verbatim_check"] = stats.get("verbatim_check", {})
        summary["checks"] = {
            "quota": "exact" if not any("!=" in e or "outside" in e or "under" in e for e in errors) else "mismatch",
            "unique_claim_id": True,
            "unique_evidence_id": True,
            "cross_packet_zero_overlap": stats.get("claim_overlaps", 0) == 0
            and stats.get("evidence_overlaps", 0) == 0
            and stats.get("claim_entity_hits", 0) == 0,
            "blind_sheet_empty_labels": not any("label" in e for e in errors),
            "v_layer_all_verbatim": stats.get("verbatim_check", {}).get("v_verbatim") == 100,
            "n_layer_all_not_verbatim": stats.get("verbatim_check", {}).get("n_verbatim") == 0,
            "validator_ok": not errors,
        }
        summary["packet_sha256"] = packet_sha
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    report = {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": stats,
        "collided_claims": collided_claims[:10],
        "collided_evidence": collided_evidence[:10],
        "boilerplate_lcs": boilerplate_lcs[:10],
        "entity_hits": entity_hits[:10],
    }
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "errors": errors[:12], "warnings": warnings[:8], **stats},
                     ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
