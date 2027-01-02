"""The count of mills: the cards a card mills over a game, per seen copy, as
EVENTS in two parts never added: cards milled from YOUR library and from the
OPPONENTS' libraries; beside them, as information never added to either, the
cards a target player's mill puts from your own library where you aim it at
yourself. No worth yet.

ADR-0070's amendment "the mill events" (the owner's decision 76: events first,
both sides, as decisions 64 and 67 did for blinks and taps; each board's own
timing, decision 14; a borrowed figure is unsized, decision 13; a part's status
its worst input, decision 25; the coordinator's G255: the plan's eight odd
offers all (a)). It reads the mill family's links (``links.mill``) alone;
nothing the tuner reads reads it.

"For a player to mill a number of cards, that player puts that many cards from
the top of their library into their graveyard" (CR 701.17a). A player can't
mill more cards than their library holds and mills as many as possible (CR
701.17b): this number has NO library cap (G255 (8)). Its worth comes later,
from what reads a graveyard or an empty library: none is counted here.

ONE LINK's uses over a game ``q(t)`` by own turn are the shared machinery's
(``life_impact.uses`` on the reading the count-once ceiling takes,
``life_impact.reading``), as the count of taps reads them: a one-shot's cast
turns, an activated ability's turns out at the board's pooled use rate, a
loyalty ability's own route, a trigger at its event's rate or, on an event no
board reads, once (:data:`COUNTED_ONCE`), a Saga chapter on its chapter's turn,
a trigger on the card's own leaving on the turn it leaves; times the one
condition value ``c`` (``Board.conditional``) for a condition the ability
states, 0 for a use cast from another zone than the hand. ``N`` is the printed
number of cards and ``P`` the opponents a use reaches (``Board.opponents``; one
where the mill names one player):

* YOURS = sum_t q(t) x N x c, for a mill of your library and each player's;
* THEIRS = sum_t q(t) x N x P x c, for a mill of an opponent's library, each
  opponent's and each player's (P = 1 for one player: a target opponent, a
  defending or triggering player; a target player, :data:`TARGET_PLAYER`);
* AIMED AT YOUR OWN = a target player's mill read on your library, one player:
  the THEIRS figure of the same links, information, never added (G255 (5)).

A mill whose cards a later instruction takes from (``MillLink.then_takes``)
counts every card milled; the card taken is the draws or enters family's (G255
(1)). Half a library is read off the library left (:func:`library_left`), a reveal that
stops at a land off the lands a library holds. Unsized, 0 with a word: X, a counted
amount, a replacement, a side the reads cannot place, a mill another player decides, a
mill in an ability the card grants. A card's links are summed as the other
numbers sum them (``impact.sum_by_ability``). Each part's status is the worst
of its sized links': MEASURED on the limited board for a link with no stated
input (no condition, no stated reading, and no input of its uses the life
number's ``input_status`` calls stated); STATED otherwise, and everything on
Brawl and Commander (as the counts of blinks and taps).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import how_many, own_counts, quick_pass
from mtg_utils._analysis.links.body_presence import buried
from mtg_utils._analysis.links.cost_impact import own_count
from mtg_utils._analysis.links.counter_impact import share_that_counters
from mtg_utils._analysis.links.creature_body import GRAVE
from mtg_utils._analysis.links.draw_impact import (
    _arm_share,
    counted_look,
    library_left,
)
from mtg_utils._analysis.links.having import tail
from mtg_utils._analysis.links.impact import (
    LIMITED,
    outcomes_weighed,
    printed_value,
    stays_as,
    sum_by_ability,
)
from mtg_utils._analysis.links.life_impact import input_status, reading, uses
from mtg_utils._analysis.links.mill import (
    DREAD,
    HALF,
    ITSELF,
    POWER,
    THEIR_GRAVE,
    X_AMOUNT,
    MillLink,
    card_mill_links,
)
from mtg_utils._analysis.links.ways import copy_share

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

# ── words: unsized (a link counted 0) ─────────────────────────────────────────────
#: The X the spell or ability was cast or activated with.
X_COUNT = "unsized: X cards milled (the X chosen is not read)"
#: A count of something, a multiple of another amount.
COUNTED_AMOUNT = "unsized: a counted number of cards milled"
#: Half a library, rounded (the library left is not read).
HALF_LIBRARY = "unsized: a part milled of something that is no library"
#: A replacement's mill (G255 (7)): how often the event it replaces comes is
#: not read.
REPLACEMENT = "unsized: a mill that replaces another event (no rate of that event)"
#: A library the shared reads place on neither side.
UNREAD_SIDE = "unsized: whose library is not read"
#: The mill's player is the event's (its object's controller): whose library it
#: is is not read (Mesmeric Orb: every player's permanents untap).
EVENT_PLAYER = "unsized: the mill's player is the event's (whose library is not read)"
#: Another player decides whether the mill happens.
OPPONENT_DECIDES = "unsized: another player decides whether it happens"
#: A mill in an ability the card grants (a static's, a token's, an emblem's): its
#: uses are not read.
GRANTED = "unsized: a mill in an ability the card grants (its uses are not read)"

# ── words: stated readings of a sized link ───────────────────────────────────────
#: Row LR.1: the rest of a look goes to your graveyard.
REST_OF_A_LOOK = "quick pass LR.1: the cards a look does not keep"
#: A target player's mill read as an opponent's, one library (G255 (5)).
TARGET_PLAYER = "stated: a target player read as an opponent (one library)"
#: The conservative rule's once; the word names its reason.
COUNTED_ONCE = "stated: counted once"

#: A counted mill read at the count the card or the board carries (row CM.1).
COUNT_READ = "quick pass: a counted number of cards, at the count carried"
#: Row R2E.G2.c1: the arm of an "Otherwise, mill two cards".
REST_ROW = "R2E.G2.c1"
THE_REST = (
    "quick pass R2E.G2.c1: the arm of an otherwise, as often as its condition fails"
)
COUNT_ROW = "CM.1"
#: Every card in the opponents' graveyards (``body_presence.buried``'s key).
THEIRS_ALL = f"{GRAVE}theirs:all"

WORDS: tuple[str, ...] = (
    COUNT_READ,
    THE_REST,
    X_COUNT,
    COUNTED_AMOUNT,
    HALF_LIBRARY,
    REPLACEMENT,
    UNREAD_SIDE,
    EVENT_PLAYER,
    OPPONENT_DECIDES,
    GRANTED,
    TARGET_PLAYER,
    COUNTED_ONCE,
)

MEASURED = "measured"
STATED = "stated"

#: The sides whose mill reaches your library, and an opponent's.
YOURS: frozenset[str] = frozenset({"yours", "each"})
THEIRS: frozenset[str] = frozenset({"theirs", "each", "target_player"})
#: The delivery of a static's unit (a granted ability's mill).
_STATIC = "static"


@dataclass(frozen=True)
class LinkMilled:
    """One link's cards milled over a game on one board, per seen copy; ``word``
    why it counts 0 (``""`` where sized)."""

    yours: float = 0.0
    theirs: float = 0.0
    aimed: float = 0.0
    word: str = ""
    words: frozenset[str] = frozenset()


def _profile(
    link: MillLink, card: dict, board: Board, holds_on: Callable[[int], float]
) -> tuple[tuple[int, float], ...]:
    """``q(t)``: the link's uses by own turn on the reading the count-once ceiling
    takes (the shared machinery reads the use facts a mill link carries by name), at its
    line's own count where ``board`` reads one; ``holds_on``: the chance a turn its
    reader still takes off them."""
    if _by_life_lost(link):
        # each turn it is out, at the life that turn took (:func:`_amount`)
        link = replace(link, delivery="triggered:phase", step="End", unpriced=())
    read = reading(cast("LifeLink", link), card, board)
    profile = uses(read, printed_value(card), board, stays_as(card))
    return own_counts.level(read, profile, own_counts.left_of(link, holds_on))


def _by_life_lost(link: MillLink) -> bool:
    """Whether a link mills a player as many cards as the life that player just lost
    ("Whenever a player loses life, that player mills that many cards"): the counted
    life an opponent loses on your turn, and you as much on theirs."""
    return (
        link.delivery == "triggered:life_lost"
        and link.repeatable
        and link.side == "each"
        and link.counts == how_many.SOME
    )


def _printed_power(card: dict, link: MillLink) -> int | None:
    """The printed power of the face ``link`` stands on, ``None`` for a star."""
    faces = card.get("card_faces") or [card]
    face = next((f for f in faces if f.get("name") == link.card), card)
    power = str(face.get("power") or "")
    return int(power) if power.isdigit() else None


def _kept(link: MillLink, n: int) -> float:
    """Row LR.1: the cards a look keeps of the ``n`` it looked at, the rest of which go
    to your graveyard: as many as it may, where they are there (row LK.1's chance)."""
    if not link.keeps or not n:
        return 0.0
    if link.keeps_at and link.looks_at and link.keeps_at[0] == link.looks_at[0]:
        return n * link.keeps_at[1] / link.looks_at[1]  # "twice X cards ... X of them"
    most = range(1, min(link.keeps, n) + 1)
    read = [
        got
        for arm in link.keeps_kind
        if (got := _arm_share(arm, link.card)) is not None
    ]
    share = min(1.0, sum(read)) if read else float(not link.keeps_kind)
    return sum(tail(n, share, j) for j in most)


def _part_of(link: MillLink, cards: float) -> float:
    """``link``'s part of a library of ``cards``, rounded as printed."""
    part = cards / (link.parts or 1)
    return float(math.ceil(part) if link.rounds_up else math.floor(part))


def _amount(link: MillLink, card: dict, board: Board, turn: int) -> float:
    """The cards one use on own turn ``turn`` mills: its printed number, a part of the
    library (:func:`library_left`), as many as come up to a card of the kind a reveal
    stops at, or the count it reads (row CM.1): itself one creature, its printed power,
    a graveyard's mean cards that turn (the named player's: one opponent's), your lands
    or creatures."""
    if link.count is not None:
        return link.count - _kept(link, link.count)
    if link.looks_at:
        seen = counted_look(cast("DrawLink", link), card, board, turn) or ()
        return sum((n - _kept(link, n)) * share for n, share in seen)
    if link.parts:
        left = library_left(board, turn)
        first = _part_of(link, left)
        # a copy of the spell takes its part of what the spell left (CR 707.10)
        return first - copy_share(card) * (first - _part_of(link, left - first))
    if link.until:
        # one card in so many of a library is the kind it stops at, the last one shown
        return 1 / ck.off_the_top(link.until)
    row = quick_pass.row(COUNT_ROW)
    if link.counts == ITSELF:
        many = 1.0
    elif link.counts == POWER:
        many = _printed_power(card, link) or 0
    elif link.counts == THEIR_GRAVE:
        many = buried(THEIRS_ALL, board, turn) / board.opponents
    elif link.counts.startswith(GRAVE):
        many = buried(link.counts, board, turn)
    elif link.counts.startswith(how_many.NEW):
        key = how_many.THEIR_LOSS if _by_life_lost(link) else link.counts
        spread = how_many.levels(key, board, turn, out=False, itself=False)
        many = sum(n * share for n, share in spread)
    else:
        many = own_count(link.counts, board, turn, card)
    return many * quick_pass.factor(row)


def zero_word(card: dict, link: MillLink, board: Board) -> str:
    """Why this number counts ``link`` 0 by its own facts, or ``""``."""
    if link.replacement:
        return REPLACEMENT
    if link.delivery == _STATIC or link.granted:
        return GRANTED
    if link.event_player:
        return EVENT_PLAYER
    if not link.side:
        return UNREAD_SIDE
    if link.opponent_decides:
        return OPPONENT_DECIDES
    if link.looks_at and counted_look(cast("DrawLink", link), card, board, 1):
        return ""
    if link.how_many == X_AMOUNT:
        return X_COUNT
    if link.how_many == HALF and not link.parts:
        return HALF_LIBRARY
    if link.parts or link.until:
        return ""
    if link.count is None and (
        not link.counts or (link.counts == POWER and _printed_power(card, link) is None)
    ):
        return COUNTED_AMOUNT
    return ""


def link_words(link: MillLink) -> frozenset[str]:
    """The stated readings a sized link carries."""
    out: set[str] = set()
    if link.side == "target_player":
        out.add(TARGET_PLAYER)
    if not _by_life_lost(link):
        out.update(f"{COUNTED_ONCE}: {why}" for why in link.unpriced)
    if link.count is None:
        out.add(COUNT_READ)
    if link.keeps:
        out.add(REST_OF_A_LOOK)
    if link.otherwise is not None:
        out.add(THE_REST)
    return frozenset(out)


#: The outcomes the number weighs: the arms of one "instead" are shares of its uses.
_WEIGHED = frozenset({"instead"})
_LEFT = ("instead", "rest")


def _takes_its_place(one: MillLink, link: MillLink) -> bool:
    """Whether ``one`` is what happens instead of ``link``."""
    rest = {arm.group for arm in link.branch if (arm.kind, arm.arm) == _LEFT}
    return any(arm.arm == "taken" and arm.group in rest for arm in one.branch)


def _the_rest(link: MillLink, card: dict, board: Board, turn: int) -> float:
    """Row R2E.G2.c1: how often the arm of an "Otherwise" is the one that happens on own
    turn ``turn``: the rest of its condition's counted chance (``how_many.levels_of``:
    two such cards in your graveyard), of the one condition value where nobody counts
    it. The arm an "instead" leaves ("mills three cards. If five or more mana was spent
    to cast that spell, that player mills ten cards instead"): the uses the other arm
    does not take, where the number reads that arm at all. 1 for any other mill."""
    if link.otherwise is None:
        others = [
            one
            for one in card_mill_links(card)
            if _takes_its_place(one, link) and not zero_word(card, one, board)
        ]
        return 1.0 - sum(
            own_counts.by_turn(card, one, board)[1](turn) for one in others
        )
    kind, least, _others = link.otherwise
    held = (
        how_many.levels_of(kind, card, board, turn, out=False, itself=False)
        if kind
        else ()
    )
    met = sum(share for n, share in held if n >= least) if held else board.conditional
    return (1 - met) * quick_pass.factor(quick_pass.row(REST_ROW))


def over_a_game(
    card: dict, link: MillLink, board: Board, of: Callable[[float], float]
) -> float:
    """What ``of`` says of the cards one use of ``link`` mills off ONE library, over the
    uses of a game on ``board``, per seen copy: the cards themselves, or how often a
    trigger that waits for them goes off (:mod:`fed`); 0 where the number leaves the
    link unsized."""
    if zero_word(card, link, board):
        return 0.0
    link, holds_on = own_counts.by_turn(card, link, board)
    if link.cast_elsewhere:
        return 0.0
    each = sum(
        count
        * holds_on(turn)
        * of(_amount(link, card, board, turn))
        * _the_rest(link, card, board, turn)
        for turn, count in _profile(link, card, board, holds_on)
    )
    if link.verb == DREAD and link.side in THEIRS:
        # the countered spell's controller's: only where one is countered
        each *= share_that_counters(card, link.unit, board)
    return each


def libraries(link: MillLink, board: Board, whose: str = "") -> int:
    """How many libraries one use of ``link`` mills: yours and each opponent's it
    reaches, or those of ``whose`` side alone (``yours``, ``theirs``)."""
    players = 1 if link.one_player else board.opponents
    mine = link.side in YOURS and whose != "theirs"
    return mine + (players if link.side in THEIRS and whose != "yours" else 0)


def link_milled(card: dict, link: MillLink, board: Board) -> LinkMilled:
    """``link``'s cards milled over a game on ``board``, per seen copy, each part
    (the module docstring): 0 with its word where the number leaves it unsized
    (:func:`zero_word`)."""
    word = zero_word(card, link, board)
    if word:
        return LinkMilled(word=word)
    each = over_a_game(card, link, board, lambda cards: cards)
    return LinkMilled(
        yours=each if link.side in YOURS else 0.0,
        theirs=each * libraries(link, board, "theirs"),
        aimed=each if link.side == "target_player" else 0.0,
        words=link_words(link),
    )


def link_status(link: MillLink, card: dict, board: Board) -> str:
    """MEASURED on the limited board for a link with no stated input: no
    condition, no stated reading (:func:`link_words`), no input of its uses the
    life number's ``input_status`` calls stated; else STATED; a counted amount is the
    quick pass's (row CM.1), as is the arm of an "otherwise" (row R2E.G2.c1)."""
    if link.count is None or link.keeps or link.otherwise is not None:
        return QUICK
    if board.name != LIMITED.name or link.conditional or link_words(link):
        return STATED
    noted: list[str] = []
    read = reading(cast("LifeLink", link), card, board)
    note = own_counts.told(read, noted.append)
    uses(read, printed_value(card), board, stays_as(card), note=note)
    if any(input_status(name, board) == STATED for name in noted):
        return STATED
    return MEASURED


@dataclass(frozen=True)
class Milled:
    """A card's cards milled over a game on one board, per seen copy: YOURS and
    THEIRS never added; AIMED, a target player's mill read on your own library,
    information never added to either (module docstring)."""

    #: cards milled from your library
    yours: float = 0.0
    #: cards milled from the opponents' libraries
    theirs: float = 0.0
    #: a target player's mill aimed at your own library (information)
    aimed: float = 0.0
    yours_status: str = ""
    theirs_status: str = ""
    aimed_status: str = ""
    #: the stated readings of the sized links
    words: tuple[str, ...] = ()
    #: (word, side) of each link counted 0 with a word
    left: tuple[tuple[str, str], ...] = ()


#: The quick pass's status (``families.RANK``): ranked worst of all.
QUICK = "quick pass"


def _worst(statuses: Iterable[str]) -> str:
    got = set(statuses)
    for worse in (QUICK, STATED):
        if worse in got:
            return worse
    return MEASURED if got else ""


def cards_milled(card: dict, board: Board) -> Milled:
    """``card``'s cards milled from your library and from the opponents', and a
    target player's mill aimed at your own, over a game on ``board``, per seen
    copy (:class:`Milled`)."""
    read = [(link, link_milled(card, link, board)) for link in card_mill_links(card)]
    totals: dict[str, float] = {}
    statuses: dict[str, str] = {}
    for part in ("yours", "theirs", "aimed"):
        sized = [(getattr(got, part), link) for link, got in read if getattr(got, part)]
        apart = own_counts.counted_apart(card, sized, board)
        totals[part] = sum_by_ability(
            outcomes_weighed(apart, board, _WEIGHED, card=card),
            event_rate=board.event_rate,
        )
        statuses[part] = _worst(link_status(link, card, board) for _v, link in sized)
    words = {word for _link, got in read for word in got.words}
    left = [(got.word, link.side) for link, got in read if got.word]
    return Milled(
        yours=totals["yours"],
        theirs=totals["theirs"],
        aimed=totals["aimed"],
        yours_status=statuses["yours"],
        theirs_status=statuses["theirs"],
        aimed_status=statuses["aimed"],
        words=tuple(sorted(words)),
        left=tuple(dict.fromkeys(left)),
    )


def link_value(card: dict, link: MillLink, board: Board) -> tuple[float, str]:
    """One link's number for the coverage row, with its status: the larger of its
    two parts (cards milled from your library, from the opponents'), never their
    sum (the life and cost numbers' rule for a link's parts); 0 where unsized."""
    got = link_milled(card, link, board)
    value = max(got.yours, got.theirs)
    return value, (link_status(link, card, board) if value else "")


__all__ = [
    "COUNTED_AMOUNT",
    "COUNTED_ONCE",
    "EVENT_PLAYER",
    "GRANTED",
    "HALF_LIBRARY",
    "OPPONENT_DECIDES",
    "REPLACEMENT",
    "TARGET_PLAYER",
    "UNREAD_SIDE",
    "WORDS",
    "X_COUNT",
    "LinkMilled",
    "Milled",
    "cards_milled",
    "link_milled",
    "link_status",
    "link_value",
    "link_words",
    "zero_word",
]
