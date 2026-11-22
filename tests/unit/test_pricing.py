"""P8 cost_usd: committed price table and offline recompute contract."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from research_os.pricing import (
    PriceTableError,
    estimate_cost_usd,
    load_price_table,
    resolve_rates,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PRICE_TABLE = REPO_ROOT / "config" / "pricing" / "deepseek_2026-09-10.json"
EVIDENCE = REPO_ROOT / "reports" / "p8-closeout-p8-real" / "evidence.json"


def test_price_table_is_valid_and_has_official_models() -> None:
    table = load_price_table(PRICE_TABLE)
    assert table["schema"] == "researchos-price-table-v1"
    assert table["currency"] == "USD"
    assert table["unit"] == "per_million_tokens"
    assert table["effective_date"] == "2026-09-10"
    assert "deepseek-flash" in table["models"]
    assert "deepseek-v4-pro" in table["models"]


def test_flash_off_peak_cache_miss_cost() -> None:
    table = load_price_table(PRICE_TABLE)
    cost = estimate_cost_usd(
        table,
        model="deepseek-flash",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
        tier="off_peak",
        cache="miss",
    )
    assert cost == pytest.approx(0.15 + 0.6)


def test_flash_peak_cache_hit_cost() -> None:
    table = load_price_table(PRICE_TABLE)
    cost = estimate_cost_usd(
        table,
        model="deepseek-flash",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
        tier="peak",
        cache="hit",
    )
    assert cost == pytest.approx(0.006 + 1.2)


def test_rates_are_explicit_not_inferred() -> None:
    table = load_price_table(PRICE_TABLE)
    assert resolve_rates(
        table, model="deepseek-flash", tier="off_peak", cache="miss"
    ) == pytest.approx((0.15, 0.6))
    assert resolve_rates(
        table, model="deepseek-flash", tier="peak", cache="miss"
    ) == pytest.approx((0.30, 1.20))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"tier": "weekend", "cache": "miss"},
        {"tier": "off_peak", "cache": "probably"},
    ],
)
def test_bad_tier_or_cache_is_rejected(kwargs: dict[str, str]) -> None:
    table = load_price_table(PRICE_TABLE)
    with pytest.raises(PriceTableError):
        estimate_cost_usd(
            table,
            model="deepseek-flash",
            input_tokens=1,
            output_tokens=1,
            **kwargs,
        )


def test_unknown_model_is_rejected() -> None:
    table = load_price_table(PRICE_TABLE)
    with pytest.raises(PriceTableError, match="model not priced"):
        estimate_cost_usd(
            table,
            model="gpt-4o-mini",
            input_tokens=1,
            output_tokens=1,
            tier="off_peak",
            cache="miss",
        )


@pytest.mark.parametrize("bad_tokens", [-1, 1.5, True])
def test_bad_token_counts_are_rejected(bad_tokens: object) -> None:
    table = load_price_table(PRICE_TABLE)
    with pytest.raises(PriceTableError):
        estimate_cost_usd(
            table,
            model="deepseek-flash",
            input_tokens=bad_tokens,  # type: ignore[arg-type]
            output_tokens=1,
            tier="off_peak",
            cache="miss",
        )


def test_missing_price_key_is_rejected(tmp_path: Path) -> None:
    table = json.loads(PRICE_TABLE.read_text(encoding="utf-8"))
    del table["models"]["deepseek-flash"]["off_peak"]["output"]
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(table), encoding="utf-8")
    with pytest.raises(PriceTableError, match="missing output"):
        load_price_table(broken)


def test_round4_recompute_matches_recorded_tokens(tmp_path: Path) -> None:
    from scripts import recompute_cost_usd as script

    out = tmp_path / "cost"
    code = script.main(["--out", str(out)])
    assert code == 0

    report = json.loads((out / "cost.json").read_text(encoding="utf-8"))
    assert report["task_count"] == 5
    assert report["totals"] == {
        "input_tokens": 33_525,
        "output_tokens": 104_925,
        "total_tokens": 138_450,
        "cost_usd": 0.067984,
    }
    assert report["cost_usd_bounds"]["lower_off_peak_cache_hit"] == 0.063056
    assert report["cost_usd_bounds"]["upper_peak_cache_miss"] == 0.135968
    assert report["tasks"][0]["cost_usd"] == 0.00719
    assert report["cost_usd_status"] == "MEASURED_ESTIMATE"
    assert report["rounding"]["sum_of_rounded_task_costs_usd"] == 0.067984
    assert "P8 round4 cost_usd" in (out / "cost.md").read_text(encoding="utf-8")


def test_recompute_records_explicit_tier_provenance(tmp_path: Path) -> None:
    from scripts import recompute_cost_usd as script

    out = tmp_path / "cost-provenance"
    code = script.main(
        [
            "--out",
            str(out),
            "--tier-basis",
            "recorded 2026-11-18 20:46 Asia/Shanghai, off-peak",
            "--run-generated-at",
            "2026-11-18T12:46:00.208662+00:00",
        ]
    )
    assert code == 0
    report = json.loads((out / "cost.json").read_text(encoding="utf-8"))
    assert report["tier_basis"] == "recorded 2026-11-18 20:46 Asia/Shanghai, off-peak"
    assert report["run_generated_at"] == "2026-11-18T12:46:00.208662+00:00"
