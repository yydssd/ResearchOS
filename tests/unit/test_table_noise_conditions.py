from research_os.domain.enums import SourceType
from research_os.domain.models import DocumentChunk, ResearchWork, SourceVersion, TableBlock, TableCell, TableColumn, TableRow
from research_os.reporting.memo import RunGraph, render_memo
from research_os.research.table_evidence import extract_table_evidence, identify_noise_sigma, table_facts
from research_os.storage.database import session_scope
from research_os.storage.repositories import (
    SqlEvidenceRepository, SqlQuantitativeEvidenceRepository, SqlSourceVersionRepository, SqlWorkRepository,
)


def _scope_table(source):
    columns = [
        TableColumn(label="PSNR", dataset=ds, raw=f"{ds} sigma={sigma} PSNR")
        for ds in ("BSD68", "Urban100") for sigma in (15, 50)
    ]
    table = TableBlock(label="Table 4", caption="Denoising benchmarks", columns=columns,
                       rows=[
                           TableRow(label=method,
                                    cells=[TableCell(text=str(v), value=v, unit="dB") for v in values])
                           for method, values in (("Model-A", [34.2, 28.3, 34.5, 29.39]),
                                                  ("Model-B", [34.0, 28.2, 34.1, 28.88]))
                       ])
    return DocumentChunk(source_version_id=source, chunk_index=0, page_label="p.8",
                         table_block=table, text=table.to_text())


def test_noise_scope_stays_bound_through_storage_and_report(db):
    with session_scope() as s:
        work = ResearchWork(canonical_title="Denoising")
        SqlWorkRepository(s).create(work)
        source = SourceVersion(work_id=work.id, title="Benchmark", source_type=SourceType.PDF)
        SqlSourceVersionRepository(s).create(source)
        bundle = extract_table_evidence([_scope_table(source.id)])
        for ev in bundle.evidence:
            SqlEvidenceRepository(s).create(ev)
        SqlQuantitativeEvidenceRepository(s).create_many(table_facts(bundle.rows))
    with session_scope() as s:
        indexed = {ev.id: SqlQuantitativeEvidenceRepository(s).list_by_evidence(ev.id)
                   for ev in bundle.evidence}
    assert [(x.dataset, x.noise_sigma) for x in next(iter(indexed.values()))] == [
        ("BSD68", 15), ("BSD68", 50), ("Urban100", 15), ("Urban100", 50),
    ]
    graph = RunGraph(run_id="noise", question_text="Compare Model-A and Model-B PSNR on Urban100 at sigma=50",
                     sources=[], evidence=bundle.evidence, claims=[], quantitative=indexed)
    result = render_memo(graph)
    section = result.split("# Table Answer", 1)[1].split("#", 1)[0]
    assert "29.39 dB" in section and "28.88 dB" in section
    assert "Urban100 (\u03c3=50)" in section
    assert "34.5" not in section and "28.3 dB" not in section
    assert "| Urban100 (\u03c3=15) |" in result


def test_single_explicit_sigma_only_and_unbound_columns_not_promoted():
    for raw in ("sigma=15/25 PSNR", "sigma=15 and 25 PSNR", "sigma=15-25 PSNR",
                "sigma=15 and sigma=25 PSNR", "sigma=1.5.2 PSNR"):
        assert identify_noise_sigma(raw) == (True, None)
    assert identify_noise_sigma("BSD68 _\u03c3_=25 PSNR") == (True, 25)
    chunk = _scope_table("sv")
    chunk.table_block.columns[0].raw = "sigma=15/50 PSNR"
    chunk.table_block.columns[1].dataset = None
    chunk.text = chunk.table_block.to_text()
    facts = table_facts(extract_table_evidence([chunk]).rows)
    assert len(facts) == 4
    assert {(f.dataset, f.noise_sigma) for f in facts} == {("Urban100", 15), ("Urban100", 50)}


def test_old_sqlite_adds_nullable_experiment_scopes_without_rewriting_sql(tmp_path):
    from sqlalchemy import create_engine, inspect
    from research_os.storage.database import Base, init_db

    url = f"sqlite:///{(tmp_path / 'old-sigma.sqlite').as_posix()}"
    engine = create_engine(url)
    try:
        Base.metadata.create_all(bind=engine)
        with engine.begin() as conn:
            conn.exec_driver_sql("ALTER TABLE quantitative_evidence DROP COLUMN noise_sigma")
            conn.exec_driver_sql("ALTER TABLE quantitative_evidence DROP COLUMN train_dataset")
            conn.exec_driver_sql(
                "INSERT INTO quantitative_evidence(id,evidence_id,seq,dataset,value) "
                "VALUES ('keep#0','keep',0,'Urban100',29.39)"
            )
        init_db(url=url)
        init_db(url=url)
        with engine.connect() as c:
            assert "noise_sigma" in {x["name"] for x in inspect(c).get_columns("quantitative_evidence")}
            assert c.exec_driver_sql(
                "SELECT dataset,value,noise_sigma,train_dataset FROM quantitative_evidence WHERE id='keep#0'"
            ).one() == ("Urban100", 29.39, None, None)
    finally:
        engine.dispose()
        init_db(url="sqlite:///:memory:")


def test_training_dataset_remains_distinct_from_test_dataset_in_storage_and_memo(db):
    with session_scope() as s:
        work = ResearchWork(canonical_title="Training-test distinction")
        SqlWorkRepository(s).create(work)
        source = SourceVersion(work_id=work.id, title="Benchmark", source_type=SourceType.PDF)
        SqlSourceVersionRepository(s).create(source)
        chunk = _scope_table(source.id)
        cols = chunk.table_block.columns
        cols[0].dataset, cols[0].train_dataset, cols[0].raw = "DND", "SIDD", "train=SIDD | test=DND | PSNR"
        cols[1].dataset, cols[1].train_dataset, cols[1].raw = "DND", "GoPro", "train=GoPro | test=DND | PSNR"
        cols[2].dataset, cols[2].train_dataset, cols[2].raw = "SIDD", "GoPro", "train=GoPro | test=SIDD | PSNR"
        cols[3].dataset, cols[3].train_dataset, cols[3].raw = "SIDD", "SIDD", "train=SIDD | test=SIDD | PSNR"
        chunk.text = chunk.table_block.to_text()
        bundle = extract_table_evidence([chunk])
        for ev in bundle.evidence:
            SqlEvidenceRepository(s).create(ev)
        SqlQuantitativeEvidenceRepository(s).create_many(table_facts(bundle.rows))
    with session_scope() as s:
        indexed = {ev.id: SqlQuantitativeEvidenceRepository(s).list_by_evidence(ev.id)
                   for ev in bundle.evidence}
    assert [(f.train_dataset, f.dataset) for f in next(iter(indexed.values()))] == [
        ("SIDD", "DND"), ("GoPro", "DND"), ("GoPro", "SIDD"), ("SIDD", "SIDD"),
    ]
    graph = RunGraph(run_id="axis", question_text="Compare Model-A and Model-B PSNR tested on DND, trained on SIDD",
                     sources=[], evidence=bundle.evidence, claims=[], quantitative=indexed)
    memo = render_memo(graph)
    answer = memo.split("# Table Answer", 1)[1].split("#", 1)[0]
    assert "DND (trained on SIDD)" in answer
    assert "34.2 dB" in answer and "34 dB" in answer and "29.39" not in answer
    assert "SIDD (trained on GoPro)" in memo

    for question in ("Compare Model-A and Model-B PSNR on DND trained on OTS",
                     "Compare Model-A and Model-B PSNR on DND trained on SIDD or GoPro"):
        graph.question_text = question
        answer = render_memo(graph).split("# Table Answer", 1)[1].split("#", 1)[0]
        assert "no unique verified training dataset" in answer and " vs " not in answer
    graph.question_text = "Compare Model-A and Model-B PSNR tested on BSD68, trained on SIDD"
    answer = render_memo(graph).split("# Table Answer", 1)[1].split("#", 1)[0]
    assert "no verified table matches the requested test dataset" in answer and " vs " not in answer
    graph.question_text = "Compare Model-A and Model-B PSNR on DND"
    answer = render_memo(graph).split("# Table Answer", 1)[1].split("#", 1)[0]
    assert "not uniquely aligned" in answer and " vs " not in answer


def test_typed_sigma_rejects_competing_printed_scope_and_requires_test_dataset():
    chunk = _scope_table("sv")
    cols = chunk.table_block.columns
    cols[0].noise_sigma = 50  # Printed: 15.
    cols[1].noise_sigma = 50
    cols[2].noise_sigma, cols[2].raw = 15, "Explicit typed row condition"
    cols[3].noise_sigma, cols[3].dataset = 50, None
    chunk.text = chunk.table_block.to_text()
    facts = table_facts(extract_table_evidence([chunk]).rows)
    assert len(facts) == 4
    assert {(f.dataset, f.noise_sigma, f.col_index) for f in facts} == {
        ("BSD68", 50, 2), ("Urban100", 15, 3),
    }


def test_source_citation_is_retained_in_row_but_not_part_of_method_identity():
    chunk = _scope_table("sv")
    chunk.table_block.rows[0].label = "Model-A [24]"
    chunk.text = chunk.table_block.to_text()
    facts = table_facts(extract_table_evidence([chunk]).rows)
    matched = [f for f in facts if f.row == "Model-A [24]"]
    assert len(matched) == 4 and {f.method for f in matched} == {"Model-A"}
