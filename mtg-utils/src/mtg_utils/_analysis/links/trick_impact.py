"""The boost number for a ONE-TURN BOOST OF ONE CREATURE (slice B4: a combat trick):
what one seen copy of a fixed-amount instant pump does, over a game, read from the
trick measurement M-T (``data/trick_inputs.json``; ADR-0070's amendment "the boost
number: one-turn boosts"; the design ``drafts/design-boosts.md`` 2.7 and the owner's
decision 31, now measured for these rows only).

THE UNIT: three EVENTS a cast, each in its own unit and never added to one another
(the house rule) or to the boost family's points of win chance: opposing creatures
killed (:data:`KILLS_UNIT`, the removal family's unit, reported under the boosts),
your creatures kept (:data:`KEPT_UNIT`, events; their worth is not read here) and the
life the opponent loses (:data:`DAMAGE_UNIT`, the life family's unit). "Until end of
turn" effects end in the cleanup step (CR 514.2): the figure is what one cast does
AS PLAYED in the turn it is cast, less matched quiet turns (G215: the trick's own
choice of fight is not bounded); a countered or fizzled cast is inside it, so no
delivered share is taken.

WHICH CARDS (the run's population, mt_members.py and the ruling on step 0's R-a to
R-g, read from the card's own links): every one-turn link (``held`` ``turn`` or
``next turn``) of the face is delivered by the spell, the face is an instant
(a sorcery is R4: unsized, its attack is matched away), every boost link of the face
is one-turn, none parked, all of one ability held by one unit, one creature it
names (``who`` ``one``) of yours or either side's, no link lowering, every P/T link
a fixed amount and their P+T above 0, no protective keyword and not haste alone among
the unconditional keywords, at most one target (:attr:`BoostLink.targets`), the
ability's effects within the measured tags (an untap's ``SetTapState`` admitted),
and no other family's link on the face (R1, R2) or only a draw (R3, a cantrip:
its draw is the draw family's own number). R1 (no keyword) reads its P+T band, R2
(a keyword) its keyword group, each falling back to its row pooled where the band or
group is thin; R3 is read pooled; a pump of P+T under 2 is in no band.

PER SEEN COPY: on limited the run's per-seen-copy figure (a copy never cast counts
0; the single-cast figure is carried to copies cast on multi-cast or busy turns:
STATED). On Brawl and Commander (decision 14, G215): the row's per-cast events and
their timing mix CARRIED from limited, times the board's own casts of a seen copy as
a ratio to limited's for the same card (``life_impact.uses`` over each board's
``Board.arrival``: class and mana value), so a trick keeps the cast share measured on
tricks and moves with the board's timing; no board-own timing mix exists (the
departure G215 records). Every part is STATED (decision 25: the carried casts hold
far more than 1% of it). This module holds no number but 0 and 1: every value comes
from ``data/trick_inputs.json`` and the shared machinery.

WHAT THE PUMP GIVES (ADR-0070's amendment "what a pump gives: its toughness keeps, its
power deals"; :class:`Given`, :func:`_events`): a row's own figure pools pumps unlike
each other, so each event reads the row's CELL for the card. Your creatures kept go by
the toughness given: none saves nobody, for combat damage is dealt at once (CR 510.2).
What dies and what the opponent loses go by the power: with none, only what a keyword
brings by itself (a creature deals damage equal to its power, CR 510.1a). Evasion and
strike go by the keyword and the power. A cell with too few casts to be read has a
stand-in, QUICK PASS, whose row says which way it errs.

THE QUICK PASS (batch Q2, the owner's decisions 74, 75 and 88; ADR-0070's amendment
"the quick pass: one-turn boosts by rule"): three kinds the run left out read the
PUMP PART ALONE (:func:`trick_row` with ``alone``: the link's own ability unit's
one-turn links through the run's population rules, its other effects left to their
own families), marked QUICK PASS with their ``data/quick_pass.json`` row: a modal or
chained spell's pump at its full number (the modes of one choice are compared, or taken
together where one cast may: :func:`tricks`; a chained spell's units all happen); a
pump-all that no count holds (one creature or one kind left out, toughness or trample
alone, an X or counted amount) times the creatures it reaches that attack, at least the
one the run measured (``Board.your_creatures`` times ``Board.attack_rate``, G258); a
pump beside another effect at 1.

A SPELL THAT PUMPS EVERY CREATURE OF YOURS (ADR-0070's amendment "your own creature in a
fight, and a pump of all your creatures", G751; :func:`_of_all`) reads rows of its own,
counted on such spells: the same events, control and unit, ONCE a cast. Its attackers
are in the row, so nothing it reaches and no share of attackers stands beside it. Your
creatures kept go by the toughness given. What was not counted (+1 power, the attackers'
row, +5 and more, a toughness on one card) reads the nearest row, QUICK PASS. Flying or
double strike alone is a raise by each creature's own power (:data:`_ITS_POWER_AGAIN`),
and a lifelink for all gains what each attacker deals (:func:`_they_attack`).

A PUMP BEFORE ITS OWN SPELL'S BITE OR FIGHT ("Target creature you control gets +2/+0
until end of turn. It deals damage equal to its power to target creature you don't
control"; ADR-0070's amendment "a word is no figure: a pump before a bite, a Spawn's
mana, the mana they get"): what it adds to the kill is in the removal number's counted
share already, so its own figure is the LIFE part alone (:func:`_before_a_bite`): the
raise lasts the turn, and the same creature may attack.

WHAT ONE USE GIVES TO ONE CREATURE IS READ TOGETHER (ADR-0070's amendment of that name,
G794): raises that may name one creature are one pump of their sum where that is the
better way (:func:`_wide`), a lifelink drains by every raise and counter the same use
puts on its creature (:func:`_power_given`), a double strike in place of a first strike
takes that one's share out (:func:`_of_a_chain`). Which of two modes, or of two ways, is
the better one is asked in one unit (:func:`_rank`).

A POWER LOWERED BESIDE A CARD DRAWN ("Target creature gets -1/-0 until end of turn. Draw
a card."; ADR-0070's amendment "small boosts beside another effect"): no row counted on
raises reads it. It is LEARNED (``data/learned_lines.json``, "power lowered"), and hands
the refit the power it takes (:func:`_lowered`).
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.colour_screw import cost_mana_value
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import (
    having,
    how_many,
    own_casts,
    taken_together,
    turn_events,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.body_presence import SNEAK, life_scale
from mtg_utils._analysis.links.boosts import (
    ATTACHED,
    COUNTER,
    HASTE_WORD,
    ONE_TURN,
    ONE_TURN_WORD,
    PARKED_WORD,
    PROTECTION_WORD,
    SHRINK_WORD,
    TOKEN_WORD,
    BoostLink,
    card_boost_links,
    folded_keywords,
    link_word,
)
from mtg_utils._analysis.links.choices import another_option, own_choice
from mtg_utils._analysis.links.creature_body import CreatureBody
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import (
    LIMITED,
    card_link_impact,
    printed_value,
    stays_as,
)
from mtg_utils._analysis.links.life_impact import (
    chance,
    input_status,
    reading,
    uses,
)
from mtg_utils._analysis.links.protection_impact import kept_worth
from mtg_utils._analysis.links.token_counts import makes_token
from mtg_utils._card_ir.crosswalk.reads import (
    INSTEAD_CONDITIONS,
    PROTECTIVE_KEYWORDS,
    tag_of,
)
from mtg_utils._card_ir.paid_costs import MODES, picks_of, split_id
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping, Sequence

    from mtg_utils._analysis.links.choices import Option
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink

    #: What a part is counted once under (:func:`_once_key`).
    type _Key = tuple[str, Option | None, tuple[bool, bool]]

#: The units (``families.CREATURES_REMOVED``, ``families.CREATURES_KEPT``,
#: ``families.LIFE_POINTS``).
KILLS_UNIT = "creatures removed"
KEPT_UNIT = "your creatures kept"
DAMAGE_UNIT = "life points"
#: The power a spell takes from opposing creatures for a turn: learned, no worth yet
#: (``families.POWER_TAKEN``).
LOWERED_UNIT = "power taken for a turn"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs a sized part names ──────────────────────────────────────────────────
PER_CAST = "a trick's events per single quiet cast (M-T)"
CARRIED_CASTS = (
    "the single-cast figure carried to copies cast on multi-cast or busy turns (M-T)"
)
TIMING_MIX = "the per-cast events at limited's timing mix (M-T; G215)"
CASTS = (
    "a seen copy's casts: the board's arrival over limited's, same class and mana"
    " value (Board.arrival)"
)

# ── the words: why a one-turn link reads 0 ───────────────────────────────────────
ON_THE_MADE = "a keyword on the tokens the same spell just made"
NOT_A_SPELL = (
    "a one-turn boost an ability delivers (activated, triggered or granted):"
    " not measured (decision 31)"
)
SORCERY = "a sorcery pump: its attack is matched away (M-T)"
NOT_ALONE = (
    "a one-turn boost beside another effect (a lasting boost, another link or"
    " instruction): M-T measured pure tricks"
)
WITH_REMOVAL = (
    "beside a leave link (a fight, a bite, a bounce, a shrink that kills): the"
    " removal number reads what leaves"
)
MODAL = "a modal or chained spell's pump: M-T left it out"
GROUP_PUMP = "a pump-all: M-T measured one creature (INFO)"
NOT_ONE = "not one creature it names (itself, a bearer, unread): M-T measured one"
SHRINK = "a one-turn shrink: M-T measured raises (INFO)"
THEIRS = "on an opponent's creature only: M-T measured yours"
KEYWORD_ONLY = "a one-turn keyword with no P/T: M-T (INFO)"
UNREAD_AMOUNT = "an X, counted or unstated amount: M-T measured fixed pumps (INFO)"
FIGHTS = "a pump on the creature the same spell has fight: counted in the fight (LOW)"
PROTECTIVE_RIDER = "a protective rider: the protection slice's (M-T left it out)"
#: A mode's pump, or one before its own spell's bite, beside another effect.
SMALL_PUMP = "0: a pump under the smallest the run measured, beside another effect"
NO_POWER = (
    "a pump of no power beside a keyword that saves: it deals and kills nothing"
    " (CR 510.1a), and the creature kept is the save's"
)
HASTE_RIDER = "a pump whose only keyword is haste: M-T left it out"
MULTI_TARGET = "two or more target creatures: M-T measured one"
NO_BAND = "a pump of P+T under 2: in no measured band (M-T)"
BACK_FACE = (
    "on a face other than the front: the card reaches it only by transforming, so no"
    " arrival or turn of the front card's reads it"
)
WORDS: tuple[str, ...] = (
    NOT_A_SPELL,
    SORCERY,
    NOT_ALONE,
    WITH_REMOVAL,
    MODAL,
    FIGHTS,
    GROUP_PUMP,
    NOT_ONE,
    SHRINK,
    THEIRS,
    KEYWORD_ONLY,
    UNREAD_AMOUNT,
    PROTECTIVE_RIDER,
    NO_POWER,
    SMALL_PUMP,
    HASTE_RIDER,
    MULTI_TARGET,
    NO_BAND,
    BACK_FACE,
)

# ── the marks: what a sized part states or leaves out ─────────────────────────────
AS_PLAYED = (
    "as played, less matched quiet turns: the trick's own choice of fight is not"
    " bounded (G215)"
)
KEPT_UNPRICED = "your creatures kept: events, their worth unread"
EITHER = "either side's: read as aimed at your own"
POOLED = "its band or group is thin: its row pooled (M-T)"
CONDITIONAL_RIDER = "a conditional part: in no band or group (M-T)"
#: "If five or more mana was spent ..., it also gains double strike": the second
#: effect's own link, which must not show the first effect's figure.
CONDITIONAL = (
    "a conditional one-turn boost (an intervening if, an attack's target):"
    " its condition unread"
)
#: The word of the row that reads such a second effect beside the first.
SECOND_EFFECT = "a second one-turn effect under a condition, beside the first"
RIDER_ID = "R2B.second"
#: The two chosen zeros of such an effect: its spell's row pools every size and keyword
#: (the run's cantrips), and haste for a creature that is out already (CR 702.10b).
RIDER_POOLED = "a second effect its spell's pooled row already holds (M-T)"
RIDER_HASTE = "haste beside a pump, for a creature that is out already: worth nothing"
RIDER_MARK = "a second effect under a condition: what it adds, at the condition value"

_SPELL = "spell"
_ACTIVATED = "activated"
_ONE = "one"
_GROUP = "group"
_YOURS = "yours"
_SIDES = frozenset({_YOURS, "either"})
_FIXED = "fixed"
_BOOST = "boost"
_TOKEN_BODY = "token body"
_LEAVE = "leave"
_SPLIT = "split"
#: The pooled rows a band or group reads only where its own is thin.
_POOLED_ROWS = frozenset({"R1", "R2"})
#: The quick pass's rows read alone (``data/quick_pass.json``), by the word left.
MODAL_ROW = "Q2.6"
GROUP_ROW = "Q2.7"
RIDER_ROW = "R2B.rider"
BESIDE_ROW = "Q2.8"
_ALONE: dict[str, str] = {
    MODAL: MODAL_ROW,
    GROUP_PUMP: GROUP_ROW,
    NOT_ALONE: BESIDE_ROW,
    PROTECTIVE_RIDER: RIDER_ROW,
}
#: The rows a pump the run's rules leave out is read by (``data/quick_pass.json``,
#: slice B6): what of the spell departs from the run, a row each.
SORCERY_ROW = "B6.1"
#: Batch B6b's: a base power and toughness set for the turn, a pump that also gives
#: haste.
BASE_ROW = "B6b.5"
#: A mode or a later instruction read in another form (:func:`_of_a_chain`).
CHAIN_ROW = "R2B.G8.t.o3"
#: The life a one-turn lifelink gains (:func:`_drained`).
LIFE_ROW = "TR.life.h5"
LIFE_ALONE = "its lifelink alone: the fight it is cast in is unread"
#: Its word.
CHAINED = "a mode's base size below the average, or a later keyword under a condition"
HASTE_ROW = "B6b.6"
#: A spell that pumps EVERY creature of yours (:func:`_of_all`): its quick rows, found
#: by id, and the words they stand under.
ALL_SMALL, ALL_SMALL_ROW = "a pump of all by one power: no count holds one", "PA.1"
ALL_KEPT_THIN, ALL_KEPT_ROW = "a pump of all: its toughness hangs on one card", "PA.2"
ALL_ATTACKING, ALL_ATTACKING_ROW = "a pump of the attackers: two cards counted", "PA.3"
ALL_GREAT, ALL_GREAT_ROW = "a pump of all by five power or more: one card", "PA.4"
ALL_LIFE, ALL_LIFE_ROW = "a lifelink given to all: the life of its attackers", "PA.5"
ALL_POISON, ALL_POISON_ROW = (
    "infect given to all: poison counters, no life lost (CR 702.90b): unread",
    "PA.6",
)
ALL_AIMED, ALL_AIMED_ROW = (
    "a pump of the creatures of a player you choose: read as yours (HIGH)",
    "PA.7",
)
ALL_KEYWORD, ALL_KEYWORD_ROW = (
    "flying or double strike given to all: a pump of all by your average power",
    "PA.8",
)
#: The keywords that have each attacker deal its own power to a player once more:
#: one that would have been blocked is not (CR 702.9b), and one that deals its first
#: strike damage deals the rest as well (CR 702.4b). A trampler's blocker takes its
#: part first (CR 702.19b), so trample is no raise of that size.
_ITS_POWER_AGAIN = frozenset({"flying", "doublestrike"})
#: Flying or menace a sorcery gives one creature: no instant's cell, whose casts are
#: largely blocks (:func:`_by_its_attack`): word and row.
SLOW_EVASION, SLOW_EVASION_ROW = (
    "an evasion given before attacks: what that attack deals more",
    "PA.9",
)
_AVOIDS_BLOCKS = frozenset({"flying", "menace"})
ALL_ONCE = "a pump of all your creatures: counted once a cast, its attackers in the row"
#: Said on the figure of a pump of one creature type (:func:`_part_of_its_type`).
TYPE_PART_LOW = "its type's part of your creatures is the average deck's, LOW"
OF_ITS_TYPE = "a pump of one creature type: a pump of all, by their part of yours"
#: A unit that takes the creature it pumps: no row reads a theft.
_THEFT = "GainControl"
TARGETS_ROW = "B6.2"
#: Which of two ways to use a spell is the better one (:func:`_rank`): word and row.
ONE_UNIT, ONE_UNIT_ROW = (
    "the better of two modes: creatures and life in points",
    "B6.13",
)
AMOUNT_ROW = "B6.3"
KEYWORD_ROW = "B6.4"
SHRINK_ROW = "B6.5"
#: A pump before its own spell's bite or fight (:func:`_before_a_bite`), and trample for
#: the attacker whose blocker the same spell removes (:func:`_freed`).
BITE_ROW = "W1.bite"
#: The keywords that let a creature deal its opponent no more damage (CR 702.20b: it
#: attacks and does not tap; 702.17b: it may block a flier).
_DEALS_NO_MORE = frozenset({"vigilance", "reach"})
FREED_ROW = "W1.freed"
#: A power lowered for the turn beside a card drawn (:func:`_lowered`), and phase's word
#: for a second effect that takes the first one's place ("-4/-0 instead if ...").
LOWERED_ROW = "W3.lowered"
INSTEAD = "Instead("
_DRAW_ROUTE = "draw"
#: What a removal takes, and whom such a trample names: phase's own words.
_BLOCKER = "Blocking"
_ITS_BLOCKED = ("CombatRelation",)
#: The words :func:`_wide` reads: the spells' own departures and the three above.
_WIDE: frozenset[str] = frozenset(
    {
        *_ALONE,
        SORCERY,
        MULTI_TARGET,
        UNREAD_AMOUNT,
        HASTE_RIDER,
        KEYWORD_ONLY,
        NO_BAND,
        SHRINK,
    }
)
_EACH_OTHER = ("DistinctFrom",)
#: The narrowings a pump-all's count of attackers already answers: "attacking
#: creatures", "each other creature you control" (one fewer: reads high by it).
_REACHED: frozenset[tuple[str, ...]] = frozenset({(), ("Attacking",), _EACH_OTHER})
_ATTACKING = "Attacking"
TARGETS_REACHED = (
    "the target creatures it reaches: a further one where as many of yours attack"
    " (Board.named_at_least at Board.attack_rate); of targets its instructions name"
    " apart, at most those of a pump-all (Board.your_creatures x Board.attack_rate)"
)
BITE_SHARE = (
    "how often the cast gives the pump: its condition's counted chance on the turns"
    " the card is cast, else the one condition value"
)
FREED = "the creatures the same spell removes, times your average creature's power"
#: A keyword for the turn on a creature its spell also keeps from combat damage
#: (:func:`keeps_it_whole`): its row, and the row's part.
UNHARMED_ROW = "W3.unharmed"
UNHARMED = (
    "the spell prevents all combat damage to the creature: the creatures kept of its"
    " keyword's row, nothing else of it"
)
_KILLS, _KEPT, _DAMAGE = "kills", "kept", "damage"
_PARTS = (_KILLS, _KEPT, _DAMAGE)
#: The stand-ins of a cell with too few casts (:func:`_events`): the creatures kept by
#: another row's counted pump of that toughness, and pumps of more, or of less, than
#: the card gives.
KEPT_OF_PLAIN, KEPT_OF_PLAIN_ROW = (
    "a pump of one that keeps as a plain pump does",
    "PG.1",
)
GAVE_MORE, GAVE_MORE_ROW = "a pump read as the nearest counted, which gave more", "PG.2"
GAVE_LESS, GAVE_LESS_ROW = "a pump read as the nearest counted, which gave less", "PG.3"
#: A pump of one power, never cast alone (``between_powers``), and a first strike pump
#: of one power, whose keyword's row left its damage out.
ONE_POWER, ONE_POWER_ROW = "a pump of one power: halfway to the counted two", "PG.5"
STRIKES_FOR_ONE, STRIKES_FOR_ONE_ROW = "a first strike pump deals its power too", "PG.6"
#: A keyword one creature gets beside an effect whose figure leaves it out
#: (:func:`_keyword_beside`).
KEYWORD_BESIDE = "a keyword on one creature beside a pump that is read without it"
KEYWORD_BESIDE_ROW = "PG.4"
LOWERED = (
    "the power a spell takes beside a card drawn: its casts, times what the creature"
    " has of it (Board.power_at_most): learned"
)
ATTACKERS = (
    "the creatures it reaches that attack: Board.your_creatures x"
    " Board.attack_rate, at least one (G258)"
)
BITE_MARK = (
    "before its own spell's bite or fight: its life part alone (what it adds to the"
    " kill is in the removal number's counted share)"
)
ALONE_MARK = "its pump part alone: the other effects their own families' (quick pass)"


@functools.cache
def trick_inputs() -> Mapping[str, Any]:
    """The trick figures (``data/trick_inputs.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/boost-number-b4/trick_inputs.py`` from
    the trick run M-T, each source named with its sha256): per seen copy by row,
    the rows' cast shares, the bands, groups and effect tags of the run's
    population; measured on limited, carried to Brawl and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/trick_inputs.json")
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Trick:
    """One one-turn link's reading: the row it reads (``""`` where unsized), its
    unit key and ability, the three events per seen copy (each in its own unit),
    its status (stated; ``""`` where unsized), its inputs each with its own
    status, its marks, and its word where unsized."""

    row: str
    unit: str
    ability: str
    kills: float = 0.0
    kept: float = 0.0
    damage: float = 0.0
    #: The life points a lifelink it gives gains you (:func:`_drained`).
    life: float = 0.0
    #: The power it takes from an opposing creature (:func:`_lowered`): learned.
    lowered: float = 0.0
    #: How many of the row's casts this reading takes (creatures reached, a mode's
    #: share).
    times: float = 1.0
    status: str = ""
    inputs: tuple[tuple[str, str], ...] = ()
    marks: tuple[str, ...] = ()
    word: str = ""

    @property
    def cover(self) -> float:
        """The coverage row's value (the arrivals number's rule: the largest
        event part); never a sum across units."""
        return max(self.kills, self.kept, self.damage, self.life, self.lowered)


@dataclass(frozen=True)
class Tricks:
    """A card's trick number: the three events per seen copy (once an ability),
    every one-turn link's :class:`Trick`, the unsized ones' words, the status."""

    kills: float
    kept: float
    damage: float
    life: float
    parts: tuple[Trick, ...]
    words: tuple[str, ...]
    status: str
    lowered: float = 0.0


@dataclass(frozen=True)
class Given:
    """What a pump gives one creature for the turn: power and toughness (0 where it
    raises none; ``None``: a raise by an X or a count, which no cell knows apart) and
    its keywords."""

    power: int | None = 0
    toughness: int | None = 0
    keywords: frozenset[str] = frozenset()


def _given_by(pump: Iterable[BoostLink]) -> Given:
    """What ``pump``'s links give one creature together."""
    pump = tuple(pump)

    def of(stat: str) -> int | None:
        each = [getattr(lk, stat) for lk in pump]
        return None if None in each else max(0, sum(each))

    keywords = frozenset(k for lk in pump for k in folded_keywords(lk))
    return Given(of("power"), of("toughness"), keywords)


def _with_laid(given: Given, pump: Collection[BoostLink], card: dict) -> Given:
    """``given`` with the toughness the pump's own ability lays for good on the ONE
    creature it raises (a +1/+1 counter, a Role: "gets +2/+0 ... create a Monster Role
    token attached to it"): it saves that creature this turn as well."""
    pump = tuple(pump)
    if (
        given.toughness is None
        or not any(map(_raise, pump))
        or any(lk.who != _ONE or lk.targets > 1 for lk in pump)
    ):
        return given
    units = {lk.unit for lk in pump}
    laid = sum(
        lk.toughness or 0
        for lk in card_boost_links(card)
        if lk.unit in units
        and lk.held in (COUNTER, ATTACHED)
        and lk.who == _ONE
        and lk.targets <= 1
        and lk.side in _SIDES
        and lk.delivery == _SPELL
        and lk.amount == _FIXED
        and not (lk.conditional or lk.parked)
    )
    return replace(given, toughness=given.toughness + laid)


def _raise(link: BoostLink) -> int:
    """The fixed power and toughness a link gives, together."""
    return (link.power or 0) + (link.toughness or 0)


def one_turn(link: BoostLink) -> bool:
    """Whether the link is a one-turn boost (this module's to read): a loss of power on
    a creature of theirs is the boost number's (``boost_impact.shrinks``)."""
    return link.held in ONE_TURN and not bi.shrinks(link)


def _measured(board: Board) -> bool:
    return trick_inputs()["meta"]["boards"].get(board.name) == MEASURED


def _as_life(link: BoostLink) -> LifeLink:
    """``link`` as the shared use machinery reads a link (its use facts by
    name)."""
    return cast("LifeLink", link)


def face_types(card: dict, face: str) -> tuple[str, ...]:
    """The card types of the face ``face`` (its own tree's)."""
    return next(
        (tuple(t.card_types) for t in trees_for(dict(card)) if t.name == face), ()
    )


def other_families(card: dict, faces: frozenset[str], unit: str = "") -> frozenset[str]:
    """The families other than the boosts with a link on the faces (the run's
    ``other_links``: every family of the registry, each of its sides); with
    ``unit``, only a link of that ability unit (the ability-boost run's
    ``mixed``, slice B5), read through the registry's own unit read (``fam.unit``: a
    leave link holds its unit as an index, not as a ``unit`` field). An event read
    beside a counted effect (``EffectEventLink.alongside``) is none: the run's cards
    held such effects too, when no family read them."""
    # the registry imports this module: read it at call time
    from mtg_utils._analysis.links import families

    card = whole(card)  # a fact of the whole text, whatever part is read
    return frozenset(
        fam.name
        for fam in families.FAMILIES
        # a made token's body is the same effect as its count (``body``)
        if fam.name not in (_BOOST, _TOKEN_BODY)
        for side in fam.sides
        if any(
            getattr(lk, "card", None) in faces
            and (not unit or fam.unit(lk) == unit)
            and not getattr(lk, "alongside", False)
            for lk in fam.built(card, side)
        )
    )


def _only_given_up(card: dict) -> bool:
    """Whether all that leaves is a permanent of yours given up for more as the spell
    resolves ("You may sacrifice a Food. If you do, ... +4/+4") or as an optional cost
    of its cast (bargain, CR 702.166a): no removal beside."""
    from mtg_utils._analysis.links import families

    fam = families.by_name(_LEAVE)
    left = [lk for side in fam.sides for lk in fam.built(whole(card), side)]
    return all(
        lk.whose == "yours"
        and (lk.paid_on_resolution or (lk.role == "cost" and lk.avoidable))
        for lk in left
    )


def _only_handed_out(card: dict) -> bool:
    """Whether all that leaves leaves to an ability the card hands out ("gains
    'Whenever this creature deals combat damage to a player, destroy target
    artifact'"): no pump that feeds a bite, and the leave number reads the ability
    by itself."""
    from mtg_utils._analysis.links import families

    fam = families.by_name(_LEAVE)
    left = [lk for side in fam.sides for lk in fam.built(whole(card), side)]
    return all(lk.delivery.startswith("granted:") for lk in left)


def _keyword_only(link: BoostLink) -> bool:
    return (
        not (link.power or 0)
        and not (link.toughness or 0)
        and link.amount == ""
        and bool(folded_keywords(link))
    )


def _band(size: int) -> str:
    """The run's size band of an unconditional P+T, ``""`` below the lowest."""
    return next(
        (band for lo, band in trick_inputs()["read"]["bands"] if size >= lo), ""
    )


def _group(keywords: frozenset[str]) -> str:
    """The run's keyword group: the first whose keywords it holds, else other."""
    read = trick_inputs()["read"]
    return next(
        (group for group, kws in read["groups"] if keywords & set(kws)),
        read["other"],
    )


def _faces(card: dict, link: BoostLink) -> frozenset[str]:
    """The faces whose links the run's face rule reads with the link's: its own,
    or every half of a split card (one card, its halves' links on one id)."""
    if card.get("layout") == _SPLIT:
        return frozenset(t.name for t in trees_for(dict(card)))
    return frozenset({link.card})


def _fights(card: dict, face: str) -> bool:
    """Whether the face's own spell has a creature fight (CR 701.14a)."""
    return any(
        tag_of(c.node) == "Fight"
        for t in trees_for(dict(card))
        if t.name == face
        for u in t.units
        for c in u.effects
    )


def _of_its_use(lk: BoostLink, link: BoostLink) -> bool:
    """Whether ``lk`` is of ``link``'s own ability unit and no other option of a choice
    inside it ("your choice of double strike or lifelink")."""
    return lk.unit == link.unit and not another_option(lk, link)


def _of_one_cast(lk: BoostLink, link: BoostLink, card: dict) -> bool:
    """:func:`_of_its_use`, or another mode of a cast that takes them all (``card`` read
    as a way with more modes than one, ``ways.card_casts``: escalate, entwine, spree):
    its modes are then instructions of one spell, done one after another (CR 608.2c),
    and may name one creature (CR 115.3)."""
    kind, taken = picks_of(split_id(str(card.get("oracle_id") or ""))[1])
    both = kind == MODES and len(taken) > 1 and lk.ability == link.ability
    apart = own_choice(lk.option) or own_choice(link.option)
    return _of_its_use(lk, link) or (both and not apart)


def _in_reach(link: BoostLink, card: dict, *, alone: bool) -> list[BoostLink]:
    """The boost links the run's rules look at for ``link``: its faces', or with
    ``alone`` its own use's (:func:`_of_its_use`)."""
    faces = _faces(card, link)
    return [
        lk
        for lk in card_boost_links(card)
        if lk.card in faces and (not alone or _of_its_use(lk, link))
    ]


def _is_slow(card: dict, link: BoostLink) -> bool:
    """Whether the pump comes at sorcery speed alone: no instant's, and no creature
    card's thrown for it (:func:`_thrown`)."""
    instant = trick_inputs()["population"]["instant"] in face_types(card, link.card)
    return not instant and not _thrown(link)


def _slowly(card: dict, link: BoostLink) -> float:
    """The share of the pump's casts made at sorcery speed: none of an instant's, all of
    a sorcery's but those sneaked in after blocks (CR 702.190a), at the counted share of
    casts at that cost (``data/cheaper_casts.json``)."""
    from mtg_utils._analysis.links.cost_changes import card_cost_links
    from mtg_utils._analysis.links.cost_impact import paid_share

    if not _is_slow(card, link):
        return 0.0
    if any(cost.verb == SNEAK for cost in card_cost_links(card)):
        return 1 - paid_share(SNEAK, card)
    return 1.0


def _thrown(link: BoostLink) -> bool:
    """Whether the card itself is discarded for the boost, at instant speed (a creature
    card's bloodrush, an ability word: CR 207.2c): what an instant of that cost is."""
    return (
        link.from_hand
        and link.delivery == _ACTIVATED
        and link.other_cost
        and not link.sorcery_speed
    )


def _pump(
    link: BoostLink, card: dict, *, alone: bool = False, met: bool = False
) -> list[BoostLink]:
    """The links that make up the pump :func:`trick_row` reads ``link`` in: a second
    effect under a condition only with ``met``, and one that takes the first one's place
    ("+4/+0 instead") with the first one's power and toughness left out."""
    held = [lk for lk in _in_reach(link, card, alone=alone) if one_turn(lk)]
    plain = [lk for lk in held if not lk.conditional]
    if not met:
        return plain
    second = [lk for lk in held if lk.conditional]
    placed = {lk.unit for lk in second if _takes_its_place(lk)}
    return [
        *(
            replace(lk, power=0, toughness=0) if lk.unit in placed else lk
            for lk in plain
        ),
        *second,
    ]


def _takes_its_place(link: BoostLink) -> bool:
    """Whether a second effect is given instead of the first, in each of phase's forms
    (``reads.INSTEAD_CONDITIONS``: an "instead" on a cost paid has its own)."""
    asked = link.condition
    return asked.startswith(INSTEAD) or asked in INSTEAD_CONDITIONS


def trick_row(
    link: BoostLink, card: dict, *, alone: bool = False, met: bool = False
) -> tuple[str, str]:
    """(the inputs row a one-turn link reads, ``""`` with the word where it
    reads none): the run's population rules on the link's face. A link the
    family words by kind before its duration (parked, a token's, a shrink of
    theirs, a protection or haste grant alone: ``boosts.link_word``) keeps that
    word. With ``alone`` (the quick pass), the rules on the link's own ability
    unit's links only: its other links and effects, its spell's other modes and
    units are left to their own readings, and a pump-all of your creatures with
    no narrowing passes. With ``met``, a second effect under a condition is part of
    the pump, as if its condition held (:func:`_rider_part`)."""
    kind = link_word(link)
    if kind != ONE_TURN_WORD:
        return "", kind
    if link.to_made and link.delivery == _SPELL and not (link.power or link.toughness):
        # no trick on a creature already there: the keyword of the tokens it just made
        return "", ON_THE_MADE
    faces = _faces(card, link)
    every = _in_reach(link, card, alone=alone)
    held = [lk for lk in every if one_turn(lk)]
    pop = trick_inputs()["population"]
    types = face_types(card, link.card)
    thrown = _thrown(link)
    instant = pop["instant"] in types or thrown
    sorcery = pop["sorcery"] in types and not thrown
    if any(lk.delivery != _SPELL and not _thrown(lk) for lk in held) or not (
        instant or sorcery
    ):
        return "", NOT_A_SPELL
    if any(lk.parked for lk in every) or (
        not alone and (len(held) != len(every) or len({lk.ability for lk in held}) != 1)
    ):
        return "", NOT_ALONE
    if link.key_units > 1 and not alone:
        if own_choice(link.option) is None and _fights(card, link.card):
            return "", FIGHTS
        return "", MODAL
    others = other_families(card, faces, link.unit if alone else "")
    if _LEAVE in others and _only_handed_out(card):
        others -= {_LEAVE}
    if _LEAVE in others and not _only_given_up(card):
        return "", WITH_REMOVAL
    # a draw no spell of the face delivers (cycling's, CR 702.29a) is not the pump's
    if pop["cantrip_family"] in others and not any(
        lk.card in faces and lk.delivery == _SPELL for lk in card_draw_links(card)
    ):
        others -= {pop["cantrip_family"]}
    if any((lk.power or 0) < 0 or (lk.toughness or 0) < 0 for lk in held):
        return "", SHRINK
    who = {lk.who for lk in held}
    if who != {_ONE} and not (alone and _all_yours(held)):
        return "", GROUP_PUMP if _GROUP in who else NOT_ONE
    if not {lk.side for lk in held} <= _SIDES:
        return "", THEIRS
    pts = [lk for lk in held if not _keyword_only(lk)]
    if any(lk.amount != _FIXED for lk in pts):
        return "", UNREAD_AMOUNT
    if not pts or not sum((lk.power or 0) + (lk.toughness or 0) for lk in held) > 0:
        # a base size set beside a protective keyword raises the creature: what is
        # unread is the rider, not a P/T that is not there (Water Wings)
        rider = any(lk.base_set for lk in held) and any(
            PROTECTIVE_KEYWORDS & folded_keywords(lk) for lk in held
        )
        return "", PROTECTIVE_RIDER if rider else KEYWORD_ONLY
    given = _pump(link, card, alone=alone, met=met)
    kws = _given_by(given).keywords
    if kws & PROTECTIVE_KEYWORDS:
        if not alone:
            return "", PROTECTIVE_RIDER
        kws -= PROTECTIVE_KEYWORDS  # the protection number's: the pump alone
    if kws == {"haste"}:
        return "", HASTE_RIDER
    if link.targets > 1:
        return "", MULTI_TARGET
    allowed = set(pop["effects"]) | ({pop["untap"]} if link.untaps else set())
    effects = set(link.unit_effects)
    if not instant:
        return "", SORCERY
    if not alone and (others or not effects <= allowed):
        cantrip = effects <= allowed | {pop["cantrip"]} and others == {
            pop["cantrip_family"]
        }
        return ("R3", "") if cantrip else ("", NOT_ALONE)
    band = _band(sum((lk.power or 0) + (lk.toughness or 0) for lk in given))
    if not band:
        return "", NO_BAND
    read = trick_inputs()["read"]
    return (read["R2"][_group(kws)] if kws else read["R1"][band]), ""


def _all_yours(held: list[BoostLink]) -> bool:
    """Whether every one-turn link is a pump-all of your creatures with no
    narrowing (the quick pass's pump-all; ``who`` group, ``side`` yours)."""
    return all(
        lk.who == _GROUP and lk.side == _YOURS and not lk.narrowed for lk in held
    )


def _for_all(link: BoostLink, card: dict) -> tuple[BoostLink, ...]:
    """The links of ``link``'s unit that raise EVERY creature of yours, or every
    attacking one, by a fixed amount of power for the turn or by their own power again
    (:data:`_ITS_POWER_AGAIN`): a spell of the count of such pumps, and one that raises
    a creature type alone (:func:`_of_a_type`, for its part of them); none for one left
    out (but for one the same unit raises itself, :func:`_with_the_one`), an X or
    counted amount, toughness alone."""
    pump = _wide_pump(link, card) if link_word(link) == ONE_TURN_WORD else ()
    if not pump and _of_a_type(link):
        pump = _wide_pump(link, card, reached=_of_a_type)
    counted = all(
        lk.who == _GROUP
        and (
            lk.narrowed in ((), (_ATTACKING,))
            or _of_a_type(lk)
            or _with_the_one(lk, card)
        )
        and lk.amount in (_FIXED, "")
        for lk in pump
    )
    return pump if counted and (_raise_of_all(pump) or _again(pump)) else ()


def _of_a_type(link: BoostLink) -> bool:
    """Whether a pump-all raises the creatures of one creature type ("Vampire creatures
    you control get +2/+0")."""
    return (
        link.who == _GROUP
        and link.side == _YOURS
        and len(link.narrowed) == 1
        and having.is_creature_type(link.narrowed[0])
    )


def _part_of_its_type(link: BoostLink, card: dict, board: Board) -> float:
    """The part of your creatures a pump of one creature type reaches: those of the
    type among yours on the turns the card is cast, in the average deck of the sets
    that play it (``having.hitter_share``). LOW: who plays it holds more of them."""
    (kind,), home = link.narrowed, ck.at_home(card, board)
    rows = bi.arrival_rows(card, board)
    seen = sum(a for _turn, a in rows)
    there = sum(a * (having.hitter_share(kind, t, home) or 0.0) for t, a in rows)
    return there / seen if seen else 0.0


def _with_the_one(link: BoostLink, card: dict) -> bool:
    """Whether the creature "each OTHER creature you control" leaves out is one of yours
    the same unit raises by as much or more: the two raise every creature of yours. What
    that one gets beyond the others is left out: reads low."""
    return link.narrowed == _EACH_OTHER and any(
        lk.unit == link.unit
        and (lk.who, lk.side, lk.narrowed) == (_ONE, _YOURS, ())
        and lk.amount in (_FIXED, "")
        and not (lk.conditional or lk.parked)
        and (lk.power or 0) >= (link.power or 0)
        and (lk.toughness or 0) >= (link.toughness or 0)
        for lk in card_boost_links(card)
    )


def _raise_of_all(pump: tuple[BoostLink, ...]) -> int:
    """The power a pump of all gives by its numbers."""
    return max(0, sum(lk.power or 0 for lk in pump))


def _again(pump: tuple[BoostLink, ...]) -> bool:
    """Whether each creature a pump of all reaches deals its own power once more."""
    return any(_ITS_POWER_AGAIN & folded_keywords(lk) for lk in pump)


def _row_of_all(
    pump: tuple[BoostLink, ...], types: tuple[str, ...], board: Board
) -> list[str]:
    """[the row of ``trick_inputs`` a pump of all reads, by its power, whom it names and
    the speed of its spell, then its quick rows]. "Creatures target player controls" are
    read as yours, which no count of these rows held (:data:`ALL_AIMED`)."""
    power = _raise_of_all(pump) + (board.mean_power() if _again(pump) else 0)
    row, *quick = _counted_of_all(pump, types, power)
    aimed = [ALL_AIMED_ROW] if any(lk.of_a_chosen_player for lk in pump) else []
    again = [ALL_KEYWORD_ROW] if _again(pump) else []
    return [row, *quick, *aimed, *again]


def _counted_of_all(
    pump: tuple[BoostLink, ...], types: tuple[str, ...], power: float
) -> list[str]:
    """:func:`_row_of_all` for a pump of ``power`` that names your creatures."""
    read = trick_inputs()["read"]["all"]
    if power >= read["great_from_power"]:
        return [read["great"], ALL_GREAT_ROW]
    small = [ALL_SMALL_ROW] if power < read["counted_from_power"] else []
    if any(_ATTACKING in lk.narrowed for lk in pump):
        return [read["attacking"], ALL_ATTACKING_ROW, *small]
    instant = trick_inputs()["population"]["instant"] in types
    return [read["instant" if instant else "sorcery"], *small]


def _of_all(
    link: BoostLink, pump: tuple[BoostLink, ...], card: dict, board: Board
) -> Trick:
    """The reading of a spell that pumps every creature of yours (:func:`_for_all`): the
    row counted on such spells, ONCE a cast whatever it reaches, your creatures kept by
    the toughness it gives; one mode of a modal spell whole, for it is counted where
    the mode is the one read; a keyword alone, the parts it brings; a pump of one
    creature type, the part of it its creatures are (:func:`_part_of_its_type`)."""
    row, *rows = _row_of_all(pump, face_types(card, link.card), board)
    got = _read(link, card, board, row, _given_by(pump))
    kept = got.kept
    cells = trick_inputs()["rows"][row].get("saved_by_toughness")
    if cells and _raise_of_all(pump):
        toughness = sum(lk.toughness or 0 for lk in pump)
        nearest = min(map(int, cells), key=lambda t: abs(t - toughness))
        kept = cells[str(nearest)]["saved"] * got.times
        if cells[str(nearest)]["thin"] or toughness < nearest:
            rows.append(ALL_KEPT_ROW)
    kws = frozenset(k for lk in pump for k in folded_keywords(lk))
    if not _raise_of_all(pump):
        parts = _brought(kws)
        kept = kept if _KEPT in parts else 0.0
        got = replace(got, kills=got.kills if _KILLS in parts else 0.0)
    if kws & PROTECTIVE_KEYWORDS:
        kept = 0.0  # the creatures such a keyword keeps are the protection number's
        rows.append(RIDER_ROW)
    if "infect" in kws:
        rows.append(ALL_POISON_ROW)
    if link.key_units > 1:
        rows.append(MODAL_ROW)
    part = 1.0
    if _of_a_type(pump[0]):  # a spell's pump is of one type, or of all
        part = _part_of_its_type(pump[0], card, board)
        got = replace(
            got,
            inputs=(*got.inputs, (OF_ITS_TYPE, STATED)),
            marks=(*got.marks, TYPE_PART_LOW),
        )
    got = replace(
        got,
        kills=got.kills * part,
        kept=kept * part,
        damage=0.0 if "infect" in kws else got.damage * part,
        marks=(*got.marks, ALL_ONCE),
    )
    for name in rows:
        got = qp.marked(got, qp.row(name))
    return got


def _marks(link: BoostLink, card: dict, row: str) -> tuple[str, ...]:
    marks = [AS_PLAYED, KEPT_UNPRICED]
    if link.side == "either":
        marks.append(EITHER)
    if row in _POOLED_ROWS:
        marks.append(POOLED)
    faces = _faces(card, link)
    if any(lk.conditional for lk in card_boost_links(card) if lk.card in faces):
        marks.append(CONDITIONAL_RIDER)
    return tuple(marks)


def _casts(link: BoostLink, card: dict, board: Board, noted: list[str]) -> float:
    """A seen copy's expected casts over a game on ``board``: the shared use
    machinery's (``life_impact.uses`` over ``Board.arrival``), one a cast. Of a boost
    the card is discarded for, that line's own count (``own_casts.from_the_hand``)."""
    board = own_casts.from_the_hand(card, link, board)
    read = cast("BoostLink", reading(_as_life(link), card, board))
    profile = uses(
        _as_life(read), printed_value(card), board, stays_as(card), note=noted.append
    )
    return sum(q for _t, q in profile)


def rider(link: BoostLink, card: dict) -> bool:
    """Whether ``link`` is a second effect under a condition of its own, beside an
    unconditional one of the same unit that the numbers read: nobody sizes it, so it
    takes :data:`CONDITIONAL` and never the first effect's figure. What one payment
    buys with it ("If you do, ~ gets +2/+1 and creatures you control gain haste") is as
    conditional as it is."""
    return link.conditional and any(
        lk.unit == link.unit
        and one_turn(lk)
        and not (lk.conditional or lk.parked or lk.price)
        for lk in card_boost_links(card)
    )


def link_trick(link: BoostLink, card: dict, board: Board) -> Trick:
    """One one-turn link's :class:`Trick` on ``board``: 0 with its word where the
    run's population leaves it out (:func:`trick_row`), the pump part alone where a
    quick-pass row reads the word (:func:`_alone`)."""
    if lowers_beside_a_draw(link, card):
        return _lowered(link, card, board)
    if rider(link, card):
        got = _rider_part(link, card, board)
        got = got or Trick("", link.unit, link.ability, word=_rider_word(link, card))
    else:
        beside = _keyword_beside(link, card, board)
        got = beside or _unit_trick(link, card, board)
    got = got if got.row else _life_alone(link, card, board, got)
    if not got.row:
        return got
    there = _on_another(link, card, board)
    got = replace(got, life=_drained(link, got, card, board) * there)
    if got.life and link.who == _GROUP:
        got = qp.marked(got, qp.row(ALL_LIFE_ROW))
    return got


def lowers_beside_a_draw(link: BoostLink, card: dict) -> bool:
    """Whether a spell lowers one creature's power for the turn, not its toughness, and
    draws a card as well: learned (:func:`_lowered`). The card drawn is SURE: a draw
    that waits for a condition ("If you control a Wizard, draw a card") leaves a plain
    shrink. A whole side's loss of power has a reading of its own
    (``boost_impact.shrinks``); a mode's draw is another mode."""
    return (
        one_turn(link)
        and link.delivery == _SPELL
        and link.who == _ONE
        and link.side != _YOURS
        and link.key_units == 1
        and link.amount == _FIXED
        and (link.power or 0) < 0
        and link.toughness == 0
        and (not link.conditional or link.condition.startswith(INSTEAD))
        and trick_inputs()["population"]["cantrip"] in link.unit_effects
        and not any(
            drawn.conditional
            for drawn in card_draw_links(card)
            if drawn.unit == link.unit and drawn.route == _DRAW_ROUTE
        )
    )


def _lowered(link: BoostLink, card: dict, board: Board) -> Trick:
    """The power such a spell takes, per seen copy: its casts that resolve (the same as
    its draw's), each on the one creature it names, times the power it gives up, never
    more than the creature has: at 0 or less it deals no damage (CR 510.1a). Of two
    sizes, the second in the first one's place under a condition, each its share of the
    casts by turn."""
    others = [lk for lk in card_boost_links(card) if lk.unit == link.unit]
    second = next((lk for lk in others if lk.condition.startswith(INSTEAD)), None)
    holds = bi.rider_holds(second, card, board) if second is not None else None
    unread = qp.factor(qp.row(RIDER_ID)) if second is not None else 0.0

    def share(turn: int) -> float:
        met = holds(turn) if holds is not None else unread
        return met if link is second else 1 - met

    noted: list[str] = []
    spell = _as_life(qp.lifted(link))
    casts = uses(
        reading(spell, card, board),
        printed_value(card),
        board,
        stays_as(card),
        note=noted.append,
    )
    times = chance(spell, note=noted.append) * math.fsum(
        q * share(turn) for turn, q in casts
    )
    has = board.power_at_most[: -cast("int", link.power)]
    got = Trick(
        LOWERED_ROW,
        link.unit,
        link.ability,
        lowered=times * math.fsum(1 - none for none in has),
        times=times,
        inputs=(
            (LOWERED, STATED),
            *(
                (name, input_status(name, board, _as_life(link)) or STATED)
                for name in dict.fromkeys(noted)
            ),
        ),
        marks=(RIDER_MARK,) if link is second else (),
    )
    return qp.marked(got, qp.row(LOWERED_ROW))


def _life_alone(link: BoostLink, card: dict, board: Board, got: Trick) -> Trick:
    """``got``, a spell's lifelink no row of the run reads (beside a lasting counter, a
    protection keyword or with no raise): the casts of the run's other keywords, for the
    life they gain alone; its fights stay unread."""
    if (
        "lifelink" not in folded_keywords(link)
        or link.delivery != _SPELL
        or link.side == "theirs"
        or not _of_the_kind(link, card)
        or link.conditional
        or link.parked
    ):
        return got
    row = trick_inputs()["read"]["R2"]["other"]
    read = _read(link, card, board, row, _given_by((link,)), parts=())
    part = replace(read, marks=(LIFE_ALONE,))
    return qp.marked(part, qp.row(LIFE_ROW))


def _they_attack(card: dict, board: Board) -> float:
    """How many of your creatures attack on the turn a spell for all of them is cast:
    the attackers of a turn on which any attacks, by the turns ``card`` is cast."""
    rows = bi.arrival_rows(card, board)
    seen = sum(a for _turn, a in rows)
    there = sum(
        a * turn_events.attackers(turn, board, together=True) for turn, a in rows
    )
    return there / seen if seen else 1.0


def _of_the_kind(link: BoostLink, card: dict) -> float:
    """The share of your creatures a lifelink given to one KIND reaches ("Warrior
    creatures you control gain lifelink"): of the creatures that have come in by the
    turn the card is cast, those of the kind, in the decks of the sets that print it
    (``having.enters``); 1 for one with no kind, 0
    for a narrowing no file holds and for tokens of the kind the card itself makes to
    attack at once (Midnight Mayhem's Gremlins: ``boost_impact.made_lifelink``)."""
    if not link.narrowed:
        return 1.0
    (kind, *more) = link.narrowed
    subtype, _, name = kind.partition(":")
    made = "haste" in folded_keywords(link) and makes_token(card, name)
    if more or made or subtype != "Subtype":
        return 0.0
    turn = round(LIMITED.arrival.read_turn(printed_value(card)))
    came = [
        having.enters(having.ENTERS + one) if one else None
        for one in (kind, having.CREATURE)
    ]
    if None in came:
        return 0.0
    of_kind, all_of_them = (
        math.fsum(cast("Any", row)["own"]["mean"][:turn]) for row in came
    )
    return min(1.0, of_kind / all_of_them)


def _drained(link: BoostLink, got: Trick, card: dict, board: Board) -> float:
    """The life a one-turn lifelink gains you ("Damage dealt by a source with lifelink
    causes that source's controller ... to gain that much life", CR 702.15b), per seen
    copy: the casts of the row ``got`` reads, the share of them whose creature deals its
    damage that turn (row :data:`LIFE_ROW`), the power of your average creature with all
    the use gives it (:func:`_power_given`); given to all, of each that attacks
    (:func:`_they_attack`)."""
    if "lifelink" not in folded_keywords(link) or link.side == "theirs":
        return 0.0
    casts = (
        _of_the_kind(link, card)
        * trick_inputs()["rows"][got.row]["cast_share"]
        * got.times
    )
    if link.who == _GROUP:
        # each attacker's life, in place of the mean count a pump-all's fight reads
        counted = _attackers(board) if (ATTACKERS, STATED) in got.inputs else 1.0
        casts *= _they_attack(card, board) / counted
    power = board.mean_power() + _power_given(link, card, board)
    return casts * qp.factor(qp.row(LIFE_ROW)) * power


def _power_given(link: BoostLink, card: dict, board: Board) -> int:
    """The power a creature gets from the use that gives it ``link``'s keyword: every
    raise, for the turn or for good (a counter, a Role), on whichever line of the spell,
    that is on it, may be on it (another "target creature", CR 115.3) or is on
    all of yours; on an option read alone (``card_reads.part_of``) too, for what the use
    does whatever is chosen comes with each option. Left out, LOW: a raise under a
    condition of its own, an X or a count, and one on a single creature beside a keyword
    for all."""

    def on_it(lk: BoostLink) -> bool:
        if lk.who == _GROUP:
            return lk.side == _YOURS and lk.narrowed in ((), link.narrowed)
        apart = lk.others or link.others
        return link.who == lk.who and (lk.acts_on == link.acts_on or not apart)

    given = sum(
        (_raised(lk, card, board).power or 0) * (lk.count or 1)
        for lk in card_boost_links(whole(card))
        if lk.ability == link.ability
        # the loyalty abilities of a planeswalker share one key and one use a turn (CR
        # 606.3): no use does two
        and (lk.unit == link.unit or not link.loyalty_ability)
        and not another_option(lk, link)
        and lk.side in _SIDES
        and (not lk.conditional or lk.condition == link.condition)
        and not lk.parked
        and on_it(lk)
    )
    return max(0, given)


def _rider_word(link: BoostLink, card: dict) -> str:
    """Why a second effect under a condition adds no figure: the two zeros chosen, else
    :data:`CONDITIONAL`."""
    if _haste_only(link):
        return RIDER_HASTE
    of_all = link.who == _GROUP and not (link.power or link.toughness or link.narrowed)
    if of_all and _for_all(link, card):
        return RIDER_POOLED
    row, both = (trick_row(link, card, met=met)[0] for met in (False, True))
    return RIDER_POOLED if row and row == both else CONDITIONAL


def _haste_only(link: BoostLink) -> bool:
    return folded_keywords(link) == {"haste"} and not (link.power or link.toughness)


def _rider_share(link: BoostLink, card: dict, board: Board, unread: float) -> float:
    """How often the condition of a second effect holds: the counted chance on the
    turns the card is cast (``boost_impact.rider_holds``), else ``unread``."""
    there = bi.rider_holds(link, card, board)
    if there is None:
        return unread
    read = cast("BoostLink", reading(_as_life(qp.lifted(link)), card, board))
    casts = uses(_as_life(read), printed_value(card), board, stays_as(card))
    every = sum(q for _t, q in casts)
    return sum(q * there(t) for t, q in casts) / every if every else unread


def _rider_part(link: BoostLink, card: dict, board: Board) -> Trick | None:
    """What a second effect under a condition adds to the pump it rides on: the row of
    the two together less the pump's own, never below 0, at the board's one condition
    value (``data/quick_pass.json``, R2B.second); ``None`` where one of the two has no
    row."""
    first = next(
        (
            lk
            for lk in card_boost_links(card)
            if lk.unit == link.unit
            and one_turn(lk)
            and not (lk.conditional or lk.parked)
        ),
        None,
    )
    if (alone := _keyword_beside(link, card, board)) is not None:
        row = qp.row(RIDER_ID)
        share = _rider_share(link, card, board, qp.factor(row))
        return qp.marked(_shared(alone, share), row)
    if first is None or link.who != first.who or link.narrowed:
        return None
    held = _unit_trick(first, card, board, met=True)
    plain = _unit_trick(first, card, board)
    if not plain.row and _haste_only(first):
        # haste alone is the arrival attack's: the P/T beside it reads its own row (as
        # row B6b.6 reads a pump whose only keyword is haste)
        band = _band((link.power or 0) + (link.toughness or 0))
        if not band:
            return None
        row = trick_inputs()["read"]["R1"][band]
        held = _read(link, card, board, row, _given_by((link,)))
    elif not (held.row and plain.row) or held.row == plain.row:
        return None
    row = qp.row(RIDER_ID)
    share = _rider_share(link, card, board, qp.factor(row))
    part = replace(
        held,
        unit=link.unit,
        ability=link.ability,
        kills=max(held.kills - plain.kills, 0),
        kept=max(held.kept - plain.kept, 0),
        damage=max(held.damage - plain.damage, 0),
        marks=(*held.marks, RIDER_MARK),
    )
    return qp.marked(_shared(part, share), row)


def _shared(part: Trick, share: float) -> Trick:
    """``part`` on ``share`` of its casts."""
    return replace(
        part,
        kills=part.kills * share,
        kept=part.kept * share,
        damage=part.damage * share,
        times=part.times * share,
    )


def _left_out(link: BoostLink, card: dict) -> tuple[BoostLink, ...]:
    """The effects whose figure leaves out the keyword ``link`` gives ONE creature: a
    pump of all your creatures of the same unit, whose row knows no keyword of one of
    them; or a keyword of another of the run's groups on that creature, whose row the
    two read ("gains double strike ... also gains trample"). Often none."""
    group = _group(folded_keywords(link))
    alone = link.who == _ONE and not link.narrowed and _keyword_only(link)
    if not alone or group not in qp.row(KEYWORD_ROW)["parts"]:
        return ()
    beside = [lk for lk in _pump(link, card, alone=True) if lk != link]
    of_all = (_for_all(lk, card) for lk in beside if lk.who == _GROUP)
    if pump := next(filter(None, of_all), ()):
        return pump
    ones = tuple(lk for lk in beside if lk.who == _ONE and not lk.parked)
    both = _group(_given_by((link, *ones)).keywords)
    return () if both == group else ones


def _keyword_beside(link: BoostLink, card: dict, board: Board) -> Trick | None:
    """What a keyword alone adds beside effects whose figure leaves it out
    (:func:`_left_out`): what the run counted of that keyword on a pump of their size,
    less a plain pump's of that size, never below 0, only the events the keyword brings;
    where they raise nothing, on the least pump counted with it."""
    if not (first := _left_out(link, card)):
        return None
    read, rows = trick_inputs()["read"], trick_inputs()["rows"]
    kws = folded_keywords(link)
    row = read["R2"][_group(kws)]
    given = replace(_given_by(first), keywords=kws)
    if not sum(map(_raise, first)):
        cells = rows[row]["split"].get("by_keyword", {})
        counted = [
            int(power)
            for k in kws
            for power, cell in cells.get(k, {}).items()
            if cell.get("read")
        ]
        least = min(counted, default=1)
        given = replace(given, power=least, toughness=least)
    band = _band((given.power or 0) + (given.toughness or 0))
    parts = _brought(kws)
    held = _read(link, card, board, row, given, parts=parts)
    plain = replace(given, keywords=frozenset())
    bare = _read(link, card, board, read["R1"][band], plain, parts=parts)
    got = replace(
        held,
        kills=max(held.kills - bare.kills, 0.0),
        kept=max(held.kept - bare.kept, 0.0),
        damage=max(held.damage - bare.damage, 0.0),
        marks=(*held.marks, KEYWORD_BESIDE),
    )
    return qp.marked(got, qp.row(KEYWORD_BESIDE_ROW))


def bites(link: BoostLink, card: dict) -> bool:
    """Whether the creature of yours ``link`` pumps is the one the same cast then has
    deal its damage to an opposing creature (a bite) or fight it (CR 701.14a), in the
    order written (CR 608.2c): the same ability and the same mode. Two creatures that
    each deal their power (Tandem Takedown) are no ``bite`` to the removal number, whose
    amount says it (:data:`how_many.POWER`)."""
    return (
        link.delivery == _SPELL
        and link.who == _ONE
        and link.side == _YOURS
        and any(
            (
                lk.bite
                or lk.route == "fight"
                or (lk.amount_at and lk.amount_at[0] == how_many.POWER)
            )
            and (lk.ability, lk.option) == (link.ability, link.option)
            for lk in card_leave_links(whole(card))
        )
    )


def beside_a_shrink(link: BoostLink, card: dict) -> bool:
    """Whether the spell raises one creature of yours and, by an instruction of its own
    that names its own target (CR 115.3), lowers another ("target creature you control
    gets +1/+1 and target creature an opponent controls gets -1/-1"): the lowered one is
    the removal number's, which says nothing of the raised one."""
    leaves = [
        lk
        for lk in card_leave_links(whole(card))
        if lk.card == link.card and lk.role == "effect"
    ]
    return (
        link.delivery == _SPELL
        and link.who == _ONE
        and link.side in _SIDES
        and not (link.conditional or link.parked or link.back_face)
        and min(link.power or 0, link.toughness or 0) >= 0 < _raise(link)
        and bool(leaves)
        and all(lk.route == "shrink" and lk.acts_on != link.acts_on for lk in leaves)
    )


def _given(link: BoostLink, card: dict, board: Board) -> float | None:
    """How often the cast gives the pump of :func:`_before_a_bite`: 1; the chance of its
    condition on the turns the card is cast (:func:`_rider_share`); of a kind of
    permanent whose mana it counts ("for each mana from a Treasure spent"), that you
    have one; what is left of it where an "instead" of the same unit takes its place.
    ``None`` for a condition the quick pass leaves out and nobody counts, and for one a
    counter of the same unit asks too: whose it is the parse does not say ("Put a
    counter on it if its power is 4 or greater. Then that creature gets +1/+1")."""
    row = qp.row(BITE_ROW)
    beside = [
        lk for lk in card_boost_links(card) if lk.unit == link.unit and lk != link
    ]
    if link.counts.startswith(how_many.MANA_FROM):
        kind = link.counts.removeprefix(how_many.MANA_FROM)
        link = replace(link, asks=(kind, 1, False), conditional=True)
    elif link.conditional and (
        any(lk.condition == link.condition for lk in beside)
        or (bi.rider_holds(link, card, board) is None and not qp.admits(link))
    ):
        return None
    if link.conditional:
        return _rider_share(link, card, board, qp.factor(row))
    for lk in beside:
        if any((one.kind, one.arm) == ("instead", "taken") for one in lk.branch):
            return 1 - _rider_share(lk, card, board, qp.factor(row))
    return 1.0


def _before_a_bite(link: BoostLink, card: dict, board: Board, word: str) -> Trick:
    """A pump the same spell gives before its bite or fight (:func:`bites`), row
    :data:`BITE_ROW`: the LIFE part alone of the run's row for that pump, at the speed
    of its spell (:data:`SORCERY_ROW`). What it adds to the kill is
    in the counted share of such spells already (``impact.SPELL_FIGHT_SHARE``: half of
    those counted pump), so the row's kills and kept are left out. One power, under the
    run's bands, reads the stated cell of one power (:data:`ONE_POWER_ROW`). A raise of
    no power is a zero (CR 510.1a: combat damage is equal to power): counted in the
    fight."""
    none = Trick("", link.unit, link.ability, word=word)
    if link.back_face or link.parked:
        return replace(none, word=_alone_word(link) or word)
    if folded_keywords(link) <= _DEALS_NO_MORE:
        # "+1/+0 and gains vigilance": the life part is the raise's alone
        link = replace(link, keywords=())
    small = _no_band_beside(link, bites=True)
    if small and not link.power:
        return replace(none, word=SMALL_PUMP)
    pump = _raised(link, card, board)
    row, sized = (_lowest_row(), "") if small else _wide_row((pump,))
    parts = _row_parts(sized, folded_keywords(pump))
    if row and pump.amount == _FIXED and not (pump.power or parts):
        return replace(none, word=FIGHTS)
    share = _given(link, card, board)
    if not row or share is None or (parts and "damage" not in parts):
        return none
    rows = [BITE_ROW, *([sized] if sized else [])]
    inputs = [] if share == 1 else [(BITE_SHARE, STATED)]
    if trick_inputs()["population"]["instant"] not in face_types(card, link.card):
        rows.append(SORCERY_ROW)
    got = _read(link, card, board, row, _given_by((pump,)), parts=(_DAMAGE,))
    got = replace(
        got,
        damage=got.damage * share,
        times=got.times * share,
        inputs=(*got.inputs, *inputs),
        marks=(*got.marks, BITE_MARK),
    )
    for name in rows:
        got = qp.marked(got, qp.row(name))
    return got


def _freed(link: BoostLink, card: dict, board: Board) -> Trick | None:
    """Trample for the attackers a creature blocked, by the spell that removes that
    creature (row :data:`FREED_ROW`): blocked with no creature left to block them, they
    would assign no damage (CR 510.1c); with trample all of it goes to the player (CR
    702.19d): your average creature's power for each blocker the removal number counts.
    ``None`` for any other link."""
    if folded_keywords(link) != {"trample"} or link.narrowed != _ITS_BLOCKED:
        return None
    removed = math.fsum(
        card_link_impact(card, lk, board, "theirs")
        for lk in card_leave_links(card)
        if lk.ability == link.ability and _BLOCKER in lk.narrowed
    )
    if not removed:
        return None
    got = Trick(
        FREED_ROW,
        link.unit,
        link.ability,
        damage=removed * board.mean_power(),
        inputs=((FREED, STATED),),
    )
    return qp.marked(got, qp.row(FREED_ROW))


def _unit_trick(
    link: BoostLink, card: dict, board: Board, *, met: bool = False
) -> Trick:
    if pump := _for_all(link, card):
        return _of_all(link, pump, card, board)
    row, word = trick_row(link, card, met=met)
    if not row and link_word(link) == ONE_TURN_WORD:
        if bites(link, card):
            return _before_a_bite(link, card, board, word)
        if word == WITH_REMOVAL and beside_a_shrink(link, card):
            # read as beside any other effect: the raise alone, on its one creature
            apart = _pumped((link,), 1, link, card, board, NOT_ALONE)
            return apart or Trick("", link.unit, link.ability, word=word)
        if (freed := _freed(link, card, board)) is not None:
            return freed
    if not row:
        # modes taken together: on one creature or on one each (:func:`_wide`)
        several = word == MODAL and len(_each_creatures(link, card)) > 1
        alone = word in _ALONE and not several
        got = _alone(link, card, board, met=met) if alone else None
        if got is None and word in _WIDE:
            got = _wide(link, card, board, word)
        if got is None and word == HASTE_WORD and link.base_set:
            # "becomes a 4/4 with haste": a raise of a creature already there
            got = _wide(link, card, board, HASTE_RIDER)
        if got is None and word == MODAL:
            got = _of_a_chain(link, card, board)
            if got is None and _no_band_beside(link):
                return Trick("", link.unit, link.ability, word=SMALL_PUMP)
        if got is not None:
            word = _alone_word(link)
        return (
            got
            if got is not None and not word
            else Trick("", link.unit, link.ability, word=word)
        )
    pump = _pump(link, card, met=met)
    return _read(link, card, board, row, _with_laid(_given_by(pump), pump, card))


def _no_band_beside(link: BoostLink, *, bites: bool = False) -> bool:
    """A mode's pump under the run's smallest band, or one before its own spell's bite
    (``bites``), beside another effect that is read by itself ("+1/+0 and can't be
    blocked"): its zero answer (G714)."""
    size = (link.power or 0) + (link.toughness or 0)
    return (
        (bites or own_choice(link.option) is not None)
        and link.amount == _FIXED
        and not link.keywords
        and size > 0
        and not _band(size)
        and len(set(link.unit_effects)) > 1
    )


def _of_a_chain(link: BoostLink, card: dict, board: Board) -> Trick | None:
    """The quick pass's two readings of a mode or a later instruction that the run's
    rows hold in another form (row :data:`CHAIN_ROW`): a base size set BELOW your
    average creature's, on a creature an opponent may control, is a fight won as by a
    pump of the difference; a second keyword the spell's own creature gets under a
    condition ("Delirium -- that creature gains double strike") adds its opponent's
    life alone, at the counted chance of the condition, else on the row's ladder step,
    less what the first strike it stands in place of deals on those casts (the kills are
    the first keyword's, one measured group): a part beside the first's
    (:data:`RIDER_MARK`)."""
    row = qp.row(CHAIN_ROW)
    if link.base_set and link.who == _ONE and link.side in ("either", "theirs"):
        less = _raised(link, card, board, down=True)
        # what it loses in power is as toughness for yours, and the other way about
        given = Given(-(less.toughness or 0), -(less.power or 0))
        low = cast("int", given.power) + cast("int", given.toughness)
        band = _band(low) if low > 0 else ""
        if not band:
            return None
        lost = trick_inputs()["read"]["R1"][band]
        got = _read(link, card, board, lost, given, parts=(_KILLS, _KEPT))
        return qp.marked(got, row)
    step = row["things"].get(link.condition)
    if not step or folded_keywords(link) != {"doublestrike"}:
        return None
    strike = trick_inputs()["read"]["R2"]["strike"]
    got = _read(link, card, board, strike, _given_by((link,)), parts=(_DAMAGE,))
    first = math.fsum(
        link_trick(lk, card, board).damage
        for lk in card_boost_links(card)
        if lk.acts_on == link.acts_on
        and lk.ability == link.ability
        and "firststrike" in folded_keywords(lk)
        and one_turn(lk)
        and not lk.conditional
    )
    share = _rider_share(link, card, board, qp.step(step))
    more = max(got.damage - first, 0.0) * share
    got = replace(got, damage=more, marks=(*got.marks, RIDER_MARK))
    return qp.marked(got, row)


def _alone_word(link: BoostLink) -> str:
    """The word a link keeps that a quick-pass row would read alone but must not: a
    link on a face the card reaches only by transforming (:data:`BACK_FACE`) and a
    narrowed pick the trick rows have no column for (``boost_impact.NARROWED_PICK``);
    ``""`` where the row reads it."""
    if link.back_face:
        return BACK_FACE
    return bi.NARROWED_PICK if link.who == _ONE and link.narrowed else ""


def _brought(kws: frozenset[str]) -> tuple[str, ...]:
    """The events a keyword brings with no power and no toughness beside it (row
    :data:`KEYWORD_ROW`): first strike kills and keeps, evasion deals; none for one the
    row leaves out (reach, lifelink, vigilance)."""
    parts = qp.row(KEYWORD_ROW)["parts"]
    return tuple(
        parts.get("doublestrike" if "doublestrike" in kws else _group(kws), ())
    )


def _kept(row: str, given: Given, *, slow: float = 0) -> tuple[float, str]:
    """(your creatures kept by what the pump gives, a copy seen of ``row``; the quick
    row of a stand-in). A row cut by strike keyword too reads the cell of the keyword,
    double strike before first strike, at the nearest toughness counted with it. Else
    the row's own toughness cell, its row pooled's, a plain pump's where neither was
    counted, or a pump of all's (``kept_from``). ``slow`` of its casts, a sorcery's,
    answer no spell and come before blocks (CR 307.1): their toughness keeps what it was
    counted to on the sorceries that pump all, no creature where fewer were kept
    (:data:`SORCERY_ROW`, its word)."""
    rows, edges = trick_inputs()["rows"], trick_inputs()["read"]["steps"]
    toughness = given.toughness
    at = str(max(e for e in edges if toughness is None or e <= toughness))
    for kw, cells in sorted(rows[row]["split"].get("saved_by_keyword", {}).items()):
        if kw not in given.keywords:
            continue
        counted = [int(t) for t, cell in cells.items() if cell["read"]]
        if not counted:
            continue
        near = min(counted, key=lambda t: (abs(t - int(at)), t))
        stand = "" if near == int(at) else GAVE_MORE_ROW
        if near < int(at):
            stand = GAVE_LESS_ROW
        return cells[str(near)]["saved"], stand
    slow = slow if at != str(min(edges)) else 0
    of_sorceries = rows[trick_inputs()["read"]["all"]["sorcery"]]["saved_by_toughness"]
    slowly = slow * max(of_sorceries[at]["saved"], 0.0) if slow else 0.0
    if slow == 1:
        return slowly, ""
    name = rows[row]["split"]["kept_from"][at]
    holder = rows[name]
    of_all = "split" not in holder
    cells = (holder if of_all else holder["split"])["saved_by_toughness"]
    # a row of another kind stands in; a band's row pooled is its own kind
    borrowed = of_all or not row.startswith(name)
    kept = slowly + (1 - slow) * cells[at]["saved"]
    return kept, KEPT_OF_PLAIN_ROW if borrowed else ""


def _dealt(row: str, given: Given) -> tuple[Mapping[str, Any], str]:
    """(the cell that holds what a pump of that power, and in a row split by keyword of
    that keyword, kills and deals; the quick row of a stand-in, by which way it errs):
    the nearest power counted, and the row pooled where no pump of the kind was."""
    pooled = trick_inputs()["rows"][row]
    split, power = pooled["split"], given.power
    if "by_power" in split:
        cells = split["by_power"]
        if power == 0:
            return cells[min(cells)], GAVE_MORE_ROW
        edges = trick_inputs()["read"]["steps"]
        at = str(max(e for e in edges if power is None or e <= power))
        if at in cells and cells[at]["read"]:
            return cells[at], ""
        if between := split.get("between_powers", {}).get(str(power)):
            return between, ONE_POWER_ROW
        return pooled, GAVE_MORE_ROW
    held = [c for kw, c in split["by_keyword"].items() if kw in given.keywords]
    if power is None:
        every = [c["all"] for c in held] or [pooled]
        return max(every, key=lambda c: c[_DAMAGE]), ""
    if not held:
        more = power < split["mean_power"]
        return pooled, GAVE_MORE_ROW if more else GAVE_LESS_ROW
    gave = min(power, max(trick_inputs()["read"]["keyword_steps"]))
    near = [
        min(
            (int(at) for at, cell in c.items() if cell.get("read")),
            key=lambda at: (abs(at - gave), at),
        )
        for c in held
    ]
    # two evasions at once: the better of the two (LOW)
    cell, at = max(
        ((c[str(at)], at) for c, at in zip(held, near, strict=True)),
        key=lambda one: one[0][_DAMAGE],
    )
    if at == gave:
        return cell, ""
    return cell, GAVE_MORE_ROW if at > gave else GAVE_LESS_ROW


def _events(
    row: str, given: Given, parts: Collection[str], *, slow: float = 0
) -> tuple[dict[str, float], tuple[str, ...]]:
    """(``parts`` of the three events a copy seen of ``row``, for what the pump gives,
    0 for the others; the quick rows of the stand-ins they read). A pump of no power
    kills and deals only what its keyword brings (CR 510.1a)."""
    pooled = trick_inputs()["rows"][row]
    got = {_KILLS: pooled["kills"], _KEPT: pooled["saved"], _DAMAGE: pooled["damage"]}
    stands: list[str] = []
    if "split" in pooled:
        got[_KEPT], stand = _kept(row, given, slow=slow)
        stands += [stand] if _KEPT in parts else []
        cell, stand = _dealt(row, given)
        dealt = {_KILLS, _DAMAGE} & set(parts)
        if given.power == 0:
            dealt &= set(_brought(given.keywords))
        for one in (_KILLS, _DAMAGE):
            got[one] = cell[one] if one in dealt else 0.0
        stands += [stand] if dealt else []
    events = {one: got[one] if one in parts else 0.0 for one in _PARTS}
    return events, tuple(filter(None, stands))


def _by_its_attack(given: Given, board: Board) -> float:
    """What a cast before attacks deals more by an evasion it gives (CR 307.1, 702.9b):
    your average creature attacks that turn with all it was given, less what it would
    have dealt anyway, attacking as often as one of yours does (``Board.attack_rate``),
    each less the attacks blocked at its size (``body_presence.blocked_share``)."""
    power = board.mean_power()
    size = round(power)
    plain = CreatureBody(power=size, toughness=size)
    evades = replace(
        plain,
        flying="flying" in given.keywords,
        keywords=given.keywords & _AVOIDS_BLOCKS,
    )
    dealt = (1 - bp.blocked_share(evades)) * (power + (given.power or 0))
    anyway = board.attack_rate * (1 - bp.blocked_share(plain)) * power
    return max(0.0, dealt - anyway)


def _read(
    link: BoostLink,
    card: dict,
    board: Board,
    row: str,
    given: Given,
    *,
    parts: Collection[str] = _PARTS,
) -> Trick:
    """``parts`` of the row's events per seen copy for what the pump gives
    (:func:`_events`), times ``board``'s casts of a seen copy over limited's printed
    ones (1 on limited for a card with no cut of its own; less for a mode that asks more
    mana than the card, :func:`_as_printed`); a card's own casts (``own_casts``) over
    the casts inside the row's events."""
    slow = _slowly(card, link)
    events, stands = _events(row, given, parts, slow=slow)
    evades = link.who == _ONE and given.keywords & _AVOIDS_BLOCKS
    if slow and evades and _DAMAGE in parts:
        a_copy = trick_inputs()["rows"][row]["cast_share"] * _by_its_attack(
            given, board
        )
        events[_DAMAGE] = slow * a_copy + (1 - slow) * events[_DAMAGE]
        stands = (*stands, SLOW_EVASION_ROW)
    inputs: list[tuple[str, str]] = [(PER_CAST, MEASURED), (CARRIED_CASTS, STATED)]
    measured = _measured(board)
    noted: list[str] = []
    here = _casts(link, card, board, noted)
    if own_casts.are_read(board):
        # over the casts inside the row's events, those of a seen copy of its cards
        there = trick_inputs()["rows"][row]["cast_share"]
    else:
        there = _casts(link, _as_printed(card), LIMITED, [])
    times = here / there if there else float(measured)
    if not measured:
        inputs = [
            (PER_CAST, CARRIED),
            (CARRIED_CASTS, STATED),
            (TIMING_MIX, CARRIED),
            (CASTS, STATED),
        ]
        inputs += [
            (name, input_status(name, board, _as_life(link)) or STATED)
            for name in dict.fromkeys(noted)
        ]
    got = Trick(
        row,
        link.unit,
        link.ability,
        kills=events[_KILLS] * times,
        kept=events[_KEPT] * times,
        damage=events[_DAMAGE] * times,
        times=times,
        status=STATED,
        inputs=tuple(dict.fromkeys(inputs)),
        marks=_marks(link, card, row),
    )
    for name in dict.fromkeys(stands):
        got = qp.marked(got, qp.row(name))
    return got


def _as_printed(card: dict) -> dict:
    """``card`` at its printed mana, whose casts the rows count, where it is read for a
    mode with a cost of its own (tiered's {6}{G} on top of {G}, CR 702.183a)."""
    way = split_id(str(card.get("oracle_id") or ""))[1]
    printed = str(card.get("mana_cost") or "").partition(" // ")[0]
    if picks_of(way)[0] != MODES or not printed:
        return card
    return {**card, "cmc": cost_mana_value(printed)}


def _alone(
    link: BoostLink, card: dict, board: Board, *, met: bool = False
) -> Trick | None:
    """The quick pass's reading of a modal or chained spell's pump, a pump-all no
    count holds (:func:`_for_all`) or a pump beside another effect: its pump part alone
    (:func:`trick_row` with ``alone``) and, for a pump-all, times the
    creatures it reaches that attack; ``None`` where the part alone is still outside
    the run."""
    row, _word = trick_row(link, card, alone=True, met=met)
    if not row:
        return None
    word = trick_row(link, card, met=met)[1]
    factor = 1.0
    inputs: list[tuple[str, str]] = []
    if link.who == _GROUP:
        factor *= max(1.0, board.your_creatures * board.attack_rate)
        inputs.append((ATTACKERS, STATED))
    # the creature a protective rider keeps is the save's
    parts = (_KILLS, _DAMAGE) if word == PROTECTIVE_RIDER else _PARTS
    pump = _pump(link, card, alone=True, met=met)
    given = _with_laid(_given_by(pump), pump, card)
    got = _read(link, card, board, row, given, parts=parts)
    if word == PROTECTIVE_RIDER and not (got.kills or got.damage):
        return Trick("", link.unit, link.ability, word=NO_POWER)
    got = replace(
        got,
        kills=got.kills * factor,
        kept=got.kept * factor,
        damage=got.damage * factor,
        times=got.times * factor,
        inputs=(*got.inputs, *inputs),
        marks=(*got.marks, ALONE_MARK),
    )
    return qp.marked(got, qp.row(_ALONE[word]))


def _reaches(link: BoostLink) -> bool:
    """Whether a pump-all's link reaches your creatures as the count of attackers
    reads them: yours (or everyone's that attack: on your turn, yours), with no
    narrowing but :data:`_REACHED`'s, or every one but a kind (:func:`_all_but`)."""
    yours = link.side == _YOURS or _ATTACKING in link.narrowed
    known = link.narrowed in _REACHED or _all_but(link) is not None
    return link.who == _GROUP and yours and known


def _all_but(link: BoostLink) -> float | None:
    """The share of the creatures decks play that are not of the one kind a pump-all
    leaves out ("non-Human creatures you control"), ``None`` for any other narrowing."""
    left_out = len(link.narrowed) == 1 and link.narrowed[0].startswith("Non:")
    return having.creature_share(link.narrowed[0], 1) if left_out else None


def _wide_pump(
    link: BoostLink, card: dict, *, reached: Callable[[BoostLink], bool] | None = None
) -> tuple[BoostLink, ...]:
    """The links of ``link``'s unit that :func:`_wide` reads as its pump: a
    pump-all's where the unit has one (its riders on fewer creatures left out:
    reads low), else the ones on one creature; none where the unit is no instant's
    or sorcery's, shares its cast with a removal, or has only links outside the
    reading (a condition, a type of creature, a parked one). With ``reached``, the links
    of that reach alone."""
    pop = trick_inputs()["population"]
    types = set(face_types(card, link.card))
    if (
        link.back_face
        or not {pop["instant"], pop["sorcery"]} & types
        or _THEFT in link.unit_effects
    ):
        return ()
    held = [
        lk
        for lk in card_boost_links(card)
        if _of_one_cast(lk, link, card)
        and one_turn(lk)
        and not (lk.conditional or lk.parked)
    ]
    if (
        any(lk.delivery != _SPELL for lk in held)
        or any((lk.toughness or 0) < 0 for lk in held)
        or _LEAVE in other_families(card, _faces(card, link), link.unit)
    ):
        return ()
    ones = tuple(
        lk for lk in held if lk.who == _ONE and lk.side in _SIDES and not lk.narrowed
    )
    if reached is not None:
        return tuple(lk for lk in held if reached(lk))
    # a second pick is another creature: never summed with the first
    return tuple(lk for lk in held if _reaches(lk)) or (
        tuple(lk for lk in ones if not lk.others) or ones
    )


def _raised(
    link: BoostLink, card: dict, board: Board, *, down: bool = False
) -> BoostLink:
    """A link that sets a base power and toughness as the raise it is on your average
    creature of its cast turns (none where that is as large; ``down``: below 0): in all
    by the two together, of which the power by the average power."""
    if not link.base_set:
        return link
    cells = bi.boost_inputs()["mix"]["board"]
    seen = total = 0.0
    for turn, a in bi.arrival_rows(card, board):
        cell = cells[str(min(turn, max(map(int, cells))))]
        for fly in ("flying", "neither"):
            for key, share in cell[fly].items():
                seen += a * share
                total += a * share * bi.size_in(key)
    rise = round(sum(link.base_set) - total / seen) if seen else 0
    power = round(link.base_set[0] - board.mean_power())
    if down:
        power = max(rise, min(0, power))
    else:
        rise = max(0, rise)
        power = min(rise, max(0, power))
    return replace(link, power=power, toughness=rise - power, amount=_FIXED)


def _lowest_row() -> str:
    """The inputs row of the smallest band: its cells by power hold the stated one of
    one power, which no band holds (:data:`ONE_POWER_ROW`)."""
    read = trick_inputs()["read"]
    _lowest, band = min(read["bands"])
    return read["R1"][band]


def _wide_row(pump: tuple[BoostLink, ...]) -> tuple[str, str]:
    """(the inputs row one creature's pump outside the run reads, its size's quick row):
    an X, counted or doubled amount its row over all sizes (:data:`AMOUNT_ROW`), a
    keyword with a P+T under the run's bands its keyword's (:data:`KEYWORD_ROW`), a
    power shrink the row of its size (:data:`SHRINK_ROW`), any other its own band's
    (``""``); ``("", "")`` where none reads it."""
    read = trick_inputs()["read"]
    kws = frozenset(k for lk in pump for k in folded_keywords(lk))
    raises = any(lk.power or lk.toughness for lk in pump)
    if raises:
        kws -= {"haste"}
    if kws & PROTECTIVE_KEYWORDS or kws == {"haste"}:
        return "", ""
    keyed = read["R2"][_group(kws)] if kws else ""
    if any(lk.amount not in (_FIXED, "") for lk in pump):
        return keyed or "R1", AMOUNT_ROW
    sizes = [_raise(lk) for lk in pump]
    if min(sizes) < 0:
        band = _band(-sum(sizes))
        return (read["R1"][band], SHRINK_ROW) if band and not kws else ("", "")
    band = _band(sum(sizes))
    if band:
        return keyed or read["R1"][band], ""
    known = kws and _group(kws) in qp.row(KEYWORD_ROW)["parts"]
    return (keyed, KEYWORD_ROW) if known else ("", "")


def _row_parts(sized: str, kws: frozenset[str]) -> tuple[str, ...] | None:
    """The events the quick row of a size lets a pump of keywords ``kws`` read
    (``None``: every one)."""
    parts = qp.row(sized).get("parts") if sized else None
    return _brought(kws) if isinstance(parts, dict) else parts and tuple(parts)


def keeps_it_whole(link: BoostLink) -> bool:
    """Whether a spell gives one creature a keyword alone whose row keeps no creature
    (:data:`KEYWORD_ROW`: evasion's damage) and prevents the combat damage to it as
    well: its creature is kept (:data:`UNHARMED_ROW`)."""
    parts = qp.row(KEYWORD_ROW)["parts"].get(_group(folded_keywords(link)), (_KEPT,))
    return (
        link.unharmed
        and one_turn(link)
        and link.delivery == _SPELL
        and link.who == _ONE
        and link.side in _SIDES
        and link.key_units == 1
        and not (link.conditional or link.parked or link.narrowed or link.back_face)
        and _keyword_only(link)
        and _KEPT not in parts
    )


def _wide(link: BoostLink, card: dict, board: Board, word: str) -> Trick | None:
    """The quick pass's reading of a pump the run left out for its speed, its
    targets, its amount, its bare keyword or its direction (slice B6): the run's
    row for what it gives (:func:`_wide_row`), times the creatures it reaches and
    only the parts its row keeps; ``None`` where none reads it.
    Raises that each name a target may name ONE creature for all of them or a creature
    for each (CR 115.3), and are read at the better of the two (:func:`_rank`): one pump
    of all they give together, or each by its own power and toughness, both done as the
    spell resolves (CR 608.2c), a further one where a further creature attacks. One on
    ANOTHER creature ("up to one other target creature gets +1/+1") has only that."""
    pumps = _each_creatures(link, card)
    if len(pumps) <= 1:
        # a modal spell's targets are counted over its modes; a mode's own instruction
        # says how many it is on (``BoostLink.each_of``)
        targets = link.targets if link.key_units == 1 else 1
        return _pumped(_wide_pump(link, card), targets, link, card, board, word)
    any_of_them = tuple(pump for pump in pumps if not pump[0].others)
    of_one = tuple(lk for pump in any_of_them for lk in pump)
    ways = [pumps]
    if len(any_of_them) > 1:
        ways.append((of_one, *pumps[len(any_of_them) :]))
    read = [_on_each(way, link, card, board, word) for way in ways]
    first = max(filter(None, read), key=lambda t: _trick_rank(t, board), default=None)
    if first is None:
        return None
    marked = replace(first, inputs=(*first.inputs, (TARGETS_REACHED, STATED)))
    return qp.marked(marked, qp.row(TARGETS_ROW))


def _on_each(
    pumps: Sequence[tuple[BoostLink, ...]],
    link: BoostLink,
    card: dict,
    board: Board,
    word: str,
) -> Trick | None:
    """``pumps``, one creature's each: the first one's reading, and each further one's
    as often as a further creature of yours attacks (:func:`_one_more`); ``None`` where
    the first has none."""
    first = _pumped(pumps[0], 1, link, card, board, word)
    if first is None:
        return None
    for at, pump in enumerate(pumps[1:], 1 + 1):
        if (got := _pumped(pump, 1, link, card, board, word)) is None:
            continue
        share = _one_more(at, board)
        first = replace(
            first,
            kills=first.kills + got.kills * share,
            kept=first.kept + got.kept * share,
            damage=first.damage + got.damage * share,
        )
    return first


def _trick_rank(trick: Trick, board: Board) -> tuple[float, float]:
    """:func:`_rank` of one reading."""
    figures = (trick.kills, trick.kept, trick.damage, trick.life, trick.lowered)
    return _rank(figures, board)


def _one_more(at: int, board: Board) -> float:
    """What the ``at``-th creature a spell pumps adds: how often that many of yours
    attack, beside one fewer."""
    with_it = bi.creatures_reached(at, board, board.attack_rate)
    return with_it - bi.creatures_reached(at - 1, board, board.attack_rate)


def _on_another(link: BoostLink, card: dict, board: Board) -> float:
    """How often the creature is there that a keyword for the turn is given to: 1, but
    for ANOTHER creature than the first its spell pumps, never that first one itself
    (:func:`_one_more`)."""
    if not link.others or link.who != _ONE:
        return 1.0
    pumps = _each_creatures(link, card)
    at = next((n for n, pump in enumerate(pumps, 1) if link in pump), 1)
    return _one_more(at, board) if at > 1 else 1.0


def _each_creatures(link: BoostLink, card: dict) -> tuple[tuple[BoostLink, ...], ...]:
    """What a spell with no modes, or a cast that takes more than one of them, gives
    each creature it pumps, a creature for each object its instructions name
    (``BoostLink.acts_on``); one for a pump-all, and none where the wide reading does
    not read the unit."""
    pump = _wide_pump(link, card)
    modal = link.key_units > 1 and len({lk.unit for lk in pump}) == 1
    if not pump or pump[0].who == _GROUP or modal:
        return (pump,) if pump else ()
    by: dict[str, list[BoostLink]] = {}
    for lk in card_boost_links(card):
        if (
            _of_one_cast(lk, link, card)
            and one_turn(lk)
            and lk.who == _ONE
            and lk.side in _SIDES
            and not (lk.conditional or lk.parked or lk.narrowed)
            # a loss of power is on theirs, in the same fight (Rookie Mistake)
            and min(lk.power or 0, lk.toughness or 0) >= 0
        ):
            by.setdefault(lk.acts_on, []).append(lk)
    # "another target creature" comes after the one it is other than
    return tuple(map(tuple, sorted(by.values(), key=lambda of: of[0].others)))


def _attackers(board: Board) -> float:
    """The creatures of a pump-all that attack, at least one (:data:`ATTACKERS`)."""
    return max(1.0, board.your_creatures * board.attack_rate)


def _pumped(
    pump: tuple[BoostLink, ...],
    targets: int,
    link: BoostLink,
    card: dict,
    board: Board,
    word: str,
) -> Trick | None:
    """:func:`_wide` of one creature's ``pump``, or of a pump-all."""
    pump = tuple(_raised(lk, card, board) for lk in pump)
    row, sized = _wide_row(pump) if pump else ("", "")
    if not row:
        return None
    kws = frozenset(k for lk in pump for k in folded_keywords(lk))
    rows = [_ALONE[word]] if word in _ALONE else []
    rows += [sized] if sized else []
    rows += [BASE_ROW] if any(lk.base_set for lk in pump) else []
    rows += [HASTE_ROW] if word == HASTE_RIDER else []
    inputs: list[tuple[str, str]] = []
    factor = 1.0
    given = _with_laid(_given_by(pump), pump, card)
    if _is_slow(card, link):
        rows.append(SORCERY_ROW)
    attackers = _attackers(board)
    if pump[0].who == _GROUP:
        factor *= attackers
        inputs.append((ATTACKERS, STATED))
        if (others := _all_but(pump[0])) is not None:
            factor *= others
            rows.append(bi.PART_ROW)
    elif (each := max(lk.each_of for lk in pump)) > 1:
        # "up to two target creatures each get": a second one where a second attacks
        factor *= bi.creatures_reached(each, board, board.attack_rate)
        inputs.append((TARGETS_REACHED, STATED))
        rows.append(TARGETS_ROW)
    elif targets > 1:
        factor *= min(float(targets), attackers)
        inputs.append((TARGETS_REACHED, STATED))
        rows.append(TARGETS_ROW)
    parts = _row_parts(sized, kws)
    if (
        sized == KEYWORD_ROW
        and parts is not None
        and _DAMAGE not in parts
        and _group(kws) == "strike"
        and given.power
    ):
        parts = (*parts, _DAMAGE)
        rows.append(STRIKES_FOR_ONE_ROW)
    if sized == SHRINK_ROW:
        # a power lowered keeps your creature as that much toughness does
        given = Given(toughness=-sum(map(_raise, pump)))
    if parts is not None and keeps_it_whole(link):
        parts = (*parts, _KEPT)
        # no damage at all: the most toughness counted
        given = replace(_given_by(pump), toughness=None)
        rows.append(UNHARMED_ROW)
    got = _read(link, card, board, row, given, parts=_PARTS if parts is None else parts)
    got = replace(
        got,
        kills=got.kills * factor,
        kept=got.kept * factor,
        damage=got.damage * factor,
        times=got.times * factor,
        inputs=(*got.inputs, *inputs),
        marks=(*got.marks, ALONE_MARK),
    )
    for name in rows:
        got = qp.marked(got, qp.row(name))
    return got


def tricks(card: dict, board: Board) -> Tricks:
    """``card``'s trick number on ``board``: every one-turn link's
    :class:`Trick`; the sized ones' events counted once an ability (its links
    read the same cast) and added over abilities. The modes of one choice are compared,
    each at its full number and as one whole (its fights and its life); of a card that
    lets one cast take more than one, those it takes (:mod:`taken_together`)."""
    links = tuple(lk for lk in card_boost_links(card) if one_turn(lk))
    parts = tuple(link_trick(lk, card, board) for lk in links)
    each = list(zip(parts, links, strict=True))
    # a choice inside one instruction ("+1/+1 and gains your choice of deathtouch or
    # lifelink"): what happens whatever is chosen is in each option's own fight
    chosen = {lk.unit for p, lk in each if p.row and own_choice(lk.option)}
    once = {
        _once_key(p, lk): (p, lk)
        for p, lk in reversed(each)
        if p.row and (own_choice(lk.option) or lk.unit not in chosen)
    }
    quick = any(p.status == qp.QUICK for p, _lk in once.values())
    # one lifelink a cast, whichever of the ability's links gives it
    life: dict[_Key, float] = {}
    for part, link in each:
        key = _once_key(part, link)
        life[key] = max(part.life, life.get(key, 0.0))
    kills, kept, damage, gained, lowered = _over_modes(
        [
            ((p.kills, p.kept, p.damage, life.pop(key), p.lowered), lk)
            for key, (p, lk) in once.items()
        ],
        card,
        board,
    )
    return Tricks(
        kills=kills,
        kept=kept,
        damage=damage,
        life=gained + math.fsum(life.values()),
        lowered=lowered,
        parts=parts,
        words=tuple(dict.fromkeys(p.word for p in parts if p.word)),
        status=(qp.QUICK if quick else STATED) if once else "",
    )


def _once_key(part: Trick, link: BoostLink) -> _Key:
    """What a part is counted once under: its ability (its links read the same cast) and
    the mode of it; what a second effect under a condition, or a keyword beside, adds is
    its own part, beside the first's."""
    own = (RIDER_MARK in part.marks, KEYWORD_BESIDE in part.marks)
    return part.ability, own_choice(link.option), own


#: One cast's kills, creatures kept, damage, life gained and power lowered.
_NOTHING = (0.0, 0.0, 0.0, 0.0, 0.0)


def _rank(figures: Sequence[float], board: Board) -> tuple[float, float]:
    """What one of two ways to use a spell is the better one by, in ONE unit (points of
    win chance, row :data:`ONE_UNIT_ROW`): a creature killed or kept at what your usual
    creature is worth (``protection_impact.kept_worth``), a life point at the row's own
    figure for the same turn, less where a player starts with more life
    (``body_presence.life_scale``); what one of several opponents loses, that share of
    it. Then the power it lowers, which has no price."""
    kills, kept, damage, life, lowered = figures
    row = qp.row(ONE_UNIT_ROW)
    creature = kept_worth(board, row["factor"]["turn"])
    point = qp.factor(row) * life_scale(board)
    theirs = (kills * creature + damage * point) / board.opponents
    return theirs + kept * creature + life * point, lowered


def _over_modes(
    read: Sequence[tuple[tuple[float, ...], BoostLink]], card: dict, board: Board
) -> tuple[float, ...]:
    """The figures of ``read`` (in the order of :data:`_NOTHING`) added, but of the
    modes of one choice the best (:func:`_rank`), or those one cast may take together: a
    second one on one creature where a second one attacks (CR 608.2c: both are done)."""
    total = list(_NOTHING)
    choices: dict[str, dict[Option, tuple[list[float], BoostLink]]] = {}
    for figures, link in read:
        option = own_choice(link.option)
        if option is None:
            total = [a + b for a, b in zip(total, figures, strict=True)]
            continue
        modes = choices.setdefault(option.choice, {})
        had, _link = modes.get(option, (_NOTHING, link))
        modes[option] = [a + b for a, b in zip(had, figures, strict=True)], link
    for modes in choices.values():
        ranks = {one: _rank(modes[one][0], board) for one in modes}
        order = sorted(modes, key=ranks.__getitem__)
        picks: tuple[tuple[float, taken_together.Picked], ...]
        picks = ((1.0, ((order[-1], 1.0),)),)
        if taken_together.several(modes[order[-1]][1]):
            worth = {
                # a mode that loses more than it brings is not taken beside another
                one: float(place) if max(ranks[one]) > 0 else 0.0
                for place, one in enumerate(order, 1)
            }
            picks = taken_together.taken(worth, modes[order[-1]][1], card, board)
        for share, picked in picks:
            for at, (one, some) in enumerate(picked):
                figures, link = modes[one]
                there = _one_more(at + 1, board) if at and link.who == _ONE else 1.0
                by = share * some * there
                total = [a + b * by for a, b in zip(total, figures, strict=True)]
    return tuple(total)


#: The words a reader may meet, the family's kind words a one-turn link keeps
#: included.
ALL_WORDS: tuple[str, ...] = (
    *WORDS,
    PARKED_WORD,
    TOKEN_WORD,
    SHRINK_WORD,
    PROTECTION_WORD,
    HASTE_WORD,
    ON_THE_MADE,
    bi.NARROWED_PICK,
    RIDER_POOLED,
    RIDER_HASTE,
)

__all__ = [
    "ALL_WORDS",
    "DAMAGE_UNIT",
    "KEPT_UNIT",
    "KILLS_UNIT",
    "LOWERED_UNIT",
    "TYPE_PART_LOW",
    "Trick",
    "Tricks",
    "face_types",
    "keeps_it_whole",
    "link_trick",
    "lowers_beside_a_draw",
    "one_turn",
    "other_families",
    "trick_inputs",
    "trick_row",
    "tricks",
]
