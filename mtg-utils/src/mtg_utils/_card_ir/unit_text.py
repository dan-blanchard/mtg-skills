"""A unit's own phase strings, as the coverage rows record them (``_analysis/links/
families.card_row``): the unit's description (phase's "CR 702.Nx" marker of a unit it
built for a keyword, empty for a unit phase built with none) and each parked clause's
name and description. Read here, in ``_card_ir`` where a clause's text is read, so the
row's code under ``_analysis/links`` reads none (ADR-0070's amendment "link code reads
the tree, never a clause's text"): the row records the strings, no number reads them.
"""

from __future__ import annotations

from dataclasses import astuple
from typing import Any

from mtg_utils._card_ir.crosswalk.core import AbilityUnit, tag_of
from mtg_utils._card_ir.parked_marks import parked_line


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


def parked_clauses(unit: AbilityUnit, width: int = 120) -> list[list[Any]]:
    """[name, the first ``width`` characters of the description] of each
    ``Unimplemented`` node under ``unit``, and a third entry, the node's
    ``ConceptNode.no_value`` mark, where the recovery stage set one (a rider on
    the owner's no-value list: ``parked_marks.PRISMATIC_RIDER``) or, as a list, the
    clause's ledger row (``parked_marks.ParkedLine``, field by field)."""
    marks = {id(c.node): c.no_value for c in unit.effects if c.no_value}
    more = _dropped_past_the_look(unit)
    return ([[LOOK_DROPPED, more[:width]]] if more else []) + [
        [str(getattr(n, "name", "") or ""), phase_description(n)[:width]]
        + ([marks[id(n)]] if id(n) in marks else [])
        + ([list(astuple(line))] if (line := parked_line(n)) else [])
        for n in unit.iter_typed()
        if tag_of(n) == "Unimplemented"
    ]
