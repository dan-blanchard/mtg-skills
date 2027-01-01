"""Slice open-top-3c: events done once for each thing taken, a coin's side in a card's sum,
a base size a static sets, a haste on what a line puts back, an Equipment that is a Vehicle
(ADR-0070's amendment of the same name). Each range stands round a figure worked by hand."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact, errs
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links.bodies import card_body_links, card_made_body_links
from mtg_utils._analysis.links.boost_impact import BASE_ROW, CREWED_INSTEAD, boosted
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.taps import card_tap_links
from mtg_utils._analysis.value_readout import card_readout

COUNTED = BOARDS["limited"]
SEARCH, COPY = "SearchLibrary/theirs: theirs", "CopySpell: yours"


def _figures(name: str, family: str) -> dict[str, float]:
    return {
        one.part: one.value
        for read in card_readout(testkit.test_card(name), COUNTED).families
        if read.family == family
        for one in read.figures
    }


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # one search for each land of theirs destroyed: .36, not one an arrival (.82)
        ("Krenko's Buzzcrusher", "effect events", SEARCH, 0.30, 0.42),
        ("White Orchid Phantom", "effect events", SEARCH, 0.30, 0.42),
        # .60 casts, one side of a coin
        ("Invert Polarity", "effect events", "ChangeTargets: yours", 0.25, 0.35),
        # .23 copies by chapter II and twice .20 by chapter III
        ("Summon: G.F. Cerberus", "effect events", COPY, 0.58, 0.70),
    ],
)
def test_an_event_comes_as_often_as_its_line_does_it(name, family, part, low, high):
    assert low <= _figures(name, family)[part] <= high


def test_a_search_for_each_land_taken_is_the_removals_own_figure():
    for name in ("Krenko's Buzzcrusher", "White Orchid Phantom", "Magmatic Hellkite"):
        searched = _figures(name, "effect events")[SEARCH]
        assert searched == pytest.approx(_figures(name, "removal")["theirs: land"])


def test_that_many_cards_are_one_search_and_a_creature_taken_is_one():
    def done_to(name: str) -> list[str]:
        return [
            link.done_to
            for link in card_effect_event_links(testkit.test_card(name))
            if link.verb == "SearchLibrary/theirs"
        ]

    # "that many" cards in one search (G602) ask no count of what was taken
    assert done_to("Settle the Wreckage") == [""]
    assert done_to("Path to Exile") != [""]
    searched = _figures("Path to Exile", "effect events")[SEARCH]
    exiled = _figures("Path to Exile", "removal")["theirs"]
    assert searched == pytest.approx(exiled, rel=0.15)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_the_rows_of_a_die_stand_by_their_chances():
    """Comet, Stellar Pup's "[0]: Roll a six-sided die. 1 or 2: [+2] … 6: [+1], and you
    may activate Comet's loyalty ability two more times": his own counters go on with
    three faces of six, the further activations with one, over the same 1.9 uses."""
    figures = _figures("Comet, Stellar Pup", "effect events")
    placed = figures["PutCounter/loyalty: yours"]
    again = figures["GrantExtraLoyaltyActivations: yours"]
    assert placed == pytest.approx(3 * again)
    assert 1.5 <= 6 * again <= 2.4
    # a free copy of a card has no number yet (since phase v0.155.0 each row of
    # Wizard's Spellbook is one): it says so
    assert COPY not in _figures("Wizard's Spellbook", "effect events")


def test_a_delayed_copy_is_made_as_often_as_its_wait_is_set_up():
    chapters = {
        link.chapter: link.count
        for link in card_effect_event_links(testkit.test_card("Summon: G.F. Cerberus"))
        if link.verb == "CopySpell"
    }
    assert chapters == {2: 1, 3: 2}


def test_a_card_put_there_with_haste_attacks_the_turn_it_comes():
    # .28 Sagas of a deck of Summons, 3 power, .35 of the first attacks get through
    part = "the arrivals' first attack"
    assert 0.19 <= _figures("Rydia, Summoner of Mist", "arrivals")[part] <= 0.42
    # gone with the turn: its points are that attack
    assert _figures("Coalstoke Gearhulk", "arrivals").get(part, 0) == 0
    # back as it dies, in combat or on their turn: its haste is nothing
    assert _figures("Hellcat, Undying Vigilante", "arrivals").get(part, 0) == 0


def test_a_base_size_a_static_sets_raises_the_smaller_creatures():
    # flight alone .55; a creature of 5 or 6 power and toughness made a 4/4 beside it
    assert 1.05 <= _figures("Archon of the Wild Rose", "boosts")["yours"] <= 1.45
    (part,) = boosted(testkit.test_card("Archon of the Wild Rose"), COUNTED).parts
    assert (BASE_ROW, qp.QUICK) in part.inputs
    # a creature as large, or larger, rises by nothing
    assert boost_impact._up_to((4, 4), 8, (1, 1)) == (1, 1)
    assert boost_impact._up_to((4, 4), 12, (1, 1)) == (1, 1)


def test_an_equipment_that_is_a_vehicle_is_worn_or_crewed_never_both():
    # worn 4.2 points, crewed 6.4: the better of the two, and no equip is paid
    assert 5.8 <= _figures("Rover Blades", "creature body")["yours"] <= 7.1
    worn = _figures("Rover Blades", "boosts")
    assert worn.get("yours", 0) == 0
    assert worn.get("equips", 0) == 0
    said = boosted(testkit.test_card("Rover Blades"), COUNTED).words
    assert said == (CREWED_INSTEAD,)
    # an Equipment that turns over is two faces, each with its own figure
    assert _figures("Crystal Fragments // Summon: Alexander", "boosts")["yours"] > 1


def test_a_tapped_permanent_that_cannot_be_used_is_learned_as_that():
    kinds = {
        line.kind: line.amount
        for line in learned_lines(
            testkit.test_card("Braided Net // Braided Quipu"), COUNTED
        )
    }
    assert "GenericEffect/AddStaticMode" not in kinds
    # as often as it taps one, and the size stands (1.9)
    assert 1.7 <= kinds["GenericEffect/AddStaticMode/activated"] <= 2.1
    assert kinds["GenericEffect/AddStaticMode/activated"] == pytest.approx(
        kinds["taps"]
    )


def test_a_bar_the_body_is_weighed_by_is_not_learned_again():
    dillo = testkit.test_card("Tiger-Dillo")
    assert 1.5 <= _figures("Tiger-Dillo", "creature body")["yours"] <= 3.5
    assert learned_lines(dillo, COUNTED) == ()


@pytest.mark.parametrize(
    ("name", "links", "err"),
    [
        ("The Sentry, Golden Guardian", card_made_body_links, errs.A_BODY_THAT_HOLDS),
        ("Atlantis Attacks", card_made_body_links, errs.A_BODY_THAT_HOLDS),
        ("Mardu Siegebreaker", card_body_links, errs.AN_EXILE_THERE),
    ],
)
def test_a_figure_says_what_it_leaves_out(name, links, err):
    card = testkit.test_card(name)
    (link,) = links(card)
    assert err in errs.of_link(link, card, COUNTED)
    # a maker that prints no such thing says neither
    other = testkit.test_card("Camellia, the Seedmiser")
    (plain,) = card_body_links(other)
    assert err not in errs.of_link(plain, other, COUNTED)


def test_a_permanent_kept_tapped_is_no_body_that_holds():
    # a stun counter keeps an opposing permanent down: no keyword of a made body
    card = testkit.test_card("Aerith Rescue Mission")
    links = card_tap_links(card)
    assert any(link.kept for link in links)
    for link in links:
        assert errs.A_BODY_THAT_HOLDS not in errs.of_link(link, card, COUNTED)


def test_a_body_that_is_no_token_is_read_as_before():
    # an amass: one body, whose own keywords no token prints
    (link,) = card_made_body_links(testkit.test_card("Barad-dûr"))
    assert not link.kept
    assert _figures("Barad-dûr", "bodies made (no token)")["yours"] > 1
