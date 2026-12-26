"""Three readings the read-through found missing or wrong (ADR-0070's amendment "a
fight's own creature, manifest dread's other card, everyone's draw"), on real cards
through the registry's entry."""

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import deaths, draw_impact, draws, mill, opened
from mtg_utils._analysis.links import families as f
from mtg_utils._analysis.links import impact as im
from mtg_utils.testkit import test_card as load_card

BOARDS = (im.LIMITED, im.BRAWL, im.COMMANDER)


def _figures(family: str, name: str, board: im.Board = im.LIMITED) -> dict:
    got = f.figures_of(f.by_name(family), load_card(name), board, None)
    return {one.part: one for one in got}


@pytest.mark.parametrize(
    ("name", "kills"),
    [("Savage Punch", 0.69), ("Longstalk Brawl", 0.69), ("Back for More", 0.57)],
)
def test_a_fight_with_an_opponents_creature_is_never_aimed_at_your_own(name, kills):
    """CR 701.14a: your creature deals and takes damage with every use; "you don't
    control" leaves no other aim. The kill stands; yours is a loss of its own (counted
    since the amendment "your own creature in a fight": ``test_links_own_fighter``)."""
    got = _figures("leave", name)
    assert got["theirs"].value == pytest.approx(kills, abs=0.02)
    assert f.AIMED_AT_YOUR_OWN not in got
    assert 0.04 < got[f.YOUR_FIGHTER].value < 0.25


def test_a_fight_with_any_other_creature_may_be_aimed_at_your_own():
    # invariant: "another target creature" may be yours, and Unsummon's any creature
    for name in ("The Super Hero Civil War", "Unsummon"):
        got = _figures("leave", name)
        assert got[f.AIMED_AT_YOUR_OWN].value > 0.3


def test_those_creatures_fight_each_other_names_the_one_you_dont_control():
    for name in ("Longstalk Brawl", "Malamet Battle Glyph"):
        links = deaths.card_leave_links(load_card(name))
        (fight,) = [k for k in links if k.verb == "Fight"]
        assert (fight.fights_theirs, fight.whose) == (True, "either")


# invariant: holds on the base too; the card is another since Savage Punch, a spell's
# fight, has a figure. It fails when an arriving creature's own fight reads a cell
def test_a_fights_line_says_its_word_and_no_bare_zero():
    """An arriving creature's own fight: a spell's has a figure since the count of it."""
    row = f.card_row(load_card("Affectionate Indrik"), im.LIMITED)
    links = [k for u in row["units"] for k in u["links"] if k["verb"] == "Fight"]
    why = {k["side"]: (bool(k["value"]), k.get("why")) for k in links}
    assert why["theirs"][0]
    assert why["yours"] == (False, f.FIGHTER_DIES)


def test_manifest_dread_puts_the_other_card_into_your_graveyard():
    """CR 701.62a: two cards looked at, one manifested, one into your graveyard: one
    card a use, so the share of seen copies cast (.78 of a two-mana spell)."""
    card = load_card("Manifest Dread")
    (link,) = mill.card_mill_links(card)
    assert (link.verb, link.count, link.side) == (mill.DREAD, 1, "yours")
    assert _figures("mill", "Manifest Dread")["yours"].value == pytest.approx(
        0.78, abs=0.03
    )


@pytest.mark.parametrize("board", BOARDS, ids=lambda b: b.name)
def test_a_draw_for_everyone_has_the_opponents_half(board):
    """Horn of Greed: "whenever a player plays a land, that player draws a card": each
    opponent draws as often as you, a part of its own and never netted."""
    got = _figures("draw", "Horn of Greed", board)
    theirs = got[f.DRAW_THEIRS_GAINED]
    assert got["yours"].value > 0
    assert theirs.value == pytest.approx(got["yours"].value * board.opponents)
    assert (theirs.unit, theirs.status) == (f.CARDS, f.QUICK)
    assert theirs.words == (draw_impact.FOR_EVERYONE,)


def test_your_own_draw_and_one_handed_to_a_permanent_are_not_for_everyone():
    # invariant: a plain draw, and a draw a creature is given (its controller's alone)
    for name in ("Divination", "Hunter's Prowess"):
        got = _figures("draw", name)
        assert got["yours"].value > 0
        theirs = got.get(f.DRAW_THEIRS_GAINED)
        assert theirs is None or theirs.value == 0


@pytest.mark.parametrize("name", ["Whip of Erebos", "Sneak Attack"])
def test_a_creature_its_own_ability_put_there_and_takes_away_is_no_loss(name):
    """The delayed exile or sacrifice is the put creature's own (its arrival lasts one
    turn): nothing of yours that was there is lost, and the line says so."""
    got = _figures("leave", name)
    assert all(one.value == 0 for part, one in got.items() if part.startswith("yours"))
    row = f.card_row(load_card(name), im.LIMITED)
    links = [k for u in row["units"] for k in u["links"] if k["family"] == "leave"]
    assert {k["why"] for k in links if k["side"] == "yours"} == {f.GOES_AGAIN}


def test_a_paid_sacrifice_is_still_a_loss():
    # invariant: Bone Splinters gives up a creature that was there
    assert _figures("leave", "Bone Splinters")["yours: paid"].value > 0.3


def test_the_owner_of_the_exiled_card_manifests_from_their_own_library():
    (link,) = mill.card_mill_links(load_card("Unidentified Hovership"))
    assert (link.verb, link.side) == (mill.DREAD, "theirs")


def test_its_controller_who_manifests_is_the_opponent():
    """The library and the body are the countered or removed one's controller's
    (``misparsed_shapes``: the scope written on the manifest, p2-effects-2)."""
    for card in (load_card("Fear of Impostors"), load_card("Unwanted Remake")):
        assert opened.as_read(card, "mill") is card
        assert [link.side for link in mill.card_mill_links(card)] == ["theirs"]


def test_manifest_dread_x_times_reads_no_fixed_count():
    (link,) = mill.card_mill_links(load_card("Valgavoth's Onslaught"))
    assert (link.count, link.how_many) == (None, mill.X_AMOUNT)


@pytest.mark.parametrize("name", ["Dark Deal", "Memory Jar", "Vision Skeins"])
def test_the_opponents_half_is_the_one_your_own_side_reads(name):
    got = _figures("draw", name)
    theirs = got.get(f.DRAW_THEIRS_GAINED)
    yours = got["yours"].value if "yours" in got else 0.0
    assert (theirs.value if theirs else 0.0) == pytest.approx(yours)


def _everyones(name, board):
    return draw_impact.draw_impact(
        {
            "Innocuous Researcher": testkit.test_card("Innocuous Researcher"),
            "Storm Fleet Negotiator": testkit.test_card("Storm Fleet Negotiator"),
            "Gix": testkit.test_card("Gix, Yawgmoth Praetor"),
            "Edric": testkit.test_card("Edric, Spymaster of Trest"),
            "Breena": testkit.test_card("Breena, the Demagogue"),
        }[name],
        board,
        accepts=draw_impact.for_everyone,
    )[0]


@pytest.mark.parametrize("name", ["Innocuous Researcher", "Storm Fleet Negotiator"])
def test_the_clue_or_map_you_alone_make_is_no_part_of_their_half(name):
    got = _figures("draw", name)
    theirs = got[f.DRAW_THEIRS_GAINED].value
    assert theirs == pytest.approx(_everyones(name, im.LIMITED))
    # as many as nonland cards were shown, and that can be none: no size (G795 (4))
    [alone] = [
        link
        for link in draws.card_draw_links(testkit.test_card(name))
        if link.verb in ("Clue", "Map")
    ]
    assert not draw_impact.for_everyone(alone)
    assert theirs == pytest.approx(got["yours"].value)


@pytest.mark.parametrize("name", ["Gix", "Edric", "Breena"])
def test_the_opponent_attacked_is_never_the_one_who_draws(name):
    """CR 506.2: with one opponent only you attack them; with three, the other two."""
    card = {
        "Gix": testkit.test_card("Gix, Yawgmoth Praetor"),
        "Edric": testkit.test_card("Edric, Spymaster of Trest"),
        "Breena": testkit.test_card("Breena, the Demagogue"),
    }[name]
    assert draw_impact.theirs_gained(card, im.LIMITED) == 0
    others = im.COMMANDER.opponents - 1
    assert draw_impact.theirs_gained(card, im.COMMANDER) == pytest.approx(
        _everyones(name, im.COMMANDER) * others
    )


def test_a_discard_by_every_player_is_no_draw_for_everyone():
    # invariant: only a draw is mirrored
    links = draws.card_draw_links(testkit.test_card("Delirium Skeins"))
    (discard,) = [lk for lk in links if lk.route == "discard"]
    assert discard.whose == "each"
    assert not draw_impact.for_everyone(discard)


def test_only_the_same_abilitys_later_leave_goes_again():
    card = testkit.test_card("Sneak Attack")
    (link,) = [
        lk for lk in deaths.card_leave_links(card, 1) if lk.delivery == "delayed"
    ]
    assert f._goes_again(card)(link)
    assert not f._goes_again(card)(replace(link, ability=None))
