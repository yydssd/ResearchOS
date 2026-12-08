"""Evidence-linked, reviewed publication corrections, separate from P5.

The caller supplies reviewed source-version and locator mappings. This does
not discover errata, resolve arbitrary aliases, or overwrite reported facts.
"""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable

from research_os.domain.enums import EvidenceType
from research_os.domain.models import Evidence, QuantitativeEvidence


def _key(text: str | None) -> str:
    return " ".join((text or "").casefold().split())


@dataclass(frozen=True)
class TableLocator:
    source: str
    page: str
    table: str
    row: str


@dataclass(frozen=True)
class NoticeLocator:
    source: str
    page: str
    fragment: str


@dataclass(frozen=True)
class ReviewedCorrection:
    method: str
    dataset: str
    metric: str
    original: TableLocator
    corrected: TableLocator
    authority: NoticeLocator
    comparator_note: NoticeLocator


@dataclass(frozen=True)
class PublicationCorrection:
    method: str
    dataset: str
    metric: str
    original_fact: QuantitativeEvidence
    corrected_fact: QuantitativeEvidence
    original_evidence: Evidence
    corrected_evidence: Evidence
    authority: Evidence
    comparator_note: Evidence


def _located(e: Evidence) -> bool:
    return (bool(e.chunk_id) and e.char_start is not None and e.char_end is not None
            and 0 <= e.char_start < e.char_end)


def link_reviewed_correction(
    spec: ReviewedCorrection,
    facts: Iterable[QuantitativeEvidence],
    evidence: Iterable[Evidence],
) -> PublicationCorrection | None:
    """Return a directed revision only with both unique table cells and notices."""
    scope = _key(spec.method), _key(spec.dataset), _key(spec.metric)
    if not all(scope):
        return None
    sources = {spec.original.source, spec.corrected.source, spec.authority.source}
    if len(sources) != 3 or spec.comparator_note.source != spec.corrected.source:
        return None
    records = list(evidence)
    indexed = {e.id: e for e in records}
    if len(indexed) != len(records):
        return None
    cells = list(facts)

    def resolve(locator: TableLocator, *, allow_original_alias: bool):
        found = []
        for fact in cells:
            ev = indexed.get(fact.evidence_id)
            if not ev or ev.evidence_type != EvidenceType.TABLE or not _located(ev):
                continue
            if (ev.source_version_id, ev.page_label, ev.table, fact.table, _key(fact.row)) != (
                locator.source, locator.page, locator.table, locator.table, _key(locator.row)
            ):
                continue
            if (_key(fact.dataset), _key(fact.metric)) != scope[1:]:
                continue
            found.append((fact, ev))
        if len(found) != 1:
            return None
        fact, ev = found[0]
        method = _key(fact.method)
        # The Ours alias applies only to the reviewed original row, not to all
        # values in the source, nor to an attributed but disagreeing model.
        if method != scope[0] and not (
            allow_original_alias and _key(locator.row) == "ours" and not method
        ):
            return None
        if fact.value is None or not isfinite(fact.value) or fact.delta is not None:
            return None
        return fact, ev

    def notice(locator: NoticeLocator) -> Evidence | None:
        fragment = _key(locator.fragment)
        if not fragment:
            return None
        candidates = [
            ev for ev in records if ev.source_version_id == locator.source
            and ev.page_label == locator.page and ev.evidence_type == EvidenceType.TEXT
            and _located(ev) and fragment in _key(ev.text)
        ]
        return candidates[0] if len(candidates) == 1 else None

    old = resolve(spec.original, allow_original_alias=True)
    new = resolve(spec.corrected, allow_original_alias=False)
    authority = notice(spec.authority)
    clarification = notice(spec.comparator_note)
    if old is None or new is None or authority is None or clarification is None:
        return None
    before, after = old[0], new[0]
    if (before.value == after.value or _key(before.protocol) != _key(after.protocol)
        or (before.unit and after.unit and _key(before.unit) != _key(after.unit))):
        return None
    return PublicationCorrection(
        spec.method, spec.dataset, spec.metric, before, after, old[1], new[1],
        authority, clarification,
    )

