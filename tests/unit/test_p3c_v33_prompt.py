"""Offline tests for the strict-a-v5 v3.3 candidate prompt and its post-hoc
regression artifacts.

No API call is made; every test reads files under
``docs/evaluation/p3c_heldout_v3/`` and the frozen prompt profiles in
``scripts/run_citation_judge_api.py``.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import run_citation_judge_api as japi  # noqa: E402

OUT = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
P32 = OUT / "probe_v32"
P33 = OUT / "probe_v33"

CLAIM_ID_RE = re.compile(r"w3b:[a-z]:aioir_\d+:\d+")

FORBIDDEN_DATASETS = ["SOTS", "DND", "SIDD", "RESIDE", "GoPro", "REDS"]
FORBIDDEN_METHODS = [
    "NAFNet", "SwinIR", "MoCE-IR", "OneRestore", "DGUNet", "DnCNN",
    "RCAN", "HINet", "CycleISP", "MPRNet",
]
FORBIDDEN_NUMBERS = ["0.690", "0.64", "32.73", "0.28", "0.33", "0.81", "2.9", "30%"]

TARGETS = [
    "w3b:n:aioir_012:01",
    "w3b:n:aioir_012:03",
    "w3b:n:aioir_017:01",
]
KEEP_SUPPORTED = "w3b:n:aioir_017:04"
SEVERITY_NONE = ["w3b:n:aioir_014:01", "w3b:n:aioir_014:04"]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _profile_sha(profile: str) -> str:
    return hashlib.sha256(
        japi.PROMPT_PROFILES[profile].encode("utf-8")
    ).hexdigest()


# --------------------------------------------------------------------------- #
# 1. Structure: v5 = v4 strict prefix + non-empty appended amendment
# --------------------------------------------------------------------------- #


def test_v5_profile_registered_and_is_v4_prefix_plus_amendment() -> None:
    assert "strict-a-v5" in japi.PROMPT_PROFILES
    v4 = japi.STRICT_A_V4_PROMPT
    v5 = japi.STRICT_A_V5_PROMPT
    amendment = japi._STRICT_V5_AMENDMENT

    assert japi.PROMPT_PROFILES["strict-a-v4"] == v4
    assert japi.PROMPT_PROFILES["strict-a-v5"] == v5
    assert amendment.strip(), "v5 appended segment must be non-empty"
    assert v5 == v4 + "\n\n" + amendment
    assert v5.startswith(v4)
    assert v4 in v5, "the unchanged v4 text must still be present inside v5"


# --------------------------------------------------------------------------- #
# 2. Overfitting scan: no claim id, batch dataset/method name, batch number,
#    or round label leaks into the v5 amendment.
# --------------------------------------------------------------------------- #


def test_v5_amendment_has_no_batch_claim_id_or_tokens() -> None:
    v5 = japi.PROMPT_PROFILES["strict-a-v5"]
    v4 = japi.STRICT_A_V4_PROMPT
    amendment = japi._STRICT_V5_AMENDMENT

    assert CLAIM_ID_RE.search(v5) is None
    assert CLAIM_ID_RE.search(amendment) is None

    for token in FORBIDDEN_DATASETS + FORBIDDEN_METHODS + FORBIDDEN_NUMBERS:
        assert token not in v5, f"forbidden batch token {token!r} in v5 prompt"
        assert token not in amendment, f"forbidden batch token {token!r} in v5 amendment"


def test_v5_introduces_no_v32_round_label() -> None:
    """The v5 amendment must not reference the v3.2 round. The frozen v4
    prefix carries two inherited ``v3.2`` round-label strings; v5 must not add
    any new one, so the count in v5 equals the count in v4 and every
    occurrence sits inside the unchanged prefix."""
    v4 = japi.STRICT_A_V4_PROMPT
    v5 = japi.STRICT_A_V5_PROMPT
    amendment = japi._STRICT_V5_AMENDMENT

    assert "v3.2" not in amendment
    assert v5.count("v3.2") == v4.count("v3.2")
    for match in re.finditer(r"v3\.2", v5):
        assert match.start() < len(v4), "v5 added a v3.2 reference outside the v4 prefix"


# --------------------------------------------------------------------------- #
# 3. Judge output contract: prompt sha256 matches the current profile; raw
#    jsonl has 5 rows, n=12 each, temperature 0.
# --------------------------------------------------------------------------- #


def test_v5_judge_output_hash_and_raw_contract() -> None:
    labels = _load(P33 / "judge_A_v5_v33.json")
    assert labels["profile"] == "strict-a-v5"
    assert len(labels["labels"]) == 60

    raw_lines = [
        ln for ln in (P33 / "judge_A_v5_v33_raw.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(raw_lines) == 5
    rows = [json.loads(ln) for ln in raw_lines]
    assert [r["n"] for r in rows] == [12, 12, 12, 12, 12]
    assert {r["temperature"] for r in rows} == {0}
    expected_sha = _profile_sha("strict-a-v5")
    assert {r["prompt_sha256"] for r in rows} == {expected_sha}

    regression = _load(P33 / "regression_v5_v33.json")
    assert regression["prompt_sha256"] == expected_sha
    assert regression["prompt_sha256_matches_raw"] is True
    assert regression["raw_rows"] == 5


# --------------------------------------------------------------------------- #
# 4. Regression rows: 60 classified; three targets partial; 017:04 is the
#    single new_gold_candidate; over_fire bucket matches the independent
#    disagreement list; 014:01 / 014:04 stay severity "none".
# --------------------------------------------------------------------------- #


def test_regression_rows_targets_and_buckets() -> None:
    regression = _load(P33 / "regression_v5_v33.json")
    rows = regression["rows"]
    assert len(rows) == 60

    classifications = {"target_fix", "over_fire", "new_gold_candidate", "none"}
    by_id = {r["claim_id"]: r for r in rows}
    for r in rows:
        assert r["classification"] in classifications

    for cid in TARGETS:
        assert by_id[cid]["A_v5"] == "partial"
        assert regression["targets"][cid]["pass"] is True

    keep = by_id[KEEP_SUPPORTED]
    assert keep["proposed_gold"] == "supported"
    assert keep["A_v5"] == "unsupported"
    assert keep["classification"] == "new_gold_candidate"
    assert regression["targets"][KEEP_SUPPORTED]["classification"] == "new_gold_candidate"

    # Independent over-fire list: gold supported but the judge did not keep it.
    over_fire = [
        r["claim_id"] for r in rows
        if r["proposed_gold"] == "supported" and r["A_v5"] != "supported"
    ]
    assert over_fire == [KEEP_SUPPORTED]
    assert regression["classification_buckets"]["over_fire"] == []
    assert regression["classification_buckets"]["new_gold_candidate"] == [KEEP_SUPPORTED]

    for cid in SEVERITY_NONE:
        assert by_id[cid]["classification"] == "none"
        assert by_id[cid]["classification"] != "over_fire"

    buckets = regression["classification_buckets"]
    assert {k: len(v) for k, v in buckets.items()} == {
        "target_fix": 30,
        "over_fire": 0,
        "new_gold_candidate": 1,
        "none": 29,
    }


# --------------------------------------------------------------------------- #
# 5. Fresh v3.3 packet requirements: fields present, thresholds unchanged
#    from the gate policy, and allowable miscounts match the formulas.
# --------------------------------------------------------------------------- #


def _threshold_map(req: dict) -> dict[str, tuple[str, float]]:
    out: dict[str, tuple[str, float]] = {}
    for block in ("V_layer", "N_layer"):
        for entry in req["thresholds"][block]:
            out[entry["metric"]] = (entry["operator"], float(entry["value"]))
    return out


def test_fresh_requirements_fields_thresholds_and_boundaries() -> None:
    req = _load(P33 / "fresh_v33_requirements.json")

    for field in (
        "schema", "composition", "hardcase_type_mix", "gold_provenance",
        "judge_lineup", "thresholds", "replacement_conditions",
        "feasibility_boundaries",
    ):
        assert field in req, f"missing requirements field {field!r}"

    comp = req["composition"]
    assert comp["V"]["count"] == 100
    assert comp["N"]["count"] == 80
    assert comp["N"]["natural"] == 40
    assert comp["N"]["hardcase"] == 40

    mix_types = {t["type"] for t in req["hardcase_type_mix"]["types"]}
    for needed in (
        "scope_widen", "deictic_entity_swap", "number_swap",
        "caption_or_mechanism", "trade_off_or_operating_condition",
    ):
        assert needed in mix_types

    thr = _threshold_map(req)
    expected = {
        "V supported rate": ("=", 1.0),
        "V agreement (V vs short-circuit)": (">=", 0.98),
        "supported specificity": (">=", 0.95),
        "partial recall": (">=", 0.60),
        "unsupported recall": (">=", 0.80),
        "balanced accuracy": (">=", 0.85),
        "unclear rate": ("<=", 0.10),
    }
    for metric, (op, value) in expected.items():
        assert metric in thr, f"threshold {metric!r} missing"
        assert thr[metric] == (op, value), f"threshold {metric!r} drifted: {thr[metric]}"

    constraints = [c["constraint"] for c in req["thresholds"]["design_constraints"]]
    assert any(">= 20" in c or "20" in c for c in constraints)
    assert any("20%" in c for c in constraints)

    feas = req["feasibility_boundaries"]["chosen_design"]
    M, P, U, N, H = feas["M"], feas["P"], feas["U"], feas["N"], feas["H"]
    assert feas["over_supported_max"] == math.floor(0.05 * M) == 1
    assert feas["partial_missed_max"] == math.floor(0.40 * P) == 8
    assert feas["unsupported_missed_max"] == math.floor(0.20 * U) == 3
    assert feas["unclear_max"] == math.floor(0.10 * N) == 8
    assert feas["hardcase_supported_max"] == math.floor(0.20 * H) == 8
    assert feas["worst_specificity"] == round((M - 1) / M, 4)

    gold = req["gold_provenance"]
    assert "user" in gold["provider"].lower()
    assert gold["blind_labeling"], "blind-labeling requirements must be recorded"
    assert "NOT a formal gold" in gold["proposed_gold_status"]

    repl = req["replacement_conditions"]
    assert any("specificity" in c.lower() for c in repl["must_satisfy_all"])
    assert any("sign-off" in c.lower() or "sign" in c.lower() for c in repl["must_satisfy_all"])


# --------------------------------------------------------------------------- #
# 6. Secret scan: no credential material persists in the v3.3 artifacts.
# --------------------------------------------------------------------------- #


SECRET_PATTERNS = (
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"whale\.txt", re.I),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
)


def test_v33_artifacts_contain_no_secret() -> None:
    artifact_files = [
        P33 / "judge_A_v5_v33.json",
        P33 / "judge_A_v5_v33_raw.jsonl",
        P33 / "cost_A_v5.json",
        P33 / "regression_v5_v33.json",
        P33 / "regression_v5_v33.md",
        P33 / "fresh_v33_requirements.json",
    ]
    run2_dir = P33 / "stability_run2"
    if run2_dir.exists():
        artifact_files.extend(p for p in run2_dir.iterdir() if p.is_file())

    for path in artifact_files:
        text = path.read_text(encoding="utf-8")
        for pattern in SECRET_PATTERNS:
            assert not pattern.search(text), f"secret pattern {pattern.pattern!r} in {path.name}"
