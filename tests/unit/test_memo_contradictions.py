"""A verdict without a locatable source is not traceable, whatever its type.

COMPLEMENTARY used to be folded into a count plus five explanations: no claim
ids, no evidence locations. That breaks the same audit chain the other four
types honour, so these tests pin the uniform rendering.
"""

from __future__ import annotations

import re

from research_os.domain.enums import ClaimStatus, ConfidenceLabel, ContradictionType
from research_os.domain.models import Claim, ContradictionAssessment, Evidence
from research_os.reporting.memo import RunGraph, _render_contradictions


def _graph(*assessments: ContradictionAssessment, stats: dict | None = None) -> RunGraph:
    claims = [Claim(id=f"c{i}", text="t", status=ClaimStatus.SUPPORTED) for i in (1, 2, 3)]
    evidence = [
        Evidence(source_version_id="sv_a", text="x", section="4.1", char_start=0, char_end=80),
    ]
    return RunGraph(
        run_id="run_1",
        question_text="q",
        sources=[],
        evidence=evidence,
        claims=claims,
        supports={"c1": evidence, "c2": evidence},
        assessments=list(assessments),
        assessment_stats=stats or {},
    )


def _complementary() -> ContradictionAssessment:
    return ContradictionAssessment(
        claim_a_id="c1",
        claim_b_id="c2",
        relationship=ContradictionType.COMPLEMENTARY,
        explanation="dataset differs: sidd vs urban100",
        confidence_label=ConfidenceLabel.MEDIUM,
    )


def test_complementary_entries_show_both_claim_ids_and_locations():
    lines = _render_contradictions(_graph(_complementary()))
    start = lines.index("## Complementary findings (1)")
    end = lines.index("## Insufficient evidence (0)")
    section = "\n".join(lines[start:end])

    assert "`c1`" in section and "`c2`" in section
    assert "chars 0-80" in section
    assert "dataset differs: sidd vs urban100" in section


def test_all_skipped_pairs_do_not_claim_there_was_nothing_to_compare():
    """'Assessed 10 of 10' followed by 'No comparable claim pair' contradicts
    itself. When pairs were evaluated but all skipped, say so."""
    stats = {
        "evaluated": 10, "total_before_cap": 10, "coverage": 1.0,
        "skipped_same_value": 10, "assessments": 0,
    }
    lines = _render_contradictions(_graph(stats=stats))

    assert "No comparable claim pair in this run." not in lines
    assert any(
        "evaluated pairs were skipped" in line and "produced no judgement" in line
        for line in lines
    )


def test_an_unassessed_run_says_so_instead_of_looking_like_no_contradictions():
    lines = _render_contradictions(_graph(stats=None))

    assert any("No contradiction assessment" in line for line in lines)


def _scope_assessment(explanation: str) -> ContradictionAssessment:
    return ContradictionAssessment(
        claim_a_id="c1",
        claim_b_id="c2",
        relationship=ContradictionType.SCOPE_DIFFERENCE,
        explanation=explanation,
        confidence_label=ConfidenceLabel.MEDIUM,
    )


def test_contradiction_rendering_is_identical_for_reversed_input():
    # Insertion order is reverse lexical order (variant 25 ... variant 01), so
    # a first-20 slice picks different sets under forward vs reversed input.
    assessments = [_scope_assessment(f"variant {i:02d}") for i in range(25, 0, -1)]

    lines_fwd = _render_contradictions(_graph(*assessments))
    lines_rev = _render_contradictions(_graph(*list(reversed(assessments))))

    # The display cap must still be in place — determinism is not "drop the cap".
    assert "## Scope differences (25)" in lines_fwd
    assert "## Scope differences (25)" in lines_rev
    assert any("… 5 more" in line for line in lines_fwd)
    assert any("… 5 more" in line for line in lines_rev)

    assert lines_fwd == lines_rev


def _graph_with_supports(supports_c1: list[Evidence], assessment: ContradictionAssessment) -> RunGraph:
    claims = [
        Claim(id="c1", text="t", status=ClaimStatus.SUPPORTED),
        Claim(id="c2", text="t", status=ClaimStatus.SUPPORTED),
    ]
    return RunGraph(
        run_id="run_1",
        question_text="q",
        sources=[],
        evidence=list(supports_c1),
        claims=claims,
        supports={"c1": list(supports_c1), "c2": []},
        assessments=[assessment],
        assessment_stats={},
    )


def test_claim_location_is_stable_when_supports_are_reordered():
    ev_a = Evidence(
        source_version_id="sv_a", text="alpha chunk", section="4.1",
        char_start=0, char_end=80,
    )
    ev_b = Evidence(
        source_version_id="sv_b", text="beta chunk", section="7.2",
        char_start=120, char_end=260,
    )
    assessment = _scope_assessment("loc check")

    lines_fwd = _render_contradictions(_graph_with_supports([ev_a, ev_b], assessment))
    lines_rev = _render_contradictions(_graph_with_supports([ev_b, ev_a], assessment))

    row_fwd = next(line for line in lines_fwd if line.startswith("  - A:"))
    row_rev = next(line for line in lines_rev if line.startswith("  - A:"))
    assert row_fwd == row_rev


def test_claim_location_single_support_is_unchanged():
    ev_a = Evidence(
        source_version_id="sv_a", text="alpha chunk", section="4.1",
        char_start=0, char_end=80,
    )
    lines = _render_contradictions(_graph_with_supports([ev_a], _scope_assessment("loc check")))
    row = next(line for line in lines if line.startswith("  - A:"))
    assert row == "  - A: `c1` — sv_a · 4.1 · chars 0-80"


_TIED_ID_KEY = "restormer|image restoration|sidd|psnr|UP|backbone=cnn|psnr=39.18"
_TIED_EXPLANATION = "conditions differ: backbone=cnn;backbone=transformer"
_TIED_COUNT = 30


def _tied_graph(id_prefix: str, reverse_locations: bool) -> RunGraph:
    """30 content-identical claims, each pinned to a distinct evidence location.

    Two graphs carry the same claims text, the same pair membership and the same
    evidence locations; only the claim id scheme differs (`aaaa01..` vs
    `bbbb01..`), and in the second scheme ids are mapped to locations in the
    reverse order - the shape a same task takes on a second run, where fresh
    uuids are handed out to the same underlying claims.
    """
    evs = [
        Evidence(
            source_version_id="sv_a",
            text=f"chunk {i:02d}",
            section=f"4.{i:02d}",
            char_start=i * 10,
            char_end=i * 10 + 20,
        )
        for i in range(1, _TIED_COUNT + 1)
    ]
    claims = []
    supports: dict[str, list[Evidence]] = {}
    for i in range(1, _TIED_COUNT + 1):
        cid = f"{id_prefix}{i:02d}"
        loc_index = _TIED_COUNT - i + 1 if reverse_locations else i
        claims.append(
            Claim(id=cid, text="same sentence", status=ClaimStatus.SUPPORTED, identity_key=_TIED_ID_KEY)
        )
        supports[cid] = [evs[loc_index - 1]]

    assessments = [
        ContradictionAssessment(
            claim_a_id=f"{id_prefix}{i:02d}",
            claim_b_id=f"{id_prefix}{i + 1:02d}",
            relationship=ContradictionType.SCOPE_DIFFERENCE,
            explanation=_TIED_EXPLANATION,
            confidence_label=ConfidenceLabel.MEDIUM,
        )
        for i in range(1, _TIED_COUNT)
    ]
    return RunGraph(
        run_id="run_1",
        question_text="q",
        sources=[],
        evidence=list(evs),
        claims=claims,
        supports=supports,
        assessments=assessments,
        assessment_stats={
            "evaluated": _TIED_COUNT - 1,
            "total_before_cap": _TIED_COUNT - 1,
            "coverage": 1.0,
            "assessments": _TIED_COUNT - 1,
        },
    )


_ID_TOKEN = re.compile(r"`[^`]+`")


def _mask_claim_ids(lines: list[str]) -> list[str]:
    return [_ID_TOKEN.sub("`ID`", line) for line in lines]


def test_capped_ties_are_broken_by_location_not_by_claim_id():
    """Fully tied assessments must pick the same subset and order across runs.

    Every assessment here has the same pair content, explanation and confidence,
    so the old tiebreak that fell back to `claim_a_id`/`claim_b_id` let the
    display cap keep a uuid-selected subset: two runs with fresh uuids (here the
    reversed id scheme) rendered different memos. Masking the ids leaves the
    content/location comparison, which must come out verbatim identical.
    """
    graph_a = _tied_graph("aaaa", reverse_locations=False)
    graph_b = _tied_graph("bbbb", reverse_locations=True)

    lines_a = _mask_claim_ids(_render_contradictions(graph_a))
    lines_b = _mask_claim_ids(_render_contradictions(graph_b))

    # The cap must still be in place: determinism must not come from dropping it.
    assert any("## Scope differences (29)" in line for line in lines_a)
    assert any("## Scope differences (29)" in line for line in lines_b)
    assert any("… 9 more" in line for line in lines_a)
    assert any("… 9 more" in line for line in lines_b)

    assert lines_a == lines_b
    assert len("\n".join(lines_a)) == len("\n".join(lines_b))


_SELF_COUNT = 26  # 25 assessments, one past the 20-row display cap
_SOURCE_ID_RE = re.compile(r"sv_[0-9a-f]{12}")


def _self_subject_graph(reverse_sources: bool) -> RunGraph:
    """Two runs over the same per-document claims, with fresh source version ids.

    Claim text, evidence text, section, char offsets and pair membership are
    identical; only the source version id embedded in the claim subject
    (`self@sv_<hex>`) and on the evidence chunk is regenerated. In the second
    graph the id scheme is mapped to locations in reverse lexical order, the
    shape a fresh run takes when source versions get new uuids.
    """
    claims: list[Claim] = []
    evidence: list[Evidence] = []
    supports: dict[str, list[Evidence]] = {}
    for i in range(1, _SELF_COUNT + 1):
        pos = _SELF_COUNT - i + 1 if reverse_sources else i
        sv_id = f"sv_{pos:012x}"
        cid = f"c{i:02d}"
        ev = Evidence(
            source_version_id=sv_id,
            text=f"chunk {i:02d}",
            section=f"4.{i:02d}",
            char_start=i * 10,
            char_end=i * 10 + 20,
        )
        evidence.append(ev)
        identity_key = f"self@{sv_id}|image restoration|sidd|psnr|UP|backbone=cnn|psnr=39.18"
        claims.append(
            Claim(
                id=cid,
                text="same sentence",
                status=ClaimStatus.SUPPORTED,
                identity_key=identity_key,
            )
        )
        supports[cid] = [ev]

    assessments = [
        ContradictionAssessment(
            claim_a_id=f"c{i:02d}",
            claim_b_id=f"c{i + 1:02d}",
            relationship=ContradictionType.SCOPE_DIFFERENCE,
            explanation=_TIED_EXPLANATION,
            confidence_label=ConfidenceLabel.MEDIUM,
        )
        for i in range(1, _SELF_COUNT)
    ]
    return RunGraph(
        run_id="run_1",
        question_text="q",
        sources=[],
        evidence=evidence,
        claims=claims,
        supports=supports,
        assessments=assessments,
        assessment_stats={
            "evaluated": _SELF_COUNT - 1,
            "total_before_cap": _SELF_COUNT - 1,
            "coverage": 1.0,
            "assessments": _SELF_COUNT - 1,
        },
    )


def _mask_run_identifiers(lines: list[str]) -> list[str]:
    """Mask fresh claim ids and regenerated source version ids before compare."""
    masked: list[str] = []
    for line in lines:
        line = _ID_TOKEN.sub("`ID`", line)
        line = _SOURCE_ID_RE.sub("SV", line)
        masked.append(line)
    return masked


def test_capped_subset_is_stable_when_source_ids_are_regenerated():
    """The cap subset must not follow the per-run source hex in the claim subject.

    The subject of a per-document claim is `self@sv_<uuid-hex>`; that hex is
    minted again every run. As long as it sits in the primary sort position of
    the assessment key, two runs over identical content order the source
    clusters oppositely and the 20-row cap keeps a different boundary subset,
    leaving a different number of rendered lines.
    """
    graph_a = _self_subject_graph(reverse_sources=False)
    graph_b = _self_subject_graph(reverse_sources=True)

    lines_a = _mask_run_identifiers(_render_contradictions(graph_a))
    lines_b = _mask_run_identifiers(_render_contradictions(graph_b))

    # The cap must still be in place: determinism must not come from dropping it.
    assert any("## Scope differences (25)" in line for line in lines_a)
    assert any("## Scope differences (25)" in line for line in lines_b)
    assert any("… 5 more" in line for line in lines_a)
    assert any("… 5 more" in line for line in lines_b)

    assert lines_a == lines_b
    assert len("\n".join(lines_a)) == len("\n".join(lines_b))

def test_average_scope_verdicts_are_summarised_before_the_list():
    """A block of 'average over tasks' verdicts is one scope fact repeated, not a
    list of findings. The section says how many before listing them, so volume is
    not mistaken for evidence."""
    averaged = ContradictionAssessment(
        claim_a_id="c1",
        claim_b_id="c2",
        relationship=ContradictionType.SCOPE_DIFFERENCE,
        explanation="side A reports an average over tasks/settings, not a single benchmark",
        confidence_label=ConfidenceLabel.MEDIUM,
    )
    real = ContradictionAssessment(
        claim_a_id="c1",
        claim_b_id="c3",
        relationship=ContradictionType.SCOPE_DIFFERENCE,
        explanation="dataset differs: sidd vs urban100",
        confidence_label=ConfidenceLabel.MEDIUM,
    )

    lines = _render_contradictions(_graph(averaged, real))
    start = lines.index("## Scope differences (2)")
    end = lines.index("## Insufficient evidence (0)")
    section = "\n".join(lines[start:end])

    assert "1 of 2 pair(s) differ only because one side reports an average" in section
    # both are still listed with their locations
    assert "dataset differs: sidd vs urban100" in section
    assert "`c3`" in section
