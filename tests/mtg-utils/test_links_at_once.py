"""A use needs its price at once (ADR-0070's amendment "a use needs its price at once"):
hand figures of ``impact/use-costs/hand.py``, from the pinned counts by own turn."""

from __future__ import annotations

import ast
import inspect
from dataclasses import replace
from itertools import pairwise

import pytest

from mtg_utils._analysis.links import at_once, life_impact
from mtg_utils._analysis.links import deaths as dl
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils.testkit import test_card


def _figures(name: str, family: str, board: im.Board, side: str | None = None) -> float:
    """The family's figure over the card's links whose cost needs several at once, or
    over all of them where none does."""
    fam, card = fm.by_name(family), test_card(name)
    side = side or fam.sides[0]
    links = [k for k in fam.counted(card, side) if fam.role(k) != "cost"]
    asked = [k for k in links if any("at once" in s for s, _n in k.spends)]
    got = (fam.value(card, k, side, board, lambda _s: None) for k in asked or links)
    return sum(v or 0.0 for v in got)


@pytest.mark.parametrize(
    ("name", "family", "board", "low", "high"),
    [
        # three OTHERS beside Akul: .27 of the boards with Akul on turn 6; at most .196
        # uses a seen copy, each worth 9.4 points (Brawl .148)
        ("Akul the Unrepentant", "enters", im.LIMITED, 0.8, 1.85),
        ("Akul the Unrepentant", "enters", im.BRAWL, 0.7, 1.42),
        # waterbend {5}: once, by the turn lands and helpers reach five (by hand
        # .67 to .70 uses, Brawl .67 to .68: .61 to .67 and .59 to .65 creatures, each
        # away for .937 of its turns, shuffled into its owner's library)
        ("Watery Grasp", "leave", im.LIMITED, 0.57, 0.63),
        ("Watery Grasp", "leave", im.BRAWL, 0.55, 0.61),
        # waterbend {6}, Katara herself one of the helpers (by hand .59 to .62
        # uses, Brawl .52 to .53; .95 delivered)
        ("Katara, Bending Prodigy", "draw", im.LIMITED, 0.51, 0.57),
        ("Katara, Bending Prodigy", "draw", im.BRAWL, 0.47, 0.53),
    ],
)
def test_a_price_is_paid_on_the_turns_it_is_there(name, family, board, low, high):
    assert low < _figures(name, family, board) < high


@pytest.mark.parametrize(
    ("name", "family", "board", "low", "high"),
    [
        # waterbend {5} and {T}: no use the turn she arrives; her uses, all laid on the
        # turns after, are payable there (.345; .303 with a share of them held to the
        # arrival turn's mana)
        ("Yue, the Moon Spirit", "effect_events", im.LIMITED, 0.340, 0.350),
        # {T} and two other creatures: the arrival turn's boards pay for no use
        # (.251; .258 with them)
        ("Priest of Forgotten Gods", "draw", im.LIMITED, 0.248, 0.254),
    ],
)
def test_a_creatures_own_tap_ability_is_not_used_the_turn_it_arrives(
    name, family, board, low, high
):
    """CR 602.5a: a creature's ability with {T} in its cost can't be activated unless
    the creature has been under its controller's control since their most recent turn
    began, whether the ability is used once or every turn."""
    assert low < _figures(name, family, board) < high


@pytest.mark.parametrize("board", [im.LIMITED, im.BRAWL])
@pytest.mark.parametrize(
    ("name", "family"),
    [("Glass-Cast Heart", "life"), ("Magda, Brazen Outlaw", "enters")],
)
def test_thirteen_blood_or_five_treasures_are_never_there(name, family, board):
    assert _figures(name, family, board) < 0.005


def _links(name: str, family: str, board: im.Board) -> list[dict]:
    """The card row's links of one family that are no cost."""
    return [
        k
        for unit in fm.card_row(test_card(name), board)["units"]
        for k in unit["links"]
        if k["family"] == family and k["role"] != "cost"
    ]


@pytest.mark.parametrize("board", [im.LIMITED, im.BRAWL])
@pytest.mark.parametrize("name", ["The Gold Saucer", "Samwise Gamgee", "Peregrin Took"])
def test_a_kind_the_card_makes_itself_is_read_by_what_it_has_made(name, board):
    """The Treasures and Foods the price asks for are the card's own making (row
    R2D.G9.c3): a quick reading, below one card a copy seen."""
    got = [k for k in _links(name, "draw", board) if k.get("once") == at_once.OWN_MADE]
    assert got
    assert all(0 < k["value"] < 1 and k["input"] == "quick pass" for k in got)


@pytest.mark.parametrize("board", [im.LIMITED, im.BRAWL])
def test_a_maker_whose_event_nobody_reads_here_keeps_its_word(board):
    """Sai's Thopters come with your artifact casts, which this price does not read."""
    got = _links("Sai, Master Thopterist", "draw", board)
    assert [k["value"] for k in got if k["why"] == at_once.OWN_MAKING] == [0]


@pytest.mark.parametrize("board", [im.LIMITED, im.BRAWL])
def test_a_price_no_file_counts_reads_nothing_with_its_word(board):
    """ "Sacrifice four tokens" (Dutiful Griffin): no file counts tokens."""
    (got,) = _links("Dutiful Griffin", "draw", board)
    assert (got["value"], got["why"]) == (0, at_once.NO_COUNT)


def test_a_return_from_the_graveyard_is_held_to_its_turn():
    """Eldrazi Ravager's "Sacrifice two Eldrazi: return this card from your graveyard",
    held to your Eldrazi, two of them (.21 held to all your creatures, .25 without the
    price): an average deck has fewer than one that plays the card, whose log, which
    its own number reads, has .18 (LOW)."""
    (got,) = (
        k
        for k in _links("Eldrazi Ravager", "draw", im.LIMITED)
        if k["input"] == "quick pass"
    )
    assert 0.05 < got["value"] < 0.18


@pytest.mark.parametrize("board", [im.LIMITED, im.BRAWL])
def test_a_back_faces_price_of_twenty_is_small_and_still_sized(board):
    """Avatar Kuruk's "Exhaust -- Waterbend {20}: Take an extra turn" """
    (got,) = _links("Avatar Kuruk", "effect_events", board)
    assert got["state"] == "sized"
    assert 0 < got["value"] < 0.02


def test_the_mana_of_a_price_of_two_creatures():
    """Priest of Forgotten Gods, "Sacrifice two other creatures": .250 without it."""
    (got,) = _links("Priest of Forgotten Gods", "mana", im.LIMITED)
    assert got["value"] == pytest.approx(0.185, abs=0.002)


# invariant: her Thopters' figure stands; a second, smaller one came beside it
def test_a_card_that_brings_its_whole_price_keeps_its_figure():
    """Breya's two Thopters pay her "Sacrifice two artifacts" as she enters."""
    got = [
        k["value"]
        for k in _links("Breya, Etherium Shaper", "leave", im.LIMITED)
        if k["side"] == "theirs" and k["state"] == "sized"
    ]
    # beside it her mode of 3 damage to a player or a planeswalker, its own small count
    assert max(got) == pytest.approx(0.3684, abs=0.002)
    assert sum(got) - max(got) < 0.001


def test_a_back_faces_life_use_is_held_to_its_price():
    """Mechanics only: no card has a back face whose life use asks for several, so
    the price is set on Accursed Witch's back-face link."""
    card = test_card("Accursed Witch // Infectious Curse")
    link = next(k for k in card_life_links(card) if k.back_face)
    priced = replace(link, spends=(("at once:Artifact", 2),))
    free = sum(q for _t, q in life_impact.uses(link, 4, im.LIMITED))
    held = sum(q for _t, q in life_impact.uses(priced, 4, im.LIMITED))
    assert 0 < held < free / 2


# invariant: a price of ONE permanent is no price of several
@pytest.mark.parametrize(
    ("name", "family", "side", "value"),
    [
        ("Viscera Seer", "draw", None, 0.276),
        ("Attrition", "leave", "theirs", 0.784),
    ],  # from the code
)
def test_a_price_of_one_stays(name, family, side, value):
    assert _figures(name, family, im.LIMITED, side) == pytest.approx(value, abs=6e-4)


@pytest.mark.parametrize("repeatable", [True, False])
@pytest.mark.parametrize("kind", ["Creature:others", "Artifact", "waterbend"])
def test_a_dearer_price_is_never_paid_oftener(kind, repeatable):
    card = test_card("Akul the Unrepentant")
    link = next(k for k in dl.card_leave_links(card, 1.0) if k.role == "cost")
    turns = im.use_turns("activated", 4, im.LIMITED, repeatable=True, stays="creature")

    def paid(n: int) -> float:
        spends = ((f"at once:{kind}", n),) if n else ()
        one = replace(link, sacrifices=0, spends=spends, counter_uses=None)
        return im.paced(
            sum(q for _t, q in turns),
            one,
            4,
            im.LIMITED,
            repeatable=repeatable,
            start=4,
            stays="creature",
            profile=turns,
        )

    got = [paid(n) for n in range(9)]
    assert got[0] == pytest.approx(sum(q for _t, q in turns))  # nothing asked is free
    assert all(a >= b for a, b in pairwise(got))
    assert got[8] < got[2]


def test_the_code_holds_no_input_number_of_its_own():
    numbers = {
        node.value
        for node in ast.walk(ast.parse(inspect.getsource(at_once)))
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}
