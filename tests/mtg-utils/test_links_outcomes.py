"""Exclusive outcomes (``_analysis.links.outcomes``) on real cards (ADR-0056):
the one fact the card-draw, mana and leave links share (``branch``), read off
the terms record by one conversion (``legacy.branches``). Each expected value
is written from the card's text first; the mana and removal numbers read
none of it yet (ADR-0070's amendment "either/or outcomes: the shared fact
and the shared weighing")."""

from __future__ import annotations

from mtg_utils._analysis.links.deaths import DeathLink, card_leave_links
from mtg_utils._analysis.links.mana import card_mana_links
from mtg_utils._analysis.links.outcomes import Branch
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
    each creature without a rope counter on it": both exiles sit in the
    "otherwise", the arm the "if" does not give."""
    links = [link for link in _leave("Fraying Line") if link.to == "exile"]
    assert len(links) == 2
    for link in links:
        assert _arms(link.branch) == [("otherwise", "rest", 2, None)]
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
