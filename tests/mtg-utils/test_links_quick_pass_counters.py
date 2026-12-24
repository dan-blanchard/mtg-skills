"""The quick pass, batch Q5 (the coordinator's G258 under decisions 13, 74, 75, 78 and 88;
ADR-0070's amendment "the quick pass: narrowed and returning counters"; G310): a narrowed
counter and a counter that returns the spell to the library's top read THE PLAIN COUNTER's
stops (the HARD group's curve at the card's mana value, its stop shares, lifted as HARD is),
the narrowed one's each term times the share of the opponents' casts its arms admit, status
QUICK PASS; a return to the hand or an exile with a return is a delay, not a stop.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/quick-pass/q5/hand.py`` and its copy
``q5/fix1/hand.py`` (adds Mesmeric Glare; the pinned JSON files alone, ``hand.txt``)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import counter_impact as cn
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED

BOARDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


def _near(got: float, hand: float) -> bool:
    """Two-sided: within 1e-5 of the hand value."""
    return hand - 1e-5 < got < hand + 1e-5


# (card, board): (measured, inferred), from hand.txt
HAND = {
    ("Negate", "limited"): (0.071951, 0.152280),
    ("Negate", "brawl"): (0.068493, 0.140204),
    ("Negate", "commander"): (0.095466, 0.202102),
    ("Dispel", "limited"): (0.0, 0.070002),
    ("Dispel", "brawl"): (0.0, 0.064451),
    ("Dispel", "commander"): (0.0, 0.092905),
    ("Memory Lapse", "limited"): (0.424226, 0.152280),
    ("Memory Lapse", "brawl"): (0.403840, 0.140204),
    ("Memory Lapse", "commander"): (0.562872, 0.202102),
    ("Disdainful Stroke", "limited"): (0.134979, 0.048452),
    ("Disdainful Stroke", "commander"): (0.179093, 0.064304),
    ("Swan Song", "limited"): (0.045125, 0.152280),
    ("Swan Song", "commander"): (0.059873, 0.202102),
    ("Consign to Memory", "limited"): (0.091344, 0.032789),
    ("Consign to Memory", "brawl"): (0.086955, 0.030189),
    # "mana value 1 or less" (the ceiling's band is the file's mv_ge2)
    ("Minor Misstep", "limited"): (0.052892, 0.018986),
    ("Minor Misstep", "brawl"): (0.050350, 0.017480),
    ("Minor Misstep", "commander"): (0.070178, 0.025198),
    # "mana value 3 or less" (the ceiling's band is the file's mv_ge4: the `+ 1`)
    ("Hypnotic Sprite // Mesmeric Glare", "limited"): (0.293513, 0.105114),
    ("Hypnotic Sprite // Mesmeric Glare", "brawl"): (0.279108, 0.096812),
    ("Hypnotic Sprite // Mesmeric Glare", "commander"): (0.387949, 0.139032),
}


#: the two names only the hand table holds: ``build-card-snapshot`` reads a
#: ``_REAL_CASES`` table's values and cannot see a tuple key, so a rebuild would
#: drop them from the snapshot
_REAL_CASES = {
    "mana value 1 or less": "Minor Misstep",
    "mana value 3 or less": "Hypnotic Sprite // Mesmeric Glare",
}
assert set(_REAL_CASES.values()) <= {name for name, _board in HAND}


@pytest.mark.parametrize(("name", "board"), sorted(HAND))
def test_a_narrowed_or_returning_counter_reads_the_plain_counter_times_its_share(
    name, board
):
    """Negate: the plain counter's measured stops times the opponents' noncreature
    permanent spells' share (0.1696; not 1, the plain reading 0.4242; not the
    noncreature share of every cast, 0.3636), its inferred term whole (every instant
    or sorcery is noncreature). Dispel: no permanent spell is an instant, so 0
    measured; the inferred term times the instants' share of instants and sorceries
    (0.4597). Swan Song: three arms added (enchantments 0.1064 of permanent spells;
    instants and sorceries the whole). Consign to Memory: a colourless spell split as
    every spell is (0.2153 each term, in the sets with cards that ask for one, a card
    with devoid among them; 0.0498 over every set, by the mana costs' colours); its
    ability arm stops no spell. Memory Lapse: the spell IS countered (CR 701.6a): the plain counter."""
    got = cn.spells_stopped(testkit.test_card(name), BOARDS[board])
    measured, inferred = HAND[(name, board)]
    assert _near(got.measured.value, measured)
    assert _near(got.inferred.value, inferred)
    assert got.measured.status == cn.QUICK == families.QUICK
    assert not got.left


def test_dispel_never_reads_a_creature_counter_s_rate():
    got = cn.spells_stopped(testkit.test_card("Dispel"), LIMITED)
    assert got.measured.value == 0
    assert "Q5.1" in got.measured.why


def test_a_returning_counter_says_where_the_spell_goes():
    got = cn.spells_stopped(testkit.test_card("Memory Lapse"), LIMITED)
    assert "Q5.2" in got.measured.why
    assert cn.RETURNS_BESIDE in got.measured.why


def test_an_arm_with_no_row_keeps_its_word():
    """Tale's End counters a legendary spell: the file has no legendary row."""
    got = cn.spells_stopped(testkit.test_card("Tale's End"), LIMITED)
    assert got.measured.value == 0
    assert (cn.NARROWED_ARMS, "Counter") in got.left


def test_a_cost_feature_counter_is_not_lifted():
    """Force of Negation's pitch: read on limited, unsized on Brawl (A2.1d)."""
    card = testkit.test_card("Force of Negation")
    assert cn.spells_stopped(card, LIMITED).measured.value > 0
    got = cn.spells_stopped(card, BRAWL)
    assert got.measured.value == 0
    assert got.left


def test_the_coverage_row_counts_the_quick_reading():
    rows = [
        lk
        for _link, lk in families.link_rows(
            next(f for f in families.FAMILIES if f.name == "countering"),
            testkit.test_card("Negate"),
        )
    ]
    assert [(lk["state"], lk["input"]) for lk in rows] == [("sized", families.QUICK)]


@pytest.mark.parametrize("name", ["Remand", "Delay"])
def test_a_spell_that_returns_to_be_cast_again_is_a_delay_not_a_stop(name):
    """G310.2: Remand (to the hand) and Delay (exiled, suspended) take no quick
    reading, on every board: unsized with their own word."""
    for board in BOARDS.values():
        got = cn.spells_stopped(testkit.test_card(name), board)
        assert got.measured.value == got.inferred.value == 0
        assert (cn.RETURNS_LATER, "Counter") in got.left


def test_only_the_library_s_top_is_a_stop_that_returns():
    got = cn.spells_stopped(testkit.test_card("Memory Lapse"), LIMITED)
    assert got.measured.value > 0
    assert not got.left


def test_a_counter_of_instants_is_counted_by_its_inferred_part():
    """G310.3: Dispel's measured part is 0 by structure (no permanent spell is an
    instant); its sized inferred part counts the card, quick pass."""
    card = testkit.test_card("Dispel")
    (row,) = [
        lk
        for _link, lk in families.link_rows(
            next(f for f in families.FAMILIES if f.name == "countering"), card
        )
    ]
    assert row["state"] == "sized"
    assert row["input"] == families.QUICK
    assert row["value"] > 0
    assert vr.card_readout(card, BRAWL).coverage == "covered"


def test_the_inferred_part_of_a_quick_reading_is_never_better_than_quick():
    """The review's fault 1: Negate's inferred figure reads quick pass, the readout's
    mark `q`, never `inferred`."""
    for board in (LIMITED, BRAWL):
        r = vr.card_readout(testkit.test_card("Negate"), board)
        (fr,) = [f for f in r.families if f.family == "counterspells"]
        parts = {f.part: f for f in fr.figures}
        assert parts["inferred"].status == families.QUICK
        assert parts["measured"].status == families.QUICK
        assert vr.MARKS[parts["inferred"].status] == "q"
