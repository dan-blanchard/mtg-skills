"""Record fixes, part seven (ADR-0070's amendment "record fixes, part seven: a recovered
discard, a keyrune's animation, a Goblin given up, and the facts logged known wrong"):
what each fix puts in a link, the terms record or a shared read, read on a real card,
and each mover's number through the public entry on the real boards, inside a two-sided
range around a value worked by hand from the card's text and the boards' inputs (where
a piece is the number's own, the comment says so).

Fix 1: card draw reads a discard phase left unparsed, which the recovery stage reads
(its ``discard`` token), where the shared clause grammar reads a count the clause states
alone (``recovery.parked_discard``): "{T}, Sacrifice two lands: Draw three cards, then
discard one of them." (Soldevi Sage) is a card taken from the hand (CR 701.9a: "To
discard a card, move it from its owner's hand to that player's graveyard") and a card
filtered, as a typed loot's. A discard under a condition ("discard a card unless ..."),
beside an alternative or of no number is not read: Oblivious Bookworm's waits on the
coordinator's reading of an "unless" of the controller's own (DRAW L2d keeps it).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS, impact
from mtg_utils._card_ir.clause_grammar import parked_discard_count
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

# ── fix 1: a recovered discard is a card taken ─────────────────────────────────


@pytest.mark.parametrize(
    ("clause", "count"),
    [
        ("discard one of them", 1),
        ("Discard a card.", 1),
        ("discard two cards", 2),
        ("discard the rest", None),
        ("discard one or more land cards", None),
        ("discard a card unless you waterbend {2}", None),
        ("discard a card or sacrifice a permanent", None),
        ("discard a card at random", None),
    ],
)
def test_a_parked_discard_count_is_a_number_the_clause_states_alone(clause, count):
    assert parked_discard_count(clause) == count


@pytest.mark.parametrize(
    ("name", "discards", "when"),
    [
        # "Draw three cards, then discard one of them."
        ("Soldevi Sage", 1, "after"),
        # "{T}, Discard a black card: Draw two cards, then discard one of
        # them.": the cost's card and the recovered one
        ("Krovikan Sorcerer", 2, "after"),
        # "When enchanted creature dies, draw three cards, then discard one of
        # them."
        ("Casting of Bones", 1, "after"),
        # "If you do, discard a card unless a permanent entered the
        # battlefield face down (...)": under a condition, unread (DRAW L2d)
        ("Oblivious Bookworm", 0, ""),
        # "Draw three cards. Then discard a card unless you waterbend {2}."
        ("Waterbending Lesson", 0, ""),
        # "Draw four cards, then choose X cards in your hand and discard the
        # rest.": no number the clause states
        ("Breakthrough", 0, ""),
    ],
)
def test_the_links_discards(name, discards, when):
    links = [k for k in card_draw_links(test_card(name)) if k.route == "draw"]
    link = max(links, key=lambda k: k.amount or 0)
    assert (link.discards, link.discard_when) == (discards, when)
    assert link.filters == discards


def test_another_players_parked_discard_is_no_card_of_yours():
    # "Target player reveals two cards at random from their hand, then
    # discards each nonland card revealed this way." (Fall; Rise's return is
    # the link)
    assert all(k.discards == 0 for k in card_draw_links(test_card("Rise // Fall")))


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # three cards drawn, one taken, one filtered at a quarter: 2.25 of the
        # 3 a use main read (main 1.3066 / 1.9700 / 1.6227, the uses and the
        # delivered share the number's own)
        ("Soldevi Sage", "limited", 1.3066 * 2.25 / 3),
        ("Soldevi Sage", "brawl", 1.9700 * 2.25 / 3),
        ("Soldevi Sage", "commander", 1.6227 * 2.25 / 3),
        # main 2.2961 / 2.3803 / 2.4769
        ("Casting of Bones", "limited", 2.2961 * 2.25 / 3),
        ("Casting of Bones", "brawl", 2.3803 * 2.25 / 3),
        ("Casting of Bones", "commander", 2.4769 * 2.25 / 3),
        # its two {T} abilities are alternatives, the better taken: main's
        # second, 2 - 1 + 0.25 = 1.25 a use (0.5180 / 0.7429 / 0.6392), now
        # 2 - 2 + 0.5 = 0.5, the better still
        ("Krovikan Sorcerer", "limited", 0.5180 * 0.5 / 1.25),
        ("Krovikan Sorcerer", "brawl", 0.7429 * 0.5 / 1.25),
        ("Krovikan Sorcerer", "commander", 0.6392 * 0.5 / 1.25),
        # held: main's reading
        ("Oblivious Bookworm", "commander", 0.8730),
        ("Waterbending Lesson", "commander", 2.3986),
    ],
)
def test_fix_1_numbers(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 2: a noncreature's combat trigger goes off on its animated turns ───────


@pytest.mark.parametrize(
    ("name", "animation"),
    [
        # "{U}{R}: Until end of turn, this artifact becomes a 2/1 blue and red
        # Elemental artifact creature."
        ("Izzet Keyrune", (2, "mana")),
        # "{1}{B}{R}: Until end of turn, this land becomes a 2/3 black and red
        # Insect creature with menace. It's still a land."
        ("Restless Vents", (3, "mana")),
    ],
)
def test_a_combat_trigger_carries_its_cards_own_animation(name, animation):
    (link,) = card_draw_links(test_card(name))
    # CR 302.6: as a creature it can't attack the turn it arrives
    assert (link.animation, link.sick, link.repeatable) == (animation, True, True)
    assert legacy.R6 not in link.unpriced


def test_a_creatures_combat_trigger_carries_none():
    # "Whenever this creature deals combat damage to a player, you may draw a
    # card." (Ophidian)
    (link,) = card_draw_links(test_card("Ophidian"))
    assert link.animation is None


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # the animation's uses over a game, its use-rate table at {2} on the
        # card's own stay from the turn after it arrives (CR 302.6; 0.6566 /
        # 0.7998 / 0.9690, the number's own profile), times a creature's
        # combat damage to a player (0.42 x 0.75 = 0.315), x 0.95 delivered,
        # a loot's 0.25 a use (main 0.1913 / 0.1984 / 0.2064, one use: L2i)
        ("Izzet Keyrune", "limited", 0.6566 * 0.315 * 0.95 * 0.25),
        ("Izzet Keyrune", "brawl", 0.7998 * 0.315 * 0.95 * 0.25),
        ("Izzet Keyrune", "commander", 0.9690 * 0.315 * 0.95 * 0.25),
        # "Whenever this land attacks, you may discard a card. If you do, draw
        # a card.": {1}{B}{R} animations (0.5209 / 0.8059 / 0.9780) x the
        # attack rate 0.42 x 0.95 x a rummage's 0.25 (main 0.2371 / 0.3016 /
        # 0.3507: every turn the land is out, at the attack rate)
        ("Restless Vents", "limited", 0.5209 * 0.42 * 0.95 * 0.25),
        ("Restless Vents", "brawl", 0.8059 * 0.42 * 0.95 * 0.25),
        ("Restless Vents", "commander", 0.9780 * 0.42 * 0.95 * 0.25),
        # "{U}{R}: Until end of turn, this land becomes a 2/1 (...) Whenever
        # this land attacks, scry 1.": {U}{R} animations (1.0538 on
        # Commander) x 0.42 x 0.95 x a scry's 0.25 (main 0.4256)
        ("Restless Spire", "commander", 1.0538 * 0.42 * 0.95 * 0.25),
    ],
)
def test_fix_2_numbers(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )


# ── fix 3: the trigger's own object given up is no condition ───────────────────


def test_the_triggers_own_object_given_up_is_priced():
    # "Whenever another Goblin you control becomes blocked, sacrifice it. If
    # you do, it deals 4 damage to each creature blocking it."
    (tree,) = trees_for(test_card("Ib Halfheart, Goblin Tactician"))
    tt = tm.terms(tree)
    key = tm.TermsKey(tree.name, "trigger", 0, ("execute", "sub_ability", "effect"))
    after = tt[key].after
    assert after is not None
    assert (after.waits_on, after.what) == ("mandatory", ("event_object",))
    assert tm.paid_mandatory(after)


@pytest.mark.parametrize(
    ("board", "hand"), [("limited", 0.1617), ("brawl", 0.1729), ("commander", 0.1810)]
)
def test_ib_halfheart_keeps_its_reading(board, hand):
    # main's reading, no number moving (G107: no condition; 0.127 on
    # Commander at the condition value, out of the limited and Brawl
    # removal rows)
    card = test_card("Ib Halfheart, Goblin Tactician")
    assert impact(card, BOARDS[board], "theirs")[0] == pytest.approx(hand, abs=0.002)


# ── fix 4: facts logged known wrong ────────────────────────────────────────────


@pytest.mark.parametrize(
    "name", ["Break Out", "Whiskervale Forerunner", "Forgotten Lore", "Shrouded Lore"]
)
def test_a_back_reference_past_another_reads_no_carried_wait(name):
    # "Put the rest on the bottom of your library" names the cards looked at,
    # not the card an "if you didn't" put into the hand; "Then put the last
    # chosen card into your hand" happens whether or not {G} was paid
    (tree,) = trees_for(test_card(name))
    assert not tm.terms(tree).result_carried


@pytest.mark.parametrize("name", ["Party Thrasher", "Canoptek Wraith"])
def test_a_back_reference_to_a_waiting_clause_still_carries(name):
    (tree,) = trees_for(test_card(name))
    assert tm.terms(tree).result_carried


@pytest.mark.parametrize(
    ("name", "aligned"),
    [
        # "target opponent may have you draw a card": the gain is yours
        ("Bane, Lord of Darkness", False),
        # "defending player may have you draw a card"
        ("Shakedown Heavy", False),
        # "defending player may draw a card": that player's own
        ("Harbor Guardian", True),
    ],
)
def test_another_players_may_is_aligned_by_whose_gain(name, aligned):
    (tree,) = trees_for(test_card(name))
    (decider,) = [
        d
        for rec in tm.terms(tree).values()
        for d in rec.decides
        if d.who == "another" and d.how == "may"
    ]
    assert decider.aligned is aligned


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        # "you may pay {2}{U}. If you do, exile the top card of your library face
        # down. You may look at that card (...) You may play that card": the
        # play now carries the payment's wait past the "look" clause (the
        # carry of record fixes, part five, fix 5; mana paid as a trigger
        # resolves keeps the one condition value): main x 0.70 (0.1616 /
        # 0.3186 / 0.3141, one use, DRAW L2d)
        ("limited", 0.1616 * 0.70),
        ("brawl", 0.3186 * 0.70),
        ("commander", 0.3141 * 0.70),
    ],
)
def test_intets_play_waits_on_its_payment(board, hand):
    assert cards_gained(
        test_card("Intet, the Dreamer"), BOARDS[board]
    ) == pytest.approx(hand, abs=0.002)
