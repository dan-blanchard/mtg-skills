"""The protection number for a ONE-SHOT SAVE: an instant that protects one chosen
creature of yours (slice P3a, the row ONE; the owner's decisions 40 and 73, G249;
ADR-0070's amendment "one-shot protection instants"), read from the protection saves
measurement M-P3 (``data/protection_saves.json``; the plan
``drafts/plan-protection-one-shots.md``).

THE RULES: hexproof means the permanent "can't be the target of spells or abilities
your opponents control" (CR 702.11b), shroud that it "can't be the target of spells
or abilities" (CR 702.18a), protection that it "can't be targeted by spells with the
stated quality" (CR 702.16b); an indestructible permanent "can't be destroyed" and is
not destroyed by lethal damage (CR 702.12b); regeneration replaces the next
destruction this turn (CR 701.19a). A spell whose target became illegal does not
resolve (CR 608.2b): a save cast in response stops an aimed answer. "Until end of
turn" effects end in the cleanup step (CR 514.2): the save lasts the turn it is cast.
An instant can be cast any time its controller has priority, a sorcery only in a main
phase of its controller's turn with the stack empty (CR 117.1a): only an instant meets
the opponent's removal.

THE UNIT: points of win chance (decision 40), the protection family's number: your
creatures kept per seen copy, times the kept creature's worth ``V-bar``. Beside it,
each in its own unit and never added to the points or to one another: your creatures
kept (events), opposing creatures killed in the combat the save won, your life points
kept and the opponent's life points lost (the run's ``damage``).

WHICH CARDS (the run's row ONE, read from the card's own links: :func:`save_row`): a
one-shot protection link on an Instant face; the face holding no parked link, not a
back face (an adventure's spell face included: the run left it out, G249.2), no modal
boost (``key_units`` above 1), no leave link; a save verb among its one-shot links
(``population.save_verbs``), not every one of them conditional; every one of them
protecting a chosen permanent (an Aura token's bearer with it). The sub-row: ``ctr``
where a boost of the face lasts past the turn, else ``pt`` where a one-turn boost
raises power or toughness, else ``kw``; the verb group ``aimed`` where one of its
verbs stops an aimed answer (``population.aimed_verbs``), else ``destroy``.

PER SEEN COPY on limited: for each frame a seen copy is cast in, its share of seen
copies times the frame's events per single cast: the frame with one opposing aimed
removal and no attack (``read.by_group``) from the verb group's row pooled over the
sub-rows, the frames with no removal (``read.by_sub_row``) from the sub-row's row
pooled over the verb groups; a frame the run pools over a whose-turn reads that
frame, one it leaves unread or prints without reading reads 0 (the run's own rule).
A lasting rider (``ctr``) reads your creatures kept alone, from its no-attack frames:
its combat is the boost number's (G249.6). A card whose face holds a life link reads
no life kept (its own gain is inside the figure: G249.8). ``V-bar`` is the average
over the card's cast turns ``a(t)`` (``impact.cast_turns``) of ``V(t)``
(``protection_impact.kept_worth``): the board's average creature at its kind's stock
from the next own turn (P2's first order). On Brawl and Commander (decision 73):
limited's per-cast events and frame mix CARRIED, times the board's own casts of a
seen copy over limited's (``impact.cast_by``, the card's class and mana value), the
kept creature at ``V-bar`` on the board's own cast turns and game length. Every part
is STATED (decision 25). This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links.boosts import ONE_TURN, card_boost_links
from mtg_utils._analysis.links.impact import (
    LIMITED,
    cast_by,
    cast_turns,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.protection_impact import kept_worth
from mtg_utils._analysis.links.trick_impact import face_types, other_families

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.protection import ProtectionLink

#: The units (``families.WIN_POINTS``; beside it ``families.CREATURES_KEPT``,
#: ``families.CREATURES_REMOVED``, ``families.LIFE_POINTS``).
UNIT = "points of win chance"
KEPT_UNIT = "your creatures kept"
KILLS_UNIT = "creatures removed"
LIFE_UNIT = "life points"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs a sized part names ──────────────────────────────────────────────────
PER_CAST = "a save's events per single cast, by frame (M-P3)"
FRAME_MIX = "a seen copy's casts by frame (M-P3)"
CARRIED_CASTS = (
    "the single-cast figure carried to copies cast on multi-cast or busy turns (M-P3)"
)
CASTS = (
    "a seen copy's casts by own turn: the board's arrival, same class and mana value"
    " (Board.arrival)"
)
WORTH = (
    "a kept creature is your average creature at its kind's stock from the next turn"
)
MIX = "your creatures' kind mix by turn (the boost number's)"
STOCKS = "the kinds' stocks (the body family's)"

# ── the words: why a one-shot protection link reads 0 ─────────────────────────────
ACTIVATED_SELF = (
    "an activated save on itself: worth by the turns it is available, a design"
    " first (G249.9)"
)
ACTIVATED_OTHERS = (
    "an activated save on another: worth by the turns it is available, a design"
    " first (G249.9)"
)
LOYALTY = "a loyalty save: no measurement"
TRIGGERED = "a triggered save: its event, not the removal (M-P3)"
NOT_INSTANT = "a sorcery-speed save: cast before the removal (M-P3)"
PARKED = pr.PARKED
BACK_FACE = (
    "a save on a back face or an adventure's spell (CR 715.2): outside M-P3's row"
)
MODAL = "a modal save: its mode is not recorded (M-P3)"
WITH_LEAVE = (
    "a leave link on the face (a sacrifice cost, a removal it grants): "
    "outside M-P3's row"
)
FOG = "a damage-prevention save: no combat measurement"
PHASE = "phasing out: outside M-P3's save verbs (CR 702.26b)"
NO_SAVE_VERB = "no save verb: outside M-P3's row"
CONDITIONAL = "a conditional save: its condition unread"
GROUP = "a group save: thin (M-P3), a larger sample first"
NOT_ONE = "not one chosen creature: M-P3 measured one"
WORDS: tuple[str, ...] = (
    ACTIVATED_SELF,
    ACTIVATED_OTHERS,
    LOYALTY,
    TRIGGERED,
    NOT_INSTANT,
    PARKED,
    BACK_FACE,
    MODAL,
    WITH_LEAVE,
    FOG,
    PHASE,
    NO_SAVE_VERB,
    CONDITIONAL,
    GROUP,
    NOT_ONE,
)

# ── the marks: what a sized part states or leaves out ─────────────────────────────
AS_PLAYED = (
    "as played, less matched quiet turns: the user chose the moment (M-P3; G215)"
)
UNREAD_FRAMES = (
    "casts in frames M-P3 reads no figure for (your own turn, a removal with an"
    " attack) read 0: KNOWN LOW"
)
SELECTED = (
    "the kept creature is the one worth saving: the average creature reads it low"
)
POOLED = "a frame pooled over the whose-turn (M-P3's rule)"
RIDER_INFO = (
    "a lasting rider's combat: the boost number's; kills and life INFO (G249.6)"
)
LIFE_INFO = "a life link of its own: its gain is inside life kept, read 0 (G249.8)"
KICKED_OR_X = "a kicked or X part: read by the row's facts, the one-creature figure"
ONE_OPPONENT = (
    "one opponent's removal: with more opponents more answers meet it (a lower end)"
)

_ONE = "ONE"
_ALL = "ALL"
_CTR = "ctr"
_PT = "pt"
_KW = "kw"
_AIMED = "aimed"
_DESTROY = "destroy"
_KEPT = "kept"
_KILLS = "kills"
_LIFE = "life_kept"
_DAMAGE = "damage"
_ONE_SHOT = "one_shot"
_ACTIVATED = "activated"
_TRIGGERED = "triggered"
_LOYALTY = "loyalty"
_SELF = "self"
_GROUP = "group"
_LEAVE = "leave"
_LIFE_FAMILY = "life"
_FIXED = "fixed"
_LASTING = frozenset({_ONE_SHOT, _ACTIVATED, _TRIGGERED})


@functools.cache
def save_inputs() -> Mapping[str, Any]:
    """The save figures (``data/protection_saves.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/protection-p3a/saves_inputs.py`` from the
    run M-P3, each source named with its sha256): per ONE row and frame the events
    per single cast, per cell the shares of seen copies by frame, the read rule and
    the row rule's verbs; measured on limited, carried to Brawl and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/protection_saves.json")
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Save:
    """One one-shot protection link's reading: the cell it reads (``""`` where
    unsized), its unit key and ability, its points and the four events per seen copy
    (each in its own unit), its status (stated; ``""`` where unsized), its inputs
    each with its own status, its marks, and its word where unsized."""

    cell: str
    unit: str
    ability: str
    points: float = 0.0
    kept: float = 0.0
    kills: float = 0.0
    life: float = 0.0
    damage: float = 0.0
    status: str = ""
    inputs: tuple[tuple[str, str], ...] = ()
    marks: tuple[str, ...] = ()
    word: str = ""


@dataclass(frozen=True)
class Saves:
    """A card's one-shot saves: the points and the four events per seen copy (once
    an ability), every one-shot link's :class:`Save`, the unsized ones' words, the
    status, the sized parts' inputs and marks."""

    points: float
    kept: float
    kills: float
    life: float
    damage: float
    parts: tuple[Save, ...]
    words: tuple[str, ...]
    status: str
    inputs: tuple[tuple[str, str], ...] = ()
    marks: tuple[str, ...] = ()


def _measured(board: Board) -> bool:
    return save_inputs()["meta"]["boards"].get(board.name) == MEASURED


def _activated_word(link: ProtectionLink) -> str:
    if link.delivery == _LOYALTY:
        return LOYALTY
    return ACTIVATED_SELF if link.protects == _SELF else ACTIVATED_OTHERS


def _sub_row(face: str, card: dict) -> str:
    """``ctr`` (a boost of the face held past the turn), ``pt`` (a one-turn boost
    raising power or toughness), else ``kw``."""
    boosts = [b for b in card_boost_links(card) if b.card == face]
    if any(b.held not in ONE_TURN for b in boosts):
        return _CTR
    if any((b.power or 0) > 0 or (b.toughness or 0) > 0 for b in boosts):
        return _PT
    return _KW


def save_row(link: ProtectionLink, card: dict) -> tuple[str, str]:
    """(the cell ``ONE|<sub-row>|<verb group>`` a one-shot protection link reads,
    ``""`` with the word where it reads none): the run's row rule on the link's
    face (``plan-protection-one-shots.md`` section 2)."""
    if link.lasting == _ACTIVATED:
        return "", _activated_word(link)
    if link.lasting == _TRIGGERED:
        return "", TRIGGERED
    pop = save_inputs()["population"]
    face = link.card
    if pop["face"] not in face_types(card, face):
        return "", NOT_INSTANT
    saves = [
        lk
        for lk in pr.card_protection_links(card)
        if lk.card == face and lk.lasting in _LASTING
    ]
    boosts = [b for b in card_boost_links(card) if b.card == face]
    if any(lk.parked for lk in saves) or any(b.parked for b in boosts):
        return "", PARKED
    if link.back_face:
        return "", BACK_FACE
    if any(b.key_units > 1 for b in boosts):
        return "", MODAL
    if _LEAVE in other_families(card, frozenset({face})):
        return "", WITH_LEAVE
    verbs = {lk.verb for lk in saves}
    if not verbs & set(pop["save_verbs"]):
        if verbs <= set(pop["fog_verbs"]):
            return "", FOG
        return "", PHASE if verbs & set(pop["phase_verbs"]) else NO_SAVE_VERB
    if all(lk.conditional for lk in saves if lk.verb in pop["save_verbs"]):
        return "", CONDITIONAL
    who = {lk.protects for lk in saves}
    if not who <= set(pop["protects"]):
        return "", GROUP if _GROUP in who else NOT_ONE
    group = _AIMED if verbs & set(pop["aimed_verbs"]) else _DESTROY
    return f"{_ONE}|{_sub_row(face, card)}|{group}", ""


def _figure(row: str, frame: str, event: str) -> tuple[float, bool]:
    """The row's events per single cast in ``frame`` (0 where unread or printed
    without being read; a frame pooled over a whose-turn reads that frame), and
    whether it was pooled."""
    frames = save_inputs()["frames"][row]
    got = frames.get(frame)
    if not got or not got["read"]:
        return 0.0, False
    pooled = bool(got["pooled"])
    if pooled:
        got = frames.get(got["pooled"])
        if not got or not got["read"] or got["pooled"]:
            return 0.0, False
    if event in got["printed_not_read"]:
        return 0.0, pooled
    return float(got[event]), pooled


def per_seen(cell: str, event: str) -> tuple[float, bool]:
    """A cell's ``event`` per seen copy on limited (the module's read) and whether a
    pooled frame went into it."""
    _one, sub, group = cell.split("|")
    data = save_inputs()
    read = data["read"]
    total, pooled = 0.0, False
    for frame, share in data["cells"][cell]["share"].items():
        if frame in read["by_group"]:
            row = f"{_ONE}|{_ALL}|{group}"
        elif frame in read["by_sub_row"] and not (
            sub == _CTR and frame in read["attack"]
        ):
            row = f"{_ONE}|{sub}|{_ALL}"
        else:
            continue
        value, was_pooled = _figure(row, frame, event)
        total += share * value
        pooled = pooled or (was_pooled and bool(value))
    return total, pooled


def _worth(card: dict, board: Board) -> tuple[float, float]:
    """(``V-bar``: the kept creature's worth averaged over the card's cast turns on
    ``board``, the board's casts of a seen copy over limited's)."""
    mv, stays = printed_value(card), stays_as(card)
    turns = cast_turns(mv, board, stays)
    here = sum(q for _t, q in turns)
    there = cast_by(mv, LIMITED, stays)
    worth = sum(q * kept_worth(board, t) for t, q in turns) / here if here else 0.0
    return worth, (here / there if there else 0.0)


def _marks(link: ProtectionLink, card: dict, sub: str, board: Board) -> list[str]:
    marks = [AS_PLAYED, UNREAD_FRAMES, SELECTED]
    if sub == _CTR:
        marks.append(RIDER_INFO)
    face = link.card
    saves = [lk for lk in pr.card_protection_links(card) if lk.card == face]
    boosts = [b for b in card_boost_links(card) if b.card == face]
    if any(lk.conditional for lk in saves) or any(
        b.amount not in ("", _FIXED) for b in boosts
    ):
        marks.append(KICKED_OR_X)
    if board.opponents > 1:
        marks.append(ONE_OPPONENT)
    return marks


def link_save(link: ProtectionLink, card: dict, board: Board) -> Save:
    """One one-shot protection link's :class:`Save` on ``board``: 0 with its word
    where the run's row leaves it out (:func:`save_row`)."""
    cell, word = save_row(link, card)
    if not cell:
        return Save("", link.unit, link.ability, word=word)
    sub = cell.split("|")[1]
    marks = _marks(link, card, sub, board)
    kept, pooled = per_seen(cell, _KEPT)
    kills = life = damage = 0.0
    if sub != _CTR:
        kills, p_kills = per_seen(cell, _KILLS)
        damage, p_damage = per_seen(cell, _DAMAGE)
        pooled = pooled or p_kills or p_damage
        if _LIFE_FAMILY in other_families(card, frozenset({link.card})):
            marks.append(LIFE_INFO)
        else:
            life, p_life = per_seen(cell, _LIFE)
            pooled = pooled or p_life
    if pooled:
        marks.append(POOLED)
    worth, ratio = _worth(card, board)
    measured = _measured(board)
    if not measured:
        kept, kills, life, damage = (e * ratio for e in (kept, kills, life, damage))
    here = MEASURED if measured else CARRIED
    inputs = [
        (PER_CAST, here),
        (FRAME_MIX, here),
        (CARRIED_CASTS, STATED),
        (CASTS, MEASURED if measured else STATED),
        (WORTH, STATED),
        (MIX, here),
        (STOCKS, here),
    ]
    return Save(
        cell,
        link.unit,
        link.ability,
        points=kept * worth,
        kept=kept,
        kills=kills,
        life=life,
        damage=damage,
        status=STATED,
        inputs=tuple(inputs),
        marks=tuple(marks),
    )


def saves(card: dict, board: Board) -> Saves:
    """``card``'s one-shot saves on ``board``: every one-shot protection link's
    :class:`Save`; the sized ones counted once an ability (its links read the same
    cast) and added over abilities."""
    parts = tuple(
        link_save(lk, card, board)
        for lk in pr.card_protection_links(card)
        if pr.link_word(lk) == pr.ONE_SHOT
    )
    once = {p.ability: p for p in reversed(parts) if p.cell}
    return Saves(
        points=sum(p.points for p in once.values()),
        kept=sum(p.kept for p in once.values()),
        kills=sum(p.kills for p in once.values()),
        life=sum(p.life for p in once.values()),
        damage=sum(p.damage for p in once.values()),
        parts=parts,
        words=tuple(dict.fromkeys(p.word for p in parts if p.word)),
        status=STATED if once else "",
        inputs=tuple(dict.fromkeys(r for p in once.values() for r in p.inputs)),
        marks=tuple(dict.fromkeys(m for p in once.values() for m in p.marks)),
    )


__all__ = [
    "KEPT_UNIT",
    "KILLS_UNIT",
    "LIFE_UNIT",
    "UNIT",
    "WORDS",
    "Save",
    "Saves",
    "link_save",
    "per_seen",
    "save_inputs",
    "save_row",
    "saves",
]
