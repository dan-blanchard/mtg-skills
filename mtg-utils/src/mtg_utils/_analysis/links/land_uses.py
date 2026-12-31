"""HOW OFTEN A LAND'S OWN ABILITY IS USED WHOSE COST IS THE LAND ("{4}, {T}, Sacrifice
this land: Draw a card"), the one read of every family (``data/land_uses.json``).

A player keeps a land for its mana and gives it up late: a quarter to a third of the
copies seen, most of them on turns 7 to 10, where the first turn the ability can be paid
gave two thirds. So a use falls on each own turn as counted, by the mana paid beside
the land (:func:`uses`). The kind stands as words on the link's use kind (:func:`kind`),
so a family that reads its uses through ``impact.use_turns`` reads this with no line of
its own. The land it costs is charged as any other of yours (``paid``).

Left out: a land that goes to fetch a land (Evolving Wilds: used as it arrives, and a
land comes for it) and an ability used from the hand or the graveyard.

A use that gives up a second permanent beside the land, of a kind no share counts (a
legendary artifact), reads the own count of the lands that ask it (``given_up_with``),
whatever mana they ask.

A land that destroys a land for no mana (Strip Mine) trades one for one at once: counted
.75 a copy seen, what its first turn gives (:data:`AT_ONCE`).

TWO WAYS TO END ONE LAND share its one end: beside a fetch the other way reads its own
counted share (Escape Tunnel); two ways that buy something else add up to no more than
the one of them used most would be alone (stated: no land with two is counted often).

A land cycled from the hand (:func:`cycled`) stands here too: how often, by what the
land is. So does A LAND THAT TAPS FOR MANA TILL IT IS CRACKED for a land that enters
tapped (:func:`cracks`): when it goes and what that turn's mana was worth. And HOW
OFTEN LIFE IS PAID to have a land enter untapped (:func:`life_paid`).

Counted on limited's games; carried on Brawl and Commander, by their own turns."""

from __future__ import annotations

import functools
import json
from importlib.resources import files
from typing import TYPE_CHECKING, Any

from mtg_utils._card_ir.crosswalk.core import iter_cost_leaves, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    ability_cost,
    filter_core_types,
    iter_search_landings,
    iter_typed_nodes,
    search_filter_land_facts,
    works_only_from_graveyard,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

#: The head of such an ability's use kind: ``land_given:<way>[+<other way>]:<plain>``.
HEAD = "land_given:"
#: The way beside a fetch on one land; any other way is its cell's lowest mana.
BESIDE_FETCH = "beside_fetch"
#: The head of the way that gives a second permanent up beside the land.
WITH = "with_"
#: The way that is not held back: the plain kind's reading, the land still charged.
AT_ONCE = "at_once"


@functools.cache
def counts() -> Mapping[str, Any]:
    """The pinned counts (``data/land_uses.json``)."""
    path = files("mtg_utils").joinpath("data/land_uses.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def life() -> Mapping[str, Any]:
    """The life lands are paid with, counted (``data/land_life.json``)."""
    path = files("mtg_utils").joinpath("data/land_life.json")
    return json.loads(path.read_text(encoding="utf-8"))


def life_paid(asked: int | None) -> Mapping[int, float]:
    """``own turn -> share``: of the plays of a land that asks ``asked`` life to enter
    untapped, the share that paid it; empty for an amount nobody counted."""
    cell = life()["paid"].get(str(asked)) or {}
    return {int(turn): float(share) for turn, share in cell.get("by_turn", {}).items()}


def _cracks(asked: int) -> Mapping[str, Any] | None:
    return next(
        (
            cell
            for cell in counts()["cracked_for_a_land"]["by_mana_asked"]
            if cell["asked"] == asked
        ),
        None,
    )


def cracks_counted(asked: int) -> bool:
    """Whether a crack that asks ``asked`` mana beside its land has a count."""
    return _cracks(asked) is not None


def cracks(asked: int) -> tuple[tuple[int, float, float | None], ...]:
    """``(own turn, share, cost)`` of a land that taps for mana of its own till it is
    given up for a land that enters tapped, by the mana the crack asks beside it: the
    share of the copies played that go on that own turn, and the share of such cracks
    whose lost mana had a use, ``None`` on own turn 1, where the count says nothing (a
    tapped land's own price stands there). A copy that goes on the opponent's turn costs
    nothing and is not here: its mana was there all turn and nobody used it."""
    cell = _cracks(asked)
    if cell is None:
        return ()
    return tuple(
        (int(turn), float(share), cell["costs"].get(turn))
        for turn, share in cell["goes"].items()
    )


def gives_itself_up(unit: AbilityUnit) -> bool:
    """Whether an activated ability's cost gives up the permanent that has it."""
    if unit.origin != "ability" or unit.kind != "Activated":
        return False
    if works_only_from_graveyard(unit):
        return False
    cost = getattr(unit.node, "cost", None)
    # a card discarded for its own ability (cycling, channel) is no land of yours yet
    return ability_cost(cost).spends_itself and not any(
        tag_of(leaf) == "Discard" for leaf in iter_cost_leaves(cost)
    )


def _fetches(unit: AbilityUnit) -> bool:
    """Whether it puts a land its controller searches for onto the battlefield."""
    if not any(where == "Battlefield" for where, _tapped in iter_search_landings(unit)):
        return False
    return any(
        tag_of(node) == "SearchLibrary"
        and tag_of(getattr(node, "target_player", None)) in (None, "Controller")
        and (search_filter_land_facts(getattr(node, "filter", None)) or (False,))[0]
        for node in iter_typed_nodes(unit.node)
    )


def _second(unit: AbilityUnit) -> str:
    """The counted kind of permanent an ability gives up beside its land, ``""`` for
    none, or one no cell holds."""
    asked = [
        getattr(leaf, "target", None)
        for leaf in iter_cost_leaves(getattr(unit.node, "cost", None))
        if tag_of(leaf) == "Sacrifice"
    ]
    for name, cell in counts()["given_up_with"].items():
        kind = cell["filter"]
        if any(
            list(filter_core_types(one)) == kind["types"]
            and _supertypes(one) == kind["supertypes"]
            for one in asked
        ):
            return name
    return ""


def _supertypes(filt: object) -> list[str]:
    """The supertypes a filter asks (``Legendary``)."""
    return sorted(
        str(prop.value)
        for prop in getattr(filt, "properties", None) or ()
        if tag_of(prop) == "HasSupertype"
    )


def _way(unit: AbilityUnit) -> str:
    """The cell of an ability: of the second permanent it gives up, else of the mana it
    asks beside the land."""
    if second := _second(unit):
        return WITH + second
    asked = ability_cost(getattr(unit.node, "cost", None)).mana
    if not asked and any(
        tag_of(node) == "Destroy"
        and set(filter_core_types(getattr(node, "target", None))) == {"Land"}
        for node in iter_typed_nodes(unit.node)
    ):
        return AT_ONCE
    least = [int(row["mana_from"]) for row in counts()["given_up"]]
    return str(max(at for at in least if at <= asked))


def kind(tree: ConceptTree, unit: AbilityUnit, plain: str) -> str:
    """The use kind ``plain`` of an ability, under its counted curve where its cost is
    the land that has it and it brings no land for it."""
    if not tree.is_type("Land") or not gives_itself_up(unit) or _fetches(unit):
        return plain
    others = [u for u in tree.units if u is not unit and gives_itself_up(u)]
    if any(_fetches(u) for u in others):
        way = BESIDE_FETCH
    else:
        way = "+".join([_way(unit), *(_way(u) for u in others)])
    return f"{HEAD}{way}:{plain}"


def cycled(card: dict) -> float | None:
    """PER SEEN COPY: how often a land with cycling is cycled and not played (CR
    702.29a), by what the land is: one that can go for a land once played hardly ever,
    one that only taps for mana by the mana its cycling asks (the nearest cost counted;
    HIGH past three mana), one that finds a land when cycled (CR 702.29e)."""
    from mtg_utils._analysis.links.draws import card_draw_links
    from mtg_utils._analysis.links.gates import trees_for

    link = next((lk for lk in card_draw_links(card) if lk.cycling), None)
    if link is None:
        return None
    cells = counts()["cycled"]
    if link.verb == "SearchLibrary":
        return float(cells["finds_a_land"]["per_seen"])
    units = [u for tree in trees_for(dict(card)) for u in tree.units]
    if any(gives_itself_up(u) and _fetches(u) for u in units):
        return float(cells["goes_for_a_land"]["per_seen"])
    rows = cells["by_mana"]
    under = [row for row in rows if row["mana_from"] <= link.mana_in]
    return float((under or rows[:1])[-1]["per_seen"])


def gives_up(use_kind: str) -> bool:
    """Whether an ability of ``use_kind`` gives up its own land (:func:`kind`)."""
    return use_kind.startswith(HEAD)


def counted(use_kind: str) -> bool:
    """Whether its uses are read at the counted curve (:func:`uses`)."""
    return gives_up(use_kind) and AT_ONCE not in use_kind


def beside_a_fetch(use_kind: str) -> bool:
    """Whether the land of such an ability may go for a land instead."""
    return use_kind.startswith(f"{HEAD}{BESIDE_FETCH}:")


def _cell(way: str) -> Mapping[str, Any]:
    if way == BESIDE_FETCH:
        return counts()[BESIDE_FETCH]
    if way.startswith(WITH):
        return counts()["given_up_with"][way.removeprefix(WITH)]
    return next(r for r in counts()["given_up"] if r["mana_from"] == int(way))


def uses(use_kind: str, board: Board) -> tuple[tuple[int, float], ...]:
    """PER SEEN COPY: the uses on each own turn of an ability of ``use_kind``: its
    cell's counted curve in the games that reach the turn, its part of the land's one
    end where another way ends it too."""
    ways = [_cell(way) for way in use_kind.split(":")[1].split("+")]
    alone = [float(cell["per_seen"]) for cell in ways]
    part = max(alone) / sum(alone)
    return tuple(
        (turn, part * each * reached)
        for turn, (each, reached) in enumerate(
            zip(ways[0]["by_turn"], board.reaches, strict=False)
        )
        if each * reached
    )
