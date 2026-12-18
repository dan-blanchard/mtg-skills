"""Reviewer (terms slice 4), nothing moves + loose links: for EVERY card the
bulk's ``by_name`` holds (one per oracle_id, Commander-legal or not), every
field of every link of the four families (leave links AND death links, card
draw, mana, bodies, and the boost and protection links, read through the registry),
every death / leave wait, the labels over them
(removes, sweeps, makes_you_sacrifice per link; pays_off_your_sacrifice per
wait; is_removal, is_sweep, is_sacrifice_outlet, outlet links, payoff waits
per card), with any exception per family recorded (a LookupError is a loose
link). One JSON line per card, so two trees compare line by line.

    (the kit's runner: _proof_kit.dump.run_worker) facts.py <out.jsonl.gz>
"""

from __future__ import annotations

import gzip
import json
import sys
import time

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links import bodies, deaths, labels
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_pool import CardPool
from mtg_utils.formats import get_format

print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
write_back.detach_all()
pool = CardPool.load(None)
fmt = get_format("commander")
# the families whose links this dump holds beyond the four above, each read through the
# registry's own entry for its built links (``links/families.py``: a family's ``built``)
# (a tree with no registry, or without a family, holds no such key: the verdict reports
# those as not compared, never as a difference)
try:
    from mtg_utils._analysis.links import families as fm

    _BY_NAME = {f.name: f for f in fm.FAMILIES}
except ImportError:
    _BY_NAME = {}
REGISTRY_FACTS = tuple(k for k in ("boost", "protection") if k in _BY_NAME)
cards = sorted(
    {r["oracle_id"]: r for r in pool.by_name.values()}.values(), key=lambda r: r["name"]
)


def norm(v):
    if isinstance(v, (set, frozenset)):
        return sorted(repr(norm(x)) for x in v)
    if isinstance(v, (list, tuple)) and not hasattr(v, "_fields"):
        return [norm(x) for x in v]
    if hasattr(v, "__dataclass_fields__"):
        return {f: norm(getattr(v, f)) for f in v.__dataclass_fields__}
    if hasattr(v, "_fields"):
        return {f: norm(getattr(v, f)) for f in v._fields}
    return repr(v)


def guard(fn):
    try:
        return fn()
    except LookupError as exc:
        return f"LOOSE {type(exc).__name__}: {exc}"
    except Exception as exc:  # noqa: BLE001
        return f"ERR {type(exc).__name__}: {str(exc)[:200]}"


def leave_row(card):
    links = deaths.card_leave_links(card)
    return [
        [norm(l), labels.removes(l), labels.sweeps(l), labels.makes_you_sacrifice(l)]
        for l in links
    ]


def death_row(card):
    return [norm(l) for l in deaths.card_death_links(card)]


def waits_row(card):
    out = []
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            for w in deaths.unit_death_waits(tree, unit):
                out.append(["death", norm(w), labels.pays_off_your_sacrifice(w)])
            for w in deaths.unit_leave_waits(tree, unit):
                out.append(["leave", norm(w), labels.pays_off_your_sacrifice(w)])
    return out


def card_labels(card):
    return [
        labels.is_removal(card),
        labels.is_sweep(card),
        labels.is_sacrifice_outlet(card),
        [norm(l) for l in labels.card_outlet_links(card)],
        [
            norm(w)
            for t in trees_for(dict(card))
            for w in labels.sacrifice_payoff_waits(t)
        ],
    ]


t0 = time.time()
n_loose = n_err = 0
with gzip.open(sys.argv[1], "wt") as fh:
    for i, card in enumerate(cards):
        row = {
            "name": card["name"],
            "legal": bool(fmt.is_legal(card)),
            "leave": guard(lambda: leave_row(card)),
            "death": guard(lambda: death_row(card)),
            "draw": guard(lambda: [norm(l) for l in di.card_draw_links(card)]),
            "mana": guard(lambda: [norm(l) for l in mi.card_mana_links(card)]),
            "body": guard(lambda: [norm(l) for l in bodies.card_body_links(card)]),
            "waits": guard(lambda: waits_row(card)),
            "labels": guard(lambda: card_labels(card)),
            **{
                k: guard(lambda k=k: [norm(l) for l in _BY_NAME[k].built(card, None)])
                for k in REGISTRY_FACTS
            },
        }
        for k, v in row.items():
            if isinstance(v, str) and v.startswith("LOOSE"):
                n_loose += 1
            elif isinstance(v, str) and v.startswith("ERR"):
                n_err += 1
        fh.write(json.dumps(row, sort_keys=True) + "\n")
        if i % 5000 == 0:
            print(i, round(time.time() - t0), n_loose, n_err, flush=True)
print(
    "done",
    len(cards),
    "loose",
    n_loose,
    "err",
    n_err,
    round(time.time() - t0),
    flush=True,
)
