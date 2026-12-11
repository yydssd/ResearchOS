from __future__ import annotations

from dataclasses import replace

import pytest

from research_os.domain.enums import EvidenceType, SourceType
from research_os.domain.models import Evidence, SourceVersion
from research_os.reporting.evidence_candidates import _ownership_signal, find_evidence_candidates
from research_os.reporting.memo import RunGraph


def fixture():
    a = SourceVersion(id="s1", work_id="original", source_type=SourceType.PDF,
                      title="Field study A", verified=True)
    b = SourceVersion(id="s2", work_id="challenge", source_type=SourceType.PDF,
                      title="Field study B", verified=True)
    l = Evidence(id="a", source_version_id=a.id, page_label="p.3",
                 text="The new irrigation schedule improved crop water retention in the field plots.")
    r = Evidence(id="b", source_version_id=b.id, page_label="p.7",
                 text="The new irrigation schedule reduced crop water retention in our field plots.")
    return RunGraph("r","How does irrigation schedule affect crop water retention?",[a,b],[l,r],[])


def test_plain_evidence_recovers_review_pair_without_any_claim_records():
    graph = fixture()
    result = find_evidence_candidates(graph)
    [row] = result["candidates"]
    assert row["status"] == "CANDIDATE_REVIEW_REQUIRED"
    assert row["comparability"] == "not_assessed"
    assert {p["evidence_id"] for p in row["evidence"]} == {"a","b"}
    assert {p["page"] for p in row["evidence"]} == {"p.3","p.7"}
    assert graph.claims == graph.assessments == []


@pytest.mark.parametrize("kind", ["same_work","doi_alias","same_direction","duplicate","unknown_location",
                                  "unverified","tabular","outside_question","references","nontext"])
def test_candidate_boundaries(kind):
    g=fixture()
    a,b=g.sources
    l,r=g.evidence
    if kind=="same_work":
        b=b.model_copy(update={"work_id":a.work_id})
    elif kind=="doi_alias":
        a=a.model_copy(update={"doi":"10.1001/Case"})
        b=b.model_copy(update={"doi":"10.1001/case"})
    elif kind=="same_direction":
        r=r.model_copy(update={"text":r.text.replace("reduced","increased")})
    elif kind=="duplicate":
        r=r.model_copy(update={"text":l.text})
    elif kind=="unknown_location":
        r=r.model_copy(update={"page_label":None})
    elif kind=="unverified":
        b=b.model_copy(update={"verified":False})
    elif kind=="tabular":
        r=r.model_copy(update={"text":r.text+" PSNR 23.31", "table":"Table 1"})
    elif kind=="outside_question":
        r=r.model_copy(update={"text":"The traffic schedule reduced peak city road congestion."})
    elif kind=="references":
        r=r.model_copy(update={"section":"References"})
    elif kind=="nontext":
        r=r.model_copy(update={"evidence_type":EvidenceType.QUANTITATIVE})
    assert not find_evidence_candidates(replace(g,sources=[a,b],evidence=[l,r]))["candidates"]


def test_invalid_limit():
    with pytest.raises(ValueError,match="between"):
        find_evidence_candidates(fixture(),limit=0)


def test_name_copy_is_not_an_independent_work(tmp_path):
    g=fixture()
    a,b=g.sources
    for name in ("one.pdf","two.pdf"):
        (tmp_path/name).write_bytes(b"same bytes")
    a=a.model_copy(update={"local_path":str(tmp_path/"one.pdf")})
    b=b.model_copy(update={"local_path":str(tmp_path/"two.pdf")})
    assert not find_evidence_candidates(replace(g,sources=[a,b]))["candidates"]


def test_different_outcome_direction_is_not_enough():
    g=fixture()
    a,b=g.evidence
    b=b.model_copy(update={"text":"Under the new irrigation schedule the equipment price declined in the field plots."})
    assert not find_evidence_candidates(replace(g,evidence=[a,b]))["candidates"]


def test_cli_missing_run_and_limit(tmp_path,capsys):
    from research_os.cli import main
    from research_os.orchestration.supervisor import Supervisor
    from research_os.storage.database import init_db,session_scope

    db=tmp_path/"run.db"
    init_db("sqlite:///"+db.resolve().as_posix())
    with session_scope() as session:
        run=Supervisor(session).create_run(question_text="What happens to crop water retention?")
    assert main(["evidence-candidates","missing","--db",str(db)])==1
    assert main(["evidence-candidates",run.id,"--db",str(db),"--limit","0"])==2
    assert "between 1 and 100" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("text","label"),
    [
        ("we found retention increased (smith, 2023).", "author_result_signal"),
        ("the present replication found lower preference.", "author_result_signal"),
        ("the earlier study reported that retention increased.", "prior_work_or_background"),
        ("previous work by Wu et al. studied yield and reported a decline.", "prior_work_or_background"),
        ("wu et al. (2022) found that retention increased.", "prior_work_or_background"),
        ("the intervention is known to improve retention.", "prior_work_or_background"),
        ("we found retention improved, although wu et al. (2022) reported a decrease.", "mixed_attribution"),
        ("we expected that retention would increase.", "hypothesis_or_question"),
        ("why did retention increase?", "hypothesis_or_question"),
        ("retention increased at three sites.", "unresolved"),
    ],
)
def test_ownership_cues(text,label):
    assert _ownership_signal(text)==label


def test_prior_report_cannot_be_a_second_original_observation():
    g=fixture()
    a,b=g.evidence
    a=a.model_copy(update={"text":"We found that the new irrigation schedule improved crop water retention in field plots."})
    b=b.model_copy(update={"text":"Wu et al. (2020) reported that the new irrigation schedule reduced crop water retention."})
    ans=find_evidence_candidates(replace(g,evidence=[a,b]))
    assert ans["candidates"]==[]
    assert ans["excluded_attribution"]=={"prior_work_or_background":1}


def test_implicit_ownership_is_not_promoted_to_confirmed():
    row=find_evidence_candidates(fixture())["candidates"][0]
    assert {e["ownership_signal"] for e in row["evidence"]}=={"unresolved"}
    assert row["comparability"]=="not_assessed"
