"""The measured keywords of a creature's body (ADR-0070's amendment of that
name; body slice 2; the design ``drafts/design-body-slices.md`` section 4.2):
each keyword a printed creature card prints that the measurement has a column
for adds its rent, on its carrier kind's stay, to the kind's. Real cards only
(``mtg_utils.testkit``); every number through the public ``presence`` on the
real boards, inside a two-sided range around a value computed by hand
(``~/mtg/tuner-work/cause-graph/impact/body-slice-2/hand-recomputation.txt``:
each term a file cell named by kind, column and turn, times ``w(t)``)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import body_presence
from mtg_utils._analysis.links.body_presence import (
    DEFENDER_SOMETIMES_MARK,
    HASTE_MARK,
    KIND_SOURCE,
    keyword_columns,
    keyword_status,
    presence,
)
from mtg_utils._analysis.links.creature_body import CreatureBody, card_body
from mtg_utils._analysis.links.impact import COMMANDER, LIMITED
from mtg_utils.testkit import test_card

# the bodies at their own size and the rents beside them: the curve by size, 2026-12-24
_HAND = {
    # "Flying, deathtouch, lifelink" 2/3: flying medium
    "Vampire Nighthawk": {
        KIND_SOURCE: 12.388351,  # from the code
        "deathtouch": 1.583600,  # from the code
        "lifelink": 0.714597,  # from the code
    },
    # "Trample" 6/6
    "Colossal Dreadmaw": {KIND_SOURCE: 10.892378, "trample": 0.391691},  # from the code
    # "Menace" 3/2: menace yours is "no rate offered" in turns 1-6
    "Boggart Brute": {KIND_SOURCE: 10.364927, "menace": 0.936801},  # from the code
    # "Flying, vigilance" 4/4
    "Serra Angel": {KIND_SOURCE: 13.197284, "vigilance": 0.702573},  # from the code
    # "Double strike" 1/1
    "Fencing Ace": {KIND_SOURCE: 8.907879, "double_strike": 3.995436},  # from the code
    # "First strike, protection from black" 2/2: first strike yours is "no
    # rate offered" in every band, so its rent stands on each band's cautious
    # end (fix round 1, G186)
    "White Knight": {
        KIND_SOURCE: 11.744733,
        "first_strike_only": 0.917312,
    },  # from the code
    # "Defender" 0/4
    "Wall of Omens": {KIND_SOURCE: 13.229039, "defender": -3.140697},  # from the code
}


@pytest.mark.parametrize("name", sorted(_HAND))
def test_each_keyword_by_hand(name):
    reading = presence(test_card(name), LIMITED)
    assert set(reading.sources) == set(_HAND[name])
    for source, hand in _HAND[name].items():
        assert hand - 1e-5 < reading.sources[source] < hand + 1e-5, source
    total = sum(_HAND[name].values())
    assert total - 1e-5 < reading.value < total + 1e-5
    assert body_presence.KEYWORD_STAY_MARK in reading.marks


# invariant: Commander's plain rows do not move, limited's in the same table do
@pytest.mark.parametrize("name", sorted(_HAND))
def test_commander_reads_the_keywords_on_its_own_timing_too(name):
    """The owner's decision 94 ("own timing, carried worth"): each measured
    keyword's rent rides on Commander's own cast timing with limited's worth per
    cast, as the kind's rent does: the same sources, each moved inside the
    census's bounds (0.79 to 0.90 of limited's on these seven)."""
    card = test_card(name)
    limited = presence(card, LIMITED).sources
    commander = presence(card, COMMANDER).sources
    assert set(commander) == set(limited)
    for source, value in limited.items():
        assert 0.5 < commander[source] / value < 0.95, source


def test_a_first_strike_cell_with_no_rate_offered_reads_the_cautious_end():
    """The owner's decision 2: first strike yours is "no rate offered" in its
    bands; each turn reads the smallest in magnitude of route B, A and A' when
    the three share a sign, else 0, status stated."""
    assert all(
        keyword_status("yours", "first_strike_only", turn) == "stated"
        for turn in range(1, 13)
    )
    reading = presence(test_card("White Knight"), LIMITED)
    assert reading.parts["stated"] > 0


def test_double_strike_reads_its_own_column_alone():
    """Machinery only (a body, not a card): a card printing both first strike
    and double strike reads the double-strike column, never first strike's
    beside it; first strike alone reads ``first_strike_only``."""
    both = CreatureBody(
        creature=True,
        power=2,
        toughness=2,
        keywords=frozenset({"firststrike", "doublestrike"}),
    )
    alone = CreatureBody(
        creature=True, power=2, toughness=2, keywords=frozenset({"firststrike"})
    )
    assert keyword_columns(both) == ("double_strike",)
    assert keyword_columns(alone) == ("first_strike_only",)
    assert keyword_columns(card_body(test_card("Fencing Ace"))) == ("double_strike",)


def test_a_lifelinker_reads_its_measured_rent_alone():
    """The owner's decision 3: a printed lifelinker's own value is its
    measured keyword rent; nothing from the life number is added here."""
    reading = presence(test_card("Vampire Nighthawk"), LIMITED)
    assert reading.value == pytest.approx(sum(reading.sources.values()), abs=1e-12)
    assert set(reading.sources) == {KIND_SOURCE, "deathtouch", "lifelink"}


def test_a_defender_reads_its_negative_rent_and_is_no_drawback_body():
    """Slice 1 kept a defender's presence (defender is a keyword, not a
    "can't attack" drawback); slice 2 reads its measured (negative) rent once."""
    body = card_body(test_card("Wall of Omens"))
    assert not body.unread
    reading = presence(test_card("Wall of Omens"), LIMITED)
    assert reading.sources["defender"] < 0
    assert reading.value < reading.sources[KIND_SOURCE]


def test_a_defender_that_attacks_only_under_a_condition_keeps_part_of_its_rent():
    """The coordinator's G186 (fix round 1): a defender whose own text lets it
    attack only "As long as ~ is enchanted or equipped" keeps defender's rent
    at one less the board's one condition value (``Board.conditional``), the
    share of the time the condition fails: x 0.3, summed per turn on its own kind
    (neither medium) = -0.585283 beside a 2/3's 15.908854."""
    card = test_card("Novice Knight")
    assert card_body(card).attacks_with_defender == "conditionally"
    reading = presence(card, LIMITED)
    assert (
        -0.585283 - 1e-5
        < reading.sources["defender"]
        < -0.585283 + 1e-5  # the curve by size, 2026-12-24
    )  # from the code
    assert DEFENDER_SOMETIMES_MARK in reading.marks
    total = 15.908854 - 0.585283
    assert total - 1e-5 < reading.value < total + 1e-5


def test_a_defender_grant_to_others_is_not_the_cards_own():
    """A creature that lets its controller's creatures with defender attack
    ("Creatures you control can attack as though they didn't have defender")
    holds no such text on itself (``SelfRef``): its own defender reading,
    were it a defender, is untouched (the review's surviving mutation M3)."""
    from mtg_utils._card_ir.crosswalk.reads import lets_defenders_attack
    from mtg_utils._card_ir.trees import trees_for

    card = test_card("Felothar the Steadfast")
    (tree,) = trees_for(card)
    assert any(lets_defenders_attack(unit) for unit in tree.units)
    assert card_body(card).attacks_with_defender == ""


def test_the_opposing_side_reads_its_own_keyword_rents():
    """Boggart Brute as an opponent's (theirs: one FEWER), by hand from the
    file's ``curve['keyword_rent']['theirs']['menace']['neither medium']``, own turn by
    own turn: 1.388547, beside a 3/2's 10.710164."""
    reading = presence(test_card("Boggart Brute"), LIMITED, "theirs")
    assert 1.388547 - 1e-5 < reading.sources["menace"] < 1.388547 + 1e-5
    assert 10.710164 - 1e-5 < reading.sources[KIND_SOURCE] < 10.710164 + 1e-5


def test_past_turn_twelve_a_keyword_part_is_the_stated_tail():
    """Each turn past 12 reads turn 12's rents, kind's and keyword's, filed as
    the stated tail: Boggart Brute's tail by hand 0.414115."""
    assert keyword_status("yours", "menace", 13) == "stated tail"
    reading = presence(test_card("Boggart Brute"), LIMITED)
    assert (
        0.414115 - 1e-5
        < reading.parts["stated tail"]
        < 0.414115 + 1e-5  # the curve by size, 2026-12-24
    )  # from the code


def test_haste_is_not_read():
    """The owner's decision 1: haste is the arrival-turn attack (slice 4)."""
    reading = presence(test_card("Goblin Guide"), LIMITED)
    assert set(reading.sources) == {KIND_SOURCE}
    assert HASTE_MARK in reading.marks


def test_a_keyword_with_no_column_is_not_read():
    """Flying is the kind's; protection has no column (a later slice)."""
    columns = keyword_columns(card_body(test_card("White Knight")))
    assert columns == ("first_strike_only",)
