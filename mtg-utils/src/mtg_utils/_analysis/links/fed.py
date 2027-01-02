"""AN EVENT THE CARD'S OWN LINES BRING: a trigger that waits for counters put on the
card itself goes off at each use of the card's own lines that put them there (adapt,
"put a +1/+1 counter on this": :func:`puts_on_it`), and seldom beside them (the ladder's
step for other cards' counters on it). A trigger that waits for a player to draw, to
discard, to scry or for the Ring to tempt them goes off at each use of its own lines
that have that player do it, beside the event's row (:func:`does_it`); one that waits
for a face-down permanent of yours, or for counters on another permanent, at each use of
the lines that put them there; one that waits for cards exiled from your library, at
each use of the lines that exile off its top; one that waits for a kind of ability to be
activated (outlast, exhaust, a loyalty ability), at each use of its own
(:func:`activates_it`);
one that waits for a token, or for a permanent a token of its own is, to enter, at each
such token its own lines make (:func:`makes_it`). One that waits for a hit by a kind of
creature the card itself is ("whenever a Dragon you control deals combat damage to a
player" on a Dragon), at each hit of its own body (:func:`hits_itself`), the others'
hits read by the kind's counted share (G764); one that waits
for you to gain life, at each gain its own lines give you and, on a creature with
lifelink, at each of its attacks and blocks (:func:`drinks`). A line feeds no trigger
that is itself, and what feeds a line is not followed further: two that bring each
other's event are each read once at the other's own uses.
Where another family's number counts what the card's own lines do (its mills, its damage
past a creature's toughness, the creatures it gives back, the cards of an opponent's it
lets you play, itself as undying returns it), that number says how often
(:data:`_KINDS`). A trigger that waits for you to sacrifice something ("whenever you
sacrifice another creature", "a Clue", "a permanent") goes off as often as the average
deck does it (``how_often``'s row) AND as often as the card's own lines do:

- a price or an instruction of its own that gives such a permanent up ("{B}{R},
  Sacrifice another creature: ..."): each use one firing for each permanent it takes,
  at the uses its payment is counted at (:mod:`paid`), so the trigger is never below
  its own outlet's uses;
- a token its own lines make that has a "Sacrifice this token" ability: at the counted
  share of such tokens used.

Both are spread over the turns the card is out (``how_often.Event.beside``). The fact
that a trigger may be fed is ``Event.fed``; :func:`on` reads the figure where a number
takes its link, one call a family. The tokens OTHER cards of a deck make are the row's:
where no file counts the kind, the ladder's step."""

from __future__ import annotations

import functools
import math
from dataclasses import replace
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from mtg_utils._analysis.links import having
from mtg_utils._card_ir.crosswalk.core import iter_cost_leaves, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    OPPONENT_WRAPPER_ACTORS,
    activated_ability_units,
    effect_owner_optional,
    effect_owner_player_scope,
    effect_wrapper_field,
    filter_controller,
    filter_core_types,
    filter_predicates,
    filter_subtypes,
    fixed_count,
    iter_typed_nodes,
    list_field,
    normalised_keyword_name,
    trigger_constraint_n,
    trigger_constraint_tag,
    trigger_def_event,
    unit_repeats,
    waits_for_a_nth_counter,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Iterator

    from mtg_utils._analysis.links import how_often
    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board, Side
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit, ConceptTree

_ARTIFACT, _TOKEN, _PERMANENT = "Artifact", "Token", "Permanent"
_BATTLEFIELD = "Battlefield"
_ANOTHER, _NONTOKEN = "Another", "NonToken"
#: A permanent card's types (CR 110.4a).
_PERMANENTS = frozenset(
    {_ARTIFACT, "Battle", "Creature", "Enchantment", "Land", "Planeswalker"}
)
#: phase's event of a card that changes zones and the zones a mill moves it between;
#: its event of excess damage; its word for a loyalty cost.
_MOVED, _LIBRARY, _GRAVEYARD = "changes_zone", "Library", "Graveyard"
_EXILE = "Exile"
#: The instructions that exile cards off the top of a library.
_EXILES_OFF_THE_TOP = frozenset({"ExileTop", "ExileFromTopUntil"})
_EXCESS, _LOYALTY = "excessdamageall", "Loyalty"
#: ... of damage a permanent deals; of a life gain (CR 119.9), and the keyword that
#: turns the one into the other.
_HIT, _GAINS = "deals_damage", ("life_gained", "lifechanged")
_ATTACK = "attacks"
_LIFELINK, _DOUBLE_STRIKE = "lifelink", "doublestrike"
#: What a filter says of any card in a graveyard: whose it is, and no token.
_OF_A_CARD = frozenset({_ANOTHER, _NONTOKEN, "Owned"})
_SUBTYPE = "Subtype:"
#: How a narrowing says "colorless" (CR 105.2c).
_COLOURLESS = "ColorCount:EQ:0"
#: The creature an amass makes (CR 701.47a).
_ARMY = "Army"
#: The kind a suspected creature is of (CR 701.60c).
_SUSPECTED = "WithKeyword:Menace"
#: The predefined tokens with "Sacrifice this token" in their own rule (CR 111.10).
#: phase's event of counters put on a permanent, and its word for a +1/+1 counter.
_COUNTERS, _PLUS_ONE = "counter_added", "P1P1"
#: ... for the cards a permanent exiled.
_WITH_IT = "CardsExiledBySource"
#: ... for a permanent its own ability has made monstrous, once for good (CR 701.37b).
_MONSTROUS = "monstrous"
#: phase's events a sacrifice of yours brings.
_LEAVES = "leaves"
_GOES = frozenset({"sacrificed", _LEAVES, "dies"})
#: Where a creature that leaves the battlefield goes that does not die.
_ALIVE = frozenset({"exile", "hand", "library"})
#: phase's event of an action a player does, which names the actions as it names the
#: instructions ("whenever you scry or surveil", "whenever you forage"); the two that
#: ask the cards of your graveyard; what several cards of one use bring one each of.
_ACTION, _EVIDENCE, _FORAGE = "playerperformedaction", "CollectEvidence", "Forage"
_EACH_A_CARD = frozenset({"discarded", "drawn"})
#: A permanent connives: its controller draws, then discards (CR 701.50a).
_CONNIVE = "Connive"
#: phase's event of a thing a player does -> the instructions, or the prices, that do
#: it, by their own rule too. No others of phase's hold a draw or a discard that a card
#: with such a trigger brings: to learn is as often to take a Lesson, which is neither
#: (CR 701.48a), and the monarch's draw is the monarch's own ability's (CR 726.2).
_DOES = {
    "collectevidence": frozenset({_EVIDENCE}),
    "discarded": frozenset({"Discard", "DiscardCard", _CONNIVE}),
    "drawn": frozenset({"Draw", _CONNIVE}),
    **dict.fromkeys(_GAINS, frozenset({"GainLife"})),
    "ringtemptsyou": frozenset({"RingTemptsYou"}),
    "scry": frozenset({"Scry"}),
}
_LEVEL_GAINED = "classlevelgained"
#: A trigger's own condition that says its event over again -> that event: the Ring
#: tempts you, and you choose the Ring-bearer (CR 701.54a).
_SAID_AGAIN = {"ChoseRingBearer": "ringtemptsyou"}
_A_CONDITION = "a condition"
#: The instructions that bring a face-down permanent (CR 701.40a, 701.58a, 701.62a).
_FACE_DOWN, _TURNED_DOWN = "FaceDown", frozenset({"Cloak", "Manifest", "ManifestDread"})
#: The predefined tokens with a use of their own that ends them (CR 111.10).
PREDEFINED = frozenset(
    {"Blood", "Clue", "Food", "Gold", "Junk", "Lander", "Map", "Treasure"}
)


class _Given(NamedTuple):
    """One permanent a line of the card gives up: what it is called, whether it is a
    token (``None``: its line does not say), whether it is the card itself."""

    kinds: Collection[str]
    token: bool | None = None
    itself: bool = False


def waits(unit: AbilityUnit) -> tuple[object, ...]:
    """What a trigger waits for that a sacrifice of YOURS brings, an arm each: you, or
    any player, sacrificing it, and one of yours, or anyone's, leaving the battlefield
    or dying (a sacrifice puts it into its owner's graveyard, CR 701.21a); empty for
    any other trigger."""
    trig = cast("Any", unit.node)
    if unit.origin != "trigger" or trigger_def_event(trig) not in _GOES:
        return ()
    if _spares_the_dead(unit):
        return ()  # a sacrifice is a death
    watched = getattr(trig, "valid_card", None)
    arms = (
        tuple(list_field(watched, "filters")) if tag_of(watched) == "Or" else (watched,)
    )
    yours = (
        tag_of(arm) == "Typed" and filter_controller(arm) in ("You", None)
        for arm in arms
    )
    return arms if all(yours) else ()


def puts_on_it(tree: ConceptTree, unit: AbilityUnit) -> tuple[int, ...]:
    """The lines of ``tree`` that put on the card itself the counters the trigger
    ``unit`` waits for (CR 122.6), by index: none for any other trigger, and none that
    waits for counters itself."""
    trig = cast("Any", unit.node)
    if (
        unit.origin != "trigger"
        or trigger_def_event(trig) != _COUNTERS
        or tag_of(getattr(trig, "valid_card", None)) != "SelfRef"
    ):
        return ()
    asked = getattr(getattr(trig, "counter_filter", None), "counter_type", None)
    return tuple(
        index
        for index, one in enumerate(tree.units)
        if not (
            one.origin == "trigger"
            and trigger_def_event(cast("Any", one.node)) == _COUNTERS
        )
        and any(_puts(effect.node, asked) for effect in one.effects)
    )


def _spares_the_dead(unit: AbilityUnit) -> bool:
    """Whether a trigger goes off on a leaving that is no death ("leave the battlefield
    without dying": to any zone but a graveyard, CR 700.4)."""
    spared = getattr(unit.node, "destination_constraint", None)
    return (tag_of(spared), getattr(spared, "data", None)) == ("NotEquals", _GRAVEYARD)


def leaves_alive(tree: ConceptTree, unit: AbilityUnit) -> tuple[int, ...]:
    """The lines of ``tree`` that take a creature of yours off the battlefield to a
    hand, a library or exile, by index, for a trigger ``unit`` that waits for another
    creature of yours to leave it without dying ("Return another target creature you
    control to its owner's hand"): none that may take an opponent's, none that puts it
    into a graveyard, none for any other trigger, and none for one that waits for its
    own card to leave."""
    from mtg_utils._analysis.links.deaths import _moves_to

    watched = getattr(unit.node, "valid_card", None)
    if _awaited(unit) != _LEAVES or not _spares_the_dead(unit):
        return ()
    if filter_controller(watched) != "You" or "Creature" not in filter_core_types(
        watched
    ):
        return ()

    def takes(node: Any) -> bool:  # noqa: ANN401 - an instruction or a price
        moved = getattr(node, "target", None)
        yours = filter_controller(moved) == "You"
        return (
            yours
            and "Creature" in filter_core_types(moved)
            and _moves_to(tree, node, moved, leaves=True) in _ALIVE
        )

    return tuple(
        index
        for index, one in _other_lines(tree, unit)
        if any(takes(effect.node) for effect in one.effects)
        or any(takes(leaf) for c in one.costs for leaf in iter_cost_leaves(c.node))
    )


def does_it(tree: ConceptTree, unit: AbilityUnit) -> tuple[tuple[int, object], ...]:
    """The lines of ``tree`` that have a player do what the trigger ``unit`` waits for
    them to do (:data:`_DOES`), by index, each with the instruction or the price that
    says it: yours for your own event, another player's for an opponent's, any
    player's for "whenever a player" (:func:`_other_lines`); none for the third of a
    turn or a later one."""
    from mtg_utils._analysis.links.boosts import _SECOND
    from mtg_utils._analysis.links.how_often import whose_event

    trig, event = cast("Any", unit.node), _awaited(unit)
    does = _DOES.get(str(event), frozenset())
    if event == _ACTION:
        does = frozenset(list_field(trig, "player_actions"))
    placed = not does and _placed_by(trig, event)
    if not (does or placed) or (trigger_constraint_n(trig) or 0) > _SECOND:
        return ()
    whose = whose_event(trig)
    theirs = whose == "theirs"
    # "if you discard this card" is yours, though it names no player
    anyone = whose == "any" and tag_of(getattr(trig, "valid_card", None)) != "SelfRef"

    def brings(node: object, line: AbilityUnit) -> bool:
        if placed:
            return placed(node)
        # "each opponent discards a card" names its players round the instruction; "and
        # you gain 1 life" behind it is yours all the same
        each = effect_owner_player_scope(line.node, node) in OPPONENT_WRAPPER_ACTORS
        done = anyone or (each or _of_another(node)) == theirs
        return done and tag_of(node) in does

    found: list[tuple[int, object]] = []
    for index, one in _other_lines(tree, unit):
        said = next(
            (
                node
                for node in (
                    *(effect.node for effect in one.effects),
                    *(leaf for c in one.costs for leaf in iter_cost_leaves(c.node)),
                )
                if brings(node, one)
            ),
            None,
        )
        if said is not None:
            found.append((index, said))
    return tuple(found)


def _other_lines(
    tree: ConceptTree, unit: AbilityUnit
) -> Iterator[tuple[int, AbilityUnit]]:
    """The lines of ``tree`` that may bring what the trigger ``unit`` waits for while it
    is there to see it (CR 603.10), by index: no spell's own, none that works from
    another zone alone (cycling, CR 702.29a) and none the card is gone by (as it dies,
    or given up for it), but for the one that brings it back to see itself enter
    (undying, CR 702.93a); none that waits for the event itself or for an Nth counter,
    reached in few games, no other option of the choice ``unit`` sits in."""
    from mtg_utils._analysis.links import choices
    from mtg_utils._analysis.links.answers import _returns_itself

    event, mine = _awaited(unit), choices.option_of(tree, unit)
    there = {id(one) for one in activated_ability_units(tree)}
    for index, one in enumerate(tree.units):
        if _is_trigger(one):
            # a Class's draw as it gains a level comes before the next level's line
            # (its own arrival waits for another entering than a face-down card's)
            waited = _awaited(one)
            same = waited == event and waited != "enters"
            if one is unit or same or waited == _LEVEL_GAINED:
                continue
            if _is_its_end(one) and not (
                _awaits_a_rising(unit) and _returns_itself(one)
            ):
                continue
            zones = list_field(one.node, "trigger_zones")
            if zones and _BATTLEFIELD not in zones:
                continue  # "if this card is in the command zone": it is not there
            if waits_for_a_nth_counter(one):
                continue
        elif id(one) not in there or spends_itself(one.node):
            continue
        other = choices.option_of(tree, one)
        if mine and other and mine.choice == other.choice and mine != other:
            continue  # the card is the one or the other
        yield index, one


def _is_its_end(unit: AbilityUnit) -> bool:
    """Whether a trigger goes off as its own card leaves the battlefield."""
    itself = tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    return itself and _awaited(unit) in _GOES


def _awaited(unit: AbilityUnit) -> str | None:
    """phase's event a trigger waits for, ``None`` for a line that is no trigger."""
    return trigger_def_event(cast("Any", unit.node)) if _is_trigger(unit) else None


def _placed_by(trig: object, event: str | None) -> Callable[[object], bool] | None:
    """What an instruction must be to bring an event of a permanent of yours the
    trigger ``trig`` watches: a card put onto the battlefield face down, counters of
    its kind put on another permanent (:func:`puts_on_it` has the card's own), a card
    of its kind taken out of your graveyard, or any card of your library exiled off its
    top ("one or more cards are put into exile from your library": each time, however
    many, CR 603.2c, and whether or not it is played from there)."""
    if clauses := list_field(trig, "zone_change_clauses"):
        return _out_of_the_yard(clauses)
    watched = getattr(trig, "valid_card", None)
    if event == _MOVED and watched is None:
        exiled = getattr(trig, "destination", None) == _EXILE and _from_a_library(trig)
        return _off_your_top if exiled else None
    if tag_of(watched) not in ("Any", "Typed") or (
        filter_controller(watched) not in ("You", None)
    ):
        return None
    if event == "enters" and _FACE_DOWN in filter_predicates(watched):
        return lambda node: tag_of(node) in _TURNED_DOWN
    if event != _COUNTERS:
        return None
    asked = getattr(getattr(trig, "counter_filter", None), "counter_type", None)

    def puts(node: object) -> bool:
        on_another = tag_of(getattr(node, "target", None)) != "SelfRef"
        kinds = (None, MISSING, getattr(node, "counter_type", None))
        return tag_of(node) == "PutCounter" and on_another and asked in kinds

    return puts


def _off_your_top(node: object) -> bool:
    """Whether an instruction exiles cards off the top of your library."""
    return tag_of(node) in _EXILES_OFF_THE_TOP and not _of_another(node)


def _out_of_the_yard(clauses: Iterable[object]) -> Callable[[object], bool] | None:
    """What brings "whenever a <kind of> card leaves your graveyard": an instruction
    that moves a card of the kind out of it (CR 603.6); ``None`` for any other move."""
    asked = [getattr(clause, "valid_card", None) for clause in clauses]
    if not all(
        getattr(getattr(clause, "origin", None), "data", None) == _GRAVEYARD
        and filter_controller(kind) == "You"
        for clause, kind in zip(clauses, asked, strict=True)
    ):
        return None

    def takes(node: object) -> bool:
        if (tag_of(node), getattr(node, "origin", None)) != ("ChangeZone", _GRAVEYARD):
            return False
        moved = getattr(node, "target", None)
        named = _card_kinds(moved)
        return filter_controller(moved) == "You" and any(
            _card_kinds(kind) <= named for kind in asked
        )

    return takes


def _token_arms(unit: AbilityUnit) -> tuple[object, ...]:
    """The permanents of yours a trigger waits for that a token of yours may be, a
    filter an arm: those that enter, or every token you create (CR 111.2, 701.7a);
    none for any other trigger."""
    from mtg_utils._analysis.links.how_often import whose_event

    trig, event = cast("Any", unit.node), _awaited(unit)
    if event == "tokencreated":
        return () if whose_event(trig) == "theirs" else (_ANYTHING,)
    if event != "enters" or getattr(trig, "origin", None) not in (None, MISSING):
        return ()
    watched = getattr(trig, "valid_card", None)
    arms = list_field(watched, "filters") if tag_of(watched) == "Or" else (watched,)
    return tuple(
        arm
        for arm in arms
        if tag_of(arm) == "Typed" and filter_controller(arm) in ("You", None)
    )


def makes_it(tree: ConceptTree, unit: AbilityUnit) -> tuple[tuple[int, object], ...]:
    """The instructions of ``tree`` that make a token the trigger ``unit`` waits for, by
    their line's index: by what the token IS (a Food is no creature)."""
    arms = _token_arms(unit)
    return tuple(
        (index, effect.node)
        for index, one in (_other_lines(tree, unit) if arms else ())
        for effect in one.effects
        if (named := token_made(tree, effect.node))
        and any(_names(arm, _Given(named, token=True)) for arm in arms)
    )


def token_made(tree: ConceptTree, node: object) -> set[str]:
    """What the token an instruction makes for you is, its colours too; none for any
    other instruction, a populate among them (LOW): it copies a creature token you have,
    and nobody has counted how often you do."""
    tag = tag_of(node)
    if tag == "Investigate":
        return {"Clue", _ARTIFACT}
    if tag_of(getattr(node, "owner", None)) not in (None, "Controller"):
        return set()
    if tag == "Token":
        colours = [f"HasColor:{one}" for one in list_field(node, "colors")]
        return {*map(str, list_field(node, "types")), *(colours or [_COLOURLESS])}
    if tag != "CopyTokenOf":
        return set()
    copied = getattr(node, "target", None)
    if tag_of(copied) == "SelfRef":
        return {*tree.card_types, *tree.card_subtypes}
    return {*filter_core_types(copied), *filter_subtypes(copied)}


def _turned_into(tree: ConceptTree, unit: AbilityUnit) -> Iterator[set[str]]:
    """What each permanent the line turns into a creature then is: the types and
    subtypes it was named by, and the types and colours the line gives it. A group the
    line lays it on without a target ("Vehicles you control become artifact
    creatures") is read here alone, so that no body is counted for it."""
    from mtg_utils._analysis.links.bodies import _yours_and_no_creature, made_into
    from mtg_utils._analysis.links.deaths import instructions

    turned = [(static, on) for _n, static, _l, on in made_into(tree, unit)[0]]
    turned += [
        (static, static.affected)
        for _cnode, node in instructions(unit.effects)
        if tag_of(node) == "GenericEffect" and getattr(node, "target", None) is None
        for static in list_field(node, "static_abilities")
        if _yours_and_no_creature(static.affected)
    ]
    for static, target in turned:
        mods = list_field(static, "modifications")
        cores = {str(mod.core_type) for mod in mods if tag_of(mod) == "AddType"}
        if "Creature" not in cores:
            continue
        subtypes = {str(mod.subtype) for mod in mods if tag_of(mod) == "AddSubtype"}
        colours = {
            f"HasColor:{one}"
            for mod in mods
            if tag_of(mod) in ("SetColor", "AddColor")
            for one in list_field(mod, "colors")
        }
        named = {*filter_core_types(target), *filter_subtypes(target)}
        yield {*named, *cores, *subtypes, *colours}


def brings_its_kind(tree: ConceptTree, kinds: Iterable[str]) -> bool:
    """Whether a line of ``tree``'s card, the other half's too (a prepared spell, a
    back), makes a creature, or a Vehicle, that may be of the creature kind ``kinds``
    names, or turns a permanent into one: a type by the type its line gives it, any
    other kind (its size, a keyword) by any it makes. No count of the average deck's
    creatures holds it: :func:`_its_own_kind` does."""
    made = [*_made(tree), *(one for half in _halves(tree) for one in _turned(half))]
    bodies = [one for one in made if one & {"Creature", "Vehicle", _ARMY}]
    return any(_is_of(one, kinds) for one in bodies)


def makes_its_kind(tree: ConceptTree, kinds: Iterable[str]) -> bool:
    """Whether a line of ``tree``'s card makes a creature token that may be of the kind,
    or turns a creature of yours into it for good: what :func:`_its_own_kind` counts
    (a copy of a creature nobody knows and an Army are none of it)."""
    from mtg_utils._analysis.links.token_counts import turns_into

    tokens = [one for one in _made(tree, known=True) if "Creature" in one]
    return any(_is_of(one, kinds) for one in tokens) or turns_into(tree, tuple(kinds))


def _doors_of(tree: ConceptTree) -> tuple[ConceptTree, ...]:
    """The two doors of a Room (CR 709.5), none of any other card."""
    return _halves(tree) if "Room" in tree.card_subtypes else ()


def _halves(tree: ConceptTree) -> tuple[ConceptTree, ...]:
    """The faces of ``tree``'s card."""
    from mtg_utils._card_ir.trees import trees_for

    return trees_for({"oracle_id": tree.oracle_id}) or (tree,)


def _made(tree: ConceptTree, *, known: bool = False) -> list[set[str]]:
    """What each token the lines of ``tree``'s card make for you is; ``known``: a copy
    of the card itself alone among the copies."""
    return [
        {_ARMY} if tag_of(effect.node) == "Amass" else token_made(half, effect.node)
        for half in _halves(tree)
        for unit in half.units
        for effect in unit.effects
        if not known
        or tag_of(effect.node) != "CopyTokenOf"
        or tag_of(getattr(effect.node, "target", None)) == "SelfRef"
    ]


def _turned(tree: ConceptTree) -> Iterator[set[str]]:
    """What the lines of ``tree`` turn a permanent into (:func:`_turned_into`)."""
    for unit in tree.units:
        yield from _turned_into(tree, unit)


def _is_of(made: set[str], kinds: Iterable[str]) -> bool:
    """Whether what a line makes may be of the kind ``kinds`` names: a type by its own,
    any other kind by any."""
    named = {
        arm.removeprefix(_SUBTYPE)
        for kind in kinds
        if _SUBTYPE in kind
        for arm in kind.removeprefix("Either:").split("|")
    }
    return not named or bool(named & made)


def fights_unread(tree: ConceptTree, kinds: Iterable[str]) -> bool:
    """Whether a line of ``tree``'s card brings a creature of the kind that no number
    says how often it fights: a land that is one until the turn ends, a Vehicle, an
    Army, a creature it suspects, which has menace (CR 701.60c)."""
    if any(kind == _SUSPECTED for kind in kinds) and any(
        tag_of(effect.node) == "Suspect"
        for half in _halves(tree)
        for unit in half.units
        for effect in unit.effects
    ):
        return True
    return brings_its_kind(tree, kinds) and not makes_its_kind(tree, kinds)


def _tokens(card: dict, tree: ConceptTree, unit: AbilityUnit, board: Board) -> float:
    """How often over a game the tokens the card's own lines make set the trigger
    ``unit`` off: once for each (CR 603.2c), or once a use for "one or more": creature
    tokens as the token number counts them, others at their line's uses."""
    from mtg_utils._analysis.links.bodies import links_of, token_makers
    from mtg_utils._analysis.links.impact import body_worth

    found, once = makes_it(tree, unit), _comes_once(unit)
    if not found:
        return 0.0
    counted = {id(node): link for _i, node, link in links_of(tree, token_makers)}
    made: dict[int, list[float]] = {}
    for index, node in found:
        link = counted.get(id(node))
        if link is None:
            many = 1 if once else fixed_count(getattr(node, "count", None)) or 1
            often = many * _uses_of(card, tree, index, unit, board, node)
        else:
            alone = replace(link, count=1) if once else link
            ringed = any(one is unit for one in _behind(tree, index))
            often = body_worth(card, unfed(alone) if ringed else alone, board)
        made.setdefault(index, []).append(often)
    return sum(max(each) if once else sum(each) for each in made.values())


def _feeders(tree: ConceptTree, unit: AbilityUnit) -> set[int]:
    """The lines of ``tree`` that bring what the trigger ``unit`` waits for, by index:
    those :func:`beside` counts at a line's own uses."""
    arms = waits(unit)
    family = _by_a_family(tree, unit)
    return {
        *puts_on_it(tree, unit),
        *leaves_alive(tree, unit),
        *(index for index, _said in does_it(tree, unit)),
        *activates_it(tree, unit),
        *(index for index, _node in makes_it(tree, unit)),
        *(family[1] if family else ()),
        *(
            index
            for index, one in enumerate(tree.units)
            if arms and not _loops(one, unit) and _brings(tree, one, arms)
        ),
    }


def _behind(tree: ConceptTree, index: int) -> list[AbilityUnit]:
    """The lines that feed the one at ``index``, those that feed them, and so on."""
    seen: set[int] = set()
    ahead = _feeders(tree, tree.units[index])
    while ahead - seen:
        one = min(ahead - seen)
        seen.add(one)
        ahead |= _feeders(tree, tree.units[one])
    return [tree.units[i] for i in sorted(seen)]


def _uses_of(
    card: dict,
    tree: ConceptTree,
    index: int,
    unit: AbilityUnit,
    board: Board,
    said: object = None,
) -> float:
    """How often over a game the line at ``index`` is used, or does ``said``, for the
    trigger ``unit`` it feeds: with what feeds it in turn, unless that is ``unit``
    itself; evidence and a forage as often as they can be paid."""
    from mtg_utils._analysis.links.effect_events_impact import unit_use_turns

    ringed = any(one is unit for one in _behind(tree, index))
    if tag_of(said) in (_EVIDENCE, _FORAGE):
        used = unit_use_turns(card, tree.name, index, board, unfed=ringed)
        return _paid(card, tree, tree.units[index], used, said, board)
    used = unit_use_turns(card, tree.name, index, board, said, unfed=ringed)
    return sum(count for _turn, count in used)


def _paid(
    card: dict,
    tree: ConceptTree,
    line: AbilityUnit,
    used: tuple[tuple[int, float], ...],
    said: object,
    board: Board,
) -> float:
    """How often a ``line`` that asks evidence or a forage at the turns it is ``used``
    has it paid: one that asks once, at the chance the graveyard pays on that turn; one
    that asks turn after turn, the first at the chance it can by then, each later one at
    the ladder's ``sometimes``, for a payment empties the yard."""
    from mtg_utils._analysis.links import quick_pass as qp
    from mtg_utils._analysis.links import rare_conditions
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    total = getattr(said, "amount", None)

    def chance(turn: int) -> float:
        if tag_of(said) == _FORAGE:
            return rare_conditions.forage(turn, board)
        return rare_conditions.evidence(cast("int", total), turn)

    if not unit_repeats(line, tree, attacks_again=True):
        return sum(count * chance(turn) for turn, count in used)
    kept = [
        (came, tuple(turns))
        for came, turns in arrival_profiles(printed_value(card), board, stays_as(card))
    ]
    later = sum(w for came, turns in kept for turn, w in turns if turn > came)
    new = sum(w for came, turns in kept for turn, w in turns if turn == came)
    asked = sum(count for _turn, count in used)
    each = min(1.0, asked / later) if later else 0.0
    at_once = min(1.0, max(0.0, asked - later) / new) if new else 0.0
    gave, again = 0.0, qp.step("sometimes")
    for came, turns in kept:
        had = 0.0
        for turn, weight in turns:
            asks = each if turn > came else at_once
            first = asks * max(0.0, chance(turn) - had)
            gave += weight * (first + asks * again * had)
            had += first
    return gave


def unfed[L](link: L) -> L:
    """``link`` at its own uses, what other lines bring of its event left out."""
    event: Any = getattr(link, "rate_event", None)
    if not getattr(event, "fed", False):
        return link
    return replace(cast("Any", link), rate_event=replace(event, fed=False))


def burials(unit: AbilityUnit) -> tuple[object, ...]:
    """The cards a trigger waits for that a mill puts there (CR 701.17a): those put into
    a graveyard from a library or from anywhere, a filter an arm; none for any other
    trigger, and none for the card's own ("when this card is put into ...")."""
    if _awaited(unit) != _MOVED:
        return ()
    ways = list_field(unit.node, "zone_change_clauses") or (unit.node,)
    return tuple(
        watched
        for way in ways
        if getattr(way, "destination", None) == _GRAVEYARD
        and _from_a_library(way)
        and tag_of(watched := getattr(way, "valid_card", None)) != "SelfRef"
    )


def _from_a_library(way: object) -> bool:
    """Whether a way a card moves takes one from a library: it names the library, or no
    zone at all, or every zone but another."""
    origin = getattr(way, "origin", None)
    named = getattr(origin, "data", origin)
    if tag_of(origin) == "NotEquals":
        return named != _LIBRARY
    zones = {named, *list_field(way, "origin_zones")} - {None, MISSING}
    return not zones or _LIBRARY in zones


class _Kind(NamedTuple):
    """An event the number of a family counts where the card's own lines bring it."""

    #: Whether a trigger waits for it.
    asked: Callable[[AbilityUnit], object]
    #: phase's names of the instructions that bring it.
    says: frozenset[str]
    #: How often over a game the lines named (``<face>|<index>``) set the trigger off.
    counts: Callable[[dict, AbilityUnit, Board, frozenset[str]], float]


def _by_a_family(
    tree: ConceptTree, unit: AbilityUnit
) -> tuple[_Kind, list[int]] | None:
    """The kind of event a family counts the trigger ``unit`` waits for, with the lines
    of ``tree`` that bring it, by index; ``None`` where none does. A line that waits
    itself for what ``unit`` brings is left out: each would count the other."""
    kind = next((one for one in _KINDS if one.asked(unit)), None)
    if kind is None:
        return None
    lines = [
        index
        for index, one in _other_lines(tree, unit)
        if _says(one, kind.says) and not _is_brought_by(tree, one, unit)
    ]
    return (kind, lines) if lines else None


def _says(unit: AbilityUnit, tags: frozenset[str]) -> bool:
    """Whether an instruction of ``unit`` is one of ``tags``."""
    return any(tag_of(effect.node) in tags for effect in unit.effects)


def _is_brought_by(tree: ConceptTree, one: AbilityUnit, unit: AbilityUnit) -> bool:
    """Whether the line ``one`` goes off on what ``unit`` does."""
    if not _is_trigger(one):
        return False
    lines = [*puts_on_it(tree, one), *(index for index, _said in does_it(tree, one))]
    return any(tree.units[index] is unit for index in lines) or any(
        kind.asked(one) and _says(unit, kind.says) for kind in _KINDS
    )


def _milled(
    card: dict, unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The card's own mills: once for each card the trigger names, or once a mill that
    brings one or more of them ("one or more creature cards")."""
    from mtg_utils._analysis.links import mill, mill_impact

    gave = 0.0
    for asked in burials(unit):
        of = functools.partial(
            _firings, share=_off_a_library(asked), once=_comes_once(unit)
        )
        whose = {"You": "yours", "Opponent": "theirs"}
        side = whose.get(filter_controller(asked) or "", "")
        gave += sum(
            mill_impact.over_a_game(card, link, board, of)
            * mill_impact.libraries(link, board, side)
            for link in mill.card_mill_links(card)
            if link.unit in lines
        )
    return gave


def _firings(cards: float, *, share: float, once: bool) -> float:
    """How often so many cards off a library set off a trigger that names a ``share`` of
    them."""
    return 1 - (1 - share) ** cards if once else cards * share


def _off_a_library(asked: object) -> float:
    """How often a card off a library is one the filter ``asked`` names: its types'
    share of a deck; 0 for a narrowing nobody counts there."""
    from mtg_utils._analysis.links.card_kinds import off_the_top

    if tag_of(asked) != "Typed":
        return float(asked is None)
    if filter_subtypes(asked) or set(filter_predicates(asked)) - _OF_A_CARD:
        return 0.0
    types = set(filter_core_types(asked)) - {"Card"}
    if _PERMANENT in types:
        types = (types - {_PERMANENT}) or _PERMANENTS
    return off_the_top(tuple(sorted(types))) if types else 1.0


def _awaits_excess(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for a creature of an opponent's being dealt excess damage
    outside combat, or by anything (CR 120.10)."""
    trig = cast("Any", unit.node)
    watched = getattr(trig, "valid_card", None)
    return (
        _awaited(unit) == _EXCESS
        and "Creature" in filter_core_types(watched)
        and filter_controller(watched) in ("Opponent", None)
    )


def _dealt_past_death(
    card: dict, _unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The card's own damage of a printed amount to one creature: as often as it kills
    one, and that one's toughness is less than the damage (CR 120.4a)."""
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.impact import _side_value

    return sum(
        _side_value(card, link, board, "theirs", blinks=False)
        * board.killable(link.amount - 1)
        / board.killable(link.amount)
        for link in card_leave_links(card)
        if link.ability in lines
        and link.route == "damage"
        and link.reach == "one"
        and link.amount
    )


def _awaits_a_return(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for an opponent to gain control of a permanent of
    yours."""
    trig = cast("Any", unit.node)
    mode = getattr(trig, "mode", None)
    changes = getattr(mode, "key", None) == "ChangesController"
    gives = getattr(getattr(mode, "inner", None), "inner", None) == "Loses"
    gains = filter_controller(getattr(trig, "valid_target", None))
    itself = tag_of(getattr(trig, "valid_card", None)) == "SelfRef"
    return changes and gives and gains == "Opponent" and not itself


def _given_back(
    card: dict, _unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The creatures the card's own lines take until end of turn: their controller gains
    control of each again as the turn ends (CR 514.2, 514.3a)."""
    from mtg_utils._analysis.links import takes, takes_impact

    return sum(
        takes_impact.link_taken(card, link, board).events
        for link in takes.card_take_links(card)
        if link.unit in lines and link.lasts == takes.ONE_TURN
    )


def _awaits_anothers_card(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for you, or any player, to cast a spell its caster does
    not own (CR 108.3)."""
    from mtg_utils._analysis.links.how_often import whose_event
    from mtg_utils._analysis.links.waits import _spells_owner

    trig = cast("Any", unit.node)
    owner = _spells_owner(getattr(trig, "valid_card", None))
    cast_it = _awaited(unit) == "cast_spell"
    return cast_it and owner == "Opponent" and whose_event(trig) != "theirs"


def _cast_from_theirs(
    card: dict, _unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The cards of an opponent's the card's own lines let you cast."""
    return _casts(card, board, lambda one: one.unit in lines and _is_theirs(one))


def _is_theirs(link: Any) -> bool:  # noqa: ANN401 - a card-draw link
    """Whether a card a line lets you play is another player's."""
    return link.source not in ("", "yours")


def _awaits_a_cast_from_elsewhere(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for you, or any player, to cast a spell from anywhere but
    a hand, or from exile (CR 601.2a)."""
    from mtg_utils._analysis.links.how_often import whose_event

    trig = cast("Any", unit.node)
    zone = getattr(trig, "spell_cast_origin", None)
    named = getattr(zone, "data", None)
    elsewhere = (tag_of(zone), named) in (("NotEquals", "Hand"), ("Equals", _EXILE))
    return (
        elsewhere and _awaited(unit) == "cast_spell" and whose_event(trig) != "theirs"
    )


def _cast_from_elsewhere(
    card: dict, _unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The spells the card's own lines let you cast from another zone than a hand, the
    creatures of yours they exile for you to cast again among them."""
    let = _casts(card, board, lambda one: one.unit in lines and one.from_zone != "Hand")
    return let + _cast_again(card, board, lines)


def awaits_an_entry_from_exile(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for a permanent that enters and asks that it came from
    exile or was cast from there: the condition says which entries are its event."""
    cond = getattr(unit.node, "condition", None)
    arms = cast("tuple[Any, ...]", list_field(cond, "conditions"))
    asked = {
        (tag_of(arm), str(getattr(arm, "zone", getattr(arm, "origin", ""))))
        for arm in arms
    }
    return _awaited(unit) == "enters" and asked == {
        ("ZoneChangeObjectMatchesFilter", _EXILE),
        ("WasCast", _EXILE),
    }


def _entered_from_exile(
    card: dict, _unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The creatures the card's own lines exile with leave for their owner to play them
    again and that come back (:func:`_cast_again`), on the side it takes more of: for
    each target its use may have ("exile up to X target creatures")."""
    from mtg_utils._analysis.links import how_many
    from mtg_utils._analysis.links.impact import cast_turns, printed_value, stays_as

    back = max(
        _cast_again(card, board, lines),
        _cast_again(card, board, lines, theirs=True),
    )
    casts = cast_turns(printed_value(card), board, stays_as(card))
    targets = 1.0
    for tree in trees_for(dict(card)):
        for index, one in enumerate(tree.units):
            if f"{tree.name}|{index}" not in lines:
                continue
            multi = [
                effect_wrapper_field(one.node, effect.node, "multi_target")
                for effect in one.effects
            ]
            most = next((m for m in multi if m is not None), None)
            key = how_many.bound_key(getattr(most, "max", None), (), one)
            if key == how_many.X:
                paid = math.fsum(
                    share * n * p
                    for turn, share in casts
                    for n, p in how_many.x_of_the_cost(card, board, turn)
                )
                targets = paid / math.fsum(share for _turn, share in casts)
    return back * max(1.0, targets)


def _cast_again(
    card: dict, board: Board, lines: frozenset[str], *, theirs: bool = False
) -> float:
    """The creatures of yours (``theirs``: an opponent's) the card's own lines exile
    with leave for their owner to cast them ("airbend any number of other target nonland
    permanents you control": CR 701.65a), as the removal number counts them aimed at
    your own, less those counted never to come back (``impact.bounce_away_input``). A
    permanent that is no creature is left out: nobody counted how often its owner pays
    for it again (stated; the figure errs low)."""
    from mtg_utils._analysis.links import impact as im
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.impact import _side_value

    away = im.bounce_away_input()
    casts = im.cast_turns(im.printed_value(card), board, im.stays_as(card))
    got = 0.0
    for link in card_leave_links(card, None if theirs else "you"):
        if not link.recast or link.ability not in lines:
            continue
        bands = away["away"]["recast" if link.recast_paid else "hand"]
        back = math.fsum(
            share * (1 - min(bands[sum(turn > n for n in away["last_turn_of_band"])]))
            for turn, share in casts
        )
        side: Side = "theirs" if theirs else "yours"
        took = _side_value(card, link, board, side, blinks=True)
        got += took * back / math.fsum(share for _turn, share in casts)
    return got


def _casts(card: dict, board: Board, admits: Callable[[Any], bool]) -> float:
    """The cards the card's own lines let you play that are cast, as the card-draw
    number counts them: a land among them is played, never cast (CR 305.1)."""
    from mtg_utils._analysis.links.card_kinds import LAND, off_the_top
    from mtg_utils._analysis.links.draw_impact import draw_impact

    def played(mode: str) -> float:
        return draw_impact(
            card,
            board,
            accepts=lambda link: (
                link.route == "play" and link.play_mode == mode and admits(link)
            ),
        )[0]

    return played("cast") + played("play") * (1 - off_the_top((LAND,)))


def _awaits_a_leaving(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for a card of yours, any or of some types, to leave your
    graveyard, wherever it goes."""
    trig = cast("Any", unit.node)
    watched = getattr(trig, "valid_card", None)
    return (
        trigger_def_event(trig) == _MOVED
        and getattr(trig, "origin", None) == _GRAVEYARD
        and getattr(trig, "destination", None) in (None, MISSING)
        and "Owned" in (kinds := _card_kinds(watched))
        and kinds - {"Owned"} <= _PERMANENTS
    )


def _of_those_asked(link: object, unit: AbilityUnit) -> float:
    """How often a card the draw ``link`` takes out of your graveyard is one the trigger
    ``unit`` waits for: always where it waits for any; one picked from among cards
    milled just before, as often as one of those is there, for a player who can take a
    card that sets the line off does; else the asked types' share of what may be
    taken."""
    from mtg_utils._analysis.links.card_kinds import off_the_top

    one = cast("Any", link)
    asked = _card_kinds(getattr(unit.node, "valid_card", None)) - {"Owned"}
    if not asked:
        return 1.0
    named = {
        kind.capitalize()
        for ask in (one.takes[0] if one.takes else ())
        for kind in ask.removeprefix("types:").split("|")
    } & _PERMANENTS
    fits = off_the_top(tuple(sorted(asked & named if named else asked)))
    of = off_the_top(tuple(sorted(named))) if named else 1.0
    looked = one.milled or 1
    return (1 - (1 - fits) ** looked) / (1 - (1 - of) ** looked) if of else 0.0


def _taken_from_yours(
    card: dict, unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The cards of your graveyard the card's own lines let you play, one milled just
    before among them ("Mill a card. You may play that card this turn"), and those they
    put into your hand, as the card-draw number counts them."""
    from mtg_utils._analysis.links.draw_impact import draw_impact
    from mtg_utils._analysis.links.draws import card_draw_links

    mills = frozenset(
        f"{tree.name}|{index}"
        for tree in trees_for(dict(card))
        for index, one in enumerate(tree.units)
        if _says(one, frozenset({"Mill"}))
    )
    leaves = {
        link: _of_those_asked(link, unit)
        for link in card_draw_links(card)
        if link.unit in lines
        and link.source in ("", "yours")
        and (
            (link.route == "play" and link.unit in mills)
            or (link.route in ("play", "to_hand") and link.from_zone == _GRAVEYARD)
        )
    }
    return sum(
        share
        * draw_impact(
            card, board, accepts=lambda link, of=share: leaves.get(link) == of
        )[0]
        for share in set(leaves.values())
    )


def _awaits_a_rising(unit: AbilityUnit) -> bool:
    """Whether a trigger waits for a permanent to enter from a graveyard."""
    trig = cast("Any", unit.node)
    return (
        trigger_def_event(trig) == "enters"
        and getattr(trig, "origin", None) == "Graveyard"
    )


def _risen(
    card: dict, _unit: AbilityUnit, board: Board, lines: frozenset[str]
) -> float:
    """The creatures the card's own lines put onto the battlefield from your graveyard,
    itself among them (undying), as the arrivals number counts them."""
    from mtg_utils._analysis.links import arrivals_impact, enters

    return sum(
        arrivals_impact.link_arrivals(link, card, board).events.yours_creature
        for link in enters.card_enter_links(card)
        if link.unit in lines and link.from_zone == "graveyard"
    )


#: The kinds of event another family's number counts, in the order they are asked.
_KINDS = (
    _Kind(burials, frozenset({"Dig", "ManifestDread", "Mill"}), _milled),
    _Kind(_awaits_excess, frozenset({"DealDamage"}), _dealt_past_death),
    _Kind(_awaits_a_return, frozenset({"GainControl"}), _given_back),
    _Kind(
        _awaits_anothers_card,
        frozenset({"CastFromZone", "GrantCastingPermission"}),
        _cast_from_theirs,
    ),
    _Kind(
        _awaits_a_cast_from_elsewhere,
        frozenset({"CastFromZone", "GrantCastingPermission"}),
        _cast_from_elsewhere,
    ),
    _Kind(
        awaits_an_entry_from_exile,
        frozenset({"GrantCastingPermission"}),
        _entered_from_exile,
    ),
    _Kind(_awaits_a_rising, frozenset({"ChangeZone"}), _risen),
    _Kind(
        _awaits_a_leaving,
        frozenset({"CastFromZone", "ChangeZone", "GrantCastingPermission"}),
        _taken_from_yours,
    ),
)


def _ability_asked(unit: AbilityUnit) -> str:
    """The kind of ability a trigger waits for you to activate (outlast, exhaust, a
    loyalty ability), ``""`` for any other trigger."""
    from mtg_utils._analysis.links.how_often import whose_event

    trig = cast("Any", unit.node)
    if not _is_trigger(unit) or whose_event(trig) == "theirs":
        return ""
    mode = getattr(trig, "mode", None)
    if mode == "LoyaltyAbilityActivated":
        # "a loyalty ability of a Chandra planeswalker" is another card's
        return "" if getattr(trig, "valid_card", None) else _LOYALTY
    keyed = getattr(mode, "key", None) == "KeywordAbilityActivated"
    return str(tag_of(getattr(mode, "inner", None)) or "") if keyed else ""


def activates_it(tree: ConceptTree, unit: AbilityUnit) -> tuple[int, ...]:
    """The abilities of ``tree`` of the kind the trigger ``unit`` waits for you to
    activate, by index (CR 602.2, 603.2)."""
    asked = _ability_asked(unit)
    return tuple(
        index
        for index, one in (_other_lines(tree, unit) if asked else ())
        if (_is_loyalty(one) if asked == _LOYALTY else _tagged(one) == asked)
    )


def alone(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether nothing but the card's own lines brings what the trigger ``unit`` waits
    for: "whenever you activate this creature's outlast ability", and a planeswalker's
    loyalty abilities (LOW: another planeswalker of yours beside it)."""
    itself = tag_of(getattr(unit.node, "valid_card", None)) == "SelfRef"
    asked = itself or _ability_asked(unit) == _LOYALTY
    return asked and bool(activates_it(tree, unit))


def _tagged(unit: AbilityUnit) -> str | None:
    """The keyword an activated ability stands for (CR 702.107a, 702.177a)."""
    return tag_of(getattr(unit.node, "ability_tag", None))


def _is_loyalty(unit: AbilityUnit) -> bool:
    """Whether an ability's cost adds or removes loyalty counters (CR 606.2)."""
    return any(
        tag_of(leaf) == _LOYALTY
        for c in unit.costs
        for leaf in iter_cost_leaves(c.node)
    )


def _comes_once(unit: AbilityUnit) -> bool:
    """Whether several of its event at one time set the trigger ``unit`` off once ("one
    or more", or once a turn: CR 603.2c)."""
    trig = cast("Any", unit.node)
    return bool(
        getattr(trig, "batched", False) or trigger_constraint_tag(trig) is not None
    )


def _each_time(unit: AbilityUnit, said: object, board: Board) -> float:
    """How many of the event the trigger ``unit`` waits for one use of ``said`` brings:
    each card of several where it goes off for each, a card of a kind ("whenever you
    discard a creature card") at the one condition value unless ``said`` names it."""
    trig = cast("Any", unit.node)
    if _placed_by(trig, trigger_def_event(trig)):
        return 1
    apart = _awaited(unit) in _EACH_A_CARD and not _comes_once(unit)
    many = (fixed_count(getattr(said, "count", None)) or 1) if apart else 1
    asked = _card_kinds(getattr(trig, "valid_card", None))
    named = not asked or asked == _card_kinds(getattr(said, "filter", None))
    return many * (1 if named else board.conditional)


def _over(unit: AbilityUnit, line: AbilityUnit, said: object) -> int:
    """How many times over one use of ``line`` does ``said`` ("manifest dread twice"):
    each sets the trigger ``unit`` off, but one that goes off once for them all; an X or
    a count of times reads as one (LOW)."""
    from mtg_utils._analysis.links.draws import repeated_amount

    amount, kind, _counts = repeated_amount(line.node, said, 1, "fixed", "")
    return amount if amount and kind == "fixed" and not _comes_once(unit) else 1


def _card_kinds(watched: object) -> set[str]:
    """What a filter asks of a card beside being one: its types, its narrowings."""
    if tag_of(watched) == "Or":
        arms = list_field(watched, "filters")
        return {kind for arm in arms for kind in _card_kinds(arm)}
    if tag_of(watched) != "Typed":
        return set()
    types = {t for t in filter_core_types(watched) if t not in (_PERMANENT, "Card")}
    subtypes, asked = filter_subtypes(watched), filter_predicates(watched)
    return {*types, *subtypes, *(a for a in asked if a != _ANOTHER)}


def _by_its_other_door(card: dict, unit: AbilityUnit) -> float:
    """How often over a game the lines of the Room's other door (``faces.OtherDoor``)
    bring what the trigger ``unit`` of an open one waits for: Cadaver Lab takes a card
    out of the graveyard as it opens, and Defiled Crypt sees it leave."""
    from mtg_utils._analysis.links import gates

    other = card.get(gates.OTHER_DOOR)
    if other is None:
        return 0.0
    tree = trees_for(other.card)[0]
    if (family := _by_a_family(tree, unit)) is None:
        return 0.0
    kind, lines = family
    named = frozenset(f"{tree.name}|{index}" for index in lines)
    return other.after * kind.counts(other.card, unit, other.board, named)


def may_be(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a line of ``tree`` may bring what the trigger ``unit`` waits for
    (:func:`beside` reads how often)."""
    return bool(
        waits(unit)
        or puts_on_it(tree, unit)
        or leaves_alive(tree, unit)
        or does_it(tree, unit)
        or activates_it(tree, unit)
        or makes_it(tree, unit)
        or fights_itself(tree, unit)
        or dies_itself(tree, unit)
        or its_bearer_dies(tree, unit)
        or _asks_its_own_kind(tree, unit)
        or drinks(tree, unit)
        or draws_blood(tree, unit)
        or _by_a_family(tree, unit)
        or any(_by_a_family(door, unit) for door in _doors_of(tree))
    )


def _is_trigger(unit: AbilityUnit) -> bool:
    return unit.origin == "trigger"


def _of_another(node: object) -> bool:
    """Whether what ``node`` says is another player's, or any player's, to do."""
    if tag_of(node) == _CONNIVE:
        # the draw is its permanent's controller's
        return filter_controller(getattr(node, "target", None)) == "Opponent"
    who = [
        tag_of(getattr(node, name, None))
        for name in ("target", "valid_target", "player")
    ]
    return any(w not in (None, "Controller", "SelfRef") for w in who)


def _puts(node: object, asked: object) -> bool:
    """Whether an instruction puts counters of the kind ``asked`` on the card itself."""
    from mtg_utils._analysis.links.boosts import SELF_COUNTER_ACTIONS

    if tag_of(node) in SELF_COUNTER_ACTIONS:
        return not isinstance(asked, str) or asked == _PLUS_ONE
    on_it = tag_of(getattr(node, "target", None)) == "SelfRef"
    put = on_it and tag_of(node) == "PutCounter"
    return put and asked in (None, MISSING, getattr(node, "counter_type", None))


#: An arm that names every permanent.
_ANYTHING = object()


def _names(arm: object, given: _Given) -> bool:
    """Whether ``arm`` of what a trigger watches names what is ``given`` up, or made (a
    colour, or none, by what its line says: :func:`token_made`)."""
    from mtg_utils._analysis.links.deaths import _COLOUR_KINDS, _narrowing

    asked = set(filter_predicates(arm))
    more = asked - {_ANOTHER, _TOKEN, _NONTOKEN}
    colours = {t for t in _narrowing(arm) if t.partition(":")[0] in _COLOUR_KINDS}
    if more <= _COLOUR_KINDS and colours <= set(given.kinds):
        more = set()
    if (given.itself and _ANOTHER in asked) or more:
        return False
    if (_TOKEN in asked and not given.token) or (_NONTOKEN in asked and given.token):
        return False
    if subtypes := set(filter_subtypes(arm)):
        return bool(subtypes & set(given.kinds))
    types = {t for t in filter_core_types(arm) if t not in (_PERMANENT, "Card")}
    return not types or bool(types & set(given.kinds))


def names_itself(card: dict, filt: object) -> bool:
    """Whether what ``filt`` names of yours is ``card`` itself too ("Each land and Ally
    you control" on an Ally), by its own types."""
    arms = list_field(filt, "filters") if tag_of(filt) == "Or" else (filt,)
    own = _Given(_type_words(card), itself=True)
    return any(filter_controller(arm) == "You" and _names(arm, own) for arm in arms)


def _type_words(card: dict) -> list[str]:
    """The types and subtypes on a card's type line."""
    return str(card.get("type_line") or "").replace("—", " ").split()


def spends_itself(ability: object) -> bool:
    """Whether an ability's cost sacrifices the permanent it is on."""
    return any(
        tag_of(leaf) == "Sacrifice"
        and tag_of(getattr(leaf, "target", None)) == "SelfRef"
        for leaf in iter_cost_leaves(getattr(ability, "cost", None))
    )


def _brings(
    tree: ConceptTree, unit: AbilityUnit, arms: tuple[object, ...]
) -> tuple[tuple[Collection[str], int], ...]:
    """The tokens ``arms`` name that one use of ``unit`` makes for you, each with an
    ability that sacrifices it: what they are called and how many."""
    made = []
    for effect in unit.effects:
        node = effect.node
        if tag_of(node) not in ("Investigate", "Token"):
            continue
        named = token_made(tree, node)
        grants = (
            getattr(mod, "definition", None)
            for static in list_field(node, "static_abilities")
            for mod in list_field(static, "modifications")
        )
        own = bool(named) and (named & PREDEFINED or any(map(spends_itself, grants)))
        if own and any(_names(arm, _Given(named, token=True)) for arm in arms):
            made.append((named, fixed_count(getattr(node, "count", None)) or 1))
    return tuple(made)


def _named_share(link: DeathLink, card: dict, arms: tuple[object, ...]) -> float:
    """How much of what a payment gives up ``arms`` name: a price one of several types
    pays, the share of those types."""
    token = True if _TOKEN in link.narrowed else None
    subtypes = [t.removeprefix(_SUBTYPE) for t in link.narrowed if _SUBTYPE in t]
    if link.whose == "self":
        gives = [_Given(_type_words(card), itself=True)]
    else:
        gives = [_Given((one, *subtypes), token) for one in link.types]
    named = [any(_names(arm, given) for arm in arms) for given in gives]
    return sum(named) / len(named) if named else 0.0


def gives_its_own(card: dict) -> bool:
    """Whether lines of ``card`` give permanents of yours up, or make tokens that give
    themselves up, once it is there: "if you've sacrificed an artifact this turn" is
    then no more the average deck's count alone."""
    from mtg_utils._analysis.links.deaths import card_leave_links

    spent = any(
        link.verb == "Sacrifice"
        and link.whose in ("yours", "self")
        and link.delivery != "spell"
        for link in card_leave_links(card)
    )
    anything = (_ANYTHING,)
    return spent or any(
        _brings(tree, unit, anything)
        for tree in trees_for(dict(card))
        for unit in tree.units
    )


def _waits_too(delivery: str) -> bool:
    """Whether a line goes off at such an event itself: it feeds none."""
    origin, _, event = delivery.partition(":")
    return origin == "triggered" and event.partition(":")[0] in _GOES


def feeds_a_line(card: dict, unit: str) -> bool:
    """Whether what the payment of the line ``unit`` gives up sets off another trigger
    of the card's own ("Whenever another nontoken creature dies, draw a card"), which
    its uses are counted into (:func:`_own_payments`)."""
    from mtg_utils._analysis.links import families, paid
    from mtg_utils._analysis.links.deaths import card_leave_links

    of = families.by_name("leave").unit
    given = [
        link
        for link in card_leave_links(card)
        if paid.is_payment(link) and of(link) == unit
    ]
    return any(
        _named_share(link, card, arms)
        for link in given
        for tree in trees_for(card)
        for line in tree.units
        if (arms := waits(line))
    )


def _paid_otherwise(tree: ConceptTree, line: str) -> bool:
    """Whether the cost of the line ``line`` names offers another way to pay it (forage:
    three cards out of the graveyard, or a Food), so a use may give up nothing."""
    index = line.rpartition("|")[2]
    if not index.isdigit():  # several abilities' key (a tap): no one cost to ask
        return False
    cost = getattr(tree.units[int(index)].node, "cost", None)
    return any(tag_of(node) == "OneOf" for node in iter_typed_nodes(cost))


def logged_feeds(card: dict, tree: ConceptTree, unit: AbilityUnit) -> float:
    """How often a game the LOG counts the card's other lines at bringing the event the
    trigger ``unit`` waits for, among the copies its own count stands on: each payment
    that gives up what it names, each use of a line that does it. Nothing is added by a
    line that may be paid otherwise, to a trigger with a condition of its own, by a
    line nobody counted, by an offer whose takes nobody counted, or by a card of a kind
    its line does not name; a trigger that goes off once a turn is asked nothing."""
    from mtg_utils._analysis.links import families, own_counts, paid
    from mtg_utils._analysis.links.deaths import card_leave_links

    if trigger_constraint_tag(cast("Any", unit.node)) is not None:
        return 0.0
    # a condition of its own: not every one of them sets it off
    if getattr(unit.node, "condition", None) is not None:
        return 0.0

    def logged(line: str, *, offered: bool = False) -> float:
        counted = own_counts.use(card, line)
        if counted is None or counted.mark == own_counts.SILENT:
            return 0.0
        if offered and counted.accepted is None:
            return 0.0
        return sum(counted.uses) * counted.taken

    asked = _card_kinds(getattr(unit.node, "valid_card", None))
    gave = sum(
        logged(
            f"{tree.name}|{index}",
            offered=effect_owner_optional(tree.units[index].node, said),
        )
        for index, said in does_it(tree, unit)
        if not asked or asked == _card_kinds(getattr(said, "filter", None))
    )
    if not (arms := waits(unit)):
        return gave
    of = families.by_name("leave").unit
    given = {
        of(link): _named_share(link, card, arms)
        for link in card_leave_links(card)
        if paid.is_payment(link)
        and link.verb == "Sacrifice"
        and link.whose == "yours"
        and link.delivery != "spell"
        and not _waits_too(link.delivery)
        and not _paid_otherwise(tree, link.ability)
    }
    return gave + sum(share * logged(line) for line, share in given.items() if share)


def _own_payments(card: dict, arms: tuple[object, ...], board: Board) -> float:
    """How many permanents ``arms`` name the card's own lines give up over a game."""
    from mtg_utils._analysis.links import gates, paid
    from mtg_utils._analysis.links.deaths import card_leave_links
    from mtg_utils._analysis.links.impact import printed_value, stays_as, uses

    gave = 0.0
    seen: set[str] = set()
    for link in card_leave_links(card):
        if link.verb != "Sacrifice" or link.whose not in ("yours", "self"):
            continue
        # a price of the card's own cast is paid before it is there to see it
        if link.delivery == "spell" or _waits_too(link.delivery):
            continue
        share = _named_share(link, card, arms)
        if not share or link.ability in seen:
            continue
        seen.add(link.ability)
        used = uses(link, printed_value(card), board, "yours", stays_as(card))
        # the counted share of what gates it (a Class's level), else the one value
        held = gates.share(link, card, board)
        chance = held if held is not None else board.conditional
        chance = chance if link.conditional else 1.0
        if paid.is_payment(link):
            buys = paid.bought(card, link, board)
            used = used if buys.uses is None else min(used, buys.uses)
            chance *= buys.chance
        gave += used * chance * share * max(link.amount or 1, paid.price(link))
    return gave


def hits_itself(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the card's own body is one of the creatures a trigger names where it
    waits for a hit by a kind of creature ("whenever a Dragon you control deals combat
    damage to a player" on a Dragon). Where it names every creature of yours the count
    has the card's own hits already."""
    from mtg_utils._analysis.links.boosts import _watch_narrowed
    from mtg_utils._analysis.links.deaths import card_meets_narrowing
    from mtg_utils._analysis.links.how_often import hits_a_player

    trig, kinds = cast("Any", unit.node), _watch_narrowed(unit)
    if not (kinds and _awaited(unit) == _HIT and hits_a_player(trig)):
        return False
    source = getattr(trig, "valid_source", None)
    return (
        tree.is_type("Creature")
        and set(filter_core_types(source)) <= {*tree.card_types, _PERMANENT}
        and _ANOTHER not in filter_predicates(source)
        and bool(card_meets_narrowing(tree, kinds, None, types=True))
    )


def _of_the_kind(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether what a trigger watches names the card itself: by "this creature or
    another", or as one of the kind ("a Goblin you control" on a Goblin)."""
    from mtg_utils._analysis.links.boosts import _watched_by
    from mtg_utils._analysis.links.deaths import card_meets_narrowing

    watched = _watched_by(unit)
    if any(tag_of(arm) == "SelfRef" for arm in list_field(watched, "filters")):
        return True
    kinds = _asked_kinds(unit)
    return (
        bool(kinds)
        and tree.is_type("Creature")
        and _ANOTHER not in filter_predicates(watched)
        and card_meets_narrowing(tree, kinds, None, types=True) is True
    )


def _asked_kinds(unit: AbilityUnit) -> tuple[str, ...]:
    """What the trigger asks of the creatures beside its own card."""
    from mtg_utils._analysis.links.boosts import kinds_watched

    return kinds_watched(unit)


def fights_itself(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the card's own body is one of the creatures a trigger names where it
    waits for an attack of a counted kind of creature ("whenever you attack with one or
    more Lizards" on a Lizard), or a hit by one (:func:`hits_itself`)."""
    if _awaited(unit) != _ATTACK:
        return hits_itself(tree, unit)
    return _of_the_kind(tree, unit) and bool(_counted_kind(tree, unit))


def _counted_kind(tree: ConceptTree, unit: AbilityUnit) -> str:
    """The counted kind of creature a trigger's event is asked of, else ``""``."""
    from mtg_utils._analysis.links.boosts import _event_facts

    return _event_facts(tree, unit)["event_of"] if _is_trigger(unit) else ""


def dies_itself(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a trigger waits for the card's own death and another's of a counted kind
    ("whenever this creature or another Zombie dies"): the kind's share is the others',
    its own comes once a copy (G764's two parts, G781 (1))."""
    return (
        _awaited(unit) == "dies"
        and _of_the_kind(tree, unit)
        and bool(_counted_kind(tree, unit))
    )


def its_bearer_dies(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether an Aura's trigger waits for the death of the creature it is on and of
    another of a counted kind ("enchanted creature or another modified creature you
    control dies"): the kind's share is the others', its own creature's comes whole."""
    from mtg_utils._analysis.links.boosts import _watched_by

    arms = list_field(_watched_by(unit), "filters")
    return (
        _awaited(unit) == "dies"
        and "Aura" in tree.card_subtypes
        and any(tag_of(arm) == "AttachedTo" for arm in arms)
        and bool(_counted_kind(tree, unit))
    )


def _bearer_dying(card: dict, board: Board) -> float:
    """How often over a game the creature an Aura is on dies: as often as one that came
    as the Aura did leaves (``how_often.ITS_CREATURE_LEAVES``), at the share of your
    creatures' leavings that are deaths."""
    from mtg_utils._analysis.links import how_often
    from mtg_utils._analysis.links.impact import leave_turns, printed_value

    return sum(
        gone * how_often.deaths_among_leavings(board, turn)
        for turn, gone in leave_turns(printed_value(card), board, "creature")
    )


def _own_death(
    dies: float, card: dict, tree: ConceptTree, unit: AbilityUnit, board: Board
) -> float:
    """``dies``, how often over a game the card itself dies, as the token count reads
    "when this creature dies" (or the creature it is on), on the turns the trigger asks
    (:func:`_half`), less the kind's share of it: the row counts it among your
    creatures' deaths."""
    from mtg_utils._analysis.links import how_often

    event = how_often.event_of(tree, unit)
    turns = _weights(card, board)
    if event is None or not turns:
        return dies
    counted = sum(
        w * _half(event, t, board) * (1 - how_often.narrow_share(event, t, board))
        for t, w in turns.items()
    )
    return dies * counted / sum(turns.values())


def _half(event: how_often.Event, turn: int, board: Board) -> float:
    """The share of a round's events that fall on the players' turns ``event`` asks: on
    your own ("during your turn"), on the others', else all."""
    from mtg_utils._analysis.links import how_often

    if not (event.own or event.after):
        return 1.0
    yours, theirs = how_often.sides(event.row, board, turn)
    asked = yours if event.own else theirs
    return asked / (yours + theirs) if yours + theirs else 1.0


def _weights(card: dict, board: Board) -> dict[int, float]:
    """How often the card is out on each own turn."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as, turn_weights

    held: dict[int, float] = {}
    for turn, weight in turn_weights(printed_value(card), board, stays_as(card)):
        held[round(turn)] = held.get(round(turn), 0.0) + weight
    return held


#: What the card's own creatures of a kind do for a trigger, by the event it waits for,
#: as :meth:`Board.combat_rate` names it (a death it does not hold).
_OF_ITS_OWN = {_ATTACK: "attacks", _HIT: "damage_player", "dies": "dies"}


def _asks_its_own_kind(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether a trigger waits for a counted kind of creature to attack, hit a player or
    die that the card's own lines make, or turn a creature into."""
    if _awaited(unit) not in _OF_ITS_OWN or not _counted_kind(tree, unit):
        return False
    return makes_its_kind(tree, _asked_kinds(unit))


def _its_own_kind(
    card: dict, tree: ConceptTree, unit: AbilityUnit, board: Board
) -> float:
    """How often over a game the creature tokens of the kind the trigger ``unit`` waits
    for that the card's own lines have made (``token_counts.own_tokens``), and the
    creatures they turned into it, set it off (G781 (3)): as many as are there on each
    own turn, each attacking or hitting as a creature of yours does from the turn after
    it is made (CR 302.6; LOW for haste), or dying as a made token leaves, at the share
    of your creatures' leavings that are deaths. "One or more" goes off once for them
    all, on the turns nothing else brings it."""
    from mtg_utils._analysis.links import how_often
    from mtg_utils._analysis.links import token_counts as tc
    from mtg_utils._analysis.links.impact import on_own_turn

    if not _asks_its_own_kind(tree, unit):
        return 0.0
    event, kinds = cast("Any", how_often.event_of(tree, unit)), _asked_kinds(unit)
    does, board, gave = _OF_ITS_OWN[str(_awaited(unit))], on_own_turn(board), 0.0

    def made(turn: int, at: tc.Moment) -> float:
        own = tc.own_tokens(card, kinds, board, turn, at=at, face=tree.name)
        return sum(one.count for one in own)

    for turn, weight in _weights(card, board).items():
        older, new = made(turn, tc.Moment.OLDER), 0.0
        if does == "dies":
            new = made(turn, tc.Moment.END) - older
            older += tc.turned_into(card, kinds, board, turn, at=tc.Moment.END)
            half = _half(event, turn, board)
            fresh, rate = (n * half for n in _token_deaths(turn, board))
        else:
            older += tc.turned_into(card, kinds, board, turn, at=tc.Moment.ATTACK)
            fresh = rate = board.combat_rate(does)
        gone = older * rate + new * fresh
        if event.once:
            gone = (1 - (1 - rate) ** older * (1 - fresh) ** new) * (
                1 - min(1.0, sum(how_often.on_turn(event, board, turn)))
            )
        gave += weight * gone
    return gave


def _token_deaths(turn: int, board: Board) -> tuple[float, float]:
    """How often a creature token made on own turn ``turn``, and one a turn older, dies
    in the round that begins there: what a made token's stay loses by the next own turn,
    at the share of your creatures' leavings that are deaths."""
    from mtg_utils._analysis.links import how_often
    from mtg_utils._analysis.links.body_presence import read_on
    from mtg_utils._analysis.links.boost_impact import _stays

    dying = how_often.deaths_among_leavings(board, turn)

    def lost(on: int) -> float:
        there = _stays(on, read_on(board), "creature", None)
        held = there.get(turn, 0.0)
        return dying * (1 - there.get(turn + 1, held) / held) if held else 0.0

    return lost(turn), lost(max(1, turn - 1))


def _dying(card: dict, tree: ConceptTree, board: Board) -> float:
    """How often over a game the card itself dies."""
    from mtg_utils._analysis.links.bodies import BodyLink
    from mtg_utils._analysis.links.impact import body_worth

    dies = BodyLink(
        card=tree.name,
        count=1,
        delivery="triggered:dies",
        repeatable=False,
        mana=None,
        own_death=True,
    )
    return body_worth(card, dies, board)


def drinks(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the card is a creature with lifelink whose trigger waits for you to gain
    life: each time it deals damage it brings one (CR 702.15b, 702.15e)."""
    from mtg_utils._analysis.links.how_often import whose_event

    waits_for_it = _awaited(unit) in _GAINS and whose_event(unit.node) != "theirs"
    return waits_for_it and gains_as_it_hits(tree)


def draws_blood(tree: ConceptTree, unit: AbilityUnit) -> bool:
    """Whether the card is a creature whose trigger waits for an opponent to lose life:
    each hit of its own is one (CR 120.3a), beside the average deck's."""
    from mtg_utils._analysis.links.how_often import loses_by_your_hits

    hits = _is_trigger(unit) and loses_by_your_hits(unit.node)
    return hits and tree.is_type("Creature") and tree.power != 0


def gains_as_it_hits(tree: ConceptTree) -> bool:
    """Whether the card is a creature with lifelink and a power to deal damage with."""
    return (
        tree.is_type("Creature")
        and tree.power != 0
        and _LIFELINK in {normalised_keyword_name(k) for k in tree.card_keywords}
    )


def _kind(unit: AbilityUnit) -> str:
    """The kind of creature an event is asked of, its narrowings as one kind."""
    from mtg_utils._analysis.links.boosts import _watch_narrowed

    return having.AND.join(_watch_narrowed(unit))


def _own_combat(
    card: dict, unit: AbilityUnit, tree: ConceptTree, board: Board
) -> float:
    """How often over a game the card's own body, as it fights, brings what the trigger
    ``unit`` waits for (:func:`fights_itself`, :func:`drinks`, :func:`draws_blood`), by
    ``Board.combat_rate``: its hits on a player as "when this creature deals combat
    damage to a player" reads them; with lifelink each attack and each block, damage
    either way (CR 510.1). It attacks from the turn after it comes, sooner with haste
    alone (CR 302.6, 702.10b).

    A HIT, OR AN ATTACK, BY ITS OWN KIND (G764, G781) is read in two parts that never
    overlap: its own, whole, and the others' as :func:`how_often.on_turn` reads them by
    the kind's share, which counts every one of yours; this takes its own out of that.
    With double strike its own hits count twice where the line goes off for each (CR
    702.4b). "One or more" goes off once a turn one of them comes: its own, and the
    others' on the turns it brings none. A lifelink body's gain that goes off once
    counts on the turns nothing else brings."""
    from mtg_utils._analysis.links import how_often
    from mtg_utils._analysis.links.deaths import _can_be_sick
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    event, hits = cast("Any", how_often.event_of(tree, unit)), fights_itself(tree, unit)
    does = _OF_ITS_OWN.get(str(_awaited(unit)), "")
    fights = "attacks" if event.own else "blocks" if event.after else "attacksorblocks"
    if draws_blood(tree, unit):
        does = fights = "damage_player"
    twice = _DOUBLE_STRIKE in {normalised_keyword_name(k) for k in tree.card_keywords}
    each = 1 + (twice and not event.once and does == "damage_player")
    asked = _of_its_kind(tree, unit, event)
    waits_a_turn, gave = _can_be_sick(tree), 0.0
    for came, turns in arrival_profiles(printed_value(card), board, stays_as(card)):
        for turn, weight in turns:
            its = board.combat_rate(
                does if hits else fights,
                attacking=turn > came or not waits_a_turn,
            )
            if hits and turn > came:
                every = how_often.sides(event.row, board, turn, once=event.once)[0]
                share = how_often.narrow_share(asked, turn, board)
                its = its * each - share * min(its, every)
            elif hits or fights == "damage_player":
                its *= each
            elif event.once and turn > came:
                its *= 1 - how_often.on_turn(event, board, turn)[0]
            gave += weight * its
    return gave


def fed_event(
    card: dict,
    tree: ConceptTree,
    unit: AbilityUnit,
    event: how_often.Event,
    board: Board,
) -> how_often.Event:
    """``event``, the one the trigger ``unit`` waits for, with what the card's own lines
    bring of it beside; where the card is itself of the kind that must hit, the kind,
    counted or not."""
    from mtg_utils._analysis.links import how_often

    often = beside(card, tree, unit, board)
    if not often:
        return event
    if awaits_an_entry_from_exile(unit):
        # no row counts such an entry: what the card's own lines bring alone (LOW in a
        # deck with other cards it casts from exile)
        own = how_often.ITS_OWN_ALONE
        return how_often.Event(own, once=event.once, fed=True, beside=often)
    return replace(_of_its_kind(tree, unit, event), beside=often)


def _of_its_kind(
    tree: ConceptTree, unit: AbilityUnit, event: how_often.Event
) -> how_often.Event:
    """``event`` asked of the kind of creature the card itself is where it
    hits (:func:`hits_itself`), as it stands for any other card."""
    return replace(event, of=_kind(unit)) if hits_itself(tree, unit) else event


def _loops(one: AbilityUnit, unit: AbilityUnit) -> bool:
    """Whether ``one`` goes off at the very event ``unit`` waits for: what it makes is
    no feed of its own."""
    mine, other = (trigger_def_event(cast("Any", u.node)) for u in (one, unit))
    return bool(waits(one)) and mine == other


def beside(card: dict, tree: ConceptTree, unit: AbilityUnit, board: Board) -> float:
    """PER TURN OUT: how often the card's own lines bring what the trigger ``unit``
    waits for (the module docstring); 0 where none does."""
    from mtg_utils._analysis.links.impact import (
        printed_value,
        stays_as,
        turn_weights,
    )
    from mtg_utils._analysis.links.token_counts import used_share

    arms = waits(unit)
    puts: list[tuple[int, float, object]]
    puts = [(index, 1.0, None) for index in puts_on_it(tree, unit)]
    puts += [(index, 1.0, None) for index in leaves_alive(tree, unit)]
    puts += [
        (i, _each_time(unit, said, board) * _over(unit, tree.units[i], said), said)
        for i, said in does_it(tree, unit)
    ]
    own = activates_it(tree, unit)
    puts += [(index, 1.0, None) for index in own if not _is_loyalty(tree.units[index])]
    family = _by_a_family(tree, unit)
    # its tokens as they enter, its own body as it fights
    here = _tokens(card, tree, unit, board)
    if any(one(tree, unit) for one in (fights_itself, drinks, draws_blood)):
        here += _own_combat(card, unit, tree, board)
    if dies_itself(tree, unit):
        here += _own_death(_dying(card, tree, board), card, tree, unit, board)
    if its_bearer_dies(tree, unit):
        here += _own_death(_bearer_dying(card, board), card, tree, unit, board)
    here += _its_own_kind(card, tree, unit, board)
    here += _by_its_other_door(card, unit)
    if not arms and not puts and not own and not here and family is None:
        return 0.0
    gave = here + sum(
        many * used_share(card, named, board) * _uses_of(card, face, index, unit, board)
        for face in trees_for(dict(card))
        for index, one in enumerate(face.units)
        if not _loops(one, unit)
        for named, many in _brings(face, one, arms)
    )
    gave += _own_payments(card, arms, board) if arms else 0.0
    gave += sum(n * _uses_of(card, tree, i, unit, board, said) for i, n, said in puts)
    # a planeswalker's loyalty abilities are used one a turn (CR 606.3)
    gave += max(
        (
            _uses_of(card, tree, index, unit, board)
            for index in own
            if _is_loyalty(tree.units[index])
        ),
        default=0.0,
    )
    if family is not None:
        kind, lines = family
        named = frozenset(f"{tree.name}|{index}" for index in lines)
        gave += kind.counts(card, unit, board, named)
    out = sum(w for _t, w in turn_weights(printed_value(card), board, stays_as(card)))
    return gave / out if out else 0.0


def _asked_as_it_resolves(unit: AbilityUnit) -> tuple[str, int] | None:
    """The counters of a kind on its own permanent an effect of ``unit`` asks for, with
    how many (:func:`tally_asked`)."""
    for one in unit.iter_typed():
        qty = getattr(getattr(one, "lhs", None), "qty", None)
        if tag_of(one) != "QuantityCheck" or tag_of(qty) != "CountersOn":
            continue
        kind = str(getattr(qty, "counter_type", "") or "")
        least = fixed_count(getattr(one, "rhs", None))
        its_own = tag_of(getattr(qty, "scope", None)) in ("Source", None)
        at_least = getattr(one, "comparator", "") == "GE"
        if its_own and at_least and least and kind not in ("", _PLUS_ONE):
            return kind, least
    return None


def tally_asked(unit: AbilityUnit) -> tuple[str, int] | None:
    """What the condition of ``unit`` asks of its own permanent that the card's own
    LINES put there, with how many: the counters of a kind on it ("five or more growth
    counters"; a +1/+1 counter other cards put there too), the cards exiled with it (CR
    607.2a), or that it is monstrous (one use, CR 701.37a). It is counted from those
    lines' events, whoever brings them (G779): what the card does itself (Veteran
    Survivor), or what the average deck does (Comforting Counsel's "whenever you gain
    life", .40 times a copy; the decks that chose it, 3.11: :data:`TALLIED_LOW`). Of a
    line that asks nothing itself, what an effect of it asks as it resolves ("put a
    quest counter on this enchantment. When you do, if it has four or more quest
    counters on it"). ``None`` for any other condition."""
    from mtg_utils._analysis.links import holds

    cond = cast("Any", holds.unwrapped(getattr(unit.node, "condition", None)))
    if cond is None or cond is MISSING:
        return _asked_as_it_resolves(unit)
    if tag_of(cond) == "SourceIsMonstrous":
        return _MONSTROUS, 1
    if tag_of(cond) == "HasCounters":
        kind = str(getattr(cond.counters, "data", ""))
        capped = isinstance(getattr(cond, "maximum", None), int)
        return (
            (kind, cond.minimum) if kind and kind != _PLUS_ONE and not capped else None
        )
    least = fixed_count(getattr(cond, "rhs", None))
    counted = tag_of(getattr(getattr(cond, "lhs", None), "qty", None))
    if counted != _WITH_IT or getattr(cond, "comparator", "") != "GE" or not least:
        return None
    return _WITH_IT, least


#: The words of a figure read on such a condition: counted from the card's own lines'
#: events, and, where those are events of a deck (a counter's, never a card exiled with
#: it), LOW in one built to bring them.
TALLIED = "its condition counted from its own lines' events"
TALLIED_LOW = f"{TALLIED}, at the average deck's rate: LOW in a deck built for them"


def tally_word(link: object, card: dict, board: Board | None = None) -> str:
    """The word of a figure read by :func:`tallied` (on ``board``: LOW no more where the
    lines' own logged uses are read)."""
    from mtg_utils._analysis.links import gates

    at = gates.unit_of(card, link)
    asked = None if at is None else tally_asked(at[0].units[at[1]])
    if asked is None:
        return ""
    own = asked[0] == _WITH_IT or (board and is_logged(link, card, board))
    return TALLIED if own else TALLIED_LOW


def _adds_one(
    card: dict, tree: ConceptTree, unit: AbilityUnit, board: Board
) -> Callable[[int], float] | None:
    """PER TURN OUT: how often on each own turn the card's own lines add one to what
    ``unit`` asks (:func:`tally_asked`): a counter at its events' counted rate
    (``nth_event``), a card exiled out of a graveyard as the graveyard number counts
    those lines, evenly over the turns out; ``None`` where one of them is uncounted."""
    from mtg_utils._analysis.links import graveyard_impact, nth_event
    from mtg_utils._analysis.links.impact import printed_value, stays_as, turn_weights

    asked = tally_asked(unit)
    if asked is None:
        return None
    kind, least = asked
    if kind == _MONSTROUS:
        return None
    if kind != _WITH_IT:
        nth = nth_event.of_its_own(tree, kind, least)
        return None if nth is None else lambda turn: nth.rate(board, turn)
    lines = {
        f"{tree.name}|{index}"
        for index, one in enumerate(tree.units)
        if any(getattr(c.node, "destination", None) == "Exile" for c in one.effects)
    }
    moves = [lk for lk in graveyard_impact.counted_links(card) if lk.unit in lines]
    if not lines or {link.unit for link in moves} != lines:
        return None
    gone = sum(graveyard_impact.link_moved(one, card, board).worth for one in moves)
    out = sum(w for _t, w in turn_weights(printed_value(card), board, stays_as(card)))
    each = gone / out if out else 0.0
    return lambda _turn: each


def _puts_one(unit: AbilityUnit, kind: str) -> bool:
    """Whether a use of ``unit`` brings one of what :func:`tally_asked` counts."""
    from mtg_utils._analysis.links.nth_event import puts_its_own

    if kind == _MONSTROUS:
        return any(tag_of(effect.node) == "Monstrosity" for effect in unit.effects)
    return puts_its_own(unit, kind)


class _Logged(NamedTuple):
    """What the logs hold of a line that puts counters on its own card."""

    #: A SEEN COPY: how many counters it put there on each own turn.
    puts: Callable[[int], float]
    #: By the own turn a copy came, the weights of the turns it was out on, as
    #: ``impact.arrival_profiles`` gives a kind's.
    copies: tuple[tuple[int, tuple[tuple[int, float], ...]], ...]


def _logged(card: dict, link: object, board: Board) -> _Logged | None:
    """The counters the condition of ``link`` asks for (:func:`tally_asked`) by the
    logged uses of the card's own lines that put them there, and its logged copies
    (``own_counts``; of a creature that becomes monstrous the copies of its kind, for
    nobody logs how long a creature stays); ``None`` on a board that reads no card's own
    counts, and where one of those lines has no count that holds (what other cards set
    off, as Comforting Counsel's life gained, is the average deck's: G779)."""
    from mtg_utils._analysis.links import gates, own_counts
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    at = gates.unit_of(card, link) if board.own_counts else None
    asked = None if at is None else tally_asked(at[0].units[at[1]])
    own, stays = own_counts.of(card), own_counts.stay(card)
    if at is None or asked is None or own is None:
        return None
    if stays is None and asked[0] != _MONSTROUS:
        return None
    lines = [n for n, unit in enumerate(at[0].units) if _puts_one(unit, asked[0])]
    counts = [own_counts.use(card, f"{at[0].name}|{n}") for n in lines]
    if not counts or not all(one is not None and one.holds for one in counts):
        return None
    puts: dict[int, float] = {}
    for one in counts:
        for turn, uses in enumerate(one.uses if one else (), start=1):
            puts[turn] = puts.get(turn, 0.0) + uses * (one.taken if one else 1)
    if stays is None:
        copies = arrival_profiles(printed_value(card), board, stays_as(card))
    else:
        copies = tuple(
            (came, tuple((came + later, casts * out) for later, out in enumerate(stay)))
            for came, (casts, stay) in enumerate(zip(own.casts, stays, strict=False), 1)
        )
    return _Logged(lambda turn: puts.get(turn, 0.0), tuple(copies))


def is_logged(link: object, card: dict, board: Board) -> bool:
    """Whether :func:`tallied` reads the card's own logged uses: they belong to its
    logged uses alone, never to the average deck's (G802: one moment)."""
    return _logged(card, link, board) is not None


def tallied(link: object, card: dict, board: Board) -> Callable[[int], float] | None:
    """The chance on each own turn that the card's own lines have brought as many as the
    condition of ``link`` asks (:func:`tally_asked`): of the copies out on that turn,
    each from the turn after it came (``nth_event.reached``; a use no copy makes twice,
    the sum of its shares); of the logged copies, from the turn they came, where those
    lines are read by their logged uses (:func:`_logged`: a land the card fetches as it
    enters is among them). ``None`` for a condition that asks another thing, or where
    nothing counts one of those lines."""
    from mtg_utils._analysis.links import gates, nth_event
    from mtg_utils._analysis.links.impact import (
        arrival_profiles,
        printed_value,
        stays_as,
    )

    at = gates.unit_of(card, link)
    asked = None if at is None else tally_asked(at[0].units[at[1]])
    if at is None or asked is None:
        return None
    logged = _logged(card, link, board)
    often = None if logged else _adds_one(card, at[0], at[0].units[at[1]], board)
    if logged is None and often is None:
        return None
    copies = (
        logged.copies
        if logged
        else arrival_profiles(printed_value(card), board, stays_as(card))
    )
    out: dict[int, float] = {}
    for _came, turns in copies:
        for turn, weight in turns:
            out[turn] = out.get(turn, 0.0) + weight

    def rate(turn: int) -> float:
        if logged is None:
            return often(turn) if often else 0.0
        return logged.puts(turn) / out[turn] if out.get(turn) else 0.0

    held: dict[int, float] = {}
    for came, turns in copies:
        for turn, weight in turns:
            if asked[0] == _MONSTROUS:
                there = min(1.0, math.fsum(map(rate, range(came, turn + 1))))
            else:
                there = nth_event.reached(asked[1], rate, came - bool(logged), turn)
            held[turn] = held.get(turn, 0.0) + weight * there
    return lambda turn: held[turn] / out[turn] if out.get(turn) else 0.0


def tally_share(link: object, card: dict, board: Board) -> float | None:
    """:func:`tallied` over the turns the card is out, one share, as ``gates.share``
    gives the ones a file counts."""
    from mtg_utils._analysis.links.impact import printed_value, stays_as, turn_weights

    there = tallied(link, card, board)
    if there is None:
        return None
    turns = turn_weights(printed_value(card), board, stays_as(card))
    every = sum(weight for _turn, weight in turns)
    held = sum(weight * there(round(turn)) for turn, weight in turns)
    return held / every if every else None


def _says_its_event_again(unit: AbilityUnit) -> bool:
    """Whether the own condition of the trigger ``unit`` is the wording of its event
    ("Whenever you choose a creature as your Ring-bearer", :data:`_SAID_AGAIN`), no
    "if" beside it."""
    cond = tag_of(getattr(unit.node, "condition", None))
    return cond is not None and _SAID_AGAIN.get(cond) == _awaited(unit)


def on[L](link: L, card: dict, board: Board) -> L:
    """``link`` with what its card's own lines bring of its event beside the event's
    row (``how_often.Event.beside``): what every number reads its uses by. Where they
    bring it, a condition that only says that event again keeps its line to no single
    use (ruling G48: "until the event's rate reads it"); what the line then asks ("you
    may pay 2 life. If you do") stays at the one condition value, on the cards and on
    the life alike."""
    from mtg_utils._analysis.links import aimed, gates, how_often

    one = cast("Any", link)
    event = getattr(one, "rate_event", None)
    if event == aimed.LEAVES_ALIVE:
        # the board's own count of such leavings, a row like any other beside its lines'
        event = how_often.Event(event, fed=True)
    if not isinstance(event, how_often.Event) or not event.fed or event.beside:
        return link
    at = gates.unit_of(card, one)
    if at is None:
        return link
    unit = at[0].units[at[1]]
    fed_one = fed_event(card, at[0], unit, event, board)
    if fed_one is event:
        return link
    asks_its_event = awaits_an_entry_from_exile(unit)
    if _says_its_event_again(unit) or asks_its_event:
        words = tuple(w for w in one.unpriced if w != _A_CONDITION)
        one = replace(one, unpriced=words)
    if asks_its_event:
        one = replace(one, conditional=False)
    return replace(one, rate_event=fed_one)
