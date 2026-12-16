"""The body of a printed creature card: the facts its presence is read from
(ADR-0070's amendment "the body presence of a creature card"; the design
``drafts/design-body-slices.md`` section 3), by structure off the card's front
face (CR 712.8a: a transforming card has only its front face's characteristics
until it turns over), through existing reads: whether that face is a creature
(``ConceptTree.is_type``), a Vehicle (its subtype), its printed power and
toughness as integers (``ConceptTree.power`` / ``toughness``: ``None`` for a
``*`` or X size), and flying and reach among its printed keywords
(``ConceptTree.card_keywords``, compared by ``reads.normalised_keyword_name``).
A star or X size, a printed toughness of 0 (the counters family's), a Vehicle
(slice 7: its rent times the share of its own turns it is crewed) and a front
face that is no creature (slice 7) have no presence, and say why
(:attr:`CreatureBody.unread`). Facts, never a verdict; the number is
``links.body_presence``. A made token's body is not read here (slice 5: the
token count's ``BodyLink``)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.card_reads import card_read
from mtg_utils._card_ir.crosswalk.reads import normalised_keyword_name
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk import ConceptTree

#: The printed keywords that choose a kind (the measurement's evasion classes).
_FLYING = "flying"
_REACH = "reach"


@dataclass(frozen=True)
class CreatureBody:
    """A printed creature card's body facts, by structure. ``unread`` names why
    a creature card has no presence here (``""`` when it has one); ``creature``
    is False for a card whose front face is no creature (no body)."""

    creature: bool = False
    vehicle: bool = False
    power: int | None = None
    toughness: int | None = None
    flying: bool = False
    reach: bool = False
    unread: str = ""

    @property
    def size(self) -> int | None:
        """Printed power plus toughness, ``None`` where either is unread."""
        if self.power is None or self.toughness is None:
            return None
        return self.power + self.toughness


#: Why a card has no presence: its front face is no creature (no body).
NOT_A_CREATURE = "not a creature"
#: A front face that is no creature but a Vehicle (slice 7: crewed turns).
VEHICLE = "vehicle"
#: A ``*`` or X power or toughness (no characteristic-defining amount read).
STAR_SIZE = "star or X size"
#: A printed toughness of 0 (the counters family's).
TOUGHNESS_ZERO = "toughness 0"
#: No phase tree for the card.
NO_TREES = "no trees"


def _front_tree(card: dict) -> ConceptTree | None:
    """The tree of the card's front face (its first face's name), or its one
    tree when the record has no faces."""
    trees = trees_for(card)
    if not trees:
        return None
    faces = card.get("card_faces") or ()
    if not faces:
        return trees[0]
    front = str(faces[0].get("name") or "").strip().casefold()
    return next((t for t in trees if t.name.strip().casefold() == front), None)


@card_read("creature_body")
def card_body(card: dict) -> CreatureBody:
    """The printed body of ``card``'s front face (:class:`CreatureBody`)."""
    tree = _front_tree(card)
    if tree is None:
        return CreatureBody(unread=NO_TREES)
    vehicle = "Vehicle" in tree.card_subtypes
    if not tree.is_type("Creature"):
        return CreatureBody(
            vehicle=vehicle, unread=VEHICLE if vehicle else NOT_A_CREATURE
        )
    keywords = {normalised_keyword_name(k) for k in tree.card_keywords}
    body = CreatureBody(
        creature=True,
        vehicle=vehicle,
        power=tree.power,
        toughness=tree.toughness,
        flying=_FLYING in keywords,
        reach=_REACH in keywords,
    )
    if body.size is None:
        return replace(body, unread=STAR_SIZE)
    if body.toughness == 0:
        return replace(body, unread=TOUGHNESS_ZERO)
    return body
