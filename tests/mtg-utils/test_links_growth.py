"""What grows (batch B4b, rows B4.5 and B4.6): a repeating trigger's counters on the
card's own body at the average deck's count of its event. Hand figures:
``impact/growth/planner/hand.py`` (and ``hand_kinds.py``) beside the measurement,
worked before the code."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.mill import card_mill_links
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils.testkit import test_card

RATES_SHA256 = "36aa3a14122896d2a6853aa5a2e003dd8413d25f14fcf40ff783122a6264801d"

CARDS = {
    one["name"]: one
    for one in (
        test_card("Celestial Unicorn"),
        test_card("Pyre Hound"),
        test_card("Blazing Bomb"),
        test_card("Corpseberry Cultivator"),
        test_card("Erudite Wizard"),
        test_card("Cloudfin Raptor"),
        test_card("Textbook Tabulator"),
        test_card("Goblin Boarders"),
        test_card("Cruel Administrator"),
        test_card("Dockworker Drone"),
        test_card("Valley Mightcaller"),
        test_card("Monk of the Open Hand"),
        test_card("Ingenious Smith"),
        test_card("Chasm Skulker"),
        test_card("Lieutenant Commander Data"),
        test_card("Chandra's Emberling"),
        test_card("Taurean Mauler"),
        test_card("Sunscorch Regent"),
        test_card("Ishai, Ojutai Dragonspeaker"),
        test_card("Forgotten Ancient"),
        test_card("Vision, Synthezoid Avenger"),
        test_card("Riku of Many Paths"),
        test_card("Brineborn Cutthroat"),
        test_card("Hero of Iroas"),
        test_card("Neerdiv, Devious Diver"),
        test_card("Thieving Aven"),
        test_card("Mage Tower Referee"),
        test_card("K'rrik, Son of Yawgmoth"),
        test_card("Quandrix Pledgemage"),
        test_card("Surly Badgersaur"),
        test_card("Ivora, Insatiable Heir"),
        test_card("Arius, Flyby Trawler"),
        test_card("Tourach, Dread Cantor"),
        test_card("Kavu Predator"),
        test_card("T'Challa, the Black Panther"),
        test_card("Zimone, Infinite Analyst"),
        test_card("Fire Lord Zuko"),
        test_card("Vine Gecko"),
        test_card("Hallar, the Firefletcher"),
        test_card("Rocco, Street Chef"),
        test_card("Mold Adder"),
        test_card("Witchstalker"),
        test_card("Titania's Chosen"),
    )
}


def _own(name: str, board=LIMITED) -> bi.Part:
    """The first part the card's own counters give."""
    links = card_boost_links(CARDS[name])
    return next(
        bi.link_boosted(x, CARDS[name], board)
        for x in links
        if x.who == "self" and x.held == "counter"
    )


def test_the_event_counts_are_the_pinned_file() -> None:
    path = files("mtg_utils").joinpath("data/event_rates.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == RATES_SHA256


@pytest.mark.parametrize(
    ("name", "limited", "brawl", "row"),
    [
        # life gained as often as in the sets that ask: .262 of them, .193 before
        ("Celestial Unicorn", 0.178, 0.180, "B4.5"),
        ("Pyre Hound", 0.470, 0.480, "B4.5"),
        # at least four mana spent on the noncreature spell: a third of them (.32 to .37
        # by turn, own_cast_rates.json), not the flat .7: .344 counters, .298 on Brawl
        ("Blazing Bomb", 0.339, 0.284, "B4.5"),
        # its own forage each combat: .72 of them (the first turn three cards are there,
        # then three in ten), and .1 a turn beside: .867 (worked) x .95 counters
        ("Corpseberry Cultivator", 0.877, 0.767, "B4.5"),
        ("Erudite Wizard", 0.161, 0.164, "B4.5"),
        ("Cloudfin Raptor", 2.294, 2.017, "B4.6"),
        ("Textbook Tabulator", 3.143, 2.981, "B4.6"),
        ("Chasm Skulker", 2.711, 2.649, "B4.5"),
        ("Monk of the Open Hand", 0.559, 0.468, "B4.5"),
        # counted: an own turn with an artifact in its own sets (worked: .668)
        ("Ingenious Smith", 0.9469, 0.8841, "B4.5"),
    ],
)
def test_growth_reads_its_hand_figure(name, limited, brawl, row) -> None:
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        part = _own(name, board)
        assert part.value == pytest.approx(hand, rel=0.02)
        assert part.status == "quick pass"
        assert (row, "quick pass") in part.inputs


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # 3/2 to 4/3: both in the middle band, raided or not
        ("Goblin Boarders", bi.NO_CROSSING),
        # a 5/4 is in the top band already
        ("Cruel Administrator", bi.TOP_BAND),
        # 1/1 entering as a 2/2: one placement, never repeated
        ("Dockworker Drone", bi.NO_CROSSING),
    ],
)
def test_a_zero_whatever_its_condition(name, word) -> None:
    part = _own(name)
    assert (part.value, part.word) == (0, word)


def test_a_creature_type_watched_reads_the_stated_event_rate() -> None:
    # road-boost-conditions, row R1.3: no file counts the event; Board.event_rate
    part = _own("Valley Mightcaller")
    assert (
        1.63 < part.value < 2.18
    )  # from the code (1.397)  ; own set's artifacts (worked: Ingenious Smith, Simulacrum)


@pytest.mark.parametrize(
    ("name", "row", "once"),
    [
        ("Celestial Unicorn", "gained", False),
        ("Erudite Wizard", "second_draw", False),
        ("Pyre Hound", "cast:instant_sorcery", False),
        ("Monk of the Open Hand", "second_spell", False),
        ("Ingenious Smith", "enters_artifact", True),
        ("Corpseberry Cultivator", "playerperformedaction, beside its own", False),
    ],
)
def test_the_row_that_counts_the_event(name, row, once) -> None:
    link = next(x for x in card_boost_links(CARDS[name]) if x.held == "counter")
    assert (link.event_row, link.event_once) == (row, once)


# invariant: what stays unread, or takes no event count, is so on the base too
@pytest.mark.parametrize(
    ("links_of", "card"),
    [
        (card_effect_event_links, test_card("Ahn-Crop Crasher")),
        (card_mill_links, test_card("Altar of the Brood")),
        (card_tap_links, test_card("Aetherstorm Roc")),
    ],
)
def test_a_trigger_read_by_another_family_takes_no_event_count(links_of, card) -> None:
    """Their link classes share the boosts' walk and carry no event field."""
    assert links_of(card)


def _cast_link(name: str):
    return next(
        x
        for x in card_boost_links(CARDS[name])
        if x.held == "counter" and x.delivery.endswith(("cast_spell", "orcopy"))
    )


def test_a_counter_on_any_players_cast_reads_both_sides() -> None:
    both = _own("Lieutenant Commander Data")
    assert both.value == pytest.approx(4.30, rel=0.02)
    assert both.value >= _own("Chandra's Emberling").value


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "row", "after", "narrowed", "limited"),
    [
        ("Ishai, Ojutai Dragonspeaker", "theirs:all", False, False, 3.84),
        ("Brineborn Cutthroat", "cast:all", True, False, 0.95),
        ("Hero of Iroas", "aimed:yours", False, False, 0.578),
        # .674 multicoloured spells in the sets that ask (SOS), .263 over every set
        ("Mage Tower Referee", "cast:multicoloured", False, False, 1.844),
        ("K'rrik, Son of Yawgmoth", "cast:all", False, False, 0.663),
        ("Quandrix Pledgemage", "cast:instant_sorcery", False, False, 2.06),
        ("Surly Badgersaur", "discarded", False, True, 0.20),
        ("Ivora, Insatiable Heir", "discarded", False, False, 0.048),
        ("Arius, Flyby Trawler", "discarded", False, False, 0.056),
        # .16 of their discards while he is out, and the two his own kicker takes (.84 a
        # copy seen: "cards lost"), a counter each: .98 counters by hand
        (
            "Tourach, Dread Cantor",
            "their_discarded",
            False,
            False,
            3.44,
        ),  # from the code
    ],
)
def test_the_event_the_card_names(name, row, after, narrowed, limited) -> None:
    link = next(x for x in card_boost_links(CARDS[name]) if x.event_row == row)
    assert (link.event_after, link.event_narrowed) == (after, narrowed)
    assert bi.link_boosted(link, CARDS[name], LIMITED).value == pytest.approx(
        limited, rel=0.06
    )


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Zimone, Infinite Analyst", bi.UNCOUNTED_CAST),
        ("Fire Lord Zuko", bi.UNCOUNTED_CAST),
        ("Vine Gecko", bi.KICKED_CAST),
        ("Hallar, the Firefletcher", bi.KICKED_CAST),
    ],
)
def test_a_cast_no_file_counts_is_unsized(name, word) -> None:
    for link in card_boost_links(CARDS[name]):
        if link.held == "counter":
            part = bi.link_boosted(link, CARDS[name], LIMITED)
            assert (part.value, part.word) == (0, word)


# invariant: held while phase's record had the "if" on the instruction; the rule that
# puts it on the trigger must not lose it
def test_a_boost_that_asks_for_a_kicked_spell_is_no_boost_for_every_cast() -> None:
    """Bloodstone Goblin, "if that spell was kicked": asked of the trigger's own
    condition as of its instruction's."""
    goblin = test_card("Bloodstone Goblin")
    assert {link.event_row for link in card_boost_links(goblin)} == {"kicked"}
    assert bi.boosted(goblin, LIMITED).yours == 0


def test_a_card_that_gives_the_cast_keeps_its_figure() -> None:
    # invariant: Rocco exiles the cards it lets you cast
    assert bi.boosted(CARDS["Rocco, Street Chef"], LIMITED).yours == pytest.approx(
        0.2914,
        rel=0.01,  # own set's artifacts (worked: Ingenious Smith, Simulacrum)
    )


@pytest.mark.parametrize(
    ("name", "colours", "own", "limited", "brawl"),
    [
        ("Mold Adder", 2, False, 2.284, 1.989),
        ("Witchstalker", 2, True, 0.210, 0.204),
        ("Titania's Chosen", 1, False, 1.370, 1.361),
    ],
)
def test_a_named_colour_reads_its_counted_share(
    name, colours, own, limited, brawl
) -> None:
    link = _cast_link(name)
    assert (link.event_colours, link.event_own) == (colours, own)
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        part = bi.link_boosted(link, CARDS[name], board)
        assert part.value == pytest.approx(hand, rel=0.01)


@pytest.mark.parametrize("name", ["Vision, Synthezoid Avenger", "Riku of Many Paths"])
def test_a_condition_or_a_modal_spell_takes_no_cast_row(name) -> None:
    # invariant: neither is counted by a row of the cast file
    assert _cast_link(name).event_row == ""


def test_an_opponents_life_gain_takes_no_row_of_yours() -> None:
    # invariant: the life row counts your gains alone; an opponent's are the same count,
    # the turns' two halves swapped
    link = next(x for x in card_boost_links(CARDS["Kavu Predator"]) if x.count_per)
    assert link.event_row == "their_gained"


@pytest.mark.parametrize(
    ("name", "limited"),
    [
        ("Forgotten Ancient", 4.34),
        ("Taurean Mauler", 5.33),
        ("Sunscorch Regent", 2.393),
    ],  # from the code
)
def test_growth_stops_at_what_the_body_can_gain(name, limited) -> None:
    assert _own(name).value == pytest.approx(limited, rel=0.01)


def test_a_narrower_event_than_its_row_is_marked_high() -> None:
    assert bi.NARROWED_HIGH in _own("T'Challa, the Black Panther").marks
    assert bi.NARROWED_HIGH not in _own("Erudite Wizard").marks
