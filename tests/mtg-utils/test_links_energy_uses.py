"""Energy a card gives itself pays its own uses (ADR-0070's amendment "energy pays a
card's own uses"): every range is around a figure worked by hand before the code
(``impact/energy-uses/hand.txt``: each copy's share still out on its k-th own turn
times the counted uses there)."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import energy
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import learned as ln
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import tap_impact as ti
from mtg_utils._analysis.links import taps as tp
from mtg_utils.testkit import test_card

LIMITED, BRAWL, COMMANDER = im.LIMITED, im.BRAWL, im.COMMANDER


def _links(name, unit, board):
    row = fm.card_row(test_card(name), board)
    return [lk for u in row["units"] if u["unit"] == unit for lk in u["links"]]


def _family(name):
    return next(f for f in fm.FAMILIES if f.name == name)


def _value(name, unit, board):
    # a made token's points are another unit, never summed with the count
    links = _links(name, unit, board)
    return sum(lk["value"] or 0.0 for lk in links if lk["family"] != "token body")


def test_the_file_is_the_counts_own():
    raw = files("mtg_utils").joinpath("data/energy_uses.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "436f2efd39ebb998920dc134480df075651c14d918a1d79bf901de31939e00c2"
    )


@pytest.mark.parametrize(
    ("name", "asked", "a_turn"),
    [
        ("Conduit Goblin", 1, 0.291),
        ("Hexgold Slith", 2, 0.089),
        ("Thriving Skyclaw", 3, 0.2),  # by its damage: 9,980 paid, 49,948 turns out
        ("Smelted Chargebug", 1, 0.071),
    ],
)
def test_the_known_answers_a_turn_out(name, asked, a_turn):
    row = energy.energy_uses()["cards"][test_card(name)["oracle_id"]]
    cell = row["by_asked"][str(asked)]
    paid = sum(u * n for u, n in zip(cell["u"], cell["copies"], strict=True))
    assert paid / sum(cell["copies"]) == pytest.approx(a_turn, abs=0.0006)


# invariant: the count's and the boosts' figures, a made token's points apart
@pytest.mark.parametrize(
    ("name", "unit", "limited", "brawl"),
    [
        (
            "Conduit Goblin",
            1,
            0.0667,
            0.0509,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        (
            "Hexgold Slith",
            1,
            0.0351,
            0.0324,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        (
            "Riddle Gate Gargoyle",
            1,
            0.6054,  # life, .39 uses x .7 x 2.22 power (ruling G808 (3))
            0.5660,
        ),  # the step on the same creature, 2026-12-25
        (
            "Smelted Chargebug",
            1,
            0.0459,
            0.0335,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_trigger_that_asks_energy_reads_the_uses_paid(name, unit, limited, brawl):
    for board, by_hand in ((LIMITED, limited), (BRAWL, brawl)):
        assert _value(name, unit, board) == pytest.approx(by_hand, rel=0.02)
    # a counted card's own curve is no quick reading
    parts = [p for p in bi.boosted(test_card(name), LIMITED).parts if p.value]
    assert qp.QUICK not in {p.status for p in parts}


# invariant: the count's and the boosts' figures, a made token's points apart
@pytest.mark.parametrize(
    ("name", "unit", "limited", "brawl"),
    [
        # uses .619 / .590 of a loot whose card is drawn .95 of the time
        ("Tempest Harvester", 0, 0.588, 0.561),
        # uses .237 / .201, one Golem each
        ("Phyrexian Ironworks", 0, 0.237, 0.201),
        # uses .061 / .056, three cards each at .95
        ("Roil Cartographer", 0, 0.173, 0.160),
    ],
)
def test_an_ability_that_asks_energy_reads_the_uses_paid(name, unit, limited, brawl):
    for board, by_hand in ((LIMITED, limited), (BRAWL, brawl)):
        assert _value(name, unit, board) == pytest.approx(by_hand, rel=0.02)


# invariant: the count never holds more uses than the energy given pays for
@pytest.mark.parametrize("name", ["Tempest Harvester", "Unstable Amulet"])
def test_no_more_uses_than_its_energy_pays(name):
    for board in (LIMITED, BRAWL, COMMANDER):
        card = test_card(name)
        (link,) = [lk for lk in di.card_draw_links(card) if lk.counter_uses]
        refill = link.counter_uses
        most = refill.start // refill.each
        cast = im.cast_by(float(card["cmc"]), board, im.stays_as(card))
        turns = di.uses(link, float(card["cmc"]), board, im.stays_as(card))
        used = sum(n for _turn, n in turns)
        assert 0 < used <= most * cast


def test_a_trigger_nobody_counted_reads_its_events_curve():
    (link,) = [
        lk for lk in bo.card_boost_links(test_card("Thriving Rhino")) if lk.pays_energy
    ]
    assert energy.is_event(link.energy)
    slith, skyclaw = (
        energy.uses_on(energy.counted(test_card(n)["oracle_id"], asked), 1)
        for n, asked in (("Hexgold Slith", 2), ("Thriving Skyclaw", 3))
    )
    assert slith < energy.uses_on(link.energy, 1) < skyclaw
    assert not energy.by_event("attacks", 0)


# invariant: one event that gives too little pays nothing
@pytest.mark.parametrize(("name", "unit"), [("Aetherworks Marvel", 0)])
def test_energy_its_text_is_not_read_to_give_pays_nothing(name, unit):
    links = _links(name, unit, LIMITED)
    assert energy.NOT_GIVEN in {lk["why"] for lk in links}
    assert not any(lk["value"] for lk in links)


@pytest.mark.parametrize(
    ("board", "removed"), [(LIMITED, 0.521), (BRAWL, 0.435), (COMMANDER, 0.611)]
)
def test_one_event_that_pays_is_one_use(board, removed):
    card = test_card("Plasma Caster")
    assert im.impact(card, board, "theirs")[0] == pytest.approx(removed, abs=0.005)
    read = [f for f in fm.read_by_face(_family("leave"), card, board, None) if f.value]
    assert read
    assert {f.status for f in read} == {qp.QUICK}
    links = [lk for unit in fm.card_row(card, board)["units"] for lk in unit["links"]]
    assert {lk["once"] for lk in links if lk["family"] == "leave"} == {energy.ONE_EVENT}


# invariant: the base's figure lies within the tolerance too, the pin follows the code
def test_a_shared_supply_is_one_use_and_a_mode_never_paid_nothing():
    # four energy as it enters: the two-energy damage, never the eight-energy one
    card = test_card("Aethertorch Renegade")
    assert im.impact(card, LIMITED, "theirs")[0] == pytest.approx(
        0.179, abs=0.001
    )  # from the code
    assert not any(lk["value"] for lk in _links(card["name"], 1, LIMITED))


def test_a_choice_of_two_reads_the_better_never_the_sum():
    card = test_card("Voltstorm Angel")
    options = [lk["value"] for lk in _links(card["name"], 1, LIMITED)]
    assert len(options) == 2
    assert all(options)
    got = ab.ability_boosts(card, LIMITED)
    # vigilance and lifelink on an attacker of 4 power, over +1/+1 on each other one
    assert got.yours == pytest.approx(min(options))
    # picked as it attacks: of .42 payments .23 on a later turn of its own, .19 on the
    # turn it comes, and where it is still there a turn later (.57) kept until then
    assert got.drained == pytest.approx((0.23 + 0.19 * 0.57) * 0.7 * 4, abs=0.03)


# invariant: the count's and the boosts' figures, a made token's points apart
def test_energy_from_combat_damage_comes_as_its_hits_do():
    # six energy, three a hit: two hits, late (0.80 cards when read as free)
    assert _value("Peema Trailblazer", 0, LIMITED) - _boost("Peema Trailblazer") > 0.01
    assert _value("Peema Trailblazer", 0, LIMITED) < 0.3


def _boost(name):
    return sum(
        lk["value"] or 0.0
        for lk in _links(name, 0, LIMITED)
        if "boost" in str(lk.get("family"))
    )


# invariant: the count's and the boosts' figures, a made token's points apart
@pytest.mark.parametrize(
    ("name", "counters", "low", "high"),
    # .35 counters a copy seen on a 4-mana flier (.43 a cast copy), .215 on
    # a one-drop with no power to begin with
    [
        ("Thriving Skyclaw", 0.35, 0.604, 3.02),
        ("Thriving Turtle", 0.215, 2.0, 6.0),
    ],  # the step on the same creature, 2026-12-25
)
def test_a_counter_bought_with_energy_is_bought_once(name, counters, low, high):
    assert low < _value(name, 1, LIMITED) / counters < high
    parts = [p for p in bi.boosted(test_card(name), LIMITED).parts if p.value]
    # an event's curve is the quick pass's reading, a card's own count is not
    counted = energy.counted(test_card(name)["oracle_id"], 3)
    assert (qp.QUICK in {p.status for p in parts}) is not bool(counted)


# invariant: no ability of theirs asks energy, or none the count holds
@pytest.mark.parametrize(
    ("name", "unit", "was"),
    [("Tune the Narrative", 0, 0.742), ("Whirler Virtuoso", 0, 0.779)],  # from the code
)
def test_a_card_the_slice_must_not_move(name, unit, was):
    assert _value(name, unit, LIMITED) == pytest.approx(was, abs=0.001)


@pytest.mark.parametrize(
    ("name", "left"),
    [
        # given less paid, by hand: 2 x .872 - .749; 2 x .872 - 2 x .227; 3 x .730 - 2 x .411
        ("Conduit Goblin", 0.995),
        ("Hexgold Slith", 1.29),
        ("Voltstorm Angel", 1.37),
    ],
)
def test_fuel_for_its_own_use_leaves_the_rest_to_learn(name, left):
    lines = ln.learned_lines(test_card(name), LIMITED)
    got = [x.amount for x in lines if x.kind == ac.ENERGY_LEFT]
    assert got == [pytest.approx(left, rel=0.02)]


@pytest.mark.parametrize(("board", "left"), [(LIMITED, 1.56), (BRAWL, 1.30)])
def test_energy_a_card_gives_and_never_pays_is_left_to_learn(board, left):
    # two energy each cast, .781 (.649) casts a copy seen, no use of its own
    card = test_card("Tune the Narrative")
    lines = ln.learned_lines(card, board)
    got = [x.amount for x in lines if x.kind == ac.ENERGY_LEFT]
    assert got == [pytest.approx(left, abs=0.005)]


@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 0.247, 0.272)]
)  # the step on the same creature, 2026-12-25
def test_energy_that_waits_on_other_creatures_pays_one_use(board, low, high):
    # two Gremlins are its own and it asks four: one use on the turn it arrives,
    # times the counted share of that turn with two creatures or more
    (link,) = bo.card_boost_links(test_card("Scurry of Gremlins"))
    assert link.energy_others == 2
    part = ab.link_ability_boost(link, test_card("Scurry of Gremlins"), board)
    assert low < part.value < high
    assert part.status == qp.QUICK
    assert part.uses < im.cast_by(4.0, board, "") * 0.95


@pytest.mark.parametrize(("board", "low", "high"), [(LIMITED, 0.63, 0.69)])
def test_the_greatest_power_is_at_least_its_own(board, low, high):
    # a 3/2 that asks three: its own entering pays one use (the count-once figure)
    links = _links("Peema Aether-Seer", 0, board)
    assert low < sum(lk["value"] or 0.0 for lk in links) < high


def test_another_creatures_attack_borrows_no_curve():
    links = bo.card_boost_links(test_card("Assaultron Dominator"))
    assert {lk.energy for lk in links} == {""}
    got = bi.boosted(test_card("Assaultron Dominator"), LIMITED)
    assert (got.yours, got.events) == (0.0, 0.0)
    # its three choices are branches of one instruction
    assert len({lk.either for lk in links}) == len(links)


def test_a_lifted_count_states_the_taps():
    (link,) = tp.card_tap_links(test_card("Solstice Zealot"))
    assert energy.lifted(link.counter_uses.counted)
    assert ti.link_status(link, LIMITED, "tapped") == ti.STATED


def test_a_cell_no_copy_weighs_holds_its_cards_own_value():
    held = energy.energy_uses()["events"]["combat step"]["1"]["u"]
    assert held[-1] == pytest.approx(0.0444)


def test_the_branches_of_a_choice_are_never_added():
    # "your choice of a flying counter or a first strike counter": one of the two
    links = bi.counter_links(test_card("Helica Glider"))
    assert len({lk.either for lk in links}) == len(links) == 2
    got = bi.boosted(test_card("Helica Glider"), LIMITED)
    assert got.events == pytest.approx(max(p.events for p in got.parts))
    assert got.events > 0
