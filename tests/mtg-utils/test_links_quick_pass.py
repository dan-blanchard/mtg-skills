"""The quick pass's table, batch Q1: the one condition value (the owner's decision 80;
ADR-0070's amendment "the quick pass: the one condition value").

One generated test a row: the row's example card through its family's public entry on
the three real boards, two-sided around a hand value (``impact/quick-pass/q1/hand.py``:
batch 0's code, no dispatcher, the card's links lifted by hand, times the one condition
value 0.7). The range (5%) excludes the lifted reading without the factor (x 1/0.7) and
the factor taken twice (x 0.7). Then the mark, the coverage row, the conditions left OUT
with their words, the pinned file and the module's numbers."""

import ast
import hashlib
import json
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS, _figure
from mtg_utils._proof_kit import coverage as cv

TABLE = Path(qp.__file__).parents[2] / "data" / "quick_pass.json"
#: sha256 of data/quick_pass.json as impact/quick-pass/q1/quick_pass_table.py writes it
TABLE_SHA256 = "61a1aed4eca90cd885295b9587276fa20ede258acfe9b3fd67fe27e3f1073bfe"
BOARD_NAMES = ("limited", "brawl", "commander")

#: (row, board) -> the hand value (hand.py's last column), its family's card entry
HAND = {
    ("Q1.1", "limited"): 2.019089,
    ("Q1.1", "brawl"): 1.917480,
    ("Q1.1", "commander"): 1.793876,
    ("Q1.2", "limited"): 0.559524,
    ("Q1.2", "brawl"): 0.435278,
    ("Q1.2", "commander"): 0.567557,
    ("Q1.3", "limited"): 0.324908,
    ("Q1.3", "brawl"): 0.267211,
    ("Q1.3", "commander"): 0.261056,
    ("Q1.4", "limited"): 0.828879,
    ("Q1.4", "brawl"): 0.828879,
    ("Q1.4", "commander"): 0.828879,
    ("Q1.5", "limited"): 2.945913,
    ("Q1.5", "brawl"): 2.399677,
    ("Q1.5", "commander"): 3.532474,
    ("Q1.6", "limited"): -0.548944,
    ("Q1.6", "brawl"): -0.429489,
    ("Q1.6", "commander"): -0.448294,
}
#: each row's example card, as the table names it
EXAMPLES = {
    "Q1.1": testkit.test_card("Scavenging Ooze"),
    "Q1.2": testkit.test_card("Mite Overseer"),
    "Q1.3": testkit.test_card("Noble Hierarch"),
    "Q1.4": testkit.test_card("Paradise Druid"),
    "Q1.5": testkit.test_card("Eater of Virtue"),
    "Q1.6": testkit.test_card("Yavimaya Bloomsage // Channel"),
}


def _entry(row: str, card: dict, board):
    """(value, status) of the row's family's public entry on ``card``: a ritual's
    one link (``mana_use.link_used``, the registry's per-link value; the card's
    entry floors a negative reading at 0, as it does a read ritual's)."""
    if row in ("Q1.1", "Q1.2"):
        got = bi.boosted(card, board)
        return got.yours, got.status
    if row == "Q1.3":
        got = ab.ability_boosts(card, board)
        return got.yours, got.status
    if row in ("Q1.4", "Q1.5"):
        got = pi.protected(card, board)
        return got.yours, got.status
    notes: list[str] = []
    value = sum(
        mu.link_used(lk, card, board, notes.append)[0] for lk in mi.counted_links(card)
    )
    return value, fm.worst_status(notes)


def _rows() -> list[str]:
    return [str(r["id"]) for r in qp.table()["rows"]]


@pytest.mark.parametrize("board", BOARD_NAMES)
@pytest.mark.parametrize("row", _rows())
def test_a_rows_example_reads_the_lifted_reading_times_the_condition_value(row, board):
    """The row's example card: the hand value within 5%, both sides; its status
    quick pass."""
    hand = HAND[(row, board)]
    value, status = _entry(row, EXAMPLES[row], BOARDS[board])
    lo, hi = sorted((hand * 0.95, hand * 1.05))
    assert lo < value < hi, (row, board, value, hand)
    assert status == qp.QUICK


def test_every_row_names_its_word_family_formula_and_factor():
    rows = qp.table()["rows"]
    assert [r["id"] for r in rows] == list(EXAMPLES)
    assert [r["example"] for r in rows] == [c["name"] for c in EXAMPLES.values()]
    families = {f.name for f in fm.FAMILIES}
    for r in rows:
        assert qp.word_of(r)  # the word constant exists
        assert r["family"] in families
        assert r["formula"] == qp.LIFTED
        assert r["status"] == qp.QUICK
        assert r["direction"] in ("high", "low", "either")
        assert qp.factor(r) == float(_figure("condition", "value"))


def test_the_table_is_the_scripts_byte_for_byte():
    assert hashlib.sha256(TABLE.read_bytes()).hexdigest() == TABLE_SHA256
    meta = json.loads(TABLE.read_text())["meta"]
    assert meta["sources"] == []
    assert meta["written_by"].endswith("quick_pass_table.py")


@pytest.mark.parametrize("row", _rows())
def test_a_rows_example_is_covered_by_a_quick_pass_reading(row):
    """Its coverage row: a link read with input quick pass, and its ability counted
    (class A) at its worst input, quick pass (counted apart)."""
    card = EXAMPLES[row]
    got = fm.card_row(card)
    links = [lk for h in [*got["units"], *got["keywords"]] for lk in h["links"]]
    assert any(lk["input"] == qp.QUICK for lk in links)
    abilities = ac.classify(got)
    assert any(a.cls == cv.A and a.input == qp.QUICK for a in abilities)


#: a condition the batch leaves OUT keeps its word: (card, its family's reading, word)
OUT_CASES = [
    # an untyped condition (phase's Unrecognized)
    ("Bonds of Faith", "boost", bi.CONDITIONAL_STATIC),
    # another player decides
    ("Terrapact Intimidator", "boost", bi.CONDITIONAL),
    # met on the counted cast, never at the condition value
    ("Celes, Rune Knight", "boost", bi.CONDITIONAL),
    # never met on the counted cast
    ("Rapid Augmenter", "boost", bi.CONDITIONAL),
    ("Woe Strider", "boost", bi.CONDITIONAL),
    # the card's own choice as it enters (a Siege's mode)
    ("Hollowmurk Siege", "ability", ab.CONDITIONAL),
    # a clause phase parked in the trigger
    ("Urdnan, Dromoka Warrior", "ability", ab.CONDITIONAL),
]


def _words(name: str, family: str) -> list[str]:
    card = testkit.test_card(name)
    board = BOARDS["limited"]
    if family == "ability":
        links = [lk for lk in bo.card_boost_links(card) if ab.ability_link(lk, card)]
        return [ab.link_ability_boost(lk, card, board).word for lk in links]
    return [bi.link_boosted(lk, card, board).word for lk in bi.counter_links(card)]


# invariant: these words stand on the base too; the test fails when an OUT condition
# is read IN (the mutations M7 to M12)
@pytest.mark.parametrize(("name", "family", "word"), OUT_CASES)
def test_a_condition_left_out_keeps_its_word(name, family, word):
    assert word in _words(name, family)


def test_a_parked_trigger_is_left_out():
    """Urdnan's attack trigger holds a clause phase parked (the gate ``residue``):
    the table's rows never read it (a parse gap is closed in the tree)."""
    card = testkit.test_card("Urdnan, Dromoka Warrior")
    links = [lk for lk in bo.card_boost_links(card) if "residue" in lk.gates]
    assert links
    assert not any(qp.admits(lk) for lk in links)


# invariant: the word stands on the base too; it fails when a lifted reading's own
# word is dropped (the mutation M13)
def test_a_lifted_reading_still_unsized_keeps_the_first_word():
    """Gideon Blackblade's "during your turn, ... indestructible": lifted, it is a
    noncreature's protected stay, unread; it keeps the condition's word."""
    card = testkit.test_card("Gideon Blackblade")
    parts = [
        pi.link_protected(lk, card, BOARDS["limited"])
        for lk in pr.card_protection_links(card)
    ]
    assert pi.CONDITIONAL in [p.word for p in parts]
    assert all(p.status != qp.QUICK for p in parts)


def test_the_module_holds_no_input_number_of_its_own():
    tree = ast.parse(Path(qp.__file__).read_text())
    numbers = {
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, (int, float))
        and not isinstance(n.value, bool)
    }
    assert numbers <= {0, 1}
