"""The quick pass's table, batch Q1: the one condition value (the owner's decision 80;
ADR-0070's amendment "the quick pass: the one condition value").

One generated test a row: the row's example card through its family's public entry on
the three real boards, two-sided around a hand value (``impact/quick-pass/q1/hand.py``:
batch 0's code, no dispatcher, the card's links lifted by hand, times the one condition
value 0.7). The range (5%) excludes the lifted reading without the factor (x 1/0.7) and
the factor taken twice (x 0.7). Then the mark, the coverage row, the conditions left OUT
with their words, the pinned file and the module's numbers."""

import ast
import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import noncreature_impact as ni
from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS, BY_KIND, LIMITED, _figure
from mtg_utils._card_ir.crosswalk import reads
from mtg_utils._card_ir.mirror.runtime import MISSING, TypedMirrorNode
from mtg_utils._proof_kit import coverage as cv

TABLE = Path(qp.__file__).parents[2] / "data" / "quick_pass.json"
#: sha256 of data/quick_pass.json: batch 1's rows as fixed, then each later batch's rows
#: and `out` keys appended by tools/box/merge_quick_pass_table.py (re-pinned at each batch)
TABLE_SHA256 = "75b740b1bc6532ca47541fa41bbd9b9b55fb3c5b38a6b87a6c746c5092b40bff"
BOARD_NAMES = ("limited", "brawl", "commander")

#: (row, board) -> the hand value (hand.py's last column), its family's card entry
HAND = {
    ("Q1.1", "limited"): 0.920835,
    ("Q1.1", "brawl"): 0.887390,
    ("Q1.1", "commander"): 0.806170,
    # Lumen-Class Frigate: +1/+1 to the others at two counters, from the turn after it
    # comes on .85 of the turns (.35 on the turn itself)
    ("Q1.2", "limited"): 3.0618,
    ("Q1.2", "brawl"): 2.0290,
    ("Q1.2", "commander"): 3.7524,
    # +1/+0 and haste for all of them as it enters, x .7 for its kicker
    ("Q1.3", "limited"): 0.1069,
    ("Q1.3", "brawl"): 0.0835,
    ("Q1.3", "commander"): 0.1105,
    ("Q1.4", "limited"): 1.001326,  # the curve by size, 2026-12-24
    # each board's own cast timing, limited's worth per cast (decision 94)
    ("Q1.4", "brawl"): 0.895982,
    ("Q1.4", "commander"): 0.816137,
    # Bedrock Tortoise, "during your turn": 2.894 / 2.509 / 2.979 were it always, x .33 /
    # .32 / .33, the part of your creatures' leavings your own turn has (at .7: 2.03)
    ("Q1.5", "limited"): 0.948,
    ("Q1.5", "brawl"): 0.806,
    ("Q1.5", "commander"): 0.975,
    ("Q1.6", "limited"): -0.548944,
    ("Q1.6", "brawl"): -0.429489,
    ("Q1.6", "commander"): -0.448294,
    # Discontinuity: 4 ({2}{U}{U}) x the cast share x 0.7 (q5c/hand.py); the example was
    # Bone Picker until its condition was counted (wave1-mends)
    ("Q5.3", "limited"): 1.841924,
    ("Q5.3", "brawl"): 1.213253,
    ("Q5.3", "commander"): 1.586486,
    # Burning-Tree Emissary: its enters {R}{G} comes whether wanted or not, at the share
    # of two extra mana on its turn (.448 + .124 on turn 2, .624 + .321 on turn 4;
    # open-top-2b/hand_emissary.py), no ritual's: 1.635, 1.415 and 1.446 before
    ("Q5.4", "limited"): 0.5924,
    ("Q5.4", "brawl"): 0.5022,
    ("Q5.4", "commander"): 0.4923,
    # Vandalblast's overload: the board's artifacts a board, each opponent's (q5b/hand.py);
    # limited reads the supply's measured count, no quick pass
    ("Q5.5", "brawl"): 0.164210,
    ("Q5.5", "commander"): 1.614241,
}
#: The formulas of rows that read a figure of their own, not the lifted reading times
#: the condition value (batch Q5b: the ritual's share; the board's own count)
OWN_FORMULAS = ("ritual share", "board count")
#: each row's example card, as the table names it
EXAMPLES = {
    "Q1.1": testkit.test_card("Scavenging Ooze"),
    "Q1.2": testkit.test_card("Lumen-Class Frigate"),
    "Q1.3": testkit.test_card("Goblin Bushwhacker"),
    "Q1.4": testkit.test_card("Paradise Druid"),
    "Q1.5": testkit.test_card("Bedrock Tortoise"),
    "Q1.6": testkit.test_card("Yavimaya Bloomsage // Channel"),
    # Bolt Bend's cut is row CN.2's (G540): a creature having died is no kind held
    "Q5.3": testkit.test_card("Discontinuity"),
}
#: the example cards of rows with a figure of their own (batch Q5b: the ritual's share,
#: the board's own count): no lift, so not among the lifted rows the table test walks
OWN_EXAMPLES = {
    "Q5.4": testkit.test_card("Burning-Tree Emissary"),
    "Q5.5": testkit.test_card("Vandalblast"),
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
    if row == "Q5.3":
        own = ci.mana_saved(card, board).own_arrival
        return own.value, own.status
    if row == "Q5.5":
        theirs = ni.permanents_removed(card, board).theirs
        return theirs.kinds.total + theirs.creatures.total, theirs.status
    notes: list[str] = []
    value = sum(
        mu.link_used(lk, card, board, notes.append)[0] for lk in mi.counted_links(card)
    )
    return value, fm.worst_status(notes)


def _lifted() -> list[dict]:
    """The rows of the one formula this file tests (batch Q1's; every later
    batch's rows are tested in that batch's own file)."""
    return [r for r in qp.table()["rows"] if r["formula"] == qp.LIFTED]


def _rows() -> list[str]:
    return [str(r["id"]) for r in _lifted()]


# invariant: a row's example reads its hand value (Q5.3's new example reads on the base too)
@pytest.mark.parametrize(("row", "board"), sorted(HAND))
def test_a_rows_example_reads_the_lifted_reading_times_the_condition_value(row, board):
    """The row's example card: the hand value within 5%, both sides (a condition a file
    counts at its count in place of the one value: Q1.5); its status quick pass. Of the
    kinds' board: a card's own count holds its condition already."""
    hand = HAND[(row, board)]
    value, status = _entry(row, (EXAMPLES | OWN_EXAMPLES)[row], BY_KIND[board])
    lo, hi = sorted((hand * 0.95, hand * 1.05))
    assert lo < value < hi, (row, board, value, hand)
    assert status == qp.QUICK


def test_a_row_with_a_figure_of_its_own_names_its_formula_and_a_factor_of_one():
    """Batch Q5b's rows read a figure of their own (the ritual's share, the board's
    own count), not the lifted reading times the condition value."""
    rows = {str(r["id"]): r for r in qp.table()["rows"]}
    for row_id, card in OWN_EXAMPLES.items():
        r = rows[row_id]
        assert qp.word_of(r)  # the word constant exists
        assert r["family"] in {f.name for f in fm.FAMILIES}
        assert r["status"] == qp.QUICK
        assert r["direction"] in ("high", "low", "either")
        assert r["formula"] in OWN_FORMULAS
        assert r["factor"]["value"] == 1
        assert r["example"] == card["name"]


# invariant: batch Q1's rows as on batch 1 (the later batches' rows are tested apart)
def test_every_row_names_its_word_family_formula_and_factor():
    rows = _lifted()
    assert [r["id"] for r in rows] == list(EXAMPLES)
    assert [r["example"] for r in rows] == [c["name"] for c in EXAMPLES.values()]
    families = {f.name for f in fm.FAMILIES}
    for r in rows:
        assert qp.word_of(r)  # the word constant exists
        assert r["family"] in families
        assert r["status"] == qp.QUICK
        assert r["direction"] in ("high", "low", "either")
        assert r["formula"] == qp.LIFTED
        assert qp.factor(r) == float(_figure("condition", "value"))


def test_the_table_is_the_scripts_byte_for_byte():
    assert hashlib.sha256(TABLE.read_bytes()).hexdigest() == TABLE_SHA256
    meta = json.loads(TABLE.read_text())["meta"]
    assert meta["sources"] == []
    # one script a batch, joined by tools/box/merge_quick_pass_table.py as the rows are added
    assert all(part.endswith(".py") for part in meta["written_by"].split(" + "))


# invariant: a row's example is covered
@pytest.mark.parametrize("row", [*_rows(), *OWN_EXAMPLES])
def test_a_rows_example_is_covered_by_a_quick_pass_reading(row):
    """Its coverage row: a link read with input quick pass, and its ability counted
    (class A) at its worst input, quick pass (counted apart)."""
    card = (EXAMPLES | OWN_EXAMPLES)[row]
    got = fm.card_row(card)
    links = [lk for h in [*got["units"], *got["keywords"]] for lk in h["links"]]
    assert any(lk["input"] == qp.QUICK for lk in links)
    abilities = ac.classify(got)
    assert any(a.cls == cv.A and a.input == qp.QUICK for a in abilities)


#: a condition the batch leaves OUT keeps its word: (card, its family's reading, word)
OUT_CASES = [
    # a condition phase leaves untyped (whom its bearer fights)
    ("Sting, the Glinting Dagger", "boost", bi.CONDITIONAL_STATIC),
    # another player decides: a word of its own, which answers for nothing (the review
    # of the second round's base, finding 15)
    # met on the counted cast, never at the condition value
    ("Celes, Rune Knight", "boost", bi.CONDITIONAL),
    # never met on the counted cast
    ("Rapid Augmenter", "boost", bi.CONDITIONAL),
    ("Woe Strider", "boost", bi.CONDITIONAL),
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


# invariant: the gate as it was, shown on a card phase still parks
def test_a_parked_trigger_is_left_out():
    """The trigger of Gimli, Mournful Avenger holds a clause phase parked ("When this
    ability resolves for the third time this turn", the gate ``residue``): the table's
    rows never read it (a parse gap is closed in the tree)."""
    card = testkit.test_card("Gimli, Mournful Avenger")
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
            "Anya, Merciless Angel",
            "protection",
            "G291.2 the count of opponents at low life",
            pi.CONDITIONAL,
            1,
        ),
        (
            "Teething Wurmlet",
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
            # both arms of an "otherwise" pair are read now (G722.1): what stays out is
            # a condition the tree does not type
            "Sting, the Glinting Dagger",
            "boost",
            "a condition phase leaves untyped",
            bi.CONDITIONAL_STATIC,
            3,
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
        (
            "Sarek, Federation Ambassador",
            "boost",
            "G296.1 an earlier effect's amount above one",
            qp.EARLIER_AMOUNT,
            None,
        ),
        ("Nalia de'Arnise", "boost", "G296.2 a full party", qp.TYPE_MATCH, 0),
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


def test_sareks_abilities_hold_no_quick_input_any_more():
    """Its draw unit stays counted by the draw link (stated)."""
    card = testkit.test_card("Sarek, Federation Ambassador")
    abilities = ac.classify(fm.card_row(card))
    assert abilities
    assert all(a.input != qp.QUICK for a in abilities)


@pytest.mark.parametrize("board", BOARD_NAMES)
@pytest.mark.parametrize("name", ["Sarek, Federation Ambassador", "Nalia de'Arnise"])
def test_a_card_ruled_out_by_g296_holds_no_quick_part(name, board):
    got = bi.boosted(testkit.test_card(name), BOARDS[board])
    assert got.status != qp.QUICK
    assert all(p.status != qp.QUICK for p in got.parts)


#: the cards beside them that must STAY quick: (card, what it stays beside)


@pytest.mark.parametrize("board", BOARD_NAMES)
@pytest.mark.parametrize(
    ("name", "beside"),
    [
        ("At Knifepoint", "G291.1 to .5: a DuringYourTurn static"),
        ("Caretaker's Talent", "G291.7: a Class's last level (G291.8)"),
        ("Sylvan Advocate", "G291.7: six lands, under the bar"),
        ("Ancient Animus", "G291.6: a supertype match, not a creature type"),
        ("Coralhelm Commander", "G296.3: a level counter it pays for, as a Class's"),
    ],
)
def test_a_card_beside_the_ruled_kinds_stays_quick(name, beside, board):
    card = testkit.test_card(name)
    got = bi.boosted(card, BOARDS[board])
    assert got.status == qp.QUICK, beside
    assert got.yours > 0, beside


def test_jetmirs_nine_creature_arm_is_out_and_its_lower_arms_stay_in():
    """One card, three thresholds (three, six, nine creatures): the bar (seven) takes
    the nine OUT of the one condition value; each arm is read at the chance of that
    many creatures (batch B8: ``test_links_having.py``)."""
    card = testkit.test_card("Jetmir, Nexus of Revels")
    links = {
        dict(lk.condition_reads)["threshold"]: lk
        for lk in bo.card_boost_links(card)
        if "threshold" in dict(lk.condition_reads)
    }
    assert sorted(links) == [3, 6, 9]
    assert [qp.admits(links[n]) for n in (3, 6, 9)] == [True, True, False]
    got = bi.boosted(card, BOARDS["limited"])
    assert qp.HIGH_THRESHOLD not in got.words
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


# G296.1 / G296.2 / G296.4 on small hand-built conditions: machinery only, fictional names


def _node(tag, **fields):
    """A typed node of the mirror's own base class, tagged ``tag`` (fictional
    quantities are fine: the reads look at tags and fixed numbers only)."""
    cls = dataclasses.make_dataclass(
        tag,
        [(k, object) for k in fields],
        bases=(TypedMirrorNode,),
        namespace={"_tag": tag},
        eq=False,
        frozen=True,
    )
    return cls(**fields)


def _count(comparator, number, qty="Zorp", *, flipped=False):
    """A count of yours (``qty``) against a printed number: ``count >= number``, or
    flipped, ``number <= count``."""
    ref = _node("Ref", qty=_node(qty))
    fixed = _node("Fixed", value=number)
    lhs, rhs = (fixed, ref) if flipped else (ref, fixed)
    return _node("QuantityCheck", comparator=comparator, lhs=lhs, rhs=rhs)


def _thresholds(cond):
    return sorted(
        n for k, n in reads.condition_reads(cond) if k == reads.COND_THRESHOLD
    )


def test_a_strict_greater_than_is_a_bar_of_one_more():
    assert _thresholds(_count("GT", 6)) == [7]
    assert _thresholds(_count("GE", 6)) == [6]
    assert _thresholds(_count("EQ", 6)) == [6]


def test_a_strict_less_than_with_the_number_on_the_left_is_a_bar_of_one_more():
    assert _thresholds(_count("LT", 6, flipped=True)) == [7]
    assert _thresholds(_count("LE", 6, flipped=True)) == [6]


def test_an_or_of_thresholds_takes_its_lowest_arm():
    cond = _node("Or", conditions=[_count("GE", 9), _count("GE", 3), _count("GE", 5)])
    assert _thresholds(cond) == [3]
    both = _node("And", conditions=[_count("GE", 9), _count("GE", 3)])
    assert _thresholds(both) == [3, 9]


def test_an_or_with_an_arm_of_no_threshold_has_none():
    cond = _node("Or", conditions=[_count("GE", 9), _node("IsMonarch")])
    assert _thresholds(cond) == []


def test_a_threshold_under_a_not_is_not_a_bar():
    assert _thresholds(_node("Not", condition=_count("GE", 7))) == []
    counters = _node("HasCounters", minimum=9, maximum=MISSING)
    assert _thresholds(counters) == [9]
    assert _thresholds(_node("Not", condition=counters)) == []


def test_an_earlier_effects_amount_above_one_is_out_and_one_or_less_is_not():
    kinds = lambda cond: {k for k, _n in reads.condition_reads(cond)}  # noqa: E731
    above = _count("GE", 3, "PreviousEffectAmount")
    assert reads.COND_EARLIER_AMOUNT in kinds(above)
    assert reads.COND_EARLIER_AMOUNT in kinds(_count("GT", 1, "PreviousEffectAmount"))
    assert reads.COND_EARLIER_AMOUNT in kinds(
        _count("LE", 3, "PreviousEffectAmount", flipped=True)
    )
    if_you_do = _count("GE", 1, "PreviousEffectAmount")
    assert kinds(if_you_do) == {reads.COND_THRESHOLD}
    assert kinds(_count("GE", 3, "Zorp")) == {reads.COND_THRESHOLD}


def test_a_full_party_is_out_and_a_smaller_party_is_not():
    kinds = lambda cond: {k for k, _n in reads.condition_reads(cond)}  # noqa: E731
    assert kinds(_count("GE", len(reads.PARTY_TYPES), "PartySize")) == {
        reads.COND_FULL_PARTY
    }
    assert kinds(_count("GE", 2, "PartySize")) == {reads.COND_THRESHOLD}


def test_the_new_kinds_are_keys_of_the_tables_out_block_with_their_whys():
    out = qp.table()["out"]
    assert "G296.1" in out[reads.COND_EARLIER_AMOUNT]
    assert "CR 700.8" in out[reads.COND_FULL_PARTY]


def test_a_row_is_found_by_its_word_or_by_its_id_and_only_a_lifted_row_is_reread():
    """The table's rows of several batches under one dispatcher: a row whose
    (family, word) no other row shares is found by ``row_for`` whatever its
    formula (the arrivals rows); rows that share a word are found by id alone (the
    uses by rule); and ``reread`` applies only the rows that lift a condition."""
    rows = qp.table()["rows"]
    keys = [(str(r["family"]), qp.word_of(r)) for r in rows]
    shared = [r for r, k in zip(rows, keys, strict=True) if keys.count(k) > 1]
    alone = [r for r, k in zip(rows, keys, strict=True) if keys.count(k) == 1]
    assert shared, "the uses by rule share a word"
    assert [r for r in alone if not r.get("lift")], "a row with no lift"
    for r, k in zip(rows, keys, strict=True):
        assert qp.row(str(r["id"])) is r
        assert (qp.row_for(*k) is r) == (keys.count(k) == 1), r["id"]
    for r in alone:
        if r.get("lift"):
            continue
        family, word = str(r["family"]), qp.word_of(r)
        assert qp.reread(family, word, object(), lambda link: link) is None, r["id"]


def test_a_lifted_row_shares_its_word_with_no_other():
    # invariant: `_by_word` finds neither of two rows under one word, so a new row
    # under a lifted row's word would switch the lifted one off without a sound
    rows = qp.table()["rows"]
    keys = [(r["family"], qp.word_of(r)) for r in rows]
    shared = [
        r["id"]
        for r, k in zip(rows, keys, strict=True)
        if r.get("lift") and keys.count(k) > 1
    ]
    assert not shared, shared


def test_the_ladder_stands_in_steps_below_the_condition_value():
    """A condition nobody counts, plainly rarer than the one condition value: stated in
    steps, each with the counted conditions beside it (ruling G717)."""
    steps = [qp.step(name) for name in ("seldom", "sometimes", "even")]
    assert steps == sorted(steps)
    assert steps[-1] < LIMITED.conditional
    assert all(
        qp.table()["ladder"][name]["beside"] for name in ("seldom", "sometimes", "even")
    )


def test_a_row_on_the_ladder_names_the_condition_it_is_like():
    for row in qp.table()["rows"]:
        if "step" in (row["factor"] or {}):
            assert qp.factor(row) == qp.step(row["factor"]["step"])
            assert "like" in row["why"], row["id"]
