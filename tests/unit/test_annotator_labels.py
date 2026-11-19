"""P3c T4: blind calibration pack and annotator-label scorer contract."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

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


# --------------------------------------------------------------------------- #
# --judge-a: override the A comparator reference file
# --------------------------------------------------------------------------- #


def test_scorer_default_judge_a_is_the_frozen_all_supported_reference(
    tmp_path: Path,
) -> None:
    """Without --judge-a, A reads the frozen ``judge_A_labels.json`` (35/35
    supported). A matching all-supported input keeps the A side degenerate:
    agreement 1.0, chance agreement 1.0, kappa null."""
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
    assert score["agreement"]["A"] == 1.0
    assert score["degenerate"]["A"] is True
    assert score["kappa"]["A"] is None


def test_scorer_judge_a_custom_file_drives_a_metrics(tmp_path: Path) -> None:
    """A custom --judge-a file replaces the A comparator: agreement and kappa
    follow that file, while B is left untouched."""
    from scripts import score_annotator_labels as score_script

    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    claim_ids = [item["claim_id"] for item in subset["items"]]
    labels_csv = tmp_path / "labels.csv"
    _write_labels_csv(labels_csv, claim_ids, "supported")

    partial_id = "report:aioir_005:01"
    assert partial_id in claim_ids
    custom_a = {
        cid: ("partial" if cid == partial_id else "supported") for cid in claim_ids
    }
    custom_a_path = tmp_path / "judge_a_custom.json"
    custom_a_path.write_text(
        json.dumps({"labels": custom_a}, ensure_ascii=False), encoding="utf-8"
    )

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
            "--judge-a",
            str(custom_a_path),
        ]
    )
    assert code == 0

    score = json.loads((out_dir / "annotation_score.json").read_text(encoding="utf-8"))
    # 34/35 agreement; observed == chance, so kappa computes to 0.0 (not
    # null), which proves the custom file -- not the frozen all-supported A --
    # was used.
    assert score["agreement"]["A"] == pytest.approx(34 / 35, abs=1e-4)
    assert score["kappa"]["A"] == 0.0
    # B comparator is unaffected by --judge-a: all-supported input vs frozen B
    # (34 supported + 1 partial) agrees on 34/35.
    assert score["agreement"]["B"] == pytest.approx(34 / 35, abs=1e-4)


def test_scorer_judge_a_missing_path_errors_with_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An explicit --judge-a path that does not exist must fail non-zero and
    name the missing path in the message."""
    from scripts import score_annotator_labels as score_script

    subset = json.loads(SUBSET.read_text(encoding="utf-8"))
    claim_ids = [item["claim_id"] for item in subset["items"]]
    labels_csv = tmp_path / "labels.csv"
    _write_labels_csv(labels_csv, claim_ids, "supported")

    missing = tmp_path / "no_such_judge_a.json"
    exited = False
    code = 0
    message = ""
    try:
        code = score_script.main(
            [
                "--labels",
                str(labels_csv),
                "--packet-dir",
                str(PACKET_DIR),
                "--out",
                str(tmp_path / "score"),
                "--judge-a",
                str(missing),
            ]
        )
    except SystemExit as exc:
        exited = True
        message = str(exc.code)
        code = exc.code if isinstance(exc.code, int) else 1
    except FileNotFoundError as exc:
        exited = True
        message = str(exc)
        code = 1

    captured = capsys.readouterr()
    assert exited or code != 0, "missing --judge-a path must exit non-zero"
    assert str(missing) in (message + captured.out + captured.err)


def test_render_markdown_human_measured_candidate_footer() -> None:
    """A human score that passes the gate must not reuse the model-only
    'screening evidence' footer."""
    from scripts import score_annotator_labels as score_script

    labels_path = PACKET_DIR / "p3c" / "labels_user.json"
    strict_a_path = PACKET_DIR / "judge_A_labels.strict.json"
    if not labels_path.exists() or not strict_a_path.exists():
        pytest.skip("strict-A artifacts are not present in this checkout")

    score = score_script.compute_score(
        labels_path, PACKET_DIR, "human", judge_a_path=strict_a_path
    )
    assert score["gate"] == "MEASURED_CANDIDATE"
    md = score_script.render_markdown(score)
    assert "按 human 标签计算" in md
    assert "只作筛查性证据" not in md

