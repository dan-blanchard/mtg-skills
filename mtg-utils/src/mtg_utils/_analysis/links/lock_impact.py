"""The count of locks: what a card does to opposing creatures' attacks, blocks and
abilities over a game, per seen copy, as EVENTS in four units never added: opposing
creatures KEPT FROM ATTACKING, KEPT FROM BLOCKING, BLANKED (every ability removed),
and the TURNS an attached lock holds. No worth yet.

ADR-0070's amendment "the quick pass: locked and blanked creatures" (the owner's
decision 67: events first, as taps; decision 88: the coordinator's readings, marked
QUICK PASS; each board's own timing, decision 14; a borrowed figure is unsized,
decision 13). It reads the locks family's links (``links.locks``) alone; nothing the
tuner reads reads it.

A creature that can't attack is not declared as an attacker (CR 508.1c); one that
can't block is not declared as a blocker (CR 509.1b); an effect that removes all
abilities applies in layer 6 (CR 613.1f). One lock may count in more than one unit
("can't attack or block": kept from attacking AND kept from blocking): two facts of
one event, as a tap and the untap step it keeps down are two (``tap_impact``), never
added.

``P`` the opponents a use reaches (``Board.opponents``; one where the link names one
player's board), ``nm`` the share of creatures its narrowing names (``Board.names``):

AN ATTACHED LOCK (an Aura's static on its creature) is ONE event a cast, held for a
target (``impact.timed`` reads an Aura's effect on its creature as a one-shot its
player times, as the taps family's Aura tap is read):
``impact.cast_by(mv) x Board.timed_takes((("theirs", P),), nm, 1)``; its TURNS are
the Aura's own turns out after its cast, ``impact.turns_out(mv, wait=1)`` (the taps
family's Aura lock, G231.2). A group's static, a tax and a condition are unsized with
their words.

An either side's lock is counted on the opponents' side and yours is left with
:data:`OWN_LOCK` (the owner's "keep own-target uses": the link keeps both). Each
part's status: STATED on the limited board (a stated reading on its own inputs),
QUICK PASS on Brawl and Commander (stated on carried inputs).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from mtg_utils._analysis.links.impact import (
    LIMITED,
    cast_by,
    printed_value,
    stays_as,
    sum_by_ability,
    turns_out,
)
from mtg_utils._analysis.links.locks import (
    ABILITIES,
    ATTACHED,
    ATTACK,
    BLOCK,
    BOTH,
    STATIC,
    LockLink,
    card_lock_links,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from mtg_utils._analysis.links.impact import Board

# ── words: unsized (a link counted 0) ─────────────────────────────────────────────
OWN_LOCK = "unsized: a creature of yours locked (a downside, apart)"
SYMMETRIC = "unsized: each side's creatures locked (a symmetric effect)"
UNREAD_SIDE = "unsized: whose creatures is not read"
UNREAD_OBJECT = "unsized: the creature locked is not read"
NONCREATURE = "unsized: a noncreature permanent locked"
OPPONENT_DECIDES = "unsized: another player decides whether it happens"
TAX = "unsized: a tax on attacking (the opponent's choice to pay)"
CONDITION = "unsized: a lock under a condition (how often it holds is not read)"
GROUP_STATIC = "unsized: a lasting lock of a group (no reach read)"
BESTOW = "unsized: a creature card's attached lock (bestow)"
STOLEN = "unsized: the creature locked is taken by the same card"
BACK_FACE = "unsized: a lock on a face reached by transforming"
NARROWING_UNREAD = "unsized: a narrowing the board does not read"
BOOSTS_BEARER = "unsized: an attachment that boosts its bearer: read as yours"
ENDS_CREATURE = (
    "unsized: a blank that also ends it being a creature: the removal number's"
)
LANDS_LOCKED = "unsized: a lock on lands, not creatures"

WORDS: tuple[str, ...] = (
    OWN_LOCK,
    SYMMETRIC,
    UNREAD_SIDE,
    UNREAD_OBJECT,
    NONCREATURE,
    OPPONENT_DECIDES,
    TAX,
    CONDITION,
    GROUP_STATIC,
    BESTOW,
    STOLEN,
    BACK_FACE,
    NARROWING_UNREAD,
    BOOSTS_BEARER,
    ENDS_CREATURE,
    LANDS_LOCKED,
)

STATED = "stated"
#: The quick pass's status (``families.RANK``): ranked worst of all.
QUICK = "quick pass"

_THEIRS = "theirs"
#: The sides counted as the opponents': theirs, either side's one creature, a
#: target player's (the taps family's offer 1 (a)).
_COUNTED_SIDES: frozenset[str] = frozenset({_THEIRS, "either", "target_player"})
#: The parts each kind of lock counts in.
_PARTS: dict[str, tuple[str, ...]] = {
    ATTACK: ("attack",),
    BLOCK: ("block",),
    BOTH: ("attack", "block"),
    ABILITIES: ("blanked",),
}


@dataclass(frozen=True)
class LinkLocked:
    """One link's events over a game on one board, per seen copy: ``events`` in
    each of :data:`_PARTS`' units of its kind, ``turns`` an attached lock holds;
    ``word`` why it counts 0 (``""`` where sized)."""

    events: float = 0.0
    turns: float = 0.0
    word: str = ""


def zero_word(card: dict, link: LockLink, board: Board) -> str:
    """Why this number counts ``link`` 0 by its own facts, or ``""``."""
    if link.back_face:
        return BACK_FACE
    if link.who == "unknown":
        return UNREAD_OBJECT
    if link.stolen:
        return STOLEN
    if link.boosts_bearer:
        return BOOSTS_BEARER
    if link.ends_creature:
        return ENDS_CREATURE
    if link.side == "yours":
        return OWN_LOCK
    if link.tax:
        return TAX
    if link.types == ("Land",):
        return LANDS_LOCKED
    if link.side == "each":
        return SYMMETRIC
    if link.side not in _COUNTED_SIDES:
        return UNREAD_SIDE
    if link.opponent_decides:
        return OPPONENT_DECIDES
    if not link.creature:
        return NONCREATURE
    if link.tax:
        return TAX
    if link.condition:
        return CONDITION
    if link.held == STATIC:
        return GROUP_STATIC
    if link.held == ATTACHED and stays_as(card) == "creature":
        return BESTOW
    if not board.reads(link.narrowed):
        return NARROWING_UNREAD
    return ""


def link_locked(card: dict, link: LockLink, board: Board) -> LinkLocked:
    """``link``'s events over a game on ``board``, per seen copy: 0 with its word
    where the number leaves it unsized (:func:`zero_word`)."""
    word = zero_word(card, link, board)
    if word:
        return LinkLocked(word=word)
    mana_value, stays = printed_value(card), stays_as(card)
    players = 1 if link.one_player else board.opponents
    held = board.timed_takes(((_THEIRS, players),), board.names(link.narrowed), 1)
    return LinkLocked(
        events=cast_by(mana_value, board, stays) * held,
        turns=turns_out(mana_value, board, stays, 1),
    )


def link_status(board: Board) -> str:
    """STATED on the limited board, QUICK PASS on Brawl and Commander."""
    return STATED if board.name == LIMITED.name else QUICK


@dataclass(frozen=True)
class Locked:
    """A card's count of locks over a game on one board, per seen copy: four parts
    in four units, never added (module docstring)."""

    #: opposing creatures kept from attacking
    attack: float = 0.0
    #: opposing creatures kept from blocking
    block: float = 0.0
    #: opposing creatures that lost all abilities
    blanked: float = 0.0
    #: turns an attached lock holds an opposing creature
    turns: float = 0.0
    status: str = ""
    #: (word, what) of each link counted 0 with a word, and of a lock's own side
    left: tuple[tuple[str, str], ...] = ()


def _total(sized: Iterable[tuple[float, LockLink]], board: Board) -> float:
    return sum_by_ability(list(sized), event_rate=board.event_rate)


def creatures_locked(card: dict, board: Board) -> Locked:
    """``card``'s opposing creatures kept from attacking, kept from blocking and
    blanked, and the turns its attached locks hold, over a game on ``board``, per
    seen copy (:class:`Locked`)."""
    read = [(link, link_locked(card, link, board)) for link in card_lock_links(card)]
    parts = {
        part: _total(
            (
                (got.events, link)
                for link, got in read
                if got.events and part in _PARTS[link.what]
            ),
            board,
        )
        for part in ("attack", "block", "blanked")
    }
    turns = _total(((got.turns, link) for link, got in read if got.turns), board)
    left: list[tuple[str, str]] = []
    for link, got in read:
        if got.word:
            left.append((got.word, link.what))
        elif link.side == "either":
            left.append((OWN_LOCK, link.what))
    sized = any(got.events for _link, got in read)
    return Locked(
        attack=parts["attack"],
        block=parts["block"],
        blanked=parts["blanked"],
        turns=turns,
        status=link_status(board) if sized else "",
        left=tuple(dict.fromkeys(left)),
    )


def link_value(card: dict, link: LockLink, board: Board) -> tuple[float, str]:
    """One link's number for the coverage row, with its status: its events (an
    attached lock's turns are a second figure of the same link, never its row's)."""
    value = link_locked(card, link, board).events
    return value, (link_status(board) if value else "")


__all__ = [
    "BACK_FACE",
    "BESTOW",
    "BOOSTS_BEARER",
    "CONDITION",
    "ENDS_CREATURE",
    "GROUP_STATIC",
    "LANDS_LOCKED",
    "NARROWING_UNREAD",
    "NONCREATURE",
    "OPPONENT_DECIDES",
    "OWN_LOCK",
    "QUICK",
    "STATED",
    "STOLEN",
    "SYMMETRIC",
    "TAX",
    "UNREAD_OBJECT",
    "UNREAD_SIDE",
    "WORDS",
    "LinkLocked",
    "Locked",
    "creatures_locked",
    "link_locked",
    "link_status",
    "link_value",
    "zero_word",
]
