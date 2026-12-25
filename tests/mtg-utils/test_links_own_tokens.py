"""What a card makes itself belongs to the group and the amount its own lines name
(ADR-0070's amendment of 2026-12-25; the coordinator's G770 (2)): real cards, limited."""

import pytest

from mtg_utils._analysis.links import boost_impact, impact, mana_impact
from mtg_utils._analysis.links.impact import LIMITED
from mtg_utils._analysis.links.token_counts import own_tokens
from mtg_utils.testkit import test_card


def _alive(name: str, kind: str, turn: int) -> float:
    held = own_tokens(test_card(name), (kind,), LIMITED, turn)
    return sum(one.count for one in held)


# invariant: the reader is new
def test_the_tokens_alive_beside_the_card():
    # one Golem as it enters: whole on the turn it comes, two thirds of them left some
    # four turns on (a made token's stay)
    assert _alive("Sandstorm Salvager", "Token", 3) == pytest.approx(1.0, abs=0.02)
    assert 0.55 < _alive("Sandstorm Salvager", "Token", 7) < 0.75
    # a Goblin each combat, each staying as a token does: two or so by turn 7
    assert 1.6 < _alive("Howlsquad Heavy", "Subtype:Goblin", 7) < 2.6
    # none of a kind it does not make
    assert _alive("Howlsquad Heavy", "Subtype:Elf", 7) == 0


def test_a_counter_on_each_creature_token_finds_the_cards_own():
    # .5 uses a game, each with the Golem beside it seven times in ten, and the average
    # deck's tokens (.07 of the others): .35 to .6 counters, .23 without its own
    placed = boost_impact.boosted(test_card("Sandstorm Salvager"), LIMITED).events
    assert 0.35 < placed < 0.6


def test_other_goblins_have_haste_the_cards_own_too():
    # 2.28 Goblins, each a 1/1 that attacks on its first able turn .45 of the time and
    # is blocked a fifth of it: .8 life, beside .06 for the average deck's Goblins
    life = boost_impact.boosted(test_card("Howlsquad Heavy"), LIMITED).life
    assert 0.6 < life < 1.2


def test_x_is_the_number_of_humans_the_horn_made_too():
    # its first Human there three times in four, .3 of the average deck's, and those of
    # the uses before: two a use, no more one (.48 uses beside .81 as it enters)
    made = impact.bodies(test_card("Horn of Gondor"), LIMITED)
    assert 1.6 < made < 2.4


def test_mana_for_each_goblin_counts_its_own():
    # .5 uses at max speed (.7) of itself and two of its own: .7 to 1.1 mana made
    made = mana_impact.mana_made(test_card("Howlsquad Heavy"), LIMITED)
    assert 0.6 < made < 1.2


def test_the_food_of_the_chapter_before_is_counted():
    # .76 of the third chapter, one and the Food of the second (one in ten used by
    # then), and a few of the deck's: 1.1 to 1.5 counters
    placed = boost_impact.boosted(test_card("Welcome to Sweettooth"), LIMITED).events
    assert 1.1 < placed < 1.5
