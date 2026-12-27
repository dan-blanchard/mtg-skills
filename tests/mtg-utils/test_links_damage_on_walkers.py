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
    # "deals X damage to each creature and each planeswalker, where X is the number of
    # Caves you control plus the number of Cave cards in your graveyard"
    got = nc.permanents_removed(test_card("Calamitous Cave-In"), LIMITED)
    assert nc.LOYALTY in {word for word, _verb in got.left}
    assert got.theirs.alternative.planeswalker == 0


def _walker_links(card):
    return [link for link in card_leave_links(card) if link.route == "loyalty"]


def _taken(card, link, board=LIMITED):
    return nc.link_removed(card, link, board, "theirs").kinds.planeswalker


# an X at what the lands of the cast's own turn leave past the cost's other mana (the mean
# mana of an own turn less it, over the {X}, between two whole numbers), by hand from the
# casts by turn, the held share of boards with a planeswalker and the printed loyalty
# (``impact/words-8/hand_x.py``)
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Choco-Comet", 0.00518),  # {X}{R}{R}, a sorcery
        ("Torch Breath", 0.00730),  # {X}{R}, an instant
        ("Traumatic Critique", 0.00553),  # {X}{U}{R}, an instant
        ("Crackle with Power", 0.00750),  # five times the X of {X}{X}{X}{R}{R}
    ],
)
def test_an_x_is_what_the_turns_lands_pay(name, hand):
    got = nc.permanents_removed(test_card(name), LIMITED).theirs
    assert got.alternative.planeswalker == pytest.approx(hand, rel=0.02)
    # all of the turn's mana is read as the X's: the words say which way that errs
    assert nc.BY_AN_X in got.words


# by hand from the levels of each turn: the share of the played planeswalkers with that
# loyalty or less is no straight line, so a hand of three and a half cards is one of
# six or of one. Master the Way, a sorcery for five: hands on turns 5 to 8 remove .42,
# .29, .21 and .16 of them (at the mean .40, .19, .09 and .02), .24 in all x .0084;
# Consuming Corruption, an instant for two: .15 in all x .0103
@pytest.mark.parametrize(
    ("name", "hand", "by_the_mean"),
    [("Master the Way", 0.0020, 0.0013), ("Consuming Corruption", 0.0016, 0.0010)],
)
def test_a_count_is_read_at_its_levels(name, hand, by_the_mean):
    got = nc.permanents_removed(test_card(name), LIMITED).theirs
    assert got.alternative.planeswalker == pytest.approx(hand, rel=0.06)
    assert got.alternative.planeswalker > by_the_mean * 1.3
    assert nc.BY_AN_X not in got.words


def test_a_returned_cards_mana_value_is_known_by_its_mean_alone():
    # "damage equal to that card's mana value": a creature card's mean of 2.4 to 3
    got = nc.permanents_removed(test_card("Pyretic Rebirth"), LIMITED).theirs
    assert got.alternative.planeswalker > 0
    assert nc.BY_A_MEAN in got.words


def test_the_two_sizes_of_one_x_are_two_arms():
    # X, and X plus 2 with a creature of power 4 or greater, at the condition's chance
    card = test_card("Crater's Claws")
    plain, more = _walker_links(card)
    # by hand .00684 for X and .00879 for X plus 2, each at its arm's share (.7, .3)
    assert _taken(card, plain) == pytest.approx(0.7 * 0.00684, rel=0.03)
    assert _taken(card, more) == pytest.approx(0.3 * 0.00879, rel=0.03)


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER], ids=lambda b: b.name)
@pytest.mark.parametrize(
    "name", ["Choco-Comet", "Torch Breath", "Boommobile", "Sorin, Grim Nemesis"]
)
def test_an_x_removes_no_more_than_six_damage(name, board):
    card = test_card(name)
    (link,) = _walker_links(card)
    six = replace(link, amount=6, amount_at=None)
    assert 0 < _taken(card, link, board) <= _taken(card, six, board)


def test_an_abilitys_x_is_paid_past_its_own_cost():
    # {X}{2}{R}: on a turn with six lands X is 2 or 3 (5.56 mana less 3)
    card = test_card("Boommobile")
    (link,) = _walker_links(card)
    assert [n for n, _share in nc._dealt_on(card, link, LIMITED, 6)] == [2, 3]
    # a -X planeswalker gives up its printed loyalty at most
    sorin = test_card("Sorin, Grim Nemesis")
    (minus,) = _walker_links(sorin)
    assert dict(nc._dealt_on(sorin, minus, LIMITED, 7))[6] == 1


def test_a_printed_part_stands_beside_what_is_counted():
    # 2 plus the number of Mounts and Vehicles you control: at a fixed 2 .00008, at 3
    # .00239; one or more of them stands on about a third of the boards
    card = test_card("Road Rage")
    (link,) = _walker_links(card)
    two, three = (replace(link, amount=n, amount_at=None) for n in (2, 3))
    assert _taken(card, two) == pytest.approx(0.00008, rel=0.05)
    assert 0.3 * 0.00239 < _taken(card, link) < _taken(card, three)


def test_a_returned_cards_mana_value_is_the_damage():
    # the artifact or creature card returned from the graveyard: its mean mana value lies
    # between 2 and 3, so between a tenth and a quarter of a destroying spell's
    card = test_card("Pyretic Rebirth")
    (link,) = _walker_links(card)
    destroys = replace(link, route="destroy", certain=True)
    assert 0.1 < _taken(card, link) / _taken(card, destroys) < 0.2324


# invariant: it fails when an X that no mana pays reads the lands of the turn
def test_an_x_paid_in_cards_keeps_its_word():
    # "you may collect evidence X. When you do, ... deals X damage"
    got = nc.permanents_removed(test_card("Incinerator of the Guilty"), LIMITED)
    assert nc.LOYALTY in {word for word, _verb in got.left}


# invariant: neither mana nor loyalty pays it, so no turn says how much it is
def test_an_x_paid_in_counters_keeps_its_word():
    # "Remove X +1/+1 counters from Auntie Blyte: It deals X damage to any target"
    got = nc.permanents_removed(test_card("Auntie Blyte, Bad Influence"), LIMITED)
    assert nc.LOYALTY in {word for word, _verb in got.left}
    assert got.theirs.alternative.planeswalker == 0


def test_two_equal_damages_aimed_apart_are_two():
    """2 to a player or a planeswalker and 2 to a creature: both happen."""
    name = "Huntmaster of the Fells // Ravager of the Fells"
    got = nc.permanents_removed(test_card(name), LIMITED).theirs
    assert got.kinds.planeswalker > 0
    assert got.alternative.total == 0
