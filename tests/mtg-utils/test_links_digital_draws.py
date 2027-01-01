"""The card-draw number reads a seek, a conjure or a draft into your own hand as
one card gained, stated (the owner's decision 70 of 2026-12-18; ADR-0070's
amendment "the digital draws"). None is a draw (CR 121.1); the rules file's
digital supplement defines them: DD3.1 a seek puts a card "from the seeking
player's library ... into that player's hand", DD2.1 a conjure "creates one or
more actual cards", DD5.1 a spellbook's cards "are accessed by the conjure or
draft keyword actions". The hand values are worked from the data file and the
board (``impact/digital-draws/plan/hand.py``), never from the number's code."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import draw_impact, draws, families, opened
from mtg_utils._analysis.links.draw_impact import (
    cards_gained,
    counted_links,
    input_status,
    link_draws,
)
from mtg_utils._analysis.links.draws import (
    EFFECT_READS,
    UNREAD_DRAW_EFFECTS,
    card_draw_links,
)
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    arrival_class,
    arrival_profiles,
    inputs,
)
from mtg_utils.testkit import test_card

ALL = [LIMITED, BRAWL, COMMANDER]

#: A two-sided range around a value worked by hand.
WITHIN = 0.005

DELIVERED = inputs()["delivered_share"]["value"]
QUARTER = inputs()["stated"]["filtered_card"]["value"]
IMPULSE = inputs()["stated"]["impulse_this_turn"]["value"]
DIGITAL = ("Seek", "Conjure", "DraftFromSpellbook")
#: The share of a two-mana spell's casts at max speed (CR 702.179e): .03 of those on own
#: turn four, .12 .21 .28 .35 .39 on turns five to nine, the turns an engine came on
#: that found your speed at 4 by its end (``max_speed.json``)
SPED = {"limited": 0.203, "brawl": 0.179, "commander": 0.225}


def _cast(mana_value: float, board, stays: str) -> float:
    """The share of seen copies cast: each arrival turn's share times the share
    of games that reach it (the board's own arrival, by the card's class)."""
    return sum(
        share * board.reaches[turn]
        for turn, share in board.arrival.turns(
            mana_value, board.reaches, arrival_class(stays)
        )
        if turn < len(board.reaches)
    )


def _attack_once(mana_value: float, board) -> float:
    """A creature's attack trigger held to one use: the first attack comes the
    turn after the cast (a creature cast this turn cannot attack, CR 302.6), so
    the share cast on turn c that is still out on c + 1 (the board's own
    presence weights), at the delivered share."""
    return DELIVERED * sum(
        dict(weights).get(cast + 1, 0.0)
        for cast, weights in arrival_profiles(mana_value, board, "creature")
    )


def _tome(board) -> float:
    """Tome of the Infinite's uses: the use-rate table's {T} ability with mana
    at cost 1, by the mana left after paying it (the card's own 3 on its
    arrival turn too), over an artifact's turns out, at the delivered share."""
    uses = 0.0
    for cast, weights in arrival_profiles(3, board, "other"):
        for turn, weight in weights:
            left = board.on_turn(board.your_mana, turn) - 1 - (3 if turn == cast else 0)
            uses += weight * board.use_rate("mana_tap", 1, left)
    return DELIVERED * uses


def test_a_seek_a_conjure_and_a_draft_are_read_and_a_heist_is_not():
    """The roster: phase's ``Seek``, ``Conjure`` and ``DraftFromSpellbook``
    are read as a move to a hand, each on its own rule; ``Heist`` (an
    opponent's library) stays a gap, the decision's own exclusion."""
    for tag in DIGITAL:
        assert EFFECT_READS[tag] == "to_hand"
        assert tag not in UNREAD_DRAW_EFFECTS
    rules = {tag: rule for tag, (rule, _zone) in draws.DIGITAL_TO_HAND.items()}
    assert rules == {
        "Seek": "CR 121.5 + DD3.1",
        "Conjure": "DD2.1",
        "DraftFromSpellbook": "DD5.1 + DD6.1",
    }
    assert "Heist" in UNREAD_DRAW_EFFECTS
    assert "Heist" not in EFFECT_READS


@pytest.mark.parametrize(
    ("name", "verb", "from_zone", "rule"),
    [
        # "When Brave Meadowguard enters, conjure a card named Might of the
        # Meek into your hand."
        ("Brave Meadowguard", "Conjure", "Created", "DD2.1"),
        # "When this creature enters, draft a card from Ominous Traveler's
        # spellbook."
        ("Ominous Traveler", "DraftFromSpellbook", "Outside", "DD5.1 + DD6.1"),
        # "When this artifact enters, seek a creature card of the most
        # prevalent creature type in your library."
        ("Adherent's Heirloom", "Seek", "Library", "CR 121.5 + DD3.1"),
    ],
)
def test_one_card_into_your_hand_as_it_enters(name, verb, from_zone, rule):
    """One link a card, yours, one card, delivered as the card enters, once."""
    (link,) = counted_links(test_card(name))
    assert (link.route, link.verb, link.whose) == ("to_hand", verb, "yours")
    assert (link.amount, link.amount_kind) == (1, "fixed")
    assert (link.from_zone, link.rule) == (from_zone, rule)
    assert link.delivery == "triggered:enters"
    assert not link.repeatable


def test_a_discard_then_a_seek_is_a_rummage():
    """Chomping Mastasaur, "discard a card, then seek a nonland card": the
    discard before it is the seek's own (a rummage: ``discard_when``
    ``before``), one filtered card beside it (the owner's ruling 3), by the
    path a draw's discard takes (``draws._gain_facts``)."""
    (link,) = counted_links(test_card("Chomping Mastasaur"))
    assert (link.verb, link.amount) == ("Seek", 1)
    assert (link.discards, link.discard_when, link.filters) == (1, "before", 1)


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # 1 x 0.95 x cast(2, creature): 0.8277 on limited (a 2-card read
        # 1.6555, an undelivered 0.8713 or a draw-only 0 are outside)
        ("Brave Meadowguard", lambda b: DELIVERED * _cast(2, b, "creature")),
        ("Ominous Traveler", lambda b: DELIVERED * _cast(2, b, "creature")),
        # 1 x 0.95 x cast(3, other): 0.7654 on limited
        ("Adherent's Heirloom", lambda b: DELIVERED * _cast(3, b, "other")),
        # one of two one-seek modes, 0.7431 on limited, and both at max speed (both on
        # every cast, 1.4862, is outside)
        (
            "Surge of Acclaim",
            lambda b: DELIVERED * _cast(2, b, "spell") * (1 + SPED[b.name]),
        ),
        # "If you have no land cards in your hand, seek a land card and a
        # nonland card. Otherwise, seek two nonland cards.": two cards in
        # either arm, 2 x 0.95 x cast(3, spell) = 1.4492 on limited (one arm
        # alone at the condition value 1.0144, or both arms added 2.8984,
        # are outside)
        ("Bounty of the Deep", lambda b: 2 * DELIVERED * _cast(3, b, "spell")),
        # a rummage as it enters and on each attack (.42 of its later turns): by hand
        # .865 / .736 / .891 of them x (1 - 1 + 0.25) x 0.95
        (
            "Chomping Mastasaur",
            lambda b: {"limited": 0.2097, "brawl": 0.1747, "commander": 0.2117}[
                b.name
            ],  # from the code
        ),
        # "{U}, {T}: Conjure a random card from Tome of the Infinite's
        # spellbook into your hand" (phase types it a draft): one card a use
        # at the use-rate table, 0.8156 on limited
        ("Tome of the Infinite", _tome),
        # "When this artifact enters, draft a card from its spellbook, then
        # discard a card": parked by phase, typed in the tree as a draft then
        # a discard (slice PC1), a loot read once at its cast:
        # (1 - 1 + 0.25) x 0.95 x cast(4, other) = 0.1636 on limited (the
        # draft without its discard, 0.6545, and the parked 0 are outside)
        (
            "Key to the Archive",
            lambda b: QUARTER * DELIVERED * _cast(4, b, "other"),
        ),
    ],
)
def test_a_card_put_into_your_hand_is_a_card_gained(name, hand, board):
    """Each seek, conjure or draft into your hand: one card a use (its count
    for a seek of two), at the one delivered share, by the number's existing
    machinery for how often (a cast, an enters trigger, an activated
    ability's use-rate table, a trigger with no measured rate once)."""
    assert cards_gained(test_card(name), board) == pytest.approx(
        hand(board), rel=WITHIN
    )


@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
def test_the_reading_is_stated(board):
    """Decision 70: the card gained is a stated reading, whatever the status
    of the delivered share beside it; the registry's row carries it."""
    card = test_card("Brave Meadowguard")
    (link,) = counted_links(card)
    seen: list[str] = []
    link_draws(link, card, board, note=seen.append)
    assert draw_impact.DIGITAL_CARD in seen
    assert input_status(draw_impact.DIGITAL_CARD, board) == "stated"
    row = families.card_row(card, board)
    drawn = [lk for u in row["units"] for lk in u["links"] if lk["family"] == "draw"]
    assert [(lk["state"], lk["input"]) for lk in drawn] == [("sized", "stated")]


def test_another_players_seek_is_none_of_yours():
    """Cackling Observer, "the exiled card's owner seeks a nonland card": the
    seek is another player's (``whose`` theirs), a fact the number does not
    count (decision 70: YOUR OWN hand)."""
    card = test_card("Cackling Observer")
    seeks = [link for link in card_draw_links(card) if link.verb == "Seek"]
    assert [link.whose for link in seeks] == ["theirs"]
    assert counted_links(card) == []
    for board in ALL:
        assert cards_gained(card, board) == 0.0


# invariant: a conjure, draft or seek whose card goes elsewhere than your hand,
# and a heist, gain no card; the base builds no link for them either, on purpose.
@pytest.mark.parametrize(
    "name",
    [
        # "conjure a card named Flametongue Kavu into the top eight cards of
        # your library at random": no card gained now
        "Mine Security",
        # "conjure a card named Blowfly Infestation onto the battlefield": an
        # arrival, the enters family's
        "Infestation",
        # "seek two Forest cards and put them onto the battlefield": the
        # later put moves the cards the seek set aside
        "Wildgrove Summoner",
        # "heist target opponent's library": left out by decision 70
        "Grenzo, Crooked Jailer",
        # "draft a card from ~'s spellbook, then exile it. Until end of turn,
        # you may play that card": the later put moves the drafted card
        # (``LastCreated``); known low against the temporary card's reading
        "Arms Scavenger",
        "Kayla's Kindling",
    ],
)
def test_a_card_put_elsewhere_is_no_card_gained(name):
    card = test_card(name)
    assert not [
        link for link in card_draw_links(card) if link.verb in (*DIGITAL, "Heist")
    ]
    for board in ALL:
        assert cards_gained(card, board) == 0.0


# invariant: asked as phase v0.155.0 says it, and the base has that pin
@pytest.mark.parametrize("board", ALL, ids=lambda b: b.name)
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # "When you cast your second noncreature spell in a turn, conjure …": words to
        # phase since v0.155.0, so nobody reads it (it was D x cast(3, creature))
        ("Sapphire Collector", lambda _b: 0.0),
        # double team conjures one duplicate (DD10.1: then both lose double
        # team): once, on the first attack the turn after the cast
        ("Tiefling Outcasts", lambda b: _attack_once(1, b)),
        ("Amber-Plate Ainok", lambda b: _attack_once(2, b)),
        ("Champions of Tyr", lambda b: _attack_once(4, b)),
        # a card conjured or sought and discarded at the next end step: the
        # stated impulse share of the card gained (0.4139 on limited; a whole
        # card, 0.8277, is outside)
        (
            "Sigardian Evangel",
            lambda b: IMPULSE * DELIVERED * _cast(2, b, "creature"),
        ),
        # "Target player discards all the cards in their hand, then seeks that
        # many nonland cards": no card gained for you the parse can size
        ("Chaos Balor", lambda _b: 0.0),
    ],
)
def test_a_digital_gain_the_card_limits(name, hand, board):
    """A digital gain read once where its own text says once (a trigger that
    "triggers only once"; double team's conjure, whose row writes the same
    once-only), as an impulse where the card is discarded at the next end
    step, and none where the seek's count is a discarded hand's."""
    assert cards_gained(test_card(name), board) == pytest.approx(
        hand(board), rel=WITHIN, abs=WITHIN
    )


def test_the_double_team_row_writes_the_once_only_on_its_trigger():
    """The correction row's trigger carries phase's own once-only form (the
    one "This ability triggers only once" has), so the link reads it once."""
    for name in ("Tiefling Outcasts", "Amber-Plate Ainok"):
        card = test_card(name)
        (link,) = [lk for lk in card_draw_links(card) if lk.verb == "Conjure"]
        assert not link.repeatable
        assert link.delivery == "triggered:attacks"


def test_a_seek_after_a_discarded_hand_is_unsized_with_its_word():
    card = test_card("Chaos Balor")
    seeks = [lk for lk in card_draw_links(card) if lk.verb == "Seek"]
    assert seeks
    assert all(lk.whose == "either" for lk in seeks)
    assert all(draws.SEEKS_AS_MANY in lk.unpriced for lk in seeks)
    assert counted_links(card) == []


@pytest.mark.parametrize(
    "name",
    [
        "Arius, Flyby Trawler",
        "Sigardian Evangel",
        "Killian, Spotlight Chaser",
        "Mothlight Processionist",
        "Phyrexian Harvester",
    ],
)
def test_a_card_discarded_at_the_next_end_step_is_a_temporary_one(name):
    """ "Discard that card at the beginning of the next end step": the cards
    the instruction put into the hand are kept only until then, the family's
    own fact for a hand held to the end step (Memory Jar), read at the stated
    impulse share, so a whole card each is outside."""
    card = test_card(name)
    links = [lk for lk in card_draw_links(card) if lk.verb in DIGITAL]
    assert links
    assert all(lk.discarded_later for lk in links)
    for board in ALL:
        seen: list[str] = []
        for lk in counted_links(card):
            link_draws(lk, card, board, note=seen.append)
        assert "stated/impulse_this_turn" in seen


@pytest.mark.parametrize(
    ("name", "verb", "discards"),
    [
        # "draft a card from ~'s spellbook, then discard a card" (slice PC1)
        ("Key to the Archive", "DraftFromSpellbook", 1),
        # "Conjure a duplicate of the chosen creature into your hand"
        ("Vodalian Tide Mage", "Conjure", 0),
    ],
)
def test_a_parked_conjure_or_draft_typed_in_the_tree_is_read(name, verb, discards):
    """A conjure or draft into your hand that phase parks is typed in the tree
    by the correction layer (``misparsed_shapes._parked_conjures``), and the
    number reads it as it reads phase's own: one card, yours, the discard
    after a draft its own (a loot)."""
    links = [lk for lk in counted_links(test_card(name)) if lk.verb == verb]
    assert [(lk.whose, lk.amount, lk.discards) for lk in links] == [
        ("yours", 1, discards)
    ]


def test_a_draft_in_an_opponent_s_turn_is_read_with_its_turn():
    """Thoughtsteal Sprites, "Whenever you cast a spell during an opponent's
    turn, draft a card from ~'s spellbook, then discard a card": phase drops the
    turn, our own parser gives it back as the trigger's condition. By hand: out
    for some five turns in four casts of five, about .15 spells of yours in an
    opponent's turn, a card swapped a quarter of a card: .15 beside double
    team's .5625."""
    card = test_card("Thoughtsteal Sprites")
    assert not opened.open_lines(card)
    (draft,) = (a for a in card_draw_links(card) if a.verb == "DraftFromSpellbook")
    assert draft.conditional
    assert 0.62 < cards_gained(card, LIMITED) < 0.8
