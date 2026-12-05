"""The traceability verifier must pass a clean run and fail a broken offset."""

from __future__ import annotations

import sqlite3

from scripts.verify_run_traceability import check_traceability


def _db(tmp_path):
    con = sqlite3.connect(tmp_path / "t.db")
    con.execute("create table chunks (id text, text text)")
    con.execute(
        "create table evidence (id text, text text, char_start int, char_end int, chunk_id text)"
    )
    return con


def test_matching_offsets_pass(tmp_path):
    con = _db(tmp_path)
    con.execute("insert into chunks values ('c1', 'AdaIR reaches 31.58 dB on Average.')")
    con.execute(
        "insert into evidence values ('e1', 'AdaIR reaches 31.58 dB', 0, 22, 'c1')"
    )
    counts, failures = check_traceability(con)

    assert counts["offset_ok"] == 1
    assert counts["mismatch"] == 0
    assert failures == []


def test_wrong_offset_is_a_mismatch(tmp_path):
    con = _db(tmp_path)
    con.execute("insert into chunks values ('c1', 'AdaIR reaches 31.58 dB on Average.')")
    # offsets point at a different span than the stored text
    con.execute("insert into evidence values ('e1', 'FReSH-IR 31.11', 0, 14, 'c1')")
    counts, failures = check_traceability(con)

    assert counts["mismatch"] == 1
    assert failures[0][0] == "e1"


def test_missing_chunk_and_offsets_are_counted(tmp_path):
    con = _db(tmp_path)
    con.execute("insert into evidence values ('e1', 'orphan', 0, 6, 'missing')")
    con.execute("insert into chunks values ('c2', 'some text')")
    con.execute("insert into evidence values ('e2', 'some text', null, null, 'c2')")
    counts, _ = check_traceability(con)

    assert counts["no_chunk"] == 1
    assert counts["no_offsets"] == 1
    assert counts["offset_ok"] == 0