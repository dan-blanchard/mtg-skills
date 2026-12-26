"""The numbers that were owed (ADR-0070's amendment "the last owed numbers"): a cost
every cast pays, creatures tapped for mana, a cut by one kind, a creature put into play
for one turn, a back face a craft already counts."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import ways
from mtg_utils.testkit import test_card

LIMITED = im.LIMITED


def _figure(name: str, family: str, part: str, board: im.Board = LIMITED) -> float:
    # two families are named "body": a card's tokens, and its own creature
    fams = [f for f in (*fm.FAMILIES, *fm.CARD_FAMILIES) if f.name == family]
    figures = [
        f for fam in fams for f in fm.figures_of(fam, test_card(name), board, None)
    ]
    return sum(f.value for f in figures if f.part.startswith(part) and f.value)


def _owed(name: str) -> list[str]:
    row = fm.card_row(test_card(name), LIMITED)
    return [a.owed for a in ac.classify(row) if a.owed]


@pytest.mark.parametrize(
    "name",
    [
        "Fear of Isolation",
        "Fear of Abduction",
        "Abhorrent Oculus",
        "Spirit Water Revival",
        "Sowing Mycospawn",
        "Crashing Wave",
        "Polliwallop",
        "Hellspur Brute",
        "Bartz and Boko",
        "Whip of Erebos",
        "Sneak Attack",
        "Terminal Velocity",
        "Nahiri, the Harbinger",
        "Garruk, Caller of Beasts",
        "Briarbridge Patrol",
        "Inverted Iceberg // Iceberg Titan",
        "Oteclan Landmark // Oteclan Levitator",
        "Visage of Dread // Dread Osseosaur",
        "Unstable Glyphbridge // Sandswirl Wanderglyph",
    ],
)
def test_nothing_is_owed(name):
    assert _owed(name) == []


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a six-mana 5/5 flyer (10.84) cast when a creature is there: by hand 10.0
        ("Fear of Abduction", 10.8, 11.9),  # the curve by size, 2026-12-24
        # a 5/5 flyer for three (16.58) once six cards lie in the graveyard
        ("Abhorrent Oculus", 4.0, 6.5),
    ],
)
def test_a_cost_every_cast_pays_makes_it_later(name, low, high):
    assert low < _figure(name, "body", "yours") < high


# invariant: a permanent to return is always there, so the body keeps its figure
def test_a_land_to_return_is_always_there():
    assert _figure("Fear of Isolation", "body", "yours") == pytest.approx(
        14.56, abs=0.1
    )  # the curve by size, 2026-12-24


# invariant: nothing here reads a card with none of these
def test_a_plain_creature_is_unmoved():
    assert ways.must_pay(test_card("Serra Angel")) is None
    assert _figure("Serra Angel", "body", "yours") == pytest.approx(
        13.8999,
        abs=1e-3,  # the curve by size, 2026-12-24
    )  # from the code


def test_seven_cards_only_where_the_water_is_bent():
    """Two cards on a cast that does not pay {6}, seven on one that does."""
    plain = _figure("Divination", "draw", "yours")
    assert plain * 1.05 < _figure("Spirit Water Revival", "draw", "yours") < plain * 2


def test_a_colourless_kicker_exiles_a_land_on_some_casts_alone():
    # by hand: .79 were it always kicked, x about .6 of the casts from turn 5 on
    # (less on turn 4)
    assert 0.35 < _figure("Sowing Mycospawn", "leave", "theirs: land") < 0.47


# invariant: the kind's reading, which the own casts leave alone
@pytest.mark.parametrize("name", ["Sowing Mycospawn", "Voidpouncer"])
def test_a_colourless_kicker_reads_its_own_count(name):
    # counted: of the casts of the {C} kickers on own turns 2, 4 and 6, the share
    # kicked was 0, .37 and .61
    shares = ways.paid_shares(test_card(name), im.LIMITED)
    assert (shares[2], shares[4], shares[6]) == pytest.approx(
        (0.0, 0.37, 0.61), abs=0.005
    )


def test_a_colourless_kicker_off_limited_reads_that_boards_lands():
    # invariant: the count is limited's own timing, never Brawl's
    shares = ways.paid_shares(test_card("Sowing Mycospawn"), im.BOARDS["brawl"])
    assert shares[10] > 0.9


def test_a_cut_by_one_kind_reads_that_kind():
    cut = ways.card_cuts(test_card("Hellspur Brute"))[0]
    assert cut.count.startswith("Subtype:Assassin")
    held = dict(ways.count_spread(cut.count, LIMITED, 5, test_card("Hellspur Brute")))
    assert sum(held.values()) == pytest.approx(1)
    assert 0 < held[1] < 0.6
    assert ways.count_spread(cut.count, LIMITED, 1, {"cmc": 5}) == ((0, 1.0),)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    # a turn of an average graveyard creature is worth about four points, and one attack
    # by haste is half of it
    [("Sneak Attack", 1.0, 1.6), ("Terminal Velocity", 0.95, 1.5)],
)
def test_a_creature_for_one_turn_is_worth_one_attack(name, low, high):
    got = _figure(name, "enters", "yours, the arriv")
    assert low < got < high


def test_a_condition_nobody_counts_is_the_games_to_teach():
    row = fm.card_row(test_card("Briarbridge Patrol"), LIMITED)
    assert any(a.kinds for a in ac.classify(row))


@pytest.mark.parametrize("board", [LIMITED, im.BRAWL])
def test_emerge_is_the_way_beside_the_plain_card(board):
    """Emerge (CR 702.119a) with a creature of mana value 2 given: Elder Deep-Fiend's
    {5}{U}{U} less 2 asks five mana where the eight is printed."""
    card = test_card("Elder Deep-Fiend")
    given = ways.given_ways(card, board)
    assert given is not None
    assert (given.price.cut, given.price.beside) == (3, True)
    # the registry keeps the plain card: one way, and nothing paid there
    assert len(ways.card_ways(card, board)) == 1
    assert fm.price_paid(card, board) is None
    plain = bp.presence(card, board).value
    five = bp.presence({**card, "cmc": 5, "mana_cost": "{5}"}, board).value
    never, give = vr.way_readouts(card, board)
    read = {
        r.way: sum(
            f.value
            for one in r.families
            if one.family == "creature body"
            for f in one.figures
        )
        for r in (never, give)
    }
    assert read[never.way] == pytest.approx(plain)
    # about a five-drop's figure, and far above the eight-drop's
    assert plain + 1 < read[give.way] < five * 1.05
    assert give.gives is not None
    assert _owed("Elder Deep-Fiend") == []
