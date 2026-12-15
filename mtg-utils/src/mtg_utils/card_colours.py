"""A card record's colours as the rules give them for the card.

Its own module, beside ``type_line`` and for the same reason: the corrected trees
read it (``_card_ir.trees.object_facts``), and the trees store keys by that module's
import closure (``_card_ir.tree_store``), which ``card_classify``'s imports would
widen to the whole crosswalk (``card_classify`` imports the trees, so it would be a
cycle as well). It imports nothing of the package.
"""

from __future__ import annotations

from collections.abc import Mapping


def card_colours(record: Mapping) -> frozenset[str] | None:
    """The colour letters of the card a Scryfall-shaped ``record`` stands for, or
    ``None`` where the record states no colour at all.

    An object is the colours of the mana symbols in its mana cost, or of its colour
    indicator (CR 105.2, 202.2, 202.2e). The record's own ``colors`` where it
    carries them: a single-faced card's, a split or aftermath card's two halves
    combined (CR 709.4), a flip card's and an adventurer card's as the record
    unions them (an adventurer card's both halves', though CR 715.4 gives the card
    its creature half's alone: a reading not settled here). A ``transform`` or
    ``modal_dfc`` record carries none at its top level, only per face, and is read
    by its FRONT face (``card_faces[0]``), as a ``prepare`` record is (its normal
    characteristics are its first face's, CR 722.2):
    "While a double-faced card is outside the game or in a zone other than the
    battlefield or stack, it has only the characteristics of its front face" (CR
    712.8a), and "While a double-faced permanent has its front face up, it has only
    the characteristics of its front face" (CR 712.8d). A colour indicator's
    colours (CR 202.2e) are among the ``colors`` the record or its face carries
    (MTGJSON's and Scryfall's ``colors`` both hold them), so the top-level
    ``color_indicator`` is not read again.

    A reader of ONE named face (a back face on purpose) reads that face's own
    ``colors`` instead."""
    colours = record.get("colors")
    if colours is None:
        faces = record.get("card_faces") or ()
        colours = faces[0].get("colors") if faces else None
    return None if colours is None else frozenset(colours)
