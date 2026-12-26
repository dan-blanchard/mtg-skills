"""Single cards the read-through's first judges found misread, the second half
(ADR-0070's amendment "small kinds and single cards"): real cards through the registry's
entry on limited, each inside a range around the figure worked by hand."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import ways


def figures(name: str, family: str, board: im.Board = im.LIMITED) -> dict:
    """A family's figures as the page shows them, by part."""
    read = vr.card_readout(testkit.test_card(name), board)
    assert not read.errors
    return {
        one.part: one for x in read.families if x.family == family for one in x.figures
    }


def value(name: str, family: str, part: str, board: im.Board = im.LIMITED) -> float:
    one = figures(name, family, board).get(part)
    return one.value if one else 0.0


def near(got: float, by_hand: float, *, by: float = 0.03) -> bool:
    return abs(got - by_hand) <= by * abs(by_hand) + 0.001


def casts(name: str) -> list[tuple[int, float]]:
    """The own turns a copy seen is cast on, each with its share."""
    card = testkit.test_card(name)
    cost = im.printed_value(card)
    return list(im.cast_turns(cost, ways.as_cast(card, im.LIMITED), im.stays_as(card)))


# ── a card of more than seven mana ────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "counted"),
    [
        # 64,962 of 146,002 copies seen of the 33 cards of eight mana nothing makes cheaper
        ("Armaggon, Future Shark", 0.445),
        # 9,219 of 24,474 of the ten of nine; warped, this is its cast at the full price
        ("Bygone Colossus", 0.377),
    ],
)
def test_a_dearer_card_than_the_table_holds_comes_out_less_often(name, counted):
    """The arrival table ends at seven or more mana (.619 of the creatures seen, on turn
    7.9): the counted share of cards of eight and nine, each a turn later a mana."""
    out = casts(name)
    share = sum(q for _turn, q in out)
    assert near(share, counted)
    assert sum(turn * q for turn, q in out) / share > 8.4


def test_a_body_of_nine_mana_is_there_for_fewer_turns():
    """Bygone Colossus: 13.0 points at seven mana's arrival; .377 of .619 of the copies
    seen, and turns 9.3 on hold .85 of what turns 7.9 on do: 6 to 7."""
    one = figures("Bygone Colossus", "creature body")["yours"]
    assert 6.0 < one.value < 7.2
    assert one.status == "stated"


# invariant: the table's last row was counted on such cards
@pytest.mark.parametrize("name", ["Treasure Cruise", "Twisted Riddlekeeper"])
def test_a_card_whose_cost_is_cut_keeps_the_tables_last_row(name):
    """Counted .666 and .651 of the copies seen."""
    assert 0.6 < sum(q for _turn, q in casts(name)) < 0.68
