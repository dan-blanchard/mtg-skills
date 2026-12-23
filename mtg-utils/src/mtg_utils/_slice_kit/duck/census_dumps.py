# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""census_dumps.py A B --bases DIR [--pool FILE] [--family F] [--board B] [--played] [--top N]:
what moved between two proof-kit dumps (``slice-kit census --dumps``)."""

import argparse
import os
import statistics

import duckdb

FAMS = {
    "removal": [
        "theirs",
        "yours",
        "any",
        "theirs_dies",
        "yours_dies",
        "any_dies",
        "theirs_blinks",
        "yours_blinks",
        "any_blinks",
    ],
    "mana": ["mana"],
    "body": ["bodies"],
    "draw": ["gained"],
    "arrivals": ["events"],
}


def resolve(p):
    BASES = a.bases
    for c in (p, os.path.join(BASES, p)):
        if os.path.isdir(c):
            return c
    hits = [d for d in os.listdir(BASES) if d.startswith(p)]
    if len(hits) == 1:
        return os.path.join(BASES, hits[0])
    raise SystemExit(f"no dump folder for {p!r}")


ap = argparse.ArgumentParser()
ap.add_argument("a")
ap.add_argument("b")
ap.add_argument("--bases", required=True, help="the proof kit's baselines folder")
ap.add_argument("--pool", help="the played pool (csv or parquet): needed with --played")
ap.add_argument(
    "--family",
    help="removal|mana|body|draw|arrivals (the cells table) or any family label of the family_values table (e.g. boosts, life, protection)",
)
ap.add_argument("--board")
ap.add_argument("--played", action="store_true")
ap.add_argument("--top", type=int, default=5)
a = ap.parse_args()
if a.played and not a.pool:
    raise SystemExit("--played needs --pool")


def played_names():
    q = f"select name from read_{'parquet' if a.pool.endswith('.parquet') else 'csv'}('{a.pool}') where play_weight > 0"
    return {r[0] for r in duckdb.sql(q).fetchall()}


pa, pb = resolve(a.a), resolve(a.b)
for p in (pa, pb):
    if not os.path.exists(p + "/dump.duckdb"):
        raise SystemExit(f"{p}: no dump.duckdb (proof-kit duck-build <dump> makes it)")
c = duckdb.connect(":memory:")
c.execute("set memory_limit='2GB'; set threads=4")
c.execute(
    f"attach '{pa}/dump.duckdb' as a (read_only); attach '{pb}/dump.duckdb' as b (read_only)"
)
cm = lambda p: (
    open(p + "/COMMIT").read().strip()[:9] if os.path.exists(p + "/COMMIT") else "none"
)
HAS = lambda alias: bool(
    c.execute(
        "select count(*) from duckdb_tables() where database_name=? and table_name='family_values'",
        [alias],
    ).fetchone()[0]
)
both_values = HAS("a") and HAS("b")
if a.family and a.family not in FAMS and not both_values:
    raise SystemExit(
        f"--family {a.family}: not one of {sorted(FAMS)}, and a dump here has no family_values table (a dump of the kit before 2026-12-17: only the five families above)"
    )
old_fams = [a.family] if a.family in FAMS else ([] if a.family else list(FAMS))
cells = [x for f in old_fams for x in FAMS[f]]
cellof = {x: f for f, xs in FAMS.items() for x in xs}
cl = ",".join(f"'{x}'" for x in cells)
bw = f"and board='{a.board}'" if a.board else ""
q = f"""select coalesce(x.name,y.name) n, coalesce(x.board,y.board) bd, coalesce(x.cell,y.cell) cl,
  coalesce(x.value,0) o, coalesce(y.value,0) w
  from (select * from a.cells where cell in ({cl}) {bw}) x
  full join (select * from b.cells where cell in ({cl}) {bw}) y
  on x.name=y.name and x.board=y.board and x.cell=y.cell
  where coalesce(x.value, y.value) is not null"""
rows = c.execute(q).fetchall() if cells else []
if a.played:
    pl = played_names()
    rows = [r for r in rows if r[0] in pl]
pl = played_names() if a.played else set()
print(
    f"A {os.path.basename(pa)[:9]} (commit {cm(pa)})   B {os.path.basename(pb)[:9]} (commit {cm(pb)})   cells: {'played cards' if a.played else 'every card'}; families in dumps: {', '.join(FAMS)} (other families: not in the dump cells)"
)
out = {}
for n, bd, cell, o, w in rows:
    out.setdefault((cellof[cell], cell, bd), []).append((n, o, w))
print(
    f"{'family':8} {'cell':14} {'board':9} {'cards':>6} {'moved':>6} {'->0':>5} {'0->':>5} {'ratio med':>9} {'min':>7} {'max':>7}  largest movers (name: old -> new)"
)
for (fam, cell, bd), v in sorted(out.items()):
    mv = [(n, o, w) for n, o, w in v if abs(w - o) > 1e-9 * max(1.0, abs(o))]
    if not mv:
        print(f"{fam:8} {cell:14} {bd:9} {len(v):6} {0:6}")
        continue
    to0 = sum(1 for n, o, w in mv if w == 0 and o != 0)
    fr0 = sum(1 for n, o, w in mv if o == 0 and w != 0)
    rt = [w / o for n, o, w in mv if o and w]
    top = sorted(mv, key=lambda t: (-abs(t[2] - t[1]), t[0], t[1], t[2]))[: a.top]
    rs = (
        f"{statistics.median(rt):9.3f} {min(rt):7.3f} {max(rt):7.3f}"
        if rt
        else f"{'-':>9} {'-':>7} {'-':>7}"
    )
    print(
        f"{fam:8} {cell:14} {bd:9} {len(v):6} {len(mv):6} {to0:5} {fr0:5} {rs}  "
        + "; ".join(f"{n[:28]}: {o:.3g}->{w:.3g}" for n, o, w in top)
    )


# the family_values table (every family's figures; kits from 2026-12-17): one row per figure,
# keyed (card, board, family, part, unit, place among equals); INFO figures are kept apart
if both_values:
    label = {"body": "creature body", "draw": "card draw"}.get(a.family, a.family)
    only = f"and family = '{label}'" if a.family else ""
    sel = lambda t: (
        f"""select name, board, family, part || case when info then ' (INFO)' else '' end part, unit, value,
      row_number() over (partition by name, board, family, part, unit, info order by ord) k from {t}.family_values
      where value is not null {bw} {only}"""
    )
    q2 = f"""select coalesce(x.name,y.name), coalesce(x.board,y.board), coalesce(x.family,y.family),
      coalesce(x.part,y.part), coalesce(x.unit,y.unit), coalesce(x.value,0), coalesce(y.value,0)
      from ({sel("a")}) x full join ({sel("b")}) y
      on x.name=y.name and x.board=y.board and x.family=y.family and x.part=y.part and x.unit=y.unit and x.k=y.k"""
    rows2 = c.execute(q2).fetchall()
    if a.played:
        rows2 = [r for r in rows2 if r[0] in pl]
    print()
    print(
        "family_values (every family's figures; removal, mana, creature body, card draw and arrivals are also in the cells above): one line per family, board, part and unit"
    )
    out2 = {}
    for n, bd, fam, part, unit, o, w in rows2:
        out2.setdefault((fam, bd, part, unit), []).append((n, o, w))
    print(
        f"{'family':14} {'board':9} {'part':22} {'unit':26} {'cards':>6} {'moved':>6} {'->0':>5} {'0->':>5} {'ratio med':>9}  largest movers (name: old -> new)"
    )
    for (fam, bd, part, unit), v in sorted(out2.items()):
        mv = [(n, o, w) for n, o, w in v if abs(w - o) > 1e-9 * max(1.0, abs(o))]
        if not mv:
            print(f"{fam:14} {bd:9} {part[:22]:22} {unit[:26]:26} {len(v):6} {0:6}")
            continue
        to0 = sum(1 for n, o, w in mv if w == 0 and o != 0)
        fr0 = sum(1 for n, o, w in mv if o == 0 and w != 0)
        rt = [w / o for n, o, w in mv if o and w]
        top = sorted(mv, key=lambda t: (-abs(t[2] - t[1]), t[0], t[1], t[2]))[: a.top]
        rs = f"{statistics.median(rt):9.3f}" if rt else f"{'-':>9}"
        print(
            f"{fam:14} {bd:9} {part[:22]:22} {unit[:26]:26} {len(v):6} {len(mv):6} {to0:5} {fr0:5} {rs}  "
            + "; ".join(f"{n[:28]}: {o:.3g}->{w:.3g}" for n, o, w in top)
        )
elif not a.family:
    print(
        "(a dump here has no family_values table: only the five families above; a dump of the kit from 2026-12-17 holds every family)"
    )
