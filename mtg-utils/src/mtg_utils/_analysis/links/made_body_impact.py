"""Bodies a card's text makes that are no token, as POINTS OF WIN CHANCE (ADR-0070's
amendment "the quick pass: bodies no number read"; the owner's decisions 74, 75 and
88, the coordinator's readings under them).

THE LINKS are ``bodies.MadeBodyLink``'s (:func:`bodies.card_made_body_links`): a land
of yours an earthbend animates for good (CR 701.66a: "a 0/0 land creature with haste
in addition to its other types. Put N +1/+1 counters on it"), and a card put onto the
battlefield as a face-down 2/2 creature (manifest CR 701.40a, manifest dread CR
701.62a, cloak CR 701.58a; CR 708.2a). The token count (``impact.bodies``) counts
tokens only and reads none of them; neither does any lane, need page or swap.

THE READING (QUICK PASS, one row a kind in ``data/quick_pass.json``): the body is read
as one more creature of its KIND (``data/body_presence.json``' ``kinds.yours``, route
B, the arrivals number's :func:`arrivals_impact.stock`: the rent a creature of the
kind arriving at the end of own turn ``t`` collects over its kind's stay, tokens in
the measured population), its band by its power plus toughness (an earthbend's
``0 + N`` twice; the face-down body's 2/2 from the row, the rule's), the row's kind
(no flying, no reach). A one-shot its player times (a spell, or a trigger on the
card's own entering or cast, not from the graveyard) arrives with the card:
``sum_a A(a) r_k(a)`` (:func:`arrivals_impact.arrival_rows`, the board's own
arrival), times the bodies a use makes and the link's chance
(``life_impact.chance``: the delivered share, the one condition value for a
condition or another player's decision). On Brawl and Commander own timing,
carried worth (the owner's decision 14): the board's arrival, limited's rents.

Read HIGH where the body is a land that taps for mana (it attacks less) and LOW where
it has haste (an earthbend's: not read, as the body presence leaves haste), ward
(cloak's {2}: the ward number's, not read) or a face-up side (a manifested creature
card turned up: unread). Any other made body (a repeating or later maker, a counted
or X earthbend or count; a face-down body that may be the other player's, made of
permanents already on the battlefield, or made by a spell with {X} in its cost) reads
0 with its word (:data:`WORDS`), unsized. This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.arrivals_impact import arrival_rows, stock
from mtg_utils._analysis.links.bodies import (
    EARTHBEND,
    FACE_DOWN,
    MadeBodyLink,
    card_made_body_links,
)
from mtg_utils._analysis.links.life_impact import chance

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

#: The words the rows read (``quick_pass.json``' ``word``): a made body read as one
#: more creature of its kind.
EARTHBEND_BODY = "an earthbend's land creature: one more creature of its band"
FACE_DOWN_BODY = "a face-down 2/2: one more creature of its band"

#: Why a made-body link reads 0 (unsized, not covered).
LATER = (
    "a body made later than the card's arrival, or by a trigger whose own arrival the"
    " card's own-moment read does not take (a repeating, combat, leaving or"
    " graveyard trigger, an activation; an enters trigger that names other cards, a"
    " door's unlock): its turns unread"
)
COUNTED = "an X or counted number of bodies or counters: unread"
OTHER_PLAYER = (
    "a face-down body under another player's control or a target player's: its side"
    " unread"
)
RECIPIENT_UNREAD = (
    "a face-down body made with a spell's counter or a permanent's removal: the body"
    " may be the other player's, who makes it is not on the tree"
)
NO_NEW_BODY = (
    "a face-down body made of permanents already on the battlefield: no new body is"
    " gained, unread"
)
WORDS = (LATER, COUNTED, OTHER_PLAYER, RECIPIENT_UNREAD, NO_NEW_BODY)

#: The row of each kind (``data/quick_pass.json``).
ROWS: dict[str, str] = {EARTHBEND: "A5.1", FACE_DOWN: "A5.2"}

#: The status of every reading here.
QUICK = qp.QUICK


@dataclass(frozen=True)
class Made:
    """A card's made bodies: ``value`` in points of win chance per seen copy, its
    ``status`` (quick pass, ``""`` for none), the rows it read and the words of the
    links it left at 0."""

    value: float = 0.0
    status: str = ""
    rows: tuple[str, ...] = ()
    left: tuple[str, ...] = ()


@functools.cache
def _row(row_id: str) -> Mapping[str, Any]:
    return next(r for r in qp.table()["rows"] if r["id"] == row_id)


def row_of(link: MadeBodyLink) -> Mapping[str, Any]:
    """The table's row for the link's kind."""
    return _row(ROWS[link.kind])


def at_arrival(link: MadeBodyLink) -> bool:
    """Whether a one-shot is used as its card arrives, by its player's timing: a
    spell, or a trigger on the card's own entering or cast, not from the graveyard
    (``arrivals_impact``'s rule). No played or legal card's made body sits on a back
    face or on its own leaving, so neither is guarded here (the links still carry
    ``back_face`` and ``own_death`` as facts)."""
    return (
        link.delivery == "spell"
        or (link.own_moment and link.delivery.startswith("triggered"))
    ) and not link.graveyard


def size(link: MadeBodyLink) -> int | None:
    """The body's power plus toughness: an earthbend's printed 0/0 plus its N
    counters on each; the face-down body's, the row's (CR 708.2a); ``None`` where
    the counters are X or counted."""
    if link.kind == EARTHBEND:
        if link.counters is None:
            return None
        return link.base + link.counters + link.counters
    body = row_of(link)["body"]
    return int(body["power"]) + int(body["toughness"])


def zero_word(_card: dict, link: MadeBodyLink, _board: Board) -> str:
    """Why this number reads ``link`` 0 by its own facts, or ``""``."""
    if link.other_player:
        return OTHER_PLAYER
    if link.recipient_unread:
        return RECIPIENT_UNREAD
    if link.from_battlefield:
        return NO_NEW_BODY
    if link.delayed or not at_arrival(link):
        return LATER
    if link.count is None or size(link) is None:
        return COUNTED
    return ""


def kind_of(link: MadeBodyLink) -> str:
    """The body file's kind: the row's kind by the body's band."""
    body_size = size(link)
    if body_size is None:
        raise ValueError(link)
    return f"{row_of(link)['body']['kind']} {bp.band(body_size)}"


def link_value(card: dict, link: MadeBodyLink, board: Board) -> float:
    """One link's points of win chance per seen copy: ``n * chance * sum_a A(a)
    r_k(a)``; 0 where :func:`zero_word` names a word."""
    if zero_word(card, link, board):
        return 0.0
    kind = kind_of(link)
    worth = sum(share * stock(kind, turn) for turn, share in arrival_rows(card, board))
    return (link.count or 0) * chance(cast("LifeLink", link)) * worth


def made_bodies(card: dict, board: Board) -> Made:
    """The card's made bodies over a game, per seen copy (points of win chance): each
    link's :func:`link_value`, added (each is a body of its own)."""
    value, rows, left = 0.0, [], []
    for link in card_made_body_links(card):
        word = zero_word(card, link, board)
        if word:
            left.append(word)
            continue
        value += link_value(card, link, board)
        rows.append(ROWS[link.kind])
    return Made(
        value=value,
        status=QUICK if rows else "",
        rows=tuple(dict.fromkeys(rows)),
        left=tuple(dict.fromkeys(left)),
    )
