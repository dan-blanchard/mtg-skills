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
A lasting rider (``ctr``) reads every one of its frames, the combat too: the row
counted whole cards on the turn they were cast, and the boost number of the counter
begins the turn after (G796, :func:`saves_turn`). A card whose face holds a life link
reads no life kept (its own gain is inside the figure: G249.8). ``V-bar`` is the
average over the card's cast turns ``a(t)`` (``impact.cast_turns``) of ``V(t)``
(``protection_impact.kept_worth``): the board's average creature at its kind's stock
from the next own turn (P2's first order). On Brawl and Commander (decision 73):
limited's per-cast events and frame mix CARRIED, times the board's own casts of a
seen copy over limited's (``impact.cast_by``, the card's class and mana value), the
kept creature at ``V-bar`` on the board's own cast turns and game length. Every part
is STATED (decision 25). This module holds no number but 0 and 1.

READ AT THE ROW, NOT COUNTED IN IT (quick pass): a mode, a group, a face behind the
front, a cast that gives something up (:func:`_alone_row`), and a save the card brings
as it is cycled, by its cyclings (:func:`_cycled_cell`). WHAT STANDS BESIDE THE SAVE on
the same creature for the turn is in the row (:func:`holds_beside`).

A SAVE BY THE TURNS IT IS THERE (:func:`_its_turns`): one that lasts while its card
stays, one given for good, one a chapter or a cycling brings for a turn, a turn's combat
damage stopped and the fight a spell forces read the chance a creature of yours would
have died in the rounds the save is there for, never the row's one cast.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.card_reads import part_of
from mtg_utils._analysis.links import ability_boost_impact as abi
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import (
    gates,
    having,
    how_many,
    how_often,
    own_casts,
    own_counts,
    turn_events,
)
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.ability_boost_impact import _ENDING
from mtg_utils._analysis.links.arrivals_impact import arrival_rows
from mtg_utils._analysis.links.boost_impact import _narrow_cells
from mtg_utils._analysis.links.boosts import (
    ATTACHED,
    ONE_TURN,
    BoostLink,
    card_boost_links,
    folded_keywords,
)
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draw_impact import cycled_turns
from mtg_utils._analysis.links.impact import (
    LIMITED,
    cast_by,
    cast_turns,
    impact,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._analysis.links.protection_impact import (
    _first_order,
    _gain,
    _goes_on,
    kept_worth,
)
from mtg_utils._analysis.links.trick_impact import face_types, other_families
from mtg_utils._card_ir.crosswalk.reads import (
    COND_KEYWORD,
    iter_mod_sites,
    iter_typed_nodes,
    static_mode_tag,
    tag_of,
)
from mtg_utils._card_ir.paid_costs import KICKS, picks_of, split_id

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.protection import ProtectionLink

type Turns = tuple[tuple[int, float], ...]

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
#: A planeswalker that makes a creature of itself for a turn and saves it: the body it
#: is then comes on every turn the planeswalker is out (``bodies.ANIMATED``), as one
#: that no attack ends.
ITS_OWN_BODY = "the save of the body it makes of itself: in that body's turns"
TRIGGERED = "a triggered save: its event, not the removal (M-P3)"
NOT_INSTANT = "a sorcery-speed save: cast before the removal (M-P3)"
PARKED = pr.PARKED
BACK_FACE = (
    "a save on a back face or an adventure's spell (CR 716.2): outside M-P3's row"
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
#: Why a save an ability brings stays unread (batch B9: each waits for its half).
GIVES_UP = "a save paid by giving something up: the trade unread"
WHOM = "a save an ability brings: whom it saves unread"
WHEN = "a save an ability brings: when it comes unread"
HOW_LONG = "a save for as long as its source stays: how long unread"
TAPS = "a save paid by tapping another creature: the creature tapped unread"
PHASE_GONE = "phases out: the turn it is gone unread"
NARROWED = "a save an ability brings for a kind of creature: the share there unread"
ASKS_KEYWORD = "a save whose condition asks for the keyword itself: its share unread"
#: A ZERO ANSWER (``ability_classes.ZERO_ANSWERS``, a quick reading, LOW): a back whose
#: counted share of turns only rises shows no leaving a save could have stopped.
NEVER_LEAVES = "its counted turns show no leaving of it: nothing seen to save it from"
WORDS: tuple[str, ...] = (
    GIVES_UP,
    WHOM,
    WHEN,
    HOW_LONG,
    TAPS,
    PHASE_GONE,
    NARROWED,
    ASKS_KEYWORD,
    NEVER_LEAVES,
    ACTIVATED_SELF,
    ACTIVATED_OTHERS,
    LOYALTY,
    ITS_OWN_BODY,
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
    "a lasting rider's combat on the turn it is cast: the row's; the boost number"
    " begins the turn after (G796)"
)
LIFE_INFO = "a life link of its own: its gain is inside life kept, read 0 (G249.8)"
KICKED_OR_X = "a kicked or X part: read by the row's facts, the one-creature figure"
ONE_OPPONENT = (
    "one opponent's removal: with more opponents more answers meet it (a lower end)"
)

# ── a save an ability brings (batch B9) ──────────────────────────────────────────
HALF_ROUND = "a save for a turn covers half a round of the lasting keyword's reading"
HELD_MANA = "its mana held on the opponent's turn: a share of your lands' (spare_mana)"
RULE_USES = "how often it comes, by rule (decision 79) or the attack rows (M-T2)"
HELD_LOW = "its save on your own turn unread (its mana goes on your casts), LOW"
PUMP_UNREAD = "what else it gives for the turn (power, a keyword) unread, LOW"
REDIRECT_UNREAD = "the answer it turns elsewhere unread, HIGH"
SPENT_BY_NEXT = (
    "a counter one trigger puts and the next spends: every second save at most, HIGH"
)
#: The instruction that puts a counter or removes one, by choice.
_PUT_OR_REMOVE = "ChooseCounterAdjustment"
# ── a save that gives something up, a mode, a group (batch B9's second half) ──────
PAID_BESIDE = (
    "what each use gives up is its own family's cost (creatures, cards), never taken"
    " off here: one for every creature kept"
)
SOMETHING_TO_GIVE = "something to give up: another creature by the spread, else 0.7"
ONCE_GONE = "its source is what it gives up: one use a copy"
#: a mode's, a group's and an adventure's save read the one-creature instant's cell, and
#: one whose cast gives something up
_ALONE_ROWS: frozenset[str] = frozenset({MODAL, GROUP, BACK_FACE, WITH_LEAVE, PHASE})
#: how a leave link says a cost, and a permanent that becomes a copy of another
_COST, _COPIED = "cost", "BecomeCopy"
_LANDS = "lands"
#: the save verbs a use is read for: those the cause shares hold.
_USE_VERBS: frozenset[str] = frozenset(
    {"hexproof", "shroud", "untargetable", "indestructible", "regenerate"}
)
#: the M-T2 row of an attack trigger's uses, by whom it reaches.
_ATTACK_ROWS: dict[str, str] = {
    "self": "K.trig|attacks",
    "one": "T2.one",
    "group": "T2.group",
}
#: a narrowing that leaves none out where such a save is used (none attacks yet).
_INERT: frozenset[str] = frozenset({"Non:Attacking"})
_ATTACKS = "triggered:attacks"
_DIES = "triggered:dies"
#: one use a copy: a face-down copy turned up never entered (CR 708.8)
_CAME: frozenset[str] = frozenset({"triggered:enters", "triggered:turnfaceup"})
_OWN, _OPP = "own", "opp"
_THEIRS = "theirs"
_EVERYONE = "everyone"
_YOURS, _STATIC, _TAPPED = "yours", "static", "tapped"
#: what a use can give up besides permanents (``BoostLink.spends``), read here
_GIVEN: frozenset[str] = frozenset({"discard", _LANDS, _TAPPED})
_TURN = "turn"

#: An Aura with flash that protects its bearer for the turn it enters.
LANDING_ROW = "R2P.flash.o4"
#: The cast's own sweep it takes some of yours out of (:func:`from_its_sweep`).
SWEEP_ROW = "W7.sweep"
NOT_KICKED = "cast for its own mana alone it takes none of yours out of its sweep"
#: A save the card brings by being cycled (:func:`_cycled_cell`).
CYCLED_ROW = "W7.cycled"
_CYCLED = "triggered:cycled"
_WHOLE = "all"
_ONE = "ONE"
_ALL = "ALL"
_CTR = "ctr"
_PT = "pt"
_KW = "kw"
_AIMED = "aimed"
_DESTROY = "destroy"
#: A frame's cast on the opponent's turn ("C|oppo_attack").
_THEIR_TURN = "oppo_"
_KEPT = "kept"
_KILLS = "kills"
_LIFE = "life_kept"
_DAMAGE = "damage"
_ONE_SHOT = "one_shot"
_ACTIVATED = "activated"
_TRIGGERED = "triggered"
_LOYALTY = "loyalty"
_SELF = "self"
_CHOSEN = "chosen"
#: how a boost link says one creature it names
_ONE_CREATURE = "one"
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
    """:func:`_sub_row_of` the boosts of the face ``face``."""
    return _sub_row_of([b for b in card_boost_links(card) if b.card == face])


def _sub_row_of(boosts: Sequence[BoostLink]) -> str:
    """``ctr`` (a boost held past the turn), ``pt`` (a one-turn boost raising power or
    toughness), else ``kw``."""
    if any(b.held not in ONE_TURN for b in boosts):
        return _CTR
    if any((b.power or 0) > 0 or (b.toughness or 0) > 0 for b in boosts):
        return _PT
    return _KW


def save_row(
    link: ProtectionLink, card: dict, *, alone: bool = False
) -> tuple[str, str]:
    """(the cell ``ONE|<sub-row>|<verb group>`` a one-shot protection link reads,
    ``""`` with the word where it reads none): the run's row rule on the link's
    face (``plan-protection-one-shots.md`` section 2). With ``alone`` (the quick
    pass, :data:`_ALONE_ROWS`) the save's own mode alone is read (CR 700.2a), a group
    as the one creature of it an answer meets, an instant's face behind the front."""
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
    if alone and link.option is not None:
        saves = [lk for lk in saves if lk.option == link.option]
        boosts = [b for b in boosts if b.option == link.option]
    if any(lk.parked for lk in saves) or any(b.parked for b in boosts):
        return "", PARKED
    if link.back_face and not alone:
        return "", BACK_FACE
    # (an instruction after the first is no mode: "that creature also gains ...")
    modes = any(b.key_units > 1 and b.option is not None for b in boosts)
    if modes and not (alone and link.option):
        return "", MODAL
    if _leaves(link, card, face, alone=alone):
        return "", WITH_LEAVE
    verbs = {lk.verb for lk in saves}
    phased = alone and verbs & set(pop["phase_verbs"])
    if not verbs & set(pop["save_verbs"]) and not phased:
        if verbs <= set(pop["fog_verbs"]):
            return "", FOG
        return "", PHASE if verbs & set(pop["phase_verbs"]) else NO_SAVE_VERB
    kinds = {*pop["save_verbs"], *(pop["phase_verbs"] if phased else ())}
    if all(lk.conditional for lk in saves if lk.verb in kinds) and not (
        _asks_a_count(link, card)
    ):
        return "", CONDITIONAL
    who = {lk.protects for lk in saves}
    if not who <= set(pop["protects"]) and not (alone and _GROUP in who):
        return "", GROUP if _GROUP in who else NOT_ONE
    # out of play is out of reach of an aimed answer and of any other (CR 702.26b)
    group = _AIMED if phased or verbs & set(pop["aimed_verbs"]) else _DESTROY
    # a mode's own boosts alone say what comes with its save
    mode = part_of(card, link.option) if alone and link.option else card
    return f"{_ONE}|{_sub_row(face, mode)}|{group}", ""


def _cycled_cell(link: ProtectionLink, card: dict) -> str:
    """The cell a save reads that the card brings by being cycled ("When you cycle this
    card, ... it gains trample and indestructible until end of turn"): cycling is an
    ability of the card in hand (CR 702.29a), used when its player chooses, so the save
    comes in answer as an instant's does. Its own ability's links say the sub-row and
    the verb group; ``""`` where the row would leave such an instant out."""
    if link.delivery != _CYCLED or link.protects != _CHOSEN or link.conditional:
        return ""
    pop = save_inputs()["population"]
    beside = [b for b in card_boost_links(card) if b.unit == link.unit]
    verbs = {lk.verb for lk in pr.card_protection_links(card) if lk.unit == link.unit}
    if any(b.parked for b in beside) or not verbs & set(pop["save_verbs"]):
        return ""
    group = _AIMED if verbs & set(pop["aimed_verbs"]) else _DESTROY
    return f"{_ONE}|{_sub_row_of(beside)}|{group}"


def _cell_read(
    link: ProtectionLink, card: dict
) -> tuple[str, str, Mapping[str, Any] | None]:
    """(the cell a save reads, else its word, the quick pass's row it is read at)."""
    if link.as_it_lands:
        # cast in answer, as an instant that leaves its boost on the creature
        return f"{_ONE}|{_CTR}|{_AIMED}", "", qp.row(LANDING_ROW)
    if cycled := _cycled_cell(link, card):
        return cycled, "", qp.row(CYCLED_ROW)
    row = _alone_row(link, card)
    cell, word = save_row(link, card, alone=row is not None)
    return cell, word, row


def saves_turn(b: BoostLink, card: dict) -> float | None:
    """Whether a save's row holds what ``b``, a boost that STAYS on the creature the
    save protects, does on the turn it is cast (G796 (2): the row counted whole cards,
    the counter's combat too), and on what share of the casts that is the opponent's
    turn (the cell's own frames); ``None`` where no save holds it."""
    if b.held in ONE_TURN:
        return None
    for lk in pr.card_protection_links(card):
        same = (lk.unit, lk.option) == (b.unit, b.option) or (
            lk.as_it_lands and b.held == ATTACHED
        )
        once = lk.lasting == _ONE_SHOT or lk.delivery == _CYCLED or lk.as_it_lands
        cell = _cell_read(lk, card)[0] if same and once else ""
        if cell and cell.split("|")[1] == _CTR:
            share = save_inputs()["cells"][cell]["share"]
            theirs = sum(q for frame, q in share.items() if f"|{_THEIR_TURN}" in frame)
            return theirs / sum(share.values())
    return None


def _cycled_turns(link: ProtectionLink, card: dict, board: Board) -> Turns:
    """One average copy's cyclings by own turn: the line's own count where ``board``
    reads own counts and it has one, else the cycled share on the card's cast turns."""
    counted = own_counts.use(card, link.unit) if board.own_counts else None
    if counted is not None:
        return tuple(enumerate(counted.uses, start=1))
    return cycled_turns(card, board)


def _leaves(link: ProtectionLink, card: dict, face: str, *, alone: bool) -> bool:
    """Whether the save's face also makes a permanent leave; read ``alone``, its own
    mode (``card_reads.part_of``), and past what is given up for the cast."""
    if not alone:
        return _LEAVE in other_families(card, frozenset({face}))
    held = card_leave_links(part_of(card, link.option) if link.option else card)
    return any(lk.card == face and not _is_the_price(lk) for lk in held)


def _is_the_price(link: DeathLink) -> bool:
    """Whether what leaves is no removal but what the save's own cast gives up ("As an
    additional cost to cast this spell, sacrifice a creature"), or your own legendary
    permanent copied (CR 704.5j; your choice): each stands apart, and the save is the
    save it is."""
    return link.whose == _YOURS and (link.role == _COST or link.verb == _COPIED)


def _alone_row(link: ProtectionLink, card: dict) -> Mapping[str, Any] | None:
    """The quick-pass row that reads a one-shot save left out as a mode, a group, a
    face behind the front or one whose cast gives something up, where its own part
    alone has a cell; ``None`` otherwise."""
    word = save_row(link, card)[1]
    if word not in _ALONE_ROWS or not save_row(link, card, alone=True)[0]:
        return None
    part = link.protects == _GROUP and _group_of_a_kind(link, card)
    if part and not _kind_named(link, card):
        return None
    return qp.row_for(qp.PROTECTION, word, link)


def _kind_named(link: ProtectionLink, card: dict) -> str:
    """The one kind of creature a one-shot group save names, where a file counts it
    ("Creatures you control with power 4 or greater gain hexproof"), else ``""``."""
    named = {
        token
        for b in card_boost_links(card)
        if (b.ability, b.option, b.who) == (link.ability, link.option, _GROUP)
        for token in b.narrowed
        if token not in _INERT
    }
    if len(named) != 1 or link.quality or link.protects != _GROUP:
        return ""
    (kind,) = named
    return kind if having.share_counted(kind) else ""


def _one_to_save(link: ProtectionLink, card: dict, board: Board) -> float:
    """How often the spell, as it is cast, finds what its save asks for: one of yours of
    the kind it names (:func:`_kind_named`), or its condition ("if you gained life this
    turn") where that is counted; 1 for a save that asks nothing."""
    kind, b = _kind_named(link, card), _beside(link, card)
    if not kind and not _asks_a_count(link, card):
        return 1.0
    turns = cast_turns(printed_value(card), board, stays_as(card))
    so = _is_so(link, b, card, board)
    met = sum(
        q * so(t)
        if not kind
        else q * (having.creatures(kind, 1, board, t, out=False, itself=False) or 0.0)
        for t, q in turns
    )
    seen = sum(q for _t, q in turns)
    return met / seen if seen else 0.0


def _asks_a_count(link: ProtectionLink, card: dict) -> bool:
    """Whether the save of a later instruction waits for something a file counts."""
    b = _beside(link, card)
    return b is not None and b.conditional and b.asks is not None


def holds_beside(b: BoostLink, card: dict) -> bool:
    """Whether a save's row holds what ``b`` gives for the turn beside it (G765 (1)):
    the row counted whole cards, the creatures they killed, the creatures and the life
    they kept, so a raise or a keyword on the creature the save protects is in it, and
    a save the row is read for (a mode: :func:`_alone_row`) is read with it. Its
    own ability's, on the one creature it names: another creature's, a group's and a
    boost that stays are none of the save's."""
    return (
        b.held in ONE_TURN
        and b.who == _ONE_CREATURE
        and any(
            (lk.unit, lk.option) == (b.unit, b.option)
            and lk.protects == _CHOSEN
            and (lk.verb in folded_keywords(b) or (b.targeted and b.targets == 1))
            and _reads_the_row(lk, card)
            for lk in pr.card_protection_links(card)
        )
    )


def _reads_the_row(link: ProtectionLink, card: dict) -> bool:
    """Whether a save has a cell of the instants' row: as one of them, by
    :func:`_alone_row`, or by a cycling."""
    if link.lasting != _ONE_SHOT:
        return bool(_cycled_cell(link, card))
    return bool(save_row(link, card)[0]) or _alone_row(link, card) is not None


def _group_of_a_kind(link: ProtectionLink, card: dict) -> bool:
    """Whether a one-shot group save reaches less than all your creatures: a group
    narrowed on its boost link ("creatures you control with +1/+1 counters on them"),
    a save from a quality alone, a group of everyone's no creature stands in ("Lands
    gain shroud"): the one-creature figure is not its (decision 13)."""
    part = (link.ability, link.option)
    saves = [
        lk
        for lk in pr.card_protection_links(card)
        if (lk.ability, lk.option) == part and lk.protects == _GROUP
    ]
    boosts = [b for b in card_boost_links(card) if (b.ability, b.option) == part]
    return (
        all(lk.quality for lk in saves)
        or any(b.who == _GROUP and set(b.narrowed) - _INERT for b in boosts)
        or (link.whose == _EVERYONE and not boosts)
    )


def _to_give(
    link: ProtectionLink, b: BoostLink | None, board: Board
) -> Callable[[int], float]:
    """The chance on own turn ``u`` that a save's use has what it gives up: itself or
    a land, always; another permanent, another creature of yours beside it
    (``Board.untapped_others``); a card, or counters off itself, the board's one
    condition value."""
    spent = {kind for kind, _n in b.spends} if b is not None else set()
    if link.gives_itself or spent == {_LANDS}:
        return lambda _u: 1.0
    if b is not None and b.permanents_given:
        return lambda u: board.untapped_others(b.permanents_given, u)
    return lambda _u: board.conditional


def _one_use_a_copy(
    unit: tuple[ProtectionLink, ...],
    rows: list[tuple[int, float, Mapping[str, Any], float]],
    out: Mapping[int, float],
) -> list[tuple[int, float, Mapping[str, Any], float]]:
    """``rows`` on the copies that have not given themselves up yet: each turn's uses
    (the answers stopped, over the copies out) taken off the turns after it."""
    left, kept = 1.0, []
    for turn, x, cell, spread in rows:
        kept.append((turn, x * left, cell, spread))
        _y, _s, _r, stops, _o = _first_order(unit, [(turn, x, cell, spread)])
        left *= 1 - min(1.0, stops / out[turn]) if out[turn] else 1.0
    return kept


def _word_of(link: ProtectionLink) -> str:
    """The word a save an ability brings is left out under: its row's."""
    if link.lasting != _ACTIVATED:
        return TRIGGERED
    if link.gives_up and link.delivery != _LOYALTY:
        return GIVES_UP
    return _activated_word(link)


def _beside(link: ProtectionLink, card: dict) -> BoostLink | None:
    """The one-turn boost link of the save's own use that hands its keyword out: whom
    it reaches, its side and its event are that link's facts."""
    return next(
        (
            b
            for b in card_boost_links(card)
            if b.unit == link.unit
            and b.held in ONE_TURN
            and link.verb in folded_keywords(b)
        ),
        None,
    )


def _while_there(link: ProtectionLink, card: dict) -> BoostLink | None:
    """The boost of the save's own use that hands its keyword to a creature of yours for
    as long as its source stays: whom is read."""
    return next(
        (
            b
            for b in card_boost_links(card)
            if b.unit == link.unit
            and b.held == _STATIC
            and b.side == _YOURS
            and link.verb in folded_keywords(b)
        ),
        None,
    )


def use_word(link: ProtectionLink, card: dict) -> str:
    """Why a save an ability brings (activated, triggered) is not read (``""``: it
    is, by its row of ``data/quick_pass.json``)."""
    if _cycled_cell(link, card):
        return ""
    word = _word_of(link)
    if word == LOYALTY:
        return ITS_OWN_BODY if link.protects == _SELF else word
    if link.back_face:
        return BACK_FACE
    picked = _of_the_answers(link) is not None
    if (link.quality or link.verb == "protection") and not picked:
        return pi.QUALITY
    gone = link.verb in save_inputs()["population"]["phase_verbs"]
    if gone and (link.protects != _SELF or link.lasting != _ACTIVATED):
        return PHASE_GONE
    if link.verb not in _USE_VERBS and not gone and not picked:
        return FOG if link.verb == "prevent_damage" else NO_SAVE_VERB
    b = _beside(link, card)
    if link.gives_up:
        # counters off itself: whether they are there is the one condition value, what
        # they were worth is the line's price (``prices``)
        if not link.gives_counters and (
            b is None
            or not (
                link.gives_itself
                or b.permanents_given
                or {kind for kind, _n in b.spends} & _GIVEN
            )
        ):
            return GIVES_UP  # life; a card of a kind, not on its link
        if b is not None and {kind for kind, _n in b.spends} == {_TAPPED}:
            return TAPS
    if b is None and _while_there(link, card) is not None:
        return HOW_LONG
    # a group is read off the save's own link: what is left is when it comes
    if b is None and link.protects == _GROUP and link.lasting == _ACTIVATED:
        return WHEN
    if link.protects != _SELF or link.lasting == _TRIGGERED:
        if b is None or b.side == _THEIRS or b.who not in (*_ATTACK_ROWS, "bearer"):
            return WHOM
        if _narrow_cells(b)[1] if b.who == _GROUP else _narrow_pick(b):
            return "" if link.lasting == _ACTIVATED else NARROWED
    if any(name == COND_KEYWORD for name, _n in link.condition_reads):
        return ASKS_KEYWORD
    if link.lasting == _TRIGGERED and b is not None and _comes(b) is None:
        return WHEN
    if link.protects == _SELF and bp.kind_of(card_body(card)) is None:
        return pi.UNREAD_BODY if card_body(card).creature else pi.NONCREATURE
    known = [x for x in (link, b) if x is not None]
    return "" if qp.row_for(qp.PROTECTION, word, *known) else word


def save_word(link: ProtectionLink, card: dict) -> str:
    """Why a save for a turn reads 0 (``""``: M-P3's row or a use reads it)."""
    if link.as_it_lands or from_its_sweep(link, card) or _its_turns(link, card):
        return ""
    if link.lasting in (_ACTIVATED, _TRIGGERED):
        return use_word(link, card)
    return "" if _alone_row(link, card) else save_row(link, card)[1]


def _its_turns(link: ProtectionLink, card: dict) -> str:
    """How a save no other reading holds says on which turns it is there
    (:func:`_turns_there`), ``""`` for none: as long as a source that turns no creature
    stays (:data:`_WHILE`), for good on a creature that gives itself the line
    (:data:`_FOR_GOOD`), for a turn on all of yours, by a chapter, by a cycling or by a
    spell that stops a turn's combat damage (:data:`_A_TURN`, :data:`_CYCLED`,
    :data:`_FOG_SPELL`), for the fight the same spell forces (:data:`_FOUGHT`)."""
    b = _beside(link, card)
    yours = link.protects == _GROUP and link.whose == _YOURS
    if yours and link.delivery == _CYCLED and b is not None:
        return _CYCLED
    if link.protects == _GROUP and link.verb == _PREVENT and not link.parked:
        if yours and link.lasting == _TRIGGERED:
            return _A_TURN
        spell = link.lasting == _ONE_SHOT and link.delivery == _SPELL
        combat = link.stops == (pr.COMBAT,)  # not "all damage target spell would deal"
        if spell and combat and link.whose == _EVERYONE and not link.conditional:
            return _FOG_SPELL
    if b is None and yours and link.lasting == _ACTIVATED and _for_good(link, card):
        return _FOR_GOOD
    if link.lasting == _ONE_SHOT and link.protects == _CHOSEN and _fights(link, card):
        return _FOUGHT
    first = link.lasting == _TRIGGERED and link.protects == _CHOSEN
    if b is None and first and not card_body(card).creature:
        held = _while_there(link, card)
        return _WHILE if held is not None and held.chapter <= 1 else ""
    return ""


def _fights(link: ProtectionLink, card: dict) -> bool:
    """Whether a sorcery saves from lethal damage the creature it has everything able
    to block it block ("All creatures able to block target creature this turn do so ...
    That creature gains indestructible"): its save is for that fight, no answer."""
    at = gates.unit_of(card, link)
    if at is None or link.verb != "indestructible":
        return False
    if save_inputs()["population"]["face"] in face_types(card, link.card):
        return False
    return any(
        static_mode_tag(node) == "MustBeBlockedByAll"
        for unit in at[0].units
        for node in iter_typed_nodes(unit.node)
    )


def _out_of_its_fight(link: ProtectionLink, card: dict, board: Board) -> Save:
    """The creature kept from the fight its own spell forces: on the turns the spell is
    cast, as often as what the save asks is so and two or more of theirs are there to
    block (one is an ordinary block: LOW), a creature of yours at its worth from the
    next turn (your average one: LOW, its player names the best)."""
    b = _beside(link, card)
    so = _is_so(link, b, card, board)
    whom = b if b is not None else _all_of_yours(link)
    points = kept = 0.0
    for t, q in cast_turns(printed_value(card), board, stays_as(card)):
        both = sum(p for n, p in board.spread(_THEIRS, t) if n > 1)
        there = min(1.0, bi.pick_reach(whom, card, board, t)[0])
        saved = q * so(t) * both * there
        kept += saved
        points += saved * kept_worth(board, t)
    here = MEASURED if _measured(board) else CARRIED
    return Save(
        _FOUGHT,
        link.unit,
        link.ability,
        points=points,
        kept=kept,
        status=STATED,
        inputs=((FORCED_FIGHT, STATED), (WORTH, STATED), (STOCKS, here)),
        marks=(SELECTED,),
    )


def _for_good(link: ProtectionLink, card: dict) -> bool:
    """Whether the ability gives its own creature, for good, the line that protects
    ("it gains 'Other creatures you control have indestructible'")."""
    at = gates.unit_of(card, link)
    if at is None or not card_body(card).creature:
        return False
    node = at[0].units[at[1]].node
    return getattr(node, "duration", None) == _PERMANENT and any(
        tag_of(mod) == "GrantStaticAbility" for _s, mod in iter_mod_sites(node)
    )


def _all_of_yours(link: ProtectionLink) -> BoostLink:
    """Whom a group save reaches that is no boost: all your creatures (the others)."""
    return BoostLink(
        card=link.card,
        rule=link.rule,
        verb=link.verb,
        held=_STATIC,
        who=_GROUP,
        side=_YOURS,
        others=link.protects == _GROUP and link.lasting == _ACTIVATED,
        delivery="static",
        repeatable=True,
        unit=link.unit,
    )


def _turns_there(
    link: ProtectionLink, card: dict, board: Board, how: str
) -> Turns | None:
    """The rounds, by own turn, a save of :func:`_its_turns` is there, ``None`` where
    the board has no count of its uses. Of a source that stays, the rounds it is still
    there after (a Saga's last chapter ends it before combat, CR 715.4); of a line given
    for good, each use's rounds by a creature's stay from that turn; for a turn, half a
    round: your own, or the opponent's for a spell cast there."""
    half = abi.ability_boost_rates()["read"]["half_round"][_TURN]
    if how == _WHILE:
        came = dict(arrival_rows(card, board))
        out = turn_weights(printed_value(card), board, stays_as(card))
        return tuple((u - 1, max(w - came.get(u, 0.0), 0.0)) for u, w in out)
    if how == _FOG_SPELL:
        turns = cast_turns(printed_value(card), board, stays_as(card))
        return tuple((t, q * half[_OPP]) for t, q in turns)
    if how == _CYCLED:
        return tuple((t, q * half[_OWN]) for t, q in _cycled_turns(link, card, board))
    counted = own_counts.on(card, link, board).own_use
    if counted is None:
        return None
    uses = tuple((t, q) for t, q in enumerate(counted.uses, start=1) if q)
    if how == _A_TURN:
        return tuple((t, q * half[_OWN]) for t, q in uses)
    return tuple(
        (u, q * there)
        for t, q in uses
        for u, there in bi.token_stay(t, board, one_turn=False)
    )


def _attack_met(card: dict, board: Board) -> float:
    """The life a spell that stops a turn's combat damage keeps: on each turn it is
    cast, what attacks you on such a turn (``turn_events``), at your opponents' mean
    power, less those blocked. LOW: its player waits for the large attack."""
    turns = cast_turns(printed_value(card), board, stays_as(card))
    each = board.mean_power() * (1 - board.blocked)
    return each * sum(
        q * max(1.0, turn_events.per_turn(_ATTACKED, t, after=True) / there)
        for t, q in turns
        if (there := turn_events.at_least(_ATTACKED, 1, t, after=True))
    )


def _by_its_turns(link: ProtectionLink, card: dict, board: Board, how: str) -> Save:
    """A save read by the rounds it is there (:func:`_turns_there`): on each, the
    creatures of yours it reaches, by the part of what takes them it stops
    (``protection_impact``'s first order, as :func:`_by_use` reads a use). Of a Fog the
    life kept as well; what it keeps of theirs is left out (HIGH)."""
    fog = how == _FOG_SPELL
    there = None if fog and not _measured(board) else link
    turns = _turns_there(link, card, board, how) if there is not None else None
    if turns is None:
        word = FOG if link.verb == _PREVENT else WHEN
        return Save("", link.unit, link.ability, word=word)
    unit = tuple(
        lk
        for lk in pr.card_protection_links(card)
        if (lk.ability, lk.protects) == (link.ability, link.protects)
        and _its_turns(lk, card) == how
    )
    held = _while_there(link, card) if how == _WHILE else _beside(link, card)
    whom = held or _all_of_yours(link)
    reach = bi.group_reach if whom.who == _GROUP else bi.pick_reach
    rows = []
    for u, x in turns:
        if x > 0 and 0 < u < len(board.reaches):
            n, cell = reach(whom, card, board, u)
            rows.append((u, x * n * _goes_on(board, u), cell, 0.0))
    points, _split, _turned, kept, _second = _first_order(unit, rows)
    here = MEASURED if _measured(board) else CARRIED
    marks = [REDIRECT_UNREAD, *([THEIRS_TOO] if fog else [])]
    counted = own_counts.on(card, link, board).own_use
    if counted is not None and counted.mark == own_counts.CEILING:
        marks.append(COUNTED_A_MOST)
    return Save(
        how,
        link.unit,
        link.ability,
        points=points,
        kept=kept,
        life=_attack_met(card, board) if fog else 0.0,
        status=STATED,
        inputs=((pi.SHARES, here), (ROUNDS_THERE, STATED), (STOCKS, here)),
        marks=tuple(marks),
    )


def _of_the_answers(link: ProtectionLink) -> float | None:
    """The share of the answers a save from a quality stops: one named in answer, or one
    a group of yours gets for the turn; ``None`` for a save from every answer and for a
    quality no share is counted for."""
    of = pi.chosen(link)
    return pi.group_share(link) if of is None else of


def from_its_sweep(link: ProtectionLink, card: dict) -> bool:
    """Whether a spell takes some of yours out of play before its own sweep comes
    ("Choose up to X creatures ... you control, where X is the number of times this
    spell was kicked. Those permanents phase out. ~ deals 5 damage to each creature"):
    CR 702.26b, a creature phased out can't be affected by anything else."""
    return (
        link.lasting == _ONE_SHOT
        and link.protects == _CHOSEN
        and link.most == how_many.KICKED
        and link.verb in save_inputs()["population"]["phase_verbs"]
        and any(
            lk.card == link.card and lk.reach == _WHOLE and lk.whose != _THEIRS
            for lk in card_leave_links(card)
        )
    )


def _out_of_its_sweep(link: ProtectionLink, card: dict, board: Board) -> Save:
    """What of yours lives through the card's own sweep on the way it is cast: one for
    each time that way kicks it, as many as are there, never more than the sweep takes
    of yours (``impact``), each at its own worth from the next turn."""
    kind, kicks = picks_of(split_id(str(card.get("oracle_id") or ""))[1])
    if kind != KICKS or not kicks:
        return Save("", link.unit, link.ability, word=NOT_KICKED)
    turns = cast_turns(printed_value(card), board, stays_as(card))
    each = [
        (t, q * sum(board.at_least(_YOURS, n + 1, t) for n in range(len(kicks))))
        for t, q in turns
    ]
    # (the count of what it was logged to take of yours has the kept ones out already)
    swept = impact(card, replace(board, own_counts=False), _YOURS)[0]
    kept = min(sum(q for _t, q in each), swept)
    got = Save(
        SWEEP_ROW,
        link.unit,
        link.ability,
        points=kept * _worth_on(tuple(each), board),
        kept=kept,
        status=STATED,
        inputs=((CASTS, STATED), (WORTH, STATED)),
    )
    return qp.marked(got, qp.row(SWEEP_ROW))


def _narrow_pick(b: BoostLink) -> bool:
    """Whether a pick is narrowed to a kind no file counts among your creatures
    (``boost_impact.pick_kind``)."""
    return bool(set(b.narrowed) - _INERT) and not bi.pick_kind(b)


def _comes(b: BoostLink) -> tuple[float, float, int] | None:
    """(uses on the turn its source arrives, uses each later own turn, a chapter's
    lag) of a trigger: decision 79's rules and the M-T2 attack rows; ``None`` where
    neither says. Below 0 stands for the board's own event rate."""
    attack = _ATTACK_ROWS.get(b.who, "")
    rate = (
        float(abi.ability_boost_rates()["rows"][attack][_OWN]["rate"])
        if attack
        else 0.0
    )
    if b.delivery == _ATTACKS:
        if b.watch_narrowed == bi.SADDLED:
            # "whenever this creature attacks while saddled" (CR 702.171b): the counted
            # share of a Mount's attacks, as its boosts are read (row B8.3)
            rate *= having.turn_counts()["saddled"]
        return (0.0, rate, 0) if attack else None
    if b.delivery == _DIES:  # its own death: once, its source gone
        return None
    rule = abi.use_rule(b)
    if rule == abi.CHAPTER:
        return 1.0, 0.0, max(b.chapter - 1, 0)
    if rule == abi.ARRIVAL:
        return 1.0, 0.0, 0
    if rule == abi.FACE_UP:
        return qp.factor(qp.row(abi.FACE_UP)), 0.0, 0
    if rule == abi.ENTERS_ATTACKS and attack:
        return 1.0, rate, 0
    if rule == abi.STEP and b.step not in _ENDING:
        return 0.0, 1.0, 0
    return (0.0, -1.0, 0) if rule == abi.EVENT_RULE else None


#: How a save says on which turns it is there (:func:`_its_turns`).
_WHILE, _FOR_GOOD = "while its source stays", "given for good"
_A_TURN, _FOG_SPELL = "a turn, on all of yours", "a turn's combat damage"
_FOUGHT = "the fight its own spell forces"
FORCED_FIGHT = "a creature two or more block dies but for the save"
_PERMANENT, _PREVENT, _SPELL = "Permanent", "prevent_damage", "spell"
_ATTACKED = "attacked_you"
ROUNDS_THERE = (
    "the rounds it is there: its uses, by its source's or its creature's stay"
)
#: Said on the figure of a save whose line's uses are a ceiling (``own_counts``).
COUNTED_A_MOST = "its uses are counted as the most there can be, HIGH"
THEIRS_TOO = "their creatures live through that combat too: unread, HIGH"

#: The quick-pass row of a save for one kind of creature (:func:`_of_a_kind`).
_KIND_ROW = "WW.8"


def _of_a_kind(b: BoostLink) -> bool:
    """Whether the save is for a kind of creature no cell reads (:data:`NARROWED`)."""
    return bool(_narrow_cells(b)[1] if b.who == _GROUP else _narrow_pick(b))


def _covers(
    link: ProtectionLink, b: BoostLink | None, card: dict, board: Board
) -> tuple[Callable[[int], float], Callable[[int], float], int]:
    """(the share of a round the save covers on the own turn ``u`` its source arrives
    on, on own turn ``u`` after it, a chapter's lag). An activation's mana is held on
    the opponent's turn alone and goes on the source itself as it arrives, so a save
    that asks mana covers nothing of that round; one that asks NONE covers it as any
    other (:func:`_ready`): the share of
    your lands' mana a held ability may take (``Board.spare_mana``) over what it
    asks. A trigger covers the turn it comes on. A condition is as often so as its
    counts say on that turn (:func:`_is_so`)."""
    half = abi.ability_boost_rates()["read"]["half_round"][_TURN]
    so = _is_so(link, b, card, board)
    kind = qp.factor(qp.row(_KIND_ROW)) if b is not None and _of_a_kind(b) else 1.0
    if link.lasting == _ACTIVATED or b is None:
        asked = float(link.mana or 0)
        f = half[_OPP] * kind
        there = _to_give(link, b, board) if link.gives_up else lambda _u: 1.0

        def later_on(u: int) -> float:
            fits = min(1.0, u * board.spare_mana / asked) if asked else 1.0
            return f * so(u) * there(u) * fits

        ready = _ready(link)
        return (lambda u: later_on(u) if ready else 0.0), later_on, 0
    first, later, lag = _comes(b) or (0.0, 0.0, 0)
    f = half[_OWN] * kind
    if later < 0:
        event = b.rate_event
        if b.who != "one" and isinstance(event, how_often.Event):
            # a second one the same turn protects the same creatures again
            event = replace(event, once=True)
        return (
            (lambda u: f * so(u) * first),
            (lambda u: f * so(u) * _comes_on(event, board, u)),
            lag,
        )
    return lambda u: f * so(u) * first, lambda u: f * so(u) * later, lag


def _is_so(
    link: ProtectionLink, b: BoostLink | None, card: dict, board: Board
) -> Callable[[int], float]:
    """How often by own turn what a save's line asks is so, 1 where it asks nothing: as
    the boost of the same line reads it ("whenever Luke Cage attacks ALONE":
    ``gates.by_turn``), at the board's one condition value where no file counts it."""
    asks = next((x for x in (b, link) if x is not None and x.conditional), None)
    if asks is None:
        return lambda _u: 1.0
    return gates.by_turn(asks, card, board)[1]


def _comes_on(event: object, board: Board, turn: int) -> float:
    """How often the round of own turn ``turn`` brings what a save's trigger waits for
    (``how_often``), the board's stated rate where no row holds it."""
    if not isinstance(event, how_often.Event):
        return board.event_rate
    return sum(how_often.on_turn(event, board, turn))


def _round_before(link: ProtectionLink, b: BoostLink | None, card: dict) -> bool:
    """Whether a trigger's save comes as its source does on your own turn (its
    entering, or a Saga's chapter), so it reads the round before that turn. A source
    that comes at instant speed (it prints Flash, or is turned face up) keeps the
    round it reads."""
    if b is None or link.lasting == _ACTIVATED:
        return False
    if abi.use_rule(b) not in (abi.ARRIVAL, abi.ENTERS_ATTACKS, abi.CHAPTER):
        return False
    return "Flash" not in (card.get("keywords") or ())


def _ready(link: ProtectionLink) -> bool:
    """Whether an activated save may be used in the round its source arrives: it asks
    no mana (what you had went on the source) and no {T} (the opponent's turn after it
    comes still finds a creature sick, CR 302.6)."""
    return link.lasting == _ACTIVATED and not link.mana and not link.tap


def _rounds_after(link: ProtectionLink, card: dict, board: Board) -> dict[int, float]:
    """The turns the source is out that a save of its covers for others, the round it
    arrives on left out where an activation is not :func:`_ready` then."""
    out = dict(turn_weights(printed_value(card), board, stays_as(card)))
    if link.lasting == _ACTIVATED and not _ready(link):
        for turn, came in arrival_rows(card, board):
            out[turn] = max(out.get(turn, 0.0) - came, 0.0)
    return out


def _only_comes(board: Board) -> bool:
    """Whether ``board`` reads a back that no turn of its counted stay shows leaving
    (``impact.Face.out``: a share of all casts that rises to the end)."""
    out = board.face.out if board.face is not None else ()
    return bool(out) and all(now >= was for row in out for was, now in pairwise(row))


def _by_use(link: ProtectionLink, card: dict, board: Board) -> Save:
    """A save an ability brings on ``board``: the lasting keyword's reading (its
    share of the departures, ``protection_impact``) times the share of each round it
    covers (:func:`_covers`): on the card's own body its kept stay, on another
    creature of yours the grants' first order on whom it reaches. A trigger on your
    own turn covers the round before (:func:`_round_before`; an
    :data:`~ability_boost_impact.EVENT_RULE` event's later uses too)."""
    word = _word_of(link)
    b = _beside(link, card)
    itself = link.gives_itself
    if b is not None and itself:  # what it gives up is not there to be saved
        b = replace(b, others=True)
    row = qp.row_for(qp.PROTECTION, word, link)
    if row is None:  # never: a read use has its row (:func:`use_word`)
        return Save("", link.unit, link.ability, word=word)
    unit = tuple(
        lk
        for lk in pr.card_protection_links(card)
        if (lk.ability, lk.protects) == (link.ability, link.protects)
        and not use_word(lk, card)
    )
    first, later, lag = _covers(link, b, card, board)
    # a colour or a card type named in answer: the share of the answers that have one
    of = _of_the_answers(link)
    share_row = pi.QUALITY_ROW if pi.chosen(link) is None else pi.CHOSEN_ROW
    marks = [PUMP_UNREAD] if b is not None else []
    if b is not None and _PUT_OR_REMOVE in b.unit_effects:
        marks.append(SPENT_BY_NEXT)
    if link.protects == _SELF:
        if _only_comes(board):
            return Save("", link.unit, link.ability, word=NEVER_LEAVES)
        kind = str(bp.kind_of(card_body(card)))
        phi = tuple(
            p * (1 if of is None else of) for p in pi.shares(unit, kind, "attributed")
        )
        moved = _round_before(link, b, card)
        held = link.lasting == _ACTIVATED or b is None
        stay = pi.kept_stay(
            card,
            board,
            phi,
            # round ``came`` holds your next turn too: a trigger's first later use
            lambda came, u: (
                (0.0 if moved else first(u)) + (0.0 if held else later(u))
                if u == came
                else later(u)
            ),
        )
        points, kept = _gain(card, board, stay), stay.stops
    else:
        reach = bi.group_reach if b is not None and b.who == _GROUP else bi.pick_reach
        # an activation's arrival round is among the rounds out already
        came = []
        if link.lasting != _ACTIVATED and b is not None:
            arrives = replace(b, cast=True)
            for t, a in arrival_rows(card, board):
                x = a * first(t)
                if not _round_before(link, b, card):
                    came.append((t + lag, x, b))
                    continue
                # its games reached this turn already: ``_goes_on`` is no part of it
                on = _goes_on(board, t + lag - 1) if not lag else 1.0
                came.append((t + lag - 1, x / on if on else 0.0, arrives))
        out = _rounds_after(link, card, board)
        arrived = dict(arrival_rows(card, board))
        before = b is not None and abi.use_rule(b) == abi.EVENT_RULE
        rounds = [
            (u - 1, (w - arrived.get(u, 0.0)) * later(u), b)
            if before
            else (u, w * later(u), b)
            for u, w in out.items()
        ]
        rows = []
        for u, x, whom in [*came, *rounds]:
            if x > 0 and whom is not None and 0 < u < len(board.reaches):
                n, cell = reach(whom, card, board, u)
                rows.append((u, x * n * _goes_on(board, u), cell, 0.0))
        if itself:
            rows = _one_use_a_copy(unit, rows, out)
        if of is not None:
            rows = [(u, x * of, cell, beside) for u, x, cell, beside in rows]
        points, _split, _turned, kept, _second = _first_order(unit, rows)
        marks.append(REDIRECT_UNREAD)
    if link.lasting == _ACTIVATED:
        marks.append(HELD_LOW)
    if link.gives_up:
        marks += [PAID_BESIDE, *([ONCE_GONE] if itself else [])]
    here = MEASURED if _measured(board) else CARRIED
    got = Save(
        str(row["id"]),
        link.unit,
        link.ability,
        points=points,
        kept=kept,
        status=STATED,
        inputs=(
            (pi.SHARES, here),
            (HALF_ROUND, STATED),
            (HELD_MANA if link.lasting == _ACTIVATED else RULE_USES, STATED),
            *([(SOMETHING_TO_GIVE, STATED)] if link.gives_up else []),
            *([(share_row, qp.QUICK)] if of is not None else []),
            (STOCKS, here),
        ),
        marks=tuple(marks),
    )
    return (
        bp.on_its_body(qp.marked(got, row), card)
        if link.protects == _SELF
        else (qp.marked(got, row))
    )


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
        elif frame in read["by_sub_row"]:
            row = f"{_ONE}|{sub}|{_ALL}"
        else:
            continue
        value, was_pooled = _figure(row, frame, event)
        total += share * value
        pooled = pooled or (was_pooled and bool(value))
    return total, pooled


def _worth(card: dict, board: Board, cell: str) -> tuple[float, float]:
    """(``V-bar``: the kept creature's worth averaged over the card's cast turns on
    ``board``, the board's casts of a seen copy over limited's; the card's own casts
    (``own_casts``) over those of a seen copy of the ``cell``'s cards, which its events
    hold)."""
    mv, stays = printed_value(card), stays_as(card)
    turns = cast_turns(mv, board, stays)
    here = sum(q for _t, q in turns)
    there = (
        save_inputs()["cells"][cell]["cast_per_seen"]
        if own_casts.are_read(board)
        else cast_by(mv, LIMITED, stays)
    )
    return _worth_on(turns, board), (here / there if there else 0.0)


def _worth_on(turns: Turns, board: Board) -> float:
    """A kept creature's worth averaged over ``turns``, each by its share."""
    here = sum(q for _t, q in turns)
    return sum(q * kept_worth(board, t) for t, q in turns) / here if here else 0.0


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
    where the run's row leaves it out (:func:`save_row`); a save an ability brings
    by its uses (:func:`_by_use`)."""
    if from_its_sweep(link, card):
        return _out_of_its_sweep(link, card, board)
    if how := _its_turns(link, card):
        if how == _FOUGHT:
            return _out_of_its_fight(link, card, board)
        return _by_its_turns(link, card, board, how)
    cycled = _cycled_cell(link, card)
    if link.lasting in (_ACTIVATED, _TRIGGERED) and not cycled:
        word = use_word(link, card)
        if word:
            return Save("", link.unit, link.ability, word=word)
        return _by_use(link, card, board)
    cell, word, row = _cell_read(link, card)
    if not cell:
        return Save("", link.unit, link.ability, word=word)
    sub = cell.split("|")[1]
    marks = _marks(link, card, sub, board)
    kept, pooled = per_seen(cell, _KEPT)
    kills = life = damage = 0.0
    # what is phased out leaves the fight and kills nothing in it (CR 702.26b)
    gone = link.verb in save_inputs()["population"]["phase_verbs"]
    if not gone:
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
    if cycled:
        # as often as the card is cycled, over the casts the cell's copies had
        turns = _cycled_turns(link, card, board)
        casts = save_inputs()["cells"][cell]["cast_per_seen"]
        worth, ratio = _worth_on(turns, board), sum(q for _t, q in turns) / casts
    else:
        worth, ratio = _worth(card, board, cell)
    measured = _measured(board)
    # 1 on limited for a card cast once, one way: a second cast and each way to cast
    # have casts of their own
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
    there = _one_to_save(link, card, board)
    kept, kills, life, damage = (e * there for e in (kept, kills, life, damage))
    got = Save(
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
    return got if row is None else qp.marked(got, row)


def _one_use(once: Mapping[str, Save], links: Mapping[str, ProtectionLink]) -> dict:
    """The sized saves with one of each pair that is ONE use kept, the larger: "enters
    or is turned face up" (row B6.10), two activations of one verb on one creature, two
    options of one choice (decision 122: never added)."""
    out: dict[tuple[str, ...], Save] = {}
    for ability, part in once.items():
        lk = links[ability]
        way = "came" if lk.delivery in _CAME else lk.lasting
        key = (lk.verb, lk.protects, way)
        if way not in ("came", _ACTIVATED):
            key = (lk.option.choice if lk.option is not None else ability,)
        if key not in out or part.points > out[key].points:
            out[key] = part
    return out


def saves(card: dict, board: Board) -> Saves:
    """``card``'s one-shot saves on ``board``: every one-shot protection link's
    :class:`Save`; the sized ones counted once an ability (its links read the same
    cast) and added over abilities."""
    parts = tuple(
        link_save(lk, card, board)
        for lk in pr.card_protection_links(card)
        if pr.link_word(lk) == pr.ONE_SHOT
    )
    links = {lk.ability: lk for lk in reversed(pr.card_protection_links(card))}
    once = _one_use({p.ability: p for p in reversed(parts) if p.cell}, links)
    return Saves(
        points=sum(p.points for p in once.values()),
        kept=sum(p.kept for p in once.values()),
        kills=sum(p.kills for p in once.values()),
        life=sum(p.life for p in once.values()),
        damage=sum(p.damage for p in once.values()),
        parts=parts,
        words=tuple(dict.fromkeys(p.word for p in parts if p.word)),
        status=(
            qp.QUICK if any(p.status == qp.QUICK for p in once.values()) else STATED
        )
        if once
        else "",
        inputs=tuple(dict.fromkeys(r for p in once.values() for r in p.inputs)),
        marks=tuple(dict.fromkeys(m for p in once.values() for m in p.marks)),
    )


__all__ = [
    "COUNTED_A_MOST",
    "KEPT_UNIT",
    "KILLS_UNIT",
    "LIFE_UNIT",
    "UNIT",
    "WORDS",
    "Save",
    "Saves",
    "holds_beside",
    "link_save",
    "per_seen",
    "save_inputs",
    "save_row",
    "save_word",
    "saves",
    "saves_turn",
]
