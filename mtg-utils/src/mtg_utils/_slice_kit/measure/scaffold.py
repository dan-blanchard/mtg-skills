"""The scaffold every measurement over the replay fact tables starts from (docs/slice-kit.md).

A measurement script outside the repo imports it from the checkout it is run with:

    PYTHONPATH=<checkout>/mtg-utils/src python script.py ...
    from mtg_utils._slice_kit.measure import scaffold as sc

The replay fact tables come from ``$MTG_SKILLS_REPLAY_FACTS`` and the folder holding
``replay_tidy.py`` from ``$MTG_SKILLS_REPLAY_TIDY``; a missing one stops with one line.

It solves what three runs stopped on: a report appended to after its hash was pinned (write_outputs writes ONCE and
never appends); output that differed run to run (threads = 1, rows written in a total order, exact weight sums); a
per-set loop over the memory limit (one set a FRESH process, one connection).

NEVER APPEND to a run's report or JSON: a SHA256SUMS line and a re-derivation both pin the bytes; an appended report
is a different file under the same name and the pinned hash silently stops describing it. A change is a rerun
(--rerun), which moves the old pair to prev/<n>/ and writes a new one.
"""

import argparse
import glob
import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
import time

from mtg_utils._slice_kit import roots

KA_GROUPS_FILE = "card_groups.e89d2565.parquet"  # the standing answer's list (a0_clean), as ka0.py reads it
FLOAT_RULE = (
    "FLOAT RULE: every weight sum is a sum of terms each rounded to 1e-18 (DECIMAL(38,18)), exact and so "
    "independent of order, read back as DOUBLE once; rows are written in a total order; one thread."
)
ARGS = None


def facts_dir():
    """The replay facts folder (``$MTG_SKILLS_REPLAY_FACTS``), or a one-line stop."""
    try:
        return str(roots.replay_facts())
    except roots.KitError as exc:
        raise SystemExit(str(exc)) from exc


def ka_groups():
    """The standing answer's list: ``card_groups.e89d2565.parquet`` in the facts folder."""
    return f"{facts_dir()}/{KA_GROUPS_FILE}"


def args(extra=None, argv=None):
    """Parse the common flags: --sets A,B (default all), --memory (DuckDB memory_limit, default 3GB), --force
    (recompute per-set files), --rerun (replace existing outputs, old pair to prev/<n>/), --out DIR."""
    global ARGS
    p = argparse.ArgumentParser()
    p.add_argument("--sets", default="")
    p.add_argument("--memory", default="3GB")
    p.add_argument("--force", action="store_true")
    p.add_argument("--rerun", action="store_true")
    p.add_argument(
        "--out",
        default=os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "out"),
    )
    p.add_argument("--_worker", default=None, help=argparse.SUPPRESS)
    if extra:
        extra(p)
    ARGS = p.parse_args(argv)
    ARGS.out = os.path.abspath(ARGS.out)
    os.makedirs(ARGS.out, exist_ok=True)
    return ARGS


def is_worker():
    return ARGS is not None and ARGS._worker is not None


def sets():
    """Every set with a turn_state file in the facts folder, sorted."""
    return sorted(
        os.path.basename(f).split(".")[1]
        for f in glob.glob(f"{facts_dir()}/turn_state.*.parquet")
    )


def connect(set_list=None, memory="3GB", tmp=None, card_groups=None, card_draws=None):
    """The facts opened as the README says (replay_tidy.facts), threads = 1, memory_limit `memory`, spill to a temp
    directory under the run's folder (never the facts folder). card_groups / card_draws: name the tuner commit, or None."""
    try:
        tidy = str(roots.replay_tidy())
    except roots.KitError as exc:
        raise SystemExit(str(exc)) from exc
    sys.path.insert(0, tidy)
    import replay_tidy as rt

    con = rt.facts(
        sets=set_list,
        card_groups=card_groups,
        card_draws=card_draws,
        memory_limit=memory,
        threads=1,
    )
    tmp = tmp or os.path.join(ARGS.out if ARGS else ".", "tmp")
    os.makedirs(tmp, exist_ok=True)
    con.execute(f"SET temp_directory = '{tmp}'")
    return con


def exact_sum(expr):
    """SQL text for an order-free exact sum of a float weight: sum((expr)::DECIMAL(38,18))::DOUBLE.
    A float SUM depends on the order rows reach it (parallel or not); each term rounded to 1e-18 and added as a
    decimal does not. Weights that are RATIONALS (c/n, 1/3) are rounded per term (error <= 5e-19 a term): fine for
    sums of up to ~1e9 terms; where an exact ratio matters, sum numerators and denominators as integers and divide
    once. The decimal holds up to ~1e20: a count x count product can overflow."""
    return f"sum(({expr})::DECIMAL(38,18))::DOUBLE"


def known_answer_kill(con, lo=0.92, hi=0.96):
    """The data's standing answer (impact/stay-ends/ka0.py): a plain sorcery-speed kill spell (card_groups e89d2565
    `a0_clean`, STX excluded, the user's single casts: n_listed = 1 AND NOT cast_inferred) removes about 0.94
    creatures a cast: sum(k_lost x (opp_before + opp_nentered > 0)) / count(*) over control(). Pooled over the
    connection's sets (user 0.9367 over 26 sets, TRAPS). Returns {'casts', 'removed', 'rate'}; raises outside [lo, hi]. A set with no a0_clean card (KTK, AFR, DFT, MH3,
    PIO) returns rate None and status UNTESTABLE: pool it with a set that has some, and refuse a run where none answers."""
    con.execute(
        f"CREATE OR REPLACE TEMP VIEW ka_groups AS SELECT * FROM read_parquet('{ka_groups()}')"
    )
    n, r = con.execute("""
        SELECT count(*), coalesce(sum(k.k_lost * (c.opp_before + c.opp_nentered > 0)::INT), 0)
        FROM casts c JOIN control() k USING (set, game, seq)
        JOIN ka_groups g ON g.set = c.set AND g.arena_id = c.c
        WHERE g.a0_clean AND g.set <> 'STX' AND c.caster = 'user' AND c.n_listed = 1 AND NOT c.cast_inferred""").fetchone()
    if not n:  # a set whose list holds no a0_clean card (KTK, AFR, DFT, MH3, PIO) cannot answer: not a pass either
        return {
            "casts": 0,
            "removed": 0.0,
            "rate": None,
            "status": "UNTESTABLE: no a0_clean card in these sets",
        }
    rate = float(r) / n
    if not (lo <= rate <= hi):
        raise RuntimeError(
            f"KNOWN ANSWER FAIL: plain-kill rate {rate:.4f} over {n} casts, outside [{lo}, {hi}]"
        )
    return {"casts": int(n), "removed": float(r), "rate": rate}


def known_answer_pool(
    results, n_sets, lo=0.92, hi=0.96, subset_lo=0.85, subset_hi=1.05
):
    """Pool per-set known_answer_kill results (each run with lo=0, hi=2 so a lone set does not raise) and check the
    pool: [lo, hi] when the run covers >= 20 sets (the 26-set value is 0.9367); on fewer sets the value is only those
    sets' few plain-kill cards (DMU alone: one card, 1.0017), so only the wide sanity range [subset_lo, subset_hi] is
    asserted. Raises when no set answers or the pool is outside. Returns {'casts','rate','range'}."""
    n = sum(r["casts"] for r in results.values())
    if not n:
        raise RuntimeError(
            "KNOWN ANSWER: none of these sets holds a plain kill card: the check answered nothing: STOP"
        )
    rate = sum(r["removed"] for r in results.values()) / n
    a, b = (lo, hi) if n_sets >= 20 else (subset_lo, subset_hi)
    if not (a <= rate <= b):
        raise RuntimeError(
            f"KNOWN ANSWER FAIL: pooled plain-kill rate {rate:.4f} over {n} casts, outside [{a}, {b}]"
        )
    return {"casts": n, "rate": rate, "range": [a, b]}


def _run_one(fn, name, S):
    """Worker body: one connection, one set, rows in a total order (ORDER BY ALL), written atomically."""
    t0 = time.time()
    con = connect([S], ARGS.memory)
    sql = fn(con, S) if callable(fn) else fn.replace("{set}", S)
    path = os.path.join(ARGS.out, f"{name}.{S}.parquet")
    tmpf = path + ".part"
    con.execute(
        f"COPY (SELECT * FROM ({sql}) ORDER BY ALL) TO '{tmpf}' (FORMAT PARQUET)"
    )
    os.replace(tmpf, path)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6  # bytes on macOS
    with open(
        os.path.join(ARGS.out, f"{name}.{S}.stats.json"), "w"
    ) as f:  # the merge never reads this
        json.dump(
            {
                "set": S,
                "seconds": round(time.time() - t0, 1),
                "peak_rss_mb": round(peak),
                "memory_limit": ARGS.memory,
            },
            f,
        )


def per_set(fn_or_sql, out_dir=None, name="part", set_list=None, force=None):
    """Run one set at a time in a FRESH process (this same script, `--_worker SET`), each with one connection:
    fn_or_sql is `fn(con, set) -> SQL text` or SQL text with `{set}`. Writes <out>/<name>.<SET>.parquet with rows in
    a total order (ORDER BY ALL), and <name>.<SET>.stats.json (seconds, peak RSS: never read by a merge). A set whose
    parquet exists is skipped unless --force. In the worker this runs its one set and exits."""
    if is_worker():
        _run_one(fn_or_sql, name, ARGS._worker)
        sys.exit(0)
    out = os.path.abspath(out_dir) if out_dir else ARGS.out
    force = ARGS.force if force is None else force
    todo = set_list or ([s for s in ARGS.sets.split(",") if s] if ARGS.sets else sets())
    for S in todo:
        if os.path.exists(os.path.join(out, f"{name}.{S}.parquet")) and not force:
            print(f"skip {name}.{S} (exists; --force to recompute)")
            continue
        r = subprocess.run(
            [
                sys.executable,
                os.path.abspath(sys.argv[0]),
                *sys.argv[1:],
                "--_worker",
                S,
            ]
        )
        if r.returncode:
            raise RuntimeError(f"worker for {S} failed ({r.returncode})")
        print(
            f"done {name}.{S}: "
            + open(os.path.join(out, f"{name}.{S}.stats.json")).read()
        )
    return [os.path.join(out, f"{name}.{S}.parquet") for S in todo]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_outputs(folder, report_lines, obj, sources, name="result", rerun=None):
    """Write `report.txt` and `<name>.json` ONCE, plus SHA256SUMS. The report opens with PROVISIONAL UNTIL
    RE-DERIVED, the float rule and each source file's sha256 (no timestamps: the same inputs write the same bytes).
    Refuses to overwrite an existing output unless rerun (--rerun), when the old pair (and its SHA256SUMS) moves to
    prev/<n>/ first. Never appends (module docstring)."""
    rerun = (ARGS.rerun if ARGS else False) if rerun is None else rerun
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    names = ["report.txt", f"{name}.json", "SHA256SUMS"]
    old = [n for n in names if os.path.exists(os.path.join(folder, n))]
    if old and not rerun:
        raise FileExistsError(
            f"{folder} already holds {old}: a run's outputs are written once; --rerun moves them to prev/<n>/"
        )
    if old:
        k = 1
        while os.path.exists(os.path.join(folder, "prev", str(k))):
            k += 1
        d = os.path.join(folder, "prev", str(k))
        os.makedirs(d)
        for n in old:
            shutil.move(os.path.join(folder, n), os.path.join(d, n))
    head = ["PROVISIONAL UNTIL RE-DERIVED", FLOAT_RULE, "Sources (sha256):"]
    head += [f"  {sha256(s)}  {os.path.basename(s)}" for s in sources]
    with open(os.path.join(folder, "report.txt"), "w") as f:
        f.write("\n".join(head + [""] + list(report_lines)) + "\n")
    with open(os.path.join(folder, f"{name}.json"), "w") as f:
        json.dump(
            {
                "status": "PROVISIONAL UNTIL RE-DERIVED",
                "float_rule": FLOAT_RULE,
                "result": obj,
            },
            f,
            indent=1,
            sort_keys=True,
        )
        f.write("\n")
    with open(os.path.join(folder, "SHA256SUMS"), "w") as f:
        for n in names[:2]:
            f.write(f"{sha256(os.path.join(folder, n))}  {n}\n")
