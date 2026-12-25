"""A creature put into its owner's library comes back (ADR-0070's amendment "a creature
put into its owner's library"): `impact.kept_away` over the library's places in
`data/bounce_away.json`, and the draw it costs its owner. Every figure was worked by hand
on the base's code, from the card's printed words (`impact/tuck-away/hand.md`)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import draw_impact, families, impact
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


def _their_draw(name: str, board):
    figures = families.by_name("draw").read(test_card(name), board, None)
    return next(f for f in figures if f.part == families.DRAW_THEIRS_GAINED)


@pytest.mark.parametrize(
    ("name", "limited"),
    [
        ("Anchor to the Aether", -0.615),
        ("Run Out of Town", -0.344),
        ("Trickster's Stratagem", -0.334),
        ("Isolation at Orthanc", -0.427),
    ],
)
def test_its_owner_draws_the_old_card_in_place_of_a_new_one(
    name: str, limited: float
) -> None:
    """Below zero on their side, once a creature really put there (CR 121.1)."""
    got = _their_draw(name, LIMITED)
    assert limited - 0.006 <= got.value <= limited + 0.006
    assert got.status == "carried"
    assert draw_impact.OLD_CARD_DRAWN in got.words


@pytest.mark.parametrize(
    "name",
    [
        "Watery Grasp",  # shuffled: what is drawn is as good as another card
        "Rona's Vortex",  # to hand, or kicked on the bottom
        "Condemn",  # on the bottom
        "Unexpectedly Absent",  # a place nobody counted
        "Swords to Plowshares",
        "Unsummon",
    ],
)
def test_no_draw_is_lost_where_the_card_is_not_drawn_again(name: str) -> None:
    for board in (LIMITED, BRAWL, COMMANDER):
        assert draw_impact.theirs_not_drawn(test_card(name), board) == 0
        assert _their_draw(name, board).value >= 0


def test_the_draw_is_counted_on_the_creatures_put_there_not_on_the_turns_away() -> None:
    card = test_card("Griptide")
    put = impact.impact(card, LIMITED, "theirs", tucks_whole=True)[0]
    cost = impact.bounce_away_input()["draw_it_costs"]["top"]
    lost = put * cost["drawn_again"] * cost["cards"]
    assert draw_impact.theirs_not_drawn(card, LIMITED) == pytest.approx(-lost)
    assert lost > impact.impact(card, LIMITED, "theirs")[0]


# invariant: a shuffled library costs no draw, so the figure is what it was
def test_what_an_opponent_draws_and_what_he_misses_are_one_figure() -> None:
    """Oblation's owner draws two cards and his library is shuffled: nothing missed."""
    card = test_card("Oblation")
    assert _their_draw("Oblation", LIMITED).value == pytest.approx(
        draw_impact.theirs_gained(card, LIMITED)
    )


def test_a_land_put_on_top_costs_its_owner_the_draw_too() -> None:
    got = draw_impact.theirs_not_drawn(test_card("Plow Under"), COMMANDER)
    assert -0.56 <= got <= -0.45


def _read_out(name: str, family: str) -> dict[str, float]:
    got = value_readout.card_readout(test_card(name), LIMITED)
    assert not got.errors
    return {
        f.part: f.value for x in got.families if x.family == family for f in x.figures
    }


@pytest.mark.parametrize(
    "name", ["Isolation at Orthanc", "Run Out of Town", "Temporal Cleansing"]
)
def test_a_card_with_no_draw_of_its_own_reads_out_the_draw_it_costs(name: str) -> None:
    """The readout asks a family for a card that prints none of its lines
    (``families.without_a_line``)."""
    lost = draw_impact.theirs_not_drawn(test_card(name), LIMITED)
    assert -0.45 < lost < -0.3
    assert _read_out(name, "card draw") == {
        families.DRAW_THEIRS_GAINED: pytest.approx(lost)
    }
    assert not _read_out("Watery Grasp", "card draw")
    assert not _read_out("Unsummon", "card draw")


# invariant: what the Aura's own line takes off the board was never the lock's to hold
def test_a_lock_that_ends_in_the_library_is_worth_what_it_was() -> None:
    held = _read_out("Stay Hidden, Stay Silent", "locks")
    assert held["theirs: the body locked"] == pytest.approx(2.152, abs=0.01)
