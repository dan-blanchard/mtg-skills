"""The most played cards that were still read wrong, the second list (left-rest-1): each
test a real card, the figure worked by hand beside it."""

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import prices
from mtg_utils._analysis.links.impact import BOARDS

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]
_LAND_LIFE = "d7ff41a90f31a85b31b64ef028e3e068e43f867eba9d1ddcdf4d1ea195f700b3"


def _figures(name: str, board=LIMITED) -> dict:
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return {
        (one.family, f.part, f.unit): f for one in read.families for f in one.figures
    }


def _of(name: str, family: str, part: str = "yours", board=LIMITED):
    (got,) = [
        f
        for (fam, p, _u), f in _figures(name, board).items()
        if (fam, p) == (family, part)
    ]
    return got


def test_the_counted_file_is_the_scripts():
    data = files("mtg_utils").joinpath("data/land_life.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == _LAND_LIFE
    paid = json.loads(data)["paid"]
    assert (paid["3"]["plays"], paid["2"]["plays"]) == (130913, 32599)


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # 3 life on .325 of the plays of such lands: .98
        ("Sink into Stupor // Soporific Springs", 0.85, 1.1),
        # 2 life on .215 of them: .43
        ("Steam Vents", 0.36, 0.5),
    ],
)
def test_a_lands_life_is_paid_as_often_as_counted(name, least, most):
    assert -most < _of(name, "life").value < -least
    # nobody counted them there: paid where the mana has a use (the stated rule)
    assert _of(name, "life", board=BRAWL).value < -most


def test_a_kind_of_several_names_reaches_the_cards_own_tokens():
    """At Knifepoint: outlaws (five kinds) have first strike on your turn, and its own
    Mercenaries are outlaws: 1.1 points on the average deck's, .3 to .5 on its own."""
    assert 1.3 < _of("At Knifepoint", "boosts").value < 1.7


def test_a_token_held_to_one_kind_of_blocker_says_so():
    """Foggy Swamp Spirit Keeper's Spirits can't block or be blocked by non-Spirits."""
    said = _of("Foggy Swamp Spirit Keeper", "creature tokens' bodies").words
    assert any(w.startswith("LOW") and "of one kind alone" in w for w in said)


def test_a_second_cast_paid_by_taps_costs_their_block():
    """Group Project's flashback taps three creatures: a sorcery is cast after combat, so
    each loses its block of that round, at the .57 second casts a copy was logged with:
    .57 x 3 x half of a cheap body's rent of a round (about 2.1) = 1.8 points."""
    paid = _of("Group Project", "prices", "yours: creatures tapped as a price")
    assert -2.1 < paid.value < -1.5
    assert paid.words == (prices.AFTER_COMBAT,)
