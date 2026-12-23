# /// script
# dependencies = ["duckdb==2.0.1", "polars==2.2.0", "pyarrow==26.0.1"]
# ///
"""TEMPLATE measurement (docs/slice-kit.md): copy (``slice-kit measure template OUT.py``), then change PLAN / per-set SQL / merge. As shipped its
figure is the plain kill spell's rate by set and by timing (the data's standing answer, a test of the scaffold).

UNIT: one single cast (n_listed = 1, not inferred) of a card on card_groups e89d2565 `a0_clean`, the user's, STX out.
POPULATION: strict games, the user's casts of the plain sorcery-speed kill list. COMPARED AGAINST: [0.92, 0.96].
No outcome column. Run:  python template.py --sets KTK,DMU [--memory 1500MB] [--force] [--rerun] [--out DIR]
(run it with the one shared interpreter that has the script's dependencies (``--python`` /
``$MTG_SKILLS_MEASURE_PYTHON`` for ``measure twice``) and ``PYTHONPATH=<checkout>/mtg-utils/src``,
never ``uv run <script>``; one set a fresh process; outputs written once)."""

import duckdb

from mtg_utils._slice_kit.measure import scaffold as sc

A = sc.args()


def part_sql(con, S):
    """The per-set step: SQL text; rows are written in a total order (ORDER BY ALL) by the scaffold."""
    con.execute(
        f"CREATE OR REPLACE TEMP VIEW ka_groups AS SELECT * FROM read_parquet('{sc.ka_groups()}')"
    )
    return f"""SELECT c.set, c.timing, count(*) AS casts, {sc.exact_sum("k.k_lost * (c.opp_before + c.opp_nentered > 0)::INT")} AS removed
        FROM casts c JOIN control() k USING (set, game, seq) JOIN ka_groups g ON g.set = c.set AND g.arena_id = c.c
        WHERE g.a0_clean AND g.set <> 'STX' AND c.caster = 'user' AND c.n_listed = 1 AND NOT c.cast_inferred GROUP BY ALL"""


todo = [s for s in A.sets.split(",") if s] or sc.sets()
if not sc.is_worker():
    ka = {}
    for S in todo:  # the known answer FIRST, one set a connection; a FAIL stops the run
        con = sc.connect([S], A.memory)
        ka[S] = sc.known_answer_kill(
            con, lo=0, hi=2
        )  # per set: information only (a set's few cards); the pool is checked
        con.close()
        r = ka[S]["rate"]
        print(
            f"known answer {S}: {ka[S]['casts']} casts, rate "
            + (f"{r:.4f}" if r is not None else "n/a (no plain kill card in this set)")
        )
    pool = sc.known_answer_pool(ka, len(todo))
    print(
        f"known answer pooled: {pool['casts']} casts, rate {pool['rate']:.4f}, range {pool['range']}  PASS"
    )

sc.per_set(part_sql, A.out, "kill", set_list=todo)  # workers exit inside

con = duckdb.connect()
files = sorted(f"{A.out}/kill.{S}.parquet" for S in todo)
con.execute(f"CREATE VIEW kill AS SELECT * FROM read_parquet({files!r})")
by_set = con.execute(
    "SELECT set, sum(casts), sum(removed::DECIMAL(38,18))::DOUBLE FROM kill GROUP BY set ORDER BY set"
).fetchall()
by_tim = con.execute(
    "SELECT timing, sum(casts), sum(removed::DECIMAL(38,18))::DOUBLE FROM kill GROUP BY timing ORDER BY timing"
).fetchall()
obj = {
    "ka": {S: ka[S] for S in sorted(ka)},
    "ka_pooled": pool,
    "by_set": {s: {"casts": int(n), "removed": r, "rate": r / n} for s, n, r in by_set},
    "by_timing": {t: {"casts": int(n), "rate": r / n} for t, n, r in by_tim},
}
lines = [
    "The plain kill spell's removals per cast, by set (known answer: pooled about 0.94 over 26 sets).",
    "",
]
lines += [f"{s}: {n:,} casts, {r / n:.4f} creatures a cast" for s, n, r in by_set]
sc.write_outputs(
    A.out, lines, obj, [__file__, sc.__file__, sc.ka_groups()], name="kill"
)
print("outputs written to", A.out)
