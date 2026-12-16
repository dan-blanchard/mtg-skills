"""The counterspell number: the opposing spells a card is expected to stop over a
game, per seen copy, kept as EVENTS (ADR-0070's amendment "the counterspell
number: its inputs and the limited read"; the design
``drafts/design-counter-and-arrivals-numbers.md`` PART A, slice C1).

CR 701.6a: "To counter a spell or ability means to cancel it, removing it from
the stack. It doesn't resolve and none of its effects occur." A countered spell
never becomes a permanent, so a stop is no removal event: this number counts
stops only, never a creature removed, a body, a mode or a rider of another
family.

THREE PARTS, never added (:class:`CounterStopped`; the coordinator's decision of
2026-12-16): MEASURED (opposing permanent spells that never arrived after a
counter was cast, net of a matched control: THE NUMBER), INFERRED (the
opponent's only spell that turn an instant or sorcery: no control, never seen
stopped) and STATED (stops the data cannot see; nothing is sized there in this
slice: each such link carries its word).

THE GROUP (:func:`counter_group`) is a CARD's, by the run's roll-up
(``meta.group_rule``). THE CURVE a card reads (:func:`curve_of`), casts per seen
copy by own turn, on limited: its own where it is a measured card with at least
``meta.own_floor`` seen copies (``own curve, group's share``: its casts; the
stop shares are always the group's); else its (group, mana value)
cell where ``meta.cell_support`` holds; else its group's pooled curve
(``carried``). The mana value is the face that holds the counter's. Then, per
counted link: MEASURED = the curve's opponent-turn casts times the group's
measured stop share per cast; INFERRED = the opponent-turn casts times the
inferred share plus the own-turn casts times the own-turn inferred share. NO
delivered share on top (the shares are per cast and hold the casts that
failed); none for a cast elsewhere; the one condition value (``Board.conditional``)
for a condition of the link's own or another player's decision that is no
"unless" of the countered spell's controller (the measured term is an outcome:
a payment made is already a non-stop, CR 118.12a), on a carried curve only (a
card's own curve holds how often its condition held). One cast stops at most
one spell: a card reads its best counted link.

COUNTED (in C1): a counter of another player's spell cast from the hand
(HARD, SOFT, MODAL, and NARROWED where it is a creature counter,
:func:`counters_creature_spells`: the population the group's stop share was
measured on), and in the PERMANENT group a counter that goes off
once, as a flash permanent is cast or enters (``CounteringLink.flash`` and the
link's delivery). Every other link reads 0 with its word (:data:`WORDS`), and on
a board the inputs file does not mark measured (Brawl, Commander) every link
does (:data:`LIFTED`: slice C2).

Read by nothing. This module holds no number but 0 and 1: every value comes
from ``data/counterspell_inputs.json`` (:func:`impact.counter_input`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links.countering import (
    CounterArm,
    CounteringLink,
    card_countering_links,
)
from mtg_utils._analysis.links.impact import counter_input, printed_value
from mtg_utils._analysis.links.labels import counters_a_spell, counters_hard
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from mtg_utils._analysis.links.impact import Board

# ── the words a link counted 0 carries ─────────────────────────────────────────
#: Ward and the becomes-target triggers: protection, counted by the body family.
PROTECTION = "protection: the body family's (M-D)"
#: A counter of the card's own spell, or of its controller's own only.
NO_VALUE = "no value: a restriction on the card itself"
#: A link whose tree names nothing on the stack.
UNREAD = "unread: names nothing on the stack"
#: A PERMANENT link used after its permanent's cast: an activation, a repeating
#: trigger, a turned-up morph, an emblem (stated in slice C3).
LATER = "unsized: a counter used after its permanent's cast (C3)"
#: A counter of abilities only (CR 113.9), stated in slice C3.
ABILITIES = "unsized: an ability counter (C3)"
#: A counter that returns the spell (Remand), stated in slice C3.
RETURNING = "unsized: a counter that returns the spell (C3)"
#: Every link on a board the inputs file does not mark measured.
LIFTED = "unsized: lifted boards wait on slice C2"
#: A NARROWED counter whose arms are not a creature counter's: the group's
#: measured stop share is its creature counters' (the review of C1, D), so it
#: waits on slice C4 (narrowed arms), own curve or not.
NARROWED_ARMS = "unsized: narrowed arms (C4)"
#: The words in the order a link is tried.
WORDS = (
    PROTECTION,
    NO_VALUE,
    UNREAD,
    ABILITIES,
    RETURNING,
    LATER,
    NARROWED_ARMS,
    LIFTED,
)

#: A mark on a card that holds its counter on one face of an adventure, omen or
#: split card and reads no curve of its own (the design's word, A2.1b).
TWO_FACED = "two-faced: M1 counts the other face (runner's fix)"
#: The layouts whose counter face is cast apart from the card's other face.
_TWO_FACED_LAYOUTS = frozenset({"adventure", "split"})

#: The curve statuses.
#: A card's own measured curve: its casts are its own, the stop share per cast
#: always its group's (the review of C1, F).
MEASURED_OWN = "own curve, group's share"
CARRIED = "carried"
UNSIZED = "unsized"
#: An input's status once independently re-derived (no mark on the part).
_REDERIVED = "re-derived"

#: The groups (``meta.group_rule``'s names).
OTHER = "OTHER"
PERMANENT = "PERMANENT"
MODAL = "MODAL"
HARD = "HARD"
RETURNING_GROUP = "RETURNING"
SOFT = "SOFT"
NARROWED = "NARROWED"
#: The "unless" costs that make a counter SOFT.
_SOFT_COSTS = frozenset({"Mana", "ManaDynamic"})
#: Where a countered spell goes and comes back from (``labels._COMES_BACK``).
_COMES_BACK = frozenset({"hand", "library_top", "library_bottom", "suspended"})
#: The keyword deliveries of ward's own counter (CR 702.21a).
_KEYWORD = frozenset({"keyword", "granted:keyword"})
#: The deliveries of a counter that goes off as its permanent is cast or
#: enters (A2.5): its own cast, its entering, its exploit as it enters.
_AS_IT_ARRIVES = frozenset(
    {"triggered:cast_spell", "triggered:enters", "triggered:exploited"}
)
#: The run's spell delivery.
_SPELL = "spell"
#: The by-card delivery kind of the PERMANENT group's measured population.
_FLASH_TRIGGER = "flash_trigger"


@dataclass(frozen=True)
class Part:
    """One part of the number: its value (stops per seen copy), the status of
    what it read (``own curve, group's share``, ``carried``, ``unsized``) and its
    words."""

    value: float = 0
    status: str = UNSIZED
    why: tuple[str, ...] = ()


@dataclass(frozen=True)
class CounterStopped:
    """A card's stops over a game, per seen copy: the three parts apart, whose
    spells (``theirs``: opposing spells), the card's group, the curve it read
    (``own``, ``cell``, ``pooled``, ``""``), the curve's casts per seen copy
    on the opponent's turn and on your own (INFO, never the number's input
    alone), the links counted 0 with their words, and marks."""

    measured: Part = Part()
    inferred: Part = Part()
    stated: Part = Part()
    whose: str = "theirs"
    group: str = OTHER
    curve: str = ""
    casts_opp: float = 0
    casts_own: float = 0
    left: tuple[tuple[str, str], ...] = ()
    marks: tuple[str, ...] = ()

    @property
    def worth(self) -> float:
        """The scalar a choice is made by: the measured part (never the inferred)."""
        return self.measured.value


# ── the group ──────────────────────────────────────────────────────────────────


def group_of_links(links: Sequence[CounteringLink]) -> str:
    """The card-level group of a card's countering links, the run's roll-up
    (``meta.group_rule``, the export script's order)."""
    spells = [link for link in links if counters_a_spell(link)]
    use = spells or list(links)
    if not spells:
        return OTHER
    if any(link.delivery != _SPELL for link in use):
        return PERMANENT
    if any(link.mode is not None for link in spells):
        return MODAL
    if any(counters_hard(link) for link in links):
        return HARD
    if any(link.destination in _COMES_BACK for link in use):
        return RETURNING_GROUP
    unless = [link for link in spells if link.unless_cost]
    if unless and unless[0].unless_cost in _SOFT_COSTS:
        return SOFT
    return NARROWED


def counter_group(card: dict) -> str:
    """The measured group ``card`` belongs to (or ``OTHER``)."""
    return group_of_links(card_countering_links(card))


# ── the curve ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Curve:
    """Casts per seen copy by own turn, which curve it is, its status, marks."""

    opp: Mapping[str, float]
    own: Mapping[str, float]
    kind: str
    status: str
    marks: tuple[str, ...] = ()


def _measured_board(board: Board) -> bool:
    return counter_input()["meta"]["boards"].get(board.name) == "measured"


def face_value(card: dict, link: CounteringLink) -> int:
    """The mana value of the face that holds the counter (the run reads a
    two-faced card at its counter face's, report section 1g)."""
    for tree in trees_for(dict(card)):
        if tree.name == link.card:
            return int(tree.cmc)
    return int(printed_value(card))


def cell_supported(cell: Mapping[str, Any]) -> bool:
    """``meta.cell_support``: enough cards, effective cards and seen copies."""
    need = counter_input()["meta"]["cell_support"]
    return (
        cell["cards"] >= need["cards"]
        and cell["effective_cards"] >= need["effective_cards"]
        and cell["seen_copies"] >= need["seen_copies"]
    )


def own_card(card: dict) -> tuple[str, Mapping[str, Any]] | None:
    """The card's own measured curve (its group's ``by_card`` entry), where it
    has at least ``meta.own_floor`` seen copies."""
    name = str(card.get("name") or "")
    floor = counter_input()["meta"]["own_floor"]["seen_copies"]
    for group, entry in counter_input()["groups"].items():
        found = entry["by_card"].get(name)
        if found is not None and found["seen_copies"] >= floor:
            return group, found
    return None


def curve_of(card: dict, group: str, value: int) -> Curve:
    """The curve rule (a) picks: the card's own, a supported (group, mana
    value) cell, else the group's pooled curve."""
    entry = counter_input()["groups"][group]
    own = own_card(card)
    if own is not None:
        measured_as, found = own
        marks = () if measured_as == group else (f"measured as {measured_as}",)
        return Curve(found["opp_casts"], found["own_casts"], _OWN, MEASURED_OWN, marks)
    marks: tuple[str, ...] = ()
    if card.get("layout") in _TWO_FACED_LAYOUTS:
        marks = (TWO_FACED,)
    cell = entry["by_mv"].get(str(value))
    if group != PERMANENT and cell is not None and cell_supported(cell):
        return Curve(cell["opp_casts"], cell["own_casts"], "cell", CARRIED, marks)
    pooled = entry["pooled"]
    return Curve(pooled["opp_casts"], pooled["own_casts"], "pooled", CARRIED, marks)


# ── one link ───────────────────────────────────────────────────────────────────


def link_word(link: CounteringLink, group: str, board: Board) -> str:
    """The word a link counted 0 carries, ``""`` for a link this slice sizes."""
    if link.targeting or link.delivery in _KEYWORD:
        return PROTECTION
    if link.whose in ("self", "yours"):
        return NO_VALUE
    if not link.what or link.named_by == "unread":
        return UNREAD
    if not counters_a_spell(link):
        return ABILITIES
    if link.destination in _COMES_BACK or group == RETURNING_GROUP:
        return RETURNING
    if group == PERMANENT and not (
        link.flash and link.delivery in _AS_IT_ARRIVES and not link.repeatable
    ):
        return LATER
    if group != PERMANENT and link.delivery != _SPELL:
        return LATER
    if group == NARROWED and not counters_creature_spells(link):
        return NARROWED_ARMS
    if not _measured_board(board):
        return LIFTED
    return ""


def counters_creature_spells(link: CounteringLink) -> bool:
    """Whether a counter link is a creature counter, the population the NARROWED
    group's stop share was measured on (about 89% of its seen copies: the review
    of C1, D): one of its spell arms (``CounteringLink.arms``; the whole target
    where the tree names no ``Or``) names Creature among its card types
    (Essence Scatter; Strix Serenade's "artifact, creature, or planeswalker";
    Stern Scolding's creature with its power or toughness bound), or names no
    card type and asks only a mana value floor (``Cmc:GE:N``: Disdainful
    Stroke's "mana value 4 or greater", mostly creatures in limited). Not an
    arm asking no type and nothing else (Highly Illogical's kicked "counter
    target spell": a hard counter's population), a mana value ceiling or an
    exact value (Spell Snare's ``Cmc:EQ:2``, Minor Misstep's ``Cmc:LE:1``), a
    "non-" type (Negate's ``Non:Creature``, Faerie Trickery's
    ``Non:Faerie``), a target it asks of the spell (Keep Safe's
    ``Targets``), or other card types (Dispel's Instant, Annul's)."""
    arms = link.arms or (CounterArm(link.what, link.types, link.narrowed),)
    return any(
        _SPELL in arm.what
        and (
            _CREATURE in arm.types
            or (
                not arm.types
                and bool(arm.narrowed)
                and all(t.startswith(_MANA_VALUE_FLOOR) for t in arm.narrowed)
            )
        )
        for arm in arms
    )


#: The card type a creature counter's arm names, and a mana value floor's
#: narrowing token (``deaths._narrowing``'s ``Cmc:GE:N``).
_CREATURE = "Creature"
_MANA_VALUE_FLOOR = "Cmc:GE:"


def _chance(
    link: CounteringLink, curve: Curve, board: Board
) -> tuple[float, tuple[str, ...]]:
    """None for a cast elsewhere. An "unless" of the countered spell's
    controller is no condition (CR 118.12a): the MEASURED term is an outcome,
    an opposing permanent spell that never arrived, so a payment made is
    already a non-stop and a condition value on top would count it twice. A
    condition of the link's own, or another player's decision, takes the one
    condition value on a carried curve (a cell's or the pool's casts are other
    cards'), and none on the card's own curve, whose casts already hold how often
    its condition held (the review of C1, G). No delivered share (A2.1)."""
    if link.cast_elsewhere:
        return 0, ("cast elsewhere",)
    decided = link.opponent_decides and not link.unless_cost
    if (link.conditional or decided) and curve.kind != _OWN:
        return board.conditional, ("the one condition value",)
    return 1, ()


#: The curve kind of a card's own measured curve.
_OWN = "own"


def link_parts(
    link: CounteringLink, curve: Curve, group: str, board: Board
) -> tuple[Part, Part]:
    """(MEASURED, INFERRED) of one counted link over ``curve``."""
    share = counter_input()["groups"][group]["stop_share_per_cast"]
    chance, marks = _chance(link, curve, board)
    opp = sum(curve.opp.values())
    own = sum(curve.own.values())
    status = CARRIED if marks else curve.status
    measured = Part(
        opp * share["opp_turn"]["measured"] * chance,
        status,
        (*curve.marks, *marks),
    )
    own_turn = share["own_turn"]
    inferred_marks = [*curve.marks, *marks]
    if own_turn.get("status", _REDERIVED) != _REDERIVED:
        inferred_marks.append(f"own-turn share: {own_turn['status']}")
    inferred = Part(
        (opp * share["opp_turn"]["inferred"] + own * own_turn["inferred"]) * chance,
        status,
        tuple(inferred_marks),
    )
    return measured, inferred


# ── the card ───────────────────────────────────────────────────────────────────


def spells_stopped(card: dict, board: Board) -> CounterStopped:
    """The opposing spells ``card`` is expected to stop over a game on
    ``board``, per seen copy (:class:`CounterStopped`): the best of its
    counted links (one cast stops at most one spell), each link counted 0 in
    ``left`` with its word."""
    links = card_countering_links(card)
    if not links:
        return CounterStopped()
    group = group_of_links(links)
    left: list[tuple[str, str]] = []
    best: tuple[Part, Part, Curve] | None = None
    for link in links:
        word = link_word(link, group, board)
        if word:
            left.append((word, link.verb))
            continue
        curve = curve_of(card, group, face_value(card, link))
        measured, inferred = link_parts(link, curve, group, board)
        if best is None or measured.value > best[0].value:
            best = (measured, inferred, curve)
    stated_words = tuple(dict.fromkeys(word for word, _verb in left))
    stated = Part(why=stated_words)
    if best is None:
        return CounterStopped(stated=stated, group=group, left=tuple(left))
    measured, inferred, curve = best
    return CounterStopped(
        measured=measured,
        inferred=inferred,
        stated=stated,
        group=group,
        curve=curve.kind,
        casts_opp=sum(curve.opp.values()),
        casts_own=sum(curve.own.values()),
        left=tuple(left),
        marks=curve.marks,
    )


def link_measured(card: dict, link: CounteringLink, board: Board) -> Part:
    """One link's MEASURED part on ``board`` (value 0, status ``unsized`` and
    its word where it carries one): the coverage row's value and input."""
    group = counter_group(card)
    word = link_word(link, group, board)
    if word:
        return Part(why=(word,))
    curve = curve_of(card, group, face_value(card, link))
    return link_parts(link, curve, group, board)[0]


def link_word_alone(link: CounteringLink, board: Board) -> str:
    """:func:`link_word` with the group the link alone names (a delivery by no
    spell is PERMANENT's, a spell that comes back RETURNING's): the coverage
    row's ``why``, which sees the link and not its card."""
    return link_word(link, group_of_links((link,)), board)


__all__ = [
    "ABILITIES",
    "LATER",
    "LIFTED",
    "NARROWED_ARMS",
    "NO_VALUE",
    "PROTECTION",
    "RETURNING",
    "TWO_FACED",
    "UNREAD",
    "CounterStopped",
    "Curve",
    "Part",
    "cell_supported",
    "counter_group",
    "counters_creature_spells",
    "curve_of",
    "face_value",
    "group_of_links",
    "link_measured",
    "link_parts",
    "link_word",
    "link_word_alone",
    "own_card",
    "spells_stopped",
]
