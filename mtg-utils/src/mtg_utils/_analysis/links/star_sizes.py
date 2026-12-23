"""Sizes no file counts straight, worked from ones that are (ADR-0070, the quick
pass; the road's second round): the greatest mana value among the cards in your
graveyard, the card types there, the cards in every hand. ``creature_body._quantity``
names one by :func:`key_of`; ``body_presence`` reads its mean on an own turn by
:func:`mean`. Facts of the board's own counts; no number of its own but 0 and 1.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import how_many
from mtg_utils._card_ir.crosswalk.reads import filter_inzone_zones, list_field, tag_of

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

STAR = "star:"
#: "The greatest mana value among cards in your graveyard" (LOW: what the card mills
#: itself, and a card kept for it, are not in the mean).
GRAVE_VALUE = STAR + "greatest mana value in your graveyard"
#: "The number of card types among cards in your graveyard".
GRAVE_TYPES = STAR + "card types in your graveyard"
#: "The total number of cards in all players' hands".
HANDS = STAR + "cards in all hands"

_GRAVEYARD = "Graveyard"


def key_of(value: object) -> str:
    """The key of a counted size this module answers, ``""`` for any other."""
    qty = getattr(value, "qty", None)
    kind, source = tag_of(qty), getattr(qty, "source", None)
    if kind == "HandSize":
        player = getattr(qty, "player", None)
        every = tag_of(player) == "AllPlayers"
        return HANDS if every and getattr(player, "aggregate", "") == "Sum" else ""
    if kind == "DistinctCardTypes":
        yours = getattr(source, "scope", "") == "Controller"
        return (
            GRAVE_TYPES if yours and getattr(source, "zone", "") == _GRAVEYARD else ""
        )
    if kind != "PropertyAggregate":
        return ""
    filt = getattr(source, "filter", None)
    what = getattr(qty, "property", ""), getattr(qty, "function", "")
    if what == ("Power", "Sum") and "ExiledBySource" in {
        tag_of(arm) for arm in list_field(filt, "filters")
    }:
        # what a craft exiled: one creature of yours at least, a mean one's power
        return how_many.POWER
    if (
        what == ("ManaValue", "Max")
        and getattr(filt, "controller", None) == "You"
        and set(filter_inzone_zones(filt)) == {_GRAVEYARD}
    ):
        return GRAVE_VALUE
    return ""


def mean(key: str, board: Board, turn: int) -> float:
    """What ``key`` counts at the end of own turn ``turn``, on average."""
    from mtg_utils._analysis.links.body_presence import buried, graveyard_counts_input
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input
    from mtg_utils._analysis.links.creature_body import GRAVE

    if key == HANDS:
        yours = how_many.levels(how_many.HAND, board, turn, out=True, itself=False)
        theirs = board.opponents * board.on_turn(board.their_hand, turn)
        return sum(n * share for n, share in yours) + theirs
    kinds = graveyard_counts_input()["means"]["yours"]
    there = {kind: buried(f"{GRAVE}yours:{kind}", board, turn) for kind in kinds}
    if key == GRAVE_TYPES:
        # each type there or not, its mean read as Poisson's; instants with sorceries,
        # artifacts with enchantments, are one type each (LOW)
        others = there["permanent"] - there["creature"] - there["land"]
        kinds_there = (there["creature"], there["land"], there["spells"], others)
        return sum(1 - math.exp(-max(0.0, one)) for one in kinds_there)
    rates = own_cast_rates_input()["yours"]["own"]
    cards = there["all"] - there["land"]
    every = rates["all"]["mean"][turn - 1 : turn] or rates["all"]["mean"][-1:]
    total = 0.0
    for name in sorted(rates):
        if name in _AT_LEAST:
            row = rates[name]["mean"]
            share = (row[turn - 1 : turn] or row[-1:])[0] / every[0]
            # the greatest of the cards there is at least that much
            total += 1 - (1 - share) ** cards
    # every nonland card there costs one or more
    return total + (1 - math.exp(-cards))


_AT_LEAST = frozenset({"mv_ge2", "mv_ge3", "mv_ge4", "mv_ge5", "mv_ge6"})
