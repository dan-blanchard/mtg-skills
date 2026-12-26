"""The count of blinks: how many times a card re-enters a permanent of yours over a
game, per seen copy, in EVENTS (permanents of yours re-entered); and, apart, how many
times a card returns itself to your hand for a re-use. No worth yet.

ADR-0070's amendment "the count of blinks" (the owner's decision 64; the
coordinator's G225). A SIBLING of the removal number (``impact.impact``) over the same
leave links (``deaths.card_leave_links``), as the count of noncreature removals is: it
never changes ``impact.counted_links`` or ``impact.impact`` (their defaults read as
before), and nothing the tuner reads reads it.

A blink exiles a permanent and returns it: it comes back a new object (CR 400.7: "An
object that moves from one zone to another becomes a new object with no memory of,
or relation to, its previous existence"), so its enters abilities trigger again (CR
603.6a). The return's timing does not change the count: now, at the next end step (a
delayed trigger, CR 603.7a) or at your next upkeep is one re-entry a use.

THE LINKS it reads (:func:`reads_link`), by their facts alone:

* A BLINK (``labels.blinks``: ``back`` ``blink``, an effect, not returned as another
  face, not an ultimate, returned to its owner or, for a permanent of yours, to you;
  never an opponent's permanent kept under your control, ``deaths.kept_by_you``,
  which is removal) of a permanent of yours (``whose`` ``yours``), of the card itself
  (``self``) or of either side's (``either``), no cleanup of the card's own tokens.
  ``yours`` and ``self`` give :attr:`Reentered.yours`; ``either`` gives
  :attr:`Reentered.aimed`, what the card could re-enter of yours if aimed at your own,
  an ALTERNATIVE never added to ``yours`` (the owner's "keep own-target uses"; G225
  (1)); on the opponents' side it is counted at 0 with :data:`TEMPO` (an opponent's
  permanent returned: tempo, no number, G122).
* A RE-USE: the card returns ITSELF to your hand by an effect (``whose`` ``self``,
  ``to`` ``hand``) that the removal number does not count (``creature`` false). It
  comes back only by being cast again (CR 601.2), not put onto the battlefield, so it
  is no re-entry: :attr:`Reentered.reuse`, a unit of its own, never added to
  ``yours`` (G225 (5)).

ONE LINK (:func:`link_events`) is the removal number's reading on your side,
``impact.card_link_impact(card, link, board, "yours")``: its uses over the game
(``impact.uses_by_turn``: the card's arrival, the game's length, its own stay; every
turn out only where the conservative rule holds nothing back, else once, counting
once a ceiling) times what one use takes (``impact.per_use``: a use its player times
is held for a creature of yours, ``Board.timed_takes``; any other reads the spread of
your creature counts by turn, ``Board.none_named``) times its condition's value. Its
facts change it so:

* the card itself (``whose`` ``self``): one re-entry a use, the removal number's
  "the card leaves once" lifted (``leaves_once=False``; G225 (3)); a re-use keeps the
  cap (a card that goes to your hand ends its stay);
* "any number" of yours: read as one, a floor (:data:`AS_ONE`; G225 (4));
* a "permanent" or a "nonland permanent" of yours: read on your creatures alone, a
  floor (:data:`NONCREATURE_FLOOR`); a link that names no creature reads 0 with
  :data:`NONCREATURE_UNREAD`;
* a link the conservative rule holds back (``DeathLink.unpriced``): the shared
  machinery's once, stated, with :data:`COUNTED_ONCE` naming why (G225 (2)).

A card's links are summed as the removal number sums them: each ability's weighed
exclusive outcomes taken together (``impact.outcomes_weighed``), separate abilities
added, the best within one, the best face (``impact.sum_by_ability``). Each part's
status is the worst of its links' (:func:`link_status`): MEASURED on the limited board
for an untimed, unconditional, unheld link that names creatures alone, of a fixed
number; STATED otherwise and on Brawl and Commander (own timing; no worth, so
nothing is carried).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import gates
from mtg_utils._analysis.links.deaths import (
    card_leave_links,
    kept_by_you,
    leave_arms_read,
)
from mtg_utils._analysis.links.impact import (
    LIMITED,
    arms_held,
    card_link_impact,
    outcomes_weighed,
    side_share,
    sum_by_ability,
    timed,
)
from mtg_utils._analysis.links.labels import blinks

if TYPE_CHECKING:
    from collections.abc import Iterable

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board, Side

# ── words ──────────────────────────────────────────────────────────────────────
#: An either-side blink's opponents' side (G225 (1)).
TEMPO = "unsized: an opponent's permanent blinked: tempo, no number (G122)"
#: A link this number reads on the other side only (a blink or re-use of yours, asked
#: for on the opponents' side): nothing happens on this side; what the other side's
#: row says (a figure, or the word it is unsized by) is the link's reading.
OTHER_SIDE = "read on the other side by the count of blinks: nothing on this side"
#: A blink whose link names no creature of yours (G225's floor, none read).
NONCREATURE_UNREAD = (
    "unsized: a noncreature permanent of yours the board does not count"
)
#: A blink of "a permanent" or "a nonland permanent": your creatures alone are read.
NONCREATURE_FLOOR = "stated: read on your creatures alone (a floor)"
#: "Any number" of yours, read as one (G225 (4)).
AS_ONE = "stated: any number of yours read as one (a floor)"
#: The conservative rule's once (G225 (2)); the word names its reason.
COUNTED_ONCE = "stated: counted once"
#: Every word the number gives.
WORDS: tuple[str, ...] = (
    TEMPO,
    OTHER_SIDE,
    NONCREATURE_UNREAD,
    NONCREATURE_FLOOR,
    AS_ONE,
    COUNTED_ONCE,
)

MEASURED = "measured"
STATED = "stated"

#: Whose permanent a blink of yours re-enters, and an either side's.
_YOURS: frozenset[str] = frozenset({"self", "yours"})
_EITHER = "either"


def is_blink(link: DeathLink) -> bool:
    """A blink this number reads (``labels.blinks``) of the card itself, a
    permanent of yours or either side's, no cleanup of the card's own tokens."""
    return (
        blinks(link)
        and link.whose in (*_YOURS, _EITHER)
        and link.role == "effect"
        and not link.tokens_only
    )


def is_reuse(link: DeathLink) -> bool:
    """The card returning itself to your hand by an effect, a link the removal
    number does not count (``creature`` false)."""
    return (
        link.whose == "self"
        and link.to == "hand"
        and link.role == "effect"
        and not link.creature
        and not link.transformed
    )


def reads_link(link: DeathLink, side: Side) -> bool:
    """Whether ``link`` is one this number counts on ``side``: on yours a blink or a
    re-use; on theirs an either-side blink (counted 0, :data:`TEMPO`), but for one that
    never gives an opponent's back (``deaths.kept_by_you``: the removal number's)."""
    if side == "yours":
        return is_blink(link) or is_reuse(link)
    return is_blink(link) and link.whose == _EITHER and not kept_by_you(link)


def counted_links(card: dict, side: Side) -> list[DeathLink]:
    """The card's links this number counts on ``side``, in the built order, the
    removal number's held arms held here too (``impact.arms_held``)."""
    built = [
        link
        for link in card_leave_links(card, side_share(side))
        if reads_link(link, side)
    ]
    return list(arms_held(built, leave_arms_read(card)))


def zero_word(link: DeathLink, _board: Board) -> str:
    """Why this number counts ``link`` 0 by its own facts, or ``""``: either side's
    blink on the opponents' side (:data:`TEMPO`), a link that names no creature of
    yours (:data:`NONCREATURE_UNREAD`)."""
    if link.whose == _EITHER and not kept_by_you(link):
        return TEMPO
    if _names_no_creature(link):
        return NONCREATURE_UNREAD
    return ""


def _names_no_creature(link: DeathLink) -> bool:
    """A blink of another permanent of yours whose link names no creature."""
    return is_blink(link) and link.whose != "self" and not link.creature


def link_words(link: DeathLink) -> frozenset[str]:
    """The stated readings a sized link carries (G225 (2), (4); the floor)."""
    out: set[str] = set()
    if link.any_number:
        out.add(AS_ONE)
    if link.whose != "self" and any(t != "Creature" for t in link.types):
        out.add(NONCREATURE_FLOOR)
    out.update(f"{COUNTED_ONCE}: {why}" for why in link.unpriced)
    return frozenset(out)


def link_status(link: DeathLink, board: Board) -> str:
    """MEASURED on the limited board for a link with no stated input (untimed, no
    unread condition or limit, no condition, a fixed number, creatures alone),
    else STATED."""
    if (
        board.name == LIMITED.name
        and not timed(link, board)
        and not link.unpriced
        and not link.conditional
        and not link.any_number
        and all(t == "Creature" for t in link.types)
    ):
        return MEASURED
    return STATED


def link_events(card: dict, link: DeathLink, board: Board, side: Side) -> float:
    """``link``'s re-entries (or, for a re-use, returns to hand) over a game on
    ``side``, per seen copy: 0 on the opponents' side and where the link names no
    creature of yours; else the removal number's reading on your side
    (``impact.card_link_impact``), a blink of the card itself not capped at once, its
    return to hand under a condition the line states at that condition's counted share
    (``gates.settled``), else at the condition value; one that waits for a kind of
    creature to enter comes when that is counted to (``how_often``), in the uses
    themselves."""
    if side != "yours" or _names_no_creature(link):
        return 0.0
    held = 1.0
    if is_reuse(link) and link.whose == "self" and link.conditional:
        held = board.conditional if link.held_share is None else link.held_share
    return held * card_link_impact(
        card,
        link,
        board,
        "yours",
        leaves_once=not (is_blink(link) and link.whose == "self"),
    )


@dataclass(frozen=True)
class Reentered:
    """A card's count of blinks over a game on one board, per seen copy: three
    parts in two units, never added (module docstring)."""

    #: permanents of yours re-entered (blinks of yours and of the card itself)
    yours: float = 0.0
    #: permanents of yours an either-side blink could re-enter, aimed at your own
    aimed: float = 0.0
    #: the card back in your hand for a re-use (its own unit)
    reuse: float = 0.0
    yours_status: str = ""
    aimed_status: str = ""
    reuse_status: str = ""
    #: the stated readings of the sized links
    words: tuple[str, ...] = ()
    #: (word, verb) of each link counted 0 with a word
    left: tuple[tuple[str, str], ...] = ()


def _part(
    card: dict, links: list[DeathLink], board: Board
) -> tuple[float, str, frozenset[str]]:
    links = [gates.settled(link, card, board) for link in links]
    scored = [(link_events(card, link, board, "yours"), link) for link in links]
    if not scored:
        return 0.0, "", frozenset()
    total = sum_by_ability(
        outcomes_weighed(scored, board, card=card), event_rate=board.event_rate
    )
    sized = [link for got, link in scored if got]
    status = _worst(link_status(link, board) for link in sized)
    words = frozenset().union(*(link_words(link) for link in sized))
    return total, status, words


#: The quick pass's status (``families.RANK``): ranked worst of all.
QUICK = "quick pass"


def _worst(statuses: Iterable[str]) -> str:
    got = set(statuses)
    for worse in (QUICK, STATED):
        if worse in got:
            return worse
    return MEASURED if got else ""


def permanents_reentered(card: dict, board: Board) -> Reentered:
    """``card``'s permanents of yours re-entered over a game on ``board``, per seen
    copy, and its returns to your hand for a re-use (:class:`Reentered`)."""
    mine = counted_links(card, "yours")
    yours, ys, yw = _part(
        card,
        [link for link in mine if is_blink(link) and link.whose in _YOURS],
        board,
    )
    aimed, ast, aw = _part(
        card, [link for link in mine if is_blink(link) and link.whose == _EITHER], board
    )
    reuse, rs, rw = _part(card, [link for link in mine if is_reuse(link)], board)
    left = [
        (word, link.verb)
        for side in ("yours", "theirs")
        for link in counted_links(card, side)
        if (word := zero_word(link, board)) and (side == "theirs" or word != TEMPO)
    ]
    return Reentered(
        yours=yours,
        aimed=aimed,
        reuse=reuse,
        yours_status=ys,
        aimed_status=ast,
        reuse_status=rs,
        words=tuple(sorted(yw | aw | rw)),
        left=tuple(dict.fromkeys(left)),
    )


__all__ = [
    "AS_ONE",
    "COUNTED_ONCE",
    "NONCREATURE_FLOOR",
    "NONCREATURE_UNREAD",
    "TEMPO",
    "WORDS",
    "Reentered",
    "counted_links",
    "is_blink",
    "is_reuse",
    "link_events",
    "link_status",
    "link_words",
    "permanents_reentered",
    "reads_link",
    "zero_word",
]
