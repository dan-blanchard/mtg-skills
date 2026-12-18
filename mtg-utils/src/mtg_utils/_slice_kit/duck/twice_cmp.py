# /// script
# dependencies = ["duckdb>=1.1", "polars>=1.20", "pyarrow>=18"]
# ///
"""twice_cmp.py F1.parquet F2.parquet: the rows of two parquet files compared both ways and by
position (``slice-kit measure twice``). Prints ``<rows> <only in 1> <only in 2> <position mismatches>``
(position mismatches -1 when the sets of rows already differ)."""

import sys

import duckdb

f1, f2 = sys.argv[1], sys.argv[2]
con = duckdb.connect()
con.execute("SET threads = 1")
c1 = con.execute(f"SELECT count(*) FROM read_parquet('{f1}')").fetchone()[0]
d12 = con.execute(
    f"SELECT count(*) FROM (SELECT * FROM read_parquet('{f1}') EXCEPT ALL SELECT * FROM read_parquet('{f2}'))"
).fetchone()[0]
d21 = con.execute(
    f"SELECT count(*) FROM (SELECT * FROM read_parquet('{f2}') EXCEPT ALL SELECT * FROM read_parquet('{f1}'))"
).fetchone()[0]
ordd = (
    con.execute(
        f"SELECT count(*) FROM (SELECT row_number() OVER () AS i, * FROM read_parquet('{f1}')) x JOIN (SELECT row_number() OVER () AS i, * FROM read_parquet('{f2}')) y USING (i) WHERE x::VARCHAR <> y::VARCHAR"
    ).fetchone()[0]
    if not (d12 or d21)
    else -1
)
print(c1, d12, d21, ordd)
