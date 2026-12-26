"""A permanent that becomes a creature, or a creature of another size (rows BC.1 to
BC.5; ADR-0070's amendment "a permanent becomes a creature for a while"). The figures
marked by hand are ``impact/becomes/hand.py``'s, each formula written out on the
board's own tables, through the public entry, within 0.05 of a point."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import bodies as bl
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.creature_body import card_body
from mtg_utils._proof_kit import coverage as cv
from mtg_utils.testkit import test_card

TOLERANCE = 0.05
BOARDS = (im.LIMITED, im.BRAWL)


def _open(name: str) -> list[str]:
    lines = cv.classify(families.card_row(test_card(name)))
    return [a.sub for a in lines if a.cls == "E"]


def _animated(name: str) -> bl.MadeBodyLink:
    links = bl.card_made_body_links(test_card(name))
    (link,) = [one for one in links if one.kind == bl.ANIMATED]
    return link


@pytest.mark.parametrize(
    ("name", "size", "fly", "lasts", "row"),
    [
        ("Zoetic Glyph", 9, "neither", "", "BC.1"),
        ("The Mechanist, Aerial Artisan", 4, "flying", bl.FOR_A_TURN, "BC.2"),
        ("Wrenn and Realmbreaker", 6, "neither", bl.FOR_A_ROUND, "BC.2"),
    ],
)
def test_a_permanent_of_yours_made_a_creature_is_a_body(name, size, fly, lasts, row):
    link = _animated(name)
    assert (link.base, link.fly, link.lasts) == (size, fly, lasts)
    got = mb.made_bodies(test_card(name), im.LIMITED)
    assert row in got.rows
    assert got.status == "quick pass"
    assert not _open(name)


def test_an_auras_creature_stands_from_its_cast_by_hand():
    for board, figure in zip(
        BOARDS, (6.65, 5.70), strict=True
    ):  # the curve by size, 2026-12-24
        got = mb.made_bodies(test_card("Zoetic Glyph"), board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)


def test_a_body_for_a_turn_is_half_a_round_a_use():
    card = test_card("The Mechanist, Aerial Artisan")
    link = _animated("The Mechanist, Aerial Artisan")
    profile, _once = mb.use_profile(card, link, im.LIMITED)
    whole = sum(q * bp.size_worth("yours", "flying", 4, turn) for turn, q in profile)
    got = mb.made_bodies(card, im.LIMITED).value
    # half a round, the delivered share off it
    assert 0.40 * whole < got < 0.5 * whole
    # never above one a turn it is out: the hand's ceiling
    assert 0.5 < got < 3.45


def test_until_your_next_turn_is_a_whole_round():
    card = test_card("Wrenn and Realmbreaker")
    link = _animated("Wrenn and Realmbreaker")
    profile, _once = mb.use_profile(card, link, im.LIMITED)
    whole = sum(q * bp.size_worth("yours", "neither", 6, turn) for turn, q in profile)
    got = mb.made_bodies(card, im.LIMITED).value
    assert 0.8 * whole < got < whole


def test_an_earthbends_land_is_as_it_was():  # invariant: a known answer said first
    card = test_card("Badgermole Cub")
    assert mb.made_bodies(card, im.LIMITED).value == pytest.approx(
        9.36, abs=0.05
    )  # the curve by size, 2026-12-24
    assert not [x for x in bl.card_made_body_links(card) if getattr(x, "lasts", "")]


def test_a_crafted_back_reads_the_paid_curve_by_hand():
    # one whose own returns are counted reads those (test_links_back_face)
    card = test_card("Spring-Loaded Sawblades")
    how = bf.way(card)
    assert how is not None
    assert (how.kind, how.mana, how.crafted) == (bf.CRAFT, 4, False)
    # the paid curve times an artifact on the battlefield, by turn
    for board, figure in zip(BOARDS, (3.39, 3.06), strict=True):
        got = an.presence(card, board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)
        assert got.status == "quick pass"
    assert not _open("Spring-Loaded Sawblades")


def test_a_vehicle_on_the_back_is_worth_what_it_is_crewed():
    card = test_card("Waterlogged Hulk // Watertight Gondola")
    # on limited times an Island beside a blue card; Brawl's Islands are not counted
    for board, figure in zip(BOARDS, (4.95, 0), strict=True):
        got = an.presence(card, board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)
    assert bf.NO_MATERIAL in an.presence(card, im.BRAWL).marks
    row = families.card_row(card, im.LIMITED)
    assert not [a.sub for a in cv.classify(row) if a.cls == "E"]


def test_another_size_on_your_turn_in_the_same_band_is_the_printed_body():
    card = test_card("Circle of the Moon Druid")
    assert card_body(card).own_turn == (4, 2)
    for board, figure in zip(BOARDS, (12.28, 10.13), strict=True):
        got = an.presence(card, board)
        assert got.value == pytest.approx(figure, abs=TOLERANCE)
        assert got.sources is not None
        assert got.sources[bp.OWN_TURN_SOURCE] == 0
    assert not _open("Circle of the Moon Druid")


def test_a_bigger_size_on_your_turn_brings_half_a_round_of_its_points():
    """Two points of each more than a 2/4 has, all past size 6, on your turn alone."""
    body = card_body(test_card("Circle of the Moon Druid"))
    grown = bp.replace(body, own_turn=(6, 4))
    alone = bp.replace(body, own_turn=None)
    for turn in (4, 6):
        plain, more = (
            sum(p for _s, _k, p in bp.rents_on(b, im.LIMITED, turn))
            for b in (alone, grown)
        )
        points = bp.step_of("yours", alone, 2, 2, turn)
        assert more - plain == pytest.approx(points / 2)


def test_monstrosity_puts_its_counters_once():
    links = card_boost_links(test_card("Fleecemane Lion"))
    (link,) = [one for one in links if one.verb == "Monstrosity"]
    assert (link.power, link.toughness, link.count) == (1, 1, 1)
    assert link.who == "self"
    assert not link.repeatable
    assert not _open("Fleecemane Lion")


def test_a_vehicle_woken_without_its_crew():
    card = test_card("Earthrumbler")
    how = an.becomes(card)
    assert how is not None
    assert (how.kind, how.units) == (an.WOKEN, (0,))
    # by hand: crewed alone 5.11 and 2.85, a use every turn out 9.55 and 7.25
    for board, low, high in zip(BOARDS, (5.11, 2.85), (9.55, 7.25), strict=True):
        assert low + 0.5 < an.presence(card, board).value < high
    assert not _open("Earthrumbler")


def test_the_mana_of_a_body_for_a_turn_is_its_own_figure():
    got = mb.made_bodies(test_card("Tough Cookie"), im.LIMITED)
    assert 0.5 < got.value < 6.77
    assert 0.2 < got.asked < 1.0


# invariant: a craft with no count of its own is still open (the card is another since
# Oteclan Landmark reads its own returns)
def test_a_crafted_back_with_no_counted_material_is_open():
    card = test_card("Waterlogged Hulk // Watertight Gondola")
    row = families.card_row(card, im.BRAWL)
    assert row["body"]["unread"] == bf.NO_MATERIAL
    lines = cv.classify(row)
    assert [a.sub for a in lines if bf.NO_MATERIAL in a.sub]


def test_a_landfall_animation_counts_the_lands_past_the_sixth():
    card = test_card("Tatyova, Steward of Tides")
    for board, figure in zip(BOARDS, (5.22, 3.69), strict=True):
        assert mb.made_bodies(card, board).value == pytest.approx(figure, abs=TOLERANCE)


def test_bodies_sacrificed_at_the_next_end_step_are_bodies_for_a_turn():
    links = bl.card_made_body_links(test_card("Depthshaker Titan"))
    assert [link.lasts for link in links] == [bl.FOR_A_TURN]


def test_a_body_held_as_long_as_something_holds_is_held_for_good():
    links = bl.card_made_body_links(test_card("Hedge Whisperer"))
    assert [link.lasts for link in links] == [""]


def test_a_creature_target_builds_no_animated_link():
    for name in ("Scale Up", "Secret Identity"):
        assert not bl.card_made_body_links(test_card(name))


@pytest.mark.parametrize(
    ("name", "asked"),
    [
        ("Zoetic Glyph", "Artifact"),
        ("Ensoul Artifact", "Artifact"),
        ("Skilled Animator", "Artifact"),
        ("The Blackstaff of Waterdeep", "Artifact"),
        ("Synthesizer Labship", "Artifact"),
        ("Doc Ock, Evil Inventor", "Artifact"),
        ("Tough Cookie", ""),
        ("The Mechanist, Aerial Artisan", ""),
    ],
)
def test_a_body_that_needs_your_artifact_asks_for_it(name, asked):
    links = bl.card_made_body_links(test_card(name))
    assert [link.asks for link in links] == [asked]


def test_a_descend_level_is_counted_not_the_one_condition_value():
    body = bf.back(test_card("Waterlogged Hulk // Watertight Gondola"))
    assert body is not None
    assert [(key, least) for _u, key, least in body.evasion_levels] == [
        ("graveyard:yours:permanent", 8)
    ]
