"""Table step phase A: the tables still hold. ONE scan over every card the bulk
holds (``CardPool.by_name``, one per oracle_id, Commander-legal or not) of all
four tables of ``links.legacy`` as they stand on the tree on PYTHONPATH
(review-terms-4/scan.py, terms-3/shadow.py and terms-3/pairscan.py, joined and
widened to the four tables and the whole bulk).

Per table, on every tree with a link of its family (card draw:
``draws._tree_links``; mana: ``mana._held_links``; removal: the leave links
``deaths.death_links(tree, leaves=True)`` and the death links ``leaves=False``;
USES: the three families on a tree with an activated ability), built with

  full      the table as it stands (each row's predicate watched: DRAW's word
            row where it adds a word)
  empty     the table emptied (the literal views alone)
  -f        the table less row f, for every row f that held on the tree
  -C(f)     the table less f's closure (``legacy.deleted_with``)
  -C(f)C(g) the table less both closures, for every pair of rows that held

An atom is one field of one link; ``unpriced`` is one atom per count-once word
(each word added by its own reader). Reported per row: the cards its removal
alone changes (``recount``: whole bulk, and Commander-legal, which DRAW and
MANA state), the atoms that are neither full's nor empty's with it removed
alone and with its closure; per pair, the same with both closures removed; per
table, the raw atoms (full against empty) and those no single row's removal
explains. Each build clears the tree's memos but the record's (``_xw_terms``).

    (the kit's runner: _proof_kit.dump.run_worker) tablescan.py <out-prefix>

terms slice 5 (the token links): the BODY table (``legacy.BODY``) is scanned
on every tree with a body link (``bodies.body_links``), its ``cards`` stated
over the whole bulk; the USES rows are checked against the body links too. A
body link has no ``verb`` and no ``unpriced``.
"""

from __future__ import annotations

import collections
import dataclasses
import itertools
import json
import sys
import time

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links import bodies, deaths, legacy
from mtg_utils._analysis.links import draws as dr
from mtg_utils._analysis.links import mana as mn
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_pool import CardPool
from mtg_utils.formats import get_format

print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
PREFIX = sys.argv[1]
NAMES = set(sys.argv[2:])  # a test run on named cards only
TABLES = ("DRAW", "MANA", "DEATH", "BODY")
SHIPPED = {t: getattr(legacy, t) for t in (*TABLES, "USES")}
HELD: set[str] = set()


def watch(dep):
    if dep.words is not None and dep.applies is not None and dep.families == ():

        def words(link, _dep=dep):
            out = _dep.words(link)
            if out:
                HELD.add(_dep.flag)
            return out

        return dataclasses.replace(dep, words=words)

    def applies(d, _dep=dep):
        hit = _dep.applies(d)
        if hit:
            HELD.add(_dep.flag)
        return hit

    return dataclasses.replace(dep, applies=applies)


WATCHED = {t: tuple(watch(d) for d in SHIPPED[t]) for t in SHIPPED}
CLOS = {
    t: {d.flag: legacy.deleted_with(d.flag, SHIPPED[t]) for d in SHIPPED[t]}
    for t in SHIPPED
}


def clear(tree):
    for k in [k for k in tree.__dict__ if k.startswith("_xw_") and k != "_xw_terms"]:
        del tree.__dict__[k]


def family_links(tree, table_name):
    if table_name == "DRAW":
        return {"draw": dr._tree_links(tree)}
    if table_name == "MANA":
        return {"mana": mn._held_links(tree)}
    if table_name == "BODY":
        return {"body": bodies.body_links(tree)}
    if table_name == "DEATH":
        # The removal links are built per share since the table step's B1-3 (the record
        # read as the controller's own share, "you", or as written / another player's):
        # a row's cards are the cards it turns on EITHER build, so both are scanned, the
        # controller's as families of their own.
        return {
            "leave": deaths.death_links(tree, leaves=True),
            "death": deaths.death_links(tree, leaves=False),
            "leave@you": deaths.death_links(tree, leaves=True, share="you"),
            "death@you": deaths.death_links(tree, leaves=False, share="you"),
        }
    return {
        "leave": deaths.death_links(tree, leaves=True),
        "leave@you": deaths.death_links(tree, leaves=True, share="you"),
        "draw": dr._tree_links(tree),
        "mana": mn._held_links(tree),
        "body": bodies.body_links(tree),
    }


def build(tree, table_name, table):
    setattr(legacy, table_name, table)
    try:
        clear(tree)
        return family_links(tree, table_name)
    finally:
        setattr(legacy, table_name, SHIPPED[table_name])
        clear(tree)


def without(table_name, drop):
    return tuple(d for d in SHIPPED[table_name] if d.flag not in drop)


def atoms_of(links, words):
    out = []
    for k, link in enumerate(links):
        a = {}
        for f in dataclasses.fields(link):
            if f.name == "unpriced":
                continue
            a[f.name] = repr(getattr(link, f.name))
        for w in words[k]:
            a[f"unpriced:{w}"] = w in link.unpriced
        out.append(a)
    return out


def main():
    write_back.detach_all()
    pool = CardPool.load(None)
    fmt = get_format("commander")
    cards = sorted(
        {r["oracle_id"]: r for r in pool.by_name.values()}.values(),
        key=lambda r: r["name"],
    )
    if NAMES:
        cards = [c for c in cards if c["name"] in NAMES]
    legal = {c["name"] for c in cards if fmt.is_legal(c)}
    res = {
        t: {
            "applies": collections.defaultdict(set),
            "moves": collections.defaultdict(set),
            "move_fields": collections.defaultdict(collections.Counter),
            "move_detail": collections.defaultdict(list),
            "alone_neither": collections.defaultdict(list),
            "clos_neither": collections.defaultdict(list),
            "pair_neither": collections.defaultdict(list),
            "raw": collections.Counter(),
            "raw_cards": set(),
            "unexplained": [],
            "explains": collections.Counter(),
            "links": collections.Counter(),
            "errors": [],
        }
        for t in SHIPPED
    }
    t0 = time.time()
    for ci, card in enumerate(cards):
        name = card["name"]
        for ti, tree in enumerate(trees_for(dict(card))):
            has_activated = any(
                u.origin == "ability" and u.kind == "Activated" for u in tree.units
            )
            for t in (*TABLES, "USES"):
                if t == "USES" and not has_activated:
                    continue
                r = res[t]
                HELD.clear()
                try:
                    full = build(tree, t, WATCHED[t])
                except Exception as exc:  # noqa: BLE001
                    r["errors"].append((name, ti, repr(exc)[:300]))
                    continue
                held = set(HELD)
                for f in held:
                    r["applies"][f].add(name)
                if not any(full.values()):
                    continue
                for fam, links in full.items():
                    r["links"][fam] += len(links)
                empty = build(tree, t, ())
                versions = {f: build(tree, t, without(t, {f})) for f in held}
                closv = {
                    f: (
                        versions[f]
                        if CLOS[t][f] == {f}
                        else build(tree, t, without(t, CLOS[t][f]))
                    )
                    for f in held
                }
                pairs = {}
                for f, g in itertools.combinations(sorted(held), 2):
                    drop = CLOS[t][f] | CLOS[t][g]
                    if drop in (CLOS[t][f], CLOS[t][g]):
                        continue
                    pairs[(f, g)] = build(tree, t, without(t, drop))
                for fam in full:
                    allv = [
                        full,
                        empty,
                        *versions.values(),
                        *closv.values(),
                        *pairs.values(),
                    ]
                    if any(len(v[fam]) != len(full[fam]) for v in allv):
                        r["errors"].append(
                            (name, ti, fam, "link count differs between tables")
                        )
                        continue
                    n = len(full[fam])
                    words = [
                        set().union(*(getattr(v[fam][k], "unpriced", ()) for v in allv))
                        for k in range(n)
                    ]
                    fa = atoms_of(full[fam], words)
                    ea = atoms_of(empty[fam], words)
                    va = {f: atoms_of(versions[f][fam], words) for f in held}
                    for f in held:
                        moved = False
                        for k in range(n):
                            for at, v in fa[k].items():
                                x = va[f][k][at]
                                if x != v:
                                    moved = True
                                    r["move_fields"][f][
                                        f"{fam}.{at.split(':')[0]}"
                                    ] += 1
                                    r["move_detail"][f].append(
                                        [
                                            name,
                                            ti,
                                            fam,
                                            k,
                                            getattr(full[fam][k], "verb", ""),
                                            at,
                                            v,
                                            x,
                                        ]
                                    )
                                    if x != ea[k][at]:
                                        r["alone_neither"][f].append(
                                            [name, ti, fam, k, at, v, x, ea[k][at]]
                                        )
                        if moved:
                            r["moves"][f].add(name)
                        if CLOS[t][f] != {f}:
                            ca = atoms_of(closv[f][fam], words)
                            for k in range(n):
                                for at, v in fa[k].items():
                                    x = ca[k][at]
                                    if x != v and x != ea[k][at]:
                                        r["clos_neither"][f].append(
                                            [name, ti, fam, k, at, v, x, ea[k][at]]
                                        )
                    for (f, g), pv in pairs.items():
                        pa = atoms_of(pv[fam], words)
                        for k in range(n):
                            for at, v in fa[k].items():
                                x = pa[k][at]
                                if x != v and x != ea[k][at]:
                                    r["pair_neither"][f"{f}+{g}"].append(
                                        [name, ti, fam, k, at, v, x, ea[k][at]]
                                    )
                    for k in range(n):
                        for at, v in fa[k].items():
                            if v != ea[k][at]:
                                r["raw"][f"{fam}.{at.split(':')[0]}"] += 1
                                r["raw_cards"].add(name)
                                by = [f for f in held if va[f][k][at] != v]
                                if not by:
                                    r["unexplained"].append(
                                        [
                                            name,
                                            ti,
                                            fam,
                                            k,
                                            getattr(full[fam][k], "verb", ""),
                                            at,
                                            v,
                                            ea[k][at],
                                        ]
                                    )
                                for f in by:
                                    r["explains"][f] += 1
        if ci % 5000 == 0:
            print(ci, round(time.time() - t0), flush=True)
    lines = [
        f"# {mtg_utils.__file__}  cards {len(cards)} (Commander-legal {len(legal)})"
    ]
    detail = {}
    for t in (*TABLES, "USES"):
        r = res[t]
        lines.append(
            f"\n## {t}: {len(SHIPPED[t])} rows; links {dict(r['links'])}; errors {len(r['errors'])} {r['errors'][:5]}"
        )
        lines.append(
            f"raw atoms (full vs empty) {sum(r['raw'].values())} on {len(r['raw_cards'])} cards; by field {dict(r['raw'])};"
            f" unexplained {len(r['unexplained'])}"
        )
        for dep in SHIPPED[t]:
            f = dep.flag
            mv = r["moves"][f]
            lv = mv & legal
            stated_basis = "legal" if t in ("DRAW", "MANA") else "bulk"
            recount = len(lv) if stated_basis == "legal" else len(mv)
            lines.append(
                f"{f:5} stated {dep.cards:4} recount({stated_basis}) {recount:4} {'ok' if recount == dep.cards else 'MISMATCH'}"
                f" | bulk {len(mv):4} legal {len(lv):4} applies {len(r['applies'][f]):5} explains {r['explains'][f]:4}"
                f" alone-neither {len(r['alone_neither'][f]):3} closure {sorted(CLOS[t][f])} closure-neither {len(r['clos_neither'][f])}"
                f" fields {dict(r['move_fields'][f])} blocked={'Y' if dep.blocked_by else '-'}"
            )
        lines.append(
            "pairs with an atom neither full's nor empty's (both closures removed): "
            + json.dumps({k: len(v) for k, v in r["pair_neither"].items()})
        )
        detail[t] = {
            "moves": {f: sorted(v) for f, v in r["moves"].items()},
            "applies": {f: sorted(v) for f, v in r["applies"].items()},
            "move_detail": r["move_detail"],
            "alone_neither": r["alone_neither"],
            "clos_neither": r["clos_neither"],
            "pair_neither": r["pair_neither"],
            "unexplained": r["unexplained"],
            "errors": r["errors"],
        }
    lines.append(f"\ndone {round(time.time() - t0)}s")
    open(PREFIX + ".txt", "w").write("\n".join(lines) + "\n")
    json.dump(detail, open(PREFIX + ".json", "w"), indent=0, default=list)
    print("\n".join(lines), flush=True)


main()
