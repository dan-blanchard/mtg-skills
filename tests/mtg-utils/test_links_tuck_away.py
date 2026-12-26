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
    assert nc.LIBRARY_STATED in took.words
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
        ("Anchor to the Aether", -0.566),
        ("Run Out of Town", -0.301),
        ("Trickster's Stratagem", -0.267),
        ("Isolation at Orthanc", -0.327),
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
    cards = impact.bounce_away_input()["draw_it_costs"]["top"]["cards"]
    lost = put * impact.drawn_again(card, _tuck("Griptide"), LIMITED) * cards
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
    assert -0.34 < lost < -0.25  # over every creature put there
    assert _read_out(name, "card draw") == {
        families.DRAW_THEIRS_GAINED: pytest.approx(lost)
    }
    assert not _read_out("Watery Grasp", "card draw")
    assert not _read_out("Unsummon", "card draw")


# invariant: what the Aura's own line takes off the board was never the lock's to hold
def test_a_lock_that_ends_in_the_library_is_worth_what_it_was() -> None:
    held = _read_out("Stay Hidden, Stay Silent", "locks")
    assert held["theirs: the body locked"] == pytest.approx(2.152, abs=0.01)


@pytest.mark.parametrize(
    ("board", "theirs", "draw"),
    [(LIMITED, 0.472, -0.301), (BRAWL, 0.321, -0.211), (COMMANDER, 0.384, -0.247)],
    ids=["limited", "brawl", "commander"],
)
def test_a_price_for_each_place_is_not_read_on_the_shuffle_alone(
    board: impact.Board, theirs: float, draw: float
) -> None:
    """Ice Magic's four-mana mode is Misleading Motes to the word and the mana (G784
    (2)): the eight-mana shuffle removes more over the time away and costs no draw. On
    Commander cards of seven mana and more are cast oftener than those of four, but who
    pays the eight could pay the four."""
    card, motes = test_card("Ice Magic"), test_card("Misleading Motes")
    got = impact.impact(card, board, "theirs")[0]
    assert theirs - 0.005 <= got <= theirs + 0.005
    assert got >= impact.impact(motes, board, "theirs")[0] - 0.01
    assert draw - 0.01 <= _their_draw("Ice Magic", board).value <= draw + 0.01


# invariant: the reading stood and had no test; it fails where this one of the two
# loops over the links takes the permanent for good
def test_an_artifact_in_a_creatures_place_is_away_for_the_same_share() -> None:
    """Run Out of Town takes a creature or, instead, another nonland permanent: the
    second is read over its own stay (with a creature's stay it is .159, whole .230)."""
    took = nc.permanents_removed(test_card("Run Out of Town"), LIMITED).theirs
    assert 0.147 <= took.alternative.artifact <= 0.157


@pytest.mark.parametrize(
    ("name", "mode", "lost"),
    [
        # "Put target attacking or blocking creature on top of its owner's library"
        ("Azorius Charm", 2, -0.432),
        # "Target creature's owner puts it on their choice of the top or bottom"
        ("Ice Magic", 1, -0.301),
    ],
)
def test_a_modes_own_page_reads_out_the_draw_it_costs(
    name: str, mode: int, lost: float
) -> None:
    pages = value_readout.option_readouts(test_card(name), LIMITED)
    page = next(p for p in pages if p.option is not None and p.option.option == mode)
    (got,) = [f for x in page.families if x.family == "card draw" for f in x.figures]
    assert got.part == families.DRAW_THEIRS_GAINED
    assert lost - 0.01 <= got.value <= lost + 0.01


# invariant: the label stood and had no test; it fails where a card with several ways to
# cast it is read for its label by the share of the turns the creature is away
def test_a_removal_that_comes_back_keeps_its_label_on_commander() -> None:
    """Roil Spout, on top of its owner's library, awakened too: .282 creatures over the
    time away, and a removal spell all the same."""
    card = test_card("Roil Spout")
    assert 0.27 <= impact.impact(card, COMMANDER, "theirs")[0] <= 0.29
    assert removes_for_a_row(card, COMMANDER)


def test_what_a_permanent_that_is_no_creature_reads_is_stated() -> None:
    """The digest's G782: chosen for its kind, with the rule and the direction."""
    got = nc.permanents_removed(test_card("Plow Under"), LIMITED).theirs
    assert got.status == "stated"
    assert nc.LIBRARY_STATED in got.words
    assert nc.LIBRARY_CHOICE not in got.words
    chosen = nc.permanents_removed(test_card("Run Out of Town"), LIMITED).theirs
    assert {nc.LIBRARY_STATED, nc.LIBRARY_CHOICE} <= set(chosen.words)
    draw = _their_draw("Plow Under", LIMITED)
    assert draw.status == "stated"
    # HIGH is said of the turns away; two lands' draws read as one land's are LOW
    assert set(draw.words) == {nc.LIBRARY_DRAWN, nc.AS_ONE}
    assert "HIGH" not in " ".join(draw.words)
    assert _their_draw("Primal Command", LIMITED).words == (nc.LIBRARY_DRAWN,)
    # one target: the other permanent is an alternative to the creature, its draw no
    # second one
    spring = nc.permanents_removed(test_card("Temporal Spring"), LIMITED).theirs
    assert spring.alternative.total
    assert nc.LIBRARY_STATED in spring.words
    assert _their_draw("Temporal Spring", LIMITED).status == "carried"


def test_a_place_nobody_counted_says_so_of_its_other_permanents_too() -> None:
    got = nc.permanents_removed(test_card("Unexpectedly Absent"), LIMITED).theirs
    assert nc.LIBRARY_UNCOUNTED in got.words
    assert "HIGH" in families.UNCOUNTED_PLACE


@pytest.mark.parametrize("name", ["Unlucky Cabbage Merchant", "Worldspine Wurm"])
def test_a_card_that_puts_itself_away_notes_nothing_on_their_side(name: str) -> None:
    card, link = test_card(name), _tuck(name)
    assert link.whose == "self"
    notes: list[str] = []
    assert families._leave_value(card, link, "theirs", LIMITED, notes.append) == 0
    assert notes == []
