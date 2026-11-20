"""Deterministic claim/evidence identity check for report-level citation support.

The P3c held-out v2 audit found 97/101 claims are exact copies of their evidence
sentence after display cleaning (whitespace, ligature and PDF hyphen repair).
For those claims, citation support is a constructional fact, not a semantic
judgment: the claim *is* the cited sentence.  A model judge can still over-flag
them (table fragment -> unclear; missing adjacent qualifier -> partial).

This module exposes the conservative half of that rule:

- if normalized claim == normalized evidence and no invalidating note is present
  -> ``supported`` (no model call needed);
- if an invalidating note is present (e.g. "results ... are incorrect")
  -> abstain, leave the semantic judge to decide;
- otherwise -> abstain.

The rule never assigns partial/unsupported/unclear.  It only removes the
trivial verbatim-supported cases from the model's workload.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from typing import Any, Mapping, Sequence
import re

# Identity normalization is a *subset* of the frozen display-cleaning rules:
# ligature, residual sigma, PDF hyphen join/compound, whitespace.  It deliberately
# omits ``digit_pair_dup``: collapsing "2020" to "20" would make a genuine
# number mismatch look verbatim.  The 97/101 held-out matches do not depend on
# digit-pair collapsing, so this is strictly safer.
_LIGATURES: dict[str, str] = {
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "ﬅ": "st",
}
_SIGMA_RESIDUAL = re.compile(r"\\sigma")
_HYPHEN_JOIN = re.compile(r"(?<=[a-z])- (?=[a-z])")
_HYPHEN_COMPOUND = re.compile(r"(\w+)- (\w+)")
_WHITESPACE = re.compile(r"\s+")

# A correction/retraction note is the one case where verbatim identity must not
# short-circuit to supported: the cited numbers can be invalidated by a note
# that follows the sentence.  Keep the patterns conservative; "color correction"
# and ordinary "see [100]" notes must not trigger abstention.
_INVALIDATING_NOTE_RE = re.compile(
    r"(?:"
    r"\bnote\s+that\b.{0,240}\b(?:incorrect|erroneous|wrong)\b"
    r"|\b(?:results?|numbers?|scores?|values?)\b.{0,160}\b(?:incorrect|erroneous|wrong)\b"
    r"|\bretract(?:ed|ion)?\b"
    r"|\berratum\b"
    r"|\bcorrection\s+to\s+(?:the\s+)?(?:paper|article|manuscript)\b"
    r"|\bsupersed(?:e|ed|es)\b"
    r"|\bnot\s+correct\b"
    r"|\b(?:are|is)\s+wrong\b"
    r")",
    re.IGNORECASE | re.DOTALL,
)

_NOTE_FIELDS = (
    "source_excerpt",
    "context_before",
    "context_after",
    "context_sentence",
    "evidence_text",
)


def normalize_identity(text: str) -> str:
    """Normalize text for identity comparison, not for display.

    Applies only ligature repair, residual ``\\sigma`` cleanup, PDF hyphen
    join/compound, and whitespace collapse.  It does not apply the display
    layer's digit-pair collapse, so two different numbers cannot become equal
    by normalization.
    """

    if not isinstance(text, str) or not text.strip():
        return ""
    current = text
    for src, dst in _LIGATURES.items():
        current = current.replace(src, dst)
    current = _SIGMA_RESIDUAL.sub("σ", current)
    current = _HYPHEN_JOIN.sub("", current)
    current = _HYPHEN_COMPOUND.sub(r"\1-\2", current)
    return _WHITESPACE.sub(" ", current).strip()


def invalidating_note_text(claim: Mapping[str, Any]) -> str:
    """Return the first note-bearing field that contains an invalidation cue."""

    for field in _NOTE_FIELDS:
        value = claim.get(field)
        if isinstance(value, str) and _INVALIDATING_NOTE_RE.search(value):
            return field
    return ""


@dataclass(frozen=True)
class VerbatimDecision:
    """One claim's deterministic pre-pass result."""

    claim_id: str
    label: str | None
    reason: str
    claim_norm: str
    evidence_norm: str
    invalidating_note_field: str = ""

    @property
    def verbatim(self) -> bool:
        return bool(self.claim_norm) and self.claim_norm == self.evidence_norm

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "label": self.label,
            "reason": self.reason,
            "verbatim": self.verbatim,
            "claim_norm_sha": _sha256(self.claim_norm),
            "evidence_norm_sha": _sha256(self.evidence_norm),
            "invalidating_note_field": self.invalidating_note_field,
        }


def decide_verbatim_support(claim: Mapping[str, Any]) -> VerbatimDecision:
    """Decide whether a claim can be supported without a semantic judge."""

    claim_id = str(claim.get("claim_id") or "")
    claim_text = claim.get("claim_text")
    evidence_text = claim.get("evidence_text")
    if not isinstance(claim_text, str) or not isinstance(evidence_text, str):
        return VerbatimDecision(claim_id, None, "missing_text", "", "")
    claim_norm = normalize_identity(claim_text)
    evidence_norm = normalize_identity(evidence_text)
    if not claim_norm or not evidence_norm:
        return VerbatimDecision(claim_id, None, "empty_text", claim_norm, evidence_norm)
    if claim_norm != evidence_norm:
        return VerbatimDecision(claim_id, None, "not_verbatim", claim_norm, evidence_norm)
    note_field = invalidating_note_text(claim)
    if note_field:
        return VerbatimDecision(
            claim_id,
            None,
            "invalidating_note",
            claim_norm,
            evidence_norm,
            note_field,
        )
    return VerbatimDecision(
        claim_id,
        "supported",
        "verbatim_identity",
        claim_norm,
        evidence_norm,
    )


def apply_verbatim_support(
    labels: Mapping[str, str],
    claims: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, str], dict[str, Any]]:
    """Apply the pre-pass to a judge label map.

    Returns ``(updated_labels, report)``.  Only claims that are verbatim and
    have no invalidating note are changed, and only to ``supported``.  A claim
    with no existing label is added when the rule applies, which is what a
    future pre-filtered judge run needs.
    """

    updated = dict(labels)
    decisions: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    counts: dict[str, int] = {
        "claims": 0,
        "verbatim": 0,
        "bypassed_supported": 0,
        "withheld_invalidating_note": 0,
        "not_verbatim": 0,
        "missing_or_empty_text": 0,
        "changed_from_judge": 0,
        "added_without_label": 0,
        "already_supported": 0,
    }
    for claim in claims:
        counts["claims"] += 1
        decision = decide_verbatim_support(claim)
        decisions.append(decision.to_dict())
        if decision.verbatim:
            counts["verbatim"] += 1
        if decision.reason == "invalidating_note":
            counts["withheld_invalidating_note"] += 1
        elif decision.reason == "not_verbatim":
            counts["not_verbatim"] += 1
        elif decision.reason in {"missing_text", "empty_text"}:
            counts["missing_or_empty_text"] += 1
        if decision.label != "supported":
            continue
        counts["bypassed_supported"] += 1
        claim_id = decision.claim_id
        old = updated.get(claim_id)
        if old == "supported":
            counts["already_supported"] += 1
            continue
        updated[claim_id] = "supported"
        if old is None:
            counts["added_without_label"] += 1
            changed.append({"claim_id": claim_id, "from": None, "to": "supported"})
        else:
            counts["changed_from_judge"] += 1
            changed.append({"claim_id": claim_id, "from": old, "to": "supported"})
    report = {
        "rule": "normalized_claim == normalized_evidence and no invalidating note -> supported",
        "counts": counts,
        "changed": changed,
        "decisions": decisions,
    }
    return updated, report


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
