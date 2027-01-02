"""WHO ANSWERS FOR AN EFFECT (ADR-0070's amendment "silent clauses"; G553, and
ADR-0073's "a word is no answer"; G745): a line is READ only where EVERY effect its
tree types is answered for: by a link of a family the one table names for that kind (a
figure, a zero that is the number's own answer, or a word of the closed list
:data:`CLOSED` whose carrier stands on the card: no other word), by a link that FOLDS
it into its own number (``families.Family.folds``, from the link's facts), by the
card's own ability that spends it (a counter on itself, energy), or because it is a
step of its line and no effect of its own. BESIDE such a figure any other word still
leaves the effect open, unless somebody carries what it is about (:func:`_left_open`).
An effect nobody answers for is SILENT: the line stays counted or learned, and it is
OPEN on the meter (``ability_classes.Ability.silent``).

The table is ``data/effect_events.json``: its ``in`` kinds are the events family's own
(answered by a link of that name alone), its ``answers`` block says of every other kind
who answers for it and how it is said. A kind in neither is itself a finding
(:data:`NO_ROW`). Facts only: no card's name, no clause's words.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from importlib import import_module
from typing import TYPE_CHECKING, Any

from mtg_utils._analysis.links.effect_events import (
    CREWLESS,
    GENERIC,
    SPELL_RETURNED,
    THEIR_SEARCH,
    _copies_no_creature,
    cast_rider,
    change_name,
    event_name,
    own_changes,
    table,
)
from mtg_utils._card_ir.crosswalk.core import iter_nested_granted_effect_concepts
from mtg_utils._card_ir.crosswalk.reads import (
    SAME_NAME_PREDICATE,
    counter_keyword,
    effect_wrapper_field,
    fixed_count,
    list_field,
    stack_object_kinds,
    tag_of,
)
from mtg_utils._card_ir.mirror.runtime import MISSING

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

_SELF = "SelfRef"
#: What must stand on the card for a word of the closed list to answer: nothing (the
#: word says itself who counts it: the land's own line, the card's own stay); a sized
#: removal or arrival link on any line; a figure of the card's own (the price given up,
#: the cards given up, the second cast's own of the link's family).
NOTHING_MORE = ""
A_REMOVAL = "a sized removal link"
AN_ARRIVAL = "a sized arrival link"
PRICE_PAID = "the part yours: paid"
CARDS_GIVEN = "the part cards given up"
SECOND_CASTS = "the second cast's figure"
#: A half that asks whether the card was cast from a graveyard, on a card whose
#: second cast, which meets it, has a figure of the link's family.
YARD_HALVES = "the second cast's figure of its from-the-graveyard half"
#: A save counted on whole cards ("Target creature you control gets +1/+0 and gains
#: indestructible until end of turn"): what those cards did on the turn they were cast
#: holds the raise or the keyword the SAME creature gets beside it
#: (the saves' own number says which; G765 (1)).
A_COUNTED_SAVE = "the save's figure, counted with all its card does that turn"
#: The carriers a card's figures show, not its links (``families.card_row``).
FIGURED = frozenset({PRICE_PAID, CARDS_GIVEN, SECOND_CASTS, YARD_HALVES})
_CARRIER_LINKS = {
    A_REMOVAL: "leave",
    AN_ARRIVAL: "enters",
    A_COUNTED_SAVE: "protection",
}
#: What a boost's row shows where such a save holds it.
ON_THE_SAVED = "on_the_saved"
#: THE CLOSED LIST (G745): the only words that answer for an effect, each by the module
#: and the constant that writes it, with the carrier that must stand on the card. It may
#: only shrink (``test_links_word_answers.py`` pins it); the last five came with G765,
#: whose carrier was counted with their effect in it.
CLOSED = (
    ("families", "LAND_DROP", NOTHING_MORE),
    ("ability_classes", "ITS_OWN_END", NOTHING_MORE),
    ("ability_classes", "ENDED_AND_GONE", A_REMOVAL),
    ("ability_classes", "LEFT_ON_THE_ENDED", A_REMOVAL),
    ("families", "GOES_AGAIN", AN_ARRIVAL),
    ("ability_classes", "YOURS_GIVEN_UP", PRICE_PAID),
    ("draw_impact", "PRICE_ONLY", CARDS_GIVEN),
    ("boost_impact", "NO_USE", SECOND_CASTS),
    ("boost_impact", "CONDITIONAL", YARD_HALVES),
    ("trick_impact", "NOT_ALONE", A_COUNTED_SAVE),
    ("trick_impact", "KEYWORD_ONLY", A_COUNTED_SAVE),
    ("trick_impact", "PROTECTIVE_RIDER", A_COUNTED_SAVE),
    ("trick_impact", "MODAL", A_COUNTED_SAVE),
    ("ability_boost_impact", "EVENT", A_COUNTED_SAVE),
)
#: The Equipment or Aura that hands a creature the ability ("sacrifice <this>").
_HANDED_BY = "GrantingObject"
_MOVES = frozenset({"ChangeZone", "ChangeZoneAll"})
_COUNTERS = frozenset({"PutCounter", "PutCounterAll"})
#: (a hone counter gives its Equipment's creature +1/+0, CR 122.1j)
_SIZES = frozenset({"P1P1", "M1M1", "hone"})
#: A keyword counter (CR 122.1b): the number that reads THAT keyword says so
#: (``families.Family.folds``), never the +1/+1 counter put on beside it.
KEYWORD_PUT = "PutCounter/keyword"
#: The mark on cards the same line exiles, and counters on what it takes for a turn.
MARKED = "PutCounter/mark"
FOR_ITS_TURN = "PutCounter/for-its-turn"
_LIBRARY_EXILES = frozenset({"ExileTop", "ExileFromTopUntil"})
#: Cards an earlier step of the same line looked at, found or moved.
_TRACKED = "TrackedSet"
#: The hand-outs whose text types effects of its own: those answer for themselves.
_HANDED = frozenset({"GrantTrigger", "GrantAbility", "GrantStaticAbility"})
EMBLEM = "CreateEmblem"
EVENTS = "effect_events"
#: What the table answers with where the card's own other ability must spend it.
SPENT = "spent"
#: The words of a kind the table does not hold: a finding.
NO_ROW = "a kind of effect no row of the table names"
#: A clause phase left out of a line a number counts.
NO_QUANTITY = "a count the parser could not read"
NO_CONDITION = "a condition the parser could not read"
#: The word of a link an opponent may choose in place of the line's counted half
#: ("target opponent may have you ... If they don't, ..."): it answers for nothing.
THEIR_CHOICE = "an opponent chooses between it and the line's other half: unread"
#: A creature token whose size nobody reads, the words of its "token body" link: the
#: count of tokens alone does not answer for it (G592 (2): the refit reads the points
#: in place of the count, G587).
NO_SIZE = "a token whose size no count of the board gives: unread"
UNREAD_TOKENS = (NO_SIZE,)
TOKEN_BODY = "token body"
#: The second half of an effect that does two things (an explore's or a connive's
#: counter beside its card): a row of the table of its own, answered for by itself.
COUNTER_HALF = "/counter"
#: "... and that spell can't be countered", "if that mana is spent on a creature
#: spell, it gains haste": what a line's mana gives the spell it pays for (phase's
#: ``grants``), a second effect beside the mana itself.
MANA_RIDER = "Mana/grants"
#: "That permanent loses all abilities for as long as this creature remains": what a
#: counter does besides, which phase types on the counter itself (``source_rider``)
#: and no instruction, static or granted text names.
BLANKS_BESIDE = "GenericEffect/RemoveAllAbilities"
#: The half of a spell taken that gives it to you: its caster's loss is the
#: counterspells' number, and what it does for you is nobody's.
TAKEN_HALF = "/to-you"
#: A creature that enters as a copy (CR 707.5): the leave family's own copies.
COPY_AS_IT_ENTERS = "BecomeCopy/enters"


#: The word of a link whose number was worked out and came to nothing: a figure's 0.
NOUGHT = "0"

#: WHO CARRIES WHOM: the whole list, one row a sentence. A row is (carrier family,
#: its verbs, the arriving body's quick-pass rows, carried family, the carried words,
#: what the carrier's link shows, what the carried link shows, why); empty verbs,
#: rows, words or shows mean any. What a link row shows: :data:`SHOWS`. A word is
#: (module, constant). Nothing outside this list carries: the effect stays open. It
#: may only shrink (``test_links_word_carriers.py`` pins it).
_REMOVES = ("Pump", "PumpAll", "AddToughness")
#: What a link row shows of its link, beside its word (``families.link_rows``): it
#: lowers a creature, it gives no keyword but a save, it says a size, a counted save
#: holds it.
LOWERS_A_CREATURE, SAVES_ONLY, SIZES = "lowers", "saves_only", "sizes"
SHOWS = (LOWERS_A_CREATURE, SAVES_ONLY, SIZES, ON_THE_SAVED)
_MANA = "Mana"
_HASTE = ("boosts", "HASTE_WORD")
_LAND_PUT = ("arrivals_impact", "LAND_PUT")
CARRIES = (
    (
        "leave",
        _REMOVES,
        (),
        "boost",
        (),
        (),
        (LOWERS_A_CREATURE,),
        "a shrink: the removal number reads what it takes off the battlefield",
    ),
    (
        "taken",
        ("GainControl",),
        (),
        "boost",
        (_HASTE,),
        (),
        (),
        "a theft: the haste it gives is the taken creature's attack",
    ),
    (
        "protection",
        (),
        (),
        "boost",
        (("boosts", "PROTECTION_WORD"),),
        (),
        (SAVES_ONLY,),
        "a line that gives a save alone is the protection number's: its figure there",
    ),
    (
        "enters",
        (),
        ("UNEARTH", "ONE_TURN_PUT"),
        "boost",
        (_HASTE,),
        (),
        (),
        "a creature put for one turn: its rent is the turn it is there with haste",
    ),
    (
        "enters",
        (),
        ("AVERAGE",),
        "boost",
        (("boosts", "KEYWORD_WORD"),),
        (),
        (),
        "a put that sets a size and a keyword: the arriving body is read",
    ),
    (
        "enters",
        (),
        ("GRANTED",),
        "boost",
        (("trick_impact", "MODAL"),),
        (),
        (),
        "a mode that returns a creature at a new size: the returned body is read",
    ),
    (
        "made body",
        (),
        (),
        "enters",
        (("arrivals_impact", "NO_VIEW"), ("arrivals_impact", "WATCHED")),
        (),
        (),
        "an earthbent land that comes back: a step of the earthbend, its body counted",
    ),
    (
        "leave",
        (),
        (),
        "enters",
        (("arrivals_impact", "BACK_AS_IT_WAS"),),
        (),
        (),
        "a blink: the card that comes back is no new card",
    ),
    (
        "draw",
        (),
        (),
        "leave",
        (("ability_classes", "YOURS_GIVEN_UP"),),
        (),
        (),
        "your own permanent returned to hand: the draw number counts the card back",
    ),
    (
        "draw",
        (),
        (),
        "enters",
        (_LAND_PUT, ("arrivals_impact", "UNTYPED_PUT")),
        (),
        (),
        "a card a search or a look finds: the draw number counts the card found",
    ),
    (
        "mana",
        (),
        (),
        "enters",
        (_LAND_PUT,),
        (),
        (),
        "a land put onto the battlefield: the mana number reads it",
    ),
    (
        "body",
        (),
        (),
        "boost",
        (("boost_impact", "NOTHING_HELD"),),
        (),
        (),
        "an Equipment put on the token it makes: the body counts the token",
    ),
    (
        "locks",
        (),
        (),
        "boost",
        (("boosts", "SHRINK_WORD"),),
        (SIZES,),
        (SIZES,),
        "a lock carries the size it sets: the body it locks is read",
    ),
)

#: A permanent made a creature with no size said (a Vehicle's printed one).
WAKES = "GenericEffect/AddType/creature"
_SIZED_BY = frozenset(
    {
        "SetPower",
        "SetToughness",
        "SetDynamicPower",
        "SetDynamicToughness",
        "SetPowerDynamic",
        "AddPower",
        "AddToughness",
        "AddDynamicPower",
        "AddDynamicToughness",
    }
)
#: Other cards a line puts onto the battlefield beside its own card's return.
BESIDE_ITS_OWN = "ChangeZone/Battlefield/others"
#: The end of a spell cast by the line itself, a step of it.
CAST_ENDS = "ExileResolvingSpellInsteadOfGraveyard"
_TOKENS = frozenset({"Token", "CopyTokenOf"})
_CITES = re.compile(r"\s*\((?:CR|G\d|digital)[^)]*\)")


def _name(unit: AbilityUnit, node: object) -> str:
    """The effect's name in the table: the events family's, a zone move by where it
    goes, a counter by what it does, a card put back into a library by whose."""
    tag = tag_of(node) or ""
    target = tag_of(getattr(node, "target", None)) or ""
    if event_name(unit, node) == SPELL_RETURNED:
        return SPELL_RETURNED
    if tag in _MOVES:
        to = str(getattr(node, "destination", None) or "")
        if to == "Battlefield" and target == "Any" and _found_by_them(unit, node):
            return THEIR_SEARCH  # the land they find, put where they find it
        if to == "Battlefield" and target != _SELF and _returns_itself(unit):
            return BESIDE_ITS_OWN
        if to == "Battlefield" and _turns_over(unit, node):
            return "Transform"
        if to == "Exile" and "spell" in stack_object_kinds(
            getattr(node, "target", None)
        ):
            return "ChangeZone/spell"  # "Exile all other spells": no card of a board
        if to == "Exile" and _ends_a_cast(unit, node):
            return CAST_ENDS
        own = target == _SELF and to != "Battlefield"
        own = own or (to == "Exile" and _own_card_that_died(unit, node))
        return "ChangeZone/self" if own else f"ChangeZone/{to}"
    if tag == "GainControl" and _takes_a_spell(unit, node):
        return "GainControl/spell"
    if tag in _COUNTERS:
        kind = str(getattr(node, "counter_type", None) or "")
        if kind in _SIZES:
            return "PutCounter/size"
        name = event_name(unit, node)
        if name in table()["in"]:
            return name
        if kind in ("stun", "shield"):
            return f"PutCounter/{kind}"
        if counter_keyword(kind):
            return KEYWORD_PUT
        if target.startswith(_TRACKED) and _exiles_cards(unit):
            return MARKED
        if _taken_off_again(unit, node):
            return FOR_ITS_TURN
        return "PutCounter/own" if target == _SELF else "PutCounter/other"
    if tag == "BecomeCopy" and unit.origin == "replacement":
        # the body number reads a creature's copy that stays: one of an enchantment,
        # or one until the turn ends, is nobody's yet
        for_good = getattr(node, "duration", MISSING) in (None, MISSING)
        if for_good and not _copies_no_creature(node):
            return COPY_AS_IT_ENTERS
    if tag == "SearchLibrary" and SAME_NAME_PREDICATE in {
        tag_of(one) for one in list_field(getattr(node, "filter", None), "properties")
    }:
        return f"{tag}/same-name"  # the other copies of the card the line takes
    if tag == "Sacrifice" and target in (_SELF, _HANDED_BY):
        return f"{tag}/self"  # what the line spends of its own card
    if tag == "TurnFaceUp" and target == "Typed":
        return f"{tag}/another"  # "you may turn a creature you control face up"
    if tag == "RevealHand" and target == "Controller":
        return f"{tag}/yours"  # a card of your own hand shown: no effect
    if (
        tag == "ChooseFromZone"
        and getattr(node, "zone", None) == "Hand"
        and getattr(node, "zone_owner", None) == "Controller"
    ):
        # the same since phase v0.155.0, which picks the card and then shows it: what
        # is done with the card picked is a step of its own
        return "RevealHand/yours"
    if tag == "GrantCastingPermission" and (
        tag_of(getattr(node, "grantee", None)) == "ObjectOwner"
    ):
        return f"{tag}/owner"
    if tag == "PutAtLibraryPosition" and (
        target == _SELF or target.startswith(_TRACKED)
    ):
        return f"{tag}/rest"
    return event_name(unit, node)


def _exiles_cards(unit: AbilityUnit) -> bool:
    """Whether a line exiles cards from a library before it marks them with a counter
    another line of the card asks for ("with a collection counter on it")."""
    return any(tag_of(c.node) in _LIBRARY_EXILES for c in unit.effects)


def _taken_off_again(unit: AbilityUnit, node: object) -> bool:
    """Whether the counters ``node`` puts on what the line takes for the turn come off
    it again as the turn ends ("remove ten charge counters from it at the beginning of
    the next end step"): a Spacecraft awake for the attack it was taken for."""
    put = [getattr(node, at, None) for at in ("counter_type", "count")]
    return any(tag_of(c.node) == "GainControl" for c in unit.effects) and any(
        tag_of(c.node) == "RemoveCounter"
        and [getattr(c.node, at, None) for at in ("counter_type", "count")] == put
        for c in unit.effects
    )


def _own_card_that_died(unit: AbilityUnit, node: object) -> bool:
    """Whether what an exile takes is the card itself, just died ("When this creature
    dies, exile it and create ...", "... you may exile it. If you do, return this card
    ..."): a step of the line, whose other effect is read."""
    return tag_of(getattr(node, "target", None)) == "TriggeringSource" and any(
        tag_of(getattr(one, "valid_card", None)) == _SELF
        and str(getattr(one, "origin", "")) == "Battlefield"
        and str(getattr(one, "destination", "")) == "Graveyard"
        for one in (unit.node,)
    )


def _takes_a_spell(unit: AbilityUnit, node: object) -> bool:
    """Whether what you gain control of is on the stack ("Choose target spell ... gain
    control of that spell"): a spell its caster no longer has, as a counterspell stops
    it (``countering`` counts the card's every use); what it does for you is unread,
    LOW."""
    chosen = [
        getattr(c.node, "target", None)
        for c in unit.effects
        if c.node is node or tag_of(c.node) == "TargetOnly"
    ]
    return any("spell" in stack_object_kinds(one) for one in chosen)


def _ends_a_cast(unit: AbilityUnit, node: object) -> bool:
    """Whether an exile is what becomes of a spell the same line lets you cast ("If a
    spell cast this way would be put into a graveyard, exile it instead"): the
    instruction right after the cast, on the same card, from no zone of its own."""
    nodes = [c.node for c in unit.effects]
    at = next((i for i, one in enumerate(nodes) if one is node), 0)
    return (
        at > 0
        and tag_of(nodes[at - 1]) == "CastFromZone"
        and tag_of(getattr(node, "target", None)) == "ParentTarget"
        and getattr(node, "origin", None) in (None, MISSING)
    )


def _returns_itself(unit: AbilityUnit) -> bool:
    """Whether a line returns its own card to the battlefield: a figure of that return
    answers for no other card the line puts there (G760 (5))."""
    return any(
        tag_of(c.node) in _MOVES
        and str(getattr(c.node, "destination", None) or "") == "Battlefield"
        and tag_of(getattr(c.node, "target", None)) == _SELF
        for c in unit.effects
    )


def _turns_over(unit: AbilityUnit, node: object) -> bool:
    """Whether a permanent's own line exiles it and returns it with its other face up
    ("exile Jace, then return him to the battlefield transformed"): the card turning to
    its other face, as a transform does."""
    from mtg_utils._analysis.links.back_face import comes_in_transformed

    spell = unit.origin == "ability" and unit.kind == "Spell"
    itself = tag_of(getattr(node, "target", None)) in (_SELF, "ParentTarget")
    if not itself or not comes_in_transformed(node):
        return False
    if spell:
        # "if this spell was cast from a graveyard, exile it, then put it onto the
        # battlefield transformed": the card that was cast, by what the exile asks
        asked = effect_wrapper_field(unit.node, node, "condition")
        return tag_of(asked) == "WasCast"
    return any(
        tag_of(c.node) in _MOVES
        and str(getattr(c.node, "destination", None) or "") == "Exile"
        and tag_of(getattr(c.node, "target", None)) == _SELF
        for c in unit.effects
    )


def _found_by_them(unit: AbilityUnit, node: object) -> bool:
    """Whether a card put onto the battlefield from a library is the one another
    player's search of the same line found."""
    return str(getattr(node, "origin", "")) == "Library" and any(
        event_name(unit, c.node) == THEIR_SEARCH for c in unit.effects
    )


def _wakes(unit: AbilityUnit) -> frozenset[int]:
    """The changes that make a permanent a creature and say no size: nothing else of
    the line stands for the creature it is then, so a body must answer for it."""
    out: set[int] = set()
    for node in unit.iter_typed():
        mods = list_field(node, "modifications")
        if {str(tag_of(mod)) for mod in mods} & _SIZED_BY:
            continue
        out |= {
            id(mod)
            for mod in mods
            if tag_of(mod) == "AddType"
            and getattr(mod, "core_type", None) == "Creature"
        }
    return frozenset(out)


def _change(unit: AbilityUnit, change: object) -> str:
    """One change of a static handed out, by its name in the table: an extra land play
    is the mana family's own kind, a creature made with no size a body's, and one that
    can't become suspected is kept what "no longer suspected" makes it."""
    if id(change) in _wakes(unit):
        # a Vehicle of yours awake for the turn at its own size: the events family's
        return name if (name := change_name(unit, change)) == CREWLESS else WAKES
    mode = getattr(change, "mode", None)
    if str(getattr(mode, "key", mode)) == "MayPlayAdditionalLand":
        return "AdditionalLandDrop"
    if str(getattr(mode, "key", mode)) == "CantBecomeSuspected":
        return "Unsuspect"
    return change_name(unit, change)


def _as_it_would_have(unit: AbilityUnit, node: object) -> bool:
    """Whether ``node`` is the one event a replacement replaces, once more ("instead you
    scry 1, then that creature explores"): what that explore does is the line's that
    made it, and no gain of this one (CR 614.6)."""
    if unit.origin != "replacement" or tag_of(node) != getattr(
        unit.node, "event", None
    ):
        return False
    count = getattr(node, "count", None)
    return count in (None, MISSING) or fixed_count(count, up_to=False) == 1


def typed(unit: AbilityUnit) -> tuple[str, ...]:
    """Every effect ``unit`` types, by its name, once a kind: its instructions but the
    event it replaces (:func:`_as_it_would_have`), what a static of it changes, and the
    effects of the text it hands out (a granted ability, a token's own, an emblem's)."""
    handed = [
        _name(unit, c.node) for c in iter_nested_granted_effect_concepts(unit.node)
    ]
    # its first alone, as the draws read it (``draws.DrawLink.repeats_event``): "instead
    # it explores, then it explores again" makes a second one
    repeats = next((c.node for c in unit.effects if _as_it_would_have(unit, c.node)), 0)
    out = [
        _name(unit, c.node)
        for c in unit.effects
        if tag_of(c.node) != GENERIC
        and c.node is not repeats
        and not (handed and tag_of(c.node) == EMBLEM)
        and not cast_rider(unit, c.node)
    ]
    own = own_changes(unit)
    out += [
        _change(unit, c.node)
        for c in unit.statics
        if (mod := tag_of(c.node))
        and not (handed and mod in _HANDED)
        and id(c.node) not in own
    ]
    every = [name for name in (*out, *handed) if name]
    if any(tag_of(n) == "Mana" and list_field(n, "grants") for n in unit.iter_typed()):
        every.append(MANA_RIDER)
    if any(
        tag_of(getattr(c.node, "source_rider", None)) == "LosesAbilities"
        for c in unit.effects
    ):
        every.append(BLANKS_BESIDE)
    rows = table()["answers"]
    every += [
        half
        for name in every
        for suffix in (COUNTER_HALF, TAKEN_HALF)
        if (half := name + suffix) in rows
    ]
    return tuple(dict.fromkeys(every))


def handed(unit: AbilityUnit) -> tuple[str, ...]:
    """The effects of :func:`typed` that only the text ``unit`` hands out types (a
    granted ability's, a token's own, an emblem's), never its own instructions."""
    text = {_name(unit, c.node) for c in iter_nested_granted_effect_concepts(unit.node)}
    text -= {_name(unit, c.node) for c in unit.effects}
    return tuple(name for name in typed(unit) if name in text)


def _row(name: str) -> Mapping[str, Any] | None:
    rows = table()["answers"]
    return rows.get(name) or rows.get(name.partition("/")[0])


def said(name: str) -> str:
    """The effect ``name`` in plain words."""
    if name in (NO_QUANTITY, NO_CONDITION, *UNREAD_TOKENS):
        return name
    own = table()["in"].get(name)
    if own is not None:
        return _CITES.sub("", own)
    row = _row(name)
    return row["said"] if row else f"{NO_ROW}: {name}"


@cache
def closed_words() -> Mapping[str, str]:
    """:data:`CLOSED` as word -> carrier. Read late: those modules read this one."""
    return {
        getattr(import_module(f"{__package__}.{module}"), constant): carrier
        for module, constant, carrier in CLOSED
    }


@cache
def _zeros() -> frozenset[str]:
    return import_module(f"{__package__}.ability_classes").ZERO_ANSWERS


@dataclass(frozen=True)
class Standing:
    """What a card holds that can carry a word: every link of its lines, and the
    carriers its figures show (:data:`FIGURED`; a second cast's as
    ``"<carrier>:<family>"``)."""

    links: Sequence[Mapping[str, Any]] = ()
    figured: Collection[str] = ()

    def holds(self, carrier: str, link: Mapping[str, Any]) -> bool:
        """Whether ``carrier`` stands on the card for the word of ``link``."""
        family = link["family"]
        if carrier == NOTHING_MORE:
            return True
        if carrier == A_COUNTED_SAVE and not link.get(ON_THE_SAVED):
            return False
        if carrier in _CARRIER_LINKS:
            return any(
                lk["family"] == _CARRIER_LINKS[carrier] and lk["state"] == "sized"
                for lk in self.links
            )
        if carrier in (SECOND_CASTS, YARD_HALVES):
            return f"{carrier}:{family}" in self.figured
        return carrier in self.figured


def _says(link: Mapping[str, Any], standing: Standing) -> bool:
    """Whether a link answers: a figure, a zero that is the number's own answer, or a
    word of the closed list whose carrier stands."""
    if link["state"] == "sized":
        return True
    why = link.get("why")
    if link["state"] == "unsized" and why in _zeros():
        return True
    carrier = closed_words().get(why)
    return carrier is not None and standing.holds(carrier, link)


def _names(name: str, link: Mapping[str, Any]) -> bool:
    """Whether ``link``'s verb is the effect ``name`` itself: phase's own tag, or the
    verb the table asks of its family."""
    row = _row(name)
    return link["verb"] == name.partition("/")[0] or (
        row is not None and f"{link['family']}:{link['verb']}" in row["by"]
    )


@cache
def _carriers() -> tuple[tuple[Any, ...], ...]:
    """:data:`CARRIES` with its words and arrival rows read. Late: those modules read
    this one."""

    def read(module: str, constant: str) -> str:
        return getattr(import_module(f"{__package__}.{module}"), constant)

    bodies = import_module(f"{__package__}.arriving_bodies")
    return tuple(
        (
            family,
            verbs,
            tuple(bodies.quick_row(getattr(bodies, one)) for one in rows),
            carried,
            frozenset(read(*word) for word in words),
            theirs,
            shows,
        )
        for family, verbs, rows, carried, words, theirs, shows, _why in CARRIES
    )


def _carries(other: Mapping[str, Any], link: Mapping[str, Any]) -> bool:
    """Whether the figure of ``other`` stands for the effect ``link`` has only a word
    for, by the closed list :data:`CARRIES`."""
    return any(
        other["family"] == family
        and link["family"] == carried
        and (not verbs or other["verb"] in verbs)
        and (
            not rows
            or any(f" {row} " in f" {other.get('inputs', '')} " for row in rows)
        )
        and (not words or link.get("why") in words)
        and all(other.get(one) for one in theirs)
        and all(link.get(one) for one in shows)
        for family, verbs, rows, carried, words, theirs, shows in _carriers()
    )


def _their_mana(name: str, names: Collection[str], link: Mapping[str, Any]) -> bool:
    """Whether ``link`` is the mana the line makes beside the effect ``name``: the
    table lets its figure stand for a card you may cast later, not its word, which the
    mana answers for itself (a token's own ability: Glimpse the Impossible)."""
    return link["verb"] == _MANA != name and link["family"] == "mana" and _MANA in names


def _left_open(
    name: str,
    names: Collection[str],
    links: Sequence[Mapping[str, Any]],
    standing: Standing,
) -> tuple[str, ...]:
    """The words that leave the effect ``name`` open among ``links``, those of the
    families that answer for it: a link that carries only a word (no zero answer, no
    closed word, no :data:`NOUGHT`, no price), about this effect of the line
    (:func:`_names`; a verb that is none of ``names`` is about each), and carried by
    nobody (:func:`_carries`). A figure of its own family beside it is about another
    half: a creature hit and a planeswalker, their fighter and yours. A token body's
    word opens nothing here: the token's count stands beside it
    (:data:`UNREAD_TOKENS` are the words that do)."""
    return tuple(
        str(link["why"])
        for link in links
        if link["state"] != "sized"
        and link["family"] != TOKEN_BODY
        and not _their_mana(name, names, link)
        and link.get("why") not in ("", None, NOUGHT)
        and link.get("role") != "cost"
        and not _says(link, standing)
        and (_names(name, link) or not any(_names(one, link) for one in names))
        and not any(_says(one, standing) and _carries(one, link) for one in links)
    )


def _by_events(
    name: str, links: Sequence[Mapping[str, Any]], standing: Standing | None
) -> bool:
    """Whether the events family's own links of ``name`` answer it: on the meter by a
    figure, and by none where a second half of it has only a word (a creature that
    can't block, and the attack it is then made to make). Without ``standing`` (which
    effects have a link at all) a word does, but beside a counted effect."""
    mine = [lk for lk in links if lk["family"] == EVENTS and lk["verb"] == name]
    if standing is None:
        return any(not lk.get("alongside") or lk["state"] == "sized" for lk in mine)
    return any(_says(lk, standing) for lk in mine) and all(
        _says(lk, standing) or lk.get("why") in ("", None, NOUGHT) for lk in mine
    )


def _answered(
    name: str,
    names: Collection[str],
    links: Sequence[Mapping[str, Any]],
    *,
    spent: bool,
    standing: Standing | None,
) -> bool:
    if any(name in lk.get("folds", ()) for lk in links) or _by_events(
        name, links, standing
    ):
        return True
    if standing is None:
        links = [lk for lk in links if lk.get("why") != THEIR_CHOICE]
    row = table()["answers"].get(name)
    if row is None and name in table()["in"]:
        return False  # the events family's own, and no link of that name
    row = row or _row(name)
    if row is None:
        return False
    if not row["by"] or (spent and SPENT in row["by"]):
        return True  # a step of its line, or what another ability of the card spends
    mine = _of(row, links)
    if standing is None:
        return bool(mine)
    return any(_says(lk, standing) for lk in mine) and not _left_open(
        name, names, mine, standing
    )


def _of(
    row: Mapping[str, Any], links: Sequence[Mapping[str, Any]]
) -> list[Mapping[str, Any]]:
    """The links of the families and verbs ``row`` of the table names."""
    by = {tuple(one.partition(":")[::2]) for one in row["by"]}
    return [lk for lk in links if {(lk["family"], ""), (lk["family"], lk["verb"])} & by]


def word(
    name: str,
    links: Sequence[Mapping[str, Any]],
    *,
    names: Collection[str] = (),
    standing: Standing | None = None,
) -> str:
    """The words the answering family's links of a line (its effects ``names``) give a
    silent effect ``name`` in place of a figure, ``"no word"`` where the line has none:
    those that leave it open, where a figure stands beside them."""
    row = table()["answers"].get(name) or _row(name)
    mine = _of(row, links) if row else []
    words: Iterable[str] = ()
    if standing is not None and any(_says(lk, standing) for lk in mine):
        words = _left_open(name, names, mine, standing)
    words = words or [
        lk["why"] for lk in mine if lk["state"] != "sized" and lk.get("why")
    ]
    return " + ".join(dict.fromkeys(words)) or "no word"


def unanswered(
    names: Iterable[str],
    links: Sequence[Mapping[str, Any]],
    *,
    spent: bool = False,
    standing: Standing | None = None,
) -> tuple[str, ...]:
    """The effects of ``names`` nobody answers for, of a line with the link rows
    ``links`` (``families.LINK``); ``spent``: another ability of the card spends the
    counters or the energy it makes. A creature token whose size the "token body"
    family gives a word is that word, whoever counts it and whatever token stands
    beside it. ``standing``: what the card holds, for the meter's rule (a word is no
    answer); ``None``: any link of the answering family answers, as the events family
    asks which effects no family has a link for."""
    names = tuple(names)
    bodies = [lk for lk in links if lk["family"] == TOKEN_BODY]
    why = next((lk["why"] for lk in bodies if lk["why"] in UNREAD_TOKENS), "")
    out = (
        why
        if why and n in _TOKENS
        else None
        if _answered(n, names, links, spent=spent, standing=standing)
        else n
        for n in names
    )
    return tuple(dict.fromkeys(filter(None, out)))


def _step(name: str) -> bool:
    if name not in table()["answers"] and name in table()["in"]:
        return False  # the events family's own
    row = _row(name)
    return row is not None and not row["by"]


def beside_learned(
    names: Iterable[str],
    out: tuple[str, ...],
    *,
    reads: set[str],
    hands_out: bool,
    handed: Collection[str] = (),
) -> tuple[str, ...]:
    """``out`` less what a line's learned kind is made of: a learned line's worth is
    learned whole, so only a SECOND effect beside its own is silent (G568). ``reads``:
    the effects its kinds are made of. ``hands_out``: a kind that is a text handed out,
    made of that text's effect where the line types one effect alone, and of ``handed``,
    those the parser says are the text's; any other of two stays."""
    if hands_out and len([n for n in names if not _step(n)]) == 1:
        return ()
    reads = reads | set(handed) if hands_out else reads
    return tuple(n for n in out if n not in reads)


__all__ = [
    "AN_ARRIVAL",
    "A_COUNTED_SAVE",
    "A_REMOVAL",
    "BESIDE_ITS_OWN",
    "CARDS_GIVEN",
    "CARRIES",
    "CLOSED",
    "FIGURED",
    "KEYWORD_PUT",
    "MANA_RIDER",
    "NOTHING_MORE",
    "NO_CONDITION",
    "NO_QUANTITY",
    "NO_ROW",
    "NO_SIZE",
    "ON_THE_SAVED",
    "PRICE_PAID",
    "SECOND_CASTS",
    "SPENT",
    "THEIR_CHOICE",
    "TOKEN_BODY",
    "UNREAD_TOKENS",
    "WAKES",
    "YARD_HALVES",
    "Standing",
    "beside_learned",
    "closed_words",
    "said",
    "typed",
    "unanswered",
    "word",
]
