"""What a line-by-line read of limited's cards left (ADR-0070's amendment "a condition is
asked once, and of its own line"): one test a shape, on the public figures of real cards,
each worked by hand from the card's text and the counted shares."""

from test_links_left_numbers import _figure

from mtg_utils.testkit import test_card


# ── when a card set aside can be played ──────────────────────────────────────────
def test_a_paid_play_with_no_moment_in_the_tree_is_a_later_one():
    """ "During any turn you put a lore counter on this Saga, you may play that card": the
    turn it comes and the two after it, so the longer window's .75, not the .5 of a card
    playable this turn alone: of .83 copies cast .62 (.41 before)."""
    assert 0.58 < _figure(test_card("Summon: Brynhildr"), "card draw", "yours") < 0.67


# ── what the card's own other half is ────────────────────────────────────────────
def test_a_later_play_that_asks_for_a_kind_finds_the_cards_own_creature():
    """ "For as long as they remain exiled, you may play them if you control a Wizard":
    the Adventure exiles Gandalf, a Wizard cast after it .85 of the time and still there
    the turn after .74 of it: with .15 for another Wizard, 1 - .85 x .37 = .69. Of .57
    Adventures cast, two cards at .75: .58 cards (.13 for the other Wizards alone)."""
    gandalf = test_card("Gandalf, Goblins' Bane // Flameshape")
    assert 0.52 < _figure(gandalf, "card draw", "yours") < 0.65


# ── the cards another player's pick leaves ───────────────────────────────────────
def test_what_a_player_does_not_pick_of_a_search_is_all_yours():
    """Up to three cards exiled, one shuffled away by an opponent's pick, the other two
    cast free: .5 seven-mana copies cast x 2 cards x .75 a free card is played: .75
    cards, not one card's .38. Two free casts save twice the mana."""
    ultimatum = test_card("Emergent Ultimatum")
    assert 0.68 < _figure(ultimatum, "card draw", "yours") < 0.83
