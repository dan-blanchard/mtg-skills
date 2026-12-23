# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""pool_weights.py <pool.parquet|csv> <out.json>: the played pool as a JSON object name ->
play weight (what the probes, which run without duckdb, read)."""

import json
import sys

import duckdb

src, out = sys.argv[1], sys.argv[2]
kind = "parquet" if src.endswith(".parquet") else "csv"
rows = duckdb.execute(f"SELECT name, play_weight FROM read_{kind}(?)", [src]).fetchall()
with open(out, "w") as fh:
    json.dump({n: float(w) for n, w in rows}, fh)
