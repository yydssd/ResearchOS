"""Tests for the P3 context-quality rubric and score aggregation."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import judge_p3_context as jpc  # noqa: E402
import compare_p3_context as cpc  # noqa: E402
import score_p3_context_human as sph  # noqa: E402


def _label(
    cid: str,
    quality: str,
    *,
    grounded: str = "yes",
    load_bearing: str = "no",
    clause: str = "In the SIDD experiment",
) -> dict[str, object]:
    return {
        "claim_id": cid,
        "context_clause": clause,
        "context_quality": quality,
        "grounded": grounded,
        "load_bearing": load_bearing,
        "reason": "test",
    }


def test_context_prompt_is_rubric_not_support_judge() -> None:
    assert "Do NOT judge whether the finding is supported" in jpc.SYSTEM_PROMPT
    assert "context_quality" in jpc.SYSTEM_PROMPT
    assert "load_bearing" in jpc.SYSTEM_PROMPT
    assert "supported|partial|unsupported|unclear" not in jpc.SYSTEM_PROMPT


def test_validate_context_rows_accepts_strong_and_none() -> None:
    rows = [
        _label("c1", "strong", load_bearing="yes"),
        _label("c2", "none", grounded="unclear", load_bearing="unclear", clause=""),
    ]
    labels = jpc._validate_label_rows(rows, ["c1", "c2"])
    assert labels["c1"]["context_quality"] == "strong"
    assert labels["c2"]["context_clause"] == ""


def test_validate_context_rows_rejects_inconsistent_quality() -> None:
    with pytest.raises(ValueError, match="requires grounded"):
        jpc._validate_label_rows([_label("c1", "strong", grounded="no", load_bearing="yes")], ["c1"])
    with pytest.raises(ValueError, match="requires load_bearing"):
        jpc._validate_label_rows([_label("c1", "strong", load_bearing="no")], ["c1"])
    with pytest.raises(ValueError, match="non-empty context_clause"):
        jpc._validate_label_rows([_label("c1", "adequate", clause="")], ["c1"])


def test_validate_context_rows_requires_exact_ids() -> None:
    with pytest.raises(ValueError, match="unknown claim id"):
        jpc._validate_label_rows([_label("c1", "adequate"), _label("cX", "adequate")], ["c1", "c2"])
    with pytest.raises(ValueError, match="id mismatch"):
        jpc._validate_label_rows([_label("c1", "adequate")], ["c1", "c2"])


def test_summarize_context_rubric_rates_and_by_task() -> None:
    claims = [
        {"claim_id": "c1", "task_id": "t1"},
        {"claim_id": "c2", "task_id": "t1"},
        {"claim_id": "c3", "task_id": "t2"},
    ]
    labels = {
        "c1": _label("c1", "strong", load_bearing="yes"),
        "c2": _label("c2", "adequate"),
        "c3": _label("c3", "none", grounded="unclear", load_bearing="unclear", clause=""),
    }
    score = jpc.summarize(claims, labels)
    assert score["n"] == 3
    assert score["quality_distribution"] == {
        "strong": 1,
        "adequate": 1,
        "weak": 0,
        "none": 1,
        "unclear": 0,
    }
    assert score["context_presence_rate"] == pytest.approx(2 / 3)
    assert score["context_acceptable_rate"] == pytest.approx(2 / 3)
    assert score["context_strong_rate"] == pytest.approx(1 / 3)
    assert score["context_weak_rate"] == pytest.approx(1 / 3)
    assert score["grounded_rate"] == pytest.approx(1.0)
    assert score["load_bearing_rate"] == pytest.approx(1 / 2)
    assert score["by_task"]["t1"] == {
        "n": 2,
        "strong": 1,
        "adequate": 1,
        "weak": 0,
        "none": 0,
        "unclear": 0,
    }
    assert score["status"] == "DESCRIPTIVE_ONLY"
    assert score["weak_or_none_ids"] == ["c3"]


def test_summarize_rejects_label_id_mismatch() -> None:
    with pytest.raises(ValueError, match="missing"):
        jpc.summarize(
            [{"claim_id": "c1", "task_id": "t1"}, {"claim_id": "c2", "task_id": "t1"}],
            {"c1": _label("c1", "adequate")},
        )


def test_render_context_markdown_lists_weak_examples() -> None:
    claims = [
        {"claim_id": "c1", "task_id": "t1", "claim_text": "...", "evidence_id": "e1"},
        {"claim_id": "c2", "task_id": "t1", "claim_text": "...", "evidence_id": "e2"},
    ]
    labels = {
        "c1": _label("c1", "strong", load_bearing="yes"),
        "c2": _label("c2", "weak", grounded="no", clause="Across five datasets"),
    }
    score = jpc.summarize(claims, labels)
    text = jpc.render_markdown(score, labels, claims)
    assert "# P3 context quality review" in text
    assert "`c2` **weak**" in text
    assert "不判断 finding 是否被证据支持" in text


def test_second_prompt_is_independent_and_has_same_schema() -> None:
    assert "independent second reviewer" in jpc.SYSTEM_PROMPT_B
    assert "Not a citation-support judgment" not in jpc.SYSTEM_PROMPT_B
    assert "NOT a citation-support judgment" in jpc.SYSTEM_PROMPT_B
    assert "context_quality" in jpc.SYSTEM_PROMPT_B
    assert "supported|partial|unsupported|unclear" not in jpc.SYSTEM_PROMPT_B
    assert jpc.PROMPT_PROFILES["a"] == jpc.SYSTEM_PROMPT
    assert jpc.PROMPT_PROFILES["b"] == jpc.SYSTEM_PROMPT_B
    assert jpc.PROFILE_SUFFIXES == {"a": "", "b": "_b", "a2": "_a2", "a3": "_a3"}
    assert jpc.PROMPT_PROFILES["a3"] == jpc.PROMPT_PROFILES["a2"]


def test_a2_prompt_only_adds_location_grounding() -> None:
    a2 = jpc.PROMPT_PROFILES["a2"]
    assert a2 != jpc.SYSTEM_PROMPT
    assert "page_label" in a2
    assert "section/page_label location metadata" in a2
    # Everything outside the two edited spans stays identical to A.
    assert a2.replace(
        "- source_title, section, page_label: bibliographic context plus the\n"
        "  evidence's printed location (section/appendix and page) in the source",
        "- source_title, section: bibliographic context",
    ).replace(
        "  setting, number, comparison) appears in evidence_text, source_excerpt, or\n"
        "  the evidence's section/page_label location metadata. A page number or\n"
        "  section/appendix label matching that printed location is grounded.\n"
        "  Do not use outside knowledge to fill a missing element.",
        "  setting, number, comparison) appears in evidence_text or source_excerpt.\n"
        "  Do not use outside knowledge to fill a missing element.",
    ) == jpc.SYSTEM_PROMPT


def test_claim_items_pass_location_metadata() -> None:
    packet = {
        "claims": [
            {
                "claim_id": "c1",
                "claim_text": "In Appendix C, ...",
                "evidence_text": "...",
                "source_title": "Paper",
                "section": "Appendix C",
                "page_label": "p.14",
                "source_excerpt": "...",
            }
        ]
    }
    items = jpc._claim_items(packet)
    assert items[0]["section"] == "Appendix C"
    assert items[0]["page_label"] == "p.14"
    # Older packets without location fields still work (empty strings).
    del packet["claims"][0]["section"]
    del packet["claims"][0]["page_label"]
    assert jpc._claim_items(packet)[0]["page_label"] == ""


def test_compare_context_labels_agreement_and_disagreement() -> None:
    claims = [
        {"claim_id": "c1", "task_id": "t1"},
        {"claim_id": "c2", "task_id": "t1"},
        {"claim_id": "c3", "task_id": "t2"},
    ]
    labels_a = {
        "c1": _label("c1", "strong", load_bearing="yes"),
        "c2": _label("c2", "adequate"),
        "c3": _label("c3", "weak", grounded="no", load_bearing="no"),
    }
    labels_b = {
        "c1": _label("c1", "strong", load_bearing="yes"),
        "c2": _label("c2", "adequate"),
        "c3": _label("c3", "strong", load_bearing="yes"),
    }
    result = cpc.compare(claims, labels_a, labels_b)
    assert result["n"] == 3
    assert result["agreement"] == pytest.approx(2 / 3)
    assert result["kappa"] == pytest.approx(0.5)
    assert result["pabak"] == pytest.approx(1 / 3)
    assert result["usable_binary_agreement"] == pytest.approx(2 / 3)
    assert result["load_bearing_agreement"] == pytest.approx(2 / 3)
    assert result["disagreement_ids"] == ["c3"]
    assert result["load_bearing_disagreement_ids"] == ["c3"]
    assert result["quality_disagreements"][0]["task_id"] == "t2"
    assert result["status"] == "MODEL_MODEL_STABILITY_ONLY"


def test_compare_rejects_missing_label() -> None:
    with pytest.raises(ValueError, match="missing"):
        cpc.compare(
            [{"claim_id": "c1", "task_id": "t1"}, {"claim_id": "c2", "task_id": "t1"}],
            {"c1": _label("c1", "adequate")},
            {"c1": _label("c1", "adequate"), "c2": _label("c2", "adequate")},
        )


def test_render_compare_markdown() -> None:
    claims = [{"claim_id": "c1", "task_id": "t1"}]
    labels_a = {"c1": _label("c1", "adequate")}
    labels_b = {"c1": _label("c1", "adequate")}
    result = cpc.compare(claims, labels_a, labels_b)
    text = cpc.render_markdown(result)
    assert "# P3 context rubric A/B comparison" in text
    assert "不是 human calibration" in text
    assert "load-bearing 分歧" in text


_REVIEW_TEMPLATE = """# 盲裁表

### 1. `c1`

- **你的裁决**：`[ 1] yes`  `[ ] no`  `[ ] unclear`
- **理由（可选）**：

### 2. `c2`

- **你的裁决**：`[ ] yes`  `[x ] no`  `[ ] unclear`
- **理由（可选）**：重复

### 3. `c3`

- **你的裁决**：`[ ] yes`  `[ ] no`  `[ ] unclear`
- **理由（可选）**：partial 应强调模块归属
"""


def test_parse_blind_review_boxes_and_partial_reason() -> None:
    rows = sph.parse_blind_review(_REVIEW_TEMPLATE)
    assert [r["claim_id"] for r in rows] == ["c1", "c2", "c3"]
    assert [r["verdict"] for r in rows] == ["yes", "no", "partial"]
    assert rows[2]["reason"].startswith("partial")


def test_parse_blind_review_rejects_unmarked_and_multimarked() -> None:
    unmarked = _REVIEW_TEMPLATE.replace(
        "partial 应强调模块归属", "没有给出裁决"
    )
    with pytest.raises(ValueError, match="no verdict"):
        sph.parse_blind_review(unmarked)
    multi = _REVIEW_TEMPLATE.replace(
        "`[ 1] yes`  `[ ] no`", "`[1] yes`  `[1] no`"
    )
    with pytest.raises(ValueError, match="multiple boxes"):
        sph.parse_blind_review(multi)


def test_score_human_exact_and_binary_agreement() -> None:
    rows = sph.parse_blind_review(_REVIEW_TEMPLATE)
    labels_a = {
        "c1": _label("c1", "strong", load_bearing="yes"),
        "c2": _label("c2", "strong", load_bearing="yes"),
        "c3": _label("c3", "strong", load_bearing="yes"),
    }
    labels_b = {
        "c1": _label("c1", "adequate", load_bearing="no"),
        "c2": _label("c2", "adequate", load_bearing="no"),
        "c3": _label("c3", "adequate", load_bearing="no"),
    }
    result = sph.score_human(
        rows, labels_a, labels_b, ["c1", "c2", "c3"], agreed_yes=4, total_claims=10
    )
    assert result["n"] == 3
    assert result["human_distribution"] == {"yes": 1, "no": 1, "unclear": 0, "partial": 1}
    assert result["A_exact_matches"] == 1
    assert result["B_exact_matches"] == 1
    assert result["binary_n"] == 2
    assert result["A_binary_matches"] == 1
    assert result["B_binary_matches"] == 1
    assert result["status"] == "HUMAN_ADJUDICATED_DISAGREEMENTS_ONLY"
    overlay = result["adjudicated_overlay"]
    assert overlay["adjudicated_yes"] == 5
    assert overlay["adjudicated_partial"] == 1
    assert overlay["adjudicated_no_or_unclear"] == 4
    text = sph.render_markdown(result)
    assert "人工盲裁评分" in text
    assert "不折算成 yes/no" in text


def test_score_human_rejects_id_mismatch() -> None:
    rows = sph.parse_blind_review(_REVIEW_TEMPLATE)
    labels = {c: _label(c, "adequate") for c in ("c1", "c2", "c3")}
    with pytest.raises(ValueError, match="id mismatch"):
        sph.score_human(rows, labels, labels, ["c1", "c2"])
