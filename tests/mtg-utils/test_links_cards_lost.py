"""The quick pass's draws batch (ADR-0070's amendment "the quick pass: an opponent's
cards lost"; the owner's decisions 74, 75 and 88; the coordinator's G263 offers 1, 2
and 8 (a)): a card a hand loses is a ``discard`` link of the card family, read in two
parts in cards never added (theirs: cards lost; yours: cards given up), QUICK PASS; and
an impulse whose permission names the exiled card itself is read by the existing
impulse reading. Hand values: ``~/mtg/tuner-work/cause-graph/impact/quick-pass/draws/
hand.py`` (``hand.txt``), computed without the slice's code."""

from __future__ import annotations

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._proof_kit import coverage as cv

BOARDS = {
    "limited": im.LIMITED,
    "brawl": im.BOARDS["brawl"],
    "commander": im.BOARDS["commander"],
}
DRAW = next(f for f in fm.FAMILIES if f.name == "draw")


def _card(name: str) -> dict:
    return testkit.test_card(name)


def _lost(name: str) -> list:
    return [link for link in card_draw_links(_card(name)) if link.route == "discard"]


def _near(value: float, hand: float) -> bool:
    """Two-sided: within 2% of the hand value."""
    return 0.98 * hand <= value <= 1.02 * hand


# ── the hand values (hand.py: limited, and three cards on Brawl and Commander) ──
@pytest.mark.parametrize(
    ("name", "board", "part", "hand"),
    [
        # 1 - (1 - 0.575 x noncreature share(t)) ** their_hand(t), one opponent
        ("Duress", "limited", "theirs", 0.374467),
        ("Duress", "brawl", "theirs", 0.343539),
        ("Duress", "commander", "theirs", 0.458787),
        # a target player read as one opponent; a nonland card: 1 - 0.425 ** h(t)
        ("Thoughtseize", "limited", "theirs", 0.660454),
        # min(2, their_hand(t)) on the cast turns
        ("Mind Rot", "limited", "theirs", 1.371282),
        # each opponent: three hands on Commander
        ("Burglar Rat", "limited", "theirs", 0.827726),
        ("Burglar Rat", "brawl", "theirs", 0.715303),
        ("Burglar Rat", "commander", "theirs", 2.202499),
        # a repeating trigger with no measured rate: counted once (at random, one)
        ("Hypnotic Specter", "limited", "theirs", 0.795368),
        # your own discard each upkeep, outside a gain: yours given up
        ("Rotting Regisaur", "limited", "yours", 1.401329),
        ("Rotting Regisaur", "brawl", "yours", 1.389566),
        ("Rotting Regisaur", "commander", "yours", 1.314666),
    ],
)
def test_the_cards_lost_equal_the_hand_values(name, board, part, hand):
    got = di.cards_lost(_card(name), BOARDS[board])
    assert _near(getattr(got, part), hand)
    other = "yours" if part == "theirs" else "theirs"
    assert getattr(got, other) == 0


@pytest.mark.parametrize(
    ("board", "theirs", "yours"),
    [
        # Rankle's Prank's mode "Each player discards two cards": opponents' hands
        # and your own hand by turn, two parts never added (a snapshot addition)
        ("limited", 1.31841, 1.402295),
        ("commander", 3.507277, 1.169092),
    ],
)
def test_each_players_discard_reads_both_parts_apart(board, theirs, yours):
    got = di.cards_lost(_card("Rankle's Prank"), BOARDS[board])
    assert _near(got.theirs, theirs)
    assert _near(got.yours, yours)


def test_the_exiled_card_is_read_once_when_a_later_permission_names_it():
    """Rashmi and Ragavan's "Then you may cast the exiled card without paying its
    mana cost if ... If you don't cast it this way, you may cast it this turn.":
    one card, one play link (the base's), never two (a snapshot addition)."""
    card = _card("Rashmi and Ragavan")
    plays = [link for link in card_draw_links(card) if link.route == "play"]
    assert [(link.window, link.free) for link in plays] == [("turn", False)]


def test_an_impulse_on_the_exiled_card_itself_is_a_card_gained():
    """Urza, Lord High Artificer's "{5}: Shuffle your library, then exile the top
    card. Until end of turn, you may play that card without paying its mana cost."
    (phase's ``TrackedSetFiltered`` of the exiled card): the existing impulse
    reading, a free play at the longer window's stated share (hand 0.113738)."""
    card = _card("Urza, Lord High Artificer")
    (play,) = [link for link in card_draw_links(card) if link.route == "play"]
    assert (play.window, play.free, play.from_zone) == ("turn", True, "Exile")
    assert _near(di.cards_gained(card, im.LIMITED), 0.113738)


# ── the facts ───────────────────────────────────────────────────────────────────
def test_a_revealed_hand_discard_is_one_opponents_chosen_card():
    (link,) = _lost("Duress")
    assert (link.whose, link.chooser, link.amount, link.one_player) == (
        "theirs",
        "you",
        1,
        True,
    )
    assert set(link.takes_filter) == {"noncreature", "nonland"}


def test_each_opponents_discard_names_no_one_player():
    (link,) = _lost("Burglar Rat")
    assert (link.whose, link.chooser, link.one_player) == ("theirs", "", False)


def test_a_random_discard_says_so():
    (link,) = _lost("Hypnotic Specter")
    assert link.discard_random


@pytest.mark.parametrize("name", ["Faithless Looting", "Wheel of Fortune"])
def test_a_discard_a_gain_carries_is_no_discard_link(name):
    """A loot's discards and a wheel's hand are that gain's ``discards`` / ``hand``
    (``draws._takes``): never a second reading."""
    assert _lost(name) == []


# invariant: an exile that gives nothing back keeps the word it had
def test_an_exile_from_a_revealed_hand_is_a_card_lost_with_its_word():
    got = di.cards_lost(_card("Nimble Larcenist"), im.LIMITED)
    assert got.theirs > 0
    assert di.EXILED in got.words


# ── unsized ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Bottomless Pit", di.EVERY_PLAYERS_STEP),
    ],
)
# invariant: a filter still unread keeps its word (batch B7 reads Collective Brutality)
def test_an_unread_discard_reads_zero_with_its_word(name, word):
    got = di.cards_lost(_card(name), im.LIMITED)
    assert (got.theirs, got.yours) == (0, 0)
    assert word in got.left


# ── the parts: never added, QUICK PASS, the coverage row ────────────────────────
# invariant: a printed number stays read; Syphon Mind's count can be none (test_links_least)
def test_the_parts_are_never_added_and_the_gain_keeps_its_status():
    """Mindculling: "You draw two cards and target opponent discards two cards." Its
    draw stays the cards-gained figure with its own status; the opponents' discards are
    a part of their own, QUICK PASS."""
    card = _card("Mindculling")
    figures = {f.part: f for f in DRAW.read(card, im.LIMITED, None)}
    assert figures["yours"].value == di.cards_gained(card, im.LIMITED)
    assert figures["yours"].status == "stated"
    assert figures["theirs: cards lost"].value > 0
    assert figures["theirs: cards lost"].status == fm.QUICK == di.QUICK
    assert figures["theirs: cards lost"].unit == fm.CARDS_LOST


def test_a_target_player_is_read_as_one_opponent_with_its_word():
    figures = {f.part: f for f in DRAW.read(_card("Thoughtseize"), im.LIMITED, None)}
    assert di.TARGET_PLAYER in figures["theirs: cards lost"].words
    assert figures["yours"].value == 0


def test_a_discard_unit_is_covered_by_a_quick_pass_reading():
    (unit,) = cv.classify(fm.card_row(_card("Duress")))
    assert unit.cls == cv.A
    assert cv.covered_input([unit]) == fm.QUICK


# ── the review's fix round (G293): what a discard is not, and what it does not cover ──
def _unsized(name: str, word: str, boards=("limited", "brawl", "commander")) -> None:
    card = _card(name)
    for board in boards:
        got = di.cards_lost(card, BOARDS[board])
        assert (got.theirs, got.yours) == (0, 0), (name, board)
        assert word in got.left, (name, board)


# (Momentum Breaker's, an opponent's alone, is read since the packet p3-worth)
@pytest.mark.parametrize("name", ["Plaguecrafter"])
def test_the_arm_for_the_players_who_cant_is_an_exclusive_outcome(name):
    """G293.1: "Each player (opponent) who can't discards a card" is the arm of a
    player who could not do the instruction before it: both parts 0, the
    exclusive-outcome word."""
    _unsized(name, di.AN_OUTCOME)
    (link,) = _lost(name)
    assert link.avoided == "scope_failed"


def test_momentum_breakers_arm_is_the_opponents_not_each_player():
    (link,) = _lost("Momentum Breaker")
    assert link.whose == "theirs"
    (link,) = _lost("Plaguecrafter")
    assert link.whose == "each"


@pytest.mark.parametrize(
    "name",
    [
        # "or sacrifice a permanent": a land serves, an offer nobody counted
        "Zoyowa Lava-Tongue",
    ],
)
# invariant: an offer nobody counted reads what it read
def test_one_arm_of_a_choice_is_an_exclusive_outcome(name):
    """G293.2: an opponent's discard that is one arm of a choice ("may discard a card or
    sacrifice a permanent") reads 0 with the exclusive-outcome word, on every board."""
    _unsized(name, di.AN_OUTCOME)
    assert {link.avoided for link in _lost(name)} == {"choice"}


@pytest.mark.parametrize(
    ("name", "other"),
    [
        ("Highway Robbery", "Land"),
        ("Vision of Love", "Artifact"),
        ("Chandra, Spark Hunter", "Artifact"),
    ],
)
def test_one_arm_of_your_own_price_is_the_gains_price(name, other):
    """ "You may discard a card or sacrifice a land. If you do, draw two cards": no loss
    beside the draw, but what the draw is paid with, one way of the two."""
    assert not _lost(name)
    (draw,) = [k for k in card_draw_links(_card(name)) if k.route == "draw"]
    assert (draw.discards, draw.discard_when, draw.or_pays) == (1, "cost", (other,))


def test_a_discard_only_if_an_opponent_attacks_is_an_exclusive_outcome():
    """G293.2: Davriel, Soul Broker's "whenever an opponent attacks you … they
    discard a card": the tree's delayed trigger watches an opponent's attack."""
    _unsized("Davriel, Soul Broker", di.AN_OUTCOME)
    assert {link.avoided for link in _lost("Davriel, Soul Broker")} == {"attack"}


@pytest.mark.parametrize(
    "name", ["Elite Spellbinder", "Zero, Incorporeal Sensate", "Invasion of Gobakhan"]
)
def test_a_card_its_owner_may_still_play_is_taxed_not_lost(name):
    """G293.3: "For as long as that card remains exiled, its owner may play it": the
    card is not lost, so both parts are 0 with a word of its own."""
    _unsized(name, di.OWNER_MAY_PLAY)
    assert all(link.owner_plays for link in _lost(name))


def test_an_exile_until_the_source_leaves_is_lost_for_that_long():
    """G293.3 does not touch G279.6's kind: Tidehollow Sculler's card is back when
    it leaves, read as lost for the share of the game it is away."""
    (link,) = _lost("Tidehollow Sculler")
    assert not link.owner_plays
    got = di.cards_lost(_card("Tidehollow Sculler"), im.LIMITED)
    assert 0.36 < got.theirs < 0.46
    assert di.EXILED_UNTIL in got.words


@pytest.mark.parametrize("board", ["limited", "brawl", "commander"])
def test_a_discard_that_pays_for_a_play_is_given_up_no_more_than_the_play_is_used(
    board,
):
    """G293.5: Party Thrasher's discard is the ``spends`` supply of its play: the
    cards given up never exceed that link's uses (the play's own profile)."""
    card = _card("Party Thrasher")
    play = next(link for link in card_draw_links(card) if link.route != "discard")
    used = sum(count for _turn, count in di._use_profile(play, card, BOARDS[board]))
    got = di.cards_lost(card, BOARDS[board])
    assert 0 < got.yours <= used * di.delivered_share(play)


def test_the_land_share_is_a_pinned_stated_input_on_every_board():
    """G293.6: ``general_inputs.json`` ``stated.hand_land_share``, 0.425; the Board
    reads it and the part's notes name it, the cast mix and the opposing hand."""
    assert im.inputs()["stated"]["hand_land_share"]["value"] == 0.425
    assert all(board.hand_land_share == 0.425 for board in BOARDS.values())
    card = _card("Inquisition of Kozilek")
    link = _lost("Inquisition of Kozilek")[0]
    for name, board in BOARDS.items():
        noted: list[str] = []
        di.link_lost(card, link, board, note=noted.append)
        assert {di.LAND_SHARE, di.CAST_MIX, di.OPPOSING_HAND} <= set(noted)
        assert di.input_status(di.LAND_SHARE, board) == "stated"
        assert di.input_status(di.CAST_MIX, board) == (
            "measured" if name == "limited" else "carried"
        )
        assert di.input_status(di.OPPOSING_HAND, board) == (
            "measured" if name == "limited" else "stated"
        )


def test_a_mana_value_filter_reads_its_share_of_the_opposing_cast_mix():
    """F5: Inquisition of Kozilek (a nonland card of mana value 3 or less, the
    caster chooses): 1 - (1 - 0.575 x mean_mv_le3 / mean_any) ** their hand on the
    cast turns, one opponent: 0.547512 by hand (the review's ``byhand.py``)."""
    got = di.cards_lost(_card("Inquisition of Kozilek"), im.LIMITED)
    assert _near(got.theirs, 0.547512)


def test_a_yours_only_mandatory_discard_unit_is_covered():
    """F5 / G293.4: a drawback discard of yours ("When this creature enters, discard
    a card") covers its unit, as G279.3 reads it."""
    (unit,) = cv.classify(fm.card_row(_card("Bloodrage Brawler")))[:1]
    assert unit.cls == cv.A
    assert cv.covered_input([unit]) == fm.QUICK


# invariant: this card's price is read and its effect is not, on the base too (The
# Restoration of Eiganjo's return is counted since packet-cards-1: "a permanent card")
@pytest.mark.parametrize("name", ["Ghitu Embercoiler"])
def test_an_optional_price_alone_does_not_cover_its_unit(name):
    """G293.4: "you may discard a card. If you do …" with no number for what it pays
    for is a price read and an effect not: its unit is Z (not covered), the draw
    family among its readers, where another link of the unit counts none."""
    rows = cv.classify(fm.card_row(_card(name)))
    assert any(
        unit.cls == cv.Z and "draw" in unit.families.split(",") for unit in rows
    ), name


def test_the_price_only_word_says_its_price_is_read_and_its_effect_is_not():
    """Ghitu Embercoiler's unit has no other link: the draw family's word names it."""
    rows = cv.classify(fm.card_row(_card("Ghitu Embercoiler")))
    assert any(di.PRICE_ONLY in unit.sub for unit in rows)
    assert di.PRICE_ONLY.endswith("its price is read, its effect is not")


@pytest.mark.parametrize(
    "name",
    [
        # the play its discard pays for is counted
        "Party Thrasher",
        # its counter under "if you do" is read by the quick pass's condition value
        # (batch Q1), so the unit is counted beside the price
        "Olivia, Mobilized for War",
        # only its trample is read; the +1/+1 counter keeps its word
        "Inti, Seneschal of the Sun",
    ],
)
# invariant: the rows left of the list; Furyblade Vampire's line is open now
def test_an_optional_price_beside_a_counted_link_keeps_its_unit_covered(name):
    rows = cv.classify(fm.card_row(_card(name)))
    assert any(unit.cls == cv.A and "draw" in unit.families for unit in rows), name
