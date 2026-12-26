"""Slice shapes-2: seven readings mended once each in the function every card of the shape
asks. The figures are worked by hand from the pinned inputs (a cast's share by mana value,
.95 of what is said delivered, a rent a round out), a tenth either way."""

import hashlib
from importlib import resources

import pytest

from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import choices, fed
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.token_body_impact import token_bodies
from mtg_utils._analysis.links.ways import as_cast
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _figure(name: str, family: str, part: str) -> float:
    read = vr.card_readout(test_card(name), LIMITED)
    assert not read.errors, read.errors
    return sum(
        figure.value
        for one in read.families
        for figure in one.figures
        if one.family == family and figure.part == part
    )


def test_the_two_way_symbols_file_is_the_counted_one() -> None:
    # invariant: the pinned digest of the counted file, its shares one whole
    raw = resources.files("mtg_utils.data").joinpath("two_way_hybrid.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "3d33be6ab0a7a9e353a8d4b552814bbd4968476a0d3bb67e28042b67a7048d1e"
    )


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # a 4/4 at three mana on .63 of its casts, four on .32, five on .05:
        # .63 x 10.28 + .32 x 8.61 + .05 x 7.3 = 9.6 (at six mana 5.63)
        (
            "Temur Tawnyback",
            "creature body",
            "yours",
            10.8,
            13.2,
        ),  # the curve by size, 2026-12-24
        # .7 of the .91 Clues its first line makes are cracked, and another card's Clue
        # .1 of its 2.12 later turns: .64 + .21 = .85 Soldiers
        ("Ulvenwald Mysteries", "tokens", "yours", 0.78, 0.96),
        # three cards for the one Clue it brings and another card's, .95 of them:
        # 2.85 x (.86 cast x .70 + .21) = 2.3
        ("Fleeting Memories", "mill", "theirs", 2.1, 2.55),
        # an opponent's artifact given up at its own set's rate (.03 a round on turn 2
        # to .27 on turn 8): 2 life x .423 x .95
        ("Vengeful Tracker", "life", "theirs", 0.72, 0.88),
        # aimed at your own permanent it draws at every cast: .78 x .95
        ("Boomerang Basics", "card draw", "yours", 0.67, 0.82),
        # one of each: three tokens on .67 of its copies
        ("A Killer Among Us", "tokens", "yours", 1.8, 2.2),
        # two 3/3s where one stood: on .276 of its copies it turns over, late, and there
        # it dies a third of the time before the game ends, no other Hydra beside: .17
        ("Polukranos Reborn", "tokens", "turned over: yours", 0.12, 0.22),
        # the bite spell's reading, as Rocky Rebuke's: .69
        ("Monstrous Emergence", "removal", "theirs", 0.62, 0.76),
        # a card for each of the .82 uses (.95 of them make a counter)
        ("Psychic Frog", "card draw", "yours: cards given up", 0.65, 0.9),
        # two cards for each of its .28 returns (counted: .351 a game it was cast in)
        ("Haunted Dead", "card draw", "yours: cards given up", 0.5, 0.62),
        # 8 among three of the X it is paid with, or 4 to each of two:
        # .66 cast x 2 x about .7
        ("Meteor Swarm", "removal", "theirs", 0.85, 1.05),
    ],
)
# invariant: Psychic Frog stands for Olivia's Dragoon, whose price is no longer paid
def test_the_mended_shapes(
    name: str, family: str, part: str, low: float, high: float
) -> None:
    got = _figure(name, family, part)
    assert low <= got <= high, got


def test_its_mana_value_stays_what_the_symbols_say() -> None:
    # CR 202.3f: the largest component; only what its casts pay is less
    card = test_card("Temur Tawnyback")
    arrival = as_cast(card, LIMITED).arrival
    assert card["cmc"] == 6
    assert dict(arrival.asks(6, 5)) == pytest.approx({3: 0.63, 4: 0.32, 5: 0.05})
    # one colour alone: one mana a symbol
    alone = as_cast(test_card("Wildgrowth Archaic"), LIMITED).arrival
    assert dict(alone.asks(4, 5)) == {2: 1.0}


def _brought(name: str) -> float:
    """How often a turn out the lines of ``name`` bring its own sacrifice event."""
    card = test_card(name)
    (tree,) = trees_for(card)
    return sum(fed.beside(card, tree, unit, LIMITED) for unit in tree.units)


def test_an_event_nothing_feeds_reads_the_row_alone() -> None:
    # it makes no Clue: nothing of its own to count
    assert _brought("Graf Mole") == 0
    assert _brought("Ulvenwald Mysteries") > 0


def test_the_two_ways_to_aim_are_options() -> None:
    card = test_card("Boomerang Basics")
    aimed = {
        o.option for o in choices.card_options(card) if o.choice.endswith("|target")
    }
    assert aimed == {0, 1}
    by = {
        read.option.option: {one.family for one in read.families}
        for read in vr.option_readouts(card, LIMITED)
        if read.option is not None
    }
    assert by[0] == {"removal"}
    assert by[1] == {"card draw"}


def test_tokens_under_different_conditions_do_not_add() -> None:
    # the second asks the city's blessing too: the better of the two, not their sum
    # (a Cat on .49 of 3.4 end steps, counted with its own lifelink: 12 points, 24 if both)
    assert 10 < token_bodies(test_card("Ocelot Pride"), LIMITED).body < 14


def test_a_split_reaches_no_further_than_the_damage() -> None:
    # 2 among two: one creature of toughness 2 or two of toughness 1, below 4 among two
    small = impact(test_card("Twin Bolt"), LIMITED, "theirs")
    assert small < impact(test_card("Meteor Swarm"), LIMITED, "theirs")


@pytest.mark.parametrize(
    ("name", "kind"),
    [("Rooftop Nuisance", "CopySpell"), ("Spring-Loaded Sawblades", "put into play")],
)
def test_nothing_is_learned_of_what_a_number_holds(name: str, kind: str) -> None:
    lines = [line.kind for line in learned_lines(test_card(name), LIMITED)]
    assert kind not in lines
    assert lines


@pytest.mark.parametrize(
    ("name", "together"),
    [
        # one resolution makes them all
        ("Bestial Menace", 3),
        ("Specimen Collector", 2),
        ("Wurmcoil Larva", 2),
        # "if X is 10 or more, also create": not of every cast
        ("Finale of Glory", 0),
        # the first, the second and the third time this turn: one of the three
        ("Saint Traft and Rem Karolus", 0),
        # "each opponent attacking that player does the same"
        ("Curse of Disturbance", 0),
        # "each opponent may", then "for each opponent who does, you"
        ("Tempt with Bunnies", 0),
        ("Tempt with Vengeance", 0),
        ("Tempt with Reflections", 0),
    ],
)
def test_only_tokens_of_one_and_the_same_terms_are_made_together(name, together):
    # invariant: instructions of one ability are added up only where whatever lets one
    # happen lets them all
    links = card_body_links(test_card(name))
    assert sum(bool(one.together) for one in links) == together
