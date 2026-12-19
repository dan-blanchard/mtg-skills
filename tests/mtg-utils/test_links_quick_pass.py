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
#: sha256 of data/quick_pass.json as impact/quick-pass/q1/quick_pass_table_fix1.py writes it
TABLE_SHA256 = "078a3ba0df52e8a53e3485d24dc682921c2d2017ff7f34b4dce251524d83fbf7"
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
    ("Q1.5", "limited"): 2.026095,
    ("Q1.5", "brawl"): 1.756363,
    ("Q1.5", "commander"): 2.085500,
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
    "Q1.5": testkit.test_card("Bedrock Tortoise"),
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
    assert meta["written_by"].endswith("quick_pass_table_fix1.py")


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


# ── the review's rulings (G291): kinds of condition the quick pass leaves OUT ──────

#: (card, its family's entry, the kind, the word it keeps, the ability unit that
#: reads no number: class Z, not A, with no quick part), every one a real card on
#: the real boards through the family's public entry


def _unit_parts(name: str, family: str, board):
    card = testkit.test_card(name)
    if family == "protection":
        return card, pi.protected(card, board).parts
    return card, bi.boosted(card, board).parts


@pytest.mark.parametrize("board", BOARD_NAMES)
@pytest.mark.parametrize(
    ("name", "family", "kind", "word", "unit"),
    [
        (
            "Wonder",
            "boost",
            "G291.1 the source in another zone",
            bi.CONDITIONAL_STATIC,
            0,
        ),
        (
            "Brawn",
            "boost",
            "G291.1 the source in another zone",
            bi.CONDITIONAL_STATIC,
            0,
        ),
        (
            "Zealot's Conviction",
            "boost",
            "G291.2 an opponent's poison",
            bi.CONDITIONAL_STATIC,
            1,
        ),
        (
            "Syr Ginger, the Meal Ender",
            "protection",
            "G291.2 a planeswalker an opponent controls",
            pi.CONDITIONAL,
            2,
        ),
        (
            "Anya, Merciless Angel",
            "protection",
            "G291.2 the count of opponents at low life",
            pi.CONDITIONAL,
            1,
        ),
        (
            "Belladonna Took",
            "boost",
            "G291.3 a use count this turn",
            bi.CONDITIONAL,
            None,
        ),
        (
            "Ayara's Oathsworn",
            "boost",
            "G291.3 a cap on its own counters",
            bi.CONDITIONAL,
            None,
        ),
        (
            "Hunter's Blowgun",
            "boost",
            "G291.3 a static's exclusive otherwise arm",
            bi.CONDITIONAL_STATIC,
            2,
        ),
        (
            "Eater of Virtue",
            "protection",
            "G291.4 a keyword of an exiled card",
            pi.CONDITIONAL_GRANT,
            8,
        ),
        (
            "Urborg Scavengers",
            "protection",
            "G291.4 a keyword of an exiled card",
            pi.CONDITIONAL,
            6,
        ),
        ("Essence Flux", "boost", "G291.6 a creature type", qp.TYPE_MATCH, None),
        ("Righteous Valkyrie", "boost", "G291.7 +7 life", qp.HIGH_THRESHOLD, 1),
        (
            "Beastmaster Ascension",
            "boost",
            "G291.7 seven counters",
            qp.HIGH_THRESHOLD,
            1,
        ),
    ],
)
# invariant: the OUT kinds the review ruled (G291); each fails when ``admits`` takes
# its kind again (the mutations of mutations-fix1.txt)
def test_a_kind_ruled_out_keeps_its_word_holds_no_quick_part_and_is_class_z(
    name, family, kind, word, unit, board
):
    card, parts = _unit_parts(name, family, BOARDS[board])
    keyed = [p for p in parts if unit is None or p.unit == f"{card['name']}|{unit}"]
    assert word in {p.word for p in keyed}, kind
    assert all(p.status != qp.QUICK for p in keyed if p.word == word), kind
    if unit is not None:
        abilities = [a for a in ac.classify(fm.card_row(card)) if a.unit == unit]
        assert abilities
        assert all(a.cls == "Z" and a.input != qp.QUICK for a in abilities), kind


#: the cards beside them that must STAY quick: (card, what it stays beside)


@pytest.mark.parametrize("board", BOARD_NAMES)
@pytest.mark.parametrize(
    ("name", "beside"),
    [
        ("At Knifepoint", "G291.1 to .5: a DuringYourTurn static"),
        ("Tendershoot Dryad", "G291.2: the city's blessing, your own state"),
        ("Caretaker's Talent", "G291.7: a Class's last level (G291.8)"),
        ("Sylvan Advocate", "G291.7: six lands, under the bar"),
        ("Ancient Animus", "G291.6: a supertype match, not a creature type"),
    ],
)
def test_a_card_beside_the_ruled_kinds_stays_quick(name, beside, board):
    card = testkit.test_card(name)
    got = bi.boosted(card, BOARDS[board])
    assert got.status == qp.QUICK, beside
    assert got.yours > 0, beside


def test_jetmirs_nine_creature_arm_is_out_and_its_lower_arms_stay_in():
    """One card, three thresholds (three, six, nine creatures): the bar (seven) takes
    the nine OUT with the high-threshold word and leaves three and six at 0.7."""
    card = testkit.test_card("Jetmir, Nexus of Revels")
    links = {
        dict(lk.condition_reads)["threshold"]: lk
        for lk in bo.card_boost_links(card)
        if "threshold" in dict(lk.condition_reads)
    }
    assert sorted(links) == [3, 6, 9]
    assert [qp.admits(links[n]) for n in (3, 6, 9)] == [True, True, False]
    got = bi.boosted(card, BOARDS["limited"])
    assert qp.HIGH_THRESHOLD in got.words
    assert got.status == qp.QUICK


def test_the_bar_is_a_row_of_the_table_read_by_reference():
    bar = qp.table()["out"]["threshold_at_least"]
    assert bar["value"] == 7
    assert "G291.7" in bar["why"]


def test_a_static_otherwise_arm_is_read_off_the_tree():
    """Gift of Fangs' "Otherwise, -2/-2" is the static whose condition is the flip of
    its sibling's: both arms carry the exclusive arm's read (and the Vampire type's)."""
    card = testkit.test_card("Gift of Fangs")
    reads = [dict(lk.condition_reads) for lk in bo.card_boost_links(card)]
    assert all("exclusive_arm" in r and "creature_subtype" in r for r in reads)
    assert not any(qp.admits(lk) for lk in bo.card_boost_links(card))


def test_a_counted_ritual_under_a_condition_reads_its_counted_word_and_no_negative_part():
    """The Last Agni Kai's "add that much {R}" under an excess-damage condition: the
    counted word, no lifted reading (which charged the spell's {1}{R} against a count
    of 0, -0.51), no quick part, on each board."""
    card = testkit.test_card("The Last Agni Kai")
    for board in BOARD_NAMES:
        got = mu.mana_with_a_use(card, BOARDS[board])
        assert (mu.RITUAL_COUNTED, "Mana") in got.left
        assert got.yours == 0
        assert got.status != qp.QUICK
        for link in mi.counted_links(card):
            value, word = mu.link_used(link, card, BOARDS[board])
            assert (value, word) == (0.0, mu.RITUAL_COUNTED)
