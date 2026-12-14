"""A card that only removes tokens it made itself removes nothing of anyone's
(ADR-0070's amendment "own-token cleanups"; the owner's ruling of 2026-12-13,
"own-token cleanups out; one-type sweeps in"; the coordinator's G153), on real
cards (``mtg_utils.testkit``). "Tokens created with [this object]" is a linked
ability (CR 607.2c): it refers only to the objects the card's own ability put
onto the battlefield, whoever controls them. Phase types the filter as every
token; the recovery stage marks it (``ConceptNode.created_with_it``, read by
``reads.names_tokens_it_made``), and the link carries ``tokens_only``."""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import impact, labels
from mtg_utils._analysis.links.deaths import (
    card_death_waits,
    card_leave_links,
    feeds,
)
from mtg_utils.testkit import test_card, test_phase_records

# "destroy all tokens created with this enchantment" (Saproling Burst,
# Tombstone Stairwell); "exile all tokens created with it at the beginning of
# the next end step" (Arcane Artisan); "exile all tokens created with this
# enchantment" (Dual Nature)
_ANY_PLAYERS = (
    "Saproling Burst",
    "Tombstone Stairwell",
    "Arcane Artisan",
    "Dual Nature",
)
# "exile any number of tokens created with this creature" (Tetravus); "exile
# all other tokens created with this creature" (Faerie Artisans): the
# misparsed-shapes row writes their filter as tokens you control
_YOURS = ("Tetravus", "Faerie Artisans")
_BOARDS = (impact.COMMANDER, impact.BRAWL, impact.LIMITED)


def _token_links(name: str):
    return [
        link
        for link in card_leave_links(test_card(name))
        if "Token" in link.narrowed and "SameNameAsParentTarget" not in link.narrowed
    ]


def _raw_token_filters(name: str) -> list[dict]:
    """Every effect target in phase's raw records that is a filter of tokens
    alone (``Typed``, no card type, ``Token`` with ``Another`` at most)."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            target = o.get("target")
            if isinstance(target, dict) and target.get("type") == "Typed":
                props = {p.get("type") for p in target.get("properties") or ()}
                if (
                    not target.get("type_filters")
                    and "Token" in props
                    and props <= {"Token", "Another"}
                ):
                    out.append(target)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for rec in test_phase_records(name):
        walk(rec)
    return out


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", _ANY_PLAYERS + _YOURS)
def test_created_with_mark_canary(name):
    """Phase has no form for "created with [this object]": it types the
    filter as every token (or, after the misparsed-shapes row, every token of
    yours), with no property linking it to the card. The recovery stage
    marks it. Fails once phase writes such a link on the filter: then read
    that and drop the mark (``recovery.mark_created_with``)."""
    raw = _raw_token_filters(name)
    assert raw, (
        f"created-with mark: RETIRE-READY — phase no longer types {name}'s filter"
    )
    assert all(
        {p.get("type") for p in t.get("properties") or ()} <= {"Token", "Another"}
        for t in raw
    ), f"created-with mark: RETIRE-READY — phase links {name}'s tokens; drop the mark"
    assert all(link.tokens_only for link in _token_links(name))


@pytest.mark.parametrize("name", _ANY_PLAYERS + _YOURS)
def test_a_created_with_link_takes_only_the_cards_own_tokens(name):
    links = _token_links(name)
    assert links
    for link in links:
        assert link.tokens_only
        assert not labels.removes(link)
        assert not labels.sweeps(link)
        assert not labels.sweeps_for_the_row(link)
        assert not labels.removes_for_the_row(link)


@pytest.mark.parametrize(
    "name", ["Saproling Burst", "Tombstone Stairwell", "Arcane Artisan"]
)
def test_an_own_token_cleanup_is_no_removal_and_no_board_wipe(name):
    card = test_card(name)
    assert not labels.is_removal(card)
    for board in _BOARDS:
        for side in ("theirs", "yours", "any"):
            assert impact.impact(card, board, side)[0] == 0.0
        assert not labels.removes_for_a_row(card, board)
        assert not labels.sweeps_for_a_row(card, board)


def test_dual_natures_same_name_exile_is_still_read():
    """Dual Nature's other ability ("Whenever a nontoken creature leaves the
    battlefield, exile all tokens with the same name as that creature") takes
    every such token from every source: no "created with", no mark."""
    links = card_leave_links(test_card("Dual Nature"))
    same = [link for link in links if "SameNameAsParentTarget" in link.narrowed]
    assert same
    assert all(not link.tokens_only and labels.removes(link) for link in same)


@pytest.mark.parametrize("name", _YOURS)
def test_your_own_token_cleanup_counts_none_of_your_creatures(name):
    """Tetravus's and Faerie Artisans's exiles take only their own tokens: no
    creature of yours the number counts (it counted their filter, every token
    of yours, on your own side)."""
    for board in _BOARDS:
        assert impact.impact(test_card(name), board, "yours")[0] == 0.0


def test_a_sweep_of_one_type_of_token_stays():
    """Drudge Spell's "destroy all Skeleton tokens" takes every Skeleton token
    from every source (its ruling of 2004-10-04): no "created with", a sweep
    of one creature type."""
    links = [
        link
        for link in card_leave_links(test_card("Drudge Spell"))
        if "Token" in link.narrowed
    ]
    assert links
    for link in links:
        assert not link.tokens_only
        assert labels.removes(link)
        assert labels.sweeps(link)
    assert impact.impact(test_card("Drudge Spell"), impact.COMMANDER, "theirs")[0] > 0


def test_mobilizes_own_tokens_are_unchanged():
    """The existing carriers keep their fact and reading: mobilize's Warriors
    are the controller's own and feed a death wait (Zulaport Cutthroat)."""
    (link,) = [
        link
        for link in card_leave_links(test_card("Dalkovan Packbeasts"))
        if link.verb == "Mobilize"
    ]
    assert (link.whose, link.tokens_only) == ("yours", True)
    assert not labels.removes(link)
    wait = next(
        w
        for w in card_death_waits(test_card("Zulaport Cutthroat"))
        if w.event == "dies"
    )
    assert feeds(link, wait)


@pytest.mark.parametrize("name", _ANY_PLAYERS + _YOURS)
def test_the_number_counts_built_links_only(name):
    """Every link the removal number counts is one the builder built (the
    same object), and none is an own-token cleanup."""
    card = test_card(name)
    built = card_leave_links(card)
    for link in impact.counted_links(card):
        assert any(link is b for b in built)
        assert not link.tokens_only
