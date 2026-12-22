"""One row per key in a values file (``_slice_kit/duck/one_row.py``).

``one_row`` is plain SQL on a DB-API-like connection: sqlite stands in for DuckDB,
which is not this package's dependency.
"""

from __future__ import annotations

import importlib.util
import sqlite3

import pytest

from mtg_utils._slice_kit import duckrun

spec = importlib.util.spec_from_file_location("one_row", duckrun.DUCK / "one_row.py")
assert spec is not None
assert spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _raw(*rows):
    con = sqlite3.connect(":memory:")
    con.execute(
        "CREATE TABLE raw (name, oracle_id, board, family, part, unit, side, value, "
        "status, words, play_weight)"
    )
    for name, value, weight in rows:
        con.execute(
            "INSERT INTO raw VALUES (?,'o','limited','mana','p','u','',?,'stated','',?)",
            (name, value, weight),
        )
    return con


def test_equal_rows_of_one_key_are_one_row_with_the_pool_s_weight():
    con = _raw(("Fictional Card", 1.0, 0.0), ("Fictional Card", 1.0, 0.25))
    mod.one_row(con, "raw", "one", "a.parquet")
    got = con.execute("SELECT value, play_weight FROM one").fetchall()
    assert got == [(1.0, 0.25)]


def test_two_rows_of_one_key_that_differ_are_refused_by_name():
    con = _raw(("Fictional Card", 1.0, 0.0), ("Fictional Card", 2.0, 0.0))
    with pytest.raises(SystemExit, match=r"differ, for 1 names: Fictional Card"):
        mod.one_row(con, "raw", "one", "a.parquet")
