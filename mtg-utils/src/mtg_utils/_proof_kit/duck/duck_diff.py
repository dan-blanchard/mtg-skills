# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""duck_diff.py <base> <head> [--rows N]: two kit dumps compared as queries over their DuckDB
tables (``duck_build.py``). <base> / <head>: a dump folder holding dump.duckdb, or a .duckdb.

The same comparisons ``verdict.py`` makes, with the same counts, and the detail behind them:
  NUMBERS     cards moved per value (any board), then per value and board, with both values;
  LINK FACTS  cards whose links differ per family (leave, death, draw, mana, body, waits,
              labels), then per family and FIELD (cards and links), links added or removed;
  LANES       cards whose lanes.json row differs; lane rows added / removed by lane;
  NEED PAGES  per board: needs on one side only, pages changed in order, per-card values
              changed, commanders' need lists; and for each changed page its top-25 change.
It does NOT replace verdict.py: verdict.py stays the gate (it also checks the table scan and
the stamps in full, and its VERDICT line is the one a scoring run is decided on). The two
must agree on every count; if they ever do not, believe verdict.py and report the diff.

--rows N: how many detail rows to print per section (default 30; 0 = all).
"""

from __future__ import annotations

import os
import sys
import time

import duckdb

args = sys.argv[1:]
ROWS = 30
if "--rows" in args:
    i = args.index("--rows")
    ROWS = int(args[i + 1])
    del args[i : i + 2]
if len(args) != 2:
    sys.exit(__doc__)
paths = []
for p in args:
    p = os.path.abspath(p.rstrip("/"))
    paths.append(p if p.endswith(".duckdb") else os.path.join(p, "dump.duckdb"))
    if not os.path.exists(paths[-1]):
        sys.exit(f"no database: {paths[-1]} (run duck_build.py on the dump folder)")
T0 = time.time()
con = duckdb.connect()
con.execute("SET memory_limit='2GB'; SET threads=4")
con.execute(f"ATTACH '{paths[0]}' AS a (READ_ONLY)")
con.execute(f"ATTACH '{paths[1]}' AS b (READ_ONLY)")
LIM = "" if ROWS == 0 else f" LIMIT {ROWS}"
TIMES = []


def q(sql):
    t = time.time()
    r = con.execute(sql).fetchall()
    TIMES.append(time.time() - t)
    return r


def show(title, sql):
    """One detail section: ``rel.show(max_rows=...)`` as duck_query.py prints, so ``--rows 0``
    shows every row (a plain ``print(rel)`` cuts a section over 40 rows to 20 shown)."""
    t = time.time()
    rel = con.sql(sql)
    print(title)
    (rel.limit(ROWS) if ROWS else rel).show(
        max_rows=ROWS or 10**9, max_width=10000, max_col_width=120
    )
    TIMES.append(time.time() - t)


def meta(side, name):
    r = q(f"SELECT value FROM {side}.meta WHERE name = '{name}'")
    return r[0][0] if r else None


print(f"BASE {paths[0]}\nHEAD {paths[1]}")
for side in ("a", "b"):
    print(
        f"  {side}: SRCHASH {meta(side, 'SRCHASH')} COMMIT {meta(side, 'COMMIT')} DONE {'yes' if meta(side, 'DONE') else 'NO'}"
        f"{' QUICK' if meta(side, 'QUICK') else ''}"
    )
notes = []
for s in ("KITHASH", "DATA"):
    if meta("a", s) != meta("b", s):
        notes.append(
            f"{s} differs ({meta('a', s)} vs {meta('b', s)}): verdict.py calls such a pair PROOF NOT VALID"
        )
for side in ("a", "b"):
    if not meta(side, "DONE"):
        notes.append(f"{side} has no DONE")
for n in notes:
    print("  NOTE:", n)

# ------------------------------------------------------------------ NUMBERS
# kit v2: a cell kind only one dump holds (the v2 cells against a dump made before v2) is
# "not in base" / "not in head", no difference (verdict.py's reading); compared on the rest
only = {
    side: [
        r[0]
        for r in con.execute(
            f"SELECT DISTINCT cell FROM {side}.cells EXCEPT SELECT DISTINCT cell FROM {other}.cells ORDER BY 1"
        ).fetchall()
    ]
    for side, other in (("a", "b"), ("b", "a"))
}


def why_not(other):
    """Why a dump lacks cells the other holds: a QUICK dump holds no tier b (poolx.json's
    cells); a dump made before kit v2 holds none of v2's cells."""
    quick = meta(other, "QUICK") or (meta(other, "KITHASH") or "").startswith(
        "QUICK-not-a-full-dump:"
    )
    return (
        "the other is a quick dump: tier b is in full dumps only"
        if quick
        else "the other dump was made before kit v2"
    )


for side, other, word in (("a", "b", "base"), ("b", "a", "head")):
    if only[side]:
        print(
            f"  NOTE: cells only in {word} ({why_not(other)}): {', '.join(only[side])}: not compared"
        )
con.execute("""CREATE TEMP TABLE cell_moves AS
    SELECT coalesce(x.name, y.name) AS name, coalesce(x.board, y.board) AS board, coalesce(x.cell, y.cell) AS cell,
           x.value AS base_value, y.value AS head_value, x.answer AS base_answer, y.answer AS head_answer
    FROM a.cells x FULL JOIN b.cells y USING (name, board, cell)
    WHERE (x.value IS DISTINCT FROM y.value OR x.answer IS DISTINCT FROM y.answer
           OR x.name IS NULL OR y.name IS NULL)
      AND coalesce(x.cell, y.cell) IN (SELECT DISTINCT cell FROM a.cells INTERSECT SELECT DISTINCT cell FROM b.cells)""")
n_cards = q("SELECT count(*) FROM a.cards WHERE in_pool")[0][0]
n_cells = q("SELECT count(*) FROM a.cells x JOIN b.cells y USING (name, board, cell)")[
    0
][0]
per = q("SELECT cell, count(DISTINCT name) FROM cell_moves GROUP BY cell ORDER BY cell")
print(
    f"NUMBERS: {n_cards} cards, {n_cells} cells; cards moved per value: "
    + (", ".join(f"{c} {n}" for c, n in per) or "none")
)
if per:
    show(
        "  per value and board (cards):",
        "PIVOT (SELECT cell, board, name FROM cell_moves) ON board USING count(DISTINCT name) GROUP BY cell ORDER BY cell",
    )
    show(
        "  the moves (both values):",
        """SELECT cell, name, board, coalesce(base_value::VARCHAR, base_answer::VARCHAR) AS base,
            coalesce(head_value::VARCHAR, head_answer::VARCHAR) AS head FROM cell_moves ORDER BY cell, name, board""",
    )
cards_xor = q("""SELECT count(*) FROM (SELECT name FROM a.cards WHERE in_pool EXCEPT SELECT name FROM b.cards WHERE in_pool)
                 UNION ALL SELECT count(*) FROM (SELECT name FROM b.cards WHERE in_pool EXCEPT SELECT name FROM a.cards WHERE in_pool)""")
if any(c for (c,) in cards_xor):
    print(
        f"  NOTE: pool card sets differ: {cards_xor[0][0]} in base only, {cards_xor[1][0]} in head only"
    )


# ------------------------------------------------------------------ LINK FACTS
def plan(side, tbl):
    """(group, field) -> (col, kind, sql) on one side."""
    out = {}
    for field, col, kind, sql, groups in q(
        f"SELECT field, col, kind, sql_type, groups FROM {side}.link_fields WHERE tbl = '{tbl}'"
    ):
        for g in groups:
            out[(g, field)] = (col, kind, sql)
    return out


def changed_fields_sql(tbl, keys, group_expr_x, groups):
    """A query giving, per pair of records joined on ``keys``, the list of fields that differ
    (presence, value), plus '<added>' / '<removed>' for a record on one side only."""
    pa_, pb_ = plan("a", tbl), plan("b", tbl)
    fields = sorted({f for _, f in pa_} | {f for _, f in pb_})
    cases = []
    for g in groups:
        for f in fields:
            ca, cb = pa_.get((g, f)), pb_.get((g, f))
            if ca is None and cb is None:
                continue
            fl = f.replace("'", "''")
            pres_a = f"NOT list_contains(x.absent, '{fl}')" if ca else "false"
            pres_b = f"NOT list_contains(y.absent, '{fl}')" if cb else "false"
            if ca and cb and ca[1] == cb[1]:
                val = f'x."{ca[0]}" IS DISTINCT FROM y."{cb[0]}"'
                if ca[1] == "num":
                    val = f'({val} OR x."{ca[0]}_is_int" IS DISTINCT FROM y."{cb[0]}_is_int")'
                elif ca[1] in ("json", "raw"):
                    val = f'x."{ca[0]}"::VARCHAR IS DISTINCT FROM y."{cb[0]}"::VARCHAR'
            elif ca and cb:  # the ladder typed the field differently on the two sides
                val = f'to_json(x."{ca[0]}")::VARCHAR IS DISTINCT FROM to_json(y."{cb[0]}")::VARCHAR'
            else:
                val = "false"
            cases.append(
                f"CASE WHEN {group_expr_x} = '{g}' AND (({pres_a}) <> ({pres_b}) OR (({pres_a}) AND {val})) THEN '{fl}' END"
            )
    on = " AND ".join(f"x.{k} = y.{k}" for k in keys)
    sel = ", ".join(f"coalesce(x.{k}, y.{k}) AS {k}" for k in keys)
    lst = (
        "list_filter([" + ", ".join(cases) + "], lambda v: v IS NOT NULL)"
        if cases
        else "[]::VARCHAR[]"
    )
    return f"""SELECT {sel},
        CASE WHEN x.{keys[0]} IS NULL THEN ['<added>'] WHEN y.{keys[0]} IS NULL THEN ['<removed>'] ELSE {lst} END AS fields
        FROM a.{tbl} x FULL JOIN b.{tbl} y ON {on}"""


FAMS = ("leave", "death", "draw", "mana", "body")
con.execute(f"""CREATE TEMP TABLE link_changes AS
    SELECT * FROM ({changed_fields_sql("links", ("name", "family", "idx"), "coalesce(x.family, y.family)", FAMS)})
    WHERE len(fields) > 0""")
# the leave links' three label booleans are part of the leave entry in facts.jsonl.gz
con.execute("""INSERT INTO link_changes
    SELECT name, family, idx, list_filter([CASE WHEN x.removes IS DISTINCT FROM y.removes THEN '<removes>' END,
                                           CASE WHEN x.sweeps IS DISTINCT FROM y.sweeps THEN '<sweeps>' END,
                                           CASE WHEN x.makes_you_sacrifice IS DISTINCT FROM y.makes_you_sacrifice THEN '<makes_you_sacrifice>' END],
                                          lambda v: v IS NOT NULL)
    FROM a.links x JOIN b.links y USING (name, family, idx)
    WHERE family = 'leave' AND (x.removes IS DISTINCT FROM y.removes OR x.sweeps IS DISTINCT FROM y.sweeps
                                OR x.makes_you_sacrifice IS DISTINCT FROM y.makes_you_sacrifice)""")
con.execute(f"""CREATE TEMP TABLE wait_changes AS
    SELECT * FROM ({changed_fields_sql("waits", ("name", "idx"), "coalesce(x.kind, y.kind)", ("death", "leave"))})
    WHERE len(fields) > 0""")
con.execute("""INSERT INTO wait_changes SELECT name, idx, ['<kind or pays_off_your_sacrifice>']
    FROM a.waits x JOIN b.waits y USING (name, idx)
    WHERE x.kind IS DISTINCT FROM y.kind OR x.pays_off_your_sacrifice IS DISTINCT FROM y.pays_off_your_sacrifice""")
con.execute(f"""CREATE TEMP TABLE label_link_changes AS
    SELECT * FROM ({changed_fields_sql("labels_outlet_links", ("name", "idx"), "''", ("",))}) WHERE len(fields) > 0
    UNION ALL
    SELECT * FROM ({changed_fields_sql("labels_payoff_waits", ("name", "idx"), "''", ("",))}) WHERE len(fields) > 0""")
con.execute("""CREATE TEMP TABLE label_bool_changes AS
    SELECT coalesce(x.name, y.name) AS name FROM a.labels x FULL JOIN b.labels y USING (name)
    WHERE x.is_removal IS DISTINCT FROM y.is_removal OR x.is_sweep IS DISTINCT FROM y.is_sweep
       OR x.is_sacrifice_outlet IS DISTINCT FROM y.is_sacrifice_outlet OR x.name IS NULL OR y.name IS NULL""")
con.execute("""CREATE TEMP TABLE error_changes AS
    SELECT coalesce(x.name, y.name) AS name, coalesce(x.field, y.field) AS field
    FROM (SELECT * FROM a.dump_errors WHERE file = 'facts.jsonl.gz') x
    FULL JOIN (SELECT * FROM b.dump_errors WHERE file = 'facts.jsonl.gz') y USING (name, field)
    WHERE x.message IS DISTINCT FROM y.message""")
con.execute("""CREATE TEMP TABLE fact_cards AS
    SELECT DISTINCT name, family FROM link_changes
    UNION SELECT DISTINCT name, 'waits' FROM wait_changes
    UNION SELECT name, 'labels' FROM label_bool_changes
    UNION SELECT name, 'labels (link facts under a label only)' FROM
        (SELECT DISTINCT name FROM label_link_changes EXCEPT SELECT name FROM label_bool_changes)
    UNION SELECT name, field FROM error_changes""")
fam = q("SELECT family, count(DISTINCT name) FROM fact_cards GROUP BY 1 ORDER BY 1")
tot = q("SELECT count(DISTINCT name) FROM fact_cards")[0][0]
errs = q(
    "SELECT 'base', count(*) FROM a.dump_errors UNION ALL SELECT 'head', count(*) FROM b.dump_errors"
)
print(
    f"LINK FACTS: cards differing {tot}; "
    + (", ".join(f"{k} {n}" for k, n in fam) or "none")
    + f"; loose or errored (dump_errors rows): base {errs[0][1]}, head {errs[1][1]}"
)
if tot:
    show(
        "  per family and field (cards, links):",
        """SELECT family, field, count(DISTINCT name) AS cards, count(*) AS links
        FROM (SELECT name, family, unnest(fields) AS field FROM link_changes) GROUP BY ALL ORDER BY family, cards DESC, field""",
    )
    show(
        "  waits per field:",
        "SELECT field, count(DISTINCT name) AS cards FROM (SELECT name, unnest(fields) AS field FROM wait_changes) GROUP BY ALL ORDER BY cards DESC",
    )
    show(
        "  the cards (families):",
        "SELECT name, list(family ORDER BY family) AS families FROM fact_cards GROUP BY name ORDER BY name",
    )

# ------------------------------------------------------------------ LANES
con.execute("""CREATE TEMP TABLE lane_rows_changed AS
    SELECT coalesce(x.name, y.name) AS name, coalesce(x.signal, y.signal) AS signal,
           CASE WHEN x.name IS NULL THEN 'added' ELSE 'removed' END AS change
    FROM a.lanes x FULL JOIN b.lanes y USING (name, signal) WHERE x.name IS NULL OR y.name IS NULL""")
cc = (
    "own_land_colors",
    "mana_source",
    "color_sources",
    "is_land",
    "is_creature",
    "land_fetch_profile",
    "makes_tokens_repeatedly",
    "limited_closer_reason",
    "in_lanes",
)
con.execute(f"""CREATE TEMP TABLE lane_cards AS
    SELECT name FROM (SELECT name, list(signal ORDER BY idx) AS s FROM a.lanes GROUP BY name) x
        FULL JOIN (SELECT name, list(signal ORDER BY idx) AS s FROM b.lanes GROUP BY name) y USING (name)
        WHERE x.s IS DISTINCT FROM y.s
    UNION SELECT coalesce(x.name, y.name) FROM a.cards x FULL JOIN b.cards y USING (name)
        WHERE {" OR ".join(f"x.{c} IS DISTINCT FROM y.{c}" for c in cc)}
    UNION SELECT coalesce(x.name, y.name) FROM (SELECT * FROM a.dump_errors WHERE file = 'lanes.json') x
        FULL JOIN (SELECT * FROM b.dump_errors WHERE file = 'lanes.json') y USING (name, field)
        WHERE x.message IS DISTINCT FROM y.message""")
nl = q("SELECT count(*) FROM lane_cards")[0][0]
ln = [r[0] for r in q(f"SELECT name FROM lane_cards ORDER BY name LIMIT 25")]
lerr = q("""SELECT (SELECT count(DISTINCT name) FROM a.dump_errors WHERE file = 'lanes.json'),
                   (SELECT count(DISTINCT name) FROM b.dump_errors WHERE file = 'lanes.json')""")[
    0
]
print(
    f"LANES: {q('SELECT count(*) FROM a.cards WHERE in_lanes')[0][0]} cards; changed {nl} {ln}; cards with an ERR value in base {lerr[0]}, in head {lerr[1]}"
)
if nl:
    show(
        "  lane rows added / removed, by lane:",
        """SELECT split_part(signal, '|', 1) || '|' || split_part(signal, '|', 2) || '|' || split_part(signal, '|', 3) AS lane,
        change, count(DISTINCT name) AS cards FROM lane_rows_changed GROUP BY ALL ORDER BY cards DESC""",
    )

# ------------------------------------------------------------------ NEED PAGES
for board, label in (
    ("commander", "Commander board"),
    ("historic_brawl", "Historic Brawl board"),
):
    dumped = [meta(s, f"needs.{board}") == "dumped" for s in ("a", "b")]
    if not all(dumped):
        print(f"NEED PAGES ({label}): not dumped on both sides")
        continue
    con.execute(f"""CREATE OR REPLACE TEMP TABLE np AS
        SELECT coalesce(x.need_key, y.need_key) AS need_key, x.need_no AS a_no, y.need_no AS b_no,
               coalesce(x.label, y.label) AS label
        FROM (SELECT * FROM a.needs WHERE board = '{board}') x FULL JOIN (SELECT * FROM b.needs WHERE board = '{board}') y USING (need_key)""")
    n_needs = q("SELECT count(*) FROM np WHERE a_no IS NOT NULL")[0][0]
    only = q("SELECT count(*) FROM np WHERE a_no IS NULL OR b_no IS NULL")[0][0]
    con.execute(f"""CREATE OR REPLACE TEMP TABLE pages AS
        WITH pa AS (SELECT need_no, list(name ORDER BY place) AS p FROM a.need_page_rows
                    WHERE board = '{board}' AND place IS NOT NULL GROUP BY need_no),
             pb AS (SELECT need_no, list(name ORDER BY place) AS p FROM b.need_page_rows
                    WHERE board = '{board}' AND place IS NOT NULL GROUP BY need_no)
        SELECT np.need_key, np.label, coalesce(pa.p, []) AS pa, coalesce(pb.p, []) AS pb
        FROM np LEFT JOIN pa ON pa.need_no = np.a_no LEFT JOIN pb ON pb.need_no = np.b_no
        WHERE np.a_no IS NOT NULL AND np.b_no IS NOT NULL""")
    order = q("SELECT count(*) FROM pages WHERE pa IS DISTINCT FROM pb")[0][0]
    # values: the head's rows keyed by the base's need number (need_key matched once, in np)
    vals = q(f"""WITH x AS (SELECT need_no AS a_no, name, satisfies, weak, strength, breadth, impact
                            FROM a.need_page_rows WHERE board = '{board}'
                            AND need_no IN (SELECT a_no FROM np WHERE b_no IS NOT NULL)),
                      y AS (SELECT np.a_no, r.name, r.satisfies, r.weak, r.strength, r.breadth, r.impact
                            FROM b.need_page_rows r JOIN np ON r.need_no = np.b_no
                            WHERE r.board = '{board}' AND np.a_no IS NOT NULL)
        SELECT count(DISTINCT a_no) FROM x FULL JOIN y USING (a_no, name)
        WHERE x.name IS NULL OR y.name IS NULL OR x.satisfies IS DISTINCT FROM y.satisfies OR x.weak IS DISTINCT FROM y.weak
           OR x.strength IS DISTINCT FROM y.strength OR x.breadth IS DISTINCT FROM y.breadth
           OR x.impact IS DISTINCT FROM y.impact""")[0][0]
    coms = (
        q(f"""SELECT count(*) FROM (SELECT * FROM a.commander_needs WHERE board = '{board}') x
        FULL JOIN (SELECT * FROM b.commander_needs WHERE board = '{board}') y USING (commander, idx)
        WHERE x.need_key IS DISTINCT FROM y.need_key""")[0][0]
        > 0
    )
    print(
        f"NEED PAGES ({label}): {n_needs} needs; needs on one side only {only}; pages changed in order {order}; "
        f"per-card values changed {vals}; commanders' need lists differ {coms}"
    )
    if order:
        show(
            "  top 25 changes, by page (+ enters, - leaves):",
            """SELECT label,
              list_filter(pb[1:25], lambda c: NOT list_contains(pa[1:25], c)) AS enters,
              list_filter(pa[1:25], lambda c: NOT list_contains(pb[1:25], c)) AS leaves
            FROM pages WHERE pa[1:25] IS DISTINCT FROM pb[1:25] ORDER BY label""",
        )
print(
    f"SUMMARY (verdict.py stays the gate): {len(TIMES)} queries, {time.time() - T0:.1f}s"
)
