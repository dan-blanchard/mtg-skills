"""ADR-0070's amendment "one of the exiled cards" (the owner's decision 127 of
2026-12-21): a play of cards exiled off a library gains the cards that may be PLAYED,
not the cards exiled. Where the card lets fewer be played, those are the link's
``amount`` and the cards exiled its ``looked``, as a dig's keep (the owner's ruling 3 of
2026-12-01: "a dig of 4 keeping 1 gains 1 and filters 3")."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links.draw_impact import Cards, cards_gained, link_cards
from mtg_utils._analysis.links.draws import DrawLink, card_draw_links
from mtg_utils._analysis.links.impact import BOARDS as ALL_BOARDS
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._card_ir.crosswalk.reads import (
    iter_typed_nodes,
    permission_play_limit,
    tag_of,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The limited board as it reads a KIND of card (its counts of single cards off): the
#: figures here are worked by hand from the kinds; a card's own count is
#: ``test_links_own_door.py``'s.
BOARDS = {**ALL_BOARDS, "limited": LIMITED}


def _play(name: str) -> DrawLink:
    """The card's one play link."""
    (link,) = [x for x in card_draw_links(test_card(name)) if x.route == "play"]
    return link


@pytest.mark.parametrize(
    ("name", "played", "exiled"),
    [
        # "Exile the top three cards of your library. Choose one of them. You
        # may play that card this turn.": a choice right before the permission
        ("Case of the Burning Masks", 1, 3),
        ("Chandra, Flameshaper", 1, 3),
        ("Party Thrasher", 1, 2),
        ("Jaya, Fiery Negotiator", 1, 2),
        # "Exile the top five cards of your library. Until the end of your next
        # turn, you may cast an instant or sorcery spell from among those exiled
        # cards.": the permission is used once
        ("Chandra, Hope's Beacon", 1, 5),
        # "target opponent exiles the top five cards of their library. You may
        # cast up to two spells from among the exiled cards": two casts
        ("Doom Reigns Supreme", 2, 5),
        # "look at the top two cards of your library, then exile them face down.
        # Then you may cast a Hero or noncreature spell from among cards exiled
        # with Scarlet Witch": the limit written on by ``misparsed_shapes``
        ("Scarlet Witch, Chaotic Avenger", 1, 2),
        # "exile the top card of each player's library. Until end of turn, you
        # may play one of those cards.": as many exiled as players
        ("Nashi, Moon Sage's Scion", 1, None),
    ],
)
def test_the_cards_that_may_be_played_are_the_amount(name, played, exiled):
    link = _play(name)
    assert (link.amount, link.amount_kind, link.counts) == (played, "fixed", "")
    assert link.looked == exiled
    # seen beyond what is kept: a filtered card each (ruling 3)
    assert link.filters == (0 if exiled is None else exiled - played)


# invariant: every card named here gives up the cards it did before the slice
@pytest.mark.parametrize(
    ("name", "amount", "looked"),
    [
        # "you may play those cards" / "You may play them this turn": all
        ("Light Up the Stage", 2, None),
        ("Jeska's Will", 3, None),
        ("Escape to the Wilds", 5, None),
        # "you may cast spells from among them": any number (what the filter
        # leaves out, a land here, is read by nothing)
        ("Apex of Power", 7, None),
        # "you may cast any number of spells from among those cards"
        ("Etali, Primal Storm", None, None),
        # "For each opponent, choose a land card that player owns exiled this
        # way.": one an opponent, not one
        ("Ensign Pavel Chekov", None, None),
        # "You may cast a spell from among them without paying its mana cost. Put
        # the rest into your hand.": all four are gained
        ("Abstract Performance", 4, None),
        # "exile one of them. You may play the exiled card this turn.", "exile
        # one of them face down … You may cast that card": a dig's keep already
        ("Expressive Iteration", 1, 3),
        ("Gonti, Lord of Luxury", 1, 4),
    ],
)
def test_a_card_that_lets_you_play_them_all_reads_them_all(name, amount, looked):
    link = _play(name)
    assert (link.amount, link.looked) == (amount, looked)


@pytest.mark.parametrize(
    ("name", "limit"),
    [
        ("Chandra, Hope's Beacon", 1),
        # "You may cast an Aura spell from among them without paying its mana cost."
        ("Herald of Amity", 1),
        ("Doom Reigns Supreme", 2),
        # "any number of spells"; "those cards"; a choice before the permission is
        # the choice's count, not the permission's
        ("Etali, Primal Storm", None),
        ("Light Up the Stage", None),
        ("Case of the Burning Masks", None),
    ],
)
def test_a_permissions_own_limit(name, limit):
    limits = [
        permission_play_limit(node)
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) in ("GrantCastingPermission", "CastFromZone")
    ]
    assert limits == [limit]


def test_one_use_reads_as_a_dig_that_keeps_one():
    """One card at its window's stated share (0.75 until the end of your next turn,
    0.5 this turn) and the cards seen beyond it filtered; a filter on the pick ("an
    instant or sorcery spell") is read as found, as every typed dig is."""
    assert link_cards(_play("Chandra, Hope's Beacon")) == Cards(0.75, 0.0, 4.0)
    assert link_cards(_play("Chandra, Flameshaper")) == Cards(0.5, 0.0, 2.0)
    assert _play("Chandra, Hope's Beacon").narrowed is True
    # Gonti: "Look at the top four cards of target opponent's library, exile one of
    # them face down": the same reading, from a dig
    assert link_cards(_play("Gonti, Lord of Luxury")) == Cards(0.75, 0.0, 3.0)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # uses x 0.95 delivered x (cards played x the window's share + 0.25 a card
        # seen beyond them). Uses: a walker's turns out at its mana value, T(6)
        # 1.3830 / 0.9966, T(7) 1.3176 / 0.9423; the Case's one use after its solving
        # at the condition value, 0.7 x 0.8057 / 0.7 x 0.6725 (limited / Brawl).
        # Was 4.9270 / 3.5505 (five cards at 0.75)
        ("Chandra, Hope's Beacon", "limited", 1.3830 * 0.95 * (0.75 + 4 * 0.25)),
        ("Chandra, Hope's Beacon", "brawl", 0.9966 * 0.95 * (0.75 + 4 * 0.25)),
        # was 1.8775 / 1.3427 (three cards at 0.5)
        (
            "Chandra, Flameshaper",
            "limited",
            1.3413 * 0.95 * (0.5 + 2 * 0.25),
        ),  # from the code
        ("Chandra, Flameshaper", "brawl", 0.9423 * 0.95 * (0.5 + 2 * 0.25)),
        # was 0.8036 / 0.6708
        ("Case of the Burning Masks", "limited", 0.7 * 0.8057 * 0.95),
        ("Case of the Burning Masks", "brawl", 0.7 * 0.6725 * 0.95),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_the_cards_gained_by_hand(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(hand, abs=1e-3)
