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

from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._card_ir.clause_grammar import parked_discard_count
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
