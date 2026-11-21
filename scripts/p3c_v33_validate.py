"""Offline validator for the P3c held-out v3.3 packet.

Checks the frozen contract in docs/evaluation/p3c_heldout_v33/BUILD_SPEC_V33.md:
counts and hardcase quotas, schema, verbatim spans against the extracted paper
text, three-way claim/evidence dedup, blind-sheet leakage, figure/table
inventory, prompt freeze, seeds shape.

Usage:
    python scripts/p3c_v33_validate.py            # exit 0 = all checks pass
    python scripts/p3c_v33_validate.py --report out.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import string
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
V33 = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v33"

REQUIRED_FIELDS = (
    "claim_id",
    "claim_text",
    "evidence_id",
    "evidence_text",
    "evidence_kind",
    "source_title",
    "source_local_path",
    "source_excerpt",
    "char_start",
    "char_end",
    "report_index",
    "report_mode",
    "run_id",
    "task_id",
    "layer",
    "slice",
    "hardcase_type",
    "is_control_pair",
    "derived_from_claim_id",
    "context_before",
    "context_sentence",
    "context_after",
    "context_missing",
    "invalidating_note_field",
    "verbatim",
    "identity_reason",
    "minority_candidate",
    "risk_score",
    "risk_tags",
)

HARDCASE_QUOTA = {
    "scope_widen": 10,
    "alias_swap": 6,
    "alias_control": 4,
    "number_swap": 8,
    "caption_or_mechanism": 6,
    "trade_off_or_condition": 6,
}

BLIND_COLUMNS = [
    "claim_id",
    "layer",
    "mode",
    "claim_text",
    "source_title",
    "evidence_text",
    "context_before",
    "context_sentence",
    "context_after",
    "risk_tags",
    "label",
    "notes",
]
FORBIDDEN_BLIND_COLUMNS = {
    "slice",
    "hardcase_type",
    "is_control_pair",
    "derived_from_claim_id",
    "minority_candidate",
    "expected_label",
    "candidate_label",
    "user_label",
    "gold",
}

OLD_PACKETS = {
    "dev83": REPO_ROOT / "docs" / "evaluation" / "p3c_expand" / "packet.json",
    "heldout_v2": REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v2" / "packet.json",
    "heldout_v32": REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v3" / "packet.json",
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


def load_packet(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default=str(V33 / "qa_report_v33.json"))
    args = ap.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {}

    def fail(msg: str) -> None:
        errors.append(msg)

    packet_path = V33 / "packet.json"
    if not packet_path.exists():
        print(f"FAIL missing packet: {packet_path}")
        return 2
    packet = load_packet(packet_path)
    claims = packet.get("claims") or []
    fig = packet.get("figure_table") or []
    stats["n_claims"] = len(claims)
    stats["n_figure_table"] = len(fig)

    # ---- counts -------------------------------------------------------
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

    # ---- schema + ids -------------------------------------------------
    seen_ids: set[str] = set()
    seen_ev: set[str] = set()
    id_re = re.compile(r"^v33:[vnh]:[a-z0-9_\-]+:\d{2}$")
    per_slug_index: dict[tuple[str, str], list[int]] = {}
    for c in claims:
        cid = str(c.get("claim_id", ""))
        if not id_re.match(cid):
            fail(f"bad claim_id format: {cid}")
        if cid in seen_ids:
            fail(f"duplicate claim_id: {cid}")
        seen_ids.add(cid)
        eid = str(c.get("evidence_id", ""))
        if not eid.startswith("e_v33_"):
            fail(f"evidence_id not in e_v33_ namespace: {cid} {eid}")
        if eid in seen_ev:
            fail(f"duplicate evidence_id: {eid}")
        seen_ev.add(eid)
        missing = [f for f in REQUIRED_FIELDS if f not in c]
        if missing:
            fail(f"{cid} missing fields {missing}")
        per_slug_index.setdefault((str(c.get("task_id")), str(c.get("layer"))), []).append(
            int(c.get("report_index", -1))
        )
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
        if c.get("hardcase_type") in {"alias_swap", "number_swap"} and not c.get(
            "derived_from_claim_id"
        ):
            fail(f"{cid} {c.get('hardcase_type')} missing derived_from_claim_id")
    # report_index: per-layer contiguous run is required; layers may share numbers
    # (a packet has no single "report", so cross-layer collisions are legal).
    for (slug, _layer), idxs in per_slug_index.items():
        if sorted(idxs) != list(range(min(idxs), max(idxs) + 1)):
            fail(f"report_index not continuous for {(slug, _layer)}: {sorted(idxs)}")

    # ---- verbatim spans + excerpt ------------------------------------
    seeds_path = V33 / "seeds_v33.json"
    if not seeds_path.exists():
        fail("missing seeds_v33.json")
        seeds_raw: Any = []
    else:
        seeds_raw = json.loads(seeds_path.read_text(encoding="utf-8"))
    if isinstance(seeds_raw, dict) and "seeds" in seeds_raw:
        seeds_raw = seeds_raw["seeds"] or []
    if isinstance(seeds_raw, list):
        seeds_by_slug = {str(s.get("slug")): s for s in seeds_raw}
        seeds = seeds_by_slug
        seeds_count = len(seeds_raw)
    else:  # legacy dict form keyed by slug
        seeds = dict(seeds_raw)
        seeds_count = len(seeds)
    slugs = set(seeds)
    text_cache: dict[str, str] = {}
    excerpt_mismatch = 0
    for c in claims:
        slug = str(c.get("task_id"))
        if slugs and slug not in slugs:
            fail(f"{c.get('claim_id')}: unknown slug {slug}")
            continue
        text_path = REPO_ROOT / str(c.get("source_local_path"))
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
        # tolerate trailing-dot truncation differences (same 900-char core)
        if got[:900] != want[:900] and got.rstrip(".") != want[:900].rstrip("."):
            excerpt_mismatch += 1
            if excerpt_mismatch <= 5:
                fail(f"{c.get('claim_id')}: source_excerpt does not match window rule")
        cs = c.get("context_sentence")
        if cs and str(cs) not in text:
            fail(f"{c.get('claim_id')}: context_sentence not verbatim in text")
        if c.get("layer") == "V" and normalize(c.get("claim_text")) != normalize(ev):
            fail(f"{c.get('claim_id')}: V claim_text is not verbatim-equal to evidence")
        if len(str(c.get("claim_text", "")).split()) < 12 and c.get("layer") == "V":
            fail(f"{c.get('claim_id')}: V claim under 12 words")
    stats["text_files_checked"] = len(text_cache)

    # ---- three-way dedup ---------------------------------------------
    old_claim_norms: dict[str, set[str]] = {}
    old_evidence_norms: dict[str, set[str]] = {}
    for name, path in OLD_PACKETS.items():
        if not path.exists():
            warnings.append(f"old packet missing: {name} {path}")
            continue
        old = load_packet(path).get("claims") or []
        old_claim_norms[name] = {normalize(c.get("claim_text")) for c in old if c.get("claim_text")}
        old_evidence_norms[name] = {
            normalize(c.get("evidence_text")) for c in old if c.get("evidence_text")
        }
    collided_claims: list[dict[str, Any]] = []
    collided_evidence: list[dict[str, Any]] = []
    for c in claims:
        n_claim = normalize(c.get("claim_text"))
        n_ev = normalize(c.get("evidence_text"))
        for name in old_claim_norms:
            if n_claim in old_claim_norms[name]:
                collided_claims.append({"claim_id": c.get("claim_id"), "packet": name})
            if n_ev in old_evidence_norms[name]:
                collided_evidence.append({"claim_id": c.get("claim_id"), "packet": name})
    stats["claim_overlaps"] = len(collided_claims)
    stats["evidence_overlaps"] = len(collided_evidence)
    if collided_claims:
        fail(f"{len(collided_claims)} claim_text overlaps vs old packets")
    if collided_evidence:
        fail(f"{len(collided_evidence)} evidence_text overlaps vs old packets")
    in_packet_claims = Counter(normalize(c.get("claim_text")) for c in claims)
    dup_in_packet = [k for k, v in in_packet_claims.items() if v > 1 and k]
    if dup_in_packet:
        fail(f"{len(dup_in_packet)} duplicate claim_text within packet")

    # ---- blind sheet --------------------------------------------------
    blind_path = V33 / "annotation_sheet_n_v33.csv"
    if not blind_path.exists():
        fail("missing annotation_sheet_n_v33.csv")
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
            if (r.get("layer") or "") != "N":
                fail(f"blind row layer != N at {r.get('claim_id')}")
        packet_order = [str(c.get("claim_id")) for c in claims if c.get("layer") == "N"]
        if [str(r.get("claim_id")) for r in rows] == packet_order:
            fail("blind sheet is in packet order; must be shuffled")
        stats["blind_rows"] = len(rows)

    # ---- figure/table -------------------------------------------------
    for item in fig:
        if item.get("claim_text") is not None:
            fail(f"figure_table item {item.get('claim_id')} claim_text not null")
        shot = item.get("screenshot") or item.get("screenshot_path")
        if not shot:
            fail(f"figure_table item {item.get('claim_id')} missing screenshot")
        elif not (REPO_ROOT / str(shot)).exists():
            fail(f"figure_table screenshot missing on disk: {shot}")

    # ---- seeds --------------------------------------------------------
    if seeds:
        if seeds_count != 12:
            warnings.append(f"seeds count {seeds_count} (target 12)")
        has_abbrev = [s for s in seeds.values() if s.get("title_contains_abbrev")]
        no_abbrev = [s for s in seeds.values() if s.get("title_contains_abbrev") is False]
        stats["seeds"] = {"total": seeds_count, "with_abbrev": len(has_abbrev), "without_abbrev": len(no_abbrev)}
        if len(has_abbrev) < 5:
            fail(f"seeds with abbrev in title {len(has_abbrev)} < 5")
        if len(no_abbrev) < 4:
            fail(f"seeds without abbrev in title {len(no_abbrev)} < 4")
        shas = [s.get("pdf_sha256") for s in seeds.values()]
        if len(set(shas)) != len(shas):
            fail("duplicate pdf sha256 among seeds")
        for s in seeds.values():
            if s.get("title_contains_abbrev") is False:
                for c in claims:
                    if c.get("task_id") == s.get("slug") and c.get("hardcase_type") == "alias_control":
                        pass
        for c in claims:
            if c.get("hardcase_type") == "alias_control":
                meta = seeds.get(str(c.get("task_id"))) or {}
                if meta.get("title_contains_abbrev") is not False:
                    fail(f"alias_control on paper whose title contains abbrev: {c.get('claim_id')}")
            if c.get("hardcase_type") == "alias_swap":
                meta = seeds.get(str(c.get("task_id"))) or {}
                if meta.get("title_contains_abbrev") is not True:
                    fail(f"alias_swap on paper whose title lacks abbrev: {c.get('claim_id')}")

    # ---- prompt freeze ------------------------------------------------
    frozen_path = V33 / "prompt_v5_frozen.json"
    if not frozen_path.exists():
        fail("missing prompt_v5_frozen.json")
    else:
        frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
        sha = frozen.get("prompt_sha256")
        stats["prompt_sha256"] = sha
        if sha != "434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591":
            fail(f"prompt freeze sha {sha} != recorded 434aee46...")
        if frozen.get("char_count") != 14864:
            fail(f"prompt freeze char_count {frozen.get('char_count')} != 14864")
        try:
            sys.path.insert(0, str(REPO_ROOT / "scripts"))
            import run_citation_judge_api as judge_mod  # noqa: WPS433

            live = hashlib.sha256(judge_mod.STRICT_A_V5_PROMPT.encode("utf-8")).hexdigest()
            if live != sha:
                fail("live strict-a-v5 prompt differs from frozen sha")
        except Exception as exc:  # pragma: no cover - reported, not fatal
            warnings.append(f"could not import live prompt for comparison: {exc}")

    # ---- packet-level metadata ---------------------------------------
    schema = str(packet.get("schema", ""))
    stats["schema"] = schema
    if "v3.3" not in schema:
        fail(f"packet schema does not declare v3.3: {schema}")
    packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()
    stats["packet_sha256"] = packet_sha

    report = {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": stats,
        "collided_claims": collided_claims[:10],
        "collided_evidence": collided_evidence[:10],
    }
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "errors": errors[:12], "warnings": warnings[:8], **stats},
                     ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
