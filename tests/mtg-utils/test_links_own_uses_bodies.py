"""Tokens, made bodies, arrivals, mana and costs read a card's own counts in limited
(ADR-0070's amendment "a counted maker makes as often as it did"). Real cards against
``data/own_counts.json``; each figure is worked by hand from the card's uses a copy
there."""

import math
from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout
from mtg_utils._analysis.card_reads import whole
from mtg_utils._analysis.links import animated as an
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import arriving_bodies as arb
from mtg_utils._analysis.links import back_face as bf
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import gates, ways
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import made_body_impact as mb
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links import new_shape as ns
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import token_counts as tc
from mtg_utils._analysis.links.bodies import card_body_links
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._card_ir.trees import trees_for

COUNTED = BOARDS["limited"]


def _figure(name, *key, board=COUNTED):
    """A readout's figure by (family, part), the units of a part added."""
    readout = value_readout.card_readout(testkit.test_card(name), board)
    return math.fsum(
        one.value
        for family in readout.families
        for one in family.figures
        if (family.family, one.part) == key
    )


def _makes(name, unit, board=COUNTED):
    """How often a card's line at ``unit`` makes its tokens."""
    card = testkit.test_card(name)
    made = [b for b in card_body_links(card) if b.made_in.endswith(f"|{unit}")]
    return math.fsum(n for _turn, n in im.body_use_turns(card, made[0], board))


# ── Tokens ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "unit", "uses"),
    [
        ("Krenko, Mob Boss", 0, 1.015),  # a tap with no price
        ("Secluded Starforge", 2, 0.831),  # {5} and a tap of a land
        ("Uneasy Alliance", 0, 0.318),  # it ends the card, dearly
        (
            "Bridled Bighorn",
            0,
            0.478,
        ),  # attacks while saddled: no share of attacks on top
        ("Mardu Hordechief", 0, 0.791),  # "if you attacked this turn" (CR 603.4)
        ("Searslicer Goblin", 0, 2.219),  # the same asked at each end step
        ("Broodrage Mycoid", 0, 0.642),  # a ceiling, its condition not taken off again
        ("Kavaron Harrier", 0, 0.814),  # 1.162 attacks, "you may pay {2}" at .7
        ("Iroh, Tea Master", 1, 1.928),  # 2.754 combats, "when you do" at .7
        # a ceiling of .686 end steps after a death, "you may pay {1}" alone at .7
        # .416 creature cards discarded, no more, "you may pay {2}" alone at .7
        ("Wharf Infiltrator", 1, 0.291),
    ],
)
def test_a_line_makes_its_tokens_as_often_as_it_was_logged(name, unit, uses):
    assert _makes(name, unit) == pytest.approx(uses, abs=0.01)


# invariant: a graveyard is counted nowhere, so the line stays the cap it was
def test_a_maker_under_its_ceiling_stands():
    """Essence Anchor, "Activate only during your turn and only if a card left your
    graveyard this turn": 1.339 a copy in decks that empty theirs, and nobody can count
    how often the average deck's does: ours stays, under it."""
    card = testkit.test_card("Essence Anchor")
    assert oc.use(card, "Essence Anchor|0").mark == oc.CEILING
    assert 0.5 < _makes("Essence Anchor", 0) < 0.7


def test_a_maker_asked_for_what_every_deck_has_makes_as_often_as_it_did():
    """Death-Priest of Myrkul, "if a creature died this turn": one dies on .41 of the
    average deck's turns and of her own players' alike, so her .686 uses stand (ours
    were .54), {1} paid in .7 of them."""
    made = _makes("Death-Priest of Myrkul", 0)
    assert made == pytest.approx(0.686 * 0.7, abs=0.005)


def test_each_token_is_worth_what_it_is_on_the_turn_it_was_made():
    """Krenko's taps fall on the count's own turns, the most of them on the sixth."""
    card = testkit.test_card("Krenko, Mob Boss")
    used = dict(im.body_use_turns(card, card_body_links(card)[0], COUNTED))
    assert max(used, key=used.get) == 6
    assert used[6] == pytest.approx(0.175, abs=0.001)


def test_a_token_for_each_counter_its_own_line_puts_there_grows_by_the_counted_uses():
    """Assemble the Legion's n-th upkeep makes n Soldiers. 2.007 upkeeps on .739 copies
    cast are 2.7 of one that came: were every stay as long, 1 + 2 + .7 x 3 = 5.1, 3.8 a
    card; were each upkeep the last by the same chance, 7.4, 5.5 a card. Stays are more
    uneven still, for a copy that comes early has the more turns ahead."""
    assert _makes("Assemble the Legion", 0) == pytest.approx(6.2, abs=0.7)


def test_two_arms_of_one_paragraph_are_shares_of_the_same_copies():
    """Ponyback Brigade enters face up or is turned up (.514 a copy, both), three
    Goblins each time; Autarch Mammoth enters or attacks (1.171), one Elephant; Warped
    Tusker is cast or cycled (.645), one Spawn."""
    assert _figure("Ponyback Brigade", "tokens", "yours") == pytest.approx(
        1.54, abs=0.02
    )
    assert _figure("Autarch Mammoth", "tokens", "yours") == pytest.approx(
        1.171, abs=0.01
    )
    assert _figure("Warped Tusker", "tokens", "yours") == pytest.approx(0.645, abs=0.01)


def test_a_maker_other_cards_set_off_is_not_raised():
    """Crawling Sensation's Insects come with a land milled: 1.989 a copy where its deck
    is built for it, and no average deck does more; Akroan Crusader's heroic stays at
    what the average deck aims at it."""
    assert _makes("Crawling Sensation", 1) <= 1.99
    card = testkit.test_card("Mischievous Mystic")
    (made,) = card_body_links(card)
    assert oc.on(card, made, COUNTED).own_use.mark == oc.PRINTED_ONLY
    assert im.body_worth(card, made, COUNTED) == im.body_worth(card, made, LIMITED)


def test_a_second_cast_makes_no_token_its_count_holds_already():
    """Eusocial Engineering's landfalls, 2.719 a copy over both its casts (warp): the
    second cast answers 0, and says why."""
    name = "Eusocial Engineering"
    assert _figure(name, "tokens", "yours") == pytest.approx(2.719, abs=0.01)
    readout = value_readout.card_readout(testkit.test_card(name), COUNTED)
    assert not readout.not_read
    assert (
        ct.IN_ITS_OWN_COUNT == "its lines' own counts hold what the second cast brings"
    )


def test_a_price_is_paid_as_often_as_its_tokens_are_made():
    """Westvale Abbey: "{5}, {T}, Pay 1 life: Create a 1/1", .530 a copy (G793 (2))."""
    name = "Westvale Abbey // Ormendahl, Profane Prince"
    assert _figure(name, "tokens", "yours") == pytest.approx(0.530, abs=0.01)
    assert _figure(name, "life", "yours") == pytest.approx(-0.530, abs=0.01)


# invariant: the counts are limited's alone
def test_the_kinds_board_reads_no_count_of_a_maker():
    for name in ("Krenko, Mob Boss", "Uneasy Alliance", "Assemble the Legion"):
        card = testkit.test_card(name)
        for made in card_body_links(card):
            off = tc.at_its_count(card, made, LIMITED, ((3, 0.5),))
            assert off == ((3, 0.5),)
            assert oc.on(card, made, LIMITED).own_use is None


# ── Bodies that are no token ─────────────────────────────────────────────────


def _wakes(name, board=COUNTED):
    """The uses of a card's one made-body link, what the number takes off after its
    line's own condition with them."""
    card = testkit.test_card(name)
    (link,) = mb.card_made_body_links(card)
    link = mb.at_its_best_x(card, oc.on(card, link, board), board)
    used = math.fsum(n for _turn, n in mb._used_on(card, link, board))
    delivered = mb.chance(replace(link, conditional=False, branch=()))
    return used * mb._chance(card, link, board) / delivered


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        ("Den of the Bugbear", 0.645),  # {3}{R}: a 3/2 until end of turn
        ("Hall of Storm Giants", 0.496),  # {5}{U}: our mana gave it .086
        ("Restless Spire", 0.424),  # {U}{R}: our mana gave it .521
        ("Mutavault", 1.033),
        ("Ba Sing Se", 1.45),  # {2}{G}, {T}: earthbend 2
        ("Easterling Vanguard", 0.608),  # as it dies, amass 1
        ("Defiant Survivor", 0.588),  # "if this creature is tapped" (CR 603.4)
        ("Case of the Filched Falcon", 0.474),  # its own "solved" asked once
        ("Tatyova, Steward of Tides", 1.081),  # "if you control seven or more lands"
        # a line that asks what else there is comes down to its count, no lower
        ("Cavernous Maw", 0.320),
    ],
)
def test_a_body_that_is_no_token_is_made_as_often_as_it_was_logged(name, uses):
    assert _wakes(name) == pytest.approx(uses, abs=0.01)


# invariant: a deck built for the card sets it off, ours stays
def test_a_body_other_cards_set_off_is_not_raised():
    """Bothersome Noisemaker's amass waits for a noncreature spell (1.829 a copy in a
    deck built for it), Hedge Whisperer's land for evidence, which nobody counted: ours
    stay."""
    for name in ("Bothersome Noisemaker", "Hedge Whisperer"):
        assert _wakes(name) == pytest.approx(_wakes(name, LIMITED), abs=0.001)


# red before: both stood at our own reading, .468 and .277
def test_a_body_that_asks_what_its_player_has_wakes_at_the_average_decks_share():
    """Tough Cookie's animation asks for a noncreature artifact of yours, on .832 of the
    average deck's turns with a Cookie (and its Food) out and on .877 of its players':
    .656 x .949. Barad-dûr's for a creature that died, alike in both."""
    assert _wakes("Tough Cookie") == pytest.approx(0.656 * 0.949, abs=0.001)
    assert _wakes("Barad-dûr") == pytest.approx(0.686, abs=0.001)


def test_each_amass_of_the_count_is_a_body_or_a_counter_more():
    """Orcish Bowmasters amasses 1.124 times a copy on .869 casts: a 1/1 Army worth 13
    points on turn 2 (.19 of the casts), 9.5, 6.8, 6.4, 5.9 and 5.2 on the next five (.1
    each), less later: 6.2 a copy; and .26 times one counter more, 1.7 points: .4.
    Easterling Vanguard amasses as it dies, .608 times: .608 x 6 = 3.6."""
    part = "bodies made (no token)", "yours"
    assert 6.0 < _figure("Orcish Bowmasters", *part) < 7.2
    assert _figure("Easterling Vanguard", *part) == pytest.approx(3.6, abs=0.4)


def test_a_counted_use_pays_the_x_its_turn_pays():
    """Lair of the Hydra, "{X}{G}: becomes an X/X Hydra", .671 a copy: with X the mana
    past {G} and its own (it attacks), 2 on own turn 4 and 4.7 on own turn 8, a body of
    about 4/4 for a turn: some 3.2 points a use at .95, no 20/20."""
    name = "Lair of the Hydra"
    assert _wakes(name) == pytest.approx(0.671, abs=0.01)
    assert 1.6 < _figure(name, "bodies made (no token)", "yours") < 2.7
    # {G}, its own mana and about four of X, a little over half with a use
    assert -2.2 < _figure(name, "bodies made (no token)", "the bodies' mana") < -1.1


def test_what_a_woken_body_costs_is_paid_as_often_as_it_wakes():
    """Den of the Bugbear pays {3}{R} and its own mana .645 times: 3.2 mana, a third to a
    half of it with another use."""
    spent = _figure("Den of the Bugbear", "bodies made (no token)", "the bodies' mana")
    assert 0.25 * 3.2 < -spent < 0.6 * 3.2


# ── A card that pays to be another creature ──────────────────────────────────


def _paid_turning(name):
    """How a card pays to be the creature it is not printed as."""
    card = whole(testkit.test_card(name))
    how = an.becomes(card)
    return card, bf.turning(card) if how is None else an._turning(card, how)


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        ("Invasion Submersible", 0.822),  # exhaust, waterbend {3}: a 3/3 for good
        ("Great Hall of the Biblioplex", 0.325),  # {5}: a 2/4, below its kind's
        ("Balamb Garden, SeeD Academy // Balamb Garden, Airborne", 0.450),
    ],
)
def test_each_payment_of_the_count_turns_one_copy(name, uses):
    """The shares that have paid by each own turn, times the copies out on it, add up to
    the counted payments, but for the last ones: on own turn 10 and after more are
    counted than our stay leaves copies that have not paid."""
    card, how = _paid_turning(name)
    board = ways.as_cast(card, COUNTED)
    assert math.fsum(how.uses) == pytest.approx(uses, abs=0.001)
    came, value = 0.0, im.printed_value(card)
    for cast, profile in bp.profiles(card, board):
        before = 0.0
        for turn, weight in profile:
            now = bf.turned(how, board, cast, turn, value)
            assert before <= now <= 1
            came += weight * (now - before)
            before = now
    assert uses - sum(how.uses[9:]) < came < uses + 0.001


def test_a_vehicle_that_wakes_is_one_more_creature_and_no_more():
    """Invasion Submersible: .82 payments of .88 casts, a turn or two after it. A 3/3 of
    the third turn is worth some 14 points a copy cast, so 10 to 13 a card; read with an
    artifact's longer stay it was 15. {3} each time, about half of it with a use."""
    name = "Invasion Submersible"
    assert 10 < _figure(name, "creature body", "yours") < 13
    assert 0.95 < -_figure(name, "creature body", "waking's mana") < 1.4


def test_a_turning_with_phyrexian_mana_is_paid_as_often_as_it_was():
    """Order of the Mirror, "{3}{W/P}: Transform", .480 a copy: 2 life each (CR 107.4f)."""
    paid = _figure(
        "Order of the Mirror // Order of the Alabaster Host",
        "creature body",
        "turning's life",
    )
    assert paid == pytest.approx(-0.96, abs=0.01)


def test_a_step_of_its_own_body_is_taken_as_often_as_it_was():
    """Evolved Sleeper's "{B}: becomes a 2/2" .852 a copy, its {1}{B} after it."""
    card = testkit.test_card("Evolved Sleeper")
    tree = trees_for(card)[0]
    steps = [step for step, _body in ns.bodies(card, tree)]
    assert math.fsum(ns.turning(card, steps[0]).uses) == pytest.approx(0.852, abs=0.001)
    readout = value_readout.card_readout(card, COUNTED)
    (said,) = [
        figure.words
        for family in readout.families
        for figure in family.figures
        if figure.part == "waking's mana"
    ]
    assert "counted: 0.85 a copy, DMU" in " ".join(said)


def test_a_price_of_what_else_there_is_keeps_its_own_share():
    """Kindly Stranger turns at delirium: .393 a copy at most, and nobody counted the
    graveyards; her back's "when this transforms into" was logged .378 times a copy, and
    is that turning. Westvale Abbey gives five creatures up to turn, which its players
    have no oftener than anyone: .228."""
    _card, how = _paid_turning("Kindly Stranger // Demon-Possessed Witch")
    assert sum(how.uses) == pytest.approx(0.378, abs=0.001)
    _card, how = _paid_turning("Westvale Abbey // Ormendahl, Profane Prince")
    assert sum(how.uses) == pytest.approx(0.228, abs=0.001)


def test_the_kinds_board_reads_no_payment_of_the_card():
    card, how = _paid_turning("Invasion Submersible")
    bare = replace(how, uses=())
    for turn in range(3, 9):
        assert bf.turned(how, LIMITED, 3, turn, 3) == bf.turned(
            bare, LIMITED, 3, turn, 3
        )
    assert not an.paid_said(card, LIMITED)


# ── What comes back or is put into play ──────────────────────────────────────


def _put(name, board=COUNTED):
    """(what a card's line puts onto the battlefield a game, its bodies' worth)."""
    card = testkit.test_card(name)
    got = arb.arrivals(card, ways.as_cast(card, board))
    return got.yours_creature.value, got.presence.value


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        ("Reassembling Skeleton", 1.2815),  # {1}{B} from the graveyard
        ("Tunnel Rats", 0.4009),
        ("Unstoppable Slasher", 0.6531),  # it dies and comes back
        ("Molten Gatekeeper", 0.2847),  # unearth
        ("Bloodghast", 0.8338),  # a land of yours comes
        # its return after a return is in the count
        ("Nine-Lives Familiar", 1.7022),
    ],
)
def test_a_card_comes_back_as_often_as_it_was_logged(name, uses):
    assert _put(name)[0] == pytest.approx(uses, abs=0.01)


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        # "return target creature card": without one there is no use to log
        ("Broodheart Engine", 0.5156),
        ("Whip of Erebos", 0.7423),
        ("Cleric Class", 0.3648),
        # "with mana value less than or equal to ...": the bound is on the target
        ("Alesha, Who Laughs at Fate", 1.1436),
        # two in three of its offers were declined
        ("Zoraline, Cosmos Caller", 0.5688),
    ],
)
def test_a_counted_return_of_a_target_found_its_card(name, uses):
    assert _put(name)[0] == pytest.approx(uses * 0.95, abs=0.01)


def test_a_search_that_was_paid_for_found_its_card():
    """{4}{W}{W} and the Captain itself for an Equipment of the library, .118 times a
    copy: nobody pays that to find none, and few decks hold one by chance (.18). Godo's
    search is free as it enters, .686 times, whatever is left there."""
    put = _figure("Honored Knight-Captain", "arrivals", "yours noncreature")
    assert put == pytest.approx(0.1177 * 0.95, abs=0.003)
    assert 0.3 < _figure("Godo, Bandit Warlord", "arrivals", "yours noncreature") < 0.6


def test_a_put_chosen_as_it_resolves_is_logged_with_none_in_hand():
    """ "You may put a creature card with lesser power from your hand onto the
    battlefield" (CR 608.2c): 1.07 attacks, each with a creature card in hand in .7."""
    puts, _worth = _put("Shadowfax, Lord of Horses")
    assert 0.6 < puts < 0.85


def test_a_condition_asked_as_it_resolves_is_still_asked():
    """Barrowin attacks .59 times whether or not a dungeon is completed."""
    assert 0.046 < _put("Barrowin of Clan Undurr")[0] < 0.1


def test_a_return_other_cards_set_off_is_only_brought_down():
    """Three Clues given up in a turn, .017 a game (it read .53), .757 of it in the
    average deck; the condition is in the count, and the number takes off it only that a
    creature card is in the hand (.63)."""
    three_clues = 0.0169 * 0.757 * 0.95 * 0.63
    assert _put("Briarbridge Patrol")[0] == pytest.approx(three_clues, abs=0.001)
    assert _put("Briarbridge Patrol", LIMITED)[0] > 0.4
    # a combat it did damage in, the opponent at 10 or less: .013
    assert _put("Bloodfeather Phoenix")[0] <= 0.0128


def test_a_card_that_comes_back_too_soon_stands_once():
    """The Skeleton comes back 1.28 times; a creature of its cost has left and not come
    back in fewer: the rest came while the body number holds the first one in play."""
    card = testkit.test_card("Reassembling Skeleton")
    board = ways.as_cast(card, COUNTED)
    link = ar.links_on(card, board)[0]
    turns = list(arb.returns(arb.PAID, 2, card, board, link))
    soon = math.fsum(n for _turn, n in arb._back_too_soon(turns, card, board))
    assert 0.3 < soon < 0.8
    body = bp.usual(arb.cb.card_body(card))
    whole = math.fsum(n * arb.body_worth(body, card, board, t) for t, n in turns)
    assert _put("Reassembling Skeleton")[1] < whole
    # and all of its bodies together are worth no more than one that never leaves
    once = _figure("Reassembling Skeleton", "body", "creature body")
    stands = math.fsum(
        reach * sum(p for _s, _p, p in bp.rents_on(body, board, turn))
        for turn, reach in enumerate(board.reaches)
        if turn > 1
    )
    assert once + _put("Reassembling Skeleton")[1] < stands


# invariant: nothing held the reach of the turn a copy is given up on
def test_a_copy_gone_in_a_game_that_has_ended_comes_back_no_more():
    """Teacher's Pest comes back .744 times, worth 4.2 points. Its bodies leave .68 times
    a copy, .05 of them in games that end before {B}{G} brings them back: .12 returns come
    while the body number has the Pest in play still, and give up some 6 points each."""
    returned, points = _put("Teacher's Pest")
    assert returned == pytest.approx(0.744, abs=0.01)
    assert 3.2 < points < 3.7


def test_a_return_is_paid_as_often_as_it_came():
    """{1}{B} for each of 1.28 returns, at the share of the mana that had a use."""
    card = testkit.test_card("Reassembling Skeleton")
    counted, _cards = arb.asked(card, ways.as_cast(card, COUNTED))
    kinds, _cards = arb.asked(card, ways.as_cast(card, LIMITED))
    assert counted / kinds == pytest.approx(1.2815 / 0.62, rel=0.25)


def test_a_return_gives_its_cards_up_as_often_as_it_came():
    """Haunted Dead: "{1}{B}, Discard two cards: Return this card", .437 a copy, two
    cards each, .95 of them of worth."""
    given = _figure("Haunted Dead", "card draw", "yours: cards given up")
    assert given == pytest.approx(0.437 * 2 * 0.95, abs=0.02)


# invariant: Brawl, Commander and the kind's board keep their figures
def test_the_kinds_board_reads_no_count_of_a_return():
    assert _put("Reassembling Skeleton", LIMITED)[0] < 0.7
    assert _put("Whip of Erebos", LIMITED)[0] < 0.4


# ── Mana ─────────────────────────────────────────────────────────────────────


def _mana(name, index=0, *, counted=True):
    """A mana line's uses a seen copy, and the mana of it that had a use; the same casts
    with no line's own count read, where not ``counted``."""
    card = testkit.test_card(name)
    board = replace(ways.as_cast(card, COUNTED), own_counts=counted)
    link = mi.counted_links(card)[index]
    uses = math.fsum(n for _turn, n in mi.card_use_turns(link, card, board))
    return uses, mu.link_used(link, card, board)[0]


@pytest.mark.parametrize(
    ("name", "uses"),
    [
        ("Rubble Rouser", 1.172),  # mana that is logged: it deals 1 damage too
        ("Hoarding Ogre", 0.925),  # attacks, a die rolled each time
        ("Shambling Ghast", 0.717),  # deaths that chose the Treasure
        ("Solemn Simulacrum", 0.895),  # arrivals, a land each
        ("Mobile Homestead", 1.481),  # attacks, a land looked for each time
    ],
)
# invariant: the mana ability among the cards has a test of its own
def test_a_logged_line_makes_its_mana_as_often_as_it_was_used(name, uses):
    assert _mana(name)[0] == pytest.approx(uses, abs=0.01)


def test_a_mana_ability_has_no_count():
    """A tap for mana under max speed uses no stack (CR 605.1a, 605.3b): the .061 and
    .197 uses a copy the log lists are no count of it, and the program that writes the
    file is told of no such line. A loyalty ability that adds mana is no mana ability,
    and one that does something else besides is logged for that."""
    for name in ("Endrider Catalyzer", "Howlsquad Heavy"):
        card = testkit.test_card(name)
        assert oc.use(card, f"{name}|0") is None
        assert all(f"{name}|0" not in line.units for line in oc.lines(card))
    assert oc.lines(testkit.test_card("Howlsquad Heavy"))  # its Goblins are counted
    for name in ("Chandra, Hope's Beacon", "Xenagos, the Reveler", "Ether"):
        assert oc.use(testkit.test_card(name), f"{name}|0") is not None


@pytest.mark.parametrize(
    ("name", "paid"),
    [
        ("Aftermath Analyst", 0.236),  # for lands, however many
        ("Honored Knight-Captain", 0.118),  # for a search, whatever it finds
        # "you may sacrifice it. When you do", .188 of .779 hits, for a card or a Treasure
        ("Gorbag of Minas Morgul", 0.779 * 0.188),
    ],
)
def test_what_is_given_up_goes_as_often_as_the_line_was_used(name, paid):
    given = _figure(name, "removal", "yours: paid")
    assert given == pytest.approx(paid, abs=0.002)


# invariant: mana without a count of its own reads as before the counts
def test_a_mana_ability_the_log_lists_a_few_times_keeps_its_turns():
    """Endrider Catalyzer comes .891 times a copy and is out for 2.7 turns after the one
    it came on, of which .42 end at max speed (``max_speed.json``): 1.1 taps, 2.2 mana,
    a third of it spent."""
    made = _figure("Endrider Catalyzer", "mana", "made")
    assert 1.7 < made < 2.8
    assert 0.2 * made < _figure("Endrider Catalyzer", "mana", "had a use") < 0.5 * made


# invariant: a range that a stock in the games of every turn is outside of
def test_the_mana_of_a_counted_line_is_spent_on_the_turns_it_came():
    """A Treasure a death, in a game that reached its turn: one of the first four turns
    is spent in .92 of them, of the fifth in .8, the sixth .69, the seventh .58, the
    eighth .48, later ones in about .3. Of .23, .10, .09, .09, .06 and .14 that is .48.
    The Rouser's red mana goes with the turn: a share of .2 to .46 of it had a use."""
    made, used = _mana("Shambling Ghast")
    assert made == pytest.approx(0.717, abs=0.01)
    assert used == pytest.approx(0.48, abs=0.03)
    made, used = _mana("Rubble Rouser")
    assert 0.2 * made < used < 0.46 * made


def test_a_tap_for_mana_keeps_the_turns_the_other_tap_leaves():
    """The Survivor's mill was paid for .11 times a copy, the Heirloom gave trample 1.09
    times: on those turns neither can be tapped for mana (CR 107.5). The Survivor's mill
    waits a turn as its mana does (CR 302.6): every one of those turns was open to it."""
    for name, taken in (("Pelargir Survivor", 0.11), ("Herd Heirloom", 1.094)):
        gone = _mana(name, counted=False)[0] - _mana(name)[0]
        assert gone == pytest.approx(taken, abs=0.01)


def test_mana_that_costs_the_card_gets_what_the_other_ending_leaves():
    """Courier's Briefcase was cast .846 times a copy, gave .149 of them up for three
    cards and lay there as the game ended .27 of the times it came (.228): .47 at most
    were sacrificed for mana."""
    assert _mana("Courier's Briefcase")[0] == pytest.approx(0.469, abs=0.01)
    assert _mana("Courier's Briefcase", counted=False)[0] > 0.8


# invariant: a tap for mana alone is hardly logged
def test_mana_with_nothing_beside_it_that_was_counted_stays():
    """Mind Stone's own cards end it, and are a ceiling on another ability's reading:
    its taps stay; and what adds mana to a tap for mana uses no stack (CR 605.4a), so
    no log can say how often Badgermole Cub's second ability went off."""
    for name in ("Mind Stone", "Badgermole Cub"):
        assert _mana(name) == _mana(name, counted=False)


def test_a_ceiling_on_another_tap_was_a_tap_all_the_same():
    """Potioner's Trove gains life by a second tap, only after an instant or a sorcery:
    1.26 taps a copy were logged for that. How often another deck could is why the count
    is a ceiling; those that were are gone for its mana (CR 107.5). Its copies stood
    4.6 turns: 4.594 less 1.262 are left."""
    gone = _mana("Potioner's Trove", counted=False)[0] - _mana("Potioner's Trove")[0]
    assert gone == pytest.approx(1.262, abs=0.01)


# invariant: a deck built for the card sets it off, ours stays
def test_a_maker_of_mana_other_cards_set_off_is_not_raised():
    """Lands under the Threats and counters on the Broodscale come with the deck built
    for them: 1.9 and .82 a copy, and the average deck's stay below."""
    for name, count in (
        ("Threats Around Every Corner", 1.899),
        ("Basking Broodscale", 0.824),
    ):
        assert _mana(name)[0] < 0.5 * count


def test_what_a_logged_line_asks_as_it_resolves_is_asked_on_its_turns():
    """Embermouth Sentinel's search was logged .874 times; the land comes onto the
    battlefield "if you control a Dragon", in a fifth of the games at the very most."""
    assert _mana("Embermouth Sentinel")[0] < 0.2 * 0.874


def test_treasures_of_a_hit_come_as_often_as_the_count_lets_them():
    """Gorbag's offer was taken .188 of .779 times, for a Treasure or a card, .147 at
    most (its number takes no share off again); Orcrist's bearer hit .995 times, with
    one creature of a type at least."""
    assert _figure("Gorbag of Minas Morgul", "mana", "made") == pytest.approx(
        0.147, abs=0.005
    )
    assert _figure("Orcrist, Goblin-cleaver", "mana", "made") > 0.98


@pytest.mark.parametrize(
    ("name", "uses"), [("Goldvein Pick", 1.810), ("Beamtown Beatstick", 1.468)]
)
def test_no_more_treasures_are_held_than_the_count_made(name, uses):
    """ "Whenever equipped creature deals combat damage": the count holds that a creature
    carries it. The Treasures of all casts together are the count's, none of them
    twice: each is held from its cast's own turns, and three in five have a use."""
    assert _figure(name, "mana", "made") == pytest.approx(uses, abs=0.01)
    assert 0.5 * uses < _figure(name, "mana", "had a use") < 0.85 * uses
    card = testkit.test_card(name)
    link = oc.on(card, mi.counted_links(card)[0], COUNTED)
    held = mi._held_by_cast(
        link,
        card,
        COUNTED,
        im.printed_value(card),
        im.stays_as(card),
        lambda stock: math.fsum(n for _turn, n in stock),
    )
    assert held == pytest.approx(uses, abs=0.01)


def test_a_land_put_from_the_hand_comes_as_often_as_it_was_used():
    """{T}: .465 uses of the Herbalist and .533 of the UFO (it read two a copy), each an
    extra land: about two in five have a use, and no condition is taken off that."""
    for name, uses in (("Scaled Herbalist", 0.465), ("PuPu UFO", 0.533)):
        made, used = _mana(name)
        assert made == pytest.approx(uses, abs=0.01)
        assert 0.33 * made < used < 0.47 * made
    # each use gives a creature up, on own turn 7 to 9: .72 lands so late are of use for
    # .05 mana (one put on turn 3 for .77, on turn 7 for .04)
    assert _mana("Zimone and Dina")[0] == pytest.approx(0.722, abs=0.001)
    assert 0.03 < _mana("Zimone and Dina")[1] < 0.08


def test_an_amount_counted_on_the_board_is_held_from_each_cast():
    """A Treasure for each Villain at chapter III, .538 of a copy: two a time, held on,
    are no more used than the .6 chapters of the kind."""
    assert (
        _mana("Avengers: Under Siege")[1]
        < _mana("Avengers: Under Siege", counted=False)[1]
    )


# ── Costs ────────────────────────────────────────────────────────────────────


def _saved(name, part, *, counted=True):
    """The mana a card's cost changes save, by part, a seen copy."""
    card = testkit.test_card(name)
    board = replace(ways.as_cast(card, COUNTED), own_counts=counted)
    return math.fsum(
        value.value
        for link in ci.figured_links(card)
        for named, value in ci.link_parts(card, link, board)
        if named == part
    )


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        ("Plate Armor", 1.6, 1.7),  # 1.65 equips, {1} for one other Equipment
        # .988 uses on about turn 9; .077 of its set's spells are Equipment, 1.8 a deck,
        # .4 of them drawn by then and three in four of those in play: .55 beside it
        ("The Lonely Mountain", 0.45, 0.63),
        ("Starport Security", 1.15, 1.26),  # .863 uses, {2} in .7 of them
        ("Jodah's Codex", 6.4, 7.5),  # 2.206 uses, three basic land types
        ("Qiqirn Merchant", 0.17, 0.2),  # .182 uses, one Town
    ],
)
def test_an_ability_is_cheaper_as_often_as_it_was_used(name, low, high):
    assert low < _saved(name, "abilities") < high


def test_a_power_up_is_cheaper_on_the_turn_its_creature_came_alone():
    """Its mana cost less if it entered this turn (CR 702.193a): .38 copies used
    Stature's, .084 of them on a turn it arrived; Nick Fury's .182, .401 of them."""
    for name, value, uses in (
        ("Stature, Size Shifter", 1, 0.38 * 0.084),
        ("Nick Fury, Agent of S.H.I.E.L.D.", 1, 0.182 * 0.401),
    ):
        assert _saved(name, "abilities") == pytest.approx(value * uses, abs=0.002)
        assert _saved(name, "abilities", counted=False) > value * uses


def test_spells_cost_less_on_the_turns_the_line_was_used():
    """1.739 attacks of Goblin Maskmaker, .82 spells after each, and one of ten of them
    face down (the ladder's "seldom": no file counts them); Tamiyo's seven loyalty was
    reached by .014 copies."""
    assert 0.12 < _saved("Goblin Maskmaker", "yours") < 0.17
    assert _saved("Tamiyo, Field Researcher", "yours") < 0.03
    assert _saved("Tamiyo, Field Researcher", "yours", counted=False) > 0.09


# invariant: the draw it follows read its count before
def test_a_free_cast_comes_as_often_as_the_card_it_finds():
    """Hidden Courtyard's {4}{W}, {T} and its end: .357 discovers, the mana of a card
    of 4 or less each (1.8 of it, a land in none)."""
    assert 0.55 < _saved("Hidden Courtyard", "yours") < 0.75


# ── What every reader keeps ──────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "family", "count"),
    [
        ("Krenko, Mob Boss", "tokens", "counted: 1.01 a copy"),
        ("Reassembling Skeleton", "arrivals", "counted: 1.28 a copy"),
        ("Hoarding Ogre", "mana", "counted: 0.93 a copy"),
        ("Plate Armor", "cost changes", "counted: 1.65 a copy"),
    ],
)
def test_the_readout_names_the_count(name, family, count):
    readout = value_readout.card_readout(testkit.test_card(name), COUNTED)
    said = [
        str(figure)
        for found in readout.families
        if found.family == family
        for figure in found.figures
    ]
    assert any(count in one for one in said), said


@pytest.mark.parametrize(
    ("name", "count"),
    [
        ("Mines of Moria", 0.33),  # three cards exiled for two Treasures
        ("Fountainport", 0.17),  # {4} for one
        ("The Gold Saucer", 0.96),  # {2} for one, a coin flip won
    ],
)
def test_a_lands_treasures_read_their_own_count(name, count):
    """The land's own {T} for mana and its Treasures share one key: the link's own
    instruction says which of the two the count is of, and none is left unread."""
    card = testkit.test_card(name)
    (made,) = (link for link in card_mana_links(card) if link.verb == "Treasure")
    read = oc.on(card, gates.on(made, card), COUNTED)
    assert sum(read.own_use.uses) == pytest.approx(count, abs=0.01)
    readout = value_readout.card_readout(card, COUNTED)
    assert not any("unread" in word for one in readout.families for word in one.left)


# invariant: a line the new word passes by
def test_a_land_fetched_for_the_cards_own_is_not_said_to_be_low():
    """Escape Tunnel's two abilities both give the land up, and the search was used .84
    times: the land it finds stands in for the Tunnel, 0 however often it comes."""
    readout = value_readout.card_readout(testkit.test_card("Escape Tunnel"), COUNTED)
    assert not any("LOW" in word for one in readout.families for word in one.left)


def test_a_counted_return_is_not_said_to_come_once():
    words = {
        board.own_counts: str(
            value_readout.card_readout(
                testkit.test_card("Reassembling Skeleton"), board
            )
        )
        for board in (COUNTED, LIMITED)
    }
    assert arb.REPEATS in words[False]
    assert arb.REPEATS not in words[True]


# ── What a line does once, and what another cast already read ────────────────


# invariant: it was so before its line's uses were counted
def test_a_mode_that_gives_up_its_card_comes_once_a_copy():
    """Three Bowls of Porridge was used 1.43 times a copy cast .869 times; the mode
    that sacrifices it for 3 life comes once from each."""
    life = _figure("Three Bowls of Porridge", "life", "yours")
    assert 2.2 < life <= 3 * 0.869


# invariant: a card whose lands are counted keeps the word
def test_a_land_put_too_late_for_its_price_says_so():
    """Thrasios puts the land {4} finds .87 times a copy, late: it taps for less mana than
    that, and the line is read."""
    readout = value_readout.card_readout(
        testkit.test_card("Thrasios, Triton Hero"), COUNTED
    )
    assert not readout.not_read
    (mana,) = (one for one in readout.families if one.family == "mana")
    assert mu.ABOVE_ITS_PRICE in mana.left


# invariant: the cards that stay here are read as on the base; the mended ones left it
def test_a_number_of_lands_nobody_read_is_not_said_to_buy_too_little():
    """The count of "up to X basic land cards, where X is your speed" is read by nobody,
    and the mana takes it for one land: that is no word on what the mana buys, and the
    line stays unread ("all land cards from your graveyard" is counted:
    ``test_links_most_played_unread.py``)."""
    readout = value_readout.card_readout(testkit.test_card("Point the Way"), COUNTED)
    assert readout.not_read
    assert all(mu.ABOVE_ITS_PRICE not in one.left for one in readout.families)


def test_a_counted_return_of_a_target_land_had_it():
    """Altanak is discarded at {1}{G} for "target land card from your graveyard", .134
    times a copy: without one there is no use to log (CR 602.2b, 601.2c). A land put on
    turn four or five taps some four times, two mana of it paid: about .28."""
    made = _figure("Altanak, the Thrice-Called", "mana", "made")
    assert 0.2 < made < 0.36
    assert _figure("Altanak, the Thrice-Called", "mana", "made", board=LIMITED) < 0.1


def test_a_line_read_on_the_cast_face_up_is_not_unread_face_down():
    """Ashcloud Phoenix is cast face up or face down (CR 702.37a); the first reading of
    its return takes the whole count, .611 a copy."""
    card = testkit.test_card("Ashcloud Phoenix")
    readout = value_readout.card_readout(card, COUNTED)
    assert not readout.not_read
    back = _figure("Ashcloud Phoenix", "arrivals", "yours creature")
    assert back == pytest.approx(0.611, abs=0.01)
