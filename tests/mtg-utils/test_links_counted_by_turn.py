"""Batch B8c: a condition read turn by turn, and boosts that count what you have (ADR-0070's
amendment "a condition turn by turn, and counted boosts"). The figures are worked by hand
from the pinned rents, the turns out and the counted shares (the order's table), never
from the reading under test; 0.95 is the family's own delivered share of a static."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import having
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._analysis.links.impact import (
    BRAWL,
    LIMITED,
    printed_value,
    stays_as,
    turn_weights,
)

DELIVERED = 0.95


def _counted(name):
    card = testkit.test_card(name)
    links = [lk for lk in bo.card_boost_links(card) if lk.amount == "counted"]
    # an equip's own link repeats its static's amount and names no count
    return card, next((lk for lk in links if lk.counts), links[0])


@pytest.mark.parametrize(
    ("name", "board", "by_hand"),
    [
        ("Sylvan Advocate", LIMITED, 2.3579),
        ("Sylvan Advocate", BRAWL, 2.0262),
        # the medium body's rent over the small one's on each turn out, at the share of
        # average decks of the asking sets that hold an artifact then (.31 .47 .59 .66
        # .71 on own turns 2 to 6; two of them .03 .13 .24 .33 .39)
        ("Inventor's Apprentice", LIMITED, 2.8610),
        ("Inventor's Apprentice", BRAWL, 2.4981),
        ("Gaelicat", LIMITED, 1.6650),  # from the code
        ("Gaelicat", BRAWL, 1.4540),
    ],
)
def test_each_turns_worth_takes_that_turns_chance(name, board, by_hand):
    got = bi.boosted(testkit.test_card(name), board)
    assert got.yours == pytest.approx(DELIVERED * by_hand, rel=0.002)
    assert got.status == qp.QUICK


def test_a_condition_met_late_misses_the_early_turns():
    """Six lands: on turns 2 and 3 it never holds. Those turns are worth something too
    (a bigger boost is never worth less than none, G518 (a)), so the figure stays well
    under the boost always held, though above its flat share of it: the late turns
    rent more."""
    card = testkit.test_card("Sylvan Advocate")
    link = next(lk for lk in bo.card_boost_links(card) if lk.asks)
    held = bi.holding(link, card, LIMITED)
    rows = turn_weights(printed_value(card), LIMITED, stays_as(card))
    share = sum(w * held(t) for t, w in rows) / sum(w for _t, w in rows)
    always = bi.link_boosted(qp.lifted(link), card, LIMITED).value
    assert held(3) < 0.001
    assert held(6) > 0.4
    got = bi.link_boosted(link, card, LIMITED).value
    assert 1.2 * share * always < got < 0.6 * always


@pytest.mark.parametrize(
    ("name", "counts", "per"),
    [
        ("Cranial Ram", "yours:Type:Artifact", (1, 0)),
        ("Ethereal Armor", "yours:Type:Enchantment", (1, 1)),
        ("Iron Man, Master of Machines", "yours:others:Type:Artifact", (1, 0)),
        ("Adelbert Steiner", "yours:Subtype:Equipment", (1, 1)),
        ("Wight of the Reliquary", "buried:Creature", (1, 1)),
        ("Sunbathing Rootwalla", "n:basic_types", (1, 1)),
        # counted since slice counts-tail: a Gate, a graveyard's permanent cards
        ("Gatebreaker Ram", "yours:Subtype:Gate", (1, 1)),
        ("Gran Pulse Ochu", "graveyard:yours:permanent", (1, 1)),
    ],
)
def test_what_a_boost_counts(name, counts, per):
    _card, link = _counted(name)
    assert (link.counts, link.count_per) == (counts, per)


# invariant: a count no file holds names nothing: one name is no kind
@pytest.mark.parametrize("name", ["Relentless Rats"])
def test_a_count_no_file_holds_names_nothing(name):
    _card, link = _counted(name)
    assert (link.counts, link.count_per) == ("", (0, 0))


@pytest.mark.parametrize(
    ("board", "want"), [(LIMITED, 4.1360), (BRAWL, 3.6296)]
)  # from the code
def test_a_count_of_n_is_the_band_step_of_n(board, want):
    """Wight of the Reliquary: each number of creature cards in your graveyard at its
    share of each turn, the 2/2 body's step to that size; never N steps of one."""
    card, _link = _counted("Wight of the Reliquary")
    body = card_body(card)

    def step(n, turn):
        # never below a smaller size's (G518 (a)): the most any size on the way rents
        after = max(
            bp.rent(bi.SIDE, bp.kind_of(bi.grown_body(body, 1, (k, k))), turn)
            for k in range(n + 1)
        )
        return after - bp.rent(bi.SIDE, bp.kind_of(body), turn)

    rows = turn_weights(printed_value(card), board, stays_as(card))
    each = [(w * p, n, t) for t, w in rows for n, p in having.buried(t)]
    by_hand = DELIVERED * sum(x * step(n, t) for x, n, t in each)
    ones = DELIVERED * sum(x * n * step(1, t) for x, n, t in each)
    got = bi.boosted(card, board).yours
    assert got == pytest.approx(by_hand, rel=1e-6)
    assert got == pytest.approx(want, abs=0.001)
    assert abs(got - ones) > 0.1


def test_the_card_counts_itself_where_its_text_does_not_say_other():
    ram, link = _counted("Cranial Ram")
    armor, aura = _counted("Ethereal Armor")
    for card, lk in ((ram, link), (armor, aura)):
        levels = dict(bi._levels_on(lk, card, LIMITED, 5))
        assert levels[0] == pytest.approx(0, abs=1e-9)
        assert sum(levels.values()) == pytest.approx(1)
    iron, others = _counted("Iron Man, Master of Machines")
    assert dict(bi._levels_on(others, iron, LIMITED, 5))[0] > 0.4


def test_beside_its_sisters_of_a_fixed_size():
    """Cranial Ram (+X/+1, X at least the Ram) stands between Bonesplitter's +2/+0 and
    an Equipment that gives +3/+1 on every turn."""
    ram, link = _counted("Cranial Ram")
    got = bi.link_boosted(link, ram, LIMITED).value
    three = bi.link_boosted(bi.at_level(link, 3), ram, LIMITED).value
    assert (bi.at_level(link, 3).power, bi.at_level(link, 3).toughness) == (3, 1)
    plain = bi.boosted(testkit.test_card("Bonesplitter"), LIMITED).yours
    assert plain < got < three


def test_a_one_turn_boost_reads_its_count():
    """Sunbathing Rootwalla: the basic land types counted in its own set. Two types and
    more read one band, one type under half of it, and one is all you have on 1 to 3 of
    100 turns the ability is used: half a hundredth to a hundredth and a half less."""
    card, link = _counted("Sunbathing Rootwalla")
    got = ab.link_ability_boost(link, card, LIMITED)
    one, two = (ab.link_ability_boost(link, card, LIMITED, level=n) for n in (1, 2))
    assert 0 < one.value < 0.5 * two.value
    assert 0.985 * two.value < got.value < 0.997 * two.value
    assert got.asked == pytest.approx(two.asked, rel=1e-3)
    assert (bi.COUNT_ROW, qp.QUICK) in got.inputs


def test_a_one_turn_count_is_read_on_its_own_turns():
    """Slumbering Keepguard counts your enchantments: the levels' own turns, below the
    boost as if one were always there."""
    card, link = _counted("Slumbering Keepguard")
    got = ab.link_ability_boost(link, card, LIMITED).value
    parts = [ab.link_ability_boost(link, card, LIMITED, level=n) for n in (1, 4)]
    assert 0 < got < parts[1].value
    late = ab.link_ability_boost(
        link, card, LIMITED, level=4, when=lambda t: float(t > 5)
    )
    assert 0 < late.value < parts[1].value


# invariant: a loss of size is an opposing body's, read by nothing yet
def test_a_shrink_by_a_count_stays_unread():
    card = testkit.test_card("Bloodtithe Harvester")
    link = next(lk for lk in bo.card_boost_links(card) if lk.amount == "counted")
    assert link.counts == ""
    assert ab.link_ability_boost(link, card, LIMITED).value == 0


def test_a_level_asks_for_its_own_turns_alone():
    card, link = _counted("Adelbert Steiner")
    fixed = bi.at_level(link, 1)
    whole = bi.link_boosted(fixed, card, LIMITED).value
    none = bi.link_boosted(fixed, card, LIMITED, lambda _t: 0.0)
    half = bi.link_boosted(fixed, card, LIMITED, lambda _t: 0.5)
    assert (none.value, half.value) == (0, pytest.approx(whole / 2))
    assert replace(fixed, counts="x").power == 1


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_condition_is_never_worth_more_than_the_boost_always_held(board):
    """Sylvan Advocate: six lands come late. No turn's step is below 0 (G518 (a)), so
    its turns add up to less than every turn's: no cap is needed."""
    card = testkit.test_card("Sylvan Advocate")
    link = next(lk for lk in bo.card_boost_links(card) if lk.asks)
    always = bi.link_boosted(qp.lifted(link), card, board).value
    got = bi.link_boosted(link, card, board)
    assert 0 < got.value < always


# invariant: a level keeps its own turns; guards the removal of the cap
def test_a_level_keeps_its_own_turns_of_a_count():
    """Heartlash Cinder on Brawl: each level of a count keeps
    its share of turns, never the whole stay's."""
    card = testkit.test_card("Heartlash Cinder")
    assert ab.ability_boosts(card, BRAWL).yours == pytest.approx(0.218, abs=5e-4)


# invariant: the base counts no shrink either; guards the slice's new read
def test_a_negative_multiple_names_no_count():
    """Quag Sickness ("-1/-1 for each Swamp you control"): a shrink, not a boost of -1."""
    _card, link = _counted("Quag Sickness")
    assert (link.counts, link.count_per) == ("", (0, 0))


# invariant: the base counts no kind of permanent; guards the slice's new read
def test_equipped_creatures_are_not_your_creatures():
    """Jor Kadeen counts the EQUIPPED creatures you control: no file does."""
    card, link = _counted("Jor Kadeen, First Goldwarden")
    assert link.counts == ""
    assert ab.link_ability_boost(link, card, LIMITED).value == 0


def test_lands_are_read_at_their_counted_spread():
    card, link = _counted("Blackblade Reforged")
    row = having.turn_counts()["lands"]["6"]
    levels = dict(bi._levels_on(link, card, LIMITED, 6))
    assert levels[6] == pytest.approx(row[5] - row[6])
    assert levels[4] == pytest.approx(row[3] - row[4])


def test_two_counters_for_each_are_two_a_level():
    _card, link = _counted("Voja, Jaws of the Conclave")
    assert bi.at_level(link, 2).count == 2
    assert bi.at_level(replace(link, count_per=(2, 2)), 2).count == 4
