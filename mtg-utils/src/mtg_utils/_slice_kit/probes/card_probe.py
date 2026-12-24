"""card_probe.py: run by ``slice-kit card`` / ``slice-kit sample`` (``isolation.run_probe``)
on a TARGET tree's code: it imports only that tree's ``mtg_utils``, never the kit's.
`card [--board B] [--family F] names...`; `sample --baseline DIR --weights FILE
(--word W | --family F) [--n N] [--seed S] [--board B]` (draws, prints names, then cards).
FILE is a JSON object name -> play weight, which the CLI writes from the played pool."""

import argparse
import dataclasses
import gzip
import json
import random
import sys

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.card_pool import CardPool

write_back.detach_all()
POOL = CardPool.load(None)
MARK = vr.MARKS


def oracle(rec):
    faces = rec.get("card_faces") or [rec]
    out = []
    for f in faces:
        head = f"{f.get('name', rec['name'])}  {f.get('mana_cost', '')}  [{f.get('type_line', '')}]"
        pt = f"  {f['power']}/{f['toughness']}" if f.get("power") is not None else ""
        out.append(
            head + pt + "\n  " + (f.get("oracle_text") or "").replace("\n", "\n  ")
        )
    return "\n".join(out)


def fig(f):
    return f"{f.part} {f.value:.3g}{MARK.get(f.status or '', '')} [{f.unit}]" + (
        f" ({'; '.join(f.words)})" if f.words else ""
    )


def facts(link):
    d = {
        k: v
        for k, v in ((x.name, getattr(link, x.name)) for x in dataclasses.fields(link))
        if v not in (None, "", (), [], False, 0, {}, frozenset())
    }
    return " ".join(f"{k}={str(v)[:60]}" for k, v in d.items())


def show(name, board, family):
    rec = POOL.by_name.get(name)
    if rec is None:
        print(f"### {name}\n  NOT IN POOL")
        return
    print(f"### {rec['name']}  ({board.name})")
    print(oracle(rec))
    r = vr.card_readout(rec, board)
    print(f"  coverage: {r.coverage}")
    for fr in r.families:
        figs = " | ".join(fig(f) for f in fr.figures) or "-"
        print(
            f"  {fr.family}: {figs}"
            + (f"  left at 0: {'; '.join(fr.left)}" if fr.left else "")
        )
    if getattr(r, "gift", ""):  # a tree before this field has none
        print(f"  {r.gift}")
    for price in getattr(r, "prices", ()):
        print(f"  {price}")
    for n in r.not_read:
        print(f"  not read: {n.face} {n.ability}: {n.why}")
    for e in r.errors:
        print(f"  ERROR {e}")
    if family:
        fams = [f for f in fm.FAMILIES if family in (f.name, f.label)]
        if not fams:
            print(
                f"  --family {family}: no such family (have {sorted({f.name for f in fm.FAMILIES})})"
            )
        for fam in fams:
            for side in fam.sides:
                for i, lk in enumerate(fam.built(rec, side)):
                    print(
                        f"  link {fam.name}{'/' + side if side else ''} #{i}: {facts(lk)}"
                    )
    print()


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("card", "sample"):
        p = sub.add_parser(n)
        p.add_argument("--board", default="limited")
        p.add_argument("--family")
        if n == "card":
            p.add_argument("names", nargs="+")
        else:
            p.add_argument("--baseline", required=True)
            p.add_argument("--weights", required=True)
            p.add_argument("--word")
            p.add_argument("--n", type=int, default=8)
            p.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    board = BOARDS[a.board]
    if a.cmd == "card":
        names = a.names
    else:
        if not (a.word or a.family):
            sys.exit("sample: give --word or --family")
        with open(a.weights) as fh:
            w = json.load(fh)
        hits = []
        with gzip.open(a.baseline + "/coverage.jsonl.gz", "rt") as fh:
            for line in fh:
                row = json.loads(line)
                if row["name"] not in w or w[row["name"]] <= 0:
                    continue
                links = [lk for u in row.get("units") or () for lk in u["links"]]
                links += [lk for k in row.get("keywords") or () for lk in k["links"]]
                links += list(row.get("unplaced") or ())
                if a.family:
                    ok = any(lk["family"] == a.family for lk in links)
                else:
                    wd = a.word.lower()
                    try:
                        abil = ac.classify(row)
                        toks = (
                            {ac.card_class(abil)}
                            | {x.cls for x in abil}
                            | {x.group for x in abil}
                            | {x.sub for x in abil}
                        )
                    except Exception:
                        toks = set()
                    toks |= {str(lk.get("why") or "") for lk in links} | {
                        str(lk.get("state") or "") for lk in links
                    }
                    ok = any(wd == t.lower() or wd in t.lower() for t in toks if t)
                if ok:
                    hits.append(row["name"])
        rng = random.Random(a.seed)
        pool = list(dict.fromkeys(hits))
        picked = []
        while pool and len(picked) < a.n:
            wt = [w[x] for x in pool]
            x = rng.choices(pool, weights=wt)[0]
            picked.append(x)
            pool.remove(x)
        print(
            f"seed {a.seed}; {len(set(hits))} played cards match; drew {len(picked)}: "
            + "; ".join(picked)
            + "\n"
        )
        names = picked
    for n in names:
        show(n, board, a.family)


main()
