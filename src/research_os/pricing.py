"""Price-table loading and token-cost estimation.

The table is deliberately a committed JSON file, not a hard-coded constant:
price changes are recorded with an effective date, a source URL and a sha256.
The estimator never treats a missing price as zero; callers must pass an
explicit model, tier and cache assumption.
"""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Mapping

SCHEMA = "researchos-price-table-v1"
CURRENCY = "USD"
UNIT = "per_million_tokens"
TIERS = ("peak", "off_peak")
CACHES = ("hit", "miss")
MICRO_USD = Decimal("0.000001")


class PriceTableError(ValueError):
    """Raised when a price table or lookup cannot be used honestly."""


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PriceTableError(f"{field} must be a number, got {value!r}")
    if value < 0:
        raise PriceTableError(f"{field} must be non-negative, got {value!r}")
    return float(value)


def load_price_table(path: str | Path) -> dict[str, Any]:
    """Read and validate a price table; no network access."""
    table_path = Path(path)
    if not table_path.exists():
        raise PriceTableError(f"price table not found: {table_path}")
    try:
        table = json.loads(table_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PriceTableError(f"price table is not valid JSON: {exc}") from exc
    if not isinstance(table, dict):
        raise PriceTableError("price table must be a JSON object")
    if table.get("schema") != SCHEMA:
        raise PriceTableError(f"unsupported schema: {table.get('schema')!r}")
    if table.get("currency") != CURRENCY:
        raise PriceTableError(f"currency must be {CURRENCY!r}")
    if table.get("unit") != UNIT:
        raise PriceTableError(f"unit must be {UNIT!r}")

    models = table.get("models")
    if not isinstance(models, dict) or not models:
        raise PriceTableError("models must be a non-empty object")
    for model, entry in models.items():
        if not isinstance(entry, dict):
            raise PriceTableError(f"{model}: model entry must be an object")
        for tier in TIERS:
            rates = entry.get(tier)
            if not isinstance(rates, dict):
                raise PriceTableError(f"{model}.{tier}: rates must be an object")
            for key in ("cache_hit_input", "cache_miss_input", "output"):
                if key not in rates:
                    raise PriceTableError(f"{model}.{tier}: missing {key}")
                _number(rates[key], f"{model}.{tier}.{key}")
    return table


def model_entry(table: Mapping[str, Any], model: str) -> Mapping[str, Any]:
    entry = table["models"].get(model)
    if not isinstance(entry, dict):
        raise PriceTableError(f"model not priced: {model!r}")
    return entry


def resolve_rates(
    table: Mapping[str, Any],
    *,
    model: str,
    tier: str,
    cache: str,
) -> tuple[float, float]:
    """Return (input $/1M, output $/1M) for an explicit tier/cache assumption."""
    if tier not in TIERS:
        raise PriceTableError(f"tier must be one of {TIERS}, got {tier!r}")
    if cache not in CACHES:
        raise PriceTableError(f"cache must be one of {CACHES}, got {cache!r}")
    rates = model_entry(table, model)[tier]
    input_key = f"cache_{cache}_input"
    if input_key not in rates:
        raise PriceTableError(f"{model}.{tier}: missing {input_key}")
    return (
        _number(rates[input_key], f"{model}.{tier}.{input_key}"),
        _number(rates["output"], f"{model}.{tier}.output"),
    )


def estimate_cost_usd(
    table: Mapping[str, Any],
    *,
    model: str,
    input_tokens: int,
    output_tokens: int,
    tier: str,
    cache: str,
) -> float:
    """Estimate USD for one usage row; missing usage must not become a fake zero."""
    if isinstance(input_tokens, bool) or not isinstance(input_tokens, int):
        raise PriceTableError("input_tokens must be an integer")
    if isinstance(output_tokens, bool) or not isinstance(output_tokens, int):
        raise PriceTableError("output_tokens must be an integer")
    if input_tokens < 0 or output_tokens < 0:
        raise PriceTableError("token counts must be non-negative")
    input_rate, output_rate = resolve_rates(table, model=model, tier=tier, cache=cache)
    amount = (
        Decimal(input_tokens) * Decimal(str(input_rate))
        + Decimal(output_tokens) * Decimal(str(output_rate))
    ) / Decimal(1_000_000)
    return float(amount.quantize(MICRO_USD, rounding=ROUND_HALF_UP))
