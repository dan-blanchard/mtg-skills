"""The removal number's pure parts, kept per card (``impact.card_value``).

``card_link_impact`` and ``_ever`` keep their values in a
memo on the card's first concept tree, so a need page that asks one card's
number under many waits computes each piece once. A kept value must be the
value read live, on every board and side, and a key must hold every argument
the value reads: these tests read each piece live (``card_value`` made a
pass-through) and kept, in one memo, so a key that left out the link, the
board, the side or ``yours_to_pick`` would hand one reading's value to
another and fail here.
"""

from __future__ import annotations

import dataclasses
from collections import Counter
from contextlib import contextmanager

import pytest

from mtg_utils._analysis.links import impact
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

SIDES = ("theirs", "yours", "any")
BOARDS = tuple(impact.BOARDS.values())


def _fresh(card: dict) -> None:
    """Drop the card's kept values, so the test reads them from empty."""
    for tree in trees_for(dict(card)):
        tree.__dict__.pop(impact._VALUES_MEMO, None)


@contextmanager
def _live(monkeypatch):
    """Every piece read live: ``card_value`` a pass-through."""
    with monkeypatch.context() as m:
        m.setattr(impact, "card_value", lambda _card, _key, read: read())
        yield


def _link_readings(card: dict) -> list[tuple]:
    """Every (link, board, side, yours_to_pick) the removal number reads the
    card's links at: each side's own share, ``yours_to_pick`` both ways on
    your own side."""
    out = []
    for board in BOARDS:
        for side in SIDES:
            picks = (None, True, False) if side == "yours" else (None,)
            for link in impact.counted_links(card, share=impact.side_share(side)):
                out.extend((link, board, side, pick) for pick in picks)
    return out


def _links(card, readings):
    return [
        impact.card_link_impact(card, link, board, side, yours_to_pick=pick)
        for link, board, side, pick in readings
    ]


@pytest.mark.parametrize(
    "name",
    [
        # a destroy whose two sides differ ("Destroy target nonblack creature")
        "Murder",
        # an each-creature damage on both sides, read per side and on "any"
        "Pestilence",
        # two links of one card ("Sacrifice a creature: …" and its damage)
        "Goblin Bombardment",
        # a sacrifice its controller picks: ``yours_to_pick`` moves it
        "Possessed Portal",
    ],
)
def test_kept_link_values_are_the_live_ones(monkeypatch, name):
    card = test_card(name)
    readings = _link_readings(card)
    assert readings
    with _live(monkeypatch):
        live = _links(card, readings)
    _fresh(card)
    assert _links(card, readings) == live
    assert _links(card, readings) == live  # the second pass from the memo


@pytest.mark.parametrize("name", ["Murder", "Pestilence", "Hornet Queen"])
def test_kept_ever_is_the_live_one(monkeypatch, name):
    card = test_card(name)
    readings = [(board, side) for board in BOARDS for side in SIDES]
    with _live(monkeypatch):
        live = [impact._ever(card, board, side) for board, side in readings]
    _fresh(card)
    for _ in range(2):
        assert [impact._ever(card, board, side) for board, side in readings] == live


def test_a_second_call_does_not_recompute(monkeypatch):
    """Each piece is read once per key: counted at the read under the memo
    (``_ceilinged`` for a link, ``_ever_read``)."""
    calls: Counter[str] = Counter()

    def counting(name):
        real = getattr(impact, name)

        def wrapper(*args, **kwargs):
            calls[name] += 1
            return real(*args, **kwargs)

        monkeypatch.setattr(impact, name, wrapper)

    for name in ("_ceilinged", "_ever_read"):
        counting(name)
    pestilence = test_card("Pestilence")
    _fresh(pestilence)
    (link,) = impact.counted_links(pestilence, share=impact.side_share("theirs"))

    def ask():
        impact.card_link_impact(pestilence, link, impact.COMMANDER, "theirs")
        impact._ever(pestilence, impact.COMMANDER, "theirs")

    ask()
    first = dict(calls)
    assert set(first) == {"_ceilinged", "_ever_read"}
    ask()
    assert dict(calls) == first


def test_boards_that_differ_in_one_field_share_no_entry(monkeypatch):
    """A board one field away from Commander's (limited's game lengths,
    ``Board.reaches``) is its own key: each piece read on it after
    Commander's is its own live value, not Commander's kept one."""
    other = dataclasses.replace(impact.COMMANDER, reaches=impact.LIMITED.reaches)
    pestilence = test_card("Pestilence")
    (link,) = impact.counted_links(pestilence, share=impact.side_share("theirs"))

    def pieces(board):
        return (
            impact.card_link_impact(pestilence, link, board, "theirs"),
            impact._ever(pestilence, board, "theirs"),
        )

    with _live(monkeypatch):
        live_commander = pieces(impact.COMMANDER)
        live_other = pieces(other)
    assert all(a != b for a, b in zip(live_commander, live_other, strict=True))
    _fresh(pestilence)
    assert pieces(impact.COMMANDER) == live_commander
    assert pieces(other) == live_other
