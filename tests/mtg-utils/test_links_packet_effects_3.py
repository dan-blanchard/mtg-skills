"""Packet effects-3: "when that creature dies this turn" as a condition of the one place
every family asks, a card of your choice buried, another permanent of yours transformed,
an opponent's speed lowered, a land turned over for creatures given up, a haste behind a
card that turns where it stands, a changeling as fit's, a creature kept tapped while the
card is in play, a card put into your graveyard this turn, and your attack with any
creature."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import opened
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils.testkit import test_card

#: The classes of a line somebody reads: priced, learned, counted elsewhere, a zero.
READ = {"A", "W", "N", "G"}


def _figure(name: str, family: str, part: str) -> float:
    fam = next(f for f in fm.FAMILIES if f.name == family)
    got = fm.read_by_face(fam, test_card(name), LIMITED, None)
    return next((g.value for g in got if part in g.part), 0.0)


def _line(name: str, unit: int, keyword: str = "") -> ac.Ability:
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    return next(a for a in lines if a.unit == unit and keyword in (a.keyword or ""))


# the hand figure a tenth either way; each from the pinned rows of figures.md
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # a one-mana spell cast .782, the creature it pumps dies .7
        # its creature dies on .206 of such casts, counted (mends-a), not .7
        ("Turn Inside Out", "mill", "yours", 0.145, 0.18),
        # that, times a small body's 3.2 rounds at about 2.9 points
        (
            "Turn Inside Out",
            "made body",
            "yours",
            1.69,
            2.03,
        ),  # the curve by size, 2026-12-24
        ("Felonious Rage", "body", "yours", 0.145, 0.18),
        # 3 x .782 x .7, delivered .95
        ("Searing Blood", "life", "theirs", 1.40, 1.72),
        # a five-mana spell .674 x .7 x .95
        ("Burn Away", "graveyard", "theirs", 1.2, 2.1),
        # 1.94 own turns out after the turn it came, tapped at its attack rate .42
        ("Cynical Loner", "effect_events", "graveyard", 0.73, 0.90),
        # a five-mana creature enters .730, three cards
        ("Lotuslight Dancers", "effect_events", "graveyard", 1.97, 2.41),
        # once, .837 cast, an Incubator there on about .18 of the turns: counted, where
        # .7 stood until the review of wave 1 (item 2)
        ("Attentive Skywarden", "effect_events", "Transform/other", 0.135, 0.187),
        # a five-mana creature enters .730, the condition value
        ("Spikeshell Harrier", "effect_events", "ChangeSpeed", 0.46, 0.56),
        # four mana: 1.17 own turns out after the turn it came, delivered .95
        ("Spider-Woman, Secret Agent", "taps", "kept down", 1.00, 1.22),
        # a two-mana creature cast .871, a creature of yours goes in the round of turn
        # 3 or 4: 1 - (1 - .045)(1 - .150) and 1 - (1 - .083)(1 - .221), about .24
        ("Night Nurse, Healer of Heroes", "draw", "yours", 0.18, 0.24),
        # a two-mana creature cast .871, turned face up once (HIGH: it is also cast plain)
        ("Dragon's Eye Savants", "effect_events", "RevealHand", 0.78, 0.96),
        # five mana: 1.61 own turns out with its first, the turns on which any creature
        # of yours attacks .57 (data/turn_counts.json, turns 5 to 9)
        ("Razorkin Hordecaller", "body", "yours", 0.81, 1.01),
        # it stands turned over .23 of its lands on turn 8, .55 on turn 10, and attacks
        # on .42 of those turns
        ("Balamb Garden, SeeD Academy", "draw", "over: yours", 0.10, 0.13),
    ],
)
def test_a_figure_is_the_hand_figure(name, family, part, low, high):
    assert low <= _figure(name, family, part) <= high


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        ("Turn Inside Out", 0),
        ("Felonious Rage", 0),
        ("Grim Javelineer", 0),
        ("Burn Away", 0),
        ("Fatal Fissure", 0),
        ("Searing Blood", 0),
        ("Westvale Abbey", 2),
        ("Attentive Skywarden", 0),
        ("Progenitor Exarch", 0),
        ("Lively Dirge", 0),
        ("Cynical Loner", 0),
        ("Lotuslight Dancers", 0),
        ("Buried Alive", 0),
        ("Three Tree Mascot", 1),
        ("Barkform Harvester", 1),
        ("Spikeshell Harrier", 0),
        ("Spider-Woman, Secret Agent", 0),
        ("Night Nurse, Healer of Heroes", 0),
        ("Samwise the Stouthearted", 0),
        ("Razorkin Hordecaller", 0),
        ("Dragon's Eye Savants", 0),
        ("Balamb Garden, SeeD Academy", 1),
    ],
)
def test_the_line_is_read(name, unit):
    mine = _line(name, unit)
    assert mine.cls in READ
    assert not mine.silent


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        # its kill is of theirs, its two cards of a creature of yours: never both
        ("Desperate Measures", 0),
        # five lands exiled for its other line to find: no card in your graveyard
        ("Omenpath Journey", 0),
        # (Koh, the Face Stealer's choice is its last line's now, a learned one: p3-worth;
        # Trial of Agony is read: test_links_p3_effects)
        # a card of the hand it shows is taken, or a creature: never a hand seen alone
        ("Cloak and Dagger, Entwined", 0),
        # what would enter this turn, replaced: no untap of a creature it tapped
        ("Hallowed Moonlight", 0),
        # every creature card put there this turn: more than one, uncounted
        ("Garna, the Bloodflame", 0),
    ],
)
# invariant: a near miss stays open
def test_a_near_miss_stays_open(name, unit):
    mine = _line(name, unit)
    assert mine.cls not in READ or mine.silent


# invariant: a trigger that waits for ANY creature to die is no such condition
def test_only_the_named_creatures_death_is_a_condition():
    swept = card_leave_links(test_card("Massacre Girl"), None)
    assert any(link.refires for link in swept)
    assert not any(link.conditional for link in swept)
    assert not opened.open_lines(test_card("Turn Inside Out"))


def test_the_lands_back_arrives_when_you_have_five_creatures():
    # turned .056 of the lands of turn 3 by turn 7, .09 by turn 8: at most a tenth of a
    # flier that size, and a few rounds of it
    got = an.presence(test_card("Westvale Abbey"), LIMITED)
    assert 1.05 <= got.value <= 1.70  # the curve by size, 2026-12-24
    assert got.status == "quick pass"


def test_haste_behind_a_card_that_turns_where_it_stands_is_worth_nothing():
    assert _line("Harried Artisan", -1, "Haste").cls in READ
    assert _line("Westvale Abbey", -1, "Haste").cls in READ
    # a Siege's back is cast anew: its haste is the attack of the turn it comes
    # (families._back_attack; its figure in test_links_p3_effects)
    assert _line("Invasion of Zendikar", -1, "Haste").cls in READ


# invariant: "whenever you attack" is your attack with any creature; a creature's own
# attack, and an attack that asks a number or a kind, keep their own rates
@pytest.mark.parametrize(
    ("name", "event"),
    [("Razorkin Hordecaller", "attacked"), ("Anim Pakal, Thousandth Moon", "")],
)
def test_only_your_attack_with_any_creature_reads_your_turns(name, event):
    (link,) = card_body_links(test_card(name))
    assert link.later_event == event


def test_a_land_that_turns_over_for_mana_asks_one_less_for_what_you_have():
    how = bf.way(test_card("Balamb Garden, SeeD Academy"))
    # seven mana, its own {T} one more, a cut for each other Town read at one
    assert (how.kind, how.mana, how.material) == (bf.PAID, 7, None)


def test_their_speed_down_is_theirs():
    got = learned_lines(test_card("Spikeshell Harrier"), LIMITED)
    assert [line.kind for line in got] == ["ChangeSpeed/theirs"]
    yours = learned_lines(test_card("Nesting Bot"), LIMITED)
    assert "ChangeSpeed/theirs" not in {line.kind for line in yours}
