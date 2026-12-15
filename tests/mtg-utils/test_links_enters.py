"""The enters family's links (ADR-0070's amendment "the enters family's links"):
one :class:`EnterLink` per way a card's own text puts a card onto the battlefield
without casting it, read on real cards from the testkit. Nothing reads them yet."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.enters import (
    EFFECT_READS,
    NO_ENTER_EFFECTS,
    RULE,
    UNREAD_ENTER_EFFECTS,
    EnterLink,
    card_enter_links,
)
from mtg_utils._analysis.links.labels import (
    begins_in_play,
    cheats_in,
    reanimates,
    returns_itself,
)
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._card_ir.crosswalk.reads import graveyard_recursion
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

_VIEWS = (reanimates, returns_itself, cheats_in, begins_in_play)


def _links(name: str) -> tuple[EnterLink, ...]:
    return card_enter_links(test_card(name))


def _one(name: str) -> EnterLink:
    (link,) = _links(name)
    return link


def _views(link: EnterLink) -> set[str]:
    return {f.__name__ for f in _VIEWS if f(link)}


def test_every_phase_effect_is_classified():
    """phase's ``Effect`` enum is closed: each variant is read as a put, is known
    to put a card by a way not read yet, or puts none. A new variant fails here
    until classified."""
    tables = [set(EFFECT_READS), set(UNREAD_ENTER_EFFECTS), set(NO_ENTER_EFFECTS)]
    for i, one in enumerate(tables):
        for other in tables[i + 1 :]:
            assert not one & other
    assert set().union(*tables) == set(EFFECT_VARIANTS)
    assert RULE == "CR 110.2a"


def test_reanimate_puts_a_creature_from_any_graveyard_under_your_control():
    """ "Put target creature card from a graveyard onto the battlefield under your
    control." (CR 110.2a)."""
    link = _one("Reanimate")
    assert (link.from_zone, link.zone_whose, link.under) == ("graveyard", "any", "you")
    assert link.creature
    assert link.targeted
    assert link.with_effects == ("LoseLife",)
    assert _views(link) == {"reanimates"}


def test_a_card_returning_itself_from_its_graveyard():
    """ "Whenever a land you control enters, you may return this card from your
    graveyard to the battlefield." (CR 400.7: a new object)."""
    link = _one("Bloodghast")
    assert link.itself
    assert (link.from_zone, link.zone_whose) == ("graveyard", "yours")
    assert link.optional
    assert _views(link) == {"returns_itself"}


def test_whose_graveyard_by_the_shared_read():
    """ "Return any number of target Ally creature cards … from your graveyard":
    whose graveyard by ``reads.graveyard_recursion(whoever=True)`` (its owner
    reading), not the filter's controller."""
    link = _one("March from the Tomb")
    assert link.zone_whose == "yours"


def test_a_return_of_itself_from_where_its_trigger_works():
    """ "At the beginning of your upkeep, if this card is in your graveyard, you
    may exile a black creature card other than this card from your graveyard.
    If you do, return this card to the battlefield.": the move names no origin;
    the trigger works from the graveyard."""
    link = _one("Ichorid")
    assert link.itself
    assert link.from_zone == "graveyard"


def test_a_cheat_from_the_hand():
    """ "put any number of creature cards from your hand onto the battlefield."."""
    link = _one("Ghalta, Stampede Tyrant")
    assert (link.from_zone, link.count) == ("hand", "any_number")
    assert _views(link) == {"cheats_in"}


def test_a_put_from_another_players_library_is_no_cheat():
    """ "The owner of target permanent shuffles it into their library, then reveals
    the top card of their library. If it's a permanent card, they put it onto
    the battlefield.": that player's library, not yours."""
    link = _one("Chaos Warp")
    assert link.zone_whose == "any"
    assert not cheats_in(link)


def test_a_leyline_begins_the_game_in_play():
    """CR 103.6a: "you may begin the game with it on the battlefield"."""
    link = _one("Leyline of Sanctity")
    assert link.itself
    assert link.delivery == "begin_game"
    assert _views(link) == {"begins_in_play"}


def test_a_return_of_the_cards_own_exile():
    """ "put all creature cards exiled with Gisa onto the battlefield under your
    control. They gain decayed." (CR 607.2a: linked abilities)."""
    link = _one("Gisa, Glorious Resurrector")
    assert (link.from_zone, link.named_by, link.count) == ("exile", "linked", "all")
    assert link.grants == ("Decayed",)


def test_a_search_of_the_library_and_graveyard():
    """ "Search your library and/or graveyard for a creature card with mana value X
    or less and put it onto the battlefield."."""
    link = _one("Finale of Devastation")
    assert link.from_zone == "graveyard+library"
    assert link.zone_whose == "yours"
    assert link.named_by == "found"
    assert link.narrowed == ("Cmc:LE:X",)
    assert _views(link) == {"reanimates", "cheats_in"}


def test_a_stay_that_ends_with_the_turn():
    """Whip of Erebos: "It gains haste. Exile it at the beginning of the next end
    step."."""
    link = _one("Whip of Erebos")
    assert link.grants == ("Haste",)
    assert link.lasts == "ChangeZone"


def test_a_put_under_another_players_control():
    """ "each opponent may put a creature card from their hand onto the
    battlefield" (CR 110.2a: under the player who puts it)."""
    link = _one("Hunted Wumpus")
    assert (link.under, link.zone_whose) == ("other", "theirs")
    assert not _views(link)


@pytest.mark.parametrize(
    ("name", "under", "count"),
    [("Living Death", "each", "all"), ("Replenish", "you", "all")],
)
def test_a_mass_return(name, under, count):
    link = _one(name)
    assert (link.under, link.count) == (under, count)


@pytest.mark.parametrize("name", ["Ephemerate", "Aetherling"])
def test_a_blink_is_the_leave_familys_not_a_link(name):
    """An exile the same ability returns (the leave links' ``back``)."""
    assert _links(name) == ()


def test_a_land_put_is_the_mana_familys():
    """ "Return all land cards from your graveyard to the battlefield tapped."
    (CR 305.4): the mana family's land put, no enter link."""
    assert _links("Splendid Reclamation") == ()
    assert card_mana_links(test_card("Splendid Reclamation"))


def test_graveyard_recursion_reads_as_before_unless_asked_whoever():
    """The shared read's callers see today's result; ``whoever`` adds the facts."""
    (tree,) = trees_for(test_card("Reanimate"))
    node = tree.units[0].effects[0].node
    plain = graveyard_recursion(node)
    asked = graveyard_recursion(node, whoever=True)
    assert plain is not None
    assert (plain.dest, plain.whose, plain.under_you) == ("battlefield", "", True)
    assert asked is not None
    assert (asked.whose, asked.under_you) == ("any", True)
