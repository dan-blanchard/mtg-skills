"""The table step, B1: who decides, as the record names it
(``_analysis.links.terms``; ADR-0070's amendment "the table step, B1: a
decider who may be the controller").

B1-0: the record names the decider the text names. Each test reads a real
card's record (``mtg_utils.testkit``) and states its deciders literally,
worked from the card's oracle text.
"""

from __future__ import annotations

import pytest

from mtg_utils._analysis.links import terms as tm
from mtg_utils._card_ir.crosswalk.reads import tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _records(name: str, tag: str) -> list[tm.Terms]:
    """The instruction records of ``name``'s instructions of phase's ``tag``,
    in tree order."""
    out: list[tm.Terms] = []
    for tree in trees_for(test_card(name)):
        tt = tm.terms(tree)
        seen: set[tm.TermsKey] = set()
        for unit in tree.units:
            for concept in unit.iter_concepts():
                key = tt.key_of(concept.node)
                if (
                    key is not None
                    and key not in seen
                    and tag_of(concept.node) == tag
                    and tt[key].role == "instruction"
                ):
                    seen.add(key)
                    out.append(tt[key])
    return out


def _whos(name: str, tag: str) -> list[tuple[tuple[str, str, str], ...]]:
    """Each such record's deciders as (who, how, written)."""
    return [
        tuple((d.who, d.how, d.written) for d in rec.decides)
        for rec in _records(name, tag)
    ]


def test_unless_any_player_pays_is_any_players():
    """ "Unless any player pays {2}, search your library for a card, put that
    card into your hand, then shuffle." (Rhystic Tutor) and "Return two
    target creature cards from your graveyard to your hand unless any player
    pays {X}." (Soul Strings): one payment by any player stops it (CR
    118.12a: "[Do something] unless [a player does something else]" means
    "[A player may do something else]. If [that player doesn't], [do
    something]"), so the payer is any player, not each player in turn."""
    assert _whos("Rhystic Tutor", "SearchLibrary") == [
        (("any_player", "unless", "unless_instruction"),)
    ]
    assert _whos("Soul Strings", "ChangeZone") == [
        (("any_player", "unless", "unless_instruction"),)
    ]
    # "For each land, destroy that land unless any player pays 1 life."
    assert _whos("Cleansing", "Destroy") == [
        (("any_player", "unless", "unless_instruction"),)
    ]


def test_target_opponent_may_is_another_players():
    """ "Target opponent may draw a card." (Phelddagrif's third ability) and
    "At the beginning of your end step, target opponent may draw four cards."
    (Kuroki, Thief of Talents): the player who may is the target opponent,
    another player, where phase names the "may" by the player the clause
    declares (``DeclaredPlayer``). "Choose target player. They may discard up
    to X cards." (Mishra's Command) stays a player the controller picks."""
    assert _whos("Phelddagrif", "Draw") == [(("another", "may", "named_player"),)]
    assert _whos("Kuroki, Thief of Talents", "Draw") == [
        (("another", "may", "named_player"),)
    ]
    assert ("chosen_player", "may", "named_player") in {
        d for rec in _whos("Mishra's Command", "Discard") for d in rec
    }


def test_that_permanents_controller_may_sacrifice_is_its_controllers():
    """ "Return target nonland permanent to its owner's hand. Then that
    permanent's controller may sacrifice a land of their choice." (Chain of
    Vapor) and "That creature's controller may sacrifice a land of their
    choice." (Chain of Silence): one reading for one wording, the controller
    of the object the spell names, who may be the spell's controller (CR
    701.21a: "A player can't sacrifice ... a permanent they don't
    control")."""
    for name in ("Chain of Vapor", "Chain of Silence"):
        assert _whos(name, "Sacrifice") == [
            (("target_controller", "may", "instruction"),)
        ], name


# ── B1-1: the alignment fact and the share, switched off ──────────────────────


def _site(name: str, tag: str, index: int = 0) -> tm.Site:
    """The site of ``name``'s ``index``-th instruction of phase's ``tag``."""
    for tree in trees_for(test_card(name)):
        tt = tm.terms(tree)
        keys = [
            tt.key_of(concept.node)
            for unit in tree.units
            for concept in unit.iter_concepts()
            if tag_of(concept.node) == tag
        ]
        found = [k for k in dict.fromkeys(keys) if k is not None]
        if len(found) > index:
            return tm._site(tree, tt, found[index])
    raise LookupError((name, tag, index))


#: Six instructions whose decider may be the controller, with whether that
#: player is the instruction's own (the alignment fact), worked from the text:
#: (card, phase's tag, which of them, the decider, aligned).
ALIGNMENT = [
    # "Each player may search their library for up to X creature cards ...":
    # the searcher decides and gains
    ("Weird Harvest", "SearchLibrary", 0, "each_player", True),
    # "Return target creature to its owner's hand unless its controller pays
    # {1}.": the payer controls the creature that leaves
    ("Crystal Shard", "Bounce", 0, "target_controller", True),
    # "At the beginning of each player's upkeep, that player may sacrifice a
    # creature of their choice.": the sacrificer decides (CR 701.21a)
    ("Pillar Tombs of Aku", "Sacrifice", 0, "each_player", True),
    # "Counter target spell unless its controller pays {X}. Scry 2.": the scry
    # is yours, whoever pays
    ("Condescend", "Scry", 0, "target_controller", False),
    # "that creature's controller may have it deal damage equal to its power to
    # any target of their choice": the permanent hit is whoever's they pick
    ("Pandemonium", "DealDamage", 0, "each_player", False),
]


def _decider(s: tm.Site) -> tm.Decider:
    (found,) = [d for d in s.record.decides if d.who in tm.MAY_BE_YOU]
    return found


def test_the_alignment_fact():
    """The record says whether the deciding player is the instruction's own
    (``Decider.aligned``, ``After.aligned``): five deciders, and Pillar Tombs
    of Aku's own sacrifice, "If that player doesn't, they lose 5 life and you
    sacrifice this enchantment": the wait is on the upkeep's player's option,
    the sacrifice the controller's (not aligned)."""
    for name, tag, index, who, aligned in ALIGNMENT:
        d = _decider(_site(name, tag, index))
        assert (d.who, d.aligned) == (who, aligned), name
    own = _site("Pillar Tombs of Aku", "Sacrifice", 1).record.after
    assert own is not None
    assert (own.relation, own.decider, own.aligned) == ("did_not", "each_player", False)


#: The same six read on each share: (decided, optional) on the controller's
#: share and on another player's.
RESOLVED = {
    "Weird Harvest": ((False, True), (True, False)),
    "Crystal Shard": ((False, False), (True, False)),
    "Pillar Tombs of Aku": ((False, True), (True, False)),
    "Condescend": ((True, False), (True, False)),
    "Pandemonium": ((True, False), (True, False)),
}


def test_resolved_reads_an_aligned_decider_as_the_shares_player():
    """On the controller's share an aligned decider who may be the controller
    is the controller (an option of theirs, no other player's decision); on
    another player's share, another player's decision; a decider that is not
    the instruction's own player is another player's decision on both. With
    no share the record reads as written (another player's decision)."""
    for name, tag, index, _who, _aligned in ALIGNMENT:
        s = _site(name, tag, index)
        mine, theirs = RESOLVED[name]
        assert (tm.decided(s, share="you"), tm.optional(s, share="you")) == mine, name
        assert (
            tm.decided(s, share="another"),
            tm.optional(s, share="another"),
        ) == theirs, name
        assert (tm.decided(s), tm.optional(s)) == (True, False), name
        assert tm.resolved(s.record, None) is s.record
    own = _site("Pillar Tombs of Aku", "Sacrifice", 1)
    for share in (None, "you", "another"):
        assert tm.decided(own, share=share), share
        assert tm.after_is_condition(own, share=share), share


def test_resolved_reads_an_aligned_wait_as_the_shares_player():
    """An "if they do" / "if they don't" on an option of a player who may be
    the controller, where that player is the instruction's own
    (``After.aligned``), is read on the share as the decider is
    (``terms.resolved``'s wait branch). Curse of Chaos: "that attacking player
    may discard a card. If the player does, they draw a card." On the
    controller's share the draw waits on the controller's own option: no other
    player's decision, an own condition; on another player's share, that
    player's decision and no own condition. Pillar Tombs of Aku: "that player
    may sacrifice a creature of their choice. If that player doesn't, they
    lose 5 life": on the controller's share a free decline of their own (no
    condition), on another player's that player's decision (a condition)."""
    draw = _site("Curse of Chaos", "Draw")
    assert draw.record.after is not None
    assert (draw.record.after.decider, draw.record.after.aligned) == (
        "each_player",
        True,
    )
    assert (tm.decided(draw, share="you"), tm.own_condition(draw, share="you")) == (
        False,
        True,
    )
    assert (
        tm.decided(draw, share="another"),
        tm.own_condition(draw, share="another"),
    ) == (True, False)
    loss = _site("Pillar Tombs of Aku", "LoseLife")
    assert (
        tm.conditional(loss, share="you"),
        tm.decided(loss, share="you"),
    ) == (False, False)
    assert (
        tm.conditional(loss, share="another"),
        tm.decided(loss, share="another"),
    ) == (True, True)
    # as written, another player's decision and a condition on every share
    for s in (draw, loss):
        assert (tm.conditional(s), tm.decided(s)) == (True, True)


def test_leave_links_are_built_per_share():
    """ "Whenever a player casts a creature spell, that player sacrifices a
    permanent of their choice unless they pay {1}." (Aether Barrier): no row
    turns its payer, so the build for the controller's share reads the
    sacrifice as the controller's own choice (certain), another player's as
    that player's decision (not certain), and the build with no share as
    written (not certain). A card whose records no share changes is built
    once (Condescend)."""
    from mtg_utils._analysis.links import deaths

    card = test_card("Aether Barrier")
    certain = {
        share: {lk.certain for lk in deaths.card_leave_links(card, share)}
        for share in (None, "you", "another")
    }
    assert certain == {None: {False}, "you": {True}, "another": {False}}
    plain = test_card("Condescend")
    for share in ("you", "another"):
        assert deaths.card_leave_links(plain, share) is deaths.card_leave_links(plain)


def test_no_share_changes_no_fact():
    """With no share every record reads as written, and a tree whose records
    a share changes nowhere (``terms.reads_by_share``) reads the same on
    every share and builds its leave links once: on every testkit card. The
    removal number and the removal row, read by no side, are main's values
    (:data:`AS_WRITTEN`)."""
    from mtg_utils._analysis.links import deaths, impact, labels
    from mtg_utils.testkit import snapshot_records

    shares = ("you", "another")
    by_share = 0
    for rec in snapshot_records():
        name = rec["name"]
        card = test_card(name)
        for tree in trees_for(card):
            records = list(tm.terms(tree).values())
            assert all(tm.resolved(rec, None) is rec for rec in records)
            if tm.reads_by_share(tree):
                by_share += 1
                continue
            for share in shares:
                assert all(tm.resolved(rec, share) == rec for rec in records), name
                assert deaths.leave_links(tree, share) is deaths.leave_links(tree)
        assert deaths.card_leave_links(card, None) is deaths.card_leave_links(card)
    assert by_share > 0
    for name, (yours, theirs, any_side, row) in AS_WRITTEN.items():
        card = test_card(name)
        got = [
            impact.impact(card, impact.COMMANDER, side)[0]
            for side in ("yours", "theirs", "any")
        ]
        assert got == pytest.approx([yours, theirs, any_side], abs=5e-4), name
        assert labels.removes_for_a_row(card, impact.COMMANDER) is row, name


#: The removal number on Commander with no share (yours, theirs, any) and the
#: removal row's answer: main's values (a97cb0dc), read with every record as
#: written. Each "unless" or "may" below reads as another player's decision
#: (the condition value) on every side. Aether Barrier: "that player
#: sacrifices a permanent of their choice unless they pay {1}." Crystal Shard:
#: "Return target creature to its owner's hand unless its controller pays
#: {1}." Pillar Tombs of Aku: "that player may sacrifice a creature of their
#: choice." (its row False on Commander: under half a plain kill a game).
AS_WRITTEN = {
    "Aether Barrier": (0.1101, 0.1415, 0.1415, True),
    "Crystal Shard": (0.5284, 0.5342, 0.5666, True),
    "Pillar Tombs of Aku": (0.4226, 0.3438, 0.4226, False),
}


def test_the_removal_number_reads_its_sides_build_when_asked():
    """Switched on by a caller (none does in this slice), the removal number
    reads the build of its side's share: Aether Barrier's sacrifice, on your
    side your own choice (certain), takes more of your creatures than the
    record as written says; on the opponents' side, their decision, it is the
    record as written; the removal row, read on the opponents' side, is the
    same either way."""
    from mtg_utils._analysis.links import impact, labels

    card = test_card("Aether Barrier")
    board = impact.COMMANDER
    yours = impact.impact(card, board, "yours")[0]
    assert impact.impact(card, board, "yours", by_side=True)[0] > yours > 0
    assert impact.impact(card, board, "theirs", by_side=True) == impact.impact(
        card, board, "theirs"
    )
    assert labels.removes_for_a_row(card, board, by_side=True) == (
        labels.removes_for_a_row(card, board)
    )


def test_a_row_still_turns_what_it_turned_on_every_share():
    """The share is read after the rows' rewrites (``legacy._read_for``): a
    decider a row reads as the controller's own "you may" (DRAW L25c on
    "Each player may search their library for up to X creature cards" — Weird
    Harvest) stays the controller's on another player's share too."""
    import dataclasses

    from mtg_utils._analysis.links import legacy

    s = _site("Weird Harvest", "SearchLibrary")
    (row,) = [dep for dep in legacy.DRAW if dep.flag == "L25c"]
    assert row.reads is not None
    turned = row.reads(s.record, None)
    assert [(d.who, d.aligned) for d in turned.decides] == [("you", True)]
    site = dataclasses.replace(s, record=turned)
    for share in (None, "you", "another"):
        assert tm.optional(site, share=share), share
        assert not tm.decided(site, share=share), share
