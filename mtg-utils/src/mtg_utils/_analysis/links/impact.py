"""The impact number: how many events a card is expected to cause over a game.

A link says what a card's text can make happen. This turns a link's facts into
a count: how many times it goes off in a game (:func:`uses`), times how many
permanents one use takes (:func:`per_use`). No card is named and no order is
stated; a board wipe outranks a single kill, and a repeatable kill outranks a
one-shot, because the arithmetic says so (Dan's decision, 2026-11-28: "it's
all about number of things dying due to the same card").

The inputs are a :class:`Board`: what a game looks like, each number measured
once and said where, or marked as stated. The number is for comparing cards
that could fill one slot; every card is assumed drawn and cast when it can be.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace

from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.deaths import ROUTES, DeathLink, card_leave_links

#: Whose permanent an event is about, as a wait asks: an opponent's or yours.
Side = str  # "theirs" | "yours"


@dataclass(frozen=True)
class Board:
    """What a game looks like to the card's controller."""

    name: str
    #: Index N: the share of games that last at least N of your own turns.
    reaches: tuple[float, ...]
    opponents: int
    #: Creatures one opponent has on the battlefield, averaged over your turns.
    creatures: float
    #: Creatures you have on the battlefield, averaged over your turns.
    your_creatures: float
    #: Creatures one player puts onto the battlefield in a turn.
    arrivals: float
    #: Index N: the share of creatures on the battlefield with toughness N or
    #: less.
    toughness_at_most: tuple[float, ...]
    #: Stated, not measured: the share of creatures a kill of unknown size
    #: (X, or a number counted off the board) is big enough for.
    unknown_number: float = 0.75
    #: Stated: how often a fight kills the other creature.
    fight: float = 0.6
    #: Stated: how often a condition the ability states holds, and how often
    #: another player lets an optional loss happen.
    conditional: float = 0.5
    #: How often a modal spell's removal mode is the one chosen. Measured on
    #: Foundations' four modal removal spells (their removals per cast against
    #: the number with no modes: 0.55 to 1.1, mean 0.78).
    modal: float = 0.75
    #: Stated: the share of your mana an ability may take each turn.
    spare_mana: float = 0.5
    #: Stated: how often per turn a trigger on something other than a step or
    #: an attack goes off.
    event_rate: float = 0.5
    #: Stated: the share of your turns a creature attacks.
    attack_rate: float = 0.7

    @property
    def turns(self) -> float:
        """Your own turns in a game, on average."""
        return sum(self.reaches[1:])

    def killable(self, amount: int | None) -> float:
        """The share of creatures a damage or toughness route of ``amount``
        kills (CR 704.5g, 704.5f)."""
        if amount is None:
            return self.unknown_number
        table = self.toughness_at_most
        return table[min(amount, len(table) - 1)]

    def creatures_on(self, side: Side) -> float:
        if side == "yours":
            return self.your_creatures
        return self.opponents * self.creatures


#: Limited, two players. Measured from 17Lands' public replay data for six
#: Premier Draft sets (FDN, BLB, DFT, DSK, FIN, TDM; 4,914,092 games): how
#: long games last (9.2 of your own turns on average), each side's creatures
#: at the end of the player's turns over all turns (empty boards counted),
#: creatures cast per turn, and the printed toughness of the creatures on the
#: opposing battlefield weighted by the turns each spent there (tokens, a
#: fifth of creature-turns, left out; counters and Auras unread).
LIMITED = Board(
    name="limited",
    reaches=(
        *(1.0, 1.0, 1.0, 1.0, 0.996, 0.983, 0.944, 0.853, 0.71, 0.546, 0.392),
        *(0.267, 0.175, 0.111, 0.07, 0.044, 0.027, 0.017, 0.011, 0.007, 0.004),
    ),
    opponents=1,
    creatures=1.56,
    your_creatures=2.04,
    arrivals=0.55,
    toughness_at_most=(0.0, 0.27, 0.54, 0.8, 0.94, 0.98, 0.99, 1.0),
)

#: Commander, four players. Game length is measured from 1,339 four-player
#: games of phase's engine between printed precons (10.5 of your own turns on
#: average). The rest is limited's, scaled: each opponent's creatures and
#: arrivals are taken as limited's later turns, and the toughness table as
#: limited's, until measured Commander boards replace them.
COMMANDER = Board(
    name="commander",
    reaches=(
        *(1.0, 1.0, 1.0, 0.999, 0.999, 0.999, 0.978, 0.924, 0.835, 0.702, 0.588),
        *(0.459, 0.332, 0.229, 0.151, 0.102, 0.072, 0.052, 0.032, 0.022, 0.013),
    ),
    opponents=3,
    creatures=2.5,
    your_creatures=2.5,
    arrivals=0.55,
    toughness_at_most=LIMITED.toughness_at_most,
)


#: The measured boards by name (``Format.board``).
BOARDS: dict[str, Board] = {board.name: board for board in (LIMITED, COMMANDER)}


def _big_enough(link: DeathLink, board: Board) -> float:
    """The share of creatures a link's route is big enough to take: all of
    them for a destroy, a sacrifice or a move; those small enough for damage
    or a toughness reduction; a stated share for a fight."""
    if link.route == "fight":
        return board.fight
    if link.route in ("damage", "shrink"):
        return board.killable(link.amount)
    return 1.0


def _chance(link: DeathLink, board: Board) -> float:
    """How often a use happens at all: a stated share for a condition the
    ability states and for a loss another player may decline (a certain route
    on an uncertain link), and the measured share of casts on which a modal
    spell's removal mode is the one chosen."""
    declined = not link.certain and ROUTES[link.route][1]
    chance = board.conditional if link.conditional or declined else 1.0
    return chance * (board.modal if link.modes > 1 else 1.0)


def per_use(link: DeathLink, board: Board, side: Side) -> float:
    """How many creatures on ``side`` one use of ``link`` is expected to make
    leave the battlefield. A link that reaches all takes every creature its
    route is big enough for; a sacrifice takes up to its number from each
    player it asks; any other link takes one creature when one it can take is
    there (creatures there counted as arriving independently)."""
    if link.whose == "self":
        return 1.0 if side == "yours" else 0.0
    if link.whose not in ("either", side):
        return 0.0
    there = board.creatures_on(side)
    takes = _big_enough(link, board)
    if link.reach == "all":
        count = there * takes
    elif link.route == "sacrifice" and link.role == "effect":
        players = board.opponents if side == "theirs" else 1
        asked = players if link.each_player else 1
        count = asked * min(float(link.amount or 1), there / players)
    else:
        count = 1.0 - math.exp(-there * takes)
    return count * _chance(link, board)


def cast_by(mana_value: float, board: Board) -> float:
    """The share of games that reach the turn a card of ``mana_value`` can
    first be cast."""
    turn = max(1, math.ceil(mana_value))
    return board.reaches[turn] if turn < len(board.reaches) else 0.0


def turns_out(mana_value: float, board: Board) -> float:
    """Your turns, on average, from the one a card of ``mana_value`` can first
    be cast: each later turn counted by the share of games that reach it."""
    return sum(board.reaches[max(1, math.ceil(mana_value)) :])


def times(
    delivery: str,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    mana: int | None = None,
) -> float:
    """How many times an ability goes off in a game, for a card of
    ``mana_value`` cast on the first turn it can be. One that does not repeat
    goes off once, in the games that reach that turn. One that repeats goes
    off on each of your turns the card is out: once for a step trigger, a
    static or a free ability, less often for an ability that asks mana, an
    attack, or another event."""
    left = turns_out(mana_value, board)
    if not repeatable:
        return cast_by(mana_value, board)
    kind = delivery.partition(":")[0]
    if delivery == "triggered:phase" or kind == "static":
        return left
    if delivery == "triggered:attacks":
        return left * board.attack_rate
    if kind == "triggered":
        return left * board.event_rate
    if mana:
        # mana grows a land a turn; the ability gets its share of it
        middle = max(1.0, mana_value) + left / 2
        return left * min(1.0, middle * board.spare_mana / mana)
    return left


def uses(link: DeathLink, mana_value: float, board: Board) -> float:
    """How many times ``link`` is expected to go off in a game
    (:func:`times`). A static on one creature (an Aura's -2/-2) takes that
    creature once."""
    one_static = link.delivery == "static" and link.reach != "all"
    return times(
        link.delivery,
        mana_value,
        board,
        repeatable=link.repeatable and not one_static,
        mana=link.mana,
    )


def bodies(card: dict, board: Board) -> float:
    """How many creature tokens of yours the card is expected to make over a
    game (``links.bodies``): each one more creature of yours that can die. A
    count that is X or counted off the board is taken as one."""
    mana_value = float(card.get("cmc") or 0)
    return max(
        (
            (body.count or 1)
            * times(
                body.delivery,
                mana_value,
                board,
                repeatable=body.repeatable,
                mana=body.mana,
            )
            for body in card_body_links(card)
        ),
        default=0.0,
    )


def link_impact(link: DeathLink, mana_value: float, board: Board, side: Side) -> float:
    """Expected creatures on ``side`` that ``link`` makes leave the battlefield
    over a game. A link that reaches all takes what is there the first time
    and what arrived since each time after; no link takes more creatures than
    are ever there, and a card takes itself once."""
    times = uses(link, mana_value, board)
    if times <= 0:
        return 0.0
    left = turns_out(mana_value, board)
    players = board.opponents if side == "theirs" else 1
    arriving = players * board.arrivals * left
    once = per_use(link, board, side)
    if link.reach == "all" and link.whose != "self":
        there = board.creatures_on(side)
        later = arriving * (times - 1) / times * (once / there if there else 0.0)
        total = once + later
    else:
        total = once * times
    if link.whose == "self":
        return min(total, 1.0)  # the card itself leaves once
    return min(total, board.creatures_on(side) + arriving)


def counted_links(
    card: dict,
    *,
    dies: bool = False,
    blinks: bool = False,
    accepts: Callable[[DeathLink], bool] | None = None,
) -> list[DeathLink]:
    """The card's links the number counts: those that name a creature and
    leave it off the battlefield (no blink unless ``blinks``: a blink is no
    removal and is a leave; no token of the card's own). With ``dies``, only
    links that put the creature into a graveyard (CR 700.4);
    with ``accepts``, only links it admits. A modal spell whose every mode is
    counted does one of them whichever mode is chosen (Fire Magic's three
    sizes of damage), so its links lose their mode share."""
    counted = [
        link
        for link in card_leave_links(card)
        if link.creature
        and (blinks or link.back != "blink")
        and not link.tokens_only
        and not (dies and link.to != "graveyard")
        and (accepts is None or accepts(link))
    ]
    in_modes = [link for link in counted if link.modes > 1]
    if in_modes and len(in_modes) >= in_modes[0].modes:
        counted = [replace(link, modes=0) for link in counted]
    return counted


def impact(
    card: dict,
    board: Board,
    side: Side,
    *,
    dies: bool = False,
    blinks: bool = False,
    accepts: Callable[[DeathLink], bool] | None = None,
) -> tuple[float, DeathLink | None]:
    """The card's impact on ``side``'s creatures and the link that gives it:
    the best of its counted links (:func:`counted_links`; two links of one
    card are most often two modes or two halves of one ability, so they are
    not added). ``accepts=lambda link: feeds(link, wait)`` counts for one
    trigger: a sacrifice trigger counts no destroy."""
    mana_value = float(card.get("cmc") or 0)
    best: tuple[float, DeathLink | None] = (0.0, None)
    for link in counted_links(card, dies=dies, blinks=blinks, accepts=accepts):
        got = link_impact(link, mana_value, board, side)
        if got > best[0]:
            best = (got, link)
    return best
