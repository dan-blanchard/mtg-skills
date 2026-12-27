"""The labels over the derived links (``_analysis.links.labels``), on real
cards (ADR-0056). A label is membership by the rules alone; how much a card
does is asked elsewhere."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.labels import (
    card_edict_links,
    card_outlet_links,
    is_removal,
    is_sacrifice_outlet,
    is_sweep,
    removal_links,
    sacrifice_payoff_waits,
)
from mtg_utils._card_ir.clause_grammar import sacrificed_it_reading
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_signals


@pytest.mark.parametrize(
    "name",
    [
        "Doom Blade",  # destroy
        "Swords to Plowshares",  # exile
        "Unsummon",  # a return to hand
        "Excommunicate",  # a tuck
        "Naturalize",  # a permanent that is no creature
        "Lightning Bolt",  # damage
        "Disfigure",  # toughness
        "Cruel Edict",  # a forced sacrifice
        "Oblivion Ring",  # exile for as long as the card stays
        "Lava Axe",  # a planeswalker only
        "Sylvan Basilisk",  # the creature that blocks it
        "Prodigal Sorcerer",  # 1 damage: membership asks only whether it can
    ],
)
def test_a_card_that_can_take_an_opponents_permanent_is_removal(name):
    assert is_removal(test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        "Cloudshift",  # your own creature, and it comes back
        "Viscera Seer",  # your own creature, as a cost
        "Krark-Clan Ironworks",
        "Counterspell",  # a spell is no permanent (hand-written until a stack read)
        "Pacifism",  # the creature stays on the battlefield
        "Llanowar Elves",
        "Regrowth",
        "Giant Growth",
    ],
)
def test_a_card_that_takes_nothing_of_an_opponents_is_not(name):
    assert not is_removal(test_card(name))


@pytest.mark.parametrize(
    "name",
    [
        # "Whenever this creature attacks, up to one target attacking creature
        # … Return that creature to its owner's hand at end of combat."
        "Scrappy Bruiser",
        # "Whenever you attack, up to one target attacking creature can't be
        # blocked this turn. Return that creature to its owner's hand …"
        "Alora, Merry Thief",
        # "Whenever this creature attacks while saddled, … return any number of
        # creatures that saddled it this turn to their owner's hand."
        "Rambling Possum",
    ],
)
def test_a_return_of_your_own_creature_by_what_it_did_is_no_removal(name):
    """An attacking creature in a trigger of its controller's own attack is
    theirs (CR 508.1a: the active player attacks with creatures they
    control), and the creatures that saddled a Mount are its controller's
    (CR 702.171a: "other untapped creatures you control"): the return is of
    your own creature, though the filter names no controller."""
    returns = [link for link in card_leave_links(test_card(name)) if link.to == "hand"]
    assert {link.whose for link in returns} == {"yours"}
    assert not removal_links(test_card(name))


def test_an_attacking_creature_outside_your_own_attack_is_either_sides():
    """ "Destroy target attacking creature" (Kill Shot), cast on an opponent's
    turn, takes their attacker: no attack of yours names its side."""
    assert is_removal(test_card("Kill Shot"))


def test_a_blink_that_can_be_aimed_at_an_opponent_is_no_removal():
    """Flickerwisp exiles "another target permanent" and returns it at the next
    end step: it leaves the battlefield and comes back by the same ability."""
    assert not removal_links(test_card("Flickerwisp"))


@pytest.mark.parametrize(
    "name",
    [
        "Wrath of God",
        "Evacuation",
        "Massacre Wurm",  # one side only
        "Living Death",  # every player sacrifices all
        "Acid Rain",  # lands
    ],
)
def test_a_removal_link_that_reaches_all_is_a_sweep(name):
    assert is_sweep(test_card(name))


@pytest.mark.parametrize("name", ["Doom Blade", "Lightning Bolt", "Cruel Edict"])
def test_removal_of_one_permanent_is_no_sweep(name):
    assert not is_sweep(test_card(name))


@pytest.mark.parametrize(
    ("name", "verb"),
    [
        ("Viscera Seer", "Sacrifice"),  # "Sacrifice a creature: Scry 1."
        ("Lord of the Pit", "Sacrifice"),  # an upkeep sacrifice forced on you
        ("Slave of Bolas", "Sacrifice"),  # the borrowed creature, at end step
        ("It of the Horrid Swarm", "Emerge"),  # CR 702.119a
        ("Patron of the Kitsune", "Offering"),  # CR 702.48a
        ("Silumgar Scavenger", "Exploit"),  # CR 702.110a
        ("Anhelo, the Painter", "Casualty"),  # handed to your spells
    ],
)
def test_a_sacrifice_of_another_permanent_of_yours_is_an_outlet(name, verb):
    """The sacrifice-outlet label (CR 701.21a): another permanent of yours, by
    whatever the card's own text says — a cost, an effect, a keyword."""
    assert verb in {link.verb for link in card_outlet_links(test_card(name))}


@pytest.mark.parametrize(
    "name",
    [
        "Diabolic Edict",  # another player's
        "Fleshbag Marauder",  # each player's: either side
        "Sakura-Tribe Elder",  # only itself (its own ``self`` subject)
        "Tectonic Split",  # lands alone
        "Mayhem Devil",  # a payoff, no sacrifice of its own
    ],
)
def test_a_sacrifice_that_is_not_yours_to_choose_is_no_outlet(name):
    assert not is_sacrifice_outlet(test_card(name))


@pytest.mark.parametrize(
    ("name", "payoff"),
    [
        ("Gixian Infiltrator", True),  # "Whenever you sacrifice another permanent"
        ("Mayhem Devil", True),  # "Whenever a player sacrifices a permanent"
        ("Malik, Grim Manipulator", False),  # an opponent's: an edict payoff
        ("Viscera Seer", False),  # an outlet, no wait
    ],
)
def test_a_wait_for_your_sacrifice_is_a_payoff(name, payoff):
    test_signals(name)  # seeds the snapshot's trees (CI-safe)
    waits = [
        wait
        for tree in trees_for(test_card(name))
        for wait in sacrifice_payoff_waits(tree)
    ]
    assert bool(waits) is payoff


@pytest.mark.parametrize(
    "name",
    [
        # "Target artifact creature's controller sacrifices it."
        "Arcum Dagsson",
        # "Target creature's controller sacrifices it, then creates X 1/1 …"
        "Mercy Killing",
        # "… choose target creature that player controls. The player
        # sacrifices that creature."
        "Ashling, the Extinguisher",
        # "… that creature's controller sacrifices it at end of combat."
        "Basalt Golem",
    ],
)
def test_a_sacrifice_its_controller_makes_is_no_outlet(name):
    """Where the text tells the object's controller to sacrifice it, the
    sacrifice is theirs, whoever that is: an edict, not a sacrifice of
    yours."""
    assert not card_outlet_links(test_card(name))
    assert any(
        link.route == "sacrifice" and link.whose in ("either", "theirs")
        for link in card_leave_links(test_card(name))
    )


# invariant: a card put onto the battlefield from a graveyard was nobody's creature
@pytest.mark.parametrize(
    "name",
    [
        # "Put target creature card from an opponent's graveyard onto the
        # battlefield under your control. … Sacrifice it …"
        "Macabre Mockery",
    ],
)
def test_a_sacrifice_you_are_told_to_make_is_an_outlet(name):
    """ "Sacrifice it" tells you to: a player sacrifices only a permanent they
    control (CR 701.21a), so the link is yours and never another player's."""
    links = [
        link for link in card_leave_links(test_card(name)) if link.route == "sacrifice"
    ]
    assert {link.whose for link in links} == {"yours"}
    assert card_outlet_links(test_card(name))


def test_a_creature_taken_and_then_sacrificed_is_its_owners_loss_too():
    """ "Gain control of target creature. ... Sacrifice it at the beginning of the next
    end step": yours as it goes, so an outlet (CR 701.21a), and the removal of whoever's
    it was (known-top-a); no edict: nobody else chooses."""
    name = "Slave of Bolas"
    (link,) = [
        one for one in card_leave_links(test_card(name)) if one.route == "sacrifice"
    ]
    assert (link.whose, link.lent) == ("either", True)
    assert card_outlet_links(test_card(name))
    assert not card_edict_links(test_card(name))


@pytest.mark.parametrize("name", ["Heart Wolf", "Kjeldoran Guard"])
def test_a_sacrifice_of_the_card_phase_bound_to_the_target_is_the_cards(name):
    """ "When that creature leaves the battlefield this turn, sacrifice this
    creature": phase binds the sacrifice to the targeted creature, and the
    text names the card. No outlet, and no removal."""
    links = [
        link for link in card_leave_links(test_card(name)) if link.route == "sacrifice"
    ]
    assert {link.whose for link in links} == {"self"}
    assert not card_outlet_links(test_card(name))
    assert not removal_links(test_card(name))


def test_a_sacrifice_of_the_card_typed_beside_it_is_told_apart_by_its_node():
    """ "When this creature leaves the battlefield this turn, sacrifice that
    creature. When the creature leaves the battlefield this turn, sacrifice this
    creature." (Phantasmal Mount): phase types each on its own node, so the "it" is
    the other creature, one of yours (CR 701.21a), whatever else the text names."""
    card = test_card("Phantasmal Mount")
    links = [link for link in card_leave_links(card) if link.route == "sacrifice"]
    assert sorted(link.whose for link in links) == ["self", "yours"]
    assert card_outlet_links(card)
    assert sacrificed_it_reading(card["oracle_text"]) == "card"


@pytest.mark.parametrize(
    "name",
    [
        "Lava Axe",  # a player or planeswalker: damage
        "Kumano Faces Kakkazan",  # 1 damage to each opponent and planeswalker
        "Kudzu",  # the land it destroys is an untyped "it"
        "Animate Dead",  # its sacrifice of the creature it returned: untyped
    ],
)
def test_damage_to_a_planeswalker_and_an_untyped_link_count_toward_no_row(name):
    """The label alone counts a permanent that is no creature taken outright;
    damage to a planeswalker or a battle is no sure removal of one, and a
    link the read cannot type is no evidence of a noncreature permanent."""
    from mtg_utils._analysis.links.impact import COMMANDER
    from mtg_utils._analysis.links.labels import (
        removes_for_a_row,
        sweeps_for_a_row,
        takes_another_permanent,
    )

    card = test_card(name)
    assert not takes_another_permanent(card)
    assert not removes_for_a_row(card, COMMANDER)
    assert not sweeps_for_a_row(card, COMMANDER)


@pytest.mark.parametrize(
    ("name", "row"),
    [
        ("Naturalize", "removal"),  # an artifact or enchantment, outright
        ("Vindicate", "removal"),  # any permanent
        ("Hero's Downfall", "removal"),  # a planeswalker destroyed, not damaged
        ("Shatterstorm", "wipe"),  # every artifact
    ],
)
def test_a_noncreature_permanent_taken_outright_counts_by_the_label(name, row):
    from mtg_utils._analysis.links.impact import COMMANDER
    from mtg_utils._analysis.links.labels import (
        removes_for_a_row,
        sweeps_for_a_row,
    )

    card = test_card(name)
    counts = removes_for_a_row if row == "removal" else sweeps_for_a_row
    assert counts(card, COMMANDER)


def test_creature_removals_is_the_impact_number_over_removal_links():
    from mtg_utils._analysis.links.impact import COMMANDER, impact
    from mtg_utils._analysis.links.labels import creature_removals, removes

    for name in ("Doom Blade", "Wrath of God", "Cyclonic Rift", "Viscera Seer"):
        card = test_card(name)
        assert (
            creature_removals(card, COMMANDER)
            == impact(card, COMMANDER, "theirs", accepts=removes)[0]
        )


def test_a_destroy_of_the_creature_a_trigger_names_is_typed_and_counted():
    """Phage the Untouchable destroys the creature it deals combat damage to:
    the link is typed a creature and has a number. Whether it reaches the
    removal row's line is the measured combat shares' call (E20: a creature
    blocks or is blocked on about a sixth of rounds). At seven mana it fell
    just short at a block share of 0.09 (0.47); measured again without each
    player's empty last turn (0.10, 2026-11-30) it reached the line (0.51);
    with when a seven-mana card really comes out (E29's arrival) it read
    0.33 while Commander took limited's 7+ row, and about 0.44, at the line,
    on Commander's own modelled row (E29 v1.2)."""
    from mtg_utils._analysis.links.impact import COMMANDER, impact
    from mtg_utils._analysis.links.labels import removal_links, removes_for_a_row

    phage = test_card("Phage the Untouchable")
    assert any(link.creature and link.types for link in removal_links(phage))
    number = impact(phage, COMMANDER, "theirs")[0]
    assert 0.129 < number < 0.257  # repinned: hold's level (slice H)
    assert removes_for_a_row(phage, COMMANDER) == (number >= COMMANDER.removal_line)


def test_the_rulings_on_the_rows():
    """Kenrith's Transformation neutralizes the creature it enchants (a
    Pacifism-style Aura the interaction row counts); Eaten by Spiders is no
    board wipe for the Equipment it takes with its creature; Settle the
    Wreckage is removal; Zara, Renegade Recruiter removes nothing."""
    from mtg_utils._analysis.links.impact import COMMANDER
    from mtg_utils._analysis.links.labels import removes_for_a_row, sweeps_for_a_row
    from mtg_utils._analysis.roles import is_interaction

    assert is_interaction(test_card("Kenrith's Transformation"), board=COMMANDER)
    assert not sweeps_for_a_row(test_card("Eaten by Spiders"), COMMANDER)
    assert removes_for_a_row(test_card("Settle the Wreckage"), COMMANDER)
    assert not removes_for_a_row(test_card("Zara, Renegade Recruiter"), COMMANDER)


def test_a_mana_link_of_a_card_that_doesnt_untap_does_not_repeat():
    from mtg_utils._analysis.links.mana import card_mana_links

    for name in ("Mana Vault", "Basalt Monolith"):
        assert not any(link.repeatable for link in card_mana_links(test_card(name)))
    assert all(link.repeatable for link in card_mana_links(test_card("Sol Ring")))
    for name in ("Toxicrene", "Gauntlet of Might"):
        assert {link.whose for link in card_mana_links(test_card(name))} == {"each"}


def test_what_a_borrowed_creature_wears_is_no_answer_to_a_noncreature_permanent():
    """Shackles of Treachery's own line gives a creature "Whenever this creature deals
    damage, destroy target Equipment attached to it": an Equipment on the one creature
    borrowed. Turn to Slag takes what its target wears itself, Disenchant any."""
    from mtg_utils._analysis.links.impact import BRAWL, COMMANDER
    from mtg_utils._analysis.links.labels import takes_another_permanent
    from mtg_utils._analysis.roles import is_interaction

    shackles = test_card("Shackles of Treachery")
    assert is_removal(shackles)  # the label stands: it can
    for board in (COMMANDER, BRAWL):
        assert not takes_another_permanent(shackles, opponents=board.opponents)
        assert not is_interaction(shackles, board=board)
    for name in ("Turn to Slag", "Disenchant"):
        assert takes_another_permanent(test_card(name))
        assert is_interaction(test_card(name), board=COMMANDER)


@pytest.mark.parametrize(
    ("name", "board", "events"),
    [
        # "Whenever one or more artifact creatures you control attack, Alibou deals X
        # damage to any target ..., where X is the number of tapped artifacts you
        # control"
        ("Alibou, Ancient Witness", "commander", (0.25, 0.45)),
        # "When you discard a nonland card this way, Narset deals damage equal to that
        # card's mana value to target creature or planeswalker"
        ("Narset of the Ancient Way", "brawl", (0.12, 0.25)),
    ],
)
def test_a_size_nobody_counted_is_no_no(name, board, events):
    """The figure is none and says so (a count that can be none, G795 (4)); the card
    still removes by its printed words, so the row and its floor in events read ONE
    damage a use: the creatures of toughness 1 that a use of its own finds."""
    from mtg_utils._analysis.links import families
    from mtg_utils._analysis.links.impact import BOARDS, impact
    from mtg_utils._analysis.links.labels import creature_removals, removes_for_a_row
    from mtg_utils._analysis.roles import removals_a_game

    card, on = test_card(name), BOARDS[board]
    assert impact(card, on, "theirs")[0] == pytest.approx(0, abs=1e-6)
    said = [
        one.get("why")
        for unit in families.card_row(card, on)["units"]
        for one in unit["links"]
    ]
    assert families.SIZE_UNREAD in said
    assert removes_for_a_row(card, on)
    assert events[0] < creature_removals(card, on) < events[1]
    assert events[0] < removals_a_game(card, on) < events[1]
