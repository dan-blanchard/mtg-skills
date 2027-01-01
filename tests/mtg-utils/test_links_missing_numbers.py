"""Lines whose text is read right and whose one missing number is read now (slice
missing-numbers-1; ADR-0070's amendment "the numbers sixty cards were missing"): each
card's figure on limited inside a range worked by hand, by its own logged uses where
the logs hold them."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links.impact import LIMITED as PLAIN
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._card_ir import trees
from mtg_utils.testkit import test_card

#: limited, each line at its card's own logged uses where the logs count them
LIMITED = replace(PLAIN, own_counts=True)
EVENTS, BOOSTS, DRAWS, LIFE = "effect events", "boosts", "card draw", "life"
MANA, MILL = "mana", "mill"


def _figure(name: str, family: str, part: str) -> float:
    read = vr.card_readout(test_card(name), LIMITED)
    return sum(
        figure.value
        for one in read.families
        if one.family == family
        for figure in one.figures
        if figure.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .391 logged uses, each one defense counter your way
        ("Portent Tracker", EVENTS, "RemoveCounter/defense: yours", 0.35, 0.43),
        # .713 logged uses on one permanent or player
        ("Powerful Broker", EVENTS, "ProliferateTarget: yours", 0.65, 0.78),
        # .097 Mounts saddled and .398 Vehicles awake
        ("Guidelight Matrix", EVENTS, "BecomeSaddled/another: yours", 0.45, 0.55),
        # .553 and 1.707 logged returns; the Auras on it are the same return
        ("Spectral Shepherd", EVENTS, "Bounce/yours: yours", 0.5, 0.61),
        ("Essence Reliquary", EVENTS, "Bounce/yours: yours", 1.55, 1.88),
        # .193 logged attacks on a battle x half a round of four power more (.9)
        ("War-Trained Slasher", BOOSTS, "yours", 0.06, 0.11),
        # 2.07 logged attacks x .474 paid: two counters and flying for good (5.7 to 7)
        ("Guide of Souls", BOOSTS, "yours", 4.9, 7.0),
        # .912 logged combats x half a round of +3/+3 on a 4/4 (1.6 to 1.8 a turn)
        ("Freelance Muscle", BOOSTS, "yours", 0.6, 0.95),
        # one keyword (.44), and the second where an Equipment of yours is out (.16 to
        # .32 by turn): "instead" is both
        ("Éowyn, Lady of Rohan", BOOSTS, "yours", 0.46, 0.56),
        # it waits out its first turn (CR 302.6): 2.6 to 2.8 later turns out a copy,
        # crewed on the .377 counted, at about 1.26 casts: 1.2 to 1.4 mana
        ("Flywheel Racer", MANA, "made", 1.15, 1.45),
        # .77 casts x about half kicked x four cards
        ("Monstrous War-Leech", MILL, "yours", 1.0, 2.2),
        # its logged uses: each is one counter more, that turn
        ("Prairie Dog", EVENTS, "AddTargetReplacement/AddCounter: yours", 0.3, 0.39),
        # .347 logged third levels x an X/X haste land on six lands (15 to 21 of stock)
        ("Druid Class", "bodies made (no token)", "yours", 4.8, 7.4),
        # +3/+0 for good (2.0 to 2.4) x .7 cast x .3 two doors are unlocked
        ("Rampaging Soulrager", BOOSTS, "yours", 0.35, 0.55),
        # its upkeep trigger, logged .175 times a copy: it asks before it goes off
        ("Invasion of Fiora", DRAWS, "turned over: yours", 0.15, 0.19),
        ("Invasion of Fiora", LIFE, "turned over: yours", -0.19, -0.15),
        # .594 taken x .77 of its turns held x a 1/1's stock at turns 5 to 7 (8.3)
        ("Coerced to Kill", "creatures taken", "yours: the body gained", 3.2, 4.2),
        # one front face, which phase's card data lists twice
        ("Scavenger Regent", "protection", "yours", 0.12, 0.18),
        # its creature is .844 casts x .69 (.31 were the Omen, its own share): 3 life
        # a coming
        ("Bloomvine Regent", LIFE, "yours", 1.9, 2.25),
    ],
)
def test_the_figure_is_the_one_worked_by_hand(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    "name",
    [
        "Portent Tracker",
        "Powerful Broker",
        "Guidelight Matrix",
        "Spectral Shepherd",
        "Essence Reliquary",
        "War-Trained Slasher",
        # its back, put there as the flashback resolves, is the card turning over
        "Esper Origins",
        # its fighter is aimed at theirs alone
        "Epic Fight",
        # the draw it hands out is its controller's
        "Herd Heirloom",
        "Guide of Souls",
        "Freelance Muscle",
        "Druid Class",
        "Rampaging Soulrager",
        # a type added by a static is a kind of its own
        "Laughing Jasper Flint",
        "Flywheel Racer",
        "Monstrous War-Leech",
        "Prairie Dog",
        "Éowyn, Lady of Rohan",
        "Invasion of Fiora",
        "Coerced to Kill",
        "Scavenger Regent",
    ],
)
def test_no_line_of_it_is_left_unread(name: str) -> None:
    assert vr.card_readout(test_card(name), LIMITED).not_read == ()


# invariant: "for each spell other than the first" stands under the same wrapper
def test_a_count_past_the_first_is_no_larger_of_two() -> None:
    # a 2/2 (5.0 alone) and two counters for each spell of the turn past the first
    assert _figure("Outlaw Stitcher", "creature tokens' bodies", "yours") > 7
    assert vr.card_readout(test_card("Outlaw Stitcher"), LIMITED).not_read == ()


# invariant: what a later "if you do" waits on is paid, never a gain (Temur Sabertooth)
def test_a_return_that_pays_for_the_rest_is_no_gain() -> None:
    kinds = {one.kind for one in learned_lines(test_card("Temur Sabertooth"), LIMITED)}
    assert "own-return" not in kinds


def test_the_energy_its_own_ability_pays_is_not_left_over() -> None:
    # 2.5 energy given, 2.07 x .474 x three paid
    left = [
        one.amount
        for one in learned_lines(test_card("Guide of Souls"), LIMITED)
        if one.kind == "energy-left"
    ]
    assert sum(left) < 0.3


# invariant: phase's own data; it fails once phase lists the face once, and then
# ``trees._each_face_once`` goes
def test_phase_still_lists_the_front_of_an_omen_dragon_twice() -> None:
    oid = test_card("Scavenger Regent")["oracle_id"]
    trees.phase_records_for(oid)
    raw = [rec["name"] for rec in trees._RECORDS_MEMO[oid]]
    assert raw.count("Scavenger Regent") == 2
    read = [rec["name"] for rec in trees.phase_records_for(oid)]
    assert sorted(read) == ["Exude Toxin", "Scavenger Regent"]


# invariant: the digest and the two counts of the file are what its script wrote
def test_the_crew_share_is_the_count() -> None:
    path = files("mtg_utils").joinpath("data/vehicle_crew.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "c7b5d0cc905ed5537e0697270cabceee13b70bf5c06c630f5e86796ae58ea16c"
    )
    data = json.loads(path.read_text(encoding="utf-8"))
    assert (data["crewed"], data["turns"]) == (47615, 126202)
    assert data["share"] == pytest.approx(data["crewed"] / data["turns"], abs=5e-5)


def _learned(name: str, kind: str) -> float:
    lines = learned_lines(test_card(name), LIMITED)
    return sum(one.amount for one in lines if one.kind == kind)


@pytest.mark.parametrize(
    ("name", "kind", "low", "high"),
    [
        # kicked on a part of its casts: four cards on those alone, the sheet's 1.65
        ("Monstrous War-Leech", "mill", 1.5, 1.8),
        # two taps on its casts, kicked or not, not twice over (2.6): 1.3, and beside them
        # a stun counter each on the .59 of its casts logged with the kicker: .76
        ("Stall for Time", "taps", 1.9, 2.2),
        # a tap a cast (.8) and its 1/1 copy's own on the casts that make one (.3), each
        # with its stun counter
        ("Splash Lasher", "taps", 2.0, 2.4),
    ],
)
def test_a_paid_way_is_read_on_the_casts_that_pay(
    name: str, kind: str, low: float, high: float
) -> None:
    assert low <= _learned(name, kind) <= high


def test_an_own_return_it_may_decline_is_a_gift() -> None:
    # "return up to one other target artifact you control": .55 to .85 uses, another
    # artifact of yours out on .55 to .7 of them
    assert 0.35 <= _learned("Nobody", "own-return") <= 0.6
    # "return a land you control" is the price of the line
    assert _learned("Zell Dincht", "own-return") == 0


def test_a_mode_that_moves_three_counters_reads_the_turns_a_battle_stands() -> None:
    # .69 logged arrivals x three counters x a battle standing on half of them
    assert (
        _figure("Etched Host Doombringer", EVENTS, "RemoveCounter/defense: yours")
        >= 0.9
    )
    assert (
        _figure("Etched Host Doombringer", EVENTS, "RemoveCounter/defense: yours")
        <= 1.2
    )


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("Etched Host Doombringer", "the turns a battle stands"),
        ("Freelance Muscle", "the larger of two counts"),
        ("Druid Class", "that land is lost with it"),
    ],
)
def test_the_sheet_says_which_way_it_errs(name: str, said: str) -> None:
    read = vr.card_readout(test_card(name), LIMITED)
    words = [w for one in read.families for f in one.figures for w in f.words]
    assert any(said in word for word in words)


def test_a_spells_keyword_on_its_new_tokens_is_no_trick() -> None:
    # "Create two 1/1 ... tokens. They gain first strike": nothing is killed or kept
    # by a trick on a creature already there; the keyword's rent for half a round
    assert _figure("Mardu Charm", BOOSTS, "theirs, killed by a trick") == 0
    assert 0.05 <= _figure("Mardu Charm", BOOSTS, "yours") <= 0.25


def test_the_energy_left_is_what_the_paid_share_leaves() -> None:
    # three given on .81 arrivals, three paid on the .27 of them that pay: 1.61 left
    assert 1.45 <= _learned("Cyclops Superconductor", "energy-left") <= 1.8


# invariant: an ability's haste for its own new tokens is read as the base read it
def test_an_abilitys_haste_for_its_new_tokens_is_still_read() -> None:
    assert (
        _figure(
            "Mardu Monument", BOOSTS, "theirs, attacks of your creatures it gives haste"
        )
        > 0.5
    )
