"""A unit's own phase strings, as the coverage rows record them (``_analysis/links/
families.card_row``): the unit's description (phase's "CR 702.Nx" marker of a unit it
built for a keyword, empty for a unit phase built with none) and each parked clause's
name and description. Read here, in ``_card_ir`` where a clause's text is read, so the
row's code under ``_analysis/links`` reads none (ADR-0070's amendment "link code reads
the tree, never a clause's text"): the row records the strings, no number reads them.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import astuple
from typing import Any

from mtg_utils._card_ir.crosswalk.core import AbilityUnit, tag_of
from mtg_utils._card_ir.crosswalk.reads import (
    is_parked_otherwise,
    parked_otherwise_weighed,
    parked_unless_discard,
)
from mtg_utils._card_ir.parked_marks import READ_BESIDE, parked_line


def phase_description(node: object) -> str:
    """``node``'s phase description, ``""`` for none."""
    return str(getattr(node, "description", "") or "")


#: phase's one static for "you may look at the top card of your library any time",
#: and that sentence. Phase writes the same static, alone, for a longer sentence
#: that also lets you play the card ("..., and you may play lands from the top of
#: your library": the Solved Cases, Radha) or look at more (Lens of Clarity), and
#: types no part of the rest: a parse gap, recorded as a parked clause on the unit
#: (no tree changes, so no lane sees it).
LOOK_MODE = "MayLookAtTopOfLibrary"
LOOK_ALONE = "You may look at the top card of your library any time"
LOOK_DROPPED = "look_at_top_says_more"


def _dropped_past_the_look(unit: AbilityUnit) -> str:
    """The description of a look static that says more than the look, else ``""``."""
    if str(getattr(unit.node, "mode", "") or "") != LOOK_MODE:
        return ""
    said = phase_description(unit.node)
    return "" if said.rstrip(".") == LOOK_ALONE else said


def _weighed(unit: AbilityUnit) -> Iterator[int]:
    """The ids of ``unit``'s parked nodes a shared read already weighs
    (``parked_marks.READ_BESIDE``); one the ledger files keeps its row alone."""
    for n in unit.iter_typed():
        if is_parked_otherwise(n) and parked_otherwise_weighed(unit.node, n):
            effect = getattr(n, "effect", None)
            if parked_line(effect) is None:
                yield id(effect)
        elif parked_unless_discard(n) is not None:
            yield id(n)


def parked_clauses(unit: AbilityUnit, width: int = 120) -> list[list[Any]]:
    """[name, the first ``width`` characters of the description] of each
    ``Unimplemented`` node under ``unit``, and a third entry, the node's
    ``ConceptNode.no_value`` mark, where the recovery stage set one (a rider on
    the owner's no-value list: ``parked_marks.PRISMATIC_RIDER``) or a shared read
    weighs the clause (``parked_marks.READ_BESIDE``); or, as a list, the clause's
    ledger row (``parked_marks.ParkedLine``, field by field)."""
    marks = {id(c.node): c.no_value for c in unit.effects if c.no_value}
    marks |= dict.fromkeys(_weighed(unit), READ_BESIDE)
    more = _dropped_past_the_look(unit)
    return ([[LOOK_DROPPED, more[:width]]] if more else []) + [
        [str(getattr(n, "name", "") or ""), phase_description(n)[:width]]
        + ([marks[id(n)]] if id(n) in marks else [])
        + ([list(astuple(line))] if (line := parked_line(n)) else [])
        for n in unit.iter_typed()
        if tag_of(n) == "Unimplemented"
    ]
