"""Which door of a Room is cast first (CR 709.5d), counted in limited's games
(``data/back_faces.json``, ``door_first``; ADR-0070's amendment "the counts of batch 3:
land types, dungeons, doors, copies and backs"). Each range stands about a figure worked
out by hand from the cast table, the paid curve and a permanent's stay."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import faces, families
from mtg_utils._analysis.links.impact import (
    BRAWL,
    LIMITED,
    arrival_class,
    printed_value,
    stays_as,
)
from mtg_utils.testkit import test_card


def _figure(name: str, family: str, unit: str, part: str) -> float:
    fam = next(f for f in families.FAMILIES if f.name == family)
    figures = families.read_by_face(fam, test_card(name), LIMITED, None)
    return next(f.value for f in figures if (f.unit, f.part) == (unit, part))


@pytest.mark.parametrize(
    ("name", "family", "unit", "part", "by_hand"),
    [
        # .926 of .806 casts at three mana and .074 of .218 opened after the other
        # (the pooled .779 gave .603)
        (
            "Glassworks // Shattered Yard",
            "leave",
            "creatures removed",
            "theirs",
            0.681,
        ),
        # .774 of .273 opened after the other and .226 of .549 cast at six mana
        ("Moldering Gym // Weight Room", "mill", "cards milled", "yours", 0.335),
        # the same for a door of five mana, .398 opened, 2.14 cards each, at .817
        ("Meat Locker // Drowned Diner", "draw", "cards", "yours", 0.822),
    ],
)
def test_each_door_opens_as_often_as_counted(name, family, unit, part, by_hand):
    cheap = name.startswith("Glass")
    part = part if cheap else f"{faces.DOOR_PART}: {part}"
    assert _figure(name, family, unit, part) == pytest.approx(by_hand, abs=0.006)


def _opens(face, board) -> list[tuple[int, float]]:
    """What a door gives on each own turn: ``(turn, share)`` of the seen copies."""
    value, cls = printed_value(face.card), arrival_class(stays_as(face.card))
    return [
        (turn, pytest.approx(share * board.reaches[turn], abs=1e-9))
        for turn, share in face.board.arrival.turns(value, board.reaches, cls)
    ]


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_door_always_cast_first_reads_as_a_permanent_of_its_price(monkeypatch, board):
    """The two ways apart: with every cast on the cheaper half, that door comes and
    stays as a permanent of its price, the other by the paid curve alone."""
    monkeypatch.setattr(faces, "door_first", lambda *_doors: (1, 0))
    card = test_card("Glassworks // Shattered Yard")
    first, second = faces.reads(card, board)
    price = printed_value(first.card)
    cast = board.arrival.turns(price, board.reaches, "other permanent")
    assert _opens(first, board) == [(t, s * board.reaches[t]) for t, s in cast]
    assert first.board.face.stay(0.7, 4, 2) == pytest.approx(0.7)
    _front, paid = faces._boards(
        bf.Turning(bf.PAID, mana=5, chosen=True),
        board,
        price,
        "other",
        of_casts=False,
    )
    later = paid.arrival.turns(price, board.reaches)
    assert _opens(second, board) == [(t, s * board.reaches[t]) for t, s in later]
    assert second.board.face.stay(0.7, 7, 2) == pytest.approx(paid.face.stay(1, 7, 2))


def test_two_doors_of_one_price_are_not_counted():
    """Nobody counted which of them is cast: the left one, as before."""
    left, right = faces._door_views(test_card("Spiked Corridor // Torture Pit"))
    assert left["cmc"] == right["cmc"]
    assert faces.door_first({"name": "x"}, left, right) == (1, 0)


@pytest.mark.parametrize(
    ("name", "cheaper"),
    [
        ("Moldering Gym // Weight Room", 0.773942),
        ("Defiled Crypt // Cadaver Lab", 0.179391),
    ],
)
def test_a_counted_room_reads_its_own_share_and_another_the_pooled_one(name, cheaper):
    card = test_card(name)
    doors = faces._door_views(card)
    assert faces.door_first(card, *doors) == pytest.approx((cheaper, 1 - cheaper))
    nobody = {**card, "name": "Uncounted Room // Fictional Room"}
    assert faces.door_first(nobody, *doors) == pytest.approx((0.779, 0.221), abs=0.001)
