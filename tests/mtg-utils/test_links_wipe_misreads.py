"""Seven link misreads fixed at their cause before the board-wipe lanes become
labels (ADR-0070's amendment "before the board-wipe lanes become labels: seven
link misreads fixed at their cause"), on real cards (ADR-0056)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BOARDS, side_share
from mtg_utils._analysis.links.labels import sweeps, sweeps_for_a_row
from mtg_utils._card_ir.crosswalk.reads import (
    RIDER_ATTACHED,
    RIDER_SAME_NAME,
)
from mtg_utils.testkit import test_card, test_phase_records


def _links(name: str):
    return card_leave_links(test_card(name), side_share("theirs"))


def _in_no_wipe_row(name: str) -> bool:
    return not any(sweeps_for_a_row(test_card(name), b) for b in BOARDS.values())


def _effect_tags(name: str) -> set[str]:
    out: set[str] = set()

    def walk(o):
        if isinstance(o, dict):
            if o.get("type"):
                out.add(o["type"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for rec in test_phase_records(name):
        walk(rec.get("abilities"))
    return out


# ── A. riders: a same-name or attached-to-it rider is no board wipe ─────────


@pytest.mark.parametrize("name", ["Homing Lightning", "Izzet Staticaster"])
def test_a_parked_same_name_rider_is_a_rider(name):
    """ "deals N damage to target creature and each other creature with the
    same name as that creature": the "each other" link rides on the target
    (``rider`` ``same_name``, as phase's typed ``SameNameAsParentTarget`` is),
    out of every wipe row; the targeted creature is its own link, no rider."""
    links = [link for link in _links(name) if link.route == "damage"]
    swept = [link for link in links if link.reach == "all"]
    (one,) = [link for link in links if link.reach == "one"]
    assert swept
    assert {link.rider for link in swept} == {RIDER_SAME_NAME}
    assert one.targeted
    assert not one.rider
    assert _in_no_wipe_row(name)


def test_a_parked_sweep_with_no_same_name_is_no_rider():
    """Incite Rebellion's "deal damage to that player and each creature that
    player controls": a sweep phase parks with no same name, no rider."""
    swept = [link for link in _links("Incite Rebellion") if sweeps(link)]
    assert swept
    assert not any(link.rider for link in swept)


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Homing Lightning", "Izzet Staticaster"])
def test_same_name_rider_is_still_parked_canary(name):
    """Retirement canary for ``recovery.SAME_NAME_AS_TARGET``: phase parks
    "and each other creature with the same name as that creature" as an
    ``Unimplemented`` residue. Fails once phase types it (a typed filter with
    ``SameNameAsParentTarget``, which ``reads.sweep_rider`` reads): then drop
    the mark and its use in ``deaths._recovered_link``."""
    assert "Unimplemented" in _effect_tags(name)
    assert "SameNameAsParentTarget" not in _effect_tags(name)


def test_up_to_one_equipment_attached_is_one_attached_equipment():
    """Light of Judgment's "Destroy up to one Equipment attached to that
    creature": phase chooses the Equipment into a tracked set and destroys the
    set; the link is that choice's one Equipment (reach one, rider
    ``attached``), no sweep."""
    (destroy,) = [
        link for link in _links("Light of Judgment") if link.route == "destroy"
    ]
    assert destroy.reach == "one"
    assert destroy.rider == RIDER_ATTACHED
    assert destroy.types == ("Artifact",)
    assert "Subtype:Equipment" in destroy.narrowed
    assert not destroy.targeted
    assert not sweeps(destroy)
    assert _in_no_wipe_row("Light of Judgment")


def test_destroy_the_rest_after_a_choice_is_still_a_sweep():
    """Duneblast's "Choose up to one creature. Destroy the rest.": its destroy
    is of what the choice left (``Not{InTrackedSet}``), not the chosen set: a
    sweep, as before."""
    (destroy,) = [link for link in _links("Duneblast") if link.route == "destroy"]
    assert destroy.reach == "all"
    assert not destroy.rider


# ── B. targets read as "each": an "each" spread over targets is no sweep ────


@pytest.mark.parametrize("name", ["Combo Attack", "Nahiri's Wrath"])
def test_each_spread_over_targets_is_targeted_removal(name):
    """ "Two target creatures your team controls each deal damage equal to
    their power to target creature" (a bite at one target); "deals damage … to
    each of up to X target creatures and/or planeswalkers" (the targets its
    controller chose, CR 115.1): the "each" spreads the verb over targets and
    names no mass object, so the link is targeted, reach one, and no sweep."""
    links = [link for link in _links(name) if link.route == "damage"]
    assert links
    assert all(link.reach == "one" for link in links)
    assert all(link.targeted for link in links)
    assert not any(sweeps(link) for link in links)
    assert _in_no_wipe_row(name)


def test_a_parked_each_creature_damage_sweep_still_sweeps():
    """Incite Rebellion's "deal damage to that player and each creature that
    player controls": its "each" names every creature that player controls, a
    sweep as before."""
    swept = [link for link in _links("Incite Rebellion") if link.route == "damage"]
    assert swept
    assert all(link.reach == "all" for link in swept)
    assert not any(link.targeted for link in swept)


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Combo Attack", "Nahiri's Wrath"])
def test_each_over_targets_is_still_parked_canary(name):
    """Retirement canary for ``recovery._each_over_targets_dropped``: phase
    parks these clauses as ``Unimplemented`` residues. Fails once phase types
    them (a ``DealDamage`` with a ``multi_target``, as Volcanic Salvo's "each
    of up to two target creatures and/or planeswalkers" is): then read that and
    drop the case."""
    assert "Unimplemented" in _effect_tags(name)
    assert "DealDamage" not in _effect_tags(name)


# ── C. side misreads: whose permanents a sweep takes ────────────────────────


def test_that_players_board_is_either_sides():
    """Ember Gale's "deals 1 damage to each white and/or blue creature that
    player controls" after "Creatures target player controls": the target
    player's creatures, an opponent's or yours (phase writes ``You``)."""
    (link,) = [link for link in _links("Ember Gale") if link.route == "damage"]
    assert link.whose == "either"
    assert link.one_player


def test_a_sweep_of_one_players_board_that_reads_right_is_unchanged():
    """Incite Rebellion's "each creature that player controls" (a recovered
    reading) is either side's, as before."""
    (link,) = [link for link in _links("Incite Rebellion") if link.route == "damage"]
    assert link.whose == "either"


def test_merfolk_tapped_to_pay_for_its_abilities_are_yours():
    """Vodalian War Machine's "When ~ dies, destroy all Merfolk tapped this
    turn to pay for its abilities": its abilities tap "an untapped Merfolk you
    control", so the Merfolk are yours (phase writes every Merfolk)."""
    (link,) = [
        link for link in _links("Vodalian War Machine") if link.route == "destroy"
    ]
    assert link.whose == "yours"
    assert "Subtype:Merfolk" in link.narrowed
