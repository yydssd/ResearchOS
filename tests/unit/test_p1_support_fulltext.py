"""Unit tests for the full-text support pass."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "src"))

from judge_p1_support_fulltext import (  # noqa: E402
    _parse_response,
    build_groups,
)
from conftest import require_artifacts  # noqa: E402


def test_groups_cover_all_175_claims_once() -> None:
    require_artifacts(REPO_ROOT / "reports" / "full-paper-test-llm" / "p1-support")
    groups = build_groups()
    assert len(groups) == 15
    assert sum(len(group["claims"]) for group in groups) == 175
    ids = [claim["item_id"] for group in groups for claim in group["claims"]]
    assert len(ids) == len(set(ids))
    assert {claim["system"] for group in groups for claim in group["claims"]} == {
        "ResearchOS",
        "Baseline A",
        "Baseline B",
    }


def test_parse_response_accepts_full_text_labels() -> None:
    content = json.dumps(
        {
            "labels": [
                {"claim_id": "ROS:report:aioir_001:01", "label": "supported", "reason": "ok"},
                {"claim_id": "BA:baseline:aioir_001:r1:01", "label": "partial", "reason": "missing"},
            ]
        }
    )
    labels, reasons = _parse_response(
        content,
        ["ROS:report:aioir_001:01", "BA:baseline:aioir_001:r1:01"],
    )
    assert labels["ROS:report:aioir_001:01"] == "supported"
    assert labels["BA:baseline:aioir_001:r1:01"] == "partial"
    assert reasons["ROS:report:aioir_001:01"] == "ok"


