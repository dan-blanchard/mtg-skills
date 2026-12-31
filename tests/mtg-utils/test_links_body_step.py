"""What a boost adds is measured on the SAME creature (ADR-0070's amendment "what a
counter adds is measured on the same creature"): the inputs file's ``step`` block and
who reads it. Every figure worked by hand from the file's own rows (the working beside
it); the counter's table is ``impact/mend-body-sizes/notes.md``'s."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import prices as pr
from mtg_utils._analysis.links.body_presence import SIDES, step_at, step_of
from mtg_utils._analysis.links.creature_body import CreatureBody, card_body
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

_CLASSES = {
    "neither": "Grizzly Bears",
    "flying": "Wind Drake",
    "reach": "Giant Spider",
}
_TURNS = range(1, 13)


def _of_size(name: str, power: int, toughness: int) -> CreatureBody:
    """A real card's body of the class, at the size asked."""
    return dataclasses.replace(
        card_body(test_card(_CLASSES[name])), power=power, toughness=toughness
    )


# ── The one reader ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("side", "turn", "on_a_1_1", "on_a_2_2", "on_a_4_4"),
    [
        # one point of power and one of toughness, own turn 4: 1.011251 + 1.152456; on
        # a 4/4 both lie past size 6: 2 x -.287383 more
        ("yours", 4, 2.1637, 2.1637, 1.5889),
        ("yours", 6, 1.7828, 1.7828, 1.5461),
        ("theirs", 4, 3.0164, 3.0164, 4.1021),
        ("theirs", 6, 2.2692, 2.2692, 2.9805),
    ],
)
def test_a_counter_is_worth_what_the_notes_print(
    side, turn, on_a_1_1, on_a_2_2, on_a_4_4
):
    for size, worth in ((1, on_a_1_1), (2, on_a_2_2), (4, on_a_4_4)):
        body = _of_size("neither", size, size)
        got = step_of(side, body, 1, 1, turn, stock=True)
        assert got == pytest.approx(worth, abs=1e-4)


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("name", _CLASSES)
def test_a_counter_is_worth_something_on_every_creature_of_every_size(side, name):
    """No size is a ceiling and no edge is a cliff; two counters are worth no more than
    twice one, and no less than one."""
    for power in range(13):
        for toughness in range(1, 14):
            body = _of_size(name, power, toughness)
            for turn in _TURNS:
                one = step_of(side, body, 1, 1, turn, stock=True)
                then = step_of(
                    side,
                    _of_size(name, power + 1, toughness + 1),
                    1,
                    1,
                    turn,
                    stock=True,
                )
                two = step_of(side, body, 2, 2, turn, stock=True)
                assert one > 0
                assert two == pytest.approx(one + then)
                assert two > one


def test_power_and_toughness_are_read_apart_and_a_point_taken_is_the_same():
    """Own turn 6: +2/+0 is two points of power (2 x .785465), +0/+2 two of toughness
    (2 x .997314), or, of a boost of toughness ALONE, the first and x .55 for the second,
    which keeps it from powers of 3 alone (.209 of the creatures against .380 of power
    2); what a creature has is all that can be taken of it."""
    bears = _of_size("neither", 2, 2)
    assert step_of("yours", bears, 2, 0, 6, stock=True) == pytest.approx(1.57093)
    assert step_of("yours", bears, 0, 2, 6, stock=True) == pytest.approx(1.994628)
    only = step_of("yours", bears, 0, 2, 6, stock=True, alone=True)
    assert only == pytest.approx(1.545837)
    assert step_of("yours", bears, -1, 0, 6, stock=True) == pytest.approx(-0.785465)
    # five power less of a 2/2 is two (CR 510.1a: it deals no less than none)
    assert step_of("yours", bears, -5, 0, 6, stock=True) == pytest.approx(-1.57093)
    # one turn: the rents, .309326 and .388876
    assert step_of("yours", bears, 1, 1, 6) == pytest.approx(0.698202)
    # past the last measured turn, that turn's
    assert step_of("yours", bears, 1, 1, 15) == step_of("yours", bears, 1, 1, 12)


def test_only_the_points_past_the_bend_are_bent():
    """A 3/2 with +1/+1 is a 4/3: one of the two points lies past size 6 (own turn 4:
    2.163707 less .287383)."""
    body = _of_size("neither", 3, 2)
    got = step_of("yours", body, 1, 1, 4, stock=True)
    assert got == pytest.approx(1.876324)
    assert step_at("yours", "neither", 5, 1, 1, 4, stock=True) == pytest.approx(got)


def test_a_creature_with_no_power_gains_by_toughness_as_far_as_the_curve_reads_it():
    """Wall of Omens, a 0/4: +0/+1 is nothing (the curve reads no toughness past the
    fourth on a body that deals no damage), with a point of power it counts whole. A
    0/3 gains its fourth."""
    wall = card_body(test_card("Wall of Omens"))
    assert step_of("yours", wall, 0, 1, 6, stock=True) == 0
    assert step_of("yours", wall, 1, 1, 6, stock=True) == pytest.approx(1.782779)
    smaller = dataclasses.replace(wall, toughness=3)
    assert step_of("yours", smaller, 0, 2, 6, stock=True) == pytest.approx(0.997314)


# ── The boosts read it ────────────────────────────────────────────────────────


def _parts(name: str, board=LIMITED) -> list[bi.Part]:
    card = test_card(name)
    got = bi.boosted(card, board).parts + ab.ability_boosts(card, board).parts
    return [part for part in got if part.value]


@pytest.mark.parametrize(
    ("turn", "counter", "anthem"),
    [
        # the limited board mix by class and size (reach by its own sizes), each size's
        # own two points, those past size 6 bent. Of a readable creature, unbent: 2.06,
        # 1.90 and 1.36 for a counter, .22, .74 and .60 for one turn of an anthem
        ("3", 1.909, 0.224),
        ("6", 1.691, 0.630),
        ("10", 1.215, 0.556),
    ],
)
def test_the_average_creature_gains_by_its_own_size(turn, counter, anthem):
    cell = bi.boost_inputs()["mix"]["board"][turn]
    assert bi.average_gain(cell, int(turn), (1, 1)) == pytest.approx(counter, abs=1e-3)
    assert bi.cell_gain(cell, int(turn), (1, 1)) == pytest.approx(anthem, abs=1e-3)


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # a counter for good on own turns 3 to 9, by the file: 1.4 to 2.25 on a body
        # under size 6, 1.3 to 1.6 past it
        ("Goblin Boarders", 1.4, 2.1),  # a 3/2: inside one of the old bands
        ("Mirkwood Nurturer", 1.4, 2.1),
        ("Writhing Chrysalis", 1.3, 2.1),  # a 2/3 with reach
        ("The Thing, Ben Grimm", 1.2, 1.6),  # a 7/7
    ],
)
@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_counter_on_its_own_body_is_worth_something_at_every_size(
    name, low, high, board
):
    """The three answers that said 0 (no band crossed, the top band, reach's one kind)
    are gone: each counter placed is worth a point of power and one of toughness."""
    (part,) = _parts(name, board)
    assert low < part.value / part.events < high


def test_twice_the_boost_is_no_less_than_one_and_no_more_than_two():
    """Vulshok Morningstar's +2/+2 beside the same card's at +1/+1, and as a counter."""
    card = test_card("Vulshok Morningstar")
    static = next(k for k in bi.card_boost_links(card) if k.who == "bearer")
    assert (static.power, static.toughness) == (2, 2)
    one = dataclasses.replace(static, power=1, toughness=1)
    once, twice = (bi.link_boosted(k, card, LIMITED).value for k in (one, static))
    assert once < twice <= 2 * once
    for turn, cell in bi.boost_inputs()["mix"]["board"].items():
        once, twice = (
            bi.average_gain(cell, int(turn), gain) for gain in ((1, 1), (2, 2))
        )
        assert once < twice <= 2 * once + 1e-9


def test_a_pump_of_power_is_power_alone():
    """Blazing Rootwalla, a 1/1 with "{R}: +2/+0 until end of turn. Activate only once
    each turn.": half a round of two points of power (.31 to .68 a round on own turns 4
    to 8) at each of its .58 uses, where it crossed no band and was worth 0."""
    (part,) = _parts("Blazing Rootwalla")
    assert 0.15 < part.value / part.uses < 0.35


@pytest.mark.parametrize("name", ["Stormcatch Mentor", "Pompous Battlemage"])
def test_a_prowess_reads_each_cast_as_it_comes(name):
    """A +1/+1 for the turn is worth its own two points on any body: no cast waits for
    another to cross a band with."""
    (part,) = (p for p in _parts(name) if p.ability.endswith("kw:Prowess"))
    assert part.value > 0
    assert not any("cross" in said for said, _status in part.inputs)


def test_counters_keep_a_token_of_no_toughness_alive():
    """Additive Evolution makes a 0/0 Fractal and puts three +1/+1 counters on it: its
    body is read as the 1/1 the first one makes (CR 704.5f), the other two as counters:
    2.09, where the band step from 0/0 to 3/3 read the whole creature again."""
    first = next(p for p in _parts("Additive Evolution") if p.ability.endswith("|0"))
    # the enchantment's one arrival (.64 a copy seen): 2 counters x 1.6 a counter
    assert 1.9 < first.value < 2.3


def test_a_waking_with_a_counter_for_each_other_one():
    """Spire Mechcycle, a 5/4, awake for good with a +1/+1 counter for each other Mount
    or Vehicle, the one it taps among them: its body as before (8.03), and half a point
    for the counters."""
    card = test_card("Spire Mechcycle")
    how = an.becomes(card)
    assert how is not None
    assert how.counts
    with_none = dataclasses.replace(how, counts="")
    body = how.body
    assert body is not None
    grown, plain = (an._for_good(card, h, body, LIMITED) for h in (how, with_none))
    assert 0.4 < grown - plain < 0.7


def test_a_spacecraft_counts_itself_among_the_artifacts():
    """Uthros Research Craft, a 0/8 flier at twelve charge counters with +1/+0 for each
    artifact you control, itself one: a 1/8 at the least, which is worth what taps for
    it and a little."""
    body = card_body(test_card("Uthros Research Craft"))
    assert body.counted is not None
    assert (body.counted.power, body.counted.itself) == (1, True)
    assert 0.2 < an.presence(test_card("Uthros Research Craft"), LIMITED).value < 0.7


def test_a_larger_size_on_your_own_turn_is_half_a_round_of_its_points():
    """Circle of the Moon Druid is a 2/4 and a 4/2 on your turn: as many points, so
    nothing more (its own 12.281). A body like it that becomes a 4/4 has two points more,
    read as one of each, for your half of the round."""
    druid = card_body(test_card("Circle of the Moon Druid"))
    assert druid.own_turn == (4, 2)

    def rent(body):
        return sum(p for _source, _status, p in bp.rents_on(body, LIMITED, 5))

    alone = dataclasses.replace(druid, own_turn=None)
    assert rent(druid) == pytest.approx(rent(alone))
    larger = dataclasses.replace(druid, own_turn=(4, 4))
    more = step_of("yours", alone, 1, 1, 5) / 2
    assert more > 0.2
    assert rent(larger) - rent(alone) == pytest.approx(more)


def test_no_more_power_is_added_than_a_player_has_life():
    """Jumbo Cactuar's +9999/+0 is a hit for a player's whole life, twenty on the board
    the step was measured on (CR 104.3b): .61 attacks of twenty points of about .07."""
    needles, whole = (step_at("yours", "neither", 8, n, 0, 8) for n in (9999, 20))
    assert needles == whole > step_at("yours", "neither", 8, 19, 0, 8)
    got = ab.ability_boosts(test_card("Jumbo Cactuar"), LIMITED).yours
    assert 1.2 < got < 1.7


def test_a_counter_taken_off_costs_what_it_added():
    """Triskelion (a 1/1 with three counters) takes one off .45 times: the step of the
    counter on the same creature. Ulasht, a 0/0, takes off what it lives by: the whole
    creature (CR 704.5f)."""
    (one,) = pr.prices(test_card("Triskelion"), LIMITED)
    low, high = (step_at("yours", "neither", 2, 1, 1, t, stock=True) for t in (10, 6))
    assert low < -one.value / one.uses < high
    (last,) = pr.prices(test_card("Ulasht, the Hate Seed"), LIMITED)
    assert -last.value / last.uses > 3 * high
