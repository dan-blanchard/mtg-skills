"""Slice open-top-numbers: a discard its own casts made, a chapter's fight and what an
attachment gives until it is sacrificed (ADR-0070's amendment of the same name). Each
range stands round a figure worked by hand."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts, deaths, draws, families, own_counts
from mtg_utils._analysis.links import fight_impact as fi
from mtg_utils._analysis.links.impact import BOARDS, BRAWL
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]
UNCOUNTED = replace(COUNTED, own_counts=False)


def _figures(name: str, family: str, board=COUNTED) -> dict:
    return {
        one.part: one
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
    }


def test_a_discard_is_counted_on_its_own_casts_where_own_counts_are_read():
    """Splitskin Doll: .2192 of 53,621 casts, let off by a small creature the average
    deck has .897 as often as its holders: 1 - .781 x .897; no other board reads it."""
    doll = testkit.test_card("Splitskin Doll")
    (draw,) = draws.card_draw_links(doll)
    assert own_counts.discard_made(doll, draw, COUNTED) == pytest.approx(0.30, abs=0.01)
    assert own_counts.discard_made(doll, draw, UNCOUNTED) is None
    free = replace(draw, loss_if=False, loss_unless=None)
    assert own_counts.discard_made(doll, free, COUNTED) is None
    kept = replace(draw, discards=0)
    assert own_counts.discard_made(doll, kept, COUNTED) is None
    mine = _figures("Splitskin Doll", "card draw")["yours"]
    average = _figures("Splitskin Doll", "card draw", UNCOUNTED)["yours"]
    assert 0.65 <= mine.value <= 0.75
    assert average.value < 0.62
    # what the average deck holds errs nowhere on a figure the count decides
    assert not any("small_creature" in word for word in mine.words)
    assert any("small_creature" in word for word in average.words)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # chapter III, .353 logged uses x .07 lost in a sorcery's fight = .025
        ("The Super Hero Civil War", 0.020, 0.030),
        # a loyalty ability, at sorcery speed too: .039
        ("Domri Rade", 0.025, 0.055),
    ],
)
def test_a_chapters_fight_and_a_walkers_cost_your_fighter(name, low, high):
    lost = _figures(name, "removal")[families.YOUR_FIGHTER]
    assert low <= lost.value <= high
    assert lost.status in ("stated", "quick pass")


# invariant: nobody's loss was read on such a fight before either
def test_a_fight_of_creatures_nobody_says_are_yours_names_no_loss():
    """The Curse of Fenric's chapter III has "target Mutant" fight, whosever it is."""
    card = testkit.test_card("The Curse of Fenric")
    (fight,) = (lk for lk in deaths.card_death_links(card) if lk.verb == "Fight")
    assert fight.chapter
    assert not fi.costs_its_fighter(card, fight)
    assert families.YOUR_FIGHTER not in _figures("The Curse of Fenric", "removal")


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # Bone Saw's +1/+0 is worth .57 over 2.33 turns; 3.34 turns by its own stay
        ("Spare Dagger", 0.50, 0.85),
        ("Sunfire Torch", 0.40, 0.70),  # 2.63 turns: .57 x 2.63 / 2.33 = .64 at most
    ],
)
def test_an_attachment_gives_its_boost_until_it_is_sacrificed(name, low, high):
    """The stay counted on its own copies ends with the sacrifice, so its turns are
    those the boost is there; a board that knows no such stay reads nothing."""
    assert low <= _figures(name, "boosts")["yours"].value <= high
    card = testkit.test_card(name)
    parts = [
        bi.link_boosted(one, card, BRAWL)
        for one in boosts.card_boost_links(card)
        if one.verb == "Continuous"
    ]
    assert {one.word for one in parts} == {bi.GRANTER_SPENT}
