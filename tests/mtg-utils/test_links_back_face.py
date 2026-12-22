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
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

DIGEST = "af6494888190a75374edb1695e2988422ea9b729da1d650db5b5f818edb9f8af"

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
        ("Blightreaper Thallid", LIMITED, 10.3, 10.9),
        ("Blightreaper Thallid", BRAWL, 9.1, 9.7),
        ("Invasion of Mercadia", LIMITED, 5.45, 5.8),
        ("Invasion of Mercadia", BRAWL, 5.8, 6.15),
        ("The Legend of Roku", LIMITED, 4.7, 5.3),
        ("Aetherblade Agent", LIMITED, 11.95, 12.2),
        ("Aetherblade Agent", BRAWL, 10.6, 10.85),
        # a night card and a card with its own trigger, close enough that a curve
        # moved one turn on leaves the range
        ("Hinterland Logger", LIMITED, 10.18, 10.32),
        ("Hinterland Logger", BRAWL, 9.04, 9.16),
        ("Voldaren Pariah", LIMITED, 10.02, 10.14),
        ("Voldaren Pariah", BRAWL, 7.27, 7.37),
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


def test_a_cost_with_tap_waits_a_turn():
    # CR 302.6: the turn it is cast a {T} cost cannot be paid
    plain, taps = bf.Turning(bf.PAID, 3), bf.Turning(bf.PAID, 3, taps=True)
    assert bf.turned(taps, LIMITED, 5, 5, 0.0) == 0
    assert bf.turned(taps, LIMITED, 5, 6, 0.0) < bf.turned(plain, LIMITED, 5, 6, 0.0)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_turning_its_controller_chooses_never_takes_the_body_down(board):
    card = test_card("Elusive Tormentor")  # {1}, discard a card: a 0/1 behind
    assert _body(card["name"], board).value >= bp.presence(card, board).value


@pytest.mark.parametrize("name", ["Loyal Cathar", "Westvale Abbey", "Hostile Hostel"])
def test_a_second_body_and_a_back_behind_a_land_stay_owed(name):
    assert bf.turning(test_card(name)) is None


def test_the_turnings_mana_is_a_negative_figure_of_its_own():
    figures = families._presence_read(test_card("Blightreaper Thallid"), LIMITED, None)
    by_unit = {f.unit: f for f in figures}
    mana = by_unit[families.MANA_WITH_A_USE]
    assert -0.65 < mana.value < -0.50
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


def test_a_phyrexian_symbol_is_paid_in_life():
    how = bf.turning(test_card("Blightreaper Thallid"))  # {3}{G/P}, CR 107.4f
    assert how == bf.Turning(bf.PAID, 3, life=1, chosen=True)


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
