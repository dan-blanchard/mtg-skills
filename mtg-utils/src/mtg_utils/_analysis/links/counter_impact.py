"""The counterspell number: the opposing spells a card is expected to stop over a
game, per seen copy, kept as EVENTS (ADR-0070's amendment "the counterspell
number: its inputs and the limited read"; the design
``drafts/design-counter-and-arrivals-numbers.md`` PART A, slice C1; its
lift on Brawl and Commander, the amendment "the counterspell number lifted",
slice C2).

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
link's delivery). Every other link reads 0 with its word (:data:`WORDS`).

THE LIFT (slice C2; the owner's decision 4 of 2026-12-16): on a board the inputs
file does not mark measured (Brawl, Commander) a counted link of the HARD,
NARROWED, SOFT or MODAL group reads limited's curve LIFTED: its opponent-turn
casts times the model's ratio :func:`lift` (the design's A2.1 recursion,
:func:`model_casts`: copies become castable, are held, and each round are cast
with a chance over the board's opponents' turns), its own-turn casts times the
reach ratio, both under the cap ``1 - never_castable``; the same group stop
shares. Every part read so is STATED (:data:`LIFTED_STATUS`: the opposing mix
and the opponents a round are stated), marked with the group's known answer
(:func:`model_known_answer`). Beside each lifted part its LOWER END (INFO,
``Part.lower_end``; the owner's decision 26): the same part read with one
opponent a round on the board's own timing, never added, never counted. Not
lifted (the design's A2.1d), each 0 with its word: PERMANENT
(:data:`NOT_LIFTED_PERMANENT`) and a card whose first castable turn is not its
mana value (:data:`NOT_LIFTED_COST`, :func:`cast_turn.cost_feature`). A
counter whose mode asks a cost of its own (spree, CR 702.172a; tiered,
702.183a) is lifted at that mode's WHOLE cost, read by structure
(:func:`counter_cost`, G198): its group's inflow there (:func:`lift_curve`),
else :data:`NOT_LIFTED_COST`.

THE QUICK PASS (batch Q5; the coordinator's G258 under decisions 74, 75 and 88;
the table ``data/quick_pass.json``, rows read by id, never reread): a NARROWED
counter whose arms are not a creature counter's (:data:`NARROWED_ARMS`) and a
counter that returns the spell to the library's top (:data:`RETURNING`: the spell
IS countered, CR 701.6a; the top of the library is a word beside,
:data:`RETURNS_BESIDE`; a return to the hand or exile with a return is a delay,
not a stop: :data:`RETURNS_LATER`, unsized, G310.2) read THE PLAIN
COUNTER's stops (:func:`plain_parts`: the HARD group's (group, mana value) cell
or pooled curve, never the card's own, whose casts already waited for its kind;
the HARD group's stop shares; lifted on Brawl and Commander as HARD is), the
narrowed one's each term times the share of the opponents' casts its arms admit
(:func:`arm_shares`: the MEASURED term's population is permanent spells, the
INFERRED term's instants and sorceries; THEIRS' own-turn casts by kind in
``data/own_cast_rates.json``, a game's casts pooled), status QUICK PASS. An arm
of a kind the file has no row for (a supertype, a spell that targets, a "non-"
creature type) keeps the word.

Read by nothing. This module holds no number but 0 and 1: every value comes
from ``data/counterspell_inputs.json`` (:func:`impact.counter_input`),
``data/own_cast_rates.json`` and ``data/quick_pass.json``.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import own_casts, own_counts
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.cast_turn import cost_feature, mode_cost
from mtg_utils._analysis.links.countering import (
    CounterArm,
    CounteringLink,
    card_countering_links,
    card_stack_links,
)
from mtg_utils._analysis.links.impact import (
    LIMITED,
    cast_by,
    counter_input,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._analysis.links.labels import counters_a_spell, counters_hard
from mtg_utils._card_ir.paid_costs import MODES, picks_of, split_id
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from mtg_utils._analysis.links.impact import Board

# ── the words a link counted 0 carries ─────────────────────────────────────────
#: Ward and the becomes-target triggers: protection, the protection family's links
#: (``links.protection``; the owner's decision 5), never opposing spells stopped.
PROTECTION = "protection: the protection family's"
#: A counter of the card's own spell, or of its controller's own only.
NO_VALUE = "no value: a restriction on the card itself"
#: A link whose tree names nothing on the stack.
UNREAD = "unread: names nothing on the stack"
#: A PERMANENT link used after its permanent's cast: an activation, a repeating
#: trigger, a turned-up morph, an emblem (stated in slice C3).
LATER = "unsized: a counter used after its permanent's cast (C3)"
#: A counter of abilities only (CR 113.9), stated in slice C3.
ABILITIES = "unsized: an ability counter (C3)"
#: A counter that returns the spell to the top of its owner's library (Memory
#: Lapse): the quick pass reads it as the plain counter (the opponent's next draw
#: is the price: a card lost, as with a plain counter, the spell itself coming
#: back); read nothing where its row is out (C3's word).
RETURNING = "unsized: a counter that returns the spell to the library's top (C3)"
#: A counter that returns the spell to its owner's hand (Remand) or exiles it with
#: a return (Delay, suspended): the opponent casts it again, a delay and not a stop;
#: no quick reading (G310.2), the number's word.
RETURNS_LATER = (
    "unsized: the spell returns to be cast again: a delay, not a stop (G310)"
)
#: On a board the inputs file does not mark measured (Brawl, Commander): a
#: PERMANENT counter, whose model misses limited's own level (the design's
#: A2.1d), is not lifted.
NOT_LIFTED_PERMANENT = "unsized: not lifted: a counter on a permanent (A2.1d)"
#: There, a card whose first castable turn is not its mana value
#: (:func:`cast_turn.cost_feature`: convoke, delve, a pitch, foretell ...), or a
#: counter mode's whole cost where its group has no supported inflow
#: (:func:`mode_inflow`): the model's inflow is its mana value's.
NOT_LIFTED_COST = "unsized: not lifted: its first castable turn is not its mana value"
#: The mark a lifted counter whose mode asks a cost of its own carries (spree, CR
#: 702.172a; tiered, 702.183a: G198): the lift reads its group's inflow at the
#: counter's whole cost, which follows.
MODE_COST = "lifted at its counter mode's whole cost, its group's inflow there"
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
    RETURNS_LATER,
    LATER,
    NARROWED_ARMS,
    NOT_LIFTED_PERMANENT,
    NOT_LIFTED_COST,
)

#: The status of a quick-pass reading (``quick_pass.QUICK``; ``families.RANK``).
QUICK = qp.QUICK
#: Beside a returning counter's quick reading: the countered spell goes to the top
#: of its owner's library, which the number does not read (a stop is the unit's
#: event; the next draw it costs the opponent is not).
RETURNS_BESIDE = "beside: the countered spell returns to the library's top"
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
#: A part lifted to a board the inputs file does not mark measured: STATED (the
#: owner's decision 4; the design's A2.1: the worst input, the opposing mix).
LIFTED_STATUS = "stated"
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
#: The only place a returning counter's spell is read as a stop (G310.2).
_LIBRARY_TOP = "library_top"
#: Where a countered spell goes and comes back from (``labels._COMES_BACK``).
_COMES_BACK = frozenset({"hand", "library_top", "library_bottom", "suspended"})
#: Where the spell comes back to be cast again (a delay, not a stop; G310.2).
_RETURNS_LATER = _COMES_BACK - {_LIBRARY_TOP}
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
    words; on a lifted part, beside it, its ``lower_end``: INFO, the same part
    read with ONE opponent a round on the board's own timing (the owner's
    decision 26: the round's opponents fully correlated), never a part of the
    number, never added to it, never counted by coverage; ``None`` where the
    part is not lifted."""

    value: float = 0
    status: str = UNSIZED
    why: tuple[str, ...] = ()
    lower_end: float | None = None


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
    return _group_of(card, card_countering_links(card))


def _group_beside(card: dict, link: CounteringLink) -> str:
    """:func:`counter_group` for one link: its own, where the card counters nothing and
    the link sends a spell elsewhere ("exile target spell")."""
    return _group_of(card, card_countering_links(card) or (link,))


def _group_of(card: dict, links: Sequence[CounteringLink]) -> str:
    """:func:`group_of_links`, and MODAL for a modal card read on a set of its modes:
    the modes taken together lose their option marks, but the card is the same modal
    counter whatever set is taken (no other group's figures are borrowed)."""
    group = group_of_links(links)
    taken = picks_of(split_id(str(card.get("oracle_id") or ""))[1])[0] == MODES
    return MODAL if taken and group not in (OTHER, PERMANENT) else group


# ── the curve ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Curve:
    """Casts per seen copy by own turn, which curve it is, its status, marks;
    beside it the same seen copies' inflow (the share first castable on each
    own turn) and the share never castable, which only the lift reads."""

    opp: Mapping[str, float]
    own: Mapping[str, float]
    kind: str
    status: str
    marks: tuple[str, ...] = ()
    inflow: Mapping[str, float] = MappingProxyType({})
    never: float = 0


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


def pooled_cells(group: str, cells: Sequence[str]) -> Curve:
    """The (group, mana value) ``cells``' curves and inflow pooled, each cell
    weighted by its seen copies (``kind`` ``"cells"``, status ``carried``)."""
    entry = counter_input()["groups"][group]
    weights = {mv: entry["by_mv"][mv]["seen_copies"] for mv in cells}
    total = sum(weights.values())

    def pool(field: str, source: str) -> dict[str, float]:
        got: dict[str, float] = {}
        for mv, weight in weights.items():
            row = entry[source][mv]
            for turn, value in row[field].items():
                got[turn] = got.get(turn, 0) + value * weight / total
        return got

    never = sum(
        entry["inflow_by_mv"][mv]["never_castable"] * weight / total
        for mv, weight in weights.items()
    )
    return Curve(
        pool("opp_casts", "by_mv"),
        pool("own_casts", "by_mv"),
        "cells",
        CARRIED,
        inflow=pool("a", "inflow_by_mv"),
        never=never,
    )


def curve_of(card: dict, group: str, value: int, *, own_curve: bool = True) -> Curve:
    """The curve rule (a) picks: the card's own, a supported (group, mana
    value) cell, else the group's pooled curve; each with its own seen copies'
    inflow (the pooled curve's: every cell's, by seen copies). ``own_curve``
    off: never the card's own (the quick pass's plain counter)."""
    entry = counter_input()["groups"][group]
    own = own_card(card) if own_curve else None
    if own is not None:
        measured_as, found = own
        marks = () if measured_as == group else (f"measured as {measured_as}",)
        return Curve(
            found["opp_casts"],
            found["own_casts"],
            _OWN,
            MEASURED_OWN,
            marks,
            found["inflow"]["a"],
            found["inflow"]["never_castable"],
        )
    marks: tuple[str, ...] = ()
    if card.get("layout") in _TWO_FACED_LAYOUTS:
        marks = (TWO_FACED,)
    cell = entry["by_mv"].get(str(value))
    if group != PERMANENT and cell is not None and cell_supported(cell):
        inflow = entry["inflow_by_mv"][str(value)]
        return Curve(
            cell["opp_casts"],
            cell["own_casts"],
            "cell",
            CARRIED,
            marks,
            inflow["a"],
            inflow["never_castable"],
        )
    pooled = entry["pooled"]
    cells = pooled_cells(group, tuple(entry["by_mv"]))
    return Curve(
        pooled["opp_casts"],
        pooled["own_casts"],
        "pooled",
        CARRIED,
        marks,
        cells.inflow,
        cells.never,
    )


# ── the lift (slice C2) ───────────────────────────────────────────────────────


def counter_cost(card: dict, link: CounteringLink) -> int:
    """The mana the counter itself asks: its face's mana value, and for a mode
    that asks a cost of its own (spree, CR 702.172a; tiered, 702.183a:
    :func:`cast_turn.mode_cost`) that cost on top (G198: Three Steps Ahead's
    counter mode, {U} plus {1}{U})."""
    value = face_value(card, link)
    extra = None if link.mode is None else mode_cost(card, link.card, link.mode)
    return value + extra if extra else value


def mode_inflow(
    card: dict, link: CounteringLink, group: str
) -> tuple[int, Mapping[str, Any] | None] | None:
    """For a counter whose mode asks a cost of its own (:func:`counter_cost` above
    its face's mana value): its whole cost and the group's inflow at it
    (``inflow_by_mv``, the share first castable each own turn at that mana value,
    used inside the lift only), ``None`` for the inflow where the group has no
    supported cell there; ``None`` for any other counter."""
    whole = counter_cost(card, link)
    if whole == face_value(card, link):
        return None
    entry = counter_input()["groups"][group]
    cell = entry["by_mv"].get(str(whole))
    supported = cell is not None and cell_supported(cell)
    return whole, entry["inflow_by_mv"].get(str(whole)) if supported else None


def lift_curve(
    card: dict, link: CounteringLink, group: str, curve: Curve, board: Board
) -> Curve:
    """The curve a link reads on ``board``: ``curve``; lifted, for a counter whose
    mode asks a cost of its own, with the group's inflow and never castable share
    at its whole cost in place of its own (:func:`mode_inflow`, marked
    :data:`MODE_COST`): the copies become castable as a counter only then. Its
    casts are its own still (limited's, every mode's)."""
    got = None if _measured_board(board) else mode_inflow(card, link, group)
    if got is None:
        return curve
    whole, inflow = got
    if inflow is None:
        return curve
    return replace(
        curve,
        inflow=inflow["a"],
        never=inflow["never_castable"],
        marks=(*curve.marks, f"{MODE_COST}: {whole}"),
    )


def _own_casts(link: CounteringLink, board: Board) -> float | None:
    """How often a seen copy brings ``link``'s counter by the card's own casts
    (``own_casts``); ``None`` where they are not read, or it is no cast's."""
    return own_casts.in_all(board) if link.delivery in _BY_ITS_CAST else None


#: Said on the figure of a spell that counters abilities and names no target.
ABILITY_SELDOM = (
    "a spell with no target, cast for what else it does: "
    "an ability is seldom there, HIGH"
)


def ability_words(link: CounteringLink) -> tuple[str, ...]:
    """The words of :func:`abilities_countered`'s figure for ``link``."""
    untargeted = link.delivery == _SPELL and not link.targeted
    return (ABILITY_SELDOM,) if untargeted else ()


def abilities_countered(card: dict, link: CounteringLink, board: Board) -> float:
    """The opposing abilities a card that counters no spell (:data:`ABILITIES`) counters
    over a game on ``board``, per seen copy: one a cast. A spell with a target waits for
    its ability (CR 601.2c); one that names none may be cast where no ability is, so one
    a cast is HIGH for it (:func:`ability_words`). A permanent that counters one as it
    enters may come without (CR 603.3d): at the one condition value, stated, LOW for a
    player who holds it back. What the ability's permanent loses beside is unread (LOW).
    0 for any other delivery."""
    word = link_word(link, _group_of(card, (link,)), board)
    if word != ABILITIES or link.delivery not in _BY_ITS_CAST:
        return 0.0
    casts = _own_casts(link, board)
    if casts is None:
        casts = cast_by(printed_value(card), board, stays_as(card))
    return casts if link.delivery == _SPELL else casts * board.conditional


def _is_counted(link: CounteringLink) -> bool:
    """Whether the line's own count takes the place of our reading of its uses."""
    return link.own_use is not None and link.own_use.holds


def _a_spell_there(link: CounteringLink, group: str) -> float:
    """The share of ``group``'s casts the counter had a spell to take in: a permanent
    that counters as it comes may come with none (CR 603.3d), and its group's stops
    hold those casts; every cast of a counterspell has one (CR 601.2c)."""
    if group != PERMANENT or link.option is not None:
        return 1.0
    groups = counter_input()["groups"]
    stops = {
        name: math.fsum(groups[name]["stop_share_per_cast"]["opp_turn"].values())
        for name in (HARD, PERMANENT)
    }
    return stops[PERMANENT] / stops[HARD]


def at_its_count(
    card: dict, links: Iterable[CounteringLink], board: Board
) -> list[CounteringLink]:
    """``links`` of ``card``, each with its line's own count on it where ``board`` reads
    one (``own_counts.on``): no counter is logged without the spell it is aimed at (CR
    601.2c, 602.2b, 603.3d)."""
    return [own_counts.on(card, link, board) for link in links]


def curve_here(
    card: dict,
    link: CounteringLink,
    group: str,
    board: Board,
    value: int,
    *,
    own: bool = True,
) -> Curve:
    """The curve a counted link reads on ``board``: the rule's (:func:`curve_of`),
    lifted (:func:`lift_curve`); where it is other cards' and the card's own casts
    were counted, as often as those, on the turns of theirs; where the counter's own
    line was, as often as that (``own_counts.level``: a cast may have met no spell)."""
    curve = curve_of(card, group, value, own_curve=own)
    ours = math.fsum((*curve.opp.values(), *curve.own.values()))
    casts = None if curve.kind == _OWN else _own_casts(link, board)
    met = _a_spell_there(link, group)
    level = own_counts.level(
        link, ((1, ours if casts is None else casts),), lambda _turn: met
    )
    times = math.fsum(uses for _turn, uses in level) / ours
    if times != 1:
        curve = replace(
            curve,
            opp={turn: n * times for turn, n in curve.opp.items()},
            own={turn: n * times for turn, n in curve.own.items()},
        )
    return lift_curve(card, link, group, curve, board)


def _turns() -> range:
    """The own turns the curves run over (``meta.turns``)."""
    turns = counter_input()["meta"]["turns"]
    return range(turns["first"], turns["last"] + 1)


def _reach(board: Board, turn: int) -> float:
    """The share of the board's games that reach own turn ``turn``; past the
    board's table none (the reading that reproduces the builder's known answer
    of slice C1 exactly)."""
    return board.reaches[turn] if 0 <= turn < len(board.reaches) else 0


def _round_pieces(group: str, turn: int) -> Mapping[str, float]:
    """The group's by-own-turn pieces (``by_own_turn``: open mana, opportunity,
    use) for ``turn``: its row, the last row for every turn past it (``12 =
    12+``), the first row for a turn before it (HARD has no own turn 1: it
    reads turn 2's)."""
    rows = counter_input()["groups"][group]["by_own_turn"]
    turns = sorted(int(t) for t in rows)
    at = min(max(turn, turns[0]), turns[-1])
    return rows[str(at)]


def own_on(curve: Curve, board: Board, turn: int) -> float:
    """Limited's own-turn casts on ``turn`` on ``board``: as measured on the
    measured board, else rescaled by the reaches (stated, the design's A2.1b:
    ``C_own^B(t) = C_own^L(t) . R_B(t) / R_L(t)``; none where limited's games
    never reach the turn)."""
    got = curve.own.get(str(turn), 0)
    if _measured_board(board):
        return got
    limited = _reach(LIMITED, turn)
    return got * _reach(board, turn) / limited if limited else 0


def model_casts(
    group: str, curve: Curve, board: Board, opponents: int | None = None
) -> float:
    """The model's opponent-turn casts per seen copy over a game on ``board``
    (the design's A2.1 recursion), on ``curve``'s inflow and own-turn casts:
    per own turn t, the copies held ``H(t) = max(0, H(t-1) - C_opp(t-1) -
    C_own(t)) . R(t)/R(t-1) + a(t)``, cast on the opponents' turns after it
    with the chance ``q(t) = s(t) . (1 - (1 - pi(t) . u(t))^n)`` (open mana once
    a round, at least one of the round's ``n`` opponent turns offering a target
    it is used on; the copy is used at most once), ``C_opp(t) = H(t) . q(t)``.
    ``opponents``: ``n`` in place of the board's (the lower end's ``1``)."""
    n = board.opponents if opponents is None else opponents
    held = 0.0
    cast = 0.0
    total = 0.0
    for turn in _turns():
        before = _reach(board, turn - 1)
        kept = max(0.0, held - cast - own_on(curve, board, turn))
        held = kept * (
            _reach(board, turn) / before if before else 0
        ) + curve.inflow.get(str(turn), 0)
        pieces = _round_pieces(group, turn)
        target = pieces["opportunity"] * pieces["use_floor"]
        cast = held * pieces["open_share"] * (1 - (1 - target) ** n)
        total += cast
    return total


def lift(group: str, curve: Curve, board: Board, opponents: int | None = None) -> float:
    """The model's ratio of ``board`` to limited on ``curve``'s inflow, the same
    pieces (the design's A2.1b, ``lambda_B``): only the ratio is read, never the
    model's level. ``opponents``: the board's opponents a round in its place."""
    base = model_casts(group, curve, LIMITED)
    return model_casts(group, curve, board, opponents) / base if base else 0


@functools.cache
def lift_cells() -> Mapping[str, Any]:
    """``data/counter_lift.json`` (written by ``~/mtg/tuner-work/cause-graph/
    impact/counter-number-c2/counter_lift.py`` from the inputs file and the
    card reads, each named with its sha256): the (group, mana value) cells the
    model's known answer leaves out, every card of the cell a not-lifted one
    (the design's A2.1d: Artistic Refusal's convoke)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/counter_lift.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def model_known_answer(group: str) -> tuple[float, float]:
    """The model's known answer on its own ground (limited, one opponent,
    limited's reaches), pooled by group over the group's cells less those
    :func:`lift_cells` leaves out: (rebuilt opponent-turn casts per seen copy,
    measured)."""
    out = lift_cells()["left_out"].get(group, {})
    cells = pooled_cells(
        group,
        tuple(mv for mv in counter_input()["groups"][group]["by_mv"] if mv not in out),
    )
    return model_casts(group, cells, LIMITED), sum(cells.opp.values())


def lift_mark(group: str) -> str:
    """The lifted part's mark: the group's known answer (the design's A2.1d)."""
    rebuilt, measured = model_known_answer(group)
    return f"lifted: model off by {rebuilt / measured - 1:+.1%} on limited"


def lifted_casts(
    group: str, curve: Curve, board: Board, opponents: int | None = None
) -> tuple[float, float, bool]:
    """(opponent-turn, own-turn) casts per seen copy on ``board``: limited's
    opponent-turn casts times :func:`lift`, its own-turn casts rescaled by the
    reaches; both scaled down together where they pass the cap ``1 -
    never_castable`` (the third: whether they did). ``opponents``: the
    opponents a round in place of the board's (the lower end reads ``1``)."""
    opp = sum(curve.opp.values()) * lift(group, curve, board, opponents)
    own = sum(own_on(curve, board, turn) for turn in _turns())
    cap = 1 - curve.never
    if opp + own > cap:
        scale = cap / (opp + own)
        return opp * scale, own * scale, True
    return opp, own, False


# ── one link ───────────────────────────────────────────────────────────────────


def link_word(
    link: CounteringLink, group: str, board: Board, card: dict | None = None
) -> str:
    """The word a link counted 0 carries, ``""`` for a link the number sizes;
    with ``card``, on a board not measured, a cost feature's too."""
    if link.targeting or link.delivery in _KEYWORD:
        return PROTECTION
    if link.whose in ("self", "yours"):
        return NO_VALUE
    if not link.what or link.named_by == "unread":
        return UNREAD
    if not counters_a_spell(link):
        return ABILITIES
    if link.destination in _RETURNS_LATER:
        return RETURNS_LATER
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
        if group == PERMANENT:
            return NOT_LIFTED_PERMANENT
        if card is not None and (
            cost_feature(card) or _mode_cost_unread(card, link, group)
        ):
            return NOT_LIFTED_COST
    return ""


def _mode_cost_unread(card: dict, link: CounteringLink, group: str) -> bool:
    """A counter whose mode asks a cost of its own where its group has no
    supported inflow at the whole cost (:func:`mode_inflow`)."""
    got = mode_inflow(card, link, group)
    return got is not None and got[1] is None


def counters_creature_spells(link: CounteringLink) -> bool:
    """Whether a counter link is a creature counter, the population the NARROWED
    group's stop share was measured on (about 89% of its seen copies: the review
    of C1, D): one of its spell arms (``CounteringLink.arms``; the whole target
    where the tree names no ``Or``) names Creature among its card types
    (Essence Scatter; Strix Serenade's "artifact, creature, or planeswalker";
    Stern Scolding's creature with its power or toughness bound). Not an arm
    naming no card type, whatever else it asks: nothing (Highly Illogical's
    kicked "counter target spell": a hard counter's population), a mana value
    floor, ceiling or exact value (Disdainful Stroke's ``Cmc:GE:4``, Spell
    Snare's ``Cmc:EQ:2``, Minor Misstep's ``Cmc:LE:1``: the run's class by mana
    value reads 0.714 measured a cast, Disdainful Stroke 0.718, against the
    group's 0.910, report section 1h), a "non-" type (Negate's
    ``Non:Creature``, Faerie Trickery's ``Non:Faerie``) or a target it asks of
    the spell (Keep Safe's ``Targets``); nor an arm of other card types
    (Dispel's Instant, Annul's)."""
    arms = link.arms or (CounterArm(link.what, link.types, link.narrowed),)
    return any(_SPELL in arm.what and _CREATURE in arm.types for arm in arms)


#: The card type a creature counter's arm names.
_CREATURE = "Creature"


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
#: A counter each cast brings: the spell's own, or its permanent's as it enters.
_BY_ITS_CAST = ("spell", "triggered:enters")


def link_parts(
    link: CounteringLink, curve: Curve, group: str, board: Board
) -> tuple[Part, Part]:
    """(MEASURED, INFERRED) of one counted link over ``curve``: on a board the
    inputs file does not mark measured, over the curve lifted
    (:func:`lifted_casts`), STATED and marked, each with its lower end (INFO,
    :class:`Part`): the same casts lifted with one opponent a round."""
    if _a_spell_there(link, group) != 1 and _is_counted(link):
        group = HARD  # a counted use had its spell
    share = counter_input()["groups"][group]["stop_share_per_cast"]
    own_turn = share["own_turn"]
    chance, marks = _chance(link, curve, board)
    # a card cast on one of its ways (``ways.card_ways``): that way's casts alone
    casts: dict[int, float] = {}
    for held in (curve.opp, curve.own):
        for turn, share_then in held.items():
            casts[int(turn)] = casts.get(int(turn), 0) + share_then
    if not _is_counted(link):
        chance *= board.arrival.of_casts(casts)

    def terms(opp: float, own: float) -> tuple[float, float]:
        return (
            opp * share["opp_turn"]["measured"] * chance,
            (opp * share["opp_turn"]["inferred"] + own * own_turn["inferred"]) * chance,
        )

    status = CARRIED if marks else curve.status
    lower: tuple[float | None, float | None] = (None, None)
    if _measured_board(board):
        opp = sum(curve.opp.values())
        own = sum(curve.own.values())
    else:
        opp, own, capped = lifted_casts(group, curve, board)
        one_opp, one_own, _capped = lifted_casts(group, curve, board, opponents=1)
        lower = terms(one_opp, one_own)
        status = LIFTED_STATUS
        marks = (*marks, lift_mark(group), *(("capped: never castable",) * capped))
    value_measured, value_inferred = terms(opp, own)
    measured = Part(value_measured, status, (*curve.marks, *marks), lower[0])
    inferred_marks = [*curve.marks, *marks]
    if own_turn.get("status", _REDERIVED) != _REDERIVED:
        inferred_marks.append(f"own-turn share: {own_turn['status']}")
    inferred = Part(value_inferred, status, tuple(inferred_marks), lower[1])
    return measured, inferred


# ── the quick pass (batch Q5) ─────────────────────────────────────────────────
#: The kinds of the opponents' casts that are permanent spells alone, and those
#: that are instants or sorceries alone (CR 110.4b: a permanent spell is an
#: artifact, battle, creature, enchantment, or planeswalker spell).
_PERMANENT_KINDS = frozenset(
    {"creature", "artifact", "enchantment", "planeswalker", "battle"}
)
_SPELL_KINDS = frozenset({"instant", "sorcery", "instant_sorcery"})
_EVERY = "all"
_NONCREATURE = "noncreature"
_NOT = "non:"
#: A mana-value ceiling token (``Cmc:LE:n``): every spell less the file's
#: ``mv_ge{n + 1}`` row.
_CEILING = "Cmc:LE:"


def _their_casts(kind: str, board: Board) -> float:
    """The opponents' casts of ``kind`` over a game: THEIRS' mean casts on their
    own turns (``cost_impact.casts_by_turn``), summed over its turns, in the asking
    card's own sets where the ``board`` has them; a ``non:<kind>`` every spell less
    it."""
    return sum(ci.casts_by_turn("theirs", "own", kind, board))


def _arm_kind(arm: CounterArm) -> str:
    """The file's kind an arm names (``cost_impact.kind_of``), a mana-value
    ceiling as every spell less the band above it; ``""`` where none."""
    narrowed = tuple(arm.narrowed)
    if not arm.types and len(narrowed) == 1 and narrowed[0].startswith(_CEILING):
        band = f"mv_ge{int(narrowed[0].removeprefix(_CEILING)) + 1}"
        if band in ci.own_cast_rates_input()["meta"]["kinds"]:
            return _NOT + band
        return ""
    kind = ci.kind_of(arm.types, narrowed)
    # one colour's casts are counted by no row of the file
    known = ci.own_cast_rates_input()["theirs"]["own"]
    return kind if kind.removeprefix(_NOT) in known else ""


def _split(kind: str, board: Board) -> tuple[float, float]:
    """The opponents' casts of ``kind`` that are permanent spells and that are
    instants or sorceries: a card type's by its kind, noncreature as both less
    the instants and sorceries, a "non-" kind as every spell less it, any other
    kind (a mana value, a colour count) split as every spell is (stated)."""
    every = _their_casts(_EVERY, board)
    spells = _their_casts("instant_sorcery", board)
    if kind in _PERMANENT_KINDS:
        return _their_casts(kind, board), 0.0
    if kind in _SPELL_KINDS:
        return 0.0, _their_casts(kind, board)
    if kind == _NONCREATURE:
        return _their_casts(kind, board) - spells, spells
    if kind.startswith(_NOT):
        perm, spell = _split(kind.removeprefix(_NOT), board)
        return every - spells - perm, spells - spell
    whole = _their_casts(kind, board)
    return whole * (every - spells) / every, whole * spells / every


def arm_shares(link: CounteringLink, board: Board) -> tuple[float, float] | None:
    """The shares of the opponents' permanent spells and of their instants and
    sorceries that ``link``'s spell arms admit (each at most 1; several arms
    added); ``None`` where an arm names a kind the file has no row for."""
    arms = link.arms or (CounterArm(link.what, link.types, link.narrowed),)
    every = _their_casts(_EVERY, board)
    spells = _their_casts("instant_sorcery", board)
    perm = spell = 0.0
    for arm in arms:
        if _SPELL not in arm.what:
            continue
        kind = _arm_kind(arm)
        if not kind:
            return None
        p, s = _split(kind, board) if kind != _EVERY else (every - spells, spells)
        perm, spell = perm + p, spell + s
    return min(1.0, perm / (every - spells)), min(1.0, spell / spells)


#: The rows of a counter that asks what the spell targets (Fugitive Droid, Keep Safe),
#: and of one on spells no mana was spent on (Boromir, Warden of the Tower).
AIMED_ROW, FREE_ROW = "R2K.G4c.k1", "R2K.G5c.k1"
#: The words those rows read (``quick_pass.json``' ``word``).
AIMED = "a counter of a spell that targets a permanent of yours"
FREE = "a counter of each spell no mana was spent on"
#: The row of a counter on a token the card makes, and the delivery that says so.
TOKEN_ROW = "R2K.S4.b6"
_ON_A_TOKEN = "granted:token"
_TARGETS = "Targets"
_NO_MANA = "ManaSpentCondition"
#: The counted casts of spells of mana value 0 (``own_cast_rates.json``).
_COSTS_NOTHING = "mv0"


def names_its_target(link: CounteringLink) -> bool:
    """Whether the counter takes any spell with a target of a kind ("that targets an
    artifact or creature you control") and asks nothing else of it."""
    arms = link.arms or (CounterArm(link.what, link.types, link.narrowed),)
    return all((arm.types, arm.narrowed) == ((), (_TARGETS,)) for arm in arms)


def _for_no_mana(link: CounteringLink) -> bool:
    """Whether a permanent's own trigger counters each spell of a kind of player's that
    no mana was spent to cast."""
    return (link.delivery, link.condition) == ("triggered:cast_spell", _NO_MANA)


def _free_spells_stopped(
    card: dict, link: CounteringLink, board: Board
) -> tuple[Part, Part, Curve] | None:
    """The opponents' spells of mana value 0 cast over the turns the permanent is out,
    as counted by turn (``theirs/own``): what else is cast for no mana is in no count
    (LOW), so none on a board nobody counted."""
    if not _measured_board(board):
        return None
    rows = ci.own_cast_rates_input()["theirs"]["own"][_COSTS_NOTHING]["mean"]
    out = turn_weights(face_value(card, link), board, stays_as(card))
    stops = sum(
        weight * rows[min(turn, len(rows)) - 1] for turn, weight in out if turn > 0
    )
    curve = curve_of(card, HARD, face_value(card, link), own_curve=False)
    return Part(stops, QUICK, (FREE_ROW,)), Part(0.0, QUICK), curve


def held_in_play(link: CounteringLink) -> bool:
    """Whether ``link`` is a counter its permanent holds up and gives itself for
    ("{U}, Sacrifice this creature: Counter target ..."), or one a token the card makes
    holds up so (row :data:`TOKEN_ROW`): one stop at most."""
    return link.spends_itself and link.delivery in ("activated", _ON_A_TOKEN)


def token_given_up(card: dict, board: Board) -> float:
    """PER TOKEN MADE: how often the token a card makes as it is cast is given up for
    the counter it holds: the counter's stops over the casts that made one."""
    from mtg_utils._analysis.links.arrivals_impact import arrival_rows

    stops = max(
        (
            held_stops(card, link, board) or 0.0
            for link in card_countering_links(card)
            if link.delivery == _ON_A_TOKEN
        ),
        default=0.0,
    )
    casts = sum(share for _turn, share in arrival_rows(card, board)) if stops else 0
    return min(1.0, stops / casts) if casts else 0.0


def held_stops(card: dict, link: CounteringLink, board: Board) -> float | None:
    """The stops of a counter held in play (:func:`held_in_play`), so how often its
    permanent is given up; ``None``: any other link."""
    if not held_in_play(link):
        return None
    (link,) = at_its_count(card, (link,), board)
    word = link_word(link, PERMANENT, board, card)
    if word not in (LATER, ABILITIES):
        return None
    got = plain_parts(card, link, board, word)
    return 0.0 if got is None else got[0].value + got[1].value


def _of_each_cast(
    shares: tuple[float, float], measured: float, inferred: float
) -> tuple[float, float]:
    """``shares`` of a plain counter's (``measured``, ``inferred``) stops, of a card
    whose own casts are read: it is cast at a spell it takes, so what it cannot take is
    in its casts, and each of them stops as many as a plain counter's."""
    taken = shares[0] * measured + shares[1] * inferred
    times = (measured + inferred) / taken if taken else 0
    return shares[0] * times, shares[1] * times


def plain_parts(
    card: dict, link: CounteringLink, board: Board, word: str
) -> tuple[Part, Part, Curve] | None:
    """The quick-pass reading of a link its number words ``word`` (the table's
    row for it, ``quick_pass.row_for``): the plain counter's (MEASURED,
    INFERRED) parts (:func:`link_parts` on the HARD group's curve at the card's
    mana value, lifted as HARD), the narrowed arms' each times its share
    (:func:`arm_shares`), status QUICK; ``None`` where no row reads the word,
    its condition is out, or an arm has no row."""
    asked = link
    if word == LATER and link.unless_cost:
        # whether they pay is in the soft counters' measured share, not a choice unread
        asked = replace(link, opponent_decides=False)
    row = qp.row_for(qp.COUNTERING, word, asked)
    if row is None or (word == RETURNING and link.destination != _LIBRARY_TOP):
        return None
    if not _measured_board(board) and (
        cost_feature(card) or _mode_cost_unread(card, link, HARD)
    ):
        # not lifted where its first castable turn is not its mana value (A2.1d)
        return None
    if word == LATER and _for_no_mana(link):
        return _free_spells_stopped(card, link, board)
    shares = (1.0, 1.0) if word == RETURNING else arm_shares(link, board)
    aimed = names_its_target(link)
    if shares is None and aimed:
        # what an opponent aims at your permanents is an instant or a sorcery (an Aura
        # reads nothing: LOW), at the one condition value: how many are nobody counts
        shares = (0.0, board.conditional)
    if shares is None:
        return None
    group, value = HARD, face_value(card, link)
    if word == LATER:
        if not (held_in_play(link) or _is_counted(link)):
            return None
        # a card of its cast plus its use, soft where a payment lets the spell go
        group = SOFT if link.unless_cost else HARD
        value += link.mana_in
    curve = curve_here(card, link, group, board, value, own=False)
    measured, inferred = link_parts(link, curve, group, board)
    if _is_counted(link) or _own_casts(link, board) is not None:
        shares = _of_each_cast(shares, measured.value, inferred.value)
    beside = (RETURNS_BESIDE,) if word == RETURNING else ()
    beside += (AIMED_ROW,) if aimed else ()
    beside += (TOKEN_ROW,) if link.delivery == _ON_A_TOKEN else ()

    def quick(part: Part, share: float) -> Part:
        return Part(
            part.value * share,
            QUICK,
            (*part.why, str(row["id"]), *beside),
            None if part.lower_end is None else part.lower_end * share,
        )

    return quick(measured, shares[0]), quick(inferred, shares[1]), curve


# ── the card ───────────────────────────────────────────────────────────────────


def spells_stopped(card: dict, board: Board) -> CounterStopped:
    """The opposing spells ``card`` is expected to stop over a game on
    ``board``, per seen copy (:class:`CounterStopped`): the best of its
    counted links (one cast stops at most one spell), each link counted 0 in
    ``left`` with its word."""
    links = at_its_count(card, card_stack_links(card), board)
    if not links:
        return CounterStopped()
    group = _group_of(card, links)
    left: list[tuple[str, str]] = []
    best: tuple[Part, Part, Curve] | None = None
    for link in links:
        word = link_word(link, group, board, card)
        if word:
            quick = plain_parts(card, link, board, word)
            if quick is None:
                left.append((word, link.verb))
                continue
            measured, inferred, curve = quick
        else:
            curve = curve_here(card, link, group, board, face_value(card, link))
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


def share_that_counters(card: dict, unit: str, board: Board) -> float:
    """The share of a seen copy's arrivals on which the counter its own arrival brings
    stops a spell, for what else ability ``unit`` does to that spell's controller ("Its
    controller manifests dread"); 1 where the ability holds no such counter."""
    if not any(
        link.unit == unit and link.delivery == "triggered:enters"
        for link in card_countering_links(card)
    ):
        return 1.0
    got = spells_stopped(card, board)
    stops = got.measured.value + got.inferred.value + got.stated.value
    came = cast_by(printed_value(card), board, stays_as(card))
    return min(1.0, stops / came) if came else 0.0


def each_had_its_spell(counters: Iterable[CounteringLink], board: Board) -> bool:
    """Whether the casts read on ``board`` are the card's own logged ones, each of them
    made at a spell that ``counters``, what the card counters as it resolves, take: none
    is cast without its target (CR 601.2c), so what else it does comes with every one.
    Not of one mode of several, for the others ask no spell."""
    return own_casts.are_read(board) and all(one.option is None for one in counters)


def share_of_its_casts(card: dict, ability: str, board: Board) -> float:
    """:func:`share_that_counters` of a spell: the share of its casts the counter
    number has stop a spell, for what else the spell (``ability``) gives that spell's
    controller ("Its controller creates two Treasure tokens"); 1 where it counters
    nothing, and of logged casts (:func:`each_had_its_spell`)."""
    counters = [
        link
        for link in card_countering_links(card)
        if link.ability == ability and link.delivery == "spell"
    ]
    if not counters or each_had_its_spell(counters, board):
        return 1.0
    got = spells_stopped(card, board)
    stops = got.measured.value + got.inferred.value + got.stated.value
    came = cast_by(printed_value(card), board, stays_as(card))
    return min(1.0, stops / came) if came else 0.0


def link_measured(card: dict, link: CounteringLink, board: Board) -> Part:
    """One link's MEASURED part on ``board`` (value 0, status ``unsized`` and
    its word where it carries one): the coverage row's value and input."""
    group = _group_beside(card, link)
    (link,) = at_its_count(card, (link,), board)
    word = link_word(link, group, board, card)
    if word:
        quick = plain_parts(card, link, board, word)
        return Part(why=(word,)) if quick is None else quick[0]
    curve = curve_here(card, link, group, board, face_value(card, link))
    return link_parts(link, curve, group, board)[0]


def link_inferred(card: dict, link: CounteringLink, board: Board) -> Part:
    """One link's INFERRED part where the quick pass reads it (:func:`plain_parts`),
    else value 0, status ``unsized``: the coverage row's second value, read where the
    MEASURED part is 0 by structure (a counter of instants admits no permanent spell,
    G310.3)."""
    group = _group_beside(card, link)
    (link,) = at_its_count(card, (link,), board)
    word = link_word(link, group, board, card)
    quick = plain_parts(card, link, board, word) if word else None
    return Part(why=(word,)) if quick is None else quick[1]


def link_word_alone(card: dict, link: CounteringLink, board: Board) -> str:
    """:func:`link_word` with the group the link alone names (a delivery by no
    spell is PERMANENT's, a spell that comes back RETURNING's) and the card's
    cost feature: the coverage row's ``why``."""
    return link_word(link, _group_of(card, (link,)), board, card)


__all__ = [
    "ABILITIES",
    "LATER",
    "LIFTED_STATUS",
    "MODE_COST",
    "NARROWED_ARMS",
    "NOT_LIFTED_COST",
    "NOT_LIFTED_PERMANENT",
    "NO_VALUE",
    "PROTECTION",
    "QUICK",
    "RETURNING",
    "RETURNS_BESIDE",
    "RETURNS_LATER",
    "TWO_FACED",
    "UNREAD",
    "CounterStopped",
    "Curve",
    "Part",
    "abilities_countered",
    "ability_words",
    "arm_shares",
    "cell_supported",
    "counter_cost",
    "counter_group",
    "counters_creature_spells",
    "curve_here",
    "curve_of",
    "face_value",
    "group_of_links",
    "lift",
    "lift_cells",
    "lift_curve",
    "lift_mark",
    "lifted_casts",
    "link_inferred",
    "link_measured",
    "link_parts",
    "link_word",
    "link_word_alone",
    "mode_inflow",
    "model_casts",
    "model_known_answer",
    "own_card",
    "own_on",
    "plain_parts",
    "pooled_cells",
    "spells_stopped",
]
