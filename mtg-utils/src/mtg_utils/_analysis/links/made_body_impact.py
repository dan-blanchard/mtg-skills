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

THREE MORE KINDS AND THE LATER USES (batch B3, the rows ``B3.1`` to ``B3.4``, decision
74's quick pass, the coordinator's G434). An AMASS's Army (CR 701.47a): the card's
first amass is one N/N body, each later one of the same card N +1/+1 counters on it,
what they add to it (:func:`_army`; no other card's Army is
read). An INCUBATE's Phyrexian (CR 701.53a, 111.10i): an N/N body one own turn after
the use, its {2} paid then, the mana beside (:func:`asked_mana`) and never added. A
creature token a TARGET PLAYER creates: a body of its printed size, yours (you pick the
player). An ENDURE's Spirit (CR 701.63a): an N/N body, one option of two (``choices``;
the counters are the boosts'). A body made at another moment than the card's arrival (a
death, a chapter, an attack, a cast of yours, an activation): the uses the shared
machinery gives the link (``life_impact.uses`` on its ``reading``, the count-once
ceiling), each a body from its own turn. The options of one choice are alternatives:
the best alone (decision 125).

Read HIGH where the body is a land that taps for mana (it attacks less) and LOW where
it has haste (an earthbend's: not read, as the body presence leaves haste), ward
(cloak's {2}: the ward number's, not read) or a face-up side (a manifested creature
card turned up: unread). Any other made body (a delayed trigger's, a counted or X
earthbend, amass, incubate or count; a body that may be the other player's, made of
permanents already on the battlefield, or made by a spell with {X} in its cost) reads
0 with its word (:data:`WORDS`), unsized. This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import (
    fed,
    gates,
    having,
    how_many,
    how_often,
    own_counts,
    turn_events,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.arrivals_impact import arrival_rows
from mtg_utils._analysis.links.bodies import (
    AIMED_AT,
    AMASS,
    ANIMATED,
    EARTHBEND,
    ENDURE,
    FACE_DOWN,
    INCUBATE,
    PLAYER_TOKEN,
    MadeBodyLink,
    card_made_body_links,
)
from mtg_utils._analysis.links.boost_impact import (
    event_uses,
    holding,
    is_named,
    stated_amount,
)
from mtg_utils._analysis.links.boosts import COUNTER, P1P1, card_boost_links
from mtg_utils._analysis.links.counter_impact import share_that_counters
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.deaths import card_death_links
from mtg_utils._analysis.links.impact import (
    arrival_profiles,
    card_per_use,
    leave_turns,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import (
    chance,
    held_back,
    reading,
    uses,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._card_ir.crosswalk.boosts import counter_pt

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from mtg_utils._analysis.links.boost_impact import When
    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

#: How often a permanent of another kind that an ability makes a creature for the turn
#: is sent to attack (Synthesizer Labship: one that was no creature on .22 of its
#: triggers, where one was there on .71), a step of the ladder in the place of what any
#: creature does (``Board.attack_rate``), which its rent holds.
SENT = "sometimes"
#: What a condition on your artifacts asks (``having``' key).
ARTIFACTS = "Type:Artifact"

#: The words the rows read (``quick_pass.json``' ``word``): a made body read as one
#: more creature of its kind.
EARTHBEND_BODY = "an earthbend's land creature: one more creature of its band"
FACE_DOWN_BODY = "a face-down 2/2: one more creature of its band"
ARMY_BODY = "an amass's Army: one N/N body, then N counters on it"
INCUBATED_BODY = "an incubate's Phyrexian: an N/N body once its {2} is paid"
ENDURED_BODY = "an endure's Spirit token: an N/N body, the counters its other option"
PLAYER_TOKEN_BODY = "a creature token a target player creates: a body of its size"
ANIMATED_BODY = "a permanent of yours made a creature: one more creature of its band"
FOR_A_TURN = "a permanent of yours a creature for one turn: half a round of its rent"
THEIR_BODY = "a creature an opponent gets: what one more of theirs costs you"
TURNED_BODY = "an Incubator the same ability transforms: a body at once, no {2}"
LATER_BODY = (
    "a body made at another moment than the card's arrival: each use's own turn"
)

#: Why a made-body link reads 0 (unsized, not covered): :data:`OTHER_PLAYER` where the
#: player is neither you nor an opponent for sure.
LATER = "a body made by a delayed trigger the use creates: its turns unread"
COUNTED = "an X or counted number of bodies or counters: unread"
OTHER_PLAYER = (
    "a body under another player's control (or a face-down one under a target"
    " player's): its side unread"
)
NO_NEW_BODY = (
    "a face-down body made of permanents already on the battlefield: no new body is"
    " gained, unread"
)
WORDS = (LATER, COUNTED, OTHER_PLAYER, NO_NEW_BODY)

#: The row of each kind (``data/quick_pass.json``).
ROWS: dict[str, str] = {
    EARTHBEND: "A5.1",
    FACE_DOWN: "A5.2",
    AMASS: "B3.1",
    INCUBATE: "B3.2",
    PLAYER_TOKEN: "B3.3",
    ENDURE: "B3.7",
    ANIMATED: "BC.1",
}
#: The row of a body that is a creature for one turn.
TURN_ROW = "BC.2"
#: A land, or an artifact read as one, that makes itself a creature for a turn, and the
#: token its attack makes.
ITSELF_ROW = "R6.3"
#: A land whose use exiles a land card from your graveyard (:attr:`MadeBodyLink.
#: buried`).
BURIED_ROW = "R6.4"
#: The count of those land cards, by own turn (``graveyard_levels.json``).
BURIED_LANDS = having.GRAVEYARD + "yours:land"
#: The land's own mana, given up on the turn it fights (CR 508.1f: it taps as it
#: attacks; 107.5: then it can't be tapped for mana).
ITS_OWN_MANA = 1
#: The row of a body made at another moment than the card's arrival, whatever its kind.
LATER_ROW = "B3.4"

#: The row of a body an opponent gets, whatever its kind.
THEIRS_ROW = "R2T.S4.b2"
#: The rows of a body as large as the damage its line's hit has to spare, and as the
#: creatures its line has just swept away.
SPARE_ROW, SWEPT_ROW = "W5.spare_damage", "W5.swept"
_COUNTS_ROWS = {how_many.SPARE: SPARE_ROW, how_many.SWEPT: SWEPT_ROW}
#: The row of an Incubator transformed by the ability that makes it.
TURNED_ROW = "R2T.S5.b2"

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
    #: The mana its incubators ask that had a use (:func:`asked_mana`), beside the
    #: points and never added to them.
    asked: float = 0.0
    #: What the bodies the opponents get cost you, below 0: a part of its own, never
    #: added to ``value``.
    theirs: float = 0.0


@functools.cache
def _row(row_id: str) -> Mapping[str, Any]:
    return next(r for r in qp.table()["rows"] if r["id"] == row_id)


def row_of(link: MadeBodyLink) -> Mapping[str, Any]:
    """The table's row for the link's kind."""
    return _row(ROWS[link.kind])


def at_arrival(link: MadeBodyLink) -> bool:
    """Whether a one-shot is used as its card arrives, by its player's timing: a
    spell, or a trigger on the card's own entering or cast, not from the graveyard
    (``arrivals_impact``'s rule). A body made on a back face or on the card's own
    leaving is read by its use facts (:func:`use_profile`)."""
    return (
        not link.back_face
        and (
            link.delivery == "spell"
            or (link.own_moment and link.delivery.startswith("triggered"))
        )
        and not link.graveyard
    )


def counters(card: dict, link: MadeBodyLink) -> int | None:
    """The +1/+1 counters one use puts: the printed N; the card's own printed power
    where X is it (its counters and pumps unread: low); ``None`` where X or counted."""
    if link.counters is None and link.own_power:
        return card_body(card).power
    return link.counters


def size(card: dict, link: MadeBodyLink) -> int | None:
    """The body's power plus toughness: a printed 0/0 (an earthbend's land, an Army,
    an Incubator's back face) plus its N counters on each; a target player's token's,
    printed; the face-down body's, the row's (CR 708.2a); ``None`` where any is X or
    counted."""
    if link.kind == FACE_DOWN:
        body = row_of(link)["body"]
        return int(body["power"]) + int(body["toughness"])
    put = counters(card, link)
    if link.base is None or put is None:
        return None
    return link.base + put + put


def x_on(
    card: dict, link: MadeBodyLink, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """The ``{X}`` paid on own turn ``turn`` (``how_many.x_paid``): an ability's own,
    past the mana of a land that taps for it (CR 107.5), else the card's; or as many as
    the use has just aimed at: the creatures of theirs its removal takes (one for each
    other permanent of theirs aimed at is left out, LOW)."""
    if link.number_by == AIMED_AT:
        return tuple(_aimed_at(card, link, board))
    used = _use_of(link)
    if link.delivery == "activated":
        symbols = used.x
        taps = used.ability.endswith("tap") and "Land" in str(card.get("type_line"))
        other = (used.mana_in or 0) + (ITS_OWN_MANA if taps else 0)
    else:
        symbols, other = str(card.get("mana_cost") or "").count("{X}"), card["cmc"]
    return how_many.x_paid(other, symbols, board, turn) if symbols else ()


def _aimed_at(
    card: dict, link: MadeBodyLink, board: Board
) -> Sequence[tuple[int, float]]:
    """How many creatures of theirs the removal of the same line takes at a use."""
    return bp.split_levels(
        sum(
            card_per_use(card, kill, board, "theirs")
            for kill in card_death_links(card)
            if kill.ability == _use_of(link).ability and kill.targeted
        )
    )


def made_on(
    card: dict, link: MadeBodyLink, board: Board, turn: int
) -> tuple[tuple[float, int, float], ...]:
    """(bodies, their size, share) of a use on own turn ``turn``: a counted N each
    level its own size; an X that counts the bodies and their counters both, one X."""
    whole = size(card, link)
    if link.number_by:
        one = whole or 0
        return tuple(
            (n, one + (n + n if link.counts == link.number_by else 0), share)
            for n, share in x_on(card, link, board, turn)
        )
    many = link.count or 0
    if whole:
        more, kind = link.more
        share = (
            (ck.spell_share(kind, str(card.get("name") or "")) or 0.0) if kind else 0
        )
        rows = (many, whole, 1.0 - share), (many, whole + more + more, share)
        return tuple(row for row in rows if row[-1])
    base = link.base or 0
    return tuple(
        (many, base + n + n, share) for n, share in levels(card, link, board, turn)
    )


def _many(card: dict, link: MadeBodyLink, board: Board, turn: int) -> float:
    """The mean number of bodies a use on own turn ``turn`` makes."""
    if not link.number_by:
        return link.count or 0
    return sum(n * share for n, _size, share in made_on(card, link, board, turn))


def levels(
    card: dict, link: MadeBodyLink, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """A counted N's levels on own turn ``turn``, as (counters, share): what it counts
    (``how_many.levels_of``), the card itself among them where it is a creature out
    and of the kind; ``()`` where nothing answers."""
    if not link.counts or link.base is None:
        return ()
    if link.counts == how_many.PAID_X:
        return x_on(card, link, board, turn)
    if link.counts == having.OWN_COUNTERS and grows_by_itself(card, link):
        put = placed_by_then(card, link, board, turn)
        return tuple((n * link.count_times, share) for n, share in put)
    used = link.use
    if link.counts.startswith(how_many.VALUE):
        mean = how_many.amount_on(
            link.counts, cast("LifeLink", used), card, board, turn
        )
        return bp.split_levels(mean or 0)
    stands = not (link.own_death or link.graveyard or used is None or used.from_hand)
    out = stands and stays_as(card) == "creature" and not cast("Any", used).cast
    itself = False
    if out and link.counts.startswith(having.YOURS):
        others = link.counts.startswith(having.OTHERS)
        kind = link.counts.removeprefix(having.OTHERS if others else having.YOURS)
        tokens = tuple(t for t in kind.split(" & ") if t != having.CREATURE)
        itself = is_named(tokens, cast("BoostLink", used), card)
    found = how_many.levels_of(
        link.counts,
        card,
        board,
        turn,
        out=out,
        itself=itself,
        asker=used if stands else None,
    )
    return tuple((n * link.count_times, share) for n, share in found)


def grows_by_itself(card: dict, link: MadeBodyLink) -> tuple[BoostLink, ...]:
    """The card's other lines that put a printed number of +1/+1 counters on it again
    and again, under no condition: what its ``link``, which counts the counters on it,
    finds there."""
    return tuple(
        one
        for one in card_boost_links(card)
        if (one.who, one.held, one.counter) == ("self", COUNTER, P1P1)
        and one.repeatable
        and one.count
        and not one.conditional
        and one.unit != link.unit
    )


def placed_by_then(
    card: dict, link: MadeBodyLink, board: Board, turn: int
) -> how_many.Spread:
    """The +1/+1 counters on the card as its line ``link`` counts them on own turn
    ``turn``, as (counters, share of the copies out then): those it enters with, and
    those its own repeating lines (:func:`grows_by_itself`) have put there on each turn
    since the copy came, the turn it came on among them and this one not (a line of
    this turn's end comes after; LOW for one at its start). How often such a line comes
    on a turn: its uses there (its own count where the board reads one), over the
    copies out. Where ``link`` waits for an event, a copy new that turn has seen none
    (:func:`_at_its_event`): the copies of earlier turns alone."""
    value, stays = printed_value(card), stays_as(card)
    copies = arrival_profiles(value, board, stays)
    out: dict[int, float] = {}
    for _came, turns in copies:
        for on, weight in turns:
            out[on] = out.get(on, 0.0) + weight
    a_turn: dict[int, float] = {}
    for one in grows_by_itself(card, link):
        used = own_counts.on(card, one, board)
        profile = uses(
            reading(cast("LifeLink", used), card, board), value, board, stays
        )
        for on, times in own_counts.level(used, profile):
            if out.get(on):
                a_turn[on] = a_turn.get(on, 0.0) + times * (one.count or 0) / out[on]
    there = stated_amount(having.OWN_COUNTERS, card)
    last = turn - 1 if _event_counted(link) else turn
    asked = [(came, dict(turns).get(turn, 0.0)) for came, turns in copies]
    asked = [(came, weight) for came, weight in asked if weight and came <= last]
    whole = sum(weight for _came, weight in asked)
    found: dict[int, float] = {}
    for came, weight in asked:
        put = sum(n for on, n in a_turn.items() if came <= on < turn)
        for n, share in bp.split_levels(there + put):
            found[n] = found.get(n, 0.0) + share * weight / whole
    return tuple(sorted(found.items()))


def _answered(card: dict, link: MadeBodyLink, board: Board) -> bool:
    """Whether the board answers the count on some own turn."""
    return any(levels(card, link, board, turn) for turn in range(1, len(board.reaches)))


def zero_word(card: dict, link: MadeBodyLink, board: Board) -> str:
    """Why this number reads ``link`` 0 by its own facts, or ``""``."""
    if link.other_player:
        return OTHER_PLAYER
    if link.from_battlefield:
        return NO_NEW_BODY
    if link.delayed:
        return LATER
    if (link.count is None and not link.number_by) or (
        not size(card, link) and not _answered(card, link, board)
    ):
        return COUNTED
    return ""


#: What one +1/+1 counter gives.
_PLUS_ONE = counter_pt(P1P1)


def fly_of(link: MadeBodyLink) -> str:
    """The class of the made body: a token's or a woken permanent's own, else the
    row's."""
    own = link.kind in (PLAYER_TOKEN, ANIMATED)
    return link.fly if own else row_of(link)["body"]["kind"]


def use_profile(
    card: dict, link: MadeBodyLink, board: Board
) -> tuple[tuple[tuple[int, float], ...], bool]:
    """``q(t)``, the uses by own turn per seen copy, and whether it is counted once:
    the kind's (:func:`_of_its_kind`), at its line's own count where ``link`` carries
    one (``own_counts.on``, ``own_counts.level``): that holds what each use gives up
    too, a material or a land card of your graveyard (CR 602.2b)."""
    if link.own_use is None:
        return _of_its_kind(card, link, board)
    if link.asks and link.lasts and not own_counts.aimed(card, link):
        # "up to one other": the log lists it with nothing to aim at too, so the count
        # is asked for one beside the card; the same one serves again each turn, never
        # the k-th use a k-th of them
        profile, once = use_profile(card, replace(link, asks=""), board)
        kind = f"Type:{link.asks}"
        there = [
            having.chance(kind, 1, board, turn, out=True, itself=False) or 0.0
            for turn, _q in profile
        ]
        return tuple(
            (turn, q * share) for (turn, q), share in zip(profile, there, strict=True)
        ), once
    if link.own_use.holds:
        repeats = link.use is not None and link.use.repeatable
        # (what is asked as the line resolves is in none of the uses counted)
        level = own_counts.at_its_gates(link, own_counts.level(link, ()), card, board)
        return level, not repeats
    profile, once = _of_its_kind(card, link, board)
    share, whole = _condition_on(card, link, board), _chance(card, link, board)
    past = _chance(card, replace(link, conditional=False), board)

    def left(turn: int) -> float:
        """What the number takes off afterwards for the line's own condition."""
        met = share(turn) if share is not None else whole / past if past else 1.0
        return 1.0 if met is None else met

    return own_counts.level(link, profile, own_counts.left_of(link, left)), once


def found_share(card: dict, link: MadeBodyLink, board: Board) -> float:
    """Of the counted uses of a line that may be used with nothing to aim at, the share
    :func:`use_profile` reads: those that find it. 1 for any other line."""
    read = own_counts.on(card, link, board)
    if read.own_use is None or not read.asks:
        return 1.0
    every, found = (
        sum(q for _turn, q in use_profile(card, one, board)[0])
        for one in (replace(read, asks=""), read)
    )
    return found / every if every else 1.0


def _of_its_kind(
    card: dict, link: MadeBodyLink, board: Board
) -> tuple[tuple[tuple[int, float], ...], bool]:
    """:func:`use_profile` by the kind of the link: the card's own arrival
    (:func:`at_arrival`), else the shared use machinery on the link's use facts, on the
    reading the count-once ceiling takes."""
    if link.lands_gate:
        return _past_the_gate(card, link.lands_gate, board), False
    if at_arrival(link) or link.use is None:
        came = arrival_rows(card, board)
        if link.theirs:
            # the countered spell's controller's: only where one is countered
            hit = share_that_counters(card, link.unit, board)
            came = tuple((turn, q * hit) for turn, q in came)
        return _with_what_it_asks(card, link, board, came), True
    if _event_counted(link):
        profile = _at_its_event(card, link.use, board)
        return _with_its_own(card, link, board, profile), False
    used = _use_of(link)
    if gates.reads_all(link, card, board):
        # files count all it waits for: no word for want of a count holds it to one use
        used = qp.lifted(used)
    # as the average deck uses its kind: :func:`use_profile` lays the own count on it
    read = reading(cast("LifeLink", used), card, replace(board, own_counts=False))
    profile = uses(read, printed_value(card), board, stays_as(card))
    if link.class_level:
        # the one reading of a level: the turns the Class stands at it (``gates``)
        level = gates.level_gate(card, link.class_level)
        profile = gates.held(profile, level, printed_value(card), board, stays_as(card))
    profile = _with_its_own(card, link, board, profile)
    for gate in link.waits_for:
        profile = gates.held(profile, gate, printed_value(card), board, stays_as(card))
    return (
        _with_what_it_asks(card, link, board, profile),
        not read.repeatable or bool(held_back(read, board)),
    )


def _with_its_own(
    card: dict,
    link: MadeBodyLink,
    board: Board,
    profile: tuple[tuple[int, float], ...],
) -> tuple[tuple[int, float], ...]:
    """``profile`` with the use the card's own arrival, or its own death, is beside
    the others' (``MadeBodyLink.itself_too``)."""
    if not link.itself_too:
        return profile
    both = dict(profile)
    for turn, share in (
        arrival_rows(card, board)
        if link.delivery == bl.ENTERS
        else leave_turns(printed_value(card), board, stays_as(card))
    ):
        both[turn] = both.get(turn, 0.0) + share
    return tuple(sorted(both.items()))


def _event_counted(link: MadeBodyLink) -> bool:
    """Whether a file counts how often its repeating trigger's event happens."""
    use = cast("BoostLink", link.use)
    return use.repeatable and how_often.row_holds(use.event_row)


def _at_its_event(
    card: dict, use: BoostLink, board: Board
) -> tuple[tuple[int, float], ...]:
    """The uses by own turn of a trigger whose event a file counts
    (``boost_impact.event_uses``): each round the card is out, your own turn's from the
    turn after it arrives (what you cast before it, it did not see)."""
    use = fed.on(use, card, board)
    out: dict[int, float] = {}
    for cast_on, weights in arrival_profiles(
        printed_value(card), board, stays_as(card)
    ):
        for turn, weight in weights:
            own, after = event_uses(use, board, turn, stacks=True)
            seen = after + (own if turn > cast_on else how_often.brought(use))
            out[turn] = out.get(turn, 0.0) + weight * seen
    return tuple(sorted(out.items()))


def _condition_on(card: dict, link: MadeBodyLink, board: Board) -> When | None:
    """The counted chance, by own turn, of what an animated body's own condition asks
    (``boost_impact.holding``), the artifact its card makes among the artifacts:
    ``None`` where nothing counts it (the one condition value: :func:`_chance`)."""
    used = link.use
    if link.kind != ANIMATED or not link.conditional or used is None or not used.asks:
        return None
    kind, least, others = used.asks
    if link.makes_artifact and kind == ARTIFACTS:
        used = replace(used, asks=(kind, least - 1, others))
    return holding(used, card, board)


def _waits_for_modified(link: MadeBodyLink) -> bool:
    """Whether its event is a MODIFIED creature's (CR 700.9: one with a counter on it,
    equipped, or enchanted by an Aura its controller controls): the event's own share
    holds it (``how_often.stated_share``)."""
    return link.use is not None and _MODIFIED in link.use.watched


def _chance(card: dict, link: MadeBodyLink, board: Board) -> float:
    """``life_impact.chance`` without the one condition value where the condition is
    counted turn by turn, and at the counted share of any other a file answers
    (``gates.lifted``: a creature tapped as your second main phase begins)."""
    if _condition_on(card, link, board) is not None:
        link = replace(link, conditional=False)
    link, held = gates.lifted(link, card, board)
    if (counted := gates.pumped_dies(link, card)) is not None:
        met = gates.pumped_share(counted)
        return met * chance(cast("LifeLink", replace(link, conditional=False)))
    return held * chance(cast("LifeLink", link))


def _used_on(
    card: dict, link: MadeBodyLink, board: Board
) -> tuple[tuple[int, float], ...]:
    """The uses by own turn (:func:`use_profile`), each at the counted chance of its
    condition where one is counted."""
    profile, _once = use_profile(card, link, board)
    share = _condition_on(card, link, board)
    if share is None:
        return profile
    return tuple((turn, q * share(turn)) for turn, q in profile)


def _use_of(link: MadeBodyLink) -> BoostLink:
    """The link's use facts; a land that fights itself asks its own mana beside its
    ability's, from a turn that has both."""
    use = cast("BoostLink", link.use)
    if not link.itself:
        return use
    # CR 302.6, 508.1a: a land can't attack on the turn it arrives
    own = 0 if link.idle else ITS_OWN_MANA
    return replace(use, mana_in=(use.mana_in or 0) + own, sick=True)


def _with_what_it_asks(
    card: dict,
    link: MadeBodyLink,
    board: Board,
    profile: tuple[tuple[int, float], ...],
) -> tuple[tuple[int, float], ...]:
    """``profile`` times the counted chance that you hold what the link asks, on each
    turn: the k-th use of a copy that was cast asks for k of them (a material, or
    land cards in your graveyard)."""
    if there := gates.modes_open(link, card, board):
        profile = tuple((turn, q * there(turn)) for turn, q in profile)
    seen = sum(share for _turn, share in arrival_rows(card, board))
    if not (link.asks or link.buried) or not seen:
        return profile

    def held_of(k: int, turn: int) -> float | None:
        if link.buried:
            return having.buried_at_least(BURIED_LANDS, k, max(turn, 1))
        return bf.material_chance(bf.Material(link.asks, k), board, turn)

    out, done = [], 0.0
    for turn, q in profile:
        end, held, k = done + q / seen, 0.0, int(done) + 1
        while done < end:
            upto = min(end, k)
            held += (upto - done) * (held_of(k, turn) or 0.0)
            done, k = upto, k + 1
        out.append((turn, held * seen))
    return tuple(out)


def _past_the_gate(
    card: dict, gate: int, board: Board
) -> tuple[tuple[int, float], ...]:
    """The uses by own turn of a trigger on a land entering with ``gate`` lands or
    more: the turns the card is out, times the counted lands that enter that turn as
    the ``gate``-th or later (``turn_counts.json``' ``lands``)."""

    def past(turn: int) -> float:
        total, at = 0.0, gate
        while turn and (
            got := having.chance(having.LANDS, at, board, turn, out=False, itself=False)
        ):
            total, at = total + got, at + 1
        return total

    return tuple(
        (turn, weight * max(0.0, past(turn) - past(turn - 1)))
        for turn, weight in bp.weights(card, board)
    )


#: The made bodies that are creature tokens (CR 111.10i, 701.47a, 701.63a, 111.2); a
#: land woken for good or for a turn and a card put face down (CR 708.2a) are cards.
_TOKENS = (AMASS, INCUBATE, PLAYER_TOKEN, ENDURE)


def _body_stock(link: MadeBodyLink, whole: int, turn: int) -> float:
    """One more body of ``whole`` = power plus toughness at the end of own turn
    ``turn``, a token's or a card's (``body_presence.size_worth``): yours, or below 0
    what one more of theirs costs you."""
    side = bp.SIDES[1] if link.theirs else bp.SIDES[0]
    worth = bp.size_worth(
        side, fly_of(link), whole, turn, stock=True, token=link.kind in _TOKENS
    )
    return -worth if link.theirs else worth


def _lag(link: MadeBodyLink) -> int:
    """The own turns the body stands after its use (an incubate's {2}, but for one its
    own ability transforms)."""
    if link.turned:
        return 0
    return int(row_of(link)["body"].get("turns_later", 0))


def _reached(turn: int, lag: int, board: Board) -> float:
    """The share of the games that reach own turn ``turn`` that reach ``lag`` more."""
    last = turn + lag
    if last >= len(board.reaches) or not board.reaches[turn]:
        return 0.0
    return board.reaches[last] / board.reaches[turn]


def at_its_best_x(card: dict, link: MadeBodyLink, board: Board) -> MadeBodyLink:
    """A land that wakes itself at a size of the X paid ("{X}{G}: ... an X/X Hydra"),
    read as the printed land of its best single X (G7, G8: LOW, a later use pays
    more): a body of that size at that whole price. One whose uses are counted, by own
    turn, pays on each the X that turn pays (:func:`x_on`). Any other link as it is."""
    used = link.use
    if not link.itself or link.counts != how_many.PAID_X or used is None:
        return link
    if link.own_use is not None and link.own_use.holds:
        return link
    fixed = [
        replace(
            link,
            base=x + x,
            counts="",
            use=replace(used, mana_in=(used.mana_in or 0) + x * used.x, x=0),
        )
        for x in range(1, len(board.reaches))
    ]
    return max(fixed, key=lambda one: _bodies_worth(card, one, board))


def _bodies_worth(card: dict, link: MadeBodyLink, board: Board) -> float:
    """Each use a body of its own: ``n * chance * sum_t q(t) r_k(t + lag)``."""
    link = at_its_best_x(card, own_counts.on(card, link, board), board)
    lag = _lag(link)
    profile = _used_on(card, link, board)
    if link.lasts:
        # until end of turn half a round (it attacks, or it blocks), else a whole one
        turn_row = ITSELF_ROW if link.itself else TURN_ROW
        held = qp.factor(_row(turn_row)) if link.lasts == bl.FOR_A_TURN else 1
        if link.asks and link.lasts == bl.FOR_A_TURN:
            held *= qp.step(SENT) / board.attack_rate
        if link.grows:
            return held * _chance(card, link, board) * _grown(card, link, board)
        fly = fly_of(link)

        def worth_on(turn: int) -> float:
            return sum(
                share * bp.size_worth("yours", fly, s, turn)
                for _n, s, share in made_on(card, link, board, turn)
                if s
            )

        return (
            held
            * _chance(card, link, board)
            * sum(q * worth_on(turn) for turn, q in profile)
        ) + _left_by_its_attack(link, profile)
    worth = 0.0
    for turn, q in profile:
        # a body of 0/0 is nothing (CR 704.5f)
        worth += (
            q
            * _reached(turn, lag, board)
            * sum(
                n * share * _body_stock(link, s, turn + lag)
                for n, s, share in made_on(card, link, board, turn)
                if s
            )
        )
    many = board.opponents if link.each else 1
    return _chance(card, link, board) * worth * many


def _left_by_its_attack(
    link: MadeBodyLink, profile: Sequence[tuple[int, float]]
) -> float:
    """The creature token a land's own attack makes (``MadeBodyLink.brings``), a body of
    its printed size from that turn on, at the counted tokens a use leaves
    (``turn_events.woken_attack``, which holds the uses answered): no half round and no
    chance beside it."""
    if not link.brings:
        return 0.0
    return turn_events.woken_attack() * sum(
        q
        * bp.size_worth("yours", bl.NEITHER, link.brings, turn, stock=True, token=True)
        for turn, q in profile
    )


def _grown(card: dict, link: MadeBodyLink, board: Board) -> float:
    """The rents of a body that puts counters on itself as it attacks, each use at its
    size with its own counters, put before blocks (CR 508.3a), and those of the uses
    before (``MadeBodyLink.grows``): the body at its own size, and what each counter
    adds to it (``body_presence.step_at``)."""
    profile, _once = use_profile(card, link, board)
    seen = sum(share for _turn, share in arrival_rows(card, board))
    whole, done, total = size(card, link) or 0, 0.0, 0.0
    for turn, q in profile:
        fly = fly_of(link)
        grown = sum(
            share
            * bp.step_at("yours", fly, whole, link.grows * n, link.grows * n, turn)
            for n, share in bp.split_levels(1 + done)
        )
        total += q * (bp.size_worth("yours", fly, whole, turn) + grown)
        done += q / seen if seen else 0
    return total


def _army(card: dict, links: Sequence[MadeBodyLink], board: Board) -> tuple[float, ...]:
    """The points of each of the card's amasses, in the card's order (CR 701.47a): the
    first a body at its own size, each later one N counters on it, what they add for
    good to an Army of its size so far (``body_presence.step_at``). A link counted
    once happens at one of its turns or never; a repeating one once a turn at its rate,
    each turn apart from the others (stated); the Army is read as staying (low: a new
    body after its death)."""
    seen = sum(share for _turn, share in arrival_rows(card, board))
    held, out = {0: 1.0}, []
    for each in links:
        link = own_counts.on(card, each, board)
        if zero_word(card, link, board) or not seen:
            out.append(0.0)
            continue
        share = _chance(card, link, board)
        profile, once = use_profile(card, link, board)

        def added(at: int, s: int, turn: int, *, of: MadeBodyLink = link) -> float:
            if not at:
                return _body_stock(of, s, turn)
            # (``s`` is their power and toughness together: a counter gives one of each)
            each = s / sum(_PLUS_ONE)
            more = each * _PLUS_ONE[0], each * _PLUS_ONE[1]
            return bp.step_at("yours", fly_of(of), at, *more, turn, stock=True)

        gained = 0.0
        for uses_of in [profile] if once else [(use,) for use in profile]:
            many = sum(q for _turn, q in uses_of)
            happens = min(1.0, share * many / seen)
            # how large a step each use is: a printed N, or its levels that turn
            steps = [
                (turn, q, s, part)
                for turn, q in uses_of
                for _n, s, part in made_on(card, link, board, turn)
            ]
            after: dict[int, float] = {}
            for at, weight in held.items():
                gained += (
                    weight
                    * share
                    * sum(q * part * added(at, s, turn) for turn, q, s, part in steps)
                )
                after[at] = after.get(at, 0.0) + weight * (1 - happens)
                for _turn, q, s, part in steps if many else ():
                    now = weight * happens * q * part / many
                    after[at + s] = after.get(at + s, 0.0) + now
            held = after
        out.append(gained)
    return tuple(out)


def _values(card: dict, board: Board) -> tuple[tuple[MadeBodyLink, float], ...]:
    """Each made-body link of the card with its points."""
    links = card_made_body_links(card)
    grown: dict[int, float] = {}
    for theirs in (False, True):  # each player's own Army grows
        armies = [lk for lk in links if lk.kind == AMASS and lk.theirs is theirs]
        grown.update(zip(map(id, armies), _army(card, armies, board), strict=True))
    return tuple(
        (
            link,
            grown[id(link)]
            if link.kind == AMASS
            else 0.0
            if zero_word(card, link, board)
            else _bodies_worth(card, link, board),
        )
        for link in links
    )


def link_value(card: dict, link: MadeBodyLink, board: Board) -> float:
    """One link's points of win chance per seen copy; 0 where :func:`zero_word` names
    a word."""
    return next((value for lk, value in _values(card, board) if lk == link), 0.0)


def asked_mana(card: dict, link: MadeBodyLink, board: Board) -> float:
    """The mana an incubator's transform asks that had a use, over a game: the row's
    {2} on the own turn it is paid, at the measured share (``mana_impact.
    tapped_price_on``, as an equip's is: decision 24)."""
    mana = row_of(link)["body"].get("mana", 0)
    link = at_its_best_x(card, own_counts.on(card, link, board), board)
    if link.kind == ANIMATED and link.use is not None and not at_arrival(link):
        mana = _use_of(link).mana_in
    if not mana or link.turned or link.theirs or zero_word(card, link, board):
        return 0.0
    lag = _lag(link)
    profile = _used_on(card, link, board)
    paid = cast("BoostLink", link.use).x if link.counts == how_many.PAID_X else 0

    def asks(turn: int) -> float:
        """Its mana on own turn ``turn``, the mean X that turn pays with it."""
        if not paid:
            return mana
        return mana + paid * sum(n * p for n, p in x_on(card, link, board, turn))

    return _chance(card, link, board) * sum(
        q
        * asks(turn)
        * _many(card, link, board, turn)
        * _reached(turn, lag, board)
        * tapped_price_on(turn + lag, "use")
        for turn, q in profile
    )


#: The row of an event of a modified creature, and phase's name of it.
MODIFIED_ROW = "R2T.S5.b6"
_MODIFIED = "Modified"


def _row_read(link: MadeBodyLink) -> tuple[str, ...]:
    """The rows a sized link reads: its kind's, and the later uses' where it is one."""
    kind = TURN_ROW if link.lasts else ROWS[link.kind]
    if link.itself:
        kind = ITSELF_ROW
    return (
        kind,
        *((THEIRS_ROW,) if link.theirs else ()),
        *((TURNED_ROW,) if link.turned else ()),
        *((BURIED_ROW,) if link.buried else ()),
        *(() if at_arrival(link) else (LATER_ROW,)),
        *((MODIFIED_ROW,) if _waits_for_modified(link) else ()),
        *((_COUNTS_ROWS[link.counts],) if link.counts in _COUNTS_ROWS else ()),
    )


def _best_options(scored: Sequence[tuple[MadeBodyLink, float]]) -> float:
    """The values added, the options of one choice the best alone (decision 125)."""
    best: dict[str, float] = {}
    total = 0.0
    for link, value in scored:
        if link.option is None:
            total += value
        else:
            choice = link.option.choice
            best[choice] = max(best.get(choice, 0.0), value)
    return total + sum(best.values())


def risks_a_land(card: dict) -> bool:
    """Whether a body the card makes is a land of yours as large as your lands are
    many."""
    return any(
        link.kind == ANIMATED and link.counts == "lands"
        for link in card_made_body_links(card)
    )


def made_bodies(card: dict, board: Board) -> Made:
    """The card's made bodies over a game, per seen copy (points of win chance): each
    link's points, added (each is a body of its own; one Army grows, :func:`_army`),
    the options of one choice the best alone."""
    scored, rows, left = [], [], []
    for link, value in _values(card, board):
        word = zero_word(card, link, board)
        if word:
            left.append(word)
            continue
        scored.append((link, value))
        rows += _row_read(link)
    asked = _best_options([(lk, asked_mana(card, lk, board)) for lk, _v in scored])
    theirs = [(lk, -value) for lk, value in scored if lk.theirs]
    return Made(
        value=_best_options([(lk, value) for lk, value in scored if not lk.theirs]),
        theirs=0 - _best_options(theirs),
        asked=asked,
        status=QUICK if rows else "",
        rows=tuple(dict.fromkeys(rows)),
        left=tuple(dict.fromkeys(left)),
    )
