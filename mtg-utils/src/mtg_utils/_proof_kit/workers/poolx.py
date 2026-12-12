"""kit v2, tier b (FULL dumps only: the merge gate and every baseline; a quick dump skips
it): the removal number as the need reads call it, for every card the bulk's ``by_name``
holds (one per oracle_id, ``poolall.py``'s cards and order), on the three boards
(``impact.BOARDS``). ``need_reads.death_impact`` calls ``impact.impact`` with ``dies=True``
for a death wait and ``blinks=True`` for a leave wait, on the side the wait watches, the
"any" side included; this dumps those readings and the plain "any" side, none with
``accepts`` (a wait's own feed test stays the need pages'). One object, card -> board ->
cell, written as ``poolall.py`` writes ``pool.json`` (indent 0, sorted keys):

    any            impact(card, board, "any")[0]
    theirs_dies    impact(card, board, "theirs", dies=True)[0]    (yours_dies, any_dies alike)
    theirs_blinks  impact(card, board, "theirs", blinks=True)[0]  (yours_blinks, any_blinks alike)

A card whose only links are blinks is 0 in every ``pool.json`` number and not here.

    (the kit's runner: _proof_kit.dump.run_worker) poolx.py <out.json> [--sample N]
"""

import json
import random
import sys
import time

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links import impact as im
from mtg_utils.card_pool import CardPool

OUT = sys.argv[1]
SAMPLE = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 0
print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
t0 = time.time()
write_back.detach_all()
pool = CardPool.load(None)
cards = sorted(
    {r["oracle_id"]: r for r in pool.by_name.values()}.values(), key=lambda r: r["name"]
)
if SAMPLE:
    cards = sorted(
        random.Random(20261202).sample(cards, SAMPLE), key=lambda r: r["name"]
    )

CELLS = {
    "any": {"side": "any"},
    "theirs_dies": {"side": "theirs", "dies": True},
    "yours_dies": {"side": "yours", "dies": True},
    "any_dies": {"side": "any", "dies": True},
    "theirs_blinks": {"side": "theirs", "blinks": True},
    "yours_blinks": {"side": "yours", "blinks": True},
    "any_blinks": {"side": "any", "blinks": True},
}

out = {}
for i, card in enumerate(cards):
    out[card["name"]] = {
        name: {
            cell: im.impact(
                card,
                board,
                kw["side"],
                dies=kw.get("dies", False),
                blinks=kw.get("blinks", False),
            )[0]
            for cell, kw in CELLS.items()
        }
        for name, board in im.BOARDS.items()
    }
    if i % 4000 == 0:
        print(i, round(time.time() - t0), flush=True)
with open(OUT, "w") as fh:
    json.dump(out, fh, indent=0, sort_keys=True)
print("done", len(cards), round(time.time() - t0), flush=True)
