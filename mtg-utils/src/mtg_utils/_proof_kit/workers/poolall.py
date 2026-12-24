"""Table step phase A (copied from terms-1/pool.py, the legality filter dropped: EVERY card the bulk holds, one per oracle_id): every number over the Commander-legal pool (one card
per oracle_id) on the three boards, so ``compare.py`` can say what moved and why. Run on the
before tree (85b29fb9) and the after tree, each from its own source on PYTHONPATH.

Per card and board: ``impact`` theirs and yours, ``mana_made``, ``bodies``, ``cards_gained``, and
whether the card counts toward the removal row (``labels.removes_for_a_row``) and the wipe row
(``labels.sweeps_for_a_row``). Per card, the condition facts its counted links carry (read on
the tree that runs, so the before run's are the reasons a mover may have): removal links that
read a condition value in ``impact._chance`` (conditional, a declined loss, a delayed counted
amount), mana links that are conditional, draw links that read a condition or an option
(``link_draws``' note callback on LIMITED: ``condition*``).

    (the kit's runner: _proof_kit.dump.run_worker) poolall.py <out.json> [--sample N]
"""

import json
import random
import sys
import time

import _kit_guard  # the kit's own guard, beside this script (never the target's)

_kit_guard.check()  # before any import of mtg_utils: refuses an unsafe cache
import mtg_utils
from mtg_utils._analysis import write_back
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import labels
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.roles import removals_a_game
from mtg_utils.card_pool import CardPool
from mtg_utils.formats import get_format

OUT = sys.argv[1]
SAMPLE = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 0
print(mtg_utils.__file__, flush=True)
_kit_guard.check_target(mtg_utils)  # the target tree's mtg_utils, not the kit's
t0 = time.time()
write_back.detach_all()
pool = CardPool.load(None)
fmt = get_format("commander")
cards = sorted(
    {r["oracle_id"]: r for r in pool.by_name.values()}.values(),
    key=lambda r: r["name"],
)
if SAMPLE:
    cards = sorted(
        random.Random(20261202).sample(cards, SAMPLE), key=lambda r: r["name"]
    )


def removal_facts(card: dict) -> list[str]:
    out = set()
    for link in im.counted_links(card):
        declined = not link.certain and im.ROUTES[link.route][1]
        later = link.delivery == "delayed" and link.counted_amount
        if declined:
            out.add("declined")
        if later:
            out.add("later")
        if link.conditional:
            kind = (
                "gives_up"
                if link.gives_up
                else ("own" if link.own_condition else "other")
            )
            out.add(f"conditional:{kind}")
        if link.counts == "x-targets":
            out.add("x-targets")
    return sorted(out)


def mana_facts(card: dict) -> list[str]:
    return sorted(
        {
            f"conditional:{'own' if link.own_condition else 'other'}"
            for link in mi.counted_links(card)
            if link.conditional
        }
    )


def draw_facts(card: dict) -> list[str]:
    reads: set[str] = set()
    for link in di.counted_links(card):
        di.link_draws(link, card, im.LIMITED, note=reads.add)
        if link.optional:
            reads.add("fact:optional")
        if link.conditional:
            reads.add("fact:conditional")
        if link.opponent_decides:
            reads.add("fact:opponent_decides")
        if link.branch:
            reads.update(f"branch:{b.kind}:{b.arm}" for b in link.branch)
    return sorted(r for r in reads if r.startswith(("condition", "fact:", "branch:")))


def basics(card: dict) -> dict:
    """kit v2, item 4: a card's basics as the card record the pool loads holds them (no
    read of ours): ``type_line``, ``mana_value`` (the record's ``cmc``), and the formats
    whose ``legalities`` entry is ``legal`` / ``restricted`` (Competitive Brawl's
    ``restricted`` is "banned as a commander": AGENTS.md's format table)."""
    leg = card.get("legalities") or {}
    return {
        "type_line": card.get("type_line"),
        "mana_value": card.get("cmc"),
        "legal_in": sorted(k for k, v in leg.items() if v == "legal"),
        "restricted_in": sorted(k for k, v in leg.items() if v == "restricted"),
    }


# kit v2 (tier a: every dump, full and quick): ``events`` per board, computed AFTER every
# value of the version-1 dump (so nothing an old value is computed from runs in another
# order): ``roles.removals_a_game(card, board)``, the per-card value
# ``budgets.removal_worth`` returns for a card holding a removal role, BEFORE the row scales
# the deck's sum by the share a game sees (``budgets._removal_floor_row``: events = sum x
# seen). The removal number as the need reads call it (tier b: full dumps only) is
# ``poolx.py``'s.

out = {}
for i, card in enumerate(cards):
    row = {}
    for name, board in im.BOARDS.items():
        row[name] = {
            "theirs": im.impact(card, board, "theirs")[0],
            "yours": im.impact(card, board, "yours")[0],
            "mana": mi.mana_made(card, board),
            "bodies": im.bodies(card, board),
            "gained": di.cards_gained(card, board),
            "removal_row": labels.removes_for_a_row(card, board),
            "wipe_row": labels.sweeps_for_a_row(card, board),
        }
    row["legal"] = bool(fmt.is_legal(card))
    row["facts"] = {
        "removal": removal_facts(card),
        "mana": mana_facts(card),
        "draw": draw_facts(card),
    }
    for name, board in im.BOARDS.items():
        row[name]["events"] = removals_a_game(card, board)
    row["card"] = basics(card)
    out[card["name"]] = row
    if i % 4000 == 0:
        print(i, round(time.time() - t0), flush=True)
with open(OUT, "w") as fh:
    json.dump(out, fh, indent=0, sort_keys=True)
print("done", len(cards), round(time.time() - t0), flush=True)
