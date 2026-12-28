"""What a sheet never said, or said of one arm alone (ADR-0070's amendment of 2026-12-26
of that name): real cards on limited's board, each worked by hand first."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import countering as co
from mtg_utils._analysis.links import errs, gates, own_counts
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.animated import presence
from mtg_utils._analysis.links.boost_impact import FIRST_COUNT, boosted
from mtg_utils._analysis.links.countering import card_countering_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.effect_events import SPELL_RETURNED
from mtg_utils._analysis.links.families import (
    FAMILIES,
    effect_event_links,
    figures_of,
)
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils._analysis.links.life_impact import FOOD_EATEN, input_status
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.protection import card_protection_links
from mtg_utils._analysis.value_readout import card_readout, option_readouts
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]
BRAWL = BOARDS["brawl"]


def _figure(card: dict, family: str, part: str, board=LIMITED) -> float:
    """``card``'s figure on limited's board, its own logged counts read."""
    fam = next(one for one in FAMILIES if one.name == family)
    found = figures_of(fam, card, board, None)
    return sum(one.value or 0 for one in found if one.part == part)


# ── one token, eaten or given up ─────────────────────────────────────────────────────
# invariant: a payer's share does not move; it breaks where nobody reads the payer's
@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # one Food and a line that pays with one: .82 made a copy, .256 eaten; its own
        # log .78. The Clue's share less what it gives up read .90
        ("Sweettooth Witch", 0.45, 0.8),
        # its spell half brings the Food its creature gives up: .74 made; its log .60
        ("Hollow Scavenger // Bakery Raid", 0.4, 0.68),
        # .81 Foods eaten at .256 = .62, less the .19 her draw costs: .362 draws logged,
        # .556 of them in the average deck, which holds fewer Foods; it read -.34
        ("Greta, Sweettooth Scourge", 0.3, 0.55),
        # .84 made in The Lord of the Rings' decks that give Foods up, .378 eaten. Where
        # he is alone .45 a cast is; it read none
        ("Samwise Gamgee", 0.75, 1.1),
    ],
)
def test_a_food_given_up_is_not_eaten_too(name, least, most):
    """One Food is eaten or given up, never both (CR 701.21a): a card that gives them
    up itself reads the share eaten in decks that do, which holds what is given up."""
    assert least < _figure(test_card(name), "life", "yours") < most


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .78 to .82 Foods a copy, eaten as often as in every deck of its sets
        ("Savor", 0.8, 1.2),  # Bloomburrow, .410: .96
        ("The Witch's Vanity", 0.55, 0.85),  # Wilds of Eldraine, .285: .68
        ("Bake into a Pie", 1.15, 1.4),  # Foundations, .634: 1.28
    ],
)
def test_a_food_is_eaten_as_often_as_in_the_decks_of_its_sets(name, least, most):
    """The share of Clues cracked, .698, read them all alike: 1.63, 1.66 and 1.41."""
    assert least < _figure(test_card(name), "life", "yours") < most


def test_a_token_another_line_gives_up_says_its_share_is_high():
    """Ezrim's Clues pay for a keyword too and Magda's Treasures for a Dragon, both at
    the share of every deck's tokens. Thraben Inspector gives none up but to draw, and
    Deadly Dispute's price is paid before its Treasure is there (CR 601.2h)."""
    of = {
        "Ezrim, Agency Chief": card_draw_links,
        "Magda, the Hoardmaster": card_mana_links,
        "Thraben Inspector": card_draw_links,
        "Deadly Dispute": card_mana_links,
    }
    said = {
        name: any(
            errs.GIVEN_BESIDE in errs.of_link(link, card, LIMITED)
            for card in [test_card(name)]
            for link in links(card)
        )
        for name, links in of.items()
    }
    assert said == {
        "Ezrim, Agency Chief": True,
        "Magda, the Hoardmaster": True,
        "Thraben Inspector": False,
        "Deadly Dispute": False,
    }


@pytest.mark.parametrize(
    ("name", "gross"),
    [
        ("Collector's Vault", True),  # {2}, {T}: draw, discard, a Treasure
        ("Reckless Lackey", True),  # {2}{R}, itself: a card and a Treasure
        ("Boneyard Desecrator", True),  # {1}{B}, a creature: a counter, a Treasure
        ("Jolene, Plundering Pugilist", False),  # at an attack, for nothing
    ],
)
def test_a_treasure_beside_what_the_use_is_paid_for_says_it_is_gross(name, gross):
    """One use is paid once and the token comes with it (CR 602.2b, 608.2c); nobody
    charges the mana (G805)."""
    (mana,) = (
        one
        for one in card_readout(test_card(name), LIMITED).families
        if one.family == "mana"
    )
    words = [word for one in mana.figures for word in one.words]
    assert any(word.startswith("HIGH (G805)") for word in words) is gross


# ── a hand given up when it is nearly empty ──────────────────────────────────────────
def test_an_offer_for_as_many_cards_as_spells_cast_is_read_off_its_own_uses():
    """Narset, Jeskai Waymaster: 1.66 offers a copy, .344 of them taken, each for 2.05
    cards and .99 given up (hands.py): 1.66 x .344 x 1.06 x .95 = .58 cards. No file
    held how many spells she counts, so the line had no figure."""
    narset = test_card("Narset, Jeskai Waymaster")
    assert 0.45 < _figure(narset, "draw", "yours") < 0.7


def test_the_hand_given_up_is_the_one_its_players_held():
    """Fugitive Codebreaker is turned up .24 times a copy with .54 cards in hand: .24 x
    (3 - .54) x .95 = .55 cards; the hands of fewer than three cards, 1.1 on average,
    read .41. Stoke Genius is cast .47 times with .58 cards: .47 x 1.42 x .95 = .63."""
    assert 0.48 < _figure(test_card("Fugitive Codebreaker"), "draw", "yours") < 0.63
    stoke = test_card("Hearth Elemental // Stoke Genius")
    assert 0.57 < _figure(stoke, "draw", "yours") < 0.7


# invariant: right on the base, and red on the review's mutation of it
def test_the_hand_of_a_spell_half_is_counted_on_limited_alone():
    """Stoke Genius' .58 cards are limited's own casts': Brawl reads no such count."""
    stoke = test_card("Hearth Elemental // Stoke Genius")
    (drawn,) = (
        (half, link)
        for half in (stoke, stoke.get(gates.OTHER_HALF))
        if half
        for link in card_draw_links(half)
        if link.hand
    )
    half, link = drawn
    assert own_counts.hand_given(half, link, LIMITED) == pytest.approx(0.58, abs=0.02)
    assert own_counts.hand_given(half, link, BOARDS["brawl"]) is None


# ── as many as discarded ─────────────────────────────────────────────────────────────
def test_as_many_as_it_draws_are_discarded():
    """Horrid Shadowspinner draws as many as its power, two, and discards that many: .63
    attacks x .95 x 2 = 1.2 each way, 1.2 cards seen past what is kept at a quarter: .30.
    Spymaster's Vault's connive X (CR 701.50a) is .65 uses a copy at 1.6 cards each
    way: X is the deaths of a turn that had one, for nobody pays for none: .24."""
    assert 0.24 < _figure(test_card("Horrid Shadowspinner"), "draw", "yours") < 0.36
    assert 0.2 < _figure(test_card("Spymaster's Vault"), "draw", "yours") < 0.31


def test_the_cards_exchanged_are_worth_what_any_exchange_is():
    """Colossus of the Blood Age: "discard any number of cards, then draw that many cards
    plus one", .29 a copy, 1.05 cards exchanged each time (hands.py): .28 x (1 + .26) =
    .35 cards. The one card alone read .28."""
    colossus = test_card("Colossus of the Blood Age")
    assert 0.32 < _figure(colossus, "draw", "yours") < 0.4


# invariant: it breaks where the asker is among the cards exchanged
def test_cards_exchanged_that_nobody_counted_are_half_of_the_hand():
    """Brass's Tunnel-Grinder, the same line as it enters: .79 for the card past the ones
    discarded, and half of the hand it leaves (1.8; its log has 1.33 a cast) as a look, a
    quarter each: .83 x .45 = .37 beside it. The one card alone read .79."""
    grinder = test_card("Brass's Tunnel-Grinder // Tecutlan, the Searing Rift")
    assert 1.0 < _figure(grinder, "draw", "yours") < 1.22


def test_a_counter_bought_with_a_discard_comes_as_often_as_the_discard():
    """Inti, Seneschal of the Sun: "you may discard a card. When you do, put a +1/+1
    counter ...": 2.13 attacks logged with it out, the discard made on .82 of them, an
    attacker there on .95: 1.65 counters. Held to one a game by a condition that is its
    own offer, it read .65."""
    inti = test_card("Inti, Seneschal of the Sun")
    assert 1.4 < _figure(inti, "boost", "counters placed") < 1.9


# ── a Role's own trigger ─────────────────────────────────────────────────────────────
# invariant: right on the base, and red on the review's mutation of it
def test_a_sorcerer_role_scries_as_its_creature_attacks():
    """CR 111.10n: "Whenever this creature attacks, scry 1". Unassuming Sage: .67 Roles
    a copy x .95 on its delivery twice, .7 attacks each after the turn it comes, a scry
    at a quarter of a card: .1. Spellbook Vendor makes 1.8 on creatures that may attack
    at once, about 1.1 attacks each: .44. Living Lectern: its card, .43, and .08."""
    sage = _figure(test_card("Unassuming Sage"), "draw", "yours")
    assert 0.06 < sage < 0.13  # attacking the turn it comes it read .16
    assert 0.3 < _figure(test_card("Spellbook Vendor"), "draw", "yours") < 0.6
    assert 0.47 < _figure(test_card("Living Lectern"), "draw", "yours") < 0.57


# ── a kicker nobody counted ──────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "family", "part", "low"),
    [
        # kicked on .55 of the casts that were alone in their turn, .16 read
        ("In Thrall to the Pit", "removal", "theirs", True),
        # its kicked casts are counted (data/kicked_spells.json)
        ("Tolarian Geyser", "life", "yours", False),
        ("Tolarian Geyser", "removal", "theirs", False),  # returned kicked or not
        ("Burst Lightning", "removal", "theirs", False),  # {4}, no other colour
        ("Yavimaya Iconoclast", "boosts", "yours", False),  # its own kicks are counted
    ],
)
def test_what_only_a_kicked_spell_does_says_it_reads_low(name, family, part, low):
    """CR 702.33a: a kicker of a colour the spell has not is read at the turns whose
    lands pay both; its players hold the spell for it."""
    (read,) = (
        one
        for one in card_readout(test_card(name), LIMITED).families
        if one.family == family
    )
    words = [w for fig in read.figures if fig.part == part for w in fig.words]
    assert any(word.startswith("LOW (CR 702.33a)") for word in words) is low


# ── a spell sent back from the stack ─────────────────────────────────────────────────
def test_a_spell_sent_back_is_the_other_arm_of_the_permanents():
    """Sink into Stupor and Aang's airbend send a spell back to be cast again: learned
    as Reprieve's is, beside the permanent's figure, marked as the target's second
    option; Sink, played as its land or cast at one of the two, has three. Sudden Setback's goes to its owner's library: read as Memory Lapse is, .54
    casts a copy, each at a spell: at most .54."""
    aang = test_card("Aang, Swift Savior // Aang and La, Ocean's Fury")
    sink = test_card("Sink into Stupor // Soporific Springs")
    for card in (sink, aang):
        (sent,) = effect_event_links(card)
        assert sent.verb == SPELL_RETURNED
        assert _figure(card, "leave", "theirs") > 0
    assert sent.option is not None
    assert sent.option.option == 1
    for card, uses in ((sink, 3), (aang, 1)):
        ways = [
            {
                one.family
                for one in way.families
                if any(fig.value for fig in one.figures)
            }
            for way in option_readouts(card, LIMITED)
        ]
        assert len(ways) == 1 + uses  # what always happens beside them
        assert not any({"removal", "effect events"} <= way for way in ways)
        assert any("removal" in way for way in ways)
        assert any("effect events" in way for way in ways)
    setback = test_card("Sudden Setback")
    (link,) = co.card_stack_links(setback)
    assert link.sent_back
    assert link.option is not None
    assert not card_countering_links(setback)  # no counter: ward asks, a role reads
    stopped = _figure(setback, "countering", "measured")
    stopped += _figure(setback, "countering", "inferred")
    assert 0.3 < stopped < 0.54


# invariant: right on the base, and red on the review's mutation of it
def test_a_target_that_is_a_spell_alone_is_no_choice():
    """Reprieve returns a spell, nothing else: what it always does (CR 112.1)."""
    (sent,) = effect_event_links(test_card("Reprieve"))
    assert sent.verb == SPELL_RETURNED
    assert sent.option is None


# invariant: right on the base, and red on the review's mutation of it
def test_a_spell_exiled_with_no_leave_to_cast_it_is_not_sent_back():
    """Spell Queller holds the spell for as long as it is out: its owner casts it again
    only once it leaves, which is no delay of one turn (Reprieve's, airbend's)."""
    links = effect_event_links(test_card("Spell Queller"))
    assert SPELL_RETURNED not in {link.verb for link in links}


# ── attacking as it left ─────────────────────────────────────────────────────────────
# invariant: right on the base, and red on the review's mutation of it
def test_a_creature_returned_was_attacking_at_the_targets_share():
    """Desculpting Blast: "If it was attacking, create a 1/1 ...". An instant finds its
    target attacking as often as any aimed at one does: .54 Drones a copy. The third of
    a round's deaths that are of attackers is asked of a creature of YOURS that dies
    (Garna), and read .23 here."""
    assert 0.4 < _figure(test_card("Desculpting Blast"), "body", "yours") < 0.7


# ── the first count of two ───────────────────────────────────────────────────────────
# invariant: right on the base, and red on the review's mutation of it
def test_a_boost_by_the_first_of_two_counts_says_so():
    """Cid, Timeless Artificer: +1/+1 for each Artificer you control AND each in your
    graveyard: only the first is read, so the figure is LOW."""
    cid = test_card("Cid, Timeless Artificer")
    parts = [one for one in boosted(cid, LIMITED).parts if one.value]
    assert parts
    assert all(FIRST_COUNT in one.marks for one in parts)


# ── an effect hidden behind another's figure ─────────────────────────────────────────
def test_a_lifelink_beside_a_save_is_read_too():
    """Lotusguard Disciple gives lifelink and indestructible for the turn: the save was
    read, the lifelink set aside with it as a protection. One turn's lifelink on one
    creature of yours, .95 uses a copy: a tenth of a point, as it is alone. Ezrim gains
    ONE of vigilance, lifelink and hexproof: each read alone, the best counts, .58 times
    a copy (.663 as logged, .88 of it with the average deck's artifacts to give up)."""
    assert 0.08 < _figure(test_card("Lotusguard Disciple"), "boost", "yours") < 0.2
    ezrim = test_card("Ezrim, Agency Chief")
    assert 0.10 < _figure(ezrim, "boost", "yours") < 0.20
    assert _figure(ezrim, "protection", "yours") > 0.3


# ── a kind or a condition nobody asked ───────────────────────────────────────────────
def test_a_mode_that_gives_a_horse_away_asks_a_horse():
    """Bill Ferny, Bree Swindler: three Treasures for a Horse of yours (CR 700.2b), which
    .02 of the turns find: his one Treasure, .19 made a copy, is what he brings. Read at
    the one condition value the Horse's three won: .40."""
    bill = test_card("Bill Ferny, Bree Swindler")
    assert 0.12 < _figure(bill, "mana", "made") < 0.27


# invariant: the count of a kind on the board is asked for a Horse, not for its own
def test_a_treasure_given_away_is_the_one_the_card_makes():
    """Discerning Financier gives a Treasure for its card, .17 uses a copy: the average
    deck's count of Treasures (.02 of those uses) is none of its own."""
    financier = test_card("Discerning Financier")
    (given,) = [
        fig
        for fig in card_readout(financier, LIMITED).families
        if fig.family == "effect events"
    ]
    assert 0.12 < sum(fig.value for fig in given.figures) < 0.22


def test_a_save_on_a_saddled_mounts_attack_waits_for_the_saddle():
    """Unswerving Sloth is indestructible "whenever this creature attacks while saddled"
    (CR 702.171b): .608 of a Mount's attacks are. .61 points at every attack."""
    sloth = test_card("Unswerving Sloth")
    assert 0.3 < _figure(sloth, "protection", "yours") < 0.45


def test_up_to_x_modes_ask_that_x_is_one():
    """Bumi, King of Three Trials: "choose up to X, where X is the number of Lesson
    cards in your graveyard" (CR 700.2d): with none he does nothing. .65 of the turns a
    six-drop comes on hold one or more: the earthbend 7.43 points at every cast, 4.85.
    Hawkeye, Master Marksman's arrows are up to three in one use, and say so."""
    bumi = test_card("Bumi, King of Three Trials")
    assert 4 < _figure(bumi, "made body", "yours") < 5.8
    assert 1.2 < _figure(bumi, "boost", "yours") < 2
    assert 0.2 < _figure(bumi, "draw", "yours") < 0.38
    for link in card_life_links(test_card("Hawkeye, Master Marksman")):
        assert link.option is not None
        assert (link.option.chosen, link.option.more) == (1, 3)


def test_what_nobody_reads_beside_a_figure_says_so():
    """An emblem that is "no maximum hand size" alone beside the cards drawn, and a
    creature turned face up beside a boost, each had no line and no word."""
    for name, silent in (
        ("Spirit Water Revival", "CreateEmblem"),
        ("Hustle // Bustle", "TurnFaceUp/another"),
    ):
        row = fm.card_row(test_card(name))
        assert silent in {one for a in ac.classify(row) for one in a.silent}


def test_a_copy_bought_with_x_is_the_better_of_the_two():
    """Mockingbird may be a copy of what its X pays for: its own 1/1 flier 6.6 points,
    your average creature of the turn above it where there is one."""
    assert 7.2 < presence(test_card("Mockingbird"), LIMITED).value < 9.5


# ── options of one choice, and what was lost or not there ────────────────────────────
def test_the_options_of_one_choice_are_marked_on_every_row():
    """Orcish Medicine's lifelink OR its save (CR 608.2d); Windcrag Siege's Mardu line,
    learned beside Jeskai's Goblins."""
    (save,) = card_protection_links(test_card("Orcish Medicine"))
    assert save.option is not None
    assert (save.option.option, save.option.printed) == (1, 2)
    (mardu,) = learned_lines(test_card("Windcrag Siege"), LIMITED)
    assert mardu.option is not None
    assert mardu.option.choice.endswith("|entered")


def test_a_stolen_creature_given_up_is_a_removal():
    """In Thrall to the Pit, kicked (seven mana): the creature it took is sacrificed (CR
    701.21a), gone for good. .707 casts a copy, about a sixth of them kicked."""
    thrall = test_card("In Thrall to the Pit")
    assert 0.06 < _figure(thrall, "leave", "theirs") < 0.2


def test_a_death_on_the_attack_is_one_on_your_own_turn():
    """Garna, Bloodfist of Keld: .75 of your creatures die beside her; about a third of a
    round's do on your turn, when they can be attacking (CR 508.1a): .26 cards, and one
    damage for each of the rest, .49. At the one condition value: .52 and .23."""
    garna = test_card("Garna, Bloodfist of Keld")
    assert 0.2 < _figure(garna, "draw", "yours") < 0.34
    assert 0.4 < _figure(garna, "life", "theirs") < 0.6


def test_a_crafted_things_lines_come_as_often_as_it_is_crafted():
    """Clay-Fired Bricks is crafted .54 times a copy (CR 702.167a; logged): two Gnomes
    each time, .94 with the copies a game ends before; read from seven mana and an
    artifact in time, .32."""
    bricks = test_card("Clay-Fired Bricks // Cosmium Kiln")
    assert 0.75 < _figure(bricks, "body", "turned over: yours") < 1.08


# ── what six changes to the reads would break ────────────────────────────────────────


# invariant: it breaks where a Food given up stays on the board
def test_the_foods_given_up_are_gone_from_the_board():
    """Night of the Sweets' Revenge taps its Foods for mana while they are there: one
    given up is as gone as one eaten, so .55 mana had a use. Read eaten alone, .62."""
    night = test_card("Night of the Sweets' Revenge")
    assert 0.5 < _figure(night, "mana", "had a use") < 0.585


# invariant: it breaks where the share is called carried
def test_the_share_of_foods_eaten_is_measured_on_what_it_reads():
    """Every other counted input is carried on a life link; this one was counted on
    Foods."""
    (link,) = card_life_links(test_card("Savor"))
    assert input_status(FOOD_EATEN, LIMITED, link) == "measured"


# invariant: it breaks where one kicked instruction is enough for the word
@pytest.mark.parametrize("name", ["Urborg Repossession", "Tribute to Urborg"])
def test_what_is_done_unkicked_too_is_not_seldom_kicked(name):
    """Unkicked, one returns its creature card and the other gives -2/-2: the kicker
    brings more of the same, so neither line is only the kicked casts'."""
    card = test_card(name)
    links = [
        link for fam in FAMILIES for side in fam.sides for link in fam.built(card, side)
    ]
    assert links
    assert not any(
        errs.SELDOM_KICKED in errs.of_link(link, card, LIMITED) for link in links
    )


def test_a_treasure_is_gross_where_its_mana_is_read_and_the_uses_is_not():
    """Halo Scarab's {2} buys the Treasure alone. At its counted uses the Treasure's mana
    is read as kept for later and nothing is taken off for the {2}: gross. Where nobody
    counted it (Brawl) it is a filter that brings nothing, and nothing goes uncharged.
    Collector's Vault's comes with a card on every board."""
    said = {
        (name, board.name): any(
            errs.GROSS in errs.of_link(link, card, board)
            for card in [test_card(name)]
            for link in card_mana_links(card)
        )
        for name in ("Halo Scarab", "Collector's Vault")
        for board in (LIMITED, BRAWL)
    }
    assert said == {
        ("Halo Scarab", "limited"): True,
        ("Halo Scarab", "brawl"): False,
        ("Collector's Vault", "limited"): True,
        ("Collector's Vault", "brawl"): True,
    }
