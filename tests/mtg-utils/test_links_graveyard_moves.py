"""The graveyard-moves family (ADR-0070's amendment "the graveyard-moves family: its
links and its number"): one :class:`GraveyardLink` per way a card's own text moves
cards out of a graveyard to exile or a library, or keeps them from one, and its
number in cards, read on real cards from the testkit. Nothing reads them yet."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.graveyard_impact import graveyard_cards_moved
from mtg_utils._analysis.links.graveyard_moves import (
    EFFECT_READS,
    NO_GRAVEYARD_EFFECTS,
    UNREAD_GRAVEYARD_EFFECTS,
    GraveyardLink,
    card_graveyard_links,
)
from mtg_utils._analysis.links.impact import (
    BOARDS,
    printed_value,
    stays_as,
    turn_weights,
)
from mtg_utils._analysis.links.labels import (
    exiles_own_graveyard,
    hates_graveyards,
    refills_library,
)
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils.testkit import test_card

COMMANDER = BOARDS["commander"]
BRAWL = BOARDS["brawl"]


def _links(name: str) -> tuple[GraveyardLink, ...]:
    return card_graveyard_links(test_card(name))


def _one(name: str) -> GraveyardLink:
    (link,) = _links(name)
    return link


def test_every_phase_effect_is_classified():
    tables = [
        set(EFFECT_READS),
        set(UNREAD_GRAVEYARD_EFFECTS),
        set(NO_GRAVEYARD_EFFECTS),
    ]
    for i, one in enumerate(tables):
        for other in tables[i + 1 :]:
            assert not one & other
    assert set().union(*tables) == set(EFFECT_VARIANTS)


def test_a_whole_target_players_graveyard():
    """ "When this land enters, exile target player's graveyard.": a whole
    graveyard, read as an opponent's; its size on the turn it enters, in the
    hand range (a land played between turns 3 and 7: 1.04 cards a round)."""
    link = _one("Bojuka Bog")
    assert (link.zone_whose, link.reach, link.to) == ("target_player", "all", "exile")
    assert hates_graveyards(link)
    got = graveyard_cards_moved(test_card("Bojuka Bog"), COMMANDER)
    assert 2.6 < got.theirs < 6.2
    assert got.yours == got.everyone == 0


def test_a_one_shot_single_card_exile():
    """ "Exile target card from a graveyard. Draw a card.": one card in the games
    that cast it (0.80 to 0.90 of them), at the delivered share (0.95)."""
    got = graveyard_cards_moved(test_card("Cremate"), COMMANDER)
    assert 0.76 < got.theirs < 0.855


def test_a_repeatable_tap_exile():
    """ "{T}: Exile target card from a graveyard.": a card each turn it is out."""
    link = _links("Ghost Vacuum")[0]
    assert link.repeatable
    assert link.tap
    got = graveyard_cards_moved(test_card("Ghost Vacuum"), COMMANDER)
    assert 1.5 < got.theirs < 3.5


def test_a_continuing_replacement_counts_what_would_have_arrived():
    """ "If a card would be put into an opponent's graveyard from anywhere, exile
    it instead." (CR 614.6): the cards reaching each opponent's graveyard a
    round, each round it is out."""
    card = test_card("Leyline of the Void")
    link = _one("Leyline of the Void")
    assert (link.event, link.zone_whose, link.per_player) == (
        "never_reaches",
        "theirs",
        True,
    )
    out = sum(
        w for _t, w in turn_weights(printed_value(card), COMMANDER, stays_as(card))
    )
    flow = COMMANDER.graveyard_per_turn[0]
    got = graveyard_cards_moved(card, COMMANDER)
    assert got.theirs == pytest.approx(flow * COMMANDER.opponents * out)


def test_a_creature_replacement_reads_the_deaths_flow():
    """ "If a creature an opponent controls would die, exile it instead.": a
    player's creatures dying a round (``Board.your_deaths``), not every card."""
    card = test_card("Gisa, Glorious Resurrector")
    out = sum(
        w for _t, w in turn_weights(printed_value(card), COMMANDER, stays_as(card))
    )
    got = graveyard_cards_moved(card, COMMANDER)
    assert got.theirs == pytest.approx(
        COMMANDER.your_deaths[0] * COMMANDER.opponents * out
    )


def test_each_opponent_and_your_own():
    """ "{T}: Each opponent exiles a card from their graveyard. You may exile a card
    from your graveyard.": THEIRS over the opponents, YOURS apart."""
    got = graveyard_cards_moved(test_card("S.S. Botany Bay"), COMMANDER)
    assert got.theirs == pytest.approx(got.yours * COMMANDER.opponents)
    got = graveyard_cards_moved(test_card("S.S. Botany Bay"), BRAWL)
    assert got.theirs == pytest.approx(got.yours)


def test_rest_in_peace_exiles_all_graveyards_and_keeps_cards_from_them():
    events = sorted(link.event for link in _links("Rest in Peace"))
    assert events == ["leaves", "never_reaches"]
    got = graveyard_cards_moved(test_card("Rest in Peace"), COMMANDER)
    assert got.everyone > 0
    assert got.theirs == got.yours == 0


def test_a_cost_exile_from_your_graveyard_is_no_link():
    """Delve (CR 702.66a: "you may exile a card from your graveyard rather than
    pay that mana"): the record's payment."""
    assert _links("Treasure Cruise") == ()


def test_exiling_your_own_graveyard_for_a_play():
    link = _one("Mizzix's Mastery")
    assert link.zone_whose == "yours"
    assert link.what == ("Instant", "Sorcery")
    assert "CastCopyOfCard" in link.then
    assert exiles_own_graveyard(link)
    assert not hates_graveyards(link)


def test_a_graveyard_shuffled_back_into_a_library():
    """ "When this card is put into your graveyard from your library, shuffle your
    graveyard into your library.": once a copy (CR 400.7)."""
    link = _links("Gaea's Blessing")[1]
    assert (link.zone_whose, link.reach, link.to) == ("yours", "all", "library")
    assert refills_library(link)
    assert not link.repeatable


def test_its_owners_graveyard_on_its_own_trigger_is_yours():
    """ "When Emrakul is put into a graveyard from anywhere, its owner shuffles
    their graveyard into their library" (CR 400.3)."""
    link = _one("Emrakul, the Aeons Torn")
    assert link.zone_whose == "yours"
    assert refills_library(link)
