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
from mtg_utils._analysis.links import trick_impact as tr
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _parts(name: str) -> list[bi.Part]:
    return [
        part
        for part in abi.ability_boosts(test_card(name), LIMITED).parts
        if part.kind == abi.SPELL_KEYWORD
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
        # by hand: .78 casts x half a round x vigilance's .27 a round (fitted beside the
        # size: -.1 on turn 3, .26 on 4, .4 on 5, .14 from 10) x .85 (a creature)
        ("Dig Site Inventory", 0.08, 0.10),
        # .63 casts x half a round x (vigilance .3 + trample .35) x 1.8 creatures
        ("Synchronized Charge", 0.33, 0.41),
        # .63 casts x half a round x .31 x 2.9 creatures of yours
        ("Now for Wrath, Now for Ruin!", 0.25, 0.32),
    ],
)
def test_the_keyword_of_the_turn_is_one_use_of_its_rent(name, low, high):
    (part,) = _parts(name)
    assert low < part.value < high
    assert _open(name) == {}


def test_it_is_added_to_the_counter_and_never_the_better_of_the_two():
    """The card's points are the counter's and the keyword's together."""
    card = test_card("Dig Site Inventory")
    counter = bi.boosted(card, LIMITED).yours
    keyword = abi.ability_boosts(card, LIMITED).yours
    assert counter > keyword > 0
    (points,) = (
        figure.value
        for family in card_readout(card, LIMITED).families
        if family.family == "boosts"
        for figure in family.figures
        if (figure.part, figure.unit) == ("yours", fa.WIN_POINTS)
    )
    assert points == pytest.approx(counter + keyword)


def test_a_sorcery_s_haste_is_the_attack_of_what_arrived_that_turn():
    # by hand: .7 cast x .55 (a creature comes that turn) x .78 life
    got = bi.boosted(test_card("Kick in the Door"), LIMITED)
    assert 0.18 < got.life < 0.50
    assert _open("Kick in the Door") == {}


@pytest.mark.parametrize(
    "name", ["Season of Gathering", "Kirol, History Buff // Pack a Punch"]
)
def test_a_keyword_the_trick_number_reads_is_not_read_twice(name):
    """Its trample's damage stands in the opponent's life already."""
    card = test_card(name)
    keyword = next(
        link
        for link in card_boost_links(card)
        if link.held == "turn" and "trample" in link.keywords
    )
    assert tr.link_trick(keyword, card, LIMITED).damage > 0
    assert abi.spell_keyword(keyword, card, LIMITED) is None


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
