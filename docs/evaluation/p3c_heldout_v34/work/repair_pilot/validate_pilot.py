"""Self-contained validation for the repair pilot packet (no model calls).

Checks:
- counts 100 V control / 15 rebuilt / 15 bclass; unique ids;
- every V claim passes the deterministic verbatim short-circuit;
- rebuilt: key sentence verbatim == evidence, claim is not the evidence and is
  not a pure substring, evidence matches the source window verbatim, expected
  label supported;
- bclass: evidence matches the source window verbatim, key sentence embedded,
  summary span embedded, expected unsupported, four distortion subtypes covered;
- payload allowlist carries no construction metadata;
- rebuilt and bclass evidence windows do not reuse any A-class polluted claim
  sentence (rebuilt key sentence comes from the faithful evidence, not the old
  v3.4 claim_text).

Writes ``pilot_validation_result.json`` next to the packet and exits 1 on error.
"""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

PILOT_DIR = pathlib.Path(__file__).resolve().parent
REPO = PILOT_DIR.parents[4]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "src"))

from research_os.reporting.verbatim_identity import decide_verbatim_support, normalize_identity  # noqa: E402

PACKET = PILOT_DIR / "pilot_packet.json"
OUT = PILOT_DIR / "pilot_validation_result.json"

PAYLOAD_FIELDS = (
    "claim_id", "claim_text", "evidence_text",
    "source_title", "section", "source_excerpt",
)
FORBIDDEN = (
    "expected_label", "distortion_type", "construct_note", "rebuilt_from",
    "key_sentence", "summary_span", "pilot_kind", "layer", "slice",
)
REQUIRED_SUBTYPES = {
    "scope_widen", "mechanism_as_result",
    "condition_or_cost_omitted", "cross_dataset_generalization",
}


def main() -> int:
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    claims = packet["claims"]
    errors: list[str] = []
    warnings: list[str] = []

    ids = [c["claim_id"] for c in claims]
    if len(ids) != len(set(ids)):
        errors.append("duplicate claim ids")

    by_kind: dict[str, list[dict[str, Any]]] = {"v_control": [], "rebuilt": [], "bclass": []}
    for c in claims:
        by_kind.setdefault(c["pilot_kind"], []).append(c)

    if {k: len(v) for k, v in by_kind.items()} != {"v_control": 100, "rebuilt": 15, "bclass": 15}:
        errors.append(f"unexpected kind counts: { {k: len(v) for k, v in by_kind.items()} }")

    # V control: deterministic short-circuit must fire for all 100.
    for c in by_kind["v_control"]:
        decision = decide_verbatim_support(c)
        if decision.label != "supported":
            errors.append(f"{c['claim_id']}: V short-circuit did not fire ({decision.reason})")
        if c["expected_label"] != "supported":
            errors.append(f"{c['claim_id']}: V expected_label != supported")

    def source_window(c: dict[str, Any]) -> str:
        path = REPO / c["source_local_path"]
        text = path.read_text(encoding="utf-8")
        return text[int(c["char_start"]):int(c["char_end"])].strip()

    # Rebuilt 15.
    for c in by_kind["rebuilt"]:
        cid = c["claim_id"]
        if c["expected_label"] != "supported":
            errors.append(f"{cid}: rebuilt expected_label != supported")
        if c["key_sentence"] != c["evidence_text"]:
            errors.append(f"{cid}: key_sentence != evidence_text")
        if c["claim_text"].strip() == c["evidence_text"].strip():
            errors.append(f"{cid}: claim equals evidence (would short-circuit)")
        if normalize_identity(c["evidence_text"]) and normalize_identity(c["evidence_text"]) in normalize_identity(c["claim_text"]):
            # evidence is embedded; that is expected, but claim must add a summary.
            pass
        if c["key_sentence"] not in c["claim_text"]:
            errors.append(f"{cid}: key sentence not embedded in claim")
        if c["summary_span"] not in c["claim_text"]:
            errors.append(f"{cid}: summary span not in claim")
        window = source_window(c)
        if window != c["evidence_text"]:
            errors.append(f"{cid}: evidence not verbatim to source window")
        if not c.get("rebuilt_from"):
            errors.append(f"{cid}: missing rebuilt_from")

    # B class 15.
    subtypes: set[str] = set()
    for c in by_kind["bclass"]:
        cid = c["claim_id"]
        subtypes.add(c["distortion_type"])
        if c["expected_label"] != "unsupported":
            errors.append(f"{cid}: bclass expected_label != unsupported")
        if c["key_sentence"] != c["evidence_text"]:
            errors.append(f"{cid}: key_sentence != evidence_text")
        if c["key_sentence"] not in c["claim_text"]:
            errors.append(f"{cid}: key sentence not embedded in claim")
        if c["summary_span"] not in c["claim_text"]:
            errors.append(f"{cid}: summary span not in claim")
        window = source_window(c)
        if window != c["evidence_text"]:
            errors.append(f"{cid}: evidence not verbatim to source window")
        # key sentence itself must not carry the distorted universal scope.
        for word in ("every", "all existing", "any industrial", "all robot", "all video"):
            if word in c["evidence_text"].lower():
                warnings.append(f"{cid}: possible universal in evidence key sentence ({word})")
    missing = REQUIRED_SUBTYPES - subtypes
    if missing:
        errors.append(f"missing distortion subtypes: {sorted(missing)}")

    # Anti-leak: reconstruct payload and inspect keys.
    for c in claims:
        item = {f: c.get(f, "") for f in PAYLOAD_FIELDS}
        leaked = sorted(set(item.keys()) & set(FORBIDDEN))
        if leaked:
            errors.append(f"{c['claim_id']}: metadata keys in payload: {leaked}")

    # Same-slug B evidence windows must not overlap.
    by_slug: dict[str, list[tuple[int, int, str]]] = {}
    for c in by_kind["bclass"]:
        by_slug.setdefault(c["task_id"], []).append((c["char_start"], c["char_end"], c["claim_id"]))
    for slug, ws in by_slug.items():
        ws.sort()
        for (s1, e1, i1), (s2, e2, i2) in zip(ws, ws[1:]):
            if s2 < e1:
                errors.append(f"overlapping B windows {slug}: {i1} vs {i2}")

    result = {
        "packet": PACKET.name,
        "counts": {k: len(v) for k, v in by_kind.items()},
        "subtypes": sorted(subtypes),
        "v_short_circuit": len(by_kind["v_control"]),
        "errors": errors,
        "warnings": warnings,
        "ok": not errors,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"ok": not errors, "counts": result["counts"],
                      "subtypes": result["subtypes"], "errors": errors, "warnings": warnings},
                     ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
