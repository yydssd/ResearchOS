"""Reproduce the P5 numbers in docs/evaluation/2026-11-13-p5-contradiction.md.

The report's section 3 figures used to come from an ad-hoc probe that was never
committed, so "20 papers ran through P5" could not be verified by anyone else.
This script is that missing evidence: it rebuilds claims from the cached pages,
runs the same assessor the supervisor uses, and prints every counter the report
transcribes. No network access; `.holdout_cache/` is gitignored and re-fetchable.

    python scripts/holdout_contradiction_quality.py
    python scripts/holdout_contradiction_quality.py --ids-file docs/evaluation/holdout-ids-2026-11-12.txt
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from research_os.documents.chunks import chunk_pages
from research_os.documents.html import load_html
from research_os.research.claim_builder import HeuristicClaimBuilder
from research_os.research.contradiction import HeuristicContradictionAssessor
from research_os.research.evidence_extractor import HeuristicEvidenceExtractor
from research_os.research.quantitative import HeuristicQuantitativeExtractor

CACHE = Path(".holdout_cache")
DEFAULT_IDS = Path("docs/evaluation/holdout-ids-2026-11-12.txt")


def _ids(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _tiers(claim) -> set[str]:
    """Every kind's tier, read off the per-kind flags (S4).

    One claim can now carry several tiers (an inherited backbone beside a
    sentence-stated protocol), so the report counts the union of both sides'
    tiers - a single value would silently drop most inherited pairs.
    """
    return {
        item.split("=", 1)[1].split(":", 1)[1]
        for item in claim.conditions
        if item.startswith("condition_tier=")
    }


def _reason_bucket(explanation: str) -> str:
    """One label per assessment reason, for the 'why' table.

    Kept next to the script rather than in the assessor: the strings are part of
    the explanation contract the panel quotes, and the buckets exist to show which
    branch consumed the pair, not to re-judge it.
    """
    if explanation.startswith("opposite direction, but"):
        if "no condition kind is shared" in explanation:
            return "opposite: no shared kind"
        if "not confirmed" in explanation:
            return "opposite: kind not confirmed"
        return "opposite: unresolved arm"
    if explanation.startswith("direction not stated"):
        return "direction not stated"
    if explanation.startswith("same scope, reported values differ"):
        return "value conflict, no direction"
    if explanation.startswith("same scope, same direction, different values"):
        return "same direction, different values"
    if explanation.startswith("same-scope values differ"):
        return "value conflict, unresolved arm"
    if explanation.startswith("dataset differs"):
        return "dataset differs"
    if explanation.startswith("conditions differ"):
        return "conditions differ"
    if explanation.startswith("metrics do not overlap"):
        return "metric no overlap, no value"
    if explanation.startswith("metric has no overlap"):
        return "metric no overlap, both valued"
    if explanation.startswith("reported values use different measures"):
        return "measure mismatch"
    if "average over tasks/settings" in explanation:
        return "aggregate scope"
    return "other"


def _comparability(claims, paper_of: dict[str, str]) -> dict[str, int]:
    """The comparison material behind the assessments.

    `TRUE_CONTRADICTION` needs two claims about the *same* method on the *same*
    benchmark. These three numbers say whether the corpus can offer that at all:
    cells shared by several subjects (comparison exists), method names carried by
    two papers with a value (two independent readings exist), and DOWN claims with
    no dataset (they can never be paired).

    `paper_of` is needed because a claim carries no source field: the same subject
    string in two papers is exactly the case we are counting, so it must be tagged
    at build time rather than inferred from the identity key.
    """
    subjects: dict[tuple[str, str, str], set[str]] = {}
    methods: dict[tuple[str, str, str, str], set[str]] = {}
    named_scoped: set[str] = set()
    down_without_dataset = 0
    for claim in claims:
        parts = (claim.identity_key or "").split("|")
        if len(parts) < 7:
            continue
        subject, task, datasets, metrics, direction, _, buckets = parts[:7]
        if direction == "DOWN" and not datasets:
            down_without_dataset += 1
        if not datasets or not metrics or direction not in ("UP", "DOWN"):
            continue
        if subject and not subject.startswith("self"):
            named_scoped.add(subject)
        for dataset in datasets.split(","):
            for metric in metrics.split(","):
                subjects.setdefault((task, dataset, metric), set()).add(subject or "?")
                if subject and not subject.startswith("self") and buckets:
                    methods.setdefault((subject, task, dataset, metric), set()).add(
                        paper_of.get(claim.id, "?")
                    )
    cross_cells = sum(1 for names in subjects.values() if len(names) >= 2)
    repeated = sum(1 for papers in methods.values() if len(papers) >= 2)
    return {
        "cross_subject_cells": cross_cells,
        "named_scoped_subjects": len(named_scoped),
        "methods_in_two_papers": repeated,
        "down_without_dataset": down_without_dataset,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ids-file", type=Path, default=DEFAULT_IDS)
    args = parser.parse_args()

    claims = []
    paper_of: dict[str, str] = {}
    chunks_total = evidence_total = 0
    for arxiv_id in _ids(args.ids_file):
        path = CACHE / f"{arxiv_id}.html"
        chunks = chunk_pages(load_html(path), f"sv_{arxiv_id}")
        evidence = HeuristicEvidenceExtractor().extract(chunks)
        quantitative = HeuristicQuantitativeExtractor().extract(evidence)
        built, _ = HeuristicClaimBuilder().build(
            evidence, quantitative=quantitative, chunks=chunks
        )
        claims.extend(built)
        for claim in built:
            paper_of[claim.id] = arxiv_id
        chunks_total += len(chunks)
        evidence_total += len(evidence)

    supported = [c for c in claims if c.status.value == "SUPPORTED"]
    directions = Counter((c.identity_key or "").split("|")[4] or "None" for c in supported)
    mergeable = sum(
        1 for c in supported
        if (c.identity_key or "").split("|")[0]
        and (c.identity_key or "").split("|")[2]
        and (c.identity_key or "").split("|")[4]
    )

    assessments, stats = HeuristicContradictionAssessor().assess(claims)
    tiers_by_id = {c.id: _tiers(c) for c in claims}
    tiers = Counter()
    for item in assessments:
        pair = tiers_by_id.get(item.claim_a_id, set()) | tiers_by_id.get(item.claim_b_id, set())
        if "section-first-mention" in pair:
            tiers["either_side_first_mention"] += 1
        elif pair & {"heading"}:
            tiers["heading_involved"] += 1
        else:
            tiers["sentence_or_unspecified"] += 1

    print("=== inputs ===")
    print(f"papers                    {len(_ids(args.ids_file))}")
    print(f"chunks                    {chunks_total}")
    print(f"evidence                  {evidence_total}")
    print(f"claims                    {len(claims)} (supported {len(supported)})")
    print(f"claims with a dataset     {sum(1 for c in supported if (c.identity_key or '').split('|')[2])}")
    print(f"claims with a metric      {sum(1 for c in supported if (c.identity_key or '').split('|')[3])}")
    print(f"merge gate satisfied      {mergeable}/{len(supported)}")
    print("\n=== directions (supported) ===")
    for name in ("UP", "None", "DOWN", "LEVEL"):
        print(f"  {name:<6} {directions[name]:>5} ({directions[name]/len(supported):.1%})")
    print(f"non-negative (UP+None)    {directions['UP'] + directions['None']} "
          f"({(directions['UP'] + directions['None'])/len(supported):.1%})")

    print("\n=== pairing ===")
    print(f"total_before_cap          {stats.total_before_cap}")
    print(f"evaluated                 {stats.evaluated}")
    print(f"coverage                  {stats.coverage:.1%}")
    print(f"skipped_missing_dataset   {stats.skipped_missing_dataset}")
    print(f"skipped_missing_metric    {stats.skipped_missing_metric}")
    print(f"skipped_missing_scope     {stats.skipped_missing_scope}")
    print(f"skipped_aggregate         {stats.skipped_aggregate}")
    print(f"skipped_non_result        {stats.skipped_non_result}")
    print(f"skipped_self_prefilter    {stats.skipped_self_prefilter}")
    print(f"skipped_same_value        {stats.skipped_same_value}")
    print(f"skipped_cap               {stats.skipped_cap}")
    print(f"assessments               {len(assessments)}")
    print("by type:")
    for name, count in sorted(stats.emitted_by_type.items(), key=lambda kv: -kv[1]):
        print(f"  {name:<32} {count}")

    # Why each pair got its label. A pair can only reach TRUE_CONTRADICTION through
    # the "opposite direction" branch, so the first line here is the upper bound on
    # recall: zero means no amount of condition work can produce a TRUE verdict on
    # this corpus.
    print("\n=== why each assessment has its label ===")
    reasons = Counter(_reason_bucket(item.explanation) for item in assessments)
    for name, count in reasons.most_common():
        print(f"  {name:<36} {count}")
    down = [c for c in supported if (c.identity_key or "").split("|")[4] == "DOWN"]
    down_scoped = [
        c for c in down
        if (c.identity_key or "").split("|")[2] and (c.identity_key or "").split("|")[3]
    ]
    print(
        f"DOWN claims               {len(down)} "
        f"(with dataset+metric {len(down_scoped)})"
    )
    comparability = _comparability(supported, paper_of)
    print("\n=== comparability ===")
    print(
        "cells where >=2 subjects report the same task/dataset/metric "
        f"{comparability['cross_subject_cells']}"
    )
    print(
        "named subjects with dataset+metric                            "
        f"{comparability['named_scoped_subjects']}"
    )
    print(
        "  ... of them named in >=2 papers                             "
        f"{comparability['methods_in_two_papers']}"
    )
    print(
        "DOWN claims without a dataset                                   "
        f"{comparability['down_without_dataset']}"
    )
    print("\n=== condition provenance of assessed pairs ===")
    for name, count in tiers.most_common():
        print(f"  {name:<32} {count}")
    downgraded = sum(
        1 for a in assessments
        if "provenance" in a.explanation or "inherited" in a.explanation
    )
    print(f"D13 downgrades            {downgraded}")


if __name__ == "__main__":
    main()
