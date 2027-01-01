"""The quick pass, batch Q5b (ADR-0070's amendment "the quick pass: one-shot mana and
sweeps"): one-shot mana a permanent adds read at the ritual's pooled share (row Q5.4,
``mana_use.reads_as_a_ritual``), and a sweep of the opponents' artifacts, enchantments
or lands on Brawl and Commander read off the board's own count (row Q5.5,
``noncreature_impact._board_sweep``). Real cards through the public entries on the
real boards, two-sided around ``~/mtg/tuner-work/cause-graph/impact/quick-pass/q5b/
hand.py`` (the base's timing, the shares and counts typed off the pinned data by
hand, no call of the new code)."""

import ast
from pathlib import Path

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import noncreature_impact as ni
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS

#: (card, board) -> hand.py's value of the card's mana that had a use (row Q5.4)
MANA_HAND = {
    # its own enters, {R}{G}: net 2 (ONE mana that comes as a creature enters, asked by
    # nothing, reads no ritual's share: ``test_links_open_top_2b.py``)
    ("Burning-Tree Emissary", "limited"): 1.634778,
    ("Burning-Tree Emissary", "brawl"): 1.414689,
    ("Burning-Tree Emissary", "commander"): 1.446492,
    # a creature that sacrifices itself: net 1
    ("Goldhound", "limited"): 0.648340,
    ("Goldhound", "brawl"): 0.607643,
    ("Goldhound", "commander"): 0.622545,
    # (a Saga's later chapter comes wanted or not and reads no ritual's share:
    # ``test_links_judged_prices.py``)
    # a beginning-of-phase trigger, each mode once
    # (limited: its steps were logged on .892 copies cast, .936 of them of use)
    ("Zuko, Conflicted", "limited"): 0.835,
    ("Zuko, Conflicted", "brawl"): 0.536006,
    ("Zuko, Conflicted", "commander"): 0.559972,
    # returned to its owner's hand: net 2
    ("Grinning Ignus", "limited"): 1.163925,
    ("Grinning Ignus", "brawl"): 0.911086,
    ("Grinning Ignus", "commander"): 0.986304,
    # net 3, read to the ritual's measured net 2
    ("Lotus Bloom", "limited"): 1.488598,
    ("Lotus Bloom", "brawl"): 1.715252,
    ("Lotus Bloom", "commander"): 1.757924,
}

#: (card, board) -> hand.py's opposing permanents removed (row Q5.5)
SWEEP_HAND = {
    ("Vandalblast", "brawl"): 0.164210,
    ("Vandalblast", "commander"): 1.614241,
    ("Fade from History", "brawl"): 0.293881,
    ("Fade from History", "commander"): 2.072993,
    ("Armageddon", "brawl"): 2.712523,
    ("Armageddon", "commander"): 9.415405,
    ("Shatterstorm", "brawl"): 0.182552,
    ("Shatterstorm", "commander"): 1.708067,
    ("Druid of Purification", "brawl"): 0.289344,
    ("Druid of Purification", "commander"): 1.846016,
}


def _near(value: float, hand: float) -> bool:
    """Within 2% of the hand value, both sides: excludes the table's share in place
    of the ritual's, a share of 1, the whole net past the ritual's measured 2, and a
    count not shared over the opponents."""
    lo, hi = sorted((hand * 0.98, hand * 1.02))
    return lo < value < hi


# invariant: mana wanted when it is made keeps the ritual's share; the Saga went out
@pytest.mark.parametrize(("name", "board"), sorted(MANA_HAND))
def test_one_shot_mana_reads_the_ritual_share(name, board):
    got = mu.mana_with_a_use(testkit.test_card(name), BOARDS[board])
    assert _near(got.yours, MANA_HAND[(name, board)]), got.yours
    assert got.status == qp.QUICK
    assert mu.ONE_SHOT not in {word for word, _verb in got.left}


@pytest.mark.parametrize(
    "name",
    [
        # an activated ability that keeps its permanent (a repeatable ability the
        # link reads once)
        "Basalt Monolith",
        "Cryptolith Fragment // Aurora of Emrakul",
        # a back face
        "Ojer Axonil, Deepest Might // Temple of Power",
    ],
)
def test_the_kinds_left_out_keep_the_word(name):
    card = testkit.test_card(name)
    for board in BOARDS.values():
        got = mu.mana_with_a_use(card, board)
        assert mu.ONE_SHOT in {word for word, _verb in got.left}
        assert got.status != qp.QUICK
    assert not any(mu.reads_as_a_ritual(lk) for lk in mi.counted_links(card))


@pytest.mark.parametrize(
    "name",
    [
        # a counted amount (R1): its sacrificed ability adds as many as a count
        "Glittering Stockpile",
        # a spell's delayed "whenever you tap a Mountain, add" repeats (F1): a
        # delayed trigger is no once-trigger
        "Pyre Rhymer // Molten Tide",
        "High Tide",
    ],
)
def test_a_counted_or_repeating_one_shot_keeps_the_word(name):
    card = testkit.test_card(name)
    for board in BOARDS.values():
        got = mu.mana_with_a_use(card, board)
        assert got.status != qp.QUICK
        assert mu.ONE_SHOT in {word for word, _verb in got.left}
    assert any(mu.link_word(lk) == mu.ONE_SHOT for lk in mi.counted_links(card))
    assert not any(mu.reads_as_a_ritual(lk) for lk in mi.counted_links(card))


# invariant: the grant kept its word on the base too; the slice must not read it
def test_a_granted_one_shot_is_the_token_stocks_alone():
    """Goldspan Dragon's granted "Sacrifice: add two" raises its Treasures' own mana:
    the stock reads the Treasures; the grant keeps the word, so no mana is read twice
    (the stock reading, stated: .926 Treasures, .249 of them as a spell is aimed at it,
    at .515 of a mana each)."""
    card = testkit.test_card("Goldspan Dragon")
    got = mu.mana_with_a_use(card, BOARDS["limited"])
    assert _near(got.yours, 0.496926), got.yours  # from the code
    assert got.status == "stated"
    assert mu.ONE_SHOT in {word for word, _verb in got.left}


@pytest.mark.parametrize(
    "name",
    [
        "Goldspan Dragon",
        "Lotus Petal",
        "Goldhound",
        "Lotus Bloom",
        "Burning-Tree Emissary",
    ],
)
def test_no_mana_is_read_by_both_the_stock_and_the_ritual(name):
    links = mi.counted_links(testkit.test_card(name))
    stock = {id(lk) for lk in links if mi.holds_itself(lk)}
    ritual = {id(lk) for lk in links if mu.reads_as_a_ritual(lk)}
    assert not stock & ritual


# invariant: combat-only mana is on the no-value list, as on the base
def test_combat_only_mana_keeps_its_word_beside_a_read_chapter():
    got = mu.mana_with_a_use(
        testkit.test_card("The Legend of Roku // Avatar Roku"), BOARDS["limited"]
    )
    assert mu.COMBAT in {word for word, _verb in got.left}


@pytest.mark.parametrize(("name", "board"), sorted(SWEEP_HAND))
def test_a_sweep_reads_the_boards_count_of_their_permanents(name, board):
    got = ni.permanents_removed(testkit.test_card(name), BOARDS[board])
    theirs = got.theirs.kinds.total + got.theirs.creatures.total
    assert _near(theirs, SWEEP_HAND[(name, board)]), theirs
    assert got.theirs.status == qp.QUICK
    assert ni.SWEEP_QUICK in got.theirs.words
    if name != "Vandalblast":  # its single-target mode's share is a floor
        assert ni.FLOOR not in got.theirs.words


# invariant: these stay unsized; Decree has a test of its own
@pytest.mark.parametrize(
    ("name", "board"),
    [
        # a narrowed kind (R3): nonbasic lands have no board count
        ("Ruination", "commander"),
        ("Ruination", "brawl"),
        # each player keeps a choice (F2): Planetary Annihilation's six lands
        ("Planetary Annihilation", "commander"),
        ("Planetary Annihilation", "brawl"),
    ],
)
def test_a_sweep_the_board_count_does_not_fit_stays_unsized(name, board):
    got = ni.permanents_removed(testkit.test_card(name), BOARDS[board])
    assert got.theirs.kinds.land == 0
    assert ni.SWEEP_UNSIZED in got.theirs.words


@pytest.mark.parametrize("board", ["brawl", "commander"])
def test_a_spells_own_land_sweep_is_counted_beside_its_cycled_one(board):
    """Decree of Annihilation: the spell exiles all lands (the board's own count,
    beside the creatures); the cycling trigger's repeating sweep stays unsized."""
    got = ni.permanents_removed(
        testkit.test_card("Decree of Annihilation"), BOARDS[board]
    )
    assert got.theirs.kinds.land > 1
    assert ni.SWEEP_UNSIZED in got.theirs.words


# invariant: your side read nothing on the base either; the slice keeps it apart
@pytest.mark.parametrize("name", ["Shatterstorm", "Armageddon", "Fade from History"])
@pytest.mark.parametrize("board", ["brawl", "commander"])
def test_your_side_of_a_symmetric_sweep_stays_unsized(name, board):
    got = ni.permanents_removed(testkit.test_card(name), BOARDS[board])
    assert got.yours.kinds.total + got.yours.creatures.total == 0


# invariant: limited reads the supply's measured count, as on the base
def test_limited_keeps_the_supplys_count():
    got = ni.permanents_removed(testkit.test_card("Shatterstorm"), BOARDS["limited"])
    assert _near(got.theirs.kinds.artifact, 0.192434)
    assert got.theirs.status == "stated"
    assert ni.SWEEP_QUICK not in got.theirs.words


# invariant: the registry and the coverage readers alone read the mana number (and
# the slice kit's pre-review), as on the base: no lane, row or swap
def test_nothing_the_tuner_reads_reads_mana_that_had_a_use():
    src = Path(mu.__file__).parents[2]
    readers = set()
    for path in src.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                names = {a.name for a in node.names}
                if node.module.endswith("links.mana_use") or (
                    node.module.endswith("_analysis.links") and "mana_use" in names
                ):
                    readers.add(path.relative_to(src).as_posix())
    # the cost number reads the share for a saving (decision 114), itself read by the
    # registry alone
    assert readers <= {
        "_analysis/links/families.py",
        "_analysis/links/ability_classes.py",
        # the turns on which a Vehicle taps for its own mana: it is not crewed then
        "_analysis/links/body_presence.py",
        "_analysis/links/cost_impact.py",
        # the learned lines' amounts (the refit's export alone calls it)
        "_analysis/links/learned.py",
        # a life paid for mana some spells alone take is paid where it is spent
        "_analysis/links/life_impact.py",
        # the readout's words of which way a figure errs, which change none
        "_analysis/links/errs.py",
        # a payment for mana is paid as often as the mana had a use (the readout's)
        "_analysis/links/paid.py",
        "_slice_kit/prereview.py",
    }, readers
