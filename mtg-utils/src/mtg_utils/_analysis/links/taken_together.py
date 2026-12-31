"""THE MODES ONE USE TAKES TOGETHER, as a number (the owner's decision 263; ADR-0070's
amendment "a card that lets you take more than one mode").

The options of ONE choice are compared, each at its full number (decisions 122 and 125,
``choices.Option``). Where a card lets one use take more than one of them for its one
price, the family's figure is that of the modes taken together: as many as the card
allows, the best first, each worth what it is worth alone, for that already holds the
chance that it has something to do (:func:`taken`). Never more than there is to take:
two modes that aim at one kind of creature are read beside each other as two
instructions of one spell are (``impact.use_value``).

How many it allows (:func:`may_take`), a fact of the text (``Option``):

- "choose one or both", "choose two", "one or more": that many (CR 700.2d);
- "if you control a Wizard as you cast this spell, you may choose two instead": two on
  the counted share of the uses that meet the condition (``gates.share_asked``), one on
  the rest. A condition nobody counts (a commander you control) adds nothing: LOW;
- "up to five {P} worth of modes" (CR 700.2i) and "choose three. You may choose the same
  mode more than once": the best purchase. A mode's figures are read at as many as the
  whole budget buys of it (``Option.times``), and a purchase that takes fewer of it has
  that share of them;
- "choose one that hasn't been chosen": one a use, each use another one, over the uses
  the ability is seen to have (:func:`uses_in_all`).

NOT here: modes that each have a cost of their own, or a cost for each mode more, are
ways to cast the card (``ways.card_casts``); two loyalty abilities, of which a turn
takes one (CR 606.3), are a choice of one; a choice another player makes takes none.
What a use takes is each family's own best, as every option stands at its full number in
every family: which of them a player takes is a matter of worth across families."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import product
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import gates
from mtg_utils._analysis.links.choices import Option, own_choice, raised_when
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.impact import Board

    #: The modes one share of the uses takes, each with how much of its figure.
    type Picked = tuple[tuple[Option, float], ...]


def several(link: object) -> Option | None:
    """The option ``link`` is part of where one use, or one after another, may take more
    than one of its choice; ``None`` for any other link."""
    option = own_choice(getattr(link, "option", None))
    if option is None or option.printed <= 1:
        return None
    more = option.chosen > 1 or option.more > 1 or option.budget > 1 or option.once
    return option if more else None


def may_take(link: object, card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """(How many of its choice's modes a use of ``link`` takes, on what share of the
    uses), for a choice that counts modes; ``()`` for one that has a budget and for a
    link of no such choice."""
    option = several(link)
    if option is None or option.budget:
        return ()
    share = raised_share(link, card, board)
    plain = ((max(1, option.chosen), 1.0 - share),) if share < 1 else ()
    return (*plain, (option.more, share)) if share else plain


def raised_share(link: object, card: dict, board: Board) -> float:
    """The share of ``link``'s uses on which a stated condition lets it take more modes
    (``Option.more``): 0 with none, and for one nobody counts."""
    option = several(link)
    if option is None or not option.more:
        return 0.0
    asked = (raised_when(tree, option) for tree in trees_for(dict(card)))
    cond = next((one for one in asked if one is not None), None)
    if cond is None:
        return 0.0
    return gates.share_asked(cond, link, card, board) or 0.0


def always_taken(link: object, card: dict, board: Board) -> float:
    """The share of the uses on which a mode is taken whatever the others do, for the
    card lets one use take it beside them: what a measured share of the casts that take
    one mode of a "choose one" leaves out (``Board.modal_sweep_share``)."""
    option = several(link)
    if option is None or option.budget:
        return 0.0
    return sum(share for count, share in may_take(link, card, board) if count > 1)


def uses_in_all(link: object, card: dict, board: Board) -> tuple[float, float]:
    """(The uses a seen copy has of the ability of ``link``, whose modes are each taken
    once in a game, over all of them; those that take the first mode): by the line's own
    count where the family of ``link`` reads it, for the figures of its modes do."""
    # that number reads boosts and bodies, which import this module
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns

    counted = getattr(own_counts.where_read(card, link, board), "own_use", None)
    if counted is None and board.own_counts:
        board = replace(board, own_counts=False)
    # an ability's choice is named by its unit (``choices.Option.choice``)
    face, _bar, index = cast("Any", link).option.choice.rpartition("|")
    first, every = (
        sum(n for _t, n in unit_use_turns(card, face, int(index), board, again=again))
        for again in (False, True)
    )
    if counted is not None and counted.holds:
        # the count is of every use, and a mode's own of one a cast
        first = min(first, math.fsum(counted.uses) * counted.taken)
    return max(first, every), first


def how_taken(link: object, card: dict, board: Board) -> str:
    """The words for a reader of ``link``'s option where one use may take more than one
    of its choice ("taken together"), ``""`` for a choice of one."""
    option = several(link)
    if option is None:
        return ""
    if option.budget:
        return f"taken together: at most {option.times} times in one use"
    if option.once:
        every, _first = uses_in_all(link, card, board)
        return f"one after another, each once: {every:.1f} uses seen"
    plain = f"taken together: {option.chosen} in one use" if option.chosen > 1 else ""
    if not option.more:
        return plain
    share = raised_share(link, card, board)
    held = (
        f"on {share:.2f} of the uses" if share else "never, its condition is uncounted"
    )
    more = f"taken together: {option.more} in one use {held}"
    return f"{plain}; {more}" if plain else more


def _purchase(worth: Mapping[Option, float]) -> Picked:
    """The best purchase of a budget: how often each mode is taken, as the share of its
    figure at all the budget buys of it (``Option.times``)."""
    wanted = [one for one, value in worth.items() if value > 0]
    budget = max((one.budget for one in wanted), default=0)
    best: tuple[float, Picked] = (0.0, ())
    for many in product(*(range(one.times + 1) for one in wanted)):
        spent = sum(n * one.price for one, n in zip(wanted, many, strict=True))
        if spent > budget:
            continue
        got = tuple(
            (one, n / one.times) for one, n in zip(wanted, many, strict=True) if n
        )
        value = sum(worth[one] * share for one, share in got)
        if value > best[0]:
            best = (value, got)
    return best[1]


def taken(
    worth: Mapping[Option, float], link: object, card: dict, board: Board
) -> tuple[tuple[float, Picked], ...]:
    """What the uses of one choice take, by what each of its modes is worth alone: (the
    share of the uses, the modes taken with how much of its figure each adds), the best
    modes first (the module docstring). The best alone where none is worth anything."""
    ranked = sorted(worth, key=lambda one: -worth[one])
    good = [one for one in ranked if worth[one] > 0] or ranked[:1]
    first = ranked[0]
    if first.budget:
        return ((1.0, _purchase(worth) or ((first, 1.0),)),)
    if first.once:
        # that number reads boosts and bodies, which import this module
        from mtg_utils._analysis.links import own_counts

        if own_counts.modes_are_counted(link, card, board):
            return ((1.0, tuple((one, 1.0) for one in good)),)
        every, once = uses_in_all(link, card, board) if len(good) > 1 else (1.0, 1.0)
        left = [every / once - at if once else 0.0 for at in range(len(good))]
        return (
            (
                1.0,
                tuple(
                    (one, 1.0 if not at else min(1.0, max(0.0, left[at])))
                    for at, one in enumerate(good)
                ),
            ),
        )
    return tuple(
        (share, tuple((one, 1.0) for one in good[:count]))
        for count, share in may_take(link, card, board)
    )


def together[T, L](
    each: Sequence[tuple[T, L]],
    card: dict,
    board: Board,
    *,
    worth: Callable[[T], float],
    plus: Callable[[T, T], T],
    times: Callable[[T, float], T],
) -> list[tuple[T, L]]:
    """``each`` (what one use of one unit or mode is worth, with a link of it) with the
    modes of one choice that one use may take together read as one: their figures added,
    each at its share (:func:`taken`), under the best one's link. Anything else as it
    is."""
    out: list[tuple[T, L]] = []
    choices: dict[str, dict[Option, tuple[T, L]]] = {}
    for got, link in each:
        option = several(link)
        if option is None:
            out.append((got, link))
            continue
        modes = choices.setdefault(option.choice, {})
        had = modes.get(option)
        modes[option] = (got, link) if had is None else (plus(had[0], got), had[1])
    for modes in choices.values():
        by_worth = {one: worth(got) for one, (got, _link) in modes.items()}
        best = max(by_worth, key=lambda one: by_worth[one])
        if len(modes) == 1:
            out.append(modes[best])
            continue
        parts = [
            times(modes[one][0], share * much)
            for share, picked in taken(by_worth, modes[best][1], card, board)
            for one, much in picked
        ]
        total = parts[0]
        for part in parts[1:]:
            total = plus(total, part)
        out.append((total, modes[best][1]))
    return out


def of_each_unit[T, L](
    modes: Sequence[tuple[T, L]],
    card: dict,
    board: Board,
    *,
    worth: Callable[[T], float],
    plus: Callable[[T, T], T],
    times: Callable[[T, float], T],
) -> list[tuple[T, L]]:
    """``modes`` (what one use of each mode of each unit is worth) as the abilities' sum
    takes them: the best mode of each unit, those of one choice that one use may take
    read as one first (:func:`together`)."""
    best: dict[str, tuple[T, L]] = {}
    for got, link in together(modes, card, board, worth=worth, plus=plus, times=times):
        one = cast("Any", link)
        unit = one.unit or one.ability
        if unit not in best or worth(got) > worth(best[unit][0]):
            best[unit] = (got, link)
    return list(best.values())


__all__ = [
    "always_taken",
    "how_taken",
    "may_take",
    "of_each_unit",
    "raised_share",
    "several",
    "taken",
    "together",
    "uses_in_all",
]
