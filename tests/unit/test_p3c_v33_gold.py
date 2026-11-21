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
EFFECTIVE = V33 / "labels_effective_v33.json"
SHEET = V33 / "annotation_sheet_n_v33.md"

# Frozen input hashes pinned so a later edit to a read-only gold/sheet fails loudly.
SHEET_SHA256 = "d26d34e3e188365b8019283d8623f4357b00c88c19965cde6009dfd10da4c86d"
MENTION_SHA256 = "5b789cc8fd39622ab17843b30c26ffc5a98f869c62698d58e5ceb4ae39897eaf"
PROPOSED_SHA256 = "acbf933c8d2542ec29187629ebc5ab01aeaaf05017d9a3272d6c32ad5d93f154"

# The 14 user-adopted deltas, exact from/to.
EXPECTED_EFFECTIVE_DELTA = {
    "v33:h:controlnet-conditional:04": ("unsupported", "partial"),
    "v33:n:chartqa-chart-qa:01": ("unsupported", "supported"),
    "v33:h:timesnet-time-series:04": ("unsupported", "partial"),
    "v33:h:bit-change-detection:12": ("supported", "partial"),
    "v33:h:swin-unetr-brain-tumor:13": ("supported", "unsupported"),
    "v33:h:swin-unetr-brain-tumor:14": ("supported", "unsupported"),
    "v33:h:swin-unetr-brain-tumor:15": ("supported", "partial"),
    "v33:h:gaussian-splatting:04": ("supported", "partial"),
    "v33:h:chartqa-chart-qa:04": ("supported", "partial"),
    "v33:h:whisper-asr:05": ("supported", "partial"),
    "v33:h:timesnet-time-series:05": ("supported", "unsupported"),
    "v33:h:clip-transferable-vision:13": ("supported", "unsupported"),
    "v33:h:codet5-code-pretrain:06": ("supported", "unsupported"),
    "v33:h:codet5-code-pretrain:08": ("supported", "partial"),
}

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


def test_alias_controls_stay_supported_in_all_golds() -> None:
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    controls = {c["claim_id"] for c in packet["claims"] if c.get("hardcase_type") == "alias_control"}
    assert controls
    for path in (MENTION, PROPOSED, EFFECTIVE):
        labels = _labels(path)
        assert all(labels[cid] == "supported" for cid in controls), path.name


def test_effective_gold_header_is_frozen() -> None:
    doc = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    assert doc["status"] == "FROZEN"
    assert doc["effective"] is True
    assert doc["confirmed_by"] == "user"
    assert doc["confirmed_at"] == "2026-11-21"


def test_effective_gold_counts_and_minority() -> None:
    doc = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    labels = _labels(EFFECTIVE)
    assert _counts(labels) == {"supported": 44, "partial": 18, "unsupported": 18}
    assert doc["counts"]["total"] == 80
    assert doc["minority_count"] == 36
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    hardcase = [c["claim_id"] for c in packet["claims"] if c.get("slice") == "hardcase"]
    hc_supported = sum(labels[c] == "supported" for c in hardcase)
    assert doc["hardcase_supported"] == {"count": hc_supported, "total": 40,
                                         "proportion": round(hc_supported / 40, 4)}
    assert hc_supported == 4


def test_effective_gold_rows_match_packet_n_layer() -> None:
    doc = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    n_ids = {c["claim_id"] for c in packet["claims"] if c["layer"] == "N"}
    eff_ids = [r["claim_id"] for r in doc["rows"]]
    assert len(eff_ids) == 80
    assert len(set(eff_ids)) == 80
    assert set(eff_ids) == n_ids


def test_effective_gold_fourteen_deltas_land_exactly() -> None:
    doc = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    labels = _labels(EFFECTIVE)
    provenance = {p["claim_id"]: p for p in doc["change_provenance"]}
    assert len(provenance) == 14
    assert set(provenance) == set(EXPECTED_EFFECTIVE_DELTA)
    mf = _labels(MENTION)
    pro = _labels(PROPOSED)
    for cid, (frm, to) in EXPECTED_EFFECTIVE_DELTA.items():
        entry = provenance[cid]
        assert (entry["from"], entry["to"]) == (frm, to), cid
        assert labels[cid] == to, cid
        if entry["source"] == "proposed":
            assert mf[cid] == frm, cid
        elif entry["source"] == "advisory":
            assert pro[cid] == frm, cid
        else:
            raise AssertionError(f"unknown provenance source {entry['source']}")
    sources = Counter(p["source"] for p in doc["change_provenance"])
    assert dict(sources) == {"proposed": 3, "advisory": 11}


def test_effective_gold_two_user_confirmations() -> None:
    doc = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    rows = {r["claim_id"]: r for r in doc["rows"]}
    assert rows["v33:h:gaussian-splatting:06"]["label"] == "unsupported"
    bit15 = rows["v33:h:bit-change-detection:15"]
    assert bit15["label"] == "partial"
    assert bit15.get("review_warning")
    assert "更深解码器" in bit15["review_warning"] or "deeper decoder" in bit15["review_warning"]


def test_effective_gold_derived_from_hashes_match_disk() -> None:
    doc = json.loads(EFFECTIVE.read_text(encoding="utf-8"))
    df = doc["derived_from"]
    assert df["user_sheet_md_sha256"] == hashlib.sha256(SHEET.read_bytes()).hexdigest() == SHEET_SHA256
    assert df["mention_fixed_sha256"] == hashlib.sha256(MENTION.read_bytes()).hexdigest() == MENTION_SHA256
    assert df["proposed_sha256"] == hashlib.sha256(PROPOSED.read_bytes()).hexdigest() == PROPOSED_SHA256
    assert df["packet_sha256"] == hashlib.sha256(PACKET.read_bytes()).hexdigest()


def test_read_only_gold_files_are_unchanged() -> None:
    assert hashlib.sha256(MENTION.read_bytes()).hexdigest() == MENTION_SHA256
    assert hashlib.sha256(PROPOSED.read_bytes()).hexdigest() == PROPOSED_SHA256
    assert hashlib.sha256(SHEET.read_bytes()).hexdigest() == SHEET_SHA256
