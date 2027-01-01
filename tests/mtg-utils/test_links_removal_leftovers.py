"""Removal and draw numbers that read too much or too little (ADR-0070's amendment
"removals that end, and returns that need a card"): real cards, the public entries, hand
values worked before the code (``impact/removal-leftovers/hand.py``)."""

import hashlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links, feeds, unit_leave_waits
from mtg_utils._analysis.links.draw_impact import cards_gained, milled_word
from mtg_utils._analysis.links.draws import PUT_THIS_TURN, card_draw_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED, impact
from mtg_utils._analysis.links.noncreature_impact import permanents_removed
from mtg_utils._card_ir.misparsed_shapes import correct_misparsed_shapes
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card, test_phase_records

BOARDS = (LIMITED, BRAWL)


def _near(value: float, hand: float) -> bool:
    return 0.92 * hand < value < 1.08 * hand


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # a Saga's exile it returns two chapters later: two turns of the creature's stay
        ("The Princess Takes Flight", (0.433, 0.344)),
        # the overload alone at seven mana, as Evacuation there (1.383, 0.984), and a
        # return to hand: the share of the turns away (.56, .54) of it
        ("Cyclonic Rift", (0.773, 0.528)),
        # the back's sweep from the turn it turns, not from the cast: .165 and .105 at
        # its kind's share, its own 2.25 and 2.05 times that
        ("Voldaren Pariah // Abolisher of Bloodlines", (0.371, 0.215)),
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
        ("Archaeomancer", (0.7291, 0.530)),  # from the code
        ("Gravedigger", (0.6996, 0.509)),  # from the code
    ],
)
def test_a_return_made_at_the_cast_reads_the_share_at_the_cast(name, hand):
    got = [cards_gained(test_card(name), board) for board in BOARDS]
    assert got == [pytest.approx(h, abs=2e-3) for h in hand], got


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # the card's casts times the share at the cast: any card .965, a permanent
        # card .926, two creature cards .849 a card
        ("Eternal Witness", 0.768, 0.599),
        ("Regrowth", 0.717, 0.562),
        ("Bala Ged Recovery // Bala Ged Sanctuary", 0.699, 0.545),
        ("Elvish Regrower", 0.6996, 0.509),  # from the code
        ("Fight On!", 1.230, 0.960),
        ("Dutiful Return", 1.191, 0.844),
        # .743 casts x (2 cards x .849 found - .75 the discard): the found share
        # scales the return alone, never the discard beside it
        ("Macabre Waltz", 0.705, 0.552),
        # "noncreature, nonland card": the instants and sorceries' row
        ("Warden of the Eye", 0.6821, 0.469),  # from the code
    ],
)
def test_the_wider_kinds_at_the_cast(name, limited, brawl):
    got = [cards_gained(test_card(name), board) for board in BOARDS]
    assert got == [pytest.approx(h, abs=2e-3) for h in (limited, brawl)], got


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "limited"),
    [
        # X cards: not a number of cards the share was counted on
        ("Divergent Equation", 1.274),
        # an ability used later, not at the cast
        # .349 as if given up the first turn it can be: a land is given up late, .24 of
        # the copies seen (data/land_uses.json), and finds a creature card .8 of the time
        ("Memorial to Folly", 0.193),
        # its own line mills first (read-tenth-A, RM.1): a land there the turn
        # before, or among the three milled: 0.795 x 0.8365
        ("Pothole Mole", 0.6673),  # from the code
    ],
)
def test_returns_that_do_not_read_the_cast_share(name, limited):
    got = cards_gained(test_card(name), LIMITED)
    assert got == pytest.approx(limited, abs=2e-3)


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        # "..., then discard a card": the discard is made whatever the return found
        # (the instant's return carries it; the sorcery's has none). One of either is
        # there at .965 of the .725 casts; instants are .46 of them, sorceries .56:
        # 1 - .035 ** .46 = .79 and .85, less the card discarded, a quarter of one back
        ("Shreds of Sanity", 0.641, 0.500),
        # "you may discard a card. If you do, return ...": the discard is the
        # return's price, paid only where the return has its card: the whole use
        # takes the found share, as before the mend (targets before costs:
        # CR 601.2c, 601.2h); counts3-b: x .9601, a card in hand as it arrives
        ("Toph, Hardheaded Teacher", 0.174, 0.128),
    ],
)
def test_the_found_share_scales_the_gain_alone_only_before_a_later_discard(
    name, limited, brawl
):
    got = [cards_gained(test_card(name), board) for board in BOARDS]
    assert got == [pytest.approx(h, abs=2e-3) for h in (limited, brawl)], got


def test_a_discard_that_is_a_price_is_not_given_up_where_nothing_was_found():
    """A return bought by a discard (a cost, or "discard a card. If you do") is
    never worth less than nothing: the discard is not made without the return."""
    from mtg_utils._analysis.links.draws import card_draw_links

    card = test_card("Toph, Hardheaded Teacher")
    (link,) = [
        k for k in card_draw_links(card) if k.route == "to_hand" and k.grave_kind
    ]
    assert link.discard_when == "before"
    assert cards_gained(card, LIMITED) > 0


@pytest.mark.parametrize("name", ["Lore Drakkis", "Boneyard Lurker"])
def test_a_mutate_return_is_made_at_the_cast(name):
    link = next(k for k in card_draw_links(test_card(name)) if k.route == "to_hand")
    assert link.repeatable
    assert link.own_moment


@pytest.mark.parametrize("name", ["Samwise the Stouthearted", "Salvager of Ruin"])
def test_a_card_put_there_this_turn_waits_for_a_creature_to_go(name):
    # read since packet effects-3 (row R2D.this-turn.e3): the share of rounds one goes
    assert 0.1 < cards_gained(test_card(name), LIMITED) < 0.4
    link = next(k for k in card_draw_links(test_card(name)) if k.route == "to_hand")
    assert link.this_turn == "round"
    assert milled_word(link) != PUT_THIS_TURN


# invariant: with Yangchen's own share of turning over the back's part goes from .031 to
# .033 only (.6428 before, .6445 now), inside the range
@pytest.mark.parametrize(
    ("name", "limited"),
    [
        # both faces' kills added: front .611, and an airbend (.44 away) on a second
        # spell of a turn while the back is up: .17 of them by hand, .067 (the code
        # reads .034 on its own turns: LOW by the turn it turns)
        ("The Legend of Yangchen // Avatar Yangchen", 0.6445),
        # a return to hand: the share away (.53) of .409
        ("Renet, Temporal Apprentice", 0.2226),  # from the code
    ],
)
def test_more_creatures_removed_by_hand(name, limited):
    got = impact(test_card(name), LIMITED, "theirs")[0]
    assert got == pytest.approx(limited, abs=2e-3)


def test_a_retype_to_a_vehicle_removes_nothing():
    assert not card_leave_links(test_card("Swift Reconfiguration"))


def test_a_noncreature_sweep_waits_for_no_full_board():
    taken = permanents_removed(test_card("Filter Out"), LIMITED).theirs
    assert taken.kinds.artifact == pytest.approx(0.187, abs=2e-3)


def test_the_returns_at_the_cast_file_is_pinned():
    path = files("mtg_utils").joinpath("data", "returns_at_the_cast.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "eda9164cd1297f2b6c7c129d7ebaf3842a8eb2b202e7272eabac51a1f76cc6d7"
    )


def test_a_sweep_of_nonland_permanents_counts_brawls_artifacts():
    taken = permanents_removed(test_card("River's Rebuke"), BRAWL).theirs
    assert 0.15 < taken.kinds.artifact < 0.18
    assert 0.1 < taken.kinds.enchantment < 0.125
    assert taken.alternative.total == 0


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    # an exile until its host leaves at the host's share (.69, .73 of 0.766, 0.598); a
    # return of all creatures at the share away (.54, .53 of 1.897, 0.887)
    [
        ("Banisher Priest", 0.5309, 0.4367),
        ("Evacuation", 1.0273, 0.4657),
    ],  # from the code
)
# no leftover's reading moves the plain kinds: only the share of the turns away does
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
    {E}. It deals that much damage": phase reads the amount as a trigger's event (and
    the victim as its source, before v0.155.0). The stage makes it three damage to the
    target."""
    for name in ("Galvanic Discharge", "Harnessed Lightning"):
        (rec,) = test_phase_records(name)
        body = rec["abilities"][0]["sub_ability"]["sub_ability"]["sub_ability"]
        assert body["effect"]["amount"]["qty"]["type"] == "EventContextAmount", (
            "misparsed_shapes energy-paid damage: RETIRE-READY — delete its row "
            "and this canary."
        )
        after = correct_misparsed_shapes(rec)["abilities"][0]["sub_ability"]
        effect = after["sub_ability"]["sub_ability"]["effect"]
        assert effect["target"] == {"type": "ParentTarget"}
        assert effect["amount"] == {"type": "Fixed", "value": 3}


def test_a_retyped_creature_leaves_no_battlefield():
    # Imprisoned in the Moon makes its creature a land: a removal, and nothing
    # left for a "leaves the battlefield" trigger to see (CR 603.6c)
    waits = [
        wait
        for tree in trees_for(test_card("Extractor Demon"))
        for unit in tree.units
        for wait in unit_leave_waits(tree, unit)
        if not wait.by_self
    ]
    links = card_leave_links(test_card("Imprisoned in the Moon"))
    assert waits
    assert links
    assert not any(feeds(link, wait) for link in links for wait in waits)
