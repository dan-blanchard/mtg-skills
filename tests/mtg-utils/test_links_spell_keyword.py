"""A sorcery's keyword for one turn beside the counter it puts on the same creature: one
use of that keyword's own measured rent, half a round, added to the counter (ADR-0070,
the amendment "saves, and keywords for a turn"); haste is what arrives that turn's.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import ability_boost_impact as abi
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import families as fa
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _parts(name: str) -> list[bi.Part]:
    return [
        part
        for part in bi.boosted(test_card(name), LIMITED).parts
        if part.kind == bi.SPELL_KEYWORD
    ]


def _open(name: str) -> dict[str, str]:
    rows = ac.classify(fa.card_row(test_card(name), LIMITED))
    return {
        effect: word
        for row in rows
        for effect, word in zip(row.silent, row.silent_words, strict=True)
    }


@pytest.mark.parametrize(
    ("name", "low", "high"),
    [
        # by hand: .78 casts x half a round x vigilance's .6 a round x .85 (a creature)
        ("Dig Site Inventory", 0.11, 0.24),
        # .63 casts x half a round x (vigilance .6 + trample .42) x 1.8 creatures
        ("Synchronized Charge", 0.40, 0.75),
        # .63 casts x half a round x .58 x 2.9 creatures of yours
        ("Now for Wrath, Now for Ruin!", 0.35, 0.70),
    ],
)
def test_the_keyword_of_the_turn_is_one_use_of_its_rent(name, low, high):
    (part,) = _parts(name)
    assert low < part.value < high
    assert _open(name) == {}


def test_it_is_added_to_the_counter_and_never_the_better_of_the_two():
    """The card's points are the counter's and the keyword's together."""
    got = bi.boosted(test_card("Dig Site Inventory"), LIMITED)
    counter, keyword = (part.value for part in got.parts)
    assert counter > keyword > 0
    assert got.yours == pytest.approx(counter + keyword)


def test_a_sorcery_s_haste_is_the_attack_of_what_arrived_that_turn():
    # by hand: .7 cast x .55 (a creature comes that turn) x .78 life
    got = bi.boosted(test_card("Kick in the Door"), LIMITED)
    assert 0.18 < got.life < 0.50
    assert _open("Kick in the Door") == {}


# invariant: a raise beside a counter, and an instant's keyword, are no sorcery's keyword
@pytest.mark.parametrize(
    "name",
    [
        "Ent's Fury",
        "Snakeskin Veil",
        "Show of Confidence",  # an instant's vigilance
        "Battlefield Promotion",  # an instant's first strike
        "Flame On!",  # flying has no column of its own
    ],
)
def test_what_is_no_sorcery_s_keyword_stands(name):
    card = test_card(name)
    assert _parts(name) == []
    assert all(
        abi.spell_keyword(link, card, LIMITED) is None
        for link in card_boost_links(card)
    )
