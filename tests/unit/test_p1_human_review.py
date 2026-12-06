"""Unit tests for the P1 30-claim human blind-review packet."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "src"))

from build_p1_human_review import (  # noqa: E402
    AUDIT_PATH,
    LABEL_PATH,
    SYSTEM_TARGET,
    _read_json,
    _select,
    build_payload,
)
from conftest import require_artifacts  # noqa: E402
from score_p1_human_review import _score  # noqa: E402


def test_sample_is_30_and_excludes_audit_items() -> None:
    require_artifacts(LABEL_PATH, AUDIT_PATH)
    labels = _read_json(LABEL_PATH)["labels"]
    excluded = {str(item["item_id"]) for item in _read_json(AUDIT_PATH)["items"]}
    sample = _select(labels, excluded)
    assert len(sample) == 30
    assert len(set(sample)) == 30
    assert not (set(sample) & excluded)
    systems = {item.split(":")[0] for item in sample}
    assert systems == set(SYSTEM_TARGET)


def test_payload_does_not_leak_system_or_item_ids_in_claim_fields() -> None:
    require_artifacts(
        LABEL_PATH,
        AUDIT_PATH,
        REPO_ROOT / "reports" / "full-paper-test-llm" / "p1-support" / "ros-packet",
    )
    payload, key = build_payload()
    assert payload["n_claims"] == 30
    assert payload["n_sources"] == 6
    assert len(key["items"]) == 30

    forbidden = {"ResearchOS", "Baseline A", "Baseline B"}
    item_ids = {item["item_id"] for item in key["items"]}
    for claim in payload["claims"]:
        visible = json.dumps(
            {
                "anon_id": claim["anon_id"],
                "task_id": claim["task_id"],
                "section": claim["section"],
                "claim_text": claim["claim_text"],
                "evidence_text": claim["evidence_text"],
            },
            ensure_ascii=False,
        )
        assert not any(word in visible for word in forbidden)
        assert not any(item_id in visible for item_id in item_ids)


def test_score_separates_evidence_equals_claim() -> None:
    key = {
        "batch_id": "test-batch",
        "items": [
            {
                "anon_id": "P01",
                "item_id": "ROS:report:t:01",
                "system": "ROS",
                "task_id": "t",
                "ai_label_a_v6": "supported",
                "ai_label_a_v2": "supported",
                "evidence_equals_claim": True,
            },
            {
                "anon_id": "P02",
                "item_id": "BA:baseline:t:r1:01",
                "system": "BA",
                "task_id": "t",
                "ai_label_a_v6": "partial",
                "ai_label_a_v2": "partial",
                "evidence_equals_claim": False,
            },
        ],
    }
    human = {
        "P01": {"label": "supported", "note": ""},
        "P02": {"label": "supported", "note": "missing scope"},
    }
    score = _score(key, human)
    assert score["status"] == "COMPLETE_SINGLE_REVIEWER"
    assert score["agreement_a_v6"]["observed_agreement"] == 0.5
    assert score["by_evidence_overlap"]["evidence_equals_claim"]["n_items"] == 1
    assert score["by_evidence_overlap"]["independent"]["n_items"] == 1
    assert score["disagreements"][0]["evidence_equals_claim"] is False


def test_constant_reviewer_labels_mark_kappa_uninterpretable() -> None:
    key = {
        "batch_id": "test-batch",
        "items": [
            {
                "anon_id": "P01",
                "item_id": "ROS:report:t:01",
                "system": "ROS",
                "task_id": "t",
                "ai_label_a_v6": "supported",
                "ai_label_a_v2": "supported",
                "evidence_equals_claim": False,
            },
            {
                "anon_id": "P02",
                "item_id": "BA:baseline:t:r1:01",
                "system": "BA",
                "task_id": "t",
                "ai_label_a_v6": "partial",
                "ai_label_a_v2": "partial",
                "evidence_equals_claim": False,
            },
        ],
    }
    human = {
        "P01": {"label": "supported", "note": ""},
        "P02": {"label": "supported", "note": ""},
    }
    score = _score(key, human)
    assert score["reviewer_constant_labels"] is True
    assert score["agreement_a_v6"]["observed_agreement"] == 0.5
    assert score["agreement_a_v6"]["kappa_interpretable"] is False
    assert score["agreement_a_v6"]["kappa_status"] == "NOT_INTERPRETABLE_CONSTANT_RATER"


