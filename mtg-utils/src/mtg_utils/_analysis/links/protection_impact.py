"""The protection number, slice P1: what a LASTING protective keyword on a creature
card's own body is worth, per seen copy (``links.protection``; ADR-0070's amendment
"the protection number: a body's own keyword"; the design
``drafts/design-protection.md`` sections 1, 2.1, 4, 5 and 7's P1; the owner's
decisions 37 to 40).

THE UNIT (decision 40): points of win chance, the body family's
(``links.body_presence``): the creature's presence recomputed on the stay its
protection keeps, less its presence as built; the answers stopped beside, as
events, never added.

WHAT IT STOPS (the rules' table in ``links.protection``: a link's ``stops`` and
``aimed_by``): hexproof every answer an opponent aims at it (CR 702.11b), shroud
every aimed answer (CR 702.18a), an untargetable shield the aimed answers it names
(CR 101.2), indestructible destruction and lethal damage, combat's included
(CR 702.12b; not exile, bounce, sacrifice or -X/-X). The measurement M-P1
(``data/protection_inputs.json``, written by
``~/mtg/tuner-work/cause-graph/impact/protection-number-p1/protection_inputs.py``)
gives, for YOUR creatures of each body kind and each step ``j`` (own turns after
the arrival turn; 7 and later pooled), the share of the departures each cause is,
and the kinds of answer each cause can be. A cause is stopped only when every kind
it can be is stopped by one of the card's links (a link stopping by aim only where
its ``aimed_by`` reaches the cause's side); a card with two keywords takes the union
of their causes, once (the design's 2.1). Unattributed departures, deaths with no
candidate outside combat, creatures leaving alive with no candidate and transforms
are never stopped. The row of a TOKEN's departure with no candidate is left out of
the cell (a card is never a token).

THE STAY (the design's 2.1): a copy cast on own turn ``a`` is still out ``k`` own
turns later with share ``S(k)`` (``impact.arrival_profiles`` on the body family's
board, ``body_presence.read_on``: the stay per copy by mana value and cast turn,
conditional on the game going on; the game's length is in the board's reach). Its
step leave rate is ``h_k = 1 - S(k)/S(k-1)`` (none where the table rises). The
protected stay keeps the stopped share of each step's departures:

    phi(j)    = sum over stopped causes c of pi_c(kind, j)
    S_phi(0)  = S(0)
    S_phi(k)  = S_phi(k-1) * [S(k)/S(k-1) + phi(k) * h_k]
    gain      = presence on S_phi - presence on S            (the body family's rents)
    stops     = sum_k reach(a+k) * S_phi(k-1) * h_k * phi(k)  (events, beside)

each arrival weighted as the body family weights it. The turn the copy is cast
(``S(0)``) is never protected: M-P1 sees no stint that enters and leaves in one
turn.

THE PARTS: ``yours`` on the attributed shares (measured on limited); ``split``, the
busy turns' departures split among their own turn's candidates (M-P1's split rule,
STATED, counted apart: the design's 2.1); ``redirected`` (decision 38), the answer
an opponent no longer aims at it taking another creature of yours, its own part,
never netted: minus the share of your turns with another creature of yours beside
it (the board's own spread, by turn) times the gain of the AIMED causes stopped ON THE
SPLIT READING (so it stands against yours + split), on the same worth
(stated: the design's Q1); ``stops`` the answers stopped.

BRAWL AND COMMANDER (decisions 18, 39): the gain rides on the body's CARRIED
presence, limited's cause shares included, marked carried; the redirected part
reads the board's own spread (the design's 4).

UNSIZED, 0 with a word: ward and becomes-target counters (the measured ward row is
provisional: ward's own slice), a quality (protection from, hexproof from), a
conditional self-grant, a face other than the front, a noncreature or an unread
body, a save no cause share reads, and every kind ``links.protection`` already words
(a grant, a one-shot, can't be countered, you, a parked clause).

Read by nothing: no lane, row, need page or swap reads it. This module holds no
number but 0 and 1.
"""

from __future__ import annotations

import functools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import Board, arrival_profiles, printed_value
from mtg_utils._analysis.links.protection import ProtectionLink

#: The number's units (``families.WIN_POINTS``, ``families.ANSWERS_STOPPED``).
UNIT = "points of win chance"
STOPS_UNIT = "answers stopped"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs, by name (a sized link's ``inputs``) ─────────────────────────────
SHARES = "the cause shares of your creatures' departures (M-P1)"
SPLIT = "the busy turns' departures split among their candidates (M-P1's rule)"
STAY = "the copy's arrival and stay (the body family's)"
RENTS = "the body's rents (the body family's)"
SPREAD = "another creature of yours beside it, by turn (the board's spread)"
SAME_WORTH = "the redirected answer takes a creature of the same worth"

# ── the words: why a link reads 0 ───────────────────────────────────────────────
WARD = "ward or a becomes-target counter: ward's own slice (its row is provisional)"
QUALITY = "protection or hexproof from a quality: the answers' qualities unread"
CONDITIONAL = "a conditional self-grant: its condition unread"
BACK_FACE = "on a face other than the front: that face's body unread"
NOT_READ = "a save on itself no measured cause share reads"
NONCREATURE = "a noncreature's protected stay: unread"
UNREAD_BODY = "an unread body: the body family's unread kind"
WORDS: tuple[str, ...] = (
    WARD,
    QUALITY,
    CONDITIONAL,
    BACK_FACE,
    NOT_READ,
    NONCREATURE,
    UNREAD_BODY,
)

# ── the marks ────────────────────────────────────────────────────────────────────
GROSS = "the body's worth is gross: it holds its kind's average protection"
TOKEN_OUT = "a token's departure with no candidate left out (a card is never a token)"
COMBAT_READ = (
    "a death in combat read as lethal damage and stopped: a stated step "
    "(the share is of creatures without the keyword)"
)
NEVER_STOPPED = (
    "unattributed departures, deaths with no candidate outside combat and the cast "
    "turn's own: never stopped"
)
SHROUD_COST = "shroud blocks your own targets: a cost, unsized"
SPLIT_INFO = "stated: the busy turns' split, counted apart"
REDIRECT_INFO = (
    "stated: the redirected answer, its own part, never netted (decision 38)"
)
STOPS_INFO = "events: answers stopped, never added to the points"

#: The verbs whose stops the measured causes read.
SIZED: frozenset[str] = frozenset(
    {"hexproof", "shroud", "untargetable", "indestructible"}
)
_WARDS: frozenset[str] = frozenset({"ward", "counter_on_target"})
_SHROUD = "shroud"
_ATTRIBUTED = "attributed"
_SPLIT = "split"


@functools.cache
def protection_inputs() -> Mapping[str, Any]:
    """The cause shares (``data/protection_inputs.json``): by body kind and step,
    the attributed and the split readings, each cause's kinds of answer."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/protection_inputs.json")
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Part:
    """One protection link's reading: its points ALONE (the attributed shares;
    0 where unsized, with its word), its status."""

    unit: str
    ability: str
    verb: str
    value: float = 0.0
    status: str = ""
    word: str = ""


@dataclass(frozen=True)
class Protected:
    """A card's protection number: ``yours`` (points, the card's sized links
    together on the attributed shares), ``split`` (the busy turns' addition,
    stated, apart), ``redirected`` (points, at most 0, stated, apart, never
    netted), ``stops`` (answers stopped per seen copy, events, beside), every
    link's :class:`Part`, the unsized links' words, marks, inputs, status."""

    yours: float
    split: float
    redirected: float
    stops: float
    status: str
    parts: tuple[Part, ...]
    words: tuple[str, ...]
    marks: tuple[str, ...] = ()
    inputs: tuple[tuple[str, str], ...] = ()
    unit: str = UNIT


@dataclass(frozen=True)
class _Stay:
    """A copy's weights by own turn as built and protected, and the answers
    stopped."""

    base: tuple[tuple[int, float], ...]
    kept: tuple[tuple[int, float], ...]
    stops: float


def unsized_word(link: ProtectionLink, card: dict) -> str:
    """Why the number reads ``link`` at 0 (``""``: it is sized)."""
    word = pr.link_word(link)
    if word != pr.OWN_BODY:
        return word
    if link.back_face:
        return BACK_FACE
    if link.conditional:
        return CONDITIONAL
    if link.verb in _WARDS:
        return WARD
    if link.quality or link.verb == "protection":
        return QUALITY
    if link.verb not in SIZED or link.once:
        return NOT_READ
    body = card_body(card)
    if bp.kind_of(body) is None:
        return UNREAD_BODY if body.creature else NONCREATURE
    return ""


def _admits(link: ProtectionLink, kind: str, cause: Mapping[str, Any]) -> bool:
    if kind not in link.stops:
        return False
    if not cause["aimed"] or not link.aimed_by:
        return True
    return link.aimed_by == "anyone" or bool(cause["opponents"])


def stopped(links: Sequence[ProtectionLink], cause: Mapping[str, Any]) -> bool:
    """Whether ``links`` together stop a cause: every kind of answer it can be
    is stopped by one of them (none: never)."""
    kinds = cause["kinds"]
    return bool(kinds) and all(
        any(_admits(link, kind, cause) for link in links) for kind in kinds
    )


def shares(
    links: Sequence[ProtectionLink], kind: str, reading: str, *, aimed: bool = False
) -> tuple[float, ...]:
    """``phi(j)`` by step (the inputs' steps, the last pooling the rest): the
    share of your ``kind`` creatures' departures ``links`` stop (with ``aimed``,
    the aimed causes alone), on the ``reading`` (attributed, split)."""
    data = protection_inputs()
    causes = data["causes"]
    return tuple(
        sum(
            share
            for name, share in data["shares"][kind][step][reading].items()
            if stopped(links, causes[name]) and (causes[name]["aimed"] or not aimed)
        )
        for step in data["meta"]["steps"]
    )


def kept_stay(card: dict, board: Board, phi: Sequence[float]) -> _Stay:
    """The copy's weights by own turn as built and on the protected stay (the
    module's formula), on the body family's board, and the answers stopped."""
    on = bp.read_on(board)
    base: dict[int, float] = {}
    kept: dict[int, float] = {}
    stops = 0.0
    for cast, profile in arrival_profiles(printed_value(card), on, "creature"):
        before: float | None = None
        held = 0.0
        for turn, weight in profile:
            reach = on.reaches[turn]
            out = weight / reach if reach else 0.0
            if before is None:
                held = out
            else:
                ratio = out / before if before else 0.0
                saved = held * max(0.0, 1 - ratio) * phi[min(turn - cast, len(phi)) - 1]
                stops += saved * reach
                held = held * ratio + saved
            before = out
            base[turn] = base.get(turn, 0.0) + weight
            kept[turn] = kept.get(turn, 0.0) + held * reach
    return _Stay(tuple(sorted(base.items())), tuple(sorted(kept.items())), stops)


def _worth(card: dict, board: Board, turns: Sequence[tuple[int, float]]) -> float:
    return bp.presence(card, board, turns_out=turns).value


def _gain(card: dict, board: Board, stay: _Stay) -> float:
    return _worth(card, board, stay.kept) - _worth(card, board, stay.base)


def _redirected(card: dict, board: Board, stay: _Stay) -> float:
    """Minus the share of your turns with another creature of yours beside this
    one (``Board.untapped_others(1, turn)``: the spread's two or more over one or
    more, the board's own) times the protected worth of each turn."""
    base = dict(stay.base)
    return -_worth(
        card,
        board,
        [
            (turn, board.untapped_others(1, turn) * (weight - base[turn]))
            for turn, weight in stay.kept
        ],
    )


def _sized(card: dict) -> tuple[ProtectionLink, ...]:
    return tuple(
        link for link in pr.card_protection_links(card) if not unsized_word(link, card)
    )


def link_protected(link: ProtectionLink, card: dict, board: Board) -> Part:
    """One link's :class:`Part` on ``board``: its points alone on the attributed
    shares; 0 with its word where unsized."""
    word = unsized_word(link, card)
    if word:
        return Part(link.unit, link.ability, link.verb, word=word)
    kind = str(bp.kind_of(card_body(card)))
    stay = kept_stay(card, board, shares((link,), kind, _ATTRIBUTED))
    return Part(
        link.unit,
        link.ability,
        link.verb,
        value=_gain(card, board, stay),
        status=bp.board_status(board),
    )


def protected(card: dict, board: Board) -> Protected:
    """``card``'s protection number on ``board`` (the module's formula): its sized
    links together, the split and redirected parts apart, the answers stopped
    beside, every link's :class:`Part`."""
    links = pr.card_protection_links(card)
    parts = tuple(link_protected(link, card, board) for link in links)
    words = tuple(dict.fromkeys(p.word for p in parts if p.word))
    sized = _sized(card)
    if not sized:
        return Protected(0.0, 0.0, 0.0, 0.0, "", parts, words)
    kind = str(bp.kind_of(card_body(card)))
    status = bp.board_status(board)
    attributed = kept_stay(card, board, shares(sized, kind, _ATTRIBUTED))
    split = kept_stay(card, board, shares(sized, kind, _SPLIT))
    aimed = kept_stay(card, board, shares(sized, kind, _SPLIT, aimed=True))
    gain = _gain(card, board, attributed)
    marks = [GROSS, TOKEN_OUT, NEVER_STOPPED]
    if any(link.verb == "indestructible" for link in sized):
        marks.append(COMBAT_READ)
    if any(link.verb == _SHROUD for link in sized):
        marks.append(SHROUD_COST)
    return Protected(
        yours=gain,
        split=_gain(card, board, split) - gain,
        redirected=_redirected(card, board, aimed),
        stops=attributed.stops,
        status=status,
        parts=parts,
        words=words,
        marks=tuple(marks),
        inputs=(
            (SHARES, status),
            (STAY, status),
            (RENTS, status),
            (SPLIT, STATED),
            (SPREAD, status if status == MEASURED else STATED),
            (SAME_WORTH, STATED),
        ),
    )


__all__ = [
    "UNIT",
    "WORDS",
    "Part",
    "Protected",
    "kept_stay",
    "link_protected",
    "protected",
    "protection_inputs",
    "shares",
    "stopped",
    "unsized_word",
]
