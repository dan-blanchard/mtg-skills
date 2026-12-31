"""One-turn boosts the measured runs left out (slice B6, rows B6.1 to B6.12).

The figures are worked by hand from the raw input files
(``~/mtg/tuner-work/cause-graph/impact/one-turn-boosts/hand.py``), never by the
functions under test; every card is a real one, read through the public entries.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

CLOSE = 1e-5


def _rows(part) -> set[str]:
    return {name for name, status in part.inputs if status == qp.QUICK}


def _ability(name: str) -> list:
    card = test_card(name)
    return [
        (lk, ab.link_ability_boost(lk, card, LIMITED))
        for lk in card_boost_links(card)
        if ab.ability_link(lk, card)
    ]


# ── spells ───────────────────────────────────────────────────────────────────────
# each event by what the pump gives (test_links_what_a_pump_gives.py). It fails too when a
# pump on one creature or two reads a row counted on a pump of all
@pytest.mark.parametrize(
    ("name", "row", "events"),
    [
        # Rush of Battle and Overrun left this list: a sorcery that pumps ALL your
        # creatures reads the rows counted on such spells (test_links_pump_of_all.py)
        # a sorcery's +3/+3 answers no spell: it keeps what the counted sorcery did
        ("Compelled Duel", "B6.1", (0.093017, 0.0546, 0.662425)),
        # +2/+2 whole (.087841, .214040, .352259), and +1/+1 (.043921, .125920, .176129:
        # half the counted two, kept by one toughness) on the other where a second
        # creature attacks: .404322 of the time
        ("Mabel's Mettle", "B6.2", (0.105599, 0.264953, 0.423471)),
        ("Gaea's Might", "B6.3", (0.093017, 0.223461, 0.662425)),
        # deathtouch alone kills; a mode of two at its full number
        ("Widow's Bite", "B6.4", (0.113280, 0.0, 0.0)),
        # three power fewer keep yours as three toughness more do
        ("Deceive the Messenger", "B6.5", (0.0, 0.214040, 0.0)),
        # double strike alone kills, keeps and hits twice (CR 702.4b)
        ("Assault Strobe", "B6.4", (0.088564, 0.139375, 1.492460)),
        # first strike and deathtouch read as strike: your creature still kept
        ("Stingerquill Charm", "B6.4", (0.108313, 0.307892, 0.0)),
    ],
)
def test_a_pump_the_run_left_out_reads_its_row(name, row, events):
    got = tr.tricks(test_card(name), LIMITED)
    assert (got.kills, got.kept, got.damage) == pytest.approx(events, abs=CLOSE)
    assert got.status == qp.QUICK
    assert any(row in _rows(p) for p in got.parts)


def test_a_two_target_pump_reaches_no_more_than_its_two_targets():
    card = test_card("Coordinated Assault")
    strikes = tr.trick_inputs()["rows"]["R2|strike"]["split"]["by_keyword"]
    one = strikes["firststrike"]["1"]["kills"]  # +1/+0 and first strike
    # .404322: how often a second creature attacks beside a first (limited's spread of
    # your creatures, each attacking .42 of the time)
    assert tr.tricks(card, LIMITED).kills == pytest.approx(one * 1.404322, abs=CLOSE)
    # where every creature attacks: a second one as often as a second one is out
    every = replace(LIMITED, attack_rate=1.0)
    there = LIMITED.at_least("yours", 2) / LIMITED.at_least("yours", 1)
    assert tr.tricks(card, every).kills == pytest.approx(one * (1 + there), abs=CLOSE)


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # firebending alone: no part of the run is its (a lifelink alone gains its life:
        # shapes-4)
        ("Sozin's Comet", tr.GROUP_PUMP),
        # Return of the Wildspeaker's group pump is read at the share of creatures
        # that are not Human since p3-boosts-1 (test_links_p3_boosts_1.py)
        ("Rapid Fire", ""),
        # Shore Up's pump is read alone since packet effects-2 (row R2B.rider)
    ],
)
def test_a_pump_no_row_reads_keeps_its_word(name, word):
    parts = tr.tricks(test_card(name), LIMITED).parts
    assert {p.word for p in parts} == {word}


def test_a_shrink_and_the_larger_one_under_a_condition_read_no_raise():
    """Take the Fall: -1/-0, or -4/-0 with an outlaw, and a card drawn: no raise's
    figure, the power each takes learned (``test_links_small_boosts``)."""
    parts = tr.tricks(test_card("Take the Fall"), LIMITED).parts
    assert {p.word for p in parts} == {""}
    assert all(p.lowered for p in parts)
    assert not any(p.kills or p.kept or p.damage for p in parts)


# ── abilities ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "row", "limited", "brawl"),
    [
        # 1/2 to 3/4 at the sacrifice abilities' rate: an artifact, whose worth nobody
        # has counted (a creature given up is worth more: Nantuko Husk, below)
        ("Atog", "B6.6", 0.292502, 0.266133),  # from the code
        # 2/3: each cast one point of each for half a round
        (
            "Ingenious Skaab",
            "",
            0.307776,
            0.278300,
        ),  # own-turns  ; from the code  ; the step on the same creature, 2026-12-25
        # enters 0.190 and attacks 0.217 (limited); the airbend target is no
        # second boosted creature
        (
            "Appa, Loyal Sky Bison",
            "B6.11",
            0.409187,  # the step on the same creature, 2026-12-25
            0.275233,  # the step on the same creature, 2026-12-25
        ),  # own-turns  ; from the code
        # nor is its "tap target creature"
        # +2/+2 and trample on up to two creatures: the second where there is one
        (
            "The Huntsman's Redemption",
            "B6.7",
            # chapter III, two of your turns after the Saga: by the copies whose game
            # lasts that long (.601 of .806 cast on limited, the log .627)
            0.719581,  # the step on the same creature, 2026-12-25
            0.385881,  # the step on the same creature, 2026-12-25
        ),
    ],
)
# invariant: Atog stands for Sepulcher Ghoul, whose price is no longer paid
def test_an_abilitys_boost_by_hand(name, row, limited, brawl):
    card = test_card(name)
    assert ab.ability_boosts(card, LIMITED).yours == pytest.approx(limited, abs=CLOSE)
    assert ab.ability_boosts(card, BRAWL).yours == pytest.approx(brawl, abs=CLOSE)
    assert not row or any(row in _rows(part) for _lk, part in _ability(name))


# invariant: the rows left of the list; Furyblade Vampire's line is open now
@pytest.mark.parametrize(
    ("name", "rows"),
    [
        ("Aerial Guide", {"B6.9"}),
        ("Ticket Booth // Tunnel of Hate", {"B6.8"}),
        ("The Huntsman's Redemption", {"B6.7", "Q2.2"}),
        ("Shredder, Unrelenting", {"B6.11"}),
        ("Sanguine Savior", {"B6.10"}),
    ],
)
def test_an_abilitys_boost_reads_its_rows(name, rows):
    sized = [part for _lk, part in _ability(name) if part.value or part.drained]
    assert sized
    assert all(part.status == qp.QUICK for part in sized)
    assert all(rows <= _rows(part) for part in sized)


# invariant: the card's figure is its entering's, as before the slice
def test_a_boost_on_entering_or_turning_up_is_one_use():
    card = test_card("Efreet Weaponmaster")
    assert ab.ability_boosts(card, LIMITED).yours == pytest.approx(
        0.216964,  # the step on the same creature, 2026-12-25
        abs=CLOSE,  # from the code
    )  # own-turns


def test_the_turned_up_half_is_read_at_the_condition_value():
    by_event = {lk.delivery: part for lk, part in _ability("Efreet Weaponmaster")}
    entered, turned = (
        by_event[f"triggered:{e}"].value for e in ("enters", "turnfaceup")
    )
    assert turned == pytest.approx(entered * qp.factor(qp.row("B6.10")), abs=CLOSE)
    assert 0 < turned < entered


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Pippin, Warden of Isengard", ab.MANY_GIVEN),
    ],
)
# invariant: a unit outside every row keeps its word
def test_an_abilitys_boost_no_row_reads_keeps_its_word(name, word):
    assert {part.word for _lk, part in _ability(name)} == {word}


def test_a_shared_prowess_reads_less_than_one_that_crosses_alone():
    crosses = ab.ability_boosts(test_card("Monastery Swiftspear"), LIMITED).yours
    assert 0 < ab.ability_boosts(test_card("Ingenious Skaab"), LIMITED).yours < crosses


# invariant: Atog stands for Sepulcher Ghoul, whose price is no longer paid
def test_a_new_reading_is_covered_as_quick_pass():
    boost = next(f for f in families.FAMILIES if f.name == "boost")
    rows = families.link_rows(boost, test_card("Atog"))
    assert {r["state"] for _lk, r in rows} == {"sized"}
    assert {r["input"] for _lk, r in rows} == {qp.QUICK}


def test_a_creature_given_up_for_one_turn_of_a_boost_is_not():
    """Nantuko Husk, "Sacrifice a creature: this creature gets +2/+2": .25 of a point
    for half a creature; Sepulcher Ghoul the same once a turn, .21 for .43."""
    for name in ("Nantuko Husk", "Sepulcher Ghoul"):
        got = ab.ability_boosts(test_card(name), LIMITED)
        assert not got.yours
        assert got.words == (ab.ABOVE_ITS_WORTH,)
