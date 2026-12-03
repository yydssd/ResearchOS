"""One real question through the table slice: HTML table -> evidence -> memo."""

from pathlib import Path

from research_os.domain.enums import EvidenceType, RunStatus
from research_os.orchestration.supervisor import Supervisor
from research_os.reporting.memo import collect_run_graph
from research_os.storage.database import session_scope
from research_os.storage.repositories import SqlQuantitativeEvidenceRepository

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "tables" / "fresh_v3_table.html"
SPAN_FIXTURE = (
    Path(__file__).resolve().parent.parent / "fixtures" / "tables" / "latex_span_tables.html"
)
QUESTION = "Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?"


def test_table_row_reaches_the_memo_with_coordinates(db, tmp_path):
    with session_scope() as session:
        supervisor = Supervisor(session)
        run = supervisor.create_run(question_text=QUESTION, domain="image restoration")
        result = supervisor.run_vertical_slice(
            run_id=run.id,
            sources=[(str(FIXTURE), "fresh_v3_table", "html")],
            reports_dir=tmp_path,
        )
        assert result["status"] == RunStatus.COMPLETED.value

        graph = collect_run_graph(session, run.id)
        assert graph is not None
        table_evidence = [ev for ev in graph.evidence if ev.evidence_type == EvidenceType.TABLE]
        assert len(table_evidence) == 2, "one evidence object per table row"

        facts = SqlQuantitativeEvidenceRepository(session).list_by_evidence(table_evidence[0].id)
        assert {fact.column for fact in facts} == {"Runtime", "PSNR-Y"}
        assert all(fact.table == "Table 1" for fact in facts)
        assert all(fact.row == "FReSH-IR" for fact in facts)

        memo = (tmp_path / f"{run.id}.md").read_text(encoding="utf-8")
        assert "# Table Answer" in memo
        assert "FReSH-IR 11.42 ms" in memo
        assert "AdaIR† 58.64 ms" in memo
        assert "31.58 dB" in memo
        assert "联合比较不成立" in memo
        assert "Data from [18]" in memo


def test_latexml_span_tables_also_reach_the_memo(db, tmp_path):
    """Real arXiv HTML puts most tables in `span.ltx_tabular`, not `<table>`."""
    with session_scope() as session:
        supervisor = Supervisor(session)
        run = supervisor.create_run(
            question_text="Does FReSH-IR beat AdaIR on runtime and PSNR-Y?",
            domain="image restoration",
        )
        result = supervisor.run_vertical_slice(
            run_id=run.id,
            sources=[(str(SPAN_FIXTURE), "latex_span_tables", "html")],
            reports_dir=tmp_path,
        )
        assert result["status"] == RunStatus.COMPLETED.value

        graph = collect_run_graph(session, run.id)
        assert graph is not None
        table_evidence = [ev for ev in graph.evidence if ev.evidence_type == EvidenceType.TABLE]
        assert len(table_evidence) == 4, "two rows in each of Table 2 and Table 3"

        facts = [
            fact
            for evidence in table_evidence
            for fact in SqlQuantitativeEvidenceRepository(session).list_by_evidence(evidence.id)
        ]
        table_two = [fact for fact in facts if fact.table == "Table 2"]
        assert {(fact.row, fact.column, fact.value) for fact in table_two} == {
            ("FReSH-IR", "Runtime", 11.42),
            ("FReSH-IR", "PSNR-Y", 31.11),
            ("AdaIR†", "Runtime", 58.64),
            ("AdaIR†", "PSNR-Y", 31.58),
        }
        assert any(fact.marker == "†" and "Data from [18]" in (fact.footnote or "") for fact in table_two)

        memo = (tmp_path / f"{run.id}.md").read_text(encoding="utf-8")
        assert "# Table Answer" in memo
        assert "Table 2 · Runtime" in memo
        assert "Table 2 · PSNR-Y" in memo
        assert "FReSH-IR 11.42 ms" in memo
        assert "AdaIR† 58.64 ms" in memo
        assert "AdaIR† 31.58 dB" in memo
        assert "Table 3" in memo
        assert "联合比较不成立" in memo
