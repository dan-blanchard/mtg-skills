"""A prepare spell read on the turns its card's line prepares it, energy an ability pays
as it resolves, a rule handed out in quotes by its own mode, what a line's mana gives the
spell it pays for (ADR-0070's amendment "prepared spells, energy paid as it resolves")."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import answers, faces, learned, opened
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.families import card_row
from mtg_utils.testkit import test_card as snapshot_card

SHADELOCK = "Scathing Shadelock // Venomous Words"
RECOLLECTOR = "Bloodline Recollector // Ancestral Craving"
RHYMER = "Pyre Rhymer // Molten Tide"
LLUWEN = testkit.test_card("Lluwen, Exchange Student // Pest Friend")["name"]
RESEARCHER = testkit.test_card("Grave Researcher // Reanimate")["name"]
STINGERQUILL = testkit.test_card("Stingerquill Voxmancer // Vicious Verse")["name"]
NAKTAMUN = testkit.test_card("Naktamun Lorespinner // Wheel of Fortune")["name"]
DUSKMAGE = testkit.test_card("Defacing Duskmage // Vandal's Edit")["name"]
NEGOTIATOR = testkit.test_card("Streetwise Negotiator")["name"]
CONFLICT = testkit.test_card("Emeritus of Conflict // Lightning Bolt")["name"]
ABIGALE = testkit.test_card("Abigale, Poet Laureate // Heroic Stanza")["name"]
COLLECTOR = testkit.test_card("Leech Collector // Bloodletting")["name"]
ENTHUSIAST = testkit.test_card("Spiritcall Enthusiast // Scrollboost")["name"]
SKYPAINTER = testkit.test_card("Inspired Skypainter // Maestro's Gift")["name"]


def _casts(name: str, board: im.Board) -> float:
    """The casts of the prepared spell over a game, per seen copy."""
    _front, spell = faces.reads(snapshot_card(name), board)
    return sum(
        share * board.reaches[turn]
        for turn, share in spell.board.arrival.turns(0, board.reaches)
    )


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # prepared each first main phase: 0.92 and 0.96 of them a seen copy
        (SHADELOCK, im.LIMITED, 0.92),
        (SHADELOCK, im.BRAWL, 0.95),
        # each end step under a condition: once at most (0.84), at 0.7
        (RECOLLECTOR, im.LIMITED, 0.58),
        (RECOLLECTOR, im.BRAWL, 0.5),
        # enters prepared, and an activation prepares it again
        (LLUWEN, im.LIMITED, 1.44),
        (LLUWEN, im.BRAWL, 1.14),
        # its 1.48 upkeeps, each at the counted share of graveyards with three creature
        # cards (row R2D.G9.c1: .07, .31, .57 at own turns 6, 8, 10), .26 over them
        (RESEARCHER, im.LIMITED, 0.38),
        (RESEARCHER, im.BRAWL, 0.35),
        # each upkeep it isn't prepared: its own upkeeps out, no condition
        (STINGERQUILL, im.LIMITED, 2.53),
        (STINGERQUILL, im.BRAWL, 2.22),
        # a true condition at each upkeep: once at most, at 0.7, taken once
        (NAKTAMUN, im.LIMITED, 0.59),
        (NAKTAMUN, im.BRAWL, 0.46),
        # an opponent's second card: its turns out x second_draw's share
        (DUSKMAGE, im.LIMITED, 0.385),
        (DUSKMAGE, im.BRAWL, 0.347),
        # an event a file counts, at its rate: your creature spells, life gained and a
        # token entering, the last two once a turn (hand figures of the verifier's; life
        # x 1.356, the sets that ask)
        (ABIGALE, im.LIMITED, 0.95),
        (ABIGALE, im.BRAWL, 0.94),
        (COLLECTOR, im.LIMITED, 0.312),
        (COLLECTOR, im.BRAWL, 0.298),
        (ENTHUSIAST, im.LIMITED, 0.24),
        (ENTHUSIAST, im.BRAWL, 0.23),
    ],
)
def test_a_line_that_prepares_the_card_casts_its_spell(name, board, hand):
    assert hand * 0.93 < _casts(name, board) < hand * 1.07


def test_a_spell_is_cast_once_the_lands_pay_for_both():
    # Scathing Shadelock is five mana, its spell one: not before six
    _front, spell = faces.reads(snapshot_card(SHADELOCK), im.LIMITED)
    first = spell.board.arrival.turns(0, im.LIMITED.reaches)[0][0]
    assert first == im.LIMITED.arrival.first(6)
    assert spell.board.arrival.first(0) == first


def test_one_spell_waits_for_the_lands():
    # Inspired Skypainter is prepared as it enters and by its token's hit; the
    # first turn the lands pay casts one a copy at most: 0.87 of them on
    # limited, 0.75 on Brawl
    for board, copies in ((im.LIMITED, 0.87), (im.BRAWL, 0.75)):
        _front, spell = faces.reads(snapshot_card(SKYPAINTER), board)
        turn, share = spell.board.arrival.turns(0, board.reaches)[0]
        assert turn == board.arrival.first(7)
        assert copies * 0.95 < share * board.reaches[turn] < copies * 1.005


def test_a_third_event_a_turn_gives_the_spell_no_figure():
    card = snapshot_card(CONFLICT)
    assert [f.back for f in faces.reads(card, im.LIMITED)] == [False]
    assert {line.word for line in opened.open_lines(card).values()} == {opened.RARE_NTH}
    assert im.impact(card, im.LIMITED, "theirs")[0] == 0


def test_the_cards_drawn_follow_the_casts():
    # three cards a cast: 3 x 0.58, not 3 x 0.83 as if cast with its card
    draw = next(f for f in fm.FAMILIES if f.name == "draw")
    figures = fm.read_by_face(draw, snapshot_card(RECOLLECTOR), im.LIMITED, None)
    got = sum(f.value for f in figures if f.part.startswith(faces.PREPARED_PART))
    assert 1.55 < got < 1.9


# invariant: a card that only enters prepared is read whole, its spell cast with it
def test_a_card_that_only_enters_prepared_is_read_as_before():
    assert faces.reads(snapshot_card(RHYMER), im.LIMITED) == ()


def _learned(name: str) -> dict[str, float]:
    return {
        line.kind: line.amount
        for line in learned.learned_lines(snapshot_card(name), im.LIMITED)
    }


@pytest.mark.parametrize("name", ["Galvanic Discharge", "Static Prison"])
def test_energy_paid_as_an_ability_resolves_is_not_left_over(name):
    assert _learned(name)["energy-left"] == 0


def test_a_step_that_asks_energy_spends_what_it_can():
    # gives 2 x 0.84, asks 1 each of 1.48 first main phases
    assert 0.1 < _learned("Electrozoa")["energy-left"] < 0.3


# invariant: energy a counted attack pays keeps its curve
def test_energy_a_counted_trigger_pays_keeps_its_curve():
    assert 1.4 < _learned("Smelted Chargebug")["energy-left"] < 1.7


@pytest.mark.parametrize("name", ["Full Steam Ahead", "Chomping Kavu"])
def test_a_rule_on_how_a_creature_fights_is_filed_as_one(name):
    kinds = _learned(name)
    assert "GenericEffect/AddStaticMode" in kinds
    assert "GenericEffect/GrantStaticAbility" not in kinds


def test_damage_by_toughness_is_filed_under_its_own_kind():
    kinds = _learned(NEGOTIATOR)
    assert "GenericEffect/AssignDamageFromToughness" in kinds
    assert "GenericEffect/GrantStaticAbility" not in kinds


# invariant: a permission to cast keeps its kind
def test_a_permission_to_cast_keeps_its_kind():
    assert "GenericEffect/GrantStaticAbility" in _learned("Borne Upon a Wind")


def _silent(name: str) -> set[str]:
    rows = ac.classify(card_row(snapshot_card(name), im.LIMITED))
    return {s for a in rows for s in a.silent}


@pytest.mark.parametrize("name", ["Cavern of Souls", "Delighted Halfling"])
def test_what_the_mana_gives_its_spell_is_silent(name):
    assert _silent(name) == {answers.MANA_RIDER}
    assert opened.open_lines(snapshot_card(name)) == {}


# invariant: plain mana is no rider
def test_plain_mana_is_not_silent():
    assert _silent("Llanowar Elves") == set()
