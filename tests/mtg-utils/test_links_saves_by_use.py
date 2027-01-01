"""The saves an ability brings, shield counters and wards paid otherwise than in mana
(batch B9, first half): real cards through ``protected``."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import save_impact as si
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


def _lasting(name: str, verb: str) -> float:
    """What ``verb`` held for the whole stay reads on the card's own body."""
    link = pi.pr.printed_ward(1)
    as_kept = pi.replace(
        link, verb=verb, stops=pr.STOPS[verb][0], tax="", tax_mana=None
    )
    return pi._self_reading(test_card(name), LIMITED, (as_kept,)).yours


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Foot Elite", 0.4418, 0.3342),
        ("Rampaging Spiketail", 0.3528, 0.1935),
        ("Patriot, Shield Wielder", 0.4245, 0.3275),
        ("Kin-Tree Warden", 1.0210, 1.0237),
        # counted: .852 turns of four mana spent on spells (worked)
        ("Bark-Knuckle Boxer", 0.7422, 0.6572),
        ("Dapper Shieldmate", 2.6255, 2.1220),
        ("Spectral Snatcher", 0.1307, 0.1012),  # from the code
        # as it enters or by a chapter: the round before your turn (own turns, C)
        # one use, turned face up or entering: the larger, never both
        ("Rakish Scoundrel", 0.47, 0.237),
        # its own death is no event at a rate
        ("Bronzehide Lion", 1.5252, 1.3980),
        # alone on .33 of the attacks of the turns he is out, .38 of those with most turns
        # to come (Brawl .36 and .42): between the two, where a condition read .7
        ("Luke Cage, Power Man", 0.4747 / 0.7 * 0.354, 0.3865 / 0.7 * 0.389),
        # turned face up, at its factor
        ("Mistfire Weaver", 0.1725, 0.1261),
        # a group, by the creatures it reaches
        ("Archangel Avacyn", 1.055, 0.749),
        # chapter III, two own turns late: by hand 1.14 / 0.80 on the board's own mix
        # of creatures, 0.98 / 0.62 with no lag
        ("Song of Freyalise", 1.0503, 0.7061),
    ],
)
def test_a_save_by_hand(name, limited, brawl):
    for board, by_hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = pi.protected(test_card(name), board)
        assert got.yours == pytest.approx(by_hand, rel=0.02)
        assert got.status == qp.QUICK


def test_one_save_as_it_enters_is_under_one_each_attack():
    enters = pi.protected(test_card("Rampaging Spiketail"), LIMITED).kept
    attacks = pi.protected(test_card("Foot Elite"), LIMITED).kept
    assert 0 < enters < attacks


@pytest.mark.parametrize("name", ["Kin-Tree Warden", "Bark-Knuckle Boxer"])
def test_a_save_for_a_turn_is_under_half_the_lasting_keyword(name):
    got = pi.protected(test_card(name), LIMITED).yours
    assert 0 < got < _lasting(name, "indestructible") / 2


def test_a_shield_counter_stops_one_answer():
    card = test_card("Dapper Shieldmate")
    (link,) = (lk for lk in pr.card_protection_links(card) if lk.counters)
    assert (link.verb, link.protects, link.counters, link.once) == (
        "shield counter",
        "self",
        1,
        True,
    )
    whole = _lasting("Dapper Shieldmate", "indestructible")
    assert whole / 2 < pi.protected(card, LIMITED).yours < whole
    # one answer a counter: what a copy that has spent it meets is not stopped
    assert pi.protected(card, LIMITED).stops == pytest.approx(
        0.272214, rel=1e-3
    )  # from the code


@pytest.mark.parametrize(
    ("name", "mana"),
    [("Spectral Snatcher", 3), ("Strife Scholar", 2), ("Kappa Cannoneer", 3)],
)
def test_a_ward_paid_otherwise_reads_a_mana_wards_share(name, mana):
    card = test_card(name)
    got = pi.protected(card, LIMITED)
    assert got.status == qp.QUICK
    assert got.tax == 0
    plain = pi._self_reading(card, LIMITED, (pr.printed_ward(mana),)).yours
    assert got.yours == pytest.approx(plain)


# invariant: what stays unread here is unread on the base too
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Odric, Lunarch Marshal", si.ASKS_KEYWORD),
        ("Old Fat Spider Can't See Me", si.HOW_LONG),
        ("Tale of Tinúviel", si.HOW_LONG),
        ("Tenth District Hero", si.WHEN),
        ("Tyvar, the Pummeler", si.TAPS),
        ("King of the Oathbreakers", si.PHASE_GONE),
        ("Guardian of Faith", si.PHASE_GONE),
        ("Robe of Stars", si.PHASE_GONE),
    ],
)
def test_a_save_that_stays_unread_says_why(name, word):
    got = pi.protected(test_card(name), LIMITED)
    assert got.yours == 0
    assert word in got.words


@pytest.mark.parametrize(
    ("name", "mark"),
    [
        ("Strife Scholar", pi.WARD_LIFE_AS_READ),
        ("Spectral Snatcher", pi.WARD_AS_READ),
    ],
)
def test_a_ward_paid_in_life_is_marked_high(name, mark):
    assert mark in pi.protected(test_card(name), LIMITED).marks


@pytest.mark.parametrize(
    ("name", "status"), [("Foot Elite", qp.QUICK), ("Snakeskin Veil", pi.STATED)]
)
def test_creatures_kept_by_a_save_show_their_status(name, status):
    (family,) = (f for f in fm.FAMILIES if f.name == qp.PROTECTION)
    figures = {f.part: f for f in family.read(test_card(name), LIMITED, None)}
    figure = figures["yours, kept by a save"]
    assert figure.status == status


# the readings beside this batch's (the curve by size, 2026-12-24)
def test_sisters_do_not_move():
    for name, value in (
        ("Snakeskin Veil", 0.536272),
        ("Slippery Bogle", 1.284547),
    ):  # from the code
        assert pi.protected(test_card(name), LIMITED).yours == pytest.approx(
            value, abs=1e-5
        )
