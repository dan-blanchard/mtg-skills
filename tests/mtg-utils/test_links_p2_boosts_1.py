"""The second wave's first packet of boosts: reach given for good, a Cursed Role, a
raise of no band beside another effect, a die's attach, two kinds counted together,
the counters a creature has as it dies, an X of artifacts or tokens, a bargained trick.

Every range is a quarter either way of a figure worked by hand from the pinned figures
of limited and the card (the sums: impact/p2-boosts-1/table.tsv)."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import having, how_many
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import LIMITED


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Assemble the Entmoot", 1.55, 2.55),
        ("Cursed Courtier", -4.40, -2.60),
        (
            "Honored Dreyleader",
            0.469,  # the step on the same creature, 2026-12-25
            0.782,  # the step on the same creature, 2026-12-25
        ),  # event counted (worked: Dreyleader, Torgal, Wildgrowth)
        ("Mutagen Man, Living Ooze", 2.60, 4.40),
        ("Goblin Morningstar", 1.24, 2.07),  # the step on the same creature, 2026-12-25
        ("Cryptic Coat", 0.453, 0.756),  # the step on the same creature, 2026-12-25
        (
            "Ultros, Obnoxious Octopus",
            0.0825,  # the step on the same creature, 2026-12-25
            0.138,  # the step on the same creature, 2026-12-25
        ),  # eight mana spent on .015 of turn 7's casts (.083 of six x .43 x .43)
    ],
)
def test_a_boost_is_near_its_hand_figure(name, low, high):
    assert low <= bi.boosted(testkit.test_card(name), LIMITED).yours <= high


@pytest.mark.parametrize(
    ("name", "at", "low", "high"),
    [
        (
            "Longshot Squad",
            1,
            0.222,
            0.366,
        ),  # the step on the same creature, 2026-12-25
        ("Diminisher Witch", 0, 1.10, 1.84),
        ("Gadwick's First Duel", 0, 1.35, 2.25),
        # on another small creature of yours where one is there (.41 to .70 of turns)
        (
            "Spiteful Hexmage",
            0,
            -2.00,
            -0.999,
        ),  # the step on the same creature, 2026-12-25
    ],
)
def test_one_line_is_near_its_hand_figure(name, at, low, high):
    card = testkit.test_card(name)
    part = bi.link_boosted(card_boost_links(card)[at], card, LIMITED)
    assert low <= part.value <= high
    assert part.status == "quick pass"


@pytest.mark.parametrize(
    "name",
    [
        "Longshot Squad",
        "Tangled Skyline",
        "Cursed Courtier",
        "Asinine Antics",
        "Territorial Witchstalker",
        "Nimrodel Watcher",
        "Mutagen Connoisseur",
        "Spire Mechcycle",
        "Glyph Elemental",
        "Quirion Beastcaller",
        "Aerith Gainsborough",
        "Archon's Glory",
        "Reckless Pyrosurfer",
        "Secluded Starforge",
    ],
)
def test_every_line_of_the_card_is_read(name):
    lines = ac.classify(fm.card_row(testkit.test_card(name), LIMITED))
    assert ac.card_class(lines).startswith("covered")
    assert not any(line.silent for line in lines)


def test_reach_adds_nothing_to_what_blocks_fliers_already():
    assert bi.keyword_worth("reach", 5, "flying", 6) == 0
    assert bi.keyword_worth("reach", 5, "reach", 6) == 0
    # half of 4.8 at the counted fifth of blocks that are blocks of fliers
    assert 0.4 <= bi.keyword_worth("reach", 5, "neither", 6) <= 0.6


def test_a_counted_condition_weighs_an_event_by_turn():
    """Power 4 or greater is held on a tenth to a third of the turns, never on .7."""
    card = testkit.test_card("Territorial Witchstalker")
    ((_kind, events),) = ei.events(card, LIMITED).parts
    assert 0.35 <= events <= 0.62


def test_artifacts_tapped_are_the_artifacts_you_have():
    card = testkit.test_card("Secluded Starforge")
    link = next(lk for lk in card_boost_links(card) if lk.verb == "Pump")
    assert (link.amount, link.counts) == ("counted", f"{having.YOURS}Type:Artifact")
    # its own Robot, made at five mana, is an artifact more on a few late turns: .31 of
    # the average deck's alone
    assert (
        0.173 <= ab.ability_boosts(card, LIMITED).yours <= 0.206
    )  # the step on the same creature, 2026-12-25


def test_two_kinds_no_file_counts_as_one_are_counted_apart():
    both = "Either:Subtype:Food|Subtype:Squirrel"
    assert len(how_many.counted_arms(both, LIMITED)) == 2
    assert how_many.counted_arms("Subtype:Squirrel", LIMITED) == ()
    levels = dict(
        how_many.levels_of(having.OTHERS + both, {}, LIMITED, 5, out=True, itself=False)
    )
    # neither: 1 - .162 and 1 - .040 together
    assert levels[0] == pytest.approx(0.804, abs=0.005)
    assert sum(levels.values()) == pytest.approx(1, abs=0.001)


def test_a_grown_creature_leaves_its_counters_behind():
    """What it dies with is what its own trigger placed, never none."""
    card = testkit.test_card("Quirion Beastcaller")
    dies = next(lk for lk in card_boost_links(card) if lk.own_death)
    levels = bi.held_levels(dies.counts, dies, card, LIMITED, 5)
    assert 1.0 <= sum(n * share for n, share in levels) <= 2.5


def test_a_fight_beside_the_pump_is_still_the_removal_numbers():
    """The near miss: what a bargain gives up is a cost, what a bite kills is not."""
    card = testkit.test_card("Turn // Burn")
    lines = ac.classify(fm.card_row(card, LIMITED))
    assert ac.card_class(lines) != "covered"
