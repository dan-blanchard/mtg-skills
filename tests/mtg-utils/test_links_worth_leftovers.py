"""What a use is worth, four leftovers (ADR-0070's amendment of that name).

Real cards (ADR-0056) through the public entries on the real boards, each
worked by hand from its oracle text and the board's inputs (data/arrival.json's
rows, data/stay.json's per-copy stay on limited, the board's reaches, curves
and combat shares; ``~/mtg/tuner-work/cause-graph/impact/slice-worth-leftovers/
handwork.py``, which calls no library timing or worth function) within a
two-sided range.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, bodies
from mtg_utils._analysis.links.mana_impact import (
    chooses,
    counted_links,
    link_mana,
    mana_made,
)
from mtg_utils.testkit import test_card

#: A two-sided range around a value worked by hand.
WITHIN = 0.005


def _ids(x: object) -> str:
    return getattr(x, "name", str(x))


# ── 1. an optional activation is never worth less than nothing ────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 1.8729), (BRAWL, 2.4460), (COMMANDER, 3.1609)],
    ids=_ids,
)
def test_an_activation_that_would_lose_mana_is_not_made(board, hand):
    """Wayfarer's Bauble ({1}): "{2}, {T}, Sacrifice this artifact: Search
    your library for a basic land card, put that card onto the battlefield
    tapped, then shuffle." Used once, on the turn its two mana is there (the
    other-permanent row of mana value 2: 0.8300 uses on limited). A use is
    worth the tapped land's mana over the turns left less the {2}: 0.669 on
    limited's turn 7, 0.271 on 8, 0.007 on 9, then -0.168 on 10, -0.279 on 11,
    less after. Activating is its controller's choice (CR 117.1b), so those
    late uses count 0, not less: 1.8729 mana on limited (2.4460 Brawl, 3.1609
    Commander; signed 1.8489 / 2.4362 / 3.1496)."""
    card = test_card("Wayfarer's Bauble")
    (link,) = counted_links(card)
    assert chooses(link)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand", "floored"),
    [
        (LIMITED, 1.7129, 1.7379),
        (BRAWL, 2.2653, 2.2751),
        (COMMANDER, 3.0542, 3.0655),
    ],
    ids=_ids,
)
def test_a_mandatory_trigger_keeps_a_use_that_loses_mana(board, hand, floored):
    """Galactic Wayfarer ({2}{G}): "When this creature enters, create a Lander
    token. (It's an artifact with '{2}, {T}, Sacrifice this token: Search your
    library for a basic land card, put it onto the battlefield tapped, then
    shuffle.')" The trigger is no choice of its controller's, so its use keeps
    its sign: on each turn the creature row of mana value 3 casts it, the
    tapped land's mana over the turns left less the Lander's {2} (0.007 on
    limited's turn 9, -0.168 on 10, less after): 1.7129 mana on limited
    (2.2653 Brawl, 3.0542 Commander). Were the same trigger one its controller
    may decline (``ManaLink.optional``), its late uses would count 0: 1.7379
    (2.2751, 3.0655)."""
    card = test_card("Galactic Wayfarer")
    (link,) = counted_links(card)
    assert not chooses(link)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)
    declinable = replace(link, optional=True)
    assert chooses(declinable)
    assert link_mana(declinable, card, board) == pytest.approx(floored, rel=WITHIN)


def test_a_may_before_the_mana_is_the_controllers_choice():
    """Fire Lord Ozai: "Whenever Fire Lord Ozai attacks, you may sacrifice
    another creature. If you do, add an amount of {R} equal to the sacrificed
    creature's power." The "you may" before the mana is its controller's
    (CR 603.5: the choice is made when the ability resolves); Galactic
    Wayfarer's enters trigger has none."""
    (ozai,) = counted_links(test_card("Fire Lord Ozai"))
    assert ozai.optional
    assert chooses(ozai)
    (wayfarer,) = counted_links(test_card("Galactic Wayfarer"))
    assert not wayfarer.optional


# ── 2. a token that leaves with its maker lasts as long as its maker ──────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 1.9390), (BRAWL, 2.3376), (COMMANDER, 1.9255)],
    ids=_ids,
)
def test_a_token_its_maker_sacrifices_as_it_leaves_lasts_as_the_maker(board, hand):
    """Horned Stoneseeker ({1}{R}): "When this creature enters, create a
    tapped Powerstone token. (It's an artifact with '{T}: Add {C}. …') When
    this creature leaves the battlefield, sacrifice a Powerstone." The
    Powerstone is made on each copy's arrival turn (the creature row of mana
    value 2: 0.8713 casts on limited), taps from the next turn, and goes when
    the creature does: each later turn by the board's reach and the
    creature's own stay from that turn (on limited the per-copy stay of a
    two-drop creature), 1.9390 mana on limited (2.3376 Brawl, 1.9255
    Commander). Read with a noncreature token's own stay it was 2.8396
    (2.9738, 3.4130)."""
    card = test_card("Horned Stoneseeker")
    (link,) = counted_links(card)
    assert link.leaves_with_maker
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 2.2941), (BRAWL, 2.6471), (COMMANDER, 3.1366)],
    ids=_ids,
)
def test_a_token_no_text_takes_back_keeps_its_own_stay(board, hand):
    """Thran Spider ({3}): "When this creature enters, you and target opponent
    each create a tapped Powerstone token." Nothing of its text removes the
    Powerstone as it leaves, so the token keeps a noncreature token's own
    stay: over the creature row of mana value 3 (0.8372 casts on limited),
    4.066 mana for one made on turn 3, 3.315 on 4: 2.2941 mana on limited
    (2.6471 Brawl, 3.1366 Commander), only its own Powerstone counted."""
    card = test_card("Thran Spider")
    assert not any(link.leaves_with_maker for link in counted_links(card))
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


# ── 3. a supply caps a trigger's rate; it does not multiply it ────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 0.5197), (BRAWL, 0.6220), (COMMANDER, 0.6746)],
    ids=_ids,
)
def test_creatures_to_give_up_cap_a_triggers_own_rate(board, hand):
    """Fire Lord Ozai ({3}{B}): "Whenever Fire Lord Ozai attacks, you may
    sacrifice another creature. If you do, add an amount of {R} equal to the
    sacrificed creature's power." The power is an amount counted off the
    board the number does not carry: 1 mana a use, and the link counts once
    with its repeating reading as a ceiling. Repeating, its attack goes off
    on 0.42 of the turns it is out from the turn after it arrives (1.8561
    such turns on limited, the mana-creature curve), and the creature it
    gives up comes from half the arriving creatures, 0.28 a turn: no more
    than min(0.42, 0.28) a turn, 0.5197 uses, under its once reading 0.5706
    (once, by the copy's stay, the turn after it arrives). Brawl and
    Commander: 2.2288 x min(0.42, 0.355) = 0.7912 and 2.7017 x min(0.42,
    0.55) = 1.1347, each above once, 0.6220 and 0.6746. Multiplied, 0.42 x
    0.28 a turn, it read 0.2183 / 0.3323 / 0.6241."""
    assert mana_made(test_card("Fire Lord Ozai"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 1.8916), (BRAWL, 2.7709), (COMMANDER, 5.0170)],
    ids=_ids,
)
def test_an_activation_cost_is_used_at_the_creatures_it_is_fed(board, hand):
    """Ashnod's Altar ({3}): "Sacrifice a creature: Add {C}{C}." An
    activation has no rate of its own: it is used at the rate creatures are
    fed to it, half the arriving creatures (0.28 a turn on limited), each
    turn it is out (3.3778 turns on a rock's curve): 2 x 3.3778 x 0.28 =
    1.8916 mana (Brawl 2 x 3.9026 x 0.355 = 2.7709, Commander 2 x 4.5609 x
    0.55 = 5.0170), as before."""
    assert mana_made(test_card("Ashnod's Altar"), board) == pytest.approx(
        hand, rel=WITHIN
    )


# ── 4. ``bodies`` reads the combat rate for a combat event ────────────────────


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # 4 x 0.7301 turns out x 0.315 (stated 0.5: 1.4601)
        ("Koma, World-Eater", LIMITED, 0.9199),
        ("Koma, World-Eater", BRAWL, 1.5666),
        ("Koma, World-Eater", COMMANDER, 1.6452),
        # 1 x 1.9390 turns out x 0.315 (stated 0.5: 0.9695)
        ("Precinct Captain", LIMITED, 0.6108),
        ("Precinct Captain", BRAWL, 0.7364),
        ("Precinct Captain", COMMANDER, 0.6065),
    ],
    ids=_ids,
)
def test_a_combat_damage_token_maker_goes_off_at_the_combat_rate(name, board, hand):
    """Koma, World-Eater ({3}{G}{G}{U}{U}): "Whenever Koma deals combat damage
    to a player, create four 3/3 blue Serpent creature tokens named Koma's
    Coil." Precinct Captain ({W}{W}): "Whenever this creature deals combat
    damage to a player, create a 1/1 white Soldier creature token." Each
    goes off on the turns it is out from the turn after it arrives (CR
    302.6: 0.7301 such turns for the seven-drop on limited, 1.2434 Brawl,
    1.3057 Commander; 1.9390, 2.3376, 1.9255 for the two-drop) when it
    attacks and is not blocked, the measured combat rate 0.42 x (1 - 0.25)
    = 0.315 a turn, as the removal and card-draw numbers read it, not the
    stated 0.5 of an event the board has no rate for."""
    assert bodies(test_card(name), board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 1.3102), (BRAWL, 1.9289), (COMMANDER, 2.1305)],
    ids=_ids,
)
def test_a_token_maker_at_a_step_keeps_its_rate(board, hand):
    """Koma, Cosmos Serpent ({3}{G}{G}{U}{U}): "At the beginning of each
    upkeep, create a 3/3 blue Serpent creature token named Koma's Coil." No
    combat: one token each turn the seven-drop is out from the turn it
    arrives (each player's upkeep, so the next one comes after the cast),
    1.3102 on limited (1.9289 Brawl, 2.1305 Commander), as before."""
    assert bodies(test_card("Koma, Cosmos Serpent"), board) == pytest.approx(
        hand, rel=WITHIN
    )
