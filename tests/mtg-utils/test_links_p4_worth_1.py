"""Slice p4-worth-1: a Room's two doors, a card of two castable faces that turns itself
over, a save whose colour is named in answer, a creature that phases out in answer, a
planeswalker's own body for a turn, an emblem's keywords.

Every range is a figure worked by hand from limited's pinned figures (cast shares, turns
out, rents), a tenth or so either way; the arithmetic stands beside it."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import faces, protection, protection_impact, quick_pass
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._card_ir.crosswalk.reads import unit_repeats
from mtg_utils._card_ir.trees import trees_for

FAMILY = {f.name: f for f in fm.FAMILIES}
EVENTS = fm.EFFECT_EVENTS


def _figure(name: str, family: str, part: str) -> float:
    card = testkit.test_card(name)
    figures = fm.read_by_face(FAMILY[family], card, LIMITED, None)
    return next((f.value for f in figures if f.part == part), 0.0)


# invariant: tighter ranges round figures the base reads
@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # two cards at a three-drop's cast share (.763), 1.53, on the .78 of the casts that
        # cast this half (its own .92), and on the rest the .29 opened after the other: 1.45
        ("Derelict Attic // Widow's Walk", "draw", "yours", 1.40, 1.50),
        # the same door's two life, once: -1.45
        ("Derelict Attic // Widow's Walk", "life", "yours", -1.50, -1.40),
        # a kill of four damage held for a target (Roast .69, a plain kill at three .72), on
        # .84 of a three-drop's casts, on the .93 of the casts that cast this half
        ("Glassworks // Shattered Yard", "leave", "theirs", 0.65, 0.71),
        # one damage an own end step: a three-drop's 2.88 turns at the paid share for five
        # mana from the turn after it comes (about a third of them), a five-drop's 1.8 on the
        # .07 of the casts that cast it outright
        ("Glassworks // Shattered Yard", "life", "the second door: theirs", 0.95, 1.25),
        # the second door's draws are its own, never the first's
        ("Meat Locker // Drowned Diner", "draw", "the second door: yours", 0.75, 0.95),
        # the back's lines on the turns it has turned (six mana: about a quarter of .611)
        (
            "Jennifer Walters // The Sensational She-Hulk",
            "leave",
            "turned over: theirs",
            0.11,
            0.18,
        ),
        # a free save on the turns another creature is there: .13 creatures a copy, each
        # about 11 points (a 2/2), .95 of the answers
        ("Cartel Aristocrat", "protection", "yours", 1.24, 1.50),
        # {3}{W} held on their turn: half a round of every answer's share
        ("Blink Dog", "protection", "yours", 0.80, 1.15),
        # half a 5/5's rent (7.0) a turn out after its arrival (1.57), less a
        # planeswalker's shorter stay
        ("Gideon, Ally of Zendikar", "made body", "yours", 3.5, 5.6),
    ],
)
def test_the_figures_worked_by_hand(card, family, part, low, high) -> None:
    assert low <= _figure(card, family, part) <= high


def test_a_room_is_read_a_door_at_a_time() -> None:
    card = testkit.test_card("Painter's Studio // Defaced Gallery")
    first, second = faces.reads(card, LIMITED)
    # the cheaper half in front, whichever side it is on
    assert (first.name, second.name) == ("Defaced Gallery", "Painter's Studio")
    assert first.card["cmc"] == 2
    # each opens as it is cast or as its price is paid after the other: .83 copies cast at
    # two mana, .81 at three, .52 of this Room's casts on the cheaper half (counted)
    opens = [
        sum(share * LIMITED.reaches[turn] for turn, share in arrives)
        for arrives in (
            door.board.arrival.turns(2.0, LIMITED.reaches) for door in (first, second)
        )
    ]
    assert opens == pytest.approx([0.622, 0.603], abs=0.003)


# invariant: a land on the back is a card of its own, never turned to
def test_a_land_on_the_back_is_never_turned_to() -> None:
    card = testkit.test_card("Kabira Takedown // Kabira Plateau")
    assert faces.reads(card, LIMITED) == ()


def test_a_door_opens_once() -> None:
    card = testkit.test_card("Glassworks // Shattered Yard")
    door, _yard = trees_for(card)
    assert not unit_repeats(door.units[0], door, attacks_again=True)


def test_a_colour_named_in_answer_is_no_printed_one() -> None:
    (named,) = protection.card_protection_links(testkit.test_card("Cartel Aristocrat"))
    row = quick_pass.row(protection_impact.CHOSEN_ROW)
    assert protection_impact.chosen(named) == row["share_of"]["ChosenColor"]
    printed = protection.card_protection_links(testkit.test_card("White Knight"))
    assert [protection_impact.chosen(link) for link in printed] == [None]


def test_a_group_phasing_out_as_a_creature_comes_stays_unread() -> None:
    assert _figure("Guardian of Faith", "protection", "yours") == 0


def test_an_emblem_is_no_save() -> None:
    card = testkit.test_card("Vivien Reid")
    assert protection.card_protection_links(card) == ()
    assert _figure("Vivien Reid", EVENTS, "CreateEmblem: yours") > 0
