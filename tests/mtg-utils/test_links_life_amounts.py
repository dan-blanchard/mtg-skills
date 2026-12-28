"""An amount of life the card counts (ADR-0070's amendment "the life a card counts"): the
number through the public entry on real cards, each beside a value worked by hand."""

import pytest

from mtg_utils._analysis.links import how_many
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links.impact import BOARDS, BRAWL, LIMITED
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils.testkit import test_card


def _part(name, board, part):
    return getattr(li.life_moved(test_card(name), board), part)


def _between(got, by_hand):
    low, high = sorted((by_hand * 0.93, by_hand * 1.07))
    return low <= got <= high


@pytest.mark.parametrize(
    ("name", "part", "limited", "brawl"),
    [
        # the share of a seen copy that is cast and works x the amount: the creature's
        # mean power 2.22
        ("Swords to Plowshares", "theirs", -0.742 * 2.22, -0.616 * 2.22),
        # a permanent's mean mana value 2.75
        ("Feed the Swarm", "yours", -0.743 * 2.753, -0.5825 * 2.753),
        # a creature card in a graveyard, 2.58 on the turns it is cast
        ("Reanimate", "yours", -0.742 * 2.58, -0.616 * 2.53),
    ],
)
def test_an_objects_amount_by_hand(name, part, limited, brawl):
    assert _between(_part(name, LIMITED, part), limited)
    assert _between(_part(name, BRAWL, part), brawl)


def test_a_repeating_count_is_read_at_its_own_rate():
    # one life a game before; now a revealed card's 1.73 mana on each upkeep it is out
    got = _part("Dark Confidant", LIMITED, "yours")
    assert -4.0 <= got <= -2.5


def test_a_printed_power_is_the_cards_own():
    # another creature's reads the board's mean; its own body says 1 here, and the +1/+1
    # counters valiant gave it by then are in its last known power (CR 608.2h): .16 a
    # copy on the average deck (its log: .54 in the decks that hold it)
    link = next(
        x for x in card_life_links(test_card("Heartfire Hero")) if x.route == "damage"
    )
    assert link.amount_key == "own:power"
    got = how_many.amount_on(link.amount_key, link, test_card(link.card), LIMITED, 4)
    assert 1.1 < got < 1.6


def test_that_much_of_a_cards_own_damage_is_its_power():
    """ "Whenever Cecil deals damage, you lose that much life": a 2/3's hit is 2."""
    card = test_card("Cecil, Dark Knight // Cecil, Redeemed Paladin")
    link = next(x for x in card_life_links(card) if x.route == "lose")
    assert li._amount(link, 5, LIMITED, card, None) == 2
    assert li.link_moved(link, card, LIMITED).yours < 0
    assert not li.amount_word(link, card, LIMITED)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_half_an_opponents_life_is_read_at_your_own_total_by_turn(board):
    # "target opponent loses half their life": the other player's total as your own, turn
    # for turn (as ``rare_conditions``' "an opponent has N or less life"; p4-worth-2)
    card = test_card("Shard of the Nightbringer")
    loss = next(x for x in card_life_links(card) if x.counts == "DivideRounded")
    for turn in (5, 7, 9):
        half = board.on_turn(board.your_life, turn) / 2
        assert li._amount(loss, turn, board, card, None) == pytest.approx(half)
    assert li.life_moved(card, board).theirs > 0  # their loss


def test_an_amount_no_file_holds_reads_nothing_and_says_so():
    card = test_card("The One Ring")
    link = next(x for x in card_life_links(card) if x.route == "lose")
    assert li.link_moved(link, card, LIMITED) == li.Life()
    assert li.amount_word(link, card, LIMITED) == li.UNREAD_AMOUNT


@pytest.mark.parametrize(
    ("name", "part", "by_hand"),
    [
        # 4 damage less the toughness of what it kills: 1.71
        ("Razor Rings", "yours", 0.743 * 1.713),
        # mana value 3 or less: 2.15 (the kicked cast's wider target unread)
        ("Expel the Unworthy", "theirs", -0.743 * 2.153),
        # the two Thopters it has just made, and 0.99 artifacts beside them
        ("Haunt the Network", "yours", 0.641 * 2.99),
        # its own toughness, 3, the least the greatest can be
        ("Glint Weaver", "yours", 0.584 * 3),
        # a revealed card, 1.73, each of .788 attacks; .608 of a Mount's are saddled
        ("Caustic Bronco", "yours", -0.788 * (1 - 0.608) * 1.73),
        # "that much" of the damage it was dealt: a creature's power, 2.22; dealt it in
        # its fights, .205 a round over 1.87 rounds out x .95 (LOW: a spell's damage)
        ("Boros Reckoner", "aimed", 0.205 * 1.87 * 0.95 * 2.22),
    ],
)
def test_more_amounts_by_hand(name, part, by_hand):
    assert _between(_part(name, LIMITED, part), by_hand)


def test_what_the_card_makes_itself_is_not_an_average_decks():
    card = test_card("Black Market Tycoon")
    link = next(x for x in card_life_links(card) if x.route == "damage")
    assert li.link_moved(link, card, LIMITED) == li.Life()
    assert li.amount_word(link, card, LIMITED) == li.ITS_OWN


# invariant: a drain's gain of "the life lost this way" is its loss half's amount
def test_a_drains_gain_keeps_its_loss_halfs_amount():
    card = test_card("Exsanguinate")
    got = li.life_moved(card, LIMITED)
    assert got.yours == pytest.approx(got.theirs)
    assert got.yours > 0


# invariant: a fixed amount does not move
def test_a_fixed_loss_stands():
    assert _part("Sign in Blood", LIMITED, "yours") == pytest.approx(-1.4863, abs=1e-3)


@pytest.mark.parametrize(
    ("name", "part", "board", "by_hand"),
    [
        # X paid at 3: the cast at five mana, .730 and .512, x .95 x 3
        ("Morlun, Devourer of Spiders", "theirs", LIMITED, 2.08),
        ("Morlun, Devourer of Spiders", "theirs", BRAWL, 1.46),
        # half of X, rounded down: one
        ("Hydroid Krasis", "yours", LIMITED, 0.69),
        # colours: 1 - .188 colourless + .098 multicoloured
        ("Breathe Your Last", "yours", LIMITED, 0.66),
        ("Breathe Your Last", "yours", BRAWL, 0.51),
        # their creature's toughness, 2.48 and 2.70
        ("Condemn", "theirs", LIMITED, -1.84),
        ("Condemn", "theirs", BRAWL, -1.66),
        # what a cost gave up: a nonland card's mana value, 3.01
        ("Blast of Genius", "theirs", LIMITED, 1.88),
        ("Blast of Genius", "theirs", BRAWL, 1.24),
        # no Brawl count of Shrines: itself, two life, on each upkeep it is out
        ("Honden of Cleansing Fire", "yours", BRAWL, 2.64),
        # two life for each creature of yours
        ("Peach Garden Oath", "yours", LIMITED, 3.9),
        # your lands at the least, all colourless
        ("Breaker of Creation", "yours", LIMITED, 3.75),
        ("Breaker of Creation", "yours", BRAWL, 2.37),
        # as it dies: .482 of one-drops x 1.145 x .95, x its last known power (CR
        # 608.2h), the printed 1 and a counter for a card that left your graveyard: .38
        # a game for a permanent that stays (Dredger's Insight), .7 of it by its death
        ("Willow Geist", "yours", LIMITED, 0.66),
    ],
)
def test_the_amounts_of_the_fix_round_by_hand(name, part, board, by_hand):
    assert _between(_part(name, board, part), by_hand)


def test_a_library_card_looked_at_is_read_as_a_revealed_one():
    # 3.01 for a nonland card, less the lands: 1.73 a use
    card = test_card("Sorin the Mirthless")
    link = next(x for x in card_life_links(card) if x.route == "lose")
    got = how_many.amount_on(link.amount_key, link, card, LIMITED, 4)
    assert got == pytest.approx(1.73, abs=0.02)
    assert li.link_moved(link, card, LIMITED).yours < 0


def test_the_spells_mana_value_and_half_your_life_are_read():
    citadel = _part("Bolas's Citadel", LIMITED, "yours")
    assert -5.0 <= citadel <= -3.5
    # half of 18 or so on each attack it makes
    assert -4.9 <= _part("Ebonblade Reaper", LIMITED, "yours") <= -3.9


def test_a_sacrifice_of_itself_reads_its_own_power():
    card = test_card("Syr Ginger, the Meal Ender")
    link = next(x for x in card_life_links(card) if x.route == "gain")
    assert link.amount_key == "own:power"


def test_a_loss_counted_on_each_end_step_is_your_own_alone():
    # two a round before (4.60): the other player's turn is uncounted
    assert _between(_part("Archfiend of Despair", LIMITED, "theirs"), 2.30)


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_a_total_over_your_creatures_almost_never_met_moves_no_life(board):
    # Betor, Kin to All: "if creatures you control have total toughness 40 or
    # greater, each opponent loses half their life". A 5/7 and whatever else is out
    # seldom add to 40: nothing, with its word (not .7 of half a life total)
    card = test_card("Betor, Kin to All")
    got = li.life_moved(card, BOARDS[board])
    assert got.theirs == 0
    assert [word for word, _verb in got.left] == [li.UNCOUNTED_TOTAL]
    (link,) = card_life_links(card)
    assert link.total_asked == 40
    # Painful Quandary asks no total
    (other,) = card_life_links(test_card("Painful Quandary"))
    assert other.total_asked == 0
