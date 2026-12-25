"""A move a player must make of their own permanent is an edict, whatever the
verb (ADR-0070's amendment "a move a player must make of their own permanent
is an edict, whatever the verb", 2026-12-05): real cards through the public
entry on the real boards, each value worked by hand from the card's text and
the board's inputs (``~/mtg/tuner-work/cause-graph/impact/edict-moves/``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils.testkit import test_card

#: The boards without a card's own counts: worked by hand from its kind's.
BOARDS = (impact.LIMITED, impact.BRAWL, impact.COMMANDER)


#: Item 2, the side. A creature an opponent must move is that opponent's:
#: "Each opponent exiles a creature with the greatest power among creatures
#: that player controls." (Olórin's Searing Light; its ruling: "If a player
#: controls two or more creatures tied for the greatest power among creatures
#: they control, that player chooses one of them to exile."), and "Target
#: opponent exiles a creature they control ..." (Strategic Betrayal; Blot Out
#: and End of the Hunt "a creature or planeswalker they control with the
#: greatest mana value ..."; Debt to the Kami's and Doomfall's first mode;
#: Azula, Cunning Usurper's enters trigger, "a nontoken creature they
#: control"). By the text no creature of yours leaves: "yours" reads 0 (each
#: read either side before: Commander 0.6388, 0.8650, 0.6554, 0.6569, 0.8631,
#: 0.8631, 0.7610). "Theirs" is unchanged on limited / Brawl / Commander (the
#: value main read). Olórin's "yours" is 0 by the same read; its "theirs" is
#: item 3's (below).
@pytest.mark.parametrize(
    ("name", "theirs"),
    [
        (
            "Strategic Betrayal",
            (0.7220, 0.5492, 0.6245),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Blot Out",
            (0.7247, 0.5465, 0.6282),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "End of the Hunt",
            (0.7220, 0.5492, 0.6245),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Debt to the Kami",
            (0.7247, 0.5465, 0.6282),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Doomfall",
            (0.7247, 0.5465, 0.6282),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Azula, Cunning Usurper",
            (
                0.6577,
                0.4523,
                0.533,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_a_creature_an_opponent_must_move_is_theirs(name, theirs):
    """Item 2: the move's link is the opponents' (``whose`` ``theirs``), so
    "yours" reads nothing and "theirs" what it read."""
    card = test_card(name)
    moves = [
        link
        for link in card_leave_links(card)
        if link.route == "move" and link.creature and link.to == "exile"
    ]
    assert moves
    assert {link.whose for link in moves} == {"theirs"}, name
    for board, them in zip(BOARDS, theirs, strict=True):
        assert impact.impact(card, board, "yours")[0] == 0.0, (name, board.name)
        assert impact.impact(card, board, "theirs")[0] == pytest.approx(
            them, abs=5e-4
        ), (name, board.name)


def test_your_own_target_creature_stays_either():
    """Early Winter's creature mode is "Exile target creature.": you pick the
    target, which can be yours, so the link reads either side; its other
    mode ("Target opponent exiles an enchantment they control.") names no
    creature."""
    card = test_card("Early Winter")
    (link,) = [
        link for link in card_leave_links(card) if link.creature and link.to == "exile"
    ]
    assert link.whose == "either"
    assert impact.impact(card, impact.COMMANDER, "yours")[0] > 0.5


#: Item 3, every player named is counted. A move each player of an opponent or
#: every-player scope makes of a permanent they pick reads one of each such
#: player's, as the sacrifice form of the same sentence does (CR 101.4: "If
#: multiple players would make choices and/or take actions at the same time,
#: the active player (...) makes any choices required, then the next player in
#: turn order (...)"). Hand values (``impact/edict-moves/hand3.py`` →
#: ``hand3.txt``) on limited / Brawl / Commander, "theirs" and "yours":
#: a timed spell is held until one opponent has a creature, who gives one up
#: (1), each other opponent one at the pooled share 1 - their_spread[0][0]
#: (Commander 1 - 0.4113 = 0.5887: 1 + 2 x 0.5887 = 2.1776 a cast), times the
#: share of seen copies cast (``data/arrival.json``'s removal row summed:
#: Olórin's Searing Light, {2}{R}{W}, 0.7478 / 0.7626 / 0.8413, so Commander
#: 0.8413 x 2.1776 = 1.8319 (before the hold's level; repinned after slice H)); your own creature, where every player moves one,
#: at your pooled share 1 - your_spread[0][0] (not aimed: Curfew, {U}, 0.8558 x
#: 0.7239 = 0.6194 (before the hold's level; repinned after slice H) on Commander). Olórin's "greatest power among creatures
#: that player controls" names one creature of each opponent whenever they
#: have one, so no share of them (its ruling: "If a player controls two or more
#: creatures tied for the greatest power among creatures they control, that
#: player chooses one of them to exile."). Dispersal's "a nonland permanent"
#: is the victim's pick, at ``victim_creature`` 0.25 (Commander 0.7550 x 0.25
#: x 2.1776 = 0.4110 (before the hold's level; repinned after slice H)). Sothera, the Supervoid ("Whenever a creature you control
#: dies, each opponent chooses a creature they control and exiles it.") and
#: Words of Wind ("each player returns a permanent they control ...") repeat:
#: on each turn t each opponent gives one up at 1 - their_spread[t][0] (Words
#: of Wind at the victim's 0.25), over the code's own uses by turn, which the
#: item does not change. Before (Commander theirs): Olórin 0.7697, Curfew
#: 0.7830, Zndrsplt's Judgment 0.7656, Dispersal 0.1888, Sothera 1.5846, Words
#: of Wind 0.3310.
#: "theirs" for a return to hand counted whole (before the share away).
WHOLE_THEIRS = {
    "Curfew": (0.7905, 0.6327, 1.5743),
    "Zndrsplt's Judgment": (0.7465, 0.4653, 1.2338),
    # at Dispersal's own five mana (CR 709.3a), not at both halves' seven: cast .674
    # for .526 of the copies seen, .452 for .455, .553 for .645
    "Discovery // Dispersal": (0.1866, 0.1163, 0.3084),
}


@pytest.mark.parametrize(
    ("name", "theirs", "yours"),
    [
        (
            "Olórin's Searing Light",
            (0.7478, 0.518, 1.3393),  # repinned: hold's level (slice H)
            (0.0, 0.0, 0.0),
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Curfew",
            # a return to hand: the share away (.51, .50, .51); was
            # 0.7905, 0.6327, 1.5743
            (0.4033, 0.3148, 0.8064),
            (0.6441, 0.3786, 0.5233),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Zndrsplt's Judgment",
            # a return to hand: the share away (.54, .53, .53); was
            # 0.7465, 0.4653, 1.2338
            (0.4042, 0.2443, 0.6561),
            (0.6082, 0.2784, 0.410),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Discovery // Dispersal",
            # a return to hand: the share away (.56, .54, .54); was
            # 0.1866, 0.1163, 0.3084
            (0.1010, 0.0611, 0.1640),
            (0.0, 0.0, 0.0),
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Sothera, the Supervoid",
            (0.8469, 0.2517, 2.995),  # repinned: hold's level (slice H)
            (0.0, 0.0, 0.0),
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_every_player_a_move_names_gives_one_up(name, theirs, yours):
    """Item 3 on limited / Brawl / Commander: "theirs" and "yours" by hand,
    and the "any" side their sum (the owner's ruling G59: each share on its
    own, added; ``impact._each_side`` already adds a link every player makes)."""
    card = test_card(name)
    for board, them, mine in zip(BOARDS, theirs, yours, strict=True):
        got_t = impact.impact(card, board, "theirs")[0]
        got_y = impact.impact(card, board, "yours")[0]
        assert got_t == pytest.approx(them, abs=2e-3), (name, board.name)
        assert got_y == pytest.approx(mine, abs=2e-3), (name, board.name)
        # the "any" side counts a returned creature whole, as every reader of the
        # event does: theirs as before the share away, plus yours
        whole = WHOLE_THEIRS.get(name)
        any_side = got_t if whole is None else whole[BOARDS.index(board)]
        assert impact.impact(card, board, "any")[0] == pytest.approx(
            any_side + got_y, abs=2e-3
        )


def test_a_repeated_move_by_each_player_counts_each_opponent():
    """Words of Wind ("{1}: The next time you would draw a card this turn,
    each player returns a permanent they control to its owner's hand
    instead."): each opponent's share at the victim's pick, Commander
    0.3310 → 0.8134 (before the hold's level; repinned after slice H) (``hand3.txt``); one opponent's boards unchanged (0.2113
    limited, 0.1806 Brawl); "yours" as before (1.2256 (before the hold's level; repinned after slice H) on Commander, your
    pick a creature by the owner's ruling G58)."""
    card = test_card("Words of Wind")
    for board, them in zip(
        BOARDS,
        # a return to hand: the share away (.51, .49, .50); was
        # 0.2113, 0.131, 0.6716
        (0.1069, 0.0637, 0.3354),
        strict=True,
    ):
        assert impact.impact(card, board, "theirs")[0] == pytest.approx(them, abs=2e-3)
    assert impact.impact(card, impact.COMMANDER, "yours")[0] == pytest.approx(
        1.012,
        abs=2e-3,  # repinned: hold's level (slice H)
    )


def test_each_opponents_move_is_a_wipe_only_with_more_opponents():
    """Olórin's Searing Light takes 2.18 creatures a cast on Commander, past
    its wipe line (2), as Liliana's Triumph's "Each opponent sacrifices a
    creature of their choice." does; one creature of one opponent is removal
    and no wipe on a two-player board (the owner's decision of 2026-11-30)."""
    from mtg_utils._analysis.links.labels import sweeps_for_a_row

    for name in ("Olórin's Searing Light", "Liliana's Triumph"):
        card = test_card(name)
        assert sweeps_for_a_row(card, impact.COMMANDER), name
        assert not sweeps_for_a_row(card, impact.BRAWL), name
        assert not sweeps_for_a_row(card, impact.BOARDS["limited"]), name


def test_you_picking_each_players_permanent_is_no_edict():
    """Unexplained Absence: "For each player, exile up to one target nonland
    permanent that player controls." You pick the targets: one take, as
    before (Commander theirs 0.7697)."""
    card = test_card("Unexplained Absence")
    (link,) = [lk for lk in card_leave_links(card) if lk.creature]
    assert not link.each_player
    assert impact.impact(card, impact.COMMANDER, "theirs")[0] == pytest.approx(
        0.5628,
        abs=5e-4,  # repinned: hold's level (slice H)
    )


#: Item 4, a card is not its own victim where its filter excludes it. On your
#: upkeep the card is one of your creatures out; "that player sacrifices a
#: monocolored creature of their choice" (Defiler of Souls, {3}{B}{B}{R}: two
#: colours, CR 105.2a "A monocolored object is exactly one of the five
#: colors.") and "a non-Elf creature" (Ruthless Winnower, an Elf Rogue) can't
#: take the card itself: each of your upkeeps takes one where one of your OTHER
#: creatures (count - 1 of the spread given one or more) is one the filter
#: names (Board.names: monocolored 0.7140, non-Elf 0.9500). Hand values
#: (``impact/edict-moves/hand4.py`` → ``hand4.txt``; Brawl and Commander the
#: review's model, ``review-table-any-side/hand_b.py``, limited on the
#: number's own uses by turn), "yours" and "any" on limited / Brawl /
#: Commander. Before: Defiler 0.7201 / 1.4193 / 1.3997 and 1.7381 / 2.6563 /
#: 6.3420; Winnower 0.9235 / 1.6526 / 1.5514 and 2.3187 / 3.2156 / 7.3194.
@pytest.mark.parametrize(
    ("name", "yours", "any_"),
    [
        (
            "Defiler of Souls",
            (
                0.5606,
                0.4264,
                0.6507,
            ),  # repinned: hold's level (slice H)  # from the code
            (
                1.5998,
                1.0994,
                3.7656,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Ruthless Winnower",
            (
                0.7865,
                0.6156,
                0.8217,
            ),  # repinned: hold's level (slice H)  # from the code
            (
                2.2102,
                1.5528,
                4.729,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_a_card_its_filter_leaves_out_is_not_its_own_victim(name, yours, any_):
    card = test_card(name)
    for board, mine, both in zip(BOARDS, yours, any_, strict=True):
        assert impact.impact(card, board, "yours")[0] == pytest.approx(
            mine, abs=2e-3
        ), (name, board.name)
        assert impact.impact(card, board, "any")[0] == pytest.approx(both, abs=2e-3), (
            name,
            board.name,
        )


def test_a_card_its_filter_names_is_its_own_victim():
    """Woebringer Demon's "that player sacrifices a creature of their
    choice" names the Demon itself: on your upkeep you always have a creature
    to give up, as before (Commander "yours" 1.7197, the any side's hand value
    2.2259)."""
    card = test_card("Woebringer Demon")
    assert impact.impact(card, impact.COMMANDER, "yours")[0] == pytest.approx(
        1.1650,
        abs=2e-3,  # repinned: hold's level (slice H)
    )
    assert impact.impact(card, impact.COMMANDER, "any")[0] == pytest.approx(
        1.5080,
        abs=2e-3,  # repinned: hold's level (slice H)
    )


def test_a_colourless_card_is_no_coloured_victim():
    """Ugin's Construct ("When this creature enters, sacrifice a permanent
    that's one or more colors."), a colourless artifact creature: it is not
    the permanent it sacrifices; by hand (``hand4b.txt``) a coloured creature
    of yours among the others out, Commander 0.5607 (0.8831 before)."""
    card = test_card("Ugin's Construct")
    assert impact.impact(card, impact.COMMANDER, "yours")[0] == pytest.approx(
        0.3980,
        abs=2e-3,  # repinned: hold's level (slice H)
    )


def test_a_card_making_its_own_victims_keeps_todays_reading():
    """Puppet Conjurer ("{U}, {T}: Create a 0/1 blue Homunculus artifact
    creature token." / "At the beginning of your upkeep, sacrifice a
    Homunculus.") is no Homunculus, but the creatures its filter names are
    its own tokens, which the read of your creatures out does not count: it
    keeps today's reading (Commander "yours" 1.9255)."""
    card = test_card("Puppet Conjurer")
    assert impact.impact(card, impact.COMMANDER, "yours")[0] == pytest.approx(
        1.6193,
        abs=2e-3,  # repinned: hold's level (slice H)
    )
