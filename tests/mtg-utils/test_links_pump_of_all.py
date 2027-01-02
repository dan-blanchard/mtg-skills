"""A spell that pumps every creature of yours for the turn (ADR-0070's amendment "your own
creature in a fight, and a pump of all your creatures"): real cards through the registry's
entry, each inside a range around the figure worked by hand from the counted rows
(``data/trick_inputs.json``, ``ALL|...``), a copy seen on limited."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.card_reads import part_of
from mtg_utils._analysis.links import choices as ch
from mtg_utils._analysis.links import families as f
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links

KILLED = "theirs, killed by a trick"
KEPT = "yours, kept by a trick"
DAMAGE = "theirs, a trick's damage"
LIFE = "yours, a trick's lifelink"


def _figures(card: dict, board: im.Board = im.LIMITED) -> dict[str, f.Figure]:
    return {
        one.part: one for one in f.figures_of(f.by_name("boost"), card, board, None)
    }


def _events(card: dict, board: im.Board = im.LIMITED) -> tuple[float, float, float]:
    got = _figures(card, board)
    return got[KILLED].value, got[KEPT].value, got[DAMAGE].value


def _near(value: float, by_hand: float) -> bool:
    return abs(value - by_hand) <= 0.03 * abs(by_hand) + 0.001


@pytest.mark.parametrize(
    ("name", "by_hand", "status"),
    [
        # instants: .207 removed and 1.672 life points, once a cast; kept by the
        # toughness given: none -.127, one +.043, two +.230 (one card's)
        ("Claws Out", (0.207, 0.230, 1.672), "quick pass"),
        ("Heroic Charge", (0.207, 0.043, 1.672), "stated"),
        ("Gnawing Crescendo", (0.207, -0.127, 1.672), "stated"),
        # sorceries: .132 and 1.740; one toughness -.064 (one card's), two or more +.054
        ("Rush of Battle", (0.132, -0.064, 1.740), "quick pass"),
        ("Overrun", (0.132, 0.054, 1.740), "stated"),
        # "attacking creatures get": a row of its own
        ("Trumpet Blast", (0.166, -0.137, 1.405), "quick pass"),
        # five power or more: the row counted on +10
        ("Preposterous Proportions", (0.142, 0.146, 2.044), "quick pass"),
        # one power: the common row of its speed
        ("Hire a Crew", (0.207, -0.127, 1.672), "quick pass"),
        # infect: no life is lost (CR 702.90b), the creatures as the row
        ("Triumph of the Hordes", (0.132, -0.064, 0.0), "quick pass"),
    ],
)
def test_a_pump_of_all_reads_the_count_of_such_spells(name, by_hand, status):
    got = _events(testkit.test_card(name))
    assert all(_near(v, h) for v, h in zip(got, by_hand, strict=True)), got
    assert _figures(testkit.test_card(name))[KILLED].status == status


def test_the_creatures_of_a_player_you_choose_are_read_as_yours_and_marked():
    """How to Start a Riot, "creatures target player controls get +2/+0": the row of the
    instants that name your creatures, which its own count left out: a quick pass. Its
    menace for one of them adds .183 (evasion's .846 less a plain +2/+0's .662)."""
    card = testkit.test_card("How to Start a Riot")
    got = _events(card)
    by_hand = (0.207, -0.127, 1.855)
    assert all(_near(v, h) for v, h in zip(got, by_hand, strict=True)), got
    assert {one.status for one in _figures(card).values() if one.value} == {qp.QUICK}
    parts = tr.tricks(card, im.LIMITED).parts
    assert any((tr.ALL_AIMED_ROW, qp.QUICK) in p.inputs for p in parts)
    # a pump that names your own keeps its row's status
    named = testkit.test_card("Gnawing Crescendo")
    assert not any(lk.of_a_chosen_player for lk in card_boost_links(named))


def test_a_mode_that_pumps_all_reads_the_row_whole():
    """Jeskai Charm's third option, +1/+1 and lifelink: the instants' row whole, for that
    option and for the card, whose other modes pump nothing; the life of each creature
    that attacks together with others on the turns it is cast, 1.67 of them:
    .579 casts x .7 x (2.22 + 1) x 1.67."""
    card = testkit.test_card("Jeskai Charm")
    third = part_of(card, ch.card_options(card)[2])
    assert all(
        _near(v, h) for v, h in zip(_events(third), (0.207, 0.043, 1.672), strict=True)
    )
    assert _near(_figures(third)[LIFE].value, 1.305 * 1.67)
    assert _near(_events(card)[0], 0.207)
    parts = tr.tricks(third, im.LIMITED).parts
    assert any((tr.ALL_LIFE_ROW, qp.QUICK) in p.inputs for p in parts)


@pytest.mark.parametrize("name", ["Claws Out", "Overrun", "Trumpet Blast"])
def test_what_it_reaches_multiplies_nothing(name):
    """Its attackers are in the row: a board with ten times the creatures reads the same
    figure. A reach put back beside the row fails here."""
    card = testkit.test_card(name)
    wide = replace(im.LIMITED, your_creatures=10 * im.LIMITED.your_creatures)
    assert _events(card, wide) == pytest.approx(_events(card))


def test_a_kicked_keyword_of_all_adds_nothing_to_the_row():
    card = testkit.test_card("Heroic Charge")
    (rider,) = [lk for lk in card_boost_links(card) if lk.conditional]
    got = tr.link_trick(rider, card, im.LIMITED)
    assert (got.row, got.word) == ("", tr.RIDER_POOLED)
    # a kicked raise is no keyword: its own word, never the pump's row again
    card = testkit.test_card("Bold Defense")
    (rider,) = [lk for lk in card_boost_links(card) if lk.conditional]
    assert tr.link_trick(rider, card, im.LIMITED).word == tr.CONDITIONAL


def test_a_protective_keyword_beside_it_keeps_no_creature_here():
    """Make a Stand (+1/+0 and indestructible): the creatures kept are the protection
    number's, so the row's loss of a pump with no toughness is not read either."""
    kills, kept, _damage = _events(testkit.test_card("Make a Stand"))
    assert _near(kills, 0.207)
    assert kept == 0


# invariant: these three are read as they were (a pump of one creature type is not, now):
# the test fails when a pump of fewer than all your creatures, or of everyone's, is let
# into the rows of a pump of all
@pytest.mark.parametrize(
    ("name", "by_hand"),
    [
        ("Magnify", (0.0, 0.0, 0.0)),  # all creatures, theirs too: its word
        # non-Human creatures, one mode of two at its full number: .73 of one creature's row
        ("Return of the Wildspeaker", (0.067, 0.161, 0.478)),
        # toughness alone keeps, and deals nothing (CR 510.1a)
        ("Shield Wall", (0.0, 0.2235, 0.0)),
    ],
)
def test_a_pump_of_fewer_keeps_its_reading(name, by_hand):
    card = testkit.test_card(name)
    assert all(_near(v, h) for v, h in zip(_events(card), by_hand, strict=True))
    rows = {p.row for p in tr.tricks(card, im.LIMITED).parts}
    assert not any(row.startswith("ALL|") for row in rows)


def test_one_creature_and_each_other_one_are_every_creature_of_yours():
    """Phalanx Tactics, +2/+1 for one and +1/+1 for each other: the row of a pump of all,
    the first one's extra power left out. The logs have .195 +- .029 killed a copy; one
    creature's row alone says .044."""
    card = testkit.test_card("Phalanx Tactics")
    kills, kept, damage = _events(card)
    assert 0.166 < kills < 0.224
    assert _near(kills, 0.2073)
    assert _near(kept, 0.0432)  # by the +1 toughness both have
    assert _near(damage, 1.6718)
    assert {p.row for p in tr.tricks(card, im.LIMITED).parts} == {"ALL|instant"}


def test_brawl_reads_the_same_rows_at_its_own_casts():
    # Overrun at five mana: .67 of limited's casts of a copy seen
    got = _events(testkit.test_card("Overrun"), im.BRAWL)
    assert all(_near(v, h) for v, h in zip(got, (0.088, 0.0366, 1.165), strict=True))


def test_two_counts_agree_on_every_row():
    rows = {k: v for k, v in tr.trick_inputs()["rows"].items() if k.startswith("ALL|")}
    assert len(rows) == 4
    for row in rows.values():
        for part, again in row.get("recount_a_seen_copy", {}).items():
            assert row[part] == pytest.approx(again, abs=0.002)
