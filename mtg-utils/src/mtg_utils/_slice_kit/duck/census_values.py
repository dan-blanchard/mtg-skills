# /// script
# dependencies = ["duckdb>=1.1", "polars>=1.20", "pyarrow>=18"]
# ///
"""census_values.py A.parquet B.parquet [--family F] [--board B] [--top N] [--seed S]: diff two values parquets
(``slice-kit census``; run by ``uv run --script``: duckdb is not this package's dependency)."""

import argparse
import sys

import duckdb


def show(sql):
    r = con.execute(sql)
    cols = [c[0] for c in r.description]
    rows = [
        [
            ("" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v)))
            for v in row
        ]
        for row in r.fetchall()
    ]
    w = [
        max(len(c), *(len(x[i]) for x in rows)) if rows else len(c)
        for i, c in enumerate(cols)
    ]
    print("  ".join(c.ljust(w[i]) for i, c in enumerate(cols)))
    for x in rows:
        print("  ".join(v.ljust(w[i]) for i, v in enumerate(x)))


ap = argparse.ArgumentParser()
ap.add_argument("a")
ap.add_argument("b")
ap.add_argument("--family")
ap.add_argument("--board")
ap.add_argument("--top", type=int, default=15)
ap.add_argument("--seed", type=int, default=1)
x = ap.parse_args()
con = duckdb.connect()
flt = "TRUE"
if x.family:
    flt += f" AND family ILIKE '%{x.family.replace(chr(39), '')}%'"
if x.board:
    flt += f" AND board = '{x.board.replace(chr(39), '')}'"
for t, p in (("a", x.a), ("b", x.b)):
    dup = con.execute(
        f"SELECT name, board, family, coalesce(part,''), coalesce(unit,''), count(*) FROM read_parquet('{p}') "
        f"WHERE {flt} GROUP BY ALL HAVING count(*) > 1 ORDER BY ALL LIMIT 1"
    ).fetchall()
    if dup:
        sys.exit(
            f"{p}: the values file holds the key (name, board, family, part, unit) {dup[0][:5]} "
            f"{dup[0][5]} times: a broken values file; stop"
        )
    con.execute(
        f"CREATE TABLE {t} AS SELECT name, board, family, coalesce(part,'') AS part, coalesce(unit,'') AS unit, value, coalesce(status,'') AS status, "
        f"coalesce(words,'') AS words, play_weight AS w FROM read_parquet('{p}') WHERE {flt}"
    )
con.execute("""CREATE TABLE j AS SELECT coalesce(a.name,b.name) name, coalesce(a.board,b.board) board, coalesce(a.family,b.family) family,
  coalesce(a.part,b.part) part, coalesce(a.unit,b.unit) unit, coalesce(b.w,a.w) w,
  a.value av, b.value bv, coalesce(a.status,'') ast, coalesce(b.status,'') bst, coalesce(a.words,'') aw, coalesce(b.words,'') bw,
  (a.name IS NOT NULL) ina, (b.name IS NOT NULL) inb
  FROM a FULL JOIN b USING (name, board, family, part, unit)""")
con.execute("""CREATE TABLE d AS SELECT *,
  (av IS NULL AND bv IS NOT NULL) gained, (av IS NOT NULL AND bv IS NULL) lost,
  (av IS NOT NULL AND bv IS NOT NULL AND ast <> bst) stat, (aw <> bw) word,
  (av IS NOT NULL AND bv IS NOT NULL AND abs(av-bv) > 1e-9*greatest(abs(av),abs(bv),1e-12)) val,
  CASE WHEN av IS NOT NULL AND bv IS NOT NULL AND av <> 0 THEN abs(bv-av)/abs(av) END rel FROM j""")
con.execute(
    "CREATE TABLE dd AS SELECT *, (gained OR lost OR stat OR word OR val) AS differs FROM d"
)
n = con.execute("SELECT count(*), count(*) FILTER (differs) FROM dd").fetchall()[0]
print(f"A {x.a}\nB {x.b}\ncells compared {n[0]}, differ {n[1]}")
if n[1] == 0:
    print("no cell differs")
else:
    show("""SELECT family, board, count(*) cells, count(*) FILTER (differs) differ, count(DISTINCT name) FILTER (differs) cards,
      round(median(rel) FILTER (differs AND rel IS NOT NULL),4) med_rel, round(max(rel) FILTER (differs),3) max_rel,
      count(*) FILTER (gained) gained, count(*) FILTER (lost) lost, count(*) FILTER (stat) status_chg, count(*) FILTER (word) word_chg
      FROM dd GROUP BY ALL HAVING count(*) FILTER (differs) > 0 ORDER BY 1,2""")
    if x.family:
        sel = """SELECT name, board, part, unit, av, bv, ast, bst, left(aw,30) aw, left(bw,30) bw, round(w,5) w FROM dd WHERE differs"""
        print(f"\ntop {x.top} movers by play weight")
        show(
            f"{sel} ORDER BY w DESC NULLS LAST, name, board, family, part, unit LIMIT {x.top}"
        )
        print(f"\nrandom 10 (seed {x.seed})")
        con.execute(f"SELECT setseed({x.seed / 100.0})")
        show(
            f"{sel} ORDER BY hash(name || board || part || '{x.seed}'), name, board, family, part, unit LIMIT 10"
        )
