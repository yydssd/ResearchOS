"""Tests for the v3.1 table/figure split and hard-case revision."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from p3c_heldout_v3_revise import (  # noqa: E402
    _swap_dataset,
    _wrong_result_number,
    claim_table_like,
    table_like,
)

OUT = Path("D:/ResearchOS/docs/evaluation/p3c_heldout_v3")


def test_prose_with_one_verb_is_not_a_table_dump() -> None:
    claim = {
        "claim_text": "7A indicates a PSNR gain of 0.25, 0.63, 0.36, 0.26 dB for each component.",
        "evidence_text": "7A indicates a PSNR gain of 0.25, 0.63, 0.36, 0.26 dB for each component.",
        "layer": "N",
    }
    assert table_like(claim) is False
    assert claim_table_like(claim) is False


def test_table_row_is_a_table_dump() -> None:
    claim = {
        "claim_text": "S W D PSNR Params FLOPs Base 1 32 3 31.08 6.1M 93.6G Wider 1 64 3 32.09 19.4M 309.9G",
        "evidence_text": "S W D PSNR Params FLOPs Base 1 32 3 31.08 6.1M 93.6G",
        "layer": "N",
    }
    assert table_like(claim) is True
    assert claim_table_like(claim) is True


def test_number_swap_ignores_citation_number() -> None:
    text = "SRCNN [18] achieves a gain of 0.50 dB over the baseline."
    evidence = "SRCNN [18] achieves a gain of 0.50 dB over the baseline."
    new, applied = _wrong_result_number(text, evidence)
    assert applied == "number_swap"
    assert "18" in new
    assert "0.50" not in new


def test_scope_add_uses_concrete_dataset_not_universal_prefix() -> None:
    text = "Our model achieves 31.0 dB PSNR on the benchmark."
    evidence = "Our model achieves 31.0 dB PSNR on the benchmark."
    new, applied = _swap_dataset(text, evidence, "aioir_011")
    assert applied == "scope_add"
    assert new.startswith("On DND")
    assert "For every" not in new


def test_packet_has_blind_text_layers_and_fresh_cases_avoid_universal_prefix() -> None:
    packet = json.loads((OUT / "packet.json").read_text(encoding="utf-8"))
    assert all("user_label" not in c for c in packet["claims"])
    n = [c for c in packet["claims"] if c["layer"] == "N"]
    assert len(n) == 60
    assert sum(1 for c in n if c.get("slice") == "hardcase") == 31
    assert all(c["layer"] == "N" for c in n if c.get("slice") == "hardcase")
    fresh = list(__import__("csv").DictReader((OUT / "annotation_sheet_new7.csv").open(encoding="utf-8")))
    assert len(fresh) == 7
    assert all("For every image restoration task" not in row["claim_text"] for row in fresh)


def test_figure_table_manifest_has_page_screenshots() -> None:
    manifest = json.loads((OUT / "figure_table_manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["rows"]) == 7
    assert all(row["label"] == "null" for row in manifest["rows"])
    assert all(row["screenshot"] and Path(row["screenshot"]).exists() for row in manifest["rows"])
