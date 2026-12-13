"""A put "from among the milled cards" is read as the card says (ADR-0070's
amendment "a put from among the milled cards is read as the card says"; the
owner's "Merge now, fix next" of 2026-12-14). Real cards only
(``mtg_utils.testkit``).

Lluwen, Imperfect Naturalist: "When Lluwen enters, mill four cards, then you
may put a creature or land card from among the milled cards on top of your
library." The correction layer writes the put in the form phase types for
Dredger's Insight's "an artifact, creature, or land card from among the milled
cards": a tracked set of the mill's cards. To mill is to put cards from the
top of a library into that player's graveyard (CR 701.17a), so the card put is
a card in its owner's graveyard; but it was in the library when the ability
began, so the put is no recursion and asks no other card to fill the
graveyard."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.commander_need import commander_needs
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.need_model import satisfies
from mtg_utils._analysis.need_reads import _takes_from_your_graveyard
from mtg_utils._card_ir.crosswalk import (
    iter_typed_nodes,
    milled_set,
    tag_of,
    zone_change_origins,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.formats import FORMATS
from mtg_utils.testkit import test_card, test_signals

LLUWEN = "Lluwen, Imperfect Naturalist"


def _id(value: object) -> str:
    """A parametrized case's id: a board by its name, anything else as is."""
    return getattr(value, "name", None) or str(value)


def _put(name: str, tag: str) -> tuple[object, object]:
    """The ability root and the one ``tag`` node of the card's trees."""
    (found,) = [
        (unit.node, node)
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == tag
    ]
    return found


@pytest.mark.parametrize(
    ("name", "tag"),
    [(LLUWEN, "PutAtLibraryPosition"), ("Dredger's Insight", "ChangeZone")],
)
def test_a_tracked_set_of_milled_cards_is_in_the_graveyard(name, tag):
    # The shared read: the cards of a tracked set an earlier mill of the chain
    # made are where the mill put them, a graveyard (CR 701.17a). Only given
    # the ability's root: without it, the filter's own zone (none) as before,
    # so no other reader of a zone change's origin moves.
    root, node = _put(name, tag)
    mill = milled_set(root, node)
    assert tag_of(mill) == "Mill"
    assert zone_change_origins(node, root) == ("Graveyard",)
    assert zone_change_origins(node) == ()


@pytest.mark.parametrize("name", ["Dimir Machinations", "Scroll Rack"])
def test_a_tracked_set_of_no_mill_into_a_graveyard_is_no_milled_set(name):
    # Dimir Machinations: "Look at the top three cards of target player's
    # library. Exile any number of those cards ...": the cards looked at, no
    # mill. Scroll Rack: phase labels its library-hand swap ``Mill`` with
    # another destination, which is no mill.
    sets = [
        (unit.node, node)
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
        if tag_of(getattr(node, "target", None))
        in ("TrackedSet", "TrackedSetFiltered", "ExiledBySource")
    ]
    assert sets
    for root, node in sets:
        assert milled_set(root, node) is None
        assert zone_change_origins(node, root) == zone_change_origins(node)


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=_id)
def test_lluwen_puts_one_of_its_own_milled_cards_on_top(board):
    # One card a later draw finds (a ``select`` from your graveyard), yours by
    # the mill's own player (your library milled): the same link and number as
    # Glowspore Shaman's "you may put a land card from your graveyard on top of
    # your library" (0.2069 / 0.2146 / 0.2182 on the three boards).
    card = test_card(LLUWEN)
    ((route, whose, zone, amount),) = [
        (link.route, link.whose, link.from_zone, link.amount)
        for link in draw_links(card)
    ]
    assert (route, whose, zone, amount) == ("select", "yours", "Graveyard", 1)
    assert cards_gained(card, board) == pytest.approx(
        cards_gained(test_card("Glowspore Shaman"), board)
    )
    assert cards_gained(card, board) > 0


def test_lluwen_stacks_the_top_of_your_library_from_your_graveyard():
    # The ``topdeck_stack`` lane reads the milled set through the shared read:
    # your own library milled, so your library stacked, from your graveyard.
    keys = {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(LLUWEN)}
    assert {"topdeck_stack|you|", "topdeck_stack|you|graveyard"} <= keys


def test_lluwen_is_no_creature_recursion():
    # The lane's own decision: a recursion returns a creature card that was
    # already in a graveyard (Volrath's Stronghold, Haunted Crossroads); the
    # card Lluwen puts was in the library when the ability began. The lane
    # reads ``graveyard_recursion``, the put's own filter's ``InZone``, and a
    # tracked set's filter names none.
    keys = {s.key for s in test_signals(LLUWEN)}
    assert "creature_recursion" not in keys


@pytest.mark.parametrize("fmt", ["commander", "historic_brawl"])
def test_lluwen_asks_no_cards_reaching_your_graveyard(fmt):
    # The put picks only among the four cards Lluwen itself milled, so no
    # other card's milling, discard or sacrifice feeds it: no "Creature Land
    # cards reaching your graveyard" need (it was the commander's first need
    # on both boards). The need reads the put's own filter's ``InZone``
    # (``need_builders._graveyard_take_needs``), which a tracked set's filter
    # does not name.
    labels = [
        need.label
        for need in commander_needs([test_card(LLUWEN)], BOARDS[FORMATS[fmt].board])
    ]
    assert "Creature Land cards reaching your graveyard" not in labels


# ADR-0070's amendment "a put of milled cards is a card leaving your graveyard":
# the commander need "cards leaving your graveyard" (Quintorius, History
# Chaser's "Whenever one or more cards leave your graveyard") is fed by a card
# that moves cards a mill of its own put into your graveyard (CR 701.17a;
# 701.17c: "An effect that refers to a milled card can find that card in the
# zone it moved to from the library").
_LEAVING = "cards leaving your graveyard"


def _leave_need() -> object:
    (need,) = [
        n
        for n in commander_needs([test_card("Quintorius, History Chaser")])
        if n.label == _LEAVING
    ]
    return need


@pytest.mark.parametrize(
    "name",
    [
        # "mill four cards, then you may put a creature or land card from
        # among the milled cards on top of your library"
        LLUWEN,
        # "mill four cards. You may put an artifact, creature, or land card
        # from among the milled cards into your hand"
        "Dredger's Insight",
        # "{T}: Mill a card. You may play that card this turn.": a play moves
        # the card to the stack (CR 601.2a) or the battlefield (CR 116.2a)
        "Ark of Hunger",
        # "each player mills four cards. Put a creature card with an even mana
        # value from among the milled cards onto the battlefield under your
        # control": your own library is milled too
        "Gyruda, Doom of Depths",
    ],
)
def test_a_move_of_your_milled_cards_supplies_cards_leaving_your_graveyard(name):
    card = test_card(name)
    assert _takes_from_your_graveyard(card)
    assert satisfies(card, _leave_need())


@pytest.mark.parametrize(
    "name",
    [
        # "When this creature enters or dies, mill three cards.": a self-mill
        # that takes nothing back fills the graveyard and takes nothing out
        "Stitcher's Supplier",
        # "reveal the top four cards of your library. You may put a land card
        # from among them into your hand. Put the rest into your graveyard.":
        # the card taken never reached the graveyard
        "Satyr Wayfinder",
    ],
)
def test_a_mill_or_dig_with_no_take_from_the_graveyard_supplies_nothing(name):
    card = test_card(name)
    assert not _takes_from_your_graveyard(card)
    assert not satisfies(card, _leave_need())


def test_a_take_of_an_opponents_milled_cards_leaves_their_graveyard():
    # The Cyber-Controller: "each opponent mills X cards. Put all creature
    # cards milled this way onto the battlefield face down under your
    # control." Phase types the put's origin, the graveyard; the cards are an
    # opponent's, from their graveyard (CR 701.17a), so none leaves yours.
    assert not _takes_from_your_graveyard(test_card("The Cyber-Controller"))
