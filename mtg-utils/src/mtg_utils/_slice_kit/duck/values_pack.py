# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""values_pack.py <tsv.gz> <out.parquet>: the probe's rows as parquet (run by ``slice-kit values``)."""

import sys

import duckdb
from one_row import one_row

con = duckdb.connect()
tsv, out = (x.replace("'", "''") for x in sys.argv[1:3])
con.execute(
    "CREATE TABLE raw AS SELECT name, oracle_id, board, family, part, unit, side, "
    "TRY_CAST(NULLIF(value,'') AS DOUBLE) AS value, status, words, "
    "CAST(play_weight AS DOUBLE) AS play_weight FROM read_csv("
    f"'{tsv}', delim='\t', header=true, all_varchar=true, quote='\"')"
)
one_row(con, "raw", "figures", sys.argv[1])
con.execute(f"COPY figures TO '{out}' (FORMAT PARQUET)")
