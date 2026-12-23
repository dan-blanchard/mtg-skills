"""One card for each new form of phase v0.148.0 a signal lane had to learn, and for
each whose new form must not be read as its payoff. The card's own words are beside
it; the key is what those words say."""

from __future__ import annotations

import pytest

from mtg_utils.testkit import test_signals


@pytest.mark.parametrize(
    ("name", "key"),
    [
        # "Whenever a creature you control explores a land card, …"
        ("Nicanzil, Current Conductor", "explore_matters|you|"),
        # "Whenever you foretell a card, …"
        ("Dream Devourer", "foretell_matters|you|"),
        # "All damage is dealt as though its source had wither." (CR 702.80a)
        ("Everlasting Torment", "minus_counters_matter|each|"),
        # "Enchant modified creature"
        ("Lion Umbra", "modified_matters|you|"),
        # "Activate only if you've paid or lost four or more {E} this turn."
        ("Izzet Generatorium", "energy_matters|you|"),
        # "cast that card by paying an amount of {E} equal to its mana value"
        ("Amped Raptor", "energy_matters|you|"),
        # "A player of your choice adds {C}."
        ("Victory Chimes", "group_mana|each|"),
        # "choose any number of permanents you control … Those permanents phase out."
        ("Ripples of Potential", "board_protection|you|"),
        # "onto the battlefield with an indestructible counter on it"
        ("Wakanda Forever!", "keyword_bodies|you|indestructible"),
        # "onto the battlefield with a shield counter on it"
        ("Elspeth Resplendent", "shield_counter_makers|you|"),
        # "each opponent with more than two cards in hand discards …"
        ("Kozilek, Compleated", "opponent_discard|opponents|"),
        # "Each player who discarded a card this way draws a card."
        ("Mog, Moogle Warrior", "card_draw_engine|each|"),
        # "At the beginning of your end step, each opponent dealt combat damage …"
        ("Gollum, Obsessed Stalker", "end_step_triggers|you|"),
        # "X is the number of creature cards exiled with this creature"
        ("Hostile Hostel // Creeping Inn", "exile_matters|you|"),
        # "If an opponent would mill one or more cards, they mill twice that many"
        ("Bruvac the Grandiloquent", "mill_makers|opponents|"),
        # "Clash of Elements deals 2 damage to them" (the permanent's owner)
        ("Clash of Elements", "direct_damage|you|"),
        # "Put that card into your hand and the rest into your graveyard."
        ("Intuition", "graveyard_makers|you|"),
        # "Put that card into your graveyard and the rest into your hand."
        ("Murmurs from Beyond", "graveyard_makers|you|"),
        # "a creature card with deathtouch, hexproof, reach, or trample"
        ("Mwonvuli Beast Tracker", "keyword_tribe|you|Hexproof"),
        # "Whenever the chosen player casts a spell, that player mills a card."
        ("Sewer Nemesis", "opponent_cast_matters|opponents|"),
        ("Sewer Nemesis", "mill_makers|opponents|"),
        # "You may cast any number of spells from among cards exiled this way …"
        ("Kefka, Dancing Mad", "free_cast|you|"),
        # "Tap all untapped permanents of the chosen type target player controls"
        ("Turnabout", "tap_down|opponents|"),
        # "target opponent exiles cards … Assimilate that card."
        ("The Borg Queen", "theft_makers|opponents|"),
        # "Look at the top five cards of target player's library."
        ("Ransack", "opp_top_exile|you|peek"),
        # "If you win the flip, sacrifice this artifact and draw three cards."
        ("Sorcerer's Strongbox", "activated_draw|you|"),
        # "It becomes a Halfling Rogue with '… Otherwise, the Ring tempts you.'"
        ("Frodo, Sauron's Bane", "ring_tempters|you|"),
        # "During any turn you attacked with a Wolf or Werewolf, you may cast …"
        (
            "Rahilda, Wanted Cutthroat // Rahilda, Feral Outlaw",
            "type_matters|you|Wolf",
        ),
        # "Exile one of those cards … You may play the exiled card this turn."
        ("Florian, Voldaren Scion", "cast_from_exile|you|"),
        # "You each lose life equal to the mana value …"
        ("Keen Duelist", "lifeloss_makers|you|"),
        ("Keen Duelist", "lifeloss_makers|opponents|"),
        # "it deals damage equal to its power to target creature an opponent controls"
        ("Vivien's Invocation", "damage_equal_power|you|bite"),
        # "that creature deals damage equal to its power to up to one target creature"
        ("Thorin, Mountain-king", "damage_equal_power|you|bite"),
    ],
)
def test_the_new_form_is_read(name, key):
    assert key in {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}


@pytest.mark.parametrize(
    ("name", "key"),
    [
        # the opponents' discard is no outlet of yours
        ("Kozilek, Compleated", "discard_outlet|you|"),
        # "each opponent who has three or more poison counters loses 1 life"
        ("Phyrexian Atlas", "self_drawback|you|harm"),
        # "put a +1/+1 counter on each creature each opponent controls"
        ("Aku Djinn", "counter_distribute|you|"),
        # "When the creature put onto the battlefield with this enchantment dies"
        ("Diabolic Servitude", "death_matters|any|"),
        # "When you attack enchanted opponent …, sacrifice this Aura."
        ("Tenuous Truce", "attack_matters|you|"),
        # "Destroy all creatures and planeswalkers except for commanders."
        ("Slash the Ranks", "commander_matters|you|"),
        # "Each opponent chooses a creature card in their graveyard. Put those …"
        ("Dredge the Mire", "graveyard_makers|you|"),
        # "that many" of an instruction's own cards is no count of an exile pile
        ("Scroll Rack", "exile_matters|you|"),
    ],
)
def test_the_new_form_is_no_payoff(name, key):
    assert key not in {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}
