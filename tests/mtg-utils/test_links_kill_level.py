"""The measured level of a timed kill (E31; Dan's rulings of 2026-12-01), on
the real boards: a timed single-target removal takes ``Board.kill_level``
(0.915) a cast of opposing creatures, measured on spells and carried to every
other timed delivery (ruling A: an enters trigger, a planeswalker's minus, an
Aura on its host, a Saga chapter), on every reading it has (aimed, main's
share for a combat narrowing, one target per opponent); a fight spell and a
bite spell take ``spell_fight_share`` (0.96) of that; the three condition
shares, stated, are read divided by the level where the kill takes it, so a
conditional kill does not move; a sweep, an edict, a repeatable use and a
fight or bite by an enters trigger take no level; the removal line holds
where it was (ruling B).

Each value is computed by hand in its row: one opponent on ``LIMITED``,
three on ``COMMANDER``; a timed use held until a creature is there takes
``min(1, M)`` = 1 given one or more; a narrowing's measured figure f reads
``1 - (1 - f)^opponents`` (``Board.narrowing_basis``)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from mtg_utils._analysis.links.deaths import card_leave_links
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    counted_links,
    impact,
    per_use,
    stays_as,
)
from mtg_utils._analysis.links.labels import removes
from mtg_utils.testkit import test_card

L, C = LIMITED, COMMANDER


def _link(name: str):
    links = [
        link
        for link in counted_links(test_card(name), accepts=removes)
        if link.whose != "self"
    ]
    assert len(links) == 1, (name, links)
    return links[0]


@pytest.mark.parametrize(
    ("name", "on_limited", "on_commander", "levelled"),
    [
        # "Destroy target creature.": the level, 0.915
        ("Murder", 0.915, 0.915, True),
        # "Destroy target creature with toughness 4 or greater.": Toughness:GE's
        # measured figure 0.84 of a plain kill; L 0.915 x 0.84, C 0.915 x
        # (1 - 0.16^3)
        ("Gallant Strike", 0.915 * 0.84, 0.915 * (1 - 0.16**3), True),
        # "When this creature enters, destroy target creature an opponent
        # controls.": the level, carried to an enters trigger
        ("Ravenous Chupacabra", 0.915, 0.915, True),
        # kicker, "exile target nonland permanent instead": the one condition
        # value TIMES the level (the owner's rulings of 2026-12-02): 0.915 x 0.70
        ("Tear Asunder", 0.915 * 0.70, 0.915 * 0.70, True),
        # "if another permanent with the same name is on the battlefield":
        # another's condition, the same one value: 0.915 x 0.70
        ("Winnow", 0.915 * 0.70, 0.915 * 0.70, True),
        # "you may sacrifice an artifact or creature. When you do, exile target
        # artifact or creature an opponent controls": gives up, the same one
        # value: 0.915 x 0.70
        (
            "Invasion of New Capenna // Holy Frazzle-Cannon",
            0.915 * 0.70,
            0.915 * 0.70,
            True,
        ),
        # a fight spell: 0.915 x 0.96 = 0.8784 (was 0.867)
        ("Prey Upon", 0.915 * 0.96, 0.915 * 0.96, True),
        # a bite spell: 0.915 x 0.96 = 0.8784 (was 1.0)
        ("Bite Down", 0.915 * 0.96, 0.915 * 0.96, True),
        # "[-3]: Destroy target creature.": a minus, counted once, the level
        # carried
        ("Ob Nixilis Reignited", 0.915, 0.915, True),
        # "I — Destroy target creature.": a Saga chapter, the level carried
        ("The Death of Gwen Stacy", 0.915, 0.915, True),
        # "Enchanted creature gets -2/-2.": an Aura on the creature it is put on,
        # held for one of toughness 2 or less (k: L 0.54, C 0.41 of creatures),
        # the level carried: 0.915 x P(one such | any), from the spread of an
        # opponent's counts p_n. L: sum p_n (1 - 0.46^n) over n >= 1 is 0.5203,
        # over 1 - 0.299: 0.915 x 0.7422. C, three opponents, each with none such
        # sum p_n 0.59^n = 0.6225: 0.915 x (1 - 0.6225^3) / (1 - 0.4113^3)
        (
            "Dead Weight",
            0.915 * 0.5203 / 0.701,
            0.915 * (1 - 0.6225**3) / (1 - 0.4113**3),
            True,
        ),
        # bargained, "it fights up to one target creature you don't control": an
        # enters fight keeps its reading, timed_fight 0.867 x the one condition
        # value 0.70
        ("Agatha's Champion", 0.867 * 0.70, 0.867 * 0.70, False),
        # an enters trigger's bite by any creature of yours: the bite spell's, .96
        ("Hunter's Talent", 0.915 * 0.96, 0.915 * 0.96, True),
        # "Destroy all creatures.": timed_sweep 1.233 x the opponents' pooled
        # mean, L 1 x 1.6017, C 3 x 1.5146
        ("Wrath of God", 1.233 * 1.6017, 3 * 1.233 * 1.5146, False),
        # "Target player sacrifices a creature of their choice.": timed for an
        # opponent with a creature, 1
        ("Diabolic Edict", 1.0, 1.0, False),
        # "{T}: Destroy target creature.", each turn it is out: 1 - the share of
        # turns an opponent has none, L 1 - 0.299, C 1 - 0.4113^3
        ("Visara the Dreadful", 1 - 0.299, 1 - 0.4113**3, False),
    ],
)
def test_a_timed_kill_takes_the_measured_level(
    name, on_limited, on_commander, levelled
):
    link = _link(name)
    stays = stays_as(test_card(name))
    for board, hand in ((L, on_limited), (C, on_commander)):
        got = per_use(link, board, "theirs", stays)
        assert hand - 0.003 < got < hand + 0.003, (name, board.name, got)
        # the level moves it exactly where it is taken, and nowhere else (a
        # condition multiplies it since the owner's rulings of 2026-12-02)
        other = per_use(link, replace(board, kill_level=0.5), "theirs", stays)
        moves = abs(other - got) > 1e-9
        assert moves == levelled, (name, got, other)


def test_a_narrowing_or_a_target_per_opponent_never_beats_a_plain_kill():
    """A narrowing cannot make a kill better than a plain one, on any path
    (the review of the slice, finding 1): "Destroy target attacking
    creature" (Kill Shot, the combat path) and "attacking or blocking"
    (Divine Verdict, main's share) read no more than Murder on limited, and
    Grasp of Fate's one target per opponent takes no more a use than it."""
    murder = impact(test_card("Murder"), L, "theirs")[0]
    assert impact(test_card("Kill Shot"), L, "theirs")[0] <= murder + 1e-9
    assert impact(test_card("Divine Verdict"), L, "theirs")[0] <= murder + 1e-9
    grasp = test_card("Grasp of Fate")
    for board in (L, C):
        (link,) = [
            lk for lk in counted_links(grasp, accepts=removes) if lk.per_opponent
        ]
        per_murder = per_use(_link("Murder"), board, "theirs")
        assert per_use(link, board, "theirs", stays_as(grasp)) <= (
            board.opponents * per_murder + 1e-9
        )
    # one opponent: the level a use, as Murder
    (link,) = [lk for lk in counted_links(grasp, accepts=removes) if lk.per_opponent]
    assert per_use(link, L, "theirs", stays_as(grasp)) == pytest.approx(0.915)


def test_the_removal_line_holds_where_it_was():
    """Dan's ruling B of 2026-12-01: the level corrects how much a kill
    spell removes; it is no evidence that a card which takes no level is
    removal. The line is a share of the plain kill spell with no level:
    Commander's 0.43, Brawl's and limited's 0.16 (0.5 x 0.867; 0.2 x 0.813,
    0.2 x 0.782), at any level."""
    for board, line in (
        (L, 0.16),
        (BRAWL, 0.120),
        (C, 0.340),
    ):  # repinned: hold's level (slice H)
        assert board.removal_line == pytest.approx(line)
        assert replace(board, kill_level=0.5).removal_line == pytest.approx(line)


def test_the_level_and_the_share_are_the_measured_ones():
    for board in (L, C):
        assert board.kill_level == 0.915
        assert board.spell_fight_share == 0.96
        assert board.timed_fight == 0.867
        assert board.conditional == 0.7


@pytest.mark.parametrize("board", [L, C], ids=["limited", "commander"])
def test_a_clean_kill_card_and_a_conditional_one_move_by_the_level(board):
    """At the card level, on the real boards (arrival read): Murder's number
    is 0.915 of what it is with the level at 1, and so is Tear Asunder's
    kicked exile since the condition value multiplies the level (the owner's
    rulings of 2026-12-02; until then a condition was read divided by it)."""
    unlevelled = replace(board, kill_level=1.0)
    murder = test_card("Murder")
    assert impact(murder, board, "theirs")[0] == pytest.approx(
        0.915 * impact(murder, unlevelled, "theirs")[0]
    )
    tear = test_card("Tear Asunder")
    assert impact(tear, board, "theirs")[0] == pytest.approx(
        0.915 * impact(tear, unlevelled, "theirs")[0]
    )


def test_damage_a_creature_deals_itself_is_no_bite():
    """Cut Propulsion ("Target creature deals damage to itself equal to its
    power"): phase's ``DealDamage`` with ``damage_source: Target`` on the
    ``ParentTarget``, the creature dealing it, needs no creature of yours:
    no bite. Bite Down's damage goes to another target: a bite."""
    cut = [
        link for link in card_leave_links(test_card("Cut Propulsion")) if link.creature
    ]
    assert cut
    assert not any(link.bite for link in cut)
    bite = [link for link in card_leave_links(test_card("Bite Down")) if link.creature]
    assert bite
    assert all(link.bite for link in bite)
