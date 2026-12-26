"""What phase v0.148.0 types and the numbers read since: a card of your own hand exiled
or plotted, cards gathered and one cast, a pick another player makes, a base size set to
the X paid or to the size of the permanent whose ability it is. Ranges: the hand
figure a tenth or so either way, worked from limited's pinned figures."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, Board, bodies
from mtg_utils.testkit import test_card

GIVEN_UP = "yours: cards given up"
FREE_CAST = "CastFromZone: yours"


def _figure(card: dict, family: str, part: str) -> float:
    entry = next(f for f in (*fm.CARD_FAMILIES, *fm.FAMILIES) if f.name == family)
    assert entry.read is not None
    return sum(
        fig.value
        for side in getattr(entry, "sides", ("yours",))
        for fig in entry.read(card, LIMITED, side)
        if fig.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .781 x .95 cast, a hand of about four others that holds a nonland, nonartifact
        # card (.53 of a deck): .95
        ("Chrome Mox", "draw", GIVEN_UP, 0.63, 0.77),
        # a colourless card of seven or more is one cast in twenty where cards ask for
        # them (casts_by_set, `colourless|7`), and .76 lands seen with 3.6 other cards
        # in hand: .125
        ("Ugin's Labyrinth", "draw", GIVEN_UP, 0.11, 0.14),
        # .74 casts x .89: no Faerie of yours on the turn it is cast (the sets with
        # Faeries, `kinds_held`: one is there in .08 of turn 4, .15 of turn 8)
        ("Ego Drain", "draw", GIVEN_UP, 0.6, 0.72),
        # .8 cast, a hand of three to four others that holds a spell of three mana or
        # less (.4 of a deck): .8
        ("Kellan Joins Up", "effect_events", FREE_CAST, 0.58, 0.71),
        # 2.65 turns with the plus ability, a hand that holds one on .85 of them
        ("Jace Reawakened", "effect_events", FREE_CAST, 2.0, 2.5),
        # at its printed six mana (no delve): .72 turns out after the one it takes all
        # the mana of, a use of four mana on a fifth of them, x .95
        ("Tasigur, the Golden Fang", "draw", "yours", 0.12, 0.17),
        # one card of a hand gone, once a cast: .594 x .95
        ("Crabomination", "draw", "theirs: cards lost", 0.50, 0.62),
    ],
)
def test_a_figure_is_the_hand_figure(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(test_card(name), family, part) <= high


def test_the_exiled_card_comes_back_as_often_as_it_went() -> None:
    card = test_card("Ugin's Labyrinth")
    gone = _figure(card, "draw", GIVEN_UP)
    assert 0 < _figure(card, "draw", "yours") <= gone
    # and the two mana asks the same exile, held by one in eight
    assert 0.02 < _figure(card, "mana", "had a use") < 0.07


def test_the_kind_is_asked_of_the_hand() -> None:
    links = {
        name: di.lost_links(test_card(name)) for name in ("Chrome Mox", "Ego Drain")
    }
    (mox,), drain = links["Chrome Mox"], links["Ego Drain"]
    assert mox.takes == (("nonartifact", "nonland"),)
    assert (mox.whose, mox.whole_line) == ("yours", True)
    # an opponent's discard, then your own card: two links, never one side for both
    assert [(lk.whose, lk.whole_line) for lk in drain] == [
        ("theirs", False),
        ("yours", False),
    ]
    assert di.takes_share(mox.takes) == pytest.approx(0.52, abs=0.04)


def test_a_plotted_card_is_no_card_lost() -> None:
    card = test_card("Kellan Joins Up")
    assert not card_draw_links(card)
    (link,) = card_effect_event_links(card)
    assert (link.verb, link.takes) == ("CastFromZone", (("nonland", "mv<=3"),))


def test_the_card_itself_has_left_the_hand() -> None:
    takes = (("nonland",),)
    assert di.in_your_hand(takes, 5, "triggered:enters") < di.in_your_hand(takes, 5)


def test_a_card_in_the_opening_hand_is_none_given_up_as_it_arrives() -> None:
    # its line waits: "if this card is in your opening hand and you're not the starting
    # player"
    assert not di.lost_links(test_card("Gemstone Caverns"))


def test_a_pick_of_theirs_is_from_your_graveyard() -> None:
    (link,) = (
        lk
        for lk in card_draw_links(test_card("Tasigur, the Golden Fang"))
        if lk.route == "to_hand"
    )
    assert (link.from_zone, link.takes, link.mills_first) == (
        "Graveyard",
        (("nonland",),),
        2,
    )


@pytest.mark.parametrize(
    "name", ["Crabomination", "Kellan Joins Up", "Tasigur, the Golden Fang"]
)
def test_every_line_is_read(name: str) -> None:
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    assert not [a.sub for a in lines if a.cls in (ac.E, ac.Z, ac.X)]


@pytest.mark.parametrize(
    ("name", "base", "low", "high"),
    [
        # 1.93 turns, the measured .478 of an attack trigger that raises one creature,
        # x .95: half a round of the step from your average creature to a 4/4 (3.0)
        (
            "Galion, Elvenking's Butler",
            ((4, 4), False),
            0.405,
            0.511,
        ),  # the step on the same creature, 2026-12-25
        # 1.61 turns x the mana rows' .06 a round (never the cost row's .1) x three
        # creatures made 5/5 to 7/7 (8.7), and a use on arrival; the lands pay the X
        # (1.0), and the Ally she brings, there .58 of those turns, a 1/1 made as large
        # (5.9 x 1.61 x .06 x .58 = .33)
        (
            "Katara, Water Tribe's Hope",
            ((0, 0), True),
            0.880,
            1.20,
        ),  # the step on the same creature, 2026-12-25
        # once a game, on a third of the copies: half a round of your one or two others
        # at two and X, X the mana past three (5.6)
        (
            "Sita Varma, Masked Racer",
            ((2, 2), True),
            0.365,
            0.564,
        ),  # the step on the same creature, 2026-12-25
        # 2.27 turns, a sorcery-speed use on .154 of them, one creature (3.0)
        (
            "Minsc, Beloved Ranger",
            ((0, 0), True),
            0.285,
            0.394,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_base_size_set(
    name: str, base: tuple[tuple[int, int], bool], low: float, high: float
) -> None:
    card = test_card(name)
    (link,) = (lk for lk in card_boost_links(card) if lk.base_set)
    assert (link.base_set, link.base_x) == base
    assert low <= ab.link_ability_boost(link, card, LIMITED).value <= high


def test_the_x_paid_makes_the_size() -> None:
    card = test_card("Katara, Water Tribe's Hope")
    (link,) = (lk for lk in card_boost_links(card) if lk.base_set)
    bare = replace(link, base_x=False)
    (x, _), mana = ab._x_paid(link, LIMITED, 7)
    assert x[0] > 0 == ab._x_paid(bare, LIMITED, 7)[0][0][0]
    assert x[0] <= mana <= x[0] + 1
    # a 0/0 is no larger than any creature of yours
    assert (
        ab._gain(bare, card, LIMITED, 7, 1) == 0 < ab._gain(link, card, LIMITED, 7, 1)
    )


@pytest.mark.parametrize(
    ("name", "board", "points", "mana"),
    [
        # G750: the X that sets the size is the X that is paid. Uses (the turns out x
        # the rate of a use) x the mana the lands leave x the share of it that had
        # another use, and the uses of the arrival turn
        (
            "Katara, Water Tribe's Hope",
            LIMITED,
            (0.880, 1.20),
            (0.35, 0.6),
        ),  # the step on the same creature, 2026-12-25
        (
            "Minsc, Beloved Ranger",
            LIMITED,
            (0.285, 0.394),
            (0.65, 1.0),
        ),  # the step on the same creature, 2026-12-25
        ("Minsc, Beloved Ranger", COMMANDER, (0.4, 0.62), (0.7, 1.1)),
        (
            "Mirror Entity",
            COMMANDER,
            (1.01, 1.36),
            (0.55, 0.9),
        ),  # the step on the same creature, 2026-12-25
        ("Mirror Entity", BRAWL, (0.8, 1.2), (0.55, 0.9)),
        # exhaust {X}{G}{G}{U}: the three other mana and the X
        (
            "Sita Varma, Masked Racer",
            LIMITED,
            (0.365, 0.564),
            (0.6, 0.95),
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_the_x_that_sets_the_size_is_the_x_paid(
    name: str, board: Board, points: tuple[float, float], mana: tuple[float, float]
) -> None:
    card = test_card(name)
    (link,) = (lk for lk in card_boost_links(card) if lk.base_set)
    part = ab.link_ability_boost(link, card, board)
    assert points[0] <= part.value <= points[1]
    assert mana[0] <= part.asked <= mana[1]


def test_another_never_counts_the_asker_among_the_hitters() -> None:
    """Vodalian Tide Mage, "one or more other nontoken creatures you control deal combat
    damage": the .99 turns with a hit, one of the 1.5 that hit nontoken on .92 of them
    (.80 of your creatures are), at .63 cards: .58. With its own hits among them, .60."""
    assert 0.56 < _figure(test_card("Vodalian Tide Mage"), "draw", "yours") < 0.59


# invariant: the base reads it so too, and no test held it (a mutation that lived)
def test_a_saving_on_a_kind_by_its_colours_is_the_counted_one() -> None:
    """Ugin, the Ineffable: colorless spells cost {2} less, read at the casts of the
    sets with cards that ask for them, never the pooled row (a sixth of it)."""
    ugin = test_card("Ugin, the Ineffable")
    assert 0.32 < _figure(ugin, "cost", "yours") < 0.40


def test_a_rooms_tokens_come_by_its_doors() -> None:
    """Unholy Annex // Ritual Chamber makes its Demon as the second door opens (.51,
    its counted share of casts), and Grand Entryway // Elegant Rotunda its Glimmer as
    its first does (.74): what the token family reads."""
    annex = test_card("Unholy Annex // Ritual Chamber")
    entryway = test_card("Grand Entryway // Elegant Rotunda")
    assert 0.49 < bodies(annex, LIMITED) < 0.54
    assert 0.72 < bodies(entryway, LIMITED) < 0.77
