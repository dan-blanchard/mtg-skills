# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""duck_query.py <db> "SQL" ["SQL" ...]  |  duck_query.py a=<db> b=<db> "SQL" ...

Runs SQL over the dump tables (``duck_build.py``), read-only, and prints each result in
full. <db> is a dump folder holding dump.duckdb, or a .duckdb file. With ONE database the
tables are unqualified (``SELECT * FROM links``); with ``name=<db>`` arguments each is
attached under its name (``a.cells``, ``b.cells``) for comparisons. ``--csv`` prints CSV.
Sets memory_limit 2GB and 4 threads (one heavy process at a time on this machine).
"""

from __future__ import annotations

import os
import sys
import time

import duckdb


def db_path(p):
    p = os.path.abspath(p.rstrip("/"))
    p = p if p.endswith(".duckdb") else os.path.join(p, "dump.duckdb")
    if not os.path.exists(p):
        sys.exit(f"no database: {p} (run duck_build.py on the dump folder)")
    return p


args = sys.argv[1:]
csv = "--csv" in args
args = [a for a in args if a != "--csv"]


def is_db(a):
    name, eq, p = a.partition("=")
    if eq and name.isidentifier():
        return os.path.exists(p)
    return os.path.exists(a)


dbs = []
while args and is_db(args[0]):
    dbs.append(args.pop(0))
if not dbs or not args:
    sys.exit(__doc__)
if len(dbs) == 1 and "=" not in dbs[0]:
    con = duckdb.connect(db_path(dbs[0]), read_only=True)
else:
    con = duckdb.connect()
    for a in dbs:
        name, _, p = a.partition("=")
        con.execute(f"ATTACH '{db_path(p)}' AS {name} (READ_ONLY)")
con.execute("SET memory_limit='2GB'; SET threads=4")
for sql in args:
    t = time.time()
    rel = con.sql(sql)
    if rel is None:
        print(f"-- ok ({time.time() - t:.3f}s)")
        continue
    if csv:
        df = rel.fetchall()
        print(",".join(rel.columns))
        for r in df:
            print(",".join("" if v is None else str(v) for v in r))
    else:
        rel.show(max_rows=100000, max_width=10000, max_col_width=120)
    print(f"-- {time.time() - t:.3f}s")
