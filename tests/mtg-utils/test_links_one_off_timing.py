"""A one-off use is counted where its card is still out (ADR-0070's amendment
of that name): a use that happens once, on a turn later than its card
arrives, happens only in the games that reach that turn and in which the
card is still out (``impact.once_after``): each copy's arrival share, times
the board's reach of the turn of use, times the copy's own stay to it. It
replaced "a card that costs as much as the ability asks" (``once(asked)``),
which knew no stay and, past the arrival rows' last mana value, no wait.

CR 302.6: "A creature's activated ability with the tap symbol or the untap
symbol in its activation cost can't be activated unless the creature has
been under its controller's control continuously since their most recent
turn began." An activated ability is used no sooner than its own mana is
there (stated: Dan's decision, 2026-11-29: the later of the card's mana
value and the ability's mana).

Real cards (ADR-0056) through the public entries on the real boards, each
worked by hand from its oracle text and the board's inputs (data/arrival.json's
rows, data/stay.json's per-copy stay on limited, the board's reaches and
curves; ``~/mtg/tuner-work/cause-graph/impact/slice-one-off-timing/handwork.py``)
within a two-sided range.
"""

from __future__ import annotations

import itertools
from dataclasses import replace

import pytest

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    card_link_impact,
    impact,
    use_turns,
)
from mtg_utils._analysis.links.mana_impact import _lasting, mana_made
from mtg_utils.testkit import test_card

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

BOARDS = [LIMITED, BRAWL, COMMANDER]


def _ids(x: object) -> str:
    return getattr(x, "name", str(x))


def _uses(delivery: str, mana_value: int, board, **kw) -> float:
    """A one-off creature's uses in a game (``use_turns``, summed)."""
    return sum(
        n
        for _t, n in use_turns(
            delivery, mana_value, board, repeatable=False, stays="creature", **kw
        )
    )


# ── an ability that asks more mana than its card ───────────────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.5286),
        (BRAWL, 0.4815),  # repinned: hold's level (slice H)
        (COMMANDER, 0.4734),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_dearer_ability_waits_for_its_mana_and_the_copys_stay(board, hand):
    """Dismissive Pyromancer ({1}{R}): "{2}{R}, {T}, Sacrifice this creature:
    It deals 4 damage to target creature." Used once, on the first own turn
    after each copy arrives that its {T} is free (CR 302.6) and its three
    mana is there: turn 3 for a copy cast on turn 2, the turn after for a
    later one, by the reach of that turn and the copy's stay to it: 0.5921
    uses on limited (0.6859 Brawl, 0.6360 Commander), times one use's take
    0.8928 (0.8488, 0.8852) = 0.5286 creatures. As a card of mana value 3
    (the old stand-in) it read 0.8372 uses and 0.7475 creatures, above the
    same card with an {R} ability."""
    card = test_card("Dismissive Pyromancer")
    got, link = impact(card, board, "theirs")
    assert got == pytest.approx(hand, rel=WITHIN)
    # never above the same use asking only {R}
    cheap = replace(link, mana=1)
    assert got <= card_link_impact(card, cheap, board, "theirs") + 1e-9


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.8099),
        (BRAWL, 0.6797),  # repinned: hold's level (slice H)
        (COMMANDER, 0.7815),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_one_drop_with_an_eight_mana_ability_needs_its_stay(board, hand):
    """Shore Keeper ({U}): "{7}{U}, {T}, Sacrifice this creature: Draw three
    cards." Used once on own turn 8 (its eight mana; a copy cast later, the
    turn after), in the games that reach it and only where the one-drop is
    still out: 0.2842 uses on limited (0.3126 Brawl, 0.3009 Commander), times
    three cards times the delivered share 0.95 = 0.8099 cards. As a card of
    mana value 8 it read 0.6149 uses (1.7525 cards): no stay."""
    assert cards_gained(test_card("Shore Keeper"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.0916),
        (BRAWL, 0.7702),  # repinned: hold's level (slice H)
        (COMMANDER, 1.3717),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_land_fetch_that_waits_counts_fewer_but_earlier_uses(board, hand):
    """Oashra Cultivator ({G}): "{2}{G}, {T}, Sacrifice this creature: Search
    your library for a basic land card, put it onto the battlefield tapped,
    then shuffle." Used once on own turn 3 (its three mana; a later copy the
    turn after), by reach and the copy's stay: 0.6409 uses on limited, 0.3128
    of them on turn 3. A use is worth the tapped land's mana over the turns
    left, less the {2}{G} it spends: 2.884 on turn 3, 1.920 on 4, 1.016 on 5,
    0.248 on 6, -0.331 on 7, less after, and an activation is never worth
    less than nothing (ADR-0070's amendment "what a use is worth, four
    leftovers"): the turns from 7 count 0. Summed: 1.0916 mana on limited
    (1.1834 Brawl, 1.5053 Commander; signed, as before that amendment, 0.9656
    / 1.1165 / 1.4177).

    With the floor it no longer rises on limited (1.0953 as a card of mana
    value 3, floored the same way): the uses the wait drops were the late,
    worthless ones."""
    assert mana_made(test_card("Oashra Cultivator"), board) == pytest.approx(
        hand, rel=WITHIN
    )


# ── no one-off use count above the same use with no wait ───────────────────────


@pytest.mark.parametrize("board", BOARDS, ids=_ids)
@pytest.mark.parametrize("asked", [0, 1, 3, 8])
@pytest.mark.parametrize("mana_value", [1, 2, 6, 7, 9])
def test_a_later_one_off_never_counts_above_its_arrival(board, asked, mana_value):
    """A one-off use held back a turn, asking any mana, is never used more
    often than the card arrives (``use_turns`` with no wait and no mana)."""
    arrive = _uses("activated", mana_value, board)
    later = _uses("activated", mana_value, board, mana=asked, wait=1)
    assert later <= arrive + 1e-12


# ── a one-off at a step the cast turn has passed, and a landfall one-off ──────
#
# CR 500.1: "A turn consists of five phases, in this order: beginning,
# precombat main, combat, postcombat main, and ending." CR 501.1: "The
# beginning phase consists of three steps, in this order: untap, upkeep, and
# draw." A permanent cast in a main phase has passed its own upkeep, so an
# upkeep trigger first goes off on the next turn; the land played to pay for
# it has entered already, so a landfall trigger too (CR 305.2: "A player can
# normally play one land during their turn").


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Child of Gaea", LIMITED, 0.3182),  # from the code
        (
            "Child of Gaea",
            BRAWL,
            0.2824,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        ("Child of Gaea", COMMANDER, 0.345),  # repinned: hold's level (slice H)
        ("Thopter Assembly", LIMITED, 0.3182),  # from the code
        (
            "Thopter Assembly",
            BRAWL,
            0.2824,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
        ("Thopter Assembly", COMMANDER, 0.345),  # repinned: hold's level (slice H)
    ],
    ids=_ids,
)
def test_a_six_drops_upkeep_one_off_waits_and_needs_its_stay(name, board, hand):
    """Child of Gaea ({3}{G}{G}{G}): "At the beginning of your upkeep,
    sacrifice this creature unless you pay {G}{G}." Thopter Assembly ({6}):
    "At the beginning of your upkeep, if you control no Thopters other than
    this creature, return this creature to its owner's hand …" Each takes
    the card itself once, at its first upkeep after the cast: each copy's
    arrival share times the reach of the next turn times the six-drop's stay
    to it, 0.3116 of the games on limited (0.5076 Brawl, 0.5476 Commander).
    As a card one mana dearer it read 0.6149, above the share with no wait
    (0.5937): the old stand-in's ceiling."""
    got = impact(test_card(name), board, "yours")[0]
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.3238),  # from the code
        (BRAWL, 0.2154),  # repinned: hold's level (slice H)
        (COMMANDER, 0.2937),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_seven_drops_upkeep_one_off_waits_too(board, hand):
    """Elder Spawn ({4}{U}{U}{U}): "At the beginning of your upkeep, unless
    you sacrifice an Island, sacrifice this creature and it deals 6 damage to
    you." Once, the turn after each copy's cast, by reach and stay: 0.3217 of
    the games on limited (0.4579 Brawl, 0.5327 Commander). The arrival rows
    stop at seven, so as a card one mana dearer it never waited (0.6149, its
    no-wait share)."""
    got = impact(test_card("Elder Spawn"), board, "yours")[0]
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.3392),
        (BRAWL, 0.2708),  # repinned: hold's level (slice H)
        (COMMANDER, 0.3211),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_landfall_one_off_waits_for_the_next_land(board, hand):
    """Seer's Sundial ({4}): "Landfall — Whenever a land you control enters,
    you may pay {2}. If you do, draw a card." Counted once (its payment), on
    the turn after each copy's cast, by reach and the artifact's stay: 0.5101
    uses on limited, times one card, the delivered share 0.95 and the one
    condition value 0.70 = 0.3392 cards (0.5643 and 0.3753 on Brawl, 0.6240
    and 0.4150 in Commander). As a card one mana dearer it read 0.4447."""
    got = cards_gained(test_card("Seer's Sundial"), board)
    assert got == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", BOARDS, ids=_ids)
@pytest.mark.parametrize("mana_value", [1, 3, 6, 7, 9])
def test_a_passed_step_one_off_never_counts_above_its_arrival(board, mana_value):
    """An upkeep one-off, or a landfall one, is never used more often than
    the card arrives."""
    arrive = _uses("triggered:enters", mana_value, board)
    assert _uses("triggered:phase", mana_value, board, step="Upkeep") < arrive
    assert _uses("triggered:enters", mana_value, board, landfall=True) < arrive


# ── a made token's lasting mana, from the turn it is made ─────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 2.3064),  # from the code
        (BRAWL, 1.7879),  # repinned: hold's level (slice H)
        (COMMANDER, 2.3845),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_token_made_on_arrival_lasts_from_that_turn(board, hand):
    """Argothian Opportunist ({2}{G}): "When this creature enters, create a
    tapped Powerstone token. (It's an artifact with '{T}: Add {C}. …')" The
    Powerstone is in play from the turn it is made and taps from the next:
    each later turn by the board's reach and the noncreature token's stay
    (E29's stay by class and cast turn on limited, ``survives_other``
    elsewhere), 4.066 mana for one made on turn 3 on limited, 3.315 on 4;
    over the card's 0.8372 casts (0.2557 of them on turn 3), 2.2941 mana.
    (Horned Stoneseeker, this test's card before ADR-0070's amendment "what a
    use is worth, four leftovers", sacrifices its Powerstone as it leaves:
    its token takes the card's stay, ``test_links_worth_leftovers``.)"""
    assert mana_made(test_card("Argothian Opportunist"), board) == pytest.approx(
        hand, rel=WITHIN
    )


def test_a_later_token_never_lasts_longer_on_limited():
    """On limited, a token made later is in play for no more of the game: its
    lasting mana falls turn by turn (it ROSE past turn 6 while a token was
    priced as a card of that mana value: 1.032, 1.059, 1.297, 1.715 for a
    Powerstone made on turns 6 to 9). Brawl's and Commander's reaches are
    rough in their tails, where the games that last have more turns left."""
    board = LIMITED
    lasting = [_lasting(turn, board, 1, "mana_creature") for turn in range(1, 15)]
    assert all(b <= a + 1e-12 for a, b in itertools.pairwise(lasting))
    other = [_lasting(turn, board, 1, "other") for turn in range(1, 15)]
    assert all(b <= a + 1e-12 for a, b in itertools.pairwise(other))


# ── what does not move ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # "When this creature enters, draw a card.": a one-off on the card's
        # own arrival turn, 0.95 x the creature|2 row's cast share (0.8713)
        ("Elvish Visionary", LIMITED, 0.8277),
        (
            "Elvish Visionary",
            BRAWL,
            0.7153,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Elvish Visionary", COMMANDER, 0.7342),  # repinned: hold's level (slice H)
        # "At the beginning of your upkeep, you draw a card and lose 1 life.":
        # a repeating step trigger, each turn out from the next, 0.95 x 2.1180
        ("Phyrexian Arena", LIMITED, 2.0121),
        (
            "Phyrexian Arena",
            BRAWL,
            1.6929,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Phyrexian Arena", COMMANDER, 2.2996),  # repinned: hold's level (slice H)
        # "Draw two cards.": a sorcery, 2 x 0.95 x the instant-or-sorcery|3
        # row's cast share (0.7628)
        ("Divination", LIMITED, 1.4492),
        (
            "Divination",
            BRAWL,
            1.1304,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Divination", COMMANDER, 1.2950),  # repinned: hold's level (slice H)
    ],
    ids=_ids,
)
def test_arrival_turn_repeating_and_spell_uses_do_not_move(name, board, hand):
    """A one-off on its card's arrival turn, a repeating ability and a
    sorcery read as before the slice (``impact.use_turns``' ``once`` and the
    repeating path)."""
    assert cards_gained(test_card(name), board) == pytest.approx(hand, rel=WITHIN)
