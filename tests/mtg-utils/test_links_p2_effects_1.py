"""Round 2's packet p2-effects-1: a target that must attack alone, a base power that
becomes another's, a group's Vehicles, what untaps in the other player's untap step.
Each through the public entry on real cards; a range is a hand figure a tenth either way,
worked from the board's pinned casts, turns out and counted shares."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import uncounterable_impact
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.protection import card_protection_links
from mtg_utils.testkit import test_card


def _rows(name):
    return ac.classify(fm.card_row(test_card(name)))


def _open(name):
    """The card's lines the meter does not count as read."""
    return [
        a.unit
        for a in _rows(name)
        if a.cls not in ("A", "W", "N", "C", "B") or a.silent
    ]


def _figure(name, family, part):
    card = test_card(name)
    got = next(f for f in fm.FAMILIES if f.name == family).read(card, LIMITED, None)
    return next(f.value for f in got if f.part == part)


# invariant: the base's figure lies within the tolerance too, the pin follows the code
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # 2.53 turns out x .41 uses of a {T} x .33 of them with ONE attacker x .95
        ("Crowd of True Believers", "life", "yours", 0.29, 0.355),
        # hexproof for its Mounts (.09 of 2.5 creatures: .30) and .2 Vehicles x .42, .57
        # were it always, x .29: the part of their leavings that falls on your own turn;
        # x .67: her Mounts are among the others, she is none herself
        ("Miriam, Herd Whisperer", "protection", "yours", 0.09, 0.13),
        # the same reach, +1/+1: .68 for its Mounts alone, x .67 as a Human Pilot is none
        (
            "Cloudspire Captain",
            "boost",
            "yours",
            0.302,
            0.368,
        ),  # the step on the same creature, 2026-12-25
        # 1.94 turns out x .09 Dinosaurs entering x the .02 creatures with power enough
        # to make a 3/2 a large body x half a round of the 2.2 between the two
        ("Belligerent Yearling", "boost", "yours", 0.0027, 0.0042),
        # vigilance: 1.61 rounds x 2.6 creatures x .2 with a counter x .72
        (
            "Ivorytusk Fortress",
            "boost",
            "yours",
            0.345,
            0.422,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        # 2.5 rounds x 2.2 creatures x .6 x the .93 that print no vigilance
        (
            "Dazzling Theater // Prop Room",
            "boost",
            "yours",
            1.42,
            1.74,
        ),  # the step on the same creature, 2026-12-25
        # on itself: 2.27 rounds x .59
        (
            "Thousand Moons Infantry",
            "boost",
            "yours",
            0.661,
            0.809,
        ),  # the step on the same creature, 2026-12-25
        # .782 cast x .95 x the 2.4 mana value of what it takes, kicked or not
        ("Expel the Unworthy", "life", "theirs", -1.96, -1.6),
        # .902 cast x .7 that pay {2}: one opposing creature tapped, one step kept down
        # on the arrivals with the mana of both (gates.BESIDE, mends-a)
        ("Snaremaster Sprite", "taps", "theirs: tapped", 0.48, 0.58),
        ("Snaremaster Sprite", "taps", "theirs: kept down", 0.48, 0.58),
        # the own turns after the one it comes on, at the share with a second draw (.08
        # .12 .14 .16 on turns 3 to 6): .296
        ("Emrakul's Messenger", "mana", "made", 0.27, 0.325),
    ],
)
def test_a_figure_is_the_hand_figure(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high
    assert not _open(name)


def test_mana_on_the_other_players_turn_is_used_as_often_as_you_cast_then():
    from mtg_utils._analysis.links import mana_use
    from mtg_utils._analysis.links.mana import card_mana_links

    card = test_card("Bender's Waterskin")
    (link,) = [one for one in card_mana_links(card) if one.their_turn]
    # 2.88 turns out with its first x the .13 casts a turn of yours on
    # the other player's turns 6 to 9
    assert 0.337 <= mana_use.link_used(link, card, LIMITED)[0] <= 0.411
    assert not _open("Bender's Waterskin")


@pytest.mark.parametrize(
    ("name", "kind", "low", "high"),
    [
        # .871 of the seen copies are cast, one creature blanked each
        ("The Wondrous Wasp", "locks", 0.78, 0.96),
        # one more cast a card, from the graveyard, for its {W} and {2} more
        ("Raffine's Guidance", "static:GraveyardCastPermission/self", 1, 1),
    ],
)
def test_a_line_the_games_are_to_weigh(name, kind, low, high):
    (line,) = [x for x in learned_lines(test_card(name), LIMITED) if x.kind == kind]
    assert low <= line.amount <= high
    assert not _open(name)


def test_split_second_keeps_the_spell_from_a_counterspell():
    # "players can't cast spells" while it is on the stack (CR 702.61a)
    card = test_card("Siege Smash")
    (link,) = [one for one in card_protection_links(card) if one.protects == "spell"]
    assert link.verb == "cant_be_countered"
    assert uncounterable_impact.link_kept(link, card, LIMITED).parts
    assert not _open("Siege Smash")


def test_what_keeps_its_own_reading():
    # the creature it returns has no abilities: its body's points do not say so
    assert _open("Xu-Ifit, Osteoharmonist") == [0]
    # lands and artifacts that untap too are read by nothing: its line stays open
    assert _open("Seedborn Muse") == [0]
