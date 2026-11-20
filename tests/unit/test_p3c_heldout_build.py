"""Tests for the P3c held-out packet builder (0 API, pure fixture inputs)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import p3c_heldout_build as hb  # noqa: E402


# --- fixture helpers ---------------------------------------------------------
def _finding(
    claim_text: str,
    *,
    evidence_id: str = "e_1",
    report_index: int = 1,
    source_title_in_report: str = "Source A",
) -> dict[str, object]:
    return {
        "report_index": report_index,
        "claim_text": claim_text,
        "evidence_id": evidence_id,
        "source_title_in_report": source_title_in_report,
    }


def _evidence(
    evidence_text: str,
    *,
    source_title: str = "Source A",
    chunk_text: str | None = None,
    evidence_id: str = "e_1",
) -> dict[str, object]:
    return {
        "evidence_id": evidence_id,
        "evidence_text": evidence_text,
        "source_title": source_title,
        "chunk_text": chunk_text if chunk_text is not None else evidence_text,
        "section": "Abstract",
        "char_start": 0,
        "char_end": len(evidence_text),
        "source_local_path": "fixture.html",
        "run_id": "run_fixture",
    }


def _record(
    claim_text: str,
    evidence_text: str,
    *,
    evidence_id: str = "e_1",
    task_id: str = "task_a",
    source_title: str = "Source A",
    report_index: int = 1,
) -> dict[str, object]:
    finding = _finding(
        claim_text, evidence_id=evidence_id, report_index=report_index,
        source_title_in_report=source_title,
    )
    evidence = _evidence(
        evidence_text, source_title=source_title, evidence_id=evidence_id,
    )
    return hb.record_from_finding(
        finding, evidence, task_id=task_id, run_id="run_fixture", report_mode="llm"
    )


# --- context window ----------------------------------------------------------
def test_context_window_located_middle_sentence() -> None:
    chunk = "First sentence sets the background. Middle sentence is the cited evidence here. Last sentence closes the paragraph."
    window = hb.build_context_window("Middle sentence is the cited evidence here.", chunk)
    assert window["context_missing"] is False
    assert window["context_before"] == "First sentence sets the background."
    assert window["context_sentence"] == "Middle sentence is the cited evidence here."
    assert window["context_after"] == "Last sentence closes the paragraph."


def test_context_window_first_sentence_has_no_before() -> None:
    chunk = "Cited opening sentence. A following second sentence."
    window = hb.build_context_window("Cited opening sentence.", chunk)
    assert window["context_before"] is None
    assert window["context_after"] == "A following second sentence."
    assert window["context_missing"] is False


def test_context_window_missing_marks_null_fields() -> None:
    chunk = "Unrelated prose that talks about a completely different topic."
    window = hb.build_context_window(
        "A target sentence that never appears anywhere in this chunk.", chunk
    )
    assert window["context_missing"] is True
    assert window["context_before"] is None
    assert window["context_after"] is None
    assert window["context_sentence"].startswith("A target sentence")
    assert window["context_missing_reason"]


def test_sentence_split_is_deterministic() -> None:
    text = "One. Two! Three? Four five."
    assert hb.sentence_split(text) == ["One.", "Two!", "Three?", "Four five."]
    assert hb.sentence_split("") == []


# --- risk tags: one positive and one negative per category --------------------
def test_footnote_tag_positive_and_negative() -> None:
    positive = hb.detect_risk_tags(
        claim_text="The model improves PSNR by 1.2 dB [3].",
        evidence_text="The model improves PSNR by 1.2 dB [3].",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "footnote" in positive

    negative = hb.detect_risk_tags(
        claim_text="The model improves PSNR by 1.2 dB.",
        evidence_text="The model improves PSNR by 1.2 dB.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "footnote" not in negative


def test_tradeoff_tag_positive_and_negative() -> None:
    positive = hb.detect_risk_tags(
        claim_text="This gain comes at the cost of higher inference latency.",
        evidence_text="This gain comes at the cost of higher inference latency.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "trade-off" in positive

    negative = hb.detect_risk_tags(
        claim_text="The model reduces parameters by 20 percent.",
        evidence_text="The model reduces parameters by 20 percent.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "trade-off" not in negative


def test_qualifier_tag_positive_and_negative() -> None:
    positive = hb.detect_risk_tags(
        claim_text="The reported PSNR holds under the ablated setting.",
        evidence_text="The reported PSNR holds under the ablated setting.",
        context_before="We swept the split ratio and added noise to the configuration.",
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "qualifier" in positive

    negative = hb.detect_risk_tags(
        claim_text="The reported PSNR holds under the ablated setting.",
        evidence_text="The reported PSNR holds under the ablated setting.",
        context_before="The method was originally introduced in prior work.",
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "qualifier" not in negative


def test_table_figure_tag_positive_and_negative() -> None:
    positive = hb.detect_risk_tags(
        claim_text="As shown in Table 2, PSNR drops by 0.4 dB.",
        evidence_text="As shown in Table 2, PSNR drops by 0.4 dB.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "table" in positive

    negative = hb.detect_risk_tags(
        claim_text="PSNR drops by 0.4 dB on the benchmark.",
        evidence_text="PSNR drops by 0.4 dB on the benchmark.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "table" not in negative


def test_cross_source_tag_positive_and_negative() -> None:
    positive = hb.detect_risk_tags(
        claim_text="The method reaches state-of-the-art results.",
        evidence_text="The method reaches state-of-the-art results.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source B",
    )
    assert "cross-source" in positive

    negative = hb.detect_risk_tags(
        claim_text="The method reaches state-of-the-art results.",
        evidence_text="The method reaches state-of-the-art results.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "cross-source" not in negative


def test_verbatim_tag_positive_and_negative() -> None:
    positive = hb.detect_risk_tags(
        claim_text="Comprehensive evaluations demonstrate state-of-the-art restoration quality.",
        evidence_text="Comprehensive evaluations demonstrate state-of-the-art restoration quality.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "verbatim" in positive

    negative = hb.detect_risk_tags(
        claim_text="The novel fusion strategy strengthens local and global interactions.",
        evidence_text="Comprehensive evaluations demonstrate state-of-the-art restoration quality.",
        context_before=None,
        claim_source_title="Source A",
        evidence_source_title="Source A",
    )
    assert "verbatim" not in negative


def test_risk_score_weights_and_ordering() -> None:
    assert hb.risk_score(["verbatim"]) == hb.RISK_TAG_WEIGHTS["verbatim"]
    verbatim_plus = hb.risk_score(["verbatim", "footnote"])
    single = hb.risk_score(["footnote"])
    assert verbatim_plus > single
    ordered = sorted(
        [hb.risk_score(["footnote"]), hb.risk_score(["verbatim", "table"])],
        reverse=True,
    )
    assert ordered[0] > ordered[1]


# --- blind duplicates ---------------------------------------------------------
def _n_records(n: int) -> list[dict[str, object]]:
    return [
        _record(
            f"Claim number {i} describes a distinct quantitative result.",
            f"Evidence sentence number {i} backs the claim text.",
            evidence_id=f"e_{i:03d}",
            task_id=f"task_{i:02d}",
            report_index=i + 1,
        )
        for i in range(n)
    ]


def test_blind_duplicate_ratio_and_traceability() -> None:
    originals = _n_records(20)
    duplicates = hb.select_blind_duplicates(originals, ratio=0.12, seed=hb.DEFAULT_SEED)
    assert len(duplicates) == round(20 * 0.12)

    original_ids = {c["claim_id"] for c in originals}
    for dup in duplicates:
        assert dup["claim_id"].startswith("dup:")
        assert dup["duplicate_of"] in original_ids
        original = next(c for c in originals if c["claim_id"] == dup["duplicate_of"])
        assert dup["claim_text"] == original["claim_text"]
        assert dup["evidence_id"] == original["evidence_id"]


def test_blind_duplicates_are_deterministic_per_seed() -> None:
    originals = _n_records(20)
    first = {d["claim_id"] for d in hb.select_blind_duplicates(originals, ratio=0.12, seed=7)}
    second = {d["claim_id"] for d in hb.select_blind_duplicates(originals, ratio=0.12, seed=7)}
    assert first == second


# --- dev double dedup --------------------------------------------------------
def test_dedup_text_match_same_sentence_different_evidence() -> None:
    dev = [
        {"claim_id": "x2:report:t1:01", "claim_text": "Shared sentence about PSNR gains.", "evidence_id": "e_dev_a"},
    ]
    index = hb.index_dev_claims(dev)
    incoming = [
        _record("Shared sentence about PSNR gains.", "Evidence wording differs here.", evidence_id="e_new_x"),
    ]
    kept, overlaps = hb.dedup_against_dev(incoming, index)
    assert kept == []
    assert len(overlaps) == 1
    assert overlaps[0]["reasons"] == ["text_match"]
    assert overlaps[0]["hit_dev_text_ids"] == ["x2:report:t1:01"]
    assert len(overlaps[0]["norm_hash"]) == 16


def test_dedup_evidence_match_same_evidence_different_sentence() -> None:
    dev = [
        {"claim_id": "exp:ledger:t2:02", "claim_text": "A different ledger sentence.", "evidence_id": "e_dev_b"},
    ]
    index = hb.index_dev_claims(dev)
    incoming = [
        _record("Brand new wording never seen before.", "A different ledger sentence.", evidence_id="e_dev_b"),
    ]
    kept, overlaps = hb.dedup_against_dev(incoming, index)
    assert kept == []
    assert overlaps[0]["reasons"] == ["evidence_id_match"]
    assert overlaps[0]["hit_dev_evidence_ids"] == ["exp:ledger:t2:02"]


def test_dedup_fresh_claim_is_kept() -> None:
    dev = [
        {"claim_id": "x2:report:t1:01", "claim_text": "Shared sentence about PSNR gains.", "evidence_id": "e_dev_a"},
    ]
    index = hb.index_dev_claims(dev)
    incoming = [
        _record("Completely novel claim statement with fresh numbers.", "Fresh evidence wording.", evidence_id="e_new_y"),
    ]
    kept, overlaps = hb.dedup_against_dev(incoming, index)
    assert len(kept) == 1
    assert overlaps == []


# --- field completeness -------------------------------------------------------
def test_record_keeps_dev_fields_and_adds_heldout_fields() -> None:
    record = _record("A held-out claim sentence.", "The matching evidence sentence.")
    for field in hb.REQUIRED_FIELDS:
        assert field in record, f"missing {field}"
    for field in hb.CONTEXT_FIELDS:
        assert field in record, f"missing {field}"
    for field in hb.RISK_FIELDS:
        assert field in record, f"missing {field}"
    assert record["claim_id"].startswith("ho:")
    assert isinstance(record["risk_tags"], list)
    assert isinstance(record["risk_score"], int)


def test_packet_top_level_shape(tmp_path: Path) -> None:
    record = _record("A held-out claim sentence.", "The matching evidence sentence.")
    hb.write_packet([record], tmp_path, hb.DB_PATH)
    payload = json.loads((tmp_path / "packet.json").read_text(encoding="utf-8"))
    assert set(payload.keys()) == {"claims", "schema", "scope", "source_db"}
    assert len(payload["claims"]) == 1


# --- leak scan ----------------------------------------------------------------
def test_no_forbidden_keys_or_literals() -> None:
    record = _record("A held-out claim sentence.", "The matching evidence sentence.")
    record["risk_tags"] = ["verbatim"]
    record["risk_score"] = 2
    scan = hb.anti_leak_scan([record])
    assert scan["clean"] is True
    assert scan["forbidden_hits"] == []
    raw = json.dumps({"claims": [record]}, ensure_ascii=False)
    for literal in hb.FORBIDDEN_LITERALS:
        assert f'"{literal}"' not in raw
    for key in record:
        assert key not in hb.FORBIDDEN_KEYS


# --- CSV sheet ----------------------------------------------------------------
def test_sheet_single_line_label_empty_and_duplicate_masked(tmp_path: Path) -> None:
    originals = _n_records(4)
    duplicates = hb.select_blind_duplicates(originals, ratio=0.5, seed=3)
    hb.write_sheet(originals + duplicates, tmp_path)

    rows = list(csv.reader((tmp_path / "annotation_sheet.csv").open(encoding="utf-8")))
    assert rows[0] == [
        "claim_id", "claim_text", "source_title", "evidence_text",
        "context_before", "context_sentence", "context_after", "label", "notes",
    ]
    assert len(rows) == len(originals) + len(duplicates) + 1

    original_ids = {c["claim_id"] for c in originals}
    for row in rows[1:]:
        assert row[7] == ""  # label
        assert row[8] == ""  # notes
        for cell in row:
            assert "\n" not in cell and "\r" not in cell
        for cell in row[4:7]:
            assert len(cell) <= hb.CONTEXT_LIMIT
        # No duplicate marker survives into the CSV.
        assert "dup:" not in row[0]
        assert row[0] in original_ids

    # The duplicate row carries identical visible content to its original.
    by_text = {row[1]: row for row in rows[1:]}
    for dup in duplicates:
        visible = by_text[dup["claim_text"]]
        assert visible[0] == dup["duplicate_of"]
        assert "duplicate_of" not in rows[0]


def test_sheet_long_context_is_truncated(tmp_path: Path) -> None:
    record = _record("Claim one.", "Evidence one.")
    record["context_before"] = "word " * 200
    hb.write_sheet([record], tmp_path)
    rows = list(csv.reader((tmp_path / "annotation_sheet.csv").open(encoding="utf-8")))
    assert len(rows[1][4]) <= hb.CONTEXT_LIMIT
