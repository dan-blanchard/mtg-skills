"""A delayed trigger's check of its own object reaches its link (ADR-0070's amendment
"a delayed trigger's check of its own object reaches its link"): phase puts the
check on the clause that creates the delayed triggered ability, and the link of
that ability's first instruction carries it as its narrowing
(``reads.delayed_object_check``, ``DeathLink.narrowed``), read through the links
real cards take and through the public entries on the real boards."""

from __future__ import annotations

from mtg_utils._analysis.job_quality import READS
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, impact
from mtg_utils.testkit import test_card

#: The half-width of the range around a hand value, well inside the move.
WITHIN = 0.002


def _delayed(name: str) -> list:
    return [
        link
        for link in card_leave_links(test_card(name))
        if link.delivery == "delayed" and link.creature
    ]


def test_berserks_destroy_takes_a_creature_that_attacked_this_turn():
    # "At the beginning of the next end step, destroy that creature if it
    # attacked this turn." The creating clause checks the destroy's own object
    # (phase's TargetMatchesFilter): what the link takes, no condition.
    links = _delayed("Berserk")
    assert links
    for link in links:
        assert link.narrowed == ("AttackedThisTurn",)
        assert not link.conditional


def test_berserks_number_reads_an_attacking_creature():
    # Commander: an instant of mana value 1, single-target removal of a
    # creature, cast in 0.8558 of seen copies (the removal class's arrival
    # on Commander's reaches); held until an attack, its attacker is there
    # (3 opponents x 1.64 creatures x 0.69 attacking = 3.39 >= 1), one taken, (before the hold's level; repinned after slice H)
    # at the kill level 0.915: 0.8558 x 0.915 = 0.7830 (before the hold's level; repinned after slice H), as it read before the
    # narrowing. Brawl: one opponent's attackers are fewer than one on
    # average, so the share of the turns one is there lowers it (0.726 before).
    commander, _ = impact(test_card("Berserk"), COMMANDER, "theirs")
    assert abs(commander - 0.6615) < WITHIN  # repinned: hold's level (slice H)
    brawl, _ = impact(test_card("Berserk"), BRAWL, "theirs")
    assert (
        abs(brawl - 0.5433) < WITHIN
    )  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)


def test_berserks_job_read_is_a_conditional_answer():
    # A narrowing that is no type word makes the answer conditional in the
    # interaction job read (0.57 as a plain kill before).
    assert READS["interaction"].score(test_card("Berserk")) == 0.35


def test_a_turned_over_check_is_not_carried():
    # "Destroy it at the beginning of the next end step if it didn't attack
    # this turn." (Nettling Imp): phase's Not(TargetMatchesFilter), which no
    # narrowing the board carries reads; the link reads as before, narrowed by
    # its target's own filter only.
    for link in _delayed("Nettling Imp"):
        assert link.narrowed == ("ControlledContinuouslySinceTurnBegan", "Non:Wall")
        assert not link.conditional


def test_a_creating_clause_condition_on_something_else_is_not_carried():
    # Goblin Ski Patrol's sacrifice at the next end step is created by an
    # ability whose condition is a count of what its controller controls, not
    # a check of the sacrificed object ("Activate only once and only if you
    # control a snow Mountain"): no narrowing, and its condition still read.
    links = [
        link
        for link in card_leave_links(test_card("Goblin Ski Patrol"))
        if link.delivery == "delayed"
    ]
    assert links
    assert not any(link.narrowed for link in links)
    assert all(link.conditional for link in links)


def test_a_creating_clause_condition_on_the_spell_is_no_narrowing():
    # "If this spell was kicked, sacrifice that creature at the beginning of
    # the next end step." (In Thrall to the Pit): the creating clause's check
    # is of the spell, not of the sacrificed object, so the link takes no
    # narrowing (that the kicker is not read as a condition here is the wider
    # reading, left out of this slice).
    links = _delayed("In Thrall to the Pit")
    assert links
    assert not any(link.narrowed for link in links)
