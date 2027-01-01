"""The count of noncreature removals: the opposing artifacts, enchantments,
planeswalkers, battles and lands a card removes over a game, per seen copy, in
EVENTS (permanents removed), by kind; no worth.

ADR-0070's amendment "the count of noncreature removals" (the design
``drafts/design-removal-leftovers-and-tapped-lands.md`` PART A, slice A1). A
SIBLING of the removal number (``impact.impact``), over the same leave links
(``deaths.card_leave_links``): it never changes ``impact.counted_links`` or
``impact.impact``, and nothing the tuner reads reads it.

THE LINKS it reads (:func:`reads_link`): a leave link that is an effect, can take
a permanent another player controls (``whose`` ``theirs`` or ``either``; on your
own side ``either``, and your own alone returned to your hand, "return up to one
other target artifact you control": a sacrifice of your own artifact is a payment,
the design's slice A4), is no blink (an exile the same ability returns under your
control is: ``deaths.kept_by_you``), no cleanup of the card's own tokens and not
the card itself, and names a noncreature kind (its ``types``: ``Artifact``,
``Enchantment``, ``Planeswalker``, ``Battle``, ``Land``, or ``Permanent`` for
all five), with every narrowing one the supply reads (:func:`admitted`).

THE SPLIT WITH THE REMOVAL NUMBER (the supply run's report, section 5: "NOT
COUNTING ONE CREATURE TWICE"):

* a link the removal number does not count (``DeathLink.creature`` false:
  "destroy target artifact", "artifact or enchantment", "noncreature
  permanent", a land, a planeswalker) is THIS number's: its noncreature kinds
  (:attr:`Removed.kinds`) and, where it names artifacts or enchantments and no
  "noncreature", the artifact and enchantment CREATURES it can take, which no
  other number counts (:attr:`Removed.creatures`, "a creature removed");
* a link the removal number counts (it can name a creature: "target
  permanent", "nonland permanent", "artifact or creature") reads ONLY the
  noncreature supply here, as :attr:`Removed.alternative`: the same uses the
  removal number counts as creatures, read on what else they can take. An
  alternative to the removal number's creature, never to be added to it, and
  no coverage of its own (the removal number covers the link).

ONE USE TAKES, on one player's board at the start of your own turn of use
(``data/noncreature_supply.json``, :func:`supply`; its turn ``t`` the use's
turn from the shared machinery, every turn pooled where the turn is not known,
``impact._turn_known``): a sweep (reach ``all``) the MEAN COUNT of each kind it
admits; any other use (a target, an "each opponent sacrifices", a forced
choice) one permanent where there is one, the share of boards with at least
one of the kinds it admits, split among them in a stated order (a planeswalker,
a battle, an artifact or enchantment, an artifact or enchantment creature, a
land: what a player aims at first), each group's share read where the supply
measures it (an artifact or enchantment: the run's union; an artifact and an
artifact creature: its union) and the groups independent of each other
(stated). Only NONTOKEN permanents are a target (the run's rule). Each player
the use reaches (each opponent, every player, one target of each opponent's)
takes one board's; one target its controller aims among several opponents'
boards (a target, an edict of one target player's) reads each share ``s`` as
``1 - (1 - s)^opponents``, as the removal number reads a timed kill over
several opponents (``Board.narrowing_basis``). A use that picks several
targets is read as one (a floor).

A TIMED SINGLE-TARGET REMOVAL (``impact._levelled``, the removal number's own
test for a timed kill: a one-shot its player times, no sweep, no edict) is
HELD FOR A TARGET (the owner's decision: a one-shot is timed, cast on the
first turn a target exists; a targeted spell is cast with its target, CR
601.2c): each seen copy arriving on own turn c (the shared arrival,
``impact.uses_by_turn``: it weighs reaching c) takes one permanent where a
target of its kinds exists on SOME own turn from c on, the held share of
``data/noncreature_supply.json`` (conditional on reaching c alone, so the
game's length is counted once), at the moment its speed gives
(``impact._at_instant_speed``: the instant window, else the start of own
turn); a copy arriving past the held reading's last start turn reads that
turn's share (:func:`held_board`). The held reading measures these unions
alone: an artifact, an enchantment, the two together, a planeswalker, a
nonbasic land, and every nonland noncreature kind together (its split
stated); any other set of kinds (any land, a subtype, three kinds with a
planeswalker), an edict and a sweep keep the single-turn share at the cast
turn, a STATED FLOOR (:data:`TIMED_FLOOR`); the artifact or enchantment
creatures past a held union read the single-turn creature share scaled to
the part the held union leaves (:data:`HELD_CREATURES`, stated). An
untimed use (a repeating trigger, a repeating activated ability) reads the
single-turn share on each turn of use, measured, and its once reading (the
count-once ceiling) is never held (G195: a repeatable ability never reads
the held share); a permanent's one-use ability (an ability counted once, a
trigger that waits on the battlefield: every trigger but the card's own
arrival or a moment from hand) reads the held share CARRIED
(:data:`HELD_CARRIED`, G195: measured for a card held in hand, it must also
survive on the battlefield). The held share is read on LIMITED'S BOARD ALONE (the
coordinator's G194): how often a target exists is a timing figure, limited's
``1 - H`` is almost all "the game ended first", an end every opponent's board
shares, so it is never lifted over several boards; on Brawl and Commander the
held reading is unsized (:data:`HELD_UNSIZED`) and the use keeps the
single-turn reading at its cast turn.

HOW OFTEN AND WHEN, and the chance a use happens, are the removal number's
(reused, never cloned): ``impact.uses_by_turn`` over the card's readings
(``impact._readings``: an X or a count at its turn), the card's own stay
(``impact.own_stay``), its summoning-sickness routes (``impact.wait_routes``),
the count-once ceiling (``impact._at_its_rate``: counting once is a ceiling on
the repeating reading), the one condition value and the weighed outcomes
(``impact._chance``), the weighing of an ability's exclusive outcomes
(``impact.use_value``) and the summing over abilities and faces
(``impact.best_by_ability``). A repeating use takes no more of a kind than the
board holds at its last turn of use (stated). The removal number's measured
level of a timed kill (``Board.kill_level``) is a creature kill's and is not
read here.

ON BRAWL AND COMMANDER (the run's carry marks): the share with a target
CARRIES as a FLOOR; the counts do not, so a sweep there is UNSIZED
(:data:`SWEEP_UNSIZED`: the owner's rule, a figure only for what it was
measured on), but for the quick pass's sweep of the opponents' artifacts,
enchantments or lands read off the board's own count of them
(``Board.their_permanents``, measured on that board; row Q5.5,
:func:`_board_sweep`, :data:`SWEEP_QUICK`: ADR-0070's amendment "the quick
pass: one-shot mana and sweeps"); battles carry nothing. The status of a
part: ``measured``
(limited, one measured share or count, not a timed one-shot), ``carried``
(Brawl and Commander), ``stated`` (a timed one-shot's floor, a split over
groups the supply measures apart).

DAMAGE TO A PLANESWALKER (CR 120.3c) reads what a removal of one reads times the share
of the played ones whose printed loyalty is the damage or less
(``data/loyalty_in_decks.json``: :func:`_small_enough`), STATED; damage that can hit a
creature INSTEAD reads it as :attr:`Removed.alternative` (:func:`_beside_a_kill`); a
sweep that hits both counts it beside the creatures. DAMAGE TO A BATTLE reads 0 on
either side (:data:`NO_LOSS`).

NOT READ (a link counted 0, with its word, :attr:`NoncreatureRemoved.left`):
damage of an X paid in cards or of a count nobody counts; a link of no type; a
narrowing the supply cannot read (a mana value, a land type, a same-name rider); a
rider on one object but an Equipment's on a creature, in the sets that were counted
(:data:`RIDES_ALONG`, :data:`ALONG_ELSEWHERE`); the kinds
of an ``Or`` arm whose own narrowing the leave links drop
(``DeathLink.arms_dropped``: Boseiju, Who Endures's "nonbasic land"). A land removed is
an event here; its WORTH in mana is a later decision (the design's A.2);
every kind's worth is stated later and counted apart (the owner's decision).

Nothing reads this number yet but the proof kit's coverage row.
"""

from __future__ import annotations

import functools
import math
import operator
import re
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, NamedTuple

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import how_many, taken_together
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.body_presence import split_levels
from mtg_utils._analysis.links.deaths import (
    ability_key,
    card_leave_links,
    kept_by_you,
    leave_arms_read,
)
from mtg_utils._analysis.links.impact import (
    _at_instant_speed,
    _at_its_rate,
    _chance,
    _its_own_victim,
    _levelled,
    _paid_beside,
    _readings,
    _turn_known,
    arms_held,
    as_chosen,
    as_cycled,
    as_it_ends,
    at_its_count,
    best_by_ability,
    best_use,
    bodies,
    cast_as,
    cast_value,
    done_together,
    had_its_object,
    is_counted,
    kept_away,
    library_row,
    one_each,
    own_stay,
    per_use,
    side_share,
    spell_class,
    sum_key,
    timed,
    uses_by_turn,
    wait_routes,
)
from mtg_utils._analysis.links.impact import (
    counted_links as removal_counted_links,
)
from mtg_utils._analysis.links.token_counts import face_x
from mtg_utils._card_ir.crosswalk.reads import (
    RIDER_ATTACHED,
    filter_core_types,
    list_field,
    or_arms,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board, Side


@functools.cache
def printed_loyalty() -> Mapping[str, Any]:
    """``data/loyalty_in_decks.json``: of the planeswalkers people play, the share whose
    printed loyalty is N or less, on limited and in the played pool Brawl reads
    (Commander: carried). Its ``defense`` block (battles) is read by nothing."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/loyalty_in_decks.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def supply() -> Mapping[str, Any]:
    """The noncreature supply (``data/noncreature_supply.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/noncreature-supply/
    noncreature_inputs.py`` from the supply run's own output files, each named
    with its sha256 in ``meta.sources``; re-derived): by side, moment and own
    turn, the share of states with at least one nontoken permanent of each
    kind and the mean count, tokens apart, the carry marks."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/noncreature_supply.json")
    return json.loads(path.read_text(encoding="utf-8"))


#: The routes of damage to a planeswalker and to a battle (``deaths.DAMAGE_ROUTES``).
_TO_A_WALKER, _TO_A_BATTLE = "loyalty", "defense"

#: The kinds counted, in order.
KINDS: tuple[str, ...] = ("artifact", "enchantment", "planeswalker", "battle", "land")


class Kinds(NamedTuple):
    """Permanents removed, by kind (events)."""

    artifact: float = 0.0
    enchantment: float = 0.0
    planeswalker: float = 0.0
    battle: float = 0.0
    land: float = 0.0

    def __add__(self, other: object) -> Kinds:  # type: ignore[override]
        if not isinstance(other, Kinds):
            return NotImplemented
        return Kinds(*(a + b for a, b in zip(self, other, strict=True)))

    def times(self, by: float) -> Kinds:
        return Kinds(*(a * by for a in self))

    @property
    def total(self) -> float:
        return sum(self)


#: No permanent removed.
NONE = Kinds()


@dataclass(frozen=True)
class Removed:
    """One side's count over a game, per seen copy: :attr:`kinds`, the
    noncreature permanents removed by the links the removal number does not
    count; :attr:`creatures`, the artifact (``artifact``) and enchantment
    (``enchantment``) creatures those links take ("a creature removed", no
    other number counts them); :attr:`alternative`, what the links the removal
    number counts take of the noncreature supply (an alternative to its
    creature, never added to it). Each with its status (``measured`` /
    ``carried`` / ``stated``, the worst input read; ``""`` for none) and words."""

    kinds: Kinds = NONE
    creatures: Kinds = NONE
    alternative: Kinds = NONE
    status: str = ""
    creatures_status: str = ""
    alternative_status: str = ""
    words: tuple[str, ...] = ()


@dataclass(frozen=True)
class NoncreatureRemoved:
    """A card's count of noncreature removals on a board, per seen copy:
    :attr:`theirs` (every opponent's, added) and :attr:`yours` apart, each
    side's own reading as the removal number's sides are (a link that can
    take either side's permanent is read on each), and the links counted 0
    with why (``(word, verb)``)."""

    theirs: Removed = Removed()
    yours: Removed = Removed()
    left: tuple[tuple[str, str], ...] = ()


#: Words (a link counted 0, or a part's reading).
NO_TYPE = "unsized: a permanent the link names no type for"
LOYALTY = "unsized: damage of a size nobody knows to a planeswalker"
#: Damage to a battle: the last defense counter gone, its controller exiles it and may
#: cast it transformed for nothing (CR 310.12b), a gain of theirs at a Siege of theirs
#: and of yours at your own. A ZERO ANSWER (``ability_classes.ZERO_ANSWERS``).
NO_LOSS = "0: damage to a battle takes nothing from its controller (CR 310.12b)"
UNREAD = "unsized: a narrowing the supply cannot read"
#: What a removal of "target permanent that's one or more colors" says of its figure.
CREATURES_ALONE = (
    "LOW: its creatures alone: what else it may take, by a colour, a name, a mana"
    " value or a turn, no count holds"
)
RIDER = "unsized: a rider on one object"
#: "Destroy up to one Equipment attached to that creature" (Light of Judgment): the
#: creature is the line's own choice and the Equipment comes with it (CR 301.5), so
#: nobody waits for one. How often it does is counted in the sets that play such a card
#: (``attached``, :func:`_taken_along`); your own Equipment, aimed at your own creature,
#: reads the same, stated.
RIDES_ALONG = (
    "an Equipment on the creature the same line names: as often as such a removal takes"
    " one in the sets the card is played in"
)
ALONG_ELSEWHERE = (
    "unsized: an Equipment on the creature the same line names, counted in no set that"
    " plays the card"
)
#: "All permanents attached to creatures": of this number's kinds an Equipment's
#: (CR 301.5) and an Aura's alone can be, every other being unattached at once
#: (CR 704.5p); the supply counts no attached one apart.
ATTACHED_ONLY = (
    "attached to creatures: artifacts and enchantments alone can be, and every one"
    " is counted, attached or not: high"
)
_CAN_ATTACH = frozenset({"artifact", "enchantment"})
ARM_DROPPED = (
    "unsized: an Or target's arm whose own narrowing the links drop (its kinds)"
)
FLOOR = "carried: the share with a target a floor (Brawl, Commander)"
SWEEP_UNSIZED = "unsized: a sweep's count is limited's alone"
#: A sweep of the opponents' artifacts, enchantments or lands on Brawl and
#: Commander, read off the board's own count (row Q5.5, :func:`_board_sweep`).
SWEEP_QUICK = (
    "quick pass: a sweep read off the board's count of their permanents"
    " (tokens and artifact or enchantment creatures in the kind's count)"
)
NO_BATTLE = "carried: battles carry nothing"
SPLIT = "stated: one target split over kinds the supply measures apart"
AS_ONE = "stated: more than one target read as one (a floor)"
CAPPED = "stated: a repeating use capped at the board's count at its last use"
ONE_AMONG = "carried: one target among the opponents' boards, 1 - (1 - s)^opponents"
TIMED_FLOOR = "stated: a floor: read at its cast turn, not held for a target"
HELD = (
    "measured: held for a target: the share of games a target appears from its turn on"
)
HELD_CARRIED = (
    "carried: held for a target: a permanent's one-use ability waits on the"
    " battlefield; the held share was measured for a card held in hand"
)
#: The words of a use the held reading reads (measured or carried).
HELD_WORDS: frozenset[str] = frozenset({HELD, HELD_CARRIED})
HELD_UNSIZED = (
    "unsized: held for a target: no data for this board (the held share is"
    " limited's), so the single-turn reading at its cast turn"
)
PAST_HELD = "a use past the held reading's last start turn reads that turn's held share"
HELD_SPLIT = "stated: a held share split over kinds the held reading measures apart"
HELD_CREATURES = (
    "stated: the artifact or enchantment creatures past the held union: the"
    " single-turn creature share scaled to the part the held union leaves"
)
BY_DAMAGE = (
    "stated: the share of the played planeswalkers whose printed loyalty is the damage"
    " or less"
)
#: Beside it, how a size that is no printed number was read.
BY_AN_X = (
    "stated: an X at a planeswalker is all that turn's lands leave for it, or all the"
    " loyalty it was printed with (HIGH)"
)
BY_A_MEAN = (
    "stated: damage of a card's mana value reads the whole numbers round its mean, for"
    " no file holds its levels (LOW)"
)
#: What a permanent that is no creature reads when it is put into its owner's library
#: (the digest's G782): the draw that brings it back.
LIBRARY_DRAWN = (
    "stated: a permanent that is no creature put into its owner's library reads what"
    " was counted for a creature put there: the place decides the wait for the draw"
    " that brings it back, whatever its kind (a draw takes the top card, CR 121.1)"
)
#: And the turns it is away: a land drawn again is played without mana.
LIBRARY_STATED = f"{LIBRARY_DRAWN}; HIGH for a land"
#: Beside it, where the owner chooses the place.
LIBRARY_CHOICE = (
    "stated: where its owner chooses the top or the bottom, that count holds a choice"
    " made for creatures"
)
#: What a move to a place in a library reads that nobody counted.
LIBRARY_UNCOUNTED = (
    "stated: put into its owner's library at a place nobody counted, read as gone for"
    " good, HIGH"
)
_CHOSEN_PLACES = frozenset({"top_or_bottom", "second_or_bottom"})
LAND_WORTH = "land: its worth in mana is a later decision (the design's A.2)"
#: A permanent of yours taken back (:func:`_brought_back`).
BACK_TO_HAND = "HIGH as a loss: it comes back to your hand and can be played again"

#: The quick pass's status (the owner's decisions 74 and 75): ranked worst of all.
QUICK = "quick pass"
UNCOUNTED = (
    "quick pass: a narrowing nobody counts (a mana value of X, a subtype), at the"
    " condition value"
)
ONE_VALUE = (
    "stated: a sweep of one mana value takes the half of them that the removal number"
    " takes of the creatures"
)
PICKED = (
    "stated: its player picks the mana value: one of theirs at the least a use, and of"
    " yours those whose value is the same"
)
NARROWED_QUICK = (
    "quick pass: read without its mana value, times the share of the played cards of "
    "the kind that have it"
)
#: Status ranks: the worst input wins.
_RANK: dict[str, int] = {
    status: rank
    for rank, status in enumerate(("", "measured", "carried", "stated", QUICK))
}

#: The core types a link names -> the kinds it admits.
_TYPE_KINDS: dict[str, tuple[str, ...]] = {
    "Artifact": ("artifact",),
    "Enchantment": ("enchantment",),
    "Planeswalker": ("planeswalker",),
    "Battle": ("battle",),
    "Land": ("land",),
    "Permanent": KINDS,
}

#: A "non-" narrowing of a core type: the kind it takes out.
_NON: dict[str, str] = {
    "Non:Artifact": "artifact",
    "Non:Enchantment": "enchantment",
    "Non:Planeswalker": "planeswalker",
    "Non:Battle": "battle",
    "Non:Land": "land",
}

#: A subtype narrowing the supply reads: the kind it narrows and its column.
_SUBTYPES: dict[str, tuple[str, str]] = {
    "Subtype:Equipment": ("artifact", "equip"),
    "Subtype:Vehicle": ("artifact", "vehicle"),
    "Subtype:Aura": ("enchantment", "aura"),
    "Subtype:Saga": ("enchantment", "saga"),
}

#: "Historic" (CR 700.6): an artifact, a legendary, a Saga; a planeswalker is legendary.
_HISTORIC = "Historic"
_HISTORIC_KINDS = frozenset({"artifact", "enchantment", "planeswalker"})

#: Narrowings that change nothing here: the supply's kinds are nontoken.
_NO_CHANGE: frozenset[str] = frozenset({"NonToken"})

#: The supply's column of each kind (unnarrowed), and of each creature kind.
_COLUMN: dict[str, str] = {
    "artifact": "art",
    "enchantment": "ench",
    "planeswalker": "pw",
    "battle": "battle",
    "land": "land",
}
_CREATURE_COLUMN: dict[str, str] = {"artifact": "art_cre", "enchantment": "ench_cre"}
#: The same kinds' TOKENS ("target artifact token"), counted in the same states.
_TOKEN_COLUMN: dict[str, str] = {"artifact": "art_tok", "enchantment": "ench_tok"}
_CREATURE_TOKEN_COLUMN: dict[str, str] = {
    "artifact": "art_cre_tok",
    "enchantment": "ench_cre_tok",
}


class Admitted(NamedTuple):
    """What a link can take, as the supply reads it: each noncreature kind with
    its column, each creature kind with its column (a link the removal number
    does not count, naming artifacts or enchantments and no "noncreature")."""

    kinds: tuple[tuple[str, str], ...]
    creatures: tuple[tuple[str, str], ...]
    #: The kinds an ``Or`` arm admits whose own narrowing the link drops
    #: (``DeathLink.arms_dropped``): read 0 with :data:`ARM_DROPPED`.
    dropped: tuple[str, ...] = ()
    #: The mana value it asks for, ``(comparator, N)`` (:func:`_narrow_share`).
    mana_value: tuple[tuple[str, int], ...] = ()
    #: How many of its narrowings nobody counts ("with mana value X", "target Room"):
    #: each reads at the one condition value (row R2K.G4.k1, :func:`_narrowed`).
    uncounted: int = 0
    #: A sweep of one exact mana value ("each nonland permanent with mana value equal to
    #: the number of charge counters"): the token, read at the share the removal number
    #: takes of its creatures (:data:`ONE_VALUE`); ``""`` for none.
    one_value: str = ""


#: A fixed mana value a narrowing asks for ("Cmc:LE:3"; an X is not read).
_CMC = re.compile(r"Cmc:(LE|GE|EQ):(\d+)")
#: "With mana value X", X what you pay: one target you pay for; of a sweep the ceiling
#: alone ("each artifact with mana value X" takes one value of the many:
#: :data:`_EXACTLY`).
_AT_X = (frozenset({"Cmc:EQ:X", "Cmc:LE:X"}), frozenset({"Cmc:LE:X"}))
#: One exact mana value of the many, paid for or counted off your own permanents.
_PAID_X = "Cmc:EQ:X"
_EXACTLY = frozenset({_PAID_X, "Cmc:EQ:counted"})
#: "Room", "Vehicle": not a land's basic type (which lands an opponent plays is a
#: colour's share, and a sweep of them no one target: UNREAD).
_A_SUBTYPE = "Subtype:"
_COMPARE: dict[str, Callable[[int, int], bool]] = {
    "LE": operator.le,
    "GE": operator.ge,
    "EQ": operator.eq,
}


def _narrow_share(got: Admitted, kind: str, asker: str, *, creature: bool) -> float:
    """The share of a deck's played cards of ``kind`` (a creature too, or not) whose
    mana value ``got`` asks for (row B7.1; ``card_kinds``); a kind no nonland card
    has (a land) 0. That is right for "N or greater" only: a land's mana value is 0
    (CR 202.3a), so "N or less" takes every land (no card asks it today)."""
    word = kind.capitalize()

    def of(types: frozenset[str]) -> bool:
        return word in types and (ck.CREATURE in types) is creature

    if not ck.played(lambda types, _mv: of(types)):
        return 0.0

    def share(at: str) -> float:
        asked = ck.played(
            lambda types, mv: (
                of(types) and all(_COMPARE[op](mv, n) for op, n in got.mana_value)
            ),
            at,
        )
        every = ck.played(lambda types, _mv: of(types), at)
        return asked / every if every else 0.0

    return ck.settled(share, asker)


def _narrowed(take: _Take, got: Admitted, link: DeathLink, board: Board) -> _Take:
    """``take``, the reading of a link without its mana value, kind by kind times
    the share of that kind's played cards the mana value takes: QUICK PASS; nothing
    off limited, where no composition was counted (:data:`UNREAD`)."""
    if not take.kinds.total + take.creatures.total:
        return take
    if got.one_value:
        if not ck.stands(board):
            return _Take(Kinds(), Kinds(), "", frozenset({UNREAD}))
        share = board.names((got.one_value,))
        take = take._replace(
            # a land's mana value is 0 (CR 202.3a), which nobody pays or counts for
            kinds=take.kinds.times(share)._replace(land=0.0),
            creatures=take.creatures.times(share),
            status=_worse(take.status, "stated"),
            kstatus=_worse(_kst(take), "stated"),
            cstatus=_worse(_cst(take), "stated"),
            words=take.words | {ONE_VALUE},
        )
    if got.uncounted:
        # limited alone: how often the kind stands on another board is as uncounted
        if not ck.stands(board) or qp.row_for(_FAMILY, UNCOUNTED, link) is None:
            return _Take(Kinds(), Kinds(), "", frozenset({UNREAD}))
        share = board.conditional**got.uncounted
        take = take._replace(
            kinds=Kinds(*(value * share for value in take.kinds)),
            creatures=Kinds(*(value * share for value in take.creatures)),
            status=QUICK,
            kstatus=QUICK,
            cstatus=QUICK,
            words=take.words | {UNCOUNTED},
        )
    if not got.mana_value:
        return take
    if not ck.stands(board) or qp.row_for(_FAMILY, UNREAD, link) is None:
        return _Take(Kinds(), Kinds(), "", frozenset({UNREAD}))
    kinds, creatures = (
        Kinds(
            **{
                kind: value * _narrow_share(got, kind, link.card, creature=creature)
                for kind, value in part._asdict().items()
                if value
            }
        )
        for part, creature in ((take.kinds, False), (take.creatures, True))
    )
    return take._replace(
        kinds=kinds,
        creatures=creatures,
        status=QUICK,
        kstatus=QUICK,
        cstatus=QUICK,
        words=take.words | {NARROWED_QUICK},
    )


def _of_the_other_arm(link: DeathLink) -> tuple[str, ...]:
    """The narrowings of ``link`` as its noncreature arm has them: of "land creature or
    nonbasic land" the creature arm's own (``DeathLink.creature_narrowed``) are taken
    off the arms' ``Either``, and what one arm alone is left with is that arm's."""
    out: list[str] = []
    for token in link.narrowed:
        kind, _, arms = token.partition(":")
        left = [a for a in arms.split("|") if a not in link.creature_narrowed]
        alone = kind == "Either" and link.creature_narrowed and len(left) == 1
        out.append(left[0] if alone else token)
    return tuple(out)


def admitted(link: DeathLink) -> Admitted | str:
    """The kinds ``link`` admits and their supply columns, or the word why the
    supply cannot read it (:data:`NO_TYPE`, :data:`UNREAD`, :data:`RIDER`,
    :data:`ALONG_ELSEWHERE`, :data:`ARM_DROPPED`). An ``Or`` arm whose own narrowing the
    link drops (``DeathLink.arms_dropped``: Boseiju, Who Endures's "nonbasic land") is
    no kind the number reads (the owner's rule: a figure only for the kind it was
    measured on): its kinds are left out (:attr:`Admitted.dropped`), the other
    arms' kept where the link names the dropped arm's core types; an arm of no
    core type, or one of every type, leaves the whole link unread; a creature
    arm is no kind of this number's and changes nothing here. Damage to a battle is
    :data:`NO_LOSS`."""
    if link.route == _TO_A_BATTLE:
        return NO_LOSS
    if link.rider and not _rides_along(link):
        return RIDER
    if link.rider and not _sets_of_it(link):
        return ALONG_ELSEWHERE
    kinds: list[str] = []
    for one in link.types:
        kinds.extend(k for k in _TYPE_KINDS.get(one, ()) if k not in kinds)
    if not kinds:
        return NO_TYPE
    columns = dict(_COLUMN)
    creature = not link.creature
    narrowed_to: str | None = None
    mana_value: list[tuple[str, int]] = []
    uncounted, one_value = 0, ""
    narrowed = _of_the_other_arm(link)
    # an arm whose own narrowing stands in its place there is no dropped one
    lost = link.arms_dropped if narrowed == link.narrowed else ()
    for token in narrowed:
        if token in _NO_CHANGE:
            continue
        if token == "Non:Creature":
            creature = False
        elif token in _NON:
            kinds = [k for k in kinds if k != _NON[token]]
        elif token == "NotSupertype:Basic":
            columns["land"] = "land_nonbasic"
        elif token == _HISTORIC:
            # LOW: a legendary enchantment that is no Saga, a legendary land
            columns["enchantment"] = "saga"
            kinds = [k for k in kinds if k in _HISTORIC_KINDS]
        elif token == "Token":
            columns |= _TOKEN_COLUMN
            kinds = [k for k in kinds if k in _TOKEN_COLUMN]
        elif found := _CMC.fullmatch(token):
            compare, number = found.groups()
            mana_value.append((compare, int(number)))
        elif token in _SUBTYPES and narrowed_to is None:
            narrowed_to, column = _SUBTYPES[token]
            columns[narrowed_to] = column
            creature = False
        elif token in _AT_X[link.reach == "all"] or (
            token.startswith(_A_SUBTYPE) and kinds != ["land"]
        ):
            uncounted += 1
        elif token in _EXACTLY and link.reach == "all":
            one_value = token
        else:
            return UNREAD
    if narrowed_to is not None:
        kinds = [k for k in kinds if k == narrowed_to]
    if not kinds:
        return NO_TYPE
    tokens = _CREATURE_TOKEN_COLUMN
    dropped: list[str] = []
    for arm in lost:
        if arm == "Creature":
            # a creature arm's narrowing is the removal number's: no kind here
            continue
        arm_kinds = _TYPE_KINDS.get(arm, ())
        if not arm_kinds or arm == "Permanent":
            return ARM_DROPPED
        dropped.extend(k for k in arm_kinds if k in kinds and k not in dropped)
    kinds = [k for k in kinds if k not in dropped]
    if not kinds:
        return ARM_DROPPED
    return Admitted(
        tuple((k, columns[k]) for k in kinds),
        tuple(
            (k, tokens[k] if "Token" in link.narrowed else _CREATURE_COLUMN[k])
            for k in kinds
            if creature and k in _CREATURE_COLUMN
        ),
        tuple(dropped),
        tuple(mana_value),
        uncounted,
        one_value,
    )


def _brought_back(link: DeathLink) -> bool:
    """Whether ``link`` returns a permanent of yours alone to your hand, as no price
    (``paid.is_payment``): counted as one aimed at your own is."""
    return link.whose == "yours" and link.to == "hand" and not link.paid_on_resolution


def _land_for_its_own(card: dict, link: DeathLink) -> bool:
    """Whether ``link`` is the land a LAND returns to hand as it enters (a bounce land):
    it makes the mana of both and the draw number counts the card back, so nothing is
    gone (``mana.LandCost.returned``)."""
    from mtg_utils._analysis.links.mana import card_land_costs

    return _brought_back(link) and any(c.returned for c in card_land_costs(card))


def _rides_along(link: DeathLink) -> bool:
    """Whether ``link`` takes the Equipment attached to one creature."""
    return link.rider == RIDER_ATTACHED and "Subtype:Equipment" in link.narrowed


def _sets_of_it(link: DeathLink) -> tuple[tuple[Mapping[str, Any], float], ...]:
    """The counted sets that play the card of ``link``, each with the share of its
    copies there, where an Equipment taken with a creature was counted in every one."""
    counted, sets = supply()["attached"]["sets"], ck.sets_of(link.card)
    if not all(at in counted for at, _part in sets):
        return ()
    return tuple((counted[at], part) for at, part in sets)


def _taken_along(link: DeathLink, turn: float | None) -> float:
    """How many Equipment one use on your own turn ``turn`` (``None``: any) takes with
    the creature ``link`` names: the share of the turns with one there, in the card's
    own sets, times the share of those a removal like it takes."""

    def there(row: Mapping[str, Any]) -> float:
        states, share = row["states"], row["there"]
        if turn is None:
            return sum(states[t] * share[t] for t in share) / sum(states.values())
        last = len(share)
        low = min(max(math.floor(turn), 1), last)
        part = min(max(turn, 1), last) - low
        after = str(min(low + 1, last))
        return share[str(low)] * (1 - part) + share[after] * part

    return sum(part * row["taken"] * there(row) for row, part in _sets_of_it(link))


def reads_link(link: DeathLink, side: Side) -> bool:
    """Whether ``link`` is one this number reads on ``side`` (the module's
    "THE LINKS"), whatever its narrowing."""
    whose = ("theirs", "either") if side == "theirs" else ("either",)
    return (
        link.role == "effect"
        and (link.whose in whose or (side == "yours" and _brought_back(link)))
        and (link.back != "blink" or kept_by_you(link))
        and not link.tokens_only
        and any(t in _TYPE_KINDS for t in link.types)
    )


def _attached_to_creatures(filt: object) -> bool:
    """Whether an arm of ``filt`` names what is attached to a creature."""
    return any(
        tag_of(prop) == "AttachedTo"
        and tag_of(to := getattr(prop, "to", None)) == "Host"
        and list_field(getattr(to, "filter", None), "type_filters") == ["Creature"]
        for arm in or_arms(filt)
        for prop in list_field(arm, "properties")
    )


def takes_the_attached(card: dict, link: DeathLink) -> bool:
    """Whether ``link`` is of an instruction that takes "all permanents attached to
    creatures" (End Hostilities), read from the tree."""
    return "Permanent" in link.types and any(
        _attached_to_creatures(getattr(effect.node, "target", None))
        for tree in trees_for(dict(card))
        for unit in tree.units
        for effect in unit.effects
    )


def counted_links(card: dict, side: Side) -> list[DeathLink]:
    """The card's links this number counts on ``side`` and the removal number
    does not (``DeathLink.creature`` false), the removal number's held arms
    held here too (``impact.arms_held``), in the built order; damage of no known size
    to a planeswalker, damage to a battle and the links the supply cannot read are left
    (:func:`link_word`)."""
    built = [
        link
        for link in card_leave_links(card, side_share(side))
        if not link.creature
        and reads_link(link, side)
        and not _land_for_its_own(card, link)
    ]
    held = arms_held(built, leave_arms_read(card))
    return [link for link in held if not link_word(link)]


def _of_a_size(link: DeathLink) -> bool:
    """Whether damage has a size the number can read (:func:`_dealt_on`): a fixed one, a
    bite's power, a count, an X paid in mana or loyalty. Not an X paid otherwise, nor
    "that much" of what nobody counts: read as ONE elsewhere, it would remove no
    planeswalker, a 0 nobody measured."""
    unknown = (how_many.SOME, how_many.DEVOURED_KIND)
    counted = link.amount_at is not None and link.amount_at[0] not in unknown
    return link.amount is not None or link.bite or counted


def _dealt_on(
    card: dict, link: DeathLink, board: Board, turn: float
) -> tuple[tuple[int, float], ...]:
    """How much damage one use deals on your own turn ``turn``, as (damage, share): the
    fixed amount; for a bite your greatest power, for its player picks the creature (a
    turn with none unread, HIGH; a pump before it unread, LOW); a count at its levels of
    that turn (``how_many.use_levels``), where no file answers it ONE or, for one that
    can be none (:attr:`DeathLink.amount_least`), nothing; an X at what that turn's
    lands leave for it past the cost's other mana (``how_many.x_paid``: HIGH where other
    spells want it); the number printed beside a count or an X added."""
    if link.amount is not None:
        return ((link.amount * link.mode_times, 1.0),)
    on = max(1, round(turn))
    if link.bite:
        return split_levels(board.on_turn(board.your_greatest_power, on))
    more, key = _size_key(link)
    times = link.amount_at[1] if link.amount_at else 1
    if key == how_many.PAID_X:
        used = link.delivery == "activated"
        symbols, other = (link.x, link.mana or 0) if used else face_x(card, link.card)
        levels = how_many.x_paid(other, symbols, board, on)
    else:
        least = int(link.amount_least > more * times)
        levels = how_many.use_levels(key, link, card, board, on, least=least)
    return tuple(((more + n) * times, share) for n, share in levels)


def _size_key(link: DeathLink) -> tuple[int, str]:
    """The number printed beside a counted size, and the key of what is counted."""
    key = link.amount_at[0] if link.amount_at else ""
    if not key.startswith(how_many.PLUS):
        return 0, key
    beside, _, rest = key.removeprefix(how_many.PLUS).partition(":")
    return int(beside), rest


def _size_words(link: DeathLink) -> frozenset[str]:
    """Which way the size of the damage at a planeswalker errs."""
    _more, key = _size_key(link)
    if key in (how_many.PAID_X, how_many.OWN_LOYALTY):
        return frozenset({BY_AN_X})
    return frozenset({BY_A_MEAN} if key.startswith(how_many.VALUE) else ())


def _small_enough(
    card: dict,
    link: DeathLink,
    board: Board,
    by_turn: tuple[tuple[float, float], ...],
) -> float:
    """The share of the played planeswalkers one use of ``link`` removes, over the turns
    its uses fall on: a printed loyalty of the damage or less (CR 120.3c). As printed,
    not as it stands when it is hit: HIGH for one whose first ability went up, LOW for
    one that went down or was attacked."""
    rows = printed_loyalty()["limited" if ck.stands(board) else "played"][link.route]
    most = max(map(int, rows))

    def share(damage: int) -> float:
        return float(rows[str(min(damage, most))]) if damage > 0 else 0.0

    used = sum(u for _turn, u in by_turn)
    if not used:
        return 0.0
    taken = sum(
        u * part * share(damage)
        for turn, u in by_turn
        for damage, part in _dealt_on(card, link, board, turn)
    )
    return taken / used


def link_word(link: DeathLink) -> str:
    """Why this number counts ``link`` 0 by its own facts, or ``""``."""
    if link.route == _TO_A_WALKER and not _of_a_size(link):
        return LOYALTY
    got = admitted(link)
    return got if isinstance(got, str) else ""


def zero_word(link: DeathLink, board: Board) -> str:
    """Why a link this number counts reads 0 on ``board`` by its own facts: a
    sweep where its count does not carry (:data:`SWEEP_UNSIZED`), a battle
    alone where battles carry nothing (:data:`NO_BATTLE`), else ``""`` (the
    coverage row's word for a 0)."""
    got = admitted(link)
    if isinstance(got, Admitted) and not ck.stands(board):
        if got.mana_value or got.uncounted or got.one_value:
            return UNREAD
        if _rides_along(link):
            return ALONG_ELSEWHERE
    if isinstance(got, Admitted) and _board_status(board) != "measured":
        if link.reach == "all" and not link.rider:
            return SWEEP_UNSIZED
        if {k for k, _c in got.kinds} == {"battle"} and not got.creatures:
            return NO_BATTLE
    return link_word(link)


def _board_status(board: Board) -> str:
    return str(supply()["meta"]["boards"].get(board.name, "carried"))


def _turns() -> tuple[int, int]:
    first, last = supply()["meta"]["turns"]
    return int(first), int(last)


def _cell(side: str, turn: int) -> Mapping[str, Any]:
    return supply()["supply"][side]["start"][str(turn)]


def artifacts_come(side: str, turn: int) -> float:
    """The nontoken artifacts, creatures or not, that come to one player's board on
    ``side`` in the round of your own turn ``turn``: what their mean count grows by to
    the start of the next (LOW: one that left as another came)."""
    column = "art_incl_cre"
    grown = _at(side, "mean", column, turn + 1) - _at(side, "mean", column, turn)
    return max(0.0, grown)


def _at(side: str, table: str, column: str, turn: float | None) -> float:
    """The supply's ``table`` (``share`` / ``mean``) ``column`` for one
    player's board on ``side`` at the start of your own turn ``turn``, a turn
    between two read between them, clamped to the turns measured; with
    ``None``, every turn pooled by its states. A token's column stands in the
    cell's own ``tokens`` table (:data:`_TOKEN_COLUMN`)."""

    def read(cell: Mapping[str, Any]) -> float:
        row = cell[table]
        return row[column] if column in row else cell["tokens"][table][column]

    first, last = _turns()
    if turn is None:
        cells = [_cell(side, t) for t in range(first, last + 1)]
        states = sum(c["states"] for c in cells)
        return sum(c["states"] * read(c) for c in cells) / states
    turn = min(max(float(turn), float(first)), float(last))
    low = math.floor(turn)
    high = min(low + 1, last)
    frac = turn - low
    return read(_cell(side, low)) * (1 - frac) + read(_cell(side, high)) * frac


def held_beside(link: DeathLink, turn: float | None) -> float | None:
    """The chance that a player who gives up "a creature or" another kind of permanent
    ("an artifact or creature", Glistening Goremonger; "a creature or Vehicle", Momentum
    Breaker) has one of the other kind that is no creature, a card or a token of it (the
    two apart, STATED); ``None`` where the edict names no creature, or anything."""
    kinds = [k for one in link.spares for k in _TYPE_KINDS.get(one, ())]
    if "Creature" not in link.types or not kinds or "land" in kinds:
        return None
    columns = [_SUBTYPES[token][1] for token in link.arm if token in _SUBTYPES]
    if link.arm and not columns:
        return None
    columns = columns or [
        column
        for kind in kinds
        for column in (_COLUMN[kind], _TOKEN_COLUMN.get(kind))
        if column
    ]
    return 1 - math.prod(1 - _at("theirs", "share", c, turn) for c in columns)


def yours_with(column: str, turn: float | None) -> float:
    """The share of your boards at the start of your turn ``turn`` with what
    ``column`` counts (:func:`_at`)."""
    return _at("yours", "share", column, turn)


#: The order a player aims one use at kinds in (stated): a planeswalker, a
#: battle, an artifact or enchantment, an artifact or enchantment creature, a
#: land.
_AIM: tuple[str, ...] = ("planeswalker", "battle", "artifact", "enchantment", "land")


class _Take(NamedTuple):
    kinds: Kinds
    creatures: Kinds
    status: str
    words: frozenset[str]
    #: The kinds part's and the creatures part's own statuses where they
    #: differ (a held reading: its kinds measured, its creatures a floor);
    #: ``""``: :attr:`status`.
    kstatus: str = ""
    cstatus: str = ""


def _kst(take: _Take) -> str:
    return take.kstatus or take.status


def _cst(take: _Take) -> str:
    return take.cstatus or take.status


def _worse(a: str, b: str) -> str:
    return a if _RANK[a] >= _RANK[b] else b


def one_board(
    link: DeathLink,
    got: Admitted,
    side: str,
    turn: float | None,
    board: Board,
    boards: int = 1,
) -> _Take:
    """What one use of ``link`` takes on ``side`` at your own turn ``turn``
    (the module's "ONE USE TAKES"): of ONE player's board, or, for one target
    its controller aims among ``boards`` opponents' boards, of any of them: a
    share ``s`` read as ``1 - (1 - s)^boards``, as the removal number reads a
    timed kill over several opponents (``Board.narrowing_basis``)."""
    carried = _board_status(board) != "measured"
    words: set[str] = set()
    status = "carried" if carried else "measured"
    if got.dropped:
        words.add(ARM_DROPPED)
    battle_out = carried
    kinds = {k: c for k, c in got.kinds if not (battle_out and k == "battle")}
    creatures = dict(got.creatures)
    if battle_out and any(k == "battle" for k, _c in got.kinds):
        words.add(NO_BATTLE)
    if carried:
        words.add(FLOOR)
    if _rides_along(link):
        # one goes with the creature on either wording ("up to one", "all")
        if not ck.stands(board):
            return _Take(Kinds(), Kinds(), "", frozenset({ALONG_ELSEWHERE}))
        words.add(RIDES_ALONG)
        if side != "theirs":
            status = _worse(status, "stated")
        along = Kinds(artifact=_taken_along(link, turn))
        return _Take(along, Kinds(), status, frozenset(words))
    if link.reach == "all":
        # a sweep: the mean count of each kind, limited's alone: the counts do
        # not carry (the run's carry marks), so on Brawl and Commander it is
        # unsized (the owner's rule: a figure only where it was measured)
        if carried:
            return _board_sweep(link, kinds, creatures, side, turn, board, words)
        return _Take(
            Kinds(**{k: _at(side, "mean", c, turn) for k, c in kinds.items()}),
            Kinds(**{k: _at(side, "mean", c, turn) for k, c in creatures.items()}),
            status,
            frozenset(words),
        )
    if link.targets * link.mode_times > 1:
        words.add(AS_ONE)
    if boards > 1:
        words.add(ONE_AMONG)

    def at(column: str) -> float:
        return 1 - (1 - _at(side, "share", column, turn)) ** boards

    share = {k: at(c) for k, c in kinds.items()}
    # the groups a player aims at in order; each group's share and its split
    # where the supply measures the group whole
    groups: list[tuple[str, dict[str, float]]] = []
    for k in ("planeswalker", "battle"):
        if k in share:
            groups.append(("", {k: share[k]}))
    art_ench = [k for k in ("artifact", "enchantment") if k in share]
    if (
        art_ench == ["artifact", "enchantment"]
        and kinds["artifact"] == "art"
        and kinds["enchantment"] == "ench"
    ):
        union = at("ae")
        groups.append(
            (
                "",
                {
                    "artifact": share["artifact"],
                    "enchantment": union - share["artifact"],
                },
            )
        )
    else:
        for k in art_ench:
            groups.append(("", {k: share[k]}))
    if creatures:
        cre = {k: at(c) for k, c in creatures.items()}
        if (
            list(cre) == ["artifact"]
            and "artifact" in share
            and kinds["artifact"] == "art"
        ):
            # the run's union of an artifact, creature or not: the creature
            # share past a noncreature artifact, measured, joined to its group
            union = at("art_incl_cre")
            for i, (_g, parts) in enumerate(groups):
                if "artifact" in parts:
                    groups[i] = ("", {**parts, "~artifact": union - share["artifact"]})
        else:
            first = cre.get("artifact", 0.0)
            second = (1 - first) * cre.get("enchantment", 0.0)
            groups.append(
                (
                    "",
                    {
                        f"~{k}": v
                        for k, v in (("artifact", first), ("enchantment", second))
                        if k in cre
                    },
                )
            )
    if "land" in share:
        groups.append(("", {"land": share["land"]}))
    if len(groups) > 1:
        words.add(SPLIT)
        status = _worse(status, "stated")
    left = 1.0
    out: dict[str, float] = {}
    for _g, parts in groups:
        union = sum(parts.values())
        for k, v in parts.items():
            out[k] = out.get(k, 0.0) + left * v
        left *= 1 - union
    return _Take(
        Kinds(**{k: v for k, v in out.items() if not k.startswith("~")}),
        Kinds(**{k[1:]: v for k, v in out.items() if k.startswith("~")}),
        status,
        frozenset(words),
    )


#: The leave family's name in the quick pass's table (``families.FAMILIES``).
_FAMILY = "leave"
#: The kinds a quick-pass sweep reads off the board and the card type
#: ``Board.their_permanents`` counts each by.
_BOARD_TYPES: dict[str, str] = {
    "artifact": "Artifact",
    "enchantment": "Enchantment",
    "land": "Land",
}


def _board_sweep(
    link: DeathLink,
    kinds: Mapping[str, str],
    creatures: Mapping[str, str],
    side: str,
    turn: float | None,
    board: Board,
    words: set[str],
) -> _Take:
    """A sweep on a board where the supply's counts do not carry (row Q5.5 of
    ``data/quick_pass.json``, batch Q5b): on the opponents' side, ONE opponent's
    board's share of ``Board.their_permanents`` (the opponents' permanents of the
    kind together at the end of your own turn ``turn``, over ``board.opponents``;
    the use reaches each opponent's board, :func:`_players`), artifacts and
    enchantments together their union's count, read between two whole turns;
    the kind's count holds its tokens and its artifact or enchantment creatures,
    so the creatures part is folded into it. QUICK PASS. Unsized with
    :data:`SWEEP_UNSIZED`: your own side (no board count of yours), a
    planeswalker or a narrowed kind (no count), a repeating use, a sweep that lets
    each player keep a choice (the tree's ``ChooseAndSacrificeRest``), a turn not
    known, or a condition the quick pass leaves OUT."""
    unsized = _Take(Kinds(), Kinds(), "", frozenset({SWEEP_UNSIZED}))
    if set(kinds) - set(_BOARD_TYPES):  # planeswalkers, battles: the board counts none
        words = words | {SWEEP_UNSIZED}
        kinds = {k: c for k, c in kinds.items() if k in _BOARD_TYPES}
    if (
        side != "theirs"
        or turn is None
        or link.repeatable
        or link.verb == "ChooseAndSacrificeRest"
        or not kinds
        or any(c != _COLUMN[k] for k, c in kinds.items())
        or any(c != _CREATURE_COLUMN[k] for k, c in creatures.items())
        or qp.row_for(_FAMILY, SWEEP_UNSIZED, link) is None
    ):
        return unsized

    def count(*names: str) -> float:
        types = frozenset(_BOARD_TYPES[k] for k in names)
        low = math.floor(turn)
        frac = turn - low
        return (
            board.their_permanents(types, low) * (1 - frac)
            + board.their_permanents(types, low + 1) * frac
        ) / board.opponents

    got = {k: count(k) for k in kinds}
    if {"artifact", "enchantment"} <= set(kinds):
        got["enchantment"] = count("artifact", "enchantment") - got["artifact"]
    return _Take(
        Kinds(**got), Kinds(), QUICK, frozenset(words - {FLOOR} | {SWEEP_QUICK})
    )


def _players(link: DeathLink, side: str, board: Board) -> int:
    """The boards one use takes from on ``side``: one of yours; of the
    opponents', every one a sweep, an each-player edict or a target of each
    opponent's reaches, else one."""
    if side == "yours":
        return 1
    every = (
        (link.reach == "all" and not link.one_player and not link.rider)
        or link.each_player
        or link.per_opponent
    )
    return board.opponents if every else 1


def _boards(link: DeathLink, side: str, board: Board) -> int:
    """The opponents' boards one target its controller aims is chosen among:
    every opponent's for a use that takes one permanent of one of them (a
    target, an edict of one target player's), else one."""
    if (
        side == "yours"
        or link.reach == "all"
        or link.rider
        or _players(link, side, board) > 1
    ):
        return 1
    return board.opponents


def _uses(
    card: dict, link: DeathLink, board: Board, side: Side
) -> list[tuple[float, tuple[tuple[float, float], ...], DeathLink, bool]]:
    """Each reading of ``link`` (``impact._readings``): its uses, how they fall
    over your turns, the reading, and whether its turn is known
    (``impact._turn_known``), as ``impact._card_link_impact`` reads them."""
    card = whole(card)  # a part's link reads the whole card's facts (``as_chosen``)
    link = at_its_count(card, link, board)
    board = as_it_ends(card, link, own_stay(card, board))
    made = bodies(card, board) if link.watched_made else None
    value, stays = cast_as(card, link)
    stays = spell_class(link, board, stays)
    out = []
    for read, at, turn in _readings(card, link, board, value, side):
        count, by_turn = uses_by_turn(
            read, at, board, side, stays, made, cast_turn=turn
        )
        if read.needs_copy:
            count *= board.second_copy()
            by_turn = tuple((t, u * board.second_copy()) for t, u in by_turn)
        out.append((count, by_turn, read, _turn_known(read, board, stays)))
    return out


def card_use_turns(
    card: dict, link: DeathLink, board: Board, side: Side
) -> tuple[tuple[float, float, float | None], ...]:
    """When the removal numbers use ``link`` over a game, ``(own turn, uses, what one
    use then takes)`` per seen copy, on the link's own first reading (:func:`_uses`),
    before the count-once ceiling and the caps. The third is ``impact.per_use`` on that
    turn's board: for a use that takes one creature, the chance that one it can take is
    there then, with the measured kill level and its condition's chance in it; a timed
    use reads the same chance on every turn (its player holds it for a target:
    ``Board.timed_takes``). ``None`` where the turn a use falls on is not known
    (``impact._turn_known``) and for a link that takes no creature."""
    link = at_its_count(card, as_chosen(card, link, board), board)
    _count, by_turn, read, known = _uses(card, link, board, side)[0]
    if not read.creature or not known:
        return tuple((turn, used, None) for turn, used in by_turn)
    board = own_stay(card, board)
    stays = spell_class(read, board, cast_as(card, read)[1])
    mine = _its_own_victim(card, read, side)
    return tuple(
        (turn, used, per_use(read, board, side, stays, turn, itself=mine))
        for turn, used in by_turn
    )


def _held_kind(got: Admitted) -> str | None:
    """The held reading's kind (``data/noncreature_supply.json``'s ``held``)
    for exactly the noncreature kinds ``got`` admits, read by their own
    columns; ``None`` where the held reading measures no such union (any
    land, a battle alone, a subtype: Equipment, Aura), which keeps the
    single-turn reading."""
    kinds = dict(got.kinds)
    plain = all(column == _COLUMN[k] for k, column in kinds.items())
    found = (
        {
            frozenset({"artifact"}): "art",
            frozenset({"enchantment"}): "ench",
            frozenset({"artifact", "enchantment"}): "ae",
            frozenset({"planeswalker"}): "pw",
            frozenset({"artifact", "enchantment", "planeswalker", "battle"}): "nlnc",
        }.get(frozenset(kinds))
        if plain
        else None
    )
    if found is None and kinds == {"land": "land_nonbasic"}:
        return "nonbasic"
    return found


def _held_cell(side: str, kind: str, moment: str, start: float) -> Mapping[str, Any]:
    """The held cell from own turn ``start`` (clamped to the start turns the
    reading measured)."""
    first, last = supply()["held"]["starts"]
    c = min(max(math.floor(start), int(first)), int(last))
    return supply()["held"]["cells"][side][kind][moment][str(c)]


def held_board(
    link: DeathLink,
    got: Admitted,
    side: str,
    start: float,
    board: Board,
    moment: str,
) -> _Take | None:
    """What one copy of a TIMED single-target removal (``impact._levelled``,
    the removal number's own test for a timed kill) arriving on own turn
    ``start`` takes when held for a target (the owner's decision: a one-shot
    is timed): one permanent where a target of its kinds exists on SOME own
    turn from ``start`` on, the held share (``held``), at ``moment`` (``start``
    for a sorcery-speed use, ``instant`` for an instant-speed one), on ONE
    player's board of limited's (the board the held reading measured; G194:
    never lifted over several boards). The held reading is conditional on the
    game reaching ``start`` alone: the arrival that gives ``start`` weighs
    reaching it, so the game's length is counted once. Its artifact and
    enchantment creatures (no held reading measures them) are read past the
    held union: the single-turn creature share scaled to the part the held
    union leaves (``(1 - h) / (1 - s)``, and never past ``1 - h``), stated
    (:data:`HELD_CREATURES`), so the parts of one use never sum past one
    permanent. ``None`` where the held reading
    holds no union for the link's kinds (:func:`_held_kind`) or the board is
    not the one it measured. A permanent's one-use ability reads the held
    share CARRIED (:func:`_waits_on_the_battlefield`, G195)."""
    if _board_status(board) != "measured":
        return None
    kind = _held_kind(got)
    if kind is None:
        return None
    waits = _waits_on_the_battlefield(link)
    words = {HELD_CARRIED if waits else HELD}
    _first, last = supply()["held"]["starts"]
    if start > last:
        words.add(PAST_HELD)

    def h(name: str) -> float:
        return float(_held_cell(side, name, moment, start)["held"])

    status = "carried" if waits else "measured"
    if got.dropped:
        words.add(ARM_DROPPED)
    if kind == "ae":
        parts = {"artifact": h("art"), "enchantment": h("ae") - h("art")}
    elif kind == "nlnc":
        # the union measured whole; its split over kinds stated: the
        # planeswalker, artifact and enchantment held shares, the battle the
        # rest, scaled to the union
        total = h("nlnc")
        some = {
            "planeswalker": h("pw"),
            "artifact": h("art"),
            "enchantment": h("ae") - h("art"),
        }
        some["battle"] = max(0.0, total - sum(some.values()))
        scale = total / sum(some.values()) if sum(some.values()) else 0.0
        parts = {k: v * scale for k, v in some.items()}
        words.add(HELD_SPLIT)
        status = _worse(status, "stated")
    else:
        parts = {next(k for k, _c in got.kinds): h(kind)}
    creatures = Kinds()
    cstatus = ""
    if got.creatures:
        # past the HELD union, not the single-turn one: the single-turn
        # creature share (past its own union) scaled to the part the held
        # union leaves, so one use never takes more than one permanent
        single = one_board(link, got, side, start, board)
        left = 1 - sum(parts.values())
        room = max(1 - single.kinds.total, single.creatures.total)
        creatures = single.creatures.times(left / room if room > 0 else 0.0)
        cstatus = "stated"
        words.add(HELD_CREATURES)
    return _Take(
        Kinds(**parts),
        creatures,
        _worse(status, cstatus) if creatures.total else status,
        frozenset(words),
        kstatus=status,
        cstatus=cstatus or status,
    )


#: The trigger events of the card's own arrival or of a moment from hand: its
#: own enters trigger, its cast (a held one is timed, so its own: Mockery of
#: Nature), its cycling (CR 702.29c: discarded from hand), its mutating spell
#: merging (CR 702.140d) and its exploiting (an enters trigger, CR 702.110b).
#: A Saga's chapter I is the other (CR 715.3a: it enters with its first lore
#: counter; ``DeathLink.chapter``).
_FROM_HAND: frozenset[str] = frozenset(
    {
        "triggered:enters",
        "triggered:cast_spell",
        "triggered:spellcastorcopy",
        "triggered:cycled",
        "triggered:mutates",
        "triggered:exploited",
    }
)


def _waits_on_the_battlefield(link: DeathLink) -> bool:
    """Whether a held use is a PERMANENT'S ONE-USE ABILITY, which must survive
    on the battlefield until its target appears (G195): an activated ability
    the number counts once (``impact.timed``'s activated delivery, granted
    ones included: Haywire Mite, Cathar Commando, Aura of Silence), and every
    trigger UNLESS its event is the card's own arrival or a moment from hand
    (:data:`_FROM_HAND`, a Saga's chapter I), so a trigger kind not named
    there is carried by default, never silently measured (a face-up trigger:
    Ainok Survivalist; monstrosity: Protector of the Wastes; a later Saga
    chapter). The held share was measured for a card held in HAND (a spell,
    a creature's own enters trigger), so these read it carried. Known wrong:
    a heroic trigger ("Whenever you cast a spell that targets ~": Triton
    Cavalry) waits on the battlefield, but its link's facts are an own cast's
    (``triggered:cast_spell``, ``own_moment``), so it reads measured."""
    delivery = link.via or link.delivery
    if delivery.startswith(("activated", "granted:activated")):
        return True
    if not delivery.startswith(("triggered:", "granted:triggered")):
        return False
    if delivery == "triggered:counter_added" and link.chapter == 1:
        return False
    return delivery not in _FROM_HAND


def _use_take(
    link: DeathLink,
    got: Admitted,
    side: str,
    turn: float,
    board: Board,
    boards: int,
    moment: str,
    *,
    held: bool,
) -> _Take:
    """One use on own turn ``turn``: held for a target (:func:`held_board`)
    where ``held`` and the held reading reads its kinds on this board, else
    the single-turn share (:func:`one_board`); where only the board is not
    the one the held reading measured, with :data:`HELD_UNSIZED` (G194)."""
    if held:
        got_held = held_board(link, got, side, turn, board, moment)
        if got_held is not None:
            return got_held
    single = one_board(link, got, side, turn, board, boards)
    if held and _held_kind(got) is not None:
        return single._replace(words=single.words | {HELD_UNSIZED})
    return single


def _reading(
    card: dict, link: DeathLink, board: Board, side: Side, *, hold: bool
) -> _Take:
    """One route's reading of ``link`` on ``side``: its uses times what each
    takes (:func:`one_board`, on each board it reaches), at the use's chance
    (``impact._chance``); the least of its readings, as the removal number.
    A timed single-target use is held for a target only where ``hold``: never
    for an ability the number also reads repeating (G195)."""
    got = admitted(link)
    if not isinstance(got, Admitted):
        return _Take(Kinds(), Kinds(), "", frozenset())
    best: _Take | None = None
    value = cast_value(card, link)
    for count, by_turn, read, known in _uses(card, link, board, side):
        players = _players(read, side, board)
        boards = _boards(read, side, board)
        if count <= 0:
            take = _Take(Kinds(), Kinds(), "", frozenset())
        elif known and by_turn:
            moment = "instant" if _at_instant_speed(card, read) else "start"
            # nobody waits with a card for a permanent of yours to take back
            held = hold and not read.rider and not _brought_back(read)
            held = held and _levelled(read, board)
            parts = [
                (
                    used,
                    _use_take(read, got, side, turn, board, boards, moment, held=held),
                )
                for turn, used in by_turn
            ]
            take = _Take(
                sum((p.kinds.times(used) for used, p in parts), Kinds()),
                sum((p.creatures.times(used) for used, p in parts), Kinds()),
                _status(p.status for _u, p in parts),
                frozenset().union(*(p.words for _u, p in parts)),
                kstatus=_status(_kst(p) for _u, p in parts),
                cstatus=_status(_cst(p) for _u, p in parts),
            )
        else:
            one = one_board(read, got, side, None, board, boards)
            take = _Take(
                one.kinds.times(count),
                one.creatures.times(count),
                one.status,
                one.words,
            )
        chance = _chance(read, board) * players
        chance *= _paid_beside(read, cast_value(card, read), board, by_turn)
        take = take._replace(
            kinds=take.kinds.times(chance), creatures=take.creatures.times(chance)
        )
        if read.repeatable and by_turn:
            take = _capped(take, got, side, by_turn, board, players, boards)
        if (
            timed(read, board)
            and not take.words & (HELD_WORDS | {RIDES_ALONG})
            and take.kinds.total + take.creatures.total
        ):
            # a one-shot its player times that the held reading does not read
            # (a sweep, an edict, kinds it holds no union for): read at its
            # ordinary cast turn and not held for a target, a stated floor
            take = take._replace(
                status=_worse(take.status, "stated"),
                words=take.words | {TIMED_FLOOR},
                kstatus="",
                cstatus="",
            )
        if read.route == _TO_A_WALKER:
            small = _small_enough(card, read, board, by_turn or ((value, count),))
            take = take._replace(
                kinds=take.kinds.times(small),
                status=_worse(take.status, "stated"),
                words=take.words | {BY_DAMAGE} | _size_words(read),
                kstatus="",
                cstatus="",
            )
        if (
            best is None
            or take.kinds.total + take.creatures.total
            < best.kinds.total + best.creatures.total
        ):
            best = take
    return best or _Take(Kinds(), Kinds(), "", frozenset())


def _capped(
    take: _Take,
    got: Admitted,
    side: str,
    by_turn: tuple[tuple[float, float], ...],
    board: Board,
    players: int,
    boards: int,
) -> _Take:
    """A repeating use takes no more of a kind than the board holds at its
    last turn of use (the mean count; the share where counts do not carry, of
    any of ``boards`` boards for one target aimed among them)."""
    last = max(turn for turn, _used in by_turn)

    def there(column: str) -> float:
        if _board_status(board) == "measured":
            return players * _at(side, "mean", column, last)
        return players * (1 - (1 - _at(side, "share", column, last)) ** boards)

    there_k = Kinds(**{k: there(c) for k, c in got.kinds})
    there_c = Kinds(**{k: there(c) for k, c in got.creatures})
    kinds = Kinds(*(min(a, b) for a, b in zip(take.kinds, there_k, strict=True)))
    creatures = Kinds(
        *(min(a, b) for a, b in zip(take.creatures, there_c, strict=True))
    )
    words = take.words | (
        {CAPPED} if (kinds, creatures) != (take.kinds, take.creatures) else set()
    )
    return take._replace(kinds=kinds, creatures=creatures, words=words)


def _status(statuses: Iterable[str]) -> str:
    out = ""
    for one in statuses:
        out = _worse(out, one)
    return out


def link_removed(card: dict, link: DeathLink, board: Board, side: Side) -> _Take:
    """``link``'s count over a game on ``side`` for ``card``'s controller: each
    route's reading at its weight (``impact.wait_routes``), counting once a
    ceiling on the repeating reading (``impact._at_its_rate``). A link the
    number reads repeating (a repeat reading exists: Goblin Tinkerer's "{R},
    {T}: Destroy target artifact") is a REPEATABLE ability: its once reading
    is never held for a target (G195), it keeps the single-turn reading at
    its cast turn, so the held share cannot switch the ceiling over. What the line
    waits for is read at the chance its creature part reads (``gates.settled``)."""
    link = at_its_count(card, link, board)
    kinds, creatures = Kinds(), Kinds()
    status, words = "", frozenset[str]()
    kstatus = cstatus = ""
    for weight, read in wait_routes(link, board, link.skip_wait):
        repeating = _at_its_rate(read, board)
        once = _reading(card, read, board, side, hold=repeating is None)
        if repeating is not None:
            again = _reading(card, repeating, board, side, hold=False)
            if (
                again.kinds.total + again.creatures.total
                < once.kinds.total + once.creatures.total
            ):
                once = again
        kinds += once.kinds.times(weight)
        creatures += once.creatures.times(weight)
        status = _worse(status, once.status)
        kstatus = _worse(kstatus, _kst(once))
        cstatus = _worse(cstatus, _cst(once))
        words |= once.words
    got = admitted(link)
    if isinstance(got, Admitted) and takes_the_attached(card, link):
        got = got._replace(
            kinds=tuple(one for one in got.kinds if one[0] in _CAN_ATTACH)
        )
        kinds = Kinds(**{k: v for k, v in kinds._asdict().items() if k in _CAN_ATTACH})
        words |= {ATTACHED_ONLY}
    if kinds.land:
        words |= {LAND_WORTH}
    if _brought_back(link):
        words |= {BACK_TO_HAND}
    if link.delivery == "triggered:cycled" and not is_counted(link):
        # "When you cycle this card" (Webstrike Elite): a copy that is cast is not
        # cycled, so the counted cycled share of the copies seen
        share = as_cycled(card, link, board)
        kinds, creatures = kinds.times(share), creatures.times(share)
    take = _Take(kinds, creatures, status, words, kstatus, cstatus)
    if isinstance(got, Admitted):
        take = _narrowed(take, got, link, board)
        if _PAID_X in link.narrowed and got.one_value and not link.creature:
            return _at_the_value_picked(take, got, card, link, board, side)
    return _one_a_use(take, card, link, board, side)


def _times_used(card: dict, link: DeathLink, board: Board, side: Side) -> float:
    return sum(
        weight * _uses(card, read, board, side)[0][0]
        for weight, read in wait_routes(link, board, link.skip_wait)
    )


def _at_the_value_picked(
    take: _Take, got: Admitted, card: dict, link: DeathLink, board: Board, side: Side
) -> _Take:
    """``take``, a sweep of the kinds at every value, at the one its player picks as
    they pay for it ("destroy each artifact with mana value X", CR 107.3a). They pay
    where it takes something: of theirs one at the least a use. Of yours, those that
    share the value: how often two played cards of the kind do (LOW: tokens, all of
    value 0, are no played cards)."""
    took = take.kinds.total + take.creatures.total
    if not took:
        return take
    if side == "theirs":
        used = _times_used(card, link, board, side) * _chance(link, board)
        more = max(1.0, used / took)
        kinds, creatures = take.kinds.times(more), take.creatures.times(more)
    else:

        def alike(kind: str, *, creature: bool) -> float:
            def share(op: str, value: int) -> float:
                asked = got._replace(mana_value=((op, value),))
                return _narrow_share(asked, kind, link.card, creature=creature)

            both, value = 0.0, 0
            while share("GE", value):
                same = share("EQ", value)
                both += same * same
                value += 1
            return both

        def at_one(of: Kinds, *, creature: bool) -> Kinds:
            held = {k: n for k, n in of._asdict().items() if n}
            return of._replace(
                **{k: n * alike(k, creature=creature) for k, n in held.items()}
            )

        kinds = at_one(take.kinds, creature=False)
        creatures = at_one(take.creatures, creature=True)
    words = take.words - {ONE_VALUE} | {PICKED}
    return take._replace(kinds=kinds, creatures=creatures, words=words)


def _one_a_use(
    take: _Take, card: dict, link: DeathLink, board: Board, side: Side
) -> _Take:
    """``take`` of a line whose count holds that what it was aimed at was there
    (``impact.had_its_object``): one permanent for each target of a use, in the shares
    ``take`` has of the kinds. A line that may take a creature as well keeps its chance
    of the other kinds."""
    took = take.kinds.total + take.creatures.total
    if not took or link.creature or not had_its_object(link, side):
        return take
    used = _times_used(card, link, board, side)
    more = used * link.targets * _chance(link, board) / took
    return take._replace(
        kinds=take.kinds.times(more), creatures=take.creatures.times(more)
    )


def in_a_library(card: dict, link: DeathLink, board: Board, side: Side) -> float:
    """The share of its turns a permanent that is no creature is away when ``link``
    puts it into its owner's library (``impact.kept_away``: the rounds counted for a
    creature, carried, over this permanent's own stay); 1 for any other link: one
    returned to hand is still counted whole (HIGH, ``docs/plans/backlog.md``)."""
    if side != "theirs" or link.to != "library":
        return 1.0
    return kept_away(card, link, board, creature=False)


def library_words(link: DeathLink, *, drawn: bool = False) -> frozenset[str]:
    """The words of a reading carried from creatures to a permanent that is none, put
    into its owner's library by ``link``: of its turns away, or (``drawn``) of the draw
    it costs its owner, where a land is as any card and two targets are read as one."""
    chosen = {LIBRARY_CHOICE} if link.place in _CHOSEN_PLACES else set()
    if not drawn:
        return frozenset({LIBRARY_STATED} | chosen)
    several = {AS_ONE} if link.targets * link.mode_times > 1 else set()
    return frozenset({LIBRARY_DRAWN} | chosen | several)


def link_taken(card: dict, link: DeathLink, board: Board, side: Side) -> _Take:
    """:func:`link_removed`, for the share of its turns what it takes is away
    (:func:`in_a_library`), stated (:func:`library_words`) where that is less than
    all; at a place nobody counted it is whole, and says so."""
    take = link_removed(card, link, board, side)
    share = in_a_library(card, link, board, side)
    if share < 1:
        words = library_words(link)
    elif side == "theirs" and link.to == "library" and not library_row(card, link):
        words = frozenset({LIBRARY_UNCOUNTED})
    else:
        return take
    return take._replace(
        kinds=take.kinds.times(share),
        creatures=take.creatures.times(share),
        status=_worse(take.status, "stated"),
        kstatus=_worse(_kst(take), "stated"),
        cstatus=_worse(_cst(take), "stated"),
        words=take.words | words,
    )


def link_events(card: dict, link: DeathLink, board: Board, side: Side) -> float:
    """``link``'s permanents removed over a game on ``side``, every kind and
    the creatures it takes added: the proof kit's coverage row reads it."""
    got = link_removed(card, link, board, side)
    return got.kinds.total + got.creatures.total


class _Both(NamedTuple):
    """A link's noncreature kinds and the creatures it takes, summed together
    (a mode is chosen whole)."""

    kinds: Kinds = Kinds()
    creatures: Kinds = Kinds()

    def __add__(self, other: object) -> _Both:  # type: ignore[override]
        if not isinstance(other, _Both):
            return NotImplemented
        return _Both(self.kinds + other.kinds, self.creatures + other.creatures)

    def times(self, by: float) -> _Both:
        return _Both(self.kinds.times(by), self.creatures.times(by))

    @property
    def total(self) -> float:
        return self.kinds.total + self.creatures.total

    def flat(self) -> tuple[float, ...]:
        return (*self.kinds, *self.creatures)


def _of_a_kind(
    parts: list[tuple[float, DeathLink]], board: Board
) -> list[tuple[float, DeathLink]]:
    """One use's instructions on permanents of one kind, as on one permanent."""
    one = "one permanent"
    return one_each([(got, replace(link, acts_on=one)) for got, link in parts], board)


def _one_use(items: list[tuple[_Both, DeathLink]], board: Board, card: dict) -> _Both:
    """What one use of one ability takes: the use that takes the most and the best
    reading of each of its instructions (``impact.best_use``, by what a link takes in
    all), then each kind over those links (``impact.done_together``: "destroy up to one
    target artifact, up to one target creature" does both, and so do two modes ``card``
    lets one use take). A second permanent of ONE
    kind ("and up to one other target artifact or enchantment": Relic Crush) is read as
    no more than the first, as a link on several targets is: a floor."""
    if len(items) == 1:
        return items[0][0]
    figures = {id(link): got.flat() for got, link in items}
    width = len(KINDS)
    out = _Both()
    totals = [(got.total, link) for got, link in items]
    for share, links in best_use(totals, board, card=card):
        each = [
            done_together(
                [(figures[id(link)][i] * much, link) for much, link in links],
                board,
                beside=_of_a_kind,
            )
            for i in range(width + width)
        ]
        out += _Both(Kinds(*each[:width]), Kinds(*each[width:])).times(share)
    return out


def _all_swept(links: Iterable[DeathLink], card: dict, board: Board) -> float:
    """The share of the uses that take every creature by a mode beside the others
    ("choose one or more: exile all artifacts, all creatures, ...": Farewell): an
    artifact creature is taken once, and the removal number counts it."""
    return max(
        (
            taken_together.always_taken(link, card, board)
            for link in links
            if link.creature and link.reach == "all" and not link.narrowed
        ),
        default=0.0,
    )


def _summed(scored: list[tuple[_Both, DeathLink]], board: Board, card: dict) -> _Both:
    """A card's links summed as the removal number sums them: each ability's
    instructions and weighed outcomes taken together as one use of it
    (:func:`_one_use`), then separate abilities added, the best face
    (``impact.best_by_ability``)."""
    if not scored:
        return _Both()
    by_key: dict[tuple[str, str], list[tuple[_Both, DeathLink]]] = {}
    for got, link in scored:
        by_key.setdefault(sum_key(link), []).append((got, link))
    weighed = [(_one_use(items, board, card), items[0][1]) for items in by_key.values()]
    return best_by_ability(
        weighed,
        board.event_rate,
        zero=_Both(),
        plus=_Both.__add__,
        total=_total,
        times=_Both.times,
        worth=_worth,
        floor=True,
    )


def _total(values: Iterable[_Both]) -> _Both:
    out = _Both()
    for value in values:
        out += value
    return out


def _worth(value: _Both) -> float:
    return value.total


def _two_things(card: dict, link: DeathLink) -> bool:
    """Whether ``link``'s ability damages two things apart: one instruction that can
    hit a planeswalker and no creature, and another that can hit a creature and no
    planeswalker ("2 damage to target opponent or planeswalker and 2 damage to up
    to one target creature": Ravager of the Fells), read from the tree."""
    kinds: set[tuple[bool, bool]] = set()
    for tree in trees_for(dict(card)):
        for index, unit in enumerate(tree.units):
            if ability_key(tree, index, unit) != link.ability:
                continue
            for effect in unit.effects:
                if tag_of(effect.node) != "DealDamage":
                    continue
                types = {
                    kind
                    for arm in or_arms(getattr(effect.node, "target", None))
                    for kind in filter_core_types(arm)
                }
                kinds.add(("Creature" in types, "Planeswalker" in types))
    return {(True, False), (False, True)} <= kinds


def _beside_a_kill(card: dict, link: DeathLink, links: Iterable[DeathLink]) -> bool:
    """Whether ``link`` is the planeswalker half of damage that can hit a creature
    instead (one instruction, a link a kind): an alternative to that creature,
    as a "destroy target creature or planeswalker" is. Two fixed amounts that differ are
    two instructions; a counted size or a bite's may stand on one half alone. Damage to
    "each creature and each planeswalker" hits both, and so do two instructions aimed
    apart (:func:`_two_things`): no alternative."""
    return (
        link.route == _TO_A_WALKER
        and link.reach != "all"
        and any(
            other.creature
            and other.route == "damage"
            and (other.ability, other.option) == (link.ability, link.option)
            and (None in (other.amount, link.amount) or other.amount == link.amount)
            for other in links
        )
        and not _two_things(card, link)
    )


def _side(
    card: dict,
    board: Board,
    side: Side,
    accepts: Callable[[DeathLink], bool] | None = None,
) -> tuple[Removed, list[tuple[str, str]]]:
    left: list[tuple[str, str]] = []
    mine: list[tuple[_Take, DeathLink]] = []
    alternative: list[tuple[_Take, DeathLink]] = []
    built = card_leave_links(card, side_share(side))
    for link in built:
        if link.creature or not reads_link(link, side):
            continue
        word = link_word(link)
        if word:
            left.append((word, link.verb))
    for one in counted_links(card, side):
        link = at_its_count(card, one, board)
        if accepts is None or accepts(link):
            into = alternative if _beside_a_kill(card, link, built) else mine
            into.append((link_taken(card, link, board, side), link))
    for one in counted_links_of_the_removal_number(card, side):
        link = at_its_count(card, one, board)
        if accepts is not None and not accepts(link):
            continue
        got = link_taken(card, link, board, side)
        # one instruction that takes them all takes these BESIDE the creatures;
        # one aimed at a single permanent takes a creature or one of these
        into = mine if link.reach == "all" else alternative
        into.append((got._replace(creatures=Kinds()), link))
    left_over = 1 - _all_swept(built, card, board)
    own = _summed(
        [(_Both(t.kinds, t.creatures.times(left_over)), lk) for t, lk in mine],
        board,
        card,
    )
    other = _summed([(_Both(t.kinds), link) for t, link in alternative], board, card)
    return (
        Removed(
            kinds=own.kinds,
            creatures=own.creatures,
            alternative=other.kinds,
            status=_status(_kst(t) for t, _l in mine if t.kinds.total),
            creatures_status=_status(_cst(t) for t, _l in mine if t.creatures.total),
            alternative_status=_status(
                _kst(t) for t, _l in alternative if t.kinds.total
            ),
            words=tuple(
                sorted(frozenset().union(*(t.words for t, _l in (*mine, *alternative))))
            ),
        ),
        left,
    )


def counted_links_of_the_removal_number(card: dict, side: Side) -> list[DeathLink]:
    """The removal number's counted links (``impact.counted_links``) on
    ``side`` that this number reads on the noncreature supply
    (:attr:`Removed.alternative`)."""
    return [
        link
        for link in removal_counted_links(card, share=side_share(side))
        if reads_link(link, side) and isinstance(admitted(link), Admitted)
    ]


def reads_creatures_alone(card: dict, side: Side) -> bool:
    """Whether a removal of ``card`` names permanents of other kinds beside its
    creatures by a narrowing the supply cannot read (:data:`CREATURES_ALONE`); an
    "artifact creature" is no other kind."""
    return any(
        reads_link(link, side)
        and admitted(link) == UNREAD
        and not any(token.startswith("Type:") for token in link.narrowed)
        for link in removal_counted_links(card, share=side_share(side))
    )


def permanents_removed(
    card: dict, board: Board, *, yours: Callable[[DeathLink], bool] | None = None
) -> NoncreatureRemoved:
    """The noncreature permanents ``card`` is expected to remove over a game
    on ``board``, per seen copy, in events by kind (:class:`NoncreatureRemoved`;
    the module's rules). Theirs and yours apart; no worth. ``yours``: your side
    counts only the links it admits (the readout's two parts of it,
    ``families._your_side``)."""
    theirs, left_theirs = _side(card, board, "theirs")
    yours_, left_yours = _side(card, board, "yours", yours)
    return NoncreatureRemoved(
        theirs=theirs,
        yours=yours_,
        left=tuple(dict.fromkeys((*left_theirs, *left_yours))),
    )


__all__ = [
    "KINDS",
    "Admitted",
    "Kinds",
    "NoncreatureRemoved",
    "Removed",
    "admitted",
    "counted_links",
    "in_a_library",
    "link_events",
    "link_removed",
    "link_taken",
    "link_word",
    "one_board",
    "permanents_removed",
    "reads_link",
    "supply",
    "zero_word",
]
