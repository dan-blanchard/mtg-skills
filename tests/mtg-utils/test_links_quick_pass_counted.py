"""The quick pass's counted boosts, batch Q6a (the owner's decisions 81, 29, 77 and 88;
ADR-0070's amendment "the quick pass: counted boosts"). A boost whose amount is a count
the board carries reads the family's own reading at each level of that count, weighted
by the level's share over the turns it is read on, QUICK PASS (row Q6.1). Each reading
through the public entry on real cards and the three real boards, two-sided around a
hand value (``impact/quick-pass/q6a/hand.py``, run on the base's code with none of this
batch's functions: the base's ``link_boosted`` at fixed amounts mixed by levels built
by hand from the Board's own fields). The 5% range excludes the neighbouring wrong
readings named beside each case."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BOARDS

BOARD_NAMES = ("limited", "brawl", "commander")


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.95, hand * 1.05))
    return lo < value < hi


def _counted(name: str) -> tuple[dict, bo.BoostLink]:
    card = testkit.test_card(name)
    link = next(
        lk
        for lk in bo.card_boost_links(card)
        if lk.amount == "counted" and lk.verb == "Continuous"
    )
    return card, link


#: card -> (counts, count_per, hand value per board: hand.txt), points of win chance
POINTS = {
    # your lands at their mean between the two levels around it, an Equipment's turns
    # out: excludes the level floored (about 3% lower) and the count read as 1
    "Blackblade Reforged": (
        "lands",
        (1, 1),
        (8.224456, 6.590386, 11.654163),
    ),  # the step on the same creature, 2026-12-25
    # each OTHER creature you control (the spread given one, one fewer): excludes the
    # card itself counted (about x1.27 on limited)
    "Leonardo, Big Brother": (
        "creatures:others",
        (1, 0),
        (1.006661, 0.829361, 0.912036),  # the step on the same creature, 2026-12-25
    ),
    # your Forests: your lands x 0.6 / its one colour, an Aura's arrival turns:
    # excludes every land counted (x1.6 the level)
    "Blanchwood Armor": (
        "basic:Forest",
        (1, 1),
        (2.719429, 2.224318, 3.118376),
    ),  # the step on the same creature, 2026-12-25
}


# invariant: the base already names these counts; only their figures move
@pytest.mark.parametrize("name", sorted(POINTS))
def test_a_counted_boost_names_what_it_counts(name: str) -> None:
    counts, per, _hand = POINTS[name]
    _card, link = _counted(name)
    assert (link.counts, link.count_per) == (counts, per)


@pytest.mark.parametrize("name", sorted(POINTS))
@pytest.mark.parametrize("i", range(len(BOARD_NAMES)))
def test_a_counted_boost_reads_the_count_the_board_carries(name: str, i: int) -> None:
    card, link = _counted(name)
    got = bi.link_boosted(link, card, BOARDS[BOARD_NAMES[i]])
    assert _between(got.value, POINTS[name][2][i])
    assert got.status == qp.QUICK
    assert (bi.COUNT_ROW, qp.QUICK) in got.inputs
    assert (bi.COUNT_LEVELS, bi.STATED) in got.inputs


def test_a_count_with_a_spread_is_not_read_at_its_mean() -> None:
    card, link = _counted("Leonardo, Big Brother")
    assert (bi.COUNT_AT_MEAN, bi.STATED) not in bi.link_boosted(
        link, card, BOARDS["limited"]
    ).inputs
    card, link = _counted("Blackblade Reforged")
    assert (bi.COUNT_AT_MEAN, bi.STATED) in bi.link_boosted(
        link, card, BOARDS["limited"]
    ).inputs


# invariant: the equip ability and the static are one worth, whatever the count
def test_an_equipment_mirrors_its_counted_static_once() -> None:
    card = testkit.test_card("Blackblade Reforged")
    got = bi.boosted(card, BOARDS["limited"])
    assert _between(got.yours, POINTS["Blackblade Reforged"][2][0])


def test_counted_counters_that_are_its_size_are_the_bodys() -> None:
    # Wildgrowth Archaic, a 0/0 that enters with counters by converge: its own size
    card = testkit.test_card("Wildgrowth Archaic")
    words = {p.word for p in bi.boosted(card, BOARDS["limited"]).parts}
    assert bi.ITS_BODY in words
    assert bi.COUNTED_WORD not in words


# the permanent cards in your graveyard are counted by turn since slice counts-tail
# (data/graveyard_levels.json), so its ability reads a figure
def test_a_count_of_a_graveyards_permanents_is_read() -> None:
    card = testkit.test_card("Gran Pulse Ochu")
    link = next(lk for lk in bo.card_boost_links(card) if lk.amount == "counted")
    assert link.counts == "graveyard:yours:permanent"
    assert ab.link_ability_boost(link, card, BOARDS["limited"]).value > 0


# the fix round's tests (one for each mutation of the review that survived)
def test_a_one_turn_counted_boost_reads_no_figure() -> None:
    # Craterhoof Behemoth: its pump is for one turn; read at each level as a static it
    # would read 5.35 on limited
    got = bi.boosted(testkit.test_card("Craterhoof Behemoth"), BOARDS["limited"])
    assert got.yours == 0.0
    assert bo.ONE_TURN_WORD in {p.word for p in got.parts}


def test_a_counted_boost_under_a_condition_is_never_read_without_it() -> None:
    # Sardian Cliffstomper asks four Mountains: x .7 four times (packet-boosts-1, rows
    # R2B.G2 and R2B.G3)
    got = bi.boosted(testkit.test_card("Sardian Cliffstomper"), BOARDS["limited"])
    assert 0.307 <= got.yours <= 0.375  # the step on the same creature, 2026-12-25
    assert got.status == "quick pass"


def test_a_count_of_one_creature_type_reads_the_kinds_own_count() -> None:
    # Voja, Jaws of the Conclave counts your Elves and Wolves: well under the 2.38 of
    # half your creatures (batch B8c)
    got = bi.boosted(testkit.test_card("Voja, Jaws of the Conclave"), BOARDS["limited"])
    assert 0.1 < got.yours < 1


@pytest.mark.parametrize("i", range(len(BOARD_NAMES)))
def test_a_plain_creature_count_is_read_level_by_level_not_at_the_mean(i: int) -> None:
    # Horn of Valhalla: each level of the count at its own step, never the mean's
    hand = (4.336406, 2.777549, 5.284617)[i]  # cast for {1}{W}, not its spell's {X} too
    card, link = _counted("Horn of Valhalla")
    got = bi.link_boosted(link, card, BOARDS[BOARD_NAMES[i]])
    assert hand * 0.99 < got.value < hand * 1.01
