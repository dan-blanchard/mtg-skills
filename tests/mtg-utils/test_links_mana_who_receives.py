"""Who receives the land, the token or the mana a card's text makes: the mana
links read the player an instruction acts for through the shared read
(``reads.instruction_player``), as the card-draw links do. Real cards
(ADR-0056) through the public entry (``mana_made``) on the real boards, each
worked by hand from its oracle text and the board's inputs within a
two-sided range, and beside them three that must not move. The literal hand
values are limited / Brawl / Commander. One is stated, not the text's:
Rootweaver Druid's on Commander counts one opponent (its test says why)."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    from_turn,
    turns_out,
)
from mtg_utils._analysis.links.labels import makes_mana
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.mana_impact import counted_links, mana_made
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005


def _one_land_on_arrival(mana_value: float, board, stays: str) -> float:
    """One land put onto your battlefield tapped as each copy of a card of
    ``mana_value`` arrives (its arrival share, by the card's class): one mana
    each of your later turns, in the games that reach them, while the land
    stays (``Board.survives_land``)."""
    return sum(
        weight
        for cast, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
        for _turn, weight in from_turn(cast, board, "land", 1, share=share)
    )


def _whose(name: str) -> list[tuple[str, str, bool, int | None]]:
    return [
        (link.kind, link.whose, link.chosen, link.amount)
        for link in card_mana_links(test_card(name))
    ]


# ── a found land put under your control by another player ──────────────────────
# CR 110.2: "A permanent's controller is, by default, the player under whose
# control it entered the battlefield."

ROOTWEAVER = {
    "limited": 2.3711,
    "brawl": 1.854,  # repinned: hold's level (slice H)
    "commander": 2.585,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_land_an_opponent_puts_under_your_control_is_yours(board):
    """Rootweaver Druid ({2}{G}, a creature): "When this creature enters,
    each opponent may search their library for up to three basic land cards.
    They each put one of those cards onto the battlefield tapped under your
    control and the rest onto the battlefield tapped under their control."
    Its ruling: "If they find only one, they put it onto the battlefield
    tapped under your control." Each opponent who searches puts one land
    under your control. The link reads one land yours (phase's move from the
    library ``enters_under: You``, amount 1), the rest theirs: up to two. The
    opponents' option reads at the one condition value (``opponent_pays``,
    record fixes, part five, fix 8; ``legacy.MANA`` L7b read it so before),
    so one tapped land on the creature's arrival at the condition value
    0.70: 0.70 x the board's land turns from the turn after each copy
    arrives, 3.3873 on limited, 4.0173 on Brawl, 4.8567 (before the hold's level; repinned after slice H) on Commander:
    2.3711, 2.8121 and 3.3997. It read 0 (the whole search the opponents').
    On limited and Brawl (one opponent) one land is the text's. On Commander
    (three opponents) 3.3997 is a stated reading that counts one opponent,
    not the text's: the text gives one land for each opponent who searches,
    3 x 3.3997 = 10.1991 with each opponent's choice at the board's one
    condition value. That per-opponent reading is not built (the backlog's
    "a per-opponent amount counts one opponent")."""
    card = test_card("Rootweaver Druid")
    assert sorted(_whose("Rootweaver Druid")) == [
        ("land", "theirs", False, 2),
        ("land", "yours", False, 1),
    ]
    (link,) = counted_links(card)
    assert (link.whose, link.tapped, link.opponent_pays) == ("yours", True, True)
    hand = board.conditional * _one_land_on_arrival(3, board, "creature")
    assert hand == pytest.approx(ROOTWEAVER[board.name], rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


SMEAGOL = {
    "limited": 3.3873,
    "brawl": 2.649,  # repinned: hold's level (slice H)
    "commander": 3.692,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_revealed_land_put_under_your_control_is_yours(board):
    """Sméagol, Helpful Guide ({1}{B}{G}, a creature): "Whenever the Ring
    tempts you, target opponent reveals cards from the top of their library
    until they reveal a land card. Put that card onto the battlefield tapped
    under your control" (phase's ``RevealUntil`` with ``enters_under: You``):
    yours. Its trigger's event has no rate the board reads (``unpriced``:
    "the event ringtemptsyou"), so it counts once, as the creature arrives:
    one tapped land, the board's land turns from the turn after each copy
    arrives: 3.3873, 4.0173 and 4.8567. It read 0 (the revealing opponent's
    land, ``either``)."""
    card = test_card("Sméagol, Helpful Guide")
    (link,) = counted_links(card)
    assert (link.whose, link.tapped, link.repeatable) == ("yours", True, True)
    assert link.unpriced == ("the event ringtemptsyou",)
    hand = _one_land_on_arrival(3, board, "creature")
    assert hand == pytest.approx(SMEAGOL[board.name], rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


# ── the searcher's own battlefield ─────────────────────────────────────────────


def test_the_first_players_land_is_each_players_on_their_own_upkeep():
    """Oath of Lieges: "At the beginning of each player's upkeep, … The first
    player may search their library for a basic land card, put that card onto
    the battlefield, then shuffle." Its ruling: "The land card enters under
    the current player's control." Each phase "takes place every turn" (CR
    500.1) and "The active player is the player whose turn it is" (CR 102.1):
    every player's, yours on your own upkeep (``each``, as the card-draw links
    read Oath of Ghouls). The number counts uses on your own turns only, so
    it does not move: 2.1217 / 2.3922 / 2.8318 (before the hold's level; repinned after slice H)."""
    card = test_card("Oath of Lieges")
    assert _whose("Oath of Lieges") == [("land", "each", False, 1)]
    for board, value in zip(
        ALL,
        (2.1217, 1.965, 2.638),
        strict=True,  # repinned: hold's level (slice H)
    ):  # repinned: Brawl length 8.225 (slice L)
        assert mana_made(card, board) == pytest.approx(value, rel=WITHIN)


def test_each_search_by_another_player_is_its_own_link():
    """Demolition Field: "{2}, {T}, Sacrifice this land: Destroy target
    nonbasic land an opponent controls. That land's controller may search
    their library for a basic land card, put it onto the battlefield, then
    shuffle. You may search your library for a basic land card, put it onto
    the battlefield, then shuffle." The first search is the destroyed land's
    controller's, an opponent (``theirs``); the second yours. The land the
    activation sacrifices nets against yours (a fetch: 0), so the number does
    not move."""
    card = test_card("Demolition Field")
    assert sorted(_whose("Demolition Field")) == [
        ("land", "theirs", False, 1),
        ("land", "yours", False, 1),
        ("mana", "yours", False, 1),
    ]
    for board in ALL:
        assert mana_made(card, board) == pytest.approx(0.0, abs=1e-9)


# ── a token under a wrapper naming who creates it ──────────────────────────────


def test_each_opponents_treasure_is_theirs():
    """Tempting Contract: "At the beginning of your upkeep, each opponent may
    create a Treasure token. For each opponent who does, you create a
    Treasure token." CR 111.2: "The player who creates a token is its owner."
    The opponents' Treasure is theirs, outside the label; yours stays."""
    links = card_mana_links(test_card("Tempting Contract"))
    assert sorted(link.whose for link in links) == ["theirs", "yours"]
    assert [makes_mana(link) for link in links if link.whose == "theirs"] == [False]


def test_an_opponents_option_to_have_you_create_a_token_stays_yours():
    """Terrapact Intimidator: "target opponent may have you create two Lander
    tokens." Phase types it as Tempting Contract's "each opponent may
    create"; the correction layer writes phase's form for the option
    (``OriginalController``, as its "target opponent may have you draw a
    card"), so the Landers stay yours."""
    assert _whose("Terrapact Intimidator") == [("token", "yours", False, 2)]


# ── what must not move ──────────────────────────────────────────────────────────

SOLEMN = {
    "limited": 2.7675,
    "brawl": 2.074,  # repinned: hold's level (slice H)
    "commander": 3.051,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_your_own_search_on_your_own_trigger_is_still_yours(board):
    """Solemn Simulacrum ({4}, a creature): "When this creature enters, you
    may search your library for a basic land card, put that card onto the
    battlefield tapped, then shuffle." Yours: one tapped land as each copy
    arrives, the board's land turns from the turn after: 2.7675, 3.4722 and
    4.2983, as before the fix."""
    card = test_card("Solemn Simulacrum")
    (link,) = [link for link in card_mana_links(card) if link.kind == "land"]
    assert (link.whose, link.chosen) == ("yours", False)
    hand = _one_land_on_arrival(4, board, "creature")
    assert hand == pytest.approx(SOLEMN[board.name], rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


INNKEEPER = {
    "limited": 0.8713,
    "brawl": 0.753,  # repinned: hold's level (slice H)
    "commander": 0.773,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_treasure_you_make_is_still_yours(board):
    """Prosperous Innkeeper ({1}{G}, a creature): "When this creature enters,
    create a Treasure token." Yours, no wrapper naming another player: one
    Treasure, spent once, as each copy arrives (its arrival share, in the
    games that reach that turn): 0.8713, 0.9034 and 0.9189, as before the
    fix."""
    card = test_card("Prosperous Innkeeper")
    (link,) = counted_links(card)
    assert (link.kind, link.whose, link.amount) == ("token", "yours", 1)
    hand = sum(
        share * board.reaches[cast]
        for cast, share in board.arrival.turns(
            2, board.reaches, arrival_class("creature")
        )
    )
    assert hand == pytest.approx(INNKEEPER[board.name], rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)


WILD_GROWTH = {
    "limited": 3.0056,
    "brawl": 3.434,  # repinned: hold's level (slice H)
    "commander": 4.054,  # repinned: hold's level (slice H)
}  # repinned: Brawl length 8.225 (slice L)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_aura_on_the_land_you_choose_is_still_counted_yours(board):
    """Wild Growth ({G}, an Aura): "Enchant land / Whenever enchanted land is
    tapped for mana, its controller adds an additional {G}." The land the
    card's controller enchants (``either``, ``chosen``), as before; the
    shared read's answer there (``each``) is not taken (the backlog). One
    {G} each of your turns the Aura is out (the land it enchants tapped once
    a turn, stated): 3.0056, 3.8505 and 4.2667, as before the fix."""
    card = test_card("Wild Growth")
    (link,) = counted_links(card)
    assert (link.whose, link.chosen) == ("either", True)
    hand = turns_out(1, board, "other")
    assert hand == pytest.approx(WILD_GROWTH[board.name], rel=WITHIN)
    assert mana_made(card, board) == pytest.approx(hand, rel=WITHIN)
