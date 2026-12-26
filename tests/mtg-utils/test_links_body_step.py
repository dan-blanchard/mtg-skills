"""What a boost adds is measured on the SAME creature (ADR-0070's amendment "what a
counter adds is measured on the same creature"): the inputs file's ``step`` block and
who reads it. Every figure worked by hand from the file's own rows (the working beside
it); the counter's table is ``impact/mend-body-sizes/notes.md``'s."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links.body_presence import SIDES, step_at, step_of
from mtg_utils._analysis.links.creature_body import CreatureBody, card_body
from mtg_utils.testkit import test_card

_CLASSES = {
    "neither": "Grizzly Bears",
    "flying": "Wind Drake",
    "reach": "Giant Spider",
}
_TURNS = range(1, 13)


def _of_size(name: str, power: int, toughness: int) -> CreatureBody:
    """A real card's body of the class, at the size asked."""
    return dataclasses.replace(
        card_body(test_card(_CLASSES[name])), power=power, toughness=toughness
    )


# ── The one reader ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("side", "turn", "on_a_1_1", "on_a_2_2", "on_a_4_4"),
    [
        # one point of power and one of toughness, own turn 4: 1.011251 + 1.152456; on
        # a 4/4 both lie past size 6: 2 x -.287383 more
        ("yours", 4, 2.1637, 2.1637, 1.5889),
        ("yours", 6, 1.7828, 1.7828, 1.5461),
        ("theirs", 4, 3.0164, 3.0164, 4.1021),
        ("theirs", 6, 2.2692, 2.2692, 2.9805),
    ],
)
def test_a_counter_is_worth_what_the_notes_print(
    side, turn, on_a_1_1, on_a_2_2, on_a_4_4
):
    for size, worth in ((1, on_a_1_1), (2, on_a_2_2), (4, on_a_4_4)):
        body = _of_size("neither", size, size)
        got = step_of(side, body, 1, 1, turn, stock=True)
        assert got == pytest.approx(worth, abs=1e-4)


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("name", _CLASSES)
def test_a_counter_is_worth_something_on_every_creature_of_every_size(side, name):
    """No size is a ceiling and no edge is a cliff; two counters are worth no more than
    twice one, and no less than one."""
    for power in range(13):
        for toughness in range(1, 14):
            body = _of_size(name, power, toughness)
            for turn in _TURNS:
                one = step_of(side, body, 1, 1, turn, stock=True)
                then = step_of(
                    side,
                    _of_size(name, power + 1, toughness + 1),
                    1,
                    1,
                    turn,
                    stock=True,
                )
                two = step_of(side, body, 2, 2, turn, stock=True)
                assert one > 0
                assert two == pytest.approx(one + then)
                assert two > one


def test_power_and_toughness_are_read_apart_and_a_point_taken_is_the_same():
    """Own turn 6: +2/+0 is two points of power (2 x .785465), +0/+2 two of toughness
    (2 x .997314); what a creature has is all that can be taken of it."""
    bears = _of_size("neither", 2, 2)
    assert step_of("yours", bears, 2, 0, 6, stock=True) == pytest.approx(1.57093)
    assert step_of("yours", bears, 0, 2, 6, stock=True) == pytest.approx(1.994628)
    assert step_of("yours", bears, -1, 0, 6, stock=True) == pytest.approx(-0.785465)
    # five power less of a 2/2 is two (CR 510.1a: it deals no less than none)
    assert step_of("yours", bears, -5, 0, 6, stock=True) == pytest.approx(-1.57093)
    # one turn: the rents, .309326 and .388876
    assert step_of("yours", bears, 1, 1, 6) == pytest.approx(0.698202)
    # past the last measured turn, that turn's
    assert step_of("yours", bears, 1, 1, 15) == step_of("yours", bears, 1, 1, 12)


def test_only_the_points_past_the_bend_are_bent():
    """A 3/2 with +1/+1 is a 4/3: one of the two points lies past size 6 (own turn 4:
    2.163707 less .287383)."""
    body = _of_size("neither", 3, 2)
    got = step_of("yours", body, 1, 1, 4, stock=True)
    assert got == pytest.approx(1.876324)
    assert step_at("yours", "neither", 5, 1, 1, 4, stock=True) == pytest.approx(got)


def test_a_creature_with_no_power_gains_by_toughness_as_far_as_the_curve_reads_it():
    """Wall of Omens, a 0/4: +0/+1 is nothing (the curve reads no toughness past the
    fourth on a body that deals no damage), with a point of power it counts whole. A
    0/3 gains its fourth."""
    wall = card_body(test_card("Wall of Omens"))
    assert step_of("yours", wall, 0, 1, 6, stock=True) == 0
    assert step_of("yours", wall, 1, 1, 6, stock=True) == pytest.approx(1.782779)
    smaller = dataclasses.replace(wall, toughness=3)
    assert step_of("yours", smaller, 0, 2, 6, stock=True) == pytest.approx(0.997314)
