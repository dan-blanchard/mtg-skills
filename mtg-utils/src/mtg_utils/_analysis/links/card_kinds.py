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
from dataclasses import replace
from functools import cache, partial
from importlib import resources
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import kept_on
from mtg_utils._card_ir.trees import derived_memo, trees_for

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


@cache
def by_set() -> Mapping[str, Any]:
    """What a deck of each limited set plays by kind, and the sets each card is played
    in (``impact/judged-mana/by-set/kinds_by_set.py`` writes it,
    ``impact/own-slots-1/double_faced_by_set.py`` its double-faced cards)."""
    path = resources.files("mtg_utils.data").joinpath("kinds_by_set.json")
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def _alone_in() -> Mapping[str, str]:
    """The one counted set each card that a single one plays is of."""
    return {name: at for at, names in by_set()["only_in"].items() for name in names}


def sets_of(name: str) -> tuple[tuple[str, float], ...]:
    """The counted sets that play the card (or the face) ``name``, each with the share
    of its copies there; ``()`` for a card none of them plays and for ``""``."""
    if alone := _alone_in().get(name):
        return ((alone, 1.0),)
    weights = by_set()["askers"].get(name, {})
    total = sum(weights.values())
    return tuple((at, n / total) for at, n in sorted(weights.items()))


#: How many mixes of sets :func:`at_home` keeps a board for: the counted sets each by
#: itself and the cards of several beside them.
_MIXES_KEPT = 64
_HOMES: dict = derived_memo()


def at_home(card: dict, board: Board) -> Board:
    """``board`` in the sets ``card`` is played in (``Board.sets``), where what a kind
    amounts to is read in those (the order's "a card is played in its own sets"):
    ``board`` itself where its kinds were not counted, for a card no counted set plays,
    and where the sets are there already. One board object for a mix of sets, so the
    readings kept by the board are met again."""
    if board.sets or not stands(board):
        return board
    sets = sets_of(str(card.get("name") or ""))
    if not sets:
        return board
    kept = kept_on(_HOMES, board)
    if sets not in kept:
        if len(kept) >= _MIXES_KEPT:
            kept.clear()
        kept[sets] = replace(board, sets=sets)
    return kept[sets]


def asker(name: str, board: Board) -> str:
    """Whose sets a share asked by the card ``name`` is read in on ``board``: its own
    where the board's kinds were counted; on another the card's only where it was one of
    the 254 read there before every card's sets were (the file's ``elsewhere``), else
    ``""``, the pooled share."""
    return name if stands(board) or name in by_set()["elsewhere"] else ""


def in_its_sets(asker: str, share: Callable[[Mapping[str, Any]], float]) -> float:
    """``share`` of a set's decks, over the sets that play the card (or the face)
    ``asker`` names, each by how much of it they play; the pooled files' (the plain
    mean of the sets) for a card the file does not hold and for ``""``."""
    sets = sets_of(asker)
    if not sets:
        return share(table())
    return sum(part * share(by_set()["sets"][at]) for at, part in sets)


def settled(share: Callable[[str], float], asker: str) -> float:
    """``share("")``, the pooled share a figure was read at, or the sets' that print the
    asking card (``share(asker)``) where the two differ by more than the file's
    ``agree`` of the pooled one: how much of a kind a deck holds is the average deck's
    of the sets that ask for it (the coordinator's G723 (4))."""
    pooled, own = share(""), share(asker)
    return pooled if abs(own - pooled) <= by_set()["agree"] * pooled else own


def played(where: Callable[[frozenset[str], int], bool], asker: str = "") -> float:
    """The share of the nonland cards whose core types and mana value ``where``
    takes (the file's last mana value is that or more), in the sets that play
    ``asker`` (:func:`in_its_sets`)."""

    def share(held: Mapping[str, Any]) -> float:
        return sum(
            share
            for kind, row in held["types"].items()
            for value, share in row.items()
            if where(frozenset(kind.split()), int(value))
        )

    return in_its_sets(asker, share)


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


def spell_share(kind: str, asker: str = "") -> float | None:
    """The share of the nonland cards a spend restriction's spell name takes: the
    supertype ``Legendary``, or a subtype alone or before "Creature" ("Dragon
    Creature": the subtype's whole row); ``None`` for a name the file has no row
    for. In the sets that play ``asker`` (:func:`in_its_sets`)."""
    if kind == LEGENDARY:
        return in_its_sets(asker, lambda held: float(held["legendary"]))
    name = kind.removesuffix(f" {CREATURE}")
    if name not in table()["subtypes"]:
        return None
    return in_its_sets(asker, lambda held: float(held["subtypes"].get(name, 0)))


def double_faced(asker: str = "") -> float:
    """The share of a set's nonland cards that are double-faced (CR 712.1), whichever
    face is up: in the sets that play ``asker``, the plain mean of the sets for a card
    the file does not hold. Of a land with a second face it holds none."""
    sets = by_set()["sets"]
    mine = sets_of(asker) or tuple((at, 1 / len(sets)) for at in sets)
    return sum(part * sets[at]["double_faced"] for at, part in mine)


__all__ = [
    "CREATURE",
    "LEGENDARY",
    "double_faced",
    "mean_value",
    "played",
    "settled",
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


#: How a line looks for another copy of its own card, each a row of ``named``: a trigger
#: that takes every copy there is, one that takes one, an ability paid for.
EVERY_COPY, ONE_COPY, PAID_COPY = "every", "trigger", "paid"
#: The word of such a line in a singleton deck: it finds nothing, a zero answer.
NO_SECOND_COPY = "0: a singleton deck holds one copy of the card (CR 903.5b)"


def no_second_copy(card: dict, board: Board) -> str:
    """:data:`NO_SECOND_COPY` on a singleton board, but for a card a deck may hold any
    number of; ``""`` where a deck may hold another copy."""
    alone = board.singleton and not any(t.many_copies for t in trees_for(card))
    return NO_SECOND_COPY if alone else ""


def own_copies(row: str, before: float, asks: int, card: dict, board: Board) -> float:
    """The copies of ``card`` one search of your library for its own name finds, after
    ``before`` such searches (``data/kinds_in_decks.json``, ``named``: counted look by
    look, between two looks the line between them, the last holding from then on), never
    more than it ``asks`` (0 for as many as there are). None where a deck holds no
    second copy (:func:`no_second_copy`)."""
    if no_second_copy(card, board):
        return 0.0
    finds = in_decks()["named"][row]["finds"]
    low = min(int(before), len(finds) - 1)
    high = min(low + 1, len(finds) - 1)
    found = finds[low] + (before - int(before)) * (finds[high] - finds[low])
    return min(found, asks) if asks else found


def _of_a_set(names: str, held: Mapping[str, Any]) -> float:
    """The share of the nonland cards one set's decks play (``held``) that are of the
    subtypes ``names`` joins, 0 where none of them is there."""
    if names in held["lines"]:
        return float(held["lines"][names])
    return min(1.0, sum(held["subtypes"].get(one, 0.0) for one in names.split("|")))


def own_copies_a_look(row: str, asks: int, card: dict, board: Board) -> float:
    """The copies of ``card`` one search for its own name finds, over every look of
    every copy of it the games hold: for a line whose own count holds the looks of the
    copies found before too, never more than it ``asks`` (:func:`own_copies`)."""
    looks = in_decks()["named"][row]["looks"]
    found = (
        n * own_copies(row, before, asks, card, board) for before, n in enumerate(looks)
    )
    return sum(found) / sum(looks)


def of_spells(word: str, asker: str = "") -> float:
    """The share of a deck's nonland cards that are of the subtypes ``word`` names
    (``kinds:Dwarf|Equipment``), over the sets that play them; a kind none of the
    counted sets plays reads the middle one of those they do; 0 for land types alone.
    For a card the file by set holds, of the sets that play it (:func:`in_its_sets`):
    its row of the kind, or of kinds one line names together, else its rows of the
    single subtypes added (a card of two of them counts twice: high)."""
    names = word.partition(":")[2]
    if set(names.split("|")) <= set(in_decks()["lands"]):
        return 0.0
    if sets_of(asker):
        # none there (Caves are lands, and no row counts them): the pooled reading
        own = in_its_sets(asker, partial(_of_a_set, names))
        if own:
            return own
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
