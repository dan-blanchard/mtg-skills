"""A land drop's mana as played: a land fetched tapped, a land that waits to be
cracked, a land paid for as it enters (ADR-0070's amendment "lands as played").

The hand figures are worked from ``data/tapped_land_price.json`` alone (``hand.py``
beside the slice's outputs): the share ``q(t)`` of tapped-land drops made on own turn
``t`` times the price that turn: turn 1 .3838 x .1186, turn 2 .0794 x .1795, turn 3
.0825 x .5797, turn 4 .0943 x .5494, ... in all .29246.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.mana import (
    KEPT,
    TAPPED_ENTRY,
    TAPS_WORD,
    card_mana_links,
)
from mtg_utils._analysis.links.mana_impact import (
    land_drop_turns,
    tapped_entry_price,
    tapped_price_on,
)
from mtg_utils._analysis.links.mana_use import mana_with_a_use
from mtg_utils.testkit import test_card

#: A land that always enters tapped (Azorius Guildgate), its price as played.
WHOLE = 0.29246
#: Cracked when its player did (``data/land_uses.json``, ``cracked_for_a_land``): of the
#: copies played .1311 go on own turn 1 at .1186 a mana, .0144 on turn 2 at .137, .0244
#: on turn 3 at .707 ... in all .0834 (copy by copy .0750, a second count .0805); a crack
#: for {1} loses two mana, 2 x .0926 (.1811 and .1812).
CRACKED, CRACKED_FOR_ONE = 0.0834, 0.1853
#: The whole price over own turns 2 on, where a payment can be made: .24695 / .61616.
LATE = 0.40079


def _near(actual: float, hand: float) -> bool:
    return 0.99 * hand < actual < 1.01 * hand


def _entry(name: str, board=LIMITED) -> float:
    return -mana_with_a_use(test_card(name), board).tapped_entry


@pytest.mark.parametrize("board", [LIMITED, BRAWL], ids=["limited", "brawl"])
@pytest.mark.parametrize(
    "name", ["Evolving Wilds", "Escape Tunnel", "Hobbit Hole", "Brokers Hideout"]
)
def test_a_land_fetched_tapped_costs_what_a_tapped_land_costs(name, board):
    """Cracked ({T} is its cost, CR 107.5) or sacrificed as it enters, the land drop
    gives no mana till the found land untaps (CR 502.3); once, though Escape Tunnel
    has two abilities that sacrifice it."""
    assert _near(_entry(name, board), WHOLE)
    assert mana_with_a_use(test_card(name), board).status == "carried"


@pytest.mark.parametrize("board", [LIMITED, BRAWL], ids=["limited", "brawl"])
@pytest.mark.parametrize(
    ("name", "price"),
    [
        ("Bountiful Landscape", CRACKED),
        ("Seething Landscape", CRACKED),
        ("Shire Terrace", CRACKED_FOR_ONE),
        ("Bant Panorama", CRACKED_FOR_ONE),
    ],
)
def test_a_land_that_taps_for_mana_costs_what_its_counted_crack_costs(
    name, price, board
):
    """It goes on the counted own turns, each at the share of cracks there whose mana had
    a use; nothing for one on the opponent's turn. Counted on limited, carried by its own
    turn 1; carried on Brawl."""
    assert _near(_entry(name, board), price)
    assert mana_with_a_use(test_card(name), board).status == "carried"


# invariant: the forced ceiling reads no count of when such a land goes
def test_the_forced_ceiling_of_a_cracked_land_stays_the_two_turn_reading():
    card = test_card("Seething Landscape")
    (entry,) = (link for link in card_mana_links(card) if link.kind == TAPPED_ENTRY)
    waited = sum(
        share * tapped_price_on(turn, "use") * tapped_price_on(turn + 1, "use")
        for turn, share in land_drop_turns(LIMITED)
    )
    assert _near(-tapped_entry_price(entry, card, LIMITED, "use"), waited)


# invariant: no count holds a crack that asks {3}
def test_a_crack_nobody_counted_is_held_to_the_whole_price():
    """Urza's Cave asks {3} beside its own {T}: four times the two-turn reading is more
    than a fetch land's whole price, which it is held to."""
    assert _near(_entry("Urza's Cave"), WHOLE)
    assert mana_with_a_use(test_card("Urza's Cave"), LIMITED).status == "quick pass"


def test_a_land_kept_for_one_mana_pays_it_and_never_ends():
    """Gateway Plaza: "sacrifice it unless you pay {1}" is "you may pay {1}" (CR
    118.12a). Its own entry and the mana paid each at the price from own turn 2 on:
    on own turn 1 nothing is there to pay with."""
    card = test_card("Gateway Plaza")
    entry, paid = (link for link in card_mana_links(card) if link.kind == TAPPED_ENTRY)
    assert (paid.verb, paid.mana_in) == (KEPT, 1)
    assert _near(-tapped_entry_price(entry, card, LIMITED), LATE)
    assert _near(-tapped_entry_price(paid, card, LIMITED), LATE)
    got = mana_with_a_use(card, LIMITED)
    assert _near(-got.tapped_entry, 2 * LATE)
    assert got.status == "stated"
    kept = next(a for a in ac.classify(fm.card_row(card, LIMITED)) if a.unit == 1)
    assert (kept.cls, kept.kinds) == ("A", ())
    assert not learned_lines(card, LIMITED)


def test_a_permanent_tapped_to_keep_a_land_reads_as_one_mana():
    """Command Bridge taps an untapped permanent instead, a land of yours at the
    dearest: the same price, a quick reading."""
    card = test_card("Command Bridge")
    paid = next(link for link in card_mana_links(card) if link.verb == KEPT)
    assert paid.unpriced == (TAPS_WORD,)
    assert _near(_entry("Command Bridge"), 2 * LATE)
    assert mana_with_a_use(card, LIMITED).status == "quick pass"


# invariant: what the reading must leave where it was
@pytest.mark.parametrize(
    ("name", "price"),
    [
        ("Forest", 0.0),
        ("Breeding Pool", 0.0),  # pays its life instead
        ("Polluted Delta", 0.0),  # the land found enters untapped
        ("Fabled Passage", 0.119),  # R6.1: tapped on the turns under four lands
        ("Azorius Guildgate", WHOLE),
        ("Thawing Glaciers", WHOLE),  # its own entry alone: it goes back to the hand
    ],
)
def test_other_lands_do_not_move(name, price):
    got = _entry(name)
    assert got == 0.0 if not price else _near(got, price)
