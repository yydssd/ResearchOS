"""Explicit study-condition anchors for review, not formal contradiction typing."""
from __future__ import annotations

from collections import defaultdict
from itertools import product
import re

from research_os.domain.enums import EvidenceType
from research_os.reporting.evidence_candidates import (
    _fingerprints, _normalized, _ownership_signal, _terms,
)
from research_os.reporting.memo import RunGraph
from research_os.reporting.visual_tables import _label

_NAMED_EFFECT = re.compile(
    r"\b([a-z][a-z-]+) (gap|penalty|deficit|disparity|bias|advantage|difference|effect)\b"
)
_EFFECT_WORDS = {"this", "that", "the", "observed", "larger", "significant", "small",
                 "previous", "original", "reported", "overall", "estimated"}
_OBSERVED = re.compile(
    r"\b(?:we (?:have |also |can )?(?:found|observe[ds]?|find|show(?:ed)?|measur(?:ed|e)|"
    r"estimat(?:e|ed)|detect(?:ed)?)|our (?:experiments|results|measurements) (?:show(?:ed)?|indicat\w*))\b"
)
_CHANGE = re.compile(
    r"\b(?:eliminat(?:ed|es)|remov(?:ed|es)|eras(?:ed|es)|revers(?:ed|es)|"
    r"substantially reduc(?:ed|es)|effectively reduc(?:ed|es))\b"
)
_NEGATED_CHANGE = re.compile(
    r"\b(?:not|never|failed to|unable to|didn't|couldn't|cannot|attempt to|try to|"
    r"seek to|hope to|may|might|whether)\b"
)
_LEAD_CHANGE = re.compile(r"\b(?:we (?:conducted|ran|performed) experiments to show|"
                          r"as (?:can be )?seen in (?:figure|table)|our results)\b")
_CONTEXT = re.compile(
    r"\b(?:by\s+(?:[a-z-]+ing|means of)\s+|when\s+(?:using|trained|training|tested|testing|evaluated|"
    r"evaluating|measured|sampling|applying|keeping|adding|removing)\s+|"
    r"under\s+(?:the |a |an )?)"
    r"[^,;.!?]{6,100}", re.I
)
_REF = re.compile(r"^\s*(?:references|bibliography|acknowledg|related work)\b", re.I)


def _effects(text: str) -> set[str]:
    return {m.group() for m in _NAMED_EFFECT.finditer(text) if m[1] not in _EFFECT_WORDS}


def _condition(raw: str) -> str | None:
    # Search display text, but return an actual original phrase (whitespace only collapsed).
    hit = _CONTEXT.search(" ".join(raw.split()))
    return hit.group().strip() if hit else None


def find_condition_boundaries(graph: RunGraph, *, limit: int = 8) -> list[dict]:
    """Pair observed effects with reported modifications on the same named outcome.

    Matches in this lane are never assessed contradictions. Context is a literal
    clause from the same passage; missing comparison details stay missing.
    """
    if not 1 <= limit <= 20:
        raise ValueError("Boundary limit must be between 1 and 20.")
    terms = _terms(_normalized(graph.question_text))
    source = {s.id:s for s in graph.sources if s.verified}
    if len(source) > 64:
        raise ValueError("Narrow the run to at most 64 verified documents.")
    ids = {k:_fingerprints(v) for k,v in source.items()}
    observed = defaultdict(list)
    changed = defaultdict(list)
    by_chunk = defaultdict(list)
    for item in graph.evidence:
        if item.chunk_id and item.evidence_type == EvidenceType.TEXT and not item.table and not item.figure:
            by_chunk[(item.source_version_id,item.chunk_id)].append(item)

    def adjacent_condition(ev):
        if ev.chunk_id is None or ev.char_start is None:
            return None, None
        previous = [x for x in by_chunk[(ev.source_version_id,ev.chunk_id)]
                    if x.char_end is not None and 0 <= ev.char_start-x.char_end <= 8
                    and x.page_label == ev.page_label and x.section == ev.section and x.id != ev.id]
        if len(previous) != 1:
            return None, None
        other = previous[0]
        raw = _condition(other.text)
        text = _normalized(other.text)
        if (not raw or not (_terms(text) & terms) or
            _ownership_signal(text) not in {"author_result_signal","unresolved"} or
            not re.search(r"\b(?:compared (?:with|to)|versus|relative to|in contrast to)\b",text)):
            return None, None
        return raw, other.id
    for e in graph.evidence:
        if (e.source_version_id not in source or e.evidence_type != EvidenceType.TEXT or e.table or e.figure
            or not (e.page_label or e.section) or not 40 <= len(e.text) <= 550 or _REF.search(e.section or "")):
            continue
        txt = _normalized(e.text)
        things = _effects(txt)
        relevance = _terms(txt) & terms
        if not things or len(relevance) < 2:
            continue
        role = _ownership_signal(txt)
        if role in {"prior_work_or_background", "mixed_attribution", "hypothesis_or_question"}:
            continue
        locator = _condition(e.text)
        hit = _CHANGE.search(txt)
        if hit and locator and (_LEAD_CHANGE.search(txt) or role == "author_result_signal"):
            if _NEGATED_CHANGE.search(txt[max(0, hit.start()-35):hit.start()]):
                continue
            for outcome in things:
                changed[outcome].append((e,locator,len(relevance)))
        elif _OBSERVED.search(txt) and not re.search(r"\b(?:no evidence|not find|did not|no difference|no gap)\b",txt):
            for outcome in things:
                observed[outcome].append((e,locator,len(relevance)))
    rows=[]
    for outcome in sorted(observed.keys() & changed.keys()):
        # Each side is capped before Cartesian pairing; preserve reproducible ordering.
        a_sides=sorted(observed[outcome], key=lambda r:(-r[2], r[0].text,r[0].id))[:36]
        b_sides=sorted(changed[outcome], key=lambda r:(-r[2], r[0].text,r[0].id))[:36]
        for (a,ac,x),(b,bc,y) in product(a_sides,b_sides):
            sa,sb=source[a.source_version_id],source[b.source_version_id]
            if sa.work_id == sb.work_id or ids[sa.id] & ids[sb.id]:
                continue
            if _normalized(a.text)==_normalized(b.text):
                continue
            rows.append((x+y+bool(ac),outcome,a,ac,b,bc))
    rows.sort(key=lambda r:(-r[0],r[1],r[2].text,r[4].text,r[2].id,r[4].id))
    seen=set()
    out=[]
    def side(ev,condition):
        s=source[ev.source_version_id]
        origin = ev.id if condition else None
        if not condition:
            condition, origin = adjacent_condition(ev)
        basis = ("same_passage" if origin == ev.id else
                 "adjacent_comparison_context_only" if origin else "unspecified")
        return {"evidence_id":ev.id,"title":s.title,"source_id":s.id,"page":ev.page_label,
                "section":ev.section,"passage":ev.text,"stated_condition":condition,
                "condition_basis":basis,"condition_evidence_id":origin}
    for _,name,a,ac,b,bc in rows:
        key=(name,source[a.source_version_id].work_id,source[b.source_version_id].work_id)
        if key in seen:
            continue
        seen.add(key)
        out.append({"status":"CONDITION_BOUNDARY_REVIEW_REQUIRED","outcome":name,
                    "comparability":"not_assessed","observed":side(a,ac),"modified":side(b,bc)})
        if len(out)==limit:
            break
    return out


def render_condition_boundaries(graph: RunGraph) -> str:
    rows=find_condition_boundaries(graph)
    lines=["## Condition boundary candidates","",
           "Reported outcomes under study conditions. These are for review, not confirmed contradictions.",""]
    if not rows:
        lines.append("No explicitly sourced condition boundary was found.")
    for row in rows:
        lines.extend((f"### {_label(row['outcome'])}",""))
        for role,label in (("observed","Reported effect"),("modified","Reported under a modification")):
            a=row[role]
            source=" / ".join(_label(a[k]) for k in ("title","page","section") if a[k])
            condition=_label(a["stated_condition"]) if a["stated_condition"] else "Not stated in this passage."
            heading = "Condition in passage"
            if a["condition_basis"] == "adjacent_comparison_context_only":
                heading = f"Adjacent comparison context (not a verified bound condition; evidence {a['condition_evidence_id']})"
            lines.extend((f"- {label}: {source} [Evidence `{a['evidence_id']}`].",
                          f"  Passage: {_label(a['passage'])}",
                          f"  {heading}: {condition}"))
        lines.append("")
    return "\n".join(lines)

