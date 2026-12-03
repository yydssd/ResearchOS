"""Work clustering and version merging (plan §7.2, §14).

The central risk this file guards against is over-merging: two different papers
must never collapse into one work just because their titles look alike.
"""

from __future__ import annotations

from research_os.domain.enums import SourceTier, SourceType
from research_os.domain.models import SourceCandidate
from research_os.sources.resolver import resolve_candidates

AUTODIR_TITLE = "AutoDIR: Automatic All-in-One Image Restoration with Latent Diffusion"
AUTODIR_AUTHORS = ["Yitong Jiang", "Zhaoyang Zhang", "Tianfan Xue", "Jinwei Gu"]

AUTODIR_ARXIV = SourceCandidate(
    provider="arxiv",
    provider_rank=8,
    title=AUTODIR_TITLE,
    authors=AUTODIR_AUTHORS,
    year=2023,
    arxiv_id="2310.10123",
    arxiv_version="5",
    source_type=SourceType.ARXIV,
)
AUTODIR_ECCV = SourceCandidate(
    provider="openalex",
    provider_rank=2,
    title=AUTODIR_TITLE,
    authors=AUTODIR_AUTHORS,
    year=2024,
    doi="10.1007/978-3-031-73661-2_19",
    venue="Lecture notes in computer science",
    source_type=SourceType.CONFERENCE,
)


def test_arxiv_and_published_versions_merge_into_one_work():
    resolutions = resolve_candidates([AUTODIR_ARXIV, AUTODIR_ECCV])

    assert len(resolutions) == 1
    resolution = resolutions[0]
    assert len(resolution.versions) == 2
    assert resolution.canonical_version.source_tier == SourceTier.OFFICIAL_PUBLICATION
    assert all(v.work_id == resolution.work.id for v in resolution.versions)


def test_arxiv_version_bump_keeps_both_versions_of_one_work():
    """A version bump is the same work, not the same version.

    Folding v1 into v5 left one record carrying `version=5` and v1's URL, so
    every quote from v1 pointed at a version it was never read from.
    """
    v1 = AUTODIR_ARXIV.model_copy(deep=True)
    v1.arxiv_version = "1"
    v1.url = "https://arxiv.org/abs/2310.10123"
    v5 = AUTODIR_ARXIV.model_copy(deep=True)
    v5.arxiv_version = "5"
    v5.url = "https://arxiv.org/abs/2310.10123"
    v5.pdf_url = "https://arxiv.org/pdf/2310.10123"

    resolutions = resolve_candidates([v1, v5])

    assert len(resolutions) == 1
    versions = resolutions[0].versions
    assert len(versions) == 2
    by_label = {v.version: v for v in versions}
    assert set(by_label) == {"1", "5"}
    # Each record points at its own version, not at "whatever is latest".
    assert by_label["1"].url == "https://arxiv.org/abs/2310.10123v1"
    assert by_label["5"].url == "https://arxiv.org/abs/2310.10123v5"
    assert by_label["5"].pdf_url == "https://arxiv.org/pdf/2310.10123v5"
    assert by_label["1"].pdf_url is None
    # The newest version is the default display.
    assert resolutions[0].canonical_version.version == "5"


def test_same_doi_from_two_providers_merges_metadata():
    sparse = AUTODIR_ECCV.model_copy(deep=True)
    sparse.venue = None
    sparse.provider = "crossref"

    resolutions = resolve_candidates([sparse, AUTODIR_ECCV])

    assert len(resolutions[0].versions) == 1
    assert resolutions[0].versions[0].venue == "Lecture notes in computer science"


def test_title_match_with_conflicting_authors_does_not_merge():
    impostor = AUTODIR_ECCV.model_copy(deep=True)
    impostor.doi = None
    impostor.venue = None
    impostor.provider = "crossref"
    impostor.authors = ["Someone Else", "Another Person"]

    resolutions = resolve_candidates([AUTODIR_ARXIV, impostor])

    assert len(resolutions) == 2
    assert any(r.ambiguous for r in resolutions)
    assert any("SOURCE_IDENTITY_AMBIGUOUS" in note for r in resolutions for note in r.notes)


def test_candidate_without_identifier_or_authors_is_unverified():
    anonymous = SourceCandidate(provider="fixture", title="Some blog post", url="https://x", source_type=SourceType.WEB)

    versions = resolve_candidates([anonymous])[0].versions

    assert versions[0].verified is False
    assert "no resolvable identifier" in versions[0].verification_notes


def test_merge_notes_record_the_providers_used():
    resolutions = resolve_candidates([AUTODIR_ARXIV, AUTODIR_ECCV])
    assert any("arxiv" in note and "openalex" in note for note in resolutions[0].notes)


def test_a_candidate_pdf_url_reaches_the_version():
    """An address is not an identity, but it must survive clustering: without
    this the provider-level `pdf_url` would be dropped one step later."""
    with_pdf = AUTODIR_ECCV.model_copy(deep=True)
    with_pdf.pdf_url = "https://example.org/autodir.pdf"

    resolution = resolve_candidates([AUTODIR_ARXIV, with_pdf])[0]
    eccv = next(v for v in resolution.versions if v.doi == with_pdf.doi)

    assert eccv.pdf_url == "https://example.org/autodir.pdf"
    # The arXiv version keeps its own route; a merged work may hold both.
    arxiv_version = next(v for v in resolution.versions if v.arxiv_id == "2310.10123")
    assert arxiv_version.pdf_url is None or arxiv_version.pdf_url == "https://arxiv.org/pdf/2310.10123"
