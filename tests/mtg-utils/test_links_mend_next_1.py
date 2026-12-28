"""Faults a review of shapes-4 and p4-effects found, each mended in its shared
function."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import cast_turn, choices, labels
from mtg_utils._analysis.links.impact import COMMANDER, LIMITED, Board, bodies
from mtg_utils._analysis.value_readout import card_readout


def figure(name: str, family: str, part: str) -> float:
    """One part of a card's figures in the readout, 0 where it has none."""
    return sum(
        one.value
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# A LOSS NOBODY CAN PICK ROUND: a sacrifice of the target, damage equal to its own
# power, an exile for good. A fixed damage or -1/-1 counters go on one that lives, and
# nobody has to use Staff of Compleation.
@pytest.mark.parametrize(
    "name",
    [
        "Staff of Compleation",
        "Channeler Initiate",
        "Plague Belcher",
        "Defiant Greatmaw",
        "Soulstinger",
        "Reckless Rage",
        "Rile",
        "Lethal Sting",
        # a mode you can pass over, and what you airbend you may cast again
        "Airbender's Reversal",
        "Appa, Loyal Sky Bison",
    ],
)
def test_a_creature_you_can_pick_to_live_is_no_loss(name: str) -> None:
    assert figure(name, "removal", "yours") == 0
    assert figure(name, "removal", "yours: paid") == 0
    assert not any(
        labels.taken_from_you(testkit.test_card(name))(link)
        for link in labels.card_leave_links(
            testkit.test_card(name), labels.side_share("yours")
        )
        if link.targeted and link.whose == "yours"
    )


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .65 casts of the {R} half x .8 one there to be sacrificed
        ("Callous Sell-Sword // Burn Together", 0.45, 0.62),
        # .8 casts x .94: it deals itself its own power
        ("Self-Destruct", 0.65, 0.8),
        # a sorcery that does nothing but exile one of yours and make it a walker
        ("Enter the Eternities", 0.7, 0.86),
    ],
)
def test_a_loss_the_instruction_forces(name: str, low: float, high: float) -> None:
    assert low <= figure(name, "removal", "yours") <= high


# THE WARPED TURN is its controller's own: a land drop on it is read whole, not at half
# a round, and a boost on a landfall has that turn.
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .30 casts from exile, about own turn 8: a land drop there (.13 points at turn
        # 7, .06 at 9), power 2 or so doubled for a turn
        ("Mightform Harmonizer", "boosts", "yours", 0.038, 0.047),
        # .22 casts from exile x the land drop's share that turn (.41 at 7, .20 at 9)
        ("Eusocial Engineering", "tokens", "yours", 0.092, 0.112),
    ],
)
def test_the_warped_turn(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    whole = f"second cast (warp): {family}: {part}"
    assert low <= figure(name, "second cast", whole) <= high


def test_a_landfall_line_waits_on_the_warped_turn() -> None:
    read = card_readout(testkit.test_card("Mightform Harmonizer"), LIMITED)
    words = [w for f in read.families for one in f.figures for w in one.words]
    assert cast_turn.WARPED_NOTHING not in words


# AN OMEN'S HALVES: phase holds a second record of some fronts, with no layout.
@pytest.mark.parametrize(
    "name",
    [
        "Scavenger Regent // Exude Toxin",
        "Marang River Regent // Coil and Catch",
        "Bloomvine Regent // Claim Territory",
    ],
)
def test_an_omen_is_marked_by_half(name: str) -> None:
    oid = testkit.test_card(name)["oracle_id"]
    assert [half for half, _option in choices.halves(oid)] == name.split(" // ")


# A PUMP BESIDE A GRANTED TRIGGER is no bite's: "gains trample and 'Whenever this
# creature deals combat damage to a player, destroy target artifact'" is a trick.
@pytest.mark.parametrize(
    ("part", "low", "high"),
    [
        # .8 casts x the kills, keeps and damage counted on trample with +2/+2
        ("theirs, killed by a trick", 0.115, 0.155),
        ("yours, kept by a trick", 0.2, 0.26),
        ("theirs, a trick's damage", 0.75, 0.95),
    ],
)
def test_a_pump_beside_a_granted_trigger(part: str, low: float, high: float) -> None:
    assert low <= figure("Dreadmaw's Ire", "boosts", part) <= high
    assert figure("Dreadmaw's Ire", "removal", "theirs: artifact") > 0


def test_tokens_under_a_threshold_nobody_counts_get_no_boost() -> None:
    # five soul counters, a spell of each value in order: its own Spirits' +3/+3 is
    # left out (5.0 with it at the one condition value); what is left is other Spirits'
    assert (
        0.448 <= figure("Obscura Ascendancy", "boosts", "yours") <= 0.598
    )  # the step on the same creature, 2026-12-25


def test_mana_for_a_dear_spell_is_counted_not_assumed() -> None:
    # "five or more mana was spent": SOS casts 1.7 times the instants and sorceries of
    # every set, .87 of them on turns 5 to 9 while it is out, .28 of these for five or
    # more; its power is 3 after its own counter, .4 to .45 of the mana used: .29 to .33
    assert 0.24 <= figure("Molten-Core Maestro", "mana", "had a use") <= 0.38


def test_a_half_of_a_modal_card_is_no_mode_of_a_modal_spell() -> None:
    # "creatures your opponents control get -2/-0 until end of turn", on the spell half
    assert 0.45 <= figure("Beyeen Veil // Beyeen Coast", "boosts", "yours") <= 0.65


# "When this artifact enters, create two Gnome tokens" is made at the craft, by the
# counted share of copies crafted, not as the front is cast (1.66).
@pytest.mark.parametrize(
    ("board", "low", "high"), [(LIMITED, 0.18, 0.25), (COMMANDER, 0.45, 0.6)]
)
def test_a_crafted_back_that_is_no_creature_makes_its_tokens(
    board: Board, low: float, high: float
) -> None:
    card = testkit.test_card("Clay-Fired Bricks // Cosmium Kiln")
    assert low <= bodies(card, board) <= high


def test_tokens_under_a_counted_threshold_are_weighed_by_the_count() -> None:
    # delirium is counted: its Insects' +1/+1 on the turns you have four card types
    assert (
        1.47 <= figure("The Swarmweaver", "boosts", "yours") <= 2.04
    )  # the step on the same creature, 2026-12-25


def test_a_treasure_for_a_dear_spell_is_counted_too() -> None:
    # "at least four mana was spent": the stock's chance is the count's, not certain:
    # .325 Treasures, .54 of them used in the turns left: .177 by hand; FIN casts 1.3
    # times the noncreature spells: .24; its casts of four or more are 1.15 times the
    # joined share: .28
    assert 0.25 <= figure("Prompto Argentum", "mana", "had a use") <= 0.305
