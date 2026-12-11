"""ClaimLedger / ResearchReport separation for P2.

The existing `render_memo` is a full claim ledger: every supported claim,
every evidence row, and contradiction metadata.  It is useful for auditing, but
it is not a human-readable research report and its claim count cannot be
compared with a short baseline report.

This module adds a second, explicitly separate layer:

* `build_claim_ledger(graph)` -> machine-readable, all claims, no selection;
* `select_report_claims(graph)` -> a small set of eligible, supported claims;
* `render_research_report(graph)` -> short narrative, never the full ledger.

It deliberately does not change `render_memo`, so existing memo bytes and
round3 comparisons stay intact.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from research_os.domain.enums import ClaimStatus
from research_os.domain.models import Claim, Evidence
from research_os.reporting.memo import RunGraph
from research_os.research.claim_builder import looks_like_cost_table_dump


class ClaimKind(StrEnum):
    FINDING = "finding"
    QUANTITATIVE = "quantitative"
    METHOD = "method"
    TABLE_FRAGMENT = "table_fragment"
    FIGURE_CAPTION = "figure_caption"
    EQUATION = "equation"
    FRONT_MATTER = "front_matter"
    META = "meta"
    REFERENCE = "reference"
    TRUNCATED = "truncated"


REPORT_ELIGIBLE_KINDS = frozenset(
    {ClaimKind.FINDING, ClaimKind.QUANTITATIVE, ClaimKind.METHOD}
)


@dataclass(frozen=True)
class ReportClaim:
    """One rendered report statement, either selected evidence or synthesized.

    `evidence_ids` are the citations the renderer prints; `claim_ids` are the
    ledger claims the statement was derived from.  Keeping both makes a
    synthesized sentence traceable without pretending it is a verbatim claim.
    """

    text: str
    evidence_ids: tuple[str, ...] = ()
    claim_ids: tuple[str, ...] = ()
    mode: str = "extractive"
    conditions: tuple[str, ...] = ()
    context: str | None = None

_TABLE_HINT = re.compile(
    r"(?i)(?:"
    r"\bRows\s*=| \bCols\s*=|"
    r"\bMethod\s+Source\b|"
    r"\bType\s+Method\s+Venue\b|"
    r"\bMethod\s+Venue\b|"
    r"^Table\s+(?:[IVX]+|\d+)\s*[.:]|"
    r"\bPSNR\s*\([^)]{0,8}\)|"
    r"\bPSNR\s*(?:[/&]\s*)?(?:SSIM|LPIPS)|"
    r"\bSample\s+\d+\s+Reference|"
    r"\bReference\s+Sample\s+\d+"
    r")"
)
_FIGURE_HINT = re.compile(
    r"(?i)(?:\b(?:Fig\.|Figure)\s*\d*|"
    r"^\d+\s*:\s*(?:PSNR|SSIM|comparison|visual|qualitative|quantitative))"
)
_LOWERCASE_START = re.compile(r"^[a-z]")
_TRUNCATED_START = re.compile(
    r"(?i)^(?:(?:I|II|III|IV|V|VI|VII|VIII|IX|X)(?:,|\s+)|"
    r"\(|,|;|:|And\s|But\s|While\s|Although\s|Whereas\s|However\s|Thus\s|Therefore\s)"
)
_TRUNCATED_END = re.compile(r"(?i)(?:vs\.|Fig\.|Tab\.|Table\s+\d+\.|\.\.\.)\s*$")
# PDF text extraction glues the running head, page number and section heading to
# the first sentence: "Real-time UDC ... Smartphones 7 Loss function The model...".
# It is a location artifact, not a statement.
_RUNNING_HEADER = re.compile(
    r"(?i)^.{15,100}?\s+\d{1,3}\s+(?:Method|Loss|Experiments?|Results?|Discussion|"
    r"Conclusions?|Introduction|Related|Implementation|Ablation|Evaluation|Datasets?)\b"
)
# Publisher folios can be glued to a hyphenated benchmark at a page break.
# Fail closed on a metric-bearing fragment; never invent the missing suffix.
_BROKEN_FOLIO_END = re.compile(
    r"(?i)\b(?:dB|PSNR|SSIM)\b.*\b[A-Za-z][A-Za-z0-9]{2,}-\s+[1-9]\d{4,5}\.?$"
)
_PAGE_HEADER = re.compile(r"^(.{15,180}?)\s+(\d{1,3})\s+(.*)$")
_AUTHOR_BLOCK = re.compile(
    r"(?i)\b(?:University|Institute|Research|Google|UAE)\b.*\bAbstract\b"
)


def _looks_like_page_header(text: str) -> bool:
    """A repeated paper title followed by a page number, e.g. '... 17 47.'.

    The PDF text layer glues the running title to every page's first line. The
    remainder is either empty or a reference/table fragment; a real sentence
    such as '3 Our main contributions ...' does not match the short-remainder
    branch and stays eligible.
    """
    match = _PAGE_HEADER.match(text)
    if not match:
        return False
    prefix, _page, rest = match.groups()
    if any(char.isdigit() for char in prefix):
        return False
    words = [word for word in prefix.split() if word[:1].isalpha()]
    if len(words) < 4:
        return False
    title_case = sum(1 for word in words if word[:1].isupper()) / len(words)
    if title_case < 0.6:
        return False
    rest = rest.strip()
    if not rest:
        return True
    if re.match(r"(?i)^(?:references?|table|fig(?:ure)?)\b", rest):
        return True
    return len(rest.split()) <= 3 and bool(
        re.fullmatch(r"(?:\d+\.?|references?\s*\d*\.?)", rest, flags=re.IGNORECASE)
    )
_NUMERIC_TOKEN = re.compile(r"\b\d+(?:\.\d+)?\b")
_METHOD_HINT = re.compile(r"(?i)\b(?:we propose|we introduce|our method|our approach|architecture|framework)\b")
_RESULT_VERB = re.compile(
    r"(?i)\b(?:achiev|improv|outperform|gain|reduc|increas|reach|report|demonstrat|show|enabl)"
)
_RESULT_SECTION = re.compile(
    r"(?i)(comparison|ablation|experiment|result|discussion|evaluation|performance|benchmark)"
)
_SUMMARY_SECTION = re.compile(r"(?i)(abstract|conclusion)")
_LOW_SECTION = re.compile(r"(?i)(introduction|related|background|limitation|reference|index terms)")
# Front matter (journal header, DOI line) is prose-shaped and numeric, so it used
# to enter the report as a "quantitative" claim. It states nothing about the paper.
_FRONT_MATTER = re.compile(
    r"(?i)(?:^(?:key\s*words|index\s+terms)\s*[:—–-]|^\d+\s*,\s*(?:no\.|vol\.)|"
    r"\b(?:vol\.|no\.)\s*\d+\s*,|"
    r"\b(?:issn|doi)\b\s*[:.]|"
    r"\barxiv:\s*\d|"
    r"©|all rights reserved)"
)
# A displayed equation is prose in the DOM but not a report statement. It carried
# enough digits to be read as "quantitative" and sorted ahead of every result in
# the FReSH-IR memo (a diffusion posterior, eqs. 14-15). Greek letters, equation
# numbering and subscripted variables are what tell the two apart; a bare
# "PSNR = 31.11 dB" stays quantitative.
_MATH_SYMBOL = re.compile(r"[µσθϵλαβγπΔ∇∑∫√≤≥≈ˆ]")
_EQUATION_NUMBER = re.compile(r"\(\d{1,2}\)\s*(?:,|and\b|where\b|$)")
_SUBSCRIPT_VARIABLE = re.compile(r"\b[A-Za-z][A-Za-z]?[−-]\d\b")
# A table flattened into one "sentence" still carries its header separators and
# result-table glyphs. The FReSH live run promoted a 575-char runtime table into
# a finding because every number made it look quantitative.
_TABLE_DUMP = re.compile(
    r"(?i)(?:\b(?:runtime|method|flops?|params?|psnr|ssim)\b[^\n]{0,40}[↑↓✗✓]|"
    r"[↑↓✗✓][^\n]{0,30}\b(?:psnr|ssim|flops?|params?|phone)\b)"
)
# A claim that announces where something will be shown, or that a metric is
# "reported for" a dataset, is paper scaffolding, not a result. It reads like a
# finding because it is a full sentence.
_META_CLAIM = re.compile(
    r"(?i)(?:"
    r"^as we (?:will )?(?:show|prove|describe|present)\b|"
    r"^in (?:the )?(?:next|following) section\b|"
    r"\b(?:results?|numbers?|metrics?) (?:are|were) (?:reported|summarized|shown) (?:for|in)\b|"
    r"\bwe (?:will )?(?:show|prove) (?:in|that)\b|"
    r"^we (?:also )?(?:show|present|provide) (?:the )?(?:performance|results|comparison|benchmark)\b"
    r")"
)
# Reference-list rows are prose-shaped and cite venues; they are not findings.
_REFERENCE = re.compile(
    r"(?i)(?:"
    r"\bIn:\s*(?:Proceedings|Proc\.|IEEE|ACM|Springer|Advances)\b|"
    r"^[A-Z][A-Za-z\-]+,\s+[A-Z]\.\s*[A-Z]?\.?|"
    r"\bet al\.,?\s+(?:19|20)\d{2}\b"
    r")"
)
# Framing sentences and training hyperparameters are true statements, but they
# rarely answer a research question. They stay in the ledger; the selector only
# stops them from crowding out results when the question did not ask for them.
_GENERIC_BACKGROUND = re.compile(
    r"(?i)^(?:(?:however|but|yet),?\s+)?(?:in recent years|deep\s+learn-?\s*ing methods|"
    r"learning-based methods|these methods|most proposed solutions|"
    r"many (?:existing|previous)|image restoration has|with the rapid development)"
)
_HYPERPARAMETER = re.compile(
    r"(?i)\b(?:learning rate|batch size|epochs?|optimizer|weight decay|"
    r"momentum|warm-?up|training schedule|training set|data augmentation)\b"
)
_METHOD_INTENT = re.compile(
    r"(?i)(?:(?:what|which)\s+(?:method|approach|architecture|model)\b|"
    r"how (?:does|do) .{0,60}\b(?:work|operate|designed)\b|"
    r"what (?:does|do) .{0,40}\bpropose\b)"
)
_PROPOSAL = re.compile(
    r"(?i)^(?:(?:in this (?:paper|work),?\s+)?we (?:propose|introduce|present|design|develop)|"
    r"our (?:method|approach|model|network|framework) (?:is|consists|uses|employs|adopts))"
)
_QUESTION_STOPWORDS = frozenset(
    "a an the this that these those it its they them their we our you your "
    "is are was were be been being do does did can could would should may might "
    "will shall has have had not no but if then there here about into over under "
    "between among as also more most less least much many such same other others "
    "of on in for and or to with by at from than vs versus what which how why "
    "when where who whom whose using used use based paper papers method methods "
    "approach approaches propose proposed proposes report reports reported show "
    "shows shown result results".split()
)
_METRIC_SYNONYMS = {
    "runtime": ("runtime", "faster", "fast", "speed", "latency", "time", "second", "seconds", "ms", "real-time"),
    "lightweight": (
        "lightweight", "compact", "smaller", "size", "parameter", "parameters",
        "params", "flops", "efficient", "efficiency",
    ),
    "accuracy": ("psnr", "ssim", "accuracy", "quality", "performance"),
}
_METRIC_TERMS = frozenset(
    term for group in _METRIC_SYNONYMS.values() for term in group
)


def _looks_like_equation(text: str) -> bool:
    if not re.search(r"[=≈]", text):
        return False
    if _MATH_SYMBOL.search(text) or _EQUATION_NUMBER.search(text):
        return True
    return bool(_SUBSCRIPT_VARIABLE.search(text))


def _compact(text: str) -> str:
    return " ".join((text or "").split())


def _missing_critical_facts(task, selected: list[ReportClaim]) -> list[str]:
    """Phrase-level coverage gaps; source identity is left to report metrics."""
    facts = getattr(task, "critical_facts", None) or []
    selected_text = " ".join(_compact(claim.text).lower() for claim in selected)
    missing: list[str] = []
    for fact in facts:
        phrases = [str(phrase).lower() for phrase in getattr(fact, "must_match", [])]
        if not phrases or not all(phrase in selected_text for phrase in phrases):
            missing.append(getattr(fact, "statement", None) or getattr(fact, "id", "critical fact"))
    return missing


def _numeric_density(text: str) -> int:
    words = _compact(text).split()
    if not words:
        return 0
    return sum(1 for token in words if _NUMERIC_TOKEN.fullmatch(token.strip("(),;:")))


def is_quarantined_extraction(text: str) -> bool:
    """Keep known broken PDF fragments in the audit ledger, not the briefing."""
    compact = _compact(text)
    return (
        looks_like_cost_table_dump(compact)
        or bool(_BROKEN_FOLIO_END.search(compact))
    )


def classify_claim(text: str) -> ClaimKind:
    """Heuristic claim kind, deliberately conservative for table/figure text.

    The heuristic is not a semantic classifier; it is a guardrail so a table
    dump cannot silently enter a report-level denominator.  A claim that cannot
    be classified is treated as a finding, not excluded.
    """
    compact = _compact(text)
    if not compact:
        return ClaimKind.TRUNCATED

    if _FRONT_MATTER.search(compact):
        return ClaimKind.FRONT_MATTER

    if _looks_like_page_header(compact) or _AUTHOR_BLOCK.search(compact):
        return ClaimKind.FRONT_MATTER

    if _REFERENCE.search(compact):
        return ClaimKind.REFERENCE

    # A sentence that starts mid-thought is a fragment even when it contains
    # "Fig." later; classify this before the figure pattern so the reason is
    # "truncated", not "figure".
    if _TRUNCATED_START.search(compact) or _LOWERCASE_START.search(compact) or _TRUNCATED_END.search(compact):
        return ClaimKind.TRUNCATED

    if _RUNNING_HEADER.search(compact) or _BROKEN_FOLIO_END.search(compact):
        return ClaimKind.TRUNCATED

    if _FIGURE_HINT.search(compact):
        return ClaimKind.FIGURE_CAPTION

    if _TABLE_HINT.search(compact):
        return ClaimKind.TABLE_FRAGMENT

    if _TABLE_DUMP.search(compact) or looks_like_cost_table_dump(compact):
        return ClaimKind.TABLE_FRAGMENT

    if _looks_like_equation(compact):
        return ClaimKind.EQUATION

    # A long block with result-table density is a flattened table even when the
    # header words were lost: prose with a dozen numbers spans several sentences.
    if len(compact) > 240 and len(_NUMERIC_TOKEN.findall(compact)) >= 12:
        return ClaimKind.TABLE_FRAGMENT

    if _META_CLAIM.search(compact):
        return ClaimKind.META

    # Dense numeric rows without table labels are still table-like.  Five
    # numeric tokens in a short span is already a row, not a sentence.
    numbers = _numeric_density(compact)
    if numbers >= 5 and len(compact.split()) <= 30:
        return ClaimKind.TABLE_FRAGMENT

    if numbers >= 2:
        return ClaimKind.QUANTITATIVE
    if _METHOD_HINT.search(compact):
        return ClaimKind.METHOD
    return ClaimKind.FINDING


def is_report_eligible(claim: Claim) -> bool:
    if claim.status != ClaimStatus.SUPPORTED:
        return False
    kind = classify_claim(claim.text)
    if kind not in REPORT_ELIGIBLE_KINDS:
        return False
    # A single-word or two-word "claim" is too underspecified to be a report
    # statement, even if its kind looks like a finding.
    return len(_compact(claim.text).split()) >= 5


def _evidence_ids(graph: RunGraph, claim_id: str) -> list[str]:
    """Evidence ids ordered by how well each sentence matches the claim text.

    A merged claim can carry several support rows with different wording. The
    renderer prints the first id, and the ledger calls it the primary evidence;
    sorting by id alone could cite a sentence about the same topic that does not
    contain the claim (observed on aioir_002:07). Exact text wins, then token
    overlap, then id for determinism.
    """
    claim = next((item for item in graph.claims if item.id == claim_id), None)
    evidence = graph.supports.get(claim_id, [])
    if claim is None:
        return sorted(item.id for item in evidence)
    claim_text = " ".join(claim.text.lower().split())
    claim_words = set(re.findall(r"[a-z0-9]+", claim_text))

    def rank(item: Evidence) -> tuple[int, int, str]:
        text = " ".join(item.text.lower().split())
        if text == claim_text:
            return (0, 0, item.id)
        overlap = len(claim_words & set(re.findall(r"[a-z0-9]+", text)))
        return (1, -overlap, item.id)

    return [item.id for item in sorted(evidence, key=rank)]


def _verbatim(graph: RunGraph, claim: Claim) -> bool:
    claim_text = claim.text.strip()
    return any(ev.text.strip() == claim_text for ev in graph.supports.get(claim.id, []))


def build_claim_ledger(graph: RunGraph) -> dict:
    """All claims, machine-readable.  No report selection happens here."""
    rows = []
    for claim in graph.claims:
        evidence_ids = _evidence_ids(graph, claim.id)
        rows.append(
            {
                "claim_id": claim.id,
                "claim_text": claim.text,
                "claim_kind": classify_claim(claim.text).value,
                "support_status": claim.status.value,
                "evidence_ids": evidence_ids,
                "primary_evidence_id": evidence_ids[0] if evidence_ids else None,
                "verbatim_evidence": _verbatim(graph, claim),
                "scope": claim.scope,
                "conditions": list(claim.conditions),
            }
        )
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["claim_kind"]] = counts.get(row["claim_kind"], 0) + 1
    return {
        "ledger_id": f"ledger_{graph.run_id}",
        "run_id": graph.run_id,
        "claim_count": len(rows),
        "claim_kind_counts": counts,
        "claims": rows,
    }


def _question_terms(question: str) -> set[str]:
    """Content words the question actually asks about, plus metric synonyms.

    Section labels are missing for PDF sources, so the twelve-slot memo cannot
    rank by "results section" alone; it ranked a learning-rate sentence above
    "our compact model is x5 faster". Matching the question is the signal that
    survives both HTML and PDF.
    """
    lower = (question or "").lower()
    terms = {
        token
        for token in re.findall(r"[a-z][a-z0-9\-]{2,}", lower)
        if token not in _QUESTION_STOPWORDS
    }
    for key, synonyms in _METRIC_SYNONYMS.items():
        if key in lower or any(synonym in lower for synonym in synonyms):
            terms.update(synonyms)
    return terms


def _term_present(term: str, text: str) -> bool:
    return re.search(rf"\b{re.escape(term)}", text) is not None


def _question_scores(graph: RunGraph) -> dict[str, int]:
    """A small relevance score, with question-wide terms discounted.

    "image restoration" appears in most claims of an image-restoration paper and
    carries no selection signal; "runtime" or "faster" does. A term present in
    more than half the eligible claims is therefore ignored.
    """
    terms = _question_terms(graph.question_text)
    eligible = [claim for claim in graph.claims if is_report_eligible(claim)]
    if not eligible:
        return {}
    total = len(eligible)
    document_frequency = {
        term: sum(1 for claim in eligible if _term_present(term, claim.text.lower()))
        for term in terms
    }
    cutoff = max(2, int(total * 0.5))
    informative = {
        term
        for term, frequency in document_frequency.items()
        if 0 < frequency <= cutoff
    }
    scores: dict[str, int] = {}
    method_intent = bool(_METHOD_INTENT.search(graph.question_text or ""))
    for claim in eligible:
        text = claim.text.lower()
        score = sum(
            2 if term in _METRIC_TERMS else 1
            for term in informative
            if _term_present(term, text)
        )
        if method_intent and classify_claim(claim.text) == ClaimKind.METHOD:
            score += 4
            if _PROPOSAL.search(text):
                score += 3
        if _GENERIC_BACKGROUND.search(text):
            score -= 8
        if _HYPERPARAMETER.search(text):
            score -= 2
        scores[claim.id] = max(score, -2)
    return scores


def _section_rank(graph: RunGraph, claim: Claim) -> int:
    """Where the supporting sentence sits: results before summary before framing.

    Section labels arrive as "IV-C Comparisons with Task-specific Setting" or
    "Abstract"; they are messy but good enough to keep related-work sentences out
    of a twelve-slot report. Unknown sections sit in the middle.
    """
    section = next((ev.section for ev in graph.supports.get(claim.id, []) if ev.section), "")
    if _RESULT_SECTION.search(section):
        return 0
    if _SUMMARY_SECTION.search(section):
        return 1
    if _LOW_SECTION.search(section):
        return 3
    return 2


def _priority(
    graph: RunGraph,
    claim: Claim,
    *,
    question_scores: dict[str, int] | None = None,
) -> tuple[int, int, int, int, str]:
    kind = classify_claim(claim.text)
    order = {
        ClaimKind.FINDING: 0,
        ClaimKind.QUANTITATIVE: 1,
        ClaimKind.METHOD: 2,
    }
    relevance = (question_scores or {}).get(claim.id, 0)
    return (
        -relevance,
        _section_rank(graph, claim),
        0 if _RESULT_VERB.search(claim.text) else 1,
        order.get(kind, 3),
        claim.id,
    )


def _fact_matching_claims(
    graph: RunGraph,
    task,
    *,
    question_scores: dict[str, int] | None = None,
) -> list[Claim]:
    """One eligible claim per critical fact, in task order.

    The report should not miss a declared critical fact merely because a
    higher-priority unrelated finding sorts first.  This is selection, not
    evidence judgment: the claim still has to be SUPPORTED and report-eligible.
    """
    selected: list[Claim] = []
    for fact in task.critical_facts:
        phrases = [" ".join(str(phrase).lower().split()) for phrase in fact.must_match]
        candidates = [
            claim
            for claim in graph.claims
            if is_report_eligible(claim)
            and all(phrase in " ".join(claim.text.lower().split()) for phrase in phrases)
        ]
        if candidates:
            candidates.sort(
                key=lambda claim: _priority(
                    graph, claim, question_scores=question_scores
                )
            )
            selected.append(candidates[0])
    return selected


def select_report_claims(graph: RunGraph, *, max_claims: int = 12, task=None) -> list[Claim]:
    """Pick a small, deterministic set of eligible claims for the report.

    When a task is supplied, claims covering its critical facts are selected
    first; the remaining slots are filled by section, then result verb, then
    claim kind and id. A results-section sentence outranks a related-work one.
    """
    eligible = [claim for claim in graph.claims if is_report_eligible(claim)]
    scores = _question_scores(graph)
    eligible.sort(key=lambda claim: _priority(graph, claim, question_scores=scores))
    if task is None or not getattr(task, "critical_facts", None):
        return eligible[:max_claims]

    fact_claims = _fact_matching_claims(graph, task, question_scores=scores)
    selected: list[Claim] = []
    seen: set[str] = set()
    for claim in fact_claims + eligible:
        if claim.id in seen:
            continue
        selected.append(claim)
        seen.add(claim.id)
        if len(selected) >= max_claims:
            break
    return selected


def _source_title(graph: RunGraph, evidence_id: str) -> str:
    evidence = next((item for item in graph.evidence if item.id == evidence_id), None)
    if evidence is None:
        return "unknown source"
    source = next((item for item in graph.sources if item.id == evidence.source_version_id), None)
    return source.title if source is not None else evidence.source_version_id


# A finding printed outside its paragraph can start with a pronoun whose
# referent is gone ("However, this comes at the cost..."). We do not rewrite or
# drop the claim; the report prints the preceding sentence as context.
_ANAPHORA_START = re.compile(
    r"^(?:however,\s*)?(?:this|it|these|those|such)\s+"
    r"(?!(?:paper|work|study|method|approach|model|framework|network|system)\b)",
    re.IGNORECASE,
)


def _antecedent_context(graph: RunGraph, claim: Claim, evidence_id: str | None) -> str | None:
    if evidence_id is None or not _ANAPHORA_START.match(claim.text.strip()):
        return None
    excerpt = graph.evidence_excerpts.get(evidence_id, "")
    if not excerpt:
        return None
    pos = excerpt.find(claim.text.strip())
    prefix = excerpt[:pos] if pos > 0 else ""
    prefix = prefix.strip().lstrip(".").strip()
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", prefix)
        if sentence.strip()
    ]
    if not sentences:
        return None
    context = " ".join(sentences[-2:])
    return context[:320].strip() or None


def render_research_report(graph: RunGraph, *, max_claims: int = 12, task=None) -> str:
    """Short human-readable report; the full ledger is intentionally absent."""
    selected = select_report_claims(graph, max_claims=max_claims, task=task)
    report_claims = []
    for claim in selected:
        evidence_ids = tuple(_evidence_ids(graph, claim.id))
        report_claims.append(
            ReportClaim(
                text=claim.text,
                claim_ids=(claim.id,),
                evidence_ids=evidence_ids,
                mode="extractive",
                conditions=tuple(claim.conditions),
                context=_antecedent_context(
                    graph, claim, evidence_ids[0] if evidence_ids else None
                ),
            )
        )
    ledger_count = build_claim_ledger(graph)["claim_count"]
    return render_report_claims(
        graph, report_claims, task=task, ledger_count=ledger_count, max_claims=max_claims
    )


def render_report_claims(
    graph: RunGraph,
    report_claims: list[ReportClaim],
    *,
    task=None,
    ledger_count: int | None = None,
    max_claims: int = 12,
) -> str:
    """Render a short report from already-selected or synthesized claims."""
    if ledger_count is None:
        ledger_count = build_claim_ledger(graph)["claim_count"]
    excluded = ledger_count - len(report_claims)
    lines = [
        "# Research Report",
        "",
        "## Question",
        "",
        graph.question_text,
        "",
        "## Summary",
        "",
        (
            f"This report states {len(report_claims)} eligible claim(s) selected from a "
            f"claim ledger of {ledger_count} claim(s); {excluded} non-report "
            "claim(s) remain in the ledger and are not treated as report statements."
        ),
        "",
    ]
    if not report_claims:
        lines.extend(
            [
                "No eligible report claim was found. The ledger still contains the raw "
                "claims, but this report does not promote table/figure/truncated text.",
                "",
            ]
        )
    else:
        lines.extend(["## Findings", ""])
        for index, claim in enumerate(report_claims[:max_claims], start=1):
            cite = ""
            if claim.evidence_ids:
                cite = (
                    f" _(evidence {claim.evidence_ids[0]}; "
                    f"source {_source_title(graph, claim.evidence_ids[0])})_"
                )
            warning = ""
            if "cited_value_disputed_by_source" in claim.conditions:
                warning = " _(source note disputes the cited value)_"
            lines.append(f"{index}. {_compact(claim.text)}{cite}{warning}")
            if claim.context:
                lines.append(f"   _Context: {_compact(claim.context)}_")
            lines.append("")
    lines.extend(
        [
            "## Coverage Gaps",
            "",
            "- Table fragments, figure captions and truncated sentences stay in the ledger; they are not report claims.",
            "- This report is not a citation-support judgment; `report_citation_support` remains NOT_MEASURED until calibrated.",
            "",
        ]
    )
    if task is not None:
        missing = _missing_critical_facts(task, report_claims[:max_claims])
        if missing:
            shown = "; ".join(_compact(item)[:120] for item in missing)
            lines.insert(
                -2,
                f"- {len(missing)}/{len(task.critical_facts)} critical fact(s) are not covered by a selected report claim: {shown}",
            )
    return "\n".join(lines)
