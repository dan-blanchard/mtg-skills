"""The cards a return spell brought back, counted: each cast up to the most its spell
can bring, and no delivered share taken of a count over all its casts (slice
mend-returns-90; ruling G812)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links.impact import BOARDS

LIMITED = BOARDS["limited"]


def _drawn(name: str) -> float:
    """The cards a copy of the real card ``name`` draws, on the limited board."""
    read = vr.card_readout(testkit.test_card(name), LIMITED)
    assert not read.errors
    return sum(
        f.value
        for one in read.families
        for f in one.figures
        if (one.family, f.part) == ("card draw", "yours")
    )


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .865 casts, .99 cards each
        ("Say Its Name", 0.835, 0.875),
        # .545 casts, 2.30 each
        ("Rise from the Wreck", 1.22, 1.27),
        # .562 casts, 1.17 to the hand each
        ("Back for Seconds", 0.64, 0.69),
        # .487 casts, 2.21 each
        ("Divergent Equation", 1.05, 1.10),
    ],
)
def test_a_counted_return_reads_the_casts_own_cards(name, least, most):
    assert least < _drawn(name) < most
