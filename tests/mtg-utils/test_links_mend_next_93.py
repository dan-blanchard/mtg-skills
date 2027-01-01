"""Slice mend-next-93: what two reviews sent back (ADR-0070's amendment of the same
name). Each range stands round a figure worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links.families import KEPT_DOWN, TAPPED, Figure
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import LearnedLine, learned_lines
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]


def _learned(name: str, kind: str) -> list[LearnedLine]:
    lines = learned_lines(testkit.test_card(name), COUNTED)
    return [one for one in lines if one.kind == kind]


def _figures(name: str, part: str) -> list[Figure]:
    read = card_readout(testkit.test_card(name), COUNTED)
    return [one for fam in read.families for one in fam.figures if one.part == part]


@pytest.mark.parametrize("name", ["Fancy Footwork", "Join Forces"])
def test_a_trick_on_two_targets_says_it_is_read_as_cast_on_an_attack(name):
    # .67 and .75 casts x the 1.43 creatures an attack taps: .96 and 1.07, where two
    # targets tapped as often as any of yours would be .57 and .63
    (untapped,) = _learned(name, "Untap")
    assert 0.85 <= untapped.amount <= 1.20
    assert untapped.word == ei.AN_ATTACKS_TARGETS
    (shown,) = _figures(name, "Untap: yours")
    assert "HIGH" in " ".join(shown.words)
    assert ei.AN_ATTACKS_TARGETS in shown.words


def test_a_tap_and_the_untap_steps_it_skips_are_of_two_units():
    # "Tap target creature and put three stun counters on it": .88 and 3 x .88
    taps = {one.unit: one.amount for one in _learned("Impede Momentum", "taps")}
    assert set(taps) == {TAPPED, KEPT_DOWN}
    assert 0.8 <= taps[TAPPED] <= 0.95
    assert 2.4 <= taps[KEPT_DOWN] <= 2.9


def test_a_line_with_no_family_of_its_own_is_counted_in_its_measure():
    (flash,) = _learned("Super Suit", "flash")
    assert flash.unit == flash.measure


def test_tap_or_untap_inside_one_casting_is_one_of_two():
    """Granite Witness, turned face up: "you may tap or untap target creature". One of
    the two, .52 a copy by its log, in the casting that had it face down."""
    (tapped,) = _learned("Granite Witness", "taps")
    (untapped,) = _learned("Granite Witness", "Untap")
    assert 0.45 <= tapped.amount <= 0.6
    assert 0.45 <= untapped.amount <= 0.6
    assert tapped.option
    assert untapped.option
    assert tapped.option.choice == untapped.option.choice
    assert tapped.option.option != untapped.option.option
    # ... and both in the same casting of the card
    assert tapped.within
    assert tapped.within == untapped.within
    assert tapped.within.choice != tapped.option.choice


def test_a_choice_inside_no_other_stands_in_none():
    (tapped, _down) = _learned("Sewer-veillance Cam", "taps")
    assert tapped.option is not None
    assert tapped.within is None


@pytest.mark.parametrize(
    ("name", "kind", "word"),
    [
        ("Nobody", "own-return", ei.PICKED),
        ("Shore Up", "Untap", ei.TRICKS_TARGET),
        ("Render Inert", "RemoveCounter/theirs", ei.COUNTER_THERE),
    ],
)
def test_a_learned_line_says_the_share_its_amount_takes(name, kind, word):
    (one,) = _learned(name, kind)
    assert one.word == word
