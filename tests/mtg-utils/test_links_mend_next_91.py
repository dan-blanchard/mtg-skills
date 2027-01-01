"""Slice mend-next-91: round 3's one round of mends (ADR-0070's amendment of the same
name). Each range stands round a figure worked by hand on the counted board, from the
card's text, its own log and the board's rows."""

from __future__ import annotations

from mtg_utils import testkit
from mtg_utils._analysis.links import own_counts
from mtg_utils._analysis.links.impact import BOARDS, printed_value
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]


def _figure(name: str, family: str, part: str = "yours", board=COUNTED) -> float:
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


def test_a_sweep_of_one_mana_value_picks_the_value_that_catches_most():
    # Punishment, {X}{B}{G}: one value from 0 to what is left of the turn's mana
    name = testkit.test_card("Crime // Punishment")["name"]
    assert 0.62 <= _figure(name, "removal", "theirs") <= 0.82
    assert 0.15 <= _figure(name, "removal") <= 0.24
    assert 1.45 <= _figure(name, "removal", "theirs", BOARDS["commander"]) <= 2.0


def test_the_counter_put_first_is_in_the_power_the_life_reads():
    # .564 uses, each at the printed 1 and the counter put first: 2 of life at a player
    name = testkit.test_card("Rust Harvester")["name"]
    assert 1.1 <= _figure(name, "life", "aimed") <= 1.5


def test_what_a_wearer_does_waits_for_the_card_and_its_equip():
    name = testkit.test_card("Avacyn's Collar")["name"]
    assert 0.37 <= _figure(name, "tokens") <= 0.45
    assert 2.4 <= _figure(name, "creature tokens' bodies") <= 3.0


def test_a_size_counting_artifacts_and_creatures_counts_both():
    # beside your creatures, the Smithy itself and .4 of an artifact that is no creature
    name = testkit.test_card("Thousand Moons Smithy // Barracks of the Thousand")[
        "name"
    ]
    assert 11.0 <= _figure(name, "creature tokens' bodies") <= 14.5
    turned = _figure(name, "creature tokens' bodies", "turned over: yours")
    assert 7.0 <= turned <= 9.5


def test_a_search_for_each_creature_exiled_follows_both_ways_of_the_cast():
    # the removal's own figure, 1.97, and one search for each
    name = testkit.test_card("Winds of Abandon")["name"]
    found = _figure(name, "effect events", "SearchLibrary/theirs: theirs")
    assert 1.7 <= found <= 2.2


# invariant: each half's own cost was read before this slice; the order asked again
def test_the_x_of_an_adventure_is_not_in_its_creature():
    card = testkit.test_card("Elusive Otter // Grove's Bounty")
    assert printed_value(card) == 1.0
    bounty = card["card_faces"][1]
    assert printed_value({"cmc": 1, "mana_cost": bounty["mana_cost"]}) == 4.0


def test_an_omen_is_counted_where_every_cast_is_the_one_copys():
    # .290 casts of Exude Toxin a copy (one-copy games) x 2.6 of theirs at X = 4
    name = testkit.test_card("Scavenger Regent // Exude Toxin")["name"]
    assert 0.70 <= _figure(name, "removal", "theirs") <= 0.81
    # Roost Seek is .57 of the casts, where games with one sighting said .49
    own = own_counts.of(testkit.test_card("Sagu Wildling // Roost Seek"))
    assert 0.53 <= sum(own.half) / sum(own.casts) <= 0.60
    assert 0.15 <= own.half_followed <= 0.21


def _words(name: str, family: str, part: str = "yours", board=COUNTED) -> str:
    return " | ".join(
        word
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
        for word in one.words
    )


def test_a_sweep_of_one_of_two_modes_takes_the_modes_share_of_your_own():
    # 1.59 of our reading x .32, what sweeps that are one of two modes took
    name = testkit.test_card("Orcus, Prince of Undeath")["name"]
    assert 0.44 <= _figure(name, "removal") <= 0.58
    assert "HIGH" in _words(name, "removal")
    office = testkit.test_card("Restricted Office // Lecture Hall")["name"]
    assert "HIGH (CR 603.6a)" in _words(office, "removal")


def _all_words(name: str) -> str:
    read = card_readout(testkit.test_card(name), COUNTED)
    said = [w for one in read.families for g in one.figures for w in g.words]
    return " | ".join([*said, *(w for one in read.families for w in one.left)])


def test_a_figure_that_errs_one_way_says_which():
    # the literals the snapshot is built from
    for card in (
        testkit.test_card("White Orchid Phantom"),
        testkit.test_card("Krenko's Buzzcrusher"),
        testkit.test_card("Desperate Measures"),
        testkit.test_card("Rydia, Summoner of Mist"),
        testkit.test_card("Ureni, the Song Unending"),
        testkit.test_card("Rover Blades"),
        testkit.test_card("Sanguine Savior"),
        testkit.test_card("Sorin, Solemn Visitor"),
        testkit.test_card("Ajani Steadfast"),
    ):
        assert card
    for name, said in (
        ("Avacyn's Collar", "HIGH (CR 700.4)"),
        ("Ureni, the Song Unending", "HIGH (CR 601.2d)"),
        ("White Orchid Phantom", "LOW (CR 205.4a)"),
        ("Krenko's Buzzcrusher", "LOW (CR 205.4a)"),
        ("Desperate Measures", "LOW (CR 704.5f)"),
        ("Rydia, Summoner of Mist", "LOW: an average creature stands for the one"),
        ("Rust Harvester", "LOW (CR 122.1a)"),
    ):
        assert said in _all_words(testkit.test_card(name)["name"]), name


def test_a_boost_of_a_crewed_equipment_says_why_it_shows_no_figure():
    name = testkit.test_card("Rover Blades")["name"]
    assert "not counted: crewed it comes off its creature" in _all_words(name)
    # why a figure is none, and no other word of a figure at 0
    assert "INFO: the boosting abilities' mana" not in _all_words(name)


def test_a_way_to_cast_a_card_is_no_option_of_a_choice():
    for name in ("Sanguine Savior", "Sorin, Solemn Visitor", "Ajani Steadfast"):
        assert "options of a choice" not in _all_words(testkit.test_card(name)["name"])


# invariant: the figure stood right; the last look asked for a test that holds it
def test_the_life_of_one_mode_is_not_cut_by_the_other_modes_target():
    # "you gain 4 life" at its full number, an enchantment destroyed beside it
    name = testkit.test_card("Light of Hope")["name"]
    assert 2.7 <= _figure(name, "life") <= 3.2
