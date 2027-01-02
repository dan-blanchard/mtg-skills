"""Slice road-removal: a removal's counted size, the creatures an "or" of targets names
and a sweep by a sum (docs/adr/0070, "a counted size is a kill of any size"), on real
cards."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import deaths, families
from mtg_utils._analysis.links.impact import (
    BRAWL,
    LIMITED,
    card_link_impact,
    card_per_use,
    impact,
)
from mtg_utils.testkit import test_card


def _link(name: str) -> deaths.DeathLink:
    links = deaths.card_leave_links(test_card(name))
    return next(lk for lk in links if lk.creature and lk.role == "effect")


def _kills(name: str, board=LIMITED) -> float:
    return card_link_impact(test_card(name), _link(name), board, "theirs")


def _status(name: str) -> list[str]:
    notes: list[str] = []
    card, link = test_card(name), _link(name)
    families._leave_value(card, link, "theirs", LIMITED, notes.append)
    return notes


@pytest.mark.parametrize(
    "name",
    # COUNTED per copy seen beside plain kills (ruling G727, impact/counted-size): Slash
    # of Light .72, Triumphant Chomp .94, Galvanic Bombardment .85, Thunder Salvo .77
    [
        "Slash of Light",
        "Triumphant Chomp",
        "Galvanic Bombardment",
        "Thunder Salvo",
        "Thraben Charm",
        "Cut Propulsion",
    ],
)
def test_a_counted_size_is_a_kill_of_any_size_and_says_so(name):
    """Ruling G691: as a plain kill reads (a Murder's .72), in the quick pass."""
    assert _link(name).any_size
    assert "quick pass" in _status(name)
    assert 0.6 < _kills(name) < 0.8


def test_a_plain_kill_says_what_it_said():  # invariant: no count on the card
    assert "quick pass" not in _status("Murder")


@pytest.mark.parametrize("name", ["Blaze", "Death Wind"])
def test_an_x_you_choose_is_no_counted_size(name):  # invariant: paid in mana
    assert "quick pass" not in _status(name)


def test_an_x_at_one_creature_of_each_opponent_reads_as_one_at_a_target():
    """Shellshock for {X}{R}, Blaze's mana: one opponent's creature is taken (.684)."""
    assert 0.6 < _kills("Shellshock") < 0.77
    assert _kills("Shellshock") == pytest.approx(_kills("Blaze"), rel=0.01)


def test_a_sweep_of_a_targets_power_reads_as_its_sister():
    """Chandra's Ignition and Nibelheim Aflame say the same thing two ways."""
    ignition, aflame = _link("Chandra's Ignition"), _link("Nibelheim Aflame")
    assert ignition.counts == aflame.counts == "power:yours"
    assert _kills("Chandra's Ignition") == pytest.approx(
        _kills("Nibelheim Aflame"), abs=0.1
    )


# invariant: the sweep by land types left this list (test_links_basic_land_types.py)
@pytest.mark.parametrize("name", ["Calamitous Cave-In"])
def test_a_sweep_by_a_sum_takes_the_counted_sweeps_share(name):
    """As Gates Ablaze's counted sweep is read, above a Day of Judgment's share of the
    creatures no size is known of."""
    assert _link(name).counted_amount
    assert 1.45 < _kills(name) < 1.7


@pytest.mark.parametrize("name", ["Wave of Reckoning", "Solar Blaze"])
# invariant: a sweep that is no sum keeps its reading
def test_a_sweep_that_is_no_sum_reads_what_it_read(name):
    assert not _link(name).counted_amount


@pytest.mark.parametrize(
    ("name", "narrowed"),
    [
        ("Vivien Reid", ("WithKeyword:Flying",)),
        ("Banishing Slash", ("Tapped",)),
    ],
)
def test_the_creatures_of_an_or(name, narrowed):
    """What the creature arm asks is the creatures', and what every arm asks is still
    the link's own narrowing, which the lanes and the noncreature number read."""
    link = _link(name)
    assert link.creature_narrowed == narrowed
    assert link.narrowed == ()


def test_a_kill_of_a_flier_beside_an_artifact_reads_the_fliers():
    # by hand: Plummet's .33 a cast, near enough: a walker's one use of its minus
    assert _kills("Vivien Reid") == pytest.approx(_kills("Plummet"), abs=0.05)


def test_a_counted_size_on_brawl():  # invariant: the plain kill's reading there
    assert 0.45 < _kills("Slash of Light", BRAWL) < 0.65


def test_an_exception_narrows_nothing():
    """ "All creatures except those that share a creature type with ..." is every
    creature to the number: Day of Judgment's sweep, at its own cost and turn."""
    link = _link("Everything Comes to Dust")
    assert link.creature_narrowed == ()
    card = test_card("Everything Comes to Dust")
    assert 1.45 < impact(card, LIMITED, "theirs")[0] < 1.65


def test_an_attacker_or_a_blocker_is_no_narrower_than_an_attacker():
    """Puncturing Light asks nothing of its creatures beyond its link's own narrowing,
    which holds the combat states and the power bound: the number takes both shares,
    .76 of the power bound's .72."""
    link = _link("Puncturing Light")
    assert link.creature_narrowed == ()
    assert 0.52 < _kills("Puncturing Light") < 0.58


def test_arms_that_ask_apart_are_an_either():
    link = _link("Thraben Exorcism")
    assert link.creature_narrowed == ("Either:HasKeywordKind:Disturb|Subtype:Spirit",)


def test_a_sweep_by_each_creatures_own_power_is_not_yours():
    assert _link("Wave of Reckoning").counts != "power:yours"


def test_one_use_of_an_or_reads_its_creatures():
    wings = card_per_use(
        test_card("Broken Wings"), _link("Broken Wings"), LIMITED, "theirs"
    )
    plummet = card_per_use(test_card("Plummet"), _link("Plummet"), LIMITED, "theirs")
    assert wings == pytest.approx(plummet, abs=0.02)


def test_a_counter_the_card_puts_on_what_it_targets_is_its_own():
    """Floodpits Drowner stuns the creature it later asks a stun counter of: its own
    placement, not the board's share of creatures with any counter (by hand: .54)."""
    assert 0.5 < _kills("Floodpits Drowner") < 0.58


def test_a_card_that_shuffles_itself_away_with_its_target_is_given_up():
    links = deaths.card_leave_links(test_card("Floodpits Drowner"))
    own = [lk for lk in links if lk.whose == "self"]
    assert [(lk.role, lk.route, lk.to, lk.gives_up) for lk in own] == [
        ("cost", "move", "library", True)
    ]


@pytest.mark.parametrize("name", ["Gumdrop Poisoner", "Stalactite Stalker"])
def test_a_count_that_is_mostly_nothing_is_no_kill_of_any_size(name):
    """Left open until the slice open-top-4a read its size (the life gained this turn,
    its own power as it is given up): never what a kill of any size takes."""
    card, link = test_card(name), _link(name)
    any_size = replace(link, by_own_power=False, amount=None, amount_at=None)
    most = card_link_impact(card, any_size, LIMITED, "theirs")
    assert 0 < impact(card, LIMITED, "theirs")[0] < 0.9 * most
