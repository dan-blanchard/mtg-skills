# /// script
# dependencies = ["duckdb>=1.1", "polars>=1.20", "pyarrow>=18"]
# ///
"""values_pack.py <tsv.gz> <out.parquet>: the probe's rows as parquet (run by ``slice-kit values``)."""

import sys

import duckdb

duckdb.sql(
    "COPY (SELECT name, oracle_id, board, family, part, unit, side, TRY_CAST(NULLIF(value,'') AS DOUBLE) AS value, "
    "status, words, CAST(play_weight AS DOUBLE) AS play_weight FROM read_csv(?, delim='\t', header=true, "
    "all_varchar=true, quote='\"')) TO ? (FORMAT PARQUET)".replace("?", "'{}'").format(
        sys.argv[1], sys.argv[2]
    )
)
