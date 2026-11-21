"""Regression tests for the v3.3 gold files (mention-fixed and proposed).

Offline only. Pins the user-authorized mention rule, the proposed delta, and the
protected-files invariant so a later edit cannot silently move the gold.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
V33 = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v33"
PACKET = V33 / "packet.json"
MENTION = V33 / "labels_gold_v33_mention_fixed.json"
PROPOSED = V33 / "labels_gold_v33_proposed.json"
SHEET = V33 / "annotation_sheet_n_v33.md"

pytestmark = pytest.mark.skipif(not PACKET.exists(), reason="v3.3 packet not built")


def _labels(path: Path) -> dict[str, str]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    return {r["claim_id"]: r["label"] for r in doc["rows"]}


def _counts(labels: dict[str, str]) -> dict[str, int]:
    c = Counter(labels.values())
    return {k: c.get(k, 0) for k in ("supported", "partial", "unsupported")}


def test_packet_sha_is_frozen() -> None:
    summary = json.loads((V33 / "build_summary_v33.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(PACKET.read_bytes()).hexdigest() == summary["packet_sha256"]


def test_mention_fixed_gold_applies_only_the_mention_rule() -> None:
    doc = json.loads(MENTION.read_text(encoding="utf-8"))
    labels = _labels(MENTION)
    assert doc["effective"] is True
    assert "mention_rule_only" in doc["effective_scope"]
    assert _counts(labels) == {"supported": 54, "partial": 10, "unsupported": 16}
    changes = doc["rule_changes"]
    assert len(changes) == 5
    assert all(c["from"] == "unsupported" and c["to"] == "partial" for c in changes)
    for c in changes:
        assert re.search("mention", c["note"], re.IGNORECASE), c


def test_mention_fixed_derived_from_user_sheet_hash() -> None:
    doc = json.loads(MENTION.read_text(encoding="utf-8"))
    recorded = doc["derived_from"]["user_sheet_md_sha256"]
    assert recorded == hashlib.sha256(SHEET.read_bytes()).hexdigest()


def test_proposed_gold_delta_is_exactly_three_rows() -> None:
    doc = json.loads(PROPOSED.read_text(encoding="utf-8"))
    assert doc["status"] == "PROPOSED_AWAITING_USER_CONFIRMATION"
    assert doc["effective"] is False
    labels = _labels(PROPOSED)
    assert _counts(labels) == {"supported": 55, "partial": 12, "unsupported": 13}
    assert len(doc["changes"]) == 3
    changed = {c["claim_id"]: (c["from"], c["to"]) for c in doc["changes"]}
    assert changed == {
        "v33:h:controlnet-conditional:04": ("unsupported", "partial"),
        "v33:n:chartqa-chart-qa:01": ("unsupported", "supported"),
        "v33:h:timesnet-time-series:04": ("unsupported", "partial"),
    }
    mf = _labels(MENTION)
    diffs = {cid for cid in mf if mf[cid] != labels[cid]}
    assert diffs == set(changed)


def test_alias_controls_stay_supported_in_both_golds() -> None:
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    controls = {c["claim_id"] for c in packet["claims"] if c.get("hardcase_type") == "alias_control"}
    assert controls
    for path in (MENTION, PROPOSED):
        labels = _labels(path)
        assert all(labels[cid] == "supported" for cid in controls), path.name
