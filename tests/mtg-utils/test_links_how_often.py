"""How many times, and when, a link goes off: the shared reads every per-card
number uses (ADR-0070's amendment "how often and when"). Real cards
(ADR-0056) through the public entries (``impact``, ``bodies``, ``mana_made``,
``cards_gained``) on the real boards, each worked by hand from its oracle text
within a two-sided range, and beside each cause a card that looks alike and
must not move. The figures in the comments are LIMITED's."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.draw_impact import cards_gained, inputs
from mtg_utils._analysis.links.draw_impact import counted_links as draw_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    bodies,
    cast_by,
    counted_links,
    impact,
    leave_turns,
    turn_weights,
    uses,
)
from mtg_utils._analysis.links.mana_impact import counted_links as mana_links
from mtg_utils._analysis.links.mana_impact import link_mana, mana_made
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]
COND = inputs()["condition"]["value"]


def _out(mana_value: float, board, stays: str, wait: int = 0) -> float:
    """A permanent's turns out from its cast (``wait`` turns later where its
    step has passed on the cast turn), each by the games reaching it and the
    share still in play."""
    return sum(w for _t, w in turn_weights(mana_value, board, stays, wait))


# ── 1. a step trigger watching one player ─────────────────────────────────────
# A step is part of every turn (CR 500.1) and a turn is its active player's
# (CR 102.1), so "enchanted player's upkeep" is once a round, on that one
# player's turn; its "that player" is that player, not the Aura's controller
# (CR 303.4e).


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_one_opponents_end_step_draws_you_one_card_a_round(board):
    """Tenuous Truce ({1}{W}, Enchant opponent): "At the beginning of enchanted
    opponent's end step, you and that player each draw a card." Once a round,
    on the opponent's turn (no step passed on the cast turn): your card at
    the delivered share each turn it is out; the opponent's is theirs:
    0.95 x 3.11 = 2.956 (it read 11.8, every player's end step, both
    cards yours)."""
    card = test_card("Tenuous Truce")
    (link,) = draw_links(card)
    assert (link.turns, link.whose) == ("one", "yours")
    hand = DELIVERED * _out(2, board, "other")
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_enchanted_players_draw_step_is_once_a_round(board):
    """Curse of Obsession ({4}{R}, Enchant player): "At the beginning of
    enchanted player's draw step, that player draws two additional cards."
    The player is one the controller picks (``chosen``, in the gaining label
    by the owner's ruling of 2026-12-01), once a round, and, read as yours,
    on your own draw step, which has passed on the turn it is cast (CR
    603.2b: "When a phase or step begins, all abilities that trigger 'at the
    beginning of' that phase or step trigger"), as Phyrexian Arena's upkeep
    has: from the turn after, 2 x 0.95 x 1.152 = 2.189 (it read 6.74, every
    player's draw step; slice 2a 3.370, not waiting). Its end-step "discards
    their hand" is another ability's, not netted (backlog)."""
    card = test_card("Curse of Obsession")
    (link,) = draw_links(card)
    assert (link.turns, link.whose) == ("one", "chosen")
    hand = 2 * DELIVERED * _out(5, board, "other", 1)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize(
    ("name", "mana_value"),
    [("Super Intelligence", 1), ("Righteous Authority", 5)],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_enchanted_creatures_controllers_step_is_once_a_round(
    board, name, mana_value
):
    """Super Intelligence ({U}, Enchant creature): "At the beginning of the
    upkeep of enchanted creature's controller, that player draws a card";
    Righteous Authority ({3}{W}{U}): the same at that player's draw step.
    The creature is any the controller picks, so its controller is
    ``chosen``, once a round, read as yours on your own step, which has
    passed on the turn it is cast (CR 603.2b): from the turn after, 0.95 x
    2.236 = 2.124 and 0.95 x 1.152 = 1.095 (they read 5.71 and 3.37; slice
    2a 2.855 and 1.685, not waiting)."""
    card = test_card(name)
    (link,) = draw_links(card)
    assert (link.turns, link.whose) == ("one", "chosen")
    hand = DELIVERED * _out(mana_value, board, "other", 1)
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_each_other_players_draw_step_is_theirs(board):
    """Well of Ideas ({5}{U}): "When this enchantment enters, draw two cards.
    At the beginning of each other player's draw step, that player draws an
    additional card. At the beginning of your draw step, draw two additional
    cards." The other players' cards are theirs; yours are the two as it
    enters and two each of your draw steps from the turn after the cast (its
    draw step has passed): 2 x 0.95 x 0.6807 + 2 x 0.95 x 0.79 = 2.792 (it
    read 5.55)."""
    card = test_card("Well of Ideas")
    assert {(link.turns, link.whose) for link in draw_links(card)} == {("", "yours")}
    hand = 2 * DELIVERED * cast_by(6, board, "other") + 2 * DELIVERED * _out(
        6, board, "other", 1
    )
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_enchanted_players_upkeep_edict_is_once_a_round(board):
    """Cruel Reality ({5}{B}{B}, Enchant player): "At the beginning of
    enchanted player's upkeep, that player sacrifices a creature or
    planeswalker of their choice." One opponent's upkeep a round, on its
    turn after the cast: each turn it is out, the chance that player has a
    creature: 1.224 on limited (unchanged: one opponent), 2.239 on Commander
    (it read 6.716, each of three opponents' upkeeps)."""
    card = test_card("Cruel Reality")
    (link,) = counted_links(card)
    assert (link.turns, link.active_player) == ("one", True)
    hand = sum(
        w * board.named_at_least("theirs", 1, 1.0, turn)
        for turn, w in turn_weights(7, board, "other", 0)
    )
    assert impact(card, board, "theirs")[0] == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_each_players_upkeep_and_your_own_do_not_move(board):
    """Not one player's step, so not moved: Asylum Visitor's "At the beginning
    of each player's upkeep, if that player has no cards in hand, you draw a
    card" is every player's (phase's ``Player``), its condition holding it to
    once: 0.95 x 0.70 x 0.8701 = 0.579; Howling Mine's "each player's draw
    step" every player's, the active player gaining; Phyrexian Arena's "your
    upkeep" your own."""
    visitor = test_card("Asylum Visitor")
    (link,) = draw_links(visitor)
    assert (link.turns, link.whose) == ("each", "yours")
    hand = DELIVERED * COND * cast_by(2, board, "creature")
    assert cards_gained(visitor, board) == pytest.approx(hand, rel=WITHIN)
    (mine,) = draw_links(test_card("Howling Mine"))
    assert (mine.turns, mine.whose) == ("each", "each")
    (arena,) = draw_links(test_card("Phyrexian Arena"))
    assert (arena.turns, arena.whose) == ("", "yours")


# ── 2. an ability that spends its own card ────────────────────────────────────
# "To sacrifice a permanent, its controller moves it from the battlefield
# directly to its owner's graveyard" (CR 701.21a): an ability whose every use
# removes its card goes off once (``reads.unit_repeats``).


@pytest.mark.parametrize(
    ("name", "count", "mana_value"),
    [
        # "When a creature you control dies, sacrifice this enchantment. If
        # you do, create four 1/1 colorless Spirit creature tokens." ({2}{W})
        ("Promise of Bunrei", 4, 3),
        # "Whenever you cast your fourth noncreature spell each turn, you may
        # sacrifice The Fantasticar. If you do, create four 4/4 …" ({3}): the
        # choice is no condition, and nothing happens without it
        ("The Fantasticar", 4, 3),
        # "When the third plan counter is put on this enchantment, sacrifice
        # it and create three 2/2 colorless Robot Villain artifact creature
        # tokens." ({3}{B})
        ("Robot Domination", 3, 4),
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_trigger_that_sacrifices_its_card_makes_its_tokens_once(
    board, name, count, mana_value
):
    """The tokens once, in the share of seen copies cast: 4 x 0.8056 = 3.223
    for Promise of Bunrei and The Fantasticar (they read 4.68 and 5.76, a
    trigger repeating each turn), 3 x 0.6888 = 2.066 for Robot Domination
    (3.35)."""
    hand = count * cast_by(mana_value, board, "other")
    assert bodies(test_card(name), board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_an_ability_that_ends_by_sacrificing_its_card_is_used_once(board):
    """Pinnacle Starcage: "{6}{W}{W}: Put each card exiled with this artifact
    into its owner's graveyard, then create a 2/2 colorless Robot artifact
    creature token for each card put into a graveyard this way. Sacrifice
    this artifact." A count off the board taken as one, once, on the turn
    its eight mana is there: 1 x 0.5488 (it read 0.038, a {6}{W}{W}
    ability's share of your mana each turn)."""
    hand = cast_by(8, board, "other")
    assert bodies(test_card("Pinnacle Starcage"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_trigger_that_puts_its_card_away_is_one_shot_and_already_counted_once(
    board,
):
    """Unlucky Cabbage Merchant: "Whenever you sacrifice a Food, you may search
    your library for a basic land card and put it onto the battlefield
    tapped. If you search your library this way, put this creature on the
    bottom of its owner's library." Its land link no longer repeats; the
    number does not move, since the conservative rule already counted it
    once (its watched Food has no rate): the same value either way."""
    card = test_card("Unlucky Cabbage Merchant")
    (link,) = [link for link in mana_links(card) if link.kind == "land"]
    assert not link.repeatable
    assert link.unpriced
    again = link_mana(replace(link, repeatable=True), card, board)
    assert mana_made(card, board) == pytest.approx(again, rel=WITHIN)


def test_a_removal_that_may_not_happen_does_not_end_the_ability():
    """Not every use spends the card, so not moved: Stensia Uprising's "At the
    beginning of your end step, create a 1/1 red Human creature token. Then
    if you control exactly thirteen permanents, you may sacrifice this
    enchantment" (a condition) makes its Human each end step; Preferred
    Selection's "look at the top two cards … You may sacrifice Preferred
    Selection and pay {2}{G}{G}" looks each upkeep whether or not it is
    sacrificed; Ashnod's Altar's "Sacrifice a creature: Add {C}{C}" spends
    another creature."""
    (body,) = card_body_links(test_card("Stensia Uprising"))
    assert body.repeatable
    looks = [
        link
        for link in draw_links(test_card("Preferred Selection"))
        if link.route == "select"
    ]
    assert looks
    assert all(link.repeatable for link in looks)
    (altar,) = mana_links(test_card("Ashnod's Altar"))
    assert altar.repeatable


# ── 3. an ability that works only from the graveyard ─────────────────────────
# "An ability that states which zones it functions in functions only from
# those zones" (CR 113.6b); embalm and eternalize function "while the card …
# is in a graveyard" (CR 702.128a, 702.129a). Such an ability is no
# battlefield ability: once, after the card has left the battlefield
# (``reads.works_only_from_graveyard``, ``deaths.event_facts``' ``graveyard``).


@pytest.mark.parametrize(
    ("name", "mana_value"),
    [
        # "{1}{W}, Exile this card from your graveyard: Create a 1/1 white
        # Spirit creature token with flying." ({2}{W})
        ("Dauntless Cathar", 3),
        # "Embalm {3}{G}" ({5}{G})
        ("Honored Hydra", 6),
        # "Eternalize {2}{G}{G}" ({1}{G})
        ("Fanatic of Rhonas", 2),
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_graveyard_token_maker_makes_its_token_once(board, name, mana_value):
    """One token, once, in the share of games in which the card leaves play
    (``impact.leave_turns``, the measured stay of a creature of its mana
    value), as the card-draw and mana numbers read a graveyard ability:
    Dauntless Cathar 0.4399, Honored Hydra 0.2638, Fanatic of Rhonas 0.4632
    on limited (main read 0.50, 0.16 and 0.32, a battlefield ability's use
    rate each turn; slice 2a 0.8372, 0.5937 and 0.7885, every cast copy)."""
    card = test_card(name)
    (body,) = card_body_links(card)
    assert not body.repeatable
    assert body.graveyard
    hand = sum(share for _t, share in leave_turns(mana_value, board, "creature"))
    assert bodies(card, board) == pytest.approx(hand, rel=WITHIN)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_graveyard_trigger_counts_once(board):
    """Bridge from Below ({B}{B}{B} enchantment): "Whenever a nontoken
    creature is put into your graveyard from the battlefield, if this card is
    in your graveyard, create a 2/2 black Zombie creature token." Not a
    battlefield trigger: once, in the share of games in which the
    enchantment leaves play, 1 x 0.2045 on limited (main read 1.17, a
    creature of yours leaving each turn it is out; slice 2a 0.8057, every
    cast copy). It goes off again while it stays there: counted once
    (backlog)."""
    hand = sum(share for _t, share in leave_turns(3, board, "other"))
    assert bodies(test_card("Bridge from Below"), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_return_from_the_graveyard_comes_after_the_card_leaves(board):
    """Deathless Pilot ({1}{B} creature): "{3}{B}: Return this card from your
    graveyard to your hand." Once, on the turn the card leaves play, as a
    trigger on its own leaving is (``impact.leave_turns``, the measured stay
    of a 2-mana creature): 0.95 x 0.4632 = 0.440 on limited (it read 0.30,
    an activated ability's use rate each turn it is on the battlefield)."""
    card = test_card("Deathless Pilot")
    (link,) = draw_links(card)
    assert link.graveyard
    assert not link.repeatable
    hand = DELIVERED * sum(share for _t, share in leave_turns(2, board, "creature"))
    assert cards_gained(card, board) == pytest.approx(hand, rel=WITHIN)


def test_a_battlefield_ability_beside_a_graveyard_one_does_not_move():
    """Fanatic of Rhonas's "{T}: Add {G}" works on the battlefield, beside its
    eternalize: it stays repeatable, with no graveyard fact."""
    card = test_card("Fanatic of Rhonas")
    tapped = [link for link in mana_links(card) if link.tap]
    assert tapped
    assert all(link.repeatable and not link.graveyard for link in tapped)


# ── 4. a Saga's later chapter ─────────────────────────────────────────────────
# "As a player's precombat main phase begins, that player puts a lore counter
# on each Saga they control with one or more chapter abilities" (CR 714.3c):
# chapter N goes off N - 1 of your turns after the Saga enters, in the games
# that reach that turn (``impact.at_chapter``).


def _at_chapter(mana_value: float, board, chapter: int) -> float:
    """The share of seen copies of a Saga of ``mana_value`` cast on a turn
    from which the game reaches chapter ``chapter``'s turn: each arrival
    turn's share times the board's reach of the turn ``chapter - 1`` later."""
    reaches = board.reaches
    return sum(
        share * reaches[turn + chapter - 1]
        for turn, share in board.arrival.turns(
            mana_value, reaches, arrival_class("other")
        )
        if turn + chapter - 1 < len(reaches)
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_sagas_draw_chapters_count_in_the_games_that_reach_them(board):
    """All Good Things... ({3}{G}{U}): "I, II, III — Draw two cards, then exile
    a card from your hand." Two cards at the delivered share in each
    chapter, each in the games that reach its turn: 2 x 0.95 x (0.6687 +
    0.5541 + 0.4384) = 3.156 on limited (it read 3.81, every chapter in
    every game reaching the cast). The exiled card is not netted
    (backlog)."""
    hand = 2 * DELIVERED * sum(_at_chapter(5, board, chapter) for chapter in (1, 2, 3))
    assert cards_gained(test_card("All Good Things..."), board) == pytest.approx(
        hand, rel=WITHIN
    )


@pytest.mark.parametrize(
    ("name", "mana_value", "chapters"),
    [
        # "III — Each tapped creature deals damage to itself equal to its
        # power." ({3}{R})
        ("The Akroan War", 4, {3}),
        # "I, II, III — Exile target nontoken creature an opponent controls
        # until this Saga leaves the battlefield." ({1}{W}{W})
        ("Trial of a Time Lord", 3, {1, 2, 3}),
        # "II, III — … Otherwise, destroy each creature with the most votes
        # or tied for most votes." ({2}{W}{B})
        ("Vault 11: Voter's Dilemma", 4, {2, 3}),
        # "I — Each opponent sacrifices a creature or planeswalker of their
        # choice." ({4}{B}): chapter I, as it enters, does not move
        ("The Eldest Reborn", 5, {1}),
    ],
)
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_a_sagas_removal_chapter_goes_off_in_the_games_that_reach_it(
    board, name, mana_value, chapters
):
    """A removal chapter is used once, in the games that reach its turn:
    The Akroan War's III 0.4834 a seen copy on limited (it read 0.6888, every
    game reaching the cast); chapter I the share cast."""
    card = test_card(name)
    links = [link for link in counted_links(card) if link.chapter]
    assert {link.chapter for link in links} == chapters
    for link in links:
        hand = _at_chapter(mana_value, board, link.chapter)
        assert uses(link, mana_value, board, stays="other") == pytest.approx(
            hand, rel=WITHIN
        )
