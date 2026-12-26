"""An exile returned under your control is removal (ADR-0070's amendment of
that name; the coordinator's G122 (3)): ``deaths.kept_by_you``, read by the
removal label (``labels.removes``) and the removal number (``impact``), on
real cards (``mtg_utils.testkit``). An opponent's permanent the same ability
returns under its controller's control does not come back to its own
controller (CR 400.7, 110.2, 110.2a); a permanent of your own it takes is a
blink as before."""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links import impact, labels
from mtg_utils._analysis.links.deaths import card_leave_links, kept_by_you
from mtg_utils._analysis.links.families import card_row
from mtg_utils.testkit import snapshot_records, test_card, test_signals

# "Exile target creature. ... At the beginning of your next end step, put it
# onto the battlefield under your control." / "Exile target creature or
# planeswalker. If that permanent's mana value was 3 or less, return it to the
# battlefield tapped under your control."
_UNDER_YOU = ("Housemeld", "Vindictive Triumph")


def _idents(name: str, keys: set[str]) -> set[str]:
    return {
        f"{s.key}|{s.scope}|{s.subject}" for s in test_signals(name) if s.key in keys
    }


@pytest.mark.parametrize("name", _UNDER_YOU)
def test_an_opponents_permanent_returned_under_your_control_is_removal(name):
    kept = [link for link in card_leave_links(test_card(name)) if kept_by_you(link)]
    assert kept
    for link in kept:
        assert labels.removes(link)
        assert labels.exiles_one(link)
        assert not labels.blinks(link)
        assert not labels.blinks_others(link)
    assert labels.is_removal(test_card(name))
    assert not labels.card_blink_key_view_links(test_card(name), "blink_flicker")


@pytest.mark.parametrize("name", _UNDER_YOU)
def test_its_keys_are_the_exile_removals_and_no_blink_makers(name):
    keys = {"exile_removal", "crime_makers", "blink_flicker", "self_blink"}
    assert _idents(name, keys) == {"exile_removal|you|", "crime_makers|you|"}


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # by hand: KILL_LEVEL 0.915 (E31, a timed single-target removal of an
        # opposing creature) x the Commander board's arrival row "removal|3",
        # summed over own turns 1..20 (0.86307: E29, limited's hold carried)
        # = 0.7897; the return's "if" gates no part of the exile (before the hold's level; repinned after slice H)
        ("Vindictive Triumph", 0.624, 0.632),  # repinned: hold's level (slice H)
        # the same at mana value 4: 0.915 x 0.84125 = 0.7697 (before the hold's level; repinned after slice H)
        ("Housemeld", 0.559, 0.566),  # repinned: hold's level (slice H)
    ],
)
def test_the_number_reads_the_exile_of_an_opposing_creature(name, low, high):
    got, link = impact.impact(test_card(name), impact.COMMANDER, "theirs")
    assert low < got < high
    assert link is not None
    assert kept_by_you(link)


def test_your_own_creature_returned_under_your_control_is_a_blink():
    # Housemeld's only link: of your own creature a blink, counted as no
    # removal of yours, and as a leave where blinks are asked for
    card = test_card("Housemeld")
    assert impact.impact(card, impact.COMMANDER, "yours")[0] == 0
    assert impact.impact(card, impact.COMMANDER, "yours", blinks=True)[0] > 0


def test_an_exile_that_returns_only_what_was_yours_removes_an_opponents():
    # "exile another target nonland permanent. If you controlled it, return it ...
    # Otherwise, its controller creates a 2/2": .873 turn-ups a copy seen, with an
    # opponent's creature to aim at on .915 of them = .80; aimed at your own it is the
    # blink it was, .873 re-entries
    card = test_card("Unyielding Gatekeeper")
    assert labels.is_removal(card)
    got, link = impact.impact(card, impact.LIMITED, "theirs")
    assert 0.76 < got < 0.84
    assert link is not None
    assert kept_by_you(link)
    assert 0.85 < bk.permanents_reentered(card, impact.LIMITED).aimed < 0.9
    # the exile is a removal on their side and the learned event on yours alone
    row = card_row(card, impact.LIMITED)
    leave = [lk for u in row["units"] for lk in u["links"] if lk["family"] == "leave"]
    assert [(lk["side"], "learned" in lk) for lk in leave] == [
        ("theirs", False),
        ("yours", True),
    ]
    assert not [line for line in ac.classify(row) if line.silent or line.owed]


@pytest.mark.parametrize("name", ["Flickerwisp", "Mystifying Maze"])
def test_a_flicker_returned_under_its_owners_control_is_unchanged(name):
    # "Return that card to the battlefield under its owner's control"
    card = test_card(name)
    assert not any(kept_by_you(link) for link in card_leave_links(card))
    assert not labels.is_removal(card)
    assert impact.impact(card, impact.COMMANDER, "theirs")[0] == 0


def test_a_blink_of_your_own_returned_under_your_control_is_unchanged():
    # "Exile target creature you control, then return that card to the
    # battlefield under your control."
    card = test_card("Cloudshift")
    links = card_leave_links(card)
    assert links
    assert not any(kept_by_you(link) for link in links)
    assert all(labels.blinks_others(link) for link in links)
    assert not labels.is_removal(card)
    assert impact.impact(card, impact.COMMANDER, "theirs")[0] == 0
    assert impact.impact(card, impact.COMMANDER, "yours")[0] == 0
    assert impact.impact(card, impact.COMMANDER, "yours", blinks=True)[0] > 0


def _counted_are_built(card: dict) -> list[str]:
    """Each link the removal number counts (``impact.counted_links``, on each
    side's share, with and without ``blinks``) that is no link the card's
    builder built (``deaths.card_leave_links``) as itself, as an equal, or as
    equal but for ``branch`` (``impact.arms_held`` takes ``branch`` entries
    off): the number counts links that exist."""
    loose = []
    for side in ("theirs", "yours", "any"):
        share = impact.side_share(side)
        built = card_leave_links(card, share)
        for blinks in (False, True):
            for link in impact.counted_links(card, blinks=blinks, share=share):
                if not any(
                    one is link
                    or one == link
                    or dataclasses.replace(one, branch=link.branch) == link
                    for one in built
                ):
                    loose.append(
                        f"{card['name']} {side} blinks={blinks}: {link.ability}"
                    )
    return loose


@pytest.mark.parametrize("name", _UNDER_YOU)
def test_the_number_counts_the_links_the_builder_built(name):
    assert _counted_are_built(test_card(name)) == []


def test_every_snapshot_card_counts_only_built_links():
    loose = [one for card in snapshot_records() for one in _counted_are_built(card)]
    assert loose == []
