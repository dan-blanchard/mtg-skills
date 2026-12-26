"""An opponent's creature phased out: away for one round, never a removal for good.

What is phased out is treated as though it does not exist (CR 702.26b) and phases in as
its controller's next untap step begins (CR 502.1): of the turns the creature would have
stayed, one. So the creatures such a spell takes are the removal number's own for a kill
of the same speed and target, less those its own line exiles instead ("If that permanent
is black, exile it instead"), times the share of a creature's turns that one round is
(``impact.kept_away``). The link is built here and not with ``deaths.card_leave_links``:
whoever reads what makes a creature leave finds none that comes back in a round.
A spell's alone; an ability's (a planeswalker's) keeps its word.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.choices import option_of
from mtg_utils._analysis.links.deaths import ability_key
from mtg_utils._analysis.links.life import _unit_way
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.crosswalk.reads import effect_targets, iter_typed_nodes
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:
    from collections.abc import Iterator

    from mtg_utils._analysis.links.deaths import DeathLink
    from mtg_utils._analysis.links.impact import Board

_PHASE_OUT = "PhaseOut"


def _takes_theirs(target: object) -> bool:
    """Whether a target is a creature an opponent controls, alone or among the kinds it
    may be ("target creature or planeswalker an opponent controls")."""
    return any(
        getattr(filt, "controller", None) == "Opponent"
        and "Creature" in (getattr(filt, "type_filters", None) or ())
        for filt in (target, *(getattr(target, "filters", None) or ()))
    )


def _links(card: dict) -> Iterator[DeathLink]:
    for tree in trees_for(dict(card)):
        for index, unit in enumerate(tree.units):
            if _unit_way(tree, unit).delivery != "spell":
                continue
            for node in iter_typed_nodes(unit.node):
                target = getattr(node, "target", None)
                if (
                    tag_of(node) == _PHASE_OUT
                    and _takes_theirs(target)
                    and effect_targets(unit.node, node, unit)
                ):
                    yield replace(
                        im.PLAIN_KILL,
                        card=tree.name,
                        route="move",
                        rule="CR 702.26b",
                        verb=_PHASE_OUT,
                        to=im.PHASED_OUT,
                        targeted=True,
                        unit_index=index,
                        ability=ability_key(tree, index, unit),
                        option=option_of(tree, unit, node=node),
                    )


def phased_links(card: dict) -> tuple[DeathLink, ...]:
    """The creatures of an opponent ``card`` phases out as it resolves."""
    return tuple(_links(card))


def link_away(card: dict, link: DeathLink, board: Board) -> float:
    """The creatures ``link`` takes for a round, in creatures removed: those it could
    take, less those the same ability takes for good, times one round's share."""
    whole = abs(im.card_link_impact(card, link, board, "theirs"))
    instead = sum(
        abs(im.card_link_impact(card, other, board, "theirs"))
        for other in im.counted_links(card, share=im.side_share("theirs"))
        if other.ability == link.ability and other.whose == "theirs"
    )
    return max(0.0, whole - instead) * im.kept_away(card, link, board)


def away(card: dict, board: Board) -> float:
    """Every creature ``card`` phases out for a round, in creatures removed."""
    return sum(link_away(card, link, board) for link in phased_links(card))


__all__ = ["away", "link_away", "phased_links"]
