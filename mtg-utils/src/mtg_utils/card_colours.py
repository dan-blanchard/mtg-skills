"""A card record's colours as the rules give them for the card.

Its own module, beside ``type_line`` and for the same reason: the corrected trees
read it (``_card_ir.trees.object_facts``), and the trees store keys by that module's
import closure (``_card_ir.tree_store``), which ``card_classify``'s imports would
widen to the whole crosswalk (``card_classify`` imports the trees, so it would be a
cycle as well). It imports nothing of the package but ``type_line``, which the
trees import already (it imports nothing of the package either).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from mtg_utils.type_line import split_type_line

#: The spell types of the inset half of a two-part card (CR 205.3k): the half that
#: defines an Adventure's alternative characteristics (CR 715.2, 715.2a) or an
#: Omen's (CR 720.2, 720.2a).
ALTERNATIVE_SPELL_TYPES: frozenset[str] = frozenset({"adventure", "omen"})


def card_colours(record: Mapping) -> frozenset[str] | None:
    """The colour letters of the card a Scryfall-shaped ``record`` stands for, or
    ``None`` where the record states no colour at all.

    An object is the colours of the mana symbols in its mana cost, or of its colour
    indicator (CR 105.2, 202.2, 202.2e). The record's own ``colors`` where it
    carries them: a single-faced card's, a split or aftermath card's two halves
    combined (CR 709.4), a flip card's. An ``adventure`` record (an adventurer or
    an omen card) carries both halves' colours combined at its top level, which are
    the card's in no zone: it is read by its normal half, the one face that is no
    Adventure or Omen spell ("In every zone except the stack, and while on the
    stack not as an Adventure, an adventurer card has only its normal
    characteristics", CR 715.4; the same for an omen card, CR 720.4; the inset
    half's alternative characteristics are the card's only on the stack as that
    spell, CR 715.3b, 720.3b). A ``transform`` or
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
    if record.get("layout") == "adventure":
        colours = _normal_half(record, colours)
    if colours is None:
        faces = record.get("card_faces") or ()
        colours = faces[0].get("colors") if faces else None
    return None if colours is None else frozenset(colours)


def _normal_half(
    record: Mapping, colours: Iterable[str] | None
) -> Iterable[str] | None:
    """An adventure record's normal half's colours: those of its one face whose
    spell types hold no Adventure or Omen (CR 715.2, 720.2). The record's own
    ``colors`` where its faces name no such single face."""
    normal = [
        face
        for face in record.get("card_faces") or ()
        if ALTERNATIVE_SPELL_TYPES.isdisjoint(
            split_type_line(face.get("type_line") or "")[1]
        )
    ]
    if len(normal) != 1:
        return colours
    return normal[0].get("colors", colours)
