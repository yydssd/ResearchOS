"""Question-grounded cross-source *review candidates*, independent of claim identity.

This is a lexical retrieval aid, not NLI. It neither creates assessments nor learns
conditions from document context. Table/figure text is left to the reviewed path.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import file_digest
from itertools import combinations, product
import math
from pathlib import Path
import re
import unicodedata

from research_os.domain.enums import EvidenceType
from research_os.domain.models import Evidence, SourceVersion
from research_os.reporting.memo import RunGraph


_STOP = frozenset("""
a an the and or of to is are be so not no has have had do does did could were was
should with for from by on at as in can that there when then which what who how
we you they their its our this these it using used based both only all most
their same different report reported reporting shows show found findings work
suggests suggested studies study results result paper papers prior compared
comparison data method methods may would also done et al each new effect effects
over further previous after during two one more less use case setting settings
conclusion authors model general whether rather since than such relative versus
provide provides analyze theory article working research achieve shown tendency
experimental performance potential
""".split())
_TOKEN = re.compile(r"[a-z][a-z0-9]{1,35}")
_META = re.compile(r"\b(?:opposite (?:effects?|directions?|signs?)|revers(?:al|ed|es) of (?:the )?(?:effect|result)|counterexamples?)\b")
_NULL = re.compile(
    r"\b(?:non[- ]zero|never|(?:no|not|fail(?:ed|s)? to|cannot|didn't|doesn't) "
    r"(?:\w+ ){0,3}(?:converg\w*|improv\w*|benefit\w*|support\b|loss\b|"
    r"effect\b|difference\b|evidence\b|indication\b|reduc\w*))"
)
_UP = re.compile(r"\b(?:converg(?:e|es|ed)|increas(?:e|es|ed)|rais(?:es|ed)|higher|more often|"
                 r"improv(?:e|es|ed)|outperform(?:s|ed)?|superior|faster|boost\w*)\b")
_DOWN = re.compile(r"\b(?:decreas(?:e|es|ed)|decrem\w*|lower|declin\w*|drop(?:s|ped)?|reduc(?:e|es|ed)|"
                   r"wors\w*|inferior|slower|deteriorat\w*)\b")
_REFS = re.compile(r"^\s*(?:references|bibliography|works cited|acknowledg|related work)\b", re.I)
_TABULAR = re.compile(r"\b(?:PSNR|SSIM|LPIPS)\b", re.I)
_SPECIAL = {
    "choice": "choos", "choices": "choos", "choose": "choos", "chosen": "choos", "choosing": "choos",
    "optimal": "optimiz", "optimization": "optimiz", "optimize": "optimiz", "optimizing": "optimiz",
    "convergence": "converg", "converges": "converg", "converge": "converg",
    "enrichment": "enrich", "enriched": "enrich", "enriching": "enrich",
}


def _normalized(text: str) -> str:
    x = unicodedata.normalize("NFKC", text).casefold()
    x = re.sub(r"(?<=\w)-\s{1,4}(?=\w)", "", x.replace("\u00ad", ""))
    return " ".join(x.split())


def _terms(text: str) -> frozenset[str]:
    found = set()
    for x in _TOKEN.findall(text):
        if x in _STOP:
            continue
        x = _SPECIAL.get(x, x)
        for suffix in ("ation", "ing", "ed", "es", "s"):
            if len(x) > len(suffix) + 3 and x.endswith(suffix):
                x = x[:-len(suffix)]
                break
        if x not in _STOP:
            found.add(x)
    return frozenset(found)


def _cue(text: str) -> tuple[str, frozenset[str]] | None:
    if _META.search(text):
        return "explicit_disagreement", frozenset()
    null = _NULL.search(text)
    markers = [(m, "up") for m in _UP.finditer(text)] + [(m, "down") for m in _DOWN.finditer(text)]
    if null:
        hit, polarity = null, "negation_or_failure"
    elif markers:
        hit, polarity = max(markers, key=lambda item: item[0].start())
    else:
        return None
    # Keep the comparison attached to the terms surrounding its actual cue.
    # Do not match an intervention's direction to an outcome's direction.
    clause_left = text[:hit.start()].rsplit(",", 1)[-1].rsplit(";", 1)[-1]
    clause_right = text[hit.end():].split(",", 1)[0].split(";", 1)[0]
    if re.search(r"\b(?:may|might|can|could|should|would) (?:\w+ ){0,2}$", clause_left):
        return None
    # Stop at a subsequent locative/prepositional qualifier. A leading
    # "in employment" after "decrease" remains part of the result phrase.
    right = clause_right.strip()
    parts = right.split()
    right = " ".join(parts[:1] + re.split(r"\b(?:in|on|at|under|relative|within|using)\b",
                                            " ".join(parts[1:]), maxsplit=1)[0].split())
    if hit.group() in {"higher","lower","superior","inferior","faster","slower"} and not re.search(
        r"\b(?:is|was|are|were|became|had|has|yields?|shows?)\b", clause_left
    ):
        return None
    # Predicates like "improved retention" bind to the object, whereas
    # "retention declined in the field" binds to the preceding subject.
    if re.match(r"\s*(?:in the|at|under|within|using|than)\b", clause_right) or (
        re.search(r"(?:ed|es|s)$", hit.group()) and re.match(r"\s*(?:in|on|for|with)\b", clause_right)
    ):
        right = ""
    outcome = _terms(" ".join(right.split()[:5]))
    return polarity, outcome or _terms(" ".join(clause_left.split()[-4:]))


_OWN_RESULT = re.compile(
    r"\b(?:we (?:can |also |here |first |then |did not |do not )?"
    r"(?:find|found|show(?:ed|n)?|demonstrat(?:e|ed)|observ(?:e|ed)|obtain(?:ed)?|"
    r"measur(?:e|ed)|estimat(?:e|ed)|reproduc(?:e|ed)|replicat(?:e|ed))\b|"
    r"(?:our|this|the present) (?:[\w-]+ ){0,2}(?:results?|findings?|analysis|experiments?|"
    r"replication|estimates?|measurements?|data) (?:\w+ ){0,2}"
    r"(?:show(?:ed|s)?|support(?:s|ed)?|indicat(?:e|es|ed)|suggest(?:s|ed)?|found|yield(?:s|ed)?)\b)"
)
_PRIOR = re.compile(
    r"\b(?:is known to|are known to|has been (?:shown|previously reported)|"
    r"have been (?:shown|previously reported)|"
    r"(?:previous|prior|earlier|original) (?:work|paper|study|research) by |"
    r"(?:previous|prior|earlier|original) (?:work|paper|study|studies|research|report) "
    r"(?:\([^)]{1,100}\) )?(?:found|reported|demonstrated|observed|showed|concluded)\b|"
    r"et al\.?\s*(?:\([^)]{1,100}\)|\[\d+\])?\s*"
    r"(?:found|reported|demonstrated|observed|showed|concluded|introduced)\b|"
    r"according to (?!our\b|this\b)|(?:in|from) their (?:report|comment|study)\b)"
)
_HYPOTHESIS = re.compile(
    r"\b(?:we (?:hypothesiz(?:e|ed)|expect(?:ed)?|predict(?:ed)?|"
    r"investigate whether|ask whether|seek to)|one natural avenue|"
    r"the next obvious step|future work|prospective remedy)\b"
)


def _ownership_signal(text: str) -> str:
    """Use explicit attribution cues, not source section or citation alone.

    These are hints, not confirmation of authorship or an independent measurement.
    Mixed quotations and hypotheses are set aside instead of counting a cited
    result as an independent second observation.
    """
    own = bool(_OWN_RESULT.search(text))
    prior = bool(_PRIOR.search(text))
    if own and prior:
        return "mixed_attribution"
    if prior:
        return "prior_work_or_background"
    if _HYPOTHESIS.search(text) or text.endswith("?"):
        return "hypothesis_or_question"
    return "author_result_signal" if own else "unresolved"


@dataclass(frozen=True)
class _Passage:
    evidence: Evidence
    source: SourceVersion
    normalized: str
    words: frozenset[str]
    context: frozenset[str]
    cue: str
    outcome: frozenset[str]
    ownership: str


def _location(e: Evidence) -> bool:
    return bool(e.page_label or e.section or e.page_index is not None)


def _fingerprints(source: SourceVersion) -> set[str]:
    ids = set()
    if source.doi:
        ids.add("doi:" + source.doi.casefold())
    if source.arxiv_id:
        ids.add("arxiv:" + re.sub(r"v\d+$", "", source.arxiv_id.casefold()))
    if source.local_path:
        path = Path(source.local_path).resolve()
        ids.add("path:" + str(path).casefold())
        if path.is_file():
            with path.open("rb") as stream:
                ids.add("file:" + file_digest(stream, "sha256").hexdigest())
    return ids


def find_evidence_candidates(graph: RunGraph, *, limit: int = 20) -> dict:
    """Rank oppositional-looking passages for review, without judging their scope."""
    if not 1 <= limit <= 100:
        raise ValueError("Candidate limit must be between 1 and 100.")
    question = _terms(_normalized(graph.question_text))
    sources = {s.id: s for s in graph.sources if s.verified}
    if len(sources) > 64:
        raise ValueError("Narrow the run to at most 64 verified documents.")
    by_source: dict[str, list[_Passage]] = defaultdict(list)
    df: Counter[str] = Counter()
    excluded_attribution: Counter[str] = Counter()
    seen: set[tuple[str, str]] = set()
    for e in sorted(graph.evidence, key=lambda e: (e.source_version_id, e.page_index or 0,
                                                    e.char_start or 0, e.id)):
        source = sources.get(e.source_version_id)
        if source is None or e.evidence_type != EvidenceType.TEXT or not _location(e) or e.table or e.figure:
            continue
        if _REFS.search(e.section or "") or len(e.text) > 550 or _TABULAR.search(e.text):
            continue
        text = _normalized(e.text)
        words = _terms(text)
        sign = _cue(text)
        if not sign or len(words) < 4 or len(re.findall(r"\d+(?:\.\d+)?", text)) > 12:
            continue
        cue, outcome = sign
        # Section or a bounded rendered window may establish the topic, but
        # never the sign of a result or a confirmed experimental condition.
        section = _terms(_normalized(e.section or ""))
        nearby = _terms(_normalized(graph.evidence_excerpts.get(e.id, "")[:700]))
        if not (words & question or (cue == "explicit_disagreement" and (section | nearby) & question)):
            continue
        if re.search(r"\b(?:working papers|cite this article|doi|recommended citation)\b", text) or "@" in text:
            continue
        ownership = _ownership_signal(text)
        if ownership in {"prior_work_or_background", "hypothesis_or_question", "mixed_attribution"}:
            excluded_attribution[ownership] += 1
            continue
        mark = (source.id, text)
        if mark in seen:
            continue
        seen.add(mark)
        context = section | nearby if cue == "explicit_disagreement" else section
        by_source[source.id].append(_Passage(e, source, text, words, context, cue, outcome, ownership))
        df.update(words)

    n = max(1, sum(map(len, by_source.values())))
    def weight(words):
        return sum(1 + math.log((n + 1) / (df[w] + 1)) for w in sorted(words))
    def rank(p):
        return 2 * weight(question & p.words) + 0.45 * weight(question & p.context)

    retained = {}
    for sid, passages in by_source.items():
        groups: dict[str, list[_Passage]] = defaultdict(list)
        for passage in passages:
            groups[passage.cue].append(passage)
        retained[sid] = [p for key in sorted(groups)
                         for p in sorted(groups[key], key=lambda p: (-rank(p), p.normalized, p.evidence.id))[:30]]

    choices = []
    comparisons = 0
    identities = {k: _fingerprints(v) for k, v in sources.items() if k in retained}
    for aid, bid in combinations(sorted(retained), 2):
        if sources[aid].work_id == sources[bid].work_id or identities[aid] & identities[bid]:
            continue
        group = []
        for a, b in product(retained[aid], retained[bid]):
            comparisons += 1
            if comparisons > 250_000:
                raise ValueError("Too many review comparisons; narrow the run.")
            if a.cue == b.cue or a.normalized == b.normalized:
                continue
            if {a.cue,b.cue} == {"negation_or_failure","down"}:
                continue
            common = a.words & b.words
            joint_context = (a.words | a.context) & (b.words | b.context)
            outcome = a.outcome & b.outcome
            if "explicit_disagreement" in {a.cue, b.cue}:
                other = b if a.cue == "explicit_disagreement" else a
                if other.cue != "up" or len(joint_context & question) < 3:
                    continue
                basis = "explicit_disagreement_in_shared_question_context"
            elif len(common) >= 2 and outcome and (a.words | b.words) & question:
                basis = "shared_outcome_near_signal"
            else:
                continue
            if len(common) >= 0.90 * len(a.words | b.words):
                continue  # likely quoted/repeated text
            relevance = (a.words | b.words | a.context | b.context) & question
            if len(relevance) < min(2, len(question)) and len(common) < 3:
                continue
            score = 1.15 * weight(common) + 1.25 * weight(question & common)
            score += 0.8 * weight(question & joint_context) + 0.25 * (rank(a) + rank(b))
            score += 2.4 * weight(outcome) + 2.0 * weight(outcome & question)
            for side in (a, b):
                if side.ownership == "author_result_signal":
                    score += 2.0
                if re.search(r"\b(?:converges?|increased|decreased|more often|non[- ]zero)\b", side.normalized):
                    score += 2.0
            if basis.startswith("explicit_disagreement"):
                score += 8 + weight(question & joint_context)
            group.append((score,a,b,basis,sorted(common or (question & joint_context))))
        # Expose multiple useful comparisons without letting one document pair dominate.
        group.sort(key=lambda r: (-r[0], r[1].normalized, r[2].normalized))
        # A highly ranked abstract should not occupy every slot against
        # repetitions of the same result in the other paper.
        use = Counter()
        added = 0
        for row in group:
            ids = [(row[1].evidence.id, row[2].cue), (row[2].evidence.id, row[1].cue)]
            if any(use[i] >= 2 for i in ids):
                continue
            choices.append(row)
            use.update(ids)
            added += 1
            if added == 5:
                break

    def side(p):
        e=p.evidence
        return {"evidence_id":e.id,"source_id":p.source.id,"title":p.source.title,
                "page":e.page_label,"section":e.section,"text":e.text,"cue":p.cue,
                "ownership_signal":p.ownership}

    choices.sort(key=lambda r: (-r[0],r[1].normalized,r[2].normalized,r[1].source.id,r[2].source.id))
    return {
        "run_id":graph.run_id,"scope":"cross_source_prose_only","comparison_count":comparisons,
        "excluded_attribution":dict(sorted(excluded_attribution.items())),
        "candidates":[{
            "status":"CANDIDATE_REVIEW_REQUIRED","comparability":"not_assessed",
            "basis":basis,"shared_terms":anchors,"score":round(score,3),
            "evidence":[side(a),side(b)],
        } for score,a,b,basis,anchors in choices[:limit]],
    }

