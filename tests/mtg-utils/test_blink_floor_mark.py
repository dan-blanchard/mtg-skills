"""The membership floor's oracle-text "worth blinking" mark is deleted (ADR-0070's
amendment "the blink family: the floor's oracle-text mark is deleted"; the owner's
blink boundary (3) of 2026-12-13): a card whose own enters trigger gives value and
that blinks nothing holds no ``blink_flicker`` ident, and keeps the parsed
``self_etb_payload``; as a commander it opens "ETB value to re-deliver", whose
serve takes the blink makers, and not "Blink / flicker". A maker keeps the HIGH
maker key. Real cards only (``mtg_utils.testkit``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.signal_specs.core import avenue_spec_for
from mtg_utils.testkit import test_signals

_ENTERS_VALUE_BODIES = ["Mulldrifter", "Dragoon's Wyvern", "Fblthp, the Lost"]


def _idents(name: str) -> set[str]:
    return {f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name)}


@pytest.mark.parametrize("name", _ENTERS_VALUE_BODIES)
def test_an_enters_value_body_holds_no_blink_ident_and_keeps_its_payload(name):
    idents = _idents(name)
    assert not {i for i in idents if i.startswith("blink_flicker|")}
    assert "self_etb_payload|you|" in idents


def test_a_maker_keeps_the_high_maker_key():
    """A guard the deletion must keep (no LOW mark sits beside it either)."""
    sigs = [s for s in test_signals("Cloudshift") if s.key == "blink_flicker"]
    assert [(s.scope, s.subject, s.confidence) for s in sigs] == [
        ("you", "enabler", "high")
    ]


def test_an_enters_value_commander_opens_the_etb_value_avenue_and_not_blink():
    """Fblthp, the Lost (a legendary creature, so a commander, CR 903.3): its
    enters trigger draws a card, and nothing of its own blinks."""
    opened = {
        spec.label
        for s in test_signals("Fblthp, the Lost")
        if (spec := avenue_spec_for(s)) is not None
    }
    assert "ETB value to re-deliver" in opened
    assert "Blink / flicker" not in opened
