"""Cards, life, mana, tokens and removal whose number left something out (ADR-0070's
amendment "what a number leaves out"). Each range stands round the sum its comment shows,
worked by hand from limited's pinned inputs and the card's own logged uses before the
code was asked, a tenth to a fifth either way.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import prices as asked
from mtg_utils._analysis.links.deaths import POWER_YOURS, card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, Board
from mtg_utils._analysis.value_readout import card_readout

#: Limited with the cards' own logged uses.
LIMITED = BOARDS["limited"]
card = testkit.test_card


def figure(name: str, family: str, part: str, board: Board = LIMITED) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# ── a price nobody named ──────────────────────────────────────────────────────────


def test_a_turning_paid_for_as_it_resolves_costs_its_mana_and_its_cards():
    """Ultimecia's other face is logged .038 times a copy (.026 by its share curve): eight
    cards of the graveyard each time, .21 to .30, and eight mana, a third of it with
    another use so late: .06 to .11."""
    name = "Ultimecia, Time Sorceress // Ultimecia, Omnipotent"
    assert 0.18 < figure(name, "graveyard", "yours") < 0.32
    assert -0.12 < figure(name, "creature body", "turning's mana") < -0.05


@pytest.mark.parametrize("name", ["Defiler of Vigor", "Defiler of Dreams"])
def test_life_paid_for_a_cheaper_spell_is_a_price(name):
    """The life is paid where the coloured mana it saves had a use, and is two each time.
    About 1.4 permanent spells follow a five-drop, half of them of the one of the deck's
    two colours that is its own; a quarter of such turns have a use for one more mana: .1
    to .17 a copy."""
    lost = figure(name, fm.PRICES, fm.LIFE_FOR_A_CUT)
    assert -0.35 < lost < -0.17


def test_a_creature_that_taps_itself_says_so():
    """Outlast's own {T} (CR 702.107a): a creature's points hold its other text too, so
    the attack or block it gives up is no price, and that is said."""
    said = asked.no_figure_says(card("Disowned Ancestor"), LIMITED)
    assert any(asked.ITS_OWN_TAP in one for one in said)


# invariant: the row was mended before this slice
def test_a_creature_card_exiled_from_the_graveyard_says_so():
    """Great Arashin City exiles a creature card for each Spirit."""
    said = asked.no_figure_says(card("Great Arashin City"), LIMITED)
    assert any(asked.YARD_FREE in one for one in said)


# ── the other kinds beside a creature ─────────────────────────────────────────────


def _kinds(name: str, side: str = "theirs", *, also: str = "") -> float:
    """The artifacts, enchantments, planeswalkers and battles a card takes together."""
    kinds = ("artifact", "enchantment", "planeswalker", "battle")
    return sum(figure(name, "removal", f"{side}: {kind}{also}") for kind in kinds)


def test_a_sweep_of_one_mana_value_takes_the_other_kinds_too():
    """Blast Zone goes off .319 times a copy, about turn 7, where an opponent holds .283
    artifacts, .302 enchantments and .026 other noncreatures, you .257, .255 and .020; at
    the half the removal number takes of one mana value's creatures: .097 and .085."""
    assert 0.09 < _kinds("Blast Zone") < 0.125
    assert 0.08 < _kinds("Blast Zone", "yours") < 0.11


# invariant: sizing the sweep leaves its own counted price
def test_a_body_given_up_for_a_sweep_of_artifacts_is_paid_as_often_as_logged():
    """Dauntless Dismantler is given up .255 times a copy."""
    paid = figure("Dauntless Dismantler", "removal", "yours: paid")
    assert paid == pytest.approx(0.255, abs=0.02)


def test_a_spell_beside_a_nonland_permanent_narrows_nothing():
    """Sink into Stupor returns any nonland permanent of theirs or a spell: a cast finds
    of the other kinds what Into the Roil's finds (.465 for .79 casts), and no land; the
    logs cast it .334 times a copy, the rest are its land: .197."""
    also = ", alternative to its creature"
    sink = _kinds("Sink into Stupor // Soporific Springs", also=also)
    assert 0.17 < sink < 0.225
    land = f"theirs: land{also}"
    assert figure("Sink into Stupor // Soporific Springs", "removal", land) == 0


# ── only if it dies, only if there is one ─────────────────────────────────────────


def test_a_token_for_each_that_dies_is_made_as_often_as_they_die():
    """Gnawing Crescendo is cast .765 times; .14 to .16 creatures of yours die on any
    turn 5 or 6 of your own, twice as many on a turn picked for it: .2 to .25 Rats."""
    assert 0.18 < figure("Gnawing Crescendo", "tokens", "yours") < 0.28


def test_a_counter_asked_of_the_creature_destroyed_is_counted():
    """Rite of the Serpent is cast .555 times, and one creature in five has a +1/+1
    counter: .11 Snakes."""
    assert 0.09 < figure("Rite of the Serpent", "tokens", "yours") < 0.14


def test_a_creature_token_to_destroy_is_there_as_often_as_counted():
    """A player holds a creature token on .31 of own turns 5 and .38 of 7, with a
    creature on .84 to .88 of them: a third of a plain kill's uses."""
    there, basis = LIMITED.narrowing_basis(("Token",))
    assert basis == "presence"
    assert there is not None
    assert 0.28 < there < 0.42


# ── mana beside another effect ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # 1.84 logged uses, a Treasure each, some .6 of them with a use
        ("Collector's Vault", 0.95, 1.3),
        # .41 logged uses, a Treasure each, some .6 of them with a use
        ("Reckless Lackey", 0.19, 0.3),
        # .39 logged uses, .7 of them for an outlaw
        ("Boneyard Desecrator", 0.14, 0.22),
    ],
)
def test_a_treasure_beside_a_card_or_a_counter_is_not_charged_their_price(
    name, least, most
):
    assert least < figure(name, "mana", "had a use") < most


# invariant: what "mana beside another effect" does not reach
def test_a_treasure_for_a_land_and_a_coin_flips_treasure_still_buy_no_mana():
    assert figure("Redrock Sentinel", "mana", "had a use") == 0
    assert figure("The Gold Saucer", "mana", "had a use") == 0


# ── the cards of a pile or a look ─────────────────────────────────────────────────


def test_the_rest_of_the_pile_goes_back_to_the_hand():
    """Northampton Farm exiles .56 creatures a copy and is given up .23 times, mostly on
    own turns 8 to 11: 1.17 to 1.25 creatures in the pile of a copy that exiled one, so
    .23 times .2 cards beside the one put onto the battlefield."""
    assert 0.03 < figure("Northampton Farm", "card draw", "yours") < 0.08


def test_a_card_two_instructions_take_is_left_by_neither():
    """Memories Returning reveals five: three in hand and two on the bottom, .70 to .74
    of the time: 3 + 2/4 cards, 2.45 to 2.6."""
    assert 2.3 < figure("Memories Returning", "card draw", "yours") < 2.7


def test_cards_put_on_the_bottom_and_drawn_again_are_a_look():
    """Valakut Awakening's spell half, .32 cards net at its own casts, swaps about half
    of a hand of 3.3: 1.6 cards, a quarter each, another .12."""
    name = "Valakut Awakening // Valakut Stoneforge"
    assert 0.38 < figure(name, "card draw", "yours") < 0.5


def test_a_look_as_deep_as_your_caves_finds_no_more_than_they_are():
    """Sinuous Benthisaur, .6 casts: a Cave of yours on .36 of own turns 6, a second on
    .09: .27 cards, never two."""
    assert 0.2 < figure("Sinuous Benthisaur", "card draw", "yours") < 0.36


# ── what a sweep takes, and what it spares ────────────────────────────────────────


def test_a_sweep_of_attackers_takes_none_of_yours():
    """Only the active player's creatures attack (CR 508.1a), and Aetherize is held for
    the opponent's attack: .54 casts on the 1.7 creatures that attack then, away until
    they are cast again (.55)."""
    assert figure("Aetherize", "removal", "yours") == 0
    assert 0.44 < figure("Aetherize", "removal", "theirs") < 0.58


def test_the_creature_that_deals_its_power_does_not_die_of_it():
    """Waltz of Rage: 2.09 creatures of yours on the board, 1.28 of them beside the one
    that deals the damage: .61 of the .94 read before; its 9,341 casts took .61 each of
    yours, .33 a copy, where the card's own count is read."""
    assert 0.29 < figure("Waltz of Rage", "removal", "yours") < 0.37
    plain = replace(LIMITED, own_counts=False)
    assert 0.6 < figure("Waltz of Rage", "removal", "yours", plain) < 0.85
    assert 1.1 < figure("Waltz of Rage", "removal", "theirs") < 1.5


def test_an_exiled_cards_power_spares_nobody():
    """Corpse Explosion's damage comes from a card in exile and reaches each creature."""
    (dealt,) = [
        link
        for link in card_leave_links(card("Corpse Explosion"))
        if link.counts == POWER_YOURS
    ]
    assert not dealt.spares_dealer


def test_a_size_set_before_the_damage_takes_one_more_and_spares_one():
    """Hostile Takeover's 3 damage: .8 of creatures, and of an opponent's two or so one
    was too big .35 of the time, at .64 casts: 1.56 and .23. Of yours the 4/4 stays:
    its 14,573 casts took .37 each, .24 a copy."""
    assert 1.65 < figure("Hostile Takeover", "removal", "theirs") < 1.95
    assert 0.21 < figure("Hostile Takeover", "removal", "yours") < 0.28


def test_each_players_creatures_enter_tapped_yours_too():
    """Phyrexian Censor: as many of yours as of an opponent's."""
    name = "Phyrexian Censor"
    theirs = figure(name, "taps", "theirs: entered tapped")
    assert 1.1 < theirs < 1.5
    assert figure(name, "taps", "yours: tapped as a price") == pytest.approx(theirs)


def test_the_arm_an_instead_replaces_is_read_at_the_rest_of_its_share():
    """Precipitous Drop: a dungeon is completed .12 of the time, so the -2/-2 is read at
    .88 of its casts and not at .3; the two arms make the card's own figure."""
    drop = card("Precipitous Drop")
    family = fm.by_name("leave")
    alone = [
        family.value(drop, link, "theirs", LIMITED, lambda _word: None)
        for link in card_leave_links(drop)
    ]
    assert max(alone) > 0.42
    assert sum(alone) == pytest.approx(
        figure("Precipitous Drop", "removal", "theirs"), abs=0.06
    )


# ── how many, and whose ───────────────────────────────────────────────────────────


def test_a_creature_spell_of_four_to_six_mana_is_no_creature_spell_of_any_size():
    """Kozilek's Unsealing: such spells are some .3 of the creature spells you cast, not
    the half read before (2.53 Spawn); its log has at least .66 of them a copy, two
    Spawn each."""
    assert 1.3 < figure("Kozilek's Unsealing", "tokens", "yours") < 1.75


def test_a_rat_for_each_creature_of_theirs_that_would_have_died():
    """Vren, the Relentless is out for 3.69 end steps a copy, yours and theirs; .43
    creatures die on a turn, half of them an opponent's: .22 Rats each time."""
    assert 0.65 < figure("Vren, the Relentless", "tokens", "yours") < 0.95


def test_half_an_x_of_foods_is_two_of_them():
    """The Goose Mother, .73 arrivals: half of an X of 3 rounded up, two Foods, .26 of
    them eaten in Eldraine's decks that give Foods up as she does: 1.46 x .256 x 3 life
    = 1.1 (her own log: 1.08 a copy). One Food would read .56; the two at the share of
    Clues cracked read 3.04, and .70 where what she gives up came off one."""
    assert 0.85 < figure("The Goose Mother", "life", "yours") < 1.4


def test_a_sweep_of_one_mana_value_takes_no_land():
    """Celestial Kirin's "all permanents with that spell's mana value": a land's is 0
    (CR 202.3a)."""
    assert figure("Celestial Kirin", "removal", "theirs: land") == 0
    assert figure("Celestial Kirin", "removal", "theirs: artifact") > 0


# invariant: a land given up stays charged, one beside an answer stays priced
def test_a_land_that_gives_itself_up_for_a_land_makes_no_mana():
    """Gaseous Anomaly's New Planet token stands for the land sacrificed, beside two
    cards; Volatile Fault's Treasure comes beside a land destroyed and is priced."""
    assert figure("Gaseous Anomaly", "mana", "had a use") == 0
    assert 0.1 < figure("Volatile Fault", "mana", "had a use") < 0.2


def test_nobody_lets_their_own_creature_die_for_nothing():
    """Requiem Monolith: "that creature's controller may have this artifact deal 1 damage
    to it"."""
    assert figure("Requiem Monolith", "removal", "theirs") == 0
    assert figure("Requiem Monolith", "removal", "yours, if aimed at your own") > 0


# invariant: what Requiem Monolith's mend must not reach
def test_the_offer_is_refused_only_by_whose_creature_it_hits():
    """Pandemonium and Death Match ask the controller of the creature that ENTERED, you
    for yours, and what they hit is a target of its own."""
    assert figure("Pandemonium", "removal", "theirs") > 0.5
    assert figure("Death Match", "removal", "theirs") > 0.5


def test_an_offer_before_the_damage_is_theirs_to_take():
    """Zoyowa Lava-Tongue, .77 end steps after a descent, 3 damage on the .47 of them
    that an opponent was seen to take it: 1.1, not 2.3. An offer of a card or a NONLAND
    permanent has counted shares of its own."""
    assert 0.95 < figure("Zoyowa Lava-Tongue", "life", "theirs") < 1.2
    assert 0.7 < figure("Osseous Sticktwister", "life", "theirs") < 0.95


def test_lifelink_on_tokens_that_attack_at_once_gains_what_they_deal():
    """Midnight Mayhem's three Gremlins attack as they come, .94 to .78 of them by turn,
    as its own log counts (``data/hasty_tokens.json``): 2.72 a copy x .87 gain you 2.4
    life, the blocked ones' too (CR 702.15b), and deal 2.3, .04 of them blocked."""
    name = "Midnight Mayhem"
    dealt = figure(name, "boosts", "theirs, attacks of your creatures it gives haste")
    assert 2.1 < dealt < 2.4
    gained = figure(name, "boosts", "yours, a trick's lifelink")
    assert 2.2 < gained < 2.55
    assert 1.25 < figure("Windcrag Siege", "boosts", "yours, a trick's lifelink") < 1.65


def test_the_card_itself_on_the_bottom_is_no_card_found():
    """Unlucky Cabbage Merchant's land goes onto the battlefield: the mana number's."""
    assert not card_draw_links(card("Unlucky Cabbage Merchant"))


def test_a_put_the_cards_own_log_counts_has_its_points():
    """Briarbridge Patrol's third Clue in a turn: .017 offers a copy, .757 of them in
    the average deck, a creature card in hand at .63 of those: .008 creatures, some 9
    points each."""
    points = figure("Briarbridge Patrol", "arrivals", "yours, the arrivals' presence")
    assert 0.055 < points < 0.085


def test_a_copy_that_is_given_flying_flies():
    """The Jolly Balloon Man's 1/1s, 1.5 a copy, one attack each: more of it gets
    through in the air than the 1.5 points on the ground."""
    name = "The Jolly Balloon Man"
    assert 1.7 < figure(name, "creature tokens' bodies", "yours") < 2.4
