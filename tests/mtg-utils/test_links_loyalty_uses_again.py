"""A walker's minus paid as it lands is used as often as counted (decision 212, ADR-0070's
amendment "a walker's ultimate, at its own turn"): 1.13 / 1.27 / 1.54 uses where the
printed loyalty pays it once / twice / three times or more. Each figure is the same
card's figure read once, times that."""

import pytest

from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.deaths import card_death_links
from mtg_utils._analysis.links.draw_impact import card_use_turns, cards_gained
from mtg_utils._analysis.links.draws import card_draw_links
from mtg_utils._analysis.links.supplies import LoyaltyCost
from mtg_utils.testkit import test_card


# invariant: the 1.13 uses held before road-removal; only the card that shows it changed
@pytest.mark.parametrize(
    ("board", "once", "value"), [("LIMITED", 0.612, 0.691), ("BRAWL", 0.469, 0.529)]
)
def test_a_minus_paid_once_is_used_1_13_times(board, once, value):
    # Ob Nixilis Reignited: -3 on 5 printed, any creature (Vivien Reid's minus reads the
    # fliers since road-removal)
    got = im.impact(test_card("Ob Nixilis Reignited"), getattr(im, board), "theirs")
    assert got[0] == pytest.approx(value, abs=0.004)
    assert got[0] > once + 0.04


@pytest.mark.parametrize(("board", "value"), [("LIMITED", 0.700), ("BRAWL", 0.584)])
def test_a_minus_paid_twice_is_used_1_27_times(board, value):
    # Narset, Parter of Veils: -2 on 5 printed, used 1.27 times. Her look finds a
    # noncreature, nonland card among four with the chance the looks' own reading
    # gives (0.651: "cards for later"), so the found card counts 0.651 a use beside
    # a quarter of the others that fit (4 x 0.231 - 0.651): 0.720 a use, not 1.401
    (look,) = card_draw_links(test_card("Narset, Parter of Veils"))
    assert (look.loyalty, look.loyalty.paid, look.looked) == (-2, 2, 4)
    got = cards_gained(test_card("Narset, Parter of Veils"), getattr(im, board))
    assert got == pytest.approx(value, abs=0.02)


def test_a_minus_paid_three_times_is_used_1_54_times():
    # Oko, the Ringleader: -1 on 3 printed (a 3/3 Elk); 0.689 Elks read once
    links = card_death_links(test_card("Oko, the Ringleader"))
    paid = {int(lk.loyalty): lk.loyalty.paid for lk in links if lk.loyalty is not None}
    assert paid.get(-5, 1) == 1
    for board, value in ((im.LIMITED, 1.061), (im.BRAWL, 0.891)):
        got = im.bodies(test_card("Oko, the Ringleader"), board)
        assert got == pytest.approx(value, abs=0.01)


def test_a_sweep_paid_as_it_lands_is_used_again_too():
    # Elspeth, Sun's Champion's -3 on 4 printed: 0.2013 read once; the later uses
    # meet fuller boards, so the creatures grow by a little more than 1.13
    got = im.impact(test_card("Elspeth, Sun's Champion"), im.LIMITED, "theirs")
    assert got[0] == pytest.approx(0.2333, abs=0.002)


def test_a_back_faces_minus_is_paid_twice_and_its_line_stays_open():
    # Chandra, Roaring Flame's -2 on 4 printed is paid twice (0.722 creatures where
    # 0.569 are read once); the number reads 0 all the same while nobody has counted
    # how often a planeswalker's back face turns up (``links.opened``)
    card = test_card("Chandra, Fire of Kaladesh // Chandra, Roaring Flame")
    paid = {int(k.loyalty): k.loyalty.paid for k in card_death_links(card) if k.loyalty}
    assert paid[-2] == 2
    assert im.impact(card, im.LIMITED, "theirs")[0] == 0


def test_a_minus_of_x_is_paid_once():
    # Sorin, Grim Nemesis: -X on 6 printed is no minus paid six times
    links = card_death_links(test_card("Sorin, Grim Nemesis"))
    paid = [lk.loyalty.paid for lk in links if lk.loyalty == -1]
    assert set(paid) == {1}


def test_a_minus_saved_for_that_is_no_ultimate_is_used_once():
    # Tamiyo, Seasoned Scholar: -3 on 2 printed, the -7 costlier: once when she has
    # plussed, not the share that use an ultimate. The uses say so: the card's
    # figure alone reads the same either way since its -3, a return of an instant
    # or sorcery card, reads the share that was there
    card = test_card("Tamiyo, Inquisitive Student // Tamiyo, Seasoned Scholar")
    (link,) = [k for k in card_draw_links(card) if k.loyalty == -3]
    assert (link.loyalty.ultimate, link.loyalty_wait) == (False, 1)
    uses = sum(u for _t, u in card_use_turns(link, card, im.LIMITED))
    assert uses == pytest.approx(0.773, abs=0.005)  # 0.182 at the ultimates' share
    assert cards_gained(card, im.LIMITED) == pytest.approx(0.705, abs=0.005)


def test_a_use_on_the_boards_last_turn_has_no_later_one():
    last = len(im.LIMITED.reaches) - 1
    cost = LoyaltyCost(-1, 3, ultimate=False)
    assert im.used_again(((last, 0.5),), cost, im.LIMITED) == ((last, 0.5),)
    early = im.used_again(((3, 0.5),), cost, im.LIMITED)
    assert sum(used for _turn, used in early) == pytest.approx(0.5 * 1.54, abs=0.01)
