"""A line known to be read wrongly gives no number: which lines, and the word of each.

One place for every family: :func:`open_lines` names the lines, by ``open_lines.json``
(phase's whole reading of the line; beside it, where phase prints no words, the place
and the typed shape, and for a line other cards hold rightly the one card it is opened
on) or by the typed shape (:func:`_shape`, :func:`_uncounted_back`);
:func:`as_read` hands a family's number the card with those lines taken out, so none of
its links is built on them. The labels and lanes read the card itself: what a line is
about stays known, how much it does is not said."""

from __future__ import annotations

from typing import NamedTuple

from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import back_face
from mtg_utils._analysis.links.boosts import _SECOND
from mtg_utils._analysis.links.card_kinds import subtype_counted
from mtg_utils._card_ir import unit_text
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    effect_owner_duration,
    effect_wrapper_field,
    iter_typed_nodes,
    list_field,
    node_duration,
    trigger_constraint_n,
    trigger_constraint_tag,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.paid_costs import HIDDEN, split_id
from mtg_utils._card_ir.reworded_clauses import FIELDS, open_rows, reaches, reading
from mtg_utils._card_ir.trees import phase_records_for, trees_for

#: "For each opponent who can't, ...", after a discard or a sacrifice each one makes.
NOTHING_TO_GIVE = "an opponent with nothing to give up: how often is uncounted"
#: "If you do, discard a card unless ...": phase parks the discard with its condition.
UNLESS = "a discard unless a condition: unread"
#: "Each of that player's opponents", on a trigger any player's cast sets off.
WHO_CASTS = "which player casts first is unread"
#: A back face reached by a turning nobody counted: a planeswalker (the draw family's
#: ``draw_impact.NO_TURNING``, the owner's side of it G527 (3)), a Siege's back that is
#: no creature (:func:`_uncounted_back`).
NO_TURNING = "a back that is no creature: no turning of it is counted"
#: "If you put a Town card into your hand this way", "a Cave onto the battlefield": a
#: kind no deck's share is held of.
KIND_THIS_WAY = "how often the card moved is of that kind is uncounted"

#: "Return it to the battlefield. It's an enchantment. (It's not a creature.)"
NO_CREATURE = "it comes back as no creature: its worth is unread"
#: "If you put an artifact onto the battlefield this way, put two counters on it."
COUNTERS_IF = "counters if what is put there is of a kind: its share is unread"

#: "Put up to one land card discarded this way onto the battlefield" (Mind Roots).
DISCARDED_KIND = "how often a card just discarded is of that kind is uncounted"

#: "When that creature dies this turn, create a 2/2 Detective token" (CR 603.7a).
DIES_THIS_TURN = "only if the chosen creature dies this turn: its share is uncounted"
#: "Creatures you control have base power and toughness X/X until end of turn."
COUNTED_BASE = "a base size set to a counted number: no link reads it"
#: "At the beginning of your first main phase, ~ becomes a copy of ..." (CR 707.2).
COPY_EACH_TURN = "a body becomes a copy each turn: what it gains is unread"
#: "Whenever you cast your third spell each turn, this creature becomes prepared":
#: an event past the second of a turn, so the spell it prepares has no figure.
RARE_NTH = "prepared past the second of an event a turn: no file counts it"

#: Every family's figure stands: the line is right as far as it is read (a floor), and
#: only what the word names is missing.
ALL = "*"


class Opened(NamedTuple):
    """An opened line: its word, and the families whose figures stand."""

    word: str
    stands: tuple[str, ...] = ()


def _sets_a_counted_base(static: object) -> bool:
    """Whether ``static`` sets another creature's base size to a counted number: not
    the card's own (its body's), nor one that makes a creature (a made body's)."""
    mods = list_field(static, "modifications")
    return (
        any(tag_of(m) == "SetPowerDynamic" for m in mods)
        and not any(getattr(m, "core_type", None) == "Creature" for m in mods)
        and tag_of(getattr(static, "affected", None)) not in (None, "SelfRef")
    )


#: A second one-turn effect under a condition of its own beside one with none ("+1/+1;
#: if five or more mana was spent, it also gains double strike"): the pump's figure
#: stands, the rider's share is read by nothing (G687).
RIDER = "a second one-turn effect under a condition: its share is unread"
_ONE_TURN = frozenset({"Pump", "PumpAll", "GenericEffect"})
#: A condition read elsewhere: a paid additional cost (the ways to cast).
_READ_ELSEWHERE = frozenset({"AdditionalCostPaid"})


def _rider(unit: AbilityUnit, nodes: list) -> bool:
    """Whether the unit's one-turn effects are one or more with no condition and one
    or more under a condition nothing else reads."""
    plain = asks = False
    # an "otherwise" arm is the other outcome of the condition, never a plain effect
    otherwise = {
        id(x)
        for n in nodes
        if (arm := getattr(n, "else_ability", None)) is not None and arm is not MISSING
        for x in iter_typed_nodes(arm)
    }
    for n in nodes:
        span = effect_owner_duration(unit.node, n) or node_duration(n)
        if tag_of(n) not in _ONE_TURN or span != "UntilEndOfTurn":
            continue
        own = (getattr(s, "condition", None) for s in list_field(n, "static_abilities"))
        conds = [
            {tag_of(x) for x in iter_typed_nodes(c)}
            for c in (effect_wrapper_field(unit.node, n, "condition"), *own)
            if tag_of(c)
        ]
        plain = plain or (not conds and id(n) not in otherwise)
        # an "instead" is the other outcome of one effect, never a second one
        asks = asks or any(
            not tags & _READ_ELSEWHERE and not any("Instead" in str(t) for t in tags)
            for tags in conds
        )
    return plain and asks


def _shape(unit: AbilityUnit) -> Opened | None:
    """A line whose typed shape no family reads rightly."""
    nodes = list(unit.iter_typed())
    if _rider(unit, nodes):
        return Opened(RIDER, (ALL,))
    tags = {tag_of(n) for n in nodes}
    signals = {str(getattr(n, "signal", "")) for n in nodes}
    if "Not" in tags and "CurrentScopeSucceeded" in signals:
        # the usual arm happens: a sacrifice each opponent makes is the removal
        # family's, a discard the draw family's
        if "Sacrifice" in tags:
            return Opened(NOTHING_TO_GIVE, ("leave",))
        # "you draw a card" for who can't discard is the draw family's too, read at how
        # often a hand is empty (row R2.3): not opened. Life lost, or counters, for who
        # can't is read by nothing
        if "Draw" not in tags:
            return Opened(NOTHING_TO_GIVE, ("draw",))
    if "OpponentOfTriggeringPlayer" in tags and unit.trigger_event == "cast_spell":
        return Opened(WHO_CASTS)
    unless = any(getattr(n, "name", "") == "Unsupported unless clause" for n in nodes)
    if unless and "Draw" in tags and "OptionalEffectPerformed" in signals:
        return Opened(UNLESS)
    if any(
        tag_of(n) == "ChangeZone"
        and getattr(n, "destination", None) == "Battlefield"
        and getattr(getattr(n, "target", None), "caused_by", None) == "Discarded"
        for n in nodes
    ):
        return Opened(DISCARDED_KIND, ("draw",))
    if any(
        tag_of(n) == "ChangeZone" and list_field(n, "conditional_enter_with_counters")
        for n in nodes
    ):
        return Opened(COUNTERS_IF, ("enters",))
    if any(
        tag_of(n) == "Animate" and "Creature" in list_field(n, "remove_types")
        for n in nodes
    ) and any(
        tag_of(n) == "ChangeZone" and getattr(n, "destination", None) == "Battlefield"
        for n in nodes
    ):
        return Opened(NO_CREATURE)
    # "that creature" the line named, or a spell's "it" (phase's ``SelfRef``)
    named = {"ParentTarget"} | ({"SelfRef"} if unit.kind == "Spell" else set())
    if "RollDie" not in tags and any(
        tag_of(n) == "CreateDelayedTrigger"
        and tag_of(when := getattr(n, "condition", None)) == "WhenDies"
        and tag_of(getattr(when, "filter", None)) in named
        for n in nodes
    ):
        # the instruction itself is read: the pump, the damage, the protection
        return Opened(DIES_THIS_TURN, ("boost", "leave", "protection"))
    if any(_sets_a_counted_base(n) for n in nodes):
        return Opened(COUNTED_BASE, (ALL,))
    if unit.trigger_event == "phase" and "BecomeCopy" in tags:
        return Opened(COPY_EACH_TURN, (ALL,))
    for n in nodes:
        if tag_of(n) == "ZoneChangedThisWay" and getattr(n, "destination", None) in (
            "Hand",
            "Battlefield",
        ):
            kinds = getattr(getattr(n, "filter", None), "type_filters", None) or ()
            named = [k.inner for k in kinds if getattr(k, "key", None) == "Subtype"]
            if any(not subtype_counted(str(k)) for k in named):
                return Opened(KIND_THIS_WAY, ("draw", "mill", "enters", "mana"))
    return None


def _uncounted_back(card: dict) -> str:
    """The back face, by a turning nobody counted, that would read as if the
    card always stood turned over, else ``""`` (a modal card's back is cast): a
    planeswalker, whatever turns it, and the back of a Siege that is no creature. The
    count of a Siege is how often a CREATURE stands on its back
    (``data/back_faces.json``: that creature's own stay is inside), not how often it is
    defeated (CR 310.12b): it says nothing of a sorcery, which never stands, nor of an
    enchantment, which stays longer. A back ``back_face.way`` reads (a creature, a
    Vehicle) is not opened."""
    faces = card.get("card_faces") or ()
    if len(faces) < 2 or card.get("layout") == "modal_dfc":
        return ""
    front, back = (str(face.get("type_line") or "") for face in faces[:2])
    walks = "Planeswalker" in back and "Planeswalker" not in front
    if walks or ("Siege" in front and back_face.way(whole(card)) is None):
        return str(faces[1].get("name") or "")
    return ""


def prepares(unit: AbilityUnit) -> object | None:
    """The instruction of ``unit`` that prepares the card itself, else ``None``."""
    return next(
        (
            c.node
            for c in unit.effects
            if tag_of(c.node) == "BecomePrepared"
            and tag_of(getattr(c.node, "target", None)) == "SelfRef"
        ),
        None,
    )


def rare_prepare(card: dict) -> str:
    """The prepare spell's face of a card that a trigger past the second of an event
    a turn prepares (your third spell), else ``""``: how often is counted nowhere,
    and one cast a copy is many times too many."""
    faces = card.get("card_faces") or ()
    if card.get("layout") != "prepare" or len(faces) < 2:
        return ""
    for tree in trees_for(card):
        for unit in tree.units:
            if unit.origin != "trigger" or prepares(unit) is None:
                continue
            limit = trigger_constraint_tag(unit.node) or ""
            if limit.startswith("Nth") and (
                (trigger_constraint_n(unit.node) or 0) > _SECOND
            ):
                return str(faces[1].get("name") or "")
    return ""


#: What a unit's ``origin`` calls each list of a face record.
_ORIGINS = dict(
    zip(FIELDS, ("ability", "trigger", "static", "replacement"), strict=True)
)


def _holds(unit: AbilityUnit) -> tuple[str, ...]:
    """The shape a row keyed by place expects: the tag of each effect, in order."""
    return tuple(str(tag_of(effect.node)) for effect in unit.effects)


def _by_row(card: dict) -> dict[tuple, tuple[tuple[str, ...] | None, Opened]]:
    """The lines of ``card`` a row of ``open_lines.json`` opens: by their face and
    words, or, for an ability phase prints without words, by their face and place in
    phase's list, with the typed shape the row expects there (``holds``). A row with
    ``only`` opens its line on the card that has a face of that name, and on no other
    card that holds the same ability."""
    out: dict[tuple, tuple[tuple[str, ...] | None, Opened]] = {}
    rows = open_rows()
    records = phase_records_for(str(card.get("oracle_id") or ""))
    names = {str(rec.get("name") or "") for rec in records}
    for rec in records:
        name = str(rec.get("name") or "")
        for field in FIELDS:
            for place, ability in enumerate(rec.get(field) or ()):
                row = rows.get(reading(ability))
                if row is None or not reaches(row, names):
                    continue
                line = Opened(row["word"], tuple(row.get("stands") or ()))
                if words := ability.get("description"):
                    out[name, str(words)] = None, line
                else:
                    key = name, _ORIGINS[field], place
                    out[key] = tuple(row.get("holds") or ()), line
    return out


def _as_printed(card: dict) -> dict[tuple[str, str, int], Opened]:
    """The lines of ``card`` a row or an uncounted turning opens, by their face and
    their place in phase's list."""
    out: dict[tuple[str, str, int], Opened] = {}
    rowed, behind = _by_row(card), _uncounted_back(card)
    rare = rare_prepare(card)
    for tree in trees_for(card):
        for unit in tree.units:
            place = (tree.name, unit.origin, unit.index)
            words = unit_text.phase_description(unit.node)
            key = (tree.name, words) if words else place
            holds, got = rowed.get(key, (None, None))
            if holds is not None and holds != _holds(unit):
                got = None  # another line stands at the place: no number is taken out
            if got is None and behind and tree.name == behind:
                got = Opened(NO_TURNING)
            if got is None and rare and tree.name == rare:
                got = Opened(RARE_NTH)
            if got is not None:
                out[place] = got
    return out


def open_lines(card: dict) -> dict[tuple[int, int], Opened]:
    """The opened lines of ``card``, by the place of their tree and of their unit. A
    card read on one way to cast it opens the lines a row opens on the card as
    printed: a way settles the words and the shape of a line, never its place
    (``paid_costs.settled``). A line opened by its shape is asked again on the way."""
    own, way = split_id(str(card.get("oracle_id") or ""))
    printed = _as_printed({**card, "oracle_id": own} if way else card)
    out: dict[tuple[int, int], Opened] = {}
    for ti, tree in enumerate(trees_for(card)):
        for index, unit in enumerate(tree.units):
            place = (tree.name, unit.origin, unit.index)
            if got := printed.get(place) or _shape(unit):
                out[ti, index] = got
    return out


def as_read(card: dict, *families: str) -> dict:
    """``card`` as ``families`` read it: without the opened lines one of them does not
    stand on (a second cast reads a line for itself and for the family whose number it
    reads again)."""
    oid = str(card.get("oracle_id") or "")
    if not oid or HIDDEN in oid:
        return card
    taken = [
        f"{ti}.{index}"
        for (ti, index), line in open_lines(card).items()
        if ALL not in line.stands and not set(families) <= set(line.stands)
    ]
    if not taken:
        return card
    return {**card, "oracle_id": f"{oid}{HIDDEN}{','.join(taken)}"}
