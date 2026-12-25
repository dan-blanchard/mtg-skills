"""The creature on the back face (``links.back_face``; quick-pass rows BB.1 to BB.7):
real cards through the registry's own entry, in ranges around figures worked by hand
before the code (``impact/back-faces/hand.py``)."""

from __future__ import annotations

import ast
import hashlib
from importlib.resources import files
from pathlib import Path

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import faces, families
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, printed_value
from mtg_utils.testkit import test_card

DIGEST = "a340a210605e358f999633f8f1e220745ea0bf767f3c218d585981d306b0ede7"

KINDS = [
    ("Blightreaper Thallid", bf.PAID),
    ("Kruin Outlaw", bf.NIGHT),
    ("Archangel Avacyn", bf.OWN),
    ("Invasion of Mercadia", bf.SIEGE),
    ("The Legend of Roku", bf.CHAPTER),
]


def _body(name, board=LIMITED):
    (figure, *_rest) = families._presence_read(test_card(name), board, None)
    return figure


def test_the_data_file_is_the_scripts_byte_for_byte():
    data = files("mtg_utils").joinpath("data", "back_faces.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST


@pytest.mark.parametrize(("name", "kind"), KINDS)
def test_each_card_reads_its_own_kind_of_turning(name, kind):
    how = bf.turning(test_card(name))
    assert how is not None
    assert how.kind == kind


@pytest.mark.parametrize(
    ("name", "board", "low", "high"),
    [
        # each at the card's own counted share of its kind's turning (hand_backs.py):
        # the turns turned over, own beside pooled, are in the right-hand words
        ("Blightreaper Thallid", LIMITED, 13.51, 13.6),  # .456 for .299 a turn on
        ("Blightreaper Thallid", BRAWL, 11.91, 12.0),
        ("Invasion of Mercadia", LIMITED, 6.85, 7.0),  # 1.12 for 1.06 turns
        ("Invasion of Mercadia", BRAWL, 7.3, 7.45),  # .88 for .82
        ("The Legend of Roku", LIMITED, 4.1, 4.5),  # .72 for .76
        ("Aetherblade Agent", LIMITED, 12.1, 12.3),  # .234 for .299 a turn on
        ("Aetherblade Agent", BRAWL, 10.75, 10.95),
        # a night card and a card with its own trigger, close enough that a curve
        # moved one turn on leaves the range
        ("Hinterland Logger", LIMITED, 11.18, 11.29),  # .57 for .64
        ("Hinterland Logger", BRAWL, 9.87, 9.97),  # .54 for .60
        ("Voldaren Pariah", LIMITED, 13.2, 13.36),  # .65 for .29
        ("Voldaren Pariah", BRAWL, 9.54, 9.67),  # .61 for .30
    ],
)
def test_the_figure_stands_beside_the_one_worked_by_hand(name, board, low, high):
    got = _body(name, board)
    assert low < got.value < high
    assert got.status == "quick pass"


def test_two_faces_are_one_permanent():
    # Blightreaper Thallid is a 2/2 with a 3/3 behind it for {3}{G/P}: above its front
    # alone, below the 3/3 cast in its place (Kyren Flamewright's size at two mana)
    card = test_card("Blightreaper Thallid")
    front, whole = bp.presence(card, LIMITED).value, _body("Blightreaper Thallid").value
    back = sum(
        weight * bf._points(bf.back_body(card), LIMITED, turn)
        for _cast, profile in bp.profiles(card, LIMITED)
        for turn, weight in profile
    )
    assert front < whole < back


def test_the_counted_shares_hold_the_copies_that_turned_at_once():
    kinds = bf.back_faces_input()["kinds"]
    assert 0.29 < kinds["paid"]["share"][1] < 0.32
    assert 0.11 < kinds["siege"]["share"][0] < 0.14


def test_a_cards_own_counted_share_comes_before_its_kinds():
    # "if this is the fourth time this ability has resolved this turn, transform": own
    # copies .05, .07 and .10 turned over one, two and three turns on, .16 to .33 of all
    # the cards that turn by a trigger of their own
    how = bf.way(test_card("Sephiroth, Fabled SOLDIER"))
    assert how is not None
    assert how.kind == bf.OWN
    own = [bf.turned(how, LIMITED, 3, 3 + later, 3.0) for later in (1, 2, 3)]
    assert own == pytest.approx([0.0509, 0.0697, 0.0946], abs=0.002)
    pooled = bf.turned(bf.Turning(bf.OWN), LIMITED, 3, 4, 3.0)
    assert pooled == pytest.approx(0.157, abs=0.002)


@pytest.mark.parametrize(
    ("name", "board", "comes", "body"),
    [
        # by hand (hand_craft.py): cast .83 of the copies seen, its own .4995 returns a
        # game with a cast; from each the rents of a 6/6 (3.45 on the pooled curve
        # times an artifact there)
        ("Inverted Iceberg", LIMITED, 0.415, 6.26),
        ("Inverted Iceberg", BRAWL, 0.399, 6.63),
        ("Oteclan Landmark", LIMITED, 0.518, 7.41),
        ("Oteclan Landmark", BRAWL, 0.498, 7.50),
        ("Unstable Glyphbridge", LIMITED, 0.452, 6.71),
    ],
)
def test_a_crafted_card_reads_its_own_returns(name, board, comes, body):
    card = test_card(name)
    how = bf.way(card)
    assert how is not None
    # what it exiles is in the count: nothing asks for it a second time
    assert (how.kind, how.crafted, how.material) == (bf.CRAFT, True, None)
    assert bf.presence(card, board).value == pytest.approx(body, abs=0.02)
    enters = next(f for f in families.FAMILIES if f.name == "enters")
    figures = families.read_by_face(enters, card, board, None)
    came = [f.value for f in figures if f.unit == "arrivals" and f.value]
    assert came == pytest.approx([comes], abs=0.002)
    # the lines of the back come as often as the back does
    _front, back = faces.reads(card, board)
    casts = back.board.arrival.turns(printed_value(card), board.reaches)
    shares = sum(share * board.reaches[turn] for turn, share in casts)
    assert shares == pytest.approx(comes, abs=0.002)


def test_a_cost_with_tap_waits_a_turn():
    # CR 302.6: the turn it is cast a {T} cost cannot be paid
    plain, taps = bf.Turning(bf.PAID, 3), bf.Turning(bf.PAID, 3, taps=True)
    assert bf.turned(taps, LIMITED, 5, 5, 0.0) == 0
    assert bf.turned(taps, LIMITED, 5, 6, 0.0) < bf.turned(plain, LIMITED, 5, 6, 0.0)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_turning_its_controller_chooses_never_takes_the_body_down(board):
    card = test_card("Elusive Tormentor")  # {1}, discard a card: a 0/1 behind
    assert _body(card["name"], board).value >= bp.presence(card, board).value


@pytest.mark.parametrize("name", ["Loyal Cathar", "Hostile Hostel"])
def test_a_second_body_and_a_back_behind_a_land_stay_owed(name):
    assert bf.turning(test_card(name)) is None


def test_the_turnings_mana_is_a_negative_figure_of_its_own():
    figures = families._presence_read(test_card("Blightreaper Thallid"), LIMITED, None)
    by_unit = {f.unit: f for f in figures}
    mana = by_unit[families.MANA_WITH_A_USE]
    assert -0.8 < mana.value < -0.7  # one {3} for each of its own .46 a turn on
    assert mana.status == "quick pass"
    assert by_unit[families.LIFE_POINTS].value < 0


def test_a_turning_that_asks_no_mana_charges_none():
    figures = families._presence_read(test_card("Hinterland Logger"), LIMITED, None)
    assert families.MANA_WITH_A_USE not in {f.unit for f in figures if f.value}


def test_a_dearer_turning_is_never_worth_more():
    shares = [
        bf.turned(bf.Turning(bf.PAID, mana), LIMITED, 2, 6, 2.0) for mana in range(3, 9)
    ]
    assert shares == sorted(shares, reverse=True)
    assert shares[0] > shares[-1]


def test_the_turn_it_is_cast_pays_for_the_card_first():
    # on own turn 5 of limited the {3} is there, but not beside a three-mana card
    how = bf.Turning(bf.PAID, 3)
    beside = bf.turned(how, LIMITED, 5, 5, 3.0)
    assert beside < bf.turned(how, LIMITED, 5, 5, 0.0)


# invariant: the way it turns is the base's; the test names its fields since a card's own
# count stands beside them
def test_a_phyrexian_symbol_is_paid_in_life():
    how = bf.turning(test_card("Blightreaper Thallid"))  # {3}{G/P}, CR 107.4f
    assert how is not None
    assert (how.kind, how.mana, how.life, how.chosen) == (bf.PAID, 3, 1, True)


def test_a_saga_on_the_back_is_read_as_one():
    how = bf.turning(test_card("Dion, Bahamut's Dominant"))
    assert how is not None
    assert how.kind == bf.SAGA_BACK


def test_a_turning_under_a_condition_is_the_cards_own_count():
    # delirium, five Vampires, coven, five hatchling counters, a waterbend: none of
    # them is paid for by the mana alone
    for name in (
        "Kindly Stranger",
        "Bloodline Keeper",
        "Ambitious Farmhand",
        "Ludevic's Test Subject",
        "Aang, Swift Savior",
    ):
        how = bf.turning(test_card(name))
        assert how is not None, name
        assert how.kind == bf.OWN, name


def test_a_creature_that_turns_over_owes_nothing():
    for name, _kind in KINDS:
        row = families.card_row(test_card(name), LIMITED)
        rows = ac.classify(row)
        assert rows
        assert all(a.owed != ac.MISSING_BACK for a in rows)
        body = row["body"]
        assert (body.get("back") or body)["face"] == test_card(name)["name"].split(
            " // "
        )[1]


@pytest.mark.parametrize(
    ("name", "board", "family", "part", "low", "high"),
    [
        # "create a Wizard. Then if you control four or more Wizards, transform Kuja": a
        # Wizard at each end step Kuja's front saw begin, the one that turns it too:
        # arrivals x the share not yet turned the turn before = 1.391 (by the share
        # turned that turn 1.024; logged 1.40 a copy)
        ("Kuja, Genome Sorcerer", LIMITED, "body", "yours", 1.36, 1.42),
        ("Kuja, Genome Sorcerer", BRAWL, "body", "yours", 1.13, 1.20),
        # one Wizard a spell, few of its casts have turned: .381 before
        (
            "Docent of Perfection // Final Iteration",
            LIMITED,
            "body",
            "yours",
            0.39,
            0.41,
        ),
    ],
)
def test_the_line_that_turns_a_card_over_does_its_work_first(
    name, board, family, part, low, high
):
    """CR 608.2c: its instructions in the order written (G778 (4))."""
    row = families.by_name(family)
    figures = families.read_by_face(row, test_card(name), board, None)
    (got,) = (f.value for f in figures if f.part == part)
    assert low <= got <= high


def test_the_other_lines_of_a_front_that_turns_keep_its_stay():
    # Kuja's body and any line that does not turn it read the front as each turn ends
    front, _back = faces.reads(test_card("Kuja, Genome Sorcerer"), LIMITED)
    face = front.board.face
    assert face.lines == ("Kuja, Genome Sorcerer|0",)
    elsewhere = type("Link", (), {"unit": "Kuja, Genome Sorcerer|1"})()
    assert im.as_it_turns(elsewhere, front.board) is front.board
    turning = type("Link", (), {"unit": "Kuja, Genome Sorcerer|0"})()
    held = im.as_it_turns(turning, front.board).face
    # cast on own turn 4: the use of the turn it turns over on finds the front up
    assert held.stay(1.0, 4, 2) == face.used(1.0, 4, 2) > face.stay(1.0, 4, 2)


def test_the_module_holds_no_input_number_of_its_own():

    tree = ast.parse(Path(bf.__file__).read_text(encoding="utf-8"))
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, (int, float))
        and not isinstance(n.value, bool)
    }
    assert numbers <= {0, 1}
