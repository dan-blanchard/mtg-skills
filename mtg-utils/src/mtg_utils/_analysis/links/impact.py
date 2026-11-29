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
from mtg_utils._card_ir.crosswalk.reads import (
    filter_can_name_creature,
    filter_controller,
    iter_static_defs,
    list_field,
    static_affected,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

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
    #: How many cards of a deck a game sees (the opening hand and every card
    #: drawn): what turns a deck's cards into what a game of it holds.
    #: Measured in limited (0.42 of a 40-card deck).
    cards_seen: float = 16.8
    #: The lines a template row counts a card at on this board (Dan's
    #: decisions, 2026-11-28): the removal row where the card is expected to
    #: take this many opposing creatures over a game, the board-wipe row where
    #: one use of a sweep takes this many.
    removal_line: float = 0.5
    wipe_line: float = 2.0
    #: The share of creatures on the battlefield a narrowing names, measured
    #: on the same six sets: a token, one colour, a flyer, an artifact
    #: creature, a legendary one; and by index N, those with mana value or
    #: power N or less.
    token: float = 0.2
    one_colour: float = 0.22
    flying: float = 0.15
    artifact: float = 0.1
    legendary: float = 0.1
    mana_value_at_most: tuple[float, ...] = (
        0.0,
        0.13,
        0.52,
        0.76,
        0.89,
        0.96,
        0.99,
        1.0,
    )
    power_at_most: tuple[float, ...] = (0.03, 0.29, 0.67, 0.87, 0.95, 0.98, 0.99, 1.0)
    #: Stated, not measured: the share of creatures that are of one creature
    #: type, that are in one combat or tapped state at the moment it matters,
    #: and that meet a narrowing the number has no share for.
    one_subtype: float = 0.05
    in_a_state: float = 0.3
    other_narrowing: float = 0.5
    #: The share of creatures a kill of no fixed size is big enough for: X
    #: damage, damage equal to a creature's power, a fight. Measured per cast
    #: over six sets: 0.97 for sixteen such spells, 1.03 for two fight spells.
    unsized: float = 0.95
    #: Stated, not measured: how often a condition the ability states holds,
    #: and how often another player lets an optional loss happen. The four
    #: measured cards split: three real conditions near 0, one filter near 1.
    conditional: float = 0.5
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
            return self.unsized
        table = self.toughness_at_most
        return table[min(amount, len(table) - 1)]

    def names(self, narrowed: tuple[str, ...]) -> float:
        """The share of creatures on the battlefield a link's narrowing names
        (``DeathLink.narrowed``): each token's share, multiplied."""
        share = 1.0
        for token in narrowed:
            share *= self._names_one(token)
        return share

    def _names_one(self, token: str) -> float:
        kind, _, rest = token.partition(":")
        fixed = {
            "Token": self.token,
            "NonToken": 1 - self.token,
            "HasColor": self.one_colour,
            "NotColor": 1 - self.one_colour,
            "Subtype": self.one_subtype,
            "Tapped": self.in_a_state,
            "Attacking": self.in_a_state,
            "Blocking": self.in_a_state,
        }
        if kind in fixed:
            return fixed[kind]
        if kind in ("WithKeyword", "WithoutKeyword"):
            has = self.flying if rest == "Flying" else self.one_subtype
            return has if kind == "WithKeyword" else 1 - has
        if kind in ("HasSupertype", "NotSupertype") and rest == "Legendary":
            return self.legendary if kind == "HasSupertype" else 1 - self.legendary
        if kind == "Non":
            # "nonartifact" leaves out artifact creatures; a creature is no
            # land, enchantment or planeswalker to begin with.
            return 1 - self.artifact if rest == "Artifact" else 1.0
        table = {
            "Cmc": self.mana_value_at_most,
            "Power": self.power_at_most,
            "Toughness": self.toughness_at_most,
        }.get(kind)
        comparator, _, number = rest.partition(":")
        if table is not None and number.lstrip("-").isdigit():
            return _compared(table, comparator, int(number))
        return self.other_narrowing

    def creatures_on(self, side: Side) -> float:
        if side == "yours":
            return self.your_creatures
        return self.opponents * self.creatures


def _compared(table: tuple[float, ...], comparator: str, number: int) -> float:
    """The share of creatures whose number meets a comparison, from a table
    whose index N holds the share at N or less."""

    def at_most(n: int) -> float:
        return 0.0 if n < 0 else table[min(n, len(table) - 1)]

    return {
        "LE": at_most(number),
        "LT": at_most(number - 1),
        "GE": 1 - at_most(number - 1),
        "GT": 1 - at_most(number),
        "EQ": at_most(number) - at_most(number - 1),
    }.get(comparator, 0.5)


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
    # Fitted to the measured counts (Dan's decision): every card players
    # evidently use as removal (111 of 116 measured above the per-cast noise)
    # has a number of 0.21 or more, and the sweeps measured to take about two
    # creatures have 0.78 or more where the narrow ones have 0.42.
    removal_line=0.2,
    wipe_line=0.75,
)

#: Brawl, two players. Measured from 216 two-player games of phase's engine
#: between nine Competitive Brawl ladder lists under its Historic Brawl rules
#: (E17): game length, each side's creatures at each turn's end, the
#: creatures a player puts onto the battlefield in a turn, the share that
#: are tokens and the creatures' current toughness. The pilot is weak and
#: favours creature lists, and eleven of the twenty lists could not be
#: played. The cards a game sees are scaled from limited's draws, and the
#: lines are limited's, the other two-player board.
BRAWL = Board(
    name="brawl",
    reaches=(
        *(1.0, 1.0, 1.0, 1.0, 0.995, 0.97, 0.9, 0.751, 0.605, 0.495, 0.391),
        *(0.3, 0.216, 0.147, 0.13, 0.067, 0.053, 0.037, 0.028, 0.016, 0.014),
    ),
    opponents=1,
    creatures=1.36,
    your_creatures=1.92,
    arrivals=0.71,
    toughness_at_most=(0.0, 0.37, 0.65, 0.79, 0.85, 0.92, 0.95, 0.96, 0.97),
    token=0.26,
    cards_seen=16.8,
    removal_line=LIMITED.removal_line,
    wipe_line=LIMITED.wipe_line,
)

#: Commander, four players. Measured from four-player games of phase's engine
#: between printed precons: game length from 1,339 of them (10.5 of your own
#: turns on average), and from 199 with every board logged at each turn's
#: end, the creatures you and one opponent have, the creatures a player puts
#: onto the battlefield in a turn (cast or made), the share that are tokens,
#: and the creatures' current toughness (counters and continuous effects
#: counted), weighted by the turns each spent on a battlefield. The engine's
#: pilot is weak and the decks are precons. The other narrowing shares are
#: limited's.
COMMANDER = Board(
    name="commander",
    reaches=(
        *(1.0, 1.0, 1.0, 0.999, 0.999, 0.999, 0.978, 0.924, 0.835, 0.702, 0.588),
        *(0.459, 0.332, 0.229, 0.151, 0.102, 0.072, 0.052, 0.032, 0.022, 0.013),
    ),
    opponents=3,
    creatures=1.64,
    your_creatures=2.73,
    arrivals=1.1,
    toughness_at_most=(0.0, 0.23, 0.41, 0.62, 0.8, 0.9, 0.94, 0.96, 0.97),
    token=0.29,
    # Scaled, not measured: seven cards and one a turn over 10.5 turns, plus
    # the extra draws limited's games show.
    cards_seen=18.8,
)

#: The measured boards by name (``Format.board``).
BOARDS: dict[str, Board] = {board.name: board for board in (LIMITED, BRAWL, COMMANDER)}


def board_under(card: dict, board: Board) -> Board | None:
    """``board`` as the card's own statics leave opposing creatures, or
    ``None`` when none changes them: a base toughness set to a number
    ("Creatures your opponents control have base toughness 1" — Maha, Its
    Feathers Night) makes every creature that small, and a fixed -N toughness
    (Elesh Norn, Grand Cenobite's -2/-2) kills the creatures it is big enough
    for and leaves the rest that much smaller. A static on your own creatures
    only, or one counted off the board, changes nothing here."""
    table = board.toughness_at_most
    creatures = board.creatures
    changed = False
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            if unit.origin != "static":
                continue
            for sdef in iter_static_defs(unit.node):
                affected = static_affected(sdef, unit)
                if filter_controller(affected, unit) == "You" or not (
                    filter_can_name_creature(affected, self_is_creature=False)
                ):
                    continue
                for mod in list_field(sdef, "modifications"):
                    value = getattr(mod, "value", None)
                    if not isinstance(value, int):
                        continue
                    if tag_of(mod) == "SetToughness":
                        table = tuple(float(n >= value) for n in range(len(table)))
                        changed = True
                    elif tag_of(mod) == "AddToughness" and value < 0:
                        lost = min(-value, len(table) - 1)
                        left = 1.0 - table[lost]
                        if left <= 0:
                            continue
                        creatures *= left
                        table = tuple(
                            (table[min(n + lost, len(table) - 1)] - table[lost]) / left
                            for n in range(len(table))
                        )
                        changed = True
    if not changed:
        return None
    return replace(board, creatures=creatures, toughness_at_most=table)


def _big_enough(link: DeathLink, board: Board) -> float:
    """The share of creatures a link's route is big enough to take: all of
    them for a destroy, a sacrifice or a move; those small enough for damage
    or a toughness reduction; a fight is a kill the size of a creature's
    power."""
    if link.route == "fight":
        return board.unsized
    if link.route in ("damage", "shrink"):
        return board.killable(link.amount)
    return 1.0


def _chance(link: DeathLink, board: Board) -> float:
    """How often a use happens at all: a stated share for a condition the
    ability states and for a loss another player may decline (a certain route
    on an uncertain link). A modal spell takes no share: measured per cast
    over six sets, sixteen modal removal spells removed as often as the number
    says with no mode share at all (1.08 of it)."""
    declined = not link.certain and ROUTES[link.route][1]
    return board.conditional if link.conditional or declined else 1.0


def per_use(link: DeathLink, board: Board, side: Side) -> float:
    """How many creatures on ``side`` one use of ``link`` is expected to make
    leave the battlefield. A link that reaches all takes every creature its
    route is big enough for; a sacrifice takes up to its number from each
    player it asks; any other link takes one creature when one it can take is
    there (creatures there counted as arriving independently). Only the
    creatures its filter names count (``Board.names``: "nonblack", "with
    flying", one creature type)."""
    if link.whose == "self":
        return 1.0 if side == "yours" else 0.0
    if link.whose not in ("either", side):
        return 0.0
    # the creatures on that side its filter names
    there = board.creatures_on(side) * board.names(link.narrowed)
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
        later = (
            arriving * max(0.0, times - 1) / times * (once / there if there else 0.0)
        )
        total = once * min(1.0, times) + later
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
    with ``accepts``, only links it admits."""
    return [
        link
        for link in card_leave_links(card)
        if link.creature
        and (blinks or link.back != "blink")
        and not link.tokens_only
        and not (dies and link.to != "graveyard")
        and (accepts is None or accepts(link))
    ]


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
