"""Slice open-top-2c: how a card's lines add up, the bodies and tokens they make, sweeps
and the halves of a split card (ADR-0070's amendment of the same name). Each range stands
round a figure worked by hand."""

from __future__ import annotations

import math

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import bodies, faces, having, learned, own_counts
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import token_counts as tc
from mtg_utils._analysis.links.arrivals_impact import arrival_rows
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.ways import as_cast
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]


def _figure(name: str, family: str, part: str = "yours", board=COUNTED) -> float:
    (one,) = (
        one
        for read in card_readout(testkit.test_card(name), board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )
    return one.value


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # the Meteorites' own .61 mana, and .28 on top of a tap she watches
        ("Roxanne, Starfall Savant", "mana", "had a use", 0.80, 1.25),
        # a noncreature spell's counter 3.63, the third draw's .28
        ("Astrologian's Planisphere", "boosts", "yours", 3.80, 4.05),
        # 1.1 arrivals, each a body of the 2.0 to 2.4 counters on it by then: 6.0 points
        # at one each, 9.2 at two
        ("Warden of the Grove", "bodies made (no token)", "yours", 8.0, 11.0),
        # 2.53 combats at 2.2 points, another artifact beside it on .62 of them, sent
        # on .3 where any creature attacks on .42 (one that was none: .22 of .71)
        ("Synthesizer Labship", "bodies made (no token)", "yours", 2.1, 2.9),
        # .59 of chapter I and the .74 the log has for II and III, of the card I exiled
        ("The Cloning of Shredder", "tokens", "yours", 1.15, 1.50),
        # chapter IV comes on .55 to .60 of the copies, a Treasure spent on a fifth
        ("The Misty Mountains Cold", "tokens", "yours", 0.33, 0.52),
        # as big as the 2.5 cards its own uses exiled in a game, .8 a round, not 2; and
        # crewed on no turn it is tapped for them: .84 of 2.84 crewed turns left, at 2.1
        ("Unlicensed Hearse", "creature body", "yours", 1.2, 2.3),
        # .55 attacks, .3 of them let off for his 4 power
        ("Combustion Man", "life", "theirs", 0.5, 0.8),
        # .28 uses, each its own 2/3 exiled for a card
        ("Nyx Weaver", "removal", "yours: paid", 0.2, 0.35),
    ],
)
def test_a_line_adds_what_it_does_beside_the_others(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


def test_the_counters_a_card_counts_on_itself_grow_with_its_stay():
    warden = testkit.test_card("Warden of the Grove")
    board = as_cast(warden, COUNTED)
    (raw,) = bodies.card_made_body_links(warden)
    link = own_counts.on(warden, raw, board)

    def mean(turn: int) -> float:
        spread = mb.placed_by_then(warden, link, board, turn)
        assert math.isclose(sum(share for _n, share in spread), 1)
        return sum(n * share for n, share in spread)

    # out since the turn before: one end step; a copy of turn 3 on turn 5: two
    assert mean(4) == pytest.approx(1.0, abs=0.1)
    assert 1.3 < mean(5) < 1.8
    assert mean(8) > mean(5) + 0.5


def test_treasures_a_sagas_chapters_make_are_there_by_the_last_of_them():
    """The Misty Mountains Cold asks for four Treasures and makes one a chapter: the
    log's 2.05 later chapters are fewer at each, and only the fourth finds four."""
    saga = testkit.test_card("The Misty Mountains Cold")
    board = as_cast(saga, COUNTED)
    links = [own_counts.on(saga, one, board) for one in bodies.card_body_links(saga)]
    met = {}
    for link in links:
        there = tc.holds(saga, link, board)
        assert there is not None
        met[link.chapter] = there(link.chapter + 2)
    assert max(met[1], met[2], met[3]) < 0.05
    assert 0.7 < met[4] < 0.9
    came = {
        link.chapter: math.fsum(tc._at_its_chapter(saga, link, board).own_use.uses)
        for link in links
    }
    assert came[1] > came[2] > came[3] > came[4] > 0.5
    assert math.fsum(came.values()) == pytest.approx(2.91, abs=0.02)


def test_a_count_logged_with_nothing_to_aim_at_asks_for_one_there():
    """Synthesizer Labship's "up to one other target artifact": each turn's count at the
    chance of another artifact on that turn, one for every use."""
    ship = testkit.test_card("Synthesizer Labship")
    board = as_cast(ship, COUNTED)
    (raw,) = bodies.card_made_body_links(ship)
    link = own_counts.on(ship, raw, board)
    assert not own_counts.aimed(ship, link)
    every = dict(mb.use_profile(ship, mb.replace(link, asks=""), board)[0])
    aimed = dict(mb.use_profile(ship, link, board)[0])
    for turn in (4, 8):
        there = having.chance("Type:Artifact", 1, board, turn, out=True, itself=False)
        assert aimed[turn] == pytest.approx(every[turn] * there)


@pytest.mark.parametrize("name", ["Hustle // Bustle", "Fuss // Bother"])
def test_no_half_of_a_split_card_is_cast_more_than_its_copies_were(name):
    """Only the chosen half is cast (CR 709.3a): each is an option at the .564 (.744)
    casts the log holds for both together, never at its own cost's .78 and .66."""
    card = testkit.test_card(name)
    counted = own_counts.of(card)
    assert counted is not None
    halves = faces.reads(card, COUNTED)
    assert [half.either for half in halves] == [True, True]
    for half in halves:
        cast = sum(share for _turn, share in arrival_rows(half.card, half.board))
        assert cast == pytest.approx(math.fsum(counted.casts), rel=0.02)


def test_who_pays_for_a_sweep_of_one_mana_value_picks_it():
    """Dauntless Dismantler's .255 uses: an artifact of theirs at the least each, yours
    of the same mana value by chance alone (.075 + .043 and .068 + .039 before)."""
    theirs, yours = (
        sum(
            _figure("Dauntless Dismantler", "removal", f"{side}: {kind}")
            for kind in ("artifact", "artifact creature")
        )
        for side in ("theirs", "yours")
    )
    assert 0.2 <= theirs <= 0.35
    assert 0.02 <= yours <= 0.07


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .47 casts on 1.7 attackers, gone for good
        ("Settle the Wreckage", 0.70, 0.90),
        # .54 casts on 1.7, away until cast again (.55 of a kill)
        ("Aetherize", 0.44, 0.58),
        # turned up on .29 after their attack: 1.7 back to the hand
        ("Thousand Winds", 0.24, 0.48),
    ],
)
def test_a_sweep_held_for_their_attack_takes_the_attackers_of_that_turn(
    name, low, high
):
    assert low <= _figure(name, "removal", "theirs") <= high


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # cast on .43 of the copies, on turn 7 and later: three turns are left
        ("Wisdom of Ages", 0.9, 1.7),
        # an enchantment's own static stays with it
        ("Proft's Eidetic Memory", 3.5, 5.5),
    ],
)
def test_no_maximum_hand_size_is_learned_beside_what_a_line_brings(name, low, high):
    lines = learned.learned_lines(testkit.test_card(name), COUNTED)
    (turns,) = (one.amount for one in lines if one.kind == learned.NO_MAXIMUM)
    assert low < turns < high
