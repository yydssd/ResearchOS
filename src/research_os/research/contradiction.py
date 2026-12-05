"""Pairwise contradiction assessment over claim identity (P5 spec §4-§5).

Why the pairing key is subject+task and not dataset: the plan's own example -
"spatial conditioning helps on Rain100H with a Transformer" versus "no gain on
SIDD with a CNN" - sits on two different datasets. Requiring a dataset overlap
would make the example unpairable, and the expected answer (SCOPE_DIFFERENCE)
unreachable.

Why self subjects pair only inside one document: two papers' "our method" are
different methods; comparing them would invent a shared object that does not
exist.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
import re
from typing import Protocol

from research_os.domain.enums import ClaimStatus, ConfidenceLabel, ContradictionType
from research_os.domain.models import Claim, ContradictionAssessment

MAX_PAIRS = 50_000


@dataclass
class PairingStats:
    """Everything a reader needs to tell 'no contradiction' from 'not compared'."""

    total_before_cap: int = 0
    evaluated: int = 0
    skipped_missing_dataset: int = 0
    skipped_missing_metric: int = 0
    skipped_missing_scope: int = 0  # neither dataset nor metric on both sides
    skipped_aggregate: int = 0  # an average over tasks/settings, not a benchmark
    skipped_self_prefilter: int = 0
    skipped_non_result: int = 0  # meta/method sentence, no direction and no value
    skipped_same_value: int = 0  # P4 should have merged these; a hit is a defect
    failed_pairs: int = 0  # assess_pair raised; distinct from any scope skip
    failed_by_error: dict[str, int] = field(default_factory=dict)  # error type -> count
    first_failure: str | None = None  # enough context to start debugging
    skipped_cap: int = 0
    emitted_by_type: dict[str, int] = field(default_factory=dict)

    @property
    def judged(self) -> int:
        """Pairs the assessor did not raise on.

        Scope skips are included: this subtracts only pairs that failed, and is
        the denominator behind `coverage`. A pair skipped for a missing dataset
        was still attempted and still cannot produce a comparison, which is what
        coverage measures.
        """
        return max(self.evaluated - self.failed_pairs, 0)

    @property
    def coverage(self) -> float:
        return self.judged / self.total_before_cap if self.total_before_cap else 0.0

    @property
    def emitted(self) -> int:
        """Pairs that actually produced a relation (a row in the memo).

        Distinct from `judged`, which only subtracts raised pairs and still
        counts a pair skipped for a missing dataset as "judged". A reader who
        sees `coverage 100%` next to zero emitted relations is being told the
        run compared everything when it compared nothing; this is the honest
        numerator behind the judgment rate.
        """
        return sum(self.emitted_by_type.values())

    @property
    def judgment_rate(self) -> float:
        return self.emitted / self.total_before_cap if self.total_before_cap else 0.0


def _parts(claim: Claim) -> list[str]:
    return (claim.identity_key or "").split("|")


def _claim_order_key(claim: Claim) -> tuple:
    """Canonical A/B orientation key for a claim, content first, id last.

    The endpoint slots a pair is stored in are a content property, not an
    arrival-order property: the same two claims assessed in either call order
    must land in the same slots, otherwise side-bound copy ("dataset differs:
    X vs Y", "direction not stated on side A") mirrors between runs and the
    memo is not reproducible. The per-round claim id appears only as the final
    tiebreak, so it acts solely when two claims carry identical content.
    """
    return (
        claim.identity_key or "",
        claim.scope or "",
        tuple(claim.conditions),
        claim.text,
        claim.id,
    )


def _subject(claim: Claim) -> str | None:
    parts = _parts(claim)
    return (parts[0] or None) if len(parts) >= 7 else None


def _task(claim: Claim) -> str | None:
    parts = _parts(claim)
    return (parts[1] or None) if len(parts) >= 7 else None


def _datasets(claim: Claim) -> frozenset[str]:
    parts = _parts(claim)
    return frozenset(filter(None, parts[2].split(","))) if len(parts) >= 7 else frozenset()


def _aggregate(claim: Claim) -> bool:
    """The claim reports a mean over tasks/settings, not one benchmark.

    The identity key carries the condition segment positionally, so it is the
    authoritative source; `claim.conditions` is checked too because a Claim built
    by a test or an importer may carry the flags without a key.
    """
    parts = _parts(claim)
    if len(parts) >= 7 and "aggregate=mean" in parts[5].split(";"):
        return True
    return any(item == "aggregate=mean" for item in (claim.conditions or ()))


def _metrics(claim: Claim) -> frozenset[str]:
    parts = _parts(claim)
    return frozenset(filter(None, parts[3].split(","))) if len(parts) >= 7 else frozenset()


def pair_candidates(claims: list[Claim]) -> tuple[list[tuple[Claim, Claim]], PairingStats]:
    """All comparable pairs, deterministically ordered, capped at MAX_PAIRS."""
    stats = PairingStats()
    groups: dict[tuple[str, str], list[Claim]] = {}
    for claim in claims:
        if claim.status != ClaimStatus.SUPPORTED or not claim.identity_key:
            continue
        subject, task = _subject(claim), _task(claim)
        if not subject or not task:
            continue
        groups.setdefault((task, subject), []).append(claim)

    pairs: list[tuple[Claim, Claim]] = []
    for (_, subject), group in sorted(groups.items()):
        group = sorted(group, key=lambda c: c.id)
        for a, b in combinations(group, 2):
            # Same scope gate the assessor uses, including the aggregate case: an
            # average over tasks has no dataset by design, so requiring one here
            # made the verdict depend on whether the sentence happened to name the
            # method (`adair` passes, `self@...` is dropped).
            if subject.startswith("self@") and not (
                _metrics(a) and _metrics(b)
                and (_datasets(a) or _aggregate(a))
                and (_datasets(b) or _aggregate(b))
            ):
                # An average over tasks carries no dataset by design. Counting it
                # in the generic "self pair" bucket hides the reason it was not
                # compared; the reader is told the dataset was missing instead.
                if _aggregate(a) or _aggregate(b):
                    stats.skipped_aggregate += 1
                else:
                    stats.skipped_self_prefilter += 1
                continue
            if not (_is_result_claim(a) and _is_result_claim(b)):
                stats.skipped_non_result += 1
                continue
            pairs.append((a, b))

    stats.total_before_cap = len(pairs)
    if len(pairs) > MAX_PAIRS:
        stats.skipped_cap = len(pairs) - MAX_PAIRS
        pairs = pairs[:MAX_PAIRS]
    stats.evaluated = len(pairs)
    return pairs, stats


def _directions(claim: Claim) -> str | None:
    parts = _parts(claim)
    return (parts[4] or None) if len(parts) >= 7 else None


def _conditions(claim: Claim) -> tuple[str, ...]:
    parts = _parts(claim)
    return tuple(filter(None, parts[5].split(";"))) if len(parts) >= 7 else ()


def _condition_tiers(claim: Claim) -> dict[str, str]:
    """kind -> tier, read from the per-kind flags (ADR-036).

    A row written before S4 carries `conditions_from=<tier>` and no per-kind
    flags; it reads as "no confirmed kinds", which is the safe direction - an old
    measurement row must not license a TRUE_CONTRADICTION it never supported.
    """
    tiers: dict[str, str] = {}
    for item in claim.conditions:
        if item.startswith("condition_tier="):
            kind, _, tier = item.split("=", 1)[1].partition(":")
            if kind and tier:
                tiers[kind] = tier
    return tiers


def _kinds(claim: Claim) -> set[str]:
    return {item.split("=", 1)[0] for item in _conditions(claim)}


def _buckets(claim: Claim) -> tuple[str, ...]:
    parts = _parts(claim)
    return tuple(filter(None, parts[6].split(";"))) if len(parts) >= 7 else ()


def _bucket_keys(buckets: tuple[str, ...]) -> set[str]:
    """The measure each value belongs to (`psnr`, `psnr_delta`, `dB`).

    `psnr=27.54` and `psnr_delta=0.30` are not two readings of one quantity:
    one is an absolute score, the other a gain. Comparing them produces a
    false experimental incompatibility.

    A bucket can carry the dataset it belongs to (`psnr_delta@csd=0.87`) when
    the sentence listed one value per benchmark. The dataset is already compared
    at the set level before any value logic runs, so the suffix is dropped here;
    keeping it made a tagged value incomparable with an untagged one on the very
    same dataset.
    """
    return {item.split("=", 1)[0].split("@", 1)[0] for item in buckets if "=" in item}


_META_CLAIM = re.compile(
    r"^\s*(?:in tables?|table\s+\d|this table|the table|we report|we use|we adopt|we propose)\b"
    r"|are highlighted|see table",
    re.IGNORECASE,
)
_RANKING = re.compile(
    r"\b(?:best|highest|second-best|near-best|top-\d+|rank(?:ed|ing)?)\b", re.IGNORECASE
)
# A demonstrative ablation anaphora ("This strategy provides PSNR of 30.59 ...",
# "This ablation result ... shows a drop from 30.52 to 29.29") refers to an arm
# named in a previous sentence. Coreference is out of scope, so the referent is
# unresolved: two such sentences cannot be confirmed to describe the same arm,
# and a same-scope value conflict between them is not justified. This is the
# "a missing condition is never read as an agreeing one" rule applied to the arm.
# Method prose ("This design leverages ...") carries no value bucket and never
# reaches the conflict branches, so the guard only fires on ablation results.
_ABLATION_ANAPHORA = re.compile(
    r"^\s*This\s+(?:ablation|strategy|variant|result|design|approach|configuration)\b",
    re.IGNORECASE,
)


def _unresolved_arm(claim: Claim) -> bool:
    return bool(_ABLATION_ANAPHORA.search(claim.text))


def _is_result_claim(claim: Claim) -> bool:
    """A result sentence states a direction, a number or a ranking.

    `In tables, the best scores ... are highlighted` and `We report PSNR on
    ...` are meta/method sentences. They have neither a direction nor a value,
    but can inherit a dataset from the section scope and then pair with a real
    result, producing a scope difference no reader would call a finding.
    A ranking ("achieves the highest PSNR") is a result even without a number.
    """
    if _META_CLAIM.search(claim.text):
        return False
    return (
        _directions(claim) is not None
        or any(not bucket.startswith("text=") for bucket in _buckets(claim))
        or bool(_RANKING.search(claim.text))
    )


OPPOSITE = {("UP", "LEVEL"), ("LEVEL", "UP"), ("UP", "DOWN"), ("DOWN", "UP"), ("DOWN", "LEVEL"), ("LEVEL", "DOWN")}

# Provenance tiers that actually prove a claim used the setup it names (HD-014).
# Anything else - including a missing tag - is not evidence of a shared setup.
_CONFIRMED_TIERS = frozenset({"sentence", "heading"})


def _assessment(a: Claim, b: Claim, relation: ContradictionType, explanation: str, confidence: ConfidenceLabel):
    return ContradictionAssessment(
        claim_a_id=a.id,
        claim_b_id=b.id,
        relationship=relation,
        explanation=explanation,
        confidence_label=confidence,
    )


def assess_pair(a: Claim, b: Claim) -> ContradictionAssessment | None:
    """Ordered cascade; first match wins. Returns None when the pair is skipped.

    The order is the plan's "default must not be TRUE_CONTRADICTION" made
    executable: dataset and conditions are facts, an opposite direction is only a
    surface clash, and a missing condition is never read as an agreeing one.
    """
    # Canonicalize orientation before the cascade: content decides which claim
    # occupies slot A, not the order the pair arrived in. The same pair assessed
    # the other way around then stores the same A/B ids and the same side-bound
    # explanation. `pair_candidates` keeps its own id-ordered enumeration; this
    # only fixes the slot assignment inside one assessment.
    a, b = sorted((a, b), key=_claim_order_key)
    datasets_a, datasets_b = _datasets(a), _datasets(b)
    # Curated names keep their display case ("SIDD") while a harvested "… datasets"
    # list keeps the authors' spelling lowercased, so compare without case.
    dataset_keys_a = frozenset(name.lower() for name in datasets_a)
    dataset_keys_b = frozenset(name.lower() for name in datasets_b)
    metrics_a, metrics_b = _metrics(a), _metrics(b)
    aggregate_a, aggregate_b = _aggregate(a), _aggregate(b)
    # An average over tasks/settings has no benchmark by design, so it is the one
    # case where "no dataset" is not a missing fact. Requiring a dataset on both
    # sides dropped these pairs silently; requiring a *scope* on both sides keeps
    # them and lets the aggregate branch below say why they are not comparable.
    if not metrics_a or not metrics_b:
        return None
    if not (datasets_a or aggregate_a) or not (datasets_b or aggregate_b):
        return None

    direction_a, direction_b = _directions(a), _directions(b)
    same_direction = direction_a is not None and direction_a == direction_b

    if aggregate_a or aggregate_b:
        # An average over tasks/settings is not a benchmark. The averaging set is
        # not parsed, so two averages cannot be confirmed to cover the same tasks,
        # and an average cannot be confirmed to describe one dataset's split.
        # On both ends this stays a scope difference - never a value conflict and
        # never a true contradiction.
        side = "A" if aggregate_a else "B"
        return _assessment(
            a, b, ContradictionType.SCOPE_DIFFERENCE,
            f"side {side} reports an average over tasks/settings, not a single benchmark",
            ConfidenceLabel.MEDIUM,
        )

    if dataset_keys_a != dataset_keys_b:
        relation = ContradictionType.COMPLEMENTARY if same_direction else ContradictionType.SCOPE_DIFFERENCE
        return _assessment(
            a, b, relation,
            f"dataset differs: {','.join(sorted(datasets_a))} vs {','.join(sorted(datasets_b))}",
            ConfidenceLabel.MEDIUM,
        )

    conditions_a, conditions_b = _conditions(a), _conditions(b)
    if conditions_a and conditions_b and conditions_a != conditions_b:
        relation = ContradictionType.COMPLEMENTARY if same_direction else ContradictionType.SCOPE_DIFFERENCE
        return _assessment(
            a, b, relation,
            f"conditions differ: {';'.join(conditions_a)} vs {';'.join(conditions_b)}",
            ConfidenceLabel.MEDIUM,
        )

    if not (metrics_a & metrics_b):
        # The plan lists "metric has no overlap" under EXPERIMENTAL_INCOMPATIBILITY,
        # but that label says the two sides report different values under a setup
        # that cannot be confirmed. With no value on one side ("In terms of SSIM,
        # DVANet also achieves the best or near-best performance") there is nothing
        # to be incompatible with, so it stays insufficient.
        if not _buckets(a) or not _buckets(b):
            missing = "A" if not _buckets(a) else "B"
            return _assessment(
                a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
                f"metrics do not overlap ({','.join(sorted(metrics_a))} vs "
                f"{','.join(sorted(metrics_b))}) and side {missing} reports no value",
                ConfidenceLabel.LOW,
            )
        return _assessment(
            a, b, ContradictionType.EXPERIMENTAL_INCOMPATIBILITY,
            f"metric has no overlap: {','.join(sorted(metrics_a))} vs {','.join(sorted(metrics_b))}",
            ConfidenceLabel.MEDIUM,
        )

    if not conditions_a or not conditions_b:
        return _assessment(
            a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
            "conditions not extracted on at least one side; setup cannot be confirmed",
            ConfidenceLabel.LOW,
        )

    buckets_a, buckets_b = _buckets(a), _buckets(b)
    if direction_a is None or direction_b is None:
        if (
            buckets_a
            and buckets_b
            and buckets_a != buckets_b
            and _bucket_keys(buckets_a) & _bucket_keys(buckets_b)
            and (direction_a is not None or direction_b is not None)
        ):
            # Both sides report comparable values in the same scope. One side
            # may describe a ranking ("remains competitive") instead of a
            # direction, but 21.58 vs 20.71 dB on the same dataset is still a
            # value conflict, not "insufficient".
            return _assessment(
                a, b, ContradictionType.EXPERIMENTAL_INCOMPATIBILITY,
                f"same scope, reported values differ: {';'.join(buckets_a)} vs {';'.join(buckets_b)}; "
                "one side states no direction",
                ConfidenceLabel.MEDIUM,
            )
        missing = "A" if direction_a is None else "B"
        return _assessment(
            a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
            f"direction not stated on side {missing}",
            ConfidenceLabel.LOW,
        )

    if (direction_a, direction_b) in OPPOSITE:
        shared = _kinds(a) & _kinds(b)
        tiers_a, tiers_b = _condition_tiers(a), _condition_tiers(b)
        unconfirmed = [
            kind
            for kind in sorted(shared)
            if tiers_a.get(kind) not in _CONFIRMED_TIERS or tiers_b.get(kind) not in _CONFIRMED_TIERS
        ]
        if not shared or unconfirmed:
            reason = (
                "no condition kind is shared, so the setup cannot be the same one"
                if not shared
                else f"kind(s) {', '.join(unconfirmed)} not confirmed on both sides"
            )
            return _assessment(
                a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
                f"opposite direction, but {reason}",
                ConfidenceLabel.LOW,
            )
        if _unresolved_arm(a) or _unresolved_arm(b):
            side = "A" if _unresolved_arm(a) else "B"
            return _assessment(
                a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
                f"opposite direction, but side {side} is an ablation variant whose arm "
                "referent is not resolved; cannot confirm the same arm",
                ConfidenceLabel.LOW,
            )
        return _assessment(
            a, b, ContradictionType.TRUE_CONTRADICTION,
            f"same scope, opposite direction: {direction_a} vs {direction_b}",
            ConfidenceLabel.DISPUTED,
        )

    if buckets_a and buckets_b and buckets_a != buckets_b:
        if _bucket_keys(buckets_a) & _bucket_keys(buckets_b):
            if _unresolved_arm(a) or _unresolved_arm(b):
                side = "A" if _unresolved_arm(a) else "B"
                return _assessment(
                    a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
                    f"same-scope values differ, but side {side} is an ablation variant "
                    "whose arm referent is not resolved; cannot confirm the same arm",
                    ConfidenceLabel.LOW,
                )
            return _assessment(
                a, b, ContradictionType.EXPERIMENTAL_INCOMPATIBILITY,
                f"same scope, same direction, different values: {';'.join(buckets_a)} vs {';'.join(buckets_b)}",
                ConfidenceLabel.MEDIUM,
            )
        return _assessment(
            a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
            f"reported values use different measures: {';'.join(buckets_a)} vs {';'.join(buckets_b)}",
            ConfidenceLabel.LOW,
        )

    if not buckets_a or not buckets_b:
        # Spec §5 row 9: one side reporting no value cannot corroborate a
        # same-direction claim, so the pair is left unjudged rather than skipped.
        missing_values = "A" if not buckets_a else "B"
        return _assessment(
            a, b, ContradictionType.INSUFFICIENT_EVIDENCE,
            f"same direction, value not reported on side {missing_values}",
            ConfidenceLabel.LOW,
        )

    return None


class ContradictionAssessor(Protocol):
    """Same shape as ClaimBuilder/EvidenceExtractor so P8 can swap in an LLM
    assessor without touching the supervisor."""

    def assess(self, claims: list[Claim]) -> tuple[list[ContradictionAssessment], PairingStats]: ...


class HeuristicContradictionAssessor:
    """Deterministic pairing plus the cascade. No LLM, no randomness."""

    def assess(self, claims: list[Claim]) -> tuple[list[ContradictionAssessment], PairingStats]:
        pairs, stats = pair_candidates(claims)
        assessments: list[ContradictionAssessment] = []
        for a, b in pairs:
            try:
                result = assess_pair(a, b)
            except Exception as exc:  # boundary: one bad pair must not stop the batch
                # Logging does not exist in this repo, so the event is the only
                # observation channel: keep the error type and one concrete pair.
                stats.failed_pairs += 1
                name = type(exc).__name__
                stats.failed_by_error[name] = stats.failed_by_error.get(name, 0) + 1
                if stats.first_failure is None:
                    detail = str(exc)
                    stats.first_failure = (
                        f"{name}: {detail[:500]}{'…' if len(detail) > 500 else ''}"
                        f" [{a.id} vs {b.id}]"
                    )
                continue
            if result is None:
                if _datasets(a) and _datasets(b) and _metrics(a) and _metrics(b):
                    # With a dataset and a metric on both sides, same direction
                    # and the same value is the only silent path left: P4 was
                    # supposed to merge that pair, so a hit is a defect and is
                    # counted rather than hidden.
                    stats.skipped_same_value += 1
                    continue
                # Attribute the skip to what is actually missing. Counting every
                # pair that lacks a dataset as `skipped_missing_dataset` folded
                # three different situations into one number: a stated metric
                # with no benchmark, a stated benchmark with no metric, and a
                # pair that states neither. The last is not a comparison at all.
                has_dataset = bool(_datasets(a) and _datasets(b))
                has_metric = bool(_metrics(a) and _metrics(b))
                if _aggregate(a) or _aggregate(b):
                    stats.skipped_aggregate += 1
                elif not has_dataset and not has_metric:
                    stats.skipped_missing_scope += 1
                elif not has_dataset:
                    stats.skipped_missing_dataset += 1
                else:
                    stats.skipped_missing_metric += 1
                continue
            assessments.append(result)
            stats.emitted_by_type[result.relationship.value] = (
                stats.emitted_by_type.get(result.relationship.value, 0) + 1
            )
        # `evaluated` is already set by pair_candidates; re-assigning here would
        # be a dead store that silently hides a future divergence.
        return assessments, stats
