# /// script
# dependencies = ["duckdb>=1.1", "polars>=1.20", "pyarrow>=18"]
# ///
"""prereview_census.py A.parquet B.parquet FAMILY SEED: what moved between two values files, as
JSON (``slice-kit pre-review``'s census: cells, a per-family-and-board table, top and random movers)."""

import json
import sys

import duckdb

pa, pb, fam, seed = sys.argv[1:5]
con = duckdb.connect()
for t, p in (("a", pa), ("b", pb)):
    dup = con.execute(
        f"SELECT name, board, family, coalesce(part,''), coalesce(unit,''), count(*) FROM read_parquet('{p}') "
        "GROUP BY ALL HAVING count(*) > 1 ORDER BY ALL LIMIT 1"
    ).fetchall()
    if dup:
        sys.exit(
            f"{p}: the values file holds the key (name, board, family, part, unit) {dup[0][:5]} "
            f"{dup[0][5]} times: a broken values file; stop"
        )
    con.execute(
        f"CREATE TABLE {t} AS SELECT name, board, family, coalesce(part,'') part, coalesce(unit,'') unit, value, coalesce(status,'') status, coalesce(words,'') words, play_weight w FROM read_parquet('{p}')"
    )
con.execute("""CREATE TABLE d AS SELECT coalesce(a.name,b.name) name, coalesce(a.board,b.board) board, coalesce(a.family,b.family) family, coalesce(a.part,b.part) part, coalesce(a.unit,b.unit) unit, coalesce(b.w,a.w) w,
 a.value av, b.value bv, coalesce(a.status,'') ast, coalesce(b.status,'') bst, coalesce(a.words,'') aw, coalesce(b.words,'') bw
 FROM a FULL JOIN b USING (name, board, family, part, unit)""")
con.execute("""CREATE TABLE dd AS SELECT *, ((av IS NULL) <> (bv IS NULL)) OR (av IS NOT NULL AND bv IS NOT NULL AND abs(av-bv) > 1e-9*greatest(abs(av),abs(bv),1e-12)) OR ast<>bst OR aw<>bw AS differs,
 CASE WHEN av IS NOT NULL AND bv IS NOT NULL AND av<>0 THEN abs(bv-av)/abs(av) END rel FROM d""")
out = {}
out["cells"] = con.execute(
    "SELECT count(*), count(*) FILTER (differs) FROM dd"
).fetchall()[0]
out["table"] = con.execute(
    "SELECT family, board, count(*) FILTER (differs) differ, count(DISTINCT name) FILTER (differs) cards, round(median(rel) FILTER (differs AND rel IS NOT NULL),4) med_rel, round(max(rel) FILTER (differs),3) max_rel FROM dd GROUP BY ALL HAVING count(*) FILTER (differs) > 0 ORDER BY 1,2"
).fetchall()
if fam:
    sel = f"SELECT name, board, part, av, bv, ast, bst, aw, bw, round(w,5) w FROM dd WHERE differs AND family ILIKE '%{fam}%'"
    out["top"] = con.execute(
        sel + " ORDER BY w DESC NULLS LAST, name, board, family, part, unit LIMIT 10"
    ).fetchall()
    con.execute(f"SELECT setseed({int(seed) / 100.0})")
    out["rand"] = con.execute(
        sel
        + f" ORDER BY hash(name || board || part || '{seed}'), name, board, family, part, unit LIMIT 10"
    ).fetchall()
print(json.dumps(out, default=str))
