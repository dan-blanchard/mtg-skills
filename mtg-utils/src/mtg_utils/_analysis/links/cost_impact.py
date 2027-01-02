"""The cost-change number: the mana a card's cost changes are worth to its controller
over a game, per seen copy, in MANA (ADR-0070's amendment "the cost-change number";
``links.cost_changes``). Read by nothing yet.

Its parts are kept apart (:class:`ManaSaved`), each with a status (:class:`Part`):

- YOURS: mana saved on your own other spells.
  - A static while the card is out (a Medallion): the amount times your casts of
    matching spells each own turn it is out and the opponent's after it: the
    average deck's, counted by kind (``own_cast_rates.json``); spells of no counted
    kind (a creature type, the second of a turn) as a trigger on them reads them
    (:func:`casts_event`, ``how_often.casts_of``; ruling G731).
  - A one-shot ("the next spell you cast this turn costs {1} less") at the uses its
    delivery gives (``life_impact.uses``, the count-once ceiling
    ``life_impact.reading``, ``life_impact.chance``): the amount once for the next
    spell, the turn's matching casts for a reduction that lasts the turn.
  - A generic reduction saves no more than the generic mana of the spell (CR
    118.7a): the counted mean saving a cast of the kind (``save`` in
    ``own_cast_rates.json``, :func:`_each_cast`), every spell's for a kind the
    file does not hold (stated).
  - A state condition reads the one condition value (``condition``).
- ABILITIES: your abilities' costs (equip, activated abilities, an action, the card's
  own ability). UNSIZED: which abilities the deck holds is a deck fact (``deck=``
  counts them), and how often each is used beside the reducer is unread.
- THEIRS: a symmetric reducer's saving to your opponents (their gain is your cost).
  UNSIZED: the board has no opposing cast rate.
- TAX_THEIRS: mana a tax makes an opponent pay. UNSIZED: no opposing cast rate.
- TAX_YOURS: a raise on your own other spells (``taxes_you``), NEGATIVE, at your own
  cast rate as YOURS.
- OWN_ARRIVAL: the card's own discount (affinity, "costs {1} less for each",
  offering, emerge, undaunted) and the pay-instead keywords (convoke, delve,
  improvise) change WHEN the card itself can be cast, not the mana you make: 0 mana
  here. Its status names where the arrival is read: ``links.cast_turn`` (a discount
  by the board's creatures), ``commander_cost`` (a commander's priced discount), or
  nothing (unpriced).
- OWN_ARRIVAL, an UNPRICED cut of the card's own spell ("This spell costs {2} less
  to cast if ...", "{1} less for each ..."; the coordinator's G259 and G310, QUICK
  PASS): the mana it saves on the card's one cast, never a turn's (:func:`own_cut`):
  the cut, at most the generic mana of the card's own cost (CR 118.7a (and
  601.2f)), times the share of seen copies cast by turn (``impact.cast_turns``,
  the board's arrival);
  a cut by a count reads the count the board carries on the cast turn
  (``mana_impact.count_on``, the owner's decision 81) or, for a graveyard's cards,
  attackers and cards drawn, the average deck's (:func:`deck_count`, G434 (7)); a cut
  held for its spell's TARGET reads the counted share of casts that paid it, by the
  target's kind (row B2.1); a typed condition a file counts reads that chance as the
  card is cast (:func:`_as_cast`), any other the quick
  pass admits the one condition value (its table's row); each kind it does
  not read is unsized with its word (:func:`own_cut_word`). Never added to YOURS.

- OWN_ARRIVAL, the card's own spell cast AT ANOTHER COST (``cost_changes.
  OTHER_COSTS``: plot, sneak, madness, surge, spectacle; decision 155, QUICK PASS):
  the mana the cheaper cast saves, less what else it takes (sneak's returned
  creature, cast again), never below 0, times the keyword's share of casts made that
  way (``data/cheaper_casts.json``, counted on limited), once a cast.

MANA THAT HAD A USE (the owner's decision 114; ADR-0070's amendment "a saved mana
that had a use"): YOURS and OWN_ARRIVAL each have a second part, ``yours_used`` and
``own_arrival_used``, the same saving in the mana family's unit. A saving of a mana
on a spell you cast is one more mana held that turn (the total cost is the cost less
every reduction, CR 601.2f), read at the share of a made extra mana that had a use
(``mana_use.saved_share``: the table the rocks read, through its own walk), turn by
turn: each own turn's saving (and the opponent's turn after it, which the share's
turn covers) as that many extra mana held, a fraction read between the table's whole
rows. STATED on every board (a share measured on made mana, borrowed for a saving by
the owner's decision), limited's share carried to Brawl and Commander. The gross
parts stay beside it as INFO, never added to it; a tax (yours or the opponents') and
the opponents' saving keep their gross mana alone.

Every input comes from the board or ``data/general_inputs.json``; this module holds
no number but 0 and 1.
"""

from __future__ import annotations

import functools
import json
import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.costs import SELF_PAYING_KEYWORDS
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import cost_changes as cc
from mtg_utils._analysis.links import (
    counted_cuts,
    gates,
    having,
    how_many,
    how_often,
    own_counts,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.cast_turn import second_cast
from mtg_utils._analysis.links.cost_changes import (
    A_CONDITION,
    ATTACKING,
    DRAWN,
    GRAVEYARD_CREATURES,
    GRAVEYARD_SPELLS,
    NTH_SPELL,
    OTHER_COSTS,
    THEIR_CREATURES,
    THEIR_DRAWS,
    THEIR_MULTICOLOURED,
    TYPE_TARGET,
    YOUR_LIFE,
    CostLink,
    card_cost_links,
)
from mtg_utils._analysis.links.deaths import (
    ability_blockers,
    delivery_blockers,
    unit_use_facts,
)
from mtg_utils._analysis.links.draw_impact import input_status
from mtg_utils._analysis.links.graveyard_moves import _USE_FIELDS, GraveyardLink
from mtg_utils._analysis.links.impact import (
    LIMITED,
    Again,
    _figure,
    arrival_profiles,
    cast_turns,
    graveyard_supply_input,
    printed_value,
    stays_as,
    use_turns,
)
from mtg_utils._analysis.links.labels import (
    reduces_everyones_costs,
    reduces_your_costs,
    taxes_opponents,
    taxes_you,
)
from mtg_utils._analysis.links.life_impact import chance, counted_uses, reading
from mtg_utils._analysis.links.mana_impact import count_on
from mtg_utils._card_ir.crosswalk.reads import COND_OPPONENT, ability_cost
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_colours import card_colours

if TYPE_CHECKING:
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

    type Profile = tuple[tuple[int, float], ...]


@functools.cache
def own_cast_rates_input() -> Mapping[str, Any]:
    """The own-cast inputs (``data/own_cast_rates.json``, written by
    ``impact/own-cast-rates/cost_inputs.py`` from the own-cast-rates run's files,
    its digest pinned by a test): per side (yours, theirs) and whose turn (own,
    other), each kind's mean casts per turn and ``save`` 1..4 (the mean of
    min(a, generic) per turn), turns 1..20; the no-deck colour stand-in."""
    raw = files("mtg_utils").joinpath("data/own_cast_rates.json").read_text()
    return json.loads(raw)


def spent_share(least: int, board: Board) -> Callable[[int], float] | None:
    """The share of your casts of a turn whose mana value is ``least`` or more ("if five
    or more mana was spent to cast that spell"); past the highest counted, its own fall
    from the one before it once more for each mana more (HIGH: the falls grow). ``None``
    where no count answers. Read in the asking card's own sets (``board``)."""
    rates = own_cast_rates_input()["yours"]["own"]
    counted = [n for n in range(least, 0, -1) if f"mv_ge{n}" in rates]
    if not counted:
        return None
    top = counted[0]

    def read(kind: str) -> list[float]:
        return casts_by_turn("yours", "own", kind, board)

    some, every = read(f"mv_ge{top}"), read("all")
    before = read(f"mv_ge{top - 1}") if least > top else some

    def at(turn: int) -> float:
        row = min(turn, len(every)) - 1
        if not every[row] or not before[row]:
            return 0
        fall = some[row] / before[row]
        return some[row] / every[row] * fall ** (least - top)

    return at


@functools.cache
def cheaper_casts_input() -> Mapping[str, Any]:
    """How often a cast was paid the cheaper way (``data/cheaper_casts.json``, written
    by ``impact/cheaper-casts/planner/cheaper_inputs.py`` from its counts, its digest
    pinned by a test): ``keyword`` and ``target`` by row, each ``share`` over the casts
    paid one way or the other; ``returned``, the mean mana value of the creature a
    sneak cast returns."""
    raw = files("mtg_utils").joinpath("data/cheaper_casts.json").read_text()
    return json.loads(raw)


def paid_share(keyword: str, card: Mapping[str, Any]) -> float:
    """The share of ``card``'s casts paid at its ``keyword``'s cost: its own where the
    file counts the card, else its keyword's cards' together."""
    row = cheaper_casts_input()["keyword"][keyword]
    return row.get("by_card", {}).get(card["name"], row["share"])


#: The quick pass's status (the owner's decisions 74 and 75): ranked weakest of all.
QUICK = "quick pass"
#: The statuses, weakest last.
_ORDER: tuple[str, ...] = ("measured", "carried", "stated", QUICK)

#: A gross part and its part in mana that had a use (the owner's decision 114): your
#: spells' saving and the card's own cut; a tax and the opponents' saving have none.
USED: dict[str, str] = {
    "yours": "yours_used",
    "abilities": "abilities_used",
    "own_arrival": "own_arrival_used",
}
#: The had-a-use part's word (decision 114): the saving read as extra mana held that
#: turn, at the share made mana had a use (stated: borrowed from made mana on purpose).
SAVED_AT_USE = (
    "stated: a saving read as that many more mana held that turn, at the share of "
    "made extra mana that had a use (decision 114)"
)
#: The gross part's word beside its had-a-use part (as ``mana_made`` beside the mana
#: that had a use): information, never added to it.
SAVED_INFO = "INFO: mana saved, gross; never added to the mana that had a use"
#: A reading of the mana saved on an own turn as mana that had a use
#: (``mana_use.saved_share``'s ``spent``): (own turn, mana held) -> mana spent.
Spent = Callable[[int, float], float]

#: Why a part is unsized.
NO_OPPOSING_CASTS = "unsized: the opponents' casts of this kind are unmeasured"
NO_GROUP = "unsized: a narrowing no count of your casts can place"
COUNTED = "unsized: a counted amount the board count is not read for"
NO_AMOUNT = "unsized: no mana amount"
ABILITIES_UNREAD = (
    "unsized: which abilities the deck holds, and how often each is used beside "
    "the reducer, is unread"
)
#: Your other cards' abilities made cheaper, and abilities made dearer by a static
#: that names no activator (a chosen name's): learned. The card's OWN ability cut
#: keeps :data:`ABILITIES_UNREAD`: the ability itself has to be read first.
ABILITIES_CUT = "your other abilities cost less: learned"
ABILITIES_TAXED = "abilities cost more: learned"
#: A cut of the ability that turns the card over: ``back_face`` asks that much less.
OWN_TURNING_CUT = "the ability that turns it over costs less: read in its turning"
OWN_ARRIVAL_CAST_TURN = "its own arrival: read by links.cast_turn"
#: A cut by a count the card's own arrival reads (``ways.link_cut``): the card is
#: cast earlier, and every number of it is read on those casts.
EARLIER_CAST = "its own cost cut by a count: read as an earlier cast (links.ways)"
OWN_CUT_LEFT = (
    "on the casts whose printed mana was there: the others are the earlier cast"
)
OWN_ARRIVAL_COMMANDER = "its own arrival: priced by commander_cost"
OWN_ARRIVAL_UNPRICED = "its own arrival: unpriced"
#: A raise only a target of a named kind brings ("costs {2} more to cast if it targets
#: a Dragon": the target is chosen, CR 601.2c, before the cost is added up, 601.2f). A
#: zero answer: the plain cast is the card's number, and the dearer one a cast you
#: choose. HIGH by the share of the casts that must take such a creature.
OWN_RAISE_TARGET = "its own cost raised for a kind of target alone: the plain cast's"
#: A keyword the tuner's curve cap prices per deck (``_analysis.costs.
#: cast_costs``: what THIS deck pays for a self-paying card, undaunted at its
#: pod's opponents), no number of this family.
OWN_ARRIVAL_CURVE_CAP = (
    "its own arrival: priced per deck by the tuner's curve cap (costs.cast_costs)"
)
#: The words of an UNPRICED cut of the card's own spell the quick pass does not
#: read (:func:`own_cut_word`), each unsized: a cut that asks an additional cost
#: paid (the March cycle's cards exiled, a bargain's sacrifice: the price is
#: another resource, the no-value list's N8 by the owner's decision 78 (1)); a cut
#: of a second cast's cost (flashback "cast this way": the second cast's own);
#: a cut whose condition is the spell's TARGET (which target the opponent's board
#: offers is unread); a fixed cut with no typed condition (a condition the tree
#: dropped: a fixed cut of a card's own cost is always held for something); a cut
#: by a count no board read carries; a condition on an opponent's state; any
#: other condition the quick pass leaves out (the table's ``out`` kinds).
OWN_CUT_PAID = "its own cost cut for an additional cost paid: another resource"
OWN_CUT_SECOND_CAST = "its own cost cut on a second cast: the second cast's cost"
OWN_CUT_TARGET = "its own cost cut for its target's quality: unread"
OWN_CUT_UNTYPED = "its own cost cut with no typed condition: the tree dropped it"
OWN_CUT_COUNT = "its own cost cut by a count no board read carries"
OWN_CUT_OPPONENT = "its own cost cut for an opponent's state: unread"
OWN_CUT_OUT = "its own cost cut for a condition the quick pass leaves out"
#: A cast at another cost that saves no mana: the other cost is no less, or what else
#: the cast takes is worth as much. A zero answer (``ability_classes.ZERO_ANSWERS``):
#: nobody has to cast it that way, so the card loses nothing by it.
NOT_CHEAPER = "its other cost saves no mana: nothing saved, nothing lost"
#: The words of the card's own spell cast cheaper, by the share of casts that were
#: (rows B2.1, a cut held for its target's kind, under :data:`OWN_CUT_TARGET`; B2.2,
#: a keyword's other cost, ``cost_changes.OTHER_COSTS``).
AT_THE_SHARE = "times the share of limited's casts paid the cheaper way (counted)"
LESS_RETURNED = "less the returned creature's mana, cast again (its mean mana value)"
#: The quick pass table's rows of the own cut: a fixed cut held for a condition
#: (lifted, the condition value) and a cut by a count (the board count, capped).
FIXED_ROW = "Q5.3"
COUNTED_ROW = "Q5.6"
#: The reason words of a sized own cut (QUICK PASS): once, on its cast; the count
#: the board carries on the cast turn. A second cast made without paying its mana
#: cost (rebound, CR 702.88a) or for {0} has no mana to cut.
OWN_CUT_ONCE = "its own cast's saving, once a cast (the board's arrival)"
OWN_CUT_COUNTED = "the count the board carries on the cast turn (decision 81)"
#: A cut that waits for what a file counts, at that chance by turn (row CN.2).
ASKED_COUNTED = "the counted chance that what it waits for is there"
ASKED_ROW = "CN.2"
#: What the opponents save on spells aimed at the card itself (:func:`_saved_at_it`).
AIMED_AT_IT = "their spells aimed at it: a step of the ladder a turn"
OWN_CUT_FREE_SECOND = "its own second cast has no mana to cut: nothing saved"
#: The condition tags (``terms.condition_leaf``) of an additional cost paid and of
#: a cast by a named way (phase's ``AdditionalCostPaid``, ``CastingAsVariant``).
_PAID = "AdditionalCostPaid"
_CAST_AS = "CastingAsVariant"
#: The narrowing token of a spell filter that names the spell's target.
_TARGETS = "Targets"

#: Convoke, delve, improvise: part of the card's own cost paid by tapping or
#: exiling things, no discount; the curve cap prices it per deck.
PAYS_INSTEAD_CURVE_CAP = (
    "pays part of its own cost another way: priced per deck by the tuner's "
    "curve cap (costs.cast_costs)"
)

#: The keywords ``costs.cast_costs`` reads: its self-paying set (affinity,
#: convoke, delve, emerge, improvise) and its undaunted arm.
_CURVE_CAP_KEYWORDS: frozenset[str] = SELF_PAYING_KEYWORDS | {"Undaunted"}
#: A reason word: the amount is read as a ceiling on what the touched spells'
#: generic mana allows (CR 118.7a).
CEILING = "stated: no more than the generic mana a spell of its kind has on the mean"

#: Why a floor on a cost is unsized: what it adds to a spell is the floor less
#: the spell's own cost, and the touched spells' costs are unread.
MINIMUM = "unsized: a floor on a cost: the touched spells' costs unread"

#: Why a YOURS and TAX_YOURS value of no measured kind is stated: its casts are read
#: as a trigger's on them, a kind of creature as often as one enters, a narrowing
#: nobody counts at a step (``how_often.casts_of``, ruling G731).
AVERAGE_DECK = "stated: your casts of its kind as a trigger on them reads them"
HALF_OF_A_TYPE = "stated: half your creatures are of the type it names"

#: Why a reduction of coloured mana alone is unsized (``CostLink.coloured_only``):
#: it saves at most the coloured mana each touched spell asks, which no input
#: holds.
COLOURED_ONLY = (
    "unsized: a reduction of coloured mana alone: the touched spells' coloured "
    "mana unread"
)

#: Narrowings no count of your casts can place: spells that target something, cards an
#: effect hands a discount to, the spells a casting permission allows.
_UNPLACED: frozenset[str] = frozenset({"Targets", "Granted", "CastThisWay"})

#: The "what" of another spell's or ability's cost (the views' own).
_OTHERS: tuple[str, ...] = ("spells", "abilities", "ability:", "action:")

#: The "what" of an ability's cost (not a spell's).
_OWN_ABILITY = "its_ability"
_ABILITIES: tuple[str, ...] = ("abilities", "ability:", "action:", _OWN_ABILITY)


@dataclass(frozen=True)
class Part:
    """One part of the number: its mana, how its inputs stand (``measured``,
    ``carried``, ``stated``; ``unsized`` where a link of it could not be sized;
    empty with no link), and why (reason words)."""

    value: float = 0.0
    status: str = ""
    why: tuple[str, ...] = ()


@dataclass(frozen=True)
class ManaSaved:
    """A card's cost changes over a game, per seen copy, in mana, by part."""

    yours: Part = field(default_factory=Part)
    abilities: Part = field(default_factory=Part)
    theirs: Part = field(default_factory=Part)
    tax_theirs: Part = field(default_factory=Part)
    tax_yours: Part = field(default_factory=Part)
    own_arrival: Part = field(default_factory=Part)
    #: YOURS, ABILITIES and OWN_ARRIVAL in mana that had a use (decision 114; never
    #: added to them)
    yours_used: Part = field(default_factory=Part)
    abilities_used: Part = field(default_factory=Part)
    own_arrival_used: Part = field(default_factory=Part)


def _weakest(statuses: Iterable[str]) -> str:
    found = [s for s in statuses if s]
    if not found:
        return ""
    if "unsized" in found:
        return "unsized" if all(s == "unsized" for s in found) else _rank(found)
    return _rank(found)


def _rank(found: list[str]) -> str:
    sized = [s for s in found if s in _ORDER]
    return max(sized, key=_ORDER.index) if sized else "unsized"


def placed(link: CostLink) -> bool:
    """Whether the spells a change names are ones a count of your casts can hold
    (:data:`_UNPLACED`: those none can)."""
    return not {t.split(":")[0] for t in link.narrowed} & _UNPLACED


def casts_event(link: CostLink) -> how_often.Event:
    """Your casts of the spells ``link`` changes, as the one reader of events counts
    them (``how_often.casts_of``: the average deck's, ruling G731), on the turns the
    change holds."""
    narrowed = (token for token in link.narrowed if token != NTH_SPELL)
    event = how_often.casts_of(link.types, narrowed, link.nth)
    return replace(event, own=link.turns == "own", after=link.turns == "other")


def _amount(link: CostLink) -> float | None:
    """A fixed amount's mana a spell: its generic and its coloured symbols (a
    coloured reduction the cost doesn't ask for reduces generic mana, CR
    118.7b); ``None`` for a counted amount or none."""
    if link.amount_kind != "fixed":
        return None
    total = float(link.amount or 0) + len(link.shards)
    return total or None


_POWER = "Power:GE:"


def _each_cast(
    link: CostLink, event: how_often.Event, amount: float, turn: int
) -> float:
    """What a change of ``amount`` moves for each cast on own turn ``turn``: a raise
    all of it, a reduction no more than the spell's generic mana (CR 118.7a), at the
    counted mean of its kind (``own_cast_rates.json``'s ``save``; every spell's for a
    kind it does not hold). A cut in coloured mana takes one symbol the spell holds, and
    past it generic mana (CR 118.7b, 118.7c)."""
    whole = min(len(link.shards), 1)
    if link.direction != "reduce" or amount <= whole:
        return amount
    rates = own_cast_rates_input()["yours"]["own"]
    _, _, row = event.row.partition(":")
    big = f"mv_ge{row.removeprefix(_POWER)}"  # a creature of power N costs about N
    named = (row, big, *(one.lower() for one in link.types), "all")
    counted = rates[next(kind for kind in named if kind in rates)]
    most = max(map(int, counted["save"]))
    saved = counted["save"][str(min(most, round(amount - whole)))]
    at = min(turn, len(saved)) - 1
    casts = counted["mean"][at]
    return min(amount, whole + saved[at] / casts) if casts else amount


#: The row of a free cast's saving.
FREE_CAST_ROW = "FC.1"
FREE_CAST = "quick pass: a free cast, cast at the share of such cards that is played"
FREE_CAST_CARRIED = (
    "carried: a free cast's mean mana value and share cast are limited's"
)
OPEN_BOUND = "unsized: a free cast of a card no bound sizes"
NO_USES = "unsized: a free cast no use count reads"
OWN_CAST = "unsized: the card's own cast, not another card"
OWN_OTHER_FACE = "unsized: the card's own other face, cast free"
_SPELLS = frozenset({"Instant", "Sorcery"})
#: the draw link's verb of a hideaway's card
HIDEAWAY = "HideawayConceal"


def _words(link: CostLink, event: how_often.Event, board: Board) -> tuple[str, ...]:
    """A sized part's reason words: the row that counts its casts, that it is the
    average deck's (or half of your creatures, ``how_often.half_of``), and for a
    reduction the ceiling (CR 118.7a; a raise applies in full)."""
    words = (f"casts/{event.row}", AVERAGE_DECK)
    if how_often.reads_half(event, board):
        words = (*words, HALF_OF_A_TYPE)
    return (*words, CEILING) if link.direction == "reduce" else words


def _always(_turn: int) -> float:
    """The chance of what waits for nothing."""
    return 1.0


def _condition(
    card: dict, link: CostLink, board: Board
) -> tuple[Callable[[int], float], str, str]:
    """(how likely, by own turn, that what a change of your other spells or of the
    opponents' waits for is there, its status, the word): the counted chance of the one
    reader (``gates.by_turn``: three Lessons in your graveyard, a Class's level, max
    speed), else the one condition value; 1 with no word for a change that waits for
    nothing (which turns it holds on is its casts': :func:`casts_event`,
    :func:`_measured`)."""
    if not (link.conditional or link.opponent_decides):
        return _always, "", ""
    past, there = gates.by_turn(link, card, board)
    if past.conditional or link.opponent_decides:
        value = float(_figure("condition", "value"))
        return (lambda _turn: value), input_status("condition", board), CONDITION_VALUE
    return there, "stated", ASKED_COUNTED


def _static_value(
    card: dict, link: CostLink, board: Board, *, spent: Spent | None = None
) -> Part:
    """A static's mana on your own spells over the card's stay: the amount
    (:func:`_each_cast`) times your matching casts (on the turn a copy arrives, the
    opponent's turn after it alone), times the condition value; with ``spent``, each
    turn's saving read as mana that had a use."""
    amount = _amount(link)
    if amount is None:
        return Part(status="unsized", why=(COUNTED if link.counts else NO_AMOUNT,))
    if link.coloured_only:
        return Part(status="unsized", why=(COLOURED_ONLY,))
    if not placed(link):
        return Part(status="unsized", why=(NO_GROUP,))
    event = casts_event(link)
    words = _words(link, event, board)
    share = 1.0
    if event.colours and _is_of_the_cards_colour(card, link):
        row = qp.row(COLOUR_ROW)
        event, share = replace(event, colours=0), 1 / qp.factor(row)
        words = (*words, row["id"])
    held, held_status, word = _condition(card, link, board)
    saved = 0.0
    for came, turns in arrival_profiles(printed_value(card), board, stays_as(card)):
        for turn, weight in turns:
            own, after = how_often.on_turn(event, board, turn)
            each = share * (after + (own if turn > came else 0.0))
            each *= _each_cast(link, event, amount, turn)
            here = weight * held(turn)
            saved += here * (each if spent is None else spent(turn, each))
    return Part(
        value=saved,
        status=_weakest((held_status, "stated")),
        why=(*words, *((word,) if word == ASKED_COUNTED else ())),
    )


#: The row of "one of a deck's two colours" (``boost_impact.ONE_COLOUR``).
COLOUR_ROW = "R7.2"


def _is_of_the_cards_colour(card: dict, link: CostLink) -> bool:
    """Whether the spells ``link`` changes are of a colour the card itself is: its deck
    has that colour (CR 105.2), any deck's share of one colour is not its share."""
    of = {token.removeprefix(_COLOUR_TOKEN) for token in link.narrowed}
    return any(_COLOUR_LETTERS.get(one) in (card_colours(card) or ()) for one in of)


def _saves_them_at_it(link: CostLink) -> bool:
    """Whether spells that target the card itself are cheaper (asked of an opponent's
    alone: yours and everyone's are read before)."""
    return link.aimed_at_it and link.direction == "reduce" and _amount(link) is not None


def _saved_at_it(card: dict, link: CostLink, board: Board) -> Part:
    """The mana the opponents save on the spells they aim at the card while it is out:
    as often as it becomes their target (a step of the ladder, ``how_often.THEY_AIM``),
    the whole amount each time (HIGH for a spell with no generic mana, CR 118.7a)."""
    aimed = how_often.Event(row=how_often.THEY_AIM)
    saved = sum(
        weight * sum(how_often.on_turn(aimed, board, turn))
        for _came, turns in arrival_profiles(printed_value(card), board, stays_as(card))
        for turn, weight in turns
    )
    return Part(
        value=float(_amount(link) or 0) * saved, status=QUICK, why=(AIMED_AT_IT,)
    )


def _tax_on_you(
    card: dict, link: CostLink, board: Board, deck: list[dict] | None = None
) -> Part:
    """A raise on your own spells, negative: the amount on each of your matching
    casts. A floor ("costs at least three", ``minimum``) raises each spell by what
    it lacks of the floor: the touched spells' costs are unread, unsized."""
    if link.direction == "minimum":
        return Part(status="unsized", why=(MINIMUM,))
    found = _yours(card, link, board, deck)
    return Part(-found.value, found.status, found.why)


# ── the measured own casts (``data/own_cast_rates.json``) ───────────────────────


#: A card type a cost change names alone, as the measured kind it is.
_TYPE_KINDS: dict[tuple[str, ...], str] = {
    ("Creature",): "creature",
    ("Artifact",): "artifact",
    ("Enchantment",): "enchantment",
    ("Planeswalker",): "planeswalker",
    ("Battle",): "battle",
    ("Instant",): "instant",
    ("Sorcery",): "sorcery",
    ("Instant", "Sorcery"): "instant_sorcery",
}
#: A narrowing token, alone, as the measured kind it is.
_TOKEN_KINDS: dict[str, str] = {
    "Non:Creature": "noncreature",
    "Historic": "historic",
    "ColorCount:EQ:0": "colourless",
    "ColorCount:GE:2": "multicoloured",
}
#: A "non-" token whose kind is every spell less a measured kind, built from the
#: file's rows by subtraction (a sum over casts: exact).
_COMPLEMENTS: dict[str, str] = {
    "Non:Artifact": "artifact",
    "Non:Enchantment": "enchantment",
    "Non:Planeswalker": "planeswalker",
    "Non:Instant": "instant",
    "Non:Sorcery": "sorcery",
}
#: A mana-value token's comparison, as the file's band prefix.
_MV_BANDS: dict[str, str] = {"GE": "mv_ge", "EQ": "mv"}
#: A colour token's prefix, and the colour letters of the file's stand-in.
_COLOUR_TOKEN = "HasColor:"
_COLOUR_LETTERS: dict[str, str] = {
    "White": "W",
    "Blue": "U",
    "Black": "B",
    "Red": "R",
    "Green": "G",
}

#: The reason words of the measured reading.
MEASURED_CASTS = "own casts by kind (own_cast_rates.json)"
COLOUR_STAND_IN = "the colour stand-in: casts of the colour in decks of it"
COLOUR_SAVE_CARRIED = (
    "carried: a colour's saving per cast read as every spell's (save over casts)"
)
DECK_COLOUR = "the deck's own share of its spells of the colour"
ABOVE_FOUR = "unsized: an amount above 4: no measured saving (the file: stated)"
THEIRS_FLOOR = "THEIRS on your turn is a floor (flash permanents unseen)"
CONDITION_VALUE = "times the one condition value"
ONE_OPPONENT_TURN = (
    "carried, likely low: one opponent's turn of your casts a round, limited's"
)
KIND_MIX = (
    "carried: limited's kind mix (creature-heavy): a noncreature kind likely low, "
    "a creature kind likely high"
)
OPPONENTS_CARRIED = "carried by arithmetic: one opponent's casts times the opponents"
NO_OPPOSING_COLOUR = "unsized: an opponent's colour share unread"
NAMED_CARD = (
    "unsized: a card the card names (a card-name choice the link does not carry)"
)
ON_A_PLAYER = (
    "unsized: an Aura on a player: the change's spells are those cast by, or "
    "targeting, the enchanted player"
)
ON_A_SPELL = (
    "unsized: a line of an instant or sorcery read as a static: a spell has no "
    "stay (CR 113.6); its change works on the stack or is a one-shot the link "
    "misreads"
)


def kind(link: CostLink) -> str:
    """The measured kind a cost change's spells are, BY STRUCTURE
    (:func:`kind_of` over its card types and narrowing tokens)."""
    return kind_of(link.types, link.narrowed)


def kind_of(types: Iterable[str], narrowed: Iterable[str]) -> str:
    """The measured kind of the spells ``types`` and ``narrowed`` name: their card
    types alone (``_TYPE_KINDS``), one narrowing token that is a measured kind
    (``_TOKEN_KINDS``; a mana-value band ``Cmc:GE:n`` / ``Cmc:EQ:n``), a "non-"
    token read as every spell less its kind (``nonartifact`` …), ``all`` with no
    narrowing, ``colour:X`` for one colour alone; ``""`` for anything else (a
    creature type, a chosen name, the Nth spell, two kinds together). The cost
    change's spells (:func:`kind`) and restricted mana's (``mana_use``) read it."""
    rows = own_cast_rates_input()["meta"]["kinds"]
    types, narrowed = tuple(types), tuple(narrowed)
    if not types and not narrowed:
        return "all"
    if not narrowed:
        return _TYPE_KINDS.get(tuple(sorted(types)), "")
    if types or len(narrowed) != 1:
        return ""
    (token,) = narrowed
    if token in _TOKEN_KINDS:
        return _TOKEN_KINDS[token]
    if token in _COMPLEMENTS:
        return f"non:{_COMPLEMENTS[token]}"
    if token.startswith(_COLOUR_TOKEN):
        letter = _COLOUR_LETTERS.get(token.removeprefix(_COLOUR_TOKEN), "")
        return f"colour:{letter}" if letter else ""
    head, _, rest = token.partition(":")
    if head == "Cmc":
        op, _, n = rest.partition(":")
        band = f"{_MV_BANDS.get(op, '')}{n}" if op in _MV_BANDS else ""
        return band if band in rows else ""
    return ""


#: The file's last band of mana values, read for a dearer one (HIGH).
_TOP_BAND = "mv_ge6"


def _past_the_bands(token: str) -> bool:
    """Whether ``token`` asks for a mana value above the file's last band."""
    asked = token.removeprefix("Cmc:GE:")
    top = int(_TOP_BAND.removeprefix(_MV_BANDS["GE"]))
    return asked != token and asked.isdigit() and int(asked) > top


def least_kind(types: Iterable[str], narrowed: Iterable[str]) -> str:
    """The rarest measured kind a spell of several must be ("a noncreature spell with
    mana value 3 or greater"): it is cast no oftener than that one. ``""`` where the
    file counts none of them."""
    narrowed = tuple(narrowed)
    named = [kind_of(types, ()), *(kind_of((), (token,)) for token in narrowed)]
    rows = own_cast_rates_input()["yours"]["own"]
    counted = [kind for kind in named if kind.removeprefix("non:") in rows]
    if any(map(_past_the_bands, narrowed)):
        counted.append(_TOP_BAND)
    return min(
        counted,
        key=lambda kind: sum(_series("yours", "own", kind, "mean")),
        default="",
    )


#: The kinds the pooled file counts by the colours of a card's mana cost, where a card
#: with devoid has none (CR 702.114a): its casts and savings by turn at the size of the
#: true count, in the sets that print cards asking for the kind
#: (``how_often.casts_by_set``).
_BY_ITS_COLOURS = frozenset({"colourless", "multicoloured"})


def _series(
    side: str,
    whose: str,
    which: str,
    field: str,
    on: str = "",
    board: Board | None = None,
) -> list[float]:
    """One kind's per-turn series (``mean`` or ``save:<a>``) from the file, pooled
    or, with ``on``, the user on the ``play`` or the ``draw``; a ``non:<kind>``
    as every spell less that kind, turn by turn; a kind by its number of colours at the
    size of the true count (:data:`_BY_ITS_COLOURS`), and with a ``board`` in the asking
    card's own sets every kind at the size of theirs (``how_often.casts_in``)."""
    rows = own_cast_rates_input()[side][whose]

    def read(name: str) -> list[float]:
        node = rows[name][on] if on else rows[name]
        head, _, a = field.partition(":")
        found = list(node["save"][a]) if head == "save" else list(node["mean"])
        asked = how_often.casts_in(board, side, whose, name)
        if asked is None and name in _BY_ITS_COLOURS:
            asked = how_often.casts_by_set()["kinds"][name][side][whose]
        if asked is None:
            return found
        pooled = rows[name]["mean"]
        return [
            one * (true / every if every else 0.0)
            for one, true, every in zip(found, asked, pooled, strict=True)
        ]

    if which.startswith("non:"):
        whole, part = read("all"), read(which.removeprefix("non:"))
        return [w - p for w, p in zip(whole, part, strict=True)]
    return read(which)


def casts_by_turn(
    side: str, whose: str, which: str, board: Board | None = None
) -> list[float]:
    """``side``'s (``yours``, ``theirs``) mean casts of kind ``which`` on turns 1 to 20,
    their ``own`` or the ``other`` player's (:func:`_series`)."""
    return _series(side, whose, which, "mean", board=board)


def _at(series: list[float], turn: int) -> float:
    """A per-turn series at own turn ``turn`` (1-based); past the file's last
    turn, its last (stated: the file holds turns 1..20)."""
    if turn < 1:
        return 0.0
    return series[min(turn, len(series)) - 1]


def own_casts(which: str, turn: int, board: Board | None = None) -> float:
    """Your mean casts of kind ``which`` (a :func:`kind_of` row, ``non:<kind>``
    every spell less it) on your own turn ``turn``, pooled play and draw
    (``yours/own``), measured on limited; past the file's last turn its last. With a
    ``board`` in the asking card's own sets (``Board.sets``), theirs."""
    return _at(_series("yours", "own", which, "mean", board=board), turn)


def casts_on(
    side: str, whose: str, which: str, turn: int, board: Board | None = None
) -> float:
    """``side``'s (``yours``, ``theirs``) mean casts of kind ``which`` on their
    ``own`` turn or the ``other`` player's, by your own turn ``turn``; with a ``board``,
    of a narrowed kind in the asking card's own sets."""
    at = None if which == "all" else board
    return _at(_series(side, whose, which, "mean", board=at), turn)


def their_casts(which: str, turn: int) -> float:
    """One opponent's mean casts of kind ``which`` on their own turn ``turn``, pooled
    play and draw (``theirs/own``), measured on limited; past the file's last turn
    its last. Their casts on your turn (``theirs/other``) are a floor and not read."""
    return _at(_series("theirs", "own", which, "mean"), turn)


def _turns_out(card: dict, board: Board) -> tuple[dict[int, float], dict[int, float]]:
    """The card's own turns out after the one it arrives (``out``) and its
    arrivals (``arrived``) by own turn, through the shared ``impact.use_turns``:
    the arrival turn reads 0 (the measurement's rule), its opponent's turn after
    counts."""
    mv, stays = printed_value(card), stays_as(card)
    out = use_turns(
        "triggered:cast_spell",
        mv,
        board,
        repeatable=True,
        rate=1.0,
        arrival_rate=0.0,
        stays=stays,
    )
    arrived = use_turns(
        "triggered:cast_spell",
        mv,
        board,
        repeatable=True,
        rate=0.0,
        arrival_rate=1.0,
        stays=stays,
    )
    return dict(out), dict(arrived)


def _measured(
    card: dict,
    board: Board,
    side: str,
    which: str,
    field: str,
    window: str,
    *,
    held: Callable[[int], float] = _always,
    spent: Spent | None = None,
) -> float:
    """``side``'s casts (``mean``) or savings (``save:<a>``) of kind ``which`` over
    the card's own turns out: on your own turn t, and on the opponent's turn that
    follows it: their own turn t when you are on the play, t + 1 on the draw
    (report.txt choice 5), weighted by your share of own turns t on the play (the
    file's ``play_share``). YOURS' own turns are ``yours/own``, its opponent's
    turns ``yours/other``; THEIRS' casts on your turn ``theirs/other``, on theirs
    ``theirs/own``. ``window`` keeps only your turns (``own``) or theirs
    (``other``). One opponent turn a round: Commander's other opponents' turns
    are not read (carried). ``held``: how likely, by own turn, that what the change
    waits for is there. With ``spent``, each turn's saving (your turn and the
    opponent's turn after it, which the use share's turn covers) read as mana that had
    a use."""
    mine, after = ("own", "other") if side == "yours" else ("other", "own")
    # spells of any kind are every set's
    at = None if which == "all" else board
    on_yours = _series(side, mine, which, field, board=at)
    on_play = _series(side, after, which, field, "play", at)
    on_draw = _series(side, after, which, field, "draw", at)
    share = list(own_cast_rates_input()["meta"]["play_share"])
    out, arrived = (
        {turn: weight * held(turn) for turn, weight in turns.items()}
        for turns in _turns_out(card, board)
    )
    total = 0.0
    for turn in sorted(set(out) | set(arrived)):
        yours_turn = _at(on_yours, turn) if window != "other" else 0.0
        played = _at(share, turn)
        their_turn = (
            played * _at(on_play, turn) + (1 - played) * _at(on_draw, turn + 1)
            if window != "own"
            else 0.0
        )
        if spent is not None:
            total += out.get(turn, 0.0) * spent(turn, yours_turn + their_turn)
            total += arrived.get(turn, 0.0) * spent(turn, their_turn)
            continue
        total += out.get(turn, 0.0) * (yours_turn + their_turn)
        total += arrived.get(turn, 0.0) * their_turn
    return total


def _board_status(board: Board) -> str:
    """The file's mark for ``board``: limited measured, Brawl and Commander
    carried."""
    return str(own_cast_rates_input()["meta"]["boards"].get(board.name, "carried"))


def _deck_colour_share(deck: list[dict], letter: str) -> float | None:
    """The deck's own share of its spells (its nonland cards) of a colour, each
    card's colours by the shared read (``card_colours``: a double-faced card's
    are its front face's)."""
    spells = [c for c in deck if "Land" not in (c.get("type_line") or "")]
    if not spells:
        return None
    held = [c for c in spells if letter in (card_colours(c) or ())]
    return len(held) / len(spells)


def _measured_part(
    card: dict,
    link: CostLink,
    board: Board,
    side: str,
    deck: list[dict] | None,
    *,
    spent: Spent | None = None,
) -> Part | None:
    """A change's mana on ``side``'s spells, read as measured, or ``None`` where
    its kind is no measured one (a trigger's reading of it then stands for
    YOURS). A reduction saves ``save_a`` (the cap by the spell's generic mana is
    in the measure, CR 118.7a); a raise costs ``a`` times the casts (no ceiling).
    THEIRS is one opponent's, times the board's opponents."""
    which = kind(link)
    if not which:
        return None
    amount = _amount(link)
    if amount is None:
        return Part(status="unsized", why=(COUNTED if link.counts else NO_AMOUNT,))
    if link.coloured_only:
        return Part(status="unsized", why=(COLOURED_ONLY,))
    saves = own_cast_rates_input()["meta"]["saves"]
    a = int(amount)
    reduce = link.direction == "reduce"
    if reduce and a not in saves:
        return Part(status="unsized", why=(ABOVE_FOUR,))
    status = _board_status(board)
    words: list[str] = [MEASURED_CASTS]
    field = f"save:{a}" if reduce else "mean"
    held, held_status, held_word = _condition(card, link, board)
    # the colour stand-in reads your own turns alone (a floor): no opponent turn
    reads_their_turn = True
    if which.startswith("colour:"):
        letter = which.removeprefix("colour:")
        if side == "theirs":
            return Part(status="unsized", why=(NO_OPPOSING_COLOUR,))
        share = _deck_colour_share(deck, letter) if deck is not None else None
        if share is not None and spent is not None:
            # the deck's share of each turn's saving is the mana held that turn
            value = _measured(
                card,
                board,
                side,
                "all",
                field,
                link.turns,
                held=held,
                spent=_scaled(spent, share),
            )
            words.append(DECK_COLOUR)
        elif share is not None:
            value = share * _measured(
                card, board, side, "all", field, link.turns, held=held
            )
            words.append(DECK_COLOUR)
        else:
            value = _colour_stand_in(
                card,
                board,
                letter,
                a,
                reduce=reduce,
                window=link.turns,
                held=held,
                spent=spent,
            )
            words.append(COLOUR_STAND_IN)
            reads_their_turn = False
            if reduce:
                words.append(COLOUR_SAVE_CARRIED)
                status = _weakest((status, "carried"))
    else:
        value = _measured(
            card, board, side, which, field, link.turns, held=held, spent=spent
        )
        if which != "all" and status != "measured":
            words.append(KIND_MIX)
    if (
        side == "yours"
        and reads_their_turn
        and board.opponents > 1
        and link.turns != "own"
    ):
        words.append(ONE_OPPONENT_TURN)
        status = _weakest((status, "carried"))
    if not reduce:
        value *= a
    if held_status:
        status = _weakest((status, held_status))
        words.append(held_word)
    if side == "theirs":
        value *= board.opponents
        words.append(THEIRS_FLOOR)
        if board.opponents > 1:
            words.append(OPPONENTS_CARRIED)
            status = _weakest((status, "carried"))
    return Part(value=value, status=status, why=(f"kind/{which}", *words))


def _colour_stand_in(
    card: dict,
    board: Board,
    letter: str,
    a: int,
    *,
    reduce: bool,
    window: str,
    held: Callable[[int], float],
    spent: Spent | None = None,
) -> float:
    """The no-deck colour stand-in: casts of the colour per own turn in decks of
    it (your own turns only: the stand-in has no other-turn row, a floor); a
    reduction's saving per cast that of every spell (``save_a / mean`` of
    ``all`` on the turn: carried)."""
    if window == "other":
        return 0.0
    stand = own_cast_rates_input()["colour"][letter]
    every = _series("yours", "own", "all", "mean")
    saved = _series("yours", "own", "all", f"save:{a}")
    out, _arrived = _turns_out(card, board)
    total = 0.0
    for turn, whole in out.items():
        weight = whole * held(turn)
        casts = _at(stand, turn)
        per = _at(saved, turn) / _at(every, turn) if reduce and _at(every, turn) else 1
        if spent is not None:
            total += weight * spent(turn, casts * per)
            continue
        total += weight * casts * per
    return total


def _scaled(spent: Spent, share: float) -> Spent:
    """``spent`` of ``share`` of each turn's saving (the deck's share of its spells of
    a colour: the mana held that turn)."""
    return lambda turn, held: spent(turn, share * held)


def _yours(
    card: dict,
    link: CostLink,
    board: Board,
    deck: list[dict] | None = None,
    *,
    spent: Spent | None = None,
) -> Part:
    """A static change's mana on your own spells: measured where its kind is a
    measured one, else as a trigger on them reads them (``_static_value``);
    held unsized where the link cannot place it (:func:`_held`)."""
    held = _held(link)
    if held is not None:
        return held
    found = _measured_part(card, link, board, "yours", deck, spent=spent)
    if found is not None:
        return found
    return _static_value(card, link, board, spent=spent)


def _vehicle(card: dict, link: CostLink) -> GraveyardLink:
    """The one-shot link as the shared use machinery reads a link: its unit's use
    facts (``deaths.unit_use_facts``) and the conservative rule's words."""
    name, _, index = link.unit.rpartition("|")
    facts: dict[str, Any] = {}
    words: list[str] = []
    for tree in trees_for(dict(card)):
        if tree.name == name and index.isdigit() and int(index) < len(tree.units):
            unit = tree.units[int(index)]
            facts = {
                k: v for k, v in unit_use_facts(tree, unit).items() if k in _USE_FIELDS
            }
            if link.delivery == "activated":
                paid = ability_cost(getattr(unit.node, "cost", None))
                facts |= {
                    "mana_in": paid.mana,
                    "tap": paid.tap,
                    "spends_itself": paid.spends_itself,
                }
            words = list(ability_blockers(tree, unit))
    words += list(delivery_blockers(link.delivery, repeatable=link.repeatable))
    if link.conditional:
        words.append(A_CONDITION)
    return GraveyardLink(
        card=link.card,
        rule=link.rule,
        verb=link.verb,
        event="",
        zone_whose="",
        reach="one",
        amount=link.amount,
        what=(),
        narrowed=(),
        to="",
        delivery=link.delivery,
        repeatable=link.repeatable,
        conditional=link.conditional,
        own_condition=link.own_condition,
        cast_elsewhere=link.cast_elsewhere,
        optional=link.optional,
        opponent_decides=link.opponent_decides,
        branch=link.branch,
        ability=link.ability,
        unpriced=tuple(dict.fromkeys(words)),
        own_use=link.own_use,
        **facts,
    )


def _one_shot_value(
    card: dict, link: CostLink, board: Board, *, spent: Spent | None = None
) -> Part:
    """A one-shot reduction at the uses its delivery gives: the next spell's
    amount once a use (at most one matching cast that turn), a reduction that
    lasts the turn at your own turn's matching casts; with ``spent``, each use's
    saving read as mana that had a use on its turn. Where its line has a count
    (``own_counts``), the uses are the count's, with what it holds lifted."""
    link = own_counts.on(card, link, board)
    amount = _amount(link)
    if amount is None:
        return Part(status="unsized", why=(COUNTED if link.counts else NO_AMOUNT,))
    if not placed(link):
        return Part(status="unsized", why=(NO_GROUP,))
    event = casts_event(link)
    if link.lasts == "next_spell":
        event = replace(event, once=True)
    life = cast("LifeLink", _vehicle(card, link))
    read = reading(life, card, board)
    profile = counted_uses(read, card, board)
    used = 0.0
    for turn, count in profile:
        each = how_often.on_turn(event, board, round(turn))[0]
        each *= _each_cast(link, event, amount, round(turn))
        used += count * (each if spent is None else spent(turn, each))
    _past, met = gates.lifted(link, card, board)
    read = replace(read, conditional=read.conditional and _past.conditional)
    return Part(
        value=used * met * chance(read),
        status="stated",
        why=_words(link, event, board),
    )


#: What an ability's own cut counts where it is the card's mana cost: power-up's
#: "Reduce the cost by its mana cost if it entered this turn" (CR 702.193a).
_ITS_MANA_COST = "SelfManaValue"
#: The quick-pass rows of an ability's own cut: a count no file holds is ONE, a bar of
#: several things reads the one condition value once for each.
ABILITY_COUNT_ROW, ABILITY_BAR_ROW = "R2C.G1", "R2C.G3"


def _ability_cut(
    card: dict, link: CostLink, board: Board, *, spent: Spent | None = None
) -> Part:
    """What the card's own ability costs less ("This ability costs {1} less to activate
    for each creature card in your graveyard"): the cut on each turn it is used, at the
    ability's own count (``own_counts``; high, for some of those uses came of the lower
    price and are in the ability's own number), else at the uses its printed mana gives
    (low: the cheaper ability is used more). A cut by the card's own mana cost on the
    turn it entered: its cost, on the casts whose lands pay card and ability on that
    turn, at the counted share of the ability's uses that were made on it
    (``own_counts.Use.as_it_came``), else on no more casts than the ability was used at
    all, that turn or later (high).
    With ``spent``, that saving as mana that had a use."""
    word = _abilities_word(link)
    if word:
        return Part(status="unsized", why=(word,))
    # (what the count of its uses holds is no condition of the cut)
    counted = own_counts.on(card, link, board).own_use
    used_so = replace(link, conditional=False, own_use=counted)
    unit = cast("LifeLink", _vehicle(card, used_so))
    if link.counts == _ITS_MANA_COST:
        from mtg_utils._analysis.links.ways import lands_at_least

        asked = float(unit.mana_in or 0)
        profile = tuple(
            (turn, share * lands_at_least(asked, board, turn))
            for turn, share in cast_turns(printed_value(card), board, stays_as(card))
        )
        profile = _as_it_came(counted, profile) or own_counts.at_most(unit, profile)
        cut, status = (lambda _turn: printed_value(card)), "stated"
    else:
        profile = counted_uses(reading(unit, card, board), card, board)
        cut, status = _cut_a_use(card, link, board)
    value = sum(
        count * (cut(turn) if spent is None else spent(turn, cut(turn)))
        for turn, count in profile
    )
    return Part(value=value, status=status)


def _as_it_came(counted: own_counts.Use | None, profile: Profile) -> Profile:
    """``profile``, the casts whose lands pay card and ability on one turn, at the
    counted uses made on the turn the card came; empty where nobody counted them."""
    paid = sum(count for _turn, count in profile)
    if counted is None or counted.as_it_came is None or not paid:
        return ()
    scale = sum(counted.uses) * counted.as_it_came / paid
    return tuple((turn, count * scale) for turn, count in profile)


def _cut_a_use(
    card: dict, link: CostLink, board: Board
) -> tuple[Callable[[int], float], str]:
    """The mana an ability's own cut takes off one use, by turn, and how it stands: a
    count at the board's, ONE where no file holds it; a fixed cut at the counted chance
    of what it waits for (``gates.by_turn``), else at the one condition value, once for
    each thing its bar asks."""
    amount = float(link.amount or 0)
    if link.board_count:
        return (
            lambda turn: amount * own_count(link.board_count, board, turn, card)
        ), "stated"
    if link.amount_kind == "counted":
        return (lambda _turn: amount * qp.factor(qp.row(ABILITY_COUNT_ROW))), qp.QUICK
    past, there = gates.by_turn(link, card, board)
    if link.conditional and not past.conditional:
        return (lambda turn: amount * there(turn)), qp.QUICK
    several = max([1, *(n for _name, n in link.condition_reads)])
    held = qp.factor(qp.row(ABILITY_BAR_ROW)) ** several if link.conditional else 1.0
    return (lambda _turn: amount * held), qp.QUICK


def _own_arrival(link: CostLink) -> Part:
    """The card's own discount or pay-instead keyword: no mana here, the arrival
    it changes named by where it is read."""
    from mtg_utils._analysis.links.ways import link_cut

    if link_cut(link) is not None and (
        link.verb in _CURVE_CAP_KEYWORDS or link.direction == "pay_instead"
    ):
        why = EARLIER_CAST
    elif link.direction == "pay_instead":
        why = PAYS_INSTEAD_CURVE_CAP
    elif link.verb in _CURVE_CAP_KEYWORDS:
        why = OWN_ARRIVAL_CURVE_CAP
    elif link.verb in OTHER_COSTS:
        why = other_cost_word(link)
    elif link.self_read.startswith("count:") and link.counts.startswith(
        "ObjectCount:any:Creature"
    ):
        read = link_cut(link) is not None
        why = EARLIER_CAST if read else OWN_ARRIVAL_CAST_TURN
    elif link.self_read.startswith(("count:", "sum:")):
        read = link_cut(link) is not None
        why = EARLIER_CAST if read else OWN_ARRIVAL_COMMANDER
    elif (
        link.direction == "raise"
        and link.narrowed == (_TARGETS,)
        and link.target_kind != TYPE_TARGET
    ):
        why = OWN_RAISE_TARGET
    else:
        why = OWN_ARRIVAL_UNPRICED
    return Part(status="unsized", why=(why,))


def _admitted(link: CostLink) -> CostLink:
    """The own cut as the quick pass reads a condition: its condition's
    signature in place of the top tag the link keeps."""
    return replace(link, condition=link.condition_leaf)


def _held_for(link: CostLink) -> bool:
    """Whether the own cut is held for a condition: a typed one, whose turn it is
    ("during your turn"), or a spell cast before it this turn."""
    return link.conditional or bool(link.turns) or NTH_SPELL in link.narrowed


def other_cost_saved(link: CostLink) -> float:
    """The mana ONE cast at a keyword's other cost saves (decision 155): the printed
    mana value less the other cost's, less the mana that casts a returned creature
    again (sneak, CR 702.190a), never below 0."""
    saved = float(link.amount or 0)
    if link.spends == "returned":
        saved -= cheaper_casts_input()["returned"]["mana_value"]
    return max(0.0, saved)


def other_cost_word(link: CostLink) -> str:
    """The word of a cast at another cost: ``""`` where its number reads it."""
    if link.verb not in cheaper_casts_input()["keyword"]:
        return OWN_ARRIVAL_UNPRICED
    if link.amount is None:
        return NO_AMOUNT
    return "" if other_cost_saved(link) else NOT_CHEAPER


def _paid_share(link: CostLink) -> tuple[float, Mapping[str, Any] | None]:
    """The counted share of casts paid the cheaper way, by the link's keyword or its
    target's kind, and the row that reads it; 1 with no row for any other cut."""
    data = cheaper_casts_input()
    if link.verb in OTHER_COSTS:
        row = qp.row_for("cost", AT_THE_SHARE, _admitted(link))
        return data["keyword"][link.verb]["share"], row
    if link.target_kind:
        row = qp.row_for("cost", OWN_CUT_TARGET, _admitted(link))
        return data["target"][link.target_kind]["share"], row
    return 1.0, None


def deck_count(count: str, turn: int, board: Board | None = None) -> float | None:
    """A count of the average deck's play on own turn ``turn``
    (``cost_changes._deck_count``; G434 (7): strength is the average deck's worth),
    ``None`` for any other: your graveyard's creature cards at the turn's start
    (``data/graveyard_supply.json``); its instant and sorcery cards, as many as you
    cast on the turns before (each goes there as it resolves, CR 608.2n;
    ``data/own_cast_rates.json``, both players' turns); the one card your draw step
    gives (CR 504.1), extra draws unread. Limited's, carried to the other boards."""
    if count == GRAVEYARD_CREATURES:
        rows = graveyard_supply_input()["supply"]["yours"]["start"]
        return float(rows[str(min(turn, len(rows)))]["mean"])
    if count == GRAVEYARD_SPELLS:
        return sum(
            _at(_series("yours", whose, "instant_sorcery", "mean", board=board), before)
            for before in range(1, turn)
            for whose in ("own", "other")
        )
    return 1.0 if count == DRAWN else None


def own_count(count: str, board: Board, turn: int, card: dict) -> float:
    """A cut's count on the cast turn: the average deck's play
    (:func:`deck_count`), else the board's own (``mana_impact.count_on``)."""
    found = deck_count(count, turn, board)
    if count.startswith((how_many.NEW, having.YOURS)):
        spread = how_many.levels_of(count, card, board, turn, out=False, itself=False)
        found = sum(n * share for n, share in spread)
    if found is not None:
        return found
    name = "attackers" if count == ATTACKING else count
    return count_on(name, board, turn, card)


#: The quick-pass row of a fixed cut whose condition no other row takes.
_STATE_ROW = "WW.7"


def _out_cut_word(link: CostLink, arrival: str) -> str:
    """The word of a cut whose condition the quick pass's lifted row leaves out."""
    word = qp.out_word("cost", arrival, _admitted(link))
    if word != arrival:
        return word
    if any(name == COND_OPPONENT for name, _n in link.condition_reads):
        return OWN_CUT_OPPONENT
    return OWN_CUT_OUT


def _state_read(link: CostLink) -> bool:
    """Whether row WW.7 reads a fixed cut's condition: an opponent's state, or a high
    threshold of yours."""
    if any(name == "life_at_most" for name, _n in link.condition_reads):
        # your life at 5 or less is no .7: at its count, or not at all (G709.6)
        return link.state is not None and link.amount_kind == "fixed"
    read = (OWN_CUT_OPPONENT, qp.HIGH_THRESHOLD)
    word = _out_cut_word(link, OWN_ARRIVAL_UNPRICED)
    return link.amount_kind == "fixed" and word in read


def _their_state(link: CostLink, board: Board, turn: int) -> float | None:
    """The counted chance on own turn ``turn`` that an opponent has what the cut asks
    (:attr:`CostLink.state`): creatures by ``Board.their_spread``; a multicolored
    creature, and cards drawn this turn, by your own counts (symmetry); a second spell
    by its own row; or that your life is at most so much (``having.life_at_most``).
    ``None`` where nothing counts it."""
    if link.state is None:
        return None
    what, least = link.state
    if what == YOUR_LIFE:
        # off limited 0, the number's own answer (LOW: twice the life at the start)
        return having.life_at_most(least, board, turn) or 0.0
    if what == THEIR_CREATURES:
        spread = board.their_spread[min(turn, len(board.their_spread) - 1)]
        return sum(spread[least:])
    if what == THEIR_MULTICOLOURED:
        key = "Creature & ColorCount:GE:2"
        return having.chance(key, least, board, turn, out=False, itself=False)
    if what == THEIR_DRAWS:
        drawn = how_many.levels(how_many.DRAWN, board, turn, out=False, itself=False)
        return None if drawn is None else sum(p for n, p in drawn if n >= least)
    from mtg_utils._analysis.links.boost_impact import event_rates
    from mtg_utils._analysis.links.boosts import _SECOND

    if least > _SECOND:
        return None  # a third spell of a turn: no row

    share = event_rates()["events"]["second_spell"]["own"]["share"]
    return float(share[min(turn, len(share)) - 1])


def _state_factor(
    link: CostLink, board: Board, turns: Iterable[tuple[int, float]]
) -> float:
    """The counted chance of an opponent's state over the turns the card is cast
    (:func:`_their_state`), else the one condition value, once more where a high
    threshold is asked."""
    counted = [(share, _their_state(link, board, turn)) for turn, share in turns]
    cast_at_all = sum(share for share, _chance in counted)
    if cast_at_all and all(chance is not None for _share, chance in counted):
        return sum(share * (chance or 0) for share, chance in counted) / cast_at_all
    value = qp.factor(qp.row(_STATE_ROW))
    high = _out_cut_word(link, OWN_ARRIVAL_UNPRICED) == qp.HIGH_THRESHOLD
    return value * value if high else value


def own_cut_word(link: CostLink) -> str:
    """The word of the card's own cut, read off its facts: ``""`` for an
    UNPRICED cut the quick pass reads (:func:`own_cut`), else why it is unsized
    (the module's ``OWN_CUT_*`` words), or the arrival word of any other own
    link (:func:`_own_arrival`)."""
    arrival = _own_arrival(link).why[0]
    if (
        arrival != OWN_ARRIVAL_UNPRICED
        or link.verb != "ModifyCost"
        or link.direction != "reduce"
    ):
        return arrival
    tags = qp.condition_tags(_admitted(link))
    if _PAID in tags:
        return OWN_CUT_PAID
    if _CAST_AS in tags:
        return OWN_CUT_SECOND_CAST
    if any(t.split(":")[0] == _TARGETS for t in link.narrowed):
        if link.target_kind not in cheaper_casts_input()["target"]:
            return OWN_CUT_TARGET
        return NO_AMOUNT if _amount(link) is None else ""
    if link.amount_kind == "fixed":
        if _amount(link) is None:
            return NO_AMOUNT
        if not _held_for(link):
            return ""
    elif not link.board_count or link.amount is None:
        return OWN_CUT_COUNT
    if _is_counted(link):
        return ""
    if _held_for(link) and qp.row_for("cost", arrival, _admitted(link)) is None:
        return "" if _state_read(link) else _out_cut_word(link, arrival)
    return ""


def _is_counted(link: CostLink) -> bool:
    """Whether a file counts how likely what the card's own cut asks is."""
    if link.asks is None:
        return False
    kind, least, _others = link.asks
    gate = gates.Gate(kind, least, when=gates.AS_CAST)
    return gates.when(gate, 0.0, LIMITED, "") is not None


def _as_cast(card: dict, link: CostLink, board: Board) -> gates.When | None:
    """The chance by own turn that what the card's OWN cut waits for is there as the
    spell is cast (its cost is fixed then, CR 601.2f), the card still in its player's
    hand; ``None`` where no file answers all of it. A thing given up this turn: the
    counted share of the asking card's own casts that were paid the cheaper way
    (``cheaper_casts.json``' ``asked``). Else the one reader's (``gates.by_turn``), what
    the asking cards' casts found where they are counted (void) and the average deck's
    turn where they are not. NOT READ, of a player who WAITS for the cut: they hold a
    delirium spell for the fourth card type and cast a cheaper one after a second draw,
    so of the casts more are cheaper than of the turns (LOW for a removal spell held
    until it is cheap), and the casts it moves to later turns are read on their old
    ones."""
    if link.asks is not None:
        paid = cheaper_casts_input()["asked"].get(link.asks[0])
        if paid is not None and link.asks[1] == 1:
            return lambda _turn: paid["share"]
    if not link.conditional:
        return None
    past, there = gates.by_turn(replace(link, delivery="spell"), card, board)
    return None if past.conditional else there


def _generic(card: dict) -> float:
    """The generic mana of the card's own printed cost, the most a generic cut
    saves (CR 118.7a (and 601.2f)): its mana value less the symbols a generic
    reduction never removes (``commander_cost.colored_pips``)."""
    from mtg_utils.commander_cost import colored_pips

    faces = card.get("card_faces") or ()
    cost = card.get("mana_cost") or (faces[0].get("mana_cost") if faces else "")
    return max(0.0, printed_value(card) - colored_pips(str(cost or "").split("//")[0]))


def own_cut(
    card: dict, link: CostLink, board: Board, *, spent: Spent | None = None
) -> Part:
    """An UNPRICED cut of the card's own spell (G259, QUICK PASS): the mana it
    saves on the card's ONE cast, per seen copy (a cast happens once; the cut is
    never read per turn): the cut (its generic mana at most the card's own
    generic mana, CR 118.7a (and 601.2f), and its coloured symbols) times the
    share of seen copies cast on each own turn (``impact.cast_turns``, the board's
    arrival at the printed mana value); a cut by a count reads the count on that turn
    (``mana_impact.count_on``); a cut held for a condition a file counts, that chance
    on the turn (:func:`_as_cast`), and any other the quick pass admits its row's
    factor, the one condition value. Unsized with its word
    (:func:`own_cut_word`) otherwise. With ``spent``, the cast turn's saving read as
    mana that had a use on that turn."""
    from mtg_utils._analysis.links import ways

    word = own_cut_word(link)
    if word:
        return Part(status="unsized", why=(word,))
    cap = _generic(card)
    shards = len(link.shards)
    if isinstance(board.arrival, Again):
        if link.amount_kind == "other_cost":
            # one alternative cost a cast (CR 118.9a): the second cast has its own
            return Part(status="unsized", why=(OWN_CUT_SECOND_CAST,))
        # a SECOND cast: its own generic mana and coloured symbols, never the
        # first cast's (CR 118.7a); cast without paying its mana cost (rebound,
        # CR 702.88a) or for {0} there is none, and a cut of nothing saves nothing
        # (CR 601.2f)
        second = second_cast(card, printed_value(card))
        pips = second.pips if second is not None else 0
        cap = max(0.0, board.arrival.cost - pips)
        shards = min(shards, pips)
        if not board.arrival.cost:
            return Part(status="unsized", why=(OWN_CUT_FREE_SECOND,))
    turns = cast_turns(printed_value(card), board, stays_as(card))
    asked = _as_cast(card, link, board)
    if asked is not None:
        turns = tuple((t, w * asked(t)) for t, w in turns)
    each = float(link.amount or 0)
    counted = link.amount_kind not in ("fixed", "other_cost")
    if not counted:
        # another cost replaces the whole printed one: no cap at its generic mana
        other = link.amount_kind == "other_cost"
        once = other_cost_saved(link) if other else min(each, cap) + shards
        if spent is not None:
            value = sum(share * spent(turn, once) for turn, share in turns)
        else:
            value = once * sum(share for _turn, share in turns)
        why: tuple[str, ...] = (OWN_CUT_ONCE,)
    else:
        read = spent if spent is not None else _held_in_full
        early = ways.is_read(board.arrival) and not isinstance(board.arrival, Again)
        value = sum(
            share
            * ways.printed_mana(board.arrival, board, turn)
            * read(
                turn, min(each * own_count(link.board_count, board, turn, card), cap)
            )
            for turn, share in turns
        )
        why = (OWN_CUT_ONCE, OWN_CUT_COUNTED, *((OWN_CUT_LEFT,) if early else ()))
    if counted:
        # the counted cut's own row: the board count, capped, factor 1
        value *= qp.factor(qp.row(COUNTED_ROW))
    share, by_share = _paid_share(link)
    if by_share is not None:
        value *= share
        why = (*why, AT_THE_SHARE, *((LESS_RETURNED,) if link.spends else ()))
    if asked is not None:
        part = Part(value=value, status=QUICK, why=(*why, ASKED_COUNTED))
        return qp.marked(part, qp.row(ASKED_ROW))
    if _held_for(link):
        row = qp.row_for("cost", OWN_ARRIVAL_UNPRICED, _admitted(link))
        why = (*why, CONDITION_VALUE if link.state is None else ASKED_COUNTED)
        if row is None:
            part = Part(value * _state_factor(link, board, turns), QUICK, why)
            return qp.marked(part, qp.row(_STATE_ROW))
        value *= qp.factor(row)
    elif link.amount_kind == "fixed" and by_share is None:
        # a fixed cut is always held for something: a condition the tree dropped
        part = Part(
            value * qp.factor(qp.row(_STATE_ROW)), QUICK, (*why, CONDITION_VALUE)
        )
        return qp.marked(part, qp.row(_STATE_ROW))
    part = Part(value=value, status=QUICK, why=why)
    return qp.marked(part, by_share or qp.row(COUNTED_ROW if counted else FIXED_ROW))


def _by_count(
    card: dict, link: CostLink, board: Board, read: Callable[[CostLink], Part]
) -> Part:
    """A cut of your spells by a count: ``read`` on the fixed cut of each level the
    count stands at while the card is out (:mod:`counted_cuts`)."""
    parts = [
        (share, read(counted_cuts.at(link, level)))
        for level, share in counted_cuts.levels(card, link, board).items()
        if level
    ]
    unread = [part for _share, part in parts if part.status == "unsized"]
    if unread:
        return unread[0]
    words = dict.fromkeys(word for _share, part in parts for word in part.why)
    value = sum(share * part.value for share, part in parts)
    return qp.marked(
        Part(value, QUICK, (*words, counted_cuts.ROW)), qp.row(counted_cuts.ROW)
    )


def _held_in_full(_turn: int, held: float) -> float:
    """The gross reading: every mana saved counted."""
    return held


def _with_a_use(gross: Part, read: Callable[[Spent], Part], board: Board) -> Part:
    """``gross``'s saving in mana that had a use (the owner's decision 114): ``read``
    again with each own turn's saving held as that many extra mana that turn, read at
    made mana's use share (``mana_use.saved_share``, the table the rocks read, through
    its walk); its status the worst of the gross's, stated (the share borrowed from
    made mana) and the share's own marks (measured on limited, carried elsewhere). A
    part the gross leaves at 0 is the gross's."""
    if not gross.value:
        return gross
    # mana_use imports this module: read it at call time
    from mtg_utils._analysis.links import mana_use as mu

    shares = mu.saved_share(board)
    got = read(shares.spent)
    words = (*got.why, SAVED_AT_USE, *((mu.FOURTH,) if shares.beyond else ()))
    return Part(
        value=got.value,
        status=_weakest((got.status, "stated", *shares.statuses)),
        why=tuple(dict.fromkeys(words)),
    )


def _deck_abilities(link: CostLink, deck: Iterable[dict] | None) -> str:
    """How many deck cards hold an ability a reducer touches (a fact the part
    names; no mana is read from it)."""
    if deck is None:
        return ""
    head, _, named = link.what.partition(":")
    keyword = named if head == "ability" else ""
    count = 0
    for card in deck:
        if keyword:
            held = {str(k).lower() for k in card.get("keywords") or ()}
            count += keyword.lower() in held
            continue
        types = set((card.get("type_line") or "").split("—")[0].split())
        if link.types and not types & set(link.types):
            continue
        count += any(
            unit.origin == "ability"
            and unit.kind == "Activated"
            and getattr(unit.node, "is_mana_ability", None) is not True
            for tree in trees_for(dict(card))
            for unit in tree.units
        )
    return f"deck cards holding a touched ability: {count}"


def _sum(parts: list[Part]) -> Part:
    if not parts:
        return Part()
    return Part(
        value=sum(p.value for p in parts),
        status=_weakest(p.status for p in parts),
        why=tuple(dict.fromkeys(w for p in parts for w in p.why)),
    )


def _face(link: CostLink) -> str:
    return link.unit.rpartition("|")[0] or link.card


def mana_saved(
    card: dict, board: Board, deck: Iterable[dict] | None = None
) -> ManaSaved:
    """The mana ``card``'s cost changes are worth to its controller over a game on
    ``board``, per seen copy, by part (:class:`ManaSaved`); each face's links
    added, the best face taken by YOURS. ``deck`` names the cards whose
    abilities an ability reducer could touch (counted, not sized)."""
    from mtg_utils._analysis.links.ways import as_cast

    deck = list(deck) if deck is not None else None
    board = as_cast(card, board)
    faces: dict[str, dict[str, list[Part]]] = {}
    for link in card_cost_links(card):
        parts = faces.setdefault(_face(link), {})
        for name, part in _link_parts(card, link, board, deck):
            parts.setdefault(name, []).append(part)
    if not faces:
        return ManaSaved()
    best = max(faces.values(), key=lambda f: _sum(f.get("yours", [])).value)
    return ManaSaved(**{name: _sum(found) for name, found in best.items()})


def _abilities_word(link: CostLink) -> str:
    """The word of a change to what abilities cost, by whose they are and which
    way it goes."""
    if link.what == _OWN_ABILITY:
        if link.of_its_turning:
            return OWN_TURNING_CUT
        sized = link.direction == "reduce" and link.amount is not None
        return "" if sized else ABILITIES_UNREAD
    if link.direction == "raise":
        return ABILITIES_TAXED
    return ABILITIES_CUT if link.whose == "yours" else ABILITIES_UNREAD


def _free_word(link: CostLink) -> str:
    """The word of a free cast the number cannot size, ``""`` for one it can."""
    if link.from_zone in (cc.ITSELF, cc.OTHER_FACE):
        return OWN_OTHER_FACE if link.from_zone == cc.OTHER_FACE else OWN_CAST
    return OPEN_BOUND if link.open_bound and not link.bound_at[0] else ""


def _free_uses(card: dict, link: CostLink) -> list[DrawLink]:
    """The card's counted draw links that say how often ``link`` casts: the free
    cast its own ability unit makes, or for a card set aside earlier the
    hideaway's (CR 702.75a). A find that only fetches the card is none: how
    often it is then cast is not on it."""
    from mtg_utils._analysis.links import draw_impact as di

    found = [one for one in di.counted_links(card) if one.card == link.card]
    direct = [
        one
        for one in found
        if one.free and (one.unit == link.unit if link.unit else one.verb == link.verb)
    ]
    if direct or link.from_zone != "Exile":
        return direct
    return [one for one in found if one.verb == HIDEAWAY]


def figured_links(card: dict) -> tuple[CostLink, ...]:
    """The cost links the registry builds: every one, but of the free casts only
    those a figure can come of and those with a bound nothing answers, which say that
    word. One with no use count, a card of your hand among them, stays off the line, so
    that who read the line before still does (its word is the meter's own, silent)."""
    return tuple(
        link
        for link in card_cost_links(card)
        if link.what != cc.FREE_CAST
        or (_free_word(link) == OPEN_BOUND and link.from_zone != "Hand")
        or (not _free_word(link) and _free_uses(card, link))
    )


def _mean_saved_on(
    link: CostLink, one: DrawLink, card: dict, board: Board, turn: int
) -> float | None:
    """:func:`_mean_saved` of a cast on own turn ``turn``: at a bound no printed number
    says, the two levels around what it comes to that turn (``how_many.bound_of``);
    ``None`` where nobody answers it."""
    from mtg_utils._analysis.links.body_presence import split_levels

    key, less = link.bound_at
    if not key:
        return _mean_saved(link)
    most = how_many.bound_of(key, one, card, board, turn)
    if most is None:
        return None
    if math.isinf(most):
        return _mean_saved(link)
    return sum(
        share * _mean_saved(replace(link, most=at))
        for at, share in split_levels(max(0.0, most - less))
    )


def _mean_saved(link: CostLink) -> float:
    """The mean mana value of the nonland cards limited's decks play that the cast
    may take (``data/card_kinds.json``: limited's composition, carried on the other
    boards)."""
    kinds = set(link.types)

    def takes(held: frozenset[str], value: int) -> bool:
        if link.most is not None and value > link.most:
            return False
        if kinds and kinds <= _SPELLS:
            return bool(held & kinds)
        if "Permanent" in kinds:
            return not held & _SPELLS
        return True

    return ck.mean_value(takes)


def _free_cast(card: dict, link: CostLink, board: Board) -> list[tuple[str, Part]]:
    """The mana a free cast saves (CR 118.9, 701.57a, 702.85a): the mean mana value
    of what it may take, times the uses the card's own draw link reads (never
    counted again), and that saving as mana that had a use. The card is the draw
    family's; the mana is this one's. Quick pass, HIGH: a counterspell or a trick
    found is not always cast, and the card may go to the hand instead."""
    from mtg_utils._analysis.links import draw_impact as di
    from mtg_utils._analysis.links import effect_events_impact as ei
    from mtg_utils._analysis.links import mana_use as mu

    row = qp.row(FREE_CAST_ROW)
    word = _free_word(link)
    found = [] if word else _free_uses(card, link)
    if not word and not found:
        word = NO_USES
    means = {
        turn: _mean_saved_on(link, one, card, board, turn)
        for one in found
        for turn, _q in di.card_use_turns(one, card, board)
    }
    if None in means.values():
        word = OPEN_BOUND
    if word:
        part = Part(status="unsized", why=(word,))
        return [("yours", part), (USED["yours"], part)]
    shares = mu.saved_share(board)
    cards = 0.0
    casts: list[tuple[int, float]] = []
    later = 0
    for one in found:
        share = di.cast_share(one)
        got = share * di.link_draws(one, card, board).gained
        if one.unsorted_top and one.play_mode != "cast":
            # a land played this way is a card, and no mana saved (CR 305.9); a
            # "cast" one the draw number has already left the lands out of
            got *= di.spell_share()
        cards += got
        # the draw number's own turns of the link, holding the cards it reads
        turns = di.card_use_turns(one, card, board)
        total = sum(q for _turn, q in turns)
        casts += ((t, q * got / total) for t, q in turns if total)
        # a plotted card is cast on a later turn (CR 702.170d)
        later = max(later, one.window == "later")
    # a card set aside is played by the permanent's other ability alone: where that
    # play is counted, and comes less often than the cards do, its count and turns
    if any(one.verb == HIDEAWAY for one in found):
        played = ei.played_turns(card, link.unit, board)
        count = sum(q for _turn, q in played)
        if 0 < count < cards:
            cards, casts = count, list(played)
    on = {turn: means.get(turn) or _mean_saved(link) for turn, _q in casts}
    whole = sum(q * on[turn] for turn, q in casts)
    held = sum(q * shares.spent(turn + later, on[turn]) for turn, q in casts)
    counted = sum(q for _turn, q in casts)
    mean = whole / counted if counted else _mean_saved(link)
    gross = qp.factor(row) * cards * mean
    words = (row["id"], FREE_CAST)
    if _board_status(board) == "carried":
        words = (*words, FREE_CAST_CARRIED)
    saved = qp.marked(Part(gross, "stated", words), row) if gross else Part()
    used_up = (
        Part(
            gross * held / whole if whole else 0.0,
            _weakest((saved.status, *shares.statuses)),
            (*words, SAVED_AT_USE),
        )
        if gross
        else Part()
    )
    return [("yours", saved), (USED["yours"], used_up)]


def link_status(link: CostLink) -> str:
    """The word a link's number gives where it sizes the link at 0, read off the
    link's facts alone (as ``life_impact.link_status``): its own arrival and where
    that arrival is read; an ability's cost; an opponent's part; a counted amount;
    a narrowing no count of your casts places; ``""`` for a link the number sizes."""
    if link.what == cc.FREE_CAST:
        return _free_word(link) or NO_USES
    if link.what == "itself":
        return own_cut_word(link)
    if link.what.startswith(_ABILITIES):
        return _abilities_word(link)
    if link.direction == "minimum":
        return MINIMUM
    if link.direction == "reduce" and link.whose not in ("yours", "each"):
        return "" if _saves_them_at_it(link) else NO_GROUP
    if counted_cuts.is_free(link):
        link = counted_cuts.freed(link)
    if counted_cuts.is_read(link):
        link = counted_cuts.at(link, 1)
    if _amount(link) is None:
        return COUNTED if link.counts else NO_AMOUNT
    if link.coloured_only:
        return COLOURED_ONLY
    which = kind(link)
    held = _held(link)
    if held is not None:
        return held.why[0]
    if (
        taxes_opponents(link)
        and not taxes_you(link)
        and not (link.symmetric and link.what.startswith(_OTHERS))
    ):
        # the opponents' part alone: sized where their casts of its kind are read
        if which.startswith("colour:"):
            return NO_OPPOSING_COLOUR
        return "" if which else NO_OPPOSING_CASTS
    if (
        which
        and link.direction == "reduce"
        and int(_amount(link) or 0) not in own_cast_rates_input()["meta"]["saves"]
    ):
        return ABOVE_FOUR
    if not which and not placed(link):
        return NO_GROUP
    return ""


def link_parts(
    card: dict, link: CostLink, board: Board, deck: Iterable[dict] | None = None
) -> list[tuple[str, Part]]:
    """One link's parts (:class:`ManaSaved`'s names) and their values on
    ``board``: the per-link reading :func:`mana_saved` adds up, and the coverage
    rows read."""
    return _link_parts(card, link, board, list(deck) if deck is not None else None)


def _theirs(card: dict, link: CostLink, board: Board) -> Part:
    """The opponents' part of a change: their casts of its kind (measured), times
    the board's opponents; unsized where its kind is no measured one or no
    opposing cast rate reads it."""
    if link.direction == "minimum":
        return Part(status="unsized", why=(MINIMUM,))
    held = _held(link)
    if held is not None:
        return held
    found = _measured_part(card, link, board, "theirs", None)
    if found is None:
        return Part(status="unsized", why=(NO_OPPOSING_CASTS,))
    return found


def _negated(part: Part) -> Part:
    return Part(-part.value, part.status, part.why)


def _held(link: CostLink) -> Part | None:
    """A change the link cannot place, held unsized on every part (yours, the
    opponents', a reduction or a tax): the card names a card and the link holds
    no name narrowing (the change is likely on the named card's spells), the
    card is an Aura on a player (the change falls on the enchanted player), or
    the change is a static line of an instant or sorcery (it works while the
    spell is on the stack, CR 113.6, so no stay reads it)."""
    if link.on_a_spell and link.lasts not in ("next_spell", "this_turn"):
        return Part(status="unsized", why=(ON_A_SPELL,))
    if link.on_a_player:
        return Part(status="unsized", why=(ON_A_PLAYER,))
    if link.names_a_card and not any("Name" in t for t in link.narrowed):
        return Part(status="unsized", why=(NAMED_CARD,))
    return None


def _link_parts(
    card: dict, link: CostLink, board: Board, deck: list[dict] | None
) -> list[tuple[str, Part]]:
    """Which parts one link adds to."""
    if link.what == cc.FREE_CAST:
        return _free_cast(card, link, board)
    if counted_cuts.is_free(link):
        row = qp.row(counted_cuts.FREE_ROW)
        return [
            (
                name,
                qp.marked(replace(part, why=(*part.why, row["id"])), row)
                if part.value
                else part,
            )
            for name, part in _link_parts(card, counted_cuts.freed(link), board, deck)
        ]
    if link.what == "itself":
        # the card's own spell, cheaper or dearer (a discount, strive) or paid
        # another way (convoke, delve, improvise): when it arrives; an unpriced
        # cut of it, the mana its one cast saves (quick pass), and that saving as
        # mana that had a use (decision 114)
        cut = own_cut(card, link, board)
        return [
            ("own_arrival", cut),
            (
                USED["own_arrival"],
                _with_a_use(
                    cut, lambda spent: own_cut(card, link, board, spent=spent), board
                ),
            ),
        ]
    if link.what == _OWN_ABILITY:
        cut = _ability_cut(card, link, board)
        used = _with_a_use(
            cut, lambda spent: _ability_cut(card, link, board, spent=spent), board
        )
        return [("abilities", cut), (USED["abilities"], used)]
    if link.what.startswith(_ABILITIES):
        fact = _deck_abilities(link, deck)
        return [
            (
                "abilities",
                Part(
                    status="unsized",
                    why=(_abilities_word(link), *([fact] if fact else ())),
                ),
            )
        ]
    one_shot = link.lasts in ("next_spell", "this_turn")
    if reduces_your_costs(link) or (
        link.direction == "reduce" and link.whose == "yours" and one_shot
    ):

        def fixed(one: CostLink, spent: Spent | None) -> Part:
            if one_shot:
                return _one_shot_value(card, one, board, spent=spent)
            return _yours(card, one, board, deck, spent=spent)

        def yours(spent: Spent | None = None) -> Part:
            if not counted_cuts.is_read(link):
                return fixed(link, spent)
            return _by_count(card, link, board, lambda one: fixed(one, spent))

        value = yours()
        return [("yours", value), (USED["yours"], _with_a_use(value, yours, board))]
    if reduces_everyones_costs(link):
        # the opponents' saving is their own part, negative to you, never
        # netted against yours (the amendment's odd offer 3)
        mine = _yours(card, link, board, deck)
        return [
            ("yours", mine),
            (
                USED["yours"],
                _with_a_use(
                    mine,
                    lambda spent: _yours(card, link, board, deck, spent=spent),
                    board,
                ),
            ),
            ("theirs", _negated(_theirs(card, link, board))),
        ]
    if taxes_you(link):
        return [("tax_yours", _held(link) or _tax_on_you(card, link, board, deck))]
    if taxes_opponents(link):
        theirs = ("tax_theirs", _theirs(card, link, board))
        if link.symmetric and link.what.startswith(_OTHERS):
            # a tax on every player's spells costs you too: your own matching
            # casts, as a tax on you alone (the coordinator's G188), the
            # opponents' share apart
            mine = _held(link) or _tax_on_you(card, link, board, deck)
            return [("tax_yours", mine), theirs]
        return [theirs]
    if _saves_them_at_it(link):
        # what they save on the spells aimed at it is your cost, a part of its own
        return [("theirs", _negated(_saved_at_it(card, link, board)))]
    unplaced = Part(status="unsized", why=(NO_GROUP,))
    return [("yours", unplaced), (USED["yours"], unplaced)]


__all__ = [
    "ABILITIES_UNREAD",
    "ABOVE_FOUR",
    "AIMED_AT_IT",
    "AT_THE_SHARE",
    "AVERAGE_DECK",
    "CEILING",
    "COLOURED_ONLY",
    "COLOUR_SAVE_CARRIED",
    "COLOUR_STAND_IN",
    "CONDITION_VALUE",
    "COUNTED",
    "COUNTED_ROW",
    "DECK_COLOUR",
    "EARLIER_CAST",
    "FIXED_ROW",
    "KIND_MIX",
    "LESS_RETURNED",
    "MEASURED_CASTS",
    "MINIMUM",
    "NAMED_CARD",
    "NOT_CHEAPER",
    "NO_GROUP",
    "NO_OPPOSING_CASTS",
    "NO_OPPOSING_COLOUR",
    "ONE_OPPONENT_TURN",
    "ON_A_PLAYER",
    "ON_A_SPELL",
    "OPPONENTS_CARRIED",
    "OWN_ARRIVAL_CAST_TURN",
    "OWN_ARRIVAL_COMMANDER",
    "OWN_ARRIVAL_CURVE_CAP",
    "OWN_ARRIVAL_UNPRICED",
    "OWN_CUT_COUNT",
    "OWN_CUT_COUNTED",
    "OWN_CUT_FREE_SECOND",
    "OWN_CUT_LEFT",
    "OWN_CUT_ONCE",
    "OWN_CUT_OPPONENT",
    "OWN_CUT_OUT",
    "OWN_CUT_PAID",
    "OWN_CUT_SECOND_CAST",
    "OWN_CUT_TARGET",
    "OWN_CUT_UNTYPED",
    "OWN_RAISE_TARGET",
    "OWN_TURNING_CUT",
    "PAYS_INSTEAD_CURVE_CAP",
    "SAVED_AT_USE",
    "SAVED_INFO",
    "THEIRS_FLOOR",
    "USED",
    "ManaSaved",
    "Part",
    "Spent",
    "cheaper_casts_input",
    "deck_count",
    "kind",
    "kind_of",
    "link_parts",
    "link_status",
    "mana_saved",
    "other_cost_saved",
    "other_cost_word",
    "own_cast_rates_input",
    "own_casts",
    "own_count",
    "own_cut",
    "own_cut_word",
    "paid_share",
]
