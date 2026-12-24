"""Damage to a planeswalker (CR 120.3c): what a removal of one reads times the share of the
played ones with that much loyalty or less. Damage to a battle takes nothing from anybody:
the last defense counter gone, its controller casts it transformed (CR 310.12b)."""

import hashlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils.testkit import test_card

DIGEST = "314cd4cababebf147065cb6547096106f42b31e4b2eaa78f30a0441d0da023dd"


def test_the_data_file_is_the_scripts_byte_for_byte():
    data = files("mtg_utils").joinpath("data", "loyalty_in_decks.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST


# by hand from the data files: the casts by turn x the held share of boards with a
# planeswalker from that turn on (about .0096 a seen copy for a sorcery, .0103 for an
# instant, .0094 at three mana) x the share with that much loyalty or less: 3 .2324,
# 4 .701, 5 .9005
@pytest.mark.parametrize(
    ("name", "kind", "hand"),
    [
        ("Strangle", "planeswalker", 0.00224),
        ("Volcanic Spite", "planeswalker", 0.00239),
        ("Lightning Strike", "planeswalker", 0.00239),
        ("Fanged Flames", "planeswalker", 0.00676),
        ("Nahiri's Warcrafting", "planeswalker", 0.0094 * 0.9005),
        # your greatest power that turn, about three
        ("Bite Down", "planeswalker", 0.00251),
    ],
)
def test_damage_reads_the_share_small_enough(name, kind, hand):
    got = nc.permanents_removed(test_card(name), LIMITED).theirs
    assert getattr(got.alternative, kind) == pytest.approx(hand, rel=0.02)
    # one permanent, and an alternative to the creature it kills, never beside it
    assert got.alternative.total == getattr(got.alternative, kind)
    assert got.kinds.total == 0
    assert got.alternative_status == "stated"
    assert nc.BY_DAMAGE in got.words


def test_damage_that_can_hit_no_creature_is_a_count_of_its_own():
    # "deals 4 damage to target opponent or planeswalker": three mana, .01 x .701
    got = nc.permanents_removed(test_card("Jeskai Charm"), LIMITED).theirs
    assert got.kinds.planeswalker == pytest.approx(0.01 * 0.701, rel=0.02)
    assert got.alternative.planeswalker == 0


# "deals 5 damage to each creature and each planeswalker": both are hit, so the
# planeswalkers stand beside the creatures, never in place of one
@pytest.mark.parametrize(
    "name", ["Temporal Firestorm", "Corpse Explosion", "Ral and the Implicit Maze"]
)
def test_a_sweep_of_both_is_no_alternative(name):
    got = nc.permanents_removed(test_card(name), LIMITED).theirs
    assert got.alternative.planeswalker == 0 < got.kinds.planeswalker


def test_a_counted_size_is_one_instruction_and_another_mode_is_not():
    # "damage equal to this creature's power to any target": one instruction
    any_target = nc.permanents_removed(test_card("Voldaren Thrillseeker"), LIMITED)
    assert any_target.theirs.kinds.total == 0 < any_target.theirs.alternative.total
    # "4 damage to target creature" and "3 damage to target opponent or planeswalker"
    # are two modes: the second is no alternative to the first's creature
    modes = nc.permanents_removed(test_card("Collective Defiance"), LIMITED).theirs
    assert modes.alternative.planeswalker == 0 < modes.kinds.planeswalker


# the last defense counter gone, a Siege's controller casts it transformed (CR 310.12b):
# a gain of theirs at a Siege of theirs, of yours at your own, on every board
@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=lambda b: b.name)
@pytest.mark.parametrize("name", ["Nahiri's Warcrafting", "Lightning Strike"])
def test_damage_to_a_battle_is_no_loss_on_either_side(name, board):
    got = nc.permanents_removed(test_card(name), board)
    for side in (got.theirs, got.yours):
        assert side.kinds.battle == side.alternative.battle == 0
    assert got.theirs.alternative.planeswalker > 0


def test_one_damage_is_not_counted_twice():
    # "2 damage to any target", 3 instead under void: one planeswalker, never one and a
    # battle beside it; between the 2's share (.008) and the 3's (.2324)
    got = nc.permanents_removed(test_card("Plasma Bolt"), LIMITED).theirs
    assert got.alternative.total == got.alternative.planeswalker
    assert 0.0096 * 0.008 < got.alternative.total < 0.0103 * 0.2324


# invariant: only damage changes, a Siege destroyed before its last counter is gone reads on
def test_a_battle_destroyed_is_read_as_before():
    links = card_leave_links(test_card("Vindicate"))
    got = nc.permanents_removed(test_card("Vindicate"), LIMITED).theirs
    assert any("Permanent" in link.types for link in links)
    assert got.alternative.battle > 0


def test_the_battle_half_leaves_no_line_open():
    row = card_row(test_card("Nahiri's Warcrafting"), LIMITED)
    words = {
        lk["why"] for u in row["units"] for lk in u["links"] if lk["state"] != "sized"
    }
    assert nc.NO_LOSS in words <= ac.ZERO_ANSWERS
    assert not any(a.silent for a in ac.classify(row))


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=lambda b: b.name)
def test_more_damage_removes_more_and_never_more_than_a_destroy_spell(board):
    def walker(name):
        return nc.permanents_removed(
            test_card(name), board
        ).theirs.alternative.planeswalker

    assert 0 < walker("Lightning Strike") < walker("Hero's Downfall")
    # the creature it kills is the removal number's, as before
    assert impact(test_card("Lightning Strike"), board, "theirs")[0] > 0


@pytest.mark.parametrize(
    "name",
    [
        # 1 damage to a creature, 6 to a player or planeswalker: the amount alone tells
        "Aethertorch Renegade",
        # 2 damage to a player or planeswalker, 2 to a creature, each a loyalty ability
        # of its own: the option alone tells
        "Chandra, Fire of Kaladesh // Chandra, Roaring Flame",
    ],
)
def test_two_damages_of_one_card_are_no_alternatives(name):
    links = card_leave_links(test_card(name))
    walkers = [link for link in links if link.route == "loyalty"]
    assert walkers
    assert any(link.route == "damage" and link.creature for link in links)
    assert not any(nc._beside_a_kill(test_card(name), link, links) for link in walkers)


# the share of the played planeswalkers with that loyalty or less: limited's own decks,
# the played pool off limited; a mode of 1 damage chosen three times is 3 (CR 700.2d)
@pytest.mark.parametrize(
    ("name", "board", "share"),
    [
        ("Fanged Flames", LIMITED, 0.701),
        ("Fanged Flames", BRAWL, 0.5454),
        ("Fanged Flames", COMMANDER, 0.5454),
        ("Riveteers Confluence", LIMITED, 0.2324),
    ],
    ids=lambda x: getattr(x, "name", str(x)),
)
def test_damage_is_a_destroying_spells_reading_times_the_share(name, board, share):
    card = test_card(name)
    (link,) = [lk for lk in card_leave_links(card) if lk.route == "loyalty"]

    # a destroy effect removes for certain, damage only what is small enough
    destroys = replace(link, route="destroy", certain=True)

    def takes(read):
        return nc.link_removed(card, read, board, "theirs").kinds.planeswalker

    assert takes(link) == pytest.approx(takes(destroys) * share)
    assert takes(link) > 0


# invariant: a size nobody counts had its word before, and must not become a silent 0
def test_that_much_damage_nobody_counts_keeps_its_word():
    # "Whenever you sacrifice one or more other permanents ..., deals that much damage"
    got = nc.permanents_removed(test_card("Sawblade Skinripper"), LIMITED)
    assert nc.LOYALTY in {word for word, _verb in got.left}
    assert got.theirs.alternative.planeswalker == 0


def test_two_equal_damages_aimed_apart_are_two():
    """2 to a player or a planeswalker and 2 to a creature: both happen."""
    name = "Huntmaster of the Fells // Ravager of the Fells"
    got = nc.permanents_removed(test_card(name), LIMITED).theirs
    assert got.kinds.planeswalker > 0
    assert got.alternative.total == 0
