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
_HASTY = "f0d3219436a57428e031821c41b95b49364327a2e81cb5f10379d2148d77cdf7"
_KICKED = "5f9c79cf1af65c17b10f7d72d41ce2d78b7b70cb83653ff965c0dfb265f7f49b"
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


def test_the_counted_kicks_are_the_scripts():
    data = files("mtg_utils").joinpath("data/kicked_spells.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == _KICKED
    assert len(json.loads(data)["cards"]) == 25


def test_a_kicked_spell_is_kicked_as_often_as_counted():
    """Fires of Victory draws a card if kicked: .52 of its .86 casts a copy, .45 cards,
    where its lands and its blue pay for .19. Tolarian Geyser gains 3 life if kicked:
    .44 of its .87 casts, 1.1 points."""
    drawn, gained = _of("Fires of Victory", "card draw"), _of("Tolarian Geyser", "life")
    assert 0.38 < drawn.value < 0.52
    assert 0.95 < gained.value < 1.3
    assert not any("702.33a" in word for one in (drawn, gained) for word in one.words)


def test_half_of_a_players_creatures_is_half_of_each_count():
    """Rush of Dread: an opponent with one creature or more sacrifices half of them,
    rounded up: one of one or two, two of three or four, 1.4 to 1.5 over the counts of
    limited, for each of its .73 casts."""
    assert 0.95 < _of("Rush of Dread", "removal", "theirs").value < 1.2


def test_the_counted_hasty_tokens_are_the_scripts():
    data = files("mtg_utils").joinpath("data/hasty_tokens.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == _HASTY
    held = json.loads(data)
    assert held["any"]["casts"] == sum(one["casts"] for one in held["cards"].values())


def test_a_counter_on_the_next_creature_cast_waits_for_one():
    """Summon: Fenrir's second chapter: .80 of the copies get to it, and a creature of
    yours comes on .58 to .60 of such turns: .47 counters. The line's own log, 1.24 a
    copy, holds the chapter and the trigger it sets up alike and is not read for it."""
    placed = _of("Summon: Fenrir", "boosts", "counters placed")
    assert 0.38 < placed.value < 0.56
