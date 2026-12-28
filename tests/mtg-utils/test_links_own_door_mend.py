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


def test_a_backs_first_chapter_is_no_cast():
    """Bahamut, Warden of Light's "I, II" comes as the card is turned: its two chapters
    share the paragraph's .263 in equal parts, whatever its front's casts are."""
    card = testkit.test_card("Dion, Bahamut's Dominant // Bahamut, Warden of Light")
    shares = [
        sum(oc.use(card, f"Bahamut, Warden of Light|{chapter}").uses)
        for chapter in (0, 1)
    ]
    assert shares == pytest.approx([0.131, 0.131], abs=0.001)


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
    link = next(
        one for one in card_effect_event_links(card) if one.verb == "CopySpell/ability"
    )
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
        # "When this enchantment enters, if it's your main phase": no trigger, no use
        # (CR 603.4)
        ("All-Out Assault", "effect_events", "AdditionalPhase: yours", 0.814),
        # one copy's sacrifice gains the 4 life once: .81 casts of it at most, .95
        # delivered, .7 of them emptied of their counters: under 3.08
        ("Dawn of a New Age", "life", "yours", 2.154),
        # one card exiled by hideaway, a copy that was cast .893, played once you control
        # four legendary creatures: .01 of the average deck's (``gates.PLAYED_LATER``)
        ("Clive's Hideaway", "draw", "yours", 0.00954),
        # its death takes 3, .445 a copy, .95 delivered: face up and turned up have the
        # line both, and one count
        ("Hunted Bonebrute", "life", "theirs", 1.269),
        # "if this creature has one or more +1/+1 counters on it, you may remove a +1/+1
        # counter from it. If you do, draw a card": 1.021 upkeeps with a counter, .95
        ("Ingenious Prodigy", "draw", "yours", 0.970),
    ],
)
def test_what_the_count_or_the_card_already_holds(name, family, part, figure):
    assert _figure(name, family, part) == pytest.approx(figure, abs=0.01)


@pytest.mark.parametrize(
    ("name", "family", "figure"),
    [
        # "if you attacked with a Hero this turn or a Hero entered ...": 1.754 a copy in
        # decks built round it, where one did on .684 of the turns; the average deck's .533
        ("Avengers Assemble!", "draw", 1.754 * 0.779 * 0.95),
        # "if there are five or more mana values among cards in your graveyard, you may
        # pay 2 life. If you do, draw a card": ours, .858 x .7 = .60, comes down to the
        # .551 logged, which hold the five mana values; an offer of life is no condition
        # (Raiders' Spoils), and life and card come equally often
        ("Sanguine Spy", "life", -2 * 0.551 * 0.95),
        # beside it the surveil of its other ability, .392 a copy x 1.159 (its players,
        # who give creatures up, have fewer out) x .95 x .25 of a card
        ("Sanguine Spy", "draw", 0.551 * 0.95 + 0.392 * 1.159 * 0.95 * 0.25),
    ],
)
def test_an_if_about_its_players_cards_makes_the_count_a_ceiling(name, family, figure):
    """phase writes both on the instruction; on the trigger, the mark of the count sees
    them (``own_counts.mark``)."""
    assert _figure(name, family, "yours") == pytest.approx(figure, abs=0.005)


@pytest.mark.parametrize(
    ("name", "family", "part", "figure"),
    [
        # "{T}: Untap another target permanent", .627 a copy, and "{T}: Untap two other
        # target legendary creatures", .0217
        (
            "Ioreth of the Healing House",
            "effect_events",
            "Untap: yours",
            0.6269 + 2 * 0.0217,
        ),
        # two cards each of 2.211 times; as many as lie there, 7.3, each of .420
        ("Riverchurn Monument", "mill", "theirs", 2 * 2.2112 + 7.26 * 0.4204),
    ],
)
def test_two_counted_lines_of_one_tap_both_happened(name, family, part, figure):
    """Shares of the same copies, so added (G769 (3)); the instructions of one use are
    put together line by line, never one line laid against the other."""
    assert _figure(name, family, part) == pytest.approx(figure, abs=0.005)


def test_an_offer_of_mana_is_asked_beside_the_condition_the_count_holds():
    """Furious Forebear, "Whenever a creature you control dies while this card is in your
    graveyard, you may pay {1}{W}. If you do, return this card": the log holds that it
    lay there, not that the mana was paid."""
    card = testkit.test_card("Furious Forebear")
    (link,) = (one for one in card_draw_links(card) if one.route == "to_hand")
    held = oc.on(card, link, COUNTED)
    assert held.own_use is not None
    assert not held.own_use.asked


# invariant: the draws are not what comes once
def test_the_draws_of_a_card_that_ends_itself_stay_counted():
    """Dawn of a New Age's card a hope counter comes before its end."""
    assert _figure("Dawn of a New Age", "draw", "yours") == pytest.approx(
        1.627, abs=0.01
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "figure"),
    [
        # an Aura's upkeep life loss: its count is of one bearer, taken once
        ("Stab Wound", "life", "theirs", 2.284),
        # a search that waits for the card to survive: the count holds it
        ("Cynical Loner", "effect_events", "SearchLibrary/graveyard: yours", 0.566),
        # "tap target creature" read at its own count
        ("Tidebinder Mage", "taps", "theirs: tapped", 0.549),
        # a mill whose condition the count holds is not asked again: three cards as it
        # enters (.890 casts a copy) and at each of .815 upkeeps with delirium
        ("Manic Scribe", "mill", "theirs", 5.115),
        # two cards a card drawn at max speed: 1.4 to 1.8 draws on each own turn its own
        # copies are out (the draw step, its own line's count; 3.3 turns a copy, 2.6 for
        # its kind), of which .27 begin at max speed: 1.71 uses, under the 1.761 logged
        ("Aether Syphon", "mill", "theirs", 3.245),
        # a step's price is paid by the first firings, its two {E}: the count cannot
        # tell them apart, so the main phases from the third after its own casts (.528)
        ("Electrozoa", "effect_events", "SetTapState/Tap: yours", 0.371),
    ],
)
# invariant: readers no mutation touched; each is shown to fail with its reader removed
def test_a_reader_of_a_count_is_held(name, family, part, figure):
    assert _figure(name, family, part) == pytest.approx(figure, abs=0.01)
