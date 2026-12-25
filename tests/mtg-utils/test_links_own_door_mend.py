"""What the counted uses of a card do not take off a second time, and the lines a
counted board adds (ADR-0070's amendment "a counted line is used as often as it was").
Real cards against ``data/own_counts.json``; each range is worked by hand."""

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.effect_events import card_effect_event_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]


def _gained(name, route):
    """Cards one seen copy of ``name`` gets by its links of ``route``."""
    card = testkit.test_card(name)
    return sum(
        di.link_draws(link, card, COUNTED).gained
        for link in card_draw_links(card)
        if link.route == route
    )


@pytest.mark.parametrize(
    ("name", "gained"),
    [
        # logged .370 a copy, each use with its target; delivered .95
        ("Mudflat Village", 0.352),
        # .467 a copy (two lines' shares are its own); a dies trigger's target
        ("Undead Butler", 0.444),
        ("Night Nurse, Healer of Heroes", 0.473),
        ("Lotus-Eye Mystics", 0.433),
        ("Ironclad Slayer", 0.263),
        ("Groundskeeper", 0.675),
        # no target, but {3} and the land are paid: nobody pays for an empty graveyard
        ("Haunted Fengraf", 0.412),
        # "then you may return a land card": no target and no price, the chance stays
        ("Pothole Mole", 0.708),
    ],
)
def test_a_counted_return_is_not_thinned_by_the_graveyard_again(name, gained):
    assert _gained(name, "to_hand") == pytest.approx(gained, abs=0.003)


def test_a_line_that_names_no_target_holds_none():
    """Bilbo, Thief in the Night casts from a graveyard with no target."""
    card = testkit.test_card("Bilbo, Thief in the Night")
    link = next(
        one for one in card_effect_event_links(card) if one.verb == "CastFromZone"
    )
    assert not oc.aimed(card, oc.on(card, link, COUNTED))


# invariant: the lift such a line had before the line had to name a target
def test_a_copied_ability_names_its_target():
    """Echo, Perceptive Prodigy copies "target activated or triggered ability": an
    object on the stack, targeted."""
    card = testkit.test_card("Echo, Perceptive Prodigy")
    link = next(one for one in card_effect_event_links(card) if one.verb == "CopySpell")
    assert oc.aimed(card, oc.on(card, link, COUNTED))


@pytest.mark.parametrize(
    ("name", "cards"),
    [
        # "Draw a card" from the hand (.305 a copy) and from the battlefield (.207)
        ("Seismic Monstrosaur", 0.502),
        # an ability that repeats (.273 cards) and the one that sacrifices it (.218)
        ("Professor Zei, Anthropologist", 0.491),
        # two abilities that each sacrifice it: no copy does both, the shares add
        ("World Map", 0.782),
    ],
)
def test_two_counted_lines_of_a_card_are_added(name, cards):
    card = testkit.test_card(name)
    assert di.draw_impact(card, COUNTED)[0] == pytest.approx(cards, abs=0.01)


def _figure(name, family, part):
    card = testkit.test_card(name)
    return sum(
        one.value
        for one in fm.figures_of(fm.by_name(family), card, COUNTED, None)
        if one.part == part
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "figure"),
    [
        # "At the beginning of each end step, if ...": no trigger, no use (CR 603.4)
        ("Avengers Assemble!", "draw", "yours", 1.668),
        # "When this enchantment enters, if it's your main phase"
        ("All-Out Assault", "effect_events", "AdditionalPhase: yours", 0.814),
        # one copy's sacrifice gains the 4 life once: .81 casts of it at most, .95
        # delivered, .7 of them emptied of their counters: under 3.08
        ("Dawn of a New Age", "life", "yours", 2.154),
        # one card exiled by hideaway, a copy that was cast .893
        ("Clive's Hideaway", "draw", "yours", 0.89),
    ],
)
def test_what_the_count_or_the_card_already_holds(name, family, part, figure):
    assert _figure(name, family, part) == pytest.approx(figure, abs=0.01)


# invariant: the draws are not what comes once
def test_the_draws_of_a_card_that_ends_itself_stay_counted():
    """Dawn of a New Age's card a hope counter comes before its end."""
    assert _figure("Dawn of a New Age", "draw", "yours") == pytest.approx(
        1.627, abs=0.01
    )


# invariant: phase's typing, a canary. Once phase types an intervening "if" on the trigger, our read retires
def test_phase_types_the_if_behind_the_event_on_the_instruction():
    card = testkit.test_card("Avengers Assemble!")
    (unit,) = [u for t in trees_for(card) for u in t.units if u.origin == "trigger"]
    assert unit.node.condition is None
    assert unit.node.execute.condition is not None


def test_an_if_behind_the_instruction_is_not_behind_the_event():
    from mtg_utils._card_ir.oracle.oracle_trigger import guards_its_event

    assert guards_its_event("At the beginning of your end step, if you do, draw.")
    assert not guards_its_event("Whenever this attacks, draw a card if you do.")


@pytest.mark.parametrize(
    ("name", "family", "part", "figure"),
    [
        # an Aura's upkeep life loss: its count is of one bearer, taken once
        ("Stab Wound", "life", "theirs", 2.284),
        # a search that waits for the card to survive: the count holds it
        ("Cynical Loner", "effect_events", "SearchLibrary/graveyard: yours", 0.566),
        # "tap target creature" read at its own count
        ("Tidebinder Mage", "taps", "theirs: tapped", 0.549),
        # a mill whose condition the count holds is not asked again
        ("Manic Scribe", "mill", "theirs", 5.022),
        ("Aether Syphon", "mill", "theirs", 1.407),
        # a step's price is paid by the first firings: the kind's uses stay
        ("Electrozoa", "effect_events", "SetTapState/Tap: yours", 0.604),
    ],
)
# invariant: readers no mutation touched; each is shown to fail with its reader removed
def test_a_reader_of_a_count_is_held(name, family, part, figure):
    assert _figure(name, family, part) == pytest.approx(figure, abs=0.01)
