"""Either/or outcomes S2: each arm its own link (ADR-0070's amendment
"either/or outcomes: each arm its own link, and a random mode"), on real cards
(ADR-0056) through the public entries on the real boards.

An "instead" is a replacement: the event it replaces never happens (CR
614.1a, 614.6), so the arm its condition gives and the rest are links of
their own, each with its number and condition. The removal and mana numbers
still take the better link of an ability (``impact.sum_by_ability``), so a
card whose upgrade read at the one condition value (``Board.conditional``,
0.70) beats its plain arm moves up to it; the weighing of the two arms is a
later slice's. Each expected value is worked from the card's text: the plain
arm's reading (the number before S2), the upgrade arm's own reading with no
condition, and the condition value; the range around it is narrower than the
move."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import mana_made
from mtg_utils.testkit import test_card

_BOARDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


def _arms(link) -> list[tuple[str, str]]:
    return [(b.kind, b.arm) for b in link.branch]


# ── the mana links: one search a arm, and the put that decides it ─────────────


def test_a_kicked_search_instead_is_a_link_of_its_own():
    """Grow from the Ashes: "Search your library for a basic land card, put it
    onto the battlefield, then shuffle. If this spell was kicked, instead
    search your library for two basic land cards, put them onto the
    battlefield, then shuffle." Two searches, one an arm, each its own count;
    the kicked one under the kicker's condition."""
    links = card_mana_links(test_card("Grow from the Ashes"))
    got = [(link.amount, link.conditional, _arms(link)) for link in links]
    assert got == [
        (1, False, [("instead", "rest")]),
        (2, True, [("instead", "taken")]),
    ]


def test_a_search_takes_the_arm_of_the_put_that_lands_it():
    """Embermouth Sentinel: "When this creature enters, you may search your
    library for a basic land card, reveal it, then shuffle and put that card
    on top. If you control a Dragon, put that card onto the battlefield
    tapped instead." The land arrives only by the "instead" put: the search's
    link sits in that arm, under its condition."""
    (link,) = card_mana_links(test_card("Embermouth Sentinel"))
    assert (link.amount, link.tapped, link.conditional) == (1, True, True)
    assert _arms(link) == [("instead", "taken")]


def test_a_condition_on_the_found_card_is_not_taken():
    """Archdruid's Charm's first mode: "Search your library for a creature or
    land card and reveal it. Put it onto the battlefield tapped if it's a
    land card. Otherwise, put it into your hand." The searcher picks the
    card (CR 701.23a), a free choice read as the outcome best for the thing
    counted, so "if it's a land card" is no condition: the link takes the
    arm of the put onto the battlefield but not its condition, and the
    number keeps its reading of the search alone (3.851 on Commander, as
    before S2; read as a condition, 2.695)."""
    (link,) = card_mana_links(test_card("Archdruid's Charm"))
    assert _arms(link) == [("otherwise", "taken")]
    assert link.conditional is False
    assert mana_made(test_card("Archdruid's Charm"), COMMANDER) == pytest.approx(
        3.063,
        abs=0.002,  # repinned: hold's level (slice H)
    )


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # one basic land untapped on the cast reads 4.707 on Commander (the
        # number before S2); kicked, two lands, at the condition value:
        # 0.70 x 2 x 4.707 = 6.590; since either/or outcomes' S8 the arms are (before the hold's level; repinned after slice H)
        # weighed (R13), the one land at the rest: + 0.30 x 4.707 = 8.002 (before the hold's level; repinned after slice H)
        ("Grow from the Ashes", 6.366),  # repinned: hold's level (slice H)
        # the same two arms ("Kicker—Sacrifice a creature ... instead search
        # your library for up to two basic land cards"): 6.590 + 1.412
        ("Primal Growth", 6.366),  # repinned: hold's level (slice H)
        # one basic land tapped reads 3.851; threshold, up to three tapped:
        # 0.70 x 3 x 3.851 = 8.087, and the one land at the rest, 1.155: 9.242 (before the hold's level; repinned after slice H)
        ("Far Wanderings", 3.6472),  # by hand: one land 2.697, or three on a turn with
        # seven cards in the graveyard (.176 of its casts): 2.697 x (1 + 2 x .176)
        # one land tapped on its enters, 5.373 when it always arrived; it
        # arrives only if you control a Dragon: 0.70 x 5.373 = 3.761 (before the hold's level; repinned after slice H)
        ("Embermouth Sentinel", 0.114),  # by hand: another creature, a Dragon, .003
        # of the average deck's turn 2 and .057 of its turn 6
        # "You may put that card onto the battlefield tapped if you control a
        # land named Wastes. Otherwise, put that card into your hand": one
        # land tapped, 4.151 always, 0.70 x 4.151 = 2.906 (before the hold's level; repinned after slice H)
        ("Ruin in Their Wake", 2.293),  # repinned: hold's level (slice H)
        # "If an opponent controls more lands than you, put it onto the
        # battlefield tapped. Otherwise, put it into your hand": 4.298
        # always, 0.70 x 4.298 = 3.009 (before the hold's level; repinned after slice H)
        ("Stoic Farmer", 0.723),  # by hand: before its land drop from turn 5 on
    ],
)
def test_a_search_arm_reads_on_commander(name, expected):
    assert mana_made(test_card(name), COMMANDER) == pytest.approx(expected, abs=0.002)


# ── the removal links: a restated "it" in another arm ────────────────────────


@pytest.mark.parametrize(
    ("name", "board", "side", "expected"),
    [
        # "Target creature gets -1/-1 until end of turn. Morbid — That
        # creature gets -13/-13 until end of turn instead if a creature died
        # this turn": the -1/-1 reads 0.496 a cast, the -13/-13 alone 0.782,
        # at the condition 0.70 x 0.782 = 0.547; since either/or outcomes' S8 (before the hold's level; repinned after slice H)
        # the arms are weighed (R13), the -1/-1 at the rest: + 0.30 x 0.496 =
        # 0.696
        (
            "Tragic Slip",
            "commander",
            "theirs",
            0.5425,  # reads-cond-2
        ),  # repinned: hold's level (slice H)
        # "deals 1 damage to target creature. If that creature is white or
        # blue, ... deals 4 damage to it instead": 1 damage 0.503, 4 damage
        # alone 0.768, 0.70 x 0.768 = 0.537, + 0.30 x 0.503 = 0.688 (before the hold's level; repinned after slice H)
        (
            "Lightning Dart",
            "commander",
            "theirs",
            0.543,
        ),  # repinned: hold's level (slice H)
        # "-4/-1 ... If that creature is white, it gets -4/-4 ... instead":
        # -4/-1 0.496, -4/-4 alone 0.758, 0.70 x 0.758 = 0.530, + 0.30 x (before the hold's level; repinned after slice H)
        # 0.496 = 0.679 (before the hold's level; repinned after slice H)
        # At a colour's share, .22, not the value (wave1-mends): the two alone are .419
        # and .640 at the hold's level: .78 x .419 + .22 x .640 = .4676.
        (
            "Ray of Enfeeblement",
            "commander",
            "theirs",
            0.5122,
        ),  # repinned: hold's level (slice H)
        # "target creature an opponent controls gets -1/-1 ... If a creature
        # died this turn, that creature gets -13/-13 ... instead": 0.498,
        # 0.786 alone, 0.70 x 0.786 = 0.550, + 0.30 x 0.498 = 0.700 (before the hold's level; repinned after slice H)
        (
            "Tragic Banshee",
            "commander",
            "theirs",
            0.4484,  # reads-cond-2
        ),  # repinned: hold's level (slice H)
        # its dies trigger: -1/-1 0.344 on limited, -4/-4 alone 0.734 ("if you
        # control a creature named Bogbrew Witch"), 0.70 x 0.734 = 0.514, +
        # 0.30 x 0.344 = 0.617
        (
            "Festering Newt",
            "limited",
            "theirs",
            0.3777,
        ),  # as often as it leaves, .33 x 1.145: a one-drop with a death trigger
        # on your own creatures: -2/-2 0.594, -13/-13 at night alone 0.862,
        # 0.70 x 0.862 = 0.604, + 0.30 x 0.594 = 0.782 (before the hold's level; repinned after slice H)
        (
            "Olivia's Midnight Ambush",
            "commander",
            "yours",
            0.617,
        ),  # repinned: hold's level (slice H)
        # -2/-2 0.588, -10/-10 alone (void) 0.850, 0.70 x 0.850 = 0.595, + (before the hold's level; repinned after slice H)
        # 0.30 x 0.588 = 0.772 (before the hold's level; repinned after slice H)
        (
            "Tragic Trajectory",
            "commander",
            "yours",
            0.608,  # reads-cond-2
        ),  # repinned: hold's level (slice H)
    ],
)
def test_an_upgrade_instead_weighs_its_arms(name, board, side, expected):
    got = impact(test_card(name), _BOARDS[board], side)[0]
    assert got == pytest.approx(expected, abs=0.002)


def test_a_repeating_upgrade_reads_its_ceiling():
    """Raka Sanctuary: "At the beginning of your upkeep, if you control a
    white or blue permanent, this enchantment deals 1 damage to target
    creature. If you control a white permanent and a blue permanent, this
    enchantment deals 3 damage instead." Both arms hold a condition, so each
    reads the smaller of once and its repeating reading (the count-once
    ceiling): once, 0.272 for 1 damage and 0.394 for 3 on Commander. The
    owner's ruling G57 (the plain part in full, the ceiling on what the
    upgrade adds): 0.272 + min(0.394 - 0.272 once, its repeating extra 0.400)
    = 0.394, the better link's reading. It enters the removal row on the
    two-player boards (0.269 on limited, 0.193 on Brawl, each its 3 damage)."""
    card = test_card("Raka Sanctuary")
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(
        0.3257, abs=0.002
    )  # repinned: hold's level (slice H)
    assert impact(card, LIMITED, "theirs")[0] == pytest.approx(0.269, abs=0.002)
    assert impact(card, BRAWL, "theirs")[0] == pytest.approx(
        0.1532,
        abs=0.002,  # repinned: hold's level (slice H)
    )  # repinned: Brawl length 8.225 (slice L)


# ── an "instead" that replaces the head of its own else_ability ───────────────


def test_the_instruction_before_an_instead_of_another_kind_is_in_no_arm():
    """Entish Restoration: "Sacrifice a land. Search your library for up to
    two basic land cards, put them onto the battlefield tapped, then shuffle.
    If you control a creature with power 4 or greater, instead search your
    library for up to three basic land cards ..." The "instead" replaces the
    search, not the sacrifice (CR 614.1a, 614.6): the land is sacrificed in
    either arm, and the two searches are the arms."""
    card = test_card("Entish Restoration")
    (sacrifice,) = [
        link for link in card_leave_links(card) if link.route == "sacrifice"
    ]
    assert sacrifice.branch == ()
    searches = sorted((link.amount, _arms(link)) for link in card_mana_links(card))
    assert searches == [(2, [("instead", "rest")]), (3, [("instead", "taken")])]


# ── S3: a mode chosen at random ───────────────────────────────────────────────


def test_a_random_mode_reads_its_share_and_the_modes_add():
    """Umaro, Raging Yeti: "At the beginning of combat on your turn, choose
    one at random — ... • Umaro deals 5 damage to any target." The damage is
    one of three modes: each use a third of the time (the record's ``random``
    outcome, share 1/3, read by ``outcomes.arm_chance``), and no other mode
    removes a creature, so the modes added are the damage mode alone: 0.735
    of the opponents' creatures on Commander, as before S3 divided by three."""
    card = test_card("Umaro, Raging Yeti")
    assert impact(card, COMMANDER, "theirs")[0] == pytest.approx(
        0.4634, abs=0.002
    )  # repinned: hold's level (slice H)


def test_a_link_that_reads_its_share_is_added_at_it():
    """``outcomes.combine``'s ``reads_its_share``: a removal link's worth
    already carries its mode's share (``impact._chance``), so the arms of a
    mode chosen at random are added as they are, never weighed twice; card
    draw's links (the hook off) take their share there. Machinery only: two
    modes of three, worth 0.2 and 0.1 a use already at a third each."""
    from mtg_utils._analysis.links.outcomes import Branch, combine

    group = ("Fictional Card", "ability", 0, ("effect",))

    class _Link:
        def __init__(self, arm: str) -> None:
            self.branch = (Branch(group, "random", arm, 3, 1 / 3, own=False),)

    items = [(0.2, _Link("0")), (0.1, _Link("1"))]
    added = combine(items, value=0.7, together=max, reads_its_share=lambda _l: True)
    assert added == pytest.approx(0.3)
    weighed = combine(items, value=0.7, together=max)
    assert weighed == pytest.approx(0.1)
