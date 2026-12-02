"""Guard tests for the v3.5 human-blind sheet builder (R2 fix, 2026-12-02).

The builder must never silently overwrite the frozen sheet/manifest in docs/:
an idempotent rebuild is allowed, a byte-changing rebuild needs --force, and
created_at is inherited so the timestamp alone cannot cause drift.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "evaluation"
    / "p3c_heldout_v35"
    / "work"
    / "human_blind"
    / "build_human_blind_sheet_v35.py"
)


@pytest.fixture()
def builder(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("hb_builder", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["hb_builder"] = module
    spec.loader.exec_module(module)

    batch = tmp_path / "batch"
    batch.mkdir()
    packet = batch / "packet.json"
    packet.write_text(json.dumps(_fake_packet(), ensure_ascii=False), encoding="utf-8")

    monkeypatch.setattr(module, "BATCH_DIR", batch)
    monkeypatch.setattr(module, "PACKET_PATH", packet)
    monkeypatch.setattr(module, "SHEET_PATH", batch / "human_blind_sheet_v35.csv")
    monkeypatch.setattr(module, "MANIFEST_PATH", batch / "human_blind_manifest_v35.json")
    return module


def _fake_packet() -> dict:
    """80 N claims: 60 natural + 20 hardcase covering every duplicate stratum."""
    claims = []
    for i in range(60):
        claims.append(
            {
                "claim_id": f"n{i:03d}",
                "layer": "N",
                "slice": "natural",
                "claim_text": f"claim {i}",
                "evidence_text": f"evidence {i}",
                "source_title": "paper",
                "section": "p.1",
                "source_excerpt": f"excerpt {i}",
            }
        )
    hardcase_types = (
        ["mechanism_as_result"] * 8
        + ["u_absent_number"] * 4
        + ["alias_control"] * 4
        + ["scope_widen"] * 4
    )
    for i, hardcase_type in enumerate(hardcase_types):
        claims.append(
            {
                "claim_id": f"h{i:03d}",
                "layer": "N",
                "slice": "hardcase",
                "hardcase_type": hardcase_type,
                "claim_text": f"hard claim {i}",
                "evidence_text": f"hard evidence {i}",
                "source_title": "paper",
                "section": "p.2",
                "source_excerpt": f"hard excerpt {i}",
            }
        )
    return {"claims": claims}


def test_first_build_creates_frozen_pair(builder):
    assert builder.build(None) == 0
    assert builder.SHEET_PATH.exists() and builder.MANIFEST_PATH.exists()
    manifest = json.loads(builder.MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["created_at"] == date.today().isoformat()
    assert manifest["total_rows"] == 88


def test_idempotent_rebuild_keeps_bytes_and_created_at(builder):
    builder.build(None)
    sheet_before = builder.SHEET_PATH.read_bytes()
    manifest_before = builder.MANIFEST_PATH.read_text(encoding="utf-8")

    result = builder.guard_frozen_targets(sheet_before, manifest_before, force=False)
    assert result == (False, False)
    assert builder.build(None) == 0
    assert builder.SHEET_PATH.read_bytes() == sheet_before
    assert builder.MANIFEST_PATH.read_text(encoding="utf-8") == manifest_before


def test_drift_without_force_is_refused(builder):
    builder.build(None)
    builder.SHEET_PATH.write_bytes(b"tampered\n")
    with pytest.raises(builder.FrozenTargetError):
        builder.build(None)
    # guard runs before any write: the tampered file is left untouched
    assert builder.SHEET_PATH.read_bytes() == b"tampered\n"


def test_force_allows_overwrite(builder):
    builder.build(None)
    good = builder.SHEET_PATH.read_bytes()
    builder.SHEET_PATH.write_bytes(b"tampered\n")
    assert builder.build(None, force=True) == 0
    assert builder.SHEET_PATH.read_bytes() == good


def test_packet_drift_needs_force(builder):
    builder.build(None)
    packet = json.loads(builder.PACKET_PATH.read_text(encoding="utf-8"))
    packet["claims"][0]["claim_text"] = "claim 0 edited"
    builder.PACKET_PATH.write_text(json.dumps(packet, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(builder.FrozenTargetError):
        builder.build(None)
    assert builder.build(None, force=True) == 0