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

from mtg_utils._analysis.card_reads import kept_in_hand, whole
from mtg_utils._analysis.links.boosts import _SECOND, _source_stat
from mtg_utils._analysis.links.card_kinds import subtype_counted
from mtg_utils._analysis.links.draws import (
    cards_piled,
    cards_shown,
    shown_in_piles,
    unchosen_to,
)
from mtg_utils._analysis.links.having import land_kind
from mtg_utils._analysis.links.mana import land_of_their_discards
from mtg_utils._card_ir import unit_text
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    cast_trigger_origin,
    effect_owner_duration,
    effect_wrapper_field,
    iter_typed_nodes,
    list_field,
    node_duration,
    trigger_caster_scope,
    trigger_constraint_n,
    trigger_constraint_tag,
)
from mtg_utils._card_ir.mirror.runtime import MISSING
from mtg_utils._card_ir.open_lines import FIELDS, open_rows, reaches, reading
from mtg_utils._card_ir.paid_costs import HIDDEN, split_id
from mtg_utils._card_ir.trees import derived_memo, phase_records_for, trees_for

#: "For each opponent who can't, ...", after a discard or a sacrifice each one makes.
NOTHING_TO_GIVE = "an opponent with nothing to give up: how often is uncounted"
#: "Each of that player's opponents", on a trigger any player's cast sets off.
WHO_CASTS = "which player casts first is unread"
#: A back face reached by a turning nobody counted (the draw family's
#: ``draw_impact.NO_TURNING``, G527 (3)): :func:`_uncounted_back`.
NO_TURNING = "a back whose turning is not counted"
#: A back that is no creature, returned by a Saga's last chapter: the turning is of a
#: counted kind (``back_face.CHAPTER``), read for a creature behind alone.
SAGA_BEHIND = "a back that is no creature behind a Saga: its turns are unread"
#: "If you put a Town card into your hand this way", "a Cave onto the battlefield": a
#: kind no deck's share is held of.
KIND_THIS_WAY = "how often the card moved is of that kind is uncounted"

#: "If you put an artifact onto the battlefield this way, put two counters on it."
COUNTERS_IF = "counters if what is put there is of a kind: its share is unread"

#: "Put up to one land card discarded this way onto the battlefield" (Mind Roots).
DISCARDED_KIND = "how often a card just discarded is of that kind is uncounted"

#: "Activate only if you've paid or lost four or more {E} this turn" (Izzet
#: Generatorium).
ENERGY_PAID = "how often that much energy was paid in a turn is uncounted"
#: "Creatures you control have base power and toughness X/X until end of turn."
COUNTED_BASE = "a base size set to a counted number: no link reads it"
#: "Whenever you cast your third spell each turn, this creature becomes prepared":
#: an event past the second of a turn, so the spell it prepares has no figure.
RARE_NTH = "prepared past the second of an event a turn: no file counts it"

#: "Whenever a player casts a spell from a graveyard" (Ash Zealot), "if the mana spent
#: to cast it was less than its mana value" (Tokka & Rahzar): hardly any cast is one.
RARE_CAST = "how seldom a player casts a spell that way is uncounted"

#: "You may put one into your hand. Then put any number of land cards from among them
#: onto the battlefield" (Choco): a look that keeps a second time (phase's
#: ``second_keep``), which no link reads.
SECOND_KEEP = "a look keeps a second time: what it puts there is uncounted"
#: "Put one pile into your hand and the other into your graveyard" (Fact or Fiction's
#: kin): the pile not taken is no mill link.
PILE_REST = "the pile put into your graveyard is uncounted"

#: "~ deals 2 damage to each player who sacrificed a Plains this way" (Desolation),
#: behind what only some of the players do: phase lets go of the "who ..." and writes
#: the damage to everybody.
WHICH_OF_THEM = "damage behind what some players do: to which of them is unread"
#: Phase's players of whom something is so: not all of them, nor all opponents.
_SOME_PLAYERS = frozenset({"PlayerAttribute", "OpponentLostLife", "OpponentGainedLife"})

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


def _its_own_size(unit: AbilityUnit) -> bool:
    """Whether every size the unit sets is the X paid or its own permanent's, which the
    boost links read (``boosts.base_of_its_own``: a star is left to them)."""
    sizes = [
        getattr(m, "value", None)
        for n in unit.iter_typed()
        if _sets_a_counted_base(n)
        for m in list_field(n, "modifications")
        if tag_of(m) in ("SetPowerDynamic", "SetToughnessDynamic")
    ]
    return unit.origin != "static" and all(map(_source_stat, sizes))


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


def _rare_cast(unit: AbilityUnit) -> bool:
    """Whether a trigger watches any player's casts from another zone than the hand, or
    those that cost less mana than the spell's mana value."""
    node = unit.node
    if unit.trigger_event != "cast_spell" or trigger_caster_scope(node) is not None:
        return False
    asked = getattr(node, "condition", None)
    spent = getattr(getattr(asked, "lhs", None), "qty", None)
    worth = getattr(getattr(asked, "rhs", None), "qty", None)
    cheaper = getattr(asked, "comparator", None) == "LT" and (
        tag_of(spent) == "ManaSpentToCast" and tag_of(worth) == "ObjectManaValue"
    )
    origin = cast_trigger_origin(node)
    return cheaper or origin not in (None, ("Equals", "Hand"))


def _present(value: object) -> bool:
    return value is not None and value is not MISSING


def _pile_to_the_graveyard(node: object, nodes: list) -> bool:
    """Whether ``node`` splits cards of your library into piles and puts the one not
    taken into your graveyard, their number unread: the cards a look shows, or those a
    ``Dig`` of yours reveals first (Sphinx of Clear Skies)."""
    if tag_of(node) != "SeparateIntoPiles":
        return False
    if cards_piled(node):
        return False  # the mill family's (``mill._piles``)
    source = tag_of(getattr(node, "pile_source", None))
    dug = source == "ExiledThisWay" and any(
        tag_of(n) == "Dig" and tag_of(getattr(n, "player", None)) == "Controller"
        for n in nodes
    )
    there = dug or source == "RevealedFromLibraryTop"
    return there and unchosen_to(node) == "Graveyard"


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
        # (a discard by who has no creature to sacrifice is the draw family's, read at
        # how often they have none: row R2D.S1.w3)
        if "Sacrifice" in tags and "Discard" not in tags:
            return Opened(NOTHING_TO_GIVE, ("leave",))
        # "you draw a card" for who can't discard is the draw family's too, read at how
        # often a hand is empty (row R2.3): not opened. Life lost, or counters, for who
        # can't is read by nothing
        if "Draw" not in tags and "Sacrifice" not in tags:
            return Opened(NOTHING_TO_GIVE, ("draw",))
    if _rare_cast(unit):
        return Opened(RARE_CAST)
    if any(
        tag_of(getattr(getattr(n, "lhs", None), "qty", None))
        == "EnergyPaidOrLostThisTurn"
        for n in nodes
    ):
        return Opened(ENERGY_PAID)
    if "OpponentOfTriggeringPlayer" in tags and unit.trigger_event == "cast_spell":
        return Opened(WHO_CASTS)
    if any(
        tag_of(n) == "ChangeZone"
        and getattr(n, "destination", None) == "Battlefield"
        and getattr(getattr(n, "target", None), "caused_by", None) == "Discarded"
        and not land_of_their_discards(unit, n)
        for n in nodes
    ):
        return Opened(DISCARDED_KIND, ("draw",))
    if any(
        tag_of(n) == "ChangeZone" and list_field(n, "conditional_enter_with_counters")
        for n in nodes
    ):
        return Opened(COUNTERS_IF, ("enters",))
    if any(
        tag_of(getattr(n, "player_scope", None)) in _SOME_PLAYERS for n in nodes
    ) and any(
        tag_of(n) == "DamageEachPlayer"
        and tag_of(getattr(n, "player_filter", None)) in ("All", "Opponent")
        for n in nodes
    ):
        return Opened(WHICH_OF_THEM, ("leave", "draw", "mill"))
    if any(_sets_a_counted_base(n) for n in nodes) and not _its_own_size(unit):
        return Opened(COUNTED_BASE, (ALL,))
    for n in nodes:
        if tag_of(n) == "ZoneChangedThisWay" and getattr(n, "destination", None) in (
            "Hand",
            "Battlefield",
        ):
            kinds = getattr(getattr(n, "filter", None), "type_filters", None) or ()
            named = [k.inner for k in kinds if getattr(k, "key", None) == "Subtype"]
            if any(not (subtype_counted(str(k)) or land_kind(str(k))) for k in named):
                return Opened(KIND_THIS_WAY, ("draw", "mill", "enters", "mana"))
    if any(_present(getattr(n, "second_keep", None)) for n in nodes):
        return Opened(SECOND_KEEP, (ALL,))
    if any(_pile_to_the_graveyard(n, nodes) for n in nodes):
        return Opened(PILE_REST, (ALL,))
    shown = shown_in_piles(unit)
    if shown is not None and not cards_shown(shown):
        return Opened(PILE_REST, (ALL,))  # an X of them (Epiphany at the Drownyard)
    return None


def _uncounted_back(card: dict) -> str:
    """The back face, by a turning nobody counted, that would read as if the
    card always stood turned over, else ``""`` (a modal card's back is cast). A
    planeswalker whose front's wait is not read (``back_face.walker``); and the back of
    a transforming card with no planeswalker in front that no counted kind of turning
    reads (``back_face.way``, ``siege_back``, ``crafted_thing``, ``died_back``,
    ``walker``) and that has no counted cell of its own (``back_face.counted``)."""
    from mtg_utils._analysis.links import back_face

    faces = card.get("card_faces") or ()
    if len(faces) < 2 or card.get("layout") == "modal_dfc":
        return ""
    front, back = (str(face.get("type_line") or "") for face in faces[:2])
    if "Planeswalker" in front:
        return ""
    reads = [back_face.walker]
    if "Planeswalker" not in back:
        if card.get("layout") != "transform":
            return ""
        reads += [
            back_face.counted,
            back_face.way,
            back_face.siege_back,
            back_face.crafted_thing,
            back_face.died_back,
        ]
    card = whole(card)
    if any(read(card) is not None for read in reads):
        return ""
    return str(faces[1].get("name") or "")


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
    front = (card.get("card_faces") or ({},))[0]
    saga = "Saga" in str(front.get("type_line") or "")
    for tree in trees_for(card):
        for unit in tree.units:
            place = (tree.name, unit.origin, unit.index)
            words = unit_text.phase_description(unit.node)
            key = (tree.name, words) if words else place
            holds, got = rowed.get(key, (None, None))
            if holds is not None and holds != _holds(unit):
                got = None  # another line stands at the place: no number is taken out
            if got is None and behind and tree.name == behind:
                got = Opened(SAGA_BEHIND if saga else NO_TURNING)
            if got is None and rare and tree.name == rare:
                got = Opened(RARE_NTH)
            if got is not None:
                out[place] = got
    return out


_OPEN_LINES: dict = derived_memo()


def open_lines(card: dict) -> dict[tuple[int, int], Opened]:
    """The opened lines of ``card``, by the place of their tree and of their unit. A
    card read on one way to cast it opens the lines a row opens on the card as
    printed: a way settles the words and the shape of a line, never its place
    (``paid_costs.settled``). A line opened by its shape is asked again on the way.

    Kept while the card is in hand (``card_reads.kept_in_hand``), for the rows as
    they are."""
    rows = open_rows()
    held = kept_in_hand(_OPEN_LINES, card, (id(rows),), rows, lambda: _open_lines(card))
    return dict(held)


def _open_lines(card: dict) -> dict[tuple[int, int], Opened]:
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
