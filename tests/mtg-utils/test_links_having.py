"""The chance that you have a kind (batch B8): a boost under a condition that asks
you to have it, and a boost on one creature of it. The hand figures:
``~/mtg/tuner-work/cause-graph/impact/reach-and-when/hand3.py``."""

import hashlib
import math
from dataclasses import replace
from importlib.resources import files
from unittest import mock

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import ability_boost_impact as ab
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import having
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.impact import BRAWL, LIMITED

KINDS = files("mtg_utils").joinpath("data/kinds_held.json")
KINDS_SHA256 = "82ef013a50b302879573ba51054716528ee9d5d90a217065d2c7cd0d7f8873fc"


def _asking(name):
    card = testkit.test_card(name)
    return card, next(lk for lk in bo.card_boost_links(card) if lk.asks)


def test_the_kinds_file_is_the_scripts():
    assert hashlib.sha256(KINDS.read_bytes()).hexdigest() == KINDS_SHA256


@pytest.mark.parametrize(
    ("name", "asks"),
    [
        ("Drover of the Mighty", ("Subtype:Dinosaur", 1, False)),
        ("Barrow Naughty", ("Subtype:Faerie", 1, True)),
        ("Dáin's Company", ("Subtype:Dwarf", 1, True)),
        ("Gaelicat", ("Type:Artifact", 2, False)),
        ("Greymond, Avacyn's Stalwart", ("Subtype:Human", 4, False)),
        ("Wingrattle Scarecrow", ("Creature & HasColor:Blue", 1, False)),
        ("Jetmir, Nexus of Revels", ("Creature", 3, False)),
        ("Inventor's Apprentice", ("Type:Artifact", 1, False)),
    ],
)
def test_what_a_condition_asks_you_to_have(name, asks):
    assert _asking(name)[1].asks == asks


@pytest.mark.parametrize(
    ("name", "board", "want"),
    [
        (
            "Drover of the Mighty",
            LIMITED,
            0.30275,  # the step on the same creature, 2026-12-25
        ),  # own-turns and own-kinds  ; from the code
        (
            "Drover of the Mighty",
            BRAWL,
            0.10553,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        # a Human asking for four Humans is one of them: three others
        (
            "Greymond, Avacyn's Stalwart",
            LIMITED,
            # and one of those the +2/+2 is for: 1 + 1.8 others x .30 Humans on turn 6
            # for 2.8 x .30, x 1.68 (0.16627)
            0.13392,  # the step on the same creature, 2026-12-25
        ),  # own-turns and own-kinds  ; from the code
        (
            "Wingrattle Scarecrow",
            LIMITED,
            0.48212,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Jetmir, Nexus of Revels",
            LIMITED,
            2.5206,
        ),  # own-turns  ; from the code  ; the step on the same creature, 2026-12-25
        (
            "Jetmir, Nexus of Revels",
            BRAWL,
            1.6467,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        # artifacts held in the sets that ask, by own turn (turn_events.json): the band
        # step's rents, 4.089 always, at two of them; 5.60 and 4.95 always, at one
        (
            "Gaelicat",
            LIMITED,
            0.6309,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        (
            "Gravblade Heavy",
            LIMITED,
            1.2597,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        ("Gravblade Heavy", BRAWL, 1.1189),  # the step on the same creature, 2026-12-25
        # "another": any other Faerie the average deck holds
        (
            "Barrow Naughty",
            LIMITED,
            0.07686,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
        (
            "Barrow Naughty",
            BRAWL,
            0.017727,
        ),  # own-turns  ; the step on the same creature, 2026-12-25
        (
            "Dáin's Company",
            LIMITED,
            0.06426,
        ),  # own-turns and own-kinds  ; the step on the same creature, 2026-12-25
    ],
)
def test_a_boost_while_you_have_a_kind(name, board, want):
    """Its reading as if it held, at the chance worked by hand; never above it."""
    card = testkit.test_card(name)
    links = [lk for lk in bo.card_boost_links(card) if lk.asks]
    parts = [bi.link_boosted(lk, card, board) for lk in links]
    assert sum(p.value for p in parts) == pytest.approx(want, rel=0.002)
    for link, part in zip(links, parts, strict=True):
        if part.value:  # a link of the card may be unsized whatever its condition
            assert part.status == qp.QUICK
            assert part.value < bi.link_boosted(qp.lifted(link), card, board).value


def test_more_of_a_kind_is_never_likelier():
    card = testkit.test_card("Jetmir, Nexus of Revels")
    links = [lk for lk in bo.card_boost_links(card) if lk.asks]
    held = [bi.holding(lk, card, LIMITED)(6) for lk in links]
    assert [lk.asks[1] for lk in links] == [3, 6, 9]
    assert held == sorted(held, reverse=True)
    assert held[0] == pytest.approx(0.5341, abs=0.001)


# invariant: the counts over all own turns, as the base read every asker
def test_on_limited_a_kind_is_counted():
    """Own turn 5, over the decks of the sets that play it: a Dwarf is out on 11.3%
    of turns and two on 2.9%; two artifacts on 20.8% (a share read as independent
    creatures said 14.6%, 1.0% and, over all sets, far less)."""
    for kind, least, want in (
        ("Subtype:Dwarf", 1, 0.1128),
        ("Subtype:Dwarf", 2, 0.0288),
        ("Type:Artifact", 2, 0.2075),
    ):
        got = having.chance(kind, least, LIMITED, 5, out=False, itself=False)
        assert got == pytest.approx(want, abs=1e-4), (kind, least)


def test_another_of_its_kind_stands_beside_it():
    """No cell by a card's name: a second Barrow Naughty is "another Faerie", counted
    beside a creature card of yours that is out."""
    card, link = _asking("Barrow Naughty")
    there = having.kinds_beside()["beside"]["Subtype:Faerie"]
    share = bi.holding(link, card, LIMITED)
    for turn in range(3, 13):
        assert share(turn) == there[str(turn)][0]


@pytest.mark.parametrize(
    ("name", "digest"),
    [
        (
            "kinds_played.json",
            "618ce58109e08a78c560a0938dc7454952449404dfe634a71bf9fd39aa1562ae",
        ),
        (
            "turn_counts.json",
            "473815413858e12cbaf89570acc5bb1fcae8a9aaa0c0fdc4fd70777532886f97",
        ),
    ],
)
def test_the_second_halfs_files_are_the_scripts(name, digest):
    path = files("mtg_utils").joinpath("data/" + name)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest


def test_off_limited_the_boards_own_composition_is_read():
    """Never limited's share: a Human is 23.9% of Brawl's played creature cards, a
    Detective about 1%; artifacts are a count beside the creatures out."""
    assert having.creature_share("Subtype:Human", 5, BRAWL) == pytest.approx(
        0.2391, abs=1e-4
    )
    assert having.creature_share("Subtype:Detective", 5, BRAWL) < 0.015
    mean = BRAWL.mean_on("yours", 5) * 0.4172
    one, two = (
        having.chance("Type:Artifact", n, BRAWL, 5, out=True, itself=False)
        for n in (1, 2)
    )
    assert one == pytest.approx(1 - math.exp(-mean), abs=1e-4)
    assert two == pytest.approx(1 - math.exp(-mean) * (1 + mean), abs=1e-4)


def test_your_lands_are_counted():
    """Six lands on own turn 5: 4.1% of turns; thirteen were never counted."""
    for least, want in ((5, 0.6944), (6, 0.0406), (7, 0.0079), (13, None)):
        got = having.chance("Type:Land", least, LIMITED, 5, out=True, itself=False)
        assert got == (want and pytest.approx(want, abs=1e-4)), least


def _turn_link(name):
    card = testkit.test_card(name)
    return card, next(lk for lk in bo.card_boost_links(card) if lk.held == "turn")


def test_a_saddled_attack_is_the_counted_share_of_attacks():
    """Mounts attack saddled on 60.8% of their attacks."""
    card, link = _turn_link("Rambling Possum")
    got = ab.link_ability_boost(link, card, LIMITED)
    plain = ab.link_ability_boost(replace(link, watch_narrowed=()), card, LIMITED)
    assert got.value == pytest.approx(0.608 * plain.value, rel=1e-6)
    assert got.value == pytest.approx(
        0.242, abs=0.005
    )  # own-turns  ; the step on the same creature, 2026-12-25


@pytest.mark.parametrize(
    ("name", "limited", "brawl"),
    [
        ("Marketwatch Phantom", 0.2326, 0.2090),
        ("Neighborhood Guardian", 0.2596, 0.23790),
    ],
)
def test_a_kind_that_enters_is_counted(name, limited, brawl):
    """Creatures with power 2 or less entering: 0.52 a turn of yours, never 0.7 of
    every creature's, nor the flat half a turn."""
    card, link = _turn_link(name)
    assert link.event_row == "enters:Power:LE:2"
    for board, want in ((LIMITED, limited), (BRAWL, brawl)):
        got = ab.link_ability_boost(link, card, board)
        assert got.value == pytest.approx(want, rel=0.01)


@pytest.mark.parametrize(
    ("name", "board", "want"),
    [
        (
            "Abzan Falconer",
            LIMITED,
            0.8352,
        ),  # the step on the same creature, 2026-12-25
        ("Abzan Falconer", BRAWL, 0.7818),  # the step on the same creature, 2026-12-25
        (
            "Zegana, Utopian Speaker",
            LIMITED,
            0.4020,
        ),  # from the code  ; the step on the same creature, 2026-12-25
        # row CN.3 (G540): no counter of its own, the board's stated share (LOW)
        (
            "Badgermole",
            LIMITED,
            0.3136,
        ),  # from the code  ; the step on the same creature, 2026-12-25
    ],
)
def test_a_keyword_your_countered_creatures_have(name, board, want):
    """The keyword lands with each counter the card itself places: on its own body
    once (0.518 landings, 2.04 points a landing on turn 4 for flying)."""
    card = testkit.test_card(name)
    link = next(lk for lk in bo.card_boost_links(card) if lk.held == "static")
    assert bi.link_boosted(link, card, board).value == pytest.approx(want, rel=0.01)


def test_past_the_largest_count_there_is_no_answer():
    """Seven enchantments were never counted."""
    card, link = _asking("Hallowed Haunting")
    assert link.asks[1] == 7
    assert bi.holding(link, card, LIMITED) is None


# invariant: a kind no file holds has no chance, on the base too
def test_a_kind_no_file_answers_has_no_chance():
    """A Locus or a red permanent is counted by no file."""
    for kind in ("Subtype:Locus", "HasColor:Red"):
        got = having.chance(kind, 1, LIMITED, 5, out=True, itself=False)
        assert got is None, kind
    # a Gate is counted since slice counts-tail (data/kinds_of_land.json)
    card, link = _asking("Gatebreaker Ram")
    assert bi.link_boosted(link, card, LIMITED).word == ""


def _pick(name):
    card = testkit.test_card(name)
    return card, next(lk for lk in bo.card_boost_links(card) if bi.pick_kind(lk))


@pytest.mark.parametrize(
    ("name", "want"),
    [
        ("Heart Wolf", 0.00444),
        ("Enslaved Dwarf", 0.08580),
    ],  # trigger-rates-2  ; the step on the same creature, 2026-12-25
)
def test_a_pick_of_a_kind(name, want):
    """ "Target Dwarf creature", "target black creature": the chance there is one,
    on the kind's own mix."""
    card, link = _pick(name)
    part = ab.link_ability_boost(link, card, LIMITED)
    assert part.value == pytest.approx(want, rel=0.01)
    assert (bi.PICK_ROW, qp.QUICK) in part.inputs


def test_a_creature_that_may_pick_itself_always_has_one():
    """Veteran Cathar, a Human: "target Human" is itself at the least."""
    card, link = _pick("Veteran Cathar")
    assert bi.pick_reach(link, card, LIMITED, 5)[0] == 1.0


def test_a_dead_card_is_never_its_own_target():
    """Venerable Knight picks a Knight as it dies (CR 109.2): one of those that stood
    beside it, .099 .131 .138 of own turns 4, 6 and 8 (the average deck's turns, .161
    .184 .186, read .2543)."""
    card, link = _pick("Venerable Knight")
    part = bi.link_boosted(link, card, LIMITED)
    assert part.value == pytest.approx(
        0.0899, rel=0.01
    )  # the step on the same creature, 2026-12-25


@pytest.mark.parametrize(
    "name",
    ["Bejeweled Warg", "Captain Storm, Cosmium Raider", "Venerable Knight"],
)
def test_a_pick_of_a_kind_is_never_above_a_pick_of_any(name):
    card, link = _pick(name)
    read = ab.link_ability_boost if link.held == "turn" else bi.link_boosted
    for board in (LIMITED, BRAWL):
        anyone = read(replace(link, narrowed=()), card, board)
        assert read(link, card, board).value <= anyone.value


def test_a_pick_waiting_on_a_type_stays_unsized():
    """ "Whenever another Bear you control enters": the event's rate is unread."""
    card = testkit.test_card("Ayula, Queen Among Bears")
    words = [
        bi.link_boosted(lk, card, LIMITED).word for lk in bo.card_boost_links(card)
    ]
    assert bi.NARROWED_PICK in words


def test_a_first_landing_is_never_more_than_the_counters_events():
    """A counter its own body gets again and again brings the keyword once."""
    card = testkit.test_card("Abzan Falconer")
    own = next(lk for lk in bo.card_boost_links(card) if lk.held == "counter")
    landed = sum(q for _t, q in bi._first_landings(own, card, LIMITED))
    assert 0 < landed < bi.link_boosted(own, card, LIMITED).events


def test_the_opponents_counters_bring_no_keyword():
    """A counter placed on their creature gives yours nothing."""
    card = testkit.test_card("Abzan Falconer")
    own, static = bo.card_boost_links(card)
    theirs = replace(own, side="theirs")
    with mock.patch.object(bi, "card_boost_links", return_value=(theirs, static)):
        assert bi._on_countered(static, card, LIMITED) is None


def test_an_event_boost_starts_after_the_card_arrives():
    """Ogre Battledriver: its boost waits on another creature entering."""
    card, link = _turn_link("Ogre Battledriver")
    for board, want in ((LIMITED, 0.2730), (BRAWL, 0.2628)):  # from the code
        got = ab.link_ability_boost(link, card, board)
        assert got.value == pytest.approx(want, abs=0.002)


def test_a_kind_is_never_likelier_than_any_creature():
    """An Ally on own turn 2: 0.403 of all own turns hold one, 0.062 of the turns
    beside a creature card of yours hold another; 0.13 a second creature of any kind."""
    for kind in having.kinds_held()["held"]:
        for turn in range(1, 13):
            for least in (1, 2):
                beside, there = (
                    having.creatures(kind, least, LIMITED, turn, out=out, itself=False)
                    for out in (True, False)
                )
                if beside is None or there is None:
                    continue
                assert beside <= LIMITED.untapped_others(least, turn)
                assert there <= LIMITED.at_least("yours", least, turn)
    ally = having.creatures("Subtype:Ally", 1, LIMITED, 2, out=True, itself=False)
    assert ally == pytest.approx(0.062, abs=0.0005)
    assert ally < LIMITED.untapped_others(1, 2)
