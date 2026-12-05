"""An optional trigger is no count-once reason (ADR-0070's amendment "an
optional trigger is no count-once reason", the table step's C13, part one).

Card draw's count-once word "an optional trigger" (``legacy.R6``, row DRAW L2)
held a repeating trigger whose instruction says "you may" to one use. S0 gives
a word row's predicate the records the link's facts were read at
(``legacy.draw_words``), so a row can hold a link by its record and unit, not
the finished link alone.
"""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import draws, legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _links(name: str, table: tuple[legacy.Departure, ...]) -> list[draws.DrawLink]:
    """Every card-draw link of a card, built with ``table`` as the legacy
    table (a plain helper: the snapshot's scan finds the names it is called
    with)."""
    saved = legacy.DRAW
    legacy.DRAW = table
    try:
        return [
            link
            for tree in trees_for(test_card(name))
            for link in draws._tree_links(tree)
        ]
    finally:
        legacy.DRAW = saved


def test_a_word_row_reads_the_records_its_link_was_read_at():
    """Peace in Our Time: "At the beginning of combat on each player's turn,
    that player may draw a card. ..." A word row's predicate is asked of the
    record the draw's facts were read at, on the share they were read on, with
    the finished link beside it."""
    seen: list[legacy.DrawRead] = []

    def watch(d: legacy.DrawRead) -> bool:
        seen.append(d)
        return False

    probe = legacy.Departure(
        "L99", ("unpriced",), "a probe", 1, watch, words=lambda _link: ("probe",)
    )
    (draw,) = [
        link
        for link in _links("Peace in Our Time", (*legacy.DRAW, probe))
        if link.verb == "Draw"
    ]
    assert seen
    tree = trees_for(test_card("Peace in Our Time"))[0]
    for d in seen:
        assert d.verb == "Draw"
        assert d.link is not None
        assert d.link.verb == "Draw"
        assert d.share == draws.counted_share(draw.whose)
        found = tm.site(tree, d.node)
        assert found is not None
        assert found.key == d.site.key
    assert "probe" not in draw.unpriced


def test_a_link_read_at_no_record_raises():
    """A link with no record its facts were read at fails loudly (the owner's
    G50), as one with no terms record does."""
    (draw,) = [
        link for link in _links("Peace in Our Time", legacy.DRAW) if link.verb == "Draw"
    ]
    with pytest.raises(LookupError):
        legacy.draw_words(dataclasses.replace(draw, unpriced=()), ())
