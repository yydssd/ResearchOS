"""Discovery dedupe must not fold two versions of one paper into one record."""

from __future__ import annotations

from research_os.domain.enums import SourceType
from research_os.domain.models import SourceCandidate
from research_os.sources.discovery import dedupe_candidates


def _arxiv(version: str, provider: str = "arxiv") -> SourceCandidate:
    return SourceCandidate(
        provider=provider,
        provider_rank=0,
        title="One Paper",
        authors=["Alice A"],
        year=2026,
        arxiv_id="2601.00001",
        arxiv_version=version,
        url="https://arxiv.org/abs/2601.00001",
        source_type=SourceType.ARXIV,
    )


def test_two_versions_survive_dedupe():
    kept = dedupe_candidates([_arxiv("1"), _arxiv("3")])

    assert [c.arxiv_version for c in kept] == ["1", "3"]


def test_the_same_version_twice_is_still_a_duplicate():
    kept = dedupe_candidates([_arxiv("3"), _arxiv("3")])

    assert len(kept) == 1


def test_two_providers_reporting_one_version_are_both_kept():
    """Provider-scoped, exactly as before: the resolver needs both records to
    merge their metadata instead of picking one provider's gaps."""
    kept = dedupe_candidates([_arxiv("3", provider="arxiv"), _arxiv("3", provider="openalex")])

    assert len(kept) == 2


def test_an_unknown_version_is_distinct_from_a_known_one():
    unknown = _arxiv("")
    unknown.arxiv_version = None
    kept = dedupe_candidates([_arxiv("3"), unknown])

    assert len(kept) == 2
