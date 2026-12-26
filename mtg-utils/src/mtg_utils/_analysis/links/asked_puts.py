"""A return from a graveyard asked in a way the supply holds no cell for, said in asks
it holds (row R2N.G4.c4 of ``data/quick_pass.json``; a completed dungeon's step:
R2N.step.c4).

:func:`arms` gives the link's readings as ``(share, link)`` pairs that ADD, each link
one card under a bound ``graveyard_supply.json`` has a cell for:

- a TOTAL over the cards together ("up to two creature cards with total mana value 4 or
  less"): one card under the total, and a second as often as the graveyard holds two at
  half of it;
- a bound by ANOTHER creature's mana value ("lesser mana value", the one that died or
was given up): each mana value at its share of a deck's creature cards;
- a bound by the LIFE YOU GAINED THIS TURN: one life (ruling G717: a count nobody holds
is one), on the turns you gained some, by the counted turns and the card's own gains;
- a bound by the PERMANENT CARDS IN YOUR GRAVEYARD: their mean on the turn of the cast;
- a card that is MULTICOLOURED, not legendary, or of no more than the card's own power:
  the share of cards that are, thinned out of the graveyard's;
- "nonbattle", "non-Rogue": hardly a card is left out.

This module holds no number but 0 and 1.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import holds, turn_events
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import list_field, or_arms

if TYPE_CHECKING:
    from collections.abc import Iterable

    from mtg_utils._analysis.links.enters import EnterLink
    from mtg_utils._analysis.links.impact import Board

ROW, DUNGEON_ROW = "R2N.G4.c4", "R2N.step.c4"
#: What a bound counts (:attr:`EnterLink.bound_on`), phase's tag of it.
LIFE_GAINED = "LifeGained"
ANOTHERS_VALUE = "ObjectManaValue"
BURIED = "ZoneCardCount"
OWN_POWER = "Power"
#: The lands you control, which phase counts as it does any kind of permanent.
_PERMANENTS, LANDS_OUT = "ObjectCount", "ObjectCount:Land"
#: What a condition asks (:attr:`EnterLink.asks_for`) that this module reads.
DUNGEON = "CompletedDungeon"
#: The narrowing tokens that leave hardly a card out, by kind; a card other than the one
#: that set the trigger off is any other.
_NON, _OTHER = "Non", "OtherThanTriggerObject"
#: ``deaths``' word of a condition no board carries, which holds a use to once.
_CONDITION = "a condition"
_CMC, _TOTAL = "Cmc", "TotalManaValue"
_YOURS, _THEIRS = "yours", "theirs"


def _your_lands(filt: object) -> bool:
    """Whether a counted kind is the lands you control and asks nothing else."""
    words = [*list_field(filt, "type_filters"), *list_field(filt, "properties")]
    return words == ["Land"] and getattr(filt, "controller", None) == "You"


def facts(filt: object, conditions: Iterable[object]) -> dict[str, Any]:
    """:attr:`EnterLink.bound_on` and :attr:`EnterLink.asks_for`: the tag of what a
    bound on the put card counts, and of the one condition the put stands under."""
    counted = ""
    for arm in or_arms(filt):
        for prop in list_field(arm, "properties"):
            qty = getattr(getattr(prop, "value", None), "qty", None)
            tag = str(tag_of(qty) or "")
            if tag == _PERMANENTS and _your_lands(getattr(qty, "filter", None)):
                tag = LANDS_OUT
            counted = counted or tag
    asked = [c for c in conditions if tag_of(c)]
    first = asked[0] if len(asked) == 1 else None
    inside = getattr(getattr(first, "lhs", None), "qty", None)
    return {
        "bound_on": counted,
        "asks_for": str(tag_of(inside) or tag_of(first) or ""),
    }


def _values() -> list[tuple[int, float]]:
    """(a mana value, its share of a deck's creature cards)."""
    whole = ck.played(lambda has, _mv: ck.CREATURE in has)
    top = max(int(n) for row in ck.table()["types"].values() for n in row)
    return [
        (n, ck.played(lambda has, mv, n=n: ck.CREATURE in has and mv == n) / whole)
        for n in range(top + 1)
    ]


def _mean_turn(card: dict, board: Board) -> int:
    from mtg_utils._analysis.links.arrivals_impact import arrival_rows

    rows = arrival_rows(card, board)
    whole = sum(share for _turn, share in rows)
    return round(sum(t * share for t, share in rows) / whole) if whole else 1


def _under(
    bound: int, link: EnterLink, card: dict, board: Board
) -> tuple[float, tuple[str, ...]]:
    """(what the supply's cell is taken at, the token) of "mana value ``bound`` or
    less": its own cell, the smallest cell thinned to the cards under a smaller bound,
    no bound above the largest."""
    from mtg_utils._analysis.links import arrivals_impact as ar

    keys = ar._bound_keys()  # noqa: SLF001
    if ar._was_there(link, card):  # noqa: SLF001
        # the line's count holds a card under the bound: the kinds of the nearest cell
        at = max(bound, keys[0])
        return 1.0, (f"{_CMC}:LE:{at}",) if at <= keys[-1] else ()
    if bound < 1:
        return 0.0, ()
    if bound > keys[-1]:
        return 1.0, ()
    if bound >= keys[0]:
        return 1.0, (f"{_CMC}:LE:{bound}",)
    whole = _held(keys[0], link, card, board)
    share = _held(bound, link, card, board) / whole if whole else 0.0
    return share, (f"{_CMC}:LE:{keys[0]}",)


def _held(bound: int | None, link: EnterLink, card: dict, board: Board) -> float:
    """The share of graveyards that hold a creature card under ``bound`` on the mean
    turn of the card's casts."""
    from mtg_utils._analysis.links import arrivals_impact as ar

    side = _THEIRS if link.zone_whose == _THEIRS else _YOURS
    cell = ar.supply_cell(side, _mean_turn(card, board))
    keys = ar._bound_keys()  # noqa: SLF001
    if bound is None or bound > keys[-1]:
        return ar._share(cell, None)  # noqa: SLF001
    held = ar._share(cell, max(bound, keys[0]))  # noqa: SLF001
    if bound >= keys[0]:
        return held
    # the cards under the smallest cell, thinned to those under a smaller bound
    few = sum(s for n, s in _values() if n <= bound)
    return 1 - (1 - held) ** (few / sum(s for n, s in _values() if n <= keys[0]))


def _thinned(
    share: float, bound: int | None, link: EnterLink, card: dict, board: Board
) -> float:
    """How often a graveyard that holds a card under ``bound`` holds one of the
    ``share`` of them that is asked for, on the mean turn of the card's casts; always
    where the line's own count holds that it did."""
    from mtg_utils._analysis.links import arrivals_impact as ar

    if ar._was_there(link, card):  # noqa: SLF001
        return 1.0
    held = _held(bound, link, card, board)
    return (1 - (1 - held) ** share) / held if held else 0.0


def _second(bound: int, link: EnterLink, card: dict, board: Board) -> float:
    """How often a graveyard that holds one card under ``bound`` holds two."""
    held = _held(bound, link, card, board)
    if not 0 < held < 1:
        return 0.0
    mean = -math.log(1 - held)
    return (1 - (1 + mean) * math.exp(-mean)) / held


def _past_the_condition(link: EnterLink) -> tuple[str, ...]:
    if not link.conditional or link.own_condition:
        return link.unpriced
    return tuple(word for word in link.unpriced if word != _CONDITION)


def _gained(link: EnterLink, card: dict, board: Board) -> float:
    """The share of the trigger's turns on which you gained life: the counted turns, and
    the card's own gains spread over the turns it is out."""
    from mtg_utils._analysis.links import arrivals_impact as ar
    from mtg_utils._analysis.links.life_impact import life_moved

    link = replace(link, conditional=False, unpriced=_past_the_condition(link))
    counted = turn_events.at_least("gained", 1, _mean_turn(card, board)) or 0.0
    out = sum(n for _t, n in ar.use_plan(link, card, board).profile)
    own = min(1.0, max(0.0, life_moved(card, board).yours) / out) if out else 0.0
    return 1 - (1 - counted) * (1 - own)


def _completed(link: EnterLink, card: dict, board: Board) -> float:
    """The counted share of the trigger's turns with a dungeon completed by then
    (``gates.dungeon_completed``); the row's own step for a card that gives the
    initiative, which nobody counted."""
    from mtg_utils._analysis.links import arrivals_impact as ar
    from mtg_utils._analysis.links import gates

    if not (kind := gates.asked_by(holds.DUNGEON, card)):
        return qp.factor(qp.row(DUNGEON_ROW))
    free = replace(link, conditional=False, unpriced=_past_the_condition(link))
    turns = ar.use_plan(free, card, board).profile
    looked = gates.looked_at(link, kind)
    met = sum(n * gates.dungeon_completed(kind, looked, t) for t, n in turns)
    return met / sum(n for _t, n in turns) if turns else 0.0


def _bounds(link: EnterLink, card: dict, board: Board) -> list[tuple[float, int]]:
    """The mana value bound of a "counted" token, as (share, bound)."""
    if link.bound_on == ANOTHERS_VALUE:
        return [(share, n) for n, share in _values()]
    if link.bound_on == LIFE_GAINED:
        return [(1.0, 1)]
    if link.bound_on == BURIED:
        from mtg_utils._analysis.links import arrivals_impact as ar

        cell = ar.supply_cell(_YOURS, _mean_turn(card, board))
        return [(1.0, round(float(cell["nonland_permanent"]["mean"])))]
    return [(1.0, link.own_bound)] if link.own_bound else []


def _share_of(token: str, link: EnterLink, board: Board) -> float | None:
    """The share of a graveyard's cards a token without a mana value takes, ``None`` for
    one this module does not read."""
    kind = token.partition(":")[0]
    if kind in (_NON, _OTHER):
        return 1.0
    if token == "ColorCount:GE:2":
        return board.multicoloured
    if token == "NotSupertype:Legendary":
        return 1 - float(ck.table()["legendary"])
    if token == "Power:LE:counted" and link.own_bound:
        return ck.of_power(f"{kind}:LE:{link.own_bound}")
    return None


def arms(
    link: EnterLink, card: dict, board: Board
) -> tuple[str, tuple[tuple[float, EnterLink], ...]]:
    """(the row's id, the readings of ``link`` that add up); ``("", ())`` where nothing
    here reads it."""
    none = ("", ())
    row, factor = ROW, 1.0
    if link.conditional and not link.own_condition:
        if link.asks_for == DUNGEON:
            row, factor = DUNGEON_ROW, _completed(link, card, board)
        elif link.asks_for == LIFE_GAINED:
            factor = _gained(link, card, board)
        else:
            return none
    kept: tuple[str, ...] = ()
    bounds: list[tuple[float, int]] = []
    shares: list[float] = []
    for token in link.narrowed:
        kind, _, rest = token.partition(":")
        how, _, number = rest.partition(":")
        if token == "Non:Land":
            kept = (*kept, token)
        elif kind == _CMC and number == "counted" and how in ("LE", "LT"):
            less = how == "LT"
            bounds = [(s, n - less) for s, n in _bounds(link, card, board)]
            if not bounds:
                return none
        elif kind == _TOTAL and how == "LE" and number.isdigit():
            total = int(number)
            # a total over the cards together asks for more than one
            bounds = [(1.0, total)]
            bounds.append((_second(total // 2, link, card, board), total // 2))
        elif kind == _TOTAL and token == f"{_TOTAL}:LE:X":
            kept = (*kept, f"{_CMC}:LE:X")
        elif kind == _CMC and how == "LE" and number.isdigit():
            bounds = [(1.0, int(number))]
        elif (share := _share_of(token, link, board)) is not None:
            shares.append(share)
        else:
            return none
    thin = bounds[0][1] if len(bounds) == 1 else None
    for share in shares:
        if share < 1:
            factor *= _thinned(share, thin, link, card, board)
    plain = replace(
        link,
        conditional=False,
        count="one",
        amount=1,
        narrowed=kept,
        own_bound=None,
        # the condition is in the share: the trigger is asked at each of its turns
        unpriced=_past_the_condition(link),
    )
    out = []
    for share, bound in bounds or [(1.0, 0)]:
        at, token = _under(bound, link, card, board) if bounds else (1.0, ())
        if share * at * factor > 0:
            out.append((share * at * factor, replace(plain, narrowed=(*kept, *token))))
    return row, tuple(out)
