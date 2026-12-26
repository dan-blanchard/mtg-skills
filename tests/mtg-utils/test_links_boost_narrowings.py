"""Slice `boost-narrowings`: which creature a boost reaches, and when, on real cards
through the public numbers. Each range stands around a figure worked by hand on the
base's primitives before the code (``impact/boost-narrowings/hand.txt``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.ability_boost_impact import ability_boosts
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card

BOARDS = (LIMITED, BRAWL)


def _part(name: str, board, *, turn: bool = False, held: str = "") -> bi.Part:
    """The card's one part whose unit the slice reads."""
    card = test_card(name)
    parts = (ability_boosts if turn else bi.boosted)(card, board).parts
    units = {lk.unit for lk in card_boost_links(card) if not held or lk.held == held}
    return next(p for p in parts if p.unit in units and p.value)


@pytest.mark.parametrize(
    ("name", "row", "limited", "brawl"),
    [
        (
            "Civil Servant",
            "NB.7",
            0.0818,
            0.0119,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        (
            "Due Diligence",
            "NB.1",
            0.328,
            0.130,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_one_turn_boost_reads_its_row(name, row, limited, brawl):
    for board, by_hand in zip(BOARDS, (limited, brawl), strict=True):
        part = _part(name, board, turn=True, held="turn")
        assert part.value == pytest.approx(by_hand, rel=0.15)
        assert part.status == qp.QUICK, row


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        (
            "Acrobatic Cheerleader",
            1.028,
            0.969,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        ("Nazgûl", 1.961, 1.695),  # the step on the same creature, 2026-12-25
        (
            "Raucous Entertainer",
            0.832,
            0.802,  # the step on the same creature, 2026-12-25
        ),  # the step on the same creature, 2026-12-25
        ("Barrensteppe Siege", 9.08, 5.67),  # the step on the same creature, 2026-12-25
    ],
)
def test_a_lasting_boost_reads_its_row(name, limited, brawl):
    for board, by_hand in zip(BOARDS, (limited, brawl), strict=True):
        part = _part(name, board, held="counter")
        assert part.value == pytest.approx(by_hand, rel=0.15)
        assert part.status == qp.QUICK


def test_an_anthem_of_enchanted_creatures_reaches_the_one_that_wears_an_aura():
    """By hand on the Aura's own count: 1.016 and .390."""
    card = test_card("A Tale for the Ages")
    (link,) = card_boost_links(card)
    assert link.narrowed == ("HasAttachment:Aura",)
    for board, by_hand in (
        (LIMITED, 0.560),
        (BRAWL, 0.212),  # the step on the same creature, 2026-12-25
    ):  # the step on the same creature, 2026-12-25
        assert bi.link_boosted(link, card, board).value == pytest.approx(
            by_hand, rel=0.1
        )


# invariant: an Equipment the card makes is equipped at a turn no count gives
def test_a_card_that_makes_its_own_equipment_is_left_unread(monkeypatch):
    # an Aura it makes is read (test_links_road_boost_counts.py); so is the Talent's
    # Sword since p3-boosts-1: its second level puts it on each turn for nothing.
    # Without that trigger only the paid equip is left, and no count says when.
    card = test_card("Blacksmith's Talent")
    links = card_boost_links(card)
    link = next(lk for lk in links if lk.held == "static")
    assert bi.link_boosted(link, card, LIMITED).value > 0
    paid = tuple(lk for lk in links if lk.moves != "another")
    monkeypatch.setattr(bi, "card_boost_links", lambda _card: paid)
    part = bi.link_boosted(link, card, LIMITED)
    assert (part.value, bool(part.word)) == (0.0, True)


def test_a_choice_of_kinds_that_entered_this_turn_keeps_the_kinds():
    card = test_card("Oakhollow Village")
    link = next(lk for lk in card_boost_links(card) if lk.held == "counter")
    assert link.narrowed[0].startswith("Either:Subtype:Frog")
    part = bi.link_boosted(link, card, LIMITED)
    assert part.status == "quick pass"  # each type's own entering (NB.3)


def test_a_sieges_mode_is_marked_as_an_option():
    (link,) = card_boost_links(test_card("Barrensteppe Siege"))
    assert (link.option.option, link.option.printed) == (0, 2)


def test_target_mount_or_vehicle_reads_the_mounts():
    card = test_card("Daring Mechanic")
    (link,) = card_boost_links(card)
    whole = bi.link_boosted(bi.replace(link, narrowed=()), card, LIMITED).value
    assert 0.03 < bi.link_boosted(link, card, LIMITED).value < 0.25 * whole


def test_this_or_another_human_is_the_counted_humans():
    (link,) = card_boost_links(test_card("Erkenbrand, Lord of Westfold"))
    assert link.event_row == "enters:Subtype:Human"
    # .22 for the others that enter, .42 as it arrives itself
    assert (
        0.255 < ability_boosts(test_card(link.card), LIMITED).parts[0].value < 0.407
    )  # the step on the same creature, 2026-12-25


def test_the_first_instant_or_sorcery_each_turn_is_one_a_turn():
    links = card_boost_links(test_card("Aquatic Alchemist // Bubble Up"))
    link = next(lk for lk in links if lk.held == "turn")
    assert (link.event_row, link.event_once) == ("cast:instant_sorcery", True)


def test_the_kind_a_tap_price_names_is_a_fact():
    (link,) = card_boost_links(test_card("Civil Servant"))
    assert (link.price, link.price_kind) == ("tap", "Subtype:Citizen")


def test_a_boost_with_no_narrowing_and_no_condition_does_not_move():
    # invariant: the slice reads only links the number left unsized
    card = test_card("Glorious Anthem")
    figures = [bi.boosted(card, b).parts[0].value for b in BOARDS]
    assert figures == pytest.approx([4.82246, 2.72009], abs=1e-4)  # from the code
