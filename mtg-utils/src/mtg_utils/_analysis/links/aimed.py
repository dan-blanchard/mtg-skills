"""HOW OFTEN A SPELL OF YOURS IS AIMED AT A CREATURE, the one read every family asks:
heroic ("whenever you cast a spell that targets this creature", an ability word,
CR 207.2c), valiant ("becomes the target of a spell or ability you control for the
first time each turn"), repartee ("an instant or sorcery spell that targets a
creature").

:func:`event_of` names the event off the tree, a row of the one reader's
(``how_often``: ``DeathLink.rate_event`` and its kin carry it); :func:`a_round` is its
counted rate by own turn (``data/aimed_casts.json`` over ``own_cast_rates.json``),
limited's casts, carried elsewhere."""

from __future__ import annotations

import functools
import json
from importlib.resources import files
from typing import TYPE_CHECKING, Any

from mtg_utils._card_ir.crosswalk import tag_of
from mtg_utils._card_ir.crosswalk.reads import list_field

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mtg_utils._analysis.links.impact import Board
    from mtg_utils._card_ir.crosswalk.core import AbilityUnit

#: A spell of yours aimed at the creature that asks (or at one of yours), and an instant
#: or sorcery of yours aimed at any creature.
AT_YOURS, AT_ANY = "aimed:yours", "aimed:any"
EVENTS = (AT_YOURS, AT_ANY)
#: A creature of yours that leaves the battlefield without dying
#: (``impact.Board.your_creatures_leaving``).
LEAVES_ALIVE = "leaves alive"
#: The trigger events of a spell cast, and of an object becoming a target.
_CAST, _TARGETED = ("cast_spell", "spellcastorcopy"), "becomes_target"
_SPELL = "instant_sorcery"


@functools.cache
def aimed_casts() -> Mapping[str, Any]:
    """The pinned shares (``data/aimed_casts.json``)."""
    path = files("mtg_utils").joinpath("data/aimed_casts.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _aimed_at(watched: object) -> tuple[object, ...]:
    """What the spell a cast trigger watches has to target (phase's ``Targets``)."""
    arms = list_field(watched, "filters") if tag_of(watched) == "Or" else (watched,)
    return tuple(
        getattr(prop, "filter", None)
        for arm in arms
        for prop in list_field(arm, "properties")
        if tag_of(prop) == "Targets"
    )


def _your_source(source: object) -> bool:
    """Whether what does the targeting is a spell of yours, or a spell or ability of
    yours: the spells are counted, an ability is not (LOW)."""
    if tag_of(source) == "Or":
        arms = list_field(source, "filters")
        return bool(arms) and all(map(_your_source, arms))
    if tag_of(source) == "And":
        return any(map(_your_source, list_field(source, "filters")))
    return getattr(source, "controller", None) == "You"


def event_of(unit: AbilityUnit) -> str:
    """The event of a trigger that waits for a spell of yours aimed at a creature
    (:data:`EVENTS`); ``""`` for any other: a player's or an opponent's spell, a target
    of theirs or of another type than a creature."""
    if unit.origin != "trigger":
        return ""
    node, watched = unit.node, getattr(unit.node, "valid_card", None)
    if unit.trigger_event == _TARGETED:
        own = tag_of(watched) == "SelfRef"
        return AT_YOURS if own and _your_source(_source(node)) else ""
    if unit.trigger_event not in _CAST:
        return ""
    if tag_of(getattr(node, "valid_target", None)) != "Controller":
        return ""
    at = _aimed_at(watched)
    if not at:
        return ""
    if all(tag_of(one) == "SelfRef" or _is_yours(one) for one in at):
        return AT_YOURS
    return AT_ANY if all(map(_any_creature, at)) else ""


def _source(node: object) -> object:
    return getattr(node, "valid_source", None)


def aimer(source: object) -> str:
    """Whose spell a "becomes the target" trigger waits for: ``theirs`` ("a spell or
    ability an opponent controls"), ``any`` ("a spell"), else ``""`` (yours, which
    :func:`event_of` reads; an ability alone)."""
    if tag_of(source) in ("Or", "And"):
        said = {aimer(one) for one in list_field(source, "filters")}
        return "theirs" if "theirs" in said else ""
    if getattr(source, "controller", None) == "Opponent":
        return "theirs"
    return "any" if tag_of(source) == "StackSpell" else ""


def _any_creature(one: object) -> bool:
    """A creature, whoever controls it; "one or more permanents" reads the same count
    (LOW: the spells aimed at another permanent)."""
    return (
        tag_of(one) == "Typed"
        and tuple(list_field(one, "type_filters")) in (("Creature",), ("Permanent",))
        and getattr(one, "controller", None) is None
        and not list_field(one, "properties")
    )


def _is_yours(one: object) -> bool:
    return (
        tag_of(one) == "Typed"
        and tuple(list_field(one, "type_filters")) == ("Creature",)
        and getattr(one, "controller", None) == "You"
        and not list_field(one, "properties")
    )


def share(event: str) -> float:
    """How many spells aimed so come with each instant or sorcery you cast."""
    data = aimed_casts()
    if event == AT_ANY:
        return data["at_any"]["named"] + data["at_any"]["any_target"]
    return data["at_your_own"]["value"] * (1 + data["auras"]["value"])


def a_round(
    event: str,
    turn: int,
    halves: tuple[str, ...] = ("own", "after"),
    board: Board | None = None,
) -> float:
    """How often ``event`` comes in the round of own turn ``turn``: your instants and
    sorceries cast on your turn (``own``) and on the opponent's (``after``), with a
    ``board`` in the asking card's own sets."""
    from mtg_utils._analysis.links.cost_impact import casts_on

    sides = {"own": "own", "after": "other"}
    cast = 0.0
    for half in halves:
        cast += casts_on("yours", sides[half], _SPELL, turn, board)
    return cast * share(event)
