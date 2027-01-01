"""Before the ramp lanes become labels: three small gaps in the mana family's
links (ADR-0070's amendment "before the ramp lanes become labels: three small
link gaps"). Real cards (ADR-0056) through the public entries
(``card_mana_links``, ``mana_made``), each worked by hand from its oracle text
and the board's inputs within a two-sided range, and beside each gap a card
that must not gain a link. The literal hand values are Commander's."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
)
from mtg_utils._analysis.links.mana import _holder_whose, card_mana_links
from mtg_utils._analysis.links.mana_impact import counted_links, link_mana, mana_made
from mtg_utils._analysis.links.turn_events import at_least
from mtg_utils._card_ir.crosswalk.reads import (
    control_of_its_target,
    iter_static_defs,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005


def _cast_once(mana_value: float, board, stays: str) -> float:
    """One use as each seen copy of a card of ``mana_value`` arrives, in the
    games that reach that turn: the arrival table's share of seen copies cast
    on each of your turns (``Board.arrival``, by the card's class) times the
    share of games that reach it (``Board.reaches``)."""
    return sum(
        share * board.reaches[turn]
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
    )


# ── (ii) a Treasure made by a creature you have taken control of ──────────────
# CR 603.3a: "A triggered ability is controlled by the player who controlled
# its source at the time it triggered"; CR 111.2: "The player who creates a
# token is its owner."


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_treasure_a_stolen_creature_makes_is_yours(board):
    """Furnace Reins ({2}{R}, a sorcery): "Gain control of target creature
    until end of turn. Untap that creature. Until end of turn, it gains haste
    and 'Whenever this creature deals combat damage to a player or battle,
    create a Treasure token.'" The creature is yours for as long as its
    granted trigger lasts, so the Treasure is yours (it read ``either``: the
    target's side). A granted trigger counts once (``unpriced``: "an ability
    on another permanent or a token"), as the spell is cast, where a creature of
    yours hits a player that turn: one Treasure, one mana (CR 111.10a), .6816 casts
    a seen copy on Commander and .43 of those turns. It read 0, then every cast."""
    card = test_card("Furnace Reins")
    (link,) = card_mana_links(card)
    assert (link.kind, link.whose, link.verb, link.repeatable) == (
        "token",
        "yours",
        "Treasure",
        False,
    )
    assert link.unpriced == ("an ability on another permanent or a token",)
    casts = board.arrival.turns(3, board.reaches, arrival_class("spell"))
    hand = sum(
        share * board.reaches[turn] * at_least("hits_player", 1, turn)
        for turn, share in casts
    )
    if board is COMMANDER:
        assert hand == pytest.approx(0.2911, rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


def test_a_treasure_an_opponents_creature_makes_while_yours_is_yours():
    """Grilka, Widowed Warrior: "When Grilka enters, gain control of target
    creature an opponent controls until end of turn. Untap it. Until end of
    turn, it gains trample, haste, and 'Whenever this creature deals combat
    damage to a player, create that many tapped Treasure tokens.'" The
    target is an opponent's, the control and the grant both end this turn:
    yours (it read ``theirs``), its count the damage dealt (no amount)."""
    (link,) = card_mana_links(test_card("Grilka, Widowed Warrior"))
    assert (link.kind, link.whose, link.amount, link.tapped) == (
        "token",
        "yours",
        None,
        True,
    )


def test_a_treasure_an_opponents_permanent_keeps_stays_theirs():
    """Kitesail Larcenist: "for each player, choose up to one other target
    artifact or creature that player controls. For as long as this creature
    remains on the battlefield, the chosen permanents become Treasure
    artifacts with '{T}, Sacrifice this artifact: Add one mana of any color'
    and lose all other abilities." No control changes hands: a permanent an
    opponent controls keeps its mana for that opponent (``either``, not
    counted), and the card makes no mana of its own."""
    card = test_card("Kitesail Larcenist")
    assert {link.whose for link in card_mana_links(card)} == {"either"}
    assert counted_links(card) == []
    assert mana_made(card, COMMANDER) == 0.0


def _steal(name: str):
    """The card's tree, its one unit that gains control of its first target
    (``reads.control_of_its_target``), and that control's duration."""
    (found,) = [
        (tree, unit, control)
        for tree in trees_for(test_card(name))
        for unit in tree.units
        if (control := control_of_its_target(unit)) is not None
    ]
    return found


def test_the_control_read_says_how_long_the_control_lasts():
    """``reads.control_of_its_target`` gives the duration the steal's text
    states (CR 611.2a: none stated lasts the game, ``""``). Furnace Reins:
    "Gain control of target creature until end of turn." Slave of Bolas:
    "Gain control of target creature." (for good). Orcish Squatters: "you
    may gain control of target land defending player controls for as long
    as you control this creature." Kitesail Larcenist gains no control."""
    assert _steal("Furnace Reins")[2] == "UntilEndOfTurn"
    assert _steal("Slave of Bolas")[2] == ""
    assert _steal("Orcish Squatters")[2] == "WhileControllingHost"
    assert not any(
        control_of_its_target(unit) is not None
        for tree in trees_for(test_card("Kitesail Larcenist"))
        for unit in tree.units
    )


def test_a_grant_outlasting_the_steal_keeps_the_targets_side():
    """The holder is yours only while you control it (CR 603.3a). No card of
    the bulk steals until end of turn and grants for longer, so the comparison
    is pinned on the two durations the bulk holds, on real cards' holders:
    Furnace Reins' until-end-of-turn steal is yours with a grant ending this
    turn and the target's side (a creature of no side, ``either``) with a
    lasting one; Slave of Bolas's steal for good ("Gain control of target
    creature. ... It gains haste until end of turn.") is yours either way."""
    for name, short, lasting in (
        ("Furnace Reins", "yours", "either"),
        ("Slave of Bolas", "yours", "yours"),
    ):
        tree, unit, _control = _steal(name)
        (holder,) = [
            sdef.affected
            for sdef in iter_static_defs(unit.node)
            if tag_of(sdef.affected) == "ParentTarget"
        ]
        assert _holder_whose(tree, unit, holder, lasting=False) == short, name
        assert _holder_whose(tree, unit, holder, lasting=True) == lasting, name


# ── (iii) a replacement that makes Treasures ───────────────────────────────────
# CR 614.1a: "Effects that use the word 'instead' are replacement effects."


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_replacement_that_adds_a_treasure_is_a_link(board):
    """Xorn ({2}{R}, a creature): "If you would create one or more Treasure
    tokens, instead create those tokens plus an additional Treasure token."
    One Treasure a replaced creation, yours (``token_owner_scope`` You). A
    replacement's delivery has no rate the board reads, so it counts once
    (``unpriced``: "the delivery replacement"), and the record holds the
    replacement's watched kind as a condition: the one condition value 0.70
    times one mana in the share of games each seen copy is cast: 0.6309 (before the hold's level; repinned after slice H) on
    Commander. It had no link."""
    card = test_card("Xorn")
    (link,) = card_mana_links(card)
    assert (link.kind, link.whose, link.verb, link.delivery, link.amount) == (
        "token",
        "yours",
        "Treasure",
        "replacement",
        1,
    )
    assert link.unpriced == ("a condition", "the delivery replacement")
    hand = board.conditional * 1 * _cast_once(3, board, "creature")
    if board is COMMANDER:
        assert hand == pytest.approx(
            0.4796, rel=WITHIN
        )  # repinned: hold's level (slice H)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


def test_a_replacement_that_adds_a_treasure_to_another_kind_is_a_link():
    """Bilbo, Fellow Conspirator: "If you would create a Food token, instead
    create a Food token and a Treasure token." The Treasure is the link; the
    Food is no mana."""
    links = card_mana_links(test_card("Bilbo, Fellow Conspirator"))
    assert [(link.kind, link.verb, link.whose, link.delivery) for link in links] == [
        ("token", "Treasure", "yours", "replacement")
    ]


def test_a_replacement_beside_the_cards_own_treasure_never_lowers_it():
    """Jolene, the Plunder Queen: "Whenever a player attacks one or more of
    your opponents, that attacking player creates a Treasure token." and
    Xorn's replacement, "If you would create one or more Treasure tokens,
    instead create those tokens plus an additional Treasure token." The
    replacement works with her trigger's Treasures, never in their place
    (the coordinator's G174): a replacement with no rate for its event is
    the card's alternative, as a trigger on an unrated event is
    (``mana._alternative_key``, read by ``impact.sum_key``), so the card reads the better of its two links,
    her trigger's 0.8831 on Commander, not the replacement's 0.6182 (what it
    read when the replacement stood as the face's main effect). Both added,
    about two Treasures an attack, is not built (the amendment's known
    wrong)."""
    card = test_card("Jolene, the Plunder Queen")
    links = counted_links(card)
    assert sorted(link.delivery for link in links) == [
        "replacement",
        "triggered:attacks",
    ]
    best = max(link_mana(link, card, COMMANDER) for link in links)
    assert best == pytest.approx(0.6269, rel=WITHIN)  # repinned: hold's level (slice H)
    assert mana_made(card, COMMANDER) == pytest.approx(best, rel=WITHIN)


@pytest.mark.parametrize("name", ["Chatterfang, Squirrel General", "Doubling Season"])
def test_a_replacement_that_makes_no_mana_token_has_no_link(name):
    """Chatterfang, Squirrel General ("If one or more tokens would be created
    under your control, those tokens plus that many 1/1 green Squirrel
    creature tokens are created instead") adds Squirrels, Doubling Season
    ("If an effect would create one or more tokens under your control, it
    creates twice that many of those tokens instead") multiplies: neither
    makes a mana token of its own, so neither has a link."""
    assert card_mana_links(test_card(name)) == ()


# ── (iv) firebending on a Vehicle, and firebending handed out ─────────────────
# CR 702.189a: "Firebending N" means "Whenever this creature attacks, add N
# {R}. Until end of combat, you don't lose this mana as steps and phases end."


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_firebending_handed_out_is_a_link(board):
    """Sozin's Comet ({3}{R}{R}, a sorcery): "Each creature you control gains
    firebending 5 until end of turn." The granted keyword's mana is yours
    (CR 113.10: an effect that adds an ability says the object "gains" it),
    five red that lasts until end of combat. A granted trigger counts once,
    as the spell is cast: five mana in the share of games each seen copy is
    cast: 4.0864 (before the hold's level; repinned after slice H) on Commander. It had no link."""
    card = test_card("Sozin's Comet")
    (link,) = card_mana_links(card)
    assert (link.kind, link.whose, link.verb, link.amount, link.lasts) == (
        "mana",
        "yours",
        "Firebending",
        5,
        "combat",
    )
    assert (link.delivery, link.repeatable) == ("granted:triggered", False)
    hand = 5 * _cast_once(5, board, "spell")
    if board is COMMANDER:
        assert hand == pytest.approx(
            2.767, rel=WITHIN
        )  # repinned: hold's level (slice H)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


def test_firebending_on_a_vehicle_is_a_link():
    """Tundra Tank, an artifact Vehicle with "Firebending 1" and "Crew 1": a
    Vehicle crewed becomes an artifact creature (CR 702.122a), and attacks.
    Its firebending is a link as a creature's is, waiting out summoning
    sickness, counted once because it needs crew (``deaths.card_blockers``:
    "it needs crew"), the Vehicle no creature card. Its other grant
    (indestructible) is no mana."""
    (link,) = card_mana_links(test_card("Tundra Tank"))
    assert (link.verb, link.amount, link.whose, link.delivery) == (
        "Firebending",
        1,
        "yours",
        "triggered:attacks",
    )
    assert (link.sick, link.repeatable, link.creature) == (True, False, False)


def test_a_keyword_handed_out_that_makes_no_mana_has_no_link():
    """Fervor: "Creatures you control have haste." A granted keyword whose
    rule adds no mana is no link."""
    assert card_mana_links(test_card("Fervor")) == ()
