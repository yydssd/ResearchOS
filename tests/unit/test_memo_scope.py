"""The scope paragraph is a function of two fact dicts, so these tests need no
database: build the graph, read the memo.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 5).
"""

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
    assert "No live search was performed" in render_memo(_graph({}, {"fetched": 0, "failed": 0}))


def test_the_gaps_section_no_longer_promises_future_weeks():
    assert "planned for Weeks 2–4" not in render_memo(_graph({}, {"fetched": 0, "failed": 0}))
