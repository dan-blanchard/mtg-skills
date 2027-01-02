"""The body of a creature PUT INTO PLAY by a quick-pass reading (rows AB.1 to AB.7;
ADR-0070's amendment "a creature put into play has a body"): points of win chance
beside the arrivals number's events, for the links it read as events only.

The worth of a body arriving on own turn ``t`` is the sum over the own turns from ``t``
of the games going on, times the share of such creatures still out, times its rent
(``body_presence``). By the reading (:func:`way`):

* the card itself coming back (``paid``, ``cards``, ``trigger``) and dying to return
  (``dies``): one return a copy, at the counted share (``data/returns.json``), the
  card's OWN before its kind's (:func:`_share`), from the turns the card leaves play
  (CR 700.4; a new object, CR 400.7), its own printed body; a ``trigger`` that asks a
  price reads its own upper end (G578), a free one the free cards' ratio held at 1;
  Where the return's line has a count of its own (``own_counts``), the count is the
  returns, turn by turn, and no share is asked;
* craft (CR 702.167a, ``craft``): the artifact is cast at its own class's share and
  wait, the return comes at the counted share from the next own turn the mana fits, its
  body is the back face's; the materials given up are not charged;
* a spell that gives the return to another (``granted``, ``arrival``): your average
  creature kept (``protection_impact.kept_worth``);
* a put from hand, library or graveyard: your average graveyard creature;
* a creature that is gone with the turn (unearth, a put sacrificed at the next end
  step): half its round of that turn where it attacks or may block in it, nothing where
  it does neither (:func:`one_turn_share`).

Every figure is quick pass. A body that leaves the same turn, a return as no creature
and a return as another face stay unread; so does a put whose condition nobody
counts, and a creature mode of a spree card, which waits for its own cost.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import creature_body as cb
from mtg_utils._analysis.links import gates, having, own_counts, rare_conditions
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.arrivals_impact import _HASTE, _bound, _mix
from mtg_utils._analysis.links.boosts import P1P1
from mtg_utils._analysis.links.cast_turn import mode_cost
from mtg_utils._analysis.links.creature_body import _front_tree
from mtg_utils._analysis.links.deaths import ATTACHED_EVENT
from mtg_utils._analysis.links.impact import (
    arrival_class,
    comings,
    from_turn,
    leave_turns,
    printed_value,
    returns_input,
    stays_as,
)
from mtg_utils._analysis.links.labels import returns_itself
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.protection_impact import kept_worth
from mtg_utils._card_ir.crosswalk.boosts import counter_pt
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import is_self_enters_trigger
from mtg_utils._card_ir.paid_costs import split_id

if TYPE_CHECKING:
    from mtg_utils._analysis.links.enters import EnterLink
    from mtg_utils._analysis.links.impact import Board, Face

DIES = "dies"
PAID = "paid"
CARDS = "cards"
TRIGGER = "trigger"
#: The file's row for a return trigger that asks a price (no reading of its own).
TRIGGER_PAID = "trigger_paid"
CRAFT = "craft"
GRANTED = "granted"
ARRIVAL = "arrival"
WATCHED = "watched"
ATTACHED = "attached"
AVERAGE = "average"
#: Another copy of the card itself, found by its name: its own printed body.
COPY = "copy"
#: The card itself, in place of its discard by an opponent's effect: the same body.
DISCARDED = "discarded"
ANIMATED = "animated"
#: Its stay ends with the turn: the card itself (unearth, CR 702.84a), another creature.
UNEARTH = "unearth"
ONE_TURN_PUT = "one turn"
#: It dies and comes back face down, a 2/2 (CR 708.2a) until its morph cost is paid.
DOWN = "face down"
FACE_DOWN = "face down"
#: Barred from the fight while the card that put it there stays.
AFTER_ITS_CARD = "worth only the turns after the card that returned it has left"
#: It comes back from the graveyard as its other face (Garland, Knight of Cornelia).
OTHER_FACE = "other face"
#: The readings that put the card itself back: its own body, once a copy.
_ITSELF = (DIES, DOWN, PAID, CARDS, TRIGGER, CRAFT, UNEARTH, OTHER_FACE)
#: Of them, those the back face's body comes back in, and those whose share is that
#: of a return for mana (carried: nobody counted theirs apart).
_AS_THE_BACK = (CRAFT, OTHER_FACE)
_AS_PAID = (UNEARTH, OTHER_FACE)
#: The readings that give another creature its return (the file's ``kinds``).
_GIVEN = (GRANTED, ARRIVAL, ATTACHED)
_ROWS = {
    DIES: "AB.1",
    DOWN: "AB.1",
    PAID: "AB.2",
    CARDS: "AB.3",
    TRIGGER: "AB.4",
    CRAFT: "AB.5",
    GRANTED: "AB.6",
    ARRIVAL: "AB.6",
    WATCHED: "AB.6",
    ATTACHED: "AB.6",
    AVERAGE: "AB.7",
    COPY: ar.NAMED_ROW,
    DISCARDED: ar.ITS_DISCARD_ROW,
    ANIMATED: "AB.7",
    UNEARTH: "AB.8",
    ONE_TURN_PUT: "AB.9",
    OTHER_FACE: "AB.10",
}


def quick_row(reading: str) -> str:
    """The quick pass's row that reads the body of ``reading``."""
    return _ROWS[reading]


CAST = "cast"
GIVES_PERMANENT = "the permanent a cast from the graveyard gives up, its kind not told"
RETURN_DISCARDS = "the cards a cast from the graveyard discards"
RETURN_LIFE = "the life a cast from the graveyard pays"
#: The word of :func:`first_attacks`.
#: Said beside :data:`FIRST_ATTACKS` of a creature returned from your graveyard.
RETURNED_ATTACKS = (
    "LOW: an average creature stands for the one returned from your graveyard"
)
FIRST_ATTACKS = "the attack of the turn it comes, by the haste its line gives it"
REPEATS = "one return a copy: its repeats are not read (reads low)"
#: A card that returns itself is a new object each time (CR 400.7), so its own "when
#: this enters" line happens again (Haunted Dead's Spirit): no family counts that.
ENTERS_AGAIN = "its own line as it enters is not counted again at a return (reads low)"
PRICED_RETURN = (
    "its return trigger asks a price: its share is logged paid or not (reads high)"
)
#: A blitzed body's word: its one turn, and what it leaves unread.
ONE_TURN = "its body one turn's; the card it draws when it dies is unread (low)"
#: The two figures a reading asks beside the body, never added to it.
RETURN_MANA = "INFO: the mana the returns ask, its own negative figure, never added"
FROM_HAND = "INFO: the cards put from your hand, their own negative figure, never added"
MATERIALS = "the materials a craft exiles are not charged (reads high)"
#: The counters it arrives with, read in its size, and the turns stun counters hold it.
ITS_COUNTERS = "the counters it arrives with are in its size"
#: So of a Role put on it as it arrives (``EnterLink.role``: Not Dead After All).
ITS_ROLE = "the Role it arrives with is in its size"
HELD_DOWN = "tapped until its stun counters are gone: those turns read nothing"
_SIZED = {"P1P1": 1, "M1M1": -1}
#: What one +1/+1 counter adds, (power, toughness).
_PLUS_ONE = counter_pt(P1P1)
_STUN = "stun"
#: An instruction phase types nothing of.
_UNREAD_STEP = "Unimplemented"
_PUT_FROM_HAND = "hand"
NOBODY_COUNTS = "no points: its condition is counted by nobody"
MODE_WAITS = "no points: a creature mode of a spree card waits for its own cost"


def waits(link: EnterLink, card: dict) -> str:
    """Why a put of a creature has no points yet, ``""`` where nothing holds it."""
    # the card's own return has a counted share of its own, whatever it gives up; a line
    # the card's own log counts was seen to come (Briarbridge Patrol)
    if link.nobody_counts and not link.itself and link.own_use is None:
        return NOBODY_COUNTS
    # a spree mode asks its own cost beyond the card's (CR 702.172a)
    front = _front_tree(card)
    if (
        front
        and "Spree" in front.card_keywords
        and link.mode is not None
        and mode_cost(card, link.card, link.mode) is not None
    ):
        return MODE_WAITS
    return ""


def one_turn_share(link: EnterLink, card: dict) -> float:
    """Of the rent of a turn, what the creature ``link`` puts there collects in it: the
    whole of it but for one that is gone with the turn, half a round of attack or block
    by its row, or nothing (``arrivals_impact.fights_that_turn``)."""
    if not ar.stays_a_turn(link):
        return 1
    kind = UNEARTH if returns_itself(link) else ONE_TURN_PUT
    row = ar.one_turn_return(link, card) or qp.row(_ROWS[kind])
    return qp.factor(row) if ar.fights_that_turn(link, card) else 0


def way(link: EnterLink, card: dict) -> str:
    """The reading of a quick put's body, ``""`` for none."""
    # a creature that may neither attack nor block is no body of yours, for a turn or
    # for good
    fights = link.fights or link.fights_after
    put = link.creature and fights and link.delivery != "emblem"
    if put and not waits(link, card):
        if link.lasts and not link.returns_as:
            return UNEARTH if returns_itself(link) else ONE_TURN_PUT
        if link.returns_as == FACE_DOWN and link.own_death:
            return DOWN
        if link.returns_as == OTHER_FACE and link.graveyard and returns_itself(link):
            return OTHER_FACE if link.delivery == "activated" else ""
    if link.lasts or link.returns_as or not link.creature or not fights:
        still = link.animated and link.fights and not link.lasts
        return ANIMATED if still else ""
    # an emblem waits for its ultimate, which nothing counts; a card that begins the
    # game in play is its own body, the body number's
    if link.delivery in ("emblem", "begin_game") or waits(link, card):
        return ""
    if returns_itself(link):
        if link.own_death or link.comes_again:
            return "" if link.back_face else DIES
        if link.from_zone == "exile":
            front = _front_tree(card)
            return CRAFT if front and "Craft" in front.card_keywords else ""
        if link.delivery == "activated":
            return CARDS if link.gives_up else PAID
        return TRIGGER
    if link.names:
        return ""  # what a printed name names is on no tree
    if ar.its_own_discard(link):
        return DISCARDED
    if link.named_by == "holder":
        front = _front_tree(card)
        return GRANTED if front and front.is_type("Instant") else ARRIVAL
    if link.named_by == "trigger":
        return ATTACHED if ATTACHED_EVENT in link.unpriced else WATCHED
    return COPY if link.own_name else AVERAGE


def _cost(kind: str, link: EnterLink) -> int:
    """The mana one return asks: the ability's, or the trigger's payment."""
    if kind in (DIES, DOWN):
        return 0
    return link.pays if kind == TRIGGER else link.mana_in


def _share_row(kind: str, link: EnterLink | None) -> str:
    """The file's kind that answers how often ``kind`` comes back: a return trigger
    that asks a price has its own, an upper end (G578)."""
    if kind == DOWN:
        return DIES
    if kind in _AS_PAID:
        return PAID
    return TRIGGER_PAID if kind == TRIGGER and link and link.pays else kind


def _share(row_name: str, card: dict) -> float:
    """How often ``card`` comes back of the chances the model gives it: its OWN counted
    share where the file holds it (``by_card``, by oracle id; G758), its kind's pooled
    one where not."""
    row = returns_input()["kinds"][row_name]
    own = split_id(str(card.get("oracle_id") or ""))[0]
    return float(row.get("by_card", {}).get(own, row)["share"])


def _starts(kind: str, card: dict, board: Board) -> list[tuple[int, float]]:
    """``(turn, share)``: the own turns from which a return can be asked, each with the
    share of seen copies (among the games that reach it): the turns the card leaves
    play, or for a craft the turn after its cast at its own class's arrival."""
    cls = arrival_class(stays_as(card))
    # a sorcery is in the graveyard once cast, as an artifact can be crafted then
    if kind != CRAFT and cls != "instant or sorcery":
        return list(leave_turns(printed_value(card), board, "creature"))
    reaches = board.reaches
    casts = board.arrival.turns(printed_value(card), reaches, cls)
    return [
        (cast + 1, share * reaches[cast + 1])
        for cast, share in casts
        if cast + 1 < len(reaches)
    ]


def _held_on(asks: tuple[str, int, bool], board: Board, turn: int) -> float | None:
    """The counted chance on own turn ``turn`` of what a cast from the graveyard asks;
    the card itself is in the graveyard, so it is never the one it asks for."""
    return having.chance(asks[0], asks[1], board, turn, out=False, itself=False)


def _uncounted(link: EnterLink, board: Board) -> float:
    """The one condition value for a cast's condition (CR 601.3) no file counts."""
    if link.route != CAST or not link.conditional:
        return 1.0
    counted = link.asks is not None and _held_on(link.asks, board, 1) is not None
    return 1.0 if counted else board.conditional


def counted_face(link: EnterLink, card: dict, board: Board) -> Face | None:
    """The face whose own card counts the comings of ``link``, a return of the card as
    its other face (``back_face.counted``, a craft's ``Turning.crafted``), ``None`` for
    any other link: the creature that comes stands on the body's line
    (``back_face.presence``), on no second."""
    face = board.face
    if face is None or not face.comes or way(link, card) not in _AS_THE_BACK:
        return None
    return face


def returns(
    kind: str,
    cost: int,
    card: dict,
    board: Board,
    link: EnterLink | None = None,
) -> tuple[tuple[int, float], ...]:
    """Own turns and first returns on them, per seen copy (the readings that put the
    card itself back). A cast from the graveyard whose condition a file counts
    (``having``) is made on the first turn it holds: an event of the turn is asked
    anew each turn, a permanent of a kind as often as it was ever there."""
    asks = link.asks if link and link.route == CAST else None
    event = asks is not None and asks[0].startswith((having.GAINED, having.ENTERS))
    row = returns_input()["kinds"][_share_row(kind, link)]
    came = _share(_share_row(kind, link), card)
    reaches, last = board.reaches, len(board.reaches) - 1
    starts = _starts(kind, card, board)
    out: dict[int, float] = {}
    for start, share in starts:
        before = most = 0.0
        for turn in range(start, last + 1):
            fits = bp.share_at_least(board.on_turn(board.your_mana, turn), cost)
            at = turn + int(row["wait"])
            held = 1.0
            if asks is not None:
                held = _held_on(asks, board, min(at, last)) or 0.0
            most = max(most, fits)
            now = before + (most - before) * held if event else max(before, fits * held)
            if at <= last and reaches[start] > 0:
                out[at] = out.get(at, 0.0) + (
                    came * share * (now - before) * reaches[at] / reaches[start]
                )
            before = now
    ours = tuple(sorted(out.items()))
    if link is None:
        return ours
    asked = _evidence_asked(link, card)
    if not (asked and link.own_use is not None and link.own_use.holds):
        return own_counts.level(link, ours)
    # its log counts the deaths; the return is paid with evidence after each
    return tuple(
        (turn, n * rare_conditions.evidence(asked, turn))
        for turn, n in own_counts.level(link, ours)
    )


def _evidence_asked(link: EnterLink, card: dict) -> int:
    """The evidence a return collects as its own trigger resolves ("exile it and collect
    evidence 4. If you do, return this card ..."), 0 where it asks none."""
    at = gates.unit_of(card, link)
    if at is None:
        return 0
    return sum(
        int(getattr(one.node, "amount", 0))
        for one in at[0].units[at[1]].effects
        if tag_of(one.node) == "CollectEvidence"
    )


def arrives_with(link: EnterLink) -> tuple[int, int]:
    """(the +1/+1 counters less the -1/-1 ones, a Role's +1/+1 as one; the stun
    counters) the put creature enters with, where the tree fixes their number (CR
    122.6)."""
    held = tuple(zip(link.counters, link.counter_amounts, strict=False))
    return (
        link.role + sum(_SIZED.get(kind, 0) * n for kind, n in held),
        sum(n for kind, n in held if kind == _STUN),
    )


def _all_read(link: EnterLink) -> bool:
    return all(
        n and (kind in _SIZED or kind == _STUN)
        for kind, n in zip(link.counters, link.counter_amounts, strict=False)
    )


def _grown_by(turn: int, counters: int) -> float:
    """What ``counters`` +1/+1 counters add, from own turn ``turn`` on, to the average
    creature you have (``boost_impact.average_gain``: the counter number's own step);
    below 0, what as many -1/-1 counters take (stated, either way; its player brings
    back none it would kill, CR 704.5f)."""
    mix = bi.boost_inputs()["mix"]["board"]
    at = str(min(max(turn, 1), max(int(t) for t in mix)))
    power, toughness = _PLUS_ONE
    return bi.average_gain(mix[at], int(at), (counters * power, counters * toughness))


def body_worth(
    body: cb.CreatureBody,
    card: dict,
    board: Board,
    turn: int,
    *,
    tapped: bool = False,
    one_turn: bool = False,
    held_down: int = 0,
) -> float:
    """``W(t)``: what ``body``, arriving on own turn ``turn``, is worth over the rest
    of the game; ``tapped`` takes row B5.2's share of its first turn's rent off (it is
    untapped unless the text says so, CR 110.5b); ``held_down`` stun counters each
    take one untap step (CR 122.1d), so it neither attacks nor blocks on as many own
    turns after that one."""
    on = bp.read_on(board)
    if turn >= len(on.reaches) or on.reaches[turn] <= 0:
        return 0.0

    def rent(at: int) -> float:
        return sum(points for _src, _part, points in bp.rents_on(body, board, at))

    if one_turn:
        return rent(turn)  # it leaves at the end of the turn (CR 702.152a)
    stay = from_turn(turn, on, "creature", 0, printed_value(card), 1 / on.reaches[turn])
    total = sum(
        weight * rent(at) for at, weight in stay if not turn < at <= turn + held_down
    )
    if tapped:
        total -= qp.factor(qp.row(bp.TAPPED_ROW)) * rent(turn)
    return total


def _misses_a_block(link: EnterLink) -> bool:
    """It comes tapped and can't block on the opponent's next turn. One that comes
    tapped AND ATTACKING has its half round all the same: the attack (CR 508.4), for
    the block."""
    return link.tapped and not link.attacking


def _down_worth(card: dict, board: Board, turn: int) -> float:
    """What ``card``, back face down on own turn ``turn``, is worth: a 2/2's rent (CR
    708.2a) and, on the share of turns its morph cost fits the mana, its printed body's
    (HIGH: the mana is not charged; the one body in both)."""
    from mtg_utils._analysis.links import face_down as fd

    turned = fd.turning(card)
    down, body = fd._down()  # noqa: SLF001
    worth = body_worth(body, down, board, turn)
    if turned is None or not worth:
        return worth
    up = fd.turned_up(turned[1], board, turn, arrives=False)
    return worth * (1 - up) + up * body_worth(cb.card_body(card), card, board, turn)


def _after_its_card(card: dict, board: Board, turn: int) -> float:
    """Of an average creature's rents from own turn ``turn`` on, the share that falls
    after ``card``, out since that turn, has left; the two leave independently."""
    on = bp.read_on(board)
    if turn >= len(on.reaches) or on.reaches[turn] <= 0:
        return 0.0
    start = 1 / on.reaches[turn]
    stay = from_turn(turn, on, "creature", 0, printed_value(card), start)
    whole = sum(weight for _at, weight in stay)
    both = sum(w * w * on.reaches[turn] / on.reaches[at] for at, w in stay)
    return 1 - both / whole if whole else 0.0


def _leaves_after(turn: int, card: dict, on: Board) -> list[tuple[int, float]]:
    """The own turns on which a creature of ``card``'s cost that comes on own turn
    ``turn`` has left, each with the share of the games that reach it it goes in."""
    start = 1 / on.reaches[turn] if on.reaches[turn] > 0 else 0.0
    stay = dict(from_turn(turn, on, "creature", 0, printed_value(card), start))
    out: list[tuple[int, float]] = []
    for at, there in stay.items():
        if at + 1 >= len(on.reaches) or on.reaches[at] <= 0:
            continue
        reach = on.reaches[at + 1] / on.reaches[at]
        out.append((at + 1, max(0.0, there * reach - stay.get(at + 1, 0.0))))
    return out


def _back_too_soon(
    turns: list[tuple[int, float]], card: dict, board: Board
) -> list[tuple[int, float]]:
    """Of the counted ``turns``' returns, those that come while the body number has no
    copy gone that has not come back: such a copy left sooner than a creature of its
    cost does, and the body it had is read at that creature's stay (``body_presence``).
    A copy discarded or milled was never in play: read low by those."""
    on = bp.read_on(board)
    gone = dict(leave_turns(printed_value(card), board, "creature"))
    back, waiting = dict(turns), 0.0
    out: list[tuple[int, float]] = []
    for turn in range(1, len(on.reaches)):
        if on.reaches[turn - 1] > 0:
            waiting *= on.reaches[turn] / on.reaches[turn - 1]
        waiting += gone.get(turn, 0.0)
        count = back.get(turn, 0.0)
        due = min(count, waiting)
        waiting -= due
        if count > due:
            out.append((turn, count - due))
        # one that comes too soon leaves in the place of the body it had
        for at, share in _leaves_after(turn, card, on) if due else ():
            gone[at] = gone.get(at, 0.0) + due * share
    return out


def _again(
    turns: list[tuple[int, float]], card: dict, board: Board
) -> list[tuple[int, float]]:
    """``turns``' returns and those after them, of a card that comes back from its next
    death too (``EnterLink.comes_again``): each returned body leaves as one of its cost
    does, and comes back at the same counted share, on the own turn after."""
    on = bp.read_on(board)
    share = _share(DIES, card)
    out, last = dict(turns), dict(turns)
    for _ in on.reaches:
        after: dict[int, float] = {}
        for turn, count in last.items():
            for at, gone in _leaves_after(turn, card, on):
                after[at] = after.get(at, 0.0) + count * gone * share
        for turn, count in after.items():
            out[turn] = out.get(turn, 0.0) + count
        last = after
    return sorted(out.items())


def _own_returns(
    kind: str, link: EnterLink, card: dict, board: Board
) -> tuple[float, float] | None:
    """(returns, points) of the card itself coming back; ``None`` where its body is
    unread."""
    if counted_face(link, card, board) is not None:
        return comings(card, board), 0.0
    if kind == DOWN:
        turns = returns(DIES, 0, card, board, link)
        points = sum(x * _down_worth(card, board, t) for t, x in turns)
        return sum(x for _t, x in turns), points
    body = cb.back_body(card) if kind in _AS_THE_BACK else cb.card_body(card)
    brief = link.one_turn or bool(link.lasts)
    if bp.unread(body):
        return None
    grown, stunned = arrives_with(link)
    if grown:
        body = bi.grown_body(bp.usual(body), grown, _PLUS_ONE)
        if (body.toughness or 0) <= 0:
            return None
    held = _uncounted(link, board) * ar.die_share(link)
    turns = [
        (t, x * held) for t, x in returns(kind, _cost(kind, link), card, board, link)
    ]
    counted = link.own_use is not None and link.own_use.holds
    if link.comes_again and not counted:
        turns = _again(turns, card, board)
    points = one_turn_share(link, card) * sum(
        x
        * body_worth(
            body,
            card,
            board,
            t,
            tapped=_misses_a_block(link),
            one_turn=brief,
            held_down=stunned,
        )
        for t, x in turns
    )
    # one card stands once: the first body's rents on the turns after such a death
    if counted:
        twice = _back_too_soon(turns, card, board)
    else:
        early = _past_its_leavings(kind, card)
        twice = [(t, early * x) for t, x in turns if early]
    if twice and arrival_class(stays_as(card)) != "instant or sorcery":
        front = cb.card_body(card)
        points -= sum(x * body_worth(front, card, board, t) for t, x in twice)
    return sum(x for _t, x in turns), points


def came_back(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """The returns of the card itself from the graveyard as the face it was cast as that
    meet its own trigger on entering, ``(turn, count)`` per seen copy, as its body's
    number counts them (:func:`_own_returns`)."""
    out: dict[int, float] = {}
    for one in ar.counted_links(card):
        # (asked before its line's count is: the count of a line the card's arrival sets
        # off asks for these returns, ``own_counts.on``)
        if (kind := way(one, card)) not in _ITSELF or not _enters_again(kind, card):
            continue
        link = ar.as_it_stands(own_counts.on(card, one, board))
        held = _uncounted(link, board) * ar.die_share(link)
        for turn, count in returns(kind, _cost(kind, link), card, board, link):
            out[turn] = out.get(turn, 0.0) + count * held
    return tuple(sorted(out.items()))


def _past_its_leavings(kind: str, card: dict) -> float:
    """Of the returns of a card that dies to return, the share of copies the body number
    holds in play still: a card counted to come back more often than a creature of its
    mana value leaves (Infernal Vessel, .71 of its casts for .53) died that much more
    often, and its first body is read at the average stay (``body_presence``). 0 for
    any other kind: such a card may have been discarded or milled, never in play."""
    came = _share(DIES, card) if kind == DIES else 0.0
    return 1 - 1 / came if came > 1 else 0.0


def _by_profile(
    kind: str, link: EnterLink, card: dict, board: Board, events: float
) -> float:
    """``events`` arrivals of another creature, each at its worth on the turns the
    link's uses fall (``arrivals_impact.use_plan``)."""
    profile = ar.use_plan(link, card, board).profile
    total = sum(x for _t, x in profile)
    if total <= 0:
        return 0.0
    bound = _bound(link)[0]
    grown = max(arrives_with(link)[0], 0)
    held = one_turn_share(link, card)

    def worth(turn: int) -> float:
        if kind == ONE_TURN_PUT:
            # one turn's rent; the counters it arrives with are unread on a body that
            # leaves at the end of the turn (low)
            mix = _mix(ar.supply_cell("yours", turn), bound)
            return held * sum(
                share * bp.rent("yours", body, turn)
                for body, share in mix.items()
                if body in bp.body_presence_input()["kinds"]["yours"]
            )
        more = _grown_by(turn, grown) if grown else 0.0
        if kind in (COPY, DISCARDED):
            own = cb.card_body(card)
            tapped = _misses_a_block(link)
            return body_worth(bp.usual(own), card, board, turn, tapped=tapped)
        if kind in (AVERAGE, ANIMATED):
            mix = _mix(ar.supply_cell("yours", turn), bound)
            after = _after_its_card(card, board, turn) if link.fights_after else 1.0
            return (ar.average_worth(mix, turn) + more) * after
        return kept_worth(board, turn) + more

    return events * sum(x * worth(t) for t, x in profile) / total


def _with_counters(
    got: ar.LinkArrived, link: EnterLink, card: dict, board: Board
) -> ar.LinkArrived:
    """A sized put with the +1/+1 or -1/-1 counters it brings, on each arriving creature
    ("return target nonlegendary creature card ... with a -1/-1 counter on it"); a
    Role's raise that comes later (:attr:`EnterLink.role_later`) from that turn on."""
    grown = arrives_with(link)[0]
    if not (got.events.presence and got.events.yours_creature and grown):
        return got
    profile = ar.use_plan(link, card, board).profile
    total = sum(x for _t, x in profile)
    if total <= 0:
        return got
    more = sum(x * _grown_by(t + link.role_later, grown) for t, x in profile) / total
    points = got.events.presence + got.events.yours_creature * more
    marks = tuple(
        ITS_COUNTERS if m == ar.ENTERS_WITH and _all_read(link) else m
        for m in got.marks
    )
    return got._replace(events=got.events._replace(presence=points), marks=marks)


def link_arrived(
    link: EnterLink,
    card: dict,
    board: Board,
    *,
    timed: bool = ar.TIMED,
    repeat: ar._Repeat | None = None,
) -> ar.LinkArrived:
    """``arrivals_impact.link_arrivals`` with the put creature's body where the quick
    pass read the link as events alone; every other reading unchanged."""
    link = ar.as_it_stands(own_counts.on(card, link, board))
    got = ar.link_arrivals(link, card, board, timed=timed, repeat=repeat)
    read = not got.status or bool(got.events.presence)
    if read or (got.status != qp.QUICK and not (link.lasts or link.fights_after)):
        return _with_counters(got, link, card, board)
    kind = way(link, card)
    if not kind:
        why = waits(link, card) if link.creature else ""
        return got._replace(marks=(*got.marks, why)) if why else got
    marks: list[str] = []
    if kind in _ITSELF:
        own = _own_returns(kind, link, card, board)
        if own is None:
            return got
        events, points = own
        counted = link.own_use is not None and link.own_use.holds
        marks += [REPEATS] if kind == PAID and not counted else []
        marks += [link.returns_as] if kind == DOWN else []
        marks += [PRICED_RETURN] if _share_row(kind, link) == TRIGGER_PAID else []
        marks += [ONE_TURN] if link.one_turn else []
        marks += [MATERIALS] if kind == CRAFT else []
        # (on a board that reads own counts the line itself holds them:
        # ``own_counts.on``)
        held = board.own_counts and own_counts.of(card) is not None
        marks += [ENTERS_AGAIN] if _enters_again(kind, card) and not held else []
    else:
        events = got.events.yours_creature
        if kind in _GIVEN:
            events *= float(returns_input()["kinds"][kind]["share"])
        points = _by_profile(kind, link, card, board, events)
    if not events:
        return got
    marks += [AFTER_ITS_CARD] if link.fights_after else []
    face = counted_face(link, card, board)
    row = qp.row(face.row if face else _ROWS[kind])
    marks += [ITS_ROLE] if link.role else []
    if link.counters:
        # a -1/-1 counter is read on the card's own body alone
        read = _all_read(link) and (kind in _ITSELF or arrives_with(link)[0] > 0)
        marks += [ITS_COUNTERS if read else ar.ENTERS_WITH]
        marks += [HELD_DOWN] if read and arrives_with(link)[1] else []
    inputs = (*got.inputs, (str(row["id"]), qp.QUICK))
    # the first mark is the events-only row's: the body's row takes its place, but
    # beside the row that says how the turn is read
    kept = got.marks if ar.one_turn_return(link, card) else got.marks[1:]
    # its one turn, and the attack its haste makes, are what the row reads
    said = (ar.EVENTS_ONLY, *((ar.LASTS, ar.HASTE) if ar.stays_a_turn(link) else ()))
    return got._replace(
        events=got.events._replace(yours_creature=events, presence=points),
        presence_status=qp.QUICK,
        marks=(
            str(row["mark"]),
            *(m for m in kept if m not in said),
            *marks,
        ),
        inputs=inputs,
        presence_inputs=inputs,
    )


def first_attacks(card: dict, board: Board) -> float:
    """The opponent's life points the creatures ``card`` puts there with haste deal the
    turn they come ("Return target Saga card ... It gains haste until end of turn":
    Rydia, Summoner of Mist), per seen copy, each the average creature's first attack
    (``boost_impact.first_attack_life``; row B6b.2). None of a creature gone with the
    turn, whose points are that one attack (:func:`one_turn_share`), nor of the card
    itself, whose haste is the boosts family's. The best of an ability's modes."""
    units: dict[str, float] = {}
    for link in ar.links_on(card, board):
        if _HASTE in link.grants and not (link.itself or link.lasts):
            came = link_arrived(link, card, board).events.yours_creature
            key = link.unit or link.ability
            life = came * _over_its_uses(link, card, board) if came else 0.0
            units[key] = max(units.get(key, 0.0), life)
    return sum(units.values())


def attacks_of_one_returned(card: dict, board: Board) -> bool:
    """Whether a creature :func:`first_attacks` counts comes back from your graveyard:
    the average creature stands for one its player picked."""
    return any(
        _HASTE in link.grants
        and not (link.itself or link.lasts)
        and link.from_zone == "graveyard"
        for link in ar.links_on(card, board)
    )


def _over_its_uses(link: EnterLink, card: dict, board: Board) -> float:
    """``boost_impact.first_attack_life`` over the own turns ``link``'s uses fall on."""
    profile = ar.use_plan(link, card, board).profile
    total = sum(x for _t, x in profile)
    return sum(x * bi.first_attack_life(t) for t, x in profile) / total if total else 0


def nothing_to_read(link: EnterLink, card: dict) -> bool:
    """Whether the put creature's body is read, and is nothing: it stays one turn and
    neither attacks nor blocks in it (:func:`one_turn_share`). An instruction of the
    line that the parse leaves unread may give it haste: then nobody has read it."""
    unread = _UNREAD_STEP in link.with_effects
    return one_turn_share(link, card) == 0 and not unread


def _enters_again(kind: str, card: dict) -> bool:
    """Whether a return of the card itself, as the face it was cast as, meets a trigger
    of its own on entering."""
    front = _front_tree(card)
    if front is None or kind == DOWN or kind in _AS_THE_BACK:
        return False
    return any(map(is_self_enters_trigger, front.units))


def reads_the_back(card: dict, board: Board) -> bool:
    """Whether a return of ``card`` as its other face (a craft, CR 702.167a) has that
    creature's points: the back is counted by the arrivals number."""
    return any(
        way(link, card) in _AS_THE_BACK
        and link_arrived(link, card, board).events.presence > 0
        for link in ar.links_on(card, board)
    )


def arrivals(card: dict, board: Board) -> ar.Arrived:
    """``arrivals_impact.arrivals`` with the bodies (:func:`link_arrived`)."""
    return ar.arrivals(card, board, read=link_arrived)


def asked(card: dict, board: Board) -> tuple[float, float]:
    """(the mana that had a use the returns ask, the cards put from your hand), per
    seen copy, the best of an ability's modes and abilities added."""
    units: dict[str, tuple[float, float]] = {}
    for link in ar.links_on(card, board):
        got = link_arrived(link, card, board)
        kind = way(link, card)
        if got.status != qp.QUICK or not got.events.presence:
            continue
        mana = cards = 0.0
        if kind in _ITSELF:
            cost = _cost(kind, link)
            mana = _uncounted(link, board) * sum(
                x * cost * tapped_price_on(t, "use")
                for t, x in returns(kind, cost, card, board, link)
            )
        elif link.from_zone == _PUT_FROM_HAND and not link.itself:
            cards = got.events.yours_creature
        key = link.unit or link.ability
        best = units.get(key, (0.0, 0.0))
        units[key] = (max(best[0], mana), max(best[1], cards))
    return (
        sum(mana for mana, _cards in units.values()),
        sum(cards for _mana, cards in units.values()),
    )


def price(card: dict, board: Board) -> tuple[float, float, float]:
    """(the cards of your hand, the life, the permanents) a cast from your graveyard
    gives up beside its mana, per seen copy, as often as it is made."""
    cards = life = permanents = 0.0
    for link in ar.links_on(card, board):
        if link.route != CAST:
            continue
        returned = link_arrived(link, card, board).events.yours_creature
        cards += returned * link.gives_cards
        life += returned * link.gives_life
        permanents += returned * link.gives_permanents
    return cards, life, permanents


__all__ = [
    "FROM_HAND",
    "GIVES_PERMANENT",
    "MATERIALS",
    "PRICED_RETURN",
    "REPEATS",
    "RETURN_MANA",
    "arrivals",
    "asked",
    "body_worth",
    "link_arrived",
    "price",
    "reads_the_back",
    "returns",
    "way",
]
