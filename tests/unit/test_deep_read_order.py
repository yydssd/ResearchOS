"""Which sources a deep read picks first (ADR-038).

Pure function, so the ordering rule can be asserted without a database: the
choice it governs is "which 1 of 33 verified sources do we spend the cap on".
"""

from research_os.domain.enums import SourceType
from research_os.domain.models import SourceVersion
from research_os.orchestration.supervisor import _deep_read_order


def _version(arxiv_id: str, url: str | None = None) -> SourceVersion:
    return SourceVersion(
        work_id="w1", source_type=SourceType.PDF, title="t", arxiv_id=arxiv_id, url=url
    )


def _doi_only(url: str = "https://doi.org/10.1000/x") -> SourceVersion:
    return SourceVersion(work_id="w2", source_type=SourceType.WEB, title="t", url=url)


def test_the_order_does_not_depend_on_row_ids():
    """Row ids are minted per run, so ordering by them made two runs over the
    same candidates read different papers (measured: 2501.12981 then 2205.08839)."""
    first = _deep_read_order([_version("2310.10123"), _version("2205.08839")])
    second = _deep_read_order([_version("2310.10123"), _version("2205.08839")])
    assert [v.arxiv_id for v in first] == ["2205.08839", "2310.10123"]
    assert [v.arxiv_id for v in second] == [v.arxiv_id for v in first]


def test_readable_versions_are_chosen_before_doi_landing_pages():
    ordered = _deep_read_order([_doi_only(), _version("2310.10123")])
    assert ordered[0].arxiv_id == "2310.10123"
    assert ordered[1].arxiv_id is None


def test_an_arxiv_doi_counts_as_readable():
    """When the arXiv provider is down, an OpenAlex row carrying `10.48550/arxiv.<id>`
    is the only thing that can be read; ordering it behind a landing page would
    make the cap useless again."""
    arxiv_doi = SourceVersion(
        work_id="w3", source_type=SourceType.WEB, title="t", doi="10.48550/arxiv.2306.13090"
    )
    ordered = _deep_read_order([_doi_only(), arxiv_doi])
    assert ordered[0] is arxiv_doi
