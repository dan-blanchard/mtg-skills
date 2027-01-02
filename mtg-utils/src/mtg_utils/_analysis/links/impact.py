"""The impact number: how many events a card is expected to cause over a game.

A link says what a card's text can make happen. This turns a link's facts into
a count: how many times it goes off in a game (:func:`uses`), times how many
permanents one use takes (:func:`per_use`). No card is named and no order is
stated; a board wipe outranks a single kill, and a repeatable kill outranks a
one-shot, because the arithmetic says so (Dan's decision, 2026-11-28: "it's
all about number of things dying due to the same card").

The inputs are a :class:`Board`: what a game looks like, each number measured
once and said where, or marked as stated. The number is for comparing cards
that could fill one slot; every card is assumed drawn and cast when it can be.

The conservative rule (Dan's decision, 2026-11-29): "an ability counts every
turn only where every cost and limit of it is read (mana, tap, a sacrifice or
counters it can count); anything else counts once." It is a whitelist: a link
counts every turn only where every test of ``deaths``' whitelist passes (its
cost leaves, its delivery and trigger, the card itself, its amount, its
reading, no condition: ``DeathLink.unpriced`` names each test that failed) and
the number has a reading for every token of its narrowing
(:meth:`Board.reads`). Anything else counts once, in the share of games that
reach its turn. A guard against counting what the number cannot price, not a
measurement.
"""

from __future__ import annotations

import functools
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, fields, replace
from functools import partial
from typing import TYPE_CHECKING, Any, ClassVar, Literal, NamedTuple, Protocol

from mtg_utils._analysis.card_reads import KEPT_MOST, PART, kept_on, whole
from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import (
    aimed,
    at_once,
    energy,
    fed,
    five_colours,
    gates,
    how_often,
    land_uses,
    nth_event,
    rare_conditions,
    spreads,
    taken_together,
)
from mtg_utils._analysis.links import picks as pk
from mtg_utils._analysis.links.bodies import (
    BodyLink,
    body_arms_read,
    card_body_links,
)
from mtg_utils._analysis.links.deaths import (
    ALL_BUT_ITS_HOST,
    ARMS_READ_KINDS,
    BAR_NEXT_TURN,
    BAR_SOURCE,
    CHAPTERS,
    DAMAGE_ROUTES,
    EXERTED,
    HOLDER_MAY_PAY,
    PARTNER,
    ROUTES,
    CounterPlacement,
    DeathLink,
    already_left,
    asks_a_token,
    card_counter_placements,
    card_leave_links,
    card_meets_narrowing,
    counts_nothing_known,
    instructions,
    its_holders_choice,
    kept_by_you,
    leave_arms_read,
    lowers_itself_by_choice,
    names_its_own_tokens,
    sacrificer_unread,
    waits_on_an_unpaid_cost,
)
from mtg_utils._analysis.links.having import GAINED
from mtg_utils._analysis.links.outcomes import (
    CONDITIONED,
    LINE,
    Branch,
    GroupKey,
    arm_chance,
    arm_value,
    combine,
)
from mtg_utils._analysis.links.outcomes import add as _add
from mtg_utils._analysis.links.supplies import Refill, Uses
from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost
from mtg_utils._card_ir.crosswalk.reads import (
    DISTINCT_FROM_PREDICATE,
    SAME_NAME_PREDICATE,
    ends_on_another_decline,
    filter_can_name_creature,
    filter_controller,
    fixed_count,
    iter_static_defs,
    list_field,
    memo_on,
    static_affected,
    tag_of,
)
from mtg_utils._card_ir.paid_costs import MODES, picks_of, split_id
from mtg_utils._card_ir.trees import derived_memo, trees_for

if TYPE_CHECKING:  # pragma: no cover
    from mtg_utils._analysis.links.choices import Option
    from mtg_utils._analysis.links.deaths import Share
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._analysis.links.mana import ManaLink
    from mtg_utils._analysis.links.own_counts import Own
    from mtg_utils._analysis.links.token_bodies import TokenBodyLink

#: Whose permanent an event is about, as a wait asks: an opponent's, yours,
#: or any player's (a trigger on any creature dying: one link is counted
#: once, whichever side its creature is on).
Side = str  # "theirs" | "yours" | "any"


#: The spare-land share by own turn, measured on limited (``Board.spare_land``;
#: index 0 is no turn), from ``land_stay.py``, the one source of all three
#: spare-land curves.
_SPARE_LAND: tuple[float, ...] = (
    *(1.0, 0.999, 0.901, 0.712, 0.508, 0.345, 0.234, 0.171, 0.145, 0.139, 0.143),
    *(0.152, 0.162, 0.173, 0.181, 0.188, 0.197, 0.199, 0.205, 0.207, 0.208),
)

#: The second and third spare land by own turn (``Board.spare_land_two`` /
#: ``spare_land_three``; index 0 is no turn).
_SPARE_LAND_TWO: tuple[float, ...] = (
    *(0.0, 0.807, 0.521, 0.319, 0.186, 0.109, 0.067, 0.045, 0.035, 0.032, 0.032),
    *(0.034, 0.037, 0.04, 0.043, 0.047, 0.05, 0.051, 0.056, 0.058, 0.063),
)
_SPARE_LAND_THREE: tuple[float, ...] = (
    *(0.0, 0.289, 0.144, 0.076, 0.04, 0.023, 0.014, 0.01, 0.008, 0.007, 0.007),
    *(0.007, 0.008, 0.008, 0.008, 0.009, 0.01, 0.01, 0.011, 0.012, 0.011),
)

#: The share of your own turn N on which you play a land (``Board.land_drop``;
#: index 0 is no turn), measured on limited from ``~/mtg/tuner-work/
#: cause-graph/impact/land_drop.py``, output ``land-drop.txt``.
_LAND_DROP: tuple[float, ...] = (
    *(0.0, 1.0, 1.0, 0.958, 0.869, 0.756, 0.637, 0.538, 0.474, 0.435, 0.413),
    *(0.398, 0.389, 0.382, 0.375, 0.369, 0.366, 0.359, 0.356, 0.354, 0.346),
)

#: Limited's activation rates by mana asked (``Board.activations``; index 0
#: no mana), and limited's rate over every cost, weighted by copy-turns
#: (0.138), which Brawl's and Commander's are scaled by
#: (:func:`_scaled_activations`).
_ACTIVATIONS: tuple[float, ...] = (0.0, 0.193, 0.134, 0.162, 0.139, 0.088)
_ACTIVATIONS_MEAN = 0.138


#: Limited's own creatures dying and leaving by any route, per round, by own
#: turn (``Board.your_deaths`` / ``your_leaves``; index 0 and 1: no round
#: measured, nothing yet to lose), from ``e25-04-own-creatures-leaving.txt``
#: (dying: the combat and noncombat columns added; leaving: the lists).
_YOUR_DEATHS: tuple[float, ...] = (
    *(0.0, 0.0, 0.022, 0.124, 0.217, 0.316, 0.398, 0.452),
    *(0.482, 0.49, 0.492, 0.491, 0.489, 0.488, 0.48),
)
_YOUR_LEAVES: tuple[float, ...] = (
    *(0.0, 0.0, 0.012, 0.126, 0.248, 0.385, 0.506, 0.585),
    *(0.632, 0.654, 0.664, 0.667, 0.67, 0.669, 0.661),
)


#: Limited's supplies by own turn (``Board.graveyard_per_turn``,
#: ``spare_cards``, ``your_lands``, ``your_life``; index 0 no turn).
_GRAVEYARD: tuple[float, ...] = (
    *(0.0, 0.01, 0.11, 0.33, 0.54, 0.75, 0.89, 0.98),
    *(1.02, 1.03, 1.02, 1.0, 0.99, 0.97, 0.95),
)
_SPARE_CARDS: tuple[float, ...] = (
    *(0.0, 0.0, 0.016, 0.092, 0.253, 0.477, 0.356, 0.319),
    *(0.335, 0.377, 0.431, 0.488, 0.548, 0.604, 0.657),
)
_YOUR_LANDS: tuple[float, ...] = (
    *(0.0, 1.0, 2.0, 2.98, 3.88, 4.66, 5.33, 5.9),
    *(6.41, 6.87, 7.3, 7.7, 8.08, 8.45, 8.82),
)
_YOUR_LIFE: tuple[float, ...] = (
    *(20.0, 20.08, 20.02, 19.62, 18.7, 17.42, 16.06, 14.82),
    *(13.77, 12.92, 12.27, 11.8, 11.48, 11.27, 11.15),
)


#: Measured (E28 v5.1: ``~/mtg/tuner-work/cause-graph/impact/e28_use_grid.py``,
#: ``e28-use-grid.json`` / ``.txt``, over the twenty-six sets' tidy tables,
#: strict games; Dan's rulings of 2026-11-30): the share of opportunity turns
#: on which a repeatable activated ability with a mana cost is used at least
#: once, by its mana cost (rows 1, 2, 3, 4 or more) and the mana left after
#: paying it (columns 0 to 5 or more). Every kind of effect pooled (ruling 3).
_USE_GRID: tuple[tuple[float, ...], ...] = (
    (0.0818, 0.1144, 0.2614, 0.2894, 0.3245, 0.3584),
    (0.1859, 0.145, 0.1781, 0.2176, 0.2686, 0.3178),
    (0.0939, 0.0874, 0.1409, 0.2163, 0.2776, 0.3412),
    (0.0722, 0.0987, 0.1569, 0.2165, 0.2756, 0.3193),
)
#: The same, for an ability with no mana cost (E28 v5.1, section B): a {T}
#: ability of a creature, of a creature with defender, of a noncreature, and
#: one with another cost (life, a sacrifice, a discard).
_USE_FREE: tuple[tuple[str, float], ...] = (
    ("tap_creature", 0.4076),
    ("tap_defender", 0.8517),
    ("tap_noncreature", 0.5735),
    ("other_cost", 0.2957),
)
#: The mean uses on a turn with a use (E28 v5.1, section C), by mana cost
#: (``"1"`` to ``"4+"``) and by kind of cost-free ability.
_USES_WHEN_USED: tuple[tuple[str, float], ...] = (
    ("1", 1.12),
    ("2", 1.111),
    ("3", 1.108),
    ("4+", 1.039),
    ("tap_creature", 1.109),
    ("tap_defender", 1.324),
    ("tap_noncreature", 1.005),
    ("other_cost", 1.155),
)


def _scaled_activations(rate: float) -> tuple[float, ...]:
    """Limited's shape by cost scaled to a format's measured activations per
    permanent per round (stated: the engine's dumps carry no ability cost)."""
    return tuple(round(v * rate / _ACTIVATIONS_MEAN, 3) for v in _ACTIVATIONS)


#: Measured (``~/mtg/tuner-work/cause-graph/impact/cast_board.py``, its output in
#: ``cast-board.txt``; 17Lands replays of twenty-six sets read through the tidy
#: tables, the thirteen odd ones in release order measured, the even thirteen
#: held out; provisional until the tables' verification passes): the mean
#: opposing creature count a sweep's cast found over the mean an untimed cast
#: meets at the same turn numbers (42 sweeps, 114,181 casts; held out 1.261).
TIMED_SWEEP = 1.233

#: Measured (same): how many of your turns after the first it could be cast a
#: sweep is cast on (held out 2.87): its cast turn (rule C, Dan's decision of
#: 2026-11-30), limited's, carried to Brawl and Commander unscaled (stated
#: there).
TIMED_SWEEP_DELAY = 2.79

#: Measured (``sweep_turn_check.py``, ``sweep-turn-check.txt``): the mean own
#: turn a sweep was cast on, the thirteen measured sets (held out 7.54): the cast
#: turn of a sweep whose cost the number cannot read (``cast_turn``; stated on
#: Brawl and Commander).
MEAN_SWEEP_TURN = 6.93

#: Measured (``modal_sweeps.py``, ``modal-sweeps.txt``): of a modal spell with
#: a sweep mode, the share of casts that took the sweep mode, cast-weighted
#: over the eighteen such cards with 500+ casts in the twenty-six sets (Dan's
#: decision of 2026-11-30).
MODAL_SWEEP_SHARE = 0.747

#: Measured (E31: ``e31_kill_level.py``, ``e31-kill-level.json`` / ``.txt``,
#: the card lists ``e31-card-lists.txt``; re-derived independently,
#: ``review-e31/rederive_e31.py``): the opposing creatures a clean
#: single-target kill spell removes per cast (destroy or exile target
#: creature: no condition, narrowing, mode or return; 35 card-sets, 32 cards,
#: 20 of the twenty-six 17Lands sets) cast on its player's own turn with no
#: attack, 302,655 casts (bootstrap over the card-sets 0.908 to 0.922; every
#: cast pooled 0.937, biased up about 0.02 by attack turns, as the draw-spell
#: placebo shows). What a timed single-target kill takes a cast where a
#: creature it can take is there (Dan's ruling of 2026-12-01; one figure, not
#: split by instant or sorcery). Carried to every other timed single-target
#: removal (Dan's ruling A of 2026-12-01: the card's own enters trigger, whose
#: one clean card, Fear of Abduction, read 0.947 of it; an ability counted
#: once, a planeswalker's minus among them; an Aura on its host; a Saga
#: chapter; a granted one-shot; a delayed, face-up or cast trigger) and to
#: Brawl and Commander.
KILL_LEVEL = 0.915

#: Measured (E31, the same): a fight spell's and a bite spell's removals per
#: cast over :data:`KILL_LEVEL` at the class's own timing mix, 0.960 on 13
#: fight spells and 190,948 casts, 0.956 on 23 bite spells and 665,198 casts
#: (a card bootstrap of fight minus bite: -0.025 to +0.045). One share for
#: both, of the level (Dan's ruling of 2026-12-01), in place of 0.867 for a
#: fight and 1.0 for a bite.
SPELL_FIGHT_SHARE = 0.96

#: Measured (``per_game_casts.py``, ``per-game-casts.txt``): a fight's removals
#: per game in which it could be cast over a plain kill's (0.652 / 0.751 on 22
#: and 150 cards; Dan's decision of 2026-11-30). Since 2026-12-01 read only by
#: a fight no spell delivers (the card's own enters trigger, an ability counted
#: once), carried: E31's enters-fight class (5 cards, 54,507 casts, 0.813 of
#: the level) failed its held-out test, so it keeps this reading (Dan's
#: ruling of 2026-12-01). A bite no spell delivers reads as a plain kill
#: (``TIMED_BITE`` 1.0), as before.
TIMED_FIGHT_SHARE = 0.867
TIMED_BITE = 1.0
TIMED_FIGHT = TIMED_FIGHT_SHARE

#: Measured (``narrow_kinds.py``, ``narrow-kinds.txt`` / ``narrow-kinds.json``,
#: over ``per-game-casts.json``: pure single-mode single-faced cards on the
#: twenty-six sets, the tidy tables ``strict_only``): a narrowed timed kill of
#: each kind (``narrowing_kind``) per game in which it could be cast, over a
#: plain kill's (Dan's ruling of 2026-11-30, "Measured by kind"). A figure
#: above 1 is read as 1: a narrowing cannot make a kill better than a plain
#: one (the lane's own reading; Cmc:LE measured 1.082, Cmc:EQ 1.124). Flyer
#: only is thinly measured (Plummet's kind: 2 cards, 1,649 casts).
TIMED_NAMED: tuple[tuple[str, float], ...] = (
    ("Cmc:LE", 1.0),
    ("Power:LE", 1.0),
    ("Tapped", 0.937),
    ("NonToken", 0.966),
    ("Cmc:GE", 0.998),
    ("AnyOf", 0.903),
    ("Non:Outlaw", 0.956),
    ("Power:EQ", 0.978),
    ("Power:GE", 0.857),
    ("TotalPowerToughness:LE:5", 1.0),
    ("Toughness:GE", 0.84),
    ("ColorCount:EQ:1", 1.0),
    ("Cmc:EQ", 1.0),
    ("Historic", 0.754),
    ("WasDealtDamageThisTurn", 0.678),
    ("Non:Zombie", 0.908),
    ("NotColor", 1.0),
)

#: The bound each size kind of :data:`TIMED_NAMED` was measured on (the four cards of
#: ``Power:GE`` and the one of ``Toughness:GE`` in ``narrow-kinds.txt``): another bound
#: of the kind reads its own share (:meth:`Board._at_its_bound`).
TIMED_NAMED_ON: dict[str, str] = {
    "Power:GE": "Power:GE:4",
    "Toughness:GE": "Toughness:GE:4",
}

#: Confounded, recorded and not read (Dan's ruling of 2026-11-30 on M7): the
#: flyer-only kind's 0.334 rests on two cards that both have a use from the
#: hand that is not a cast (Fowl Strike's reinforce, Thornado's cycling), so
#: their cast share undercounts; the kind takes the curve.
TIMED_NAMED_CONFOUNDED: tuple[tuple[str, float], ...] = (("WithKeyword:Flying", 0.334),)


def _load_presence() -> tuple[tuple[str, float], ...]:
    """The measured presence table (``data/narrowing_presence.json``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/narrowing_presence.json")
    try:
        table = json.loads(path.read_text(encoding="utf-8"))["presence"]
    except (OSError, KeyError, ValueError):
        return ()
    return tuple(sorted((str(k), float(v)) for k, v in table.items()))


_PRESENCE: tuple[tuple[str, float], ...] = _load_presence()


@functools.cache
def inputs() -> Mapping[str, Any]:
    """The general inputs (``data/general_inputs.json``'s entries, written by
    ``~/mtg/tuner-work/cause-graph/impact/general_inputs.py``), each with its
    ``value``, ``per``, ``population``, ``source``, ``status`` and per-board
    flags: the card-draw number's inputs and the one condition value every
    number reads."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/general_inputs.json")
    return json.loads(path.read_text(encoding="utf-8"))["entries"]


def _figure(*path: str) -> Any:  # noqa: ANN401 — a JSON leaf: a number, a table
    """One figure of :func:`inputs` by its keys."""
    node: Any = inputs()
    for key in path:
        node = node[key]
    return node


_CONDITION: float = float(_figure("condition", "value"))


@functools.cache
def power_kept_input() -> Mapping[str, Any]:
    """The measured loss to a sweep that spares "total power N or less"
    (``data/power_bound_keep.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/power-bound-keep/power_bound_inputs.py``
    from ``baseline.json``: the owner's decision of 2026-12-15, "what real
    players lost, less a matched baseline"): by side, the creatures one player
    lost to a real cast of Destined Confrontation beyond the mean of matched
    quiet turns, by how many creatures that player had; its ``bound``, its
    ``population`` and a ``boards`` flag (measured on limited, carried to
    Brawl and Commander)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/power_bound_keep.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def body_presence_input() -> Mapping[str, Any]:
    """The creature-body inputs (``data/body_presence.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/body-slice-2/body_inputs.py`` from
    the three body measurements' own output files, each named with its sha256
    in ``meta.sources``): by side and kind of body, the rate of one more
    creature at the end of each own turn 1..12 (model L's kind rate "with none
    of the keywords", route B, in points of win chance, each cell with its
    label and status), the stay ``s(u | t)``, the rent ``rho`` solved from
    them (design-body-slices.md section 1), the keyword rates and rents and
    the blocked shares (held for later slices), the bands' edges and the
    boards' flags (measured on limited, carried to Brawl and Commander). Its
    blocks ``curve`` and ``step`` (``impact/mend-body-sizes-2``) hold the same
    worth point by point of size: ``body_presence.rent_of`` and ``stock_of`` are
    the one reader of the first."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/body_presence.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def evasion_input() -> Mapping[str, Any]:
    """The evasion and slow-untap inputs (``data/evasion.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/evasion/evasion_inputs.py``, its
    sources named with their sha256): the premium's ``gamma`` by band of own
    turn, each kind of evasion's ``x``, and the share of a plain body a
    creature that doesn't untap still is (``untaps_at_a_price``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/evasion.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def returns_input() -> Mapping[str, Any]:
    """How often a creature comes back (``data/returns.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/arriving-bodies/make_returns.py`` from
    resolved-ability counts, no result read): by the kind of return, the share of the
    model's chances taken and the own turns the returns come late (``wait``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/returns.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def vehicle_crew_input() -> Mapping[str, Any]:
    """How often a Vehicle with a line it may use only as a creature IS crewed
    (``data/vehicle_crew.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/mend-missing-numbers-1/crew_write.py`` from
    counts, no result read): the share of its own turns after the one it arrived."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/vehicle_crew.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def exile_until_input() -> Mapping[str, Any]:
    """How long an exile "until this leaves the battlefield" lasts
    (``data/exile_until.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/exile-until/write_inputs.py`` from counts, no
    result read): by the kind of the permanent that exiled it (:func:`_exiler`), of the
    exiled creatures whose game still runs, the share still away each round after."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/exile_until.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def bounce_away_input() -> Mapping[str, Any]:
    """How long a creature its owner may cast again stays away
    (``data/bounce_away.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/bounce-away/write_inputs.py`` and
    ``impact/tuck-away/write_inputs.py`` from counts, no result read): ``away`` by where
    it went (``hand``; ``recast``, exiled with leave to cast it; a place in its owner's
    library, ``DeathLink.place``, alone or by the speed of the spell) and by the turn it
    left (bands ending at ``last_turn_of_band``), of the creatures whose game still
    runs, the share not back each round after. ``draw_it_costs``: how often its owner
    draws such a card again, by the same bands (:func:`drawn_again`)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/bounce_away.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def graveyard_supply_input() -> Mapping[str, Any]:
    """The measured graveyard supply (``data/graveyard_supply.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/graveyard-supply/arrivals_inputs.py``
    from the graveyard-supply run's own files, each named with its sha256 in
    ``meta.sources``): by side (``yours`` / ``theirs``), moment (``start`` /
    ``end`` of the user's own turn) and own turn 1..20, the share of states
    whose graveyard holds at least one creature card (``share``; at a mana value
    bound, ``share_le``), the count's distribution and mean, the AVERAGE
    creature card's kind mix (``avg``: what the arrivals number reads; the
    best card's is ``best_INFO``, never read), the refill a round and the
    nonland-permanent supply. "NEITHER A FLOOR NOR A CEILING"; measured on
    limited, carried to Brawl and Commander (the card's kind there STATED, read
    low): ``meta.boards`` and ``meta.statuses``."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/graveyard_supply.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def mana_use_input() -> Mapping[str, Any]:
    """The use share of extra mana (``data/mana_use_share.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/mana-use-share/mana_inputs.py`` from
    the use-share run's own output files, each named with its sha256 in
    ``meta.sources``): by own turn 1..20 and extra mana k (``1``, ``2``,
    ``3+``), the share of turns on which the j-th extra mana beyond the land
    drops was spent (``share[t][k]``: ``share_0``, ``shares`` j = 1..k, the
    cell's turns and status), measured on limited and carried to Brawl and
    Commander; the run's INFO beside, not read; slice M2's block
    (``tokens_and_rituals``: a ritual's measured share pooled over adjacent turns to
    2,000 turns, and the rules a mana token is read by, written by
    ``impact/mana-with-a-use-m2/mana_m2_inputs.py``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/mana_use_share.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def land_lead_input() -> Mapping[str, Any]:
    """The land lead (``data/land_lead.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/extra-land-plays/plan2/land_lead_inputs.py``
    from the land-lead run's own ``land_lead.json`` (run 3, FDN and MKM), each source
    named with its sha256 in ``meta.sources``; ADR-0070's amendment "extra land plays:
    the land lead"): ``once["1"]`` an extra land play or a land put from the hand
    made once (``lead[h][t][u]``: the lead's mana that had a use on own turn u per
    MADE play on own turn t with h lands in hand before the drop, MIRROR;
    ``per_cast[t]``: the made plays per cast and their h mix, on one card's casts);
    ``static[k][a][d][u]``: a static source of k extra plays a turn, the lead's mana
    that had a use on u with the source out on own turns a..d (MIRROR, the take share
    inside, weighted by the hand at arrival). All of it STATED but the offer turn's
    own cells; CARRIED to Brawl and Commander; ``meta.range`` the stated lower end."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/land_lead.json")
    return json.loads(path.read_text(encoding="utf-8"))


@functools.cache
def loyalty_uses_input() -> Mapping[str, Any]:
    """How often a walker's ultimate is used once its plus abilities could have
    paid for it (``data/loyalty_uses.json``, written by
    ``~/mtg/tuner-work/cause-graph/impact/walkers/loyalty_inputs.py`` from its count,
    each source named with its sha256 in ``meta.sources``): ``ultimate.share`` of the
    copies still out that turn which had used no other minus. Counted on limited,
    carried to Brawl and Commander."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/loyalty_uses.json")
    return json.loads(path.read_text(encoding="utf-8"))


def ultimate_share() -> float:
    """The counted share of the walkers still out that use the ultimate their plus
    abilities could have paid for (:func:`loyalty_uses_input`)."""
    return float(loyalty_uses_input()["ultimate"]["share"])


@functools.cache
def counter_input() -> Mapping[str, Any]:
    """The counterspell number's inputs (``data/counterspell_inputs.json``,
    written by ``~/mtg/tuner-work/cause-graph/impact/counterspell-inputs/
    counter_inputs.py`` from the run's own output files, each named with its
    sha256 in ``meta.sources``): by group, the per-cast stop shares in two
    terms (measured, inferred), the cast curves per seen copy by own turn
    (each measured card's own, each (group, mana value) cell's with its
    support, the group's pooled), the inflow and by-own-turn pieces slice C2
    reads, the opposing cast mix, and the floors and boards' flags (measured
    on limited; lifted, stated, on Brawl and Commander)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/counterspell_inputs.json")
    return json.loads(path.read_text(encoding="utf-8"))


#: Which side's table of :func:`power_kept_input` a side reads: your own
#: creatures the caster's, an opponent's the non-casting player's.
_POWER_KEPT_SIDE: dict[str, str] = {"yours": "caster", "theirs": "noncaster"}


def power_kept_pooled(side: str) -> float:
    """The creatures one player on ``side`` lost to one real cast of the
    measured card, every cast pooled (:func:`power_kept_input`'s ``pooled``):
    the measurement itself, read on the board it was measured on."""
    return float(power_kept_input()["sides"][_POWER_KEPT_SIDE[side]]["pooled"]["value"])


def power_kept_at(side: str, count: float) -> float:
    """The creatures one player on ``side`` with ``count`` creatures loses to
    one use of a sweep that spares "total power N or less"
    (:func:`power_kept_input`): the measured row for a count below the open
    last row's ``floor``; at or past it the stated rule the file names
    (``past_the_table``): the last row's kept creatures, its mean count less
    its value, are kept and every other is lost. No creature, nothing lost. A
    count between two whole counts (a board's mean) reads the line between
    their two values (stated)."""
    whole = math.floor(count)
    if count > whole:
        part = count - whole
        return (1 - part) * power_kept_at(side, whole) + part * power_kept_at(
            side, whole + 1
        )
    if count <= 0:
        return 0.0
    rows = power_kept_input()["sides"][_POWER_KEPT_SIDE[side]]["rows"]
    top = rows[-1]
    if count < top["floor"]:
        return next(
            (float(r["value"]) for r in rows[:-1] if int(r["creatures"]) == count),
            0.0,
        )
    lost = float(top["value"]) + count - float(top["mean_creatures"])
    return min(float(count), max(0.0, lost))


#: The narrowing kinds about what a creature IS (presence reads them): colour,
#: colour count, creature type, keyword, supertype, card type, historic,
#: nontoken, and an "or" of them. Size bounds (power, toughness, mana value)
#: are not.
_IDENTITY_KINDS: frozenset[str] = frozenset(
    {
        "HasColor",
        "NotColor",
        "ColorCount",
        "Subtype",
        "Non",
        "WithKeyword",
        "WithoutKeyword",
        "HasSupertype",
        "NotSupertype",
        "Type",
        "Historic",
        "NonToken",
    }
)


def _identity(token: str) -> bool:
    """Whether a narrowing token is about what a creature IS
    (:data:`_IDENTITY_KINDS`; an "or" of such tokens)."""
    kind, _, rest = token.partition(":")
    if kind == "Either":
        return all(_identity(part) for part in rest.split("|"))
    return kind in _IDENTITY_KINDS


#: Fitted, not measured (``m7_m8.py``, ``m7-m8.txt``): k of the curve
#: ``1 - (1 - s)^k`` a narrowing kind with no measurement of its own takes, s
#: its share of the opposing creatures (Dan's ruling of 2026-11-30 on M7).
#: Fitted by least squares, weighted by castable games, on the 17 measured
#: kinds of ``per-game-casts.json`` (each capped at 1; flyer-only and
#: combat-only left out), whose s run from 0.177 up: three kinds of five
#: cards between them (historic, toughness at least N, power at least N) set
#: it, and five of the 17 sit at a stated s of 0.5. Below s 0.177 it is an
#: extrapolation; held out by set half it erred 0.108 against the flat
#: average's 0.051 (the sixth review).
TIMED_NAMED_K = 6.62


def _any_of(token: str) -> tuple[str, ...]:
    """The narrowings an ``Either`` token names one of (an ``Or`` of them); none for any
    other."""
    kind, _, rest = token.partition(":")
    return tuple(rest.split("|")) if kind == "Either" else ()


def narrowing_kind(token: str) -> str:
    """A narrowing token's kind, the unit ``cast_board.py`` measured a timed
    cast's share by: a power, toughness or mana-value bound by its comparison
    (``Power:GE``), a colour test by itself (``NotColor``), any other token
    as it is."""
    kind, _, rest = token.partition(":")
    if kind in ("Power", "Toughness", "Cmc"):
        return f"{kind}:{rest.partition(':')[0]}"
    if kind in ("NotColor", "HasColor"):
        return kind
    return token


@dataclass(frozen=True)
class Arrival:
    """When a seen copy of a card comes out (Dan's ruling of 2026-11-30:
    arrival for all three numbers, E29): for a card of a mana value (and a
    class: ``creature``, ``instant or sorcery``, ``other permanent``), the
    own turns it is cast on, each with the share of seen copies cast then
    among the games that reach that turn (:meth:`turns`; the rest never
    cast). Every read of the turn a card comes out goes through the board's
    arrival (``Board.arrival``): :func:`cast_by`, :func:`turn_weights` /
    :func:`turns_out`, :func:`use_turns`' one-shots and its use-rate path,
    :func:`leave_turns`, :func:`paced`, a placement from the hand, the mana
    number's back face and land costs, a timed sweep's cast turn
    (``cast_turn.sweep_cast_turn``, :meth:`sweep_turn`) and the turn counts
    and an X are read at (:meth:`read_turn`).

    This instance is **on curve**, today's reading: a card comes out on the
    first turn its mana value allows, in every game that reaches it (share
    1.0 there, never otherwise), a timed sweep the measured delay later. A
    measured table (E29) replaces it without touching a caller. Notes for
    it: per seen copy is the conditioning (a deck's figure is each card's
    times ``cards_seen`` over the deck's size); the stay depends on the cast
    turn; a commander is not drawn and is available from turn 1; a cost
    feature (``cast_turn``) shifts the first castable turn arrival is
    measured from; rule C's sweep delay becomes the sweep class's own
    arrival."""

    name: str = "on curve"
    #: The measured or modelled table (``data/arrival.json``, written by
    #: ``e29_board_tables.py``): ``"class|mv"`` (mana value 0..7, 7 for
    #: seven or more) to the share of SEEN copies cast on each own turn
    #: 1..21 (index 0 unused). Empty: on curve.
    rows: tuple[tuple[str, tuple[float, ...]], ...] = ()
    #: Whether the card's own turns are stated in part (:func:`past_the_table`).
    stated: bool = False

    def first(self, mana_value: float) -> int:
        """The first own turn a card of ``mana_value`` can be cast."""
        return max(1, math.ceil(mana_value))

    def _row(self, mana_value: float, cls: str) -> tuple[float, ...] | None:
        """The row for a card class and mana value (by its first castable
        turn: a cost feature's shifted turn indexes it as a mana value)."""
        if not self.rows or cls not in _ARRIVAL_CLASSES:
            return None
        mv = min(7, max(0, math.ceil(mana_value)))
        rows = dict(self.rows)
        # an adventure spell face of a mana value E29 has no row for reads
        # an instant or sorcery's; a land on a board with no land row of its
        # own (limited) reads another permanent's
        fallback = {"adventure": "instant or sorcery", "land": "other permanent"}
        return rows.get(f"{cls}|{mv}") or (
            rows.get(f"{fallback[cls]}|{mv}") if cls in fallback else None
        )

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        """``(turn, share)``: the own turns a seen copy is cast on, each with
        the share cast then among the games that reach it (the table's share
        of seen copies over the board's ``reaches``; on curve, 1.0 on the
        first turn its mana value allows). ``cls``: ``creature``,
        ``other permanent``, ``instant or sorcery``; a land, or a class the
        table has no row for, on curve."""
        row = self._row(mana_value, cls)
        if row is None:
            return ((self.first(mana_value), 1.0),)
        return tuple(
            (turn, share / reaches[turn])
            for turn, share in enumerate(row)
            if turn >= 1 and share > 0 and turn < len(reaches) and reaches[turn] > 0
        )

    def of_casts(self, by_turn: Mapping[int, float]) -> float:
        """Of a card's casts by own turn counted elsewhere than in :meth:`turns` (a
        counterspell's own curve), the share this arrival reads: all of them, but on
        one way to cast it (``ways.AsCast``)."""
        del by_turn
        return 1.0

    def sweep_turn(self, first: float, delay: float) -> float:
        """The turn a timed sweep that can first be cast on ``first`` is
        cast: on curve, the measured delay later (rule C); with a table,
        ``first``, the table's own distribution taking the delay's place."""
        return first if self.rows else first + delay

    def mean_turn(
        self, first: float, reaches: tuple[float, ...], cls: str = ""
    ) -> float:
        """The mean own turn a card whose first castable turn is ``first``
        is cast on, among the games it is cast in (on curve: ``first``)."""
        turns = self.turns(first, reaches, cls) if self.rows else ()
        if len(turns) <= 1:
            return first
        weights = [(t, share * reaches[t]) for t, share in turns]
        total = sum(w for _t, w in weights)
        return sum(t * w for t, w in weights) / total if total else first

    def read_turn(self, value: float) -> float:
        """The turn a link's counts and an X paid in mana are read at, for a
        card paid ``value`` with no cast turn of its own."""
        return max(1.0, value)


def on_curve(board: Board) -> Board:
    """``board`` with every card out on the first turn its mana value allows
    and the board's own stays (:data:`ON_CURVE`): how a commander comes out
    (it is not drawn: available from the turn its cost allows, with its own
    stay), and the reading the mechanics tests pin."""
    return replace(board, arrival=ON_CURVE, stay_by_copy=(), stay_by_cast_turn=())


def own_stay(card: dict, board: Board) -> Board:
    """The board ``card``'s own stay is read on: ``board`` itself, save for a
    card whose stay ends where another player declines
    (``reads.ends_on_another_decline``: Pillar Tombs of Aku's "At the
    beginning of each player's upkeep, that player may sacrifice a creature
    of their choice. If that player doesn't, they lose 5 life and you
    sacrifice this enchantment."). Each opponent's step is their choice, the
    one condition value (:attr:`Board.conditional`, the owner's ruling
    ONE-VALUE), and their decline ends the card (the owner's ruling G67 of
    2026-12-06, "Ends when an opponent declines"), so the card is still out
    K of your turns after it arrives only where no opponent declined in the
    K rounds before: ``board.conditional ** board.opponents`` a round, on
    every stay it holds (:func:`kept_a_round`). Your own steps are your own
    option (G61), never your exit."""
    if not any(ends_on_another_decline(tree) for tree in trees_for(dict(card))):
        return board
    return kept_a_round(board, board.conditional**board.opponents)


@functools.cache
def kept_a_round(board: Board, kept: float) -> Board:
    """``board`` with each of its stays (the curves and the tables by cast
    turn :func:`_still_out` reads) kept ``kept`` of each later turn: K of your
    turns after the cast, the stay times ``kept`` to the power K (the turn of
    the cast itself untouched)."""

    def curve(table: tuple[float, ...]) -> tuple[float, ...]:
        return tuple(share * kept**later for later, share in enumerate(table))

    def cells(table: StayTable) -> StayTable:
        return tuple(
            (
                key,
                tuple(
                    tuple(
                        None if share is None else share * kept**later
                        for later, share in enumerate(row)
                    )
                    for row in by_cast
                ),
            )
            for key, by_cast in table
        )

    return replace(
        board,
        survives_creature=curve(board.survives_creature),
        survives_other=curve(board.survives_other),
        survives_rock=curve(board.survives_rock),
        survives_mana_creature=curve(board.survives_mana_creature),
        survives_land=curve(board.survives_land),
        survives_planeswalker=curve(board.survives_planeswalker),
        stay_by_copy=cells(board.stay_by_copy),
        stay_by_cast_turn=cells(board.stay_by_cast_turn),
    )


#: The classes E29 tables (``Arrival.rows``), by what the card is while out
#: (``Stays``): a creature, another permanent, an instant or sorcery.
_ARRIVAL_CLASSES: frozenset[str] = frozenset(
    {
        "creature",
        "other permanent",
        "instant or sorcery",
        "adventure",
        "land",
        "removal",
        "sweep",
    }
)


#: The class :func:`cast_turns` asks by where nobody says what the card is: no cast of
#: a card, the games that reach the turn its mana is there.
NO_CLASS = "-"


def arrival_class(stays: str) -> str:
    """The arrival class of a card by what it is while out: a creature
    (``creature``, ``mana_creature``), another permanent (``other``,
    ``rock``, ``planeswalker``), an instant or sorcery (``spell``, ``""``); a land
    with a stay (``other_land``, :func:`stays_as`: its front face's type line
    holds Land) its own ``land`` rows where a board has them (Brawl's and
    Commander's: the model's level unfitted, a land is played, not cast;
    G214), else another permanent's; a land with no stay (``land``) is played,
    not cast: no class (on curve)."""
    if stays == "adventure":
        return "adventure"
    if stays == "removal_spell":
        return "removal"
    if stays == "sweep_spell":
        return "sweep"
    if stays in ("creature", "mana_creature"):
        return "creature"
    if stays == "other_land":
        return "land"
    if stays in ("other", "class", "rock", "planeswalker"):
        return "other permanent"
    if stays in ("", "spell"):
        return "instant or sorcery"
    return ""


def _load_arrival() -> dict:
    """The arrival tables (``data/arrival.json``, ``e29_board_tables.py``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/arrival.json")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


_ARRIVAL_DATA: dict = _load_arrival()


def _load_board_length() -> dict:
    """The boards' game lengths set from data (``data/board_length.json``,
    ``impact/brawl-length/brawl_length.py``; ADR-0070's amendment "Brawl's
    game length from the data")."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/board_length.json")
    return json.loads(path.read_text(encoding="utf-8"))


_BOARD_LENGTH: dict = _load_board_length()


def board_length(board: str) -> dict:
    """One board's game length as the data file holds it, by board name:
    ``reaches`` (the share of games lasting at least t own turns, index 0
    is 1), ``turns`` (their sum), ``cards_seen`` and each one's ``status``.
    Empty for a board whose length is still written in this module."""
    return dict(_BOARD_LENGTH["boards"].get(board) or {})


def _arrival_of(board: str, name: str) -> Arrival:
    rows = (_ARRIVAL_DATA.get("arrival") or {}).get(board) or {}
    return Arrival(
        name=name,
        rows=tuple(sorted((k, tuple(float(x) for x in v)) for k, v in rows.items())),
    )


#: A stay by cast turn: a key to, by own cast turn from 1, the share still in
#: play k = 0, 1, ... own turns later (``None`` where too few were measured).
StayTable = tuple[tuple[str, tuple[tuple[float | None, ...], ...]], ...]
#: One card's own stay: by the own turn a copy came on (index 0 unused), the share still
#: out at that turn's end and at each later one's (``own_stay``).
StayRows = tuple[tuple[float, ...], ...]


def _by_cast_turn(table: dict) -> StayTable:
    return tuple(
        (
            key,
            tuple(
                tuple(None if v is None else float(v) for v in by_turn[str(t)])
                for t in sorted(int(x) for x in by_turn)
            ),
        )
        for key, by_turn in sorted(table.items())
    )


def _stays_by_cast_turn() -> StayTable:
    """E29's id-presence stay by class (``data/arrival.json``)."""
    return _by_cast_turn(_ARRIVAL_DATA.get("stay_by_cast_turn") or {})


def _stays_by_copy() -> StayTable:
    """Limited's stay per copy by class and mana value (``data/stay.json``,
    written by ``~/mtg/tuner-work/cause-graph/impact/e32_stay_table.py``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/stay.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    return _by_cast_turn(data.get("stay_by_copy") or {})


ON_CURVE = Arrival()


@dataclass(frozen=True)
class Again(Arrival):
    """When a card cast a SECOND time from a graveyard or exile is cast again (the
    owner's decision 83: "the card's own numbers again at the second cast's cost").
    How often, and on which turns, is counted: of the copies cast on an own turn
    (``first_cast``) and not cast again yet, in the games that reach a turn, the share
    cast again on it, by the kind of the second cast and its mana value
    (``cast_turn.comes_again``); paradigm's copy is cast on turn after turn. Of a card
    whose own copies were logged, their own second casts by own turn (:attr:`again`), as
    many as the first casts read here are of all its first casts (:attr:`casts`): on one
    way to cast it, those of that way. So a figure read on a board with this arrival is
    per seen copy, the chance of the first cast inside it, and nothing takes that chance
    off again. Every read of the turn a card comes out goes through the board's arrival
    (:class:`Arrival`), so every family's number reads the second cast through
    :func:`cast_again` unchanged."""

    #: The board's own arrival: when the FIRST cast comes.
    first_cast: Arrival = ON_CURVE
    #: The second cast's mana value.
    cost: float = 0
    #: The keyword that gives it (``cast_turn.SecondCast.kind``).
    kind: str = ""
    #: The second casts of an average copy of the card itself, by own turn (index 0
    #: unused), and its first casts in all; empty where nobody counted the card.
    again: tuple[float, ...] = ()
    casts: float = 0
    #: Whether so many copies were seen that these turns are the card's own, and not
    #: only how often it is cast again.
    by_turn: bool = True

    def first(self, mana_value: float) -> int:
        return max(
            self.first_cast.first(mana_value) + 1, self.first_cast.first(self.cost)
        )

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        first = self.first_cast.turns(mana_value, reaches, cls)
        if self.again and self.by_turn:
            read = _seen_casts(first, reaches) / self.casts
            own = {t: n * read / reaches[t] for t, n in self._own(reaches)}
            return tuple(own.items())
        out: dict[int, float] = {}
        for turn, share in first:
            for at, again in self._after(turn, len(reaches)):
                if again and reaches[at] > 0:
                    out[at] = out.get(at, 0) + share * again
        kinds = tuple(sorted(out.items()))
        if not self.again:
            return kinds
        # how often, not when: its kind's turns at the card's own level
        level = sum(self.again) / self.casts * _seen_casts(first, reaches)
        level /= _seen_casts(kinds, reaches) or 1
        return tuple((turn, share * level) for turn, share in kinds)

    def _own(self, reaches: tuple[float, ...]) -> list[tuple[int, float]]:
        return [
            (turn, casts)
            for turn, casts in enumerate(self.again)
            if casts and turn < len(reaches) and reaches[turn] > 0
        ]

    def _after(self, turn: int, end: int) -> list[tuple[int, float]]:
        """``(own turn, share)``: how often a copy first cast on ``turn`` is cast again
        on it and on each turn after it, while the game lasts. The table's last turn
        holds the later ones too."""
        from mtg_utils._analysis.links.cast_turn import PARADIGM, comes_again

        rows = comes_again(self.kind, self.cost)
        out, waits = [], 1.0
        for at, share in enumerate(rows[min(turn, len(rows)) - 1][: end - turn], turn):
            now = waits * share
            out.append((at, now))
            if self.kind != PARADIGM:
                waits -= now
        return out

    def sweep_turn(self, first: float, delay: float) -> float:
        return self.first_cast.sweep_turn(
            max(first + 1, self.first_cast.first(self.cost)), delay
        )


def _seen_casts(
    turns: tuple[tuple[int, float], ...], reaches: tuple[float, ...]
) -> float:
    """The casts of a seen copy that ``turns``, shares of the games reaching them, are
    in all."""
    return sum(share * reaches[turn] for turn, share in turns if turn < len(reaches))


@dataclass(frozen=True)
class AsAdventure(Arrival):
    """When the spell half of an adventurer or an Omen is cast (CR 716.3, 721.3): E29
    tables such a half apart, by its own mana value (class ``adventure``, on limited an
    Adventure's: cast .53 to .67 a seen copy at one to three mana, where the permanent
    is cast .59 to .75), whatever class of spell a family asks for it by. An Omen's and
    a land's are counted apart (:func:`as_spell_half`)."""

    #: The board's own arrival.
    first_cast: Arrival = ON_CURVE

    def first(self, mana_value: float) -> int:
        return self.first_cast.first(mana_value)

    def turns(
        self, mana_value: float, reaches: tuple[float, ...], cls: str = ""
    ) -> tuple[tuple[int, float], ...]:
        del cls  # a timed sweep and a removal spell are the half's own class too
        return self.first_cast.turns(mana_value, reaches, "adventure")


def as_adventure(board: Board) -> Board:
    """``board`` for the spell half of an adventurer or an Omen card
    (:class:`AsAdventure`)."""
    return replace(
        board,
        arrival=AsAdventure(
            name=f"the spell half: {board.arrival.name}",
            rows=board.arrival.rows,
            first_cast=board.arrival,
        ),
    )


def both_halves(permanent: float, spell: float) -> float | None:
    """Of the copies whose Adventure of mana value ``spell`` is cast, the counted share
    whose creature of ``permanent`` is cast too, from exile or before it (limited's
    count, carried elsewhere); ``None`` for a mana value with no count."""
    counted = (_ARRIVAL_DATA.get("halves") or {}).get("counted") or {}
    row = counted.get(f"adventurer|{int(permanent)}")
    on = as_adventure(LIMITED)
    first = sum(
        share * on.reaches[turn] for turn, share in on.arrival.turns(spell, on.reaches)
    )
    return min(1.0, row["both_halves"] / first) if row and first else None


def _half_rows(board: Board) -> Mapping[str, Sequence[float]]:
    halves = _ARRIVAL_DATA.get("halves") or {}
    return (halves.get("rows") or {}).get(board.name) or {}


def as_half(board: Board, kind: str, cls: str, name: str) -> Board:
    """``board`` for one half of a card with an Adventure or an Omen, whose arrival is
    counted apart (``data/arrival.json``'s ``halves``): the rows of ``kind``
    (``adventurer``, ``adventurer class O``, ``omen``, ``omen spell``, ``adventure
    land``, ``adventure of a land``) in the place of the board's own rows of the class
    ``cls`` a family asks by, so each reads them by its own rules. A cell of one card is
    that card's (``name``, its permanent's), the others read the kind's pooled row.
    ``board`` itself where it holds no such row, and on curve."""
    held = _half_rows(board)
    own = any(key.startswith(f"{kind}|") and key.endswith(f"|{name}") for key in held)
    return _on_half_rows(board, kind, cls, name if own else "")


@functools.cache
def _on_half_rows(board: Board, kind: str, cls: str, name: str) -> Board:
    held = _half_rows(board)
    rows: dict[str, tuple[float, ...]] = {}
    for key in sorted(held):  # a card's own cell after its mana value's
        half, value, *whose = key.split("|")
        if half == kind and whose in ([], [name]):
            rows[f"{cls}|{value}"] = tuple(held[key])
    return _with_rows(board, tuple(rows.items())) if rows else board


@functools.cache
def _with_rows(
    board: Board,
    rows: tuple[tuple[str, tuple[float, ...]], ...],
    *,
    stated: bool = False,
) -> Board:
    """``board`` with ``rows`` in the place of its arrival table's own (``stated``:
    not counted whole)."""

    def read(arrival: Arrival) -> Arrival:
        if not arrival.rows:
            return arrival
        table = tuple(sorted({**dict(arrival.rows), **dict(rows)}.items()))
        first = getattr(arrival, "first_cast", None)
        if first is None:
            return replace(arrival, rows=table, stated=stated)
        # a card cast for less, or again: what it is read against comes out so too
        return replace(arrival, rows=table, first_cast=read(first))

    return replace(board, arrival=read(board.arrival))


def past_the_table(mana_value: float, board: Board) -> Board:
    """``board`` for a card of a mana value past the arrival table's last row, which
    holds every dearer card and those whose cost is cut (``data/arrival.json``'s
    ``past_seven``): that card's own rows in the place of the last. ``board`` itself
    for a mana value the table has, and on a board with no such rows."""
    held = (_ARRIVAL_DATA.get("past_seven") or {}).get("rows") or {}
    table = held.get(board.name) or {}
    if not table or not board.arrival.rows:
        return board
    values = sorted({int(key.split("|")[1]) for key in table})
    asked = min(math.ceil(mana_value), values[-1])
    if asked < values[0]:
        return board
    last = values[0] - 1
    return _with_rows(
        board,
        tuple(
            (f"{cls}|{last}", tuple(row))
            for cls, value, row in ((*key.split("|"), table[key]) for key in table)
            if int(value) == asked
        ),
        stated=True,
    )


#: The counted arrival of an adventurer's permanent by the class it comes out as
#: (:func:`as_half`'s kinds), and an Omen card's.
_ADVENTURERS = {
    "creature": "adventurer",
    "other permanent": "adventurer class O",
    "land": "adventure land",
}
_OMEN = "omen"
#: The counted casts of a spell half that reads no plain adventurer's row.
_OMEN_SPELL = "omen spell"
_LAND_SPELL = "adventure of a land"


def _front_name(card: dict) -> str:
    return str(card.get("name") or "").partition(" // ")[0]


def _is_omen(card: dict) -> bool:
    from mtg_utils._analysis.links.choices import halves

    return bool(halves(str(card.get("oracle_id") or "")))


def _kind_of_half(card: dict) -> str | None:
    """The counted kind of the permanent of a card with an Adventure or an Omen."""
    if _is_omen(card):
        return _OMEN
    return _ADVENTURERS.get(arrival_class(stays_as(card)))


def _of_its_half_cells(card: dict, held: Mapping[str, Any]) -> list:
    """The cells of ``held`` (``kind|mana value``) ``card``'s permanent is counted in:
    its own, or all of its kind's where its value has none."""
    kind = _kind_of_half(card)
    values = [int(at) for k in held if (at := k.partition("|")[2])]
    value = min(max(values, default=0), max(0, math.ceil(printed_value(card))))
    cell = held.get(f"{kind}|{value}")
    return [cell] if cell else [held[k] for k in held if k[:-1] == f"{kind}|"]


def spell_casts_of_its_kind(card: dict) -> float:
    """The casts a seen copy of the spell half has among the cards of ``card``'s kind
    and mana value (``data/arrival.json``'s ``spell_casts``), 0 where none is held."""
    held = (_ARRIVAL_DATA.get("halves") or {}).get("spell_casts") or {}
    cells = _of_its_half_cells(card, held)
    copies = sum(one["copies"] for one in cells)
    return sum(one["copies"] * one["casts"] for one in cells) / copies if copies else 0


def after_its_spell(card: dict, came: float) -> float:
    """Of the casts of the spell half of ``card``, a card with an Adventure or an Omen,
    the share whose permanent is cast after it (CR 716.3d): the card's own counted share
    (``own_counts.Own.half_followed``); else, of the ``came`` casts of its permanent, as
    many as its kind and mana value's had been cast as the spell before (``both_halves``
    over ``share``, or over all its kind's where that value has no cell), over the
    kind's mean spell."""
    from mtg_utils._analysis.links import own_counts

    own = own_counts.of(card)
    if own is not None and own.half_followed is not None:
        return own.half_followed
    counted = (_ARRIVAL_DATA.get("halves") or {}).get("counted") or {}
    cells = _of_its_half_cells(card, counted)
    casts = sum(one["copies"] * one["share"] for one in cells)
    both = sum(one["copies"] * one["both_halves"] for one in cells)
    mean = spell_casts_of_its_kind(card)
    return min(1, both / casts * came / mean) if casts and mean else 0


def as_permanent(card: dict, board: Board) -> Board:
    """``board`` as the permanent of ``card`` comes out where the card has an Adventure
    or an Omen (:func:`as_half`): later and less often than a plain card of its mana
    value, since its other half is cast too. ``board`` itself for any other card."""
    if card.get("layout") != "adventure":
        return board
    kind = _kind_of_half(card)
    if kind is None:
        return board
    return as_half(board, kind, arrival_class(stays_as(card)), _front_name(card))


def as_spell_half(card: dict, board: Board) -> Board:
    """``board`` as the spell half of ``card``, a card with an Adventure or an Omen, is
    cast (:func:`as_adventure`): an Omen's by the rows counted on Omens (it is shuffled
    away and its creature with it, so it is cast less often than an Adventure of its
    mana value), the spell of a land at its own counted level (:func:`as_half`)."""
    if _is_omen(card):
        kind = _OMEN_SPELL
    elif arrival_class(stays_as(card)) == "land":
        kind = _LAND_SPELL
    else:
        return as_adventure(board)
    return as_adventure(as_half(board, kind, "adventure", _front_name(card)))


def cast_again(
    board: Board, cost: float, kind: str = "", own: Own | None = None
) -> Board:
    """``board`` read for a card's SECOND cast, of mana value ``cost``, given by the
    keyword ``kind`` (:class:`Again`), as often and on the turns that its ``own`` copies
    were cast again on, where they were counted."""
    counted = own is not None and bool(own.again) and bool(sum(own.casts))
    again = Again(
        name=f"again at {cost}: {board.arrival.name}",
        rows=board.arrival.rows,
        first_cast=board.arrival,
        cost=cost,
        kind=kind,
        again=(0, *own.again) if counted else (),
        casts=sum(own.casts) if counted else 0,
        by_turn=own.by_turn if counted else True,
    )
    return replace(board, arrival=again)


def as_read(narrowed: tuple[str, ...]) -> tuple[str, ...]:
    """A link's narrowing as the number reads it: a ``DistinctFrom`` beside
    the same name as the target (:data:`DISTINCT_FROM_PREDICATE` beside
    :data:`SAME_NAME_PREDICATE`) left out, since every same-name rider says
    "other" ("and all other permanents with the same name as that permanent",
    CR 201.2a) and the same-name share already stands for the others; phase
    types the "other" on some riders and not on others (the owner's decision
    of 2026-12-14: they read alike). A ``DistinctFrom`` with no same name
    beside it is kept."""
    if SAME_NAME_PREDICATE in narrowed and DISTINCT_FROM_PREDICATE in narrowed:
        return tuple(t for t in narrowed if t != DISTINCT_FROM_PREDICATE)
    return narrowed


@dataclass(frozen=True)
class Face:
    """One face of a card that can turn over, as a stay (``links.faces``): each table by
    the own turn the face arrives (the front its cast, the back its turning), then by
    own turns later. ``turned``: the share of the copies still out that have turned over
    (the front's reading: it holds only where they have not), below 0 where fronts that
    came back stand beside those that never turned. ``out``: the share of the
    faces that arrived still there (the back's, in place of the card's own stay).
    ``comes``: on the front of a card counted on its own cell, the backs that come on
    each turn, of all the casts; ``row``: the quick pass's row of that count.
    ``lines``: the front's lines that turn the card over, by unit (:func:`as_it_turns`).
    ``chapters``: on a back that is a Saga counted so, the share of its comings that get
    to each chapter (:func:`at_chapter`)."""

    turned: tuple[tuple[float, ...], ...] = ()
    out: tuple[tuple[float, ...], ...] = ()
    comes: tuple[tuple[float, ...], ...] = ()
    row: str = ""
    chapters: tuple[float, ...] = ()
    lines: tuple[str, ...] = ()

    def stay(self, own: float, arrived: int, later: int) -> float:
        """The stay ``own`` of a copy held to this face: at the end of the turn."""
        if self.out:
            return _cell(self.out, arrived, later)
        return own * (1 - _cell(self.turned, arrived, later))

    def used(self, own: float, arrived: int, later: int) -> float:
        """The same for one use ON the turn ``later``: the front is up until the use
        that turns it, so it asks the share turned before that turn."""
        if self.out:
            return _cell(self.out, arrived, later)
        return own * (1 - (_cell(self.turned, arrived, later - 1) if later else 0))

    def still_up(self, arrived: int, later: int) -> float:
        """The share of the copies with the front up on the turn before ``later`` that
        do not turn over on it: turning is no departure, and no protection stops it.
        1 for a back (its few turnings back are read as departures, stated)."""
        if self.out:
            return 1.0
        before = 1 - (_cell(self.turned, arrived, later - 1) if later else 0)
        up = 1 - _cell(self.turned, arrived, later)
        return min(1.0, up / before) if before else 0.0

    def left(self, gone: float, arrived: int, later: int) -> float:
        """The share ``gone`` on the turn ``later`` that left with this face up."""
        if self.out:
            before = _cell(self.out, arrived, later - 1)
            return before - _cell(self.out, arrived, later)
        return gone * (1 - _cell(self.turned, arrived, later - 1))


@dataclass(frozen=True)
class AsItTurns(Face):
    """The front as the line that turns the card over finds it, at every use: it does
    its work first and turns the card then ("create a token. Then if you control four or
    more Wizards, transform", CR 608.2c), so the use that turns it is counted
    (G778 (4))."""

    def stay(self, own: float, arrived: int, later: int) -> float:
        return self.used(own, arrived, later)


def as_it_turns(link: Any, board: Board) -> Board:  # noqa: ANN401 - any family's
    """``board`` for a ``link`` of the front's own turning line (:class:`AsItTurns`);
    as it is for any other line's."""
    from mtg_utils._analysis.links.gates import line_of

    face = board.face
    if face is None or not face.lines:
        return board
    # a removal link names its unit by its place, a mana link by its ability's key
    place = getattr(link, "unit_index", None)
    named = getattr(link, "ability", "") if place is None else f"{link.card}|{place}"
    if (line_of(link) or named) not in face.lines:
        return board
    held = {one.name: getattr(face, one.name) for one in fields(Face)}
    return replace(board, face=AsItTurns(**held))


@dataclass(frozen=True)
class OneTurn(Face):
    """The stay of a permanent exiled at the next end step after it comes (a warped
    cast, CR 702.185a): there for its controller's turn alone, ``turn`` of the round it
    arrives in, and never on a later one. A use on that turn is a use as ever."""

    turn: float = 1.0
    #: Whether the board is read for a trigger that its exile sets off ("leaves the
    #: battlefield", never "dies": :func:`as_it_ends`).
    leaves: bool = False

    def stay(self, own: float, arrived: int, later: int) -> float:
        return 0.0 if later else own * self.turn

    def used(self, own: float, arrived: int, later: int) -> float:
        return 0.0 if later else own

    def still_up(self, arrived: int, later: int) -> float:
        return 0.0

    def left(self, gone: float, arrived: int, later: int) -> float:
        return 0.0


def on_own_turn(board: Board) -> Board:
    """``board`` for an event of its controller's own turn (a land drop, a step of
    their turn): a warped permanent (:class:`OneTurn`) is there for that turn whole,
    not for half a round."""
    if not isinstance(board.face, OneTurn):
        return board
    return replace(board, face=replace(board.face, turn=1))


def _cell(table: tuple[tuple[float, ...], ...], arrived: int, later: int) -> float:
    row = table[arrived] if arrived < len(table) else ()
    return row[later] if later < len(row) else 0.0


@dataclass(frozen=True)
class Board:
    """What a game looks like to the card's controller. Every boards' own
    number is set where the board is defined; the shares below carry
    limited's measured values (or a stated one) as defaults, which the other
    boards take where they have no measure of their own."""

    name: str
    #: The face of the card this board is read for (``links.faces``); ``None``: the
    #: whole card, or a card that never turns over. A made token's stay (no mana value)
    #: never reads it.
    face: Face | None = field(default=None, kw_only=True)
    #: Whether a card is read by its own counts where it has some (``own_counts``): on
    #: for the board :data:`BOARDS` hands out for limited alone, off for
    #: :data:`LIMITED`, which other boards and the inner readings carry over.
    own_counts: bool = field(default=False, kw_only=True)
    #: How long the card's own copies stayed (``own_stay.on``), of a card that is no
    #: body: read in the place of its kind's wherever its mana value is given (a token
    #: it makes has none); empty for every other.
    own_stay: StayRows = field(default=(), kw_only=True, repr=False)
    #: The lines whose own count an earlier reading of the same copy took
    #: (``own_counts.once``): read a second time, they are used no more.
    read_before: frozenset[str] = field(default=frozenset(), kw_only=True)
    #: The share of the copies cast that the card's own ability sacrifices
    #: (:func:`as_it_ends`), which :func:`leave_turns` reads where it is more than the
    #: share that leaves; 0 for every other reading.
    ends_itself: float = field(default=0.0, kw_only=True)
    #: How much more often than its cost's average a creature with a trigger on its own
    #: death leaves (:func:`own_death_leaves`), for a link on it; 1 for every other.
    leaves_more: float = field(default=1.0, kw_only=True)
    #: The own turns on which the card sacrifices itself at the counters its own line
    #: puts (:func:`tallied_end`), for a trigger on that sacrifice; empty for any other.
    own_ends: tuple[tuple[int, float], ...] = field(default=(), kw_only=True)
    #: The tokens an ability of the card makes that leave on each own turn, for that
    #: token's trigger on its own leaving (:func:`as_it_ends`); empty for every other
    #: reading.
    token_ends: tuple[tuple[int, float], ...] = field(default=(), kw_only=True)
    #: How often what a trigger the card hands to another permanent waits for comes on
    #: each own turn: a made token's over the turns those are out (:func:`token_fires`),
    #: its bearer's over the turns the card is on one (``boost_impact.bearer_fires``);
    #: empty for every other reading.
    given_fires: tuple[tuple[int, float], ...] = field(default=(), kw_only=True)
    #: The counted sets the card this board is read for is played in, each with the
    #: share of its copies there (``card_kinds.at_home``): what a kind amounts to is
    #: read in them, where the file by set holds it. Empty: every count as joined.
    sets: tuple[tuple[str, float], ...] = field(default=(), kw_only=True)
    #: Index N: the share of games that last at least N of your own turns
    #: (limited's from ``~/mtg/tuner-work/cause-graph/impact/board_counts.py``,
    #: ``board-counts.txt``, the phantom last turn dropped; Commander's from
    #: ``impact/reaches.py``, its output in ``reaches.txt``; Brawl's from E17's
    #: ``inputs-brawl-engine.json``).
    reaches: tuple[float, ...]
    #: Index K: the share of creatures (and of other permanents) still in
    #: play K of their controller's own turns after they were cast, among the
    #: games that reach that turn. Measured for limited: 18.2 million creatures
    #: and 4.3 million other permanents over six sets
    #: (``~/mtg/tuner-work/cause-graph/impact/survival.py``, pooled in
    #: ``survival.txt``; E19), the empty last turn of a game that ends on the
    #: opponent's turn with the user on the draw dropped (Dan's decision,
    #: 2026-11-30; the first version, which counted it as a turn on which
    #: everything had left, is ``survival_v1.py``, ``survival-v1.txt``).
    #: Brawl's and Commander's creature curves come from the engine games'
    #: flows at one steady leave rate
    #: (:func:`_at_a_steady_rate`, E20); their other-permanent curves are
    #: limited's, stated.
    survives_creature: tuple[float, ...]
    survives_other: tuple[float, ...]
    opponents: int
    #: Creatures one opponent has on the battlefield at the end of your turn,
    #: averaged over your turns (empty boards counted).
    creatures: float
    #: Creatures you have on the battlefield at the end of your own turn,
    #: averaged over your turns. Both counts are measured at the end of the
    #: player's own turn, the moment that player acts, and are read as they
    #: stand: a sacrifice outlet or your own wrath finds more creatures on
    #: your side than on any one opponent's (Dan's decision, 2026-11-29:
    #: "Keep 2.7 yours, 1.6 theirs"; E16 and E17 note the two counts answer
    #: different questions).
    your_creatures: float
    #: Creatures one player puts onto the battlefield in a turn.
    arrivals: float
    #: The measured spread of one player's creature count at the end of an own
    #: turn, yours (``your_spread``) and one opponent's at the end of yours
    #: (``their_spread``), in place of a Poisson around the mean (Dan's
    #: decision, 2026-11-30; :meth:`none_named`, :meth:`at_least`,
    #: :meth:`past_kept`): index 0 every own turn pooled, index N own turn N
    #: (past the table, its last turn), each entry's index K the share with K
    #: creatures (the last K that many or more). Read by turn where the turn
    #: is known (a use's turn), pooled elsewhere. Tables in ``links.spreads``:
    #: limited's from E25 item 8 (fit; counts of ten or more folded at ten),
    #: Commander's and Brawl's from E24's engine dumps with every count kept
    #: (rough; ``e24_spread_full.py``, ``e24-spread-full-KIND.txt``), their "6
    #: or more" read at limited's measured mean for that bin, 7.0 (stated: the
    #: engine's own, 9.2 for yours in Commander, is the token-heavy boards of
    #: a pilot that seldom attacks or blocks).
    your_spread: tuple[tuple[float, ...], ...]
    their_spread: tuple[tuple[float, ...], ...]
    #: Index N: the share of creatures on the battlefield with toughness N or
    #: less; past the last index, every creature.
    toughness_at_most: tuple[float, ...]
    #: How many cards of a deck a game sees (the opening hand and every card
    #: drawn): what turns a deck's cards into what a game of it holds.
    cards_seen: float
    #: The lines a template row counts a card at on this board: the removal
    #: row where the card is expected to take this share of what a plain kill
    #: spell takes on the board (:attr:`removal_line`, :func:`plain_kill`;
    #: Dan's decision, 2026-12-01: "Half of what a plain kill spell is
    #: worth"), the board-wipe row where one use of a sweep takes this many
    #: opposing creatures (Dan's decisions, 2026-11-28).
    removal_fraction: float
    wipe_line: float
    #: The removal row's floor in events: the expected removals a game a deck
    #: is held to (``budgets._removal_floor_row``; Dan's decisions,
    #: 2026-11-28). ``None``: the row keeps its card band.
    removal_floor: float | None
    #: Index K, for the mana number's links only (Dan's decision, 2026-11-30:
    #: "Each kind's own measured curve"; the removal number keeps the two
    #: above): the share of mana rocks (noncreature, nonland permanents with a
    #: repeatable mana link on the face that is cast, no planeswalker), of
    #: mana creatures, and of lands still in play K of your turns after they
    #: arrived. Measured for limited, the empty last turn of a game that ends
    #: on the opponent's turn with the user on the draw dropped: rocks and mana
    #: creatures from their own pass over six sets
    #: (``~/mtg/tuner-work/cause-graph/impact/rock_stay.py``,
    #: ``rock-stay.txt``: 14 rocks and 27 mana creatures with any casts, 291,088
    #: and 761,695 casts — a small base of cards); lands from 2.76 million
    #: nonbasic lands played once with no ability that makes them leave
    #: (``impact/land_stay.py``, ``land-stay.txt``: a fetch land replaced by
    #: the land it fetches is no land lost). Brawl's and Commander's are
    #: limited's, stated.
    survives_rock: tuple[float, ...] = (
        *(1.0, 0.948, 0.913, 0.877, 0.834, 0.786),
        *(0.736, 0.69, 0.648, 0.614, 0.576),
    )
    survives_mana_creature: tuple[float, ...] = (
        *(1.0, 0.833, 0.749, 0.677, 0.609, 0.543),
        *(0.486, 0.439, 0.401, 0.372, 0.349),
    )
    survives_land: tuple[float, ...] = (
        *(1.0, 0.998, 0.997, 0.996, 0.995, 0.994),
        *(0.993, 0.993, 0.992, 0.991, 0.99),
    )
    #: Index K: the share of planeswalkers still in play K of their
    #: controller's own turns after the first own-turn end they are in play
    #: at (Dan's decision, 2026-11-30: a planeswalker's own stay, for both
    #: numbers; until then it took ``survives_other``). Limited's is a
    #: Kaplan-Meier estimate over the walkers cast once in a game in six sets
    #: (E25 item 9, 50,199 at risk at the first step; a walker whose game ends
    #: leaves the risk set; ``~/mtg/tuner-work/cause-graph/impact/
    #: e25_measure.py``, ``e25-09-planeswalkers.txt``), fit to five turns,
    #: then continued at its last measured hazard (0.14 a turn: past five the
    #: walkers at risk are few, and fewer than fifty in two sets).
    #: :func:`_still_out` continues every table at its last step. Brawl's
    #: is E24's own Kaplan-Meier curve (rough: 156 walkers, a pilot whose
    #: attacks decide when walkers die); Commander's is limited's, stated
    #: (the engine's pilot never attacked a planeswalker in four-player
    #: games, so E24's Commander curve is no stay).
    survives_planeswalker: tuple[float, ...] = (
        *(1.0, 0.774, 0.643, 0.531, 0.446, 0.382),
    )
    #: The share of creatures on the battlefield a narrowing names. Measured
    #: on the opposing battlefields of six limited sets, pooled and weighted by
    #: the turns each creature spent there (``~/mtg/tuner-work/cause-graph/
    #: impact/narrowing_shares.py``, its output beside it in
    #: ``narrowing-shares.txt``): a token (0.178 of the creature-turns the
    #: replay data names), one colour (the mean over the five, 0.222), a
    #: flyer (0.151), a legendary one (0.095); and by index N, the creatures
    #: (tokens left out) with printed mana value or power N or less.
    token: float = 0.18
    one_colour: float = 0.22
    flying: float = 0.15
    legendary: float = 0.095
    #: Measured on the same six sets' opposing creatures at the end of your
    #: own turn, tokens counted (E25 item 2, Dan's decision of 2026-11-30 to
    #: break down the catch-all: ``~/mtg/tuner-work/cause-graph/impact/
    #: e25_measure.py``, pooled by ``e25_pool.py`` into
    #: ``e25-02-narrowing.txt``): an artifact creature (0.094; 0.101 before,
    #: from ``narrowing_shares.py`` without tokens), a colourless creature
    #: (0.188) and a multicoloured one (0.098; one colour exactly is the rest,
    #: 0.714), even mana value (0.632, a token's 0 counted even; odd is the
    #: rest), historic (0.177: legendary, artifact or Saga), an enchantment
    #: creature (0.044); and at the end of the opponent's own turn, when a card
    #: naming them is held until then (as for an attacking creature), the
    #: creatures that entered that turn (0.348) and those controlled since it
    #: began (0.652). Brawl's and Commander's are limited's, stated.
    artifact: float = 0.094
    colourless: float = 0.188
    multicoloured: float = 0.098
    even_mana_value: float = 0.632
    historic: float = 0.177
    enchantment: float = 0.044
    entered_this_turn: float = 0.348
    entered_this_turn_yours: float = 0.024
    controlled_since_turn_began: float = 0.652
    mana_value_at_most: tuple[float, ...] = (
        0.002,
        0.128,
        0.517,
        0.764,
        0.892,
        0.955,
        0.989,
        1.0,
    )
    power_at_most: tuple[float, ...] = (
        0.033,
        0.286,
        0.666,
        0.875,
        0.948,
        0.98,
        0.992,
        1.0,
    )
    #: Stated, not measured (the replay data has neither): the share of
    #: creatures that are of one creature type or have a keyword other than
    #: flying, and that meet a narrowing the number has no share for (a
    #: counted comparison, "dealt damage this turn", a shared quality, a name:
    #: E25 measured none of them fit to use; the blocked-creature proxy for
    #: damage, 0.036, is a proxy only). A singleton board reads the same name
    #: as the target at its :attr:`token` share instead, carried
    #: (:meth:`Board._unread_share`).
    one_subtype: float = 0.05
    other_narrowing: float = 0.5
    #: The board a one-shot its player times finds (``timed``;
    #: ``~/mtg/tuner-work/cause-graph/impact/cast_board.py``, its output in
    #: ``cast-board.txt``: twenty-six 17Lands sets, thirteen measured and
    #: thirteen held out): a sweep is cast into a board :attr:`timed_sweep`
    #: times the mean an untimed cast would meet at the same turn and
    #: :attr:`timed_sweep_delay` turns after it can first be (rule C; Brawl and
    #: Commander take limited's, stated; in Commander each opponent's board
    #: alike); a modal spell's sweep mode is taken on :attr:`modal_sweep_share`
    #: of its casts. A timed single-target kill takes :attr:`kill_level` a cast
    #: of opposing creatures (:data:`KILL_LEVEL`, measured on spells, carried
    #: to every other timed delivery; :func:`_levelled`); a fight spell and a
    #: bite spell take :attr:`spell_fight_share` of that
    #: (:data:`SPELL_FIGHT_SHARE`); a fight or a bite no spell delivers takes
    #: :attr:`timed_fight` / :attr:`timed_bite` of a plain timed kill, and the
    #: level save by the card's own enters trigger.
    timed_sweep: float = TIMED_SWEEP
    timed_sweep_delay: float = TIMED_SWEEP_DELAY
    mean_sweep_turn: float = MEAN_SWEEP_TURN
    #: Measured (``counted_sweeps_measure.py``, ``counted-sweeps-measure.txt``:
    #: five counted sweeps with 200+ casts on the twenty-six sets, 21,516
    #: casts, removals per cast over the plain full sweeps' of the same set,
    #: casts-weighted; 0.58 to 1.07 by card): a sweep whose amount is a count
    #: the board has no figure for, as a share of a plain full sweep
    #: (the fifth review). Carried to Brawl and Commander, stated.
    counted_sweep_share: float = 0.817
    modal_sweep_share: float = MODAL_SWEEP_SHARE
    kill_level: float = KILL_LEVEL
    spell_fight_share: float = SPELL_FIGHT_SHARE
    timed_bite: float = TIMED_BITE
    timed_fight: float = TIMED_FIGHT
    timed_named: tuple[tuple[str, float], ...] = TIMED_NAMED
    timed_named_k: float = TIMED_NAMED_K
    #: When a card comes out (:class:`Arrival`): limited's measured table
    #: (E29 v1.1), Brawl's and Commander's modelled ones with their level
    #: fitted to Historic Brawl's end-of-game share, limited's shape kept
    #: (``data/arrival.json``). On curve where none is set.
    arrival: Arrival = ON_CURVE
    #: Limited's share of the COPIES of a creature (``creature|mv``) or of
    #: another permanent (``other|mv``), mana value 0..7 (7 for seven or
    #: more), cast on own turn t whose own cast stint is still in play at the
    #: end of own turn t + k, among those whose game reaches it: index t - 1,
    #: then k 0..20 - t (Dan's ruling of 2026-12-01 on E32 and its review:
    #: ``data/stay.json``, written by ``~/mtg/tuner-work/cause-graph/impact/
    #: e32_stay_table.py``, output ``e32-stay-table.txt``; 25 sets, 99.4
    #: million creature and 20.5 million other seen copies, cost-feature
    #: cards and Rooms left out; a mana value under 200,000 seen copies
    #: pooled with its neighbour toward 3: other 0 / 1 and 6 / 7; ``None``
    #: under 200 copies reaching, where :attr:`stay_by_cast_turn` and then the
    #: board's own curve stand). Read by the card's mana value
    #: (:func:`_still_out`). Empty on a board with no such measure.
    stay_by_copy: StayTable = ()
    #: Limited's share of creatures (``creature``) and other permanents
    #: (``other``) still in play k own turns after a cast on own turn t, the
    #: card's ID counted, not the copy, and pooled over mana value (E29
    #: v1.1, ``after_arrival.stay_by_cast_turn``: index t - 1, then k 0..12;
    #: ``None`` under 200 casts, where the board's own curve stands). Since
    #: 2026-12-01 read only where :attr:`stay_by_copy` has no cell, and for a
    #: token (its stay is not per seen copy: tokens keep theirs). Empty on a
    #: board with no such measure: its own curves (:func:`_still_out`).
    #: Rocks, mana creatures, lands and planeswalkers keep their own curves.
    stay_by_cast_turn: StayTable = ()
    #: Measured (``m9_presence.py``, ``m9-presence.txt``; the 26 sets'
    #: tidy tables, every game, ``strict_only``): for a narrowing about what
    #: a creature IS, the share of games in which the opponent has a matching
    #: creature in play on a turn from the kill's cast on (E29's cast turns of
    #: a two- or three-mana instant or sorcery), over the same for any
    #: creature (``data/narrowing_presence.json``). Limited's; carried to
    #: Brawl and Commander through ``1 - (1 - p)^opponents``, stated.
    presence: tuple[tuple[str, float], ...] = _PRESENCE
    #: Measured on limited, six sets pooled (E20:
    #: ``~/mtg/tuner-work/cause-graph/impact/combat_shares.py``, pooled by
    #: ``combat_pool.py`` into ``combat-shares.txt``; 29.1 million attackers,
    #: 64.5 million creature-turns, creatures matched by card id; each
    #: player's empty last turn dropped, ``replay_turns.py``: the user's on
    #: the draw, the opponent's on the play, so blocks went from 0.09 to 0.10
    #: and the other three held): the share of attackers
    #: that are blocked; the share of a player's creatures that block on an
    #: opponent's turn; and the two shares a card held until combat finds,
    #: the share of a player's creatures able to attack that do on a turn
    #: they attack, and the share of a player's creatures that block on a
    #: turn they are attacked. Brawl's and Commander's are limited's, stated
    #: (Dan's decision, 2026-11-30, after seeing the engine's: E24 section B2,
    #: ``~/mtg/tuner-work/cause-graph/impact/e24_measure.py``,
    #: ``e24-measure-commander.txt`` / ``-brawl.txt``, measures the pilot,
    #: which attacks more and blocks about half as often per round as
    #: limited's players: a creature blocks 0.039 / 0.035 a round against
    #: 0.10, an attacker is blocked 0.089 / 0.107 of the time against 0.25,
    #: and 0.090 / 0.121 of a player's creatures block in a round they are
    #: attacked against 0.21; on a turn with an attack, 0.70 / 0.73 of the
    #: able creatures attack, as limited's 0.69).
    blocked: float = 0.25
    blocks: float = 0.1
    attacking_in_an_attack: float = 0.69
    blocking_in_an_attack: float = 0.21
    #: Stated, not measured: the share of creatures with a counter of a kind
    #: a filter names ("with a -1/-1 counter on it"; "without a fate
    #: counter" is the rest).
    with_counter: float = 0.2
    #: Stated, not measured (Dan's decision, 2026-11-29: "Count a share of
    #: them as creatures"): how often an edict whose victim picks among
    #: permanents that are no creature ("sacrifices a permanent" — Zoyowa
    #: Lava-Tongue; ``DeathLink.spares``) takes a creature.
    victim_creature: float = 0.25
    #: The share of creatures a kill of no fixed size is big enough for (X
    #: damage, damage equal to a creature's power), and a fight's own (Dan's
    #: decision, 2026-11-30, from E15 corrected). Measured per cast over six
    #: sets, on the turns a player cast exactly that card and every ability
    #: that turn was its own (``~/mtg/tuner-work/cause-graph/impact/
    #: kills_per_cast_v2.py``, ``e15_recheck.py``, ``e15-recheck.txt``): the
    #: removals measured against the number with this share at 1, weighted by
    #: casts, 1.00 for 23 kills of no fixed size and 0.83 for six fights
    #: (Bushwhack 0.46, Hivespine Wolverine 0.61, Plow Through 0.75). Until
    #: 2026-11-30 a fight took the unsized 0.97: E15's rule had dropped every
    #: cast whose own trigger went off, and its two fight spells read 1.03.
    unsized: float = 1.0
    fight: float = 0.83
    #: The one value every condition reads (the owner's rulings of
    #: 2026-12-02, ADR-0070's amendment "one value for every condition"): the
    #: share of an effect's unconditional yield one cast delivers when a
    #: stated condition gates it, whoever's the condition is (the
    #: controller's own, another player's, a state of the game, a flip, a
    #: creature of yours given up, an additional cost), and how often another
    #: player lets an optional loss happen. It MULTIPLIES the rest of the
    #: number, the :attr:`kill_level` of a timed kill included. Measured by
    #: E39 on limited, carried to every other use and board; read from
    #: ``data/general_inputs.json`` (``condition``), never typed here. The
    #: removal and mana numbers read it here; the card-draw number reads the
    #: same entry from the file (``draw_impact._condition``), not the board.
    #: The unit gap: E39 measured it against a kill's level by the cast's
    #: timing (0.915 on a turn with no attack, 1.000 on an attack turn) and
    #: the removal number multiplies it by the flat :attr:`kill_level`, so a
    #: conditional timed kill reads about 5% low and a raid card about 9% low
    #: (``drafts/review-e39.md`` F4); left so, under the owner's bar for a
    #: measured input.
    conditional: float = _CONDITION
    #: Stated: the share of your mana an ability may take each turn, read now
    #: only where the measured use rate does not reach (:attr:`use_grid`): an
    #: ability with an X in its cost, one activated from the hand, a land's
    #: {T}-only ability.
    spare_mana: float = 0.5
    #: How often a repeatable activated ability is used, per turn its card is
    #: out (Dan's rulings of 2026-11-30, E28 v5.1, in place of
    #: :attr:`spare_mana`; read by :meth:`use_rate`): ``use_grid`` the share
    #: of turns with a use by mana cost and mana left after paying it,
    #: ``use_free`` an ability with no mana cost by its cost's kind,
    #: ``uses_when_used`` the uses on a turn with one. Limited's, measured;
    #: carried to Brawl and Commander, stated (the ceiling near a third
    #: included). ``your_mana``: the mana you have on your own turn N, each
    #: board's own, in E24's definition: the mana your untapped sources could
    #: make at the start of your turn N + 1, lands and mana permanents
    #: (limited: E29 v1.1 section D, ``data/arrival.json``; Brawl and
    #: Commander: ``e24-measure-brawl.txt`` / ``-commander.txt`` section A).
    use_grid: tuple[tuple[float, ...], ...] = _USE_GRID
    use_free: tuple[tuple[str, float], ...] = _USE_FREE
    uses_when_used: tuple[tuple[str, float], ...] = _USES_WHEN_USED
    your_mana: tuple[float, ...] = _YOUR_LANDS
    #: Recorded, read by neither number while decision 3 is on hold: index N
    #: (1 to 5, 5 standing for five or more), how often a repeatable
    #: activated ability that asks N mana is used, per round its permanent is
    #: out. Limited's, rough: E25 item 3 over six sets, uses
    #: on your turn and the opponent's next per copy out, one population for
    #: every cost bucket: repeatable abilities that ask mana, a {T} in the
    #: cost kept, no Equip, none that sacrifices or exiles its card, none
    #: once only or from a graveyard: 0.193 / 0.134 / 0.162 / 0.139 / 0.088
    #: for 1, 2, 3, 4 and 5 or more mana (``~/mtg/tuner-work/cause-graph/
    #: impact/measured_activations.py`` over ``e25_measure.py``'s per-set
    #: passes, output ``measured-activations.txt``; with every {T} ability
    #: left out it gives E25 v2's 0.161 / 0.119 / 0.164 / 0.137 / 0.084).
    #: Limited's abilities are mostly pumps and card draw, not removal (a
    #: limit). Brawl's and Commander's: limited's shape by cost scaled to the
    #: format's measured rate (stated): E24's activations per permanent with
    #: such an ability per round, from battlefield sources (Commander 0.276,
    #: Brawl 0.213; ``e24_measure.py``, ``e24-measure-commander.txt`` /
    #: ``-brawl.txt``, rough), over limited's rate over every cost (0.138).
    activations: tuple[float, ...] = _ACTIVATIONS
    #: Stated: how often per turn a trigger on any other event goes off (a
    #: spell cast, a creature entering, any player's or an opponent's creature
    #: dying, a sacrifice, life gained, a permanent of yours that may be no
    #: creature leaving), how often the untap trigger of a card that does not
    #: untap goes off where it is no attack (``DeathLink.untapped_by``), and
    #: the rate of a combat event :meth:`combat_rate` has no share for.
    event_rate: float = 0.5
    #: Index N: a player's own creatures dying (``your_deaths``) and leaving
    #: the battlefield by any route (``your_leaves``) per round of theirs that
    #: ends with their own turn N, the rate a trigger on a creature of yours
    #: dying or leaving goes off at (``DeathLink.rate_event``; Dan's decision,
    #: 2026-11-30); past the table, its last value. Limited's measured by
    #: turn over six sets, the rounds from turn 2 (E25 item 4: dying 0.313 a
    #: round pooled, leaving 0.397; ``~/mtg/tuner-work/cause-graph/impact/
    #: e25_measure.py``, ``e25-04-own-creatures-leaving.txt``, tokens
    #: included). Commander's and Brawl's are one measured rate a round
    #: (E24: dying 0.473 and 0.202, leaving by any route 0.593 and 0.307;
    #: ``e24_measure.py``, ``e24-measure-commander.txt`` / ``-brawl.txt``).
    your_deaths: tuple[float, ...] = _YOUR_DEATHS
    your_leaves: tuple[float, ...] = _YOUR_LEAVES
    #: The share of its controller's turns a creature able to attack does
    #: (in play since their last turn). Measured on limited (E20, the same
    #: script: 0.42 pooled, 0.35 to 0.47 by set, falling as boards stall; the
    #: phantom last turn dropped, Dan's decision, 2026-11-30: 0.40 with it,
    #: which counted the creatures able to attack on that turn as staying
    #: home); Brawl's and Commander's are limited's, stated (Dan's decision,
    #: 2026-11-30: E24's engine pilot attacks with 0.56 / 0.49 of its able
    #: creatures, a measure of the pilot; section B2 of
    #: ``e24-measure-commander.txt`` / ``-brawl.txt``). It also stands for the
    #: share of a player's creatures that are tapped on the next player's
    #: turn, which the data does not carry: the ones that attacked.
    attack_rate: float = 0.42
    #: The supplies an activation cost spends (``DeathLink.spends``,
    #: :meth:`supply`; Dan's decisions, 2026-11-30), each index N your own
    #: turn N, past a table its last value. ``graveyard_per_turn``: the cards
    #: reaching your graveyard a round; limited's measured by turn, rough (E25
    #: item 5: a spell resolved, a creature died, a card discarded, a
    #: permanent gone; 0.62 a round pooled, about 1.0 from turn 7;
    #: ``~/mtg/tuner-work/cause-graph/impact/e25_measure.py``,
    #: ``e25-05-graveyard.txt``), Commander's 1.04 and Brawl's 1.09, fit (E24,
    #: ``e24_measure.py``, ``e24-measure-commander.txt`` / ``-brawl.txt``).
    #: ``spare_cards``: the cards you can spare from your hand a turn, by the
    #: owner's rule, the land cards in hand past what the curve needs (five
    #: lands in play and in hand together), measured on limited by turn (E25
    #: item 6, ``e25-06-spare-cards.txt``: 0.27 a turn pooled); Brawl's and
    #: Commander's are limited's, stated.
    graveyard_per_turn: tuple[float, ...] = _GRAVEYARD
    spare_cards: tuple[float, ...] = _SPARE_CARDS
    #: Stocks a cost can give up, each the measured count less a kept reserve
    #: (:meth:`supply`): ``your_lands``, the lands you have at the end of your
    #: own turn N (limited E25 item 10, ``e25-10-board-counts.txt``, fit;
    #: Commander and Brawl E24, fit), of which a cost may take only those
    #: past ``lands_kept`` (Dan's decision, 2026-11-30: "a land only past
    #: what the deck's curve needs", five, stated); ``your_life``, your mean
    #: life at the end of your own turn N (limited E25 item 7,
    #: ``e25-07-life.txt``; Commander and Brawl E24, rough, survivors only
    #: past turn 10), of which a cost may take only what is above
    #: ``life_kept``: the winners' lower quartile, the life three quarters of
    #: winners still have at the end of a game (limited: 10 of 20, E25 item
    #: 7; Dan's decision, 2026-11-30: "measure life lost by turn and spare
    #: the rest"; Brawl and Commander keep the same half of their starting
    #: life, stated: no winners' life is measured there).
    your_lands: tuple[float, ...] = _YOUR_LANDS
    lands_kept: float = 5.0
    your_life: tuple[float, ...] = _YOUR_LIFE
    life_kept: float = 10.0
    #: Index N: the share of your own turns N on which a spare land is in hand
    #: for an extra land play (CR 305.2) to put onto the battlefield (Dan's
    #: decision, 2026-11-30: "Measured spare-land share"). Measured on
    #: limited: a land played that turn and another still in hand at its end,
    #: over six sets, the empty last turn of a game that ends on the
    #: opponent's turn with the user on the draw dropped (``~/mtg/tuner-work/
    #: cause-graph/impact/land_stay.py``, ``land-stay.txt``: the one source of
    #: the three spare-land curves; ``mana_measured.py`` prints the same share
    #: to within 0.01 as a check); past the table, its last value. Brawl's and
    #: Commander's are limited's, stated.
    spare_land: tuple[float, ...] = _SPARE_LAND
    #: Index N: the second and third spare land in hand on your own turn N,
    #: for a card that allows two or three extra land plays (Azusa, Lost but
    #: Seeking; Summer Bloom): the share of own turns with a land played and
    #: two, three or more land cards still in hand at the end (Dan's decision,
    #: 2026-11-30, second review). Measured on limited
    #: (``~/mtg/tuner-work/cause-graph/impact/land_stay.py``, ``land-stay.txt``);
    #: Brawl's and Commander's are limited's, stated.
    spare_land_two: tuple[float, ...] = _SPARE_LAND_TWO
    spare_land_three: tuple[float, ...] = _SPARE_LAND_THREE
    #: Index N: the share of your own turns N on which you play a land: the
    #: rate a trigger on a land of yours entering goes off at
    #: (``deaths.watches_your_land_entering``; Dan's decision, 2026-11-30:
    #: "Yes, the measured land-drop rate"). Measured on limited: of the games
    #: with an own turn N (the empty last turn of a game that ends on the
    #: opponent's turn with the user on the draw dropped), the share with a
    #: land played that turn, six sets, 43.8 million own turns
    #: (``~/mtg/tuner-work/cause-graph/impact/land_drop.py``,
    #: ``land-drop.txt``); past the table, its last value. Only land drops:
    #: lands your other cards put onto the battlefield (a fetch, a ramp
    #: spell) are not added (a limit). Brawl's and Commander's are limited's,
    #: stated.
    land_drop: tuple[float, ...] = _LAND_DROP
    #: Index N: the artifacts, enchantments, either, and lands all of your
    #: opponents together control at the end of your own turn N (Dan's
    #: decision, 2026-11-30: "Measure what can be"; the second review: by turn,
    #: and the measured sum over the opponents still in the game, not one
    #: opponent's count times the seats). Commander's and Brawl's measured from
    #: the engine's dumps, limited's from the 17Lands ids typed through the card
    #: pool (a token id the pool lacks, 0.38 a turn, left out: a floor)
    #: (``~/mtg/tuner-work/cause-graph/impact/opponent_permanents.py``,
    #: ``opponent-permanents.txt``); to turn twelve, the last value after.
    their_artifacts: tuple[float, ...] = (
        *(0.0, 0.02, 0.1, 0.21, 0.31, 0.4, 0.47),
        *(0.53, 0.58, 0.62, 0.66, 0.69, 0.72),
    )
    their_enchantments: tuple[float, ...] = (
        *(0.0, 0.01, 0.04, 0.1, 0.18, 0.27, 0.36),
        *(0.44, 0.5, 0.55, 0.58, 0.61, 0.62),
    )
    their_artifacts_or_enchantments: tuple[float, ...] = (
        *(0.0, 0.03, 0.14, 0.31, 0.49, 0.67, 0.83),
        *(0.97, 1.08, 1.17, 1.25, 1.3, 1.34),
    )
    their_lands: tuple[float, ...] = (
        *(0.0, 0.5, 1.5, 2.48, 3.41, 4.25, 4.97),
        *(5.6, 6.14, 6.61, 7.05, 7.45, 7.84),
    )
    #: Index N: counts at the end of your own turn N a link's amount reads
    #: (Dan's decision, 2026-11-30: "counts the board did not carry"; the
    #: mana number's ``ManaLink.counts``): the cards in one opponent's hand,
    #: and the greatest power among your creatures and among all creatures
    #: on the turns there is one (``mana_impact._amount`` weighs in the turns
    #: with none from the spread, unless the card is itself a creature that is
    #: out). Limited's measured by turn, fit (E25 item 10: printed power;
    #: ``~/mtg/tuner-work/cause-graph/impact/e25_measure.py``,
    #: ``e25-10-board-counts.txt``); Commander's and Brawl's from E24, rough
    #: (the hands by turn; the greatest power one pooled figure, Commander
    #: 4.42 and Brawl 2.96 for yours, 5.47 and 3.36 for all;
    #: ``e24_measure.py``, ``e24-measure-commander.txt`` / ``-brawl.txt``).
    #: Your lands by turn are ``your_lands``.
    their_hand: tuple[float, ...] = (
        *(7.0, 6.27, 5.82, 5.08, 4.31, 3.57, 2.92, 2.38),
        *(1.98, 1.7, 1.51, 1.39, 1.31, 1.26, 1.24),
    )
    #: The share of LAND cards in an opponent's hand, the board's stated deck mix
    #: (the coordinator's G263, offer 1 (a), under the owner's decision 88: a
    #: QUICK PASS reading; ``draw_impact.hit_share``): a 40-card limited deck's 17
    #: lands, STATED on every board (Brawl and Commander decks run about as many
    #: lands a card, a little fewer: read there as limited's): the pinned input
    #: ``general_inputs.json`` ``stated.hand_land_share`` (G293.6).
    hand_land_share: float = float(_figure("stated", "hand_land_share", "value"))
    your_greatest_power: tuple[float, ...] = (
        *(0.0, 1.1, 1.69, 2.07, 2.44, 2.79, 3.06, 3.24),
        *(3.35, 3.44, 3.49, 3.53, 3.56, 3.59, 3.61),
    )
    all_greatest_power: tuple[float, ...] = (
        *(0.0, 1.12, 1.79, 2.26, 2.69, 3.11, 3.47, 3.73),
        *(3.91, 4.04, 4.12, 4.18, 4.22, 4.24, 4.27),
    )
    #: Stated, not measured, for the owner (Dan's decision, 2026-11-30:
    #: devotion and any other count the board lacks takes a stated value, not
    #: one): your devotion to a colour (CR 700.5: the mana symbols of that
    #: colour among the mana costs of permanents you control) is read as this
    #: share of your lands at that turn, times the colour's share of the
    #: deck: the mana value you have spent on permanents that stay grows
    #: about as your lands do, and about half of a permanent's mana value is
    #: coloured pips.
    devotion_per_land: float = 0.5
    #: What a land that enters tapped costs, in mana spent on the turn it is
    #: played, against a basic land in the same deck (E25 item 11a, fit:
    #: 377,863 decks; ``~/mtg/tuner-work/cause-graph/impact/e25_measure.py``,
    #: ``e25-11a-tapped-land-turn.txt``), and net of the mana held back and
    #: spent the turn after. Recorded for the land pass; nothing reads it yet.
    #: Brawl's and Commander's are limited's, stated.
    tapped_land_cost: float = 1.09
    tapped_land_net: float = 0.95
    #: Whether a deck holds one copy of each card but basic lands (CR 903.5b
    #: for Commander; Brawl decks are singleton too): a cost that discards
    #: another card of the same name cannot be paid.
    singleton: bool = False
    #: Of one player's creatures, those the other instructions of the use take: what a
    #: further target of it finds (:func:`taken_beside`), and the one that an edict's
    #: own card is on and it spares (:func:`_edict_takes`). 0 but in those two reads.
    taken: int = 0
    #: What a repeating source's size is read at where it is a count that can be none
    #: and that no file holds (:func:`size_unread`): nothing for a figure, which then
    #: has none and says so, ONE where the question is whether a card removes at all
    #: (:func:`as_a_label`). 0 but in those reads.
    size_unread_at: int = 0
    #: The share of games that see a second copy of a card the deck runs
    #: (drawn or in the opening hand), where the deck may hold one: what a
    #: cost discarding another card of the same name is paid in (grandeur —
    #: Skoa, Embermage). Limited's uncommons, 0.029 (rares 0.010, mythics
    #: 0.005, Skoa itself 0.024; 17Lands' strict games of 26 sets:
    #: ``~/mtg/tuner-work/cause-graph/impact/second_copy.py``,
    #: ``second-copy.txt``); no board of four copies a card is modelled.
    second_copy_seen: float = 0.029

    def second_copy(self) -> float:
        """The chance a cost needing a second copy of the card can be paid:
        none in a singleton deck (CR 903.5b), else :attr:`second_copy_seen`."""
        return 0.0 if self.singleton else self.second_copy_seen

    @property
    def turns(self) -> float:
        """Your own turns in a game, on average."""
        return sum(self.reaches[1:])

    def your_creatures_leaving(self, event: str, turn: int) -> float:
        """How many of your creatures die (``event`` ``"dies"``) or leave the
        battlefield (``"leaves"``; ``aimed.LEAVES_ALIVE``: but does not die) in the
        round that ends with your turn
        ``turn`` (:attr:`your_deaths`, :attr:`your_leaves`)."""
        if event == aimed.LEAVES_ALIVE:
            dying = self.your_creatures_leaving("dies", turn)
            return max(0.0, self.your_creatures_leaving("leaves", turn) - dying)
        table = self.your_deaths if event == "dies" else self.your_leaves
        return table[min(max(turn, 0), len(table) - 1)]

    @property
    def removal_line(self) -> float:
        """The removal row's line on this board: :attr:`removal_fraction` of
        what a plain kill spell takes with no level (:func:`plain_kill`: the
        line does not move with :attr:`kill_level`), to two places."""
        return round(self.removal_fraction * plain_kill(self), 2)

    def on_turn(self, table: tuple[float, ...], turn: int) -> float:
        """A by-turn table's value on your turn ``turn`` (past it, its last
        value)."""
        return table[min(max(turn, 0), len(table) - 1)]

    def mean_power(self, table: tuple[float, ...] | None = None) -> float:
        """A creature's mean printed power, from :attr:`power_at_most` (the
        share of creatures of power N or less; past the table, its last
        bucket's power); or the mean of another such table (toughness)."""
        table = self.power_at_most if table is None else table
        mean = 0.0
        below = 0.0
        for power, share in enumerate(table):
            mean += power * (share - below)
            below = share
        return mean + len(table) * (1.0 - below)

    def use_turn_share(self, kind: str, cost: int = 0, left: float = 0.0) -> float:
        """The share of turns out on which an activated ability of ``kind``
        (``deaths.ability_use_kind``) is used at least once: for ``mana``,
        the grid's cell for its ``cost`` and the mana ``left`` after paying
        it, read between two cells where ``left`` falls between them, none
        when the mana is short; else the kind's rate."""
        kind = five_colours.plain(kind)
        if kind not in ("mana", "mana_tap"):
            # another cost with a {T}: the other-cost rate
            return dict(self.use_free).get(kind.removesuffix("_tap"), 0.0)
        if left < 0:
            return 0.0
        row = self.use_grid[min(max(cost, 1), len(self.use_grid)) - 1]
        low = min(int(left), len(row) - 1)
        high = min(low + 1, len(row) - 1)
        frac = min(1.0, left - low) if high > low else 0.0
        return row[low] * (1 - frac) + row[high] * frac

    def uses_on_a_used_turn(self, kind: str, cost: int = 0) -> float:
        """The uses on a turn with a use (:attr:`uses_when_used`); one where
        the cost taps the permanent ({T}: "a permanent that's already tapped
        can't be tapped again to pay the cost", CR 107.5)."""
        kind = five_colours.plain(kind)
        if kind.startswith("tap_") or kind.endswith("_tap"):
            return 1.0
        key = kind if kind != "mana" else ("4+" if cost >= 4 else str(max(cost, 1)))
        return dict(self.uses_when_used).get(key, 1.0)

    def use_rate(self, kind: str, cost: int = 0, left: float = 0.0) -> float:
        """Uses per turn out: :meth:`use_turn_share` times
        :meth:`uses_on_a_used_turn`."""
        return self.use_turn_share(kind, cost, left) * self.uses_on_a_used_turn(
            kind, cost
        )

    def land_drop_on(self, turn: int) -> float:
        """The share of your turn ``turn`` on which you play a land
        (:attr:`land_drop`; past the table, its last value)."""
        return self.land_drop[min(max(turn, 0), len(self.land_drop) - 1)]

    def spare_land_on(self, turn: int, nth: int = 1) -> float:
        """The share of your turn ``turn`` an ``nth`` spare land is in hand
        (:attr:`spare_land`, :attr:`spare_land_two`, :attr:`spare_land_three`;
        past a table, its last value; past the third, none is counted)."""
        table = {
            1: self.spare_land,
            2: self.spare_land_two,
            3: self.spare_land_three,
        }.get(nth)
        if table is None:
            return 0.0
        return table[min(max(turn, 0), len(table) - 1)]

    def their_permanents(self, types: frozenset[str], turn: int) -> float:
        """The permanents of ``types`` (a set of card types) your opponents
        together control at the end of your own turn ``turn``:
        :attr:`their_artifacts_or_enchantments` for artifacts and enchantments
        together, each other type's count added (creatures: each opponent's
        :attr:`creatures`, times the opponents)."""

        def on(table: tuple[float, ...]) -> float:
            return table[min(max(turn, 0), len(table) - 1)]

        rest = set(types)
        total = 0.0
        if {"Artifact", "Enchantment"} <= rest:
            total += on(self.their_artifacts_or_enchantments)
            rest -= {"Artifact", "Enchantment"}
        tables = {
            "Artifact": self.their_artifacts,
            "Enchantment": self.their_enchantments,
            "Land": self.their_lands,
        }
        for kind in rest:
            if kind == "Creature":
                total += self.opponents * self.creatures
            elif kind in tables:
                total += on(tables[kind])
        return total

    def killable(self, amount: float | None) -> float:
        """The share of creatures a damage or toughness route of ``amount``
        kills (CR 704.5g, 704.5f): none for no damage, every creature past
        the measured table."""
        if amount is None:
            return self.unsized
        if amount <= 0:
            return 0.0
        table = self.toughness_at_most
        low = int(amount)
        frac = amount - low

        def at(n: int) -> float:
            return table[n] if n < len(table) else 1.0

        # a counted amount read on the board (``DeathLink.count_size``) falls
        # between two sizes: between their shares
        return at(low) if frac == 0 else at(low) * (1 - frac) + at(low + 1) * frac

    def names(self, narrowed: tuple[str, ...]) -> float:
        """The share of creatures on the battlefield a link's narrowing names
        (``DeathLink.narrowed``): each token's share, multiplied; a token the
        number has no reading for takes :meth:`_unread_share`; a
        ``DistinctFrom`` beside the same name none (:func:`as_read`)."""
        share = 1.0
        for token in as_read(narrowed):
            one = self._names_one(token)
            share *= self._unread_share(token) if one is None else one
        return share

    def _unread_share(self, token: str) -> float:
        """The share a token the number has no reading for takes:
        :attr:`other_narrowing` (stated), save the same name as the target
        (:data:`~mtg_utils._card_ir.crosswalk.reads.SAME_NAME_PREDICATE`, CR
        201.2a) on a singleton board (:attr:`singleton`, CR 903.5b, 903.12a),
        where no two cards of a deck share a name and creatures that share one
        are tokens (CR 111.4) or copies: there the board's own :attr:`token`
        share, CARRIED (an upper bound, :meth:`names_carried`; the owner's
        ruling of 2026-12-14). Still no reading (:meth:`reads` is False): the
        whitelist and the timed sweep keep it out. One whose presence on a board is
        measured (a land creature: Bumi Bash) at the share that finds one so often:
        the curve ``1 - (1 - s)^k`` turned round, on either side's creatures."""
        if token == SAME_NAME_PREDICATE and self.singleton:
            return self.token
        found = dict(self.presence).get(token)
        if found is not None:
            return 1 - (1 - found) ** (1 / self.timed_named_k)
        return self.other_narrowing

    def names_carried(self, narrowed: tuple[str, ...]) -> bool:
        """Whether a narrowing's share is carried from another figure as a
        bound (:meth:`_unread_share`: the same name as the target on a
        singleton board, at the board's :attr:`token` share)."""
        return self.singleton and SAME_NAME_PREDICATE in narrowed

    def timed_names(self, narrowed: tuple[str, ...]) -> tuple[float | None, float]:
        """A timed kill's narrowing: the chance a creature it names is there
        to aim at, over a plain kill (:meth:`narrowing_basis`, the first
        value); ``None`` for main's share reading. The second value is the
        share left to the board's names (1)."""
        return self.narrowing_basis(narrowed)[0], 1.0

    def narrowing_basis(self, narrowed: tuple[str, ...]) -> tuple[float | None, str]:
        """A timed kill's narrowing and what it rests on (Dan's rulings of
        2026-11-30, "Measured by kind" and on M7, and of 2026-12-01,
        "Measured presence for identity kinds"), token by token:

        - ``"figure"``: a kind with its own measured per-game figure f
          (:attr:`timed_named`, at most 1); any of several kinds whose shares together
          reach the whole board, at the largest figure of them, a floor (stated): one
          of them is there no less often than that one alone ("attacking, blocking, or
          tapped creature" - Sonar Strike: ``Tapped``'s);
        - ``"presence"``: what a creature IS (colour, colour count, creature
          type, keyword, supertype, card type, an "or" of them, measured as
          the or), the measured presence p of a matching opposing creature
          over any creature (:attr:`presence`, ``m9_presence.py``); a creature token
          on limited, where the decks that make them make several, by the counted
          share of own turns that hold one (:func:`_token_there`);
        - ``"curve"``: a size bound or another kind with a measured share s,
          ``1 - (1 - s)^k`` (:attr:`timed_named_k`, fitted);
        - ``"stated"``: a share resting on a stated default that presence
          does not cover reads main's share (INTERIM, the sixth review);
        - ``"combat"``: a creature in combat, main's share (its kills are
          logged as combat kills).

        With several opponents f, p and the curve take the opponents'
        boards together: ``1 - (1 - x)^opponents``, the curve
        ``1 - (1 - s)^(k x opponents)`` (stated). Several narrowings take
        the smaller. ``(None, "none")`` names no narrowing; a token naming
        every creature is none (a ``DistinctFrom`` beside the same name,
        :func:`as_read`)."""
        figures = dict(self.timed_named)
        presence = dict(self.presence)
        found: float | None = None
        basis = "none"
        for token in as_read(narrowed):
            share = self.names((token,))
            measured = figures.get(narrowing_kind(token))
            if share >= 1.0:
                kinds = _any_of(token)
                measured = max((figures[k] for k in kinds if k in figures), default=1.0)
                if measured >= 1.0:
                    continue
            if token in _COMBAT_STATES or token.partition(":")[0] in _COMBAT_NARROWINGS:
                return None, "combat"
            if measured is not None:
                measured = self._at_its_bound(token, min(1.0, measured))
                got, why = 1 - (1 - measured) ** self.opponents, "figure"
            elif token in presence and _identity(token):
                got, why = 1 - (1 - presence[token]) ** self.opponents, "presence"
            elif token == "Token" and (there := _token_there(self)) is not None:
                got, why = there, "presence"
            elif self.names_stated((token,)):
                # INTERIM (the sixth review): a share on a stated default
                # presence does not cover lifts no kill over a line
                return None, "stated"
            elif self.names_carried((token,)):
                # a carried bound in place of the stated default: no more
                # than the stated default it stands for
                return None, "carried"
            else:
                got = 1 - (1 - share) ** (self.timed_named_k * self.opponents)
                why = "curve"
            if found is None or got < found:
                found, basis = got, why
        return found, basis

    def _at_its_bound(self, token: str, measured: float) -> float:
        """A size kind's ``measured`` figure at ``token``'s own bound, where it was
        measured on another (:data:`TIMED_NAMED_ON`): the curve of a kind with a share
        (``1 - (1 - s)^k``) through the measured bound, so "power 5 or greater"
        (Selesnya Charm) finds its creature less often than "power 4 or greater"."""
        on = TIMED_NAMED_ON.get(narrowing_kind(token), token)
        share, base = self._names_one(token), self._names_one(on)
        if on == token or not share or not base or max(share, base, measured) >= 1:
            return measured
        return 1 - (1 - measured) ** (math.log1p(-share) / math.log1p(-base))

    def names_stated(self, narrowed: tuple[str, ...]) -> bool:
        """Whether a narrowing's share rests on a stated default (the share
        of one creature type or keyword, :attr:`one_subtype`; one the board
        has no share for, :attr:`other_narrowing`): the share moves when
        they do."""
        moved = replace(self, one_subtype=0.37, other_narrowing=0.73)
        return any(
            abs(self.names((t,)) - moved.names((t,))) > 1e-12 for t in as_read(narrowed)
        )

    def reads(self, narrowed: tuple[str, ...]) -> bool:
        """Whether the number has a reading for every token of a narrowing
        (none falls to :meth:`_unread_share`): the narrowing test of the
        conservative rule's whitelist."""
        return all(self._names_one(token) is not None for token in as_read(narrowed))

    def _names_one(self, token: str) -> float | None:
        """One narrowing token's share, or ``None`` where the number has no
        reading for it."""
        kind, _, rest = token.partition(":")
        if kinds := _any_of(token):
            # one of several narrowings (an ``Or`` of them): at most their sum
            parts = [self._names_one(part) for part in kinds]
            if any(part is None for part in parts):
                return None
            return min(1.0, sum(p for p in parts if p is not None))
        fixed = {
            "Token": self.token,
            "NonToken": 1 - self.token,
            "HasColor": self.one_colour,
            "NotColor": 1 - self.one_colour,
            "Subtype": self.one_subtype,
            # "of the chosen type" names one creature type as surely as a
            # printed one does
            "IsChosenCreatureType": self.one_subtype,
            "Tapped": self.attack_rate,
            "Untapped": 1 - self.attack_rate,
            # a card that names an attacking or a blocking creature is held
            # until there is an attack; with several opponents it can wait
            # for whichever attack suits it, so every opponent's creatures
            # count at these shares (stated for Commander)
            "Attacking": self.attacking_in_an_attack,
            # one that attacked this turn, read as an attacking one
            # (:data:`_ATTACKED`)
            "AttackedThisTurn": self.attacking_in_an_attack,
            "Blocking": self.blocking_in_an_attack,
            # the creatures in combat with the card: how often it fights is
            # read by ``per_use``, not as a share of the board
            "CombatRelation": 1.0,
            # all but one creature its player chose: the one kept is theirs
            # (stated), so every opposing creature
            "Not:chosen": 1.0,
            # all but the creature the card is on: one permanent, as "another" leaves
            # out one, and no kind the rest must be
            ALL_BUT_ITS_HOST: 1.0,
            "Historic": self.historic,
            "NotHistoric": 1 - self.historic,
            "EnteredThisTurn": self.entered_this_turn,
            "EnteredThisTurn:Yours": self.entered_this_turn_yours,
            "ControlledContinuouslySinceTurnBegan": self.controlled_since_turn_began,
            "ManaValueParity:Even": self.even_mana_value,
            "ManaValueParity:Odd": 1 - self.even_mana_value,
            # a parity the player picks ("Choose odd or even" — Extinction
            # Event): the larger measured share (stated)
            "ManaValueParity:Chosen": max(
                self.even_mana_value, 1 - self.even_mana_value
            ),
        }
        if token in fixed:
            return fixed[token]
        if kind == "Subtype" and "|" in rest:
            # any of several creature types ("an Assassin, Mercenary, Pirate,
            # Rogue, or Warlock"): each type's share added
            return min(1.0, len(rest.split("|")) * self.one_subtype)
        if kind in fixed:
            return fixed[kind]
        if kind == PARTNER:
            # one that fought a legendary creature this turn: a block has two sides, so
            # as many as block, and of their partners the share of the kind (stated: a
            # kind blocks and is blocked as often as any)
            of_kind = 1.0
            for asked in filter(None, rest.split("&")):
                share = self._names_one(asked)
                if share is None:
                    return None
                of_kind *= share
            return self.blocking_in_an_attack * of_kind
        if kind in ("WithKeyword", "WithoutKeyword"):
            has = self.flying if rest == "Flying" else self.one_subtype
            return has if kind == "WithKeyword" else 1 - has
        if kind in ("HasSupertype", "NotSupertype") and rest == "Legendary":
            return self.legendary if kind == "HasSupertype" else 1 - self.legendary
        if kind == "NotSupertype" and rest == "Basic":
            return 1.0  # no creature card is printed basic
        if kind == "Counters":
            return self._counters(rest)
        if kind == "ColorCount":
            # "that's one or more colors" (Ugin, the Spirit Dragon),
            # "multicolored", "colorless", "monocolored": the measured shares
            # of none, one and two or more colours
            return self._colours(rest)
        if kind == "Type":
            # a creature that is also an artifact or an enchantment ("target
            # artifact creature"); a land creature has no share here
            return {"Artifact": self.artifact, "Enchantment": self.enchantment}.get(
                rest
            )
        if kind == "Non":
            # "nonartifact" leaves out artifact creatures, "nonenchantment"
            # enchantment creatures; a creature is no land or planeswalker to
            # begin with; "non-Demon" leaves out one creature type.
            if rest == "Artifact":
                return 1 - self.artifact
            if rest == "Enchantment":
                return 1 - self.enchantment
            return 1.0 if rest in _CARD_TYPES else 1 - self.one_subtype
        table = {
            "Cmc": self.mana_value_at_most,
            "Power": self.power_at_most,
            "Toughness": self.toughness_at_most,
        }.get(kind)
        comparator, _, number = rest.partition(":")
        if table is not None and number.lstrip("-").isdigit():
            return _compared(table, comparator, int(number))
        if table is not None and number == "X":
            # the X the player picks ("Destroy target creature with mana
            # value X" — Disembowel): picked to fit the creature
            return 1.0
        if table is not None and number == "chosen":
            # a number its player picks (Expel the Interlopers): the best
            # choice for the opponents' side, all of them under an upper
            # bound; a lower one at the least it can be, every creature but
            # those at 0 (stated: the player's own creatures are not weighed)
            if comparator in ("LE", "LT"):
                return 1.0
            return 1.0 - table[0]
        if table is not None and number == "target":
            # the power of a creature its player targets (Fell the Mighty:
            # "greater than that creature's power"): the least power among
            # the creatures in play, whose number is the board's mean
            # (rounded), each with the measured share of power N or less
            return self._above_the_least(table, comparator)
        return how_often.stated_share(token, self)

    def _above_the_least(self, table: tuple[float, ...], comparator: str) -> float:
        """The share of creatures above (``GT``) or at least (``GE``) the
        least value among the creatures in play, ``n`` of them (the board's
        mean, rounded), each drawn from ``table`` (the share at N or less):
        sum over m of P(least = m) times the share past m."""
        n = max(1, round(self.creatures_on("any")))

        def at_most(v: int) -> float:
            if v < 0:
                return 0.0
            return table[v] if v < len(table) else 1.0

        share = 0.0
        for m in range(len(table) + 1):
            least = (1 - at_most(m - 1)) ** n - (1 - at_most(m)) ** n
            past = 1 - at_most(m) if comparator == "GT" else 1 - at_most(m - 1)
            share += least * past
        return share

    def _colours(self, rest: str) -> float | None:
        """A colour-count narrowing (``ColorCount:GE:2`` — "multicolored"):
        the measured shares of creatures with no colour, one, and two or
        more; a comparison the three do not settle ("exactly two colors") has
        no reading."""
        comparator, _, number = rest.partition(":")
        if not number.isdigit():
            return None
        n = int(number)
        shares = (
            self.colourless,
            1 - self.colourless - self.multicoloured,
            self.multicoloured,
        )
        # the counts each comparison admits, 2 standing for "two or more"
        admits = {
            "EQ": range(n, n + 1) if n < 2 else None,
            "LE": range(n + 1) if n < 2 else None,
            "LT": range(n) if n <= 2 else None,
            "GE": range(n, 3) if n <= 2 else None,
            "GT": range(n + 1, 3) if n <= 1 else None,
        }.get(comparator)
        if admits is None:
            return None
        return sum(shares[k] for k in admits)

    def _counters(self, rest: str) -> float | None:
        """A counter narrowing (``deaths._narrowing``: ``Counters:EQ:0:fate``,
        ``Counters:GE:1:M1M1``, ``Counters:EQ:0`` with no kind): none of them
        is the creatures without such a counter, one or more those with it."""
        comparator, _, tail = rest.partition(":")
        number, _, _kind = tail.partition(":")
        if not number.isdigit():
            return None
        n = int(number)
        if (comparator, n) in (("EQ", 0), ("LT", 1), ("LE", 0)):
            return 1 - self.with_counter
        if (comparator, n) in (("GE", 1), ("GT", 0)):
            return self.with_counter
        return None

    def supply(self, kind: str, weights: tuple[tuple[int, float], ...]) -> float:
        """How much of a supply an activation cost spends (``deaths.SUPPLIES``)
        the game holds over the turns a card is out (``weights``:
        :func:`turn_weights`, each turn by the share of games reaching it and
        of such permanents still out): the cards put into your graveyard and
        the cards you can spare from hand, each turn's measured flow; the
        lands and the life you can give up, a stock: what is past the reserve
        kept (:attr:`lands_kept`, :attr:`life_kept`) the turn the card
        arrives, plus what comes past it on each later turn it is out (lands
        you play; life only falls, so it gives none). Other untapped
        creatures (``"tapped"``) are no store but a share of turns
        (:meth:`untapped_others`): unbounded here."""

        def on(table: tuple[float, ...], turn: int) -> float:
            return table[min(max(turn, 0), len(table) - 1)]

        flows = {"graveyard": self.graveyard_per_turn, "discard": self.spare_cards}
        if kind in flows:
            return sum(weight * on(flows[kind], turn) for turn, weight in weights)
        stocks = {
            "lands": (self.your_lands, self.lands_kept),
            "life": (self.your_life, self.life_kept),
        }
        if kind not in stocks:
            return math.inf
        table, kept = stocks[kind]
        total = 0.0
        before = None
        for turn, weight in weights:
            past = max(0.0, on(table, turn) - kept)
            total += weight * (past if before is None else max(0.0, past - before))
            before = past
        return total

    def untapped_others(self, needed: int, turn: int | None = None) -> float:
        """The share of your turns you have ``needed`` other untapped creatures
        to tap ("Tap two untapped creatures you control" — Tradewind Rider):
        of your turns with the card itself out (a creature of yours), those
        with ``needed`` more (:attr:`your_spread`)."""
        some = self.at_least("yours", 1, turn)
        return self.at_least("yours", needed + 1, turn) / some if some else 0.0

    def carried(self, turn: int | None = None) -> float:
        """The share of your turns you have a creature to carry an Equipment
        (``DeathLink.hosted``): the measured share with one or more
        (:attr:`your_spread`)."""
        return self.at_least("yours", 1, turn)

    def spread(
        self, side: str, turn: int | None = None, *, out: bool = False
    ) -> tuple[tuple[int, float], ...]:
        """One player's creature counts on ``side`` (``"yours"``, else one
        opponent's) and their shares, on own turn ``turn`` (``None``: every
        turn pooled); with ``out``, given one or more (a creature card of
        yours that is out is one of them)."""
        table = self.your_spread if side == "yours" else self.their_spread
        row = table[0 if turn is None else max(1, min(turn, len(table) - 1))]
        spread = tuple(enumerate(row))
        if out:
            some = sum(share for count, share in spread if count)
            if some:
                spread = tuple((c, share / some) for c, share in spread if c)
        return spread

    def pooled_mean(self, side: str) -> float:
        """One player's mean creature count on ``side`` over every turn
        (:meth:`spread`, pooled)."""
        return sum(count * share for count, share in self.spread(side))

    def mean_on(self, side: str, turn: float) -> float:
        """One player's mean creature count on ``side`` on own turn ``turn``,
        a turn between two read between their means (:meth:`spread`)."""
        low = math.floor(turn)
        frac = turn - low

        def mean(t: int) -> float:
            return sum(count * share for count, share in self.spread(side, t))

        return mean(low) * (1 - frac) + mean(low + 1) * frac

    def at_least(self, side: str, n: int, turn: int | None = None) -> float:
        """The share of turns one player on ``side`` has ``n`` creatures or
        more (:attr:`your_spread`, :attr:`their_spread`)."""
        return sum(share for count, share in self.spread(side, turn) if count >= n)

    def none_named(
        self,
        side: str,
        named: float,
        players: int = 1,
        *,
        out: bool = False,
        turn: int | None = None,
    ) -> float:
        """The chance that none of the creatures ``players`` players on
        ``side`` have is one a use can take, where each is with chance
        ``named`` (a narrowing's share times the share a route is big enough
        for), from the measured spread of counts on own turn ``turn``; with
        ``out``, on the turns a creature card of yours is out, so one of them
        (the spread of yours given one or more)."""
        spread = self.spread(side, turn, out=out)
        one = sum(share * (1.0 - named) ** count for count, share in spread)
        if self.taken:
            # another instruction of the use took some of one player's
            left = sum(
                share * (1.0 - named) ** max(0, count - self.taken)
                for count, share in spread
            )
            return left * one ** (players - 1)
        return one**players

    def _had_by(
        self, players: tuple[tuple[str, int], ...], *, out: bool = False
    ) -> dict[int, float]:
        """How many creatures those ``players`` (``(side, count)``) have together, each
        number at its share (the pooled spread of each player's, summed)."""
        total: dict[int, float] = {0: 1.0}
        for side, count in players:
            spread = self.spread(side, out=out and side == "yours")
            for _ in range(count):
                step: dict[int, float] = {}
                for have, p in total.items():
                    for more, share in spread:
                        step[have + more] = step.get(have + more, 0.0) + p * share
                total = step
        return total

    def divided_over(
        self, players: tuple[tuple[str, int], ...], named: float, damage: float
    ) -> float:
        """How many creatures of those ``players`` have ``damage`` divided among any
        number of them kills, over those the whole of it would kill dealt to one: the
        smallest first, by the counted sizes (``toughness_at_most``). The most it can
        kill: HIGH where its player would sooner have one large one."""
        had = self._had_by(players)
        sizes = tuple(self.toughness_at_most)

        def killed(damage: int, picks: int) -> float:
            each = _smallest_first(sizes, named, damage, picks)
            return sum(share * each(have) for have, share in had.items())

        low, frac = int(damage), damage - int(damage)
        whole = killed(low, low) * (1 - frac) + killed(low + 1, low + 1) * frac
        one = killed(low, 1) * (1 - frac) + killed(low + 1, 1) * frac
        return whole / one if one else 1.0

    def timed_takes(
        self,
        players: tuple[tuple[str, int], ...],
        named: float,
        picks: int,
        *,
        out: bool = False,
    ) -> float:
        """The creatures a use its player times takes, ``picks`` at most: the
        expected ``min(picks, M)``, ``M`` the creatures it can take (each with
        chance ``named``) among those ``players`` (``(side, count)``) have,
        given they have one or more (the pooled spread of each player's
        counts, the players summed). A player holds such a use until there is
        a creature to aim it at (the standing check,
        ``impact/e15-check-measured-values.txt``: plain kill spells read 1.065
        of what they removed per cast with a creature there, enters-trigger
        removal 1.011; ``cast-board.txt``: a plain single-target cast found
        a creature 0.933 of the time),
        so an empty board is no discount; a narrowing still is, read among
        boards that have creatures, never times the chance they have none."""
        total = self._had_by(players, out=out)
        # the shares as measured sum to 1 to rounding
        some = sum(total.values()) - total.get(0, 0.0)
        if some <= 0:
            return 0.0
        expected = 0.0
        for count, share in total.items():
            if not count:
                continue
            expected += share * sum(
                min(picks, m)
                * math.comb(count - self.taken, m)
                * named**m
                * (1 - named) ** (count - self.taken - m)
                for m in range(1, count - self.taken + 1)
            )
        return expected / some

    def named_at_least(
        self, side: str, n: int, named: float = 1.0, turn: int | None = None
    ) -> float:
        """The chance one player on ``side`` has ``n`` or more creatures a
        filter names (each with chance ``named``) on own turn ``turn``."""
        total = 0.0
        for there, share in self.spread(side, turn):
            count = max(0, there - self.taken)
            below = sum(
                math.comb(count, m) * named**m * (1.0 - named) ** (count - m)
                for m in range(min(n, count + 1))
            )
            total += share * (1.0 - below)
        return total

    def past_kept(
        self, side: str, kept: int, named: float = 1.0, turn: int | None = None
    ) -> float:
        """The creatures one player on ``side`` has past the ``kept`` they
        keep, on average, of those a filter names (each with chance
        ``named``), from the measured spread on own turn ``turn``:
        E[max(N - kept, 0)]."""
        total = 0.0
        for count, share in self.spread(side, turn):
            mean = count * named
            short = sum(
                (kept - m)
                * math.comb(count, m)
                * named**m
                * (1.0 - named) ** (count - m)
                for m in range(min(kept, count + 1))
            )
            total += share * (mean - kept + short)
        return max(0.0, total)

    def power_kept_status(self, bound: int, count: int | None = None) -> str:
        """How the reading of a power bound stands on this board, as an input
        of ``data/general_inputs.json`` does: ``measured`` on the board the
        file measured it on, ``carried`` on another (its ``boards`` flag:
        Brawl and Commander) or for a bound other than the measured one
        (``other_bound``), ``stated`` for a count at or past the open last
        row's floor (``past_the_table``). No output reports it yet."""
        data = power_kept_input()
        floor = data["sides"]["noncaster"]["rows"][-1]["floor"]
        if count is not None and count >= floor:
            return str(data["past_the_table"]["status"])
        if bound != data["bound"]:
            return str(data["other_bound"]["status"])
        return str(data["boards"].get(self.name, data["other_bound"]["status"]))

    def combat_rate(self, event: str, *, attacking: bool = True) -> float:
        """How often per round the card's own combat sets off a trigger
        (``deaths.COMBAT_EVENTS``), from the measured combat shares (E20): it
        attacks on :attr:`attack_rate` of your turns, an attacker is blocked
        :attr:`blocked` of the time, and a creature blocks on :attr:`blocks`
        of an opponent's turns. One opponent's turn a round is counted on
        every board (stated for Commander: three opponents each split their
        attacks among three players; E24 measured a Commander player attacked
        0.475 times a round, as limited's 0.47). Limited's shares on every
        board (Dan's decision, 2026-11-30: the engine's measure its pilot).
        Being exerted as it attacks keeps it
        from untapping in your next untap step (CR 701.43a), so at most every
        other attack. With ``attacking`` ``False``, the round a creature that
        can't attack yet has (CR 302.6): only its block's share, since a
        blocker asks no time under its controller's control (CR 509.1a)."""
        attack = self.attack_rate if attacking else 0.0
        blocked, blocks = self.blocked, self.blocks
        return {
            "attacks": attack,
            "becomes_blocked": attack * blocked,
            "blocks": blocks,
            "blocksorbecomesblocked": blocks + attack * blocked,
            "attacksorblocks": min(1.0, attack + blocks),
            "exerted": attack / EXERT_EVERY,
            "damage_player": attack * (1.0 - blocked),
            "damage_creature": blocks + attack * blocked,
        }.get(event, self.event_rate)

    def creatures_on(self, side: Side) -> float:
        """The creatures on ``side``: yours (:attr:`your_creatures`), each
        opponent's for theirs (:attr:`creatures`), both for any."""
        theirs = self.opponents * self.creatures
        return {"yours": self.your_creatures, "theirs": theirs}.get(
            side, self.your_creatures + theirs
        )

    def players(self, side: Side) -> int:
        """The players whose creatures ``side`` names."""
        return {"yours": 1, "theirs": self.opponents}.get(side, self.opponents + 1)


#: The card types a "non-" narrowing can name (CR 205.2a), every other word a
#: subtype.
_CARD_TYPES: frozenset[str] = frozenset(
    {
        "Artifact",
        "Battle",
        "Creature",
        "Enchantment",
        "Instant",
        "Kindred",
        "Land",
        "Planeswalker",
        "Sorcery",
    }
)


def _compared(table: tuple[float, ...], comparator: str, number: int) -> float:
    """The share of creatures whose number meets a comparison, from a table
    whose index N holds the share at N or less."""

    def at_most(n: int) -> float:
        return 0.0 if n < 0 else table[min(n, len(table) - 1)]

    return {
        "LE": at_most(number),
        "LT": at_most(number - 1),
        "GE": 1 - at_most(number - 1),
        "GT": 1 - at_most(number),
        "EQ": at_most(number) - at_most(number - 1),
    }.get(comparator, 0.5)


#: Limited, two players. Measured from 17Lands' public replay data for six
#: Premier Draft sets (FDN, BLB, DFT, DSK, FIN, TDM; 4,914,092 games): how
#: long games last (8.9 of your own turns on average, the empty last turn
#: of a game that ends on the opponent's turn with you on the draw no turn
#: of yours), each side's
#: creatures at the end of the player's turns over all turns (empty boards
#: counted), creatures cast per turn, and the printed toughness of the
#: creatures on the opposing battlefield weighted by the turns each spent
#: there (tokens, a fifth of creature-turns, left out; counters and Auras
#: unread). The narrowing shares are the defaults, measured on the same
#: battlefields.
#: How long a permanent stays in play, measured on limited (E19; see
#: ``Board.survives_creature``).
_SURVIVES_CREATURE: tuple[float, ...] = (
    *(1.0, 0.741, 0.605, 0.502, 0.421, 0.356),
    *(0.305, 0.266, 0.237, 0.216, 0.2),
)
_SURVIVES_OTHER: tuple[float, ...] = (
    *(1.0, 0.824, 0.746, 0.693, 0.646, 0.601),
    *(0.558, 0.516, 0.476, 0.441, 0.409),
)


def _at_a_steady_rate(leaves: float) -> tuple[float, ...]:
    """A stay curve from one leave rate a round: the share still in play
    after 0 to 10 rounds. The engine's board dumps carry no identity, so a
    creature cannot be followed there; the flow can: of the creatures a
    player has at the end of their own turn, those still there at the end of
    their next are the creatures then, less the ones that arrived in between
    (E20: ``~/mtg/tuner-work/cause-graph/impact/engine_survival.py``, output
    ``engine-survival.txt``). That gives one rate. Limited's followed curve
    is steeper in the first turn and flatter after."""
    return tuple(round((1.0 - leaves) ** rounds, 3) for rounds in range(11))


#: Of the creatures a player has at the end of their own turn, about a
#: quarter are gone by the end of their next in 198 four-player Commander
#: games of phase's engine, and about a sixth in 215 two-player Brawl games
#: (E20). With no identity in the dumps the rate is a range, by what is
#: assumed of creatures that arrive and leave between two counts: 0.21 to
#: 0.29 in Commander and 0.10 to 0.20 in Brawl. The figures used, 0.25 and
#: 0.17, are the ones an independent re-derivation settled on. Limited's
#: followed first step is 0.29. The pilot is weak, so real tables likely
#: remove more. Other permanents' arrivals are not in the dumps, so their
#: curve stays limited's, stated.
_BRAWL_SURVIVES_CREATURE = _at_a_steady_rate(0.17)
_COMMANDER_SURVIVES_CREATURE = _at_a_steady_rate(0.25)

LIMITED = Board(
    name="limited",
    # E29 v1.1 (``data/arrival.json``): measured arrival, the stay by cast
    # turn, and the mana by turn with mana permanents in E24's definition;
    # the stay per copy by mana value (``data/stay.json``, Dan's ruling of
    # 2026-12-01), E29's stay behind it
    arrival=_arrival_of("limited", "measured (E29 v1.1)"),
    stay_by_copy=_stays_by_copy(),
    stay_by_cast_turn=_stays_by_cast_turn(),
    your_mana=tuple(_ARRIVAL_DATA.get("limited_mana") or _YOUR_LANDS),
    # The phantom last turn dropped (Dan's decision, 2026-11-30;
    # ``impact/board_counts.py``, ``board-counts.txt``: reaches and both
    # creature counts; ``arrivals.py``, ``arrivals.txt``). Before: reaches
    # 0.853 at 7 and 0.546 at 9, 1.56 and 2.04 creatures, 0.55 arrivals.
    reaches=(
        *(1.0, 1.0, 1.0, 0.999, 0.994, 0.976, 0.924, 0.819, 0.669, 0.506, 0.359),
        *(0.242, 0.158, 0.1, 0.063, 0.039, 0.024, 0.015, 0.009, 0.006, 0.004),
    ),
    survives_creature=_SURVIVES_CREATURE,
    survives_other=_SURVIVES_OTHER,
    opponents=1,
    creatures=1.61,
    your_creatures=2.1,
    arrivals=0.56,
    # E25 item 8 (fit; a Poisson of the same mean gave no creature 0.12 of the
    # time against 0.19 measured for yours, 0.20 against 0.30 for theirs)
    your_spread=spreads.LIMITED_YOURS,
    their_spread=spreads.LIMITED_THEIRS,
    toughness_at_most=(0.0, 0.27, 0.54, 0.8, 0.94, 0.98, 0.99, 1.0),
    # Measured: 0.42 of a 40-card deck.
    cards_seen=16.8,
    # The removal line was fitted to the measured counts (Dan's decision,
    # 2026-11-28): every card players evidently use as removal (111 of 116
    # measured above the per-cast noise) had a number of 0.21 or more, a
    # line of 0.2. A plain kill spell, timed (``timed``: cast with a target
    # there), takes 1.00 on this board, so the line is 0.20 of one (the
    # coordinator's reading, 2026-12-01). The sweeps measured to take about
    # two creatures have 0.78 or more where the narrow ones have 0.42.
    removal_fraction=0.2,
    wipe_line=0.75,
    # Measured (E18): a deck expecting under one removal a game loses win
    # rate in every set, and the gain is in by two.
    removal_floor=2.0,
)

#: Brawl, two players. Its game length is set from Untapped's Arena data
#: (``data/board_length.json``, slice L of 2026-12-17): the cards a Historic
#: Brawl game shows, measured, and the own turns they allow with no extra
#: draws, an UPPER BOUND (stated; the owner's decision 43), the engine's
#: game-end shape squeezed in time to it. Standard Brawl reads Historic
#: Brawl's figures, carried. The rest is measured from 216 two-player games of
#: phase's engine between nine Competitive Brawl ladder lists under its
#: Historic Brawl rules (E17): each side's creatures at the end of each of
#: your turns, the creatures a player puts onto the battlefield in a turn,
#: the share that are tokens and the creatures' current toughness (to 20,
#: ``impact/toughness_tail.py``). The pilot is weak and favours creature
#: lists, and eleven of the twenty lists could not be played. The lines and
#: the floor are limited's, the other two-player board.
_BRAWL_LENGTH = board_length("brawl")

BRAWL = Board(
    name="brawl",
    # E29 v1.1's model re-run at Untapped's length (``brawl_length.py``),
    # each row's level fitted to Untapped's Historic Brawl end-of-game
    # share cast given seen (``brawl_hold.py``: one factor per kind and mana
    # value, ``data/arrival.json``'s ``level`` block), limited's shape kept
    arrival=_arrival_of(
        "brawl",
        "fitted: end share measured on Historic Brawl, limited's shape carried",
    ),
    reaches=tuple(float(x) for x in _BRAWL_LENGTH["reaches"]),
    survives_creature=_BRAWL_SURVIVES_CREATURE,
    survives_other=_SURVIVES_OTHER,
    opponents=1,
    creatures=1.36,
    your_creatures=1.92,
    arrivals=0.71,
    # E24 (rough): the engine dumps, every count kept
    your_spread=spreads.BRAWL_YOURS,
    their_spread=spreads.BRAWL_THEIRS,
    toughness_at_most=(
        *(0.0, 0.37, 0.65, 0.79, 0.85, 0.92, 0.95, 0.96, 0.97, 0.97),
        *(0.98, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99, 0.99),
        0.99,
    ),
    token=0.26,
    their_artifacts=(
        *(0.0, 0.04, 0.14, 0.24, 0.27, 0.32, 0.34),
        *(0.35, 0.39, 0.44, 0.48, 0.43, 0.51),
    ),
    their_enchantments=(
        *(0.0, 0.01, 0.02, 0.04, 0.11, 0.17, 0.22),
        *(0.24, 0.28, 0.31, 0.33, 0.29, 0.36),
    ),
    their_artifacts_or_enchantments=(
        *(0.0, 0.05, 0.15, 0.28, 0.38, 0.49, 0.57),
        *(0.6, 0.66, 0.74, 0.81, 0.72, 0.86),
    ),
    their_lands=(
        *(0.0, 0.51, 1.51, 2.5, 3.44, 4.33, 4.88),
        *(5.45, 6.2, 7.04, 7.73, 8.14, 9.12),
    ),
    singleton=True,
    # E24, battlefield sources (rough): limited's shape scaled (stated)
    activations=_scaled_activations(0.213),
    # E24's Kaplan-Meier planeswalker stay (rough), continued past five turns
    # at its last step
    survives_planeswalker=(1.0, 0.674, 0.469, 0.357, 0.271, 0.181),
    # E24 (fit): own creatures dying and leaving per round
    your_deaths=(0.202,),
    your_leaves=(0.307,),
    # Measured: Untapped's Historic Brawl cards seen a game
    cards_seen=float(_BRAWL_LENGTH["cards_seen"]),
    # E24 (fit): cards to your graveyard a round; your lands by own turn
    graveyard_per_turn=(1.09,),
    your_lands=(
        *(0.0, 1.02, 2.03, 3.02, 4.0, 4.97, 5.77, 6.61),
        *(7.33, 8.17, 9.21, 9.87, 10.53, 12.05, 12.0),
    ),
    # E24 (``e24-measure-brawl.txt`` section A): the mana your untapped
    # sources could make at the start of your turn N + 1, read as turn N's
    your_mana=(
        *(0.0, 1.06, 2.21, 3.34, 4.42, 5.49, 6.46, 7.31),
        *(7.99, 8.81, 9.6, 10.17, 11.51, 11.65, 15.95),
    ),
    # E24 (rough, survivors only past turn 10): mean life by own turn; half
    # the starting life of a two-player Brawl game kept (CR 103.4d: 25),
    # stated
    your_life=(
        *(25.0, 24.9, 24.7, 24.2, 23.2, 21.9, 20.4, 19.1),
        *(17.6, 16.2, 15.5, 15.7, 15.0, 16.8, 16.1),
    ),
    life_kept=12.5,
    # E24 (rough): one opponent's hand at the end of your turn; the greatest
    # power on turns with a creature, pooled
    their_hand=(
        *(7.0, 5.98, 5.45, 4.81, 4.16, 3.46, 3.03, 2.77),
        *(2.77, 2.78, 2.74, 2.81, 3.0, 2.8, 2.65),
    ),
    your_greatest_power=(2.96,),
    all_greatest_power=(3.36,),
    removal_fraction=LIMITED.removal_fraction,
    wipe_line=LIMITED.wipe_line,
    removal_floor=LIMITED.removal_floor,
)

#: Commander, four players. Measured from four-player games of phase's engine
#: between printed precons: game length from 1,339 of them (10.5 of your own
#: turns on average), and from 199 with every board logged at each turn's
#: end, the creatures you and one opponent have at the end of your turn, the
#: creatures a player puts onto the battlefield in a turn (cast or made), the
#: share that are tokens, and the creatures' current toughness (counters and
#: continuous effects counted, to 20: ``impact/toughness_tail.py``; shares to
#: two places, as first stated), weighted
#: by the turns each spent on a battlefield. The engine's pilot is weak and
#: the decks are precons. The other narrowing shares are limited's.
COMMANDER = Board(
    name="commander",
    # E29 v1.1, modelled at the engine's length, each row times Historic
    # Brawl's fitted factor for its kind and mana value (``brawl_hold.py``):
    # carried, the owner's decision 33's proxy; never Brawl's rows
    arrival=_arrival_of(
        "commander",
        "fitted: Historic Brawl's level carried (decision 33), limited's shape,"
        " the engine's length",
    ),
    reaches=(
        *(1.0, 1.0, 1.0, 0.999, 0.999, 0.999, 0.978, 0.924, 0.835, 0.702, 0.588),
        *(0.459, 0.332, 0.229, 0.151, 0.102, 0.072, 0.052, 0.032, 0.022, 0.013),
    ),
    survives_creature=_COMMANDER_SURVIVES_CREATURE,
    survives_other=_SURVIVES_OTHER,
    opponents=3,
    creatures=1.64,
    your_creatures=2.73,
    arrivals=1.1,
    # E24 (rough): the engine dumps, every count kept (a mean of 2.46 for
    # yours and 1.63 for one opponent's, beside E16's 2.73 and 1.64 above,
    # which count the creatures differently)
    your_spread=spreads.COMMANDER_YOURS,
    their_spread=spreads.COMMANDER_THEIRS,
    toughness_at_most=(
        *(0.0, 0.23, 0.41, 0.62, 0.8, 0.9, 0.94, 0.96, 0.97, 0.98),
        *(0.98, 0.98, 0.99, 0.99, 0.99, 0.99, 0.99, 1.0, 1.0, 1.0),
        1.0,
    ),
    token=0.29,
    their_artifacts=(
        *(0.0, 0.18, 0.69, 1.29, 1.71, 2.13, 2.65),
        *(3.07, 3.3, 3.43, 3.42, 3.51, 3.73),
    ),
    their_enchantments=(
        *(0.0, 0.01, 0.03, 0.1, 0.19, 0.34, 0.54),
        *(0.68, 0.79, 0.92, 0.93, 0.98, 1.0),
    ),
    their_artifacts_or_enchantments=(
        *(0.0, 0.19, 0.71, 1.38, 1.9, 2.47, 3.17),
        *(3.73, 4.08, 4.32, 4.3, 4.44, 4.7),
    ),
    their_lands=(
        *(0.0, 1.5, 4.54, 7.53, 10.4, 13.12, 15.59),
        *(17.24, 17.94, 17.67, 17.5, 16.96, 17.8),
    ),
    singleton=True,
    # E24, battlefield sources (rough): limited's shape scaled (stated)
    activations=_scaled_activations(0.276),
    # E24 (fit): own creatures dying and leaving per round
    your_deaths=(0.473,),
    your_leaves=(0.593,),
    # Scaled, not measured: seven cards and one a turn over 10.5 turns, plus
    # the extra draws limited's games show.
    cards_seen=18.8,
    # Dan's lines: a removal card takes at least half what a plain kill
    # spell takes (2026-12-01: "Half of what a plain kill spell is worth";
    # until then half a creature, 2026-11-28); a sweep takes two of the
    # opponents' creatures or more (a wipe, a one-sided wipe and "each
    # opponent sacrifices a creature" do; flyers only or one creature type
    # does not).
    removal_fraction=0.5,
    wipe_line=2.0,
    # E24 (fit): cards to your graveyard a round; your lands by own turn
    graveyard_per_turn=(1.04,),
    your_lands=(
        *(0.0, 1.0, 2.03, 2.99, 3.92, 4.84, 5.72, 6.6),
        *(7.41, 8.39, 9.23, 9.97, 10.82, 11.8, 12.52),
    ),
    # E24 (``e24-measure-commander.txt`` section A): the mana your untapped
    # sources could make at the start of your turn N + 1, read as turn N's
    your_mana=(
        *(0.0, 1.13, 2.37, 3.48, 4.46, 5.54, 6.54, 7.58),
        *(8.63, 9.63, 10.37, 11.28, 12.32, 13.16, 14.85),
    ),
    # E24 (rough, survivors only past turn 10): mean life by own turn; half a
    # Commander player's starting life kept (CR 103.4c: 40), stated
    your_life=(
        *(40.0, 40.0, 40.0, 39.6, 38.5, 36.3, 32.9, 29.8),
        *(26.4, 24.2, 22.4, 20.7, 18.6, 17.6, 16.2),
    ),
    life_kept=20.0,
    # E24 (rough): one opponent's hand at the end of your turn; the greatest
    # power on turns with a creature, pooled
    their_hand=(
        *(7.0, 6.81, 6.45, 5.9, 5.36, 4.91, 4.59, 4.34),
        *(4.14, 3.91, 3.7, 3.62, 3.56, 3.5, 3.01),
    ),
    your_greatest_power=(4.42,),
    all_greatest_power=(5.47,),
    # STATED, a stopgap DEFINED by the printed precons, re-derived on
    # 2026-12-18 by its own definition after the hold's level (the owner's
    # decision 58): 22 of the 55 printed Commander precons sit under it on the
    # removal number at 39e8606be, the midpoint of the 22nd (Sliver Swarm,
    # 2.858129) and the 23rd (Sultai Arisen, 2.876281) lowest, to two
    # decimals (2.8 would leave 18 under, 2.9 would leave 23). Script and
    # output: ~/mtg/tuner-work/cause-graph/impact/floor-stopgap/hold-h/
    # (f1_floor_rows.py, rows-39e8606be.json, sorted-39e8606be.txt). History:
    # 3.76 from 2026-12-03 (6449f81b: Sultai Arisen 3.753968 / Blood Rites
    # 3.760028); until then 5, scaled (two for each of three opponents is
    # six; the printed precons then held a median of about 5.6).
    removal_floor=2.87,
)

#: The plain kill spell a removal line is a share of (:func:`plain_kill`):
#: "Destroy target creature an opponent controls" at two mana, one target,
#: no condition, no narrowing (Dan's decision, 2026-12-01).
PLAIN_KILL = DeathLink(
    card="(a plain kill spell)",
    route="destroy",
    rule=ROUTES["destroy"][0],
    certain=True,
    whose="theirs",
    reach="one",
    role="effect",
    delivery="spell",
    repeatable=False,
    verb="Destroy",
    types=("Creature",),
)
PLAIN_KILL_MANA_VALUE = 2.0


@functools.cache
def plain_kill(board: Board) -> float:
    """The yardstick of ``board``'s removal line: what a plain kill spell
    (:data:`PLAIN_KILL`) takes of the opponents' creatures over a game with
    :attr:`Board.kill_level` at 1, so the line holds where it was (Dan's
    ruling B of 2026-12-01: the level corrects how much a kill spell
    removes; it is no evidence that a card which takes no level is
    removal). The plain kill spell itself takes the level, as every timed
    kill does."""
    from mtg_utils._analysis.links.own_casts import kinds

    plain = replace(board, kill_level=1.0, arrival=kinds(board.arrival))
    return link_impact(PLAIN_KILL, PLAIN_KILL_MANA_VALUE, plain, "theirs")


#: The measured boards by name, every card read by the counts of its kind.
BY_KIND: dict[str, Board] = {board.name: board for board in (LIMITED, BRAWL, COMMANDER)}
#: The boards a format reads (``Format.board``). Limited's is a second object, equal to
#: :data:`LIMITED` but for the cards' own counts: whoever borrows a figure of limited's
#: for another board reads :data:`LIMITED`, where no card's own count is.
BOARDS: dict[str, Board] = BY_KIND | {"limited": replace(LIMITED, own_counts=True)}


def board_under(card: dict, board: Board) -> Board | None:
    """``board`` as the card's own statics leave opposing creatures, or
    ``None`` when none changes them: a base toughness set to a number
    ("Creatures your opponents control have base toughness 1" — Maha, Its
    Feathers Night) makes every creature that small, and a fixed -N toughness
    (Elesh Norn, Grand Cenobite's -2/-2) kills the creatures it is big enough
    for and leaves the rest that much smaller: the creatures there and the
    ones arriving each turn are thinned alike, since an arrival it is big
    enough for dies as it enters (CR 704.5f) and is the static's kill, not
    another card's. A static on your own creatures only, or one counted off
    the board, changes nothing here. The board returned is the opponents':
    read only its ``"theirs"`` side."""
    table = board.toughness_at_most
    creatures = board.creatures
    arrivals = board.arrivals
    changed = False
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            if unit.origin != "static":
                continue
            for sdef in iter_static_defs(unit.node):
                affected = static_affected(sdef, unit)
                if filter_controller(affected, unit) == "You" or not (
                    filter_can_name_creature(affected, self_is_creature=False)
                ):
                    continue
                for mod in list_field(sdef, "modifications"):
                    value = getattr(mod, "value", None)
                    if not isinstance(value, int):
                        continue
                    if tag_of(mod) == "SetToughness":
                        table = tuple(float(n >= value) for n in range(len(table)))
                        changed = True
                    elif tag_of(mod) == "AddToughness" and value < 0:
                        lost = min(-value, len(table) - 1)
                        left = 1.0 - table[lost]
                        if left <= 0:
                            continue
                        creatures *= left
                        arrivals *= left
                        table = tuple(
                            (table[min(n + lost, len(table) - 1)] - table[lost]) / left
                            for n in range(len(table))
                        )
                        changed = True
    if not changed:
        return None
    return replace(
        board, creatures=creatures, arrivals=arrivals, toughness_at_most=table
    )


def _size(link: DeathLink) -> float | None:
    """The fixed number a damage or toughness route works with, as one use
    gives it: a mode chosen more than once adds its damage or its -N up (CR
    700.2d: "as if that mode appeared that many times in sequence" — Fiery
    Confluence's 1 damage three times is 3), and a delayed "whenever a
    creature dies this turn" -N that each death sets off again (``refires``
    — Massacre Girl) grows until a round kills nothing, so it is read as a
    kill of no fixed size, in the share of uses whose first round kills a
    creature (:func:`per_use`; stated, not measured). A static's -N that the
    card's own step trigger grows by one each step (``grows`` — Toxrill, the
    Corrosive's slime counters, put on at each player's end step) is read the
    same way, as a kill of no fixed size each of your turns: by then a round's
    end steps have lowered each creature there by the players' count."""
    if link.refires or link.grows:
        return None
    if link.amount is not None:
        return link.amount * link.mode_times
    if link.count_size > 0:
        return link.count_size * link.mode_times
    return None


#: A narrowing to one mana value, that value paid as X (:func:`with_x`).
EXACT_X = "Cmc:EQ:X"


def with_x(card: dict, link: DeathLink, board: Board, turn: float) -> DeathLink:
    """``link`` with an X paid in mana read at the cast turn: the mana you
    have that turn (``Board.your_mana``, read between turns) less the rest of
    the cost (the card's mana value, which counts X as 0; a morph turned face
    up, its face-up cost), never below 0 (the fifth review). It sizes a sweep
    of X damage or -X/-X (Bane of the Living, Flowstone Slide) and a bound of
    "mana value X or less" (Wrath of the Skies' energy bought with X)."""
    xs = any(t.endswith(":X") for t in link.narrowed)
    sized = link.reach == "all" and (link.chosen_amount or link.counts == "x-targets")
    if not (xs or sized):
        return link
    activated = (link.via or link.delivery).startswith("activated")
    if not (activated and link.x) and "{X}" not in str(card.get("mana_cost") or ""):
        # an X not paid in mana ("As an additional cost to cast this spell,
        # pay X life" — Vicious Rivalry): its player picks it to fit, as the
        # number reads a picked X (the seventh review)
        return link
    rest = float(card.get("cmc") or 0)
    if link.delivery == "triggered:turnfaceup":
        from mtg_utils._analysis.links.cast_turn import face_up_cost

        rest = face_up_cost(card)
    elif (link.via or link.delivery).startswith("activated"):
        # an X in an activated ability is paid on the turn it is used, the
        # turn after the card arrives, with only the ability's other mana to
        # pay beside it (the seventh review: Karn's Sylex read X on its cast
        # turn less its own mana value)
        rest = float(link.mana or 0)
        turn += 1.0
    low = max(0, math.floor(turn))
    frac = turn - low
    have = (
        board.on_turn(board.your_mana, low) * (1 - frac)
        + board.on_turn(board.your_mana, low + 1) * frac
    )
    x = max(0.0, have - rest)
    most = math.floor(x)

    def read_as(token: str) -> str:
        if not token.endswith(":X"):
            return token
        stem = token[: -len("X")]
        if token != EXACT_X or link.reach != "all":
            return f"{stem}{most}"
        # "with mana value X" (Punishment): one value alone, so its player
        # picks the X that catches most, from none up to what they can pay
        return max(
            (f"{stem}{v}" for v in range(most, -1, -1)),
            key=lambda one: board.names((one,)),
        )

    narrowed = tuple(read_as(t) for t in link.narrowed)
    if link.counts == "x-targets":
        # as many as its X targets that are there: on the condition they are
        # (the one condition value, ``Board.conditional``)
        return replace(
            link,
            narrowed=narrowed,
            count_size=max(x, 1e-9),
            conditional=True,
            own_condition=False,
        )
    if sized:
        return replace(link, narrowed=narrowed, count_size=max(x, 1e-9))
    return replace(link, narrowed=narrowed)


#: A removal of one creature whose size is a count no key reads: a kill of any size
#: (the quick pass's row R3.2; rulings G634 D1 and G691).
ANY_SIZE = "a counted size, read as a kill of any size"
#: The word of a sweep's opposing half (:func:`sized_by_its_count`).
WAITED_FOR = (
    "LOW: a sweep as large as a count of yours, read as one of any size: its player"
    " casts it once the count is large"
)


@functools.lru_cache(maxsize=16)
def as_a_label(board: Board) -> Board:
    """``board`` as the reads take it that ask whether a card removes, or which of two
    removes more (the removal row, its floor in events, a need page's order, the
    deck's own deaths): a source whose size nobody counted deals SOME damage by its
    printed words (Alibou, Ancient Witness: "X damage to any target, where X is the
    number of tapped artifacts you control"), so there it is read at ONE."""
    return replace(board, size_unread_at=1)


def size_unread(card: dict, link: DeathLink, board: Board) -> bool:
    """Whether the size of a REPEATING source's damage or -N is a count that can be none
    (:attr:`DeathLink.amount_least`) and that no file holds: no number."""
    from mtg_utils._analysis.links.how_many import one_use

    counted = (link.counted_amount or link.any_size) and not link.counts
    if not counted or link.amount_least:
        return False
    # one held back to a single use reads the lower of the two (Kjeldoran Javelineer)
    again = _at_its_rate(link, board) or link
    if not (_repeats(link, board) or _repeats(again, board)):
        return False
    return one_use(link.amount_at or ("", 1), link, card, board, 1) is None


def sized_by_its_count(card: dict, link: DeathLink, board: Board) -> bool:
    """Whether ``link`` is a sweep made once whose size is a count a file holds in the
    average deck ("X damage to each creature, where X is the number of Gates you
    control", Gates Ablaze). Its caster picks the moment (X is found as it resolves, CR
    608.2h), so the count sizes YOUR loss, and the opponents' stays a sweep's of any
    size (the ruling G802 (1); :data:`WAITED_FOR`)."""
    from mtg_utils._analysis.links.how_many import held_by_a_file

    counted = (link.counted_amount or link.any_size) and not link.counts
    if not counted or link.reach != "all" or _repeats(link, board):
        return False
    return held_by_a_file((link.amount_at or ("", 1))[0], card)


def with_count(
    card: dict, link: DeathLink, board: Board, turn: float, side: Side
) -> DeathLink:
    """``link`` with its counted amount read on ``board`` at your turn
    ``turn`` (``DeathLink.counts``, ``mana_impact.count_on``: your lands or
    Swamps, half your creatures for a tribe, the stated colours for domain and
    converge; Dan's decisions of 2026-11-30). A REPEATING source's size no key of
    those says is read at what it counts that turn (``how_many.one_use``), ONE at least
    of what the card's own lines make (one turn stands for all its uses here, and less
    than one Treasure would read as none); where no file answers at ONE, a floor, or at
    nothing for a count that can be none (:attr:`DeathLink.amount_least`, G795 (4)),
    which is no figure and no "no" (:attr:`Board.size_unread_at`): a kill of any size is
    read of a kill made once (G691, G727), but for what a sweep of a counted size
    (:func:`sized_by_its_count`) takes on ``side`` yours."""
    if link.counts == "x-targets":
        return link
    if link.by_own_power:
        size = own_power_dealt(link, card, board, max(1, round(turn)))
        if size == link.amount:
            return link
        return replace(link, amount=None, count_size=max(size, 1e-9))
    if not link.counts:
        if not (link.counted_amount or link.any_size):
            return link
        from mtg_utils._analysis.links.how_many import makes_its_own, one_use

        own_turn, amount = max(1, round(turn)), link.amount_at or ("", 1)
        if sized_by_its_gain(link, board):
            return _by_life_gained(card, link, board)
        size = one_use(amount, link, card, board, own_turn)
        if not _repeats(link, board):
            # a kill of ONE waits for the size it needs
            held = side == "yours" and sized_by_its_count(card, link, board)
            if not held or size is None:
                return link
            return replace(link, count_size=max(size, 1e-9))
        if size is None:
            size = max(min(link.amount_least, 1), board.size_unread_at)
        elif makes_its_own(amount[0], card):
            size = max(1.0, size)
        return replace(link, count_size=max(size, 1e-9))
    from mtg_utils._analysis.links.mana_impact import count_on

    size = count_on(link.counts, board, max(1, round(turn)), card)
    return replace(link, count_size=max(size, 1e-9))


def sized_by_its_gain(link: DeathLink, board: Board) -> bool:
    """Whether ``link`` is a removal of one creature, made once, whose size is the life
    you gained this turn (:func:`_by_life_gained`)."""
    sized = (link.amount_at or ("", 1))[0] == GAINED
    return sized and link.reach == "one" and not _repeats(link, board)


def _by_life_gained(card: dict, link: DeathLink, board: Board) -> DeathLink:
    """A removal made once by the life you gained THIS turn: at the share of such casts
    made on a turn with a gain (``turn_events.as_cast``: LOW, for its player waits for
    the gain and picks a creature that small), at the size of the gain the card's other
    lines or its Adventure make (a Food's 3), else of ONE, the least a gain is (LOW)."""
    from mtg_utils._analysis.links import turn_events
    from mtg_utils._analysis.links.life import card_life_links

    gains = [
        one.amount or 0
        for half in filter(None, (card, card.get(gates.SPELL_HALF)))
        for one in card_life_links(half)
        if one.route == "gain" and one.whose == "yours" and not one.counts
    ]
    casts = cast_turns(printed_value(card), board, stays_as(card))
    every = sum(share for _turn, share in casts)
    met = sum(
        share * (turn_events.as_cast(GAINED, 1, max(1, round(turn))) or 0.0)
        for turn, share in casts
    )
    met = met / every if every else 0.0
    if link.conditional:
        met *= board.conditional if link.held_share is None else link.held_share
    size = max([1, *gains])
    return replace(link, count_size=size, conditional=True, held_share=met)


def own_power_dealt(link: DeathLink, card: dict, board: Board, turn: int) -> float:
    """The damage a line that deals its own card's power deals at one use: the mean of
    its own log's uses where it has one (``Use.size``: the power it was used at); else
    the printed power with the +1/+1 counters the line puts on the card before it deals
    the damage (:func:`put_first`; those of its uses before that one unread: LOW), and
    at the card's own end what its lines had put there."""
    from mtg_utils._analysis.links import having
    from mtg_utils._analysis.links.boost_impact import grown_at_its_end
    from mtg_utils._analysis.links.how_many import one_use

    logged = link.own_use is not None and link.own_use.size is not None
    if logged and (size := one_use((having.OWN_POWER, 1), link, card, board, turn)):
        return size
    more = grown_at_its_end(link, card, board) + put_first(card, link)
    return (link.amount or 0) + more


def put_first(card: dict, link: object) -> int:
    """How many +1/+1 counters the ability of ``link`` puts on its own card before the
    damage it deals ("put a +1/+1 counter on this creature, then it deals damage equal
    to its power")."""
    from mtg_utils._analysis.links.boosts import P1P1

    at = gates.unit_of(card, link)
    if at is None:
        return 0
    nodes = [node for _c, node in instructions(at[0].units[at[1]].effects)]
    dealt = next((n for n, one in enumerate(nodes) if tag_of(one) == "DealDamage"), 0)
    return sum(
        fixed_count(getattr(one, "count", None)) or 0
        for one in nodes[:dealt]
        if tag_of(one) == "PutCounter"
        and getattr(one, "counter_type", None) == P1P1
        and tag_of(getattr(one, "target", None)) == "SelfRef"
    )


@functools.cache
def _smallest_first(
    at_most: tuple[float, ...], named: float, damage: int, picks: int
) -> Callable[[int], float]:
    """How many of ``have`` creatures ``damage`` kills, dealt out to ``picks`` of them
    at most, the smallest first; ``named``: the chance it may be dealt to one at all."""

    def up_to(size: int) -> float:
        return named * (at_most[size] if size < len(at_most) else 1.0)

    @functools.cache
    def killed(have: int, size: int, damage: int, picks: int) -> float:
        # of ``have`` creatures, none smaller than ``size``
        if not have or not picks or damage < size:
            return 0.0
        larger = 1.0 - up_to(size - 1)
        share = min(1.0, (up_to(size) - up_to(size - 1)) / larger) if larger else 0.0
        out = 0.0
        for so_large in range(have + 1):
            chance = math.comb(have, so_large) * share**so_large
            chance *= (1.0 - share) ** (have - so_large)
            dead = min(so_large, damage // size, picks)
            left = damage - dead * size
            rest = have - so_large if dead == so_large else 0
            out += chance * (dead + killed(rest, size + 1, left, picks - dead))
        return out

    return lambda have: killed(have, 1, damage, picks)


def _big_enough(link: DeathLink, board: Board) -> float:
    """The share of creatures a link's route is big enough to take: all of
    them for a destroy, a sacrifice or a move; those small enough for damage
    or a toughness reduction; a fight is a kill the size of a creature's
    power; switching power and toughness kills a creature of power 0 (CR
    613.4d: its toughness becomes its power), the board's share of those."""
    if link.route == "fight":
        return board.fight
    if link.verb == "SwitchPT":
        return board.power_at_most[0]
    if link.route in ("damage", "shrink"):
        return board.killable(_size(link))
    return 1.0


def _chance(link: DeathLink, board: Board) -> float:
    """How often a use happens at all: the one condition value
    (:attr:`Board.conditional`) for a condition the ability states, whoever's
    it is, and for a loss another player may decline (a certain route on an
    uncertain link). It multiplies the rest of the number, the
    :attr:`Board.kill_level` a timed kill takes included (E39 measured it
    over the number with the level in). A modal spell takes no share:
    measured per cast over six sets, sixteen modal removal spells removed as
    often as the number says with no mode share at all (1.08 of it;
    ``impact/constants.txt``). A use gated on a cast from another zone than
    the hand (``DeathLink.cast_elsewhere``: "if this spell was cast from a
    graveyard") never happens on the cast the number counts: none."""
    if link.cast_elsewhere:
        return 0.0
    declined = not link.certain and ROUTES[link.route][1]
    # a delayed sweep sized by a later event's amount ("Whenever that
    # creature is dealt damage this turn, it deals that much damage to each
    # other creature" — Arcbond): that event is another's condition
    later = link.delivery == "delayed" and link.counted_amount
    # "exile this creature unless you pay 2 life" on their creature: they may pay, at
    # that value too (the life they then pay is unread: LOW)
    paid_off = link.on_host and HOLDER_MAY_PAY in link.unpriced
    chance = 1.0
    if declined or later or paid_off or link.conditional:
        chance = _asked(link.branch, board)
        if link.held_share is not None and not (declined or later or paid_off):
            chance = link.held_share
    if link.colourless and not is_counted(link):
        from mtg_utils._analysis.links.ways import colourless_share

        chance *= colourless_share(link.mana or 0, board)
    # each exclusive outcome the number weighs (:data:`WEIGHED`): this arm
    # its chance of the use (a mode at random one of N, a die's row the faces
    # it covers of N, a coin flip's side a half, an "otherwise", "instead" or
    # "if you don't" arm the rest), a loss another player may decline read at
    # its own value and not weighed again
    own_use = getattr(link, "own_use", None)
    if own_use is not None and own_use.given_as_permanent is not None:
        # another player answers the line with a permanent, a card or their life
        chance *= own_use.given_as_permanent
    return chance * outcomes_chance(link, board, reads_its_own_doing=declined)


def _levelled(link: DeathLink, board: Board) -> bool:
    """Whether a use of ``link`` takes :attr:`Board.kill_level` (E31; Dan's
    rulings of 2026-12-01): a timed single-target removal (:func:`timed`; one
    creature a target, never a sweep, an edict or a permanent its victim
    picks), on every reading :func:`per_use` gives it — aimed, main's share
    for a combat or stated narrowing, one target per opponent, a random
    target. Measured on spells (``delivery`` ``spell``, as E31 classed
    them), carried to every other timed delivery (ruling A: the card's own
    enters trigger, an ability counted once, an Aura on its host, a Saga
    chapter, a granted one-shot, a delayed, face-up or cast trigger), save a
    fight by the card's own enters trigger, whose class failed E31's held-out
    test and keeps its reading. A use that is not timed takes none."""
    if not timed(link, board):
        return False
    if link.reach == "all" or _edict(link) or pk.victims(link):
        return False
    return not (link.delivery == "triggered:enters" and link.route == "fight")


def _sides(link: DeathLink, side: Side) -> tuple[str, ...]:
    """The one-player sides ``side`` names that ``link`` can take a creature
    from: ``"any"`` is yours and theirs."""
    wanted = ("theirs", "yours") if side == "any" else (side,)
    whose = "theirs" if _in_their_attack(link) else link.whose
    return tuple(one for one in wanted if whose in ("either", one))


def _in_their_attack(link: DeathLink) -> bool:
    """Whether a spell takes every attacking creature, whoever's: only the active
    player's creatures attack (CR 508.1a), and its caster waits for the opponent's. One
    aimed at a player (Settle the Wreckage) may be aimed at yourself, for its lands."""
    return (
        link.whose == "either"
        and link.reach == "all"
        and not link.one_player
        and link.delivery == "spell"
        and "Attacking" in link.narrowed
    )


def _edict(link: DeathLink) -> bool:
    """Whether a link is a sacrifice another player is made to make, or a move
    every player it names makes of a permanent they pick, whatever the verb
    (``DeathLink.each_player`` on a move: "Each opponent exiles a creature
    with the greatest power among creatures that player controls" —
    Olórin's Searing Light, read as "each opponent sacrifices" is)."""
    return link.role == "effect" and (
        link.route == "sacrifice" or (link.route == "move" and link.each_player)
    )


def _kept_on(link: DeathLink, sides: tuple[str, ...]) -> int:
    """How many creatures each player on ``sides`` keeps of a link that
    takes the rest: ``keeps`` a player, or, where one count is kept in all
    by the ability's controller (``DeathLink.kept_in_all``), ``keeps`` on
    their own side alone and none on another player's, the stated reading
    of ``Not:chosen`` (:meth:`Board.names`: the ones kept are theirs)."""
    if link.kept_in_all and sides != ("yours",):
        return 0
    if link.reach == "all" and sides == ("yours",) and not link.keeps:
        # the creature that deals its power "to each other creature" (Waltz of Rage),
        # and the one an earlier instruction made too big for the sweep
        spared = any(size > (link.amount or size) for size in link.resized)
        return int(link.spares_dealer or spared)
    return link.keeps


def _each_side(link: DeathLink) -> bool:
    """Whether one use takes from each side on its own: a link that reaches
    all, or a sacrifice every player it names makes. Any other link takes
    one creature from wherever its target is."""
    return (link.reach == "all" and not link.one_player) or (
        _edict(link) and link.each_player
    )


def per_use(
    link: DeathLink,
    board: Board,
    side: Side,
    stays: Stays = "",
    turn: float | None = None,
    *,
    yours_to_pick: bool | None = None,
    itself: bool | None = None,
) -> float:
    """How many creatures on ``side`` one use of ``link`` is expected to make
    leave the battlefield. A link that reaches all takes every creature its
    route is big enough for; a sacrifice takes up to its number from each
    player it asks; any other link takes one creature when one it can take is
    there. Only the creatures its filter names count (``Board.names``:
    "nonblack", "with flying", one creature type). On ``"any"`` side a link
    that takes one creature takes it once, from either side. ``stays``: what
    the card is while out (:func:`stays_as`); an ability of a creature card
    that is out counts your creatures on the turns it is one of them.

    When a creature is there depends on who picks the moment (Dan's rule,
    2026-12-01: a use rate takes all the context of the use). A one-shot its
    player times (:func:`timed`: a spell, the card's own enters or cast
    trigger, an ability counted once) is held until it has a target, so the
    creature it is aimed at is there (:meth:`Board.timed_takes`; the
    standing check, ``impact/e15-check-measured-values.txt``, compares it
    with what each card removed per cast). Of opposing creatures, a timed
    single-target removal takes ``Board.kill_level`` of that a cast on
    every reading (:func:`_levelled`; E31, Dan's rulings of 2026-12-01), a
    fight spell and a bite spell
    ``Board.spell_fight_share`` of the level, a narrowed one its kind's
    figure of it, and a condition the one condition value times it
    (:func:`_chance`). A sacrifice of
    several opponents' is timed for one of them, who has a creature; each
    other has one at the pooled share (Fleshbag Marauder in Commander:
    1 + 2 x 0.59; "timed for one opponent" is stated). Any other use reads
    the measured spread of creature counts on own turn ``turn``, where it is
    known (``None``: every turn pooled): a repeatable use on each turn it is
    out, a trigger at a step or on another player's action, a forced effect,
    keep-N and counts (:meth:`Board.none_named`). A sweep stays linear in the
    mean.

    ``yours_to_pick``: whether a permanent you sacrifice "of your choice" is
    yours to pick, the least you have of the kinds the card allows
    (``picks.a_creature``): on your own share alone (``side``'s share
    is yours: ``side`` ``"yours"``, where none is given), so the ``"any"``
    side's reading of your creatures keeps the victim's share (except where
    it reads your share as the ``"yours"`` number does,
    :func:`_read_by_share`); so does a
    link whose sacrificer's side the record cannot give
    (``deaths.sacrificer_unread``: :func:`impact` passes ``False``).

    ``itself``: whether the card, a creature of yours while out, is one of
    the creatures the link's own filter names (:func:`_its_own_victim`); read
    by :func:`_edict_takes` on your side."""
    if yours_to_pick is None:
        yours_to_pick = side == "yours"
    if link.whose == "self":
        return 0.0 if side == "theirs" else 1.0
    if had_its_object(link, side):
        return _of_one_there(
            link, board, side, stays, turn, yours_to_pick=yours_to_pick, itself=itself
        )
    sides = _sides(link, side)
    if not sides:
        return 0.0
    is_timed = timed(link, board)
    cast_turn = turn
    # the spread of counts is read on a whole turn; a timed use reads every
    # turn pooled where a spread is read at all
    spread_turn = None if is_timed or turn is None else int(turn)
    if len(sides) > 1 and _each_side(link):
        return sum(
            per_use(
                link,
                board,
                one,
                stays,
                turn,
                yours_to_pick=yours_to_pick,
                itself=itself,
            )
            for one in sides
        )
    if len(sides) > 1 and _edict(link):
        # one player sacrifices: whichever side it is
        return max(
            per_use(
                link,
                board,
                one,
                stays,
                turn,
                yours_to_pick=yours_to_pick,
                itself=itself,
            )
            for one in sides
        )
    # your own creatures lost to a sweep you time: counted a cast on its card, whose
    # casts hold its mode and its condition (of two exclusive arms each its share), else
    # what was left of the reading below on its kind's cards
    from mtg_utils._analysis.links.own_counts import swept_yours

    swept = swept_yours(link, board) if sides == ("yours",) else None
    if swept is not None and swept.a_cast is not None:
        share = _chance(link, board) if gates.in_an_arm(link) else 1.0
        return swept.a_cast * share

    # the creatures there its filter names; one player's, for a sweep of what
    # one player controls (Angrath, Minotaur Pirate's -11)
    named = board.names(link.narrowed)
    there = sum(board.creatures_on(one) for one in sides) * named
    attackers = link.reach == "all" and bool(_ATTACKED & set(link.narrowed))
    one_players = link.one_player or attackers or link.active_player
    if one_players:
        # one player's: a sweep of what one player controls, the attacking
        # player's attackers, the active player's creature on each player's
        # turn (The Abyss)
        there /= sum(board.players(one) for one in sides)

    # a creature in combat with the card, or the attacking creature a card is
    # held for, is there whenever the use comes: how often is the combat's
    # rate (``combat_rate``, ``attacking_in_an_attack``); so is an opposing
    # creature when the card's own combat is with one (it blocks, is
    # blocked, deals combat damage to a creature)
    combatant = "CombatRelation" in link.narrowed or bool(
        _ATTACKED & set(link.narrowed)
    )
    combatant = combatant or bool(link.combat and _COMBAT_STATES & set(link.narrowed))
    met = link.combat in _MEETS_A_CREATURE
    # an ability of a creature card of yours counts your creatures on the
    # turns it is out, one of them
    out = stays == "creature" and link.delivery != "spell"

    def hit(takes: float) -> float:
        """The chance one creature there is one the use can take, from the
        measured spread of counts (Dan's decision, 2026-11-30)."""
        nones = [
            1.0 - takes
            if combatant or (met and one == "theirs")
            else board.none_named(
                one,
                named * takes,
                1 if one_players else board.players(one),
                out=out and one == "yours",
                turn=spread_turn,
            )
            for one in sides
        ]
        if one_players:
            # one player's, whichever side: each side by its players
            players = [board.players(one) for one in sides]
            none = sum(n * x for n, x in zip(players, nones, strict=True))
            none /= sum(players)
        else:
            none = math.prod(nones)
        return 1.0 - none

    # a timed use is aimed where a creature it can take is (not one in combat
    # with the card, which ``hit`` reads as there whenever the use comes)
    aims = is_timed and not combatant and not (met and "theirs" in sides)

    found, rest = board.timed_names(link.narrowed)
    fights = link.bite or link.route == "fight"
    # a fight spell or a bite spell at its measured share of a plain kill
    # (``Board.spell_fight_share``, E31; Dan's ruling of 2026-12-01); a fight
    # or a bite no spell delivers keeps its reading per game in which it
    # could be cast (Dan's decision of 2026-11-30): a bite as a plain kill
    # (``timed_bite``), a fight at ``timed_fight``; once whatever the
    # opponents
    own_share = 1.0
    if is_timed and fights:
        if link.delivery == "spell" or (
            link.bite and link.delivery == "triggered:enters"
        ):
            # a bite as the card enters is the bite spell's (Hunter's Talent, cast when
            # a creature of yours can take one: CARRIED). A bite of twice the power
            # misses no creature for its size: a plain kill's (HIGH: the share holds
            # the casts with no creature of yours too)
            own_share = 1.0 if link.over_power else board.spell_fight_share
        else:
            own_share = board.timed_fight if link.route == "fight" else board.timed_bite
    # a timed single-target kill of an opposing creature takes the measured
    # level a cast on whichever reading it has (``Board.kill_level``,
    # :func:`_levelled`); a condition multiplies it (``_chance``)
    level = board.kill_level if sides == ("theirs",) and _levelled(link, board) else 1.0

    def aimed(picks: int, takes: float) -> float:
        """The creatures a timed use with ``picks`` targets takes
        (:meth:`Board.timed_takes`); one player's, whichever side, each side
        by its players. A narrowed kill takes its kind's measured figure of a
        plain kill (``found``, :meth:`Board.timed_names`; Dan's ruling of
        2026-11-30, "Measured by kind"), with more opponents raised by the
        chance one of the others holds a creature it names:
        ``1 - (1 - found) * n ** (players - 1)``, ``n`` the chance an
        opponent's board holds none (:meth:`Board.none_named`, its measured
        empty-board share counted); the rest of the reading is a plain timed
        target's."""
        if found is not None and sides == ("theirs",):
            players = 1 if one_players else board.players("theirs")
            # ``found`` holds every opponent's board already
            # (:meth:`Board.timed_names`)
            return (
                own_share
                * found
                * board.timed_takes((("theirs", players),), rest * takes, picks)
            )
        chance = aimed_plain(picks, takes)
        if link.size_wait > 1 and sides == ("theirs",):
            # held until a creature it is big enough for is there: counted on the
            # chance that one is, so on this and not on the share of one creature
            chance = min(1.0, chance * link.size_wait)
        return own_share * chance

    def aimed_plain(picks: int, takes: float) -> float:
        """:func:`aimed` with no narrowing measured at the cast."""
        if one_players:
            players = [board.players(one) for one in sides]
            each = [
                board.timed_takes(((one, 1),), named * takes, picks, out=out)
                for one in sides
            ]
            return sum(n * x for n, x in zip(players, each, strict=True)) / sum(players)
        return board.timed_takes(
            tuple((one, board.players(one)) for one in sides),
            named * takes,
            picks,
            out=out,
        )

    # "All attacking creatures" (Aetherize, Settle the Wreckage): one player
    # attacks in a turn (CR 506.2: the active player is the attacking player),
    # and the card is held until they do, so the narrowing's own share is the
    # share of their creatures that attack on such a turn
    # (``attacking_in_an_attack``).
    # a timed fight's measured share stands for its size share too; a bite
    # keeps its size share (1 for a bite of a creature's power)
    measured_fight = is_timed and link.route == "fight" and own_share < 1.0
    takes = 1.0 if measured_fight else _big_enough(link, board)
    kept = _kept_on(link, sides)
    if link.reach == "all" and link.keeps_power is not None:
        # "Each player chooses any number of creatures they control with
        # total power 4 or less, then sacrifices all other creatures they
        # control" (Slaughter the Strong): what real players lost to such a
        # cast, less a matched baseline (the owner's decision of 2026-12-15;
        # the coordinator's G164). On the board it was measured on, each
        # player loses the measured loss a cast; on another (carried), the
        # measured loss for the count a player holds on the board a timed
        # sweep is cast into, the one Wrath of God reads (opponents
        # ``timed_sweep`` times the cast turn's mean, your own creatures as
        # they stand)
        players = 1 if one_players else board.players(sides[0])
        if board.power_kept_status(link.keeps_power) == "measured":
            each = power_kept_pooled(sides[0])
        elif sides == ("theirs",):
            mean = (
                board.pooled_mean("theirs")
                if cast_turn is None
                else board.mean_on("theirs", cast_turn)
            )
            each = power_kept_at("theirs", board.timed_sweep * mean * named)
        else:
            each = power_kept_at(sides[0], there / players)
        count = players * each * takes
    elif link.reach == "all" and kept:
        # "then sacrifices the rest": each player keeps ``keeps`` of theirs;
        # "Choose up to one creature. Destroy the rest." (Duneblast): its
        # controller keeps ``keeps`` of their own (:func:`_kept_on`)
        players = 1 if one_players else board.players(sides[0])
        count = players * board.past_kept(sides[0], kept, named, spread_turn) * takes
        if link.counted_amount:
            count *= board.counted_sweep_share
    elif link.reach == "all":
        count = there * takes
        if attackers and turn is not None:
            from mtg_utils._analysis.links import having

            if having.counted_on(board):
                # how many attack on such a turn, counted by turn (yours; theirs the
                # same: stated), not the share of the creatures of the average turn
                attack = having.attackers(max(1, round(turn)))
                count = attack * named / board.attacking_in_an_attack * takes
        if sides == ("theirs",) and _timed_sweep(link, board):
            # cast into the board its player waits for: on its cast turn
            # (rule C, :func:`uses_by_turn`: the measured delay after it can
            # first be) that turn's mean times the timing measured within a
            # turn; with no turn, every turn's mean
            players = 1 if one_players else board.players("theirs")
            mean = (
                board.pooled_mean("theirs")
                if cast_turn is None
                else board.mean_on("theirs", cast_turn)
            )
            count = players * board.timed_sweep * mean * named * takes
        modal = link.modal and not link.every_mode_sweeps
        if modal and len(sides) == 1 and _timed_sweep(link, board):
            # one of a spell's modes: the share of casts that take it, for the
            # opponents' creatures and for yours (no share where every mode sweeps:
            # Fire Magic's tiers; none on the casts that take it beside the others:
            # Avengers Disassembled)
            some = board.modal_sweep_share
            count *= some + (1 - some) * link.taken_beside
        if sides == ("theirs",) and any(n <= (link.amount or 0) for n in link.resized):
            # one it was too small for, made small enough first
            survivors = named * (1.0 - takes)
            count += board.timed_takes((("theirs", 1),), survivors, 1)
        if link.counted_amount:
            # its damage or -N/-N a count the board has no figure for
            # (energy paid, cards exiled, lands destroyed this way): the
            # measured share of a plain full sweep (``counted_sweep_share``)
            count *= board.counted_sweep_share
    elif _edict(link):
        # "a creature with the greatest power among creatures that player
        # controls" (Crackling Doom; ``Power:EQ:counted``): the victim's own
        # greatest is one of theirs whenever they have a creature, so the
        # bound names one creature of each player asked, no share of them
        own_best = tuple(t for t in link.narrowed if not t.endswith(":counted"))
        count = _edict_takes(
            link,
            board,
            sides[0],
            board.names(own_best) if own_best != link.narrowed else named,
            spread_turn,
            out=out,
            aimed=is_timed,
            itself=itself,
        )
    elif link.per_opponent and sides == ("theirs",):
        # one target of each opponent's ("for each opponent, exile up to one
        # target permanent that player controls" — King Solomon's Frogs)
        players = board.players("theirs")
        first = 1.0 - board.none_named("theirs", named * takes, turn=spread_turn)
        if is_timed:
            # timed for one of them, who has one; each other at the share
            aimed_at = board.timed_takes((("theirs", 1),), named * takes, 1)
            count = aimed_at + (players - 1) * first
        else:
            count = players * min(first, there / players * takes)
    elif link.random_target:
        # a target chosen at random (Goblin Test Pilot): one of the creatures
        # on every side, and the players where "any target" lets one be
        # chosen, each as likely; a creature on ``side`` that the route is
        # big enough for that share of the time
        pool = board.creatures_on("any") + (
            board.opponents + 1 if link.random_target == "any" else 0
        )
        picks = link.mode_times * link.targets
        count = min(picks * there * takes / pool, there * takes) if pool else 0.0
    else:
        # one creature for each target and each time the mode is chosen,
        # never more than there are creatures there it is big enough for
        # (five targets that each get -1/-1 take no more than the creatures
        # of toughness 1: Nefashu)
        picks = link.mode_times * link.targets

        def takes_for(picks: int, takes: float) -> float:
            if aims and found is None and named < 1:
                # a timed kill only of a creature in combat reads as main
                # did, the share of creatures it can hit, a Poisson of the
                # board's mean, until it can be measured (Dan's ruling of
                # 2026-11-30: the kills rule cannot see its kills)
                return min(picks * (1.0 - math.exp(-there * takes)), there * takes)
            if aims:
                return aimed(picks, takes)
            return min(picks * hit(takes), there * takes)

        by_count = link.count_size if link.divided and link.amount is None else 0
        count = takes_for(link.mode_times if by_count >= 1 else picks, takes)
        # (a power its own counters have grown stands in ``count_size``)
        if by_count >= 1:
            # a counted damage divided among any number of targets (CR 601.2d): its
            # player counts it as it is dealt and divides it at the board they see
            count *= board.divided_over(
                tuple((one, board.players(one)) for one in sides), named, by_count
            )
        elif link.divided and (dealt := int(link.count_size or link.amount or 0)):
            # a printed damage divided among its targets: an even share to each of
            # as many of them as takes most; one that may have X targets (its link
            # says one) has the X it is read as paid with
            most = link.targets if link.targets > 1 else int(X_COST_VALUE)
            count = max(
                takes_for(
                    link.mode_times * at,
                    _big_enough(
                        replace(link, targets=at, amount=dealt // at, count_size=0),
                        board,
                    ),
                )
                for at in range(1, min(most, dealt) + 1)
            )
    if link.combat and _COMBAT_STATES & set(link.narrowed):
        # the attacking or blocking creatures of the card's own combat (a
        # trigger on it being blocked — Goblin Swine-Rider): one combat's,
        # a creature blocks or is blocked by one creature in most (stated)
        count = min(count, 1.0)
    if "CombatRelation" in link.narrowed:
        # the creatures in combat with the card ("exile all creatures blocked
        # by this creature" — Wall of Nets): a creature blocks or is blocked
        # by one creature in most combats, and the card fights in the share of
        # rounds it blocks or attacks and is blocked (measured, E20)
        count = min(count, 1.0) * board.combat_rate("blocksorbecomesblocked")
    if link.refires:
        # it goes off only once a creature dies: the chance its first round,
        # at its own number, kills one of the creatures on every side
        first = board.killable(link.amount)
        count *= 1.0 - board.none_named(
            "yours", first, turn=spread_turn
        ) * board.none_named("theirs", first, board.opponents, turn=spread_turn)
    mine = bool(yours_to_pick) or link.whose == "yours"
    if pk.yours(link) if mine else pk.victims(link):
        # who picks gives up the least they have, a creature only a share of the time
        count *= pk.a_creature(link, board, spread_turn, yours=mine)
    if swept is not None:
        count *= swept.of_ours
    return count * level * _chance(link, board)


def _of_one_there(
    link: DeathLink,
    board: Board,
    side: Side,
    stays: Stays,
    turn: float | None,
    *,
    yours_to_pick: bool | None,
    itself: bool | None,
) -> float:
    """:func:`per_use` of a use that had its object (``Use.there``): what a use of its
    kind takes over the chance that a creature it may be aimed at is there, which its
    line's count holds (CR 603.3d), or its spell's own casts (CR 601.2c), so all of it
    that is left is whether it takes that creature. A price is paid in full."""
    if link.role == "cost":
        return _paid_a_use(link) * _chance(link, board) if _sides(link, side) else 0.0
    plain = replace(link, own_use=None, cast_at=False)
    got = per_use(
        plain, board, side, stays, turn, yours_to_pick=yours_to_pick, itself=itself
    )
    there = _a_target_there(plain, board, side, stays, turn)
    return min(got / there, 1.0) * _picked(link) if there else got


def _picked(link: DeathLink) -> int:
    """How many targets a use chooses at the least: one of a damage it divides."""
    return 1 if link.divided else link.targets * link.mode_times


def _a_target_there(
    link: DeathLink, board: Board, side: Side, stays: Stays, turn: float | None
) -> float:
    """The targets a use of ``link`` finds, as :func:`per_use` reads them: what the same
    use would take of ``side`` if it destroyed each creature it is aimed at."""
    bare = replace(
        link,
        own_use=None,
        cast_at=False,
        route="destroy",
        verb="Destroy",
        certain=True,
        amount=None,
        divided=False,
        targets=1 if link.divided else link.targets,
        bite=False,
        refires=False,
        size_wait=1.0,
        colourless=False,
        conditional=False,
        held_share=None,
        branch=(),
    )
    level = 1.0
    if _sides(bare, side) == ("theirs",) and _levelled(bare, board):
        level = board.kill_level
    return per_use(bare, board, side, stays, turn) / level


def _a_part_taken(
    link: DeathLink,
    board: Board,
    side: str,
    turn: int | None,
    *,
    out: bool,
    aimed: bool,
) -> float:
    """:func:`_edict_takes` of "half the creatures they control" (``DeathLink.
    goes_at``): the half of each count of the spread, of a player who has one where
    the use is timed (``aimed``)."""
    first, each = link.goes_at
    spread = board.spread(side, turn, out=out)
    taken = sum(share * len(range(first, n + 1, each)) for n, share in spread)
    if aimed and side != "yours":
        some = taken / sum(share for n, share in spread if n)
        others = board.players(side) - 1 if link.each_player else 0
        return some + others * taken
    return taken * (board.players(side) if link.each_player else 1)


def _edict_takes(
    link: DeathLink,
    board: Board,
    side: str,
    named: float,
    turn: int | None,
    *,
    out: bool = False,
    aimed: bool = False,
    itself: bool | None = None,
) -> float:
    """The creatures a sacrifice another player is made to make takes, from
    the measured spread of counts (Dan's decision 6, 2026-11-30): each player
    it asks gives up as many of its number as they have of the creatures it
    names, ``sum over j of P(N >= j)``. One player asked (the caster's target
    or the player attacked) is taken as the one with the most such creatures:
    the caster chooses whom (stated; the link's facts do not tell a chosen
    player from a watched one); the active player on each player's turn is
    that player.

    ``aimed``: a sacrifice its player times (:func:`timed`) is cast when an
    opponent has a creature, so that opponent gives up as many of its number
    as they have (:meth:`Board.timed_takes`): Diabolic Edict on a chosen
    opponent takes 1. Made of several opponents, it is timed for one of them
    (stated) and each other has creatures at the pooled spread's shares:
    "each opponent sacrifices a creature" (Fleshbag Marauder) takes
    1 + 2 x 0.59 in Commander.

    On your side with the card out (``out``: a creature of yours), the card is
    one of your creatures; where its own filter leaves it out (``itself``
    ``False``: "a non-Elf creature" on an Elf — Ruthless Winnower) it is not
    one the use can take: the others, each named with chance ``named``, give
    up as many of the number as they hold. Where the card meets its filter, or
    the read can't tell (``None``), every creature out is one it can take."""
    players = board.players(side)
    if link.goes_at and named == 1:
        return _a_part_taken(link, board, side, turn, out=out, aimed=aimed)
    number = (link.amount or 1) * link.mode_times
    if ALL_BUT_ITS_HOST in link.narrowed and side != "yours":
        # "sacrifices a creature other than enchanted creature": the card is on one of
        # that player's creatures, so it takes one of those past it
        host = board.named_at_least(side, 1, turn=turn)
        past = replace(board, taken=board.taken + 1).named_at_least(side, 1, turn=turn)
        return past / host if host else 0.0
    if aimed and side != "yours":
        first = board.timed_takes(((side, 1),), named, number)
        if not link.each_player:
            return first
        return first + (players - 1) * sum(
            board.named_at_least(side, j, named) for j in range(1, number + 1)
        )
    if side == "yours":
        if out:
            # the card itself is a creature of yours that is out
            spread = board.spread(side, turn, out=True)
            if itself is not False:
                return sum(share * min(count, number) for count, share in spread)
            # the others: E[min(number, Bin(count - 1, named))]
            return sum(
                share
                * sum(
                    math.comb(count - 1, m)
                    * named**m
                    * (1 - named) ** (count - 1 - m)
                    * min(m, number)
                    for m in range(count)
                )
                for count, share in spread
            )
        return sum(
            board.named_at_least(side, j, named, turn) for j in range(1, number + 1)
        )
    if link.each_player:
        return players * sum(
            board.named_at_least(side, j, named, turn) for j in range(1, number + 1)
        )
    if link.active_player:
        # the active player's, on each player's turn (Defiler of Souls): that
        # one player's creatures, whoever they are
        return sum(
            board.named_at_least(side, j, named, turn) for j in range(1, number + 1)
        )
    return sum(
        1.0 - (1.0 - board.named_at_least(side, j, named, turn)) ** players
        for j in range(1, number + 1)
    )


#: The card's own combat events with another creature in them
#: (``DeathLink.combat``): an opposing creature is there whenever one comes.
_MEETS_A_CREATURE: frozenset[str] = frozenset(
    {"blocks", "becomes_blocked", "blocksorbecomesblocked", "damage_creature"}
)

#: The narrowing tokens of an attacking creature: one attacking, and one that
#: attacked this turn (phase's ``AttackedThisTurn``: "destroy that creature
#: if it attacked this turn" at the next end step — Berserk), which the board
#: reads alike: a card that names it is held until an attack as one naming
#: an attacking creature is, and the creatures that attacked in a turn are
#: those that were attacking (CR 508.4 leaves out only a creature put onto
#: the battlefield attacking, which "never 'attacked'"; the board has no
#: share for it).
_ATTACKED: frozenset[str] = frozenset({"Attacking", "AttackedThisTurn"})

#: The narrowing tokens of a combat state.
_COMBAT_STATES: frozenset[str] = frozenset(
    {*_ATTACKED, "Blocking", "Either:Attacking|Blocking"}
)

#: What a removal waits for that may only aim at an attacking, or at an attacking or
#: blocking, creature (:func:`_waits_for_combat`).
_IN_COMBAT: frozenset[str] = frozenset({"Attacking", "Either:Attacking|Blocking"})


@functools.cache
def combat_targets() -> Mapping[str, Any]:
    """The pinned count of a removal that waits for combat
    (``data/combat_targets.json``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/combat_targets.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _waits_for_combat(link: DeathLink, side: Side) -> DeathLink | None:
    """``link`` with no such limit, where it is a removal of ONE opposing creature, by a
    spell or an ability used once (not ``link.repeatable``: its card is discarded or
    given up for it, Eiganjo's channel), that may only be aimed at an attacking, or an
    attacking or blocking, one: it takes the counted share (:func:`combat_targets`) of
    what that removes. ONE share for the two kinds (ruling G728; an attacking creature
    is "attacking or blocking" too). Before the count the first kind read as a plain
    kill (the attacker there whenever the use comes, :func:`per_use`) and the second
    about .8 of one (the share of the board in combat over the spread of creatures
    there): an order nothing had counted. Counted on instants of limited HELD until
    their attacker comes; stated for an ability used once; carried elsewhere. Not an
    ability a permanent uses turn after turn (Desert), which needs an attacker EACH
    turn, outside the counted kind: it keeps the reading of the line's base. Not a
    sweep, your own attacker, nor a trigger, whose moment nobody waits for (one on
    combat damage finds its attacker there: Vengeful Pharaoh)."""
    narrowed = tuple(t for t in link.narrowed if t not in _IN_COMBAT)
    if (
        narrowed == link.narrowed
        or side != "theirs"
        or link.reach != "one"
        or not link.targeted
        or link.combat
        or link.delivery not in ("spell", "activated")
        or (link.delivery == "activated" and link.repeatable)
        or link.whose not in ("theirs", "either")
    ):
        return None
    return replace(link, narrowed=narrowed)


def waits_for_a_partner(link: DeathLink, side: Side) -> tuple[DeathLink, str] | None:
    """``link`` with no such limit, and the limit's token, where it is a removal of ONE
    opposing creature, by a spell or an ability used once, that may only be aimed at a
    creature by the kind it fought this turn (:data:`PARTNER`: "that blocked or was
    blocked by a legendary creature this turn"): its card is held until such a fight
    has been (ruling G787), as :func:`_waits_for_combat`'s is until an attack."""
    tokens = [t for t in link.narrowed if t.startswith(f"{PARTNER}:")]
    if (
        not tokens
        or side != "theirs"
        or link.reach != "one"
        or not link.targeted
        or link.combat
        or link.delivery not in ("spell", "activated")
        or (link.delivery == "activated" and link.repeatable)
        or link.whose not in ("theirs", "either")
    ):
        return None
    narrowed = tuple(t for t in link.narrowed if t not in tokens)
    return replace(link, narrowed=narrowed), tokens[0]


def partner_wait(card: dict, token: str, board: Board) -> float:
    """The chance that such a fight has been on some turn since ``card`` could be cast,
    while the game lasts (``Board.reaches``; held from the turn its mana value allows,
    :meth:`Arrival.first`: the draw is counted once, in the cast share this
    multiplies). STATED, no fight by kind was counted. A turn's chance: the chance of an
    attack (``attack_rate / attacking_in_an_attack``) times the blockers in one, times
    the kind's share of the creatures (``Board.names``' reading of the token), times the
    creatures that can block: theirs at your attack, yours at each opponent's (an attack
    on another player counted as one on you). The partner is yours."""
    per_fight = board.names((token,))
    attack = board.attack_rate / board.attacking_in_an_attack
    first = board.arrival.first(printed_value(card))
    last = len(board.reaches) - 1
    found, none = 0.0, 1.0
    for turn in range(first, last + 1):
        at = min(turn, last - 1)
        there = board.mean_on("theirs", at)
        there += board.opponents * board.mean_on("yours", at)
        chance = min(1.0, attack * per_fight * there)
        found += board.reaches[turn] / board.reaches[first] * none * chance
        none *= 1 - chance
    return found


#: The quick pass's word of a removal of 1 damage or -1/-1, read by the next size's
#: count (row R3.3).
SMALLEST = "a size of 1, read as held for its size as often as a size of 2"


def size_wait_read(link: DeathLink, board: Board) -> tuple[float, bool]:
    """How much oftener than the board gives it a creature small enough stands there on
    the cast of a spell of ``link``'s size (``data/general_inputs.json``'s
    ``waits_for_its_size``), and whether that is the quick pass's reading (a size of 1,
    by the next size's figure); 1 for a size or a board nobody counted."""
    held = _figure("waits_for_its_size")
    sizes = held["by_route"].get(link.route)
    if sizes is None or held["boards"].get(board.name) != "measured":
        return 1.0, False
    size = str(link.amount)
    quick = size in held["quick_pass"]
    counted = sizes.get(held["quick_pass"].get(size, size))
    return (float(counted["value"]), quick) if counted else (1.0, False)


def held_for_its_size(card: dict, link: DeathLink) -> bool:
    """Whether ``link`` is of the kind the count of small removal spells covers: a spell
    whose one removal is a fixed damage or -N/-N to one target creature. Out, as the
    count left them out: a mode, a second face, any other limit on its target, damage
    divided or done to several, a second removal (its size grows, an "instead", two
    creatures go), a copy of it, a second way to cast it, and a boost of a creature
    beside (it is a trick too). Each line keeps out a card nothing else here does; the
    size itself is :func:`size_wait_read`'s to ask."""
    if (
        link.delivery != "spell"
        or not link.targeted
        or link.targets != 1
        or link.modal
        or link.faces
        or link.narrowed
    ):
        return False
    from mtg_utils._analysis.links.boosts import card_boost_links
    from mtg_utils._analysis.links.ways import cast_for_its_mana_alone

    # the same damage at a planeswalker or a battle is no second removal
    beside = DAMAGE_ROUTES.values()
    if sum(one.route not in beside for one in card_leave_links(card)) != 1:
        return False
    # what it does to a creature's body: its own -N/-N at most, so one number
    changes = card_boost_links(card)
    own = [boost for boost in changes if (boost.power or 0) <= 0]
    return (
        len(changes) <= (link.route == "shrink")
        and len(own) == len(changes)
        and cast_for_its_mana_alone(card)
    )


def _waits_for_its_size(card: dict, link: DeathLink, board: Board) -> DeathLink:
    """``link`` with how much oftener a creature small enough is there on its cast
    (:attr:`DeathLink.size_wait`): its player holds a removal of a small size until it
    kills. Read on the opponent's creatures alone (:func:`per_use`)."""
    wait, _quick = size_wait_read(link, board)
    if wait == 1 or not held_for_its_size(card, link):
        return link
    return replace(link, size_wait=wait)


def left_for_a_player(
    kill: DeathLink, board: Board, stays: Stays, turn: float, *, held: bool
) -> float:
    """The share of the uses of ``kill``, damage at ONE target, that kill no creature of
    an opponent's on ``turn``: at most so many hit a player (CR 115.4). ``held``: its
    player waits with it for a creature small enough (:func:`held_for_its_size`)."""
    wait = size_wait_read(kill, board)[0] if held else 1
    taken = per_use(replace(kill, size_wait=wait), board, "theirs", stays, turn)
    return max(0.0, 1 - taken)


#: Narrowings that name a creature by what it did in combat, whose kills the
#: replay data files as combat kills (``end-turn-check.txt``): the creature
#: blocking the card (phase's ``BlockingSource`` — Knight of Dusk) and one
#: that dealt damage this turn (``DealtDamageThisTurn``, a source: "that
#: dealt damage to you this turn" — Reciprocate, Retaliate; not
#: ``WasDealtDamageThisTurn``, one that was dealt damage — Fatal Blow, a
#: kind of its own). A timed kill of them keeps main's reading.
_COMBAT_NARROWINGS: frozenset[str] = frozenset(
    {"BlockingSource", "DealtDamageThisTurn"}
)


def reach_at(turn: float, board: Board) -> float:
    """The share of games that reach own turn ``turn``, a turn between two read
    between theirs (the fourth review: a fractional cast turn is not rounded)."""
    low = max(1, math.floor(turn))
    frac = turn - low if turn >= 1 else 0.0

    def on(t: int) -> float:
        return board.reaches[t] if t < len(board.reaches) else 0.0

    return on(low) * (1 - frac) + on(low + 1) * frac


def cast_turns(
    mana_value: float, board: Board, stays: Stays | None = None
) -> tuple[tuple[int, float], ...]:
    """``(turn, share)``: the share of seen copies of a card of ``mana_value``
    cast on each own turn (:attr:`Board.arrival`, by the card's class from
    ``stays``; with no class, on curve: the share of games that reach the turn
    it can first be cast). :func:`cast_by` is their sum."""
    cls = arrival_class(stays) if stays is not None else NO_CLASS
    return tuple(
        (turn, share * board.reaches[turn])
        for turn, share in board.arrival.turns(mana_value, board.reaches, cls)
        if turn < len(board.reaches)
    )


def cast_by(mana_value: float, board: Board, stays: Stays | None = None) -> float:
    """The share of seen copies of a card of ``mana_value`` that are cast
    (:func:`cast_turns` summed)."""
    return sum(q for _turn, q in cast_turns(mana_value, board, stays))


#: What a card is while it is out, for how long it stays (``stays``):
#: a creature, another permanent, or ``""`` for one whose stay is not counted.
Stays = Literal[
    "creature",
    "other",
    "other_land",
    "spell",
    "removal_spell",
    "sweep_spell",
    "planeswalker",
    "rock",
    "mana_creature",
    "land",
    "adventure",
    "",
    "class",
]


#: The enchantment subtype whose stay is counted apart (CR 717.1).
CLASS = "\N{EM DASH} Class"


def stays_as(card: dict) -> Stays:
    """What ``card`` is on the battlefield, by its front face's type line: a
    creature dies sooner than an artifact or an enchantment does, and a
    planeswalker has a stay of its own (``Board.survives_planeswalker``).
    Stated simplification: a back face reached by transforming is read as
    its front."""
    types = str(card.get("type_line") or "").partition("//")[0].partition("—")[0]
    if "Creature" in types:
        return "creature"
    if "Planeswalker" in types:
        return "planeswalker"
    # an instant or sorcery: no stay of its own (a link that lasts reads the
    # noncreature curve, as before), the instant-or-sorcery arrival (the
    # seventh review: it read the other-permanent row)
    if "Instant" in types or "Sorcery" in types:
        return "spell"
    if "Land" in types:
        # a land is read as another permanent, but it is not in the stay per
        # copy's population (lands keep theirs: Dan's ruling of 2026-12-01)
        return "other_land"
    if CLASS in str(card.get("type_line") or "").partition("//")[0]:
        # a Class has its own counted stay (``gates.class_stay``)
        return "class"
    return "other"


#: What a card is on the battlefield (:func:`stays_as`) that is no body, nor a land.
NO_BODY = frozenset({"other", "class", "rock"})


def _cast_turn_cell(table: StayTable, key: str, later: int, cast: int) -> float | None:
    """A stay table's share for ``key`` cast on own turn ``cast``, ``later``
    turns on; ``None`` where the table has no such cell."""
    by_cast = dict(table).get(key)
    if by_cast and 1 <= cast <= len(by_cast) and 0 <= later < len(by_cast[cast - 1]):
        return by_cast[cast - 1][later]
    return None


def _still_out(
    board: Board,
    stays: Stays,
    later: int,
    cast: int = 0,
    mana_value: float | None = None,
) -> float:
    """:func:`_own_stay`, held to the face the board is read for (:class:`Face`)."""
    own = _own_stay(board, stays, later, cast, mana_value)
    if board.face is None or mana_value is None:
        return own
    return board.face.stay(own, cast, later)


def _own_stay(
    board: Board,
    stays: Stays,
    later: int,
    cast: int = 0,
    mana_value: float | None = None,
) -> float:
    """The share of permanents of that kind still in play ``later`` of your
    turns after the cast on own turn ``cast``: for a creature or another
    permanent of ``mana_value``, the share of such copies still in play by
    class, mana value and cast turn (``Board.stay_by_copy``); without a mana
    value (a token), for a land read as another permanent, or where that has
    no cell, E29's stay by class and cast turn (``Board.stay_by_cast_turn``);
    else the board's own curve (``Board.survives_creature`` /
    ``survives_other``, and for the mana number's links ``survives_rock`` /
    ``survives_mana_creature`` / ``survives_land``), past it falling by its
    last step each turn."""
    if not stays or stays == "adventure":
        return 1.0
    own = board.own_stay[cast] if cast < len(board.own_stay) else ()
    if mana_value is not None and stays in NO_BODY and 0 <= later < len(own):
        return own[later]
    if stays in ("removal_spell", "sweep_spell"):
        stays = "spell"
    if stays == "class":
        from mtg_utils._analysis.links.gates import class_stay

        return class_stay(later)
    if stays == "other_land":
        stays, mana_value = "other", None
    if stays in ("creature", "other"):
        if mana_value is not None:
            # the copy, by its mana value (Dan's ruling of 2026-12-01)
            mv = min(7, max(0, math.ceil(mana_value)))
            measured = _cast_turn_cell(board.stay_by_copy, f"{stays}|{mv}", later, cast)
            if measured is not None:
                return measured
        # the share still in play by the turn it was cast on (E29 v1.1)
        measured = _cast_turn_cell(board.stay_by_cast_turn, stays, later, cast)
        if measured is not None:
            return measured
    table = {
        "creature": board.survives_creature,
        "planeswalker": board.survives_planeswalker,
        "rock": board.survives_rock,
        "mana_creature": board.survives_mana_creature,
        "land": board.survives_land,
    }.get(stays, board.survives_other)
    if later < len(table):
        return table[later]
    step = table[-1] / table[-2]
    return table[-1] * step ** (later - len(table) + 1)


# :func:`from_turn`'s answers on each board object (``card_reads.kept_on``)
_TURNS_KEPT: dict = derived_memo()


def from_turn(
    arrived: int,
    board: Board,
    stays: Stays = "",
    wait: int = 0,
    mana_value: float | None = None,
    share: float = 1.0,
) -> tuple[tuple[int, float], ...]:
    """Each of your turns from own turn ``arrived`` (``wait`` turns later)
    that something put onto the battlefield on that turn is still there, with
    its weight: ``share`` (a copy's arrival share; 1 for what is there for
    sure) times the share of games that reach the turn and, where ``stays``
    says what it is, the share of such permanents still in play that many
    turns on (:func:`_still_out`: a card of ``mana_value`` by its own stay;
    with none, a made token's, the stay by class and the turn it arrived)."""
    kept = kept_on(_TURNS_KEPT, board)
    asked = arrived, stays, wait, mana_value, share
    if (got := kept.get(asked)) is None:
        if len(kept) >= KEPT_MOST:
            kept.clear()
        got = kept[asked] = tuple(
            (
                turn,
                share
                * reach
                * _still_out(board, stays, turn - arrived, arrived, mana_value),
            )
            for turn, reach in enumerate(board.reaches)
            if turn >= arrived + max(0, wait)
        )
    return got


#: How many of your turns a use waits after a copy arrives: one number for
#: every copy, or one read off each copy's own arrival turn (``None``: that
#: copy's use never comes; :func:`refill_wait`).
Wait = int | Callable[[int], int | None]


def _lag_at(wait: Wait, cast: int) -> int | None:
    """:data:`Wait` for the copy that arrives on own turn ``cast``."""
    return wait if isinstance(wait, int) else wait(cast)


def turn_weights(
    mana_value: float,
    board: Board,
    stays: Stays = "",
    wait: Wait = 0,
) -> tuple[tuple[int, float], ...]:
    """Each of your turns a card of ``mana_value`` is out, from the one it can
    first be cast (and ``wait`` turns more: a creature's {T} ability waits out
    summoning sickness, CR 302.6), with its weight: the share of games that
    reach it and, where ``stays`` says what the card is, the share of such
    permanents still in play that many turns after the cast (E19: a creature
    is gone half the time within three turns; on limited by its mana value
    and cast turn, :func:`_still_out`), each copy by its own arrival
    (:func:`from_turn`). :func:`turns_out` is their sum; a resource that
    lasts counts each from the turn it arrives."""
    profiles = arrival_profiles(mana_value, board, stays, wait)
    if len(profiles) == 1:
        return profiles[0][1]
    out: dict[int, float] = {}
    for _cast, weights in profiles:
        for turn, weight in weights:
            out[turn] = out.get(turn, 0.0) + weight
    return tuple(sorted(out.items()))


def arrival_profiles(
    mana_value: float, board: Board, stays: Stays = "", wait: Wait = 0
) -> tuple[tuple[int, tuple[tuple[int, float], ...]], ...]:
    """:func:`turn_weights` kept apart by the turn the card arrives: for each
    arrival turn, the weights of the turns out from it (its share times
    :func:`from_turn`; a copy whose ``wait`` never ends has none). A stock a
    cost spends (life, lands) is counted from each arrival on its own
    (:func:`supply_over`)."""
    return tuple(
        (cast, from_turn(cast, board, stays, lag, mana_value, share))
        for cast, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
        if (lag := _lag_at(wait, cast)) is not None
    )


def once_after(
    mana_value: float, board: Board, stays: Stays, later: Wait, ready: int = 0
) -> tuple[tuple[int, float], ...]:
    """A one-shot use ``later`` of your turns after each copy of a card of
    ``mana_value`` arrives (:func:`use_turns`: one held back, as by summoning
    sickness), and not before own turn ``ready`` (the first turn the mana the
    ability asks is there): for each copy, its arrival share times the share
    of games that reach the turn of use and, where ``stays`` says what the
    card is, the share of such copies still out by then (:func:`_still_out`);
    with no ``ready``, the first weight :func:`turn_weights` gives that copy
    with ``wait``. Never above the use with no wait (the board's reach does
    not grow by turn, and a stay is a share)."""
    out: dict[int, float] = {}
    for cast, share in board.arrival.turns(
        mana_value, board.reaches, arrival_class(stays)
    ):
        lag = _lag_at(later, cast)
        if lag is None:
            continue
        turn = max(cast + lag, ready)
        if turn >= len(board.reaches):
            continue
        still = _own_stay(board, stays, turn - cast, cast, mana_value)
        if board.face is not None:
            still = board.face.used(still, cast, turn - cast)
        weight = share * board.reaches[turn] * still
        if weight:
            out[turn] = out.get(turn, 0.0) + weight
    return tuple(sorted(out.items()))


def _arrival_weighted(
    mana_value: float,
    board: Board,
    stays: Stays,
    wait: Wait,
    first: float,
    later: float = 1.0,
) -> tuple[tuple[int, float], ...]:
    """:func:`turn_weights` with the turn each copy arrives weighed at
    ``first`` and its later turns at ``later`` (:func:`use_turns`'
    ``arrival_rate`` and ``arrival_share``)."""
    merged: dict[int, float] = {}
    for cast, weighed in arrival_profiles(mana_value, board, stays, wait):
        for turn, weight in weighed:
            each = first if turn == cast else later
            merged[turn] = merged.get(turn, 0.0) + weight * each
    return tuple(sorted(merged.items()))


def supply_over(
    board: Board,
    kind: str,
    profiles: tuple[tuple[int, tuple[tuple[int, float], ...]], ...],
    upto: int | None = None,
) -> float:
    """:meth:`Board.supply` over each arrival's own turns out (a stock is
    what is past the reserve on the turn the card arrives, plus what comes
    after: the seventh review found it read at the first, tiny arrival share
    of the merged weights), up to own turn ``upto``."""
    return sum(
        board.supply(kind, tuple(w for w in weights if upto is None or w[0] <= upto))
        for _cast, weights in profiles
    )


def turns_out(
    mana_value: float, board: Board, stays: Stays = "", wait: int = 0
) -> float:
    """Your turns, on average, that a card of ``mana_value`` is out, from the
    one it can first be cast (:func:`turn_weights`, summed)."""
    return sum(weight for _turn, weight in turn_weights(mana_value, board, stays, wait))


#: The steps a permanent cast in a main phase has already passed that turn:
#: your upkeep, your draw step and your first main phase (taken as the main
#: phase a permanent is cast in, since most are cast before combat).
PASSED_STEPS: frozenset[str] = frozenset({"Upkeep", "Draw", "PreCombatMain"})

#: An exerted permanent doesn't untap during its controller's next untap step
#: (CR 701.43a: "To exert a permanent, you choose to have it not untap during
#: your next untap step"), so an attack that exerts it comes at most every
#: other turn (:meth:`Board.combat_rate`, ``exerted``: halved, G74's reading;
#: the backlog's). An activated ability whose cost exerts it reads the skipped
#: untap itself (:func:`skipped_untap`, the owner's G88).
EXERT_EVERY = 2


def skipped_untap(rate: float) -> float:
    """A tap ability used on a share ``rate`` of the turns it could be, whose
    cost exerts its card (``deaths.EXERTED``): each use costs the next turn's
    untap (CR 701.43a), so it is used on ``rate / (1 + rate)`` of its turns:
    every other turn where ``rate`` is 1, nearly ``rate`` where it is seldom
    used (the owner's G88)."""
    return rate / (1 + rate)


class _Stepped(Protocol):
    """A link's step facts (``deaths.event_facts``): a death link or a body
    link."""

    @property
    def step(self) -> str: ...
    @property
    def turns(self) -> str: ...


def own_turn_step(link: _Stepped) -> str:
    """The step a trigger waits for where it is on its controller's own turns
    only (``turns`` ``""``: "At the beginning of your upkeep"), else ``""``:
    a step on an opponent's turn, or on each player's ("At the beginning of
    each upkeep" — Verdant Force), comes round after the cast and does not
    wait (:func:`use_turns`), though on each player's the arrival round loses
    your own use of a passed step (:func:`passed_step_share`). The one test
    for the removal number and ``bodies``; the mana number passes its step
    whoever's turn it is, since the mana it counts is made on your own."""
    return link.step if link.turns == "" else ""


def passed_step_share(
    link: _Stepped,
    turns: float,
    *,
    yours: bool = True,
    share: float | None = None,
) -> float | None:
    """The share of a round's uses that a step trigger on every player's turn
    (``turns`` ``"each"``: "At the beginning of each upkeep" — Verdant Force)
    still has in the round its card arrives, where a round holds ``turns``
    uses, your own turn's among them where ``yours``: :func:`use_turns`'
    ``arrival_share`` (times ``share``, one the link already has). The
    numbers cast a permanent in its controller's main phase (a creature,
    an artifact, an enchantment "during a main phase of their turn when the
    stack is empty": CR 302.1, 301.1, 303.1), after that turn's upkeep and
    draw step (CR 500.1: "beginning, precombat main, combat, postcombat
    main, and ending"; CR 501.1: "untap, upkeep, and draw"), and an "at the
    beginning of" trigger triggers as its step begins (CR 603.2b), so at a
    step :data:`PASSED_STEPS` names the arrival turn's own use is gone and
    each opponent's in that round is still to come: the round counts
    ``turns - 1``, the later rounds ``turns``. ``share`` where nothing is
    lost: a step the cast turn has not passed (beginning of combat, the end
    step), a trigger on your own turns (it waits a turn,
    :func:`own_turn_step`), on each opponent's or one player's, or a round
    without your turn in it. The removal and card-draw numbers and
    :func:`bodies` read it where they count such a trigger on every player's
    turn (the owner's G46 for the token count)."""
    if link.turns != "each" or link.step not in PASSED_STEPS or not yours or turns <= 0:
        return share
    left = (turns - 1.0) / turns
    return left if share is None else share * left


class _Sick(Protocol):
    """A link's summoning-sickness facts (``deaths.summoning_sick``,
    ``deaths.event_facts``): a removal, card-draw, mana or body link, each a
    dataclass (:func:`wait_routes` reads it with no wait)."""

    __dataclass_fields__: ClassVar[dict[str, Any]]

    @property
    def sick(self) -> bool: ...
    @property
    def combat(self) -> str: ...


@dataclass(frozen=True)
class _Combatant:
    """A refill's producing combat trigger read as a link's sickness facts
    (:func:`refill_paid` through :func:`sick_wait`)."""

    sick: bool
    combat: str


def sick_wait(link: _Sick, board: Board) -> tuple[int, float | None]:
    """How a use waits out summoning sickness (``deaths.summoning_sick``, the
    one read): ``(wait, arrival_share)`` for :func:`use_turns`. A use that
    waits goes off from the turn after the card arrives (``wait`` 1), except
    one of an event its block sets off as well as its attack (it attacks or
    blocks, it blocks or becomes blocked, it deals combat damage to a
    creature), which on the round it arrives goes off at its block's share
    of the round's rate (:meth:`Board.combat_rate`'s ``attacking``): only
    its attack waits (CR 302.6). ``(0, None)`` for a use that does not wait."""
    if not link.sick:
        return 0, None
    if link.combat:
        blocking = board.combat_rate(link.combat, attacking=False)
        if blocking > 0:
            return 0, blocking / board.combat_rate(link.combat)
    return 1, None


def wait_routes[L: _Sick](
    link: L, board: Board, skip: str
) -> tuple[tuple[float, L], ...]:
    """The routes by which a use of ``link`` can come, each as ``(weight,
    reading)``; a number reads the link as the sum of its readings' values,
    each times its weight. A use that waits out summoning sickness
    (``link.sick``) on a card with another route onto the battlefield that
    skips the wait at a cost ``skip`` names (``deaths.wait_skipped_by``:
    ninjutsu, commander ninjutsu or sneak, which return an unblocked
    attacker of yours to its owner's hand, CR 702.49a, 702.49d, 702.190a)
    has two: that route, a cost the board does not price, at the board's one
    condition value (:attr:`Board.conditional`), read with no wait; and the
    hard cast at the rest, read with its wait (the owner's ruling of
    2026-12-03: the two routes weighed as a kicker is). Both keep the card's
    own arrival, the hard cast's (carried: the route's own cost and its
    timing are unread). Any other link has one route, itself, at 1."""
    if not (skip and link.sick):
        return ((1.0, link),)
    taken = board.conditional
    return ((taken, replace(link, sick=False)), (1.0 - taken, link))


def used_again[T: (int, float)](
    profile: tuple[tuple[T, float], ...], loyalty: int | None, board: Board
) -> tuple[tuple[T, float], ...]:
    """``profile``, the uses of a minus loyalty ability on the turns it lands,
    with the later uses counted beside them: where the printed loyalty pays it
    once, twice, or three times or more (``LoyaltyCost.paid``), its uses over the
    walker's life are the counted figure (decision 212, amending 113;
    ``data/loyalty_uses.json``), the uses past the first spread over your later
    turns as the count found them, on the turns the board has and never more
    than the walker is still out. LOW: a use a copy makes past the board's last
    turn is not read. Another ability's ``profile`` comes back as it is."""
    times = getattr(loyalty, "paid", 0)
    if loyalty is None or loyalty >= 0 or not times:
        return profile
    rows = loyalty_uses_input()["minus"]["times"]
    row = rows[str(min(times, len(rows)))]
    more = float(row["uses"]) - 1
    later = {int(k): count for k, count in row["later"].items()}
    out: dict[T, float] = {}
    for turn, used in profile:
        out[turn] = out.get(turn, 0.0) + used
        left = {
            k: n for k, n in later.items() if turn + k < len(board.reaches) and n > 0
        }
        total = sum(left.values())
        for k, n in left.items():
            still = _still_out(board, "planeswalker", k)
            lasts = reach_at(turn + k, board) / reach_at(turn, board)
            again = used * min(more * n / total, lasts * still)
            out[turn + k] = out.get(turn + k, 0.0) + again
    return tuple(sorted(out.items()))


def use_turns(
    delivery: str,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    mana: int | None = None,
    loyalty: int | None = None,
    loyalty_wait: int | None = 0,
    x: int = 0,
    attacked: bool = False,
    rate: float | None = None,
    stays: Stays = "",
    wait: int = 0,
    spare: bool = True,
    step: str = "",
    landfall: bool = False,
    event: str | how_often.Event = "",
    use_kind: str = "",
    arrival_rate: float | None = None,
    arrival_share: float | None = None,
    cap: float = math.inf,
    own_tap: bool = False,
    refill: Refill | None = None,
    exerted: bool = False,
    animation: tuple[int, str] | None = None,
) -> tuple[tuple[int, float], ...]:
    """How many times an ability goes off on each of your turns, as ``(turn,
    uses)``, for a card of ``mana_value`` cast on the first turn it can be;
    :func:`times` is their sum. One that does not repeat goes off once, in the
    games that reach that turn; one that comes later than the card arrives
    (held back, at a passed step, on a landfall) only while the copy is still
    out (:func:`once_after`). One that repeats goes off on each of your turns
    the card is out: once for a step trigger, a static or a free ability, less
    often for an ability that asks mana, an attack, or another event. An
    activated ability waits for the turn its own mana is there too, the later
    of the card's mana value and the ability's mana (the card cast on an
    earlier turn; stated, not measured: Dan's decision, 2026-11-29), and each X
    in its cost asks ``costs.X_COST_VALUE`` mana (stated, not measured: Dan's
    decision, 2026-11-29). A loyalty ability (CR 606.2) is used as CR 606.3
    allows, one a turn: a plus or zero ability each of your turns the walker
    is out; a minus the walker can pay as it lands as often as counted
    (:func:`used_again`, decision 212); one it must first save for once, as soon
    as the walker can pay it, ``loyalty_wait`` turns of its plus ability later,
    and an ultimate (costing more than the walker enters with, and no minus of
    the card's costs more; one no plus ability gets to is never used) in the
    share of games the walker is still out that many turns after the cast
    (``stays``: its own stay, Dan's decision, 2026-11-30). ``rate`` is how
    often per turn a trigger goes off where its link says more than its
    delivery does (the
    card's own combat: :meth:`Board.combat_rate`). ``wait`` holds an ability
    back that many turns after the cast (summoning sickness, CR 302.6; a
    one-shot by :func:`once_after`, never sooner than the mana it asks),
    and ``spare=False`` gives an ability that asks mana every turn it can be
    used, not a share of your mana (one that adds more mana than it
    asks pays for itself: ``links.mana_impact``). A trigger at a step of your
    own turns that the cast turn has passed (``step`` in
    :data:`PASSED_STEPS`: your upkeep, draw step or first main phase) first
    goes off the turn after the cast, once or repeatable (Dan's decision,
    2026-11-30: one code path for both numbers); one at beginning of combat or
    the end step can go off that turn. A ``landfall`` trigger (a land of
    yours entering, ``deaths.watches_your_land_entering``) goes off on each
    turn at the measured share of turns you play a land
    (:meth:`Board.land_drop_on`; Dan's decision, 2026-11-30), from the turn
    after the cast: the card is cast on curve, so the cast turn's land was
    played first, to pay for it, and that landfall has passed, as a passed
    step has. A trigger on a creature of yours dying or leaving (``event``,
    ``DeathLink.rate_event``) goes off at the measured rate of each turn's
    round (:meth:`Board.your_creatures_leaving`; Dan's decision,
    2026-11-30); on any other event a row counts (``how_often.Event``), at that row's
    rate by turn (ruling G723). ``bodies`` and the mana number take the same path. With
    ``arrival_rate``, a trigger given its ``rate`` goes off at that rate on
    the turn each copy arrives and at ``rate`` on its later turns (the card-
    draw number's cast triggers: two measured rates, the owner's ruling 11 of
    2026-12-02). With ``arrival_share``, a repeatable use goes off on the
    turn each copy arrives at that share of its rate (:func:`sick_wait`: a
    trigger its block sets off as well as its attack, of a creature that
    can't attack yet; :func:`passed_step_share`: a trigger on every player's
    turn at a step the cast turn has passed). With ``cap``, a repeatable use
    goes off no more than that many times a turn on any turn it is out: a
    supply each use gives up (the mana number's creatures to sacrifice for a
    trigger, ``links.mana_impact``) caps its own rate rather than
    multiplying it.
    With ``own_tap``, the use asks mana and taps a land the turn's mana
    counts, the card itself (on curve the turn's mana is one land a turn,
    :meth:`Arrival.first`): "The tap symbol in an activation cost means 'Tap
    this permanent.' A permanent that's already tapped can't be tapped again
    to pay the cost" (CR 107.5), so the land's own mana cannot pay for it and
    the mana it asks comes from the turn's other lands, there one turn after
    the asked mana is: a one-shot is not ready before that turn, and a
    repeatable one is held back a turn past its mana (a wait it shares with
    one held back for another reason, not added to it). The measured use-rate
    path does not read it. With ``refill``, the cost spends what the card's
    own text makes (:class:`supplies.Refill`): the ability waits for the turn
    that first pays a use (:func:`refill_wait`, a wait it shares with the
    others), and never goes off where none ever comes; how often the refill
    pays again bounds the uses (``paced``, :func:`counter_bound`). With
    ``exerted``, a repeatable use whose cost exerts its card reads each
    turn's rate through :func:`skipped_untap`. With ``animation`` (the mana
    and use-rate kind of the card's own ability that makes it a creature
    until end of turn, ``deaths.animated_by``), a repeatable trigger on the
    card's own combat goes off only on a turn that ability is used: its
    measured use rate each turn (from the turn after the card arrives where
    the use waits out summoning sickness, CR 302.6), times the trigger's own
    rate in that turn."""

    if refill is not None and refill.counted:
        return energy_turns(refill.counted, mana_value, board, stays)
    if land_uses.counted(use_kind):
        # a land's own ability whose cost is the land: given up late, as counted
        return land_uses.uses(use_kind, board)
    if five_colours.counted(use_kind, board):
        return five_colours.uses(
            use_kind, mana_value, board, stays, repeatable=repeatable
        )
    cls = arrival_class(stays)
    counted = isinstance(event, how_often.Event) and rate is None
    if (
        landfall
        or counted
        or (delivery == "triggered:phase" and step not in PASSED_STEPS and rate is None)
    ):
        board = on_own_turn(board)

    def once(value: float) -> tuple[tuple[int, float], ...]:
        return tuple(
            (turn, share * board.reaches[turn])
            for turn, share in board.arrival.turns(value, board.reaches, cls)
            if turn < len(board.reaches) and share * board.reaches[turn]
        )

    if loyalty is not None:
        if not repeatable and loyalty >= 0:
            # a plus or zero ability that removes the walker (Ajani, Strength
            # of the Pride's 0: "exile Ajani and …") is used once
            return once(mana_value)
        if loyalty >= 0:
            return turn_weights(mana_value, board, stays, wait)
        if loyalty_wait is None:
            return ()
        # an ultimate is reached only after the turns of plus that pay for
        # it, each copy that many of your turns after its own arrival, and
        # only if the walker is still out by then (its own stay,
        # ``Board.survives_planeswalker``; Dan's decision, 2026-11-30); of
        # those, the counted share that uses it (:func:`loyalty_uses_input`)
        if not loyalty_wait:
            return used_again(once(mana_value), loyalty, board)
        # one it must first save for that is not the costliest minus: once
        used = ultimate_share() if getattr(loyalty, "ultimate", True) else 1
        return tuple(
            (turn, weight * used)
            for turn, weight in once_after(mana_value, board, stays, loyalty_wait)
        )

    def after(base: int, more: int = 0) -> Wait:
        # ``base`` turns, or the turn the card's own refill first pays a
        # use, whichever is later (each copy by its own arrival), and
        # ``more`` turns past it
        if refill is None:
            return base + more
        return lambda cast: (
            None
            if (filled := refill_wait(refill, cast, board)) is None
            else max(base, filled) + more
        )

    asked = float(mana or 0) + x * X_COST_VALUE
    start = max(mana_value, asked)
    # a land of yours entering: under the on-curve cast the cast turn's land
    # was played first, to pay for the card, so that landfall has passed
    # (a warped cast is cheap for its turn: its player holds the land for it)
    landed = landfall and not isinstance(board.face, OneTurn)
    passed = int((delivery == "triggered:phase" and step in PASSED_STEPS) or landed)
    # a land that taps itself to pay: what it asks is the other lands' mana,
    # one more land than the mana asked (CR 107.5)
    own = int(own_tap and asked > 0)
    if (bearer := how_often.bearer_stays(event)) and rate is None:
        # an Aura's trigger on its one object's leaving: once, as that object leaves
        return leave_turns(start, board, bearer)
    if isinstance(event, how_often.Event) and event.single and rate is None:
        # one use in all, the first time its event comes while the card is out
        came = arrival_profiles(start, board, stays, after(wait, passed))
        return how_often.first(event, board, came)
    if not repeatable:
        if wait > 0 or passed or own or refill is not None:
            # a one-shot held back ``wait`` turns (summoning sickness, CR
            # 302.6: a {T} ability, a trigger on the card's own attack; the
            # mana number's activation of a card that enters tapped or asks
            # mana), or at a step of your turn the cast turn has passed, or
            # on a land of yours entering, goes off as a repeatable one first
            # can: that many turns after each copy arrives, and not before
            # the ability's own mana is there (and a land's own tap, beside
            # it), in the games that reach that turn and while the copy is
            # still out; not as a card that much dearer
            paid = asked + own
            ready = board.arrival.first(paid) if paid > mana_value else 0
            return once_after(mana_value, board, stays, after(wait + passed), ready)
        # a one-shot on the turn the card arrives; one asking more mana than
        # its card with no wait keeps the dearer card's arrival until the
        # use-rate rows it waits for are measured (ADR-0070's amendment "a
        # one-off use is counted where its card is still out")
        return once(start)
    if animation is not None:
        mana_in, kind = animation
        each = (
            rate
            if rate is not None
            else board.attack_rate
            if delivery == "triggered:attacks"
            else board.event_rate
        )
        animated = use_turns(
            "activated",
            mana_value,
            board,
            repeatable=True,
            mana=mana_in,
            stays=stays,
            wait=wait,
            use_kind=kind,
        )
        return tuple((turn, used * min(each, cap)) for turn, used in animated)
    if use_kind and delivery in ("activated", "granted:activated"):
        # the measured use rate (Dan's rulings of 2026-11-30, E28 v5.1): each
        # turn the card is out from the one it arrives (a creature's {T}
        # ability from the next, ``wait``), the rate for its cost and the
        # mana left after paying it that turn (the card's own mana value
        # taken off on the turn it arrives), times the uses on a turn with
        # one (:meth:`Board.use_rate`)
        cost = round(asked)
        factor = board.attack_rate if attacked else 1.0
        used: dict[int, float] = {}
        for cast, weights in arrival_profiles(mana_value, board, stays, after(wait)):
            for turn, weight in weights:
                # E28's mana left: the turn's mana less the cost, and on the
                # turn the card arrives its own mana value too (E28 v5.1's
                # definition, mirrored on each arrival turn)
                left = board.on_turn(board.your_mana, turn) - cost
                left -= mana_value if turn == cast else 0.0
                rate = board.use_rate(use_kind, cost, left)
                used[turn] = used.get(turn, 0.0) + (
                    weight * skipped_untap(factor * rate)
                    if exerted
                    else weight * factor * rate
                )
        return tuple(sorted(used.items()))
    # held back a turn past its mana by the land's own tap, or as long as
    # another wait holds it, whichever is longer
    held = after(max(wait, own), passed)
    if arrival_rate is not None and rate is not None:
        # the turn each copy arrives at its own rate, the later turns at ``rate``
        return _arrival_weighted(start, board, stays, held, arrival_rate, rate)
    weights = (
        turn_weights(start, board, stays, held)
        if arrival_share is None
        else _arrival_weighted(start, board, stays, held, arrival_share)
    )
    left = sum(weight for _turn, weight in weights)
    factor = 1.0
    if attacked:
        # boast: only in a turn the card attacked (CR 702.142a)
        factor = board.attack_rate
        left *= board.attack_rate
    kind = delivery.partition(":")[0]
    if landfall:
        return tuple(
            (turn, weight * min(factor * board.land_drop_on(turn), cap))
            for turn, weight in weights
        )
    if delivery == "triggered:phase" or kind == "static":
        pass
    elif delivery == "triggered:attacks" and not (
        counted or how_often.counts_attackers(event)
    ):
        factor *= board.attack_rate
    elif kind == "triggered" and isinstance(event, how_often.Event) and rate is None:
        # any other event, at its counted rate by own turn (or the ladder's step)
        came = how_often.over(event, board, arrival_profiles(start, board, stays, held))
        most = dict(weights)
        return tuple(
            (turn, min(factor * uses, most[turn] * cap)) for turn, uses in came
        )
    elif kind == "triggered" and event and isinstance(event, str) and rate is None:
        # a creature of yours dying or leaving: the measured rate by turn
        return tuple(
            (
                turn,
                weight * min(factor * board.your_creatures_leaving(event, turn), cap),
            )
            for turn, weight in weights
        )
    elif kind == "triggered":
        factor *= board.event_rate if rate is None else rate
    elif asked and spare:
        # mana grows a land a turn; the ability gets its share of it
        middle = max(1.0, start) + left / 2
        factor *= min(1.0, middle * board.spare_mana / asked)
    if exerted:
        factor = skipped_untap(factor)
    return tuple((turn, weight * min(factor, cap)) for turn, weight in weights)


def times(
    delivery: str,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    mana: int | None = None,
    loyalty: int | None = None,
    loyalty_wait: int | None = 0,
    x: int = 0,
    attacked: bool = False,
    rate: float | None = None,
    stays: Stays = "",
    step: str = "",
    landfall: bool = False,
    event: str | how_often.Event = "",
    wait: int = 0,
    arrival_share: float | None = None,
    use_kind: str = "",
) -> float:
    """How many times an ability goes off in a game (:func:`use_turns`,
    summed)."""
    return sum(
        count
        for _turn, count in use_turns(
            delivery,
            mana_value,
            board,
            repeatable=repeatable,
            mana=mana,
            loyalty=loyalty,
            loyalty_wait=loyalty_wait,
            x=x,
            attacked=attacked,
            rate=rate,
            stays=stays,
            step=step,
            landfall=landfall,
            event=event,
            wait=wait,
            arrival_share=arrival_share,
            use_kind=use_kind,
        )
    )


class Paced(Protocol):
    """The facts :func:`paced` reads, which a removal link
    (``deaths.DeathLink``) and a mana link (``mana.ManaLink``) both carry."""

    @property
    def counter_uses(self) -> Uses | None: ...
    @property
    def watched(self) -> tuple[str, ...]: ...
    @property
    def hosted(self) -> int | None: ...
    @property
    def untapped_by(self) -> str: ...
    @property
    def spends(self) -> tuple[tuple[str, int], ...]: ...
    @property
    def sacrifices(self) -> int: ...


def paced(
    count: float,
    link: Paced,
    mana_value: float,
    board: Board,
    *,
    repeatable: bool,
    start: float,
    stays: Stays = "",
    profile: tuple[tuple[int, float], ...] = (),
) -> float:
    """``count`` uses held to what the link's own facts allow, shared by both
    numbers: a use that spends counters the card entered with no more often
    than those counters pay for (``counter_uses``, :func:`counter_bound`:
    Walking Ballista's X, read as ``costs.X_COST_VALUE``; Gnarlbark Elm's two
    -1/-1 counters, two a use: once; Dawn of a New Age's hope counter for each
    creature you control, the board's count as it arrives; counters it is
    given later are not read, and such an ability counts once); and a
    repeatable one on the share of turns its event comes
    (:func:`_share`), no more often than you have creatures to sacrifice (the
    creatures you hold plus the ones arriving over the turns it is out) or
    than the game holds another supply it spends (``Board.supply``).
    ``profile``: the uses by turn (:func:`use_turns`), whose turns read the
    measured spread of creature counts by turn where a share depends on it. A trigger
    paid with a creature as it resolves goes off where you have one to give
    (``gates.one_to_give``), once or every turn."""
    if link.counter_uses is not None:
        count = min(count, counter_bound(link.counter_uses, mana_value, board, stays))
    if any(kind.startswith(at_once.AT_ONCE) for kind, _each in link.spends):
        # a price of several, held to the turns they are all there at once
        # a creature's own {T} ability is not used the turn it arrives (CR 602.5a),
        # whether it is used once or every turn
        wait = 1 if getattr(link, "sick", False) else 0
        count = min(
            count,
            at_once.most(
                link,
                board,
                arrival_profiles(start, board, stays, wait),
                mana_value=mana_value,
                stays=stays,
                repeatable=repeatable,
                profile=profile,
            ),
        )
    if link.sacrifices:
        from mtg_utils._analysis.links import gates

        count *= gates.one_to_give(link, profile, board, stays)
    if not repeatable:
        # read as once, it still comes only on a turn whoever pays is there (G789 (3))
        return count * _payers_there(link, board, profile)
    count *= _share(link, board, profile)
    weights = turn_weights(start, board, stays)
    profiles = arrival_profiles(start, board, stays)
    left = sum(weight for _turn, weight in weights)
    if link.sacrifices:
        supply = board.your_creatures + board.arrivals * left
        count = min(count, supply / link.sacrifices)
    for kind, each in link.spends:
        count = min(count, supply_over(board, kind, profiles) / each)
    return count


def counter_bound(
    uses: Uses, mana_value: float, board: Board, stays: Stays = ""
) -> float:
    """The uses the counters a card of ``mana_value`` enters with pay for
    over a game, per seen copy (``counter_uses``,
    ``supplies.counted_counter_uses``): a number of uses, or an X at
    ``costs.X_COST_VALUE``, for each copy cast (:func:`cast_by`); a count of
    objects the board carries ("This enchantment enters with a hope counter
    on it for each creature you control." — Dawn of a New Age:
    ``creatures``), that count on the board on the turn each copy arrives
    (``mana_impact.count_on`` by turn), by the share of copies cast then
    (:func:`cast_by`'s own weights); the card's own refill
    (:class:`supplies.Refill`: what its own text makes of what the cost
    spends), each use it pays for on the turn it has paid for it, while the
    copy is still out (:func:`refill_paid`)."""
    if isinstance(uses, Refill):
        if uses.counted and (uses.event or not uses.start):
            # energy an event brings, or no read carries (its own {T} ability's): the
            # count holds only uses the card's own energy paid, its own bound
            return math.inf
        return sum(
            share
            * board.reaches[turn]
            * _still_out(board, stays, turn - cast, cast, mana_value)
            * paid
            for cast, share in board.arrival.turns(
                mana_value, board.reaches, arrival_class(stays)
            )
            for turn, paid in refill_paid(uses, cast, board)
        )
    if not isinstance(uses, str):
        bound = X_COST_VALUE if uses < 0 else float(uses)
        return bound * cast_by(mana_value, board, stays)
    from mtg_utils._analysis.links.mana_impact import count_on

    return sum(
        share
        * board.reaches[turn]
        * count_on(uses, board, turn, creatures_by_turn=True)
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
        if turn < len(board.reaches)
    )


@functools.cache
def refill_paid(refill: Refill, cast: int, board: Board) -> tuple[tuple[int, int], ...]:
    """The uses the card's own refill (:class:`supplies.Refill`) pays for on
    each of your turns from own turn ``cast``, the turn its copy arrives:
    what it has of the supply grows by what its producing event makes on
    each turn, at the rate the board already has for the event (a step of
    your turn each turn, CR 500.1, one the arrival turn has passed from the
    next, :data:`PASSED_STEPS`; a land of yours entering at
    :meth:`Board.land_drop_on` from the next, as :func:`use_turns` reads
    landfall; its own combat at :attr:`Board.attack_rate` or
    :meth:`Board.combat_rate`, on the turn it arrives as a link of that combat
    reads it, :func:`sick_wait`: in full with haste, CR 702.10b, at its block's
    share where a block sets it off too, none for an attack alone, CR 302.6;
    a cast of yours at the average deck's count, ``how_often``: on the turn it
    arrives the opponent's turn after it alone), and a use is paid each time
    what it has reaches another ``each`` (the expected supply, whole uses
    only: a cost is paid in full or not, CR 118.3)."""
    event = refill.event
    counted = isinstance(event, how_often.Event)
    kind, _, detail = ("", "", "") if counted else event.partition(":")
    fought = arrived = 0.0
    if kind == "combat":
        fought = board.attack_rate if detail == "attacks" else board.combat_rate(detail)
        # the round it arrives as a link of its combat reads it
        # (:func:`sick_wait`): in full with haste (CR 702.10b), at its block's
        # share where a block sets it off too, none where only its attack does
        wait, share = sick_wait(
            _Combatant(refill.sick, "" if detail == "attacks" else detail), board
        )
        arrived = 0.0 if wait else fought * (1.0 if share is None else share)
    have = float(refill.start)
    paid = 0
    out: list[tuple[int, int]] = []
    for turn in range(cast, len(board.reaches)):
        later = turn > cast
        if kind == "step":
            have += refill.per if later or detail not in PASSED_STEPS else 0
        elif kind == "landfall" and later:
            have += refill.per * board.land_drop_on(turn)
        elif kind == "combat":
            have += refill.per * (fought if later else arrived)
        elif counted:
            own, after = how_often.on_turn(event, board, turn)
            have += refill.per * (after + (own if later else 0.0))
        now = math.floor(have / refill.each + 1e-9)
        if now > paid:
            out.append((turn, now - paid))
            paid = now
    return tuple(out)


def energy_turns(
    curve: str, mana_value: float, board: Board, stays: Stays = ""
) -> tuple[tuple[int, float], ...]:
    """The uses by turn of an ability that asks energy, for a card the energy count
    holds (``energy.uses_on``): each copy's share still out on a turn times the uses
    the count has that many own turns after it arrived."""
    used: dict[int, float] = {}
    for cast, weights in arrival_profiles(mana_value, board, stays):
        for turn, weight in weights:
            each = energy.uses_on(curve, turn - cast)
            used[turn] = used.get(turn, 0.0) + weight * each
    return tuple(sorted(used.items()))


def refill_of(link: Paced | BodyLink) -> Refill | None:
    """The card's own refill a link's cost spends (``counter_uses``), if any:
    a removal, mana, card-draw or body link's."""
    uses = link.counter_uses
    return uses if isinstance(uses, Refill) else None


def refill_wait(refill: Refill, cast: int, board: Board) -> int | None:
    """Your turns after a copy arrives on own turn ``cast`` until the card's
    own refill first pays a use (:func:`refill_paid`): a delay, not a chance
    (the owner's G85); ``None`` where it never does within the board's
    turns."""
    return next((turn - cast for turn, _paid in refill_paid(refill, cast, board)), None)


def comings(card: dict, board: Board) -> float:
    """The backs counted to come over a game, per seen copy, of a card whose turning is
    counted on the card itself (``Face.comes``); 0 for any other."""
    face = board.face
    if face is None or not face.comes:
        return 0.0
    casts = board.arrival.turns(
        printed_value(card), board.reaches, arrival_class(stays_as(card))
    )
    return sum(
        share * new * board.reaches[turn]
        for cast, share in casts
        for turn, new in enumerate(face.comes[cast], cast)
    )


def chapter_share(board: Board, chapter: int) -> float:
    """Of the comings of a Saga counted on its own card (``Face.chapters``), the share
    that gets to ``chapter``; 1 for any other Saga (no count holds it) and for a line
    that is no chapter (0)."""
    counted = board.face.chapters if board.face is not None else ()
    return counted[chapter - 1] if counted and chapter else 1.0


def at_chapter(
    profile: tuple[tuple[int, float], ...], chapter: int, board: Board
) -> tuple[tuple[int, float], ...]:
    """A use ``profile`` of a Saga's chapter ``chapter`` (``DeathLink.chapter``,
    the card-draw and token links' too), on the turns it goes off: chapter N
    N - 1 of your turns after the Saga enters (CR 715.3c: "As a player's precombat
    main phase begins, that player puts a lore counter on each Saga they
    control with one or more chapter abilities"), in the games that reach
    that turn: each use scaled by the board's reach of the later turn over
    its reach of the turn the Saga came (a turn past the board's last,
    none), and of a Saga counted on its own card no more than its comings that
    get there (:func:`chapter_share`: a game in which it came ends sooner);
    chapter I (and any other link, 0) as given. Nothing else is read
    of the Saga staying: a chapter is not scaled by the Saga's stay, though
    other one-shots read their card's (one held back by summoning sickness,
    :func:`once_after`; a loyalty ultimate)."""
    if chapter <= 1 or not profile:
        return profile
    reaches, most = board.reaches, chapter_share(board, chapter)
    return tuple(
        (
            turn + chapter - 1,
            used * min(most, reaches[turn + chapter - 1] / reaches[turn]),
        )
        for turn, used in profile
        if turn + chapter - 1 < len(reaches) and reaches[turn] > 0
    )


def transformed_once(
    mana_value: float,
    board: Board,
    loyalty_wait: int | None = 0,
    loyalty: int | None = None,
) -> tuple[tuple[int, float], ...]:
    """A link on a face the card reaches only by transforming: once, on the
    turn after the front face's mana value at the earliest, in the share of
    seen copies cast by then (stated: Dan's decision, 2026-11-30, the
    conservative rule's reading that what a number cannot price counts once;
    the mana and card-draw numbers). A back-face walker's ultimate waits
    ``loyalty_wait`` of your turns more, while the walker is still out, and is
    used as often as :func:`use_turns` reads one; one no plus ability gets to
    is never used."""
    from mtg_utils._analysis.links.own_casts import no_oftener

    turn = board.arrival.first(mana_value) + 1
    share = no_oftener(cast_by(turn, board), board.arrival)
    if loyalty_wait is None or not share:
        return ()
    if not loyalty_wait:
        return used_again(((turn, share),), loyalty, board)
    later = turn + loyalty_wait
    if later >= len(board.reaches):
        return ()
    still = _still_out(board, "planeswalker", loyalty_wait)
    lasts = board.reaches[later] / board.reaches[turn]
    used = ultimate_share() if getattr(loyalty, "ultimate", True) else 1
    return ((later, share * lasts * still * used),)


def on_its_leaving(
    link: DeathLink | DrawLink | ManaLink | BodyLink | LifeLink, stays: Stays
) -> bool:
    """Whether a link goes off once the card leaves play (each number reads
    :func:`leave_turns` for it): a trigger on the card's own leaving
    (``own_death``), or an ability that works only from the graveyard
    (``graveyard``) of a permanent (a creature or another permanent; an
    instant or sorcery is in the graveyard as it resolves, CR 608.2n). Both are
    weighed by the share of games in which the card leaves, in every number."""
    return link.own_death or (
        link.graveyard
        and arrival_class(stays)
        in (
            "creature",
            "other permanent",
            "land",
        )
    )


def own_end(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
) -> float:
    """The share of the copies cast that an activated ability of ``link``'s face
    sacrifices as its cost (key ``ends``), as often as the cost is read; no more often
    than the removal it buys finds something to take, where it buys one."""
    from mtg_utils._analysis.links import noncreature_impact as nc

    face = getattr(link, "ability", "") or link.card
    key = f"{face.partition('|')[0]}|ends"
    mine = [one for one in card_leave_links(card) if one.ability == key]
    cast = cast_by(printed_value(card), board, stays_as(card))
    ended = max(
        (
            sum(
                used
                for _turn, used, _takes in nc.card_use_turns(card, one, board, "yours")
            )
            for one in mine
            if one.whose == "self" and one.role == "cost" and one.route == "sacrifice"
        ),
        default=0.0,
    )
    buys = [one for one in mine if one.role == "effect"]
    if ended and buys:
        taken = max(
            abs(card_link_impact(card, one, board, "theirs"))
            if one.creature
            else nc.link_removed(card, one, board, "theirs").kinds.total
            for one in buys
        )
        ended = min(ended, taken)
    return min(1.0, ended / cast) if cast else 0.0


def as_it_ends(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
) -> Board:
    """``board`` for a link on the card's own leaving: it goes off when the card
    sacrifices itself too (CR 700.4, 701.21a; ``Board.ends_itself``). For one on the
    leaving of a creature token the card makes, the board says how many of the tokens
    its maker makes leave on each turn (:func:`token_ends`,
    ``Board.token_ends``). For any other trigger a token it makes has, or the creature
    it is on is given, how often its event comes over the token's stay, or while the
    card is on one (:func:`given_fires`). A link of the line that turns the card over
    finds the front still up (:func:`as_it_turns`), and one of an ability used from the
    hand its own count (``own_casts.from_the_hand``)."""
    from mtg_utils._analysis.links.own_casts import from_the_hand

    board = from_the_hand(card, link, as_it_turns(link, board))
    if (event := getattr(link, "given_event", None)) is not None:
        return replace(board, given_fires=given_fires(card, link, board, event))
    if not link.own_death:
        return board
    if isinstance(board.face, OneTurn) and not link.delivery.startswith("granted:"):
        leaves = link.delivery == "triggered:leaves"
        return replace(board, face=replace(board.face, leaves=leaves))
    if link.delivery in ("granted:token", "granted:triggered"):
        return replace(board, token_ends=token_ends(card, link, board))
    if link.delivery.startswith("granted:"):
        return board
    if link.delivery == "triggered:sacrificed" and (
        ends := tallied_end(card, link, board)
    ):
        return replace(board, own_ends=ends)
    ended = own_end(card, link, board)
    if ended:
        return replace(board, ends_itself=ended)
    if (
        board.face is None
        and link.delivery.startswith("triggered")
        and stays_as(card) == "creature"
    ):
        return replace(board, leaves_more=own_death_leaves(printed_value(card)))
    return board


@functools.cache
def _own_death_table() -> dict[str, dict[str, float]]:
    """The counted table (``data/own_death_leaves.json``,
    ``impact/shapes-5/write_own_death.py``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/own_death_leaves.json")
    return json.loads(path.read_text(encoding="utf-8"))["by_mana_value"]


def own_death_leaves(mana_value: float) -> float:
    """How much more often a creature with a trigger on its own death leaves than the
    other creatures of its set and ``mana_value`` (counted on limited, carried
    elsewhere): it is the creature a player trades and gives up."""
    table = _own_death_table()
    held = [int(key) for key in table]
    at = min(max(held), max(min(held), math.ceil(mana_value)))
    return table[str(at)]["ratio"]


def tallied_end(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
) -> tuple[tuple[int, float], ...]:
    """The own turns on which an Aura that puts a counter on its bearer at each attack
    is sacrificed at the Nth ("Then if it has three or more ..., sacrifice this Aura"),
    in copies seen: those still out on which the Nth attack has just come
    (``nth_event.reached``, at the board's attack rate). Leaving with its bearer is no
    sacrifice (CR 704.5m). LOW: the attack of the turn it is cast, and counters its
    bearer had. Empty for any other card."""
    face = (getattr(link, "ability", "") or link.card).partition("|")[0]
    least = next(
        (
            number
            for one in card_leave_links(card)
            if one.role == "effect"
            and (one.route, one.whose) == ("sacrifice", "self")
            and one.delivery == "triggered:attacks"
            and one.ability.partition("|")[0] == face
            for name, number in one.condition_reads
            if name == "own_counter_count"
        ),
        0,
    )
    if not least:
        return ()
    out: dict[int, float] = {}
    for came, turns in arrival_profiles(printed_value(card), board, stays_as(card)):
        before = 0.0
        for turn, weight in turns:
            by = nth_event.reached(least, lambda _turn: board.attack_rate, came, turn)
            out[turn] = out.get(turn, 0.0) + weight * (by - before)
            before = by
    return tuple(sorted(out.items()))


def token_ends(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
) -> tuple[tuple[int, float], ...]:
    """How many of the creature tokens ``link``'s ability makes leave on each own turn,
    for the token's own trigger on it: each one the count reads (:func:`body_worth`)
    at the share of tokens made on that turn that leave on each later one (the stay by
    class); one its maker sacrifices as the turn ends leaves then. Empty where the
    ability makes no creature token (a Role, an artifact)."""
    best = _maker_of(card, link, board)
    if best is None:
        return ()

    def gone(at: int, turn: int) -> float:
        if best.one_turn:
            return float(turn == at)
        return token_leaves(at, turn, board)

    left = (
        (turn, body_worth(card, best, board, lambda at, turn=turn: gone(at, turn)))
        for turn in range(1, len(board.reaches))
    )
    return tuple((turn, count) for turn, count in left if count > 0)


def token_leaves(at: int, turn: int, board: Board) -> float:
    """The share of creature tokens made on own turn ``at`` that leave on ``turn``."""
    if turn <= at:
        return 0.0
    before, after = (_own_stay(board, "creature", k - at, at) for k in (turn - 1, turn))
    return (before - after) * board.reaches[turn] / board.reaches[at]


def _maker_of(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
) -> TokenBodyLink | None:
    """The line of ``card``'s that makes the creature token whose ability ``link`` is,
    the best where several do; ``None`` where none makes a creature."""
    from mtg_utils._analysis.links.token_bodies import card_token_body_links

    ability = getattr(link, "ability", "")
    face = ability.partition("|")[0]
    mine = [m for m in card_token_body_links(card) if m.unit.partition("|")[0] == face]
    made = [m for m in mine if m.unit == ability] or mine
    return max(made, key=lambda one: body_worth(card, one, board), default=None)


def given_fires(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
    event: how_often.Event,
) -> tuple[tuple[int, float], ...]:
    """How often ``event`` comes on each own turn, what a trigger the card hands to
    another permanent waits for: a token it makes (:func:`token_fires`), else the
    creature it is on (``boost_impact.bearer_fires``), at its own count where ``board``
    reads one."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.boost_impact import bearer_fires, role_fires
    from mtg_utils._analysis.links.draws import ROLE_SELECTS

    if (role := getattr(link, "verb", "")) in ROLE_SELECTS:
        return role_fires(card, role, getattr(link, "unit", ""), board, event)
    if link.delivery == "granted:token":
        return token_fires(card, link, board, event)
    counted = own_counts.on(card, link, board)
    return own_counts.level(counted, bearer_fires(card, board, event))


def token_fires(
    card: dict,
    link: DeathLink | DrawLink | LifeLink | ManaLink | BodyLink,
    board: Board,
    event: how_often.Event,
) -> tuple[tuple[int, float], ...]:
    """How often ``event`` comes on each own turn, what the trigger of a creature token
    ``link``'s ability makes waits for ("Whenever you cast a noncreature spell, this
    token deals 1 damage to each opponent"): each token the count reads
    (:func:`body_worth`), over the turns one made on that turn is out
    (``boost_impact.token_stay``) as a card's own trigger reads it
    (``how_often.over``). Empty for a token of one turn, whose stay is half a round."""
    from mtg_utils._analysis.links.boost_impact import token_stay

    best = _maker_of(card, link, board)
    if best is None or best.one_turn:
        return ()

    def comes(at: int) -> dict[int, float]:
        stay = token_stay(at, board, one_turn=False)
        return dict(how_often.over(event, board, [(at, stay)]))

    by_turn = {at: comes(at) for at in range(1, len(board.reaches))}
    fired = (
        (turn, body_worth(card, best, board, lambda at, t=turn: by_turn[at].get(t, 0)))
        for turn in by_turn
    )
    return tuple((turn, count) for turn, count in fired if count > 0)


def leave_turns(
    mana_value: float, board: Board, stays: Stays, *, token: bool = False
) -> tuple[tuple[int, float], ...]:
    """For a permanent of ``mana_value`` cast on the first turn it can be,
    the share of games in which it leaves play on each of your later turns:
    the games that reach the turn times the share of such permanents gone by
    its end that were there at the end of the turn before (the measured
    stays, :func:`_still_out`; a ``token`` the card makes keeps the stay by
    class alone, and where the board says how many of them leave on each turn that is
    the answer: ``Board.token_ends``). What a trigger on the card's own death waits for
    (``links.mana_impact``); leaving is taken as dying (stated: the stays
    count an exile or a bounce too)."""
    if not stays:
        return ()
    if token and board.token_ends:
        return board.token_ends
    if board.own_ends and not token:
        return board.own_ends
    if isinstance(board.face, OneTurn) and not token:
        return cast_turns(mana_value, board, stays) if board.face.leaves else ()
    by_value = None if token else mana_value
    out: dict[int, float] = {}
    for cast, share in board.arrival.turns(
        mana_value, board.reaches, arrival_class(stays)
    ):
        for turn in range(cast + 1, len(board.reaches)):
            later = turn - cast
            gone = _own_stay(board, stays, later - 1, cast, by_value) - _own_stay(
                board, stays, later, cast, by_value
            )
            if board.face is not None and not token:
                gone = board.face.left(gone, cast, later)
            if gone > 0 and board.reaches[turn] > 0:
                out[turn] = out.get(turn, 0.0) + share * board.reaches[turn] * gone
    if not token:
        out = {turn: gone * board.leaves_more for turn, gone in out.items()}
    left = sum(out.values())
    if board.ends_itself and left and not token:
        # its own sacrifice is a leaving too (Terrarion): the more of the two, on the
        # turns the card leaves
        due = board.ends_itself * cast_by(mana_value, board, stays)
        if due > left:
            out = {turn: gone * due / left for turn, gone in out.items()}
    return tuple(sorted(out.items()))


def uses(
    link: DeathLink,
    mana_value: float,
    board: Board,
    side: Side | None = None,
    stays: Stays = "",
    made: float | None = None,
) -> float:
    """How many times ``link`` is expected to go off in a game
    (:func:`times`): a delayed link as often as the ability that makes it
    (``via``: Slave of Bolas' end-step sacrifice comes once, with the
    spell). A static on one creature (an Aura's -2/-2) takes that creature
    once. A link counts every turn only where it passes the conservative
    rule's whitelist (nothing in ``DeathLink.unpriced``, and a reading for
    every token of its narrowing and of what its trigger watches:
    :meth:`Board.reads`); any other counts once (the module's rule). A use
    that spends counters the card entered with counts no more often than
    those counters pay for (``DeathLink.counter_uses``: Walking Ballista's X,
    read as ``costs.X_COST_VALUE``; Gnarlbark Elm's two -1/-1 counters, two a
    use: once; counters it is given later are not read, and such an ability
    counts once), one that sacrifices creatures of yours no more often than
    you have them (the creatures you hold plus the ones arriving over the
    turns it is out: Shattergang Brothers, Attrition, Viscera Seer), and one
    that spends another supply no more often than the game holds it
    (``DeathLink.spends``, :meth:`Board.supply`).

    A repeatable trigger goes off on the share of turns its event comes: the
    card's own combat (:meth:`Board.combat_rate`), the share of deaths whose
    creature its watched filter names (``DeathLink.watched``), and an
    Equipment's creature's event only once it is equipped and while it has a
    creature (``hosted``, :meth:`Board.carried`); a {T} ability of a card that
    doesn't untap as often as its own untap trigger's event
    (``untapped_by``), one that taps other creatures in the turns you have
    them (:meth:`Board.untapped_others`). With ``side``, a step trigger on
    every player's turn (``DeathLink.turns``) goes off on each of them
    (:func:`_turns`)."""
    return uses_by_turn(link, mana_value, board, side, stays, made)[0]


def _swept(
    profile: tuple[tuple[float, float], ...], link: DeathLink, board: Board
) -> tuple[float, tuple[tuple[float, float], ...]]:
    """A timed sweep's uses and their turns (:func:`uses_by_turn`), a walker's
    minus used again as counted (:func:`used_again`)."""
    profile = used_again(profile, link.loyalty, board)
    return (sum(used for _t, used in profile), profile)


def _token_there(board: Board) -> float | None:
    """How often a player with a creature has a creature TOKEN, over a game's turns
    (``data/kinds_held.json``, limited alone; yours, for either side: stated)."""
    from mtg_utils._analysis.links import having

    if not having.counted_on(board):
        return None
    held = having.kinds_held()["held"]["Token"]
    turns = range(1, min(len(board.reaches), len(held) + 1))
    some = sum(board.reaches[t] * held[str(t)][0] for t in turns)
    return some / sum(board.reaches[t] * board.at_least("yours", 1, t) for t in turns)


def uses_by_turn(
    link: DeathLink,
    mana_value: float,
    board: Board,
    side: Side | None = None,
    stays: Stays = "",
    made: float | None = None,
    cast_turn: float | None = None,
) -> tuple[float, tuple[tuple[float, float], ...]]:
    """:func:`uses` and how they fall over your turns, ``(turn, uses)``: the turns
    its kind gives it (:func:`_kinds_uses`), at its line's own count where the link has
    one (``own_counts.level``): a kill is worth what it is on the turn it comes. Of a
    trigger handed to a creature for one turn, as often as its card's own log shows it
    (:attr:`DeathLink.lent_followed`), else as what it waits for comes that turn
    (:attr:`DeathLink.lent_waits`)."""
    count, profile = _kinds_uses(link, mana_value, board, side, stays, made, cast_turn)
    if link.own_use is None and link.lent_waits:
        from mtg_utils._analysis.links.mana_impact import comes_that_turn

        came = tuple(
            (
                turn,
                used
                * comes_that_turn(link.lent_waits, round(turn), link.lent_followed),
            )
            for turn, used in profile
        )
        return math.fsum(used for _turn, used in came), came
    if link.own_use is None:
        return count, profile
    from mtg_utils._analysis.links import own_counts

    ours = tuple((int(turn), used) for turn, used in profile)
    got = own_counts.level(
        link, ours, lambda turn: _met_a_use(link, board, stays, turn)
    )
    if got == ours:
        return count, profile
    return math.fsum(used for _turn, used in got), got


def _met_a_use(link: DeathLink, board: Board, stays: Stays, turn: int) -> float:
    """The share of a turn's uses :func:`per_use` still takes off a link whose line's
    count only bounds it, for what that count holds: the line's own condition, and that
    what it takes was there, a target (CR 603.3d) or the creature it is paid with (CR
    602.2b; whether another permanent is there, a Food or a land, the noncreature number
    asks its own way, so such a price is held at the count before that). Off the card's
    own leaving it takes nothing."""
    own = link.own_use
    if own is None or link.whose == "self":
        return 1.0
    met = 1.0
    if own.asked:
        met = board.conditional if link.held_share is None else link.held_share
    if not own.there:
        return met
    side: Side = "theirs" if link.whose != "yours" else "yours"
    if link.role != "cost":
        return met * _a_target_there(link, board, side, stays, turn)
    if not link.creature:
        return met
    plain = replace(link, own_use=None, conditional=False, held_share=None, branch=())
    return met * per_use(plain, board, side, stays, turn) / _paid_a_use(link)


def _paid_a_use(link: DeathLink) -> int:
    """How many permanents one use of the price ``link`` gives up."""
    return (link.amount or 1) * link.mode_times


def _kinds_uses(
    link: DeathLink,
    mana_value: float,
    board: Board,
    side: Side | None = None,
    stays: Stays = "",
    made: float | None = None,
    cast_turn: float | None = None,
) -> tuple[float, tuple[tuple[float, float], ...]]:
    """:func:`uses_by_turn` by the rates of the link's kind: the
    turns of :func:`use_turns`, each scaled to the uses the link's limits
    allow (a one-shot's single turn is the turn it is cast; an instant or a
    flash card is priced at the same turn: the simplest reading, stated)."""
    repeatable = _repeats(link, board)
    start = mana_value if link.hosted is None else max(mana_value, link.hosted)
    if _timed_sweep(link, board) and link.loyalty_wait == 0:
        # a walker's ultimate is no sweep spell held for a full board: it comes
        # when its plus abilities have paid for it (:func:`use_turns`)
        #
        # rule C (Dan's decision of 2026-11-30): cast the measured delay after
        # the turn it can first be (``cast_turn.sweep_cast_turn`` reads that
        # turn off the card's costs), in the games that reach that turn, the
        # turn read as it falls, not rounded (the fourth review)
        turn = (
            board.arrival.sweep_turn(start, board.timed_sweep_delay)
            if cast_turn is None
            else cast_turn
        )
        shift = link.cast_shift
        if board.arrival.rows and shift:
            # the row of the card's own cost (a suspend cost's), the cast
            # ``shift`` own turns after each turn it is paid on
            profile = tuple(
                (t + shift, share * board.reaches[t + shift])
                for t, share in board.arrival.turns(
                    turn, board.reaches, arrival_class(stays)
                )
                if t + shift < len(board.reaches)
            )
            return _swept(profile, link, board)
        turn += shift
        if board.arrival.rows:
            # the sweep's class's own arrival from its first castable turn
            # (E29), each cast turn with the board it finds (``per_use``),
            # in place of rule C's delay
            profile = tuple(
                (t, share * board.reaches[t])
                for t, share in board.arrival.turns(
                    turn, board.reaches, arrival_class(stays)
                )
            )
            return _swept(profile, link, board)
        reached = reach_at(turn, board)
        if reached <= 0:
            return (0.0, ())
        return _swept(((turn, reached),), link, board)
    wait, arrival_share = sick_wait(link, board)
    if repeatable and side is not None and not link.via:
        # counted on every player's turn (:func:`_turns`): the arrival turn's
        # own passed step is not
        arrival_share = passed_step_share(
            link,
            _turns(link, board, side),
            yours=_yours_in_round(link, side),
            share=arrival_share,
        )
    # a cost a keyword asks of the spells you cast comes as a trigger on them would
    asked_of_a_cast = link.delivery == "granted:cost" and link.rate_event
    delivery = "triggered:cast_spell" if asked_of_a_cast else link.delivery
    profile = use_turns(
        link.via or delivery,
        start,
        board,
        repeatable=repeatable,
        mana=link.mana,
        loyalty=link.loyalty,
        loyalty_wait=link.loyalty_wait,
        x=link.x,
        attacked=link.attacked,
        rate=board.combat_rate(link.combat) if link.combat else None,
        stays=stays,
        step="" if link.via else own_turn_step(link),
        landfall=link.landfall,
        event="" if link.via else link.rate_event,
        wait=wait,
        arrival_share=arrival_share,
        use_kind="" if link.via else link.use_kind,
        refill=None if link.via else refill_of(link),
        exerted=link.untapped_by == EXERTED,
        animation=None if link.via else link.animation,
    )
    if link.back_face and link.chapter and profile:
        # a Saga chapter on the back face of a card that transforms (CR 712.2:
        # Sheoldred // The True Scriptures, by an activation with a condition):
        # reached only when it transforms, which the board has no rate for:
        # the stated ``event_rate`` (other back faces read as reached, as on
        # main: backlog)
        profile = tuple((turn, used * board.event_rate) for turn, used in profile)
    profile = at_chapter(profile, link.chapter, board)
    if on_its_leaving(link, stays) and not repeatable and stays:
        # an ability of a permanent that works only from the graveyard, and a
        # trigger on the card's own leaving: once, in the share of games in which
        # the card leaves, on those turns, whose board the use reads, as the
        # card-draw, life, token and mana numbers read both
        token = link.delivery.startswith("granted:")
        profile = leave_turns(start, board, "creature" if token else stays, token=token)
    raw = sum(count for _turn, count in profile)
    count = paced(
        raw,
        link,
        mana_value,
        board,
        repeatable=repeatable,
        start=start,
        stays=stays,
        profile=profile,
    )
    if repeatable and link.spends:
        profile = _placed_by_supply(
            link, board, mana_value, start, stays, profile, raw, count
        )
        raw = sum(used for _turn, used in profile) or raw
    if repeatable:
        if made is not None and link.watched_made:
            # it waits for creatures of a type the card's own tokens have: no
            # more often than the card makes them
            count = min(count, made)
        if side is not None:
            count *= _turns(link, board, side)
    if raw <= 0 or count <= 0:
        return (0.0, ())
    return (count, tuple((turn, used * count / raw) for turn, used in profile))


def _placed_by_supply(
    link: DeathLink,
    board: Board,
    mana_value: float,
    start: float,
    stays: Stays,
    profile: tuple[tuple[int, float], ...],
    raw: float,
    count: float,
) -> tuple[tuple[int, float], ...]:
    """Where the uses of a repeatable link fall when a supply its cost spends
    caps them (``DeathLink.spends``: Grim Lavamancer's two cards from your
    graveyard): a use comes only once the supply has built up, so each turn
    takes its uncapped share of uses, no more than the supply gathered by
    then pays for less the uses before it (``Board.supply`` over the turns
    so far). Uncapped, the profile as it was."""
    free = paced(
        raw,
        replace(link, spends=()),
        mana_value,
        board,
        repeatable=True,
        start=start,
        stays=stays,
        profile=profile,
    )
    if free <= count or raw <= 0:
        return profile
    profiles = arrival_profiles(start, board, stays)
    placed = []
    used = 0.0
    for turn, rate in profile:
        gathered = min(
            (
                supply_over(board, kind, profiles, upto=turn) / each
                for kind, each in link.spends
            ),
            default=math.inf,
        )
        take = max(0.0, min(rate * free / raw, gathered - used))
        used += take
        placed.append((turn, take))
    return tuple(placed) if used > 0 else profile


def _sweeps_creatures(link: DeathLink) -> bool:
    """Whether a sweep takes creatures as a sweep of creatures does: it names them,
    or every nonland permanent (Cyclonic Rift overloaded, River's Rebuke: its player
    waits for the opponents' creatures as with Evacuation). "Destroy all permanents"
    takes your lands too, and is timed by other things (Eye of Singularity); a sweep of
    noncreature permanents, or of what entered this turn, waits for no full board."""
    return "Creature" in link.types or (
        link.creature
        and "Permanent" in link.types
        and "Non:Land" in link.narrowed
        and "EnteredThisTurn" not in link.narrowed
    )


def _timed_sweep(link: DeathLink, board: Board) -> bool:
    """Whether a link is a sweep of creatures its player times, inside the
    population ``cast_board.py`` measured the board of: it reaches all, names
    creatures among its types ("destroy all artifacts and creatures"; no
    "destroy all permanents": Eye of Singularity), keeps none of an
    opponent's (:func:`_kept_on`; a power bound, ``DeathLink.keeps_power``,
    is timed as one and read by its measured loss in :func:`per_use`), is no
    combat's
    (all attacking creatures, the creatures blocking it), every narrowing it
    names is one the board reads (not "with the same name": Bile Blight;
    not "blocking or blocked": Fight to the Death), its amount is fixed, an
    X its player chooses or a count (one the board carries read at it; one
    it does not, energy paid or cards exiled, at the measured
    ``counted_sweep_share`` of a full sweep: the fifth review), and it comes with
    its face's own cast: a front face's, a spell half's, not one of a back face, which
    comes as the card turns over."""
    sized = link.route not in ("damage", "shrink") or (
        link.amount is not None
        or link.chosen_amount
        or bool(link.counts)
        or link.counted_amount
    )
    return (
        link.reach == "all"
        and not _kept_on(link, ("theirs",))
        and _sweeps_creatures(link)
        and link.whose in ("theirs", "either")
        and not link.combat
        and not ({*_ATTACKED, "Blocking", "CombatRelation"} & set(link.narrowed))
        and board.reads(link.narrowed)
        and sized
        and not link.back_face
        # one that asks all five colours comes when they are there
        and not five_colours.counted(link.use_kind, board)
        # nor one a land is given up for: it comes when the land can be spared
        and not land_uses.counted(link.use_kind)
        and not (link.delivery == "delayed" and link.counted_amount)
        and timed(link, board)
    )


def _repeats(link: DeathLink, board: Board) -> bool:
    """Whether :func:`uses` counts a link as repeatable: a repeatable link
    that is no one creature's static, with every cost and limit read (the
    conservative rule, ``DeathLink.unpriced``) and every narrowing it names
    read by the board."""
    one_static = link.delivery == "static" and link.reach != "all"
    return (
        link.repeatable
        and not one_static
        and not link.unpriced
        and board.reads(link.narrowed)
        and board.reads(link.watched)
    )


def timed(link: DeathLink, board: Board) -> bool:
    """Whether a link is a one-shot its player times (Dan's rule,
    2026-12-01): a spell or a permanent spell's own resolution, the card's
    own enters or cast trigger and the other
    triggers of its own that come when its controller picks
    (``DeathLink.own_moment``), an activated ability :func:`uses` counts once
    (a loyalty ability with a minus is used once: :func:`use_turns`), and
    whatever an Aura or Equipment does to the creature it is put on (cast or
    attached only to a creature there: ``DeathLink.on_host``). Its player
    holds it until it has a target (:func:`per_use`). A repeatable use, a
    trigger at a step or on another event, and a forced effect come when
    they come."""
    if link.on_host:
        return True
    minus = link.loyalty is not None and link.loyalty < 0
    if _repeats(link, board) and not minus:
        return False
    delivery = link.via or link.delivery
    return (
        delivery in ("spell", "on_resolution")
        or link.own_moment
        or delivery.startswith(("activated", "granted:activated"))
    )


def _over_turns(
    profile: tuple[tuple[int, float], ...], read: Callable[[int | None], float]
) -> float:
    """``read``, a share by own turn, weighted by the uses of ``profile``, pooled
    (``None``) where there are none."""
    total = sum(count for _turn, count in profile)
    if total <= 0:
        return read(None)
    return sum(count * read(turn) for turn, count in profile) / total


def _payers_there(
    link: Paced, board: Board, profile: tuple[tuple[int, float], ...]
) -> float:
    """The share of the uses of ``profile`` on a turn the other creatures its cost
    taps are there."""
    share = 1.0
    for kind, each in link.spends:
        if kind == "tapped":
            share *= _over_turns(
                profile, lambda turn, each=each: board.untapped_others(each, turn)
            )
    return share


def _share(
    link: Paced, board: Board, profile: tuple[tuple[int, float], ...] = ()
) -> float:
    """The share of the turns :func:`times` counts on which a repeatable link
    goes off (:func:`uses`); a share the spread of creature counts sets (a
    creature to carry an Equipment, other creatures to tap) read on each
    turn of ``profile`` and weighted by its uses, else pooled."""

    over = partial(_over_turns, profile)
    share = board.names(link.watched)
    if link.hosted is not None:
        share *= over(board.carried)
    if link.untapped_by and link.untapped_by != EXERTED:
        share *= (
            board.attack_rate if link.untapped_by == "attacks" else board.event_rate
        )
    return share * _payers_there(link, board, profile)


def _turns(link: DeathLink, board: Board, side: Side) -> float:
    """How many turns of a round a step trigger goes off on
    (``DeathLink.turns``): its controller's own once, one player's once
    (``"one"``: "enchanted player's upkeep" — Cruel Reality); every player's,
    or each opponent's, that many, and for a link that takes the active
    player's creature (``active_player``), only the turns of the players on
    ``side``. A link that takes only the creatures in combat with the card
    fights in one combat a round at most (:func:`per_use`)."""
    if "CombatRelation" in link.narrowed:
        return 1.0
    return step_turns(link, board, side, active_player=link.active_player)


def step_turns(
    link: _Stepped, board: Board, side: Side = "yours", *, active_player: bool = False
) -> float:
    """How many turns of a round a step trigger goes off on, by whose turns
    its step is on (``turns``, ``deaths.event_facts``): its controller's own
    or one player's (``"one"``: "enchanted player's upkeep" — Cruel Reality)
    once; every player's (``"each"``: "At the beginning of each upkeep" —
    Koma, Cosmos Serpent) the board's players, each opponent's the board's
    opponents (every turn has each step, CR 500.1, and an "at the beginning
    of" trigger triggers as its step begins, CR 603.2b); for a link that takes
    the active player's permanent (``active_player``), only the turns of the
    players on ``side``. The one count for the removal number (:func:`_turns`)
    and :func:`bodies`."""
    if link.turns in ("", "one"):
        return 1.0
    if link.turns == "each":
        return float(board.players(side) if active_player else board.opponents + 1)
    if active_player and side == "yours":
        return 0.0
    return float(board.opponents)


def _yours_in_round(link: DeathLink, side: Side) -> bool:
    """Whether :func:`_turns`' round counts a use on your own turn: not for a
    link that takes the active player's creature on their side, nor for one
    that fights in one combat a round at most (its one use can come on an
    opponent's turn)."""
    if "CombatRelation" in link.narrowed:
        return False
    return not (link.active_player and side == "theirs")


def bodies(card: dict, board: Board) -> float:
    """How many creature tokens of yours the card is expected to make over a
    game (``links.bodies``): each one more creature of yours that can die. A
    count that is X or counted off the board is taken as one. An ability of a
    permanent that works only from the graveyard, and a trigger on the card's own
    leaving, makes its tokens once, on the turn the card leaves play in the games it
    does (:func:`on_its_leaving`, :func:`leave_turns`, as the other numbers read it). A
    trigger on the card's own combat goes off at the measured combat rate
    (:meth:`Board.combat_rate`), as in the other numbers, by each of its routes at its
    weight (:func:`wait_routes`). A step trigger of every player's turn (or each
    opponent's) goes off on each of them, the arrival round less the step its cast has
    passed (:func:`step_turns`, :func:`passed_step_share`: the owner's G46), save one
    held at once a round (``BodyLink.once_a_round``); a Saga's later chapter on its
    chapter's turn, in the games that reach it (:func:`at_chapter`), a read-ahead Saga's
    held at its arrival. A cost in a supply the board measures bounds a repeating
    maker's uses (:func:`paced`, the owner's COST ruling). A token that waits for an X
    its caster pays ("If X is 5 or more" — ``BodyLink.x_needed``) comes with the cast of
    the card paid that much more (the coordinator's G100: "the cast turn the X needs, as
    the removal number reads the same words": a timed sweep's X read on the arrival at
    the mana value plus X, ``cast_turn.sweep_cast_turn``).

    What the instruction that makes the tokens is subject to (the link's
    record facts, ``bodies.BodyLink``) is read through the pieces the removal,
    mana and card-draw numbers share (ADR-0070's amendment "the token count,
    slice 0"): each link at its chance (:func:`body_chance`), a conditional
    repeating maker at the share of turns a file counts its condition on, else
    ONE firing at the condition value (:func:`body_worth`: the owner's decision
    220), an "instead" on a repeating ability by the owner's ruling G57
    (:func:`upgrade_worths`), a group whose arm makes tokens with no counted
    link held (:func:`arms_held`), and the arms of a weighed outcome added
    (:func:`use_value`). The best of one ability's links, one trigger's two ends and
    a Saga's chapters together (:func:`ends_added`), and the sum over its separate
    abilities (:func:`makers_added`), as every number. ``legacy.BODY`` turns back
    to none each fact the token count does not read yet."""
    from mtg_utils._analysis.links import faces

    # as the card's sheet reads it (``families.read_by_face``): a card that turns over
    # each face on its own turns, one of two halves each at its own counted casts
    read_as = faces.reads(card, board)
    if read_as:
        return faces.joined(read_as, [bodies(one.card, one.board) for one in read_as])
    from mtg_utils._analysis.links.opened import as_read
    from mtg_utils._analysis.links.ways import best_ways

    ways = best_ways(card, board, bodies)
    if len(ways) > 1:  # the ways to cast it share out one cast: they add
        return sum(bodies(way, read_on) for way, read_on in ways)
    card, board = as_read(ways[0][0], "body"), ways[0][1]
    links = arms_held(list(card_body_links(card)), body_arms_read(card))
    if not links:
        return 0.0
    scored = [(body_worth(card, body, board), body) for body in links]
    read = upgrade_worths(
        scored,
        lambda body: body_worth(card, body, board),
        lambda body: body_readings(card, body, board),
    )
    from mtg_utils._analysis.links.token_body_impact import left_behind

    return makers_added(card, read, board) + left_behind(card, board)


def makers_added(
    card: dict, scored: Sequence[tuple[float, BodyLink]], board: Board
) -> float:
    """What a card's token makers come to together, one rule for the count and for the
    tokens' worth (``token_body_impact``): the best link of one ability
    (:func:`use_value`: the arms of a weighed outcome added), and the abilities added by
    the rule every number has (:func:`sum_by_ability`; the owner's decision of
    2026-11-30): Horn of Gondor's soldier as it enters and those its use makes. A copy
    is cast one way, face up or face down (``choices.CASTINGS``; turned face up, it has
    already entered, CR 708.8), so what one casting alone has is never added to what the
    other has (Ponyback Brigade). The tokens one line gives up for its own are taken off
    those the other makes, once (``token_counts.given_to_another``: Palani's Hatcher's
    Eggs)."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.choices import casting_of
    from mtg_utils._analysis.links.token_counts import given_to_another

    gone = given_to_another(card, board)
    read = ends_added(
        [(got * (1 - gone.get(link.ability, 0.0)), link) for got, link in scored]
    )
    read = own_counts.counted_apart(card, read, board)
    ways = {casting_of(link.option) for _got, link in read} - {None} or {None}
    return max(
        sum_by_ability(
            outcomes_weighed(
                [one for one in read if casting_of(one[1].option) in (None, way)],
                board,
                card=card,
            )
        )
        for way in ways
    )


def ends_added[L: BodyLink](
    scored: Sequence[tuple[float, L]],
) -> list[tuple[float, L]]:
    """``scored`` with the leaving arm of one trigger on the card's own entering and its
    own leaving added to the entering one (``BodyLink.comes_and_goes``): one ability
    that goes off twice, no second ability. A Saga's chapters come once each,
    one after another (CR 715.3c): the best link of each added on its first one's; one
    that gives up its own Saga (``BodyLink.last_act``) is the last there is, so of
    such chapters the best counts, once. And the tokens one resolution makes by several
    instructions (``BodyLink.together``: "a 3/3 with reach and a 3/3 with lifelink") are
    all made: added on the first."""
    made: dict[tuple[str, str], float] = {}
    for got, link in scored:
        if link.together:
            key = (link.card, link.together)
            made[key] = made.get(key, 0.0) + got
    scored = [
        (made.pop((link.card, link.together), 0.0) if link.together else got, link)
        for got, link in scored
    ]
    went = sum(got for got, link in scored if link.comes_and_goes and link.own_death)
    chapters: dict[int, float] = {}
    for got, link in scored:
        if link.chapter:
            chapters[link.chapter] = max(got, chapters.get(link.chapter, 0.0))
    first = min(chapters, default=0)
    out: list[tuple[float, L]] = []
    for got, link in scored:
        if link.comes_and_goes and link.own_death:
            continue
        if link.chapter and (link.chapter != first or got < chapters[first]):
            continue
        whole = got
        if link.chapter:
            last = {one.chapter for _got, one in scored if one.last_act}
            whole = sum(n for at, n in chapters.items() if at not in last)
            whole += max((chapters[at] for at in last if at in chapters), default=0.0)
        out.append((whole + went if link.comes_and_goes else whole, link))
    return out


def body_chance(body: BodyLink, board: Board) -> float:
    """How often a use of a body link happens at all, as the removal number's
    :func:`_chance` and the mana number's ``link_mana`` read it: none where a
    cast from another zone than the hand gates it (``cast_elsewhere``: the
    cast the number counts is from the hand); the one condition value
    (:attr:`Board.conditional`) for a condition, whoever's it is, and for
    another player's decision (the owner's ruling "one value for every
    condition"); each exclusive outcome the number weighs (:data:`WEIGHED`)
    its arm's chance (:func:`outcomes_chance`), an "if you don't" asking
    about another player's decision the link already reads not weighed
    twice."""
    if body.cast_elsewhere:
        return 0.0
    chance = board.conditional if body.conditional or body.opponent_decides else 1.0
    if body.held_share is not None and body.conditional and not body.opponent_decides:
        chance = body.held_share
    looked = next((arm for arm in body.branch if arm.arm == "taken" and arm.asks), None)
    if looked is not None and body.conditional and not body.opponent_decides:
        # "if it's a land card": the share of a deck's cards that are
        chance = arm_value(looked, chance)
    return chance * outcomes_chance(
        body, board, reads_its_own_doing=body.opponent_decides
    )


def body_worth(
    card: dict,
    body: BodyLink,
    board: Board,
    price: Callable[[int], float] | None = None,
    *,
    held: bool = True,
) -> float:
    """The tokens one of ``card``'s body links makes over a game: its uses
    (:func:`body_use_turns`) times the tokens each makes. With ``price``, what one token
    made on an own turn is worth, each at the turn it is made (``token_body_impact``):
    the uses are the count's own. A number the text counts is read on that turn too
    (``token_counts.number_on``)."""
    from mtg_utils._analysis.links.token_counts import its_own_times, number_on

    body, used = _body_as_used(card, body, board, held=held)
    number = number_on(card, body, as_it_ends(card, body, board))
    # of a number nobody counts one is taken ("for each opponent who controlled a
    # creature returned this way, you create two"), and that one makes its two
    made = body.count or (1 if body.counts else body.count_times)
    made *= its_own_times(card, body)
    return made * sum(
        uses * (number(turn) if number else 1.0) * (price(turn) if price else 1.0)
        for turn, uses in used
    )


def body_use_turns(
    card: dict, body: BodyLink, board: Board
) -> tuple[tuple[int, float], ...]:
    """When one of ``card``'s body links makes its tokens, ``(own turn, uses)``: each
    route of a use (:func:`wait_routes`) at its weight, at its line's own count where
    ``board`` reads one (``token_counts.at_its_count``). A link that carries "a
    condition" (``BodyLink.unpriced``) reads the condition value; a repeating maker
    whose condition no file counts goes off ONCE at it
    (``token_counts.once_if_uncounted``: the owner's decision 220, which ended his
    ruling of 2026-12-09, "Condition value, no one-use cap", for the count), never above
    its repeating reading at the token count's stated rate, the one ``held`` false asks
    :func:`body_worth` for."""
    return _body_as_used(card, body, board, held=True)[1]


def _body_as_used(
    card: dict, body: BodyLink, board: Board, *, held: bool
) -> tuple[BodyLink, tuple[tuple[int, float], ...]]:
    """(``body`` as the count reads it, :func:`body_use_turns`)."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.token_counts import at_its_count, once_if_uncounted

    body = own_counts.on(card, body, board)
    body = fed.on(gates.settled(body, card, board), card, board)
    body = once_if_uncounted(card, body, board) if held else body
    board = as_it_ends(card, body, board)
    used: tuple[tuple[int, float], ...] = ()
    if body.own_use is None or not body.own_use.holds:
        used = _body_uses(card, body, board)
        if body.itself_too:
            # its own death beside the others' of the kind it watches
            own = replace(
                body, itself_too=False, own_death=True, watched=(), repeatable=False
            )
            used += _body_uses(card, own, board)
    return body, at_its_count(card, body, board, used)


def body_readings(
    card: dict, body: BodyLink, board: Board
) -> tuple[float, float | None]:
    """The token count's readings of ``body`` in the shape
    :func:`upgrade_worths` takes (the owner's ruling G57 on an "instead"
    upgrade, whose ceiling on the add reads a second reading): one reading,
    :func:`body_worth` of the link as it repeats, and no second: an arm of an
    exclusive choice is weighed by the outcomes' chance, never held to one
    firing (``token_counts.once_if_uncounted``), nor is the plain version read under its
    condition, so an upgrade adds its whole difference at that chance."""
    return body_worth(card, body, board, held=False), None


class _Given(NamedTuple):
    """What :func:`paced` reads of a body link: the plain creatures of the
    controller's its use gives up, as it resolves and in an activation cost
    (``BodyLink.sacrifices``), the counters it enters with or the card's own
    refill its activation cost spends (``BodyLink.counter_uses``,
    :func:`counter_bound`), an Equipment's carrier (``BodyLink.hosted``,
    :meth:`Board.carried`) and every supply its cost spends
    (``BodyLink.spends``: :meth:`Board.supply`, and the other untapped
    creatures its cost taps, :meth:`Board.untapped_others`), as the removal
    number's link carries them; it watches nothing and untaps as any
    permanent does."""

    sacrifices: int
    counter_uses: Uses | None = None
    watched: tuple[str, ...] = ()
    hosted: int | None = None
    untapped_by: str = ""
    spends: tuple[tuple[str, int], ...] = ()
    delivery: str = ""


def _body_uses(
    card: dict, body: BodyLink, board: Board
) -> tuple[tuple[int, float], ...]:
    """When ``body`` is used, ``(own turn, uses)``, over each route of a use
    (:func:`wait_routes`) at its weight and its chance: a link that carries "a
    condition" read repeating at its stated rate where it repeats
    (:func:`repeat_reading` with ``stated``: the condition value kept or added), no use
    of it held to one here (``token_counts.once_if_uncounted`` is
    :func:`body_use_turns`'s); a repeating link whose condition a file counts at its
    counted share of each turn in that value's place (``token_counts.holds``), the
    second of an event in a turn at that event's own counted rate, in the stated event
    rate's place."""
    from mtg_utils._analysis.links import token_counts
    from mtg_utils._analysis.links.growing import grown, of_line

    mana_value = token_counts.cast_for(card, body)
    stays = stays_as(card)
    held = token_counts.holds(card, body, board)
    often = token_counts.saddled_share(body) * token_counts.watched_share(body, board)
    later = token_counts.later_event(card, body) is not None
    # tokens "for each muster counter on this enchantment" its own line puts there
    grows = of_line(card, body.line) if body.count is None else None
    if held is not None:
        word = body.unpriced if body.hosted is not None else ()
        body = replace(body, conditional=False, unpriced=word)

    def on_its_turns(
        uses: Sequence[tuple[int, float]],
    ) -> tuple[tuple[int, float], ...]:
        used = (
            tuple(uses)
            if grows is None
            else grown(tuple(uses), grows, mana_value, board, stays)
        )
        return tuple((t, n * often * (1 if held is None else held(t))) for t, n in used)

    def made(read: BodyLink) -> tuple[tuple[int, float], ...]:
        if on_its_leaving(read, stays):
            ends = as_it_ends(card, read, board)
            return on_its_turns(leave_turns(mana_value, ends, stays))
        wait, arrival_share = sick_wait(read, board)
        # a link read as it is repeats only with no word on it; one that
        # carries "a condition" repeats through its repeating reading
        # (``again``), its word dropped and the condition value kept
        repeatable = read.repeatable and not read.unpriced
        # a step trigger of every player's turn (or each opponent's) goes
        # off on each of them (:func:`step_turns`), the arrival round less
        # the card's own step its cast has passed (:func:`passed_step_share`),
        # as the removal and card-draw numbers count it (the owner's G46);
        # one that would read more than its text can make is held at once a
        # round (``BodyLink.once_a_round``)
        each = repeatable and not read.once_a_round
        turns = step_turns(read, board) if each else 1.0
        if each:
            arrival_share = passed_step_share(read, turns, share=arrival_share)
        # an X the token waits for is paid on the cast: the use comes with
        # the cast of the card paid that much more (the coordinator's G100),
        # as a timed sweep's X is read (``cast_turn.sweep_cast_turn``)
        paid = mana_value + read.x_needed
        # a cost paid from what the card's own text makes (its own counters,
        # tokens of a kind it makes, its own energy) is a delay read on the
        # board's rates, not a chance (the owner's G85, "All three, as first
        # ruled"): the use waits for the turn the refill first pays it and is
        # bounded by the uses it pays for (:func:`refill_wait`,
        # :func:`counter_bound`), as in the removal, mana and card-draw
        # numbers; the counters a card enters with bound its uses only
        # (:func:`paced`)
        refill = refill_of(read)
        profile = use_turns(
            # (an event read by its own row is no creature's attack rate)
            "triggered" if later else read.delivery,
            paid,
            board,
            repeatable=repeatable,
            mana=read.mana,
            loyalty=read.loyalty,
            loyalty_wait=read.loyalty_wait,
            x=read.x,
            stays=stays,
            attacked=read.attacked,
            # the card's own combat at the measured combat rate, as the
            # removal and card-draw numbers read it
            # (the second of an event in a turn, your attack: ``held`` is its whole
            # rate)
            rate=1.0
            if later
            else board.combat_rate(read.combat)
            if read.combat
            else None,
            step=own_turn_step(read),
            landfall=read.landfall,
            event=read.rate_event,
            wait=wait,
            arrival_share=arrival_share,
            use_kind=read.use_kind,
            refill=refill,
        )
        # a Saga's later chapter on its chapter's turn, in the games that
        # reach it (:func:`at_chapter`, as the removal and card-draw numbers
        # read it); a read-ahead Saga's chapter is held at its arrival
        # (``BodyLink.read_ahead``)
        if not read.read_ahead:
            profile = at_chapter(profile, read.chapter, board)
        profile = on_its_turns(profile)
        # the plain creatures given up as it resolves or as its cost is paid,
        # no more often than you have them (CREATURE-COST), the uses the
        # counters it enters with or its refill pay for, every supply its
        # cost spends that the board measures (spare cards for a discard,
        # life above the quartile, lands past those kept, cards in the
        # graveyard: the owner's COST ruling, ``Board.supply``), and the
        # measured shares of turns an Equipment has a carrier and other
        # creatures are there to tap (:func:`paced`, :func:`_share`), each as
        # the removal number reads it, on every board it reads it on; not the
        # equip mana as the turn the first carrier can come (the other
        # numbers' ``start``, which reads a one-mana Equipment as a two-mana
        # card: not copied)
        whole = sum(count for _turn, count in profile)
        share = (
            turns
            * paced(
                whole,
                _Given(
                    read.sacrifices,
                    counter_uses=read.counter_uses,
                    hosted=read.hosted,
                    spends=read.spends,
                    delivery=read.delivery,
                ),
                paid,
                board,
                repeatable=repeatable,
                start=paid,
                stays=stays,
                profile=profile,
            )
            / whole
            if whole
            else 0.0
        )
        # what the wearer does (``hosted``) comes no earlier than the turn after
        # the card and its equip (CR 702.6a: a sorcery) have both been paid for
        first = 0 if read.hosted is None else math.ceil(mana_value + read.hosted) + 1
        return tuple((max(turn, first), count * share) for turn, count in profile)

    def again(read: BodyLink) -> BodyLink | None:
        # read repeating at its own rate (:func:`repeat_reading`), as the
        # other numbers' ``_at_its_rate``, a stated rate where the board
        # measures none (the token count's own repeating reading: the
        # owner's decision of 2026-12-08); a use on the card's leaving counts
        # once either way
        if on_its_leaving(read, stays):
            return None
        return repeat_reading(read, read.unpriced, stated=True)

    out: list[tuple[int, float]] = []
    for weight, route in wait_routes(body, board, body.skip_wait):
        read = again(route) or route
        share = weight * body_chance(read, board)
        out += [(turn, share * count) for turn, count in made(read)]
    return tuple(out)


def link_impact(
    link: DeathLink,
    mana_value: float,
    board: Board,
    side: Side,
    stays: Stays = "",
    made: float | None = None,
    cast_turn: float | None = None,
    *,
    yours_to_pick: bool | None = None,
    itself: bool | None = None,
    leaves_once: bool = True,
) -> float:
    """Expected creatures on ``side`` that ``link`` makes leave the battlefield
    over a game. A link that reaches all takes what is there the first time
    and what arrived since each time after; no link takes more creatures than
    are ever there, and a card takes itself once. On ``"any"`` side a link
    that reaches all counts each side, and one that takes one creature counts
    it once (:func:`per_use`, which ``yours_to_pick`` and ``itself`` are
    passed to). ``leaves_once`` false lifts "a card takes itself once" for a
    link of the card itself: a blink of itself brings it back, a new object
    (CR 400.7), so each use is one more re-entry (ADR-0070, "the count of
    blinks"; every other reader keeps the default)."""
    count, by_turn = uses_by_turn(
        link, mana_value, board, side, stays, made, cast_turn=cast_turn
    )
    if link.needs_copy and not is_counted(link):
        # a second copy of the card to discard, only as often as a game sees
        # one (grandeur — Skoa, Embermage; none in a singleton deck)
        count *= board.second_copy()
    if count <= 0:
        return 0.0
    own = link.own_use
    taking = link.role == "effect" and link.whose != "self"
    if taking and side == "theirs" and own is not None and own.kills is not None:
        # what died at each logged use was counted, whatever size it needed
        return count * own.kills
    if link.whose == "self":
        # the card itself leaves once (unless it comes back: ``leaves_once``)
        itself_out = per_use(link, board, side, yours_to_pick=yours_to_pick) * count
        return min(itself_out, 1.0) if leaves_once else itself_out
    sides = _sides(link, side)
    if not sides:
        return 0.0
    if len(sides) > 1 and _each_side(link):
        return sum(
            link_impact(
                link,
                mana_value,
                board,
                one,
                stays,
                cast_turn=cast_turn,
                yours_to_pick=yours_to_pick,
                itself=itself,
            )
            for one in sides
        )
    left = turns_out(mana_value, board, stays)
    arriving = sum(board.players(one) for one in sides) * board.arrivals * left
    ever = sum(board.creatures_on(one) for one in sides) + arriving
    once = _per_use_on(
        link, board, side, stays, by_turn, yours_to_pick=yours_to_pick, itself=itself
    )
    if (
        link.reach == "all"
        and "CombatRelation" not in link.narrowed
        and not (link.combat and _COMBAT_STATES & set(link.narrowed))
    ):
        there = board.creatures_on(sides[0])
        share = once / there if there else 0.0
        later = arriving * max(0.0, count - 1) / count * share
        total = once * min(1.0, count) + later
    else:
        total = once * count * _away_share(link, board, by_turn)
        if sides == ("yours",):
            total *= _token_of_yours(link, board, by_turn)
        elif link.bought_with and link.conditional:
            # its one condition is that the token was there: the counted share, not .7
            total *= _token_of_yours(link, board, by_turn) / board.conditional
        if link.back != "blink" or sides != ("yours",):  # yours is back unpaid
            total *= _paid_beside(link, mana_value, board, by_turn)
    return min(total, ever)


#: The quick pass's word of a price in a colour its card does not ask
#: (``gates.OTHER_COLOUR_ROW``).
OTHER_COLOUR = "a price in a colour its card does not ask, paid as it arrives"


def _paid_beside(
    link: DeathLink,
    mana_value: float,
    board: Board,
    by_turn: tuple[tuple[float, float], ...],
) -> float:
    """What the mana a card's arrival asks beside its cast
    (:attr:`DeathLink.pays_beside`) leaves of the effect: in place of the one
    condition value, the share of its arrivals that have the mana of both
    (``gates.beside_share``, the one reading every family asks). A price that keeps
    what was exiled (``gates.paid_to_keep``) is no condition of the exile, and no count
    of its uses holds it."""
    keeps = link.back == "blink"
    if not link.pays_beside or not (keeps or link.conditional or not is_counted(link)):
        return 1.0
    from mtg_utils._analysis.links import gates

    gate = gates.Gate(gates.BESIDE, mana=link.pays_beside, colours=link.other_colours)
    uses = sum(share for _turn, share in by_turn)
    both = sum(
        share * gates.beside_share(gate, mana_value, board, round(turn))
        for turn, share in by_turn
    )
    return both / uses / (1.0 if keeps else board.conditional) if uses else 1.0


def _token_of_yours(
    link: DeathLink, board: Board, by_turn: tuple[tuple[float, float], ...]
) -> float:
    """How often you have the token an effect asks YOU to sacrifice: a creature token
    ("each player sacrifices a creature token" — Gaius van Baelsar) as counted by turn
    (``having``), any token ("you may sacrifice a token" — Shire Shirriff) one of those
    or a noncreature one (``how_many.noncreature_token``); on a board no token is
    counted on the one condition value. What the token buys reads the same share
    (:attr:`DeathLink.bought_with`)."""
    if not asks_a_token(link) and not link.bought_with:
        return 1.0
    own = link.own_use
    if own is not None and own.holds and own.accepted is not None:
        return 1.0
    from mtg_utils._analysis.links import having, how_many

    any_kind = (link.bought_with or link.types) != (having.CREATURE,)
    if any_kind and not how_many.answered(how_many.TOKEN_KINDS[0], board):
        return board.conditional
    kind = having.CREATURE + having.AND + having.TOKEN

    def there(turn: int) -> float:
        got = having.chance(kind, 1, board, turn, out=False, itself=False) or 0.0
        other = how_many.noncreature_token(board, turn) if any_kind else 0.0
        return 1 - (1 - got) * (1 - other)

    uses = sum(share for _turn, share in by_turn)
    held = sum(share * there(round(turn)) for turn, share in by_turn)
    return held / uses if held else board.conditional


def _away_share(
    link: DeathLink, board: Board, by_turn: tuple[tuple[float, float], ...]
) -> float:
    """The share of a creature's turns a removal that ends by itself keeps it away:
    a Saga that returns what it exiled some chapters later (``DeathLink.back``),
    those own turns over the turns the creature would have stayed (the stay
    ``takes_impact``'s held share reads); 1 for every other removal."""
    kind, _, away = link.returns.partition(":")
    if link.back != CHAPTERS or kind != CHAPTERS:
        return 1.0
    got = used = 0.0
    for turn, share in by_turn:
        out = board.reaches[int(turn) :]
        stay = [b * r for b, r in zip(board.survives_creature, out, strict=False)]
        if sum(stay):
            got += share * sum(stay[: int(away)]) / sum(stay)
            used += share
    return got / used if used else 1.0


def _per_use_on(
    link: DeathLink,
    board: Board,
    side: Side,
    stays: Stays,
    by_turn: tuple[tuple[float, float], ...],
    *,
    yours_to_pick: bool | None = None,
    itself: bool | None = None,
) -> float:
    """What one use takes, on each turn of use (``by_turn``:
    :func:`uses_by_turn`) by that turn's spread of creature counts, weighted
    by the uses on it; a use its player times reads no turn's spread
    (:func:`per_use`). With no uses, every turn pooled."""
    total = sum(used for _turn, used in by_turn)
    if total <= 0 or not _turn_known(link, board, stays):
        return per_use(
            link, board, side, stays, yours_to_pick=yours_to_pick, itself=itself
        )
    return (
        sum(
            used
            * per_use(
                link,
                board,
                side,
                stays,
                turn,
                yours_to_pick=yours_to_pick,
                itself=itself,
            )
            for turn, used in by_turn
        )
        / total
    )


def _turn_known(link: DeathLink, board: Board, stays: Stays) -> bool:
    """Whether a use's turn is known, so the board of that turn is read: a
    repeatable use (each turn it is out), a trigger on the card's own leaving
    (the turn it leaves), a permanent's ability that works only from the
    graveyard (the same turn) and a Saga's later chapter (its turn after the
    Saga enters). A use the conservative rule counts once whose turn the
    link's facts do not fix (a trigger on another creature entering, a spell
    cast, a combat event) could come on any turn the card is out: read on
    every turn pooled, not on the card's first turn out, early and often
    empty (the coordinator's call, 2026-12-01). A timed use's turn is its
    cast turn, which only a timed sweep reads (:func:`per_use`)."""
    return (
        is_counted(link)
        or _repeats(link, board)
        or on_its_leaving(link, stays)
        or link.chapter > 1
        or timed(link, board)
    )


def card_per_use(card: dict, link: DeathLink, board: Board, side: Side) -> float:
    """What one use of one of ``card``'s links takes on ``side``, read on the
    turns the link is used (:func:`_per_use_on`): a trigger on another
    player's action or at a step finds the board of the turns it goes off on,
    not every turn pooled (Grave Pact's "each other player sacrifices a
    creature" goes off from its cast turn on)."""
    value, stays = cast_as(card, link)
    stays = spell_class(link, board, stays)
    made = bodies(card, board) if link.watched_made else None
    out = []
    for read, at, turn in _readings(card, of_creatures(link), board, value, side):
        _count, by_turn = uses_by_turn(
            read, at, board, side, stays, made, cast_turn=turn
        )
        out.append(
            _per_use_on(
                read,
                board,
                side,
                stays,
                by_turn,
                itself=_its_own_victim(card, read, side),
            )
        )
    return min(out)


def of_creatures(link: DeathLink) -> DeathLink:
    """``link`` as the removal number reads it: narrowed by what the creatures it can
    take have to be (``DeathLink.creature_narrowed``), not by what every arm of an "or"
    of targets asks."""
    return replace(link, narrowed=link.creature_narrowed or link.narrowed)


def _readings(
    card: dict, link: DeathLink, board: Board, value: float, side: Side
) -> list[tuple[DeathLink, float, float | None]]:
    """How a link of ``card`` is read: ``(link, mana value, cast turn)``, its
    counts and an X paid in mana read at that turn (:func:`with_count`,
    :func:`with_x`); the number takes the least of several. A timed sweep is
    cast on the turn its costs give (``cast_turn.sweep_cast_turn``). One cast
    by miracle (CR 702.94a) is cast as it is drawn, not held: an untimed
    sweep at the miracle cost on the board of the turn drawn, never above
    its hard cast (Terminus; the fifth review); one on a creature turned face
    up (Bane of the Living), an untimed sweep on the measured mean sweep
    turn's board and mana."""
    from mtg_utils._analysis.links.cast_turn import (
        miracle_cost,
        sweep_cast_turn,
    )

    cls = arrival_class(spell_class(link, board, cast_as(card, link)[1]))

    def read(lk: DeathLink, at: float, turn: float | None) -> tuple:
        when = (
            board.arrival.mean_turn(turn, board.reaches, cls)
            if turn
            else board.arrival.read_turn(at)
        )
        lk = _waits_for_its_size(card, with_count(card, lk, board, when, side), board)
        return (with_x(card, lk, board, when), at, turn)

    if not _timed_sweep(link, board):
        return [read(link, value, None)]
    untimed = replace(link, delivery="triggered:drawn", own_moment=False)
    if link.delivery == "triggered:turnfaceup":
        turn = board.mean_sweep_turn
        lk = with_x(card, link, board, turn)
        return [(replace(lk, delivery="triggered:drawn", own_moment=False), turn, None)]
    miracle = miracle_cost(card)
    if miracle is not None:
        hard = board.arrival.sweep_turn(value, board.timed_sweep_delay)
        return [read(link, value, hard), read(untimed, miracle, None)]
    turn, why = sweep_cast_turn(card, link, board)
    if why.startswith("suspend"):
        from mtg_utils._analysis.links.cast_turn import suspend_turns

        link = replace(link, cast_shift=suspend_turns(card))
    return [read(link, value, turn)]


def is_split(card: dict) -> bool:
    """Whether a card is cast as one of two halves (CR 709.3): a split card that is no
    Room, whose doors have a count of their own (``faces.is_room``)."""
    return card.get("layout") == "split" and "Room" not in str(card.get("type_line"))


def printed_value(card: dict) -> float:
    """The mana a card is cast for: its mana value, an X in its own mana cost
    paid as ``costs.X_COST_VALUE`` (Walking Ballista is cast for more than its
    printed 0; CR 202.3e). An adventurer's or an Omen card's is its permanent's: the
    record joins both halves' costs. A split card's is its cheaper half's: both halves'
    cost is the card's only outside the stack (CR 709.3a, 709.4), and what a half does
    is read at that half's own (``faces.reads``)."""
    cost = str(card.get("mana_cost") or "")
    if is_split(card):
        halves = [one.strip() for one in cost.split("//")]
        return min(
            printed_value({"cmc": mana_value_of_cost(one), "mana_cost": one})
            for one in halves
        )
    if card.get("layout") == "adventure":
        cost = cost.partition("//")[0]
    return float(card.get("cmc") or 0) + (X_COST_VALUE if "{X}" in cost else 0.0)


def cast_value(card: dict, link: DeathLink) -> float:
    """The mana value a link is paid for at: the card's (an X in it counted as
    ``costs.X_COST_VALUE``), or for an overloaded
    spell's every-target form its overload cost (CR 702.96a: "You may choose
    to pay [cost] rather than pay this spell's mana cost"; an alternative
    cost, CR 118.9)."""
    printed = printed_value(card)
    if link.verb != "Overload":
        return printed
    for tree in trees_for(dict(card)):
        for alt in tree.card_alt_costs:
            if alt.kind == "overload":
                value = mana_value_of_cost(alt.cost)
                if value is not None:
                    return float(value)
    return printed


#: The share each side's number reads its links on (the table step's B1: a
#: link is counted for a player, ADR-0070's amendment "the table step, B1-3:
#: the share, turned on"): your creatures are yours, an opponent's another
#: player's. The ``"any"`` side (a commander need page on any creature dying)
#: has no player of its own: its links are built on another player's share
#: (with the rows the share replaced gone, the same facts as the record as
#: written), and :func:`impact` reads each share on its own where each
#: player decides for their own permanents (:func:`_each_share`, over
#: :func:`_read_by_share`: the owner's ruling G59 of 2026-12-04, "Each share
#: on its own").
SIDE_SHARE: Mapping[str, Share] = {
    "yours": "you",
    "theirs": "another",
    "any": "another",
}


def side_share(side: Side) -> Share:
    """The share ``side``'s number asks its links for (:data:`SIDE_SHARE`)."""
    return SIDE_SHARE[side]


def counted_links(
    card: dict,
    *,
    dies: bool = False,
    blinks: bool = False,
    accepts: Callable[[DeathLink], bool] | None = None,
    share: Share | None = None,
) -> list[DeathLink]:
    """The card's links the number counts: those that name a creature and
    leave it off the battlefield (no blink unless ``blinks``: a blink is no
    removal and is a leave; no token of the card's own). An exile the same
    ability returns under your control (``deaths.kept_by_you``) is counted
    without ``blinks`` too: removal of an opponent's creature, and of yours a
    blink, which :func:`read_side` reads on no side (the coordinator's G122
    (3)). With ``dies``, only links that put the creature into a graveyard
    (CR 700.4); with ``accepts``, only links it admits. Built for ``share``
    (``deaths.card_leave_links``): every link returned is one the builder
    built (``impact.arms_held`` may take ``branch`` entries off)."""
    counted = [
        link
        for link in card_leave_links(card, share)
        if link.creature
        and (blinks or link.back != "blink" or kept_by_you(link))
        and not link.tokens_only
        and not waits_on_an_unpaid_cost(card, link)
        and not already_left(link)
        and not lowers_itself_by_choice(link)
        and not counts_nothing_known(link)
        # one way out of a counted offer: ``life_impact.permanents_given``
        and rare_conditions.their_answer(link, "permanent") is None
    ]
    from mtg_utils._analysis.links.ways import price_share

    return [
        link
        for link in arms_held(counted, leave_arms_read(card))
        if not (dies and link.to != "graveyard")
        and (accepts is None or accepts(link))
        and price_share(card, link)
    ]


def read_side(link: DeathLink, side: Side, *, blinks: bool = False) -> Side | None:
    """The side a counted link of the removal number is read on for
    ``side``, or ``None`` where it takes nothing the number counts there:
    ``side`` itself, but without ``blinks`` an exile the same ability returns
    under your control (``deaths.kept_by_you``) is removal of an opponent's
    creature and a blink of yours (CR 400.7, 110.2a; the coordinator's G122
    (3)): read on ``"theirs"`` for the ``"theirs"`` and ``"any"`` sides, on
    none for ``"yours"``. With ``blinks`` it is a leave on either side."""
    if blinks or not kept_by_you(link):
        return side
    return None if side == "yours" else "theirs"


def cast_as(card: dict, link: DeathLink) -> tuple[float, Stays]:
    """(mana value, what it is while out) ``link`` is cast at: the card's own
    (:func:`cast_value`, :func:`stays_as`), or those of
    its spell half (:func:`_spell_face`)."""
    face = _spell_face(card, link)
    if face is not None:
        return face, "adventure"
    return cast_value(card, link), stays_as(card)


def _spell_face(card: dict, link: DeathLink) -> float | None:
    """The mana value of the adventure spell face a link is read from (E29
    tables it apart: ``Arrival`` class ``adventure``), or ``None`` for any
    other link: a card whose faces hold both a permanent and an instant or
    sorcery, the link's face the instant or sorcery."""
    if card.get("layout") != "adventure":
        return None
    for tree in trees_for(dict(card)):
        if tree.name == link.card and (
            tree.is_type("Instant") or tree.is_type("Sorcery")
        ):
            costs = {f.get("name"): f.get("mana_cost") for f in card["card_faces"]}
            cost = str(costs.get(tree.name) or "")
            return printed_value(
                {"cmc": mana_value_of_cost(cost), "mana_cost": cost}  # an X in it paid
            )
    return None


def spell_class(link: DeathLink, board: Board, stays: Stays) -> Stays:
    """An instant's or sorcery's arrival class by what the link does (E29
    v1.2's populations): a timed creature sweep reads ``sweep``; a
    single-target removal of a creature that is no damage of a fixed size
    reads ``removal`` (plain kills, narrowed, conditional, bites, fights:
    E29's removal group; a fixed-damage spell was left out of it, as it is
    also aimed at players, and keeps the spell class); any other the spell
    class. A permanent's link keeps its card's class (a creature with a
    removal enters trigger reads the creature row: held longer, measured,
    not yet read)."""
    if stays != "spell":
        return stays
    from mtg_utils._analysis.links.labels import removes

    if _timed_sweep(link, board):
        return "sweep_spell"
    fixed_damage = link.route == "damage" and not link.bite and link.amount is not None
    if link.reach == "one" and link.creature and removes(link) and not fixed_damage:
        return "removal_spell"
    return stays


def struck_back(card: dict, link: DeathLink, board: Board) -> float:
    """Of the uses in which the creatures ``card`` hit deal it damage equal to their
    power ("each of those creatures deals damage equal to its power to Polukranos"), the
    share that kills it (CR 704.5g): that ONE creature of the board's sizes has the
    power for its printed toughness. LOW where several strike at once, HIGH by the
    counters it has by then. 1 for any other link."""
    from mtg_utils._analysis.links.creature_body import card_body

    hits_itself = (link.whose, link.route, link.role) == ("self", "damage", "effect")
    if not hits_itself or link.amount_at != (_EACH_ONES_POWER, 1):
        return 1.0
    toughness = card_body(card).toughness
    if toughness is None:
        return 1.0
    weaker = (0.0, *board.power_at_most)
    return 1 - weaker[min(toughness, len(board.power_at_most))]


#: The power of the creature that deals the damage, as ``DeathLink.amount_at`` says it.
_EACH_ONES_POWER = "n:power"


def card_link_impact(
    card: dict,
    link: DeathLink,
    board: Board,
    side: Side,
    *,
    yours_to_pick: bool | None = None,
    leaves_once: bool = True,
) -> float:
    """:func:`link_impact` of one of ``card``'s links, at the mana value it is
    paid for (:func:`cast_value`). A link that takes only creatures with a
    counter of a kind the card puts on creatures itself takes those it
    marked (:func:`own_counters`), not the board's stated share. Counting
    once is a ceiling (the owner's ruling of 2026-12-02): a link the
    conservative rule holds back reads the smaller of once and what it
    would read repeating at its own rate (:func:`_at_its_rate`), so a
    condition or an unread limit never raises the number. A use with two
    routes, one of which skips its summoning-sickness wait, reads each
    route's value at its weight (:func:`wait_routes`). ``yours_to_pick``:
    :func:`per_use`'s; ``leaves_once``: :func:`link_impact`'s. Kept per card
    (:func:`card_value`). Read for one option of a choice (``card_reads.part_of``) the
    link is that option's (:func:`as_chosen`), its facts the whole card's. What its
    holder's controller alone gives up (``deaths.its_holders_choice``) is yours or
    nobody's: 0 for the opponents."""
    from mtg_utils._analysis.links.ways import price_share

    link = _with_its_count(card, link, board)
    if its_holders_choice(link) and side != "yours":
        if side == "theirs" or link.on_host:
            return 0.0
        side = "yours"
    paid = 1.0
    if not is_counted(link):
        paid = price_share(card, link) * as_cycled(card, link, board)
    paid *= struck_back(card, link, board)
    link, card = as_chosen(card, link, board), whole(card)
    return paid * card_value(
        card,
        ("card_link_impact", link, board, side, yours_to_pick, leaves_once),
        lambda: sum(
            weight
            * _ceilinged(
                card,
                read,
                board,
                side,
                yours_to_pick=yours_to_pick,
                leaves_once=leaves_once,
            )
            for weight, read in wait_routes(link, board, link.skip_wait)
        ),
    )


def as_cycled(card: dict, link: DeathLink, board: Board) -> float:
    """How often a seen copy is cycled, for "when you cycle this card, ..." (Gempalm
    Incinerator; the coordinator's G707): a copy that is cast is not; 1 where ``board``
    reads the line's own count (``own_casts.from_the_hand``) and for any other link
    ("whenever you cycle a card" watches every card's)."""
    if link.delivery != "triggered:cycled" or not link.own_moment:
        return 1.0
    from mtg_utils._analysis.links.draw_impact import cycled_share
    from mtg_utils._analysis.links.own_casts import from_the_hand

    return (
        cycled_share(card, board) if from_the_hand(card, link, board) is board else 1.0
    )


#: The per-tree memo attribute :func:`card_value` keeps its values under
#: (``reads.memo_on``: an ``_xw_`` attribute, which no store persists).
_VALUES_MEMO = "_xw_impact_values"


def card_value(card: dict, key: tuple, read: Callable[[], float]) -> float:
    """``read()``, kept per card under ``key`` in an in-memory memo on the
    card's first concept tree (``reads.memo_on``, the per-tree cache the
    terms record uses), so a need page that asks the same card's number under
    many waits computes each piece once. For a pure function of ``key`` and
    the card only: the card's trees and its bulk record, both one per
    ``oracle_id`` (as ``card_read`` assumes), and nothing set per deck. The
    memo lives as long as the tree: a card re-seeded with new trees reads
    afresh, and nothing is written to disk. A card with no ``oracle_id`` or no
    trees is read live every time.
    :func:`bodies` is not kept: its own tests replace its pieces and read the same card
    on the same board again."""
    if not card.get("oracle_id"):
        return read()
    trees = trees_for(dict(card))
    if not trees:
        return read()
    memo: dict[tuple, float] = memo_on(trees[0], _VALUES_MEMO, lambda _tree: {})
    try:
        return memo[key]
    except KeyError:
        value = memo[key] = read()
        return value


def at_its_count(card: dict, link: DeathLink, board: Board) -> DeathLink:
    """``link`` as a removal number reads it: with its line's own count on it
    (:func:`_with_its_count`), then with the counted share of what gates it
    (``gates.settled``) and what the card's own lines bring of its event
    (``fed.on``)."""
    link = _with_its_count(card, link, board)
    link = gates.settled(pk.on(card, link, board), card, board)
    return fed.on(link, card, board)


def _with_its_count(card: dict, link: DeathLink, board: Board) -> DeathLink:
    """``link`` with its line's own count on it where ``board`` reads one
    (``own_counts.on``), and whether each use had what it takes (``Use.there``). What a
    line is PAID with is read at the count only where a number of what it buys reads it
    too: a price and its purchase stand at one number of uses (G793)."""
    from mtg_utils._analysis.links import own_casts, own_counts, prices

    if not board.own_counts or link.own_use is not None:
        return link
    if own_casts.had_its_target(card, link, board) or (
        own_casts.payment_had_its_target(card, link, board)
    ):
        return replace(link, cast_at=True)
    if prices.paid_at_its_kinds_rate(card, link, board):
        return link
    link = own_counts.on(card, link, board)
    if (own := link.own_use) is None:
        if not link.lent_waits:
            return link
        return replace(link, lent_followed=own_counts.followed_up(card, link, board))
    there = own_counts.had_its_object(card, link)
    return replace(link, own_use=own._replace(there=there))


def is_counted(link: DeathLink) -> bool:
    """Whether the line's own count takes the place of our reading of its uses."""
    return link.own_use is not None and link.own_use.holds


def had_its_object(link: DeathLink, side: str | None) -> bool:
    """Whether each counted use of ``link`` had what it takes: of a line's own count
    (``Use.there``), of the casts of a spell (``DeathLink.cast_at``), or of the trigger
    a spell hands on, which leaves the stack unlogged without its target (CR 603.3d;
    ``DeathLink.lent_followed``). A spell that
    may take anybody's was cast at an opponent's: what it takes of your own (``side``)
    has to be there still."""
    if link.cast_at:
        return side != "yours" or link.whose == "yours"
    if link.lent_followed is not None:
        return link.targeted
    return link.own_use is not None and link.own_use.holds and link.own_use.there


def as_chosen(card: dict, link: DeathLink, board: Board) -> DeathLink:
    """``link`` as ``card``'s read counts it: where the card is read for one option of a
    choice (``card_reads.part_of``), or on the way that takes that mode
    (``ways.card_casts``), that option is the one each use takes, so a modal
    spell's sweep takes no share of casts (``Board.modal_sweep_share``: how often a cast
    of a modal spell takes that mode, which the whole card's number reads). Nor does it
    on the casts that may take it beside the others (``DeathLink.taken_beside``)."""
    way = split_id(str(card.get("oracle_id") or ""))[1]
    if link.modal and (card.get(PART) is not None or picks_of(way)[0] == MODES):
        return replace(link, every_mode_sweeps=True)
    if link.modal and link.reach == "all":
        beside = taken_together.always_taken(link, card, board)
        return replace(link, taken_beside=beside) if beside else link
    return link


def _ceilinged(
    card: dict,
    link: DeathLink,
    board: Board,
    side: Side,
    *,
    yours_to_pick: bool | None = None,
    leaves_once: bool = True,
) -> float:
    """:func:`card_link_impact` for one route of the link: counting once a
    ceiling on what it reads repeating at its own rate."""
    once = _card_link_impact(
        card, link, board, side, yours_to_pick=yours_to_pick, leaves_once=leaves_once
    )
    repeating = _at_its_rate(link, board)
    if repeating is None:
        return once
    return min(
        once,
        _card_link_impact(
            card,
            repeating,
            board,
            side,
            yours_to_pick=yours_to_pick,
            leaves_once=leaves_once,
        ),
    )


def once_and_again(
    card: dict,
    link: DeathLink,
    board: Board,
    side: Side,
    *,
    yours_to_pick: bool | None = None,
) -> tuple[float, float | None]:
    """:func:`card_link_impact`'s two readings of ``link``, before the
    count-once ceiling takes the smaller: counted once, and repeating at its
    own rate (:func:`_at_its_rate`; ``None`` where a route has no such
    reading), each route at its weight (:func:`wait_routes`). The ceiling on
    what an "instead" upgrade adds reads them (:func:`upgrade_worths`)."""
    once = again = 0.0
    rated = True
    for weight, read in wait_routes(link, board, link.skip_wait):
        once += weight * _card_link_impact(
            card, read, board, side, yours_to_pick=yours_to_pick
        )
        repeating = _at_its_rate(read, board)
        if repeating is None:
            rated = False
        else:
            again += weight * _card_link_impact(
                card, repeating, board, side, yours_to_pick=yours_to_pick
            )
    return once, (again if rated else None)


def _card_link_impact(
    card: dict,
    link: DeathLink,
    board: Board,
    side: Side,
    *,
    yours_to_pick: bool | None = None,
    leaves_once: bool = True,
) -> float:
    """:func:`card_link_impact` for one reading of the link, on the board
    of the card's own stay (:func:`own_stay`) and end (:func:`as_it_ends`)."""
    unlimited = _waits_for_combat(link, side)
    if unlimited is not None:
        there = 1.0 if had_its_object(link, side) else combat_targets()["share"]
        return there * _card_link_impact(
            card,
            unlimited,
            board,
            side,
            yours_to_pick=yours_to_pick,
            leaves_once=leaves_once,
        )
    waiting = waits_for_a_partner(link, side)
    if waiting is not None:
        unlimited, token = waiting
        there = 1.0 if had_its_object(link, side) else partner_wait(card, token, board)
        return there * _card_link_impact(
            card,
            unlimited,
            board,
            side,
            yours_to_pick=yours_to_pick,
            leaves_once=leaves_once,
        )
    board = as_it_ends(card, link, own_stay(card, board))
    made = bodies(card, board) if link.watched_made else None
    value, stays = cast_as(card, link)
    stays = spell_class(link, board, stays)
    if "EnteredThisTurn" in link.narrowed and not _at_instant_speed(card, link):
        # a creature that entered this turn, taken on your own turn: the
        # share at the end of your turn (E25 item 2: 0.024), not the
        # opponent's (0.348)
        link = replace(
            link,
            narrowed=tuple(
                "EnteredThisTurn:Yours" if t == "EnteredThisTurn" else t
                for t in link.narrowed
            ),
        )
    if link.delivery == "triggered:turnfaceup" and (side, link.reach) == (
        "theirs",
        "all",
    ):
        # turned face up whenever its player likes (CR 116.2b), after the attack that
        # taps their creatures (CR 508.1f): "all other tapped creatures" are those that
        # attacked, not the share tapped on any turn (Thousand Winds)
        link = replace(
            link,
            narrowed=tuple("Attacking" if t == "Tapped" else t for t in link.narrowed),
        )
    link = of_creatures(link)
    marks = [token for token in link.narrowed if _with_a_counter(token) is not None]
    if marks:
        kinds = {_with_a_counter(token) or "" for token in marks}
        placed = own_counters(card, kinds, board, side, link.chained)
        if placed is not None:
            unmarked = replace(
                link, narrowed=tuple(t for t in link.narrowed if t not in marks)
            )
            return min(
                link_impact(
                    unmarked,
                    value,
                    board,
                    side,
                    stays,
                    made,
                    yours_to_pick=yours_to_pick,
                    itself=_its_own_victim(card, unmarked, side),
                    leaves_once=leaves_once,
                ),
                placed,
            )
    return min(
        link_impact(
            read,
            at,
            board,
            side,
            stays,
            made,
            cast_turn=turn,
            yours_to_pick=yours_to_pick,
            itself=_its_own_victim(card, read, side),
            leaves_once=leaves_once,
        )
        for read, at, turn in _readings(card, link, board, value, side)
    )


def _its_own_victim(card: dict, link: DeathLink, side: Side) -> bool | None:
    """Whether ``card``, a creature of yours while out, is one of the
    creatures ``link``'s own filter names (``deaths.card_meets_narrowing``
    on the face the link is read from, with that face's colours): Woebringer
    Demon's "a creature of their choice" names it; Defiler of Souls's "a
    monocolored creature" and Ruthless Winnower's "a non-Elf creature" do not
    (:func:`_edict_takes`). ``None`` where the read can't tell (a token it
    can't check against the card), where the creatures the filter names are
    the card's own tokens (``deaths.names_its_own_tokens``: "sacrifice a
    Homunculus" on Puppet Conjurer, read among your creatures out at the
    board's share, not the tokens it makes), or the face is no creature (Kuon's Essence,
    a flip card's enchantment face, read as its creature front by
    :func:`stays_as`'s stated simplification): today's reading, every
    creature out one it can take. Read only where :func:`_edict_takes` can
    use it, a sacrifice-like link on a side that holds yours."""
    if side == "theirs" or not _edict(link):
        return None
    for tree in trees_for(dict(card)):
        if tree.name != link.card:
            continue
        if not tree.is_type("Creature"):
            return None
        meets = card_meets_narrowing(
            tree, link.narrowed, _face_colours(card, tree.name)
        )
        if meets is False and names_its_own_tokens(tree, link.narrowed):
            # the creatures it names are the card's own tokens (Puppet
            # Conjurer's Homunculi), which this read of the creatures out
            # does not count: today's reading
            return None
        return meets
    return None


def _face_colours(card: dict, face: str) -> tuple[str, ...] | None:
    """The colour letters of ``card``'s face named ``face`` (its record's
    ``colors``), or ``None`` where the record gives none."""
    for one in card.get("card_faces") or ():
        if one.get("name") == face and one.get("colors") is not None:
            return tuple(one["colors"])
    colours = card.get("colors")
    return None if colours is None else tuple(colours)


#: The word of the leave row's quick-pass reading (``data/quick_pass.json``): the
#: share counted for a permanent that gives the card back to the battlefield, read for
#: one that gives it back to its owner's hand.
HANDED_BACK = "an exile until the card leaves that gives the card back to hand"


def _exiler(card: dict) -> tuple[str, bool]:
    """The kind of permanent ``card`` is, as ``data/exile_until.json`` counts how long
    what it exiled stays away, and whether it leaves as a creature does: a creature, an
    Aura on a creature (it goes with its bearer, CR 704.5m), a Vehicle (it attacks and
    blocks, but only while it is crewed), another Aura, an artifact, an enchantment."""
    front = str(card.get("type_line") or "").partition("//")[0]
    if "Creature" in front:
        return "creature", True
    if "Aura" in front:
        hosts = {
            t for tree in trees_for(dict(card)) for t in tree.card_enchant_core_types
        }
        return ("aura on a creature", True) if "Creature" in hosts else ("aura", False)
    for kind in ("Vehicle", "Artifact", "Enchantment"):
        if kind in front:
            return kind.lower(), False
    return "", False


def _away_until_it_leaves(card: dict, board: Board) -> Sequence[float] | None:
    """Of the creatures ``card`` exiles until it leaves, the share still away each round
    after (:func:`exile_until_input`), or ``None`` for a kind of permanent the file does
    not count. The count is limited's; another board moves it by its own stay of such a
    permanent over limited's."""
    kind, dies_as_one = _exiler(card)
    away = exile_until_input()["away"].get(kind)
    if away is None:
        return None
    if isinstance(board.face, OneTurn):
        # back before the opponent's next turn, but for a token, which never returns
        never = exile_until_input()["meta"]["tokens"][kind]
        return [never for _round in away]

    def stay(on: Board) -> tuple[float, ...]:
        return on.survives_creature if dies_as_one else on.survives_other

    return [
        min(1.0, share * here / counted)
        for share, here, counted in zip(away, stay(board), stay(LIMITED), strict=False)
    ]


def withheld(card: dict, board: Board) -> float:
    """The share of the rounds left in a game that a card exiled from a HAND until
    ``card`` leaves stays out of it (Deep-Cavern Bat; back in the hand then, CR 610.3):
    the counted share of the creatures exiled so (:func:`exile_until_input`), less the
    tokens among them, which never come back, over the rounds the game still runs; 1 for
    a kind of permanent the file does not count."""
    away = _away_until_it_leaves(card, board)
    if away is None:
        return 1.0
    tokens = exile_until_input()["meta"]["tokens"][_exiler(card)[0]]
    there = [max(0.0, share - tokens) / (1 - tokens) for share in away]
    held = cast = 0.0
    for turn, share in cast_turns(printed_value(card), board, stays_as(card)):
        runs = board.reaches[turn:][: len(there)]
        if share and runs:
            held += share * sum(a * b for a, b in zip(there, runs, strict=False))
            cast += share * sum(runs)
    return held / cast if cast else 1.0


def _away_until_cast_again(link: DeathLink, turn: int) -> Sequence[float] | None:
    """Of the creatures ``link`` puts where their owner may cast them again (their hand;
    exile, by airbend: CR 701.65a), the share not back each round after, for one that
    leaves on ``turn`` (:func:`bounce_away_input`), or ``None`` for any other link. An
    exile the owner may play it from at its own cost reads the hand curve (stated)."""
    kind = link.to
    if link.recast:
        kind = "recast" if link.recast_paid else "hand"
    bands = bounce_away_input()["away"].get(kind)
    if link.back or bands is None:
        return None
    return bands[sum(turn > last for last in bounce_away_input()["last_turn_of_band"])]


def library_row(card: dict, link: DeathLink) -> str:
    """The row of :func:`bounce_away_input` a permanent ``link`` puts into its owner's
    library reads (``DeathLink.place``): a spell's by its speed where the count holds
    enough of each, else the place's; shuffled in by an ability apart from a spell
    (whose owners often find a card at once). ``""`` for a place nobody counted."""
    rows = bounce_away_input()["away"]
    spell = (link.via or link.delivery) == "spell"
    if link.place == "shuffled" and not spell:
        return "shuffled_by_an_ability"
    speed = "instant" if _at_instant_speed(card, link) else "sorcery"
    by_speed = f"{link.place}: {speed}"
    if spell and by_speed in rows:
        return by_speed
    return link.place if link.place in rows else ""


def _away_until_drawn_again(
    card: dict, link: DeathLink, turn: int
) -> Sequence[float] | None:
    """Of the creatures ``link`` puts into their owner's library, the share not back
    each round after, for one that leaves on ``turn``; ``None`` for a place nobody
    counted."""
    row = library_row(card, link)
    if link.back or not row:
        return None
    given = bounce_away_input()
    return given["away"][row][sum(turn > last for last in given["last_turn_of_band"])]


def drawn_again(card: dict, link: DeathLink, board: Board) -> float:
    """Of the cards ``link`` puts into their owner's library, the share their owner
    draws again (less the same after a kill), over every one put there, the games that
    end first among them: the counted share of each turn band, weighted over the turns
    ``card`` is cast (``draw_it_costs`` of :func:`bounce_away_input`; the digest's
    G784). 0 for a place that costs no draw."""
    given = bounce_away_input()
    cost = given["draw_it_costs"].get(link.place)
    if not cost:
        return 0.0
    total = cast = 0.0
    for turn, share in cast_turns(printed_value(card), board, stays_as(card)):
        band = sum(turn > last for last in given["last_turn_of_band"])
        total += share * cost["drawn_again"][band]
        cast += share
    return total / cast if cast else 0.0


#: Where a permanent phased out goes (``phased_impact``): nowhere, for one round.
PHASED_OUT = "phased out"
_ONE_ROUND: Sequence[float] = (1.0,)


def kept_away(
    card: dict, link: DeathLink, board: Board, *, creature: bool = True
) -> float:
    """The share of a creature's turns that ``link`` keeps it away: 1 for a removal for
    good. Over the rounds the creature would have stayed (``Board.survives_creature``,
    while the game runs), the counted share still away, the mean over the turns ``card``
    is cast. An exile until ``card`` leaves (``DeathLink.back`` ``until_leaves``: "exile
    target creature an opponent controls until this creature leaves the battlefield")
    gives it back then (CR 610.3; :func:`_away_until_it_leaves`); a return to its
    owner's hand, and an exile its owner may cast it from (``DeathLink.recast``), until
    it is cast again (:func:`_away_until_cast_again`). A token never returns (CR 111.8)
    and is counted as away in both. A creature put into its owner's library, until it is
    drawn and cast again, by the place it goes to (:func:`_away_until_drawn_again`; the
    draw it costs its owner is the draw number's, ``draw_impact.theirs_not_drawn``); at
    a place nobody counted it is read as gone for good. A return the card's own static
    keeps from being cast again (:attr:`DeathLink.bar`) reads as an exile until the card
    leaves; one a parked clause bars until your next turn is read whole. What is phased
    out (:data:`PHASED_OUT`) is away for one round, until its controller's next untap
    step (CR 502.1, 702.26b). ``creature``
    false: of a permanent that is none, the same rounds over its own stay
    (``Board.survives_other``; asked for a library alone, ``noncreature_impact``)."""
    if link.bar == BAR_NEXT_TURN:
        return 1.0
    lasts = link.back == "until_leaves" or link.bar == BAR_SOURCE
    until = _away_until_it_leaves(card, board) if lasts else None
    if until and isinstance(board.face, OneTurn):
        # gone for the part of its first round the card is there: the block it misses
        until = [1 - (1 - until[0]) * (1 - board.face.turn), *until[1:]]
    tucked = link.to == "library"
    stay = board.survives_creature if creature else board.survives_other
    kept = cast = 0.0
    for turn, share in cast_turns(printed_value(card), board, stays_as(card)):
        still = (
            _ONE_ROUND
            if link.to == PHASED_OUT
            else until
            if lasts
            else _away_until_drawn_again(card, link, turn)
            if tucked
            else _away_until_cast_again(link, turn)
        )
        if still is None:
            return 1.0
        if not share:
            continue
        left = [
            there * runs
            for there, runs in zip(stay, board.reaches[turn:], strict=False)
        ]
        kept += (
            share * sum(a * b for a, b in zip(still, left, strict=False)) / sum(left)
        )
        cast += share
    return kept / cast if cast else 1.0


def _at_instant_speed(card: dict, link: DeathLink) -> bool:
    """Whether a link can go off on an opponent's turn: an instant or a card
    with flash, an activated ability, or a trigger that is no step of your
    own turns; a sorcery, a permanent spell's own resolution or enters
    trigger, and a step of your own turns go off on yours."""
    delivery = link.via or link.delivery
    if delivery.startswith("activated"):
        return True
    if delivery in {"spell", "triggered:enters"}:
        types = str(card.get("type_line") or "")
        return "Instant" in types or "Flash" in (card.get("keywords") or ())
    if delivery == "triggered:phase":
        return link.turns != ""
    return True


def _with_a_counter(token: str) -> str | None:
    """The counter kind a "with a counter on it" narrowing names
    (``Counters:GE:1:bounty``: ``bounty``; ``""`` for any counter), or
    ``None`` for any other token (a "without" one included)."""
    kind, _, rest = token.partition(":")
    if kind != "Counters":
        return None
    comparator, _, tail = rest.partition(":")
    number, _, named = tail.partition(":")
    if (comparator, number) not in (("GE", "1"), ("GT", "0")):
        return None
    return named


def own_counters(
    card: dict, kinds: set[str], board: Board, side: Side, chained: str = ""
) -> float | None:
    """How many creatures on ``side`` the card's own placements mark with a
    counter of ``kinds`` over a game (``""``: any kind), or ``None`` where it
    places none (Dan's decision, 2026-11-30: "with a counter on it" stays the
    board's stated share except where the card places that counter itself,
    its own placements setting how many creatures are eligible): each
    placement's creatures a use (its targets, or every creature its filter
    names there) times its uses (:func:`times`; one activated from the hand,
    on the turns before the card is cast at the measured activation rate).
    A placement that shares one use a turn with the link that takes the
    creature (``chained``: both {T} abilities of Bounty Hunter) alternates
    with it, so half its uses mark a creature the other half take."""
    found = [
        placement
        for placement in card_counter_placements(card)
        if "" in kinds or placement.kind in kinds
    ]
    if not found:
        return None
    wanted = {"theirs": ("theirs", "either"), "yours": ("yours", "either")}.get(
        side, ("theirs", "yours", "either")
    )
    total = 0.0
    for placement in found:
        if placement.whose not in wanted:
            continue
        alternate = 0.5 if chained and placement.ability == chained else 1.0
        total += (
            alternate
            * _placed_a_use(placement, board, side)
            * _placement_uses(placement, card, board)
        )
    return total


def _placed_a_use(placement: CounterPlacement, board: Board, side: Side) -> float:
    """The creatures one use of a placement marks on ``side``."""
    if placement.reach == "all":
        sides = ("theirs", "yours") if side == "any" else (side,)
        return sum(
            board.creatures_on(one)
            for one in sides
            if placement.whose in ("either", one)
        )
    return float(placement.targets)


def _placement_uses(placement: CounterPlacement, card: dict, board: Board) -> float:
    """How many times a placement goes off in a game (:func:`times`); one
    activated from the hand, each of your turns before the card is cast that
    its mana is there, on the share of your mana it may take
    (``Board.spare_mana``, as :func:`use_turns` prices an ability that asks
    mana)."""
    value = printed_value(card)
    if placement.from_hand:
        asked = float(placement.mana or 0)
        cast = board.arrival.first(value)
        first = max(1, math.ceil(asked))
        return sum(
            board.reaches[turn]
            * (min(1.0, turn * board.spare_mana / asked) if asked else 1.0)
            for turn in range(first, cast)
        )
    return times(
        placement.delivery,
        value,
        board,
        repeatable=placement.repeatable,
        mana=placement.mana,
        loyalty=placement.loyalty,
        loyalty_wait=placement.loyalty_wait,
        x=placement.x,
        stays=stays_as(card),
        step=placement.step if placement.turns == "" else "",
        landfall=placement.landfall,
    )


def whole_way(card: dict, board: Board) -> tuple[dict, Board] | None:
    """The one way of ``card`` its removal numbers are read on WHOLE
    (``ways.alone_above``), picked by the opposing creatures it removes: the same way
    then gives your own losses and every other part, never the best of each. ``None``:
    the ways share out the casts. :func:`impact` takes it here, and the removal
    family's figures (``families.figures_of``) from here. The time a creature put into
    a library is away is left out of the choice (``tucks_whole``), as for the removal
    row's label: a dearer way that shuffles it in does not beat a cheaper one that puts
    it where it is drawn again (the digest's G784 (2): Ice Magic)."""
    from mtg_utils._analysis.links.ways import alone_above, best_ways

    def theirs(way: dict, on: Board) -> float:
        return impact(way, on, "theirs", tucks_whole=True)[0]

    return alone_above(card, board, best_ways(card, board, theirs), theirs)


def impact(
    card: dict,
    board: Board,
    side: Side,
    *,
    dies: bool = False,
    blinks: bool = False,
    accepts: Callable[[DeathLink], bool] | None = None,
    counted: Callable[[DeathLink, float], float] | None = None,
    tucks_whole: bool = False,
) -> tuple[float, DeathLink | None]:
    """The card's impact on ``side``'s creatures and its largest link: the
    best of its counted links (:func:`counted_links`, each by
    :func:`card_link_impact`) within each ability, added over the card's
    separate abilities, which can both happen in a game (an enters trigger
    and an activated ability), and the best of its faces, of which one is in
    play (:func:`sum_by_ability`; Dan's decision, 2026-11-30). Modes or
    halves of one ability are not added. The card leaving itself counts
    once, and no sum takes more creatures than are ever there.
    ``accepts=lambda link: feeds(link, wait)`` counts for one trigger: a
    sacrifice trigger counts no destroy. The links are built for ``side``'s
    share (:func:`side_share`); on the ``"any"`` side a link each player
    decides for their own permanents is read on each share
    (:func:`_each_share`). A card with several ways to cast it is never read below
    one of them alone (:func:`whole_way`, on either side and for a trigger's).
    ``counted``: what one link counts, of its own reading (one side only), a payment's
    by what it buys and what a use gives up (``paid.counted``: the readout's loss; the
    readers that want the permanent gone give none). An exile until the card leaves
    and a return to hand count on the opponents' side for the share of the creature's
    turns it is away (:func:`kept_away`), and so does a creature put into its owner's
    library (yours in the readout's loss: ``paid.share_lost``); a reader of events
    (``dies``, ``blinks``) counts it whole. ``tucks_whole``: a creature put into a
    library counts whole too: for the draws it costs its owner, one a creature put
    there, and for the removal row's label, which such a card keeps."""
    from mtg_utils._analysis.links import faces
    from mtg_utils._analysis.links.opened import as_read
    from mtg_utils._analysis.links.ways import best_ways

    # a card that turns over by a counted turning: each face on its own turns; one with
    # an Adventure or an Omen: each half at its own counted casts, of the same copies
    read_as = faces.reads(card, board)
    turned = [
        impact(
            one.card,
            one.board,
            side,
            dies=dies,
            blinks=blinks,
            accepts=accepts,
            counted=counted,
            tucks_whole=tucks_whole,
        )
        for one in read_as
    ]
    if turned:
        whole_of = faces.joined(read_as, [got for got, _ in turned])
        total = min(whole_of, _ever(card, board, side))
        return total, max(turned, key=lambda r: r[0])[1]

    def read(way: dict, on: Board) -> tuple[float, DeathLink | None]:
        return impact(
            way,
            on,
            side,
            dies=dies,
            blinks=blinks,
            accepts=accepts,
            counted=counted,
            tucks_whole=tucks_whole,
        )

    ways = best_ways(card, board, lambda way, on: read(way, on)[0])
    whole = whole_way(card, board)
    if whole is not None:
        ways = (whole,)
    if len(ways) > 1:  # the ways to cast it share out one cast: they add
        reads = [read(way, read_on) for way, read_on in ways]
        return sum(got for got, _ in reads), max(reads, key=lambda r: r[0])[1]
    card, board = as_read(ways[0][0], "leave"), ways[0][1]
    share = side_share(side)
    links = counted_links(card, dies=dies, blinks=blinks, accepts=accepts, share=share)
    links = [at_its_count(card, link, board) for link in links]
    if side == "any":
        mine = counted_links(
            card, dies=dies, blinks=blinks, accepts=accepts, share="you"
        )
        mine = [at_its_count(card, link, board) for link in mine]
        scored = _each_share(card, board, links, mine, blinks=blinks)
    else:
        scored = [
            (_side_value(card, link, board, side, blinks=blinks), link)
            for link in links
        ]
        if side == "theirs" and not (dies or blinks):
            # a reader of an event (a creature leaves) counts it whole
            scored = [
                (
                    got
                    if tucks_whole and link.to == "library"
                    else got * kept_away(card, link, board),
                    link,
                )
                for got, link in scored
            ]
        if counted is not None:
            scored = [(counted(link, got), link) for got, link in scored]
    if not scored:
        return (0.0, None)
    total = sum_by_ability(
        outcomes_weighed(
            _upgrades_read(
                card,
                [(got, link) for got, link in scored if link.whose != "self"],
                board,
                side,
            ),
            board,
            beside=taken_beside(card, side),
            card=card,
        ),
        event_rate=board.event_rate,
    )
    # the card leaves once, by whichever of its links (a link of the card
    # itself reads the whole card a use, no chance of the use: its exclusive
    # outcomes are not weighed, as its conditions are not read)
    total += max((got for got, link in scored if link.whose == "self"), default=0.0)
    total = min(total, _ever(card, board, side))
    best = max(scored, key=lambda pair: pair[0])
    return (total, best[1] if best[0] > 0 else None)


#: The kinds of exclusive outcome (``outcomes.Branch.kind``) the removal
#: number weighs by the shared weighing (``outcomes.combine``; the owner's
#: ruling R13 of 2026-12-02, carried to every number by "a ruling reaches its
#: reason"): each arm at its chance (:func:`_chance`), the arms of one group
#: added, never the best of them. A mode chosen at random (either/or outcomes'
#: S3), a die's results table (S4: each row the share of the die's faces it
#: covers, CR 706.1a, 706.3a), an "otherwise" (S5: the arm its condition
#: gives at that condition's value with its link, the other arm at the rest of
#: it, ``terms.weighed_otherwise``), a vote (S6: its smaller outcome on a
#: board of more than one opponent, on one the outcome the controller forces,
#: ``outcomes.forced_arm``; G45: no other player's decision besides), a coin
#: flip (S7: one half, CR 705.1, the owner's ruling G56; an "if you win" whose
#: chance nobody knows, a clash's, keeps the one condition value, row DEATH
#: L5), an "instead" (S8: the arm its condition gives at that condition's
#: value, read with its link's own condition, the other arm at the rest of
#: it, R13; where every arm holds its link, :func:`unread_arms`; on a
#: repeating ability by the owner's ruling G57, :func:`upgrade_worths`), an
#: "if you don't" (S8c: after another player's option the arm at its value,
#: a link that reads that player's doing at a value of its own not weighed
#: twice, ``outcomes.weighed``; after the controller's own free option the
#: better arm, ``outcomes.free_decline``). Labels (friend or foe) keep the
#: best link of the ability, the controller's own choice.
WEIGHED: frozenset[str] = frozenset(
    {"random", "die", "otherwise", "vote", "flip", "instead", "if_not"}
)


#: The kinds :func:`unread_arms` reads: the conditioned outcomes whose arms the
#: record is checked for (``deaths.ARMS_READ_KINDS``).
ARMS_READ: frozenset[str] = ARMS_READ_KINDS & CONDITIONED


def unread_arms(
    links: Sequence[Any], arms: Mapping[GroupKey, Mapping[str, bool]]
) -> frozenset[GroupKey]:
    """The groups of an "instead" or "if you don't" among ``links`` (a card's
    counted links of one family, on one share) that the number does not
    weigh: the rule of either/or outcomes' fix round, a group is weighed only
    where every outcome the text gives has a link in it, carried to these
    kinds (``deaths.ARMS_READ_KINDS``). ``arms`` is the family's read of the
    record (``deaths.leave_arms_read``, ``mana.mana_arms_read``): each arm the
    record gives and whether it holds an instruction the family reads. Held:

    * an arm that holds such an instruction and no counted link: a link the
      builders do not make or do not count (Arrow Storm's 5 damage, which
      phase types under a ``ChooseOneOf``; Twinstrike's "Destroy those
      creatures instead", whose link names no creature), so the arm with its
      link would read as nothing beside the other at the rest of the
      condition's value. An arm holding only verbs the family never reads
      ("phases out" — Divine Smite) is rightly worth nothing: weighed.
    * the arm its condition gives taking fewer objects than the arm it
      replaces (every link of it one creature where every link of the other
      is a sweep, or fewer targets): the record does not carry the
      replaced instruction's objects to the replacement (Marsh Casualties'
      "those creatures get -2/-2 ... instead", typed on one target beside the -1/-1 to
      "creatures target player controls"; Shatterskull Smashing's "twice X
      damage divided as you choose among" its two targets, read on one).
    * a repeating ability's upgrade held back by the conservative rule
      (:func:`held_back`) where an arm holds more than one link: the owner's
      ruling G57 reads one upgrade over one plain version
      (:func:`upgrade_worths`) and leaves any other shape alone, so without
      this hold such a group would be weighed by R13, the rule G57 replaced
      for a repeating ability. On the bulk today the first hold already
      holds every group this one does; it guards the next card of the shape.

    A held group keeps the reading before either/or outcomes' S8
    (:func:`arms_held`): its outcome is not on its links, the ability's
    best link taken, each arm at its own condition."""
    found: dict[GroupKey, dict[str, list[Any]]] = {}
    for link in links:
        for one in link.branch:
            if one.kind in ARMS_READ and one.group is not None:
                found.setdefault(one.group, {}).setdefault(one.arm, []).append(link)
    held: set[GroupKey] = set()
    for group, linked in found.items():
        given = arms.get(group, {})
        taken, rest = linked.get("taken", []), linked.get("rest", [])
        if (
            any(reads and arm not in linked for arm, reads in given.items())
            or _fewer_objects(taken, rest)
            or (
                any(held_back(link) for link in taken)
                and (len(taken) != 1 or len(rest) != 1)
            )
        ):
            held.add(group)
    return frozenset(held)


def held_back(link: DeathLink | ManaLink | BodyLink) -> bool:
    """Whether a link is a repeating use the conservative rule holds back,
    counted once with its repeating reading the ceiling (its words,
    ``unpriced``; the owner's ruling of 2026-12-02)."""
    return bool(link.repeatable and link.unpriced)


def upgrade_worths[L: (DeathLink, ManaLink, BodyLink)](
    scored: list[tuple[float, L]],
    full: Callable[[L], float],
    readings: Callable[[L], tuple[float, float | None]],
) -> list[tuple[float, L]]:
    """``scored`` with each "instead" on a repeating ability read by the
    owner's ruling G57 of 2026-12-04: "A repeating ability with a better
    version "instead": the plain part in full, the ceiling on what the
    upgrade adds." "A card never reads below what it does with no condition
    met." Where the arm its condition gives is one link held back by the
    conservative rule (:func:`held_back`) beside one link of the other arm:
    the plain link read whole, its arm's chance off (``full``: what it does
    with no condition met, repeating as it reads with no upgrade), and the
    upgrade link worth what it adds over it, the count-once ceiling on that
    add: the smaller of the upgrade counted once less the plain version
    counted once and the upgrade repeating less the plain version repeating
    (``readings``), the plain version read under the upgrade's condition
    and words, never below nothing. Added by the shared weighing (each worth
    taken as it is), the use reads the plain part plus the add. On a one-shot
    the two readings are one and the sum is R13's weighing (the arm at the
    value, the other at the rest). ``full`` and ``readings`` are the
    number's own reads of a link (the removal number's on its side, the mana
    number's)."""
    from mtg_utils._analysis.links.bodies import BodyLink

    pairs: dict[GroupKey, dict[str, list[int]]] = {}
    for at, (_got, link) in enumerate(scored):
        for one in link.branch:
            if one.kind == "instead" and one.group is not None:
                pairs.setdefault(one.group, {}).setdefault(one.arm, []).append(at)
    out = list(scored)
    for group, arms in pairs.items():
        taken, rest = arms.get("taken", []), arms.get("rest", [])
        if len(taken) != 1 or len(rest) != 1:
            continue
        upgrade, plain = scored[taken[0]][1], scored[rest[0]][1]
        if not held_back(upgrade):
            continue
        whole = replace(
            plain, branch=tuple(b for b in plain.branch if b.group != group)
        )
        under = replace(
            whole,
            conditional=True,
            unpriced=tuple(dict.fromkeys((*plain.unpriced, *upgrade.unpriced))),
        )
        better = upgrade
        if isinstance(under, DeathLink) and isinstance(upgrade, DeathLink):
            # both at the share the upgrade's condition is counted at, where one is
            under = replace(under, held_share=upgrade.held_share)
        if isinstance(under, BodyLink) and isinstance(upgrade, BodyLink):
            # both under the upgrade's condition, at the share it is counted at: an
            # upgrade that makes as many tokens adds none (Scute Swarm)
            under = replace(under, gated=True, asks=upgrade.asks)
            rest_of = tuple(b for b in upgrade.branch if b.group != group)
            better = replace(upgrade, branch=rest_of)
        once, again = readings(better)
        once_plain, again_plain = readings(under)
        added = once - once_plain
        if again is not None and again_plain is not None:
            added = min(added, again - again_plain)
        out[rest[0]] = (full(whole), plain)
        out[taken[0]] = (max(0.0, added), upgrade)
    return out


def floored_upgrades(
    scored: list[tuple[float, DeathLink]], board: Board
) -> list[tuple[float, DeathLink]]:
    """``scored`` with each "instead" no reading of G57's took (a one-shot's) never
    under the arm it replaces: "A card never reads below what it does with no condition
    met" (the owner's G57). R13 adds the two arms, each at its chance, so an upgrade the
    number sizes under the plain version (Dragon's Fire: "damage equal to the power of
    that card or creature", read at the greatest power you have by that turn, a
    creature that is not yet there) took 0.7 of the plain spell away for an option its
    caster takes only where it is better. What the sum lacks of the plain arm read
    whole (its worth over its arm's chance) goes to the upgrade."""
    arms: dict[GroupKey, dict[str, list[int]]] = {}
    for at, (_got, link) in enumerate(scored):
        for one in weighed_outcomes(link):
            if one.kind == "instead" and one.group is not None:
                arms.setdefault(one.group, {}).setdefault(one.arm, []).append(at)
    out = list(scored)
    for group, found in arms.items():
        taken, rest = found.get("taken", []), found.get("rest", [])
        if not taken or not rest or any(held_back(scored[at][1]) for at in taken):
            continue
        chance = {
            at: arm_chance(one, value=_asked((one,), board))
            for at in rest
            for one in scored[at][1].branch
            if one.group == group
        }
        plain = max((out[at][0] / chance[at] for at in rest if chance[at]), default=0.0)
        best = max(taken, key=lambda at: out[at][0])
        got, upgrade = out[best]
        out[best] = (max(got, plain - max(out[at][0] for at in rest)), upgrade)
    return out


def _fewer_objects(taken: Sequence[Any], rest: Sequence[Any]) -> bool:
    """Whether every link of the arm an "instead" condition gives takes fewer
    objects than every link of the arm it replaces: one creature against a
    sweep (``reach``), or fewer targets (``targets``). A link with no reach
    (a mana link) takes none of either."""
    if not taken or not rest:
        return False
    if all(getattr(t, "reach", "") == "one" for t in taken) and all(
        getattr(r, "reach", "") == "all" for r in rest
    ):
        return True
    return max(getattr(t, "targets", 0) or 1 for t in taken) < min(
        getattr(r, "targets", 0) or 1 for r in rest
    )


def arms_held[L: (DeathLink, ManaLink, BodyLink)](
    links: list[L], arms: Mapping[GroupKey, Mapping[str, bool]]
) -> list[L]:
    """``links`` with the outcome of each group :func:`unread_arms` holds
    taken off them: such a group is read as before either/or outcomes' S8,
    its arms each at its own condition, the ability's best link taken (a link
    that says no instruction is never added to another: Golden Demise's
    "instead")."""
    held = unread_arms(links, arms)
    if not held:
        return links
    out: list[Any] = [
        replace(
            link,
            branch=tuple(b for b in link.branch if b.group not in held),
            **({} if isinstance(link, BodyLink) else {"instruction": ""}),
        )
        if any(b.group in held for b in link.branch)
        else link
        for link in links
    ]
    return out


def weighed_outcomes(
    link: object, kinds: frozenset[str] | None = None
) -> tuple[Branch, ...]:
    """The exclusive outcomes of ``kinds`` (a number's weighed kinds; by
    default :data:`WEIGHED`, the removal number's) ``link`` sits in,
    outermost first; its other outcomes are left to their own slices."""
    kinds = WEIGHED if kinds is None else kinds
    return tuple(one for one in getattr(link, "branch", ()) if one.kind in kinds)


def outcomes_chance(
    link: object,
    board: Board,
    kinds: frozenset[str] | None = None,
    *,
    reads_its_own_doing: bool = False,
) -> float:
    """The chance of a use of ``link`` its weighed exclusive outcomes give
    (:func:`weighed_outcomes`; ``outcomes.arm_chance`` of each, multiplied):
    the removal number's (:func:`_chance`) and the mana number's
    (``mana_impact.link_mana``) one reading of it. ``reads_its_own_doing``:
    the link already reads the doing an "if you don't" asks about at a value
    of its own (a loss another player may decline, the removal number's; a
    payment another player may make, ``ManaLink.opponent_pays``, the mana
    number's), so that arm is not weighed twice (``outcomes.weighed``, the
    exception card draw reads)."""
    chance = 1.0
    for one in weighed_outcomes(link, kinds):
        chance *= arm_chance(
            one, value=_asked((one,), board), reads_its_own_doing=reads_its_own_doing
        )
    return chance


def _asked(branches: Iterable[Branch], board: Board) -> float:
    """The chance the condition of an outcome among ``branches`` holds: the board's
    count of the kind an "instead" asks its target to be where it has one (a +1/+1
    counter: ``Board.with_counter``), a colour ("if that creature is white") at the
    share a kill of that colour alone finds of a plain kill's, for its caster holds the
    card for such a target (:meth:`Board.timed_takes`, as Execute and Slay are read),
    else the one condition value."""
    for one in branches:
        if one.counted is not None:
            return one.counted
        counted = tuple(
            t for t in one.narrows if t.startswith(("Counters:", "HasColor:"))
        )
        if any(t.startswith("HasColor:") for t in counted):
            theirs = (("theirs", 1),)
            plain = board.timed_takes(theirs, 1.0, 1)
            return board.timed_takes(theirs, board.names(counted), 1) / plain
        if counted:
            return board.names(counted)
    return board.conditional


#: How a family reads what one use does by several instructions: the links of one use,
#: each the best reading of its instruction, to what each brings beside the others.
type Beside = Callable[[list[tuple[float, Any]], "Board"], list[tuple[float, Any]]]


def use_value(
    scored: Sequence[tuple[float, Any]],
    board: Board,
    kinds: frozenset[str] | None = None,
    beside: Beside | None = None,
    card: dict | None = None,
) -> float:
    """What one use of one ability is worth, from its links' worths
    (``scored``, each already at its arm's chance: :func:`_chance`, the mana
    number's own). What its instructions do in the one use is ADDED (CR 608.2c; the
    owner's decision of 2026-12-24): two links with two instructions
    (``instruction``) both happen, two of one instruction are two readings of it
    ("any target"), the better one counting. The exclusive outcomes of ``kinds``
    are weighed by the shared weighing (``outcomes.combine``, the arms of a group
    added, each worth taken as it is: ``reads_its_share``). Compared still, the
    best one counting: the options of a choice, two units under one key (one trigger
    phase reads twice, uses that share the tap or the card), an exclusive outcome
    nobody weighs. ``beside``: what one instruction brings beside the others where
    they take of the same things (:func:`taken_beside`, the boosts' own); without
    it, two instructions on one object (``acts_on``) are the better one. ``card``, where
    given: the modes it lets one use take together are read as one
    (:mod:`taken_together`), beside each other as two instructions are."""
    return max(
        (
            sum(share * worth for share, worth, _modes in use)
            for use in _takings(scored, board, kinds, beside, card)
        ),
        default=0.0,
    )


#: What one use may be: on each share of the uses, its worth and the links it takes,
#: each with how much of its figure.
type Taking = list[tuple[float, float, list[tuple[float, Any]]]]


def best_use(
    scored: Sequence[tuple[float, Any]],
    board: Board,
    kinds: frozenset[str] | None = None,
    card: dict | None = None,
) -> list[tuple[float, list[tuple[float, Any]]]]:
    """The links of the use :func:`use_value` counts, the best reading of each of its
    instructions, each with how much of its figure is taken, on each share of the uses:
    for a number of several parts, which reads each part over them
    (:func:`done_together`)."""
    uses = _takings(scored, board, kinds, None, card)
    best = max(uses, key=lambda use: sum(share * worth for share, worth, _m in use))
    return [(share, links) for share, _worth, links in best]


def _takings(
    scored: Sequence[tuple[float, Any]],
    board: Board,
    kinds: frozenset[str] | None,
    beside: Beside | None,
    card: dict | None,
) -> list[Taking]:
    """The uses only one of which happens (:func:`_uses`), the modes of one choice that
    ``card`` lets one use take together as one of them."""
    out: list[Taking] = []
    choices: dict[str, dict[Option, list[tuple[float, Any]]]] = {}
    for items in _uses(scored):
        parts = _instructions(items, kinds)
        option = taken_together.several(parts[0][1]) if card is not None else None
        if option is None:
            parts = _beside_each_other(parts, board, beside)
            worth = _all_happen(parts, board, kinds)
            out.append([(1.0, worth, [(1.0, link) for _got, link in parts])])
        else:
            choices.setdefault(option.choice, {}).setdefault(option, []).extend(parts)
    for modes in choices.values():
        alone = {
            one: done_together(parts, board, kinds, beside)
            for one, parts in modes.items()
        }
        first = next(iter(modes.values()))[0][1]
        use: Taking = []
        for share, picked in taken_together.taken(alone, first, card or {}, board):
            much = dict[object, float](picked)
            each = [
                (got * some, link) for one, some in picked for got, link in modes[one]
            ]
            each = _beside_each_other(each, board, beside)
            links = [(much[taken_together.several(link)], link) for _got, link in each]
            use.append((share, _all_happen(each, board, kinds), links))
        out.append(use)
    return out


def done_together(
    parts: list[tuple[float, Any]],
    board: Board,
    kinds: frozenset[str] | None = None,
    beside: Beside | None = None,
) -> float:
    """What the instructions of one use are worth, each at what it brings beside the
    others (``beside``)."""
    return _all_happen(_beside_each_other(parts, board, beside), board, kinds)


def _beside_each_other(
    parts: list[tuple[float, Any]], board: Board, beside: Beside | None
) -> list[tuple[float, Any]]:
    return (beside or one_each)(parts, board) if len(parts) > 1 else parts


def _all_happen(
    parts: list[tuple[float, Any]], board: Board, kinds: frozenset[str] | None
) -> float:
    """The instructions of one use added (:func:`_happens`); those of two modes both
    happen, whatever each says of its own outcomes."""
    by_mode: dict[object, list[tuple[float, Any]]] = {}
    for got, link in parts:
        by_mode.setdefault(taken_together.several(link), []).append((got, link))
    return _add([_happens(mode, board, kinds) for mode in by_mode.values()])


def _uses(scored: Sequence[tuple[float, Any]]) -> list[list[tuple[float, Any]]]:
    """``scored`` (one ability key's links) by the uses only one of which happens: its
    units and, in each, the options of its choice (``option``, ``mode``), and of an "X
    or Y" (``either``) the branch that brings the most. The lines of a spell with no
    modes are one use (``outcomes.LINE``), and so are two units one outcome's arms are
    printed over (Precipitous Drop's "-5/-5 instead")."""

    def unit_of(link: object) -> tuple[str, str]:
        origin, _, rest = str(getattr(link, "instruction", "")).partition("|")
        granted, is_one, _ = rest.partition("|definition|")
        if is_one:  # one of the abilities a static hands out (Wolfhunter's Quiver)
            return origin, granted
        return origin, "" if origin == LINE else rest.partition("|")[0]

    printed: dict[object, tuple[str, str]] = {}
    one_with: dict[tuple[str, str], tuple[str, str]] = {}
    for _got, link in scored:
        for one in getattr(link, "branch", ()):
            mine = unit_of(link)
            one_with[mine] = printed.setdefault(one.group, one_with.get(mine, mine))
    apart: dict[object, list[tuple[float, Any]]] = {}
    for got, link in scored:
        option = getattr(link, "option", None)
        picked: object = getattr(link, "mode", None)
        if option is not None:
            picked = (option.choice, option.option)
        if any(one.kind == "random" for one in getattr(link, "branch", ())):
            picked = None  # a mode at random is an outcome, no choice
        key = (one_with.get(unit_of(link), unit_of(link)), picked)
        apart.setdefault(key, []).append((got, link))
    return [_branch_taken(items) for items in apart.values()]


def _branch_taken(items: list[tuple[float, Any]]) -> list[tuple[float, Any]]:
    """``items`` with one branch of each "your choice of X or Y": the one whose links
    bring the most (Lava Storm; Grimdancer)."""

    def of_a_choice(link: object) -> str:
        """``<choice>:<branch>`` by the link's own word (``either``), else by its
        instruction's place in the choice; ``""`` outside one."""
        choice, inside, rest = str(getattr(link, "instruction", "")).partition(
            "|branches|"
        )
        place = f"{choice}:{rest.partition('|')[0]}" if inside else ""
        return str(getattr(link, "either", "")) or place

    brings: dict[str, dict[str, float]] = {}
    for got, link in items:
        choice, _, branch = of_a_choice(link).partition(":")
        if branch:
            of = brings.setdefault(choice, {})
            of[branch] = of.get(branch, 0.0) + got
    if not brings:
        return items
    best = {f"{at}:{max(of, key=lambda b: of[b])}" for at, of in brings.items()}
    return [one for one in items if of_a_choice(one[1]) in ("", *best)]


def _weighed_by_use(
    items: Sequence[tuple[float, Any]], kinds: frozenset[str] | None
) -> dict[int, tuple[Branch, ...]]:
    """The outcomes of each link (by ``id``) the shared weighing reads."""
    held = _chooser_unread(items)
    return {
        id(link): tuple(o for o in weighed_outcomes(link, kinds) if o.group not in held)
        for _got, link in items
    }


def _instructions(
    items: list[tuple[float, Any]], kinds: frozenset[str] | None
) -> list[tuple[float, Any]]:
    """What one use (``items``) does, a link for each of its instructions; the best link
    alone where it is one of several outcomes nobody weighs."""
    weighed = _weighed_by_use(items, kinds)
    arms: dict[object, set[str]] = {}
    for _got, link in items:
        for one in getattr(link, "branch", ()):
            if one not in weighed[id(link)]:
                arms.setdefault(one.group, set()).add(one.arm)
    if any(len(found) > 1 for found in arms.values()):
        return [max(items, key=lambda one: one[0])]
    best: dict[object, tuple[float, Any]] = {}
    for got, link in items:
        at = (getattr(link, "instruction", ""), _arms(link))
        if at not in best or got > best[at][0]:
            best[at] = (got, link)
    return _one_condition(list(best.values()))


#: A trigger's gate that is one of its effects' own (``reads.trigger_gates``), not the
#: whole ability's.
_EFFECTS_OWN = "effect condition"


def _one_condition(parts: list[tuple[float, Any]]) -> list[tuple[float, Any]]:
    """``parts`` with the best alone of those that each wait for a condition of their
    own: how many of them hold in one use nobody counted ("put a flying counter on any
    creature you control if a creature card in your graveyard has flying. Repeat this
    process for first strike, ...": Kathril, Aspect Warper). What waits for one
    condition of the whole ability is done together (Dust Animus)."""
    waits = [
        one
        for one in parts
        if getattr(one[1], "conditional", False)
        and _EFFECTS_OWN in getattr(one[1], "gates", ())
        and not _arms(one[1])
    ]
    if len(waits) <= 1:
        return parts
    best = max(waits, key=lambda one: one[0])
    return [one for one in parts if one is best or one not in waits]


def _happens(
    parts: list[tuple[float, Any]], board: Board, kinds: frozenset[str] | None
) -> float:
    """The parts of one use added, its weighed outcomes each at its chance."""
    weighed = _weighed_by_use(parts, kinds)
    # what says no instruction (a rule's own link, a token maker's) is never added
    said = all(getattr(link, "instruction", "") for _got, link in parts)
    together = _add if said else max
    if not any(weighed.values()):
        return together([got for got, _link in parts])
    return combine(
        [(got, _Outcomes(weighed[id(link)])) for got, link in parts],
        value=_asked((o for outcomes in weighed.values() for o in outcomes), board),
        together=together,
        reads_its_share=_reads_its_share,
        opponents=board.opponents,
    )


def _arms(link: object) -> frozenset[tuple[object, str]]:
    """The exclusive outcomes a link sits in: each group's arm."""
    return frozenset((one.group, one.arm) for one in getattr(link, "branch", ()))


def one_each(
    parts: list[tuple[float, Any]], _board: Board | None = None
) -> list[tuple[float, Any]]:
    """``parts`` with the instructions that act on one object (``acts_on``: "Target
    creature gets -2/-2. It gets an additional -1/-1") counted once, the better one: a
    creature dies, moves or is tapped once. The arms of an outcome are apart, each at
    its own chance; one instruction of no outcome beside them is the better of the
    two."""
    by: dict[object, dict[object, tuple[float, Any]]] = {}
    for got, link in parts:
        thing = getattr(link, "acts_on", "") or getattr(link, "instruction", "")
        mine = by.setdefault(thing, {})
        arms = _arms(link)
        if arms not in mine or got > mine[arms][0]:
            mine[arms] = (got, link)
    out: list[tuple[float, Any]] = []
    for mine in by.values():
        plain = mine.pop(frozenset(), None)
        rest = list(mine.values())
        if plain is not None and plain[0] >= _add([got for got, _link in rest]):
            rest = [plain]
        out += rest
    return out


def taken_beside(card: dict, side: Side) -> Beside:
    """What each instruction of one use takes beside the others, on ``side``'s
    creatures: never more than are there. One creature taken twice is taken once
    (:func:`one_each`). A second target needs a second creature: of several targets
    the best stands whole, and each further one is read with the creatures the ones
    before it take gone (``Board.taken``: Conduct Electricity). A sweep beside a
    sweep, or a target beside a sweep, both by damage or -N/-N: the creatures the two
    together kill and neither did alone (Glistening Deluge, Wildfire Howl). What is
    given up, as a cost or for certain on your side, and what the removal beside it
    could be aimed at are two readings, the better one: a price is one price (Grist, the
    Hunger Tide; Necrotic Sliver). A sweep of "each other" creature beside its target,
    or of another part of the combat (Fight to the Death), is added whole; but against
    ONE opponent a combat has their blockers or their blocked attackers, never both (CR
    506.2, 509.1): the larger, on Brawl; limited, one opponent too, still adds them
    (HIGH). Every other pair that may take the same creatures, and "all others with the
    same name", whose share nobody counted, stay the better one: LOW."""

    def read(link: DeathLink, on: Board) -> float:
        return card_per_use(card, link, on, side)

    def taken(parts: list[tuple[float, Any]], board: Board) -> list[tuple[float, Any]]:
        each = _apart_from(one_each(parts), lambda link: link.role == "cost")
        if side == "yours":
            each = _apart_from(each, lambda link: link.whose == "yours")
        aimed = sorted(
            (one for one in each if one[1].reach != "all"), key=lambda one: -one[0]
        )
        out: list[tuple[float, Any]] = []
        took: dict[str, int] = {}
        for got, link in aimed:
            # a token's own line ("when this token dies") finds a later board
            gone = took.get(link.delivery, 0)
            if gone and got and link.creature:
                whole = read(link, board)
                left = read(link, replace(board, taken=gone))
                out.append((got * left / whole if whole else 0.0, link))
            else:
                out.append((got, link))
            if link.creature and not _arms(link):
                took[link.delivery] = gone + max(1, link.targets)
        for got, link in each:
            if link.reach == "all" and got:  # (one of their creatures takes none here)
                out = _with_a_sweep(out, (got, link), board)
        return out

    return taken


def _apart_from(
    parts: list[tuple[float, Any]], price: Callable[[Any], bool]
) -> list[tuple[float, Any]]:
    """``parts`` that are a ``price``, or the others: the group that takes more."""
    given = [one for one in parts if price(one[1])]
    others = [one for one in parts if not price(one[1])]
    if not (given and others):
        return parts
    more = _add([got for got, _ in given]) > _add([got for got, _ in others])
    return given if more else others


def _with_a_sweep(
    had: list[tuple[float, Any]], sweep: tuple[float, Any], board: Board
) -> list[tuple[float, Any]]:
    """``had`` (what the instructions before it take) with a sweep of the same use
    (:func:`taken_beside`)."""
    from mtg_utils._analysis.links import having

    got, link = sweep
    out = list(had)
    same: list[int] = []
    for at, (was, first) in enumerate(had):
        if _apart(first, link):
            continue
        if _across_a_combat(first, link):
            if board.opponents == 1 and not having.counted_on(board):
                same.append(at)
            continue
        if not _whittles(first, link):
            same.append(at)
            continue
        dies = _big_enough(link, board)
        both = replace(link, amount=(first.amount or 0) + (link.amount or 0))
        if first.reach == "all":
            # the second takes of its own kind what the first left there
            more = _big_enough(both, board) - _big_enough(first, board)
            got *= max(0.0, more) / dies if dies else 0.0
            continue
        # one creature the sweep alone leaves alive, and the target's own damage kills
        player = (("theirs", 1),)
        alone = board.timed_takes(player, _big_enough(first, board), 1)
        left = max(0.0, _big_enough(both, board) - dies)
        finds = board.timed_takes(player, left, 1)
        out[at] = (was * finds / alone if alone else 0.0, first)
    if got >= _add([had[at][0] for at in same]):
        for at in same:
            out[at] = (0.0, had[at][1])
    else:
        got = 0.0
    return [*out, (got, link)]


def _apart(first: DeathLink, sweep: DeathLink) -> bool:
    """Whether a sweep's creatures are none of those ``first`` takes: "each other
    creature" than the target, another kind of permanent, another arm of an outcome."""
    others = DISTINCT_FROM_PREDICATE in sweep.narrowed
    if others and SAME_NAME_PREDICATE not in sweep.narrowed and first.reach != "all":
        return True
    if _arms(first) or _arms(sweep) or not (first.creature and sweep.creature):
        return True
    return first.reach == "all" and _none_in_both(first.narrowed, sweep.narrowed)


def _across_a_combat(first: DeathLink, sweep: DeathLink) -> bool:
    """Whether one of two links takes blocking creatures and the other attacking or
    blocked ones: no creature is both."""
    fighting = [set(link.narrowed) & _SIDES_OF_COMBAT for link in (first, sweep)]
    return all(fighting) and (_BLOCKS in fighting[0]) != (_BLOCKS in fighting[1])


#: A narrowing and the one that names all the others.
_HAS, _HAS_NOT = "HasSupertype:", "NotSupertype:"
#: The bounds of a mana value, "3 or less" and "4 or greater".
_AT_MOST, _AT_LEAST = "Cmc:LE:", "Cmc:GE:"


def _none_in_both(one: Sequence[str], other: Sequence[str]) -> bool:
    """Whether no creature answers both narrowings: "all legendary creatures" and "all
    nonlegendary creatures" (Invasion of Fiora), "mana value 3 or less" and "4 or
    greater" (Austere Command)."""

    def said(narrowed: Sequence[str], kind: str) -> set[str]:
        return {t.removeprefix(kind) for t in narrowed if t.startswith(kind)}

    def against(low: Sequence[str], high: Sequence[str]) -> bool:
        most, least = said(low, _AT_MOST), said(high, _AT_LEAST)
        counted = all(n.isdigit() for n in most | least)
        under = counted and any(int(n) < int(m) for n in most for m in least)
        return under or bool(said(low, _HAS) & said(high, _HAS_NOT))

    return against(one, other) or against(other, one)


#: A blocking creature's narrowing, and those of the combat it is in.
_BLOCKS = "Blocking"
_SIDES_OF_COMBAT: frozenset[str] = frozenset({_BLOCKS, "Attacking", "BlockStatus"})


def _whittles(first: DeathLink, sweep: DeathLink) -> bool:
    """Whether the two lower one toughness together: damage or -N/-N by both, each by a
    printed number as the ability resolves, the first one on every creature the sweep
    is on."""
    return all(
        link.route in ("damage", "shrink")
        and link.amount
        and not (link.amount_x or link.counted_amount)
        and link.delivery != "delayed"
        for link in (first, sweep)
    ) and not (
        (first.reach == "all" and first.narrowed)
        or SAME_NAME_PREDICATE in sweep.narrowed
    )


def outcomes_weighed[L](
    scored: list[tuple[float, L]],
    board: Board,
    kinds: frozenset[str] | None = None,
    beside: Beside | None = None,
    card: dict | None = None,
) -> list[tuple[float, L]]:
    """``scored`` with the links of each ability (:func:`_sum_keys`) that does several
    things in one use, or one of several outcomes of ``kinds``, taken together as one
    use of it (:func:`use_value`, ``beside`` its reading of what they share, ``card``
    for the modes one use may take): its
    instructions added, the arms of one group added, each at its chance. An ability
    of one instruction is left as it is, its best link taken by
    :func:`sum_by_ability`."""

    def several(items: Sequence[tuple[float, L]]) -> bool:
        read = {getattr(link, "instruction", "") for _got, link in items}
        return len(read) > 1 or any(weighed_outcomes(lk, kinds) for _got, lk in items)

    if not several(scored):
        return scored
    by_key: dict[tuple[str, str], list[tuple[float, L]]] = {}
    for one, key in zip(scored, _sum_keys(scored), strict=True):
        by_key.setdefault(key, []).append(one)
    out: list[tuple[float, L]] = []
    for items in by_key.values():
        if not several(items):
            out.extend(items)
            continue
        out.append((use_value(items, board, kinds, beside, card), items[0][1]))
    return out


def _upgrades_read(
    card: dict, scored: list[tuple[float, DeathLink]], board: Board, side: Side
) -> list[tuple[float, DeathLink]]:
    """``scored`` (the card's links on ``side``, each its worth) with each
    "instead" on a repeating ability read by G57 (:func:`upgrade_worths`) and a
    one-shot's held to its plain arm (:func:`floored_upgrades`), on
    ``side`` as :func:`card_link_impact` reads a link there. On the ``"any"``
    side a link read by each share (:func:`_each_share`) keeps the weighing's
    reading: its worth is two sides' and their caps, not one reading."""
    if side == "any" and any(
        (link.active_player and link.turns == "each") or _each_side(link)
        for _got, link in scored
    ):
        return scored

    def full(link: DeathLink) -> float:
        return card_link_impact(
            card, link, board, side, yours_to_pick=_your_pick(card, link, side)
        )

    def readings(link: DeathLink) -> tuple[float, float | None]:
        return once_and_again(
            card, link, board, side, yours_to_pick=_your_pick(card, link, side)
        )

    return floored_upgrades(upgrade_worths(scored, full, readings), board)


def _chooser_unread(scored: Sequence[tuple[float, Any]]) -> set[object]:
    """The coin flips among ``scored``'s outcomes whose arms take creatures
    of different sides (one arm only an opponent's, another any): "You choose
    target creature an opponent controls, and that opponent chooses target
    creature. Flip a coin. If you win the flip, destroy the creature you
    chose. If you lose the flip, destroy the creature your opponent chose"
    (Mogg Assassin). The record holds no chooser of the targets the arms name
    (phase's ``target_chooser``, unread), so the arm another player aims
    would read as the controller's aim at an opponent's creature: held, its
    arms not added, the ability's best link taken, each at its half, until
    the record reads who chooses."""
    sides: dict[object, dict[str, set[str]]] = {}
    for _got, link in scored:
        whose = getattr(link, "whose", "")
        for one in getattr(link, "branch", ()):
            if one.kind == "flip" and whose != "self":
                sides.setdefault(one.group, {}).setdefault(one.arm, set()).add(whose)
    return {
        group
        for group, arms in sides.items()
        if len({frozenset(found) for found in arms.values()}) > 1
    }


class _Outcomes(NamedTuple):
    """What ``outcomes.combine`` reads of a link: its outcomes."""

    branch: tuple[Branch, ...]


def _reads_its_share(_link: _Outcomes) -> bool:
    """A link's worth already carries its arm's chance (:func:`_chance`, read
    by every reading of a use: the rows' too; the mana number's own), so its
    arm is taken as it is, never weighed twice."""
    return True


def _side_value(
    card: dict, link: DeathLink, board: Board, side: Side, *, blinks: bool
) -> float:
    """:func:`card_link_impact` of a counted link on the side it is read on
    for ``side`` (:func:`read_side`; 0 where it takes nothing counted)."""
    read = read_side(link, side, blinks=blinks)
    if read is None:
        return 0.0
    return card_link_impact(
        card, link, board, read, yours_to_pick=_your_pick(card, link, read)
    )


def _each_share(
    card: dict,
    board: Board,
    links: list[DeathLink],
    mine: list[DeathLink],
    *,
    blinks: bool = False,
) -> list[tuple[float, DeathLink]]:
    """The ``"any"`` side's value of each of ``card``'s ``links`` (built on
    another player's share), beside the same links built on the
    controller's (``mine``, position for position: one walk builds both).
    The owner's ruling G59 of 2026-12-04: "A page that watches ANY creature
    dying reads each player's share on its own, and adds them" — the
    controller's share read as the controller's own option plus every other
    player's share read as theirs. Where :func:`_read_by_share` says so, the
    value is your side's as the ``"yours"`` number reads it (your pick,
    ``picks``) plus the opponents' as the ``"theirs"`` number reads
    it, each no more than the creatures its side ever has (:func:`_ever`).
    Every other link reads as before, on another player's share: a sweep the
    shares build alike, and one that takes one creature from whichever side
    (Aether Barrier's "that player", Slow Motion's enchanted creature's
    controller), where adding the two sides would count that one creature
    twice and no ruling weighs one take by side."""
    out: list[tuple[float, DeathLink]] = []
    for link, own in zip(links, mine, strict=True):
        if not _read_by_share(link, own):
            read = read_side(link, "any", blinks=blinks)
            out.append((card_link_impact(card, link, board, read or "any"), link))
            continue
        yours = _side_value(card, own, board, "yours", blinks=blinks)
        theirs = _side_value(card, link, board, "theirs", blinks=blinks)
        got = min(yours, _ever(card, board, "yours")) + min(
            theirs, _ever(card, board, "theirs")
        )
        out.append((got, link))
    return out


def _read_by_share(link: DeathLink, own: DeathLink) -> bool:
    """Whether the ``"any"`` side reads ``link`` (built on another player's
    share; ``own``, the same link built on the controller's) as each share on
    its own (:func:`_each_share`): where one use takes from each side on its
    own (:func:`_each_side`) and the two shares build the link apart (a
    decider who may be the controller, ``terms.resolved``: Possessed Portal's
    "each player sacrifices a permanent of their choice unless they discard a
    card"), and where each use takes from one player, the active player, on
    every player's turn (``DeathLink.active_player`` on ``turns`` ``"each"``:
    "At the beginning of each player's upkeep, that player sacrifices a
    permanent of their choice" — Smokestack; CR 102.1: "The active player is
    the player whose turn it is."), so your turns give your share and each
    opponent's turns theirs (the ``"yours"`` and ``"theirs"`` numbers count
    the uses on those turns, :func:`_turns`)."""
    return (own != link and _each_side(link)) or (
        link.active_player and link.turns == "each"
    )


def _your_pick(card: dict, link: DeathLink, side: Side) -> bool | None:
    """:func:`per_use`'s ``yours_to_pick`` for one of ``card``'s links on
    ``side``: ``False`` on your side where the player who sacrifices is named
    only as the controller of the permanent the card's Aura is attached to,
    and the record holds no enchant restriction to say whose that is
    (``deaths.sacrificer_unread``: Strangling Grasp), so the pick is not read
    as yours; ``None`` (``side``'s own reading) otherwise."""
    if side == "yours" and pk.victims(link) and sacrificer_unread(card, link):
        return False
    return None


def sum_by_ability(scored: list[tuple[float, Any]], event_rate: float = 1.0) -> float:
    """The values of a card's links (each with its ``ability``:
    ``deaths.ability_key``) added over separate abilities, the best within
    each (what one use of it does by several instructions is added before this,
    :func:`outcomes_weighed`: the best is among its uses), and the best face: a
    card's faces are one in play at a time (Dan's decision, 2026-11-30). A use of
    the card from the hand (``hand:`` keys) and a trigger on an event the board has
    no rate for are each the alternative to the rest: the better of the best such
    link and the rest's sum. An ability that works only from the graveyard
    (``graveyard:`` keys) is used after the card's stay, so it is added to
    the rest, the better of the stay and an ability that ends it. On a face
    with a main effect of its own, such a trigger
    counts once at the share of games its event comes (with no rate, the
    stated ``event_rate``) and never more than that main effect (Kozilek's
    Return's graveyard trigger, Ugin's Binding's: the coordinator's call,
    2026-12-01); a face that has only the trigger keeps its value. One that goes off
    from the same permanent (:func:`comes_beside`), or that the log counted, is another
    of its abilities: added, at that share or at its count."""
    return best_by_ability(
        scored,
        event_rate,
        zero=0.0,
        plus=_plus,
        total=sum,
        times=_times,
        worth=_itself,
        floor=True,
    )


def _plus(a: float, b: float) -> float:
    return a + b


def _times(a: float, by: float) -> float:
    return a * by


def _itself(a: float) -> float:
    return a


def _first_best[V](values: Iterable[V], worth: Callable[[V], float]) -> V | None:
    """The first of ``values`` with the greatest ``worth`` (``max``'s own
    rule on ties), ``None`` for none."""
    found: list[V] = []
    for value in values:
        if not found:
            found.append(value)
        elif worth(value) > worth(found[0]):
            found[0] = value
    return found[0] if found else None


def _better[V](first: V, second: V, worth: Callable[[V], float]) -> V:
    """``max(first, second)`` by ``worth``: ``second`` only where it is
    worth more."""
    return second if worth(second) > worth(first) else first


def _sum_keys(scored: Sequence[tuple[Any, Any]]) -> list[tuple[str, str]]:
    """The face and the key each link of ``scored`` is summed under (:func:`sum_key`;
    the lines the log counted apart, ``shares.sum_keys``)."""
    from mtg_utils._analysis.links import shares

    return shares.sum_keys(scored, sum_key)


def best_by_ability[V](
    scored: Sequence[tuple[V, Any]],
    event_rate: float,
    *,
    zero: V,
    plus: Callable[[V, V], V],
    total: Callable[[Iterable[V]], V],
    times: Callable[[V, float], V],
    worth: Callable[[V], float],
    floor: bool,
    losses_stay: bool = False,
    even: Callable[[V], bool] | None = None,
) -> V:
    """:func:`sum_by_ability`'s rule over values of any kind: two added
    with ``plus``, many with ``total`` (for floats Python's ``sum``, whose
    compensated rounding the scalar numbers have always read), scaled with
    ``times``, compared by ``worth`` (the scalar a
    choice among alternatives is made by). ``floor``: an ability, a use from
    the hand, a trigger with no rate and an ability that ends the card are
    each worth no less than ``zero`` (the scalar numbers' reading); without
    it a value is taken as it is, below zero too, an alternative the card
    does not have is no alternative, and a trigger with no rate whose value
    is below zero is added to the face as a drawback, never weighed as an
    alternative (the life number's: a drawback is worth less than
    nothing).

    An ability that ends the card is the alternative to what repeats over its stay
    alone: what has already gone off then, or goes off with it, is added beside
    (:func:`beside_its_end`), and so is what the log counted. Two faces each with a
    counted line both happened: they add. ``losses_stay`` (the life number's, with no
    floor): a choice's loss is the price of what another number counts, no worse arm to
    pass over, so a choice reads its best gain and its heaviest loss. ``even``: whether
    a value worth nothing is two sides' that cancel, which stands where the card has
    nothing else ("you and that player each gain that much life" — Angel of Destiny)."""
    from mtg_utils._analysis.links.shares import counted_line

    faces: dict[str, dict[str, V]] = {}
    lost: dict[tuple[str, str], V] = {}
    apart: dict[tuple[str, str], bool] = {}
    beside: dict[tuple[str, str], bool] = {}
    keys = _sum_keys(scored)
    counted: set[str] = set()  # the faces a count of their own is read on
    for (got, link), (face, ability) in zip(scored, keys, strict=True):
        held = bool(counted_line(link))
        stands = held or beside_its_end(link)
        apart[face, ability] = apart.get((face, ability), True) and stands
        if held:
            counted.add(face)
        beside[face, ability] = comes_beside(link)
        mine = faces.setdefault(face, {})
        if losses_stay and worth(got) < 0:
            was = lost.get((face, ability))
            lost[face, ability] = got if was is None or worth(got) < worth(was) else was
            continue
        if ability in mine:
            mine[ability] = _better(mine[ability], got, worth)
        else:
            mine[ability] = _better(zero, got, worth) if floor else got

    for (face, ability), loss in lost.items():
        mine = faces[face]
        mine[ability] = plus(mine[ability], loss) if ability in mine else loss

    def best(values: Iterable[V]) -> V | None:
        found = _first_best(values, worth)
        return zero if found is None and floor else found

    def chosen(first: V, second: V) -> V:
        if losses_stay and worth(first) * worth(second) < 0:
            return plus(first, second)
        if losses_stay and worth(first) < 0 and worth(second) < 0:
            return first if worth(first) < worth(second) else second
        return _better(first, second, worth)

    def face_value(face: str, values: dict[str, V]) -> V:
        alone = ("hand:", "alt:", "graveyard:")
        cast = total(
            v
            for key, v in values.items()
            if not key.startswith(alone) and key != "ends"
        )
        # an ability that ends the card (sacrifice it, exile it) ends the
        # stay the others repeat over: the better of the two, not their sum
        # (Festering Evil's sacrifice and its upkeep trigger); an ability that
        # works only from the graveyard comes after the stay, however it
        # ended: added (Soul of Innistrad)
        if "ends" in values:
            stay = {
                key: v
                for key, v in values.items()
                if not key.startswith(alone) and key != "ends"
            }
            repeats = [v for key, v in stay.items() if not apart[face, key]]
            ends = values["ends"]
            cast = plus(
                total(v for key, v in stay.items() if apart[face, key]),
                chosen(total(repeats), ends) if repeats else ends,
            )
        elif floor:
            cast = _better(cast, zero, worth)
        cast = plus(
            cast, total(v for key, v in values.items() if key.startswith("graveyard:"))
        )
        hand = best(v for key, v in values.items() if key.startswith("hand:"))
        alts = [
            v
            for key, v in values.items()
            if key.startswith("alt:") and not beside[face, key]
        ]
        # what an Aura does to its own creature on an event nobody counts comes beside
        # the card's main effect, in the stated share of games the event comes
        more = [
            v
            for key, v in values.items()
            if key.startswith("alt:") and beside[face, key]
        ]
        if not floor:
            # with no floor, a trigger with no rate whose value is below zero
            # is a drawback the card brings with its main effect, no
            # alternative to it: added, at the share of games its event
            # comes where the face has a main effect of its own (City of
            # Brass; Illusions of Grandeur's leave loss)
            drawbacks = [v for v in (*alts, *more) if worth(v) < 0]
            alts = [v for v in alts if worth(v) >= 0]
            more = [v for v in more if worth(v) >= 0]
            if drawbacks:
                lost = total(drawbacks)
                cast = plus(cast, times(lost, event_rate) if worth(cast) > 0 else lost)
        for v in more:
            cast = plus(cast, times(v, event_rate) if worth(cast) > 0 else v)
        alt = best(alts)
        if alt is not None and worth(cast) > 0:
            scaled = times(alt, event_rate)
            alt = cast if worth(cast) < worth(scaled) else scaled
        if losses_stay and alt is not None and worth(cast) < 0 < worth(alt):
            cast, alt = plus(cast, alt), None
        for other in (hand, alt):
            if other is None:
                continue
            cancels = even is not None and cast == zero and even(other)
            cast = other if cancels else _better(cast, other, worth)
        return cast

    worths = {face: face_value(face, values) for face, values in faces.items()}
    if len(counted) > 1:
        both = total(worths.pop(face) for face in list(worths) if face in counted)
        found = best([both, *worths.values()])
    else:
        found = best(worths.values())
    return zero if found is None else found


def rated_by_its_stay[P](link: P) -> P:
    """A link of a trigger on the card's own leaving with no word that the board has no
    rate for the event: each number that reads its own stay for it
    (``life_impact.as_it_ends``) counts it, so it is added to the card's other
    abilities (Sewer-veillance Cam's "enters or leaves" does both)."""
    if not getattr(link, "own_death", False):
        return link
    words = tuple(w for w in getattr(link, "unpriced", ()) if w != "the event leaves")
    return replace(link, unpriced=words)  # ty: ignore[invalid-argument-type]


def beside_its_end(link: object) -> bool:
    """Whether what ``link`` does stands beside an ability that ends the card: the
    card's own entering has resolved by then (Futurist Forge), its own leaving comes
    with the end (Yavimaya Elder), and a token it made is a permanent of its own
    (Tough Cookie's Food; HIGH where the card makes one a turn)."""
    delivery = str(getattr(link, "delivery", ""))
    return (
        bool(getattr(link, "own_death", False))
        or delivery.startswith("granted:token:")
        or (delivery == "triggered:enters" and not getattr(link, "repeatable", False))
    )


def comes_beside(link: object) -> bool:
    """Whether a trigger on an event the board has no rate for takes another creature
    than the card's other lines do, and so is added to them at that event's stated
    share: an Aura's on the creature it is on ("When enchanted creature is dealt damage,
    destroy it" under an edict as it enters). Any other stays no addend."""
    delivery = str(getattr(link, "delivery", ""))
    return bool(getattr(link, "on_host", False)) and delivery.startswith("triggered:")


def adds_to_a_tap(link: object) -> bool:
    """Whether a trigger adds mana as a permanent is tapped for mana: that tap has given
    its own by then (CR 106.12a), whichever line of the card made the permanent, so the
    mana comes on top of it and is nobody's alternative (Roxanne's, on the token she
    makes)."""
    delivery = str(getattr(link, "delivery", ""))
    return delivery == "triggered:tapsformana" and getattr(link, "kind", "") == "mana"


def sum_key(link: object) -> tuple[str, str]:
    """A link's face and the key :func:`sum_by_ability` adds over: its
    ability (``deaths.ability_key``), save where two abilities share what a
    use takes. A trigger on an event the board has no rate for is the
    card's alternative (``alt:``); links that take the one creature an Aura
    or Equipment is on take it once (``host``: Crown of Suspicion); the
    card's own uses that cost mana or its tap (CR 107.5; an attack trigger
    taps it too, CR 508.1f) share your mana and its tap each turn, so they
    are alternatives (``use``: Scourge of Kher Ridges' two, Cabal
    Patriarch's; stated: each assumes the same share of your mana). A line handed to
    another permanent that waits for either of two events is two abilities (CR 603.2:
    each event sets it off): one key an event."""
    face, _, ability = (getattr(link, "ability", "") or "|").partition("|")
    waits = _unrated_trigger(link) and not adds_to_a_tap(link)
    if waits and not ability.startswith("chapter:"):
        # a trigger on an event the board has no rate for (Kozilek's Return's
        # "Whenever you cast an Eldrazi creature spell with mana value 7 or
        # greater"): the card's alternative best link, not added to its main
        # effect
        return face, f"alt:{ability}"
    if getattr(link, "on_host", False) and getattr(link, "reach", "") == "one":
        return face, "host"
    delivery = str(getattr(link, "via", "") or getattr(link, "delivery", ""))
    if getattr(link, "chained", ""):
        # it takes a creature with a counter the card's own ability placed: it
        # shares that placement's key (``deaths._chained_to_placements``), the
        # counter one use of both (Banewhip Punisher)
        return face, ability
    if ability == "tap" or (
        delivery.startswith("activated")
        and getattr(link, "mana", None)
        and ability not in ("loyalty", "ends")
        and not ability.startswith(("hand:", "graveyard:"))
    ):
        return face, "use"
    event = getattr(link, "given_event", None)
    if event is not None and ability.isdigit():
        return face, f"{ability}:{event.row}"
    return face, ability


#: The conservative rule's words for a trigger whose event or watched object
#: the board has no rate for (``deaths._event_blockers``).
_UNRATED_EVENT_WORDS: tuple[str, ...] = (
    "the event ",
    "the delayed event ",
    "the step ",
    "a watched object",
    "a combatant",
    "an enchanted or equipped object",
)


def _unrated_trigger(link: object) -> bool:
    """Whether a link is a trigger on an event the board has no rate for."""
    delivery = str(getattr(link, "delivery", ""))
    if delivery == "triggered:cast_spell" and getattr(link, "own_moment", False):
        # "When you cast this spell": it goes off on every cast of the card, so it
        # is an ability like an enters trigger, added to the card's others. The same
        # two facts are true of heroic ("Whenever you cast a spell that targets
        # this creature"), which does NOT go off on every cast of the card: no
        # figure moves by it today (no such card has a second link in the same
        # family); the fact that tells them apart is the backlog's heroic entry's
        # (``deaths._targets_the_card``)
        return False
    words = (
        *getattr(link, "unpriced", ()),
        # a token maker's, which its use rate does not read
        *getattr(link, "uncounted_event", ()),
    )
    return delivery.startswith("triggered") and any(
        word.startswith(_UNRATED_EVENT_WORDS) for word in words
    )


#: The conservative rule's words that say the board has no measured rate for
#: how often a use comes, whatever else holds it back: a trigger on an event,
#: a step or a watched object the board has no rate for
#: (:data:`_UNRATED_EVENT_WORDS`, the card-draw number's plan E35 R6 and its
#: watched object), an ability on another permanent or a token, a delayed
#: trigger, a delivery with no rate (``deaths.delivery_blockers``).
_NO_RATE_WORDS: tuple[str, ...] = (
    *_UNRATED_EVENT_WORDS,
    "an ability on another permanent",
    "a delayed trigger",
    "the delivery ",
    "no measured rate",
)

#: The conservative rule's words for a condition the ability states
#: (``deaths._link_blockers``, ``_condition_blockers``, ``_with_unread``).
_CONDITION_WORDS: frozenset[str] = frozenset(
    {"a condition", "the text states a condition"}
)


def repeat_rated(
    delivery: str,
    unpriced: tuple[str, ...],
    *,
    use_kind: str = "",
    loyalty: bool = False,
    event_rated: bool = False,
) -> bool:
    """Whether a use the conservative rule holds back has a rate of its own
    on the board, so it has a reading repeating (the owner's ruling of
    2026-12-02, "counting once is a ceiling"): the rate its delivery has
    when nothing holds it back, measured or by the rules — a step trigger
    each of its turns (CR 500.1: each phase "takes place every turn"), a
    loyalty ability one a turn (CR 606.3), an activated ability the measured
    use-rate table at its cost (``use_kind``, E28), a trigger on the card's
    own attack (E20) or on an event with a measured rate (``event_rated``:
    its own combat, a land of yours, a creature of yours leaving, a rate the
    rules give, your own cast). None where a word of ``unpriced`` says the
    board has no rate for it (:data:`_NO_RATE_WORDS`), and none for a
    trigger the board reads only at the stated ``Board.event_rate``, an
    activated ability read at a stated share of your mana (an X, a land's
    {T}-only ability), or a static."""
    if any(word.startswith(_NO_RATE_WORDS) for word in unpriced):
        return False
    if loyalty or delivery == "loyalty":
        return True
    if delivery in ("activated", "granted:activated"):
        return bool(use_kind)
    if delivery in ("triggered:phase", "triggered:attacks"):
        return True
    return delivery.startswith("triggered") and event_rated


def _held_at_its_rate(unpriced: tuple[str, ...], *, conditional: bool) -> bool:
    """Whether a held-back use's repeat reading takes the one condition value
    (``Board.conditional``): a condition is among the conservative rule's
    reasons (:data:`_CONDITION_WORDS`) or gates the link. The owner's ruling
    of 2026-12-02: the repeat reading is at its own rate "times the condition
    value where a condition is among the reasons"."""
    return conditional or bool(_CONDITION_WORDS & set(unpriced))


def repeat_reading[L: (DeathLink, ManaLink, DrawLink, BodyLink, LifeLink)](
    link: L,
    held: tuple[str, ...],
    *,
    use_kind: str = "",
    loyalty: bool = False,
    event_rated: bool = False,
    stated: bool = False,
) -> L | None:
    """``link``, held back by the conservative rule's words ``held``, read
    repeating at its own rate (the owner's ruling of 2026-12-02, "counting
    once is a ceiling"): its words dropped, its condition kept or added
    (:func:`_held_at_its_rate`); ``None`` where nothing holds it back or its
    delivery has no rate on the board (:func:`repeat_rated`). The one
    reading every number's ``_at_its_rate`` takes, each with its own guards
    on where its uses still count once. ``stated``: every delivery has a
    rate, the stated one where the board measures none (the token count's:
    the owner's decision of 2026-12-08 keeps its stated event rate for a
    repeating maker on an event the board has no rate for, and builds no
    count-once reason beyond a condition, so a held repeating maker's
    repeating reading is the condition value times it: ``body_worth``, which
    reads one firing instead where no file counts the condition, the owner's
    decision 220)."""
    if not (link.repeatable and held):
        return None
    delivery = getattr(link, "via", "") or link.delivery
    if not stated and not repeat_rated(
        delivery, held, use_kind=use_kind, loyalty=loyalty, event_rated=event_rated
    ):
        return None
    return replace(
        link,
        unpriced=(),
        conditional=_held_at_its_rate(held, conditional=link.conditional),
    )


def count_once_ceiling[R](once: R, again: R | None, used: Callable[[R], float]) -> R:
    """The reading a held-back link takes (the owner's ruling of 2026-12-02,
    "counting once is a ceiling"): the repeat reading ``again``
    (:func:`repeat_reading`) where it has FEWER expected uses than ``once``
    (``used``: a reading's uses over a game, times its chance of happening),
    else ``once``. The ceiling bounds the uses, never a signed worth: a use
    that loses cards (a whole hand given up for a counted amount — Narset,
    Jeskai Waymaster; Vaultguard Trooper; Duplicity) takes no more uses
    because its worth is more negative, and the links of one ability, whose
    uses are the ability's, take the same reading. The card-draw number's
    ceiling goes through it. The removal and mana numbers still take the
    smaller value (:func:`card_link_impact`, ``mana_impact.link_mana``):
    a use's worth differs between their two readings (a timed kill against
    the board of the turns it repeats on; mana made early worth more), so
    fewer uses would raise 152 removal and 2 mana cards (backlog)."""
    if again is None or not used(again) < used(once):
        return once
    return again


def _at_its_rate(link: DeathLink, board: Board) -> DeathLink | None:
    """``link`` read repeating at its own rate (:func:`repeat_reading`), or
    ``None`` where there is no such reading or another test still holds it
    back (a counted amount, a narrowing the board does not read)."""
    read = repeat_reading(
        link,
        link.unpriced,
        use_kind=link.use_kind,
        loyalty=link.loyalty is not None,
        # its own combat, a land of yours, a creature of yours leaving
        event_rated=bool(link.combat or link.landfall or link.rate_event),
    )
    return read if read is not None and _repeats(read, board) else None


def _ever(card: dict, board: Board, side: Side) -> float:
    """The creatures on ``side`` that are ever there over the turns the card
    is out: there at the start and arriving since (:func:`link_impact`'s cap,
    for a card's links added up), the card itself among yours. Kept per card
    (:func:`card_value`)."""
    return card_value(
        card, ("_ever", board, side), lambda: _ever_read(card, board, side)
    )


def _ever_read(card: dict, board: Board, side: Side) -> float:
    sides = ("theirs", "yours") if side == "any" else (side,)
    left = turns_out(printed_value(card), board, stays_as(card))
    arriving = sum(board.players(one) for one in sides) * board.arrivals * left
    return sum(board.creatures_on(one) for one in sides) + arriving
