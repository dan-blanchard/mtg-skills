"""Slice mend-next-93: what two reviews sent back (ADR-0070's amendment of the same
name). Each range stands round a figure worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import errs
from mtg_utils._analysis.links.arrivals_impact import A_LAND_LEFT_OUT, FOUND_EVERY_TIME
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.families import CARDS, KEPT_DOWN, TAPPED, Figure
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import LearnedLine, learned_lines
from mtg_utils._analysis.value_readout import CardReadout, card_readout

COUNTED = BOARDS["limited"]


def _learned(name: str, kind: str) -> list[LearnedLine]:
    lines = learned_lines(testkit.test_card(name), COUNTED)
    return [one for one in lines if one.kind == kind]


def _readout(name: str) -> CardReadout:
    return card_readout(testkit.test_card(name), COUNTED)


def _figures(name: str, part: str) -> list[Figure]:
    read = _readout(name).families
    return [one for fam in read for one in fam.figures if one.part == part]


@pytest.mark.parametrize("name", ["Fancy Footwork", "Join Forces"])
def test_a_trick_on_two_targets_says_it_is_read_as_cast_on_an_attack(name):
    # .67 and .75 casts x the 1.43 creatures an attack taps: .96 and 1.07, where two
    # targets tapped as often as any of yours would be .57 and .63
    (untapped,) = _learned(name, "Untap")
    assert 0.85 <= untapped.amount <= 1.20
    assert untapped.word == ei.AN_ATTACKS_TARGETS
    (shown,) = _figures(name, "Untap: yours")
    assert "HIGH" in " ".join(shown.words)
    assert ei.AN_ATTACKS_TARGETS in shown.words


def test_a_tap_and_the_untap_steps_it_skips_are_of_two_units():
    # "Tap target creature and put three stun counters on it": .88 and 3 x .88
    taps = {one.unit: one.amount for one in _learned("Impede Momentum", "taps")}
    assert set(taps) == {TAPPED, KEPT_DOWN}
    assert 0.8 <= taps[TAPPED] <= 0.95
    assert 2.4 <= taps[KEPT_DOWN] <= 2.9


def test_a_line_with_no_family_of_its_own_is_counted_in_its_measure():
    (flash,) = _learned("Super Suit", "flash")
    assert flash.unit == flash.measure


def test_tap_or_untap_inside_one_casting_is_one_of_two():
    """Granite Witness, turned face up: "you may tap or untap target creature". One of
    the two, .52 a copy by its log, in the casting that had it face down."""
    (tapped,) = _learned("Granite Witness", "taps")
    (untapped,) = _learned("Granite Witness", "Untap")
    assert 0.45 <= tapped.amount <= 0.6
    assert 0.45 <= untapped.amount <= 0.6
    assert tapped.option
    assert untapped.option
    assert tapped.option.choice == untapped.option.choice
    assert tapped.option.option != untapped.option.option
    # ... and both in the same casting of the card
    assert tapped.within
    assert tapped.within == untapped.within
    assert tapped.within.choice != tapped.option.choice


def test_a_choice_inside_no_other_stands_in_none():
    (tapped, _down) = _learned("Sewer-veillance Cam", "taps")
    assert tapped.option is not None
    assert tapped.within is None


@pytest.mark.parametrize(
    ("name", "kind", "word"),
    [
        ("Nobody", "own-return", ei.PICKED),
        ("Shore Up", "Untap", ei.TRICKS_TARGET),
        ("Render Inert", "RemoveCounter/theirs", ei.COUNTER_THERE),
    ],
)
def test_a_learned_line_says_the_share_its_amount_takes(name, kind, word):
    (one,) = _learned(name, kind)
    assert one.word == word


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .285 at one card x the average creature's power and the +3 handed with it: 1.5
        ("Hunter's Prowess", 1.2, 1.8),
        # .32 at one card x that creature's power, 2.2 to 2.8: .71 to .90
        ("Subterfuge", 0.6, 0.95),
        # .40 uses by its log x .38 hits x its toughness, 2.5 to 3: .38 to .46
        ("The Pride of Hull Clade", 0.32, 0.50),
    ],
)
def test_a_handed_triggers_draw_counts_what_its_creature_is(name, low, high):
    (drawn,) = [one for one in _figures(name, "yours") if one.unit == CARDS]
    assert low <= drawn.value <= high


# invariant: a count the board has no figure for is left out, and says so
def test_a_handed_count_no_file_holds_stays_unsized():
    # "draw a card for each kind of counter on it"
    left = [one for one in _readout("Blitzball Stadium").not_read if "none" in one.why]
    (why,) = [one.why for one in left]
    assert why.endswith(
        "unsized: a number of cards that can be none, which no file holds"
    )


def test_a_removal_handed_for_one_turn_waits_for_its_hit():
    """Dreadmaw's Ire: "destroy target artifact that player controls" whenever its
    creature deals combat damage to a player that turn. Cast where the hit is coming:
    its own log has the trigger, its target there, after 17,904 of 32,115 casts (.557),
    so .793 casts a copy x .557 = .44; at the .91 artifacts that went with each, .40."""
    taken = [
        one.value
        for part in ("theirs: artifact", "theirs: artifact creature")
        for one in _figures("Dreadmaw's Ire", part)
    ]
    assert 0.40 <= sum(taken) <= 0.47
    # the creature you did pick is in that count: the word of any creature's hit goes
    card = testkit.test_card("Dreadmaw's Ire")
    (link,) = card_leave_links(card)
    said = {name: errs.of_link(link, card, board) for name, board in BOARDS.items()}
    lows = {name for name, rows in said.items() if errs.A_HIT_YOU_PICK in rows}
    assert lows == {"brawl", "commander"}


# invariant: a trigger handed to a token for good is no one turn's
@pytest.mark.parametrize("name", ["Make Mischief", "Devils' Playground"])
def test_a_removal_handed_for_good_waits_for_no_one_turn(name):
    """ "When this token dies, it deals 1 damage to any target", handed to the Devils
    made with it: for as long as they stand, so it comes at their death whenever that
    is, and is not held to a death on the turn of the cast."""
    handed = [
        one
        for one in card_leave_links(testkit.test_card(name))
        if one.delivery == "granted:triggered" and one.creature
    ]
    assert [(one.verb, one.own_death) for one in handed] == [("DealDamage", True)]
    assert {one.lent_waits for one in handed} == {""}


def test_a_death_its_card_cannot_answer_is_said_to_read_high():
    """Fall of Gil-galad's third chapter: .75 was counted on instants cast as a creature
    was about to die."""
    (drawn,) = [
        one for one in _figures("Fall of Gil-galad", "yours") if one.unit == CARDS
    ]
    assert errs.said((errs.A_DEATH_NOT_ANSWERED,))[0] in drawn.words
    # an instant is what was counted
    (answered,) = _figures("Rabid Attack", "yours")
    assert not any(errs.A_DEATH_NOT_ANSWERED.why in word for word in answered.words)


@pytest.mark.parametrize(
    "name",
    [
        # the face it turns into pays {T}
        "Invasion of Mercadia // Kyren Flamewright",
        "Invasion of Zendikar // Awakened Skyclave",
        "Extricator of Sin // Extricator of Flesh",
        "The Legend of Kyoshi // Avatar Kyoshi",
        # it becomes a creature for good, and pays {T} for its mana
        "Soulstone Sanctuary",
        "Great Hall of the Biblioplex",
        "Haunted Screen",
    ],
)
def test_a_body_it_turns_into_says_its_taps_are_not_taken_off(name):
    (body,) = [
        one
        for read in _readout(name).families
        if read.family == "creature body"
        for one in read.figures
        if one.part == "yours"
    ]
    assert errs.said((errs.ITS_TAPS,))[0] in body.words


# invariant: awake for the turn alone, its tap for mana is that turn's other use
def test_a_land_awake_for_one_turn_says_no_such_thing():
    assert errs.of_its_taps(testkit.test_card("Restless Ridgeline")) == ()


def test_a_look_at_a_counted_number_of_cards_may_find_none():
    """Anzrag's Rampage: a creature card among the top X, X the artifacts that died."""
    (put,) = _figures("Anzrag's Rampage", "yours creature")
    assert FOUND_EVERY_TIME in put.words
    # four milled, whatever died
    (milled,) = [
        one for one in _figures("Random Encounter", "yours creature") if one.value
    ]
    assert FOUND_EVERY_TIME not in milled.words


def test_one_card_found_among_several_leaves_no_land_out():
    # "put a creature, enchantment, or land card from among the milled cards"
    (put,) = _figures("Bramble Familiar // Fetch Quest", "yours creature")
    assert A_LAND_LEFT_OUT not in put.words
    # "a creature card and/or a land card from your hand": one of each
    words = {
        word
        for read in _readout("Michelangelo, Improviser").families
        for one in read.figures
        for word in one.words
    }
    assert A_LAND_LEFT_OUT in words
