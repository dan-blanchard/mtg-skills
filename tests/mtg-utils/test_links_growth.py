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
        (
            "Celestial Unicorn",
            0.369,
            0.359,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
        (
            "Pyre Hound",
            0.720,
            0.690,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
        # at least four mana spent on the noncreature spell: a third of them (.32 to .37
        # by turn, own_cast_rates.json), not the flat .7: .344 counters, .298 on Brawl
        (
            "Blazing Bomb",
            0.568,
            0.492,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
        # its own forage each combat: .80 of them (the first turn three cards or a Food
        # are there, then three in ten), and .1 a turn beside: .97 (worked) x .95
        (
            "Corpseberry Cultivator",
            1.405,
            1.084,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
        (
            "Erudite Wizard",
            0.341,
            0.334,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
        (
            "Cloudfin Raptor",
            2.852,
            2.576,
            "B4.6",
        ),  # the step on the same creature, 2026-12-25
        (
            "Textbook Tabulator",
            2.010,
            1.943,
            "B4.6",
        ),  # the step on the same creature, 2026-12-25
        ("Chasm Skulker", 2.711, 2.649, "B4.5"),
        (
            "Monk of the Open Hand",
            0.749,
            0.650,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
        # counted: an own turn with an artifact in its own sets (worked: .668)
        (
            "Ingenious Smith",
            1.0764,
            1.0216,
            "B4.5",
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_growth_reads_its_hand_figure(name, limited, brawl, row) -> None:
    for board, hand in ((LIMITED, limited), (BRAWL, brawl)):
        part = _own(name, board)
        assert part.value == pytest.approx(hand, rel=0.02)
        assert part.status == "quick pass"
        assert (row, "quick pass") in part.inputs


@pytest.mark.parametrize(
    "name",
    [
        "Goblin Boarders",  # a 3/2, raided
        "Cruel Administrator",  # a 5/4, raided
        "Dockworker Drone",  # a 1/1 that enters with one
    ],
)
def test_a_counter_adds_something_at_every_size(name) -> None:
    part = _own(name)
    # one counter for good at two arrivals of three: 2.2 at most on a small body
    assert 0.8 < part.value < 2.3
    assert not part.word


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
    assert both.value == pytest.approx(
        2.66, rel=0.02
    )  # the step on the same creature, 2026-12-25
    assert both.value >= _own("Chandra's Emberling").value


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "row", "after", "narrowed", "limited"),
    [
        ("Ishai, Ojutai Dragonspeaker", "theirs:all", False, False, 3.84),
        (
            "Brineborn Cutthroat",
            "cast:all",
            True,
            False,
            0.45,
        ),  # the step on the same creature, 2026-12-25
        (
            "Hero of Iroas",
            "aimed:yours",
            False,
            False,
            0.232,
        ),  # the step on the same creature, 2026-12-25
        # .674 multicoloured spells in the sets that ask (SOS), .263 over every set
        (
            "Mage Tower Referee",
            "cast:multicoloured",
            False,
            False,
            1.043,
        ),  # the step on the same creature, 2026-12-25
        (
            "K'rrik, Son of Yawgmoth",
            "cast:all",
            False,
            False,
            0.247,
        ),  # the step on the same creature, 2026-12-25
        (
            "Quandrix Pledgemage",
            "cast:instant_sorcery",
            False,
            False,
            0.91,
        ),  # the step on the same creature, 2026-12-25
        (
            "Surly Badgersaur",
            "discarded",
            False,
            True,
            0.073,
        ),  # the step on the same creature, 2026-12-25
        (
            "Ivora, Insatiable Heir",
            "discarded",
            False,
            False,
            0.185,
        ),  # the step on the same creature, 2026-12-25
        (
            "Arius, Flyby Trawler",
            "discarded",
            False,
            False,
            0.241,
        ),  # the step on the same creature, 2026-12-25
        # .16 of their discards while he is out, and the two his own kicker takes (.84 a
        # copy seen: "cards lost"), a counter each: .98 counters by hand
        (
            "Tourach, Dread Cantor",
            "their_discarded",
            False,
            False,
            2.16,  # the step on the same creature, 2026-12-25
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


def test_a_card_that_gives_the_cast_feeds_its_own_trigger() -> None:
    """Rocco exiles a card for each player at each of your end steps, to be played: 2.3
    end steps x 2 cards x .75 played x .75 with Rocco still out = 2.6 counters, about 4.4
    points. LOW: only the spells of your own card are read, not lands and not theirs."""
    assert 1.2 < bi.boosted(CARDS["Rocco, Street Chef"], LIMITED).yours < 4.6


@pytest.mark.parametrize(
    ("name", "colours", "own", "limited", "brawl"),
    [
        (
            "Mold Adder",
            2,
            False,
            2.225,
            1.989,
        ),  # the step on the same creature, 2026-12-25
        (
            "Witchstalker",
            2,
            True,
            0.0770,
            0.0752,
        ),  # the step on the same creature, 2026-12-25
        (
            "Titania's Chosen",
            1,
            False,
            1.432,
            1.361,
        ),  # the step on the same creature, 2026-12-25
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
    "name", ["Forgotten Ancient", "Taurean Mauler", "Sunscorch Regent"]
)
def test_growth_has_no_ceiling(name) -> None:
    """A counter at each spell a player casts: each is worth its own two points on the
    body as it then stands, past size 6 a little less (1.2 to 2.2 by the file)."""
    part = _own(name)
    assert 1.2 < part.value / part.events < 2.2


def test_a_narrower_event_than_its_row_is_marked_high() -> None:
    assert bi.NARROWED_HIGH in _own("T'Challa, the Black Panther").marks
    assert bi.NARROWED_HIGH not in _own("Erudite Wizard").marks
