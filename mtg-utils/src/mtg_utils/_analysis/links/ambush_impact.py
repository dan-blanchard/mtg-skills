"""The AMBUSH number for a FLASH CREATURE (the owner's decision 66): what one seen
copy's arrival on the opponent's turn does, over a game, read from the flash ambush
measurement M-F (``data/flash_ambush.json``; ADR-0070's amendment "the flash ambush";
the design ``drafts/plan-flash.md`` 5 (ii)).

THE KEYWORD (CR 702.8a): "Flash is a static ability that functions in any zone from
which you could play the card it's on. 'Flash' means 'You may play this card any time
you could cast an instant.'" So the creature can arrive in the opponent's turn, after
attackers are declared and before blockers (CR 508.2, 509.1a): an untapped blocker the
attacker did not see. A per-turn rent was refused (decision 66): nothing flash does is
per turn on the battlefield, and the body's own turns out are the presence number's.

THE UNIT: three EVENTS per seen copy, each in its own unit and never added to one
another or to another family's: opposing creatures killed (:data:`KILLS_UNIT`, the
removal family's unit), your creatures kept (:data:`KEPT_UNIT`) and the life points
you keep (:data:`LIFE_UNIT`, yours). Each is what the turn a copy arrived in held AS
PLAYED, less the matched quiet turns (the same opening board and the same attack, in
which the user did nothing).

WHICH CARDS (M-F's row MAIN, read from the card's own tree): the keyword Flash printed
on the card's front face, a creature face (``creature_body.card_body``); no removal
figure of its own on limited on the opponents' side (the run's ``removal_links = 0``,
read through the registry's leave family: a body whose kill another number counts is
M-F's row K, which reads its life kept alone:
below); no countering link (M-F's row C, no figure: its kills hold the
stop); a printed power and toughness (the run's ids held no star or X body). Its band
is the printed power plus toughness, by the body presence file's own edges
(``body_presence.band``: the run's small, medium, large).

PER SEEN COPY on limited: for each timing (the opponent attacked that turn, or not), the
band's share of seen copies arriving at that timing times the band cell's events per
single arrival, summed over the two timings; a band cell the run marks thin reads the
pooled row's events with the band's own share (the check's ruling). ``life_kept`` reads
the share over ids with no life link, and a card with a life link of its own reads none
(its life is the life number's). ``saved`` lies inside the control's error (about
+-0.05 an arrival, the ruling on KA4) at every band: it reads 0 with its word. On Brawl
and Commander (decision 14, G215, decision 65): the per-arrival events and their timing
mix CARRIED from limited, times the board's own casts of a seen copy over limited's
(``impact.cast_by`` over ``Board.arrival``, the card's class and mana value). Every part
is STATED (decision 25: the single figure is carried to about a quarter of the
arrivals). This module holds no number but 0 and 1.

A COUNTED KILL (row ``B10.1`` of ``data/quick_pass.json``): a body whose kill another
number counts reads row K's life kept alone, QUICK PASS and not STATED; its kills and
its creatures kept stay 0.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links import own_casts
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.body_presence import ambush_inputs, band, usual
from mtg_utils._analysis.links.choices import own_choice
from mtg_utils._analysis.links.countering import card_countering_links
from mtg_utils._analysis.links.creature_body import _front_tree, card_body
from mtg_utils._analysis.links.impact import (
    LIMITED,
    cast_by,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.trick_impact import other_families
from mtg_utils._card_ir.crosswalk.reads import (
    granted_keyword_names,
    normalised_keyword_name,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

#: The units (``families.CREATURES_REMOVED``, ``families.CREATURES_KEPT``,
#: ``families.LIFE_POINTS``).
KILLS_UNIT = "creatures removed"
KEPT_UNIT = "your creatures kept"
LIFE_UNIT = "life points"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs a sized part names ──────────────────────────────────────────────────
PER_ARRIVAL = "an ambush's events per single arrival (M-F)"
ARRIVAL_SHARE = "a seen copy's arrivals on the opponent's turn, by timing (M-F)"
CARRIED_ARRIVALS = (
    "the single figure carried to multi, busy, out-of-frame and unmatched"
    " arrivals (M-F)"
)
TIMING_MIX = "the per-arrival events at limited's timing mix (M-F; G215)"
CASTS = (
    "a seen copy's casts: the board's arrival over limited's, same class and mana"
    " value (Board.arrival)"
)

# ── the words: why the ambush, or one of its parts, reads 0 ──────────────────────────
#: A body that enters tapped, always or on the opponent's turn alone, can block nothing
#: there (CR 509.1a: the chosen blockers must be untapped): its ambush is 0, a stated
#: answer.
ENTERS_TAPPED_THERE = "enters tapped on the opponent's turn: it can block nothing there"
NONCREATURE = (
    "flash on a noncreature or a face that is not the front: M-F read front creature"
    " faces (decision 66)"
)
COUNTED_KILL = "the ambush of a body whose kill another number counts (M-F row K, INFO)"
COUNTER_LINK = (
    "a flash creature with a countering link of any kind, ward too: no figure (M-F's"
    " row C held the stops; a ward-only card waits for its own slice)"
)
STAR_BODY = "a star or X body: M-F measured none"
#: A ZERO ANSWER (``ability_classes.ZERO_ANSWERS``: 0 is the number's own answer).
#: A creature whose own arrival or cast counters a spell is cast when that spell is, and
#: not as a blocker: its stops are the countering family's. LOW: a spell cast inside a
#: combat, and a body cast for the block with no spell to stop.
CAST_ON_A_SPELL = "cast on what it counters: it ambushes nothing more"
WORDS: tuple[str, ...] = (
    ENTERS_TAPPED_THERE,
    NONCREATURE,
    COUNTED_KILL,
    COUNTER_LINK,
    STAR_BODY,
    CAST_ON_A_SPELL,
)
KEPT_IN_ERROR = (
    "your creatures kept: inside the control's error (about +-0.05 an arrival, M-F's"
    " ruling on KA4): not read"
)
OWN_LIFE_LINK = "a life link of its own: M-F read life kept over ids without one"
PART_WORDS: tuple[str, ...] = (KEPT_IN_ERROR, OWN_LIFE_LINK)

# ── the marks: what a sized part states ────────────────────────────────────────────
AS_PLAYED = "as played, less matched quiet turns: the user chose the moment (M-F; G215)"
_ASKED_ROW = "R2A.flash.s3"
ASKED_FLASH = "flash where the card asks for something: the counted share of its casts"
POOLED = "its band's cell is thin: the pooled row's events, the band's own share (M-F)"

FLASH = "flash"
#: How a unit row names the static that gives its own card flash.
ITS_OWN = "its own flash"
#: How a counter comes with the creature's own cast (a ward's is its keyword).
_OWN_CAST = frozenset({"triggered:enters", "triggered:cast_spell"})
_MAIN = "MAIN"
#: A countering link that is the protection family's (CR 702.21a): it stops an answer to
#: the body, never a spell the body is cast on.
_WARD = "Ward"
_POOLED_ROW = "MAIN|ALL"
_SHARE = "share"
_SHARE_NOLINK = "share_nolink"
_KILLS = "kills"
_LIFE = "life_kept"
_THEIRS = "theirs"
_LEAVE = "leave"
_LIFE_FAMILY = "life"
_INFO_ROWS = "info"
_KILL_ROW = "K|ALL"
_KILL_QUICK = "B10.1"


@dataclass(frozen=True)
class Ambush:
    """A card's ambush number: the face printing flash (``""`` for none), the row it
    reads (``""`` where unsized), the three events per seen copy (each in its own
    unit), its status (stated; ``""`` where unsized), its inputs each with its own
    status, its marks, its word where unsized and its parts' words."""

    face: str
    row: str = ""
    kills: float = 0.0
    kept: float = 0.0
    life: float = 0.0
    status: str = ""
    inputs: tuple[tuple[str, str], ...] = ()
    marks: tuple[str, ...] = ()
    word: str = ""
    words: tuple[str, ...] = ()

    @property
    def cover(self) -> float:
        """The coverage row's value (the arrivals number's rule: the largest event
        part read); never a sum across units."""
        return max(self.kills, self.life)


def gives_itself_flash(static: object) -> bool:
    """Whether a static gives its own card flash ("This creature has flash as long as
    you control a Desert"): it may be cast at instant speed while that holds."""
    return tag_of(getattr(static, "affected", None)) == "SelfRef" and (
        granted_keyword_names(static) == {FLASH}
    )


def asked_flash(card: dict) -> tuple[str, int] | None:
    """What the front face asks to be there to be cast as though it had flash (CR
    702.8a; phase's casting option), or for a line of its own to give it flash
    (:func:`gives_itself_flash`), ``None`` for none or one nobody counts."""
    from mtg_utils._analysis.links.ways import ask

    front = _front_tree(card)
    if front is None:
        return None
    lent = (u.node for u in front.units if u.origin == "static")
    options = (
        *front.card_flash_options,
        *(getattr(s, "condition", None) for s in lent if gives_itself_flash(s)),
    )
    return ask(options[0]) if len(options) == 1 and options[0] is not None else None


def flash_face(card: dict) -> str:
    """The name of the face whose printed keywords hold flash, the front face
    first (``creature_body._front_tree``), else the first other; ``""`` for
    none."""
    front = _front_tree(card)
    trees = [*([front] if front is not None else []), *trees_for(dict(card))]
    return next(
        (
            t.name
            for t in trees
            if FLASH in {normalised_keyword_name(k) for k in t.card_keywords}
        ),
        front.name if front is not None and asked_flash(card) else "",
    )


def _kill_counted(card: dict) -> bool:
    """Whether the leave family's own reading on limited gives the card a removal
    figure above 0 on the opponents' side (M-F's row K: the run's
    ``removal_links > 0``, which its check found EQUAL to this)."""
    # the registry imports this module: read it at call time
    from mtg_utils._analysis.links import families

    leave = next(f for f in families.FAMILIES if f.name == _LEAVE)
    assert leave.read is not None
    return any(
        fig.part.startswith(_THEIRS) and fig.value > 0
        for fig in leave.read(card, LIMITED, None)
    )


def _counters(card: dict, face: str, *, chosen: bool = True) -> bool:
    """Whether the face holds a countering link that is no ward (:data:`_WARD`); one
    that is an option of a choice only where ``chosen``."""
    links = card_countering_links(card)
    return any(
        link.verb != _WARD and (chosen or own_choice(link.option) is None)
        for link in links
        if link.card == face
    )


def ambush_row(card: dict) -> tuple[str, str, frozenset[str]]:
    """(the inputs row the card reads, ``""`` with the word where it reads none,
    the other families with a link on its face): M-F's population rules."""
    body = usual(card_body(card))
    front = _front_tree(card)
    flash = FLASH in body.keywords or asked_flash(card) is not None
    if front is None or not body.creature or not flash:
        return "", NONCREATURE, frozenset()
    face = front.name
    if body.enters_tapped or body.tapped_entry.on_theirs:
        return "", ENTERS_TAPPED_THERE, frozenset()
    if _kill_counted(card):
        return "", COUNTED_KILL, frozenset()
    others = other_families(card, frozenset({face}))
    if _counters(card, face):
        return "", COUNTER_LINK, others
    if body.power is None or body.toughness is None:
        return "", STAR_BODY, others
    return f"{_MAIN}|{band(body.power + body.toughness)}", "", others


def _per_seen(row: str, event: str, share: str) -> tuple[float, bool]:
    """The band's events per seen copy on limited: each timing's share times its
    cell's events per single arrival (a thin cell: the pooled row's), and whether a
    cell was pooled."""
    rows = ambush_inputs()["rows"]
    total, pooled = 0.0, False
    for tau, part in rows[row][share].items():
        cell = rows[row]["tau"][tau]
        if cell["thin"]:
            cell, pooled = rows[_POOLED_ROW]["tau"][tau], True
        total += part * cell[event]
    return total, pooled


def _on_board(
    card: dict, board: Board, row: Mapping[str, Any]
) -> tuple[float, tuple[tuple[str, str], ...]]:
    """What limited's events are times on ``board`` (1 on limited; elsewhere the
    board's casts of a seen copy over limited's) and the inputs that stand there. A card
    cast as its own copies were (``own_casts.are_read``) is divided by the casts of the
    cards ``row`` was counted on (``own_casts`` of the row): flash cards, which are cast
    less often than their kind."""
    mv, stays = printed_value(card), stays_as(card)
    here = cast_by(mv, board, stays)
    there = (
        row["own_casts"] if own_casts.are_read(board) else cast_by(mv, LIMITED, stays)
    )
    if ambush_inputs()["meta"]["boards"].get(board.name) == MEASURED:
        return here / there if there else 1, (
            (PER_ARRIVAL, MEASURED),
            (ARRIVAL_SHARE, MEASURED),
            (CARRIED_ARRIVALS, STATED),
        )
    return here / there if there else 0, (
        (PER_ARRIVAL, CARRIED),
        (ARRIVAL_SHARE, CARRIED),
        (CARRIED_ARRIVALS, STATED),
        (TIMING_MIX, CARRIED),
        (CASTS, STATED),
    )


def _counted_kill(card: dict, board: Board, face: str) -> Ambush | None:
    """The quick reading of a body whose kill another number counts (decision 66's
    row K, the run's INFO row, never re-derived): the life it keeps you, row K's own
    per-seen-copy figure (the MAIN rows' formula, over its ids with no life link).
    Its kills stay 0 with the word (never counted twice), your creatures kept inside
    the control's error. A card with a life number of its own reads it too (Rooftop
    Assassin's lifelink, Orcish Bowmasters' damage): the run left such cards out for
    its count alone, a life total that mixes the two, and the life a block keeps is no
    part of theirs. A counter that is one option of the arrival's choice (Fangkeeper's
    Familiar) leaves the reading to the others (decision 122: an option at its full
    number; HIGH, the copy that counters ambushes nothing). ``None`` for any other
    countering link or a star body."""
    body = card_body(card)
    if (
        _counters(card, face, chosen=False)
        or body.power is None
        or body.toughness is None
    ):
        return None
    row = ambush_inputs()[_INFO_ROWS][_KILL_ROW]
    life = row["per_seen"][_LIFE]
    ratio, inputs = _on_board(card, board, row)
    return Ambush(
        face,
        _KILL_ROW,
        life=life * ratio,
        status=str(qp.row(_KILL_QUICK)["status"]),
        inputs=inputs,
        marks=(AS_PLAYED,),
        words=(COUNTED_KILL, KEPT_IN_ERROR),
    )


def _zero_word(card: dict, face: str, word: str) -> str:
    """``word``, or the zero answer that takes its place: a counter its own cast or
    arrival brings."""
    if word not in (COUNTED_KILL, COUNTER_LINK):
        return word
    own = [link for link in card_countering_links(card) if link.card == face]
    if any(
        link.delivery in _OWN_CAST and own_choice(link.option) is None for link in own
    ):
        return CAST_ON_A_SPELL
    return word


def ambush(card: dict, board: Board) -> Ambush:
    """``card``'s ambush number on ``board`` (:class:`Ambush`): 0 with its word
    where M-F's population leaves it out; ``Ambush("")`` for a card printing no
    flash."""
    face = flash_face(card)
    if not face:
        return Ambush("")
    row, word, others = ambush_row(card)
    if not row:
        counted = _counted_kill(card, board, face) if word == COUNTED_KILL else None
        return counted or Ambush(face, word=_zero_word(card, face, word))
    kills, pooled = _per_seen(row, _KILLS, _SHARE)
    words = [KEPT_IN_ERROR]
    if _LIFE_FAMILY in others:
        life = 0.0
        words.append(OWN_LIFE_LINK)
    else:
        life, thin = _per_seen(row, _LIFE, _SHARE_NOLINK)
        pooled = pooled or thin
    ratio, inputs = _on_board(card, board, ambush_inputs()["rows"][row])
    marks = (AS_PLAYED, POOLED) if pooled else (AS_PLAYED,)
    status = STATED
    if (asks := asked_flash(card)) is not None:
        from mtg_utils._analysis.links.ways import at_its_casts

        ratio *= at_its_casts(asks, card, board)
        marks, status = (*marks, ASKED_FLASH), qp.row(_ASKED_ROW)["status"]
    return Ambush(
        face,
        row,
        kills=kills * ratio,
        life=life * ratio,
        status=status,
        inputs=inputs,
        marks=marks,
        words=tuple(words),
    )


__all__ = [
    "KEPT_UNIT",
    "KILLS_UNIT",
    "LIFE_UNIT",
    "PART_WORDS",
    "WORDS",
    "Ambush",
    "ambush",
    "ambush_inputs",
    "ambush_row",
    "flash_face",
]
