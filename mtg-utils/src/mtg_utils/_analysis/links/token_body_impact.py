"""What a card's creature tokens are worth, in POINTS OF WIN CHANCE per seen copy
(ADR-0070's amendment "a made token has a size, and what it can do"; the coordinator's
G576): the tokens the count counts (``impact.bodies``, unmoved), each at its body.

THE BODY (row ``TK.1``): a token made on own turn ``t`` is worth the rents of a token's
body of its size, keywords and evasion (``body_presence.rents_on`` with ``token``: the
curve solved on its class's mean stay, and the token's own step) over the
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

TOKENS A SNEAKED SPELL MAKES ATTACKING (row ``TK.6``; CR 702.190a, 508.4): on the
counted share of casts at the sneak cost they enter after blocks, so each deals its
power to the player there and then (:attr:`TokenBodies.attack`, in one opponent's life
points as a haste creature's arrival attack is, never added to the points), and,
tapped, loses its first block.

The makers of separate abilities that both come are added as the count adds them, by the
one rule both ask (``impact.makers_added``). This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import (
    counter_impact,
    having,
    how_many,
    how_often,
    token_counts,
    turn_events,
)
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.ability_boost_impact import (
    _cell,
    _gain,
    ability_boost_rates,
)
from mtg_utils._analysis.links.answers import NO_SIZE
from mtg_utils._analysis.links.bodies import body_arms_read
from mtg_utils._analysis.links.boosts import COUNTER
from mtg_utils._analysis.links.cost_impact import paid_share
from mtg_utils._analysis.links.protection_impact import _on_cell
from mtg_utils._analysis.links.token_bodies import (
    A_CARD,
    A_TOKEN,
    AVERAGE,
    PRINTED,
    TOKENS_COPIED,
    TokenBodyLink,
    card_token_body_links,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from mtg_utils._analysis.links.bodies import BodyLink
    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.impact import Board

SIZE_ROW, COPY_ROW, ABILITY_ROW = "TK.1", "TK.2", "TK.3"
#: One use for an uncounted repeating condition; one token for an uncounted number.
ONCE_ROW, ONE_ROW = "TK.4", "TK.5"
#: A size counted as the token is made; one nobody counts, ONE; a price a trigger asks
#: first, the condition value; a Mount's attack while saddled, its counted share; the
#: counters a token's own trigger puts on it.
COUNTED_ROW, SOME_ROW = "R2T.S1", "R2T.G1"
PRICE_ROW = token_counts.PRICE_ROW
#: Tokens a spell makes attacking where its sneak cost was paid.
SNEAK_ROW = "TK.6"
#: Tokens that enter attacking and stay.
ATTACKING_ROW = "TK.7"
SADDLED_ROW, GROWS_ROW = "R2T.S2", "R2T.S3"


#: A copy of a token of yours, a 1/1; a copy of a card that must be in your graveyard.
TOKEN_ROW, CARD_ROW = "R2T.G6.k1", "R2T.G2.k1"
#: The words the rows read (``quick_pass.json``' ``word``).
SIZED = "a creature token's body: the rents of a card's body of its size"
OF_A_TOKEN = "a token copying a token of yours: a 1/1"
OF_A_CARD = "a token copying a card of your graveyard: the condition value"
COPIED = "a token copying a chosen permanent: an average creature of yours"
OWN_BOOST = "a token's own one-turn boost"
COUNTED_SIZE = "an X/X token: X as the board counts it on the turn it is made"
SOME_SIZE = "an X/X token whose X nothing counts: 1/1"
PRICED = "a repeating maker whose trigger asks a price first: the condition value"
SADDLED = "a token made as a Mount attacks while saddled: the counted share"
GROWS = "a token its own trigger puts +1/+1 counters on: each stays"
ONE_USE = "a repeating maker under an uncounted condition: one use"
ONE_TOKEN = "a number of tokens nothing counts: one"
SNEAKED = (
    "tokens a spell makes attacking: unblocked, at the counted share of its sneaks"
)
ATTACKING = "tokens that enter attacking: at the counted share not blocked"
#: Why a token's body reads 0.
NEVER_MADE = "a token never made from the hand"
#: A printed 0/0 its maker attaches itself to as it is made (living weapon, CR
#: 702.92a): 0 is the token's own answer (G601).
ON_BEARER = "a 0/0 its maker is attached to: the Equipment's number holds its body"
#: The word of a token whose own ability makes the next one otherwise than as it dies
#: (:func:`_as_it_dies`): read by no number.
MAKES_MORE = "the creature token a token's own ability makes"
#: What the reading of X copies of each of X things says beside its row.
EACH_ALONE = (
    "HIGH: each copy priced as if it came alone; a copy of a land or an artifact priced"
    " as a creature"
)
#: What a line says beside its row that may make a copy of what its card is on instead
#: (``TokenBodyLink.or_a_copy``): nobody counted how often.
OR_A_COPY = (
    "LOW: a copy of what it is on, where it makes one instead, is read as the token"
    " made otherwise"
)
WATCHED = "a token made as a creature of yours of one kind dies: that kind's share"
WATCHED_ROW = "R2T.G4.watched.b2"
_TURN = "turn"
_ACTIVATED = "activated"
_ATTACKS = "triggered:attacks"
#: "Whenever this token and at least one other creature token attack", and its row.
_TOGETHER, TOGETHER_ROW = "MinCoAttackers", "R2T.G2.o4"


@dataclass(frozen=True)
class TokenBodies:
    """A card's tokens: their bodies and their own boosts, points of win chance, and
    apart from both the damage of those that enter attacking, one opponent's life."""

    body: float = 0.0
    boost: float = 0.0
    attack: float = 0.0
    rows: tuple[str, ...] = ()
    left: tuple[str, ...] = ()
    said: tuple[str, ...] = ()


@functools.cache
def _average_rent(turn: int) -> float:
    """The rent on own turn ``turn`` of an average creature of yours out, by kind (the
    mix holds no size for a creature with reach, and one share for 8 and more)."""
    inputs = bi.boost_inputs()
    kinds = bp.body_presence_input()["rent"][bp.SIDES[0]]
    mix = inputs["mix"]["board"]
    cell = mix[str(min(turn, max(int(at) for at in mix)))]
    return _on_cell(cell, {kind: bp.rent(bp.SIDES[0], kind, turn) for kind in kinds})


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
    if link.counts == how_many.DEEDS:
        return how_many.NOBODY_COUNTS
    if (
        link.source == AVERAGE
        or link.sized_by
        or not bp.unread(token_counts.alive(link))
    ):
        return ""
    return ON_BEARER if _on_bearer(card, link, board) else NO_SIZE


def _uncounted_size(card: dict, link: TokenBodyLink, board: Board) -> bool:
    """Whether the size is read as ONE because nothing counts it."""
    return all(
        token_counts.size_levels(card, link, board, turn) == ((1, 1.0),)
        for turn in range(1, len(board.reaches))
    )


#: The own turns a made token is out (the boost number reads its own tokens by it too).
token_stay = bi.token_stay


def _there(link: TokenBodyLink, board: Board, turn: int) -> float:
    """The chance that what the token copies is there (:attr:`TokenBodyLink.needs`): a
    token of yours as counted (``having``; no token is counted off limited, a 0 there),
    a card of your graveyard at the one condition value."""
    if link.needs == A_TOKEN:
        kind = having.CREATURE + having.AND + having.TOKEN
        held = having.chance(kind, 1, board, turn, out=False, itself=False)
        return held or board.conditional
    return board.conditional if link.needs == A_CARD else 1


def _body_price(card: dict, link: TokenBodyLink, board: Board, turn: int) -> float:
    held = token_counts.bodies_on(card, link, board, turn)
    by_kind = token_counts.lives_by_more(link) and not link.sized_by

    def rent(at: int) -> float:
        if link.source == AVERAGE:
            return _average_rent(at)
        if by_kind:
            return sum(s * bp.rents_by_kind(b, board, at) for b, s in held)
        return sum(
            share * points
            for body, share in held
            for _s, _p, points in bp.rents_on(body, board, at, token=True)
        )

    stay = token_stay(turn, board, one_turn=link.one_turn)
    if alone := token_counts.left_alone(card, link, board, turn):
        stay = tuple((at, weight * alone.get(at, 1.0)) for at, weight in stay)
    if link.raised:
        # printed at toughness 0, it dies as its maker leaves (CR 704.5f)
        maker = bi._stays(turn, board, im.stays_as(card), im.printed_value(card))  # noqa: SLF001
        stay = tuple((at, weight * maker.get(at, 0.0)) for at, weight in stay)
    there = _there(link, board, turn)
    whole = there * sum(w * rent(at) for at, w in stay)
    if not link.tapped or link.one_turn or link.body.cant_block or not stay:
        return whole
    # it enters tapped: its first block is lost, as a card's (row B5.2)
    first = there * stay[0][1] * rent(stay[0][0])
    return whole - qp.factor(qp.row(bp.TAPPED_ROW)) * first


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
        and (boost.landfall or how_often.row_holds(boost.event_row))
    )


def reads_growth(boost: BoostLink) -> bool:
    """A printed number of +1/+1 counters a trigger of the token's own puts on it at an
    event of a turn or as it attacks, each of which stays (CR 122.1a)."""
    if boost.condition == _TOGETHER:
        boost = replace(boost, conditional=False)
    return (
        boost.held == COUNTER
        and boost.who == "self"
        and boost.amount == "fixed"
        and (boost.toughness or 0) > 0
        and not (boost.conditional or boost.own_moment or boost.own_death)
        and boost.delivery.startswith("triggered")
        and (
            boost.landfall
            or how_often.row_holds(boost.event_row)
            or boost.delivery == _ATTACKS
        )
    )


def _attacks(link: TokenBodyLink, boost: BoostLink, board: Board) -> float:
    """How often a turn a token's own attack sets its trigger off: the board's attack
    rate; "and at least one other creature token attack" at the condition value (row
    :data:`TOGETHER_ROW`), and never for a token made alone."""
    if boost.condition != _TOGETHER:
        return board.attack_rate
    together = qp.factor(qp.row(TOGETHER_ROW)) if (link.count or 0) > 1 else 0.0
    return board.attack_rate * together


def _growth_price(
    link: TokenBodyLink, boost: BoostLink, board: Board, turn: int
) -> float:
    """What the counters the token puts on itself add from own turn ``turn`` on: its
    body raised by all it has by then, a land's entering at the counted land drops."""
    total, grown = 0.0, 0.0
    power, toughness = (
        (boost.count or 1) * (each or 0) for each in (boost.power, boost.toughness)
    )
    for at, weight in token_stay(turn, board, one_turn=link.one_turn):
        own, after = bi.event_uses(boost, board, at, stacks=True)
        if boost.landfall:
            own, after = board.land_drop_on(at), 0.0
        if boost.delivery == _ATTACKS:
            own, after = _attacks(link, boost, board), 0.0
        if at > turn:
            grown += own
        total += weight * sum(
            share * bi.body_risen(link.body, (power * n, toughness * n), "", at)
            for n, share in bp.split_levels(grown)
        )
        grown += after
    return total


def _boost_price(
    link: TokenBodyLink, boost: BoostLink, card: dict, board: Board, turn: int
) -> float:
    """What the token's own boost adds from own turn ``turn`` on. A round is the
    opponent's turn ``u``, then your turn ``u + 1``, so a token's first use of its {T}
    is in its first round (CR 302.6)."""
    half = ability_boost_rates()["read"]["half_round"][_TURN]
    stay = token_stay(turn, board, one_turn=link.one_turn)

    def worth(at: int) -> float:
        if boost.who == "self":
            gain = (boost.power or 0, boost.toughness or 0)
            return bi.body_risen(link.body, gain, "", at)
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


def _as_it_dies(link: TokenBodyLink) -> tuple[TokenBodyLink, ...]:
    """The tokens a token of ``link``'s makes as it dies, asking nothing (Reef Worm's
    Fish leaves a Whale, the Whale a Kraken)."""
    return tuple(one for one in link.then if one.own_death and not one.unpriced)


def _with_the_next(
    link: TokenBodyLink, board: Board, price: Callable[[TokenBodyLink, int], float]
) -> dict[int, float]:
    """By the own turn one token of ``link``'s is made on, its ``price`` and that of
    what it leaves behind (:func:`_as_it_dies`): made on the turns such a token leaves
    (``impact.token_leaves``), at the share of leavings that are deaths (CR 700.4)."""
    turns = range(1, len(board.reaches))
    out = {turn: price(link, turn) for turn in turns}
    for one in _as_it_dies(link):
        its = _with_the_next(one, board, price)
        for turn in turns:
            out[turn] += (one.count or 1) * sum(
                im.token_leaves(turn, at, board)
                * how_often.deaths_among_leavings(board, at)
                * its[at]
                for at in turns
                if at > turn
            )
    return out


def left_behind(card: dict, board: Board) -> float:
    """The creature tokens the tokens of ``card`` leave behind as they die."""
    links = [lk for lk in card_token_body_links(card) if _as_it_dies(lk)]
    more = [_with_the_next(lk, board, lambda _link, _turn: 1.0) for lk in links]
    return sum(
        im.body_worth(card, lk, board, lambda t, by=by: by[t] - 1)
        for lk, by in zip(links, more, strict=True)
    )


def _parts(
    card: dict, link: TokenBodyLink, board: Board, *, held: bool = True
) -> tuple[float, float]:
    """(the bodies', the own boosts') points of ``link`` over a game, on the uses the
    count reads (``held``: ``impact.body_worth``'s)."""
    if zero_word(card, link, board):
        return 0.0, 0.0
    boosts = [boost for boost in link.boosts if reads_boost(boost)]

    def price(one: TokenBodyLink, turn: int) -> float:
        return _body_price(card, one, board, turn)

    each = _with_the_next(link, board, price) if _as_it_dies(link) else None
    return (
        im.body_worth(
            card,
            link,
            board,
            lambda t: each[t] if each else price(link, t),
            held=held,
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
        )
        + sum(
            im.body_worth(
                card,
                link,
                board,
                lambda t, b=b: _growth_price(link, b, board, t),
                held=held,
            )
            for b in link.boosts
            if reads_growth(b)
        ),
    )


def _sneaked(card: dict, link: TokenBodyLink, board: Board) -> tuple[float, float]:
    """(the damage, the first blocks lost in points) of the tokens ``link`` makes
    attacking, on the counted share of casts at the sneak cost (``cheaper_casts.json``):
    every one is unblocked (CR 508.4d) and deals its printed power, and the attacker
    returned to pay for them deals none: its power is counted
    (``turn_events.given_back``)."""
    always = replace(
        link,
        conditional=False,
        gated=False,
        own_condition=False,
        unpriced=(),
        branch=(),
    )
    share = paid_share(bp.SNEAK, card)
    count = max(1, link.count or 1)

    def power(turn: int) -> float:
        held = token_counts.bodies_on(card, link, board, turn)
        hit = sum(part * max(body.power or 0, 0) for body, part in held)
        return hit - turn_events.given_back() / count

    def first_block(turn: int) -> float:
        up = replace(always, tapped=False), replace(always, tapped=True)
        whole, down = (_body_price(card, one, board, turn) for one in up)
        return whole - down

    damage, lost = (
        share * im.body_worth(card, always, board, each)
        for each in (power, first_block)
    )
    return damage, lost


def _unblocked(card: dict, link: TokenBodyLink, board: Board, turn: int) -> float:
    """The damage of one token that enters attacking on own turn ``turn``: its printed
    power on the share of attackers of its size not blocked as they come (haste's)."""
    return sum(
        part * max(body.power or 0, 0) * (1 - bp.attack_blocked(kind, turn, body))
        for body, part in token_counts.bodies_on(card, link, board, turn)
        if (kind := bp.attack_kind(body))
    )


def link_value(card: dict, link: TokenBodyLink, board: Board) -> float:
    """One link's points, its tokens' bodies and own boosts."""
    return sum(_parts(card, link, board))


def _rows_of(link: TokenBodyLink) -> tuple[str, ...]:
    """The rows a link's body reads."""
    if link.needs in TOKENS_COPIED:
        return (TOKEN_ROW,)
    own = COPY_ROW if link.source == AVERAGE else SIZE_ROW
    return (own, CARD_ROW) if link.needs == A_CARD else (own,)


def _one_of_a_name(
    scored: list[tuple[float, BodyLink]],
) -> tuple[list[tuple[float, BodyLink]], bool]:
    """``scored`` with the better maker alone of a legendary token two abilities make,
    and whether there is such a token: a second one of its name leaves while the first
    lives (CR 704.5j; G777 (1)). The count adds them: each is made."""
    best: dict[str, tuple[float, str]] = {}
    for got, link in scored:
        if name := cast("TokenBodyLink", link).one_of_a_name:
            best[name] = max(best.get(name, (got, link.ability)), (got, link.ability))
    out = [
        (got, link)
        for got, link in scored
        if not (name := cast("TokenBodyLink", link).one_of_a_name)
        or best[name][1] == link.ability
    ]
    return out, len(out) < len(scored)


def token_bodies(card: dict, board: Board) -> TokenBodies:
    """The card's creature tokens over a game, per seen copy: its makers added as the
    count adds them (``impact.makers_added``), but for one legendary token made twice
    (:func:`_one_of_a_name`), the bodies and their boosts each."""
    from mtg_utils._analysis.links.ways import best_ways

    ways = best_ways(card, board, im.bodies)
    if len(ways) > 1:
        got = [token_bodies(way, on) for way, on in ways]
        return TokenBodies(
            sum(one.body for one in got),
            sum(one.boost for one in got),
            sum(one.attack for one in got),
            tuple(dict.fromkeys(row for one in got for row in one.rows)),
            tuple(dict.fromkeys(word for one in got for word in one.left)),
            tuple(dict.fromkeys(word for one in got for word in one.said)),
        )
    card, board = ways[0]
    links = cast(
        "list[TokenBodyLink]",
        im.arms_held(list(card_token_body_links(card)), body_arms_read(card)),
    )
    left = tuple(
        dict.fromkeys(filter(None, (zero_word(card, lk, board) for lk in links)))
    )
    left += token_counts.beside_words(links)
    if any(link.then != _as_it_dies(link) for link in links):
        left += (MAKES_MORE,)
    if _one_of_a_name([(0.0, link) for link in links])[1]:
        left += (token_counts.ONE_AT_A_TIME,)

    def over(part: int) -> float:
        def read(link: BodyLink, *, held: bool = True) -> float:
            return _parts(card, cast("TokenBodyLink", link), board, held=held)[part]

        scored: list[tuple[float, BodyLink]] = [(read(link), link) for link in links]
        read_on = im.upgrade_worths(
            scored, read, lambda link: (read(link, held=False), None)
        )
        return im.makers_added(card, _one_of_a_name(read_on)[0], board)

    if not links:
        return TokenBodies()
    given_up = counter_impact.token_given_up(card, board)
    body, boost = (over(part) * (1 - given_up) for part in (0, 1))
    came: list[tuple[float, BodyLink]] = [
        (
            im.body_worth(
                card, lk, board, lambda t, lk=lk: _unblocked(card, lk, board, t)
            ),
            lk,
        )
        for lk in links
        if lk.attacking and not zero_word(card, lk, board)
    ]
    hits = im.makers_added(card, came, board) * (1 - given_up) if came else 0.0
    sneaked = [_sneaked(card, lk, board) for lk in links if lk.sneaked]
    attack = sum(damage for damage, _lost in sneaked) * (1 - given_up)
    body -= sum(lost for _damage, lost in sneaked) * (1 - given_up)
    rows = [row for lk in links for row in _rows_of(lk)] if body else []
    rows += [counter_impact.TOKEN_ROW] if given_up else []
    if body:
        rows += [
            SOME_ROW if _uncounted_size(card, lk, board) else COUNTED_ROW
            for lk in links
            if lk.sized_by
        ]
        rows += [PRICE_ROW for lk in links if token_counts.asks_price(lk)]
        rows += [SADDLED_ROW for lk in links if lk.saddled]
        rows += [WATCHED_ROW for lk in links if lk.watched]
        rows += [bp.FLIERS_ROW for lk in links if lk.body.only_fliers]
        rows += [ONCE_ROW] if token_counts.reads_once(card, links, board) else []
        one = any(token_counts.number_unread(card, lk, board) for lk in links)
        rows += [ONE_ROW] if one else []
        rows += [SNEAK_ROW] if attack else []
        rows += [ATTACKING_ROW] if hits else []
    if boost:
        own = [b for lk in links for b in lk.boosts]
        rows += [ABILITY_ROW] if any(map(reads_boost, own)) else []
        rows += [GROWS_ROW] if any(map(reads_growth, own)) else []
    alone = any(link.each_of_x for link in links) and body
    said = (EACH_ALONE,) if alone else ()
    said += (OR_A_COPY,) if body and any(link.or_a_copy for link in links) else ()
    return TokenBodies(
        body, boost, attack + hits, tuple(dict.fromkeys(rows)), left, said
    )
