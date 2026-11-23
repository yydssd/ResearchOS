"""Contract tests for the v3.5 LLM three-agent scorer.

All fixtures are synthesized under tmp_path; no real annotation file is read.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from scripts import score_llm_tri_agent_v35 as scorer

LABELS = ["supported", "partial", "unsupported"]
ALL_IDS = [f"HB-{index:03d}" for index in range(1, 89)]
DUP_PAIRS = [(f"HB-{index:03d}", f"HB-{40 + index:03d}") for index in range(1, 9)]
DUP_IDS = {cid for pair in DUP_PAIRS for cid in pair}


def _sheet_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    dup_text = {left: f"duplicate claim {index}" for index, (left, right) in enumerate(DUP_PAIRS, start=1)}
    dup_text.update({right: f"duplicate claim {index}" for index, (left, right) in enumerate(DUP_PAIRS, start=1)})
    for cid in ALL_IDS:
        rows.append(
            {
                "blind_id": cid,
                "claim_text": dup_text.get(cid, f"unique claim {cid}"),
                "evidence_text": f"evidence for {cid}",
                "source_title": "Test Paper",
                "section": "p.1",
                "source_excerpt": f"excerpt {cid}",
                "label": "",
                "notes": "",
            }
        )
    return rows


def _write_sheet(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _packet_claims(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        {
            "claim_id": row["blind_id"],
            "task_id": row["blind_id"],
            "run_id": "v35-llm-tri-agent-test",
            "claim_text": row["claim_text"],
            "evidence_text": row["evidence_text"],
            "source_title": row["source_title"],
            "section": row["section"],
            "source_excerpt": row["source_excerpt"],
        }
        for row in rows
    ]


def _label_file(
    path: Path,
    annotator: str,
    labels: dict[str, str],
    sheet_sha: str,
    packet_sha: str,
    *,
    reasons: dict[str, str] | None = None,
    annotator_field: str | None = None,
    sheet_sha_field: str | None = None,
    packet_sha_field: str | None = None,
) -> None:
    reasons = reasons or {cid: f"reason {cid}" for cid in labels}
    payload = {
        "schema": scorer.LABEL_SCHEMA,
        "annotator": annotator_field or annotator,
        "source_sheet_sha256": sheet_sha_field or sheet_sha,
        "packet_sha256": packet_sha_field or packet_sha,
        "labels": labels,
        "reasons": reasons,
        "counts": {label: sum(v == label for v in labels.values()) for label in LABELS},
        "unclear_flagged": [],
        "annotated_rows": 88,
        "self_check": {},
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _reviewer_file(
    path: Path,
    decisions: dict[str, tuple[str, str]],
    *,
    override_reasons: dict[str, str] | None = None,
) -> None:
    items = []
    for cid in ALL_IDS:
        final_label, decision = decisions[cid]
        items.append(
            {
                "claim_id": cid,
                "final_label": final_label,
                "decision": decision,
                "reason": f"reviewer reason {cid}",
                "override_reason": (override_reasons or {}).get(cid, "override detail"),
            }
        )
    payload = {
        "schema": scorer.REVIEWER_SCHEMA,
        "reviewer": "D",
        "inputs": {"A_sha256": "x", "B_sha256": "x", "C_sha256": "x"},
        "items": items,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _base_labels(label: str = "supported") -> dict[str, str]:
    return {cid: label for cid in ALL_IDS}


def _make_fixture(
    tmp_path: Path,
    *,
    a_labels: dict[str, str] | None = None,
    b_labels: dict[str, str] | None = None,
    c_labels: dict[str, str] | None = None,
    reviewer: Path | None = None,
) -> dict[str, Path]:
    rows = _sheet_rows()
    sheet_path = tmp_path / "sheet.csv"
    _write_sheet(sheet_path, rows)
    sheet_sha = hashlib.sha256(sheet_path.read_bytes()).hexdigest()

    packet_path = tmp_path / "judge_A.json"
    packet_payload = {
        "schema": "p3c_v35_llm_tri_agent_packet_v1",
        "source_sheet": str(sheet_path),
        "source_sheet_sha256": sheet_sha,
        "claims": _packet_claims(rows),
    }
    packet_path.write_text(json.dumps(packet_payload, ensure_ascii=False), encoding="utf-8")
    packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()

    labels_dir = tmp_path / "labels"
    labels_dir.mkdir()
    for letter, labels in (
        ("A", a_labels or _base_labels()),
        ("B", b_labels or _base_labels()),
        ("C", c_labels or _base_labels()),
    ):
        _label_file(labels_dir / f"agent_{letter}_labels.json", letter, labels, sheet_sha, packet_sha)

    return {
        "sheet": sheet_path,
        "packet": packet_path,
        "labels_dir": labels_dir,
        "reviewer": reviewer,
        "sheet_sha": sheet_sha,
        "packet_sha": packet_sha,
    }


def _score(fixture: dict[str, Path], reviewer: Path | None = None) -> dict:
    return scorer.build_report(
        sheet_path=fixture["sheet"],
        packet_path=fixture["packet"],
        labels_dir=fixture["labels_dir"],
        annotators=["A", "B", "C"],
        reviewer_path=reviewer or fixture["reviewer"],
    )


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_happy_path_metrics_and_outputs(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    reviewer_path = tmp_path / "reviewer_D_labels.json"
    _reviewer_file(reviewer_path, {cid: ("supported", "follow_majority") for cid in ALL_IDS})

    report = _score(fixture, reviewer_path)

    assert report["validation"]["total_rows"] == 88
    assert report["validation"]["unique_claims"] == 80
    assert report["validation"]["duplicate_groups"] == 8
    assert report["unanimous"]["rows_88"] == {"agree": 88, "total": 88, "rate": 1.0}
    assert report["unanimous"]["unique_80"]["agree"] == 80
    ab = report["pairwise"]["rows_88"]["A-B"]
    assert ab["agree"] == 88 and ab["cohens_kappa"] == 1.0 and ab["pabak"] == 1.0
    assert report["majority"]["rows_88"]["counts"]["supported"] == 88
    assert report["majority"]["rows_88"]["counts"]["split"] == 0
    assert report["reviewer"]["agree_with_majority"]["agree"] == 88
    assert report["reviewer"]["agree_with_unanimous"]["agree"] == 88

    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    changes_csv = tmp_path / "changes.csv"
    user_csv = tmp_path / "user_review.csv"
    labels_out = tmp_path / "labels_out.json"

    scorer.write_reviewer_changes(report, changes_csv)
    scorer.write_user_review_csv(report, user_csv)
    packet_claims = _packet_claims(_sheet_rows())
    # Rebuild maps from fixture label files for the labels-out builder.
    labels_dir = fixture["labels_dir"]
    maps: dict[str, dict[str, str]] = {}
    reasons_maps: dict[str, dict[str, str]] = {}
    for letter in ("A", "B", "C"):
        raw = json.loads((labels_dir / f"agent_{letter}_labels.json").read_text(encoding="utf-8"))
        maps[letter] = raw["labels"]
        reasons_maps[letter] = raw["reasons"]
    reviewer_entries = json.loads(reviewer_path.read_text(encoding="utf-8"))["items"]
    reviewer_map = {item["claim_id"]: item for item in reviewer_entries}
    payload = scorer.build_labels_out(
        report, packet_claims, maps, reasons_maps, reviewer_map, ["A", "B", "C"]
    )
    scorer.write_labels_out(labels_out, payload)

    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    out_md.write_text(scorer.render_markdown(report), encoding="utf-8")

    saved = json.loads(labels_out.read_text(encoding="utf-8"))
    assert saved["status"] == scorer.PENDING_STATUS
    assert saved["effective"] is False
    assert saved["evidence_class"] == scorer.EVIDENCE_CLASS
    assert saved["human_confirmed"] is False
    assert saved["human_blind"] is False
    assert saved["comparable_to_v33_human_gold"] is False
    assert saved["p8_status"] == "unchanged"
    assert len(saved["items"]) == 80
    assert saved["counts"]["supported"] == 80
    dup_items = [item for item in saved["items"] if item["duplicate_ids"]]
    assert len(dup_items) == 8
    assert all(len(item["duplicate_ids"]) == 1 for item in dup_items)
    assert len(saved["duplicate_pairs"]) == 8
    assert "repro" in report
    assert out_md.exists() and out_json.exists()
    assert changes_csv.exists() and user_csv.exists()


# ---------------------------------------------------------------------------
# Negative validation cases
# ---------------------------------------------------------------------------


def test_missing_label_row_rejected(tmp_path: Path) -> None:
    labels = _base_labels()
    del labels["HB-007"]
    fixture = _make_fixture(tmp_path, a_labels=labels)
    with pytest.raises(scorer.ScoreError, match="missing"):
        _score(fixture)


def test_extra_label_id_rejected(tmp_path: Path) -> None:
    labels = _base_labels()
    labels["HB-999"] = "supported"
    fixture = _make_fixture(tmp_path, a_labels=labels)
    with pytest.raises(scorer.ScoreError, match="extra"):
        _score(fixture)


def test_invalid_label_rejected(tmp_path: Path) -> None:
    labels = _base_labels()
    labels["HB-003"] = "maybe"
    fixture = _make_fixture(tmp_path, a_labels=labels)
    with pytest.raises(scorer.ScoreError, match="invalid label"):
        _score(fixture)


def test_empty_reason_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw_path = fixture["labels_dir"] / "agent_A_labels.json"
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    raw["reasons"]["HB-003"] = "   "
    raw_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(scorer.ScoreError, match="non-empty"):
        _score(fixture)


def test_annotator_field_mismatch_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw_path = fixture["labels_dir"] / "agent_A_labels.json"
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    raw["annotator"] = "B"
    raw_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(scorer.ScoreError, match="annotator field"):
        _score(fixture)


def test_sheet_hash_mismatch_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    rows = _sheet_rows()
    rows[0]["evidence_text"] = "tampered evidence"
    _write_sheet(fixture["sheet"], rows)
    with pytest.raises(scorer.ScoreError, match="source_sheet_sha256"):
        _score(fixture)


def test_packet_hash_mismatch_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw = json.loads(fixture["packet"].read_text(encoding="utf-8"))
    raw["claims"][0]["evidence_text"] = "tampered"
    fixture["packet"].write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(scorer.ScoreError, match="packet_sha256"):
        _score(fixture)


def test_packet_duplicate_claim_id_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw = json.loads(fixture["packet"].read_text(encoding="utf-8"))
    raw["claims"][1]["claim_id"] = raw["claims"][0]["claim_id"]
    fixture["packet"].write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(scorer.ScoreError, match="duplicate claim_id"):
        _score(fixture)


def test_duplicate_group_count_mismatch_rejected(tmp_path: Path) -> None:
    # Only 7 duplicate pairs: 14 duplicated rows + 74 singles = 88 rows.
    rows = _sheet_rows()
    for index, (left, right) in enumerate(DUP_PAIRS):
        if index == 7:
            rows[int(right.split("-")[1]) - 1]["claim_text"] = f"unique claim {right}"
    sheet_path = tmp_path / "sheet.csv"
    _write_sheet(sheet_path, rows)
    sheet_sha = hashlib.sha256(sheet_path.read_bytes()).hexdigest()
    packet_path = tmp_path / "judge_A.json"
    packet_path.write_text(
        json.dumps(
            {"schema": "p3c_v35_llm_tri_agent_packet_v1", "claims": _packet_claims(rows)},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()
    labels_dir = tmp_path / "labels"
    labels_dir.mkdir()
    for letter in ("A", "B", "C"):
        _label_file(labels_dir / f"agent_{letter}_labels.json", letter, _base_labels(), sheet_sha, packet_sha)
    with pytest.raises(scorer.ScoreError, match="duplicate groups"):
        scorer.build_report(
            sheet_path=sheet_path,
            packet_path=packet_path,
            labels_dir=labels_dir,
            annotators=["A", "B", "C"],
            reviewer_path=None,
        )


# ---------------------------------------------------------------------------
# Consistency, agreement hand calculations
# ---------------------------------------------------------------------------


def test_duplicate_self_consistency_counts(tmp_path: Path) -> None:
    b_labels = _base_labels()
    left, right = DUP_PAIRS[0]
    b_labels[right] = "partial"  # B breaks the first duplicate pair
    fixture = _make_fixture(tmp_path, b_labels=b_labels)
    report = _score(fixture)

    assert report["self_consistency"]["per_annotator"]["A"]["matches"] == 8
    assert report["self_consistency"]["per_annotator"]["B"]["matches"] == 7
    assert report["self_consistency"]["per_annotator"]["B"]["rate"] == pytest.approx(7 / 8)
    first = report["self_consistency"]["details"][0]
    assert first["claim_ids"] == [left, right]
    assert first["annotators"]["A"]["match"] is True
    assert first["annotators"]["B"]["match"] is False


def test_kappa_and_pabak_hand_computed() -> None:
    pairs = [
        ("supported", "supported"),
        ("supported", "supported"),
        ("partial", "partial"),
        ("partial", "partial"),
        ("supported", "partial"),
        ("partial", "supported"),
    ]
    kappa = scorer.cohens_kappa(pairs)
    # Po = 4/6 = 2/3; Pe = (3*3 + 3*3)/36 = 0.5; kappa = (2/3 - 0.5)/0.5 = 1/3.
    assert kappa["agree"] == 4
    assert kappa["observed"] == pytest.approx(2 / 3)
    assert kappa["chance"] == pytest.approx(0.5)
    assert kappa["kappa"] == pytest.approx(1 / 3)

    pabak = scorer.pabak(pairs)
    # 3-class PABAK = (3*Po - 1)/2 = (2 - 1)/2 = 0.5.
    assert pabak["pabak"] == pytest.approx(0.5)

    # Explicit guard against the binary formula 2Po-1: at Po=0.5 the 3-class
    # PABAK is 0.25, not 0.0.
    half_pairs = [("supported", "supported")] * 3 + [("supported", "partial")] * 3
    assert scorer.pabak(half_pairs)["observed"] == pytest.approx(0.5)
    assert scorer.pabak(half_pairs)["pabak"] == pytest.approx(0.25)


# ---------------------------------------------------------------------------
# Reviewer change classification
# ---------------------------------------------------------------------------


def _make_split_fixture(tmp_path: Path) -> dict[str, Path]:
    a_labels = _base_labels()
    b_labels = _base_labels()
    c_labels = _base_labels()
    # HB-001: 2-1 majority supported, reviewer overrides to partial.
    c_labels["HB-001"] = "partial"
    # HB-002: three-way split, reviewer picks supported.
    b_labels["HB-002"] = "partial"
    c_labels["HB-002"] = "unsupported"
    # HB-003: three-way split, no reviewer preference exercised.
    a_labels["HB-003"] = "partial"
    b_labels["HB-003"] = "unsupported"
    return _make_fixture(
        tmp_path, a_labels=a_labels, b_labels=b_labels, c_labels=c_labels
    )


def test_change_type_override_and_both(tmp_path: Path) -> None:
    fixture = _make_split_fixture(tmp_path)
    decisions = {cid: ("supported", "follow_majority") for cid in ALL_IDS}
    decisions["HB-001"] = ("partial", "override")
    decisions["HB-002"] = ("supported", "override")
    reviewer_path = tmp_path / "reviewer_D_labels.json"
    _reviewer_file(reviewer_path, decisions, override_reasons={"HB-001": "scope overreach", "HB-002": "evidence supports"})

    report = _score(fixture, reviewer_path)
    by_id = {row["claim_id"]: row for row in report["changes"]}

    assert by_id["HB-001"]["change_type"] == "override_majority"
    assert by_id["HB-001"]["majority_label"] == "supported"
    assert by_id["HB-001"]["reviewer_label"] == "partial"
    assert "scope overreach" in by_id["HB-001"]["reviewer_reason"]
    assert by_id["HB-001"]["split_pattern"] == "A:supported;B:supported;C:partial"

    assert by_id["HB-002"]["change_type"] == "both"
    assert by_id["HB-002"]["majority_label"] == "split"
    assert by_id["HB-002"]["split_pattern"] == "A:supported;B:partial;C:unsupported"

    # HB-003 is also a split; with a reviewer present it counts as both as well.
    assert by_id["HB-003"]["change_type"] == "both"


def test_change_type_three_way_split_without_reviewer(tmp_path: Path) -> None:
    fixture = _make_split_fixture(tmp_path)
    report = _score(fixture, None)
    by_id = {row["claim_id"]: row for row in report["changes"]}
    assert by_id["HB-002"]["change_type"] == "three_way_split"
    assert by_id["HB-003"]["change_type"] == "three_way_split"
    # Without a reviewer, the 2-1 majority row HB-001 is not a change entry.
    assert "HB-001" not in by_id


def test_user_review_csv_columns_and_empty_values(tmp_path: Path) -> None:
    fixture = _make_split_fixture(tmp_path)
    report = _score(fixture, None)
    user_csv = tmp_path / "user_review.csv"
    scorer.write_user_review_csv(report, user_csv)

    with user_csv.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == scorer.CHANGE_COLUMNS + scorer.USER_REVIEW_EXTRA
        rows = list(reader)
    assert rows
    for row in rows:
        assert row["user_decision"] == ""
        assert row["user_final_label"] == ""
        assert row["user_notes"] == ""


# ---------------------------------------------------------------------------
# Guard rails
# ---------------------------------------------------------------------------


def test_guard_rejects_effective_true() -> None:
    bad = {
        "status": scorer.PENDING_STATUS,
        "effective": True,
        "evidence_class": scorer.EVIDENCE_CLASS,
        "human_confirmed": False,
        "human_blind": False,
        "comparable_to_v33_human_gold": False,
    }
    with pytest.raises(scorer.ScoreError, match="effective"):
        scorer.guard_labels_out(bad)


def test_guard_rejects_human_blind_marker() -> None:
    bad = {
        "status": "HUMAN_BLIND",
        "effective": False,
        "evidence_class": "LLM_TRI_AGENT_GOLD",
        "human_confirmed": False,
        "human_blind": False,
        "comparable_to_v33_human_gold": False,
    }
    with pytest.raises(scorer.ScoreError, match="HUMAN_BLIND"):
        scorer.guard_labels_out(bad)


def test_guard_rejects_v33_equivalence() -> None:
    bad = {
        "status": scorer.PENDING_STATUS,
        "effective": False,
        "evidence_class": scorer.EVIDENCE_CLASS,
        "human_confirmed": False,
        "human_blind": False,
        "comparable_to_v33_human_gold": True,
    }
    with pytest.raises(scorer.ScoreError, match="v33"):
        scorer.guard_labels_out(bad)


def test_reviewer_override_requires_reason(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    reviewer_path = tmp_path / "reviewer_D_labels.json"
    decisions = {cid: ("supported", "follow_majority") for cid in ALL_IDS}
    decisions["HB-001"] = ("partial", "override")
    _reviewer_file(reviewer_path, decisions, override_reasons={"HB-001": ""})
    with pytest.raises(scorer.ScoreError, match="override_reason"):
        _score(fixture, reviewer_path)


def test_cli_main_writes_outputs(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    out_json = tmp_path / "report.json"
    out_md = tmp_path / "report.md"
    changes_csv = tmp_path / "changes.csv"
    user_csv = tmp_path / "user.csv"
    labels_out = tmp_path / "labels.json"
    exit_code = scorer.main(
        [
            "--sheet", str(fixture["sheet"]),
            "--packet", str(fixture["packet"]),
            "--labels-dir", str(fixture["labels_dir"]),
            "--out-json", str(out_json),
            "--out-md", str(out_md),
            "--reviewer-changes-csv", str(changes_csv),
            "--user-review-csv", str(user_csv),
            "--labels-out", str(labels_out),
        ]
    )
    assert exit_code == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["guard"]["effective"] is False
    assert "score_llm_tri_agent_v35.py" in report["repro"]["command"]
    saved = json.loads(labels_out.read_text(encoding="utf-8"))
    assert saved["status"] == scorer.PENDING_STATUS
    assert len(saved["items"]) == 80


# ---------------------------------------------------------------------------
# Phase 3: user finalize path and disagreement materials
# ---------------------------------------------------------------------------


def _disagreement_fixture(tmp_path: Path) -> tuple[dict[str, Path], Path]:
    a = _base_labels()
    b = _base_labels()
    c = _base_labels()
    # HB-001: supported / partial / partial -> majority partial (reviewer overrides to unsupported)
    b["HB-001"] = "partial"
    c["HB-001"] = "partial"
    # HB-002: partial / unsupported / unsupported -> majority unsupported
    a["HB-002"] = "partial"
    b["HB-002"] = "unsupported"
    c["HB-002"] = "unsupported"
    # HB-003: partial / partial / unsupported -> majority partial
    a["HB-003"] = "partial"
    b["HB-003"] = "partial"
    c["HB-003"] = "unsupported"
    fixture = _make_fixture(tmp_path, a_labels=a, b_labels=b, c_labels=c)
    decisions: dict[str, tuple[str, str]] = {}
    for cid in ALL_IDS:
        if cid == "HB-001":
            decisions[cid] = ("unsupported", "override")
        elif cid == "HB-002":
            decisions[cid] = ("unsupported", "follow_majority")
        elif cid == "HB-003":
            decisions[cid] = ("partial", "follow_majority")
        else:
            decisions[cid] = ("supported", "follow_majority")
    reviewer_path = tmp_path / "reviewer_D_labels.json"
    _reviewer_file(reviewer_path, decisions, override_reasons={"HB-001": "diverges from majority"})
    return fixture, reviewer_path


def test_promote_happy_path(tmp_path: Path) -> None:
    fixture, reviewer_path = _disagreement_fixture(tmp_path)
    report = _score(fixture, reviewer_path)
    assert report["disagreements"]["total_rows"] == 3
    assert report["disagreements"]["unique_claims"] == 3

    user_csv = tmp_path / "user_review.csv"
    decisions = {
        "HB-001": {
            "user_decision": "accept",
            "user_final_label": "unsupported",
            "user_notes": "接受审验 D 的 override",
        }
    }
    scorer.write_user_review_csv(report, user_csv, decisions)

    out_json = tmp_path / "report.json"
    out_md = tmp_path / "report.md"
    labels_out = tmp_path / "labels.json"
    dis_csv = tmp_path / "disagreements.csv"
    dis_md = tmp_path / "disagreements.md"
    exit_code = scorer.main(
        [
            "--sheet", str(fixture["sheet"]),
            "--packet", str(fixture["packet"]),
            "--labels-dir", str(fixture["labels_dir"]),
            "--reviewer", str(reviewer_path),
            "--promote",
            "--user-review-csv", str(user_csv),
            "--out-json", str(out_json),
            "--out-md", str(out_md),
            "--labels-out", str(labels_out),
            "--disagreements-csv", str(dis_csv),
            "--disagreements-md", str(dis_md),
        ]
    )
    assert exit_code == 0

    saved = json.loads(labels_out.read_text(encoding="utf-8"))
    assert saved["status"] == scorer.REVIEWED_STATUS
    assert saved["user_confirmed"] is True
    assert saved["effective"] is True
    assert saved["evidence_class"] == scorer.EVIDENCE_CLASS
    assert saved["human_confirmed"] is False
    assert saved["human_blind"] is False
    assert saved["comparable_to_v33_human_gold"] is False
    assert saved["p8_status"] == "unchanged"
    item014 = next(item for item in saved["items"] if item["claim_id"] == "HB-001")
    assert item014["final_label"] == "unsupported"
    assert item014["provenance"] == "user_accepted_reviewer"

    final_report = json.loads(out_json.read_text(encoding="utf-8"))
    ur = final_report["user_review"]
    assert ur["status"] == scorer.REVIEWED_STATUS
    assert ur["source"]["decisions"] == 1
    assert ur["source"]["accept"] == 1
    assert ur["source"]["reject"] == 0

    with dis_csv.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == scorer.DISAGREEMENT_COLUMNS
        rows = list(reader)
    assert len(rows) == 3
    assert all(row["row_kind"] == "unique" for row in rows)
    md = dis_md.read_text(encoding="utf-8")
    assert "HB-001" in md and "HB-002" in md and "HB-003" in md
    unique_sections = [ln for ln in md.splitlines() if ln.startswith("### ")]
    assert len(unique_sections) == report["disagreements"]["unique_claims"] == 3


def test_promote_requires_user_review(tmp_path: Path) -> None:
    fixture, reviewer_path = _disagreement_fixture(tmp_path)
    with pytest.raises(scorer.ScoreError, match="--promote requires"):
        scorer.main(
            [
                "--sheet", str(fixture["sheet"]),
                "--packet", str(fixture["packet"]),
                "--labels-dir", str(fixture["labels_dir"]),
                "--reviewer", str(reviewer_path),
                "--promote",
                "--out-json", str(tmp_path / "r.json"),
                "--out-md", str(tmp_path / "r.md"),
            ]
        )


def test_accept_mismatch_label_rejected() -> None:
    changes = {"HB-001": {"reviewer_label": "unsupported", "majority_label": "partial"}}
    rows = [
        {"claim_id": "HB-001", "user_decision": "accept", "user_final_label": "partial", "user_notes": ""}
    ]
    with pytest.raises(scorer.ScoreError, match="accept requires"):
        scorer.validate_user_review(rows, changes)


def test_reject_mismatch_label_rejected() -> None:
    changes = {"HB-001": {"reviewer_label": "unsupported", "majority_label": "partial"}}
    rows = [
        {"claim_id": "HB-001", "user_decision": "reject", "user_final_label": "unsupported", "user_notes": ""}
    ]
    with pytest.raises(scorer.ScoreError, match="reject requires"):
        scorer.validate_user_review(rows, changes)


def test_promoted_guard_rejects_non_reviewed_status() -> None:
    bad = {
        "status": scorer.PENDING_STATUS,
        "user_confirmed": True,
        "effective": True,
        "evidence_class": scorer.EVIDENCE_CLASS,
        "human_confirmed": False,
        "human_blind": False,
        "comparable_to_v33_human_gold": False,
        "p8_status": "unchanged",
    }
    with pytest.raises(scorer.ScoreError, match="status must be"):
        scorer.guard_promoted_labels_out(bad)


def test_disagreement_csv_columns_and_basis(tmp_path: Path) -> None:
    fixture, reviewer_path = _disagreement_fixture(tmp_path)
    report = _score(fixture, reviewer_path)
    packet_claims = _packet_claims(_sheet_rows())
    labels_map, reasons_map, reviewer_entries = scorer._load_input_maps(
        fixture["labels_dir"],
        reviewer_path,
        ["A", "B", "C"],
        {c["claim_id"] for c in packet_claims},
        report["inputs"]["sheet"]["sha256"],
        report["inputs"]["packet"]["sha256"],
    )
    rows = scorer.build_disagreement_rows(
        report, packet_claims, labels_map, reasons_map, reviewer_entries, ["A", "B", "C"], {}
    )
    assert len(rows) == report["disagreements"]["total_rows"] == 3
    assert [r["blind_id"] for r in rows] == ["HB-001", "HB-002", "HB-003"]
    assert list(rows[0].keys()) == scorer.DISAGREEMENT_COLUMNS
    by_id = {r["blind_id"]: r for r in rows}
    assert by_id["HB-002"]["majority_label"] == "unsupported"
    assert by_id["HB-002"]["reviewer_decision"] == "follow_majority"
