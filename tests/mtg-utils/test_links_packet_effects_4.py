"""Lines whose effect nobody answered for (round 2's packet effects-4): a wait on a
narrowed kind of creature or token, a copy each turn, cards exiled for another line of
the card, a card cast from a graveyard at a price. Each through the public entry on real
cards; a range is a hand figure a tenth either way, worked from the board's pinned casts,
turns out and event rates."""

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils.testkit import test_card


def _rows(name):
    return ac.classify(fm.card_row(test_card(name)))


def _unit(name, unit, face=""):
    (row,) = [a for a in _rows(name) if a.unit == unit and (not face or a.face == face)]
    return row


def _figure(name, family, part):
    card = test_card(name)
    got = next(f for f in fm.FAMILIES if f.name == family).read(card, LIMITED, None)
    return next(f.value for f in got if f.part == part)


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # a creature of 3 mana stands 1.88 rounds (between its turns out and those with
        # its first), .43 deaths of yours a round: .81; of attacking ones (.69)
        ("Ares, God of War", "draw", "yours", 0.5, 0.615),
        # the same .81 of nontoken ones (.82), two counters each
        ("Anafenza, Unyielding Lineage", "boost", "counters placed", 1.19, 1.46),
        # 1.55 rounds x .46, legendary (.095) and attacking (.69); all of yours untap,
        # as many as attacked, about two
        ("Éomer, Marshal of Rohan", "effect_events", "Untap: yours", 0.084, 0.104),
        # one Clue of its own a cast of 6 mana (.594)
        (
            "Persuasive Interrogators",
            "effect_events",
            "GivePlayerCounter: theirs",
            # the one Clue it brings, .60 cast x .70 cracked, and another card's .1 of
            # its .72 later turns: (.42 + .07) x .95, two counters each
            0.86,
            1.08,
        ),
        # a copy each of its own turns out: 1.17 at 4 mana, 1.48 at 3; at combat its
        # first turn too (1.93)
        (
            "Taskmaster, Mercenary Mimic",
            "effect_events",
            "BecomeCopy: yours",
            1.05,
            1.29,
        ),
        ("Absorbing Man", "effect_events", "BecomeCopy: yours", 1.33, 1.63),
        ("Deepfathom Echo", "effect_events", "BecomeCopy: yours", 1.74, 2.12),
        # 1.94 turns out x .42 attacks x .7 for a card of the kinds in the graveyard
        (
            "Bilbo, Thief in the Night",
            "effect_events",
            "CastFromZone: yours",
            0.51,
            0.63,
        ),
        # 2.77 end steps x .95, a chosen discard (.75 of a card) .7 of the time
        ("Oblivious Bookworm", "draw", "yours", 1.13, 1.38),
        # as the best single X, near {3}{R} for a 3/2 (1.29): {2}{G} for a 2/2 on turn 5
        # up to {5}{G} for a 5/5; half a round each use
        (
            "Lair of the Hydra",
            "made body",
            "yours",
            2.13,
            3.61,
        ),  # the curve by size, 2026-12-24
        # one use a cast (.871) x .7 for the forage x .7 for a creature card there
        ("Osteomancer Adept", "effect_events", "CastFromZone: yours", 0.384, 0.47),
    ],
)
def test_what_a_line_nobody_answered_for_reads(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "unit", "key"),
    [
        # the turning is the other face's lines, whatever it waits on
        ("Archangel Avacyn // Avacyn, the Purifier", 1, "N7"),
        ("Daring Sleuth // Bearer of Overwhelming Truths", 0, "N7"),
        # cards exiled for another line of the card to play or take
        ("Raphael, Most Attitude", 0, "N10"),
        ("Connecting the Dots", 1, "N10"),
        ("Rogue Class", 2, "N10"),
        ("Nightveil Specter", 0, "N10"),
        ("Dragon Grip", 0, "flash"),
        # an attack the opponents may pay for
        ("Dáin, Lord of the Iron Hills", 0, "attacks-taxed"),
        ("Ghostly Prison", 0, "attacks-taxed"),
    ],
)
def test_a_line_another_line_or_the_games_carry(name, unit, key):
    row = _unit(name, unit, name.partition(" // ")[0])
    assert row.key == key
    assert not row.silent


def test_a_modal_lines_two_effects_are_both_read():
    row = _unit("Proud Pack-Rhino", 0)
    assert row.kinds == ("PutCounter/shield", "Proliferate")
    assert not row.silent


# a card that turns where it stands came on an earlier turn (CR 302.6, 701.27c); one
# cast turned over arrives, and its haste is its attack on the turn it comes
@pytest.mark.parametrize(
    ("name", "face", "cls"),
    [
        ("Harried Artisan // Phyrexian Skyflayer", "Phyrexian Skyflayer", ac.A),
        ("Invasion of Zendikar // Awakened Skyclave", "Awakened Skyclave", ac.A),
    ],
)
def test_haste_on_a_back_is_worth_nothing_where_the_card_turns(name, face, cls):
    (row,) = [a for a in _rows(name) if a.keyword == "Haste" and a.face == face]
    assert row.cls == cls


def test_a_land_that_wakes_for_good_with_a_pump_inside_its_band():
    # a 5-mana card's 2/4 is 4.8 a round for .92 to 1.61 rounds (4.4 to 7.7); a
    # land woken for {5} waits for mana nothing else wants: less, and more than half
    read = vr.card_readout(test_card("Great Hall of the Biblioplex"), LIMITED)
    (body,) = [f for f in read.families if f.family == "creature body"]
    assert 4.4 <= body.figures[0].value <= 5.4  # the curve by size, 2026-12-24
    assert body.figures[0].status == "quick pass"


# near misses: cards exiled that no line of the card takes; a creature that enters as a
# copy, whose copies stay the leave family's
def test_what_keeps_its_own_reading():
    assert _unit("Doomsday Excruciator", 0).key != "N10"
    assert not _unit("Altered Ego", 1).silent
