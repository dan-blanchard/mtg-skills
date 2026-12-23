"""Before the ramp lanes become labels: the mana and land clauses phase parks
(ADR-0070's amendment "before the ramp lanes become labels: the parked mana and
land clauses"). Real cards (ADR-0056) through the public entries
(``card_mana_links``, ``mana_made``), each worked by hand from its oracle text
and the board's inputs within a two-sided range, and beside each shape a card
that must not gain a link. The literal hand values are Commander's."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import mana
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
)
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import UNCOUNTED, mana_made
from mtg_utils._card_ir.clause_grammar import parked_mana, parked_token_count
from mtg_utils._card_ir.parked_marks import ParkedTokens
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005


def _cast_once(mana_value: float, board, stays: str) -> float:
    """One use as each seen copy of a card of ``mana_value`` arrives, in the
    games that reach that turn (``Board.arrival`` by the card's class, times
    ``Board.reaches``)."""
    return sum(
        share * board.reaches[turn]
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
    )


# ── A. "Add <mana>" as the ability's own instruction (CR 106.3) ───────────────


def test_a_parked_add_of_one_mana_is_a_link():
    """Benthic Explorers: "{T}, Untap a tapped land an opponent controls: Add
    one mana of any type that land could produce." Phase parks the add
    (``unparsed_verb_arguments``); the clause grammar reads one mana, so the
    card has one mana link, its tap ability's, which it lacked."""
    (link,) = card_mana_links(test_card("Benthic Explorers"))
    assert (link.kind, link.verb, link.whose, link.amount, link.counted) == (
        "mana",
        "Unimplemented",
        "yours",
        1,
        False,
    )
    assert (link.tap, link.repeatable, link.colors, link.restricted) == (
        True,
        True,
        None,
        "",
    )


def test_a_parked_add_of_a_counted_amount_is_counted():
    """Kyren Toy: "{T}, Remove X charge counters from this artifact: Add an
    amount of {C} equal to X plus one." An X: counted, no amount."""
    links = [
        link
        for link in card_mana_links(test_card("Kyren Toy"))
        if link.verb == "Unimplemented"
    ]
    assert [(link.amount, link.counted) for link in links] == [(None, True)]


def test_a_parked_granted_add_is_the_holders():
    """Katilda, Dawnhart Prime: "Human creatures you control have '{T}: Add one
    mana of any of this creature's colors.'" The granted add is one mana a
    use, your Humans' (a granted ability counts once: ``unpriced`` "an ability
    on another permanent or a token"). It had no link."""
    (link,) = card_mana_links(test_card("Katilda, Dawnhart Prime"))
    assert (link.delivery, link.amount, link.whose) == (
        "granted:activated",
        1,
        "yours",
    )
    assert link.unpriced == ("an ability on another permanent or a token",)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_parked_counted_add_counts_once_as_the_card_arrives(board):
    """Charmed Pendant ({4}, an artifact): "{T}, Mill a card: For each colored
    mana symbol in the milled card's mana cost, add one mana of that color."
    A count the board does not carry (:data:`UNCOUNTED`), so the link counts
    once (``unpriced``: "an amount counted off the board"), as each seen copy
    arrives: 0.8340 (before the hold's level; repinned after slice H) on Commander. It read 0."""
    card = test_card("Charmed Pendant")
    (link,) = card_mana_links(card)
    assert (link.amount, link.counted, link.tap) == (None, True, True)
    hand = UNCOUNTED * _cast_once(4, board, "rock")
    if board is COMMANDER:
        assert hand == pytest.approx(
            0.645, rel=WITHIN
        )  # repinned: hold's level (slice H)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


# ── C. Another subject adds ───────────────────────────────────────────────────


def test_a_parked_add_by_a_player_of_your_choice_is_chosen():
    """Victory Chimes: "{T}: A player of your choice adds {C}." The parked add
    is written as phase's own ``Mana`` (``misparsed_shapes``: ``Colorless``,
    recipient ``Player``), so the typed read takes it: the controller picks
    who adds it, ``either``, ``chosen``."""
    # (its untap in the other players' steps makes the same mana again: ``their_turn``)
    links = card_mana_links(test_card("Victory Chimes"))
    (link,) = [one for one in links if not one.their_turn]
    assert (link.verb, link.whose, link.chosen, link.amount, link.tap) == (
        "Mana",
        "either",
        True,
        1,
        True,
    )


def test_an_instead_upgrade_of_another_add_gains_no_link():
    """Snowfall: "Whenever an Island is tapped for mana, its controller may add
    an additional {U}. If that Island is snow, its controller may add an
    additional {U}{U} instead." The parked "instead" is an outcome of the
    typed add (CR 614.1a), not a second add: the card keeps its one link."""
    links = card_mana_links(test_card("Snowfall"))
    assert [(link.verb, link.amount) for link in links] == [("Mana", 1)]


def test_a_mana_recolouring_replacement_gains_no_link():
    """False Dawn: "Until end of turn, spells and abilities you control that
    would add colored mana instead add that much white mana" — it adds no mana
    of its own."""
    assert card_mana_links(test_card("False Dawn")) == ()


# ── B. A mana token a parked clause makes (CR 111.2) ──────────────────────────


def test_a_parked_powerstone_under_a_stated_condition():
    """Visions of Phyrexia: "At the beginning of your end step, if you didn't
    play a card from exile this turn, create a tapped Powerstone token." The
    recovery stage's ``make_token`` reading names the Powerstone (CR
    111.10h); its condition is the recovery stage's mark ("a condition")."""
    (link,) = card_mana_links(test_card("Visions of Phyrexia"))
    assert (link.kind, link.verb, link.amount, link.tapped, link.conditional) == (
        "token",
        "Powerstone",
        1,
        True,
        True,
    )
    assert link.whose == "yours"


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_parked_treasure_count_is_counted(board):
    """Reckless Endeavor ({5}{R}{R}, a sorcery): "Roll two d12 and choose one
    result. Reckless Endeavor deals damage equal to that result to each
    creature. Then create a number of Treasure tokens equal to the other
    result." A count the board does not carry: one Treasure a cast
    (:data:`UNCOUNTED`), in the share of games each seen copy is cast: 0.7880 (before the hold's level; repinned after slice H)
    on Commander. It read 0."""
    card = test_card("Reckless Endeavor")
    (link,) = card_mana_links(card)
    assert (link.verb, link.amount, link.counted, link.whose) == (
        "Treasure",
        None,
        True,
        "yours",
    )
    hand = UNCOUNTED * _cast_once(7, board, "spell")
    if board is COMMANDER:
        assert hand == pytest.approx(
            0.6446, rel=WITHIN
        )  # repinned: hold's level (slice H)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


def test_a_parked_treasure_another_player_creates_is_theirs():
    """Erestor of the Council: "each opponent who voted for a choice you voted
    for creates a Treasure token" — theirs (CR 111.2)."""
    links = [
        link
        for link in card_mana_links(test_card("Erestor of the Council"))
        if link.verb == "Treasure"
    ]
    assert [link.whose for link in links] == ["theirs"]


# invariant: road-parser took a closed line's case out; the rest holds on the base
@pytest.mark.parametrize(
    "name",
    [
        # "If you rolled 6 or higher, instead create that token and a Treasure
        # token": an outcome of the typed Robot creation, not read here
        "Mr. House, President and CEO",
        # "They perpetually gain 'When you cast this spell, create a Treasure
        # token …'": the creation is the granted ability's
        "Racketeer Boss",
        # "Whenever ~ attacks, create a Treasure token for each creature that
        # crewed it this turn": Luxurious Locomotive, typed now (road-parser)
    ],
)
def test_parked_treasure_shapes_left_gain_no_token_link(name):
    assert not [
        link for link in card_mana_links(test_card(name)) if link.verb == "Treasure"
    ]


# ── The clause grammar's two readers ──────────────────────────────────────────


@pytest.mark.parametrize(
    ("clause", "read"),
    [
        ("Add {U} or {C}{U}", (1, "you")),
        ("add {C}{C} at the beginning of your next main phase", (2, "you")),
        ("Add one mana of a chosen color", (1, "you")),
        ("Add {2}", (2, "you")),
        # a player named before the instruction's comma is not its subject
        (
            "For each artifact or creature card in target opponent's graveyard, add {C}",
            (None, "you"),
        ),
        ("A player of your choice adds {C}", (1, "chosen")),
        ("lose all unspent mana and you add the mana lost this way", (None, "you")),
        # the subject forms no card on the bulk parks: read at this level
        ("target player adds {C}{C}", (2, "chosen")),
        ("each player adds {R}{R}{R}", (3, "each")),
        ("each opponent adds {G}", (1, "opponents")),
        ("an opponent adds {C}", (1, "opponents")),
        ("its controller adds {G}", (1, "its controller")),
        # a player the clause alone cannot place: no add, never the card's own
        ("that player adds {R}", None),
        ("they add {B}", None),
        # half-matches: the object names no mana
        ("Add three to the result, then pay {2}", None),
        ("add a +1/+1 counter for each {G} spent", None),
        ("Roll a d20 and add the total mana value of those cards", None),
        # reminder text and a quoted ability are not the clause's add
        ("Draw a card (then you add {U}{U}{B}.)", None),
        (
            'it perpetually gains "Whenever ~ is tapped for mana, add an additional {G}."',
            None,
        ),
        ("its controller may add an additional {U}{U} instead", None),
        # an add that replaces another is that add's outcome (CR 614.1a)
        ("If that land is snow, add {C}{C} instead", None),
        ("Spend this mana only to pay cumulative upkeep costs", None),
    ],
)
def test_parked_mana_reads_the_add(clause, read):
    got = parked_mana(clause)
    assert (None if got is None else (got.amount, got.who)) == read


@pytest.mark.parametrize(
    ("who", "whose", "chosen", "yours"),
    [
        ("you", "yours", False, True),
        ("chosen", "either", True, True),
        # every player's, yours at your own share (the owner's boundary (4))
        ("each", "each", False, True),
        # another player's mana is not yours
        ("opponents", "theirs", False, False),
    ],
)
def test_a_parked_adds_side_follows_its_subject(who, whose, chosen, yours):
    """The side of each subject the reader names, by the family's own words
    (``_WHOSE``) and its reading of whose mana counts (``counts_as_yours``):
    no card on the bulk parks an "each player" or "an opponent" add."""
    side = mana._PARKED_ADDERS[who]
    assert (mana._WHOSE[side], side == "chosen") == (whose, chosen)
    link = replace(
        card_mana_links(test_card("Victory Chimes"))[0],
        whose=mana._WHOSE[side],
        chosen=side == "chosen",
    )
    assert mana.counts_as_yours(link) is yours


def test_a_named_opponents_graveyard_keeps_the_add_yours():
    """Spoils of Evil: "For each artifact or creature card in target
    opponent's graveyard, add {C}." The opponent names what is counted; the
    add is the instruction's own: yours."""
    (link,) = card_mana_links(test_card("Spoils of Evil"))
    assert (link.whose, link.chosen, link.counted) == ("yours", False, True)


@pytest.mark.parametrize(
    ("clause", "read"),
    [
        ("create two Treasure tokens", (2, False)),
        ("create a tapped Powerstone token", (1, True)),
        ("create a number of Treasure tokens equal to the other result", (None, False)),
        ("Create a tapped Treasure token for each even result", (None, True)),
        (
            "If you rolled 6 or higher, instead create that token and a Treasure token",
            None,
        ),
        (
            'They perpetually gain "When you cast this spell, create a Treasure token."',
            None,
        ),
    ],
)
def test_parked_token_count_reads_the_creation(clause, read):
    got = parked_token_count(clause)
    assert (None if got is None else (got.count, got.tapped)) == read


def test_runaway_growth_and_wild_growth_differ_by_phases_parked_text():
    """Both say "Whenever enchanted land is tapped for mana, its controller
    adds an additional …". Wild Growth's add is typed with phase's
    ``ParentTargetController``: the enchanted land's controller, ``either`` and
    ``chosen`` (``reads.object_controller_side``). Runaway Growth's is parked,
    and phase's parked clause begins at "add an additional amount of {G}" (its
    subject cut off), so the reader sees the instruction's own add: ``yours``.
    The same number either way (``counts_as_yours``); a reader that saw "its
    controller" would read it as Wild Growth's."""
    (wild,) = card_mana_links(test_card("Wild Growth"))
    (runaway,) = card_mana_links(test_card("Runaway Growth"))
    assert (wild.whose, wild.chosen) == ("either", True)
    assert (runaway.whose, runaway.chosen) == ("yours", False)
    assert mana.counts_as_yours(wild)
    assert mana.counts_as_yours(runaway)


# invariant: road-parser took a closed line's case out; the rest holds on the base
@pytest.mark.parametrize(
    ("name", "opens", "tokens"),
    [
        # "if you didn't play a card from exile this turn, create a tapped
        # Powerstone token"
        ("Visions of Phyrexia", False, ParkedTokens(1, tapped=True)),
        # Luxurious Locomotive is no longer parked: its line is typed (road-parser)
    ],
)
def test_a_parked_creation_carries_both_recovery_passes_marks(name, opens, tokens):
    """The recovery stage's two passes over a parked creation keep each
    other's marks: ``_with_parked_facts`` writes ``opens_on_event`` (and its
    other fields), ``mark_parked_adds`` writes ``parked_tokens`` after it with
    ``replace``, no field of the other's touched."""
    (node,) = [
        c
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for c in unit.effects
        if c.recovered_by == "make_token"
    ]
    assert (node.opens_on_event, node.parked_tokens) == (opens, tokens)
