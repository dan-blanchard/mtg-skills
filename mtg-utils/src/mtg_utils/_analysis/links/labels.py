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
* :func:`outlet_links` / :func:`card_outlet_links` — the sacrifices of your
  own permanents a card makes you do (a sacrifice outlet).
* :func:`sacrifice_payoff_waits` — the triggers that wait for you to sacrifice
  (a sacrifice payoff).
* :func:`makes_mana` / :func:`ramp_links` — the ways a card's own text makes
  mana or a land available to its controller (the mana family). Nothing reads
  them yet.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mtg_utils._analysis.links.deaths import (
    SACRIFICE_EVENTS,
    DeathLink,
    DeathWait,
    card_leave_links,
    death_waits,
    leave_links,
)
from mtg_utils._analysis.links.impact import (
    Board,
    counted_links,
    link_impact,
    per_use,
)
from mtg_utils._analysis.links.mana import KINDS as MANA_KINDS
from mtg_utils._analysis.links.mana import ManaLink, card_mana_links

if TYPE_CHECKING:  # pragma: no cover
    from mtg_utils._card_ir.crosswalk import ConceptTree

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


#: The permanent types the impact number counts or the rows leave out.
_COUNTED_OR_LEFT_OUT: frozenset[str] = frozenset({"Creature", "Land"})


def takes_another_permanent(card: dict) -> bool:
    """Whether a removal link of the card takes outright a permanent that is
    no creature and no land (damage to a planeswalker or a battle aside): the
    removal the number does not count yet. A link that can also name a
    creature counts ("Destroy target permanent" — Vindicate; Beast Within),
    as one that cannot does (Disenchant)."""
    return any(
        bool(set(link.types) - _COUNTED_OR_LEFT_OUT)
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


def makes_you_sacrifice(link: DeathLink) -> bool:
    """Whether a link is a sacrifice outlet: a sacrifice (CR 701.21a: "its
    controller moves it from the battlefield directly to its owner's
    graveyard") of another permanent of yours, chosen from what you control
    rather than only the tokens the card made (mobilize's, encore's), and of
    something other than lands alone (a land sacrifice is
    ``land_sacrifice_makers``'). The card sacrificing only itself (``self``,
    Sakura-Tribe Elder) is its own signal; another player's sacrifice
    (``theirs``, ``either`` — Diabolic Edict, Fleshbag Marauder) is an edict.

    Membership is the strict reading of the card's own text: an activation cost
    (Viscera Seer), a spell's additional or alternative cost (Bone Splinters,
    Flare of Cultivation; CR 601.2f, 118.9), a keyword's own sacrifice
    (exploit, emerge, devour, casualty), a sacrifice a trigger forces on you
    (Lord of the Pit's upkeep), the end-step sacrifice of a creature it lends
    you (Slave of Bolas), and a sacrifice in an ability the card hands out
    (Goldspan Dragon's Treasures) are all in. How much one matters is the
    impact number's question."""
    return (
        link.route == "sacrifice"
        and link.whose == "yours"
        and not link.tokens_only
        and bool(link.types)
        and not _lands_only(link)
    )


def outlet_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's sacrifice-outlet links (:func:`makes_you_sacrifice`) — the
    read the ``sacrifice_outlets`` lane emits on."""
    return tuple(link for link in leave_links(tree) if makes_you_sacrifice(link))


def card_outlet_links(card: dict) -> tuple[DeathLink, ...]:
    """The card's sacrifice-outlet links over every face
    (:func:`makes_you_sacrifice`)."""
    return tuple(link for link in card_leave_links(card) if makes_you_sacrifice(link))


def is_sacrifice_outlet(card: dict) -> bool:
    return bool(card_outlet_links(card))


#: Who can get what a mana link makes for it to count as the card's
#: controller's: you, every player (you among them — Mana Flare), or a player
#: the card picks or the controller of an object it names, who can be you
#: (Prismari Command's "target player creates a Treasure"; Wild Growth's
#: enchanted land). Only another player's (a gift of a Treasure, Generous
#: Plunderer's second Treasure) is not.
_CAN_BE_YOURS: frozenset[str] = frozenset({"yours", "each", "either"})


def makes_mana(link: ManaLink) -> bool:
    """Whether a mana link is in the mana family's label (Dan's definition,
    2026-11-28): the card's own text can put mana into its controller's pool
    (CR 106.3: a spell or ability "instructs a player to add that mana"), a
    token that does (a Treasure, CR 111.10a), a land onto its battlefield (CR
    305.4: a put is not a land play), or an extra land play beyond the one a
    turn (CR 305.2). Membership asks only whether it can: a filter that adds
    no more than it asks (Prophetic Prism, ``net`` 0), firebending's mana that
    lasts until end of combat (``lasts``), restricted mana and a land's own
    mana are all in, and the conditions a template row puts on them are that
    row's (net mana, main-phase mana, lands in the land row)."""
    return link.kind in MANA_KINDS and link.whose in _CAN_BE_YOURS


def ramp_links(card: dict) -> tuple[ManaLink, ...]:
    """The card's links in the mana family's label (:func:`makes_mana`)."""
    return tuple(link for link in card_mana_links(card) if makes_mana(link))


def pays_off_your_sacrifice(wait: DeathWait) -> bool:
    """Whether a wait is a sacrifice payoff: it waits for a sacrifice, and one
    of yours can set it off (``yours``, ``self``, or any player's — Mayhem
    Devil). A trigger watching only an opponent's sacrifice (Malik, Grim
    Manipulator) rewards your edicts instead."""
    return wait.event in SACRIFICE_EVENTS and wait.whose != "theirs"


def sacrifice_payoff_waits(tree: ConceptTree) -> tuple[DeathWait, ...]:
    """One tree's sacrifice-payoff waits (:func:`pays_off_your_sacrifice`) — the
    read the ``sacrifice_payoffs`` lane emits on."""
    return tuple(wait for wait in death_waits(tree) if pays_off_your_sacrifice(wait))
