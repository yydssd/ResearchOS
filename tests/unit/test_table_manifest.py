import hashlib
import json
from pathlib import Path

import pytest

from research_os.reporting.table_manifest import (
    SCHEMA,
    load_manifest,
    resolve_for_claim,
    validate_manifest,
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def base_card(**overrides):
    card = {
        "id": "paper-table-1",
        "source_kind": "pdf_page",
        "authority": "primary",
        "review": {"state": "reviewed", "reviewer": "owner"},
        "table_label": "Table 1",
        "source_sha256": digest(b"%PDF-1.4 trial"),
        "page": 5,
        "crop_points": [10, 20, 300, 400],
        "image_sha256": digest(b"png"),
    }
    card.update(overrides)
    return card


def manifest(cards, **overrides):
    data = {
        "schema": SCHEMA,
        "run_id": "run_trial",
        "created_at": "2026-12-08T10:00:00+08:00",
        "cards": cards,
    }
    data.update(overrides)
    return data


def html_card(**overrides):
    card = {
        "id": "paper-html-3",
        "source_kind": "author_html",
        "authority": "primary",
        "review": {"state": "reviewed", "reviewer": "owner"},
        "table_label": "Table 3",
        "document_url": "https://arxiv.org/html/2504.14249v2",
        "document_version": "v2",
        "document_sha256": digest(b"<html></html>"),
        "dom_id": "S4.T3",
        "viewport": {"x": 10, "y": 20, "width": 800, "height": 600, "scale": 1},
        "image_sha256": digest(b"png"),
    }
    card.update(overrides)
    return card


def test_pdf_manifest_passes():
    validate_manifest(manifest([base_card()]))


def test_html_without_document_hash_is_rejected():
    card = html_card()
    del card["document_sha256"]
    with pytest.raises(ValueError, match="document_sha256"):
        validate_manifest(manifest([card]))


def test_secondary_card_cannot_carry_cells():
    card = base_card(authority="secondary", cells=[{
        "method": "M", "dataset": "D", "metric": "PSNR", "condition_raw": "15",
        "shown": "31.0", "pdf_rect": [10, 20, 30, 40],
    }])
    with pytest.raises(ValueError, match="secondary cards must not carry cells"):
        validate_manifest(manifest([card]))


def test_duplicate_card_id_is_rejected():
    with pytest.raises(ValueError, match="duplicate id"):
        validate_manifest(manifest([base_card(), base_card()]))


def test_unordered_crop_points_are_rejected():
    with pytest.raises(ValueError, match="crop_points"):
        validate_manifest(manifest([base_card(crop_points=[300, 20, 10, 400])]))


def test_two_primaries_for_one_claim_are_rejected():
    first = base_card(claim_id="P8-01")
    second = html_card(id="paper-html-3b", claim_id="P8-01")
    with pytest.raises(ValueError, match="already has primary card"):
        validate_manifest(manifest([first, second]))


def test_unreviewed_card_cannot_be_delivered():
    card = base_card(review={"state": "unreviewed"})
    validate_manifest(manifest([card]))
    with pytest.raises(ValueError, match="only reviewed cards"):
        validate_manifest(manifest([card]), require_reviewed=True)


def test_reviewed_card_requires_reviewer():
    card = base_card(review={"state": "reviewed"})
    with pytest.raises(ValueError, match="reviewed cards need a reviewer"):
        validate_manifest(manifest([card]))


def test_secondary_html_never_resolves_a_pdf_claim():
    card = html_card(authority="secondary", claim_id="P8-01")
    data = manifest([card])
    validate_manifest(data)
    with pytest.raises(ValueError, match="Only secondary cards exist"):
        resolve_for_claim(data, "html")


def test_unreviewed_primary_does_not_resolve():
    data = manifest([html_card(review={"state": "unreviewed"})])
    validate_manifest(data)
    with pytest.raises(ValueError, match="human review"):
        resolve_for_claim(data, "html")


def test_claim_id_selects_one_primary():
    first = html_card(claim_id="P8-01")
    second = html_card(id="paper-html-4", claim_id="P8-02")
    data = manifest([first, second])
    validate_manifest(data)
    assert resolve_for_claim(data, "html", "P8-02")["id"] == "paper-html-4"
    with pytest.raises(ValueError, match="Multiple primary"):
        resolve_for_claim(data, "html")
    with pytest.raises(ValueError, match="No primary html card exists for claim"):
        resolve_for_claim(data, "html", "P8-03")


def test_check_files_detects_snapshot_mutation(tmp_path: Path):
    snapshot = tmp_path / "paper.html"
    snapshot.write_text("<html>one</html>", encoding="utf-8")
    image = tmp_path / "table.png"
    image.write_bytes(b"png")
    card = html_card(
        document_sha256=digest(snapshot.read_bytes()),
        image_sha256=digest(image.read_bytes()),
        snapshot_path="paper.html",
        image_path="table.png",
    )
    data = manifest([card])
    validate_manifest(data, base_dir=tmp_path, check_files=True)
    snapshot.write_text("<html>two</html>", encoding="utf-8")
    with pytest.raises(ValueError, match="snapshot hash"):
        validate_manifest(data, base_dir=tmp_path, check_files=True)


def test_check_files_detects_pdf_image_mutation(tmp_path: Path):
    pdf = tmp_path / "paper.pdf"
    pdf.write_bytes(b"%PDF-1.4 trial")
    image = tmp_path / "table.png"
    image.write_bytes(b"png")
    card = base_card(
        source_sha256=digest(pdf.read_bytes()),
        image_sha256=digest(image.read_bytes()),
        source_path="paper.pdf",
        image_path="table.png",
    )
    data = manifest([card])
    validate_manifest(data, base_dir=tmp_path, check_files=True)
    image.write_bytes(b"other")
    with pytest.raises(ValueError, match="image hash"):
        validate_manifest(data, base_dir=tmp_path, check_files=True)


def test_load_manifest_reports_bad_json(tmp_path: Path):
    path = tmp_path / "manifest.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        load_manifest(path)


def test_manifest_round_trips_json(tmp_path: Path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest([html_card()])), encoding="utf-8")
    assert load_manifest(path)["run_id"] == "run_trial"
