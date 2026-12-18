"""What a use is worth, four leftovers (ADR-0070's amendment of that name).

Real cards (ADR-0056) through the public entries on the real boards, each
worked by hand from its oracle text and the board's inputs (data/arrival.json's
rows, data/stay.json's per-copy stay on limited, the board's reaches, curves
and combat shares; ``~/mtg/tuner-work/cause-graph/impact/slice-worth-leftovers/
handwork.py``, which calls no library timing or worth function, and fix round
1's ``slice-worth-leftovers-fix1/handwork.py``, which calls only a land's own
use profile, ``mana_impact.uses``) within a two-sided range narrower than the
move each test guards.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, bodies
from mtg_utils._analysis.links.mana_impact import (
    chooses,
    counted_links,
    mana_made,
)
from mtg_utils.testkit import test_card

#: A two-sided range around a value worked by hand: narrower than the
#: smallest move a test here guards (Wayfarer's Bauble on Commander, +0.36%).
WITHIN = 0.001


def _ids(x: object) -> str:
    return getattr(x, "name", str(x))


# ── 1. an optional activation is never worth less than nothing ────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.8729),
        (BRAWL, 1.8489),  # repinned: hold's level (slice H)
        (COMMANDER, 2.9441),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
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
    ("board", "hand"),
    [
        (LIMITED, 1.7379),
        (BRAWL, 1.3504),  # repinned: hold's level (slice H)
        (COMMANDER, 2.3305),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_landers_own_use_is_its_controllers_choice(board, hand):
    """Galactic Wayfarer ({2}{G}): "When this creature enters, create a Lander
    token. (It's an artifact with '{2}, {T}, Sacrifice this token: Search your
    library for a basic land card, put it onto the battlefield tapped, then
    shuffle.')" The trigger that makes the token is mandatory, but the use
    that loses mana late is the token's own ability, an activated one (CR
    111.10u gives a Lander token that text; CR 117.1b: "A player may
    activate an activated ability any time they have priority"), so it is
    its controller's choice and worth no less than leaving the token unused.
    On each turn the creature row of mana value 3 casts it, the tapped
    land's mana over the turns left less the Lander's {2}: 0.007 on
    limited's turn 9, then -0.168 on 10 and less after, which count 0:
    1.7379 mana on limited (2.2751 Brawl, 3.0655 Commander; signed 1.7129 /
    2.2653 / 3.0542)."""
    card = test_card("Galactic Wayfarer")
    (link,) = counted_links(card)
    assert not chooses(link)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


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


# ── fix round 1: what declining a chosen use leaves ───────────────────────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.6217),
        (BRAWL, 3.8628),
        (COMMANDER, 9.0657),
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_land_whose_one_ability_is_declined_makes_nothing(board, hand):
    """Cabal Coffers (a land): "{2}, {T}: Add {B} for each Swamp you
    control." Its Swamps are 0.6 of your lands (the stated share of a deck's
    lands with a basic land type, one colour of identity). A use nets the
    Swamps less {2}, past the land drop's one mana; declined, the land makes
    nothing, minus the drop: each turn it is used, max(S - 2, 0) - 1. On
    Commander S is 1.794 on turn 3, 2.352 on 4, 2.904 on 5 (worth -1.000,
    -0.648, -0.096), 3.432 on 6 (+0.432), 3.960 on 7 (+0.960): 9.0657 mana
    (limited 1.6217, Brawl 5.9012). Floored at 0 rather than at what
    declining leaves it read 3.4830 / 7.5118 / 10.8036."""
    card = test_card("Cabal Coffers")
    (link,) = counted_links(card)
    assert chooses(link)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.2965),
        (BRAWL, 3.0052),
        (COMMANDER, 6.4147),
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_land_declined_for_its_free_mana_keeps_the_drop(board, hand):
    """Nykthos, Shrine to Nyx: "{T}: Add {C}. {2}, {T}: Choose a color. Add
    an amount of mana of that color equal to your devotion to that color."
    Devotion is the stated 0.5 a land, all to one colour (colourless
    identity). Declined, the land taps for its {C}, worth 0 past the drop:
    each turn max(D - 2, 1) - 1, so the early turns (D 1.495 on Commander's
    turn 3) count 0, not less: 6.4147 mana on Commander (limited 1.2965,
    Brawl 4.3034), unchanged by fix round 1."""
    card = test_card("Nykthos, Shrine to Nyx")
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("board", "hand"),
    [(LIMITED, 0.0), (BRAWL, 0.0), (COMMANDER, 0.1441)],
    ids=_ids,
)
def test_a_token_a_land_makes_by_tapping_spends_the_lands_mana(board, hand):
    """The Great Mound (a land): "{T}: Add {C}. {3}, {T}: Create a tapped
    Vibranium token. (It's an artifact with indestructible and '{T}: Add
    {C}. …')" The token gives a mana each turn from the next by a
    noncreature token's stay, less the {3} and the {C} the land's tap would
    have made; declined, the land taps for that {C}, worth 0 past the drop.
    The {T} taps the Mound itself, so the {3} comes from three other lands
    (CR 107.5: "A permanent that's already tapped can't be tapped again to
    pay the cost"): first used on four lands, own turn 4 (ADR-0070's
    amendment "two timing leftovers"). Each turn it is used, max(token - 4,
    0): on Commander the token's mana is 4.1445 made on turn 4 (worth
    0.1445, weight 0.9970), 3.595 on 5 (0): 0.1441 mana; limited 0, from
    turn 4's 3.315; Brawl 0, from 3.363 (``slice-timing-leftovers/
    handwork.py``). Timed one land early, from turn 3 (4.653 on Commander,
    4.066 on limited), it read 0.0660 / 0 / 0.7969."""
    card = test_card("The Great Mound")
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN, abs=1e-4)


def test_hall_of_tagsins_token_does_not_pay_for_its_tap():
    """Hall of Tagsin: "{T}: Add {C}. {1}, {T}: Add one mana of any color.
    {4}, {T}: Create a tapped Powerstone token." The Powerstone's mana less
    {4} and the land's {C} is worth less than tapping for {C} on every turn
    of the Commander board: 0 (it read 0.1444)."""
    assert mana_made(test_card("Hall of Tagsin"), COMMANDER) == pytest.approx(
        0.0, abs=1e-4
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.9877),
        (BRAWL, 1.5958),  # repinned: hold's level (slice H)
        (COMMANDER, 2.0092),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_two_drops_lasting_token_is_made_as_it_arrives(board, hand):
    """Dora Milaje Elite ({1}{W}): "When this creature enters, if an opponent
    controls more lands than you, create a tapped Vibranium token." The token
    is made on each copy's arrival turn (the creature row of mana value 2:
    0.2862 on limited's turn 2, 0.0907 on 3, 0.0941 on 4, …), gives a mana
    each turn from the next by a noncreature token's stay, and nothing of the
    card's text takes it back; its condition is the one condition value,
    0.70: 1.9877 mana on limited (2.0817 Brawl, 2.3891 Commander)."""
    card = test_card("Dora Milaje Elite")
    assert not any(link.leaves_with_maker for link in counted_links(card))
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


# ── 2. a token that leaves with its maker lasts as long as its maker ──────────


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.9390),
        (BRAWL, 1.8337),  # repinned: hold's level (slice H)
        (COMMANDER, 1.6193),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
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
    [
        (LIMITED, 2.2941),
        (BRAWL, 1.7879),  # repinned: hold's level (slice H)
        (COMMANDER, 2.3845),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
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
    [
        (LIMITED, 0.5197),
        (BRAWL, 0.4165),  # repinned: hold's level (slice H)
        (COMMANDER, 0.4789),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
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
    [
        (LIMITED, 1.8916),
        (BRAWL, 2.0529),  # repinned: hold's level (slice H)
        (COMMANDER, 4.1423),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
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
        (
            "Koma, World-Eater",
            BRAWL,
            0.6882,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Koma, World-Eater", COMMANDER, 0.9071),  # repinned: hold's level (slice H)
        # 1 x 1.9390 turns out x 0.315 (stated 0.5: 0.9695)
        ("Precinct Captain", LIMITED, 0.6108),
        (
            "Precinct Captain",
            BRAWL,
            0.5776,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Precinct Captain", COMMANDER, 0.5101),  # repinned: hold's level (slice H)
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
    [
        (LIMITED, 2.0403),
        (BRAWL, 1.4267),  # repinned: hold's level (slice H)
        (COMMANDER, 4.2438),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
    ids=_ids,
)
def test_a_token_maker_at_a_step_keeps_its_rate(board, hand):
    """Koma, Cosmos Serpent ({3}{G}{G}{U}{U}): "At the beginning of each
    upkeep, create a 3/3 blue Serpent creature token named Koma's Coil." No
    combat: one token on each player's upkeep each round the seven-drop is
    out, less its own upkeep on the turn it arrives (CR 500.1, 603.2b; the
    owner's G46, ADR-0070's amendment "the token count, slice 6"): 2.0403 on
    limited (3.1722 Brawl, 7.6972 Commander); once a round it read 1.3102,
    1.9289 and 2.1305."""
    assert bodies(test_card("Koma, Cosmos Serpent"), board) == pytest.approx(
        hand, rel=WITHIN
    )
