"""Offline tests for the frozen strict-a-v6.1 v3.4 judge prompt.

Reads only the frozen v3.4 prompt artifact, the v3.3 frozen baseline and the
v3.3 threshold sources; imports the registered profile constant from
``scripts/run_citation_judge_api.py``. No API call, no network access.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import run_citation_judge_api as japi  # noqa: E402

V34 = REPO / "docs" / "evaluation" / "p3c_heldout_v34" / "prompt"
V33 = REPO / "docs" / "evaluation" / "p3c_heldout_v33"
REQ = REPO / "docs" / "evaluation" / "p3c_heldout_v3" / "probe_v33" / "fresh_v33_requirements.json"
GATE = V33 / "work" / "judge" / "gate_eval_v33.json"

FROZEN_PATH = V34 / "prompt_v6_frozen.json"
V5_FROZEN_PATH = V33 / "prompt_v5_frozen.json"

EXPECTED_SHA256 = (
    "0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c"
)
EXPECTED_CHARS = 17496
EXPECTED_LINES = 200


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _output_block(text: str) -> str:
    return re.search(r"## Output\n.*?\n\n## Examples", text, re.S).group(0)


# --------------------------------------------------------------------------- #
# 1. Frozen artifact identity
# --------------------------------------------------------------------------- #


def test_frozen_status_hash_counts_and_base() -> None:
    frozen = _load(FROZEN_PATH)
    v5 = _load(V5_FROZEN_PATH)

    assert frozen["status"] == "FROZEN"
    assert frozen["revision"] == "v6.1"
    assert frozen["frozen_at"] == "2026-11-21"
    assert frozen["frozen_by"] == "organizer+dual-review"

    prompt = frozen["prompt_text"]
    assert frozen["char_count"] == len(prompt) == EXPECTED_CHARS
    assert frozen["line_count"] == len(prompt.split("\n")) == EXPECTED_LINES
    assert hashlib.sha256(prompt.encode("utf-8")).hexdigest() == EXPECTED_SHA256
    assert frozen["prompt_sha256"] == EXPECTED_SHA256

    assert frozen["base"]["profile"] == "strict-a-v5"
    assert frozen["base"]["sha256"] == v5["prompt_sha256"]
    assert frozen["diff_sha256"] == hashlib.sha256(
        frozen["diff_text"].encode("utf-8")
    ).hexdigest()


def test_frozen_prompt_matches_registered_constant_byte_for_byte() -> None:
    frozen = _load(FROZEN_PATH)
    assert hasattr(japi, "STRICT_A_V6_PROMPT")
    assert japi.STRICT_A_V6_PROMPT == frozen["prompt_text"]
    assert japi.PROMPT_PROFILES["strict-a-v6"] == frozen["prompt_text"]
    assert japi.PROFILE_SUFFIXES["strict-a-v6"] == ".strict-v6"
    assert (
        hashlib.sha256(japi.STRICT_A_V6_PROMPT.encode("utf-8")).hexdigest()
        == EXPECTED_SHA256
    )


def test_v5_constant_and_profile_unchanged_regression() -> None:
    v5 = _load(V5_FROZEN_PATH)
    assert japi.STRICT_A_V5_PROMPT == v5["prompt_text"]
    assert japi.PROMPT_PROFILES["strict-a-v5"] == v5["prompt_text"]
    assert japi.PROFILE_SUFFIXES["strict-a-v5"] == ".strict-v5"


def test_v6_constant_is_inline_without_import_time_file_read() -> None:
    """The v6 prompt must be an inline literal: a package/install that ships
    only ``.py`` files (no ``docs/``) must still import the module. The guard
    fails if the constant ever reverts to reading the frozen JSON at import.
    """
    script_source = (REPO / "scripts" / "run_citation_judge_api.py").read_text(
        encoding="utf-8"
    )
    assert "prompt_v6_frozen.json" not in script_source
    assert "p3c_heldout_v34" not in script_source

    v6_lines = [
        ln for ln in script_source.splitlines() if ln.startswith("STRICT_A_V6_PROMPT =")
    ]
    assert len(v6_lines) == 1
    assignment = v6_lines[0]
    assert "json.loads" not in assignment
    assert "read_text" not in assignment
    assert "open(" not in assignment
    # The literal itself still matches the frozen artifact byte-for-byte.
    frozen = _load(FROZEN_PATH)
    assert japi.STRICT_A_V6_PROMPT == frozen["prompt_text"]
    assert (
        hashlib.sha256(japi.STRICT_A_V6_PROMPT.encode("utf-8")).hexdigest()
        == frozen["prompt_sha256"]
    )


# --------------------------------------------------------------------------- #
# 2. Review record and residuals
# --------------------------------------------------------------------------- #


def test_review_record_pinned_with_sha() -> None:
    frozen = _load(FROZEN_PATH)
    review = frozen["review"]
    for side in ("r1", "r2"):
        entry = review[side]
        assert entry["verdict"] == "FREEZE_WITH_NOTED_RESIDUALS"
        review_path = REPO / entry["path"]
        assert review_path.exists()
        assert entry["sha256"] == hashlib.sha256(
            review_path.read_bytes()
        ).hexdigest()
    assert review["blockers_closed"] == [
        "B1 precedence: core triggers evaluated first, any hit -> unsupported and stop; partial paths enter only with entity, headline number, comparison baseline and direction intact.",
        "B2 headline number definition: headline number = core main-result metric; memory/params/training time/storage are secondary costs, not headline numbers.",
        "B3 bounded-universal conservation: conservation holds only on observable conditions (excerpt prints the same members, or the claim keeps the same explicit qualifier); table/section references without enumerated members do not prove equality.",
    ]
    assert len(review["unresolved"]) >= 6


def test_known_residuals_present() -> None:
    frozen = _load(FROZEN_PATH)
    assert len(frozen["known_residuals"]) >= 6
    joined = "\n".join(frozen["known_residuals"]).lower()
    for needle in (
        "pure-mechanism",
        "chartqa:07",
        "item by item",
        "result-indicator number",
        "may",
        "secondary",
    ):
        assert needle in joined, needle


# --------------------------------------------------------------------------- #
# 3. Gate preregistration: judges and thresholds locked before blind scoring
# --------------------------------------------------------------------------- #


def test_gate_preregistration_judges_and_thresholds() -> None:
    frozen = _load(FROZEN_PATH)
    prereg = frozen["gate_preregistration"]
    req = _load(REQ)
    gate = _load(GATE)

    assert prereg["primary_judge"] == "A_v6"
    assert prereg["secondary_judge"] == "A_v2"
    assert prereg["registered_at"] == "2026-11-21"
    assert prereg["post_hoc_changes"] == "none"
    assert "不得 post-hoc" in prereg["note"]

    # Thresholds copied verbatim from the v3.3 requirements; no value drifted.
    assert prereg["thresholds"] == req["thresholds"]
    assert prereg["thresholds_flat"] == gate["thresholds"]

    expected_flat = {
        "balanced_accuracy": 0.85,
        "hardcase_supported_max": 0.2,
        "minority_min": 20,
        "partial_recall": 0.6,
        "supported_specificity": 0.95,
        "unclear_rate_max": 0.1,
        "unsupported_recall": 0.8,
        "v_agreement": 0.98,
        "v_supported_rate": 1.0,
    }
    assert prereg["thresholds_flat"] == expected_flat

    n_layer = {e["metric"]: (e["operator"], e["value"]) for e in prereg["thresholds"]["N_layer"]}
    assert n_layer == {
        "supported specificity": (">=", 0.95),
        "partial recall": (">=", 0.6),
        "unsupported recall": (">=", 0.8),
        "balanced accuracy": (">=", 0.85),
        "unclear rate": ("<=", 0.1),
    }


# --------------------------------------------------------------------------- #
# 4. Output contract unchanged vs the v5 frozen baseline
# --------------------------------------------------------------------------- #


def test_output_block_and_label_vocabulary_byte_identical_to_v5() -> None:
    frozen = _load(FROZEN_PATH)
    v5 = _load(V5_FROZEN_PATH)
    prompt = frozen["prompt_text"]

    assert _output_block(v5["prompt_text"]) == _output_block(prompt)
    for label in ("supported", "partial", "unsupported", "unclear"):
        assert label in prompt
    assert '"labels":[' in prompt
    assert "claim_id" in prompt and "reason" in prompt


def test_eight_target_cases_expected_partial() -> None:
    frozen = _load(FROZEN_PATH)
    targets = frozen["target_cases"]
    assert len(targets) == 8
    for case in targets:
        assert case["gold_label"] == "partial"
        assert case["expected_label"] == "partial"
