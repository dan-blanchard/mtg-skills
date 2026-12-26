"""The graveyard-moves family (ADR-0070's amendment "the graveyard-moves family: its
links and its number"): one :class:`GraveyardLink` per way a card's own text moves
cards out of a graveyard to exile or a library, or keeps them from one, and its
number in cards, read on real cards from the testkit. Nothing reads them yet."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from mtg_utils._analysis.links.graveyard_impact import (
    NO_FLOW,
    THEIR_COST,
    graveyard_cards_moved,
    graveyard_size,
    link_moved,
)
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
from mtg_utils._analysis.links.life_impact import chance, uses
from mtg_utils._card_ir.mirror import EFFECT_VARIANTS
from mtg_utils._card_ir.oracle.slots import OUR_EFFECTS
from mtg_utils.testkit import test_card

if TYPE_CHECKING:
    from mtg_utils._analysis.links.life import LifeLink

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
    assert set().union(*tables) == {*EFFECT_VARIANTS, *OUR_EFFECTS}


def test_a_whole_target_players_graveyard():
    """ "When this land enters, exile target player's graveyard.": a whole
    graveyard, read as an opponent's; its size on the turn it enters, in the
    hand range (a land played between turns 3 and 7: 1.04 cards a round)."""
    link = _one("Bojuka Bog")
    assert (link.zone_whose, link.reach, link.to) == ("target_player", "all", "exile")
    assert hates_graveyards(link)
    got = graveyard_cards_moved(test_card("Bojuka Bog"), COMMANDER)
    assert 2.6 < got.theirs < 6.2
    assert got.yours == 0


def test_a_one_shot_single_card_exile():
    """ "Exile target card from a graveyard. Draw a card.": one card in the games
    that cast it (0.80 to 0.90 of them), at the delivered share (0.95)."""
    got = graveyard_cards_moved(test_card("Cremate"), COMMANDER)
    assert 0.650 < got.theirs < 0.731  # repinned: hold's level (slice H)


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
    # every graveyard's: theirs over the opponents plus yours (G181, offer 2)
    assert got.yours > 0
    assert got.theirs == pytest.approx(got.yours * COMMANDER.opponents)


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


def test_each_opponents_whole_graveyard_reaches_every_opponent():
    # "Exile each opponent's graveyard": every opponent (the review's blocker)
    for name in ("Dauntless Scrapbot", "Soul-Guide Lantern"):
        (whole,) = [link for link in _links(name) if link.reach == "all"]
        assert whole.zone_whose == "theirs"
        assert whole.per_player
    card = test_card("Dauntless Scrapbot")
    (link,) = _links("Dauntless Scrapbot")
    on_commander = graveyard_cards_moved(card, COMMANDER)
    assert on_commander.reach == COMMANDER.opponents
    assert on_commander.theirs == pytest.approx(
        link_moved(link, card, COMMANDER).theirs
    )
    assert on_commander.theirs > 2 * graveyard_cards_moved(card, BRAWL).theirs


@pytest.mark.parametrize(
    "name", ["Soul-Guide Lantern", "Relic of Progenitus", "Scrabbling Claws"]
)
def test_an_ability_that_ends_the_card_is_added_to_the_others(name):
    # the coordinator's G181 on odd offer 5: the others come before it
    card = test_card(name)
    links = _links(name)
    assert len(links) == 2
    got = graveyard_cards_moved(card, COMMANDER)
    added = sum(
        (link_moved(link, card, COMMANDER) for link in links),
        start=type(link_moved(links[0], card, COMMANDER))(),
    )
    assert got.theirs == pytest.approx(added.theirs)
    assert got.yours == pytest.approx(added.yours)


def test_another_players_own_price_is_no_hate_and_no_number():
    # "that player may exile a card from their graveyard. If the player
    # doesn't, creatures they control can't attack you": their graveyard, their
    # price (G181, offer 4)
    link = _one("Web of Inertia")
    assert link.zone_whose == "theirs"
    assert link.their_own_cost
    assert not hates_graveyards(link)
    got = graveyard_cards_moved(test_card("Web of Inertia"), COMMANDER)
    assert got.theirs == got.yours == 0
    assert got.left == ((THEIR_COST, "ChangeZone"),)


def test_a_target_players_shuffle_back_can_refill_yours():
    # Gaea's Blessing: an aimed use (theirs in the number) that can refill your
    # own library (G181, offer 1)
    first, second = _links("Gaea's Blessing")
    assert first.zone_whose == "target_player"
    assert first.may_refill_yours
    assert refills_library(first)
    assert second.may_refill_yours
    assert not _one("Bojuka Bog").may_refill_yours


def test_a_later_chapter_takes_only_what_arrived_since():
    # Death in Heaven's chapters I and II exile one graveyard: II takes the
    # round's arrivals, not the whole graveyard again
    card = test_card("Death in Heaven")
    first, second = sorted(_links("Death in Heaven"), key=lambda link: link.chapter)
    assert (first.chapter, second.chapter) == (1, 2)
    again = link_moved(second, card, COMMANDER).theirs
    since = link_moved(second, card, COMMANDER, since=1).theirs
    assert since < again / 3
    total = graveyard_cards_moved(card, COMMANDER).theirs
    assert total == pytest.approx(link_moved(first, card, COMMANDER).theirs + since)


def test_repeated_uses_take_no_more_than_the_graveyard_holds():
    # Seance's exile at every upkeep: its uses together take at most what has
    # reached your graveyard in the games it is out
    card = test_card("Séance")
    got = graveyard_cards_moved(card, COMMANDER)
    weights = turn_weights(printed_value(card), COMMANDER, stays_as(card))
    last = max(turn for turn, _weight in weights)
    assert 0 < got.yours <= graveyard_size(COMMANDER, last)
    (link,) = _links("Séance")
    as_life = cast("LifeLink", link)
    profile = uses(as_life, printed_value(card), COMMANDER, stays_as(card))
    undepleted = sum(count for _turn, count in profile) * chance(as_life)
    assert got.yours < undepleted / 2
    assert got.status == "measured"


def test_the_output_says_when_its_input_is_carried():
    assert graveyard_cards_moved(test_card("Bojuka Bog"), COMMANDER).status == (
        "carried"
    )
    assert graveyard_cards_moved(test_card("Treasure Cruise"), COMMANDER).status == ""


def test_an_enchanted_players_step_is_not_read_as_yours():
    # "At the beginning of enchanted player's upkeep, that player exiles two
    # cards from their graveyard": a player the Curse is on, not you
    assert _one("Curse of Oblivion").zone_whose == "any"


def test_a_trigger_on_its_own_move_to_a_graveyard_is_not_depleted():
    # its uses come in no game the card is out, so no stay bounds them: each
    # use takes the whole graveyard on its turn
    card = test_card("Emrakul, the Aeons Torn")
    (link,) = _links("Emrakul, the Aeons Torn")
    as_life = cast("LifeLink", link)
    profile = uses(as_life, printed_value(card), COMMANDER, stays_as(card))
    whole = sum(count * graveyard_size(COMMANDER, turn) for turn, count in profile)
    got = graveyard_cards_moved(card, COMMANDER)
    assert got.yours == pytest.approx(whole * chance(as_life))


@pytest.mark.parametrize(
    "name", ["Cranial Extraction", "Crypt Incursion", "Eradicate", "Extirpate"]
)
def test_one_aimed_players_graveyard_is_never_every_graveyard(name):
    # a target player's (or a target's controller's, owner's) graveyard, though
    # the search also names their hand and library: one aimed player, THEIRS
    # at one opponent and no YOURS
    (link,) = [link for link in _links(name) if link.reach == "all"]
    assert link.zone_whose == "target_player"
    got = graveyard_cards_moved(test_card(name), COMMANDER)
    assert got.reach == 1
    assert got.yours == 0
    assert got.theirs > 0


def test_a_replacement_of_creatures_this_card_damaged_is_unsized():
    # "If a creature dealt damage by this creature this turn would die, exile
    # it instead": the check narrows the creatures caught, a kind no board flow
    # measures, so it counts 0 and says why (no number rises on a condition)
    (link,) = _links("Frostwielder")
    assert "DealtDamageThisTurnBySource" in link.narrowed
    got = graveyard_cards_moved(test_card("Frostwielder"), COMMANDER)
    assert got.theirs == got.yours == 0
    assert got.left == ((NO_FLOW, "Replacement"),)


def test_exiling_itself_from_your_graveyard_is_yours():
    """CR 400.3: the card's graveyard is its owner's, never an opponent's."""
    links = card_graveyard_links(test_card("Council's Deliberation"))
    assert {link.zone_whose for link in links} == {"yours"}
