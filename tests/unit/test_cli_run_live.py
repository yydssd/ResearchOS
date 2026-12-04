"""`run --live` is the one command (§36): question -> discovery -> fetch -> memo.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 4).
"""

from research_os.cli import main
from research_os.config import settings
from research_os.storage.database import init_db


def test_local_run_with_no_loadable_source_returns_nonzero(tmp_path, monkeypatch, capsys):
    """A missing --source is a failed run, not a successful no-op.

    Before this fix the local branch printed `status: FAILED` and then fell
    through to the shared `return 0`, so batch scripts could not tell the run
    had failed.
    """
    monkeypatch.setattr("research_os.cli.init_db", lambda: init_db("sqlite:///:memory:"))
    code = main([
        "run", "--question", "What results does the evaluation report?",
        "--source", str(tmp_path / "missing.md"),
    ])
    out = capsys.readouterr().out
    assert code == 1
    assert "status: FAILED" in out
    assert "report: (none)" in out


def test_live_and_source_together_is_refused(capsys):
    """Mixing them builds a work twice for one paper. Refusing is cheaper than
    reconciling duplicates later."""
    code = main(["run", "--question", "Does it work?", "--live", "--source", "x.md"])
    assert code == 2
    assert "--live" in capsys.readouterr().err


def test_live_without_a_provider_fails_loudly(capsys, monkeypatch):
    # `settings` is a module-level singleton built at import time, so an env var
    # set inside a test would never reach it. Patch the object, and read the
    # check before `init_db()` so a refusal never touches a database file.
    monkeypatch.setattr(settings, "search_providers", "")
    code = main(["run", "--question", "Does it work?", "--live"])
    assert code == 2
    assert "provider" in capsys.readouterr().err.lower()


def test_question_alone_is_the_one_command_and_refuses_without_a_provider(capsys, monkeypatch):
    """§36's command has no `--live`; without a provider it must refuse before
    creating a run, not leave a CREATED row behind."""
    calls: list[int] = []
    monkeypatch.setattr(settings, "search_providers", "")
    monkeypatch.setattr("research_os.cli.init_db", lambda: calls.append(1))

    code = main(["run", "--question", "Does it work?"])

    assert code == 2
    assert "provider" in capsys.readouterr().err.lower()
    assert calls == []


def test_question_alone_with_a_provider_runs_discovery(monkeypatch, capsys):
    """The no-flag command reaches the live discovery call, not just a generic
    refusal: with a provider configured and discovery returning nothing, it
    stops at 'nothing verified'."""
    monkeypatch.setattr(settings, "search_providers", "arxiv")
    monkeypatch.setattr("research_os.cli.init_db", lambda: init_db("sqlite:///:memory:"))
    called: dict[str, str] = {}

    def fake_discovery(self, run_id, **kwargs):
        called["run_id"] = run_id
        return {"queries": ["q"], "candidates": 0, "works": 0, "verified": 0}

    monkeypatch.setattr(
        "research_os.orchestration.supervisor.Supervisor.run_source_discovery", fake_discovery
    )

    code = main(["run", "--question", "Does it work?"])

    assert code == 1
    assert "nothing verified" in capsys.readouterr().err
    assert called["run_id"]
