"""P3c T4: blind calibration pack and annotator-label scorer contract."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from research_os.benchmark.tasks import REPO_ROOT

SUBSET = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "calibration_subset.json"
PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "report-support-full"

SCORE_KEYS = {
    "schema",
    "n",
    "annotator_kind",
    "label_dist",
    "agreement",
    "kappa",
    "pabak",
    "wilson_ci",
    "degenerate",
    "labels_missing",
    "ids_unknown",
    "ids_duplicate",
    "gate",
    "human_calibration",
    "consensus_kappa",
    "consensus_basis",
    "notes",
}

INDEPENDENT_LABELS = (
    PACKET_DIR / "p3c" / "labels_independent.json"
)

FORBIDDEN_ITEM_FIELDS = {"label", "label_a", "label_b", "annotator", "score"}


def _write_labels_csv(path: Path, claim_ids: list[str], label: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["claim_id", "label"])
        for claim_id in claim_ids:
            writer.writerow([claim_id, label])


def test_blind_pack_has_35_items_no_judge_trajectory_and_empty_sheet(tmp_path: Path) -> None:
    from scripts import build_report_calibration_pack as pack_script

    out_dir = tmp_path / "p3c"
    code = pack_script.main(["--subset", str(SUBSET), "--out", str(out_dir)])
    assert code == 0

    pack_raw = (out_dir / "annotation_pack.json").read_text(encoding="utf-8")
    assert "judge_A" not in pack_raw
    assert "judge_B" not in pack_raw
    pack = json.loads(pack_raw)
    assert len(pack["items"]) == 35

    for item in pack["items"]:
        assert FORBIDDEN_ITEM_FIELDS.isdisjoint(item.keys()), item

    with (out_dir / "annotation_sheet.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == [
            "claim_id",
            "claim_text",
            "evidence_text",
            "source_title",
            "source_excerpt",
            "label",
            "reason",
        ]
        rows = list(reader)
    assert len(rows) == 35
    for row in rows:
        assert row["label"] == ""
        assert row["reason"] == ""


def test_scorer_degenerate_all_supported_stays_screening_only_model(tmp_path: Path) -> None:
    from scripts import score_annotator_labels as score_script

    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    claim_ids = [item["claim_id"] for item in subset["items"]]
    labels_csv = tmp_path / "labels.csv"
    _write_labels_csv(labels_csv, claim_ids, "supported")

    out_dir = tmp_path / "score"
    code = score_script.main(
        [
            "--labels",
            str(labels_csv),
            "--packet-dir",
            str(PACKET_DIR),
            "--annotator-kind",
            "model",
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0

    score = json.loads((out_dir / "annotation_score.json").read_text(encoding="utf-8"))
    assert SCORE_KEYS <= set(score.keys())
    assert score["n"] == 35
    assert score["annotator_kind"] == "model"
    assert score["gate"] == "SCREENING_ONLY"
    assert score["human_calibration"] is False
    assert score["consensus_basis"] == "min(kappa.A,kappa.B)"
    # p_e == 1.0 (identical single-category distributions) keeps kappa null.
    assert score["kappa"]["A"] is None
    assert score["degenerate"]["A"] is True


def test_scorer_below_30_labels_cannot_become_measured_candidate(tmp_path: Path) -> None:
    from scripts import score_annotator_labels as score_script

    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    claim_ids = [item["claim_id"] for item in subset["items"]][:20]
    labels_csv = tmp_path / "labels.csv"
    _write_labels_csv(labels_csv, claim_ids, "supported")

    out_dir = tmp_path / "score"
    code = score_script.main(
        [
            "--labels",
            str(labels_csv),
            "--packet-dir",
            str(PACKET_DIR),
            "--annotator-kind",
            "model",
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0

    score = json.loads((out_dir / "annotation_score.json").read_text(encoding="utf-8"))
    assert score["n"] == 20
    assert score["gate"] != "MEASURED_CANDIDATE"
    assert score["gate"] == "SCREENING_ONLY"


def test_scorer_accepts_envelope_labels_json_shape(tmp_path: Path) -> None:
    """T5 output shape: ``labels`` is a list inside a versioned envelope."""
    from scripts import score_annotator_labels as score_script

    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    claim_ids = [item["claim_id"] for item in subset["items"]]
    labels = [
        {
            "claim_id": cid,
            "label": "partial" if index == len(claim_ids) - 1 else "supported",
            "reason": "",
        }
        for index, cid in enumerate(claim_ids)
    ]
    envelope = {
        "schema": "p3c-annotation-labels-v1",
        "annotator": "model-annotated, annotator model identity unavailable",
        "annotator_kind": "model",
        "packet": str(PACKET_DIR / "judge_A.json"),
        "labels": labels,
    }
    labels_json = tmp_path / "labels.json"
    labels_json.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")

    out_dir = tmp_path / "score"
    code = score_script.main(
        [
            "--labels",
            str(labels_json),
            "--packet-dir",
            str(PACKET_DIR),
            "--annotator-kind",
            "model",
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0

    score = json.loads((out_dir / "annotation_score.json").read_text(encoding="utf-8"))
    assert score["n"] == 35
    assert score["label_dist"] == {
        "supported": 34,
        "partial": 1,
        "unsupported": 0,
        "unclear": 0,
    }
    assert score["gate"] == "SCREENING_ONLY"
    assert score["human_calibration"] is False
    assert score["ids_unknown"] == []
    assert score["labels_missing"] == []
    # v3: a 34/1 split vs the all-supported reference computes kappa = 0.0
    # (no agreement beyond chance), it must NOT be reported as null.
    assert score["kappa"]["A"] == 0.0
    assert score["degenerate"]["A"] is True
    assert score["consensus_basis"] == "min(kappa.A,kappa.B)"
    ab_kappa = [score["kappa"]["A"], score["kappa"]["B"]]
    expected_consensus = (
        min(ab_kappa) if all(value is not None for value in ab_kappa) else None
    )
    assert score["consensus_kappa"] == expected_consensus


def test_human_low_consensus_stays_screening_only(tmp_path: Path) -> None:
    """v3 §9: human identity, n=35, but min(A,B)=0.0 < 0.60."""
    from scripts import score_annotator_labels as score_script

    out_dir = tmp_path / "score"
    code = score_script.main(
        [
            "--labels",
            str(INDEPENDENT_LABELS),
            "--packet-dir",
            str(PACKET_DIR),
            "--annotator-kind",
            "human",
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0

    score = json.loads((out_dir / "annotation_score.json").read_text(encoding="utf-8"))
    assert score["n"] == 35
    assert score["kappa"]["A"] == 0.0
    assert score["kappa"]["B"] == 1.0
    assert score["consensus_kappa"] == 0.0
    assert score["consensus_basis"] == "min(kappa.A,kappa.B)"
    assert score["gate"] == "SCREENING_ONLY"
    assert score["human_calibration"] is False


def test_human_below_30_stays_screening_only(tmp_path: Path) -> None:
    """v3 §9: human identity alone does not grant MEASURED_CANDIDATE below n=30."""
    from scripts import score_annotator_labels as score_script

    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    claim_ids = [item["claim_id"] for item in subset["items"]][:20]
    labels_csv = tmp_path / "labels.csv"
    _write_labels_csv(labels_csv, claim_ids, "supported")

    out_dir = tmp_path / "score"
    code = score_script.main(
        [
            "--labels",
            str(labels_csv),
            "--packet-dir",
            str(PACKET_DIR),
            "--annotator-kind",
            "human",
            "--out",
            str(out_dir),
        ]
    )
    assert code == 0

    score = json.loads((out_dir / "annotation_score.json").read_text(encoding="utf-8"))
    assert score["n"] == 20
    assert score["gate"] == "SCREENING_ONLY"
    assert score["human_calibration"] is False
