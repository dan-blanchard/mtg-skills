"""values_probe.py: run by ``slice-kit values`` (``isolation.run_probe``) on a TARGET tree's
code (it imports only that tree's ``mtg_utils``). One row per figure of every family for
every card on every board (value_readout.card_readout), as a tsv.gz the CLI packs into
parquet; errors beside it.
Args: --out FILE --weights FILE [--limited FILE] (--all) [--limit N] [--workers W<=4]
FILE is a JSON object name -> play weight (the played pool, written by the CLI).
--limited: limited's pool in the same form: its cards in neither their name nor their
front face's name in the played pool are read too (play weight 0), and every row carries
a column limited_weight."""

import argparse
import csv
import gzip
import json
import multiprocessing as mp
import sys
import time

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.card_pool import CardPool

write_back.detach_all()
COLS = [
    "name",
    "oracle_id",
    "board",
    "family",
    "part",
    "unit",
    "side",
    "value",
    "status",
    "words",
    "play_weight",
]
POOL = None
RECS = []


def front(name):
    return name.split(" // ")[0]


def pools(played, limited):
    """(names to read, name -> limited's weight): the played pool's names, then limited's
    own cards; a name's limited weight is found by it or by its front face."""
    have = set(played) | {front(n) for n in played}
    own = [n for n in limited if n not in have and front(n) not in have]
    by = {**{front(n): x for n, x in limited.items()}, **limited}
    return sorted({*played, *own}), lambda n: by.get(n, by.get(front(n), 0.0))


def work(i):
    out, errs = [], []
    for rec, w, lw in RECS[i[0] : i[1]]:
        start = len(out)
        for bn, board in BOARDS.items():
            try:
                r = vr.card_readout(rec, board)
            except Exception as e:
                errs.append(
                    (
                        rec["name"],
                        f"{bn}: {type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}"[
                            :200
                        ],
                    )
                )
                continue
            for e in r.errors:
                errs.append(
                    (
                        rec["name"],
                        f"{bn}: readout error: {str(e).splitlines()[0]}"[:200],
                    )
                )
            oid = rec.get("oracle_id") or ""
            for fr in r.families:
                for f in fr.figures:
                    out.append(
                        (
                            rec["name"],
                            oid,
                            bn,
                            fr.family,
                            f.part,
                            f.unit,
                            "",
                            float(f.value),
                            f.status or "",
                            "; ".join(f.words),
                            w,
                        )
                    )
                if not fr.figures and fr.left:
                    out.append(
                        (
                            rec["name"],
                            oid,
                            bn,
                            fr.family,
                            "",
                            "",
                            "",
                            None,
                            "",
                            "; ".join(fr.left),
                            w,
                        )
                    )
            # an effect of a counted line nobody answers for: a row of its own family,
            # so a slice that adds one is named by the census and the pre-review
            out += [
                (rec["name"], oid, bn, "silent", n.why, n.ability, "", 1.0, "", "", w)
                for n in r.not_read
                if n.why.startswith("silent: ")
            ]
        if lw is not None:
            out[start:] = [(*row, lw) for row in out[start:]]
    return out, errs


def legal_somewhere(rec):
    if (
        rec.get("set_type") in ("funny", "playtest")
        or rec.get("security_stamp") == "acorn"
    ):
        return False
    return any(
        v in ("legal", "restricted", "banned")
        for v in (rec.get("legalities") or {}).values()
    ) and "playtest" not in (rec.get("promo_types") or ())


def main():
    global POOL, RECS
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--limited")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    t0 = time.time()
    POOL = CardPool.load(None)
    with open(a.weights) as fh:
        w = json.load(fh)
    limited = {}
    if a.limited:
        with open(a.limited) as fh:
            limited = json.load(fh)
    names, lim = pools(w, limited)
    if a.all:
        names = sorted(n for n, rec in POOL.by_name.items() if legal_somewhere(rec))
    missing = [n for n in names if n not in POOL.by_name]
    RECS = [
        (POOL.by_name[n], w.get(n, 0.0), lim(n) if a.limited else None)
        for n in names
        if n in POOL.by_name
    ]
    if a.limit:
        RECS = RECS[: a.limit]
    print(
        f"{len(RECS)} cards ({len(missing)} pool names not in the card data); load {time.time() - t0:.0f}s",
        file=sys.stderr,
    )
    chunks = [(i, min(i + 40, len(RECS))) for i in range(0, len(RECS), 40)]
    rows, errs = [], []
    with mp.get_context("fork").Pool(min(a.workers, 4), maxtasksperchild=15) as p:
        for k, (o, e) in enumerate(p.imap_unordered(work, chunks)):
            rows += o
            errs += e
            if k % 20 == 0:
                print(
                    f"  {k}/{len(chunks)} chunks, {len(rows)} rows, {time.time() - t0:.0f}s",
                    file=sys.stderr,
                )
    with gzip.open(a.out.removesuffix(".parquet") + ".tsv.gz", "wt", newline="") as fh:
        wr = csv.writer(fh, delimiter="\t", quoting=csv.QUOTE_ALL)
        wr.writerow(COLS + (["limited_weight"] if a.limited else []))
        for r in rows:
            wr.writerow(["" if x is None else x for x in r])
    with open(a.out.removesuffix(".parquet") + ".errors.txt", "w") as fh:
        fh.write(
            f"{len({n for n, _ in errs})} cards with errors, {len(errs)} errors; {len(missing)} pool names not in card data\n"
        )
        for n, e in sorted(errs):
            fh.write(f"{n}\t{e}\n")
        for n in missing:
            fh.write(f"{n}\tNOT IN CARD DATA\n")
    print(
        f"{len(rows)} rows, {len({n for n, _ in errs})} cards with errors, {time.time() - t0:.0f}s wall",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
