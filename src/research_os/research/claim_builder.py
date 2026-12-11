"""Claim construction: identity, merge, relations (plan §16).

Grouping is by `ClaimIdentity`, never by wording similarity. Two sentences that
read alike but differ in dataset, task, metric, direction, condition or reported
value stay two claims - the plan forbids collapsing `A improves Rain100H` and
`A improves SIDD` into `A improves image restoration`.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Protocol

from research_os.domain.enums import ClaimStatus, ClaimType, ConfidenceLabel, EvidenceRelation, EvidenceType
from research_os.domain.models import (
    Claim,
    ClaimEvidenceRelation,
    DocumentChunk,
    Evidence,
    QuantitativeEvidence,
)
from research_os.research.claims import (
    ClaimIdentity,
    classify_claim,
    extract_identity,
    may_merge,
)
from research_os.research.scope import BlockScope, build_section_scopes, datasets_for_offset

# A sentence becomes a claim candidate when it asserts something measurable, or
# when it hedges: speculation is a claim with no supporting evidence, and the memo
# must show it as such rather than silently dropping it. Stems, not whole words:
# "demonstrate" missed "demonstrating" and "improve" missed "improving", so a
# result sentence written in the progressive tense never reached the ledger.
# Method verbs are here because a report that can only state results cannot say
# what the paper proposed; without them "we introduce X" never becomes a claim
# and every method fact fails coverage by construction.
_CLAIM_MARKERS = re.compile(
    r"(improv|outperform|achiev|gain|reduc|increas|enabl|demonstrat|show|report|reach|"
    r"introduc|propos|present|design|decoupl|formulat|leverag|learn|"
    r"%|\bPSNR\b|\bSSIM\b|\berror\b|\baccuracy\b)",
    re.IGNORECASE,
)
_SPECULATION_MARKERS = re.compile(
    r"(we believe|believe that|suggest|hypothesiz|may\b|could\b|might\b|future work|we expect|"
    r"potentially|we hope|in principle|generalizes to other)",
    re.IGNORECASE,
)
_COMPARATIVE = re.compile(r"(improve|outperform|better|gain|surpass|exceed)", re.IGNORECASE)
# HTML tables do not always reach the extractor as `EvidenceType.TABLE`: the
# loader can flatten `<tr>`/`<td>` into a TEXT line first, and that line still
# matches `_CLAIM_MARKERS` (several PSNR/SSIM cells, "Column 1", many numbers).
# Such rows belong to Table Evidence / the quantitative ledger, not to prose
# claims; leaving them in inflated the 20-paper ledger by ~700 rows and made
# numeric table cells look like experimental conflicts.
_TABLE_METRIC = re.compile(
    r"\b(psnr|ssim|lpips|fid|niqe|rmse|mae|flops?|params?)\b", re.IGNORECASE
)
_TABLE_COLUMN = re.compile(r"\bColumn \d+\b")
_TABLE_NUMBER = re.compile(r"\d+(?:\.\d+)?")
# An ablation table flattened into one line: "D | Deform ✓ | Deg-Cond ✓ | Seam ✓
# | TTD × | PSNR 28.25 | Grid Score 38.7." It has one metric and two numbers, so
# the metric/number rule below let it through, and it then paired with other rows
# as a prose claim with a PSNR value and no benchmark. A checkmark (✓/✗) is what
# separates this shape from prose: "5×5 and 7×7 | ..." also has two marks and a
# pipe, so a cross alone is not enough to call something a table row.
_TABLE_CHECK = re.compile(r"[✓✗]")
_TABLE_MARK = re.compile(r"[✓✗×]")


def _looks_like_table_row(text: str) -> bool:
    """A flattened table row, not a sentence.

    Requires repeated generated column labels, at least two pipes beside two
    metric names, or a check/cross matrix (a checkmark plus two marks and a
    pipe). A prose sentence with one pipe and one metric survives.
    """
    pipes = text.count("|")
    columns = len(_TABLE_COLUMN.findall(text))
    metrics = len(_TABLE_METRIC.findall(text))
    numbers = len(_TABLE_NUMBER.findall(text))
    marks = len(_TABLE_MARK.findall(text))
    checks = len(_TABLE_CHECK.findall(text))
    return (
        columns >= 2
        or (pipes >= 2 and metrics >= 2)
        or (pipes >= 3 and metrics >= 1 and numbers >= 3)
        or (pipes >= 1 and checks >= 1 and marks >= 2)
        or (pipes >= 2 and marks >= 2)
    )


# Plain-text PDF extraction can flatten either orientation into one sentence.
# Require a Method header plus repeated decimal pairs, or two metric-led
# numeric vectors. A prose enumeration with PSNR/SSIM alone is not a grid.
_GRID_ROW_HEADER = re.compile(r"^methods?\s+PSNR(?:-Y)?\s+SSIM\b", re.I)
_GRID_METHOD_HEADER = re.compile(r"^methods?\s+(?=\S)", re.I)
_GRID_DECIMAL = r"(?:\d+\.\d+|\.\d+)"
_GRID_PAIR = re.compile(rf"(?<![\w.]){_GRID_DECIMAL}\s+{_GRID_DECIMAL}(?![\w.])")
_GRID_VECTOR = re.compile(
    rf"\b(PSNR(?:-Y)?|SSIM)\s+{_GRID_DECIMAL}(?:\s+{_GRID_DECIMAL}){{2,}}(?=\s|[.!?,]|$)",
    re.I,
)


_COST_HEADER = re.compile(
    r"^(?:methods?|models?)\s+"
    r"(?=(?:(?:adaptation|inference|training)\s+(?:time|latency)\s+"
    r"|(?:GPU\s+)?memory\s+|(?:time|latency|throughput|FLOPs?|params?)\s+){2,}"
    r"(?:PSNR(?:-Y)?|SSIM|LPIPS)\b)",
    re.I,
)


def looks_like_cost_table_dump(text: str) -> bool:
    """A header-led cost table with one quality metric and several cells."""
    compact = " ".join(text.split())
    return bool(_COST_HEADER.match(compact)) and len(_TABLE_NUMBER.findall(compact)) >= 5


def looks_like_table_dump(text: str) -> bool:
    """A PDF table flattened into a TEXT chunk.

    PyMuPDF returns a PDF table as text, not a `TableBlock`; without this guard
    the whole matrix becomes one "claim" (15 such claims in the 8-source run),
    and a header such as ``PSNR ... σ=25`` is read as a measurement. The text
    stays in evidence, but it must not enter the prose claim or quantitative
    ledgers. A real table row parser is the long-term fix; this is the safe
    boundary until then.
    """
    stripped = text.strip()
    if looks_like_cost_table_dump(stripped):
        return True
    metrics = len(_TABLE_METRIC.findall(stripped))
    numbers = len(_TABLE_NUMBER.findall(stripped))
    if metrics < 2 or numbers < 6:
        return False
    if _GRID_ROW_HEADER.match(stripped) and len(_GRID_PAIR.findall(stripped)) >= 3:
        return True
    if _GRID_METHOD_HEADER.match(stripped):
        vectors = {(m.group(1).upper(), len(m.group(0).split()) - 1)
                   for m in _GRID_VECTOR.finditer(stripped)}
        if any(("SSIM", width) in vectors for metric, width in vectors if metric.startswith("PSNR")):
            return True
    if re.match(r"^(?:table|tab\.?)\s*\d", stripped, re.IGNORECASE):
        return True
    psnr = len(re.findall(r"\bPSNR\b", stripped, re.IGNORECASE))
    ssim = len(re.findall(r"\bSSIM\b", stripped, re.IGNORECASE))
    if psnr >= 3 and ssim >= 3 and numbers >= 8:
        return True
    sentences = len(re.findall(r"[.!?]\s", stripped))
    return (
        metrics >= 3
        and numbers >= 8
        and sentences <= 2
        and (len(stripped) > 500 or stripped.count("\n") >= 2)
    )

_CITATION = re.compile(r"\[(\d{1,3})\]")
_CORRECTION = re.compile(
    r"\b(incorrect|not correct|erroneous|erratum|misprint|typo|should be|should read)\b",
    re.IGNORECASE,
)


def _disputed_citation(
    text: str, evidence: list[Evidence], chunk_texts: dict[str, str]
) -> bool:
    """A citation in the claim is retracted by a correction in the same chunk.

    aioir_004:03 cites DeepUPE5's 0.69 dB; the next sentence says the numbers
    reported in [100] are incorrect. Keeping the number as a clean finding is
    exactly the kind of "quote exists, conclusion is wrong" failure the
    citation-support review is meant to catch. The flag is advisory: the claim
    is not deleted and its text is not rewritten.
    """
    cited = set(_CITATION.findall(text))
    if not cited:
        return False
    for item in evidence:
        chunk = chunk_texts.get(item.chunk_id or "")
        if not chunk:
            continue
        start = chunk.find(item.text)
        tail = chunk[start + len(item.text) :] if start >= 0 else chunk
        for sentence in re.split(r"(?<=[.!?])\s+", tail[:800]):
            if _CORRECTION.search(sentence) and any(f"[{number}]" in sentence for number in cited):
                return True
    return False


class ClaimBuilder(Protocol):
    def build(
        self,
        evidence: list[Evidence],
        quantitative: list[QuantitativeEvidence] | None = None,
        chunks: list[DocumentChunk] | None = None,
    ) -> tuple[list[Claim], list[ClaimEvidenceRelation]]: ...


class HeuristicClaimBuilder:
    """Identity -> group -> one SUPPORTS relation per supporting evidence."""

    def build(
        self,
        evidence: list[Evidence],
        quantitative: list[QuantitativeEvidence] | None = None,
        chunks: list[DocumentChunk] | None = None,
    ) -> tuple[list[Claim], list[ClaimEvidenceRelation]]:
        quantitative = quantitative or []
        scopes: dict[str, BlockScope] = build_section_scopes(chunks or [])
        chunk_texts = {chunk.id: chunk.text for chunk in (chunks or [])}
        quant_by_evidence: dict[str, list[QuantitativeEvidence]] = defaultdict(list)
        for row in quantitative:
            quant_by_evidence[row.evidence_id].append(row)

        groups: list[dict] = []
        for item in evidence:
            # A table row is a tuple of cells rendered as one line, not a
            # sentence. `_CLAIM_MARKERS` matches `PSNR`/`SSIM`/`%` inside it, so
            # the row became a "claim" such as "Learnable | λ — | PSNR 32.80
            # dB" (265 findings in the five-task P8 run). Table facts already
            # live in `QuantitativeEvidence` and the memo's Table Answer; claims
            # must stay prose.
            if item.evidence_type == EvidenceType.TABLE:
                continue
            text = item.text.strip()
            if _looks_like_table_row(text) or looks_like_table_dump(text):
                continue
            if not (_CLAIM_MARKERS.search(text) or _SPECULATION_MARKERS.search(text)):
                continue
            identity = extract_identity(
                text,
                source_version_id=item.source_version_id,
                scope=scopes.get(item.chunk_id or ""),
                quantitative=quant_by_evidence.get(item.id, []),
                from_table=item.evidence_type == EvidenceType.TABLE,
                local_datasets=datasets_for_offset(
                    chunk_texts.get(item.chunk_id or "", ""), item.char_start
                ),
            )
            for group in groups:
                if may_merge(group["identity"], identity):
                    group["evidence"].append(item)
                    break
            else:
                groups.append({"identity": identity, "evidence": [item], "text": text})

        claims: list[Claim] = []
        relations: list[ClaimEvidenceRelation] = []
        for group in groups:
            identity: ClaimIdentity = group["identity"]
            supporting: list[Evidence] = group["evidence"]
            status, confidence, flags = classify_claim(
                group["text"], identity, supporting, quant_by_evidence
            )
            if _disputed_citation(group["text"], supporting, chunk_texts):
                flags = [*flags, "cited_value_disputed_by_source"]
                confidence = ConfidenceLabel.LOW
            if identity.subject_inferred:
                # Provenance of the subject slot; kept beside the other quality
                # flags so a reader can weigh a claim that speaks for the paper.
                flags = [*flags, "subject_inferred"]
            for kind, tier in sorted(identity.condition_tiers.items()):
                # Provenance per kind, persisted beside the quality flags: the
                # cascade needs to know which kinds a claim actually stated, and a
                # single tier for the whole tuple cannot say that (design §8.2).
                flags = [*flags, f"condition_tier={kind}:{tier}"]
            claim = Claim(
                text=group["text"],
                claim_type=(
                    ClaimType.COMPARATIVE
                    if _COMPARATIVE.search(group["text"])
                    else ClaimType.FACTUAL
                ),
                scope=identity.label() or None,
                conditions=list(identity.conditions) + flags,
                status=status,
                confidence_label=confidence,
                identity_key=identity.key(),
            )
            claims.append(claim)
            if status is ClaimStatus.UNSUPPORTED:
                continue  # speculation: nothing in the evidence supports it
            rationale = (
                f"merged by identity key: {identity.key()}"
                if len(supporting) > 1
                else "claim text derived from this evidence sentence"
            )
            for item in supporting:
                relations.append(
                    ClaimEvidenceRelation(
                        claim_id=claim.id,
                        evidence_id=item.id,
                        relation=EvidenceRelation.SUPPORTS,
                        rationale=rationale,
                    )
                )
        return claims, relations
