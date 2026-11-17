"""`prune-html` is explicit: previews are re-downloadable, deleting is not."""

from __future__ import annotations

import os

from research_os.cli import main
from research_os.sources.fetch import prune_html_cache


def _preview(root, name: str, stamp: int) -> None:
    html = root / f"v1h-{name}.html"
    html.write_text("<html><body><p>x</p></body></html>", encoding="utf-8")
    text = root / f"v1h-{name}.txt"
    text.write_text("x", encoding="utf-8")
    for path in (html, text):
        os.utime(path, (stamp, stamp))


def test_prune_keeps_the_newest_and_takes_the_text_with_the_html(tmp_path):
    """Deleting an `.html` but keeping its `.txt` would leave a preview that can
    never be regenerated from cache; both go together."""
    for index, name in enumerate(("a", "b", "c")):
        _preview(tmp_path, name, 1_000 + index)

    removed = prune_html_cache(tmp_path, keep=1)

    assert sorted(p.name for p in tmp_path.iterdir()) == ["v1h-c.html", "v1h-c.txt"]
    assert len(removed) == 4


def test_prune_with_a_larger_keep_removes_nothing(tmp_path):
    _preview(tmp_path, "only", 1_000)
    assert prune_html_cache(tmp_path, keep=10) == []
    assert len(list(tmp_path.iterdir())) == 2


def test_the_cli_command_reports_what_it_removed(tmp_path, capsys):
    for index, name in enumerate(("old", "new")):
        _preview(tmp_path, name, 1_000 + index)

    assert main(["prune-html", "--keep", "1", "--cache-dir", str(tmp_path)]) == 0
    assert "removed 2 file(s)" in capsys.readouterr().out
