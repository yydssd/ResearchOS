"""Deterministic quantitative evidence extraction (plan §15).

Why deterministic: extracting "PSNR 39.18 on SIDD" is pattern matching, not
semantic judgment (invariant 2.5). The value of the structure is that these rows
can later be grouped by dataset+metric, which is what stops a paper from being
"compared" against another paper evaluated on a different dataset.

Deliberately conservative: no metric word, or no numeric value near it, means no
record. A wrong number is worse than a missing one here.
"""

from __future__ import annotations

import re
from typing import Protocol

from research_os.domain.models import Evidence, QuantitativeEvidence
from research_os.research.claims import COMMON_CAPS, NOT_A_SUBJECT, SELF_REFERENCE
from research_os.research.claim_builder import looks_like_table_dump
from research_os.research.lexicon import DATASETS, METRICS, datasets_in
from research_os.research.lexicon import _DATASET_LIST as _LISTED_DATASETS
from research_os.research.lexicon import _LIST_STOPWORDS

_METRIC_RE = re.compile(r"\b(" + "|".join(METRICS) + r")\b", re.IGNORECASE)
_NUMBER = re.compile(r"(\d+(?:\.\d+)?)")
# A value is only attributed to a metric when it sits close to it; "PSNR 39.18"
# and "39.18 dB PSNR" are both legitimate, a number in the next clause is not.
_NEAR_WINDOW = 16
_RANGE_RE = re.compile(r"from\s+(\d+(?:\.\d+)?)\s*(?:dB|%|)\s*to\s+(\d+(?:\.\d+)?)")
_COMPARATOR_RE = re.compile(r"(?:for|than)\s+the\s+([a-z][a-z0-9 \-]{2,30})", re.IGNORECASE)
_PROPOSED_RE = re.compile(r"\b(?:our|the proposed)\s+(?:method|model|approach)\b", re.IGNORECASE)
_DATASET_INLINE = re.compile(r"\bon (?:the )?([A-Z][A-Za-z0-9\-]{2,})")

# The verb that separates a subject from its object, imported in spirit from
# claims.PREDICATE: duplicated here because the quantitative reader must not
# depend on claim-building behaviour changing under it.
_PREDICATE_RE = re.compile(
    r"\b(improves?|improved|outperforms?|achieves?|gains?|reduces?|increases?|"
    r"surpass(?:es|ed)?|enables?|yields?|reports?|reaches?|demonstrates?)\b",
    re.IGNORECASE,
)

# Delta pass (P4 spec §7). Most result sentences state a gain without naming the
# metric ("+0.44 dB", "a 0.11 dB improvement"), so requiring a metric word would
# leave 78% of value-bearing sentences with no structured fact at all.
_DELTA_WORD = re.compile(r"(gain|improv|increas|reduc|margin|boost|better)", re.IGNORECASE)
_DELTA_VALUE = re.compile(r"(?P<sign>[+\-−])?\s*(?P<value>\d+(?:\.\d+)?)\s?(?P<unit>dB|%)\b", re.IGNORECASE)
_DELTA_RANGE = re.compile(
    r"(\d+(?:\.\d+)?)\s?dB\s*(?:to|→)\s*(\d+(?:\.\d+)?)\s?dB", re.IGNORECASE
)
# A gain stated as a span ("+0.5∼1.1 dB", "0.5–1.1 dB", "0.5 to 1.1 dB") is a
# bound, not a measurement. Reading the right-hand number as the value claimed
# "improves by 1.1 dB" (or worse, as an absolute PSNR of 1.1), so a number glued
# to a range separator is dropped.
_RANGE_BEFORE = re.compile(r"(?:∼|~|–|—|\bto)\s*$", re.IGNORECASE)
# A contiguous list has only list punctuation between values. "0.87 dB, 0.55 dB,
# and 0.22 dB" leaves short gaps; "30.72 dB average PSNR on the five-degradation
# setting and 32.83 dB" leaves a clause.
_LIST_GAP = 24
# Hard plausibility bounds for image-restoration metrics. These are not model
# judgements: an SSIM above 1 or a PSNR of 600 is a parsing error, and letting
# it into a claim identity creates false scope pairs downstream.
_PSNR_MIN = 5.0
_PSNR_MAX = 100.0
_SSIM_MAX = 1.0
_PSNR_DELTA_MAX = 50.0
# A number used as a time index, noise level, or level id is not a metric value.
_BAD_NUMBER_CONTEXT = re.compile(
    r"(?:\bt\s*=|\bsigma\s*=|\bσ\s*=|\blevels?\s+|\bstep\s*=|\bepoch\s*=|\biteration\s*=|\bscale\s*=|\bresolution\s*=|\bnoise\s+level\s*=?)\s*$",
    re.IGNORECASE,
)
_SLASH_PAIR = re.compile(
    r"\b(PSNR|SSIM)\s*/\s*(PSNR|SSIM)\b[^\d]{0,24}"
    r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def _in_a_range(text: str, start: int, end: int) -> bool:
    """Whether the number is one bound of a span rather than a measurement.

    "from 30.52 dB to 29.29 dB" is a legitimate absolute range: the `_RANGE_RE`
    branch reads both ends as the before/after scores, so its numbers are not
    bounds to be discarded. "by +0.5∼1.1 dB" states only a bound, and reading
    1.1 as the gain (or as a PSNR) invents a measurement.
    """
    authoritative = _RANGE_RE.search(text)
    if authoritative and authoritative.start() <= start and end <= authoritative.end():
        return False
    before = text[max(0, start - 4) : start]
    after = text[end : end + 4]
    return bool(_RANGE_BEFORE.search(before)) or bool(
        re.match(r"^\s*(?:∼|~|–|—|\bto\b)", after, re.IGNORECASE)
    )


def _delta_context(text: str, value_start: int, value_end: int) -> bool:
    """Whether a metric-adjacent number is a gain, not an absolute score.

    "improves PSNR by 0.42 dB" names the metric, so the metric pass used to
    store 0.42 as an absolute PSNR value. P5 then compared that gain with a
    real 27.54 dB score and called it an experimental incompatibility. The
    immediate "by"/"of" before the number, or a gain word after it, marks the
    number as a delta.
    """
    before = text[max(0, value_start - 24) : value_start]
    after = text[value_end : value_end + 24]
    # An explicit sign marks a change ("+0.024 SSIM"); the metric reader sees
    # the digits only, so the sign must be checked separately.
    if text[value_start : value_start + 1] in {"+", "−", "-"} or (
        value_start > 0 and text[value_start - 1] in {"+", "−", "-"}
    ):
        return True
    # "the gain is 0.11 dB" states the delta before the number just as
    # "a gain of 0.11 dB" does; only the copula differs.
    if re.search(
        r"\b(?:gains?|improv\w*|increas\w*|reduc\w*|margins?|boosts?)\s+"
        r"(?:is|was|of|:)\s*[+\-−]?\s*$",
        before,
        re.IGNORECASE,
    ):
        return True
    if re.search(r"\bby\s*[+\-−]?\s*$", before, re.IGNORECASE):
        return True
    # "a gain of +0.44 dB" is a delta; "PSNR of 30.59" is an absolute score.
    if re.search(r"\bof\s*[+\-−]?\s*$", before, re.IGNORECASE) and re.search(
        r"\b(?:gain|improv\w*|increas\w*|reduc\w*|boost\w*)\b", before, re.IGNORECASE
    ):
        return True
    # A gain word after the number ("0.42 dB gain", "0.42 dB improvement")
    # marks a delta. Do not scan the whole preceding clause: "improves X and
    # achieves 39.60 dB PSNR" would then misread the absolute score as a gain.
    return bool(
        re.search(
            r"\b(?:gain|improv\w*|increas\w*|reduc\w*|boost\w*|better)\b",
            after,
            re.IGNORECASE,
        )
    )


def _dedupe_adjacent_numbers(text: str) -> str:
    """Collapse a value duplicated by the HTML/MathML pair.

    arXiv HTML often repeats the same number without a space ("30.3730.37",
    "1.861.86"). Extracting the second fragment as a separate score produced
    PSNR=37.0 from "30.3730.37". Only an immediately repeated decimal is
    collapsed; "1.5 1.5" and version strings are left alone.
    """
    return re.sub(r"(?P<num>\d+\.\d+)(?P=num)", r"\g<num>", text)


_AVERAGE_PHRASE = re.compile(
    r"\b(?:averaged?|averaging)\s+(?:over|across)\b|\bon\s+average\b|"
    r"\baverage\s+(?:psnr|ssim|score|performance|improvement|gain)\b",
    re.IGNORECASE,
)


def _dataset(text: str) -> str | None:
    """The one benchmark a value belongs to, or None.

    A mean over several benchmarks ("30.72 dB average PSNR on five standard
    benchmarks") cannot be booked to the first name in the list: the number is
    not that benchmark's score. Returning None keeps the row dataset-less, and
    the claim's `aggregate=mean` condition then keeps P5 from comparing it with
    a single-benchmark number.
    """
    matched = datasets_in(text)
    if _AVERAGE_PHRASE.search(text) and len(matched) >= 2:
        return None
    for name in DATASETS:
        if name in matched:
            return name
    inline = _DATASET_INLINE.search(text)
    return inline.group(1) if inline else None


_REFERENT = re.compile(
    r"(?:table|tab\.?|fig\.?|figure|section|sec\.?|eq\.?|equation|appendix|algorithm)\s*$",
    re.IGNORECASE,
)


def _numbers(segment: str, base_offset: int) -> list[tuple[int, int, float]]:
    """Numbers in a slice with absolute offsets.

    A match glued to a preceding digit is dropped: the slice may start in the
    middle of a number ("9.18" out of "39.18"), and a truncated value is worse
    than no value.
    """
    found: list[tuple[int, int, float]] = []
    for match in _NUMBER.finditer(segment):
        if match.start() > 0 and segment[match.start() - 1].isdigit():
            continue
        # "[63]" is a citation, not the value of the PSNR/SSIM beside it.
        if match.start() > 0 and segment[match.start() - 1] == "[":
            continue
        if match.end() < len(segment) and segment[match.end()] == "]":
            continue
        # "Table 1 and Table 2" is a pointer, not a score: without this guard
        # the metric list zip read PSNR=1 and SSIM=2 out of a caption.
        if _REFERENT.search(segment[max(0, match.start() - 14) : match.start()]):
            continue
        # "Rain100L" contains a number, but it is not a metric value. A value
        # attached to a unit ("0.42dB") is still accepted because the preceding
        # character is a digit or space, not a letter.
        if match.start() > 0 and segment[match.start() - 1].isalpha():
            continue
        found.append((base_offset + match.start(), base_offset + match.end(), float(match.group(1))))
    return found


_CELL_SPLIT = re.compile(r"[,;]|\band\b|\bwhile\b|\bwhereas\b", re.IGNORECASE)


def _cell_bounds(text: str, pos: int) -> tuple[int, int]:
    """The comma/semicolon/parenthesis cell a metric token sits in.

    "(32.24dB PSNR, 0.9392 SSIM)" used to hand 0.9392 to PSNR: the next cell's
    value was two characters away, while the real value sat three characters
    before behind a unit. A value inside the metric's own cell is the one that
    belongs to it; distance only decides when the cell states no number at all.
    """
    start = 0
    for split in _CELL_SPLIT.finditer(text, 0, pos):
        start = split.end()
    end = len(text)
    for split in _CELL_SPLIT.finditer(text, pos):
        end = split.start()
        break
    return start, end


def _nearest_number(text: str, metric_start: int, metric_end: int) -> tuple[float, int, int] | None:
    """Value closest to the metric token, with its span.

    Distance decides between values, because both orders occur in real papers:
    "39.18 dB PSNR" (value before) and "PSNR by 0.42 dB" (value after). But a
    metric-cell list states the binding explicitly, so values from another cell
    are not candidates at all — otherwise "32.24dB PSNR, 0.9392 SSIM" gives
    PSNR the SSIM score, because that number is nearer by one character.
    """
    cell_start, cell_end = _cell_bounds(text, (metric_start + metric_end) // 2)
    after_base = metric_end
    after = _numbers(text[after_base : after_base + _NEAR_WINDOW + 12], after_base)
    before_base = max(0, metric_start - _NEAR_WINDOW - 12)
    before = _numbers(text[before_base:metric_start], before_base)

    def in_cell(start: int, end: int) -> bool:
        return start >= cell_start and end <= cell_end

    candidates: list[tuple[int, float, int, int]] = []
    for start, end, value in after:
        distance = start - metric_end
        if distance <= _NEAR_WINDOW:
            candidates.append((distance, value, start, end))
    for start, end, value in before:
        distance = metric_start - end
        if distance <= _NEAR_WINDOW:
            candidates.append((distance, value, start, end))
    if not candidates:
        return None
    # Ties prefer the value after the metric ("PSNR 39.18").
    candidates.sort(key=lambda item: (item[0], 0))
    closest = candidates[0]
    if in_cell(closest[2], closest[3]):
        return closest[1], closest[2], closest[3]
    # The nearest number belongs to another cell; only then does the cell rule
    # override distance ("32.24dB PSNR, 0.9392 SSIM"). A comparator inside the
    # same cell ("39.18 dB PSNR compared with 39.01") keeps distance deciding.
    local = [item for item in candidates if in_cell(item[2], item[3])]
    if local:
        return local[0][1], local[0][2], local[0][3]
    return closest[1], closest[2], closest[3]


def _unit_near(text: str, value_end: int) -> str | None:
    """Unit attached to *this* value, not to the sentence as a whole.

    A sentence can report "PSNR by 0.42 dB and SSIM by 0.013"; giving both the
    "dB" unit would silently mislabel the SSIM number.
    """
    tail = text[value_end : value_end + 6]
    if re.search(r"\bdB\b", tail, re.IGNORECASE):
        return "dB"
    if "%" in tail:
        return "percent"
    return None


_NAMED_TOKEN = re.compile(r"\b([A-Z][A-Za-z0-9\-]{2,})\b")
_EXCLUDED_NAMES = (
    frozenset(word.lower() for word in COMMON_CAPS)
    | frozenset(name.lower() for name in DATASETS)
    | frozenset(metric.lower() for metric in METRICS)
    | NOT_A_SUBJECT
)


def _named_method(text: str, predicate_start: int) -> str | None:
    """The method named before the predicate, verbatim.

    Verbatim because `method` is read by a human and compared against the paper:
    lowercasing here would make "LangProp" and "langprop" look like two methods.

    Two ordering rules, both measured on the hold-out set:

    - Only the clause before the predicate counts ("... by 0.42 dB on SIDD" is a
      dataset, not a method), and the **nearest** candidate wins. A subject head
      sits next to its predicate; a sentence-initial opener does not
      ("Introducing a small weight ... increases PSNR" used to hand back
      "Introducing").
    - A sentence-initial `-ing` word is never a name: "Training improves PSNR"
      would otherwise be read as a method called Training.
    """
    prefix = text[:predicate_start]
    sentence_start = len(prefix) - len(prefix.lstrip())
    for match in reversed(list(_NAMED_TOKEN.finditer(prefix))):
        token = match.group(1)
        if token.lower() in _EXCLUDED_NAMES:
            continue
        if not token[-1].isalnum():
            continue  # "Multi-" is a fragment cut by the token class
        if match.start() == sentence_start and token.lower().endswith("ing"):
            continue
        has_inner_caps = any(char.isupper() for char in token[1:])
        is_acronym = token.isupper() and len(token) >= 2
        has_digit = any(char.isdigit() for char in token)
        if has_inner_caps or is_acronym or has_digit or (token[0].isupper() and len(token) >= 6):
            return token
    return None


def _enumerated_facts(
    text: str,
    evidence_id: str,
    dataset: str | None,
    comparator: str | None,
    method: str | None,
) -> list[QuantitativeEvidence]:
    """One fact per dataset when a sentence lists a value for each dataset.

    Two orders occur in real papers. Datasets first: "on Rain100L, SOTS, GoPro,
    and LOL ... improvements of 2.58, 5.64, 1.04, and 2.12 dB". Values first:
    "improves the PSNR by 0.87 dB, 0.55 dB, and 0.22 dB on the CSD, SRRS, and
    Snow100K datasets, respectively". The old reader kept one row (the first
    value on the first dataset) while the claim still named all three, so the
    ledger said "0.87 dB on CSD, SRRS and Snow100K".

    Only when the counts match, the values form one contiguous list, every value
    carries its own unit, and the metrics named are unambiguous. Otherwise the
    conservative single-value reading is kept: a wrong pairing is worse than a
    missing one.

    Contiguity is what separates a real list from prose that happens to hold
    several numbers. "30.72 dB average PSNR on the five-degradation setting and
    32.83 dB on the three-degradation setting, outperforming ... by +0.5∼1.1 dB"
    has three numbers and three benchmark names, but the numbers measure
    *settings* and the last one is a span bound; zipping them put 1.1 dB on
    GoPro.
    """
    matches = list(_DELTA_VALUE.finditer(text))
    if len(matches) < 2:
        return []
    if any(_in_a_range(text, match.start(), match.end()) for match in matches):
        return []
    if any(
        len(text[first.end() : second.start()]) > _LIST_GAP
        for first, second in zip(matches, matches[1:])
    ):
        return []
    ordered = _ordered_datasets(text)
    if len(ordered) != len(matches):
        return []
    first_value = matches[0].start()
    last_value = matches[-1].end()
    before = all(pos < first_value for pos, _ in ordered)
    after = all(pos >= last_value for pos, _ in ordered)
    if not (before or after):
        return []
    units = {match.group("unit").lower() for match in matches}
    if len(units) != 1:
        return []
    named = {match.group(1).upper() for match in _METRIC_RE.finditer(text)}
    if len(named) > 1:
        return []
    unit = "dB" if units.pop() == "db" else "percent"
    metric = next(iter(named)) if named else ("PSNR" if unit == "dB" else None)
    if metric is None:
        return []
    is_delta = bool(_DELTA_WORD.search(text)) and not _RANGE_RE.search(text)
    facts = []
    for seq, ((_, name), match) in enumerate(zip(ordered, matches)):
        facts.append(
            QuantitativeEvidence(
                evidence_id=evidence_id,
                seq=seq,
                dataset=name,
                metric=metric,
                method=method,
                value=None if is_delta else float(match.group("value")),
                comparator=comparator,
                comparator_value=None,
                unit=unit,
                delta=float(match.group("value")) if is_delta else None,
            )
        )
    return facts


def _ordered_metrics(text: str) -> list[tuple[int, str]]:
    """Metric mentions in sentence order, one entry per name."""
    seen: set[str] = set()
    found: list[tuple[int, str]] = []
    for match in _METRIC_RE.finditer(text):
        name = match.group(1).upper()
        if name in seen:
            continue
        seen.add(name)
        found.append((match.start(), name))
    return found


_RESPECTIVELY = re.compile(r"\brespectively\b", re.IGNORECASE)


def _metric_list_facts(
    text: str,
    evidence_id: str,
    dataset: str | None,
    comparator: str | None,
    method: str | None,
) -> list[QuantitativeEvidence]:
    """One fact per metric when a sentence lists one value per metric.

    "improves PSNR and SSIM by 0.42 dB and 0.013, respectively" used to give
    SSIM the PSNR gain: the metric pass takes the nearest number, and 0.42 dB
    sits closer to the SSIM token than 0.013 does. The same conservatism as the
    dataset zip applies — the counts must match, the values must form one
    contiguous list, and every metric must sit on the same side of it.
    """
    if not _RESPECTIVELY.search(text):
        return []
    metrics = _ordered_metrics(text)
    if len(metrics) < 2:
        return []
    # The metrics must form a list of their own ("PSNR and SSIM ..."). A sentence
    # that names PSNR in one clause and SSIM three clauses later ("... by +0.35dB
    # and +0.18dB in PSNR, respectively, and the highest PSNR with the
    # second-best SSIM") is not a metric list; zipping it handed SSIM the PSNR
    # gain that belonged to the second dataset.
    if any(
        len(text[first[0] : second[0]]) > _LIST_GAP
        for first, second in zip(metrics, metrics[1:])
    ):
        return []
    values = [
        item for item in _numbers(text, 0) if not _in_a_range(text, item[0], item[1])
    ]
    if len(values) != len(metrics):
        return []
    if any(
        len(text[first[1] : second[0]]) > _LIST_GAP
        for first, second in zip(values, values[1:])
    ):
        return []
    first_value, last_value = values[0][0], values[-1][1]
    before = all(pos < first_value for pos, _ in metrics)
    after = all(pos >= last_value for pos, _ in metrics)
    if not (before or after):
        return []
    # A list shares its structure: "outperforming the second best by +0.35 dB
    # and +0.18" is two gains even though only the first one sits behind "by".
    is_delta = any(_delta_context(text, start, end) for start, end, _ in values)
    facts: list[QuantitativeEvidence] = []
    for seq, ((_, name), (start, end, value)) in enumerate(zip(metrics, values)):
        facts.append(
            QuantitativeEvidence(
                evidence_id=evidence_id,
                seq=seq,
                dataset=dataset,
                metric=name,
                method=method,
                value=None if is_delta else value,
                comparator=comparator,
                comparator_value=None,
                unit=_unit_near(text, end),
                delta=value if is_delta else None,
            )
        )
    return facts


class QuantitativeExtractor(Protocol):
    def extract(
        self, evidence: list[Evidence], method_names: dict[str, str] | None = None
    ) -> list[QuantitativeEvidence]: ...


def _ordered_datasets(text: str) -> list[tuple[int, str]]:
    """Dataset mentions in sentence order, longest variant first at each spot.

    Used to zip an enumerated gain list ("on A, B, C, and D ... improvements
    of w, x, y, and z dB") onto its datasets. `datasets_in` returns a set, which
    loses the order the zip needs.
    """
    canon = {name.lower(): name for name in DATASETS}
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(n) for n in sorted(DATASETS, key=len, reverse=True)) + r")\b",
        re.IGNORECASE,
    )
    found: list[tuple[int, str]] = []
    for match in pattern.finditer(text):
        found.append((match.start(), canon[match.group(1).lower()]))
    # Benchmarks outside the curated list ("on the CSD, SRRS, and Snow100K
    # datasets") still have an order, and an enumerated value list needs it.
    for outer in _LISTED_DATASETS.finditer(text):
        names = outer.group("names")
        for chunk in re.finditer(r"[A-Z][A-Za-z0-9\-]*", names):
            name = chunk.group(0)
            if name.lower() in _LIST_STOPWORDS:
                continue
            pos = outer.start("names") + chunk.start()
            found.append((pos, name))
    found.sort(key=lambda item: item[0])
    # The same benchmark can arrive twice: once from the curated list and once
    # from the "… datasets" harvest ("on Rain100L, SOTS, … datasets"). Keep one
    # entry per name, preferring the curated spelling, and drop a name that is a
    # substring of a kept one (LOL next to LOL-v2-Real).
    unique: list[tuple[int, str]] = []
    seen: set[str] = set()
    for pos, name in found:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append((pos, name))
    kept: list[tuple[int, str]] = []
    for pos, name in unique:
        if any(
            name.lower() != other.lower() and name.lower() in other.lower()
            for _, other in unique
        ):
            continue
        kept.append((pos, name))
    return kept


def _delta_facts(
    text: str,
    evidence_id: str,
    dataset: str | None,
    comparator: str | None,
    method: str | None,
) -> list[QuantitativeEvidence]:
    """Gains stated as "+0.44 dB" / "a 0.11 dB improvement", with no metric name
    near the number.

    Only called when the metric pass produced nothing, otherwise the same number
    would be stored twice (once attributed to PSNR, once as a delta).
    A gain word is required: "0.42 dB" on its own is an absolute measurement.

    An enumerated list ("on Rain100L, SOTS, GoPro, and LOL ... improvements of
    2.58 dB, 5.64 dB, 1.04 dB, and 2.12 dB") is one gain per dataset, in order.
    Keeping only the first number attributed the Rain100L gain to all four
    datasets and silently dropped the other three. The zip is applied only when
    the counts match and every dataset is named before the first value;
    otherwise the conservative single-value reading is kept.
    """
    if not _DELTA_WORD.search(text):
        return []
    matches = [
        match
        for match in _DELTA_VALUE.finditer(text)
        if not _in_a_range(text, match.start(), match.end())
    ]
    if not matches:
        return []
    named = {match.group(1).upper() for match in _METRIC_RE.finditer(text)}
    metric = next(iter(named)) if len(named) == 1 else None
    unit = "dB" if matches[0].group("unit").lower() == "db" else "percent"
    # A gain stated in dB with no metric named is PSNR: dB is PSNR's unit in
    # image restoration (SSIM/LPIPS are unitless), and the delta pass already
    # requires a gain word. "2.27 dB gain over PromptIR" used to stay metric=None
    # (`dB:2.27`), so P5 skipped it for a missing metric even though the measure
    # is unambiguous. Only infer when ZERO metrics are named; two named metrics
    # stay ambiguous (None) rather than guessing which one the dB belongs to.
    if metric is None and not named and unit == "dB":
        metric = "PSNR"

    ordered = _ordered_datasets(text)
    first_value = matches[0].start()
    last_value = matches[-1].end()
    values_first = all(pos >= last_value for pos, _ in ordered)
    if (
        len(matches) >= 2
        and len(ordered) == len(matches)
        and (all(pos < first_value for pos, _ in ordered) or values_first)
    ):
        # Two orders occur in real papers. Datasets first: "on Rain100L, SOTS,
        # GoPro, and LOL ... improvements of 2.58, 5.64, 1.04, and 2.12 dB".
        # Values first: "improves the PSNR by 0.87 dB, 0.55 dB, and 0.22 dB on
        # the CSD, SRRS, and Snow100K datasets, respectively". Only the first was
        # zipped, so the second kept one row (0.87 on CSD) and silently dropped
        # the other two numbers while the claim still named all three datasets.
        facts = []
        for seq, ((_, name), match) in enumerate(zip(ordered, matches)):
            facts.append(
                QuantitativeEvidence(
                    evidence_id=evidence_id,
                    seq=seq,
                    dataset=name,
                    metric=metric,
                    method=method,
                    value=None,
                    comparator=comparator,
                    comparator_value=None,
                    unit="dB" if match.group("unit").lower() == "db" else "percent",
                    delta=float(match.group("value")),
                )
            )
        return facts

    match = matches[0]
    # A gain word elsewhere in the sentence does not make every nearby dB value
    # a delta. "scores 17.7 dB zero-shot and 24.7 dB after adaptation" and
    # "21.3 against 16.3 dB" are absolute scores; reading either as a gain put
    # two different task comparisons into one psnr_delta bucket.
    if not _delta_context(text, match.start(), match.end()):
        return []
    low, high = None, None
    span = _DELTA_RANGE.search(text)
    if span is not None:
        low, high = float(span.group(1)), float(span.group(2))
    return [
        QuantitativeEvidence(
            evidence_id=evidence_id,
            seq=0,
            dataset=dataset,
            metric=metric,
            method=method,
            value=high,
            comparator=comparator,
            comparator_value=low,
            unit=unit,
            delta=float(match.group("value")),
        )
    ]


def _number_has_bad_context(text: str, value: float) -> bool:
    """Whether this numeric value is a time/sigma/level token, not a metric."""
    token = f"{value:g}"
    for match in re.finditer(rf"(?<![\d.]){re.escape(token)}(?![\d.])", text):
        before = text[max(0, match.start() - 24) : match.start()]
        if _BAD_NUMBER_CONTEXT.search(before):
            return True
    return False


def _plausible_fact(fact: QuantitativeEvidence, text: str) -> bool:
    """Reject impossible metric readings before they enter a claim identity."""
    if fact.metric == "PSNR":
        if fact.value is not None and not (_PSNR_MIN <= fact.value <= _PSNR_MAX):
            return False
        if fact.delta is not None and abs(fact.delta) > _PSNR_DELTA_MAX:
            return False
    elif fact.metric == "SSIM":
        if fact.value is not None and not (0.0 <= fact.value <= _SSIM_MAX):
            return False
        if fact.delta is not None and abs(fact.delta) > _SSIM_MAX:
            return False
    for value in (fact.value, fact.delta):
        if value is not None and _number_has_bad_context(text, value):
            return False
    return True


def _slash_pair_facts(
    text: str,
    evidence_id: str,
    dataset: str | None,
    comparator: str | None,
    method: str | None,
) -> list[QuantitativeEvidence]:
    """Read the common 'PSNR/SSIM of 32.68/0.922' pair without crossing metrics."""
    match = _SLASH_PAIR.search(text)
    if match is None:
        return []
    metric_a, metric_b = match.group(1).upper(), match.group(2).upper()
    if metric_a == metric_b:
        return []
    facts = [
        QuantitativeEvidence(
            evidence_id=evidence_id,
            seq=0,
            dataset=dataset,
            metric=metric_a,
            method=method,
            value=float(match.group(3)),
            comparator=comparator,
            comparator_value=None,
            unit="dB" if metric_a == "PSNR" else None,
            delta=None,
        ),
        QuantitativeEvidence(
            evidence_id=evidence_id,
            seq=1,
            dataset=dataset,
            metric=metric_b,
            method=method,
            value=float(match.group(4)),
            comparator=comparator,
            comparator_value=None,
            unit="dB" if metric_b == "PSNR" else None,
            delta=None,
        ),
    ]
    return facts if all(_plausible_fact(fact, text) for fact in facts) else []


class HeuristicQuantitativeExtractor:
    """Regex extraction of metric/value/dataset/comparator per evidence sentence."""

    def extract_from_text(
        self, text: str, evidence_id: str, method_name: str | None = None
    ) -> list[QuantitativeEvidence]:
        if looks_like_table_dump(text):
            return []
        text = _dedupe_adjacent_numbers(text)
        facts: list[QuantitativeEvidence] = []
        sentence_range = _RANGE_RE.search(text)
        dataset = _dataset(text)
        comparator_match = _COMPARATOR_RE.search(text)
        comparator = comparator_match.group(1).strip() if comparator_match else None
        # The row's method: a named third-party method wins, because the sentence
        # is about it; otherwise the paper's own name, and only then the constant
        # placeholder (design §10.3).
        predicate = _PREDICATE_RE.search(text)
        named = _named_method(text, predicate.start()) if predicate else None
        if named is not None:
            method = named
        elif SELF_REFERENCE.search(text) or _PROPOSED_RE.search(text):
            method = method_name or "proposed method"
        else:
            method = None

        seen: set[str] = set()
        slash = _slash_pair_facts(text, evidence_id, dataset, comparator, method)
        if slash:
            return slash
        enumerated = _enumerated_facts(text, evidence_id, dataset, comparator, method)
        if enumerated:
            # The list already states one value per dataset; running the metric
            # pass as well would add the first value a second time as an
            # untagged row.
            return enumerated if all(_plausible_fact(f, text) for f in enumerated) else []
        per_metric = _metric_list_facts(text, evidence_id, dataset, comparator, method)
        if per_metric:
            # "… by 0.42 dB and 0.013, respectively": the nearest-number pass
            # would give SSIM 0.42 as well.
            return per_metric if all(_plausible_fact(f, text) for f in per_metric) else []
        for match in _METRIC_RE.finditer(text):
            metric = match.group(1).upper()
            if metric in seen:
                continue
            seen.add(metric)

            comparator_value = None
            is_delta = False
            if sentence_range:
                value = float(sentence_range.group(2))
                value_end = sentence_range.end(2)
                comparator_value = float(sentence_range.group(1))
            else:
                nearest = _nearest_number(text, match.start(), match.end())
                if nearest is None:
                    continue
                value, value_start, value_end = nearest
                is_delta = _delta_context(text, value_start, value_end)
                compared = re.search(
                    r"compared\s+(?:with|to)\s+(\d+(?:\.\d+)?)", text[match.end() :], re.IGNORECASE
                )
                if compared:
                    comparator_value = float(compared.group(1))

            facts.append(
                QuantitativeEvidence(
                    evidence_id=evidence_id,
                    seq=len(facts),
                    dataset=dataset,
                    metric=metric,
                    method=method,
                    value=None if is_delta else value,
                    comparator=comparator,
                    comparator_value=comparator_value,
                    unit=_unit_near(text, value_end),
                    delta=value if is_delta else None,
                )
            )
        if facts and not all(_plausible_fact(fact, text) for fact in facts):
            facts = []
        if not facts:
            facts.extend(_delta_facts(text, evidence_id, dataset, comparator, method))
        return [fact for fact in facts if _plausible_fact(fact, text)]

    def extract(
        self, evidence: list[Evidence], method_names: dict[str, str] | None = None
    ) -> list[QuantitativeEvidence]:
        method_names = method_names or {}
        facts: list[QuantitativeEvidence] = []
        for ev in evidence:
            facts.extend(
                self.extract_from_text(ev.text, ev.id, method_name=method_names.get(ev.source_version_id))
            )
        return facts
