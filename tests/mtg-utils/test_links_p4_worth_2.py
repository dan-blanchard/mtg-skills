"""Slice p4-worth-2: what an opponent gives up in place of a line's effect, a price paid
one of several ways, an opponent's own token, an Aura that sacrifices itself.

Every range is a figure worked by hand from limited's pinned figures (cast shares, turns
out, rents), a tenth or so either way; the arithmetic stands beside it."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import draws, life, life_impact, rare_conditions
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import LIMITED

FAMILY = {f.name: f for f in fm.FAMILIES}


def _figure(name: str, family: str, part: str) -> float:
    card = testkit.test_card(name)
    figures = fm.read_by_face(FAMILY[family], card, LIMITED, None)
    return next((f.value for f in figures if f.part == part), 0.0)


@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # a four-drop creature cast at .789, delivered at .95, a line that comes once: 3
        # life in .5993 of the cases, a card in .2030 (counted twice)
        ("Thornplate Intimidator", "life", "theirs", 1.33, 1.37),
        ("Thornplate Intimidator", "draw", "theirs: cards lost", 0.148, 0.156),
        # .337 end steps a copy after life gained or lost (.259 before a gain was counted in
        # the sets that ask), each turn's row: life in .5188, a card in .2803
        ("Starseer Mentor", "life", "theirs", 0.485, 0.512),
        ("Starseer Mentor", "draw", "theirs: cards lost", 0.087, 0.0925),
        # .80 end steps with delirium x .95 x two damage x .5188: it deals none to who paid
        ("Osseous Sticktwister", "life", "theirs", 0.77, 0.81),
        ("Osseous Sticktwister", "draw", "theirs: cards lost", 0.207, 0.219),
        # "you may discard a card. If you do, draw a card": a quarter of a card for one
        # changed, x .95, x how often a card is in hand as the line comes, by what brings
        # it: .8144 taps x .934; 1.243 landfalls (as often as lands come, not once a
        # game: the hand is counted) x .916; .7823 casts x .940, two cards drawn for one
        ("Volatile Wanderglyph", "draw", "yours", 0.178, 0.184),
        ("Rydia, Summoner of Mist", "draw", "yours", 0.265, 0.275),
        ("Witch's Mark", "draw", "yours", 0.865, 0.881),
        # 1.939 first main phases x .956: the play of one of two cards, .712 a use, and
        # the card given up for it
        ("Party Thrasher", "draw", "yours", 1.29, 1.35),
        ("Party Thrasher", "draw", "yours: cards given up", 1.72, 1.80),
        # 1.939 combats it can attack in x .956 (.7 of the turns with a card before)
        (
            "Furyblade Vampire",
            "boost",
            "yours",
            0.945,
            0.984,
        ),  # the step on the same creature, 2026-12-25
        # "discard a card or sacrifice a creature": an offer nobody counted, .7 and .3
        ("Polygraph Orb", "life", "theirs", 0.71, 0.75),
        # two cards at .7, one at .3 (1.7), of a two-drop's enters: .782 x .95 of each,
        # their hand holding fewer on some turns
        ("Bandit's Talent", "draw", "theirs: cards lost", 0.95, 1.27),
        # one of three prices, paid once, read as the life, which is always there: 4 with
        # a seven-drop's cast (.615), and no card beside it. HIGH: of 12,815 casts with a
        # card in hand and more than four life, .30 lost four life and .48 a card (SNC)
        ("Dusk Mangler", "life", "yours", -2.70, -2.22),
        ("Dusk Mangler", "draw", "yours: cards given up", 0, 0),
        # their loss of 3 at chapter II (1.68) less the Food chapter I gives them too
        # (.738 cast x .698 eaten x 3 x .95, less the games that end: 1.37)
        ("Oath of the Grey Host", "life", "theirs", 0.27, 0.34),
        ("Oath of the Grey Host", "life", "yours", 1.25, 1.55),
        # the third attack of its bearer at .42 a turn, while the Aura is out: .15 of the
        # copies seen, 3 damage at .95
        ("Ordeal of Purphoros", "life", "aimed", 0.36, 0.47),
        ("Ordeal of Purphoros", "leave", "theirs", 0.09, 0.14),
        # five damage whichever way the die falls: a kill of five mana's use, once, of a
        # one-drop cast at .781; the Treasure in .55 of them
        ("Spiked Pit Trap", "leave", "theirs", 0.50, 0.72),
        # half of 16 life (own turn 6.2, a three-drop's mean) x .763 cast x .95 = 5.8; spree's
        # {2} beside it is the ways' to charge (4.75 in the readout)
        ("Rush of Dread", "life", "theirs", 5.2, 6.4),
    ],
)
def test_the_figures_worked_by_hand(card, family, part, low, high) -> None:
    assert low <= _figure(card, family, part) <= high


def test_nonbasic_lands_are_no_floor_of_one() -> None:
    """Sunspine Lynx: "deals damage to each player equal to the number of nonbasic lands
    that player controls": a deck often has none, so the line reads nothing, with its
    word, until they are counted."""
    card = testkit.test_card("Sunspine Lynx")
    (link,) = life.card_life_links(card)
    assert life_impact.amount_word(link, card, LIMITED) == life_impact.UNREAD_AMOUNT
    assert _figure("Sunspine Lynx", "life", "everyone") == 0


@pytest.mark.parametrize(
    ("card", "given"),
    [
        ("Perforating Artist", 1),
        ("Rottenmouth Viper", 1),
        ("Painful Quandary", 1),
        # its discard is the line's own effect, none in place of one
        ("Mind Rot", 0),
    ],
)
def test_the_card_an_opponent_gives_in_place(card, given) -> None:
    links = draws.card_draw_links(testkit.test_card(card))
    assert sum(link.in_place for link in links) == given


@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # the lines come .789, .337 and .80 times a copy, x .95, the permanent given on
        # .1977 of a line that comes once and .2009 of one at each end step
        ("Thornplate Intimidator", 0.144, 0.152),
        ("Starseer Mentor", 0.0625, 0.0665),
        ("Osseous Sticktwister", 0.148, 0.157),
        ("Polygraph Orb", 0, 0),
    ],
)
def test_the_permanent_an_opponent_gives_to_be_spared(card, low, high) -> None:
    read = fm.figures_of(FAMILY["leave"], testkit.test_card(card), LIMITED, None)
    given = {f.unit: f.value for f in read if f.part == fm.GIVEN_INSTEAD}
    assert low <= sum(given.values()) <= high
    # a creature as seldom as an edict that lets its victim pick another takes one
    creature = given.get(fm.CREATURES_REMOVED, 0)
    assert creature == pytest.approx(LIMITED.victim_creature * sum(given.values()))
    # and it is no removal of yours beside: one choice, never at full
    assert not sum(f.value for f in read if f.part == "theirs")


@pytest.mark.parametrize(
    ("card", "asks"),
    [
        ("Witch's Mark", True),
        ("Party Thrasher", True),
        ("Volatile Wanderglyph", True),
        # drawn first, then discarded; a cost; a whole hand; no price at all; a step of
        # an opponent's turn, which nobody counted
        ("Faithless Looting", False),
        ("Thrill of Possibility", False),
        ("Narset, Jeskai Waymaster", False),
        ("Divination", False),
        ("Lorehold, the Historian", False),
    ],
)
def test_which_draws_wait_for_a_card_in_hand(card, asks) -> None:
    links = [
        link
        for link in draws.card_draw_links(testkit.test_card(card))
        if link.route != "discard"
    ]
    assert links
    assert {rare_conditions.a_card_to_discard(link) is not None for link in links} == {
        asks
    }


def test_a_chapter_waits_for_a_card_in_hand_as_a_step_does() -> None:
    """Ral and the Implicit Maze, chapter II: a card is in hand at .956 of a step's lines,
    not at the .916 of another event."""
    asked = [
        rare_conditions.a_card_to_discard(link)
        for link in draws.card_draw_links(
            testkit.test_card("Ral and the Implicit Maze")
        )
        if link.route != "discard" and link.chapter
    ]
    assert asked == [pytest.approx(0.956, abs=0.001)]


def test_a_lone_unless_they_discard_gives_their_card() -> None:
    """Painful Quandary: "that player loses 5 life unless they discard a card": 1.944
    spells of theirs a copy (own_cast_rates, theirs), .95 delivered, the card given on
    what their choice leaves (.3): .554 cards lost."""
    assert 0.5 < _figure("Painful Quandary", "draw", "theirs: cards lost") < 0.61


def test_a_condition_and_their_choice_are_two_factors() -> None:
    """Perforating Artist: "if you attacked this turn, each opponent loses 3 life
    unless ...": 1.23 end steps a copy with an attack that turn (turn_counts) x 3 life
    x .95 x .5188 (what they leave of the choice at an end step) = 1.82; the raid at the
    condition value would be 2.35."""
    assert 1.7 < _figure("Perforating Artist", "life", "theirs") < 1.9


@pytest.mark.parametrize(
    ("card", "gives"),
    [
        ("Wizard's Rockets", True),
        ("Treasure Vault", True),
        # a filter at a fixed price
        ("Prophetic Prism", False),
    ],
)
def test_x_mana_for_x_paid_is_no_net_mana(card, gives) -> None:
    from mtg_utils._analysis.links import mana, mana_use

    links = mana.card_mana_links(testkit.test_card(card))
    got = [link for link in links if link.gives_x]
    assert bool(got) is gives
    assert {mana_use.link_word(link) for link in got} <= {mana_use.NO_NET}
    assert _figure(card, "mana", "had a use") == 0
