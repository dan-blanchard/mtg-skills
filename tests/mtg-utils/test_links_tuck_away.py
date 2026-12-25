"""A creature put into its owner's library comes back (ADR-0070's amendment "a creature
put into its owner's library"): `impact.kept_away` over the library's places in
`data/bounce_away.json`, and the draw it costs its owner. Every figure was worked by hand
on the base's code, from the card's printed words (`impact/tuck-away/hand.md`)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import families, impact
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, plain_kill
from mtg_utils._analysis.links.labels import creature_removals, removes_for_a_row
from mtg_utils.testkit import test_card


def _tuck(name: str):
    return next(x for x in card_leave_links(test_card(name)) if x.to == "library")


@pytest.mark.parametrize(
    ("name", "place", "limited"),
    [
        # "Put target creature on top of its owner's library", a sorcery
        ("Anchor to the Aether", "top", 0.327),
        # "on their choice of the top or bottom of their library"
        ("Run Out of Town", "top_or_bottom", 0.472),
        # "second from the top or on the bottom"
        ("Trickster's Stratagem", "second_or_bottom", 0.540),
        ("Isolation at Orthanc", "second", 0.526),
        # "Enchanted creature's owner shuffles it into their library", an ability
        ("Watery Grasp", "shuffled", 0.602),
    ],
)
def test_a_creature_put_into_a_library_counts_the_turns_it_is_away(
    name: str, place: str, limited: float
) -> None:
    card = test_card(name)
    assert _tuck(name).place == place
    got = impact.impact(card, LIMITED, "theirs")[0]
    assert limited - 0.005 <= got <= limited + 0.005
    assert creature_removals(card, LIMITED) == pytest.approx(got)


def test_an_instant_on_top_reads_the_instants_row_on_commander() -> None:
    card, link = test_card("Griptide"), _tuck("Griptide")
    assert impact.library_row(card, link) == "top: instant"
    assert impact.library_row(test_card("Anchor to the Aether"), link) == "top: sorcery"
    assert 0.320 <= impact.impact(card, COMMANDER, "theirs")[0] <= 0.330


def test_a_kicker_sends_it_to_the_bottom_for_good() -> None:
    """Rona's Vortex: to its owner's hand, or kicked on the bottom of their library."""
    card = test_card("Rona's Vortex")
    links = [x for x in card_leave_links(card) if x.whose == "theirs"]
    away = {x.to: impact.kept_away(card, x, LIMITED) for x in links}
    assert 0.505 <= away["hand"] <= 0.515
    assert 0.995 <= away["library"] < 1
    assert _tuck("Rona's Vortex").place == "bottom"


@pytest.mark.parametrize(
    ("name", "place"),
    [
        ("Temporal Cleansing", "second_or_bottom"),
        ("Riptide Gearhulk", "third"),
        # "Its owner may put it on top ... If they didn't ..., they put it on the bottom"
        ("Clash of Elements", "top_or_bottom"),
        # "just beneath the top X cards of that library"
        ("Unexpectedly Absent", "deeper"),
        # every creature at once
        ("Terminus", "bottom"),
        ("Chaos Warp", "shuffled"),
        # "you may put it on your choice of the top or bottom": not its owner's
        ("Arashin Sovereign", "another's choice"),
    ],
)
def test_the_place_is_the_trees(name: str, place: str) -> None:
    assert _tuck(name).place == place


def test_no_other_move_names_a_place() -> None:
    assert not any(x.place for x in card_leave_links(test_card("Unsummon")))
    assert not any(x.place for x in card_leave_links(test_card("Swords to Plowshares")))


def test_a_place_nobody_counted_is_read_whole_and_marked() -> None:
    card, link = test_card("Unexpectedly Absent"), _tuck("Unexpectedly Absent")
    assert impact.kept_away(card, link, LIMITED) == 1.0
    notes: list[str] = []
    families._leave_value(card, link, "theirs", LIMITED, notes.append)
    assert notes == ["stated"]
    assert families._leave_inputs(card, link, LIMITED) == families.UNCOUNTED_PLACE


def test_a_place_one_card_was_counted_for_says_so() -> None:
    card, link = test_card("Riptide Gearhulk"), _tuck("Riptide Gearhulk")
    said = {b.name: families._leave_inputs(card, link, b) for b in (LIMITED, BRAWL)}
    assert said["limited"].startswith("measured: its time away counted on the one card")
    assert said["brawl"].startswith("carried: ")
    assert not families._leave_inputs(test_card("Griptide"), _tuck("Griptide"), LIMITED)


def test_an_ability_that_shuffles_reads_the_abilities_row() -> None:
    grasp, warp = test_card("Watery Grasp"), test_card("Chaos Warp")
    assert impact.library_row(grasp, _tuck("Watery Grasp")) == families.BY_AN_ABILITY
    assert impact.library_row(warp, _tuck("Chaos Warp")) == "shuffled"
    # it was counted on such abilities: nothing stated about it on limited
    notes: list[str] = []
    families._leave_value(grasp, _tuck("Watery Grasp"), "theirs", LIMITED, notes.append)
    assert notes == []


def test_such_a_card_stays_on_the_removal_row_its_number_fell_under() -> None:
    """The digest's G780: it costs its owner the draw, so it is the removal it was."""
    card = test_card("Griptide")
    share = creature_removals(card, COMMANDER) / plain_kill(COMMANDER)
    assert share < COMMANDER.removal_fraction
    assert removes_for_a_row(card, COMMANDER)
    whole = impact.impact(card, COMMANDER, "theirs", tucks_whole=True)[0]
    assert whole == pytest.approx(0.5628, abs=0.001)  # what it read before
    # a return to hand gets no such reading: the draw stays its owner's
    assert not removes_for_a_row(test_card("Man-o'-War"), COMMANDER)


def test_a_permanent_that_is_no_creature_is_away_for_the_same_share() -> None:
    card, link = test_card("Plow Under"), _tuck("Plow Under")
    share = nc.in_a_library(card, link, LIMITED, "theirs")
    assert 0.40 < share < 0.55  # the top's sorceries .32 .45 .50, a land stays longer
    whole = nc.link_removed(card, link, LIMITED, "theirs")
    took = nc.link_taken(card, link, LIMITED, "theirs")
    assert took.kinds.total == pytest.approx(whole.kinds.total * share)
    assert nc.LIBRARY_CARRIED in took.words
    got = nc.permanents_removed(card, LIMITED)
    assert got.theirs.kinds.total == pytest.approx(took.kinds.total)
    # your own side, and a return to hand, are counted whole
    assert nc.in_a_library(card, link, LIMITED, "yours") == 1
    back = next(x for x in card_leave_links(test_card("Boomerang")) if x.to == "hand")
    assert nc.in_a_library(test_card("Boomerang"), back, LIMITED, "theirs") == 1
