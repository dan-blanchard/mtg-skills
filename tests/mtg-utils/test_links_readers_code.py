"""Conditions a file counts, read at that count and no more at the flat value, and what
the two readers of events and conditions left (2026-12-23). Each range is a hand figure a
tenth either way, from the flat figure times the counted share over the card's turns."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import (
    ability_boost_impact,
    draw_impact,
    draws,
    fed,
    gates,
    growing,
    having,
    holds,
    how_often,
    tap_impact,
    token_counts,
    turn_events,
)
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils._card_ir.trees import trees_for


def _figure(name: str, family: str, part: str) -> float:
    read = card_readout(testkit.test_card(name), im.LIMITED)
    figures = next(f.figures for f in read.families if f.family == family)
    return next(f.value for f in figures if f.part == part)


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # an Equipment out in the sets that ask: .16 .24 .29 on turns 3, 5, 7, over its
        # turns .24: 2.74 / .7 x .24
        (
            "Dwarfhold Champion",
            "boosts",
            "yours",
            0.345,
            0.427,
        ),  # the step on the same creature, 2026-12-25
        # tapped at your end step: it attacked, .42 of its 1.48 own turns after the one
        # it comes on, .89 a counter where 2.27 turns read .97
        (
            "Katara, Bending Prodigy",
            "boosts",
            "yours",
            0.801,
            0.977,
        ),  # the step on the same creature, 2026-12-25
        # a creature of yours with a counter, near .36 as it is cast: .586 / .7 x .36
        ("Celestial Regulator", "taps", "theirs: kept down", 0.27, 0.34),
    ],
)
def test_a_condition_a_file_counts_reads_that_count(name, family, part, low, high):
    assert low < _figure(name, family, part) < high


def test_two_artifacts_are_counted_in_the_sets_that_ask():
    """One key in every family: Gaelicat's two artifacts are no pooled count."""
    kind = gates.standing("Type:Artifact", 2, others=False, itself=False)
    assert kind == f"{holds.EVENT}held_artifact"
    # "another artifact", of a card that is one: what stands beside it is counted
    asked = gates.standing("Type:Artifact", 1, others=True, itself=True)
    assert asked == "Type:Artifact"


def test_threshold_is_counted_in_the_sets_that_ask():
    key = f"{having.GRAVEYARD}yours:all"
    assert gates.standing(key, 7, others=False, itself=False).endswith("buried")
    # Bloomburrow and Foundations fill a graveyard a little slower than 24 sets do
    assert 0.05 < turn_events.at_least("buried", 7, 7) < 0.07


def test_a_second_draw_before_the_card_came_was_not_seen():
    card = testkit.test_card("Emrakul's Messenger")
    seen = token_counts.second_in_a_turn(card, "second_draw", board=im.LIMITED)
    whole = token_counts.second_in_a_turn(card, "second_draw")
    assert seen is not None
    assert whole is not None
    out = im.turn_weights(im.printed_value(card), im.LIMITED, im.stays_as(card))
    # by hand .296, .386 with the turn it arrives
    assert 0.26 < sum(w * seen(t) for t, w in out) < 0.33
    assert 0.35 < sum(w * whole(t) for t, w in out) < 0.42


def test_a_card_that_brings_its_own_is_no_average_deck():
    """Its own outlet gives permanents up: the count without it does not answer."""
    outlet = testkit.test_card("Sawblade Skinripper")
    kind = f"{holds.EVENT}gave_permanent"
    assert gates.brings_its_own(kind, outlet, object())
    assert not gates.brings_its_own(kind, testkit.test_card("Gaelicat"), object())


@pytest.mark.parametrize(
    ("name", "one", "two", "low", "high"),
    [
        # a noncreature spell a round out, a third of the casts of four mana or more:
        # .325 times a seen copy, .41 with FIN's 1.26 times the noncreature spells, each
        # effect of it (the counter .95 of it delivered), x 1.15 for FIN's own share of
        # casts of four or more
        (
            "Sahagin",
            ("boosts", "counters placed"),
            ("effect events", "GenericEffect/AddStaticMode: yours"),
            0.40,
            0.49,
        ),
        # an own end step out at the counted share on which something of yours left in
        # TMT (.09 .15 .21 .26 .30 .31 on turns 3 to 8): .594
        (
            "Rat King, Verminister",
            ("boosts", "counters placed"),
            ("tokens", "yours"),
            0.53,
            0.65,
        ),
        # an attack with four permanent cards buried: .152, a card and a life each
        (
            "Stinging Cave Crawler",
            ("card draw", "yours"),
            ("life", "yours"),
            0.13,
            0.17,
        ),
    ],
)
def test_one_trigger_has_one_rate_for_each_of_its_effects(name, one, two, low, high):
    first, second = _figure(name, *one), abs(_figure(name, *two))
    assert low < first < high
    assert 0.93 < first / second < 1.07


@pytest.mark.parametrize(
    ("name", "family", "low", "high"),
    [
        # 1.61 own turns out a seen copy, the counters 1, 2, 3 ... on them: 3.74, .95 of
        # them drawn
        ("Savanti Romero, Time's Exile", "card draw", 3.3, 3.8),
        # .573 uses a turn out: 2.23 x .573 + .573^2 x 4.59 = 2.79, .95 of them
        ("The One Ring", "card draw", 2.4, 2.9),
        # the upkeeps after it came: 1, 2, 3 ... Soldiers
        ("Assemble the Legion", "tokens", 2.35, 2.95),
    ],
)
def test_a_line_that_counts_its_own_uses_grows(name, family, low, high):
    assert low < _figure(name, family, "yours") < high


def test_a_line_grows_only_by_a_counter_it_puts_itself():
    ring = testkit.test_card("The One Ring")
    assert growing.of_line(ring, "The One Ring|0") == (1, 1)
    # its upkeep's life counts the counters another line puts: not read
    assert growing.of_line(ring, "The One Ring|2") is None


def test_a_card_that_makes_the_kind_it_asks_for_is_not_the_average_decks():
    # "It becomes a Bear. Then if you control three or more Bears, draw two cards"
    beorn = testkit.test_card("Beorn the Fierce")
    assert gates.brings_its_own("Subtype:Bear", beorn, object())


@pytest.mark.parametrize(
    ("name", "family", "unit", "low", "high"),
    [
        # adapt .632 times a seen copy, and a tenth of its 1.94 own turns out after the
        # one it came on: .826 firings (the log of MH3: .81), a token each
        ("Basking Broodscale", "tokens", "yours", 0.76, 0.89),
        # .632 firings again, a card returned at .95 x the counted share of a graveyard
        # that holds one: the log has its trigger .65 and its adapt .57
        ("Evolution Witness", "card draw", "yours", 0.34, 0.45),
        # its first trigger .220 and a tenth of 1.17 turns, .95 of a card each
        ("Exemplar of Light", "card draw", "yours", 0.29, 0.36),
    ],
)
def test_counters_on_itself_come_as_often_as_its_own_lines_put_them(
    name, family, unit, low, high
):
    assert low < _figure(name, family, unit) < high


def test_an_own_line_on_the_turn_it_came_has_a_worth():
    """Adapt on turn 2, the turn it came: menace until end of turn does nothing for a
    creature that cannot attack yet (CR 302.6), and the later turns' uses count."""
    card = testkit.test_card("Dreamdrinker Vampire")
    (part,) = ability_boost_impact.ability_boosts(card, im.LIMITED).parts
    assert 0.1 < part.value < 0.3


def test_which_lines_put_the_counters_a_trigger_waits_for():
    (tree,) = trees_for(testkit.test_card("Exemplar of Light"))
    assert fed.puts_on_it(tree, tree.units[1]) == (0,)
    assert fed.puts_on_it(tree, tree.units[0]) == ()
    # counters on another creature: no line of its own names them
    (tree,) = trees_for(testkit.test_card("Knight of Wundagore"))
    assert not any(fed.puts_on_it(tree, unit) for unit in tree.units)


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # "You gain 4 life if an opponent has more life than you", its own "if" and not
        # the first sentence's lands: .789 arrivals x 4 x .7 (counted by nobody) x .95
        ("Beza, the Bounding Spring", "life", "yours", 1.9, 2.3),
        # the same of its card: .789 x .7 x .95
        ("Beza, the Bounding Spring", "card draw", "yours", 0.47, 0.58),
        # two cards at the casts of four mana or more, no other condition asked: .198
        # uses, .25 by FIN's own noncreature spells, x 2 x .95, x 1.15 for its own share
        ("Tellah, Great Sage", "card draw", "yours", 0.50, 0.60),
        # eight mana or more, not four: twice in a thousand copies in FIN, 8 life
        ("Tellah, Great Sage", "life", "theirs", 0.014, 0.019),
    ],
)
def test_each_sentence_waits_on_its_own_condition(name, family, part, low, high):
    assert low < _figure(name, family, part) < high


def test_a_sentence_that_asks_about_the_one_before_leaves_the_gate_to_it():
    # "if you control a creature with power 4 or greater, you may draw a card. If you
    # do, discard a card"
    card = testkit.test_card("Force Away")
    (tree,) = trees_for(card)
    (link,) = [one for one in draws.card_draw_links(card) if one.route == "draw"]
    index = int(link.unit.rpartition("|")[2])
    (gate,), _whole = gates.unit_gates(card, tree, index, link)
    assert gate.kind.endswith("Power:GE:4")


def test_each_opponent_brings_an_opponents_event():
    def often(row, board, *, once=False):
        return how_often.sides(row, board, 5, once=once)

    for row in ("theirs:creature", how_often.THEIR_LAND, "their_creature_leaves"):
        one, three = often(row, im.LIMITED), often(row, im.COMMANDER)
        scale = [now / was for now, was in zip(three, one, strict=True) if was]
        if row != how_often.THEIR_LAND:  # a land drop is the board's own timing
            assert scale == pytest.approx([im.COMMANDER.opponents] * len(scale))
    # any player's: yours once, theirs from each
    mine, theirs, both = (
        sum(often(f"{who}:creature", im.COMMANDER)) for who in ("cast", "theirs", "any")
    )
    assert both == pytest.approx(mine + theirs)
    # once a turn, on each opponent's own turn, and once at most on yours
    own, after = often("theirs:all", im.COMMANDER, once=True)
    assert own <= 1 < after <= im.COMMANDER.opponents
    # what they aim at you they share among the players
    aimed_at = [often(how_often.THEY_AIM, b) for b in (im.LIMITED, im.COMMANDER)]
    assert aimed_at[0] == aimed_at[1]


def test_a_card_that_gives_itself_up_goes_off_once_whoever_brings_it():
    """Standstill: "When a player casts a spell, sacrifice this enchantment. If you do,
    each of that player's opponents draws three cards": three at most a copy cast, .817
    of those seen, and the first spell of four players nearly always comes."""
    got = [
        draw_impact.cards_gained(testkit.test_card("Standstill"), board)
        for board in (replace(im.COMMANDER, opponents=1), im.COMMANDER)
    ]
    assert got[0] < got[1] < 0.817 * 3 * 0.95


def test_the_rest_of_an_arm_a_file_counts_taps_at_the_rest():
    """Shackle Slinger: "If it's tapped, put a stun counter on it. Otherwise, tap it":
    .317 second spells a seen copy, .42 of the creatures tapped already."""
    got = tap_impact.permanents_tapped(testkit.test_card("Shackle Slinger"), im.LIMITED)
    assert 0.16 < got.tapped < 0.21
    assert 0.12 < got.kept < 0.15


@pytest.mark.parametrize(
    ("name", "family", "part", "low", "high"),
    [
        # "at the beginning of your second main phase, if this creature is tapped": the
        # 1.94 own turns after the one it comes on, .42 of them with an attack, .95 of a
        # card (the log of DSK: .83 firings a seen copy)
        ("House Cartographer", "card draw", "yours", 0.70, 0.85),
        # the same of 1.17 turns, two life each
        ("Cautious Survivor", "life", "yours", 0.84, 1.03),
        # the top card is a land, read once: .814 x .95 x (.425 + .25 x .575)
        ("Traveling Botanist", "card draw", "yours", 0.40, 0.48),
    ],
)
def test_a_share_is_taken_once_and_never_on_a_turn_it_cannot_attack(
    name, family, part, low, high
):
    assert low < _figure(name, family, part) < high
