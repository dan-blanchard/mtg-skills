"""HOW OFTEN AN ABILITY THAT ASKS ALL FIVE COLOURS IS USED, the one read of every
family (rulings G706, G717): few limited decks make a mana of each colour, so such an
ability is read at the counted share of casts that HAVE USED it, by own turns with the
lands for it (``data/five_colours.json``), never at any mana's use rate. QUICK PASS.

Two kinds of card (:func:`kind`): one that finds or makes any colour itself and has no
body, which a deck plays for that; and every other one. The kind and the price are words
on the link's use kind (:func:`kind`), so a family that reads its uses through
``impact.use_turns`` reads this with no line of its own.

Only on a board whose decks hold two colours (limited): on Brawl and Commander such a
card stands only in the deck of a commander of all five (CR 903.4, 903.5c), where its
price is a price of that mana like any other."""

from __future__ import annotations

import functools
import json
from dataclasses import replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._card_ir.crosswalk.core import iter_cost_leaves, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    cost_mana_asked,
    iter_typed_nodes,
    list_field,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board, Stays
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

_COLOURS = frozenset({"White", "Blue", "Black", "Red", "Green"})
#: The two counted curves, each the head of a link's use kind.
FOUND, ANY = "five_colours:found:", "five_colours:any:"
_HEADS = (FOUND, ANY)
_ANY_MANA = frozenset({"AnyOneColor", "AnyCombination", "AnyColor"})


@functools.cache
def curves() -> Mapping[str, Any]:
    """The pinned curves (``data/five_colours.json``)."""
    path = files("mtg_utils").joinpath("data/five_colours.json")
    return json.loads(path.read_text(encoding="utf-8"))


def asks_all(unit: AbilityUnit) -> bool:
    """Whether an activated ability asks a mana of each of the five colours."""
    if unit.origin != "ability" or unit.kind != "Activated":
        return False
    asked = {
        str(shard)
        for cost in unit.costs
        for leaf in iter_cost_leaves(cost.node)
        for shard in list_field(getattr(leaf, "cost", None), "shards")
    }
    return asked >= _COLOURS


def _finds(unit: AbilityUnit) -> bool:
    """A search for a land, or mana of any colour that does not spend the card."""
    given = any(
        tag_of(leaf) == "Sacrifice"
        for cost in unit.costs
        for leaf in iter_cost_leaves(cost.node)
    )
    for node in unit.iter_typed():
        if tag_of(node) == "SearchLibrary":
            wanted = list_field(getattr(node, "filter", None), "type_filters")
            if "Land" in wanted:
                return True
        if tag_of(node) == "Mana" and not given:
            made = {tag_of(n) for n in iter_typed_nodes(node)}
            if made & _ANY_MANA:
                return True
    return False


def kind(tree: ConceptTree, unit: AbilityUnit, plain: str) -> str:
    """The use kind ``plain`` of an ability, under its curve where it asks all five
    colours: a card that finds or makes any colour and has no body of its own (a
    Vehicle that finds a land is played for its body: counted with the rest)."""
    if not plain or not asks_all(unit):
        return plain
    body = tree.is_type("Creature") or "Vehicle" in tree.card_subtypes
    finds = not body and any(_finds(u) for u in tree.units if u is not unit)
    price = cost_mana_asked(getattr(unit.node, "cost", None)) or 0
    return f"{FOUND if finds else ANY}{price}:{plain}"


def handed[L](link: L, tree: ConceptTree, unit: AbilityUnit) -> L:
    """``link`` of an ability that a token has which ``unit`` makes for all five colours
    ("create a Dragon with 'When this token enters, ...'"): no more often than the unit
    is used, so it takes the unit's use kind."""
    one = cast("Any", link)
    if not one.delivery.startswith("granted:") or one.use_kind or not asks_all(unit):
        return link
    return replace(one, use_kind=kind(tree, unit, "mana"), repeatable=False)


def plain(use_kind: str) -> str:
    """A use kind without its curve: what the ability's price is but for its colours."""
    return use_kind.rpartition(":")[2]


def counted(use_kind: str, board: Board) -> bool:
    """Whether an ability of ``use_kind`` is read at a curve on ``board``."""
    held = curves()["meta"]["boards"].get(board.name) == "measured"
    return use_kind.startswith(_HEADS) and held


def used_by(use_kind: str, cast_on: int, turn: int, mana_value: float) -> float:
    """PER CAST: the share of the copies cast on own turn ``cast_on`` whose ability has
    been used by the end of own turn ``turn`` (the card's stay is inside): the curve at
    how many of those turns had the lands for its price (``having``'s counted lands, the
    card's own cost off on the turn it is cast)."""
    from mtg_utils._analysis.links import having

    _head, which, asked, _plain = use_kind.split(":")
    curve, price = curves()["used_by"][which], int(asked)

    def lands(at: int, short: int = 0) -> float:
        need = price - short + (round(mana_value) if at == cast_on else 0)
        return sum(share for n, share in having.lands_out(at) if n >= need)

    out = before = near = 0.0
    for at in range(max(cast_on, 1), turn + 1):
        fits, near = max(before, lands(at)), max(near, lands(at, 1))
        out += (fits - before) * curve[min(turn - at + 1, len(curve) - 1)]
        before = fits
    # used with no turn yet that had the lands: something else made the last mana, so
    # it is read on the copies one land short (the count pools every turn before: LOW)
    return out + (near - before) * curve[0]


def uses(
    use_kind: str,
    mana_value: float,
    board: Board,
    stays: Stays,
    *,
    repeatable: bool,
) -> tuple[tuple[int, float], ...]:
    """PER SEEN COPY: how often an ability that asks all five colours is used on each of
    your turns: its first use on the counted curve (:func:`used_by`), in the games that
    reach the turn; one that is not used up (no sacrifice of its card, no exhaust)
    again once on each later turn its card is out (stated)."""
    from mtg_utils._analysis.links.impact import _own_stay, arrival_class

    out: dict[int, float] = {}
    for cast_on, share in board.arrival.turns(
        mana_value, board.reaches, arrival_class(stays)
    ):
        before, again = 0.0, 0.0
        for turn in range(cast_on, len(board.reaches)):
            now = used_by(use_kind, cast_on, turn, mana_value)
            if repeatable and turn > cast_on:
                left = _own_stay(board, stays, turn - cast_on, cast_on, mana_value)
                was = _own_stay(board, stays, turn - 1 - cast_on, cast_on, mana_value)
                again *= left / was if was else 0.0
            else:
                again = 0.0
            weight = share * board.reaches[turn]
            out[turn] = out.get(turn, 0.0) + weight * (now - before + again)
            again += now - before
            before = now
    return tuple(sorted((turn, n) for turn, n in out.items() if n))
