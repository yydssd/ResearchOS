"""Tests for the v3.2 probe gold audit helpers."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE = OUT / "probe_v32"


def _load_audit():
    spec = importlib.util.spec_from_file_location("audit_gold_v32", PROBE / "audit_gold_v32.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_v32_probe_has_60_labels_and_new7_matches() -> None:
    rows = list(csv.DictReader((OUT / "annotation_sheet_n_v3.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 60
    labeled = [r for r in rows if r["label"].strip().lower() in {"supported", "partial", "unsupported"}]
    assert len(labeled) == 60
    new7 = list(csv.DictReader((OUT / "annotation_sheet_new7.csv").open(encoding="utf-8-sig")))
    by_new = {r["claim_id"]: r["label"].strip().lower() for r in new7}
    assert len(by_new) == 7
    for cid, label in by_new.items():
        assert next(r["label"].strip().lower() for r in rows if r["claim_id"] == cid) == label


def test_audit_candidates_are_currently_supported_and_evidence_only() -> None:
    audit = _load_audit()
    rows = {r["claim_id"]: r for r in csv.DictReader(
        (OUT / "annotation_sheet_n_v3.csv").open(encoding="utf-8-sig"))}
    assert len(audit.CANDIDATES) == 15
    assert "w3b:n:aioir_012:06" in {c["claim_id"] for c in audit.CANDIDATES}
    for cand in audit.CANDIDATES:
        assert rows[cand["claim_id"]]["label"].strip().lower() == "supported"
        assert cand["proposed"] in {"partial", "unsupported"}
        assert cand["issue"] in {"scope", "number", "entity", "comparison",
                                 "mechanism", "result_absent", "result_strength"}


def test_candidate_correction_drops_hardcase_supported_to_one() -> None:
    audit = _load_audit()
    packet = json.loads((OUT / "packet.json").read_text(encoding="utf-8"))
    rows = {r["claim_id"]: r["label"].strip().lower() for r in csv.DictReader(
        (OUT / "annotation_sheet_n_v3.csv").open(encoding="utf-8-sig"))}
    hard_ids = [c["claim_id"] for c in packet["claims"]
                if c["layer"] == "N" and c.get("slice") == "hardcase"]
    corrected = dict(rows)
    for cand in audit.CANDIDATES:
        corrected[cand["claim_id"]] = cand["proposed"]
    supported = [cid for cid in hard_ids if corrected[cid] == "supported"]
    assert len(hard_ids) == 31
    assert supported == ["w3b:n:aioir_017:04"]


def test_score_helper_is_one_for_perfect_judge() -> None:
    audit = _load_audit()
    gold = {"a": "supported", "b": "partial", "c": "unsupported"}
    ids = list(gold)
    block = audit._score(gold, dict(gold), ids)
    assert block["agreement"]["ratio"] == 1.0
    assert block["supported_specificity"]["ratio"] == 1.0
    assert block["balanced_accuracy"] == 1.0
    for label in ("supported", "partial", "unsupported"):
        assert block["recalls"][label]["recall"] == 1.0
