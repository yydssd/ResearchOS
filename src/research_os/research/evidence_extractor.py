"""Evidence extraction with exact source offsets (plan §2.2, §15).

Week 1 shipped a deterministic heuristic extractor (invariant 2.5: prefer
deterministic code); the LLM-backed semantic extractor plugs in through the same
interface later. Evidence always carries an identifiable source location
(invariant 2.1 / plan §7.4).

Offset correctness is part of that contract: sentences are located by interval
in the *original* chunk text, never by searching a rewritten copy, because a
citation is only checkable if `chunk.text[start:end]` is the quoted sentence.
"""

from __future__ import annotations

import hashlib
import re
from typing import Protocol

from research_os.domain.enums import EvidenceType
from research_os.domain.models import DocumentChunk, Evidence, new_id
from research_os.research.claims import is_scoped_short_result

# Lines that are navigation/boilerplate rather than content.
_BOILERPLATE = re.compile(
    r"^\s*(arxiv|doi|accepted|received|corresponding author|e-mail|github|project page"
    r"|references|bibliography|©|copyright)\b",
    re.IGNORECASE,
)
_MIN_EVIDENCE_CHARS = 60

# A sentence ends at . ! or ? followed by whitespace. Decimals ("39.18") are safe
# because the dot there is not followed by whitespace.  A few common scholarly
# abbreviations also end in a period followed by whitespace ("Fig. 11"), so the
# boundary finder has to ignore those periods or it emits fragments such as
# "11, which demonstrate ...".
_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_ABBREVIATIONS = {
    "fig.",
    "figs.",
    "figure.",
    "figures.",
    "tab.",
    "table.",
    "eq.",
    "eqs.",
    "ref.",
    "refs.",
    "sec.",
    "section.",
    "no.",
    "vs.",
    "e.g.",
    "i.e.",
    "cf.",
    "approx.",
    "resp.",
    "dr.",
    "prof.",
    "mr.",
    "ms.",
    "al.",
}


def _is_abbreviation_boundary(text: str, whitespace_start: int) -> bool:
    """True when the period before this whitespace belongs to an abbreviation.

    The check is deliberately narrow: only a token in ``_ABBREVIATIONS`` is
    protected.  ``et al.`` is the one exception: merge it with a following
    lowercase/opening token (citation continuation), but split it before a new
    capitalized sentence.
    """
    dot = whitespace_start - 1
    if dot < 0 or text[dot] != ".":
        return False
    word_start = dot
    while (
        word_start > 0
        and not text[word_start - 1].isspace()
        and text[word_start - 1] not in "([{"
    ):
        word_start -= 1
    token = text[word_start : dot + 1].lower()
    if token not in _ABBREVIATIONS:
        return False
    if token == "al.":
        next_char = text[whitespace_start : whitespace_start + 1]
        return not next_char.isupper()
    return True

# Evidence must be a *complete* sentence: only a terminated clause can carry a
# falsifiable claim. Web pages are full of long but unterminated label runs
# ("Bibliographic Explorer Toggle Connected Papers ..."), which pass any length
# gate yet say nothing, so requiring a terminator is what separates prose from
# chrome. Trailing closing quotes/brackets are tolerated because prose commonly
# ends with `."` or `.)`.
_TERMINAL = re.compile(r"[.!?][\"'”’\)\]]*$")


def is_complete_sentence(sentence: str) -> bool:
    """True when the text ends with sentence punctuation (optionally quoted)."""
    return bool(_TERMINAL.search(sentence.rstrip()))


def sentence_spans(text: str) -> list[tuple[int, int, str]]:
    """Sentence intervals (start, end, sentence) over the unmodified text."""
    spans: list[tuple[int, int, str]] = []

    def _push(raw: str, offset: int) -> None:
        stripped = raw.strip()
        if not stripped:
            return
        lead = len(raw) - len(raw.lstrip())
        start = offset + lead
        spans.append((start, start + len(stripped), stripped))

    start = 0
    for match in _BOUNDARY.finditer(text):
        if _is_abbreviation_boundary(text, match.start()):
            continue
        _push(text[start : match.start()], start)
        start = match.end()
    _push(text[start:], start)
    return spans


def _split_sentences(text: str) -> list[str]:
    """Sentence strings only (kept for callers that do not need offsets)."""
    return [sentence for _, _, sentence in sentence_spans(text)]


def has_location(evidence: Evidence) -> bool:
    """True when the evidence can be located again inside its source (plan §2.2).

    A chunk id is sufficient because chunks carry page/section themselves; a bare
    section or page label also counts for sources loaded without chunking.
    """
    return bool(evidence.chunk_id or evidence.section or evidence.page_label)


class EvidenceExtractor(Protocol):
    def extract(self, chunks: list[DocumentChunk]) -> list[Evidence]: ...


class HeuristicEvidenceExtractor:
    """Sentence-level extraction with source-location provenance."""

    def extract(self, chunks: list[DocumentChunk]) -> list[Evidence]:
        evidence: list[Evidence] = []
        seen: set[str] = set()
        for chunk in chunks:
            for start, end, sentence in sentence_spans(chunk.text):
                if not is_complete_sentence(sentence):
                    continue  # label run or sentence truncated at a page/chunk break
                if _BOILERPLATE.match(sentence):
                    continue
                if len(sentence) < _MIN_EVIDENCE_CHARS and not is_scoped_short_result(sentence):
                    continue
                digest = hashlib.sha256(sentence.encode("utf-8")).hexdigest()
                if digest in seen:
                    continue
                seen.add(digest)
                evidence.append(
                    Evidence(
                        id=new_id("e"),
                        source_version_id=chunk.source_version_id,
                        evidence_type=EvidenceType.TEXT,
                        text=sentence,
                        section=chunk.section,
                        page_index=chunk.page_index,
                        page_label=chunk.page_label,
                        chunk_id=chunk.id,
                        char_start=start,
                        char_end=end,
                        content_hash=digest,
                    )
                )
        return evidence
