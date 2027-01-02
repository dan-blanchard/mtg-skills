"""A card cast without paying its mana cost saves that mana (CR 118.9; discover
701.57a, cascade 702.85a): the cost family's free cast. Each range is worked by hand:
the cards the card's own draw line already reads times the mean mana value of the
nonland cards limited plays at or under the bound (2.19 at 3, 2.52 at 4), the card
itself counted once, by the draw family."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import answers
from mtg_utils._analysis.links import cost_changes as cc
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links.impact import BOARDS, LIMITED
from mtg_utils.testkit import test_card

# (``LIMITED``: the kinds' reading; a card's own count is
# ``test_links_own_door.py``'s)
BRAWL = BOARDS["brawl"]


def _saved(name, board=LIMITED):
    return ci.mana_saved(test_card(name), board)


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # discover 3 as it enters: .766 cards x .75 cast (kept in hand else) x 2.19
        ("Etali's Favor", 1.24, 1.28),
        # discover 4 from a land: .334 x .75 x 2.52
        ("Hidden Courtyard", 0.62, 0.65),
        # cascade under seven mana: .441 x the mean at 6 or less (about 2.9)
        ("Annoyed Altisaur", 1.26, 1.30),
        # an instant or sorcery of 4 or less from the graveyard: .291 x about 2.35
        ("Daring Waverider", 0.64, 0.73),
    ],
)
def test_a_free_cast_saves_the_mean_mana_value_times_its_uses(name, least, most):
    saved = _saved(name).yours
    assert least < saved.value < most
    assert saved.status == "quick pass"


def test_cascade_takes_a_card_of_lower_mana_value():
    links = cc.card_cost_links(test_card("Annoyed Altisaur"))
    assert [link.most for link in links if link.what == cc.FREE_CAST] == [6]


# invariant: the kinds' reading, which no card's own count moves
def test_the_saving_that_had_a_use():
    # .334 uses, most from turn 8 on, when about a third of 2.52 more mana is spent
    assert 0.18 < _saved("Hidden Courtyard").yours_used.value < 0.20
    assert 0.43 < _saved("Etali's Favor").yours_used.value < 0.47
    brawl = _saved("Hidden Courtyard", BRAWL).yours_used
    assert 0.0 < brawl.value != _saved("Hidden Courtyard").yours_used.value


def test_a_discovered_card_is_saved_for_once_and_drawn_once():
    card = test_card("Hidden Courtyard")
    links = [link for link in cc.card_cost_links(card) if link.what == cc.FREE_CAST]
    assert [(link.verb, link.most) for link in links] == [("Discover", 4)]
    drawn = di.cards_gained(card, LIMITED)
    assert 0.32 < drawn < 0.35
    assert _saved("Hidden Courtyard").yours.value == pytest.approx(
        drawn * 0.75 * 2.52, abs=0.01
    )


# invariant: an opponent's discover, and a search, keep the word they had
@pytest.mark.parametrize(
    ("name", "word"),
    [
        # the permanent's owner discovers its mana value
        ("Zoyowa's Justice", "unsized: a free cast of a card no bound sizes"),
        # found by a search, cast if bargained: no draw line says how often
        ("Beseech the Mirror", "unsized: a free cast no use count reads"),
    ],
)
def test_a_bound_nothing_sizes_stays_a_word(name, word):
    assert _saved(name).yours.why == (word,)
    assert _saved(name).yours.value == 0


# invariant: a cast that pays is linked neither before nor after
def test_a_cast_that_pays_its_cost_is_no_free_cast():
    # "you may play lands and cast spells from the top of your library": paid for
    links = cc.card_cost_links(test_card("The Belligerent"))
    assert not [link for link in links if link.what == cc.FREE_CAST]
    assert _saved("The Belligerent").yours.value == 0


def test_the_saving_answers_for_the_free_cast_on_its_line():
    row = fm.card_row(test_card("Daring Waverider"), LIMITED)
    links = [lk for unit in row["units"] for lk in unit["links"]]
    saved = [lk for lk in links if lk["family"] == "cost"]
    assert [lk["state"] for lk in saved] == ["sized"]
    assert answers.unanswered(("CastFromZone",), saved) == ()


# invariant: a free cast no figure comes of leaves its line to who read it before
def test_a_free_cast_with_no_figure_adds_no_link_to_its_line():
    row = fm.card_row(test_card("Beseech the Mirror"), LIMITED)
    links = [lk for unit in row["units"] for lk in unit["links"]]
    assert not [lk for lk in links if lk["family"] == "cost" and lk["role"] != "cost"]


# invariant: the card a payment buys is the draw line's; its mana buys nothing twice
def test_a_free_cast_leaves_what_a_payment_buys_alone():
    card = test_card("Lobelia, Defender of Bag End")
    figure = sum(
        f.value
        for f in fm.figures_of(fm.by_name("leave"), card, LIMITED, None)
        if f.part == "yours: paid artifact"
    )
    assert 0.42 < figure < 0.46


def test_a_card_made_plotted_is_a_free_cast_on_a_later_turn():
    # .444 cards plotted x the mean nonland card (about 3.01); the mana is read a turn on
    saved = _saved("Make Your Own Luck")
    assert 1.30 < saved.yours.value < 1.37
    assert 0.43 < saved.yours_used.value < 0.46


# invariant: a card plotted from your own hand brings no card and has no free draw link
def test_a_card_plotted_from_your_hand_is_no_free_cast():
    links = cc.card_cost_links(test_card("Kellan Joins Up"))
    assert not [link for link in links if link.what == cc.FREE_CAST]
    assert _saved("Kellan Joins Up").yours.value == 0


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # four legendary creatures: the play line's .0053 uses x 3.01
        ("Clive's Hideaway", 0.012, 0.020),
        # an attack with three creatures: .091 turns of it a copy, and the one card aside
        # is played on the first of them alone: under .27 (.063 read x 3.01; LOW: as if
        # the same games had such an attack each turn)
        ("Windbrisk Heights", 0.16, 0.25),
        # two cards aside, played by one hit: .208 x 3.01
        ("Evercoat Ursine", 0.58, 0.67),
        # its combats outnumber the one card aside: the hideaway's .402 x 3.01
        ("Fight Rigging", 1.18, 1.24),
    ],
)
def test_a_hideaway_saves_as_often_as_its_card_is_played(name, least, most):
    assert least < _saved(name).yours.value < most


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # the draw number's own turns: the end steps after the permanent arrives
        ("Krang & Shredder", 0.25, 0.27),
        ("Sword of Once and Future", 0.14, 0.16),
        ("Mind's Dilation", 0.39, 0.42),
        ("Gix, Yawgmoth Praetor", 0.030, 0.045),
    ],
)
def test_the_saving_is_read_on_the_turns_the_draw_number_uses(name, least, most):
    assert least < _saved(name).yours_used.value < most


@pytest.mark.parametrize(
    ("name", "least", "most"),
    [
        # .441 cards off the top, .575 of them spells, x 3.01
        ("Etali, Primal Storm", 0.74, 0.79),
        # the card off the top is played: a land saves nothing
        ("Urza, Lord High Artificer", 0.18, 0.22),
        ("Gix, Yawgmoth Praetor", 0.16, 0.19),
    ],
)
def test_a_land_off_the_top_is_no_spell(name, least, most):
    assert least < _saved(name).yours.value < most


def test_the_draw_number_counts_no_land_among_cards_it_may_only_cast():
    etali = di.cards_gained(test_card("Etali, Primal Storm"), LIMITED)
    assert 0.24 < etali < 0.27


# invariant: a card that may be played is a card, a land among them too
def test_a_land_off_the_top_that_may_be_played_is_still_a_card():
    assert _saved("Urza, Lord High Artificer").yours.value > 0.0
    assert di.cards_gained(test_card("Urza, Lord High Artificer"), LIMITED) > 0.1


# invariant: the kinds' reading, which no card's own count moves
def test_the_saving_says_it_is_carried_off_limited():
    assert ci.FREE_CAST_CARRIED in _saved("Hidden Courtyard", BRAWL).yours.why
    assert ci.FREE_CAST_CARRIED not in _saved("Hidden Courtyard").yours.why


# invariant: the saving has one line on a card's sheet, the cost family's
def test_a_free_cast_has_one_line_for_its_mana():
    draw = fm.figures_of(
        fm.by_name("draw"), test_card("Daring Waverider"), LIMITED, None
    )
    assert not [f for f in draw if "mana" in f.part]


# invariant: held on the base already; it fails where a copy cast free is no free cast
def test_a_copy_cast_free_saves_its_mana():
    # .432 uses x the mean nonland card at 3 or less (2.19)
    assert 0.92 < _saved("Shiko, Paragon of the Way").yours.value < 0.97
