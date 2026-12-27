"""What a player gives up who may pick among several kinds of permanent ("sacrifices a
permanent of their choice"): the LEAST they have of the kinds the card allows (ADR-0070,
the amendment of 2026-12-26). In limited the counted share decides on both sides
(``data/ways_given.json``, ``picked``); elsewhere the opponents' pick is a creature a
quarter of the time (``Board.victim_creature``) and yours no creature while a land or a
token may go, else as often as nothing lesser is there."""

from __future__ import annotations

import math
from dataclasses import replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import ways_inputs

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board

#: What a player can give up instead of a creature that a board holds only a few of: a
#: planeswalker or a battle is no way out the number counts.
ANSWERS_TOO: frozenset[str] = frozenset({"Planeswalker", "Battle"})
_PERMANENT = "Permanent"
_NONLAND = "Non:Land"
_NONTOKEN = "NonToken"
_TOKEN = "Token"
_VEHICLE = "Subtype:Vehicle"
#: The kinds of ``data/ways_given.json``'s ``picked``.
ANY = "any"
NONLAND = "nonland"
NONLAND_NONTOKEN = "nonland, nontoken"
ARTIFACT_OR_CREATURE = "artifact or creature"
CREATURE_OR_LAND = "creature or land"
CREATURE_OR_VEHICLE = "creature or Vehicle"
#: The types a list names one by one where phase writes "an artifact, a creature, an
#: enchantment, a land, and a planeswalker" as a choice among them: one of each goes.
_ONE_OF_EACH = frozenset(
    {"Artifact", "Creature", "Enchantment", "Land", "Planeswalker"}
)
#: A permanent of a colour is no land and no plain artifact.
_COLOURED = ("HasColor:", "ColorCount:GE:", "Either:HasColor:")

#: The word of a pick that takes no creature, and of one that comes again and again.
LEAST_GIVEN = "no creature: a land or a token goes first"
#: The word of a pick lands and tokens are barred from.
NOTHING_LESSER = (
    "carried: a creature as often as you have no other permanent the card allows"
)
RUNS_DOWN = " (LOW: a line that asks turn after turn runs them down)"
LEAST_AGAIN = LEAST_GIVEN + RUNS_DOWN
#: The word of a pick the shares of ``picked`` tell.
COUNTED = "measured: how often a player who may choose gives up a creature"


def _spared(link: DeathLink) -> bool:
    return (
        link.role == "effect"
        and link.reach == "one"
        and bool(set(link.spares) - ANSWERS_TOO)
    )


def victims(link: DeathLink) -> bool:
    """Whether a sacrifice (or a move, "each player returns a permanent they control":
    Words of Wind) another player makes lets them pick a permanent that is no creature
    and no planeswalker or battle (``DeathLink.spares``). A sacrifice of every
    permanent it names, or of all but the ones kept (Cataclysm), still takes the
    creatures."""
    return link.whose in ("theirs", "either") and _spared(link)


def yours(link: DeathLink) -> bool:
    """Whether ``link`` has you sacrifice a permanent of your choice among several
    kinds, for nothing: with each player, as the player aimed at, or alone. Not a price
    (``paid.is_payment``), and not "sacrifice it" of what a spell put there or of the
    one permanent aimed at (Star Athlete)."""
    if not link.creature:
        return False  # "sacrifice two lands": no creature to spare
    asked = link.whose == "either" or (
        link.whose == "yours"
        and link.route == "sacrifice"
        and not link.paid_on_resolution
    )
    named = link.targeted or link.delivery == "delayed"
    return asked and not named and _spared(link)


def kind_of(link: DeathLink) -> str:
    """The kind of ``data/ways_given.json``'s ``picked`` a pick is of; ``""``: none that
    was counted."""
    types, narrowed = set(link.types), set(link.narrowed)
    if link.of_all or link.targeted:
        return ""
    if _PERMANENT in types and not link.arm:
        if narrowed <= {_NONTOKEN}:
            return ANY
        if narrowed <= {_NONLAND, _NONTOKEN}:
            return NONLAND_NONTOKEN if _NONTOKEN in narrowed else NONLAND
        return ""
    if narrowed:
        return ""
    if types == {"Artifact", "Creature"}:
        if link.arm:
            return CREATURE_OR_VEHICLE if set(link.arm) == {_VEHICLE} else ""
        return ARTIFACT_OR_CREATURE
    return CREATURE_OR_LAND if types == {"Creature", "Land"} else ""


def _lesser(link: DeathLink) -> tuple[str, ...] | None:
    """The noncreature kinds (``having.chance``'s) you may give up instead; ``None``
    where a land or a token may go, which is always there to give."""
    types, narrowed = set(link.types), set(link.narrowed)
    wide = _PERMANENT in types
    if types == _ONE_OF_EACH:
        return ()
    if "Land" in types or _TOKEN in (*narrowed, *link.arm):
        return None
    kinds = {
        kind
        for kind in ("Artifact", "Enchantment", "Planeswalker")
        if wide or kind in types
    }
    asked = {
        one
        for one in narrowed
        if one not in (_NONLAND, _NONTOKEN) and not one.startswith("Non:")
    }
    if asked and all(one.startswith(_COLOURED) for one in asked):
        return ("Type:Enchantment",) if "Enchantment" in kinds else ()
    if asked:
        return ()  # a type somebody chose, a quality it shares: nobody counts it
    if wide and not {_NONLAND, _NONTOKEN} <= narrowed:
        return None
    if _VEHICLE in link.arm:
        return (_VEHICLE,)
    return tuple(f"Type:{kind}" for kind in sorted(kinds))


def takes_none(link: DeathLink, board: Board) -> bool:
    """Whether your pick is never a creature on ``board``, by the reading's own words
    and no count."""
    if not yours(link) or link.of_all or counted(link, board, yours=True):
        return False
    return _lesser(link) is None


def on(card: dict, link: DeathLink, board: Board) -> DeathLink:
    """``link`` of ``card``, which names its card where ``board`` reads the count of the
    card's own casts."""
    if not (board.own_counts and kind_of(link)):
        return link
    return replace(link, by_card=str(card.get("oracle_id") or ""))


def counted(
    link: DeathLink, board: Board, *, yours: bool
) -> Mapping[str, float] | None:
    """The counted shares of a pick (``ways_inputs.picked``), on a board that reads the
    cards' own counts."""
    kind = kind_of(link)
    if not (kind and board.own_counts):
        return None
    if not link.certain:
        # who may decline gives when it costs them little: the card's own count alone
        kind = ""
    # a kind only the other side's cards were counted on: a player picks there too
    return ways_inputs.picked(kind, link.by_card, yours=yours) or ways_inputs.picked(
        kind, "", yours=not yours
    )


def a_creature(
    link: DeathLink, board: Board, turn: int | None, *, yours: bool
) -> float:
    """Of one permanent a player with a creature gives up by their own choice, how often
    it is a creature, on own turn ``turn`` (``None``: every own turn alike)."""
    from mtg_utils._analysis.links import having
    from mtg_utils._analysis.links.noncreature_impact import held_beside

    row = counted(link, board, yours=yours)
    if row is not None:
        return row["creature"]
    if not yours:
        # "a creature or Vehicle": a creature where they have no Vehicle (STATED: one
        # who has the other kind gives that)
        other = held_beside(link, turn)
        return board.victim_creature if other is None else 1 - other
    if link.of_all:
        return 1.0  # half of all of them, or all but some: the creatures go too
    lesser = _lesser(link)
    if lesser is None:
        return 0.0

    def nothing_lesser(on: int) -> float:
        there = (
            having.chance(kind, 1, board, on, out=False, itself=False) or 0.0
            for kind in lesser
        )
        return math.prod(1.0 - share for share in there)

    if turn is not None:
        return nothing_lesser(turn)
    every = range(1, len(board.your_spread))
    return sum(map(nothing_lesser, every)) / len(every)


def word(card: dict, link: DeathLink, board: Board, *, mine: bool = True) -> str:
    """The word of a pick beside a figure of it, yours (``mine``) or an opponent's
    (``""``: none, or no pick)."""
    link = on(card, link, board)
    if link.of_all or not (yours(link) if mine else victims(link)):
        return ""
    again = RUNS_DOWN if link.repeatable else ""
    if counted(link, board, yours=mine) is not None:
        its_own = ways_inputs.picked("", link.by_card, yours=mine) is not None
        return COUNTED + ("" if its_own else again)
    if not mine:
        return ""
    lesser = _lesser(link)
    if lesser is None:
        return LEAST_AGAIN if again else LEAST_GIVEN
    return NOTHING_LESSER + again if lesser else ""


def words(
    card: dict, links: Iterable[DeathLink], board: Board, *, mine: bool = True
) -> tuple[str, ...]:
    """Each :func:`word` of ``links``, once."""
    said = (word(card, link, board, mine=mine) for link in links)
    return tuple(dict.fromkeys(one for one in said if one))


__all__ = [
    "ANSWERS_TOO",
    "ANY",
    "COUNTED",
    "LEAST_AGAIN",
    "LEAST_GIVEN",
    "a_creature",
    "counted",
    "kind_of",
    "on",
    "takes_none",
    "victims",
    "word",
    "words",
    "yours",
]
