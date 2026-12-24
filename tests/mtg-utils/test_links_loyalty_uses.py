"""How often a planeswalker's ultimate is used (ADR-0070's amendment "a walker's
ultimate, at its own turn"): each copy's own arrival plus the turns of its plus
abilities, the walker's own stay, the counted share that uses it."""

import hashlib
import json
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import draws, enters, life
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.life_impact import life_moved
from mtg_utils.testkit import test_card as real_card

DIGEST = "802d1d3c4ea2f496a2e2c2562bb09055eba9f44d0cac79cd889e1b7fa8a6e6ce"
BOARDS = {"limited": im.LIMITED, "brawl": im.BRAWL}


def _ultimate(mana_value: int, wait: int, board: im.Board) -> float:
    return im.times(
        "activated",
        mana_value,
        board,
        repeatable=False,
        loyalty=-9,
        loyalty_wait=wait,
        stays="planeswalker",
    )


def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/loyalty_uses.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGEST
    ultimate = json.loads(raw)["ultimate"]
    assert ultimate["share"] == round(ultimate["used"] / ultimate["there"], 4)


@pytest.mark.parametrize(
    ("mana_value", "wait", "limited", "brawl"),
    [(3, 3, 0.0614, 0.0345), (5, 2, 0.0663, 0.0368), (6, 3, 0.0293, 0.0179)],
)
def test_an_ultimate_comes_at_each_copys_own_turn(mana_value, wait, limited, brawl):
    for name, hand in (("limited", limited), ("brawl", brawl)):
        got = _ultimate(mana_value, wait, BOARDS[name])
        assert hand * 0.99 < got < hand * 1.01


# invariant: only an ultimate waits, and a bare cost (no walker's) is read once
def test_a_minus_paid_as_it_lands_and_a_plus_do_not_move():
    assert _ultimate(5, 0, im.LIMITED) == pytest.approx(
        0.6699, abs=0.0005
    )  # from the code
    plus = im.times(
        "activated",
        5,
        im.LIMITED,
        repeatable=True,
        loyalty=1,
        stays="planeswalker",
    )
    assert plus == pytest.approx(1.7996, abs=0.0005)  # from the code


@pytest.mark.parametrize(
    ("name", "links", "cost"),
    [
        ("Ob Nixilis Reignited", life.card_life_links, (-8, 3)),
        ("Ral, Izzet Viceroy", draws.card_draw_links, (-8, 3)),
        ("Garruk, Unleashed", enters.card_enter_links, (-7, 3)),
    ],
)
def test_an_emblem_carries_its_ultimates_cost(name, links, cost):
    got = {
        (link.loyalty, link.loyalty_wait)
        for link in links(real_card(name))
        if link.delivery == "emblem" or link.delivery.startswith("granted")
    }
    assert got == {cost}


@pytest.mark.parametrize(("board", "hand"), [("limited", 0.0822), ("brawl", 0.0430)])
def test_an_emblems_loss_waits_for_the_ultimate(board, hand):
    # Ob Nixilis Reignited: "loses 2 life", once, at 0.95 delivered
    moved = life_moved(real_card("Ob Nixilis Reignited"), BOARDS[board])
    assert hand * 0.93 < abs(moved.everyone) < hand * 0.97
