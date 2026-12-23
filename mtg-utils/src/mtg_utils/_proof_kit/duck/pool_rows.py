# /// script
# dependencies = ["duckdb==2.0.1"]
# ///
"""pool_rows.py <pool.parquet> <out.jsonl>: the pool's rows as JSON lines
(``proof-kit coverage`` where pyarrow is not importable)."""

import sys

import duckdb

duckdb.read_parquet(sys.argv[1]).create_view("pool")
out = sys.argv[2].replace("'", "''")
duckdb.sql(f"COPY pool TO '{out}' (FORMAT JSON)")
