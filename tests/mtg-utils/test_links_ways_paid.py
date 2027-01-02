"""A card cast for more: two ways that share out one cast (``links/ways.card_ways``,
``_card_ir/paid_costs``). Figures by hand: ``impact/ways-more/hand.txt``."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mill_impact as mm
from mtg_utils._analysis.links import save_impact, ways
from mtg_utils._card_ir.trees import trees_for


def _card(name: str) -> dict:
    testkit.test_phase_records(name)
    return testkit.test_card(name)


def _figure(name: str, family: str, part: str, board: im.Board = im.LIMITED) -> float:
    read = vr.card_readout(_card(name), board)
    return next(
        f.value
        for row in read.families
        if row.family == family
        for f in row.figures
        if f.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "limited", "brawl"),
    [
        # Shock on the casts not kicked, 4 damage on the kicked
        # limited: kicked on every cast reads more than the mix (0.582): the floor
        ("Burst Lightning", "removal", "theirs", 0.602, 0.502),
        ("Burst Lightning", "life", "aimed", 1.947, 1.605),
        # the kicked line alone: every nonland permanent
        # Brawl: the kicked way alone (the floor); limited asks an off colour, so no
        ("Tear Asunder", "removal", "theirs", 0.217, 0.474),
        ("Tolarian Geyser", "life", "yours", 0.521, 0.650),
        # two counters on the kicked casts, at no condition value beside the share
        ("Gnarlid Colony", "boosts", "counters placed", 0.692, 0.538),
        # Brawl: the kicked way alone (the floor; limited asks an off colour)
        ("Benalish Sleeper", "removal", "theirs", 0.324, 0.654),
        ("Thornplate Intimidator", "tokens", "yours", 0.163, 0.139),
    ],
)
def test_what_the_extra_cost_buys_comes_on_the_casts_that_pay_it(
    name: str, family: str, part: str, limited: float, brawl: float
) -> None:
    assert _figure(name, family, part) == pytest.approx(limited, rel=0.02)
    assert _figure(name, family, part, im.BRAWL) == pytest.approx(brawl, rel=0.02)


# invariant: what the card does on both ways is not moved by reading them
@pytest.mark.parametrize(
    ("name", "family", "part", "figure"),
    [
        # a return to hand: the share away (.52); was 0.7247
        ("Tolarian Geyser", "removal", "theirs", 0.3766),
        ("Tolarian Geyser", "card draw", "yours", 0.7246),
        (
            "Gnarlid Colony",
            "creature body",
            "yours",
            11.7447,
        ),  # from the code  ; the curve by size, 2026-12-24
        # the life in .5993 of its resolutions (counted); was 1.5866 at .7
        ("Thornplate Intimidator", "life", "theirs", 1.3584),
        ("Lightning Strike", "removal", "theirs", None),
    ],
)
def test_what_both_ways_do_does_not_move(
    name: str, family: str, part: str, figure: float | None
) -> None:
    if figure is None:
        assert len(ways.card_ways(_card(name), im.LIMITED)) == 1
    else:
        assert _figure(name, family, part) == pytest.approx(figure, abs=1e-3)


def test_the_two_ways_share_out_each_turns_casts() -> None:
    card = _card("Burst Lightning")
    whole = dict(im.LIMITED.arrival.turns(1, im.LIMITED.reaches, "removal"))
    split: dict[int, float] = {}
    for _way, board in ways.card_ways(card, im.LIMITED):
        for turn, share in board.arrival.turns(1, im.LIMITED.reaches, "removal"):
            split[turn] = split.get(turn, 0) + share
    assert split == pytest.approx(whole)


def test_a_dearer_kicker_is_paid_on_fewer_casts() -> None:
    card = _card("Gnarlid Colony")
    paid = ways.paid_shares(card, im.LIMITED)
    dearer = ways.paid_shares({**card, "cmc": card["cmc"] + 1}, im.LIMITED)
    assert dearer[5] < paid[5]
    assert paid[3] < paid[5] < paid[8] <= 1


def test_the_units_keep_their_places_on_each_way() -> None:
    card = _card("Benalish Sleeper")
    own = [u.origin for u in trees_for(card)[0].units]
    for way, _board in ways.card_ways(card, im.LIMITED):
        assert [u.origin for u in trees_for(way)[0].units] == own


# invariant: the readout and the removal number's own entry agree on every tree
def test_the_registry_reads_the_removal_numbers_own_figure() -> None:
    for name in ("Burst Lightning", "Benalish Sleeper", "Tear Asunder"):
        assert _figure(name, "removal", "theirs") == pytest.approx(
            im.impact(_card(name), im.LIMITED, "theirs")[0]
        )


def test_a_gift_and_a_given_up_permanent_are_no_way_for_more_mana() -> None:
    for name in ("Nocturnal Hunger", "Torch the Tower"):
        assert ways.extra_cost(_card(name)) is None


def test_a_read_extra_cost_is_no_longer_owed() -> None:
    for name in ("Burst Lightning", "Tear Asunder"):
        abilities = ac.classify(fm.card_row(_card(name), im.LIMITED))
        assert ac.priced(abilities)
        assert "N2e" in [a.key for a in abilities]


def test_a_save_and_a_counter_are_split_between_the_ways() -> None:
    """Their casts are counted elsewhere than in the arrival's table: each way read the
    whole cast (Divine Resilience's saves twice, a kicked counterspell's stops twice)."""
    card = _card("Divine Resilience")
    for board in (im.LIMITED, im.BRAWL):
        got = [
            save_impact.saves(way, on).kept for way, on in ways.card_ways(card, board)
        ]
        plain = save_impact.saves(
            {**card, "oracle_id": f"{card['oracle_id']}#way:plain"}, board
        )
        assert sum(got) == pytest.approx(plain.kept, rel=0.03)
    for board in (im.LIMITED, im.BRAWL):
        read = [on.arrival for _way, on in ways.card_ways(card, board)]
        assert sum(a.of_casts({3: 0.2, 6: 0.3}) for a in read) == pytest.approx(1.0)


def test_the_sentence_after_a_failed_condition_still_follows() -> None:
    """Choking Miasma's kicked counter is printed first: the plain way keeps the
    sweep printed after it."""
    card = _card("Choking Miasma")
    for way, on in ways.card_ways(card, im.LIMITED):
        assert im.impact(way, on, "theirs")[0] > 0


def test_a_coverage_row_holds_both_ways_figures_added() -> None:
    card = _card("Burst Lightning")
    family = next(f for f in fm.FAMILIES if f.name == "leave")
    split = ways.card_ways(card, im.LIMITED)
    rows, _units = fm.rows_by_way(family, split)
    value = next(r["value"] for _link, r in rows if r["side"] == "theirs")
    alone = [im.impact(way, on, "theirs")[0] for way, on in split]
    assert value == pytest.approx(sum(alone))
    assert all(value > got for got in alone)
    # the rows say which lines are read, so they keep the mix; the number is never
    # below the kicked way alone, every cast on it (the floor, G538)
    assert im.impact(card, im.LIMITED, "theirs")[0] > value


def test_a_bigger_way_with_no_number_never_lowers_the_plain_card(monkeypatch) -> None:
    """Were half a library no number, the kicked casts would mill the plain eight."""
    unread = mm.zero_word
    monkeypatch.setattr(
        mm,
        "zero_word",
        lambda card, link, board: (
            mm.HALF_LIBRARY if link.parts else unread(card, link, board)
        ),
    )
    card = _card("Maddening Cacophony")
    family = next(f for f in fm.FAMILIES if f.name == "mill")
    for board in (im.LIMITED, im.BRAWL):
        split = ways.card_ways(card, board)
        (plain, _on), _paid = split
        alone = {f.part: f.value for f in family.read(plain, board, None)}
        read = {f.part: f.value for f in fm.figures_by_way(family, split, None)}
        assert read["theirs"] == pytest.approx(alone["theirs"])
        assert fm.floored(family, split)[1]


def test_the_kicked_casts_mill_half_of_what_is_left() -> None:
    """.78 casts of eight cards, and about one in six of them kicked, from turn 6 on:
    half of 27 and fewer, rounded up, so some five cards more each."""
    card = _card("Maddening Cacophony")
    family = next(f for f in fm.FAMILIES if f.name == "mill")
    split = ways.card_ways(card, im.LIMITED)
    assert not fm.floored(family, split)[1]
    assert 6.6 < _figure("Maddening Cacophony", "mill", "theirs", im.LIMITED) < 7.5


# invariant: a kicker of {X} is nobody's to count
@pytest.mark.parametrize("name", ["Thieving Skydiver"])
def test_an_uncounted_payment_is_owed(name: str) -> None:
    card = _card(name)
    assert ways.extra_cost(card) is None
    keys = [a.key for a in ac.classify(fm.card_row(card, im.LIMITED))]
    assert "N2" in keys
    assert "N2e" not in keys


def test_a_limit_on_modes_still_asks_and_stays_owed() -> None:
    card = _card("Inscription of Abundance")
    assert not fm.card_row(card, im.LIMITED)["extra_read"]
