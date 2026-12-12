"""kit v2, item 2: EACH COUNTED LINK'S OWN NUMBER, for every card the bulk's ``by_name``
holds (one per oracle_id, the cards and order of ``facts.py``), on the three boards
(``impact.BOARDS``). One JSON line per card, so two trees compare line by line:

    {"name": ..., "removal": {"theirs": [ROW, ...], "yours": [ROW, ...]},
     "draw": [ROW, ...], "mana": [ROW, ...], "body": [ROW, ...]}

(a family's value is a ``LOOSE ...`` / ``ERR ...`` string instead where its read raised,
as in ``facts.py``). Every value is what a PUBLIC function of the code the tuner runs
returns, called on the link the card's number counts; nothing is re-derived here.

ROW = {"idx": <the link's position in the card's list of that family in facts.jsonl.gz>,
       "key": [face, ability] (``impact.sum_key``: what ``sum_by_ability`` adds over; not on
              body links, whose number takes the best link and adds nothing),
       "boards": {board: {cell: value}}}

- removal (``impact.counted_links(card, share=impact.side_share(side))``, as
  ``impact.impact`` builds them for "theirs" and "yours"): ``value``
  ``impact.card_link_impact(card, link, board, side)`` (each link's worth the number
  weighs and adds), ``once`` / ``again`` ``impact.once_and_again`` (its two readings
  before the count-once ceiling; ``again`` None where a route has no repeating reading),
  ``per_use`` ``impact.card_per_use`` (what one use takes, on the turns it is used),
  ``uses`` ``impact.uses(link, impact.cast_value(card, link), board, side,
  impact.spell_class(link, board, impact.stays_as(card)), made)`` with ``made``
  ``impact.bodies(card, board)`` where the link watches made tokens: the arguments
  ``card_per_use`` passes, i.e. the PLAIN reading's count. The number itself reads the
  link on the card's own stay (``impact.own_stay``), at each of its readings (an X, a
  count: the private ``_readings``, the least taken), by route and under the count-once
  ceiling, so ``per_use * uses`` equals ``value`` only where none of those applies. The
  removal links are built per share: ``idx`` is the position in
  ``deaths.card_leave_links(card, share)``; ``facts.jsonl.gz`` holds the share-less build
  (``card_leave_links(card)``), and ``aligned`` (per card and side) says whether the two
  builds have the same length (one walk builds every share: the position is then the same
  link's).
- draw (``draw_impact.counted_links``): ``gained`` / ``taken`` / ``filtered`` / ``worth``
  of ``draw_impact.link_draws(link, card, board)`` (``worth`` is what the number adds,
  within its ability unit, over the card's abilities); ``uses`` the sum of
  ``draw_impact.uses(link, impact.printed_value(card), board, impact.stays_as(card))``,
  the plain reading's uses (before the delivered share and the count-once ceiling).
- mana (``mana_impact.counted_links``): ``value`` ``mana_impact.link_mana(link, card,
  board)``; ``once`` / ``again`` ``mana_impact.link_once_and_again``.
- body (``bodies.card_body_links`` under ``impact.arms_held``, as ``impact.bodies``):
  ``value`` ``impact.body_worth(card, body, board)``, ``chance`` ``impact.body_chance``.

NOT dumped (reachable only through private functions; the kit reaches into none): the
"any" side's per-link values (``impact._each_share`` / ``_read_by_share``); the "yours"
side's ``yours_to_pick`` (``impact._your_pick``: False only where a sacrificer is named
only as an Aura's creature's controller, Strangling Grasp, so ``value`` on "yours" is the
side's own reading there); the removal number's weighing of exclusive outcomes and
"instead" upgrades (``impact._upgrades_read``, ``outcomes_weighed`` over the whole card);
the card draw's unit grouping (``draw_impact._by_unit``) and its per-turn cards of a use
(``link_cards`` needs the turn profile ``_use_profile`` makes); the mana number's uses and
worth of a use (``mana_impact._stays``, ``_each_use``); the token count's routes
(``impact._body_routes``).

    (the kit's runner: _proof_kit.dump.run_worker) linkvals.py <out.jsonl.gz> [--sample N]
"""

from __future__ import annotations

import gzip
import json
import random
import sys
import time
from dataclasses import replace

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import deaths
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils.card_pool import CardPool

OUT = sys.argv[1]
SAMPLE = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 0
NAMES = [a[5:] for a in sys.argv[2:] if a.startswith("name=")]
print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
write_back.detach_all()
pool = CardPool.load(None)
cards = sorted(
    {r["oracle_id"]: r for r in pool.by_name.values()}.values(), key=lambda r: r["name"]
)
if SAMPLE:
    cards = sorted(
        random.Random(20261202).sample(cards, SAMPLE), key=lambda r: r["name"]
    )
if NAMES:
    cards = [c for c in cards if c["name"] in NAMES]


def positions(counted, built) -> list[int]:
    """Each counted link's position in the list it was counted from (``built``, in the
    same order): the counted list is that list filtered, and ``impact.arms_held`` may
    hand back a link with some ``branch`` entries taken off (``dataclasses.replace``), so
    a link is matched as itself, as an equal, or as equal but for ``branch``."""
    out, j = [], 0
    for link in counted:
        while j < len(built) and not (
            built[j] is link
            or built[j] == link
            or replace(built[j], branch=link.branch) == link
        ):
            j += 1
        if j == len(built):
            raise LookupError(
                f"a counted link not in the built list ({getattr(link, 'ability', '')!r})"
            )
        out.append(j)
        j += 1
    return out


def removal(card):
    out = {}
    for side in ("theirs", "yours"):
        share = im.side_share(side)
        counted = im.counted_links(card, share=share)
        built = deaths.card_leave_links(card, share)
        aligned = len(built) == len(deaths.card_leave_links(card))
        rows = []
        for idx, link in zip(positions(counted, built), counted):
            per = {}
            for bname, board in im.BOARDS.items():
                once, again = im.once_and_again(card, link, board, side)
                made = im.bodies(card, board) if link.watched_made else None
                per[bname] = {
                    "value": im.card_link_impact(card, link, board, side),
                    "once": once,
                    "again": again,
                    "per_use": im.card_per_use(card, link, board, side),
                    "uses": im.uses(
                        link,
                        im.cast_value(card, link),
                        board,
                        side,
                        im.spell_class(link, board, im.stays_as(card)),
                        made,
                    ),
                }
            rows.append(
                {
                    "idx": idx,
                    "key": list(im.sum_key(link)),
                    "aligned": aligned,
                    "boards": per,
                }
            )
        out[side] = rows
    return out


def draw(card):
    counted = di.counted_links(card)
    rows = []
    for idx, link in zip(positions(counted, di.card_draw_links(card)), counted):
        per = {}
        for bname, board in im.BOARDS.items():
            got = di.link_draws(link, card, board)
            per[bname] = {
                "gained": got.gained,
                "taken": got.taken,
                "filtered": got.filtered,
                "worth": got.worth,
                "uses": sum(
                    n
                    for _t, n in di.uses(
                        link, im.printed_value(card), board, im.stays_as(card)
                    )
                ),
            }
        rows.append({"idx": idx, "key": list(im.sum_key(link)), "boards": per})
    return rows


def mana(card):
    counted = mi.counted_links(card)
    rows = []
    for idx, link in zip(positions(counted, mi.card_mana_links(card)), counted):
        per = {}
        for bname, board in im.BOARDS.items():
            once, again = mi.link_once_and_again(link, card, board)
            per[bname] = {
                "value": mi.link_mana(link, card, board),
                "once": once,
                "again": again,
            }
        rows.append({"idx": idx, "key": list(im.sum_key(link)), "boards": per})
    return rows


def body(card):
    built = bl.card_body_links(card)
    counted = im.arms_held(list(built), bl.body_arms_read(card))
    rows = []
    for idx, link in zip(positions(counted, built), counted):
        per = {}
        for bname, board in im.BOARDS.items():
            per[bname] = {
                "value": im.body_worth(card, link, board),
                "chance": im.body_chance(link, board),
            }
        rows.append({"idx": idx, "boards": per})
    return rows


def guard(fn):
    try:
        return fn()
    except LookupError as exc:
        return f"LOOSE {type(exc).__name__}: {exc}"
    except Exception as exc:  # noqa: BLE001
        return f"ERR {type(exc).__name__}: {str(exc)[:200]}"


t0 = time.time()
n_bad = n_rows = 0
with gzip.open(OUT, "wt") as fh:
    for i, card in enumerate(cards):
        row = {
            "name": card["name"],
            "removal": guard(lambda: removal(card)),
            "draw": guard(lambda: draw(card)),
            "mana": guard(lambda: mana(card)),
            "body": guard(lambda: body(card)),
        }
        for k, v in row.items():
            if k != "name" and isinstance(v, str):
                n_bad += 1
                print("BAD", card["name"], k, v[:160], flush=True)
            elif isinstance(v, list):
                n_rows += len(v)
            elif isinstance(v, dict):
                n_rows += sum(len(x) for x in v.values())
        fh.write(json.dumps(row, sort_keys=True) + "\n")
        if i % 5000 == 0:
            print(i, round(time.time() - t0), n_rows, n_bad, flush=True)
print(
    "done",
    len(cards),
    "link rows",
    n_rows,
    "loose or errored",
    n_bad,
    round(time.time() - t0),
    flush=True,
)
