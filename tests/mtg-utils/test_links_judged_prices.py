"""What a use costs you beside its mana (2026-12-26): a price and what it buys at one
number of uses, a price of your choice at the least you have, a let-off by a payment.

Each range stands round a sum worked by hand from named inputs, shown in its comment;
which of them were written down before the code was asked, and which one missed, is in
``impact/judged-top-price/hand.tsv``.
"""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import own_counts, paid
from mtg_utils._analysis.links.impact import BOARDS, Board
from mtg_utils._analysis.value_readout import card_readout

#: Limited with the cards' own logged counts, the board the judges read.
COUNTED = BOARDS["limited"]


def figure(name: str, family: str, part: str, board: Board = COUNTED) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def given_up(name: str, board: Board = COUNTED) -> float:
    """All permanents of yours a card's payments give up, whatever their kind."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == "removal"
        for one in read.figures
        if one.part.startswith(paid.PAID)
    )


# invariant: decision 267: off limited, look only that nothing crashes
@pytest.mark.parametrize(
    "name",
    [
        "Baylen, the Haymaker",
        "Bound by Moonsilver",
        "Burn, Burn, Tree and Fern",
        "Corpseberry Cultivator",
        "Dungeon Descent",
        "Earth-Cult Elemental",
        "Group Project",
        "Lunarch Mantle",
        "Pet Avengers",
        "Rush of Inspiration // Crackling Falls",
        "Skullport Merchant",
        "Splitskin Doll",
        "Stir Up Trouble",
        "The Bath Song",
        "Twisted Riddlekeeper",
        "Vaultguard Trooper",
        "Vayne's Treachery",
        "Wretched Gryff",
        "Battlewing Mystic",
        "Chart a Course",
        "Curious Forager",
        "Fugitive Codebreaker",
        "Great Arashin City",
    ],
)
@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_every_board_reads_them(name: str, board: str) -> None:
    assert not card_readout(testkit.test_card(name), BOARDS[board]).errors


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # MH3's log: "when this creature exploits a creature" .461 times a copy, for
        # .654 casts: a creature is given up that often (CR 702.110a, 702.110b)
        ("Infernal Captor", 0.44, 0.48),
        # PIO's .73 of its .81 casts
        ("Fell Stinger", 0.70, 0.76),
    ],
)
def test_an_exploit_gives_up_a_creature_as_often_as_it_is_taken(
    name: str, low: float, high: float
) -> None:
    assert low <= given_up(name) <= high


def test_a_seen_card_is_paid_for_only_when_it_is_played() -> None:
    """Reno and Rude: .93 hits a copy, the exiled card seen first (CR 608.2c): .7 x .5
    of them pay, as many as cards are played (.31 with the share delivered, .95)."""
    assert 0.30 <= given_up("Reno and Rude") <= 0.35
    assert 0.29 <= figure("Reno and Rude", "card draw", "yours") <= 0.33


def test_an_offer_after_the_gain_costs_its_card_as_often_as_it_is_taken() -> None:
    """Hypothesizzle: two cards x .67 casts x .95 = 1.28, less a card worth .75 of one
    on the .7 of the casts the damage is counted on: 1.28 - .64 x .7 x .75 = .94."""
    assert 0.90 <= figure("Hypothesizzle", "card draw", "yours") <= 0.98


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # the card's own log, no sum of mine: SIR's log has the move .182 times a copy, and nothing counts
        # what it buys: .18 permanents, not .81
        ("Bound by Moonsilver", 0.17, 0.19),
        # LCI's log: .255 a copy, not .61
        ("Dauntless Dismantler", 0.24, 0.27),
    ],
)
def test_a_price_for_what_nobody_counts_is_held_by_its_own_log(
    name: str, low: float, high: float
) -> None:
    assert low <= given_up(name) <= high


@pytest.mark.parametrize("name", ["Barbarian Ring", "Nomad Stadium"])
def test_a_land_with_threshold_goes_as_often_as_its_effect_comes(name: str) -> None:
    """Such a land's one use, .355 a copy, on the turns seven cards lie in the average
    graveyard by then, about .45 of them: .14 to .19 uses, each one land (CR 602.2b).
    Worked by hand AFTER the code had printed .17 for the ring: no blind check."""
    assert 0.14 <= given_up(name) <= 0.19


def test_the_shot_and_the_land_are_one_use() -> None:
    """Barbarian Ring: 2 damage at a player at each use, .16 x 2 x .95 = .31; or a
    creature of toughness 2 or less, there to be shot on about .7 of the uses."""
    assert 0.27 <= figure("Barbarian Ring", "life", "aimed") <= 0.36
    assert 0.09 <= figure("Barbarian Ring", "removal", "theirs") <= 0.14


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # casts a copy x the counted share of them that gave one up
        # (``data/ways_given.json``: given_up), each its own card's: .798 x .666 = .53
        ("Stir Up Trouble", 0.5, 0.56),
        # .686 x .647 = .444
        ("Wretched Gryff", 0.42, 0.47),
        # .621 x .480 = .298, not the .53 cast on fewer than eight lands
        ("Twisted Riddlekeeper", 0.28, 0.32),
        # .715 x .146 = .104
        ("Crabomination", 0.09, 0.12),
        # a kicker for a larger effect, .825 x .356 = .294
        ("Vayne's Treachery", 0.28, 0.31),
        # a bargain for one, .847 x .243 = .206; for a third damage and a scry,
        # .876 x .289 = .253; for mana, .649 x .302 = .196 and .749 x .741 = .555
        ("Candy Grapple", 0.19, 0.22),
        ("Torch the Tower", 0.24, 0.27),
        ("Ice Out", 0.18, 0.21),
        ("Hamlet Glutton", 0.53, 0.58),
    ],
)
def test_a_permanent_is_given_on_the_counted_share_of_the_casts(
    name: str, low: float, high: float
) -> None:
    assert low <= given_up(name) <= high


def test_what_a_payment_buys_comes_as_often_as_it_is_paid() -> None:
    """Torch the Tower's scry stands at its .253 bargained casts, a quarter of a card
    each, x .95: .06; and its third damage there too: .876 casts x .95 x (.711 x the
    .74 a Stab takes + .289 x about .87) = .65 (G793)."""
    assert 0.05 <= figure("Torch the Tower", "card draw", "yours") <= 0.07
    assert 0.6 <= figure("Torch the Tower", "removal", "theirs") <= 0.66


@pytest.mark.parametrize(
    ("name", "low", "high", "word"),
    [
        # an emerge nobody counted: its casts on turns short of eight lands
        ("Elder Deep-Fiend", 0.4, 0.54, "HIGH for an emerge"),
        # a kicker nobody counted, for a bite of unknown size: .827 casts at even odds
        ("Chocobo Kick", 0.37, 0.45, "HIGH for a kicker"),
    ],
)
def test_a_price_nobody_counted_says_which_way_it_errs(
    name: str, low: float, high: float, word: str
) -> None:
    assert low <= given_up(name) <= high
    said = [
        word
        for read in card_readout(testkit.test_card(name), COUNTED).families
        for one in read.figures
        if one.part.startswith(paid.PAID)
        for word in one.words
    ]
    assert any(word in one for one in said)


# invariant: the counted shares are limited's: elsewhere a price reads as on the base
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [("Torch the Tower", 0.40, 0.43), ("Vayne's Treachery", 0.16, 0.19)],
)
def test_off_limited_a_price_is_paid_as_before(
    name: str, low: float, high: float
) -> None:
    assert low <= given_up(name, BOARDS["brawl"]) <= high


def creatures_lost(name: str) -> float:
    """The creatures of yours a card costs you, given up as a price or picked."""
    return figure(name, "removal", paid.PAID) + figure(name, "removal", "yours")


# invariant: a price of any permanent took no creature before this slice
def test_a_price_of_any_permanent_takes_no_creature() -> None:
    """ "{1}, Sacrifice a permanent": a land or a token goes first, and one is there."""
    for board in BOARDS.values():
        assert figure("Lunarch Mantle", "removal", paid.PAID, board) == 0
        assert given_up("Lunarch Mantle", board) > 0


COMMANDER = BOARDS["commander"]


@pytest.mark.parametrize(
    ("name", "board", "yours", "theirs"),
    [
        # cast by .69 of the copies with a creature there; you on 1 to 9 (.45), a creature
        # .155 of the time; they on every roll, twice on a 20 (1.05), .229 of the time
        ("Earth-Cult Elemental", COUNTED, (0.043, 0.054), (0.147, 0.18)),
        # a land or a token; .62 of the copies x 3 opponents, .59 with a creature x 1.05,
        # a quarter of them
        ("Earth-Cult Elemental", COMMANDER, (0, 0), (0.26, 0.32)),
        # 1.50 upkeeps with a creature of yours x .221 of any permanent; theirs .30
        ("Smokestack", COUNTED, (0.30, 0.36), (0.55, 0.65)),
        ("Smokestack", COMMANDER, (0, 0), (1.45, 1.7)),
        # 2.25 end steps x .221; the opponents one use, theirs to refuse
        ("Possessed Portal", COUNTED, (0.45, 0.55), (0.05, 0.1)),
        ("Possessed Portal", COMMANDER, (0, 0), (0.17, 0.21)),
        # lands and tokens barred: 1.45 and 1.85 upkeeps with a creature, .914 of them
        ("Doom Foretold", COUNTED, (1.2, 1.45), (1.55, 1.8)),
        # 1.69 upkeeps, nothing lesser there .21 of the time on turn 5, .04 on turn 12
        ("Doom Foretold", COMMANDER, (0.10, 0.16), (1.3, 1.5)),
    ],
)
def test_who_picks_gives_up_the_least_the_card_allows(
    name: str, board: Board, yours: tuple[float, float], theirs: tuple[float, float]
) -> None:
    for side, (low, high) in (("yours", yours), ("theirs", theirs)):
        assert low <= figure(name, "removal", side, board) <= high


@pytest.mark.parametrize(
    ("board", "creatures", "all_of_them"),
    [
        # 1.10 times it enters or attacks a copy: a creature .221 of them, a land .705
        (COUNTED, (0.22, 0.27), (1.0, 1.2)),
        # 1.02 times: a land, an artifact or an enchantment
        (COMMANDER, (0, 0), (0.95, 1.1)),
    ],
)
def test_another_permanent_of_yours_is_mostly_a_land(
    board: Board, creatures: tuple[float, float], all_of_them: tuple[float, float]
) -> None:
    name = "Korvold, Fae-Cursed King"
    lost = figure(name, "removal", "yours", board)
    assert creatures[0] <= lost <= creatures[1]
    assert all_of_them[0] <= lost + given_up(name, board) <= all_of_them[1]
    lands = figure(name, "removal", f"{paid.PAID} land", board)
    assert lands > 0.5 * (lost + given_up(name, board))


@pytest.mark.parametrize("name", ["Eldrazi Ravager", "Breaker of Creation"])
def test_annihilator_takes_the_counted_share_of_creatures(name: str) -> None:
    """.42 and .35 of what they take (CR 702.86a), as the cards' own attacks tell."""
    low, high = {"Eldrazi Ravager": (0.09, 0.12), "Breaker of Creation": (0.13, 0.16)}[
        name
    ]
    assert low <= figure(name, "removal", "theirs") <= high
    assert card_readout(testkit.test_card(name), COUNTED).not_read == ()


def test_any_number_of_your_permanents_is_mostly_lands() -> None:
    """God-Eternal Bontu: "sacrifice any number of other permanents": one is read, .74
    of the copies seen, and it is still found where you want a creature of yours dead."""
    name, aimed = "God-Eternal Bontu", "yours, if aimed at your own"
    assert 0.14 <= figure(name, "removal", aimed) <= 0.19
    assert 0.68 <= figure(name, "removal", aimed) + given_up(name) <= 0.8
    assert figure(name, "removal", aimed, COMMANDER) == 0
    assert 0.5 <= given_up(name, COMMANDER) <= 0.65


def test_what_goes_in_a_creatures_place_stands_beside_it() -> None:
    """Joo Dee, One of Many: "sacrifice an artifact or creature": .55 uses on Commander,
    an artifact there for .55 of them on turn 5 and .75 on turn 8."""
    lost = figure("Joo Dee, One of Many", "removal", "yours", COMMANDER)
    assert 0.15 <= lost <= 0.25
    assert 0.5 <= lost + given_up("Joo Dee, One of Many", COMMANDER) <= 0.6


def test_a_token_may_go_so_no_creature_does() -> None:
    """ "You may sacrifice an artifact, enchantment, or token. If you don't, tap this
    creature": the tap is read beside the 0, and the line does not count as unread."""
    name = "Devouring Sugarmaw // Have for Dinner"
    assert figure(name, "removal", "yours, if aimed at your own") == 0
    assert figure(name, "removal", f"{paid.PAID} token") > 0
    assert card_readout(testkit.test_card(name), COUNTED).not_read == ()


# invariant: the stated quarter stands where the giver may decline
def test_who_may_decline_is_not_read_as_who_must_give() -> None:
    """Rakdos, Patron of Chaos: "target opponent may sacrifice two nonland, nontoken
    permanents": the .91 counted where they must is not his; a quarter of 1.10."""
    assert 0.24 <= figure("Rakdos, Patron of Chaos", "removal", "theirs") <= 0.31


def test_a_line_that_asks_again_and_again_says_low() -> None:
    for name, board in (
        ("Smokestack", COUNTED),
        ("Doom Foretold", COMMANDER),
        ("Korvold, Fae-Cursed King", COMMANDER),
    ):
        said = [
            word
            for read in card_readout(testkit.test_card(name), board).families
            if read.family == "removal"
            for one in read.figures
            if one.part.startswith("yours")
            for word in one.words
        ]
        assert any("LOW: a line that asks turn after turn" in one for one in said), name


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # .323 casts x .95 x (2 - .240 x .75): the discard on .240 of its own casts
        ("Rush of Inspiration // Crackling Falls", COUNTED, 0.53, 0.58),
        # .65 casts x (2 - .3 x .75): paid when it can be, the ladder's step
        ("Rush of Inspiration // Crackling Falls", COMMANDER, 1.1, 1.2),
        # .68 casts x (3 - .625 x .75): the {2} is seldom there beside its own four
        ("Waterbending Lesson", COUNTED, 1.66, 1.78),
        # .584 casts x (3 - .3 x .75)
        ("Waterbending Lesson", COMMANDER, 1.57, 1.67),
    ],
)
def test_your_own_unless_is_paid_when_it_can_be(
    name: str, board: Board, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours", board) <= high


def test_the_mantles_price_is_no_more_than_its_log() -> None:
    """One permanent for each time the ability it hands out was used: 6,194 times over
    14,269 copies, .50 a copy at the average copy's turns (``handed``)."""
    assert 0.47 <= given_up("Lunarch Mantle") <= 0.52


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 1.379 end steps logged a copy, a permanent at each
        ("Tragedy Feaster", 1.3, 1.45),
        # .502 attacks and .153 blocks
        ("Bebop & Rocksteady", 0.6, 0.71),
    ],
)
def test_a_permanent_of_yours_given_for_nothing_is_a_loss(
    name: str, low: float, high: float
) -> None:
    lost = figure(name, "removal", "yours") + figure(
        name, "removal", "yours, if aimed at your own"
    )
    assert low <= lost + given_up(name) <= high
    # .22 of them, a creature there most of the time (Tragedy Feaster's own casts)
    assert 0.17 <= lost / (lost + given_up(name)) <= 0.25


@pytest.mark.parametrize(
    ("name", "low", "high", "tokens"),
    [
        # half of its .407 payments find its Treasure unspent, of the other half .143
        # take a creature
        ("Namazu Trader", 0.12, 0.17, 0.203),
        # half of its .620 counted ones find one of the 1/1s it brought, of the other
        # half .68 take a creature
        ("Baron Bertram Graywater", 0.19, 0.23, 0.310),
    ],
)
def test_a_cards_own_token_goes_before_a_creature_or_an_artifact(
    name: str, low: float, high: float, tokens: float
) -> None:
    assert low <= creatures_lost(name) <= high
    given = figure(name, "removal", f"{paid.PAID} token")
    assert given == pytest.approx(tokens, abs=0.025)


def test_a_cards_own_treasure_pays_before_a_creature() -> None:
    """Skullport Merchant brings one Treasure a cast (.895) and pays with a creature or
    a Treasure, 1.19 times a copy as counted: half of the Treasures are there unspent
    (even odds), .448, and the other .742 uses take a creature."""
    assert 0.70 <= creatures_lost("Skullport Merchant") <= 0.78
    assert 1.15 <= given_up("Skullport Merchant") <= 1.23


# invariant: "sacrifice this artifact", handed out, is no artifact of your choice
def test_a_granted_ability_that_gives_up_its_bearer_is_no_pick() -> None:
    assert figure("Ragost, Deft Gastronaut", "removal", f"{paid.PAID} artifact") == 0


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .944 casts x .95 x (1 - .219 x .75): the discard counted on its own casts
        # (DSK), its player waits for the small creature; the average board says .505.
        # .30 for .219 since 2026-12-31: let off as the average deck is, .557 to its
        # holders' .621
        ("Splitskin Doll", 0.64, 0.75),
        # 1.683 cards x (1 - .271 x .75 / 2): counted on its own casts (LCI)
        ("Chart a Course", 1.46, 1.54),
    ],
)
def test_a_discard_unless_is_made_as_often_as_its_own_casts_made_it(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours") <= high


# invariant: limited read it so on the base; the range now shuts out "seldom"
def test_a_discard_unless_you_pay_is_mostly_paid_off() -> None:
    """Rush of Inspiration: "unless you pay {E}{E}" (CR 118.12a): .323 casts x .95 x
    (2 - .3 x .75) = .54, not the .59 of "seldom". Its log shows the discard on a
    quarter of its casts."""
    card = "Rush of Inspiration // Crackling Falls"
    assert 0.52 <= figure(card, "card draw", "yours") <= 0.57


# invariant: a card that draws seven never took the small hand of one that draws two
def test_a_wheel_takes_the_hand_there_is() -> None:
    """Weftwalking: .52 arrivals cast x .95 x (7 drawn - the 3.2 cards of an average
    hand on those turns, land and all) = 1.88; by the small hands of a card that draws
    two it would be 2.5."""
    assert 1.7 <= figure("Weftwalking", "card draw", "yours") <= 2.05


def test_a_let_off_read_for_the_average_deck_says_it_is_low(monkeypatch) -> None:
    """Splitskin Doll as if nobody had counted its discards (counted, it says nothing)."""
    monkeypatch.setattr(own_counts, "discard_made", lambda *_asked: None)
    (draw,) = [
        one
        for read in card_readout(testkit.test_card("Splitskin Doll"), COUNTED).families
        for one in read.figures
        if (read.family, one.part) == ("card draw", "yours")
    ]
    assert any("LOW: a deck that plays the card" in word for word in draw.words)


# invariant: a rare let-off is not read as the usual case
def test_a_rare_let_off_keeps_its_discard() -> None:
    """Oblivious Bookworm, counted since 2026-12-31: 3.163 draw steps x .87 taken x
    (1 - .777 discards x .75) x .95; let off at every use it would draw 2.6."""
    assert 0.95 <= figure("Oblivious Bookworm", "card draw", "yours") <= 1.25


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Corpseberry Cultivator", "three cards of your graveyard go before a Food"),
        ("Curious Forager", "no number gives a card in your graveyard a worth"),
        ("Great Arashin City", "no number gives a card in your graveyard a worth"),
    ],
)
# invariant: three prices this slice gives no figure (Group Project's has one now)
def test_a_price_without_a_figure_is_said_with_its_reason(name: str, word: str) -> None:
    """A forage, cards exiled from your graveyard. (The creatures tapped for a sorcery's
    flashback have a figure since 2026-12-27.)"""
    said = card_readout(testkit.test_card(name), COUNTED).prices
    assert any(word in one for one in said)


def test_what_emerge_takes_is_said_to_have_no_figure_only_where_it_has_none() -> None:
    card = testkit.test_card("Wretched Gryff")
    for board, unsaid in ((COUNTED, False), (BOARDS["brawl"], True)):
        said = card_readout(card, board).prices
        assert any("given in place of its mana" in one for one in said) is unsaid


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # two chapters x .527 a copy x the share of one more mana spent on own turns
        # 6 to 9, .36 to .24
        ("Burn, Burn, Tree and Fern", 0.24, 0.38),
        # .753 counted chapters x .30, the share of one more mana about own turn 7
        ("The Legend of Roku // Avatar Roku", 0.19, 0.27),
        # .503 uses x two more mana on those turns, .3 to .4 spent of each
        ("The Bath Song", 0.28, 0.42),
    ],
)
def test_a_chapters_mana_is_spent_less_than_a_ritual_cast_when_wanted(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "mana", "had a use") <= high


def test_a_cost_that_taps_a_legendary_creature_asks_for_one() -> None:
    """Dungeon Descent: .459 uses x the counted share of turns with a legendary creature
    out, .26 on own turn 4 to .40 on turn 10."""
    events = figure("Dungeon Descent", "effect events", "VentureIntoDungeon: yours")
    assert 0.14 <= events <= 0.2


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .559 offers logged x .627 taken (its decks have two tapped creatures no more
        # often than others) x .95 x (2 - .65 cards given at each one taken)
        ("Vaultguard Trooper", 0.42, 0.47),
        # .742 x .70, under its 1.16 offers x .558 taken, x .95 x (2 - .76)
        ("Byway Barterer", 0.57, 0.66),
        # .285 logged uses x .95 x (2 - .78)
        ("Battlewing Mystic", 0.29, 0.38),
    ],
)
def test_a_hand_given_up_by_choice_is_a_small_one(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "card draw", "yours") <= high


# invariant: the price the base had; the kind check must not reach a mana line
def test_a_mana_lines_tap_is_charged_as_often_as_its_mana_is_read() -> None:
    """Baylen, the Haymaker: "Tap two untapped tokens you control: Add one mana": the
    kind tapped is asked of neither the price nor the mana (G793)."""
    taps = figure(
        "Baylen, the Haymaker", "prices", "yours: creatures tapped as a price"
    )
    assert -0.54 <= taps <= -0.49


# invariant: the figures of the base (.405 and .278 on Brawl), which the rule for one
# permanent of your choice must not reach
@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # all nonland permanents but one of each kind
        ("Tragic Arrogance", 0.36, 0.45),
        # half the permanents you control
        ("Pox Plague", 0.24, 0.32),
    ],
)
def test_a_sacrifice_of_half_or_of_all_but_some_still_takes_your_creatures(
    name: str, low: float, high: float
) -> None:
    assert low <= figure(name, "removal", "yours", BOARDS["brawl"]) <= high
