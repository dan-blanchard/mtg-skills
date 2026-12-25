"""Saves that give something up, a mode's, a group's and an adventure's save, granted
mana wards and a pick of a kind (batch B9, second half): real cards through
``protected``. The figures: ``impact/saves-2/planner/hand.py``."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links import protection as pr
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import quick_pass as qp
from mtg_utils._analysis.links import save_impact as si
from mtg_utils._analysis.links.impact import BRAWL, LIMITED
from mtg_utils.testkit import test_card


@pytest.mark.parametrize(
    ("name", "limited", "brawl", "near"),
    [
        # another creature, by the spread and no mana: it covers the round Yahenni arrives
        ("Yahenni, Undying Partisan", 1.262, 0.881, 0.01),
        # a card and no mana: the round it arrives too, at the one condition value
        ("Guardian of New Benalia", 1.3645, 1.226, 0.01),
        # itself, once, for every other creature
        ("Selfless Spirit", 1.6257, 1.5787, 0.01),
        # one mode, at the figure of the instant that has it alone
        ("Stone by Sunlight", 0.4544, 0.3596, 0.01),
        # an adventure's instant, at the casts of its card
        ("Bofur, Reliable Guardian // Concerted Care", 0.3935, 0.3733, 0.01),
        # a Spirit, itself, as it enters, on the Spirits' own mix
        ("Rattlechains", 0.2656, 0.2287, 0.01),
        # a mana ward to your Dragons, 0.95 of them delivered (the grants' formula), a
        # Human's own (.0383, .0250 with itself among the creatures that may be Dragons)
        ("Dragon's Disciple", 0.0260, 0.0159, 0.01),
        # a paid save asks its mana
        ("Vanguard of the Rose", 0.844, 0.641, 0.01),
        # a land given up is always there to give (the code's figure, not by hand)
        ("Sylvan Safekeeper", 1.068, 0.944, 0.01),
    ],
)
def test_a_figure_by_hand(name, limited, brawl, near):
    for board, by_hand in ((LIMITED, limited), (BRAWL, brawl)):
        got = pi.protected(test_card(name), board)
        assert got.yours == pytest.approx(by_hand, rel=near)
        assert got.status == qp.QUICK


@pytest.mark.parametrize(
    ("name", "marks"),
    [
        ("Yahenni, Undying Partisan", (si.PAID_BESIDE,)),
        ("Selfless Spirit", (si.PAID_BESIDE, si.ONCE_GONE)),
    ],
)
def test_what_a_save_gives_up_is_said(name, marks):
    assert set(marks) <= set(pi.protected(test_card(name), LIMITED).marks)


@pytest.mark.parametrize("name", ["Heroic Intervention", "Family Reunion"])
def test_a_group_reads_one_creature(name):
    """Heroic Intervention {1}{G}, and Family Reunion's second mode whatever its first
    gives, read the one-creature instant's kept creatures (Gods Willing's), each at
    its own later turn."""
    group, one = (pi.protected(test_card(n), LIMITED) for n in (name, "Gods Willing"))
    assert group.kept == pytest.approx(one.kept)
    assert group.status == qp.QUICK
    assert one.status == pi.STATED


@pytest.mark.parametrize("name", ["Veil of Summer", "Inspiring Call", "Silkguard"])
def test_a_group_of_a_kind_is_not_read_as_all_your_creatures(name):
    """Hexproof from two colours, creatures with a +1/+1 counter, modified ones."""
    got = pi.protected(test_card(name), LIMITED)
    assert got.yours == 0
    assert si.GROUP in got.words


def test_two_options_of_a_choice_are_never_added():
    card = test_card("Stone by Sunlight")
    (link,) = (
        lk for lk in pr.card_protection_links(card) if lk.verb == "indestructible"
    )
    other = replace(link, ability="other", option=link.option._replace(option=0))
    save = si.link_save(link, card, LIMITED)
    less = replace(save, ability="other", points=save.points / 2)
    links = {link.ability: link, "other": other}
    once = si._one_use({link.ability: save, "other": less}, links)
    assert list(once.values()) == [save]


@pytest.mark.parametrize(
    ("name", "word"),
    [
        # the card it discards is of a kind, the life is no permanent: unread
        ("Adanto Vanguard", si.GIVES_UP),
        # its Aura is on an artifact: no creature's stay
        ("Hardlight Containment", pi.GRANTED_WARD),
    ],
)
# invariant: unread before and after, for the reason its word gives
def test_what_stays_unread_says_why(name, word):
    got = pi.protected(test_card(name), LIMITED)
    assert got.yours == 0
    assert word in got.words
