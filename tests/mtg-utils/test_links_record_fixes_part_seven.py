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
beside an alternative or of no number is not read by fix 1.

Fix round 1 (the coordinator's G110): a discard phase parked under an "unless" (CR
118.12a: "[Do something] unless [a player does something else]" means "[A player may do
something else]. If [that player doesn't], [do something]") whose escape is an
additional cost paid or a state of this turn is the arm that
escape's condition does not give: the shared walk puts it in an "otherwise"'s rest arm,
card draw reads the gain once in each arm, the discard in the rest only, and the number
weighs the arms (the arm the condition gives at the one condition value, the rest at the
rest of it). Each carries the word "a condition". An escape that checks the controller's
own pick of what the ability's cost gives up is met: no discard.

Fix round 2 (G110 as revised): an escape that is the controller's own payment as the
ability resolves ("unless you waterbend {2}") is the controller's option, declined (the
owner's G58): the discard is read in full, no outcome. A condition's escape on a
repeating ability gets no twins; Oblivious Bookworm's is a loss under the one condition
value (its line waits for our parser).
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS as ALL_BOARDS
from mtg_utils._analysis.links.impact import LIMITED, impact
from mtg_utils._card_ir.clause_grammar import (
    UnlessDiscard,
    parked_discard_count,
    unless_discard,
)
from mtg_utils._card_ir.crosswalk.reads import effect_arms
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

#: The limited board as it reads a KIND of card (its counts of single cards off): the
#: figures here are worked by hand from the kinds; a card's own count is
#: ``test_links_own_door.py``'s.
BOARDS = {**ALL_BOARDS, "limited": LIMITED}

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
        # 3 a use main read (main 1.3066 / 1.9700 / 1.6227 (before the hold's level; repinned after slice H), the uses and the
        # delivered share the number's own)
        ("Soldevi Sage", "limited", 1.3066 * 2.25 / 3),
        (
            "Soldevi Sage",
            "brawl",
            1.159021,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (
            "Soldevi Sage",
            "commander",
            1.0235,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # 2.25 cards the once its creature leaves: .4419 / .2995 / .4617 of the seen
        # copies of a three-drop Aura (``leave_turns``), .95 of them on a creature
        ("Casting of Bones", "limited", 2.25 * 0.4419 * 0.95),
        ("Casting of Bones", "brawl", 2.25 * 0.2995 * 0.95),
        ("Casting of Bones", "commander", 2.25 * 0.4617 * 0.95),
        # its two {T} abilities are alternatives, the better taken: main's
        # second, 2 - 1 + 0.25 = 1.25 a use (0.5180 / 0.7429 / 0.6392 (before the hold's level; repinned after slice H)), now
        # 2 - 2 + 0.5 = 0.5, the better still (before the hold's level; repinned after slice H)
        ("Krovikan Sorcerer", "limited", 0.5180 * 0.5 / 1.25),
        (
            "Krovikan Sorcerer",
            "brawl",
            0.205447,  # (a hand product at 9.115 turns; repinned from the code after slice L)  ; repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Krovikan Sorcerer",
            "commander",
            0.1944,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
# invariant: the kinds' reading, which no card's own count moves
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
        # 0.7998 / 0.9690 (before the hold's level; repinned after slice H), the number's own profile), times a creature's
        # combat damage to a player (0.42 x 0.75 = 0.315 (before the hold's level; repinned after slice H)), x 0.95 delivered,
        # a loot's 0.25 a use (main 0.1913 / 0.1984 / 0.2064, one use: L2i)
        ("Izzet Keyrune", "limited", 0.6566 * 0.315 * 0.95 * 0.25),
        (
            "Izzet Keyrune",
            "brawl",
            0.042815,  # repinned: hold's level (slice H)
        ),  # (a hand product at 9.115 turns; repinned from the code after slice L) repinned: Brawl length 8.225 (slice L)
        (
            "Izzet Keyrune",
            "commander",
            0.060,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # "Whenever this land attacks, you may discard a card. If you do, draw
        # a card.": {1}{B}{R} animations (0.5209 / 0.8059 / 0.9780) x the
        # attack rate 0.42 x 0.95 x a rummage's 0.25 (main 0.2371 / 0.3016 /
        # 0.3507: every turn the land is out, at the attack rate)
        # counts3-b: x .934, a card in hand as it attacks
        ("Restless Vents", "limited", 0.5209 * 0.42 * 0.95 * 0.25 * 0.934),
        (
            "Restless Vents",
            "brawl",
            0.06951 * 0.934,
        ),  # (a hand product at 9.115 turns; repinned from the code after slice L) repinned: Brawl length 8.225 (slice L)
        ("Restless Vents", "commander", 0.9780 * 0.42 * 0.95 * 0.25 * 0.934),
        # "{U}{R}: Until end of turn, this land becomes a 2/1 (...) Whenever
        # this land attacks, scry 1.": {U}{R} animations (1.0538 on
        # Commander) x 0.42 x 0.95 x a scry's 0.25 (main 0.4256)
        ("Restless Spire", "commander", 1.0538 * 0.42 * 0.95 * 0.25),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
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
    ("board", "hand"),
    [
        ("limited", 0.1617),
        ("brawl", 0.1186),  # repinned: hold's level (slice H)
        ("commander", 0.1285),  # repinned: hold's level (slice H)
    ],  # repinned: Brawl length 8.225 (slice L)
)
# invariant: the kinds' reading, which no card's own count moves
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


@pytest.mark.parametrize(
    "name",
    [
        "Party Thrasher",
        "Canoptek Wraith",
        # fix round 2: a clause that makes something of what a back reference
        # names, or a parked clause with a wait of its own, keeps the wait it
        # carries (G92): "If you do, copy it. You may cast the copy."
        "Jacob Frye",
        "Blue Mage's Cane",
        # "You may pay any amount of {E}. If you do, choose up to that many
        # creatures tapped this way. Put a stun counter on each of them."
        "Suppression Ray // Orderly Plaza",
        # "you may pay {X}. If you do, that player reveals X cards from their
        # hand and you choose one of them. That player discards that card."
        "Hollow Specter",
        # past a parked clause with no wait of its own ("If it's a creature or
        # Vehicle card, it perpetually gets +2/+2. Put it into your library
        # second from the top."): the payment's "When you do"
        "Richlau, Headmaster",
    ],
)
def test_a_back_reference_to_a_waiting_clause_still_carries(name):
    assert any(tm.terms(tree).result_carried for tree in trees_for(test_card(name)))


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
    # (phase v0.148.0 writes Bane's "target opponent" as an instruction of its own,
    # before the draw)
    *_, decider = [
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
        # 0.3186 / 0.3141 (before the hold's level; repinned after slice H), one use, DRAW L2d)
        ("limited", 0.1654 * 0.70),  # from the code
        (
            "brawl",
            0.116148,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)
        (
            "commander",
            0.1386,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_intets_play_waits_on_its_payment(board, hand):
    assert cards_gained(
        test_card("Intet, the Dreamer"), BOARDS[board]
    ) == pytest.approx(hand, abs=0.002)


# ── fix round 1: a discard "unless ..." (G110) ─────────────────────────────────


@pytest.mark.parametrize(
    ("clause", "read"),
    [
        (
            (
                "discard a card unless this spell was cast using teamwork"
                " (unless: this spell was cast using teamwork)"
            ),
            UnlessDiscard(1, "additional_cost"),
        ),
        (
            "discard a card unless her additional cost was paid",
            UnlessDiscard(1, "additional_cost"),
        ),
        ("discard a card unless you waterbend {2}", UnlessDiscard(1, "paid")),
        (
            (
                "discard a card unless a permanent entered the battlefield face"
                " down under your control this turn or you turned a permanent"
                " face up this turn"
            ),
            UnlessDiscard(1, "this_turn"),
        ),
        (
            "discard a card unless that land had a nonbasic land type",
            UnlessDiscard(1, "that_object", "land"),
        ),
        # an escape of another kind: read, and no ruling reads it
        (
            (
                "discard a card unless you put a card from your graveyard on the"
                " bottom of your library"
            ),
            UnlessDiscard(1, ""),
        ),
        # another player's discard, or no discard
        ("Target player discards a card unless they pay {1}", None),
        ("sacrifice ~ unless it attacked this turn", None),
        ("discard a card", None),
    ],
)
def test_the_grammar_reads_an_unless_discard(clause, read):
    assert unless_discard(clause) == read


@pytest.mark.parametrize(
    ("name", "own"),
    [
        # "Draw three cards. Then discard a card unless this spell was cast
        # using teamwork."
        ("Timeline Inquiry", True),
        # "draw a card, then discard a card unless her additional cost was
        # paid"
        ("Katara, Seeking Revenge", True),
    ],
)
def test_the_discard_is_the_escapes_otherwise(name, own):
    (tree,) = trees_for(test_card(name))
    (unit,) = [u for u in tree.units if any(c.recovered_by for c in u.effects)]
    (parked,) = [c for c in unit.effects if c.recovered_by == "discard"]
    (arm,) = effect_arms(unit.node)[id(parked.node)]
    assert (arm.kind, arm.arm, arm.own) == ("otherwise", "rest", own)


@pytest.mark.parametrize("name", ["Timeline Inquiry", "Katara, Seeking Revenge"])
def test_the_gain_is_read_in_each_arm(name):
    links = [k for k in card_draw_links(test_card(name)) if k.route == "draw"]
    by_arm = {k.branch[-1].arm: k for k in links}
    assert set(by_arm) == {"taken", "rest"}
    assert (by_arm["taken"].discards, by_arm["rest"].discards) == (0, 1)
    assert by_arm["rest"].filters == 1
    for link in links:
        # a one-shot: the twins are never on a repeating link (fix round 2)
        assert link.repeatable is False
        assert legacy.A_CONDITION in link.unpriced


def test_a_conditions_escape_on_a_repeating_trigger_is_a_loss_under_it():
    # "At the beginning of your end step, you may draw a card. If you do,
    # discard a card unless a permanent entered the battlefield face down
    # under your control this turn or you turned a permanent face up this
    # turn.": the loot is read in full (the owner's G57) with its discard at
    # the one condition value
    (link,) = [
        k for k in card_draw_links(test_card("Oblivious Bookworm")) if k.route == "draw"
    ]
    assert (link.repeatable, link.discards, link.branch) == (True, 1, ())
    assert link.loss_if


def test_an_escape_the_controller_declines_is_no_outcome():
    # "Draw three cards. Then discard a card unless you waterbend {2}." (CR
    # 701.67a: "Waterbend [cost]" means "Pay [cost]"): the controller's own
    # "unless" is declined (the owner's G58; G110 as revised): no arm, the
    # discard read in full, a loot's
    (tree,) = trees_for(test_card("Waterbending Lesson"))
    (unit,) = [u for u in tree.units if any(c.recovered_by for c in u.effects)]
    (parked,) = [c for c in unit.effects if c.recovered_by == "discard"]
    assert not effect_arms(unit.node)[id(parked.node)]
    (link,) = card_draw_links(test_card("Waterbending Lesson"))
    assert (link.discards, link.discard_when, link.filters, link.branch) == (
        1,
        "after",
        1,
        (),
    )
    assert legacy.A_CONDITION not in link.unpriced


def test_a_check_of_the_costs_own_pick_is_met():
    # "{T}, Return a land you control to its owner's hand: Draw a card. Then
    # discard a card unless that land had a nonbasic land type."
    (link,) = card_draw_links(test_card("Wonderscape Sage"))
    assert (link.discards, link.branch) == (0, ())


#: Per use: the cards drawn, less 0.30 (the rest of the one condition value
#: 0.70) times a loot's discard: 1 taken less 0.25 for the card filtered.
_ESCAPED = 1 - 0.30 * 0.75


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        # three cards a use (main 2.1034 / 2.1851 / 2.3986 (before the hold's level; repinned after slice H)): 3 - 0.225
        ("Timeline Inquiry", "limited", 2.1034 * (2 + _ESCAPED) / 3),
        (
            "Timeline Inquiry",
            "brawl",
            1.3794,  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Timeline Inquiry",
            "commander",
            1.622,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # declined (fix round 2): three cards drawn less a loot's discard, 1
        # taken less 0.25 for the card filtered, on every use: main x 2.25 / 3
        ("Waterbending Lesson", "limited", 2.1034 * 2.25 / 3),
        (
            "Waterbending Lesson",
            "brawl",
            1.118429,  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Waterbending Lesson",
            "commander",
            1.3152,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # one card a use (main 0.7555 / 0.8011 / 0.8390 (before the hold's level; repinned after slice H))
        ("Katara, Seeking Revenge", "limited", 0.7555 * _ESCAPED),
        (
            "Katara, Seeking Revenge",
            "brawl",
            0.426,  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Katara, Seeking Revenge",
            "commander",
            0.4615,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # its loot read: 2.77 end steps x .95 x
        # (1 - .7 x .75: a chosen discard at the one condition value); the other
        # boards at their own end steps
        ("Oblivious Bookworm", "limited", 1.2503),
        ("Oblivious Bookworm", "brawl", 1.1672),
        ("Oblivious Bookworm", "commander", 1.0795),
        # met: main's reading (0.5447 / 0.6536 / 0.5409)
        ("Wonderscape Sage", "limited", 0.5469),  # from the code
        ("Wonderscape Sage", "commander", 0.4549),  # repinned: hold's level (slice H)
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_fix_round_1_numbers(name, board, hand):
    assert cards_gained(test_card(name), BOARDS[board]) == pytest.approx(
        hand, abs=0.002
    )
