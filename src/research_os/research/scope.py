"""Block-level scope context for claim identity (P4 spec §4, plan §16).

Identity taken from a single sentence reaches a complete key 0 times in 215 real
claims (10-document probe): papers name the task in the subsection heading
("Classical image SR.") and the dataset in the first sentence of a subsection,
then keep saying "this dataset". So scope is resolved at block level, and the
per-chunk provenance is kept so `inspect-claim` can show where it came from.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from research_os.domain.models import DocumentChunk
from research_os.research.conditions import extract_condition_map
from research_os.research.lexicon import TASKS, datasets_in


@dataclass(frozen=True)
class BlockScope:
    """Task/dataset/condition context a claim inherits from its section.

    Conditions are a kind->value map plus a kind->tier map, not one tuple with one
    tier: S4 added two high-frequency kinds, and a single tier would either
    over-claim (a `sentence` covering an inherited backbone) or under-claim (an
    inherited backbone sinking a sentence-stated protocol). Each kind keeps the
    tier it actually came from.
    """

    task: str | None = None
    datasets: frozenset[str] = frozenset()
    inherited_from: dict[str, str] = field(default_factory=dict)
    conditions: dict[str, str] = field(default_factory=dict)
    condition_tiers: dict[str, str] = field(default_factory=dict)


def _task_of(text: str) -> str | None:
    low = text.lower()
    for phrase, canonical in TASKS:
        if phrase in low:
            return canonical
    return None


_ABSTRACT = re.compile(r"^\s*(?:\d+\.?\s*)?abstract\s*$", re.IGNORECASE)


def _document_task(chunks: list[DocumentChunk]) -> str | None:
    """The paper's own task, used when a heading names none.

    The abstract is read first: a later section may study a second task ("early
    work studied super-resolution in isolation") without that becoming the
    document's task. Falls back to the first chunk that names a task at all.
    """
    for chunk in chunks:
        if _ABSTRACT.match(chunk.section or ""):
            task = _task_of(chunk.text)
            if task:
                return task
    for chunk in chunks:
        task = _task_of(chunk.text)
        if task:
            return task
    return None


def _datasets_of(text: str) -> frozenset[str]:
    return frozenset(datasets_in(text))


# Conditions that belong to one sentence's own setup and must never become a
# section default. An ablation arm ("switch to the Gaussian filter") names one
# variant; inheriting it would label every other sentence in the section with
# that arm and hide the difference between arms (P5 CP-07). `aggregate` is the
# same shape: "averaged across tasks" in one results sentence must not tag every
# later per-benchmark number as an average.
_LOCAL_KINDS = frozenset({"arm", "aggregate"})


def _section_conditions(text: str) -> dict[str, str]:
    return {k: v for k, v in extract_condition_map(text).items() if k not in _LOCAL_KINDS}


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def datasets_for_offset(text: str, char_start: int | None) -> frozenset[str] | None:
    """The dataset in force at `char_start`, from the nearest preceding sentence.

    Section scope keeps the first dataset named in a section, but a results
    paragraph often switches: "On CBSD68 ... At sigma=100 ... 20.71 dB. On
    Urban100 ...". The second sentence inherits CBSD68, not the section's
    Urban100. Only the current paragraph is considered; a blank line resets it,
    because a new paragraph may introduce a new benchmark.
    """
    if char_start is None or char_start <= 0:
        return None
    prefix = text[:char_start]
    cut = max(prefix.rfind("\n\n"), prefix.rfind("\r\n\r\n"))
    if cut >= 0:
        prefix = prefix[cut:].strip()
    current: frozenset[str] | None = None
    for sentence in _SENTENCE_END.split(prefix):
        found = _datasets_of(sentence)
        if found:
            current = found
    return current


def build_section_scopes(chunks: list[DocumentChunk]) -> dict[str, BlockScope]:
    """Map chunk id -> scope inherited from its section.

    Dataset inheritance is deliberately narrow: a heading that names a dataset
    wins, otherwise only the section's first dataset-naming chunk is inherited.
    That covers "name it once, then say 'this dataset'" and nothing more - no
    pronoun or alias resolution, which would need real coreference.

    Conditions follow the same shape: a heading that names the setup wins,
    otherwise the section's first condition-bearing sentence becomes the
    default for the rest of the section.
    """
    scopes: dict[str, BlockScope] = {}
    sections: dict[tuple[str, str | None], list[DocumentChunk]] = {}
    by_source: dict[str, list[DocumentChunk]] = {}
    for chunk in chunks:
        sections.setdefault((chunk.source_version_id, chunk.section), []).append(chunk)
        by_source.setdefault(chunk.source_version_id, []).append(chunk)
    document_tasks = {sv: _document_task(group) for sv, group in by_source.items()}

    for (source_version, section), group in sections.items():
        heading_task = _task_of(section or "")
        inherited = _datasets_of(section or "")
        provenance: dict[str, str] = {}
        if heading_task:
            provenance["task"] = "heading"
        elif document_tasks.get(source_version):
            provenance["task"] = "document"
        # A table row is a measurement, not a statement of the setup. Its cells
        # ("Params 3.46 M") must not become a section-wide `scale=3.46m` that
        # every claim in the section then inherits.
        prose = [member for member in group if member.table_block is None]
        if inherited:
            provenance["datasets"] = "heading"
        else:
            for chunk in prose:
                found = _datasets_of(chunk.text)
                if found:
                    inherited = found
                    provenance["datasets"] = "section-first-mention"
                    break
        task = heading_task or document_tasks.get(source_version)
        conditions: dict[str, str] = _section_conditions(section or "")
        tiers: dict[str, str] = {kind: "heading" for kind in conditions}
        if not conditions:
            for member in prose:
                found = _section_conditions(member.text)
                if found:
                    conditions = dict(found)
                    tiers = {kind: "section-first-mention" for kind in found}
                    break
        # Per-kind top-up: a heading that names one kind must not stop the section
        # from contributing the others (design §8.2).
        for member in prose:
            for kind, value in _section_conditions(member.text).items():
                if kind not in conditions:
                    conditions[kind] = value
                    tiers[kind] = "section-first-mention"
        for chunk in group:
            scopes[chunk.id] = BlockScope(task, inherited, dict(provenance), conditions, tiers)
    return scopes
