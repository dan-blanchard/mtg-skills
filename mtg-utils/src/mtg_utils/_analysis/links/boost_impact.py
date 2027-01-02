"""The boost number for +1/+1 COUNTERS (slice B1) and for ANTHEMS AND LASTING
KEYWORD GRANTS (slice B2): what the counters a card's text puts on creatures of yours,
and the statics it gives a group of yours, are worth, over a game, per seen copy
(``links.boosts``; ADR-0070's amendments "the boost number: +1/+1 counters" and "the
boost number: anthems and lasting keyword grants"; the design
``drafts/design-boosts.md`` sections 1, 2.1 to 2.4 and 7's B1 and B2).

WHAT A POINT ADDS (G753 (3), G762; ADR-0070's amendment "what a counter adds is measured
on the same creature"): the body file's ``step`` (``body_presence.step_of``,
``step_at``) says, by class and own turn, what one more point of power and one more of
toughness are worth on the SAME creature: for one turn (its rent) and for as long as the
creature stays (its stock). It is one line up to P+T 6 with a second slope past it, so a
boost adds something at every size, on a creature with reach too, and never the
difference of two sizes' own worths, which holds what else larger creatures do.
:func:`risen` and :func:`body_risen` read it; a granted flight adds what the curve's
flying line does.

THE ANTHEM (B2, :data:`ANTHEM`: a static of yours on a group, held while its source
stays, CR 604.2, applying at each moment to whatever its text indicates, CR 611.3a):
``sum_u w(u) n(u) sum_{s,f} MIX_u(s,f) [step_{s,f}(u) + sum_j without_u(j|k)
rho_j(u)]``: ``w(u)`` the shared use machinery's weight of a static on own turn ``u``
(the source's turns out); ``n(u)`` the creatures its group reaches (:func:`group_reach`,
a counter group's count); the step's RENT (per turn, not its stock: a creature that
leaves loses it) for the static's P/T change, STATED; each granted keyword with a
measured column ``j`` (``body_presence.columns_of``: haste never) at its printed rent on
the kind after, on the share of the printed kind without it (``boost_inputs.json``'
``kw``), STATED (decision 30). The links of one static unit add (its filter's arms).
Unsized with a word: protection keywords (the protection slice's), haste (the arrival
attack: its arriving bodies' power and kind unmeasured), keywords with no column, a
condition, a count or X, a narrowing the mix has no cell for or a thin one, a lowering,
an opponent's side.

AURAS AND EQUIPMENT (B3, the design's 2.5: a static of the card on the creature it is
attached to, ``held`` :data:`~links.boosts.ATTACHED`, ``who`` ``bearer``), the bearer
your AVERAGE creature (the board-weighted mix, one there: ``P(N >= 1)``; ruling 10,
stated), the P/T change and the measured keyword columns read as B2 reads them.
:data:`EQUIPMENT` (a card that moves itself onto a creature of yours: an equip, CR
702.6a, or its own arrival's attach; it stays when its creature leaves, CR 301.5c,
704.5n, and moves on): RENTS each own turn it is out, ``sum_u w(u) P1(u) sum_{s,f}
MIXb_u(s,f) [step_{s,f}(u) + sum_j without_u(j|k) rho_j(u)]``; the equip link reads the
same worth (its facts are the statics' copy, ``boosts._bearer_copy``), counted once on
the statics; the mana its equips ask that had a use beside it, never added: ``c sum_u
P1(u) [f a(u) + h (w(u) - a(u))] use(u)``, ``c`` the equip's mana, ``a(u)`` the copy's
arrival, ``f`` 0 where its own arrival attaches it, ``h`` the board's first-turn
creature hazard (``1 - survives_creature[1]``), ``use(u)`` the seam's forced share
(``mana_impact.tapped_price_on(u, "use")``, the owner's decision 24), every factor
stated (M-E). :data:`AURA` (no such move: it goes with its creature, CR 704.5m): a STOCK
from its cast, ``sum_a A(a) P1(a) sum MIXb_a [STEP_{s,f}(a) + sum_j without_a(j|k)
R_j(a)]``, ``STEP`` the step's stock and ``R_j`` the keyword's
(``body_presence.keyword_stock_of``). Unsized with a word: a card whose own arrival
attaches it to a creature it makes (living weapon, CR 702.92a; For Mirrodin!, CR
702.163a: that first bearer unread, the owner's decision 13); an attach of another
card's Aura or Equipment; one to a creature the tree does not name; one to an opponent's
creature; a shrink or a defender grant (a drawback: the leave family's kill, else
opposing bodies read by nothing); a creature card that is attached only sometimes
(bestow, reconfigure: its printed body is the body family's); and B2's words for what
the static grants.

CR 122.1a: "A +X/+Y counter on a creature ... adds X to that object's power and Y to
that object's toughness." CR 613.4c (layer 7c): counters that modify power and
toughness are applied. CR 122.2: counters on an object "cease to exist" when it
changes zones, so a counter stays with its creature for the creature's stay.

THE UNIT: points of win chance (``links.body_presence``' unit): the change in the body
family's worth of the creature a counter lands on. A counter that lands on own turn
``t`` stays with its creature: its points at the step's STOCK of that turn (past the
last rated turn that turn's, stated), its creature's future included. ``d`` is one use's
P/T change: one counter's times the counters (CR 122.1a). A flier stays a flier.

THE FOUR KINDS (:class:`Part`'s ``kind``), each over the uses the shared machinery
gives (``life_impact.reading`` with the count-once ceiling, ``life_impact.uses``:
``q(t)``, the expected uses on own turn ``t`` per seen copy, the card's turns out
inside), times ``life_impact.chance`` (the delivered share, the owner's G6):

* ANOTHER (one creature of yours, chosen: the owner's decision 32, each counter on a
  fresh AVERAGE creature of yours): ``sum_t q(t) c(t) sum_{s,f} MIXb_t(s,f)
  STEP_{s,f}``, the BOARD-weighted mix (one creature picked); ``c(t)`` the chance there
  is one: 1 for a creature's own ability (it can target itself), ``P(N >= 2 | N >= 1)``
  where it says "another", ``P(N >= 1)`` for a spell, a noncreature or a use from the
  hand.
* A GROUP (each creature of yours a filter names): ``sum_t q(t) E(t) sum MIXe_t STEP``,
  the ENTRY-weighted mix; ``E(t)`` the creatures it reaches: ``E[N | N >= 1]`` for a
  creature's own ability, ``E[N - 1 | N >= 1]`` where it says "other", ``P(N >= 1)
  E[N | N >= 1]`` otherwise; a narrowed group (a type, colourless, tokens) times its
  share, its own mix.
* ITSELF: the card's own printed body grown, ``sum_t q(t) E_j[STEP(t; d(j+1)) - STEP(t;
  d j)]`` from its printed size, ``j`` the placements before ``t``: an exact sum over a
  copy's own arrival (``impact.arrival_profiles``) with each own turn's uses taken as
  independent (stated), its whole part and one more at its fraction; a link counted once
  (not repeatable, or held back by the conservative rule) places once, ``j = 0``.
* ENTERS WITH counters (CR 614.1c, its own replacement): ``sum_a A(a) STEP(a; d)``,
  ``A(a)`` the copy's arrival (``arrivals_impact.arrival_rows``); a
  replacement on its own arrival is delivered with it (no chance).

THE BODY IS NEVER COUNTED TWICE (the design's section 5): ``body_presence.presence``
prices the PRINTED body (its size's rents over the copy's own turns out); this number
prices only what the points add to it from the turn a counter lands; their sum is the
grown body. A size's own rate is GROSS: it already holds its self-growers' average
growth (a partial double count, stated, printed beside, netted at the refit).

BOARDS (decisions 14, 18): limited reads the mix run's counts and mix (measured);
Brawl and Commander read their OWN uses, turns out, arrival and creature count
(``Board.spread``: rough), the mix and every stock CARRIED from limited.

UNSIZED (0, each with its word, :data:`WORDS`): an X, counted or doubled amount; a
keyword counter; a counter on an opponent's creature or a -1/-1 counter; a move of
counters; a narrowed pick, or a narrowing the mix has no cell for, or a thin one; a
conditional placement; a link on the creature an Aura or Equipment is attached to, or a
granted ability's; each creature entering with counters (your arrivals); a body the body
family leaves unread (0/0, */*), or no creature; a counter on a card that spends its own
counters (a cost or an effect of its own removes them: Triskelion; G210: kept here all
game, an over-read). Read by nothing. This module holds no number but 0 and 1: every
value comes from ``data/boost_inputs.json``, ``data/body_presence.json``, the shared
machinery's files and the board."""

from __future__ import annotations

import functools
import json
import math
import re
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import (
    energy,
    fed,
    gates,
    having,
    holds,
    how_many,
    how_often,
    own_counts,
    rare_conditions,
    turn_events,
)
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.answers import THEIR_CHOICE
from mtg_utils._analysis.links.arrivals_impact import (
    arrival_rows,
    not_removed,
    stays_a_turn,
)
from mtg_utils._analysis.links.boosts import (
    ATTACHED,
    ATTACKED_YOU,
    BY_A_CARD,
    COUNTER,
    HASTE_WORD,
    KICKED,
    LASTING,
    MULTIPLIED,
    NEXT_TURN,
    NO_ROW,
    ONE_TURN_WORD,
    PARKED_WORD,
    PROTECTION_WORD,
    SHRINK_WORD,
    STATIC,
    TOKEN_WORD,
    TURN,
    UNCOUNTED,
    UNLOCKS,
    UNNAMED,
    UNSOLVED,
    WORN,
    BoostLink,
    card_boost_links,
    folded_keywords,
    link_word,
    solves,
)
from mtg_utils._analysis.links.cast_turn import _cost_value
from mtg_utils._analysis.links.choices import (
    is_casting,
    is_given_up,
    is_whose,
    own_choice,
)
from mtg_utils._analysis.links.creature_body import (
    CreatureBody,
    _front_tree,
    card_body,
)
from mtg_utils._analysis.links.deaths import (
    ALL_BUT_ITS_HOST,
    card_leave_links,
    card_meets_narrowing,
)
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import (
    LIMITED,
    PASSED_STEPS,
    Beside,
    OneTurn,
    _face_colours,
    _figure,
    arrival_profiles,
    at_chapter,
    body_worth,
    evasion_input,
    from_turn,
    outcomes_weighed,
    printed_value,
    refill_of,
    stays_as,
    sum_by_ability,
    turn_weights,
)
from mtg_utils._analysis.links.life_impact import (
    chance,
    held_back,
    input_status,
    reading,
    uses,
)
from mtg_utils._analysis.links.mana_impact import tapped_price_on
from mtg_utils._analysis.links.own_casts import from_the_hand
from mtg_utils._analysis.links.taps import _stolen
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    PROTECTIVE_KEYWORDS,
    chapter_number,
    filter_core_types,
    iter_typed_nodes,
    works_only_from_graveyard,
)
from mtg_utils._card_ir.paid_costs import split_id
from mtg_utils._card_ir.trees import phase_records_for, trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence

    from mtg_utils._analysis.links.choices import Option
    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._analysis.links.own_casts import OwnCasts
    from mtg_utils._analysis.links.token_bodies import TokenBodyLink
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

#: The unit (``families.WIN_POINTS``).
UNIT = "points of win chance"

#: The share of an own turn on which a boost is there (:func:`weighed`).
type When = Callable[[int], float]
#: Some uses of a one-turn boost: (own turn, how many, their worth, the mana they ask).
type Used = tuple[int, float, float, float]

# ── the kinds a counter link is read as ────────────────────────────────────────
ANOTHER = "another"
GROUP = "group"
ITSELF = "itself"
ENTERS = "enters with"
#: A static of the card's own on its own creature body (the quick pass, batch Q3):
#: its P/T and keywords held while the card stays, the anthem's rents on its body.
ON_ITSELF = "a static on itself"
#: A replacement that puts counters on each creature of yours as it enters (Q3).
ARRIVING_KIND = "your arrivals"
#: A static of yours on a group (slice B2: an anthem, a lasting keyword grant, or
#: both on one link), while its source stays (CR 604.2, 611.3a).
ANTHEM = "anthem"
#: An Aura's static on its creature (slice B3): a stock from its cast, gone with its
#: creature (CR 704.5m).
AURA = "aura"
#: The same Aura once more, put back from the graveyard by its own ability.
AURA_BACK = "aura put back"
#: Its row (``data/quick_pass.json``).
BACK_ROW = "BA.back.h5"
#: An Equipment's static on its creature, and its equip (slice B3): rents while it is
#: out, moved on when its creature leaves (CR 301.5c, 704.5n).
EQUIPMENT = "equipment"
#: The ``BoostLink.verb`` of a static and of an attach, and ``moves`` of a card
#: attaching itself (``links.boosts``).
_STATIC_VERB = "Continuous"
_ATTACH_VERB = "Attach"
#: Endure's verb on a boost link (``boosts.SELF_COUNTER_ACTIONS``).
_ENDURE = "Endure"
_ITSELF = "itself"
_AS_IT_COMES = frozenset({"spell", "triggered:enters"})
#: Conditions a static cannot meet on the turn its card comes: its own counters (a
#: Spacecraft's station, growth counters). LOW where the mana pays both.
NOT_AS_IT_COMES = frozenset({"HasCounters"})
#: The steps of your own turn before attackers are declared (CR 503.1a, 505.1, 506.1).
_BEFORE_ATTACKERS = PASSED_STEPS | {"BeginCombat"}
#: A trigger's gate for an attack it names the target of: who attacks is not read.
_NAMED_TARGET = "attack_target_filter"

# ── the statuses ───────────────────────────────────────────────────────────────
MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"

# ── the inputs a sized part names, each with its own status ───────────────────
STEP = "what each point adds to the same creature, for good (body_presence.json)"
STOCKS = "the kinds' stocks"
MIX = "your creatures' P+T mix"
COUNT = "your creature count"
TAIL = "past the last rated turn, that turn's"
INDEPENDENT = "each own turn's uses independent"
TURN_STEP = "what each point adds to the same creature for a turn"
RENTS = "the kinds' rents"
COUNT_LEVELS = (
    "a counted amount at the count the board carries, level by level over the "
    "card's turns out (decision 81), each level read as held the whole stay"
)
COUNT_AT_MEAN = (
    "a count with no spread on the board, read at its mean between the two "
    "levels around it"
)
#: The quick pass's row a counted boost's reading is marked by
#: (``data/quick_pass.json``, batch Q6a).
COUNT_ROW = "Q6.1"
#: The counts the board carries that a counted boost reads (``mana._counts``'
#: keys): your creatures (all, or the others), your lands, your devotion, the
#: colours among your permanents, the greatest power among your creatures; a
#: basic land type by its prefix.
_READ_COUNTS = frozenset(
    {
        "creatures",
        "creatures:others",
        "lands",
        "devotion",
        "colours",
        "power:yours",
        "power:others",
    }
)
_BASIC = "basic:"
_COLOURS = "colours"
_THEIRS_COUNTS = frozenset({"their_hand", "power:all"})
_YOUR_CREATURES = frozenset({"creatures", "creatures:others"})
#: The counts ``having`` answers whatever their kind: a graveyard's, your attackers',
#: the amounts the card itself states.
_ANSWERED = (having.BURIED, having.GRAVEYARD, having.ATTACKING, having.OWN)
#: "The chosen type" (row CN.1), as ``deaths._narrowing`` says it.
_CHOSEN = ("IsChosenCreatureType",)
CHOSEN_ROW = "CN.1"
#: "with a +1/+1 counter on it", on a card that puts none on a creature (row CN.3).
_WITH_COUNTER = ("Counters:GE:1:P1P1",)
WITH_COUNTER_ROW = "CN.3"
#: Slice `boost-narrowings`: a pick "other than" a named creature, the one counted arm
#: of a choice of two kinds, a state a count answers, a Siege's choice, a kind too few
#: decks play on a card that is one itself, a keyword counter from its first turn.
ANOTHER_ROW, ONE_ARM_ROW, STATE_SHARE_ROW = "NB.1", "NB.2", "NB.3"
CHOSEN_MODE_ROW, ITSELF_ALONE_ROW, FIRST_ROW = "NB.4", "NB.5", "NB.6"
#: A base power and toughness set (``ability_boost_impact.BASE_ROW``), here by a static.
BASE_ROW = "B6b.3"
_NOT_THAT_ONE = frozenset({("Not",), (ALL_BUT_ITS_HOST,), ("DistinctFrom",)})
_NEW = ("EnteredThisTurn",)
#: "tapped creatures you control": your attackers of the turn; "of the chosen color":
#: one of the row's two colours of a deck (:data:`COLOUR_ROW`).
_TAPPED_ONES, _OF_THE_COLOUR = ("Tapped",), ("IsChosenColor",)
COLOUR_ROW, UNLOCK_ROW = "R7.2", "R7.1"
#: The rows' own words (no link is left with them).
ONE_COLOUR = "creatures of the chosen colour: one of a deck's two colours"
FULLY_UNLOCKED = "a Room fully unlocked: a turn after it came, at one chance"
_WORN = {
    ("HasAttachment:Aura",): "Subtype:Aura",
    ("HasAttachment:Equipment",): "Subtype:Equipment",
}
_WORN_AURA = _WORN[("HasAttachment:Aura",)]
#: The row's own word (no link is left with it): the plain condition word stays the
#: one row's that lifts it.
MODE_CHOSEN = "a mode chosen as the card enters: read at its full number"
CHOSEN_MODE, _TAPPED, _AT_A_STEP = "ChosenLabelIs", "SourceIsTapped", "triggered:phase"
_EQUIPPED = "SourceIsEquipped"
#: A boost of the card's own that IS its body's size (the counters a printed 0/0
#: enters with, an X paid, "gets +1/+1 for each …" on a printed toughness of 0) or
#: the keywords of the station tier that makes it a creature: the body presence
#: reads them (``creature_body.CreatureBody.read_units``), so they add nothing here.
ITS_BODY = "its own body: the body presence reads it"
#: The row of a Role whose creature grows as it attacks (a Young Hero Role).
GROWN_ROLE_ROW = "R8.3"
GROWN_ROLE = "a Role whose creature grows as it attacks: its first counter"
KEYWORD_READ = "a granted keyword read at the printed keyword's rent (decision 30)"
KEYWORD_RENTS = "the keyword rents"
KEYWORD_SHARE = "your creatures' printed-keyword shares by kind"
NARROWED_KEYWORD_SHARE = (
    "a narrowed group's printed-keyword shares: all your creatures' by kind"
)
NARROWED_SHARE = "your creatures' share of the narrowed kind (the average deck's)"
THIN_READ_ZERO = "a thin early turn of the narrowed kind read 0"
CAUTIOUS = "a keyword rent's turns with no rate offered, read at the cautious end"
KEYWORD_STOCKS = "the keyword stocks"
ON_AVERAGE = "the creature it is attached to read as your average creature (ruling 10)"
EQUIPS = (
    "the equips: the first with a creature there, one more each time its creature"
    " leaves (the board's first-turn creature hazard)"
)
EQUIP_PRICE = "an equip's mana at the seam's forced share (decision 24)"

# ── the words: a link the number leaves unsized (0) ───────────────────────────
NOT_COUNTERS = "not +1/+1 counters: a later boost slice"
X_WORD = "an X amount: X unread"
COUNTED_WORD = "a counted boost: its count unread"
#: A counted boost whose count is an opponent's (their permanents, their hand,
#: the greatest power among all creatures): an opponent's state is never read
#: (G313.2, G315.3).
COUNT_THEIRS = "a counted boost: an opponent's count (an opponent's state: unread)"
#: A counted boost whose count is one creature type of yours: the narrowed
#: share's (decision 77), a later batch.
COUNT_TYPE = "a counted boost: a count of one creature type (a later batch)"
#: A kind of permanent no file counts (a Gate, a Food, a Shrine).
COUNT_KIND = "a counted boost: how many of the kind you have is read from no file yet"
#: "The chosen type" off limited: nobody counted a deck's commonest creature type on
#: Brawl or Commander, and those boards read their own cards (G471 (2), G549).
CHOSEN_UNCOUNTED = (
    "the chosen type: its share of your creatures is counted on limited's sets alone"
)
#: A counted boost under a condition ("as long as you control four or more
#: Mountains, ... +X/+0, where X is the number of Mountains"): the condition may
#: read the count itself, which the levels do not (fail-closed, decision 13).
COUNT_CONDITION = "a counted boost under a condition: unread"
DOUBLING = "a doubling: the counters already there unread"
#: The rows of slice road-boost-conditions: a doubling at one counter a use, counters on
#: its own body at an event no file counts, a boost its own granted ability ends.
DOUBLED_ROW = "R1.2"
UNCOUNTED_GROWTH = (
    "a repeating trigger's counters on its own body, its event in no file"
)
GRANTER_SPENT = (
    "an attachment its own granted ability sacrifices: its boost ends with the use"
)
KEYWORD_COUNTER = "a keyword counter: the keyword grants' slice"
SHRINK = "a counter on an opponent's creature or a -1/-1 counter: the shrinks' slice"
MOVE = "a move of counters: what it takes from unread"
WHOM_UNREAD = "whom unread: the tree names no creature"
BEARER = "on the creature an Aura or Equipment is attached to: the attached slice"
GRANTED = "a granted ability's: its holder unread"
#: The input of a trigger handed to the creature the card is on.
BEARERS_EVENT = "how often its bearer's event comes while it is on one"
ARRIVING = "each creature of yours entering with counters: your arrivals unread"
NARROWED_PICK = "a narrowed pick: the mix has no board-weighted cell for it"
#: What a boost asks that no file counts (G498, G502): energy paid for each use
#: (Guide of Souls), a suspected creature, a solved Case.
ENERGY_ASKED = "energy asked for each use: how often you have it unread"
SUSPECTED_WORD = "a suspected creature: an average deck has none"
SOLVED_WORD = "a solved Case's ability: the tree does not carry that it must be solved"
#: The word of :func:`case_solved` where nobody counted what solves the Case.
SOLVED_STATED = (
    "stated: how often its Case is solved nobody counted: a step of the ladder on each"
    " turn after the one it came on (HIGH for the first of them)"
)
NO_CELL = "a narrowing the mix has no cell for"
THIN = "a narrowed group: thin"
UNREAD_GROUP = (
    "a narrowed group whose size is unread (its creatures' printed bodies are not read)"
)
CONDITIONAL = "a conditional placement: its condition unread"
SOURCE_KIND = "damage by a creature of a kind: how often one deals it is uncounted"
#: "You may pay {2}. If you do, create a Sorcerer Role token attached to it."
PRICE_WORD = "a price on its trigger: how often it is paid is not counted"
UNREAD_BODY = "an unread body (0/0, */* or none): the body family's unread kind"
NO_CREATURE = "no creature body of its own (a counter on a noncreature)"
#: G12: counters a card holds and is no creature with, where another of its lines puts
#: them on a creature (modular's, a card that moves them): that line reads their worth.
HANDED_ON = (
    "a noncreature holds them: the line that hands them on is what they are worth"
)
#: A Vehicle's own haste: its arrival turn's attack, where a crew is there for it.
CREWED_HASTE = "a Vehicle's haste: crewed the turn it comes"
CREWED_HASTE_ROW = "R2B.crew.o3"
#: phase's duration of a grant with no end but the permanent's own.
_FOR_GOOD = "Permanent"
NO_USE = "no use over a game"
#: The number's own 0: what little a change does may be worth nothing to a creature (a
#: toughness more on one of no power, CR 510.1a).
NO_GAIN = "0: what it changes adds nothing to that creature"
#: a repeating trigger with no rate of its own, read as ONE use (``impact.held_back``):
#: the one use gains nothing, and the repeats are unread. Not a zero answer.
REPEATS_UNREAD = (
    "a repeating trigger with no rate: one use gains nothing, the repeats unread"
)
SPENT = (
    "spends the counters it puts on itself (a cost or effect of its own removes"
    " them): their stay unread"
)
#: Evolve (CR 702.100a) and increment (CR 702.191a): a counter each time something
#: bigger than the body as it stands comes along.
OUTGROWN = "a counter while it is outgrown (evolve, increment): how often unread"
KICKED_CAST = (
    "a kicked spell: no file counts it and the average deck casts almost none"
    " (a payoff's fit)"
)
UNCOUNTED_CAST = (
    "a cast no file counts and this card does not give (from another zone, a spell"
    " you do not own, a spell with {X}): a payoff's fit"
)
UNNAMED_CAST = (
    "a base set on a cast whose spells the tree does not name: which casts fire it"
    " is unread"
)
UNCOUNTED_ROWS = {
    KICKED: KICKED_CAST,
    UNCOUNTED: UNCOUNTED_CAST,
    UNNAMED: UNNAMED_CAST,
}
CONDITIONAL_STATIC = "a conditional static: its condition unread"
#: The mark of an attached line that asks what its creature is.
_COLOUR = "HasColor"
BEARER_KIND = "read on the share of your creatures that are what the line asks"
LOWERS = "lowers creatures yours among them: read by nothing yet"
#: The quick pass's batch Q3 (``data/quick_pass.json`` row Q3.1 reads it): a static
#: of the card's own on its own body as long as a typed condition holds.
CONDITIONAL_SELF = "a conditional static on itself: its condition unread"
#: The counter an explore, a connive or a Map puts where a card is no land
#: (``boosts.BY_A_CARD``), read at the share of such cards (``data/quick_pass.json`` row
#: KC.1).
BY_A_CARD_ROW = "KC.1"
NONLAND = "a counter where the card shown or discarded is no land: the share unread"
NONLAND_SHARE = "the share of nonland cards"
#: A Map's token name (CR 111.10s: its target creature explores).
_MAP = "Map"
#: The verb a counter placed outright has (``boosts._PLACEMENTS``).
_PLACED = "PutCounter"
_PLACED_ON_ALL = "PutCounterAll"
#: The quick pass's batch A1 (``data/quick_pass.json`` row A1.2 reads it): endure
#: on itself (``boosts.SELF_COUNTER_ACTIONS``, CR 701.63a), its counter arm; its Spirit
#: token is its other option (``bodies.ENDURE``).
ENDURE_ARM = "endure: its counter arm, the token its other option"
#: A keyword counter put on the card's own body again and again: a second
#: instance of a keyword adds nothing (CR 702.9c for flying), the first's turn
#: is unread.
REPEATED_KEYWORD = (
    "a keyword counter put on itself again and again: the first one's turn unread"
)
#: A haste a static gives the card itself under a condition (the quick pass, batch
#: Q3, G313.4): haste is worth something only on the arrival turn, and the one
#: condition value is not the chance the condition holds on that one turn.
CONDITIONAL_HASTE = "the condition must hold on the turn it arrives: unread"
#: A keyword counter in an ability that also makes the creature lose all abilities:
#: what it takes away is unread, and its target is often an opponent's creature.
LOSES_ABILITIES = "a counter beside a loss of all abilities: what it takes away unread"
#: An optional counter a creature may enter with (riot: CR 702.136a, the counter
#: or haste): the arm taken is unread.
CHOSEN_ARM = "a counter or haste as it enters (riot): the arm taken unread"
HASTE_GRANT = (
    "a haste grant: the arrival attack of your arriving creatures, their power and"
    " kind unmeasured"
)
NO_COLUMN = "a keyword with no measured column"
#: An Aura's boost of yours where its other arm, a lock on an opponent's creature,
#: takes more: one cast is one of the two.
OTHER_ARM_LOCKS = "not counted: its Aura's other arm, a lock, takes more (one cast)"
#: An Equipment that is a Vehicle too (:func:`_worn_beside_its_crew`).
CREWED_INSTEAD = "not counted: crewed it comes off its creature, and is worth more so"
#: and its two kinds the refit learns: reach alone handed out for a turn (it stops one
#: flier's attack: G482 (3)), and keywords that ARE triggered abilities (CR 702.83a
#: exalted, 702.91a battle cry, 702.100a evolve, 702.108a prowess, 702.123a fabricate).
TURN_REACH = "a turn's reach: learned"
TRIGGER_KEYWORD = "a keyword that is a triggered ability, handed out: learned"
TRIGGER_KEYWORD_HELD = (
    "a keyword that is a triggered ability, held by a static: learned"
)
#: "permanents you control have 'whenever one or more +1/+1 counters are put on this,
#: put an additional one on it'": what a replacement of the kind says, as a trigger
ONE_MORE = "one more counter each time one is put on a creature of yours: learned"
#: an Aura that moves itself to another creature by its own ability and gives it no
#: boost (the lock it carries is counted once a cast): learned
MOVES_ITSELF = "an Aura moved to another creature by its own ability: learned"
#: an attach of the card onto a player (an Aura that enchants one): no creature's boost
PLAYER_BEARER = "attaches to a player: no creature's boost"
#: A token that lives one turn is read by its body as its one attack and no block
#: (:func:`token_stay`): haste given it is that attack, not a second one.
HASTE_BY_ITS_BODY = "haste on a token of one turn: its body reads the one attack"
#: "Land creatures you control have flying" beside the card's own animation.
FLIES_AS_A_LAND = "flying on land creatures: the body of the land it makes one holds it"
#: "When <this> dies, return her ... She gains haste" (CR 302.6, 508.1a).
HASTE_AS_IT_DIED = (
    "haste on a creature back as it dies: dead in combat or on their turn, it attacks"
    " on your next turn without it"
)
#: "At the beginning of your second main phase, ... It gains haste until your next turn"
#: (CR 505.1, 508.1): what a land with it may do that same turn is tap for mana.
HASTE_AFTER_COMBAT = "haste after your combat: it ends before you attack again"
TRIGGER_KEYWORDS = frozenset(
    {"exalted", "battle cry", "battlecry", "evolve", "prowess", "fabricate"}
)
MOVES_ANOTHER = "moves another Aura or Equipment: its boost is that card's"
#: The log does not say what an Equipment is on. At Zack Fair's 15,405 logged uses one
#: was in play on .62, and was put on some creature while he was out on .25 at most.
MOVES_WORN = (
    "moves an Equipment the card itself wears, seldom there (a stated tenth): its boost"
    " is that card's"
)
#: An Equipment token its own ability makes and puts on: the token's link reads it worn.
ITS_TOKENS_ATTACH = "puts on the token it makes: read with the token, worn as it comes"
OWN_BEARER = (
    "brings its own first creature (living weapon, For Mirrodin!, a token it makes):"
    " that creature unread"
)
#: The words of a token's own text read by batch B4's rows (its word without them).
TOKEN_EQUIPMENT = "an Equipment token's statics: a token's own text, unread"
TOKEN_ROLE = "a Role token's statics: a token's own text, unread"
TOKEN_COUNTER = "a Mutagen token's counter: a token's own text, unread"
_TOKEN_WORDS = {ATTACHED: TOKEN_ROLE, COUNTER: TOKEN_COUNTER}
_EQUIPMENT_TOKEN = "Equipment"
OPPONENTS_BEARER = (
    "attached to an opponent's creature: opposing bodies are read by nothing yet"
)
#: "You control enchanted creature. Enchanted creature gets -3/-0": the body gained is
#: that much smaller (``takes_impact``).
ON_THE_TAKEN = "not counted here: on the creature the card takes, in its worth as yours"
NOTHING_HELD = "attaches a card whose statics change no power, toughness or keyword"
#: "transform this enchantment, then attach it to a creature you control": the statics
#: are the other side's, and so is their number
TURNED_OVER = "attached as it turns over: the boost is read on its other side"
CREATURE_OR_ATTACHED = (
    "a creature or attached (bestow, reconfigure): which it is, turn by turn, unread"
)
WORDS: tuple[str, ...] = (
    OTHER_ARM_LOCKS,
    CREWED_INSTEAD,
    NOT_COUNTERS,
    X_WORD,
    COUNTED_WORD,
    COUNT_THEIRS,
    COUNT_TYPE,
    COUNT_KIND,
    CHOSEN_UNCOUNTED,
    COUNT_CONDITION,
    DOUBLING,
    UNCOUNTED_GROWTH,
    GRANTER_SPENT,
    KEYWORD_COUNTER,
    SHRINK,
    MOVE,
    WHOM_UNREAD,
    BEARER,
    GRANTED,
    ARRIVING,
    NARROWED_PICK,
    ENERGY_ASKED,
    energy.NOT_GIVEN,
    SUSPECTED_WORD,
    SOLVED_WORD,
    NO_CELL,
    THIN,
    UNREAD_GROUP,
    CONDITIONAL,
    THEIR_CHOICE,
    UNREAD_BODY,
    NO_CREATURE,
    NO_USE,
    NO_GAIN,
    REPEATS_UNREAD,
    OUTGROWN,
    KICKED_CAST,
    UNCOUNTED_CAST,
    UNNAMED_CAST,
    SPENT,
    CONDITIONAL_STATIC,
    LOWERS,
    CONDITIONAL_SELF,
    REPEATED_KEYWORD,
    CHOSEN_ARM,
    CONDITIONAL_HASTE,
    LOSES_ABILITIES,
    HASTE_GRANT,
    NO_COLUMN,
    TURN_REACH,
    TRIGGER_KEYWORD,
    TRIGGER_KEYWORD_HELD,
    ONE_MORE,
    MOVES_ITSELF,
    PLAYER_BEARER,
    HASTE_BY_ITS_BODY,
    HASTE_AS_IT_DIED,
    HASTE_AFTER_COMBAT,
    FLIES_AS_A_LAND,
    MOVES_ANOTHER,
    MOVES_WORN,
    ITS_TOKENS_ATTACH,
    OWN_BEARER,
    TOKEN_EQUIPMENT,
    TOKEN_ROLE,
    TOKEN_COUNTER,
    OPPONENTS_BEARER,
    NOTHING_HELD,
    TURNED_OVER,
    CREATURE_OR_ATTACHED,
)

# ── the marks: what a sized part states or leaves out ─────────────────────────
GROSS = (
    "a self-grower's printed size's rate already holds some of its growth (gross,"
    " stated)"
)
THEIRS = "theirs: a counter on an opponent's creature read by nothing yet"
EITHER = "either side's: read as aimed at your own"
#: A boost under a condition met late can read above the same boost always held (the
#: measured rents fall with size on turns 2 and 3): it is read at the always-held one.
UNREAD_SHARE = "a creature of no printed size in the mix gains nothing"
ANTHEM_THEIRS = "theirs: the same static on an opponent's creatures read by nothing yet"
UNREAD_PROTECTION = "a protection keyword it grants: the protection slice's (unread)"
UNREAD_HASTE = "haste beside a raise: the arrival attack (unread: LOW)"
OWN_HASTE = "haste on its own body: the arrival attack, in an opponent's life points"
#: Haste given to another creature (batch B6b, row B6b.2).
HASTE_ROW = "B6b.2"
#: A link's word for an ability used once a game (``deaths.ability_blockers``).
_ONLY_ONCE = "the restriction OnlyOnce"
GIVEN_HASTE = (
    "haste given: your creatures entering on a turn it is out (event_rates.json) x the"
    " average one's attack (haste_arrival.json, every creature's first able turn)"
)
HALF_POWER = "an arriving creature's power: half its P+T"
#: The two counts of ``data/haste_given.json``.
LAND_LEFT = "the lands a turn with a creature cast leaves unspent (haste_given.json)"
HASTE_BOUGHT = "how often a creature is given up for its attack (haste_given.json)"
ARRIVALS_READ = "your creature arrivals a turn (Board.arrivals)"
UNREAD_NO_COLUMN = "a keyword it grants with no measured column (unread)"
FIRST_COUNT = (
    "LOW: the first of the counts it adds up, what it counts in play (no file holds"
    " the cards of the kind in your graveyard)"
)
CAME_TURN = (
    "the attack of the turn it is placed on: half a round, on a creature that was"
    " there before it"
)
SAVES_TURN = (
    "the turn it is cast is in the save's figure beside it, counted on whole cards:"
    " its own begins the turn after (G796)"
)
EQUIP_MIRROR = "the equip's: its statics' worth, counted once on them"
EQUIP_ASKED = "its equips' mana that had a use beside, never added"
FIRST_BEARER = (
    "the creature it brings or is put on, while it stays: the better of its own step"
    " and your average creature's"
)
EVENT_COUNT = "how often a turn the event happens (event_rates.json)"
#: An input of the attackers a shrink reaches (:func:`_attackers_shrunk`).
ATTACKERS_COUNT = "how many opposing creatures attack you a turn (turn_events.json)"
#: The row of an Aura's two "otherwise" arms, one on your creature, one on theirs.
TWO_ARMS = "an Aura's other arm: a base size set on a creature of theirs"
TWO_ARMS_ROW = "R2B.G8.o5"
EVENT_CASTS = (
    "casts a turn of its kind, by whose the trigger names (own_cast_rates.json)"
)
#: A row read for a narrower event than it counts.
NARROWED_HIGH = (
    "a narrowing no row counts: its kind's whole count at the one condition value"
    " (reads high)"
)
EVENT_STATED = "an event no table holds, at Board.event_rate"
EVENT_CONDITION = "the event's own condition at the one condition value"
GROWTH_ROW = "B4.5"
OUTGROWN_ROW = "B4.6"
#: Batch B8: a condition that asks you to have a kind, and one creature of a kind.
HAVING_ROW = "B8.1"
#: A bestow card's better casting, and a loss of power on a creature of theirs (batch
#: B4c): their rows in ``data/quick_pass.json``, and the two zero answers beside them.
BESTOW_ROW, SHRINK_ROW = "B4.7", "B4.8"
BESTOWED_NO_MORE = "bestowed it is worth no more than cast as a creature: 0 beside it"
ON_ITS_RETURN = (
    "counters on a creature of your own its exile takes: it is aimed at an "
    "opponent's (0; its best option alone)"
)
HOST_REMOVED = "a shrink on the creature the removal number counts: counted there"
_BESTOW, _SPELL = "bestow", "spell"
_BESTOW_PAID = r"(?P<mana>(?:\{[^}]*\})+)(?:, Collect evidence (?P<evidence>\d+))?"
#: A bestow cost that asks evidence (CR 701.59a) beside its mana.
BESTOW_EVIDENCE_ROW = "R2B.G9.o4"
PICK_ROW = "B8.2"
#: The row of a bearer's kind (``data/quick_pass.json``, G614 (B)).
BEARER_ROW = "FM.2"
#: A Mount's attack trigger "while saddled", on the share of its attacks that are.
SADDLED_ROW = "B8.3"
#: A keyword your creatures with a counter have, on the ones the card counters.
COUNTERED_ROW = "B8.4"
#: Batch B8d: a static on ATTACKING creatures, on the share of turns an able creature
#: attacks (G256); each attacking creature once, by the counted attackers; one pick
#: among the attackers; one pick in a state no file counts; "as long as this entered
#: this turn, creatures you control have haste" on its own body.
ATTACK_STATIC_ROW = "B8.5"
ATTACKERS_ROW = "B8.6"
#: The row of a use that asks energy, on a card nobody counted.
ENERGY_ROW = "EN1.1"
ATTACK_PICK_ROW = "B8.7"
STATE_ROW = "B8.8"
#: The same of a creature "with a +1/+1 counter on it", at the board's stated share.
HAS_COUNTER_ROW = "OK.1"
ENTERED_ROW = "B8.9"
_ATTACKING = "Attacking"
_ON_ATTACK = "triggered:attacks"
_ENTERS_OR_ATTACKS = "triggered:entersorattacks"
#: "Attacking creature without flying": a flier gains nothing by the grant anyway.
_GROUNDED = "WithoutKeyword:Flying"
#: Mentor's "with lesser power" (CR 702.134a): than its own.
_LESSER = "Power:LT:counted"
_AT_MOST = "Power:LE:"
_HAS_COUNTER = ("Counters:GE:1:P1P1",)
_STATES = frozenset({("Modified",), _HAS_COUNTER})
_SUSPECTED = ("Suspected",)
_TRIGGERED = "triggered:"
#: A Case's abilities that work unsolved: its enters one, and what turns face up.
_ENTERING = "triggered:enters"
_ENTERED = "SourceEnteredThisTurn"
#: A trigger's "while saddled", its "creature that saddled it".
SADDLED, _SADDLER = ("IsSaddled",), ("SaddledSource",)
#: The narrowings a creature the card's own counter lands on meets (CR 700.9).
_COUNTERED = (("Counters:GE:1:P1P1",), ("Modified",))
#: The words of a link held back by its condition alone.
_CONDITIONS = frozenset({CONDITIONAL, CONDITIONAL_STATIC, CONDITIONAL_SELF})
_EVOLVES = "triggered:evolve"
#: Increment's comparison, as ``terms.condition_leaf`` signs it (CR 702.191a).
_INCREMENTS = (
    "Or(QuantityComparison[ManaSpentToCast],QuantityComparison[ManaSpentToCast])"
)
#: The conservative rule's words a rate for the event answers.
_EVENT_WORDS = frozenset({"a condition", "a watched object the rate does not read"})
CRACKED = "the measured share of tokens cracked, a turn after they are made"
TOKEN_REST = "the token's other text (a ward, a scry, a life lost) read by nothing here"

#: The side a boost of yours reads (the body file's ``yours``).
SIDE = bp.SIDES[0]
#: The two parts of a round in ``data/event_rates.json``.
_OWN_TURN, _AFTER = "own", "after"
#: A cast row's prefix -> the cast file's (side, part) that counts it in your own
#: turn and in the opponent's turn after it (their own turn is their "own").
_CASTERS = {
    "cast": ((("yours", "own"),), (("yours", "other"),)),
    "theirs": ((("theirs", "other"),), (("theirs", "own"),)),
    "any": (
        (("yours", "own"), ("theirs", "other")),
        (("yours", "other"), ("theirs", "own")),
    ),
}
#: The mix's reach key and the body file's one reach kind (one kind across sizes).
_REACH = "reach"
_FLYING = "flying"
_NEITHER = "neither"
#: A link's narrowing tokens joined into its cell's name (``boost_inputs.json``
#: ``names``; one token is the token itself): every token holds (an ``And``).
_AND = " & "
#: The moments of a card's own at which it is on no battlefield ("when you cast this
#: spell", "when you cycle this card").
_OFF_THE_BATTLEFIELD = frozenset({"triggered:cast_spell", "triggered:cycled"})
#: A narrowing token that requires a printed keyword.
_WITH_KEYWORD = "WithKeyword:"
#: A defender grant on an Aura's creature is a drawback (CR 702.3b: it can't
#: attack), as a lowering is.
_DEFENDER = "defender"


@functools.cache
def boost_inputs() -> Mapping[str, Any]:
    """The counter formulas' inputs (``data/boost_inputs.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/boost-number-b1/boost_inputs.py`` from
    the creature-mix run M-B0, each source named with its sha256): your creatures'
    P+T x fly mix by own turn, entry- and board-weighted, the creature count's
    figures, the narrowed cells the played counter links name; measured on
    limited, carried to Brawl and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/boost_inputs.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def ability_boost_rates() -> Mapping[str, Any]:
    """The use rates (``data/ability_boost_rates.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/boost-number-b5/plan/make_inputs.py`` from
    the M-T2 rates run, each source named with its sha256): per cell the use-turns per
    round out on each side and their ``k`` shares, the arrival-turn uses per row, the
    half round; measured on limited, carried to Brawl and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/ability_boost_rates.json")
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Part:
    """One counter link's reading: its kind, its unit key, its worth (points,
    :data:`UNIT`; 0 where unsized), the counters it places (INFO, never added),
    its status (stated, decision 29; ``""`` where unsized), its inputs each with
    its own status, its marks, its word where unsized, and an equip's asked mana
    that had a use (the mana family's unit, never added to the points)."""

    kind: str
    unit: str
    ability: str
    value: float = 0.0
    events: float = 0.0
    status: str = ""
    inputs: tuple[tuple[str, str], ...] = ()
    marks: tuple[str, ...] = ()
    word: str = ""
    asked: float = 0.0
    #: How many times an ability's boost is used over the game, where its number counts
    #: them (``ability_boost_impact``); 0: it hands over none (``paid.bought``).
    uses: float = 0.0
    #: Of a one-turn boost by an ability: (own turn, uses, their worth, the mana they
    #: ask) as its number read them before any share was taken off the whole, by which
    #: its line's own count is laid in their place (``ability_boost_impact``).
    turns: tuple[Used, ...] = field(default=(), compare=False, repr=False)
    #: The arrival-turn attack a haste on its own body adds (Q3), in ONE
    #: opponent's life points (``body_presence.ArrivalAttack``), never added.
    life: float = 0.0
    #: The life a lifelink an ability gives for the turn gains you, never added.
    drained: float = 0.0
    #: The damage an opponent takes more from a power nobody can block, in life points,
    #: beside a size that stays as it was; never added.
    damage: float = 0.0


@dataclass(frozen=True)
class Boosted:
    """A card's boost number for +1/+1 counters: ``yours`` (points of win chance,
    the sized parts over its abilities: added over separate abilities, the best
    within one, ``impact.sum_by_ability``), every counter link's :class:`Part`,
    ``events`` (counters placed over a game, INFO, never added to the points),
    the unsized parts' words, the status (stated where anything is sized) and
    ``asked``, the mana its equips ask that had a use (the cheapest equip's,
    stated; INFO in the mana family's unit, never added to the points)."""

    yours: float
    parts: tuple[Part, ...]
    events: float
    words: tuple[str, ...]
    status: str
    unit: str = UNIT
    asked: float = 0.0
    #: The arrival-turn attack of a haste on its own body (Q3), in one opponent's
    #: life points, beside the points and never added to them.
    life: float = 0.0


# ── the reads of the inputs ─────────────────────────────────────────────────────


def _turn_key(turn: int) -> str:
    """The inputs' own turn for ``turn``: past the last, the last (stated)."""
    turns = boost_inputs()["count"]
    return str(min(turn, max(int(t) for t in turns)))


def _measured(board: Board) -> bool:
    return boost_inputs()["meta"]["boards"].get(board.name) == MEASURED


def _kind(size: int, fly: str) -> str:
    """The body file's kind of a printed P+T ``size`` of fly class ``fly`` (reach:
    one kind across sizes)."""
    return _REACH if fly == _REACH else f"{fly} {bp.band(size)}"


def _size_of(key: str) -> int:
    """A mix cell's P+T (its pooled top key ``"<lo>+"`` reads its edge)."""
    return int(key.rstrip("+"))


size_in = _size_of


def sizes_in(cell: Mapping[str, Any], turn: int) -> Iterator[tuple[str, int, float]]:
    """(class, power and toughness together, share) of the creatures a mix cell holds:
    fliers and neither by size, those with reach by the sizes they have on that own turn
    (the inputs' ``reach_sizes``, a narrowed group's too, stated). The unread share, a
    body of no printed size, is none."""
    reach = boost_inputs()["reach_sizes"][_turn_key(turn)]
    for fly, sized, of in (
        (_FLYING, cell[_FLYING], 1),
        (_NEITHER, cell[_NEITHER], 1),
        (_REACH, reach, cell[_REACH]),
    ):
        for key, share in sized.items():
            if share and of:
                yield fly, _size_of(key), float(share * of)


#: The power and toughness a boost gives.
type Gain = tuple[int, int]


def average_gain(cell: Mapping[str, Any], turn: int, gain: Gain) -> float:
    """What one use's counters add to the average creature a mix cell holds, from own
    turn ``turn`` on (:func:`cell_gain`; a loss, what as many -1/-1 ones take)."""
    return cell_gain(cell, turn, gain, stock=True)


@functools.cache
def _on_the_way(power: int, toughness: int) -> tuple[Gain, ...]:
    """The raises a creature passes on its way to ``power`` and ``toughness`` more, none
    of them first and the whole last; a loss among them, or a net loss, is taken
    whole."""
    whole = (power, toughness)
    if min(whole) < 0:
        return (whole,) if sum(whole) < 0 else ((0, 0), whole)
    return tuple(
        dict.fromkeys(
            some
            for n in range(sum(whole) + 1)
            for some in (
                (n - min(toughness, n), min(toughness, n)),
                (min(power, n), n - min(power, n)),
            )
        )
    )


#: What a boost's points add, by where they leave a creature: ((its power and toughness
#: together, its class, points), ...).
type Ways = tuple[tuple[int, str, float], ...]


def _ways(
    size: int,
    fly: str,
    gain: Gain,
    to_kind: str,
    adds: Callable[[str, int, int], float],
) -> Ways:
    """THE STEP of a creature of class ``fly`` and P+T ``size`` made ``gain`` larger,
    and a flier where ``to_kind`` grants it, at each size on its way there
    (:func:`_on_the_way`): ``adds(class now, power, toughness)``, the most of the ways
    that end at one size. :func:`_most` takes the best."""
    flies = _FLYING if to_kind == _FLYING else fly
    most: dict[tuple[int, str], float] = {}
    for power, toughness in _on_the_way(*gain):
        for now in (flies,) if sum(gain) < 0 else dict.fromkeys((fly, flies)):
            at, points = (size + power + toughness, now), adds(now, power, toughness)
            most[at] = max(points, most.get(at, points))
    return tuple((*at, points) for at, points in most.items())


def _most(ways: Ways, keywords: Callable[[int, str], float] | None) -> float:
    """The best of a boost's ``ways``, each with ``keywords(size now, class now)``, what
    the granted keywords add to the creature there. NEVER BELOW 0 (G487 (2)): a grown
    creature can do all it could before, so it is worth the most any creature on its way
    is, and no boost is worth less than none, nor than a smaller one, nor a size that
    comes with a keyword less than either alone (a turn's rents may fall with a point
    early on). A net loss of size keeps its own step."""
    if keywords is None:
        return max(points for _size, _fly, points in ways)
    return max(points + keywords(size, fly) for size, fly, points in ways)


@functools.cache
def _ways_of_a_size(
    size: int, fly: str, gain: Gain, to_kind: str, turn: int, *, stock: bool
) -> Ways:
    """The points of :func:`risen`, kept: the same for every card that asks."""
    # of a boost of toughness alone, on a creature of as much toughness as power
    held = None if gain[0] else size / len((bp.POWER, bp.TOUGHNESS))

    def adds(now: str, power: int, toughness: int) -> float:
        up = (
            bp.size_worth(SIDE, now, size, turn, stock=stock)
            - bp.size_worth(SIDE, fly, size, turn, stock=stock)
            if now != fly
            else 0
        )
        return up + bp.step_at(
            SIDE, now, size, power, toughness, turn, stock=stock, held=held
        )

    return _ways(size, fly, gain, to_kind, adds)


@functools.cache
def _plainly_risen(
    size: int, fly: str, gain: Gain, to_kind: str, turn: int, *, stock: bool
) -> float:
    """:func:`risen` with no keyword beside it, kept."""
    return _most(_ways_of_a_size(size, fly, gain, to_kind, turn, stock=stock), None)


def risen(
    size: int,
    fly: str,
    gain: Gain,
    to_kind: str,
    turn: int,
    *,
    stock: bool = False,
    keywords: Callable[[int, str], float] | None = None,
) -> float:
    """What a boost adds to a creature of which a mix holds the class and the size
    alone (:func:`_most`): its points of power and toughness measured on the
    same creature (``body_presence.step_at``), one turn's or for good (``stock``); a
    grant of flying what flying adds at the size it has (the curve's two lines), and
    then the points as a flier's."""
    if keywords is None:
        return _plainly_risen(size, fly, gain, to_kind, turn, stock=stock)
    ways = _ways_of_a_size(size, fly, gain, to_kind, turn, stock=stock)
    return _most(ways, keywords)


@functools.cache
def _ways_of_a_body(
    size: tuple[int, int, int],
    fly: str,
    gain: Gain,
    to_kind: str,
    turn: int,
    *,
    stock: bool,
    token: bool,
) -> Ways:
    """The points of :func:`body_risen`, kept by its numbers alone: ``size`` = (power,
    toughness, the -1/-1 counters it enters with) and its class ``fly``."""
    power, toughness, counters = size
    body = CreatureBody(
        creature=True,
        power=power,
        toughness=toughness,
        counters=counters,
        flying=fly == _FLYING,
        reach=fly == _REACH,
    )
    flier = replace(body, flying=True)

    def adds(now: str, power: int, toughness: int) -> float:
        up = (
            0.0
            if now == fly
            else bp.flying_adds(SIDE, body, turn, stock=stock, token=token)
        )
        of, only = body if now == fly else flier, not gain[0]
        return up + bp.step_of(
            SIDE, of, power, toughness, turn, stock=stock, alone=only
        )

    return _ways(cast("int", body.size), fly, gain, to_kind, adds)


@functools.cache
def _plainly_grown(
    size: tuple[int, int, int],
    fly: str,
    gain: Gain,
    to_kind: str,
    turn: int,
    *,
    stock: bool,
    token: bool,
) -> float:
    """:func:`body_risen` with no keyword beside it, kept by the same numbers."""
    ways = _ways_of_a_body(size, fly, gain, to_kind, turn, stock=stock, token=token)
    return _most(ways, None)


def body_risen(
    body: CreatureBody,
    gain: Gain,
    to_kind: str,
    turn: int,
    *,
    stock: bool = False,
    token: bool = False,
    keywords: Callable[[int, str], float] | None = None,
) -> float:
    """:func:`risen` for a body of known power and toughness, a card's or ``token``'s
    (``body_presence.step_of``; a counted size at its usual one)."""
    body = bp.usual(body)
    size = (cast("int", body.power), cast("int", body.toughness), body.counters)
    fly = bp.class_of(body)
    of = (size, fly, gain, to_kind, turn)
    if keywords is None:
        return _plainly_grown(*of, stock=stock, token=token)
    return _most(_ways_of_a_body(*of, stock=stock, token=token), keywords)


def keyword_worth(
    column: str, size: int, fly: str, turn: int, *, stock: bool = False
) -> float:
    """A granted keyword's worth on a creature of that size and class: its rent beside
    the curve, which holds none of the size, or its ``stock``."""
    if column == _REACH:
        return _reach_worth(size, fly, turn, stock=stock)
    if stock:
        return bp.keyword_stock_of(SIDE, column, turn)
    return bp.keyword_rent_of(SIDE, column, _kind(size, fly), turn)


def _reach_worth(size: int, fly: str, turn: int, *, stock: bool) -> float:
    """What reach adds to a body (row :data:`REACH_ROW`): it blocks fliers too (CR
    702.17b), so the blocking half of its own worth at the counted share of blocks
    that are blocks of fliers. A flier and a creature with reach block them already."""
    if fly != _NEITHER:
        return 0.0
    half = ability_boost_rates()["read"]["half_round"][TURN]["own"]
    fliers = evasion_input()["blocks_only_fliers"]["blocks"]
    return bp.size_worth(SIDE, fly, size, turn, stock=stock) * half * fliers


def _columns(link: BoostLink) -> tuple[str, ...]:
    """The keywords a grant's reading sizes: the measured columns, and reach where it
    lasts and the grant is not flying too."""
    kws = folded_keywords(link)
    lasts = link.held not in (TURN, NEXT_TURN) and _FLYING not in kws
    reach = (_REACH,) if _REACH in kws and lasts else ()
    return (*bp.columns_of(kws), *reach)


def keyword_step(
    held: Mapping[str, str],
    column: str,
    size: int,
    fly: str,
    turn: int,
    *,
    stock: bool = False,
) -> float:
    """A granted keyword's worth (:func:`keyword_worth`) less that of the one the group
    holds, never below 0 (a keyword takes nothing from the creature given it), but for
    defender, which does (CR 702.3b)."""
    step = keyword_worth(column, size, fly, turn, stock=stock) - (
        keyword_worth(held[column], size, fly, turn, stock=stock)
        if column in held
        else 0
    )
    return step if column == _DEFENDER else max(step, 0.0)


def _held_columns(link: BoostLink) -> dict[str, str]:
    """The granted columns whose lesser keyword the narrowing requires (double
    strike to creatures with first strike, CR 702.4b)."""
    required = {
        token.removeprefix(_WITH_KEYWORD).lower()
        for token in link.narrowed
        if token.startswith(_WITH_KEYWORD)
    }
    return {
        bp.KEYWORD_COLUMNS[k]: bp.KEYWORD_COLUMNS[bp.INCLUDES[k]]
        for k in folded_keywords(link)
        if bp.INCLUDES.get(k) in required
    }


def cell_gain(
    cell: Mapping[str, Any],
    turn: int,
    gain: Gain,
    *,
    stock: bool = False,
    to_kind: str = "",
    columns: tuple[str, ...] = (),
    without: Mapping[str, Mapping[str, float | None]] | None = None,
    held: Mapping[str, str] | None = None,
    base: Gain | None = None,
) -> float:
    """The average creature of a mix cell, boosted: over its sizes (:func:`sizes_in`)
    each one's own step (:func:`risen`: one turn's, an anthem's; ``stock``, a
    counter's) with, for each measured keyword column granted, the share of that
    printed kind without it times the keyword's worth on it (the design's 2.4; CR
    702.19g and kin: a creature that prints it gains nothing); a flying grant gives a
    flier nothing. ``held``: a granted column the group's creatures already hold the
    lesser keyword of (:data:`body_presence.INCLUDES`) gains the difference. ``base``:
    the base power and toughness each is given first (:func:`_up_to`)."""
    holds = held or {}

    def granted(printed: str) -> Callable[[int, str], float]:
        def at(size: int, fly: str) -> float:
            return sum(
                (
                    1
                    if column == _REACH
                    else cast("Mapping", without)[column][printed] or 0
                )
                * keyword_step(holds, column, size, fly, turn, stock=stock)
                for column in columns
            )

        return at

    return sum(
        share
        * risen(
            size,
            fly,
            gain if base is None else _up_to(base, size, gain),
            to_kind,
            turn,
            stock=stock,
            keywords=granted(_kind(size, fly)) if columns else None,
        )
        for fly, size, share in sizes_in(cell, turn)
    )


def _up_to(base: Gain, size: int, gain: Gain) -> Gain:
    """``gain`` and the rise of a creature of P+T ``size`` to the base power and
    toughness ``base`` (CR 613.4b), as much power as toughness; one as large or larger
    rises by nothing."""
    more = max(0, sum(base) - size)
    half = more // len(base)
    return gain[0] + more - half, gain[1] + half


def _count(board: Board, turn: int) -> Mapping[str, float]:
    """Your creature count's figures at the end of own turn ``turn``: the mix
    run's on the board it measured; else the board's own (``Board.spread``)."""
    if _measured(board):
        return boost_inputs()["count"][_turn_key(turn)]
    out = board.spread("yours", turn, out=True)
    given = sum(c * share for c, share in out)
    return {
        "p_at_least_1": board.at_least("yours", 1, turn),
        "e_n_given_1": given,
        "e_others_given_1": max(0.0, given - 1),
        "p_others_given_1": sum(share for c, share in out if c > 1),
    }


def attackers_read(link: BoostLink) -> bool:
    """Whether a link changes each of your ATTACKING creatures once (a spell's, a
    trigger's): read by the counted attackers of the turn. A static's is not: it
    lasts, and reads the attack share of its turns."""
    return link.who == GROUP and link.held != STATIC and _ATTACKING in link.narrowed


def _narrow_cells(link: BoostLink) -> tuple[Mapping[str, Any] | None, str]:
    """A group's narrowed cells by turn and the word where it has none: no
    narrowing reads the general mix (``None``, ``""``). The cell is named by
    the link's tokens joined (:data:`_AND`); a cell thin only on own turns at
    or before the inputs' ``thin_zero_through`` reads (those turns 0, G256),
    one thin later reads nothing (:data:`THIN`)."""
    tokens = link.narrowed
    if attackers_read(link):
        tokens = tuple(t for t in tokens if t != _ATTACKING)
    if not tokens:
        return None, ""
    inputs = boost_inputs()
    named = inputs["names"].get(_AND.join(tokens))
    if named is None:
        return None, NO_CELL
    group, name = named
    cells = inputs["narrow"][group][name]
    thin = [int(turn) for turn, cell in cells.items() if cell is None]
    if thin and max(thin) > inputs["thin_zero_through"]:
        return None, THIN
    return cells, ""


def _mostly_unread(link: BoostLink) -> bool:
    """Whether a narrowed group's mix is mostly bodies the mix could not read
    (animated lands: no printed power and toughness) on every turn it has."""
    cells, _word = _narrow_cells(link)
    if cells is None:
        return False
    mixes = [cell["mix"] for cell in cells.values() if cell]
    return bool(mixes) and all(
        mix["unread"]
        > mix[_REACH] + sum(mix[_FLYING].values()) + sum(mix[_NEITHER].values())
        for mix in mixes
    )


def narrowed_rows(link: BoostLink, board: Board) -> list[tuple[str, str]]:
    """The inputs a narrowed group's cell adds: the share of your creatures of
    the narrowed kind (limited's own where the board measured it, carried
    elsewhere) and, where the cell is thin on early turns, those turns read 0
    (stated, G256)."""
    cells, _word = _narrow_cells(link)
    if cells is None:
        return []
    here = MEASURED if _measured(board) else CARRIED
    rows = [(NARROWED_SHARE, here)]
    if any(cell is None for cell in cells.values()):
        rows.append((THIN_READ_ZERO, STATED))
    return rows


def _counts_itself(link: BoostLink, card: dict) -> bool | None:
    """Whether a creature card's own printed face passes its group's narrowing
    (``deaths.card_meets_narrowing`` with core types and ``Either`` arms): a static
    applies to whatever its text indicates (CR 611.3a), so a card its own filter names
    is among the group (Goreclaw, power 4, and "each creature you control with power 4
    or greater"; a Goblin and "Goblins you control"; a card with devoid and "each
    colorless creature", CR 702.114a), one it does not name is not; ``None`` where the
    read can't tell."""
    tree = next((t for t in trees_for(dict(card)) if t.name == link.card), None)
    if tree is None:
        return None
    return card_meets_narrowing(
        tree, link.narrowed, _face_colours(card, tree.name), types=True
    )


# ── the word of a link the number leaves unsized ─────────────────────────────────


def its_body(link: BoostLink, card: dict) -> CreatureBody:
    """The card's own body as ``link`` changes it: a Vehicle's or a Spacecraft's as a
    creature where the link is read on the turns it is one (``BoostLink.awake``)."""
    body = card_body(card)
    return replace(body, creature=True, vehicle=False) if link.awake else body


def awake_on(link: BoostLink, card: dict, board: Board) -> When | None:
    """The share of own turns, by turn, on which the card whose body ``link`` changes is
    a creature, for one that is a creature only then: a Vehicle that can be crewed
    (``body_presence.crewable``), a Spacecraft with the charge counters its tier asks,
    charged as its body's number reads it (``body_presence.charged_by``); ``None`` for
    any other card, and for a link read so already."""
    body = card_body(card)
    if link.awake or link.who != "self" or body.creature:
        return None
    if bp.kind_of(its_body(replace(link, awake=True), card)) is None:
        return None
    if body.crew is not None:
        needed = body.crew
        return lambda turn: bp.crewable(needed, board, turn)
    return None if body.station is None else bp.charged_by(card, body.station, board)


def _body_word(body: CreatureBody) -> str:
    """Why what changes the card's own body is worth nothing readable: it is no
    creature's, or its size is unread; ``""`` where the size is known."""
    if not body.creature:
        return NO_CREATURE
    return UNREAD_BODY if bp.kind_of(body) is None else ""


def _stays_past_its_waking(card: dict) -> bool:
    """Whether a counter that a Vehicle's own line lays as it wakes it is there on other
    turns of the Vehicle as a creature: one that can be crewed too (CR 702.122a). The
    body presence reads the turn it was woken (:mod:`waking`), this number the rest."""
    from mtg_utils._analysis.links.animated import GROWN, becomes

    how = becomes(card)
    return how is not None and how.kind == GROWN and card_body(card).crew is not None


def read_by_its_body(link: BoostLink, card: dict) -> bool:
    """Whether the body presence reads the link's unit as the card's own body
    (:data:`ITS_BODY`)."""
    if link.who != "self":
        return False
    if link.held == COUNTER and _stays_past_its_waking(card):
        return False
    face, _bar, index = link.unit.rpartition("|")
    front = str(card.get("name") or "").partition(" // ")[0]
    from mtg_utils._analysis.links.animated import becomes  # it imports this module

    how = becomes(card)
    body = card_body(card)
    read = (*body.read_units, *(how.units if how else ()))
    # "this creature and enchanted creature each get +X/+X" on a printed 0/0: the raise
    # is what sizes the body; the other arm is the bearer's
    sizes = (
        link.held == STATIC
        and link.amount == "counted"
        and body.counted is not None
        and not body.power
        and not body.toughness
        and any(lk.unit == link.unit for lk in _bearer_statics(card))
    )
    return face == front and (sizes or index in map(str, read))


def uncounted_ask(link: BoostLink, card: dict) -> str:
    """What a link asks that no file counts, ``""`` where nothing: energy for each
    use of a triggered ability (but where its card's own log says how often it was
    paid: ``own_counts.Use.accepted``); a suspected creature; on a Case, a triggered
    ability other than its enters or turned-face-up one with no condition in the
    tree (phase drops "Solved" from the trigger)."""
    triggered = link.delivery.startswith(_TRIGGERED)
    paid = link.own_use is not None and link.own_use.accepted is not None
    if link.pays_energy and triggered and not link.energy and not paid:
        return ENERGY_ASKED
    if (refill := refill_of(link)) is not None and refill.never:
        return energy.NOT_GIVEN
    if link.narrowed == _SUSPECTED:
        return SUSPECTED_WORD
    case = "Case" in str(card.get("type_line") or "").split()
    later = triggered and link.delivery not in UNSOLVED
    unread = case and later and not link.conditional and link.solved_by is not None
    return SOLVED_WORD if unread else ""


def solved(link: BoostLink) -> BoostLink | None:
    """The solved ability of a Case as if the Case were solved, ``None`` for any other
    link and for a Case solved by what neither a count nor the row (:data:`FURTHER_ROW`)
    names. They answer the line's own "Solved"."""
    if not link.solved_by or not (_how_often_solved(link) or _solving(link)):
        return None
    if link.condition == holds.IS_SOLVED:
        others = tuple(gate for gate in link.gates if gate != "condition")
        link = replace(answered(link), gates=others)
    return replace(link, solved_by=None)


@functools.cache
def _solved_cases() -> Mapping[str, Any]:
    """The pinned counts (``data/solved_cases.json``)."""
    path = files("mtg_utils").joinpath("data/solved_cases.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _how_often_solved(link: BoostLink) -> Mapping[str, list[float]]:
    """By the own turn the Case was cast on, the share of your attackers on each own
    turn after it for which it was solved; empty where nobody counted what solves it."""
    return _solved_rows(link.solved_by)


def _solved_rows(solved_by: tuple | None) -> Mapping[str, list[float]]:
    """:func:`_how_often_solved` of what solves the Case (``boosts.solves``)."""
    if not solved_by:
        return {}
    what, least = solved_by
    return _solved_cases()["solved"].get(what, {}).get(str(least), {})


def _solved_by_then(rows: Mapping[str, list[float]], came: int, turn: int) -> float:
    """The share at own turn ``turn`` of a Case cast on ``came``; 1 with no count."""
    if not rows:
        return 1.0
    counted = [int(turn) for turn in rows]
    row = rows[str(min(max(came, min(counted)), max(counted)))]
    return row[min(turn - came, len(row)) - 1]


def once_solved(card: dict, board: Board, link: BoostLink) -> When:
    """The share of the turns a Case is out, by own turn, on which it came on an earlier
    one: it is solved at an end step (CR 720.3a), so never on the turn it comes. Where
    what solves it is counted, times how often it was solved by then."""
    rows = _how_often_solved(link)
    return _solved_turns(card, board, lambda came, on: _solved_by_then(rows, came, on))


def _solved_turns(card: dict, board: Board, by: Callable[[int, int], float]) -> When:
    """The share of the turns a Case is out, by own turn, on which it is solved: ``by``
    (the turn it came on, the turn) on each turn after the one it came on."""
    out: dict[int, float] = {}
    later: dict[int, float] = {}
    for arrived, weights in arrival_profiles(
        printed_value(card), board, stays_as(card)
    ):
        for turn, weight in weights:
            out[turn] = out.get(turn, 0.0) + weight
            if turn > arrived:
                later[turn] = later.get(turn, 0.0) + weight * by(arrived, turn)
    return lambda turn: later.get(turn, 0.0) / out[turn] if out.get(turn) else 0.0


def case_solved(card: dict, board: Board, tree: ConceptTree) -> tuple[When, str]:
    """:func:`once_solved` for what a solved Case says that is no boost (a static, a
    replacement), and its word: as often as what solves it was counted; your lands,
    which every deck plays alike, as they stood a turn before; anything else, which its
    deck is built for and nobody counted, a step of the ladder (``sometimes``, beside
    the .35 of the one Case that was counted)."""
    if rows := _solved_rows(solves(tree)):
        by = functools.partial(_solved_by_then, rows)
        return _solved_turns(card, board, by), ""
    kind, least, _others = holds.turn_asks(
        getattr(tree.solve_condition, "condition", None)
    ) or ("", 0, False)
    if kind == having.LANDS:

        def lands(_came: int, turn: int) -> float:
            there = having.chance(kind, least, board, turn - 1, out=False, itself=False)
            return there or 0.0

        return _solved_turns(card, board, lands), ""
    often = qp.step("sometimes")
    return _solved_turns(card, board, lambda _came, _turn: often), SOLVED_STATED


def if_solved(read: Part, link: BoostLink) -> Part:
    """``read``, a solved ability's as if its Case were solved, times the one condition
    value once for each thing that solves it (row :data:`FURTHER_ROW`); as it stands
    where that was counted (:func:`once_solved`)."""
    if _how_often_solved(link):
        return read
    for _thing in range(_solving(link) or 1):
        read = qp.quick(read, qp.row(FURTHER_ROW))
    return read


def _solving(link: BoostLink) -> int:
    """How many things solving its Case asks (the row's `things`); 0 for one it does
    not name."""
    what = link.solved_by[0] if link.solved_by else ""
    return int(qp.row(FURTHER_ROW)["things"].get(_A_CASE + what, 0))


def unsized_word(link: BoostLink, card: dict) -> str:
    """Why a boost link reads 0, ``""`` where the number sizes it."""
    if link.parked:
        return PARKED_WORD
    if word := uncounted_ask(link, card):
        return word
    if read_by_its_body(link, card):
        return ITS_BODY
    if _attached(link):
        return _attached_word(link, card)
    if link.held == STATIC and link.who == GROUP:
        return _anthem_word(link)
    if link.held == STATIC and link.who == "self":
        return _itself_word(link, card)
    if link.held != COUNTER:
        return link_word(link)
    word = ""
    gain = (link.power or 0) + (link.toughness or 0)
    if link.verb == "MoveCounters":
        word = MOVE
    elif link.amount == MULTIPLIED:
        word = DOUBLING
    elif link.amount == "x":
        word = X_WORD
    elif link.amount != "fixed" or not link.count:
        word = COUNTED_WORD
    elif link.side == "theirs" or (link.power or 0) < 0 or (link.toughness or 0) < 0:
        word = SHRINK
    elif (link.keywords or gain <= 0) and (
        kw_word := _keyword_counter_word(link, card)
    ):
        word = kw_word
    elif link.granted or link.delivery.startswith("granted"):
        word = granted_word(link)
    elif link.who == "bearer":
        word = BEARER
    elif link.who == "unknown" or not link.who:
        word = WHOM_UNREAD
    elif link.enters_with and link.who != "self":
        word = _arriving_word(link)
    elif link.opponent_decides and link.branch:
        left = link.asks and link.asks[0] == rare_conditions.DECLINED
        word = CONDITIONAL if left else THEIR_CHOICE
    elif link.conditional:
        word = CONDITIONAL
    elif (
        link.watch_narrowed
        and link.delivery == _ON_DAMAGE
        # one kind a file counts among your creatures: its share of their hits
        and not (
            link.watch_narrowed == (link.event_of,)
            and having.share_counted(link.event_of)
        )
    ):
        word = SOURCE_KIND
    elif (
        link.who == "one"
        and link.narrowed
        # "whenever this creature or another Bird you control enters": its own entering
        # sets the line off, so what else does is no narrowing of the pick
        and (not pick_kind(link) or (link.watch_subtype and not link.event_itself))
    ):
        word = NARROWED_PICK
    elif link.who == "group":
        word = _narrow_cells(link)[1]
    elif link.who == "self":
        word = (_body_word(its_body(link, card)) if gain > 0 else "") or (
            SPENT if link.spends_own_counters else ""
        )
    return word


def _own_sizable(link: BoostLink) -> bool:
    """Whether a link changes something the numbers read on a creature body: a
    P/T gain, a measured keyword column, the flying kind, or haste (the arrival
    attack)."""
    kws = folded_keywords(link)
    return (
        (link.power or 0) + (link.toughness or 0) > 0
        or bool(_columns(link))
        or bool(_to_kind(link))
        or bp.HASTE in kws
    )


def _itself_word(link: BoostLink, card: dict) -> str:
    """Why a static of the card's own on its own body reads 0 (the quick pass,
    batch Q3), ``""`` where the number sizes it: a fixed raise of a creature
    body the presence reads, on a measured column, the flying kind or haste;
    under a typed condition :data:`CONDITIONAL_SELF` (the table's row Q3.1
    reads it). Every other keeps the family's word by kind (a counted raise:
    decision 81's, a later batch's; a station tier's or other noncreature
    body; a keyword with no column)."""
    word = link_word(link)
    body = card_body(card)
    if (
        link.amount not in ("fixed", "")
        or link.power is None
        or link.toughness is None
        or lowers(link)
        or link.token_unread
        or link.side != "yours"
        or not _own_sizable(link)
        or not body.creature
        or bp.kind_of(body) is None
    ):
        return word
    return CONDITIONAL_SELF if link.conditional else ""


def granted_word(link: BoostLink) -> str:
    """:data:`GRANTED`, or the kind of a handed-out growth the refit learns."""
    return ONE_MORE if link.one_more else GRANTED


def no_column(link: BoostLink) -> str:
    """:data:`NO_COLUMN`, or the kind of it the refit learns."""
    kws = folded_keywords(link)
    if kws == {_REACH}:
        return TURN_REACH
    if not (kws and kws <= TRIGGER_KEYWORDS):
        return NO_COLUMN
    return TRIGGER_KEYWORD_HELD if link.delivery == "static" else TRIGGER_KEYWORD


def _keyword_counter_word(link: BoostLink, card: dict) -> str:
    """Why a keyword counter (CR 122.1b: the object gains that keyword) reads 0
    (the quick pass, batch Q3), ``""`` where the number sizes it: on a measured
    column or the flying kind, on the card's own creature body (placed once) or
    on a creature of yours; a protective one is the protection slice's."""
    kws = folded_keywords(link)
    if not kws or lowers(link):
        return KEYWORD_COUNTER
    if kws <= PROTECTIVE_KEYWORDS:
        return PROTECTION_WORD
    if not (_columns(link) or _to_kind(link)):
        return no_column(link)
    if link.loses_abilities:
        return LOSES_ABILITIES
    if link.who == "self":
        body = its_body(link, card)
        if not body.creature:
            return NO_CREATURE
        if bp.kind_of(body) is None:
            return UNREAD_BODY
        if link.repeatable and not link.enters_with:
            return REPEATED_KEYWORD
    return ""


def _arriving_word(link: BoostLink) -> str:
    """Why counters each creature of yours enters with read 0 (the quick pass,
    batch Q3), ``""`` where the number sizes them: an optional one (riot's
    counter or haste, CR 702.136a), a narrowing the mix has no cell for, a
    condition (batch Q1's row reads it)."""
    if link.optional:
        return CHOSEN_ARM
    if link.keywords or link.granted:
        return ARRIVING
    word = _narrow_cells(link)[1]
    if word:
        return word
    return CONDITIONAL if link.conditional else ""


# ── the four kinds ──────────────────────────────────────────────────────────────


def _kind_of_link(link: BoostLink, card: dict) -> str:
    if _attached(link):
        return _attached_kind(card)
    if link.held == STATIC and link.who == GROUP:
        return ANTHEM
    if link.held == STATIC and link.who == "self":
        return ON_ITSELF
    if link.who == "self":
        return ENTERS if link.enters_with else ITSELF
    if link.enters_with and link.held == COUNTER:
        return ARRIVING_KIND
    return GROUP if link.who == "group" else ANOTHER


def _own_creature(link: BoostLink, card: dict) -> bool:
    """Whether the link is a creature card's own ability on the battlefield
    (the creature itself counts among yours): not one that goes off as the card is cast,
    when it is on the stack, or cycled, when it is in the graveyard, and not one that
    works from the graveyard (``link.graveyard``), where the card is."""
    elsewhere = link.graveyard or (
        link.own_moment and link.delivery in _OFF_THE_BATTLEFIELD
    )
    here = not (link.from_hand or link.cast or elsewhere)
    return here and stays_as(card) == "creature"


def _as_life(link: BoostLink) -> LifeLink:
    """``link`` as the shared use machinery reads a link: the record and use
    facts every family's link carries, by name."""
    return cast("LifeLink", link)


def repeats_unread(link: BoostLink, card: dict, board: Board) -> bool:
    """Whether the link repeats but is read as ONE use for want of a rate
    (:func:`~mtg_utils._analysis.links.impact.held_back`)."""
    if link.held == TURN or link.enters_with:
        # a one-turn boost ends before the next use (CR 514.2); a counter it enters
        # with is placed once
        return False
    if _is_counted(link):
        return False
    read = cast("BoostLink", reading(_as_life(link), card, board))
    return bool(read.repeatable and held_back(_as_life(read), board))


def _is_counted(link: BoostLink) -> bool:
    """Whether the uses the number reads of ``link`` are its line's own count, whatever
    rate its event has or lacks."""
    return link.own_use is not None and link.own_use.holds


def _a_chapter_on(uses: Sequence[float], board: Board) -> tuple[float, ...]:
    """A chapter's ``uses`` by own turn, one turn later in the games that go on so
    long: how often the next one comes."""
    reached = board.reaches
    carried = (
        n * (reached[turn + 1] / reached[turn] if reached[turn] else 0.0)
        for turn, n in enumerate(uses[:-1], start=1)
    )
    return 0.0, *carried


def _apart_from_its_chapter(link: BoostLink, card: dict, board: Board) -> BoostLink:
    """``link`` of a later chapter that waits for a lone attack that turn ("III —
    Whenever a creature you control attacks alone this turn, ..."), at the count of
    those attacks: the log holds them on one line with the chapter itself, which came as
    often as the chapter before it goes on a turn more, at the rate that one went on
    from the first. ``link`` as it was, on the average deck's lone attacks
    (:func:`loose_pick`), where those chapters have no count that is their own (one of
    "I, II —" comes more than once a copy)."""
    at = gates.unit_of(card, link)
    if not board.own_counts or link.narrowed != _ALONE or at is None or link.own_use:
        return link
    counts: dict[int, own_counts.Use] = {}
    for index, unit in enumerate(at[0].units):
        counted = own_counts.use(card, f"{at[0].name}|{index}")
        if counted is not None and counted.holds:
            counts[chapter_number(unit.node)] = counted
    whole = counts.get(link.chapter)
    before, first = counts.get(link.chapter - 1), counts.get(link.chapter - 1 - 1)
    if whole is None or before is None or sum(before.uses) > 1:
        return link
    came = _a_chapter_on(before.uses, board)
    went_on = sum(_a_chapter_on(first.uses, board)) if first is not None else 0.0
    rate = sum(before.uses) / went_on if went_on else 1.0
    pairs = zip(whole.uses, came, strict=True)
    attacks = tuple(max(0.0, both_of - chapter * rate) for both_of, chapter in pairs)
    return replace(link, own_use=whole._replace(uses=attacks), narrowed=())


def at_its_count(link: BoostLink, card: dict, board: Board) -> BoostLink:
    """``link`` with its line's own count on it (``own_counts.on``), for a number that
    takes some chance off after its uses (:func:`taken_after`)."""
    if link.own_use is not None:
        return link
    read = _apart_from_its_chapter(own_counts.on(card, link, board), card, board)
    counted = read.own_use
    offered = link.delivery not in ("activated", "loyalty")
    if not (counted and counted.holds and offered and link.energy):
        return read
    if counted.accepted is None:
        # how often its energy was paid is a count of its own (``energy.uses_on``):
        # no more of those than the line went off
        most = counted._replace(mark=own_counts.CEILING, asked=False)
        return replace(link, own_use=most)
    return read


def taken_after(
    link: BoostLink,
    card: dict,
    board: Board,
    when: When | None = None,
    *,
    weighed_in: bool = False,
) -> When | None:
    """THE CEILING COMES LAST: the share of each own turn's uses a number still takes
    off after a count that only bounds them (``own_counts.level``'s ``met``). The count
    holds only uses that had all of these, so it bounds the FINISHED uses: ``when``
    (the number's own share of the turns; ``weighed_in``: its uses have it already),
    the line's own condition (``Use.asked``, which ``when`` holds once the link is
    answered), and the creature its target asks for (:func:`creature_there`). A count
    that may lift our reading (``Use.lifts``) is laid beside the LINE's uses, not beside
    those at one of the sizes its amount counts (Raffine, Scheming Seer: "connives X"),
    so there ``when`` is left out unless it is the line's own condition. ``None`` for a
    count that stands in place of ours."""
    counted = link.own_use
    if counted is None or counted.holds:
        return None
    left = (
        _left_by_its_condition(link, card, board)
        if counted.asked and (when is None or link.conditional)
        else None
    )
    apart = weighed_in or (counted.lifts and not counted.asked)
    shares = both(None if apart else when, left)
    return both(shares, creature_there(link, card, board))


def creature_there(link: BoostLink, card: dict, board: Board) -> When | None:
    """For one target the line must choose (CR 601.2c, 603.3d), the share of each own
    turn's uses on which a creature of the kind is there (:func:`pick_reach`): the
    count holds no use without it. ``None`` for any other line, and for "up to one
    target", which is used and logged without any."""
    if link.who in (GROUP, "self") or not own_counts.aimed(card, link):
        return None
    return lambda turn: min(1.0, pick_reach(link, card, board, turn)[0])


def _left_by_its_condition(link: BoostLink, card: dict, board: Board) -> When:
    """The share of each own turn's uses the number leaves of ``link`` for its
    condition: the counted chance (:func:`holding`), the one condition value for each
    thing it asks, or all of them where it is read as growth without one."""
    if (held := holding(link, card, board)) is not None:
        return held
    if _grows(link, card, board):
        return lambda _turn: 1.0
    each = qp.factor(qp.row(FURTHER_ROW))
    return lambda _turn: each ** max(1, things_asked(link))


#: Weights by own turn: a number's uses, the turns a card is out.
Rows = tuple[tuple[int, float], ...]


def weighed(
    rows: tuple[tuple[int, float], ...], when: When | None
) -> tuple[tuple[int, float], ...]:
    """THE ONE WALK BY TURN: ``rows`` ((own turn, weight)), each turn's weight times
    the share of that turn on which the boost is there (``when``: its condition
    holds, its count stands at one level), never an average share times an average
    worth: a condition met late meets the late turns' worth (G479 (c))."""
    return rows if when is None else tuple((t, w * when(t)) for t, w in rows)


def _profile(
    link: BoostLink,
    card: dict,
    board: Board,
    noted: list[str],
    when: When | None = None,
) -> tuple[tuple[tuple[int, float], ...], bool]:
    """``q(t)`` by own turn by the shared machinery, and whether it is counted
    once (not repeatable, or held back by the conservative rule)."""
    ours = own_counts.before_its_gates(link)
    read = cast("BoostLink", reading(_as_life(ours), card, board))
    if read.loyalty is not None:
        # the shared uses ask a loyalty ability's cost by its delivery's name; HIGH for
        # an ultimate (``loyalty_wait``): they read it on the cast turns of a card of
        # the walker's mana value plus the wait, too early (backlog: slice `walkers`)
        read = replace(read, delivery="loyalty")
    note = own_counts.told(link, noted.append)
    if link.own_moment and link.delivery == "triggered:cycled":
        # (draw_impact reads this module's inputs)
        from mtg_utils._analysis.links.draw_impact import cycled_turns

        profile = cycled_turns(card, board)
    else:
        profile = uses(
            _as_life(read), printed_value(card), board, stays_as(card), note=note
        )
    unrated = not _is_counted(link) and bool(held_back(_as_life(read), board))
    level = own_counts.level(link, profile, taken_after(link, card, board, when))
    if link.own_use is not None and link.own_use.accepted is None:
        # what an offer costs beside the cast: nobody counted how often it was paid
        level = own_counts.at_its_gates(link, level, card, board)
    return weighed(level, when), not read.repeatable or unrated


def uses_read(link: BoostLink, card: dict, board: Board) -> float:
    """How often a game the number reads ``link``'s line, all its turns together: laid
    beside the line's own count for the sheet (``own_counts.read_low``)."""
    return math.fsum(_uses_on(link, card, board).values())


def _uses_on(link: BoostLink, card: dict, board: Board) -> dict[int, float]:
    """:func:`uses_read` by own turn."""
    link = at_its_count(fed.on(gates.beside(link, card), card, board), card, board)
    return dict(_profile(link, card, board, [])[0])


def stock_gain(
    body: CreatureBody,
    turn: int,
    before: int,
    after: int,
    d: Gain,
    *,
    stock: bool = True,
) -> float:
    """What the card's own body gains by ``after`` uses in place of ``before`` (each use
    ``d`` = (power, toughness)): for good, or (``stock`` off) for the one turn."""

    def at(n: int) -> float:
        return body_risen(body, (n * d[0], n * d[1]), "", turn, stock=stock)

    return at(after) - at(before)


def grown_body(
    body: CreatureBody, n: int, d: tuple[int, int], to_kind: str = ""
) -> CreatureBody:
    """The card's own body after ``n`` uses of ``d`` = (power, toughness), a
    ``flying`` grant (``to_kind``) making it a flier once used."""
    return replace(
        body,
        power=cast("int", body.power) + d[0] * n,
        toughness=cast("int", body.toughness) + d[1] * n,
        flying=body.flying or (to_kind == _FLYING and n > 0),
    )


#: How many one use places on own turn ``turn`` on a body that has ``on`` of them
#: already (``None``: on average), as (number, share).
type Many = Callable[[int, int | None], tuple[tuple[int, float], ...]]


def _itself(
    link: BoostLink,
    card: dict,
    board: Board,
    profile: tuple[tuple[int, float], ...],
    *,
    once: bool,
    many: Many | None = None,
) -> float:
    """The card's own body grown by its own counters over a game (the design's
    2.2): counted once, each use at ``j = 0``; repeating, an exact sum over each
    arrival's placements before each turn, a turn's uses its whole part and one
    more at its fraction, independent (stated)."""
    body = card_body(card)
    count = cast("int", link.count)
    d = ((link.power or 0) * count, (link.toughness or 0) * count)
    if link.keywords:
        # a keyword counter (CR 122.1b), placed once (a repeated one is left
        # with its word): its stocks from its placement
        return sum(q * _own_step(body, t, d, link, stock=True) for t, q in profile)
    if once:
        # (how many ``d`` one use places, its share): one, unless ``many`` says
        lots = {t: ((1, 1.0),) if many is None else many(t, 0) for t, _q in profile}
        return sum(
            q * p * stock_gain(body, t, 0, n, d) for t, q in profile for n, p in lots[t]
        )
    rate = _of_the_turns_out(profile, card, board)
    return _walk(
        card,
        board,
        d,
        lambda _cast, turn, _n: rate(turn),
        many,
        _before_you_attack(link, board),
    )[0]


def _walk(
    card: dict,
    board: Board,
    d: tuple[int, int],
    rate: Callable[[int, int, int], float],
    many: Many | None = None,
    early: float = 0.0,
) -> tuple[float, float, dict[int, float]]:
    """(worth, placements, uses by own turn) of a repeating placement of ``d`` = (power,
    toughness) on the card's own body: from each arrival, turn by turn, the uses
    already on it kept as a distribution; ``rate(arrived, turn, uses on it)`` new ones a
    turn, its whole part and one more at its fraction. ``many(turn, on it)``: how many
    ``d`` one use places there, as (number, share) (a counted amount, a doubling), in
    the ONE walk: a level walked alone would start again from the printed body.
    ``early``: the share of a turn's uses that comes before you attack (on a turn after
    it arrived: half the round before, :func:`_before_you_attack`)."""
    body = card_body(card)
    half = ability_boost_rates()["read"]["half_round"][TURN]["own"]
    total = uses_made = 0.0
    used: dict[int, float] = {}
    for arrived, weights in arrival_profiles(
        printed_value(card), board, stays_as(card)
    ):
        held = {0: 1.0}
        for turn, weight in weights:
            nxt: dict[int, float] = {}
            for j, pj in held.items():
                p = rate(arrived, turn, j)
                used[turn] = used.get(turn, 0.0) + weight * pj * p
                whole, frac = math.floor(p), p - math.floor(p)
                placed = (
                    (uses_now * each, share_now * there)
                    for uses_now, share_now in ((whole, 1 - frac), (whole + 1, frac))
                    for each, there in (((1, 1.0),) if many is None else many(turn, j))
                )
                for k, pk in placed:
                    if pk and k:
                        gain = stock_gain(body, turn, j, j + k, d)
                        total += weight * pj * pk * gain
                        uses_made += weight * pj * pk * k
                        if early and turn > arrived:
                            before = stock_gain(
                                body, turn - 1, j, j + k, d, stock=False
                            )
                            total += weight * pj * pk * early * half * before
                    if pk:
                        nxt[j + k] = nxt.get(j + k, 0.0) + pj * pk
            held = nxt
    return total, uses_made, used


def _of_the_turns_out(
    rows: Iterable[tuple[int, float]], card: dict, board: Board
) -> Callable[[int], float]:
    """``rows``, a line's uses by own turn, as its rate a turn the card is out."""
    out = dict(turn_weights(printed_value(card), board, stays_as(card)))
    rate = {t: q / out[t] for t, q in rows if out.get(t)}
    return lambda turn: rate.get(turn, 0.0)


# ── what grows (batch B4b): a repeating trigger's counters at its event's rate ─────


@functools.cache
def event_rates() -> Mapping[str, Any]:
    """The pinned counts (``data/event_rates.json``): how often a turn an event
    happens to the average deck."""
    raw = files("mtg_utils").joinpath("data/event_rates.json").read_text()
    return json.loads(raw)


def _grows(link: BoostLink, card: dict, board: Board) -> Mapping[str, Any] | None:
    """The quick pass's row that reads ``link`` as growth (:data:`GROWTH_ROW`,
    :data:`OUTGROWN_ROW`): a repeating trigger that puts +1/+1 counters on the
    card's own creature body, held back for want of its event's rate; ``""`` for
    any other link. Evolve's and increment's condition is the comparison their count
    reads, so their row is asked without it."""
    if (
        link.held != COUNTER
        or link.who != "self"
        or not link.delivery.startswith("triggered:")
        or link.enters_with
        or link.keywords
        or link.parked
        or (link.spends_own_counters and not link.counters_priced)
        # "choose one that hasn't been chosen": this mode comes once (Gollum)
        or (link.option is not None and link.option.once)
        or link.verb != "PutCounter"
        or link.amount != "fixed"
        or not link.count
        or (link.power or 0) + (link.toughness or 0) <= 0
        or link.card != card["name"].partition(" // ")[0]
        or not all(
            w in _EVENT_WORDS or w.startswith("the event ") for w in link.unpriced
        )
    ):
        return None
    if _body_word(its_body(link, card)):
        return None
    if link.delivery == _EVOLVES or _INCREMENTS in link.condition:
        counted = replace(link, conditional=False, condition="")
        return qp.row_for("boost", OUTGROWN, counted)
    # an event a file counts reads that row, whatever kind of creature it watches
    uncounted = link.event_row == NO_ROW or (link.watch_subtype and not link.event_row)
    if link.conditional and not qp.admits(link):
        return None
    plain = replace(
        link,
        conditional=False,
        unpriced=tuple(w for w in link.unpriced if w != "a condition"),
    )
    # counters its card also spends are sized by this reading alone, counted or not
    spent = link.spends_own_counters and _is_counted(link)
    walked = spent or isinstance(link.rate_event, how_often.Event)
    if not walked and not repeats_unread(plain, card, board):
        return None
    word = UNCOUNTED_GROWTH if uncounted else REPEATS_UNREAD
    return qp.row_for("boost", word, link)


def _happens(
    link: BoostLink, board: Board, body: CreatureBody, arrived: int, turn: int
) -> float:
    """How often the event of a growth link happens in the round of own turn
    ``turn`` with the card's body as it stands: your turn and the opponent's after
    it (the opponent's alone for an event of their turn); on the turn it arrives
    only the opponent's (stated: errs low)."""
    after = turn == arrived or link.event_after
    parts = (_AFTER,) if after else (_OWN_TURN, _AFTER)
    if link.event_own:
        parts = () if turn == arrived else (_OWN_TURN,)
    came = _rate_in(link, board, body, parts, turn)
    if turn == arrived:
        came += how_often.brought(link)
    if turn == arrived and link.event_row == how_often.ENTERS_OR_ATTACKS:
        came += qp.factor(qp.row("Q1.1")) if link.conditional else 1
    return came


def event_uses(
    link: BoostLink, board: Board, turn: int, *, stacks: bool
) -> tuple[float, float]:
    """(on your own turn ``turn``, on the opponent's after it): how often a one-turn
    boost's event happens, a turn at a time (:func:`_rate_in`, the growth reading's
    counts: one trigger, one rule); a grant that does not stack counts a turn once
    (``stacks``). Its condition is the reading's own to lift."""
    one = replace(link, conditional=False, event_once=link.event_once or not stacks)
    body = CreatureBody()
    own = 0.0 if link.event_after else _rate_in(one, board, body, (_OWN_TURN,), turn)
    after = 0.0 if link.event_own else _rate_in(one, board, body, (_AFTER,), turn)
    return own, after


def _unlocks(turn: int) -> float:
    """How often you fully unlock a Room on own turn ``turn``: the Rooms that came the
    turn before (what the counted Rooms in play grew by), each unlocked whole at the
    row's one condition value (:data:`UNLOCK_ROW`)."""
    rooms = how_many.board_counts()["permanents"]["Subtype:Room"]
    came = turn - 1
    before, now = (
        sum(n * share for n, share in having.or_more(rooms, max(1, t)))
        for t in (came - 1, came)
    )
    return max(0.0, now - before) * qp.factor(qp.row(UNLOCK_ROW))


def _their_attackers(turn: int, *, once: bool = False) -> float:
    """How many opposing creatures attack you on the opponent's turn after own turn
    ``turn`` (``once``: how often any does), counted (``data/turn_events.json``)."""
    if once:
        return turn_events.at_least(ATTACKED_YOU, 1, turn, after=True)
    return turn_events.per_turn(ATTACKED_YOU, turn, after=True)


def chapter_rows(
    link: BoostLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """The arrivals of ``card`` moved to its Saga chapter's turn, of the copies whose
    game gets there (``impact.at_chapter``: a chapter's draws, tokens and removal are
    scaled so)."""
    return at_chapter(arrival_rows(card, board), link.chapter, board)


def _attackers_shrunk(link: BoostLink, card: dict, board: Board) -> Part:
    """A loss of power on EACH creature that attacks you, for that turn: the counted
    attackers of each opponent's turn the card is out on (a chapter's "until your next
    turn": the one turn after it), each worth half a round less to its controller."""
    row, kind = qp.row(SHRINK_ROW), _kind_of_link(link, card)
    if link.chapter:
        rows = chapter_rows(link, card, board)
    else:
        rows = turn_weights(printed_value(card), board, stays_as(card))
    lost = -cast("int", link.power)
    value = row["one_turn"] * sum(
        w * _their_attackers(t) * _weaker(t, lost) for t, w in rows
    )
    if link.event_narrowed:
        value *= board.conditional
    part = Part(
        kind,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=((ATTACKERS_COUNT, MEASURED if _measured(board) else CARRIED),),
    )
    return qp.quick(part, row)


def _rate_in(
    link: BoostLink,
    board: Board,
    body: CreatureBody,
    parts: tuple[str, ...],
    turn: int,
) -> float:
    """How often the link's event happens in ``parts`` of the round of own turn
    ``turn``: its row's count, the stated ``Board.event_rate`` where no file holds
    it, times the one condition value for a narrowing no file counts."""
    p, t = cast("int", body.power), cast("int", body.toughness)
    data, casts = event_rates(), ci.own_cast_rates_input()

    def at[T](series: Sequence[T]) -> T:
        return series[min(turn, len(series)) - 1]

    def cast_of(kind: str) -> float:
        rows = [
            casts[side][whose]
            for part in parts
            for side, whose in _CASTERS["cast"][part == _AFTER]
        ]
        return sum(at(row[kind]["mean"]) for row in rows)

    if link.delivery == _EVOLVES:
        grid = at(data["bigger"])
        top = len(grid) - 1
        return grid[min(p, top)][min(t, top)] if _OWN_TURN in parts else 0.0
    if _INCREMENTS in link.condition:
        # one row a mana value; the file's "mv_ge" rows hold the same casts again
        kinds = ci.own_cast_rates_input()["meta"]["kinds"]
        bands = [k for k in kinds if k.startswith("mv") and "_" not in k]
        return sum(cast_of(k) for k in bands[max(min(p, t) + 1, 0) :])
    own, after = how_often.asked_sides(how_often.event_on(link), board, turn)
    # what the card's own lines bring beside the row's comes on your own turn
    own += how_often.brought(link)
    if link.event_once:
        own = min(own, 1.0)  # a turn, and so on each opponent's (``sides``)
    each = ((_OWN_TURN, own), (_AFTER, after))
    rate = sum(n for part, n in each if part in parts)
    return rate * (qp.factor(qp.row("Q1.1")) if link.conditional else 1)


def _growth_rate(
    link: BoostLink, card: dict, board: Board
) -> Callable[[int, int, int], float]:
    """How often a growth link's event happens on own turn ``turn`` of a copy that
    arrived on ``arrived`` with ``n`` uses on it (:func:`_happens`); where all a game's
    are above or below what the line's own count allows (``own_counts.level``), that
    many, whatever the body has grown to. A line nobody counted places no fewer than
    another counted line of the card waited for (``own_counts.least_it_places``)."""
    count = cast("int", link.count)
    d = ((link.power or 0) * count, (link.toughness or 0) * count)
    body = card_body(card)

    def happens(arrived: int, turn: int, n: int) -> float:
        return _happens(link, board, grown_body(body, n, d), arrived, turn)

    least = (
        own_counts.least_it_places(card, link.unit)
        if board.own_counts and link.own_use is None
        else ()
    )
    if link.own_use is None and not least:
        return happens
    _worth, _placed, by_turn = _walk(card, board, d, happens)
    ours = tuple(sorted(by_turn.items()))
    if least:
        # (a counter the log holds landed: no share of undelivered uses comes off it)
        share = chance(_as_life(replace(link, conditional=False)))
        level = own_counts.no_fewer(ours, tuple((t, n / share) for t, n in least))
    else:
        level = own_counts.level(link, ours, taken_after(link, card, board))
    if level == ours:
        return happens
    each = _of_the_turns_out(level, card, board)
    return lambda _arrived, turn, _n: each(turn)


def _growth_part(
    link: BoostLink,
    card: dict,
    board: Board,
    row: Mapping[str, Any],
    when: When | None = None,
    many: Many | None = None,
) -> Part:
    """A growth link's reading (rows B4.5 and B4.6, QUICK PASS): :func:`_walk` at
    the rate :func:`_happens` gives the body as it stands, brought to its line's own
    count where that bounds it (:func:`_growth_rate`)."""
    count = cast("int", link.count)
    d = ((link.power or 0) * count, (link.toughness or 0) * count)
    noted: list[str] = []
    happens = _growth_rate(link, card, board)

    def rate(arrived: int, turn: int, n: int) -> float:
        return (1.0 if when is None else when(turn)) * happens(arrived, turn, n)

    worth, placed, _used = _walk(card, board, d, rate, many)
    share = chance(_as_life(replace(link, conditional=False)), note=noted.append)
    if not worth:
        word = NO_GAIN if placed else NO_USE
        return Part(ITSELF, link.unit, link.ability, word=word)
    here = MEASURED if _measured(board) else CARRIED
    how = (
        (UNLOCK_ROW, qp.QUICK)
        if link.event_row == UNLOCKS
        else (EVENT_COUNT, here)
        if link.delivery == _EVOLVES
        else (EVENT_CASTS, here)
        if row["id"] == OUTGROWN_ROW or link.event_row.partition(":")[0] in _CASTERS
        else (EVENT_COUNT, here)
        if link.event_row
        else (EVENT_STATED, STATED)
    )
    inputs = [(STEP, STATED), (STOCKS, here), (INDEPENDENT, STATED), how]
    if row["id"] == GROWTH_ROW and (link.event_narrowed or link.conditional):
        inputs.append((EVENT_CONDITION, STATED))
    inputs += [
        (n, input_status(n, board, _as_life(link)) or STATED)
        for n in dict.fromkeys(noted)
    ]
    part = Part(
        ITSELF,
        link.unit,
        link.ability,
        value=worth * share,
        events=placed * count * share,
        status=STATED,
        inputs=tuple(inputs),
        marks=(GROSS, NARROWED_HIGH)
        if row["id"] == GROWTH_ROW and link.event_row and link.event_narrowed
        else (GROSS,),
    )
    return qp.marked(part, row)


def _own_step(
    body: CreatureBody,
    turn: int,
    d: Gain,
    link: BoostLink,
    *,
    stock: bool = False,
    token: bool = False,
) -> float:
    """A body of known size, a card's or a ``token``'s, changed by ``d`` = (power,
    toughness) and the link's keywords on own turn ``turn`` (:func:`body_risen`), with
    each measured keyword column it does not print (one it prints is the presence's;
    double strike beside a printed first strike the difference, CR 702.4b)."""
    printed = set(bp.keyword_columns(body))
    held = {
        bp.KEYWORD_COLUMNS[k]: bp.KEYWORD_COLUMNS[bp.INCLUDES[k]]
        for k in folded_keywords(link)
        if bp.INCLUDES.get(k) in body.keywords
    }
    granted = tuple(c for c in _columns(link) if c not in printed)

    def keywords(size: int, fly: str) -> float:
        return sum(keyword_step(held, c, size, fly, turn, stock=stock) for c in granted)

    return body_risen(
        body,
        d,
        _to_kind(link),
        turn,
        stock=stock,
        token=token,
        keywords=keywords if granted else None,
    )


def _on_itself(
    link: BoostLink, card: dict, profile: tuple[tuple[int, float], ...]
) -> float:
    """A static on the card's own body (the quick pass, batch Q3), the anthem's reading
    (rents: a static applies while its source stays, CR 604.2, to whatever its text
    indicates, CR 611.3a) on its own body over its turns out (:func:`_own_step`)."""
    body = card_body(card)
    d = (link.power or 0, link.toughness or 0)
    return sum(w * _own_step(body, turn, d, link) for turn, w in profile)


def _hasty_attack(link: BoostLink, card: dict, board: Board) -> bp.ArrivalAttack | None:
    """The arrival-turn attack of the card's own body with the haste ``link`` gives it
    (``body_presence.arrival_attack``); ``None`` where it gives none or the body prints
    it (the presence's)."""
    body = card_body(card)
    if bp.HASTE not in folded_keywords(link) or bp.HASTE in body.keywords:
        return None
    hasty = replace(body, keywords=body.keywords | {bp.HASTE})
    return bp.arrival_attack(card, board, body=hasty)


def own_haste(link: BoostLink, card: dict, board: Board) -> tuple[float, str]:
    """(life, status): the arrival-turn attack haste on the card's own body gives
    it (``body_presence.arrival_attack`` on its body with haste: printed haste's
    own measured rates, CR 702.10b), in one opponent's life points; ``(0, "")``
    where the link gives no haste or the body prints it (the presence's)."""
    attack = _hasty_attack(link, card, board)
    if attack is None or not attack.life:
        return 0.0, ""
    return attack.life, attack.status


def _attack_life(cell: Mapping[str, Any]) -> float:
    """The attack of the average creature of a mix cell on the turn it enters, in an
    opponent's life points: by kind, the share of all creatures that attack on their
    first able turn and are not blocked, times half the P+T; a reach or unread
    creature none (reads low)."""
    first = bp.haste_arrival_input()["first"]["by_kind"]
    total = 0.0
    for fly in (_FLYING, _NEITHER):
        for key, share in cell[fly].items():
            size = _size_of(key)
            rate = first[_kind(size, fly)]
            total += share * rate["attack"] * (1 - rate["blocked"]) * size
    return total * float(qp.row(HASTE_ROW)["factor"]["value"])


def first_attack_life(turn: int) -> float:
    """:func:`_attack_life` of a creature of yours that enters on own turn ``turn``."""
    return _attack_life(boost_inputs()["mix"]["entry"][_turn_key(turn)])


def given_haste(
    link: BoostLink, card: dict, board: Board, when: When | None = None
) -> tuple[float, tuple[tuple[int, float], ...]]:
    """(life, its uses by own turn): haste given to your creatures as they enter
    (row B6b.2; CR 702.10b, 302.6): on each own turn after one the source ended out,
    the creatures entering that turn (the counted event, a creature a turn where it
    names one; every arrival its own trigger names: :func:`_as_it_enters`) of the kind
    it reaches, each its :func:`_attack_life`."""
    named = _as_it_enters(link)
    group = link.who == "group" or named
    cells, word = _narrow_cells(link if group else replace(link, who="group"))
    if word:
        return 0.0, ()
    row = link.event_row if named else _A_CREATURE_ENTERS
    enters = replace(link, event_row=row, conditional=False, gates=())
    life, used = 0.0, []
    rows = turn_weights(printed_value(card), board, stays_as(card))
    for turn, w in weighed(rows, when):
        on = turn + 1
        share, cell = 1.0, boost_inputs()["mix"]["entry"][_turn_key(on)]
        if cells is not None:
            here = cells[_turn_key(on)]
            if here is None:
                continue
            share, cell = _kind_share(link, here, board, on), here["mix"]
        n = w * share * event_uses(enters, board, on, stacks=group)[0]
        used.append((on, n))
        life += n * _attack_life(cell)
    return life, tuple(used)


def _as_it_enters(link: BoostLink) -> bool:
    """Whether a trigger gives haste for the turn to the creature whose arrival sets
    it off ("Whenever another Ally you control enters, ... it gains haste until end of
    turn"): every one that enters while the card is out attacks that turn (CR 302.6,
    702.10b). None for a creature it takes, or one it aims at."""
    return (
        link.delivery == "triggered:enters"
        and link.event_row.startswith(_ENTERS)
        and (link.who, link.held) == ("one", TURN)
        and not link.targeted
        and "GainControl" not in link.unit_effects
    )


def _worn_haste(
    link: BoostLink, card: dict, board: Board, kind: str, when: When | None = None
) -> Part | None:
    """The haste an Equipment's creature has, on one that arrives and is equipped the
    same turn: a creature a turn while the Equipment is out, as often as a turn with a
    creature cast leaves the mana its equip asks (:func:`_lands_left`; and ``when`` its
    condition holds), its attack that turn (the mana is the equip's own figure).
    ``None`` where it moves for more than mana."""
    moves = [
        one
        for one in card_boost_links(card)
        if one.verb == _ATTACH_VERB
        and one.moves == _ITSELF
        and one.delivery == "activated"
        and not (one.other_cost or one.conditional)
    ]
    if not moves:
        return None
    asks = min(one.mana_in for one in moves)

    def beside(turn: int) -> float:
        # the arrivals a source out on ``turn`` meets are the next turn's
        return _lands_left(asks, turn + 1)

    held = both(when, beside)
    life = given_haste(replace(link, who="one"), card, board, held)[0]
    if not life:
        return None
    here = "measured" if _measured(board) else "carried"
    part = Part(
        kind,
        link.unit,
        link.ability,
        status=STATED,
        inputs=((GIVEN_HASTE, here), (HALF_POWER, STATED), (LAND_LEFT, here)),
        life=life,
    )
    return qp.quick(part, qp.row(WORN_HASTE_ROW))


#: What an ability does beside giving haste, where its creature is put into play for
#: the turn alone and goes at its end: the one attack is all it does.
_PUTS_IN = frozenset({"ChangeZone", "CopyTokenOf"})
_GOES_AGAIN = frozenset({"Bounce", "Sacrifice"})
_WAITS = frozenset({"GenericEffect", "CreateDelayedTrigger"})
#: A card drawn beside it says nothing of the turn the spell is cast on.
_WITH_A_CARD = frozenset({"Draw"})
#: A Saga's chapter says when, not whether.
_CHAPTER_GATES = frozenset({"counter_filter", "saga_chapter"})
#: The other abilities of a land under one {T} (``BoostLink.key_units``).
_LANDS_OWN = frozenset({"Mana", "Meld"})
GIVEN_ONCE_ROW = "R2B.G10"
#: Haste for the turn to each creature whose arrival sets the ability off.
ENTERS_HASTE_ROW = "W7.enters"
#: An Equipment's haste on a creature that arrives (:func:`_worn_haste`).
WORN_HASTE_ROW = "W7.worn"
#: Haste a creature buys itself for another creature given up.
GIVEN_UP_HASTE_ROW = "W7.given_up"
#: The event rows of what enters under your control.
_ENTERS, _A_CREATURE_ENTERS = "enters", "enters_creature"
#: Haste for the turn on the tokens the same line makes.
MADE_HASTE_ROW = "R2B.G10.o4"
GIVEN_ONCE = "haste given once, or to the creature put into play for the turn"


def _copied_kind(link: BoostLink, card: dict) -> str:
    """The kind of permanent the link's unit copies, ``""`` for a unit that copies
    none or any."""
    face, _bar, index = link.unit.rpartition("|")
    tree = next((t for t in trees_for(dict(card)) if t.name == face), None)
    for node in iter_typed_nodes(tree.units[int(index)].node) if tree else ():
        if tag_of(node) == "CopyTokenOf":
            kinds = filter_core_types(getattr(node, "target", None))
            return f"Type:{kinds[0]}" if len(kinds) == 1 else ""
    return ""


def _counts_beside(link: BoostLink, card: dict) -> bool:
    """Whether the counter put beside a haste given once has a figure of its own: on the
    card itself ("Other creatures you control gain haste ... Put a +1/+1 counter on this
    creature"), or by a spell on the creature it gives haste."""
    return any(
        one.unit == link.unit
        and one.held == COUNTER
        and one.who in ("self", *((link.who,) if link.cast else ()))
        for one in card_boost_links(card)
    )


def _gives_creatures(link: BoostLink, card: dict) -> bool:
    """Whether what a use of ``link`` gives up is creatures alone: its payment's own
    leave link says the kind."""
    paid = [
        one.types
        for one in card_leave_links(card)
        if one.role == "cost" and one.ability == link.ability and one.whose != "self"
    ]
    return bool(paid) and all(kinds == ("Creature",) for kinds in paid)


def _bought_haste(link: BoostLink, card: dict, board: Board, kind: str) -> Part | None:
    """Haste a creature buys itself for mana ("{R}: this creature gains haste") or for
    another creature given up: its own arrival-turn attack on the arrivals that can pay
    for it. For a creature given up the attacks are COUNTED (``haste_given.json``): one
    cast in four, though another creature stands there on most."""
    attack = _hasty_attack(replace(link, conditional=False), card, board)
    came = arrival_rows(card, board)
    cost = printed_value(card) + link.mana_in
    given = _gives_creatures(link, card)
    bought = float(haste_given_input()["given_up"]["share"]) if given else 1.0

    def pays(turn: int) -> float:
        return bought * (_mana_fits(cost, board, turn) if link.mana_in else 1.0)

    paid = own_counts.at_most(link, tuple((t, w * pays(t)) for t, w in came))
    if attack is None or not attack.life or not came:
        return None
    share = sum(w for _t, w in paid) / sum(w for _t, w in came)
    inputs = ((OWN_HASTE, STATED),)
    if given:
        # in place of how often printed haste attacks: the count holds both choices
        share /= attack.attack_rate
        here = "measured" if _measured(board) else "carried"
        inputs = (*inputs, (HASTE_BOUGHT, here))
    part = Part(
        kind,
        link.unit,
        link.ability,
        status=STATED,
        inputs=inputs,
        life=attack.life * share,
        asked=link.mana_in * sum(w * tapped_price_on(t, "use") for t, w in paid),
        uses=sum(w for _t, w in paid),
    )
    return qp.marked(part, qp.row(GIVEN_UP_HASTE_ROW if given else GIVEN_ONCE_ROW))


#: The step of "at the beginning of your second main phase", as the tree names it.
_AFTER_COMBAT = "PostCombatMain"


def _haste_by_a_trigger(
    link: BoostLink, card: dict, board: Board, kind: str
) -> Part | None:
    """Haste a trigger gives the card's own body: its arrival-turn attack, whole where
    its own arrival gives it (a mode of the two), and ``seldom`` where another creature
    of yours has to enter that same turn, after it and before the attack: nobody
    counted it, and one creature a turn is the rule. None (:data:`HASTE_AS_IT_DIED`)
    where it comes back by its own death."""
    if any(
        put.unit == link.unit and put.itself and put.own_death
        for put in card_enter_links(card)
    ):
        return Part(kind, link.unit, link.ability, word=HASTE_AS_IT_DIED)
    attack = _hasty_attack(link, card, board)
    if attack is None or not attack.life or link.held != TURN or link.gates:
        return None
    if link.event_row == "enters_creature":
        share = qp.step("seldom")
    elif link.delivery == "triggered:enters" and not link.event_row:
        share = 1.0
    else:
        return None
    part = Part(
        kind,
        link.unit,
        link.ability,
        status=STATED,
        inputs=((OWN_HASTE, attack.status),),
        life=attack.life * share,
    )
    return qp.marked(part, qp.row(GIVEN_ONCE_ROW))


def _attack_is_the_puts(link: BoostLink, card: dict) -> bool:
    """Whether the arrivals number reads the one attack of the creature ``link``'s line
    puts there for the turn: its haste is that attack, never counted beside it. Haste
    for all your creatures is the others' too, and stays."""
    return link.who != GROUP and any(
        put.unit == link.unit and stays_a_turn(put) for put in card_enter_links(card)
    )


def _haste_once(
    link: BoostLink, card: dict, board: Board, when: When | None
) -> list[tuple[int, float]] | None:
    """The hasty arrivals by own turn of an ability used once, or one that puts the
    creature into play itself for the turn; ``None`` where it does more than that."""
    if link.spends:
        # another permanent given up (a land), a price this reading does not charge
        return None
    did = set(link.unit_effects) - (_WITH_A_CARD if link.cast else frozenset())
    if (_ONLY_ONCE in link.unpriced or link.cast) and _counts_beside(link, card):
        did -= {"PutCounter", "VentureIntoDungeon"}
    puts = did & _PUTS_IN
    if puts and _attack_is_the_puts(link, card):
        return None
    if did - (_WAITS | _PUTS_IN | _GOES_AGAIN) or (puts and not did & _GOES_AGAIN):
        return None
    if set(link.gates) - _CHAPTER_GATES or (did & _GOES_AGAIN and not puts):
        return None
    turns = _profile(link, card, board, [], when)[0]
    if link.chapter:
        turns = weighed(chapter_rows(link, card, board), when)
    enters = replace(link, event_row="enters_creature", conditional=False, gates=())
    copied = _copied_kind(link, card)

    def there(turn: int) -> float:
        if copied:
            out = _own_creature(link, card)
            return having.chance(copied, 1, board, turn, out=out, itself=False) or 0.0
        if puts or _had_its_target(link, card):
            return 1.0
        came = event_uses(enters, board, turn, stacks=link.who == GROUP)[0]
        return came if link.who == GROUP else min(came, 1.0)

    return [(t, w * there(t)) for t, w in turns]


def _on_your_turn(link: BoostLink, board: Board) -> Callable[[int], float] | None:
    """By own turn, the share of what the link's line makes that it makes on your own
    turn: all of a spell's and of an ability's you use or that goes off then, the
    event's own of a trigger any turn can set off; ``None`` where neither is known."""
    if (
        link.delivery == "spell"
        or link.sorcery_speed
        or link.own_moment
        or (link.delivery == "triggered:phase" and link.event_own)
    ):
        return lambda _turn: 1.0
    if not link.event_row or not link.delivery.startswith("triggered"):
        return None

    def share(turn: int) -> float:
        own, after = event_uses(link, board, turn, stacks=True)
        return own / (own + after) if own + after else 0.0

    return share


@functools.cache
def _hasty_token_counts() -> Mapping[str, Any]:
    """The pinned count of the tokens a spell makes and gives haste
    (``data/hasty_tokens.json``)."""
    path = files("mtg_utils").joinpath("data/hasty_tokens.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _as_hasty_tokens(card: dict, turn: int) -> tuple[float, float]:
    """(how many of the tokens that ``card``, a spell, makes and gives haste attack on
    own turn ``turn``, how many of those are blocked): its own count, else that of the
    counted spells together."""
    held = _hasty_token_counts()
    oid = split_id(str(card.get("oracle_id") or ""))[0]
    cell = held["cards"].get(oid, held["any"])
    at = min(turn, len(cell["attack"])) - 1
    return cell["attack"][at], cell["blocked"][at]


def _first_attacks(
    card: dict,
    made: TokenBodyLink,
    board: Board,
    yours: Callable[[int], float],
    *,
    gains: bool = False,
) -> float:
    """What the tokens a line makes on your own turn (its share ``yours``) bring by
    attacking that very turn, in the opponent's life points: each as often as a creature
    of its size does on its first able turn, less those blocked. (One that must attack,
    CR 508.1d, reads the same: the attacks its player would not choose are blocked.)
    ``gains``: what they deal to anybody, as lifelink counts it (CR 702.15b), so the
    blocked ones' too, each as often as a creature printing haste of its size attacks
    on the turn it comes. The tokens a SPELL makes and gives haste attack, and are
    blocked, as often as such tokens were counted to be (:func:`_as_hasty_tokens`)."""
    from mtg_utils._analysis.links import token_counts

    first = bp.haste_arrival_input()["first"]["by_kind"]

    def attack(body: CreatureBody, turn: int) -> float:
        kind = bp.kind_of(body)
        rate = first.get(kind)
        if kind is None or rate is None or bp.HASTE in body.keywords:
            return 0.0
        if made.delivery == "spell":
            comes, blocked = _as_hasty_tokens(card, turn)
            return comes * (1 if gains else 1 - blocked) * (body.power or 0)
        if gains:
            return bp.arrival_cell(kind, turn)["read"]["attack"] * (body.power or 0)
        return rate["attack"] * (1 - rate["blocked"]) * (body.power or 0)

    def each(turn: int) -> float:
        bodies = token_counts.bodies_on(card, made, board, turn)
        return yours(turn) * sum(share * attack(body, turn) for body, share in bodies)

    return body_worth(card, made, board, each)


def _hasty_tokens(link: BoostLink, card: dict, board: Board) -> float:
    """What a static that gives your creatures, or a kind of them, haste brings by the
    tokens the card's own lines make before your attack: the one attack of the turn each
    is made on (CR 302.6, 702.10b), in the opponent's life points."""
    from mtg_utils._analysis.links import token_counts
    from mtg_utils._analysis.links.token_bodies import PRINTED, card_token_body_links

    return sum(
        _first_attacks(card, made, board, lambda _turn: 1.0)
        for made in card_token_body_links(card)
        if made.source == PRINTED
        and made.card == link.card
        and not (made.own_death or made.one_turn or made.cast_elsewhere or made.option)
        and token_counts.on_your_turn(made)
        and token_counts.is_named(card, made, link.narrowed)
    )


def made_haste(link: BoostLink, card: dict, board: Board, kind: str) -> Part | None:
    """The attack of the tokens a line of your own turn just made and gave haste, for
    the turn or for good (CR 302.6, 702.10b), in the opponent's life points: each token
    the count reads, on the turn it is made, attacks as often as a creature of its size
    does on its first able turn, less those blocked (row :data:`MADE_HASTE_ROW`; another
    keyword of the same turn, and the creatures beside the tokens where the line names
    every one of a kind, are not read: LOW). ``None`` where it gives none."""
    from mtg_utils._analysis.links.token_bodies import PRINTED, card_token_body_links

    made = [lk for lk in card_token_body_links(card) if lk.unit == link.unit]
    yours = _on_your_turn(link, board)
    kws = folded_keywords(link)
    if (
        bp.HASTE not in kws
        or link.held not in (TURN, LASTING)
        or link.power
        or link.toughness
        or len(made) != 1
        or not _names_the_made(link, made[0].kinds)
    ):
        return None
    if made[0].one_turn:
        # its body already attacks that once, of a printed token or a copy
        word = HASTE_BY_ITS_BODY if kws == {bp.HASTE} else ONE_TURN_WORD
        return Part(kind, link.unit, link.ability, word=word)
    if yours is None or made[0].source != PRINTED:
        return None
    life = _first_attacks(card, made[0], board, yours)
    if not life:
        return None
    here = "measured" if _measured(board) else "carried"
    part = Part(
        kind,
        link.unit,
        link.ability,
        inputs=((GIVEN_HASTE, here),),
        status=STATED,
        life=life,
    )
    return qp.quick(part, qp.row(MADE_HASTE_ROW))


def drinks_at_once(link: BoostLink, card: dict, board: Board) -> bool:
    """Whether ``link`` gives tokens its own line just made haste AND lifelink."""
    if "lifelink" not in folded_keywords(link):
        return False
    part = made_haste(link, card, board, "")
    return part is not None and part.life > 0


def made_lifelink(card: dict, board: Board) -> float:
    """The life that tokens a line made and gave haste AND lifelink gain you as they
    attack at once: what they deal, blocked or not (CR 702.15b; :func:`_first_attacks`;
    LOW for those no spell makes: ``errs.HASTY_TOKENS``)."""
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    return sum(
        _first_attacks(card, made, board, yours, gains=True)
        for link in card_boost_links(card)
        if drinks_at_once(link, card, board)
        for made in card_token_body_links(card)
        if made.unit == link.unit and (yours := _on_your_turn(link, board)) is not None
    )


def _names_the_made(link: BoostLink, kinds: tuple[str, ...]) -> bool:
    """Whether a grant reaches the tokens its own ability made before it: it names them,
    or every creature of yours, of a type they have."""
    if link.to_made:
        return True
    before = link.unit_effects
    group = link.who == GROUP and link.side == "yours" and "Token" in before
    return (
        group
        and before.index("Token") < before.index(link.verb)
        and all(one in {f"Subtype:{kind}" for kind in kinds} for one in link.narrowed)
    )


def haste_part(
    link: BoostLink, card: dict, board: Board, kind: str, when: When | None = None
) -> Part | None:
    """Haste given to your other creatures, by a static or for a mana or {T} cost
    alone (:func:`given_haste`), its uses' mana beside (a land's {T} is a mana too);
    once, or to a creature put into play for the turn (:func:`_haste_once`); bought by
    the card for itself (:func:`_bought_haste`); under a condition, on its counted
    chance or at the one condition value; ``None`` where nothing reads it (a stolen
    creature's, a payment of another kind)."""
    if (
        folded_keywords(link) == {bp.HASTE}
        and link.step == _AFTER_COMBAT
        and link.held in (TURN, NEXT_TURN)
    ):
        return Part(kind, link.unit, link.ability, word=HASTE_AFTER_COMBAT)
    if (
        folded_keywords(link) != {bp.HASTE}
        or link.side not in ("yours", "either")
        or link.back_face
        or (_ONLY_ONCE in link.unpriced and link.who != GROUP)
        or link.sets_base
    ):
        return None
    if link.conditional and link.held != STATIC:
        free = answered(link)
        whole = haste_part(free, card, board, kind, when)
        if whole is None:
            return None
        if (held := holding(link, card, board)) is not None:
            now = haste_part(free, card, board, kind, both(when, held))
            return on_its_turns(whole, now) if now else None
        return qp.quick(whole, qp.row(COUNT_IF_ROW)) if qp.admits(link) else None
    bought = link.use_kind == "mana" or (
        link.use_kind == "other_cost" and _gives_creatures(link, card)
    )
    if link.who == "self" and bought and link.held == TURN:
        return _bought_haste(link, card, board, kind)
    if link.acts_on == ITSELF and link.delivery.startswith("triggered"):
        return _haste_by_a_trigger(link, card, board, kind)
    if link.who not in ("one", "group") or link.conditional:
        return None
    beside = set(link.unit_effects) - {"GenericEffect"}
    land = "Land" in str(card.get("type_line") or "")
    if land and link.key_units > 1:
        beside -= _LANDS_OWN
    row, here = HASTE_ROW, "measured" if _measured(board) else "carried"
    if named := _as_it_enters(link):
        row = ENTERS_HASTE_ROW
    elif link.gates or link.other_cost or beside or not link.repeatable:
        once = _haste_once(link, card, board, when)
        if once is None:
            return None
        entry = boost_inputs()["mix"]["entry"]
        life = sum(n * _attack_life(entry[_turn_key(t)]) for t, n in once)
        used, row = tuple(once), GIVEN_ONCE_ROW
        inputs = ((GIVEN_ONCE, qp.QUICK), (HALF_POWER, STATED))
    if named or row == HASTE_ROW:
        life, used = given_haste(link, card, board, when)
        inputs = ((GIVEN_HASTE, here), (HALF_POWER, STATED))
        among = link.who == "group" and not link.others and _own_creature(link, card)
        lasts = link.held == STATIC and when is None
        if lasts and among and _counts_itself(link, card):
            # "Goblins you control have haste": the Goblin that says so, as it comes (a
            # haste for the turn may wait for a creature that has it)
            own, status = own_haste(link, card, board)
            life += own
            inputs += ((OWN_HASTE, status),) if own else ()
        if lasts and link.who == "group":
            life += _hasty_tokens(link, card, board)
    if not life:
        return None
    if link.own_use is not None and row != GIVEN_ONCE_ROW:
        read = sum(n for _on, n in used)
        after = taken_after(link, card, board, when, weighed_in=True)
        used = own_counts.level(link, used, after)
        life *= sum(n for _on, n in used) / read
    mana = link.mana_in + int(land)
    part = Part(
        kind,
        link.unit,
        link.ability,
        status=STATED,
        inputs=inputs,
        life=life,
        asked=mana * sum(n * tapped_price_on(on, "use") for on, n in used),
        # what a payment of the same line is charged by (``paid.bought``)
        uses=sum(n for _on, n in used),
    )
    return qp.marked(part, qp.row(row))


def _arrivals(
    link: BoostLink, card: dict, board: Board, when: When | None = None
) -> tuple[float, float]:
    """(worth, creatures reached): ``sum_u w(u) a s(u) g(u)``: each own
    turn the source is out (``w(u)``), your creature arrivals a turn
    (``Board.arrivals``), the narrowed kind's share (the average deck's,
    decision 77) and each arrival's counters on the average creature entering
    (``g``, the entry-weighted mix's :func:`average_gain`: a counter it enters with is
    held from its arrival, CR 614.1c)."""
    count = cast("int", link.count)
    gain = ((link.power or 0) * count, (link.toughness or 0) * count)
    cells, _word = _narrow_cells(link)
    worth = reached = 0.0
    rows = turn_weights(printed_value(card), board, stays_as(card))
    for turn, w in weighed(rows, when):
        key = _turn_key(turn)
        share, cell = 1.0, boost_inputs()["mix"]["entry"][key]
        if cells is not None:
            here = cells[key]
            if here is None:
                continue
            share, cell = _kind_share(link, here, board, turn), here["mix"]
        n = w * board.arrivals * share
        worth += n * average_gain(cell, turn, gain)
        reached += n
    return worth, reached


def _enters(link: BoostLink, rows: tuple[tuple[int, float], ...], card: dict) -> float:
    """The counters it enters with, at each arrival turn, for good."""
    body = card_body(card)
    count = cast("int", link.count)
    d = ((link.power or 0) * count, (link.toughness or 0) * count)
    if link.keywords:
        # a keyword counter it enters with (CR 122.1b): its keyword's stock
        return sum(share * _own_step(body, a, d, link, stock=True) for a, share in rows)
    return sum(share * stock_gain(body, a, 0, 1, d) for a, share in rows)


def _vehicles_crewed(board: Board, turn: int) -> float:
    """The Vehicles of yours that are creatures on own turn ``turn``: how many the
    average deck of the board has (``how_many``: counted), on the turns an able creature
    attacks (``Board.attack_rate``). LOW for a deck built of them."""
    held = how_many.levels(_VEHICLES, board, turn, out=False, itself=False) or ()
    return board.attack_rate * sum(n * share for n, share in held)


#: The cards whose makers are being read at all their uses (:func:`_at_all_its_uses`).
_FOLLOWED: ContextVar[frozenset[str]] = ContextVar("_FOLLOWED", default=frozenset())


def _at_all_its_uses(
    link: BoostLink,
    card: dict,
    board: Board,
    turn: int,
    made: TokenBodyLink,
    count: float,
) -> float:
    """How many tokens of ``made`` stand beside the card as ``link`` asks, with those
    that what the card's other lines pay sets off (a Food her own forage takes makes
    Camellia's Squirrel, before the counters are placed); ``count``, those without them,
    where nothing of the card feeds the maker, and where what a payment buys is asked
    for the maker's own sake: that loop is followed once (ruling G756)."""
    from mtg_utils._analysis.links import token_counts

    asked = _FOLLOWED.get()
    name = str(card.get("oracle_id") or "")
    if not getattr(made.rate_event, "fed", False) or made.counts or name in asked:
        return count
    token = _FOLLOWED.set(asked | {name})
    try:
        return token_counts.alive_on(
            card,
            made,
            board,
            turn,
            same=token_counts.moment(made) <= token_counts.moment(link),
            came=token_counts.came_on(link, turn),
            waits=token_counts.waits(link, board),
        )
    finally:
        _FOLLOWED.reset(token)


def _with_its_own(
    link: BoostLink,
    card: dict,
    board: Board,
    turn: int,
    others: tuple[float, Mapping[str, Any]],
) -> tuple[float, Mapping[str, Any]]:
    """``others`` (the creatures a group reaches, their mix) with the creature tokens
    beside them that the card's own lines have made and its narrowing names, each at its
    own size (``token_counts.own_tokens``): no count of the average deck's creatures
    holds them. An attacking one at the board's attack share, whole where it goes as the
    turn ends."""
    from mtg_utils._analysis.links import token_counts

    n, cell = others
    if link.side == "theirs" or link.back_face or (link.cast and link.graveyard):
        return others
    own = token_counts.own_tokens(
        card,
        link.narrowed,
        board,
        turn,
        at=token_counts.moment(link),
        unit=link.unit if _made_before(link) else "",
        face=link.card,
        came=token_counts.came_on(link, turn),
        waits=token_counts.waits(link, board),
        with_the_card=token_counts.comes_alone(card, link),
    )
    came = token_counts.came_on(link, turn)
    held: list[tuple[CreatureBody, float]] = []
    for made, count in own:
        if made.unit == link.unit and not _made_before(link):
            continue
        if made.unit != link.unit:
            count = _at_all_its_uses(link, card, board, turn, made, count)  # noqa: PLW2901
        attacks = _ATTACKING in link.narrowed and not made.one_turn
        many = count * (board.attack_rate if attacks else 1)
        bodies = token_counts.bodies_on(card, made, board, turn)
        held += [(body, many * share) for body, share in bodies]
    attacks = board.attack_rate if _ATTACKING in link.narrowed else 1
    for made, count in its_own_kind_out(link, card, board, turn, came):
        held.append((made.body, count * attacks))
    more = sum(many for _body, many in held)
    if not more:
        return others
    whole = n + more
    mix: dict[str, Any] = {
        fly: {key: share * n / whole for key, share in cell[fly].items()}
        for fly in (_FLYING, _NEITHER)
    }
    mix |= {k: v * n / whole for k, v in cell.items() if k not in mix}
    for body, many in held:
        share = many / whole
        if None in (body.power, body.toughness):
            mix["unread"] += share
        elif body.reach and not body.flying:
            mix[_REACH] += share
        else:
            sizes = mix[_FLYING if body.flying else _NEITHER]
            size = max(0, (body.power or 0) + (body.toughness or 0))
            key = next(k for k in reversed(sizes) if _size_of(k) <= size)
            sizes[key] += share
    return whole, mix


def _follows_its_spell(board: Board, came: int) -> float:
    """Of a permanent's casts on own turn ``came``, the share made from exile after its
    card's Adventure (CR 716.3d), as the card's own copies were cast
    (``own_casts.OwnCasts.later``); 0 on a board that reads no card's own casts."""
    later = getattr(board.arrival, "later", ())
    if not (came < len(later) and later[came]):
        return 0.0
    return later[came] / cast("OwnCasts", board.arrival).arrivals[came]


def _of_its_spell(
    link: BoostLink, card: dict, board: Board
) -> list[tuple[TokenBodyLink, Callable[[int], float]]]:
    """The creature tokens the group ``link`` names that the Adventure of its card
    makes, each with how many one cast of it on an own turn makes: a fixed number, or
    the X paid for that half; any other number is left out (LOW)."""
    from mtg_utils._analysis.links import token_counts
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    if not any(getattr(board.arrival, "later", ())) or link.side == "theirs":
        return []
    bare = next((t.oracle_id for t in trees_for(dict(card)) if t.name == link.card), "")
    costs = {r["name"]: r.get("mana_cost") or {} for r in phase_records_for(bare)}
    # (the type you choose is one of these tokens')
    wanted = [token for token in link.narrowed if token not in _CHOSEN]
    found: list[tuple[TokenBodyLink, Callable[[int], float]]] = []
    for made in card_token_body_links({**card, "oracle_id": bare}):
        if made.card == link.card or made.delivery != "spell" or made.option:
            continue
        if not token_counts.is_named(card, made, wanted):
            continue
        shards: list[str] = list(costs.get(made.card, {}).get("shards") or ())
        symbols = shards.count("X")
        other = costs.get(made.card, {}).get("generic", 0) + len(shards) - symbols
        if made.count:
            found.append((made, lambda _on, n=made.count: float(n)))
        elif made.counts == how_many.PAID_X and symbols:
            paid = functools.partial(how_many.x_paid, other, symbols, board)
            found.append((made, lambda on, x=paid: sum(n * p for n, p in x(on))))
    return found


def its_own_kind_out(
    link: BoostLink, card: dict, board: Board, turn: int, came: int | None = None
) -> tuple[tuple[TokenBodyLink, float], ...]:
    """The creature tokens of the group ``link`` that its card's Adventure has made and
    that stand on own turn ``turn`` beside each copy out then (those that ``came`` on
    one turn, where given): made on the turn before the permanent followed it (HIGH
    where the permanent waits for its own mana), each staying as a made token does."""
    from mtg_utils._analysis.links.token_counts import _copies

    if not (named := _of_its_spell(link, card, board)):
        return ()
    copies, on = _copies(card, board, came), bp.read_on(board)
    beside = {
        first - 1: _follows_its_spell(board, first) * turns.get(turn, 0.0)
        for first, turns in copies.rows.items()
        if first > 1 and came in (None, first)
    }
    out = copies.out(turn)
    alive = {
        spell: weight * _stays(spell, on, "creature", None).get(turn, 0.0) / out
        for spell, weight in beside.items()
        if weight
    }
    return tuple(
        (made, sum(many(spell) * share for spell, share in alive.items()))
        for made, many in named
    )


def _on_its_spells(
    link: BoostLink, card: dict, board: Board, profile: Rows, value: float
) -> float:
    """What a static adds to the creature tokens its card's Adventure made
    (:func:`its_own_kind_out`) over its turns out ``profile``, beside ``value``, what it
    gives the average deck's creatures: where you choose the type, in place of what
    those casts that follow the Adventure would have of ``value``, if it is more."""
    kept = replace(
        link,
        narrowed=(),
        keywords=tuple(sorted(folded_keywords(link) - {bp.HASTE})),
    )
    gives = sum(
        w * many * _on_body(kept, made.body, turn, stocks=False)
        for turn, w in profile
        for made, many in its_own_kind_out(link, card, board, turn)
        if made.body.power is not None and not bp.unread(made.body)
    )
    if not gives or not set(_CHOSEN).intersection(link.narrowed):
        return gives
    came = arrival_rows(card, board)
    followed = sum(q * _follows_its_spell(board, round(t)) for t, q in came)
    return max(0.0, gives - value * followed / sum(q for _t, q in came))


def _made_before(link: BoostLink) -> bool:
    """Whether the ability of a boost makes a token before it boosts."""
    if link.token:
        return link.to_made
    did = link.unit_effects
    made = [did.index(one) for one in ("Token", "CopyTokenOf") if one in did]
    return bool(made) and link.verb in did and min(made) < did.index(link.verb)


def group_reach(
    link: BoostLink, card: dict, board: Board, turn: int, *, own: bool = True
) -> tuple[float, Mapping[str, Any]]:
    """The creatures of yours a group link names at the end of own turn ``turn``, and
    their mix: the card and the average deck's (:func:`_beside_it`), and the tokens the
    card's own lines make (:func:`_with_its_own`; not with ``own`` false, for a static:
    :func:`_own_tokens` reads them on their own stay); as many as the card's own player
    had, tokens and all, where that was counted (``own_deck``)."""
    from mtg_utils._analysis.links import own_deck

    others = _with_the_turned(link, card, board, turn)
    if not own:
        return others
    reached, cell = _with_its_own(link, card, board, turn, others)
    counted = own_deck.levels(_AND.join(link.narrowed), card, board, turn)
    return (sum(n * share for n, share in counted) if counted else reached), cell


def _with_the_turned(
    link: BoostLink, card: dict, board: Board, turn: int
) -> tuple[float, Mapping[str, Any]]:
    """The creatures a group reaches (:func:`_beside_it`), and those of your others the
    card's own lines have turned into its kind for good (``token_counts.turned_into``),
    each an average creature of yours."""
    from mtg_utils._analysis.links import token_counts

    n, cell = _beside_it(link, card, board, turn)
    if link.side == "theirs" or link.cast or not link.narrowed:
        return n, cell
    at = token_counts.Moment.END if link.held == STATIC else token_counts.moment(link)
    turned = token_counts.turned_into(card, link.narrowed, board, turn, at=at)
    if not turned:
        return n, cell
    average = boost_inputs()["mix"]["board"][_turn_key(turn)]
    whole = n + turned

    def both(had: float, more: float) -> float:
        return (had * n + more * turned) / whole

    mix: dict[str, Any] = {
        fly: {k: both(cell[fly].get(k, 0.0), v) for k, v in average[fly].items()}
        for fly in (_FLYING, _NEITHER)
    }
    mix |= {k: both(cell[k], average[k]) for k in (_REACH, "unread")}
    return whole, mix


def _beside_it(
    link: BoostLink, card: dict, board: Board, turn: int
) -> tuple[float, Mapping[str, Any]]:
    """(creatures reached, their mix cell) at the end of own turn ``turn`` for
    each creature of yours a group link names: ``E[N | N >= 1]`` for a creature's
    own ability (it is among them), ``E[N - 1 | N >= 1]`` where it says "other",
    ``P(N >= 1) E[N | N >= 1]`` otherwise, of which "each other creature" beside its
    ability's target leaves that one out (:func:`_beside_its_target`); the
    entry-weighted mix; a narrowed
    group (a type, colourless, tokens, a printed narrowing) times its share, its
    own mix (the average deck's share, the owner's decision 77). A creature's
    own ability whose narrowing names itself (:func:`_counts_itself`): itself whole and
    the others beside it, ``1 + E[N - 1 | N >= 1] s``; one it does not name:
    ``E[N - 1 | N >= 1] s``.
    A creature that died is among them no more ("other" read for it).
    A turn the cell is thin on (at or before ``thin_zero_through``) reads 0."""
    key = _turn_key(turn)
    count = _count(board, turn)
    if link.vehicles:
        # its other arm: your Vehicles, creatures on the turns they are crewed
        n, cell = _beside_it(replace(link, vehicles=False), card, board, turn)
        return n + _vehicles_crewed(board, turn), cell
    # as its own card dies it is none of them (CR 109.2)
    others_only = link.others or link.own_death
    if _own_creature(link, card):
        n = count["e_others_given_1" if others_only else "e_n_given_1"]
    else:
        apart = _beside_its_target(link, card)
        n = (
            count["p_at_least_1"]
            * count["e_others_given_1" if apart else "e_n_given_1"]
        )
    if attackers_read(link):
        beside = link.others and _own_creature(link, card)
        n = min(n if beside else count["e_n_given_1"], having.attackers(turn) - beside)
    cell = boost_inputs()["mix"]["entry"][key]
    cells, _word = _narrow_cells(link)
    if cells is None:
        return n, cell
    here = cells[key]
    if here is None:
        return 0.0, cell
    share = _kind_share(link, here, board, turn)
    own = _own_creature(link, card)
    itself = _counts_itself(link, card) if own and not others_only else None
    if itself is None:
        return n * share, here["mix"]
    others = count["e_others_given_1"] * share
    return (others + 1 if itself else others), here["mix"]


def _beside_its_target(link: BoostLink, card: dict) -> bool:
    """Whether "each other creature you control" is other than the one creature the same
    ability puts its own boost on ("a counter on target creature you control ... also a
    counter on each other creature you control"): that one has it already."""
    return link.others and any(
        lk.unit == link.unit and lk.who == "one" and lk.side in ("yours", "either")
        for lk in card_boost_links(card)
    )


def _kind_share(
    link: BoostLink, cell: Mapping[str, Any], board: Board, turn: int
) -> float:
    """A narrowed group's share of your creatures on own turn ``turn``
    (:func:`having.group_share`)."""
    kind = _AND.join(t for t in link.narrowed if t != _ATTACKING)
    if link.line_kind:
        return having.line_part(kind, link.line_kind, cell["share"], turn, board)
    return having.group_share(kind, cell["share"], turn, board)


def _is_one(tokens: tuple[str, ...], link: BoostLink, card: dict) -> bool:
    """Whether the card is a creature of yours that its own text names (CR 611.3a)."""
    return _own_creature(link, card) and (not tokens or is_named(tokens, link, card))


def is_named(tokens: tuple[str, ...], link: BoostLink, card: dict) -> bool:
    """Whether the link's own face is of the kind ``tokens`` name."""
    tree = next((t for t in trees_for(dict(card)) if t.name == link.card), None)
    if tree is None:
        return False
    colours = _face_colours(card, tree.name)
    return bool(card_meets_narrowing(tree, tokens, colours, types=True))


def pick_kind(link: BoostLink) -> str:
    """The kind of the one creature a link narrows its pick to, where a file holds
    its share of your creatures (``having``); ``""`` for any other pick."""
    kind = _AND.join(link.narrowed)
    one = link.who == "one" and bool(kind)
    return kind if one and having.creature_share(kind, 1) is not None else ""


#: A pick no count answers, read at the one condition value (row :data:`PART_ROW`):
#: "target tapped creature you control", "a creature that crewed it this turn".
_ONE_THERE = frozenset({("Tapped",), ("CrewedThisTurn",)})
#: What :mod:`how_many` calls the Vehicles you have.
_VEHICLES = f"{how_many.PERMANENT}Subtype:Vehicle"
#: The one creature that attacks (CR 506.5).
_ALONE = ("AttackingAlone",)


def loose_pick(
    link: BoostLink, card: dict, board: Board
) -> tuple[BoostLink, When | None, str] | None:
    """A pick narrowed by a STATE, as (the link without it, the chance by turn that
    one is there, its row): an attacking creature on an attack trigger is there
    (G256: read as 1), one with lesser power than the source's own by the counted
    attackers beside it (:func:`having.beside`), at any other time on the board's
    attack share; with a +1/+1 counter on it, the chance one of your creatures
    has one, each at the board's stated share (``Board.with_counter``, as a kill
    narrowed so reads it); modified, by no file: the row's one condition value.
    ``None`` for any other."""
    if link.who != "one":
        return None
    if link.narrowed == _HAS_COUNTER:
        out = _own_creature(link, card) and not link.own_death

        def one_has(turn: int) -> float:
            return 1 - board.none_named("yours", board.with_counter, out=out, turn=turn)

        return replace(link, narrowed=()), one_has, HAS_COUNTER_ROW
    if link.narrowed == _ALONE:
        # "that's attacking alone": the counted turns on which one creature attacks
        return replace(link, narrowed=()), having.attacks_alone, ATTACK_PICK_ROW
    if link.narrowed in _STATES:
        return replace(link, narrowed=()), None, STATE_ROW
    if link.narrowed in _NOT_THAT_ONE:
        # "other than enchanted creature", "other than that creature": another of yours
        def second(turn: int) -> float:
            return _count(board, turn)["p_others_given_1"]

        easy = replace(link, narrowed=(), others=True)
        return easy, None if _own_creature(link, card) else second, ANOTHER_ROW
    if (arm := _one_arm(link.narrowed)) is not None:
        return replace(link, narrowed=(arm,)), None, ONE_ARM_ROW
    kinds = len(link.narrowed) == 1 and link.narrowed[0].startswith("Subtype:")
    if link.narrowed in _ONE_THERE or (kinds and not pick_kind(link)):
        return replace(link, narrowed=()), None, PART_ROW
    if _ATTACKING not in link.narrowed:
        return None
    rest = tuple(t for t in link.narrowed if t not in (_ATTACKING, _GROUNDED))
    if link.delivery != _ON_ATTACK:
        easy = replace(link, narrowed=rest)
        return easy, lambda _turn: board.attack_rate, ATTACK_PICK_ROW
    if rest != (_LESSER,):
        if rest or not link.others:
            return replace(link, narrowed=rest), None, ATTACK_PICK_ROW
        # "another target attacking creature": one that attacks beside it
        alone = replace(link, narrowed=(), others=False)
        there = cast("When", lambda t: having.beside(having.CREATURE, t))
        return alone, there, ATTACK_PICK_ROW
    kind = f"{_AT_MOST}{(card_body(card).power or 0) - 1}"
    if having.beside(kind, 1) is None:
        return None
    there = cast("When", lambda turn: having.beside(kind, turn))
    return replace(link, narrowed=()), there, ATTACK_PICK_ROW


def _one_arm(tokens: tuple[str, ...]) -> str | None:
    """Of a pick among two kinds ("target Mount or Vehicle"), the one arm that is a kind
    of creature a file counts, where the other arm names no such kind."""
    kind = tokens[0] if len(tokens) == 1 else ""
    if not kind.startswith("Either:") or having.creature_share(kind, 1) is not None:
        return None
    arms = kind.removeprefix("Either:").split("|")
    known = [a for a in arms if having.creature_share(a, 1) is not None]
    return known[0] if len(known) == 1 else None


def _new_kinds(tokens: tuple[str, ...]) -> tuple[str, ...]:
    """The creature types of "each Frog, Rabbit, Raccoon, or Squirrel you control that
    entered this turn", each one's entering counted (``turn_counts``); else ``()``."""
    if len(tokens) != len(_NEW) + 1 or tokens[1:] != _NEW:
        return ()
    names = tokens[0].removeprefix(having.EITHER).split("|")
    arms = tuple(f"Subtype:{name.removeprefix('Subtype:')}" for name in names)
    counted = having.turn_counts()["enters"]
    return arms if all(arm in counted for arm in arms) else ()


#: Creatures of yours that are face down (CR 708.2): no file counts them.
FACE_DOWN = ("FaceDown",)
FACE_DOWN_ROW = "R2B.step.o4"


def _tapped_ones(link: BoostLink, turn: int) -> float:
    """How many of your creatures ``link`` finds tapped on own turn ``turn``: the
    attackers of the attack that sets it off, that one among them; for any other line
    the turn's, the turns with no attack counted."""
    if link.delivery == _ON_ATTACK:
        return having.tapped_by_your_attack(turn, itself=True)
    return having.attackers_a_turn(turn)


def _state_share(link: BoostLink, card: dict, board: Board) -> When | None:
    """The share of your creatures, by turn, in a state a count answers: ENCHANTED or
    EQUIPPED (one of them wears the Aura, or the Equipment, you have out: that kind's
    own count, :func:`having.chance`) or ENTERED THIS TURN (the creatures counted as
    entering on your own turn); ``None`` for any other state, and on a card whose other
    ability makes the attachment itself (the average deck's count is not its own; one
    that moves an attachment already out makes none: Kemba, Kha Enduring)."""
    tokens, out = link.narrowed, _own_creature(link, card)
    worn = _WORN.get(tokens, "")
    makes = any(
        one.held == ATTACHED and one.verb != _ATTACH_VERB and one.unit != link.unit
        for one in card_boost_links(card)
    )
    # an Equipment it makes is equipped by its own cost: when, no count says; but where
    # the card's own trigger puts it on for nothing each turn, one creature wears it
    carried = any(
        one.verb == _ATTACH_VERB
        and one.moves == "another"
        and one.repeatable
        and one.delivery.startswith("triggered")
        for one in card_boost_links(card)
    )
    brings = makes and (worn == _WORN_AURA or carried)
    makes = makes and not brings
    news = _new_kinds(tokens)
    if tokens == _OF_THE_COLOUR:
        return lambda _turn: 1 / qp.factor(qp.row(COLOUR_ROW))
    if tokens == FACE_DOWN:
        stepped = qp.step(qp.row(FACE_DOWN_ROW)["things"][FACE_DOWN[0]])
        return lambda _turn: stepped
    if tokens not in (_NEW, _TAPPED_ONES) and not news and (not worn or makes):
        return None

    def share(turn: int) -> float:
        n = _count(board, turn)["e_n_given_1"]
        if tokens == _TAPPED_ONES:
            return min(1.0, _tapped_ones(link, turn) / n)
        if news:
            rows = [having.turn_counts()["enters"][arm]["own"]["mean"] for arm in news]
            return min(1.0, sum(r[min(turn, len(r)) - 1] for r in rows) / n)
        if brings:
            # beside the average deck's own, the one the card itself brings (HIGH:
            # it goes with its creature)
            others = having.chance(worn, 1, board, turn, out=out, itself=False) or 0.0
            return min(1.0, (1 + others) / n)
        if tokens == _NEW:
            mean = having.turn_counts()["enters"][having.CREATURE]["own"]["mean"]
            return min(1.0, mean[min(turn, len(mean)) - 1] / n)
        return (having.chance(worn, 1, board, turn, out=out, itself=False) or 0.0) / n

    return share


#: Narrowings no count answers, near enough the one condition value to be read so: a
#: toughness under a count, the creatures that convoked it, those of its own name.
_ABOUT_MOST = frozenset({"Toughness:LE:counted", "ConvokedSource", "Named"})


#: "Each creature you control that you've put one or more +1/+1 counters on this turn".
PUT_THIS_TURN = "CountersPutOnThisTurn:GE:1:P1P1"


def _puts_on_itself(card: dict) -> Callable[[Board, int], float] | None:
    """How often on an own turn the card's own triggers put a +1/+1 counter on the card
    itself, once a turn at most; ``None`` where a file counts none of them. The counters
    your other cards put on a creature that turn are not in it (LOW)."""
    events = [
        one.rate_event
        for one in card_boost_links(card)
        if one.verb == "PutCounter"
        and one.counter == "P1P1"
        and one.acts_on == ITSELF
        and isinstance(one.rate_event, how_often.Event)
        and not one.conditional
    ]
    if not events:
        return None
    return lambda board, turn: min(
        1.0, sum(how_often.on_turn(event, board, turn)[0] for event in events)
    )


def _token_share(token: str, link: BoostLink, card: dict, board: Board) -> When | None:
    """The share of your creatures one narrowing token names, by turn: counted by a
    file, stated by the board, else the one condition value where that is near enough
    (:data:`_ABOUT_MOST`); ``None`` where nothing says."""
    out = _own_creature(link, card)

    def each(turn: int) -> float:
        return max(1.0, _count(board, turn)["e_n_given_1"])

    def tapped(turn: int) -> float:
        return min(1.0, _tapped_ones(link, turn) / each(turn))

    def worn(kind: str, turn: int) -> float:
        there = having.chance(kind, 1, board, turn, out=out, itself=False)
        return (there or 0.0) / each(turn)

    if token in _ABOUT_MOST:
        return lambda _turn: qp.factor(qp.row(PART_ROW))
    if token == _HAS_COUNTER[0]:
        return lambda _turn: board.with_counter
    if token == PUT_THIS_TURN:
        puts = _puts_on_itself(card)
        return None if puts is None else lambda t: puts(board, t) / each(t)
    if token == "Tapped":
        return tapped
    if token == "Untapped":
        return lambda turn: 1 - tapped(turn)
    if token == _CHOSEN[0] and _measured(board):
        return having.chosen_share
    if (kind := _WORN.get((token,))) is not None:
        # an attachment the card makes is worn at a turn no count gives
        makes = any(
            one.held == ATTACHED and one.verb != _ATTACH_VERB and one.unit != link.unit
            for one in card_boost_links(card)
        )
        return None if makes else lambda turn: worn(kind, turn)
    if token == "Modified":
        # a counter, an Aura or an Equipment (CR 700.9)
        return lambda turn: min(
            1.0, board.with_counter + sum(worn(k, turn) for k in _WORN.values())
        )
    if having.creature_share(token, 1) is not None:
        return lambda turn: having.group_share(
            token, having.creature_share(token, turn) or 0.0, turn, board
        )
    return None


def one_there(kind: str, link: BoostLink, card: dict, board: Board) -> When | None:
    """The chance by turn that another of your creatures is of the creature type
    ``kind``, or wears an Aura or an Equipment ("enchanted or equipped"); ``None``
    where no file holds it."""
    worn = tuple(_WORN.values()) if kind == "HasAnyAttachmentOf" else ()
    if not worn and (
        not having.is_creature_type(kind)
        or kind in how_many.board_counts()["permanents"]
    ):
        return None
    out = _own_creature(link, card)

    def there(turn: int) -> float:
        each = (
            having.chance(k, 1, board, turn, out=out, itself=False)
            for k in worn or (kind,)
        )
        return min(1.0, sum(chance or 0.0 for chance in each))

    known = having.chance((worn or (kind,))[0], 1, board, 1, out=out, itself=False)
    return None if known is None else there


def share_there(link: BoostLink, card: dict, board: Board) -> When | None:
    """The share of your creatures, by turn, a group's narrowing reaches where no
    measured cell holds it (row :data:`PART_ROW`): each token's own share
    (:func:`_token_share`) times the others'; ``None`` where one is unread."""
    each = [_token_share(token, link, card, board) for token in link.narrowed]
    if not each or any(share is None for share in each):
        return None
    read = cast("list[When]", each)
    return lambda turn: math.prod(share(turn) for share in read)


def _part_of_them(
    link: BoostLink, card: dict, board: Board, kind: str, when: When | None
) -> Part | None:
    """A narrowed group's reading at :func:`share_there`; what gains nothing without
    its narrowing gains nothing with it; ``None`` where nothing reads it."""
    plain = replace(link, narrowed=())
    whole_group = link_boosted(plain, card, board, when)
    if whole_group.word == NO_GAIN:
        return whole_group
    if (share := share_there(link, card, board)) is None:
        return None
    if folded_keywords(link) == {bp.HASTE}:
        read = haste_part(plain, card, board, kind, both(when, share))
    else:
        read = link_boosted(plain, card, board, both(when, share))
    if read is None or not (read.value or read.life):
        return None
    return qp.marked(read, qp.row(PART_ROW))


def _after_the_other_arm(link: BoostLink) -> bool:
    """A placement by one arm of a repeated ability's "if ... otherwise", which its
    other arm opens: "If this creature is suspected, put a +1/+1 counter on it.
    Otherwise, suspect it"."""
    return (
        link.delivery == "activated"
        and link.repeatable
        and link.condition == "SourceMatchesFilter"
        and any(arm.kind == "otherwise" for arm in link.branch)
    )


def _after_its_own_line(
    link: BoostLink, card: dict, board: Board, when: When | None
) -> Part | None:
    """A placement that waits for what its own line has just done
    (``BoostLink.line_asks``), at the chance of that: the creature of yours the line
    takes is there, a third time in a turn, every use."""
    held = holding(replace(link, asks=link.line_asks), card, board)
    if held is None:
        return None
    free = answered(link)
    if free.delivery == _ON_ATTACK and free.narrowed == free.watch_narrowed:
        # "whenever one or more Faeries you control attack, … target Faerie": one of
        # the kind is there, for its attack set the line off
        free = replace(free, narrowed=())
    read = link_boosted(free, card, board, both(when, held))
    if read.word or not read.value:
        return None
    return qp.marked(read, qp.row(rare_conditions.OWN_LINE_ROW))


def _used_before(link: BoostLink, card: dict, board: Board) -> When:
    """The share of the card's turns out on which the ability has been used on an
    earlier one: its uses before that turn, a copy that came, at most one."""
    uses, _once = _profile(link, card, board, [])
    came = sum(share for _turn, share in arrival_rows(card, board))
    return lambda turn: min(1.0, sum(q for t, q in uses if t < turn) / came)


def _first_in_the_use(link: BoostLink, lk: BoostLink) -> bool:
    """Whether ``lk``'s counters are laid by the very use that then doubles them."""
    return (lk.unit, lk.ability) == (link.unit, link.ability)


def _on_each(link: BoostLink) -> bool:
    """Whether a doubling doubles "on each creature you control" (Bristly Bill)."""
    chosen = link.targeted or link.narrowed or link.acts_on != link.instruction
    return link.who == "one" and not chosen


def _most_laid(board: Board) -> int:
    """The most +1/+1 counters a doubling counts on one creature: as many as a player
    has life at the start, since no hit takes more (CR 104.3b; our own decision, as
    ``body_presence.step_at`` caps its power). Without it the sizes one body is walked
    through double with every use, without end."""
    return bp.starting_life(board.name)


def counters_there(link: BoostLink, card: dict, board: Board) -> dict[int, float]:
    """The +1/+1 counters on what ``link`` doubles (CR 701.10e) as it is used on each
    own turn: what the same use lays first, what the card's other lines laid on it
    before, what it came with (``BoostLink.came_with``; the card's own "enters with"),
    each earlier doubling of the same permanent counted. STATED, and it errs both ways:
    every counter the card's lines laid is taken to be on the ONE creature that is
    doubled, which is there a turn later as a creature that came the turn before is
    (HIGH), and what other cards laid is unread (LOW). At most :func:`_most_laid`."""
    itself, each = link.who == "self", _on_each(link)
    began = float(link.came_with)
    if itself or each:
        began = float(stated_amount(having.OWN_COUNTERS, card))
    at = gates.unit_of(card, link)
    buried = at is not None and works_only_from_graveyard(at[0].units[at[1]])
    stays = "" if buried else stays_as(card)
    copies = arrival_profiles(printed_value(card), board, stays)
    if link.came_with:
        # each use takes a fresh one, as it was made: no use before it touched it
        return {turn: began for _came, rows in copies for turn, _w in rows}
    first, laid = 0.0, {}
    for lk in card_boost_links(card):
        if (lk.held, lk.counter, lk.amount) != (COUNTER, "P1P1", "fixed"):
            continue
        if lk.enters_with or (not each and (lk.who == "self") != itself):
            continue
        if _first_in_the_use(link, lk):
            first += cast("int", lk.count)
            continue
        for turn, n in _uses_on(lk, card, board).items():
            laid[turn] = laid.get(turn, 0.0) + n * cast("int", lk.count)
    # an ability paid for, or an attack, comes on a later turn than the card itself
    waits = link.delivery in ("activated", _ON_ATTACK) and not buried
    out: dict[int, float] = {}
    able: dict[int, float] = {}
    for came, rows in copies:
        for turn, w in rows:
            out[turn] = out.get(turn, 0.0) + w
            if turn > came or not waits:
                able[turn] = able.get(turn, 0.0) + w
    uses, most = _uses_on(link, card, board), _most_laid(board)
    met = _left_by_its_condition(link, card, board) if link.conditional else None
    there: dict[int, float] = {}
    for came, rows in copies:
        held = began
        for turn, w in rows:
            if turn > came and not itself:
                # the creature that holds them is there a turn later as others are
                held *= _stays(turn - 1, board, "creature", None).get(turn, 0.0)
            held += laid.get(turn, 0.0) / out[turn] if out[turn] else 0.0
            if waits and turn == came:
                continue
            there[turn] = there.get(turn, 0.0) + w * (held + first)
            # (a use that comes once a copy finds none of its own before it)
            again = able[turn] if link.repeatable else 0.0
            used = uses.get(turn, 0.0) / again if again else 0.0
            more_each = (link.factor - 1) * (1.0 if met is None else met(turn))
            for share in (*(1.0 for _ in range(math.floor(used))), used % 1):
                held = min(most, held + share * (first + (held + first) * more_each))
    # never under one: nobody doubles nothing; of each creature a second one's too,
    # where the average board has one that holds a counter
    least = 1.0
    if each:
        least += (creatures_reached(1 + 1, board) - 1.0) * board.with_counter
    return {t: max(least, n / able[t]) for t, n in there.items() if able[t]}


def _doubled(link: BoostLink, card: dict, board: Board, when: When | None) -> Part:
    """What a doubling of +1/+1 counters adds: as many as are there on each own turn
    (:func:`counters_there`), between the two whole numbers around them; on its own body
    in the ONE walk of what it has already, up to :func:`_most_laid` (two uses in one
    turn each add what was there before both: LOW)."""
    by_turn = counters_there(link, card, board)
    began, most = stated_amount(having.OWN_COUNTERS, card), _most_laid(board)

    def many(turn: int, on: int | None) -> tuple[tuple[int, float], ...]:
        n = max(1.0, by_turn.get(turn, 1.0) if on is None else float(began + on))
        n *= link.factor - 1
        if on is not None:
            n = min(n, float(max(0, most - began - on)))
        return (int(n), 1 - n % 1), (int(n) + 1, n % 1)

    one = replace(link, amount="fixed", count=1, power=1, toughness=1)
    if link.who == "self":
        return link_boosted(one, card, board, when, many)
    levels: dict[int, dict[int, float]] = {}
    for turn in by_turn:
        for n, share in many(turn, None):
            if share:
                levels.setdefault(n, {})[turn] = share
    sized = [
        link_boosted(
            replace(one, count=n),
            card,
            board,
            both(when, lambda turn, on=on: on.get(turn, 0.0)),
        )
        for n, on in sorted(levels.items())
    ]
    return levels_joined(link, _kind_of_link(link, card), sized)


def before_its_other_arm(unit: str, card: dict, board: Board) -> When | None:
    """The share of the uses of the ability ``unit`` that are the first of its two arms,
    where the second is a placement the first opens (:func:`_after_the_other_arm`): what
    the uses before leave of each turn. ``None`` for any other ability."""
    for link in card_boost_links(card):
        if link.unit == unit and _after_the_other_arm(link):
            free = own_counts.on(card, answered(link), board)
            used = _used_before(free, card, board)
            return lambda turn, used=used: 1 - used(turn)
    return None


def token_stay(
    turn: int, board: Board, *, one_turn: bool
) -> tuple[tuple[int, float], ...]:
    """The own turns a token made on own turn ``turn`` is out."""
    on = bp.read_on(board)
    if turn >= len(on.reaches) or not on.reaches[turn]:
        return ()
    if one_turn:
        # its one attack and no block: your own half of a round, as a boost held a turn
        return (
            (turn, float(ability_boost_rates()["read"]["half_round"][TURN]["own"])),
        )
    return from_turn(turn, on, "creature", 0, None, 1 / on.reaches[turn])


def _own_tokens(
    link: BoostLink, card: dict, board: Board, when: When | None = None
) -> float:
    """What a static of the card's on your creatures, or on a kind of them, adds to the
    creature tokens the card makes itself: each token is one of them while both stand
    (CR 604.2, 611.3a), so what the boost adds to its body (:func:`_on_body`), over the
    token's stay from the turn it is made and the card's own from that turn on. A static
    on attacking creatures reads the tokens that come attacking for one turn alone; one
    another face prints, a token the card's own end makes, a copy of an unknown creature
    and an option of a choice are not read (low), nor the attack haste gives a token on
    the turn it comes."""
    from mtg_utils._analysis.links import token_counts
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    if link.amount not in ("", "fixed") or link.back_face:
        return 0.0
    # (the type you choose is one of your own tokens')
    wanted = [token for token in link.narrowed if token not in _CHOSEN]
    kept = replace(
        link,
        narrowed=(),
        keywords=tuple(sorted(folded_keywords(link) - {bp.HASTE})),
    )
    mana_value, stays = printed_value(card), stays_as(card)
    total = 0.0
    for made in card_token_body_links(card):
        if (
            (_ATTACKING in wanted and not made.one_turn)
            or not token_counts.is_named(card, made, wanted)
            or made.body.power is None
            or bp.unread(made.body)
            or made.cast_elsewhere
            or made.card != link.card
            or made.own_death
            or not (made.option is None or is_given_up(made.option))
        ):
            continue

        def adds(turn: int, made: TokenBodyLink = made) -> float:
            still = _stays(turn, board, stays, mana_value)
            return sum(
                w * still.get(at, 0.0) * _on_body(kept, made.body, at, stocks=False)
                for at, w in weighed(
                    token_stay(turn, board, one_turn=made.one_turn), when
                )
            )

        total += body_worth(card, made, board, adds)
    return max(0.0, total)


def _several_asked(
    link: BoostLink, card: dict, board: Board
) -> tuple[When | None, bool]:
    """For the card's own tokens under a condition that asks several things: the count
    that answers it beside the one :func:`holding` gives the whole static, and whether
    none does (a condition lifted for a re-read keeps what it reads)."""
    least = max((n for key, n in link.condition_reads if key == "threshold"), default=1)
    if least <= 1 or holding(link, card, board) is not None:
        return None, False
    if "DistinctCardTypes" in link.condition:  # delirium: the card types counted
        return lambda turn: turn_events.at_least("delirium", least, turn), False
    return None, True


def _on_own_tokens(link: BoostLink, card: dict, board: Board) -> Part | None:
    """A static on a kind too few decks play, read on the tokens of that kind the card
    makes itself alone (:func:`_own_tokens`: "Slivers you control have double strike",
    on a card that makes Slivers; row :data:`OWN_TOKENS_ROW`); ``None`` where it makes
    none, or the static does more than a fixed boost or keyword."""
    if link.conditional or link.others:
        return None
    value = _own_tokens(link, card, board)
    if value <= 0:
        return None
    part = Part(
        ANTHEM,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        marks=tuple(_anthem_marks(link)),
    )
    return qp.marked(part, qp.row(OWN_TOKENS_ROW))


def _first_of_many(
    link: BoostLink, card: dict, board: Board, when: When | None
) -> Part:
    """A keyword counter a step's trigger puts on the card's own body: worth the
    keyword from the FIRST turn it happens on: a second adds nothing (CR 702.9c). A
    turn's chance is the board's attack share where the trigger asks that the creature
    is tapped, else the one condition value; none on the turn
    the card arrives. Where the line's own count is read, the first of its uses."""
    if _is_counted(link):
        rows = weighed(_first_landings(link, card, board), when)
        return _the_first(link, card, board, rows)
    tapped = link.condition == _TAPPED
    q = board.attack_rate if tapped else qp.factor(qp.row("Q1.1"))
    firsts: dict[int, float] = {}
    for came, out in arrival_profiles(printed_value(card), board, stays_as(card)):
        for turn, w in weighed(out, when):
            if turn > came:
                first = q * (1 - q) ** (turn - came - 1)
                firsts[turn] = firsts.get(turn, 0.0) + w * first
    rows = tuple(sorted(firsts.items()))
    return _the_first(link, card, board, rows)


def _the_first(
    link: BoostLink, card: dict, board: Board, rows: tuple[tuple[int, float], ...]
) -> Part:
    """A keyword counter on the card's own body from the turn its first one comes
    (``rows``)."""
    value = _itself(link, card, board, rows, once=True)
    part = Part(
        ITSELF,
        link.unit,
        link.ability,
        value=value,
        events=sum(n for _turn, n in rows),
        status=STATED,
        inputs=_inputs(board, ITSELF, rows, [], link, once=True),
        marks=(GROSS,),
    )
    return qp.quick(part, qp.row(FIRST_ROW))


def answered(link: BoostLink) -> BoostLink:
    """``link`` without the condition a counted chance answers, an "instead" arm's
    share among it: the chance alone weighs it."""
    return replace(qp.lifted(link), branch=())


def both(when: When | None, on: When | None) -> When | None:
    """The share of a turn on which both hold, read as independent."""
    if when is None or on is None:
        return when or on
    return lambda turn: when(turn) * on(turn)


def aimed_at(link: BoostLink) -> BoostLink | None:
    """ "Put a counter on target creature. If it's a Bear, …": the link as if it said
    "target Bear" (you pick the one it asks for where you have one); ``None`` where
    its condition is not on its target's kind or no file holds the kind."""
    if not link.targets:
        # "put a counter on it. If it's a Unicorn": the creature that entered, unpicked
        return None
    kind, _least, others = link.asks or ("", 0, False)
    if not (kind.startswith(having.TARGET) and link.conditional and not link.narrowed):
        return None
    aimed = replace(
        answered(link),
        narrowed=tuple(kind.removeprefix(having.TARGET).split(_AND)),
        others=link.others or others,
        asks=None,
        targets=0,  # what the target must be is asked of it, no part of the target
    )
    return aimed if pick_kind(aimed) else None


def _entered_haste(link: BoostLink, card: dict, board: Board, kind: str) -> Part | None:
    """ "As long as this creature entered this turn, creatures you control have
    haste": its own body's arrival-turn attack; ``None`` for any other link."""
    if link.condition != _ENTERED or link.narrowed or not _own_creature(link, card):
        return None
    life, status = own_haste(link, card, board)
    if not life:
        return None
    part = Part(
        kind,
        link.unit,
        link.ability,
        status=STATED,
        inputs=((OWN_HASTE, status),),
        life=life * chance(_as_life(answered(link))),
    )
    return qp.marked(part, qp.row(ENTERED_ROW))


#: The word of a static read by :func:`grown_to_it`.
GROWN_TO_IT = (
    "as often as the card's own lines have put so many counters on it: LOW, other cards"
    " put them there too"
)


def grown_to_it(link: BoostLink, card: dict, board: Board) -> When | None:
    """The chance on each own turn that the +1/+1 counters the card's own lines put on
    it are as many as its static asks ("As long as Vadmir has four or more +1/+1
    counters on it"), which ``fed.tallied`` leaves to whatever else puts them: each line
    at the counters this number reads of it, even over the copies out, each copy's own
    from the turn after it came. ``None`` where no line of its own puts one there."""
    from mtg_utils._analysis.links import nth_event

    least = dict(link.condition_reads).get("threshold")
    at = gates.unit_of(card, link)
    if link.condition not in NOT_AS_IT_COMES or link.verb != _STATIC_VERB or not least:
        return None
    cond = None if at is None else getattr(at[0].units[at[1]].node, "condition", None)
    named = getattr(getattr(cond, "counters", None), "data", None)
    if isinstance(named, str) and named != "P1P1":
        return None  # a shield counter, a Spacecraft's charge
    placed: dict[int, float] = {}
    for one in card_boost_links(card):
        mine = one.who == "self" and one.held == COUNTER and one.counter == "P1P1"
        if not mine or one.unit == link.unit or one.conditional:
            continue
        uses = _profile(own_counts.on(card, one, board), card, board, [])[0]
        whole = math.fsum(q for _turn, q in uses)
        events = link_boosted(one, card, board).events
        for turn, q in uses:
            placed[turn] = placed.get(turn, 0.0) + (q * events / whole if whole else 0)
    if not any(placed.values()):
        return None
    copies = arrival_profiles(printed_value(card), board, stays_as(card))
    out: dict[int, float] = {}
    for _came, turns in copies:
        for turn, weight in turns:
            out[turn] = out.get(turn, 0.0) + weight

    def rate(turn: int) -> float:
        return placed.get(turn, 0.0) / out[turn] if out.get(turn) else 0.0

    held: dict[int, float] = {}
    for came, turns in copies:
        for turn, weight in turns:
            there = nth_event.reached(least, rate, came, turn)
            held[turn] = held.get(turn, 0.0) + weight * there
    return lambda turn: held[turn] / out[turn] if out.get(turn) else 0.0


def holding(
    link: BoostLink, card: dict, board: Board, *, said: str = ""
) -> When | None:
    """The chance on each own turn that you have what a conditional link asks
    (``link.asks``, read by ``gates.when`` as every family's is); ``None`` where it asks
    another thing or no file answers, unless it is counted from the events of the card's
    own lines (``fed.tallied``). ``said``: the kind as the line says it, where the
    caller reads "it" as one you have (:func:`rider_holds`)."""
    if link.asks is None:
        return fed.tallied(link, card, board) or grown_to_it(link, card, board)
    if (ever := gates.once_there(link, card, board)) is not None:
        return ever
    if (left := gates.missed(link, card)) is not None:
        return gates.when(left, printed_value(card), board, stays_as(card))
    kind, least, others = link.asks
    if (top := gates.of_the_top(kind, card, link)) != kind:
        # "exile the top card of your library. If that card is a Hero card, …"
        share = gates.on_top(top, str(card.get("name") or ""))
        return None if share is None else lambda _turn: share
    may_be_it = gates.out_and_named(said or kind, card, link, others=others)
    if not (kind := gates.worn(gates.asked_by(kind, card), card, link)):
        return None
    if kind == holds.NOT + holds.YOUR_TURN and folded_keywords(link) == {_REACH}:
        # reach works on the opponents' turns alone (CR 702.17b) and its reading is
        # those: nothing of it falls on the other half
        return lambda _turn: 1.0
    if kind.startswith(having.TARGET) and link.held == ATTACHED:
        # you pick the creature: one of the kind where you have one, of the turns you
        # have a creature at all (which the reading asks already)
        asked = kind.removeprefix(having.TARGET)
        if having.CREATURE not in asked.split(_AND):
            asked = f"{having.CREATURE}{_AND}{asked}"
        there = gates.when(
            gates.Gate(asked, when=gates.BOTH),
            printed_value(card),
            board,
            stays_as(card),
        )
        if there is None:
            return None
        return lambda turn: min(1.0, there(turn) / _count(board, turn)["p_at_least_1"])
    if kind in (holds.LEVEL, holds.OWN_LEVEL):
        gate = gates.level_gate(card, least, kind)
    else:
        tokens = tuple(t for t in kind.split(_AND) if t != having.CREATURE)
        its_own = _is_one(tokens, link, card)
        kind = gates.standing(kind, least, others=others, itself=its_own)
        out = _own_creature(link, card)
        gate = gates.Gate(
            *gates.whose_attack(kind, least, link, card),
            when=gates.as_it_is_paid(_looked_at(link, kind), kind, card, out=out),
            out=out,
            itself=may_be_it and its_own,
        )
        held = gates.when(gate, printed_value(card), board, stays_as(card))
        return _or_its_own(held, tokens, least, link, card, board)
    return gates.when(gate, printed_value(card), board, stays_as(card))


def _or_its_own(
    there: When | None,
    kind: tuple[str, ...],
    least: int,
    link: BoostLink,
    card: dict,
    board: Board,
) -> When | None:
    """``there``, the chance the average deck has ONE of a ``kind`` a condition asks
    ("as long as you control a Food"), or one the card's own lines have made that is
    still there (``token_counts.own_number``); more than one asked, as it is (LOW)."""
    from mtg_utils._analysis.links import token_counts

    if there is None or least != 1 or not token_counts.makes_of(card, kind):
        return there
    counted: When = there

    def either(turn: int) -> float:
        own = token_counts.own_number(card, kind, link, board, turn)
        return 1 - (1 - counted(turn)) * (1 - min(1.0, own))

    return either


#: Keywords that matter on your own turn alone: they only change an attack.
_ON_YOUR_TURN = frozenset({bp.HASTE, "menace", "trample"})


def _looked_at(link: BoostLink, kind: str) -> str:
    """When a boost asks its condition: what stands on both turns of a round (a static,
    a grant, what an ability gives until end of turn on either) on both, an attack and
    what only an attack uses on your own turn alone, and so what a Saga's chapter asks
    (CR 715.3c); a death this turn as ``gates.moment`` says for every family."""
    if kind in gates.DIED or link.delivery == "spell":
        return gates.moment(link)
    if link.chapter:
        return gates.OWN_TURN
    given = folded_keywords(link)
    if link.delivery == _ON_ATTACK or (
        given and given <= _ON_YOUR_TURN and not (link.power or link.toughness)
    ):
        return gates.OWN_TURN
    if kind == having.GAINED or kind.startswith(having.ENTERS):
        return gates.BOTH
    return gates.looked_at(link, kind)


def rider_holds(link: BoostLink, card: dict, board: Board) -> When | None:
    """:func:`holding` for a second effect beside a first ("if that creature is an
    Ally, it also gains flying"): a kind its TARGET must be is read as having one of it,
    as you pick the target. The second time a trigger resolves in a turn: the share of
    its uses that are not the turn's first."""
    if link.second_of:
        return lambda turn: own_counts.second_share(link, turn)
    if link.asks and link.asks[0] == how_many.ON_IT:
        # you pick one of your creatures that has a counter, where there is one
        return lambda turn: 1 - board.none_named("yours", board.with_counter, turn=turn)
    said = link.asks[0] if link.asks else ""
    aimed = link.asks and gates.worn(said, card, link) == said
    if aimed and gates.of_the_top(said, card, link).startswith(having.TARGET):
        kind = said.removeprefix(having.TARGET)
        if having.CREATURE not in kind.split(_AND):
            kind = f"{having.CREATURE}{_AND}{kind}"
        link = replace(link, asks=(kind, *link.asks[1:]))
    return holding(link, card, board, said=said)


def on_its_turns(whole: Part, held: Part, row: str = HAVING_ROW) -> Part:
    """``whole`` (a link read as if it always held) with the figures of ``held``, the
    same link read on the turns it does (:func:`weighed`): its words and marks are
    the link's, a figure of 0 its own. No turn's step is below 0 (:func:`risen`), so
    its turns add up to no more than every turn's."""
    part = replace(
        whole,
        value=held.value,
        events=held.events,
        asked=held.asked,
        life=held.life,
        uses=held.uses,
        turns=held.turns,
    )
    return qp.marked(part, qp.row(row))


def _first_landings(
    link: BoostLink, card: dict, board: Board
) -> tuple[tuple[int, float], ...]:
    """(own turn, the share of copies whose FIRST counter from a repeating link on
    its own body lands then): the first step of the counter's own walk
    (:func:`_walk`), at the rate that reading uses (a growth reading's event, else
    the use profile; one held back is used once, its profile already). A use a
    summoning-sick creature waits for (CR 302.6) is spread over the turns after
    each copy arrives, none of it on the arrival turn."""
    if _grows(link, card, board):
        happens = _growth_rate(link, card, board)
        share = chance(_as_life(replace(link, conditional=False)))

        def rate(arrived: int, turn: int) -> float:
            return happens(arrived, turn, 0)

    else:
        profile, once = _profile(link, card, board, [])
        share = chance(_as_life(link))
        # nobody pays for a keyword their creature has already
        if once or (_is_counted(link) and link.delivery == "activated"):
            return tuple((t, q * share) for t, q in profile)
        able: dict[int, float] = {}
        for arrived, weights in arrival_profiles(
            printed_value(card), board, stays_as(card)
        ):
            for turn, weight in weights:
                if turn > arrived or not link.sick:
                    able[turn] = able.get(turn, 0) + weight
        each = {t: q / able[t] for t, q in profile if able.get(t)}

        def rate(arrived: int, turn: int) -> float:
            return each.get(turn, 0) if turn > arrived or not link.sick else 0

    landed: dict[int, float] = {}
    for arrived, weights in arrival_profiles(
        printed_value(card), board, stays_as(card)
    ):
        none_yet = 1
        for turn, weight in weights:
            now = none_yet * min(rate(arrived, turn), 1)
            landed[turn] = landed.get(turn, 0) + weight * now * share
            none_yet -= now
    return tuple(sorted(landed.items()))


def _while_it_is_there(card: dict, board: Board) -> float:
    """The share of a creature's turns out that a static of ``card`` stands for on a
    board that holds it for one turn alone (a warped cast, ``impact.OneTurn``): that
    turn of all a creature of its cost is out; 1 on any other board."""
    if not isinstance(board.face, OneTurn):
        return 1.0
    stays = arrival_profiles(printed_value(card), replace(board, face=None), "creature")
    came = sum(weights[0][1] for _turn, weights in stays if weights)
    out = sum(share for _turn, weights in stays for _t, share in weights)
    return min(1.0, board.face.turn * came / out) if out else 1.0


def _on_countered(link: BoostLink, card: dict, board: Board) -> Part | None:
    """A keyword "each creature you control with a +1/+1 counter on it" has, on the
    creatures the card ITSELF puts counters on (row :data:`COUNTERED_ROW`): each of
    its own placements read as a keyword counter that lands with it (row Q3.2's
    reading: on its own body once, else on a fresh creature of yours). A counter
    its own body gets again and again brings the keyword the first time only
    (:func:`_first_landings`). ``None``
    where it places none. The average deck's other counters are unread (LOW); a
    creature that outlives the card keeps the keyword in the reading (HIGH)."""
    parts = []
    for own in card_boost_links(card):
        if not (
            own.held == COUNTER
            and own.verb != "MoveCounters"
            and own.amount == "fixed"
            and (own.power or 0) > 0
            and own.side != "theirs"
        ):
            continue
        again = own.who == "self" and own.repeatable and not own.enters_with
        landing = replace(
            own,
            power=0,
            toughness=0,
            count=1,
            keywords=link.keywords,
            repeatable=own.repeatable and own.who != "self",
        )
        part = link_boosted(landing, card, board)
        if again and part.value:
            worth = sum(
                q * _own_step(card_body(card), turn, (0, 0), landing, stock=True)
                for turn, q in _first_landings(own, card, board)
            )
            part = replace(part, value=worth)
        parts.append(part)
    if not any(p.value for p in parts):
        return None
    part = Part(
        ANTHEM,
        link.unit,
        link.ability,
        value=sum(p.value for p in parts) * _while_it_is_there(card, board),
        status=STATED,
        inputs=tuple(dict.fromkeys(i for p in parts for i in p.inputs)),
        marks=tuple(dict.fromkeys(m for p in parts for m in p.marks)),
    )
    return qp.marked(part, qp.row(COUNTERED_ROW))


def having_part(part: Part, share: float, row: str = HAVING_ROW) -> Part:
    """``part`` (a link read as if its condition held) on the ``share`` of its turns
    that it does (``row``: :data:`HAVING_ROW`, :data:`SADDLED_ROW`)."""
    part = replace(
        part,
        value=part.value * share,
        events=part.events * share,
        asked=part.asked * share,
        life=part.life * share,
    )
    return qp.marked(part, qp.row(row))


def pick_reach(
    link: BoostLink, card: dict, board: Board, turn: int
) -> tuple[float, Mapping[str, Any]]:
    """(the chance there is one, its mix cell) at the end of own turn ``turn``
    for one creature of yours a link names: 1 for a creature's own ability (it
    can name itself), ``P(N >= 2 | N >= 1)`` where it says "another", ``P(N >=
    1)`` otherwise; the board-weighted mix (one creature picked, ruling 10). A pick
    narrowed to a kind a file holds (:func:`pick_kind`): the chance you have one of
    it, its own mix where it has a cell (else your average creature's)."""
    count = _count(board, turn)
    if kind := pick_kind(link):
        # "target Knight" is on the battlefield (CR 109.2): a card that died or is
        # in the graveyard is never its own target
        # (what stood beside a creature that died stands there still)
        there = not (link.own_death or link.graveyard)
        out = _own_creature(link, card)
        itself = there and not link.others and _is_one(link.narrowed, link, card)
        n = having.creatures(kind, 1, board, turn, out=out, itself=itself)
        if link.each_of > 1:
            # "each of up to two": a second one where two of the kind are out
            n = cast("float", n) + sum(
                having.creatures(kind, 1 + k, board, turn, out=out, itself=itself)
                or 0.0
                for k in range(1, link.each_of)
            )
        cells, _word = _narrow_cells(link)
        here = cells[_turn_key(turn)] if cells else None
        mix = here["mix"] if here else boost_inputs()["mix"]["board"][_turn_key(turn)]
        return cast("float", n), mix
    itself = _own_creature(link, card)
    # a creature that died is never its own target (CR 109.2)
    beside = link.others or link.own_death
    if itself:
        n = count["p_others_given_1"] if beside else 1.0
    else:
        n = count["p_at_least_1"]
    if link.each_of > 1:
        n = _several(link, board, turn, but=int(itself and beside), first=n)
    return n, boost_inputs()["mix"]["board"][_turn_key(turn)]


def creatures_reached(each_of: int, board: Board, named: float = 1.0) -> float:
    """How many of your creatures an instruction put on ``each_of`` of them reaches,
    beside a first one that is there: each further one at the share of boards with as
    many (each one counted with chance ``named``: attacking, holding a counter)."""
    first = board.named_at_least("yours", 1, named)
    return 1.0 + sum(
        board.named_at_least("yours", 1 + k, named) / first if first else 0.0
        for k in range(1, each_of)
    )


def _several(
    link: BoostLink, board: Board, turn: int, *, but: int, first: float
) -> float:
    """The creatures a placement on each of ``BoostLink.each_of`` targets reaches: the
    ``first`` where there is one, and each further one where as many creatures are out
    (``but`` 1: "other" ones beside the card's own), at your creature count."""
    out = board.spread("yours", turn, out=True)
    there = first if but == 0 else 1.0
    second = _count(board, turn)["p_others_given_1"]
    n = first
    for k in range(1, link.each_of):
        more = sum(share for c, share in out if c > k + but)
        n += there * (second if k + but == 1 else more)
    return n


def _had_its_target(link: BoostLink, card: dict) -> bool:
    """Whether every use the number reads of ``link`` had the creature it must target:
    its line's own count is read (``own_counts.aimed``)."""
    return _is_counted(link) and bool(link.targets) and own_counts.aimed(card, link)


def _reached_at_least(link: BoostLink, card: dict) -> float:
    """How many creatures each use of a line read at its own count reached at least:
    all that it must target (``own_counts.aimed``), and one where a price was paid for
    them (nobody pays for a counter on no creature); 0 where the count says nothing."""
    if not _is_counted(link):
        return 0.0
    if _had_its_target(link, card):
        return float(link.each_of)
    return 1.0 if link.who == GROUP and link.delivery == "activated" else 0.0


def _reaching_one(part: Part, link: BoostLink, card: dict) -> Part:
    """``part``, ``link``'s counters on the share of creatures its narrowing names, for
    as many creatures as its count says each use reached (:func:`_reached_at_least`)."""
    uses = sum(n for _t, n in own_counts.level(link, ()))
    least = uses * _reached_at_least(link, card) * (link.count or 1)
    least *= chance(_as_life(link))
    if not part.events or part.events >= least:
        return part
    more = least / part.events
    return replace(part, value=part.value * more, events=least)


def _on_others(
    link: BoostLink,
    card: dict,
    board: Board,
    profile: tuple[tuple[int, float], ...],
) -> tuple[float, float]:
    """(worth, creatures reached) over a game for a counter on another creature
    of yours (board-weighted) or on each of a group (entry-weighted, a narrowed
    one at its share and own mix)."""
    count = cast("int", link.count)
    gain = ((link.power or 0) * count, (link.toughness or 0) * count)
    reach = group_reach if link.who == GROUP else pick_reach
    worth = reached = 0.0
    columns = _columns(link)
    least = _reached_at_least(link, card)
    for turn, q in profile:
        n, cell = reach(link, card, board, turn)
        n = max(n, least)
        step = (
            cell_gain(
                cell,
                turn,
                gain,
                stock=True,
                to_kind=_to_kind(link),
                columns=columns,
                without=boost_inputs()["kw"][_turn_key(turn)],
            )
            if link.keywords
            else average_gain(cell, turn, gain)
        )
        worth += q * n * step
        reached += q * n
    return worth, reached


# ── an anthem and a lasting keyword grant (slice B2) ──────────────────────────────


def _protective(keyword: str) -> bool:
    return keyword in PROTECTIVE_KEYWORDS


def _to_kind(link: BoostLink) -> str:
    """The kind a grant moves a body to: ``flying`` (a kind, not a column),
    ``""`` for none. Reach is never one: its kind pools every size, so a move
    to it would read size, not reach (G212.1); a reach grant is the blocks it adds
    (:func:`_reach_worth`)."""
    return _FLYING if _FLYING in folded_keywords(link) else ""


def _sizable(link: BoostLink) -> bool:
    """Whether the number reads anything of a static group link: a P/T gain,
    a measured keyword column, or a kind it moves a body to."""
    gain = (link.power or 0) + (link.toughness or 0)
    return gain > 0 or bool(_columns(link)) or bool(_to_kind(link))


def _anthem_word(link: BoostLink) -> str:
    """Why a static group link reads 0, ``""`` where the number sizes it."""
    if link.side == "theirs" and not link.token_unread:
        return SHRINK_WORD  # the opponents' creatures, whatever sign the link has
    if link.token_unread or link.side not in ("yours", "each"):
        return link_word(link)
    return _static_word(link)


def lowers(link: BoostLink) -> bool:
    return (link.power or 0) < 0 or (link.toughness or 0) < 0 or min(link.x_signs) < 0


def _static_word(link: BoostLink) -> str:
    """Why a static of yours (on a group, or on the creature it is attached to)
    reads 0 for what it changes, ``""`` where the number sizes it."""
    kws = folded_keywords(link)
    if lowers(link):
        return LOWERS
    if link.amount == "x":
        return X_WORD
    if link.amount not in ("fixed", "") or link.power is None or link.toughness is None:
        return COUNTED_WORD
    if kws and all(_protective(k) for k in kws) and not _sizable(link):
        # whatever it asks, the protection number asks it
        return PROTECTION_WORD
    if link.conditional:
        return CONDITIONAL_STATIC
    if link.granted:
        return granted_word(link)
    word = _narrow_cells(link)[1]
    if word:
        return word
    if _sizable(link):
        return ""
    if bp.HASTE in kws and all(_protective(k) for k in kws - {bp.HASTE}):
        return HASTE_GRANT
    return no_column(link)


def _anthem_marks(link: BoostLink) -> tuple[str, ...]:
    """A sized static group link's marks: what it grants that is not read, the
    reach and unread share, an opponent's side left out."""
    kws = folded_keywords(link)
    marks: list[str] = []
    if (link.power or 0) + (link.toughness or 0) > 0 or _to_kind(link):
        marks.append(UNREAD_SHARE)
    if any(_protective(k) for k in kws):
        marks.append(UNREAD_PROTECTION)
    if bp.HASTE in kws:
        marks.append(UNREAD_HASTE)
    read = {*bp.KEYWORD_COLUMNS, _FLYING, _REACH, bp.HASTE}
    if any(not _protective(k) and k not in read for k in kws):
        marks.append(UNREAD_NO_COLUMN)
    if link.side == "each":
        marks.append(ANTHEM_THEIRS)
    if link.first_of_a_sum:
        marks.append(FIRST_COUNT)
    return tuple(marks)


def _anthem(
    link: BoostLink,
    card: dict,
    board: Board,
    profile: tuple[tuple[int, float], ...],
) -> float:
    """``sum_u w(u) n(u) sum_{s,f} MIX_u(s,f) [rho_{k'}(u) - rho_k(u) + sum_j
    without_u(j|k) rho_{j|k'}(u)]`` (the design's 2.3 and 2.4): each turn the
    source is out (``w(u)``, the shared use machinery's per-turn weight of a
    static), the creatures its group reaches (:func:`group_reach`), each
    boosted on the average creature of the group's mix (:func:`cell_gain`,
    rents: a static applies while its source stays, CR 604.2, to whatever its
    text indicates at each moment, CR 611.3a)."""
    gain = (link.power or 0, link.toughness or 0)
    columns = _columns(link)
    to_kind = _to_kind(link)
    total = 0.0
    for turn, w in profile:
        n, cell = group_reach(link, card, board, turn, own=False)
        total += (
            w
            * n
            * cell_gain(
                cell,
                turn,
                gain,
                to_kind=to_kind,
                columns=columns,
                without=boost_inputs()["kw"][_turn_key(turn)],
                held=_held_columns(link),
                base=link.base_set,
            )
        )
    return total


# ── an Aura and an Equipment (slice B3) ───────────────────────────────────────────


def _attached(link: BoostLink) -> bool:
    """A static of the card on the creature it is attached to, or an attach."""
    return link.held == ATTACHED and (
        (link.verb == _STATIC_VERB and link.who == "bearer")
        or link.verb == _ATTACH_VERB
    )


def _bearer_statics(card: dict) -> tuple[BoostLink, ...]:
    return tuple(
        lk
        for lk in card_boost_links(card)
        if lk.held == ATTACHED and lk.verb == _STATIC_VERB and lk.who == "bearer"
    )


def _moves_on(link: BoostLink) -> bool:
    """An attach of the card itself to one creature of yours it names: an equip
    (CR 702.6a), or its own trigger's "attach it to target creature you
    control"."""
    return (
        link.verb == _ATTACH_VERB
        and link.moves == _ITSELF
        and link.who == "one"
        and link.side == "yours"
        # an Aura put back from the graveyard attached goes with its creature as ever
        and not link.graveyard
    )


def _own_bearer(card: dict) -> bool:
    """Whether the card's own arrival attaches it to a creature its tree names no
    filter for: the token it makes (living weapon, CR 702.92a; For Mirrodin!, CR
    702.163a)."""
    return any(
        lk.verb == _ATTACH_VERB
        and lk.moves == _ITSELF
        and lk.who in ("unknown", "")
        and lk.own_moment
        for lk in card_boost_links(card)
    )


def _bearer_paid(card: dict) -> bool:
    """Whether the first creature the card's own arrival attaches it to is one you
    must pay for (``BoostLink.bearer_paid``): none is read as brought."""
    return any(lk.bearer_paid and lk.own_moment for lk in card_boost_links(card))


def _first_bearer(card: dict) -> tuple[int, int] | None:
    """The printed size of the creature the card's own arrival makes and attaches
    it to (``BoostLink.first_bearer``), ``None`` where it brings none, one you must
    pay for or its size is unread."""
    return next(
        (
            lk.first_bearer
            for lk in card_boost_links(card)
            if lk.first_bearer and lk.own_moment and not lk.bearer_paid
        ),
        None,
    )


def _bearer_chance(card: dict) -> float:
    """The chance its arrival attaches the card to the creature it brings
    (``BoostLink.bearer_chance``: a die's)."""
    return min((lk.bearer_chance for lk in card_boost_links(card)), default=1.0)


def _attached_kind(card: dict) -> str:
    """:data:`EQUIPMENT` for a card that moves itself onto a creature of yours
    (it stays when its creature leaves and moves on, CR 301.5c, 704.5n), else
    :data:`AURA` (it goes with its creature, CR 704.5m)."""
    return EQUIPMENT if any(_moves_on(lk) for lk in card_boost_links(card)) else AURA


def _enchants_a_player(card: dict) -> bool:
    """Whether the card is an Aura whose Enchant line names a player (CR 303.4):
    whatever it attaches to, itself included, is no creature."""
    return any(
        tag_of(tree.card_enchant_filter) == "Player"
        for tree in trees_for(dict(card))
        if tree.card_enchant_filter is not None
    )


def bearer_word(link: BoostLink, card: dict, *, first: bool = False) -> str:
    """Why the creature an attached static or an attach reaches is unread
    (a token's, another card's move, the card's own token, a creature that is
    attached, no creature named, an opponent's), ``""`` where it is read: the
    attached number's (slice B3) and the protection grants' (slice P2) one
    test. ``first``: an Equipment's first creature, its size known or paid for
    (then read as a plain Equipment), is read (batch B4, the boosts' alone)."""
    if link.token_unread:
        return link_word(link)
    if link.verb == _ATTACH_VERB and (link.onto_player or _enchants_a_player(card)):
        return PLAYER_BEARER
    if link.verb == _ATTACH_VERB and link.moves != _ITSELF:
        its_own = any(one.token_attached for one in card_boost_links(card))
        moved = MOVES_WORN if link.moves == WORN else MOVES_ANOTHER
        return ITS_TOKENS_ATTACH if its_own else moved
    if _own_bearer(card):
        read = first and (_first_bearer(card) or _bearer_paid(card))
        if read and _attached_kind(card) == EQUIPMENT:
            return ""
        # an Equipment with no equip ability stays on the creature it brings, as an
        # Aura does
        return "" if first and _first_bearer(card) else OWN_BEARER
    if stays_as(card) == "creature":
        # its printed body is the body family's for every turn it is out
        return CREATURE_OR_ATTACHED
    if link.who in ("unknown", ""):
        return WHOM_UNREAD
    if link.side == "theirs":
        return OPPONENTS_BEARER
    return ""


def _attached_word(link: BoostLink, card: dict) -> str:
    """Why an attached static or an attach reads 0, ``""`` where the number
    sizes it (an attach: where it mirrors its card's statics)."""
    word = bearer_word(link, card, first=True)
    if word:
        return word
    if link.verb == _ATTACH_VERB:
        return ""
    if any(_COLOUR in t for t in link.bearer_is):
        # the pooled share is every deck's: an Aura of that colour is played beside
        # creatures of it (the owner, 2026-12-16)
        return NO_CELL
    if link.bearer_is and (word := _narrow_cells(_asked_of_bearer(link))[1]):
        return word
    if lowers(link) or _DEFENDER in folded_keywords(link):
        if any(map(_stolen, trees_for(dict(card)))):
            return ON_THE_TAKEN
        return LOWERS if link.side == "yours" else SHRINK_WORD
    return _static_word(link)


def _asked_of_bearer(link: BoostLink) -> BoostLink:
    """``link`` as the group of your creatures that are what its bearer has to be."""
    return replace(link, who=GROUP, narrowed=link.bearer_is, bearer_is=())


def bearer_fits(link: BoostLink, board: Board, turn: int) -> float:
    """The share of your creatures on own turn ``turn`` that are what the attached
    creature has to be ("as long as equipped creature is a Human", CR 611.3a): 1 where
    the line asks nothing. The bearer is your average creature, as in the rest of the
    attached number: choosing the Human for it is not read (low)."""
    if not link.bearer_is:
        return 1.0
    asked = _asked_of_bearer(link)
    cells, _word = _narrow_cells(asked)
    cell = cells.get(_turn_key(turn)) if cells else None
    return _kind_share(asked, cell, board, turn) if cell else 0.0


def _on_creature(
    link: BoostLink,
    board: Board,
    rows: tuple[tuple[int, float], ...],
    *,
    stocks: bool,
) -> float:
    """``sum_t x(t) P1(t) sum_{s,f} MIXb_t(s,f) [...]``: the static on your
    average creature (the board-weighted mix, one there), over an Equipment's
    turns out (``x`` = ``w``, RENTS) or an Aura's cast turns (``x`` = ``A``, a
    STOCK and the keyword's stock)."""
    return sum(
        x * _count(board, turn)["p_at_least_1"] * _average(link, turn, stocks=stocks)
        for turn, x in rows
    )


def _the_turn_it_comes(link: BoostLink, turn: int, board: Board) -> float:
    """The attack of the own turn ``turn`` an attached boost comes on: the creature it
    goes on was there before it, so it may attack at once (CR 302.6 binds the new
    creature). That combat is the second half of round ``turn - 1`` (the rents' rounds:
    the opponent's turn, then yours), so half its rents, on the creatures you had as
    it began; on turn 1 none."""
    before = turn - 1
    if not before:
        return 0.0
    half = ability_boost_rates()["read"]["half_round"][TURN]["own"]
    there = _count(board, before)["p_at_least_1"]
    return half * there * _average(link, before, stocks=False)


def _own_turns_attack(
    link: BoostLink,
    card: dict,
    board: Board,
    rows: tuple[tuple[int, float], ...],
    gain: Gain,
    new: Callable[[int], float] | None = None,
) -> float:
    """The attack of the own turn a boost on your other creatures comes on, over
    ``rows`` ((own turn, share it comes then)): the anthem's and the placed counter's
    reading of :func:`_the_turn_it_comes` (G518 (c)). The creatures there before it
    may attack (CR 302.6), in the second half of round ``turn - 1``: half its rents,
    on those a spell's link would reach as that round began (never the card itself);
    on turn 1 none. ``new``: the share of that turn's uses on which the card came
    that turn (:func:`_new_that_turn`); on the others it may attack too."""
    half = ability_boost_rates()["read"]["half_round"][TURN]["own"]
    group = link.who in ("", GROUP)
    reach = group_reach if group else pick_reach
    # (its own tokens were not there before it came)
    before_it = _beside_it if group else pick_reach
    there = replace(link, cast=True)
    total = 0.0
    for turn, share in rows:
        before = turn - 1
        if not before:
            continue
        n, cell = before_it(there, card, board, before)
        if new and (later := 1 - new(turn)):
            n = n * new(turn) + later * reach(link, card, board, before)[0]
        total += (
            share
            * half
            * n
            * cell_gain(
                cell,
                before,
                gain,
                to_kind=_to_kind(link),
                columns=_columns(link),
                without=boost_inputs()["kw"][_turn_key(before)],
                held=_held_columns(link),
            )
        )
    return total


#: "Whenever a Vampire you control deals combat damage to a player".
_ON_DAMAGE = "triggered:deals_damage"


def _held_by_a_save(
    link: BoostLink, card: dict, board: Board, rows: tuple[tuple[int, float], ...]
) -> float | None:
    """What a boost that stays holds, over ``rows`` ((own turn, share)), of the
    opponent's turn it is cast on, where a counted save beside it holds that turn
    already (``save_impact.saves_turn``; ``None`` where none does): on ONE creature,
    the one the save is of. The stock at the end of own turn ``t`` begins with round
    ``t`` (the rents' rounds: the opponent's turn, then yours), so on the casts made on
    the opponent's turn the first half of that round is the cast's own turn."""
    from mtg_utils._analysis.links.save_impact import saves_turn

    theirs = saves_turn(link, card)
    if theirs is None:
        return None
    half = ability_boost_rates()["read"]["half_round"][TURN]["opp"]
    n = 1 if link.count is None else link.count
    whole = replace(
        link, power=(link.power or 0) * n, toughness=(link.toughness or 0) * n
    )
    return theirs * half * _on_creature(whole, board, rows, stocks=False)


def _comes_with_the_card(link: BoostLink) -> bool:
    """Whether a counter is put on as the card itself comes, on your own turn: by the
    spell, by its entering, or by a Saga's chapter (CR 715.3c)."""
    return bool(link.chapter) or link.delivery in _AS_IT_COMES


def _before_you_attack(link: BoostLink, board: Board) -> float:
    """The share of a later placement's uses that comes on your own turn before combat
    damage, by its event's place in the turn: a step before attackers are declared, a
    walker's ability and a sorcery-speed activation (a main phase of yours, CR 606.3,
    602.5d), a land drop (CR 305.1) and your attack (CR 508.3a); a step of every
    player's turns gives your own turn's share of the round's uses. 0 for any other:
    after the attack, on their turn, at a time no file holds, in a delayed trigger (it
    comes later than its event), or on an attack whose target the trigger names (it may
    be their attack)."""
    if link.delayed:
        return 0.0
    if link.delivery == "triggered:phase":
        if link.step not in _BEFORE_ATTACKERS or link.turns not in ("", "each"):
            return 0.0
        return 1 / (board.opponents + 1) if link.turns else 1.0
    if link.delivery in (_ON_ATTACK, _ENTERS_OR_ATTACKS):
        return 0.0 if _NAMED_TARGET in link.gates else 1.0
    if link.loyalty_ability or link.landfall:
        return 1.0
    if link.delivery != "activated" or not link.sorcery_speed:
        return 0.0
    # its own {T} (outlast, CR 702.107a) leaves its body tapped: no attack (CR 508.1a)
    return 0.0 if link.who == "self" and link.sick else 1.0


def _new_that_turn(
    link: BoostLink, card: dict, board: Board, *, once: bool
) -> Callable[[int], float]:
    """The share of own turn ``turn``'s uses on which the card itself came that turn (so
    it cannot attack, CR 302.6): none where the use waits or its step has passed."""
    if link.sick or link.step in PASSED_STEPS:
        return lambda _t: 0.0
    if once:
        return lambda _t: 1.0
    came = dict(arrival_rows(card, board))
    out = dict(turn_weights(printed_value(card), board, stays_as(card)))
    # the two tables are summed apart: a share of them is never above 1
    return lambda t: min(came.get(t, 0.0) / out[t], 1) if out.get(t) else 0.0


def _on_at_once(card: dict, board: Board, turn: int) -> float:
    """The share of own turns ``turn`` on which an Equipment that arrives is on a
    creature before you attack: always where its own arrival attaches it; else where
    your mana pays its cost and its cheapest equip (CR 702.6a) together."""
    moves = [lk for lk in card_boost_links(card) if lk.verb == _ATTACH_VERB]
    if any(lk.own_moment for lk in moves):
        return 1.0
    paid = [
        lk.mana_in
        for lk in moves
        if lk.delivery.startswith("activated") and not lk.other_cost
    ]
    if not paid:
        return 0.0
    return _mana_fits(printed_value(card) + min(paid), board, turn)


def _average(link: BoostLink, turn: int, *, stocks: bool) -> float:
    """What the boost adds to your average creature on own turn ``turn``, one there
    (the board-weighted mix): at the rents, or at the stocks (``stocks``)."""
    key = _turn_key(turn)
    return cell_gain(
        boost_inputs()["mix"]["board"][key],
        turn,
        (link.power or 0, link.toughness or 0),
        stock=stocks,
        to_kind=_to_kind(link),
        columns=_columns(link),
        without=boost_inputs()["kw"][key],
    )


def _on_body(
    link: BoostLink,
    body: CreatureBody,
    turn: int,
    *,
    stocks: bool,
    token: bool = False,
) -> float:
    """What the boost adds to one creature of a known size on own turn ``turn``: the
    step of its P/T and the measured keywords it does not print."""
    if bp.kind_of(body) is None:
        return 0.0
    d = (link.power or 0, link.toughness or 0)
    return _own_step(body, turn, d, link, stock=stocks, token=token)


def _held_up(link: BoostLink, body: CreatureBody, turn: int) -> float:
    """The rent on own turn ``turn`` of the 0/0 token an Equipment brings, which lives
    by the toughness it gives (CR 704.5f): the whole token it then is, no small body's
    rent taken off, with the keywords given."""
    whole = replace(
        grown_body(body, 1, (link.power or 0, link.toughness or 0)),
        flying=body.flying or bool(_to_kind(link)),
    )
    size, fly = cast("int", whole.size), bp.class_of(whole)
    return bp.rent_of(SIDE, whole, turn, token=True) + sum(
        keyword_worth(column, size, fly, turn) for column in _columns(link)
    )


def _stays(arrived: int, board: Board, stays: str, value: float | None) -> dict:
    """The share of permanents of that kind that arrived on own turn ``arrived``
    still in play on each later turn, given the game gets there."""
    return {
        turn: weight / board.reaches[turn]
        for turn, weight in from_turn(
            arrived, board, cast("Any", stays), mana_value=value
        )
        if board.reaches[turn]
    }


def _bearer_share(
    rows: tuple[tuple[int, float], ...],
    board: Board,
    held: float | None,
    bearer: float | None,
) -> tuple[tuple[int, float, float], ...]:
    """(turn, share of seen copies whose Equipment is out, share of those whose first
    bearer is still there), by the turn each Equipment arrived (``rows``): ``held`` /
    ``bearer`` the two's mana values (``None``: a token), each leaving on its own."""
    out: dict[int, float] = {}
    both: dict[int, float] = {}
    for arrived, share in rows:
        body = _stays(arrived, board, "creature", bearer)
        for turn, there in _stays(arrived, board, "other", held).items():
            w = share * board.reaches[turn] / board.reaches[arrived] * there
            out[turn] = out.get(turn, 0.0) + w
            both[turn] = both.get(turn, 0.0) + w * body.get(turn, 0.0)
    return tuple((t, w, both[t] / w) for t, w in out.items() if w)


def bearer_turns(
    card: dict, board: Board
) -> tuple[tuple[int, float, tuple[tuple[int, float], ...]], ...]:
    """The turns the card is on a creature, those its boost is read over, by the own
    turn it came on: the share of those copies on a creature that was there before them,
    which may attack that turn (CR 302.6; :func:`_the_turn_it_comes`), and the share of
    seen copies on a creature on that own turn and each later one. An Equipment stays
    while it is out and needs one of your creatures (CR 301.5c), or has the one it
    brings while that stays; an Aura goes with its creature (CR 704.5m). Empty for a
    card that is a creature itself while it is on none."""
    if stays_as(card) == "creature":
        return ()

    def there(turn: int) -> float:
        return _count(board, turn)["p_at_least_1"] if turn else 0.0

    out = []
    held = None if _attached_kind(card) == AURA else _first_bearer(card)
    brought = _bearer_chance(card) if held else 0.0
    for came, share in arrival_rows(card, board):
        if _attached_kind(card) == AURA:
            stay = token_stay(came, board, one_turn=False)
            alone = 0.0 if _first_bearer(card) else there(came - 1)
            out.append((came, alone, tuple((t, share * w) for t, w in stay)))
            continue
        rows = tuple(
            (turn, w * (brought * alive + (1 - brought * alive) * there(turn)))
            for turn, w, alive in _bearer_share(
                ((came, share),), board, printed_value(card), None
            )
        )
        early = (1 - brought) * _on_at_once(card, board, came) * there(came - 1)
        now = dict(rows).get(came, 0.0) / share if share else 0.0
        out.append((came, min(1.0, early / now) if now else 0.0, rows))
    return tuple(out)


def bearer_fires(
    card: dict, board: Board, event: how_often.Event
) -> tuple[tuple[int, float], ...]:
    """How often ``event``, what a trigger the card hands to the creature it is on waits
    for, comes on each own turn while it is on one (:func:`bearer_turns`), at your
    average creature's rate: LOW, since a player puts it on the creature that attacks,
    and LOW for a hit where the card itself makes that creature hard to block."""
    turns = bearer_turns(card, board)
    early = {came: share for came, share, _rows in turns}
    out = [(came, rows) for came, _early, rows in turns]
    return how_often.over(event, board, out, early)


def role_fires(
    card: dict, role: str, unit: str, board: Board, event: how_often.Event
) -> tuple[tuple[int, float], ...]:
    """How often ``event``, what the own trigger of the ``role`` token ``unit`` of the
    card makes waits for (``draws.ROLE_SELECTS``), comes on each own turn while the Role
    is on its creature: made as often as its raise is read, on a creature that is there
    to take it, and gone with that one (CR 704.5m). A creature that was there before
    attacks with it on the turn it comes. HIGH where a second Role goes on the same
    creature, whose first is gone then (CR 303.7a)."""
    makers = (one for one in card_boost_links(card) if one.token == role)
    made = next((one for one in makers if one.unit == unit), None)
    if made is None:
        return ()
    made = at_its_count(fed.on(gates.beside(made, card), card, board), card, board)
    if made.price == "mana":
        made = replace(made, price="", conditional=False)
    itself = made.who == "self"
    share = chance(_as_life(made))
    out, early = [], {}
    for turn, count in _profile(made, card, board, [])[0]:
        there = 1.0 if itself else pick_reach(made, card, board, turn)[0]
        stay = token_stay(turn, board, one_turn=False)
        out.append((turn, tuple((at, count * share * there * q) for at, q in stay)))
        if not itself and turn > 1:
            early[turn] = _count(board, turn - 1)["p_at_least_1"]
    return how_often.over(event, board, out, early)


def on_its_bearer(
    link: BoostLink, card: dict, board: Board, when: When | None
) -> Part | None:
    """What a trigger the card hands to the creature it is on puts on that creature
    ("Whenever you cast a noncreature spell, this creature gets +2/+0 until end of
    turn"), each time it goes off (:func:`bearer_fires`, at its own count where the
    board reads one), on your average creature: a counter from that turn on, a boost of
    one turn for your own half of a round. A connive's or an explore's counter comes
    where its card is no land. ``None`` for a size, or a length, it does not read."""
    from mtg_utils._analysis.links.impact import given_fires

    turn_only = link.held == TURN
    if (
        link.amount != "fixed"
        or link.conditional
        or link.keywords
        or shrinks(link)
        or not (turn_only or (link.held == COUNTER and link.counter == "P1P1"))
    ):
        return None
    event = cast("how_often.Event", link.given_event)
    fires = weighed(given_fires(card, cast("Any", link), board, event), when)
    many = link.count if link.held == COUNTER and link.count else 1
    share = nonland_share(link.verb, board) if link.verb in BY_A_CARD else 1.0
    if turn_only:
        share *= float(ability_boost_rates()["read"]["half_round"][TURN]["own"])
    each = replace(
        link, power=(link.power or 0) * many, toughness=(link.toughness or 0) * many
    )
    value = share * sum(
        n * _average(each, turn, stocks=not turn_only) for turn, n in fires
    )
    if not value:
        return None
    kind = _attached_kind(card)
    return Part(
        kind,
        link.unit,
        link.ability,
        value=value,
        events=0.0 if turn_only else share * many * sum(n for _turn, n in fires),
        status=STATED,
        inputs=_inputs(board, kind, fires, [BEARERS_EVENT], link, once=False),
    )


def _with_first(
    link: BoostLink,
    board: Board,
    rows: tuple[tuple[int, float], ...],
    alive: Mapping[int, float],
    body: CreatureBody,
) -> float:
    """An Equipment's rents over its turns out (``rows``): on its first bearer while
    that one stays (``alive``), the better of its own size's step and the average
    creature's (the Equipment can move on), then on your average creature. A 0/0 stands
    by the toughness the Equipment gives it alone: :func:`_held_up`."""
    total = 0.0
    held_up = body.toughness == 0 and (link.toughness or 0) > 0
    for turn, w in rows:
        average = _average(link, turn, stocks=False)
        own = (
            _held_up(link, body, turn)
            if held_up
            else _on_body(link, body, turn, stocks=False)
        )
        first = max(average, own)
        there = alive.get(turn, 0.0)
        total += w * (
            there * first + (1 - there) * _count(board, turn)["p_at_least_1"] * average
        )
    return total


#: The quick pass's row of the counters on a token just made.
MADE_ROW = "BT.1"
#: The word of counters that something counts on a token just made.
ITS_SIZE = "a made token's own size: the tokens' bodies read it"


def _made_body(size: tuple[int, int]) -> CreatureBody:
    return CreatureBody(creature=True, power=size[0], toughness=size[1])


def _flown_by_its_land(link: BoostLink, card: dict) -> bool:
    """Whether ``link`` gives your land creatures flying and no more, and the land the
    card turns into one is read as a flyer (``bodies``: another land creature is not in
    an average deck)."""
    from mtg_utils._analysis.links.bodies import ANIMATED, card_made_body_links

    return (
        (link.held, link.who, link.narrowed) == (STATIC, GROUP, ("Type:Land",))
        and folded_keywords(link) == {_FLYING}
        and not (link.power or link.toughness)
        and any(
            made.kind == ANIMATED and made.fly == _FLYING
            for made in card_made_body_links(card)
        )
    )


def _sizes_its_tokens(link: BoostLink, card: dict) -> bool:
    """Whether the counters are the size of the tokens the same line makes
    (``TokenBodyLink.laid``)."""
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    return any(t.laid and t.unit == link.unit for t in card_token_body_links(card))


def _on_token(link: BoostLink, card: dict, board: Board) -> Part:
    """What +1/+1 counters add to the tokens the same ability just made (row BT.1):
    the step from the token's printed size, over its stay from the turn it is made; the
    counters placed beside it as events. The token itself is the token count's
    (``impact.bodies``). A token of toughness 0 lives by the first of them (CR 704.5f):
    its body is read as the 1/1 that makes it, and the others add to that."""
    if link.amount != "fixed" or not link.count:
        word = X_WORD if link.amount == "x" else COUNTED_WORD
        if _sizes_its_tokens(link, card):
            word = ITS_SIZE
        return Part(ANOTHER, link.unit, link.ability, word=word)
    noted: list[str] = []
    profile, _once = _profile(link, card, board, noted)
    power, toughness, many = cast("tuple[int, int, int]", link.on_made)
    each, alive = (link.power or 0, link.toughness or 0), int(not toughness)
    whole = replace(
        link,
        power=each[0] * (link.count - alive),
        toughness=each[1] * (link.count - alive),
        count=1,
    )
    body = grown_body(_made_body((power, toughness)), alive, each)
    value = sum(
        q * _on_body(whole, body, t, stocks=True, token=True) for t, q in profile
    )
    share = many * chance(_as_life(link), note=noted.append)
    if not value * share:
        word = NO_GAIN if share and profile else NO_USE
        return Part(ANOTHER, link.unit, link.ability, word=word)
    placed = link.count * sum(q for _t, q in profile)
    part = Part(
        ANOTHER,
        link.unit,
        link.ability,
        value=value * share,
        events=placed * share,
        inputs=((FIRST_BEARER, STATED),),
    )
    return qp.quick(part, qp.row(MADE_ROW))


def _token_part(link: BoostLink, card: dict, board: Board) -> Part:
    """What a token's own text does to a creature (batch B4's rows), from the turn its
    maker's use falls on: an Equipment token's rents over the turns it is out; a Role's
    stock on its creature (an Aura: gone with it, CR 704.5m); a Mutagen's counter a
    turn later, at the measured share cracked."""
    if link.amount == "counted":
        # as many tokens as something counts that no file holds: ONE (LOW)
        one = _token_part(replace(link, amount="fixed", count=1), card, board)
        return qp.quick(one, qp.row(ONE_ROW)) if one.value else one
    if link.amount == "x" and link.own_moment and "{X}" in _face_cost(link, card):
        # as many tokens as the X its card was cast for, by the turn it comes
        cost = _face_cost(link, card)
        other, symbols = int(_cost_value(cost)), cost.count("{X}")
        rows = arrival_rows(card, board)
        many = sum(
            q * sum(n * p for n, p in how_many.x_paid(other, symbols, board, t))
            for t, q in rows
        ) / (sum(q for _t, q in rows) or 1.0)
        one = _token_part(replace(link, amount="fixed", count=1), card, board)
        if not one.value:
            return one
        whole = replace(one, value=one.value * many, events=one.events * many)
        return qp.marked(whole, qp.row(X_TOKENS_ROW))
    if link.price == "mana" and link.price_mana:
        # "you may pay {2}. If you do": paid at the condition value (beside the card's
        # own cast, at the arrivals with both: ``gates.BESIDE``), its mana too
        free = replace(link, price="", conditional=False)
        read = _token_part(free, card, board)
        if not read.value:
            return read
        uses_of = _profile(free, card, board, [])[0]
        mana = sum(q * tapped_price_on(t, "use") for t, q in uses_of)
        paid = replace(read, asked=read.asked + link.price_mana * mana)
        if link.beside_cast:
            return qp.marked(paid, qp.row(PRICED_ROW))
        return qp.quick(paid, qp.row(PRICED_ROW))
    equipment = link.token == _EQUIPMENT_TOKEN
    kind = EQUIPMENT if equipment else AURA if link.held == ATTACHED else ANOTHER
    word = TOKEN_EQUIPMENT if equipment else _TOKEN_WORDS[link.held]
    if link.amount != "fixed" or not link.count:
        word = X_WORD if link.amount == "x" else COUNTED_WORD
    elif link.price:
        word = PRICE_WORD
    elif link.conditional:
        word = CONDITIONAL
    elif link.narrowed and link.who != GROUP:
        word = NARROWED_PICK
    if word == CONDITIONAL:
        got = qp.reread(qp.BOOST, word, link, lambda lk: _token_part(lk, card, board))
        if got is not None:
            return got
    if word == TOKEN_ROLE and link.base_set:
        return _made_small(link, card, board)
    row = qp.row_for(qp.BOOST, word, link)
    if row is None or row["formula"] != "a token's":
        return Part(kind, link.unit, link.ability, word=word)
    noted: list[str] = []
    profile, once = _profile(link, card, board, noted)
    if link.turns_later:
        row = qp.row(GROWN_ROLE_ROW)
        profile = tuple((turn + link.turns_later, q) for turn, q in profile)
    itself = link.who == "self"
    asked = events = 0.0
    inputs: list[tuple[str, str]] = []
    marks = [*_anthem_marks(link)]
    if equipment:
        body = card_body(card) if itself else _made_body((0, 0))
        value_of = printed_value(card) if itself else None
        stays = _bearer_share(profile, board, None, value_of)
        out = tuple((t, w) for t, w, _b in stays)
        alive = {t: b for t, _w, b in stays} if itself else {}
        value = _with_first(link, board, out, alive, body)
        first = 0 if link.token_attached else 1
        kept = tuple(
            (turn, weight * (1 - _moved_for_nothing(card, board, turn)))
            for turn, weight in out
        )
        came = {t: q * (1 - _moved_for_nothing(card, board, t)) for t, q in profile}
        asked = _equips(link.token_equip, first, came, kept, board)
        inputs += [(FIRST_BEARER, STATED)] if itself else []
        inputs += [(EQUIPS, STATED), (EQUIP_PRICE, STATED)] if asked else []
        marks += [EQUIP_ASKED] if asked else []
    elif link.held == ATTACHED and itself:
        value = sum(
            q * _on_body(link, card_body(card), t, stocks=True) for t, q in profile
        )
        value *= _till_given_up(card, board, profile)
        marks.append(TOKEN_REST)
    elif link.held == ATTACHED and link.who == GROUP:
        # one on each of a group of yours: as a counter on each (gone with its creature)
        value, _reached = _on_others(link, card, board, profile)
        marks.append(TOKEN_REST)
    elif link.held == ATTACHED:
        value = sum(
            q * pick_reach(link, card, board, t)[0] * _average(link, t, stocks=True)
            for t, q in profile
        )
        saved = _held_by_a_save(link, card, board, profile)
        if saved is not None:
            value -= saved
            marks.append(SAVES_TURN)
        elif once and _comes_with_the_card(link) and not link.turns_later:
            # an Aura like any other: the creature it goes on may attack at once
            value += sum(q * _the_turn_it_comes(link, t, board) for t, q in profile)
            inputs.append((CAME_TURN, STATED))
        marks.append(TOKEN_REST)
    else:
        later = tuple((t + 1, q) for t, q in profile)
        cracked = cast("int", link.count) * float(_figure("token_cracked", "value"))
        worth, reached = _on_others(replace(link, count=1), card, board, later)
        value, events = worth * cracked, reached * cracked
        inputs.append((CRACKED, STATED))
        if link.token == _MAP:
            found = nonland_share("Explore", board)
            value, events = value * found, events * found
            inputs.append((NONLAND_SHARE, STATED))
    share = chance(_as_life(link), note=noted.append)
    if not value * share:
        return Part(kind, link.unit, link.ability, word=NO_GAIN if profile else NO_USE)
    part = Part(
        kind,
        link.unit,
        link.ability,
        value=value * share,
        events=events * share,
        status=STATED,
        inputs=(*_inputs(board, kind, profile, noted, link, once=once), *inputs),
        marks=tuple(dict.fromkeys(marks)),
        asked=asked * share,
    )
    return qp.quick(part, row)


def _till_given_up(
    card: dict, board: Board, profile: Sequence[tuple[int, float]]
) -> float:
    """The share of its turns on the card itself a Role made on ``profile``'s turns has
    before another line of the card gives it up ("Sacrifice an Aura attached to this
    creature": Faunsbane Troll), at a sorcery's time, so before the attack (CR 602.5d):
    of the Roles come by each own turn, those that line's own logged uses have not taken
    by then. 1 where no line does, and where nobody counted it (HIGH)."""
    price = next(
        (
            one
            for one in card_leave_links(card)
            if one.role == "cost"
            and one.whose == "yours"
            and one.rider == ATTACHED
            and _WORN_AURA in one.narrowed
        ),
        None,
    )
    used = own_counts.on(card, price, board).own_use if price is not None else None
    if used is None:
        return 1.0
    out: dict[int, float] = {}
    for came, q in profile:
        for turn, there in token_stay(came, board, one_turn=False):
            out[turn] = out.get(turn, 0.0) + q * there
    kept = made = gone = 0.0
    come = dict(profile)
    for turn in sorted(out):
        made += come.get(turn, 0.0)
        gone += math.fsum(used.uses[turn - 1 : turn])
        kept += out[turn] * max(0.0, 1 - gone / made if made else 0.0)
    return kept / math.fsum(out.values())


def _made_small(link: BoostLink, card: dict, board: Board) -> Part:
    """What a Role that sets its creature's base power and toughness (a Cursed Role, CR
    111.10j) does, for as long as the creature stays (row :data:`CURSED_ROW`). On the
    card itself: the points of its own body taken, a loss. On a creature
    of yours of your choice, the card itself on the turns you have no other of the
    small band. On one of theirs (or one of either side's: aimed at theirs), or on each
    of theirs, what a round of the average creature of theirs is worth less."""
    noted: list[str] = []
    profile, once = _profile(link, card, board, noted)
    size = cast("tuple[int, int]", link.base_set)
    body = card_body(card)
    if link.who == "self" or (link.side == "yours" and _own_creature(link, card)):
        kind = ON_ITSELF
        less = (size[0] - (body.power or 0), size[1] - (body.toughness or 0))

        def alone(turn: int) -> float:
            if link.who == "self":
                return 1.0
            small = having.chance(_SMALL_ONE, 1, board, turn, out=True, itself=False)
            return 1 - (small or 0.0)

        value = (
            0.0
            if bp.kind_of(body) is None
            else sum(
                q * alone(t) * bp.step_of(SIDE, body, *less, t, stock=True)
                for t, q in profile
            )
        )
    elif link.side == "yours":
        return Part(AURA, link.unit, link.ability, word=TOKEN_WORD)
    else:
        kind = AURA
        less = functools.partial(_smaller, less=functools.partial(_down_to, size))
        value = _while_theirs_stays(profile, board, less)
        if link.who == GROUP:
            each = dict.fromkeys((t for t, _q in profile), 0.0)
            for t in each:
                each[t] = sum(n * p for n, p in board.spread("theirs", t, out=True))
            rows = tuple((t, q * each[t]) for t, q in profile)
            value = board.opponents * _while_theirs_stays(rows, board, less)
    value *= chance(_as_life(link), note=noted.append)
    if not value:
        word = NO_GAIN if profile else NO_USE
        return Part(kind, link.unit, link.ability, word=word)
    part = Part(
        kind,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=_inputs(board, kind, profile, noted, link, once=once),
        marks=(UNREAD_SHARE,),
    )
    return qp.marked(part, qp.row(CURSED_ROW))


def _equips(
    mana: int,
    first: int,
    arrived: Mapping[int, float],
    out: tuple[tuple[int, float], ...],
    board: Board,
) -> float:
    """:func:`_asked`'s sum: ``mana`` a equip, ``first`` 1 where the first is paid."""
    return mana * sum(
        equips * tapped_price_on(turn, "use")
        for turn, equips in _equips_by_turn(first, arrived, out, board)
    )


def _moved_for_nothing(card: dict, board: Board, turn: int) -> float:
    """The chance that a line of the card puts an Equipment of yours on a creature for
    nothing at each combat of yours ("At the beginning of combat on your turn, attach
    target Equipment you control to up to one target creature you control"): no equip of
    the Equipment it makes is paid for on own turn ``turn`` then. By what the line waits
    for (a Class's level)."""
    free = (
        gates.by_turn(link, card, board)[1](turn)
        for link in card_boost_links(card)
        if link.verb == "Attach"
        and link.moves == "another"
        and link.side == "yours"
        and link.step == "BeginCombat"
    )
    return max(free, default=0.0)


def _equips_by_turn(
    first: int,
    arrived: Mapping[int, float],
    out: tuple[tuple[int, float], ...],
    board: Board,
) -> tuple[tuple[int, float], ...]:
    """The equips paid for on each turn (:data:`EQUIPS`)."""
    hazard = 1 - board.survives_creature[1]
    return tuple(
        (
            turn,
            _count(board, turn)["p_at_least_1"]
            * (first * arrived.get(turn, 0.0) + hazard * (w - arrived.get(turn, 0.0))),
        )
        for turn, w in out
    )


def equips_paid(card: dict, unit: str, board: Board) -> float | None:
    """How often the equip of the unit named ``unit`` (CR 702.6a) is paid for over a
    game (:data:`EQUIPS`), each face of a card with two on its own casts: how often a
    price of it that is no mana is. ``None`` where the unit is no attach of the card's
    own, or its creature's gain has no number."""
    rows = _equips_of(card, unit, board)
    return None if rows is None else sum(equips for _turn, equips in rows[1])


def equips_share(card: dict, unit: str, board: Board) -> float | None:
    """The equips the line's own count holds (:func:`equips_paid`) over those the
    number's own reading pays for (the first with a creature there, one more each time
    its creature left); ``None`` where either is nothing."""
    rows = _equips_of(card, unit, board)
    if rows is None:
        return None
    ours = sum(equips for _turn, equips in rows[0])
    return sum(equips for _turn, equips in rows[1]) / ours if ours else None


def _equips_of(card: dict, unit: str, board: Board) -> tuple[Rows, Rows] | None:
    """(the number's own equips of the unit named ``unit``, those at its count), by own
    turn; ``None`` where the unit is no attach of the card's own, or its creature's gain
    has no number."""
    from mtg_utils._analysis.links import faces

    halves = [(half.card, half.board) for half in faces.reads(card, board)]
    for one, on in halves or [(card, board)]:
        links = card_boost_links(one)
        statics = _bearer_statics(one)
        paid = any(
            lk.unit == unit and _moves_on(lk) and lk.delivery.startswith("activated")
            for lk in links
        )
        if paid and statics and _attached_kind(one) == EQUIPMENT:
            out, _once = _profile(statics[0], one, on, [])
            link = next(lk for lk in links if lk.unit == unit)
            ours = _equips_of_its_bearer(one, on, out)
            return ours, own_counts.level(own_counts.on(one, link, on), ours)
    return None


def _equips_at_count(
    link: BoostLink, card: dict, board: Board, out: tuple[tuple[int, float], ...]
) -> tuple[tuple[int, float], ...]:
    """The equips by ``link`` paid for on each turn (:func:`_equips_by_turn`), at the
    line's own count where ``board`` reads one, else but for the turns on which the
    Equipment puts itself on a newcomer (:func:`_put_on_a_newcomer`)."""
    free = _put_on_a_newcomer(card, board, out)
    ours = tuple(
        (turn, equips * (1 - free.get(turn, 0.0)))
        for turn, equips in _equips_of_its_bearer(card, board, out)
    )
    return own_counts.level(own_counts.on(card, link, board), ours)


def _put_on_a_newcomer(
    card: dict, board: Board, out: tuple[tuple[int, float], ...]
) -> dict[int, float]:
    """The share of each own turn it is out on which a trigger of the Equipment's own
    puts it on a creature that has just come (``boosts``' newcomer): an equip needed
    that turn is not paid for. None on a card without one."""
    came: dict[int, float] = {}
    for link in card_boost_links(card):
        if _moves_on(link) and link.delivery.startswith("triggered"):
            uses = () if link.own_moment else _profile(link, card, board, [])[0]
            for turn, q in uses:
                came[turn] = came.get(turn, 0.0) + q
    return {turn: min(1.0, came.get(turn, 0.0) / w) for turn, w in out if w and came}


def _equips_of_its_bearer(card: dict, board: Board, out: Rows) -> Rows:
    """:func:`_equips_by_turn` of the card's own arrivals: none paid for the first where
    its arrival puts it on."""
    arrived = dict(arrival_rows(card, board))
    return _equips_by_turn(0 if _put_on(card) else 1, arrived, out, board)


def _put_on(card: dict) -> bool:
    """Whether the card's own arrival attaches it at no further cost."""
    brought = _own_bearer(card) and not _bearer_paid(card)
    return brought or any(
        _moves_on(lk) and lk.own_moment for lk in card_boost_links(card)
    )


def _asked(
    link: BoostLink,
    card: dict,
    board: Board,
    out: tuple[tuple[int, float], ...],
) -> float:
    """The mana an equip asks that had a use, over a game: ``c sum_u P1(u) [f
    a(u) + h (w(u) - a(u))] use(u)`` (the design's 2.5, stated until M-E):
    the first equip with a creature there on the turn it arrives (``f`` 0
    where its own arrival attaches it at no further cost), one more each turn its
    creature
    left (``h``, the board's first-turn creature hazard), each mana at the
    seam's forced share (decision 24)."""
    if not link.delivery.startswith("activated") or not link.mana_in:
        return 0.0
    return link.mana_in * sum(
        equips * tapped_price_on(turn, "use")
        for turn, equips in _equips_at_count(link, card, board, out)
    )


def equip_mana(card: dict, board: Board) -> float:
    """The mana an Equipment's equips ask that had a use (:func:`_asked`, the cheapest
    equip of mana) over the turns it is out, for a boost its creature gets by a trigger
    or an ability of the Equipment: it must be on a creature for that as for a static's
    (CR 301.5c, 702.6a)."""
    out = turn_weights(printed_value(card), board, stays_as(card))
    moves = [lk for lk in card_boost_links(card) if _moves_on(lk)]
    return _of_its_equips(
        [(lk, _asked(lk, card, board, out)) for lk in moves], card, board
    )


def _of_its_equips(
    each: Sequence[tuple[BoostLink, float]], card: dict, board: Board
) -> float:
    """What an Equipment's equips ask together, ``each`` with what it asks by itself. Of
    two ("Equip Pirate {1}", "Equip {2}") the log counts, both were paid: they add, and
    one it does not list is paid for what the counted ones leave of the number's own
    equips. With none counted the cheapest is every equip."""
    asked: dict[str, float] = {}  # one line's links (+1/+1, a keyword) are one equip
    for lk, mana in each:
        if mana:
            asked[lk.unit] = min(mana, asked.get(lk.unit, mana))
    paid = {
        lk.unit: lk
        for lk, _mana in each
        if _moves_on(lk) and lk.delivery.startswith("activated")
    }
    counted = {
        unit
        for unit, lk in paid.items()
        if own_counts.on(card, lk, board).own_use is not None
    }
    if len(paid) == 1 or not counted:
        return min(asked.values(), default=0.0)
    out = turn_weights(printed_value(card), board, stays_as(card))
    ours = sum(n for _turn, n in _equips_of_its_bearer(card, board, out))
    made = sum(
        n
        for unit in counted
        for _turn, n in _equips_at_count(paid[unit], card, board, out)
    )
    left = max(0.0, 1 - made / ours) if ours else 0.0
    rest = [mana for unit, mana in asked.items() if unit not in counted]
    return sum(mana for unit, mana in asked.items() if unit in counted) + (
        left * min(rest, default=0.0)
    )


def _turned_over(link: BoostLink, card: dict) -> bool:
    """Whether the line that attaches the card turns it over first."""
    from mtg_utils._analysis.links.back_face import turns_over

    at = gates.unit_of(card, link)
    return at is not None and turns_over(at[0].units[at[1]])


def _mirror(link: BoostLink, card: dict, board: Board, kind: str) -> Part:
    """An attach of the card itself: its statics' worth (its facts are their
    copy), counted once on them (:func:`boosted`), and an equip's asked mana."""
    statics = _bearer_statics(card)
    parts = [link_boosted(lk, card, board) for lk in statics]
    sized = [p for p in parts if p.value or p.life]
    if not sized:
        # a static that hands a triggered ability out is that line's own, not the
        # attach's: the equip falls to what its creature gets from it
        word = next(
            (p.word for p in parts if p.word and p.word != TRIGGER_KEYWORD_HELD),
            NOTHING_HELD,
        )
        if word == NOTHING_HELD and kind == AURA and link.delivery == "activated":
            word = MOVES_ITSELF
        if word == NOTHING_HELD and _turned_over(link, card):
            word = TURNED_OVER
        return Part(kind, link.unit, link.ability, word=word)
    if kind == AURA and link.graveyard and link.delivery == "activated":
        return _put_back(link, card, board, statics)
    asked = 0.0
    inputs = [row for p in sized for row in p.inputs]
    if kind == EQUIPMENT:
        out, _once = _profile(statics[0], card, board, [])
        asked = _asked(link, card, board, out)
    if asked:
        inputs += [(EQUIPS, STATED), (EQUIP_PRICE, STATED)]
    marks = [m for p in sized for m in p.marks] + [EQUIP_MIRROR]
    return Part(
        kind,
        link.unit,
        link.ability,
        value=sum(p.value for p in sized),
        life=sum(p.life for p in sized),
        status=qp.QUICK if any(p.status == qp.QUICK for p in sized) else STATED,
        inputs=tuple(dict.fromkeys(inputs)),
        marks=tuple(dict.fromkeys([*marks, *([EQUIP_ASKED] if asked else [])])),
        asked=asked,
    )


def _put_back(
    link: BoostLink, card: dict, board: Board, statics: Sequence[BoostLink]
) -> Part:
    """An Aura's own ability that returns it from the graveyard attached to a creature
    (Gryff's Boon; row :data:`BACK_ROW`): its statics' stock once more from each turn it
    is returned on, a creature named by its kind there at the condition value; the mana
    it asks is its own negative figure, as an equip's."""
    noted: list[str] = []
    back, once = _profile(link, card, board, noted)
    fits = board.conditional if link.narrowed else 1.0
    fits *= chance(_as_life(link), note=noted.append)
    value = sum(
        _on_creature(one, board, back, stocks=True)
        + sum(share * _the_turn_it_comes(one, turn, board) for turn, share in back)
        for one in statics
    )
    asked = link.mana_in * sum(w * tapped_price_on(turn, "use") for turn, w in back)
    part = Part(
        AURA_BACK,
        link.unit,
        link.ability,
        value=value * fits,
        inputs=_inputs(board, AURA, back, noted, link, once=once),
        marks=(EQUIP_ASKED,),
        asked=asked,
    )
    return qp.quick(part, qp.row(BACK_ROW))


# ── one link, one card ───────────────────────────────────────────────────────────


def _inputs(
    board: Board,
    kind: str,
    profile: tuple[tuple[int, float], ...],
    noted: list[str],
    link: BoostLink,
    *,
    once: bool,
) -> tuple[tuple[str, str], ...]:
    """A sized part's inputs, each with its own status."""
    here = MEASURED if _measured(board) else CARRIED
    rows: list[tuple[str, str]] = [(STEP, STATED), (STOCKS, here)]
    if kind == ANTHEM:
        rows = _static_rows(link, profile, here)
    if kind == ON_ITSELF or (kind in (ITSELF, ENTERS) and link.keywords):
        # its own body: no share of your creatures is read
        rows = [
            r
            for r in _static_rows(link, profile, here, stocks=kind != ON_ITSELF)
            if r[0] != KEYWORD_SHARE
        ]
    if kind == ARRIVING_KIND:
        rows += [(ARRIVALS_READ, here), (MIX, here), *narrowed_rows(link, board)]
    if kind in (AURA, EQUIPMENT):
        rows = [*_static_rows(link, profile, here, stocks=kind == AURA)]
        rows.append((ON_AVERAGE, STATED))
    last = bp.rated_turns()
    if any(t > last for t, _q in profile) or kind == ENTERS:
        rows.append((TAIL, STATED))
    if kind in (ANOTHER, GROUP, ANTHEM, AURA, EQUIPMENT):
        rows += [(MIX, here), (COUNT, MEASURED if _measured(board) else STATED)]
        if kind not in (AURA, EQUIPMENT):
            rows += narrowed_rows(link, board)
    if kind == ITSELF and not once:
        rows.append((INDEPENDENT, STATED))
    rows += [
        (name, input_status(name, board, _as_life(link)) or STATED)
        for name in dict.fromkeys(noted)
    ]
    return tuple(dict.fromkeys(rows))


def _static_rows(
    link: BoostLink,
    profile: tuple[tuple[int, float], ...],
    here: str,
    *,
    stocks: bool = False,
) -> list[tuple[str, str]]:
    """A sized static's own inputs (on a group; on the creature it is
    attached to): the rents' band difference (an Aura's: the stocks', ``stocks``)
    (stated, decision 29) where its P/T or kind changes, the granted keywords'
    rents or stocks (stated, decision 30) and your creatures' shares without
    them."""
    rows: list[tuple[str, str]] = []
    columns = _columns(link)
    if (link.power or 0) + (link.toughness or 0) > 0 or _to_kind(link):
        rows += (
            [(STEP, STATED), (STOCKS, here)]
            if stocks
            else [
                (TURN_STEP, STATED),
                (RENTS, here),
            ]
        )
    if columns:
        held = KEYWORD_STOCKS if stocks else KEYWORD_RENTS
        rows += [(KEYWORD_READ, STATED), (held, here), (KEYWORD_SHARE, here)]
        if link.narrowed:
            rows.append((NARROWED_KEYWORD_SHARE, STATED))
        if any(
            bp.keyword_status(SIDE, column, turn) == STATED
            for turn, _w in profile
            for column in columns
            if column != _REACH
        ):
            rows.append((CAUTIOUS, STATED))
    return rows


#: The counts read as none or ONE (row :data:`ONE_ROW`).
_NONE_OR_ONE = (
    how_many.SOME,
    how_many.LOST_LIFE,
    how_many.LAND_CAME,
    how_many.ON_IT,
    how_many.ANY_OF,
    how_many.ATTACHED_IT,
)
ONE_ROW = "R2B.G1"
#: The row of "whenever this creature attacks, untap target attacking creature".
ATTACKER_UNTAPPED_ROW = "R2B.untapped.p2"
ATTACKER_UNTAPPED = "an attacking creature its Equipment or Aura untaps"
COUNT_AS_ONE = "a counted boost: a count nobody holds, read as none or one"
#: A count under a condition nobody counts, and a share of them on the one value.
COUNT_IF_ROW = "R2B.G2"
#: The row of a condition that asks several of a thing.
FURTHER_ROW = "R2B.G3"
#: The row of a narrowing no measured cell holds, and what it reads.
PART_ROW = "R2B.G4"
#: The row of as many tokens as the X paid for the card.
X_TOKENS_ROW = "R2B.G7.p1"
#: The row of a token that makes its creature a 1/1.
CURSED_ROW = "R2B.cursed.p1"
#: The creature you give up least with, where you must make one of yours smaller.
_SMALL_ONE = "Creature & Power:LE:2"
#: The row of reach given to a creature for good.
REACH_ROW = "R2B.reach.p1"


#: The row of a static on the kind of the card's own tokens.
OWN_TOKENS_ROW = "R2B.G4b.p2"
#: The input of a static that reaches the tokens its own card makes.
ITS_TOKENS = "the tokens the card makes itself, by the token count"
#: A static's tokens are left out where nobody counts whether its condition holds: it
#: asks several things, and one condition value is far too much (ruling G3).
TOKENS_UNREAD = (
    "its tokens' boost is left out: a condition asking several things nobody counts"
)
OWN_TOKENS = "a static on a kind few decks play: on the card's own tokens of it"
#: The row of a counter placed by one of the two arms of an "if ... otherwise".
ARM_ROW = "R2B.G2.p2"
ONE_ARM = "a placement its ability's other arm opens: from its second use on"
#: What solves a Case, in the `things` of :data:`FURTHER_ROW`.
_A_CASE = "a Case: "
IF_SOLVED = "a solved Case's ability: at the condition value for what solves it"
#: The row of a mana price on a trigger, its share of the firings paid.
PRICED_ROW = "R2B.G9"
MANA_PRICE = "a mana price on its trigger: paid at the condition value"
#: The row of an ability an Aura hands the creature it is on.
HANDED_ROW = "R2B.G9b"
HANDED = "an activated ability an Aura hands its creature: used as its own"
PART_OF_THEM = "a narrowing no cell holds: at the share it names"
REACH_GIVEN = "reach given for good: the blocks of fliers it adds"
MADE_SMALL = "a Role that makes its creature a 1/1"
X_TOKENS = "as many tokens as the X its card was cast for"
FURTHER = "a condition that asks several of a thing, once more a further one"


def count_word(link: BoostLink) -> str:
    """Why a counted link whose count a key names reads 0, ``""`` where the
    board carries it (:data:`_READ_COUNTS`)."""
    key = link.counts
    if key in (how_many.SPENT, how_many.POWER_OVER):
        return ""  # the card's own cost, or its own power, answers
    if key in _READ_COUNTS or key.startswith((_BASIC, *_ANSWERED)):
        return ""
    if key.startswith(how_many.NEW):
        return "" if how_many.answered(key, LIMITED) else COUNT_KIND
    if key.startswith(having.YOURS):
        kind = _kind_counted(key)[0]
        there = having.chance(kind, 1, LIMITED, 1, out=False, itself=False)
        known = there is not None or how_many.counted_arms(kind, LIMITED)
        return "" if known else COUNT_KIND
    if key in _THEIRS_COUNTS or key.startswith("theirs:"):
        return COUNT_THEIRS
    return COUNT_TYPE


def at_level(link: BoostLink, level: int) -> BoostLink:
    """``link`` with its counted amount fixed at ``level``: that many counters,
    or that many times its change per one beside what it changes anyway
    ("+X/+1")."""
    if link.held == COUNTER:
        times = max(link.count_per) // max(link.power or 0, link.toughness or 0, 1)
        return replace(link, amount="fixed", count=level * (times or 1), counts="")
    per_p, per_t = link.count_per
    return replace(
        link,
        amount="fixed",
        power=per_p * level + (link.power or 0),
        toughness=per_t * level + (link.toughness or 0),
        counts="",
    )


def _kind_counted(key: str) -> tuple[str, bool]:
    """(the kind, whether it says "other") of a kind's key (``having.YOURS``)."""
    others = key.startswith(having.OTHERS)
    return key.removeprefix(having.OTHERS if others else having.YOURS), others


def _levels_on(
    link: BoostLink, card: dict, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """A count's levels on own turn ``turn`` (``how_many.levels_of``): an amount the
    card itself states read here, and the card counted among what it counts where it
    stands and is of the kind."""
    if link.counts == how_many.PAID_X:
        return how_many.x_paid(link.x_other, link.x_symbols, board, turn)
    if link.counts == how_many.POWER_OVER:
        return how_many.power_over(card_body(card).power or 0, board)
    if link.counts == how_many.SPENT:
        cost = _face_cost(link, card)
        other, symbols = int(_cost_value(cost)), cost.count("{X}")
        if not symbols:
            return ((other, 1.0),)
        paid = how_many.x_paid(other, symbols, board, turn)
        return tuple((n * symbols + other, share) for n, share in paid)
    return held_levels(link.counts, link, card, board, turn)


def held_levels(
    key: str, link: BoostLink | LifeLink, card: dict, board: Board, turn: int
) -> tuple[tuple[int, float], ...]:
    """:func:`_levels_on` for a count's ``key`` on any family's link (its record and use
    facts read by name)."""
    link = cast("BoostLink", link)
    if key == having.OWN_COUNTERS and link.own_death and not stated_amount(key, card):
        return _grown_by(card, board)
    if key.startswith(having.OWN):
        said = ((stated_amount(key, card), 1.0),)
        return how_many.at_least_one(said, key, card)
    there = not (link.own_death or link.graveyard or link.from_hand)
    out = there and _own_creature(link, card)
    itself = False
    if there and key.startswith(having.YOURS):
        kind, _others = _kind_counted(key)
        tokens = tuple(t for t in kind.split(_AND) if t != having.CREATURE)
        itself = is_named(tokens, link, card)
    elif there and key.startswith(how_many.PERMANENT):
        # "the number of Shrines you control" on a Shrine: never none of them
        itself = is_named((key.removeprefix(how_many.PERMANENT),), link, card)
    held = how_many.levels_of(
        key, card, board, turn, out=out, itself=itself, asker=link if there else None
    )
    if _asks_for_some(key, link, card):
        some = math.fsum(share for n, share in held if n)
        held = tuple((n, share / some) for n, share in held if n) if some else held
    return how_many.at_least_one(held, key, card)


def _asks_for_some(key: str, link: BoostLink | LifeLink, card: dict) -> bool:
    """Whether the uses of ``link`` are its line's own count of the turns that met its
    condition, and that condition asks for some of what ``key`` counts ("if you've drawn
    more than one card this turn, put X +1/+1 counters ... where X is the number of
    cards you've drawn this turn minus one", CR 603.4): none is no amount of such a
    use."""
    counted = getattr(link, "own_use", None)
    at = gates.unit_of(card, link) if counted is not None and counted.holds else None
    if at is None:
        return False
    asked = gates.conditions_of_the_line(at[0].units[at[1]])
    sides = (getattr(getattr(one, "lhs", None), "qty", None) for one in asked)
    # (the last part of a key is what it counts: "one less than the cards drawn")
    named = {how_many.key_of(qty) for qty in sides if qty is not None} - {""}
    return any(key == one or key.endswith(f":{one}") for one in named)


def its_own_statics(
    card: dict, board: Board, turn: int
) -> tuple[float, frozenset[str]]:
    """(the power, the keywords) the card's own unconditional statics give the card
    itself as it attacks on own turn ``turn`` (CR 611.3a): "gets +1/+0 for each other
    creature you control" at the counted number there (Leonardo, Big Brother),
    "attacking creatures you control have double strike" (Raphael, the Nightwatcher).
    One that sizes its printed body (:func:`_its_body`) is the body's; one under a
    condition is not read (LOW)."""
    power, keywords = 0.0, set()
    for link in card_boost_links(card):
        if link.held != STATIC or link.conditional or link.side != "yours":
            continue
        if read_by_its_body(link, card) or not _own_creature(link, card):
            continue
        group = link.who == GROUP and not link.others
        kind = tuple(t for t in link.narrowed if t != _ATTACKING)
        if not (link.who == "self" or (group and is_named(kind, link, card))):
            continue
        keywords.update(link.keywords)
        if link.amount == "counted":
            each, _toughness = link.count_per
            levels = _levels_on(link, card, board, turn)
            power += sum(each * level * share for level, share in levels)
        power += link.power or 0
    return power, frozenset(keywords)


def _grown_by(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """How many +1/+1 counters a creature that enters with none has as it dies: those
    its own abilities place on it a stay (row :data:`COUNT_ROW`; either: a stay cut
    short has fewer, one that lasts more), between the two whole numbers around it."""
    placed = sum(
        link_boosted(lk, card, board).events
        for lk in card_boost_links(card)
        if (lk.held, lk.counter, lk.who) == (COUNTER, "P1P1", "self")
    )
    came = sum(share for _turn, share in arrival_rows(card, board))
    each = placed / came if came else 0.0
    return ((int(each), 1 - each % 1), (int(each) + 1, each % 1))


def grown_at_its_end(link: object, card: dict, board: Board) -> float:
    """The +1/+1 counters its own lines put on a creature by the time a line of its own
    end counts its power (:func:`_grown_by`): "when this creature dies", or an ability
    that gives it up. 0 for a line used while it stays, whose power is read as printed
    (LOW)."""
    ends = getattr(link, "own_death", False) or getattr(link, "gives_up", False)
    return sum(n * share for n, share in _grown_by(card, board)) if ends else 0.0


def stated_amount(key: str, card: dict) -> int:
    """An amount the card itself states (``having.OWN``): its printed power or
    toughness, or the +1/+1 counters it enters with (what it gains later unread: LOW);
    0 for a body with none printed (CR 107.1b: never below 0)."""
    body = card_body(card)
    if key == having.OWN_COUNTERS:
        return sum(
            lk.count or 0
            for lk in card_boost_links(card)
            if lk.enters_with and lk.who == "self" and lk.amount == "fixed"
        )
    printed = body.power if key == having.OWN_POWER else body.toughness
    return max(0, printed or 0)


def count_levels(
    link: BoostLink, card: dict, board: Board, when: When | None = None
) -> dict[int, dict[int, float]]:
    """A counted amount's levels, each with its share of every own turn the card can
    be out (:func:`_levels_on`), times ``when``'s. Of an ability read at its own count
    the turns with something to count alone: nobody pays for nothing, so each use of the
    count had it."""
    levels: dict[int, dict[int, float]] = {}
    for turn, _w in turn_weights(printed_value(card), board, stays_as(card)):
        there = 1.0 if when is None else when(turn)
        for level, share in _levels_on(link, card, board, turn):
            if share:
                levels.setdefault(level, {})[turn] = share * there
    paid_for = _is_counted(link) and link.delivery == "activated"
    if paid_for and 0 in levels and not _gives_at_none(link):
        none = {t: q / when(t) if when else q for t, q in levels.pop(0).items() if q}
        for shares in levels.values():
            shares.update({t: q / (1 - none.get(t, 0.0)) for t, q in shares.items()})
    return levels


def _gives_at_none(link: BoostLink) -> bool:
    """Whether a counted boost changes something at a count of none too ("+X/+1", a
    keyword); a counter's own size is not that."""
    return link.held != COUNTER and bool(link.power or link.toughness or link.keywords)


def by_level(
    link: BoostLink,
    card: dict,
    board: Board,
    read: Callable[[int, When | None], Part],
    when: When | None = None,
) -> tuple[list[tuple[float, Part]], list[Part]]:
    """``read(level, its turns)`` over a count's levels: (each level's part as if the
    count stood there on every turn, beside its share of turns) and the parts read on
    each level's own turns, the levels that move nothing left out."""
    whole: list[tuple[float, Part]] = []
    held: list[Part] = []
    base = _gives_at_none(link)
    for level, shares in sorted(count_levels(link, card, board, when).items()):
        if not level and not base:
            continue
        part = read(level, None)
        whole.append((sum(shares.values()), part))
        if part.value or part.life:
            there = read(level, lambda turn, s=shares: s.get(turn, 0.0))
            held.append(on_its_turns(part, there, COUNT_ROW))
    return whole, held


def _asks_its_count(link: BoostLink) -> bool:
    """Whether the count itself answers the link's condition, none being counted where
    it does not hold: the cards drawn this turn less one, "if you've drawn more than one
    card this turn"; how far a dead creature's power is over the card's own, "if it had
    power greater"."""
    if link.counts == how_many.POWER_OVER:
        return link.condition == "QuantityComparison[Power]"
    less, _bar, rest = link.counts.removeprefix(how_many.PLUS).partition(":")
    return (
        rest == how_many.DRAWN
        and link.condition == "QuantityComparison[CardsDrawnThisTurn]"
        and tuple(link.condition_reads) == (("threshold", 1 - int(less)),)
    )


def on_its_creature(card: dict, board: Board) -> When:
    """The share of the turns an Aura would be out as any permanent on which the
    creature it enchants is still there (CR 704.5m): the creature's stay over the
    permanent's, by the card's own arrivals."""
    came = arrival_rows(card, board)
    last = min(len(board.survives_other), len(board.survives_creature)) - 1
    if board.own_stay:  # its own stay ended with its creature
        return lambda _turn: 1.0

    def there(turn: int) -> float:
        # past the last measured step, the last (stated)
        since = [(min(turn - c, last), w) for c, w in came if c <= turn]
        out = sum(w * board.survives_other[n] for n, w in since)
        kept = sum(w * board.survives_creature[n] for n, w in since)
        return kept / out if out else 0.0

    return there


def on_the_wearer(link: BoostLink, card: dict) -> tuple[BoostLink, str] | None:
    """An ability's one-turn boost of the creature that wears an attachment, read as one
    on a creature of yours, and the kind of permanent that must be out for one to wear
    it (:func:`having.chance`): none for an Aura's or an Equipment's own ability, or
    where the card brings the attachment on a creature; ``None`` for a boost held
    longer."""
    if link.held != TURN or link.granted:
        return None
    easy = replace(
        link, who="one", side="yours", bearer_is=(), narrowed=(), handed=True
    )
    links = card_boost_links(card)
    if any(_attached(lk) for lk in links) or any(lk.token_attached for lk in links):
        return easy, ""
    return easy, _WORN[("HasAttachment:Equipment",)] if link.bearer_is else ""


def things_asked(link: BoostLink) -> int:
    """How many things a condition nobody counts asks (row :data:`FURTHER_ROW`, its
    ``things``); 0 where the row does not name it, or another player meets it."""
    if link.opponent_decides or link.parked or link.branch:
        return 0
    return int(qp.row(FURTHER_ROW)["things"].get(link.condition, 0))


def at_things(read: Part, things: int) -> Part:
    """``read``, a link's reading as if its condition held, times the one condition
    value once for each of the ``things`` it asks."""
    for _thing in range(things):
        read = qp.quick(read, qp.row(FURTHER_ROW))
    return read


def _count_while(link: BoostLink, card: dict, board: Board, when: When | None) -> Part:
    """A counted link under a condition: the same count with the condition met, on the
    counted chance it is (:func:`holding`), else times the one condition value (row
    :data:`COUNT_IF_ROW`)."""
    none = Part(
        _kind_of_link(link, card), link.unit, link.ability, word=COUNT_CONDITION
    )
    if link.opponent_decides:
        return none
    free = answered(link)
    read = _counted_part(free, card, board, when)
    if not read.value:
        return read
    if (held := holding(link, card, board)) is not None:
        return on_its_turns(read, _counted_part(free, card, board, both(when, held)))
    if not qp.admits(link):
        return none
    least = max((n for key, n in link.condition_reads if key == "threshold"), default=1)
    for _further in range(1, least):
        # "if you control four or more": once more a further thing
        read = qp.quick(read, qp.row(FURTHER_ROW))
    return qp.quick(read, qp.row(COUNT_IF_ROW))


def _counted_part(
    link: BoostLink, card: dict, board: Board, when: When | None = None
) -> Part:
    """A counted link's reading (the quick pass, batch Q6a; decision 81): the
    family's own reading of the link at each level of its count, on that level's
    share of each turn (:func:`by_level`), QUICK PASS (row
    :data:`COUNT_ROW`); 0 with its word where the count is one no board read
    carries or every level reads 0 (the word of the likeliest level)."""
    kind = _kind_of_link(link, card)
    word = count_word(link)
    if link.counts == having.OWN_COUNTERS and _attached(link) and bestow_cost(card):
        # the counters come alike to the Aura and to the creature the card is when
        # cast so, which brings its own body beside them
        return Part(kind, link.unit, link.ability, word=BESTOWED_NO_MORE)
    if not word and link.counts.startswith(having.YOURS):
        # the board's own composition, never limited's (G471 (2))
        yours = _kind_counted(link.counts)[0]
        there = having.chance(yours, 1, board, 1, out=False, itself=False)
        if there is None and not how_many.counted_arms(yours, board):
            word = COUNT_KIND
    elif word == COUNT_KIND and link.counts.startswith(having.YOURS):
        # no file holds the kind on any board: ONE of it (row :data:`ONE_ROW`)
        return _counted_part(replace(link, counts=how_many.SOME), card, board, when)
    if (
        not word
        and link.counts.startswith(how_many.NEW)
        and link.counts not in (how_many.SPENT, how_many.POWER_OVER)
        and not how_many.answered(link.counts, board)
    ):
        word = COUNT_KIND
    if word:
        return Part(kind, link.unit, link.ability, word=word)
    if link.conditional and not _asks_its_count(link):
        return _count_while(link, card, board, when)
    link = answered(link)
    if link.who == GROUP and link.counts.startswith(how_many.ATTACHED_IT):
        # what is attached is attached to one creature of the group, not to each
        one_of = at_level(link, 1)
        when = both(
            when,
            lambda turn: 1 / max(1.0, group_reach(one_of, card, board, turn)[0]),
        )
    if link.held == COUNTER and link.who == "self" and not link.enters_with:
        # counters it goes on getting on its own body: ONE walk, each use placing that
        # turn's count. Level by level, each would start from the printed body, and the
        # levels' sum pass the same counters always placed (G479)
        one = at_level(link, 1)
        if _grows(one, card, board) or not _profile(one, card, board, [])[1]:
            levels = count_levels(link, card, board)
            grown = link_boosted(
                one,
                card,
                board,
                when,
                lambda turn, _on: tuple(
                    (n, by.get(turn, 0.0)) for n, by in levels.items()
                ),
            )
            if grown.value:
                return levels_joined(link, kind, [grown])
    read, sized = by_level(
        link,
        card,
        board,
        lambda level, on: link_boosted(at_level(link, level), card, board, on),
        when,
    )
    if not sized:
        likeliest = sorted(read, key=lambda sp: -sp[0])
        word = next((p.word for _s, p in likeliest if p.word), NO_USE)
        return Part(kind, link.unit, link.ability, word=word)
    return levels_joined(link, kind, sized)


def _face_cost(link: BoostLink, card: dict) -> str:
    """The mana cost printed on the link's own face."""
    faces = card.get("card_faces") or (card,)
    face = next((f for f in faces if f.get("name") == link.card), card)
    return str(face.get("mana_cost") or "")


def x_counters(link: BoostLink, card: dict) -> BoostLink | None:
    """Counters an ``{X}`` you pay places, as a counted link of that X
    (``how_many.x_paid``): by the ability's own cost for an activated one, by its
    face's mana cost for a spell; ``None`` for any other link, and where the cost
    holds no ``{X}``."""
    if link.held != COUNTER or link.amount != "x" or link.verb == "MoveCounters":
        return None
    symbols, other = link.x_symbols, link.x_other
    if link.delivery == "spell":
        cost = _face_cost(link, card)
        symbols, other = cost.count("{X}"), int(_cost_value(cost))
    if not symbols:
        return None
    return replace(
        link,
        amount="counted",
        counts=how_many.PAID_X,
        x_symbols=symbols,
        x_other=other,
    )


def levels_joined(link: BoostLink, kind: str, sized: list[Part]) -> Part:
    """A count's levels, each on its own turns, as one part."""
    inputs = [row for p in sized for row in p.inputs]
    inputs.append((COUNT_LEVELS, STATED))
    if link.counts not in _YOUR_CREATURES and not _held_count(link):
        inputs.append((COUNT_AT_MEAN, STATED))
    part = Part(
        kind,
        link.unit,
        link.ability,
        value=sum(p.value for p in sized),
        events=sum(p.events for p in sized),
        status=STATED,
        inputs=tuple(dict.fromkeys(inputs)),
        marks=tuple(dict.fromkeys(m for p in sized for m in p.marks)),
        asked=sum(p.asked for p in sized),
        life=sum(p.life for p in sized),
        turns=tuple(row for p in sized for row in p.turns),
    )
    if link.counts.endswith(how_many.SOME):
        part = replace(part, marks=(*part.marks, how_many.SOME_IS_ONE))
    if link.counts.startswith(_NONE_OR_ONE):
        part = qp.marked(part, qp.row(ONE_ROW))
    return qp.marked(part, qp.row(COUNT_ROW))


# ── a bestowed casting and a shrink of theirs (batch B4c) ──────────────────────────


def bestow_cost(card: dict) -> float | None:
    """The mana value of the card's bestow cost (CR 702.103a), ``None`` for a card
    without one and for a cost that asks more than mana and evidence."""
    said = _bestow_said(card)
    return _cost_value(said[0]) if said else None


def _bestow_said(card: dict) -> tuple[str, int] | None:
    """(the mana, the evidence collected beside it) of the card's one bestow cost;
    ``None`` for a card without one, and for a cost of any other thing."""
    tree = _front_tree(card)
    costs = [a.cost for a in tree.card_alt_costs if a.kind == _BESTOW] if tree else []
    read = re.fullmatch(_BESTOW_PAID, str(costs[0])) if len(costs) == 1 else None
    return (read["mana"], int(read["evidence"] or 0)) if read else None


def _castings(
    card: dict, board: Board, statics: tuple[BoostLink, ...]
) -> Iterator[tuple[int, float, float]]:
    """(own turn, the card cast as a creature, the same card bestowed), points of win
    chance each, a game there and a creature of yours to enchant. Bestowed: the Aura's
    boost by the attached reading, the turn it comes included, then the printed body
    from the turn its bearer leaves (CR 702.103f; gone as it resolves, CR 702.103e), a
    creature's stay each."""
    on, body = bp.read_on(board), card_body(card)
    turns = [t for t, reach in enumerate(on.reaches) if t and reach]
    rents = {
        t: sum(points for _source, _part, points in bp.rents_on(body, on, t))
        for t in turns
    }

    def stays(since: int, value: float | None) -> dict[int, float]:
        rows = from_turn(since, on, "creature", 0, value, 1 / on.reaches[since])
        return {t: w for t, w in rows if w}

    worth = {
        since: sum(w * rents[t] for t, w in stays(since, printed_value(card)).items())
        for since in turns
    }
    for cast_on in turns:
        bearer = stays(cast_on, None)
        there = {t: w * on.reaches[cast_on] / on.reaches[t] for t, w in bearer.items()}
        # gone before it resolves (CR 702.103e) or later that turn: a creature too
        there[cast_on - 1] = 1.0
        after = sum(
            max(there[t - 1] - there.get(t, 0.0), 0.0)
            * worth[t]
            * on.reaches[t]
            / on.reaches[cast_on]
            for t in turns
            if t >= cast_on and t - 1 in there
        )
        # its share there as the turn began, of the turns a creature is there at its end
        now = _count(board, cast_on)["p_at_least_1"]
        boost = sum(
            share
            * (
                _average(lk, cast_on, stocks=True)
                + (_the_turn_it_comes(lk, cast_on, board) / now if now else 0.0)
            )
            for link in statics
            for share, lk in _at_each_count(link, card, board, cast_on)
        )
        yield cast_on, worth[cast_on], boost + after


def _at_each_count(
    link: BoostLink, card: dict, board: Board, turn: int
) -> list[tuple[float, BoostLink]]:
    """(share, ``link`` at that number) of a counted boost as it stands on own turn
    ``turn`` (LOW: a graveyard goes on filling after it); a fixed one as it is."""
    if link.amount != "counted":
        return [(1.0, link)]
    levels = _levels_on(link, card, board, turn)
    return [(share, at_level(link, n)) for n, share in levels if n and share]


def _bestowed(link: BoostLink, card: dict, board: Board) -> Part | None:
    """A bestow card's attached static: what its bestowed casting is worth ABOVE its
    creature casting (the body's own figure) on each own turn it is cast, where the
    bestow cost fits your mana and you have a creature: the better of the two, never
    both (decisions 156 and 167), never below 0. ``None`` where a side is unread."""
    cost = bestow_cost(card)
    statics = _bearer_statics(card)
    if (
        cost is None
        or bp.unread(card_body(card))
        or len({lk.unit for lk in statics}) != 1
        or any(
            count_word(lk) if lk.counts else _static_word(lk) or lk.amount == "counted"
            for lk in statics
        )
    ):
        return None
    rows = dict(arrival_rows(card, board))
    more = {
        turn: max(0.0, bestowed - creature)
        for turn, creature, bestowed in _castings(card, board, statics)
    }
    evidence = (_bestow_said(card) or ("", 0))[1]
    value = sum(
        share
        * _mana_fits(cost, board, turn)
        * _count(board, turn)["p_at_least_1"]
        * rare_conditions.evidence(evidence, turn)
        * more.get(turn, 0.0)
        for turn, share in rows.items()
    )
    if not value:
        return Part(AURA, link.unit, link.ability, word=BESTOWED_NO_MORE)
    part = Part(
        AURA,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=_inputs(board, AURA, tuple(rows.items()), [], link, once=True),
        marks=_anthem_marks(link),
    )
    read = qp.quick(part, qp.row(BESTOW_ROW))
    return qp.quick(read, qp.row(BESTOW_EVIDENCE_ROW)) if evidence else read


def _mana_fits(cost: float, board: Board, turn: int) -> float:
    """The share of games whose mana on own turn ``turn`` pays ``cost``: the mean split
    between the two whole amounts around it."""
    mana = board.on_turn(board.your_mana, turn)
    return sum(share for level, share in bp.split_levels(mana) if level >= cost)


def _host_leaves(link: BoostLink, card: dict) -> bool:
    """Whether an ability of the card's makes the creature it is attached to leave
    (``DeathLink.on_host``): the removal number's creature."""
    return link.held == ATTACHED and any(lk.on_host for lk in card_leave_links(card))


def shrinks(link: BoostLink) -> bool:
    """A fixed loss of POWER alone on creatures an opponent controls (or on any
    creature you target: aimed at theirs), for a turn, a round or while the source
    stays. A loss of toughness is the removal number's."""
    return (
        (link.power or 0) < 0
        and not link.toughness
        and link.amount == "fixed"
        and (
            link.side == "theirs"
            or (link.side == "either" and link.targeted and link.delivery != _SPELL)
        )
        and link.who in ("one", GROUP)
        and link.held in (TURN, NEXT_TURN, STATIC)
        and not (
            link.granted or link.parked or own_choice(link.option) or link.narrowed
        )
    )


def _shrinks_its_bearer(link: BoostLink, card: dict) -> bool:
    """An Aura's fixed loss of POWER alone on a creature of theirs: not one
    it makes leave, nor one it takes (yours from then on)."""
    return (
        (link.power or 0) < 0
        and not (link.toughness or link.keywords or link.bearer_is)
        and link.amount == "fixed"
        and link.side in ("theirs", "either")
        and link.held == ATTACHED
        and link.verb == _STATIC_VERB
        and link.who == "bearer"
        and not (link.conditional or link.granted or link.parked)
        and not (_host_leaves(link, card) or any(map(_stolen, trees_for(dict(card)))))
    )


def _on_their_creature(link: BoostLink, card: dict, board: Board, when: When) -> float:
    """The worth of an Aura's loss of power: from each turn it is cast with a creature
    of theirs to enchant, a round of that creature's lesser size (:func:`_weaker`) for
    as long as it stays, as a creature of yours does."""

    lost = -(link.power or 0)
    return _while_theirs_stays(
        arrival_rows(card, board), board, lambda t: when(t) * _weaker(t, lost)
    )


def _while_theirs_stays(
    rows: tuple[tuple[int, float], ...], board: Board, worth: Callable[[int], float]
) -> float:
    """``worth`` a round on a creature of theirs, from each turn of ``rows`` with one of
    theirs there to put it on, for as long as that creature stays."""
    on, total = bp.read_on(board), 0.0
    for came, share in rows:
        turns = from_turn(came, on, "creature", 0, None, 1 / on.reaches[came])
        total += (
            share
            * board.at_least("theirs", 1, came)
            * sum(w * worth(t) for t, w in turns if w)
        )
    return total


def _weaker(turn: int, lost: int) -> float:
    """What a round of own turn ``turn`` is worth to its controller less for a creature
    of theirs that has ``lost`` less power (:func:`_smaller`). More than its power is no
    matter (CR 510.1a: it deals none)."""
    return _smaller(turn, lambda each: (min(each, lost), 0))


def _down_to(size: Gain, each: float) -> tuple[float, float]:
    """The power and toughness a creature with ``each`` of both has over ``size``."""
    return max(0, each - size[0]), max(0, each - size[1])


def _smaller(turn: int, less: Callable[[float], tuple[float, float]]) -> float:
    """What a round of own turn ``turn`` is worth to its controller less for a creature
    of theirs that ``less`` (its power, read as half of the two together) takes power
    and toughness from: the points taken, measured on the same creature on their side,
    over the average creature's sizes."""
    cell = boost_inputs()["mix"]["board"][_turn_key(turn)]
    total = 0.0
    for fly, size, share in sizes_in(cell, turn):
        power, toughness = less(size / len((bp.POWER, bp.TOUGHNESS)))
        step = bp.step_at("theirs", fly, size, -power, -toughness, turn)
        total += share * max(-step, 0.0)
    return total


def _shrunk(link: BoostLink, card: dict, board: Board, on: When | None = None) -> Part:
    """A shrink's worth to you, points of win chance: at each use, what the creature it
    reaches is worth less to its controller (:func:`_weaker`) for as long as it lasts: a
    whole round until your next turn or under a static, half until end of turn."""
    noted: list[str] = []
    kind = _kind_of_link(link, card)
    when = holding(link, card, board) if link.conditional else None
    if link.conditional and when is None:
        return Part(kind, link.unit, link.ability, word=SHRINK_WORD)
    when = both(when, on)
    rows, once = _profile(qp.lifted(link), card, board, noted, when)
    row = qp.row(SHRINK_ROW)
    before = [lk for lk in card_boost_links(card) if lk.unit == link.unit]
    nth = 1 + (before.index(link) if link.others and link.who == "one" else 0)

    def reached(turn: int) -> float:
        there = board.at_least("theirs", nth, turn)
        if link.who == "one":
            return there
        given = sum(n * s for n, s in board.spread("theirs", turn, out=True))
        return board.opponents * there * given

    value = sum(
        uses_on * reached(turn) * _weaker(turn, -cast("int", link.power))
        for turn, uses_on in rows
        if uses_on
    ) * (row["one_turn"] if link.held == TURN else 1)
    if link.held == ATTACHED:
        value = _on_their_creature(link, card, board, when or (lambda _turn: 1.0))
    if not value:
        return Part(kind, link.unit, link.ability, word=NO_GAIN)
    part = Part(
        kind,
        link.unit,
        link.ability,
        value=value,
        status=STATED,
        inputs=_inputs(board, kind, rows, noted, link, once=once),
        marks=(UNREAD_SHARE,),
    )
    return qp.quick(part, row)


def _shrunk_till_it_leaves(
    link: BoostLink, card: dict, board: Board, on: When | None
) -> Part:
    """An Aura's loss of power on a creature its own later line makes leave: the shrink
    of the casts whose creature that line did not reach (:func:`not_removed`: one
    creature a cast), the others the removal number's alone. LOW: the turns before it
    left are not counted."""
    left = not_removed(card, board)
    part = _shrunk(link, card, board, on)
    if not (left and part.value):
        kind = _kind_of_link(link, card)
        return Part(kind, link.unit, link.ability, word=HOST_REMOVED)
    return replace(part, value=part.value * left)


def _their_small(link: BoostLink, card: dict, board: Board) -> Part:
    """An Aura's "otherwise, it has base power and toughness N/N", on a creature of
    theirs: what a round of it is worth less at that size (never more), for as long as
    it stays (row :data:`TWO_ARMS_ROW`)."""
    size = cast("Gain", link.base_set)
    rows = arrival_rows(card, board)
    less = functools.partial(_smaller, less=functools.partial(_down_to, size))
    part = Part(
        AURA,
        link.unit,
        link.ability,
        value=_while_theirs_stays(rows, board, less),
        status=STATED,
        inputs=_inputs(board, AURA, rows, [], link, once=True),
        marks=(UNREAD_SHARE,),
    )
    return qp.quick(part, qp.row(TWO_ARMS_ROW))


def _held_count(link: BoostLink) -> bool:
    """Whether the count is one of ``having``'s counted ones."""
    return link.counts.startswith((having.YOURS, how_many.NEW, *_ANSWERED))


@functools.cache
def connive_input() -> Mapping[str, Any]:
    """The counted discards of a connive (``data/connive.json``)."""
    path = files("mtg_utils").joinpath("data/connive.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def haste_given_input() -> Mapping[str, Any]:
    """How often haste with a price is given to a creature on the turn it comes
    (``data/haste_given.json``: limited's recorded games)."""
    path = files("mtg_utils").joinpath("data/haste_given.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _lands_left(asks: int, turn: int) -> float:
    """The share of your own turns ``turn`` with a creature cast that leave ``asks``
    lands or more unspent (past the last turn or count of lands, the last one's)."""
    if not asks:
        return 1.0
    share = haste_given_input()["left"]["share"]
    row = share[str(min(asks, max(map(int, share))))]
    return float(row[str(min(turn, max(map(int, row))))])


def nonland_share(verb: str, board: Board) -> float:
    """How often the card is no land: a connive's discard, which you choose, as
    counted (``data/connive.json``); an explore's reveal, a Map's too, the nonland share
    of a deck the looks read (``Board.hand_land_share``, stated on every board)."""
    if verb == "Connive":
        return float(connive_input()["nonland"])
    return 1 - board.hand_land_share


def _by_a_card(
    link: BoostLink, card: dict, board: Board, when: When | None = None
) -> Part:
    """An explore's or a connive's counters: the same counters placed outright, each
    where its card is no land (:func:`nonland_share`): of N cards the chance of each
    number of counters, a counted N at the share of its counters."""
    share = nonland_share(link.verb, board)
    placed = replace(link, verb=_PLACED)
    if link.amount != "fixed" or not link.count:
        read = link_boosted(placed, card, board, when)
        read = replace(read, value=read.value * share, events=read.events * share)
    else:
        n = link.count
        odds = tuple(
            (k, having.tail(n, share, k) - having.tail(n, share, k + 1))
            for k in range(n + 1)
        )
        one = replace(placed, count=1)
        if link.who == "self":
            read = link_boosted(one, card, board, when, lambda _turn, _on: odds)
        else:
            each = [
                (p, link_boosted(replace(one, count=k), card, board, when))
                for k, p in odds
                if k
            ]
            read = replace(
                each[0][1],
                value=sum(p * r.value for p, r in each),
                events=sum(p * r.events for p, r in each),
            )
    if not read.value:
        return read
    status = MEASURED if link.verb == "Connive" else STATED
    if link.verb == "Connive" and board.name != LIMITED.name:
        status = CARRIED
    read = replace(read, inputs=(*read.inputs, (NONLAND_SHARE, status)))
    return qp.marked(read, qp.row(BY_A_CARD_ROW))


def _by_its_own_mana(
    link: BoostLink, card: dict, board: Board, when: When | None
) -> Part:
    """Counters for each mana of a kind of permanent spent on a creature ("for each
    mana from a Treasure spent to cast them"): the one such permanent the card itself
    makes, ONE counter on one creature of yours, once, at the one condition value (it
    may pay for another spell); its word where the card makes none."""
    kind = link.counts.removeprefix(how_many.MANA_FROM)
    once = replace(
        link,
        amount="fixed",
        count=1,
        counts="",
        enters_with=False,
        delivery=_ENTERING,
        own_moment=True,
        repeatable=False,
        unpriced=(),
    )
    read = link_boosted(once, card, board, when)
    if not read.value or not how_many.makes_its_own(how_many.PERMANENT + kind, card):
        return Part(
            _kind_of_link(link, card), link.unit, link.ability, word=COUNTED_WORD
        )
    return qp.quick(read, qp.row(COUNT_IF_ROW))


def _spent(link: BoostLink, card: dict) -> bool:
    """Whether the link is the boost of an attachment its own granted ability
    sacrifices, or the attaching that brings it."""
    return link.spent or (
        link.verb == _ATTACH_VERB
        and any(lk.spent for lk in card_boost_links(card) if lk.card == link.card)
    )


def _handed_on(link: BoostLink, card: dict) -> bool:
    """Whether counters on this card, no creature, go on to a creature by another of its
    lines: its death's (modular, CR 702.43a), or an ability that moves them."""
    if link.who != "self" or link.counter != "P1P1":
        return False
    moved = any(
        tag_of(node) == "MoveCounters"
        and tag_of(getattr(node, "source", None)) == "SelfRef"
        for tree in trees_for(dict(card))
        if tree.name == link.card
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
    )
    return moved or any(
        other.unit != link.unit
        and other.who != "self"
        and (other.counts == "own:counters" or other.verb == "MoveCounters")
        for other in card_boost_links(card)
    )


def _for_good(link: BoostLink) -> BoostLink:
    """A keyword one creature of yours gains for good (CR 611.2a: no duration, so as
    long as it stays) is read as that keyword's counter (122.1b), whose worth on a
    creature that stays is counted. Haste is its arrival's; a token's is its body's."""
    if not (
        link.held == LASTING
        and link.duration == _FOR_GOOD
        and link.who == "one"
        and link.side != "theirs"
        and not (link.power or link.toughness or link.sets_base or link.to_made)
        and bp.HASTE not in folded_keywords(link)
    ):
        return link
    return replace(link, held=COUNTER, verb="PutCounter", amount="fixed", count=1)


def _crewed_haste(link: BoostLink, card: dict, board: Board, kind: str) -> Part | None:
    """The attack a Vehicle's own haste gives it on the turn it comes (CR 302.6,
    702.122a): its body's measured arrival attack, on the share of its casts with a
    crew's power there and what a condition asks."""
    body = card_body(card)
    if link.who != "self" or body.crew is None or folded_keywords(link) != {bp.HASTE}:
        return None
    held = holding(link, card, board) if link.conditional else None
    if link.conditional and held is None:
        return None
    awake = replace(body, creature=True, crew=None, keywords=body.keywords | {bp.HASTE})
    attack = bp.arrival_attack(card, board, body=awake)
    rows = arrival_rows(card, board)
    came = sum(w for _t, w in rows)
    if attack is None or not came:
        return None
    able = sum(
        w * bp.crewable(body.crew, board, t) * (held(t) if held else 1) for t, w in rows
    )
    part = Part(
        kind,
        link.unit,
        link.ability,
        status=STATED,
        inputs=((OWN_HASTE, attack.status),),
        life=attack.life * able / came,
    )
    return qp.quick(part, qp.row(CREWED_HASTE_ROW))


def link_boosted(
    link: BoostLink,
    card: dict,
    board: Board,
    when: When | None = None,
    many: Many | None = None,
) -> Part:
    """One boost link's :class:`Part` on ``board``: 0 with its word where the
    number leaves it unsized (:func:`unsized_word`); a counted amount whose
    count a key names at the levels of that count (:func:`_counted_part`); ``when``:
    read on that share of each own turn alone (:func:`weighed`); ``many``: the counters
    one use of a repeating counter on its own body places (:func:`_walk`)."""
    if when is None and (there := gates.modes_open(link, card, board)) is not None:
        return link_boosted(link, card, board, there, many)
    if link.conditional and (share := own_counts.met(card, link, board)) is not None:
        # the card's own uses, so many on which it did it, in place of its condition
        free = replace(qp.lifted(link), gates=())
        part = link_boosted(free, card, board, when, many)
        return replace(
            part,
            value=part.value * share,
            events=part.events * share,
            life=part.life * share,
        )
    link = at_its_count(fed.on(gates.beside(link, card), card, board), card, board)
    if (kept := _for_good(link)) is not link:
        # (no counter is placed)
        return replace(link_boosted(kept, card, board, when, many), events=0.0)
    board = from_the_hand(card, link, board)
    if link.token:
        return _token_part(link, card, board)
    if (open_case := solved(link)) is not None:
        there = both(when, once_solved(card, board, link))
        read = link_boosted(open_case, card, board, there, many)
        return if_solved(read, link) if read.value else read
    if link.untaps_attacker and link.held == ATTACHED and link.verb == _STATIC_VERB:
        # it attacks and still stands untapped to block: vigilance (CR 702.20b)
        awake = replace(
            link, untaps_attacker=False, keywords=(*link.keywords, "vigilance")
        )
        read = link_boosted(awake, card, board, when, many)
        return qp.quick(read, qp.row(ATTACKER_UNTAPPED_ROW)) if read.value else read
    if link.given_event is not None and (
        part := on_its_bearer(link, card, board, when)
    ):
        if link.held == TURN:  # the ability number's (``ability_boost_impact``)
            return Part(ANOTHER, link.unit, link.ability, word=ONE_TURN_WORD)
        return part
    if link.verb in BY_A_CARD and not link.granted:
        return _by_a_card(link, card, board, when)
    if link.on_made is not None and link.held == TURN:
        # a grant for the turn to the tokens an ability made is the ability number's
        return Part(ANOTHER, link.unit, link.ability, word=ONE_TURN_WORD)
    if link.on_made is not None:
        return _on_token(link, card, board)
    if link.held == LASTING or (link.held == TURN and link.delivery != "activated"):
        hasty = made_haste(link, card, board, _kind_of_link(link, card))
        # (under a condition of its own, only what its token's body reads already)
        if hasty is not None and (when is None or hasty.word):
            return hasty
    if word := uncounted_ask(link, card):
        return Part(_kind_of_link(link, card), link.unit, link.ability, word=word)
    if link.held == COUNTER and (word := UNCOUNTED_ROWS.get(link.event_row)):
        return Part(_kind_of_link(link, card), link.unit, link.ability, word=word)
    if _spent(link, card) and not board.own_stay:
        # (a card whose own copies' stay was counted is read over the turns until it is
        # sacrificed: that stay ends with it)
        return Part(
            _kind_of_link(link, card), link.unit, link.ability, word=GRANTER_SPENT
        )
    if link.held == COUNTER and link.amount == MULTIPLIED and link.counter == "P1P1":
        # as many again as are there, by turn: what this card itself has laid
        read = _doubled(link, card, board, when)
        if read.value:
            return qp.quick(read, qp.row(DOUBLED_ROW))
        return replace(read, word=DOUBLING)
    if link.on_its_return:
        kind = _kind_of_link(link, card)
        return Part(kind, link.unit, link.ability, word=ON_ITS_RETURN)
    link = x_counters(link, card) or link
    if link.counts.startswith(how_many.MANA_FROM) and link.enters_with:
        return _by_its_own_mana(link, card, board, when)
    counted = link.amount == "counted" and link.counts and not link.parked
    if counted and link.held == ATTACHED and link.verb == _STATIC_VERB:
        # bestowed, the count as it stands the turn it is cast
        bestowed = _bestowed(link, card, board)
        if bestowed is not None:
            return bestowed
    if counted and not read_by_its_body(link, card):
        read = _counted_part(link, card, board, when)
        if link.verb == _PLACED_ON_ALL and _sizes_its_tokens(link, card):
            return replace(read, value=0.0, word=ITS_SIZE)
        return read
    if row := _grows(link, card, board):
        if link.conditional and (held := holding(link, card, board)) is not None:
            # its condition at the one reader's count, as each other effect's
            link, when = answered(link), both(when, held)
        return _growth_part(link, card, board, row, when, many)
    if (
        link.event_row == ATTACKED_YOU
        and link.side == "theirs"
        and (link.power or 0) < 0
        and not (link.toughness or link.keywords or link.conditional)
        and link.amount == "fixed"
    ):
        return _attackers_shrunk(link, card, board)
    if link.base_set and link.held == ATTACHED and link.side == "theirs":
        return _their_small(link, card, board)
    if shrinks(link) or _shrinks_its_bearer(link, card):
        return _shrunk(link, card, board, when)
    kind = _kind_of_link(link, card)
    if link.held == COUNTER and (loose := loose_pick(link, card, board)):
        easy, there, row = loose
        if _had_its_target(link, card):
            # the one it asks for was there, or no use was logged
            return qp.marked(link_boosted(easy, card, board, when), qp.row(row))
        read = link_boosted(easy, card, board, both(when, there))
        if read.value:
            return qp.quick(read, qp.row(row))
    if (aimed := aimed_at(link)) is not None and not link.parked:
        return link_boosted(aimed, card, board, when)
    word = unsized_word(link, card)
    if word == NO_CREATURE and _handed_on(link, card):
        return Part(kind, link.unit, link.ability, word=HANDED_ON)
    if word == NO_CREATURE and (on := awake_on(link, card, board)) is not None:
        stands = replace(link, awake=True)
        read = link_boosted(stands, card, board, both(when, on), many)
        if not read.value:
            return read
        # a counter is put on it whether or not a crew is there
        placed = link_boosted(stands, card, board, when, many).events
        return qp.quick(replace(read, events=placed), qp.row(bp.CREW_ROW))
    if word == HASTE_WORD and when is None:
        crewed = _crewed_haste(link, card, board, kind)
        if crewed is not None:
            return crewed
    if word == SHRINK_WORD and not link.toughness and _host_leaves(link, card):
        return _shrunk_till_it_leaves(link, card, board, when)
    if word == CREATURE_OR_ATTACHED and link.verb == _STATIC_VERB:
        bestowed = _bestowed(link, card, board)
        if bestowed is not None:
            return bestowed
    if word == HASTE_WORD and link.delivery == "activated" and link.held == TURN:
        # an ability used at will is the ability number's (``ability_boost_impact``):
        # read here as well it was counted twice
        return Part(kind, link.unit, link.ability, word=ONE_TURN_WORD)
    if word == HASTE_GRANT and link.held == ATTACHED and kind == EQUIPMENT:
        worn = _worn_haste(link, card, board, kind, when)
        if worn is not None:
            return worn
    static_haste = word == HASTE_GRANT and link.held == STATIC
    if static_haste or (word == HASTE_WORD and when is None):
        given = haste_part(link, card, board, kind, when)
        if given is not None:
            return given
    if word:
        # a quick-pass row's reading (``quick_pass``: decision 80), else the word
        cut = False

        def recompute(lk: BoostLink, on: When | None = when) -> Part:
            # a haste its own static gives it under a condition is read by
            # nothing (G313.4): the arrival turn is the one turn it is worth
            nonlocal cut
            part = link_boosted(lk, card, board, on)
            if kind == ON_ITSELF and link.conditional and part.life:
                cut = True
                inputs = tuple(i for i in part.inputs if i[0] != OWN_HASTE)
                part = replace(part, life=0.0, inputs=inputs)
            return part

        if word in _CONDITIONS and link.conditional and not link.opponent_decides:
            # what gains nothing while its condition holds gains nothing at all
            read = link_boosted(answered(link), card, board, when)
            if read.word == NO_GAIN:
                return read
        # (what is still asked as it resolves says when the first one lands: unread)
        counted = _is_counted(link) and not link.conditional
        if word == REPEATED_KEYWORD and (link.delivery == _AT_A_STEP or counted):
            read = _first_of_many(link, card, board, when)
            if read.value:
                return read
        own = link.held == COUNTER and _own_creature(link, card) and not link.others
        if word == THIN and own and is_named(link.narrowed, link, card):
            # of a kind too few decks play: the card itself is one of them (LOW)
            read = link_boosted(
                replace(link, who="self", narrowed=()), card, board, when
            )
            if read.value:
                return qp.quick(read, qp.row(ITSELF_ALONE_ROW))
        if word == THIN and link.held == STATIC:
            read = _on_own_tokens(link, card, board)
            if read is not None:
                return read
        state = _state_share(link, card, board)
        if word == NO_CELL and state is not None:
            read = link_boosted(
                replace(link, narrowed=()), card, board, both(when, state)
            )
            read = _reaching_one(read, link, card)
            if read.value:
                if link.narrowed == _OF_THE_COLOUR:
                    # the share is the colour row's own, already applied
                    return qp.marked(read, qp.row(COLOUR_ROW))
                stepped = link.narrowed == FACE_DOWN
                row = FACE_DOWN_ROW if stepped else STATE_SHARE_ROW
                return qp.quick(read, qp.row(row))
        if word in _CONDITIONS and link.condition == CHOSEN_MODE:
            # met by the choice made as it enters: each choice at its full number
            read = link_boosted(answered(link), card, board, when)
            return qp.quick(read, qp.row(CHOSEN_MODE_ROW)) if read.value else read
        if word == NO_CELL and link.held == STATIC and link.narrowed in _COUNTERED:
            read = _on_countered(link, card, board)
            if read is not None:
                return read
        if link.watch_narrowed == SADDLED and link.narrowed == _SADDLER:
            # another creature of yours that saddled it (CR 702.171c)
            read = link_boosted(
                replace(link, narrowed=(), watch_narrowed=(), others=True),
                card,
                board,
                when,
            )
            if read.value:
                there = _reached_at_least(link, card)
                share = there or having.turn_counts()["saddled"]
                return having_part(read, share, SADDLED_ROW)
        if word == NO_CELL and link.narrowed == _CHOSEN:
            # the plain reading on the share of your creatures of that type, by turn
            read = link_boosted(
                replace(link, narrowed=()), card, board, both(when, having.chosen_share)
            )
            if read.value:
                if board.name != LIMITED.name:
                    return Part(kind, link.unit, link.ability, word=CHOSEN_UNCOUNTED)
                return qp.quick(read, qp.row(CHOSEN_ROW))
        if word == NO_CELL and link.held == STATIC and link.narrowed == _WITH_COUNTER:
            # no counter of the card's own: the board's stated share of your creatures
            read = link_boosted(replace(link, narrowed=()), card, board, when)
            if read.value:
                return having_part(read, board.with_counter, WITH_COUNTER_ROW)
        if word == NO_CELL and link.held == STATIC and _ATTACKING in link.narrowed:
            rest = tuple(t for t in link.narrowed if t != _ATTACKING)
            read = link_boosted(replace(link, narrowed=rest), card, board, when)
            if read.value:
                return having_part(read, board.attack_rate, ATTACK_STATIC_ROW)
        if word == NO_CELL and link.who == GROUP:
            read = _part_of_them(link, card, board, kind, when)
            if read is not None:
                return read
        if word == CONDITIONAL_STATIC:
            read = _entered_haste(link, card, board, kind)
            if read is not None:
                return read
        said = link.asks[0] if link.asks else ""
        if word in _CONDITIONS and not said and fed.is_logged(link, card, board):
            link = own_counts.on(card, link, board)
        if word in _CONDITIONS and (
            said or fed.tallied(link, card, board) or grown_to_it(link, card, board)
        ):
            # a haste is worth its arrival turn: the chance on that turn is counted
            read = link_boosted(answered(link), card, board, when)
            if read.word == NO_GAIN:
                return read
            if link.opponent_decides and said == rare_conditions.DECLINED:
                ours = replace(answered(link), opponent_decides=False)
                left = rare_conditions.left_by_them(board)
                read = link_boosted(ours, card, board, when)
                return having_part(read, left, rare_conditions.THEIR_OFFER_ROW)
            held = holding(link, card, board)
            if held is not None and (read.value or read.life) and not read.word:
                now = link_boosted(answered(link), card, board, both(when, held))
                late = said == holds.MAX_SPEED or link.condition == _EQUIPPED
                if late and kind == ON_ITSELF and read.life:
                    # your speed is 1 as the card arrives, so its own haste is
                    # worth nothing; an Equipment moves onto it for its equip cost
                    # beside the card's own that turn (CR 702.6a), which nobody
                    # counts: that part goes, with its word
                    now = on_its_turns(replace(read, life=0.0), replace(now, life=0.0))
                    return replace(now, word=CONDITIONAL_HASTE)
                part = on_its_turns(read, now)
                if link.asks is None:
                    told = fed.tally_word(link, card, board) or GROWN_TO_IT
                    part = replace(part, marks=(*part.marks, told))
                return part
        if word in _CONDITIONS and (things := things_asked(link)):
            read = link_boosted(answered(link), card, board, when)
            if read.value and not read.word:
                # its own haste is the arrival turn's alone: unread, as for a rate
                return at_things(replace(read, life=0.0), things)
        got = qp.reread(qp.BOOST, word, link, recompute)
        if got is not None:
            return replace(got, word=CONDITIONAL_HASTE) if cut else got
        if word == CONDITIONAL and _after_the_other_arm(link):
            free = answered(link)
            read = link_boosted(
                free, card, board, both(when, _used_before(free, card, board))
            )
            if read.value:
                return qp.quick(read, qp.row(ARM_ROW))
        if word == CONDITIONAL and link.line_asks is not None:
            read = _after_its_own_line(link, card, board, when)
            if read is not None:
                return read
        return Part(
            kind,
            link.unit,
            link.ability,
            word=CONDITIONAL_HASTE if cut else qp.out_word(qp.BOOST, word, link),
        )
    if kind in (AURA, EQUIPMENT) and link.verb == _ATTACH_VERB:
        return _mirror(link, card, board, kind)
    noted: list[str] = []
    count = cast("int", link.count)
    marks: list[str] = []
    once = True
    life, life_status = 0.0, ""
    if kind == ON_ITSELF:
        profile, once = _profile(link, card, board, noted, when)
        share = chance(_as_life(link), note=noted.append)
        value = _on_itself(link, card, profile) * share
        life, life_status = own_haste(link, card, board)
        came = arrival_rows(card, board)
        there = sum(w for _t, w in weighed(came, when))
        life *= share * there / sum(w for _t, w in came) if there else 0.0
        events = 0.0
        marks.extend(m for m in _anthem_marks(link) if m != UNREAD_HASTE)
    elif kind == ARRIVING_KIND:
        profile = ()
        worth, reached = _arrivals(link, card, board, when)
        share = chance(_as_life(link), note=noted.append)
        value, events = worth * share, reached * count * share
        marks.append(UNREAD_SHARE)
    elif kind in (AURA, EQUIPMENT):
        if kind == EQUIPMENT:
            profile, once = _profile(link, card, board, noted, when)
        else:
            profile = weighed(arrival_rows(card, board), when)
        arrived = weighed(arrival_rows(card, board), when)
        if link.bearer_is:
            profile = tuple((t, x * bearer_fits(link, board, t)) for t, x in profile)
            arrived = tuple((t, x * bearer_fits(link, board, t)) for t, x in arrived)
            marks.append(BEARER_KIND)
        brought = _first_bearer(card) if kind == EQUIPMENT else None
        chance_of = _bearer_chance(card)
        if kind == AURA and (stays_on := _first_bearer(card)):
            made = _made_body(stays_on)
            value = sum(q * _on_body(link, made, t, stocks=True) for t, q in arrived)
            noted.append(FIRST_BEARER)
        elif brought and chance_of < 1:
            # a die attaches it to the creature it brings, or leaves both apart
            stays = _bearer_share(
                arrival_rows(card, board), board, printed_value(card), None
            )
            alive = {t: b for t, _w, b in stays}
            on_it = _with_first(link, board, profile, alive, _made_body(brought))
            apart = _on_creature(link, board, profile, stocks=False)
            value = chance_of * on_it + (1 - chance_of) * apart
            noted.append(FIRST_BEARER)
        elif brought:
            stays = _bearer_share(
                arrival_rows(card, board), board, printed_value(card), None
            )
            alive = {t: b for t, _w, b in stays}
            value = _with_first(link, board, profile, alive, _made_body(brought))
            noted.append(FIRST_BEARER)
        else:
            value = _on_creature(link, board, profile, stocks=kind == AURA)
            saved = _held_by_a_save(link, card, board, arrived)
            if saved is not None:
                value -= saved
                marks.append(SAVES_TURN)
            else:
                value += sum(
                    share
                    * (1.0 if kind == AURA else _on_at_once(card, board, turn))
                    * _the_turn_it_comes(link, turn, board)
                    for turn, share in arrived
                )
                noted.append(CAME_TURN)
        value *= chance(_as_life(link), note=noted.append)
        events = 0.0
        marks.extend(_anthem_marks(link))
        if link.side == "either":
            marks.append(EITHER)
    elif kind == ANTHEM:
        profile, once = _profile(link, card, board, noted, when)
        came = (
            0.0
            if link.back_face or link.condition in NOT_AS_IT_COMES
            else _own_turns_attack(
                link,
                card,
                board,
                weighed(arrival_rows(card, board), when),
                (link.power or 0, link.toughness or 0),
            )
        )
        asked, unread = _several_asked(link, card, board)
        own = 0.0 if unread else _own_tokens(link, card, board, both(when, asked))
        if unread:
            marks.append(TOKENS_UNREAD)
        value = (_anthem(link, card, board, profile) + came) * chance(
            _as_life(link), note=noted.append
        )
        if not unread:
            own += _on_its_spells(link, card, board, profile, value)
        # (the token count holds its own share of uses that deliver)
        value += own
        if own:
            noted.append(ITS_TOKENS)
        if came:
            noted.append(CAME_TURN)
        events = 0.0
        marks.extend(_anthem_marks(link))
    elif kind == ENTERS:
        rows = weighed(arrival_rows(card, board), when)
        value = _enters(link, rows, card)
        events = sum(share for _a, share in rows) * count
        profile: tuple[tuple[int, float], ...] = ()
    else:
        profile, once = _profile(link, card, board, noted, when)
        share = chance(_as_life(link), note=noted.append)
        if kind == ITSELF:
            value = _itself(link, card, board, profile, once=once, many=many) * share
            early_too = not once and not link.keywords
            if value and early_too and _before_you_attack(link, board):
                noted.append(CAME_TURN)
            events = share * sum(
                q * (count if many is None else sum(n * p for n, p in many(t, None)))
                for t, q in profile
            )
            marks.append(GROSS)
        else:
            worth, reached = _on_others(link, card, board, profile)
            here = once and not link.delayed and _comes_with_the_card(link)
            saved = _held_by_a_save(link, card, board, profile)
            if saved is not None:
                worth -= saved
                marks.append(SAVES_TURN)
            if early := 1.0 if here else _before_you_attack(link, board):
                gain = ((link.power or 0) * count, (link.toughness or 0) * count)
                new = None if here else _new_that_turn(link, card, board, once=once)
                came = early * _own_turns_attack(link, card, board, profile, gain, new)
                if saved is not None:
                    # of a group, what the one creature the save is of does
                    one = replace(link, who="one")
                    came -= early * _own_turns_attack(
                        one, card, board, profile, gain, new
                    )
                worth += came
                if came:
                    noted.append(CAME_TURN)
            value, events = worth * share, reached * count * share
            marks.append(UNREAD_SHARE)
            if link.side == "each":
                marks.append(THEIRS)
            elif link.side == "either":
                marks.append(EITHER)
    unread = bool(link.narrowed) and _mostly_unread(link)
    if unread or (not value and not life):
        if unread:
            word = FLIES_AS_A_LAND if _flown_by_its_land(link, card) else UNREAD_GROUP
        elif kind == ON_ITSELF and any(w for _turn, w in profile):
            word = NO_GAIN
        elif not events:
            word = NO_USE
        elif repeats_unread(link, card, board):
            word = REPEATS_UNREAD
        else:
            word = NO_GAIN
        return Part(kind, link.unit, link.ability, events=events, word=word)
    inputs = _inputs(board, kind, profile, noted, link, once=once)
    if life:
        inputs = (*inputs, (OWN_HASTE, life_status))
    part = Part(
        kind,
        link.unit,
        link.ability,
        value=value,
        events=events,
        status=STATED,
        inputs=inputs,
        marks=tuple(marks),
        life=life,
    )
    if pick_kind(link):
        # whoever may pick any creature may pick one of the kind: never above it
        anyone = link_boosted(replace(link, narrowed=()), card, board, when)
        if not anyone.word:
            part = replace(part, value=min(part.value, anyone.value))
        part = qp.marked(part, qp.row(PICK_ROW))
    if _REACH in _columns(link):
        part = qp.marked(part, qp.row(REACH_ROW))
    if attackers_read(link):
        part = qp.marked(part, qp.row(ATTACKERS_ROW))
    if link.bearer_is:
        part = qp.marked(part, qp.row(BEARER_ROW))
    if kind == ANTHEM and link.base_set:
        part = qp.marked(part, qp.row(BASE_ROW))
    if link.held == COUNTER and energy.is_event(link.energy):
        # counters bought at its event's curve, not its own card's (nobody counted it)
        part = qp.marked(part, qp.row(ENERGY_ROW))
    was = _quick_word(link, kind, card)
    if not was:
        return bp.on_its_body(part, card) if link.who == "self" else part
    # a reading of the quick pass's batch Q3 (``data/quick_pass.json``): its row's
    # mark, else the word it had
    row = qp.row_for(qp.BOOST, was, link)
    return qp.quick(part, row) if row else Part(kind, link.unit, link.ability, word=was)


def _quick_word(link: BoostLink, kind: str, card: dict) -> str:
    """The word a link the quick pass's batch Q3 sizes had before it (its row's
    word, ``data/quick_pass.json``): a keyword counter's, your arrivals', endure's
    counter arm (batch A1); ``""``
    for every other (a static on itself is read through its condition's row)."""
    if kind == ARRIVING_KIND:
        return ARRIVING
    if kind in (EQUIPMENT, AURA) and _own_bearer(card):
        return OWN_BEARER
    if link.verb == _ENDURE:
        return ENDURE_ARM
    if link.held == COUNTER and link.keywords:
        return KEYWORD_COUNTER
    return ""


def status_of(parts: tuple[Part, ...]) -> str:
    """The card's status: quick pass where a sized part is (its worst input), else
    stated."""
    return (
        qp.QUICK
        if any((p.value or p.life) and p.status == qp.QUICK for p in parts)
        else STATED
    )


def counter_links(card: dict) -> tuple[BoostLink, ...]:
    """EVERY boost link of the card, not only its counter links (the name says
    less than it does): the number counts every one (``links.boosts``), each a
    :class:`Part`, those it leaves unsized at 0 with their word."""
    return card_boost_links(card)


def _other_casting(
    parts: tuple[Part, ...], links: tuple[BoostLink, ...]
) -> Option | None:
    """Of a card cast face up or face down (``choices.CASTINGS``: one choice, decision
    125), the casting whose own boosts are worth less, ``None`` where one has them all:
    "as this creature enters or is turned face up" puts its counters once."""
    points: dict[Option, float] = {}
    for p, link in zip(parts, links, strict=True):
        if link.option is not None and is_casting(link.option):
            points[link.option] = points.get(link.option, 0.0) + p.value
    if len(points) <= 1:
        return None
    return min(points, key=lambda casting: (points[casting], -casting.option))


def _placed(
    parts: tuple[Part, ...], links: tuple[BoostLink, ...], other: Option | None
) -> float:
    """The counters the sized parts place, the branches of one "X or Y" never added:
    the most of one branch (the owner's decisions 122 and 125); none of the casting
    not chosen (``other``: :func:`_other_casting`)."""
    total = 0.0
    choices: dict[tuple[str, str], dict[str, float]] = {}
    for p, link in zip(parts, links, strict=True):
        chosen_against = other is not None and link.option == other
        if chosen_against or (not p.value and p.word != ITS_SIZE):
            continue
        if not link.either:
            total += p.events
            continue
        choice, _, branch = link.either.partition(":")
        branches = choices.setdefault((link.unit, choice), {})
        branches[branch] = branches.get(branch, 0.0) + p.events
    return total + sum(max(branches.values()) for branches in choices.values())


def _rated(link: BoostLink) -> BoostLink:
    """``link`` without the word that its event has no rate: its number read one."""
    unrated = ("the event ", "a watched object")
    words = tuple(w for w in link.unpriced if not w.startswith(unrated))
    return replace(link, unpriced=words)


def _locked_instead(card: dict, board: Board) -> float:
    """The points the card's Aura takes by its other arm, a lock on an opponent's
    creature ("+2/+2 as long as it's a Human. Otherwise, it can't attack or block"):
    0 where it has none."""
    # the lock number imports this module
    from mtg_utils._analysis.links.lock_impact import body_locked
    from mtg_utils._analysis.links.locks import card_lock_links

    if not any(is_whose(link.option) for link in card_lock_links(card)):
        return 0.0
    return body_locked(card, board).value


def _worn_beside_its_crew(
    parts: tuple[Part, ...], links: Sequence[BoostLink], card: dict, board: Board
) -> tuple[Part, ...]:
    """``parts`` of an Equipment that is a Vehicle too (Rover Blades): worn or crewed,
    never both ("An Equipment that's also a creature can't equip a creature unless that
    Equipment has reconfigure", CR 301.5c), so what it gives its creature counts by what
    it is worth above its crewed body (ruling G809 (4)): the better of the two in all,
    and its equips in that share."""
    # (its body's readers import this module)
    from mtg_utils._analysis.links.animated import presence

    worn = sum(
        p.value
        for p, link in zip(parts, links, strict=True)
        if p.kind == EQUIPMENT and link.verb == _STATIC_VERB
    )
    if not worn or card_body(card).crew is None:
        return parts
    left = max(0.0, 1 - presence(card, board).value / worn)
    return tuple(
        replace(
            p,
            value=p.value * left,
            asked=p.asked * left,
            word=p.word if left else CREWED_INSTEAD,
        )
        if p.kind == EQUIPMENT and p.value
        else p
        for p in parts
    )


def _marks_beside(card: dict, board: Board) -> Beside:
    """What each instruction of one use adds beside the others (``impact.use_value``'s
    ``beside``). Instructions on one creature (``acts_on``: "a +1/+1 counter and a
    trample counter on target creature") are marks on that creature, added, never above
    one link that gives it all of them (:func:`_all_on_one`). A second target ("another
    target creature") needs a second creature out: the best marks go on the first, and
    each further one is worth what that further creature adds to a placement on several
    (:func:`_several`, Incremental Growth). A group is added whole."""

    def read(link: BoostLink) -> float:
        return link_boosted(link, card, board).value

    def beside(
        parts: list[tuple[float, BoostLink]], _board: Board
    ) -> list[tuple[float, BoostLink]]:
        on: dict[str, list[tuple[float, BoostLink]]] = {}
        for got, link in parts:
            on.setdefault(link.acts_on or link.instruction, []).append((got, link))
        marks = []
        for of in on.values():
            total = sum(got for got, _link in of)
            joint = _all_on_one([link for _got, link in of])
            most = read(joint) if joint is not None else 0.0
            marks.append((min(total, most) if most else total, of[0][1]))
        out: list[tuple[float, BoostLink]] = []
        named: dict[bool, int] = {}
        for got, link in sorted(marks, key=lambda one: -one[0]):
            if link.who != "one" or not link.targeted or shrinks(link):
                # (a shrink reads itself which of its ability's creatures it is on)
                out.append((got, link))
                continue
            theirs = link.side == "theirs"
            before = named.get(theirs, 0)
            named[theirs] = before + link.each_of
            alone = read(replace(link, each_of=1))
            share = 1.0
            if before and alone:
                more = read(replace(link, each_of=before + 1))
                share = max(0.0, more - read(replace(link, each_of=before))) / alone
            out.append((got * share, link))
        return out

    return beside


def _all_on_one(links: Sequence[BoostLink]) -> BoostLink | None:
    """One link that puts every counter of ``links`` on the one creature, the keyword
    counters beside the +1/+1 ones; ``None`` for one link, or where one of them is no
    counter placed ("then double the number of +1/+1 counters on it")."""
    sizes = [link for link in links if not link.keywords]
    if (
        len(links) <= 1
        or len(sizes) > 1
        or any(link.held != COUNTER or link.verb != _PLACED for link in links)
    ):
        return None
    first = sizes[0] if sizes else links[0]
    keywords = tuple(dict.fromkeys(k for link in links for k in link.keywords))
    return replace(first, keywords=keywords)


#: The two arms of "put a counter on target creature. If it's a Human, put two on it
#: instead" (``outcomes.Branch.kind``).
_INSTEAD = "instead"


def _arms_apart(
    parts: tuple[Part, ...], links: tuple[BoostLink, ...]
) -> tuple[Part, ...]:
    """``parts`` with the counters of an "instead"'s first arm placed on the uses its
    second leaves: on each use one of the two is done (CR 614.1a), and how often it is
    the second is what that one's own part was read at, over the first's uses."""
    out = list(parts)
    for at, (part, link) in enumerate(zip(parts, links, strict=True)):
        groups = {(b.kind, b.group) for b in link.branch if b.arm == "rest"}
        taken = [
            one.events / lk.count
            for one, lk in zip(parts, links, strict=True)
            if one.events and lk.count
            for b in lk.branch
            if b.arm == "taken" and b.kind == _INSTEAD and (b.kind, b.group) in groups
        ]
        if len(taken) != 1 or not part.events or not link.count:
            continue
        left = max(0.0, 1 - taken[0] * link.count / part.events)
        out[at] = replace(part, value=part.value * left, events=part.events * left)
    return tuple(out)


def boosted(card: dict, board: Board) -> Boosted:
    """``card``'s boost number for +1/+1 counters on ``board``: every boost
    link's :class:`Part`, the sized ones' points added over separate abilities and over
    the instructions of one use (:func:`_marks_beside`), the counters placed beside
    (INFO)."""
    links = counter_links(card)
    read = tuple(link_boosted(link, card, board) for link in links)
    parts = _arms_apart(read, links)
    added = frozenset({_INSTEAD}) if parts != read else frozenset()
    # a growth read at its event's own rate waits on nothing the sum need cap it for
    links = tuple(_rated(lk) if _grows(lk, card, board) else lk for lk in links)
    sized: list[tuple[float, BoostLink]] = []
    own: list[tuple[float, BoostLink]] = []
    statics: dict[str, int] = {}
    lost = 0.0
    # an Aura cast on your creature or on theirs: the better use, never both
    uses_of = [
        (p.value, lk.option)
        for p, lk in zip(parts, links, strict=True)
        if is_whose(lk.option)
    ]
    best = max(uses_of, key=lambda use: use[0])[1] if uses_of else None
    if uses_of and _locked_instead(card, board) > max(value for value, _o in uses_of):
        parts = tuple(
            replace(p, value=0.0, word=OTHER_ARM_LOCKS)
            if is_whose(lk.option) and p.value
            else p
            for p, lk in zip(parts, links, strict=True)
        )
    parts = _worn_beside_its_crew(parts, links, card, board)
    other = _other_casting(parts, links)
    for p, link in zip(parts, links, strict=True):
        if is_whose(link.option) and link.option != best:
            continue
        if other is not None and link.option == other:
            continue
        if not p.value or (p.kind in (AURA, EQUIPMENT) and link.verb == _ATTACH_VERB):
            # an attach of the card itself mirrors its statics: counted on them
            continue
        if p.value < 0:
            # a loss on your own side is no use you may leave out: taken off the rest
            lost += p.value
            continue
        if p.kind == ANTHEM and link.unit in statics:
            # one static unit's links (its filter's arms, its definitions) all
            # apply (CR 611.3a): added, never the best of them
            at = statics[link.unit]
            sized[at] = (sized[at][0] + p.value, sized[at][1])
            continue
        if p.kind == ANTHEM:
            statics[link.unit] = len(sized)
        (own if p.kind == ON_ITSELF else sized).append((p.value, link))
    # a static on the card's own body is an ability of its own (G313.1): added
    # beside the rest, never the main effect an unrated trigger is capped at; the
    # one that shares its ability with another link (a group's, one static's two
    # arms) stays a best-of with it, never counted twice
    beside = _marks_beside(card, board)
    sized = outcomes_weighed(sized, board, added, beside, card)
    shared = {link.ability for _v, link in sized}
    sized += [pair for pair in own if pair[1].ability in shared]
    own = [pair for pair in own if pair[1].ability not in shared]
    sized = own_counts.counted_apart(card, sized, board)
    return Boosted(
        yours=(sum_by_ability(sized) if sized else 0.0)
        + (sum_by_ability(own) if own else 0.0)
        + lost,
        parts=parts,
        events=_placed(parts, links, other),
        words=tuple(dict.fromkeys(p.word for p in parts if p.word)),
        status=(
            status_of(parts)
            if sized or own or lost or any(p.life for p in parts)
            else ""
        ),
        asked=_of_its_equips(
            [(lk, p.asked) for p, lk in zip(parts, links, strict=True)], card, board
        ),
        # an attach of the card itself mirrors its statics' haste too
        life=sum(p.life for p in parts if EQUIP_MIRROR not in p.marks),
    )


#: The words a reader may meet, the shared ones included.
ALL_WORDS: tuple[str, ...] = (*WORDS, PARKED_WORD, PROTECTION_WORD)

__all__ = [
    "ALL_WORDS",
    "UNIT",
    "Boosted",
    "Part",
    "average_gain",
    "bearer_word",
    "boost_inputs",
    "boosted",
    "cell_gain",
    "counter_links",
    "equip_mana",
    "group_reach",
    "grown_body",
    "link_boosted",
    "own_haste",
    "pick_reach",
    "status_of",
    "stock_gain",
    "unsized_word",
]
