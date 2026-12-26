"""p4-boosts-2: creatures that attack you, an Aura's two arms, a card given up for a
boost, an animation of the card's own body. The ranges are hand figures from
``impact/round-2/figures.md``, a tenth either way (``impact/p4-boosts-2/table.tsv``)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import lock_impact as lki
from mtg_utils._analysis.links import paid, rare_conditions
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links.impact import LIMITED


def _part(name: str, unit: int) -> bi.Part:
    card = testkit.test_card(name)
    link = next(
        lk
        for lk in bo.card_boost_links(card)
        if lk.unit.endswith(f"|{unit}") and lk.verb != "Attach"
    )
    if ab.ability_link(link, card):
        return ab.link_ability_boost(link, card, LIMITED)
    return bi.link_boosted(link, card, LIMITED)


@pytest.mark.parametrize(
    ("name", "unit", "low", "high"),
    [
        # 1.93 opposing turns x .84 attackers x half of .57 a creature a round
        (
            "Sabotage Strategist",
            1,
            0.346,
            0.430,
        ),  # the step on the same creature, 2026-12-25
        # one opposing turn at .78 casts x .70 attackers x half of .70 a creature
        (
            "Tamiyo Meets the Story Circle",
            0,
            0.196,
            0.242,
        ),  # the step on the same creature, 2026-12-25
        # .78 casts x a Detective .62 x a +2/+2 kept 4.8
        ("Burden of Proof", 0, 1.40, 1.71),  # the step on the same creature, 2026-12-25
        # .78 casts x 1.9 turns of theirs x 1.1 a round less at 1/1
        ("Burden of Proof", 1, 1.5, 1.85),
        # the same +2/+2 at a Human .50
        ("Bonds of Faith", 0, 1.14, 1.39),  # the step on the same creature, 2026-12-25
        # deathtouch .76 a round on 2.5 rounds borne, its half
        (
            "Hunter's Blowgun",
            2,
            0.755,
            0.924,
        ),  # the step on the same creature, 2026-12-25
        # .58 uses, a 0/4 to a 4/4 with trample: 1.94 a use
        ("Turtle-Duck", 0, 0.365, 0.448),  # the step on the same creature, 2026-12-25
    ],
)
# invariant: Furyblade Vampire's row went to test_a_card_in_hand_is_asked
def test_the_hand_figures(name: str, unit: int, low: float, high: float) -> None:
    part = _part(name, unit)
    assert part.status == "quick pass"
    assert low < part.value < high


def test_reach_is_read_on_the_opponents_turns_alone() -> None:
    """Its reading is the blocks it wins: none of it is lost to your own turns."""
    card = testkit.test_card("Hunter's Blowgun")
    reach = next(
        lk for lk in bo.card_boost_links(card) if lk.asks and lk.keywords == ("reach",)
    )
    always = bi.link_boosted(
        replace(reach, conditional=False, asks=None, unpriced=()), card, LIMITED
    )
    assert bi.link_boosted(reach, card, LIMITED).value == pytest.approx(always.value)


def test_one_aura_is_cast_on_one_side() -> None:
    card = testkit.test_card("Burden of Proof")
    both = bi.boosted(card, LIMITED)
    values = [p.value for p in both.parts if p.value]
    assert len(values) == 2
    assert both.yours == pytest.approx(max(values))


def test_the_other_arm_locks_a_creature_of_theirs() -> None:
    locked = lki.creatures_locked(testkit.test_card("Bonds of Faith"), LIMITED)
    # .84 casts with a creature of theirs there
    assert 0.75 < locked.attack < 0.92
    assert locked.attack == locked.block
    # near miss: an Aura that boosts your creature locks nothing of theirs
    plain = lki.creatures_locked(testkit.test_card("Hunter's Blowgun"), LIMITED)
    assert not plain.attack


def test_the_better_animation_alone() -> None:
    card = testkit.test_card("Reptil, Dinomorpher")
    got = ab.ability_boosts(card, LIMITED)
    values = [p.value for p in got.parts]
    assert min(values) > 0
    assert got.yours == pytest.approx(max(values))


def test_a_class_level_and_a_counter_cut_a_granted_ward() -> None:
    """Level 2 comes a turn later, and ward reaches the creatures with counters."""
    card = testkit.test_card("Innkeeper's Talent")
    got = pi.protected(card, LIMITED)
    assert 0.08 < got.yours < 0.14


def test_a_card_in_hand_is_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    # +3/+0 for a turn is worth less than a card, so it is not bought; were a card worth
    # nothing: 2.6 combats x .9556 (a card in hand at a step, counted) x half of 1.5
    assert _part("Furyblade Vampire", 0).word == ab.ABOVE_ITS_WORTH
    monkeypatch.setattr(paid, "_least_price", lambda _card, _unit: None)
    whole = _part("Furyblade Vampire", 0).value
    assert 0.869 < whole < 1.06
    monkeypatch.setattr(rare_conditions, "a_card_to_discard", lambda _link: 0.5)
    # a card is in hand on .9556 of the steps that ask for one
    assert _part("Furyblade Vampire", 0).value / whole == pytest.approx(0.5 / 0.9556)
