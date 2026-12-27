"""p4-boosts-1: bestowed counted boosts, a back that comes as its front dies, an
opponent's offer turned down, haste on just-made tokens, leaving without dying, a flash
Aura's save, face-down creatures. Each range is a hand figure a tenth or more either way."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import rare_conditions
from mtg_utils._analysis.links.impact import LIMITED

HASTE = "theirs, attacks of your creatures it gives haste"


def _figures(name: str, family: str) -> dict[str, float]:
    read = vr.readout_json(vr.card_readout(testkit.test_card(name), LIMITED))
    return {f["part"]: f["value"] for f in read["families"][family]["figures"]}


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # two counters x cast .871 x delivered .95 x what a taken offer leaves, .3
        ("Terrapact Intimidator", "boosts", "counters placed", 0.45, 0.55),
        # worth no more bestowed than as a creature: never its own size a second time
        ("Nighthowler", "boosts", "yours", 0.0, 0.3),
        # bestowed 13.1 against 13.6 as a creature on own turn 4, 12.2 against 12.4 on
        # turn 6: +2/+2 and flying are worth about what its own body is
        ("Detective's Phoenix", "boosts", "yours", 0.0, 0.05),
        # dies in .42 of the seen copies: that much of a two-mana equip's +1/+1
        (
            "Harvest Hand",
            "boosts",
            "turned over: yours",
            0.695,
            1.11,
        ),  # the step on the same creature, 2026-12-25
        # 2.77 turns out x .05 to .13 of yours leaving alive a round x .95
        ("Three Tree Scribe", "boosts", "counters placed", 0.19, 0.29),
        # two 1/1s a seen copy, each attacking on its first able turn and not blocked .36
        ("Mardu Monument", "boosts", HASTE, 0.6, 0.85),
        # .062 creatures kept a seen copy, the turn's combat with them, x about ten
        # points each
        ("Shardmage's Rescue", "protection", "yours", 0.54, 0.70),
        # half of +1/+1 on each of your creatures x the ladder's .3
        (
            "Secret Plans",
            "boosts",
            "yours",
            0.606,
            0.957,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_the_hand_figures(name, family, part, low, high):
    assert low <= _figures(name, family)[part] <= high


def test_a_token_that_attacks_beside_the_other_grows():
    bodies = _figures("Invasion of Kylem", "creature tokens' bodies")
    # .16 at the share of every such Siege's casts, .58 / .41 of it at Kylem's own
    assert (
        0.411 <= bodies["turned over: their own boosts"] <= 0.555
    )  # the step on the same creature, 2026-12-25


def test_a_land_behind_is_no_back_that_comes_as_its_front_dies():
    # an Ojer's land would read as your land drop, and it is one more
    assert bf.died_back(testkit.test_card("Ojer Taq, Deepest Foundation")) is None
    assert bf.died_back(testkit.test_card("Harvest Hand")) is not None


def test_a_front_read_alone_still_arrives_as_its_back():
    assert set(_figures("Harvest Hand", "arrivals")) == {"yours noncreature"}


def test_evidence_waits_for_a_graveyard_that_pays_it():
    # counted at a total of 6 (data/ways_given.json): .0036 on turn 3, .634 on turn 7
    early, late = (rare_conditions.evidence(6, turn) for turn in (3, 7))
    assert early < 0.01
    assert 0.6 < late < 0.67
    # a total of 4 asks no more cards than 6 does from turn 5 on, one fewer before it
    assert rare_conditions.evidence(4, 7) == late
    assert 0.02 < rare_conditions.evidence(4, 3) < 0.035
    assert rare_conditions.evidence(8, 7) < late
    assert rare_conditions.evidence(0, 3) == 1
    # a forage: three cards there, .737 on turn 7, or a Food, .239: .80
    assert 0.77 < rare_conditions.forage(7, LIMITED) < 0.83


def test_a_token_made_when_something_dies_may_come_on_their_turn():
    # Krenko's Goblin attacks at once where the artifact goes on your own turn: about
    # half of .563 Goblins x .365 of an attack (each turn's would be .205)
    assert 0.08 <= _figures("Krenko, Baron of Tin Street", "boosts")[HASTE] <= 0.13
