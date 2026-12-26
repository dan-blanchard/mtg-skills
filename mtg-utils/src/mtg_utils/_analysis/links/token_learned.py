"""What a token you make has of its OWN that no number reads and a card's same line is
LEARNED for (``data/learned_lines.json``): firebending's mana, a Pilot that crews as if
it were stronger. The line that makes the token holds the learned kind beside its count
and its body, at the token's own turns out. Facts and amounts; no worth."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import token_bodies as tb
from mtg_utils._analysis.links import token_body_impact as tbi
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import list_field

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

FIREBENDING = "N9"
CREWS_STRONGER = "static:CrewContribution"
#: "Can't be blocked by more than one creature" (White Tiger, Ava Ayala's Tiger God).
ONE_BLOCKER = "static:CantBeBlockedByMoreThan"
#: A token's keyword or static of its own (phase's names), by its learned kind.
KINDS = {
    "Firebending": FIREBENDING,
    "CrewContribution": CREWS_STRONGER,
    "CantBeBlockedByMoreThan": ONE_BLOCKER,
}
#: The kinds that count what happens as the token attacks, the others its turns out.
_AT_AN_ATTACK = frozenset({FIREBENDING})
_ATTACKS = "attacks"


def kinds(unit: AbilityUnit) -> tuple[str, ...]:
    """The learned kinds of what the tokens ``unit`` makes for you have themselves."""
    own: dict[str, None] = {}
    for node in (c.node for c in unit.effects):
        if (
            tag_of(node) != "Token"
            or tag_of(getattr(node, "owner", None)) != "Controller"
        ):
            continue
        names = [getattr(word, "key", word) for word in list_field(node, "keywords")]
        for static in list_field(node, "static_abilities"):
            mode = getattr(static, "mode", None)
            names.append(getattr(mode, "key", mode))
        own |= {KINDS[name]: None for name in map(str, names) if name in KINDS}
    return tuple(own)


def kinds_at(card: dict, index: int) -> tuple[str, ...]:
    """:func:`kinds` of the unit ``index`` of ``card``'s front face."""
    tree = _front_tree(card)
    if tree is None or not 0 <= index < len(tree.units):
        return ()
    return kinds(tree.units[index])


def amount(card: dict, board: Board, index: int, kind: str) -> float:
    """How much of ``kind`` the tokens of the card's unit ``index`` bring over a game:
    their own turns out, or their attacks on each turn after the one they come on."""
    attack = board.combat_rate(_ATTACKS)

    def turns(made: int) -> float:
        out = tbi.token_stay(made, board, one_turn=False)
        if kind in _AT_AN_ATTACK:
            return sum(share for turn, share in out if turn > made) * attack
        return sum(share for _turn, share in out)

    return sum(
        im.body_worth(card, link, board, turns)
        for link in tb.card_token_body_links(card)
        if link.unit.rpartition("|")[2] == str(index)
    )


__all__ = [
    "CREWS_STRONGER",
    "FIREBENDING",
    "KINDS",
    "ONE_BLOCKER",
    "amount",
    "kinds",
    "kinds_at",
]
