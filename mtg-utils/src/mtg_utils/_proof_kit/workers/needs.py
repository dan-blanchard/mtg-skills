"""Reviewer (terms slice 4), the need pages: every Commander-legal commander's
needs (``commander_need.commander_needs([c])``) that read the leave or death
links (a need_reads link read among predicate / weak / strength / breadth /
impact: the death, sacrifice and leaves needs; the board need's kills gained),
or whose keys name a lane that is a label over the links (sacrifice outlets /
payoffs). For each distinct need (by its functions and keys), on EVERY
Commander-legal card: satisfies, weak, strength, breadth, impact; the page in
order (suppliers by the need's lead — impact descending, else strength — then
name; then the weak tail by the same). Written per commander too (which needs
it has), so two trees compare need by need and commander by commander.

    (the kit's runner: _proof_kit.dump.run_worker) needs.py <out.json.gz> [format] [shard=I/N]
"""

from __future__ import annotations

import gzip
import json
import sys
import time

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils._analysis import commander_need, write_back
from mtg_utils._analysis.need_model import satisfies
from mtg_utils.card_pool import CardPool
from mtg_utils.formats import get_format

print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
OUT = sys.argv[1]
# kit: the format whose commanders, legal cards and measured board the pages are built on
# (the review of the kit, K1: the Brawl formats' pages were never dumped). Default: commander.
# A third kind of argument, ``shard=I/N``: compute only the function groups whose index in
# the sorted list is I modulo N and write a PART file (``needs_merge.py`` joins the N parts
# into the file a run with no shard writes, byte for byte once decompressed). The groups
# are independent, so N processes share the work; each pays its own start-up.
FORMAT = "commander"
SHARD = None
for _a in sys.argv[2:]:
    if _a.startswith("shard="):
        _i, _n = _a[6:].split("/")
        SHARD = (int(_i), int(_n))
        assert 0 <= SHARD[0] < SHARD[1], _a
    else:
        FORMAT = _a
write_back.detach_all()
pool = CardPool.load(None)
fmt = get_format(FORMAT)
from mtg_utils._analysis.links import impact as _im

BOARD = _im.BOARDS[fmt.board]  # Format.board is the board's name
print("format", FORMAT, "board", fmt.board, flush=True)
cards = sorted(
    {r["oracle_id"]: r for r in pool.by_name.values() if fmt.is_legal(r)}.values(),
    key=lambda r: r["name"],
)
commanders = [c for c in cards if fmt.commander_eligibility(c).get("eligible")]
print("commanders", len(commanders), flush=True)

LINK_READS = {
    "supplies_deaths",
    "supplies_one_death",
    "supplies_deaths_surely",
    "death_strength",
    "death_impact",
    "kills_gained",
    "gains_kills",
}
LANE_WORDS = ("sacrifice_outlets", "sacrifice_payoffs")
ATTRS = ("predicate", "weak", "strength", "breadth", "impact")


def fname(f):
    return getattr(getattr(f, "func", f), "__name__", repr(f))


def ident(need):
    parts = []
    for a in ATTRS:
        f = getattr(need, a)
        if f is None:
            parts.append(None)
        else:
            parts.append(
                [
                    fname(f),
                    repr(getattr(f, "args", ())),
                    repr(sorted(getattr(f, "keywords", {}).items())),
                ]
            )
    return json.dumps(
        [
            parts,
            sorted(map(str, need.keys or ())),
            sorted(map(str, need.idents or ())),
            sorted(map(str, need.types or ())),
            need.label,
        ],
        default=repr,
    )


def link_need(need):
    if any(
        fname(getattr(need, a)) in LINK_READS
        for a in ATTRS
        if getattr(need, a) is not None
    ):
        return True
    return any(w in str(k) for k in (need.keys or ()) for w in LANE_WORDS) or any(
        w in str(i) for i in (need.idents or ()) for w in LANE_WORDS
    )


t0 = time.time()
distinct = {}
per_commander = {}
for c in commanders:
    mine = []
    for need in commander_need.commander_needs([c], BOARD):
        if not link_need(need):
            continue
        key = ident(need)
        distinct.setdefault(key, need)
        mine.append(key)
    if mine:
        per_commander[c["name"]] = mine
print(
    "commanders with a link need",
    len(per_commander),
    "distinct needs",
    len(distinct),
    round(time.time() - t0),
    flush=True,
)

# A card with no leave or death link and no creature body reads no link in
# any of these reads (need_reads' ``_links_for`` is its leave or death links,
# ``impact`` counts its links; ``death_impact`` adds ``bodies``, which pool.py
# compares on every card; ``satisfies``' idents are lanes.py's): computed only
# on cards with a leave link, a death link or a body link; every other card's
# values are the empty ones on both trees by those two proofs.
from mtg_utils._analysis.links import bodies as _bodies
from mtg_utils._analysis.links import deaths as _deaths

linked = [
    c
    for c in cards
    if _deaths.card_leave_links(c)
    or _deaths.card_death_links(c)
    or _bodies.card_body_links(c)
]
print("cards computed", len(linked), flush=True)


def fkey(need):
    return json.dumps(
        [
            None
            if getattr(need, a) is None
            else [
                fname(getattr(need, a)),
                repr(getattr(getattr(need, a), "args", ())),
                repr(sorted(getattr(getattr(need, a), "keywords", {}).items())),
            ]
            for a in ATTRS
        ]
    )


import dataclasses

groups = {}
for key, need in distinct.items():
    groups.setdefault(fkey(need), []).append((key, need))
print("function groups", len(groups), flush=True)
out = {"commanders": per_commander, "needs": {}, "computed": len(linked)}
entries = 0
for n, (gk, members) in enumerate(sorted(groups.items())):
    if SHARD is not None and n % SHARD[1] != SHARD[0]:
        continue
    need0 = members[0][1]
    fvals = {}
    for card in linked:
        d = dict(card)
        fvals[card["name"]] = [
            None if need0.predicate is None else bool(need0.predicate(d)),
            None if need0.weak is None else need0.weak(d),
            None if need0.strength is None else list(need0.strength(d)),
            None if need0.breadth is None else need0.breadth(d),
            None if need0.impact is None else need0.impact(d),
        ]
    for key, need in members:
        rest = dataclasses.replace(need, predicate=None)
        vals = {}
        for card in linked:
            p, w, st, b, i = fvals[card["name"]]
            sat = bool(p) or satisfies(card, rest)
            row = [sat, w, st, b, i]
            if row[0] or row[1] or (row[4] or 0) != 0:
                vals[card["name"]] = row

        def lead(name, vals=vals, need=need):
            r = vals[name]
            if need.impact is not None:
                return (-(r[4] or 0.0), name)
            if need.strength is not None:
                return (tuple(r[2] or ()), name)
            return ((), name)

        sup = sorted((x for x in vals if vals[x][0]), key=lead)
        tail = sorted((x for x in vals if not vals[x][0] and vals[x][1]), key=lead)
        page = sup + tail
        entries += len(page)
        out["needs"][key] = {"label": need.label, "page": page, "values": vals}
    if n % 10 == 0 or SHARD is not None:
        print(n, need0.label, len(members), round(time.time() - t0), flush=True)
out["entries"] = entries
if SHARD is not None:
    out["shard"] = list(SHARD)
    out["groups"] = len(groups)
    out["distinct"] = len(distinct)
with gzip.open(OUT, "wt") as fh:  # kit v2: closed (the review of the quick mode, E)
    json.dump(out, fh, sort_keys=True, default=repr)
print(
    "done needs",
    len(distinct),
    "page entries",
    entries,
    round(time.time() - t0),
    flush=True,
)
