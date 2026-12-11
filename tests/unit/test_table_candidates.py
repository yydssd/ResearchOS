from __future__ import annotations

from copy import deepcopy
import hashlib
import json

import pymupdf
import pytest

from research_os.cli import main
from research_os.reporting.table_candidates import find_table_candidates
from research_os.reporting.table_manifest import SCHEMA


def _fixture(tmp_path):
    cards = []
    for ix, scores in enumerate((("36.55 / 0.975", "36.37 / 0.972"), ("33.79/0.958", "36.37/0.972")), 1):
        path = tmp_path / f"{ix}.pdf"
        clip = pymupdf.Rect(15, 10, 300, 150)
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((20, 26), f"Table {ix}. Rain100L PSNR / SSIM")
            cells = []
            for row, (method, shown) in enumerate(zip(("Restormer", "PromptIR"), scores, strict=True)):
                y = 55 + 25 * row
                page.insert_text((25, y), method)
                page.insert_text((120, y), shown)
                cells.append({"method": method, "dataset": "Rain100L", "metric": "PSNR",
                              "condition_raw": "3D test", "shown": shown, "pdf_rect": [112, y-11, 218, y+5]})
            png = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=clip, alpha=False, annots=False).tobytes("png")
            doc.save(path)
        cards.append({"id": f"source-{ix}", "source_kind": "pdf_page", "authority": "primary",
                      "review": {"state": "reviewed", "reviewer": "fixture"}, "page": 1,
                      "table_label": f"Table {ix}", "work_id": f"doi:test/{ix}", "source_path": path.name,
                      "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "image_sha256": hashlib.sha256(png).hexdigest(), "crop_points": list(clip),
                      "metric_order": ["PSNR", "SSIM"], "cells": cells})
    manifest = {"run_id": "fixture-candidates", "schema": SCHEMA, "created_at": "2026-12-10T00:00:00Z", "cards": cards}
    f = tmp_path / "manifest.json"
    return f, manifest


def _write(f, manifest):
    f.write_text(json.dumps(manifest), encoding="utf-8")


def test_recovers_both_sources_with_coords_from_cli(tmp_path, capsys):
    f, manifest = _fixture(tmp_path)
    _write(f, manifest)
    assert main(["table-candidates", str(f)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["counts"]["cells_verified"] == 4
    [c] = payload["candidates"]
    assert c["status"] == "CANDIDATE_REVIEW_REQUIRED"
    assert c["comparability"] == "not_assessed"
    assert c["methods"] == ["promptir", "restormer"]
    assert [s["delta_left_minus_right"] for s in c["evidence"]] == ["-0.18", "2.58"]
    assert all(len(s["cells"]) == 2 and all(len(x["pdf_rect"]) == 4 for x in s["cells"]) for s in c["evidence"])


@pytest.mark.parametrize("mode", ["other_dataset", "protocol", "unknown", "scope", "wrong_literal",
                                  "duplicate", "duplicate_bad", "out_of_crop", "not_reviewed", "secondary",
                                  "same_work", "same_pdf", "single_side", "missing_metric_order"])
def test_does_not_create_false_candidates(tmp_path, mode):
    f, m = _fixture(tmp_path)
    a, b = m["cards"]
    if mode == "other_dataset":
        for x in b["cells"]: x["dataset"] = "Rain100H"
    elif mode == "protocol":
        for x in b["cells"]: x["condition_raw"] = "5D test"
    elif mode == "unknown":
        for x in b["cells"]: x["condition_raw"] = ""
    elif mode == "scope":
        b["cells"][0]["metric"] = "SSIM"
    elif mode == "wrong_literal":
        b["cells"][0]["shown"] = "33.78/0.958"
    elif mode == "duplicate":
        b["cells"].append(deepcopy(b["cells"][0]))
    elif mode == "duplicate_bad":
        b["cells"].append({**b["cells"][0], "shown": "33.78/0.958"})
    elif mode == "out_of_crop":
        b["cells"][0]["pdf_rect"] = [2, 40, 10, 60]
    elif mode == "not_reviewed":
        b["review"]["state"] = "unreviewed"
    elif mode == "secondary":
        b["authority"], b["cells"] = "secondary", []
    elif mode == "same_work":
        b["work_id"] = a["work_id"]
    elif mode == "same_pdf":
        m["cards"][1] = {**a, "id": "copy", "work_id": b["work_id"], "metric_order": ["SSIM", "PSNR"]}
    elif mode == "single_side":
        b["cells"].pop()
    elif mode == "missing_metric_order":
        del b["metric_order"]
    _write(f,m)
    assert find_table_candidates(f)["candidates"] == []


@pytest.mark.parametrize("field", ["source_sha256", "image_sha256"])
def test_hash_mismatch_rejected(tmp_path, field):
    f, m = _fixture(tmp_path)
    m["cards"][0][field] = "0" * 64
    _write(f,m)
    with pytest.raises(ValueError, match="hash mismatch"):
        find_table_candidates(f)

def _run_with_sources(tmp_path, *, shared_work=False, missing_second=False):
    from research_os.documents.loader import make_source_version
    from research_os.domain.models import ResearchWork
    from research_os.orchestration.supervisor import Supervisor
    from research_os.storage.database import init_db, session_scope
    from research_os.storage.repositories import SqlSourceVersionRepository, SqlWorkRepository

    db = tmp_path / "run.db"
    init_db("sqlite:///" + db.resolve().as_posix())
    with session_scope() as session:
        run = Supervisor(session).create_run(question_text="Compare these restoration methods on Rain100L.")
        works = []
        for ix in range(1, 3):
            if not works or not shared_work:
                works.append(SqlWorkRepository(session).create(ResearchWork(canonical_title=f"Study {ix}")))
            if ix == 2 and missing_second:
                continue
            sv = make_source_version(works[-1].id, str(tmp_path / f"{ix}.pdf"), title=f"Study {ix}", verified=True)
            SqlSourceVersionRepository(session).create(sv, run_id=run.id)
    return db, run.id


def test_brief_with_candidates_is_opt_in_and_leaves_run_unchanged(tmp_path, capsys):
    f, m = _fixture(tmp_path)
    db, run_id = _run_with_sources(tmp_path)
    m["run_id"] = run_id
    _write(f, m)
    base_cmd = ["brief", run_id, "--db", str(db)]
    assert main(base_cmd) == 0
    baseline = capsys.readouterr().out
    assert "Reviewed table candidates" not in baseline
    out = tmp_path / "brief with review.md"
    assert main(base_cmd + ["--reviewed-table-candidates", str(f), "--out", str(out)]) == 0
    capsys.readouterr()
    txt = out.read_text(encoding="utf-8")
    assert txt.startswith(baseline.rstrip() + "\n\n## Reviewed table candidates")
    assert "Candidates: 1" in txt and "not counted as confirmed contradictions" in txt
    assert "Restormer: 36.55" in txt and "Restormer: 33.79" in txt
    assert "1.pdf#page=1" in txt and "2.pdf#page=1" in txt
    assert main(base_cmd) == 0
    assert capsys.readouterr().out == baseline


@pytest.mark.parametrize("mode", ["wrong_run", "external_pdf", "same_db_work", "json", "mixed_conditions"])
def test_brief_candidate_guards(tmp_path, capsys, mode):
    f, m = _fixture(tmp_path)
    db, run_id = _run_with_sources(tmp_path, shared_work=mode == "same_db_work", missing_second=mode == "external_pdf")
    m["run_id"] = run_id if mode != "wrong_run" else "different"
    if mode == "mixed_conditions":
        for row in m["cards"][1]["cells"]:
            row["condition_raw"] = "five degradation"
    _write(f, m)
    out = tmp_path / "existing.md"
    out.write_text("existing", encoding="utf-8")
    cmd = ["brief", run_id, "--db", str(db), "--reviewed-table-candidates", str(f), "--out", str(out)]
    if mode == "json":
        cmd += ["--json"]
    if mode in {"same_db_work", "mixed_conditions"}:
        assert main(cmd) == 0
        assert "Candidates: 0" in out.read_text(encoding="utf-8")
    else:
        assert main(cmd) == 2
        assert out.read_text(encoding="utf-8") == "existing"
        assert ("different run" if mode == "wrong_run" else "verified PDF in this run" if mode == "external_pdf"
                else "ordinary Markdown briefing") in capsys.readouterr().err
