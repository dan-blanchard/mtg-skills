"""Plan value, the casts (``links/plan_value.py``; ADR-0073's amendment "the payoff
waits: casts", the owner's decisions 103 to 106): a payoff's plan value is the deck's
casts that set its wait off less the average deck's, at its own number's worth a
firing (netted: negative in a deck with fewer matching spells, decision 104); a
supplier's is what its cast adds to the deck's waits. Real cards, the public entry,
real boards, each figure inside a two-sided range around the hand value of the work
order (``impact/wait-casts/hand_values.py``)."""

from __future__ import annotations

import ast
import inspect

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import plan_value as pv
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

#: A 40-card limited deck of sixteen instants (the hand values' SPELLS).
SPELLS = (
    ("Guttersnipe", 1),
    ("Beast Whisperer", 1),
    ("Lightning Bolt", 7),
    ("Opt", 6),
    ("Shock", 3),
    ("Grizzly Bears", 5),
    ("Mountain", 17),
)
#: A 40-card limited deck of twenty-one creature spells and one instant (CREATS).
CREATS = (
    ("Guttersnipe", 1),
    ("Beast Whisperer", 1),
    ("Lightning Bolt", 1),
    ("Grizzly Bears", 15),
    ("Llanowar Elves", 5),
    ("Forest", 17),
)
#: A Brawl deck: Guttersnipe and 99 others, four of them spells.
BRAWL_99 = (
    ("Guttersnipe", 1),
    ("Lightning Bolt", 1),
    ("Opt", 1),
    ("Shock", 1),
    ("Grizzly Bears", 1),
    ("Mountain", 95),
)


def _deck(spec: tuple[tuple[str, int], ...]) -> list[dict]:
    return [test_card(name) for name, copies in spec for _ in range(copies)]


def _part(name, spec, family, board=LIMITED, commanders=()) -> float:
    got = pv.plan_value(test_card(name), _deck(spec), board, commanders=commanders)
    (value,) = [p.value for p in got.parts if p.family == family]
    return value


@pytest.mark.parametrize(
    ("name", "spec", "family", "low", "high"),
    [
        # hand 3.011403 (own 1.5907 life / 0.55606 average firings x (1.60873 - 0.55606));
        # unnetted 4.60 and the reach read twice are outside
        ("Guttersnipe", SPELLS, "life", 2.95, 3.07),
        # hand -1.303103: one instant in the deck, below the average (decision 104)
        ("Guttersnipe", CREATS, "life", -1.33, -1.28),
        # hand 0.068708 (own 0.48188 cards / 1.21463 x (1.38781 - 1.21463))
        ("Beast Whisperer", CREATS, "draw", 0.066, 0.071),
        # hand -0.317791
        ("Beast Whisperer", SPELLS, "draw", -0.325, -0.311),
        # hand 0.287634: a supplier, seen 0.42 x 2.8607 life a firing x 0.23938
        ("Lightning Bolt", SPELLS, "life", 0.282, 0.293),
        # hand 0.026529
        ("Grizzly Bears", CREATS, "draw", 0.0260, 0.0271),
    ],
)
def test_the_plan_value_against_the_hand_value(name, spec, family, low, high):
    assert low < _part(name, spec, family) < high


def test_another_copy_of_the_payoff_feeds_it():
    """Two Beast Whisperers: each copy's cast sets the other's wait off (CR 113.6
    keeps only a copy's OWN cast from its own trigger). Hand 0.120552 a copy
    (impact/wait-casts/hand_values_two_copies.py: own 0.481881 cards / 1.214625 x
    [(FD - 1.214625) + seen x the other copy's weighted casts]); counting no other
    copy, the old reading, gives 0.042179."""
    spec = (
        ("Guttersnipe", 1),
        ("Beast Whisperer", 2),
        ("Lightning Bolt", 1),
        ("Grizzly Bears", 14),
        ("Llanowar Elves", 5),
        ("Forest", 17),
    )
    assert 0.1195 < _part("Beast Whisperer", spec, "draw") < 0.1216


def test_a_supplier_reads_the_same_in_either_deck():
    """A supplier's part is linear in its own casts: Lightning Bolt feeds
    Guttersnipe alike in both decks (hand 0.287634)."""
    assert _part("Lightning Bolt", CREATS, "life") == pytest.approx(
        _part("Lightning Bolt", SPELLS, "life")
    )


def test_a_commander_is_seen_every_game_and_out_on_curve():
    """Guttersnipe the commander: Lightning Bolt's part reads seen 1 and the
    on-curve presence (hand 0.871357); of the 99, seen 0.148738 (hand 0.073226)."""
    commander = _part(
        "Lightning Bolt", BRAWL_99, "life", BRAWL, commanders=("Guttersnipe",)
    )
    assert 0.854 < commander < 0.889
    assert 0.0717 < _part("Lightning Bolt", BRAWL_99, "life", BRAWL) < 0.0747


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Esper Sentinel", pv.THEIRS_CAST),
        ("Aether Barrier", pv.ANY_CAST),
        ("Aragorn, the Uniter", pv.KIND_UNREAD),  # "a white spell": no own kind row
        ("Baral and Kari Zev", pv.LIMIT_UNREAD),  # "your first ... each turn"
        ("Kozilek's Return", pv.ZONE_UNREAD),  # works from the graveyard
    ],
)
def test_an_unsized_wait_reads_nothing_with_its_word(name, word):
    got = pv.plan_value(test_card(name), _deck(SPELLS), LIMITED)
    assert word in got.left


def test_a_land_has_no_plan_value():
    assert pv.plan_value(test_card("Mountain"), _deck(SPELLS), LIMITED) == pv.Planned()


def test_the_readout_carries_the_plan_value():
    """``deck_values`` with the deck's copies: Guttersnipe's plan part beside its
    unit (hand 3.011403); without them, no plan is read."""
    deck = _deck(SPELLS)
    names = list(dict.fromkeys(c["name"] for c in deck))
    records = [test_card(name) for name in names]
    block = vr.deck_values(records, "limited", plan_deck=deck)
    (snipe,) = [c for c in block["cards"] if c["name"] == "Guttersnipe"]
    (life,) = [p for p in snipe["plan"]["casts"]["parts"] if p["family"] == "life"]
    assert 2.95 < life["value"] < 3.07
    assert life["unit"] == "life points"
    assert "| plan |" in block["markdown"]
    plain = vr.deck_values(records, "limited")
    assert all("plan" not in c for c in plain["cards"])


def test_the_code_holds_no_number_of_its_own():
    tree = ast.parse(inspect.getsource(pv))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}
