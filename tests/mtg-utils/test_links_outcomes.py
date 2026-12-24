"""Exclusive outcomes (``_analysis.links.outcomes``) on real cards (ADR-0056):
the one fact the card-draw, mana and leave links share (``branch``), read off
the terms record by one conversion (``legacy.branches``), and the shared
weighing of them (``arm_chance``, ``combine``), which the card-draw number
calls for every outcome and the removal number for a mode chosen at random
(machinery tests on fictional links, below). Each expected value is written
from the card's text first; the mana number reads none of it yet (ADR-0070's
amendment "either/or outcomes: the shared fact and the shared weighing")."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from mtg_utils._analysis.links import impact as removal
from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links, death_links
from mtg_utils._analysis.links.draw_impact import cards_gained
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.outcomes import (
    Branch,
    add,
    arm_chance,
    combine,
    taken,
)
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _leave(name: str) -> tuple[DeathLink, ...]:
    return card_leave_links(test_card(name))


def _arms(branch: tuple[Branch, ...]) -> list[tuple]:
    """Each outcome a link sits in, outermost first, without its group."""
    return [(b.kind, b.arm, b.arms, b.share) for b in branch]


def _one_group(*branches: tuple[Branch, ...]) -> None:
    """The links' outcomes are one group, named by the record's key: plain
    strings and numbers (no ``id()``, no record object)."""
    groups = {b.group for branch in branches for b in branch}
    assert len(groups) == 1
    (group,) = groups
    assert group is not None
    face, origin, unit, path = group
    assert isinstance(face, str)
    assert isinstance(origin, str)
    assert isinstance(unit, int)
    assert all(isinstance(step, (str, int)) for step in path)


# ── S0: the shared fact on a death or mana link, one card a kind ──────────────


def test_a_die_rows_links_carry_their_row():
    """Myrkul's Edict: "Roll a d20. 1—9 | Choose an opponent. That player
    sacrifices a creature of their choice. 10—19 | Each opponent sacrifices
    a creature of their choice. 20 | Each opponent sacrifices a creature with
    the greatest power …": three sacrifices, one a row, each the share of
    the die its row covers (CR 706.1a: N equally likely outcomes; 706.3a):
    9/20, 10/20, 1/20."""
    links = [link for link in _leave("Myrkul's Edict") if link.route == "sacrifice"]
    assert sorted(_arms(link.branch)[0] for link in links) == [
        ("die", "0", 3, 0.45),
        ("die", "1", 3, 0.5),
        ("die", "2", 3, 0.05),
    ]
    _one_group(*(link.branch for link in links))


def test_a_coin_flips_win_carries_its_half():
    """Boompile: "{T}: Flip a coin. If you win the flip, destroy all nonland
    permanents": the destroy sits in the flip's win (CR 705.2), one half
    (CR 705.1: "equal likelihood that either side lands face up")."""
    (link,) = [link for link in _leave("Boompile") if link.route == "destroy"]
    assert _arms(link.branch) == [("flip", "win_effect", 2, 0.5)]
    assert link.branch[0].times == 1


def test_a_mode_chosen_at_random_carries_its_share():
    """Umaro, Raging Yeti: "choose one at random — … • Umaro deals 5 damage
    to any target": the damage is the third of three modes, a third of the
    time."""
    links = [link for link in _leave("Umaro, Raging Yeti") if link.route == "damage"]
    assert links
    for link in links:
        assert _arms(link.branch) == [("random", "2", 3, 1 / 3)]


def test_an_instead_puts_each_arm_in_one_group():
    """Dark Temper: "deals 2 damage to target creature. If you control a
    black permanent, destroy the creature instead": the destroy is the arm
    the condition gives (``taken``), the damage the rest (CR 614.1a: an
    "instead" is a replacement), and the two are one group."""
    links = _leave("Dark Temper")
    (damage,) = [link for link in links if link.route == "damage"]
    (destroy,) = [link for link in links if link.route == "destroy"]
    assert _arms(damage.branch) == [("instead", "rest", 2, None)]
    assert _arms(destroy.branch) == [("instead", "taken", 2, None)]
    _one_group(damage.branch, destroy.branch)


def test_an_otherwise_arm_is_the_rest():
    """Fraying Line: "that player may pay {2}. If they do, they put a rope
    counter on a creature they control. Otherwise, exile this artifact and
    each creature without a rope counter on it": in the record both exiles
    sit in the "otherwise", the arm the "if" does not give, and the "if"
    never holds on the use counted (``held`` ``False``): the decision falls
    to each turn's active player, the controller's own on their own upkeep
    (the owner's ruling G61 of 2026-12-06), and the exile takes the artifact
    with it, so the one use counted is a decline (``terms._Builder.
    _declined_once``). Neither exile is conditional."""
    links = [
        link
        for tree in trees_for(test_card("Fraying Line"))
        for link in death_links(tree, leaves=True)
        if link.to == "exile"
    ]
    assert len(links) == 2
    for link in links:
        assert _arms(link.branch) == [("otherwise", "rest", 2, None)]
        assert [one.held for one in link.branch] == [False]
        assert not link.conditional
    _one_group(*(link.branch for link in links))


def test_a_vote_carries_its_voters_and_its_tie_rule():
    """Magister of Worth: "each player votes for grace or condemnation. …
    If condemnation gets more votes or the vote is tied, destroy all
    creatures other than this creature": the destroy is the second choice
    (no chance read), every player votes (CR 701.38a), and a tie goes to
    condemnation."""
    (link,) = [link for link in _leave("Magister of Worth") if link.route == "destroy"]
    assert _arms(link.branch) == [("vote", "1", 2, None)]
    (vote,) = link.branch
    assert (vote.voters, vote.tie_rule, vote.tie_arm) == ("each_player", "arm", "1")


def test_a_mana_link_carries_its_die_row():
    """Journey to the Lost City: "roll a d20. 1—9 | You may put a land card
    from among those cards onto the battlefield": the land sits in the first
    of three rows, 9/20 of the die (CR 706.1a, 706.3a)."""
    (link,) = card_mana_links(test_card("Journey to the Lost City"))
    assert link.kind == "land"
    assert _arms(link.branch) == [("die", "0", 3, 0.45)]


def test_an_if_you_win_takes_its_abilitys_key():
    """Fire Juggler: "clash with an opponent. If you win, this creature
    deals 4 damage to each creature blocking it" (CR 701.30d: a player wins
    a clash with the higher mana value): the record types no group for an
    "if you win" written as a condition, so it takes its ability's key."""
    (link,) = _leave("Fire Juggler")
    assert _arms(link.branch) == [("won", "won", 2, None)]
    (won,) = link.branch
    assert won.group is not None
    assert won.group[3] == ()


# ── S1: the shared weighing, on literal arms ─────────────────────────────────


@dataclass(frozen=True)
class _Link:
    """A stand-in for a link of any family: only its outcomes."""

    branch: tuple[Branch, ...]


_GROUP = ("Imaginary Face", "ability", 0, ("effect",))
_VALUE = 0.7


def _arm(kind: str, arm: str, arms: int, share=None, **more) -> Branch:
    return Branch(_GROUP, kind, arm, arms, share, own=False, **more)


def _combine(*pairs: tuple[float, _Link]) -> float:
    return combine(list(pairs), value=_VALUE)


def test_a_die_table_is_weighed_by_the_faces_each_row_covers():
    """A d20's rows 1—9, 10—19 and 20 (CR 706.1a: twenty equally likely
    outcomes; 706.3a) worth 2, 3 and 6: 9/20 x 2 + 10/20 x 3 + 1/20 x 6."""
    rows = [_arm("die", str(i), 3, share) for i, share in enumerate((0.45, 0.5, 0.05))]
    got = _combine(
        *((worth, _Link((row,))) for worth, row in zip((2, 3, 6), rows, strict=True))
    )
    assert got == pytest.approx(0.45 * 2 + 0.5 * 3 + 0.05 * 6)
    assert arm_chance(rows[0], value=_VALUE) == 0.45


def test_a_coin_flip_is_one_half():
    """A coin flip (CR 705.1: "equal likelihood that either side lands face
    up"): a win worth 4 and a loss worth 2 read 4 / 2 + 2 / 2; a win alone,
    with nothing on a loss, half of it; three flips at once three halves."""
    win = _arm("flip", "win_effect", 2, 0.5)
    lose = _arm("flip", "lose_effect", 2, 0.5)
    assert _combine((4.0, _Link((win,))), (2.0, _Link((lose,)))) == pytest.approx(3.0)
    assert _combine((4.0, _Link((win,)))) == pytest.approx(2.0)
    thrice = _arm("flip", "win_effect", 2, 0.5, times=3)
    assert _combine((4.0, _Link((thrice,)))) == pytest.approx(6.0)


def test_a_vote_reads_its_smaller_outcome():
    """A vote's two choices worth 2 and 7 read 2, whoever votes (CR 701.38a);
    one choice that does nothing here reads nothing."""
    first = _arm("vote", "0", 2)
    second = _arm("vote", "1", 2)
    assert _combine((2.0, _Link((first,))), (7.0, _Link((second,)))) == 2.0
    assert _combine((7.0, _Link((second,)))) == 0.0


def test_friend_or_foe_reads_the_best_label():
    """Labels are the controller's own choice: the best."""
    friend = _arm("labels", "0", 2)
    foe = _arm("labels", "1", 2)
    assert _combine((2.0, _Link((friend,))), (7.0, _Link((foe,)))) == 7.0


def test_an_instead_reads_the_rest_of_its_condition():
    """An "instead" (CR 614.1a): the arm its condition gives already reads the
    condition value with its link (``taken``), the other arm the rest of it,
    and a link outside the group is added."""
    taken_arm = _arm("instead", "taken", 2)
    rest = _arm("instead", "rest", 2)
    assert taken((rest,)) is None
    assert taken((taken_arm,)) is taken_arm
    got = _combine(
        (0.7 * 3, _Link((taken_arm,))), (2.0, _Link((rest,))), (1.0, _Link(()))
    )
    assert got == pytest.approx(1.0 + 0.7 * 3 + (1 - _VALUE) * 2)
    assert arm_chance(taken_arm, value=_VALUE) == 1.0
    assert arm_chance(rest, value=_VALUE) == pytest.approx(1 - _VALUE)
    assert arm_chance(rest, value=_VALUE, reads_its_own_doing=True) == pytest.approx(
        1 - _VALUE
    )
    if_not = _arm("if_not", "rest", 2)
    assert arm_chance(if_not, value=_VALUE, reads_its_own_doing=True) == 1.0


def test_links_resolving_together_are_added_one_after_another():
    """Card draw's ``together`` adds left to right from 0.0, as it always
    did; Python's ``sum`` of floats compensates its rounding and would move
    a number in its last digit."""
    parts = [0.1] * 10
    total = 0.0
    for part in parts:
        total += part
    assert add(parts) == total
    assert _combine(*((0.1, _Link(())) for _ in parts)) == total


# ── S1: the card-draw number unchanged on real cards ─────────────────────────


@pytest.mark.parametrize(
    ("name", "before"),
    [
        # ``cards_gained`` before the weighing moved (main f409b3a8's dump) on
        # the limited, Brawl and Commander boards; the first three are worked
        # by hand in ``test_links_draw_impact``
        (
            "Contact Other Plane",
            (
                1.63893228125,
                1.1619233305,  # repinned: hold's level (slice H)
                1.3663765072,  # repinned: hold's level (slice H)
            ),  # repinned: Brawl length 8.225 (slice L)
        ),
        (
            "Winter Sky",
            (
                0.37087999999999993,
                0.3080006613,
                0.3452949203,
            ),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # (Sail into the West's vote moved on the two-player boards with
        # either/or outcomes' S6: test_links_weighed_outcomes)
        (
            "Cryptic Annelid",
            (
                1.1332740,
                0.824416958,
                0.8933029777,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_the_card_draw_number_is_unchanged(name, before):
    """Contact Other Plane's d20 rows, Winter Sky's coin flip and Cryptic
    Annelid's three scries ("scry 1, then scry 2,
    then scry 3", added in one unit) read what they read before the
    weighing moved here."""
    for board, was in zip((LIMITED, BRAWL, COMMANDER), before, strict=True):
        got = cards_gained(test_card(name), board)
        assert was * (1 - 1e-9) <= got <= was * (1 + 1e-9), board.name


# ── S3: the removal number adds the modes chosen at random, on fictional links ─
#
# Machinery tests of ``impact.impact``'s path from scored links to the number
# (``outcomes_weighed``, then ``sum_by_ability``). The links are fictional
# (the one real card the step moves is legal nowhere and is no test card): the
# link builder is stood in for (``counted_links``), and each link reads a
# literal worth times the number's own chance of a use (``impact._chance``,
# which gives a mode chosen at random its share), so every expected value is
# worked from literals.

_YETI = {"name": "Imaginary Rampaging Yeti", "type_line": "Creature — Yeti", "cmc": 4}


def _death(ability: str, *branch: Branch, verb: str) -> DeathLink:
    """A fictional destroy of an opponent's creature by ``ability`` of the
    fictional card, in the outcomes ``branch``; ``verb`` names it."""
    return DeathLink(
        card=_YETI["name"],
        route="destroy",
        rule="",
        certain=True,
        whose="theirs",
        reach="one",
        role="effect",
        delivery="triggered:enters",
        repeatable=False,
        verb=verb,
        ability=f"{_YETI['name']}|{ability}",
        branch=branch,
    )


def _random(group: int, arm: int, arms: int) -> Branch:
    """Arm ``arm`` of the fictional ability's ``group``-th mode chosen at
    random among ``arms``, each ``1 / arms`` of the time."""
    key = (_YETI["name"], "trigger", 0, ("effect", group))
    return Branch(key, "random", str(arm), arms, 1 / arms, own=False)


def _removal(monkeypatch, worths: dict[DeathLink, float]) -> float:
    """``impact.impact`` of the fictional card on the opponents' side of the
    Commander board, its counted links ``worths``' keys, each read at its
    literal worth times the number's chance of a use (``_chance``)."""

    def links(_card, **_kwargs):
        return list(worths)

    def worth(_card, link, board, _side, **_kwargs):
        return worths[link] * removal._chance(link, board)

    monkeypatch.setattr(removal, "counted_links", links)
    monkeypatch.setattr(removal, "card_link_impact", worth)
    # the cap on the creatures ever there is far above every sum below
    assert removal._ever(_YETI, COMMANDER, "theirs") > 2.0
    got, _best = removal.impact(_YETI, COMMANDER, "theirs")
    return got


def test_three_modes_chosen_at_random_are_added_at_a_third_each(monkeypatch):
    """One ability, "choose one at random" of three destroys worth 0.3, 0.6
    and 0.9: each happens a third of the time, so the modes are added at
    their shares (the owner's ruling R13 of 2026-12-02), 0.3 / 3 + 0.6 / 3 +
    0.9 / 3 = 0.1 + 0.2 + 0.3 = 0.6, never the best mode's 0.3 alone."""
    worths = {
        _death("enters", _random(0, arm, 3), verb=f"mode {arm}"): worth
        for arm, worth in enumerate((0.3, 0.6, 0.9))
    }
    for link in worths:
        assert removal._chance(link, COMMANDER) == pytest.approx(1 / 3)
    assert _removal(monkeypatch, worths) == pytest.approx(0.6)


def test_links_in_no_random_mode_read_as_before(monkeypatch):
    """Beside the random modes of the first test (0.6 together), a second
    ability whose destroys sit in an "instead" (worth 0.5 for the arm its
    condition gives, 0.2 the rest) and a plain destroy (0.4): that ability
    reads its own outcomes as their own kind does, never a random mode's
    share (since either/or outcomes' S8 an "instead" is weighed: 0.5 + 0.30 x
    0.2 = 0.56, the plain destroy resolving with either arm, the better), and
    is added to the first: 0.6 + 0.56 = 1.16."""
    group = (_YETI["name"], "activated", 1, ("effect",))
    other = {
        _death(
            "attack", Branch(group, "instead", "taken", 2, None, own=True), verb="up"
        ): 0.5,
        _death(
            "attack", Branch(group, "instead", "rest", 2, None, own=True), verb="plain"
        ): 0.2,
        _death("attack", verb="apart"): 0.4,
    }
    assert _removal(monkeypatch, other) == pytest.approx(0.56)
    modes = {
        _death("enters", _random(0, arm, 3), verb=f"mode {arm}"): worth
        for arm, worth in enumerate((0.3, 0.6, 0.9))
    }
    assert _removal(monkeypatch, {**modes, **other}) == pytest.approx(1.16)


def test_two_random_groups_on_one_ability_do_not_mix(monkeypatch):
    """One ability with two modes chosen at random: a first of three destroys
    worth 0.3, 0.6 and 0.9 (0.1 + 0.2 + 0.3 = 0.6 at a third each) and a
    second of two worth 0.4 and 1.6 (0.2 + 0.8 = 1.0 at a half each). Each
    group adds its own arms; the two groups resolve together, so the number
    keeps the better (the removal number's ``together``, max): 1.0. Mixing
    the five arms into one group would read 0.1 + 0.2 + 0.3 + 0.2 + 0.8 =
    1.6; the best single link alone 0.8."""
    first = {
        _death("enters", _random(0, arm, 3), verb=f"first {arm}"): worth
        for arm, worth in enumerate((0.3, 0.6, 0.9))
    }
    second = {
        _death("enters", _random(1, arm, 2), verb=f"second {arm}"): worth
        for arm, worth in enumerate((0.4, 1.6))
    }
    assert _removal(monkeypatch, {**first, **second}) == pytest.approx(1.0)


def test_friend_or_foe_puts_each_label_in_one_group():
    """Pir's Whim: "For each player, choose friend or foe. Each friend
    searches their library for a land card, puts it onto the battlefield
    tapped, then shuffles. Each foe sacrifices an artifact or enchantment of
    their choice." The land is the friend's label (the first), the
    sacrifice the foe's (the second): two labels of one group, each its own
    outcome (CR 701.38c: a choice of friend or foe is no vote)."""
    (land,) = card_mana_links(test_card("Pir's Whim"))
    (sacrifice,) = [link for link in _leave("Pir's Whim") if link.route == "sacrifice"]
    assert _arms(land.branch) == [("labels", "0", 2, None)]
    assert _arms(sacrifice.branch) == [("labels", "1", 2, None)]
    _one_group(land.branch, sacrifice.branch)


def test_an_if_you_dont_puts_its_own_instruction_in_the_arm_it_gives():
    """Gilded Drake: "exchange control of this creature and up to one target
    creature an opponent controls. If you don't or can't make an exchange,
    sacrifice this creature." The sacrifice of the card is the arm the "if
    you don't" gives (``taken``), under its condition."""
    links = [link for link in _leave("Gilded Drake") if link.route == "sacrifice"]
    assert links
    for link in links:
        assert link.whose == "self"
        assert link.conditional
        assert _arms(link.branch) == [("if_not", "taken", 2, None)]


def test_a_vote_whose_every_outcome_removes_is_never_never():
    """The coordinator's ruling G76 of 2026-12-06 (under the owner's
    delegation): for a row's label a vote's outcome is "never" only where the
    outcome the rulings read does not remove. Fictional links of one vote
    ("each player votes for [0] or [1]", each player voting, no tie rule):
    with three opponents the vote reads its smaller outcome, so a label link
    in one outcome alone is never, and links of the label in both outcomes
    are not (whichever comes removes); against one opponent with a tie rule
    the forced outcome alone comes (``outcomes.forced_arm``), whatever else
    holds a link."""
    from types import SimpleNamespace

    from mtg_utils._analysis.links import labels
    from mtg_utils._analysis.links.outcomes import never

    group = ("A Fictional Council", "trigger", 0, ("execute", "effect"))

    def arm(name: str, tie_rule: str = "none") -> Branch:
        return Branch(
            group,
            "vote",
            name,
            2,
            None,
            own=False,
            voters="each_player",
            tie_rule=tie_rule,
            tie_arm="1" if tie_rule == "arm" else None,
        )

    assert never(arm("0"), 3)
    assert never(arm("0"), 3, {"0"})
    assert not never(arm("0"), 3, {"0", "1"})
    assert never(arm("0", "arm"), 1, {"0", "1"})
    assert not never(arm("1", "arm"), 1, {"0", "1"})
    one = SimpleNamespace(branch=(arm("0"),))
    other = SimpleNamespace(branch=(arm("1"),))
    assert labels._never_there(one, 3, [one])
    assert not labels._never_there(one, 3, [one, other])
    assert not labels._never_there(other, 3, [one, other])
