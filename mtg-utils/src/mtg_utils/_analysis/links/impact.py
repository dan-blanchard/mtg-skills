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

The conservative rule (Dan's decision, 2026-11-29): "an ability counts every
turn only where every cost and limit of it is read (mana, tap, a sacrifice or
counters it can count); anything else counts once." It is a whitelist: a link
counts every turn only where every test of ``deaths``' whitelist passes (its
cost leaves, its delivery and trigger, the card itself, its amount, its
reading, no condition: ``DeathLink.unpriced`` names each test that failed) and
the number has a reading for every token of its narrowing
(:meth:`Board.reads`). Anything else counts once, in the share of games that
reach its turn. A guard against counting what the number cannot price, not a
measurement.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Literal, Protocol

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.deaths import (
    ROUTES,
    DeathLink,
    card_leave_links,
)
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    filter_can_name_creature,
    filter_controller,
    iter_static_defs,
    list_field,
    static_affected,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:  # pragma: no cover
    pass

#: Whose permanent an event is about, as a wait asks: an opponent's, yours,
#: or any player's (a trigger on any creature dying: one link is counted
#: once, whichever side its creature is on).
Side = str  # "theirs" | "yours" | "any"


#: The spare-land share by own turn, measured on limited (``Board.spare_land``;
#: index 0 is no turn), from ``land_stay.py``, the one source of all three
#: spare-land curves.
_SPARE_LAND: tuple[float, ...] = (
    *(1.0, 0.999, 0.901, 0.712, 0.508, 0.345, 0.234, 0.171, 0.145, 0.139, 0.143),
    *(0.152, 0.162, 0.173, 0.181, 0.188, 0.197, 0.199, 0.205, 0.207, 0.208),
)

#: The second and third spare land by own turn (``Board.spare_land_two`` /
#: ``spare_land_three``; index 0 is no turn).
_SPARE_LAND_TWO: tuple[float, ...] = (
    *(0.0, 0.807, 0.521, 0.319, 0.186, 0.109, 0.067, 0.045, 0.035, 0.032, 0.032),
    *(0.034, 0.037, 0.04, 0.043, 0.047, 0.05, 0.051, 0.056, 0.058, 0.063),
)
_SPARE_LAND_THREE: tuple[float, ...] = (
    *(0.0, 0.289, 0.144, 0.076, 0.04, 0.023, 0.014, 0.01, 0.008, 0.007, 0.007),
    *(0.007, 0.008, 0.008, 0.008, 0.009, 0.01, 0.01, 0.011, 0.012, 0.011),
)

#: The share of your own turn N on which you play a land (``Board.land_drop``;
#: index 0 is no turn), measured on limited from ``~/mtg/tuner-work/
#: cause-graph/impact/land_drop.py``, output ``land-drop.txt``.
_LAND_DROP: tuple[float, ...] = (
    *(0.0, 1.0, 1.0, 0.958, 0.869, 0.756, 0.637, 0.538, 0.474, 0.435, 0.413),
    *(0.398, 0.389, 0.382, 0.375, 0.369, 0.366, 0.359, 0.356, 0.354, 0.346),
)


@dataclass(frozen=True)
class Board:
    """What a game looks like to the card's controller. Every boards' own
    number is set where the board is defined; the shares below carry
    limited's measured values (or a stated one) as defaults, which the other
    boards take where they have no measure of their own."""

    name: str
    #: Index N: the share of games that last at least N of your own turns
    #: (limited's from ``~/mtg/tuner-work/cause-graph/impact/board_counts.py``,
    #: ``board-counts.txt``, the phantom last turn dropped; Commander's from
    #: ``impact/reaches.py``, its output in ``reaches.txt``; Brawl's from E17's
    #: ``inputs-brawl-engine.json``).
    reaches: tuple[float, ...]
    #: Index K: the share of creatures (and of other permanents) still in
    #: play K of their controller's own turns after they were cast, among the
    #: games that reach that turn. Measured for limited: 18.2 million creatures
    #: and 4.3 million other permanents over six sets
    #: (``~/mtg/tuner-work/cause-graph/impact/survival.py``, pooled in
    #: ``survival.txt``; E19), the empty last turn of a game that ends on the
    #: opponent's turn with the user on the draw dropped (Dan's decision,
    #: 2026-11-30; the first version, which counted it as a turn on which
    #: everything had left, is ``survival_v1.py``, ``survival-v1.txt``).
    #: Brawl's and Commander's creature curves come from the engine games'
    #: flows at one steady leave rate
    #: (:func:`_at_a_steady_rate`, E20); their other-permanent curves are
    #: limited's, stated.
    survives_creature: tuple[float, ...]
    survives_other: tuple[float, ...]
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
    #: Index K, for the mana number's links only (Dan's decision, 2026-11-30:
    #: "Each kind's own measured curve"; the removal number keeps the two
    #: above): the share of mana rocks (noncreature, nonland permanents with a
    #: repeatable mana link on the face that is cast, no planeswalker), of
    #: mana creatures, and of lands still in play K of your turns after they
    #: arrived. Measured for limited, the empty last turn of a game that ends
    #: on the opponent's turn with the user on the draw dropped: rocks and mana
    #: creatures from their own pass over six sets
    #: (``~/mtg/tuner-work/cause-graph/impact/rock_stay.py``,
    #: ``rock-stay.txt``: 14 rocks and 27 mana creatures with any casts, 291,088
    #: and 761,695 casts — a small base of cards); lands from 2.76 million
    #: nonbasic lands played once with no ability that makes them leave
    #: (``impact/land_stay.py``, ``land-stay.txt``: a fetch land replaced by
    #: the land it fetches is no land lost). Brawl's and Commander's are
    #: limited's, stated.
    survives_rock: tuple[float, ...] = (
        *(1.0, 0.948, 0.913, 0.877, 0.834, 0.786),
        *(0.736, 0.69, 0.648, 0.614, 0.576),
    )
    survives_mana_creature: tuple[float, ...] = (
        *(1.0, 0.833, 0.749, 0.677, 0.609, 0.543),
        *(0.486, 0.439, 0.401, 0.372, 0.349),
    )
    survives_land: tuple[float, ...] = (
        *(1.0, 0.998, 0.997, 0.996, 0.995, 0.994),
        *(0.993, 0.993, 0.992, 0.991, 0.99),
    )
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
    #: flying, and that meet a narrowing the number has no share for.
    one_subtype: float = 0.05
    other_narrowing: float = 0.5
    #: Measured on limited, six sets pooled (E20:
    #: ``~/mtg/tuner-work/cause-graph/impact/combat_shares.py``, pooled by
    #: ``combat_pool.py`` into ``combat-shares.txt``; 29.1 million attackers,
    #: 64.5 million creature-turns, creatures matched by card id; each
    #: player's empty last turn dropped, ``replay_turns.py``: the user's on
    #: the draw, the opponent's on the play, so blocks went from 0.09 to 0.10
    #: and the other three held): the share of attackers
    #: that are blocked; the share of a player's creatures that block on an
    #: opponent's turn; and the two shares a card held until combat finds,
    #: the share of a player's creatures able to attack that do on a turn
    #: they attack, and the share of a player's creatures that block on a
    #: turn they are attacked. Brawl's and Commander's are limited's, stated:
    #: with three opponents a creature has more players to attack and more
    #: who can attack it.
    blocked: float = 0.25
    blocks: float = 0.1
    attacking_in_an_attack: float = 0.69
    blocking_in_an_attack: float = 0.21
    #: Stated, not measured: the share of creatures with a counter of a kind
    #: a filter names ("with a -1/-1 counter on it"; "without a fate
    #: counter" is the rest).
    with_counter: float = 0.2
    #: Stated, not measured (Dan's decision, 2026-11-29: "Count a share of
    #: them as creatures"): how often an edict whose victim picks among
    #: permanents that are no creature ("sacrifices a permanent" — Zoyowa
    #: Lava-Tongue; ``DeathLink.spares``) takes a creature.
    victim_creature: float = 0.25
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
    #: The share of its controller's turns a creature able to attack does
    #: (in play since their last turn). Measured on limited (E20, the same
    #: script: 0.42 pooled, 0.35 to 0.47 by set, falling as boards stall; the
    #: phantom last turn dropped, Dan's decision, 2026-11-30: 0.40 with it,
    #: which counted the creatures able to attack on that turn as staying
    #: home);
    #: Brawl's and Commander's are
    #: limited's, stated. It also stands for the share of a player's creatures
    #: that are tapped on the next player's turn, which the data does not
    #: carry: the ones that attacked.
    attack_rate: float = 0.42
    #: Stated, not measured: the supplies an activation cost spends
    #: (``DeathLink.spends``, :meth:`supply`): the cards put into your
    #: graveyard each of your turns (a spell resolved or a creature died), the
    #: cards you can spare from your hand each turn, and the lands (half a land
    #: drop a turn). Each is the owner's to set.
    graveyard_per_turn: float = 1.0
    spare_cards: float = 0.5
    spare_lands: float = 0.5
    #: Stated, not measured: the life you can spare over a game, half your
    #: starting life (CR 103.4: 20).
    spare_life: float = 10.0
    #: Index N: the share of your own turns N on which a spare land is in hand
    #: for an extra land play (CR 305.2) to put onto the battlefield (Dan's
    #: decision, 2026-11-30: "Measured spare-land share"). Measured on
    #: limited: a land played that turn and another still in hand at its end,
    #: over six sets, the empty last turn of a game that ends on the
    #: opponent's turn with the user on the draw dropped (``~/mtg/tuner-work/
    #: cause-graph/impact/land_stay.py``, ``land-stay.txt``: the one source of
    #: the three spare-land curves; ``mana_measured.py`` prints the same share
    #: to within 0.01 as a check); past the table, its last value. Brawl's and
    #: Commander's are limited's, stated.
    spare_land: tuple[float, ...] = _SPARE_LAND
    #: Index N: the second and third spare land in hand on your own turn N,
    #: for a card that allows two or three extra land plays (Azusa, Lost but
    #: Seeking; Summer Bloom): the share of own turns with a land played and
    #: two, three or more land cards still in hand at the end (Dan's decision,
    #: 2026-11-30, second review). Measured on limited
    #: (``~/mtg/tuner-work/cause-graph/impact/land_stay.py``, ``land-stay.txt``);
    #: Brawl's and Commander's are limited's, stated.
    spare_land_two: tuple[float, ...] = _SPARE_LAND_TWO
    spare_land_three: tuple[float, ...] = _SPARE_LAND_THREE
    #: Index N: the share of your own turns N on which you play a land: the
    #: rate a trigger on a land of yours entering goes off at
    #: (``deaths.watches_your_land_entering``; Dan's decision, 2026-11-30:
    #: "Yes, the measured land-drop rate"). Measured on limited: of the games
    #: with an own turn N (the empty last turn of a game that ends on the
    #: opponent's turn with the user on the draw dropped), the share with a
    #: land played that turn, six sets, 43.8 million own turns
    #: (``~/mtg/tuner-work/cause-graph/impact/land_drop.py``,
    #: ``land-drop.txt``); past the table, its last value. Only land drops:
    #: lands your other cards put onto the battlefield (a fetch, a ramp
    #: spell) are not added (a limit). Brawl's and Commander's are limited's,
    #: stated.
    land_drop: tuple[float, ...] = _LAND_DROP
    #: Index N: the artifacts, enchantments, either, and lands all of your
    #: opponents together control at the end of your own turn N (Dan's
    #: decision, 2026-11-30: "Measure what can be"; the second review: by turn,
    #: and the measured sum over the opponents still in the game, not one
    #: opponent's count times the seats). Commander's and Brawl's measured from
    #: the engine's dumps, limited's from the 17Lands ids typed through the card
    #: pool (a token id the pool lacks, 0.38 a turn, left out: a floor)
    #: (``~/mtg/tuner-work/cause-graph/impact/opponent_permanents.py``,
    #: ``opponent-permanents.txt``); to turn twelve, the last value after.
    their_artifacts: tuple[float, ...] = (
        *(0.0, 0.02, 0.1, 0.21, 0.31, 0.4, 0.47),
        *(0.53, 0.58, 0.62, 0.66, 0.69, 0.72),
    )
    their_enchantments: tuple[float, ...] = (
        *(0.0, 0.01, 0.04, 0.1, 0.18, 0.27, 0.36),
        *(0.44, 0.5, 0.55, 0.58, 0.61, 0.62),
    )
    their_artifacts_or_enchantments: tuple[float, ...] = (
        *(0.0, 0.03, 0.14, 0.31, 0.49, 0.67, 0.83),
        *(0.97, 1.08, 1.17, 1.25, 1.3, 1.34),
    )
    their_lands: tuple[float, ...] = (
        *(0.0, 0.5, 1.5, 2.48, 3.41, 4.25, 4.97),
        *(5.6, 6.14, 6.61, 7.05, 7.45, 7.84),
    )
    #: Whether a deck holds one copy of each card but basic lands (CR 903.5b
    #: for Commander; Brawl decks are singleton too): a cost that discards
    #: another card of the same name cannot be paid.
    singleton: bool = False

    @property
    def turns(self) -> float:
        """Your own turns in a game, on average."""
        return sum(self.reaches[1:])

    def land_drop_on(self, turn: int) -> float:
        """The share of your turn ``turn`` on which you play a land
        (:attr:`land_drop`; past the table, its last value)."""
        return self.land_drop[min(max(turn, 0), len(self.land_drop) - 1)]

    def spare_land_on(self, turn: int, nth: int = 1) -> float:
        """The share of your turn ``turn`` an ``nth`` spare land is in hand
        (:attr:`spare_land`, :attr:`spare_land_two`, :attr:`spare_land_three`;
        past a table, its last value; past the third, none is counted)."""
        table = {
            1: self.spare_land,
            2: self.spare_land_two,
            3: self.spare_land_three,
        }.get(nth)
        if table is None:
            return 0.0
        return table[min(max(turn, 0), len(table) - 1)]

    def their_permanents(self, types: frozenset[str], turn: int) -> float:
        """The permanents of ``types`` (a set of card types) your opponents
        together control at the end of your own turn ``turn``:
        :attr:`their_artifacts_or_enchantments` for artifacts and enchantments
        together, each other type's count added (creatures: each opponent's
        :attr:`creatures`, times the opponents)."""

        def on(table: tuple[float, ...]) -> float:
            return table[min(max(turn, 0), len(table) - 1)]

        rest = set(types)
        total = 0.0
        if {"Artifact", "Enchantment"} <= rest:
            total += on(self.their_artifacts_or_enchantments)
            rest -= {"Artifact", "Enchantment"}
        tables = {
            "Artifact": self.their_artifacts,
            "Enchantment": self.their_enchantments,
            "Land": self.their_lands,
        }
        for kind in rest:
            if kind == "Creature":
                total += self.opponents * self.creatures
            elif kind in tables:
                total += on(tables[kind])
        return total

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
        (``DeathLink.narrowed``): each token's share, multiplied; a token the
        number has no reading for takes :attr:`other_narrowing`."""
        share = 1.0
        for token in narrowed:
            one = self._names_one(token)
            share *= self.other_narrowing if one is None else one
        return share

    def reads(self, narrowed: tuple[str, ...]) -> bool:
        """Whether the number has a reading for every token of a narrowing
        (none falls to :attr:`other_narrowing`): the narrowing test of the
        conservative rule's whitelist."""
        return all(self._names_one(token) is not None for token in narrowed)

    def _names_one(self, token: str) -> float | None:
        """One narrowing token's share, or ``None`` where the number has no
        reading for it."""
        kind, _, rest = token.partition(":")
        if kind == "Either":
            # one of several narrowings (an ``Or`` of them): at most their sum
            parts = [self._names_one(part) for part in rest.split("|")]
            if any(part is None for part in parts):
                return None
            return min(1.0, sum(p for p in parts if p is not None))
        fixed = {
            "Token": self.token,
            "NonToken": 1 - self.token,
            "HasColor": self.one_colour,
            "NotColor": 1 - self.one_colour,
            "Subtype": self.one_subtype,
            # "of the chosen type" names one creature type as surely as a
            # printed one does
            "IsChosenCreatureType": self.one_subtype,
            "Tapped": self.attack_rate,
            "Untapped": 1 - self.attack_rate,
            # a card that names an attacking or a blocking creature is held
            # until there is an attack; with several opponents it can wait
            # for whichever attack suits it, so every opponent's creatures
            # count at these shares (stated for Commander)
            "Attacking": self.attacking_in_an_attack,
            "Blocking": self.blocking_in_an_attack,
            # the creatures in combat with the card: how often it fights is
            # read by ``per_use``, not as a share of the board
            "CombatRelation": 1.0,
        }
        if kind == "Subtype" and "|" in rest:
            # any of several creature types ("an Assassin, Mercenary, Pirate,
            # Rogue, or Warlock"): each type's share added
            return min(1.0, len(rest.split("|")) * self.one_subtype)
        if kind in fixed:
            return fixed[kind]
        if kind in ("WithKeyword", "WithoutKeyword"):
            has = self.flying if rest == "Flying" else self.one_subtype
            return has if kind == "WithKeyword" else 1 - has
        if kind in ("HasSupertype", "NotSupertype") and rest == "Legendary":
            return self.legendary if kind == "HasSupertype" else 1 - self.legendary
        if kind == "NotSupertype" and rest == "Basic":
            return 1.0  # no creature card is printed basic
        if kind == "Counters":
            return self._counters(rest)
        if kind == "ColorCount" and rest in ("GE:1", "GT:0"):
            # "that's one or more colors" (Ugin, the Spirit Dragon): a coloured
            # creature, read as one that is no artifact (artifact creatures
            # the colourless ones; a reading of the measured artifact share)
            return 1 - self.artifact
        if kind == "Type":
            # a creature that is also an artifact ("target artifact
            # creature"); an enchantment or land creature has no share here
            return self.artifact if rest == "Artifact" else None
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
        if table is not None and number == "X":
            # the X the player picks ("Destroy target creature with mana
            # value X" — Disembowel): picked to fit the creature
            return 1.0
        return None

    def _counters(self, rest: str) -> float | None:
        """A counter narrowing (``deaths._narrowing``: ``Counters:EQ:0:fate``,
        ``Counters:GE:1:M1M1``, ``Counters:EQ:0`` with no kind): none of them
        is the creatures without such a counter, one or more those with it."""
        comparator, _, tail = rest.partition(":")
        number, _, _kind = tail.partition(":")
        if not number.isdigit():
            return None
        n = int(number)
        if (comparator, n) in (("EQ", 0), ("LT", 1), ("LE", 0)):
            return 1 - self.with_counter
        if (comparator, n) in (("GE", 1), ("GT", 0)):
            return self.with_counter
        return None

    def supply(self, kind: str, turns: float) -> float:
        """How much of a supply an activation cost spends (``deaths.SUPPLIES``)
        the game holds over ``turns`` of your turns: the cards put into your
        graveyard, the cards and lands you can spare, the life you can spare,
        each stated. Other untapped creatures (``"tapped"``) are no store but a
        share of turns (:meth:`untapped_others`): unbounded here."""
        per_turn = {
            "graveyard": self.graveyard_per_turn,
            "discard": self.spare_cards,
            "lands": self.spare_lands,
        }
        if kind == "life":
            return self.spare_life
        if kind in per_turn:
            return per_turn[kind] * turns
        return math.inf

    def untapped_others(self, needed: int) -> float:
        """The share of your turns you have ``needed`` other untapped creatures
        to tap ("Tap two untapped creatures you control" — Tradewind Rider):
        the chance a Poisson count of your other creatures (yours less the card
        itself) reaches it, the reading :func:`_left_over` makes of a board's
        mean. Stated, not measured."""
        mean = max(0.0, self.your_creatures - 1.0)
        short = sum(
            math.exp(-mean) * mean**n / math.factorial(n) for n in range(needed)
        )
        return max(0.0, 1.0 - short)

    def carried(self) -> float:
        """The share of your turns you have a creature to carry an Equipment
        (``DeathLink.hosted``): the chance a Poisson count of your creatures is
        one or more. Stated, not measured."""
        return 1.0 - math.exp(-self.your_creatures)

    def combat_rate(self, event: str) -> float:
        """How often per round the card's own combat sets off a trigger
        (``deaths.COMBAT_EVENTS``), from the measured combat shares (E20): it
        attacks on :attr:`attack_rate` of your turns, an attacker is blocked
        :attr:`blocked` of the time, and a creature blocks on :attr:`blocks`
        of an opponent's turns. One opponent's turn a round is counted on
        every board (stated for Commander: three opponents each split their
        attacks among three players). Being exerted as it attacks keeps it
        from untapping in your next untap step (CR 701.43a), so at most every
        other attack."""
        attack, blocked, blocks = self.attack_rate, self.blocked, self.blocks
        return {
            "becomes_blocked": attack * blocked,
            "blocks": blocks,
            "blocksorbecomesblocked": blocks + attack * blocked,
            "attacksorblocks": min(1.0, attack + blocks),
            "exerted": attack / 2,
            "damage_player": attack * (1.0 - blocked),
            "damage_creature": blocks + attack * blocked,
        }.get(event, self.event_rate)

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
#: long games last (8.9 of your own turns on average, the empty last turn
#: of a game that ends on the opponent's turn with you on the draw no turn
#: of yours), each side's
#: creatures at the end of the player's turns over all turns (empty boards
#: counted), creatures cast per turn, and the printed toughness of the
#: creatures on the opposing battlefield weighted by the turns each spent
#: there (tokens, a fifth of creature-turns, left out; counters and Auras
#: unread). The narrowing shares are the defaults, measured on the same
#: battlefields.
#: How long a permanent stays in play, measured on limited (E19; see
#: ``Board.survives_creature``).
_SURVIVES_CREATURE: tuple[float, ...] = (
    *(1.0, 0.741, 0.605, 0.502, 0.421, 0.356),
    *(0.305, 0.266, 0.237, 0.216, 0.2),
)
_SURVIVES_OTHER: tuple[float, ...] = (
    *(1.0, 0.824, 0.746, 0.693, 0.646, 0.601),
    *(0.558, 0.516, 0.476, 0.441, 0.409),
)


def _at_a_steady_rate(leaves: float) -> tuple[float, ...]:
    """A stay curve from one leave rate a round: the share still in play
    after 0 to 10 rounds. The engine's board dumps carry no identity, so a
    creature cannot be followed there; the flow can: of the creatures a
    player has at the end of their own turn, those still there at the end of
    their next are the creatures then, less the ones that arrived in between
    (E20: ``~/mtg/tuner-work/cause-graph/impact/engine_survival.py``, output
    ``engine-survival.txt``). That gives one rate. Limited's followed curve
    is steeper in the first turn and flatter after."""
    return tuple(round((1.0 - leaves) ** rounds, 3) for rounds in range(11))


#: Of the creatures a player has at the end of their own turn, about a
#: quarter are gone by the end of their next in 198 four-player Commander
#: games of phase's engine, and about a sixth in 215 two-player Brawl games
#: (E20). With no identity in the dumps the rate is a range, by what is
#: assumed of creatures that arrive and leave between two counts: 0.21 to
#: 0.29 in Commander and 0.10 to 0.20 in Brawl. The figures used, 0.25 and
#: 0.17, are the ones an independent re-derivation settled on. Limited's
#: followed first step is 0.29. The pilot is weak, so real tables likely
#: remove more. Other permanents' arrivals are not in the dumps, so their
#: curve stays limited's, stated.
_BRAWL_SURVIVES_CREATURE = _at_a_steady_rate(0.17)
_COMMANDER_SURVIVES_CREATURE = _at_a_steady_rate(0.25)

LIMITED = Board(
    name="limited",
    # The phantom last turn dropped (Dan's decision, 2026-11-30;
    # ``impact/board_counts.py``, ``board-counts.txt``: reaches and both
    # creature counts; ``arrivals.py``, ``arrivals.txt``). Before: reaches
    # 0.853 at 7 and 0.546 at 9, 1.56 and 2.04 creatures, 0.55 arrivals.
    reaches=(
        *(1.0, 1.0, 1.0, 0.999, 0.994, 0.976, 0.924, 0.819, 0.669, 0.506, 0.359),
        *(0.242, 0.158, 0.1, 0.063, 0.039, 0.024, 0.015, 0.009, 0.006, 0.004),
    ),
    survives_creature=_SURVIVES_CREATURE,
    survives_other=_SURVIVES_OTHER,
    opponents=1,
    creatures=1.61,
    your_creatures=2.1,
    arrivals=0.56,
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
    survives_creature=_BRAWL_SURVIVES_CREATURE,
    survives_other=_SURVIVES_OTHER,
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
    their_artifacts=(
        *(0.0, 0.04, 0.14, 0.24, 0.27, 0.32, 0.34),
        *(0.35, 0.39, 0.44, 0.48, 0.43, 0.51),
    ),
    their_enchantments=(
        *(0.0, 0.01, 0.02, 0.04, 0.11, 0.17, 0.22),
        *(0.24, 0.28, 0.31, 0.33, 0.29, 0.36),
    ),
    their_artifacts_or_enchantments=(
        *(0.0, 0.05, 0.15, 0.28, 0.38, 0.49, 0.57),
        *(0.6, 0.66, 0.74, 0.81, 0.72, 0.86),
    ),
    their_lands=(
        *(0.0, 0.51, 1.51, 2.5, 3.44, 4.33, 4.88),
        *(5.45, 6.2, 7.04, 7.73, 8.14, 9.12),
    ),
    singleton=True,
    cards_seen=16.8,
    # Stated: half the starting life of a two-player Brawl game (CR 103.4d: 25).
    spare_life=12.5,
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
    survives_creature=_COMMANDER_SURVIVES_CREATURE,
    survives_other=_SURVIVES_OTHER,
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
    their_artifacts=(
        *(0.0, 0.18, 0.69, 1.29, 1.71, 2.13, 2.65),
        *(3.07, 3.3, 3.43, 3.42, 3.51, 3.73),
    ),
    their_enchantments=(
        *(0.0, 0.01, 0.03, 0.1, 0.19, 0.34, 0.54),
        *(0.68, 0.79, 0.92, 0.93, 0.98, 1.0),
    ),
    their_artifacts_or_enchantments=(
        *(0.0, 0.19, 0.71, 1.38, 1.9, 2.47, 3.17),
        *(3.73, 4.08, 4.32, 4.3, 4.44, 4.7),
    ),
    their_lands=(
        *(0.0, 1.5, 4.54, 7.53, 10.4, 13.12, 15.59),
        *(17.24, 17.94, 17.67, 17.5, 16.96, 17.8),
    ),
    singleton=True,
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
    # Stated: half a Commander player's starting life (CR 103.4c: 40).
    spare_life=20.0,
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


def _size(link: DeathLink) -> int | None:
    """The fixed number a damage or toughness route works with, as one use
    gives it: a mode chosen more than once adds its damage or its -N up (CR
    700.2d: "as if that mode appeared that many times in sequence" — Fiery
    Confluence's 1 damage three times is 3), and a delayed "whenever a
    creature dies this turn" -N that each death sets off again (``refires``
    — Massacre Girl) grows until a round kills nothing, so it is read as a
    kill of no fixed size, in the share of uses whose first round kills a
    creature (:func:`per_use`; stated, not measured). A static's -N that the
    card's own step trigger grows by one each step (``grows`` — Toxrill, the
    Corrosive's slime counters, put on at each player's end step) is read the
    same way, as a kill of no fixed size each of your turns: by then a round's
    end steps have lowered each creature there by the players' count."""
    if link.refires or link.grows:
        return None
    if link.amount is not None:
        return link.amount * link.mode_times
    return None


def _big_enough(link: DeathLink, board: Board) -> float:
    """The share of creatures a link's route is big enough to take: all of
    them for a destroy, a sacrifice or a move; those small enough for damage
    or a toughness reduction; a fight is a kill the size of a creature's
    power; switching power and toughness kills a creature of power 0 (CR
    613.4d: its toughness becomes its power), the board's share of those."""
    if link.route == "fight":
        return board.unsized
    if link.verb == "SwitchPT":
        return board.power_at_most[0]
    if link.route in ("damage", "shrink"):
        return board.killable(_size(link))
    return 1.0


def _chance(link: DeathLink, board: Board) -> float:
    """How often a use happens at all: a stated share for a condition the
    ability states and for a loss another player may decline (a certain route
    on an uncertain link). A modal spell takes no share: measured per cast
    over six sets, sixteen modal removal spells removed as often as the number
    says with no mode share at all (1.08 of it; ``impact/constants.txt``)."""
    declined = not link.certain and ROUTES[link.route][1]
    chance = board.conditional if link.conditional or declined else 1.0
    if link.random_modes:
        # one of its modes at random: this one that share of the time
        chance /= link.random_modes
    return chance


def _sides(link: DeathLink, side: Side) -> tuple[str, ...]:
    """The one-player sides ``side`` names that ``link`` can take a creature
    from: ``"any"`` is yours and theirs."""
    wanted = ("theirs", "yours") if side == "any" else (side,)
    return tuple(one for one in wanted if link.whose in ("either", one))


def _edict(link: DeathLink) -> bool:
    """Whether a link is a sacrifice another player is made to make."""
    return link.route == "sacrifice" and link.role == "effect"


#: What a player can give up instead of a creature that a board holds only
#: a few of: a planeswalker or a battle is no way out the number counts.
_ANSWERS_TOO: frozenset[str] = frozenset({"Planeswalker", "Battle"})


def _victim_picks_another(link: DeathLink) -> bool:
    """Whether a sacrifice (or a move, "each player returns a permanent they
    control" — Words of Wind) another player makes lets them pick a permanent
    that is no creature and no planeswalker or battle (``DeathLink.spares``:
    "sacrifices a permanent" — Zoyowa Lava-Tongue; "a creature or
    enchantment"): the number takes a creature only a share of the time
    (``Board.victim_creature``), since the player gives up a land or a
    Treasure when they can. A sacrifice of every permanent it names, or of
    all but the ones kept ("sacrifices the rest" — Cataclysm), still takes
    the creatures."""
    return (
        link.role == "effect"
        and link.reach == "one"
        and link.whose in ("theirs", "either")
        and bool(set(link.spares) - _ANSWERS_TOO)
    )


def _each_side(link: DeathLink) -> bool:
    """Whether one use takes from each side on its own: a link that reaches
    all, or a sacrifice every player it names makes. Any other link takes
    one creature from wherever its target is."""
    return (link.reach == "all" and not link.one_player) or (
        _edict(link) and link.each_player
    )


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
    # the creatures there its filter names; one player's, for a sweep of what
    # one player controls (Angrath, Minotaur Pirate's -11)
    there = sum(board.creatures_on(one) for one in sides) * board.names(link.narrowed)
    attackers = link.reach == "all" and "Attacking" in link.narrowed
    if link.one_player or attackers or link.active_player:
        # one player's: a sweep of what one player controls, the attacking
        # player's attackers, the active player's creature on each player's
        # turn (The Abyss)
        there /= sum(board.players(one) for one in sides)
    # "All attacking creatures" (Aetherize, Settle the Wreckage): one player
    # attacks in a turn (CR 506.2: the active player is the attacking player),
    # and the card is held until they do, so the narrowing's own share is the
    # share of their creatures that attack on such a turn
    # (``attacking_in_an_attack``).
    takes = _big_enough(link, board)
    if link.reach == "all" and link.keeps:
        # "then sacrifices the rest": each player keeps ``keeps`` of theirs
        players = board.players(sides[0])
        count = players * _left_over(there / players, link.keeps) * takes
    elif link.reach == "all":
        count = there * takes
    elif _edict(link):
        players = board.players(sides[0])
        asked = players if link.each_player else 1
        number = (link.amount or 1) * link.mode_times
        count = asked * min(float(number), there / players)
    elif link.per_opponent and sides == ("theirs",):
        # one target of each opponent's ("for each opponent, exile up to one
        # target permanent that player controls" — King Solomon's Frogs)
        players = board.players("theirs")
        one = there / players
        count = players * min(1.0 - math.exp(-one * takes), one * takes)
    elif link.random_target:
        # a target chosen at random (Goblin Test Pilot): one of the creatures
        # on every side, and the players where "any target" lets one be
        # chosen, each as likely; a creature on ``side`` that the route is
        # big enough for that share of the time
        pool = board.creatures_on("any") + (
            board.opponents + 1 if link.random_target == "any" else 0
        )
        picks = link.mode_times * link.targets
        count = min(picks * there * takes / pool, there * takes) if pool else 0.0
    else:
        # one creature for each target and each time the mode is chosen,
        # never more than there are creatures there it is big enough for
        # (five targets that each get -1/-1 take no more than the creatures
        # of toughness 1: Nefashu)
        picks = link.mode_times * link.targets
        count = min(picks * (1.0 - math.exp(-there * takes)), there * takes)
        if link.divided and link.targets > 1 and link.amount:
            # damage divided among its targets (CR 601.2d): all of it to one,
            # or an even share to each, whichever takes more
            whole = _big_enough(replace(link, targets=1), board)
            one = min(link.mode_times * (1.0 - math.exp(-there * whole)), there * whole)
            share = _big_enough(
                replace(link, amount=max(1, link.amount // link.targets)), board
            )
            each = min(picks * (1.0 - math.exp(-there * share)), there * share)
            count = max(one, each)
    if link.combat and _COMBAT_STATES & set(link.narrowed):
        # the attacking or blocking creatures of the card's own combat (a
        # trigger on it being blocked — Goblin Swine-Rider): one combat's,
        # a creature blocks or is blocked by one creature in most (stated)
        count = min(count, 1.0)
    if "CombatRelation" in link.narrowed:
        # the creatures in combat with the card ("exile all creatures blocked
        # by this creature" — Wall of Nets): a creature blocks or is blocked
        # by one creature in most combats, and the card fights in the share of
        # rounds it blocks or attacks and is blocked (measured, E20)
        count = min(count, 1.0) * board.combat_rate("blocksorbecomesblocked")
    if link.refires:
        # it goes off only once a creature dies: the chance its first round,
        # at its own number, kills one of the creatures on every side
        first = board.killable(link.amount)
        count *= 1.0 - math.exp(-board.creatures_on("any") * first)
    if _victim_picks_another(link):
        # the victim gives up a creature only a share of the time
        count *= board.victim_creature
    return count * _chance(link, board)


#: The narrowing tokens of a combat state.
_COMBAT_STATES: frozenset[str] = frozenset(
    {"Attacking", "Blocking", "Either:Attacking|Blocking"}
)


def _left_over(mean: float, kept: int) -> float:
    """The creatures one player has past the ``kept`` they keep, on average,
    when a player's creatures are counted as arriving independently (a
    Poisson count of ``mean``, as :func:`per_use` reads one creature there):
    E[max(N - kept, 0)]. Cataclysm on Commander's board takes about 0.83 of
    an opponent's 1.64 creatures. Stated, not measured: the board's counts
    are means, not their spread (a decision for the board's owner)."""
    short = sum(
        (kept - n) * math.exp(-mean) * mean**n / math.factorial(n) for n in range(kept)
    )
    return max(0.0, mean - kept + short)


def cast_by(mana_value: float, board: Board) -> float:
    """The share of games that reach the turn a card of ``mana_value`` can
    first be cast."""
    turn = max(1, math.ceil(mana_value))
    return board.reaches[turn] if turn < len(board.reaches) else 0.0


#: What a card is while it is out, for how long it stays (``stays``):
#: a creature, another permanent, or ``""`` for one whose stay is not counted.
Stays = Literal["creature", "other", "rock", "mana_creature", "land", ""]


def stays_as(card: dict) -> Stays:
    """What ``card`` is on the battlefield, by its front face's type line: a
    creature dies sooner than an artifact or an enchantment does. Stated
    simplifications: a planeswalker takes the other permanents' table (no
    planeswalker curve is measured), and a back face reached by transforming
    is read as its front."""
    front = str(card.get("type_line") or "").partition("//")[0]
    return "creature" if "Creature" in front.partition("—")[0] else "other"


def _still_out(board: Board, stays: Stays, later: int) -> float:
    """The share of permanents of that kind still in play ``later`` of your
    turns after the cast (``Board.survives_creature`` / ``survives_other``,
    and for the mana number's links ``survives_rock`` /
    ``survives_mana_creature`` / ``survives_land``);
    past the measured table, falling by the table's last step each turn."""
    if not stays:
        return 1.0
    table = {
        "creature": board.survives_creature,
        "rock": board.survives_rock,
        "mana_creature": board.survives_mana_creature,
        "land": board.survives_land,
    }.get(stays, board.survives_other)
    if later < len(table):
        return table[later]
    step = table[-1] / table[-2]
    return table[-1] * step ** (later - len(table) + 1)


def turn_weights(
    mana_value: float, board: Board, stays: Stays = "", wait: int = 0
) -> tuple[tuple[int, float], ...]:
    """Each of your turns a card of ``mana_value`` is out, from the one it can
    first be cast (and ``wait`` turns more: a creature's {T} ability waits out
    summoning sickness, CR 302.6), with its weight: the share of games that
    reach it and, where ``stays`` says what the card is, the share of such
    permanents still in play that many turns after the cast (E19: a creature
    is gone half the time within three turns). :func:`turns_out` is their
    sum; a resource that lasts counts each from the turn it arrives."""
    cast = max(1, math.ceil(mana_value))
    first = cast + max(0, wait)
    return tuple(
        (turn, reach * _still_out(board, stays, turn - cast))
        for turn, reach in enumerate(board.reaches)
        if turn >= first
    )


def turns_out(
    mana_value: float, board: Board, stays: Stays = "", wait: int = 0
) -> float:
    """Your turns, on average, that a card of ``mana_value`` is out, from the
    one it can first be cast (:func:`turn_weights`, summed)."""
    return sum(weight for _turn, weight in turn_weights(mana_value, board, stays, wait))


#: The steps a permanent cast in a main phase has already passed that turn:
#: your upkeep, your draw step and your first main phase (taken as the main
#: phase a permanent is cast in, since most are cast before combat).
PASSED_STEPS: frozenset[str] = frozenset({"Upkeep", "Draw", "PreCombatMain"})


class _Stepped(Protocol):
    """A link's step facts (``deaths.event_facts``): a death link or a body
    link."""

    @property
    def step(self) -> str: ...
    @property
    def turns(self) -> str: ...


def own_turn_step(link: _Stepped) -> str:
    """The step a trigger waits for where it is on its controller's own turns
    only (``turns`` ``""``: "At the beginning of your upkeep"), else ``""``:
    a step on an opponent's turn, or on each player's ("At the beginning of
    each upkeep" — Verdant Force), comes round after the cast and does not
    wait (:func:`use_turns`). The one test for the removal number and
    ``bodies``; the mana number passes its step whoever's turn it is, since
    the mana it counts is made on your own."""
    return link.step if link.turns == "" else ""


def use_turns(
    delivery: str,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    mana: int | None = None,
    loyalty: int | None = None,
    loyalty_wait: int | None = 0,
    x: int = 0,
    attacked: bool = False,
    rate: float | None = None,
    stays: Stays = "",
    wait: int = 0,
    spare: bool = True,
    step: str = "",
    landfall: bool = False,
) -> tuple[tuple[int, float], ...]:
    """How many times an ability goes off on each of your turns, as ``(turn,
    uses)``, for a card of ``mana_value`` cast on the first turn it can be;
    :func:`times` is their sum. One that does not repeat goes off once, in the
    games that reach that turn. One that repeats goes off on each of your turns
    the card is out: once for a step trigger, a static or a free ability, less
    often for an ability that asks mana, an attack, or another event. An
    activated ability waits for the turn its own mana is there too, the later
    of the card's mana value and the ability's mana (the card cast on an
    earlier turn; stated, not measured: Dan's decision, 2026-11-29), and each X
    in its cost asks ``costs.X_COST_VALUE`` mana (stated, not measured: Dan's
    decision, 2026-11-29). A loyalty ability (CR 606.2) is used as CR 606.3
    allows, one a turn: a plus or zero ability each of your turns the walker
    is out, a minus ability once, as soon as the walker can pay it,
    ``loyalty_wait`` turns of its plus ability later (an ultimate costing more
    than the walker enters with; one no plus ability gets to is never used;
    stated: a minus ability used once a game and the walker kept alive while it
    plusses, Dan's decision, 2026-11-29). ``rate`` is how often per turn a
    trigger goes off where its link says more than its delivery does (the
    card's own combat: :meth:`Board.combat_rate`). ``wait`` holds a repeatable
    ability back that many turns after the cast (summoning sickness, CR
    302.6), and ``spare=False`` gives an ability that asks mana every turn it
    can be used, not a share of your mana (one that adds more mana than it
    asks pays for itself: ``links.mana_impact``). A trigger at a step of your
    own turns that the cast turn has passed (``step`` in
    :data:`PASSED_STEPS`: your upkeep, draw step or first main phase) first
    goes off the turn after the cast, once or repeatable (Dan's decision,
    2026-11-30: one code path for both numbers); one at beginning of combat or
    the end step can go off that turn. A ``landfall`` trigger (a land of
    yours entering, ``deaths.watches_your_land_entering``) goes off on each
    turn at the measured share of turns you play a land
    (:meth:`Board.land_drop_on`; Dan's decision, 2026-11-30), from the turn
    after the cast: the card is cast on curve, so the cast turn's land was
    played first, to pay for it, and that landfall has passed, as a passed
    step has. ``bodies`` and the mana number take the same path."""

    def once(value: float) -> tuple[tuple[int, float], ...]:
        share = cast_by(value, board)
        return ((max(1, math.ceil(value)), share),) if share else ()

    if loyalty is not None:
        if not repeatable and loyalty >= 0:
            # a plus or zero ability that removes the walker (Ajani, Strength
            # of the Pride's 0: "exile Ajani and …") is used once
            return once(mana_value)
        if loyalty >= 0:
            return turn_weights(mana_value, board, stays, wait)
        if loyalty_wait is None:
            return ()
        return once(mana_value + loyalty_wait)
    asked = float(mana or 0) + x * X_COST_VALUE
    start = max(mana_value, asked)
    # a land of yours entering: under the on-curve cast the cast turn's land
    # was played first, to pay for the card, so that landfall has passed
    passed = int((delivery == "triggered:phase" and step in PASSED_STEPS) or landfall)
    if not repeatable:
        return once(start + passed)
    weights = turn_weights(start, board, stays, wait + passed)
    left = sum(weight for _turn, weight in weights)
    factor = 1.0
    if attacked:
        # boast: only in a turn the card attacked (CR 702.142a)
        factor = board.attack_rate
        left *= board.attack_rate
    kind = delivery.partition(":")[0]
    if landfall:
        return tuple(
            (turn, weight * factor * board.land_drop_on(turn))
            for turn, weight in weights
        )
    if delivery == "triggered:phase" or kind == "static":
        pass
    elif delivery == "triggered:attacks":
        factor *= board.attack_rate
    elif kind == "triggered":
        factor *= board.event_rate if rate is None else rate
    elif asked and spare:
        # mana grows a land a turn; the ability gets its share of it
        middle = max(1.0, start) + left / 2
        factor *= min(1.0, middle * board.spare_mana / asked)
    return tuple((turn, weight * factor) for turn, weight in weights)


def times(
    delivery: str,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    mana: int | None = None,
    loyalty: int | None = None,
    loyalty_wait: int | None = 0,
    x: int = 0,
    attacked: bool = False,
    rate: float | None = None,
    stays: Stays = "",
    step: str = "",
    landfall: bool = False,
) -> float:
    """How many times an ability goes off in a game (:func:`use_turns`,
    summed)."""
    return sum(
        count
        for _turn, count in use_turns(
            delivery,
            mana_value,
            board,
            repeatable=repeatable,
            mana=mana,
            loyalty=loyalty,
            loyalty_wait=loyalty_wait,
            x=x,
            attacked=attacked,
            rate=rate,
            stays=stays,
            step=step,
            landfall=landfall,
        )
    )


class Paced(Protocol):
    """The facts :func:`paced` reads, which a removal link
    (``deaths.DeathLink``) and a mana link (``mana.ManaLink``) both carry."""

    @property
    def counter_uses(self) -> int | None: ...
    @property
    def watched(self) -> tuple[str, ...]: ...
    @property
    def hosted(self) -> int | None: ...
    @property
    def untapped_by(self) -> str: ...
    @property
    def spends(self) -> tuple[tuple[str, int], ...]: ...
    @property
    def sacrifices(self) -> int: ...


def paced(
    count: float,
    link: Paced,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    start: float,
    stays: Stays = "",
) -> float:
    """``count`` uses held to what the link's own facts allow, shared by both
    numbers: a use that spends counters the card entered with no more often
    than those counters pay for (``counter_uses``: Walking Ballista's X, read
    as ``costs.X_COST_VALUE``; Gnarlbark Elm's two -1/-1 counters, two a use:
    once; counters it is given later are not read, and such an ability counts
    once); and a repeatable one on the share of turns its event comes
    (:func:`_share`), no more often than you have creatures to sacrifice (the
    creatures you hold plus the ones arriving over the turns it is out) or
    than the game holds another supply it spends (``Board.supply``)."""
    if link.counter_uses is not None:
        bound = X_COST_VALUE if link.counter_uses < 0 else float(link.counter_uses)
        count = min(count, bound * cast_by(mana_value, board))
    if not repeatable:
        return count
    count *= _share(link, board)
    left = turns_out(start, board, stays)
    if link.sacrifices:
        supply = board.your_creatures + board.arrivals * left
        count = min(count, supply / link.sacrifices)
    for kind, each in link.spends:
        count = min(count, board.supply(kind, left) / each)
    return count


def leave_turns(
    mana_value: float, board: Board, stays: Stays
) -> tuple[tuple[int, float], ...]:
    """For a permanent of ``mana_value`` cast on the first turn it can be,
    the share of games in which it leaves play on each of your later turns:
    the games that reach the turn times the share of such permanents gone by
    its end that were there at the end of the turn before (the measured
    survival curves, ``Board.survives_creature`` / ``survives_other``). What a
    trigger on the card's own death waits for (``links.mana_impact``); leaving
    is taken as dying (stated: the curves count an exile or a bounce too)."""
    if not stays:
        return ()
    cast = max(1, math.ceil(mana_value))
    out = []
    for turn in range(cast + 1, len(board.reaches)):
        later = turn - cast
        gone = _still_out(board, stays, later - 1) - _still_out(board, stays, later)
        if gone > 0 and board.reaches[turn] > 0:
            out.append((turn, board.reaches[turn] * gone))
    return tuple(out)


def uses(
    link: DeathLink,
    mana_value: float,
    board: Board,
    side: Side | None = None,
    stays: Stays = "",
    made: float | None = None,
) -> float:
    """How many times ``link`` is expected to go off in a game
    (:func:`times`): a delayed link as often as the ability that makes it
    (``via``: Slave of Bolas' end-step sacrifice comes once, with the
    spell). A static on one creature (an Aura's -2/-2) takes that creature
    once. A link counts every turn only where it passes the conservative
    rule's whitelist (nothing in ``DeathLink.unpriced``, and a reading for
    every token of its narrowing and of what its trigger watches:
    :meth:`Board.reads`); any other counts once (the module's rule). A use
    that spends counters the card entered with counts no more often than
    those counters pay for (``DeathLink.counter_uses``: Walking Ballista's X,
    read as ``costs.X_COST_VALUE``; Gnarlbark Elm's two -1/-1 counters, two a
    use: once; counters it is given later are not read, and such an ability
    counts once), one that sacrifices creatures of yours no more often than
    you have them (the creatures you hold plus the ones arriving over the
    turns it is out: Shattergang Brothers, Attrition, Viscera Seer), and one
    that spends another supply no more often than the game holds it
    (``DeathLink.spends``, :meth:`Board.supply`).

    A repeatable trigger goes off on the share of turns its event comes: the
    card's own combat (:meth:`Board.combat_rate`), the share of deaths whose
    creature its watched filter names (``DeathLink.watched``), and an
    Equipment's creature's event only once it is equipped and while it has a
    creature (``hosted``, :meth:`Board.carried`); a {T} ability of a card that
    doesn't untap as often as its own untap trigger's event
    (``untapped_by``), one that taps other creatures in the turns you have
    them (:meth:`Board.untapped_others`). With ``side``, a step trigger on
    every player's turn (``DeathLink.turns``) goes off on each of them
    (:func:`_turns`)."""
    one_static = link.delivery == "static" and link.reach != "all"
    repeatable = (
        link.repeatable
        and not one_static
        and not link.unpriced
        and board.reads(link.narrowed)
        and board.reads(link.watched)
    )
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    count = times(
        link.via or link.delivery,
        start,
        board,
        repeatable=repeatable,
        mana=link.mana,
        loyalty=link.loyalty,
        loyalty_wait=link.loyalty_wait,
        x=link.x,
        attacked=link.attacked,
        rate=board.combat_rate(link.combat) if link.combat else None,
        stays=stays,
        step="" if link.via else own_turn_step(link),
        landfall=link.landfall,
    )
    count = paced(
        count, link, mana_value, board, repeatable=repeatable, start=start, stays=stays
    )
    if not repeatable:
        return count
    if made is not None and link.watched_made:
        # it waits for creatures of a type the card's own tokens have: no
        # more often than the card makes them
        count = min(count, made)
    if side is not None:
        count *= _turns(link, board, side)
    return count


def _share(link: Paced, board: Board) -> float:
    """The share of the turns :func:`times` counts on which a repeatable link
    goes off (:func:`uses`)."""
    share = board.names(link.watched)
    if link.hosted is not None:
        share *= board.carried()
    if link.untapped_by:
        share *= (
            board.attack_rate if link.untapped_by == "attacks" else board.event_rate
        )
    for kind, each in link.spends:
        if kind == "tapped":
            share *= board.untapped_others(each)
    return share


def _turns(link: DeathLink, board: Board, side: Side) -> float:
    """How many turns of a round a step trigger goes off on
    (``DeathLink.turns``): its controller's own once; every player's, or each
    opponent's, that many, and for a link that takes the active player's
    creature (``active_player``), only the turns of the players on ``side``.
    A link that takes only the creatures in combat with the card fights in one
    combat a round at most (:func:`per_use`)."""
    if not link.turns or "CombatRelation" in link.narrowed:
        return 1.0
    if link.turns == "each":
        return float(board.players(side) if link.active_player else board.opponents + 1)
    if link.active_player and side == "yours":
        return 0.0
    return float(board.opponents)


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
                loyalty=body.loyalty,
                loyalty_wait=body.loyalty_wait,
                x=body.x,
                stays=stays_as(card),
                attacked=body.attacked,
                step=own_turn_step(body),
                landfall=body.landfall,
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
    stays: Stays = "",
    made: float | None = None,
) -> float:
    """Expected creatures on ``side`` that ``link`` makes leave the battlefield
    over a game. A link that reaches all takes what is there the first time
    and what arrived since each time after; no link takes more creatures than
    are ever there, and a card takes itself once. On ``"any"`` side a link
    that reaches all counts each side, and one that takes one creature counts
    it once (:func:`per_use`)."""
    count = uses(link, mana_value, board, side, stays, made)
    if count <= 0:
        return 0.0
    if link.whose == "self":
        # the card itself leaves once
        return min(per_use(link, board, side) * count, 1.0)
    sides = _sides(link, side)
    if not sides:
        return 0.0
    if len(sides) > 1 and _each_side(link):
        return sum(link_impact(link, mana_value, board, one, stays) for one in sides)
    left = turns_out(mana_value, board, stays)
    arriving = sum(board.players(one) for one in sides) * board.arrivals * left
    ever = sum(board.creatures_on(one) for one in sides) + arriving
    once = per_use(link, board, side)
    if (
        link.reach == "all"
        and "CombatRelation" not in link.narrowed
        and not (link.combat and _COMBAT_STATES & set(link.narrowed))
    ):
        there = board.creatures_on(sides[0])
        share = once / there if there else 0.0
        later = arriving * max(0.0, count - 1) / count * share
        total = once * min(1.0, count) + later
    else:
        total = once * count
    return min(total, ever)


def printed_value(card: dict) -> float:
    """The mana a card is cast for: its mana value, an X in its own mana cost
    paid as ``costs.X_COST_VALUE`` (Walking Ballista is cast for more than its
    printed 0; CR 202.3e)."""
    return float(card.get("cmc") or 0) + (
        X_COST_VALUE if "{X}" in (card.get("mana_cost") or "") else 0.0
    )


def cast_value(card: dict, link: DeathLink) -> float:
    """The mana value a link is paid for at: the card's (an X in it counted as
    ``costs.X_COST_VALUE``), or for an overloaded
    spell's every-target form its overload cost (CR 702.96a: "You may choose
    to pay [cost] rather than pay this spell's mana cost"; an alternative
    cost, CR 118.9)."""
    printed = printed_value(card)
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
    paid for (:func:`cast_value`)."""
    made = bodies(card, board) if link.watched_made else None
    return link_impact(link, cast_value(card, link), board, side, stays_as(card), made)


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
