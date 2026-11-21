"""Structural tests for the P3c held-out v3.4 packet and blind sheet.

Offline checks only: no API calls, no network. They pin the frozen contract
(quotas, V-layer verbatim identity, blind-sheet hygiene, figure/table
inventory, packet/summary fingerprint parity) so a later edit cannot silently
break the fresh packet before labelling.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from research_os.reporting.verbatim_identity import decide_verbatim_support

REPO_ROOT = Path(__file__).resolve().parents[2]
V34 = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v34"
PACKET = V34 / "packet.json"
BLIND = V34 / "annotation_sheet_n_v34.csv"
SUMMARY = V34 / "build_summary_v34.json"
VALIDATOR = V34 / "work" / "validate_v34.py"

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
    "verbatim",
    "identity_reason",
}

pytestmark = pytest.mark.skipif(not PACKET.exists(), reason="v3.4 packet not built yet")


def _packet() -> dict:
    return json.loads(PACKET.read_text(encoding="utf-8"))


def _summary() -> dict:
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_packet_counts_and_hardcase_quota() -> None:
    packet = _packet()
    claims = packet["claims"]
    layers = Counter(c["layer"] for c in claims)
    assert len(claims) == 180
    assert layers == {"V": 100, "N": 80}
    slices = Counter(c["slice"] for c in claims if c["layer"] == "N")
    assert slices["natural"] == 40
    assert slices["hardcase"] == 40
    htypes = Counter(c["hardcase_type"] for c in claims if c["slice"] == "hardcase")
    assert htypes == HARDCASE_QUOTA
    assert len(packet["figure_table"]) == 6


def test_claim_and_evidence_ids_unique() -> None:
    claims = _packet()["claims"]
    assert len({c["claim_id"] for c in claims}) == 180
    assert len({c["evidence_id"] for c in claims}) == 180
    assert all(c["evidence_id"].startswith("e_v34_") for c in claims)
    fig = _packet()["figure_table"]
    assert all(f["evidence_id"].startswith("e_v34_") for f in fig)


def test_v_layer_verbatim_via_decide_verbatim_support() -> None:
    claims = _packet()["claims"]
    v_claims = [c for c in claims if c["layer"] == "V"]
    assert len(v_claims) == 100
    decisions = [decide_verbatim_support(c) for c in v_claims]
    assert all(d.verbatim for d in decisions)
    assert all(d.label == "supported" and d.reason == "verbatim_identity" for d in decisions)


def test_n_layer_all_not_verbatim() -> None:
    # Fixed v3.4 contract: every N claim (natural + hardcase, 80) goes to the
    # semantic judge; none may short-circuit as a verbatim copy of its evidence.
    claims = _packet()["claims"]
    n_claims = [c for c in claims if c["layer"] == "N"]
    assert len(n_claims) == 80
    decisions = [decide_verbatim_support(c) for c in n_claims]
    assert not any(d.verbatim for d in decisions)
    assert all(d.reason == "not_verbatim" for d in decisions)
    # hardcases carry an identifiable defect, so none may short-circuit either
    hardcases = [c for c in claims if c["slice"] == "hardcase"]
    assert all(not decide_verbatim_support(c).verbatim for c in hardcases)


def test_blind_sheet_is_clean_and_shuffled() -> None:
    with BLIND.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames
        rows = list(reader)
    assert header == BLIND_COLUMNS
    assert not FORBIDDEN_BLIND_COLUMNS.intersection(header)
    assert len(rows) == 80
    # no answer hint: labels, notes and risk_tags all empty
    assert all((r["label"] or "").strip() == "" for r in rows)
    assert all((r["notes"] or "").strip() == "" for r in rows)
    assert all((r["risk_tags"] or "").strip() == "" for r in rows)
    assert all((r["layer"] or "") == "N" for r in rows)
    ids = {r["claim_id"] for r in rows}
    n_ids = {c["claim_id"] for c in _packet()["claims"] if c["layer"] == "N"}
    assert ids == n_ids
    packet_order = sorted(n_ids)
    assert [r["claim_id"] for r in rows] != packet_order


def test_packet_and_blind_sha_match_summary() -> None:
    summary = _summary()
    packet_sha = hashlib.sha256(PACKET.read_bytes()).hexdigest()
    blind_sha = hashlib.sha256(BLIND.read_bytes()).hexdigest()
    assert summary["packet_sha256"] == packet_sha
    assert summary["blind_sheet"]["sha256"] == blind_sha
    assert summary["blind_sheet"]["rows"] == 80


def test_figure_table_screenshots_exist() -> None:
    for item in _packet()["figure_table"]:
        assert item["claim_text"] is None
        shot = item.get("screenshot") or item.get("screenshot_path")
        assert shot
        assert (REPO_ROOT / shot).exists()


def test_alias_swap_and_control_placement() -> None:
    seeds_doc = json.loads((V34 / "seeds_v34.json").read_text(encoding="utf-8"))
    seeds = {s["slug"]: s for s in seeds_doc["seeds"]}
    by_id = {c["claim_id"]: c for c in _packet()["claims"]}
    for c in _packet()["claims"]:
        if c["hardcase_type"] == "alias_swap":
            assert seeds[c["task_id"]]["title_contains_abbrev"] is True
            assert c["derived_from_claim_id"]
        if c["hardcase_type"] == "alias_control":
            assert seeds[c["task_id"]]["title_contains_abbrev"] is False
            assert c["is_control_pair"] is True
            assert c["derived_from_claim_id"]
            # control pair's derived V record must share the same evidence sentence
            derived = by_id[c["derived_from_claim_id"]]
            assert derived["evidence_text"] == c["evidence_text"]


def test_validator_script_passes(tmp_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, str(VALIDATOR), "--report", str(tmp_path / "qa_v34.json")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
