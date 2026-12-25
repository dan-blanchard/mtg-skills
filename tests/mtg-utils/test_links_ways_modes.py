"""A card with more ways to cast it than two: modes that each ask a cost, two kickers, a
cost paid any number of times, overload (``links/ways.card_casts``, ``best_ways``).
Figures by hand: ``impact/ways-more-2/hand.txt``."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import counter_impact, ways
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._card_ir import paid_costs as pc


def _card(name: str) -> dict:
    testkit.test_phase_records(name)
    return testkit.test_card(name)


def _figure(name: str, family: str, part: str, board: im.Board = im.LIMITED) -> float:
    return sum(
        f.value
        for row in vr.card_readout(_card(name), board).families
        if row.family == family
        for f in row.figures
        if f.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "limited", "brawl"),
    [
        # one mode is a card of its mana: 4 damage for three, a kill for four
        ("Explosive Derailment", "removal", "theirs", 0.681, 0.505),
        ("Unfortunate Accident", "removal", "theirs", 0.684, 0.474),
        ("Smuggler's Surprise", "arrivals", "yours creature", 1.250, 0.823),
        # 2 damage for one, 4 on the casts that pay four, 8 on those that pay seven.
        # Limited: its 8 damage alone reads more than that mix (0.595), the floor
        ("Thunder Magic", "removal", "theirs", 0.659, 0.511),
        # one creature for two, each of them on the casts that pay seven: the sweep
        # alone reads more than the mix (0.779, 0.586), the floor
        # the overload timed as a sweep (1.383, 0.984), and a return to hand: the
        # share away (.56, .54) of it
        ("Cyclonic Rift", "removal", "theirs", 0.773, 0.528),
    ],
)
def test_each_way_is_a_card_of_its_mana(
    name: str, family: str, part: str, limited: float, brawl: float
) -> None:
    assert _figure(name, family, part) == pytest.approx(limited, rel=0.02)
    assert _figure(name, family, part, im.BRAWL) == pytest.approx(brawl, rel=0.02)


# invariant: escalate asks nothing for the first mode, and each option is its own
def test_a_mode_at_the_printed_cost_does_not_move() -> None:
    assert _figure("Collective Defiance", "removal", "theirs") == pytest.approx(
        0.681, rel=0.01
    )


def test_a_dearer_way_never_lowers_a_card() -> None:
    """The first way alone, then one payment more: worth at least as much."""
    for name in ("Thunder Magic", "Fire Magic", "Cyclonic Rift", "Damn"):
        card = _card(name)
        first = ways.card_casts(card)[0]
        for board in (im.LIMITED, im.BRAWL):
            alone = im.impact(*ways.cast_on(card, board, first, first), "theirs")[0]
            assert im.impact(card, board, "theirs")[0] > alone


def test_the_ways_share_out_each_turns_casts() -> None:
    card = _card("Thunder Magic")
    reach = im.LIMITED.reaches
    whole = dict(im.LIMITED.arrival.turns(1, reach, "removal"))
    split: dict[int, float] = {}
    parts = ways.best_ways(card, im.LIMITED, lambda c, b: im.impact(c, b, "theirs")[0])
    assert len(parts) == 3
    for _way, board in parts:
        for turn, share in board.arrival.turns(1, reach, "removal"):
            split[turn] = split.get(turn, 0) + share
    assert split == pytest.approx(whole)


def test_a_cost_paid_n_times_is_counted_n_by_the_mana_there() -> None:
    """Counters on Joraga Warcaller: N by the lands of the turn it is cast on, one mana
    first and two a payment. One counter leaves a 1/1 in its own band (the boost number
    reads no worth and counts none), so by hand: two on the casts with five lands, one
    more with seven, nine and eleven."""
    for board in (im.LIMITED, im.BRAWL):
        by_hand = sum(
            cast * board.reaches[turn] * more * ways.lands_at_least(lands, board, turn)
            for turn, cast in board.arrival.turns(1, board.reaches, "creature")
            for lands, more in ((5, 2), (7, 1), (9, 1), (11, 1))
        )
        got = _figure("Joraga Warcaller", "boosts", "counters placed", board)
        assert got == pytest.approx(by_hand, rel=0.03)


def test_two_kickers_are_paid_apart_and_together() -> None:
    card = _card("Archangel of Wrath")
    assert [c.extra.mana for c in ways.card_casts(card)] == [0, 1, 1, 2]
    both = im.impact(card, im.LIMITED, "theirs")[0]
    assert 0 < both < im.impact(_card("Lightning Strike"), im.LIMITED, "theirs")[0]
    abilities = ac.classify(fm.card_row(card, im.LIMITED))
    assert "N2" not in [a.key for a in abilities]


def test_an_option_is_read_at_its_own_modes_mana() -> None:
    card = _card("Thunder Magic")
    got = []
    for read in vr.option_readouts(card, im.LIMITED):
        if read.option is not None:
            row = next(f for f in read.families if f.family == "removal")
            got.append(next(f.value for f in row.figures if f.part == "theirs"))
    # 4 damage at four mana is no more than a card of four mana that deals it
    flame = im.impact(_card("Explosive Derailment"), im.LIMITED, "theirs")[0]
    assert len(got) == 3
    assert got[0] == pytest.approx(0.530, rel=0.02)
    assert got[1] < flame


# invariant: a card with no record of a second way has none
@pytest.mark.parametrize("name", ["Consign to Memory", "Collective Brutality"])
def test_what_no_record_holds_has_no_way(name: str) -> None:
    """A copied spell, an "each" phase has no form for, a cost that gives up a card."""
    assert ways.card_casts(_card(name)) == ()


def test_an_overload_on_a_grant_is_read_as_each() -> None:
    """Mizzium Skin: the plain grant for {U}, the grant to each creature for one more.
    Each way reads ONE creature's grant (LOW), so overloading adds nothing."""
    skin, bail = _card("Mizzium Skin"), _card("Bail Out")
    casts = ways.card_casts(skin)
    assert [(c.way, c.extra.mana) for c in casts] == [("each:0", 0), ("each:1", 1)]
    for card, family, part, low, high in (
        (skin, "protection", "yours", 0.3, 0.55),
        (bail, "enters", "yours, the arrivals' presence", 3.7, 6.1),
    ):
        first, over = ways.card_casts(card)
        plain, each = (
            sum(
                figure.value
                for fam in (*fm.FAMILIES, *fm.CARD_FAMILIES)
                if fam.name == family
                for figure in fm.figures_of(
                    fam, *ways.cast_on(card, im.LIMITED, first, cast), None
                )
                if (figure.part, figure.unit) == (part, "points of win chance")
            )
            for cast in (first, over)
        )
        assert low < each < high
        assert each == pytest.approx(plain, abs=0.01)
        assert not _owed(card)
    # an overloaded way no family reads: its extra mana stays owed
    for name in ("Eldritch Immunity", "Scale Up"):
        for board in (im.LIMITED, im.BRAWL):
            assert _owed(_card(name), board)


def _owed(card: dict, board: im.Board = im.LIMITED) -> list:
    return [a.owed for a in ac.classify(fm.card_row(card, board)) if a.owed]


def test_a_dearer_way_that_does_less_is_not_taken() -> None:
    worth = {"modes:0": 3.0, "modes:1": 1.0, "modes:2": 4.0}
    got = ways.best_ways(
        _card("Thunder Magic"),
        im.LIMITED,
        lambda way, _on: worth[pc.split_id(way["oracle_id"])[1]],
    )
    taken = [pc.split_id(way["oracle_id"])[1] for way, _on in got]
    assert taken == ["modes:0", "modes:2"]


def test_a_tier_that_sweeps_is_a_sweep_on_every_cast_of_it() -> None:
    """Fire Magic's second tier, 2 damage to each creature for three mana."""
    card = _card("Fire Magic")
    tier = ways.card_casts(card)[1]
    alone = im.impact(*ways.cast_on(card, im.LIMITED, tier, tier), "theirs")[0]
    assert alone == pytest.approx(0.950, rel=0.01)


def test_each_kicker_answers_for_its_own_line() -> None:
    asked = {"type": "AdditionalCostPaid", "source": "Kicker", "variant": "First"}
    line = {"condition": asked, "execute": {"kind": "Spell", "effect": {"type": "X"}}}
    does = {
        way: pc.settled({"triggers": [line]}, way)["triggers"][0]["execute"]["effect"]
        for way in ("kicks:", "kicks:0", "kicks:1", "kicks:0+1")
    }
    assert [way for way, did in does.items() if did["type"] == "X"] == [
        "kicks:0",
        "kicks:0+1",
    ]


@pytest.mark.parametrize(
    ("name", "board", "figure"),
    [
        # the sweep alone, as a card of its mana: Wrath of God's own figure
        ("Damn", im.COMMANDER, 4.524),
        ("Wrath of God", im.COMMANDER, 4.524),
        # the overload timed as a sweep (5.851), and a return to hand: the share
        # away (.54) of it
        ("Cyclonic Rift", im.COMMANDER, 3.1765),
        ("Winds of Abandon", im.COMMANDER, 4.908),
        ("Mizzium Mortars", im.COMMANDER, 3.926),
        # the third tier alone (the second reads 0.950, the mix 0.882)
        ("Fire Magic", im.LIMITED, 1.594),
        # limited: the overload asks a colour the card does not, so no floor
        ("Damn", im.LIMITED, 1.076),
    ],
)
def test_a_card_is_never_below_one_of_its_ways_alone(
    name: str, board: im.Board, figure: float
) -> None:
    assert _figure(name, "removal", "theirs", board) == pytest.approx(figure, abs=2e-3)
    assert im.impact(_card(name), board, "theirs")[0] == pytest.approx(figure, abs=2e-3)


def test_the_floors_way_gives_every_removal_part() -> None:
    """Tear Asunder kicked on Commander: its artifacts and enchantments removed are
    the kicked way's too, not the mix's."""
    card = _card("Tear Asunder")
    paid = ways.Cast("paid", ways.extra_cost(card))
    way, on = ways.cast_on(card, im.COMMANDER, paid, paid)
    family = next(f for f in fm.FAMILIES if f.units[0] == fm.CREATURES_REMOVED)
    whole = {(f.part, f.unit): f.value for f in fm.figures_of(family, way, on, None)}
    got = {
        (f.part, f.unit): f.value
        for f in fm.figures_of(family, card, im.COMMANDER, None)
    }
    assert got == pytest.approx(whole)
    assert got["theirs", fm.CREATURES_REMOVED] == pytest.approx(0.563, abs=2e-3)
    assert any(
        part.startswith("theirs: artifact") and got[part, unit] for part, unit in got
    )


def test_no_payment_made_makes_nothing() -> None:
    """Wolfbriar Elemental's Wolves are one each time it was kicked: none unkicked."""
    for board, figure in ((im.LIMITED, 1.090), (im.BRAWL, 0.886)):
        got = _figure("Wolfbriar Elemental", "tokens", "yours", board)
        assert got == pytest.approx(figure, abs=5e-3)


def test_a_chosen_modes_pump_is_read_at_no_share_of_the_casts() -> None:
    got = _figure("Tifa's Limit Break", "boosts", "yours, kept by a trick")
    # +2/+2 keeps .2140, a doubled or tripled size .2235, taken on .41 of the casts
    assert got == pytest.approx(0.218, abs=2e-3)


@pytest.mark.parametrize(
    ("name", "figure"),
    [("Three Steps Ahead", 0.321), ("Phantom Interference", 0.351)],
)
def test_a_spree_counter_is_modal_whatever_is_taken(name: str, figure: float) -> None:
    card = _card(name)
    assert {
        counter_impact.counter_group(ways.cast_on(card, im.LIMITED, c, c)[0])
        for c in ways.card_casts(card)
        if counter_impact.counter_group(ways.cast_on(card, im.LIMITED, c, c)[0])
        != counter_impact.OTHER
    } == {counter_impact.MODAL}
    got = _figure(name, "counterspells", "measured")
    assert got == pytest.approx(figure, abs=2e-3)
