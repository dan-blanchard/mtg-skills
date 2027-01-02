"""Slice unread-5u: words, saves, locks and mills of limited's most played unread cards
(ADR-0070's amendment of the same name). Each range stands round a figure worked by hand
on limited's counted board, from the card's text, its own log and the board's rows."""

from __future__ import annotations

from dataclasses import replace
from functools import cache

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links.ability_classes import (
    MARKED,
    PLAYS_ITS_MARKED,
    _plays_its_marked,
)
from mtg_utils._analysis.links.ambush_impact import ambush, gives_itself_flash
from mtg_utils._analysis.links.answers import _name
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.families import _static_variant
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.mill import card_mill_links
from mtg_utils._analysis.links.mill_impact import _amount, library_left
from mtg_utils._analysis.links.protection import card_protection_links
from mtg_utils._analysis.links.save_impact import link_save
from mtg_utils._analysis.links.trick_impact import _for_all
from mtg_utils._analysis.value_readout import CardReadout, card_readout
from mtg_utils._card_ir.crosswalk.core import AbilityUnit
from mtg_utils._card_ir.crosswalk.reads import granted_keyword_names, tag_of
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]


@cache
def _read(name: str, board: str = "limited") -> CardReadout:
    return card_readout(testkit.test_card(name), BOARDS[board])


def _open(name: str, board: str = "limited") -> list[str]:
    return [one.why for one in _read(name, board).not_read]


def _figure(name: str, family: str, part: str = "yours", unit: str = "") -> float:
    return sum(
        one.value
        for read in _read(name).families
        if read.family == family
        for one in read.figures
        if one.part == part and unit in one.unit
    )


def _learned(name: str) -> dict[str, float]:
    return {
        line.kind: line.amount
        for line in learned_lines(testkit.test_card(name), COUNTED)
    }


# -- words that say who counts a line ------------------------------------------------


def test_a_second_use_is_counted_by_the_cards_own_exhaust_line_where_it_has_a_count():
    # .985 uses of the exhaust for .85 casts in its log: the second ones are in it
    assert _open("Elvish Refueler") == []
    assert _figure("Elvish Refueler", "boosts", "counters placed") > 0.9
    # a board that reads no log has no count that could hold them
    assert _open("Elvish Refueler", "brawl") == ["static:ActivateAsThoughUnactivated"]


@pytest.mark.parametrize(
    "name",
    [
        # the one opponent lost: the game is won (CR 104.2a)
        "Zenos yae Galvus // Shinryu, Transcendent Rival",
        # the last ice counter turns it: the other face's sweep and body are read
        "Thing in the Ice // Awoken Horror",
        # the mark, and the leave to play, of the cards its first line counts
        "Evelyn, the Covetous",
        # ten charge counters for the turn, on a Spacecraft it takes
        "Systems Override",
        # the other copies of what it removes
        "The End",
        "Crumble to Dust",
        # the card found is the card it lets you play
        "Hoarding Broodlord",
    ],
)
def test_a_step_or_a_zero_says_who_counts_it(name):
    assert _open(name) == []


def test_the_carriers_of_those_words_stand_on_their_cards():
    turned = "turned over: theirs"
    assert _figure("Thing in the Ice // Awoken Horror", "removal", turned) > 0.1
    assert 0.8 < _figure("Evelyn, the Covetous", "card draw") < 1.2
    assert _figure("Systems Override", "creatures taken", "theirs: taken") > 0.5
    assert _figure("Crumble to Dust", "removal", "theirs: land") > 0.2
    assert 0.4 < _figure("Hoarding Broodlord", "card draw") < 0.6


def test_a_counter_taken_off_that_turns_nothing_stays_open():
    # no line of a figure waits for Arixmethes's last slumber counter
    assert "effect:RemoveCounter" in _open("Arixmethes, Slumbering Isle")


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Wolverine, Fierce Fighter", "replacement:RemoveAllDamage"),
        ("Immerwolf", "static:Other/CantTransform/others"),
    ],
)
def test_two_statics_are_learned_by_the_turns_they_stand(name, kind):
    assert _open(name) == []
    (line,) = learned_lines(testkit.test_card(name), COUNTED)
    assert (line.kind, line.side) == (kind, "benefit")
    assert 1.5 < line.amount < 3.5


def test_a_ban_on_the_enchanted_creatures_turning_keeps_its_own_kind():
    kinds = {
        line.kind
        for line in learned_lines(testkit.test_card("Bound by Moonsilver"), COUNTED)
    }
    assert "static:Other/CantTransform" in kinds
    assert "static:Other/CantTransform/others" not in kinds


# -- a lasting lock of a group --------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # her own casts by turn x their creatures of that turn (1.73) x the .15 that fly
        ("Storm, Windrider", "theirs: kept from attacking", 0.22, 0.30),
        ("Storm, Windrider", "theirs: kept from blocking", 0.22, 0.30),
        # late casts x 2.9 of theirs x the .632 of even mana value
        ("Void Winnower", "theirs: kept from blocking", 0.40, 0.60),
    ],
)
def test_a_group_lock_holds_those_of_the_kind_that_are_there(name, part, low, high):
    assert low <= _figure(name, "locks", part) <= high
    assert not [why for why in _open(name) if "lock" in why or "Block" in why]


def test_a_group_nobody_counts_keeps_its_word():
    # "enchanted by an Aura you control": no share of their creatures says how many
    (why,) = _open("Eriette of the Charmed Apple")
    assert why.endswith("unsized: a lasting lock of a group (no reach read)")


# -- a pump of one creature type, the flash a card gives itself ------------------------


def test_a_pump_of_one_type_raises_its_part_of_yours():
    # the team's pump at an instant's row (about 1.8 life) x the Vampires among yours in
    # its own set (.13 falling to .09 by the turns it is cast)
    assert 0.1 < _figure("Vampiric Fury", "boosts", "theirs, a trick's damage") < 0.35
    assert not _open("Vampiric Fury")


def test_a_rider_on_one_type_leaves_the_teams_pump_whole():
    # creatures get +2/+1, Warriors gain lifelink too: the raise reaches every creature
    assert _figure("Rush of Battle", "boosts", "theirs, a trick's damage") > 1.2


def test_a_creature_with_flash_while_you_have_a_desert_ambushes_as_often():
    kills = _figure(
        "Colossal Rattlewurm", "flash ambush", "theirs, killed by an ambush"
    )
    # a large body's .12 to .18 a printed flash x a Desert there (.59)
    assert 0.05 < kills < 0.12
    assert not _open("Colossal Rattlewurm")


def test_another_keyword_it_gives_itself_is_no_flash():
    card = testkit.test_card("Barrow Naughty")  # flying while you have another Faerie
    assert not ambush(card, COUNTED).face


# -- saves by the turns they are there -------------------------------------------------

_KEPT = "yours, kept by a save"


@pytest.mark.parametrize(
    ("name", "part", "low", "high"),
    [
        # two chapters of .19 uses, your half of a round, 3.3 creatures x .09 stopped
        (
            "Crystal Fragments // Summon: Alexander",
            f"turned over: {_KEPT}",
            0.03,
            0.08,
        ),
        # .65 x 1.7 whole rounds the Saga is there x .06 aimed answers, .9 a creature
        ("Old Fat Spider Can't See Me", _KEPT, 0.05, 0.13),
        ("Tale of Tinúviel", _KEPT, 0.05, 0.13),
        # .25 uses at most x 3.5 rounds of her stay x 1.9 others x .07
        ("Tenth District Hero", _KEPT, 0.06, 0.15),
        # .03 cyclings x one Cat
        ("Basri, Tomorrow's Champion", _KEPT, 0.0005, 0.01),
        # .55 casts x .25 a power of 4 there x two blockers or more
        ("Roar of Challenge", _KEPT, 0.08, 0.25),
        # the instants' save x one of yours has power 4 (.14 to .35 by turn)
        ("Smuggler's Surprise", _KEPT, 0.01, 0.06),
        ("Efflorescence", _KEPT, 0.01, 0.06),
    ],
)
def test_a_save_is_read_on_the_turns_it_is_there(name, part, low, high):
    assert low < _figure(name, "protection", part) < high


def test_a_fog_keeps_the_life_of_one_attack():
    life = _figure("Fog", "protection", "your life kept by a save")
    # .7 casts x 1.9 attackers on a turn of an attack x 2.5 power x .75 not blocked
    assert 1.5 < life < 2.6
    # a board whose attacks nobody counted keeps its word
    assert any("no combat measurement" in why for why in _open("Fog", "brawl"))


def test_damage_of_one_spell_prevented_is_no_fog():
    # "Prevent all damage target instant or sorcery spell would deal this turn"
    card = testkit.test_card("Dromoka's Command")
    for link in card_protection_links(card):
        got = link_save(link, card, COUNTED)
        assert (got.points, got.life) == (0, 0)
        assert got.word
    # a Fog that lets some creatures through is one (HIGH)
    assert _figure("Hindervines", "protection", "your life kept by a save") > 1.5


def test_a_sorcery_that_forces_no_fight_keeps_its_word():
    assert any("sorcery-speed" in why for why in _open("Soulflayer"))


def test_a_modal_save_for_any_creature_stays_at_its_full_figure():
    # no kind named: nothing is asked of your creatures
    whole = _figure("Collective Resistance", "protection", _KEPT)
    assert whole > 2 * _figure("Smuggler's Surprise", "protection", _KEPT)


# -- mills of a length the library decides ---------------------------------------------


def test_half_a_library_is_half_of_what_is_left_of_it():
    # .51 casts about turn 7 or 8: half of 40 - 7 - 7.5, rounded down
    assert 5 < _figure("Singularity Rupture", "mill", "theirs") < 7.5


def test_a_copy_takes_half_of_what_the_spell_left():
    # .426 casts x half of about 25, and .275 copies x half of the 13 left
    assert 6.4 < _figure("Cut Your Losses", "mill", "theirs") < 7.4


def test_a_library_shrinks_by_a_card_a_turn():
    left = [library_left(COUNTED, turn) for turn in (1, 8)]
    assert left == [32, 25]


def test_a_reveal_that_ends_in_the_graveyard_mills_up_to_a_land():
    # about one spell of yours while it stands x 1 / .42 cards a reveal
    assert 1.8 < _figure("Consuming Aberration", "mill", "theirs") < 3.2


@pytest.mark.parametrize("name", ["House Cartographer", "Sméagol, Helpful Guide"])
def test_a_reveal_that_keeps_its_card_is_no_such_mill(name):
    # the land goes to a hand, or onto the battlefield (the rest is unread there)
    assert not card_mill_links(testkit.test_card(name))


def test_half_is_rounded_as_the_card_says():
    # 31 cards left on turn 2
    for name, half in (("Singularity Rupture", 15), ("Maddening Cacophony", 16)):
        (link,) = [one for one in card_mill_links(testkit.test_card(name)) if one.parts]
        assert _amount(link, {}, COUNTED, 2) == half


# -- what a counter takes besides a spell ----------------------------------------------


def test_an_ability_counter_counts_abilities_and_no_spell():
    # .722 casts at the one condition value
    got = _learned("Tishana's Tidebinder")["abilities-countered"]
    assert 0.4 < got < 0.66
    # "loses all abilities for as long as ..." is typed on the counter, and is no one's
    assert _open("Tishana's Tidebinder") == ["silent: abilities removed"]
    assert not _figure("Tishana's Tidebinder", "counterspells", "measured")
    unit = "opposing abilities countered"
    held = _figure("Tishana's Tidebinder", "counterspells", "abilities", unit)
    assert held == pytest.approx(got)


def test_an_instant_waits_for_its_ability():
    got = _learned("Summary Dismissal")["abilities-countered"]
    assert got > _learned("Tishana's Tidebinder")["abilities-countered"]
    # "Exile all other spells" is another instruction, and nobody counts it
    assert _open("Summary Dismissal") == ["silent: spells exiled from the stack"]


def test_a_spell_taken_is_a_spell_stopped():
    # .598 casts, every one at a spell, whichever way the coin falls
    parts = [
        _figure("Invert Polarity", "counterspells", part)
        for part in ("measured", "inferred")
    ]
    assert 0.45 < sum(parts) < 0.6
    # the half of the coin that gives you the spell is in no figure
    assert _open("Invert Polarity") == ["silent: the spell taken, now yours"]
    # a card that takes a spell and counters none has no such count
    assert _open("Commandeer")


def test_the_same_creatures_kept_from_attacking_and_blocking_are_one_lock():
    # "Creatures with flying can't attack you or block creatures you control": 1.73 of
    # theirs over Storm's own casts, .15 of them fliers
    lines = learned_lines(testkit.test_card("Storm, Windrider"), COUNTED)
    (lock,) = [one for one in lines if one.kind == "locks"]
    assert 0.2 < lock.amount < 0.33


@pytest.mark.parametrize(
    ("name", "part", "said"),
    [
        ("Vampiric Fury", "theirs, a trick's damage", "LOW"),
        ("Tenth District Hero", "yours", "HIGH"),
        ("Summary Dismissal", "abilities", "HIGH"),
    ],
)
def test_a_figure_that_is_off_says_which_way(name, part, said):
    words = [
        word
        for read in _read(name).families
        for one in read.figures
        if one.part == part and one.value
        for word in one.words
    ]
    assert [word for word in words if word.endswith(said)]


# -- what each of those readings asks --------------------------------------------------


def _units(name: str) -> list[AbilityUnit]:
    (tree,) = trees_for(testkit.test_card(name))
    return list(tree.units)


def test_counters_for_the_turn_are_taken_off_what_was_taken():
    (unit,) = _units("Systems Override")
    (put,) = [c.node for c in unit.effects if tag_of(c.node) == "PutCounter"]
    assert _name(unit, put) == "PutCounter/for-its-turn"
    kept = [c for c in unit.effects if tag_of(c.node) != "GainControl"]
    assert _name(replace(unit, effects=tuple(kept)), put) == "PutCounter/other"
    (off,) = [c for c in unit.effects if tag_of(c.node) == "RemoveCounter"]
    fewer = replace(off, node=replace(off.node, count=None))
    some = [fewer if c is off else c for c in unit.effects]
    assert _name(replace(unit, effects=tuple(some)), put) == "PutCounter/other"


def test_the_leave_to_play_marked_cards_asks_who_marks_them():
    leave = {"mode": PLAYS_ITS_MARKED}
    drawn = [{"family": "draw", "state": "sized"}]
    marks = {"typed": [MARKED], "links": drawn}
    assert _plays_its_marked(leave, [marks])
    assert not _plays_its_marked(leave, [{"typed": ["Draw"], "links": drawn}])
    assert not _plays_its_marked(leave, [marks | {"links": []}])


def test_a_card_of_two_faces_may_speak_of_its_own_turning():
    static = _units("Immerwolf")[1].node
    assert _static_variant(static, "static") == "CantTransform/others"
    assert _static_variant(static, "static", two_faced=True) == ""


def test_flash_lent_to_others_is_not_its_own():
    (own,) = [
        unit.node
        for unit in _units("Colossal Rattlewurm")
        if unit.origin == "static" and "flash" in granted_keyword_names(unit.node)
    ]
    assert gives_itself_flash(own)
    assert not gives_itself_flash(replace(own, affected=None))


def test_a_pump_of_all_with_more_for_a_type_keeps_its_whole_figure():
    # "Creatures you control get +2/+2 ... Citizens you control get an additional +1/+1"
    assert _figure("Take to the Streets", "boosts", "theirs, a trick's damage") > 0.9
    card = testkit.test_card("Take to the Streets")
    raises = [link for link in card_boost_links(card) if link.power]
    assert {link.narrowed for link in raises} == {(), ("Subtype:Citizen",)}
    # one cast, one pump: the addition is read with the whole team's, not for its part
    (whole,) = {_for_all(link, card) for link in raises}
    assert [link.narrowed for link in whole] == [()]
