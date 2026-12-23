# /// script
# dependencies = []
# ///
"""One row per figure key in a values file, for the DuckDB scripts that write or read one.

A card under several names (a flavour name, a face) is read once a name, so a key can
hold several equal rows: one is kept, with the largest of their play weights (only the
name in the pool carries one). Two rows of one key that differ are refused by name.
"""

import sys

KEY = "name, board, family, coalesce(part,''), coalesce(unit,'')"
SAME = "name, oracle_id, board, family, part, unit, side, value, status, words"  # what makes two rows equal


def one_row(con, source: str, table: str, label: str) -> None:
    """Make ``table`` on ``con`` from ``source`` (a table or ``read_parquet``)."""
    cols = [c[0] for c in con.execute(f"SELECT * FROM {source} LIMIT 0").description]
    weights = ["play_weight", *(["limited_weight"] if "limited_weight" in cols else [])]
    kept = ", ".join(f"max({w}) AS {w}" for w in weights)
    con.execute(
        f"CREATE TABLE {table} AS SELECT {SAME}, {kept} FROM {source} GROUP BY {SAME}"
    )
    bad = con.execute(
        f"SELECT name FROM {table} GROUP BY {KEY} HAVING count(*) > 1"
    ).fetchall()
    if bad:
        names = sorted({r[0] for r in bad})
        sys.exit(
            f"{label}: two rows of one key (name, board, family, part, unit) differ, "
            f"for {len(names)} names: {', '.join(names[:10])}: a broken values file; "
            "stop"
        )
