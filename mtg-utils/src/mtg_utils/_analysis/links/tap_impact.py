"""The count of taps: what a card does to opposing permanents' tapped state over a
game, per seen copy, as EVENTS in three units never added: opposing permanents
TAPPED, untap steps an opposing permanent is KEPT DOWN, opposing permanents made to
ENTER TAPPED. No worth yet.

ADR-0070's amendment "the count of taps" (the owner's decision 67: events first, as
decision 64 did for blinks; each board's own timing, decision 14; a borrowed figure
is unsized, decision 13; a part's status its worst input, decision 25; the
coordinator's G231: the design's odd offers all (a)). It reads the taps family's
links (``links.taps``) alone; nothing the tuner reads reads it.

A tapped creature can't be declared as an attacker (CR 508.1a) or a blocker (CR
509.1a); a permanent that doesn't untap during its controller's untap step stays
tapped through it (CR 502.3); a stun counter replaces its permanent's next untap (CR
122.1d); a replacement can make a permanent enter the battlefield tapped (CR
614.1d). This number counts those events and nothing they are worth.

ONE LINK's uses over a game ``q(t)`` by own turn are the shared machinery's
(``life_impact.uses`` on the reading the count-once ceiling takes,
``life_impact.reading``): a one-shot's cast turns, an activated ability's turns out
at the board's pooled use rate (``Board.use_rate``, G231), a loyalty ability's own
route, a trigger at its event's rate or, on an event no board reads, once
(:data:`COUNTED_ONCE`), times the one condition value (``Board.conditional``) for a
condition the ability states. ``P`` is the opponents a use reaches
(``Board.opponents``; one where the link names one player's board) and ``nm`` the
share of creatures its narrowing names (``Board.names``):

* TAPPED, a one-shot its player times (``impact.timed``: a spell, its own enters
  trigger, an Aura's tap of its creature, an ability counted once): held for a
  target, ``Board.timed_takes((("theirs", P),), nm, k)`` a use (``k`` its picks);
  a repeating one: an opposing creature there on the turn,
  ``1 - Board.none_named("theirs", nm, P, turn=t)`` (times ``timed_takes`` for
  several picks); a group: ``P x Board.mean_on("theirs", t) x nm`` (empty boards
  counted, never held: offer 6 (a)).
* KEPT DOWN: a tap's riders, its TAPPED times the steps they keep
  (:attr:`~taps.TapLink.kept`: one for "its controller's next untap step", N stun
  counters, X times N of them for as long as the game still lasts); an Aura's lock on
  the creature it taps, the Aura's own turns out after its cast
  (``impact.turns_out(..., wait=1)``, offer 2 (a)); a lock "for as long as you
  control" the card, the card's own turns out after the tap
  (:data:`ITS_TURNS_OUT`), a Saga's one step (:data:`ONE_STEP_FLOOR`).
* "tap X target creatures" (Lost in the Maze) is read as ONE target (:data:`X_TARGETS`,
  a floor; STATED).
* ENTERED TAPPED: ``P x Board.arrivals x nm x turns_out``, the board's opposing
  creature arrivals over the card's own turns out (the removal number's static
  reading, ``impact.link_impact``); "artifacts your opponents control enter tapped",
  the artifacts that come in those turns (``noncreature_impact.artifacts_come``).

A mixed filter (an artifact, creature or land; a nonland permanent) is read on its
creatures alone (:data:`CREATURES_ALONE`, a floor). An either side's tap is counted
on the opponents' side; yours reads 0 with :data:`OWN_TAP` (offer 3 (a)), but for an
untapped creature of yours tapped for what follows ("Tap one or two target untapped
creatures you control. They each deal damage ...", "you may tap him. When you do"), an
event of its own (:func:`_own_price`, never added to the others). A tap the card HANDS
to a creature of yours (:data:`HANDED_ROW`) is an Equipment's activated ability counted
ONCE, as the Equipment comes, at any cost (an ability on another permanent), or one
attack of the creature handed it for a turn, on the counted share of your turns with an
attack. A target player's is read as an opponent's, one board (offer 1 (a),
:data:`TARGET_PLAYER`).
A card's links are summed as the other numbers sum them (``impact.sum_by_ability``:
separate abilities added, the best within one, an ability's exclusive modes each read
as if always chosen). Each part's status is the worst of its sized links': MEASURED on
the limited board for a repeating, unconditional, unnarrowed, priced tap of
creatures alone, and an unconditional "creatures enter tapped" static of creatures
alone; STATED otherwise, KEPT DOWN always, and everything on Brawl and Commander.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    energy,
    gates,
    having,
    how_many,
    legacy,
    own_counts,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.arrivals_impact import arrival_rows, not_removed
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import (
    LIMITED,
    from_turn,
    one_each,
    outcomes_weighed,
    printed_value,
    rated_by_its_stay,
    refill_of,
    stays_as,
    sum_by_ability,
    timed,
    turn_weights,
    turns_out,
)
from mtg_utils._analysis.links.life_impact import as_it_ends, reading, uses
from mtg_utils._analysis.links.noncreature_impact import artifacts_come
from mtg_utils._analysis.links.outcomes import arm_chance
from mtg_utils._analysis.links.taps import (
    ATTACHED,
    ENTERS_TAPPED,
    EVENTS_OWN,
    ITS_ATTACK,
    KEEPS_DOWN,
    STUN,
    TAP,
    WHILE_CONTROLLED,
    X_PAID,
    Rider,
    TapLink,
    card_tap_links,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

# ── words: unsized (a link counted 0) ─────────────────────────────────────────────
#: A tap of your own permanent alone, or an either side's tap on your side (offer 3).
OWN_TAP = "unsized: a permanent of yours tapped (no opposing event)"
#: A tap naming no creature (an artifact, a land: offer 5).
NONCREATURE_TAP = "unsized: a noncreature permanent tapped (the board counts none)"
#: An opponent's lands tapped in your own turn: they untap before that player's turn
#: (CR 502.3). LOW by the instants they can't cast in the rest of yours.
UNTAPS_FIRST = "0: lands tapped in your turn untap before their controller's own"
#: Your own Gates or artifacts tapped for what follows ("tap any number of Gates
#: you control. Draw a card for each"): none is a creature, whose tap is counted here.
#: HIGH by the mana a land gives no more that turn.
NO_CREATURE_PAID = "0: what the price taps is no creature of yours"
#: An Aura's bearer the same card takes control of (a control change no number reads).
STOLEN = "unsized: the creature tapped is taken by the same card"
#: X stun counters, or a count of something.
X_COUNT = "unsized: the stun counters are X or counted"
#: A controller this read cannot place ("enchanted player", a scoped player).
UNREAD_SIDE = "unsized: whose permanents is not read"
#: An "it" the tree names no object for (a parse gap: offer 4).
UNREAD_OBJECT = "unsized: the object tapped is not read"
#: A group of each side's (offer 4: a parse gap, Aurelia's Fury).
SYMMETRIC = "unsized: each side's permanents tapped (a symmetric effect)"
#: Another player decides whether the tap happens.
OPPONENT_DECIDES = "unsized: another player decides whether it happens"
#: A narrowing the board has no share for.
NARROWING_UNREAD = "unsized: a narrowing the board does not read"
#: Opposing noncreature arrivals (offer 7): no input.
NO_ARRIVAL_INPUT = "unsized: opposing noncreature arrivals (no input)"
#: The row an untapped creature of yours tapped for what follows is read by.
OWN_PRICE_ROW = "W3.own_tap"
#: The row a tap handed to a creature of yours is read by (``TapLink.handed``).
HANDED_ROW = "W5.handed_tap"
#: A symmetric "creatures enter tapped": your own part, apart, as a price.
OWN_ENTRY_TAPPED = (
    "stated: creatures of yours that enter tapped, as many as an opponent's: each "
    "gives up its first block and no attack"
)
#: A stun counter or lock with no tap, a skipped step, a group's static.
UNTAPPED_UNREAD = "unsized: whether the permanent is tapped is not recorded"
#: A stun counter on a target that must already be tapped (Cryogen Relic).
TARGET_TAPPED = (
    "unsized: the target must already be tapped (how many opposing creatures are "
    "tapped is not recorded)"
)
#: A lock that holds only under a condition (Winter's Rest: "as long as you control
#: another snow permanent"; Fall from Favor: "unless that player is the monarch"):
#: the full stay is not its figure, and no input says how often the condition holds.
CONDITIONAL_LOCK = "unsized: a lock under a condition (how often it holds is not read)"
#: A tap in an ability the card hands out (an Equipment's creature's).
GRANTED = "unsized: a tap in an ability the card grants (its uses are not read)"

# ── words: stated readings of a sized link ───────────────────────────────────────
#: "Any number" read as one (a floor).
AS_ONE = "stated: any number read as one (a floor)"
#: "Tap X target creatures" at the X the turn's lands leave (``how_many.x_of_the_cost``;
#: an ability's own X at ``costs.X_COST_VALUE``), never more than there are; an X of
#: loyalty as one.
X_TARGETS = "stated: X targets, the mana its turn's lands leave, or fewer there"
X_OF_LOYALTY = "stated: X targets read as one (a floor)"
#: A mixed filter read on creatures alone (a floor).
CREATURES_ALONE = "stated: read on creatures alone (a floor)"
#: A target player's permanents read as an opponent's, one board (offer 1 (a)).
TARGET_PLAYER = "stated: a target player read as an opponent (one board)"
#: A lock "for as long as you control" the card read as one untap step (a floor).
ONE_STEP_FLOOR = "stated: a lock while you control the card read as one step"
#: One read over the card's own turns out after the tap, as an Aura's lock is.
ITS_TURNS_OUT = "stated: a lock while you control the card held for its turns out"
#: Stun counters beside a tap, on creatures tapped already.
STUN_ON_TAPPED = "unsized: stun counters on a creature already tapped: no number"
#: The conservative rule's once; the word names its reason.
COUNTED_ONCE = "stated: counted once"

#: The zero answer of what holds a creature down that the card removes every time
#: (:func:`not_removed`), as a shrink on such a creature has one.
ALREADY_REMOVED = "the same card's removal number removes the creature it locks"

WORDS: tuple[str, ...] = (
    OWN_TAP,
    NONCREATURE_TAP,
    NO_CREATURE_PAID,
    UNTAPS_FIRST,
    STOLEN,
    X_COUNT,
    UNREAD_SIDE,
    UNREAD_OBJECT,
    SYMMETRIC,
    OPPONENT_DECIDES,
    NARROWING_UNREAD,
    NO_ARRIVAL_INPUT,
    OWN_ENTRY_TAPPED,
    UNTAPPED_UNREAD,
    TARGET_TAPPED,
    STUN_ON_TAPPED,
    ALREADY_REMOVED,
    CONDITIONAL_LOCK,
    GRANTED,
    AS_ONE,
    X_TARGETS,
    CREATURES_ALONE,
    TARGET_PLAYER,
    ONE_STEP_FLOOR,
    ITS_TURNS_OUT,
    COUNTED_ONCE,
)

#: ``deaths._narrowing``'s token of a "tapped" target.
TAPPED = "Tapped"

MEASURED = "measured"
STATED = "stated"

_THEIRS = "theirs"
#: The sides this number counts as the opponents': theirs, either side's one
#: permanent (offer 3), a target player's (offer 1), each side's entering ones.
_COUNTED_SIDES: frozenset[str] = frozenset({_THEIRS, "either", "target_player"})


@dataclass(frozen=True)
class LinkTapped:
    """One link's events over a game on one board, per seen copy; ``word``
    why it counts 0 (``""`` where sized), ``kept_word`` why its kept-down part
    alone does; ``own`` creatures of yours tapped as a price (:func:`_own_price`), or
    made to enter tapped beside the opponents'."""

    tapped: float = 0.0
    kept: float = 0.0
    entered: float = 0.0
    own: float = 0.0
    word: str = ""
    kept_word: str = ""
    words: frozenset[str] = frozenset()


def _profile(
    link: TapLink, card: dict, board: Board, holds_on: Callable[[int], float]
) -> tuple[tuple[int, float], ...]:
    """``q(t)``: the link's uses by own turn on the reading the count-once ceiling
    takes (the shared machinery reads the use facts a tap link carries by name), at its
    line's own count where ``board`` reads one; ``holds_on``: the chance a turn its
    reader still takes off them."""
    read = reading(cast("LifeLink", link), card, board)
    profile = uses(read, printed_value(card), board, stays_as(card))
    return own_counts.level(read, profile, own_counts.left_of(link, holds_on))


def _timed(link: TapLink, board: Board) -> bool:
    """``impact.timed`` of the link: a loyalty ability is read under the removal
    number's delivery name for it (``activated``, its ``loyalty`` beside), so a
    minus ability is a one-shot its player times."""
    if link.delivery == "loyalty":
        link = replace(link, delivery="activated")
    return timed(cast("DeathLink", link), board)


def _players(link: TapLink, board: Board) -> int:
    return 1 if link.one_player else board.opponents


def _picks(link: TapLink) -> int:
    if link.x_targets and link.delivery != "loyalty":
        return int(X_COST_VALUE)
    return 1 if link.any_number else max(1, link.count)


def zero_word(card: dict, link: TapLink, board: Board) -> str:
    """Why this number counts ``link`` 0 by its own facts, or ``""``."""
    if link.verb == KEEPS_DOWN:
        if link.already_tapped:
            return STUN_ON_TAPPED
        if link.kept_by == STUN and TAPPED in link.narrowed:
            return "" if link.kept and board.reads(link.narrowed) else TARGET_TAPPED
        if link.kept_by != ATTACHED:
            return UNTAPPED_UNREAD
        if link.stolen:
            return STOLEN
        # an Aura that enchants no creature and taps nothing: the tapped share is
        # of creatures alone
        if not link.creature and not bearer_taps(card):
            return UNTAPPED_UNREAD
        if legacy.A_CONDITION in link.unpriced:
            return CONDITIONAL_LOCK
        if link.side == "yours":
            return OWN_TAP
        return "" if not_removed(card, board) else ALREADY_REMOVED
    if link.granted and not link.handed:
        return GRANTED
    if link.who == "unknown":
        return UNREAD_OBJECT
    if link.stolen:
        return STOLEN
    if link.side == "yours":
        if not is_own_price(link):
            return OWN_TAP
        return "" if link.creature or link.who == "self" else NO_CREATURE_PAID
    if link.side == "each" and link.verb == TAP:
        return SYMMETRIC
    if link.side not in (*_COUNTED_SIDES, "each"):
        return UNREAD_SIDE
    if link.opponent_decides:
        return OPPONENT_DECIDES
    if not link.creature and link.verb == TAP:
        return UNTAPS_FIRST if _lands_in_your_turn(link) else NONCREATURE_TAP
    if not link.creature:
        if link.verb == ENTERS_TAPPED and _artifacts_counted(link, board):
            return ""
        return NO_ARRIVAL_INPUT
    if not board.reads(link.narrowed):
        return NARROWING_UNREAD
    if link.who == "bearer" and not not_removed(card, board):
        return ALREADY_REMOVED
    return ""


def _lands_in_your_turn(link: TapLink) -> bool:
    """Whether a tap is of lands alone and comes in your own turn: a Saga's chapter (CR
    715.3c), or your creatures' combat damage."""
    hits = getattr(link.rate_event, "row", "") == "hits_player"
    return link.types == ("Land",) and (bool(link.chapter) or hits)


def bearer_taps(card: dict) -> list[TapLink]:
    """The card's taps of the creature it is attached to (an Aura lock's tap)."""
    return [
        link
        for link in card_tap_links(card)
        if link.verb == TAP and link.who == "bearer" and not link.stolen
    ]


def _its_own_tap(card: dict, board: Board) -> float:
    """The share of an Aura lock's casts whose creature the card taps itself: all, or
    where the tap asks something the chance the tap's own figure reads: its line's own
    count a cast ("if enchanted creature is red, tap it": Ray of Frost), the counted
    share of the casts ("if there are five or more cards in your graveyard":
    ``gates.share``), the one condition value where nobody counts it."""

    def tapped(link: TapLink) -> float:
        if legacy.A_CONDITION not in link.unpriced:
            return 1.0
        own = own_counts.on(card, link, board).own_use
        casts = sum(share for _turn, share in arrival_rows(card, board))
        if own is not None and own.holds and casts:
            return min(1.0, sum(own.uses) / casts)
        counted = gates.share(link, card, board)
        return board.conditional if counted is None else counted

    return max(map(tapped, bearer_taps(card)), default=0.0)


def bearer_tapped(card: dict, link: TapLink, board: Board) -> float:
    """The share of an Aura lock's casts that hold their creature TAPPED: those where
    the card taps it itself, and of the rest the chance the player finds a tapped
    creature to put it on, as a "target tapped creature" is read
    (``Board.timed_takes`` on ``Board.names``' tapped share; low: a creature that taps
    later is held too). A lock that lets some creatures untap (one with a +1/+1
    counter: ``narrowed``) holds the others' share (LOW: its player picks one it
    holds)."""
    held = board.names(link.narrowed) if board.reads(link.narrowed) else 1.0
    itself, players = _its_own_tap(card, board), _players(link, board)
    found = board.timed_takes(((_THEIRS, players),), board.names((TAPPED,)), 1)
    return held * (itself + (1 - itself) * found)


def link_words(link: TapLink) -> frozenset[str]:
    """The stated readings a sized link carries."""
    out: set[str] = set()
    if link.any_number:
        out.add(AS_ONE)
    if link.x_targets:
        out.add(X_OF_LOYALTY if link.delivery == "loyalty" else X_TARGETS)
    if any(t != "Creature" for t in link.types):
        out.add(CREATURES_ALONE)
    if link.side == "target_player":
        out.add(TARGET_PLAYER)
    if WHILE_CONTROLLED in link.kept_by.split("+"):
        held = any(rider.while_out for rider in link.riders)
        out.add(ITS_TURNS_OUT if held else ONE_STEP_FLOOR)
    if link.verb == TAP:
        # a replacement and a lock read their turns out, never the use machinery's
        # once
        out.update(f"{COUNTED_ONCE}: {why}" for why in link.unpriced)
    return frozenset(out)


#: The word of a rider on a chosen few of the tapped (:attr:`Rider.some`).
ONE_OF_THEM = (
    "stated: ONE of the tapped kept down, at the condition value (LOW: how much energy"
    " pays for is uncounted)"
)


def _rider_on(
    rider: Rider, link: TapLink, card: dict, board: Board, turn: int
) -> float:
    """The untap steps one rider keeps a tapped permanent down for, on own turn
    ``turn``: its steps, or the turns the card stays out after
    it, times the chance of its own condition as the tap is made (``gates.when``: a
    Wizard you control, whose turn it is), any other at the board's one condition value.
    Times the X that turn's lands leave (``how_many.x_of_the_cost``), or times what it
    counts, they are a stack that may be longer than the game: only the untap steps
    still played are kept."""
    steps: Any = rider.steps
    out = "Creature" in str(card.get("type_line"))
    if rider.while_out:
        # of the games that reach the tap's own turn, whose reach its use holds already;
        # the card's own stay, not a made token's (``turns_out``'s)
        there, value = board.reaches[turn], printed_value(card)
        kept = from_turn(turn, board, stays_as(card), wait=1, mana_value=value)
        steps = sum(w for _at, w in kept) / there if there else 0.0
    elif rider.key and rider.key != how_many.SOME:
        there = board.reaches[turn]
        played = [w / there for _at, w in from_turn(turn, board, wait=1) if there]
        many = (
            how_many.x_of_the_cost(card, board, turn, link.card)
            if rider.key == X_PAID
            else how_many.levels_of(rider.key, card, board, turn, out=out, itself=False)
        )
        if many:
            each = (share * math.fsum(played[: steps * n]) for n, share in many)
            steps = math.fsum(each)
    if not rider.conditional:
        return steps
    got = None
    if rider.asks:
        kind, least, another = rider.asks
        gate = gates.Gate(
            kind,
            least,
            when=gates.looked_at(link, kind),
            out=out,
            itself=out and not another,
        )
        there = gates.when(gate, printed_value(card), board, stays_as(card))
        got = None if there is None else there(turn)
    return steps * (board.conditional if got is None else got)


def _tapped(
    link: TapLink,
    card: dict,
    board: Board,
    holds_on: Callable[[int], float],
    riders: tuple[Rider, ...] | None = None,
) -> float:
    """TAPPED over a game (the module docstring's three readings) at the chance its
    condition ``holds_on`` a turn; with ``riders``, the untap steps they keep the tapped
    ones down for. 0 for a use gated on a cast from another zone than the hand."""
    if link.cast_elsewhere:
        return 0.0
    players = _players(link, board)
    named = board.names(link.narrowed)
    picks = _picks(link)

    def taken(most: int) -> float:
        return board.timed_takes(((_THEIRS, players),), named, most)

    held = taken(picks)
    counted = link.own_use is not None and link.own_use.holds
    aimed = counted and own_counts.aimed(card, link)
    if aimed and picks == 1:
        held = 1.0
    if link.who == "group":

        def per(turn: int) -> float:
            return players * board.mean_on(_THEIRS, turn) * named

    elif link.x_targets and how_many.x_of_the_cost(card, board, 1, link.card):

        def per(turn: int) -> float:
            paid = how_many.x_of_the_cost(card, board, turn, link.card)
            return sum(share * taken(int(x)) for x, share in paid if x)

    elif _timed(link, board):

        def per(turn: int) -> float:  # noqa: ARG001
            return held

    else:

        def per(turn: int) -> float:
            there = 1 - board.none_named(_THEIRS, named, players, turn=turn)
            return (1 if aimed else there) * (held if picks > 1 else 1)

    def kept(turn: int) -> float:
        if riders is None:
            return 1.0
        # one of the tapped, where the text says one, or a payment nobody counts
        # chooses how many
        few = 1 / max(1.0, per(turn))
        return sum(
            _rider_on(rider, link, card, board, turn)
            * (few if rider.some or rider.one else 1)
            for rider in riders
        )

    gone = as_it_ends(card, cast("LifeLink", link), board)
    return sum(
        q * holds_on(turn) * per(turn) * kept(turn)
        for turn, q in _profile(link, card, gone, holds_on)
    )


def is_own_price(link: TapLink) -> bool:
    """Whether ``link`` taps UNTAPPED creatures you choose of any kind, or the card
    itself: what asks for an untapped one of yours is paid with it (CR 118.12's "if you
    do", or the instruction that follows). As many of your Gates or artifacts as you
    like are paid with the same way: nobody taps one for nothing."""
    if link.who == "self":
        # the card itself, tapped for what follows ("you may tap him. When you do")
        return link.verb == TAP and link.side == "yours"
    paid = link.any_number if not link.creature else link.narrowed == ("Untapped",)
    return (
        link.verb == TAP
        and link.side == "yours"
        and link.who == "one"
        and not link.granted
        and paid
    )


def _own_price(
    link: TapLink, card: dict, board: Board, holds_on: Callable[[int], float]
) -> float:
    """Creatures of yours tapped as a price over a game (row :data:`OWN_PRICE_ROW`): ONE
    a use, a floor for "one or two" and "any number"; a line that waits for no player
    (an attack, a step) finds one where another creature of yours is there; at the
    chance its condition ``holds_on`` a turn."""
    counted = link.own_use
    # (a use it was paid for, or an offer that was taken, had one to tap)
    found_one = counted is not None and counted.holds
    if found_one and link.delivery != "activated":
        found_one = counted is not None and counted.accepted is not None
    once = found_one or _timed(link, board)
    own = card_body(card) is not None

    def there(turn: int) -> float:
        if once or link.who == "self":
            return 1.0
        found = having.chance("Creature", 1, board, turn, out=own, itself=False)
        return found or 0.0

    gone = as_it_ends(card, cast("LifeLink", link), board)
    turns = _profile(link, card, gone, holds_on)
    return sum(q * holds_on(turn) * there(turn) for turn, q in turns)


def _in_its_attack(holds_on: Callable[[int], float]) -> Callable[[int], float]:
    """The chance ``holds_on`` of a turn with an attack of yours in it: the creature
    handed the tap for a turn is one that attacks where any does."""
    return lambda turn: holds_on(turn) * having.any_attacks(turn)


def link_tapped(card: dict, link: TapLink, board: Board) -> LinkTapped:
    """``link``'s three events over a game on ``board``, per seen copy: 0 with its
    word where the number leaves it unsized (:func:`zero_word`)."""
    link = gates.beside(link, card)
    word = zero_word(card, link, board)
    if word:
        return LinkTapped(word=word)
    link, holds_on = own_counts.by_turn(card, link, board)
    if is_own_price(link):
        paid = _own_price(link, card, board, holds_on)
        mark = str(qp.row(OWN_PRICE_ROW)["mark"])
        return LinkTapped(own=paid, words=frozenset({mark}))
    words = link_words(link)
    if link.handed:
        words |= {str(qp.row(HANDED_ROW)["mark"])}
    if link.handed == ITS_ATTACK:
        holds_on = _in_its_attack(holds_on)
    mana_value, stays = printed_value(card), stays_as(card)
    if link.verb == KEEPS_DOWN and link.kept_by == STUN:
        # a stun counter on a target that is tapped already: no tap of its own
        kept = _tapped(link, card, board, holds_on) * (link.kept or 0)
        return LinkTapped(kept=kept, words=words)
    alone = not_removed(card, board) if link.who == "bearer" else 1.0
    if link.verb == KEEPS_DOWN:
        held = turns_out(mana_value, board, stays, 1) * bearer_tapped(card, link, board)
        return LinkTapped(kept=held * alone, words=words)
    if link.verb == ENTERS_TAPPED and _artifacts_counted(link, board):
        entered = _players(link, board) * sum(
            n * holds_on(t) * artifacts_come("theirs", t)
            for t, n in turn_weights(mana_value, board, stays)
        )
        return LinkTapped(entered=entered, words=words)
    if link.verb == ENTERS_TAPPED:
        entered = (
            _players(link, board)
            * board.arrivals
            * board.names(link.narrowed)
            * sum(n * holds_on(t) for t, n in turn_weights(mana_value, board, stays))
        )
        if link.side == "each":
            ours = entered / _players(link, board)
            words |= {OWN_ENTRY_TAPPED}
            return LinkTapped(entered=entered, own=ours, words=words)
        return LinkTapped(entered=entered, words=words)
    tapped = _tapped(link, card, board, holds_on) * alone
    if (reached := gates.arm_reached(link, card, board)) is not None:
        tapped *= reached
    # an X that is loyalty is no X of mana
    loyal = link.delivery != "spell" and any(r.key == X_PAID for r in link.riders)
    if loyal or (link.kept is None and not link.riders):
        return LinkTapped(tapped=tapped, kept_word=X_COUNT, words=words)
    kept = _tapped(link, card, board, holds_on, link.riders)
    if any(rider.some for rider in link.riders):
        words = words | {ONE_OF_THEM}
    return LinkTapped(tapped=tapped, kept=kept, words=words)


#: The quick pass's status (``families.RANK``): ranked worst of all.
QUICK = "quick pass"


def _lifted(link: TapLink) -> bool:
    """Whether the link's uses are a counted energy curve lifted by a stated share."""
    refill = refill_of(link)
    return bool(refill and refill.counted and energy.lifted(refill.counted))


def link_status(link: TapLink, board: Board, part: str) -> str:
    """MEASURED on the limited board for a repeating, unconditional, unnarrowed,
    priced tap of creatures alone (``part`` ``tapped``) and an unconditional "enter
    tapped" of creatures alone (``entered``); else STATED (KEPT DOWN always)."""
    if part == "own" or link.handed:
        return QUICK
    if board.name != LIMITED.name or part == "kept" or link.conditional:
        return STATED
    if link.narrowed or any(t != "Creature" for t in link.types):
        return STATED
    if part == "entered":
        return MEASURED if link.side == _THEIRS else STATED
    if (
        link.unpriced
        or link.any_number
        or link.x_targets
        or link.side == "target_player"
        or _timed(link, board)
        or _lifted(link)
    ):
        return STATED
    return MEASURED


@dataclass(frozen=True)
class Tapped:
    """A card's count of taps over a game on one board, per seen copy: three parts
    in three units, never added (module docstring)."""

    #: opposing permanents tapped
    tapped: float = 0.0
    #: untap steps an opposing permanent skipped
    kept: float = 0.0
    #: opposing permanents made to enter tapped
    entered: float = 0.0
    #: creatures of yours tapped as a price
    own: float = 0.0
    tapped_status: str = ""
    kept_status: str = ""
    entered_status: str = ""
    own_status: str = ""
    #: the stated readings of the sized links
    words: tuple[str, ...] = ()
    #: (word, verb) of each link, or part, counted 0 with a word
    left: tuple[tuple[str, str], ...] = ()


def _worst(statuses: Iterable[str]) -> str:
    got = set(statuses)
    for worse in (QUICK, STATED):
        if worse in got:
            return worse
    return MEASURED if got else ""


def row_chance(link: TapLink, links: Sequence[TapLink], board: Board) -> float:
    """The chance of the die's row a tap stands in, where another row of the same die
    is among ``links``: the rows are shares of one roll, never each in full (Scion of
    Stygia)."""
    chance = 1.0
    for arm in link.branch:
        rows = [b for k in links for b in k.branch]
        if any(b.group == arm.group and b.arm != arm.arm for b in rows):
            chance *= arm_chance(arm, value=board.conditional)
    return chance


def _second_there(
    parts: list[tuple[float, TapLink]], board: Board
) -> list[tuple[float, TapLink]]:
    """The taps of one use beside each other (``impact.use_value``): one permanent is
    tapped once, and a further target needs a further creature of theirs, at the share
    of turns there is one beside the first (``Board.at_least``). The event's own object
    is no further target: "tap it" on the card's own entering is the card itself (Dragon
    Turtle)."""
    if any(link.acts_on == EVENTS_OWN for _got, link in parts):
        return [max(parts, key=lambda one: one[0])]
    some = board.at_least("theirs", 1)
    out = sorted(one_each(parts), key=lambda one: -one[0])
    return [
        (got * board.at_least("theirs", 1 + at) / some if at and some else got, link)
        for at, (got, link) in enumerate(out)
    ]


def permanents_tapped(card: dict, board: Board) -> Tapped:
    """``card``'s opposing permanents tapped, untap steps kept down and permanents
    made to enter tapped over a game on ``board``, per seen copy (:class:`Tapped`)."""
    links = card_tap_links(card)
    read = [(link, link_tapped(card, link, board)) for link in links]
    totals: dict[str, float] = {}
    statuses: dict[str, str] = {}
    words: set[str] = set()
    for part in ("tapped", "kept", "entered", "own"):
        scored = [(getattr(got, part), rated_by_its_stay(link)) for link, got in read]
        sized = [(value, link) for value, link in scored if value]
        if part == "kept":
            # a row of a die that keeps nothing down is a row still: its chance here
            # (the sum weighs the rows with a figure)
            bare = [link for link in links if not link.kept_by]
            sized = [(v * row_chance(k, bare, board), k) for v, k in sized]
        apart = own_counts.counted_apart(card, sized, board)
        both = outcomes_weighed(apart, board, frozenset(), _second_there, card)
        totals[part] = sum_by_ability(both, event_rate=board.event_rate)
        statuses[part] = _worst(link_status(link, board, part) for _v, link in sized)
    for _link, got in read:
        if got.tapped or got.kept or got.entered or got.own:
            words |= got.words
    left: list[tuple[str, str]] = []
    for link, got in read:
        if got.word:
            left.append((got.word, link.verb))
            continue
        if got.kept_word:
            left.append((got.kept_word, link.verb))
        if link.side == "either" and link.verb == TAP:
            left.append((OWN_TAP, link.verb))
        others = set(link.types) - {"Creature"}
        if (
            link.verb == ENTERS_TAPPED
            and others
            and not _artifacts_counted(link, board)
        ):
            left.append((NO_ARRIVAL_INPUT, link.verb))
    return Tapped(
        tapped=totals["tapped"],
        kept=totals["kept"],
        entered=totals["entered"],
        own=totals["own"],
        tapped_status=statuses["tapped"],
        kept_status=statuses["kept"],
        entered_status=statuses["entered"],
        own_status=statuses["own"],
        words=tuple(sorted(words)),
        left=tuple(dict.fromkeys(left)),
    )


def _artifacts_counted(link: TapLink, board: Board) -> bool:
    """Whether ``link`` is of the opponents' artifacts alone, whose arrivals are counted
    for limited (``noncreature_impact.artifacts_come``)."""
    plain = link.types == ("Artifact",) and not link.narrowed
    return plain and link.side == "theirs" and having.counted_on(board)


def link_value(card: dict, link: TapLink, board: Board) -> tuple[float, str]:
    """One link's number for the coverage row, with its status: a tap's TAPPED,
    a replacement's ENTERED TAPPED, a lock's KEPT DOWN, a price's creatures of yours. A
    tap's kept-down steps stand beside it (:func:`link_parts`)."""
    got = link_tapped(card, link, board)
    part = _main_part(link, got)
    value = getattr(got, part)
    return value, (link_status(link, board, part) if value else "")


def _main_part(link: TapLink, got: LinkTapped) -> str:
    """The part of :class:`Tapped` a link's own number stands in."""
    part = {TAP: "tapped", KEEPS_DOWN: "kept", ENTERS_TAPPED: "entered"}[link.verb]
    return "own" if got.own and not got.entered else part


def link_parts(
    card: dict, link: TapLink, board: Board
) -> tuple[tuple[str, float], ...]:
    """(the part of :class:`Tapped`, its events) of one link: its own number, and beside
    a tap's the untap steps its riders keep the permanent down ("put a stun counter on
    it", "it doesn't untap during its controller's next untap step"), a second effect
    that stands nowhere else."""
    got = link_tapped(card, link, board)
    main = _main_part(link, got)
    kept = (("kept", got.kept),) if main == "tapped" and got.kept else ()
    return ((main, getattr(got, main)), *kept)


__all__ = [
    "ALREADY_REMOVED",
    "AS_ONE",
    "CONDITIONAL_LOCK",
    "COUNTED_ONCE",
    "CREATURES_ALONE",
    "GRANTED",
    "ITS_TURNS_OUT",
    "NARROWING_UNREAD",
    "NONCREATURE_TAP",
    "NO_ARRIVAL_INPUT",
    "NO_CREATURE_PAID",
    "ONE_STEP_FLOOR",
    "OPPONENT_DECIDES",
    "OWN_ENTRY_TAPPED",
    "OWN_TAP",
    "STOLEN",
    "STUN_ON_TAPPED",
    "SYMMETRIC",
    "TARGET_PLAYER",
    "TARGET_TAPPED",
    "UNREAD_OBJECT",
    "UNREAD_SIDE",
    "UNTAPPED_UNREAD",
    "UNTAPS_FIRST",
    "WORDS",
    "X_COUNT",
    "X_TARGETS",
    "LinkTapped",
    "Tapped",
    "bearer_taps",
    "is_own_price",
    "link_parts",
    "link_status",
    "link_tapped",
    "link_value",
    "link_words",
    "permanents_tapped",
    "zero_word",
]
