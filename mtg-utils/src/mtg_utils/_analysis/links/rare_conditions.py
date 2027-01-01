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
  your hand. If you don't, put a +1/+1 counter on it": the step of row R2B.G3.o3, where
  nobody counts the offer's own share (``gates.missed`` reads what that leaves).
- COLOURED SYMBOLS: "if it has three or more colored mana symbols in its mana cost", of
  a card looked at: the counted share of limited's nonland cards that show so many
  (``data/coloured_symbols.json``), where the card is no land.
- EVIDENCE of a total mana value (:func:`evidence`, a price and no condition): the
  counted share of your turns on which it can be paid; a total nobody counted by your
  graveyard's counted cards, as many as it takes at your casts' mean mana value, at the
  rate the counted total stands to its own such reading. FORAGE (:func:`forage`): three
  cards there.
- WHAT THE LINE ITSELF HAS JUST DONE (:func:`of_its_own_line`, row W5.own_line: a
  placement "if you do", "when you discard a card this way"): the chance that you have
  what it takes, or every use.
- AN ATTACK ON A BATTLE, the trigger's own event or a state asked of an attacker
  ("if it's attacking a battle"): the row's step.
- THE THIRD TIME THIS TURN, and THREE COLOURS of mana spent on one use: the row's step.
- A PLAYER HIT ("if a player is dealt damage this way", of damage with one target): the
  gate reads it, by what the same line's removal leaves (``impact.left_for_a_player``).
- AN OPPONENT'S OFFER NOT TAKEN UP (row R2B.G8.o4): what the offer leaves
  (:func:`left_by_them`).

This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
import json
import math
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import having
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_predicates,
    list_field,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from mtg_utils._analysis.links.impact import Board

ROW = "R2B.G3.o3"
BOTH_SPELLS = "an instant and a sorcery in your graveyard"
THEIR_LIFE = "an opponent's life at most"
MUCH_LIFE = "your life high, an opponent's at most"
OWN_LIFE = "your life at most"
#: ``having.life_above_the_start``.
ABOVE_THE_START = "your life above its starting total"
ADVENTURE = "a card with an Adventure in exile"
DECLINED = "an offer of the same ability not taken up"
A_BATTLE = "an attack on a battle"
THIRD_TIME = "the third time or later this turn"
THREE_COLOURS = "mana of three colours spent on one use"
PLAYER_HIT = "a player dealt the line's own damage"
#: The states of a creature that attacks one, or did this turn (slots of OUR OWN).
_ON_A_BATTLE = frozenset({"AttackingBattle", "AttackedThisTurnBattle"})
#: What the same line's instruction just before always brings about.
DOORS = "two or more unlocked doors of your Rooms"

DONE = "done by the line itself"
COLOURED = "a card looked at with several coloured symbols in its cost"
#: The things nobody counts at all: the ladder's step alone.
_BY_STEP = frozenset(
    {ADVENTURE, DECLINED, A_BATTLE, THIRD_TIME, THREE_COLOURS, DOORS, DONE}
)
KEYS = _BY_STEP | {BOTH_SPELLS, COLOURED, THEIR_LIFE, MUCH_LIFE, ABOVE_THE_START}
KEYS |= {OWN_LIFE}
#: The row of a condition on what the same line has just done.
OWN_LINE_ROW = "W5.own_line"
#: The instructions that take a creature: yours, where you have one.
_TAKES = frozenset({"Bounce", "Sacrifice", "Destroy", "ChangeZone"})
#: The row of the same offer made to an opponent.
THEIR_OFFER_ROW = "R2B.G8.o4"
#: The general input of what another player gives to be spared a line.
THEIR_CHOICE = "their_choice"
#: The general input of how often you have a card in hand for a discard you may make.
CARD_TO_DISCARD = "card_to_discard"
_SPELLS = having.GRAVEYARD + "yours:spells"
_BURIED = having.GRAVEYARD + "yours:all"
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


def life_above(cond: object) -> int | None:
    """How far above its starting total a condition asks your life to be at the least
    ("greater than your starting life total": 1; "at least 10 greater": 10); ``None``
    for any other."""
    if (asks(cond) or ("",))[0] == ABOVE_THE_START:
        return 1
    more = getattr(cond, "comparator", "") == "GE"
    return _number(cond) if more and tag_of(_qty(cond)) == "LifeAboveStarting" else None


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


def _hits_a_player(both: Sequence[object]) -> bool:
    """Whether a condition's parts ask that damage was dealt and that what it was dealt
    to is no permanent of any kind ("if a player is dealt damage this way": Play with
    Fire), whatever the order they stand in."""
    dealt = [one for one in both if tag_of(one) == "PreviousEffectAmount"]
    spared = [getattr(one, "condition", None) for one in both if tag_of(one) == "Not"]
    if len(dealt) != 1 or len(spared) != 1 or len(both) != len(dealt) + len(spared):
        return False
    hit, filt = dealt[0], getattr(spared[0], "filter", None)
    return (
        getattr(hit, "comparator", "") == "GT"
        and tag_of(getattr(hit, "rhs", None)) == "Fixed"
        and not _number(hit)
        and tag_of(spared[0]) == "TargetMatchesFilter"
        and list_field(filt, "type_filters") == ["Permanent"]
        and not filter_predicates(filt)
        and not filter_controller(filt)
    )


def asks(cond: object) -> tuple[str, int, bool] | None:
    """The key and the number of a condition this module reads, ``None`` for any
    other."""
    if _life(cond) == ("Opponent", "LE"):
        return (THEIR_LIFE, _number(cond), False)
    if _life(cond) == ("Controller", "LE"):
        return (OWN_LIFE, _number(cond), False)
    than = getattr(getattr(cond, "rhs", None), "qty", None)
    if _life(cond) == ("Controller", "GT") and tag_of(than) == "StartingLifeTotal":
        return (ABOVE_THE_START, 1, False)
    asked = _qty(cond)
    if tag_of(asked) == "ManaSymbolsInManaCost" and _number(cond) > 1:
        many = getattr(cond, "comparator", "") == "GE"
        any_colour = getattr(asked, "color", None) is None
        return (COLOURED, _number(cond), False) if many and any_colour else None
    if tag_of(asked) == "UnlockedDoorCount" and _number(cond) > 1:
        many = getattr(cond, "comparator", "") == "GE"
        return (DOORS, 1, False) if many else None
    if tag_of(cond) == "Not":
        done = getattr(cond, "condition", None)
        taken = getattr(done, "signal", None) == "OptionalEffectPerformed"
        return (DECLINED, 1, False) if taken else None
    if tag_of(cond) == "And":
        both = list_field(cond, "conditions")
        if {_buried(one) for one in both} == _KINDS:
            return (BOTH_SPELLS, len(both), False)
        if _hits_a_player(both):
            return (PLAYER_HIT, 1, False)
        lives = {_life(one): _number(one) for one in both}
        if set(lives) == {("Controller", "GE"), ("Opponent", "LE")}:
            return (MUCH_LIFE, lives["Opponent", "LE"], False)
    filt = getattr(cond, "filter", None)
    if _ON_A_BATTLE & set(filter_predicates(filt)):
        return (A_BATTLE, 1, False)
    if (
        tag_of(cond) == "IsPresent"
        and "HasAdventure" in filter_predicates(filt)
        and set(filter_inzone_zones(filt)) == {"Exile"}
    ):
        return (ADVENTURE, 1, False)
    return None


def attacks_a_battle(trig: object) -> tuple[str, int, bool] | None:
    """The key of a trigger that waits for an attack on a battle ("Whenever this
    creature attacks a battle"), ``None`` for one on whatever is attacked."""
    asked = getattr(trig, "attack_target_filter", None) == "Battle"
    return (A_BATTLE, 1, False) if asked else None


def _three() -> int:
    """The least number of times or of colours the step "seldom" is stated for."""
    from mtg_utils._analysis.links import quick_pass as qp

    return int(qp.row(OWN_LINE_ROW)["three"])


def of_its_own_line(
    cond: object, before: Sequence[object], *, may: bool
) -> tuple[str, int, bool] | None:
    """What a condition on what the instructions ``before`` it have just done, or on how
    often or with what mana the line is used, asks: the creature of yours the last one
    takes ("return another creature you control. If you do": Mistbreath Elder), nothing
    where a card just drawn is discarded (Talion's Messenger); ``None`` for any other.
    ``may``: the last one is optional."""
    cond = getattr(cond, "inner", cond) if tag_of(cond) == "ConditionInstead" else cond
    tag, last = tag_of(cond), before[-1] if before else None
    if tag == "AbilityUseCountThisTurn":
        return (THIRD_TIME, 1, False) if getattr(cond, "n", 0) >= _three() else None
    if tag_of(_qty(cond)) == "ManaSpentToCast":
        colours = tag_of(getattr(_qty(cond), "metric", None)) == "DistinctColors"
        many = colours and _number(cond) >= _three()
        return (THREE_COLOURS, 1, False) if many else None
    taken = getattr(last, "target", None)
    of_yours = filter_core_types(taken) == ("Creature",) and tag_of(last) in _TAKES
    if tag == "EffectOutcome":
        took = getattr(cond, "signal", None) == "OptionalEffectPerformed" and not may
        mine = filter_controller(taken) == "You"
        plain = set(filter_predicates(taken)) == {"Another"}
        found = took and of_yours and mine and plain
        return (having.CREATURE, 1, True) if found else None
    both = (
        {tag_of(c): c for c in list_field(cond, "conditions")} if tag == "And" else {}
    )
    if set(both) == {"WhenYouDo", "ZoneChangedThisWay"}:
        drew = [tag_of(one) for one in before[-2:]] == ["Draw", "Discard"]
        gone = getattr(both["ZoneChangedThisWay"], "filter", None)
        # "a nonland card this way" (Teo, Spirited Glider) is not every use
        every = [str(t) for t in list_field(gone, "type_filters")] == ["Card"]
        return (DONE, 1, False) if drew and every and not may else None
    return None


def left_by_them(board: Board) -> float:
    """How often the opponent a line offers a choice turns it down: the offered half
    reads at the condition value, and the other takes what it leaves (one choice, never
    two chances)."""
    return 1 - board.conditional


def their_answer(link: object, what: str) -> float | None:
    """Of the times a line lets another player give something or be hurt, the counted
    share in which they give a ``card``, a ``permanent`` or neither (``life``): three
    arms of one choice, by whether the line comes once or again and again; the life as
    often as the line's own uses took it, where the logs show that
    (``own_counts.Use.taken_as_life``). ``None`` for an offer nobody counted (one thing
    alone: Painful Quandary)."""
    from mtg_utils._analysis.links.impact import inputs

    counted = getattr(link, "own_use", None)
    if what == "life" and getattr(counted, "taken_as_life", None) is not None:
        return float(cast("Any", counted).taken_as_life)
    row = inputs()[THEIR_CHOICE]["offers"].get(getattr(link, "instead", ""))
    if row is None:
        return None
    again = getattr(link, "repeatable", False)
    return float(row["each turn" if again else "once"][what])


#: What brings a line, by its delivery (:func:`a_card_to_discard`): each kind counted
#: on lines of its own; any other trigger, and a loyalty ability, is another event.
_BROUGHT_BY = {
    "spell": "a spell",
    "triggered:phase": "a step",
    "triggered:taps": "a tap or an attack",
    "triggered:attacks": "a tap or an attack",
}


def a_card_to_discard(link: object) -> float | None:
    """Of the times a line of yours lets you discard a card for what follows, the
    counted share with a card in hand to discard, by what brings the line; ``None``
    for a line that asks for none, or one no kind of line was counted for (an activated
    ability, a step of another player's turn), or whose own count holds the share that
    was taken. That you may refuse is no condition."""
    from mtg_utils._analysis.links.impact import inputs

    counted = getattr(link, "own_use", None)
    if counted is not None and counted.holds and counted.accepted is not None:
        return None
    delivery = getattr(link, "delivery", "")
    event = delivery == "loyalty" or delivery.startswith("triggered:")
    asks = getattr(link, "card_first", False) or getattr(link, "price", "") == "card"
    if not asks or not (event or delivery == "spell") or getattr(link, "turns", ""):
        return None
    kind = _BROUGHT_BY.get(delivery, "another event")
    if getattr(link, "chapter", 0):
        kind = "a step"
    elif delivery == "triggered:enters" and getattr(link, "own_moment", False):
        kind = "an arrival"
    return float(inputs()[CARD_TO_DISCARD]["by_line"][kind]["share"])


def evidence(total: int, turn: int) -> float:
    """The chance that evidence of a total mana value of ``total`` (CR 701.59a) can be
    paid on own turn ``turn``: counted for the totals ``data/ways_given.json`` holds;
    for another, :func:`_by_the_mean` times the least counted total's share over its own
    (stated); 1 where none is asked."""
    from mtg_utils._analysis.links import ways

    if not total:
        return 1.0
    counted = ways.evidence_on(turn)
    if total in counted:
        return counted[total]
    near = min(counted)
    read = _by_the_mean(near, turn)
    return min(1.0, _by_the_mean(total, turn) * counted[near] / read) if read else 0.0


def _by_the_mean(total: int, turn: int) -> float:
    """The counted chance that your graveyard holds as many cards as evidence of
    ``total`` takes at your casts' mean mana value, at the end of own turn ``turn``
    (HIGH: a land there brings none)."""
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input, own_casts

    kinds = [
        k for k in own_cast_rates_input()["meta"]["kinds"] if k.startswith("mv_ge")
    ]
    casts = own_casts("all", turn)
    # the mean of a number is the sum of its chances to be one, two, ... or more
    mean = 1 + math.fsum(own_casts(kind, turn) for kind in kinds) / casts
    return having.buried_at_least(_BURIED, math.ceil(total / mean), turn) or 0.0


def forage(turn: int, board: Board) -> float:
    """The chance that you can forage at the end of own turn ``turn`` (CR 701.61a): your
    graveyard holds three cards, or you have a Food to sacrifice; both counted, taken as
    independent of each other. LOW for a deck that makes Foods."""
    from mtg_utils._analysis.links import how_many
    from mtg_utils._analysis.links.holds import FORAGED

    buried = having.buried_at_least(_BURIED, FORAGED, turn) or 0.0
    food = f"{how_many.PERMANENT}Subtype:Food"
    foods = how_many.levels(food, board, turn, out=False, itself=False)
    return 1 - (1 - buried) * (1 - sum(share for n, share in foods if n))


@functools.cache
def coloured_symbols() -> Mapping[str, Any]:
    """How many coloured mana symbols the nonland cards of limited's decks show
    (``data/coloured_symbols.json``)."""
    path = files("mtg_utils").joinpath("data/coloured_symbols.json")
    return json.loads(path.read_text(encoding="utf-8"))


def chance(key: str, number: int, board: Board) -> Callable[[int], float] | None:
    """The share of own turns ``turn`` on which the condition holds; ``None`` where
    its counted part is not counted on ``board``."""
    # the links import this module, and the quick pass imports them
    from mtg_utils._analysis.links import quick_pass as qp

    step = qp.row(ROW)["things"].get(key)
    rest = qp.step(step) if step else 1
    if key == BOTH_SPELLS:
        return lambda turn: (
            board.conditional * (having.buried_at_least(_SPELLS, number, turn) or 0.0)
        )
    if key in _BY_STEP:
        return lambda _turn: rest
    if key == COLOURED:
        shown = float(coloured_symbols()["at_least"].get(str(number), 0))
        return lambda _turn: shown * (1 - board.hand_land_share)
    if key == ABOVE_THE_START:
        # counted on limited alone, whose players start at 20: elsewhere the one value
        above = having.life_above_the_start
        return lambda turn: (
            board.conditional if (held := above(board, turn)) is None else held
        )
    if having.life_at_most(number, board, 1) is None:
        return None
    return lambda turn: rest * (having.life_at_most(number, board, turn) or 0.0)
