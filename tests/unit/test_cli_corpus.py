"""`corpus` is the answer to "can this checkout run the benchmarks?".

The corpus is third-party PDFs/HTML and stays out of git, so the command has to
distinguish a missing file from a hash mismatch and say which path is at fault.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from research_os.cli import main


def _task_file(tmp_path: Path, *, sha: str | None, include_missing: bool = True) -> Path:
    good = tmp_path / "paper.md"
    good.write_text("# Results\n\nPSNR improves by 0.4 dB.\n", encoding="utf-8")
    sources = [
        {
            "key": "good",
            "title": "Good Paper",
            "path": str(good),
            "sha256": sha,
            "source_type": "markdown",
        }
    ]
    if include_missing:
        sources.append(
            {
                "key": "gone",
                "title": "Missing Paper",
                "path": str(tmp_path / "gone.pdf"),
                "source_type": "pdf",
            }
        )
    task_dir = tmp_path / "tasks"
    task_dir.mkdir()
    (task_dir / "t1.json").write_text(
        json.dumps(
            {
                "id": "t1",
                "question": "Does the method improve PSNR?",
                "sources": sources,
            }
        ),
        encoding="utf-8",
    )
    return task_dir


def test_corpus_reports_missing_and_hash_mismatch_without_strict(tmp_path, capsys):
    task_dir = _task_file(tmp_path, sha="0" * 64)
    assert main(["corpus", "--tasks", str(task_dir)]) == 0
    out = capsys.readouterr().out
    assert "0/2" in out
    assert "gone" in out and "missing" in out
    assert "good" in out and "sha256 mismatch" in out


def test_strict_turns_any_unusable_source_into_exit_one(tmp_path, capsys):
    task_dir = _task_file(tmp_path, sha=None)
    assert main(["corpus", "--tasks", str(task_dir)]) == 0
    capsys.readouterr()
    assert main(["corpus", "--tasks", str(task_dir), "--strict"]) == 1
    assert "gone" in capsys.readouterr().out


def test_json_rows_carry_the_hash_so_another_machine_can_verify(tmp_path, capsys):
    task_dir = _task_file(tmp_path, sha=None, include_missing=False)
    sha = hashlib.sha256((tmp_path / "paper.md").read_bytes()).hexdigest()
    # Rewrite the one source with the hash of what actually landed on disk
    # (write_text translates newlines on Windows).
    path = task_dir / "t1.json"
    task = json.loads(path.read_text(encoding="utf-8"))
    task["sources"][0]["sha256"] = sha
    path.write_text(json.dumps(task), encoding="utf-8")

    assert main(["corpus", "--tasks", str(task_dir), "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows == [
        {
            "task": "t1",
            "source_key": "good",
            "path": str(tmp_path / "paper.md"),
            "status": "ok",
            "arxiv_id": None,
            "sha256": sha,
        }
    ]
