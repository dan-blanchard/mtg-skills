"""Conditions a boost asks that no one count holds as printed, read from the counted
part and a step of the ladder for the rest (the second round's leftovers; ruling G717;
row R2B.G3.o3 of ``data/quick_pass.json``). :func:`asks` names one as a
``BoostLink.asks`` key, :func:`chance` its share by own turn; both keyed on the typed
condition alone.

- BOTH SPELLS: "an instant card and a sorcery card are in your graveyard": the counted
  share with two or more of them there, times the condition value (that they are not
  both of one kind).
- THEIR LIFE: "an opponent has N or less life": your own counted life at that number,
  the other player's as yours.
- MUCH LIFE: "you have N or more life and an opponent M or less": the counted second,
  times the row's step for the first.
- AN ADVENTURE: "you own a card in exile that has an Adventure": the row's step.
- AN OFFER NOT TAKEN UP: "you may put a noncreature, nonland card from among them into
  your hand. If you don't, put a +1/+1 counter on it": the step of row R2B.step.m2.

This module holds no number but 0 and 1.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import having
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    filter_inzone_zones,
    filter_predicates,
    list_field,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.impact import Board

ROW = "R2B.G3.o3"
BOTH_SPELLS = "an instant and a sorcery in your graveyard"
THEIR_LIFE = "an opponent's life at most"
MUCH_LIFE = "your life high, an opponent's at most"
ADVENTURE = "a card with an Adventure in exile"
DECLINED = "an offer of the same ability not taken up"
KEYS = frozenset({BOTH_SPELLS, THEIR_LIFE, MUCH_LIFE, ADVENTURE, DECLINED})
#: The row of :data:`DECLINED`.
OFFER_ROW = "R2B.step.m2"
_SPELLS = having.GRAVEYARD + "yours:spells"
_KINDS = frozenset({"Instant", "Sorcery"})


def _qty(cond: object) -> object:
    return getattr(getattr(cond, "lhs", None), "qty", None)


def _number(cond: object) -> int:
    value = getattr(getattr(cond, "rhs", None), "value", None)
    return value if isinstance(value, int) else 0


def _life(cond: object) -> tuple[str, str]:
    """(whose life, the comparison) of a condition on a life total."""
    qty = _qty(cond)
    if tag_of(qty) != "LifeTotal":
        return "", ""
    whose = str(tag_of(getattr(qty, "player", None)))
    return whose, str(getattr(cond, "comparator", ""))


def _buried(cond: object) -> str:
    """The one card type a condition asks one or more of in your graveyard."""
    qty = _qty(cond)
    types = list_field(qty, "card_types")
    asked = (
        tag_of(qty) == "ZoneCardCount"
        and getattr(qty, "zone", None) == "Graveyard"
        and getattr(qty, "scope", None) == "Controller"
        and getattr(cond, "comparator", None) == "GE"
        and _number(cond) == 1
        and len(types) == 1
    )
    return str(types[0]) if asked else ""


def asks(cond: object) -> tuple[str, int, bool] | None:
    """The key and the number of a condition this module reads, ``None`` for any
    other."""
    if _life(cond) == ("Opponent", "LE"):
        return (THEIR_LIFE, _number(cond), False)
    if tag_of(cond) == "Not":
        done = getattr(cond, "condition", None)
        taken = getattr(done, "signal", None) == "OptionalEffectPerformed"
        return (DECLINED, 1, False) if taken else None
    if tag_of(cond) == "And":
        both = list_field(cond, "conditions")
        if {_buried(one) for one in both} == _KINDS:
            return (BOTH_SPELLS, len(both), False)
        lives = {_life(one): _number(one) for one in both}
        if set(lives) == {("Controller", "GE"), ("Opponent", "LE")}:
            return (MUCH_LIFE, lives["Opponent", "LE"], False)
    filt = getattr(cond, "filter", None)
    if (
        tag_of(cond) == "IsPresent"
        and "HasAdventure" in filter_predicates(filt)
        and set(filter_inzone_zones(filt)) == {"Exile"}
    ):
        return (ADVENTURE, 1, False)
    return None


def chance(key: str, number: int, board: Board) -> Callable[[int], float] | None:
    """The share of own turns ``turn`` on which the condition holds; ``None`` where
    its counted part is not counted on ``board``."""
    # the links import this module, and the quick pass imports them
    from mtg_utils._analysis.links import quick_pass as qp

    step = qp.row(OFFER_ROW if key == DECLINED else ROW)["things"].get(key)
    rest = qp.step(step) if step else 1
    if key == BOTH_SPELLS:
        return lambda turn: (
            board.conditional * (having.buried_at_least(_SPELLS, number, turn) or 0.0)
        )
    if key in (ADVENTURE, DECLINED):
        return lambda _turn: rest
    if having.life_at_most(number, board, 1) is None:
        return None
    return lambda turn: rest * (having.life_at_most(number, board, turn) or 0.0)
