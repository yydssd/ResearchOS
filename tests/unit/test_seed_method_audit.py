"""Red tests for the P8 seed method-acquisition audit (P2 closure).

These pin the frozen contract for ``scripts/audit_seed_methods.py`` and the
``method_acquisition_metric`` hook in ``research_os.benchmark.metrics``. The
six-paper seed fixture (``p8_seed_labels.json``) is strictly separate from the
40-paper domain labels (``labels.json``): the loader rejects any other corpus,
and the script must never hard-code the 40-paper label file.

The script and metric wiring do not exist yet, so every test here is expected
to fail as a true red until P2 implements them. This file must not change
``src/`` or ``scripts/``.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from research_os.benchmark.metrics import MetricStatus, method_acquisition_metric

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "audit_seed_methods.py"
SEED_LABELS = REPO_ROOT / "tests" / "fixtures" / "method_acquisition" / "p8_seed_labels.json"

SEED_CORPUS = "p8_seed_6_papers"
SEED_PAPER_COUNT = 6
SEED_CELL_COUNT = 24
SEED_PRESENT = 18
SEED_DENOMINATOR = 18


def _load_module():
    """Load the audit script by file location, as the T1 contract requires."""
    spec = importlib.util.spec_from_file_location("audit_seed_methods", SCRIPT)
    assert spec is not None, f"audit script not found: {SCRIPT}"
    assert spec.loader is not None, f"no loader for {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_t1_load_seed_labels_reads_the_real_fixture():
    """T1: 24 cells, 6 papers, unique (paper_key, layer), PROVISIONAL, L3 absent."""
    module = _load_module()

    labels = module.load_seed_labels(SEED_LABELS)

    assert labels["corpus"] == SEED_CORPUS
    assert labels["annotation_status"] == "PROVISIONAL"
    assert labels["count"] == SEED_CELL_COUNT

    cells = labels["cells"]
    assert len(cells) == SEED_CELL_COUNT

    keys = [(cell["paper_key"], cell["layer"]) for cell in cells]
    assert len(set(keys)) == SEED_CELL_COUNT

    papers = {cell["paper_key"] for cell in cells}
    assert len(papers) == SEED_PAPER_COUNT

    l3_cells = [cell for cell in cells if cell["layer"] == "L3"]
    assert len(l3_cells) == SEED_PAPER_COUNT
    assert all(cell["state"] == "absent" for cell in l3_cells)

    present = [cell for cell in cells if cell["state"] == "present"]
    assert len(present) == SEED_PRESENT

    for cell in cells:
        locator = cell["locator"]
        assert {"quote", "char_start", "char_end"} <= set(locator)

    assert labels["l3_status"] == "CONFIG_GATED (describer=none)"
    assert labels["annotator"]


def test_t2_load_seed_labels_rejects_a_non_seed_corpus(tmp_path):
    """T2: the 40-paper domain labels must be refused, never mixed into the seed."""
    module = _load_module()

    data = json.loads(SEED_LABELS.read_text(encoding="utf-8"))
    data["corpus"] = "40_papers"
    bad_path = tmp_path / "seed_40_papers.json"
    bad_path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError):
        module.load_seed_labels(bad_path)


def test_t3_audit_counts_l1_l2_l4_over_six_and_excludes_l3():
    """T3: L1/L2/L4 each 6/6; cells 18/18; status fields carried through."""
    module = _load_module()
    labels = module.load_seed_labels(SEED_LABELS)

    report = module.audit(labels)

    assert report["corpus"] == SEED_CORPUS
    assert report["annotation_status"] == "PROVISIONAL"
    assert "CONFIG_GATED" in report["l3_status"]

    for layer in ("L1", "L2", "L4"):
        entry = report["layers"][layer]
        assert entry["present"] == SEED_PAPER_COUNT
        assert entry["denominator"] == SEED_PAPER_COUNT

    assert report["cells"]["present"] == SEED_PRESENT
    assert report["cells"]["denominator"] == SEED_DENOMINATOR

    assert len(report["papers"]) == SEED_PAPER_COUNT


def test_t4_cli_writes_utf8_json_report(tmp_path):
    """T4: ``--labels <path> --out <json>`` exits 0 and writes the report."""
    out_file = tmp_path / "seed_audit.json"

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--labels",
            str(SEED_LABELS),
            "--out",
            str(out_file),
        ],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )

    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    payload = json.loads(out_file.read_text(encoding="utf-8"))

    assert "layers" in payload
    assert "cells" in payload
    assert "l3_status" in payload
    assert payload["cells"]["present"] == SEED_PRESENT
    assert payload["cells"]["denominator"] == SEED_DENOMINATOR


def test_t5_metric_measured_on_the_seed_labels():
    """T5: seed labels -> MEASURED 18/18; note carries PROVISIONAL and CONFIG_GATED."""
    metric = method_acquisition_metric(str(SEED_LABELS))

    assert metric.status == MetricStatus.MEASURED
    assert metric.numerator == SEED_PRESENT
    assert metric.denominator == SEED_DENOMINATOR
    assert metric.value is not None

    note = metric.note
    assert "PROVISIONAL" in note
    assert "CONFIG_GATED" in note
    assert "6 篇种子" in note
    assert "非 40 篇域级" in note


def test_t6_metric_stays_not_measured_without_labels():
    """T6: no path, explicit None, or a missing file -> NOT_MEASURED, value None."""
    missing = REPO_ROOT / ".pytest_tmp_p2t" / "does_not_exist.json"

    for path in (None, str(missing)):
        metric = method_acquisition_metric(path)
        assert metric.status == MetricStatus.NOT_MEASURED
        assert metric.value is None
        assert metric.numerator is None
        assert metric.denominator is None

    metric = method_acquisition_metric()
    assert metric.status == MetricStatus.NOT_MEASURED
    assert metric.value is None


def test_t7_script_does_not_hardcode_the_40_paper_labels_or_import_old_audit():
    """T7: the script reads only the ``--labels`` path; no 40-paper file, no old audit."""
    assert SCRIPT.exists(), f"script not found: {SCRIPT}"
    text = SCRIPT.read_text(encoding="utf-8")

    assert "labels.json" not in text
    assert "method_acquisition_audit" not in text
