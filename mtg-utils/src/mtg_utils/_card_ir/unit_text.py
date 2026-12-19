"""A unit's own phase strings, as the coverage rows record them (``_analysis/links/
families.card_row``): the unit's description (phase's "CR 702.Nx" marker of a unit it
built for a keyword, empty for a unit phase built with none) and each parked clause's
name and description. Read here, in ``_card_ir`` where a clause's text is read, so the
row's code under ``_analysis/links`` reads none (ADR-0070's amendment "link code reads
the tree, never a clause's text"): the row records the strings, no number reads them.
"""

from __future__ import annotations

from mtg_utils._card_ir.crosswalk.core import AbilityUnit, tag_of


def phase_description(node: object) -> str:
    """``node``'s phase description, ``""`` for none."""
    return str(getattr(node, "description", "") or "")


def parked_clauses(unit: AbilityUnit, width: int = 120) -> list[list[str]]:
    """[name, the first ``width`` characters of the description] of each
    ``Unimplemented`` node under ``unit``, and a third entry, the node's
    ``ConceptNode.no_value`` mark, where the recovery stage set one (a rider on
    the owner's no-value list: ``parked_marks.PRISMATIC_RIDER``)."""
    marks = {id(c.node): c.no_value for c in unit.effects if c.no_value}
    return [
        [str(getattr(n, "name", "") or ""), phase_description(n)[:width]]
        + ([marks[id(n)]] if id(n) in marks else [])
        for n in unit.iter_typed()
        if tag_of(n) == "Unimplemented"
    ]
