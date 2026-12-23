# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""twice_cmp.py F1.parquet F2.parquet: the rows of two parquet files compared both ways and by
position (``slice-kit measure twice``). Prints ``<rows> <only in 1> <only in 2> <position mismatches>``
(position mismatches -1 when the sets of rows already differ)."""

import sys

import duckdb

f1, f2 = sys.argv[1], sys.argv[2]


def src(path):
    """A parquet as a table expression: the path quoted as a string literal."""
    return "read_parquet('" + path.replace("'", "''") + "')"


# Aliases and the position column carry a prefix no data column has, and every name is
# quoted: a data column named x, y, i or order (a keyword) must not shadow or break them.
con = duckdb.connect()
con.execute("SET threads = 1")
c1 = con.execute(f"SELECT count(*) FROM {src(f1)}").fetchone()[0]
d12 = con.execute(
    f"SELECT count(*) FROM (SELECT * FROM {src(f1)} EXCEPT ALL SELECT * FROM {src(f2)})"
).fetchone()[0]
d21 = con.execute(
    f"SELECT count(*) FROM (SELECT * FROM {src(f2)} EXCEPT ALL SELECT * FROM {src(f1)})"
).fetchone()[0]
ordd = (
    con.execute(
        f'SELECT count(*) FROM (SELECT row_number() OVER () AS "__kit_i", * FROM {src(f1)}) "__kit_a" '
        f'JOIN (SELECT row_number() OVER () AS "__kit_i", * FROM {src(f2)}) "__kit_b" USING ("__kit_i") '
        f'WHERE "__kit_a"::VARCHAR <> "__kit_b"::VARCHAR'
    ).fetchone()[0]
    if not (d12 or d21)
    else -1
)
print(c1, d12, d21, ordd)
