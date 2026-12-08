import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest

from research_os.reporting.visual_tables import build_visual_brief


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def evidence(tmp_path):
    pdf = tmp_path / "paper.pdf"
    box = pymupdf.Rect(25, 25, 250, 130)
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((34, 43), "Table 3. Benchmark")
        page.insert_text((38, 91), "Model")
        page.insert_text((125, 91), "31.010")
        page.insert_text((190, 91), "-")
        page.insert_text((125, 180), "99.999")
        png = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=box, alpha=False, annots=False).tobytes("png")
        doc.save(pdf)
    rows = [
        dict(method="Model", dataset="SET12", metric="PSNR", condition_raw="15/255",
             pdf_rect=[115, 78, 170, 96], shown="31.010"),
        dict(method="Model", dataset="SET12", metric="SSIM", condition_raw="15/255",
             pdf_rect=[180, 78, 220, 96], shown="-"),
    ]
    spec = dict(cards=[dict(id="trial-table-3", page=1, table=3, crop_points=list(box),
                            source_sha256=digest(pdf.read_bytes()), image_sha256=digest(png), cells=rows)])
    graph = SimpleNamespace(question_text="Compare Model", sources=[SimpleNamespace(
        local_path=str(pdf), title="Trial Paper", id="sv1", pdf_url="https://example.com/paper.pdf#page=9", url=None
    )])
    return graph, spec


def render(tmp_path, evidence, cells=()):
    graph, spec = evidence
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(spec), encoding="utf-8")
    return build_visual_brief(graph, manifest, tmp_path / "brief.md", list(cells))


def test_screenshot_mode_omits_all_numeric_transcriptions_by_default(tmp_path, evidence):
    m = render(tmp_path, evidence)
    assert "#page=1" in m and "Table 3" in m
    assert "31.010" not in m and "99.999" not in m and "Requested cells" not in m
    path, = (tmp_path / "table-assets").glob("*.png")
    assert digest(path.read_bytes()) == path.stem


def test_explicit_cells_preserve_condition_precision_and_missing_marker(tmp_path, evidence):
    m = render(tmp_path, evidence, [
        "trial-table-3:Model:SET12:PSNR:15/255",
        "trial-table-3:Model:SET12:SSIM:15/255",
        "trial-table-3:Model:SET12:PSNR:15",
    ])
    assert "15/255 · PSNR: **31.010**" in m
    assert "SSIM: **not reported**" in m
    assert m.count("not verified in one reviewed cell") == 1


def test_mismatched_cell_does_not_fall_back_to_pdf_text_or_prose(tmp_path, evidence):
    evidence[1]["cards"][0]["cells"][0]["shown"] = "99.999"
    m = render(tmp_path, evidence, ["trial-table-3:Model:SET12:PSNR:15/255"])
    assert all(v not in m for v in ("31.010", "99.999"))
    assert "not verified in one reviewed cell" in m


@pytest.mark.parametrize("field", ["image_sha256", "source_sha256"])
def test_hash_mismatch_refuses_to_publish_assets(tmp_path, evidence, field):
    evidence[1]["cards"][0][field] = "0" * 64
    with pytest.raises(ValueError, match="does not match"):
        render(tmp_path, evidence)
    assert not (tmp_path / "table-assets").exists()


def test_outside_box_is_rejected_even_if_pdf_has_matching_number(tmp_path, evidence):
    row = evidence[1]["cards"][0]["cells"][0]
    row.update(pdf_rect=[110, 166, 175, 187], shown="99.999")
    with pytest.raises(ValueError, match="outside its table"):
        render(tmp_path, evidence, ["trial-table-3:Model:SET12:PSNR:15/255"])
