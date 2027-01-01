"""WHAT A CONDITION ASKS, in one vocabulary for every family: :func:`asked` and
:func:`turn_asks` name a typed condition as ``(key, least, others)``, and
``gates.when`` gives the chance of that key by own turn. A family stores the triple as
its link's ``asks`` or leaves it to ``gates.on``; none reads a condition of its own.

The keys: a kind of permanent of yours ("Creature & Power:GE:4"), a count
(``how_many``, a graveyard's cards: ``having``), what a target is (``having.TARGET``),
and what a turn brings, counted by ``turn_events``:

- ``turn:<event>``: that event at least so often this turn, or so many there.
- ``its attack:<event>``, ``your attack:<event>``: the same, of the attacks of the card
  itself, or of the turns on which you attack.
- ``row:<event>``: an event of ``event_rates.json`` that ``turn_events`` lacks.
- ``your turn``; ``not:<key>``; ``any of:`` two or more keys, each with its number.
- ``yours:with a counter``: a creature of yours has a counter on it.

This module holds no number but 0 and 1."""

from __future__ import annotations

from typing import Any, cast

from mtg_utils._analysis.links import (
    having,
    how_many,
    rare_conditions,
    terms,
)
from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    entered_this_turn,
    entries_turn,
    filter_controller,
    filter_core_types,
    filter_inzone_zones,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    life_gained_by,
    list_field,
    present,
    since_your_last_turn,
)
from mtg_utils._card_ir.mirror.runtime import MISSING

#: The key of a Class's level, and the condition's own leaf.
LEVEL = "class level"
LEVEL_LEAF = "ClassLevelGE"
#: A Class stands at a level, asked on your own turn alone.
OWN_LEVEL = "class level, on your own turn"
EVENT, ROW = "turn:", "row:"
ITS_ATTACK, YOUR_ATTACK = "its attack:", "your attack:"
YOUR_TURN, NOT, ANY_OF = "your turn", "not:", "any of:"
#: "If it's their turn": of the player the trigger names.
THEIR_OWN_TURN = "the turn of the event's player"
_OR, _AT_LEAST = " or ", " >= "
#: Speed starts at 1 (CR 702.179a) and rises once on a turn of yours an opponent loses
#: life, up to 4 (CR 702.179d, 702.179e): three rises.
MAX_SPEED = "turns:max speed"
CAST_THIS_TURN = "turns:cast instant or sorcery"
#: "If its <cost> was paid" (``CastVariantPaid``), the cost a keyword
#: ``data/cheaper_casts.json`` counts: the key ends in that keyword.
PAID_COST = "paid cost:"
#: What happened in the turn before the one that asks ("last turn"), ahead of the key of
#: the same asked this turn.
LAST_TURN = "last turn:"
#: You have an enduring story: three artifacts, legendaries and Sagas at once give it
#: for the rest of the game (CR 702.195a).
STORIED = "turns:enduring story"
_STORY = 3
_SPEED_RAISES = 3
#: You have completed a dungeon (CR 309.7), asked by a card that does not venture; and
#: by one that does (``gates`` tells them apart).
DUNGEON = "turns:completed dungeon"
OWN_DUNGEON = DUNGEON + ", venturing itself"
_COMPLETED = ("CompletedADungeon", "CompletedDungeon")
#: The cards a forage exiles from your graveyard (CR 701.61a).
FORAGED = 3
#: A creature of yours has a counter on it.
COUNTERED = "yours:with a counter"
#: The Lesson cards your graveyard holds, counted where Lessons are printed.
LESSONS = f"{EVENT}buried_lesson"
#: The card itself is tapped, asked on your own turn: it attacked.
ITS_TAPPED = "its own: tapped"
#: Whether the Mount that asks, which attacks, is saddled this turn (CR 702.171b).
ITS_SADDLED = "its own: saddled"
#: Your hand holds no more cards than a number (``board_counts.json``' ``hand``).
HAND = "your hand: at most"
#: The card you discarded is no land; the card you revealed off your library is one.
NONLAND_DISCARDED, LAND_REVEALED = "discarded: nonland", "revealed: land"
#: What you gave up this turn, which a card's own lines may bring.
GIVEN = frozenset(
    {f"{ROW}gave_artifact", f"{EVENT}gave_creature", f"{EVENT}gave_permanent"}
)
#: The kind of an ask "if N or more mana was spent to cast that spell".
SPENT_ON_IT = "spent on the spell"
#: "If it was a Human", of the creature of yours whose death or leaving sets the line
#: off: the share of your creatures that are of the kind.
THAT_ONE = "that creature:"
#: "A creature dealt damage by this creature this turn", of one that dies: of those
#: deaths, the ones this card's own fights bring (``gates.asked_by``).
ITS_KILLS = "its own kills:"
#: "Using mana produced by this", of a spell you cast (``token_counts.later_event``).
WITH_ITS_MANA = "paid with its own mana"
CARD_WORDS = {
    ("Permanent",): "permanent",
    ("Land",): "land",
    ("Instant", "Sorcery"): "spells",
    ("Creature",): "creature",
}
_WHOSE = {"Controller": "yours", "Opponent": "theirs", "All": having.EVERY}
#: What you gave up this turn, by the one type its count names.
_GAVE = {
    "Artifact": f"{ROW}gave_artifact",
    "Creature": f"{EVENT}gave_creature",
    "Permanent": f"{EVENT}gave_permanent",
}


def buried_kind(qty: object, *, asked: bool = False) -> str:
    """The key of a count of a graveyard's cards (``having.GRAVEYARD``: yours, an
    opponent's or every one's, all of them or of a kind a file counts), or of those with
    seven or more cards; ``""`` for any other. An amount of your creature cards keeps
    ``having.BURIED``; a condition that asks for so many of them (``asked``) reads the
    levels."""
    q = cast("Any", qty)
    if tag_of(q) == "GraveyardSize":
        whose = _WHOSE.get(tag_of(q.player) or "")
        return f"{having.GRAVEYARD}{whose}:all" if whose else ""
    if tag_of(q) == "ZoneCardCount" and q.zone == "Graveyard":
        whose = _WHOSE.get(tag_of(q.scope) or str(q.scope))
        words = tuple(str(getattr(t, "inner", t)) for t in q.card_types)
        if asked and (whose, words) == ("yours", ("Lesson",)):
            return LESSONS
        kind = CARD_WORDS.get(tuple(sorted(words)))
        if whose and kind and (asked or (whose, kind) != ("yours", "creature")):
            return f"{having.GRAVEYARD}{whose}:{kind}"
    if tag_of(q) == "PlayerCount" and tag_of(q.filter) == "PlayerAttribute":
        asked = q.filter
        most = fixed_count(asked.value)
        if (
            tag_of(asked.attr) == "GraveyardSize"
            and asked.comparator == "GE"
            and (tag_of(asked.relation) or asked.relation) == "All"
            and most == having.graveyard_levels()["meta"]["seven"]
        ):
            return having.SEVEN
    return ""


def _creature_first(token: str) -> tuple[bool, str]:
    return token != "Type:Creature", token


#: A condition node that only says WHEN or INSTEAD OF WHAT the one inside it is
#: asked, and the field that holds that one.
_WRAPS = {"EventTime": "condition", "ConditionInstead": "inner"}


def _this_turn(qty: object, least: int | None) -> tuple[str, int, bool] | None:
    """What a count of an event of yours this turn asks, where one is enough."""
    gained = life_gained_by(qty)
    whose = getattr(qty, "player", None) if gained is None else gained
    if least != 1 or tag_of(whose) != "Controller":
        return None
    if gained is not None:
        return (having.GAINED, 1, False)
    held = kind_held(getattr(qty, "filter", None), anyones=True)
    return (having.ENTERS + held[0], 1, held[1]) if held else None


#: The condition of a Case's solved ability (CR 702.169a).
IS_SOLVED = "SourceIsSolved"


def asked(cond: object) -> tuple[str, int, bool] | None:
    """What a condition asks you to have on the battlefield (:attr:`BoostLink.asks`):
    a presence, or a count of yours at least a printed number; that a kind entered
    or you gained life this turn; what the link's target must be
    (``having.TARGET``); ``None`` for any other, one negated, joined to another, or
    of another player's."""
    cond = unwrapped(cond)
    leaves = list(terms.condition_leaves(cond))
    if (
        len(leaves) != 1
        or tag_of(leaves[0]) != terms.condition_leaf(cond).split("[")[0]
    ):
        return None
    leaf, least = cast("Any", leaves[0]), 1
    filt = getattr(leaf, "filter", None)
    if tag_of(leaf) in ("TargetMatchesFilter", "SpellTargetsFilter"):
        if rare := rare_conditions.asks(leaf):
            return rare
        held = kind_held(filt, anyones=True)
        if held and held[0] == WEARS:
            return None
        return (having.TARGET + held[0], least, held[1]) if held else None
    if tag_of(leaf) not in ("IsPresent", "ControlsType"):
        qty = getattr(getattr(leaf, "lhs", None), "qty", None)
        number = fixed_count(getattr(leaf, "rhs", None))
        if since_your_last_turn(qty):
            return None
        an_event = entered_this_turn(qty) or tag_of(qty) == "LifeGained"
        if an_event and getattr(leaf, "comparator", "") == "GE":
            return _this_turn(qty, number)
        at_least = number if getattr(leaf, "comparator", "") == "GE" else None
        if at_least and tag_of(qty) == "LifeLost":
            key = how_many.key_of(qty)
            # "if an opponent lost life this turn": counted by turn (board_counts)
            return (key, at_least, False) if key == how_many.THEIR_LOSS else None
        if at_least and how_many.key_of(qty) in (how_many.DIED, how_many.DIED_ANY):
            # "if a creature died this turn": counted by turn (``gates.died``)
            return (how_many.key_of(qty), at_least, False)
        if at_least and (buried := buried_kind(qty, asked=True)):
            return (buried, at_least, False)
        if tag_of(qty) != "ObjectCount" or getattr(leaf, "comparator", "") != "GE":
            return None
        filt, least = getattr(qty, "filter", None), number or 0
    if least and (state := _in_a_state(filt)):
        return (state, least, False)
    held = kind_held(filt) if least else None
    return (held[0], least, held[1]) if held else None


#: Predicates ``deaths._narrowing`` leaves out that a count or a condition asks of
#: its kind ("equipped creatures you control": Jor Kadeen): no file counts them.
_UNSAID = frozenset({"Owned", "EnchantedBy", "EquippedBy", "AttachedTo"})


#: "Enchanted" and "equipped": the predicate, and with which of the two it is said.
WEARS = "HasAttachment"


def _mixed_words(filt: object) -> bool:
    """Whether a list of type words names more than subtypes ("Spirits and/or
    enchantments": Katilda), which the kind's token can't say."""
    return any(
        getattr(part, "key", "") != "Subtype"
        for word in getattr(filt, "type_filters", None) or ()
        if getattr(word, "key", "") == "AnyOf"
        for part in word.inner
    )


def kind_held(filt: object, *, anyones: bool = False) -> tuple[str, bool] | None:
    """(the kind, whether it says "another") of a filter that names permanents of
    yours on the battlefield ("a Goblin or Orc" the one kind ``Either``); ``None``
    for any other. ``anyones``: whose is said beside the filter, not in it."""
    from mtg_utils._analysis.links.deaths import _narrowing

    if tag_of(filt) == "Or":
        arms = [kind_held(arm, anyones=anyones) for arm in cast("Any", filt).filters]
        kinds = sorted({arm[0] for arm in arms if arm})
        if None in arms or not all(k.startswith("Subtype:") for k in kinds):
            return None
        return (f"Either:{'|'.join(kinds)}", any(arm[1] for arm in arms if arm))
    if tag_of(filt) != "Typed" or not (anyones or filter_controller(filt) == "You"):
        return None
    if set(filter_inzone_zones(filt)) - {"Battlefield"}:
        return None
    if set(filter_predicates(filt)) & _UNSAID or _mixed_words(filt):
        return None
    types = [
        f"Type:{t}" for t in filter_core_types(filt) if t not in ("Permanent", "Card")
    ]
    named = _narrowing(filt)
    if WEARS in named:  # "enchanted", "equipped": which of the two
        from mtg_utils._analysis.links.boosts import _narrowed

        worn = [one for one in _narrowed(filt) if one.startswith(f"{WEARS}:")]
        named = [*(one for one in named if one != WEARS), *(worn or [WEARS])]
    # a CREATURE of a kind opens with "Creature": "a land" is no land creature
    kind = " & ".join(sorted((*types, *named), key=_creature_first))
    kind = kind.replace("Type:Creature", "Creature", 1)
    return (kind, "Another" in filter_predicates(filt)) if kind else None


def filter_arms(filt: object) -> tuple[object, ...]:
    if tag_of(filt) == "Or":
        arms = getattr(filt, "filters", None)
        return tuple(arms) if isinstance(arms, list) else ()
    return (filt,)


def unwrapped(cond: object) -> object:
    """The condition inside one that only says when, or instead of what, it is asked."""
    while (field_of := _WRAPS.get(tag_of(cond) or "")) is not None:
        cond = getattr(cond, field_of, None)
    return cond


#: An arm of "this or that" no count holds and few decks meet: the other arms alone are
#: read (LOW). A spell cast for its warp cost is the one there is.
_SELDOM_ARMS = frozenset({"SpellCastWithVariantThisTurn"})


def of_a_turn(key: str) -> bool:
    """Whether a key says what a turn brings, or whose it is."""
    return key.startswith((EVENT, ROW, ITS_ATTACK, YOUR_ATTACK, YOUR_TURN, NOT, ANY_OF))


def arms_of(key: str) -> tuple[tuple[str, int], ...]:
    """The keys and numbers of an :data:`ANY_OF` key."""
    parts = key.removeprefix(ANY_OF).split(_OR)
    return tuple((k, int(n)) for k, n in (p.split(_AT_LEAST) for p in parts))


def _joined(cond: object) -> tuple[str, int, bool] | None:
    """One negated ("if you haven't cast a spell this turn"), or one of several ("if you
    gained or lost life this turn"), of conditions this module names."""
    if tag_of(cond) == "Not":
        inner = turn_asks(getattr(cond, "condition", None))
        return (NOT + inner[0], inner[1], inner[2]) if inner else None
    if tag_of(cond) != "Or":
        return None
    arms = [unwrapped(arm) for arm in list_field(cond, "conditions")]
    read = [turn_asks(arm) for arm in arms if tag_of(arm) not in _SELDOM_ARMS]
    if not read or any(one is None or one[2] for one in read):
        return None
    if len(read) == 1:
        return read[0]
    said = (f"{one[0]}{_AT_LEAST}{one[1]}" for one in read if one)
    return (ANY_OF + _OR.join(said), 1, False)


def _is_nonland(filt: object) -> bool | None:
    """Whether a filter names nonland permanents (true) or permanents of any kind
    (false), and no other thing; ``None`` for any other."""
    words = list(getattr(filt, "type_filters", None) or ())
    others = [w for w in words if w != "Permanent"]
    if len(words) == len(others) or set(filter_predicates(filt)) - {"Another"}:
        return None
    if not others:
        return False
    one = others[0]
    land = getattr(one, "key", "") == "Non" and getattr(one, "inner", "") == "Land"
    return True if land and len(others) == 1 else None


def _yours(node: object) -> bool:
    who = [getattr(node, name, None) for name in ("scope", "player")]
    return "Controller" in (*who, *(tag_of(w) for w in who))


def _event_of(qty: object) -> str:
    """The event of ``turn_events`` a quantity counts, as it is named there."""
    kind, filt = tag_of(qty), getattr(qty, "filter", None)
    any_kind = filt is None or filt is MISSING
    if kind == "AttackedThisTurn":
        return "attackers" if _yours(qty) and any_kind else ""
    if kind == "DescendedThisTurn":
        return "descended"
    if kind == "DistinctCardTypes":
        source = getattr(qty, "source", None)
        there = getattr(source, "zone", None) == "Graveyard"
        return "delirium" if there and _yours(source) else ""
    if kind == "SpellsCast":
        from_hand = not any_kind and (
            set(filter_inzone_zones(filt)) == {"Hand"}
            and not filter_core_types(filt)
            and set(filter_predicates(filt)) <= {"InZone"}
        )
        return "spells" if _yours(qty) and (any_kind or from_hand) else ""
    if entered_this_turn(qty):
        plain = _yours(qty) and not filter_predicates(filt)
        return "nonland_enters" if plain and _is_nonland(filt) else ""
    if kind == "ZoneChangeCountThisTurn":
        to = getattr(qty, "to", None)
        if getattr(qty, "from_", None) != "Battlefield" or to not in (None, MISSING):
            return ""
        return _LEAVES.get((_is_nonland(filt), filter_controller(filt)), "")
    if kind == "PlayerCount" and tag_of(filt) == "ControlsCount":
        more = cast("Any", filt)
        mine = getattr(getattr(more, "count", None), "qty", None)
        lands = ("Land",)
        if (
            tuple(filter_core_types(more.filter)) == lands
            and tuple(filter_core_types(getattr(mine, "filter", None))) == lands
            and "Opponent" in (more.relation, tag_of(more.relation))
            and more.comparator == "GT"
        ):
            return "more_lands"
    return ""


def _number(cond: object) -> tuple[int, bool]:
    """(at least how many a comparison with a printed number asks, whether it asks for
    fewer than that); ``(0, False)`` for any other."""
    # a printed 0 ("if you haven't cast a spell this turn") is a number too, which
    # ``fixed_count`` does not say
    right = getattr(cond, "rhs", None)
    least = getattr(right, "value", None) if tag_of(right) == "Fixed" else None
    how = getattr(cond, "comparator", "")
    if not isinstance(least, int):
        return 0, False
    if how in ("GE", "GT"):
        return least + (how == "GT"), False
    if how in ("LT", "LE") or (how == "EQ" and not least):
        return least + (how != "LT"), True
    return 0, False


def _of_the_turn(cond: object) -> tuple[str, int, bool] | None:
    """What a turn brings, by the counts of ``turn_events``; ``None`` for any other."""
    leaf, tag = cast("Any", cond), tag_of(cond)
    if tag in ("DuringYourTurn", "IsYourTurn"):
        return (YOUR_TURN, 1, False)
    if tag == "DuringPlayersTurn":
        if tag_of(leaf.player) == "TriggeringPlayer":
            return (THEIR_OWN_TURN, 1, False)
        return (YOUR_TURN, 1, False) if _yours(leaf) else None
    if tag == "ControllerControlsMatching":
        held = kind_held(leaf.filter)
        return (held[0], 1, held[1]) if held else None
    if tag == "YouAttackedThisTurn":
        return (f"{EVENT}attackers", 1, False)
    if tag == "SourceIsTapped":
        return (ITS_TAPPED, 1, False)
    if tag == "SourceMatchesFilter" and not list_field(leaf.filter, "type_filters"):
        asked = [tag_of(p) for p in list_field(leaf.filter, "properties")]
        return (ITS_SADDLED, 1, False) if asked == ["IsSaddled"] else None
    if tag == "DiscardedCardMatchesFilter":
        words = list_field(getattr(leaf.filter, "filter", None), "type_filters")
        nonland = tag_of(leaf.filter) == "Not" and words == ["Land"]
        return (NONLAND_DISCARDED, 1, False) if nonland else None
    if tag == "CostPaidObjectMatchesFilter":
        # "if the modified creature was sacrificed": what a cost gives up is its
        # player's pick, so one of the kind besides the card (HIGH: one they keep); a
        # modified one, one with a counter (LOW: an Aura or an Equipment does it too)
        if [tag_of(p) for p in list_field(leaf.filter, "properties")] == ["Modified"]:
            return (COUNTERED, 1, True)
        held = kind_held(leaf.filter, anyones=True)
        return (held[0], 1, True) if held else None
    if tag == "ZoneChangeObjectMatchesFilter":
        # of its subtype alone: a token, a power compared or a counter is no kind
        kind = (kind_held(leaf.filter, anyones=True) or ("",))[0]
        is_kind = kind.startswith("Subtype:") and having.AND not in kind
        return (THAT_ONE + kind, 1, False) if is_kind else None
    if tag == "DealtDamageBySourceThisTurn":
        return (ITS_KILLS, 1, False)
    if tag == "RevealedHasCardType":
        land = leaf.card_types == ["Land"]
        return (LAND_REVEALED, 1, False) if land else None
    if tag == "SourceIsEquipped":
        # an Equipment of yours is out: HIGH where another creature wears it
        return ("Subtype:Equipment", 1, False)
    if tag == "MinCoAttackers":
        return (f"{ITS_ATTACK}attackers", leaf.minimum + 1, False)
    if tag == "AttackersDeclaredCount":
        who = getattr(leaf, "subject", None)
        yours = getattr(who, "scope", None) == "You"
        # "if a Pirate and a Vehicle attacked": no file counts attackers of a kind
        named = getattr(who, "filter", None)
        plain = not (filter_subtypes(named) or filter_predicates(named))
        asks = yours and plain and leaf.comparator == "GE"
        return (f"{YOUR_ATTACK}attackers", leaf.count, False) if asks else None
    qty = getattr(getattr(leaf, "lhs", None), "qty", None)
    least, fewer = _number(leaf)
    if not least or qty is None or since_your_last_turn(qty):
        return None
    negated = NOT if fewer else ""
    if tag_of(qty) == "PropertyAggregate":
        batch = getattr(getattr(qty, "source", None), "set", None)
        ours = "TriggeringBatch" in (batch, tag_of(batch))
        total = (qty.function, qty.property) == ("Sum", "Power")
        return (
            (f"{negated}{YOUR_ATTACK}attack_power", least, False)
            if (ours and total)
            else None
        )
    if tag_of(qty) == "CardsDrawnThisTurn" and _yours(qty) and least == 1 + 1:
        return (f"{negated}{ROW}second_draw", 1, False)
    if tag_of(qty) == "LifeLost" and _yours(qty) and least == 1:
        return (f"{negated}{EVENT}you_lose_life", 1, False)
    if tag_of(qty) == "SacrificedThisTurn" and _yours(qty):
        said = [str(w) for w in getattr(qty.filter, "type_filters", None) or ()]
        plain = len(said) == 1 and not filter_predicates(qty.filter)
        gave = _GAVE.get(said[0], "") if plain else ""
        return (f"{negated}{gave}", least, False) if gave else None
    if tag_of(qty) == "ObjectCount" and fewer:
        # "if you control no legendary creature", "no other ..."
        held = kind_held(qty.filter)
        return (f"{negated}{held[0]}", least, held[1]) if held else None
    event = _event_of(qty)
    return (f"{negated}{EVENT}{event}", least, False) if event else None


def _in_a_state(filt: object) -> str:
    """What a count of your creatures in a state asks: tapped ones by your attackers
    (LOW: one tapped for mana or a cost), ones with a counter of any kind; ``""`` for
    any other."""
    if filter_controller(filt) != "You" or filter_core_types(filt) != ("Creature",):
        return ""
    said = [p for p in list_field(filt, "properties") if tag_of(p) != "InZone"]
    if [tag_of(p) for p in said] == ["Tapped"]:
        return f"{EVENT}attackers"
    if [tag_of(p) for p in said] == ["Counters"]:
        one = said[0]
        some = (one.comparator, fixed_count(one.count)) == ("GE", 1)
        return (
            COUNTERED if some and "Any" in (one.counters, tag_of(one.counters)) else ""
        )
    return ""


#: What left the battlefield, by whether it says "nonland" and whose it was.
_LEAVES = {
    (True, None): "nonland_leaves_any",
    (True, "You"): "your_nonland_leaves",
    (False, "You"): "yours_leaves",
}


def whose_turn(cond: object, *, theirs: bool = False) -> str:
    """The turn a trigger's own condition keeps its event to: :data:`YOUR_TURN`, the
    opponents' (:data:`NOT` that), alone or beside others; ``""`` where it says none.
    ``theirs``: the event is an opponent's, so "if it's not their turn" is yours."""
    cond = unwrapped(cond)
    parts = list_field(cond, "conditions") if tag_of(cond) == "And" else [cond]
    said = {asks[0] for part in parts if (asks := turn_asks(part))}
    if theirs and said & {THEIR_OWN_TURN, NOT + THEIR_OWN_TURN}:
        return NOT + YOUR_TURN if THEIR_OWN_TURN in said else YOUR_TURN
    return next((k for k in (YOUR_TURN, NOT + YOUR_TURN) if k in said), "")


def _your_hand(cond: object) -> tuple[str, int, bool] | None:
    """What a condition on how many cards your hand holds asks: no more than a number
    ("if you have no cards in hand"), or more than one ("seven or more")."""
    qty = getattr(getattr(cond, "lhs", None), "qty", None)
    if tag_of(qty) != "HandSize":
        return None
    said_number = getattr(cond, "rhs", None)
    number = getattr(said_number, "value", None)  # none at all, a 0, among them
    if tag_of(said_number) != "Fixed" or not isinstance(number, int):
        return None
    if tag_of(getattr(qty, "player", None)) != "Controller":
        return None
    said = getattr(cond, "comparator", "")
    if said in ("LE", "LT") or (said == "EQ" and not number):
        return (HAND, number - (said == "LT"), False)
    if said in ("GE", "GT"):
        return (NOT + HAND, number - (said == "GE"), False)
    return None


def turn_asks(cond: object) -> tuple[str, int, bool] | None:
    """:func:`asked`, and every condition only a turn's count answers: what happened
    this turn (:data:`EVENT`), whose turn it is, one negated or one of two, you have max
    speed (CR 702.179e), you cast an instant or a sorcery spell this turn."""
    if got := asked(cond):
        return got
    cond = unwrapped(cond)
    qty = getattr(getattr(cond, "lhs", None), "qty", None)
    if entries_turn(qty) == "LastTurn" and getattr(cond, "comparator", "") == "GE":
        got = _this_turn(qty, fixed_count(getattr(cond, "rhs", None)))
        return (LAST_TURN + got[0], got[1], got[2]) if got else None
    if tag_of(cond) in ("CastVariantPaid", "CastVariantPaidInstead"):
        from mtg_utils._analysis.links.cost_impact import cheaper_casts_input

        # not mayhem, which the file does not count and the numbers never meet (G70)
        variant = getattr(cond, "variant", "")
        counted = variant in cheaper_casts_input()["keyword"]
        return (PAID_COST + variant, 1, False) if counted else None
    if more := _joined(cond) or _of_the_turn(cond):
        return more
    if rare := rare_conditions.asks(cond) or _your_hand(cond):
        return rare
    if tag_of(cond) == "HasEnduringStory":
        return (STORIED, _STORY, False)
    if tag_of(cond) in _COMPLETED and not present(getattr(cond, "specific", None)):
        return (DUNGEON, 1, False)
    if tag_of(cond) == LEVEL_LEAF:
        return (LEVEL, cast("Any", cond).level, False)
    if tag_of(cond) == "And":
        # "during your turn, ..." of a Class's level: the level, half a round
        parts = list_field(cond, "conditions")
        level = [one for one in parts if tag_of(one) == LEVEL_LEAF]
        mine = [one for one in parts if tag_of(one) == "DuringYourTurn"]
        if len(level) == len(mine) == 1 and len(parts) == len(level) + len(mine):
            return (OWN_LEVEL, level[0].level, False)
    if tag_of(cond) == "HasMaxSpeed":
        return (MAX_SPEED, _SPEED_RAISES, False)
    qty = getattr(getattr(cond, "lhs", None), "qty", None)
    filt = getattr(qty, "filter", None)
    if (metric := getattr(qty, "metric", None)) is not None:
        # "if mana from a Treasure was spent to cast it": a Treasure of yours was there
        made_by = filter_subtypes(getattr(metric, "source_filter", None))
        if len(made_by) == 1 and tag_of(qty) == "ManaSpentToCast":
            return (f"{how_many.PERMANENT}Subtype:{next(iter(made_by))}", 1, False)
    if (
        "AttachedToRecipient" in filter_predicates(filt)
        and tag_of(qty) == "ObjectCount"
    ):
        # "as long as two or more Equipment are attached to it": others beside this one
        least = fixed_count(getattr(cond, "rhs", None)) or 0
        kinds_on = filter_subtypes(filt)
        if getattr(cond, "comparator", "") == "GE" and least > 1 and len(kinds_on) == 1:
            return (f"Subtype:{next(iter(kinds_on))}", least - 1, True)
    if (
        tag_of(qty) == "CountersOn"
        and tag_of(getattr(qty, "scope", None)) in ("Recipient", "ChainRootTarget")
        and getattr(cond, "comparator", "") == "GE"
        and fixed_count(getattr(cond, "rhs", None)) == 1
    ):
        # "if it has a counter on it", "if that creature had a +1/+1 counter on it"
        return (how_many.ON_IT, 1, False)
    kinds = {t for arm in filter_arms(filt) for t in filter_core_types(arm)}
    if (
        tag_of(qty) == "SpellsCast"
        and not since_your_last_turn(qty)
        and getattr(qty, "scope", None) == "Controller"
        and kinds == {"Instant", "Sorcery"}
        and getattr(cond, "comparator", "") == "GE"
        and fixed_count(getattr(cond, "rhs", None)) == 1
    ):
        return (CAST_THIS_TURN, 1, False)
    return _mana_spent_asks(cond, qty)


def _mana_spent_asks(cond: object, qty: object) -> tuple[str, int, bool] | None:
    """What a condition on the mana a spell was cast with asks: "if five or more mana
    was spent to cast that spell" (:data:`SPENT_ON_IT`, the number) of the spell the
    trigger watches, "using mana produced by this" the card's own, "if mana from a
    Treasure was spent to cast this spell" a permanent of that kind; ``None`` for any
    other."""
    if tag_of(qty) != "ManaSpentToCast":
        return None
    metric = getattr(qty, "metric", None)
    least = getattr(getattr(cond, "rhs", None), "value", None)
    how = getattr(cond, "comparator", "")
    if tag_of(metric) == "Total" and str(getattr(qty, "scope", "")).endswith(
        "TriggeringSpell"
    ):
        return (SPENT_ON_IT, least, False) if how == "GE" and least else None
    if tag_of(metric) == "FromSource" and (how, least) == ("GT", 0):
        if tag_of(getattr(metric, "source_filter", None)) == "SelfRef":
            return (WITH_ITS_MANA, 1, False)
        kinds = filter_subtypes(getattr(metric, "source_filter", None))
        if len(kinds) == 1:
            return (f"Subtype:{next(iter(kinds))}", 1, False)
    return None
