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
family's Aura lock, G231.2). A tax and a condition are unsized with their words.

A GROUP'S STATIC ("Creatures with flying can't attack you or block creatures you
control") holds their creatures of the kind that are there as the card comes, for as
long as it stays: ``sum_a arrivals(a) x P x theirs(a) x nm`` (``Board.spread``, the
card's own casts). LOW: those that come later are held too. Where the board has no
share for whom it names it keeps its word.

THE LOCKED BODY, IN POINTS (:func:`body_locked`, batch B3, the row ``B3.5``; the
coordinator's G434 (9)): what an Aura's lock takes from THEIR average body, on the turn
``a`` of its cast (an Aura that locks an opposing creature is held for one as a removal
spell is: that class's arrival, ``Board.arrival``; stated): ``held x kill_level x
sum_a A(a) x sum_k m_k(a) x W(k, a)``. ``m_k``
is ``boost_inputs.json``'s mix of a board's creatures by kind (yours, read as theirs:
one pool, stated), ``r`` ``body_presence.json``'s ``kinds.theirs`` stock (one body
fewer at the end of your own turn: its rent over the turns it would have stayed; an
Aura is gone with its bearer, as the boost family reads one). ``W`` is what the lock
stops: all of ``r_k`` where it can neither attack nor block (both restricted; kept
tapped, CR 508.1a, 509.1a; no creature any more), else ``r_k`` less the body it leaves:
one of the size the card sets (its kind "neither", by its band) or its own, less
defender's measured stock where it can't attack (CR 702.3b) or has power 0. A lock that
stops only its block, or only its abilities, reads no points, with its word. ``W`` is
never below 0 for a kind (its player picks what a lock goes on), and an Enchant line
that narrows the creature beyond "creature" or who controls it reads no points
(:data:`NARROWING_UNREAD`; the events are not narrowed by it). An Aura that only keeps
its creature from untapping has the link :data:`~mtg_utils._analysis.links.locks.KEPT`
for its points, with no event here. A creature
the same card's removal number already removes is that number's (one body, one family):
points, events and turns alike keep the share of the casts it does not
(``arrivals_impact.not_removed``). A killed creature stays gone, a
lock ends when its Aura does: the points are that times ``s``, the share of the turns
from its cast to the game's end that a lock Aura is still out (:func:`lock_inputs`,
``data/lock_auras.json``: measured over the casts that LANDED, the level per cast
already holding those that failed, of the lock Auras that do not remove the creature
themselves; a LOWER END on the ones that do; G441, G451, G453). Every cast of all of
them picks the removal spell's arrival above. LOW where the creature left first. Never
a creature REMOVED (decision 13). Every status QUICK PASS.

An either side's lock is counted on the opponents' side and yours is left with
:data:`OWN_LOCK` (the owner's "keep own-target uses": the link keeps both). Each
part's status: STATED on the limited board (a stated reading on its own inputs),
QUICK PASS on Brawl and Commander (stated on carried inputs).
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import how_many
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import tap_impact as ta
from mtg_utils._analysis.links.arrivals_impact import not_removed
from mtg_utils._analysis.links.boost_impact import (
    BESTOWED_NO_MORE,
    _castings,
    _mana_fits,
    _turn_key,
    arrival_rows,
    bestow_cost,
    boost_inputs,
)
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.deaths import ability_mana
from mtg_utils._analysis.links.impact import (
    LIMITED,
    arrival_class,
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
    EVENTLESS,
    KEPT,
    RIDES,
    STATIC,
    LockLink,
    card_lock_links,
)
from mtg_utils._analysis.links.protection_impact import _kinds, _on_cell
from mtg_utils._analysis.links.taps import ATTACHED as KEPT_BY_ATTACHED
from mtg_utils._analysis.links.taps import KEEPS_DOWN, card_tap_links
from mtg_utils._card_ir.crosswalk.reads import list_field, settap_state, tag_of
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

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
#: Why a sized lock takes no points (:func:`body_locked`).
BLOCK_ONLY = "unsized: it still attacks: what its blocks are worth is not measured"
BLANK_ONLY = "unsized: only its abilities are gone: what they are worth is not measured"
#: The words the rows read (``quick_pass.json``' ``word``).
LOCKED_BODY = "an Aura's lock: their average body's stock, less what it leaves"
RIDES_A_LOCK = "a second static on a locked creature: one event with the lock"
#: The rows (``data/quick_pass.json``).
LOCKED_ROW, RIDES_ROW = "B3.5", "B3.6"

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
    BLOCK_ONLY,
    BLANK_ONLY,
)

STATED = "stated"
#: The quick pass's status (``families.RANK``): ranked worst of all.
QUICK = "quick pass"

_THEIRS = "theirs"
_DEFENDER = "defender"
#: The sides counted as the opponents': theirs, either side's one creature, a
#: target player's (the taps family's offer 1 (a)).
_COUNTED_SIDES: frozenset[str] = frozenset({_THEIRS, "either", "target_player"})
#: The parts each kind of lock counts in.
_PARTS: dict[str, tuple[str, ...]] = {
    ATTACK: ("attack",),
    BLOCK: ("block",),
    BOTH: ("attack", "block"),
    ABILITIES: ("blanked",),
    RIDES: (),
    KEPT: (),
}


@dataclass(frozen=True)
class LinkLocked:
    """One link's events over a game on one board, per seen copy: ``events`` in
    each of :data:`_PARTS`' units of its kind, ``turns`` an attached lock holds;
    ``word`` why it counts 0 (``""`` where sized)."""

    events: float = 0.0
    turns: float = 0.0
    word: str = ""


def _names_the_group(link: LockLink, board: Board) -> bool:
    """Whether a lasting lock of a group says whom it holds by a share of their
    creatures the board counts (those that fly, those of even mana value)."""
    return link.what in _PARTS and bool(link.narrowed) and board.reads(link.narrowed)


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
    if link.held == STATIC and not _names_the_group(link, board):
        return GROUP_STATIC
    if link.held == ATTACHED and stays_as(card) == "creature":
        better = _better_bestowed(card, link, board)
        return BESTOW if better else BESTOWED_NO_MORE
    if not board.reads(link.narrowed):
        return NARROWING_UNREAD
    if link.held == ATTACHED and not not_removed(card, board):
        return ta.ALREADY_REMOVED
    if link.what == KEPT:
        return body_locked(card, board).word
    return ""


def _attached_locks(card: dict, board: Board) -> list[LockLink]:
    """The card's sized locks of the creature it is attached to."""
    return [
        link
        for link in card_lock_links(card)
        if link.what not in EVENTLESS
        and link.held == ATTACHED
        and not zero_word(card, link, board)
    ]


def _keeps_down(card: dict, board: Board) -> float:
    """The share of casts whose creature the card keeps tapped by a static on it (the
    taps family's: 1 where it taps the creature itself, else the chance it finds a
    tapped one, ``tap_impact.bearer_tapped``); 0 for no such static."""
    return max(
        (
            ta.bearer_tapped(card, link, board)
            for link in card_tap_links(card)
            if link.verb == KEEPS_DOWN
            and link.kept_by == KEPT_BY_ATTACHED
            and not ta.zero_word(card, link, board)
        ),
        default=0.0,
    )


def share_reads(card: dict, unit: str, board: Board) -> bool:
    """Whether each tap of the ability ``unit`` (``<face>|<index>``) is one the share of
    :func:`body_locked` is made of: the static that keeps the creature it is attached
    to tapped, and the card's own tap of that creature. Such a tap stands in the lock's
    points already. An Aura that locks by other words alone (Honest Work's 1/1 without
    abilities) reads no tap."""
    if not _keeps_down(card, board):
        return False
    taps = [link for link in card_tap_links(card) if link.unit == unit]
    its_own = ta.bearer_taps(card)
    return bool(taps) and all(
        link in its_own
        or (link.verb == KEEPS_DOWN and link.kept_by == KEPT_BY_ATTACHED)
        for link in taps
    )


@dataclass(frozen=True)
class BodyLocked:
    """What a card's Aura takes from the opposing body it locks, per seen copy:
    ``value`` in points of win chance, its ``status`` (quick pass, ``""`` for none) and
    the ``word`` of a lock that takes none."""

    value: float = 0.0
    status: str = ""
    word: str = ""


@functools.cache
def lock_inputs() -> Mapping[str, Any]:
    """The counts over the lock Auras' casts (``data/lock_auras.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/bodies-made-locked/counts/write_inputs.py``
    from ``counts.py``'s output, named with its sha256): ``held_share``, the share
    of the turns from a cast that landed to the game's end its Aura is still out (the
    lock Auras that do not remove the creature), and the two arrival classes' sums of
    differences over every cast of all of them; measured on limited, carried to Brawl
    and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/lock_auras.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _stock(kind: str, turn: int) -> float:
    """``r_k(t)`` of THEIR creature of ``kind``: one fewer at the end of your own turn
    ``turn`` (``body_presence.json``' ``kinds.theirs``), past the last rated turn that
    turn's (stated)."""
    cells = bp.body_presence_input()["kinds"][_THEIRS][kind]
    return float(cells[str(min(turn, bp.rated_turns()))]["r"])


def _removal_rows(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """``A(a)``: the share of seen copies cast on each own turn as a removal spell of
    the card's mana value is (``arrivals_impact.arrival_rows``, that class's)."""
    return tuple(
        (turn, share * board.reaches[turn])
        for turn, share in board.arrival.turns(
            printed_value(card), board.reaches, arrival_class("removal_spell")
        )
    )


def _left_worth(kind: str, turn: int, left: LockLink | None, *, fights: bool) -> float:
    """What a locked creature of ``kind`` is still worth to its player at the end of
    your own turn ``turn``: a body of the size the card sets, else its own kind; less
    defender's measured stock where it can't attack (each beside its own)."""
    defender = bp.KEYWORD_COLUMNS[_DEFENDER]
    if left is None or left.left_size is None:
        lost = 0.0 if fights else bp.keyword_stock(_THEIRS, defender, turn)
        return _stock(kind, turn) + lost
    lost = 0.0 if fights else bp.keyword_stock_of(_THEIRS, defender, turn)
    power = left.left_power or 0
    body = CreatureBody(creature=True, power=power, toughness=left.left_size - power)
    return bp.stock_of(_THEIRS, body, turn) + lost


def body_locked(card: dict, board: Board) -> BodyLocked:
    """The points of win chance ``card``'s Aura takes from the opposing creature it
    locks, over a game on ``board``, per seen copy (the module docstring's formula)."""
    locks = _attached_locks(card, board)
    kept = _keeps_down(card, board)
    if not locks and not kept:
        return BodyLocked()
    if any(link.host_narrowed for link in card_lock_links(card)):
        return BodyLocked(word=NARROWING_UNREAD)
    stops = {part for link in locks for part in _PARTS[link.what]}
    left = next(iter(locks), None)
    gone = left is not None and not left.left_creature
    held_whole = gone or {"attack", "block"} <= stops
    whole = bool(kept) or held_whole
    fights = left is None or not (
        "attack" in stops or left.left_defender or left.left_power == 0
    )
    if not whole and fights and (left is None or left.left_size is None):
        return BodyLocked(word=BLOCK_ONLY if "block" in stops else BLANK_ONLY)
    held = board.timed_takes(((_THEIRS, board.opponents),), 1, 1) * board.kill_level
    if not held_whole and kept:
        held *= kept
    points = 0.0
    for turn, share in _removal_rows(card, board):
        # never below 0 for a kind: its player picks what a lock goes on
        taken = {
            kind: max(
                0.0,
                _stock(kind, turn)
                - (0.0 if whole else _left_worth(kind, turn, left, fights=fights)),
            )
            for kind in _kinds()
        }
        mix = boost_inputs()["mix"]["board"][_turn_key(turn)]
        points += share * held * _on_cell(mix, taken)
    share = not_removed(card, board) * (1 - _freed(card, board))
    return BodyLocked(points * share * lock_inputs()["held_share"]["value"], qp.QUICK)


def freed_for(node: object) -> int:
    """The mana an ability asks that an Aura's static hands the creature it is on and
    that untaps it ("Enchanted creature has '{6}: Untap this creature'"), 0 for none."""
    held = list_field(getattr(node, "affected", None), "properties")
    if not any(tag_of(p) == "EnchantedBy" for p in held):
        return 0
    for change in list_field(node, "modifications"):
        made = getattr(change, "definition", None)
        effect = getattr(made, "effect", None)
        if (
            tag_of(change) == "GrantAbility"
            and tag_of(effect) == "SetTapState"
            and settap_state(cast("Any", effect)) == "Untap"
        ):
            return ability_mana(getattr(made, "cost", None))
    return 0


def _freed(card: dict, board: Board) -> float:
    """The share of the Aura's turns on which its creature's controller pays to untap
    it (:func:`freed_for`): the turns with that much mana (counted, yours for theirs),
    at the share of the time mana is spare (``Board.spare_mana``)."""
    price = max(
        (freed_for(unit.node) for tree in trees_for(card) for unit in tree.units),
        default=0,
    )
    if not price:
        return 0.0
    rows = bp.weights(card, board)
    paid = sum(
        weight * sum(p for n, p in how_many.x_paid(price - 1, 1, board, turn) if n)
        for turn, weight in rows
    )
    return board.spare_mana * paid / sum(weight for _turn, weight in rows)


def _better_bestowed(card: dict, link: LockLink, board: Board) -> bool:
    """Whether a bestow card's lock is worth more than its creature, over the own turns
    it is cast and its bestow cost fits your mana: what it takes from the body it locks,
    for the share of the turns an Aura stays on, then the printed body once that
    creature has left (CR 702.103f), against the body cast at once: the better of the
    two castings, never both (``boost_impact._bestowed``, decisions 156 and 167). True
    where a side is unread."""
    cost = bestow_cost(card)
    if cost is None or link.left_size is None or bp.unread(bp.card_body(card)):
        return True
    fights = not (link.left_defender or link.left_power == 0)

    def taken(turn: int) -> float:
        mix = boost_inputs()["mix"]["board"][_turn_key(turn)]
        worth = {
            kind: max(
                0.0, _stock(kind, turn) - _left_worth(kind, turn, link, fights=fights)
            )
            for kind in _kinds()
        }
        return _on_cell(mix, worth) * float(lock_inputs()["held_share"]["value"])

    cast_on = dict(arrival_rows(card, board))
    more = (
        cast_on.get(turn, 0.0)
        * _mana_fits(cost, board, turn)
        * (taken(turn) + after - creature)
        for turn, creature, after in _castings(card, board, ())
    )
    return sum(more) > 0


def link_locked(card: dict, link: LockLink, board: Board) -> LinkLocked:
    """``link``'s events over a game on ``board``, per seen copy: 0 with its word
    where the number leaves it unsized (:func:`zero_word`)."""
    word = zero_word(card, link, board)
    if word:
        return LinkLocked(word=word)
    mana_value, stays = printed_value(card), stays_as(card)
    players = 1 if link.one_player else board.opponents
    if link.held == STATIC:
        return LinkLocked(
            events=board.names(link.narrowed)
            * players
            * sum(
                share * sum(n * q for n, q in board.spread(_THEIRS, turn))
                for turn, share in arrival_rows(card, board)
            )
        )
    held = board.timed_takes(((_THEIRS, players),), board.names(link.narrowed), 1)
    alone = not_removed(card, board) if link.held == ATTACHED else 1.0
    return LinkLocked(
        events=cast_by(mana_value, board, stays) * held * alone,
        turns=turns_out(mana_value, board, stays, 1) * alone,
    )


def kept_from(card: dict, face: str, unit: int) -> tuple[object, object] | None:
    """The creatures, and the condition, of a static that keeps others from attacking
    or blocking and does nothing else to them; ``None`` for any other line."""
    at = f"{face}|{unit}"
    whats = {link.what for link in card_lock_links(card) if link.unit == at}
    if not whats or not whats <= {ATTACK, BLOCK}:
        return None
    tree = next(t for t in trees_for(dict(card)) if t.name == face)
    node = tree.units[unit].node
    affected = getattr(node, "affected", None)
    return None if affected is None else (affected, getattr(node, "condition", None))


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
    #: what an attached lock takes from the opposing body, in points of win chance
    #: (:func:`body_locked`): beside the events, never added to them
    body: BodyLocked = BodyLocked()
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
    turns = _total(
        (
            (got.turns, link)
            for link, got in read
            if got.turns and link.what not in EVENTLESS
        ),
        board,
    )
    left: list[tuple[str, str]] = []
    for link, got in read:
        if got.word:
            left.append((got.word, link.what))
        elif link.side == "either":
            left.append((OWN_LOCK, link.what))
    sized = any(got.events for link, got in read if link.what not in EVENTLESS)
    return Locked(
        attack=parts["attack"],
        block=parts["block"],
        blanked=parts["blanked"],
        turns=turns,
        status=link_status(board) if sized else "",
        body=body_locked(card, board),
        left=tuple(dict.fromkeys(left)),
    )


def link_value(card: dict, link: LockLink, board: Board) -> tuple[float, str]:
    """One link's number for the coverage row, with its status: its events (an
    attached lock's turns are a second figure of the same link, never its row's)."""
    value = link_locked(card, link, board).events
    if link.what in EVENTLESS:
        return value, (QUICK if value else "")
    return value, (link_status(board) if value else "")


__all__ = [
    "BACK_FACE",
    "BESTOW",
    "BLANK_ONLY",
    "BLOCK_ONLY",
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
    "BodyLocked",
    "LinkLocked",
    "Locked",
    "body_locked",
    "creatures_locked",
    "kept_from",
    "link_locked",
    "link_status",
    "link_value",
    "lock_inputs",
    "zero_word",
]
