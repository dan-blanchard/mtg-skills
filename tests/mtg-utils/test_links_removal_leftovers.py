"""Removal and draw numbers that read too much or too little (ADR-0070's amendment
"removals that end, and returns that need a card"): real cards, the public entries, hand
values worked before the code (``impact/removal-leftovers/hand.py``)."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils._analysis.links.noncreature_impact import permanents_removed
from mtg_utils._card_ir.misparsed_shapes import correct_misparsed_shapes
from mtg_utils.testkit import test_card, test_phase_records

BOARDS = (LIMITED, BRAWL)


def _near(value: float, hand: float) -> bool:
    return 0.92 * hand < value < 1.08 * hand


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # a Saga's exile it returns two chapters later: two turns of the creature's stay
        ("The Princess Takes Flight", (0.42, 0.335)),
        # the overload alone at seven mana, as Evacuation there
        ("Cyclonic Rift", (1.383, 0.984)),
        # the back's sweep from the turn it turns, not from the cast
        ("Voldaren Pariah // Abolisher of Bloodlines", (0.165, 0.105)),
    ],
)
def test_creatures_removed(name, hand):
    got = [impact(test_card(name), board, "theirs")[0] for board in BOARDS]
    assert all(_near(v, h) for v, h in zip(got, hand, strict=True)), got


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # the plain card's casts (.749, Brawl .550) times the share at the cast:
        # an instant or sorcery .965, a creature card .926
        ("Archaeomancer", (0.723, 0.530)),
        ("Gravedigger", (0.694, 0.509)),
    ],
)
def test_a_return_made_at_the_cast_reads_the_share_at_the_cast(name, hand):
    got = [cards_gained(test_card(name), board) for board in BOARDS]
    assert got == [pytest.approx(h, abs=2e-3) for h in hand], got


@pytest.mark.parametrize(
    ("name", "limited"),
    [
        # two creature cards: the share of all turns, as before
        ("Macabre Waltz", 0.344),
        # X cards: not the one card the share was counted on
        ("Divergent Equation", 1.274),
        # any card: the file holds no such kind
        ("Eternal Witness", 0.461),
        # an ability used later, not at the cast
        ("Memorial to Folly", 0.349),
    ],
)
# invariant: these returns keep the base's share
def test_other_returns_keep_the_share_of_all_turns(name, limited):
    got = cards_gained(test_card(name), LIMITED)
    assert got == pytest.approx(limited, abs=2e-3)


def test_the_returns_at_the_cast_file_is_pinned():
    path = files("mtg_utils").joinpath("data", "returns_at_the_cast.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "5ac7dd36627cf5ce762e688259d3d1a268d777b89930306c43845b7f8a7f5153"
    )


def test_a_sweep_of_nonland_permanents_counts_brawls_artifacts():
    taken = permanents_removed(test_card("River's Rebuke"), BRAWL).theirs
    assert 0.15 < taken.alternative.artifact < 0.18
    assert 0.1 < taken.alternative.enchantment < 0.125


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [("Banisher Priest", 0.766, 0.598), ("Evacuation", 1.897, 0.887)],
)
# invariant: the plain kinds hold on the base
def test_the_plain_sisters_do_not_move(name, limited, brawl):
    assert impact(test_card(name), LIMITED, "theirs")[0] == pytest.approx(
        limited, abs=1e-3
    )
    assert impact(test_card(name), BRAWL, "theirs")[0] == pytest.approx(brawl, abs=1e-3)


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # an Aura that sets its creature's types: one removal, as Oblivion Ring
        ("Imprisoned in the Moon", 0.737, 0.615),
        ("Minimus Containment", 0.737, 0.615),
        # 5 damage only to a creature with a +1/+1 counter, at that count
        ("Bring Low", 0.626, 0.435),
        # the three energy it gives, as damage
        ("Galvanic Discharge", 0.650, 0.531),
        ("Harnessed Lightning", 0.651, 0.502),
    ],
)
def test_more_readings(name, limited, brawl):
    got = [impact(test_card(name), board, "theirs")[0] for board in BOARDS]
    assert got == [pytest.approx(limited, abs=2e-3), pytest.approx(brawl, abs=2e-3)]


def test_a_creature_hand_back_on_leaving_is_an_exile_until_it_leaves():
    link = impact(test_card("Fear of Abduction"), LIMITED, "theirs")[1]
    assert link is not None
    assert (link.back, link.returns) == ("until_leaves", "leaves")


@pytest.mark.retirement_canary
def test_energy_paid_damage_canary():
    """ "Choose target creature. You get {E}{E}{E}, then you may pay any amount of
    {E}. It deals that much damage": phase reads the amount as a trigger's event
    and the victim as its source. The stage makes it three damage to the target."""
    for name in ("Galvanic Discharge", "Harnessed Lightning"):
        (rec,) = test_phase_records(name)
        body = rec["abilities"][0]["sub_ability"]["sub_ability"]["sub_ability"]
        assert body["effect"]["target"]["type"] == "TriggeringSource", (
            "misparsed_shapes energy-paid damage: RETIRE-READY — delete its row "
            "and this canary."
        )
        after = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
        effect = after["sub_ability"]["sub_ability"]["effect"]
        assert effect["target"] == {"type": "ParentTarget"}
        assert effect["amount"] == {"type": "Fixed", "value": 3}
