"""An opponent's creature TAKEN: the number (ADR-0070's amendment "a creature taken").

Per seen copy over a game, parts NEVER added to each other:

- THEIRS, TAKEN: the opposing creatures taken (events);
- THEIRS, THE BODY GONE: ``sum_a A(a) h H(a) sum_k m_k(a) r'_k(a)`` in points of win
  chance: ``A(a)`` the copies cast (or the ability's uses) on own turn ``a``, ``h``
  the chance a use its player times finds a creature and is not answered
  (``Board.timed_takes``, ``Board.kill_level``: a kill spell's), ``m_k`` the
  opposing creatures by kind (limited's mix), ``r'_k`` their creature's measured
  stock (``lock_impact``), ``H`` the share of that stock's turns you hold it;
- YOURS, THE BODY GAINED: the same with your creature's stock; 0 where the card keeps
  it from fighting for you; the size an Aura sets it to;
- THEIRS, ITS ATTACK: a creature taken for ONE turn with haste attacks once
  (``boost_impact._attack_life``), in life points; it goes home, so no body moves.

The average creature, never the best one: LOW. QUICK PASS on every board; Brawl and
Commander on their own cast turns, limited's worth carried. THE TUNER READS NONE OF
IT: the removal number does not count a creature taken.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.arrivals_impact import stock
from mtg_utils._analysis.links.boost_impact import (
    _attack_life,
    _kind,
    _turn_key,
    boost_inputs,
    size_in,
)
from mtg_utils._analysis.links.impact import (
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import reading, uses
from mtg_utils._analysis.links.lock_impact import (
    _removal_rows,
    _stock,
    lock_inputs,
)
from mtg_utils._analysis.links.protection_impact import _kinds, _on_cell
from mtg_utils._analysis.links.takes import (
    ONE_TURN,
    UNREAD,
    WHILE_AURA,
    WHILE_HOST,
    TakeLink,
    card_take_links,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

_THEIRS, _NEITHER = "theirs", "neither"
#: The rows (``data/quick_pass.json``): a creature kept, a creature for one turn.
KEPT_ROW, TURN_ROW = "CT.1", "CT.2"
#: The row of a creature kept that a narrowing names.
NAMED_ROW = "R2K.taken.e9"
#: Words: the readings the rows name.
TAKEN_BODY = "quick pass: the average opposing creature taken"
TAKEN_NAMED = "quick pass: the average opposing creature it may take"
TAKEN_TURN = "quick pass: the average opposing creature's one attack"
#: Words: why a link counts 0.
NO_CREATURE = "unsized: what is taken is not simply a creature"
A_NARROWING = "unsized: a narrowing of whom it takes, unread"
A_DURATION = "unsized: how long the creature is held: unread"
NO_HASTE = "unsized: taken for a turn with no haste: it cannot attack"
_POWER_AT_MOST, _COUNTED = "Power:LE:", ":counted"
_AT_MOST = (_POWER_AT_MOST, "Cmc:LE:")
_FLIES, _REACH = ("flying", _NEITHER), "reach"
WORDS: tuple[str, ...] = (NO_CREATURE, A_NARROWING, A_DURATION, NO_HASTE)


@dataclass(frozen=True)
class Taken:
    """What a card's takes are worth over a game, per seen copy (module notes)."""

    events: float = 0.0
    gone: float = 0.0
    gained: float = 0.0
    life: float = 0.0
    status: str = ""
    words: tuple[str, ...] = ()
    left: tuple[str, ...] = ()


def _asked(card: dict, link: TakeLink) -> tuple[str, ...]:
    """The narrowing of ``link``, a power told against the card's own
    (``TakeLink.over_own``) read at its printed power, one against the Army its line
    has just amassed (``TakeLink.army``) at that Army's counters."""
    printed = str(card.get("power"))
    if link.army is not None:
        most = link.army
    elif link.over_own is None or not printed.isdigit():
        return link.narrowed
    else:
        most = int(printed) + link.over_own
    return tuple(
        f"{_POWER_AT_MOST}{most}" if token.endswith(_COUNTED) else token
        for token in link.narrowed
    )


def _there(card: dict, link: TakeLink, board: Board) -> float | None:
    """The chance that a creature ``link`` may take is there, over a plain take's (a
    kill spell's narrowing, ``Board.timed_names``; else the share of creatures it
    names); ``None`` for a narrowing the board has no share of. A bound on its size
    ("mana value 1 or less") asks that one so small is there: how often their board
    holds one of the share it names, over how often it holds any."""
    asked = _asked(card, link)
    if not board.reads(asked):
        return None
    if any(token.startswith(_AT_MOST) for token in asked):
        plain = 1 - board.none_named("theirs", 1.0)
        return (1 - board.none_named("theirs", board.names(asked))) / plain
    there, left = board.timed_names(asked)
    return board.names(asked) if there is None else there * left


def _no_larger(mix: Mapping[str, Any], asked: tuple[str, ...]) -> Mapping[str, Any]:
    """The creatures of a mix cell a bound on their power or mana value leaves, as
    shares of them: those of power plus toughness at most twice the bound and one."""
    most = [
        int(token.removeprefix(bound))
        for token in asked
        for bound in _AT_MOST
        if token.startswith(bound) and token.removeprefix(bound).isdigit()
    ]
    if not most:
        return mix
    top = min(most) + min(most) + 1
    small = {
        fly: {key: share for key, share in mix[fly].items() if size_in(key) <= top}
        for fly in _FLIES
    }
    held = sum(sum(cell.values()) for cell in small.values())
    cells = {
        fly: {key: small[fly].get(key, 0.0) / held if held else 0.0 for key in mix[fly]}
        for fly in _FLIES
    }
    return {**mix, **cells, _REACH: 0.0}


def zero_word(card: dict, link: TakeLink, board: Board) -> str:
    """Why this number counts ``link`` 0, or ``""``."""
    if not link.creature:
        return NO_CREATURE
    if link.narrowed and _there(card, link, board) is None:
        return A_NARROWING
    if link.lasts == UNREAD:
        return A_DURATION
    if link.lasts == ONE_TURN and not link.hasty:
        return NO_HASTE
    return ""


def _rows(
    card: dict, link: TakeLink, board: Board, holds_on: Callable[[int], float]
) -> tuple[tuple[int, float], ...]:
    """The takes by own turn: a card held for a target on the removal spells' turns
    (an Aura, an instant, a sorcery), an ability's on its uses, at its line's own count
    where ``board`` reads one; ``holds_on``: the chance a turn :func:`link_taken` still
    takes off them."""
    if stays_as(card) == "spell" or link.lasts == WHILE_AURA:
        return _removal_rows(card, board)
    read = reading(cast("LifeLink", link), card, board)
    profile = uses(read, printed_value(card), board, stays_as(card))
    return own_counts.level(read, profile, own_counts.left_of(link, holds_on))


def held_share(card: dict, link: TakeLink, board: Board, turn: int) -> float:
    """``H(a)``: the share of the taken creature's turns you hold it: all of them; an
    Aura's counted share (``data/lock_auras.json``); while the card that took it
    stays, both stays multiplied over the creature's own. A Saga is gone in the first
    main phase of its final chapter's turn (CR 715.3c, 715.4), as a Saga creature's own
    body is read (``body_presence``): held at the ends of the own turns before it."""
    if link.lasts == WHILE_AURA:
        return float(lock_inputs()["held_share"]["value"])
    if link.lasts != WHILE_HOST:
        return 1.0
    body = board.survives_creature
    host = body if stays_as(card) == "creature" else board.survives_other
    out = board.reaches[turn:]
    alone = [b * go for b, go in zip(body, out, strict=False)]
    both = [b * h for b, h in zip(alone, host, strict=False)]
    if link.last_chapter:
        both = both[: max(0, link.last_chapter - max(1, link.chapter))]
    return sum(both) / sum(alone) if sum(alone) else 0.0


def _lessened(link: TakeLink, mix: Mapping[str, Any], turn: int) -> float:
    """What the creature taken is worth as yours, smaller by what the card takes off it
    and, its abilities lost, no longer a flier (the other abilities it loses are in no
    figure of a creature: HIGH)."""
    if not (link.less or link.blank):
        return _on_cell(mix, {k: stock(k, turn) for k in _kinds()})
    held = [(fly, key, share) for fly in _FLIES for key, share in mix[fly].items()]
    # one with reach has no size in the mix: it stays what it is
    reach = float(mix[_REACH]) * stock(_REACH, turn)
    return reach + sum(
        share
        * stock(
            _kind(max(0, size_in(key) - link.less), _NEITHER if link.blank else fly),
            turn,
        )
        for fly, key, share in held
    )


def _besides(link: TakeLink, board: Board) -> tuple[tuple[float, tuple[str, ...]], ...]:
    """The creatures one use takes beyond the first (``TakeLink.count``), each as how
    often it is there and the bound it is under: under a total (``TakeLink.total``) none
    of N is dearer than an Nth of it (LOW: a dear one beside a cheap one fits too)."""
    out = []
    players = ((_THEIRS, board.opponents),)
    for n in range(1, link.count or 0):
        bound = () if link.total is None else (f"Cmc:LE:{link.total // (n + 1)}",)
        share = board.names(bound)
        more = board.timed_takes(players, share, n + 1)
        out.append((more - board.timed_takes(players, share, n), bound))
    return tuple(out)


def link_taken(card: dict, link: TakeLink, board: Board) -> Taken:
    """``link``'s parts over a game on ``board``, per seen copy: those of each creature
    one use takes, added."""
    word = zero_word(card, link, board)
    if word:
        return Taken(left=(word,))
    found = board.timed_takes(((_THEIRS, board.opponents),), 1, 1) * board.kill_level
    link, holds_on = own_counts.by_turn(card, link, board)
    counted = link.own_use is not None and link.own_use.holds
    if link.narrowed and not (counted and own_counts.aimed(card, link)):
        found *= _there(card, link, board) or 0.0
    kept_row = NAMED_ROW if link.narrowed else KEPT_ROW
    row = qp.row(TURN_ROW if link.lasts == ONE_TURN else kept_row)
    found *= qp.factor(row)
    events = gone = gained = life = 0.0
    each = ((1.0, ()), *_besides(link, board))
    rows = _rows(card, link, board, holds_on)
    for (turn, share), (there, bound) in product(rows, each):
        took = share * holds_on(turn) * found * there
        events += took
        mix = boost_inputs()["mix"]["board"][_turn_key(turn)]
        mix = _no_larger(mix, (*_asked(card, link), *bound))
        if link.lasts == ONE_TURN:
            life += took * _attack_life(mix)
            continue
        kept = took * held_share(card, link, board, turn)
        gone += kept * _on_cell(mix, {k: _stock(k, turn) for k in _kinds()})
        if not link.fights:
            continue
        if link.left_size is None:
            gained += kept * _lessened(link, mix, turn)
        else:
            left = bp.size_worth("yours", _NEITHER, link.left_size, turn, stock=True)
            gained += kept * left
    body = TAKEN_NAMED if link.narrowed else TAKEN_BODY
    said = TAKEN_TURN if link.lasts == ONE_TURN else body
    return qp.marked(Taken(events, gone, gained, life, words=(said,)), row)


def creatures_taken(card: dict, board: Board) -> Taken:
    """``card``'s takes over a game on ``board`` (:class:`Taken`): the best of its
    links, never their sum (a copy takes one creature at a time)."""
    read = [link_taken(card, link, board) for link in card_take_links(card)]
    best = max(read, key=lambda got: (got.gone, got.life), default=Taken())
    left = tuple(dict.fromkeys(word for got in read for word in got.left))
    return Taken(
        best.events, best.gone, best.gained, best.life, best.status, best.words, left
    )
