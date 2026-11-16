"""`run --live` is the one command (§36): question -> discovery -> fetch -> memo.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 4).
"""

from research_os.cli import main
from research_os.config import settings


def test_live_and_source_together_is_refused(capsys):
    """Mixing them builds a work twice for one paper. Refusing is cheaper than
    reconciling duplicates later."""
    code = main(["run", "--question", "q", "--live", "--source", "x.md"])
    assert code == 2
    assert "--live" in capsys.readouterr().err


def test_live_without_a_provider_fails_loudly(capsys, monkeypatch):
    # `settings` is a module-level singleton built at import time, so an env var
    # set inside a test would never reach it. Patch the object, and read the
    # check before `init_db()` so a refusal never touches a database file.
    monkeypatch.setattr(settings, "search_providers", "")
    code = main(["run", "--question", "q", "--live"])
    assert code == 2
    assert "provider" in capsys.readouterr().err.lower()
