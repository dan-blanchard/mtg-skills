"""Labels: named views over the derived links (ADR-0070).

A label is a condition on a link's facts, stated once. It rules on membership
by the rules alone: a card that deals 1 damage to any target is removal. How
much a card does under a commander is the impact number's question, asked only
where a count or an offer is made.

* :func:`removal_links` — the links that take an opponent's permanent off the
  battlefield and leave it off.
* :func:`sweep_links` — those that reach every permanent their filter names.
* :func:`removes_for_a_row`, :func:`sweeps_for_a_row` — what a template row
  counts: the label, where the impact number reaches the row's line.
"""

from __future__ import annotations

from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links
from mtg_utils._analysis.links.impact import (
    Board,
    counted_links,
    link_impact,
    per_use,
)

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


#: A removal card counts toward a template row when it is more likely than not
#: to take a permanent in a game (Dan's decision, 2026-11-28: "expected to
#: remove at least one opposing permanent" read as a line a single-use spell
#: can meet).
ROW_LINE = 0.5


def _lands_only(link: DeathLink) -> bool:
    """Whether a link takes lands and nothing else. Land destruction is
    removal by the label, and counts toward no template row (Dan's decision,
    2026-11-28): a deck's removal and board-wipe counts are not met by taking
    lands."""
    return bool(link.types) and set(link.types) <= {"Land"}


def sweeps(link: DeathLink) -> bool:
    """Whether a removal link is a sweep: it reaches every permanent its
    filter names, or makes every player it names sacrifice ("each opponent
    sacrifices a creature" takes one from each)."""
    return removes(link) and (link.reach == "all" or link.each_player)


#: A sweep counts toward the board-wipe row when one use is expected to take
#: at least this many opposing creatures (Dan's decision, 2026-11-28): a wipe
#: and a one-sided wipe do, "each opponent sacrifices a creature" does across
#: three opponents, flyers only or one creature type does not.
WIPE_LINE = 2.0


def sweeps_for_a_row(card: dict, board: Board) -> bool:
    """Whether a card counts toward the board-wipe row on ``board``: a sweep
    of permanents that are no creatures (all artifacts, all enchantments)
    counts by the label alone until boards of other permanents are measured,
    lands excepted (:func:`_lands_only`); a sweep of creatures counts where
    one use takes the board's line (``Board.wipe_line``; :data:`WIPE_LINE` in
    Commander) of the opponents' or more."""
    links = [link for link in counted_links(card) if sweeps(link)]
    if any(
        sweeps(link) and not link.creature and not _lands_only(link)
        for link in card_leave_links(card)
    ):
        return True
    return any(
        round(per_use(link, board, "theirs"), 2) >= board.wipe_line for link in links
    )


def creature_removals(card: dict, board: Board) -> float:
    """How many opposing creatures a card is expected to remove over a game
    it is seen in: the best of its removal links (``impact.link_impact``)."""
    mana_value = float(card.get("cmc") or 0)
    return max(
        (
            link_impact(link, mana_value, board, "theirs")
            for link in counted_links(card)
            if removes(link)
        ),
        default=0.0,
    )


#: Damage to a planeswalker or a battle: a removal route by the rules, and
#: no sure removal of one (a Shock rarely finishes a planeswalker).
_DAMAGE_TO_ANOTHER_PERMANENT: frozenset[str] = frozenset({"loyalty", "defense"})


def takes_another_permanent(card: dict) -> bool:
    """Whether a removal link of the card takes a permanent that is no
    creature and no land outright (damage to a planeswalker or a battle
    aside): the removal the number does not count yet."""
    return any(
        not link.creature
        and not _lands_only(link)
        and link.route not in _DAMAGE_TO_ANOTHER_PERMANENT
        for link in removal_links(card)
    )


def removes_for_a_row(card: dict, board: Board) -> bool:
    """Whether a card counts toward the removal row on ``board``: one of its
    removal links takes a permanent that is no creature (counted by the label
    alone until boards of other permanents are measured; lands excepted,
    :func:`_lands_only`), or its impact on
    opposing creatures reaches the board's line (``Board.removal_line``;
    :data:`ROW_LINE` in Commander). A blink is no removal, and a
    cost you pay is none."""
    links = removal_links(card)
    if any(not link.creature and not _lands_only(link) for link in links):
        return True
    mana_value = float(card.get("cmc") or 0)
    # To two places: a kill under a stated condition is half of a near-certain
    # one (0.4997 in Commander), and Dan's line counts it.
    return any(
        round(link_impact(link, mana_value, board, "theirs"), 2) >= board.removal_line
        for link in counted_links(card)
        if removes(link)
    )


def is_sweep(card: dict) -> bool:
    return bool(sweep_links(card))
