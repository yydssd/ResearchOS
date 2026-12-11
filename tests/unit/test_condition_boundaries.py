from __future__ import annotations

from dataclasses import replace

import pytest

from research_os.domain.enums import SourceType
from research_os.domain.models import Evidence, SourceVersion
from research_os.reporting.condition_boundaries import find_condition_boundaries, render_condition_boundaries
from research_os.reporting.memo import RunGraph


def fixture():
    left = SourceVersion(id="left", work_id="a", source_type=SourceType.PDF, title="Original", verified=True)
    right = SourceVersion(id="right", work_id="b", source_type=SourceType.PDF, title="Follow-up", verified=True)
    first = Evidence(id="one", source_version_id=left.id, page_label="p.2", chunk_id="same",
                     char_start=61, char_end=170,
                     text="In our experiments, we found a generalization gap in larger networks.")
    second = Evidence(id="two", source_version_id=right.id, page_label="p.7",
                      text="Our results show that the generalization gap was eliminated by extending the training schedule.")
    return RunGraph("id","How do training settings affect the generalization gap?",[left,right],[first,second],[])


def test_same_passage_boundary_does_not_become_contradiction():
    g=fixture()
    [row]=find_condition_boundaries(g)
    assert row["status"]=="CONDITION_BOUNDARY_REVIEW_REQUIRED" and row["comparability"]=="not_assessed"
    assert row["observed"]["condition_basis"]=="unspecified"
    assert row["modified"]["stated_condition"]=="by extending the training schedule"
    assert row["modified"]["condition_evidence_id"]=="two"
    assert "not confirmed contradictions" in render_condition_boundaries(g)
    assert g.assessments==[]


@pytest.mark.parametrize("mode",["same_work","no_condition","not_eliminated","prior","different_outcome","plan_only"])
def test_scope_guard(mode):
    g=fixture()
    a,b=g.evidence
    s1,s2=g.sources
    if mode=="same_work":
        s2=s2.model_copy(update={"work_id":s1.work_id})
    else:
        texts={
            "no_condition":"Our results show the generalization gap was eliminated.",
            "not_eliminated":"Our results show that the generalization gap was not eliminated by extending the training schedule.",
            "prior":"Prior work reported that the generalization gap was eliminated by extending the training schedule.",
            "plan_only":"We hypothesized that the generalization gap was eliminated by extending the training schedule.",
            "different_outcome":"Our results show that the timing difference was eliminated by extending the training schedule.",
        }
        b=b.model_copy(update={"text":texts[mode]})
    assert find_condition_boundaries(replace(g,sources=[s1,s2],evidence=[a,b]))==[]


def test_adjacent_context_never_inherits_other_chunk_condition():
    g=fixture()
    c=Evidence(id="adj",source_version_id="left",page_label="p.2",chunk_id="same",char_start=0,char_end=60,
               text="Accuracy changed when trained with larger batches compared to small batches.")
    [initial]=find_condition_boundaries(replace(g,evidence=[*g.evidence,c]))
    assert initial["observed"]["condition_basis"]=="adjacent_comparison_context_only"
    assert initial["observed"]["condition_evidence_id"]=="adj"
    c=c.model_copy(update={"chunk_id":"other"})
    [other]=find_condition_boundaries(replace(g,evidence=[*g.evidence,c]))
    assert other["observed"]["stated_condition"] is None

