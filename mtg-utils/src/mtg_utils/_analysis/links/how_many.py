"""HOW MANY of a kind a player has on an own turn: the one answer every family asks
(ADR-0070's amendment "how many of a kind you have"): :func:`key_of` names what a
quantity of the tree counts, :func:`levels` gives its spread, (number, share of own
turns), or ``()`` where no file answers. A count another module already reads
(``boosts._count_key``: your creatures, lands, a basic type, devotion, a graveyard, a
kind of permanent) keeps its key and its reading; this module holds the rest.

Counted (``data/board_counts.json``): nonland permanents, cards in hand, names among
your lands, cards drawn this turn, the life the opponent lost this turn, your creatures
that died this turn, noncreature permanents of a subtype (Food, Shrine), tokens in.
Stated: a creature "with a +1/+1 counter" at ``Board.with_counter``; "that many" of
anything is ONE, a floor (the least the text can mean; QUICK PASS); another
creature's power is a creature's mean power (``Board.mean_power``)."""

from __future__ import annotations

import functools
import json
import math
import operator
from importlib.resources import files
from itertools import pairwise
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.costs import X_COST_VALUE
from mtg_utils._analysis.links import card_kinds, having, turn_events
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    ENTERS_EVENTS,
    _iter_typed_nodes,
    delayed_trigger_conditions,
    earthbend_effects,
    entered_this_turn,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_predicates,
    list_field,
    since_your_last_turn,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._analysis.links.life import LifeLink
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

    type Spread = tuple[tuple[int, float], ...]

#: What every key of this module opens with.
NEW = "n:"
NONLAND = NEW + "nonland"
HAND = NEW + "hand"
LAND_NAMES = NEW + "land_names"
#: The basic land types among your lands (domain).
BASIC_TYPES = NEW + "basic_types"
DRAWN = NEW + "drawn"
THEIR_LOSS = NEW + "their_loss"
DIED = NEW + "died"
#: Creatures of either side that died this turn.
DIED_ANY = NEW + "died_any"
_DEAD = (DIED, DIED_ANY)
#: Noncreature permanents of a subtype: this and ``Subtype:Food``.
PERMANENT = NEW + "permanent:"
WITH_COUNTER = NEW + "with_counter"
OTHERS_WITH_COUNTER = WITH_COUNTER + ":others"
#: Another creature's power: the creature an event or a target names.
POWER = NEW + "power"
#: Another creature's toughness, as :data:`POWER`.
TOUGHNESS = NEW + "toughness"
#: An object's mana value, by where the object is: this and a :data:`_WHERE` name.
VALUE = NEW + "value:"
LIBRARY, GRAVE, SPELL, YOURS, THEIRS = (
    "library",
    "graveyard",
    "spell",
    "yours",
    "theirs",
)
#: The excess of a fixed damage over the toughness of the creature it kills: this and
#: the damage.
EXCESS = NEW + "excess:"
#: The nonland cards "exile cards from the top of your library until you exile cards
#: with total mana value N or greater" turns up, by its N (:func:`_cards_until`).
UNTIL_VALUE = NEW + "until_value:"
#: The colours of mana spent on a cast, of your permanents: the average deck's.
COLOURS_SPENT = "colours"
#: The X you pay; where the card halves it, this, ":", the divisor, ":" and the
#: rounding.
X = NEW + "x_life"
#: Your own life total over a divisor: this and the divisor.
YOUR_LIFE_OVER = NEW + "your_life/"
#: The colours of a creature or planeswalker.
COLOURS_OF = NEW + "colours_of"
#: "For each time it was kicked": nothing on the plain cast (a way to cast that pays the
#: kicker reads its own count, ``ways``; one it does not read is LOW).
KICKED = NEW + "kicked"
#: Your party (CR 700.8); your creatures with a creature type in common; the
#: permanents of one subtype on every battlefield: this and the subtype's token.
#: No file holds these: ONE where the card itself is one of them.
PARTY = NEW + "party"
IN_COMMON = NEW + "in_common"
ANYONES = NEW + "anyones:"
PARTY_TYPES = ("Cleric", "Rogue", "Warrior", "Wizard")
#: Deeds of yours this turn no file counts and a turn may well hold none of ("for each
#: dilemma you've faced this turn"): NONE, with its word (digest G743 (12)).
DEEDS = NEW + "deeds"
#: The creatures the card itself devoured as it entered (CR 702.82b): ONE, at the chance
#: that one is there (:func:`one_to_devour`; none may be devoured, CR 702.82a, so no
#: floor); only those of a kind, of which there may well be none: NONE, with its word.
DEVOURED = NEW + "devoured"
DEVOURED_KIND = NEW + "devoured_kind"
#: The unlocked doors among your Rooms (CR 709.5c): ONE, a floor, for the count is asked
#: as one of them is unlocked; how many more there are no file holds.
DOORS = NEW + "doors"
UNREAD_KIND = "unsized: how many of a kind it devoured, which no file holds"
#: The word of an amount read at :data:`DEEDS`.
NOBODY_COUNTS = "unsized: a count of what you did this turn, which no file holds"
#: The opponents' creatures that died this turn: either side's less yours (stated: by
#: the count's own symmetry), on your own turn.
THEIR_DEAD = NEW + "their_dead"
#: "That many" of what happened: events, life gained, damage dealt or prevented.
SOME = NEW + "some"
#: What a part read at :data:`SOME` says: one is the least the text can mean.
SOME_IS_ONE = "'that many' read as ONE, a floor (the amount is not read)"
#: The X you pay: the mana you have that turn less the cost's other mana, over its
#: ``{X}`` (the coordinator's G258).
PAID_X = NEW + "x"
#: A fixed number beside a count ("one plus the number of Foods"): this, the number,
#: a colon and the count's own key.
PLUS = NEW + "plus:"

#: The keys that answer a count ``holds.kind_held`` would name a kind no file holds.
BEFORE_A_KIND = (NONLAND, WITH_COUNTER, OTHERS_WITH_COUNTER)

_POOLED = {
    NONLAND: "nonland",
    HAND: "hand",
    LAND_NAMES: "land_names",
    DRAWN: "drawn",
    THEIR_LOSS: "their_loss",
    DIED: "died",
    DIED_ANY: "died_any",
}
_SUBTYPE = "Subtype:"
#: The row of ``basic_types`` for a card no counted set plays.
_PLAIN_SETS = "plain"
_COUNTER = "Counters"
#: phase's own word for a creature counted as it left, where it was.
_ON_THE_BATTLEFIELD = "InZone"


#: The mana spent to cast the card itself: its printed mana value and the X paid.
SPENT = "n:mana_spent"
#: Whether an opponent has lost life this turn (one opponent: none or one).
LOST_LIFE = "n:lost_life"
#: The lands that came in under your control this turn: your land drop.
LAND_CAME = "n:land_came"
#: The counters of any kind on the creature asked about: one, where it has any.
ON_IT = "n:counters_on_it"
#: The mana of one kind of permanent spent on a cast ("mana from a Treasure").
MANA_FROM = "n:mana_from:"
#: The permanents of a kind attached to the card itself, or those an instruction has
#: just taken a counter from; (:data:`ATTACHED_IT`) those attached to the creature each
#: boost reaches: one, where you have any.
ANY_OF = "n:any_of:"
ATTACHED_IT = "n:attached_to_it:"
#: How far the power of the creature that died is over the card's own.
POWER_OVER = "n:power_over"
#: The permanents you have sacrificed this turn; those of one kind that came in under
#: your control this turn: this and the kind.
SACRIFICED = "n:sacrificed"
#: The same on a turn you have sacrificed one or more ("if you sacrificed one or more
#: permanents this turn, this creature deals that much damage").
SACRIFICED_SOME = "n:sacrificed:some"
CAME_IN = "n:came_in:"
#: The players a count of players names: every one, each opponent, an opponent who has
#: more cards in hand than you, one whose hand is within a bound (this, the comparison,
#: a colon and the bound).
PLAYERS = "n:players"
OPPONENTS = "n:opponents"
MORE_IN_HAND = "n:more_in_hand"
THEIR_HAND = "n:their_hand:"
#: How far your hand is short of a number, on the turns it is ("if you have fewer than
#: four cards in hand, draw cards equal to the difference"): this and the number.
SHORT_OF = "n:short_of:"
#: Two to the power of the X you pay.
TWO_TO_X = "n:two_to_x"
TWO_TO_X_ROW = "R2D.two_to_x"
#: The counters on the card itself, where each use of the asking ability puts one
#: there first: the uses so far, this one among them.
OWN_USES = "n:own_uses"
#: The same where each use puts its counter there AFTER it counts them: the uses before
#: this one.
EARLIER_USES = "n:earlier_uses"
#: The other cards of the pile a card's own ability exiled one by one, beside the one
#: that is put somewhere else ("Return a creature card exiled with this land to the
#: battlefield. Return each other card exiled with this land to its owner's hand").
REST_OF_ITS_PILE = NEW + "rest_of_its_pile"
#: The pile given up of the two a player's cards were split into, another player
#: choosing which goes where: this and the cards split. It is what the pile kept
#: leaves (:func:`pile_kept`).
HALF_OF = "n:half_of:"
#: The creature cards in your graveyard once the same line has milled cards: this, the
#: cards milled, a colon and the types of card it counts (the milled ones of each type,
#: and the creature cards that were there).
MILLED = "n:milled:"
#: The cards of a kind in a graveyard the same line has milled cards into: this, the
#: cards milled, a colon, the types counted, a colon and the graveyard's own key.
MILLED_THERE = "n:milled_there:"
#: The creatures the same line has just swept, both sides' ("where X is the number of
#: creatures exiled this way").
SWEPT = "n:swept"
#: The same of a sweep of one opponent's creatures.
SWEPT_THEIRS = "n:swept_theirs"
#: The damage to spare of the line's own hit, whose size no card prints: one at every
#: kill (HIGH: most leave none; row W5.spare_damage).
SPARE = "n:spare"
#: The loyalty counters on the planeswalker itself: as many as it is printed with (what
#: its other abilities add and take unread).
OWN_LOYALTY = "n:own_loyalty"
#: The cards in your graveyard with one name ("the number of cards named Take Inventory
#: in your graveyard"): this and the name; the copies of the card itself.
BURIED_NAME = "n:buried_name:"
#: The card types among the spells you have cast this turn.
TYPES_CAST = "n:types_cast"
#: The spells you have cast this turn other than the first, as the asking card is cast.
BESIDE_IT = "n:cast_beside_it"
#: The card types a spell has (CR 300.1), as the counted casts name them.
_SPELL_TYPES = (
    "creature",
    "instant",
    "sorcery",
    "artifact",
    "enchantment",
    "planeswalker",
    "battle",
)
#: The opponents' tapped creatures, on your own turn: those that attacked on theirs.
THEIR_TAPPED = "n:their_tapped"
#: The creature cards among the cards in graveyards the instruction before has aimed at
#: ("Exile up to two target cards from graveyards. You gain 1 life for each creature
#: card exiled this way"): this, how many it aims at, a colon and the graveyards' key.
AIMED_THERE = "n:aimed_there:"
#: Between the kinds of an :data:`ANY_OF` key ("Aura and Equipment").
ARMS = "|"


#: The noncreature tokens the file counts by kind (CR 111.10).
TOKEN_KINDS: tuple[str, ...] = tuple(
    f"{PERMANENT}Subtype:{kind}"
    for kind in ("Clue", "Food", "Lander", "Map", "Treasure")
)


def pile_kept(seen: int) -> int:
    """The cards of the pile you keep of ``seen`` cards split in two: the smaller
    half, never none (CR 700.3d: a pile can hold none, so stated LOW)."""
    return max(1, seen // 2)


@functools.cache
def board_counts() -> Mapping[str, Any]:
    """The pinned counts (``data/board_counts.json``)."""
    path = files("mtg_utils").joinpath("data/board_counts.json")
    return json.loads(path.read_text(encoding="utf-8"))


def key_of(qty: object) -> str:
    """The key of what a bare quantity counts, ``""`` where nothing answers."""
    q = cast("Any", qty)
    if since_your_last_turn(q):
        return ""
    tag = tag_of(q)
    whose = tag_of(getattr(q, "player", None)) or tag_of(getattr(q, "scope", None))
    if tag == "HandSize":
        return HAND if whose == "Controller" else ""
    if tag == "CardsDrawnThisTurn":
        return DRAWN if whose == "Controller" else ""
    if tag == "EventContextAmount":
        return SOME
    if tag == "DevouredCount":
        return DEVOURED_KIND if tag_of(getattr(q, "filter", None)) else DEVOURED
    if tag == "UnlockedDoorCount":
        mine = getattr(getattr(q, "filter", None), "controller", None) == "You"
        return DOORS if mine and not list_field(q, "qualities") else ""
    if tag == "Power":
        return "" if whose in ("Source", None) else POWER
    if tag == "ZoneChangeCountThisTurn":
        return _died(qty)
    if tag == "ObjectCount":
        return _permanents(getattr(q, "filter", None))
    if tag == "ObjectCountDistinct":
        return LAND_NAMES if _named_lands(q) else ""
    if tag == "LifeLost":
        return THEIR_LOSS if whose == "Opponent" else ""
    if tag == "BasicLandTypeCount":
        return BASIC_TYPES if getattr(q, "controller", None) in (None, "You") else ""
    return ""


def amount_key(
    count: object, before: tuple[object, ...], delivery: str
) -> tuple[str, int]:
    """(the key of an amount an instruction counts, how many times it): the count every
    family reads (``boosts._count_key``) or one of an object's own (another creature's
    toughness, a mana value by where the object comes from, the excess damage);
    ``("", 0)`` where nothing answers. ``before``: the instructions that resolve
    before it, in order. The damage a creature was dealt, or that was just
    prevented, is a creature's power (:data:`POWER`); an object's colours are "that
    many", ONE."""
    from mtg_utils._analysis.links.boosts import _count_key

    if found := _paid_or_halved(count):
        return found
    key, times = _count_key(count)
    prevented = any(tag_of(done) == "PreventDamage" for done in before)
    if key == SOME and (delivery == "triggered:damage_received" or prevented):
        return POWER, times
    if key:
        return key, times
    q = cast("Any", getattr(count, "qty", None) if tag_of(count) == "Ref" else None)
    if since_your_last_turn(q):
        return "", 0
    if (swept := just_done(q, before)).startswith(SWEPT):
        return swept, 1
    tag = tag_of(q)
    if tag == "ObjectCount" and "EquippedBy" in filter_predicates(q.filter):
        # "equipped creatures you control": no more than your Equipment (HIGH: one that
        # is attached to nothing)
        mine = filter_controller(q.filter) == "You"
        return (having.YOURS + "Subtype:Equipment", 1) if mine else ("", 0)
    if tag == "Toughness":
        return TOUGHNESS, 1
    if tag == "ObjectColorCount":
        return COLOURS_OF, 1
    if tag == "PartySize" and tag_of(q.player) == "Controller":
        return PARTY, 1
    if tag == "ObjectCountBySharedQuality" and str(q.quality) == "CreatureType":
        mine = filter_controller(q.filter) == "You"
        return (IN_COMMON, 1) if mine else ("", 0)
    if tag == "ObjectCount" and (kind := _anyones(q.filter)):
        return ANYONES + kind, 1
    if tag == "SpellsCast" and delivery == "triggered:cast_spell":
        # "each spell you've cast this turn" as one is cast: that one at least
        return SOME, 1
    if tag == "LifeLost" and tag_of(q.player) == "ScopedPlayer":
        return THEIR_LOSS, 1
    if tag == "ObjectManaValue":
        where = _where(q, before, delivery)
        return (VALUE + where, 1) if where else ("", 0)
    if tag == "PreviousEffectAmount" and str(getattr(q, "channel", "")) == "Excess":
        dealt = getattr(before[-1], "amount", None) if before else None
        if tag_of(dealt) == "Fixed":
            return f"{EXCESS}{cast('Any', dealt).value}", 1
        # a damage that is itself a count ("X damage ..., where X is the number of
        # colors of mana spent to cast this spell")
        inner, times = amount_key(dealt, (), delivery) if dealt else ("", 0)
        return (f"{EXCESS}{inner}", 1) if inner and times == 1 else ("", 0)
    if tag == "PropertyAggregate" and _crafted_with(q):
        return VALUE + YOURS, 1
    if tag == "PropertyAggregate" and greatest_toughness(q):
        # the greatest among your creatures is never below the card's own (LOW)
        return having.OWN_TOUGHNESS, 1
    if tag == "CountersOn" and tag_of(q.scope) == "Source":
        if str(q.counter_type) == "loyalty":
            return OWN_LOYALTY, 1
        if _puts_one(before):
            return OWN_USES, 1
    if found := (
        _of_this_turn(q)
        or _of_players(q)
        or _short_of(count)
        or _of_one_name(q)
        or _tapped_theirs(q)
        or _cards_buried(q)
    ):
        return found, 1
    return "", 0


def _just_swept(qty: object, swept: object) -> str:
    """The key of the creatures a sweep of ``swept`` has just taken, both players' or
    one opponent's; ``""`` for a sweep of some creatures only. What it takes beside them
    ("all creatures and enchantments") is not counted (LOW)."""
    counted = getattr(qty, "filter", None)
    arms = list_field(swept, "filters") or (swept,)
    of = [arm for arm in arms if filter_core_types(arm) == ("Creature",)]
    alike = filter_core_types(counted) in (("Creature",), ("Permanent",))
    if not alike or not of or _more_asked(counted) or filter_predicates(of[0]):
        return ""
    whose = filter_controller(of[0])
    return {None: SWEPT, "TargetOpponent": SWEPT_THEIRS}.get(whose, "")


def just_done(qty: object, before: Sequence[object]) -> str:
    """What a quantity counts of the instructions ``before`` it, in order: the excess
    damage of a hit whose size no card prints (one: Bolg of the North), every creature a
    sweep has just taken (Sunfall), the instants and sorceries in the graveyard of a
    player who has just milled (The Mouth of Sauron); ``""`` for any other."""
    q, tag = cast("Any", qty), tag_of(qty)
    last = cast("Any", before[-1] if before else None)
    done = tag_of(last)
    if tag == "PreviousEffectAmount" and str(q.channel) == "Excess":
        return SPARE
    if tag == "FilteredTrackedSetSize" and done in ("ChangeZoneAll", "DestroyAll"):
        return _just_swept(q, last.target)
    if tag == "ObjectCount" and done == "Mill" and tag_of(last.count) == "Fixed":
        kinds = filter_core_types(q.filter)
        there = "Graveyard" in filter_inzone_zones(q.filter)
        aimed = tag_of(last.target) == "Player"
        if there and aimed and set(kinds) == {"Instant", "Sorcery"}:
            grave = f"{having.GRAVEYARD}theirs:spells"
            return f"{MILLED_THERE}{last.count.value}:{ARMS.join(kinds)}:{grave}"
    return ""


def tapped_this_way(count: object, before: tuple[object, ...]) -> str:
    """The key of "a card for each Gate tapped this way" where the instruction before it
    taps any number of the Gates you control: as many as you have (HIGH: a land tapped
    for mana first is no longer there to tap); ``""`` for a kind no file counts."""
    q = cast("Any", getattr(count, "qty", None))
    tap = cast("Any", next(iter(before[-1:]), None))
    if tag_of(q) != "FilteredTrackedSetSize" or tag_of(tap) != "SetTapState":
        return ""
    if tag_of(tap.state) != "Tap" or filter_controller(tap.target) != "You":
        return ""
    named = [
        _SUBTYPE + str(word.inner)
        for word in list_field(q.filter, "type_filters")
        if getattr(word, "key", "") == "Subtype"
    ]
    lands = having.kinds_of_land()["lands"]
    return having.YOURS + named[0] if len(named) == 1 and named[0] in lands else ""


#: The life an opponent has just lost to one creature of yours that hit them: its power.
THEIR_LOSS_AT_ONCE = NEW + "their_loss_at_once"


def _lost_at_once(link: object, card: dict, board: Board, turn: int) -> float:
    """The mean of :data:`THEIR_LOSS_AT_ONCE` on own turn ``turn``: the power of your
    average creature, and the card's own for the hits its own body brings beside them
    (``fed.beside``)."""
    from mtg_utils._analysis.links import fed, gates, how_often
    from mtg_utils._analysis.links.boost_impact import stated_amount

    others = how_often.sides(how_often.LIFE_TAKEN, board, turn)[0]
    at = gates.unit_of(card, link)
    own = fed.beside(card, at[0], at[0].units[at[1]], board) if at else 0.0
    whole = others * board.mean_power() + own * stated_amount(having.OWN_POWER, card)
    return whole / (others + own) if others + own else board.mean_power()


def of_the_given(key: str, trigger: object, before: tuple[object, ...] = ()) -> str:
    """``key``, or :data:`SACRIFICED_SOME` for "that much" of what the trigger's own
    condition counts: the permanents you sacrificed this turn, one or more; or
    :data:`THEIR_LOSS_AT_ONCE` for the life an opponent has just lost."""
    from mtg_utils._analysis.links.how_often import loses_by_your_hits

    condition: Any = getattr(trigger, "condition", None)
    if key == SOME and not before and loses_by_your_hits(trigger):
        return THEIR_LOSS_AT_ONCE
    if key != SOME or before or tag_of(condition) != "QuantityComparison":
        return key
    counted = _of_this_turn(getattr(condition.lhs, "qty", None)) == SACRIFICED
    least = str(condition.comparator) == "GE" and tag_of(condition.rhs) == "Fixed"
    return SACRIFICED_SOME if counted and least and condition.rhs.value == 1 else key


def of_the_paid(key: str, before: tuple[object, ...], delivery: str) -> str:
    """``key``, or for "that many" just after a payment of life of a counted amount
    ("you may pay life equal to its power. If you do, put that many +1/+1 counters on
    it") that amount's own key: what is paid is what is placed."""
    last = cast("Any", before[-1] if before else None)
    cost = getattr(last, "cost", None) if tag_of(last) == "PayCost" else None
    if key != SOME or tag_of(cost) != "PayLife":
        return key
    paid, times = amount_key(getattr(cost, "amount", None), before[:-1], delivery)
    return paid if times == 1 else key


def aimed_there(count: object, before: tuple[object, ...], aims: int) -> str:
    """:data:`AIMED_THERE` for a count of the creature cards among the ``aims`` cards
    the instruction before it exiled from graveyards; ``""`` for any other count."""
    q = cast("Any", getattr(count, "qty", None))
    last = cast("Any", before[-1] if before else None)
    if tag_of(q) != "FilteredTrackedSetSize" or tag_of(last) != "ChangeZone":
        return ""
    from_there = filter_inzone_zones(last.target) == ("Graveyard",)
    anyones = filter_controller(last.target) is None
    if not from_there or not anyones or filter_core_types(q.filter) != ("Creature",):
        return ""
    if _more_asked(q.filter) or filter_core_types(last.target) not in ((), ("Card",)):
        return ""
    return f"{AIMED_THERE}{aims}:{having.GRAVEYARD}{having.EVERY}:creature"


#: The cards an instruction has just taken out of a graveyard, each of them or those of
#: one kind: :data:`TAKEN`, then the kind as ``graveyard_moves`` says it.
TAKEN = NEW + "taken:"


def of_the_taken(count: object, before: tuple[object, ...]) -> tuple[str, int]:
    """(the key of "for each creature card exiled this way", how many times it) where an
    instruction before it takes cards out of a graveyard (:data:`TAKEN`); ``("", 0)``
    for a kind nobody counts there and any other count."""
    node, times = cast("Any", count), 1
    if tag_of(node) == "Multiply":
        node, times = node.inner, node.factor
    q = cast("Any", getattr(node, "qty", None))
    left = any(
        tag_of(one) in ("ChangeZone", "ChangeZoneAll")
        and filter_inzone_zones(getattr(one, "target", None)) == ("Graveyard",)
        for one in before
    )
    if tag_of(q) != "FilteredTrackedSetSize" or not left or _more_asked(q.filter):
        return "", 0
    words = list_field(q.filter, "type_filters")
    non = [f"Non:{w.inner}" for w in words if getattr(w, "key", "") == "Non"]
    kinds = non or [kind for kind in filter_core_types(q.filter) if kind != "Card"]
    return (TAKEN + "".join(kinds), times) if len(kinds) <= 1 else ("", 0)


#: phase's instructions that do something to each creature of a group.
_TO_A_GROUP = frozenset({"PutCounterAll", "PumpAll"})


def of_the_group(count: object, before: tuple[object, ...]) -> str:
    """The key of "for each of those creatures", where the instruction before it put a
    counter on, or pumped, each creature you control or each other one; ``""`` for any
    narrower group and any other count."""
    last = cast("Any", before[-1] if before else None)
    if tag_of(getattr(count, "qty", None)) != "TrackedSetSize":
        return ""
    if tag_of(last) not in _TO_A_GROUP or filter_controller(last.target) != "You":
        return ""
    if filter_core_types(last.target) != ("Creature",):
        return ""
    return {(): "creatures", ("Another",): "creatures:others"}.get(
        filter_predicates(last.target), ""
    )


def of_its_own_hit(key: str, trigger: object, before: tuple[object, ...] = ()) -> str:
    """``key``, or the card's own power for "that much" of the combat damage the card
    itself has just dealt ("Whenever this creature deals combat damage to a player, it
    deals that much damage to each creature that player controls": Balefire Dragon): a
    creature deals combat damage equal to its power (CR 510.1a). What it is raised by
    then is unread (LOW). Of any other creature's hit (Starwinder) that creature's
    power. After an instruction with an amount of its own (``before``: a die, cards
    discarded) "that many" is that one's."""
    if (given := of_the_given(key, trigger, before)) != key:
        return given
    node = cast("Any", trigger)
    hits = str(getattr(node, "damage_kind", "")) == "CombatOnly"
    if key != SOME or not hits or any(map(_has_an_amount, before)):
        return key
    own = tag_of(getattr(node, "valid_source", None)) == "SelfRef"
    return having.OWN_POWER if own else POWER


def _has_an_amount(node: object) -> bool:
    """Whether an instruction says how many or how much, so that a later "that many" of
    the same ability is its own."""
    said = (getattr(node, name, None) for name in ("count", "amount"))
    return tag_of(node) == "RollDie" or any(one is not None for one in said)


def _puts_one(before: tuple[object, ...]) -> bool:
    """Whether an instruction just before puts one counter on the card itself."""
    puts = [cast("Any", node) for node in before if tag_of(node) == "PutCounter"]
    return any(
        tag_of(node.target) == "SelfRef"
        and tag_of(node.count) == "Fixed"
        and node.count.value == 1
        for node in puts
    )


def _of_this_turn(qty: object) -> str:
    """The key of what you sacrificed, or of the one kind that came in under your
    control, this turn; ``""`` for any other quantity."""
    q = cast("Any", qty)
    if tag_of(q) == "DistinctCardTypes":
        journal = getattr(q.source, "journal", None)
        yours = str(getattr(q.source, "scope", "")) == "Controller"
        return TYPES_CAST if yours and tag_of(journal) == "SpellsCast" else ""
    if tag_of(getattr(q, "player", None)) != "Controller":
        return ""
    filt = getattr(q, "filter", None)
    if tag_of(q) == "SacrificedThisTurn":
        whole = filter_core_types(filt) == ("Permanent",) and not _more_asked(filt)
        return SACRIFICED if whole else ""
    if entered_this_turn(q) and not filter_predicates(filt):
        kind = _anyones(filt)
        return CAME_IN + kind if kind and having.enters(having.ENTERS + kind) else ""
    return ""


def past_the_first(count: object) -> str:
    """The key of "each spell you've cast this turn other than the first" (one less than
    the spells you have cast, never below none); ``""`` for any other count."""
    node = cast("Any", count)
    if tag_of(node) != "ClampMin" or node.minimum != 0:
        return ""
    less = node.inner
    q = getattr(less, "inner", None) if tag_of(less) == "Offset" else None
    q = getattr(q, "qty", None) if q is not None and less.offset == -1 else None
    mine = tag_of(q) == "SpellsCast" and str(getattr(q, "scope", "")) == "Controller"
    return BESIDE_IT if mine and tag_of(getattr(q, "filter", None)) is None else ""


def _of_one_name(qty: object) -> str:
    """The key of a count of the cards of one name in your graveyard; ``""`` for any
    other quantity."""
    filt = getattr(qty, "filter", None) if tag_of(qty) == "ObjectCount" else None
    held = {tag_of(p): p for p in list_field(filt, "properties")}
    mine = filter_controller(filt) == "You" and set(held) == {"Named", "InZone"}
    if not mine or held["InZone"].zone != "Graveyard":
        return ""
    return BURIED_NAME + str(held["Named"].name).lower()


def _cards_buried(qty: object) -> str:
    """The key of a count of the cards of a kind in graveyards that the graveyards' own
    means hold ("noncreature, nonland cards in your graveyard")."""
    from mtg_utils._analysis.links.creature_body import _buried

    return _buried(qty)


def _crafted_with(qty: object) -> bool:
    """Whether a quantity is the mana value of the card exiled to craft the card itself:
    one of yours the cost gave up (CR 702.167a)."""
    q = cast("Any", qty)
    named = getattr(getattr(q, "source", None), "filter", None)
    arms = [tag_of(one) for one in list_field(named, "filters")]
    return str(q.property) == "ManaValue" and "ExiledBySource" in arms


def _tapped_theirs(qty: object) -> str:
    """:data:`THEIR_TAPPED` for a count of the opponents' tapped creatures (or one
    opponent's); ``""`` for any other quantity."""
    filt = getattr(qty, "filter", None) if tag_of(qty) == "ObjectCount" else None
    theirs = filter_controller(filt) in ("Opponent", "TargetOpponent")
    asked = theirs and filter_core_types(filt) == ("Creature",)
    return THEIR_TAPPED if asked and filter_predicates(filt) == ("Tapped",) else ""


def _more_asked(filt: object) -> bool:
    return bool(filter_predicates(filt)) or filter_controller(filt) not in (None, "You")


#: The base of :data:`TWO_TO_X`.
TWO = 1 + 1
#: What a comparison of two numbers says, by phase's word for it.
_HOLDS: Mapping[str, Callable[[float, float], bool]] = {
    "LE": operator.le,
    "LT": operator.lt,
    "GE": operator.ge,
    "GT": operator.gt,
}


def _of_players(qty: object) -> str:
    """The key of a count of players: each opponent, one who lost life this turn, one by
    the cards in their hand; ``""`` for any other quantity."""
    q = cast("Any", qty)
    if tag_of(q) != "PlayerCount":
        return ""
    who = q.filter
    named = tag_of(who)
    plain = {"OpponentLostLife": LOST_LIFE, "Opponent": OPPONENTS, "All": PLAYERS}
    if named in plain:
        return plain[named]
    asks = named == "PlayerAttribute" and tag_of(who.relation) == "Opponent"
    if not asks or tag_of(who.attr) != "HandSize":
        return ""
    bound = who.value
    held = cast("Any", getattr(bound, "qty", None))
    if tag_of(held) == "HandSize" and tag_of(held.player) == "Controller":
        return MORE_IN_HAND if str(who.comparator) == "GT" else ""
    fixed = tag_of(bound) == "Fixed" and str(who.comparator) in _HOLDS
    return f"{THEIR_HAND}{who.comparator}:{bound.value}" if fixed else ""


def _short_of(count: object) -> str:
    """The key of how far your hand is short of a number, or of two to the power of X;
    ``""`` for any other count."""
    node = cast("Any", count)
    if tag_of(node) == "Difference" and tag_of(node.right) == "Fixed":
        said = cast("Any", getattr(node.left, "qty", None))
        hand = tag_of(said) == "HandSize" and tag_of(said.player) == "Controller"
        return f"{SHORT_OF}{node.right.value}" if hand else ""
    if tag_of(node) == "Power" and getattr(node, "base", None) == TWO:
        paid = getattr(getattr(node, "exponent", None), "qty", None)
        return TWO_TO_X if getattr(paid, "name", None) == "X" else ""
    return ""


def _paid_or_halved(count: object) -> tuple[str, int] | None:
    """A multiple or a half of the X you pay, or a part of your own life total (the
    player it names may be another's: :func:`amount_on` asks whose the life is)."""
    node, times, halved = cast("Any", count), 1, None
    if tag_of(node) == "Multiply":
        times, node = node.factor, node.inner
    if tag_of(node) == "DivideRounded":
        halved, node = (node.divisor, node.rounding), node.inner
    q = cast("Any", getattr(node, "qty", None) if tag_of(node) == "Ref" else None)
    if tag_of(q) == "KickerCount" and not halved:
        return KICKED, times
    paid = tag_of(q) == "CostXPaid" or (tag_of(q) == "Variable" and q.name == "X")
    if paid and times > 0:
        return (f"{X}:{halved[0]}:{halved[1]}" if halved else X), times
    if tag_of(q) == "LifeTotal" and halved:
        return f"{YOUR_LIFE_OVER}{halved[0]}", times
    return None


def _anyones(filt: object) -> str:
    """The token of a count of one subtype's permanents, whoever controls them."""
    if tag_of(filt) != "Typed" or filter_controller(filt) or filter_predicates(filt):
        return ""
    words = list_field(filt, "type_filters")
    if len(words) != 1 or getattr(words[0], "key", "") != "Subtype":
        return ""
    word: Any = words[0]
    return _SUBTYPE + str(word.inner)


def greatest_toughness(qty: object) -> bool:
    """Whether a quantity is the greatest toughness among your creatures."""
    q = cast("Any", qty)
    filt = getattr(q.source, "filter", None)
    return (
        (str(q.function), str(q.property)) == ("Max", "Toughness")
        and filter_core_types(filt) == ("Creature",)
        and filter_controller(filt) == "You"
        and not filter_predicates(filt)
    )


#: The instructions that give up what a later one counts ("the discarded card's mana
#: value"): the last of them is what it points back to.
_GIVES_UP = ("Discard", "Sacrifice")


def _where(qty: object, before: tuple[object, ...], delivery: str) -> str:
    """Where the object whose mana value counts comes from: what a cost gave up
    (yours), a card just discarded or one off the top of a library, one from a
    graveyard, a permanent the ability aims at (with the printed bound on its mana
    value), the spell a cast trigger names; ``""`` for any other. A SPELL that deals the
    discarded card's mana value is cast for it, so its player throws a nonland card
    (stated: LOW, for they throw the dearest)."""
    if tag_of(getattr(qty, "scope", None)) == "CostPaidObject":
        given = [tag_of(node) for node in before if tag_of(node) in _GIVES_UP]
        # (a card of your hand is as one off a library: lands are among them)
        thrown = bool(given) and given[-1] == "Discard" and delivery != "spell"
        return LIBRARY if thrown else YOURS
    that_spell = tag_of(getattr(qty, "scope", None)) == "Demonstrative" and (
        delivery in ("triggered:cast_spell", "granted:triggered")
        or any(tag_of(node) == "ChangeTargets" for node in before)
    )
    aimed, bounds = False, []
    for node in reversed(before):
        n, tag = cast("Any", node), tag_of(node)
        if tag in ("RevealTop", "ExileTop", "Dig"):
            return LIBRARY
        if tag == "ChangeZone" and str(n.origin) == "Graveyard":
            return GRAVE
        target = getattr(n, "target", None)
        if tag in ("TargetOnly", "Destroy") and tag_of(target) in ("Typed", "Or"):
            aimed = True
            bounds += [
                p.value.value
                for p in list_field(target, "properties")
                if (tag_of(p), str(getattr(p, "comparator", ""))) == ("Cmc", "LE")
                and tag_of(p.value) == "Fixed"
            ]
    if aimed:
        return f"{THEIRS}:{min(bounds)}" if bounds else THEIRS
    cast_now = not before and delivery == "triggered:cast_spell"
    return SPELL if that_spell or cast_now else ""


def _left_over(dealt: int, board: Board) -> float:
    """What ``dealt`` damage has left past the toughness of a creature it kills."""
    killed = _shares(board.toughness_at_most)[: dealt + 1]
    whole = sum(killed)
    if not whole:
        return 0.0
    return sum((dealt - t) * share for t, share in enumerate(killed)) / whole


#: What bounds the mana value of a card cast free, beside :func:`amount_key`'s keys:
#: the greatest power among your creatures, and the number of another discover.
GREATEST_POWER, ANOTHER_DISCOVER = NEW + "greatest_power", NEW + "another_discover"


def bound_key(value: object, before: tuple[object, ...], unit: AbilityUnit) -> str:
    """The key of an amount that bounds a mana value ("mana value X or less", "where X
    is that spell's mana value") in ``unit``, after the instructions ``before``; ``""``
    where nothing answers (:func:`bound_of`). A spell just countered is a spell as one
    just cast is."""
    q = cast("Any", getattr(value, "qty", None) if tag_of(value) == "Ref" else None)
    tag = tag_of(q)
    if tag == "TriggeringDiscoverValue":
        return ANOTHER_DISCOVER
    if tag == "PropertyAggregate":
        filt = getattr(q.source, "filter", None)
        greatest = (str(q.function), str(q.property)) == ("Max", "Power")
        mine = filter_controller(filt) == "You"
        creatures = filter_core_types(filt) == ("Creature",)
        return GREATEST_POWER if greatest and mine and creatures else ""
    if tag == "ObjectManaValue" and any(tag_of(done) == "Counter" for done in before):
        return VALUE + SPELL
    event = f"triggered:{unit.trigger_event}" if unit.trigger_event else ""
    key, times = amount_key(value, before, event)
    # the damage its trigger names, whatever an instruction before has done with it
    return of_its_own_hit(key, unit.node) if times == 1 else ""


def bound_of(
    key: str, link: object, card: dict, board: Board, turn: int
) -> float | None:
    """The mana value an open bound ``key`` (:func:`bound_key`) comes to on own turn
    ``turn``, for the use ``link`` reads: the X paid in the card's own cost, its power,
    the damage it deals, the mean spell's mana value, the number of its uses so far.
    Another discover's number is taken as no bound at all (HIGH: those limited decks
    play say 3 to 5); ``None`` where nobody answers."""
    if key == ANOTHER_DISCOVER:
        return math.inf
    if key == GREATEST_POWER:
        # (HIGH: the creature of the greatest power is not always among the attackers)
        return board.on_turn(board.your_greatest_power, turn)
    if key == X:
        face = str(getattr(link, "unit", "")).rpartition("|")[0]
        paid = x_of_the_cost(card, board, turn, face)
        return sum(n * share for n, share in paid) if paid else None
    return one_use((key, 1), link, card, board, turn)


def amount_on(
    key: str, link: LifeLink, card: dict, board: Board, turn: int
) -> float | None:
    """The mean of an amount ``key`` (:func:`amount_key`) on own turn ``turn``;
    ``None`` where ``board`` holds no answer (where the card itself is one of what
    is counted, ONE, a floor: :func:`_is_counted`). A creature's own power or
    toughness is
    the printed one, the board's average creature's where the ability is another
    creature's (granted) or the card has no body."""
    from mtg_utils._analysis.links.boost_impact import held_levels, stated_amount

    if key == X or key.startswith(f"{X}:"):
        if key == X:
            return X_COST_VALUE
        _x, divisor, rounding = key.removeprefix(NEW).split(":")
        round_to = math.ceil if rounding == "Up" else math.floor
        return round_to(X_COST_VALUE / int(divisor))
    if key.startswith(YOUR_LIFE_OVER):
        # another player's life total as your own, turn for turn (your loss is their
        # damage: ``rare_conditions``' reading); LOW where the half is rounded up
        life = board.on_turn(board.your_life, turn)
        return life / int(key.removeprefix(YOUR_LIFE_OVER))
    if key == KICKED:
        return 0.0
    if key == OWN_LOYALTY:
        printed = str(card.get("loyalty") or "")
        return float(printed) if printed.isdigit() else None
    if key == COLOURS_OF:
        return 1 - board.colourless + board.multicoloured
    if key == REST_OF_ITS_PILE:
        return _rest_of_its_pile(card, board, turn)
    if key == THEIR_DEAD:
        return their_dead(board, turn)
    if key == having.YOURS + "ColorCount:EQ:0":
        # your lands are colourless (CR 105.2c): a floor
        return board.on_turn(board.your_lands, turn)
    if key == THEIR_LOSS_AT_ONCE:
        return _lost_at_once(link, card, board, turn)
    if key.startswith(TAKEN):
        from mtg_utils._analysis.links.graveyard_moves import taken_from_grave

        return taken_from_grave(link, card, board, turn, key.removeprefix(TAKEN))
    if key in (PARTY, IN_COMMON) or key.startswith(ANYONES):
        return 1.0 if _is_counted(key, link, card) else None
    if key.startswith(VALUE):
        return _mean_value(key.removeprefix(VALUE), board, turn)
    if key.startswith(UNTIL_VALUE):
        return _cards_until(int(key.removeprefix(UNTIL_VALUE)))
    if key.startswith(EXCESS):
        dealt = key.removeprefix(EXCESS)
        if dealt.isdigit():
            return _left_over(int(dealt), board)
        # only a count the average deck holds whatever the card is (its colours)
        if dealt != COLOURS_SPENT:
            return None
        spread = _beside_its_own(dealt, card, board, turn, out=False, itself=False)
        return sum(share * _left_over(n, board) for n, share in spread)
    another = link.delivery.startswith("granted")
    if key == TOUGHNESS or (
        key == having.OWN_TOUGHNESS and (another or not stated_amount(key, card))
    ):
        return board.mean_power(board.toughness_at_most)
    if key == having.OWN_POWER and (another or not stated_amount(key, card)):
        return board.mean_power()
    if key == having.OWN_COUNTERS and (paid := _came_with_x(link, card, board, turn)):
        return paid
    held = held_levels(key, link, card, board, turn)
    if held:
        mean = sum(n * share for n, share in held)
        if key != having.OWN_POWER:
            return mean
        from mtg_utils._analysis.links.boost_impact import grown_at_its_end

        return mean + grown_at_its_end(link, card, board)
    return 1.0 if _is_counted(key, link, card) else None


def x_of_the_cost(card: dict, board: Board, turn: int, face: str = "") -> Spread:
    """The X that ``card``, or its face ``face``, is cast with on own turn ``turn``
    (:func:`x_paid`): that turn's mana less the cost's other mana, once. The cost's
    other mana never holds a stated X (``impact.printed_value`` does: the mana a card
    is CAST for). ``()`` for a cost with no ``{X}``."""
    from mtg_utils._analysis.links.token_counts import face_x

    symbols, other = face_x(card, face)
    return x_paid(other, symbols, board, turn) if symbols else ()


def _came_with_x(link: LifeLink, card: dict, board: Board, turn: int) -> float:
    """The mean number of +1/+1 counters on a card that "enters with X +1/+1 counters on
    it" as ``link`` asks on own turn ``turn``: the X of the turn it CAME, that turn for
    its own arrival, else the turns the copies out by then came on (what it is given
    later unread: LOW); 0 for any other card."""
    from mtg_utils._analysis.links.boosts import card_boost_links

    comes = any(
        lk.enters_with and lk.who == "self" and lk.amount == "x"
        for lk in card_boost_links(card)
    )
    if not comes:
        return 0.0
    arrives = link.own_moment and link.delivery == "triggered:enters"
    out_for = ((1, 1.0),) if arrives else _its_own_uses(card, board, turn)
    return math.fsum(
        there * n * share
        for turns, there in out_for
        for n, share in x_of_the_cost(card, board, turn - turns + 1)
    )


class _Asks(NamedTuple):
    """What :func:`amount_on` asks of a link, read by name."""

    card: str
    delivery: str
    whose: str
    own_death: bool
    graveyard: bool
    from_hand: bool
    cast: bool
    own_moment: bool
    unit: str = ""
    ability: str = ""
    step: str = ""
    chapter: int = 0


def _asks(link: object) -> _Asks:
    return _Asks(
        card=str(getattr(link, "card", "")),
        delivery=str(getattr(link, "delivery", "")),
        whose=str(getattr(link, "whose", "")),
        own_death=bool(getattr(link, "own_death", False)),
        graveyard=bool(getattr(link, "graveyard", False)),
        from_hand=bool(getattr(link, "from_hand", False)),
        cast=bool(getattr(link, "cast", False)),
        own_moment=bool(getattr(link, "own_moment", False)),
        chapter=int(getattr(link, "chapter", 0) or 0),
        **{k: str(getattr(link, k, "") or "") for k in ("unit", "ability", "step")},
    )


def one_use(
    counted: tuple[str, int], link: object, card: dict, board: Board, turn: int
) -> float | None:
    """THE AMOUNT OF ONE USE on own turn ``turn``, where it is a count: what ``counted``
    (:func:`amount_key`: the key, how many times it) comes to that turn, for any
    family's link; ``None`` where no file answers (the family reads ONE, at every use
    all the same). That the amount is a count says nothing of how often it comes."""
    key, times = counted
    if not key or (makes_its_own(key, card) and not counts_its_own(key, card)):
        return None
    logged = getattr(link, "own_use", None)
    if key == having.OWN_POWER and logged is not None and logged.size is not None:
        # another creature uses the line too, each at its own power
        return logged.size * times
    asks = _asks(link)
    got = amount_on(key, cast("LifeLink", asks), card, board, turn)
    if key == OWN_USES and got is not None:
        # after the first, as many as its event comes a turn
        got = 1 + (got - 1) * _a_turn(link, board)
    if got is not None and _paid_for_the_count(link, card):
        got = max(1.0, _where_some(key, asks, card, board, turn) or got)
    if got is None:
        return None
    if key == having.OWN_POWER:
        from mtg_utils._analysis.links.impact import put_first

        # the counter its line puts on the card before this use reads it; those
        # of the uses before are unread (``errs``: LOW)
        got += put_first(card, link)
    return got * times


def _paid_for_the_count(link: object, card: dict) -> bool:
    """Whether a use of ``link`` is one somebody logged paying for and the count is all
    it gives ("{1}, {T}: this creature deals X damage to any target, where X is the
    number of permanents you've sacrificed this turn"): nobody pays for none, so each
    logged use found ONE at the least (:func:`_where_some`)."""
    from mtg_utils._analysis.links import gates

    logged = getattr(link, "own_use", None)
    if logged is None or not logged.holds:
        return False
    at = gates.unit_of(card, link)
    if at is None:
        return False
    unit = at[0].units[at[1]]
    return unit.kind == "Activated" and len(unit.effects) == 1


def _where_some(
    key: str, asks: object, card: dict, board: Board, turn: int
) -> float | None:
    """The mean of what ``key`` counts over the turns that have one at least, by the
    levels a file holds (Spymaster's Vault: a creature died this turn, 1.5 where any
    did); ``None`` where it holds none."""
    from mtg_utils._analysis.links.boost_impact import held_levels

    held = held_levels(key, cast("LifeLink", asks), card, board, turn)
    some = math.fsum(share for n, share in held if n >= 1)
    return math.fsum(n * share for n, share in held if n >= 1) / some if some else None


def use_levels(
    key: str, link: object, card: dict, board: Board, turn: int, *, least: int = 1
) -> Spread:
    """:func:`one_use` as (number, share), for a reading that is no straight line in the
    amount: what ``key`` counts at its levels of that turn where a file holds them, else
    its mean between the two whole numbers around it; ``least`` where no file answers:
    ONE, or none where there can be none."""
    from mtg_utils._analysis.links.body_presence import split_levels
    from mtg_utils._analysis.links.boost_impact import held_levels

    mean = one_use((key, 1), link, card, board, turn)
    if mean is None:
        return ((least, 1.0),)
    # the card's own power, or its own uses so far, are its mean's to read
    alone = key == OWN_USES or key.startswith(having.OWN)
    asks = cast("LifeLink", _asks(link))
    held = () if alone else held_levels(key, asks, card, board, turn)
    return held or split_levels(mean)


def _a_turn(link: object, board: Board) -> float:
    """How often a turn out brings a use of an ability that counts its own uses: one a
    step or a tap, its creature's combat at the measured rate."""
    if combat := str(getattr(link, "combat", "") or ""):
        return board.combat_rate(combat)
    attacks = "attacks" in str(getattr(link, "delivery", ""))
    return board.attack_rate if attacks else 1.0


def _is_counted(key: str, link: LifeLink, card: dict) -> bool:
    """Whether the card itself is on the battlefield as the ability counts and is one
    of what ``key`` counts, so that there is never none."""
    from mtg_utils._analysis.links.boost_impact import is_named

    gone = link.own_death or link.graveyard or link.from_hand
    if gone or link.delivery == "spell":
        return False
    face = cast("Any", link)
    if key == PARTY:
        return any(is_named((_SUBTYPE + t,), face, card) for t in PARTY_TYPES)
    if key == IN_COMMON:
        return is_named(("Type:Creature",), face, card)
    if key.startswith((ANYONES, PERMANENT)):
        kind = key.removeprefix(ANYONES).removeprefix(PERMANENT)
        return is_named((kind,), face, card)
    if not key.startswith(having.YOURS):
        return False
    tokens = key.removeprefix(having.YOURS).split(" & ")
    if link.delivery == "triggered:attacks":
        tokens = [t for t in tokens if t != "Attacking"]
    kinds = tuple(t for t in tokens if t != having.CREATURE)
    return bool(kinds) and is_named(kinds, face, card)


#: phase's instructions that put a +1/+1 counter on a creature or land of yours.
_PUTS_COUNTERS = frozenset({"PutCounter", "PutCounterAll", "Earthbend"})


def makes_its_own(key: str, card: dict) -> bool:
    """Whether the card's own text makes what ``key`` counts (a Treasure each upkeep,
    counters on your creatures): the counted figure is an average deck's without the
    card, so it does not answer (``token_counts``' rule)."""
    from mtg_utils._analysis.links.token_counts import makes_token

    if key.startswith(PERMANENT):
        return makes_token(card, key.rsplit(":", 1)[-1])
    return key in (WITH_COUNTER, OTHERS_WITH_COUNTER) and any(
        tag_of(node) in _PUTS_COUNTERS
        for tree in trees_for(dict(card))
        for unit in tree.units
        for node in _iter_typed_nodes(unit.node)
    )


_TOKEN = "Token"
#: A count of your permanents of one subtype, and of the cards in your graveyard.
_OF_A_SUBTYPE = f"{having.YOURS}Subtype:"
_BURIED = f"{having.GRAVEYARD}{having.YOURS}"


def held_by_a_file(key: str, card: dict) -> bool:
    """Whether ``key`` names what a file counts in the average deck and the card's own
    text makes none of: your permanents of one subtype (a Gate, ``kinds_of_land.json``)
    or the cards in your graveyard; never a stated ONE."""
    from mtg_utils._analysis.links.token_counts import makes_token

    if key.startswith(_OF_A_SUBTYPE):
        return not makes_token(card, key.removeprefix(_OF_A_SUBTYPE))
    return key.startswith(_BURIED)


def _a_count_of_permanents(key: str) -> bool:
    """Whether ``key`` counts a kind of permanent ("your Treasures", ``n:`` more)."""
    if key.startswith(PLUS):
        key = key.removeprefix(PLUS).partition(":")[2]
    return key.startswith(PERMANENT)


def own_kind(key: str) -> tuple[str, ...] | None:
    """The narrowing of the permanents of yours a count's ``key`` names, as the boost
    links write one, for the tokens the card makes itself; ``None`` for a count of
    anything else (cards in a graveyard, attackers, the counters on a creature)."""
    if key.startswith(PLUS):
        return own_kind(key.removeprefix(PLUS).partition(":")[2])
    if key in ("creatures", "creatures:others"):
        return ()
    if key.startswith(PERMANENT):
        return (key.removeprefix(PERMANENT),)
    if not key.startswith(having.YOURS) or having.ATTACKING in key:
        return None
    others = having.OTHERS if key.startswith(having.OTHERS) else having.YOURS
    tokens = key.removeprefix(others).split(having.AND)
    return tuple(t for t in tokens if t != having.CREATURE)


def counts_its_own(key: str, card: dict) -> bool:
    """Whether what the card's own text makes of the permanents ``key`` counts is itself
    counted (``token_counts.own_number``), so that the number is the
    average deck's and its own beside it."""
    from mtg_utils._analysis.links.token_counts import makes_of

    if key == WITH_COUNTER:
        return bool(_lands_bent(card))
    kind = own_kind(key)
    return kind is not None and makes_of(card, kind)


def _its_own(key: str, asker: object, card: dict, board: Board, turn: int) -> float:
    """How many of what ``key`` counts the card's own lines have made that stand beside
    it as ``asker``, a line of its own, counts them on own turn ``turn`` (G770 (2))."""
    from mtg_utils._analysis.links.token_counts import own_number

    if key == THEIR_TAPPED:
        return _stunned_before(asker, card, board, turn)
    if key == WITH_COUNTER:
        return _bent_and_there(card, board, turn)
    kind = own_kind(key)
    if asker is None or kind is None or getattr(asker, "from_hand", False):
        return 0.0
    return own_number(card, kind, asker, board, turn)


def _lands_bent(card: dict) -> int:
    """The lands the card's own arrival makes creatures with a counter each ("earthbend
    1, then earthbend 1"): one an earthbend (HIGH for a player who puts both on one)."""
    return sum(
        tag_of(c.node) == "PutCounter" and id(c.node) in earthbend_effects(unit)
        for tree in trees_for(dict(card))
        for unit in tree.units
        if unit.trigger_event in ENTERS_EVENTS
        for c in unit.effects
    )


def _bent_and_there(card: dict, board: Board, turn: int) -> float:
    """How many of :func:`_lands_bent` stand beside the card on own turn ``turn``: each
    stays as a creature does from the turn the card came."""
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    bent = _lands_bent(card)
    there = whole = 0.0
    came = arrival_profiles(printed_value(card), board, stays_as(card)) if bent else ()
    for arrived, weights in came:
        for on, weight in weights:
            if on == turn:
                stays = board.survives_creature
                there += weight * stays[min(on - arrived, len(stays) - 1)]
                whole += weight
    return bent * there / whole if whole else 0.0


def _stunned_before(asker: object, card: dict, board: Board, turn: int) -> float:
    """What the Saga chapter before ``asker``'s own adds to :data:`THEIR_TAPPED`: the
    creatures it tapped with a stun counter, as many as are there, are tapped still (it
    was their untap that the counter took, CR 122.1d), not by the chance that they
    attacked."""
    from mtg_utils._analysis.links.taps import STUN, card_tap_links

    chapter = getattr(asker, "chapter", None) or 0
    held = sum(
        link.count or 1
        for link in card_tap_links(card)
        if link.kept_by == STUN
        and link.card == getattr(asker, "card", "")
        and chapter > 1
        and link.chapter == chapter - 1
    )
    there = sum(min(n, held) * p for n, p in board.spread("theirs", turn))
    return there * (1 - board.attack_rate)


def feeds_its_own(key: str, card: dict) -> bool:
    """Whether the card's own text feeds the count ``key`` of itself: the +1/+1 counters
    it puts on itself (devour, amplify, its own growth), or a graveyard its own mill
    fills. A card that only names the count does not; nor do a printed few cards a mill
    (Master's Councillors' three) make a graveyard one of SEVEN."""
    from mtg_utils._analysis.links.boosts import COUNTER, card_boost_links
    from mtg_utils._analysis.links.mill import FIXED, card_mill_links

    if key == having.OWN_COUNTERS:
        return any(
            (lk.who, lk.held, lk.counter) == ("self", COUNTER, "P1P1") and not lk.spent
            for lk in card_boost_links(card)
        )
    if not key.startswith(having.GRAVEYARD):
        return False
    whose = key.removeprefix(having.GRAVEYARD).partition(":")[0]
    # any mill that reaches the graveyard counted: all but the other player's alone
    other = {"yours": "theirs", "theirs": "yours"}.get(whose, "")
    return any(
        lk.side not in ("", other)
        and not (key == having.SEVEN and lk.how_many == FIXED)
        for lk in card_mill_links(card)
    )


def at_least_one(spread: Spread, key: str, card: dict) -> Spread:
    """A count its own card feeds is ONE at least, a floor: the card's printed figure
    (0 where it enters with none) or an average deck's graveyards, both without what
    the card itself puts there, never answer for less."""
    short = bool(spread) and math.fsum(n * share for n, share in spread) < 1
    return ((1, 1.0),) if short and feeds_its_own(key, card) else spread


def _shares(at_most: tuple[float, ...]) -> list[float]:
    return [here - below for below, here in zip((0.0, *at_most), at_most, strict=False)]


def _mean_value(where: str, board: Board, turn: int) -> float:
    """The mean mana value of an object by where it is: your spells and what you give
    up, the nonland cards limited decks play (a token given up unread, HIGH); a
    library's top card, the same less its lands (CR 202.3a: 0); a creature card in a
    graveyard, the counted mean by turn; a permanent aimed at, the creatures on a
    battlefield (``Board.mana_value_at_most``), at the bound or less."""
    from mtg_utils._analysis.links.impact import graveyard_supply_input

    if where == GRAVE:
        rows = graveyard_supply_input()["supply"][YOURS]["start"]
        row = rows[str(min(max(turn, 1), max(map(int, rows))))]
        return float(row["avg"]["mv_mean"])
    if where.startswith(THEIRS):
        bound = where.removeprefix(THEIRS).removeprefix(":")
        if not bound:
            return board.mean_power(board.mana_value_at_most)
        shares = _shares(board.mana_value_at_most)[: int(bound) + 1]
        return sum(mv * share for mv, share in enumerate(shares)) / sum(shares)
    mean = card_kinds.mean_value(lambda _kinds, _mv: True)
    return mean * (1 - board.hand_land_share) if where == LIBRARY else mean


def _cards_until(total: int) -> float:
    """The nonland cards off the top of a library until their mana values come to
    ``total`` or more, each a card limited decks play: the first always, another as
    often as those before it fall short. A land among them adds nothing to the total
    (CR 202.3a) and is no spell to cast."""
    whole = card_kinds.played(lambda _kinds, _mv: True)
    shares = [
        card_kinds.played(lambda _kinds, mv, at=value: mv == at) / whole
        for value in range(total)
    ]
    more = [0.0]
    for short in range(1, total + 1):
        after = sum(shares[value] * more[short - value] for value in range(1, short))
        more.append((1 + after) / (1 - shares[0]))
    return more[total]


def _named_lands(qty: object) -> bool:
    """The differently named lands you control."""
    q = cast("Any", qty)
    filt = q.filter
    return (
        list(q.qualities) == ["Name"]
        and filter_core_types(filt) == ("Land",)
        and filter_controller(filt) == "You"
        and not set(filter_predicates(filt)) - {_ON_THE_BATTLEFIELD}
    )


def _died(qty: object) -> str:
    """The key of a count of the creatures that died this turn (CR 700.4): yours, the
    opponents', or any player's; ``""`` for any other. "Each creature that left the
    battlefield", to wherever, is at least those that died (LOW: one returned to a hand
    or exiled)."""
    q = cast("Any", qty)
    to = getattr(q, "to", None)
    creatures = (
        str(getattr(q, "from_", "")) == "Battlefield"
        and (to in (None, MISSING) or str(to) == "Graveyard")
        and filter_core_types(q.filter) == ("Creature",)
        and not set(filter_predicates(q.filter)) - {_ON_THE_BATTLEFIELD}
        and len(list_field(q.filter, "type_filters")) == 1
    )
    whose = {"You": DIED, "Opponent": THEIR_DEAD, None: DIED_ANY, "": DIED_ANY}
    return whose.get(filter_controller(q.filter), "") if creatures else ""


def their_dead(board: Board, turn: int, *, each_step: bool = False) -> float:
    """The mean number of the opponents' creatures that died this turn on own turn
    ``turn``: either side's less yours. ``each_step``: at the end of either player's
    turn: on theirs as many of theirs die as of yours on yours, so half of either
    side's (stated: by the count's own symmetry)."""
    yours, either = (
        sum(n * share for n, share in levels(k, board, turn, out=False, itself=False))
        for k in (DIED, DIED_ANY)
    )
    on_yours_and_theirs = (max(0.0, either - yours), yours)
    if each_step:
        return sum(on_yours_and_theirs) / len(on_yours_and_theirs)
    return on_yours_and_theirs[0]


def their_dead_exiled(count: object, tree: ConceptTree) -> bool:
    """Whether a count of the opponents' creatures exiled this turn counts those that
    would have died: the card itself exiles each instead (Vren, the Relentless; LOW by
    what your own removal exiles)."""
    qty = cast("Any", getattr(count, "qty", None))
    if tag_of(qty) != "ZoneChangeCountThisTurn" or str(qty.to) != "Exile":
        return False
    creatures = filter_controller(qty.filter), filter_core_types(qty.filter)
    return creatures == ("Opponent", ("Creature",)) and any(
        unit.origin == "replacement"
        and getattr(unit.node, "destination_zone", None) == "Graveyard"
        and getattr(effect.node, "destination", None) == "Exile"
        and filter_core_types(getattr(unit.node, "valid_card", None)) == ("Creature",)
        and filter_controller(getattr(unit.node, "valid_card", None)) == "Opponent"
        for unit in tree.units
        for effect in unit.effects
    )


def each_that_dies(root: object, node: object) -> str:
    """The key of what a delayed trigger's instruction is done once for each of
    ("Whenever a nontoken creature you control dies this turn, create a ..."): the
    creatures of yours, or of either side, that die that turn (a token among them:
    HIGH). ``""`` for any other instruction."""
    condition = delayed_trigger_conditions(root).get(id(node))
    trigger = getattr(condition, "trigger", None)
    watched = getattr(trigger, "valid_card", None)
    dies = (getattr(trigger, "origin", None), getattr(trigger, "destination", None))
    if (
        tag_of(condition) != "WheneverEvent"
        or dies != ("Battlefield", "Graveyard")
        or filter_core_types(watched) != ("Creature",)
        or set(filter_predicates(watched)) - {"NonToken"}
    ):
        return ""
    return {"You": DIED, None: DIED_ANY}.get(filter_controller(watched), "")


def on_a_turn_picked(dead: Spread, turn: int) -> Spread:
    """The number ``dead`` of the creatures that die on own turn ``turn``, on a turn a
    spell is cast for them: more often by as much as "a creature died this turn" holds
    more often as such a spell is cast (``died_any_cast`` over ``died_any``, counted for
    either side's; yours alone in the same proportion: stated)."""
    at = str(min(max(turn, 1), 12))
    rows = board_counts()
    often = rows["died_any_cast"][at][0] / rows["died_any"][at][0]
    some = sum(share for n, share in dead if n)
    if not some:
        return dead
    raised = min(1.0, some * often)
    return ((0, 1.0 - raised), *((n, p * raised / some) for n, p in dead if n))


def their_dead_come_back(unit: AbilityUnit) -> bool:
    """Whether an ability puts onto the battlefield every creature card of the
    opponents' that died this turn ("all creature cards in your opponents' graveyards
    that were put there from the battlefield this turn" — Supper for Spiders): as many
    as :data:`THEIR_DEAD`."""
    for effect in unit.effects:
        target = getattr(effect.node, "target", None)
        if (
            tag_of(effect.node) != "ChangeZoneAll"
            or getattr(effect.node, "destination", None) != "Battlefield"
            or filter_core_types(target) != ("Creature",)
        ):
            continue
        asked = {tag_of(p): p for p in list_field(target, "properties")}
        moved = asked.get("ZoneChangedThisTurn")
        owner = getattr(asked.get("Owned"), "controller", None)
        if owner == "Opponent" and str(getattr(moved, "from_", "")) == "Battlefield":
            return True
    return False


def _permanents(filt: object) -> str:
    """The key of a count of permanents you control."""
    if tag_of(filt) != "Typed" or filter_controller(filt) != "You":
        return ""
    said = set(filter_predicates(filt))
    words = list_field(filt, "type_filters")
    plain = [w for w in words if isinstance(w, str)]
    named = [(getattr(w, "key", ""), str(getattr(w, "inner", ""))) for w in words]
    named = [n for n in named if n[0]]
    if plain == ["Permanent"] and named == [("Non", "Land")] and not said:
        return NONLAND
    if not plain and len(named) == 1 and named[0][0] == "Subtype" and not said:
        kind = _SUBTYPE + named[0][1]
        return PERMANENT + kind if kind in board_counts()["permanents"] else ""
    if plain != ["Creature"] or named:
        return ""
    others = "Another" in said
    rest = said - {"Another"}
    if rest and all(p.startswith(_COUNTER) for p in rest):
        return OTHERS_WITH_COUNTER if others else WITH_COUNTER
    return ""


def _around(mean: float) -> Spread:
    low = math.floor(mean)
    return ((low, 1 - (mean - low)), (low + 1, mean - low))


def counts_itself(key: str, is_a: Callable[[str], bool]) -> bool:
    """Whether a permanent that is out is itself one of what ``key`` counts: the one
    rule a body's size (``creature_body``) and a token's number (``token_counts``)
    ask. ``is_a``: whether it is of the kind named (``Subtype:Shrine``,
    ``Type:Artifact``). A key that says "other" never counts it."""
    if key.startswith(PLUS):
        return counts_itself(key.removeprefix(PLUS).partition(":")[2], is_a)
    if key == NONLAND:
        return not is_a("Type:Land")
    if key == PARTY:
        return any(is_a(_SUBTYPE + t) for t in PARTY_TYPES)
    if key.startswith(having.OTHERS) or not key.startswith((having.YOURS, PERMANENT)):
        return False
    return is_a(key.removeprefix(having.YOURS).removeprefix(PERMANENT))


def answered(key: str, board: Board) -> bool:
    """Whether a key of this module has an answer on ``board``: a subtype of
    permanent was counted on limited's own sets and is carried nowhere (as a land
    type, G471 (2)); every other count is carried (stated)."""
    if key.startswith(PLUS):
        return answered(key.removeprefix(PLUS).partition(":")[2], board)
    if key == SPENT or key.startswith(MANA_FROM):
        return False  # the card's own cost, or its own Treasure, answers
    if key.startswith((PERMANENT, ANY_OF, ATTACHED_IT)):
        return board_counts()["meta"]["boards"].get(board.name) == having.MEASURED
    return key.startswith(NEW)


def one_to_devour(board: Board, turn: int) -> float:
    """The chance you have a creature to give up as a card is cast on own turn ``turn``
    (``having.chance``, the card not yet out)."""
    held = having.chance(having.CREATURE, 1, board, turn, out=False, itself=False)
    return held or 0.0


def levels(key: str, board: Board, turn: int, *, out: bool, itself: bool) -> Spread:
    """How many ``key`` counts at the end of own turn ``turn``, as (number, share).
    ``out``: the card asking is a creature of yours that is out, ``itself``: and one of
    what is counted, so no turn has none of it."""
    if key.startswith(PLUS):
        more, _, rest = key.removeprefix(PLUS).partition(":")
        inner = levels(rest, board, turn, out=out, itself=itself)
        return _merged((max(0, n + int(more)), share) for n, share in inner)
    if key in (PARTY, IN_COMMON) or key.startswith(ANYONES):
        return ((1, 1.0),) if itself else ()  # no file holds these: itself, a floor
    if key in (DEEDS, DEVOURED_KIND):
        return ((0, 1.0),)
    if not answered(key, board):
        return ()
    if key in (SOME, SPARE, DOORS):
        return ((1, 1.0),)
    if key == DEVOURED:
        there = one_to_devour(board, turn)
        return ((0, 1 - there), (1, there))
    if key == POWER:
        return _around(board.mean_power())
    if key == THEIR_DEAD:
        return _around(their_dead(board, turn))
    if key.startswith(HALF_OF):
        split = int(key.removeprefix(HALF_OF))
        return _around(split - pile_kept(split))
    if key.startswith(VALUE):
        return _around(_mean_value(key.removeprefix(VALUE), board, turn))
    if (one := _there_or_not(key, board, turn)) is not None:
        return ((0, 1 - one), (1, one))
    if (counted := _new_levels(key, board, turn)) is not None:
        return counted
    if key in (WITH_COUNTER, OTHERS_WITH_COUNTER):
        return _some_of(board, turn, out=out, less=int(key != WITH_COUNTER))
    row = (
        board_counts()["permanents"][key.removeprefix(PERMANENT)]
        if key.startswith(PERMANENT)
        else board_counts().get(_POOLED.get(key, ""))
    )
    if row is None:
        return ()  # a count :func:`amount_on` alone answers
    held = having.or_more(row, turn)
    if key.startswith(PERMANENT):
        held = having.out_at_home(key.removeprefix(PERMANENT), held, turn, board)
    if itself:
        held = tuple((n, share) for n, share in held if n)
        whole = sum(share for _n, share in held)
        return tuple((n, share / whole) for n, share in held) if whole else ((1, 1.0),)
    return held


def _new_levels(key: str, board: Board, turn: int) -> Spread | None:
    """The levels of what happened this turn, of a count of players, and of how far a
    hand is short of a number; ``None`` for any other key. A hand of theirs is read at
    the counted hands of a player's own turn's end, apart from yours."""
    if key == SACRIFICED_SOME:
        held = [
            turn_events.at_least("gave_permanent", least, turn)
            for least in range(1, turn_events.most("gave_permanent") + 1)
        ]
        some = held[0]
        shares = [p - more for p, more in pairwise([*held, 0.0])]
        return tuple((n, p / some) for n, p in enumerate(shares, 1)) if some else ()
    if key == SACRIFICED:
        return _around(turn_events.per_turn("gave_permanent", turn))
    if key.startswith(CAME_IN):
        row = having.event_curves(having.ENTERS + key.removeprefix(CAME_IN), board)
        curve = row["own"]["mean"] if row else (0.0,)
        return _around(float(curve[min(max(turn, 1), len(curve)) - 1]))
    if key == TYPES_CAST:
        return _around(_types_cast(board, turn))
    if key == BESIDE_IT:
        # the spells of the turn the asking cards were cast on, itself one: the read
        # of "cast N or more spells this turn" as a card is cast (``gates``)
        beside = range(1, turn_events.most("spells"))
        held = [turn_events.as_cast("spells", n + 1, turn) or 0.0 for n in beside]
        shares = [p - more for p, more in pairwise([1.0, *held, 0.0])]
        return tuple(enumerate(shares))
    if key == THEIR_TAPPED:
        theirs = sum(n * share for n, share in board.spread("theirs", turn))
        return _around(board.attack_rate * theirs * board.opponents)
    if key in (OPPONENTS, PLAYERS):
        return ((board.opponents + int(key == PLAYERS), 1.0),)
    held = having.or_more(board_counts()["hand"], turn)
    if key == MORE_IN_HAND:
        met = sum(p * q for n, p in held for m, q in held if n > m)
    elif key.startswith(THEIR_HAND):
        word, _, bound = key.removeprefix(THEIR_HAND).partition(":")
        met = sum(p for n, p in held if _HOLDS[word](n, int(bound)))
    elif key.startswith(SHORT_OF):
        asked = int(key.removeprefix(SHORT_OF))
        under = [(asked - n, p) for n, p in held if n < asked]
        whole = math.fsum(p for _n, p in under)
        return _merged((n, p / whole) for n, p in under) if whole else ()
    else:
        return None
    met *= board.opponents
    return _around(met)


def _its_own_uses(card: dict, board: Board, turn: int) -> Spread:
    """:data:`OWN_USES` on own turn ``turn``: one for each own turn the card has been
    out by then, the turn it came among them, over the turns it came on and how long
    it stays."""
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    out = arrival_profiles(printed_value(card), board, stays_as(card))
    here = [(turn - came + 1, w) for came, rows in out for t, w in rows if t == turn]
    whole = math.fsum(w for _n, w in here)
    return _merged((n, w / whole) for n, w in here) if whole else ((1, 1.0),)


def _rest_of_its_pile(card: dict, board: Board, turn: int) -> float | None:
    """:data:`REST_OF_ITS_PILE` by own turn ``turn``: the logged uses of the card's own
    exiling line until then, in a copy that used it at all, less one. Each use is taken
    as independent of the last (stated; LOW, for the largest piles are the ones cashed
    in). ``None`` on a board where nobody counted them."""
    from mtg_utils._analysis.links import own_counts
    from mtg_utils._analysis.links.deaths import card_leave_links

    for link in card_leave_links(card):
        filled = link.route == "move" and link.repeatable and link.whose == "yours"
        logged = own_counts.on(card, link, board).own_use if filled else None
        if logged is not None:
            used = math.fsum(logged.uses[:turn])
            return used / -math.expm1(-used) - 1 if used else 0.0
    return None


def _with_the_milled(key: str, turn: int) -> Spread:
    """:data:`MILLED` or :data:`MILLED_THERE` on own turn ``turn``: the cards of the
    kind already there (creature cards in yours, or what the key's graveyard holds), and
    each card milled at the chance one off a library is of a type counted."""
    more = key.removeprefix(MILLED).removeprefix(MILLED_THERE)
    many, kinds, *grave = more.split(":", 2)
    of_them = card_kinds.off_the_top(tuple(kinds.split(ARMS)))
    milled = tuple(
        (n, having.tail(int(many), of_them, n) - having.tail(int(many), of_them, n + 1))
        for n in range(int(many) + 1)
    )
    held = having.counted(grave[0], turn) if grave else having.buried(turn)
    return _added(held, milled)


def _two_to_x(card: dict, board: Board, turn: int) -> Spread:
    """:data:`TWO_TO_X`: two to each X the card's own cost pays on own turn ``turn``;
    none past the X its row names for ``board``, where such a cast is aimed at the
    opponent, whose library it ends (CR 104.3c)."""
    from mtg_utils._analysis.links import quick_pass as qp

    most = qp.row(TWO_TO_X_ROW)["most"].get(board.name)
    return _merged(
        (TWO**n if most is None or n <= most else 0, share)
        for n, share in x_of_the_cost(card, board, turn)
    )


def noncreature_token(board: Board, turn: int) -> float:
    """The chance on own turn ``turn`` that you have a noncreature token: the mean of
    the kinds counted. Each row is weighed by the sets that make the kind, and a set
    makes one of them (stated: joined, five kinds of five sets would read as one's)."""
    held = [
        sum(p for n, p in levels(k, board, turn, out=False, itself=False) if n)
        for k in TOKEN_KINDS
        if answered(k, board)
    ]
    return sum(held) / len(held) if held else 0.0


def basic_types(card: Mapping[str, Any] | None, turn: int) -> Spread:
    """How many basic land types stand among your lands at the end of own turn ``turn``
    (CR 305.6): the average deck's of the counted sets that play ``card``, each by how
    much of it they play (``basic_types``); the plain sets' for a card none of them
    plays. None before your first turn."""
    if turn < 1:
        return ((0, 1.0),)
    askers = board_counts()["basic_types"]["askers"]
    return _types_in(
        askers.get(str((card or {}).get("name"))) or {_PLAIN_SETS: 1}, turn
    )


def _types_in(plays: Mapping[str, float], turn: int) -> Spread:
    """The counted number of basic land types on own turn ``turn`` in the sets
    ``plays``, each by its share."""
    counted = board_counts()["basic_types"]["sets"]
    return _merged(
        (n, share * part)
        for at, part in plays.items()
        for n, share in having.or_more(counted[at], turn)
    )


def named_types(card: Mapping[str, Any], turn: int, named: int) -> float | None:
    """How often ``named`` given colours outside ``card``'s own ALL stand as basic land
    types among your lands at the end of own turn ``turn`` (CR 305.6), in the sets that
    play it; ``None`` where one of those has no ``basic_types`` counted.

    The count says how many types stand, nobody counted which. ASSUMED: one of them is
    the card's own colour, and each of the others is any of the rest, equally likely.
    LOW where a deck takes up a colour for the card's sake, and for a land that makes
    the colour and has no basic type."""
    plays = dict(card_kinds.sets_of(str(card.get("name") or "")))
    if not plays or not set(plays) <= set(board_counts()["basic_types"]["sets"]):
        return None
    types = _types_in(plays, turn)
    others = max(n for n, _share in types) - 1
    found = sum(share * math.comb(n - 1, named) for n, share in types if n)
    return found / math.comb(others, named)


def their_loss(least: int, board: Board, turn: int) -> float:
    """The counted chance that an opponent has lost ``least`` life or more on your own
    turn ``turn`` ("if an opponent lost life this turn": :data:`THEIR_LOSS`)."""
    got = levels(THEIR_LOSS, board, turn, out=False, itself=False)
    return sum(share for n, share in got if n >= least)


def power_over(own: int, board: Board) -> Spread:
    """:data:`POWER_OVER`'s levels for a card of power ``own``: a creature of the
    board's sizes, 0 where it is no larger (what a condition on it asks too)."""
    sizes = enumerate(_shares(board.power_at_most))
    return _merged((max(0, size - own), share) for size, share in sizes)


def _merged(rows: Iterable[tuple[int, float]]) -> Spread:
    found: dict[int, float] = {}
    for n, share in rows:
        found[n] = found.get(n, 0.0) + share
    return tuple(sorted(found.items()))


def _types_cast(board: Board, turn: int) -> float:
    """The mean number of card types among the spells you cast on own turn ``turn``: of
    each type, the share of turns that bring one (``how_often.sides``)."""
    from mtg_utils._analysis.links import how_often

    cast_one = how_often._YOUR_CAST  # noqa: SLF001
    return sum(
        how_often.sides(f"{cast_one}:{kind}", board, turn, once=True)[0]
        for kind in _SPELL_TYPES
    )


def _copies_buried(name: str, card: dict, board: Board, turn: int) -> Spread:
    """How many copies of ``card`` your graveyard holds as you cast it on own turn
    ``turn``: the other copies a deck holds (``card_kinds``: those in the library of a
    card the average player has a second copy of; LOW by one in hand), each seen as
    often as a game sees a card of the deck, and cast before that turn by its own
    arrival. None for a name that is not the card's."""
    from mtg_utils._analysis.links import card_kinds as ck
    from mtg_utils._analysis.links import quick_pass as qp
    from mtg_utils._analysis.links.body_presence import split_levels
    from mtg_utils._analysis.links.draw_impact import SOUGHT_ROW
    from mtg_utils._analysis.links.impact import (
        arrival_class,
        printed_value,
        stays_as,
    )

    if name != str(card.get("name") or "").lower():
        return ()
    others = ck.own_copies(ck.EVERY_COPY, 0, 0, card, board)
    seen = board.cards_seen / int(qp.row(SOUGHT_ROW)["library"][board.name])
    turns = board.arrival.turns(
        printed_value(card), board.reaches, arrival_class(stays_as(card))
    )
    cast_before = sum(share for on, share in turns if on < turn)
    return split_levels(others * seen * cast_before)


def _there_or_not(key: str, board: Board, turn: int) -> float | None:
    """The chance by own turn that a count read as none or ONE is one; ``None`` for any
    other key."""
    if key == LOST_LIFE:
        spread = levels(THEIR_LOSS, board, turn, out=False, itself=False)
        return sum(share for n, share in spread if n)
    if key == LAND_CAME:
        return board.land_drop_on(turn)
    if key == ON_IT:
        return board.with_counter
    if key.startswith((ANY_OF, ATTACHED_IT)):
        none = 1.0
        for kind in key.removeprefix(ANY_OF).removeprefix(ATTACHED_IT).split(ARMS):
            held = having.or_more(board_counts()["permanents"][kind], turn)
            none *= sum(share for n, share in held if not n)
        return 1 - none
    return None


def x_paid(other_mana: float, symbols: int, board: Board, turn: int) -> Spread:
    """How large an X you pay on own turn ``turn``: your mana that turn less the
    cost's other mana, over its ``{X}`` (HIGH for a turn whose mana other spells
    want). The one reading, for a body's size and for counters."""
    from mtg_utils._analysis.links.body_presence import split_levels

    spare = board.on_turn(board.your_mana, turn) - other_mana
    return split_levels(max(0.0, spare) / symbols)


def levels_of(
    key: str,
    card: dict,
    board: Board,
    turn: int,
    *,
    out: bool,
    itself: bool,
    asker: object = None,
) -> Spread:
    """How many ``key`` counts on own turn ``turn``: the average deck's and the card
    itself (:func:`_beside_its_own`), and the tokens of the kind its own lines have made
    by then (:func:`_its_own`), read for ``asker``, the card's link that counts them as
    it is out; a count of your creatures that nobody holds stays one, never the
    card's own tokens alone, which a kind of permanent ("your Treasures") does take.
    What the card's own player had was counted (``own_deck``): that count, whole."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links import own_deck

    if key.startswith(TAKEN):
        from mtg_utils._analysis.links.graveyard_moves import taken_from_grave

        took = taken_from_grave(asker, card, board, turn, key.removeprefix(TAKEN))
        return bp.split_levels(took) if took is not None else ()
    if counted := own_deck.levels(key, card, board, turn):
        return counted
    held = _beside_its_own(key, card, board, turn, out=out, itself=itself)
    own = _its_own(key, asker, card, board, turn)
    if not own or (not held and not _a_count_of_permanents(key)):
        return held
    return _added(held or ((int(itself), 1.0),), bp.split_levels(own))


def _beside_its_own(
    key: str, card: dict, board: Board, turn: int, *, out: bool, itself: bool
) -> Spread:
    """How many ``key`` counts on own turn ``turn``, for any key a link carries (this
    module's, or one another module reads): a kind of permanent of yours and the
    creature cards in your graveyard at their counted shares (``having``); the colours
    of the average deck's two at least (the row's stated two: a card's own are too
    few); any other by ``body_presence.levels_on``.
    ``out``: the card asking is a creature of yours that is out; ``itself``: and it is
    of the kind the key names (read only where the key does not say "other"). The one
    place every family takes a count's levels from."""
    from mtg_utils._analysis.links import body_presence as bp
    from mtg_utils._analysis.links import grown
    from mtg_utils._analysis.links import quick_pass as qp
    from mtg_utils._analysis.links.creature_body import GRAVE
    from mtg_utils._analysis.links.impact import LIMITED
    from mtg_utils._analysis.links.mana_impact import count_on

    if key == grown.KEY:
        return grown.levels(card, board, turn)
    if key == having.BURIED:
        return having.buried(turn)
    if key.startswith((MILLED, MILLED_THERE)):
        return _with_the_milled(key, turn)
    if key == SWEPT:
        theirs = [board.spread("theirs", turn)] * int(board.opponents)
        return functools.reduce(_added, theirs, board.spread("yours", turn))
    if key == SWEPT_THEIRS:
        return board.spread("theirs", turn)
    if key == OWN_USES:
        return _its_own_uses(card, board, turn)
    if key == TWO_TO_X:
        return _two_to_x(card, board, turn)
    if key.startswith((having.GRAVEYARD, having.ATTACKING)):
        return having.counted(key, turn)
    if key.startswith(AIMED_THERE):
        aims, _, there = key.removeprefix(AIMED_THERE).partition(":")
        rows = having.counted(there, turn)
        return _merged((min(n, int(aims)), share) for n, share in rows)
    if key.startswith(GRAVE):
        return bp.split_levels(bp.buried(key, board, turn))
    if key.startswith(BURIED_NAME):
        return _copies_buried(key.removeprefix(BURIED_NAME), card, board, turn)
    if key == EARLIER_USES:
        now = _its_own_uses(card, board, turn)
        return tuple((n - 1, share) for n, share in now)
    if key.endswith(BASIC_TYPES):
        more = key.removeprefix(PLUS).partition(":")[0] if key != BASIC_TYPES else "0"
        return tuple((n + int(more), p) for n, p in basic_types(card, turn))
    if key.startswith(NEW):
        return levels(key, board, turn, out=out, itself=itself)
    if key == COLOURS_SPENT:
        two = qp.factor(qp.row(bp.COUNTED_ROW))
        return bp.split_levels(max(two, count_on(key, board, turn, card)))
    if key == "lands" and board.name == LIMITED.name:
        return having.levels(having.LANDS, board, turn, out=False, itself=False)
    if not key.startswith(having.YOURS):
        return bp.levels_on(key, card, board, turn)
    others = key.startswith(having.OTHERS)
    kind = key.removeprefix(having.OTHERS if others else having.YOURS)
    itself = itself and not others and (out or kind in having.PERMANENTS)
    if set(kind.split(having.AND)) == {having.CREATURE, _TOKEN}:
        return _tokens_of_yours(board, turn, out=out)
    if arms := counted_arms(kind, board):
        each = [having.levels(a, board, turn, out=out, itself=False) for a in arms]
        return functools.reduce(_added, each, ((0, 1.0),))
    return having.levels(kind, board, turn, out=out, itself=itself)


def _tokens_of_yours(board: Board, turn: int, *, out: bool) -> Spread:
    """How many creature tokens of yours are there on own turn ``turn``: your creatures
    beside the card, each a token at tokens' counted share (``having.hitter_share``,
    ``kinds_beside.json``), apart from each other (stated); ``()`` where no file holds
    the share."""
    share = having.hitter_share(_TOKEN, turn, board)
    if share is None:
        return ()
    beside = having.levels(having.CREATURE, board, turn, out=out, itself=False)
    found: dict[int, float] = {}
    for n, p in beside:
        for k in range(n + 1):
            one = math.comb(n, k) * share**k * (1 - share) ** (n - k)
            found[k] = found.get(k, 0.0) + p * one
    return tuple(sorted(found.items()))


def counted_arms(kind: str, board: Board) -> tuple[str, ...]:
    """The arms of "for each Squirrel and/or Food": two kinds no file counts as ONE,
    each of them counted alone; ``()`` for any other kind."""
    if not kind.startswith("Either:") or having.AND in kind:
        return ()

    def known(one: str) -> bool:
        return having.chance(one, 1, board, 1, out=False, itself=False) is not None

    arms = tuple(kind.removeprefix("Either:").split("|"))
    return arms if not known(kind) and all(map(known, arms)) else ()


def _added(one: Spread, other: Spread) -> Spread:
    """How many of two kinds together, each one's number its own (independent)."""
    out: dict[int, float] = {}
    for n, p in one:
        for m, q in other:
            out[n + m] = out.get(n + m, 0.0) + p * q
    return tuple(sorted(out.items()))


def _some_of(board: Board, turn: int, *, out: bool, less: int) -> Spread:
    """Your creatures with a +1/+1 counter, each at the board's stated share, apart
    from each other; ``less``: the others than the one that is out."""
    share, found = board.with_counter, dict[int, float]()
    for n, p in board.spread("yours", turn, out=out):
        there = max(0, n - less)
        for k in range(there + 1):
            one = math.comb(there, k) * share**k * (1 - share) ** (there - k)
            found[k] = found.get(k, 0.0) + p * one
    return tuple(sorted(found.items()))
