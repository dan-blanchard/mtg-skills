"""The second round's packet effects-2: a price the card's own energy pays, X copies, the
ambush beside a chosen counter, the colours of mana spent, a bearer's own power, whose
manifest it is, a stun counter on one of several. Ranges: the hand figure a tenth either
way, worked from limited's pinned figures (a cast share x .95 delivered)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.ambush_impact import ambush
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils.testkit import test_card

TRIGGER = "GenericEffect/GrantTrigger: yours"


def _figure(card: dict, family: str, part: str) -> float:
    entry = next(f for f in fm.FAMILIES if f.name == family)
    assert entry.read is not None
    return sum(
        fig.value
        for side in entry.sides
        for fig in entry.read(card, LIMITED, side)
        if fig.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # its two energy pay two steps: the .79 of seen copies out on the arrival turn
        # keep two thirds a turn: .79 x .65^3 / .35 = .62 (1.48 when read as sure)
        ("Electrozoa", "effect_events", "SetTapState/Tap: yours", 0.55, 0.69),
        # cast .763, X the lands of the turn less {R}{R}: 5.4 - 2 on a mean turn 5.6
        ("Photon Blast Barrage", "effect_events", "CopySpell: yours", 2.3, 2.95),
        # about .8 uses of {2} and a tap over 1.5 turns out, X half of six lands less
        # what is kept, a target held at .7
        (
            "Gogo, Master of Mimicry",
            "effect_events",
            "CopySpell/ability: yours",
            0.8,
            1.2,
        ),
        # .658 x .95 x the two colours a deck plays
        ("Together as One", "draw", "yours", 1.12, 1.37),
        ("Together as One", "life", "yours", 1.12, 1.37),
        # .763 x .95 x two
        ("Painful Truths", "draw", "yours", 1.3, 1.6),
        # a countered spell's controller alone: .26 + .04 stops a seen copy, one card
        ("Fear of Impostors", "mill", "theirs", 0.27, 0.34),
        ("Unwanted Remake", "mill", "theirs", 0.7, 0.86),
        # one counter a cast, .738
        ("Aerith Rescue Mission", "taps", "theirs: kept down", 0.66, 0.81),
        # two counters a cast, on whichever is tapped: twice .738 (its convoke casts it
        # a little oftener)
        ("Wicked Slumber", "taps", "theirs: kept down", 1.35, 1.65),
        # chapter II of a six-drop: out a turn on in about half the games, then one
        # attack: .42 x .75 through
        ("Summon: Primal Odin", "effect_events", TRIGGER, 0.13, 0.18),
        # renowned once: .789 cast, .315 a turn through over 1.2 turns out
        ("War Oracle", "boost", "counters placed", 0.25, 0.35),
    ],
)
def test_a_figure_is_the_hand_figure(name, family, part, low, high):
    assert low <= _figure(test_card(name), family, part) <= high


def test_a_stun_counter_on_each_stays_on_each():
    """ "Put a stun counter on each of them" (Out Cold): as many as are tapped."""
    (tap,) = [k for k in card_tap_links(test_card("Out Cold")) if k.riders]
    assert not any(rider.one for rider in tap.riders)
    out = test_card("Out Cold")
    assert _figure(out, "taps", "theirs: kept down") == pytest.approx(
        _figure(out, "taps", "theirs: tapped")
    )


@pytest.mark.parametrize("name", ["Fangkeeper's Familiar", "Ertai Resurrected"])
def test_an_arrival_that_takes_another_mode_ambushes(name):
    """M-F's row K, .355 life points a seen copy: the counter is one option; the kill
    is another number's, so none here."""
    got = ambush(test_card(name), LIMITED)
    assert 0.32 <= got.life <= 0.39
    assert got.kills == 0


def test_a_counter_it_cannot_choose_away_still_ambushes_nothing():
    """Frilled Mystic's counter is no option of a choice."""
    assert not ambush(test_card("Frilled Mystic"), LIMITED).life


def test_only_a_price_in_energy_is_paid_first():
    links = card_effect_event_links(test_card("Electrozoa"))
    assert [k.paid_first for k in links if k.verb == "SetTapState/Tap"] == [2]
    others = card_effect_event_links(test_card("Photon Blast Barrage"))
    assert [k.paid_first for k in others] == [None]


def test_colours_among_permanents_are_not_the_mana_spent():
    """Bloom Tender counts what is out, one colour of its own: no two at once."""
    assert _figure(test_card("Bloom Tender"), "mana", "had a use") < 1


def test_life_that_cannot_be_gained_is_a_kind_of_its_own():
    links = card_effect_event_links(test_card("Call In a Professional"))
    assert "life" in {k.variant for k in links}


def test_a_bearers_own_power_is_a_mean_creatures():
    """Burning Anger's damage kills what a mean power kills, not any size."""
    hit = impact(test_card("Burning Anger"), LIMITED, "theirs")[0]
    assert 0 < hit < impact(test_card("Unwanted Remake"), LIMITED, "theirs")[0] * 0.7


def test_an_exile_its_holder_may_pay_off_is_no_sure_one():
    """Sure it reads .76: x .7 for "unless you pay
    2 life"."""
    got = impact(test_card("Morgul-Knife Wound"), LIMITED, "theirs")[0]
    assert 0.48 <= got <= 0.585


def test_a_renowned_creature_is_renowned_once():
    """CR 702.112a: "... if it isn't renowned"; the counter on each hit is not."""
    (link,) = [k for k in card_boost_links(test_card("War Oracle")) if k.power]
    assert not link.repeatable
    every = [k for k in card_boost_links(test_card("Slith Firewalker")) if k.power]
    assert [k.repeatable for k in every] == [True]


def test_a_handed_out_loss_is_a_line_of_its_own():
    (link,) = card_effect_event_links(test_card("Vorpal Sword"))
    assert link.variant == "loses"
