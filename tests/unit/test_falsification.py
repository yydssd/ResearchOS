"""P7 falsification (plan `docs/superpowers/plans/2026-11-17-p7-falsification.md`).

The review that produced this plan found the first draft unbuildable for two
reasons this file keeps honest: the identity key's segments were read in the
wrong order, and the sample it picked was three LaTeX table rows. Both are
asserted below with the real strings from `run_4b2bd0da29b4`.
"""

from __future__ import annotations

from pathlib import Path

from research_os.cli import main
from research_os.domain.enums import ClaimStatus, ClaimType, EventType, FailureType, FalsificationVerdict, SourceType
from research_os.domain.models import Claim, ResearchWork, SourceCandidate, SourceVersion
from research_os.orchestration.supervisor import Supervisor
from research_os.sources.counter_query import counter_queries, subject_of
from research_os.sources.providers import FixtureProvider, ProviderError
from research_os.storage.database import session_scope
from research_os.storage.repositories import (
    SqlClaimRepository,
    SqlEventRepository,
    SqlFalsificationAttemptRepository,
    SqlSourceVersionRepository,
    SqlWorkRepository,
)

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "falsification"


def _fixture(subdir: str) -> FixtureProvider:
    return FixtureProvider(FIXTURES / subdir)


QUESTION = "Does spatial degradation conditioning provide value in all-in-one image restoration?"

# The acceptance run's real key and text (read from research_os.db).
LP_KPN_KEY = "lp-kpn|image restoration|dnd,sidd||UP|backbone=convolutional;baseline=cbdnet;degradation=dense;training=pre-trained|dB:0.04"
LP_KPN_TEXT = "table shows that the recent method LP-KPN [14] provides marginal improve-ment of only ∼0.04 dB over the previous best method RCAN [125]."
SELF_KEY = "self@sv_c37f54b95bc2|image restoration|dnd,sidd||UP||dB:3.27"
TABLE_ROW_TEXT = "Rows = 1 Rows = 2 Rows = 3 PSNR 29.92 30.11 30.28 dB"
METHOD_HEADER_TEXT = "Method EPLL TNRD MLP BM3D FoE WNNM KSVD MCWNNM FFDNet+ TWSC CBDNet RIDNet VDN MIRNet"


class _Stub:
    """A provider whose hits and failures are chosen by the test."""

    name = "stub"

    def __init__(self, hits=(), error: ProviderError | None = None) -> None:
        self.hits = list(hits)
        self.error = error
        self.queries: list[str] = []

    def search(self, query: str, limit: int):
        self.queries.append(query)
        if self.error is not None:
            raise self.error
        return list(self.hits)


def _candidate(title: str, *, doi: str | None = None, url: str = "https://example.org/x", abstract: str | None = None):
    return SourceCandidate(
        provider="stub",
        provider_rank=0,
        title=title,
        doi=doi,
        url=url,
        abstract=abstract,
        source_type=SourceType.WEB,
    )


def _seed(*, claims=(), versions=(), providers=()) -> str:
    """Create one run carrying the given claims and source versions."""
    with session_scope() as session:
        run = Supervisor(session, providers=list(providers)).create_run(question_text=QUESTION)
        work = SqlWorkRepository(session).create(ResearchWork(canonical_title="seed paper"))
        for version in versions:
            SqlSourceVersionRepository(session).create(
                version.model_copy(update={"work_id": work.id}), run_id=run.id
            )
        for claim in claims:
            SqlClaimRepository(session).create(claim, run_id=run.id)
        return run.id


def _supported(text: str, key: str | None) -> Claim:
    return Claim(text=text, claim_type=ClaimType.COMPARATIVE, status=ClaimStatus.SUPPORTED, identity_key=key)


def _falsify(run_id: str, provider, *, max_claims: int = 3) -> dict:
    with session_scope() as session:
        return Supervisor(session, providers=[provider]).run_falsification(run_id, max_claims=max_claims)


def test_counter_query_uses_seven_segments():
    """Segment 0 is the subject and segment 2 the dataset (claims.py:107-126).

    The first plan read segment 1 as the dataset, which produced
    `"... fails on image restoration"`.
    """
    queries = counter_queries(LP_KPN_KEY)
    assert queries == ["lp-kpn negative ablation", "lp-kpn fails on dnd"], queries
    assert "image restoration" not in " ".join(queries)


def test_counter_query_self_prefix_falls_back():
    """`self@…` is a pointer into our store, not a method a search engine knows."""
    assert subject_of(SELF_KEY) is None
    queries = counter_queries(SELF_KEY, claim_text="MIRNet obtains 3.27 dB over KinD")
    assert queries and all(not q.startswith("self@") for q in queries), queries


def test_counter_query_prefers_claim_text_over_title():
    """A paper title searches for a title fragment, not a method (measured live).

    The first real `falsify` run resolved `self@sv_…` to the title and searched
    for `"Learning Enriched Features for Real negative ablation"`.
    """
    queries = counter_queries(
        SELF_KEY,
        claim_text="MIRNet obtains 3.27 dB over KinD",
        title_fallback="Learning Enriched Features for Real Image Restoration",
    )
    assert queries[0].startswith("MIRNet"), queries


def test_counter_query_takes_first_dataset():
    """`dnd,sidd` is a stored set; a search engine has never heard of it."""
    assert counter_queries(LP_KPN_KEY)[1] == "lp-kpn fails on dnd"


def test_falsification_skips_non_supported(db):
    """Mutation 2: drop the SUPPORTED filter and this test goes red."""
    skipped = Claim(text="a claim without support 0.4 dB", claim_type=ClaimType.FACTUAL, status=ClaimStatus.UNSUPPORTED, identity_key="x|t|d||UP||dB:0.4")
    kept = _supported("kept claim improves 0.4 dB", "x|t|d||UP||dB:0.4")
    run_id = _seed(claims=[skipped, kept])
    provider = _Stub()
    result = _falsify(run_id, provider)
    assert result["attempts"] == 1
    with session_scope() as session:
        attempts = SqlFalsificationAttemptRepository(session).list_by_run(run_id)
    assert [a.claim_id for a in attempts] == [kept.id]


def test_falsification_skips_table_fragments(db):
    """The sample that `order by id limit 3` actually picked in the acceptance run."""
    run_id = _seed(claims=[_supported(TABLE_ROW_TEXT, "x|t|d||UP||dB:29.92"), _supported(METHOD_HEADER_TEXT, "x|t|d||UP||")])
    result = _falsify(run_id, _Stub())
    assert result["attempts"] == 0


def test_falsification_respects_max_claims(db):
    claims = [_supported(f"method{i} improves 0.{i} dB", f"m{i}|t|d||UP||dB:0.{i}") for i in range(1, 4)]
    run_id = _seed(claims=claims)
    result = _falsify(run_id, _Stub(), max_claims=2)
    assert result["attempts"] == 2


def test_falsification_all_known(db):
    """Mutation 1: delete the known-source filter and this test goes red."""
    version = SourceVersion(work_id="w_placeholder", source_type=SourceType.ARXIV, title="Known paper", doi="10.1000/Known")
    run_id = _seed(claims=[_supported(LP_KPN_TEXT, LP_KPN_KEY)], versions=[version])
    result = _falsify(run_id, _Stub([_candidate("Known paper", doi="10.1000/known")]))
    assert result["attempts"] == 1
    with session_scope() as session:
        attempt = SqlFalsificationAttemptRepository(session).list_by_run(run_id)[0]
    assert attempt.verdict == FalsificationVerdict.ALL_KNOWN
    assert attempt.candidates_seen == 0


def test_falsification_lead_distinction(db):
    """Mutation 3: make `leads` always empty and this test goes red.

    A lead records the phrase that matched, so a reader can check the hit instead
    of trusting a count.
    """
    run_id = _seed(claims=[_supported(LP_KPN_TEXT, LP_KPN_KEY)])
    result = _falsify(run_id, _fixture("leads"))
    with session_scope() as session:
        attempt = SqlFalsificationAttemptRepository(session).list_by_run(run_id)[0]
    assert attempt.verdict == FalsificationVerdict.NEW_SOURCES
    assert attempt.candidates_seen == 1
    assert attempt.leads[0]["matched"] == ["fails to"]
    assert attempt.leads[0]["basis"] == "title"


def test_falsification_skips_blank_identity(db):
    run_id = _seed(claims=[_supported("no identity but supported 0.4 dB", None)])
    result = _falsify(run_id, _Stub())
    assert result["attempts"] == 0


def test_falsification_provider_failure_logs_event(db):
    run_id = _seed(claims=[_supported(LP_KPN_TEXT, LP_KPN_KEY)])
    provider = _Stub(error=ProviderError(FailureType.SOURCE_UNAVAILABLE, "arxiv is down"))
    result = _falsify(run_id, provider)
    assert result["attempts"] == 1, "a failed search still records the attempt"
    with session_scope() as session:
        events = [
            event
            for event in SqlEventRepository(session).list_by_run(run_id)
            if event.event_type == EventType.FAILURE and event.payload.get("stage") == "falsification"
        ]
    assert events and "arxiv is down" in events[0].message


def test_falsification_commits_per_claim(db):
    """A phase that dies midway must keep the attempts it already paid for."""
    claims = [_supported(f"method{i} improves 0.{i} dB", f"m{i}|t|d||UP||dB:0.{i}") for i in range(1, 3)]
    run_id = _seed(claims=claims)
    _falsify(run_id, _Stub())
    with session_scope() as session:
        assert len(SqlFalsificationAttemptRepository(session).list_by_run(run_id)) == 2


def test_memo_falsification_section(db):
    run_id = _seed(claims=[_supported(LP_KPN_TEXT, LP_KPN_KEY)])
    _falsify(run_id, _Stub([_candidate("A study fails to reproduce the gain", doi="10.1000/lead")]))
    with session_scope() as session:
        from research_os.reporting.memo import build_memo_from_run

        memo = build_memo_from_run(session, run_id)
    assert memo is not None
    assert "# Falsification" in memo
    assert "Leads are keyword matches, not verdicts" in memo
    assert "fails to" in memo

    empty_run = _seed(claims=[])
    with session_scope() as session:
        from research_os.reporting.memo import build_memo_from_run

        empty_memo = build_memo_from_run(session, empty_run)
    assert empty_memo is not None and "Falsification was not run for this run." in empty_memo


def test_falsify_cli_reports_attempts(db, capsys):
    """The CLI prints stable substrings; the row count is checked via the repo."""
    version = SourceVersion(work_id="w_placeholder", source_type=SourceType.ARXIV, title="Known paper", doi="10.1000/known")
    run_id = _seed(claims=[_supported(LP_KPN_TEXT, LP_KPN_KEY)], versions=[version])

    assert main(["falsify", run_id, "--fixture", str(FIXTURES / "all_known")]) == 0
    out = capsys.readouterr().out
    assert "attempts: 1" in out
    assert "leads:    0" in out
    with session_scope() as session:
        attempts = SqlFalsificationAttemptRepository(session).list_by_run(run_id)
    assert len(attempts) == 1
    assert attempts[0].verdict == FalsificationVerdict.ALL_KNOWN
