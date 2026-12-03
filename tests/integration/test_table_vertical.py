"""One real question through the table slice: HTML table -> evidence -> memo."""

from pathlib import Path

from research_os.domain.enums import EvidenceType, RunStatus
from research_os.orchestration.supervisor import Supervisor
from research_os.reporting.memo import collect_run_graph
from research_os.storage.database import session_scope
from research_os.storage.repositories import SqlQuantitativeEvidenceRepository

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "tables" / "fresh_v3_table.html"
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
