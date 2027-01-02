"""HOW OFTEN A CONDITION HOLDS, at its counted chance by own turn, the one read every
family asks. What a condition asks is named by ``holds``; :func:`when` is the chance of
each of its keys: what died this turn (``board_counts.json``, by when it is looked at),
a CLASS's level (``class_levels.json``: a level is bought, one at a time, as a sorcery,
CR 717.2a), what a turn brings (``turn_events``), a kind of permanent of yours
(``having``), whose turn it is, max speed (``max_speed.json``), an enduring story.

A :class:`Gate` is a fact read off the tree (:func:`unit_gates`); :func:`when` is its
chance on each own turn of a card that is out; :func:`gained` the turns a Class becomes
that level, once a copy. Limited's counts, carried elsewhere.

MANA ASKED BESIDE THE CAST is a gate too ("when this enters, you may pay {2}. When you
do ...": :data:`BESIDE`, :func:`paid_beside`): it holds on the arrivals that have the
mana of both (:func:`beside_share`). LOW for a card its player holds for that turn."""

from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass, fields, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links import (
    fed,
    growing,
    having,
    holds,
    how_many,
    rare_conditions,
    terms,
    turn_events,
)
from mtg_utils._analysis.links.choices import counters_or_body
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.boosts import named_object
from mtg_utils._card_ir.crosswalk.reads import (
    asks_a_decline,
    cost_mana_asked,
    cost_mana_value,
    effect_wrapper_field,
    filter_controller,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    gating_wrappers,
    is_self_enters_trigger,
    iter_cost_leaves,
    iter_typed_nodes,
    linked_exile_uses,
    list_field,
    restricting_conditions,
    since_your_last_turn,
    waits_on_the_named_death,
)
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.card_classify import _MANA_LETTER

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from mtg_utils._analysis.links.impact import Board, Stays
    from mtg_utils._analysis.links.outcomes import Branch
    from mtg_utils._card_ir.crosswalk import ConceptTree
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

    type When = Callable[[int], float]
    type Profile = tuple[tuple[int, float], ...]
    #: Each thing a line waits for, with its chance by own turn.
    type Asked = Sequence[tuple[Gate, When]]

#: The kind of a gate on a Class's level, and the condition's own leaf.
LEVEL, LEVEL_LEAF = holds.LEVEL, holds.LEVEL_LEAF
DIED = (how_many.DIED, how_many.DIED_ANY)
#: When what died this turn is looked at: on your own turn; as the card is cast or
#: enters (its player picks the turn); on either turn of a round, for an ability that
#: may be used on any; at each player's end step; on both, for what stands on both.
OWN_TURN, AS_CAST, EITHER_TURN, EACH_TURN = "own", "cast", "either", "each"
BOTH = "both"
#: At the start of your own turn (an upkeep, a draw step: what stands there is what the
#: turn BEFORE left), in its combat, by its end.
AT_THE_START, IN_COMBAT, AT_THE_END = "start", "combat", "end"
_DUNGEONS = (holds.DUNGEON, holds.OWN_DUNGEON)
_VENTURES = frozenset({"VentureIntoDungeon"})
_INITIATIVE = frozenset({"TakeTheInitiative"})
_STEPS = {"Upkeep": AT_THE_START, "Draw": AT_THE_START, "End": AT_THE_END}
#: ... on the turns its own event was counted on, which its rate has kept to already.
ITS_EVENT = "the event's"
#: ... as the card itself dies, one of the creatures that died this turn.
AS_IT_DIES = "its death"
#: ... while the card lies in its graveyard, by the end of a turn of yours.
IN_ITS_GRAVE = "its graveyard"
#: ... as a creature is cast for its own mana: what else you do that turn, you do with
#: the mana left over (:func:`_beside_its_cast`).
WITH_ITS_CAST = "its own cast"
#: ... as a creature of yours leaves, on either player's turn.
AS_YOURS_LEAVES = "a creature of yours leaves"
_A_CONDITION = "a condition"
_SPELLS, _PLOT = f"{holds.EVENT}spells", "Plot"
#: The verb of a link whose card is one its player searched for.
_SEARCHED = "SearchLibrary"
#: The word of a condition over more turns than one ("if you haven't been dealt combat
#: damage since your last turn"): every figure of a condition is of one turn, so none
#: stands for it (ruling G795 (4)).
SINCE_YOUR_LAST = (
    "unsized: a condition on what came since your last turn, which no file holds"
)
A_NAMESAKE = "unsized: waits for a card with the name of another, which nobody counted"
A_CHOSEN_NAME = "unsized: waits for a chosen name, which nobody counted"
_EXPLOIT = ":exploited"


#: Turned face up: its player picks the turn, as the turn of a cast (CR 702.37e).
TURNED_UP = "triggered:turnfaceup"
#: The kind of a gate on mana a card's own arrival asks beside its cast; the conditions
#: phase gives what that payment buys ("If you do", "When you do").
BESIDE = "mana beside the cast"
PAID_THEN = frozenset({"EffectOutcome[OptionalEffectPerformed]", "WhenYouDo"})
#: The kinds of a gate on what its player may do as the line resolves: a forage; a card
#: of a creature type shown, or one chosen on the battlefield (a row of
#: ``ways_given.json``).
FORAGE, BEHELD = "a forage", "Behold:"
#: The kind of a gate on the death this turn of a creature of yours the same ability
#: pumps ("when that creature dies this turn": ``turn_counts.json``' ``pumped_dies``).
PUMPED_DIES = "the creature it pumps dies"
#: The kind of what a line that counts its own uses counts (:mod:`growing`): its first
#: use's number as ``least``, each later one's more as ``mana``.
GROWING = "its uses so far"
#: The kind of a gate on what the same line offered first and did not give ("If you
#: can't, create a Treasure token": :func:`missed`), and the conditions that ask it.
MISSED = "what the same line offered first did not come"
_IF_MISSED = frozenset(
    {"Not(ZoneChangedThisWay)", "Not(EffectOutcome[OptionalEffectPerformed])"}
)
#: The kind of a gate on what the ability asks that plays the card a hideaway set aside
#: (its verb): :func:`_played_later`.
PLAYED_LATER, _SET_ASIDE = "what plays the card set aside asks", "HideawayConceal"
#: The quick pass's row of such a price in a colour its card does not ask.
OTHER_COLOUR_ROW = "R2K.G9.e7"


#: What the one card a line shows off the top of a library is, before its kind
#: (:func:`on_top`); the instructions that show it; and the kind's tokens in the words
#: of ``draws``' arms.
ON_TOP = "on_top:"
_FROM_THE_TOP = frozenset({"Dig", "ExileTop", "RevealTop"})
_DECK_WORDS = {"Subtype": "kinds:", "Type": "types:"}
#: The key a spell half's own card (``faces``) holds its permanent half under.
OTHER_HALF = "other_half"
#: The key a creature is read with the Adventure it came from, cast before it, under.
SPELL_HALF = "spell_half"
#: The key a door of a Room holds the other one under (``faces.OtherDoor``).
OTHER_DOOR = "other_door"


@dataclass(frozen=True)
class Gate:
    """One thing a line waits for: its ``kind`` (a key of ``holds``), how many (or which
    level), the ``mana`` that level asks, and ``when`` it is looked at; the ``colours``
    a price beside the cast asks that the card's own cost does not; whether the card
    that asks is a creature of yours that is ``out``, and ``itself`` one of the kind (of
    a card NOT out, its other half: :func:`_its_other_half`, ``mana`` that half's own);
    the ``first`` link of the line, whose offer a :data:`MISSED` one waits to miss (of
    a player hit, the line's own removal and whether it is held for its size); the
    ``asker``, in whose sets' decks the card :data:`ON_TOP` is one of the kind;
    ``to_use``: without it the ability may not be used at all ("activate only if");
    ``own``: the share of its own turns the card's log shows it met on, for a board that
    reads own counts (:func:`_of_its_holders`, :func:`_of_its_other_arm`)."""

    kind: str
    least: int = 1
    mana: int = 0
    when: str = OWN_TURN
    colours: tuple[str, ...] = ()
    out: bool = False
    itself: bool = False
    first: object = None
    asker: str = ""
    to_use: bool = False
    own: float | None = None


@functools.cache
def class_levels() -> Mapping[str, Any]:
    """The pinned curves (``data/class_levels.json``)."""
    path = files("mtg_utils").joinpath("data/class_levels.json")
    return json.loads(path.read_text(encoding="utf-8"))


def class_stay(later: int) -> float:
    """The counted share of a Class's cast copies still out ``later`` own turns after
    the cast, past the last cell falling by its last step a turn (few answers take
    one). Limited's count."""
    curve = class_levels()["stay"]["by_turns"]
    if later < len(curve):
        return float(curve[later])
    return float(curve[-1] * (curve[-1] / curve[-2]) ** (later - len(curve) + 1))


def moment(link: object) -> str:
    """When a link's condition is looked at (:data:`OWN_TURN` and its three kin), by
    how it is delivered."""
    delivery = str(getattr(link, "delivery", ""))
    if delivery in ("spell", "triggered:enters", "replacement", TURNED_UP):
        return AS_CAST
    if delivery.startswith("activated"):
        return OWN_TURN if getattr(link, "sorcery_speed", False) else EITHER_TURN
    if delivery == "triggered:phase" and getattr(link, "turns", "") == "each":
        # "at each upkeep, if you lost life last turn", counted once a round: on
        # either turn of it; counted at every step, on each turn's own share
        once = getattr(link, "once_a_round", False)
        return EITHER_TURN if once else EACH_TURN
    return OWN_TURN


def died(kind: str, least: int, turn: int, at: str = OWN_TURN) -> float:
    """The counted chance that ``least`` creatures or more died this turn, looked at
    ``at``: of either side's (:data:`how_many.DIED_ANY`), or of yours, counted on your
    own turn alone and read there whenever it is asked (LOW off your own turn).
    :data:`AS_IT_DIES`: the card is one of them (:func:`_seen_by_one`)."""
    counts = how_many.board_counts()

    def share(row: str, n: int = least) -> float:
        rows = counts[row]
        held = rows[str(min(max(turn, 1), max(map(int, rows))))]
        return float(held[n - 1]) if 0 < n <= len(held) else 0.0

    if at == AS_IT_DIES:
        rows = ("died",) if kind == how_many.DIED else ("died_any", "died_any_after")
        most = max(len(held) for row in rows for held in counts[row].values())
        return _seen_by_one(
            [sum(share(row, n) for row in rows) for n in range(1, most + 1)], least
        )
    if kind == how_many.DIED:
        return share("died")
    own, after = share("died_any"), share("died_any_after")
    if at == EITHER_TURN:
        return 1 - (1 - own) * (1 - after)
    if at == EACH_TURN:
        return (own + after) / 2
    if at != AS_CAST:
        return own
    # counted for "a creature died"; more of them in the same proportion
    one = counts["died_any"][str(min(max(turn, 1), 12))][0]
    cast_then = counts["died_any_cast"][str(min(max(turn, 1), 12))][0]
    return min(1.0, own * cast_then / one)


def _seen_by_one(shares: Sequence[float], least: int) -> float:
    """Of the things that happen in a turn, how many happen on a turn with ``least`` or
    more, seen by one of them: a turn with three counts three times. ``shares``: how
    many turns have one or more, two or more, ..."""
    every = sum(shares)
    more = shares[least - 1 :]
    return (least * more[0] + sum(more[1:])) / every if every and more else 0.0


def _curve(level: int, turns: int) -> float:
    rows = class_levels()["levels"]
    curve = rows[str(min(level, max(map(int, rows))))]
    return float(curve[min(turns, len(curve) - 1)])


def _standing(gate: Gate, board: Board, cast_on: int, mana_value: float) -> When:
    """The share of the copies cast on ``cast_on`` and still out that stand at the level
    at the end of each own turn."""
    from mtg_utils._analysis.links.back_face import since_paid

    return lambda turn: since_paid(
        gate.mana,
        lambda turns: _curve(gate.least, turns),
        board,
        range(cast_on, turn + 1),
        lambda at: mana_value if at == cast_on else 0.0,
    )


def _levelled(
    gate: Gate, mana_value: float, board: Board, stays: Stays, *, once: bool
) -> Profile:
    """By own turn, the copies out that stand at the level (``once``: come to it)."""
    from mtg_utils._analysis.links.impact import arrival_profiles

    out: dict[int, float] = {}
    for came, turns in arrival_profiles(mana_value, board, stays):
        at, before = _standing(gate, board, came, mana_value), 0.0
        for turn, weight in turns:
            now = at(turn)
            out[turn] = out.get(turn, 0.0) + weight * (now - before if once else now)
            before = now if once else 0.0
    return tuple(sorted(out.items()))


def _ever_met(gate: Gate, mana_value: float, board: Board, stays: Stays) -> When | None:
    """By the own turn a permanent came on, the chance that what :data:`PLAYED_LATER`
    asks (``first``) is met on some turn it is out: what each turn adds to the chance,
    at the share of the copies still there."""
    from mtg_utils._analysis.links.impact import arrival_profiles

    there = when(cast("Gate", gate.first), mana_value, board, stays)
    if there is None:
        return None
    ever: dict[int, float] = {}
    for came, turns in arrival_profiles(mana_value, board, stays):
        met = most = 0.0
        for turn, weight in turns:
            met += weight * max(0.0, there(turn) - most)
            most = max(most, there(turn))
        out = dict(turns).get(came, 0.0)
        ever[came] = met / out if out else 0.0
    return lambda turn: ever.get(turn, 0.0)


def gained(gate: Gate, mana_value: float, board: Board, stays: Stays) -> Profile:
    """The own turns on which a Class becomes the level, once a copy."""
    return _levelled(gate, mana_value, board, stays, once=True)


def paid_beside(unit: AbilityUnit, before: object = None) -> Gate | None:
    """The mana a trigger on its card's own entering asks as it resolves (an X: one at
    least), of the payments made before the instruction ``before`` where one is given;
    ``None`` for no such trigger, and for a price payable another way ("discard a card
    or pay {2}")."""
    from mtg_utils._analysis.links.deaths import instructions

    if unit.trigger_event != "enters" or (
        tag_of(getattr(unit.node, "valid_card", None)) != "SelfRef"
    ):
        return None
    paid = None
    for _cnode, other in instructions(unit.effects):
        if other is before:
            break
        if (
            tag_of(other) == "PayCost"
            and tag_of(getattr(other, "payer", None)) == "Controller"
        ):
            paid = cast("Any", other).cost
            if before is None:
                break
    return _beside(paid)


def paid_to_keep(unit: AbilityUnit, returned: object) -> Gate | None:
    """The mana that keeps what a trigger on its card's own entering took: its
    instruction ``returned`` gives it back if you don't pay (Koya, Death from Above);
    ``None`` for a return that waits for no such offer."""
    if not asks_a_decline(effect_wrapper_field(unit.node, returned, "condition")):
        return None
    return paid_beside(unit, returned)


def _beside(paid: object) -> Gate | None:
    """The mana of the price ``paid``, asked in the turn its card is cast."""
    from mtg_utils._analysis.links.deaths import ability_mana

    if tag_of(paid) != "Mana":
        return None
    shards = [
        str(shard)
        for held in iter_typed_nodes(paid)
        for shard in list_field(held, "shards")
    ]
    mana = ability_mana(paid) or int("X" in shards)
    asked = {_MANA_LETTER[one] for one in shards if one in _MANA_LETTER}
    return Gate(BESIDE, mana=mana, colours=tuple(sorted(asked))) if mana else None


def beside_share(gate: Gate, mana_value: float, board: Board, turn: int) -> float:
    """The share of the cards of ``mana_value`` that come on own turn ``turn`` with the
    mana of the price as well, times the stated step for a colour the card itself does
    not ask."""
    from mtg_utils._analysis.links import quick_pass as qp

    other = mana_value + gate.mana - 1
    both = sum(share for n, share in how_many.x_paid(other, 1, board, turn) if n)
    return both * (qp.factor(qp.row(OTHER_COLOUR_ROW)) if gate.colours else 1.0)


def _shares(own: float, after: float, at: str) -> float:
    """What happens in a turn, looked at ``at``, from its shares of your turns and of
    the opponent's turns after them."""
    if at == EITHER_TURN:
        return 1 - (1 - own) * (1 - after)
    return (own + after) / 2 if at in (EACH_TURN, BOTH) else own


#: What stands at a turn's end and does not happen in it: asked on either turn, it is
#: there or not on both alike.
_STANDS = frozenset(
    {
        "delirium",
        "buried",
        "buried_lesson",
        "held_artifact",
        "held_enchantment",
        "held_equipment",
        "held_legendary",
    }
)


def _in_the_turn(event: str, gate: Gate, turn: int) -> float:
    """The chance of ``least`` or more of an event of ``turn_events``: on a cast the
    asking cards' own (their player waits for it), where that is counted, else the
    turn's own (LOW). What left the battlefield is HIGH on a cast by what left later in
    the same turn, and LOW by a spell warped this turn, which nothing counts."""
    if gate.when == AS_CAST:
        waited = turn_events.as_cast(event, gate.least, turn)
        if waited is not None:
            return waited
    if gate.when == AT_THE_START and event in _STANDS:
        turn -= 1
        if not turn:
            return 0.0
    own = turn_events.at_least(event, gate.least, turn)
    after = turn_events.at_least(event, gate.least, turn, after=True)
    stands = event in _STANDS and gate.when == EITHER_TURN
    return _shares(own, after, BOTH if stands else gate.when)


def _beside_its_cast(least: int, mana_value: float, turn: int) -> float:
    """The chance that you cast ``least`` spells or more on own turn ``turn``, a
    creature of ``mana_value`` among them: the counted share of your turns with a
    creature cast, on a turn with a mana over the card's own (another spell asks one at
    least). LOW for a player who waits for such a turn."""
    if turn <= mana_value:
        return 0.0
    return turn_events.beside_a_creature(_SPELLS.removeprefix(holds.EVENT), least, turn)


#: An opponent controls more lands than you, counted at the start of your turn.
_BEHIND = f"{holds.EVENT}more_lands"


def _behind_on_lands(mana_value: float, board: Board, turn: int) -> float:
    """The chance that an opponent controls more lands than you as a card of
    ``mana_value`` is cast on your turn ``turn``: its player casts it before that turn's
    land drop where the lands of the turn before pay for it (the counted share at the
    turn's start), and after the drop where they don't (the count at its end)."""
    least = max(1, math.ceil(mana_value))
    now, before = (
        having.chance(having.LANDS, least, board, t, out=False, itself=False) or 0.0
        if t
        else 0.0
        for t in (turn, turn - 1)
    )
    early = before / now if now else 0.0
    start, end = (
        turn_events.at_least(event, 1, turn)
        for event in ("more_lands", "more_lands_after")
    )
    return early * start + (1 - early) * end


def _in_its_attack(least: int, turn: int) -> float:
    """Of the attacks of one creature of yours, how many ``least`` or more of your
    creatures make (:func:`_seen_by_one`)."""
    most = having.kinds_held()["meta"]["most"] + 1
    return _seen_by_one(
        [turn_events.at_least("attackers", n, turn) for n in range(1, most + 1)], least
    )


#: The power the attackers beside the card itself bring (pack tactics).
_BESIDE_ITS_ATTACK = f"{holds.ITS_ATTACK}attack_power"


def _attackers_of(power: int, turn: int) -> int:
    """How many attackers bring ``power``, each at that turn's mean attacker."""
    each = turn_events.attacker_power(turn)
    return math.ceil(power / each) if each and power > 0 else 0


def _row_share(event: str, at: str, turn: int) -> float:
    """The share of turns with an event ``data/event_rates.json`` counts."""
    from mtg_utils._analysis.links.boost_impact import event_rates

    row = event_rates()["events"][event]

    def on(side: str) -> float:
        by = row[side]["share"] if side in row else [0.0]
        return float(by[min(max(turn, 1), len(by)) - 1])

    return _shares(on("own"), on("after"), OWN_TURN if at == AS_CAST else at)


def _own_casts() -> Mapping[str, Any]:
    """How often you cast a spell of a kind a turn (``data/own_cast_rates.json``)."""
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input

    return own_cast_rates_input()["yours"]


def _your_turn(at: str, turn: int) -> float:
    """How often it is your turn: every own turn and no other, so half a round for what
    stands on both; for an instant, the share of its casts its player makes there; for a
    creature of yours that leaves, the part of a round's leavings your turn has."""
    if at == AS_CAST:
        casts = _own_casts()
        mine, theirs = (
            side["instant"]["mean"] for side in (casts["own"], casts["other"])
        )
        n = min(max(turn, 1), len(mine)) - 1
        return mine[n] / (mine[n] + theirs[n])
    if at == AS_YOURS_LEAVES:
        from mtg_utils._analysis.links.boost_impact import event_rates

        row = event_rates()["events"]["leaves_creature"]
        own, after = (
            row[side]["mean"][min(max(turn, 1), len(row[side]["mean"])) - 1]
            for side in ("own", "after")
        )
        return own / (own + after) if own else 0.0
    return _shares(1.0, 0.0, OWN_TURN if at == OWN_TURN else BOTH)


#: A kind that enters, and the event of ``turn_events`` that counts it where ``having``
#: holds no row of its own.
_ENTERED = {
    "Type:Artifact": "enters_artifact",
    "Type:Enchantment": "enters_enchantment",
    "HasSupertype:Legendary": "enters_legendary",
    "Type:Land": "land_enters",
}


#: A creature type the card's own player chose.
_CHOSEN = "IsChosen"


def own_uncounted(gate: Gate, board: Board) -> bool:
    """Whether ``gate`` is met as often as its card's own log says, on a board that
    counts no log: it takes the one condition value on each turn."""
    return gate.own is not None and gate.kind != holds.HAND and not board.own_counts


def when(gate: Gate, mana_value: float, board: Board, stays: Stays) -> When | None:
    """The chance of ``gate`` on each own turn of a card that is out; ``None`` where no
    file answers its kind."""
    kind, least = gate.kind, gate.least
    if gate.when == ITS_EVENT:
        return lambda _turn: 1.0
    if gate.own is not None and kind != holds.HAND:
        met = board.conditional if own_uncounted(gate, board) else gate.own
        return lambda _turn: met
    if kind == PLAYED_LATER:
        return _ever_met(gate, mana_value, board, stays)
    if kind == PUMPED_DIES:
        return lambda _turn: pumped_share(gate)
    if kind == FORAGE:
        return lambda turn: rare_conditions.forage(turn, board)
    if kind.startswith(BEHELD):
        from mtg_utils._analysis.links.ways import Price

        return Price(kind, gives=False).chance
    if kind == MISSED:
        return _left_over(gate.first, mana_value, board, stays)
    if kind == rare_conditions.PLAYER_HIT:
        from mtg_utils._analysis.links.impact import left_for_a_player

        kill, held = cast("Any", gate.first)
        return lambda turn: left_for_a_player(kill, board, stays, turn, held=held)
    if kind == BESIDE:
        return lambda turn: beside_share(gate, mana_value, board, turn)
    if kind.startswith(holds.NOT):
        inner = replace(gate, kind=kind.removeprefix(holds.NOT))
        there = when(inner, mana_value, board, stays)
        return None if there is None else lambda turn: 1 - there(turn)
    if kind.startswith(holds.ANY_OF):
        arms = [
            when(replace(gate, kind=k, least=n), mana_value, board, stays)
            for k, n in holds.arms_of(kind)
        ]
        if None in arms:
            return None
        return lambda turn: 1 - math.prod(1 - cast("When", arm)(turn) for arm in arms)
    if kind.startswith(holds.LAST_TURN):
        # asked at each upkeep, the turn before it: every turn of a round is looked
        # at once, your own and one for each opponent. An asker of one player's
        # upkeeps alone has no card and is not read
        event = kind.removeprefix(holds.LAST_TURN)
        if gate.when != EACH_TURN or having.this_turn(event, 1) is None:
            return None

        def last(turn: int) -> float:
            mean = cast("float", having.this_turn(event, turn))
            own = cast("float", having.this_turn(event, turn, own=True))
            theirs = 2 * mean - own
            return (own + board.opponents * theirs) / (1 + board.opponents)

        return last
    if kind.startswith(holds.PAID_COST):
        from mtg_utils._analysis.links.cost_impact import cheaper_casts_input

        # the share of casts paid that way, counted on limited, carried elsewhere
        keyword = kind.removeprefix(holds.PAID_COST)
        paid = cheaper_casts_input()["keyword"][keyword]["share"]
        return lambda _turn: paid
    if kind in DIED:
        return lambda turn: died(kind, least, turn, gate.when)
    if kind == LEVEL:
        return _at_the_level(gate, mana_value, board, stays)
    if kind == holds.OWN_LEVEL:
        # your own turn, of the two of a round
        level = _at_the_level(gate, mana_value, board, stays)
        return lambda turn: level(turn) / (1 + 1)
    if kind == holds.YOUR_TURN:
        return lambda turn: _your_turn(gate.when, turn)
    if kind == _BEHIND and gate.when == AS_CAST:
        return lambda turn: _behind_on_lands(mana_value, board, turn)
    if kind.startswith(holds.EVENT):
        event = kind.removeprefix(holds.EVENT)
        if gate.when == WITH_ITS_CAST:
            return lambda turn: _beside_its_cast(gate.least, mana_value, turn)
        return lambda turn: _in_the_turn(event, gate, turn)
    if kind.startswith(holds.ROW):
        return lambda turn: _row_share(kind.removeprefix(holds.ROW), gate.when, turn)
    if kind == _BESIDE_ITS_ATTACK:
        return lambda turn: _in_its_attack(1 + _attackers_of(least, turn), turn)
    if kind.startswith(holds.ITS_ATTACK):
        return lambda turn: _in_its_attack(least, turn)
    if kind.startswith(holds.YOUR_ATTACK):
        event = kind.removeprefix(holds.YOUR_ATTACK)
        return lambda turn: _of_your_attacks(event, least, turn)
    if kind == holds.MAX_SPEED:
        return _at_max_speed(gate.when, mana_value, board, stays)
    if kind in rare_conditions.KEYS:
        return rare_conditions.chance(kind, least, board)
    if kind.startswith(FIRST_TIME):
        # what comes beyond the first of a turn is the second time's, or a later one's
        again = kind.removeprefix(FIRST_TIME)
        return lambda turn: 1 - having.second_share(again, turn)
    if kind == holds.HAND and gate.own is not None and board.own_counts:
        return lambda _turn: cast("float", gate.own)
    if kind == holds.HAND:
        # a draw on your turn finds the hand the turn before left you
        return lambda turn: _hand_at_most(least, turn - (gate.when == AT_THE_START))
    if kind == holds.STORIED:
        return with_a_story
    if kind in _DUNGEONS:
        return lambda turn: dungeon_completed(kind, gate.when, turn)
    if kind == how_many.ON_IT:
        return lambda _turn: board.with_counter
    if kind.startswith(ON_TOP):
        top = on_top(kind, gate.asker)
        return None if top is None else lambda _turn: top
    if kind.startswith(having.TARGET):
        named = tuple(kind.removeprefix(having.TARGET).split(having.AND))
        tokens = tuple(one for one in named if one != having.CREATURE)
        if any(one.startswith(_CHOSEN) for one in tokens):
            return None  # the card's own player picked the type for it
        share = board.names(tokens) if tokens and board.reads(tokens) else None
        return None if share is None else lambda _turn: share
    if kind.startswith(holds.ITS_KILLS):
        return _its_part_of_the_dead(kind, mana_value, board, stays)
    if kind.startswith(holds.THAT_ONE):
        one = kind.removeprefix(holds.THAT_ONE)
        if having.creature_share(one, 1, board) is None:
            return None
        return lambda turn: having.group_share(
            one, having.creature_share(one, turn, board) or 0.0, turn, board
        )
    if kind == holds.ITS_SADDLED:
        return lambda _turn: float(having.turn_counts()["saddled"])
    if kind == holds.ITS_TAPPED:
        return lambda _turn: board.attack_rate
    if kind in (holds.NONLAND_DISCARDED, holds.LAND_REVEALED):
        from mtg_utils._analysis.links.boost_impact import nonland_share

        chosen = nonland_share("Connive", board)
        land = 1 - nonland_share("", board)
        share = chosen if kind == holds.NONLAND_DISCARDED else land
        return lambda _turn: share
    if kind == holds.COUNTERED:
        marked = board.with_counter
        return lambda turn: 1 - board.none_named("yours", marked, turn=turn)
    if kind == holds.CAST_THIS_TURN:
        from mtg_utils._analysis.links.cost_impact import own_casts

        return lambda turn: min(own_casts("instant_sorcery", turn, board), 1)
    if kind == holds.SPENT_ON_IT:
        from mtg_utils._analysis.links.cost_impact import spent_share

        return spent_share(least, board)
    if gate.itself and not gate.out:
        from mtg_utils._analysis.links.impact import both_halves

        others = _you_have(replace(gate, itself=False), board)
        later = both_halves(gate.mana, mana_value)
        if others is None or later is None:
            return others
        # cast after its Adventure, and still there for the turn after
        its_own = later * board.survives_creature[1]
        return lambda turn: 1 - (1 - others(turn)) * (1 - its_own)
    return _you_have(gate, board)


def _of_your_attacks(event: str, least: int, turn: int) -> float:
    """Of your own turns on which you attack, the share with that much of ``event``."""
    attacks = turn_events.at_least("attackers", 1, turn)
    got = turn_events.at_least(event, least, turn)
    return min(1.0, got / attacks) if attacks else 0.0


def _you_have(gate: Gate, board: Board) -> When | None:
    """The chance that you have so many of a kind (``having``, ``how_many``), or that
    one entered or you gained life this turn; ``None`` where no file holds it. The
    files count a turn's END: an upkeep of yours (:data:`AT_THE_START`) finds what the
    turn before left (CR 503.1a), and nothing on the first."""
    kind, least = gate.kind, gate.least
    of_the_turn = kind in (having.GAINED, how_many.THEIR_LOSS)
    if gate.when == AT_THE_START and not (
        of_the_turn or kind.startswith(having.ENTERS)
    ):
        left = _you_have(replace(gate, when=OWN_TURN), board)
        return None if left is None else lambda n: left(n - 1) if n > 1 else 0.0
    if kind == having.GAINED or kind.startswith(having.ENTERS):
        if gate.when == AS_CAST and kind == having.GAINED:
            return lambda turn: turn_events.as_cast("gained", least, turn) or 0.0
        mine = gate.when != BOTH
        if gate.itself:
            # the average deck's turns with a gain, and those its own attack brings one
            return lambda turn: (
                1
                - (1 - (having.this_turn(kind, turn, own=True, board=board) or 0.0))
                * (1 - board.attack_rate)
            )
        if least == 1 and having.this_turn(kind, 1, own=mine) is not None:
            return lambda turn: (
                having.this_turn(kind, turn, own=mine, board=board) or 0.0
            )
        event = _ENTERED.get(kind.removeprefix(having.ENTERS))
        return None if event is None else lambda turn: _in_the_turn(event, gate, turn)
    if kind == how_many.THEIR_LOSS or kind.startswith(how_many.PERMANENT):
        return _so_many(kind, gate, board)

    if least == 1 and (arms := how_many.counted_arms(kind, board)):
        # "a Mount or Vehicle": each its own count, taken as independent
        each = [replace(gate, kind=arm, itself=False) for arm in arms]
        found = [cast("When", _you_have(one, board)) for one in each]
        return lambda turn: 1 - math.prod(1 - one(turn) for one in found)

    def at(turn: int) -> float | None:
        return having.chance(kind, least, board, turn, out=gate.out, itself=gate.itself)

    # whether a file answers is the kind's and the number's, on no turn in particular
    if at(1) is not None:
        return lambda turn: at(turn) or 0.0
    # permanents of one subtype that is no creature's ("two or more Rooms"), counted by
    # number alone
    counted = kind in how_many.board_counts()["permanents"]
    one = f"{how_many.PERMANENT}{kind}"
    if not counted or not how_many.answered(one, board):
        return None
    return _so_many(one, gate, board)


def _so_many(kind: str, gate: Gate, board: Board) -> When:
    return lambda turn: sum(
        share
        for n, share in how_many.levels(kind, board, turn, out=gate.out, itself=False)
        if n >= gate.least
    )


def _at_the_level(gate: Gate, mana_value: float, board: Board, stays: Stays) -> When:
    from mtg_utils._analysis.links.impact import turn_weights

    out = dict(turn_weights(mana_value, board, stays))
    held = dict(_levelled(gate, mana_value, board, stays, once=False))
    return lambda turn: held.get(turn, 0.0) / out[turn] if out.get(turn) else 0.0


@functools.cache
def enduring_story() -> Mapping[str, Any]:
    """The pinned curve (``data/enduring_story.json``)."""
    path = files("mtg_utils").joinpath("data/enduring_story.json")
    return json.loads(path.read_text(encoding="utf-8"))


def with_a_story(turn: int) -> float:
    """The chance that three artifacts, legendary permanents and Sagas have stood at
    once on your side by own turn ``turn``: the enduring story stays for the rest of the
    game (CR 702.195a), counted on the very cards that ask for it, each of them one of
    the three."""
    by = enduring_story()["by_turn"]
    return by[min(max(turn, 1), len(by)) - 1]


def dungeon_completed(kind: str, looked: str, turn: int) -> float:
    """The counted chance that you have completed a dungeon (CR 309.7) on own turn
    ``turn``, by when it is asked: at the turn's start (:data:`AT_THE_START`), in its
    combat (:data:`IN_COMBAT`: with the part of the turn's completions made by then), by
    its end (:data:`AT_THE_END`), or on both turns of a round, in your combat and in the
    opponent's after it (:data:`BOTH`)."""
    data = having.turn_counts()["dungeon"]
    row = data["ventures_itself" if kind == holds.OWN_DUNGEON else "average"]
    at = min(turn, len(row["end"])) - 1
    if at < 0:
        return 0.0
    before, end = float(row["before"][at]), float(row["end"][at])
    fight = before + data["in_combat"] * (end - before)
    if looked == BOTH:
        return (fight + end) / 2
    return {AT_THE_START: before, AT_THE_END: end}.get(looked, fight)


def asked_by(kind: str, card: dict) -> str:
    """The key ``card`` asks ``kind`` by: a completed dungeon is another count for a
    card that ventures into the dungeon itself (CR 701.49a); ``""`` for one that gives
    the initiative, which ventures each upkeep (CR 727.2): no counted set has one; the
    creatures it kills in combat, by its printed power and its haste, and ``""`` for a
    card whose own lines deal damage too (Hawkeye, Avenging Archer)."""
    if kind not in (holds.ITS_KILLS, holds.DUNGEON):
        return kind
    does = {
        str(tag_of(node))
        for tree in trees_for(card)
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
    }
    if kind == holds.ITS_KILLS:
        # what it shoots dies by it as well, and its fights alone would be too few
        return "" if does & _SHOOTS else _by_its_size(card)
    if does & _INITIATIVE:
        return ""
    return holds.OWN_DUNGEON if does & _VENTURES else kind


#: The instructions by which a card deals damage without a fight.
_SHOOTS = frozenset({"DealDamage", "DamageAll"})
#: The haste of the card :data:`holds.ITS_KILLS` is asked of, beside its power.
_HASTY = ", hasty"
#: A creature dies, yours or theirs: the event of "whenever a creature dies".
_ANY_DEATH = "dying:leaves_creature+dying:their_creature_leaves"


def _by_its_size(card: dict) -> str:
    """:data:`holds.ITS_KILLS` of ``card``, its printed power behind it (what makes it
    larger unread: LOW) and :data:`_HASTY` where it attacks the turn it comes (CR
    702.10b); ``""`` for one with no power."""
    from mtg_utils._analysis.links.creature_body import card_body
    from mtg_utils._analysis.links.deaths import has_haste

    power = card_body(card).power
    hasty = any(has_haste(tree) for tree in trees_for(card)[:1])
    return f"{holds.ITS_KILLS}{power}{_HASTY * hasty}" if power else ""


def _its_part_of_the_dead(
    kind: str, mana_value: float, board: Board, stays: Stays
) -> When | None:
    """Of the creatures that die in a round, by own turn, the part the card fought and
    is large enough to kill (``Board.combat_rate``: as it attacks and is blocked, and as
    it blocks); one it hurt and something else finished is in neither (LOW). ``None``
    for a ``kind`` that names no size (:func:`_by_its_size`)."""
    from mtg_utils._analysis.links import how_often
    from mtg_utils._analysis.links.impact import arrival_profiles

    size, comma, _ = kind.removeprefix(holds.ITS_KILLS).partition(_HASTY)
    if not size:
        return None
    out: dict[int, float] = {}
    fought: dict[int, float] = {}
    for came, turns in arrival_profiles(mana_value, board, stays):
        for turn, weight in turns:
            ready = turn > came or bool(comma)
            fights = board.combat_rate("damage_creature", attacking=ready)
            out[turn] = out.get(turn, 0.0) + weight
            fought[turn] = fought.get(turn, 0.0) + weight * fights
    died_at = how_often.Event(row=_ANY_DEATH)

    def share(turn: int) -> float:
        dead = sum(how_often.on_turn(died_at, board, turn))
        if not dead or not out.get(turn):
            return 0.0
        return min(1.0, board.killable(int(size)) * fought[turn] / out[turn] / dead)

    return share


@functools.cache
def max_speed() -> Mapping[str, Any]:
    """The pinned counts (``data/max_speed.json``)."""
    path = files("mtg_utils").joinpath("data/max_speed.json")
    return json.loads(path.read_text(encoding="utf-8"))


#: The kinds of ``max_speed.json``, by what the card is while out.
_ENGINES = {"creature": "creature", "mana_creature": "creature", "other_land": "land"}


def _finds_your_speed(link: object, delivery: str) -> str:
    """When a line finds your speed, which rises once in a turn of yours, as a rule in
    its combat (CR 702.179d): what stands does on both turns of a round, and what dies
    does on either; a draw, a step before the end step and an attack find what the turn
    before left; the end step and what a player picks the moment of, an ability or a
    cast, this turn's rise too."""
    if getattr(link, "graveyard", False):
        return IN_ITS_GRAVE
    if delivery == "triggered:phase":
        yours = getattr(link, "turns", "") in ("", "one")
        step = _STEPS.get(str(getattr(link, "step", "")), IN_COMBAT)
        return step if yours else AT_THE_END
    if delivery in ("replacement", "triggered:drawn"):
        return AT_THE_START  # the draw step's own card, most of what is drawn
    if delivery.startswith("triggered:attacks"):
        return IN_COMBAT
    picked = ("triggered:enters", "triggered:cast_spell", "spell", TURNED_UP)
    if delivery in picked or delivery.startswith("activated"):
        return AT_THE_END
    return BOTH


def _hand_at_most(number: int, turn: int) -> float:
    """The counted chance that your hand holds ``number`` cards or fewer as own turn
    ``turn`` ends."""
    counted = how_many.board_counts()["hand"]
    more = counted[str(min(max(turn, 1), max(map(int, counted))))]
    return 1 - more[number] if number < len(more) else 1.0


def _at_max_speed(looked: str, mana_value: float, board: Board, stays: Stays) -> When:
    """The share of the turns the card is out on which your speed is 4 (CR 702.179e),
    counted on the decks that hold such cards, by the turn each copy came: each of them
    starts your engines itself, and an engine that came before it counts too. As the
    turn begins, or as it ends (``looked``: :func:`_finds_your_speed`; your own turn
    alone, an attack, is asked as it begins). Of a card that lies in its graveyard the
    copies that left are asked. Limited's counts, carried elsewhere."""
    from mtg_utils._analysis.links.impact import arrival_class, from_turn

    buried = looked == IN_ITS_GRAVE
    counts = max_speed()["gone" if buried else _ENGINES.get(stays, "other")]
    sides = {
        **dict.fromkeys((OWN_TURN, AT_THE_START, IN_COMBAT), ("begins",)),
        **dict.fromkeys((BOTH, EACH_TURN), ("begins", "ends")),
    }.get(looked, ("ends",))
    last_row, last_turn = len(counts["ends"]), len(counts["ends"][0])

    def there(came: int, turn: int) -> float:
        row, at = min(came, last_row) - 1, min(turn, last_turn) - 1
        return sum(counts[side][row][at] for side in sides) / len(sides)

    if stays in ("spell", ""):
        return lambda turn: there(turn, turn)  # cast on the very turn that asks
    held: dict[int, float] = {}
    every: dict[int, float] = {}
    for came, share in board.arrival.turns(
        mana_value, board.reaches, arrival_class(stays)
    ):
        out = dict(from_turn(came, board, stays, 0, mana_value, share))
        lies = dict(from_turn(came, board, "", 0, mana_value, share)) if buried else {}
        for turn, weight in (lies or out).items():
            asked = weight - out.get(turn, 0.0) if buried else weight
            every[turn] = every.get(turn, 0.0) + asked
            held[turn] = held.get(turn, 0.0) + asked * there(came, turn)
    return lambda turn: held[turn] / every[turn] if every.get(turn, 0.0) > 0 else 0.0


def price(card: dict, level: int) -> int:
    """The mana ``card``'s own text asks for the Class level ``level``."""
    for tree in trees_for(dict(card)):
        for unit in tree.units:
            node = cast("Any", unit.node)
            effect = getattr(node, "effect", None)
            if tag_of(effect) == "SetClassLevel" and cast("Any", effect).level == level:
                return cost_mana_asked(getattr(node, "cost", None)) or 0
    return 0


def level_gate(card: dict, level: int, kind: str = LEVEL) -> Gate:
    """The gate of a Class's level ``level`` (``holds.OWN_LEVEL``: on your own turn)."""
    return Gate(kind, level, price(card, level))


#: Triggers that come on their player's own turn.
_OWN_TURNS = frozenset(
    {
        "triggered:attacks",
        "triggered:phase",
        "triggered:enters",
        "triggered:entersorattacks",
    }
)


#: Statics a player uses on their own turn alone: cards played from elsewhere.
_OFF_THE_TOP = frozenset({"TopOfLibraryCastPermission"})


def _keeps_to_it(link: object) -> bool:
    """Whether the rate of a link's own event is that of one player's turns alone, as
    its line says (``how_often.Event``; a boost's own fields)."""
    event = getattr(link, "rate_event", None)
    return any(
        getattr(one, name, False) is True
        for one, names in (
            (event, ("own", "after")),
            (link, ("event_own", "event_after")),
        )
        for name in names
    )


def _watched(link: object, card: dict) -> object:
    """What the trigger of a link's line watches: its card, or a filter."""
    unit = unit_named(card, line_of(link))
    if unit is None and (at := unit_of(card, link)) is not None:
        unit = at[0].units[at[1]]
    return getattr(unit and unit.node, "valid_card", None)


def _yours_leaves(link: object, card: dict) -> bool:
    """Whether a link's trigger waits for a creature of yours to die, its card or one of
    a kind ("whenever a Mutant you control dies")."""
    if getattr(link, "delivery", "") != "triggered:dies":
        return False
    watched = _watched(link, card)
    return tag_of(watched) == "SelfRef" or filter_controller(watched) == "You"


def whose_attack(kind: str, least: int, link: object, card: dict) -> tuple[str, int]:
    """A condition on an attack, and its number, as the trigger watches it: "attacks
    alone" of its own card or its bearer by the attacks of one creature, of any creature
    of yours (exalted, CR 702.83a) by the turns on which you attack; "if you attacked
    with creatures with total power 6 or greater" of the card's own attack by what the
    others bring beside its printed power."""
    power_asked = kind == f"{holds.YOUR_ATTACK}attack_power"
    if holds.ITS_ATTACK not in kind and not power_asked:
        return kind, least
    watched = tag_of(_watched(link, card))
    if power_asked:
        power = str(card.get("power") or "")
        if watched != "SelfRef" or not power.isdigit():
            return kind, least
        return _BESIDE_ITS_ATTACK, max(0, least - int(power))
    if watched != "Typed":
        return kind, least
    return kind.replace(holds.ITS_ATTACK, holds.YOUR_ATTACK), least


def looked_at(link: object, kind: str) -> str:
    """When a link asks for ``kind``: :func:`moment`, but what a static gives stands on
    both turns of a round, and a permanent enters on its player's own turn."""
    looked = moment(link)
    if kind in DIED:
        return AS_IT_DIES if getattr(link, "own_death", False) else looked
    delivery = str(getattr(link, "delivery", ""))
    if kind in _DUNGEONS and delivery != "static":
        return _STEPS.get(str(getattr(link, "step", "")), IN_COMBAT)
    if kind.removeprefix(holds.NOT) == holds.MAX_SPEED:
        return _finds_your_speed(link, delivery)
    if kind == holds.HAND and delivery == "replacement":
        return AT_THE_START
    if kind.removeprefix(holds.NOT) == holds.YOUR_TURN and hasattr(link, "stops"):
        # a protection stops what would take your creature, as often as that comes then
        return AS_YOURS_LEAVES
    if delivery == "static":
        # what a hand plays off the top of a library it plays on its own turn
        return OWN_TURN if getattr(link, "verb", "") in _OFF_THE_TOP else BOTH
    if kind.removeprefix(holds.NOT) in (holds.YOUR_TURN, holds.THEIR_OWN_TURN) and (
        _keeps_to_it(link) or delivery == TURNED_UP
    ):
        return ITS_EVENT
    if holds.YOUR_TURN in kind and delivery.startswith("triggered:"):
        # "whenever ... during your turn": an event of either turn, but an attack, a
        # step of yours and an entering are your own turn's
        return OWN_TURN if delivery in _OWN_TURNS else BOTH
    if delivery == "triggered:phase" and looked == OWN_TURN:
        # an opponent's upkeep comes right after your turn and finds what it left
        yours = getattr(link, "turns", "") != "opponents"
        starts = _STEPS.get(str(getattr(link, "step", ""))) == AT_THE_START
        return AT_THE_START if yours and starts else looked
    return looked


def as_it_is_paid(looked: str, kind: str, card: dict, *, out: bool) -> str:
    """``looked``, or :data:`WITH_ITS_CAST` for the spells of the turn a creature comes
    (``out``) that is cast for its own mana. The cards ``turn_events.as_cast`` counted
    beside another spell are no such creatures: spells a second one makes cheap or that
    cost two, and a plotted card, cast for nothing on a later turn (CR 702.170d)."""
    plotted = _PLOT in (card.get("keywords") or ())
    asks = (looked, kind) == (AS_CAST, _SPELLS)
    return WITH_ITS_CAST if asks and out and not plotted else looked


#: A kind of permanent of yours that ``turn_events`` counts at the average deck of the
#: sets that ask for it (ruling G723).
_STANDING = {
    "Type:Artifact": f"{holds.EVENT}held_artifact",
    "Type:Enchantment": f"{holds.EVENT}held_enchantment",
    "HasSupertype:Legendary": f"{holds.EVENT}held_legendary",
    "Subtype:Equipment": f"{holds.EVENT}held_equipment",
    f"{having.GRAVEYARD}yours:all": f"{holds.EVENT}buried",
}


def standing(kind: str, least: int, *, others: bool, itself: bool) -> str:
    """The key of a kind the sets that ask for it count. "Another" of it, asked by a
    card that is one and out (``itself``), stays the kind's own (:mod:`having`): so
    many BESIDE a card known to be there (``kinds_beside.json``), never the share of an
    average deck's turns with one more."""
    event = _STANDING.get(kind, "").removeprefix(holds.EVENT)
    if not event or (others and itself) or least > turn_events.most(event):
        return kind
    return _STANDING[kind]


#: phase's filters of an object a line names.
_NAMES_ONE = ("Typed", "Or")


def _target_asked(kind: str, card: dict, link: object) -> object | None:
    """The filter of the target a condition on "it" or "that creature" asks about (CR
    115.1, 608.2c): the one the condition's own instruction names, an "it" through the
    chain (``crosswalk.boosts.named_object``), or, where that instruction names none
    ("if it's a Dwarf, draw a card"), the last one named before it; ``None`` where the
    line targets nothing (a creature that died, a card on top of the library)."""
    at = unit_of(card, link)
    if at is None:
        return None
    unit = at[0].units[at[1]]
    for wrapper in iter_typed_nodes(unit.node):
        cond = holds.unwrapped(getattr(wrapper, "condition", None))
        said = list_field(cond, "conditions") if tag_of(cond) == "And" else [cond]
        if all((holds.turn_asks(part) or ("",))[0] != kind for part in said):
            continue
        own = getattr(wrapper, "effect", None)
        named = named_object(unit, own)
        if tag_of(named) in _NAMES_ONE:
            return named
        earlier = None
        for each in unit.effects:
            if each.node is own:
                break
            if tag_of(target := getattr(each.node, "target", None)) in _NAMES_ONE:
                earlier = target
        return earlier
    return None


def _your_pick(target: object, card: dict, link: object) -> bool:
    """Whether a line's target is a creature of yours: where it says so, and where it
    may be either side's and what the line does to it helps it (Wakandan Royal Guard's
    counter: ``boosts.lands_on_yours``)."""
    from mtg_utils._analysis.links.boosts import card_boost_links, lands_on_yours

    sides = {filter_controller(arm) for arm in holds.filter_arms(target)}
    if sides == {"You"}:
        return True
    return sides == {None} and any(
        one.unit == line_of(link) and (lands_on_yours(one) or _helped(one))
        for one in card_boost_links(card)
    )


def _helped(link: object) -> bool:
    """Whether what a line hands the one creature it names is combat keywords the body
    figures price, and nothing that shrinks it (Éowyn, Lady of Rohan)."""
    from mtg_utils._analysis.links.body_presence import KEYWORD_COLUMNS

    good, one = set(KEYWORD_COLUMNS) - {"defender"}, cast("Any", link)
    return one.who == "one" and bool(one.keywords) and good >= set(one.keywords)


def _shows_the_top(card: dict, link: object) -> bool:
    """Whether a line looks at, reveals or exiles the one card on top of a library, so
    that "that card" is no target ("exile the top card of your library. If that card is
    a Hero card, …": Daredevil, Man Without Fear)."""
    at = unit_of(card, link)
    return at is not None and any(
        tag_of(one.node) in _FROM_THE_TOP
        and fixed_count(getattr(one.node, "count", None)) == 1
        for one in at[0].units[at[1]].effects
    )


def of_the_top(kind: str, card: dict, link: object) -> str:
    """``kind``, what "that card" must be (:data:`having.TARGET`), as what the card on
    top of your library is where the line names no target and shows that one."""
    if not kind.startswith(having.TARGET) or not _shows_the_top(card, link):
        return kind
    if _target_asked(kind, card, link) is not None:
        return kind
    return ON_TOP + kind.removeprefix(having.TARGET)


def on_top(kind: str, asker: str) -> float | None:
    """How often the card on top of your library is of ``kind`` (:data:`ON_TOP`): its
    share of a deck of the sets that play ``asker`` (``draw_impact._arm_share``);
    ``None`` for a kind no file counts in a deck."""
    from mtg_utils._analysis.links.draw_impact import _arm_share

    words = []
    for one in kind.removeprefix(ON_TOP).split(having.AND):
        head, _, name = one.partition(":")
        if one == having.CREATURE:
            words.append("creature")
        elif head in _DECK_WORDS and name:
            words.append(_DECK_WORDS[head] + name)
        else:
            return None
    return _arm_share(tuple(words), asker)


#: What a creature of yours wears that a line of its own asks for: you pick one that
#: does, on the turns you have such a permanent (HIGH: it may be on another).
_WORN = {
    "HasAttachment:Aura": "Subtype:Aura",
    "HasAttachment:Equipment": "Subtype:Equipment",
}


def worn(kind: str, card: dict, link: object) -> str:
    """``kind``, "that creature is equipped" of a creature you pick, as the permanent it
    wears (:data:`_WORN`); any other as it is."""
    held = _WORN.get(kind.removeprefix(having.TARGET), "")
    aimed = held and kind.startswith(having.TARGET)
    pick = aimed and _your_pick(_target_asked(kind, card, link), card, link)
    return held if pick else kind


def _of_the_target(kind: str, card: dict, link: object) -> str:
    """What a condition on a link's TARGET asks: where that target
    (:func:`_target_asked`) is a creature of yours, that you have one of the kind (you
    pick it for that), else the kind itself (:data:`having.TARGET`), the share of the
    creatures it aims at; ``""`` for a colour that settles an "instead", which its
    caster holds the card for (``impact._asked``)."""
    named = kind.removeprefix(having.TARGET)
    if _arm(link) is not None and "HasColor:" in named:
        return ""
    if (top := of_the_top(kind, card, link)) != kind:
        return top
    if not _your_pick(_target_asked(kind, card, link), card, link):
        return kind
    if (one := worn(kind, card, link)) != kind:
        return one
    creature = having.CREATURE in named.split(having.AND)
    return named if creature else f"{having.CREATURE}{having.AND}{named}"


def out_and_named(kind: str, card: dict, link: object, *, others: bool) -> bool:
    """Whether the card that asks is on the battlefield as its line asks for ``kind``
    and may be the one it asks about: not where it is gone by then ("when this creature
    dies"; CR 109.2), nor where the condition (``others``) or the line's target says
    another, or the target must be what the card is not ("target nonlegendary
    enchantment"). Whether it is of the ``kind`` is the caller's question."""
    from mtg_utils._analysis.links.boost_impact import is_named
    from mtg_utils._analysis.links.deaths import _narrowing

    if others or any(
        getattr(link, gone, False) for gone in ("own_death", "graveyard", "from_hand")
    ):
        return False
    if not kind.startswith(having.TARGET):
        return True
    target = _target_asked(kind, card, link)
    arms = holds.filter_arms(target) if target is not None else ()
    return not arms or any(
        "Another" not in filter_predicates(arm)
        and is_named(tuple(_narrowing(arm)), cast("Any", link), card)
        for arm in arms
    )


def brings_its_own(kind: str, card: dict, link: object) -> bool:
    """Whether ``card``'s own text brings what a condition asks for: a permanent of the
    kind it makes, or makes one of yours into (not yet there as the card is cast or
    enters), a permanent it gives up this turn. The average deck's count alone is too
    low for it, and nobody counted more."""
    from mtg_utils._analysis.links.token_counts import gives_kind

    named = kind.removeprefix(holds.NOT)
    if named in holds.GIVEN:
        return fed.gives_its_own(card)
    subtypes = [t for t in named.split(having.AND) if t.startswith("Subtype:")]
    # an outlaw is any of five types (CR 700.12)
    return moment(link) != AS_CAST and any(
        gives_kind(card, arm)
        for one in subtypes
        for arm in one.removeprefix("Subtype:").split("|")
    )


def _drinks(card: dict, link: object) -> bool:
    """Whether ``link`` asks on its player's own turn, of a creature whose
    lifelink gains some life at each attack (CR 702.15b)."""
    at = unit_of(card, link)
    return at is not None and moment(link) == OWN_TURN and fed.gains_as_it_hits(at[0])


def _its_other_half(tokens: tuple[str, ...], card: dict, link: object) -> int | None:
    """The mana value of the creature on the other half of an Adventure (``faces``), if
    what the Adventure lets its player do LATER ("for as long as they remain exiled, you
    may play them if you control a Wizard") asks for what that creature is, cast from
    exile after it (CR 716.3d); ``None`` for any other line."""
    from mtg_utils._analysis.links.deaths import card_meets_narrowing
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    creature = card.get(OTHER_HALF)
    later = getattr(link, "window", "") in ("none", "next_turn", "untyped")
    if not (tokens and later and creature) or stays_as(creature) != "creature":
        return None
    is_one = any(
        card_meets_narrowing(tree, tokens, None, types=True)
        for tree in trees_for(creature)
    )
    return round(printed_value(creature)) if is_one else None


def _of_its_other_arm(kind: str, least: int, card: dict, link: object) -> Gate | None:
    """The gate of "if you control a Glimmer creature" where the ability's other arm
    makes one ("If you don't control a Glimmer creature, create a 1/1 white Glimmer"):
    of its logged uses (:attr:`Gate.own`), those that find one there, made by an earlier
    use of the copy and still out (``boost_impact.token_stay``), or another card's by
    the average deck's count. A second copy's is not in it (LOW). ``None`` for a kind
    any other line brings."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.boost_impact import token_stay
    from mtg_utils._analysis.links.impact import (
        LIMITED,
        arrival_profiles,
        printed_value,
        stays_as,
    )

    at, named = unit_of(card, link), kind.removeprefix(holds.NOT)
    if at is None or least != 1:
        return None
    tree, unit = at[0], at[0].units[at[1]]
    none_there = [
        one
        for one in unit.effects
        if tag_of(one.node) == "Token"
        and (
            holds.turn_asks(effect_wrapper_field(unit.node, one.node, "condition"))
            or ()
        )[:2]
        == (holds.NOT + named, least)
    ]
    counted = own_counts.use(card, f"{tree.name}|{at[1]}")
    gate = Gate(kind, least)
    beside = when(replace(gate, kind=named), printed_value(card), LIMITED, "creature")
    if not none_there or counted is None or not counted.holds or beside is None:
        return None
    copies = arrival_profiles(printed_value(card), LIMITED, stays_as(card))
    out: dict[int, float] = {}
    for _came, turns in copies:
        for turn, weight in turns:
            out[turn] = out.get(turn, 0.0) + weight
    uses = dict(enumerate(counted.uses, start=1))
    used = found = 0.0
    for _came, turns in copies:
        made: dict[int, float] = {}
        for turn, weight in turns:
            its_own = sum(
                many * dict(token_stay(then, LIMITED, one_turn=False)).get(turn, 0.0)
                for then, many in made.items()
            )
            there = 1 - (1 - its_own) * (1 - beside(turn))
            each = min(1.0, uses.get(turn, 0.0) / out[turn]) if out[turn] else 0.0
            made[turn] = each * (1 - there)
            used, found = used + weight * each, found + weight * each * there
    share = found / used if used else 0.0
    return replace(gate, own=1 - share if kind != named else share)


def _of_its_other_door(kind: str, least: int, card: dict, link: object) -> Gate | None:
    """The gate of "if you control a Demon" on a door of a Room whose OTHER door makes
    one: of this line's logged uses (:attr:`Gate.own`), those on a turn such a token
    stands. Made by that door's own count and staying as a made token does: where this
    door was open first (``faces.OtherDoor.after``), from the turn it comes; where it
    opened second (``before``), on the share of those of earlier turns still there.
    "If you don't" has the rest of them. Another card's Demon is not in it (LOW).
    ``None`` where the other door makes none."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.boost_impact import token_stay
    from mtg_utils._analysis.links.impact import body_use_turns
    from mtg_utils._analysis.links.token_bodies import AVERAGE, card_token_body_links
    from mtg_utils._analysis.links.token_counts import is_named as is_token_named

    at, other = unit_of(card, link), cast("Any", card.get(OTHER_DOOR))
    named = kind.removeprefix(holds.NOT)
    tokens = tuple(t for t in named.split(having.AND) if t != having.CREATURE)
    if at is None or other is None or least != 1 or not tokens:
        return None
    counted = own_counts.use(card, f"{at[0].name}|{at[1]}")
    if counted is None or not counted.holds:
        return None
    makes = [
        made
        for made in card_token_body_links(other.card)
        if made.source != AVERAGE
        and not made.one_turn
        and is_token_named(other.card, made, tokens)
    ]
    if not makes:
        return None
    reaches = other.board.reaches
    there = dict.fromkeys(range(len(reaches)), 0.0)
    left, came_before = dict(there), dict(there)
    for made in makes:
        for came, many in body_use_turns(other.card, made, other.board):
            for turn, weight in token_stay(came, other.board, one_turn=False):
                there[turn] += many * weight
                if turn > came:
                    left[turn] += many * weight
                    came_before[turn] += many * reaches[turn] / reaches[came]
    uses = [(turn, n) for turn, n in enumerate(counted.uses, start=1) if n]
    found = 0.0
    for turn, n in uses:
        second = n * other.before
        alive = left[turn] / came_before[turn] if came_before[turn] else 0.0
        found += min(n - second, other.after * there[turn]) + second * alive
    share = found / sum(n for _turn, n in uses)
    return Gate(kind, least, own=share if kind == named else 1 - share)


_ENTERS, _ONE_OF_YOURS = "triggered:enters", ("one", "yours")


def _in_its_own_role(kind: str, least: int, card: dict) -> Gate | None:
    """The gate of "if you control an enchanted creature" on a card that puts a Role (an
    Aura token) on one of yours as it enters: over its turns, that there was one to put
    it on (``boost_impact.pick_reach``) and that this one is still there as the turn
    begins (CR 704.5m: the Role goes with it). Another card's Aura is not in it (LOW).
    ``None`` for a card that puts none."""
    from mtg_utils._analysis.links.boost_impact import card_boost_links, pick_reach
    from mtg_utils._analysis.links.impact import (
        LIMITED,
        _own_stay,
        arrival_profiles,
        printed_value,
        stays_as,
    )

    if least != 1 or f"{holds.WEARS}:Aura" not in kind.split(having.AND):
        return None
    roles = [
        one
        for one in card_boost_links(card)
        if one.token
        and one.delivery == _ENTERS
        and (one.who, one.side) == _ONE_OF_YOURS
    ]
    if not roles:
        return None
    turns = found = 0.0
    for came, out in arrival_profiles(printed_value(card), LIMITED, stays_as(card)):
        put = pick_reach(roles[0], card, LIMITED, came)[0]
        for turn, weight in out:
            if turn > came:
                stays = _own_stay(LIMITED, "creature", turn - 1 - came, came)
                turns, found = turns + weight, found + weight * put * stays
    return Gate(kind, least, own=found / turns) if turns else None


#: The zone a card leaves, as phase names it.
_YARD = "Graveyard"
#: A card of yours left your graveyard this turn, and the event others' cards bring.
LEFT_YOUR_YARD = "left your graveyard this turn"
_LEAVES_A_YARD = "leaves a graveyard"


def _what_its_damage_leaves(card: dict, link: object) -> Gate | None:
    """The gate of "if a player is dealt damage this way" where the damage of the same
    line has ONE target (CR 115.4): the use that kills a creature hits no player, so the
    condition holds on no more than what the line's own removal leaves
    (``impact.left_for_a_player``). ``None``, so the one condition value, where the line
    deals no such damage, more than one, or an amount its words do not number."""
    from mtg_utils._analysis.links.deaths import card_death_links
    from mtg_utils._analysis.links.impact import held_for_its_size, of_creatures

    at = unit_of(card, link)
    kills = [
        of_creatures(one)
        for one in card_death_links(card)
        if one.route == "damage" and at is not None and unit_of(card, one) == at
    ]
    if len(kills) != 1 or kills[0].reach != "one" or kills[0].targets != 1:
        return None
    [kill] = kills
    if kill.amount is None:
        return None
    held = held_for_its_size(card, kill)
    return Gate(rare_conditions.PLAYER_HIT, first=(kill, held))


def _left_as_it_came(cond: object, card: dict, link: object) -> Gate | None:
    """The gate of "if a card left your graveyard this turn" at a step of each own turn
    of a card that takes one out as it enters: on the turn it came as often as that
    line's logged uses had one to take (:attr:`Gate.own`), on each later one at the
    event's counted step. ``None`` for a condition that asks more, and for a card none
    of whose own lines brings it."""
    from mtg_utils._analysis.links import how_often, own_counts
    from mtg_utils._analysis.links.impact import (
        LIMITED,
        arrival_profiles,
        printed_value,
        stays_as,
    )

    asked = cast("Any", holds.unwrapped(cond))
    moved = getattr(getattr(asked, "lhs", None), "qty", None)
    if (
        tag_of(moved) != "ZoneChangeCountThisTurn"
        or getattr(moved, "from_", None) != _YARD
        or getattr(asked, "comparator", "") != "GE"
        or fixed_count(getattr(asked, "rhs", None)) != 1
        or getattr(link, "delivery", "") != "triggered:phase"
        or (at := unit_of(card, link)) is None
    ):
        return None
    tree, logged = at[0], own_counts.of(card)
    takes = [
        own_counts.use(card, f"{tree.name}|{index}")
        for index, unit in enumerate(tree.units)
        if is_self_enters_trigger(unit)
        and any(getattr(one.node, "origin", None) == _YARD for one in unit.effects)
    ]
    counted = [one for one in takes if one is not None and one.holds]
    if logged is None or not counted:
        return None
    taken = min(1.0, sum(sum(one.uses) for one in counted) / sum(logged.casts))
    others = how_often.Event(row=_LEAVES_A_YARD, once=True)
    out = left = 0.0
    for came, turns in arrival_profiles(printed_value(card), LIMITED, stays_as(card)):
        for turn, weight in turns:
            seldom = how_often.on_turn(others, LIMITED, turn)[0]
            there = 1 - (1 - seldom) * (1 - (taken if turn == came else 0.0))
            out, left = out + weight, left + weight * there
    return Gate(LEFT_YOUR_YARD, own=left / out if out else 0.0)


def _of_its_holders(kind: str, least: int, looked: str, card: dict) -> float | None:
    """How often the decks that hold ``card`` meet a condition no line of its log shows,
    where that is counted (:attr:`Gate.own`): a hand of ``least`` cards or fewer as a
    card is drawn ("If you would draw a card while you have no cards in hand")."""
    from mtg_utils._analysis.links import own_counts

    if kind != holds.HAND or looked != AT_THE_START:
        return None
    return own_counts.small_hand(card, least)


#: What an event's creature was, looked back at as it left the battlefield (CR 603.10a).
_WAS_ATTACKING = f"{having.TARGET}Attacking"


def _of_the_price_alone(cond: object, card: dict, link: object) -> bool:
    """Whether what a cost gave up is asked where no count of your permanents answers:
    of a card discarded for it ("if the discarded card wasn't a land card")."""
    leaves = terms.condition_leaves(holds.unwrapped(cond))
    if not any(tag_of(one) == "CostPaidObjectMatchesFilter" for one in leaves):
        return False
    at = unit_of(card, link)
    costs = () if at is None else at[0].units[at[1]].costs
    return any(tag_of(cost.node) == "Discard" for cost in costs)


#: "If this is the first time this ability has resolved this turn", on a trigger on a
#: kind of permanent of yours entering: this and the kind (``draws.watched_kind``).
FIRST_TIME = "first time this turn:"


def _first_of_its_turn(cond: object, card: dict, link: object) -> Gate | None:
    """The gate of :data:`FIRST_TIME`; ``None`` for any other condition."""
    from mtg_utils._analysis.links.draws import watched_kind

    if tag_of(cond) != "AbilityUseCountThisTurn" or getattr(cond, "n", None) != 1:
        return None
    at = unit_of(card, link)
    kind = watched_kind(at[0].units[at[1]]) if at is not None else ""
    return Gate(FIRST_TIME + kind) if kind else None


def _gate(cond: object, card: dict, link: object) -> Gate | None:
    """The gate of a typed condition as ``link`` asks it; ``None`` where ``holds`` names
    none or no file answers it."""
    from mtg_utils._analysis.links.boost_impact import is_named
    from mtg_utils._analysis.links.impact import LIMITED, printed_value, stays_as

    asks = holds.turn_asks(cond)
    if asks is None and (first := _first_of_its_turn(cond, card, link)) is not None:
        return first
    if asks is None:
        return _left_as_it_came(cond, card, link)
    if _of_the_price_alone(cond, card, link):
        return None
    kind, least, others = asks
    if kind == LEVEL:
        return level_gate(card, least)
    if kind == _WAS_ATTACKING and _yours_leaves(link, card):
        # "whenever another creature you control dies, draw a card if it was attacking"
        # (Garna, Bloodfist of Keld): your creatures attack on your own turn (CR
        # 508.1a), so no more often than the part of their leavings your turn has (HIGH)
        return Gate(holds.YOUR_TURN, when=AS_YOURS_LEAVES)
    may_be_it = out_and_named(kind, card, link, others=others)
    if kind == rare_conditions.DECLINED:
        # whether an offer is taken up is the outcome record's: it weighs both arms
        return None
    if kind == rare_conditions.PLAYER_HIT:
        return _what_its_damage_leaves(card, link)
    if kind.startswith(having.TARGET):
        kind = _of_the_target(kind, card, link)
        if not kind:
            return None
    if not (kind := asked_by(kind, card)):
        return None
    stays = stays_as(card)
    afar = getattr(link, "graveyard", False) or getattr(link, "from_hand", False)
    out = stays == "creature" and getattr(link, "delivery", "") != "spell" and not afar
    if brings_its_own(kind, card, link):
        return _of_its_other_arm(kind, least, card, link)
    if (door := _of_its_other_door(kind, least, card, link)) is not None:
        return door
    if (role := _in_its_own_role(kind, least, card)) is not None:
        return role
    static = getattr(link, "delivery", "") == "static"
    if kind.endswith(holds.ITS_TAPPED) and (static or not out):
        return None  # an attack taps a creature on its own turn: nothing else is read
    named = kind.removeprefix(holds.NOT)
    tokens = tuple(t for t in named.split(having.AND) if t != having.CREATURE)
    its_own = out and is_named(tokens, cast("Any", link), card)
    itself = may_be_it and out and (not tokens or its_own)
    if kind == having.GAINED:
        itself = out and least == 1 and _drinks(card, link)
    kind = standing(kind, least, others=others, itself=its_own)
    kind, least = whose_attack(kind, least, link, card)
    asked_at = looked_at(link, kind)
    if asked_at == BOTH and named == holds.YOUR_TURN and _yours_leaves(link, card):
        asked_at = AS_YOURS_LEAVES
    if asked_at == AS_IT_DIES and others:
        least += 1
    half = None if itself else _its_other_half(tokens, card, link)
    gate = Gate(
        kind,
        least,
        mana=half or 0,
        when=as_it_is_paid(asked_at, kind, card, out=out),
        out=out,
        itself=itself or half is not None,
        asker=str(card.get("name") or "") if kind.startswith(ON_TOP) else "",
        own=_of_its_holders(kind, least, asked_at, card),
    )
    if named == holds.THEIR_OWN_TURN and gate.when != ITS_EVENT:
        return None  # whose it is only the event's own rate says
    read = when(gate, printed_value(card), LIMITED, stays)
    return None if read is None else gate


def _stated(node: object) -> list[object]:
    """Every condition typed on ``node`` or on an effect inside it, each once; one
    inside another is that one's own, and one of a repeat ("Then if an opponent controls
    more lands than you, repeat this process once": Claim Jumper) gates the next pass
    alone."""
    found: list[object] = []

    def walk(one: object) -> None:
        if isinstance(one, (list, tuple)):
            for part in one:
                walk(part)
        elif isinstance(one, TypedMirrorNode):
            for name in (f.name for f in fields(one)):
                value = getattr(one, name, None)
                if name == "condition" and isinstance(value, TypedMirrorNode):
                    if value not in found:
                        found.append(value)
                elif name != "repeat_until":
                    walk(value)

    walk(node)
    return found


def _over_all(node: object, count: int) -> object | None:
    """The condition of the outermost node on ``node`` that states one, where all
    ``count`` conditions are on it or inside it."""
    for one in iter_typed_nodes(node):
        cond = getattr(one, "condition", None)
        if isinstance(cond, TypedMirrorNode):
            return cond if len(_stated(one)) == count else None
    return None


#: What a sentence asks of an offer made before it: "if you do", followed as printed
#: (CR 608.2c), and "when you do", a reflexive trigger (CR 603.12).
_OF_AN_OFFER = frozenset({"EffectOutcome", "WhenYouDo"})
_PLAYER_DID = "ScopedPlayerMatches"


def _of_an_offer(cond: object) -> bool:
    """Whether a condition asks only whether an offer before it was taken up
    (:data:`_OF_AN_OFFER`), or whether its player did as the line told them ("If you
    search your library this way, shuffle")."""
    done = getattr(cond, "filter", None) if tag_of(cond) == _PLAYER_DID else None
    return tag_of(cond) in _OF_AN_OFFER or tag_of(done) == "PerformedActionThisWay"


def does(link: object, effect: object) -> bool:
    """Whether ``effect`` is the instruction ``link`` reads, by its verb and, of a
    token, by its name (a Treasure's mana) or whether it is a creature."""
    from mtg_utils._analysis.links.bodies import BodyLink, MadeBodyLink

    made = next(iter(getattr(link, "body_effects", ())), "Token")
    verb = str(getattr(link, "verb", made)).partition("/")[0]
    if tag_of(effect) != "Token" or verb != "Token":
        named = tag_of(effect) == "Token" and getattr(effect, "name", None) == verb
        return named or (tag_of(effect) == verb and _puts_it_there(link, effect))
    creature = "Creature" in map(str, list_field(effect, "types"))
    return creature == isinstance(link, (BodyLink, MadeBodyLink))


def _puts_it_there(link: object, effect: object) -> bool:
    """Whether a card moved goes where ``link`` counts it: a card drawn to the hand, a
    permanent that enters to the battlefield."""
    from mtg_utils._analysis.links.draws import DrawLink
    from mtg_utils._analysis.links.enters import EnterLink

    if tag_of(effect) != "ChangeZone":
        return True
    to = str(getattr(effect, "destination", ""))
    if isinstance(link, DrawLink):
        return to == "Hand"
    return to == "Battlefield" if isinstance(link, EnterLink) else True


def _of_the_clauses(node: object) -> frozenset[int]:
    """The clauses of a line's own text (ids): its first, each later one, each mode and
    each other arm; not those of an ability it gives or of one it sets up for later."""
    found: set[int] = set()
    left = [getattr(node, "execute", None) or node]
    while left:
        one = left.pop()
        if isinstance(one, TypedMirrorNode) and id(one) not in found:
            found.add(id(one))
            left += [
                getattr(one, name, None) for name in ("sub_ability", "else_ability")
            ]
            left += list_field(one, "mode_abilities")
    return frozenset(found)


def _on_its_way(
    tree: ConceptTree, index: int, link: object
) -> tuple[list[object], bool] | None:
    """(the typed conditions between a line's event and the instruction ``link`` reads,
    whether they are all it waits on): the line's own, those of its own sentence, and
    those of the offer an "if you do" asks about. What a LATER sentence asks is none of
    them ("draw a card if you control a creature with a counter on it. If you don't draw
    a card this way, ...": the draw asks the counter alone). ``None`` where no one
    instruction is the link's, where nothing stands before it (it waits on its arm, or
    on a word no condition types), or it sits in an arm its outcome record weighs."""
    unit = tree.units[index]
    clauses = _of_the_clauses(unit.node)
    ways = [
        _way_to(tree, unit, effect, clauses)
        for effect in iter_typed_nodes(unit.node)
        if does(link, effect)
    ]
    if not ways or None in ways or any(way != ways[0] for way in ways):
        return None
    return ways[0] if ways[0] and ways[0][0] else None


def _way_to(
    tree: ConceptTree, unit: AbilityUnit, effect: object, clauses: frozenset[int]
) -> tuple[list[object], bool] | None:
    """:func:`_on_its_way` of one instruction of a line."""
    chain = gating_wrappers(unit.node, effect)
    site = terms.site(tree, effect)
    if site is None or not chain.wrappers:
        return None
    if any(id(one) not in clauses for one in chain.wrappers):
        return None
    # "activate only if ..." stands before every instruction of its line (CR 602.1b)
    asked = list(restricting_conditions(unit.node))
    inside = list_field(effect, "static_abilities")
    halves = counters_or_body(unit) or ()
    for owner in (unit.node, *reversed(chain.wrappers), *inside):
        cond = getattr(owner, "condition", None)
        if not isinstance(cond, TypedMirrorNode) or _of_an_offer(cond):
            continue
        if effect in halves and getattr(owner, "effect", None) is effect:
            continue  # which of the two halves happens is the choice of the target
        if tag_of(cond) == "Not" and _of_an_offer(getattr(cond, "condition", None)):
            return None
        asked.append(cond)
    alone = not any(c.leaf == terms.UNREAD_CONDITION for c in site.record.conditions)
    if terms.after_is_condition(site):
        offer = _offer_free_but_for_its_condition(tree, unit, site.record.after)
        before = None if offer is None else _way_to(tree, unit, offer, clauses)
        if before is None:
            alone = False
        else:
            asked += before[0]
            alone = alone and before[1]
    return [cond for n, cond in enumerate(asked) if cond not in asked[:n]], alone


def _offer_free_but_for_its_condition(
    tree: ConceptTree, unit: AbilityUnit, after: terms.After | None
) -> object | None:
    """The instruction an "if you do" asks about, where that instruction stands under a
    typed condition and asks nothing beside it: your own "you may" (a free choice, the
    owner's ruling G62) or no offer at all, what it gives up priced as a cost ("If you
    control a Raccoon, you may discard a card. If you do, draw a card"; CR 118.12)."""
    if after is None or after.on is None or after.waits_on != "conditional_option":
        return None
    if after.relation not in ("did", "when_did"):
        return None
    told = terms.terms(tree)
    if not terms.option_deciders(told.get(after.on)) <= {"you"}:
        return None
    every = [n for n in iter_typed_nodes(unit.node) if told.key_of(n) == after.on]
    given = told.given_with.get(after.on, ())
    if any(tag_of(one) == "Reveal" for one in every):
        # showing a card looked at gives nothing up, nor does the mana it brings
        given = [
            p
            for p in given
            if p.what != "reveal_behold"
            and (p.what != "mana" or p.surface != "mandatory")
        ]
    return every[0] if every and all(map(terms.priced_on_resolution, given)) else None


def _waits_on_another(tree: ConceptTree, index: int) -> bool:
    """Whether an instruction of the unit waits on a payment, another's choice or a
    clause nobody typed: a condition beside the typed ones."""
    told, unit = terms.terms(tree), tree.units[index]
    return any(
        terms.after_is_condition(terms.site_of(tree, key))
        or any(c.leaf == terms.UNREAD_CONDITION for c in record.conditions)
        for key, record in told.items()
        if (key.origin, key.unit) == (unit.origin, unit.index)
    )


def _of_what_it_gives(unit: AbilityUnit, link: object) -> tuple[Gate, ...]:
    """What an "if they do" asks where the instruction before it gives an opponent one
    of your creatures of a kind ("Target opponent gains control of target Horse you
    control. If they do, ... create three Treasure tokens"): one of that kind of yours,
    without which the mode cannot be chosen (CR 700.2b)."""
    option = getattr(link, "option", None)
    if option is None or not getattr(link, "conditional", False):
        return ()
    modes = list_field(getattr(unit.node, "execute", unit.node), "mode_abilities")
    given = getattr(dict(enumerate(modes)).get(option.option), "effect", None)
    target = getattr(given, "target", None)
    if tag_of(given) != "GiveControl" or getattr(target, "controller", None) != "You":
        return ()
    kinds = sorted(filter_subtypes(target))
    return (Gate(f"Subtype:{kinds[0]}", out=True),) if len(kinds) == 1 else ()


def unit_gates(
    card: dict, tree: ConceptTree, index: int, link: object
) -> tuple[tuple[Gate, ...], bool]:
    """(the gates in what a line's link waits for, whether they are all it asks): what
    stands on the way to its own instruction (:func:`_on_its_way`), its parts all asked
    together. Where no one instruction is found, the one condition the unit states, on
    the whole line or on one effect of it; of several, the one that gates the others."""
    node = tree.units[index].node
    if given := _of_what_it_gives(tree.units[index], link):
        return given, True
    way = _on_its_way(tree, index, link)
    to_use = [] if way else list(restricting_conditions(node))
    stated = way[0] if way else _stated(node) or to_use
    counted = getattr(link, "own_use", None)
    if counted is not None and counted.holds:
        # the line's own count holds the line's own condition (``own_counts.on``)
        of_the_line = conditions_of_the_line(tree.units[index])
        stated = [cond for cond in stated if cond not in of_the_line]
    offered = counted is not None and counted.accepted is not None
    alone = offered or (way[1] if way else not _waits_on_another(tree, index))
    if (
        not way
        and len(stated) > 1
        and (over := _over_all(node, len(stated))) is not None
    ):
        # one that gates every other: what waits on a later one waits on it too, and an
        # "if you do" among them is a condition only where :func:`_waits_on_another`
        # (what a line used again gives up each time is ``paid``'s: one chance, once)
        alone = alone and all(c is over or _of_an_offer(c) for c in stated)
        stated = [over]
    if not stated or (len(stated) > 1 and not way):
        return (), False
    found = [_gate(part, card, link) for part in _parts(stated)]
    first = _parts(list(restricting_conditions(node)))
    found = [
        replace(gate, to_use=True) if gate and part in first else gate
        for part, gate in zip(_parts(stated), found, strict=True)
    ]
    gates = tuple(dict.fromkeys(g for g in found if g is not None))
    if getattr(link, "verb", "") == _SEARCHED:
        # a card searched for is its player's pick, no card off the top (CR 701.23a)
        gates = tuple(g for g in gates if g.kind != holds.LAND_REVEALED)
    return gates, alone and None not in found


def _parts(stated: Sequence[object]) -> list[object]:
    """Every single thing ``stated`` asks, once: an "and" part by part, unless its
    parts are answered together (``rare_conditions.asks``: an instant and a sorcery in
    your graveyard), less a mode picked as the permanent entered (a free choice,
    ``terms.MODE_AS_ENTERED``) and less that there is a target at all, beside what the
    target must be."""
    said: list[object] = []
    for cond in stated:
        asked = holds.unwrapped(cond)
        apart = tag_of(asked) == "And" and rare_conditions.asks(asked) is None
        every = list_field(asked, "conditions") if apart else [asked]
        said += [part for part in every if part not in said]
    if any(tag_of(part) == "TargetMatchesFilter" for part in said):
        said = [part for part in said if tag_of(part) != "HasObjectTarget"]
    return [part for part in said if tag_of(part) not in terms.MODE_AS_ENTERED]


def conditions_of_the_line(unit: AbilityUnit) -> tuple[object, ...]:
    """The conditions without which the whole ability is never used, so never logged:
    the "if" right after a trigger's event (CR 603.4), an "activate only if"
    (CR 602.5). What an effect asks as it resolves is not among them."""
    stated = getattr(unit.node, "condition", None) if unit.origin == "trigger" else None
    asked = [stated] if isinstance(stated, TypedMirrorNode) else []
    return (*asked, *restricting_conditions(unit.node))


def asked_to_use(link: object, card: dict) -> bool:
    """Whether an "activate only if" stands before the ability ``link`` reads."""
    at = unit_of(card, link)
    if at is None:
        return False
    return any(True for _ in restricting_conditions(at[0].units[at[1]].node))


def uncounted_to_use(link: object, card: dict) -> bool:
    """Whether the ability ``link`` reads asks "activate only if" something no file
    counts, so the one condition value stands for it."""
    at = unit_of(card, link)
    if at is None:
        return False
    asked = _parts(list(restricting_conditions(at[0].units[at[1]].node)))
    return any(_gate(part, card, link) is None for part in asked)


def uncounted(link: object, card: dict) -> tuple[object, ...]:
    """The parts of what ``link`` waits for that no reader here answers, so that the one
    condition value stands for each."""
    at = unit_of(card, link)
    if at is None:
        return ()
    way = _on_its_way(*at, link)
    stated = way[0] if way else _stated(at[0].units[at[1]].node)
    return tuple(part for part in _parts(stated) if _gate(part, card, link) is None)


def _makes_an_offer(node: object) -> bool:
    """Whether something ``node`` does is a player's to take or leave ("you may"; of a
    card in a hand shown, "you may choose")."""
    return any(
        getattr(one, name, None) is True
        for one in iter_typed_nodes(node)
        for name in ("optional", "choice_optional")
    )


#: The activation restrictions that name a state its permanent is in: a level
#: (CR 717.2a, 711.2a), counters enough (CR 722.2a), a solved Case (CR 702.169d).
_STATES = frozenset(
    {"ClassLevelIs", "CounterThreshold", "IsSolved", "LevelCounterRange"}
)


def _asked_as_it_resolves(link: object, card: dict) -> bool:
    """Whether what ``link`` reads still waits on something once its ability was used
    and logged: a condition of its own sentence, an offer nobody counted, or a
    condition phase typed nowhere, which nothing says the count holds. Where the share
    of a "you may" that was taken is counted, that share holds its "if you do"; one
    that follows no offer (The Misty Mountains Cold's hangs on four Treasures) stays
    asked, and no share is counted for it. An offer no reader takes for a condition
    ("you may pay 2 life. If you do, draw a card": :func:`_waits_on_another`) is none
    here either, so beside it the line's own condition is all there was (Sanguine
    Spy)."""
    one = cast("Any", link)
    at = unit_of(card, link)
    if at is None:
        return True
    if one.delivery == "triggered:classlevelgained":
        return False
    if (asks := getattr(one, "asks", ())) and asks[0] in getattr(
        one, "watch_narrowed", ()
    ):
        # the kind whose own attack set the line off (``boosts._held_kind``): without
        # one of them it is never logged
        return False
    tree, index = at
    unit = tree.units[index]
    offered = _waits_on_another(tree, index)
    if offered and one.own_use.accepted is None:
        return True
    of_the_line = conditions_of_the_line(unit)
    restrictions = list_field(unit.node, "activation_restrictions")
    offers = _makes_an_offer(unit.node)
    taken = one.own_use.accepted is not None and offers
    states = any(tag_of(r) in _STATES for r in restrictions)
    if _paid_for_what_it_is(unit):
        return False
    if not (of_the_line or offered or taken or states):
        return True
    left = [
        cond
        for cond in _stated(unit.node)
        if cond not in of_the_line and not (offers and tag_of(cond) in _OF_AN_OFFER)
    ]
    done = [part for part in iter_typed_nodes(unit.node) if does(link, part)]
    return bool(left) and (
        not done
        or any(
            getattr(wrapper, "condition", None) in left
            for part in done
            for wrapper in gating_wrappers(unit.node, part).wrappers
        )
    )


def _paid_for_what_it_is(unit: AbilityUnit) -> bool:
    """Whether ``unit`` is an ability with a price that does nothing but where its own
    card is what it asks ("{1}{B}: If this creature is a Cleric, put a deathtouch
    counter on it ..."): its player sees that before they pay, and nobody pays for
    nothing, so every logged use met it."""
    asked = _stated(unit.node)
    return (
        unit.kind == "Activated"
        and bool(asked)
        and all(tag_of(cond) == _ITS_OWN_CARD for cond in asked)
        and all(
            any(
                getattr(wrapper, "condition", None) in asked
                for wrapper in gating_wrappers(unit.node, one.node).wrappers
            )
            for one in unit.effects
        )
    )


#: phase's condition on what the ability's own card is as it resolves.
_ITS_OWN_CARD = "SourceMatchesFilter"

#: What a family's link says of the condition its number counts by itself (several of a
#: kind, a cast from another zone), as it stands once the line's own count holds it.
_MET = {"threshold": None, "cast_elsewhere": False}


def asks_before_its_use(link: object, card: dict) -> bool:
    """Whether the condition on ``link``, one with its line's own count on it, is the
    line's own, without which it is never used and logged."""
    one = cast("Any", link)
    return bool(one.conditional) and not _asked_as_it_resolves(link, card)


def held_by_its_count[L](link: L, card: dict) -> L:
    """``link``, with its line's own count on it (``own_use``), read past what the count
    holds: the row of its event, the line's own condition and the gates that answer it.
    What its effect asks as it resolves is asked again by itself; a growth by its own
    uses (:func:`by_its_uses`) and the arm an "instead" picks stay."""
    one = cast("Any", link)
    names = {f.name for f in fields(one)}
    if "rate_event" in names:
        one = replace(one, rate_event="")
    waits = getattr(one, "waits_for", ())
    if waits and (at := unit_of(card, link)) is not None:
        # a price was there at every use it counts
        price = _one_to_pay(at[0].units[at[1]], card, link)
        waits = tuple(gate for gate in waits if gate != price)
        one = replace(one, waits_for=waits)
    if any(arm.kind in ("instead", "otherwise") for arm in getattr(one, "branch", ())):
        return one
    if any(g.kind == GROWING for g in waits):
        return one
    if not (one.conditional or waits):
        # (an Equipment's trigger is worded as one that waits for the creature it is on)
        words = getattr(one, "unpriced", ())
        if _A_CONDITION not in words:
            return one
        return replace(one, unpriced=tuple(w for w in words if w != _A_CONDITION))
    if "waits_for" in names:
        one = replace(one, waits_for=())
    if _asked_as_it_resolves(one, card):
        return on(replace(one, conditional=True), card)
    met = {name: value for name, value in _MET.items() if name in names}
    return replace(_past(one), **met)


def unit_of(card: dict, link: object) -> tuple[ConceptTree, int] | None:
    """The tree and the index of the one unit ``link`` reads: its ``unit`` (a token
    link's ``made_in``), or, for a removal link, the one its ``ability`` key names.
    Where several share the key (all an Aura does to its creature, the abilities paid
    with the tap or with the card itself), the link's own place on the key's face says
    which."""
    from mtg_utils._analysis.links.deaths import ability_key

    trees = trees_for(dict(card))
    named = str(getattr(link, "unit", "") or getattr(link, "made_in", ""))
    if "|" in named:
        face, _, index = named.rpartition("|")
        tree = next((t for t in trees if t.name == face), None)
        if tree is None or not index.isdigit() or int(index) >= len(tree.units):
            return None
        return tree, int(index)
    key = getattr(link, "ability", "")
    found = [
        (tree, n)
        for tree in trees
        for n, unit in enumerate(tree.units)
        if key and ability_key(tree, n, unit) == key
    ]
    at = getattr(link, "unit_index", -1)
    if at < 0 and (place := str(getattr(link, "instruction", "")).split("|")[1:2]):
        at = int(place[0])  # ``terms.TermsKey``: the unit's index in the tree
    if len(found) != 1 and key and at >= 0:
        face = key.partition("|")[0]
        found = [(t, at) for t in trees if t.name == face and at < len(t.units)]
    return found[0] if len(found) == 1 else None


def _arm(link: object) -> Branch | None:
    """The exclusive outcome a typed condition picks that ``link`` sits in."""
    arms = [
        one
        for one in getattr(link, "branch", ())
        if one.kind in ("instead", "otherwise") and one.held is None and not one.asks
    ]
    return arms[0] if len(arms) == 1 else None


def in_an_arm(link: object) -> bool:
    """Whether ``link`` sits in one of the arms a typed condition picks between."""
    return _arm(link) is not None


def unit_named(card: dict, name: str) -> AbilityUnit | None:
    """The ability unit a family's link names (``<face>|<index>``)."""
    face, _, index = name.rpartition("|")
    tree = next((t for t in trees_for(dict(card)) if t.name == face), None)
    if tree is None or not index.isdigit() or int(index) >= len(tree.units):
        return None
    return tree.units[int(index)]


def line_of(link: object) -> str:
    """The ability unit a link names, a token maker's by its own field."""
    return str(getattr(link, "unit", "") or getattr(link, "line", ""))


def beside_the_cast(
    link: Any,  # noqa: ANN401 - any family's link
    card: dict,
) -> Gate | None:
    """The price beside the cast that ``link``'s own condition waits for, the colours
    the card's cost asks left out; none for an amount of the X paid (its levels hold
    the turns nothing is left)."""
    if not link.conditional or link.delivery != "triggered:enters":
        return None
    if getattr(link, "condition", "") not in ("", *PAID_THEN):
        return None
    unit = unit_named(card, line_of(link))
    if unit is None:
        return None
    if "x" in (getattr(link, "amount_kind", ""), getattr(link, "amount", "")):
        return None
    gate = paid_beside(unit)
    own = set(str(card.get("mana_cost") or ""))
    return gate and replace(
        gate, colours=tuple(one for one in gate.colours if one not in own)
    )


@dataclass(frozen=True)
class _Standing:
    """A static, or a replacement, as what asks for a condition."""

    card: str
    delivery: str = "static"


def while_it_stands(
    card: dict, tree: ConceptTree, unit: AbilityUnit, board: Board
) -> When | None:
    """The chance, on each own turn ``card`` is out, that all a static line of it, or a
    replacement, asks for stands ("As long as this Class is level 3 or higher");
    ``None`` for a line of any other kind, where no file answers a part, and for one
    that asks whose turn it is ("during each of your turns, you may cast"), which is
    when it is used and no state that comes and goes. Beside a tax's "unless you pay",
    the state alone is asked."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    if unit.origin not in ("static", "replacement"):
        return None
    asker, value, stays = _Standing(tree.name), printed_value(card), stays_as(card)
    asked = [
        _gate(part, card, asker)
        for part in _parts(_stated(unit.node))
        if tag_of(part) != "UnlessPay"
    ]
    if any(holds.YOUR_TURN in gate.kind for gate in asked if gate):
        return None
    found = [when(gate, value, board, stays) if gate else None for gate in asked]
    if not found or None in found:
        return None
    return lambda turn: math.prod(cast("When", there)(turn) for there in found)


def offered(link: Any, card: dict) -> Gate | None:  # noqa: ANN401 - any family's link
    """What its player may do as the line resolves, where that is all ``link``'s own
    condition waits for and a file counts its chance: a forage (CR 701.61a: "When this
    creature enters, you may forage. If you do, draw a card"), a creature type beheld
    (CR 701.4a)."""
    from mtg_utils._analysis.links.ways import given

    unit = unit_named(card, line_of(link)) if link.conditional else None
    if unit is None or not set(map(tag_of, _stated(unit.node))) <= _OF_AN_OFFER:
        return None
    asked = [c.node for c in unit.effects if tag_of(c.node) in ("PayCost", "Behold")]
    if len(asked) != 1:
        return None
    if tag_of(asked[0]) == "PayCost":
        paid = _is_a_forage(getattr(asked[0], "cost", None))
        return Gate(FORAGE) if paid else None
    kinds = filter_subtypes(getattr(asked[0], "filter", None))
    row = BEHELD + "+".join(kinds)
    return Gate(row) if row in given() else None


def _is_a_forage(cost: object) -> bool:
    """Whether a price is "exile three cards from your graveyard or sacrifice a
    Food"."""
    arms = {tag_of(arm): arm for arm in list_field(cost, "costs")}
    if tag_of(cost) != "OneOf" or set(arms) != {"Exile", "Sacrifice"}:
        return False
    yard = arms["Exile"]
    three = getattr(yard, "count", None) == holds.FORAGED
    food = filter_subtypes(getattr(arms["Sacrifice"], "target", None)) == ("Food",)
    return food and three and getattr(yard, "zone", None) == "Graveyard"


def pumped_dies(
    link: Any,  # noqa: ANN401 - any family's link
    card: dict,
) -> Gate | None:
    """The death this turn that ``link``'s own condition waits for, of a creature the
    same ability pumps (its player's own, then: Felonious Rage), looked at on your own
    turn alone for an attack's trigger and a sorcery."""
    from mtg_utils._analysis.links.boosts import card_boost_links
    from mtg_utils._analysis.links.deaths import instructions

    unit = unit_named(card, line_of(link)) if link.conditional else None
    if unit is None or not any(
        waits_on_the_named_death(unit.node, node)
        for _cnode, node in instructions(unit.effects)
    ):
        return None
    pumps = [
        one
        for one in card_boost_links(card)
        if one.unit == line_of(link) and one.held == "turn" and (one.power or 0) > 0
    ]
    if not pumps or not all(one.side in ("yours", "either") for one in pumps):
        return None
    slow = "Sorcery" in str(card.get("type_line"))
    own = slow or pumps[0].delivery == "triggered:attacks"
    return Gate(PUMPED_DIES, when=OWN_TURN if own else EITHER_TURN)


def pumped_share(gate: Gate) -> float:
    """How often the creature a :func:`pumped_dies` gate waits for dies that turn."""
    return float(having.turn_counts()["pumped_dies"][gate.when])


def missed(link: object, card: dict) -> Gate | None:
    """What ``link`` waits for where it is the second of two arms of one instruction and
    ANOTHER family counts the first ("put a land card from among the milled cards into
    your hand. If you can't, create a Treasure token"): that the first did not come, one
    less its share (ruling G722 (1); CR 608.2c). ``None`` for any other link, and where
    the first is certain or its player's free choice: the two are options then, each at
    its full number (the owner's decisions 122 and 125)."""
    from mtg_utils._analysis.links.draw_impact import looks_for, may_miss
    from mtg_utils._analysis.links.draws import card_draw_links
    from mtg_utils._analysis.links.mana import card_mana_links

    arm = _declined_arm(link)
    second = arm.arm == "taken" if arm else getattr(link, "condition", "") in _IF_MISSED
    if not second:
        return None
    at = unit_of(card, link)
    for one in (*card_draw_links(card), *card_mana_links(card)):
        other = _declined_arm(one)
        if other is None:
            # what the line looked for, where the record sets it in no arm
            before = looks_for(one)
        else:
            before = arm and (other.group, other.arm) == (arm.group, "rest")
        if type(one) is type(link) or not before or unit_of(card, one) != at:
            continue
        first = cast("Any", on(one, card))
        if getattr(first, "if_it_is_one", False) or may_miss(first):
            # what the whole line asks stands before both arms, :func:`_whole_line`'s
            asked, _whole = _whole_line(link, card)
            waits = tuple(gate for gate in first.waits_for if gate not in asked)
            return Gate(MISSED, first=replace(first, waits_for=waits))
    return None


def _whole_line(link: object, card: dict) -> tuple[tuple[Gate, ...], bool]:
    """(the gates in what the whole line of a :func:`missed` arm asks before either arm:
    a trigger's own "if", CR 603.4; whether they are all of it)."""
    at = unit_of(card, link)
    asked = getattr(at[0].units[at[1]].node, "condition", None) if at else None
    if not isinstance(asked, TypedMirrorNode):
        return (), True
    asked = holds.unwrapped(asked)
    parts = list_field(asked, "conditions") if tag_of(asked) == "And" else [asked]
    found = [_gate(part, card, link) for part in parts]
    return tuple(g for g in found if g is not None), None not in found


def drawn_first(card: dict) -> frozenset[object]:
    """The groups of ``card``'s "if you don't" whose first arm is a card that may not
    come (``draw_impact.may_miss``), counted by the card number."""
    from mtg_utils._analysis.links.draw_impact import may_miss
    from mtg_utils._analysis.links.draws import card_draw_links

    arms = ((one, _declined_arm(one)) for one in card_draw_links(card))
    return frozenset(
        arm.group for one, arm in arms if arm and arm.arm == "rest" and may_miss(one)
    )


def _declined_arm(link: object) -> Branch | None:
    """The arm of an "if you don't" ``link`` sits in, the innermost."""
    arms = [b for b in getattr(link, "branch", ()) if b.kind == "if_not"]
    return arms[-1] if arms else None


def _left_over(
    first: object, mana_value: float, board: Board, stays: Stays
) -> When | None:
    """What a line's ``first`` offer leaves to the arm after it, by own turn: one less
    how often it came (``draw_impact.comes``; a land card on top at a deck's share)."""
    from mtg_utils._analysis.links.card_kinds import LAND, off_the_top
    from mtg_utils._analysis.links.draw_impact import comes

    read = [when(g, mana_value, board, stays) for g in cast("Any", first).waits_for]
    if None in read:
        return None
    waits = cast("list[When]", read)

    def left(turn: int) -> float:
        if getattr(first, "if_it_is_one", False):
            came = off_the_top((LAND,))
        else:
            came = comes(cast("Any", first), board, turn)
        return 1 - came * math.prod(there(turn) for there in waits)

    return left


def counted_condition(link: object, card: dict) -> Gate | None:
    """The gate that answers ``link``'s own condition past its line's, if one does."""
    return beside_the_cast(link, card) or offered(link, card) or pumped_dies(link, card)


def waits_on_what_it_gives(link: Any) -> bool:  # noqa: ANN401 - any family's link
    """Whether ``link``'s one condition is that its creatures were given up ("If you
    do"): a price :func:`where_given` counts, no condition beside it."""
    paid = getattr(link, "condition", "") in PAID_THEN and link.sacrifices
    return bool(paid and link.conditional)


def beside[L](link: L, card: dict) -> L:
    """``link`` read past the condition a price beside its card's cast answers
    (:func:`beside_the_cast`), that gate on it, or past an "if you do" on creatures of
    yours given up, whose uses :func:`where_given` counts: for a family whose own number
    reads what a whole line waits for."""
    one = cast("Any", link)
    gate = beside_the_cast(link, card)
    if gate is None and not waits_on_what_it_gives(link):
        return link
    unpriced = tuple(w for w in one.unpriced if w != _A_CONDITION)
    asked = () if gate is None else (gate,)
    return replace(one, beside_cast=asked, conditional=False, unpriced=unpriced)


#: The words an attack counted by its attackers answers.
_COUNTED_ATTACK = (_A_CONDITION, "a watched object the rate does not read")


def _attack_row(unit: AbilityUnit, link: object) -> str:
    """The counted row of an attack trigger that asks how many attack, where the line
    asks nothing else: "a creature you control attacks alone" (CR 506.5) and "a player
    attacks with five or more creatures". ``""`` for any other line."""
    from mtg_utils._analysis.links import how_often

    if getattr(link, "delivery", "") != "triggered:attacks":
        return ""
    if unit.origin != "trigger" or not hasattr(link, "rate_event"):
        return ""
    node = cast("Any", unit.node)
    if getattr(getattr(node, "execute", None), "condition", None) is not None:
        return ""
    asks = cast("Any", getattr(node, "condition", None))
    if having.waits_on_a_lone_attack(node):
        return how_often.LONE_ATTACK
    if tag_of(asks) != "EventTime":
        return ""
    asks = asks.condition
    if tag_of(asks) != "AttackersDeclaredCount" or asks.comparator != "GE":
        return ""
    if getattr(asks.subject, "scope", None) != "TriggeringPlayer":
        return ""
    return f"{how_often.ANY_ATTACK}{asks.count}"


def by_its_uses[L](link: L, card: dict) -> L:
    """``link`` with the growth of a line that counts its own uses on it (a gate of the
    kind :data:`GROWING`), one a use for the family to multiply."""
    one = cast("Any", link)
    if getattr(one, "counts", "") != "CountersOn" or one.amount is not None:
        return link
    growth = growing.of_line(card, line_of(one))
    if growth is None:
        return link
    return replace(
        one,
        amount=1,
        amount_kind="fixed",
        counts="",
        waits_for=(Gate(GROWING, least=growth.first, mana=growth.each),),
    )


def _pays_one_mana(unit: AbilityUnit, link: object) -> bool:
    """Whether all a trigger's ``link`` waits for is one mana its player may pay each
    time it goes off ("you may pay {W/B}. If you do, ...": extort, CR 702.101a): the
    event is counted and one mana is there on most turns, so the one condition value
    stands on each event and holds the line to no single use (HIGH: the lines whose
    payments the logs show take .55 of such offers). A dearer one keeps the word."""
    if unit.origin != "trigger" or getattr(unit.node, "condition", None) is not None:
        return False
    if not getattr(link, "repeatable", False):
        return False
    paid = [c.node for c in unit.effects if tag_of(c.node) == "PayCost"]
    if len(paid) != 1 or not set(map(tag_of, _stated(unit.node))) <= _OF_AN_OFFER:
        return False
    one = cast("Any", paid[0])
    asks = getattr(one, "cost", None)
    return (
        tag_of(getattr(one, "payer", None)) == "Controller"
        and tag_of(asks) == "Mana"
        and cost_mana_value(getattr(asks, "cost", None)) == 1
    )


def since_word(link: object, card: dict) -> str:
    """:data:`SINCE_YOUR_LAST` for a link whose ability waits for that, else ``""``."""
    at = unit_of(card, link) if getattr(link, "conditional", False) else None
    if at is None:
        return ""
    tree, index = at
    asked = getattr(tree.units[index].node, "condition", None)
    since = any(since_your_last_turn(n) for n in iter_typed_nodes(cast("Any", asked)))
    return SINCE_YOUR_LAST if since else ""


def namesake_word(link: object, card: dict, board: Board) -> str:
    """:data:`A_NAMESAKE` for a link whose trigger waits for a card with the name of
    another one ("with the same name as a card in their graveyard": Dragonlord Kolaghan)
    and whose line has no count of its own on ``board``, else ``""``. Of a deck with one
    copy of each card there is hardly ever one."""
    from mtg_utils._analysis.links import own_counts

    if (at := unit_of(card, link)) is None:
        return ""
    tree, index = at
    watched = getattr(tree.units[index].node, "valid_card", None)
    named = any(
        tag_of(n) == "SharesQuality" and getattr(n, "quality", None) == "Name"
        for n in iter_typed_nodes(cast("Any", watched))
    )
    read = own_counts.where_read(card, link, board)
    counted = getattr(read, "own_use", None) is not None
    return A_NAMESAKE if named and not counted else ""


def chosen_name_word(link: object, card: dict) -> str:
    """:data:`A_CHOSEN_NAME` for a link whose trigger waits for a spell or a card with
    the chosen name (Silverquill Silencer, Curse of Silence), else ``""``: no file
    counts how often a name somebody chose comes up."""
    if (at := unit_of(card, link)) is None:
        return ""
    tree, index = at
    watched = getattr(tree.units[index].node, "valid_card", None)
    named = any(
        tag_of(n) == "HasChosenName" for n in iter_typed_nodes(cast("Any", watched))
    )
    return A_CHOSEN_NAME if named else ""


def of_its_modes(link: object, card: dict) -> Gate | None:
    """What a choice counts to say how many of its modes one use takes ("choose up to X,
    where X is the number of Lesson cards in your graveyard": Bumi, King of Three
    Trials), that you have ONE: with none, no mode is taken. Read as one mode where
    there are two or three (LOW); ``None`` for any other choice and a count no file
    holds."""
    if getattr(link, "option", None) is None or (at := unit_of(card, link)) is None:
        return None
    for node in iter_typed_nodes(at[0].units[at[1]].node):
        most = getattr(getattr(node, "modal", None), "dynamic_max_choices", None)
        if kind := holds.buried_kind(getattr(most, "qty", None), asked=True):
            return Gate(kind, when=looked_at(link, kind))
    return None


def _one_to_pay(unit: AbilityUnit, card: dict, link: object) -> Gate | None:
    """What the price of an ability asks for ("Sacrifice another Goblin"): that you have
    a creature of that type, the card itself where it may be the one, or it is not used
    at all. ``None`` for a price of no one creature type, and of a type the card's own
    text makes."""
    from mtg_utils._analysis.links.boost_impact import is_named
    from mtg_utils._analysis.links.impact import stays_as
    from mtg_utils._analysis.links.token_counts import gives_kind

    many = getattr(link, "sacrifices", 0)
    if unit.origin != "ability" or not many:
        return None
    given = [
        getattr(leaf, "target", None)
        for cost in unit.costs
        for leaf in iter_cost_leaves(cost.node)
        if tag_of(leaf) == "Sacrifice"
    ]
    held = holds.kind_held(given[0], anyones=True) if len(given) == 1 else None
    if held is None:
        return None
    kind = held[0].removeprefix(having.CREATURE + having.AND)
    if not having.is_creature_type(kind) or gives_kind(card, kind.partition(":")[2]):
        return None
    out = stays_as(card) == "creature" and not getattr(link, "graveyard", False)
    itself = out and not held[1] and is_named((kind,), cast("Any", link), card)
    return Gate(kind, many, out=out, itself=itself, to_use=True)


def modes_open(link: object, card: dict, board: Board) -> When | None:
    """:func:`of_its_modes` by own turn (:func:`when`), for a number whose links carry
    no gates of their own."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    gate = of_its_modes(link, card)
    if gate is None:
        return None
    return when(gate, printed_value(card), board, stays_as(card))


def _played_later(
    card: dict, tree: ConceptTree, index: int, link: object
) -> Gate | None:
    """What the card a hideaway set aside waits for (CR 702.75a): the condition of the
    ability of the same card that plays it (CR 607.2a), met once while the permanent is
    out. ``None`` where that one asks nothing else, or something nobody counts."""
    from mtg_utils._analysis.links.deaths import unit_delivery

    for unit, effect in linked_exile_uses(tree, tree.units[index]):
        way = _way_to(tree, unit, effect, _of_the_clauses(unit.node))
        asked = _parts(way[0]) if way and way[1] else []
        its_own = replace(cast("Any", link), delivery=unit_delivery(unit, tree))
        gate = _gate(asked[0], card, its_own) if len(asked) == 1 else None
        if gate is not None:
            return Gate(PLAYED_LATER, first=gate)
    return None


def on[L](link: L, card: dict) -> L:
    """``link`` read past the condition its gates (its family's ``waits_for`` field)
    answer, the gates on it: what else the line asks stays the link's condition. The arm
    an "instead" condition gives is settled by it. A trigger on a Class becoming a level
    waits for that level once."""
    one = cast("Any", link)
    if getattr(one, "waits_for", None) != ():
        return link
    if (grows := by_its_uses(link, card)) is not link:
        return grows
    if (left := missed(link, card)) is not None:
        found, whole = _whole_line(link, card)
        both = replace(_past_its_arm(one), waits_for=(left, *found))
        return _past(both) if whole else both
    at = unit_of(card, one)
    if at is None:
        return link
    tree, index = at
    if getattr(one, "verb", "") == _SET_ASIDE and one.conditional:
        later = _played_later(card, tree, index, one)
        return _past(replace(one, waits_for=(later,))) if later else link
    if one.delivery == "triggered:classlevelgained":
        unit = tree.units[index]
        level = getattr(getattr(unit.node, "constraint", None), "level", None)
        return replace(one, waits_for=(level_gate(card, level),)) if level else link
    arm = _arm(one)
    given = arm is not None and arm.arm == "taken"
    if not (one.conditional or arm):
        asked = of_its_modes(link, card), _one_to_pay(tree.units[index], card, link)
        asked = tuple(gate for gate in asked if gate)
        return replace(one, waits_for=asked) if asked else link
    if row := _attack_row(tree.units[index], one):
        from mtg_utils._analysis.links import how_often

        unpriced = tuple(w for w in one.unpriced if w not in _COUNTED_ATTACK)
        event = how_often.Event(row)
        return replace(one, rate_event=event, conditional=False, unpriced=unpriced)
    if _pays_one_mana(tree.units[index], one):
        words = tuple(w for w in one.unpriced if w != _A_CONDITION)
        return replace(one, unpriced=words)
    found, whole = unit_gates(card, tree, index, one)
    if getattr(one, "top_is", ()) or getattr(one, "if_it_is_one", False):
        # what the card on top is, the family's own number reads (``DrawLink.top_is``,
        # ``ManaLink.if_it_is_one``)
        found = tuple(
            gate
            for gate in found
            if gate.kind != holds.LAND_REVEALED and not gate.kind.startswith(ON_TOP)
        )
    several = getattr(one, "threshold", None)
    if several and not whole:
        return link  # the draw number's own count of it (``draw_impact._met``)
    if several and arm is not None:
        one = replace(one, threshold=None)  # both arms at the one count
    if arm is not None and not given:
        return _otherwise(one, arm, found) if whole and len(found) == 1 else link
    paid = counted_condition(one, card)
    if paid is not None:
        node = tree.units[index].node
        whole = whole if found else getattr(node, "condition", None) is None
        found = (*found, paid)
    if not found or (given and not whole):
        return link
    left = () if whole else (_A_CONDITION,)
    past = replace(one, waits_for=found, conditional=not whole)
    if hasattr(one, "unpriced"):
        words = tuple(w for w in one.unpriced if w != _A_CONDITION) + left
        past = replace(past, unpriced=words)
    if given:
        branch = tuple(b._replace(held=True) if b is arm else b for b in one.branch)
        past = replace(past, branch=branch)
    return replace(past, threshold=None) if several else past


def _otherwise[L](link: L, arm: Branch, found: tuple[Gate, ...]) -> L:
    """``link``, in the arm an "instead" or an "otherwise" leaves, at one less the
    chance of the condition's one gate, a turn at a time (ruling G722)."""
    one, (gate,) = cast("Any", link), found
    kind = gate.kind
    other = kind.removeprefix(holds.NOT) if kind.startswith(holds.NOT) else ""
    own = None if gate.own is None else 1 - gate.own
    left = replace(gate, kind=other or holds.NOT + kind, own=own)
    branch = tuple(b._replace(held=False) if b is arm else b for b in one.branch)
    return replace(one, waits_for=(left,), branch=branch)


def weighs_its_arm(card: dict) -> Callable[[object], bool]:
    """Whether a link of ``card`` in the arm its condition does not give is read at that
    arm's own chance already (:func:`on`), so its group never weighs it again."""

    def carried(link: object) -> bool:
        arm = _arm(link)
        rest = arm is not None and arm.arm != "taken"
        return rest and bool(cast("Any", on(link, card)).waits_for)

    return carried


def _whens(link: object, card: dict, board: Board) -> tuple[Asked, bool] | None:
    """(each thing ``link`` waits for that a file counts, with its chance by own turn,
    whether that is all it waits for); ``None`` where nobody counts any of it, and for
    an arm of an outcome that is not read whole."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    one = cast("Any", link)
    if (left := missed(link, card)) is not None:
        found, whole = _whole_line(link, card)
        found = (left, *found)
    elif (
        not (one.conditional or _arm(one))
        or getattr(one, "pays_beside", 0)
        or (at := unit_of(card, one)) is None
    ):
        return None
    elif (paid := offered(one, card)) is not None:
        found, whole = (paid,), True
    else:
        found, whole = unit_gates(card, *at, one)
    if not found or not (whole or (left is None and _arm(one) is None)):
        return None
    read = [when(g, printed_value(card), board, stays_as(card)) for g in found]
    if None in read:
        return None
    return list(zip(found, cast("list[When]", read), strict=True)), whole


def share(link: object, card: dict, board: Board) -> float | None:
    """How often everything ``link`` waits for is there, over the turns its card is cast
    (over those it is out, for a line used again and a static): the one share a family
    reads in place of the one condition value; for the arm an "instead" does not give,
    the share of the arm it does. What nobody counts beside a counted part takes the one
    condition value on top. ``None`` where nobody counts any of it."""
    counted = _counted(link, card, board)
    if counted is None:
        return None
    return counted[0] if counted[1] else counted[0] * board.conditional


def _counted(link: object, card: dict, board: Board) -> tuple[float, bool] | None:
    """(the counted share of what ``link`` waits for, whether that is all of it)."""
    told = _whens(link, card, board)
    if told is None:
        return None
    asked, whole = told
    held = _over_its_turns(asked, link, card, board, whole=whole)
    return None if held is None else (held, whole)


def share_asked(cond: object, link: object, card: dict, board: Board) -> float | None:
    """How often ``cond`` holds, a condition of the card's text that stands on no line
    of its own (how many modes one cast may take), over the turns ``link`` is used;
    ``None`` where a part of it is not counted."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    asked = holds.unwrapped(cond)
    parts = list_field(asked, "conditions") if tag_of(asked) == "And" else [asked]
    found = [_gate(part, card, link) for part in parts]
    chances = [
        (gate, when(gate, printed_value(card), board, stays_as(card)))
        for gate in found
        if gate is not None
    ]
    if None in found or any(there is None for _gate, there in chances):
        return None
    return _over_its_turns(cast("Asked", chances), link, card, board, whole=True)


def _all_there(asked: Asked) -> When:
    """The chance, by own turn, of everything ``asked`` at once."""
    return lambda turn: math.prod(there(turn) for _gate, there in asked)


#: What a line may wait for that happens anew each turn, or is looked at anew each time.
#: Anything else stands from one turn to the next.
_ANEW = frozenset(
    {
        *DIED,
        having.GAINED,
        holds.ITS_SADDLED,
        holds.ITS_TAPPED,
        holds.CAST_THIS_TURN,
        holds.NONLAND_DISCARDED,
        holds.LAND_REVEALED,
        rare_conditions.COLOURED,
        rare_conditions.THIRD_TIME,
        rare_conditions.THREE_COLOURS,
        rare_conditions.DONE,
        MISSED,
        _BESIDE_ITS_ATTACK,
    }
)
_ANEW_KINDS = (
    holds.EVENT,
    holds.ROW,
    holds.ITS_ATTACK,
    holds.YOUR_ATTACK,
    holds.LAST_TURN,
    having.ENTERS,
    having.TARGET,
    ON_TOP,
    FIRST_TIME,
)


def comes_anew(kind: str) -> bool:
    """Whether a gate's ``kind`` happens or not each turn whatever the last one brought
    (a death, a gain of life), not what stands (a permanent, a graveyard, a level)."""
    named = kind.removeprefix(holds.NOT)
    if named.startswith(holds.ANY_OF):
        return all(comes_anew(arm) for arm, _least in holds.arms_of(named))
    if named == _BEHIND or named.removeprefix(holds.EVENT) in _STANDS:
        return False
    return named in _ANEW or named.startswith(_ANEW_KINDS)


def _use_facts(link: object) -> Any:  # noqa: ANN401 - any family's link
    """What says when and how often ``link`` is used: itself, or a made body's
    ``use``."""
    return getattr(link, "use", None) or link


def waits_each_turn(link: object) -> bool:
    """Whether ``link``'s line waits at a step of each turn its card is out ("at the
    beginning of your end step, if ..."): not used on one turn, it may be on a later."""
    away = ("graveyard", "from_hand", "own_death", "delayed", "back_face")
    return getattr(link, "delivery", "") == "triggered:phase" and not any(
        getattr(link, one, False) for one in away
    )


def waits_to_be_used(link: object, asked: Iterable[Gate]) -> bool:
    """Whether ``link``, used once, is used on the first turn all it asks is there: a
    line that waits at a step of each turn, and an ability "activate only if" holds back
    (CR 602.1b): its player keeps the sacrifice until then."""
    return waits_each_turn(link) or any(gate.to_use for gate in asked)


def _used_once(link: object, *, whole: bool) -> bool:
    """Whether a family counts ``link`` once a copy: it does not repeat, or a word
    holds it to one use; ``whole``: files count all it waits for, so its condition is
    no such word."""
    use = _use_facts(link)
    words = set(getattr(use, "unpriced", ())) - ({_A_CONDITION} if whole else set())
    return not getattr(use, "repeatable", False) or bool(words)


def met_first(
    asked: Asked,
    came: int,
    link: object,
    mana_value: float,
    board: Board,
    stays: Stays,
) -> Profile:
    """When a line that waits (:func:`waits_to_be_used`) and is used once is first used,
    by own turn, of the copies that are out for its first step, or whose mana is there
    for it, on own turn ``came``: the chance that
    all of ``asked`` is there while the card is still out and was not all there before.
    What happens in a turn is asked anew each turn (at a step of every player's, on each
    of a round's), what stands is there as often as it ever was (LOW: it comes and
    goes). A creature that came this turn has not attacked (CR 302.6). A card used from
    the graveyard lies there while the game lasts."""
    from mtg_utils._analysis.links.impact import from_turn

    if getattr(_use_facts(link), "graveyard", False):
        stays = ""
    turns = from_turn(came, board, stays, 0, mana_value)
    if not turns or not turns[0][1]:
        return ()
    stand = _all_there([one for one in asked if not comes_anew(one[0].kind)])
    anew = _all_there([one for one in asked if comes_anew(one[0].kind)])
    looks = 1 + any(gate.when == EACH_TURN for gate, _there in asked) * board.opponents
    attacked = any(gate.kind == holds.ITS_TAPPED for gate, _there in asked)
    first = came + int(attacked and not getattr(_use_facts(link), "sick", False))
    before = most = 0.0
    out = []
    for turn, weight in turns:
        if turn < first:
            continue
        most = max(most, stand(turn))
        now = before + (most - before) * (1 - (1 - anew(turn)) ** looks)
        out.append((turn, weight / turns[0][1] * (now - before)))
        before = now
    return tuple(out)


def at_first(
    asked: Asked,
    profile: Profile,
    link: object,
    mana_value: float,
    board: Board,
    stays: Stays,
) -> Profile:
    """``profile``, the one use of a line that waits each turn on the turn its first
    step comes, on the turns ``asked`` is first there (:func:`met_first`)."""
    out: dict[int, float] = {}
    for came, uses in profile:
        for turn, met in met_first(asked, came, link, mana_value, board, stays):
            out[turn] = out.get(turn, 0.0) + uses * met
    return tuple(sorted(out.items()))


def _ever(asked: Asked, link: object, card: dict, board: Board) -> When:
    """The chance that a line that waits each turn and is used once is ever used, by the
    own turn of its card's first step (:func:`met_first`)."""

    from mtg_utils._analysis.links.impact import printed_value, stays_as

    copy = printed_value(card), board, stays_as(card)
    return lambda came: sum(met for _, met in met_first(asked, came, link, *copy))


def once_there(link: object, card: dict, board: Board) -> When | None:
    """The chance that an ability used once a game is ever used, by the own turn its
    card came, where all it asks first ("Activate only if there are seven or more cards
    in your graveyard and only once") is counted (:func:`_ever`); ``None`` for any other
    line."""
    if not getattr(link, "delivery", "").startswith("activated"):
        return None
    told = _whens(link, card, board)
    if told is None or not told[1] or not _used_once(link, whole=True):
        return None
    if not any(gate.to_use for gate, _there in told[0]):
        return None
    return _ever(told[0], link, card, board)


def _over_its_turns(
    asked: Asked, link: object, card: dict, board: Board, *, whole: bool
) -> float | None:
    """The chance that everything ``asked`` is there, over the turns ``link`` is used;
    of a line that waits each turn and is used once, that it ever is. ``whole``: files
    count all the line waits for."""
    from mtg_utils._analysis.links import land_uses
    from mtg_utils._analysis.links.impact import (
        PASSED_STEPS,
        cast_turns,
        printed_value,
        stays_as,
        turn_weights,
    )

    one = cast("Any", link)
    met, later, use = _all_there(asked), 0, _use_facts(one)
    once = _used_once(one, whole=whole)
    if waits := once and waits_to_be_used(one, [gate for gate, _there in asked]):
        met = _ever(asked, one, card, board)
        passed = getattr(use, "step", "") in PASSED_STEPS
        later = int(getattr(use, "sick", False) or passed)
    again = getattr(one, "repeatable", False) or not once
    used_again = again or one.delivery == "static"
    weights = (turn_weights if used_again and not waits else cast_turns)(
        printed_value(card), board, stays_as(card)
    )
    if waits and land_uses.counted(getattr(one, "use_kind", "")):
        # a land kept till all it asks is there, on the turns such lands are given up
        weights = land_uses.uses(one.use_kind, board)
    every = sum(w for _turn, w in weights)
    if not every:
        return None
    last = len(board.reaches) - 1
    held = sum(w * met(min(round(turn) + later, last)) for turn, w in weights)
    if used_again and not waits:
        # the turn it comes itself is one of what the line waits to see enter
        came = [
            (gate, _surely if _came_itself(gate, one, card) else there)
            for gate, there in asked
        ]
        with_it = _all_there(came)
        held += sum(
            w * (with_it(turn) - met(turn))
            for turn, w in cast_turns(printed_value(card), board, stays_as(card))
            if turn <= last
        )
    return held / every


def _surely(_turn: int) -> float:
    return 1.0


def _came_itself(gate: Gate, link: object, card: dict) -> bool:
    """Whether the arrival of the card itself, one with no summoning sickness
    (CR 302.6), is what ``gate`` waits for ("only if this artifact or another artifact
    entered the battlefield under your control this turn")."""
    from mtg_utils._analysis.links.boost_impact import is_named

    kind = gate.kind.removeprefix(having.ENTERS)
    return (
        kind != gate.kind
        and gate.least == 1
        and not gate.out
        and is_named(tuple(kind.split(having.AND)), cast("Any", link), card)
    )


def _past[L](link: L) -> L:
    """``link`` read past its own condition: the word that holds a line to one use for
    want of it goes too, and the "instead" arm that very condition gives is settled
    (``outcomes.taken`` would ask it a second time)."""
    one, arm = cast("Any", link), _arm(link)
    past = replace(one, conditional=False)
    if arm is not None and (arm.kind, arm.arm) == ("instead", "taken"):
        arms = tuple(b._replace(held=True) if b is arm else b for b in one.branch)
        past = replace(past, branch=arms)
    if hasattr(one, "unpriced"):
        past = replace(
            past, unpriced=tuple(w for w in one.unpriced if w != _A_CONDITION)
        )
    return past


def answered_by_a_count[L](link: L) -> L:
    """``link`` whose line's uses are counted by whether its condition held
    (``own_counts.met``): past the condition, its gates and the arm it picks."""
    one, arm = cast("Any", link), _arm(link)
    past = replace(
        _past(one),
        **({"waits_for": ()} if hasattr(one, "waits_for") else {}),
    )
    if arm is None:
        return past
    arms = (b._replace(held=b.arm == "taken") if b is arm else b for b in one.branch)
    return replace(past, branch=tuple(arms))


def _past_its_arm[L](link: L) -> L:
    """``link`` with the "if you don't" it sits in settled: its share is read."""
    arm = _declined_arm(link)
    if arm is None:
        return link
    one = cast("Any", link)
    return replace(
        one, branch=tuple(b._replace(held=True) if b is arm else b for b in one.branch)
    )


def reads_all(link: object, card: dict, board: Board) -> bool:
    """Whether files count everything ``link`` waits for."""
    told = _counted(link, card, board)
    return told is not None and told[1]


def lifted[L](link: L, card: dict, board: Board) -> tuple[L, float]:
    """(``link`` read past its own condition, the counted share of it), for a family
    that weighs a use by the one condition value: ``link`` as it is and 1 where it has
    no condition or no file answers it; still conditional, beside the counted share of
    the rest, where a part of what it asks is counted by nobody."""
    if (left := missed(link, card)) is None and not cast("Any", link).conditional:
        return link, 1.0
    if (told := _counted(link, card, board)) is None:
        return link, 1.0
    counted, whole = told
    if not whole:
        return link, counted
    return _past(link if left is None else _past_its_arm(link)), counted


def by_turn[L](link: L, card: dict, board: Board) -> tuple[L, When]:
    """(``link`` read past its own condition, the counted chance of it by own turn): the
    one condition value on each turn where nobody counts it, on top of the counted rest
    where nobody counts a part, 1 for a link with none."""
    left = missed(link, card)
    if left is None and not cast("Any", link).conditional:
        return link, lambda _turn: 1.0
    told = _whens(link, card, board)
    if told is None:
        if (dies := pumped_dies(link, card)) is None:
            return link, lambda _turn: board.conditional
        told = [(dies, lambda _turn: pumped_share(dies))], True
    asked, whole = told
    met = _all_there(asked)
    every = [gate for gate, _there in asked]
    if waits_to_be_used(link, every) and _used_once(link, whole=whole):
        met = _ever(asked, link, card, board)
    if not whole:
        return link, lambda turn: board.conditional * met(turn)
    if left is not None:
        link = _past_its_arm(link)
    return _past(link), met


def settled[L](link: L, card: dict, board: Board) -> L:
    """``link`` with the counted share of what gates it (``held_share``) and of the
    condition that picks its arm (``Branch.counted``): what the removal and token
    numbers read in place of the one condition value. Where files count all of it, no
    word for want of a count holds a repeating line to one use as well; one that gives
    up a creature of yours, or pays with permanents as it resolves ("you may sacrifice
    ... If you do", CR 118.12), stays held: nothing counts how often you do."""
    if (counted := share(link, card, board)) is None:
        return _by_the_arm_beside(link, card, board)
    one, arm = cast("Any", link), _arm(link)
    priced = bool(
        getattr(one, "sacrifices", 0) or getattr(one, "paid_on_resolution", False)
    )
    if one.conditional and arm is None and not priced and reads_all(link, card, board):
        one = replace(_past(one), conditional=True)
    if missed(link, card) is not None:
        one, arm = _past(one), _declined_arm(link)
    return replace(
        one,
        held_share=counted if one.conditional else None,
        branch=tuple(
            b._replace(counted=counted) if b is arm else b for b in one.branch
        ),
    )


def _by_the_arm_beside[L](link: L, card: dict, board: Board) -> L:
    """``link`` where it is what an "instead" replaces ("gets -2/-2. It gets -5/-5
    instead as long as you've completed a dungeon"): its own words ask nothing, and it
    is read at the rest of the counted share of the arm that replaces it (G723.1)."""
    from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links

    one = cast("Any", link)
    rests = [b for b in getattr(link, "branch", ()) if b.arm == "rest"]
    if not isinstance(link, DeathLink) or len(rests) != 1:
        return link
    (arm,) = rests
    beside = [
        other
        for other in card_leave_links(card)
        if any((b.group, b.arm) == (arm.group, "taken") for b in other.branch)
    ]
    counted = arm_share(beside, card, board)
    if arm.kind != "instead" or counted is None:
        return link
    branch = tuple(b._replace(counted=counted) if b is arm else b for b in one.branch)
    return replace(one, branch=branch)


def arm_share(links: Iterable[object], card: dict, board: Board) -> float | None:
    """:func:`share` of the condition that picks between the arms ``links`` sit in."""
    arms = (link for link in links if _arm(link) is not None)
    return next((s for a in arms if (s := share(a, card, board)) is not None), None)


def arm_reached(link: object, card: dict, board: Board) -> float | None:
    """The counted chance of the arm ``link`` sits in, for a link read by itself ("if
    it's tapped, ... Otherwise, tap it": the share of the rest); ``None`` where it sits
    in none or nobody counts the condition."""
    from mtg_utils._analysis.links.outcomes import arm_chance

    arm, held = _arm(link), arm_share((link,), card, board)
    return None if arm is None or held is None else arm_chance(arm, value=held)


#: The restrictions on a card's own attack or block a condition holds up or lifts.
LETS_IT_ATTACK, NO_ATTACK = "CanAttackWithDefender", "CantAttack"
NO_ATTACK_OR_BLOCK, NO_BLOCK = "CantAttackOrBlock", "CantBlock"


@dataclass(frozen=True)
class _Restriction:
    """A static on the card's own attack, as :func:`_gate` asks a link."""

    card: str
    unit: str
    delivery: str = "static"
    unpriced: tuple[str, ...] = ()


def _mode_of(node: object) -> str:
    mode = getattr(node, "mode", None)
    return tag_of(mode) or str(mode)


def _on_itself(card: dict, modes: Sequence[str]) -> list[tuple[str, Gate | None]]:
    """(which one, what it asks for) of each conditional static of the card's front face
    on its own attack or block that is one of ``modes``; ``None`` for a condition nobody
    counts."""
    return [
        (mode, _gate(asked, card, _Restriction(tree.name, f"{tree.name}|{n}")))
        for tree in trees_for(dict(card))[:1]
        for n, unit in enumerate(tree.units)
        for node in (cast("Any", unit.node),)
        if (mode := _mode_of(node)) in modes
        and tag_of(getattr(node, "affected", None)) == "SelfRef"
        and isinstance(asked := getattr(node, "condition", None), TypedMirrorNode)
    ]


def of_its_bar(card: dict) -> tuple[Gate, ...]:
    """What holds a creature back while it stands ("can't block unless you control
    another Wolf or Werewolf": none of them), where a file counts it."""
    bars = _on_itself(card, (NO_ATTACK, NO_ATTACK_OR_BLOCK, NO_BLOCK))
    return tuple(gate for _mode, gate in bars if gate is not None)


def on_its_attack(card: dict, board: Board) -> tuple[str, When] | None:
    """(which restriction, the counted chance by own turn that its typed condition
    holds as the card would attack) of the one conditional static on the card's own
    attack ("can attack as though it didn't have defender as long as ...", "can't attack
    unless ...", its condition the negated one); ``None`` for none, or one nobody
    counts."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as

    found = _on_itself(card, (LETS_IT_ATTACK, NO_ATTACK, NO_ATTACK_OR_BLOCK))
    if len(found) != 1:
        return None
    ((mode, gate),) = found
    if gate is None:
        return None
    there = when(
        replace(gate, when=OWN_TURN), printed_value(card), board, stays_as(card)
    )
    return None if there is None else (mode, there)


def held(
    profile: Profile, gate: Gate, mana_value: float, board: Board, stays: Stays
) -> Profile:
    """``profile`` at the chance of ``gate`` on each of its turns."""
    there = when(gate, mana_value, board, stays)
    if there is None:
        return profile
    return tuple((turn, n * there(turn)) for turn, n in profile)


def where_given(link: Any, profile: Profile, board: Board, stays: Stays) -> Profile:  # noqa: ANN401
    """The uses of ``profile`` that find the creatures of yours a trigger gives up as it
    resolves ("When this creature enters, you may sacrifice another creature. If you do,
    ..."): on each turn, the counted chance of them beside the creature that asks.
    "A creature" that may be the card itself is read as another: one that gives itself
    up has no body left, and the body's own number counts it whole (stated). Exploit
    may always take itself (CR 702.110a) and keeps every use; so does a cost, whose
    player picks the turn, and a price that can be paid another way. A link already
    read at the one condition value keeps that value alone, never both."""
    delivery = str(getattr(link, "delivery", ""))
    if (
        not link.sacrifices
        or not delivery.startswith("triggered")
        or delivery.endswith(_EXPLOIT)
        or getattr(link, "or_pays", ())
        or getattr(link, "conditional", False)
    ):
        return profile
    from mtg_utils._analysis.links.impact import arrival_class

    out = arrival_class(stays) == "creature"

    def there(turn: float) -> float:
        asked = (having.CREATURE, link.sacrifices, board, round(turn))
        return having.chance(*asked, out=out, itself=False) or 0.0

    return tuple((turn, count * there(turn)) for turn, count in profile)


def one_to_give(link: Any, profile: Profile, board: Board, stays: Stays) -> float:  # noqa: ANN401
    """The share of ``profile``'s uses that :func:`where_given` keeps."""
    uses = sum(count for _turn, count in profile)
    kept = sum(count for _turn, count in where_given(link, profile, board, stays))
    return kept / uses if uses else 1.0


def _asked_of(link: object) -> tuple[Gate, ...]:
    # "if five or more mana was spent to cast that spell": the draw number weighs the
    # card by it itself (``DrawLink.spent_least``), of instants and sorceries
    said = () if getattr(link, "spent_least", 0) else getattr(link, "waits_for", ())
    return (*said, *getattr(link, "beside_cast", ()))


def cut(
    link: object,
    profile: Profile,
    mana_value: float,
    board: Board,
    stays: Stays,
    *,
    once: bool,
) -> Profile:
    """``profile`` at the chance of the link's gates on each of its turns; what a level
    brings ``once`` comes on the turn the Class becomes it, and what waits at a step of
    each turn the first time all of it is there (:func:`met_first`). An "activate only
    if" waits for its condition though the ability repeats: its player picks a turn that
    allows it (CR 602.5); what makes mana (a Treasure too) is taken turn by turn."""
    from mtg_utils._analysis.links.labels import makes_mana
    from mtg_utils._analysis.links.mana import ManaLink

    waits: list[tuple[Gate, When]] = []
    mana = isinstance(link, ManaLink) and makes_mana(link)
    for gate in _asked_of(link):
        if gate.kind == LEVEL and once:
            profile = gained(gate, mana_value, board, stays)
            continue
        if gate.kind == GROWING:
            growth = growing.Growth(gate.least, gate.mana)
            profile = growing.grown(profile, growth, mana_value, board, stays)
            continue
        waiting = once or (gate.to_use and not mana)
        there = when(gate, mana_value, board, stays) if waiting else None
        if there is not None and waits_to_be_used(link, (gate,)):
            waits.append((gate, there))
            continue
        profile = held(profile, gate, mana_value, board, stays)
    if not waits:
        return profile
    return at_first(waits, profile, link, mana_value, board, stays)


def gated(
    held_back: Callable[[Any, Board], tuple[str, ...]],
) -> Callable[[Callable[..., Profile]], Callable[..., Profile]]:
    """A family's ``uses(link, mana_value, board, stays, note=)``, cut to the turns its
    link's gates hold (:func:`cut`); ``held_back``: why a link counts once."""

    def of(uses: Callable[..., Profile]) -> Callable[..., Profile]:
        @functools.wraps(uses)
        def read(
            link: Any,  # noqa: ANN401 - any family's link
            mana_value: float,
            board: Board,
            stays: Stays = "",
            **kw: Any,  # noqa: ANN401 - the family's own
        ) -> Profile:
            profile = uses(link, mana_value, board, stays, **kw)
            if not _asked_of(link):
                return profile
            once = not link.repeatable or bool(held_back(link, board))
            return cut(link, profile, mana_value, board, stays, once=once)

        return read

    return of
