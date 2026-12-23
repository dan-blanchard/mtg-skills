"""One-turn boosts the measured runs left out (slice B6, rows B6.1 to B6.12).

The figures are worked by hand from the raw input files
(``~/mtg/tuner-work/cause-graph/impact/one-turn-boosts/hand.py``), never by the
functions under test; every card is a real one, read through the public entries.
"""

from __future__ import annotations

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
@pytest.mark.parametrize(
    ("name", "row", "events"),
    [
        # a sorcery, all yours +2/+1: size 3's row; its Warriors' lifelink left out
        ("Rush of Battle", "B6.1", (0.087841, 0.182015, 0.352259)),
        ("Overrun", "B6.1", (0.096527, 0.231030, 0.845866)),
        ("Compelled Duel", "B6.1", (0.093017, 0.201409, 0.662425)),
        # +2/+2 and +1/+1 on two creatures: 6 over 2, size 3's row
        ("Mabel's Mettle", "B6.2", (0.087841, 0.182015, 0.352259)),
        ("Gaea's Might", "B6.3", (0.093017, 0.201409, 0.662425)),
        # deathtouch alone kills; one of two modes
        ("Widow's Bite", "B6.4", (0.051330, 0.0, 0.0)),
        ("Deceive the Messenger", "B6.5", (0.0, 0.182015, 0.0)),
        # double strike alone kills, keeps and hits twice (CR 702.4b)
        ("Assault Strobe", "B6.4", (0.088921, 0.273405, 0.436647)),
        # first strike and deathtouch read as strike: your creature still kept
        ("Stingerquill Charm", "B6.4", (0.029640, 0.091135, 0.0)),
    ],
)
def test_a_pump_the_run_left_out_reads_its_row(name, row, events):
    got = tr.tricks(test_card(name), LIMITED)
    assert (got.kills, got.kept, got.damage) == pytest.approx(events, abs=CLOSE)
    assert got.status == qp.QUICK
    assert any(row in _rows(p) for p in got.parts)


def test_a_two_target_pump_reaches_no_more_than_a_pump_all():
    card = test_card("Mabel's Mettle")
    one = tr.trick_inputs()["rows"]["R1|3-4"]["kills"]
    assert tr.tricks(card, LIMITED).kills == pytest.approx(one, abs=CLOSE)
    wide = BRAWL.__class__(**{**vars(LIMITED), "your_creatures": 100.0})
    assert tr.tricks(card, wide).kills == pytest.approx(2 * one, abs=CLOSE)


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # firebending and lifelink alone: no part of the run is theirs
        ("Sozin's Comet", tr.GROUP_PUMP),
        ("Azorius Charm", tr.MODAL),
        ("Return of the Wildspeaker", tr.MODAL),
        ("Rapid Fire", ""),
        # Shore Up's pump is read alone since packet effects-2 (row R2B.rider)
    ],
)
def test_a_pump_no_row_reads_keeps_its_word(name, word):
    parts = tr.tricks(test_card(name), LIMITED).parts
    assert {p.word for p in parts} == {word}


def test_a_shrink_and_the_larger_one_under_a_condition_keep_their_words():
    """Take the Fall: -1/-0, or -4/-0 with an outlaw: two one-turn effects, neither
    read (a shrink is no raise the run measured)."""
    parts = tr.tricks(test_card("Take the Fall"), LIMITED).parts
    assert {p.word for p in parts} == {tr.SHRINK, tr.CONDITIONAL}
    assert not any(p.kills or p.kept or p.damage for p in parts)


# ── abilities ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "row", "limited", "brawl"),
    [
        # 2/1 to 4/3 once a turn at the sacrifice abilities' rate
        ("Sepulcher Ghoul", "B6.6", 0.309286, 0.285548),  # own-turns
        # 2/3: two casts cross a band, each half of it
        ("Ingenious Skaab", "B6.12", 0.555293, 0.499731),  # own-turns
        # enters 0.190 and attacks 0.217 (limited); the airbend target is no
        # second boosted creature
        ("Appa, Loyal Sky Bison", "B6.11", 0.356376, 0.243405),  # own-turns
        # nor is its "tap target creature"
        ("Graviton, Fundamental Force", "B6.7", 0.073456, 0.067088),  # own-turns
        # +2/+2 and trample on up to two creatures: the second where there is one
        ("The Huntsman's Redemption", "B6.7", 1.818292, 0.989728),  # own-turns
    ],
)
def test_an_abilitys_boost_by_hand(name, row, limited, brawl):
    card = test_card(name)
    assert ab.ability_boosts(card, LIMITED).yours == pytest.approx(limited, abs=CLOSE)
    assert ab.ability_boosts(card, BRAWL).yours == pytest.approx(brawl, abs=CLOSE)
    assert any(row in _rows(part) for _lk, part in _ability(name))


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
    sized = [part for _lk, part in _ability(name) if part.value]
    assert sized
    assert all(part.status == qp.QUICK for part in sized)
    assert all(rows <= _rows(part) for part in sized)


# invariant: the card's figure is its entering's, as before the slice
def test_a_boost_on_entering_or_turning_up_is_one_use():
    card = test_card("Efreet Weaponmaster")
    assert ab.ability_boosts(card, LIMITED).yours == pytest.approx(
        0.425548, abs=CLOSE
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
        ("Ferocification", ab.MULTI_TARGET),
        ("Anax and Cymede", ab.EVENT),
        ("Pippin, Warden of Isengard", ab.MANY_GIVEN),
    ],
)
# invariant: a unit outside every row keeps its word
def test_an_abilitys_boost_no_row_reads_keeps_its_word(name, word):
    assert {part.word for _lk, part in _ability(name)} == {word}


def test_a_shared_prowess_reads_less_than_one_that_crosses_alone():
    crosses = ab.ability_boosts(test_card("Monastery Swiftspear"), LIMITED).yours
    assert 0 < ab.ability_boosts(test_card("Ingenious Skaab"), LIMITED).yours < crosses


def test_a_new_reading_is_covered_as_quick_pass():
    boost = next(f for f in families.FAMILIES if f.name == "boost")
    rows = families.link_rows(boost, test_card("Sepulcher Ghoul"))
    assert {r["state"] for _lk, r in rows} == {"sized"}
    assert {r["input"] for _lk, r in rows} == {qp.QUICK}


# invariant: a cost that gives up one permanent is read at its rate
def test_a_cost_of_one_permanent_keeps_its_rate():
    husk = test_card("Nantuko Husk")
    got = ab.ability_boosts(husk, LIMITED).yours
    assert got == pytest.approx(0.605304, abs=CLOSE)  # own-turns
