"""Claim identity and status: what makes two claims "the same claim" (plan §16).

Deterministic only - no LLM. Identity is what the merge gate compares, so every
field is either confidently extracted or None, and `may_merge` refuses to merge
on unknowns: "unknown" is not "identical".

Two rules learned the hard way on real papers (see P4 spec §2):
- the subject lives in the clause before the predicate, otherwise "the model" in
  "the gating mechanism enables the model" is taken for the subject;
- `subject` is bound to its source version when it is the paper's own method, so
  "our method" from two different papers can never be one claim.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from research_os.domain.enums import ClaimStatus, ConfidenceLabel
from research_os.domain.models import QuantitativeEvidence
from research_os.research.conditions import extract_condition_map
from research_os.research.lexicon import DATASETS, METRICS, THIRD_PARTY, datasets_in
from research_os.research.scope import BlockScope

# The verb that separates subject from object. Deliberately narrow: a broad verb
# list picks up "the blur is approximated by", which has no real subject.
PREDICATE = re.compile(
    r"\b(improves?|improved|outperforms?|outperformed|achieves?|achieved|gains?|gained|"
    r"reduces?|reduced|increases?|increased|surpass(?:es|ed)?|enables?|yields?|"
    r"reports?|reported|reaches?|demonstrates?|raises?|lowers?|lowered|"
    r"shows?\s+no\s+(?:clear\s+|significant\s+)?(?:gain|improvement|difference)|"
    r"leaves?\s+(?:PSNR|SSIM|LPIPS|FID|MAE|MSE))\b",
    re.IGNORECASE,
)
SELF_REFERENCE = re.compile(
    r"\b(?:our\s+(?:method|approach|model|framework|network|system|proposed)|"
    r"we\s+propose|this\s+paper\s+proposes|proposed\s+(?:method|model|approach|network)|"
    r"the\s+(?:proposed\s+)?(?:method|model|approach|network))\b",
    re.IGNORECASE,
)
# Capitalised words that are never a method name (sentence openers, meta nouns).
COMMON_CAPS = frozenset(
    {
        "the", "this", "that", "these", "those", "on", "in", "for", "with", "we", "our",
        "however", "specifically", "although", "to", "it", "both", "have", "link", "results",
        "result", "experiments", "experimental", "table", "figure", "figures", "abstract",
        "authors", "moreover", "therefore", "thus", "as", "at", "by", "from", "and", "but",
        "while", "recently", "since", "given", "compared", "unlike", "among", "notably",
        "finally", "significant", "similarly", "overall", "first", "second", "third",
    }
)

# Units and metric names are never subjects. `dB` is the reason this exists: its
# inner capital satisfied the proper-noun test, so `db` was read as a method
# name in 9 of the 20 hold-out papers.
NOT_A_SUBJECT = frozenset(
    {"db", "psnr", "ssim", "lpips", "fid", "mae", "mse", "percent", "%", "×"}
)
# Direction is the claim's conclusion about quality, not the raw movement of the
# number: "reduces error" is an improvement, "reduces PSNR" is not, and "reports
# 39.18 dB" asserts no direction at all. The old three-value scheme put
# achiev/reach/report into LEVEL, which made "improves PSNR" and "reports 30 dB"
# look like opposites (196 of 196 LEVEL claims on the hold-out were of that kind).
_IMPROVE = re.compile(
    r"\b(improv\w*|gain\w*|outperform\w*|better|surpass\w*|exceed\w*|raises?)\b", re.IGNORECASE
)
# `lowers`/`lowered` only: the adjective ("the lower layers") must not read as a
# degradation verb, which is why the pattern is not a bare `lower\w*`.
_DEGRADE = re.compile(
    r"\b(degrades?|drops?|worse|hurts?|fails? on|lowers|lowered|lowering|"
    r"underperform\w*|inferior to)\b",
    re.IGNORECASE,
)
# `outperform` contains the improvement word itself, so a negated comparison
# ("does not outperform") matched _IMPROVE and became UP. The audit's probe hit
# exactly this. Negation must be recognized before the verb it negates.
_NO_GAIN = re.compile(
    r"\b(no (?:clear |significant )?(?:gain|improvement|difference)|"
    r"fails? to improv\w*|does not improv\w*|without (?:any )?improvement|"
    r"(?:(?:does|do|did|is|are|was|were|can|could|will|would|may|might)(?:n't|\s+not)|"
    r"never|cannot|unable to|no longer)\s+"
    r"(?:clearly\s+|significantly\s+|necessarily\s+)?(?:outperform|beat|surpass|exceed|improve|gain|better|underperform|lag)\w*|"
    r"fails? to (?:outperform|beat|surpass|exceed|improve|gain)\w*|"
    r"no better than|not better than|not as (?:good|fast|accurate) as|"
    r"on par with|comparable to|"
    r"unchanged|no change|(?:stays?|remains?|leaves?) (?:the )?(?:same|unchanged))\b",
    re.IGNORECASE,
)
_ERROR_SIDE = r"(?:error|loss|noise|artifact\w*|complexity|params|parameters)"
_QUALITY_SIDE = r"(?:psnr|ssim|accuracy|performance|quality)"
_REDUCE_LOWERS_ERROR = re.compile(rf"\breduc\w*\s+(?:the\s+)?{_ERROR_SIDE}\b", re.IGNORECASE)
_REDUCE_LOWERS_QUALITY = re.compile(rf"\breduc\w*\s+(?:the\s+)?{_QUALITY_SIDE}\b", re.IGNORECASE)
_INCREASE_RAISES_QUALITY = re.compile(rf"\bincreas\w*\s+(?:the\s+)?{_QUALITY_SIDE}\b", re.IGNORECASE)
_INCREASE_RAISES_ERROR = re.compile(rf"\bincreas\w*\s+(?:the\s+)?{_ERROR_SIDE}\b", re.IGNORECASE)
# Comparative direction: "0.65 dB lower than our method" states which way quality
# moved without any verb the lists above know. "lower than" is a comparative, not
# the adjective "the lower layers" (which has no "than"). Whether lower is worse
# depends on the metric side: lower PSNR is worse, lower error is better.
_LOWER_THAN = re.compile(r"\blower\s+(?:\w+\s+){0,2}than\b", re.IGNORECASE)
_HIGHER_THAN = re.compile(r"\bhigher\s+(?:\w+\s+){0,2}than\b", re.IGNORECASE)
_WORSE_THAN = re.compile(r"\bworse than\b", re.IGNORECASE)
# "under three- and five-degradation settings" reports a setting-level score,
# not a score on the dataset named by the section. Inheriting Rain100L/SOTS
# there fabricates a same-scope pair with the per-dataset rows.
_SETTING_LEVEL = re.compile(
    r"\b(?:two|three|four|five)[-\s]degradation\s+settings?\b", re.IGNORECASE
)
_BETTER_THAN = re.compile(r"\bbetter than\b", re.IGNORECASE)
_SUPERIOR_TO = re.compile(r"\bsuperior to\b", re.IGNORECASE)
_BUCKET_DIGITS = {"PSNR": 2, "SSIM": 3, "LPIPS": 3, "FID": 1, "MAE": 2, "MSE": 2}


@dataclass(frozen=True)
class ClaimIdentity:
    """The dimension vector a merge decision is made on."""

    subject: str | None
    task: str | None
    dataset: frozenset[str]
    metric: frozenset[str]
    direction: str | None
    conditions: tuple[str, ...]
    value_bucket: tuple[str, ...]
    # Provenance, not identity: `self` was inferred from an explicit
    # self-reference ("our method") or defaulted from the surrounding scope.
    # Downstream needs the difference; the merge key must not see it.
    subject_inferred: bool = field(default=False, compare=False)
    # Provenance, not identity: which tier each kind's value came from. Excluded
    # from the key for the same reason `subject_inferred` is - it says where a
    # value came from, not what it is. S4 made this per kind because one tier for
    # the whole tuple either over- or under-claims (design §8.2).
    condition_tiers: dict[str, str] = field(default_factory=dict, compare=False)

    def key(self) -> str:
        """Stable, parseable identity string: missing fields render as empty.

        `str(None)` would put the literal "None" in the key, which is
        indistinguishable from a method actually named "None" and forces every
        reader to special-case it.
        """
        dataset = ",".join(sorted(d.lower() for d in self.dataset))
        metric = ",".join(sorted(m.lower() for m in self.metric))
        return "|".join(
            [
                self.subject or "",
                self.task or "",
                dataset,
                metric,
                self.direction or "",
                ";".join(self.conditions),
                ";".join(self.value_bucket),
            ]
        )

    def label(self) -> str:
        """Human-readable scope, shown in the memo and `claims`."""
        parts = [
            self.task,
            ", ".join(sorted(self.dataset)),
            ", ".join(sorted(self.metric)),
            self.direction,
        ]
        return " · ".join(part for part in parts if part)


def _normalise_identity_text(text: str) -> str:
    """Normalise HTML/MathML duplication before deriving identity fields.

    The display text stays untouched (it is the auditable quote), but
    "σ=25\\sigma=25" and "σ=25" must yield the same condition and the same
    identity key, otherwise P4 leaves two copies of one claim and P5 pairs
    them with each other.
    """
    text = text.replace("\\sigma", "σ").replace("\\mu", "μ")
    text = text.replace("\\times", "×")
    text = text.replace("{", "").replace("}", "")
    text = re.sub(r"(?P<num>\d+\.\d+)(?P=num)", r"\g<num>", text)
    text = re.sub(r"(?P<tok>σ=\s*\d+(?:\.\d+)?)(?P=tok)", r"\g<tok>", text)
    text = re.sub(r"(?P<tok>\d+×\d+)(?P=tok)", r"\g<tok>", text)
    return text


def _datasets_in(text: str) -> set[str]:
    """Kept as a module-local alias for callers that patch DATASETS in tests."""
    return datasets_in(text)


# Leading setup adjuncts are conditions, not the main clause's subject.
# Bound the removal to a comma-delimited phrase; unpunctuated clauses are
# deliberately left alone rather than guessing where a subject begins.
_LEADING_SETUP = re.compile(r"^\s*(?:with|using|under|on|for)\s+[^,.;!?\n]{1,100},\s+", re.I)
_ARCHITECTURE_WORDS = frozenset({"cnn", "cnns", "rnn", "rnns", "mlp", "mlps"})


def _subject(text: str) -> tuple[str | None, bool]:
    """Subject of the claim: a named method, or the sentinel `self`.

    Returns `(subject, inferred)` so callers can tell "our method" from a subject
    defaulted out of the surrounding scope.

    Two filters earn their keep on real full text: a capitalised word at the very
    start of the sentence is grammar, not a proper noun ("Motivated experiments show
    ..."), and a name may appear anywhere in the clause, not only at its start
    ("The results show that Restormer improves ...").
    """
    # Parse the predicate and subject from the main clause only; the complete
    # original text continues to supply dataset, metric and conditions.
    main_clause = _LEADING_SETUP.sub("", text, count=1)
    match = PREDICATE.search(main_clause)
    prefix = main_clause[: match.start()] if match else main_clause
    if SELF_REFERENCE.search(prefix):
        return "self", False
    dataset_words = {d.lower() for d in DATASETS}
    metric_words = {m.lower() for m in METRICS}
    sentence_start = len(prefix) - len(prefix.lstrip())
    for token_match in re.finditer(r"[A-Za-z][A-Za-z0-9\-]*", prefix):
        token = token_match.group(0)
        low = token.lower()
        if (
            low in COMMON_CAPS
            or low in dataset_words
            or low in metric_words
            or low in NOT_A_SUBJECT
            or low in _ARCHITECTURE_WORDS
        ):
            continue
        has_inner_caps = any(char.isupper() for char in token[1:])
        is_acronym = token.isupper() and len(token) >= 2
        has_digit = any(char.isdigit() for char in token)
        if main_clause == text and token_match.start() == sentence_start and not (has_inner_caps or is_acronym or has_digit):
            continue  # sentence-initial capitalisation proves nothing
        looks_named = has_inner_caps or is_acronym or has_digit or (token[0].isupper() and len(token) >= 6)
        if looks_named:
            return low, False
    return None, False


def _conditions(text: str, scope: BlockScope | None) -> tuple[tuple[str, ...], dict[str, str]]:
    """Sentence kinds win per kind; inherited kinds fill the rest, each keeping
    its own tier.

    Per kind, not per tuple: a sentence that states only a protocol must not drop
    the section's backbone, and its own tier must not leak onto the inherited
    values (design §8.2's counter-example).
    """
    own = extract_condition_map(text)
    merged: dict[str, str] = {}
    tiers: dict[str, str] = {}
    if scope is not None:
        for kind, value in scope.conditions.items():
            merged[kind] = value
            tiers[kind] = scope.condition_tiers.get(kind, "section-first-mention")
    for kind, value in own.items():
        merged[kind] = value  # a sentence value supersedes the inherited one
        tiers[kind] = "sentence"
    ordered = tuple(f"{kind}={merged[kind]}" for kind in sorted(merged))
    return ordered, tiers


def _direction(text: str) -> str | None:
    """UP / DOWN / LEVEL / None. Negation is checked first so that
    "fails to improve" is LEVEL rather than UP."""
    if _NO_GAIN.search(text):
        return "LEVEL"
    error_only = re.search(_ERROR_SIDE, text, re.IGNORECASE) and not re.search(
        _QUALITY_SIDE, text, re.IGNORECASE
    )
    lower = _LOWER_THAN.search(text)
    higher = _HIGHER_THAN.search(text)
    if _WORSE_THAN.search(text) or (lower and not error_only) or (higher and error_only):
        return "DOWN"
    if _BETTER_THAN.search(text) or _SUPERIOR_TO.search(text) or (higher and not error_only) or (lower and error_only):
        return "UP"
    if _DEGRADE.search(text) or _REDUCE_LOWERS_QUALITY.search(text) or _INCREASE_RAISES_ERROR.search(text):
        return "DOWN"
    if _IMPROVE.search(text) or _REDUCE_LOWERS_ERROR.search(text) or _INCREASE_RAISES_QUALITY.search(text):
        return "UP"
    return None


_SHORT_BENCHMARK_METRIC = re.compile(
    r"\b(?:" + "|".join(re.escape(metric) for metric in METRICS) + r")\b", re.I
)


def is_scoped_short_result(text: str) -> bool:
    """Allow concise statements without turning headings into evidence.

    Require a named method, dataset, and an explicit comparison predicate.
    Normally the sentence must name a metric. A no-gain statement may instead
    explicitly name an experimental condition; in that case it is preserved
    as evidence without inventing a metric for downstream comparisons.
    """
    if "|" in text:
        return False
    main_clause = _LEADING_SETUP.sub("", text, count=1)
    if not PREDICATE.search(main_clause) or _direction(main_clause) is None or not _datasets_in(text):
        return False
    subject, _ = _subject(text)
    if not subject or subject == "self":
        return False
    return bool(
        _SHORT_BENCHMARK_METRIC.search(text)
        or (_NO_GAIN.search(main_clause) and extract_condition_map(text))
    )


def _buckets(quantitative: list[QuantitativeEvidence]) -> tuple[str, ...]:
    # An enumerated sentence ("on A, B, C ... improvements of x, y, z dB")
    # yields one row per dataset. Collapsing them into untagged buckets would
    # say the first gain applies to every dataset, and let a per-dataset gain
    # be compared with an unscoped average gain. Tagging keeps the measure
    # distinct: `psnr_delta@rain100l` only intersects another Rain100L delta.
    row_datasets = {row.dataset.lower() for row in quantitative if row.dataset}
    multi = len(row_datasets) >= 2
    buckets = []
    for row in quantitative:
        tag = f"@{row.dataset.lower()}" if multi and row.dataset else ""
        if row.metric and row.value is not None:
            digits = _BUCKET_DIGITS.get(row.metric.upper(), 1)
            buckets.append(f"{row.metric.lower()}{tag}={round(row.value, digits)}")
        elif row.metric and row.delta is not None:
            # A delta is not an absolute score. Keeping both under `psnr=`
            # let P5 compare "improves by 0.30 dB" with "achieves 27.54 dB".
            digits = _BUCKET_DIGITS.get(row.metric.upper(), 1)
            buckets.append(f"{row.metric.lower()}_delta{tag}={round(row.delta, digits)}")
        elif row.delta is not None:
            buckets.append(f"{row.unit or 'unit'}{tag}:{round(row.delta, 2)}")
    return tuple(sorted(set(buckets)))


def extract_identity(
    text: str,
    *,
    source_version_id: str,
    scope: BlockScope | None,
    quantitative: list[QuantitativeEvidence],
    from_table: bool = False,
    local_datasets: frozenset[str] | None = None,
) -> ClaimIdentity:
    identity_text = _normalise_identity_text(text)
    datasets = _datasets_in(identity_text)
    explicit_datasets = set(datasets)
    metrics = {
        m for m in METRICS if re.search(rf"\b{m}\b", identity_text, re.IGNORECASE)
    }
    # Fold the structured facts' metric into the identity. A gain stated only as
    # "2.27 dB gain" names no metric word, so the surface scan above finds nothing
    # even though the quantitative pass attributed it to PSNR (dB is PSNR's unit).
    # Without this the claim's metric slot stays empty and P5 skips it for a
    # missing metric. Restricted to the known prose vocabulary so a table-only
    # metric label cannot leak into a prose identity.
    known_metrics = {m.upper() for m in METRICS}
    metrics |= {
        row.metric.upper()
        for row in quantitative
        if row.metric and row.metric.upper() in known_metrics
    }
    task: str | None = None
    if not datasets and local_datasets:
        datasets = set(local_datasets)
    if scope is not None:
        if not datasets:
            datasets = set(scope.datasets)
        task = scope.task
    if _SETTING_LEVEL.search(identity_text) and not explicit_datasets:
        # A setting-level number is not a dataset result. Keeping the inherited
        # dataset would make "1.08 dB under three-degradation settings" look like
        # a Rain100L row and collide with the real per-dataset gain.
        datasets = set()
    subject, inferred = _subject(identity_text)
    if subject is None and (task or datasets or metrics) and not THIRD_PARTY.search(identity_text):
        # In the paper's own evaluation prose the implicit subject is its method.
        subject = "self"
        inferred = True
    if subject == "self":
        subject = f"self@{source_version_id}"
    direction = _direction(identity_text)
    # A table row is a method plus measurements, not prose. Reading conditions
    # from it turns "Params 3.46 M" into `scale=3.46m` and would then make that
    # invented scale a reason two claims do not contradict each other.
    conditions, condition_tiers = _conditions("" if from_table else identity_text, scope)
    values = _buckets(quantitative)
    if not datasets and not metrics and not values:
        # "We propose X" names no dataset, metric or number, so its identity
        # vector alone cannot tell two such claims apart - they all key to
        # `self@sv|task|||||`. The key still has to identify the claim, and the
        # seven-segment layout is parsed positionally (an eighth segment would be
        # read as data), so the distinguishing content goes in the value slot.
        digest = hashlib.sha1(identity_text.encode("utf-8")).hexdigest()[:10]
        values = (f"text={digest}",)
    return ClaimIdentity(
        subject=subject,
        task=task,
        dataset=frozenset(datasets),
        metric=frozenset(metrics),
        direction=direction,
        conditions=conditions,
        value_bucket=values,
        subject_inferred=inferred,
        condition_tiers=condition_tiers,
    )


def mergeable(identity: ClaimIdentity) -> bool:
    """Plan §16: only merge when the scope is fully determined.

    Without this gate two sentences whose dataset could not be extracted would
    merge on `None == None`, which is exactly the "A improves image restoration"
    degeneration the plan forbids.
    """
    return bool(identity.subject and identity.dataset and identity.direction)


def may_merge(a: ClaimIdentity, b: ClaimIdentity) -> bool:
    if not (mergeable(a) and mergeable(b)):
        return False
    if a.value_bucket != b.value_bucket:
        return False  # different reported values are P5's input, not a duplicate
    return a.key() == b.key()


SPECULATION = re.compile(
    r"(we believe|believe that|suggest|hypothesiz|may |could |might |future work|"
    r"we expect|potentially|we hope|in principle|generalizes to other)",
    re.IGNORECASE,
)
VALUE_WITH_UNIT = re.compile(r"\d+(?:\.\d+)?\s?(dB|%|percent|×)\b", re.IGNORECASE)
COMPARATIVE = re.compile(r"\b(outperform\w*|better than|surpass\w*|state-of-the-art|sota)\b", re.IGNORECASE)
CONTROL = re.compile(r"\b(compared (?:with|to)|than|versus|vs\.?)\b", re.IGNORECASE)


def classify_claim(
    text: str,
    identity: ClaimIdentity,
    evidence: list[object],
    quant_by_evidence: dict[str, list[QuantitativeEvidence]],
) -> tuple[ClaimStatus, ConfidenceLabel, list[str]]:
    """(status, confidence, flags) for one claim.

    `UNSUPPORTED` means "no supporting evidence" and nothing else. A claim whose
    evidence exists but whose numbers are unstructured, out of scope, or
    unchecked stays SUPPORTED at LOW confidence with a named flag - otherwise
    "unsupported" silently degrades into a synonym for "low confidence"
    (P4 spec §8).
    """
    if SPECULATION.search(text):
        return ClaimStatus.UNSUPPORTED, ConfidenceLabel.LOW, []

    flags: list[str] = []
    has_value = bool(VALUE_WITH_UNIT.search(text))
    grounded = any(
        quant_by_evidence.get(getattr(item, "id", ""), []) for item in evidence
    )
    if has_value and not grounded:
        flags.append("quantitative_unstructured")
    if has_value and not identity.dataset and not identity.metric:
        flags.append("scope_undetermined")
    if COMPARATIVE.search(text) and not CONTROL.search(text) and not grounded:
        flags.append("comparative_unsubstantiated")
    confidence = ConfidenceLabel.LOW if flags else ConfidenceLabel.MEDIUM
    return ClaimStatus.SUPPORTED, confidence, flags
