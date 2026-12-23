"""The small families' open lines, third part: a return of what was just chosen (Run Away
Together), and a put from a graveyard asked in a way the supply holds no cell for (row
S3.1). Hand figures: ``impact/small-families-3/handH.py`` and ``handP.py``, worked from
the supply file's cells before the code."""

import pytest

from mtg_utils._analysis.job_quality import removal
from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import deaths, families
from mtg_utils._analysis.links.enters import card_enter_links
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED, impact
from mtg_utils._analysis.links.labels import removes_for_a_row
from mtg_utils.testkit import test_card

ENTERS = next(f for f in families.FAMILIES if f.name == "enters")


def _puts(name, board):
    """The registry's figures of a card's puts: (part -> value, statuses)."""
    got = families.figures_of(ENTERS, test_card(name), board, None)
    sized = {g.part: g.value for g in got if g.value}
    return sized, {g.status for g in got if g.value}


# ── a return of what was just chosen ──────────────────────────────────────────


# theirs: a return to hand, the share away (.51, .50) of 0.722 and 0.549; yours whole
@pytest.mark.parametrize(
    ("board", "theirs", "yours"), [(LIMITED, 0.368, 0.789), (BRAWL, 0.273, 0.600)]
)
def test_a_return_of_the_chosen_two_reads_one_a_side(board, theirs, yours):
    # {1}{U}: Unsubstantiate's own cost and reach, one creature of each side
    got = test_card("Run Away Together")
    assert impact(got, board, "theirs")[0] == pytest.approx(theirs, abs=0.01)
    assert impact(got, board, "yours")[0] == pytest.approx(yours, abs=0.01)
    assert (
        impact(got, board, "theirs")[0]
        == impact(test_card("Unsubstantiate"), board, "theirs")[0]
    )
    assert removes_for_a_row(got, board)


def test_the_two_chosen_are_targets_with_different_controllers():
    (link,) = deaths.card_leave_links(test_card("Run Away Together"))
    assert (link.route, link.to, link.types) == ("move", "hand", ("Creature",))
    assert (link.whose, link.targets, link.targeted) == ("either", 1, True)


def test_a_creature_each_opponent_picks_is_theirs_and_no_target():
    link = deaths.card_leave_links(test_card("Summon: Valefor"))[0]
    assert (link.whose, link.per_opponent, link.targeted) == ("theirs", True, False)
    # the greatest among a player's own creatures is one of theirs whenever
    # they have a creature: each player's, no narrowing by half
    assert link.each_player


# a return to hand: the share away (.53, .51, .52) of 0.730, 0.512 and 1.268
@pytest.mark.parametrize(
    ("board", "theirs"), [(LIMITED, 0.390), (BRAWL, 0.263), (COMMANDER, 0.660)]
)
def test_a_greatest_creature_each_opponent_picks_reads_no_narrowing(board, theirs):
    got = impact(test_card("Summon: Valefor"), board, "theirs")[0]
    assert got == pytest.approx(theirs, abs=0.01)


# invariant: the sacrifice sister reads so on the base too
@pytest.mark.parametrize("name", ["Summon: Valefor", "Fleshbag Marauder"])
def test_a_creature_each_opponent_gives_up_answers_creatures(name):
    assert removal.answers_creatures(test_card(name)) is True


# invariant: each player's own choice, one land a type, stays unread
def test_a_choice_every_player_makes_stays_unread():
    assert deaths.card_leave_links(test_card("Planar Overlay")) == ()


# ── a put asked in a way the supply holds no cell for (row S3.1) ──────────────


@pytest.mark.parametrize(
    ("name", "board", "cards", "points"),
    [
        ("Fiendish Panda", LIMITED, 0.259, 2.158),  # its death x P(one of 3 or less)
        ("Fiendish Panda", BRAWL, 0.155, 1.280),
        ("Raise the Past", LIMITED, 0.476, 3.645),  # one card of 2 or less, a floor
        ("Raise the Past", BRAWL, 0.321, 2.517),
        ("Dewdrop Cure", LIMITED, 0.487, 3.794),  # the gift's third card is no second
        ("Dewdrop Cure", BRAWL, 0.359, 2.865),
    ],
)
def test_a_bounded_return_reads_one_card_under_the_bound(name, board, cards, points):
    sized, statuses = _puts(name, board)
    assert sized["yours creature"] == pytest.approx(cards, abs=0.004)
    assert sized["yours, the arrivals' presence"] == pytest.approx(points, abs=0.03)
    assert statuses == {"quick pass"}


def test_a_bound_by_its_own_power_is_the_printed_one():
    assert [k.own_bound for k in card_enter_links(test_card("Fiendish Panda"))] == [3]
    assert [
        k.own_bound for k in card_enter_links(test_card("Alesha, Who Laughs at Fate"))
    ] == [2]


@pytest.mark.parametrize(("board", "cards"), [(LIMITED, 0.103), (BRAWL, 0.056)])
def test_a_noncreature_permanent_card_reads_that_supply_and_no_body(board, cards):
    sized, statuses = _puts("Astelli Reclaimer", board)
    assert sized == {"yours noncreature": pytest.approx(cards, abs=0.002)}
    assert statuses == {"quick pass"}


@pytest.mark.parametrize(("board", "cards"), [(LIMITED, 0.206), (BRAWL, 0.138)])
def test_a_repeating_return_is_held_to_what_its_bound_takes(board, cards):
    sized, statuses = _puts("Alesha, Who Laughs at Fate", board)
    # the cap's cards the bound lets it take; unbound it reads about .002 more
    assert sized["yours creature"] == pytest.approx(cards, abs=0.001)
    assert statuses == {"quick pass"}


def test_a_later_return_reads_its_bound_too():
    # a death trigger's "mana value 3 or less": .2721 on the base, the bound unread
    sized, _ = _puts("Cavalier of Night", LIMITED)
    assert sized["yours creature"] == pytest.approx(0.244, abs=0.004)


# invariant: a dungeon completed is counted by nobody, and one venture is no dungeon
def test_a_condition_nobody_counts_stays_open():
    (link,) = card_enter_links(test_card("Barrowin of Clan Undurr"))
    assert ar.quick_reading(link, test_card("Barrowin of Clan Undurr"), LIMITED) is None


# invariant: a return the supply reads whole, and a plain bounce, do not move
# (the bounce at the share away, .51, of 0.723)
def test_the_plain_sisters_stand():
    assert _puts("Zombify", LIMITED)[0]["yours creature"] == pytest.approx(
        0.629, abs=0.002
    )
    assert impact(test_card("Unsummon"), LIMITED, "theirs")[0] == pytest.approx(
        0.369, abs=0.002
    )
