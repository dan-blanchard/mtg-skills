"""Labels: named views over the derived links (ADR-0070).

A label is a condition on a link's facts, stated once. It rules on membership
by the rules alone: a card that deals 1 damage to any target is removal. How
much a card does under a commander is the impact number's question, asked only
where a count or an offer is made.

* :func:`removal_links` — the links that take an opponent's permanent off the
  battlefield and leave it off.
* :func:`sweep_links` — those that reach every permanent their filter names.
"""

from __future__ import annotations

from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links

#: Whose permanent a removal link can take: an opponent's, or either side's.
_NOT_ONLY_YOURS: frozenset[str] = frozenset({"theirs", "either"})


def removes(link: DeathLink) -> bool:
    """Whether a link is removal: it can make a permanent an opponent controls
    leave the battlefield (``whose``), by an effect and not as a cost you pay
    (``role``), and the permanent does not come straight back (``back``: a
    blink returns it within the same ability). An exile that lasts until the
    card leaves (Oblivion Ring) is removal while it lasts."""
    return (
        link.whose in _NOT_ONLY_YOURS and link.role != "cost" and link.back != "blink"
    )


def removal_links(card: dict) -> tuple[DeathLink, ...]:
    """The card's removal links (:func:`removes`)."""
    return tuple(link for link in card_leave_links(card) if removes(link))


def sweep_links(card: dict) -> tuple[DeathLink, ...]:
    """The removal links that reach every permanent their filter names."""
    return tuple(link for link in removal_links(card) if link.reach == "all")


def is_removal(card: dict) -> bool:
    return bool(removal_links(card))


def is_sweep(card: dict) -> bool:
    return bool(sweep_links(card))
