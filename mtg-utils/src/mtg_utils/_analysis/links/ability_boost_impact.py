"""The boost number for a ONE-TURN BOOST DELIVERED BY AN ABILITY (slice B5): an
activated pump or keyword grant, and an attack trigger's, read as its LASTING
version's worth times the measured share of turns the ability is used (the owner's
decision 61; ADR-0070's amendment "the boost number: one-turn boosts delivered by
abilities"; the design ``drafts/design-ability-boosts.md`` as amended by the rates
check and the owner's decision 65).

THE UNIT: points of win chance per seen copy (``boost_impact.UNIT``), stated. A
lasting boost's reading (slices B1 to B3: what its points add to the same creature, a
granted keyword's rent, on the creatures it reaches) is a rent per ROUND the source is
out; a one-turn boost is in force for the turn it is used ("until end of turn" effects
end in the cleanup step, CR 514.2), one of a round's two turns, so a use reads HALF
the round's worth (G223.1, stated; "until your next turn": the rest of your turn and
the opponent's whole turn, a whole round): over the round ``u`` (the opponent's turn
``u`` and your turn ``u + 1``, the two turns that start with the card out)::

    B = sum_u w(u) c [f_own s_own G_own(u) + f_opp s_opp G_opp(u)]
        + sum_a A(a) f_own s_arr G_arr(a - 1)

``w(u)`` the card out at the end of own turn ``u`` (``impact.turn_weights``); ``s_own``,
``s_opp`` the use-turns per round out on your turn and the opponent's (the measured
rate, ``data/ability_boost_rates.json``; ``s_opp`` 0 for a sorcery-speed ability, CR
602.5d); ``c = min(1, 1 / (f_own s_own + f_opp s_opp))`` caps a round at the lasting
reading; ``A(a)`` the copy's arrival on own turn ``a``
(``arrivals_impact.arrival_rows``) and ``s_arr`` its row's uses on the arrival turn
per arrival (the check's change 4): that turn's combat is the second half of round
``a - 1``, fought by the creatures there as it began (:func:`_on_arrival`), so the
card's own body has none without haste, nor has a use that waits out summoning
sickness (its own attack, its own {T}: CR 302.6).
``G`` reads the uses of one turn: several activations of a P/T pump stack on the same
creature or group (CR 613.4c, read at the summed amount; ``k`` at the share
of use-turns with ``k`` uses, the 4+ share at its mean, a fraction read between its
two whole counts); an attack trigger on one creature fires once an attacker, each a
fresh creature (``kbar g``); a keyword once (CR 702.2f, 702.9c, 702.19g: more
instances are redundant). ``g`` is the lasting reading of one turn's change: on
itself, what one turn of the points adds to its own body and each granted measured
keyword it does not print (``boost_impact.body_risen``); on one creature, your average
creature (``boost_impact.pick_reach``, ``cell_gain``); on a group, as an anthem
(``boost_impact.group_reach``, ``cell_gain``). The mana its uses spend is a separate
negative in mana that had a use, at the seam's forced share (decision 24), never added.

BOARDS: Brawl and Commander read the card's own turns out and arrival, and the
creature count, on their own timing; the use rate, its ``k`` shares, every rent and
the mix are CARRIED from limited (decision 65). Every sized part is STATED.

THE QUICK PASS'S USES BY RULE (the owner's decision 79, which replaces decision 61's
"unsized until a rate is read" for these triggers; ADR-0070's amendment "the quick
pass: one-turn boosts by rule"): a trigger the M-T2 rows do not rate is read with its
uses GIVEN BY RULE in the same formula, ``k`` at one use a use-turn, marked QUICK PASS
with its ``data/quick_pass.json`` row among its inputs (:func:`use_rule`): the card's
own entering (CR 603.6a) one use on each arrival turn (``A(a)``, ``s_arr`` 1), read on
your OTHER creatures where the card is a creature without haste, since a creature that
just arrived can't attack (CR 302.6) and an "until end of turn" boost ends in that
turn's cleanup (CR 514.2); a Saga's chapter one use on its turn (a lore counter a
turn, CR 715.3c: ``A(a)`` at turn ``a + N - 1``); a step's trigger one use a turn out
on your own turns (``s_own`` 1; "each" step read on yours only), but an end step's
"until end of turn" boost meets no combat (CR 500.1, 514.2: :data:`END_STEP`, unsized);
any other event the board's stated
``Board.event_rate`` a turn out (``s_own``). A rate cell thin by the M-T2 rule is read
anyway as its kind's own measurement, marked QUICK PASS (decision 13).

UNSIZED (0 with a word): a one-turn boost on its own cast, its own attack beside its
arrival, or another moment it picks (decision 79 names no rule for them); a step
trigger on opponents' turns only; an end step's (:data:`END_STEP`); a conditional one
(CR 603.4) or an attack on a chosen
kind of defender (a trigger gate); a trigger on a noncreature card; no rate cell for
its row, mana band and speed; an ability
used from another zone, an animation, a modal ability, two or more targets, another
family's effect in its ability; and the boost family's words (an X or counted
amount, a lowering, an opponent's creatures, a narrowed pick or group the mix has no
cell for, no measured keyword column, a body of no known size). This
module holds no number but 0 and 1: every value comes from
``data/ability_boost_rates.json``, the boost number's inputs and the board.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import (
    energy,
    fed,
    gates,
    having,
    how_many,
    how_often,
    own_counts,
    rare_conditions,
    turn_events,
)
from mtg_utils._analysis.links import paid as pa
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.arrivals_impact import arrival_rows
from mtg_utils._analysis.links.boost_impact import (
    _anthem_marks,
    _body_word,
    _count,
    _narrow_cells,
    _profile,
    _sizable,
    _static_rows,
    _to_kind,
    _turn_key,
    ability_boost_rates,
)
from mtg_utils._analysis.links.boosts import (
    ENLISTED,
    HASTE_WORD,
    NO_ROW,
    PARKED_WORD,
    PROTECTION_WORD,
    PROWESS,
    TAKES_ITS_POWER,
    UNLOCKS,
    BoostLink,
    card_boost_links,
    folded_keywords,
)
from mtg_utils._analysis.links.choices import is_casting
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import (
    PASSED_STEPS,
    OneTurn,
    arrival_profiles,
    as_it_turns,
    on_own_turn,
    printed_value,
    stays_as,
    sum_by_ability,
    turn_weights,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.trick_impact import _of_the_kind, _power_given
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    PROTECTIVE_KEYWORDS,
    iter_static_defs,
    list_field,
    static_mode_tag,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping

    from mtg_utils._analysis.links.boost_impact import Used
    from mtg_utils._analysis.links.impact import Board

#: The kind of a part this module sizes (``boost_impact.Part.kind``).
ABILITY = "a one-turn boost by an ability"

MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs a sized part names ──────────────────────────────────────────────────
USE_RATE = "the ability's use-turns per round out, by row, mana band and speed (M-T2)"
K_SHARES = "the share of use-turns with k uses (M-T2)"
ARRIVAL_RATE = "uses on the arrival turn per arrival, by row and class (M-T2)"
PRICE_WORD = bi.PRICE_WORD
PRICE_PAID = "paid as often as a discard was: one card's count, an upper end (thin)"
PRICE_SHARE = "the share of firings on which a trigger's price is paid"
HALF_ROUND = "a one-turn use read as half a round of the lasting reading (G223.1)"
TURNS_OUT = "the card's turns out and arrival (the board's own)"
USE_PRICE = "a use's mana at the seam's forced share (decision 24)"
RULE_USES = "its uses given by rule, one a use-turn (decision 79; quick pass)"
EVENT_RATE = "an event's turns out at the board's stated event rate (Board.event_rate)"
THIN_CELL = "its rate cell thin by the M-T2 rule, read as its kind's own (decision 13)"

# ── the words: why a one-turn ability link reads 0 ────────────────────────────────
EVENT = (
    "a one-turn boost on an arrival, a cast or another event: no use rate (decision 61)"
)
PHASE = "a one-turn boost on a step's trigger: its step unread (M-T2)"
#: "{T}, Sacrifice four Foods" is not paid as often as a cost of one.
MANY_GIVEN = (
    "its cost gives up two or more permanents: M-T2's use rate is of costs"
    " that give up one"
)
CONDITIONAL = tr.CONDITIONAL
NONCREATURE = "an attack trigger on a noncreature card: the state it needs unread"
OTHER_ZONE = "an ability used from another zone: M-T2 measured the battlefield's"
ANIMATION = "an animation: not a boost (M-T2)"
LOWERS = "a one-turn change that lowers: read by nothing yet"
#: "{1}: this creature gets +1/-1": the bands read power and toughness TOGETHER, and the
#: two together stay (the number's own answer).
KEEPS_ITS_SIZE = "0: power for toughness, its size the two together as before"
#: The input of such a change on a card that makes itself unblockable.
UNBLOCKED_SHARE = (
    "the share of its attacks it made itself unblockable for (its own logged uses over"
    " the board's attack rate)"
)
#: A price that may be left out buys nothing but this boost (``paid.at_a_loss``).
ABOVE_ITS_WORTH = "0: one turn of it is worth less than its price, so it is not used"
OPPONENTS = "an opponent's or both sides' creatures: read by nothing yet"
MODAL = "a modal ability's one-turn boost: M-T2 left it out"
MULTI_TARGET = "two or more target creatures: M-T2 measured one"
MIXED = (
    "beside another family's effect, or reaching different creatures, in its"
    " ability: M-T2 left it out"
)
THIN = "a one-turn boost by an ability: its rate cell thin (M-T2)"
LAND = (
    "a land's one-turn boost by its ability: the rate was measured on nonland"
    " permanents (a land is out all game; its ability taps it)"
)
_LAND = "Land"
NO_RATE_CELL = (
    "a one-turn boost by an ability: no rate cell for its row, mana band and"
    " speed (M-T2)"
)
END_STEP = (
    "an end step's one-turn boost: it ends in that turn's cleanup (CR 514.2), no"
    " combat after it (CR 500.1)"
)
LOYALTY_COST_UNREAD = (
    "unsized: a loyalty ability's rate cell is thin and its loyalty cost is not on the"
    " link (an ultimate cannot read the pooled rate)"
)
BACK_FACE = tr.BACK_FACE
KEYWORD_CHOICE = "a choice among keywords is read as none of them yet"
OFF_BATTLEFIELD_EVENT = (
    "a trigger on an event of the card itself off the battlefield (becoming plotted):"
    " no turn out reads it"
)
#: Slice `boost-narrowings`: a trigger paid by tapping another creature of a kind.
_TAP_PRICE, TAP_ROW = "tap", "NB.7"
WORDS: tuple[str, ...] = (
    EVENT,
    PHASE,
    CONDITIONAL,
    NONCREATURE,
    OTHER_ZONE,
    ANIMATION,
    LOWERS,
    KEEPS_ITS_SIZE,
    ABOVE_ITS_WORTH,
    OPPONENTS,
    MODAL,
    MULTI_TARGET,
    MIXED,
    THIN,
    NO_RATE_CELL,
    END_STEP,
    LOYALTY_COST_UNREAD,
    BACK_FACE,
    KEYWORD_CHOICE,
    OFF_BATTLEFIELD_EVENT,
    PRICE_WORD,
)

# ── the marks: what a sized part states or leaves out ───────────────────────────────
POOLED_BANDS = "its mana band thin or unmeasured: its row over the bands (stated)"
K_POOLED = "its k shares from its row pooled (under the 200 use-turn floor)"
LOWER_BOUND = "its rate a lower bound: fewer fires logged than attacks (M-T2 KA6)"
SORCERY = "sorcery speed: no use on an opponent's turn (CR 602.5d)"
CONDITIONAL_PART = "a conditional part of its ability: unread"
ARRIVAL_POOLED = (
    "its arrival-turn uses at its row's and class's rate, over bands and speeds"
)
#: The class ``idle``: a use as the card comes that no combat can use.
ARRIVAL_IDLE = (
    "its uses as it comes pump a body that cannot attack yet: their mana alone"
)
SPENDS = "its uses' mana that had a use beside, never added"
ARRIVAL_OTHERS = "its arrival turn read on your other creatures (CR 302.6)"
EACH_STEP = "an every-player step read on your own turns only (reads low)"
CHAPTER_KEPT = "its chapter's turn read as reached by every arrival (reads high)"
ONE_A_TURN = "one use a turn: two events in a turn read once (reads low)"

_ACTIVATED = "activated"
_LOYALTY = "loyalty"
#: A loyalty ability used by the rules of its cost (quick pass): a plus or a zero once
#: each turn the walker is out (CR 606.3), a minus once, an ultimate after the turns of
#: plus that pay for it, where the walker is still out: the removal family's reading.
LOYALTY_RULE = "TL.1"
#: The attack trigger of a land that fights: its uses by the shared use machinery, which
#: reads the mana that makes it a creature and how often such a permanent attacks.
WOKEN_ATTACK = "R8.1"
#: The row of a choice among keywords, the best of them alone.
CHOICE_ROW = "R8.4"
BEST_KEYWORD = "a choice among keywords: the best of them alone"
WOKEN_USES = "a use each turn its own ability makes the land a creature"
WALKER_USES = "a plus or a zero each turn out, a minus once (CR 606.3, 606.4)"
_ATTACKS = "triggered:attacks"
_PHASE = "triggered:phase"
_TRIGGERED = "triggered:"
_ENTERS = "triggered:enters"
_CAST = "triggered:cast_spell"
#: The deliveries that are an event of the card itself OFF the battlefield (it is not
#: on a turn out to be read): ``triggered:<event>``.
PLOTTED_ROW = "R2B.G10.p2"
#: The row of an ability's boost of the creature that wears an attachment, and its word
#: (no link is left with it).
WEARER_ROW = "R2B.G4.w.o3"
WORN = "the creature that wears an attachment, read as a creature of yours"
PLOTTED = "becoming plotted: once, at the counted share of casts plotted"
_OFF_BATTLEFIELD: frozenset[str] = frozenset({"triggered:becomesplotted"})
#: Phase's one-of-several effect (a choice, "your choice of flying, vigilance, or
#: lifelink").
_CHOICE = "ChooseOneOf"
_LIFELINK = "lifelink"
#: How a lifelink for the turn is read (``BoostLink.lifelink_as``): at its rent, to know
#: how often the use is made, and left out of the points, its life beside them.
AS_RENT, AS_LIFE = "rent", "life"
_EACH = "each"
_STAYS_CREATURE = "creature"
#: The classes of the uses on the turn a card comes (:func:`arrival_class_of`).
WAITS = "waits"
IDLE = "idle"
ABLE = "able"
#: An arrival cell's ``reads``: its own, or the pool of its kind.
_OWN_CELL = "own"
_ATTACK_POOL = "attack"
_NARROWED_POOL = "attack_narrowed"
#: What a predicate on an attacker names when it asks a state of it.
_ATTACKED_STATES = ("Attach", "Equipped", "Enchanted")
#: The price that keeps its own reading (``energy``).
_ENERGY_PRICE = "energy"
_TURN = "turn"
#: The step a sick creature's own boost for the turn buys nothing on as it comes.
_COMBAT_STEP = "BeginCombat"
#: The steps after the combat phase (CR 500.1): an "until end of turn" boost begun
#: there meets no combat.
_ENDING: frozenset[str] = frozenset({"End", "Cleanup"})
#: The uses by rule (decision 79), each a ``data/quick_pass.json`` row's id.
ARRIVAL = "Q2.1"
CHAPTER = "Q2.2"
STEP = "Q2.3"
EVENT_RULE = "Q2.4"
THIN_ROW = "Q2.5"
#: A trigger that asks energy: a counted card's own curve; nobody's counted, its
#: event's, the quick pass's row.
ENERGY_RULE = "EN1.1"
#: The quick pass's batch A1: a printed prowess (``boosts.PROWESS``, CR 702.108a)
#: one use each noncreature spell you cast, your own turns' and the opponent's, at
#: the measured rates of your noncreature casts a turn (``data/own_cast_rates.json``).
PROWESS_RULE = "A1.1"
#: Slice B6's rows: the four words an ability's boost is read past (its unit's own
#: links alone: :data:`_ALONE_ROWS`), being turned face up, "enters or attacks", and
#: a prowess whose single cast crosses no band.
MIXED_ROW = "B6.6"
#: A sorcery's keyword for the turn beside its counter (:func:`spell_keyword`).
SPELL_KEYWORD_ROW = "W7.keyword"
#: The kind of its part.
SPELL_KEYWORD = "a spell's keyword for the turn"
SPELL_USE = "one use of the keyword's rent, half a round, on the turn it is cast"
_P1P1, _WITH_COUNTERS = "P1P1", ("Counters:GE:1",)
TARGETS_ROW = "B6.7"
NONCREATURE_ROW = "B6.8"
#: A land's own ability at the run's rate of a nonland permanent's ability.
LAND_ROW = "R1.1"
#: What one payment on a trigger buys beside another effect, and what a permanent given
#: up buys alone (:func:`_with_the_rest`).
BESIDE_ROW = "W3.beside"
GIVEN_ROW = "W3.given"
_PERMANENT_PRICE = "permanent"


def _is_zero(part: bi.Part, link: BoostLink) -> bool:
    """Whether the part's zero is the link's answer, which no lifted condition and no
    reading alone can change: never a set base's, whose printed rise is 0 whatever it
    does to the creature."""
    return part.word == bi.NO_GAIN and not link.base_set


ATTACKING_ROW = "B6.9"
FACE_UP = "B6.10"
ENTERS_ATTACKS = "B6.11"
#: Batch B6b's rows: enlist (CR 702.154a), base power and toughness set for a turn
#: (CR 613.4b), and the P/T half of a line that also saves.
ENLIST_ROW = "B6b.1"
BASE_ROW = "B6b.3"
#: The one use your other creatures pay for as the card enters (G557).
OTHERS_ROW = "EN1.3"
SAVE_ROW = "B6b.4"
_ALONE_ROWS: dict[str, str] = {
    PROTECTION_WORD: SAVE_ROW,
    MIXED: MIXED_ROW,
    MULTI_TARGET: TARGETS_ROW,
    NONCREATURE: NONCREATURE_ROW,
    LAND: LAND_ROW,
    bi.NARROWED_PICK: ATTACKING_ROW,
}
_ATTACKING: tuple[str, ...] = ("Attacking",)
_PAID = "PayCost"
_MOMENTS: dict[str, str] = {
    "triggered:enters": ARRIVAL,
    # "when you cast this spell": once, for the creatures already there
    _CAST: ARRIVAL,
    "triggered:turnfaceup": FACE_UP,
    "triggered:entersorattacks": ENTERS_ATTACKS,
}
#: The row A1.1's word and its input: your noncreature casts a turn.
PROWESS_CASTS = (
    "prowess: your noncreature casts a turn, yours and the opponent's"
    " (own_cast_rates.json)"
)
#: Each cast one use of a whole half round, never stacked (reads either way).
CASTS_EACH = "each noncreature cast one use: two in a turn read as two single uses"
_NONCREATURE = "noncreature"
_OTHER = "other"
#: One past the last count tried, one past the body's size.
_INCLUSIVE = 1 + 1
_GRANTED = "granted"
_FIXED = "fixed"
_SELF = "self"
_ONE = "one"
_GROUP = "group"
_YOURS = "yours"
_EITHER = "either"
_THEIRS = "theirs"
_BEARER = "bearer"
_CREATURE = "Creature"
_FLYING = "flying"
_DEFENDER = "defender"
#: A payment made as the ability resolves (CR 603.12): how much is paid is unread.
_WHEN_YOU_DO = "WhenYouDo"
#: The instruction that takes a creature.
_TAKES = "GainControl"
_OWN = "own"
_OPP = "opp"
_WHOLE = "*"
_ROWS: dict[str, str] = {_SELF: "A1", _ONE: "A2", _GROUP: "A3"}
_TRIGGER_ROWS: dict[str, str] = {_SELF: "T1", _ONE: "T2.one", _GROUP: "T2.group"}
#: One use a use-turn: the k shares of a unit that may be activated once a turn.
_ONCE: tuple[tuple[float, float], ...] = ((1.0, 1.0),)
_KEYWORD_ROW = "K.act"
_KEYWORD_TRIGGER = "K.trig|attacks"
_LOYALTY_ROW = "L"
_COST_ROW = "A.cost"
#: The trigger gates the run reads as a condition (``reads.trigger_gates``): an
#: intervening if (CR 603.4), a condition at its effect's head, a parked residue, a
#: chosen kind of defender (the check's change 5 (b)).
_CONDITION_GATES: frozenset[str] = frozenset(
    {"condition", "effect condition", "residue", "attack_target_filter"}
)
#: The zones an ability key names for an ability used outside the battlefield
#: (``deaths.ability_key``).
_ZONES: tuple[str, ...] = ("|hand:", "|graveyard:", "|exile:", "|command:", "|library:")
#: The keys several units share without being one choice (``deaths.ability_key``):
#: a {T} cost, a loyalty ability, an "ends" duration.
_SHARED_KEYS: tuple[str, ...] = ("|tap", "|loyalty", "|ends")
#: phase's animate and set-base-P/T tags (the run's animation).
_ANIMATES: frozenset[str] = frozenset(
    {
        "SetPower",
        "SetToughness",
        "SetPowerToughness",
        "Animate",
        "AnimateAll",
        "BecomeCreature",
    }
)


@dataclass(frozen=True)
class AbilityBoosts:
    """A card's one-turn boosts by abilities: ``yours`` (points of win chance, each
    ability unit counted once, the best of units sharing a key), every such link's
    :class:`boost_impact.Part`, the unsized ones' words, the status, and ``asked``
    (the mana the sized units' uses spend that had a use; never added)."""

    yours: float
    parts: tuple[bi.Part, ...]
    words: tuple[str, ...]
    status: str
    asked: float = 0.0
    #: Haste given: the attacks of your arriving creatures, in ONE OPPONENT'S LIFE
    #: POINTS, beside the points and never added to them.
    life: float = 0.0
    #: The life the lifelink they give for the turn gains you (:func:`_with_its_life`).
    drained: float = 0.0
    #: The damage of a power nobody can block beside a size that stays as it was
    #: (:func:`_while_unblockable`), never added to the points.
    damage: float = 0.0
    #: The life points of haste that the better option of its choice left out, at its
    #: own full number: said beside the figure (:data:`OR_ITS_HASTE`), never added.
    or_haste: float = 0.0
    #: How many options the choice has that the life in :attr:`drained` is one of, 0
    #: where it is no choice's: said beside the figure (:data:`ONE_OPTION`).
    one_of: int = 0
    #: The mana an Equipment's equips ask, where the creature it is on gets a sized
    #: boost (``boost_impact.equip_mana``); a static of the card pays it already.
    equips: float = 0.0


def _measured(board: Board) -> bool:
    return ability_boost_rates()["meta"]["boards"].get(board.name) == MEASURED


def ability_link(link: BoostLink, card: dict) -> bool:
    """Whether a one-turn link is this number's (the trick number reads a spell's;
    a link the family words by kind keeps that word): ``trick_row``'s
    :data:`trick_impact.NOT_A_SPELL`; an activation that gives haste alone too)."""
    word = tr.trick_row(link, card)[1] if tr.one_turn(link) else ""
    return word == tr.NOT_A_SPELL or (
        word == HASTE_WORD and (link.delivery == _ACTIVATED or link.on_made is not None)
    )


def _held(
    card: dict,
    link: BoostLink,
    *,
    lifted: bool = False,
    alone: bool = False,
    level: int | None = None,
) -> tuple[BoostLink, ...]:
    """The one-turn links of the link's ability unit (one use delivers them all),
    each with its condition lifted where ``lifted`` (:func:`_lift`); with ``alone``,
    only those that reach the same creatures as ``link`` (:data:`MIXED_ROW`); a
    counted one fixed at ``level`` of its count (``boost_impact.at_level``)."""
    if link.handed:
        # an Aura's gift read as its creature's own ability: this link alone
        link = bi.at_level(link, level) if level is not None and link.counts else link
        return (_lift(link) if lifted else link,)
    held = tuple(
        bi.at_level(lk, level) if level is not None and lk.counts else lk
        for lk in card_boost_links(card)
        if lk.unit == link.unit
        and tr.one_turn(lk)
        and (not alone or lk.who == link.who)
        and _together(lk, link)
        and not _lowers_another(lk, link)
        and (not link.picked or link.picked in folded_keywords(lk))
    )
    return tuple(_lift(lk) for lk in held) if lifted else held


def _lowers_another(one: BoostLink, link: BoostLink) -> bool:
    """Whether ``one`` lowers an opposing creature by an instruction of its own beside
    the raise ``link`` ("target creature an opponent controls gets -2/-2 and target
    creature you control gets +2/+2"): two targets (CR 115.3), the lowered one the
    removal number's."""
    return (
        one.side == _THEIRS
        and _lowers(one)
        and one.acts_on != link.acts_on
        and link.who == _ONE
        and link.side in (_YOURS, _EITHER)
        and _pt(link)
        and not _lowers(link)
    )


def _rows(link: BoostLink) -> tuple[tuple[object, str], ...]:
    """The rows of a die's results table ``link`` stands in, as (which roll, row)."""
    return tuple((b.group, b.arm) for b in link.branch if b.kind == "die" and b.share)


def _by_their_rows(
    parts: tuple[bi.Part, ...], links: list[BoostLink]
) -> tuple[bi.Part, ...]:
    """``parts`` with the rows of one die's table as one use (CR 706.3a): each row's
    worth, which each of its links read whole, at the share of the faces it covers, all
    of them on the first link that has any."""
    out = list(parts)
    first: dict[object, int] = {}
    seen: set[tuple[object, str]] = set()
    for at, (part, link) in enumerate(zip(parts, links, strict=True)):
        row = next(iter(_rows(link)), None)
        if row is None or not (part.value or part.life):
            continue
        share = 0.0 if row in seen else link.branch[0].share or 0.0
        seen.add(row)
        head = first.setdefault(row[0], at)
        held = replace(part, value=0.0, life=0.0) if head == at else out[head]
        out[at] = replace(part, value=0.0, life=0.0)
        out[head] = replace(
            held,
            value=held.value + part.value * share,
            life=held.life + part.life * share,
        )
    return tuple(out)


def _together(one: BoostLink, other: BoostLink) -> bool:
    """Whether one use of a modal ability does both (CR 700.2a): not two options of a
    choice that takes one ("choose one": +2/+0, or menace and haste), nor two rows of
    one die's table (CR 706.3a)."""
    mine, theirs = dict(_rows(one)), dict(_rows(other))
    if any(theirs.get(die, row) != row for die, row in mine.items()):
        return False
    apart = one.option is not None and other.option is not None
    return not apart or one.option == other.option or one.option.chosen > 1


def _in_its_place(link: BoostLink) -> bool:
    """Whether a link is given instead of the choice among keywords before it ("if that
    creature is equipped, it gains first strike and vigilance instead": Éowyn, Lady of
    Rohan), so that all it names is given."""
    return link.condition.startswith(tr.INSTEAD)


def _lift(link: BoostLink) -> BoostLink:
    """``link`` with its condition lifted for the quick pass (``quick_pass.lifted``)
    and its trigger's condition gates dropped (:data:`_CONDITION_GATES`)."""
    return replace(
        qp.lifted(link),
        gates=tuple(g for g in link.gates if g not in _CONDITION_GATES),
    )


def use_rule(link: BoostLink) -> str:
    """The quick pass's use rule for a trigger the M-T2 rows do not rate (the
    owner's decision 79), its ``data/quick_pass.json`` row's id: a Saga's chapter
    (:data:`CHAPTER`), a step's trigger on your own or every player's turns
    (:data:`STEP`), the card's own entering (:data:`ARRIVAL`), being turned face up
    (:data:`FACE_UP`) or "enters or attacks" (:data:`ENTERS_ATTACKS`), a printed prowess
    (:data:`PROWESS_RULE`), one that asks energy its card gives (:data:`ENERGY_RULE`:
    the counted curve of its uses by turn out), any other event not
    a moment the card picks (:data:`EVENT_RULE`); ``""`` for an activation, an
    attack trigger, or a trigger no rule reads (its own cast; a step on opponents'
    turns only)."""
    if link.energy:
        return ENERGY_RULE
    if link.loyalty is not None and link.delivery == _ACTIVATED:
        return LOYALTY_RULE
    if link.delivery == _ATTACKS and link.animation is not None:
        return WOKEN_ATTACK
    if not link.delivery.startswith(_TRIGGERED) or link.delivery == _ATTACKS:
        return ""
    if link.verb == PROWESS:
        return PROWESS_RULE
    if link.delivery == ENLISTED:
        return ENLIST_ROW
    if link.chapter:
        return CHAPTER
    if link.delivery == _PHASE:
        return STEP if link.turns in ("", _EACH) else ""
    if link.own_moment and not _casts_at_it(link):
        return _MOMENTS.get(link.delivery, "")
    return EVENT_RULE


def _casts_at_it(link: BoostLink) -> bool:
    """A trigger on each spell of yours that targets the creature itself (heroic, CR
    207.2c): an event a count holds, and no moment of the card's own."""
    return link.delivery == _CAST and link.repeatable and bool(link.event_row)


def _rule_word(link: BoostLink) -> str:
    """The word of a use by rule that reads nothing: an end step's "until end of
    turn" boost (:data:`END_STEP`); ``""`` where the rule reads it."""
    if use_rule(link) == STEP and link.step in _ENDING and link.held == _TURN:
        return END_STEP
    return ""


def _sick(card: dict, unit: BoostLink) -> bool:
    """Whether the card is a creature that can't attack on its arrival turn (CR
    302.6): no haste printed or given by the unit."""
    return stays_as(card) == _STAYS_CREATURE and bp.HASTE not in (
        card_body(card).keywords | folded_keywords(unit)
    )


def _buys_nothing_as_it_comes(link: BoostLink, card: dict, unit: BoostLink) -> bool:
    """Whether the step's use on the card's arrival turn is no use: your own combat's
    boost of its own body for the turn, on a creature that can't attack yet (CR
    302.6). What it asks (a card discarded) is not given up for it."""
    return (
        link.step == _COMBAT_STEP
        and link.turns != _EACH
        and unit.who == _SELF
        and unit.held == _TURN
        and _sick(card, unit)
    )


def arrival_class_of(
    link: BoostLink, card: dict, unit: BoostLink, live: tuple[BoostLink, ...]
) -> str:
    """The class of a unit's uses on the turn its card comes: ``waits`` (its own
    attack or {T}, no haste: CR 302.6), ``idle`` (a pump of its own body alone, on a
    body that cannot attack yet: a creature without haste, or no creature as it
    comes), ``able`` (all others). An ability its card does not have as it comes (a
    Class's level, CR 717.2a; a counter's) waits too. A step's trigger is read by
    rule."""
    if link.sick or link.condition in bi.NOT_AS_IT_COMES:
        return WAITS
    own = all(lk.who == _SELF for lk in live)
    cannot = _sick(card, unit) or stays_as(card) != _STAYS_CREATURE
    return IDLE if own and cannot else ABLE


def attacker_narrowed(link: BoostLink) -> bool:
    """Whether the attack a trigger waits for, or its pick, is of an attacker in a
    state: enchanted or equipped (an attached bearer is one)."""
    states = (*link.watch_narrowed, *link.narrowed)
    return link.who == _BEARER or any(
        word in state for state in states for word in _ATTACKED_STATES
    )


def _arrival_cell(
    link: BoostLink, card: dict, unit: BoostLink, live: tuple[BoostLink, ...], row: str
) -> tuple[Mapping[str, Any], bool, str] | None:
    """(the arrival cell read, whether it is marked thin, the class) of the unit's
    ``row``; ``None`` where nothing is read. A thin cell reads its kind's pool
    (``reads``), an attack's narrowed by a state apart from a plain one."""
    data = ability_boost_rates()
    cls = arrival_class_of(link, card, unit, live)
    entry = data["arrival"][row].get(cls)
    if entry is None:
        return None
    reads = entry["reads"]
    if reads == _OWN_CELL:
        return entry, entry["thin"], cls
    if reads == _ATTACK_POOL and attacker_narrowed(link):
        reads = _NARROWED_POOL
    return data["arrival_pools"][reads][cls], True, cls


def _own_attack(link: BoostLink, card: dict) -> BoostLink:
    """The half of ``link`` that is the card's own attack, read as an attack trigger:
    it waits out summoning sickness (CR 302.6) unless the card prints haste."""
    waits = bp.HASTE not in card_body(card).keywords
    return replace(link, delivery=_ATTACKS, sick=waits)


def _pt(link: BoostLink) -> bool:
    return bool(link.power or link.toughness or link.amount or link.base_set)


def _lowers(link: BoostLink) -> bool:
    return (link.power or 0) < 0 or (link.toughness or 0) < 0 or min(link.x_signs) < 0


def _keeps_its_size(held: Iterable[BoostLink], kws: Collection[str]) -> bool:
    """Whether the change is on the card's own body, gives no keyword and takes from
    toughness what it gives to power, or the other way round (CR 613.4c)."""
    own = [lk for lk in held if _pt(lk)]
    return not kws and all(
        lk.who == "self" and (lk.power or 0) + (lk.toughness or 0) == 0 for lk in own
    )


def _out_word(
    link: BoostLink, card: dict, held: tuple[BoostLink, ...], *, alone: bool = False
) -> str:
    """Why the unit is outside the run's rows, ``""`` where it is in one (the run's
    out-reasons, in their order, on the unit's one-turn links); with ``alone``,
    one boost on several targets and one beside another family's effect pass, but a
    step's boost paid for each time does not (its payment's supply is unread)."""
    if any(lk.granted or lk.delivery.startswith(_GRANTED) for lk in held):
        return bi.granted_word(link)
    if any(lk.who == _BEARER for lk in held):
        return bi.BEARER
    if link.delivery not in (_ACTIVATED, _LOYALTY, _ATTACKS) and not use_rule(link):
        return PHASE if link.delivery == _PHASE else EVENT
    if link.from_hand or link.graveyard or any(z in link.ability for z in _ZONES):
        return OTHER_ZONE
    if link.back_face and any(lk.base_set for lk in held):
        return BACK_FACE
    if any(lk.permanents_given > 1 for lk in held):
        return MANY_GIVEN
    if (
        (link.animation is not None and use_rule(link) != WOKEN_ATTACK)
        or (link.sets_base and not any(lk.base_set for lk in held))
        or (
            set(link.unit_effects) & _ANIMATES
            # its base power become another's: a raise by what that one has over it
            and any(lk.verb != TAKES_ITS_POWER for lk in held)
        )
    ):
        return ANIMATION
    kws = frozenset(k for lk in held for k in folded_keywords(lk))
    word = ""
    # a boost, or a keyword with rents of its own (lifelink, CR 702.15b), beside a save
    # (row B6b.4): one protective keyword, no "when you do"
    saves = kws & PROTECTIVE_KEYWORDS
    rented = kws & set(bp.KEYWORD_COLUMNS)
    raised = any(_pt(lk) for lk in held)
    beside = (
        alone
        and len(saves) == 1
        and (rented or raised)
        and not any(lk.condition == _WHEN_YOU_DO for lk in held)
    )
    chosen = _CHOICE in link.unit_effects and not link.picked
    if saves and rented and chosen and not raised:
        word = KEYWORD_CHOICE  # one of them is taken: each is read alone
    elif saves and not beside:
        word = PROTECTION_WORD
    elif any(lk.parked for lk in held):
        word = PARKED_WORD
    elif any(lk.who in ("unknown", "") for lk in held):
        word = bi.WHOM_UNREAD
    elif any(
        lk.side not in ((_YOURS, _EITHER) if lk.who == _ONE else (_YOURS,))
        # the creature the same use takes is yours for the turn (CR 613.1b)
        and not (lk.who == _ONE and _TAKES in lk.unit_effects and lk.held == _TURN)
        for lk in held
    ):
        word = OPPONENTS
    elif use_rule(link) != ENLIST_ROW and any(
        lk.amount not in (_FIXED, "") for lk in held if _pt(lk)
    ):
        word = bi.X_WORD if any(lk.amount == "x" for lk in held) else bi.COUNTED_WORD
    elif any(_lowers(lk) for lk in held if _pt(lk)) or _DEFENDER in kws:
        word = KEEPS_ITS_SIZE if _keeps_its_size(held, kws) else LOWERS
    elif not any(_pt(lk) for lk in held) and kws == {bp.HASTE}:
        word = HASTE_WORD
    elif (link.key_units > 1 and not link.ability.endswith(_SHARED_KEYS)) or len(
        {lk.mode for lk in held}
    ) > 1:
        word = MODAL
    elif any(lk.who == _ONE and lk.targets > 1 for lk in held):
        word = "" if alone and len(held) == 1 else MULTI_TARGET
    elif alone:
        # a price it pays as it resolves: read where it is energy the count holds
        paid = _PAID in link.unit_effects and use_rule(link) and not link.energy
        word = MIXED if paid else ""
    elif len({lk.who for lk in held}) > 1 or tr.other_families(
        card, frozenset({link.card}), link.unit
    ):
        word = MIXED
    return word


def _condition_word(
    link: BoostLink, card: dict, live: tuple[BoostLink, ...], *, alone: bool = False
) -> str:
    if not live or set(link.gates) & _CONDITION_GATES:
        return CONDITIONAL
    if (
        link.delivery == _ATTACKS
        and not alone
        and use_rule(link) != WOKEN_ATTACK
        and _CREATURE not in tr.face_types(card, link.card)
    ):
        return NONCREATURE
    if link.watch_narrowed and not _watch_read(link):
        return bi.NARROWED_PICK
    if (
        link.delivery in (_ACTIVATED, _LOYALTY)
        and not alone
        and _LAND in tr.face_types(card, link.card)
    ):
        return LAND
    return ""


def _watch_read(link: BoostLink) -> bool:
    """Whether how often a narrowed event happens is counted or has the one rule of
    every event (``boost_impact.event_uses``): a Mount's own "while saddled", a cast
    or a creature entering whose row names it; a type no file counts is not."""
    if link.delivery == _ATTACKS:
        return link.watch_narrowed == bi.SADDLED
    if use_rule(link) != EVENT_RULE:
        return False
    return (
        how_often.kind_counted(link.event_row)
        or link.event_row == UNLOCKS
        or (
            bool(link.event_row) and link.event_row != NO_ROW and not link.watch_subtype
        )
    )


#: The spell types: only instants and sorceries have them (CR 205.3k).
_SPELL_TYPES = frozenset(
    f"Subtype:{name}" for name in ("Adventure", "Arcane", "Lesson", "Omen", "Trap")
)


#: The narrowings of an event read as one kind: a type, a colour, "noncreature", an
#: enchanted or equipped creature.
_ONE_KIND = ("Subtype:", "HasColor:", "Non:Creature", "HasAnyAttachmentOf")


def _event_of_a_kind(
    link: BoostLink, card: dict, board: Board
) -> tuple[BoostLink, bi.When | None] | None:
    """An event narrowed to a kind no row counts, as (the plain event, the chance by
    turn that you have one of the kind): a spell type cast among the counted instants
    and sorceries; ``None`` for the chance where no file holds it (the one condition
    value then, row ``boost_impact.PART_ROW``) or the event itself is read at the kind's
    counted share (``BoostLink.event_of``); ``None`` for any other narrowing."""
    kinds = [t for t in link.watch_narrowed if t != "NonToken"]
    if len(kinds) != 1 or not kinds[0].startswith(_ONE_KIND):
        # two things at once, or a size: far rarer than one condition value
        return None
    kind = kinds[0]
    easy = replace(link, watch_narrowed=(), watch_subtype=False, event_narrowed=False)
    if kind in _SPELL_TYPES:
        return replace(easy, event_row="cast:instant_sorcery"), None
    if link.event_of:
        return easy, None
    return easy, bi.one_there(kind, link, card, board)


def _key(
    link: BoostLink, live: tuple[BoostLink, ...], band: int | None = None
) -> tuple[str, str]:
    """(the cell key the unit reads, its fallback over the mana bands)."""
    read = ability_boost_rates()["read"]
    pt = any(_pt(lk) for lk in live)
    if link.delivery == _ATTACKS:
        key = _TRIGGER_ROWS[link.who] if pt else _KEYWORD_TRIGGER
        return key, key
    if link.delivery == _LOYALTY or link.loyalty_ability:
        key = f"{_LOYALTY_ROW}|{_WHOLE}"
        return key, key
    # an Aura's gift is used as a creature uses its own ability
    row = _ROWS[_SELF if link.handed else link.who] if pt else _KEYWORD_ROW
    # an X paid with all the lands leave is a use of that much mana, and no other
    # cost (waterbend is a way to pay it): ``band`` is its mean, the top one where
    # no board is asked
    lands = link.base_x and not link.x
    if band is None:
        band = int(read["top_band"]) if link.base_x else link.mana_in
    cell = str(min(band, int(read["top_band"])))
    if link.other_cost and not lands:
        return f"{_COST_ROW}|{row}|{cell}", f"{_COST_ROW}|{row}|{_WHOLE}"
    speed = read["speeds"]["sorcery" if link.sorcery_speed else "instant"]
    return f"{row}|{cell}|{speed}", f"{row}|{_WHOLE}|{speed}"


def _cell(
    link: BoostLink,
    live: tuple[BoostLink, ...],
    *,
    thin: bool = False,
    band: int | None = None,
) -> tuple[str, str]:
    """(the cell key read, ``""``) or (``""``, the word where none is read); with
    ``thin``, a thin cell is read (the quick pass, :data:`THIN_ROW`)."""
    rows = ability_boost_rates()["rows"]
    key, whole = _key(link, live, band)
    got = key if key in rows else whole if whole in rows else ""
    if not got:
        return "", NO_RATE_CELL
    if rows[got]["thin"] and not thin:
        return "", THIN
    return got, ""


def _unit_link(link: BoostLink, live: tuple[BoostLink, ...]) -> BoostLink:
    """The unit's live one-turn links as one: their fixed P/T added, their keywords
    joined (one use delivers them all)."""
    base = next((lk.base_set for lk in live if lk.base_set), None)
    if link.delivery == ENLISTED:
        # +X/+0, X the helper's power: one point, as many times as it has (CR 702.154a)
        live = (replace(link, power=1, toughness=0),)
    kws = {k for lk in live for k in folded_keywords(lk)}
    if link.lifelink_as == AS_LIFE:
        kws.discard(_LIFELINK)
    return replace(
        link,
        base_set=base,
        base_x=any(lk.base_x for lk in live if lk.base_set),
        power=sum(lk.power or 0 for lk in live),
        toughness=sum(lk.toughness or 0 for lk in live),
        keywords=tuple(sorted(kws)),
        amount=_FIXED if any(_pt(lk) for lk in live) else "",
    )


def _reach_word(unit: BoostLink, card: dict, *, alone: bool = False) -> str:
    """The boost number's word for what it cannot read of the unit's reach: a
    narrowed pick or group, no measured column, an unread or ungrowable body; with
    ``alone``, an attack trigger's attacking creature is any it could pick."""
    if unit.who == _ONE and unit.narrowed:
        met = unit.delivery == _ATTACKS and unit.narrowed == _ATTACKING
        if not (alone and met) and not bi.pick_kind(unit):
            return bi.NARROWED_PICK
    if unit.who == _GROUP:
        word = _narrow_cells(unit)[1]
        if word:
            return word
    if not unit.base_set and not _sizable(unit):
        return bi.no_column(unit)
    if unit.who == _SELF:
        body = bi.its_body(unit, card)
        if not body.creature:
            return bi.NO_CREATURE
        if bp.kind_of(body) is None:
            return bi.UNREAD_BODY
    return ""


def price_word(link: BoostLink) -> str:
    """:data:`PRICE_WORD` where the trigger's price has no counted share; energy keeps
    its own reading. The counted share is an attack trigger's (:data:`_ATTACKS`): no
    other event's price reads it."""
    counted = ability_boost_rates()["price_paid"] if link.delivery == _ATTACKS else ()
    return "" if link.price in ("", _ENERGY_PRICE, *counted) else PRICE_WORD


def _another_to_tap(link: BoostLink, board: Board) -> bi.When | None:
    """The chance by turn that you have another creature of the kind a trigger's tap
    price names; ``None`` for any other price or a kind no file counts."""
    kind = link.price_kind if link.price == _TAP_PRICE else ""
    if not kind or having.creature_share(kind, 1) is None:
        return None
    return lambda turn: (
        having.creatures(kind, 1, board, turn, out=True, itself=False) or 0.0
    )


def _as_often(part: bi.Part, share: float) -> bi.Part:
    """``part`` on ``share`` of its firings: its worth, its uses and their mana."""
    return replace(
        part,
        value=part.value * share,
        uses=part.uses * share,
        asked=part.asked * share,
    )


def _with_the_rest(
    link: BoostLink, free: bi.Part, card: dict, board: Board
) -> bi.Part | None:
    """A boost bought by one payment beside another effect of its ability, from
    ``free``, its reading as if every firing were paid for: as often as the ability's
    other effect is counted (``paid.used_beside``), never more; where it is all that a
    permanent given up buys, on the ladder's step of its firings (row
    :data:`GIVEN_ROW`); a boost that brings its creature nothing is not paid for.
    ``None`` where neither says how often it is paid for."""
    if not free.value:
        return free if _is_zero(free, link) else None
    beside = pa.used_beside(card, link, board)
    if beside is not None:
        share = min(1.0, beside / free.uses) if free.uses else 0.0
        return qp.marked(_as_often(free, share), qp.row(BESIDE_ROW))
    if link.price != _PERMANENT_PRICE:
        return None
    row = qp.row(GIVEN_ROW)
    return qp.marked(_as_often(free, qp.factor(row)), row)


def _paid_share(part: bi.Part, price: str) -> bi.Part:
    """``part`` times the share of firings on which the trigger's price is paid: its
    worth, its uses and their mana by the one share (one use, one payment)."""
    row = ability_boost_rates()["price_paid"].get(price)
    if row is None:
        return part
    return replace(
        _as_often(part, float(row["share"])),
        inputs=(*part.inputs, (PRICE_SHARE, STATED), (THIN_CELL, STATED)),
        marks=(*part.marks, PRICE_PAID),
    )


def _one_count(link: BoostLink, card: dict) -> BoostLink | None:
    """The unit's counted link where every counted change of the unit is by the one
    count a file or the board carries (``boost_impact``): what its levels are read
    on; ``None`` for a unit with none."""
    held = [lk for lk in _held(card, link) if lk.amount == "counted"]
    one = {(lk.counts, bi.count_word(lk)) for lk in held}
    return held[0] if held and one == {(held[0].counts, "")} else None


def ability_word(
    link: BoostLink,
    card: dict,
    *,
    lifted: bool = False,
    alone: bool = False,
    level: int | None = None,
) -> str:
    """Why a one-turn ability link reads 0, ``""`` where the number sizes it; with
    ``lifted``, its unit's condition lifted (the quick pass's reading); with
    ``alone``, read past the words of :data:`_ALONE_ROWS`."""
    if lifted:
        link = _lift(link)
    held = _held(card, link, lifted=lifted, alone=alone, level=level)
    word = _out_word(link, card, held, alone=alone) or price_word(link)
    if word:
        return word
    live = tuple(lk for lk in held if not lk.conditional)
    word = _condition_word(link, card, live, alone=alone)
    if word:
        return word
    unit = _unit_link(link, live)
    rule = use_rule(link)
    word = _rule_word(link) if rule else _cell(link, live)[1]
    if word == THIN and (link.delivery == _LOYALTY or link.loyalty_ability):
        return LOYALTY_COST_UNREAD
    if rule or word == THIN:
        word = word if word != THIN else ""
        word = word or _quick_word(link, unit, rule)
        if word:
            return word
        return _reach_word(unit, card, alone=alone) or (THIN if not rule else "")
    if word:
        return word
    if alone and _quick_word(link, unit, rule):
        return _quick_word(link, unit, rule)
    return _reach_word(unit, card, alone=alone)


def having_of(kind: str, card: dict, board: Board) -> bi.When:
    """The counted chance, by turn, that a permanent of ``kind`` of yours is out."""
    own = card_body(card) is not None
    return lambda turn: (
        having.chance(kind, 1, board, turn, out=own, itself=False) or 0.0
    )


def _quick_word(link: BoostLink, unit: BoostLink, rule: str) -> str:
    """The word of a link the quick pass's own rows (:data:`THIN_ROW` and the uses by
    rule) do not read: a face the card reaches only by transforming
    (:data:`BACK_FACE`), a choice among keywords (:data:`KEYWORD_CHOICE`: one unit
    folding more than one keyword grant beside phase's ``ChooseOneOf``), a trigger on
    the card's own event off the battlefield (:data:`OFF_BATTLEFIELD_EVENT`) and a
    trigger on a creature subtype entering or cast (the type-match word); ``""``
    where they read it."""
    if link.back_face:
        return BACK_FACE
    choice = _CHOICE in link.unit_effects and not _in_its_place(link)
    if choice and len(unit.keywords) > 1:
        return KEYWORD_CHOICE
    if rule == EVENT_RULE:
        if link.event_row in bi.UNCOUNTED_ROWS:
            return bi.UNCOUNTED_ROWS[link.event_row]
        if link.event_row == NO_ROW:
            return EVENT
        if link.delivery in _OFF_BATTLEFIELD:
            return OFF_BATTLEFIELD_EVENT
        read = how_often.kind_counted(link.event_row) or link.event_row == UNLOCKS
        if link.watch_subtype and not read:
            return qp.TYPE_MATCH
    return ""


# ── one turn's worth ───────────────────────────────────────────────────────────────


def _self_gain(unit: BoostLink, card: dict, turn: int, k: int) -> float:
    """``g(u; k d)`` on the card's own body: one turn of ``k`` uses' points and of a
    granted flight (:func:`~.boost_impact.body_risen`; the design's 2.1), with each
    granted measured keyword it does not print."""
    body = card_body(card)
    d = (unit.power or 0, unit.toughness or 0)
    if unit.base_set:
        # the base becomes the printed numbers, its P+T never read below its own
        now = (body.power or 0, body.toughness or 0)
        rise = tuple(s - b for s, b in zip(unit.base_set, now, strict=True))
        d = (d[0] + rise[0], d[1] + rise[1]) if sum(rise) >= 0 else d
    printed = set(bp.keyword_columns(body))
    granted = tuple(
        c
        for c in bp.columns_of(folded_keywords(unit) | body.keywords)
        if c not in printed
    )

    def keywords(size: int, fly: str) -> float:
        return sum(bi.keyword_step({}, c, size, fly, turn) for c in granted)

    to_kind = _to_kind(unit) if k else ""
    return bi.body_risen(
        body,
        (k * d[0], k * d[1]),
        to_kind,
        turn,
        keywords=keywords if granted else None,
    )


def _gain(unit: BoostLink, card: dict, board: Board, turn: int, k: int) -> float:
    """``g(u; k d)``: one turn's change of ``k`` stacked uses at the rents, on
    itself, on one creature (your average, board-weighted) or on a group (as an
    anthem: the creatures it reaches, entry-weighted)."""
    if unit.who == _SELF:
        return _self_gain(unit, card, turn, k)
    reach = bi.group_reach if unit.who == _GROUP else bi.pick_reach
    # (``each_of`` 1: the second target of an ability is added here, once)
    n, cell = reach(replace(unit, each_of=1), card, board, turn)
    if unit.who == _ONE and unit.chosen_by_one > 1:
        # its second target is there where a second creature is
        n += n * _count(board, turn)["p_others_given_1"]
    if unit.base_set:
        # on a creature you may pick on either side, the better: one of yours raised to
        # it, one of theirs lowered to it, each a creature of the same average mix
        ways = (1, -1) if unit.who == _ONE and unit.side == _EITHER else (1,)
        return n * sum(
            share
            * max(
                _based((unit.base_set[0] + x, unit.base_set[1] + x), cell, turn, way)
                for way in ways
            )
            for x, share in _x_paid(unit, board, turn)[0]
        )
    return n * bi.cell_gain(
        cell,
        turn,
        ((unit.power or 0) * k, (unit.toughness or 0) * k),
        to_kind=_to_kind(unit),
        columns=bp.columns_of(folded_keywords(unit)),
        without=bi.boost_inputs()["kw"][_turn_key(turn)],
    )


def _x_paid(unit: BoostLink, board: Board, turn: int) -> tuple[how_many.Spread, float]:
    """(the X paid on own turn ``turn``, the mana of that use): the one answer the
    size, the price and the rate's band all ask (the coordinator's ruling G750). A
    base size set to X is all the mana the lands leave past the cost's other mana
    (``how_many.x_paid``), and the use costs that other mana and the X. A waterbend
    X, which the link does not hold in mana (CR 701.67a), is the lands' alone (LOW:
    artifacts and creatures tapped pay for it too) and costs that same X. Every
    other ability: no X added, and ``BoostLink.mana_in``."""
    if not unit.base_x:
        return ((0, 1.0),), float(unit.mana_in)
    other = float(unit.mana_in - unit.x)
    symbols = unit.x or 1
    spread = how_many.x_paid(other, symbols, board, turn)
    return spread, other + symbols * sum(x * share for x, share in spread)


def _based(
    base: tuple[int, int], cell: Mapping[str, Any], turn: int, way: int = 1
) -> float:
    """The average creature of a mix cell at a base power and toughness set for the
    turn: each size its own rise (read as much power as toughness), a creature as large
    or larger nothing. With ``way`` -1 an opponent's creature lowered to it: each size
    its own fall, a creature as small or smaller nothing."""
    gained = 0.0
    for fly, size, share in bi.sizes_in(cell, turn):
        rise = tuple(to - size / _INCLUSIVE for to in base)
        if sum(rise) * way >= 0:
            moved = bp.step_at(bi.SIDE, fly, size, *rise, turn)
            gained += share * max(0.0, moved * way)
    return gained


def _helped(unit: BoostLink, card: dict, board: Board, turn: int) -> float:
    """One enlisted attack's worth (row B6b.1): the turn's step at the power of each
    size of your creatures, times the chance another is out."""
    cell = bi.boost_inputs()["mix"]["board"][_turn_key(turn)]
    sizes = [
        (size / _INCLUSIVE, share) for _fly, size, share in bi.sizes_in(cell, turn)
    ]

    def g(k: int) -> float:
        return _self_gain(unit, card, turn, k)

    seen = sum(share for _p, share in sizes)
    worth = sum(share * _at(g, power) for power, share in sizes) / seen
    return worth * _count(board, turn)["p_others_given_1"]


def _shares(side: Mapping[str, Any]) -> tuple[tuple[float, float], ...]:
    """(k, its share of use-turns): the 4+ share at its mean (none: no k)."""
    k = side["k"]
    if k is None:
        return ()
    rows = [(float(n), float(k[n])) for n in ("1", "2", "3")]
    if side["mean_k_4plus"] is not None:
        rows.append((float(side["mean_k_4plus"]), float(k["4+"])))
    return tuple(rows)


def _at(g: Callable[[int], float], k: float) -> float:
    """``g`` at a count of uses: a fraction read between its two whole counts."""
    whole = math.floor(k)
    frac = k - whole
    return g(whole) * (1 - frac) + (g(whole + 1) * frac if frac else 0.0)


def _turn_worth(
    unit: BoostLink,
    card: dict,
    board: Board,
    turn: int,
    shares: tuple[tuple[float, float], ...],
) -> float:
    """``G(u)``: the turn's uses: stacked P/T at its ``k`` shares; an attack trigger
    on one creature ``kbar`` fresh creatures; a keyword once."""
    if not shares:
        return 0.0
    if unit.verb == ENLIST_ROW:
        return _helped(unit, card, board, turn)

    def g(k: int) -> float:
        return _gain(unit, card, board, turn, k)

    if not _pt(unit):
        return g(1)
    if unit.delivery == _ATTACKS and unit.who == _ONE:
        return sum(k * share for k, share in shares) * g(1)
    return sum(share * _at(g, k) for k, share in shares)


def _on_arrival(
    unit: BoostLink,
    card: dict,
    board: Board,
    turn: int,
    shares: tuple[tuple[float, float], ...],
    *,
    sick: bool,
) -> float:
    """A use on the own turn ``turn`` its card arrives on (a Saga's chapter: its own),
    its half of a round counted in. The rate's rounds and the rents' are the same: the
    opponent's turn ``u``, then your turn ``u + 1``. So your turn ``turn``'s combat is
    the second half of round ``turn - 1``, fought by the creatures you had as that round
    began (CR 302.6): never the card itself where it is ``sick``, and on turn 1 none.
    A boost until your next turn lasts the opponent's turn after it too, in round
    ``turn``."""
    f = ability_boost_rates()["read"]["half_round"]
    half = f[_TURN][_OWN]
    before, worth = turn - 1, 0.0
    fights = unit
    if sick:
        # the card is not among them: read as a spell's, which is no creature of yours
        fights = replace(unit, cast=True)
    if before and not (sick and unit.who == _SELF):
        worth = half * _turn_worth(fights, card, board, before, shares)
    after = f[unit.held][_OWN] - half
    return worth + (
        after * _turn_worth(unit, card, board, turn, shares) if after else 0
    )


def _its_counter(link: BoostLink, card: dict) -> BoostLink | None:
    """The +1/+1 counters a spell puts on the very creatures ``link`` gives a keyword
    for the turn ("Put a +1/+1 counter on target creature you control. It gains
    vigilance until end of turn"; "creatures you control with counters on them", read
    as those it just put them on: LOW); ``None`` where it puts none on them."""
    for one in card_boost_links(card):
        if (one.unit, one.held, one.counter) != (link.unit, bi.COUNTER, _P1P1):
            continue
        if one.side == "theirs" or one.conditional or one.option != link.option:
            continue
        if one.who == link.who or link.narrowed == _WITH_COUNTERS:
            return one
    return None


def spell_keyword(link: BoostLink, card: dict, board: Board) -> bi.Part | None:
    """A sorcery's keyword for one turn beside its counter on the same creature, or a
    spell's on the tokens it just made (but haste, their attack's: ``made_haste``)
    (row :data:`SPELL_KEYWORD_ROW`): on each turn it is cast one use of the keyword's
    own measured rent on the average creature of yours, half a round.
    ``None`` for an instant with its counter, a raise, a keyword with no column, a
    condition."""
    kws = folded_keywords(link)
    if (
        link.delivery != "spell"
        or link.held != _TURN
        or link.conditional
        or link.side == "theirs"
        or _pt(link)
        or not kws
        or len(bp.columns_of(kws)) != len(kws)
        or tr.link_trick(link, card, board).row  # read there already: once is enough
    ):
        return None
    if link.to_made and bp.HASTE not in kws:
        unit = replace(link, who=_ONE, cast=True)
    elif "Instant" in tr.face_types(card, link.card) or not (
        counter := _its_counter(link, card)
    ):
        return None
    else:
        unit = replace(
            link,
            who=counter.who,
            narrowed=counter.narrowed,
            chosen_by_one=counter.chosen_by_one,
            cast=True,
        )
    turns, _once = _profile(link, card, board, [])
    value = sum(
        w * _on_arrival(unit, card, board, t, _ONCE, sick=False) for t, w in turns
    )
    if not value:
        return None
    part = bi.Part(
        SPELL_KEYWORD,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=((SPELL_USE, STATED),),
    )
    return qp.quick(part, qp.row(SPELL_KEYWORD_ROW))


def _kbar(shares: tuple[tuple[float, float], ...]) -> float:
    return sum(k * share for k, share in shares)


def _arrival_shares(
    cell: Mapping[str, Any], side: Mapping[str, Any]
) -> tuple[tuple[float, float], ...]:
    """The arrival-turn uses' ``k`` shares, the 4+ share at the cell's own 4+ mean
    on your turn (stated; none: that share unread)."""
    k = cell["k"]
    return _shares({"k": k, "mean_k_4plus": side["mean_k_4plus"]})


def _others_out(link: BoostLink, card: dict, board: Board) -> bi.When | None:
    """By own turn, the counted share with the creatures an entering's energy still
    needs (``BoostLink.energy_others``); ``None`` for any other ability."""
    need = link.energy_others
    if need is None:
        return None
    out = "Creature" in str(card.get("type_line", ""))

    def at(turn: int) -> float:
        share = having.chance(having.CREATURE, need, board, turn, out=out, itself=False)
        return 0.0 if share is None else share

    return at


def _gives_lifelink(link: BoostLink, card: dict, board: Board) -> bool:
    """Whether one use of the link's ability gives a creature lifelink for the turn: not
    a creature you take for it (LOW), nor the tokens its own line made with haste
    (``boost_impact.made_lifelink``)."""
    return (
        link.side != "theirs"
        and any(_LIFELINK in folded_keywords(lk) for lk in _held(card, link))
        and not bi.drinks_at_once(link, card, board)
    )


def _deals(link: BoostLink, board: Board, turn: int) -> float:
    """How many creatures a use on own turn ``turn`` gives lifelink deal their damage
    that turn, by the share a trick's do (``trick_impact.LIFE_ROW``): all where the use
    waits for the attack or for the damage (an attack trigger, an ability held for it,
    a price paid at the beginning of combat for a creature that will attack), else those
    of a turn with an attack, and the card itself as often as one of yours attacks; of a
    group, each attacker."""
    share = qp.factor(qp.row(tr.LIFE_ROW))
    if link.who == _GROUP:
        share *= turn_events.attackers(turn, board, together=True)
    if link.who == _ONE and link.chosen_by_one > 1:
        share *= _attackers_up_to(link.chosen_by_one, turn)
    held = link.delivery == _ACTIVATED and not link.sorcery_speed
    if held or link.delivery == _ATTACKS or _bought_as_it_attacks(link):
        return share
    here = board.attack_rate if link.who == _SELF else having.any_attacks(turn)
    return share * here


def _attackers_up_to(most: int, turn: int) -> float:
    """Of ``most`` creatures its player aims at, how many attack on an own turn
    ``turn`` with an attack: a further one where a further one attacks."""
    shares = [turn_events.at_least("attackers", k, turn) for k in range(1, most + 1)]
    return sum(shares) / shares[0] if shares[0] else 1.0


def _bought_as_it_attacks(link: BoostLink) -> bool:
    """Whether the card's own boost is paid for, or picked among modes, as your combat
    begins, before attackers are declared (CR 506.1): on the turns it attacks."""
    chosen = link.optional or link.option is not None or bool(link.price)
    return link.step == _COMBAT_STEP and link.who == _SELF and chosen


def _in_a_combat_of_its_own(link: BoostLink, card: dict, board: Board) -> float:
    """Of the energy paid at the beginning of combat for the card's own boost, the share
    paid on a turn it can attack: what the curve has paid on the turn it comes (CR
    302.6) is kept for your next combat, as often as the card is still there. 1 for any
    other boost: its arrival turn's use counts none (:func:`_buys_nothing_as_it_comes`).
    """
    if not (link.energy and _buys_nothing_as_it_comes(link, card, link)):
        return 1.0
    paid = able = 0.0
    for came, turns_on in arrival_profiles(printed_value(card), board, stays_as(card)):
        there = dict(turns_on)
        for turn, out in turns_on:
            uses = energy.uses_on(link.energy, turn - came)
            paid += out * uses
            able += uses * (there.get(turn + 1, 0.0) if turn == came else out)
    return able / paid if paid else 1.0


def _in_points(part: bi.Part, board: Board) -> float:
    """A use's points and life, theirs and yours, in one unit, to tell the better of two
    options (``trick_impact.ONE_UNIT_ROW``)."""
    point = qp.factor(qp.row(tr.ONE_UNIT_ROW)) * bp.life_scale(board)
    return part.value + (part.life + part.drained) * point


def _with_its_life(
    link: BoostLink, card: dict, board: Board, *, alone: bool
) -> bi.Part:
    """A use that gives lifelink for the turn: the life its creature's damage gains you
    (CR 702.15b), as the trick number reads a spell's (``trick_impact._drained``), as
    often as the use was read, on the turns the card comes (LOW for a later use), and
    beside it the points of what else it gives, without the keyword: one gain counts
    once. Of a choice of keywords the better of the two alone (decision 125). At its
    rent where nobody says how many creatures of its kind attack."""
    chosen = _CHOICE in link.unit_effects
    rent = replace(link, lifelink_as=AS_RENT)
    got = link_ability_boost(
        replace(rent, picked=_LIFELINK) if chosen else rent, card, board, alone=alone
    )
    rest = link_ability_boost(
        replace(link, lifelink_as=AS_LIFE), card, board, alone=alone
    )
    drinks = next(lk for lk in _held(card, link) if _LIFELINK in folded_keywords(lk))
    itself = link.who == _SELF
    power = card_body(card).power if itself else board.mean_power()
    came = arrival_rows(card, board)
    seen = sum(q for _turn, q in came)
    deals = sum(q * _deals(link, board, round(turn)) for turn, q in came)
    life = got.uses * _of_the_kind(drinks, card)
    life *= _in_a_combat_of_its_own(link, card, board)
    life *= (power or 0) + _power_given(drinks, card, board)
    no_part_of_it = not chosen and got.value <= rest.value  # a rider's own word
    if no_part_of_it or not (seen and power and life and deals):
        return link_ability_boost(rent, card, board, alone=alone)
    got = replace(got, value=rest.value, drained=life * deals / seen)
    got = qp.marked(got, qp.row(tr.LIFE_ROW))
    if not chosen:
        return got
    drunk = qp.marked(replace(got, value=0.0, life=0.0), qp.row(CHOICE_ROW))
    return drunk if _in_points(drunk, board) >= _in_points(rest, board) else rest


def link_ability_boost(
    link: BoostLink,
    card: dict,
    board: Board,
    *,
    lifted: bool = False,
    alone: bool = False,
    level: int | None = None,
    when: bi.When | None = None,
) -> bi.Part:
    """One one-turn ability link's :class:`boost_impact.Part` on ``board``: its
    unit's worth (each link of the unit reads it; the card counts the unit once),
    0 with its word where unsized (:func:`ability_word`), a quick-pass row's
    reading where one reads the word (``quick_pass``: decision 80), its uses by
    rule where the M-T2 rows rate no use (:func:`use_rule`: decision 79) and its
    thin rate cell read as its kind's own (:data:`THIN_ROW`), both QUICK PASS;
    ``lifted`` reads the unit with its condition lifted, ``alone`` past the words of
    :data:`_ALONE_ROWS` (slice B6), each under its row; a unit that counts read at
    each ``level`` of its count, on that level's share of each turn (``when``:
    ``boost_impact.weighed``). The boost of the line that turns its card over is given
    first (``impact.as_it_turns``). A boost worth less than its price is not bought
    (:func:`_not_worth_it`). A lifelink is the life it gains, no points
    (:func:`_with_its_life`)."""
    plain = not lifted and level is None and when is None
    if plain and not link.lifelink_as and _gives_lifelink(link, card, board):
        return _with_its_life(link, card, board, alone=alone)
    got = _as_read(
        link, card, board, lifted=lifted, alone=alone, level=level, when=when
    )
    if lifted or level is not None or when is not None:
        return got
    read = own_counts.on(card, link, board)
    if got.word == KEEPS_ITS_SIZE:
        return _while_unblockable(read, card, board) or got
    if read.own_use is not None:
        # (its price is paid as often: a use is chosen where it pays)
        return _at_its_count(got, read, card, board, alone=alone)
    if got.value and _not_worth_it(link, card, board, got):
        return bi.Part(ABILITY, link.unit, link.ability, word=ABOVE_ITS_WORTH)
    return got


def _makes_itself_unblockable(card: dict, face: str) -> str:
    """The unit of an activated ability of ``face`` that makes the card unblockable for
    the turn ("{U}: This creature can't be blocked this turn"), else ``""``."""
    for tree in trees_for(card):
        for index, unit in enumerate(tree.units if tree.name == face else ()):
            if unit.origin == "ability" and any(
                tag_of(getattr(static, "affected", None)) == "SelfRef"
                and static_mode_tag(static) == "CantBeBlocked"
                for static in iter_static_defs(unit.node)
            ):
                return f"{tree.name}|{index}"
    return ""


def _while_unblockable(link: BoostLink, card: dict, board: Board) -> bi.Part | None:
    """Power for toughness ("{1}: This creature gets +1/-1 until end of turn") on a card
    with a line that makes it unblockable: its size the two together stays as it was,
    and each use is that much more damage nobody stops (CR 510.1b) on the share of its
    attacks that line was used for, both lines by their own logged uses (G814 (2)). LOW:
    its player would rather pay on those attacks than on the others. ``None`` for any
    other card, and where either line is not counted."""
    unit = _makes_itself_unblockable(card, link.card)
    free = own_counts.use(card, unit) if unit else None
    counted, more = link.own_use, link.power or 0
    if more <= 0 or free is None or counted is None or not counted.holds:
        return None
    out = dict(bp.weights(card, board))
    used = dealt = asked = 0.0
    for turn, n in own_counts.level(link, ()):
        attacks = out.get(turn, 0.0) * board.attack_rate
        open_to = math.fsum(free.uses[turn - 1 : turn])
        used += n
        dealt += n * more * (min(1.0, open_to / attacks) if attacks else 0.0)
        asked += n * (link.mana_in or 0) * tapped_price_on(turn, "use")
    return bi.Part(
        ABILITY,
        link.unit,
        link.ability,
        status=STATED,
        inputs=((UNBLOCKED_SHARE, STATED),),
        uses=used,
        asked=asked,
        damage=dealt,
    )


def _uses_for_nothing(
    link: BoostLink,
    card: dict,
    board: Board,
    read: Callable[[int, bi.When | None], bi.Part],
    when: bi.When | None,
) -> tuple[Used, ...]:
    """The uses of a trigger while what it counts is not there ("gets +1/+1 for each
    Goblin", with none): each goes off, and is worth nothing. None of an ability with a
    price: nobody pays it for nothing."""
    if link.delivery in (_ACTIVATED, _LOYALTY):
        return ()
    levels = bi.count_levels(link, card, board, when)
    some = [n for n in sorted(levels) if n and read(n, None).value]
    if not some:
        return ()

    def none_there(turn: int) -> float:
        there = sum(levels[n].get(turn, 0.0) for n in some)
        return max(0.0, (1.0 if when is None else when(turn)) - there)

    return tuple((t, n, 0.0, 0.0) for t, n, *_rest in read(some[0], none_there).turns)


def _by_own_turn(part: bi.Part) -> dict[int, tuple[float, float, float]]:
    """``part``'s uses by own turn, with their worth and their mana, each in the share
    the whole was left at (a price paid, a condition met)."""
    worth = sum(value for _t, _n, value, _asked in part.turns)
    share = part.value / worth if worth else 1.0
    out: dict[int, tuple[float, float, float]] = {}
    for t, *row in part.turns:
        had = out.get(t, (0.0, 0.0, 0.0))
        out[t] = cast(
            "tuple[float, float, float]",
            tuple(a + share * b for a, b in zip(had, row, strict=True)),
        )
    return {t: row for t, row in sorted(out.items()) if row[0]}


def _at_its_count(
    got: bi.Part, link: BoostLink, card: dict, board: Board, *, alone: bool
) -> bi.Part:
    """``got`` as often as its line was used, ``link`` with the count on it
    (``own_counts.on``): on each own turn the count's uses in the place of ours
    (``own_counts.level``), each worth and asking what one of ours does then (of the
    nearest turn with any). What is still asked once the ability was used (a price
    nobody counted, a condition as it resolves: CR 608.2c) is taken off as before. A
    count that only bounds them bounds the FINISHED uses (``boost_impact.taken_after``):
    the chance that its creature is there is in what each use is worth already."""
    ours, counted = _by_own_turn(got), link.own_use
    if counted is None or not ours:
        return got
    read = tuple((t, row[0]) for t, row in ours.items())
    # (the conditions are in the uses of ``got``: what is left is the creature)
    there = None if counted.holds else bi.creature_there(link, card, board)
    level = own_counts.level(link, read, there)
    if counted.holds and counted.accepted is None and _asks_still(link):
        whole = _with_nothing_asked(link, card, board, alone=alone)
        if whole:
            level = tuple(
                (t, n * min(1.0, _nearest(ours, t)[0] / _nearest(whole, t)[0]))
                for t, n in level
            )
        else:
            # what it asks is in our uses alone: no more of them than were logged
            most = replace(link, own_use=counted._replace(mark=own_counts.CEILING))
            level = own_counts.level(most, read, there)
    used = value = asked = placed = 0.0
    for turn, n in level:
        often, worth, mana = _nearest(ours, turn)
        # (a price is paid by the finished uses, those that had their creature: G793)
        had = n if there is None else n * there(turn)
        placed += n
        used += had
        value += n * worth / often
        asked += had * mana / often
    life = got.life * placed / sum(n for _t, n in read)
    return replace(got, value=value, uses=used, asked=asked, life=life, turns=())


def _nearest(
    rows: Mapping[int, tuple[float, float, float]], turn: int
) -> tuple[float, float, float]:
    """The row of ``turn``, or of the turn nearest to it that has one."""
    return rows[min(rows, key=lambda t: (abs(t - turn), t))]


def _asks_still(link: BoostLink) -> bool:
    """Whether ``link``, with its line's own count on it, still waits for something once
    it was used: the price of an offer, or its own condition as it resolves."""
    offered = bool(link.price) and link.delivery not in (_ACTIVATED, _LOYALTY)
    return link.conditional or offered


def _with_nothing_asked(
    link: BoostLink, card: dict, board: Board, *, alone: bool
) -> dict[int, tuple[float, float, float]]:
    """``link``'s uses by own turn (:func:`_by_own_turn`) as if its price were paid and
    its condition met each time; none where nothing reads it so, or it asks energy,
    whose uses are counted by what its card gives."""
    if link.energy:
        return {}
    free = replace(link, price="", own_use=None)
    return _by_own_turn(_as_read(free, card, board, lifted=True, alone=alone))


def _not_worth_it(link: BoostLink, card: dict, board: Board, got: bi.Part) -> bool:
    """Whether the line of ``link``, read as ``got``, costs more than all it gives for a
    turn (``paid.at_a_loss``): every other boost on it added, and never where one lasts
    (a counter beside the menace: Vito's Inquisitor), is unread, or is haste, whose
    attack is life (Butcher of the Horde)."""
    board = as_it_turns(link, board)
    if not got.uses or not pa.at_a_loss(card, link, board, got.value / got.uses):
        return False
    points = got.value
    for other in card_boost_links(card):
        if other.unit != link.unit or other == link:
            continue
        part = _as_read(other, card, board) if ability_link(other, card) else None
        if part is None or part.life:
            return False
        if part.word not in ("", bi.NO_GAIN, KEEPS_ITS_SIZE):
            return False
        points += part.value
    return pa.at_a_loss(card, link, board, points / got.uses)


def _as_read(
    link: BoostLink,
    card: dict,
    board: Board,
    *,
    lifted: bool = False,
    alone: bool = False,
    level: int | None = None,
    when: bi.When | None = None,
) -> bi.Part:
    """:func:`link_ability_boost` whatever its price is worth."""
    board = as_it_turns(link, board)
    got = _unit_boost(
        link, card, board, lifted=lifted, alone=alone, level=level, when=when
    )
    hasty = bi.made_haste(bi.at_its_count(link, card, board), card, board, ABILITY)
    if hasty is not None:
        return replace(hasty, asked=got.asked)
    if not lifted and level is None and when is None and tr.rider(link, card):
        return _rider_part(link, card, board, alone=alone) or bi.Part(
            ABILITY, link.unit, link.ability, word=CONDITIONAL
        )
    return got


#: "If this is the second time this ability has resolved this turn": far rarer than
#: the one condition value, and no file counts it but for a kind that enters
#: (``BoostLink.second_of``).
_RARE = frozenset({"AbilityUseCountThisTurn"})


def _rider_part(
    link: BoostLink, card: dict, board: Board, *, alone: bool
) -> bi.Part | None:
    """What a second effect under a condition adds to the one it rides on ("if five or
    more mana was spent, it also gains double strike"): the ability read with every
    condition met less the ability without it, never below 0, on the turns the
    condition holds where a file counts them (``boost_impact.rider_holds``), else at the
    one condition value (``data/quick_pass.json``, R2B.second); ``None`` where either
    has no figure."""
    there = bi.rider_holds(link, card, board)
    # an arm in a choice's place is read alone (:func:`_together`), and the choice first
    beside = (lk for lk in card_boost_links(card) if lk.unit == link.unit)
    of_it = (*_held(card, link), *beside)
    first = next(lk for lk in of_it if not (lk.conditional or lk.parked))
    held = _unit_boost(link, card, board, lifted=True, alone=alone, when=there)
    plain = _unit_boost(first, card, board, alone=alone, when=there)
    value, life = held.value - plain.value, held.life - plain.life
    uncounted = link.condition in _RARE and there is None
    if uncounted or not plain.value or (value <= 0 and life <= 0):
        return None
    row = qp.row(tr.RIDER_ID)
    share = 1 if there is not None else qp.factor(row)
    part = replace(
        held, value=max(value, 0) * share, life=max(life, 0) * share, asked=0
    )
    return qp.marked(replace(part, marks=(*part.marks, tr.RIDER_MARK)), row)


def _best_keyword(
    link: BoostLink,
    card: dict,
    board: Board,
    *,
    lifted: bool,
    alone: bool,
    level: int | None,
    when: bi.When | None,
) -> bi.Part:
    """A choice among keywords (row :data:`CHOICE_ROW`): each at its own full number,
    the best alone, as the options of any other choice (decision 125). Haste for a
    creature that is out already is worth nothing here (CR 702.10b)."""
    none = bi.Part(ABILITY, link.unit, link.ability, word=KEYWORD_CHOICE)
    read = [
        _unit_boost(
            replace(lk, picked=word, lifelink_as=link.lifelink_as),
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=when,
        )
        for lk in _held(card, link)
        for word in sorted(folded_keywords(lk) - {bp.HASTE})
    ]
    best = max(read, key=lambda part: part.value, default=none)
    return qp.marked(best, qp.row(CHOICE_ROW)) if best.value else none


def _unit_boost(
    link: BoostLink,
    card: dict,
    board: Board,
    *,
    lifted: bool = False,
    alone: bool = False,
    level: int | None = None,
    when: bi.When | None = None,
) -> bi.Part:
    """:func:`link_ability_boost` before a rider's own word is asked."""
    if (open_case := bi.solved(link)) is not None:
        there = bi.both(when, bi.once_solved(card, board, link))
        free = lifted or link.conditional  # the line's own "Solved", which is answered
        got = _unit_boost(
            open_case, card, board, lifted=free, alone=alone, level=level, when=there
        )
        return bi.if_solved(got, link) if got.value else got
    if bi.read_by_its_body(link, card):
        # (a Vehicle its own line wakes and gives flying: the body it is then)
        return bi.Part(ABILITY, link.unit, link.ability, word=bi.ITS_BODY)
    if (on := bi.awake_on(link, card, board)) is not None:
        got = _unit_boost(
            replace(link, awake=True),
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=bi.both(when, on),
        )
        return qp.quick(got, qp.row(bp.CREW_ROW)) if got.value else got
    if word := bi.uncounted_ask(link, card):
        return bi.Part(ABILITY, link.unit, link.ability, word=word)
    if level is None and (one := _one_count(link, whole(card))):

        def at_count(n: int, on: bi.When | None) -> bi.Part:
            return _unit_boost(
                link, card, board, lifted=lifted, alone=alone, level=n, when=on
            )

        read, sized = bi.by_level(one, card, board, at_count, when)
        if sized:
            joined = bi.levels_joined(
                replace(one, ability=link.ability), ABILITY, sized
            )
            idle = _uses_for_nothing(one, card, board, at_count, when)
            return replace(joined, turns=(*joined.turns, *idle))
        likeliest = sorted(read, key=lambda sp: -sp[0])
        word = next((p.word for _s, p in likeliest if p.word), bi.NO_USE)
        return bi.Part(ABILITY, link.unit, link.ability, word=word)
    # a mode read for its own option keeps the word its ability has on the whole
    # card: the run rated no modal ability
    word = ability_word(link, whole(card), lifted=lifted, alone=alone, level=level)
    if folded_keywords(link) == {bp.HASTE} and not _pt(link):
        counted = bi.at_its_count(link, card, board)
        given = bi.haste_part(counted, card, board, ABILITY)
        return given or bi.Part(ABILITY, link.unit, link.ability, word=word)
    if word == KEYWORD_CHOICE and not link.picked:
        got = _best_keyword(
            link, card, board, lifted=lifted, alone=alone, level=level, when=when
        )
        if got.value:
            return got
    held = rare_conditions.a_card_to_discard(link) if word == PRICE_WORD else None
    if held is not None:
        # "you may discard a card. If you do": as often as you have one (the card itself
        # is the draws'); "if you do" is the payment itself, no condition beside it
        read = _unit_boost(
            replace(link, price=""),
            card,
            board,
            lifted=True,
            alone=alone,
            level=level,
            when=when,
        )
        if read.value:
            known = (rare_conditions.CARD_TO_DISCARD, STATED)
            return replace(_as_often(read, held), inputs=(*read.inputs, known))
    if word == PRICE_WORD and (there := _another_to_tap(link, board)) is not None:
        got = _unit_boost(
            replace(link, price=""),
            card,
            board,
            lifted=True,
            alone=alone,
            level=level,
            when=bi.both(when, there),
        )
        if got.value:
            return qp.quick(got, qp.row(TAP_ROW))
    if word == PRICE_WORD and alone:
        # two firings paid for in one turn are left out: a price is seldom paid twice
        free = _unit_boost(
            replace(link, price="", once_a_turn=True),
            card,
            board,
            lifted=True,
            alone=True,
            level=level,
            when=when,
        )
        if (paid := _with_the_rest(link, free, card, board)) is not None:
            return paid
    met = link.delivery == _ATTACKS and link.narrowed == _ATTACKING
    loose = None if met else bi.loose_pick(link, card, board)
    if word == bi.NARROWED_PICK and loose is not None:
        easy, on, row = loose
        got = _unit_boost(
            easy,
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=bi.both(when, on),
        )
        if got.value:
            return qp.quick(got, qp.row(row))
    if word == OFF_BATTLEFIELD_EVENT and link.key_units == 1:
        # "when this card becomes plotted": once, on the turn its mana goes into the
        # plot, for a creature already there; read as an enters trigger of the card,
        # on the counted share of its casts that were plotted (CR 702.170a)
        once = replace(
            link,
            delivery=_ENTERS,
            own_moment=True,
            repeatable=False,
            handed=True,
            unpriced=(),
        )
        got = _unit_boost(
            once, card, board, lifted=lifted, alone=alone, level=level, when=when
        )
        if got.value or got.life:
            plotted = ci.cheaper_casts_input()["keyword"]["Plot"]["share"]
            return bi.having_part(got, plotted, PLOTTED_ROW)
    if word == bi.GRANTED and link.given_event is not None:
        # "Equipped creature has 'Whenever you cast a noncreature spell, this creature
        # gets +2/+0 until end of turn'": each time that event comes while it is on one
        got = bi.on_its_bearer(link, card, board, when)
        if got is not None:
            return got
    if (
        word == bi.GRANTED
        and link.delivery == "granted:ability"
        and link.who == "bearer"
        and link.mana_in
        and bi._attached_kind(card) == bi.AURA  # noqa: SLF001
    ):
        # "Enchanted creature has '{R}: ...'": its creature's own ability, while the
        # Aura stays on it
        own = replace(
            link, handed=True, granted=False, delivery=_ACTIVATED, who=_ONE, unpriced=()
        )
        on = bi.on_its_creature(card, board)
        got = _unit_boost(
            own,
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=bi.both(when, on),
        )
        if got.value:
            return qp.marked(got, qp.row(bi.HANDED_ROW))
    if word == bi.BEARER and (worn := bi.on_the_wearer(link, whole(card))) is not None:
        easy, kind_on = worn
        there = having_of(kind_on, card, board) if kind_on else None
        got = _unit_boost(
            easy,
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=bi.both(when, there) if there else when,
        )
        if got.value:
            return qp.quick(got, qp.row(WEARER_ROW))
        if _is_zero(got, link):
            return got
    of_a_kind = (
        _event_of_a_kind(link, card, board)
        if word == bi.NARROWED_PICK and link.watch_narrowed
        else None
    )
    if of_a_kind is not None:
        easy, on = of_a_kind
        got = _unit_boost(
            easy,
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=bi.both(when, on),
        )
        if got.value:
            row = qp.row(bi.PART_ROW)
            return (qp.quick if on is None else qp.marked)(got, row)
        if _is_zero(got, link):
            return got
    if word == bi.NO_CELL and (share := bi.share_there(link, card, board)) is not None:
        got = _unit_boost(
            replace(link, narrowed=()),
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=bi.both(when, share),
        )
        if got.value:
            return qp.marked(got, qp.row(bi.PART_ROW))
    if word in _ALONE_ROWS and not alone:
        got = _unit_boost(
            link, card, board, lifted=lifted, alone=True, level=level, when=when
        )
        if got.value:
            return qp.marked(got, qp.row(_ALONE_ROWS[word]))
        if _is_zero(got, link):
            return got
    tallied = word == CONDITIONAL and not lifted and fed.tallied(link, card, board)
    if word == CONDITIONAL and not lifted and (link.asks or tallied):
        # a condition that asks you to have a kind is answered, never assumed (B8), as
        # one on the counters the card's own lines put on it
        def lifted_on(on: bi.When | None) -> bi.Part:
            return _unit_boost(
                link, card, board, lifted=True, alone=alone, level=level, when=on
            )

        # ``when``: the share of a counted amount's level this is read for
        read, there = lifted_on(when), bi.holding(link, card, board)
        if there is not None and _is_zero(read, link):
            return read
        if there is not None and read.value:
            return bi.on_its_turns(read, lifted_on(bi.both(when, there)))
    if word == CONDITIONAL and not lifted:
        read = link_ability_boost(
            link, card, board, lifted=True, alone=alone, level=level, when=when
        )
        if _is_zero(read, link):
            return read
        if read.value and link.condition == bi.CHOSEN_MODE:
            # met by the choice made as it enters: each choice at its full number
            return qp.quick(read, qp.row(bi.CHOSEN_MODE_ROW))
        if read.value and not read.word and (things := bi.things_asked(link)):
            return bi.at_things(read, things)
    if word and word != THIN:
        got = (
            None
            if lifted
            else qp.reread(
                qp.BOOST,
                word,
                link,
                lambda lk: _unit_boost(
                    lk,
                    card,
                    board,
                    lifted=True,
                    alone=alone,
                    level=level,
                    when=when,
                ),
                *_held(card, link, level=level),
            )
        )
        return (
            got
            if got is not None
            else bi.Part(
                ABILITY,
                link.unit,
                link.ability,
                word=qp.out_word(qp.BOOST, word, link, *_held(card, link, level=level)),
            )
        )
    if lifted:
        link = _lift(link)
    held = _held(card, link, lifted=lifted, alone=alone, level=level)
    live = tuple(lk for lk in held if not lk.conditional)
    unit = _unit_link(link, live)
    rule = ARRIVAL if link.energy_others is not None else use_rule(link)
    part = (
        _by_rule(link, card, board, unit, rule, when=when)
        if rule
        else _rated(link, card, board, unit, live, thin=word == THIN, when=when)
    )
    part = _paid_share(part, link.price)
    if not part.value:
        word = _body_word(bi.its_body(unit, card)) if unit.who == _SELF else ""
        if not word:
            unread = bi.repeats_unread(link, card, board)
            word = bi.REPEATS_UNREAD if unread else bi.NO_GAIN
        return bi.Part(ABILITY, link.unit, link.ability, word=word)
    if (
        rule == ARRIVAL
        and unit.who == _SELF
        and bp.HASTE in folded_keywords(unit)
        and not link.conditional
    ):
        # haste as it comes: its own arrival turn's attack, on the arrivals it has it
        came = arrival_rows(card, board)
        there = sum(w for _t, w in bi.weighed(came, when))
        life, _how = bi.own_haste(link, card, board)
        part = replace(part, life=life * there / (sum(w for _t, w in came) or 1.0))
    if bi.pick_kind(unit):
        # whoever may pick any creature may pick one of the kind: never above it
        anyone = _unit_boost(
            replace(link, narrowed=()),
            card,
            board,
            lifted=lifted,
            alone=alone,
            level=level,
            when=when,
        )
        if not anyone.word:
            part = replace(part, value=min(part.value, anyone.value))
        part = qp.marked(part, qp.row(bi.PICK_ROW))
    if bi.attackers_read(unit):
        part = qp.marked(part, qp.row(bi.ATTACKERS_ROW))
    if link.watch_narrowed == bi.SADDLED:
        part = bi.having_part(part, having.turn_counts()["saddled"], bi.SADDLED_ROW)
    if unit.base_set:
        part = qp.marked(part, qp.row(BASE_ROW))
    if link.energy_others is not None:
        return qp.quick(part, qp.row(OTHERS_ROW))
    if rule == FACE_UP:
        return qp.quick(part, qp.row(rule))
    if rule == ENERGY_RULE and not energy.is_event(link.energy):
        return part
    if rule or word == THIN:
        return qp.marked(part, qp.row(rule or THIN_ROW))
    return bp.on_its_body(part, card) if unit.who == _SELF else part


def _rated(
    link: BoostLink,
    card: dict,
    board: Board,
    unit: BoostLink,
    live: tuple[BoostLink, ...],
    *,
    thin: bool,
    when: bi.When | None = None,
) -> bi.Part:
    """The unit's worth at its M-T2 rate cell (decision 61), its thin cell where
    ``thin``."""
    data = ability_boost_rates()
    mv, stays = printed_value(card), stays_as(card)
    out = bi.weighed(turn_weights(mv, board, stays), when)

    def mana_on(turn: int) -> float:
        return _x_paid(unit, board, turn)[1]

    band = None
    if link.base_x and (there := sum(w for _u, w in out)):
        band = round(sum(w * mana_on(u) for u, w in out) / there)
    key = _cell(link, live, thin=thin, band=band)[0]
    cell = data["rows"][key]
    f = data["read"]["half_round"][link.held]
    s_own = float(cell[_OWN]["rate"])
    s_opp = 0.0 if link.sorcery_speed else float(cell[_OPP]["rate"])
    own, opp = _shares(cell[_OWN]), _shares(cell[_OPP])
    row = key.split("|")[0]
    came_as = _arrival_cell(link, card, unit, live, row)
    s_arr, arr, arr_thin, cls = 0.0, _ONCE, False, WAITS
    if came_as:
        found, arr_thin, cls = came_as
        s_arr = float(found["per_arrival"])
        arr = _arrival_shares(found, cell[_OWN])
    if unit.once_a_turn or unit.base_x or (unit.base_set and unit.who == _SELF):
        # "Activate only once each turn", or all your mana paid as X: a use-turn
        # holds one use, never k stacked
        own = opp = arr = _ONCE
    denom = f[_OWN] * s_own + f[_OPP] * s_opp
    c = min(1.0, 1 / denom) if denom else 1.0
    # a use that waits out summoning sickness has none on the turn it arrives (CR
    # 302.6): no cell reads it. An idle one's uses are worth nothing, their mana
    # counted
    came = arrival_rows(card, board) if came_as else ()
    arrived = bi.weighed(came, when)
    on_own = {u: _turn_worth(unit, card, board, u, own) for u, _w in out}
    on_theirs = (
        {u: _turn_worth(unit, card, board, u, opp) for u, _w in out} if s_opp else {}
    )
    as_it_came = {
        t: _on_arrival(unit, card, board, t, arr, sick=_sick(card, unit))
        for t, _a in arrived
        if cls == ABLE
    }
    value = sum(
        w
        * c
        * (
            f[_OWN] * s_own * on_own[u]
            + (f[_OPP] * s_opp * on_theirs[u] if s_opp else 0)
        )
        for u, w in out
    )
    if cls == ABLE:
        value += sum(a * s_arr * as_it_came[t] for t, a in arrived)
    used = sum(w * (s_own * _kbar(own) + s_opp * _kbar(opp)) for _u, w in out) + sum(
        a * s_arr * _kbar(arr) for _t, a in arrived
    )

    def by_turn(at: int, often: float, worth: float, u: int) -> Used:
        return at, often, worth, often * mana_on(u) * tapped_price_on(at, "use")

    # a round is the opponent's turn after own turn ``u``, then your turn ``u + 1``
    turns = (
        *(
            by_turn(
                u + 1, w * s_own * _kbar(own), w * c * f[_OWN] * s_own * on_own[u], u
            )
            for u, w in out
        ),
        *(
            by_turn(
                u, w * s_opp * _kbar(opp), w * c * f[_OPP] * s_opp * on_theirs[u], u
            )
            for u, w in out
            if s_opp
        ),
        *(
            by_turn(t, a * s_arr * _kbar(arr), a * s_arr * as_it_came.get(t, 0.0), t)
            for t, a in arrived
        ),
    )
    asked = 0.0
    if link.delivery == _ACTIVATED and (link.mana_in or unit.base_x):
        asked = sum(
            w
            * mana_on(u)
            * (
                s_own * _kbar(own) * tapped_price_on(u + 1, "use")
                + s_opp * _kbar(opp) * tapped_price_on(u, "use")
            )
            for u, w in out
        ) + sum(
            a * s_arr * _kbar(arr) * mana_on(t) * tapped_price_on(t, "use")
            for t, a in arrived
        )
    marks = _marks(unit, link, card, key, live)
    if cls == IDLE:
        marks += (ARRIVAL_IDLE,)
    return bi.Part(
        ABILITY,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=_inputs(unit, board, out, asked=bool(asked))
        + (((THIN_CELL, STATED),) if thin or arr_thin else ()),
        marks=marks,
        asked=asked,
        uses=used,
        turns=turns,
    )


def _by_rule(
    link: BoostLink,
    card: dict,
    board: Board,
    unit: BoostLink,
    rule: str,
    when: bi.When | None = None,
) -> bi.Part:
    """The unit's worth with its uses given by rule (decision 79), one use a
    use-turn, half a round each (G223.1): the card's own entering one use on each
    arrival turn, on your other creatures where it can't attack yet (CR 302.6);
    a Saga's chapter ``N`` one use on turn ``a + N - 1`` of each arrival ``a`` (CR
    715.3c); a step's trigger one use on each own turn out; any other event
    ``Board.event_rate`` uses on each own turn out; being turned face up as its
    entering, "enters or attacks" as its entering and an attack trigger's measured
    uses after (slice B6)."""
    if rule == ENTERS_ATTACKS:
        came = _by_rule(link, card, board, unit, ARRIVAL, when=when)
        attack, unit = _own_attack(link, card), _own_attack(unit, card)
        went = _rated(attack, card, board, unit, (unit,), thin=True, when=when)
        return replace(
            came,
            value=came.value + went.value,
            inputs=tuple(dict.fromkeys((*came.inputs, *went.inputs))),
            marks=tuple(dict.fromkeys((*came.marks, *went.marks))),
            turns=(*came.turns, *went.turns),
        )
    if rule == ENLIST_ROW:
        attack = _own_attack(link, card)
        one = replace(_own_attack(unit, card), verb=ENLIST_ROW)
        return _rated(attack, card, board, one, (one,), thin=True, when=when)
    if rule == EVENT_RULE and link.event_itself:
        # "this creature or another Human": its own entering, then the others'
        came = _by_rule(link, card, board, unit, ARRIVAL, when=when)
        alone = replace(link, event_itself=False)
        rest = _by_rule(alone, card, board, unit, rule, when=when)
        return replace(
            rest,
            value=came.value + rest.value,
            uses=came.uses + rest.uses,
            inputs=tuple(dict.fromkeys((*came.inputs, *rest.inputs))),
            marks=tuple(dict.fromkeys((*came.marks, *rest.marks))),
            turns=(*came.turns, *rest.turns),
        )
    f = ability_boost_rates()["read"]["half_round"][link.held]
    used = 0.0
    by_turn: list[Used] = []
    marks = [CASTS_EACH if rule == PROWESS_RULE else ONE_A_TURN]
    if rule == PROWESS_RULE:
        own, other = (
            ci.casts_by_turn("yours", side, _NONCREATURE, board)
            for side in ("own", _OTHER)
        )
        turns = bi.weighed(
            turn_weights(printed_value(card), board, stays_as(card)), when
        )
        value = sum(
            w
            * (f[_OWN] * _casts_on(own, u + 1) + f[_OPP] * _casts_on(other, u))
            * _turn_worth(unit, card, board, u, _ONCE)
            for u, w in turns
        )
    elif rule in (ARRIVAL, CHAPTER, FACE_UP):
        sick = link.chapter <= 1 and _sick(card, unit)
        if sick:
            marks.append(ARRIVAL_OTHERS)
        if rule == CHAPTER:
            marks.append(CHAPTER_KEPT)
        turns = bi.weighed(
            bi.chapter_rows(link, card, board),
            bi.both(when, _others_out(link, card, board)),
        )
        value = sum(
            a * _on_arrival(unit, card, board, t, _ONCE, sick=sick) for t, a in turns
        )
        used = sum(a for _t, a in turns)
        by_turn = [
            (t, a, a * _on_arrival(unit, card, board, t, _ONCE, sick=sick), 0.0)
            for t, a in turns
        ]
    elif rule in (LOYALTY_RULE, WOKEN_ATTACK):
        marks = [WALKER_USES if rule == LOYALTY_RULE else WOKEN_USES]
        counted = bi.at_its_count(link, card, board)
        turns, _once = _profile(counted, card, board, [], when)
        # used on your own turn ``u``: its combat ends round ``u - 1``
        # (:func:`_on_arrival`)
        value = sum(
            w * _on_arrival(unit, card, board, u, _ONCE, sick=False) for u, w in turns
        )
        used = sum(w for _u, w in turns)
    else:
        if link.turns == _EACH:
            marks.append(EACH_STEP)
        # a warped card's one turn holds the land drop or step that is yours
        warped = isinstance(board.face, OneTurn) and (
            link.landfall
            or (rule == STEP and link.turns != _EACH and link.step not in PASSED_STEPS)
        )
        if warped:
            board = on_own_turn(board)
        turns = turn_weights(printed_value(card), board, stays_as(card))
        worth = {u: _turn_worth(unit, card, board, u, _ONCE) for u, _w in turns}
        link = fed.on(link, card, board)
        own_lines = how_often.brought(link)

        def uses_on(came: int, u: int) -> tuple[float, float]:
            """The uses of own turn ``u`` and of the opponent's after it: a step's one;
            an event's as counted, your own turn's from the turn after the card
            arrives."""
            if link.energy:
                return energy.uses_on(link.energy, u - came), 0.0
            if rule == STEP:
                return 1.0, 0.0
            own, after = bi.event_uses(link, board, u, stacks=_pt(unit))
            if warped:
                return own, 0.0
            return (own if u > came else own_lines), after

        def on(came: int, u: int, own: float, after: float) -> float:
            """The worth of those uses. A round is the opponent's turn ``u``, then your
            turn ``u + 1``: a step's use is that round's; an event is counted a turn at
            a time, so your own turn ``u``'s are round ``u - 1``'s: on the turn it
            arrives, those its own lines bring (a warped card's: every one), as an
            arrival's are read."""
            if rule in (STEP, ENERGY_RULE):
                return f[_OWN] * own * worth[u]
            before = 0.0
            if own and u == came:
                sick = _sick(card, unit)
                before = own * _on_arrival(unit, card, board, u, _ONCE, sick=sick)
            elif own:
                before = f[_OWN] * own * worth[u - 1]
            return before + f[_OPP] * after * worth[u]

        value = used = 0.0
        most = link.counter_uses if rule == STEP else None
        # its own combat's boost has no use on the turn it comes
        idle = rule == STEP and _buys_nothing_as_it_comes(link, card, unit)
        for came, turns_on in arrival_profiles(
            printed_value(card), board, stays_as(card)
        ):
            # a step's one use a turn: the counters it entered with pay for that
            # many turns of each copy's and no more
            out = turns_on[:most] if isinstance(most, int) and most > 0 else turns_on
            for u, w in bi.weighed(out, when):
                own, after = uses_on(came, u)
                value += w * on(came, u, own, after)
                # a step's round ends with your own turn after it, an event's own uses
                # are that turn's
                at = u + 1 if rule in (STEP, ENERGY_RULE) else u
                by_turn.append((at, w * own, w * on(came, u, own, 0.0), 0.0))
                by_turn.append((u, w * after, w * on(came, u, 0.0, after), 0.0))
                if not (idle and u == came):
                    used += w * (own + after)
    here = MEASURED if _measured(board) else CARRIED
    counted = link.energy and not energy.is_event(link.energy)
    paid = (energy.PAID, STATED if counted else qp.QUICK)
    inputs: list[tuple[str, str]] = [
        paid if link.energy else (RULE_USES, qp.QUICK),
        (HALF_ROUND, STATED),
        (TURNS_OUT, MEASURED if _measured(board) else STATED),
    ]
    if rule == EVENT_RULE and link.event_row != UNLOCKS:
        inputs.append(
            (bi.EVENT_COUNT, here) if link.event_row else (EVENT_RATE, STATED)
        )
    if rule == PROWESS_RULE:
        inputs.append(
            (PROWESS_CASTS, ci.own_cast_rates_input()["meta"]["boards"][board.name])
        )
    inputs += _static_rows(unit, turns, here)
    if unit.who != _SELF:
        inputs += [(bi.MIX, here), (bi.COUNT, MEASURED if _measured(board) else STATED)]
        if unit.who == _GROUP:
            inputs += bi.narrowed_rows(unit, board)
    if any(t > bp.rated_turns() for t, _w in turns):
        inputs.append((bi.TAIL, STATED))
    marks += (
        [bi.GROSS, *([bi.UNREAD_HASTE] if bp.HASTE in folded_keywords(unit) else [])]
        if unit.who == _SELF
        else list(_anthem_marks(unit))
    )
    if unit.side == _EITHER:
        marks.append(bi.EITHER)
    part = bi.Part(
        ABILITY,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=tuple(dict.fromkeys(inputs)),
        marks=tuple(dict.fromkeys(marks)),
        uses=used,
        turns=tuple(by_turn),
    )
    return qp.marked(part, qp.row(bi.UNLOCK_ROW)) if link.event_row == UNLOCKS else part


def _casts_on(rows: list[float], turn: int) -> float:
    """Your noncreature casts on your or the opponent's turn ``turn`` (its own
    count, from 1); past the file's last turn, its last turn's (the stated tail)."""
    return float(rows[min(turn, len(rows)) - 1])


def _inputs(
    unit: BoostLink,
    board: Board,
    out: tuple[tuple[int, float], ...],
    *,
    asked: bool,
) -> tuple[tuple[str, str], ...]:
    """A sized part's inputs, each with its own status (decision 65: the rates
    carried to Brawl and Commander)."""
    here = MEASURED if _measured(board) else CARRIED
    rows: list[tuple[str, str]] = [
        (USE_RATE, here),
        (K_SHARES, here),
        (ARRIVAL_RATE, here),
        (HALF_ROUND, STATED),
        (TURNS_OUT, MEASURED if _measured(board) else STATED),
    ]
    rows += _static_rows(unit, out, here)
    if unit.who != _SELF:
        rows += [(bi.MIX, here), (bi.COUNT, MEASURED if _measured(board) else STATED)]
        if unit.who == _GROUP:
            rows += bi.narrowed_rows(unit, board)
    if any(t > bp.rated_turns() for t, _w in out):
        rows.append((bi.TAIL, STATED))
    if asked:
        rows.append((USE_PRICE, STATED))
    return tuple(dict.fromkeys(rows))


def _marks(
    unit: BoostLink,
    link: BoostLink,
    card: dict,
    key: str,
    live: tuple[BoostLink, ...],
) -> tuple[str, ...]:
    data = ability_boost_rates()
    cell = data["rows"][key]
    marks: list[str] = []
    if cell["pooled"] or f"|{_WHOLE}" in key:
        marks.append(POOLED_BANDS)
    opp_read = not link.sorcery_speed and cell[_OPP]["rate"]
    if cell[_OWN]["k_pooled"] or (opp_read and cell[_OPP]["k_pooled"]):
        marks.append(K_POOLED)
    if key.split("|", maxsplit=1)[0] in data["meta"]["lower_bound_rows"]:
        marks.append(LOWER_BOUND)
    if link.sorcery_speed:
        marks.append(SORCERY)
    if len(live) < len(_held(card, link)):
        marks.append(CONDITIONAL_PART)
    marks.append(ARRIVAL_POOLED)
    if unit.who == _SELF:
        marks.append(bi.GROSS)
        kws = folded_keywords(unit)
        if bp.HASTE in kws:
            marks.append(bi.UNREAD_HASTE)
    else:
        marks.extend(_anthem_marks(unit))
    if unit.side == _EITHER:
        marks.append(bi.EITHER)
    if (link.mana_in or unit.base_x) and link.delivery == _ACTIVATED:
        marks.append(SPENDS)
    return tuple(dict.fromkeys(marks))


def _doing(link: BoostLink) -> BoostLink:
    """``link`` with every fact of the event that opens it blanked: what it does."""
    return replace(
        link,
        unit="",
        ability="",
        delivery="",
        unpriced=(),
        gates=(),
        watch_narrowed=(),
        watch_subtype=False,
        event_row="",
        event_narrowed=False,
    )


def _events_added(
    scored: list[tuple[float, BoostLink]],
) -> list[tuple[float, BoostLink]]:
    """``scored`` with the two events of one line added: "whenever an enchantment
    you control enters and whenever you fully unlock a Room" is two triggers that do
    the same thing, both read by rule, so their uses add (every other pair keeps
    ``sum_by_ability``'s best of)."""
    out: list[tuple[float, BoostLink]] = []
    for value, link in scored:
        for at, (had, first) in enumerate(out):
            if (
                UNLOCKS in (link.event_row, first.event_row)
                and link.event_row != first.event_row
                and use_rule(link) == use_rule(first) == EVENT_RULE
                and _doing(link) == _doing(first)
            ):
                out[at] = (had + value, first)
                break
        else:
            out.append((value, link))
    return out


def _beside_the_first(first: BoostLink, link: BoostLink) -> bool:
    """Whether ``link`` is the keyword a line hands your creatures beside the power or
    toughness it gives the card itself, or another group of them (``first``: "all other
    attacking creatures get +1/+1. Other red attacking creatures gain trample")."""
    apart = first.who == "self" or (
        first.who == "group" and first.narrowed != link.narrowed
    )
    return (
        apart
        and bool(first.power or first.toughness or first.amount == "counted")
        and not first.option
        and link.who == "group"
        and bool(link.keywords)
        and not (link.power or link.toughness)
        and first.instruction != link.instruction
    )


#: The word on a figure whose choice has haste among its other options.
OR_ITS_HASTE = (
    "the better of a choice's options alone: of the same uses, and never added, haste's"
    " attacks, {:.3g} life points"
)
#: The word on a life that one option of a choice gives (decision 125, ruling G808).
ONE_OPTION = (
    "one of {} options of a choice, read as picked at every use and never added to the"
    " others: at most"
)
#: One option of a choice: a mode's, or a branch of "your choice of first strike or
#: lifelink" (``BoostLink.either``); neither for a line with no choice.
type Arm = tuple[object, str]


def _out_of(link: BoostLink, card: dict) -> int:
    """How many options the choice has that ``link`` is one of, each use taking one; 0
    for a line with no such choice."""
    if (taken := link.option) is not None:
        # a way to cast it (face up or down) is no choice of the line's, and one
        # option printed is none
        if is_casting(taken) or taken.printed <= 1:
            return 0
        return taken.printed if taken.chosen == 1 else 0
    at = gates.unit_of(card, link) if link.either else None
    if at is None:
        return 0
    nodes = at[0].units[at[1]].iter_typed()
    return next(len(list_field(n, "branches")) for n in nodes if tag_of(n) == _CHOICE)


def as_its_option(link: BoostLink, card: dict, board: Board) -> bi.Part:
    """:func:`link_ability_boost` for the row of ``link`` alone: where the life its unit
    reads is another option's of a choice of keywords, what this one gives ("vigilance,
    lifelink, or hexproof": vigilance's own points)."""
    got = link_ability_boost(link, card, board)
    if not (got.drained and link.either) or _LIFELINK in folded_keywords(link):
        return got
    return link_ability_boost(replace(link, lifelink_as=AS_LIFE), card, board)


def _added(first: bi.Part, other: bi.Part) -> bi.Part:
    """``first`` with what ``other`` gives in the same use."""
    return replace(
        first,
        value=first.value + other.value,
        life=first.life + other.life,
        drained=first.drained + other.drained,
        damage=first.damage + other.damage,
    )


def _take(
    options: dict[Arm, tuple[bi.Part, BoostLink]], part: bi.Part, link: BoostLink
) -> None:
    """Add ``part`` to what its option of a choice gives: each link of one recipient
    reads the option's one worth, so the first stands; the second recipient of a branch
    ("this creature AND up to one other target creature both gain your choice of ...")
    gets it beside the first (CR 608.2c)."""
    arm = (link.option, link.either)
    had = options.get(arm)
    if had is None:
        options[arm] = (part, link)
    elif link.either and link.who != had[1].who:
        options[arm] = (_added(had[0], part), had[1])


def ability_boosts(card: dict, board: Board) -> AbilityBoosts:
    """``card``'s one-turn boosts by abilities on ``board``: each ability unit
    counted once (its links read one worth), units sharing an ability key the best
    of them (``impact.sum_by_ability``), their uses' mana beside; and a sorcery's
    keyword for the turn (:func:`spell_keyword`), beside the counter the boost number
    reads, never the better of the two."""
    links = [lk for lk in card_boost_links(card) if ability_link(lk, card)]
    read = tuple(link_ability_boost(lk, card, board) for lk in links)
    parts = _by_their_rows(read, links)
    once: dict[tuple[str, bool], tuple[bi.Part, BoostLink]] = {}
    arms: dict[tuple[str, bool], dict[Arm, tuple[bi.Part, BoostLink]]] = {}
    for p, lk in zip(parts, links, strict=True):
        # haste is asked for on the turn the card comes, a choice's other keywords on
        # the turns after it (Shifting Ceratops): each a use of its own
        key = (lk.unit, not p.value)
        worth = p.value or p.life or p.drained or p.damage
        if not worth or tr.RIDER_MARK in p.marks:
            continue
        _take(arms.setdefault(key, {}), p, lk)
    or_haste = 0.0
    for key, options in arms.items():
        # of a choice's options the best alone, each read at its own full number
        first, *others = options.values()
        better = [got for got in others if got[1].option or got[1].either]
        once[key] = max((first, *better), key=lambda got: _in_points(got[0], board))
        left = [p for p, lk in options.values() if lk.either != once[key][1].either]
        or_haste += sum(p.life for p in left)
    for p in parts:
        # a second effect under a condition adds to its unit's own boost
        at = next((k for k in ((p.unit, False), (p.unit, True)) if k in once), None)
        if tr.RIDER_MARK in p.marks and at is not None:
            first, lk = once[at]
            once[at] = (qp.marked(_added(first, p), qp.row(tr.RIDER_ID)), lk)
    for p, lk in zip(parts, links, strict=True):
        # "this creature gets +1/+0 and creatures you control gain trample": two
        # instructions on two recipients, both of them each time (CR 608.2c)
        key = (lk.unit, not p.value)
        if key in once and _beside_the_first(once[key][1], lk):
            first, own = once[key]
            once[key] = (_added(first, p), own)
    # two abilities that set the same body's size for the turn: the better one alone,
    # save where the log counted each (Reptil, Dinomorpher): shares of the same copies
    bases = [
        k
        for k, (_p, lk) in once.items()
        if lk.base_set
        and lk.who == _SELF
        and not own_counts.is_counted(card, lk.unit, board)
    ]
    for spare in sorted(bases, key=lambda k: -once[k][0].value)[1:]:
        del once[spare]
    sized = _events_added([(p.value, lk) for p, lk in once.values()])
    sized = own_counts.counted_apart(card, sized, board)
    worn = any(lk.who == _BEARER or lk.hosted is not None for _p, lk in once.values())
    brief = tuple(
        part
        for lk in card_boost_links(card)
        if (part := spell_keyword(lk, card, board)) is not None
    )
    return AbilityBoosts(
        yours=(sum_by_ability(sized) if sized else 0.0) + sum(p.value for p in brief),
        parts=(*parts, *brief),
        words=tuple(dict.fromkeys(p.word for p in parts if p.word)),
        status=bi.status_of((*(p for p, _lk in once.values()), *brief))
        if sized or brief
        else "",
        asked=sum(p.asked for p, _lk in once.values()),
        life=sum(p.life for p, _lk in once.values()),
        drained=sum(p.drained for p, _lk in once.values()),
        damage=sum(p.damage for p, _lk in once.values()),
        one_of=max(
            (_out_of(lk, card) for p, lk in once.values() if p.drained), default=0
        ),
        or_haste=or_haste,
        equips=bi.equip_mana(card, board) if worn else 0.0,
    )


#: The words a reader may meet, the boost number's it reuses included.
ALL_WORDS: tuple[str, ...] = (
    *WORDS,
    bi.GRANTED,
    bi.ONE_MORE,
    bi.WHOM_UNREAD,
    bi.X_WORD,
    bi.COUNTED_WORD,
    bi.NARROWED_PICK,
    bi.NO_CELL,
    bi.THIN,
    LAND,
    bi.NO_COLUMN,
    bi.TURN_REACH,
    bi.TRIGGER_KEYWORD,
    bi.TRIGGER_KEYWORD_HELD,
    bi.NO_CREATURE,
    bi.UNREAD_BODY,
    bi.NO_GAIN,
    bi.REPEATS_UNREAD,
    bi.BEARER,
    PARKED_WORD,
    PROTECTION_WORD,
    HASTE_WORD,
)

__all__ = [
    "ABILITY",
    "ALL_WORDS",
    "AbilityBoosts",
    "ability_boost_rates",
    "ability_boosts",
    "ability_link",
    "ability_word",
    "link_ability_boost",
    "spell_keyword",
]
