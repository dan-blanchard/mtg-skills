"""The heaviest open rows of limited, the counts (open-top-2d): each test a real card, the
figure worked by hand beside it."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links.impact import BOARDS

LIMITED = BOARDS["limited"]


def _of(name: str, family: str, part: str, board=LIMITED) -> float:
    """The value of one figure of the real card ``name``; 0 where it has none."""
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return sum(
        f.value
        for one in read.families
        for f in one.figures
        if (one.family, f.part) == (family, part)
    )


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # its own plays by own turn, each times the share whose mana has a use less the
        # share that paid 2 life: .061 on turn 1, .026, .030, .019, .015, ...
        ("Breeding Pool", 0.17, 0.2),
        ("Watery Grave", 0.16, 0.19),
        # 3 life, paid oftener; every land drop's turns
        ("Fell the Profane // Fell Mire", 0.145, 0.18),
    ],
)
def test_a_land_whose_life_is_not_paid_loses_its_mana(name, least, most):
    """The owner's decision 279, limited alone: the life as often as counted, the mana
    on the plays that had a use for it and did not pay."""
    assert -most < _of(name, "mana", "tapped entry") < -least
    # his decision 2 stands on the others: the life whenever the mana has a use
    for board in ("brawl", "commander"):
        assert _of(name, "mana", "tapped entry", BOARDS[board]) == 0
        assert _of(name, "life", "yours", BOARDS[board]) < -0.9
