"""The blocked rows of the token table (ADR-0070's amendment "the blocked rows of the
token table: the record fixes that release them"): each record fix read on a real card
of the row it releases, and each card's numbers through the public entry on the real
boards, inside a two-sided range around the value it read before the fix (no number of
the row's cards moves: the row read the ruled reading already). A number of another
card that moves is worked by hand from the card's text and the boards' inputs; where a
piece is the number's own, the comment says so.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import deaths, opened
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    bodies,
    impact,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The boards without a card's own counts: these are worked by hand from its kind's.
KINDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


def _token_records(name: str) -> list[tm.Terms]:
    """The terms record at each instruction of the card that makes creature
    tokens of yours, on the controller's share."""
    out = []
    for tree in trees_for(test_card(name)):
        for unit in tree.units:
            for _c, node in deaths.instructions(unit.effects):
                if deaths.makes_creature_tokens(tree, unit, node):
                    found = tm.site(tree, node)
                    assert found is not None
                    out.append(tm.resolved(found.record, "you"))
    return out


# ── L1t: a spell's first-clause "unless" gates its own sentence ────────────────


def test_a_first_clause_unless_stops_at_its_sentence():
    name = "Abstruse Interference"
    # "Counter target spell unless its controller pays {1}. You create a 1/1
    # colorless Eldrazi Scion creature token." (the ruling: "You get the
    # Eldrazi Scion even if the controller of the spell pays {1}"): the
    # token's record holds no "unless" (CR 118.12a binds it to its own "[do
    # something]"; WHERE-PUT: a condition gates its own sentence)
    (record,) = _token_records(name)
    assert record.decides == ()
    (link,) = card_body_links(test_card(name))
    assert link.opponent_decides is False


def test_the_counter_keeps_its_unless():
    # the counter itself still waits on the payment
    (tree,) = trees_for(test_card("Abstruse Interference"))
    tt = tm.terms(tree)
    key = tm.TermsKey(tree.name, "ability", 0, ("effect",))
    (decider,) = tt[key].decides
    assert (decider.how, decider.who, decider.carried) == (
        "unless",
        "target_controller",
        False,
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        ("limited", 0.7628),
        ("brawl", 0.5950),  # repinned: hold's level (slice H)
        ("commander", 0.6816),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
)
def test_the_l1t_cards_keep_their_token_count(board, hand):
    name = "Abstruse Interference"
    # one token on the cast (main's reading, the number's own share of games
    # that cast the spell), not 0.70 of it (0.5998 on Commander)
    assert bodies(test_card(name), KINDS[board]) == pytest.approx(hand, abs=0.002)


# ── L1u: a made token's own "unless" is not the trigger's ──────────────────────


def test_the_tokens_own_unless_is_no_decider_of_its_making():
    # "When this creature enters, create a 1/1 blue Wizard creature token with
    # "{1}, Sacrifice this token: Counter target noncreature spell unless its
    # controller pays {1}."": the token is made every time; the "unless" is
    # the token's own ability's (a misparsed_shapes row moves it off the
    # trigger)
    (record,) = _token_records("Mage's Attendant")
    assert record.decides == ()
    (link,) = card_body_links(test_card("Mage's Attendant"))
    assert link.opponent_decides is False


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        ("limited", 0.8398),  # from the code
        ("brawl", 0.654),  # repinned: hold's level (slice H)
        ("commander", 0.6852),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
)
def test_mages_attendant_keeps_its_token_count(board, hand):
    # one token as the card enters (main's reading, the number's own share of
    # games it is cast in), not 0.70 of it (0.6309 on Commander)
    card = test_card("Mage's Attendant")
    assert bodies(card, KINDS[board]) == pytest.approx(hand, abs=0.002)


# ── L1v: a mandatory instruction that gives up the card itself ────────────────


@pytest.mark.parametrize(
    "name",
    [
        # "exile Liliana, Heretical Healer, then return her to the battlefield
        # transformed under her owner's control. If you do, create a 2/2 black
        # Zombie creature token.": the return, after the exile that gave the
        # card up in its sentence
        "Liliana, Heretical Healer",
        # "At the beginning of your end step, if this creature attacked this
        # turn, return it to its owner's hand. If you do, create ...": an "it"
        # the anaphora walk places nowhere, the card itself
        "Riders of the Mark",
    ],
)
def test_the_card_given_up_is_named(name):
    (record,) = _token_records(name)
    after = record.after
    assert after is not None
    assert (after.relation, after.waits_on, after.what) == (
        "did",
        "mandatory",
        ("the_card",),
    )
    assert tm.paid_mandatory(after)


def test_the_exile_before_the_return_is_the_cards_own_payment():
    # "exile Liliana, Heretical Healer, then return her ...": the exile, which
    # the return's "if you do" reaches through its sentence, gives up the
    # card itself
    (tree,) = [
        t
        for t in trees_for(test_card("Liliana, Heretical Healer"))
        if t.name == "Liliana, Heretical Healer"
    ]
    tt = tm.terms(tree)
    key = tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect"))
    assert tt.payments[key].what == "the_card"


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # main's readings (the Zombie and Riders' Soldiers, no condition from
        # the "if you do"; Riders keeps its intervening "if this creature
        # attacked this turn" at the one condition value)
        # until she turns over: one Zombie a turning (R2E.walker.e8), .32 of the copies
        # HIGH: the Zombie comes after she returns turned, one a turning; logged .433
        ("Liliana, Heretical Healer", "limited", 0.4914),
        (
            "Liliana, Heretical Healer",
            "brawl",
            0.2347,  # until she turns over, once (R2E.walker.e8)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Liliana, Heretical Healer",
            "commander",
            0.5246,
        ),  # until she turns over, once (R2E.walker.e8)
        (
            "Riders of the Mark",
            "limited",
            0.4571,
        ),  # affinity for Humans  ; from the code
        (
            "Riders of the Mark",
            "brawl",
            0.2575,  # repinned: affinity for Humans (owed-last)
        ),  # repinned: Brawl length 8.225 (slice L)
        ("Riders of the Mark", "commander", 0.3402),  # repinned: hold's level (slice H)
    ],
)
def test_the_l1v_cards_keep_their_token_count(name, board, hand):
    assert bodies(test_card(name), KINDS[board]) == pytest.approx(hand, abs=0.002)


# ── L1x: an "if you do" after up to N targets waits on a free option ─────────


def test_an_up_to_target_is_the_controllers_free_option():
    # "At the beginning of your end step, exile up to one target creature
    # card from an opponent's graveyard. If you do, create a token that's a
    # copy of this creature.": phase types the "up to" as the wrapper's
    # ``multi_target`` from 0; how many targets is the controller's choice
    # (CR 601.2c, 603.3d), a free option (G62: no condition)
    (record,) = _token_records("Uchuulon")
    after = record.after
    assert after is not None
    assert (after.waits_on, after.decider, after.what) == ("free_option", "you", ())
    assert tm.free_choice(after)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        ("limited", 1.9446),  # from the code
        ("brawl", 1.7568),  # repinned: hold's level (slice H)
        ("commander", 1.8299),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
)
def test_uchuulon_keeps_its_token_count(board, hand, monkeypatch):
    # its maker line is OPEN (``data/open_lines.json``: the "if you do" is carried by
    # no link), so the link's reading is asked with no line taken out
    monkeypatch.setattr(opened, "open_rows", dict)
    # main's reading: a copy every end step at the token count's own rate, no
    # condition and no count-once word (the owner's decisions of 2026-12-08:
    # no count-once reason beyond "a condition" in the token count); the
    # condition value would read 1.8045 on Commander
    assert bodies(test_card("Uchuulon"), KINDS[board]) == pytest.approx(hand, abs=0.002)


# ── L1y, L1my, L1aa: an "if you don't" after an option under its own condition ─


@pytest.mark.parametrize("name", ["Fishing Gear", "Springheart Nantuko"])
def test_the_decline_arm_holds_no_condition_of_the_option(name):
    # "If it's a permanent card, you may put it onto the battlefield under
    # your control. If you don't, create a 1/1 blue Fish creature token."
    # (Fishing Gear); "you may pay {1}{G} if this permanent is attached to a
    # creature you control. (...) If you didn't create a token this way,
    # create a 1/1 green Insect creature token." (Springheart Nantuko): where
    # the option's condition fails the arm happens, so the condition is not
    # carried onto it (WHERE-PUT)
    records = _token_records(name)
    arm = records[-1]
    assert arm.conditions == ()
    after = arm.after
    assert after is not None
    assert (after.relation, after.waits_on) == ("did_not", "conditional_option")


def test_a_free_options_decline_is_no_condition():
    # Fishing Gear's option (put the card onto the battlefield) gives nothing
    # up: a free decline (FREE-DECLINE)
    tree = trees_for(test_card("Fishing Gear"))[0]
    found = [
        tm.site(tree, node)
        for unit in tree.units
        for _c, node in deaths.instructions(unit.effects)
        if deaths.makes_creature_tokens(tree, unit, node)
    ]
    (fish,) = found
    assert fish is not None
    assert tm.free_conditional_option(fish, fish.record.after)
    assert not tm.after_is_condition(fish)


def test_a_payments_decline_is_held():
    # Springheart Nantuko's option is a payment of {1}{G}: the record's view
    # reads its decline as a condition, as after a payment under no
    # condition; L1y holds the card at its reading before (a question for
    # the coordinator)
    (tree,) = trees_for(test_card("Springheart Nantuko"))[:1]
    found = [
        tm.site(tree, node)
        for unit in tree.units
        for _c, node in deaths.instructions(unit.effects)
        if deaths.makes_creature_tokens(tree, unit, node)
    ]
    insect = found[-1]
    assert insect is not None
    assert tm.after_is_condition(insect)
    (link,) = card_body_links(test_card("Springheart Nantuko"))
    assert link.conditional is False


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # main's readings: Fishing Gear's Fish under its carrier word (G73),
        # Rulik Mons's Goblin and Springheart Nantuko's Insect whole
        ("Fishing Gear", "limited", 0.5987),
        (
            "Fishing Gear",
            "brawl",
            0.3804,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        ("Fishing Gear", "commander", 0.6075),  # repinned: hold's level (slice H)
        ("Springheart Nantuko", "limited", 1.2493),  # from the code
        (
            "Springheart Nantuko",
            "brawl",
            1.1958,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Springheart Nantuko",
            "commander",
            1.0070,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_the_l1y_cards_keep_their_token_count(name, board, hand):
    assert bodies(test_card(name), KINDS[board]) == pytest.approx(hand, abs=0.002)


# ── L1eg: the card that died, given up from the graveyard ─────────────────────


def test_the_dying_creatures_card_is_the_events_object():
    # "Whenever another nontoken creature you control dies, exile it. If you
    # do, create a token that's a copy of that creature": the exile gives up
    # the card the trigger's event put into the graveyard, there whenever the
    # trigger resolves (G105; CR 700.4), priced as the trigger's own object
    (record,) = _token_records("Hofri Ghostforge")
    after = record.after
    assert after is not None
    assert (after.waits_on, after.what) == ("mandatory", ("event_object",))
    assert tm.paid_mandatory(after)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # repinned (packet bodies-2): "another nontoken creature": that kind's share
        ("limited", 0.5841),  # from the code
        ("brawl", 0.2194),
        ("commander", 0.5486),
    ],  # repinned: Brawl length 8.225 (slice L)
)
def test_hofri_keeps_its_token_count(board, hand):
    # main's reading, G105: no condition (0.602 on Commander at the condition
    # value under the token count's stated rate)
    card = test_card("Hofri Ghostforge")
    assert bodies(card, KINDS[board]) == pytest.approx(hand, abs=0.002)


@pytest.mark.parametrize(
    ("board", "theirs", "yours"),
    [
        ("limited", 0.6102, 0.6850),
        (
            "brawl",
            0.3941,
            0.4584,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)  ; repinned: hold's level (slice H)
        ("commander", 0.6861, 0.5990),  # repinned: hold's level (slice H)
    ],
)
def test_any_number_untargeted_stays_mandatory(board, theirs, yours):
    # "II — Tap any number of untapped artifacts you control. When you do,
    # this Saga deals that much damage to target creature or planeswalker."
    # (Yotia Declares War): "any number" chooses no target, so the "when you
    # do" still waits on a mandatory instruction (G47: no condition), main's
    # removal numbers; read as an up-to choice it would read the condition
    # value (0.5156 / 0.4502 on Commander)
    card = test_card("Yotia Declares War")
    assert impact(card, KINDS[board], "theirs")[0] == pytest.approx(theirs, abs=0.002)
    assert impact(card, KINDS[board], "yours")[0] == pytest.approx(yours, abs=0.002)
