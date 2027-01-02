"""The arrivals number: the cards a card puts onto the battlefield without casting
them, over a game, per seen copy (``links.enters``; ADR-0070's amendments "the
arrivals number: the graveyard supply and one-shot reanimation" and "the arrivals
number: repeating reanimation"; the design
``drafts/design-counter-and-arrivals-numbers.md`` PART B, slices A1 and A2).

CR 110.2a: "If an effect instructs a player to put an object onto the
battlefield, that object enters the battlefield under that player's control
unless the effect states otherwise." CR 603.6a: "Enters-the-battlefield
abilities trigger when a permanent enters the battlefield." CR 400.7: the card
that arrives is a new object.

THE UNIT (the design's B1, the owner's question Q3 on its RECOMMENDED reading):
ARRIVALS AS EVENTS, creatures and noncreatures apart, yours and an opponent's
apart (:class:`Arrived`), with the PRESENCE of the creatures arriving under your
control beside them, in points of win chance (``links.body_presence``' unit),
the two units never added (:attr:`Arrived.worth` reads one of them). By the
owner's decision of 2026-12-15 ("THE ZONE MOVES", 1) a reanimation's own value
counts the AVERAGE creature card a graveyard holds (``data/graveyard_supply.json``,
:func:`impact.graveyard_supply_input`); the deck's real targets are plan value.
A creature card of kind ``k`` put onto the battlefield on own turn ``t`` is
worth ``r_k(t)``, the body file's rate of one more creature of the kind at the
end of own turn ``t`` (``data/body_presence.json``' ``kinds.yours``, route B:
the rent it collects over its kind's average stay from ``t``; past the last
rated turn that turn's, stated); the average graveyard creature's worth on turn
``t`` is ``S(t) = sum_k mix(t)[k] r_k(t)``, the supply's average-card kind mix
(its ``unread`` share counts 0). GROSS and an association, as the body
presence is.

SIZED IN SLICE A1, each a one-shot its player times (a spell, or a
trigger on the card's own entering or cast: ``own_moment``), its supply read
at the START of an own turn:

* a reanimation (``labels.reanimates``): yours, theirs (the caster picks the
  opponent: ``1 - (1 - p_o)^n``) or any graveyard (``1 - (1 - p_y)(1 - p_o)^n``,
  the average card of the graveyards that hold one; independence STATED);
* each player puts (``labels.each_player_puts``) from their graveyards: yours
  the reanimation on your own graveyard; theirs ``n`` times the same on one
  opponent's, events only (opposing bodies are read by nothing yet).

TIMED (the owner's question Q4 on its RECOMMENDED reading, :data:`TIMED`): a
seen copy is ready on its class's arrival turn ``a`` (``Board.arrival``, the
board's own) and used on the first own turn ``tau >= a`` whose graveyard holds a
target, the holding taken as persistent (STATED): ``sum_a A(a) [p(a) v(a) +
sum_{tau>a} (p(tau) - p(tau-1))+ R(tau)/R(a) v(tau)]``. The other reading
(``timed=False``) reads the supply at the cast turn alone: ``sum_a A(a) p(a)
v(a)``. ``v`` is the count (one; "up to N" ``E[min(N, X)]``; "all" the mean,
each given at least one card) for the events and the count times ``S`` for
the presence. Times the chance (``life_impact.chance``: the delivered share,
the one condition value for a condition or another player's decision, none
for a cast elsewhere).

BOARDS: limited's supply is MEASURED; Brawl and Commander CARRY it (their own
arrival and reaches, limited's supply), the card's kind mix there STATED and
read LOW, the rents limited's, carried (``meta.boards``, ``meta.statuses``).

SIZED IN SLICE A2, a REPEATING reanimation (a step trigger, an activation, a
repeatable trigger: the design's B2.2), from the same graveyards with the same
narrowings but a mana value bound (its cap's mean and refill are every creature
card's: unsized, :data:`BOUND_CAP_UNREAD`, the coordinator's G204): its uses by
the shared machinery (``life_impact.reading``, the count-once ceiling, and
``life_impact.uses``), each use on own turn ``t`` taking ``min(p(t) c(t), left /
out)`` times its uses that turn, the uses together no more than ``left``: the
supply's ``mean`` as each copy arrives plus its creature ``refill`` a round for
each round out (``graveyard_impact._held``), less the arrivals the card's uses
took before, one cap a (graveyard side, moment) carried across the card's uses
and links (B2.9); the supply at the END for an end-step trigger,
else the START; each arrival worth ``S(t)``; times the chance.

EVERY OTHER ENTER LINK reads 0 with its word (:data:`WORDS`): a card returning
itself (A3), its own exile and a leyline (A4), a put from your library (A5), a
card from a hand (an unmeasured supply), a one-shot used at another moment than
its card's arrival, cards a move took to exile first, a repeating return of
the card its trigger watched.

THE QUICK PASS (batch Q4; ADR-0070's amendment "the quick pass: the
arrivals"; the owner's decisions 74, 75 and 88): seven of those words are read
by a row of ``data/quick_pass.json`` (family :data:`ENTERS`, :func:`
quick_reading`), each a reading chosen on purpose for its kind, marked QUICK
PASS (the worst status), counted apart and upgradable: a put from your library
or hand, a card returning itself, the card a trigger watched (:data:`USES`:
its uses by the shared machinery, a find or hold share 1, events only); a
one-shot reanimation at another moment (:data:`TIMED_BY_USES`: slice A2's
path); "all" from every graveyard (:data:`EVERY_GRAVEYARD`); a leyline
(:data:`OPENING_HAND`). A put of a card of a noncreature type reads the cards of that
type a deck holds (:func:`_of_a_kind`). A link a row's formula does not read keeps its
word; a card's own exile and a put in no view keep theirs, but for a creature card that
comes back for ONE TURN: one the card's own line exiled out of a graveyard, or one the
same line has just killed (:func:`one_turn_return`).

WHAT THIS NUMBER DOES NOT COUNT (the design's B5): a card's own body (the body
presence's: only stays that begin with a put are here); a token (CR 111.7: no
enter link); a sacrifice of what arrived (the leave family's); a move to exile
or a library (the graveyard-moves number's); a land-only put (the mana
family's); a life loss or a boost (their families'); an arriving creature's
haste attack (the body family's arrival-turn attack, not added).

Read by nothing. This module holds no number but 0 and 1: every value comes
from ``data/graveyard_supply.json``, ``data/body_presence.json``,
``data/general_inputs.json`` and the board.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from itertools import pairwise
from statistics import fmean
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    asked_puts,
    deaths,
    gates,
    having,
    own_counts,
    taken_together,
)
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import card_kinds as ck
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.boosts import STATIC, card_boost_links
from mtg_utils._analysis.links.deaths import ATTACHED_EVENT, wait_skipped_by
from mtg_utils._analysis.links.enters import (
    ONE_EACH,
    PERMANENT,
    EnterLink,
    beside_the_one,
    card_enter_links,
)
from mtg_utils._analysis.links.enters import OWNER_UNREAD as UNREAD_OWNER
from mtg_utils._analysis.links.graveyard_impact import _held
from mtg_utils._analysis.links.graveyard_moves import card_graveyard_links
from mtg_utils._analysis.links.holds import PAID_COST
from mtg_utils._analysis.links.impact import (
    Board,
    _figure,
    arrival_class,
    best_by_ability,
    body_presence_input,
    card_link_impact,
    graveyard_supply_input,
    impact,
    printed_value,
    side_share,
    stays_as,
)
from mtg_utils._analysis.links.labels import (
    begins_in_play,
    cheats_in,
    each_player_puts,
    puts_from_library,
    puts_their_own,
    reanimates,
    returns_its_exile,
    returns_itself,
)
from mtg_utils._analysis.links.life_impact import (
    as_it_ends,
    chance,
    held_back,
    input_status,
    reading,
    uses,
)
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import fixed_count
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from mtg_utils._analysis.links.life import LifeLink

# ── the owner's two open questions: each a switch ─────────────────────────────
#: Q4: a one-shot reanimation is TIMED (used on the first own turn its graveyard
#: holds a target). ``False``: the supply at its class's cast turn alone.
TIMED = True
#: Q3: the events are the number's unit with the presence beside them
#: (:attr:`Arrived.worth` reads the presence, else your events). ``False``: the
#: presence alone (noncreature and opposing arrivals worth nothing).
EVENTS_BESIDE_PRESENCE = True

# ── the words a link counted 0 carries ─────────────────────────────────────────
#: A repeating return of the card its trigger watched ("When enchanted creature
#: dies, return that card"; a granted "return it"): that card is the event's,
#: which the graveyard supply's average card does not stand for (the owner's
#: standing rule: a figure is used only for the kind of card it was measured
#: on).
WATCHED = "unsized: the card a trigger watched (the event's card, not the supply's)"
ITSELF = "unsized: a card returning itself (slice A3)"
#: "Return it to the battlefield. It's an enchantment. (It's not a creature.)": no
#: body arrives, the card's other lines go on (a learned line).
ITSELF_NO_CREATURE = "unsized: it comes back as no creature: its other lines go on"
OWN_EXILE = "unsized: a card's own exile returned (slice A4)"
BEGINS = "unsized: begins the game in play (slice A4)"
LIBRARY = "unsized: a put from your library (slice A5)"
HAND = "unmeasured supply: a card in hand to put"
NOT_AT_ARRIVAL = "unsized: a one-shot used at another moment than its card's arrival"
EXILED_FIRST = "unsized: cards a move took to exile first (their graveyard unread)"
OTHER_ZONE = "unsized: a graveyard or another zone (the other zone's supply unread)"
NO_SIDE = "unsized: a graveyard the link names no side for"
#: A graveyard whose owner the link facts do not read (``enters.OWNER_UNREAD``:
#: "that player's", "defending player's", a chosen card "in your graveyard";
#: the coordinator's G205, the fix a scored slice of its own).
OWNER_UNREAD = "unsized: the graveyard's owner unread"
NO_VIEW = "unsized: in no enters view"
#: The narrowing the parser gives a card found by name.
_NAMED = "Named"
NAMED_COPY = "unsized: a card found by name (nobody counts whether a copy is left)"
#: Row R2N.G4: another copy of the card itself, found by its name in your library.
NAMED_ROW = "R2N.G4"
#: A put of a card by a name that is not its own, by the quick pass's row.
OTHER_NAME_ROW = "R2N.step.c3"
#: "And all other cards with the same name as that card", beside the return of one.
SAME_NAME_ROW = "R2N.step.c6"
#: The card itself, exiled and put back by one ability: with its other face up the other
#: face's lines carry it; as it was, no card arrives.
TURNS_OVER = "not counted: the card exiled and back with its other face up"
BACK_AS_IT_WAS = "unsized: the card exiled and back as it was: no card arrives"
ITS_DISCARD = "unsized: an opponent's discard of this card (nobody counts it)"
#: and its quick-pass row: as often a copy as one set counted it.
ITS_DISCARD_ROW = "R2N.step.c5"
#: "All" or "any number of" cards from any graveyard: every graveyard's cards,
#: which the design's B2 gives no reading for (its count is one graveyard's).
ALL_GRAVEYARDS = "unsized: every graveyard's cards (the design counts one graveyard)"
#: A put of a card that can't be a creature: the file's nonland-permanent supply
#: is mostly creature cards, measured for no noncreature type (the owner's
#: standing rule: a figure is used only for the kind of card it was measured
#: on), so it is unsized; the file's noncreature cells are INFO, read by nothing.
NONCREATURE_PUT = "unsized: a noncreature put: its type's supply unmeasured"
#: A narrowing the supply does not read (the coordinator's G192: a figure is
#: applied only inside the population it was measured on): the link's word is
#: this, a colon and the first such token.
NARROWING_UNREAD = "unsized: a narrowing the supply does not read"
#: A repeating reanimation bounded by mana value: each use's share is the
#: supply's by the bound (``share_le``), but its cap would read the mean and
#: refill of every creature card, which the file holds by no bound (the
#: coordinator's G204: a reanimation narrowed to a mana value reads no supply it
#: was not measured on; Sun Titan).
BOUND_CAP_UNREAD = (
    "unsized: a mana value bound's cap (the supply holds no mean or refill by"
    " mana value)"
)
#: The quick pass's reasons a row declines a link (G292; each keeps the link at 0
#: with the reason, not the row's word): a land the library or the hand puts is the
#: mana family's, a put card whose type is not on the link has no type to read (G299.1:
#: untyped in the text, or typed on a condition or a tracked set the link reader does
#: not follow), a zone whose owner the uses machinery does not read.
LAND_PUT = "unsized: a land put (the mana family's)"
UNTYPED_PUT = (
    "unsized: the put card's type is not on the link (untyped in the text, or on a"
    " condition the link does not read)"
)
ZONE_UNREAD = "unsized: a put from a zone whose owner the uses do not read"
#: A hand link whose card an earlier instruction names (``found``) under a condition
#: is the "instead" arm of a return to hand (G302): the card comes from the
#: graveyard, the link's from-zone is the reader's fault (backlog).
BATTLEFIELD_ARM = (
    "unsized: the battlefield arm of a return to hand (an exclusive outcome)"
)
_FOUND = "found"
#: The words in the order a link is tried.
WORDS = (
    BEGINS,
    OWN_EXILE,
    ITSELF,
    ITSELF_NO_CREATURE,
    HAND,
    LIBRARY,
    NO_VIEW,
    WATCHED,
    NOT_AT_ARRIVAL,
    EXILED_FIRST,
    OTHER_ZONE,
    OWNER_UNREAD,
    NO_SIDE,
    ALL_GRAVEYARDS,
    NONCREATURE_PUT,
    NARROWING_UNREAD,
    BOUND_CAP_UNREAD,
    LAND_PUT,
    UNTYPED_PUT,
    ZONE_UNREAD,
    BATTLEFIELD_ARM,
)

# ── the marks a sized link carries ─────────────────────────────────────────────
OPPOSING_BODIES = "opposing bodies unread"
TAPPED = "tapped: its first blocking round unread"
ATTACKING = "attacking: its arrival-turn combat unread"
LEAVES_WITH_IT = "its stay also ends with the card that put it (stated)"
LASTS = "its stay ends with the turn: presence 0"
X_BOUND = "a mana value bound by X read at the stated X_COST_VALUE"
OTHER_TYPES = (
    "another card type offered: its creature part read on the creature supply,"
    " a floor (the other type's supply unmeasured)"
)
HASTE = "haste: the arrival-turn attack unread (the body family's)"
ENTERS_WITH = "counters and grants: the boosts family's"
INDEPENDENT = "graveyards taken as independent (stated)"
MIX_STATED = "the kind mix limited's: stated, read low"
TAIL = "past the last rated or measured turn, that turn's (stated)"
#: A repeating reanimation's marks (the design's B2.2).
CAPPED = (
    "its uses take at most what the graveyards hold: the supply's mean as each"
    " copy arrives plus its refill a round, less the card's own arrivals"
)
ONCE = "counted once: the count-once ceiling (the conservative rule holds it back)"
AT_START = "a use at no upkeep or end step read at its turn's START (stated)"
SNEAKED_IN = (
    "HIGH: it came in attacking in an unblocked attacker's place, so it hits on the"
    " turn it comes (stated: answered first in no game)"
)
#: A quick-pass reading's marks.
EVENTS_ONLY = "events only: the put card's worth unread"
#: "Any number of permanent cards from among them": the lands are put as well.
LANDS_LEFT_OUT = "the land cards it puts onto the battlefield are on no figure"
#: "A creature or land card": one card, or, where the text says "and/or" and phase reads
#: "or", one of each (Michelangelo, Improviser).
A_LAND_LEFT_OUT = "a land card it may put onto the battlefield is on no figure"
ONE_A_USE = "a count the text does not fix read as one card a use (stated)"
#: "Exile the top X cards of your library, where X is the number of artifacts that were
#: put into graveyards this turn. You may put a creature card exiled this way ...".
FOUND_EVERY_TIME = (
    "HIGH: a card found on every use, among as many cards as a count says: at times"
    " none"
)
UNTIMED = "the supply at the cast turn alone (stated, read low: no wait for a target)"

# ── the quick pass's readings (ADR-0070's amendment "the quick pass: the
# arrivals"; the rows in ``data/quick_pass.json``, family "enters") ─────────────
#: Each row's formula: a put's events by the shared use machinery; a one-shot
#: reanimation timed by it (slice A2's path); one-shot "all from every
#: graveyard"; a leyline's opening hand.
USES = "uses"
TIMED_BY_USES = "timed by uses"
EVERY_GRAVEYARD = "every graveyard"
OPENING_HAND = "opening hand"
#: One card under the narrowing the supply can read of a wider one.
ONE_CARD = "one card"
#: The registry's name of the family the rows read (``families.FAMILIES``).
ENTERS = "enters"
#: The words the uses formula reads a land put under: the mana family's.
_LAND = "Land"
#: The noncreature permanent types the supply's ``nonland_permanent`` cell
#: holds beside the creature cards it counts too.
_NONCREATURE_TYPES: frozenset[str] = frozenset(
    {"Artifact", "Enchantment", "Planeswalker", "Battle"}
)
_NONLAND_PERMANENT = "nonland_permanent"
_HAS_COLOUR = "HasColor"
#: The narrowing tokens a find or hold share of 1 still reads, disclosed as
#: reading high (G292.3, G299.2): a card type, a supertype, a colour, a mana value, a
#: mana cost or a power bound, and a negated card type or subtype ("non-Human");
#: every other token (a subtype, a name, a shared quality, a chosen type, a token
#: no kind names) is OUT, as :func:`_bound` reads it for the family's sized puts.
_FIND_KINDS: frozenset[str] = frozenset(
    {"Cmc", _HAS_COLOUR, "HasSupertype", "ManaCostIn", "Power", "Type"}
)
_NON, _EITHER = "Non", "Either"
#: The counts a use puts by the amount it names.
_COUNT_ONE, _COUNT_UP_TO = "one", "up_to"

#: The inputs a part keeps with their own statuses (:attr:`Part.inputs`).
SUPPLY = "the supply"
DELIVERED = "the delivered share"
CONDITION = "the condition value"
X_INPUT = "an X bound"
WORTH = "each arrival's worth"
MIX = "the kind mix"
#: ``general_inputs.json``'s names of the inputs ``life_impact.chance`` reads.
_CHANCE_INPUTS = {"delivered_share": DELIVERED, "condition": CONDITION}

#: The statuses.
MEASURED = "measured"
CARRIED = "carried"
STATED = "stated"
#: The statuses from the best to the worst (a quick-pass reading the worst:
#: ``families.RANK``).
_ORDER = ("", MEASURED, CARRIED, STATED, qp.QUICK)

#: The moment a one-shot timed at its card's arrival reads the supply at (the
#: run's readme: the START of the own turn for a sorcery-speed use).
_MOMENT = "start"
#: The graveyards a link's ``zone_whose`` names, read as a reanimation's, and one
#: opponent's own (an each-player put's, per opponent).
_YOURS, _THEIRS, _ANY, _ONE = "yours", "theirs", "any", "one"
_ZONE_SIDES: dict[str, str] = {
    "yours": _YOURS,
    "theirs": _THEIRS,
    "target_player": _THEIRS,
    "any": _ANY,
}
#: A narrowing token the supply reads as no narrowing: a nonland card is what a
#: creature or nonland-permanent supply counts already; targets "from a single
#: graveyard" (phase's ``SameZoneOwner`` target constraint: Push // Pull) are
#: what a count read in one graveyard's cell takes. "With different names" leaves out
#: the second copy of a card alone (stated: next to nothing of a graveyard); "with
#: different mana values" leaves out more, and is unread.

_NO_NARROWING: frozenset[str] = frozenset(
    {"Non:Land", "SameZoneOwner", "NoTwoAlike:Name"}
)
#: A Saga, as a put's narrowing token and as a kind a deck's cards are counted by.
_SAGA, _SAGA_KIND = "Subtype:Saga", "kinds:Saga"
#: What "noncreature, nonland permanent card" asks beside its zone (Astelli Reclaimer).
_NOT_A_CREATURE: frozenset[str] = frozenset({"Non:Creature", "Non:Land"})
#: The mana value bound tokens (``deaths._narrowing``: ``Cmc:LE:3``).
_MV = "Cmc"
_AT_MOST, _BELOW = "LE", "LT"
_X = "X"
#: The counts that take every card the filter names, not a number of them.
_EVERY: frozenset[str] = frozenset({"all", "any_number"})
#: How a repeating return names the card that is the one a trigger watched:
#: the card the trigger watched, the object a granted trigger is on.
_WATCHED_BY: frozenset[str] = frozenset({"trigger", "holder"})
#: The steps whose moment the supply holds (``meta.moments``).
_STEPS: frozenset[str] = frozenset({"Upkeep", "End"})
_CREATURE = "Creature"
_HASTE = "Haste"


class Events(NamedTuple):
    """A link's or a card's arrivals by part: events (cards) and the presence
    (points of win chance)."""

    yours_creature: float = 0.0
    yours_noncreature: float = 0.0
    theirs_creature: float = 0.0
    theirs_noncreature: float = 0.0
    presence: float = 0.0

    def __add__(self, other: object) -> Events:  # type: ignore[override]
        if not isinstance(other, Events):
            return NotImplemented
        return Events(*(a + b for a, b in zip(self, other, strict=True)))

    def times(self, by: float) -> Events:
        return Events(*(a * by for a in self))

    @property
    def yours(self) -> float:
        return self.yours_creature + self.yours_noncreature

    @property
    def worth(self) -> float:
        """The scalar a choice among alternatives is made by (a card's modes,
        abilities, faces): Q3's reading (:data:`EVENTS_BESIDE_PRESENCE`): the
        presence, else your events; never their sum (the design's B5, 6)."""
        if not EVENTS_BESIDE_PRESENCE:
            return self.presence
        return self.presence or self.yours


@dataclass(frozen=True)
class Part:
    """One part of the number: its value, the status of what it read (the
    WORST of its inputs: ``measured``, ``carried``, ``stated``; ``""`` where
    nothing is sized), its marks, and each input with its own status
    (``inputs``: :data:`SUPPLY` measured on limited and carried elsewhere,
    :data:`DELIVERED` stated, :data:`WORTH` carried, :data:`MIX`, the
    condition value, an X; :func:`input_line` words them)."""

    value: float = 0.0
    status: str = ""
    why: tuple[str, ...] = ()
    inputs: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Arrived:
    """A card's arrivals over a game, per seen copy: the four event parts (cards)
    and the presence part (points of win chance), each with its status and
    marks; the links counted 0 with their words; the reading (``timed`` or
    ``untimed``: Q4) and the statuses of the supply and the kind mix."""

    yours_creature: Part = Part()
    yours_noncreature: Part = Part()
    theirs_creature: Part = Part()
    theirs_noncreature: Part = Part()
    presence: Part = Part()
    left: tuple[tuple[str, str], ...] = ()
    reading: str = ""
    supply_status: str = ""
    mix_status: str = ""

    def events(self) -> Events:
        return Events(
            self.yours_creature.value,
            self.yours_noncreature.value,
            self.theirs_creature.value,
            self.theirs_noncreature.value,
            self.presence.value,
        )

    @property
    def worth(self) -> float:
        """Q3's scalar (:attr:`Events.worth`): the presence, else your events."""
        return self.events().worth


# ── the supply ─────────────────────────────────────────────────────────────────


def inputs_value(name: str) -> float:
    """A general input's value (``data/general_inputs.json``)."""
    return float(_figure(name, "value"))


def board_status(board: Board) -> str:
    """The supply's status on ``board`` (``meta.boards``): ``measured`` on
    limited, ``carried`` on Brawl and Commander."""
    return str(graveyard_supply_input()["meta"]["boards"][board.name])


def mix_status(board: Board) -> str:
    """The kind mix's status on ``board``: measured where the supply is, else
    STATED, read low (``meta.statuses``' ``avg``)."""
    return MEASURED if board_status(board) == MEASURED else STATED


def _last_turn() -> int:
    return max(int(t) for t in graveyard_supply_input()["supply"]["yours"][_MOMENT])


def supply_cell(side: str, turn: int, moment: str = _MOMENT) -> Mapping[str, Any]:
    """One cell of the supply: ``side`` (``yours`` / ``theirs``), ``moment``,
    own turn ``turn`` (past the last measured turn, that turn's: stated)."""
    cells = graveyard_supply_input()["supply"][side][moment]
    return cells[str(min(max(turn, 1), _last_turn()))]


def _bound_keys() -> tuple[int, ...]:
    """The mana value bounds the supply holds a cell for (``share_le``, and the
    same keys in ``avg.kind_le``)."""
    cell = graveyard_supply_input()["supply"][_YOURS][_MOMENT]["1"]
    return tuple(sorted(int(k) for k in cell["share_le"]))


def _bounded(bound: int | None) -> str | None:
    """The key of a mana value bound in the supply's ``share_le`` / ``kind_le``
    (:func:`_bound` reads only a bound the file holds a cell for)."""
    return None if bound is None else str(bound)


def _share(cell: Mapping[str, Any], bound: int | None) -> float:
    """The share of states holding at least one creature card the link can
    take."""
    key = _bounded(bound)
    return float(cell["share"] if key is None else cell["share_le"][key])


def _count(cell: Mapping[str, Any], link: EnterLink) -> float:
    """How many creature cards one use takes from a graveyard holding at least
    one: one, as from each player's; "up to N" ``E[min(N, X)]``; "all" or "any
    number" the mean (the
    count's distribution ``count_dist``, 5 or more read as 5), each given at
    least one."""
    if link.count in ("one", ONE_EACH):
        return 1.0
    dist = [float(x) for x in cell["count_dist"]]
    held = 1 - dist[0]
    if held <= 0:
        return 0.0
    if link.count == "up_to":
        most = link.amount or 1
        # E[min(N, X)] = sum over k = 1..N of P(X >= k)
        at_least = [sum(dist[k:]) for k in range(1, len(dist))]
        return sum(at_least[: min(most, len(at_least))]) / held
    return float(cell["mean"]) / held


def _mix(cell: Mapping[str, Any], bound: int | None) -> Mapping[str, float]:
    key = _bounded(bound)
    avg = cell["avg"]
    return avg["kind"] if key is None else avg["kind_le"][key]


def stock(kind: str, turn: int) -> float:
    """``r_k(t)``: one more creature of ``kind`` at the end of own turn
    ``turn`` (``body_presence.json``' ``kinds.yours``, route B), past the last
    rated turn that turn's (stated); an ``unread`` kind is worth 0."""
    data = body_presence_input()
    kinds = data["kinds"]["yours"]
    if kind not in kinds:
        return 0.0
    rated = int(data["meta"]["turns"]["rated"][-1])
    return float(kinds[kind][str(min(turn, rated))]["r"])


def average_worth(mix: Mapping[str, float], turn: int) -> float:
    """``S(t)``: the average graveyard creature's worth on own turn ``turn``,
    its kind mix's stock (the ``unread`` share counts 0)."""
    return sum(float(weight) * stock(kind, turn) for kind, weight in mix.items())


class _Graveyard(NamedTuple):
    """What one use finds, by own turn: the chance its graveyard(s) hold a card
    it can take (``held``), how many it takes given one (``count``), and the
    average card's worth given one (``worth``)."""

    held: float
    count: float
    worth: float


def _read(
    link: EnterLink,
    side: str,
    turn: int,
    board: Board,
    bound: int | None,
    moment: str = _MOMENT,
) -> _Graveyard:
    """What ``link`` finds on own turn ``turn`` in ``side``'s graveyard
    (``yours``; ``theirs``: the caster picks one opponent's of ``n``; ``any``:
    yours or any opponent's; ``one``: one opponent's own), the supply at
    ``moment`` (the START for a one-shot: the design's B2.1; the END for an
    end-step trigger: B2.2)."""
    n = board.opponents
    y, o = supply_cell(_YOURS, turn, moment), supply_cell(_THEIRS, turn, moment)
    py, po = _share(y, bound), _share(o, bound)
    cy, co = _count(y, link), _count(o, link)
    wy, wo = average_worth(_mix(y, bound), turn), average_worth(_mix(o, bound), turn)
    if side == _YOURS:
        if link.beside:  # a card of the other kind, where no creature card is
            kind = replace(link, types=(), narrowed=link.beside, creature=False)
            other = _kind_there(kind, y)
            py = 1 - (1 - py) * (1 - min(1.0, other))
        return _Graveyard(py, cy, wy)
    if side == _ONE:
        return _Graveyard(po, co, wo)
    if side == _THEIRS:
        return _Graveyard(1 - (1 - po) ** n, co, wo)
    weight_y, weight_o = py, n * po
    total = weight_y + weight_o
    if total <= 0:
        return _Graveyard(0.0, 0.0, 0.0)
    held = 1 - (1 - py) * (1 - po) ** n
    count = (weight_y * cy + weight_o * co) / total
    worth = (weight_y * wy + weight_o * wo) / total
    return _Graveyard(held, count, worth)


def _bound(link: EnterLink) -> tuple[int | None, str, tuple[str, ...]]:
    """The link's mana value bound the supply reads (``Cmc:LE:N`` / ``Cmc:LT:N``
    at a bound the file holds a cell for, the design's B2.1 "A mana-value bound
    reads ``share_le[N]`` and ``kind_le[N]``"; an X at ``costs.X_COST_VALUE``,
    its "A bound by X reads the stated ``X_COST_VALUE``"), the first narrowing
    token the supply does not read (``""`` for none) and the marks. Not read
    (the coordinator's G192, which takes the place of the design's "Any other
    narrowing … reads share and kind, marked stated, as a ceiling"): every other
    token (a "this turn" window, a subtype, a name, a power or parity bound, a
    supertype, a counter, a bound over the targets together: "total mana value
    4 or less", phase's ``TotalManaValue`` target constraint), a mana value
    bound the file holds no cell for, and a bound beside a count above one (the
    count's distribution is every creature card's, not the bound's). A
    repeating link's bound is read by :func:`link_word` (its cap's)."""
    bound: int | None = None
    marks: list[str] = []
    for token in link.narrowed:
        if token in _NO_NARROWING:
            continue
        kind, _, rest = token.partition(":")
        comparator, _, number = rest.partition(":")
        if kind != _MV or comparator not in (_AT_MOST, _BELOW):
            return None, token, ()
        if number == _X:
            value = int(X_COST_VALUE)
            marks.append(X_BOUND)
        elif number.isdigit():
            value = int(number)
        else:
            return None, token, ()
        value -= comparator == _BELOW
        if value not in _bound_keys() or link.count != "one":
            return None, token, ()
        bound = value if bound is None else min(bound, value)
    return bound, "", tuple(dict.fromkeys(marks))


# ── the timing ─────────────────────────────────────────────────────────────────


def arrival_rows(card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """``A(a)``: per seen copy, the share of copies of ``card`` cast on each own
    turn ``a`` (``Board.arrival``, the board's own, by its class: the share
    among games that reach ``a`` times that reach)."""
    return tuple(
        (turn, share * board.reaches[turn])
        for turn, share in board.arrival.turns(
            printed_value(card), board.reaches, arrival_class(stays_as(card))
        )
    )


def not_removed(card: dict, board: Board) -> float:
    """The share of an Aura's casts whose creature the same card does not remove as well
    ("Enchanted creature can't attack or block. {2}{W}: Exile enchanted creature."): one
    creature a cast, so what is removed is the removal number's alone and what holds it
    down counts on the other casts, never the two added. LOW: the turns it was held
    before the removal was paid for are not counted."""
    # what its own line puts into a library is no more held than what it kills
    removed, _link = impact(
        card, board, "theirs", accepts=lambda one: one.on_host, tucks_whole=True
    )
    if not removed:
        return 1.0
    held = board.timed_takes((("theirs", board.opponents),), 1, 1) * board.kill_level
    cast_on = held * sum(share for _turn, share in arrival_rows(card, board))
    if not cast_on or math.isclose(removed, cast_on):
        return 0.0
    return max(0.0, 1 - removed / cast_on)


def _over_a_game(
    read: Callable[[int], _Graveyard],
    rows: tuple[tuple[int, float], ...],
    board: Board,
    *,
    timed: bool,
) -> tuple[float, float]:
    """The cards and the presence one link's use takes over a game, per seen
    copy, before its chance: each arrival turn ``a`` at what the graveyard
    holds then, and, TIMED, the first own turn after it that holds a target,
    the holding taken as persistent (``(p(tau) - p(tau-1))+``, the share of
    games reaching ``tau`` among those reaching ``a``)."""
    last = len(board.reaches) - 1
    cards = points = 0.0
    found = {t: read(t) for t in range(1, last + 1)}
    for a, share in rows:
        here = found[a]
        got_cards = here.held * here.count
        got_points = here.held * here.count * here.worth
        if timed:
            for tau in range(a + 1, last + 1):
                first = max(0.0, found[tau].held - found[tau - 1].held)
                weight = first * board.reaches[tau] / board.reaches[a]
                got_cards += weight * found[tau].count
                got_points += weight * found[tau].count * found[tau].worth
        cards += share * got_cards
        points += share * got_points
    return cards, points


# ── a repeating reanimation (the design's B2.2) ────────────────────────────────

#: The graveyards a cap pools, by the link's side: (the supply's side, how many
#: of them). Yours; an opponent's the caster picks (each opponent's graveyard
#: is one it can pick); any graveyard (yours and each opponent's); one
#: opponent's own (an each-player put's, per opponent).
_POOLED: dict[str, Callable[[Board], tuple[tuple[str, int], ...]]] = {
    _YOURS: lambda _board: ((_YOURS, 1),),
    _THEIRS: lambda board: ((_THEIRS, board.opponents),),
    _ANY: lambda board: ((_YOURS, 1), (_THEIRS, board.opponents)),
    _ONE: lambda _board: ((_THEIRS, 1),),
}
#: The supply's keys a cap reads: the mean creature cards a graveyard holds and
#: the refill a round of creature cards (``refill.creature``).
_MEAN, _REFILL_KEY, _REFILL = "mean", "refill", "creature"
#: The end step (a trigger's ``step``) and the supply's END moment.
_END_STEP, _END = "End", "end"


def _moment(link: EnterLink) -> str:
    """The moment a repeating use reads the supply at (the file's ``meta.moments``:
    the END for an end-step trigger, the START for an upkeep trigger or a
    sorcery-speed use; every other use at the START, stated)."""
    return _END if link.step == _END_STEP else _MOMENT


def _pooled(board: Board, side: str, moment: str, turn: int, key: str) -> float:
    """The supply's ``mean`` or ``refill`` over the graveyards ``side`` pools."""
    total = 0.0
    for on, times in _POOLED[side](board):
        cell = supply_cell(on, turn, moment)
        total += times * float(cell[key] if key == _MEAN else cell[key][_REFILL])
    return total


def _cap(
    card: dict, board: Board, side: str, moment: str
) -> Callable[[int], tuple[float, float]]:
    """The cumulative cap of a card's repeating reanimations from ``side``'s
    graveyards, by own turn: ``graveyard_impact._held`` on the graveyard
    supply's creature cards (each copy's graveyards hold the supply's ``mean``
    as it arrives, plus its ``refill`` a round for each round it is out since)
    and the share of games the card is out. Outflows other than its own
    arrivals are the supply's own (its mean), never read again."""

    def refill(turn: int) -> float:
        return _pooled(board, side, moment, turn, _REFILL_KEY)

    def before(turn: int) -> float:
        # what the graveyards held before the round's refill: an arriving copy
        # then holds the supply's mean at its own turn
        return _pooled(board, side, moment, turn, _MEAN) - refill(turn)

    return _held(card, board, before=before, flow=refill)


@dataclass
class _Repeat:
    """One repeating link's arrivals over a game, per seen copy, before its
    chance: your cards (``cards``), one opponent's (``theirs``, an each-player
    put's), the presence of yours (``points``); the reading the count-once
    ceiling took (``read``, ``once`` where it counts once), the board inputs
    its uses read (``noted``), the side and moment it reads the supply at."""

    read: EnterLink
    once: bool
    profile: tuple[tuple[int, float], ...]
    noted: tuple[str, ...]
    side: str
    moment: str
    cards: float = 0.0
    points: float = 0.0
    theirs: float = 0.0


def use_plan(link: EnterLink, card: dict, board: Board) -> _Repeat:
    """A repeating link's reading by the count-once ceiling
    (``life_impact.reading``) and its uses by the shared machinery
    (``life_impact.uses``), by own turn. The machinery reads a link with no
    amount as one counted off what no board carries (``life_impact.held_back``);
    a put's count is read off the supply (:func:`_count`), so the link it reads
    carries its count's amount, one where the count names none."""
    vehicle = replace(link, amount=link.amount or 1)
    read = cast("EnterLink", reading(_as_life(vehicle), card, board))
    noted: list[str] = []
    profile = uses(
        _as_life(read),
        printed_value(card),
        as_it_ends(card, _as_life(read), board),
        stays_as(card),
        note=own_counts.told(read, noted.append),
    )
    side = _YOURS if each_player_puts(link) else _ZONE_SIDES[link.zone_whose]
    if read.own_use is not None and read.own_use.holds:
        # the Class's level and the card's own death among the count's uses
        at = own_counts.level(read, ())
        seen = tuple(dict.fromkeys(noted))
        return _Repeat(
            read, once=False, profile=at, noted=seen, side=side, moment=_moment(link)
        )
    if link.class_level:
        profile = gates.gained(
            gates.level_gate(card, link.class_level),
            printed_value(card),
            board,
            stays_as(card),
        )
    if link.itself_too:
        # its own death beside the others' of the kind it watches (as a maker's:
        # ``impact._count_uses``)
        own = replace(
            read, itself_too=False, own_death=True, watched=(), repeatable=False
        )
        both: dict[int, float] = dict(profile)
        for turn, count in use_plan(own, card, board).profile:
            both[turn] = both.get(turn, 0.0) + count
        profile = tuple(sorted(both.items()))
    profile = own_counts.level(read, profile, _left(read, card, board))
    # the reading the ceiling took counts once where the conservative rule
    # still holds it back (``life_impact.uses``)
    once = bool(held_back(_as_life(read), board))
    return _Repeat(
        read, once, profile, tuple(dict.fromkeys(noted)), side, _moment(link)
    )


def _left(link: EnterLink, card: dict, board: Board) -> Callable[[int], float] | None:
    """``own_counts.level``'s ``met``: the share the number takes off the uses of
    ``link`` afterwards for the line's own condition (:func:`_sized`)."""
    past, met = gates.lifted(link, card, board)
    left = met * (board.conditional if past.conditional else 1.0)
    return own_counts.left_of(link, lambda _turn: left)


def _was_there(link: EnterLink, card: dict) -> bool:
    """Whether the line's own count holds that the card ``link`` takes out of a
    graveyard was there (``own_counts.aimed``: it is a target)."""
    counted = link.own_use
    if counted is None or not counted.holds or link.from_zone != "graveyard":
        return False
    return own_counts.aimed(card, link, "Graveyard")


def _repeating(links: list[EnterLink], card: dict, board: Board) -> list[_Repeat]:
    """Every repeating link of ``card`` at once (the design's B2.2 and B2.9),
    each at its reading and uses (:func:`use_plan`): each use, on its own turn,
    takes ``min(p(t) c(t), left / out)`` cards times its uses that turn (what
    one of the games the card is out finds, at most what that game's
    graveyards hold), the uses together no more than ``left`` (:func:`_cap`,
    less what the card's uses before it took from the same graveyards): the
    cap carries across the card's uses and its links, turn by turn. An
    each-player put's opponents read their own graveyards (one opponent's cap,
    times ``n`` by the caller); its presence is yours alone."""
    plans = [use_plan(link, card, board) for link in links]
    caps: dict[tuple[str, str], Callable[[int], tuple[float, float]]] = {}
    taken: dict[tuple[str, str], float] = {}
    steps = sorted(
        (turn, index, count)
        for index, plan in enumerate(plans)
        for turn, count in plan.profile
    )
    for turn, index, count in steps:
        plan, link = plans[index], links[index]
        sides = [plan.side, *((_ONE,) if each_player_puts(link) else ())]
        for on in sides:
            key = (on, plan.moment)
            if key not in caps:
                caps[key] = _cap(card, board, on, plan.moment)
            there, out = caps[key](turn)
            left = max(0.0, there - taken.get(key, 0.0))
            bound = _bound(link)[0]
            if bound is not None:
                # the cap's cards the bound lets it take: by the share of graveyards
                # that hold one, above the cards' own share (read high)
                cell = supply_cell(
                    _YOURS if on == _YOURS else _THEIRS, turn, plan.moment
                )
                left *= _share(cell, bound) / _share(cell, None) if left else 1.0
            found = _read(link, on, turn, board, bound, plan.moment)
            if _was_there(plan.read, card):
                got = count * found.count
            elif out > 0:
                got = min(min(found.held * found.count, left / out) * count, left)
            else:
                got = 0.0
            taken[key] = taken.get(key, 0.0) + got
            if on == _ONE:
                plan.theirs += got
            else:
                plan.cards += got
                plan.points += got * found.worth
    return plans


# ── one link ───────────────────────────────────────────────────────────────────


def _at_arrival(link: EnterLink) -> bool:
    """Whether a one-shot is used as its card arrives, by its player's timing:
    a spell, or a trigger on the card's own entering or cast (``own_moment``),
    on its front face, not from the graveyard."""
    return (
        (
            link.delivery == "spell"
            or (link.own_moment and link.delivery.startswith("triggered"))
        )
        and not link.back_face
        and not link.graveyard
        and not link.own_death
    )


def link_word(link: EnterLink) -> str:
    """The word a link the number reads 0 carries (:data:`WORDS`), or ``""``
    for a link it sizes: a reanimation or each-player put from a graveyard, a
    one-shot used as its card arrives (slice A1) or a repeating one (slice
    A2) that takes a card the supply holds (not the card a trigger watched)."""
    if link.own_blink:
        return TURNS_OVER if link.transformed else BACK_AS_IT_WAS
    if begins_in_play(link):
        return BEGINS
    if returns_its_exile(link):
        return OWN_EXILE
    if returns_itself(link):
        return ITSELF_NO_CREATURE if link.returns_as == "noncreature" else ITSELF
    each = each_player_puts(link)
    if not (reanimates(link) or each):
        if cheats_in(link):
            return HAND
        if puts_from_library(link):
            return LIBRARY
        if puts_their_own(link):
            return HAND if link.from_zone == "hand" else LIBRARY
        return LAND_PUT if set(link.types) == {_LAND} else NO_VIEW
    zones = set(link.from_zone.split("+"))
    if each and zones == {"hand"}:
        return HAND
    if each and zones == {"library"}:
        return LIBRARY
    # "when enchanted creature dies, return it" is once a cast (Kaya's Ghostform)
    bearers = ATTACHED_EVENT in link.unpriced
    if link.repeatable or bearers:
        if link.named_by in _WATCHED_BY:
            return WATCHED
    elif not _at_arrival(link):
        return NOT_AT_ARRIVAL
    return _supply_word(link)


def _supply_word(link: EnterLink, *, every: bool = False) -> str:
    """The words :func:`link_word` gives after its timing: the zone, its owner
    and side, every graveyard's cards (``every`` reads them: the quick pass's
    :data:`EVERY_GRAVEYARD`), a noncreature put, a narrowing, a bound's cap."""
    each = each_player_puts(link)
    zones = set(link.from_zone.split("+"))
    if each and zones == {"exile"}:
        return EXILED_FIRST
    if zones != {"graveyard"}:
        return OTHER_ZONE
    if link.zone_whose == UNREAD_OWNER:
        return OWNER_UNREAD
    if each and link.zone_whose != "each":
        return NO_SIDE
    if not each and link.zone_whose not in _ZONE_SIDES:
        return NO_SIDE
    if (
        not each
        and not every
        and _ZONE_SIDES[link.zone_whose] == _ANY
        and link.count in {*_EVERY, ONE_EACH}
    ):
        return ALL_GRAVEYARDS
    if not link.creature:
        return NONCREATURE_PUT
    bound, unread, _ = _bound(link)
    if unread:
        return f"{NARROWING_UNREAD}: {unread}"
    return BOUND_CAP_UNREAD if link.repeatable and bound is not None else ""


def _as_life(link: EnterLink) -> LifeLink:
    """``link`` as ``life_impact.chance`` reads a link: the record facts every
    family's link carries, by name."""
    return cast("LifeLink", link)


def _marks(link: EnterLink, side: str, board: Board) -> list[str]:
    """What a sized link's reading leaves unread or states (the design's B2.1,
    B2.6)."""
    marks: list[str] = []
    if set(link.types) - {_CREATURE}:
        marks.append(OTHER_TYPES)
    elif board_status(board) != MEASURED:
        marks.append(MIX_STATED)
    if link.tapped:
        marks.append(TAPPED)
    if link.attacking:
        marks.append(ATTACKING)
    if link.leaves_with_it:
        marks.append(LEAVES_WITH_IT)
    if link.combat and not link.repeatable:
        marks.append(SNEAKED_IN)
    if link.lasts:
        marks.append(LASTS)
    if _HASTE in link.grants:
        marks.append(HASTE)
    if link.counters or set(link.grants) - {_HASTE}:
        marks.append(ENTERS_WITH)
    if side == _ANY:
        marks.append(INDEPENDENT)
    if each_player_puts(link):
        marks.append(OPPOSING_BODIES)
    marks.append(TAIL)
    return marks


class LinkArrived(NamedTuple):
    """One link's arrivals (:class:`Events`), the status of its events (the
    supply's on the board, stated where a narrowing is read as the whole
    supply), of its presence (the worse of that and the kind mix's) and its
    marks."""

    events: Events
    status: str = ""
    presence_status: str = ""
    marks: tuple[str, ...] = ()
    #: The events' inputs and the presence's, each with its own status.
    inputs: tuple[tuple[str, str], ...] = ()
    presence_inputs: tuple[tuple[str, str], ...] = ()


def link_arrivals(
    link: EnterLink,
    card: dict,
    board: Board,
    *,
    timed: bool = TIMED,
    repeat: _Repeat | None = None,
) -> LinkArrived:
    """What ``link`` puts onto the battlefield over a game for ``card``'s
    controller, per seen copy (:class:`LinkArrived`). A link the number does
    not size (:func:`link_word`) reads 0 and no status. A repeating link reads
    its uses and its cap (:func:`_repeating`): alone, or ``repeat``, its share
    of the card's links read together (:func:`arrivals`); ``timed`` is a
    one-shot's. A link the number words is read by the quick pass's row for its
    word where one reads it (:func:`quick_reading`), else 0."""
    link = own_counts.on(card, link, board)
    link = as_it_stands(gates.beside(link, card))
    if link_word(link):
        got = quick_reading(link, card, board) or LinkArrived(Events())
    else:
        got = _sized(link, card, board, timed=timed, repeat=repeat)
    if (lands := _lands_left_out(link, card)) and any(got.events):
        got = got._replace(marks=(*got.marks, lands))
    if any(got.events) and _exiles_a_count(link, card):
        got = got._replace(marks=(*got.marks, FOUND_EVERY_TIME))
    return _as_creatures(got) if link.animated else got


def _exiles_a_count(link: EnterLink, card: dict) -> bool:
    """Whether ``link`` puts a card found among the top cards of your library its line
    exiles, as many as something counts."""
    if link.named_by != _FOUND or link.from_zone != "library":
        return False
    at = gates.unit_of(card, link)
    counts = (
        getattr(effect.node, "count", None)
        for effect in (at[0].units[at[1]].effects if at else ())
        if tag_of(effect.node) == "ExileTop"
    )
    return any(fixed_count(count) is None for count in counts)


def _lands_left_out(link: EnterLink, card: dict) -> str:
    """What a put says that can bring a land beside what this number counts, where no
    land link of the card does (``mana.ManaLink``, kind ``land``): one that names lands
    beside another type, or several permanent cards of any. ``""`` for any other, for
    cards of a colour (a land has none: CR 202.2b), and for ONE permanent card, or one
    found among several: the best there is seldom a land."""
    one = link.count == _COUNT_ONE or (link.count == _COUNT_UP_TO and link.amount == 1)
    found = one and link.named_by == _FOUND
    named = _LAND in link.types and len(link.types) > 1 and not found
    several = link.types == (PERMANENT,) and (not one or _looks(link))
    coloured = any(one.partition(":")[0] == _HAS_COLOUR for one in link.narrowed)
    if not (named or several) or coloured or f"{_NON}:{_LAND}" in link.narrowed:
        return ""
    if any(
        made.kind == "land" and made.from_zone.lower() in ("", link.from_zone)
        for made in card_mana_links(card)
    ):
        return ""
    return A_LAND_LEFT_OUT if named and one else LANDS_LEFT_OUT


def _as_creatures(got: LinkArrived) -> LinkArrived:
    """``got`` with your noncreature cards filed as the creatures they arrive
    as (:attr:`EnterLink.animated`): the count is the same supply's."""
    e = got.events
    events = e._replace(
        yours_creature=e.yours_creature + e.yours_noncreature, yours_noncreature=0
    )
    return got._replace(events=events)


def _sized(
    link: EnterLink,
    card: dict,
    board: Board,
    *,
    timed: bool = TIMED,
    repeat: _Repeat | None = None,
    sides: tuple[tuple[str, int], ...] = (),
) -> LinkArrived:
    """A sized link's arrivals (:func:`link_arrivals`); ``sides``: the
    graveyards a one-shot reads instead of its own side, each times its count
    (the quick pass's :data:`EVERY_GRAVEYARD`)."""
    bound, _, narrowing = _bound(link)
    if link.repeatable and repeat is None:
        repeat = _repeating([link], card, board)[0]
    # the status of every input the events multiply: the supply's on the
    # board, the delivered share's and the condition value's as
    # ``general_inputs.json`` marks them for this link (``life_impact.
    # input_status``: the share is stated; the condition value, measured on
    # card draw and removal, is carried here), stated for an X bound; a
    # repeating link's at its reading, with the board rates its uses read
    used: list[str] = []
    read, met = gates.lifted(link if repeat is None else repeat.read, card, board)
    share = met * chance(_as_life(read), note=used.append)
    if repeat is not None:
        used.extend(repeat.noted)
    inputs = (
        (SUPPLY, board_status(board)),
        *(
            (_CHANCE_INPUTS.get(name, name), input_status(name, board, _as_life(link)))
            for name in dict.fromkeys(used)
        ),
        *(((X_INPUT, STATED),) if narrowing else ()),
    )
    status = _worst(st for _name, st in inputs)
    # each arrival's worth is the body file's stock, measured for cast bodies
    # on limited and carried here; the kind mix the supply's
    presence_inputs = (*inputs, (WORTH, CARRIED), (MIX, mix_status(board)))
    each = each_player_puts(link)
    side = _YOURS if each else _ZONE_SIDES[link.zone_whose]
    if repeat is not None:
        cards, points, theirs = repeat.cards, repeat.points, repeat.theirs
    else:
        rows = _once(link, card, board)
        there = _was_there(link, card)
        timed = timed and not there

        def read(on: str):  # noqa: ANN202 — own turn -> _Graveyard
            def at(turn: int) -> _Graveyard:
                found = _read(link, on, turn, board, bound)
                return found._replace(held=1.0) if there else found

            return at

        # nobody holds a creature back for the card its first hit brings
        timed = timed and not link.combat
        cards = points = 0.0
        for on, times in sides or ((side, 1),):
            got_cards, got_points = _over_a_game(read(on), rows, board, timed=timed)
            cards, points = cards + times * got_cards, points + times * got_points
        # theirs: the same one-shot on one opponent's own graveyard (B2.6)
        theirs = _over_a_game(read(_ONE), rows, board, timed=timed)[0] if each else 0.0
    cards, points = cards * share, points * share
    if link.lasts or not link.fights:
        points = 0.0
    # a sized link can be a creature (:func:`link_word`): its noncreature
    # parts stay 0 until a noncreature supply is measured
    got = Events(yours_creature=cards, presence=points)
    if each:
        # theirs: n times one opponent's own graveyard, events only (B2.6)
        got += Events(theirs_creature=theirs * share * board.opponents)
    marks = (*narrowing, *_marks(link, side, board), *_repeat_marks(link, repeat))
    return LinkArrived(
        got,
        status,
        _worst(st for _name, st in presence_inputs) if got.presence else "",
        tuple(dict.fromkeys(marks)),
        inputs,
        presence_inputs if got.presence else (),
    )


def _once(link: EnterLink, card: dict, board: Board) -> tuple[tuple[int, float], ...]:
    """Own turns and the uses on them of a one-shot used as its card arrives, at its
    line's own count (``own_counts.level``)."""
    value, stays = printed_value(card), stays_as(card)
    rows = arrival_rows(card, board)
    if link.own_use is not None and link.own_use.holds:
        return own_counts.level(link, ())
    rows = gates.cut(link, rows, value, board, stays, once=True)
    return own_counts.level(link, rows, _left(link, card, board))


def _repeat_marks(link: EnterLink, repeat: _Repeat | None) -> list[str]:
    """What a repeating link's reading states or caps (the design's B2.2)."""
    if repeat is None:
        return []
    marks = [CAPPED]
    if repeat.once:
        marks.append(ONCE)
    if link.step not in _STEPS:
        marks.append(AT_START)
    return marks


# ── the quick pass ─────────────────────────────────────────────────────────────


def _per_use(link: EnterLink) -> float:
    """The cards one use puts where its supply is not read: one; "up to N" N;
    any other count (all, any number, a dig's kept cards) one (stated:
    :data:`ONE_A_USE`)."""
    if link.count == _COUNT_UP_TO:
        return float(link.amount or 1)
    return 1.0


def _find_token_read(token: str) -> bool:
    """Whether a find or hold share of 1 reads a narrowing ``token``
    (:data:`_FIND_KINDS`; a negated token, a card type or a subtype; an
    ``Either`` of such arms). Any other token is unread (fails closed)."""
    kind, _, rest = token.partition(":")
    if kind == _EITHER:
        return all(_find_token_read(arm) for arm in rest.split("|"))
    if kind == _NON:
        return True
    return kind in _FIND_KINDS


def _find_unread(link: EnterLink) -> str:
    """The first narrowing token of ``link`` a share of 1 does not read (the
    tokens :func:`_bound` skips aside), ``""`` for none."""
    return next(
        (
            token
            for token in link.narrowed
            if token not in _NO_NARROWING and not _find_token_read(token)
        ),
        "",
    )


def _uses_decline(link: EnterLink, word: str) -> str:
    """Why the uses formula declines ``link`` (the reason's word), ``""`` where
    it reads it: one player's put from a zone whose side the use machinery
    knows; and, for a library or hand put, no land (the mana family's), a typed
    card (the tree leaves "a basic land card", "if it's a land card" and "a
    permanent card" untyped) and no narrowing a share of 1 does not stand for
    (G292.1, G292.3)."""
    if each_player_puts(link) or link.zone_whose not in _ZONE_SIDES:
        return ZONE_UNREAD
    if word == ITSELF:
        return ""
    if word == HAND and link.named_by == _FOUND and link.conditional:
        return BATTLEFIELD_ARM
    if word not in (LIBRARY, HAND):
        return "" if link.types else UNTYPED_PUT
    if set(link.types) == {_LAND}:
        return LAND_PUT
    unread = _find_unread(link)
    if unread:
        return f"{NARROWING_UNREAD}: {unread}"
    return "" if link.types else UNTYPED_PUT


def _uses_reads(link: EnterLink, word: str) -> bool:
    """Whether the uses formula reads ``link`` (:func:`_uses_decline`)."""
    return not _uses_decline(link, word)


def _counted_by_nobody(link: EnterLink) -> str:
    """The true word of a put whose chance no file holds, ``""`` for any other: a
    card found by name (is a copy left?), and a card's own discard by an
    opponent's effect."""
    if _NAMED in link.narrowed:
        return NAMED_COPY
    return ITS_DISCARD if its_own_discard(link) else ""


def its_own_discard(link: EnterLink) -> bool:
    """Whether the card itself is put onto the battlefield in place of its discard by an
    opponent's effect ("instead of putting it into your graveyard")."""
    return link.itself and link.from_zone == "hand" and link.delivery == "replacement"


def _noncreature_decline(link: EnterLink) -> str:
    """Why no kind a deck's cards are counted by answers a one-shot put of a noncreature
    permanent card out of your own graveyard (:func:`_of_a_kind`), ``""`` for none."""
    if link.repeatable or link.zone_whose != _YOURS:
        return ""
    unread = next((t for t in link.narrowed if t not in _NO_NARROWING), "")
    if unread:
        return f"{NARROWING_UNREAD}: {unread}"
    return "" if link.types else UNTYPED_PUT


def left_word(link: EnterLink) -> str:
    """The word a link the number leaves at 0 carries: :func:`link_word`, and
    where a quick-pass row for that word declines the link, the reason it
    declines it (G292: the land, the narrowing, the zone, the untyped card, the
    watched card)."""
    word = link_word(link)
    if word and (nobody := _counted_by_nobody(link)):
        return nobody
    if word == NONCREATURE_PUT:
        return _noncreature_decline(link) or word
    row = qp.row_for(ENTERS, word) if word else None
    if row is None:
        return word
    formula = row["formula"]
    why = ""
    if formula == USES:
        why = _uses_decline(link, word)
    elif formula == TIMED_BY_USES:
        why = WATCHED if link.named_by in _WATCHED_BY else _supply_word(link)
        why = why or ("" if link.types else UNTYPED_PUT)
    elif formula == EVERY_GRAVEYARD and not link.repeatable:
        why = _supply_word(link, every=True)
        why = why or ("" if link.types else UNTYPED_PUT)
    return why or word


def _as_quick(got: LinkArrived, row: Mapping[str, Any]) -> LinkArrived:
    """``got`` as the row's quick-pass reading: its statuses QUICK PASS, the
    row's id among its inputs and its mark among its marks."""
    mark = (str(row["id"]), qp.QUICK)
    return got._replace(
        status=qp.QUICK,
        presence_status=qp.QUICK if got.events.presence else "",
        marks=(str(row["mark"]), *got.marks),
        inputs=(*got.inputs, mark),
        presence_inputs=(*got.presence_inputs, mark) if got.events.presence else (),
    )


def _chance_inputs(
    link: EnterLink, board: Board, used: Iterable[str]
) -> tuple[tuple[str, str], ...]:
    """The inputs ``life_impact.chance`` and the use machinery read, each with
    its own status (as :func:`_sized` names them)."""
    return tuple(
        (_CHANCE_INPUTS.get(name, name), input_status(name, board, _as_life(link)))
        for name in dict.fromkeys(used)
    )


def as_it_stands(link: EnterLink) -> EnterLink:
    """``link``, a put of a Saga read as a creature's where most Sagas of the decks of
    the sets that play its card are creatures as well ("Return target Saga card … to the
    battlefield": FINAL FANTASY's Summons, on Rydia, Summoner of Mist): no more of them
    are than those decks play enchantment creatures (``card_kinds.played``)."""
    if link.creature or _SAGA not in link.narrowed:
        return link
    sagas = ck.of_spells(_SAGA_KIND, link.card)
    bodies = ck.played(lambda has, _mv: {_CREATURE, "Enchantment"} <= has, link.card)
    return replace(link, creature=True) if bodies > sagas - bodies else link


def _put(link: EnterLink, cards: float) -> Events:
    """``cards`` put onto the battlefield, a creature's or a noncreature's part by the
    link's own fact (:attr:`EnterLink.creature`): under your control, or theirs where
    another player puts one of their own (``labels.puts_their_own``)."""
    body = _creature_part(link) if link.creature else 0.0
    creature, rest = cards * body, cards * (1 - body)
    if puts_their_own(link):
        return Events(theirs_creature=creature, theirs_noncreature=rest)
    return Events(yours_creature=creature, yours_noncreature=rest)


def _creature_part(link: EnterLink) -> float:
    """How much of a put is a creature's: all of it, but of "a permanent card" the
    share of a deck's nonland permanent cards, under the put's mana value bound, that
    are creatures (``data/card_kinds.json``)."""
    if link.types != (PERMANENT,):
        return 1.0
    most = _bound(link)[0]

    def share(kinds: frozenset[str]) -> float:
        return ck.played(
            lambda has, value: bool(has & kinds) and (most is None or value <= most)
        )

    return share(frozenset({_CREATURE})) / share(_NONCREATURE_TYPES | {_CREATURE})


def die_share(link: EnterLink) -> float:
    """How often the die the ability rolls comes up on the link's own row ("20: Return
    this card to the battlefield tapped"), 1 for a link that is no such row."""
    return math.prod(
        b.share for b in link.branch if b.kind == "die" and b.share is not None
    )


def _hand_holds(link: EnterLink, turn: int) -> float:
    """The chance your hand on own turn ``turn`` holds a card of the types ``link`` puts
    from it, for a line whose uses are counted: the card is chosen as the ability
    resolves (CR 608.2c), so a use is logged with none in hand. What else it asks of
    the card is unread (high)."""
    from mtg_utils._analysis.links import draw_impact as di

    types = frozenset(link.types)
    asked = _EVERY_PERMANENT if PERMANENT in types else types - {_LAND}
    lands = ck.off_the_top((ck.LAND,))
    of_it = (1 - lands) * ck.played(lambda has, _mv: bool(has & asked))
    if {PERMANENT, _LAND} & types:
        of_it += lands
    return 1 - math.exp(-di._hand_at(turn) * of_it)  # noqa: SLF001


def _by_uses(
    link: EnterLink, card: dict, board: Board, row: Mapping[str, Any]
) -> LinkArrived:
    """The :data:`USES` formula: the link's expected uses over a game per seen
    copy by the shared machinery (``life_impact.reading`` and ``uses``, as a
    repeating reanimation reads them: :func:`use_plan`), each putting
    :func:`_per_use` cards, times the row's stated share where it names one
    (a find or hold share) and the link's chance; events only. A card another player
    puts is read by the same rows (their hand holds one as yours does: stated), one
    for each opponent where each puts one."""
    plan = use_plan(link, card, board)
    used: list[str] = []
    read, met = gates.lifted(plan.read, card, board)
    share = met * chance(_as_life(read), note=used.append) * die_share(link)
    if row.get("factor"):
        share *= qp.factor(row)
    if link.saddled:
        share *= having.turn_counts()["saddled"]
    used.extend(plan.noted)
    counted = plan.read.own_use
    asks_the_hand = counted is not None and counted.holds and link.from_zone == "hand"
    cards = sum(
        count * (_hand_holds(link, turn) if asks_the_hand and not link.itself else 1.0)
        for turn, count in plan.profile
    )
    cards *= _per_use(link) * share
    marks = [EVENTS_ONLY]
    if puts_their_own(link):
        marks.append(OPPOSING_BODIES)
        cards *= board.opponents if link.each_opponent else 1
    if link.count not in (_COUNT_ONE, _COUNT_UP_TO):
        marks.append(ONE_A_USE)
    if plan.once:
        marks.append(ONCE)
    inputs = _chance_inputs(link, board, used)
    return LinkArrived(_put(link, cards), "", "", tuple(marks), inputs)


def seeks_a_copy(link: EnterLink) -> bool:
    """Whether a put by the card's own name looks for ANOTHER copy, in your library. One
    from a graveyard or from exile brings back the card itself (Rekindling Phoenix), and
    so does a library it was shuffled into (Mirror-Mad Phantasm)."""
    return link.own_name and link.from_zone == "library" and link.zone_whose == _YOURS


def _another_copy(link: EnterLink, card: dict, board: Board) -> LinkArrived | None:
    """Row R2N.G4: a put of another copy of the card itself from your library, by its
    name: the link's uses as :func:`_by_uses` reads them, each at the counted share of
    such looks that had a copy left (``card_kinds.own_copies``), by how many came before
    it on the mean. ``None`` for a zone beside the library or a price no use reads."""
    row = qp.row(NAMED_ROW)
    if link.unpriced or not seeks_a_copy(link):
        return None
    got = _by_uses(link, card, board, row)
    uses = sum(got.events)
    kind = ck.PAID_COPY if link.delivery == "activated" else ck.ONE_COPY
    # from look to look, each stretch at the mean of its two ends
    stops = [*range(math.ceil(uses)), uses]
    left = [ck.own_copies(kind, at, 1, card, board) for at in stops]
    there = sum(
        (stop - at) * fmean(ends)
        for (at, stop), ends in zip(pairwise(stops), pairwise(left), strict=True)
    )
    return got._replace(events=_put(link, there))


def _other_name(link: EnterLink, card: dict, board: Board) -> LinkArrived:
    """Row R2N.step.c3: a put of a card by a name that is not its own: the link's uses,
    each name's one card in the deck as seldom as the row says, times the counted chance
    of a second copy of the card once for each copy its cost exiles from your graveyard.
    Which card a name names is on no tree: filed as no creature, its body unread."""
    got = _by_uses(link, card, board, qp.row(OTHER_NAME_ROW))
    there = link.names * board.second_copy() ** link.namesakes
    return got._replace(
        events=_put(replace(link, creature=False), sum(got.events) * there)
    )


def _same_name(link: EnterLink, card: dict, board: Board) -> LinkArrived:
    """Row R2N.step.c6: every other card with the returned creature card's name, beside
    that return: its own arrivals once more, as often as a second copy of a card is seen
    (``Board.second_copy``; none in a singleton deck)."""
    first = replace(link, narrowed=(), types=(_CREATURE,), count=_COUNT_ONE)
    got = link_arrivals(first, card, board)
    more = board.second_copy()
    return got._replace(events=Events(*(more * value for value in got.events)))


def _opening_hand(link: EnterLink, board: Board) -> LinkArrived:
    """The :data:`OPENING_HAND` formula: a card that may begin the game on the
    battlefield (CR 103.6a) does so from the opening hand, which holds the
    starting hand size of the deck's cards (CR 103.5, ``graveyard_supply.json``
    ``meta.opening_hand``): per seen copy, that hand's share of the cards a
    game sees (``Board.cards_seen``), times the link's chance; events only."""
    used: list[str] = []
    share = chance(_as_life(link), note=used.append)
    hand = float(graveyard_supply_input()["meta"]["opening_hand"]["value"])
    cards = min(1.0, hand / board.cards_seen) * share
    inputs = _chance_inputs(link, board, used)
    return LinkArrived(_put(link, cards), "", "", (EVENTS_ONLY,), inputs)


def _noncreature(link: EnterLink, card: dict, board: Board) -> LinkArrived:
    """A one-shot put of a noncreature, nonland permanent card of ANY type from your
    graveyard as its card arrives (:func:`_one_card`) takes, on its cast
    turn, the mean noncreature nonland permanent cards your graveyard holds
    (the supply's ``nonland_permanent`` mean less its creature cards' mean, at
    the START of that own turn), at most the count it names; per seen copy
    over the board's cast turns (``Board.arrival``), times the link's chance;
    untimed; events only (noncreatures have no worth)."""
    used: list[str] = []
    read, met = gates.lifted(link, card, board)
    share = met * chance(_as_life(read), note=used.append)
    most = 1.0 if link.count == _COUNT_ONE else _per_use(link)
    every = link.count not in (_COUNT_ONE, _COUNT_UP_TO)
    cards = 0.0
    there = 1.0 if _was_there(link, card) else 0.0
    for turn, weight in _once(link, card, board):
        cell = supply_cell(_YOURS, turn)
        held = max(0.0, float(cell[_NONLAND_PERMANENT][_MEAN]) - float(cell[_MEAN]))
        cards += weight * max(there, held if every else min(most, held))
    inputs = ((SUPPLY, board_status(board)), *_chance_inputs(link, board, used))
    return LinkArrived(_put(link, cards * share), "", "", (UNTIMED,), inputs)


def _one_card(link: EnterLink, card: dict, board: Board) -> LinkArrived | None:
    """The :data:`ONE_CARD` formula, ``None`` where the narrowing stays unread: a
    put from a graveyard asked in a way the supply holds no cell for reads what the
    supply does hold. A mana value bound by the card's own power is its printed
    power's; "non-Bear" is every creature card; a bound beside a count above one is
    one card under it (a floor); a noncreature, nonland permanent card reads that
    supply, its bound unread. A condition the card's own text does not bring stays
    unread (Barrowin's completed dungeon: nobody counts one)."""
    if link.named_by in _WATCHED_BY:
        return None
    if link.conditional and not link.own_condition:
        return None
    if not link.creature:
        rest = {t for t in link.narrowed if not t.startswith(f"{_MV}:")}
        whole = not link.types and rest == _NOT_A_CREATURE
        held = whole and link.zone_whose == _YOURS and _at_arrival(link)
        return _noncreature(link, card, board) if held else None
    counted = f"{_MV}:{_AT_MOST}:counted"
    kept = [
        f"{_MV}:{_AT_MOST}:{link.own_bound}"
        if token == counted and link.own_bound
        else token
        for token in link.narrowed
        if token in _NO_NARROWING
        or not token.startswith(f"{_NON}:")
        or token.removeprefix(f"{_NON}:") in {*_NONCREATURE_TYPES, _CREATURE, _LAND}
    ]
    one = replace(link, narrowed=tuple(kept), count=_COUNT_ONE, amount=1)
    if not one.types or _supply_word(one) not in ("", BOUND_CAP_UNREAD):
        return None
    if link_word(one) == "":
        return _sized(one, card, board)
    return _sized(one, card, board, repeat=_repeating([one], card, board)[0])


def _asked_otherwise(
    link: EnterLink, card: dict, board: Board
) -> tuple[LinkArrived, str] | None:
    """A put the :data:`ONE_CARD` formula leaves, in asks the supply holds a cell for
    (``asked_puts.arms``), added; and the row that reads it."""
    if link.named_by in _WATCHED_BY or not link.creature:
        return None
    row, arms = asked_puts.arms(link, card, board)
    total: LinkArrived | None = None
    for share, one in arms:
        got = _one_card(one, card, board)
        if got is None:
            return None
        part = got._replace(events=got.events.times(share))
        total = (
            part if total is None else total._replace(events=total.events + part.events)
        )
    return (total, row) if total else None


# ── a creature card back for one turn (rows W8.1, W8.2) ───────────────────────

#: The words the two rows read.
EXILE_FILLED = "a creature card its own line exiled out of a graveyard, for one turn"
KILLED_BACK = "the creature card the same line has just killed, for one turn"
_KILLED_THIS_WAY = "ZoneChangedThisWay"


def _exiled_out_of(link: EnterLink, card: dict) -> str:
    """Whose graveyards the card's own other line exiles the cards from that ``link``
    puts back, ``""`` where it exiles them from elsewhere."""
    whose = {
        move.zone_whose
        for move in card_graveyard_links(card)
        if (move.card, move.event, move.to) == (link.card, "leaves", "exile")
    }
    return next(iter(whose)) if len(whose) == 1 and whose <= set(_ZONE_SIDES) else ""


def _kill_of(link: EnterLink, card: dict) -> deaths.DeathLink | None:
    """The kill of the same line whose creature ``link`` puts back."""
    return next(
        (
            kill
            for kill in deaths.card_leave_links(card, side_share("theirs"))
            if kill.ability == link.ability
            and kill.creature
            and kill.verb in link.with_effects
            and kill.delivery == link.delivery
            and kill.whose in ("either", "theirs")
        ),
        None,
    )


def one_turn_return(link: EnterLink, card: dict) -> Mapping[str, Any] | None:
    """The row that reads a creature card ``link`` puts back for one turn from a place
    no view holds; ``None`` for every other link."""
    if not (link.lasts and link.creature) or link.returns_as or returns_itself(link):
        return None
    word = ""
    if returns_its_exile(link) and _exiled_out_of(link, card):
        word = EXILE_FILLED
    elif link.asks_for == _KILLED_THIS_WAY and _kill_of(link, card) is not None:
        word = KILLED_BACK
    return qp.row_for(ENTERS, word) if word else None


def stays_a_turn(link: EnterLink) -> bool:
    """Whether ``link`` puts a creature onto the battlefield that is gone with the turn
    (:attr:`EnterLink.lasts`)."""
    return bool(link.lasts and link.creature) and not link.returns_as


def fights_that_turn(link: EnterLink, card: dict) -> bool:
    """Whether a creature that stays one turn attacks or blocks in it. It attacks where
    it comes attacking (CR 508.4) or has haste (CR 302.6): the put's own grant, one
    another sentence of the same ability gives ("Creatures you control gain haste until
    end of turn"), or a static of the card on your creatures. It may block where an
    instant can put it there on an opponent's turn (CR 509.1a)."""
    if link.attacking or _HASTE in link.grants:
        return True
    face = next((t for t in trees_for(card) if t.name == link.card), None)
    if link.cast and face is not None and face.is_type("Instant"):
        return True
    return any(
        bp.HASTE in given.keywords
        and given.side == "yours"
        and (
            given.unit == link.unit
            or (
                (given.held == STATIC and given.who == "group")
                and not (given.narrowed or given.conditional)
            )
        )
        for given in card_boost_links(card)
    )


def _back_for_a_turn(
    link: EnterLink, card: dict, board: Board, row: Mapping[str, Any]
) -> LinkArrived:
    """The cards ``link`` puts back (:func:`one_turn_return`): on the turns the
    graveyards its own exile takes from hold a creature card; or as often as its line
    kills a creature that is a card (a token is none, CR 111.6)."""
    kill = _kill_of(link, card) if row["word"].endswith("KILLED_BACK") else None
    if kill is None:
        whose = _exiled_out_of(link, card)
        held = replace(link, from_zone="graveyard", zone_whose=whose, named_by="target")
        got = _sized(held, card, board)
        got = got._replace(marks=tuple(m for m in got.marks if m not in (LASTS, HASTE)))
        return _as_quick(got, row)
    cards = replace(kill, narrowed=(*kill.narrowed, "NonToken"))
    back = card_link_impact(card, cards, board, "theirs")
    return _as_quick(LinkArrived(Events(yours_creature=back), STATED), row)


def quick_reading(link: EnterLink, card: dict, board: Board) -> LinkArrived | None:
    """The quick pass's reading of a link the number words (``data/
    quick_pass.json``' row for its word, family :data:`ENTERS`), marked QUICK
    PASS (:func:`_as_quick`); ``None`` where no row reads the word or the
    row's formula does not read this link (the word kept)."""
    word = link_word(link)
    if (turn := one_turn_return(link, card)) is not None:
        return _back_for_a_turn(link, card, board, turn)
    if word and link.own_name:
        copy = _another_copy(link, card, board)
        return _as_quick(copy, qp.row(NAMED_ROW)) if copy else None
    if word and link.names and link.zone_whose == _YOURS:
        got = _other_name(link, card, board)
        return _as_quick(got, qp.row(OTHER_NAME_ROW)) if any(got.events) else None
    if word and its_own_discard(link):
        row = qp.row(ITS_DISCARD_ROW)
        cards = _put(link, qp.factor(row))
        return _as_quick(LinkArrived(cards, "", "", (EVENTS_ONLY,), ()), row)
    if word and beside_the_one(link):
        got = _same_name(link, card, board)
        return _as_quick(got, qp.row(SAME_NAME_ROW)) if any(got.events) else None
    asked = _supply_word(link) if word == NOT_AT_ARRIVAL else word
    narrow = (
        asked.startswith(NARROWING_UNREAD)
        or word == BOUND_CAP_UNREAD
        or (word == NONCREATURE_PUT and not link.types)
    )
    row = qp.row_for(ENTERS, NARROWING_UNREAD if narrow else word) if word else None
    if word == OTHER_ZONE and "library" in link.from_zone:
        # a search of both zones; one for a card under an X brings what the X buys it
        # ("with X additional counters": Vision Quest, on no tree), and stays unread
        x = any(t.endswith(f":{_X}") for t in link.narrowed)
        word, row = LIBRARY, None if x else qp.row_for(ENTERS, LIBRARY)
    elif (
        word == OTHER_ZONE  # your hand or graveyard
        or (word == NO_VIEW and link.zone_whose == _THEIRS)  # an opponent's library
        # an artifact card may be a creature's too, and is no enchantment: its own
        # type's share of the graveyard, never the noncreature permanents of every type
        or (word == NONCREATURE_PUT and not narrow)
    ):
        row = qp.row(KIND_ROW)
    if row is None:
        return None
    formula = row["formula"]
    got: LinkArrived | None = None
    if formula == ONE_CARD:
        got = _one_card(link, card, board)
    if formula == USES and _uses_reads(link, word) and not _of_a_look(link):
        got = _by_uses(link, card, board, row)
    elif (
        formula == TIMED_BY_USES
        and link.named_by not in _WATCHED_BY
        and not _supply_word(link)
        and link.types
    ):
        got = _sized(link, card, board, repeat=_repeating([link], card, board)[0])
    elif (
        formula == EVERY_GRAVEYARD
        and not link.repeatable
        and not _supply_word(link, every=True)
        and link.types
    ):
        sides = ((_YOURS, 1), (_ONE, board.opponents))
        got = _sized(link, card, board, sides=sides)
    elif formula == OPENING_HAND:
        got = _opening_hand(link, board)
    if (
        got is None
        and formula == ONE_CARD
        and (other := _asked_otherwise(link, card, board))
    ):
        got, row = other[0], qp.row(other[1])
    if got is None and (kind := _of_a_kind(link, card, board)) is not None:
        got, row = kind, qp.row(KIND_ROW)
    elif got is None and formula == USES and _uses_reads(link, word):
        # a look each time an unpriced condition is met (Arthur, Marigold Knight): one a
        # use, though the look may hold none (a little high)
        got = _by_uses(link, card, board, row)
    if got is None or not any(got.events):
        return None
    if link.class_level:
        got = got._replace(marks=(*got.marks, str(qp.row(LEVEL_ROW)["mark"])))
    return _as_quick(got, row)


# ── a kind of card, by what a deck holds of it (row R2N.G4.c1) ─────────────────

KIND_ROW, LEVEL_ROW = "R2N.G4.c1", "R2N.G9.c1"
_EVERY_PERMANENT: frozenset[str] = _NONCREATURE_TYPES | {_CREATURE}
_ENERGY = "energy"
#: "From your hand or graveyard": the zones are the link's own (``from_zone``).
_TWO_ZONES = "InAnyZone"


def _of_a_look(link: EnterLink) -> bool:
    """Whether a put takes cards of a kind a deck's cards are counted by from the top N
    of a library ("Look at the top five cards of your library. Put any number of
    permanent cards from among them onto the battlefield"): as many as the look holds,
    at most what the text allows (:func:`_of_a_kind`), never one a use."""
    return bool(_looks(link)) and _kind_share(_as_looked(link)) is not None


def _looks(link: EnterLink) -> int:
    """How many cards a look at the top of a library sees, an X at the shared X; 0 for
    no look and a count no number fixes."""
    return round(X_COST_VALUE) if link.looks_x else link.looks


def _as_looked(link: EnterLink) -> EnterLink:
    """``link`` less a mana value bound nobody counts ("less than or equal to this
    creature's power"), which the one condition value stands for as it does in a search
    for a narrowed kind (:func:`_of_a_kind`). A bound by the lands you control on an
    ability paid for with mana is that much mana: as many lands at least paid it (Loot,
    Exuberant Explorer: six; low by the lands beyond them)."""
    counted = f"{_MV}:{_AT_MOST}:counted"
    if not _looks(link) or counted not in link.narrowed:
        return link
    kept = tuple(t for t in link.narrowed if t != counted)
    paid = link.delivery == "activated" and link.mana_in
    if link.bound_on == asked_puts.LANDS_OUT and paid:
        kept = (*kept, f"{_MV}:{_AT_MOST}:{link.mana_in}")
    return replace(link, narrowed=kept)


def _kind_share(link: EnterLink) -> tuple[float, ...] | None:
    """The share of a deck's creature cards, of its other nonland permanent cards, and
    of all its nonland cards, that ``link`` may take: its card types
    (``data/card_kinds.json``), a subtype by the decks of the sets that play it
    (``data/kinds_in_decks.json``: a creature card where the link's card can be one,
    else one of the others); ``None`` for a term neither file holds. A mana value equal
    to the X it pays asks no more than that mana."""
    pooled, own = _kind_share_in(link, ""), _kind_share_in(link, link.card)
    if pooled is None or own is None:
        return None
    return tuple(
        ck.settled(lambda at, i=i: own[i] if at else pooled[i], link.card)
        for i in range(len(pooled))
    )


def _kind_share_in(link: EnterLink, at: str) -> tuple[float, ...] | None:
    """:func:`_kind_share` in the sets that play ``at`` (``card_kinds.in_its_sets``):
    what is of the kind there, the first two over the POOLED share of creature cards and
    of the others, whose counted cards in a graveyard they are multiplied by."""

    def others(has: frozenset[str], _mv: int) -> bool:
        return has <= _EVERY_PERMANENT and _CREATURE not in has

    rest = ck.played(others)
    whole = ck.played(lambda has, _mv: _CREATURE in has)
    asked = [t for t in link.narrowed if t not in _NO_NARROWING and t != _TWO_ZONES]
    asked = [t for t in asked if t != f"{_MV}:EQ:{_X}"]
    if link.types and (both := _creatures_under(link, asked, at)) is not None:
        return both / whole, 0.0, both
    if _looks(link) and (parts := _permanents_under(link, asked, at)) is not None:
        return parts[0] / whole, parts[1] / rest, sum(parts)
    if set(asked) == _NOT_A_CREATURE - _NO_NARROWING and not link.types:
        return 0.0, 1.0, ck.played(others, at)
    if not asked and link.types and set(link.types) <= _EVERY_PERMANENT:
        types = frozenset(link.types)
        both = ck.played(lambda has, _mv: _CREATURE in has and bool(has & types), at)
        other = ck.played(
            lambda has, _mv: _CREATURE not in has and bool(has & types), at
        )
        return both / whole, other / rest, both + other
    low = 1.0
    if _CREATURE in link.types and len(asked) > 1:
        # "a Hero creature card with mana value 3 or less": the share of the creature
        # cards under the bound taken as every kind's (stated)
        bound = [t for t in asked if t.startswith(f"{_MV}:{_AT_MOST}:")]
        if (under := _creatures_under(link, bound, at)) is not None:
            low = under / ck.played(lambda has, _mv: _CREATURE in has, at)
            asked = [t for t in asked if t not in bound]
    names = [
        arm.removeprefix("Subtype:")
        for token in asked
        for arm in token.removeprefix(f"{_EITHER}:").split("|")
        if arm.startswith("Subtype:")
    ]
    if len(asked) != 1 or not names:
        return None
    if len(names) != len(asked[0].split("|")):
        return None
    kinds = "kinds:" + "|".join(names)
    share = ck.of_spells(kinds, at) * low
    if at and share == ck.of_spells(kinds) * low:
        # a kind no row of its sets holds (a Cave): the pooled decks throughout
        return _kind_share_in(link, "")
    if link.creature:
        return share / (whole + rest), share / (whole + rest), share
    return 0.0, share / rest, share


def _permanents_under(
    link: EnterLink, asked: list[str], at: str
) -> tuple[float, float] | None:
    """The shares of a deck's nonland cards, in the sets that play ``at``, that are
    creature cards and that are other nonland permanent cards, of those a look may take:
    "permanent cards", "noncreature, nonland permanent cards", "creature cards that
    aren't Humans", each under the mana value it names; ``None`` for any other term."""
    bounds = [t for t in asked if t.startswith(f"{_MV}:{_AT_MOST}:")]
    others = {t for t in asked if t not in bounds}
    numbers = [t.rpartition(":")[-1] for t in bounds]
    if len(bounds) > 1 or not all(n.isdigit() or n == _X for n in numbers):
        return None
    most = None
    for number in numbers:
        most = X_COST_VALUE if number == _X else int(number)

    def under(where: Callable[[frozenset[str]], bool]) -> float:
        return ck.played(
            lambda has, mv: where(has) and (most is None or mv <= most), at
        )

    creatures = under(lambda has: _CREATURE in has)
    rest = under(lambda has: has <= _EVERY_PERMANENT and _CREATURE not in has)
    if link.types == (PERMANENT,) and not others - _NO_NARROWING:
        return creatures, rest
    if not link.types and others | {"Non:Land"} == _NOT_A_CREATURE:
        return 0.0, rest
    barred = {t.removeprefix(f"{_NON}:") for t in others if t.startswith(f"{_NON}:")}
    named = barred - {*_EVERY_PERMANENT, _LAND}
    if link.types == (_CREATURE,) and named and len(barred) == len(others) and not most:
        kept = creatures - ck.of_spells("kinds:" + "|".join(sorted(named)), at)
        return max(0.0, kept), 0.0
    return None


def _creatures_under(link: EnterLink, asked: list[str], at: str) -> float | None:
    """The share of a deck's nonland cards, in the sets that play ``at``, that are
    creature cards under the mana value bound a put names, of each other card type it
    asks beside ("an artifact creature card with mana value X or less"); ``None`` where
    it asks no bound or another."""
    bounds = [t for t in asked if t.startswith(f"{_MV}:{_AT_MOST}:")]
    also = {t.removeprefix("Type:") for t in asked if t.startswith("Type:")}
    rest = [
        t for t in asked if t not in bounds and not t.startswith(("Type:", f"{_NON}:"))
    ]
    if _CREATURE not in link.types or len(bounds) != 1 or rest:
        return None
    *_, number = bounds[0].split(":")
    if number != _X and not number.isdigit():
        return None
    most = X_COST_VALUE if number == _X else int(number)
    return ck.played(lambda has, mv: {_CREATURE, *also} <= has and mv <= most, at)


def _kind_there(link: EnterLink, cell: Mapping[str, Any]) -> float:
    """The cards of the kind a graveyard holds in one ``cell`` of the supply: its
    creature cards and its other nonland permanent cards, each by :func:`_kind_share`;
    0 for a kind neither file holds."""
    shares = _kind_share(link)
    if shares is None:
        return 0.0
    creatures = float(cell[_MEAN])
    others = max(0.0, float(cell[_NONLAND_PERMANENT][_MEAN]) - creatures)
    return creatures * shares[0] + others * shares[1]


#: Your hand and your graveyard, whichever the text names first.
_HAND_OR_GRAVEYARD = ("hand+graveyard", "graveyard+hand")


def _in_two_zones(asks: EnterLink, turn: int, moment: str) -> tuple[float, float]:
    """The cards of the kind your graveyard and your hand hold on own turn ``turn``."""
    from mtg_utils._analysis.links import draw_impact as di

    *_of_each, in_deck = _kind_share(asks) or (0.0,)
    a_card = (1 - ck.off_the_top((ck.LAND,))) * in_deck
    buried = _kind_there(asks, supply_cell(_YOURS, turn, moment))
    return buried, di._hand_at(turn) * a_card  # noqa: SLF001


def put_from_elsewhere(unit: str, card: dict, board: Board) -> float:
    """The cards of yours the ability ``unit`` of ``card`` puts onto the battlefield for
    the turn and returns to your hand, that were not in that hand before: those of its
    puts (:func:`link_arrivals`), and of a put "from your hand or graveyard" the part
    the graveyard holds of the two, turn by turn. HIGH by the creature that dies first:
    it stays where it went (CR 603.7c)."""
    return sum(
        link_arrivals(link, card, board).events.yours * _not_in_hand(link, card, board)
        for link in links_on(card, board)
        if link.unit == unit and link.lasts == "Bounce"
    )


def _not_in_hand(link: EnterLink, card: dict, board: Board) -> float:
    """The share of ``link``'s puts whose card was in another zone than your hand."""
    if link.from_zone not in _HAND_OR_GRAVEYARD:
        return float(link.from_zone != "hand")
    asks = replace(_as_looked(link), card=ck.asker(link.card, board))
    plan = use_plan(link, card, board)
    every = buried = 0.0
    for turn, count in plan.profile:
        there, held = _in_two_zones(asks, turn, plan.moment)
        puts = count * (1 - math.exp(-there - held))
        every += puts
        buried += puts * there / ((there + held) or 1)
    return buried / (every or 1)


def _of_a_kind(link: EnterLink, card: dict, board: Board) -> LinkArrived | None:
    """A put of a card of a kind: its uses by the shared machinery, each finding one as
    often as the zone holds it, from your graveyard never more over the game than it
    comes to hold; from your library the chance the cards left, or those it looks at,
    hold one (a counted search that was paid for found its card:
    ``own_counts.search_found``); from your hand the cards in it. The mana an X asks is
    the kind's mean mana value. Events only; ``None`` for another player's zone and a
    kind nobody counts."""
    asks = replace(_as_looked(link), card=ck.asker(link.card, board))
    uncounted = len(asks.narrowed) < len(link.narrowed)
    shares = _kind_share(asks)
    if (
        shares is None
        or (link.zone_whose != _YOURS and link.from_zone != "library")
        or (link.unpriced and link.repeatable)
        or link.named_by in _WATCHED_BY
        # the battlefield arm of a return to hand (BATTLEFIELD_ARM: Doctor Jane Foster)
        or (link.from_zone == "hand" and link.named_by == _FOUND and link.conditional)
        or (link.verb == "Dig" and not _looks(link))  # nobody fixes its depth
    ):
        return None
    from mtg_utils._analysis.links import draw_impact as di

    if link.x:
        value = round(ck.mean_value(lambda has, _mv: "Enchantment" in has))
        link = replace(link, mana_in=link.mana_in - link.x + value, x=0)
    plan = use_plan(link, card, board)
    *_of_each, in_deck = shares
    a_card = (1 - ck.off_the_top((ck.LAND,))) * in_deck
    cards = 0.0
    for turn, count in plan.profile:
        if link.from_zone == "graveyard":
            there = _kind_there(asks, supply_cell(_YOURS, turn, plan.moment))
            if _was_there(plan.read, card):
                cards += count
                continue
            each = 1 - math.exp(-there)  # at least one, of a mean of so few
            if link.count in _EVERY and not any(_X in t for t in link.narrowed):
                each = there
            elif _per_use(link) > 1:
                each = min(_per_use(link), there)
            cards += min(count * each, max(0.0, there - cards))
        elif looks := _looks(link):
            # "a card from among them" is one, however many of the look fit
            held = (having.tail(looks, a_card, n + 1) for n in range(link.keeps))
            cards += count * (sum(held) if link.keeps else looks * a_card)
        elif link.from_zone in _HAND_OR_GRAVEYARD:
            there = sum(_in_two_zones(asks, turn, plan.moment))
            cards += count * (1 - math.exp(-there))
        elif link.from_zone == "library":
            if own_counts.search_found(plan.read):
                cards += count
                continue
            n = di._library(board, turn)  # noqa: SLF001
            left = having.tail(n, a_card, int(cards) + 1)
            cards += count * left
        elif link.from_zone == "hand":
            held = di._hand_at(turn)  # noqa: SLF001
            cards += count * min(1.0, held * a_card)
        else:
            return None
    used: list[str] = []
    cards *= chance(_as_life(plan.read), note=used.append) * qp.factor(qp.row(KIND_ROW))
    if uncounted:
        cards *= board.conditional
    if _ENERGY in link.unpriced and any(_X in term for term in link.narrowed):
        cards *= board.conditional  # a mana value its few energy counters hold to
    marks = (EVENTS_ONLY, *((ONCE,) if plan.once else ()))
    return LinkArrived(
        _put(link, cards), "", "", marks, _chance_inputs(link, board, used)
    )


# ── a card ─────────────────────────────────────────────────────────────────────


def _as_it_sneaks_in(link: EnterLink, card: dict) -> EnterLink:
    """``link``, and where it is a put on the card's own combat damage to a player that
    asks that the card came in attacking THIS turn ("If her sneak cost was paid this
    turn"), one used once, as the card arrives: it took the place of an unblocked
    attacker (CR 702.190b, 508.4d) and hits that turn, and no later hit has paid."""
    at = gates.unit_of(card, link) if link.combat else None
    if at is None or not wait_skipped_by(at[0], at[0].units[at[1]]):
        return link
    asked, _whole = gates.unit_gates(card, *at, link)
    if not any(gate.kind.startswith(PAID_COST) for gate in asked):
        return link
    return replace(link, repeatable=False, own_moment=True)


def counted_links(card: dict) -> list[EnterLink]:
    return [_as_it_sneaks_in(link, card) for link in card_enter_links(card)]


def links_on(card: dict, board: Board) -> list[EnterLink]:
    """``card``'s links, each with its line's own count on it (``own_counts.on``)."""
    return [own_counts.on(card, link, board) for link in counted_links(card)]


def _by_unit(
    scored: list[tuple[Events, EnterLink]], card: dict, board: Board
) -> list[tuple[Events, EnterLink]]:
    """Links of one ability unit added (separate instructions), the best of its
    modes by :attr:`Events.worth` (the graveyard number's rule)."""
    units: dict[str, dict[int | None, list[tuple[Events, EnterLink]]]] = {}
    for got, link in scored:
        units.setdefault(link.unit or link.ability, {}).setdefault(
            link.mode, []
        ).append((got, link))
    return taken_together.of_each_unit(
        [
            (_total(got for got, _link in pairs), pairs[0][1])
            for modes in units.values()
            for pairs in modes.values()
        ],
        card,
        board,
        worth=_worth,
        plus=Events.__add__,
        times=Events.times,
    )


def _total(values: Iterable[Events]) -> Events:
    out = Events()
    for value in values:
        out += value
    return out


def _worth(events: Events) -> float:
    return events.worth


def _merged(inputs: Iterable[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    """Each input once, at the worst status any link read it at."""
    out: dict[str, str] = {}
    for name, status in inputs:
        out[name] = _worst((out.get(name, ""), status))
    return tuple(out.items())


def input_line(inputs: tuple[tuple[str, str], ...]) -> str:
    """A part's inputs in words, its worst status first: "stated: the delivered
    share (0.95, the owner's G6); the supply measured on limited, carried
    elsewhere" (the review's wording). The supply's and the kind mix's statuses
    are the file's boards (``meta.boards``); the delivered share's value is
    ``general_inputs.json``'s."""
    if not inputs:
        return ""
    worst = _worst(status for _name, status in inputs)
    boards = graveyard_supply_input()["meta"]["boards"]
    measured = " and ".join(b for b, st in boards.items() if st == MEASURED)
    words = {
        SUPPLY: f"{SUPPLY} measured on {measured}, carried elsewhere",
        DELIVERED: f"{DELIVERED} ({inputs_value('delivered_share')}, the owner's G6)",
        MIX: f"{MIX} measured on {measured}, stated, read low, elsewhere",
    }
    named = [name for name, status in inputs if status == worst]
    named += [name for name, status in inputs if status != worst]
    return f"{worst}: " + "; ".join(
        words.get(name, f"{name} {status}")
        for name in named
        for status in [dict(inputs)[name]]
    )


def _worst(statuses: Iterable[str]) -> str:
    return max(statuses, key=_ORDER.index, default="")


def arrivals(
    card: dict,
    board: Board,
    *,
    timed: bool = TIMED,
    read: Callable[..., LinkArrived] | None = None,
) -> Arrived:
    """The cards ``card`` is expected to put onto the battlefield without
    casting them, over a game on ``board``, per seen copy (:class:`Arrived`):
    each sized link's arrivals (:func:`link_arrivals`), added within its
    ability unit (the best of its modes), then over the card's abilities by
    the shared summing rule (``impact.best_by_ability``: separate abilities
    added, the best within one, the best face). ``timed``: Q4's reading
    (:data:`TIMED`); ``False`` the supply at the cast turn alone. ``read``: a link's
    reading in place of :func:`link_arrivals` (``arriving_bodies.link_arrived``,
    which gives a quick put's events their body)."""
    links = links_on(card, board)
    scored: list[tuple[Events, EnterLink]] = []
    left: list[tuple[str, str]] = []
    by_part: dict[str, list[str]] = {name: [] for name in Events._fields}
    inputs_of: dict[str, list[tuple[str, str]]] = {name: [] for name in Events._fields}
    marks_of: dict[str, list[str]] = {name: [] for name in Events._fields}
    # the sized repeating links read together: one cap a graveyard (B2.9)
    repeating = [link for link in links if link.repeatable and not link_word(link)]
    repeats = dict(
        zip(map(id, repeating), _repeating(repeating, card, board), strict=True)
    )
    for link in links:
        word = link_word(link)
        quick = quick_reading(link, card, board) if word else None
        if word and quick is None:
            left.append((left_word(link), link.unit or link.ability))
            continue
        got = (read or link_arrivals)(
            link, card, board, timed=timed, repeat=repeats.get(id(link))
        )
        scored.append((got.events, link))
        for name, value in zip(Events._fields, got.events, strict=True):
            if not value:
                continue
            if name == "presence":
                by_part[name].append(got.presence_status)
                inputs_of[name].extend(got.presence_inputs)
            else:
                by_part[name].append(got.status)
                inputs_of[name].extend(got.inputs)
            marks_of[name].extend(got.marks)
    total = best_by_ability(
        _by_unit(scored, card, board),
        board.event_rate,
        zero=Events(),
        plus=Events.__add__,
        total=_total,
        times=Events.times,
        worth=_worth,
        floor=False,
    )
    parts = [
        Part(
            value=value,
            status=_worst(by_part[name]) if value else "",
            why=tuple(dict.fromkeys(marks_of[name])) if value else (),
            inputs=_merged(inputs_of[name]) if value else (),
        )
        for name, value in zip(Events._fields, total, strict=True)
    ]
    return Arrived(
        *parts,
        left=tuple(left),
        reading="timed" if timed else "untimed",
        supply_status=board_status(board) if scored else "",
        mix_status=mix_status(board) if scored else "",
    )


__all__ = [
    "EVENTS_BESIDE_PRESENCE",
    "TIMED",
    "WORDS",
    "Arrived",
    "Events",
    "LinkArrived",
    "Part",
    "arrival_rows",
    "arrivals",
    "average_worth",
    "board_status",
    "left_word",
    "link_arrivals",
    "link_word",
    "stock",
    "supply_cell",
]
