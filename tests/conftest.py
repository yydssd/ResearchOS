"""Shared pytest fixtures: in-memory SQLite database per test."""

from __future__ import annotations

from pathlib import Path

import pytest

from research_os.storage.database import init_db


@pytest.fixture()
def db():
    """Fresh in-memory database for each test."""
    init_db(url="sqlite:///:memory:")
    yield


def require_artifacts(*paths) -> None:
    """Skip a test whose input is a gitignored report artifact.

    `reports/` is not in the repo by design (it holds generated runs and DBs), so a
    fresh clone cannot run the tests that read frozen artifacts. They used to fail
    with FileNotFoundError, which kept the suite permanently red and forced every
    change to be compared against a hand-kept list of 22 expected failures. A skip
    with a named missing path says the same thing without hiding a real regression.
    """
    missing = [str(path) for path in paths if not Path(path).exists()]
    if missing:
        pytest.skip("gitignored artifact missing: " + ", ".join(missing))
