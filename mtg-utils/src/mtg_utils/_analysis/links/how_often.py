"""HOW OFTEN an event comes: the one answer every family asks of a line that goes off
on one ("whenever a creature you control enters", "whenever you sacrifice a permanent",
"whenever you expend four"), so that one trigger has one rate whatever number asks
(ruling G723).

An :class:`Event` is a fact read off the typed trigger (:func:`event_of`; the boost
family's reader, ``boosts._event_facts``, widened by :func:`widened`), carried on
every family's link as ``rate_event``. Its ``row`` names what counts it, by own turn,
your
turn
and the opponent's after it apart (:func:`on_turn`):

- a row of ``event_rates.json`` or ``turn_events.json`` (at the average deck of the sets
  that ask, for artifacts and enchantments coming and going), of a kind of creature
  entering (``having.enters``), of a kind of spell cast (``own_cast_rates.json``), more
  of
  them joined by ``+``;
- the board's own shares: your land drops, your attacks, the card's own combat;
- a step of the ladder of ruling G717 for an event NOBODY counted (row
  :data:`LADDER_ROW`, whose ``why`` names the counted neighbour of each).

A row is the AVERAGE deck's: what a deck built for the event does more is fit's. On the
turn the card arrives only the opponent's turn after it counts, and the card's own
entering where the event names it (:func:`over`; LOW for what follows it that turn).
What the card's OWN lines bring of its event (its own outlet, the Clues it makes) is
added beside the row, over every turn it is out (``Event.beside``: :mod:`fed`), and a
spell of yours aimed at a creature is counted by :mod:`aimed`, a row of its own.

This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.card_reads import KEPT_MOST, kept_on
from mtg_utils._analysis.links import aimed, having, how_many, turn_events
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.crosswalk import tag_of, trigger_def_unit
from mtg_utils._card_ir.crosswalk.reads import (
    filter_controller,
    filter_core_types,
    filter_owned_controller,
    filter_predicates,
    filter_subtypes,
    list_field,
    names_attached_object,
    removes_its_card,
    trigger_counter_filter,
    trigger_def_event,
    unit_repeats,
    watches_its_bearer_leave,
)
from mtg_utils._card_ir.mirror.runtime import MISSING, TypedMirrorNode
from mtg_utils._card_ir.trees import derived_memo

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping

    from mtg_utils._analysis.links.boosts import BoostLink
    from mtg_utils._analysis.links.impact import Board, Stays
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

    type Profile = tuple[tuple[int, float], ...]
    type Sides = tuple[float, float]

#: The quick pass's row of the events nobody counted, a step of the ladder each.
LADDER_ROW = "R2E.G717.h4"
#: Rows that are no file's: a land of yours entering (the board's land drops; one of a
#: named type, ``land_enters:Swamp:B``, its share of them in the decks that play a card
#: of the colours after it: ``having.of_a_land_type``), a land an
#: opponent plays, your attack with any creature, the card's own entering and each of
#: its
#: attacks, the card becoming tapped, its own combat (``deaths.COMBAT_EVENTS``).
LANDS, THEIR_LAND = "land_enters", "their_land"
YOU_ATTACK, ENTERS_OR_ATTACKS = "attacked", "entersorattacks"
#: The cards a player draws in a turn, so many or more (:func:`nth_draw`).
_DRAWN = "drawn"
#: The creatures of yours that attack, one each ("whenever an Elf you control attacks").
ATTACKERS = "attackers"
TAPPED, COMBAT = "becomes_tapped", "combat"
#: One creature of yours attacks alone (CR 506.5), on your turns; and a player
#: attacks with at least as many creatures as follow the colon, on every turn: an
#: opponent's attackers are taken as yours, for no file counts theirs by number.
LONE_ATTACK, ANY_ATTACK = "attacks_alone", "any_attack:"
#: The same of a card that is no creature: a land, for its mana.
TAPPED_FOR_MANA = "becomes_tapped_for_mana"
#: The mana spent to cast spells this turn (CR 700.14), its number after a colon.
EXPENDED = "spell_mana"
#: The spells cast this turn by kind, how many after a colon; an opponent's mirrored.
_NTH = {"all": "spells", "noncreature": "noncreature_spells"}
_MIRRORED = aimed.MIRRORED
#: Whose casts a row counts, before its colon (``boost_impact._CASTERS``).
_YOUR_CAST, _OPPONENTS, _ANYONES = "cast", "theirs", "any"
#: A creature of yours that deals combat damage to the player: the attackers nobody
#: blocked; phase's word for such damage alone.
HITS, _IN_COMBAT, _PAST_COMBAT = "hits_player", "CombatOnly", "NoncombatOnly"
#: An opponent's creature that deals combat damage to YOU: your own hits, mirrored.
HIT_YOU = f"{_MIRRORED}{HITS}"
#: The life an opponent loses to your creatures, each hit a loss of its own (CR 120.3a):
#: the counted hits, on the turn the asking card comes too (it is cast before combat),
#: and what they lose on their own turn.
LIFE_TAKEN = "life_taken"
#: An opponent's creature becoming tapped, as often as it attacks you.
ATTACKS_YOU = "attacked_you"
_JOINED = aimed.JOINED
#: (the event, the type it watches) -> its row on your side.
_YOURS = {
    ("enters", "Land"): LANDS,
    ("enters", "Token"): "enters_token",
    ("enters", "Legendary"): "enters_legendary",
    ("enters", "Creature"): "enters_creature",
    ("enters", "Artifact"): "enters_artifact",
    ("enters", "Enchantment"): "enters_enchantment",
    ("sacrificed", "Artifact"): "gave_artifact",
    ("sacrificed", "Creature"): "gave_creature",
    ("sacrificed", "Token"): "gave_permanent",
    ("sacrificed", ""): "gave_permanent",
    ("leaves", "Creature"): "leaves_creature",
    ("leaves", "Artifact"): "leaves_artifact",
    ("leaves", "Enchantment"): "leaves_enchantment",
    ("leaves", "Token"): "leaves_token",
    ("leaves", "Legendary"): "leaves_legendary",
    ("leaves", ""): "your_nonland_leaves",
}
#: ... on an opponent's; ... on any player's: where no file counts it so, the average
#: player's with the turns' two halves swapped (:func:`of_players`, ruling G724.2).
_THEIRS = {
    ("enters", "Creature"): "theirs:creature",
    ("enters", "Land"): THEIR_LAND,
    ("leaves", "Creature"): "their_creature_leaves",
    # an opponent's own rate in the sets that ask, mirrored (ruling G724.2)
    ("sacrificed", "Artifact"): "their_artifact_given",
}
_EACH = {("enters", "Creature"): "any:creature"}
#: The rows that count creature spells, of an opponent's or of any player's: what enters
#: by them is no token (CR 111.1).
_CREATURE_CASTS = frozenset({"theirs:creature", "any:creature"})
#: The rows that count creatures and nothing else: a kind's share of them is a file's.
_OF_CREATURES = _CREATURE_CASTS | {
    "enters_creature",
    "leaves_creature",
    "their_creature_leaves",
    "gave_creature",
    f"{_MIRRORED}gave_creature",
    HITS,
    ATTACKERS,
    YOU_ATTACK,
}
#: The rows of a token's coming and going, and of what you sacrifice, tokens among it.
_TOKENS = frozenset({"enters_token", "leaves_token", "gave_permanent"})
#: phase's zone events that take a permanent off the battlefield.
_GONE = frozenset({"dies", "leaves"})
#: The zones but a graveyard a permanent may leave for: no file counts it by zone.
_ELSEWHERE = frozenset({"Exile", "Hand", "Library"})
#: The fields of a trigger that bound the damage dealt or the life lost.
_AMOUNTS = ("damage_amount", "life_amount")
#: How a narrowing token opens that nearly every creature answers.
_PLAINLY_NOT = ("Non:", "WithoutKeyword:")
#: What a trigger asks of a creature that wears something ("an equipped creature").
_WORN = frozenset({"EnchantedBy", "EquippedBy"})
#: Before a row of creatures that leave by any route: those that die alone (CR 700.4).
DYING = "dying:"
#: Creatures of either side that die, counted in one (``data/board_counts.json``).
ANY_DIED = "died_any"
#: Two sides' rows a reading joins -> the row that counts the two together: one turn may
#: bring both, so their shares are never added.
_BOTH_SIDES = {
    (f"{DYING}leaves_creature", f"{DYING}their_creature_leaves"): ANY_DIED,
    ("your_nonland_leaves", "their_your_nonland_leaves"): "nonland_leaves_any",
}
#: The one-word names the ladder's row gives an event no event name says.
FACE_DOWN, FROM_GRAVEYARD, TO_GRAVEYARD, ONE_KIND = (
    "enters face down",
    "leaves a graveyard",
    "put into a graveyard",
    "enters, one kind",
)
ONE_KIND_GIVEN, THEY_AIM = "sacrificed, one kind", aimed.THEY_AIM
#: The one creature, or other permanent, an Aura is on leaving the battlefield, by what
#: it can enchant: once a cast, as often as such a permanent that came as the Aura did
#: leaves before the game ends (``impact.leave_turns``, as a return "when enchanted
#: creature dies" reads it: ``arriving_bodies``). HIGH for "dies": an exile or a bounce
#: is a leaving too. LOW for an Aura that comes back: its first creature alone.
ITS_CREATURE_LEAVES, ITS_PERMANENT_LEAVES = (
    "its creature leaves",
    "its permanent leaves",
)
#: A step of the turns of the player who has the creature a thing is on, of each of the
#: others', of every player's: each such turn has it (CR 500.1). One that begins before
#: a thing is put on a creature has passed on that turn (CR 603.2b).
STEP, PASSED_STEP = "step", "passed step"
#: The rows of what the one creature does itself, or its player's turn brings.
_ITS_OWN = (f"{COMBAT}:", f"{STEP}:", f"{PASSED_STEP}:")
_WHOSE_STEP = {"": "yours", "one": "yours", "opponents": "theirs", "each": "each"}
#: What nothing but the card's own lines brings (:func:`fed.alone`).
ITS_OWN_ALONE = "its own alone"
#: What other cards bring of an event nobody counted that a card's own lines bring too
#: (counters on it, evidence, a forage), where the ladder has a step for it.
BESIDE_ITS_OWN = ", beside its own"
_BROUGHT_BY_THE_ASKING = frozenset({"collectevidence", "playerperformedaction"})
_SUBTYPE = "Subtype:"
_NONTOKEN = "NonToken"
#: A change of a player's life total -> the rows that count it for you.
_LIFE = {"lifechanged": ("gained", "you_lose_life"), "life_lost": ("you_lose_life",)}


@dataclass(frozen=True)
class Event:
    """What a trigger waits for: the ``row`` that counts it, ``once`` a turn at most,
    ``narrowed`` by what no file counts, a spell of one or either of two ``colours``, on
    your ``own`` turn alone or the opponents' (``after``), the card's own entering
    beside
    the others' (``itself``); ``fed``: the card's own lines may bring it too, as often
    a turn out as ``beside`` says once a number has read it (:func:`fed.on`)."""

    row: str
    once: bool = False
    narrowed: bool = False
    colours: int = 0
    own: bool = False
    after: bool = False
    itself: bool = False
    fed: bool = False
    beside: float = 0.0
    #: It goes off once in all: its ability gives its own card up. Its card's own
    #: entering is certain, so an event that is that too is none.
    single: bool = False
    #: The kind of creature the event is asked of: it comes as often as its row says,
    #: times that kind's counted share (G764, G777 (4)). A hit of the card's own kind
    #: comes by ``beside`` for its own body, by the share for the others.
    of: str = ""
    #: A card of the type alone brings it, no token ("another nontoken Elf", a spell of
    #: the type cast), which a row that counts the type by itself cannot tell apart
    #: (HIGH there): read where the type is half of your creatures (:func:`half_of`).
    nontoken: bool = False


#: An attack of the creature a trigger is on, at the board's rate.
OWN_ATTACK = Event(f"{COMBAT}:attacks")

#: A creature with a counter, an Aura of yours or an Equipment on it (CR 700.9).
_MODIFIED = "Modified"


def stated_share(kind: str, board: Board) -> float | None:
    """The stated share of a kind of creature no file counts: of a modified one the
    board's creatures with a counter (LOW: an Aura or an Equipment does it too; row
    R2T.S5.b6), of any other its filed step (``data/quick_pass.json``, ``kind_steps``);
    ``None`` for a kind without one."""
    from mtg_utils._analysis.links import quick_pass as qp

    if kind == _MODIFIED:
        return board.with_counter
    step = qp.table()["kind_steps"].get(kind)
    return qp.step(step["step"]) if step else None


def _has_a_share(kind: str) -> bool:
    """Whether a file counts the share of your creatures that are ``kind``, or a row
    states it (:func:`stated_share`)."""
    from mtg_utils._analysis.links import quick_pass as qp

    stated = kind == _MODIFIED or kind in qp.table()["kind_steps"]
    return stated or having.share_counted(kind)


def of_a_type(event: Event, board: Board) -> bool:
    """Whether ``event`` waits for a creature type of YOURS on a board that counts none
    (Brawl, Commander): there it is read as half of your creatures' (:func:`half_of`).
    An opponent's creature of the type stays at the counted share."""
    if having.counted_on(board):
        return False
    theirs = all(_is_an_opponents(row) for row in _each_side(event.row))
    named = having.names_a_type(event.of) and not theirs
    return named or any(map(_type_entering, parts(event.row)))


def half_of(event: Event, turn: int, board: Board) -> float | None:
    """What share of your creatures' deaths, attacks or arrivals are of the creature
    type ``event`` waits for, on a board that counts none (the owner's "half your
    creatures for a tribe", ``mana_impact.TRIBE_SHARE``, and the coordinator's G800): a
    card that waits for a type is played in that type's deck. What else it asks takes
    its own share beside it ("nontoken": but of what you cast, no token), and where the
    average deck holds more of the type, that. ``None`` for any other event."""
    from mtg_utils._analysis.links.mana_impact import TRIBE_SHARE

    if not of_a_type(event, board):
        return None
    beside = [t for t in event.of.split(having.AND) if not having.names_a_type(t)]
    cast_ones = event.row.startswith(f"{_YOUR_CAST}:")
    if event.nontoken and not cast_ones and _NONTOKEN not in beside:
        beside.append(_NONTOKEN)
    share = TRIBE_SHARE * math.prod(hitters(one, turn, board) for one in beside)
    return max(share, having.hitter_share(event.of, turn, board) or 0.0)


def reads_half(event: Event, board: Board) -> bool:
    """Whether the half (:func:`half_of`) is what ``event`` is read at on ``board``, its
    turns taken together: not where the average deck has more of the type."""
    if not of_a_type(event, board):
        return False
    turns = range(1, len(board.reaches))
    if types := [row for row in _each_side(event.row) if _type_entering(row)]:
        half, counted = (
            math.fsum(sum(_at_its_share(one, board, turn)) for turn in turns)
            for one in _half_or_counted(event, types)
        )
    else:
        half = math.fsum(half_of(event, turn, board) or 0.0 for turn in turns)
        shares = (having.hitter_share(event.of, turn, board) for turn in turns)
        counted = math.fsum(share or 0.0 for share in shares)
    return half > counted


def _type_entering(row: str) -> str:
    """The creature type whose entering under your control, or whose spells you cast,
    ``row`` counts by itself; ``""`` for any other row."""
    kind = row.removeprefix(having.ENTERS)
    return kind if kind != row and having.names_a_type(kind) else ""


def _each_side(row: str) -> list[str]:
    """The rows ``row`` adds, "any player's" as yours and the opponents'."""
    each = []
    for one in parts(row):
        who, _, kind = one.partition(":")
        both = [f"{_YOUR_CAST}:{kind}", f"{_OPPONENTS}:{kind}"]
        each += both if who == _ANYONES else [one]
    return each


def hitters(kind: str, turn: int, board: Board) -> float:
    """The share of the OTHER creatures' hits that a trigger waiting for a ``kind``'s
    hit reads on own turn ``turn``: the kind's counted share; for a kind no file counts
    its stated one (:func:`stated_share`), else the one condition value (row Q1.1)."""
    from mtg_utils._analysis.links import quick_pass as qp

    share = having.hitter_share(kind, turn, board)
    if share is None:
        share = stated_share(kind, board)
    return qp.factor(qp.row("Q1.1")) if share is None else share


def narrow_share(event: Event, turn: int, board: Board) -> float:
    """What the count of ``event``'s row is multiplied by on own turn ``turn``: the
    share of the kind it is asked of (:attr:`Event.of`), and the one condition value for
    a narrowing no file counts, once where that is the kind itself. A line on "one or
    more" of a kind asks one among the several that come together: those a turn with
    any brings, each with the kind's share (stated: independent, HIGH in a deck round
    the kind that brings two at once). Of a creature type of yours on a board that
    counts none, half (:func:`half_of`)."""
    from mtg_utils._analysis.links import quick_pass as qp

    kind = event.of
    half = half_of(event, turn, board) if kind else None
    share = 1.0 if not kind else hitters(kind, turn, board) if half is None else half
    counted = half is not None or having.hitter_share(kind, turn, board) is not None
    if kind and counted:
        if event.row == YOU_ATTACK:
            share = having.one_attacks(share, turn)
        else:
            share = 1 - (1 - share) ** _together(event, board, turn)
    elif kind or not event.narrowed:
        return share
    return share * (qp.factor(qp.row("Q1.1")) if event.narrowed else 1)


def _together(event: Event, board: Board, turn: int) -> float:
    """How many creatures bring ``event`` on a turn of yours any of them does, where it
    goes off once for them all; 1 where it goes off for each."""
    if not event.once:
        return 1
    turns = sides(event.row, board, turn, once=True)[0]
    return sides(event.row, board, turn)[0] / turns if turns else 1


def event_on(link: BoostLink) -> Event:
    """The event a boost ``link`` waits for, by its own fields, the kind the one a
    number has read (``fed.on``) where it has one."""
    event = link.rate_event
    return Event(
        link.event_row,
        once=link.event_once,
        narrowed=link.event_narrowed,
        colours=link.event_colours,
        of=event.of if isinstance(event, Event) else link.event_of,
        nontoken=link.event_nontoken,
    )


def asked_kind(row: str, kinds: Iterable[str]) -> str | None:
    """The kind of creature an event's narrowing tokens ``kinds`` name, where its
    ``row`` counts creatures alone and a file counts the kind's share of them, or a row
    states it (G777 (4)): never the one condition value. ``""`` where the row holds all
    that is asked: no token is ever cast. ``None`` where nothing counts it."""
    rows = [one.removeprefix(DYING) for one in parts(row)]
    if not (rows and all(one in _OF_CREATURES for one in rows)):
        return None
    cast_ones = all(one in _CREATURE_CASTS for one in rows)
    asked = [k for k in kinds if not (cast_ones and k == "NonToken")]
    kind = having.AND.join(asked)
    if not kind or _has_a_share(kind):
        return kind
    # "another nontoken Elf": the Elves are counted, their tokens among them (HIGH)
    kind = having.AND.join(k for k in asked if k != "NonToken")
    return kind if having.names_a_type(kind) and having.share_counted(kind) else None


def event_of(tree: ConceptTree, unit: AbilityUnit) -> Event | None:
    """The event the trigger ``unit`` waits for, ``None`` where no row answers."""
    from mtg_utils._analysis.links import fed
    from mtg_utils._analysis.links.boosts import _event_facts

    if unit.origin != "trigger":
        return None
    itself = tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    if itself and unit.trigger_event == "discarded":
        return None  # its own discard, once a copy
    if watches_its_bearer_leave(unit, tree):
        row = _bearer_row(tree, unit)
        return Event(row, single=not unit_repeats(unit, tree)) if row else None
    facts = _event_facts(tree, unit)
    if not facts["event_row"]:
        return None
    event = Event(
        facts["event_row"],
        once=facts["event_once"],
        narrowed=facts["event_narrowed"],
        of=facts["event_of"],
        nontoken=facts["event_nontoken"],
        colours=facts["event_colours"],
        own=facts["event_own"],
        after=facts["event_after"],
        itself=facts["event_itself"],
        fed=fed.may_be(tree, unit),
        single=not (
            facts["event_itself"] or unit_repeats(unit, tree, attacks_again=True)
        ),
    )
    # "that player loses 2 life": each player's own events alone, an opponent's as
    # many as yours
    return on_your_side(event) if _falls_on_its_player(unit) else event


def _bearer_row(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The row of an Aura's one object leaving, by what it can enchant, or what the
    trigger calls it ("enchant black creature"); ``""`` for an Equipment, whose carrier
    is no supply yet (``deaths.waits_for_its_carrier``, ruling G73), and for an Aura on
    a land, whose leaving no file counts."""
    watched = getattr(unit.node, "valid_card", None)
    hosts = set(tree.card_enchant_core_types or filter_core_types(watched))
    if "Aura" not in tree.card_subtypes or not hosts - {"Land"}:
        return ""
    creature = bool(hosts & {"Creature", "Permanent"})
    return ITS_CREATURE_LEAVES if creature else ITS_PERMANENT_LEAVES


def bearer_stays(event: object) -> Stays:
    """How the one object an Aura's trigger waits for stays, ``""`` for any other
    event."""
    row = event.row if isinstance(event, Event) else ""
    if row == ITS_CREATURE_LEAVES:
        return "creature"
    return "other" if row == ITS_PERMANENT_LEAVES else ""


def one_count(tree: ConceptTree, unit: AbilityUnit, other: AbilityUnit) -> bool:
    """Whether what two triggers wait for has no two counts: one row holds both (an
    artifact put into a graveyard and one put into exile both leave; the creatures that
    die are some of those that leave), or nobody counted one of them."""
    from mtg_utils._analysis.links.boosts import _event_facts

    rows = [
        str(_event_facts(tree, one)["event_row"]).replace(DYING, "")
        for one in (unit, other)
    ]
    return not all(map(row_holds, rows)) or rows[0] == rows[1]


def row_holds(row: str) -> bool:
    """Whether a row holds the event a trigger waits for: a file's count, or a step of
    the ladder named for it; none of the words for an event nobody counted
    (``boosts.NOBODY_COUNTED``)."""
    from mtg_utils._analysis.links.boosts import NOBODY_COUNTED

    return row not in NOBODY_COUNTED


def of_a_token(tree: ConceptTree, token: object, trigger: object) -> Event | None:
    """The event the ``trigger`` a made ``token`` has waits for, read on the token as a
    face of its own (CR 111.3), its own attack at the board's rate; ``None`` for no such
    trigger, or no row that answers."""
    from mtg_utils._analysis.links.token_bodies import token_face

    if token is None or trigger is None:
        return None
    face = token_face(tree, cast("Any", token))
    unit = next((one for one in face.units if one.node is trigger), None)
    return None if unit is None else _of_the_card_itself(face, unit)


def _of_the_card_itself(face: ConceptTree, unit: AbilityUnit) -> Event | None:
    """The event of a ``unit`` that ``face``, a permanent no card names, has: its own
    attack at the board's rate, any other as a card's (:func:`event_of`)."""
    itself = tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    if itself and unit.trigger_event == "attacks":
        return OWN_ATTACK
    return event_of(face, unit)


def on_its_bearer(given_to: object) -> bool:
    """Whether what a static hands an ability to is the one object its card is attached
    to ("equipped creature", "enchanted creature")."""
    return tag_of(given_to) == "AttachedTo" or names_attached_object(given_to)


def of_another(
    tree: ConceptTree,
    token: object,
    trigger: object,
    *,
    borne: bool,
    ends: bool = False,
    theirs: bool = False,
) -> Event | None:
    """The event a ``trigger`` waits for that a line hands to another permanent: a made
    ``token`` (:func:`of_a_token`), or the one the card is on (``borne``,
    :func:`of_its_bearer`; ``theirs``: an opponent's). ``None`` for one that ``ends``:
    on that permanent's own leaving, which its stay tells."""
    if ends:
        return None
    if borne:
        return of_its_bearer(tree, trigger, theirs=theirs)
    return of_a_token(tree, token, trigger)


def of_its_bearer(
    tree: ConceptTree, trigger: object, *, theirs: bool = False
) -> Event | None:
    """The event a ``trigger`` that ``tree``'s card hands to the creature it is on waits
    for ("Equipped creature has 'Whenever this creature attacks, you gain 1 life'"),
    read with that creature as the card itself (CR 113.8: its controller's ability);
    ``theirs``: an opponent's creature. ``None`` for no trigger, for one no row answers,
    for a land's or another noncreature's, for one under a condition of its own, which
    no family reads there ("attacks alone"; "if you have ten or more cards in hand"),
    and for one that goes off once in all: its use gives up the thing that hands it out
    ("you may sacrifice Sunfire Torch"), or its bearer."""
    from mtg_utils._analysis.links.deaths import _carries_a_creature

    if not isinstance(trigger, TypedMirrorNode) or not _carries_a_creature(tree):
        return None
    if getattr(trigger, "condition", None) not in (None, MISSING):
        return None
    unit = trigger_def_unit(trigger, 0)
    face = replace(tree, units=(unit,), card_types=("Creature",), card_subtypes=())
    if _gives_up(unit):
        return None
    event = (
        _of_the_card_itself(face, unit) or _of_a_fight(unit) or _of_a_step(face, unit)
    )
    if event is None or not theirs or not event.row.startswith(_ITS_OWN):
        return event
    rows = (f"{_MIRRORED}{one}" for one in parts(event.row))
    return replace(event, row=_JOINED.join(rows))


def _of_a_fight(unit: AbilityUnit) -> Event | None:
    """The event of a creature's combat damage, whatever takes it: a player's or a
    creature's (CR 510.1b to 510.1d); "to a player or planeswalker": a player's, LOW."""
    dealt = getattr(unit.node, "damage_kind", None) == _IN_COMBAT
    if unit.trigger_event != "deals_damage" or not dealt:
        return None
    hurt = getattr(unit.node, "valid_target", None)
    if hurt in (None, MISSING):
        return Event(f"{COMBAT}:damage_player{_JOINED}{COMBAT}:damage_creature")
    named = any(tag_of(arm) == "Player" for arm in _arms(hurt))
    return Event(f"{COMBAT}:damage_player") if named else None


def _of_a_step(face: ConceptTree, unit: AbilityUnit) -> Event | None:
    from mtg_utils._analysis.links.deaths import event_facts
    from mtg_utils._analysis.links.impact import PASSED_STEPS

    if unit.trigger_event != "phase":
        return None
    facts = event_facts(face, unit)
    who = PASSED_STEP if facts.get("step") in PASSED_STEPS else STEP
    return Event(f"{who}:{_WHOSE_STEP[str(facts.get('turns', ''))]}")


def _gives_up(unit: AbilityUnit) -> bool:
    """Whether a trigger its card hands to the creature it is on gives up that creature,
    or the card itself: it goes off once."""
    given = (getattr(c.node, "target", None) for c in unit.effects)
    return removes_its_card(unit) is not None or any(
        tag_of(one) == "GrantingObject" for one in given
    )


#: How a trigger names the player whose event it was: "that player", "its controller".
_ITS_PLAYER = frozenset(
    {
        "TriggeringPlayer",
        "ParentTargetController",
        "ParentTargetOwner",
        "ParentObjectTargetController",
    }
)


def _falls_on_its_player(unit: AbilityUnit) -> bool:
    """Whether all a trigger does falls on the player whose event it was ("Whenever a
    creature enters, its controller sacrifices a creature or land"), whoever it is."""
    execute = getattr(unit.node, "execute", None)
    scope = tag_of(getattr(execute, "player_scope", None))
    if scope in _ITS_PLAYER:
        return True
    # "that player" with no other player named in the trigger
    its = _ITS_PLAYER if scope else _ITS_PLAYER | {"ScopedPlayer"}

    def named(node: object) -> set[str | None]:
        whom = [
            getattr(node, field, None)
            for field in ("target", "player", "owner", "recipient")
        ]
        arms = [arm for one in whom for arm in (one, *list_field(one, "filters"))]
        return {
            who
            for arm in arms
            for who in (tag_of(arm), getattr(arm, "controller", None))
        }

    done = [c.node for c in unit.effects if tag_of(c.node) != "PayCost"]
    return bool(done) and all(named(node) & its for node in done)


def entered_from(zone: str) -> str:
    """The row of a permanent entering from the ``zone`` a trigger names, which no file
    counts: the ladder's step for a card that leaves a graveyard, or the least one."""
    from mtg_utils._analysis.links.boosts import NO_ROW

    return _ladder(FROM_GRAVEYARD) if zone == "Graveyard" else NO_ROW


def side_named(watched: object) -> str:
    """Whose the permanent an event watches is (``boosts._side_of``): its controller's,
    or its owner's where the filter says that alone ("a creature you own enters")."""
    from mtg_utils._analysis.links.boosts import _side_of

    side = _side_of(watched, group=True)
    if side == "each" and filter_owned_controller(watched) == "You":
        return "yours"
    return side


def arms_of(watched: object) -> tuple[object, ...]:
    """Each kind of object an "or" watches: not the card itself, nor the one it is
    attached to (``reads.watches_its_bearer_leave`` reads that one's leaving)."""
    if tag_of(watched) != "Or":
        return (watched,)
    arms = [one for arm in list_field(watched, "filters") for one in arms_of(arm)]
    return tuple(a for a in arms if tag_of(a) not in ("SelfRef", "AttachedTo"))


def or_a_kind(watched: object) -> bool:
    """Whether one arm of an "or" of permanents names a kind and no card type ("another
    Villain and/or artifact you control"): the card types all arms name together are
    not all it watches."""
    arms = arms_of(watched)
    return len(arms) > 1 and any(
        filter_subtypes(arm) and not filter_core_types(arm) for arm in arms
    )


def enters_face_down(event: str | None, watched: object) -> bool:
    """Whether the event is a face-down permanent entering, whatever its card type: the
    ladder's own step (:data:`FACE_DOWN`)."""
    return event == "enters" and "FaceDown" in filter_predicates(watched)


def asked_of_the_other(trig: object) -> bool:
    """Whether a trigger on a block asks something of the other creature that not nearly
    every creature is: "blocks a creature with flying", "by an equipped creature", never
    "by a creature without flanking" or "by a non-Wall creature"."""
    from mtg_utils._analysis.links.deaths import _narrowing

    other = getattr(trig, "valid_target", None)
    if not _WORN.isdisjoint(filter_predicates(other)):
        return True
    return any(not token.startswith(_PLAINLY_NOT) for token in _narrowing(other))


def let_go(watched: object, trig: object, seen: Iterable[str]) -> bool:
    """Whether the object an event watches is asked something (by every arm of an "or":
    "a creature or Vehicle" comes as often as a creature at least) that is not among the
    narrowing tokens ``seen``, those a row or ``narrowed`` was read from: "a creature
    with flash or haste", "an equipped creature", "an attacking Elf" where it dies; or
    the event an amount ("is dealt 3 or more damage"). What says whose it is or which
    event it is asks nothing more."""
    if _asks_an_amount(trig):
        return True
    known = {"Another", *(part for token in seen for part in _split(token))}
    if trigger_def_event(cast("Any", trig)) not in _GONE:
        known |= {"Attacking", "Blocking"}
    arms = arms_of(watched)
    return bool(arms) and all(asks_more(one, known) for one in arms)


def _asks_an_amount(trig: object) -> bool:
    return any(getattr(trig, name, None) not in (None, MISSING) for name in _AMOUNTS)


def asks_more(one: object, known: Iterable[str] = ()) -> bool:
    """Whether a filter asks something that is not among the tokens ``known``."""
    from mtg_utils._analysis.links.deaths import _narrowing

    asked = {part for token in _narrowing(one) for part in _split(token)}
    return bool(asked.difference(known) or _WORN.intersection(filter_predicates(one)))


def _split(token: str) -> list[str]:
    """The arms of a narrowing token ("Either:Attacking|Blocking", "Subtype:Elf|Orc"),
    itself where it has none."""
    if token.startswith(_SUBTYPE):
        return [f"{_SUBTYPE}{one}" for one in token.removeprefix(_SUBTYPE).split("|")]
    return token.removeprefix("Either:").split("|")


def held_by(row: str, watched: object) -> set[str]:
    """The narrowing tokens the kinds that enter in ``row`` answer: those a file counts
    (their tokens too: HIGH for "nontoken"), and any subtype where a step stands."""
    parts = row.split(_JOINED)
    lands = [one for one in parts if one.startswith(f"{LANDS}:")]
    named = [one.partition(having.ENTERS)[2] for one in parts if one not in lands]
    held = {token for kinds in named if kinds for token in kinds.split(" & ")}
    held |= {f"{_SUBTYPE}{one.split(':')[1]}" for one in lands}
    if _ladder(ONE_KIND) in parts:
        arms = arms_of(watched)
        held |= {f"{_SUBTYPE}{one}" for arm in arms for one in filter_subtypes(arm)}
    return held | {"NonToken"} if held else held


def _kinds(watched: object) -> tuple[str, ...]:
    """What a filter names, a word each: a token, its card types, a legendary permanent;
    ``""`` for any permanent."""
    if "Token" in filter_predicates(watched):
        return ("Token",)
    # a legendary creature is counted among the legendary permanents (HIGH: by the
    # others), never among all the creatures
    if any(
        tag_of(prop) == "HasSupertype" and getattr(prop, "value", None) == "Legendary"
        for prop in list_field(watched, "properties")
    ):
        return ("Legendary",)
    types = [t for t in filter_core_types(watched) if t not in ("Permanent", "Card")]
    if _is_a_creature(watched, types):
        return ("Creature",)
    return tuple(types) or ("",)


def _is_a_creature(watched: object, types: Collection[str]) -> bool:
    """Whether what a filter names is a creature by all it says, of a kind besides: "an
    artifact creature", never an artifact beside a creature, and "another Zombie"."""
    if "Creature" in types:
        words = list_field(watched, "type_filters")
        return len(types) > 1 and set(types) <= {w for w in words if isinstance(w, str)}
    named = {word.lower() for word in filter_subtypes(watched)}
    return not types and bool(named) and named <= CREATURE_TYPES


def _of_a_kind(narrowed: Iterable[str], colours: Iterable[str] = ()) -> str:
    """The row of a permanent of one of several subtypes entering: those a file counts
    added, and the ladder's step, once, for those it counts none of ("another Dwarf or
    Equipment"); ``""`` where no subtype is named. A land type's names the asking
    card's ``colours`` (phase's words) beside it (:data:`LANDS`)."""
    from mtg_utils._analysis.links.cost_impact import _COLOUR_LETTERS

    named = [t for t in narrowed if _SUBTYPE in t]
    if len(named) != 1:
        return ""
    letters = "".join(_COLOUR_LETTERS[one] for one in colours)

    def row_of(arm: str) -> str:
        if having.enters(row := having.ENTERS + arm):
            return row
        land = arm.removeprefix(_SUBTYPE)
        if having.lands_counted(land):
            return f"{LANDS}:{land}:{letters}"
        return _ladder(ONE_KIND)

    return _JOINED.join(dict.fromkeys(row_of(arm) for arm in _split(named[0])))


def of_a_kind_cast(subtypes: Iterable[str], whose: str, beside: str) -> str:
    """The row of a spell of one of the ``subtypes`` cast: as often as a permanent of
    the kind enters (its tokens too: high), or the ladder's step; ``beside``: the row
    of another arm of the "or" that names them."""
    one = of_players(_of_a_kind([_SUBTYPE + "|".join(subtypes)]), whose)
    return _JOINED.join(row for row in (beside, one) if row)


def widened(tree: ConceptTree, unit: AbilityUnit, others: object) -> str:
    """The row of an event the boost family's own table does not name: ``others`` is
    the permanent it watches, the card itself left out. ``""`` where nothing answers."""
    from mtg_utils._analysis.links import fed
    from mtg_utils._analysis.links.boosts import NO_ROW, _side_of
    from mtg_utils._analysis.links.deaths import _combat_event, _narrowing
    from mtg_utils._analysis.links.terms import condition_leaves

    trig = cast("Any", unit.node)
    event = trigger_def_event(trig)
    watched = getattr(trig, "valid_card", None)
    itself = tag_of(watched) in (None, "SelfRef")
    if getattr(trig, "mode", None) == "YouAttack":
        # phase's mode names the attack alone, the trigger's player whose it is
        return ATTACKS_YOU if _theirs(trig) else YOU_ATTACK
    if event == ENTERS_OR_ATTACKS:
        return ENTERS_OR_ATTACKS if itself else ""
    if event == "manaexpend":
        return f"{EXPENDED}:{trig.expend_threshold}"
    if event == "taps" and itself:
        if getattr(trig, "tap_cause", None) not in (None, MISSING):
            # "to pay a teamwork cost": no attack brings it, and no file counts it
            return placed_row(event)
        return TAPPED if "Creature" in tree.card_types else TAPPED_FOR_MANA
    if combat := _combat_event(tree, unit):
        return f"{COMBAT}:{combat}"
    if event == "damage_received" and tag_of(watched) is None:
        return _a_player_dealt(trig)
    if event == "damage_received" and itself and "Creature" in tree.card_types:
        # a creature that fights another is dealt damage back (CR 510.2; LOW: a
        # spell's damage), never noncombat damage
        past = getattr(trig, "damage_kind", None) == _PAST_COMBAT
        return NO_ROW if past else f"{COMBAT}:damage_creature"
    if event == "deals_damage":
        return HITS if hits_a_player(trig) else ""
    if event == "attacks" and tag_of(others) == "Typed":
        # "an Elf you control attacks": each that does, of a kind a file counts
        kinds = [k for k in _narrowing(others) if k not in ("Another", "Attacking")]
        theirs = side_named(others) == "theirs"
        return (
            ATTACKERS if kinds and not theirs and asked_kind(ATTACKERS, kinds) else ""
        )
    if event == "changes_zone" and (ways := list_field(trig, "zone_change_clauses")):
        return _JOINED.join(row for row in map(_of_a_way, ways) if row)
    if event == "changes_zone":
        there = condition_leaves(getattr(trig, "condition", None))
        if watched is None and any(tag_of(leaf) == "SourceInZone" for leaf in there):
            return ""  # "when it enters from anywhere other than a graveyard": its own
        zones = {getattr(trig, "origin", None), *list_field(trig, "origin_zones")}
        if "Graveyard" in zones:
            return _ladder(FROM_GRAVEYARD)
        anywhere = zones == {None} and getattr(trig, "destination", None) == "Graveyard"
        dies = anywhere and "Creature" in filter_core_types(watched)
        # "creature cards are put into your graveyard from anywhere": most of them die
        # (LOW: the discarded and the milled ones; HIGH: the exiled ones)
        if "Battlefield" not in zones and not dies:
            return _ladder(TO_GRAVEYARD)
        event = "leaves"
    if event in ("enters", "sacrificed") or event in _GONE:
        if itself or tag_of(others) not in ("Typed", "Or"):
            return ""
        if "FaceDown" in filter_predicates(others):
            return _ladder(FACE_DOWN)
        if event in _GONE and getattr(trig, "destination", None) in _ELSEWHERE:
            # "is returned to your hand": the rows count every way to go together
            return NO_ROW
        side = side_named(others)
        if side == "each" and _falls_on_its_player(unit):
            side = "yours"
        kinds = _narrowing(others)
        if side == "yours" and any(_SUBTYPE in token for token in kinds):
            if event == "sacrificed":
                return _ladder(ONE_KIND_GIVEN)
            if event == "enters":
                return _of_a_kind(kinds, tree.card_colours)
            if any(_kinds(one) != ("Creature",) for one in arms_of(others)):
                return ""  # "a Clue is put into a graveyard"
        moved = "leaves" if event in _GONE else event
        # "your attacking creature or an opponent's blocking one": each arm on its side,
        # two arms of one kind and side the once
        of_yours = event == "enters" and side == "yours"
        # an arm of creature types keeps its own count ("or another Nightmare": never
        # every creature), and so does "or a Vehicle"
        found = [
            (_of_a_kind(_narrowing(one), tree.card_colours) if of_yours else "")
            or (
                _of_a_side(moved, kind, side if one is others else side_named(one))
                if kind or not of_yours
                else ""
            )
            for one in arms_of(others)
            for kind in _kinds(one)
        ]
        found = list(dict.fromkeys(found))
        if not (found and all(found)):
            return ""
        named = {kind for one in arms_of(others) for kind in _kinds(one)}
        dying = event == "dies" and "Creature" in {*filter_core_types(others), *named}
        rows = parts(_JOINED.join(found))
        return _JOINED.join(f"{DYING}{row}" if dying else row for row in rows)
    if event == "taps" and _side_of(watched, group=True) == "theirs":
        # an artifact alone taps for something else; a land too, far oftener (LOW)
        return NO_ROW if filter_core_types(watched) == ("Artifact",) else ATTACKS_YOU
    if event == "becomes_target":
        # a spell of yours is :mod:`aimed`'s; an opponent's is the ladder's; anyone's,
        # both
        theirs = _ladder(THEY_AIM)
        by = aimed.aimer(getattr(trig, "valid_source", None))
        both = _JOINED.join((aimed.AT_YOURS, theirs))
        return {"theirs": theirs, "any": both}.get(by, "")
    if event == "tokencreated":
        return "enters_token"
    if event == "landplayed" and _theirs(trig):
        return THEIR_LAND
    if event in _LIFE:
        whose = whose_event(trig)
        if loses_by_your_hits(trig):
            return LIFE_TAKEN
        return _JOINED.join(of_players(row, whose) for row in _LIFE[event])
    if fed.alone(tree, unit):
        return ITS_OWN_ALONE
    own = fed.puts_on_it(tree, unit) or (
        event in _BROUGHT_BY_THE_ASKING and fed.does_it(tree, unit)
    )
    others = own or _left_to_other_cards(tree, unit)
    return _ladder(f"{event}{BESIDE_ITS_OWN}" if others else event)


def _left_to_other_cards(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the trigger ``unit`` waits for a +1/+1 counter on the card itself and no
    other line of the card puts one on anything: what other cards put on this ONE
    creature, as seldom as beside lines of its own. (A charge counter comes by the
    card's own station, CR 702.184a.)"""
    return (
        unit.trigger_event == "counter_added"
        and trigger_counter_filter(cast("Any", unit.node))[0] == "P1P1"
        and tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
        and not any(
            tag_of(node) == "PutCounter"
            for one in tree.units
            if one is not unit
            for node in one.iter_typed()
        )
    )


def _arms(filt: object) -> tuple[object, ...]:
    """The filters an "or" names, or the one."""
    return tuple(list_field(filt, "filters")) if tag_of(filt) == "Or" else (filt,)


def hits_a_player(trig: object) -> bool:
    """Whether a trigger waits for combat damage a creature of yours deals to a player
    (HIGH where any player's creature would do), or for any damage such a creature
    deals one (LOW: what it does without attacking). Only creatures deal combat damage
    (CR 510.1)."""
    in_combat = getattr(trig, "damage_kind", None) == _IN_COMBAT

    def creature(arm: object) -> bool:
        kinds = {*filter_core_types(arm), *filter_subtypes(arm)}
        return in_combat or bool(kinds & {"Creature", *CREATURE_TYPES})

    def opponent(arm: object) -> bool:
        return filter_controller(arm) == "Opponent" and not filter_core_types(arm)

    source, hurt = (getattr(trig, f"valid_{x}", None) for x in ("source", "target"))
    hitting, hit = _arms(source), _arms(hurt)
    if any(filter_controller(arm) == "Opponent" for arm in hitting):
        return False  # their creatures, and never you (Nelly Borca)
    yours = all(filter_controller(arm) == "You" for arm in hitting)
    return all(tag_of(arm) == "Typed" and creature(arm) for arm in hitting) and any(
        (tag_of(arm) == "Player" and yours) or opponent(arm) for arm in hit
    )


def _of_a_way(way: object) -> str:
    """The row of one of several ways a card moves that a trigger names, each with its
    zones and what it watches ("a creature dies or a creature card is put into a
    graveyard from a library"): a creature that dies and a permanent that goes from the
    battlefield as they are counted, a card that leaves or reaches a graveyard at the
    ladder's step; ``""`` for the card's own, once a copy."""
    from mtg_utils._analysis.links.boosts import _side_of

    watched = getattr(way, "valid_card", None)
    if tag_of(watched) == "SelfRef":
        return ""
    origin = getattr(way, "origin", None)
    named = getattr(origin, "data", None) if tag_of(origin) == "Equals" else None
    if named == "Graveyard":
        return _ladder(FROM_GRAVEYARD)
    if named != "Battlefield":
        return _ladder(TO_GRAVEYARD)
    side = _side_of(watched, group=True)
    found = [_of_a_side("leaves", kind, side) for kind in _kinds(watched)]
    dies = "Creature" in filter_core_types(watched)
    rows = parts(_JOINED.join(found)) if all(found) else []
    return _JOINED.join(f"{DYING}{row}" if dies else row for row in rows)


#: A narrowing of spells to a mana value or more.
_VALUE = "Cmc:GE:"
#: A narrowing of your spells no count answers and no step but the least fits: cast from
#: another zone, with {X}, kicked, with an Adventure, your commander.
_SELDOM_CASTS = ("From:", "InAnyZone", "HasX", "WasKicked", "HasAdventure", "IsComm")


def row_of_a_cast(token: str) -> str:
    """The row of your casts of the spells one narrowing ``token`` names: a kind of
    creature or of permanent as often as one enters (its tokens too: HIGH)."""
    from mtg_utils._analysis.links.boosts import NO_ROW

    if _SUBTYPE in token:
        named = token.removeprefix("Either:").replace(_SUBTYPE, "").split("|")
        return of_a_kind_cast(named, "yours", "")
    if having.enters(having.ENTERS + token):
        return having.ENTERS + token
    if token.startswith(_SELDOM_CASTS):
        return NO_ROW
    return {
        "FaceDown": _ladder(FACE_DOWN),
        "HasSupertype:Legendary": _YOURS["enters", "Legendary"],
        "IsChosenCreatureType": _ladder(ONE_KIND),
    }.get(token, "")


def beside_the_aimed(watched: object, at: str) -> str:
    """The row of a cast trigger that waits for a spell aimed at a creature (``at``, one
    of :mod:`aimed`'s), with the casts every other arm of its "or" names beside it ("an
    Equipment spell or a spell that targets a creature you control"). A trigger on a
    creature that "becomes the target" watches the creature, no spell: ``at`` alone."""
    from mtg_utils._analysis.links.deaths import _narrowing

    if not aimed.aimed_at(watched):
        return at
    others = (arm for arm in arms_of(watched) if not aimed.aimed_at(arm))
    rows = (casts_of(filter_core_types(one), _narrowing(one)).row for one in others)
    return _JOINED.join((at, *rows))


def casts_of(types: Iterable[str], narrowed: Iterable[str], nth: int = 0) -> Event:
    """Your casts of the spells a line names by their card ``types`` and what it
    ``narrowed`` them by, the ``nth`` of a turn alone (1: the first): the event a
    trigger on them waits for, for a line that is none ("Goblin spells you cast cost
    {1} less to cast"; ruling G731). A narrowing no file counts reads the one condition
    value, as a trigger's does; one to anything but a subtype, nothing."""
    from mtg_utils._analysis.links.boosts import _SECOND, NO_ROW, _colour_count
    from mtg_utils._analysis.links.cost_impact import kind_of, own_cast_rates_input

    kinds = own_cast_rates_input()["yours"]["own"]
    types, narrowed = tuple(types), tuple(narrowed)
    kind = kind_of(types, ()) or "all"
    dear = "" if types else kind_and_value(narrowed)
    row, colours, part = f"cast:{dear or kind}", 0, False
    for token in () if dear else narrowed:
        counted = kind_of((), (token,))
        if one := _colour_count(token):
            colours = one
        elif counted in kinds and row == "cast:all":
            row = f"cast:{counted}"
        elif found := row_of_a_cast(token):
            row = found
        elif not token.startswith("Non:") or counted:
            part = True
    if nth > 1:
        # the turns with that many
        alone = not (part or colours) and row == f"cast:{kind}"
        many = nth_spell("yours", kind, nth) if alone else ""
        row = "second_spell" if many and (kind, nth) == ("all", _SECOND) else many
        row, part, colours = row or NO_ROW, False, 0
    return Event(row, once=nth > 0, narrowed=part, colours=colours, nontoken=True)


def kind_and_value(narrowed: Iterable[str]) -> str:
    """The kind of spell two narrowings name together, one of them a mana value or more
    ("a colorless spell with mana value 7 or greater"), where :func:`casts_by_set`
    counts just those (``colourless|7``); ``""`` for any other."""
    from mtg_utils._analysis.links.cost_impact import kind_of

    values = {token: token.removeprefix(_VALUE) for token in narrowed}
    kinds = [token for token, value in values.items() if token == value]
    asked = [value for token, value in values.items() if token != value]
    both = f"{kind_of((), kinds)}|{'|'.join(asked)}"
    return both if both in casts_by_set()["kinds"] else ""


def nth_spell(whose: str, kind: str, nth: int) -> str:
    """The row of the ``nth`` spell of a ``kind`` a player casts in a turn: the turns
    with at least that many (``turn_events``); ``""`` where no file counts it."""
    return of_players(f"{_NTH[kind]}:{nth}", whose) if kind in _NTH and nth else ""


def nth_draw(nth: int) -> str:
    """The row of the ``nth`` card a player draws in a turn from the third on: their own
    turns with at least that many drawn (``how_many.board_counts``' ``drawn``; LOW: a
    draw on another's turn is in no count); ``""`` where no file counts it."""
    most = max(map(len, how_many.board_counts()[_DRAWN].values()))
    return f"{_DRAWN}:{nth}" if 0 < nth <= most else ""


def of_players(row: str, whose: str) -> str:
    """``row``, which counts a player's own event, for the players ``whose`` names:
    yours; an opponent's (``theirs``), the same count on their turn and on yours after
    it; any player's, the two together."""
    if not row or whose == "yours":
        return row
    theirs = f"{_MIRRORED}{row}"
    return theirs if whose == "theirs" else _JOINED.join((row, theirs))


def on_your_side(event: Event) -> Event:
    """``event`` with an opponent's part of its row taken out."""
    parts = [
        one.replace("any:", "cast:", 1) if one.startswith("any:") else one
        for one in event.row.split(_JOINED)
        if not one.removeprefix(DYING).startswith((_MIRRORED, "theirs:"))
    ]
    return replace(event, row=_JOINED.join(parts)) if parts else event


def loses_by_your_hits(trig: object) -> bool:
    """Whether a trigger waits for an opponent to lose life: each creature of yours that
    hits them makes them lose its own damage (CR 120.3a), so its event is the counted
    hits (LOW: what they pay, and what you drain, is not among them). Not where it asks
    how much ("exactly 1 life": few creatures deal just that) or the loser's own turn
    ("for the first time during each of their turns"), where none of yours attacks."""
    waits_for = trigger_def_event(cast("Any", trig))
    theirs = waits_for == "life_lost" and whose_event(trig) == "theirs"
    asked = getattr(trig, "condition", None)
    loser = tag_of(getattr(asked, "player", None)) == "TriggeringPlayer"
    on_theirs = tag_of(asked) == "DuringPlayersTurn" and loser
    return theirs and not (_asks_an_amount(trig) or on_theirs)


def whose_event(trig: object) -> str:
    """Whose event a trigger on what a PLAYER does waits for (they draw, discard, gain
    or lose life): the player it names, any player where it names none."""

    named = getattr(trig, "valid_target", None)
    if tag_of(named) in (None, "Player"):
        return "any"
    return "theirs" if tag_of(named) != "Controller" and _theirs(trig) else "yours"


def _of_a_side(moved: str, kind: str, side: str) -> str:
    """The row of a permanent of a ``kind`` coming, going or given up on a side."""
    key = moved, kind
    yours = _YOURS.get(key, "")
    theirs = _THEIRS.get(key) or of_players(yours, "theirs")
    if side != "each":
        return yours if side == "yours" else theirs
    both = _JOINED.join((yours, theirs)) if yours and theirs else ""
    return _EACH.get(key) or both


def names(row: str, narrowed: Iterable[str]) -> bool:
    """Whether ``row`` answers all of what its event's permanent is ``narrowed`` by: a
    step of the ladder was placed for the event as it is worded, a counted kind that
    enters holds the kind it names (its tokens too: HIGH for "nontoken")."""
    parts = {one.removeprefix(_MIRRORED) for one in row.split(_JOINED)}
    said = {"Token"} if parts <= _TOKENS else set()
    if all(part.endswith("_legendary") for part in parts):
        said = {"HasSupertype:Legendary"}
    if _stated(row) is not None:
        return True
    if having.ENTERS in row:
        said = held_by(row, None)
        return all(said.intersection(_split(token)) for token in narrowed)
    return all(token in said for token in narrowed)


def _a_player_dealt(trig: object) -> str:
    """The row of "whenever an opponent is dealt damage" and "whenever you're dealt
    damage", a player's event and never the creature's own: the hits on that player
    (LOW: what else deals them damage); the least step where the damage is no combat's
    or its source no creature ("a red instant or sorcery spell you control")."""
    from mtg_utils._analysis.links.boosts import NO_ROW

    source = getattr(trig, "valid_source", None)
    elsewhere = source is not None and "Creature" not in filter_core_types(source)
    if elsewhere or getattr(trig, "damage_kind", None) == _PAST_COMBAT:
        return NO_ROW
    return HITS if _theirs(trig) else HIT_YOU


def _theirs(trig: object) -> bool:
    """Whether the player a trigger names is an opponent of yours."""
    from mtg_utils._analysis.links.boosts import _side_of

    named = getattr(trig, "valid_target", None)
    return tag_of(named) == "Typed" and _side_of(named, group=True) == "theirs"


@functools.cache
def _steps() -> Mapping[str, str]:
    """The ladder's step of each event nobody counted (:data:`LADDER_ROW`)."""
    from mtg_utils._analysis.links import quick_pass

    return quick_pass.row(LADDER_ROW)["steps"]


def _ladder(event: str) -> str:
    """The row of an event nobody counted, ``""`` where the ladder has none."""
    return event if event in _steps() else ""


def placed_row(event: str) -> str:
    """The ladder's row of an event nobody counted: its own, or that of any other."""
    return _ladder(event) or "other"


def parts(row: str) -> list[str]:
    """The rows a joined ``row`` adds."""
    return row.split(_JOINED)


def kind_counted(row: str) -> bool:
    """Whether ``row`` is a kind of permanent entering that a file counts, alone or
    beside your casts of another kind ("a noncreature spell or a Dragon spell")."""
    kinds = [one for one in parts(row) if not one.startswith("cast:")]
    return bool(kinds) and all(having.enters(one) is not None for one in kinds)


def is_placed(row: str) -> bool:
    """Whether ``row`` is a step of the ladder, for an event nobody counted."""
    return row in _steps()


def is_placed_on(row: str, board: Board) -> bool:
    """:func:`is_placed`, or a land of a type that was counted on limited alone (a Gate,
    a Desert), read on another board."""
    who, _, of = row.partition(":")
    if who != LANDS or not of:
        return is_placed(row)
    named, _, colours = of.partition(":")
    return having.of_a_land_type(named, colours, 1, board) is None


def placed_share(row: str) -> float:
    """How often an event of the ladder's ``row`` comes a turn."""
    from mtg_utils._analysis.links import quick_pass

    return quick_pass.step(_steps()[row])


def _stated(row: str) -> float | None:
    """The ladder's step for ``row`` a turn, ``None`` for a counted one."""
    return placed_share(row) if is_placed(row) else None


def _of_a_file(row: str, turn: int, board: Board, *, once: bool) -> Sides | None:
    """A row of the files of events, or of a kind of creature entering."""
    counted = having.event_curves(row, board)
    if counted is None:
        return None

    def at(side: str) -> float:
        series = counted.get(side, {}).get("share" if once else "mean") or [0.0]
        return float(series[min(turn, len(series)) - 1])

    return at("own"), at("after")


def _turns_a_time(event: str, turn: int, *, after: bool) -> float:
    """How many turns with one or more of ``event`` each time it comes is worth."""
    every = turn_events.per_turn(event, turn, after=after)
    once = turn_events.at_least(event, 1, turn, after=after)
    return min(1.0, once / every) if every else 1.0


@functools.cache
def casts_by_set() -> Mapping[str, Any]:
    """The casts of the kinds only some sets have, in the average deck of the sets that
    print cards waiting for one, and under ``sets`` every kind a card asks for in each
    set's average deck (``data/casts_by_set.json``, G723.4)."""
    path = files("mtg_utils").joinpath("data/casts_by_set.json")
    return json.loads(path.read_text(encoding="utf-8"))


def casts_in(
    board: Board | None, side: str, whose: str, kind: str
) -> list[float] | None:
    """The mean casts of a ``kind`` on turns 1 to 20 in the sets the asking card is
    played in (``Board.sets``), each by how much of it they play; ``None`` where one of
    them has too few to hold a row, and for a card or a board with no sets."""
    if board is None or not board.sets:
        return None
    counted = casts_by_set()["sets"]
    rows = [(part, counted[at][side][whose].get(kind)) for at, part in board.sets]
    if any(row is None for _part, row in rows):
        return None
    return [
        math.fsum(part * row[turn] for part, row in rows)
        for turn in range(len(rows[0][1]))
    ]


def _casts(who: str, kind: str, turn: int, board: Board) -> Sides:
    """The counted casts of a kind of spell, yours, an opponent's or either's, in the
    sets the asking card is played in (:func:`casts_in`), else joined: a kind only some
    sets have as :func:`casts_by_set` counts it. Spells of any kind are every set's."""
    if kind.startswith("non:"):
        every, those = (
            _casts_of(who, one, turn, board)
            for one in ("all", kind.removeprefix("non:"))
        )
        return every[0] - those[0], every[1] - those[1]
    return _casts_of(who, kind, turn, None if kind == "all" else board)


def _casts_of(who: str, kind: str, turn: int, board: Board | None) -> Sides:
    from mtg_utils._analysis.links.boost_impact import _CASTERS
    from mtg_utils._analysis.links.cost_impact import own_cast_rates_input

    casts, asked = own_cast_rates_input(), casts_by_set()["kinds"].get(kind)

    def on(rows: Iterable[tuple[str, str]]) -> float:
        series = [
            casts_in(board, side, whose, kind)
            or (asked[side][whose] if asked else casts[side][whose][kind]["mean"])
            for side, whose in rows
        ]
        return sum(float(one[min(turn, len(one)) - 1]) for one in series)

    mine, after = _CASTERS[who]
    return on(mine), on(after)


# :func:`sides`'s answers on each board object (``card_reads.kept_on``)
_SIDES_KEPT: dict = derived_memo()


def sides(
    row: str, board: Board, turn: int, *, once: bool = False, colours: int = 0
) -> Sides:
    """How often what ``row`` counts comes on your own turn ``turn`` and on the
    opponent's after it; ``once``: how many of those turns bring one or more. A row
    nothing holds reads the board's one stated rate (``Board.event_rate``), on your
    turn."""
    kept = kept_on(_SIDES_KEPT, board)
    asked = row, turn, once, colours
    if (got := kept.get(asked)) is None:
        if len(kept) >= KEPT_MOST:
            kept.clear()
        got = kept[asked] = _sides(row, board, turn, once=once, colours=colours)
    return got


def _sides(row: str, board: Board, turn: int, *, once: bool, colours: int) -> Sides:
    from mtg_utils._analysis.links.boost_impact import _CASTERS, _unlocks, event_rates
    from mtg_utils._analysis.links.boosts import UNLOCKS

    who, _, kind = row.partition(":")
    counted: Sides | None
    if row.startswith(DYING) and _JOINED not in row:
        every = sides(row.removeprefix(DYING), board, turn, once=once, colours=colours)
        dying = deaths_among_leavings(board, turn)
        return every[0] * dying, every[1] * dying
    if who == _ANYONES:
        row = f"{_YOUR_CAST}:{kind}{_JOINED}{_OPPONENTS}:{kind}"
    if board.opponents > 1 and _JOINED not in row and _is_an_opponents(row):
        # from each of them, each on a turn of their own
        one = replace(board, opponents=1)
        own, after = sides(row, one, turn, once=once, colours=colours)
        own *= board.opponents
        return (min(own, 1.0) if once else own), after * board.opponents
    if _JOINED in row:
        each = [
            sides(one, board, turn, once=once, colours=colours)
            for one in _counted_together(row, board)
        ]
        return _together_or_added(each, row, board, once=once)
    if row == ITS_OWN_ALONE:
        counted = 0.0, 0.0
    elif row == LIFE_TAKEN:
        paid = sides(f"{_MIRRORED}you_lose_life", board, turn, once=once)[1]
        counted = sides(HITS, board, turn, once=once)[0], paid
    elif row == UNLOCKS:
        counted = _unlocks(turn), 0.0
    elif row == ANY_DIED:
        counted = _deaths_of_any(turn, once=once)
    elif row in aimed.EVENTS:
        counted = (
            aimed.a_round(row, turn, ("own",), board),
            aimed.a_round(row, turn, ("after",), board),
        )
    elif row == LANDS:
        counted = board.land_drop_on(turn), 0.0
    elif who == LANDS:
        named, _, colours_of = kind.partition(":")
        share = having.of_a_land_type(named, colours_of, turn, board)
        # a type its own sets alone play has no count on another board: the step of
        # one kind entering, a turn of yours
        own = _stated(ONE_KIND) if share is None else board.land_drop_on(turn) * share
        counted = own or 0.0, 0.0
    elif row == THEIR_LAND:
        counted = 0.0, board.land_drop_on(turn)
    elif row.startswith(_MIRRORED) and row not in turn_events.known():
        # an opponent's own turn is the one after yours
        after, own = sides(row.removeprefix(_MIRRORED), board, turn, once=once)
        counted = own, after
    elif row == YOU_ATTACK:
        counted = float(having.turn_counts()["attackers"][_key(turn)][0]), 0.0
    elif row == ATTACKERS:
        many = having.turn_counts()["attackers"][_key(turn)][0]
        counted = float(many) if once else having.attackers_a_turn(turn), 0.0
    elif row == LONE_ATTACK:
        counted = having.attacks_alone(turn), 0.0
    elif row.startswith(ANY_ATTACK):
        most = int(row.removeprefix(ANY_ATTACK))
        share = float(having.turn_counts()["attackers"][_key(turn)][most - 1])
        counted = share, share * board.opponents
    elif row in (ENTERS_OR_ATTACKS, TAPPED):
        counted = board.attack_rate, 0.0
    elif who in (STEP, PASSED_STEP):
        others = float(board.opponents)
        counted = float(kind != "theirs"), 0.0 if kind == "yours" else others
    elif row == TAPPED_FOR_MANA:
        counted = _tapped_for_mana(turn), 0.0
    elif row == aimed.LEAVES_ALIVE:
        # a round's, whole, on the turn a card comes too
        counted = 0.0, board.your_creatures_leaving(row, turn)
    elif who == COMBAT:
        blocking = board.combat_rate(kind, attacking=False)
        counted = board.combat_rate(kind) - blocking, blocking
    elif who == _DRAWN and kind.isdigit():
        drawn = having.or_more(how_many.board_counts()[_DRAWN], turn)
        counted = sum(share for n, share in drawn if n >= int(kind)), 0.0
    elif kind.isdigit():
        # so many of an event in the turn
        counted = (
            turn_events.at_least(who, int(kind), turn),
            turn_events.at_least(who, int(kind), turn, after=True),
        )
    elif once and who == _YOUR_CAST and kind in _NTH:
        # one spell or more: the casts, less those that share a turn with another
        first = _NTH[kind]
        counted = cast(
            "Sides",
            tuple(
                casts * _turns_a_time(first, turn, after=after)
                for casts, after in zip(
                    _casts(who, kind, turn, board), (False, True), strict=True
                )
            ),
        )
    elif who in _CASTERS:
        counted = _casts(who, kind, turn, board)
    elif (stated := _stated(row)) is not None:
        # an opponent aims on their turn, the others' step is on yours
        counted = (0.0, stated) if row == THEY_AIM else (stated, 0.0)
    else:
        counted = _of_a_file(row, turn, board, once=once) or (board.event_rate, 0.0)
    share = event_rates()["colours"]["one" if colours == 1 else "either"]
    own, after = (n * share if colours else n for n in counted)
    return (min(own, 1.0), min(after, 1.0)) if once else (own, after)


def _counted_together(row: str, board: Board) -> list[str]:
    """The rows of a joined ``row``, two sides' as the one that counts them together
    (:data:`_BOTH_SIDES`; counted between two players, so with one opponent)."""
    rows = parts(row)
    if board.opponents == 1:
        for pair, together in _BOTH_SIDES.items():
            if set(pair) <= set(rows):
                rows = [together, *(one for one in rows if one not in pair)]
    return rows


def _deaths_of_any(turn: int, *, once: bool) -> Sides:
    """How many creatures of either side die on your own turn ``turn`` and on the
    opponent's after it; ``once``: how many of those turns see one or more."""
    counts = how_many.board_counts()

    def on(rows: Mapping[str, list[float]]) -> float:
        held = rows[str(min(turn, len(rows)))]
        return float(held[0] if once else sum(held))

    return on(counts[ANY_DIED]), on(counts[f"{ANY_DIED}_after"])


def _tapped_for_mana(turn: int) -> float:
    """The share of your lands you tap for mana on own turn ``turn``: the mana you
    spend over the lands you have (a land that gives one)."""
    lands = sum(n * share for n, share in having.lands_out(turn))
    spent = turn_events.per_turn("mana_spent", turn)
    return min(1.0, spent / lands) if lands else 0.0


def _is_an_opponents(row: str) -> bool:
    """Whether ``row`` counts what an opponent does or loses: on a board with several,
    each of them brings it (``Board.opponents``). What they aim or send at YOU they
    share among the players, so those rows stay one player's, and so do those of the one
    creature a thing is on (:func:`of_its_bearer`)."""
    if row.removeprefix(_MIRRORED).startswith(_ITS_OWN):
        return False
    return row != HIT_YOU and row.removeprefix(DYING).startswith(
        (_MIRRORED, f"{_OPPONENTS}:")
    )


def _turns_of_others(row: str, board: Board) -> int:
    """How many opponents' turns a round of ``row`` is counted over: each opponent's own
    for what they bring, else the one figure."""
    theirs = any(
        _is_an_opponents(r) or r.startswith(f"{_ANYONES}:") for r in parts(row)
    )
    return board.opponents if theirs else 1


def _key(turn: int) -> str:
    return str(min(turn, len(having.turn_counts()["attackers"])))


def on_turn(event: Event, board: Board, turn: int) -> Sides:
    """How often ``event`` comes on your own turn ``turn`` and on the opponent's after
    it; a narrowing no file counts at the one condition value (row Q1.1)."""
    own, after = asked_sides(event, board, turn)
    mine = 0.0 if event.after else own + event.beside
    return min(mine, 1.0) if event.once else mine, 0.0 if event.own else after


def asked_sides(event: Event, board: Board, turn: int) -> Sides:
    """:func:`sides` of ``event``'s row, at the share of what it is asked of
    (:func:`narrow_share`): where that is half of YOUR creatures, each side's row at its
    own share (:func:`half_of`)."""
    if not of_a_type(event, board):
        return _at_its_share(event, board, turn)
    rows = _each_side(event.row)
    types = [row for row in rows if _type_entering(row)]
    others = [replace(event, row=row) for row in rows if row not in types]
    each = [_at_its_share(one, board, turn) for one in others]
    if types:
        each.append(_types_entering(event, types, board, turn))
    return _together_or_added(each, event.row, board, once=event.once)


def _types_entering(event: Event, rows: list[str], board: Board, turn: int) -> Sides:
    """How often a creature of the types whose entering ``rows`` count enters under your
    control, or is cast, on a board that counts none: half of your creatures that enter,
    or what the average deck that asks for them has, where that is more."""
    each = _half_or_counted(event, rows)
    return max((_at_its_share(one, board, turn) for one in each), key=sum)


def _half_or_counted(event: Event, rows: list[str]) -> tuple[Event, Event]:
    """``event`` as half of your creatures that enter (:func:`half_of`), all the types
    ``rows`` count as one kind, and as the rows count it."""
    kinds = [_type_entering(row) for row in rows]
    kind = kinds[0] if len(kinds) == 1 else "Either:" + "|".join(kinds)
    return (
        replace(event, row="enters_creature", of=kind),
        replace(event, row=_JOINED.join(rows), of=""),
    )


def _at_its_share(event: Event, board: Board, turn: int) -> Sides:
    own, after = sides(event.row, board, turn, once=event.once, colours=event.colours)
    share = narrow_share(event, turn, board)
    return own * share, after * share


def _together_or_added(
    each: Collection[Sides], row: str, board: Board, *, once: bool
) -> Sides:
    """What several events of one ``row`` bring in all; ``once``: the turns that bring
    none of them out."""
    if not once:
        own, after = (sum(side) for side in zip(*each, strict=True))
        return own, after
    most = _turns_of_others(row, board)
    mine = math.prod(1 - min(n, 1.0) for n, _after in each)
    others = math.prod(1 - min(n / most, 1.0) for _own, n in each)
    return 1 - mine, most * (1 - others)


def deaths_among_leavings(board: Board, turn: int) -> float:
    """How many of your creatures that leave the battlefield in a round die."""
    gone = board.your_creatures_leaving("leaves", turn)
    dying = board.your_creatures_leaving("dies", turn)
    return min(1.0, dying / gone) if gone else 1.0


def over(
    event: Event,
    board: Board,
    profiles: Iterable[tuple[int, Iterable[tuple[int, float]]]],
    early: Mapping[int, float] | None = None,
) -> Profile:
    """How often ``event`` comes over the turns a card is out (``profiles``:
    ``impact.arrival_profiles``), by own turn: on the turn it arrives the opponent's
    turn after it and the card's own entering, on each later one both. A warped
    permanent is there for its own turn alone (``impact.OneTurn``, CR 702.185a): that
    turn's events of others, HIGH: its own cast leaves less mana for them. ``early``: by
    the turn a thing comes, the share of it on a creature that may fight on that very
    turn (:func:`_seen_early`)."""
    from mtg_utils._analysis.links.impact import OneTurn

    warped = isinstance(board.face, OneTurn)
    others = not event.row.startswith((TAPPED, ENTERS_OR_ATTACKS, COMBAT))
    out: dict[int, float] = {}
    for came, turns in profiles:
        for turn, weight in turns:
            own, after = on_turn(event, board, turn)
            # a land gives its mana on the turn it comes; a card cast before combat
            # sees that turn's attack (LOW all the same: of the copies of HYDRA
            # Infiltration that came .51 saw one on that turn, here .33)
            whole = turn > came or event.row == TAPPED_FOR_MANA
            whole = whole or counts_attackers(event) or event.row == LIFE_TAKEN
            here = own if whole else float(event.itself) + event.beside
            here += 0.0 if whole else own * _seen_early(event, came, early)
            if warped:
                here, after = here + own * (others and not whole), 0.0
            out[turn] = out.get(turn, 0.0) + weight * (here + after)
    return tuple(sorted(out.items()))


def _seen_early(event: Event, came: int, early: Mapping[int, float] | None) -> float:
    """The share of a thing's copies that see their creature's own fight, or a step that
    is still to come, on the turn ``came`` they come: a creature there before it may
    attack (CR 302.6). LOW for what else comes later that turn, a spell."""
    if not early or not event.row.startswith((f"{COMBAT}:", f"{STEP}:")):
        return 0.0
    return early.get(came, 0.0)


def first(
    event: Event,
    board: Board,
    profiles: Iterable[tuple[int, Iterable[tuple[int, float]]]],
) -> Profile:
    """When ``event`` first comes while the card is out, by own turn, for a trigger that
    goes off once ("whenever you sacrifice a Food, ... put this creature on the bottom
    of its owner's library"): the share of each turn's two halves that bring one or
    more, where none came before."""
    asked, out = replace(event, once=True), {}
    others = _turns_of_others(event.row, board)
    for came, turns in profiles:
        none = 1.0
        for turn, weight in turns:
            own, after = on_turn(asked, board, turn)
            here = own if turn > came else float(event.itself) + event.beside
            still = none * (1 - min(here, 1.0)) * (1 - after / others) ** others
            out[turn] = out.get(turn, 0.0) + weight * (none - still)
            none = still
    return tuple(sorted(out.items()))


def a_turn(
    event: object,
    board: Board,
    profiles: Iterable[tuple[int, Iterable[tuple[int, float]]]],
) -> float:
    """How often ``event`` comes a turn the card is out, over all its turns; the board's
    one stated rate for an event no row holds."""
    if not isinstance(event, Event):
        return board.event_rate
    kept = [(came, tuple(turns)) for came, turns in profiles]
    out = sum(weight for _came, turns in kept for _turn, weight in turns)
    return sum(n for _turn, n in over(event, board, kept)) / out if out else 0.0


def brought(link: object) -> float:
    """How often a turn out the card's own lines bring the event of a ``link`` a number
    has read (:func:`fed.on`)."""
    event = getattr(link, "rate_event", None)
    return event.beside if isinstance(event, Event) else 0.0


def counts_attackers(event: object) -> bool:
    """Whether an attack trigger's event is counted by how many attack
    (:data:`LONE_ATTACK`, :data:`ANY_ATTACK`), and so is no attack of its own card."""
    row = event.row if isinstance(event, Event) else ""
    return row == LONE_ATTACK or row.startswith(ANY_ATTACK)


def is_counted(event: object) -> bool:
    """Whether an event of a link (``rate_event``) is counted, not a step of the ladder
    or a row nothing holds."""
    if not isinstance(event, Event):
        return bool(event)
    from mtg_utils._analysis.links.boosts import NO_ROW

    return event.row != NO_ROW and _stated(event.row) is None
