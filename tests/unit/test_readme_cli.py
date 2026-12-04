"""README examples must name commands that exist.

A removed command (`memo`) stayed in the README long after `report` replaced it.
This is the cheapest form of the plan's "docs examples into a smoke test": every
`python -m research_os.cli <cmd>` in the README has to be a registered
subcommand.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
README = REPO_ROOT / "README.md"
CLI_CALL = re.compile(r"python -m research_os\.cli\s+([a-z][a-z-]*)")


def _readme_commands() -> set[str]:
    return set(CLI_CALL.findall(README.read_text(encoding="utf-8")))


def test_readme_only_names_registered_cli_commands():
    commands = _readme_commands()
    assert commands, "README should show at least one CLI example"

    proc = subprocess.run(
        [sys.executable, "-m", "research_os.cli", "--help"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert proc.returncode == 0, proc.stderr

    help_text = proc.stdout
    missing = sorted(command for command in commands if command not in help_text)

    assert not missing, f"README names unregistered CLI commands: {missing}"
