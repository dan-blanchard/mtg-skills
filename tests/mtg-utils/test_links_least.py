"""A counted amount no file holds is read at ONE only where its least is one, by the
words (``links.least``, ruling G795 (4)); one that can be none has no number, and a word.
Real cards, on both sides of the line, through the public figures."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import gates, paid
from mtg_utils._analysis.links import life_impact as li
from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils.testkit import test_card


def _links(name, family, board=LIMITED):
    row = fm.card_row(test_card(name), board)
    return [
        (one["side"], one["verb"], one.get("value") or 0.0, one.get("why") or "")
        for unit in row["units"]
        for one in unit["links"]
        if one["family"] == family
    ]


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_color_pairs_can_be_none_in_all_of_its_line(board):
    """Niv-Mizzet, Guildpact: "it deals X damage to any target, target player draws X
    cards, and you gain X life, where X is the number of different color pairs among
    permanents you control that are exactly two colors": he is five. Limited reads the
    size of his own uses, .37 a copy x .92."""
    name = "Niv-Mizzet, Guildpact"
    (draw,) = _links(name, "draw", board)
    life = [one[2:] for one in _links(name, "life", board)]
    if board.own_counts:
        assert all(0.25 < v < 0.4 and not w for v, w in (draw[2:], *life))
    else:
        assert draw[2:] == (0, di.MAY_BE_NONE)
        assert life == [(0, li.UNREAD_AMOUNT)] * 2
    taken = [
        one for one in _links(name, "leave", board) if "planeswalker" not in one[3]
    ]
    assert [(v, w) for _s, _v, v, w in taken if w == fm.SIZE_UNREAD] == [
        (0, fm.SIZE_UNREAD)
    ] * 2
    assert not any(v for _s, _v, v, _w in taken)


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_spells_since_your_last_turn_can_be_none(board):
    # Concert Kaboomist: both its lines count noncreature spells
    got = _links("Concert Kaboomist", "life", board)
    assert [one[2:] for one in got] == [(0, li.UNREAD_AMOUNT)] * 2


@pytest.mark.parametrize("board", list(BOARDS.values()), ids=list(BOARDS))
def test_a_condition_over_more_turns_than_one_has_no_share(board):
    """Marchesa, Resolute Monarch: "if you haven't been dealt combat damage since your
    last turn, you draw a card and you lose 1 life". Where her own log is read it
    counts the trigger, which goes off only where that is so (CR 603.4): .175 a copy."""
    for family in ("draw", "life"):
        (got,) = _links("Marchesa, Resolute Monarch", family, board)
        if board.own_counts:
            assert 0.15 <= abs(got[2]) <= 0.19
            assert got[3] == ""
        else:
            assert got[2:] == (0, gates.SINCE_YOUR_LAST)


@pytest.mark.parametrize(
    ("name", "family"),
    [
        # "1 plus the number of ..."
        ("Feast of Flesh", "life"),
        ("Flame Burst", "life"),
        # "if it had one or more -1/-1 counters on it"
        ("Oft-Nabbed Goat", "life"),
        # your speed starts at 1 with the card (CR 702.179a)
        ("Momentum Breaker", "life"),
        ("The Speed Demon", "draw"),
        # its own intensity starts at 1
        ("Bellowsbreath Ogre", "life"),
        ("Bellowsbreath Ogre", "leave"),
        # the card itself is one of those: a Cleric of its name, a color, a creature of
        # your party, a Curse on that player, a Giant's power, a planeswalker
        ("Cleric of the Forward Order", "life"),
        ("Shinestriker", "draw"),
        ("Shepherd of Heroes", "life"),
        ("Curse of Thirst", "life"),
        ("Pummeler for Hire", "life"),
        ("Ajani, Strength of the Pride", "life"),
        ("Ember-Fist Zubera", "life"),
        # attackers, as you attack
        ("Raffine, Scheming Seer", "draw"),
        # a card discarded for it
        ("Misty Knight, Hero for Hire", "draw"),
        # that much of the event
        ("Cold-Eyed Selkie", "draw"),
        ("Hunter's Prowess", "draw"),
        # a creature has a toughness (CR 704.5f)
        ("Phthisis", "life"),
        # a counter put on just before
        ("Study the Classics", "life"),
        ("Sphinx-Bone Wand", "leave"),
        ("Gamma Grotesque", "draw"),
        # ... or that it entered with, or that the ability asks for
        ("Watchful Blisterzoa", "draw"),
        ("Cleopatra, Exiled Pharaoh", "draw"),
        # what the instruction just before did a printed number of
        ("Cut a Deal", "draw"),
        ("Struggle for Project Purity", "draw"),
        ("Enter the God-Eternals", "life"),
        ("Sword-Point Diplomacy", "draw"),
        # for each opponent who does: whether one does is a condition
        ("Tempt with Bunnies", "draw"),
        # what is left of a printed number shown: five of six, the other of two
        ("Allure of the Unknown", "draw"),
        ("Ashiok, Wicked Manipulator", "draw"),
        # the card set aside as it was cast, or as it entered
        ("Champion of the Path", "draw"),
        ("Ugin's Labyrinth", "draw"),
        # a difference the ability asks for
        ("Balance of Power", "draw"),
        # a token made, a creature destroyed just before
        ("Audience with Trostani", "draw"),
        ("Deadly Embrace", "draw"),
        # "equal to its toughness", handed to a creature
        ("The Pride of Hull Clade", "draw"),
    ],
)
# invariant: a floor whose least is one stays read
def test_an_amount_whose_least_is_one_is_read(name, family):
    assert any(value > 0 for _s, _v, value, _w in _links(name, family)), name


@pytest.mark.parametrize(
    ("name", "family", "word"),
    [
        # "minus"
        ("Ivory Tower", "life", li.UNREAD_AMOUNT),
        # an opponent with no card in hand discards none
        ("Syphon Mind", "draw", di.MAY_BE_NONE),
        # "discard any number of cards, then draw that many cards"
        ("Cavalier of Flame", "draw", di.GIVES_UP_SOME),
        ("Neheb, Dreadhorde Champion", "draw", di.GIVES_UP_SOME),
        # "you may put any number of them into your hand", at 3 life each
        ("Blex, Vexing Pest // Search for Blex", "draw", di.MAY_BE_NONE),
        # half an intensity, rounded down
        ("Drix Interlacer", "draw", di.MAY_BE_NONE),
        # another permanent than the card
        ("Keruga, the Macrosage", "draw", di.MAY_BE_NONE),
        ("Karn, Gilded Guardian", "draw", di.MAY_BE_NONE),
        # what is left of those shown after each was asked for
        ("Moonlight Bargain", "draw", di.MAY_BE_NONE),
        # "exile up to one other target ...", then return the exiled cards
        ("The Spot, Living Portal", "draw", di.MAY_BE_NONE),
        # counters it did not enter with; a hand may hold nothing to discard
        ("Culling Dais", "draw", di.MAY_BE_NONE),
        ("Green Goblin, Revenant", "draw", di.MAY_BE_NONE),
        ("Kjeldoran Javelineer", "leave", fm.SIZE_UNREAD),
    ],
)
# invariant: the cards that stay here are read as on the base; the mended ones left it
def test_an_amount_that_can_be_none_has_a_word(name, family, word):
    got = _links(name, family)
    assert word in [w for _s, _v, _value, w in got], got
    assert not any(value for _s, _v, value, w in got if w == word)


# invariant: an amount a file counts, none among its levels, is no unread one
def test_all_of_a_kind_among_those_shown_are_counted():
    """Goblin Ringleader: "reveal the top four cards. Put all Goblin cards revealed this
    way into your hand": .0250 of a deck's cards, .795 casts: .795 x 4 x .0250 x .95 =
    .076. (Smaug the Magnificent's own Treasures: ``test_links_own_tokens``.)"""
    [(_side, _verb, drawn, word)] = _links("Goblin Ringleader", "draw")
    assert word == ""
    assert 0.071 < drawn < 0.081


# invariant: a kill of any size, made once, is still read as one (G691, G727)
def test_a_kill_made_once_keeps_its_reading():
    got = _links("Skred", "leave")
    assert any(value > 0 for _s, _v, value, _w in got)


def test_a_hand_given_up_for_an_unread_number_is_gone_all_the_same():
    """Memory Jar: seven cards for the turn, then "each player discards their hand and
    returns to their hand each card they exiled this way": the seven are no gain."""
    jar = test_card("Memory Jar")
    drawn, back = card_draw_links(jar)
    assert di.link_draws(drawn, jar, LIMITED).worth > 2
    assert di.unread_word(back, jar, LIMITED) == di.MAY_BE_NONE
    assert di.link_draws(back, jar, LIMITED).worth < -2
    assert di.cards_gained(jar, LIMITED) == 0


def test_a_price_is_paid_as_often_as_what_it_buys_is_used():
    """Niambi, Esteemed Speaker: "you may return another target creature you control to
    its owner's hand. If you do, you gain life equal to that creature's mana value": how
    much life nobody knows, and she enters once."""
    speaker = test_card("Niambi, Esteemed Speaker")
    paying = next(k for k in card_leave_links(speaker) if paid.is_payment(k))
    buys = paid.bought(speaker, paying, LIMITED)
    assert buys.what == ("life",)
    assert 0 < buys.uses < 1
