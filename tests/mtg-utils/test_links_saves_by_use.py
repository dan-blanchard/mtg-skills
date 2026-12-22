"""The saves an ability brings, shield counters and wards paid otherwise than in mana
(batch B9, first half): real cards through ``protected``."""

from __future__ import annotations

import pytest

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
        ("Rampaging Spiketail", 0.2961, 0.2149),
        ("Patriot, Shield Wielder", 0.5597, 0.4232),
        ("Kin-Tree Warden", 0.9685, 0.9762),
        ("Bark-Knuckle Boxer", 0.6461, 0.5939),
        ("Dapper Shieldmate", 1.795, 1.4742),
        ("Spectral Snatcher", 0.1116, 0.0885),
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
    assert pi.protected(card, LIMITED).stops == pytest.approx(0.269224, rel=1e-3)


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


@pytest.mark.parametrize(
    ("name", "word"),
    [("Selfless Spirit", si.GIVES_UP), ("Old Hob, Alleycat Blues", si.NARROWED)],
)
def test_a_save_that_stays_unread_says_why(name, word):
    got = pi.protected(test_card(name), LIMITED)
    assert got.yours == 0
    assert word in got.words


# invariant: the readings beside this batch's stay as they were
def test_sisters_do_not_move():
    for name, value in (("Snakeskin Veil", 0.384386), ("Slippery Bogle", 1.235398)):
        assert pi.protected(test_card(name), LIMITED).yours == pytest.approx(
            value, abs=1e-5
        )
