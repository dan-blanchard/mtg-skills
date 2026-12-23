"""What the cards a deck plays are, by kind (``data/card_kinds.json``; ADR-0070's
amendment "answers of a kind").

A SHARE of a limited deck's nonland cards, by core types with mana value, by subtype,
and of the legendary ones: composition only, a card in a deck, never a cast and never a
permanent on a board. It narrows a figure another module has read by the share of that
figure's own cards that meet a narrowing (a removal of "an enchantment with mana value 4
or greater", mana "only for a Dragon spell", "choose an artifact, instant, or sorcery
card"). Counted on limited; on Brawl and Commander nothing here stands
(:func:`stands`), so a reading that needs it stays unsized there with its word.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from functools import cache
from importlib import resources
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

#: The supertype the file holds a row of.
LEGENDARY = "Legendary"
CREATURE = "Creature"
#: No row of the file: it holds the nonland cards alone.
LAND = "Land"


@cache
def table() -> Mapping[str, Any]:
    """The file (``impact/answers-of-a-kind/card_kinds.py`` writes it)."""
    path = resources.files("mtg_utils.data").joinpath("card_kinds.json")
    return json.loads(path.read_text(encoding="utf-8"))


def stands(board: Board) -> bool:
    """Whether the composition was counted on ``board``."""
    return board.name in table()["meta"]["boards"]


def played(where: Callable[[frozenset[str], int], bool]) -> float:
    """The share of the nonland cards whose core types and mana value ``where``
    takes (the file's last mana value is that or more)."""
    return sum(
        share
        for kind, row in table()["types"].items()
        for value, share in row.items()
        if where(frozenset(kind.split()), int(value))
    )


@cache
def _land_share() -> float:
    path = resources.files("mtg_utils.data").joinpath("general_inputs.json")
    inputs = json.loads(path.read_text(encoding="utf-8"))
    return float(inputs["entries"]["stated"]["hand_land_share"]["value"])


def off_the_top(types: tuple[str, ...]) -> float:
    """The chance that a card looked at off a library is of one of ``types`` ("If it's
    a land card"): a deck's land share, and its nonland cards' by :func:`played`."""
    wanted = frozenset(types)
    land = _land_share()
    spells = (1 - land) * played(lambda kinds, _value: bool(kinds & wanted))
    return spells + (land if LAND in wanted else 0.0)


def mean_value(where: Callable[[frozenset[str], int], bool]) -> float:
    """The mean mana value of the nonland cards ``where`` takes (:func:`played`), 0 for
    none."""
    values = {int(value) for row in table()["types"].values() for value in row}
    taken = {
        value: played(lambda kinds, mv, at=value: mv == at and where(kinds, mv))
        for value in values
    }
    whole = sum(taken.values())
    return sum(value * share for value, share in taken.items()) / whole if whole else 0


def spell_share(kind: str) -> float | None:
    """The share of the nonland cards a spend restriction's spell name takes: the
    supertype ``Legendary``, or a subtype alone or before "Creature" ("Dragon
    Creature": the subtype's whole row); ``None`` for a name the file has no row
    for."""
    if kind == LEGENDARY:
        return float(table()["legendary"])
    got = table()["subtypes"].get(kind.removesuffix(f" {CREATURE}"))
    return None if got is None else float(got)


__all__ = [
    "CREATURE",
    "LEGENDARY",
    "mean_value",
    "played",
    "spell_share",
    "stands",
    "table",
]


@cache
def in_decks() -> Mapping[str, Any]:
    """What a kind is of the decks that play it
    (``impact/cards-later/kinds_in_decks.py`` writes it)."""
    path = resources.files("mtg_utils.data").joinpath("kinds_in_decks.json")
    return json.loads(path.read_text(encoding="utf-8"))


def of_spells(word: str) -> float:
    """The share of a deck's nonland cards that are of the subtypes ``word`` names
    (``kinds:Dwarf|Equipment``), over the sets that play them; a kind none of the
    counted sets plays reads the middle one of those they do; 0 for land types alone."""
    names = word.partition(":")[2]
    if set(names.split("|")) <= set(in_decks()["lands"]):
        return 0.0
    spells = in_decks()["spells"]
    if names in spells:
        return float(spells[names])
    return min(
        1.0,
        sum(
            float(spells.get(one, in_decks()["unplayed"]))
            for one in names.split("|")
            if one not in in_decks()["lands"]
        ),
    )


def of_power(word: str) -> float:
    """The share of a deck's creature cards whose printed power is inside the bound
    ``word`` names (``power:LE:3``): of the cards of a deck, never of the creatures on a
    board (``having.creature_share``); 1 for a bound the file does not hold."""
    return float(in_decks()["powers"].get(word.removeprefix("power:"), 1.0))


def of_lands(word: str) -> float:
    """The share of a deck's lands that are of the basic land types ``word`` names, over
    the decks that play them."""
    names = word.partition(":")[2].split("|")
    return min(1.0, sum(in_decks()["lands"].get(one, 0.0) for one in names))


def subtype_counted(kind: str) -> bool:
    """Whether the table holds how much of a deck is of the subtype ``kind``."""
    return kind in table()["subtypes"]
