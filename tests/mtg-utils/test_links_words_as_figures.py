"""ADR-0070's amendment "a word is no figure: a pump before a bite, a Spawn's mana, the
mana they get" (slice words-1): real cards through the public entries on the real boards,
each inside a range around a figure worked by hand before the code ran
(``~/mtg/tuner-work/cause-graph/impact/words-1/table.tsv``: the trick run's row a seen
copy, ``data/trick_inputs.json``; the counted use of an extra mana by turn,
``data/mana_use_share.json``, over the cast turns of ``data/arrival.json``)."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import counter_impact as cn
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.choices import card_options, is_given_up
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.links.impact import bodies, impact, side_share
from mtg_utils._analysis.links.mana import card_mana_links

LIMITED, BRAWL = BOARDS["limited"], BOARDS["brawl"]


def card(name: str) -> dict:
    return testkit.test_card(name)


def _near(value: float, hand: float, by: float = 0.01) -> bool:
    return hand * (1 - by) < value < hand * (1 + by)


def _family(name: str) -> fm.Family:
    return next(f for f in fm.FAMILIES if f.name == name)


# ── a pump before a bite or a fight ──────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Clear Shot", 0.1761, 0.1374),  # +1/+1: half the counted two
        ("Bite Down on Crime", 0.6624, 0.4696),  # +2/+0
        ("Savage Smash", 0.3523, 0.2748),  # +2/+2: the band of 3 and 4
        ("Savage Punch", 0.0907, 0.0780),  # with a creature of power 4: .257 of casts
        ("Throw from the Saddle", 0.1447, 0.1358),  # unless it is a Mount: .822
        ("Temur Charm", 0.1761, 0.1374),  # +1/+1, one mode of three at its full number
        # +1/+0, in no band of the run: the cell stated for one power, as +1/+1's
        ("Diplomatic Relations", 0.1761, 0.1374),
        ("Rabid Gnaw", 0.1761, 0.1381),
        ("Swift Kick", 0.1761, 0.1249),
    ],
)
def test_a_pump_before_a_bite_reads_its_life_part_alone(name, limited, brawl):
    """What the pump adds to the kill is in the counted share of such spells, so the
    trick run's kills and kept are left out."""
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = tr.tricks(card(name), board)
        assert _near(got.damage, hand)
        assert got.kills == got.kept == 0


def test_the_removal_of_a_bite_with_a_pump_does_not_move():
    # .960 of a plain kill, the counted share, whatever the pump
    assert _near(impact(card("Clear Shot"), LIMITED, "theirs")[0], 0.696)


# neither card holds a pump on the creature that bites
def test_a_bite_with_no_pump_and_a_pump_in_another_mode_stay():
    assert tr.tricks(card("Bite Down"), LIMITED).damage == 0
    got = tr.tricks(card("Epic Fight"), LIMITED)
    assert _near(got.kills, 0.0930)
    assert _near(got.kept, 0.0546)  # a sorcery: what the counted ones kept
    assert _near(got.damage, 0.6624)


def test_one_power_under_a_condition_is_less_than_one_power():
    """Burrog Barrage: +1/+0 only "if you've cast another instant or sorcery spell this
    turn", which nobody counts for a card: the one condition value of the .176."""
    got = tr.tricks(card("Burrog Barrage"), LIMITED)
    assert 0 < got.damage < 0.1761 * 0.75
    assert got.kills == got.kept == 0


def test_the_pump_of_a_later_sentence_is_given_whole():
    """Ent's Fury: only the counter asks power 4 or more; "then that creature gets
    +1/+1" is one power before a fight, whole."""
    got = tr.tricks(card("Ent's Fury"), LIMITED)
    assert _near(got.damage, 0.1761)
    assert not got.words


def test_the_attacker_a_removal_frees_deals_its_power():
    """Ride Down: .207 blockers destroyed a seen copy, times the 2.22 power of your
    average creature."""
    got = tr.tricks(card("Ride Down"), LIMITED)
    assert _near(got.damage, 0.460)
    gone = impact(card("Ride Down"), LIMITED, "theirs")[0]
    assert _near(got.damage, gone * LIMITED.mean_power(), 0.001)


# ── a kill that asks for the size its own pump leaves ────────────────────────────
def test_a_kill_after_its_own_shrink_asks_for_the_size_before_it():
    """Depressurize: -3/-0, then "if that creature's power is 0 or less, destroy it": a
    creature of power 3 or less as it is cast (CR 608.2c, 608.2h)."""
    (link,) = card_leave_links(card("Depressurize"), side_share("theirs"))
    assert link.pumped
    assert link.narrowed == ("Power:LE:3",)
    folds = _family("leave").folds
    assert folds is not None
    assert folds(link) == ("Pump",)
    assert _near(impact(card("Depressurize"), LIMITED, "theirs")[0], 0.722)
    plain = card_leave_links(card("Bite Down"), side_share("theirs"))
    assert [folds(one) for one in plain if one.pumped or folds(one)] == []


# ── a creature token that sacrifices itself for mana ─────────────────────────────
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Malevolent Rumble", 0.5287, 0.4224),
        ("Writhing Chrysalis", 1.1188, 0.8397),  # two held at once  # from the code
        ("Unfathomable Truths", 0.3826, 0.2700),
        # as it is cast and as it dies: .6063 + .2929
        ("Eldrazi Repurposer", 0.8992, 0.6849),
    ],
)
def test_a_spawns_mana_is_held_like_a_treasures(name, limited, brawl):
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = mu.mana_with_a_use(card(name), board)
        assert _near(got.yours, hand, 0.005)
        assert got.status == mu.QUICK
        assert mu.CREATURE_TOKEN in {word for word, _verb in got.left}


def test_a_spawns_mana_is_less_than_its_tokens_and_a_later_ones_less_again():
    rumble = mu.mana_with_a_use(card("Malevolent Rumble"), LIMITED).yours
    made = bodies(card("Malevolent Rumble"), LIMITED)
    assert made / 2 < rumble < made
    assert mu.mana_with_a_use(card("Unfathomable Truths"), LIMITED).yours < rumble


def test_an_ability_that_asks_more_than_the_token_gives_is_used_for_the_body():
    got = mu.mana_with_a_use(card("Propagator Drone"), LIMITED)
    assert got.yours == 0
    assert [word for word, _verb in got.left] == [mu.ABOVE_ITS_PRICE]
    assert bodies(card("Propagator Drone"), LIMITED) > 0


def test_a_spawns_body_and_its_mana_are_two_options_of_one_choice():
    (body,) = card_body_links(card("Malevolent Rumble"))
    (mana,) = card_mana_links(card("Malevolent Rumble"))
    assert body.option is not None
    assert mana.option is not None
    assert body.option.choice == mana.option.choice
    assert (body.option.option, mana.option.option) == (0, 1)
    assert (body.option.chosen, body.option.printed) == (1, 2)
    assert is_given_up(body.option)


def test_a_tokens_ability_handed_to_it_by_the_next_sentence_is_its_own():
    (later,) = card_mana_links(card("Glimpse the Impossible"))
    assert is_given_up(later.option)


def test_an_ability_given_to_those_tokens_is_theirs():
    # "They have 'Sacrifice this token: Add {C}'", a sentence phase types beside them
    (mana,) = card_mana_links(card("Vile Redeemer"))
    assert is_given_up(mana.option)


def test_a_mode_that_makes_one_keeps_its_own_mark():
    (mana,) = card_mana_links(card("Warping Wail"))
    assert mana.option is not None
    assert mana.option.printed == 3
    assert not is_given_up(mana.option)
    # the token's two uses are no fourth and fifth thing to choose
    assert len(card_options(card("Warping Wail"))) == 3


# invariant: the mark is a fact, no number reads it as a mode
def test_the_mark_moves_no_figure_of_the_tokens_own_anthem():
    # her own tokens at the counted casts of noncreature spells, as on the readers' line
    figures = _family("boost").read(card("Vraska, Soul of Stone"), LIMITED, None)
    assert [_near(f.value, 0.6122) for f in figures if f.part == "yours"] == [True]


# ── the mana an opponent gets ────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Buy Your Silence", 0.3826, 0.2700),
        ("Minimus Containment", 0.5567, 0.4904),
        # two Treasures for each spell it stops, .287 of its casts
        ("An Offer You Can't Refuse", 0.3138, 0.2964),
    ],
)
def test_the_mana_an_opponent_gets_is_their_own_part(name, limited, brawl):
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = mu.mana_with_a_use(card(name), board)
        assert _near(got.theirs, hand)
        assert got.yours == 0
        figures = _family("mana").read(card(name), board, None)
        (theirs,) = (f for f in figures if f.part == fm.MANA_THEIRS)
        assert theirs.value == got.theirs
        assert (theirs.status, theirs.words) == (mu.QUICK, (mu.FOR_THEM,))


def test_a_counterspells_gift_comes_with_the_spell_it_stops():
    offer = card("An Offer You Can't Refuse")
    got = cn.spells_stopped(offer, LIMITED)
    stops = got.measured.value + got.inferred.value
    theirs = mu.mana_with_a_use(offer, LIMITED).theirs
    assert stops < theirs < 2 * stops


def test_a_land_of_theirs_from_an_aura_taps_for_one_a_turn_while_it_stays():
    """Imprisoned in the Moon: 1.066 with no Aura ever gone, .784 from their next turn."""
    theirs = mu.mana_with_a_use(card("Imprisoned in the Moon"), LIMITED).theirs
    assert theirs > 0.784
    assert theirs < 1.066


def test_the_two_halves_of_one_trigger_are_equal_and_not_netted():
    got = mu.mana_with_a_use(card("Generous Plunderer"), LIMITED)
    assert _near(got.yours, 1.2627, 0.001)  # from the code
    assert got.theirs == pytest.approx(got.yours)


# invariant: none of these gives an opponent mana of the card's own doing
@pytest.mark.parametrize(
    "name",
    [
        "Vraska, the Silencer",  # the Treasure is yours
        "Kitesail Larcenist",  # each player's permanent, while it stays
        "Blooming Blast",  # a promised gift: the ways to cast's
        "Chaos Balor",  # a mode you aim at either player
        "Smoke Spirits' Aid",  # you create the Treasure
    ],
)
def test_what_gives_an_opponent_no_mana_reads_none(name):
    assert mu.mana_with_a_use(card(name), LIMITED).theirs == 0


def test_the_meter_reads_the_mana_they_get():
    at = [f.name for f in fm.FAMILIES].index("mana")
    rows = fm.link_rows(fm.FAMILIES[at], card("Buy Your Silence"))
    assert [(r["state"], r["input"]) for _lk, r in rows] == [("sized", mu.QUICK)]
