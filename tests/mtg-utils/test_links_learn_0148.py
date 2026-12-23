"""What phase v0.148.0 types and the numbers read since: a card of your own hand exiled
or plotted, cards gathered and one cast, a pick another player makes. Ranges: the hand
figure a tenth or so either way, worked from limited's pinned figures."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import LIMITED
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
        # a colourless card of seven or more is one in fifteen hundred of a deck's cards
        ("Ugin's Labyrinth", "draw", GIVEN_UP, 0.001, 0.004),
        # .74 casts x the one condition value
        ("Ego Drain", "draw", GIVEN_UP, 0.47, 0.57),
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
    # and the two mana asks the same exile: no more than a twentieth of a flat .7
    assert 0 < _figure(card, "mana", "had a use") < 0.007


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
