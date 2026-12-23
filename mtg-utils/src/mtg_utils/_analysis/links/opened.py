"""A line known to be read wrongly gives no number: which lines, and the word of each.

One place for every family: :func:`open_lines` names the lines, by ``open_lines.json``
(phase's whole reading of the line) or by the typed shape (:func:`_shape`);
:func:`as_read` hands a family's number the card with those lines taken out, so none of
its links is built on them. The labels and lanes read the card itself: what a line is
about stays known, how much it does is not said."""

from __future__ import annotations

from typing import NamedTuple

from mtg_utils._analysis.links.card_kinds import subtype_counted
from mtg_utils._card_ir import unit_text
from mtg_utils._card_ir.crosswalk.core import AbilityUnit, tag_of
from mtg_utils._card_ir.crosswalk.reads import list_field
from mtg_utils._card_ir.paid_costs import HIDDEN
from mtg_utils._card_ir.reworded_clauses import FIELDS, open_rows, reading
from mtg_utils._card_ir.trees import phase_records_for, trees_for

#: "For each opponent who can't, ...", after a discard or a sacrifice each one makes.
NOTHING_TO_GIVE = "an opponent with nothing to give up: how often is uncounted"
#: "If you do, discard a card unless ...": phase parks the discard with its condition.
UNLESS = "a discard unless a condition: unread"
#: "Each of that player's opponents", on a trigger any player's cast sets off.
WHO_CASTS = "which player casts first is unread"
#: A back face that is a planeswalker, reached by a turning nobody counted (the draw
#: family's ``draw_impact.NO_TURNING``, the owner's side of it G527 (3)).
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

#: Every family's figure stands: the line is right as far as it is read (a floor), and
#: only what the word names is missing.
ALL = "*"


class Opened(NamedTuple):
    """An opened line: its word, and the families whose figures stand."""

    word: str
    stands: tuple[str, ...] = ()


def _shape(unit: AbilityUnit) -> Opened | None:
    """A line whose typed shape no family reads rightly."""
    nodes = list(unit.iter_typed())
    tags = {tag_of(n) for n in nodes}
    signals = {str(getattr(n, "signal", "")) for n in nodes}
    if "Not" in tags and "CurrentScopeSucceeded" in signals:
        # the usual arm happens: a sacrifice each opponent makes is the removal
        # family's, a discard the draw family's (a "you draw a card" for who can't is
        # that family's too: it goes with it)
        if "Sacrifice" in tags:
            return Opened(NOTHING_TO_GIVE, ("leave",))
        return Opened(NOTHING_TO_GIVE, () if "Draw" in tags else ("draw",))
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


def _uncounted_walker(card: dict) -> str:
    """The back face that is a planeswalker of a card that turns over (a modal card's
    is cast), else ``""``."""
    faces = card.get("card_faces") or ()
    if len(faces) < 2 or card.get("layout") == "modal_dfc":
        return ""
    back = faces[1]
    walks = "Planeswalker" in str(back.get("type_line") or "")
    front = "Planeswalker" in str(faces[0].get("type_line") or "")
    return str(back.get("name") or "") if walks and not front else ""


def open_lines(card: dict) -> dict[tuple[int, int], Opened]:
    """The opened lines of ``card``, by the place of their tree and of their unit."""
    out: dict[tuple[int, int], Opened] = {}
    oid = str(card.get("oracle_id") or "")
    rows = open_rows()
    said: dict[tuple[str, str], Opened] = {}
    for rec in phase_records_for(oid):
        for field in FIELDS:
            for ability in rec.get(field) or ():
                if row := rows.get(reading(ability)):
                    key = str(rec.get("name") or ""), str(ability.get("description"))
                    said[key] = Opened(row["word"], tuple(row.get("stands") or ()))
    walker = _uncounted_walker(card)
    for ti, tree in enumerate(trees_for(card)):
        for index, unit in enumerate(tree.units):
            got = said.get((tree.name, unit_text.phase_description(unit.node)))
            if got is None and walker and tree.name == walker:
                got = Opened(NO_TURNING)
            if got := got or _shape(unit):
                out[ti, index] = got
    return out


def as_read(card: dict, family: str) -> dict:
    """``card`` as ``family``'s number reads it: without its opened lines."""
    oid = str(card.get("oracle_id") or "")
    if not oid or HIDDEN in oid:
        return card
    taken = [
        f"{ti}.{index}"
        for (ti, index), line in open_lines(card).items()
        if not {ALL, family} & set(line.stands)
    ]
    if not taken:
        return card
    return {**card, "oracle_id": f"{oid}{HIDDEN}{','.join(taken)}"}
