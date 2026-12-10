"""Validate table visual evidence manifests; no rendering and no network."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

SCHEMA = "research-os/table-evidence-manifest/v1"
_CARD_ID = re.compile(r"[a-z0-9][a-z0-9-]*")
_HEX = re.compile(r"[0-9a-f]{64}")
_STATES = {"unreviewed", "reviewed", "contested"}
_KINDS = {"pdf_page", "author_html"}


def _fail(errors: list[str], message: str) -> None:
    errors.append(message)


def _is_hex(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX.fullmatch(value))


def _is_number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _rect(value: object) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 4
        and all(_is_number(n) for n in value)
        and value[0] < value[2]
        and value[1] < value[3]
    )


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_manifest(
    manifest: object,
    base_dir: Path | None = None,
    check_files: bool = False,
    require_reviewed: bool = False,
) -> None:
    """Raise ValueError listing every schema violation found."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object.")
    if manifest.get("schema") != SCHEMA:
        _fail(errors, f"schema must be {SCHEMA!r}.")
    if not isinstance(manifest.get("run_id"), str) or not manifest["run_id"].strip():
        _fail(errors, "run_id is required.")
    created = manifest.get("created_at")
    if not isinstance(created, str) or not created.strip():
        _fail(errors, "created_at is required.")
    else:
        try:
            datetime.fromisoformat(created.replace("Z", "+00:00"))
        except ValueError:
            _fail(errors, "created_at must be ISO 8601.")
    cards = manifest.get("cards")
    if not isinstance(cards, list) or not cards:
        _fail(errors, "cards must be a non-empty list.")
        cards = []

    seen: set[str] = set()
    primary_claims: dict[str, str] = {}
    for index, card in enumerate(cards):
        where = f"cards[{index}]"
        if not isinstance(card, dict):
            _fail(errors, f"{where}: card must be an object.")
            continue
        name = card.get("id")
        if not isinstance(name, str) or not _CARD_ID.fullmatch(name):
            _fail(errors, f"{where}: id must be a lowercase slug.")
        elif name in seen:
            _fail(errors, f"{where}: duplicate id {name!r}.")
        else:
            seen.add(name)
            where = name
        kind = card.get("source_kind")
        if kind not in _KINDS:
            _fail(errors, f"{where}: source_kind must be one of {sorted(_KINDS)}.")
        authority = card.get("authority")
        if authority not in {"primary", "secondary"}:
            _fail(errors, f"{where}: authority must be primary or secondary.")
        review = card.get("review")
        state = review.get("state") if isinstance(review, dict) else None
        if state not in _STATES:
            _fail(errors, f"{where}: review.state must be one of {sorted(_STATES)}.")
        elif state == "reviewed" and (
            not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip()
        ):
            _fail(errors, f"{where}: reviewed cards need a reviewer.")
        elif require_reviewed and state != "reviewed":
            _fail(errors, f"{where}: only reviewed cards may be delivered.")
        if not isinstance(card.get("table_label"), str) or not card["table_label"].strip():
            _fail(errors, f"{where}: table_label is required.")
        if not _is_hex(card.get("image_sha256")):
            _fail(errors, f"{where}: image_sha256 must be sha256 hex.")

        claim = card.get("claim_id")
        if claim is not None and (not isinstance(claim, str) or not claim.strip()):
            _fail(errors, f"{where}: claim_id must be a non-empty string when present.")
        if authority == "primary" and isinstance(claim, str) and claim.strip():
            if claim in primary_claims:
                _fail(errors, f"{where}: claim {claim!r} already has primary card {primary_claims[claim]!r}.")
            else:
                primary_claims[claim] = name

        cells = card.get("cells", [])
        if not isinstance(cells, list):
            _fail(errors, f"{where}: cells must be a list.")
            cells = []
        if authority == "secondary" and cells:
            _fail(errors, f"{where}: secondary cards must not carry cells.")
        if card.get("claim_scope") == "numeric" and authority == "secondary":
            _fail(errors, f"{where}: secondary cards cannot claim numeric scope.")

        if kind == "pdf_page":
            if not _is_hex(card.get("source_sha256")):
                _fail(errors, f"{where}: source_sha256 must be sha256 hex.")
            page = card.get("page")
            if type(page) is not int or page < 1:
                _fail(errors, f"{where}: page must be a positive integer.")
            if not _rect(card.get("crop_points")):
                _fail(errors, f"{where}: crop_points must be four ordered finite numbers.")
            table = card.get("table")
            if table is not None and (type(table) is not int or table < 1):
                _fail(errors, f"{where}: table must be a positive integer when present.")
            for cell in cells:
                if not isinstance(cell, dict):
                    _fail(errors, f"{where}: each cell must be an object.")
                    continue
                for field in ("method", "dataset", "metric", "condition_raw", "shown"):
                    if not isinstance(cell.get(field), str):
                        _fail(errors, f"{where}: cell.{field} must be a string.")
                if not _rect(cell.get("pdf_rect")):
                    _fail(errors, f"{where}: cell.pdf_rect must be four ordered finite numbers.")

        if kind == "author_html":
            url = card.get("document_url")
            try:
                parsed = urlsplit(url) if isinstance(url, str) else None
            except ValueError:
                parsed = None
            if parsed is None or parsed.scheme not in {"http", "https"} or not parsed.netloc:
                _fail(errors, f"{where}: document_url must be http(s).")
            if not isinstance(card.get("document_version"), str) or not card["document_version"].strip():
                _fail(errors, f"{where}: document_version is required.")
            if not _is_hex(card.get("document_sha256")):
                _fail(errors, f"{where}: document_sha256 must be sha256 hex.")
            if not isinstance(card.get("dom_id"), str) or not card["dom_id"].strip():
                _fail(errors, f"{where}: dom_id is required.")
            viewport = card.get("viewport")
            if not isinstance(viewport, dict):
                _fail(errors, f"{where}: viewport is required.")
            else:
                for field in ("x", "y", "width", "height", "scale"):
                    if not _is_number(viewport.get(field)):
                        _fail(errors, f"{where}: viewport.{field} must be finite.")
                if not (viewport.get("width", 0) > 0 and viewport.get("height", 0) > 0):
                    _fail(errors, f"{where}: viewport width and height must be positive.")
            for field in ("snapshot_path", "image_path"):
                value = card.get(field)
                if value is not None and (not isinstance(value, str) or not value.strip()):
                    _fail(errors, f"{where}: {field} must be a non-empty relative path.")

        if check_files and isinstance(base_dir, Path):
            if kind == "author_html":
                snapshot = card.get("snapshot_path")
                if isinstance(snapshot, str) and snapshot.strip():
                    path = (base_dir / snapshot).resolve()
                    if not path.is_file():
                        _fail(errors, f"{where}: snapshot does not exist: {snapshot}.")
                    elif _digest(path) != card.get("document_sha256"):
                        _fail(errors, f"{where}: snapshot hash does not match document_sha256.")
                image = card.get("image_path")
                if isinstance(image, str) and image.strip():
                    path = (base_dir / image).resolve()
                    if not path.is_file():
                        _fail(errors, f"{where}: image does not exist: {image}.")
                    elif _digest(path) != card.get("image_sha256"):
                        _fail(errors, f"{where}: image hash does not match image_sha256.")
            else:
                source = card.get("source_path")
                if isinstance(source, str) and source.strip():
                    path = (base_dir / source).resolve()
                    if not path.is_file():
                        _fail(errors, f"{where}: source does not exist: {source}.")
                    elif _digest(path) != card.get("source_sha256"):
                        _fail(errors, f"{where}: source hash does not match source_sha256.")
                image = card.get("image_path")
                if isinstance(image, str) and image.strip():
                    path = (base_dir / image).resolve()
                    if not path.is_file():
                        _fail(errors, f"{where}: image does not exist: {image}.")
                    elif _digest(path) != card.get("image_sha256"):
                        _fail(errors, f"{where}: image hash does not match image_sha256.")

    if errors:
        raise ValueError("\n".join(errors))


def load_manifest(path: Path, **kwargs) -> dict:
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Manifest is not valid JSON: {exc}") from exc
    validate_manifest(manifest, base_dir=Path(path).resolve().parent, **kwargs)
    return manifest


def resolve_for_claim(manifest: dict, locator_kind: str, claim_id: str | None = None) -> dict:
    """Return the primary card for a claim locator; never let secondary fill in.

    locator_kind is "pdf" or "html". Pass claim_id when the manifest holds more
    than one claim. Raises ValueError when no primary exists, when several
    primary cards compete, or when a source conflict is declared.
    """
    if locator_kind not in {"pdf", "html"}:
        raise ValueError("locator_kind must be pdf or html.")
    kind = "pdf_page" if locator_kind == "pdf" else "author_html"
    primary = [c for c in manifest["cards"] if c.get("source_kind") == kind and c.get("authority") == "primary"]
    if claim_id is not None:
        primary = [c for c in primary if c.get("claim_id") == claim_id]
        if not primary:
            raise ValueError(f"No primary {locator_kind} card exists for claim {claim_id!r}.")
    if not primary:
        secondary = [c for c in manifest["cards"] if c.get("source_kind") == kind]
        if secondary:
            raise ValueError("Only secondary cards exist; they cannot support a claim.")
        raise ValueError(f"No primary {locator_kind} card exists.")
    conflicts = [c for c in manifest["cards"] if c.get("review", {}).get("state") == "contested"]
    if conflicts:
        raise ValueError("A contested card exists; resolve the source conflict before use.")
    if len(primary) > 1:
        raise ValueError("Multiple primary cards compete for this locator.")
    if primary[0].get("review", {}).get("state") != "reviewed":
        raise ValueError("Primary card has not passed human review.")
    return primary[0]
