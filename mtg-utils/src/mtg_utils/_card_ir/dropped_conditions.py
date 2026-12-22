"""The abilities whose condition phase dropped: the tree reads as if they were certain.

Two signs: phase's own ``unparsed_condition`` warning, whose ``guard`` (its words for
the dropped clause) is found in the ability it was cut from; and, where the record
says nothing, a row keyed on phase's reading of the ability (the table's ``open``
rows), which goes stale, and fails its canary, once phase reads the card again.

An ability a row of ``reworded_clauses`` types in full has its condition back: phase's
warning about it says nothing any more."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

from mtg_utils._card_ir.reworded_clauses import mended_words
from mtg_utils._card_ir.trees import phase_records_for

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from mtg_utils._card_ir.crosswalk.core import ConceptTree


def reading(ability: Mapping) -> str:
    """The digest of ``ability`` as phase holds it."""
    said = json.dumps(ability, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(said.encode()).hexdigest()


def dropped_condition_units(
    card: Mapping, tree: ConceptTree, rows: Iterable[Mapping]
) -> frozenset[int]:
    """The places in ``tree.units`` of the abilities and triggers of ``card``'s face
    whose condition phase dropped."""
    shut = {row["read"] for row in rows}
    guards: list[str] = []
    said: set[str] = set()
    mended: set[str] = set()
    for record in phase_records_for(str(card.get("oracle_id") or "")):
        if str(record.get("name") or "").lower() != tree.name.lower():
            continue
        for warning in record.get("parse_warnings") or ():
            gap = warning.get("gap") or {}
            if gap.get("kind") == "unparsed_condition" and gap.get("guard"):
                guards.append(str(gap["guard"]).lower())
        said.update(
            str(ability.get("description"))
            for field in ("abilities", "triggers")
            for ability in record.get(field) or ()
            if reading(ability) in shut
        )
        mended |= mended_words(record)
    out = set()
    for index, unit in enumerate(tree.units):
        words = str(getattr(unit.node, "description", None) or "")
        if unit.origin not in ("ability", "trigger") or not words:
            continue
        if words in mended:
            continue
        if words in said or any(guard in words.lower() for guard in guards):
            out.add(index)
    return frozenset(out)
