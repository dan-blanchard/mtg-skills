"""Cards read wrongly, fourth part (ADR-0070's amendment "read wrongly, fourth part"):
the counters a creature comes back with, what an attached line asks of its creature, a
card that has already left, a card that lowers itself, a card that changes hands. The
hand figures are in the work order, worked before the code."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import arriving_bodies as arb
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import creature_body as cb
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils.testkit import test_card

BODIES = "yours, the arrivals' presence"


def _figures(name: str, family: str, board=LIMITED) -> dict[str, float]:
    got = fm.figures_of(fm.by_name(family), test_card(name), board, None)
    return {f.part: f.value for f in got if f.value}


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # a 2/1 back as a 4/3, a 2/2 as a 3/3, each at its size and as often as its own
        # copies did (hand_dies.py). Vessel: .840 cast x .711 = .598 returns x 12.89 =
        # 7.71, less 1.21, the 2/1's own rents on the copies the body number holds in
        # play still (.711 of its casts died, .526 of such creatures leave)
        ("Infernal Vessel", 6.50, 4.45),
        # .873 cast x .535 = .468 returns x 13.13 = 6.14, less .03 (.535 for .532)
        ("Hellcat, Undying Vigilante", 6.11, 5.09),
        # your average creature with one counter more
        ("Feign Death", 5.81, 4.87),  # the step on the same creature, 2026-12-25
        (
            "Valkyrie's Call",
            3.68,  # the step on the same creature, 2026-12-25
            2.94,  # the step on the same creature, 2026-12-25
        ),  # .594 / .548 creatures of yours go, .76 / .66 of them die, x .7 x .95
        # a 2/3 that stays tapped two turns more: about half (the hand's 2.4)
        ("Unstoppable Slasher", 2.07, 1.44),
    ],
)
def test_the_counters_a_creature_comes_back_with(name, limited, brawl):
    assert _figures(name, "enters")[BODIES] == pytest.approx(limited, abs=0.06)
    assert _figures(name, "enters", BRAWL)[BODIES] == pytest.approx(brawl, abs=0.06)


def test_how_many_counters_is_a_fact_of_the_link():
    (vessel,) = card_enter_links(test_card("Infernal Vessel"))
    assert (vessel.counters, vessel.counter_amounts) == (("P1P1",), (2,))
    (slasher,) = [
        lk for lk in card_enter_links(test_card("Unstoppable Slasher")) if lk.itself
    ]
    assert arb.arrives_with(slasher) == (0, 2)


# the average creature, and a 1/1 back as a 2/2: .903 cast x its own .502 returns a cast
# = .454, x 10.64 (hand_dies.py; .474 at the share of every such card)
# invariant: Young Wolf's own share came with left-numbers-2; its pin follows it
@pytest.mark.parametrize(
    ("name", "points"), [("Reanimate", 7.38), ("Young Wolf", 4.83)]
)
def test_a_return_at_the_average_and_at_its_own_size(name, points):
    assert _figures(name, "enters")[BODIES] == pytest.approx(points, abs=0.02)


@pytest.mark.parametrize(
    ("name", "asks", "limited", "brawl"),
    [
        # "+1/+1 and vigilance", and "+1/+0" as long as it is a Human (.30 of the time;
        # .39 of SIR's creatures)
        (
            "True-Faith Censer",
            "Subtype:Human",
            2.808,
            1.89,
        ),  # the step on the same creature, 2026-12-25
        # "+1/+1" as long as it is legendary: a tenth of your creatures on limited, a
        # third on Brawl
        (
            "Combat Research",
            "HasSupertype:Legendary",
            0.113,
            0.253,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_what_an_attached_line_asks_of_its_creature(name, asks, limited, brawl):
    links = [lk for lk in card_boost_links(test_card(name)) if lk.bearer_is]
    assert {lk.bearer_is for lk in links} == {(asks,)}
    assert _figures(name, "boost")["yours"] == pytest.approx(limited, abs=0.03)
    assert _figures(name, "boost", BRAWL)["yours"] == pytest.approx(brawl, abs=0.03)
    shares = [bi.bearer_fits(links[0], LIMITED, t) for t in (4, 8)]
    assert all(0 < s < 0.4 for s in shares)


@pytest.mark.parametrize("name", ["Ingenious Skaab", "Aetherling"])
def test_a_card_that_lowers_itself_is_no_creature_lost(name):
    card = test_card(name)
    links = card_leave_links(card)
    # the link is a fact and stays
    assert any(lk.route == "shrink" and lk.whose == "self" for lk in links)
    assert "yours, if aimed at your own" not in _figures(name, "leave")
    words = {p.word for p in ab.ability_boosts(card, LIMITED).parts}
    assert ab.KEEPS_ITS_SIZE in words
    assert {ab.KEEPS_ITS_SIZE, ac.LOWERS_ITSELF} <= ac.ZERO_ANSWERS


# invariant: a kill aimed at your own stays findable (the owner, 2026-12-01)
def test_a_kill_keeps_its_own_side():
    assert _figures("Murder", "leave")["yours, if aimed at your own"] > 0.7


# These cards are new to the snapshot: `uv run build-card-snapshot` first.
@pytest.mark.parametrize("name", ["Flitting Guerrilla", "Cavalier of Gales"])
def test_a_card_that_has_left_is_not_lost_again(name):
    assert not _figures(name, "leave")
    assert impact(test_card(name), LIMITED, "yours")[0] == 0


@pytest.mark.parametrize(
    ("name", "family", "part", "limited"),
    [
        (
            "Evil Reawakened",
            "enters",
            BODIES,
            7.28,
        ),  # the step on the same creature, 2026-12-25
        # the lifelink, 1.22, on the Humans among your creatures alone, in SIR
        (
            "Butcher's Cleaver",
            "boost",
            "yours",
            2.38,
        ),  # the step on the same creature, 2026-12-25
        (
            "Hope Against Hope",
            "boost",
            "yours",
            3.524,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_the_answer_keys_cards(name, family, part, limited):
    assert _figures(name, family)[part] == pytest.approx(limited, abs=0.05)


def test_a_creature_exchanged_as_it_enters_is_not_your_body():
    assert cb.card_body(test_card("Volatile Stormdrake")).unread == cb.CHANGES_HANDS


def test_power_for_toughness_is_a_quick_zero():
    got = fm.card_row(test_card("Ingenious Skaab"))
    pumps = [a for a in ac.classify(got) if ab.KEEPS_ITS_SIZE in a.sub]
    assert [(a.cls, a.sub, a.input) for a in pumps] == [
        (ac.A, f"{ac.ZERO}: {ab.KEEPS_ITS_SIZE}", ac.QUICK)
    ]
    words = {
        p.word for p in ab.ability_boosts(test_card("Ingenious Skaab"), LIMITED).parts
    }
    assert ab.KEEPS_ITS_SIZE in words


# invariant: the removal number's own 0 stays a stated zero (G614 (A))
def test_a_card_that_lowers_itself_is_a_stated_zero():
    assert ac.LOWERS_ITSELF not in ac.QUICK_ZEROS


def test_the_bearers_kind_is_a_quick_reading():
    card = test_card("Butcher's Cleaver")
    parts = [
        bi.link_boosted(lk, card, LIMITED)
        for lk in card_boost_links(card)
        if lk.bearer_is
    ]
    assert parts
    assert {p.status for p in parts} == {ac.QUICK}


def test_a_colour_asked_of_the_bearer_is_unsized():
    card = test_card("Steel of the Godhead")
    links = [lk for lk in card_boost_links(card) if lk.bearer_is]
    assert links
    for board in (LIMITED, BRAWL):
        assert not _figures("Steel of the Godhead", "boost", board)
        words = {bi.link_boosted(lk, card, board).word for lk in links}
        assert words == {bi.NO_CELL}
