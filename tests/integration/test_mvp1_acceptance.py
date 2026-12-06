"""`mvp1_acceptance` must agree with a real run that the §36 items are present."""

from __future__ import annotations

from pathlib import Path

from research_os.orchestration.supervisor import Supervisor
from research_os.storage.database import init_db, session_scope
from scripts.mvp1_acceptance import _section, check_run

QUESTION = "Does the method improve PSNR on the benchmark?"
PAPER = (
    "# Results\n\n"
    "On Rain100H our method improves PSNR by 0.42 dB over the baseline.\n\n"
    "The method adds a degradation-aware gate before the transformer blocks.\n"
)


def _run(tmp_path: Path) -> Path:
    db_path = tmp_path / "acceptance.db"
    init_db(url=f"sqlite:///{db_path}")
    source = tmp_path / "paper.md"
    source.write_text(PAPER, encoding="utf-8")
    with session_scope() as session:
        supervisor = Supervisor(session)
        run = supervisor.create_run(question_text=QUESTION)
        supervisor.run_vertical_slice(
            run_id=run.id,
            sources=[(str(source), "paper.md", "markdown")],
            reports_dir=tmp_path,
        )
    return db_path


def test_a_real_run_passes_every_required_artifact(tmp_path):
    db_path = _run(tmp_path)
    run_id, checks = check_run(db_path)
    assert run_id
    failed = [check for check in checks if not check.ok]
    assert not failed, [(check.name, check.detail) for check in failed]


def test_section_extraction_stops_at_the_next_top_level_heading():
    memo = "# A\n\nbody a\n\n# B\n\nbody b\n"
    assert _section(memo, "# A") == "body a"
    assert _section(memo, "# Missing") == ""
