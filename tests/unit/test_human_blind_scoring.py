"""Contract tests for the v3.5 human-blind score and adjudication pipeline."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from scripts import score_human_blind_v35 as scorer


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _base_labels() -> dict[str, str]:
    labels = {}
    for index in range(1, 81):
        if index <= 68:
            label = "supported"
        elif index <= 75:
            label = "partial"
        else:
            label = "unsupported"
        labels[f"U{index:03d}"] = label
    for index in range(1, 9):
        labels[f"D{index:03d}"] = labels[f"U{index:03d}"]
    return labels


def _make_fixture(
    tmp_path: Path, *, a_labels=None, b_labels=None, sync_duplicates: bool = True
) -> dict[str, Path]:
    base = _base_labels()
    a_labels = dict(base if a_labels is None else a_labels)
    b_labels = dict(base if b_labels is None else b_labels)
    if sync_duplicates:
        for labels in (a_labels, b_labels):
            for index in range(1, 9):
                labels[f"D{index:03d}"] = labels[f"U{index:03d}"]

    sheet_rows: list[dict[str, str]] = []
    mapping_items: list[dict[str, str]] = []
    for index in range(1, 81):
        blind_id = f"U{index:03d}"
        sheet_rows.append(
            {
                "blind_id": blind_id,
                "claim_text": f"claim {blind_id}",
                "evidence_text": f"evidence {blind_id}",
                "source_title": "Test Paper",
                "section": "p.1",
                "source_excerpt": f"excerpt {blind_id}",
                "label": "",
                "notes": "",
            }
        )
        mapping_items.append(
            {
                "blind_id": blind_id,
                "claim_id": f"C{index:03d}",
                "is_duplicate": "false",
                "slice": "natural" if index <= 40 else "hardcase",
                "hardcase_type": "",
            }
        )
    for index in range(1, 9):
        blind_id = f"D{index:03d}"
        sheet_rows.append(
            {
                "blind_id": blind_id,
                "claim_text": f"claim D{index:03d}",
                "evidence_text": f"evidence D{index:03d}",
                "source_title": "Test Paper",
                "section": "p.2",
                "source_excerpt": f"excerpt D{index:03d}",
                "label": "",
                "notes": "",
            }
        )
        mapping_items.append(
            {
                "blind_id": blind_id,
                "claim_id": f"C{index:03d}",
                "is_duplicate": "true",
                "slice": "natural",
                "hardcase_type": "",
            }
        )

    sheet_path = tmp_path / "sheet.csv"
    _write_csv(sheet_path, sheet_rows)
    sheet_sha = hashlib.sha256(sheet_path.read_bytes()).hexdigest()
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schema": "p3c_v35_human_blind_sheet_manifest_v1",
                "sheet_sha256": sheet_sha,
                "total_rows": 88,
                "n_layer_unique": 80,
                "duplicates": 8,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    mapping_path = tmp_path / "mapping.json"
    mapping_path.write_text(
        json.dumps(
            {
                "schema": "p3c_v35_human_blind_mapping_v1",
                "sheet_sha256": sheet_sha,
                "items": mapping_items,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    def annotator_rows(labels: dict[str, str]) -> list[dict[str, str]]:
        rows = []
        for row in sheet_rows:
            item = dict(row)
            item["label"] = labels[item["blind_id"]]
            rows.append(item)
        return rows

    a_path = tmp_path / "a.csv"
    b_path = tmp_path / "b.csv"
    _write_csv(a_path, annotator_rows(a_labels))
    _write_csv(b_path, annotator_rows(b_labels))
    return {
        "sheet": sheet_path,
        "manifest": manifest_path,
        "mapping": mapping_path,
        "a": a_path,
        "b": b_path,
    }


def _score(tmp_path: Path, fixture: dict[str, Path], *, adjudication: Path | None = None):
    return scorer.score(
        sheet_path=fixture["sheet"],
        manifest_path=fixture["manifest"],
        mapping_path=fixture["mapping"],
        annotator_a_path=fixture["a"],
        annotator_b_path=fixture["b"],
        adjudication_path=adjudication,
        bootstrap_iterations=200,
        bootstrap_seed=20261124,
        out_dir=tmp_path / "out",
    )


def test_awaiting_adjudication_when_labels_differ(tmp_path: Path) -> None:
    a_labels = _base_labels()
    b_labels = _base_labels()
    b_labels["U001"] = "partial"
    b_labels["U002"] = "unsupported"
    fixture = _make_fixture(tmp_path, a_labels=a_labels, b_labels=b_labels)

    report = _score(tmp_path, fixture)

    assert report["status"] == "AWAITING_ADJUDICATION"
    assert report["gate"]["base_passed"] is True
    assert report["gate"]["adjudication_complete"] is False
    assert report["gate"]["passed"] is False
    assert report["inter_annotator"]["disagreement_count"] == 2
    assert report["self_consistency"]["annotator_a"]["matches"] == 8
    assert report["self_consistency"]["annotator_b"]["matches"] == 8
    assert report["effective"] is False
    assert report["v_layer"]["status"] == "NOT_CHECKED_BY_THIS_SCRIPT"
    assert report["final_labels"] == {}
    template = json.loads((tmp_path / "out" / "human_blind_adjudication_template_v35.json").read_text(encoding="utf-8"))
    assert [item["blind_id"] for item in template["items"]] == ["U001", "U002"]


def test_adjudication_covers_all_disagreements(tmp_path: Path) -> None:
    a_labels = _base_labels()
    b_labels = _base_labels()
    b_labels["U001"] = "partial"
    b_labels["U002"] = "unsupported"
    fixture = _make_fixture(tmp_path, a_labels=a_labels, b_labels=b_labels)
    adjudication = tmp_path / "adjudication.json"
    adjudication.write_text(
        json.dumps(
            {
                "schema": "p3c_v35_human_blind_adjudication_v1",
                "items": [
                    {"blind_id": "U001", "label": "supported", "notes": "A is exact."},
                    {"blind_id": "U002", "label": "partial", "notes": "B overreads the scope."},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    report = _score(tmp_path, fixture, adjudication=adjudication)

    assert report["status"] in ("BLIND_CONSENSUS_CANDIDATE", "ADJUDICATED_HUMAN_GOLD_CANDIDATE")
    assert report["gate"]["adjudication_complete"] is True
    assert report["gate"]["passed"] is True
    assert report["adjudicator_count"] == 1
    assert report["adjudication"]["complete"] is True
    assert report["effective"] is False
    assert report["final_labels"]["U001"] == "supported"
    assert report["final_labels"]["U002"] == "partial"


def test_no_disagreements_needs_no_adjudication(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path, a_labels=_base_labels(), b_labels=_base_labels())
    report = _score(tmp_path, fixture)
    assert report["status"] in ("BLIND_CONSENSUS_CANDIDATE", "ADJUDICATED_HUMAN_GOLD_CANDIDATE")
    assert report["gate"]["adjudication_complete"] is True
    assert report["gate"]["passed"] is True
    assert report["inter_annotator"]["disagreement_count"] == 0
    assert report["final_labels"]["U001"] == "supported"


def test_bad_label_is_rejected(tmp_path: Path) -> None:
    a_labels = _base_labels()
    a_labels["U001"] = "maybe"
    fixture = _make_fixture(tmp_path, a_labels=a_labels, b_labels=_base_labels())
    with pytest.raises(scorer.BlindScoreError, match="invalid label"):
        _score(tmp_path, fixture)


def test_adjudication_empty_reason_is_incomplete(tmp_path: Path) -> None:
    a_labels = _base_labels()
    b_labels = _base_labels()
    b_labels["U001"] = "partial"
    b_labels["U002"] = "unsupported"
    fixture = _make_fixture(tmp_path, a_labels=a_labels, b_labels=b_labels)
    adjudication = tmp_path / "adjudication.json"
    adjudication.write_text(
        json.dumps(
            {
                "schema": "p3c_v35_human_blind_adjudication_v1",
                "items": [
                    {"blind_id": "U001", "label": "supported", "notes": "A is exact."},
                    {"blind_id": "U002", "label": "partial", "notes": ""},
                ],
            }
        ),
        encoding="utf-8",
    )

    report = _score(tmp_path, fixture, adjudication=adjudication)

    assert report["gate"]["adjudication_complete"] is False
    assert report["gate"]["adjudication_reason_complete"] is False
    assert report["adjudication"]["missing_reason"] == ["U002"]
    assert report["status"] == "AWAITING_ADJUDICATION"
    assert report["gate"]["passed"] is False
    assert report["final_labels"] == {}


def test_mapping_missing_blind_id_is_business_error(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path, a_labels=_base_labels(), b_labels=_base_labels())
    mapping = json.loads(fixture["mapping"].read_text(encoding="utf-8"))
    del mapping["items"][0]["blind_id"]
    fixture["mapping"].write_text(
        json.dumps(mapping, ensure_ascii=False), encoding="utf-8"
    )

    with pytest.raises(scorer.BlindScoreError, match="missing blind_id"):
        _score(tmp_path, fixture)


def test_duplicate_inconsistency_fails_the_gate(tmp_path: Path) -> None:
    b_labels = _base_labels()
    b_labels["D001"] = "unsupported"
    b_labels["D002"] = "partial"
    fixture = _make_fixture(
        tmp_path,
        a_labels=_base_labels(),
        b_labels=b_labels,
        sync_duplicates=False,
    )

    report = _score(tmp_path, fixture)

    assert report["status"] == "BLIND_REVIEW_FAILED"
    assert report["self_consistency"]["annotator_b"]["matches"] == 6
    assert report["gate"]["checks"]["duplicate_consistency"] is False
    assert report["gate"]["passed"] is False
