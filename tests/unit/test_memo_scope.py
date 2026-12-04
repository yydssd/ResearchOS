"""The scope paragraph is a function of two fact dicts, so these tests need no
database: build the graph, read the memo.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 5).
"""

from types import SimpleNamespace

from research_os.domain.enums import SourceType
from research_os.reporting.memo import RunGraph, render_memo


def _graph(discovery: dict, fetch: dict) -> RunGraph:
    return RunGraph(
        run_id="r1",
        question_text="Does spatial conditioning help?",
        sources=[],
        evidence=[],
        claims=[],
        discovery_stats=discovery,
        fetch_stats=fetch,
    )


LIVE = {
    "providers": ["arxiv"],
    "queries": ["spatial conditioning", "degradation guidance"],
    "candidates": 12,
    "works": 9,
    "verified": 7,
    "unverified": 2,
}


def test_a_live_run_states_what_it_actually_did():
    """The memo used to print 'No live search was performed' unconditionally.
    After P2 that sentence is false for live runs and must be derived."""
    memo = render_memo(_graph(LIVE, {"fetched": 3, "failed": 1}))
    assert "No live search was performed" not in memo
    assert "arxiv" in memo
    assert "12 candidates" in memo
    assert "3 full text(s) were fetched and read" in memo
    assert "1 could not be read" in memo


def test_a_local_run_still_says_no_live_search():
    """The same sentence is the truth for a local run. Branching on the event,
    not deleting the line, is what keeps both honest."""
    memo = render_memo(_graph({}, {"fetched": 0, "failed": 0}))
    assert "No live search was performed" in memo
    # A local run picks nothing, so it must not describe a selection rule it did
    # not follow.
    assert "most-readable-first" not in memo


def test_the_scope_says_how_sources_were_chosen():
    """'33 verified, 1 read' is only useful if the reader can tell how that one
    was picked."""
    memo = render_memo(_graph(LIVE, {"fetched": 1, "failed": 0}))
    assert "most-readable-first" in memo
    assert "publisher tier, year, and arXiv id / DOI / URL" in memo


def test_the_gaps_section_no_longer_promises_future_weeks():
    assert "planned for Weeks 2–4" not in render_memo(_graph({}, {"fetched": 0, "failed": 0}))


def test_a_live_run_does_not_call_every_verified_source_read():
    """Discovery verified 33 sources and one was read. Saying '33 local sources'
    would claim work the run did not do."""
    graph = _graph(LIVE, {"fetched": 1, "failed": 0})
    # Real SourceVersion objects would need a session; the Sources section only
    # reads these four attributes, so a stand-in is enough to test the count.
    graph.sources = [
        SimpleNamespace(
            id=f"sv{i}",
            title="t",
            source_type=SourceType.WEB,
            local_path=None,
            url="u",
            verified=True,
        )
        for i in range(33)
    ]
    memo = render_memo(graph)
    assert "33 candidate source(s) (33 metadata-verified), of which 1 was read in full" in memo
    assert "33 verified source(s)" not in memo
    assert "33 local source(s)" not in memo
