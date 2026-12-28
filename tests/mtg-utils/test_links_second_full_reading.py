"""What the second full reading of limited's cards found (ADR-0070's amendment "what
the second full reading found"). Each range stands round the sum its comment shows,
worked by hand from the card's own logged uses before the code was asked."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import errs, fed
from mtg_utils._analysis.links import prices as asked
from mtg_utils._analysis.links.boost_impact import grown_at_its_end
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.tap_impact import NO_CREATURE_PAID, link_tapped
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for

#: Limited with the cards' own logged uses.
LIMITED = BOARDS["limited"]


def card(name: str) -> dict:
    """The real card (a function of its own, so that the snapshot's scan finds it)."""
    return testkit.test_card(name)


def figure(name: str, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(card(name), LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# ── an own line feeds its own event ───────────────────────────────────────────────


def test_a_count_below_its_own_feeders_is_no_cap():
    """Body Dropper's line 2 gives a creature up .415 times a logged copy (.55 on the
    average board); line 1, which waits for that, is logged .246: .55 of its own and a
    few hundredths of others'."""
    name = "Body Dropper"
    (tree,) = trees_for(card(name))
    line = next(unit for unit in tree.units if unit.origin == "trigger")
    assert 0.40 < fed.logged_feeds(card(name), tree, line) < 0.43
    assert 0.5 < figure(name, "boosts", "counters placed") < 0.7


def test_an_offer_is_no_feeder_where_nobody_counted_its_takes():
    """Evidence Examiner may collect evidence each combat: its uses are no collections,
    and the trigger's own count stands."""
    (tree,) = trees_for(card("Evidence Examiner"))
    line = tree.units[1]
    assert fed.logged_feeds(card("Evidence Examiner"), tree, line) == 0


def test_a_card_taken_out_of_the_graveyard_sets_off_what_waits_for_it():
    """Dredger's Insight takes .86 cards a copy, one its first line waits for .89 of
    the time (1 - .58^4), beside the average deck's .38."""
    assert 0.95 < figure("Dredger's Insight", "life", "yours") < 1.25


def test_the_spells_its_own_line_lets_you_cast_are_cast_from_elsewhere():
    """Unstable Amulet's 1.53 cards to play from exile, .58 of them no land, beside the
    average deck's .23 to .31."""
    assert 1.0 < figure("Unstable Amulet", "life", "theirs") < 1.3


# ── counted shares ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [("Brave Brawler", 0.40, 0.48), ("Serpent Specialist", 0.14, 0.18)],
)
def test_a_power_up_is_cheaper_on_the_turn_its_creature_came(name, low, high):
    """Brave Brawler: .404 uses x .546 as it came x {1}{W}; Serpent Specialist: .419 x
    .383 x {G}."""
    assert low < figure(name, "cost changes", "abilities") < high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [("Karplusan Forest", 0.5, 0.7), ("Great Hall of the Biblioplex", 0.18, 0.3)],
)
def test_a_land_with_a_painless_tap_pays_for_its_colour_alone(name, low, high):
    """A painland in play loses .65 life a game, Great Hall .26, x the plays of a copy
    (about .9)."""
    assert -high < figure(name, "life", "yours") < -low


# invariant: a land with no painless tap keeps a life at every tap
def test_a_land_with_no_painless_tap_pays_at_each():
    assert figure("Mana Confluence", "life", "yours") < -2


# ── a price, a chance and a Treasure ──────────────────────────────────────────────


def test_the_creatures_that_charge_a_planet_are_a_price():
    """The taps the log counted: Kavaron's held to the 3.5 points its line brings.
    Nobody counted how often Evendo is charged."""

    def paid(name: str) -> asked.Price:
        (price,) = [
            one for one in asked.prices(card(name), LIMITED) if one.leaf == "Station"
        ]
        return price

    assert -4.0 < paid("Kavaron, Memorial World").value < -3.0
    # 2.81 taps a copy were counted, charged or not, about 2 points each: never the 1.3
    # the uses of the line charged
    assert -6.2 < paid("Susur Secundi, Void Altar").value < -4.8
    # 3.63 taps a copy
    assert -8.0 < paid("Adagia, Windswept Bastion").value < -6.3
    assert paid("Adagia, Windswept Bastion").word == asked.CHARGED_COUNTED
    assert paid("Evendo, Waking Haven").word == asked.OPEN


def test_the_card_on_top_is_asked_what_it_is_once():
    """Bucolic Ranch: 1.377 looks x .047 Mounts = .065 cards, and .31 of selection."""
    assert 0.35 < figure("Bucolic Ranch", "card draw", "yours") < 0.40


@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        # .483 uses, a Treasure each, .581 of them spent in the logged games
        ("Halo Scarab", 0.483 * 0.581),
        # 1.311 uses, .623 spent
        ("Stark Industries Executive", 1.311 * 0.623),
        # .332 uses of two each, .327 spent: a third, never the half a stock played out
        ("Mines of Moria", 0.332 * 2 * 0.327),
    ],
)
def test_a_treasure_bought_with_idle_mana_is_spent_as_often_as_counted(name, by_hand):
    """The mana is the Treasures the counted uses make times the share of that card's
    Treasures ever spent; the word says the price is left out."""
    assert figure(name, "mana", "had a use") == pytest.approx(by_hand, rel=0.04)
    (link,) = [one for one in card_mana_links(card(name)) if one.kind == "token"]
    said = errs.of_link(link, card(name), LIMITED)
    assert errs.GROSS in said
    assert errs.POOLED_SPENT not in said


def test_a_card_that_makes_x_treasures_reads_the_pooled_share_and_says_so():
    """Treasure Vault, 523 copies: nobody counts how many X makes."""
    name = "Treasure Vault"
    (link,) = [one for one in card_mana_links(card(name)) if one.kind == "token"]
    assert errs.POOLED_SPENT in errs.of_link(link, card(name), LIMITED)


def test_a_shrink_on_an_aura_its_creature_has_not_ended_yet():
    """Cryoshatter's -5/-0 till its creature is tapped and destroyed: .74 points."""
    assert 0.55 < figure("Cryoshatter", "boosts", "yours") < 0.95


def test_a_creature_that_gives_itself_up_is_read_at_its_counted_uses():
    """Red Herring: .251 uses a copy under the log's unmatched id (.23 plain of 114,455
    copies, at the file's reach), a card each."""
    assert 0.22 < figure("Red Herring", "card draw", "yours") < 0.27


def test_a_food_creature_is_given_up_as_often_as_counted():
    """Gingerbrute, .091 uses a copy of 3 life: .27; never the half of its casts."""
    assert 0.22 < figure("Gingerbrute", "life", "yours") < 0.32


def test_a_creature_that_waits_to_kill_is_read_at_its_counted_kills():
    """Blazing Bomb: .329 logged uses a copy, .94 creatures dead at each (FIN, own turns
    with no card cast), whatever size it had to grow to: .31. Its power as it ends still
    holds the counters its own lines put on it."""
    assert 0.29 < figure("Blazing Bomb", "removal", "theirs") < 0.33
    links = [one for one in card_leave_links(card("Blazing Bomb")) if one.by_own_power]
    assert links
    assert grown_at_its_end(links[0], card("Blazing Bomb"), LIMITED) > 0.3


def test_enters_or_dies_choose_one_reads_each_of_its_two_lines():
    """Oracle of Tragedy: looting at .20 and .11 cards, never at .42 beside a shuffle
    of the same trigger."""
    assert 0.25 < figure("Oracle of Tragedy", "card draw", "yours") < 0.36


def test_two_equips_are_both_paid():
    """Pirate Hat: .48 equips at {1} (.21 mana), and at {2} what they leave of the 1.56
    it makes (.69 x 1.41)."""
    assert -1.35 < figure("Pirate Hat", "boosts", "equips") < -1.0


def test_lifelink_drinks_what_a_line_of_its_own_deals():
    """Osseous Sticktwister (CR 702.15b): .82 dealt to the one opponent, .82 gained."""
    dealt = figure("Osseous Sticktwister", "life", "theirs")
    assert 0.6 < dealt < 1.0
    assert figure("Osseous Sticktwister", "life", "yours") == pytest.approx(dealt)


def test_a_made_tokens_own_arrival_goes_off_for_each_one_made():
    """Dragonbroods' Relic: .302 Dragons a copy, .93 of them with a creature that 3
    damage kills."""
    assert 0.22 < figure("Dragonbroods' Relic", "removal", "theirs") < 0.31


def test_a_trigger_on_its_own_end_is_no_rarer_than_its_end():
    """Wizard's Rockets: .859 come and .13 of those are out at the end, so .75 leave."""
    assert 0.65 < figure("Wizard's Rockets", "card draw", "yours") < 0.80


def test_a_front_that_turns_as_it_attacks_is_turned_at_its_count():
    """Vincent Valentine: .55 turnings and .28 deaths of the back logged a copy; each
    return is most of a 2/2 at 9 points, some of them too soon."""
    part = "turned over: yours, the arrivals' presence"
    assert 1.2 < figure("Vincent Valentine", "arrivals", part) < 2.6


def test_a_cut_on_the_cards_own_colour_reads_half_the_deck():
    """Defiler of Dreams: 1.12 permanent spells seen, half of them blue at the one
    condition value: .40 (any deck's share of one colour, .217, gave .17)."""
    assert 0.3 < figure("Defiler of Dreams", "cost changes", "yours") < 0.5


def test_an_amount_its_condition_asks_for_is_never_none():
    """Proft's Eidetic Memory: 1.22 combats that met "more than one card this turn", at
    about 1.3 counters each."""
    placed = figure("Proft's Eidetic Memory", "boosts", "counters placed")
    assert 1.3 < placed < 1.8


# ── the second part: what one line does for another ───────────────────────────────


def test_an_attack_alone_is_the_logs_own_count():
    """Reaper's Talisman: 24,543 attacks alone on 14,828 copies seen, 1.655 a copy, at
    2 life each way: 3.3, less the gains past a won game."""
    for side in ("yours", "theirs"):
        assert 2.9 < figure("Reaper's Talisman", "life", side) < 3.5


def test_an_exile_that_ends_with_a_body_warped_for_one_turn():
    """All-Fates Stalker cast for its warp cost leaves at the end step (CR 702.185a) and
    gives the creature back; a token it exiled is gone for good: about .09 a copy."""
    part = "second cast (warp): removal: theirs"
    assert 0.07 < figure("All-Fates Stalker", "second cast", part) < 0.11


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # twice, "up to two cards with mana value 3 or greater" of the 2 and 3 lying
        # there, .4 and .5 of them so large: .66 as it comes, .7 as it dies
        ("Oracle of Tragedy", 1.1, 1.7),
        # .41 triggers, an instant or sorcery of 2 or less there on .37 of them
        ("Roving Actuator", 0.15, 0.26),
        # .4 deaths, a creature card among 2.6 cards and the three it milled itself
        ("Paramecia Coloniex", 0.28, 0.45),
    ],
)
def test_a_graveyard_holds_so_many_of_the_kind_asked(
    name: str, low: float, high: float
):
    assert low < figure(name, "graveyard", "yours") < high


def test_a_land_arm_keeps_its_own_narrowing():
    """ "Destroy target land creature or nonbasic land": .748 casts, a nonbasic land of
    theirs there on about half of them, never added to the other mode's creature."""
    lands = "theirs: land, alternative to its creature"
    assert 0.25 < figure("Bumi Bash", "removal", lands) < 0.5
    assert 0.6 < figure("Bumi Bash", "removal", "theirs") < 0.75


def test_a_sacrifice_with_an_arm_for_who_cannot_waits_as_any_other():
    """Momentum Breaker's player casts it at a creature: .059 of its 36,617 casts found
    none, so .877 casts discard .052 cards (the board's empty share read .204)."""
    assert 0.04 < figure("Momentum Breaker", "card draw", "theirs: cards lost") < 0.065


def test_an_ability_with_two_arms_gives_one_of_them():
    """Glimmer Seeker's .796 logged triggers: the first of a copy finds no Glimmer and
    makes one, a later one draws while that token lives: .32 cards and .47 tokens."""
    drawn = figure("Glimmer Seeker", "card draw", "yours")
    made = figure("Glimmer Seeker", "tokens", "yours")
    assert 0.2 < drawn < 0.4
    assert 0.42 < made < 0.58
    assert 0.7 < drawn + made < 0.85


def test_gates_tapped_are_no_creatures():
    """Guild Summit taps untapped Gates, which are lands."""
    link = next(
        one for one in card_tap_links(card("Guild Summit")) if one.side == "yours"
    )
    got = link_tapped(card("Guild Summit"), link, LIMITED)
    assert (got.own, got.word) == (0, NO_CREATURE_PAID)


def test_no_equip_is_paid_where_a_line_attaches_for_nothing():
    """Blacksmith's Talent: 1.72 equips of its Sword, none once level 2 stands (.28 .5
    .6 .66 .71 of own turns 3 to 7): .8 to .9 of them, .6 to .7 mana."""
    assert 0.45 < -figure("Blacksmith's Talent", "boosts", "equips") < 0.8


def test_a_door_is_fed_by_the_other_door_of_its_room():
    """Defiled Crypt sees Cadaver Lab take a creature card out: .69 openings of the Lab,
    about .55 with the Crypt open, .95 of them with a card, beside others' .1."""
    made = figure("Defiled Crypt // Cadaver Lab", "tokens", "the second door: yours")
    assert 0.4 < made < 0.7


def test_a_card_that_left_as_the_permanent_came_is_seen_at_the_end_step():
    """Primary Research: .65 cards taken as it came, drawn for that turn, and others'
    cards on a tenth of the 2.4 later turns: .9."""
    assert 0.8 < figure("Primary Research", "card draw", "yours") < 1.05


def test_both_halves_of_one_use_wait_for_the_same_turn():
    """Thought Shucker's one activation draws and puts the counter: seven cards lie
    there on .02 .08 .19 .34 .49 .61 of turns 6 to 11, .17 activations a copy."""
    assert 0.12 < figure("Thought Shucker", "card draw", "yours") < 0.22
    assert 0.12 < figure("Thought Shucker", "boosts", "counters placed") < 0.22


def test_a_power_its_own_line_keeps_raising_is_mana_made():
    """Molten-Core Maestro's 1.83 logged triggers each leave a counter: on the turns a
    five-mana spell comes (turns 5 to 9) its power is 4 to 5, not the 3 of a first use.
    .35 uses that make mana x 4.4 to 5 = 1.5 to 1.8 made. What had a use stays: no mana
    past the third extra has a measured share."""
    assert 1.5 < figure("Molten-Core Maestro", "mana", "made") < 1.8
    assert 0.3 < figure("Molten-Core Maestro", "mana", "had a use") < 0.45


def test_mana_of_its_own_power_after_its_own_counter():
    """Molten-Core Maestro grows first, so {R} three times at least: 1.5 times the .22
    of a printed 2."""
    assert 0.3 < figure("Molten-Core Maestro", "mana", "had a use") < 0.45


def test_a_mount_attacks_saddled_as_often_as_counted():
    """Caustic Bronco: about one attack a copy and 1.68 mana a card revealed, .608 of a
    Mount's attacks saddled: 1.02 of theirs, .66 of yours."""
    assert 0.85 < figure("Caustic Bronco", "life", "theirs") < 1.2
    assert 0.5 < -figure("Caustic Bronco", "life", "yours") < 0.8


def test_a_feed_that_may_be_paid_otherwise_leaves_the_count_a_cap():
    """Camellia's forage may exile three cards instead of a Food: its .792 logged Food
    triggers cap the tokens (1.02 by our own reading)."""
    assert 0.7 < figure("Camellia, the Seedmiser", "tokens", "yours") < 0.85


def test_a_trigger_with_a_condition_of_its_own_keeps_its_count_as_a_cap():
    """Buzzard-Wasp Colony takes counters of a creature that had them alone: the .30
    logged, not every death its entry brings (.52)."""
    name = "Buzzard-Wasp Colony"
    assert 0.25 < figure(name, "effect events", "MoveCounters: yours") < 0.35


# ── what the review's mutations lived through ─────────────────────────────────────


# invariant: a gate that held before: a mutation of it lived
def test_a_trigger_on_their_casts_is_not_fed_by_your_own_cast_from_elsewhere():
    """Ghostly Pilferer: "whenever an opponent casts a spell from anywhere other than
    their hand" waits for THEIR cast; a cast of yours from exile sets off nothing."""
    units = [
        unit
        for tree in trees_for(card("Ghostly Pilferer"))
        for unit in tree.units
        if getattr(unit.node, "spell_cast_origin", None) is not None
    ]
    assert units
    assert not any(fed._awaits_a_cast_from_elsewhere(unit) for unit in units)


# invariant: the cap held before: a mutation of it lived
def test_a_count_over_its_feeders_stays_the_cap():
    """Laelia's lines bring its trigger's event, but the log lists it oftener than they
    do: the count caps it, and lifts nothing (1.68 counters were it a floor)."""
    got = figure("Laelia, the Blade Reforged", "boosts", "counters placed")
    assert got == pytest.approx(1.585, abs=0.04)


# invariant: the reading held before: a mutation of it lived
def test_the_end_trigger_of_a_card_still_there_keeps_its_logged_count():
    """Carrot Cake's and Heaped Harvest's own-end triggers are no rarer than their stay
    shows them gone, most of them being still out: not raised."""
    bodies = figure("Carrot Cake", "creature tokens' bodies", "yours")
    assert bodies == pytest.approx(11.33, abs=0.04)
    made = figure("Heaped Harvest", "mana", "made")
    assert made == pytest.approx(6.02, abs=0.012)


# invariant: the reading held before: a mutation of it lived
def test_lifelink_alone_drinks_what_a_line_deals():
    """Meria's Outrider has reach: what it deals each opponent is no life of yours."""
    assert figure("Meria's Outrider", "life", "theirs") > 0
    assert figure("Meria's Outrider", "life", "yours") == 0


# invariant: the reading held before: a mutation of it lived
def test_a_cut_on_a_colour_the_card_is_not_reads_any_decks_share():
    """Rhonas's Monument is no colour: its green creature spells are any deck's share
    of green (row R7.2), not one of the two colours of a deck that holds a green card
    (.60)."""
    assert 0.22 < figure("Rhonas's Monument", "cost changes", "yours") < 0.30
