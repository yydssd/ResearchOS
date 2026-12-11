import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest

from research_os.reporting.table_manifest import SCHEMA
from research_os.reporting.visual_tables import build_visual_brief


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pdf_card(tmp_path, *, claim="P8-01", review="reviewed"):
    pdf = tmp_path / "paper.pdf"
    box = pymupdf.Rect(25, 25, 250, 130)
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((34, 43), "Table 4. Benchmark")
        page.insert_text((38, 91), "Model")
        page.insert_text((125, 91), "31.010")
        png = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=box, alpha=False, annots=False).tobytes("png")
        doc.save(pdf)
    image = tmp_path / "table4.png"
    image.write_bytes(png)
    return dict(
        id="paper-table-4",
        claim_id=claim,
        source_kind="pdf_page",
        authority="primary",
        review={"state": review, "reviewer": "owner", "reviewed_at": "2026-12-09"},
        table_label="Table 4",
        source_sha256=digest(pdf.read_bytes()),
        source_path="paper.pdf",
        page=1,
        crop_points=list(box),
        image_path="table4.png",
        image_sha256=digest(png),
    )


def html_card(tmp_path, *, claim="P8-02", review="reviewed"):
    snapshot = tmp_path / "paper.html"
    snapshot.write_text("<html>table</html>", encoding="utf-8")
    image = tmp_path / "table5.png"
    image.write_bytes(b"png")
    return dict(
        id="paper-html-table-5",
        claim_id=claim,
        source_kind="author_html",
        authority="primary",
        review={"state": review, "reviewer": "owner", "reviewed_at": "2026-12-09"},
        table_label="Table 5",
        document_url="https://arxiv.org/html/2504.14249v2",
        document_version="v2",
        document_sha256=digest(snapshot.read_bytes()),
        snapshot_path="paper.html",
        dom_id="S4.T5",
        viewport={"x": 10, "y": 20, "width": 800, "height": 600, "scale": 1},
        image_path="table5.png",
        image_sha256=digest(image.read_bytes()),
    )


def manifest(cards):
    return dict(
        schema=SCHEMA,
        run_id="run_unified",
        created_at="2026-12-09T00:00:00+08:00",
        cards=cards,
    )


def graph_for(path):
    return SimpleNamespace(
        question_text="Compare Model",
        sources=[SimpleNamespace(
            local_path=str(path), title="Trial Paper", id="sv1",
            pdf_url="https://example.com/paper.pdf", url=None,
        )],
    )


def render(tmp_path, cards, *, cells=()):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest(cards)), encoding="utf-8")
    return build_visual_brief(graph_for(tmp_path / "paper.pdf"), path, tmp_path / "brief.md", list(cells))


def test_unified_pdf_card_renders_with_claim_binding(tmp_path):
    card = pdf_card(tmp_path)
    text = render(tmp_path, [card])
    assert "Claim: `P8-01`" in text
    assert "Table 4" in text
    assert "Review: reviewed · owner · 2026-12-09" in text
    assert "31.010" not in text
    assert len(list((tmp_path / "table-assets").glob("*.png"))) == 1


def test_unreviewed_card_is_not_delivered(tmp_path):
    card = pdf_card(tmp_path, review="unreviewed")
    with pytest.raises(ValueError, match="Only reviewed cards"):
        render(tmp_path, [card])


def test_primary_without_claim_is_not_delivered(tmp_path):
    card = pdf_card(tmp_path, claim=None)
    with pytest.raises(ValueError, match="need claim_id"):
        render(tmp_path, [card])


def test_html_primary_renders_from_snapshot_asset(tmp_path):
    card = html_card(tmp_path)
    text = render(tmp_path, [card])
    assert "Claim: `P8-02`" in text
    assert "HTML `S4.T5`" in text
    assert len(list((tmp_path / "table-assets").glob("*.png"))) == 1


def test_mixed_manifest_with_unreviewed_secondary_is_blocked(tmp_path):
    pdf = pdf_card(tmp_path)
    html = html_card(tmp_path)
    html["authority"] = "secondary"
    html["review"]["state"] = "unreviewed"
    with pytest.raises(ValueError, match="Only reviewed cards"):
        render(tmp_path, [pdf, html])


def test_duplicate_primary_claim_is_blocked(tmp_path):
    first = pdf_card(tmp_path)
    second = html_card(tmp_path, claim="P8-01")
    with pytest.raises(ValueError, match="already has primary"):
        render(tmp_path, [first, second])


def test_pdf_image_mutation_is_blocked_before_render(tmp_path):
    card = pdf_card(tmp_path)
    (tmp_path / "table4.png").write_bytes(b"other")
    with pytest.raises(ValueError, match="image hash"):
        render(tmp_path, [card])


def test_html_image_mutation_is_blocked_before_render(tmp_path):
    card = html_card(tmp_path)
    (tmp_path / "table5.png").write_bytes(b"other")
    with pytest.raises(ValueError, match="image hash"):
        render(tmp_path, [card])
