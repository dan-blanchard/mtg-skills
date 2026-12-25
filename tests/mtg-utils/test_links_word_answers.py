"""A word is no answer (ADR-0073's amendment of that title; G745): an effect beside a
counted one is read only by a figure, a zero that is the number's own answer, a learned
kind, or a word of the closed list whose carrier stands on the card. Real cards through
the public entry: the card's row and its classes."""

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import (
    answers,
    boost_impact,
    fight_impact,
    protection_impact,
    trick_impact,
)
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links.families import card_row
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._proof_kit import coverage
from mtg_utils.testkit import test_card


def _silent(card: dict) -> set[str]:
    row = card_row(card, BOARDS["limited"])
    assert not row["errors"]
    return {name for a in ac.classify(row) for name in a.silent}


@pytest.mark.parametrize(
    ("card", "silent"),
    [
        # a player the parse names with no side: the one a Curse is on
        (test_card("Curse of Fool's Wisdom"), {"LoseLife"}),
        # what it gives up, and no figure of a price
        (test_card("Nobody"), {"Bounce"}),
        # the boost of the Role its bearer makes as it attacks
        (test_card("Giant Inheritance"), {"Token"}),
        # a word that is no more than a nought ("that much" life; Nocturnal Hunger's
        # loss has a figure since its gift's share is counted)
        (test_card("Asmodeus the Archfiend"), {"LoseLife"}),
    ],
    ids=lambda v: v.get("name") if isinstance(v, dict) else "",
)
# invariant: another card for each one that has a figure now
def test_a_word_alone_leaves_the_effect_silent(card, silent):
    assert _silent(card) == silent


# a word BESIDE a figure of its own family is about the half nobody reads
@pytest.mark.parametrize(
    ("card", "silent", "word"),
    [
        # the creature it fights has its figure, its own death only a word
        (test_card("Agatha's Champion"), "Fight", fight_impact.UNCOUNTED),
        (test_card("Kraul Harpooner"), "Fight", fight_impact.UNCOUNTED),
        # X damage: a creature and a player have figures, a planeswalker a word
        (test_card("Devil's Play"), "DealDamage", nc.LOYALTY),
        (test_card("Calamitous Cave-In"), "DamageAll", nc.LOYALTY),
        # a counter with its figure, then +1/+1 for the turn
        (test_card("Ent's Fury"), "Pump", trick_impact.NOT_ALONE),
        # hexproof has its figure, haste does not; power and toughness have theirs,
        # protection from two colors does not
        (
            test_card("Swiftfoot Boots"),
            "GenericEffect/AddKeyword",
            boost_impact.HASTE_GRANT,
        ),
        (
            test_card("Sword of Fire and Ice"),
            "GenericEffect/AddKeyword",
            protection_impact.QUALITY,
        ),
    ],
    ids=lambda v: v.get("name") if isinstance(v, dict) else "",
)
def test_a_word_beside_a_figure_leaves_its_line_open(card, silent, word):
    row = card_row(card, BOARDS["limited"])
    said = {
        name: words
        for a in ac.classify(row)
        for name, words in zip(a.silent, a.silent_words, strict=True)
    }
    assert said[silent] == word


@pytest.mark.parametrize(
    "card",
    [
        test_card("Price of Loyalty"),  # the theft's own attack is the haste it gives
        test_card("Shambling Ghast"),  # the removal number reads what -1/-1 kills
        test_card("Umezawa's Jitte"),
        test_card("Snakeskin Veil"),  # the protection number reads the hexproof
        test_card("Essence Flux"),  # a blink of yours: nothing on their side
        test_card("Nighthowler"),  # the body reads its own +X/+X
        test_card("Brokers Hideout"),  # one land given up, one put
        test_card("U.S.Agent, John Walker"),  # its Shield is read as worn
        test_card("Lightning Strike"),  # its damage to a battle is a zero answer
    ],
    ids=lambda v: v["name"],
)
def test_a_word_somebody_carries_leaves_nothing_open(card):  # invariant: read before
    assert _silent(card) == set()


def test_a_price_or_a_nought_is_no_word():
    """The machinery, on made-up links: beside a figure a cost's word and a number's
    own 0 leave the effect answered, any other word does not."""
    figure = _link("life", "sized", "")

    def out(link):
        return answers.unanswered(
            ["LoseLife"], [figure, link], standing=answers.Standing()
        )

    word = _link("life", "unsized", "unsized: no such word")
    assert out(word) == ("LoseLife",)
    assert out({**word, "role": "cost"}) == out({**word, "why": "0"}) == ()
    # a verb that names another effect of the line is about that one alone
    other = _link("life", "unsized", "unsized: no such word", verb="GainLife")
    both = ["LoseLife", "GainLife"]
    got = answers.unanswered(both, [figure, other], standing=answers.Standing())
    assert got == ("GainLife",)


@pytest.mark.parametrize(
    "card",
    [
        test_card("Selfcraft Mechan"),  # invariant: yours: paid is its figure
        test_card("Weapons Vendor"),  # invariant: the learned kind reads it
        test_card("Enduring Innocence"),  # invariant: the learned kind reads it
        test_card("Take the Fall"),  # its power taken beside a draw is learned (G748)
        test_card("Pack Guardian"),  # invariant: the cards given up are its figure
        test_card("Retrieve the Esper"),  # invariant: the second cast reads it
        test_card("Mystic Monastery"),  # invariant: the land drop counts it
    ],
    ids=lambda v: v["name"],
)
def test_a_named_carrier_answers(card):  # invariant: read before this rule too
    assert _silent(card) == set()


@pytest.mark.parametrize(
    "name", ["Selfcraft Mechan", "Pack Guardian", "Retrieve the Esper"]
)
def test_a_carrier_is_the_card_s_own_figure(name):
    """Without the figure on the row, the same word answers for nothing."""
    row = card_row(test_card(name), BOARDS["limited"])
    assert row.pop("figured")
    assert any(a.silent for a in ac.classify(row))


def test_the_events_family_still_takes_a_word_for_an_answer():
    row = card_row(test_card("Nobody"), BOARDS["limited"])
    loose = ac.replace(ac.DEFAULT, words_answer=True)
    assert not any(a.silent for a in ac.classify(row, loose))


#: The closed list as G745 wrote it, and the from-the-graveyard half its second cast
#: counts (ADR-0070's amendment "who carries whom"). It may only shrink: take a row
#: out of it, and out of ``answers.CLOSED``; never add one.
ALLOWED = {
    ("families", "LAND_DROP", answers.NOTHING_MORE),
    ("ability_classes", "ITS_OWN_END", answers.NOTHING_MORE),
    ("ability_classes", "ENDED_AND_GONE", answers.A_REMOVAL),
    ("ability_classes", "LEFT_ON_THE_ENDED", answers.A_REMOVAL),
    ("families", "GOES_AGAIN", answers.AN_ARRIVAL),
    ("ability_classes", "YOURS_GIVEN_UP", answers.PRICE_PAID),
    ("draw_impact", "PRICE_ONLY", answers.CARDS_GIVEN),
    ("boost_impact", "NO_USE", answers.SECOND_CASTS),
    ("boost_impact", "CONDITIONAL", answers.YARD_HALVES),
    # G765 (1): the save's figure was counted on whole cards, this effect in it
    ("trick_impact", "NOT_ALONE", answers.A_COUNTED_SAVE),
    ("trick_impact", "KEYWORD_ONLY", answers.A_COUNTED_SAVE),
    ("trick_impact", "PROTECTIVE_RIDER", answers.A_COUNTED_SAVE),
    ("trick_impact", "MODAL", answers.A_COUNTED_SAVE),
    ("ability_boost_impact", "EVENT", answers.A_COUNTED_SAVE),
}


def test_the_closed_list_only_shrinks():
    assert set(answers.CLOSED) <= ALLOWED
    assert len(answers.closed_words()) == len(answers.CLOSED)


def _link(family: str, state: str, why: str, verb: str = "LoseLife") -> dict:
    return {"family": family, "verb": verb, "state": state, "why": why}


@pytest.mark.parametrize(("module", "constant", "carrier"), sorted(ALLOWED))
def test_each_word_needs_its_carrier(module, constant, carrier):
    """The machinery, on made-up links: a listed word answers only where its carrier
    stands."""
    word = next(
        w
        for (m, c, _), w in zip(answers.CLOSED, answers.closed_words(), strict=True)
        if (m, c) == (module, constant)
    )
    link = _link("life", "unsized", word) | {answers.ON_THE_SAVED: True}
    carried = {
        answers.A_COUNTED_SAVE: answers.Standing([_link("protection", "sized", "")]),
        answers.A_REMOVAL: answers.Standing([_link("leave", "sized", "")]),
        answers.AN_ARRIVAL: answers.Standing([_link("enters", "sized", "")]),
        answers.SECOND_CASTS: answers.Standing(figured={f"{carrier}:life"}),
        answers.YARD_HALVES: answers.Standing(figured={f"{carrier}:life"}),
    }.get(carrier, answers.Standing(figured={carrier}))

    def out(standing):
        return answers.unanswered(["LoseLife"], [link], standing=standing)

    assert out(carried) == ()
    assert out(answers.Standing()) == (
        () if carrier == answers.NOTHING_MORE else ("LoseLife",)
    )


def test_a_figure_and_a_zero_answer_answer():
    zero = min(ac.ZERO_ANSWERS)
    for link in (_link("life", "sized", ""), _link("life", "unsized", zero)):
        assert (
            answers.unanswered(["LoseLife"], [link], standing=answers.Standing()) == ()
        )
    other = _link("life", "unsized", "unsized: no such word")
    got = answers.unanswered(["LoseLife"], [other], standing=answers.Standing())
    assert got == ("LoseLife",)


# invariant: another card for the one whose Role has a figure now
def test_the_meter_names_what_is_silent_by_its_word():
    cards = [test_card("Nobody"), test_card("Asmodeus the Archfiend")]
    rows = {c["name"]: card_row(c, BOARDS["limited"]) for c in cards}
    pool = {name: coverage.PoolCard(weight=1.0, land=False) for name in rows}
    lines = coverage.headline(coverage.Census.of(rows, pool))
    at = next(i for i, ln in enumerate(lines) if ln.startswith("SILENT, left out"))
    assert f"| {ac.YOURS_GIVEN_UP}" in "".join(lines[at + 1 : at + 3])
    assert all(ln.startswith("    ") for ln in lines[at + 1 : at + 3])
