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
from typing import TYPE_CHECKING

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.deaths import (
    ROUTES,
    DeathLink,
    card_leave_links,
    death_links,
)
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    filter_can_name_creature,
    filter_controller,
    iter_cost_leaves,
    iter_static_defs,
    list_field,
    memo_on,
    static_affected,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:  # pragma: no cover
    from mtg_utils._card_ir.crosswalk import AbilityUnit, ConceptTree

#: Whose permanent an event is about, as a wait asks: an opponent's, yours,
#: or any player's (a trigger on any creature dying: one link is counted
#: once, whichever side its creature is on).
Side = str  # "theirs" | "yours" | "any"


@dataclass(frozen=True)
class Board:
    """What a game looks like to the card's controller. Every boards' own
    number is set where the board is defined; the shares below carry
    limited's measured values (or a stated one) as defaults, which the other
    boards take where they have no measure of their own."""

    name: str
    #: Index N: the share of games that last at least N of your own turns.
    reaches: tuple[float, ...]
    opponents: int
    #: Creatures one opponent has on the battlefield at the end of your turn,
    #: averaged over your turns (empty boards counted).
    creatures: float
    #: Creatures you have on the battlefield at the end of your own turn,
    #: averaged over your turns. Both counts are measured at the end of the
    #: player's own turn, the moment that player acts, and are read as they
    #: stand: a sacrifice outlet or your own wrath finds more creatures on
    #: your side than on any one opponent's (Dan's decision, 2026-11-29:
    #: "Keep 2.7 yours, 1.6 theirs"; E16 and E17 note the two counts answer
    #: different questions).
    your_creatures: float
    #: Creatures one player puts onto the battlefield in a turn.
    arrivals: float
    #: Index N: the share of creatures on the battlefield with toughness N or
    #: less; past the last index, every creature.
    toughness_at_most: tuple[float, ...]
    #: How many cards of a deck a game sees (the opening hand and every card
    #: drawn): what turns a deck's cards into what a game of it holds.
    cards_seen: float
    #: The lines a template row counts a card at on this board (Dan's
    #: decisions, 2026-11-28): the removal row where the card is expected to
    #: take this many opposing creatures over a game, the board-wipe row where
    #: one use of a sweep takes this many.
    removal_line: float
    wipe_line: float
    #: The removal row's floor in events: the expected removals a game a deck
    #: is held to (``budgets._removal_floor_row``; Dan's decisions,
    #: 2026-11-28). ``None``: the row keeps its card band.
    removal_floor: float | None
    #: The share of creatures on the battlefield a narrowing names. Measured
    #: on the opposing battlefields of six limited sets, pooled and weighted by
    #: the turns each creature spent there (``~/mtg/tuner-work/cause-graph/
    #: impact/narrowing_shares.py``, its output beside it in
    #: ``narrowing-shares.txt``): a token (0.178 of the creature-turns the
    #: replay data names), one colour (the mean over the five, 0.222), a
    #: flyer (0.151), an artifact creature (0.101), a legendary one (0.095);
    #: and by index N, the creatures (tokens left out) with printed mana value
    #: or power N or less.
    token: float = 0.18
    one_colour: float = 0.22
    flying: float = 0.15
    artifact: float = 0.1
    legendary: float = 0.095
    mana_value_at_most: tuple[float, ...] = (
        0.002,
        0.128,
        0.517,
        0.764,
        0.892,
        0.955,
        0.989,
        1.0,
    )
    power_at_most: tuple[float, ...] = (
        0.033,
        0.286,
        0.666,
        0.875,
        0.948,
        0.98,
        0.992,
        1.0,
    )
    #: Stated, not measured (the replay data has neither): the share of
    #: creatures that are of one creature type or have a keyword other than
    #: flying, that are in one combat or tapped state at the moment it
    #: matters, and that meet a narrowing the number has no share for.
    one_subtype: float = 0.05
    in_a_state: float = 0.3
    other_narrowing: float = 0.5
    #: The share of creatures a kill of no fixed size is big enough for: X
    #: damage, damage equal to a creature's power, a fight. Measured per cast
    #: over six sets (``impact/constants.py``, ``constants.txt``): the
    #: removals measured against the number with this share at 1, weighted by
    #: casts, 0.97 for sixteen such spells. The two fight spells measured
    #: 1.03, too few to stand on their own, so a fight takes the same share.
    unsized: float = 0.97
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
        kills (CR 704.5g, 704.5f): none for no damage, every creature past
        the measured table."""
        if amount is None:
            return self.unsized
        if amount <= 0:
            return 0.0
        table = self.toughness_at_most
        return table[amount] if amount < len(table) else 1.0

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
            # "of the chosen type" names one creature type as surely as a
            # printed one does
            "IsChosenCreatureType": self.one_subtype,
            "Tapped": self.in_a_state,
            "Untapped": 1 - self.in_a_state,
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
        if kind == "NotSupertype" and rest == "Basic":
            return 1.0  # no creature card is printed basic
        if kind == "Non":
            # "nonartifact" leaves out artifact creatures; a creature is no
            # land, enchantment or planeswalker to begin with; "non-Demon"
            # leaves out one creature type.
            if rest == "Artifact":
                return 1 - self.artifact
            return 1.0 if rest in _CARD_TYPES else 1 - self.one_subtype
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
        """The creatures on ``side``: yours (:attr:`your_creatures`), each
        opponent's for theirs (:attr:`creatures`), both for any."""
        theirs = self.opponents * self.creatures
        return {"yours": self.your_creatures, "theirs": theirs}.get(
            side, self.your_creatures + theirs
        )

    def players(self, side: Side) -> int:
        """The players whose creatures ``side`` names."""
        return {"yours": 1, "theirs": self.opponents}.get(side, self.opponents + 1)


#: The card types a "non-" narrowing can name (CR 205.2a), every other word a
#: subtype.
_CARD_TYPES: frozenset[str] = frozenset(
    {
        "Artifact",
        "Battle",
        "Creature",
        "Enchantment",
        "Instant",
        "Kindred",
        "Land",
        "Planeswalker",
        "Sorcery",
    }
)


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
#: long games last (9.2 of your own turns on average), each side's
#: creatures at the end of the player's turns over all turns (empty boards
#: counted), creatures cast per turn, and the printed toughness of the
#: creatures on the opposing battlefield weighted by the turns each spent
#: there (tokens, a fifth of creature-turns, left out; counters and Auras
#: unread). The narrowing shares are the defaults, measured on the same
#: battlefields.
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
    # Measured: 0.42 of a 40-card deck.
    cards_seen=16.8,
    # Fitted to the measured counts (Dan's decision): every card players
    # evidently use as removal (111 of 116 measured above the per-cast noise)
    # has a number of 0.21 or more, and the sweeps measured to take about two
    # creatures have 0.78 or more where the narrow ones have 0.42.
    removal_line=0.2,
    wipe_line=0.75,
    # Measured (E18): a deck expecting under one removal a game loses win
    # rate in every set, and the gain is in by two.
    removal_floor=2.0,
)

#: Brawl, two players. Measured from 216 two-player games of phase's engine
#: between nine Competitive Brawl ladder lists under its Historic Brawl rules
#: (E17): game length, each side's creatures at the end of each of your
#: turns, the creatures a player puts onto the battlefield in a turn, the
#: share that are tokens and the creatures' current toughness (to 20,
#: ``impact/toughness_tail.py``). The pilot is weak and favours creature
#: lists, and eleven of the twenty lists could not be played. The cards a
#: game sees are scaled from limited's draws, and the lines and the floor are
#: limited's, the other two-player board.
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
    toughness_at_most=(
        *(0.0, 0.37, 0.65, 0.79, 0.85, 0.92, 0.95, 0.96, 0.97, 0.97),
        *(0.98, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99),
        0.99,
    ),
    token=0.26,
    cards_seen=16.8,
    removal_line=LIMITED.removal_line,
    wipe_line=LIMITED.wipe_line,
    removal_floor=LIMITED.removal_floor,
)

#: Commander, four players. Measured from four-player games of phase's engine
#: between printed precons: game length from 1,339 of them (10.5 of your own
#: turns on average), and from 199 with every board logged at each turn's
#: end, the creatures you and one opponent have at the end of your turn, the
#: creatures a player puts onto the battlefield in a turn (cast or made), the
#: share that are tokens, and the creatures' current toughness (counters and
#: continuous effects counted, to 20: ``impact/toughness_tail.py``; shares to
#: two places, as first stated), weighted
#: by the turns each spent on a battlefield. The engine's pilot is weak and
#: the decks are precons. The other narrowing shares are limited's.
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
    toughness_at_most=(
        *(0.0, 0.23, 0.41, 0.62, 0.8, 0.9, 0.94, 0.96, 0.97, 0.98),
        *(0.98, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 1.0, 1.0, 1.0),
        1.0,
    ),
    token=0.29,
    # Scaled, not measured: seven cards and one a turn over 10.5 turns, plus
    # the extra draws limited's games show.
    cards_seen=18.8,
    # Dan's lines (2026-11-28): a removal card is more likely than not to take
    # a creature ("expected to remove at least one opposing permanent", read
    # as a line a single-use spell can meet); a sweep takes two of the
    # opponents' creatures or more (a wipe, a one-sided wipe and "each
    # opponent sacrifices a creature" do; flyers only or one creature type
    # does not).
    removal_line=0.5,
    wipe_line=2.0,
    # Scaled, not measured (Dan's decision): two for each of three
    # opponents is six; the printed precons hold a median of about five.
    removal_floor=5.0,
)

#: The measured boards by name (``Format.board``).
BOARDS: dict[str, Board] = {board.name: board for board in (LIMITED, BRAWL, COMMANDER)}


def board_under(card: dict, board: Board) -> Board | None:
    """``board`` as the card's own statics leave opposing creatures, or
    ``None`` when none changes them: a base toughness set to a number
    ("Creatures your opponents control have base toughness 1" — Maha, Its
    Feathers Night) makes every creature that small, and a fixed -N toughness
    (Elesh Norn, Grand Cenobite's -2/-2) kills the creatures it is big enough
    for and leaves the rest that much smaller: the creatures there and the
    ones arriving each turn are thinned alike, since an arrival it is big
    enough for dies as it enters (CR 704.5f) and is the static's kill, not
    another card's. A static on your own creatures only, or one counted off
    the board, changes nothing here. The board returned is the opponents':
    read only its ``"theirs"`` side."""
    table = board.toughness_at_most
    creatures = board.creatures
    arrivals = board.arrivals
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
                        arrivals *= left
                        table = tuple(
                            (table[min(n + lost, len(table) - 1)] - table[lost]) / left
                            for n in range(len(table))
                        )
                        changed = True
    if not changed:
        return None
    return replace(
        board, creatures=creatures, arrivals=arrivals, toughness_at_most=table
    )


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
    says with no mode share at all (1.08 of it; ``impact/constants.txt``)."""
    declined = not link.certain and ROUTES[link.route][1]
    return board.conditional if link.conditional or declined else 1.0


def _sides(link: DeathLink, side: Side) -> tuple[str, ...]:
    """The one-player sides ``side`` names that ``link`` can take a creature
    from: ``"any"`` is yours and theirs."""
    wanted = ("theirs", "yours") if side == "any" else (side,)
    return tuple(one for one in wanted if link.whose in ("either", one))


def _edict(link: DeathLink) -> bool:
    """Whether a link is a sacrifice another player is made to make."""
    return link.route == "sacrifice" and link.role == "effect"


def _each_side(link: DeathLink) -> bool:
    """Whether one use takes from each side on its own: a link that reaches
    all, or a sacrifice every player it names makes. Any other link takes
    one creature from wherever its target is."""
    return link.reach == "all" or (_edict(link) and link.each_player)


def per_use(link: DeathLink, board: Board, side: Side) -> float:
    """How many creatures on ``side`` one use of ``link`` is expected to make
    leave the battlefield. A link that reaches all takes every creature its
    route is big enough for; a sacrifice takes up to its number from each
    player it asks; any other link takes one creature when one it can take is
    there (creatures there counted as arriving independently). Only the
    creatures its filter names count (``Board.names``: "nonblack", "with
    flying", one creature type). On ``"any"`` side a link that takes one
    creature takes it once, from either side."""
    if link.whose == "self":
        return 0.0 if side == "theirs" else 1.0
    sides = _sides(link, side)
    if not sides:
        return 0.0
    if len(sides) > 1 and _each_side(link):
        return sum(per_use(link, board, one) for one in sides)
    if len(sides) > 1 and _edict(link):
        # one player sacrifices: whichever side it is
        return max(per_use(link, board, one) for one in sides)
    # the creatures there its filter names
    there = sum(board.creatures_on(one) for one in sides) * board.names(link.narrowed)
    takes = _big_enough(link, board)
    if link.reach == "all":
        count = there * takes
    elif _edict(link):
        players = board.players(sides[0])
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


@dataclass(frozen=True)
class Activation:
    """What a link's activated ability asks past the mana the link says
    (CR 602.1: "[Cost]: [Effect.]"), where that changes how often it is
    used: an {X} in the cost, and a loyalty cost."""

    #: The X shards in its mana cost: each counted at ``costs.X_COST_VALUE``
    #: mana a use (CR 107.3k: X is chosen anew each activation), where the
    #: link's ``mana`` counts it 0. Stated, not measured (Dan's decision,
    #: 2026-11-29).
    x: int = 0
    #: The loyalty it puts on (+N) or takes off (-N, CR 606.4); -1 for a -X,
    #: a minus the walker can pay as it arrives. ``None``: no loyalty ability.
    loyalty: int | None = None
    #: The walker's printed loyalty (CR 306.5b), and the most its plus
    #: abilities put on in a turn (0: none).
    starting: int | None = None
    plus: int = 0


def _loyalty_uses(activation: Activation, mana_value: float, board: Board) -> float:
    """How many times a loyalty ability is used in a game. One loyalty ability
    of a permanent a turn (CR 606.3): a plus or zero ability is used each of
    your turns the walker is out; a minus ability once, as soon as the walker
    can pay it, its plus ability used each turn before (an ultimate costing
    more than the walker enters with waits those turns, and never comes with
    no plus ability). Stated, not measured: a minus ability used once a game,
    and the walker kept alive while it plusses (Dan's decision,
    2026-11-29)."""
    cost = activation.loyalty
    if cost is None or cost >= 0:
        return turns_out(mana_value, board)
    short = -cost - (activation.starting or 0)
    if short <= 0:
        return cast_by(mana_value, board)
    if activation.plus <= 0:
        return 0.0
    return cast_by(mana_value + math.ceil(short / activation.plus), board)


def times(
    delivery: str,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    mana: int | None = None,
    activation: Activation | None = None,
) -> float:
    """How many times an ability goes off in a game, for a card of
    ``mana_value`` cast on the first turn it can be. One that does not repeat
    goes off once, in the games that reach that turn. One that repeats goes
    off on each of your turns the card is out: once for a step trigger, a
    static or a free ability, less often for an ability that asks mana, an
    attack, or another event. An activated ability waits for the turn its own
    mana is there too, the later of the card's mana value and the ability's
    mana (the card cast on an earlier turn; stated, not measured: Dan's
    decision, 2026-11-29); a loyalty ability is counted by
    :func:`_loyalty_uses`."""
    if activation is not None and activation.loyalty is not None:
        return _loyalty_uses(activation, mana_value, board)
    asked = float(mana or 0)
    if activation is not None and activation.x:
        asked += activation.x * X_COST_VALUE
    start = max(mana_value, asked)
    if not repeatable:
        return cast_by(start, board)
    left = turns_out(start, board)
    kind = delivery.partition(":")[0]
    if delivery == "triggered:phase" or kind == "static":
        return left
    if delivery == "triggered:attacks":
        return left * board.attack_rate
    if kind == "triggered":
        return left * board.event_rate
    if asked:
        # mana grows a land a turn; the ability gets its share of it
        middle = max(1.0, start) + left / 2
        return left * min(1.0, middle * board.spare_mana / asked)
    return left


def uses(
    link: DeathLink,
    mana_value: float,
    board: Board,
    activation: Activation | None = None,
) -> float:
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
        activation=activation,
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


def link_impact(
    link: DeathLink,
    mana_value: float,
    board: Board,
    side: Side,
    activation: Activation | None = None,
) -> float:
    """Expected creatures on ``side`` that ``link`` makes leave the battlefield
    over a game. A link that reaches all takes what is there the first time
    and what arrived since each time after; no link takes more creatures than
    are ever there, and a card takes itself once. On ``"any"`` side a link
    that reaches all counts each side, and one that takes one creature counts
    it once (:func:`per_use`)."""
    count = uses(link, mana_value, board, activation)
    if count <= 0:
        return 0.0
    if link.whose == "self":
        # the card itself leaves once
        return min(per_use(link, board, side) * count, 1.0)
    sides = _sides(link, side)
    if not sides:
        return 0.0
    if len(sides) > 1 and _each_side(link):
        return sum(
            link_impact(link, mana_value, board, one, activation) for one in sides
        )
    left = turns_out(mana_value, board)
    arriving = sum(board.players(one) for one in sides) * board.arrivals * left
    ever = sum(board.creatures_on(one) for one in sides) + arriving
    once = per_use(link, board, side)
    if link.reach == "all":
        there = board.creatures_on(sides[0])
        share = once / there if there else 0.0
        later = arriving * max(0.0, count - 1) / count * share
        total = once * min(1.0, count) + later
    else:
        total = once * count
    return min(total, ever)


#: The count phase writes for a number the cost leaves open (an X: u32's
#: largest value).
_UNBOUNDED_COUNT = 2**32 - 1


def _removes_loyalty(leaf: object) -> bool:
    """Whether a cost leaf removes loyalty counters (CR 606.4's loyalty cost
    as phase writes a -X: ``RemoveCounter`` of the ``loyalty`` kind)."""
    kind = getattr(getattr(leaf, "counter_type", None), "data", None)
    return tag_of(leaf) == "RemoveCounter" and kind == "loyalty"


def _activation(tree: ConceptTree, unit: AbilityUnit) -> Activation | None:
    """What an activated ability's cost asks that its links' ``mana`` does
    not say (:class:`Activation`), or ``None`` when it asks nothing more."""
    loyalty: int | None = None
    x = 0
    for cnode in unit.costs:
        for leaf in iter_cost_leaves(cnode.node):
            if tag_of(leaf) == "Loyalty":
                amount = getattr(leaf, "amount", None)
                loyalty = amount if isinstance(amount, int) else -1
            elif _removes_loyalty(leaf):
                # phase writes a -X as removing X loyalty counters
                count = getattr(leaf, "count", None)
                fixed = isinstance(count, int) and 0 < count < _UNBOUNDED_COUNT
                loyalty = -count if fixed else -1
            elif tag_of(leaf) == "Mana":
                shards = getattr(getattr(leaf, "cost", None), "shards", None)
                if isinstance(shards, (list, tuple)):
                    x += sum(1 for shard in shards if shard == "X")
    if loyalty is None and not x:
        return None
    pluses = [
        getattr(leaf, "amount", 0)
        for other in tree.units
        if other.kind == "Activated"
        for cnode in other.costs
        for leaf in iter_cost_leaves(cnode.node)
        if tag_of(leaf) == "Loyalty" and isinstance(getattr(leaf, "amount", None), int)
    ]
    return Activation(
        x=x,
        loyalty=loyalty,
        starting=tree.card_loyalty,
        plus=max([0, *pluses]),
    )


def _tree_activations(tree: ConceptTree) -> dict[DeathLink, Activation]:
    """Each leave link of the tree's activated abilities whose cost asks more
    than its ``mana`` (:func:`_activation`), keyed by the link with its
    ``back`` cleared. A link carries no pointer to its ability, so each such
    ability is walked alone (``death_links`` over a tree holding that unit
    only); the key leaves out ``back``, which reads the card's other
    abilities (what returns an exiled card). Where two abilities give the
    same link, the dearer loyalty cost stands."""
    out: dict[DeathLink, Activation] = {}
    for unit in tree.units:
        if unit.origin != "ability" or unit.kind != "Activated":
            continue
        activation = _activation(tree, unit)
        if activation is None:
            continue
        alone = replace(tree, units=(unit,))
        for link in death_links(alone, leaves=True):
            if link.delivery != "activated":
                continue
            key = replace(link, back="")
            held = out.get(key)
            if held is None or (activation.loyalty or 0) < (held.loyalty or 0):
                out[key] = activation
    return out


def activations(card: dict) -> dict[DeathLink, Activation]:
    """:func:`_tree_activations` over every face of ``card``, walked once a
    tree."""
    out: dict[DeathLink, Activation] = {}
    for tree in trees_for(dict(card)):
        out.update(memo_on(tree, "_xw_impact_activations", _tree_activations))
    return out


def cast_value(card: dict, link: DeathLink) -> float:
    """The mana value a link is paid for at: the card's, or for an overloaded
    spell's every-target form its overload cost (CR 702.96a: "You may choose
    to pay [cost] rather than pay this spell's mana cost"; an alternative
    cost, CR 118.9)."""
    printed = float(card.get("cmc") or 0)
    if link.verb != "Overload":
        return printed
    for tree in trees_for(dict(card)):
        for alt in tree.card_alt_costs:
            if alt.kind == "overload":
                value = mana_value_of_cost(alt.cost)
                if value is not None:
                    return float(value)
    return printed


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


def card_link_impact(card: dict, link: DeathLink, board: Board, side: Side) -> float:
    """:func:`link_impact` of one of ``card``'s links, at the mana value it is
    paid for (:func:`cast_value`) and with what its ability's cost asks
    (:func:`activations`)."""
    activation = (
        activations(card).get(replace(link, back=""))
        if link.delivery == "activated"
        else None
    )
    return link_impact(link, cast_value(card, link), board, side, activation)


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
    not added), each by :func:`card_link_impact`.
    ``accepts=lambda link: feeds(link, wait)`` counts for one trigger: a
    sacrifice trigger counts no destroy."""
    best: tuple[float, DeathLink | None] = (0.0, None)
    for link in counted_links(card, dies=dies, blinks=blinks, accepts=accepts):
        got = card_link_impact(card, link, board, side)
        if got > best[0]:
            best = (got, link)
    return best
