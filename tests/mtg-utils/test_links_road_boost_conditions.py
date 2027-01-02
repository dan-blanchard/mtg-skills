"""Slice road-boost-conditions: conditions, prices, sides and repeats on the boost links
(ADR-0070's amendment "conditions on boosts, a doubling and a land's own boost")."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import draws, holds, how_many, opened
from mtg_utils._analysis.links.impact import BRAWL, LIMITED


def _links(name: str) -> list[bo.BoostLink]:
    return list(bo.card_boost_links(testkit.test_card(name)))


def _part(link: bo.BoostLink, name: str, board=LIMITED) -> bi.Part:
    return bi.link_boosted(link, testkit.test_card(name), board)


def _rows(part: bi.Part) -> set[str]:
    return {name for name, _status in part.inputs}


@pytest.mark.parametrize(
    "name", ["Surgical Suite // Hospital Room", "Guide of Souls", "Hollowmurk Siege"]
)
def test_an_attacker_picked_on_your_own_attack_is_yours(name):
    """Only the active player's creatures attack (CR 508.1a)."""
    sides = {lk.side for lk in _links(name) if "Attacking" in lk.narrowed}
    assert sides == {"yours"}


@pytest.mark.parametrize("name", ["Hired Claw", "Stromkirk Bloodthief"])
def test_an_opponents_lost_life_is_counted_by_turn(name):
    """ "Activate only if an opponent lost life this turn" (CR 602.5b) and a trigger's
    "if" ask the one counted thing; the reading is below the same link unasked."""
    (link,) = (lk for lk in _links(name) if lk.verb == "PutCounter")
    assert link.asks == (how_many.THEIR_LOSS, 1, False)
    read, whole = _part(link, name), _part(bi.answered(link), name)
    assert 0 < read.value < whole.value
    assert read.status == "quick pass"


@pytest.mark.parametrize("name", ["Sunfire Torch", "Spare Dagger"])
def test_an_attachment_its_own_ability_sacrifices_rents_nothing(name):
    parts = [_part(lk, name) for lk in _links(name)]
    assert {p.word for p in parts} == {bi.GRANTER_SPENT}
    assert not any(p.value for p in parts)


@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_doubling_reads_as_many_more_as_are_there(board):
    """Mossborn Hydra comes with one and doubles at each landfall: 1, 2, 4, never one
    more each time (CR 701.10e)."""
    (link,) = (lk for lk in _links("Mossborn Hydra") if lk.amount == bo.MULTIPLIED)
    one = replace(link, amount="fixed", count=1, power=1, toughness=1)
    read = _part(link, "Mossborn Hydra", board)
    each = _part(one, "Mossborn Hydra", board)
    assert read.value > 1.5 * each.value > 0
    assert read.events > 1.5 * each.events
    assert bi.DOUBLED_ROW in _rows(read)


def test_counters_at_an_event_no_file_counts():
    """Another Squirrel or Food enters: .169 and .026 of them while it is out, as
    counted by kind; .185 counters a seen copy on limited."""
    name = "Honored Dreyleader"
    (link,) = (lk for lk in _links(name) if lk.watch_subtype)
    read = _part(link, name)
    assert 0.166 < read.events < 0.204


def test_each_cast_after_the_first_reads_the_counted_second_spell():
    """Arcbound Tracker's "other than your first spell each turn" is the counted
    second spell (.27 a turn at most), not the stated .5: by hand 1.30 points and
    .34 counters."""
    name = "Arcbound Tracker"
    links = bo.card_boost_links(testkit.test_card("Arcbound Tracker"))
    (link,) = (lk for lk in links if lk.delivery == "triggered:cast_spell")
    assert link.event_row == "second_spell"
    read = _part(link, name)
    assert 0.477 < read.value < 0.602  # the step on the same creature, 2026-12-25
    assert 0.3 < read.events < 0.38
    assert "B4.5" in _rows(read)


def test_an_event_the_link_marks_as_in_no_file_is_read():
    """A link whose row is ``none`` reads the ladder's least step, .1 of 1.475 later
    turns; it raised a ``KeyError``."""
    name = "Arcbound Tracker"
    links = bo.card_boost_links(testkit.test_card("Arcbound Tracker"))
    (link,) = (lk for lk in links if lk.delivery == "triggered:cast_spell")
    read = _part(replace(link, event_row=bo.NO_ROW), name)
    assert 0.126 < read.events < 0.154


def test_a_point_of_power_on_your_own_turn_is_worth_a_little():
    """Wax-Wane Witness, a 2/4 flier's +1/+0 at each life change on your turn."""
    name = "Wax-Wane Witness"
    (link,) = (lk for lk in _links(name) if lk.verb == "Pump")
    read = ab.link_ability_boost(link, testkit.test_card(name), LIMITED)
    assert not read.word
    assert 0 < read.value < 0.5


def test_a_lands_own_boost_reads_the_nonland_rate():
    name = "Castle Embereth"
    (link,) = (lk for lk in _links(name) if lk.verb == "PumpAll")
    read = ab.link_ability_boost(link, testkit.test_card(name), LIMITED)
    assert read.value > 0
    assert ab.LAND_ROW in _rows(read)


def test_a_base_size_set_on_what_may_be_a_creature_is_kept():
    (link,) = _links("Majestic Metamorphosis")
    assert link.base_set == (4, 4)


def test_a_token_made_under_a_condition_carries_it():
    """Brackish Blunder's Map, made only if the creature was tapped: .7 of the Map made
    each time (.59 by .7 = .41 points)."""
    (link,) = (lk for lk in _links("Brackish Blunder") if lk.token)
    assert link.conditional
    assert (
        0.258 < _part(link, "Brackish Blunder").value < 0.354
    )  # the step on the same creature, 2026-12-25


# invariant: the stack's base already leaves a priced trigger unsized
def test_a_price_on_a_role_is_on_its_link():
    """Unassuming Sage's {2}: paid on the .56 of its arrivals with the mana of both,
    of the free Role's 1.46 (gates.BESIDE: mends-a)."""
    (link,) = (lk for lk in _links("Unassuming Sage") if lk.token)
    assert link.price == "mana"
    part = _part(link, "Unassuming Sage")
    assert part.value == pytest.approx(0.56 * 1.46, abs=0.02)
    assert not part.word


def test_those_creatures_are_the_group_just_pumped():
    (trample,) = (lk for lk in _links("Heroic Charge") if lk.keywords)
    assert trample.who == "group"


def test_seven_cards_in_a_graveyard_are_counted_for_an_activation():
    """Thought Shucker's threshold: .07 counters a seen copy, not .83."""
    (link,) = _links("Thought Shucker")
    assert link.asks is not None
    assert 0.03 < _part(link, "Thought Shucker").events < 0.3


@pytest.mark.parametrize("name", ["Expressive Firedancer"])
def test_a_second_one_turn_effect_under_a_condition_opens_its_line(name):
    """The pump's figure stands, the line does not count as read (G687)."""
    words = opened.open_lines(testkit.test_card(name)).values()
    assert [w for w in words if w.word == opened.RIDER and w.stands == (opened.ALL,)]


# invariant: a rider the ways to cast read (its additional cost paid) opens nothing
def test_a_kicked_rider_opens_nothing():
    words = opened.open_lines(testkit.test_card("Heroic Charge")).values()
    assert not [w for w in words if w.word == getattr(opened, "RIDER", "")]


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Citizen's Crowbar", 1.46, 1.80),  # the step on the same creature, 2026-12-25
        ("Deconstruction Hammer", 1.29, 1.58),
        ("Trickster's Talisman", 1.29, 1.58),
    ],
)
def test_an_attachment_given_up_by_choice_keeps_its_boost(name, low, high):
    """An activated ability, or a trigger on combat damage, is used when you choose:
    the boost stays until then (G688 zeroes the bearer's own attack alone)."""
    (link,) = (lk for lk in _links(name) if lk.verb == "Continuous")
    assert not link.spent
    assert low < _part(link, name).value < high


@pytest.mark.parametrize("name", ["Atomic Microsizer", "Eccentric Apprentice"])
def test_a_set_base_is_never_a_zero_answer(name):
    """A base of 1/1 rises by nothing and still does something: the word stays."""
    (link,) = (lk for lk in _links(name) if lk.base_set)
    assert ab.link_ability_boost(link, testkit.test_card(name), LIMITED).word != (
        bi.NO_GAIN
    )


def test_thought_shuckers_draw_asks_its_threshold_beside_its_boost():
    """The same ability draws under the same threshold: read (the draw family's row
    R2.4), so its line stands open no more."""
    card = testkit.test_card("Thought Shucker")
    assert not opened.open_lines(card)
    (draw,) = (lk for lk in draws.card_draw_links(card) if lk.amount)
    assert draw.threshold == ("graveyard:yours:all", 7)


@pytest.mark.parametrize(
    ("name", "kind", "low", "high"),
    [
        (
            "Perilous Snare",
            holds.MAX_SPEED,
            0.62,
            1.15,
        ),
        (
            "Hall of Oracles",
            holds.CAST_THIS_TURN,
            0.852,
            1.28,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_max_speed_and_a_cast_this_turn_are_counted(name, kind, low, high):
    """By hand: max speed by the end of .36 of the Snare's turns (``max_speed.json``: it
    is used as a sorcery, so after the turn's own combat too), 2.4 points if it always
    had it: .87; an instant or sorcery cast on .25 of Hall's turns, about 1.5."""
    (link,) = (lk for lk in _links(name) if lk.verb == "PutCounter")
    assert (link.asks or ("",))[0] == kind
    card = testkit.test_card(name)
    read = (
        ab.link_ability_boost(link, card, LIMITED)
        if ab.ability_link(link, card)
        else _part(link, name)
    )
    assert low < read.value < high


@pytest.mark.parametrize("name", ["Wake the Past", "Storm of Souls"])
def test_cards_returned_from_a_graveyard_are_no_group_just_pumped(name):
    """ "They gain haste" of cards returned to the battlefield keeps its link."""
    assert any(lk.keywords for lk in _links(name))


def test_the_two_outcomes_of_one_effect_open_nothing():
    """Pippin's Bravery: "if you do ... Otherwise" is one effect."""
    words = opened.open_lines(testkit.test_card("Pippin's Bravery")).values()
    assert not [w for w in words if w.word == opened.RIDER]
