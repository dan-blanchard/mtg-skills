"""What a card's creature tokens are worth, in POINTS OF WIN CHANCE per seen copy
(ADR-0070's amendment "a made token has a size, and what it can do"; the coordinator's
G576): the tokens the count counts (``impact.bodies``, unmoved), each at its body.

THE BODY (row ``TK.1``): a token made on own turn ``t`` is worth the rents of a creature
card's body of its size, keywords and evasion (``body_presence.rents_on``) over the
turns it is out (``impact.from_turn``, a made token's own stay), each use at the turn
and the chance the count gives it (``impact.body_worth`` with a price). A copy of a
permanent chosen on the battlefield (row ``TK.2``) is an average creature of yours that
turn. A token its own ability takes away the same turn (mobilize) is worth its attack,
half a round; one that enters tapped loses its first block (row B5.2). ITS OWN ONE-TURN
BOOST (row ``TK.3``): a use of an activated one at the measured
rate of the abilities of its kind, whose sources gave up their attack for it too (M-T2's
cell), from the turn after it is made (CR 302.6); a triggered one at its event's counted
rate; half a round each, as a card's (``ability_boost_impact``). The two are parts,
added.

The count's own rule stays: the best of the card's links, never a sum. This module holds
no number but 0 and 1.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import token_counts
from mtg_utils._analysis.links.ability_boost_impact import (
    _cell,
    _gain,
    ability_boost_rates,
)
from mtg_utils._analysis.links.answers import NO_SIZE
from mtg_utils._analysis.links.bodies import body_arms_read
from mtg_utils._analysis.links.protection_impact import _on_cell
from mtg_utils._analysis.links.token_bodies import (
    AVERAGE,
    PRINTED,
    TokenBodyLink,
    card_token_body_links,
)

if TYPE_CHECKING:
    from mtg_utils._analysis.links.bodies import BodyLink
    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.creature_body import CreatureBody
    from mtg_utils._analysis.links.impact import Board

SIZE_ROW, COPY_ROW, ABILITY_ROW = "TK.1", "TK.2", "TK.3"
#: One use for an uncounted repeating condition; one token for an uncounted number.
ONCE_ROW, ONE_ROW = "TK.4", "TK.5"
#: The words the rows read (``quick_pass.json``' ``word``).
SIZED = "a creature token's body: the rents of a card's body of its size"
COPIED = "a token copying a chosen permanent: an average creature of yours"
OWN_BOOST = "a token's own one-turn boost"
ONE_USE = "a repeating maker under an uncounted condition: one use"
ONE_TOKEN = "a number of tokens nothing counts: one"
#: Why a token's body reads 0.
NEVER_MADE = "a token never made from the hand"
#: A printed 0/0 its maker attaches itself to as it is made (living weapon, CR
#: 702.92a): 0 is the token's own answer (G601).
ON_BEARER = "a 0/0 its maker is attached to: the Equipment's number holds its body"
_TURN = "turn"
_ACTIVATED = "activated"


@dataclass(frozen=True)
class TokenBodies:
    """A card's tokens: their bodies and their own boosts, points of win chance."""

    body: float = 0.0
    boost: float = 0.0
    rows: tuple[str, ...] = ()
    left: tuple[str, ...] = ()


@functools.cache
def _average_rent(turn: int) -> float:
    """The rent on own turn ``turn`` of an average creature of yours out."""
    inputs = bi.boost_inputs()
    kinds = bp.body_presence_input()["rent"][bp.SIDES[0]]
    mix = inputs["mix"]["board"]
    cell = mix[str(min(turn, max(int(at) for at in mix)))]
    return _on_cell(cell, {kind: bp.rent(bp.SIDES[0], kind, turn) for kind in kinds})


def _alive(link: TokenBodyLink) -> CreatureBody:
    """The token's body; a 0/0 its maker puts counters on lives (CR 704.5f): the
    counters are the boost number's, the body the lowest band's."""
    if link.countered and link.body.toughness == 0:
        return replace(link.body, unread="", toughness=1)
    return link.body


def _on_bearer(card: dict, link: TokenBodyLink, board: Board) -> bool:
    """Whether the boost number reads the card's Equipment on this token, the printed
    0/0 it brings (``BoostLink.first_bearer``); an Equipment with no number of its own
    leaves the token unread."""
    body = link.body
    return (
        link.source == PRINTED
        and (body.power, body.toughness) == (0, 0)
        and bi._first_bearer(card) == (0, 0)  # noqa: SLF001
        and any(
            p.value and p.kind == bi.EQUIPMENT for p in bi.boosted(card, board).parts
        )
    )


def zero_word(card: dict, link: TokenBodyLink, board: Board) -> str:
    """Why this number reads ``link`` 0 by its own facts, or ``""``."""
    if link.cast_elsewhere:
        return NEVER_MADE
    if word := token_counts.unread(link):
        return word
    if link.source == AVERAGE or not bp.unread(_alive(link)):
        return ""
    return ON_BEARER if _on_bearer(card, link, board) else NO_SIZE


def _stay(turn: int, board: Board, *, one_turn: bool) -> tuple[tuple[int, float], ...]:
    """The own turns a token made on own turn ``turn`` is out."""
    on = bp.read_on(board)
    if turn >= len(on.reaches) or not on.reaches[turn]:
        return ()
    if one_turn:
        # its one attack and no block: your own half of a round, as a boost held a turn
        return (
            (turn, float(ability_boost_rates()["read"]["half_round"][_TURN]["own"])),
        )
    return im.from_turn(turn, on, "creature", 0, None, 1 / on.reaches[turn])


def _body_price(link: TokenBodyLink, board: Board, turn: int) -> float:
    def rent(at: int) -> float:
        if link.source == AVERAGE:
            return _average_rent(at)
        return sum(points for _s, _p, points in bp.rents_on(_alive(link), board, at))

    stay = _stay(turn, board, one_turn=link.one_turn)
    whole = sum(w * rent(at) for at, w in stay)
    if not link.tapped or link.one_turn or link.body.cant_block or not stay:
        return whole
    # it enters tapped: its first block is lost, as a card's (row B5.2)
    return whole - qp.factor(qp.row(bp.TAPPED_ROW)) * stay[0][1] * rent(stay[0][0])


def reads_boost(boost: BoostLink) -> bool:
    """A fixed one-turn raise, by an activation with a measured cell or an event."""
    fixed = boost.amount == "fixed" and boost.held == _TURN and not boost.conditional
    if not fixed or (boost.power or 0) + (boost.toughness or 0) <= 0:
        return False
    if boost.delivery == _ACTIVATED:
        return not boost.mana_in and bool(_cell(boost, (boost,))[0])
    return (
        boost.delivery.startswith("triggered")
        and not boost.own_moment
        and (boost.landfall or bool(boost.event_row))
    )


def _boost_price(
    link: TokenBodyLink, boost: BoostLink, card: dict, board: Board, turn: int
) -> float:
    """What the token's own boost adds from own turn ``turn`` on. A round is the
    opponent's turn ``u``, then your turn ``u + 1``, so a token's first use of its {T}
    is in its first round (CR 302.6)."""
    half = ability_boost_rates()["read"]["half_round"][_TURN]
    stay = _stay(turn, board, one_turn=link.one_turn)

    def worth(at: int) -> float:
        if boost.who == "self":
            gain = (boost.power or 0) + (boost.toughness or 0)
            return bi.body_risen(link.body, gain, "", at, _rent, lambda _kind: 0.0)
        return _gain(boost, card, board, at, 1)

    if boost.delivery == _ACTIVATED:
        cell = ability_boost_rates()["rows"][_cell(boost, (boost,))[0]]
        rate = float(cell["own"]["rate"]) * half["own"]
        return sum(w * rate * worth(at) for at, w in stay)
    total = 0.0
    for at, weight in stay:
        own, after = bi.event_uses(boost, board, at, stacks=True)
        if at > turn:  # your own turn ``at`` ends round ``at - 1``
            total += weight * half["own"] * own * worth(at - 1)
        total += weight * half["opp"] * after * worth(at)
    return total


def _rent(kind: str, turn: int) -> float:
    return bp.rent(bp.SIDES[0], kind, turn)


def _parts(
    card: dict, link: TokenBodyLink, board: Board, *, held: bool = True
) -> tuple[float, float]:
    """(the bodies', the own boosts') points of ``link`` over a game, on the uses the
    count reads (``held``: ``impact.body_worth``'s)."""
    if zero_word(card, link, board):
        return 0.0, 0.0
    boosts = [boost for boost in link.boosts if reads_boost(boost)]
    return (
        im.body_worth(
            card, link, board, lambda t: _body_price(link, board, t), held=held
        ),
        sum(
            im.body_worth(
                card,
                link,
                board,
                lambda t, b=b: _boost_price(link, b, card, board, t),
                held=held,
            )
            for b in boosts
        ),
    )


def link_value(card: dict, link: TokenBodyLink, board: Board) -> float:
    """One link's points, its tokens' bodies and own boosts."""
    return sum(_parts(card, link, board))


def token_bodies(card: dict, board: Board) -> TokenBodies:
    """The card's creature tokens over a game, per seen copy: the count's best link
    (``impact.use_value``), its boost part the share of that link's points."""
    from mtg_utils._analysis.links.ways import best_ways

    ways = best_ways(card, board, im.bodies)
    if len(ways) > 1:
        got = [token_bodies(way, on) for way, on in ways]
        return TokenBodies(
            sum(one.body for one in got),
            sum(one.boost for one in got),
            tuple(dict.fromkeys(row for one in got for row in one.rows)),
            tuple(dict.fromkeys(word for one in got for word in one.left)),
        )
    card, board = ways[0]
    links = cast(
        "list[TokenBodyLink]",
        im.arms_held(list(card_token_body_links(card)), body_arms_read(card)),
    )
    left = tuple(
        dict.fromkeys(filter(None, (zero_word(card, lk, board) for lk in links)))
    )

    def over(part: int) -> float:
        def read(link: BodyLink, *, held: bool = True) -> float:
            return _parts(card, cast("TokenBodyLink", link), board, held=held)[part]

        scored: list[tuple[float, BodyLink]] = [(read(link), link) for link in links]
        return im.use_value(
            im.upgrade_worths(
                scored, read, lambda link: (read(link, held=False), None)
            ),
            board,
        )

    if not links:
        return TokenBodies()
    body, boost = over(0), over(1)
    rows = (
        [COPY_ROW if lk.source == AVERAGE else SIZE_ROW for lk in links] if body else []
    )
    if body:
        rows += [ONCE_ROW] if token_counts.reads_once(card, links, board) else []
        one = any(token_counts.number_unread(card, lk, board) for lk in links)
        rows += [ONE_ROW] if one else []
    rows += [ABILITY_ROW] if boost else []
    return TokenBodies(body, boost, tuple(dict.fromkeys(rows)), left)
