"""Slice mend-found-six: what a blind check of 600 cards found in six of them (ADR-0070's
amendment of 2027-01-01). Each range stands round a figure worked by hand from the
card's text and its logged casts."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import arrivals_impact as ai
from mtg_utils._analysis.links import errs
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.crosswalk import reads
from mtg_utils._card_ir.trees import trees_for

LIMITED = BOARDS["limited"]


def _figure(card: dict, family: str, part: str = "yours", board=LIMITED) -> float:
    return sum(
        one.value
        for read in card_readout(card, board).families
        if read.family == family
        for one in read.figures
        if one.part == part
    )


# ── M1: a card of a kind in your graveyard, and an act both arms give ──────────


def test_an_artifact_card_in_the_graveyard_may_be_a_creature():
    """Tune Up: .62 casts, an artifact card of its set's decks there on .4 to .5 of
    them: about .25; the noncreature permanents of every type said .12."""
    tune_up = testkit.test_card("Tune Up")
    assert 0.20 < _figure(tune_up, "arrivals", "yours noncreature") < 0.31


# invariant: a repeated put of the kind was read by it before
def test_a_repeated_put_of_the_kind_stays():
    engine = testkit.test_card("Salvation Engine")
    assert 0.20 < _figure(engine, "arrivals", "yours noncreature") < 0.24


def test_the_card_comes_back_in_both_arms():
    """Brilliance Unleashed returns the artifact card if it is a creature card and
    returns it otherwise too: .61 casts x .5 there x .95 = .29."""
    brilliance = testkit.test_card("Brilliance Unleashed")
    (put,) = card_enter_links(brilliance)
    assert (put.conditional, put.branch) == (False, ())
    assert 0.24 < _figure(brilliance, "arrivals", "yours creature") < 0.33


def _otherwise(name: str) -> list[bool]:
    """``done_either_way`` of each instruction of the card with an "otherwise"."""
    return [
        reads.done_either_way(unit.node, node.effect)
        for tree in trees_for(testkit.test_card(name))
        for unit in tree.units
        for node in reads.iter_typed_nodes(unit.node)
        if isinstance(getattr(node, "effect", None), object)
        and hasattr(getattr(node, "else_ability", None), "effect")
    ]


@pytest.mark.parametrize(
    "name",
    [
        "Bortuk Bonerattle",  # onto the battlefield, otherwise into your hand
        "Flow State",  # one card, or two
        "Accumulate Wisdom",  # one card, or each
        "Check for Traps",  # they lose the life, or you do
    ],
)
def test_another_zone_amount_or_player_is_another_instruction(name):
    assert _otherwise(name)
    assert not any(_otherwise(name))


def test_the_same_instruction_in_both_arms_is_done_either_way():
    assert any(_otherwise("Brilliance Unleashed"))


# ── M3: one {T} a round ────────────────────────────────────────────────────────

BODY = "creature body"


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # 2.51 turns out, 1.77 of them tapped for energy, a tap or a card (its log); what
        # is left of 1.79 crewed turns is .74, at 3.2 points each: 2.4
        ("Bespoke Battlewagon", 1.8, 3.0),
        # 2.43 of 3.31 turns exile two cards; .84 of 2.84 crewed turns at 2.1: 1.8
        ("Unlicensed Hearse", 1.2, 2.3),
        # 1.23 of 3.45 turns make a mana that had a use; 2.2 of 3.03 at 1.9: 4.1
        ("Veloheart Bike", 3.4, 4.8),
        # 1.12 of 2.55 turns hand out its lifelink; 1.4 of 2.1 crewed turns at 3.6: 5.1
        ("Apocalypse Runner", 4.2, 6.0),
    ],
)
def test_a_vehicle_tapped_for_itself_is_not_crewed_that_turn(name, low, high):
    vehicle = testkit.test_card(name)
    assert low < _figure(vehicle, BODY) < high
    assert errs.of_its_taps(vehicle) == (errs.A_TAP_TAKEN_OFF,)


def _body_words(name: str) -> str:
    (figure,) = (
        one
        for read in card_readout(testkit.test_card(name), LIMITED).families
        if read.family == BODY
        for one in read.figures
        if one.part == "yours"
    )
    return "; ".join(figure.words)


def test_a_vehicle_with_vigilance_keeps_its_turns():
    """Cargo Ship attacks untapped and pays {T} after: 11.3 as it was, and the block it
    then misses is said."""
    ship = testkit.test_card("Cargo Ship")
    assert 10.8 < _figure(ship, BODY) < 11.8
    assert errs.ITS_TAPS.why in _body_words("Cargo Ship")


# invariant: a Vehicle with no {T} of its own is no other than it was
def test_a_vehicle_without_a_tap_of_its_own_stays():
    copter = testkit.test_card("Smuggler's Copter")
    assert errs.of_its_taps(copter) == ()


def test_a_creature_with_a_tap_of_its_own_keeps_its_figure_and_says_so():
    """Raft Security Officer taps for its own ability on 1.73 turns: 11.8 points, its
    whole body's, and the word which way that errs."""
    officer = testkit.test_card("Raft Security Officer")
    assert 11.3 < _figure(officer, BODY) < 12.3
    assert "HIGH (CR 107.5)" in _body_words("Raft Security Officer")


@pytest.mark.parametrize(
    "name",
    [
        "Strix Lookout",  # {1}{U}, {T}
        "Ainok Bond-Kin",  # outlast
        "Bullseye, Death Dealer",  # a cost with a choice
    ],
)
def test_the_word_stands_for_a_tap_inside_a_longer_cost(name):
    assert errs.of_its_taps(testkit.test_card(name)) == (errs.ITS_TAPS,)


# invariant: what gives itself up is tapped for no later turn, and no {T} says nothing
@pytest.mark.parametrize(
    "name",
    # the last one hands its {T} to a land
    ["Gingerbrute", "Grizzly Bears", "Spara's Adjudicators"],
)
def test_no_word_where_no_turn_is_lost_to_a_tap(name):
    assert errs.ITS_TAPS.why not in _body_words(name)


# ── M4: a trigger handed to one creature for one turn ──────────────────────────


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # .78 casts; a creature of yours hits on .41 of those turns; two cards: .64
        ("Trash the Town", "card draw", "yours", 0.55, 0.90),
        # .77 casts x .445 as it was x .44: .2
        ("Furnace Reins", "mana", "had a use", 0.17, 0.25),
        # a land's ability, on any turn it stands: .71 of a Treasure's mana x .35
        ("Dragon-Cursed Halls", "mana", "had a use", 0.18, 0.35),
        # its log: 1.09 uses a copy, x .44 of those turns: .48
        ("Herd Heirloom", "card draw", "yours", 0.38, 0.58),
        # chapter III .55 a copy by its log, x .75 that die, two cards: .83; scry .38
        ("Fall of Gil-galad", "card draw", "yours", 1.0, 1.4),
        # .68 casts by its log x .75 x a card, .95 of it drawn: .48
        ("Rabid Attack", "card draw", "yours", 0.40, 0.58),
    ],
)
def test_a_trigger_lent_for_a_turn_comes_where_its_event_does(
    name, family, part, low, high
):
    assert low < _figure(testkit.test_card(name), family, part) < high


# invariant: the death's share was read before, and a lasting grant has its own count
@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        ("Fake Your Own Death", "mana", "had a use", 0.29, 0.35),
        ("Thief's Knife", "card draw", "yours", 0.65, 0.72),
    ],
)
def test_what_else_a_handed_trigger_waits_for_stays(name, family, part, low, high):
    assert low < _figure(testkit.test_card(name), family, part) < high


def _lent(name: str) -> set[str]:
    card = testkit.test_card(name)
    return {
        link.lent_waits for link in (*card_draw_links(card), *card_mana_links(card))
    } - {""}


@pytest.mark.parametrize(
    ("name", "waits"),
    [
        ("Trash the Town", {"its hit"}),
        ("Furnace Reins", {"its hit"}),
        ("Rabid Attack", {"its end"}),
        ("Fake Your Own Death", {"its end"}),
        ("Thief's Knife", set()),  # worn: every combat it stays
        ("Hangar Scrounger", set()),  # backup: whenever it becomes tapped
        ("Clavileño, First of the Blessed", set()),  # as long as the creature stays
    ],
)
def test_what_a_lent_trigger_waits_for(name, waits):
    assert _lent(name) == waits


# ── M2: put onto the battlefield for the turn, then into your hand ─────────────


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # .61 uses, .83 with a card in the hand or the graveyard, .62 of those from the
        # graveyard, .95 that resolve: .30 to .36
        ("Swift Warkite", 0.27, 0.45),
        # .71 casts and .24 more out of the graveyard, 1.6 of four milled: 1.4
        ("Random Encounter", 1.2, 1.7),
        # its -2 and +2 as they were (.25), and .05 uses of the -8
        ("Nahiri, the Harbinger", 0.27, 0.33),
    ],
)
def test_a_card_put_from_elsewhere_ends_in_your_hand(name, low, high):
    assert low < _figure(testkit.test_card(name), "card draw") < high


def _returned(name: str) -> list[str]:
    links = card_draw_links(testkit.test_card(name))
    return [link.put_from for link in links if link.put_from]


@pytest.mark.parametrize(
    ("name", "zones"),
    [
        ("Swift Warkite", ["hand+graveyard"]),
        ("Nahiri, the Harbinger", ["library"]),
        ("Random Encounter", ["graveyard"]),
        ("Ilharg, the Raze-Boar", []),  # from your hand alone: the card you had
        ("Bortuk Bonerattle", []),  # one or the other, never both
    ],
)
def test_which_zone_the_card_came_from(name, zones):
    assert _returned(name) == zones


# ── M5: a batch that comes once, on one of several turns ───────────────────────


def test_fourteen_treasures_come_on_one_turn():
    """There and Back Again: its Mountain .32, and the Dragon that dies in .33 of games
    with the card leaves fourteen Treasures, of which two or so find a use: .5."""
    there = testkit.test_card("There and Back Again")
    assert 0.6 < _figure(there, "mana", "had a use") < 1.0


# ── M6: a land beside the creature a line puts there ───────────────────────────


def _lands(name: str) -> list[tuple[int | None, str]]:
    links = card_mana_links(testkit.test_card(name))
    return [(link.amount, link.verb) for link in links if link.kind == "land"]


@pytest.mark.parametrize(
    ("name", "lands"),
    [
        ("Ojer Kaslem, Deepest Growth", [(1, "Dig")]),  # one of each
        ("Xenagos, the Reveler", [(1, "ChangeZone")]),  # any number of either
        ("Bramble Familiar", []),  # one card: a creature, an enchantment or a land
        ("Michelangelo, Improviser", []),  # one of each, which phase reads as "or"
    ],
)
def test_a_land_is_put_beside_the_creature(name, lands):
    assert _lands(name) == lands


def test_the_land_has_its_mana():
    """Ojer Kaslem hits .42 times a copy, half a mana that has a use for each land."""
    ojer = testkit.test_card("Ojer Kaslem, Deepest Growth")
    assert 0.14 < _figure(ojer, "mana", "had a use") < 0.28


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Michelangelo, Improviser", "A_LAND_LEFT_OUT"),
        ("Eerie Ultimatum", "LANDS_LEFT_OUT"),
        ("Genesis Wave", "LANDS_LEFT_OUT"),
        ("Ojer Kaslem, Deepest Growth", ""),  # its land has a link
        ("Shepherd of the Clouds", ""),  # one permanent card: seldom a land
        ("Hatchery Spider", ""),  # a green permanent card: no land is green (CR 202.2b)
    ],
)
def test_a_land_no_number_holds_is_said(name, word):
    card = testkit.test_card(name)
    (put,) = (x for x in ai.links_on(card, LIMITED) if x.route == "put")
    marks = ai.link_arrivals(put, card, LIMITED).marks
    words = {"LANDS_LEFT_OUT": ai.LANDS_LEFT_OUT, "A_LAND_LEFT_OUT": ai.A_LAND_LEFT_OUT}
    assert [k for k, mark in words.items() if mark in marks] == ([word] if word else [])
