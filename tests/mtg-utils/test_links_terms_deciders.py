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
    # Chain of Vapor's player is named beside the "may" since phase v0.148.0
    for name, how in (
        ("Chain of Vapor", "named_player"),
        ("Chain of Silence", "instruction"),
    ):
        assert _whos(name, "Sacrifice") == [(("target_controller", "may", how),)], name


# ── B1-1 and B1-3: the alignment fact and the share ──────────────────────────────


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


#: Four instructions whose decider may be the controller, with whether that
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
    # "that creature's controller may have it deal damage equal to its power to
    # any target of their choice": the permanent hit is whoever's they pick
    ("Pandemonium", "DealDamage", 0, "each_player", False),
]


def _decider(s: tm.Site) -> tm.Decider:
    (found,) = [d for d in s.record.decides if d.who in tm.MAY_BE_YOU]
    return found


def test_a_first_clause_unless_reaches_no_later_sentence():
    """ "Counter target spell unless its controller pays {X}. Scry 2."
    (Condescend): the scry is yours whoever pays, and since the blocked rows'
    slice the record carries the "unless" down its own sentence only
    (WHERE-PUT; CR 118.12a), so the scry holds no decider; the counter keeps
    its aligned one (the payer controls the spell countered)."""
    assert _site("Condescend", "Scry").record.decides == ()
    assert _decider(_site("Condescend", "Counter")).aligned is True


def test_the_alignment_fact():
    """The record says whether the deciding player is the instruction's own
    (``Decider.aligned``, ``After.aligned``): four deciders, and Pillar Tombs
    of Aku's own sacrifice, "If that player doesn't, they lose 5 life and you
    sacrifice this enchantment": the wait is on the upkeep's player's option,
    the sacrifice the controller's (not aligned)."""
    for name, tag, index, who, aligned in ALIGNMENT:
        d = _decider(_site(name, tag, index))
        assert (d.who, d.aligned) == (who, aligned), name
    own = _site("Pillar Tombs of Aku", "Sacrifice", 1).record.after
    assert own is not None
    assert (own.relation, own.decider, own.aligned) == ("did_not", "each_player", False)


#: The same four read on each share: (decided, optional) on the controller's
#: share and on another player's.
RESOLVED = {
    "Weird Harvest": ((False, True), (True, False)),
    "Crystal Shard": ((False, False), (True, False)),
    "Pillar Tombs of Aku": ((False, True), (True, False)),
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
    # on the controller's share their own discard, priced from spare cards
    # (G82): no other player's decision and no condition
    assert (tm.decided(draw, share="you"), tm.own_condition(draw, share="you")) == (
        False,
        False,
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
    removal number on the opponents' side and on any side, and the removal
    row, read on another player's share or as written, are main's values
    (:data:`AS_WRITTEN`; the "any" side of a link each player decides for
    their own adds the shares, G59); your side moves with the share
    (:func:`test_the_switch_moves_your_side`)."""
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
    for name, (theirs, any_side, row) in AS_WRITTEN.items():
        card = test_card(name)
        got = [
            impact.impact(card, impact.COMMANDER, side)[0] for side in ("theirs", "any")
        ]
        assert got == pytest.approx([theirs, any_side], abs=5e-4), name
        assert labels.removes_for_a_row(card, impact.COMMANDER) is row, name


#: The removal number on Commander (theirs, any) and the removal row's answer:
#: main's values (a97cb0dc), read with every record as written. Each "unless"
#: or "may" below reads as another player's decision (the condition value) on
#: those sides. Aether Barrier: "that player
#: sacrifices a permanent of their choice unless they pay {1}." Crystal Shard:
#: "Return target creature to its owner's hand unless its controller pays
#: {1}." Pillar Tombs of Aku: "that player may sacrifice a creature of their
#: choice." (its row False on Commander: under half a plain kill a game). Its
#: "any" side reads each share on its own since the "any" side's item 2 (the
#: owner's ruling G59: each upkeep is the active player's), 0.2675 + 0.3438 (before the hold's level; repinned after slice H):
#: your share your own option on your upkeeps, in the rounds no opponent has
#: declined (the owner's ruling G67, ``impact.own_stay``;
#: ``test_links_record_fixes_part_two``'s
#: :func:`test_a_decline_by_another_player_ends_the_stay`).
AS_WRITTEN = {
    "Aether Barrier": (0.1168, 0.1168, True),  # repinned: hold's level (slice H)
    # a return to hand: theirs takes the share away (.50; was 0.4133), "any" counts
    # it whole, and it leaves the removal row (was True)
    "Crystal Shard": (0.2064, 0.4517, False),
    "Pillar Tombs of Aku": (0.266, 0.4729, False),  # repinned: hold's level (slice H)
}


#: The cards the share moves on your side (the table step's B1-3, item 1), on
#: limited, Brawl and Commander: (main's value, the value worked by hand).
#: On main each "unless" below read as another player's decision, the one
#: condition value 0.70 (ADR-0070's "one value for every condition"); on your
#: side the payer is you (CR 118.12a: "[Do something] unless [a player does
#: something else]" means "[A player may do something else]. If [that player
#: doesn't], [do something]"), your own option, no condition: the use the link
#: counts once is worth main's divided by 0.70. Since item 4, a permanent "of
#: their choice" you sacrifice is yours to pick (``GLOSSARY.md``, "Free
#: choice": the outcome best for the thing counted, a creature), so the share
#: a victim gives up a creature at (``Board.victim_creature``, 0.25) is read
#: as 1 on your side: Aether Barrier's and Possessed Portal's values are times
#: 4 again (Possessed Portal on Commander up to the creatures you ever have).
#: Aether Barrier: "Whenever a player casts a creature spell, that player
#: sacrifices a permanent of their choice unless they pay {1}." 0.1149 / 0.70
#: = 0.1641; 0.0875 (before the hold's level; repinned after slice H) / 0.70 = 0.1249; 0.1101 / 0.70 = 0.1573 (item 1); times
#: 4: 0.6564; 0.4998; 0.6291 (before the hold's level; repinned after slice H).
#: Plague Fiend moved here too (0.3406 to 0.4866 on Commander) until the "any"
#: side's item 5 read its damaged creature as another player's: no number on
#: your side (:func:`test_combat_damaged_creature_is_another_players`).
#: Slow Motion: "At the beginning of the upkeep of enchanted creature's
#: controller, that player sacrifices that creature unless they pay {2}."
#: 0.4595 / 0.70 = 0.6564; 0.3498 / 0.70 = 0.4998; 0.4403 / 0.70 = 0.6291 (before the hold's level; repinned after slice H).
#: Possessed Portal: "At the beginning of each end step, each player
#: sacrifices a permanent of their choice unless they discard a card." On
#: main another player's decision was also a count-once word ("an opponent's
#: choice"): one use a game. On your side it repeats at every end step (CR
#: 500.1, 512.1: every turn's ending phase begins with its end step), the
#: players' count a round (4 on Commander, 2 on limited and Brawl),
#: every turn the artifact is out from its cast turn: the arrival table's
#: 'other permanent|7' row over the games reaching each turn, times the stay
#: (limited's per-copy table, else survives_other), each use taking a creature
#: where you have one (1 - your_spread[turn][0]), a creature of your pick:
#: turns out 1.3714 / 2.0389 / 2.6712, your side 2.6138 / 2.9855 / 10.0174,
#: read up to the creatures you ever have while it is out (your_creatures +
#: arrivals x turns out: 2.8680 / 3.3676 / 5.6683 (before the hold's level; repinned after slice H)), so 2.6138 / 2.9855 /
#: 5.6683 (before the hold's level; repinned after slice H); at the victim's share 0.25 (item 1) 0.6534 / 0.7464 / 2.5043
#: (``impact/table-b1-3/handwork.py``, Board fields only; ``handwork.txt``).
SWITCH_MOVERS = {
    "Aether Barrier": (
        (0.1149, 0.0722, 0.0909),
        # your own creature spells while it is out (1.35 / 1.14 / 1.52), the permanent
        # you give up a creature for .95 / .73 / .91 of them
        (1.2795, 0.8283, 1.3764),
    ),
    "Slow Motion": (
        (0.4595, 0.2888, 0.3635),
        (0.6564, 0.4024, 0.5194),
    ),  # repinned: hold's level (slice H): main's reading scaled by the code's hand ratio; back-solved, no derivation
    "Possessed Portal": (
        (0.0783, 0.0534, 0.0884),
        # limited's is a card's of eight mana: .739 of the turns out by hand, 1.97 of the
        # 2.6619 it read; the others from the code
        (1.9943, 1.9218, 5.0432),
    ),  # repinned: hold's level (slice H): main's reading scaled by the code's hand ratio; back-solved, no derivation
}


def test_the_switch_moves_your_side():
    """The removal number reads the build of its side's share: on your side,
    an "unless" you pay is your own option (:data:`SWITCH_MOVERS`); on the
    opponents' side, their decision, as written."""
    from mtg_utils._analysis.links import impact

    boards = (impact.BOARDS["limited"], impact.BOARDS["brawl"], impact.COMMANDER)
    for name in ("Aether Barrier", "Slow Motion", "Possessed Portal"):
        main, hand = SWITCH_MOVERS[name]
        card = test_card(name)
        got = [impact.impact(card, b, "yours")[0] for b in boards]
        assert got == pytest.approx(hand, abs=2e-3), name
        for before, after in zip(main, hand, strict=True):
            assert after - before > 4e-3, name


def test_a_row_still_turns_what_it_turned_on_every_share():
    """The share is read after the rows' rewrites (``legacy._read_for``): a
    decider a row reads as the controller's own "you may" stays the
    controller's on another player's share too. The row here is machinery
    only (a fictional row reading every "may" as the controller's, as DRAW
    L25c did before the table step's B1-3 deleted it), on Weird Harvest's
    "Each player may search their library for up to X creature cards"."""
    import dataclasses

    from mtg_utils._analysis.links import legacy

    s = _site("Weird Harvest", "SearchLibrary")

    def yours(rec: tm.Terms, _d: object) -> tm.Terms:
        return dataclasses.replace(
            rec,
            decides=tuple(dataclasses.replace(x, who="you") for x in rec.decides),
        )

    row = legacy.Departure(
        "L0", ("opponent_decides",), "a test row", 1, lambda _d: True, reads=yours
    )
    d = legacy.DrawRead(s, s.unit, None, None, "SearchLibrary", own_unit=True)
    for share in (None, "you", "another"):
        site = legacy._read_for("opponent_decides", [row], d, share)
        assert [(x.who, x.aligned) for x in site.record.decides] == [("you", True)]
        assert not tm.decided(site, share=share), share
        # without the row, the share decides
        bare = legacy._read_for("opponent_decides", [], d, share)
        assert tm.decided(bare) is (share != "you"), share


def test_the_share_moves_nothing_through_a_link_wrong_by_its_text():
    """A leave link wrong by its card's text (the backlog), through which the
    share moves no number: the record's payer is not the instruction's own
    player there, so it reads as written on every share (main's values on
    Commander, yours and theirs).

    Mind Whip: "At the beginning of the upkeep of enchanted creature's
    controller, that player may pay {3}. If they don't, this Aura deals 2
    damage to that player and you tap that creature." phase writes the damage
    on that player (since v0.148.0; on the enchanted creature before), so the
    damage instruction acts on the player who declines (its wait aligned) and
    it makes no leave link.

    Soul Tithe: "At the beginning of the upkeep of enchanted permanent's
    controller, that player sacrifices it unless they pay {X}, where X is its
    mana value." phase writes the sacrifice on the Aura itself, where "it" is
    the enchanted permanent; the payer does not control the Aura, so the
    payer is not aligned, and the link is the card's own (no number reads a
    side's creatures through it)."""
    from mtg_utils._analysis.links import deaths, impact

    damage = _site("Mind Whip", "DealDamage")
    assert damage.record.after is not None
    assert (damage.record.after.decider, damage.record.after.aligned) == (
        "chosen_player",
        True,
    )
    assert not deaths.card_leave_links(test_card("Mind Whip"))
    (payer,) = _site("Soul Tithe", "Sacrifice").record.decides
    assert (payer.who, payer.how, payer.aligned) == ("chosen_player", "unless", False)
    for name, (yours, theirs) in (("Soul Tithe", (0.0, 0.0)),):
        card = test_card(name)
        builds = {
            share: [
                (lk.verb, lk.whose, lk.certain, lk.unpriced)
                for lk in deaths.card_leave_links(card, share)
            ]
            for share in (None, "you", "another")
        }
        assert builds["you"] == builds["another"] == builds[None], name
        got = [
            impact.impact(card, impact.COMMANDER, side)[0]
            for side in ("yours", "theirs")
        ]
        assert got == pytest.approx([yours, theirs], abs=5e-4), name


#: The "unless" payers who control the object the ability names (the table
#: step's B1-3, item 3): on your side the payer of "unless its controller pays"
#: is you (CR 118.12a), your own option, no condition. (main's value, the
#: value worked by hand) on limited, Brawl and Commander.
#: Crystal Shard: "{3}, {T} or {U}, {T}: Return target creature to its
#: owner's hand unless its controller pays {1}." Counted once on main and
#: now (the ceiling holds on every board): main / 0.70: 0.2793 / 0.70 =
#: 0.3990; 0.3216 (before the hold's level; repinned after slice H) / 0.70 = 0.4594; 0.5284 / 0.70 = 0.7548.
#: Excise: "Exile target attacking creature unless its controller pays {X}."
#: A spell, one use: main / 0.70: 0.5235 / 0.70 = 0.7478; 0.5338 (before the hold's level; repinned after slice H) / 0.70 =
#: 0.7626; 0.5889 / 0.70 = 0.8413 (before the hold's level; repinned after slice H).
#: Fade Away: "For each creature, its controller sacrifices a permanent of
#: their choice unless they pay {1}." A spell, one use: main / 0.70:
#: 0.1129 / 0.70 = 0.1613; 0.0834 (before the hold's level; repinned after slice H) / 0.70 = 0.1192; 0.1093 / 0.70 = 0.1562;
#: and since item 4 the permanent is yours to pick, times 4 (1 / 0.25): 0.6453;
#: 0.4768; 0.6247 (before the hold's level; repinned after slice H).
#: Erratic Portal: "{1}, {T}: Return target creature to its owner's hand
#: unless its controller pays {1}." A {4} artifact. With no condition the
#: use repeats at the measured rate of a {1}-and-{T} ability (Board.use_grid's
#: {1} row at the mana left after paying, the cast turn's less the card's 4;
#: one use a turn, CR 107.5), each turn it is out ('other permanent|4'
#: arrival x reaching x stay), taking one of your creatures where you have
#: one: 0.5986 / 0.6361 / 0.9879 (before the hold's level; repinned after slice H) (``impact/table-b1-3/handwork.py``). On
#: main the condition's ceiling read min(once, 0.70 x that): 0.4190 / 0.4453 (before the hold's level; repinned after slice H)
#: on limited and Brawl (0.70 x), and once, 0.5838 (before the hold's level; repinned after slice H), on Commander (under
#: 0.70 x 0.9879 (before the hold's level; repinned after slice H) = 0.6915).
#: Carrionette: "{2}{B}{B}: Exile this card and target creature unless that
#: creature's controller pays {2}. Activate only if this card is in your
#: graveyard." One activation's two exiles share their uses U: the card's own
#: (the card leaving, at 1) and the creature's (at the payer's chance): main
#: U x (1 + 0.70), now U x (1 + 1), so main x 2 / 1.70: 0.7874 -> 0.9264;
#: 0.8138 (before the hold's level; repinned after slice H) -> 0.9574; 1.0921 -> 1.2848 (``impact/table-b1-3/
#: carrionette_split.txt``: each exile U = 0.4632 / 0.4787 / 0.6424). (before the hold's level; repinned after slice H)
UNLESS_MOVERS = {
    "Crystal Shard": (
        (0.2793, 0.2655, 0.4363),
        (0.3990, 0.3178, 0.6232),
    ),  # repinned: hold's level (slice H): main's reading scaled by the code's hand ratio; back-solved, no derivation
    "Excise": (
        (0.5235, 0.3903, 0.4306),
        (0.7478, 0.5179, 0.6151),
    ),  # repinned: hold's level (slice H): main's reading scaled by the code's hand ratio; back-solved, no derivation
    "Fade Away": (
        (0.1129, 0.0663, 0.0869),
        (0.6453, 0.3574, 0.4969),
    ),  # repinned: hold's level (slice H): main's reading scaled by the code's hand ratio; back-solved, no derivation
    "Erratic Portal": (
        (0.4190, 0.3445, 0.4517),
        (0.5986, 0.4224, 0.7643),
    ),  # repinned: hold's level (slice H): main's reading scaled by the code's hand ratio; back-solved, no derivation
    # its own half ("Exile Carrionette and ...") is from the graveyard: no leave. By hand:
    # one creature of yours, once, as the 2-mana card leaves play, the {2} yours to
    # refuse: the sum of ``impact.leave_turns(2, board, "creature")``. The first tuple is
    # half of main's (two equal links), read only as the lower side.
    "Carrionette": (
        (0.3937, 0.3422, 0.4592),
        (0.4632, 0.3755, 0.5403),
    ),
}


def test_an_unless_of_the_named_objects_controller_reads_on_the_share():
    """An "unless" whose payer controls the object the instruction acts on
    (the record's target_controller, aligned) is the share's player: on your
    side your own option (:data:`UNLESS_MOVERS`); on the opponents' side
    their decision, as written (Crystal Shard's theirs is main's 0.5342 (before the hold's level; repinned after slice H))."""
    from mtg_utils._analysis.links import impact

    boards = (impact.BOARDS["limited"], impact.BOARDS["brawl"], impact.COMMANDER)
    for name in (
        "Crystal Shard",
        "Excise",
        "Fade Away",
        "Erratic Portal",
        "Carrionette",
    ):
        main, hand = UNLESS_MOVERS[name]
        card = test_card(name)
        got = [impact.impact(card, b, "yours")[0] for b in boards]
        assert got == pytest.approx(hand, abs=2e-3), name
        for before, after in zip(main, hand, strict=True):
            assert after - before > 4e-3, name
    shard = impact.impact(test_card("Crystal Shard"), impact.COMMANDER, "theirs")[0]
    # a return to hand: the share away (.50); was 0.4133
    assert shard == pytest.approx(0.2064, abs=5e-4)


#: Item 4: a permanent "of their choice" you sacrifice (or return) is yours to
#: pick on your side, and the free choice reads the outcome best for what the
#: number counts, a creature (``GLOSSARY.md``, "Free choice"): the share a
#: victim gives up a creature at (``Board.victim_creature``, 0.25) is read as
#: 1, and the number on your side is item 3's times 4 (1 / 0.25). Commander:
#: (card, item 3's value, the value expected). The expected value is item 3's
#: value from the code times 4, not a hand value, except where the review of
#: B1-3 re-derived it from the board's inputs (``impact/review-table-b1-3/
#: mine/hand.txt``): Smokestack 2.3850 (your upkeeps after the cast times a
#: creature of yours there), Braids, Cabal Minion 1.6956 (itself a creature),
#: Doom Foretold 2.1871 (a nontoken creature there), Crack the Earth 0.6195
#: and Misguided Rage 0.6248 (cast by times a creature of yours there);
#: Possessed Portal's 5.6683 is tested apart. Each text says the player
#: who gives the permanent up can be you: "Each player sacrifices a permanent
#: of their choice." (Crack the Earth); "Target player sacrifices a permanent
#: of their choice." (Misguided Rage); "At the beginning of each player's
#: upkeep, that player sacrifices a permanent of their choice for each soot
#: counter" (Smokestack); "Target permanent's controller sacrifices it."
#: (Reweave: the target is yours to pick); "Whenever a source deals damage to
#: this creature, that source's controller sacrifices that many permanents of
#: their choice." (Phyrexian Obliterator); and the rest alike.


@pytest.mark.parametrize(
    ("name", "before", "hand"),
    [
        ("Balancing Act", 0.1522, 0.4452),  # repinned: hold's level (slice H)
        ("Blood Clock", 0.5962, 1.8452),  # repinned: hold's level (slice H)
        ("Braids, Cabal Minion", 0.4237, 1.2030),  # repinned: hold's level (slice H)
        # Release at its own six mana (CR 709.3a), as Reweave below, not at nine
        ("Catch // Release", 0.1366, 0.410),
        ("Crack the Earth", 0.1549, 0.5233),  # repinned: hold's level (slice H)
        ("Curse of the Cabal", 0.2323, 0.7599),  # repinned: hold's level (slice H)
        ("Doom Foretold", 0.5468, 1.6921),  # repinned: hold's level (slice H)
        ("Dystopia", 0.1121, 0.3702),  # repinned: hold's level (slice H)
        # "1—9 | Each player sacrifices a permanent of their choice" is the one
        # row of its d20 that reaches your side: your pick, 0.8264 a use, in
        # 9 of 20 rolls since either/or outcomes' S4 weighs the rows, 0.45 x
        # 0.8264 = 0.3719 (before the hold's level; repinned after slice H)
        ("Earth-Cult Elemental", 0.2066, 0.2344),  # repinned: hold's level (slice H)
        # its holder's controller may pay the mana cost: x .7 (p2-effects-2)
        ("Essence Leak", 0.1149, 0.3056),
        # Hit at its own three mana, as Misguided Rage below, not at both halves' eight
        ("Hit // Run", 0.1366, 0.4969),
        ("Misguided Rage", 0.1562, 0.4969),  # repinned: hold's level (slice H)
        # two events no file counts at the ladder's .1: .30 of them, .6 creatures
        ("Nature's Wrath", 0.0765, 0.1778),
        ("Nettlevine Blight", 0.1421, 0.4174),  # repinned: hold's level (slice H)
        ("Omen of Fire", 0.0815, 0.2207),  # repinned: hold's level (slice H)
        # dealt damage in the fights it is in: .1 of the round it comes, .205 of the
        # others, .31 of them
        ("Phyrexian Obliterator", 0.2208, 0.3093),
        ("Pox Plague", 0.1514, 0.4101),  # repinned: hold's level (slice H)
        ("Renounce the Guilds", 0.0394, 0.1242),  # repinned: hold's level (slice H)
        ("Reweave", 0.1440, 0.410),  # repinned: hold's level (slice H)
        ("Smokestack", 0.5962, 1.8452),  # repinned: hold's level (slice H)
        # counted: your own creatures entering, 1.91, a creature given up for four of
        # five, a land for the rest (the opponents' are theirs to pay for)
        ("Tainted Aether", 0.3866, 1.55),
        ("Umbilicus", 0.1057, 0.3270),  # repinned: hold's level (slice H)
        ("Undercity Plague", 0.1440, 0.410),  # repinned: hold's level (slice H)
        ("Words of Wind", 0.3064, 1.0119),  # repinned: hold's level (slice H)
        # "At the beginning of your upkeep, you may choose a card type. If you
        # do, each player sacrifices a permanent of their choice of that type.":
        # your pick 0.4074 a use, read once while the "if you do" on your free
        # choice of a type was a condition (the count-once ceiling); since G62's
        # slice (item 2) no condition, at each of your upkeeps it is out: 1.5508
        # (the number's own uses over its stay, 3.807 of them at 0.4074)
        ("World Queller", 0.1018, 1.0510),  # repinned: hold's level (slice H)
        # "choose up to one target nonland permanent. Its controller may sacrifice
        # it.": the target sacrifice (0.1095 on item 3) times 4, its blitz
        # sacrifice of itself (0.9013) unchanged: 0.9013 + 0.4381 = 1.3394 (before the hold's level; repinned after slice H)
        # (``impact/table-b1-3/probe_item4.txt``); since record fixes, part two,
        # fix 6 the target's controller's "may" is your own option on your share
        # (no condition, no count-once word), the sacrifice at its attack
        # trigger's uses, 0.7645: 0.9013 + 0.7645 = 1.6658 (before the hold's level; repinned after slice H)
        ("Star Athlete", 1.0108, 1.2664),  # repinned: hold's level (slice H)
    ],
)
def test_your_pick_of_a_permanent_is_a_creature(name, before, hand):
    from mtg_utils._analysis.links import impact

    got = impact.impact(test_card(name), impact.COMMANDER, "yours")[0]
    assert got == pytest.approx(hand, abs=2e-3)
    assert hand - before > 4e-3


@pytest.mark.retirement_canary
def test_an_unread_host_keeps_the_victims_share():
    """Strangling Grasp: "Enchant creature or planeswalker an opponent
    controls / At the beginning of your upkeep, enchanted permanent's
    controller sacrifices a nonland permanent of their choice, then that
    player loses 1 life." Phase's record gives the face no ``Enchant``
    keyword, so whose the enchanted permanent is cannot be read (CR 303.4:
    "What an Aura can be attached to is defined by its enchant keyword
    ability"), and the sacrifice reads either side. On your side the pick is
    not read as yours (``deaths.sacrificer_unread``): the victim's share
    stays on Commander (with the pick read as yours it would be
    0.6417, wrong by the text: the sacrificer is an opponent). Once phase
    types the enchant line this fails: then read the enchanted permanent's
    controller by its filter in the shared read of who sacrifices
    (``reads._sac_actor_scope``, beside the watched object's side), and
    delete ``deaths.sacrificer_unread``."""
    from mtg_utils._analysis.links import deaths, impact

    card = test_card("Vengeful Strangler // Strangling Grasp")
    grasp = next(t for t in trees_for(card) if t.name == "Strangling Grasp")
    assert grasp.card_enchant_filter is None, (
        "test_an_unread_host_keeps_the_victims_share: RETIRE-READY — phase "
        "types Strangling Grasp's enchant restriction"
    )
    links = [
        lk
        for lk in deaths.card_leave_links(card, "you")
        if lk.card == "Strangling Grasp" and lk.role == "effect"
    ]
    assert {lk.whose for lk in links} == {"either"}
    assert all(deaths.sacrificer_unread(card, lk) for lk in links)
    got = impact.impact(card, impact.COMMANDER, "yours")[0]
    # repinned: the Aura comes on the turns the Strangler dies, and stays as an Aura (row
    # R2E.died.o4), no longer the condition value
    assert got == pytest.approx(0.2913, abs=5e-4)
    # the shape is an Aura's alone: Phyrexian Obliterator's trigger watches
    # only the card and names its source's controller, a creature's
    obliterator = test_card("Phyrexian Obliterator")
    assert not any(
        deaths.sacrificer_unread(obliterator, lk)
        for lk in deaths.card_leave_links(obliterator, "you")
    )


def test_an_opponents_watched_source_makes_its_controller_sacrifice():
    """Michiko Konda, Truth Seeker: "Whenever a source an opponent controls
    deals damage to you, that player sacrifices a permanent of their choice."
    (its ruling: "One permanent is sacrificed each time an opponent's source
    deals damage to Michiko Konda's controller"). Phase writes "that player"
    as the controller of the parent object (``ParentTargetController``) in an
    ability that names no object of its own, so the parent is the source the
    trigger watches, which its filter gives to an opponent: the sacrifice is
    theirs alone (CR 701.21a: "A player can't sacrifice ... something that's
    a permanent they don't control"). Your side reads none of it (0.2208 on
    Commander before, the victim's share held), the opponents' side is
    unchanged, and the "any" side, the better of the two sides before
    (``impact.per_use``: one player sacrifices, whichever side), is the
    opponents' alone. A watched object whose filter names no controller stays
    every player's (Phyrexian Obliterator's "a source", Burning Sands's "a
    creature")."""
    from mtg_utils._analysis.links import deaths, impact

    card = test_card("Michiko Konda, Truth Seeker")
    for share in ("you", "another"):
        assert {lk.whose for lk in deaths.card_leave_links(card, share)} == {
            "theirs"
        }, share
    for board in (impact.COMMANDER, impact.BRAWL, impact.LIMITED):
        assert impact.impact(card, board, "yours")[0] == 0.0
        theirs = impact.impact(card, board, "theirs")[0]
        assert theirs > 0.0
        assert impact.impact(card, board, "any")[0] == theirs
    for name in ("Phyrexian Obliterator", "Burning Sands"):
        assert {lk.whose for lk in deaths.card_leave_links(test_card(name), "you")} == {
            "either"
        }, name


def test_each_opponent_returns_a_permanent_they_control():
    """Dispersal: "Each opponent returns a nonland permanent they control with
    the greatest mana value among permanents they control to its owner's hand,
    then discards a card." Phase's record carries the scope (the spell's
    ``player_scope: Opponent``) and writes "they control" as the scoped
    player's (``controller: ScopedPlayer``): each opponent's own permanent, so
    the return is theirs alone. Your side reads none of it (0.1433 on
    Commander before, the victim's share held), and the "any" side is the
    opponents' alone. Gilded Ambusher's "each opponent exiles a nonland,
    nontoken permanent they control" is the same shape. Zndrsplt's Judgment's
    "Each foe returns a creature they control" stays either side: "You make
    this choice for yourself as well as each other player" (its ruling)."""
    from mtg_utils._analysis.links import deaths, impact

    card = test_card("Discovery // Dispersal")
    assert {
        lk.whose for lk in deaths.card_leave_links(card) if lk.card == "Dispersal"
    } == {"theirs"}
    for board in (impact.COMMANDER, impact.BRAWL, impact.LIMITED):
        assert impact.impact(card, board, "yours")[0] == 0.0
        theirs = impact.impact(card, board, "theirs")[0]
        assert theirs > 0.0
        # a return to hand: theirs takes the share away (.54, .54, .56); the "any"
        # side counts it whole. Dispersal at its own five mana (CR 709.3a), not at both
        # halves' seven: cast .553 for .645 of the copies seen on Commander, .452 for
        # .455 on Brawl, .674 for .526 on limited (was .3362, .107, .1632), and the
        # creatures there on turn 5 for those on turn 7
        whole = {"commander": 0.3084, "brawl": 0.1163, "limited": 0.1866}[board.name]
        assert impact.impact(card, board, "any")[0] == pytest.approx(whole, abs=2e-3)
        assert 0.5 * whole < theirs < 0.6 * whole
    ambusher = {
        lk.whose
        for lk in deaths.card_leave_links(test_card("Gilded Ambusher"))
        if lk.verb == "ChangeZone"
    }
    assert ambusher == {"theirs"}, ambusher
    judgment = {
        lk.whose
        for lk in deaths.card_leave_links(test_card("Zndrsplt's Judgment"))
        if lk.verb == "Bounce"
    }
    assert judgment == {"either"}, judgment


def test_any_side_reads_another_players_share():
    """A wait on any creature dying builds its links on another player's
    share: with the rows the share replaced deleted, that build reads every
    fact as the record as written, on every testkit card. A link that takes
    one creature from whichever side keeps that reading (fix round 1, fix 2):
    Aether Barrier's "any" side is main's 0.1415 on Commander (its "that
    player sacrifices a permanent of their choice unless they pay {1}"
    another player's decision there, and their pick at the victim's
    share)."""
    from mtg_utils._analysis.links import deaths, impact
    from mtg_utils.testkit import snapshot_records

    assert impact.side_share("any") == "another"
    for rec in snapshot_records():
        card = test_card(rec["name"])
        assert deaths.card_leave_links(card, "another") == deaths.card_leave_links(
            card
        ), rec["name"]
    card = test_card("Aether Barrier")
    assert impact.impact(card, impact.COMMANDER, "any")[0] == pytest.approx(
        0.1168,
        abs=5e-4,  # repinned: hold's level (slice H)
    )


def test_any_side_adds_each_players_share():
    """The owner's ruling G59: "A page that watches ANY creature dying reads
    each player's share on its own, and adds them." Possessed Portal: "At
    the beginning of each end step, each player sacrifices a permanent of
    their choice unless they discard a card." Your share is your own option
    declined (CR 118.12a) and your pick a creature (G58): the "yours" number,
    5.6683 on Commander (four end steps a round over the 2.6712 turns it is
    out, capped at the creatures you ever have, 2.73 + 1.1 x 2.6712) and
    2.9855 on Brawl (two end steps a round, uncapped under 3.3676). Each
    opponent's share is their decision (0.70) and their pick (0.25), counted
    once: cast by 0.7846 of games x 3 opponents x 0.5887 with a creature x
    0.25 x 0.70 = 0.2425 on Commander; 0.6471 x 1 x 0.5003 x 0.25 x 0.70 =
    0.0567 on Brawl (``impact/table-b1-3-fix1/hand/hand_portal.txt``). The
    "any" side is their sum, 5.9108 (before the hold's level; repinned after slice H) and 3.0422 (0.6401 and 0.3277 before,
    the whole link another player's)."""
    from mtg_utils._analysis.links import impact

    card = test_card("Possessed Portal")
    for board, hand, before in (
        (impact.COMMANDER, 5.234, 0.6401),  # repinned: hold's level (slice H)
        (
            impact.BRAWL,
            1.961,
            0.3277,
        ),  # repinned: Brawl length 8.225 (slice L)  # repinned: hold's level (slice H)
    ):
        got = impact.impact(card, board, "any")[0]
        assert got == pytest.approx(hand, abs=2e-3)
        assert got - before > 1.0
    limited = impact.BOARDS["limited"]
    assert impact.impact(card, limited, "any")[0] == pytest.approx(
        impact.impact(card, limited, "yours")[0]
        + impact.impact(card, limited, "theirs")[0]
    )


#: G59 on a step trigger of every player's turn that takes from that player
#: (the "any" side, item 2, shape b), on limited / Brawl / Commander, the
#: value before and the value worked by hand (the test below). Each use is
#: the active player's (CR 102.1: "The active player is the player whose
#: turn it is."): your upkeeps give your
#: share, read as the "yours" number reads it, each opponent's theirs. Before,
#: the "any" side read one use on every player's upkeep, each the larger of
#: what your side and one opponent's would give up. Both links are counted
#: once on every side (today's reading): once = the share of seen copies cast
#: (``data/arrival.json``'s row summed) x what one use takes.
#: Woebringer Demon ({3}{B}{B}): "At the beginning of each player's upkeep,
#: that player sacrifices a creature of their choice. If the player can't,
#: sacrifice this creature." On your upkeep you control the Demon, so you
#: always have a creature to give up (your pick, G58): 1. The active opponent
#: has one at 1 - their_spread[0][0]. The card itself leaves once. Commander:
#: 0.8599 + 0.8599 x (1 - 0.4113) + 0.8599 = 2.2259 (before the hold's level; repinned after slice H); Brawl 0.7998 + 0.7998 x
#: (1 - 0.4997) + 0.7998 = 1.9998; limited 0.7303 x (2 + 1 - 0.2990) = 1.9726
#: (the code's cast share reads 0.7298 there: arrival.json's row is one turn
#: longer than limited's ``reaches``).
#: Pillar Tombs of Aku's "any" side: ``test_links_record_fixes_part_two``'s
#: :func:`test_a_decline_by_another_player_ends_the_stay` (the owner's ruling
#: G67).
@pytest.mark.parametrize(
    ("name", "before", "hand"),
    [
        (
            "Woebringer Demon",
            (
                1.4597,
                1.0234,
                1.1650,
            ),  # repinned: hold's level (slice H): 1.5997 x 1.2794 / 1.9998 and 1.7197 x 1.5080 / 2.2259; back-solved, no derivation
            (
                2.0098,
                1.2794,
                1.508,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_any_side_adds_the_active_players_share_on_each_turn(name, before, hand):
    """G59 on "that player" at a step of each player's turn: the "any" side
    is your share plus the opponents' (the table above)."""
    from mtg_utils._analysis.links import impact

    boards = (impact.BOARDS["limited"], impact.BRAWL, impact.COMMANDER)
    card = test_card(name)
    for board, was, value in zip(boards, before, hand, strict=True):
        got = impact.impact(card, board, "any")[0]
        assert got == pytest.approx(value, abs=2e-3), (name, board.name)
        assert got - was > 0.2, (name, board.name)


def test_any_side_reads_no_more_than_each_share_on_each_turn():
    """Call to the Grave: "At the beginning of each player's upkeep, that
    player sacrifices a non-Zombie creature of their choice." Before, the
    "any" side read each of the four upkeeps a round on Commander as the
    larger of one opponent's and your side's take, under one cap over both
    sides: 11.027, above your share and the opponents' added (10.020). Read
    by the active player's share, it is that sum: the relation the ruling
    states, on each board."""
    from mtg_utils._analysis.links import impact

    card = test_card("Call to the Grave")
    for board in (impact.BOARDS["limited"], impact.BRAWL, impact.COMMANDER):
        sides = [impact.impact(card, board, s)[0] for s in ("yours", "theirs")]
        assert impact.impact(card, board, "any")[0] == pytest.approx(sum(sides))
    assert impact.impact(card, impact.COMMANDER, "any")[0] < 11.0


@pytest.mark.parametrize(
    ("name", "theirs"),
    [
        (
            "Plague Fiend",
            (
                0.3378,
                0.3158,
                0.2865,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Voracious Cobra",
            (
                0.3190,
                0.2994,
                0.3093,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
        (
            "Ohran Viper",
            (
                0.5887,
                0.3271,
                0.6375,
            ),  # repinned: hold's level (slice H)  # from the code
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_combat_damaged_creature_is_another_players(name, theirs):
    """The creature a card deals combat damage to blocks it or is blocked by
    it (CR 509.1a: "The defending player chooses which creatures they
    control, if any, will block."; CR 510.1c, 510.1d), so another player
    controls it (``boosts.object_recipient``'s ``EventTarget``, as the
    creature in combat with the card is read): your side reads nothing, the
    opponents' side as before (limited / Brawl / Commander), and the "any"
    side the opponents'. Plague Fiend: "Whenever this creature deals combat
    damage to a creature, destroy that creature unless its controller pays
    {2}." (yours 0.4866 on Commander before); Voracious Cobra: "Whenever this
    creature deals combat damage to a creature, destroy that creature."
    (0.4357); Ohran Viper: "Whenever this creature deals combat damage to a
    creature, destroy that creature at end of combat." (0.9013). Toxin
    Sliver's "Whenever a Sliver deals combat damage to a creature" watches any
    player's Sliver, so its creature can be yours: either side."""
    from mtg_utils._analysis.links import impact

    boards = (impact.BOARDS["limited"], impact.BRAWL, impact.COMMANDER)
    card = test_card(name)
    for board, them in zip(boards, theirs, strict=True):
        assert impact.impact(card, board, "yours")[0] == 0.0, name
        assert impact.impact(card, board, "theirs")[0] == pytest.approx(them, abs=5e-4)
        assert impact.impact(card, board, "any")[0] == pytest.approx(them, abs=5e-4)
    sliver = test_card("Toxin Sliver")
    assert impact.impact(sliver, impact.COMMANDER, "yours")[0] > 0.5


def test_your_option_reads_the_share_as_resolved_does():
    """``terms.your_option`` on a share reads a decider exactly as
    ``terms.resolved`` reads it (one path: the review's F9), on every
    decider of every testkit card's records, on each share."""
    from mtg_utils.testkit import snapshot_records

    for rec in snapshot_records():
        for tree in trees_for(test_card(rec["name"])):
            for record in tm.terms(tree).values():
                for share in (None, "you", "another"):
                    on = tm.resolved(record, share).decides
                    assert [tm.your_option(d, share=share) for d in record.decides] == [
                        tm.your_option(d) for d in on
                    ], rec["name"]


def test_resolved_keeps_a_waits_payment_fields():
    """On the controller's share ``terms.resolved`` renames an aligned wait's
    decider and nothing else: its ``waits_on``, ``what`` and ``supply`` stay
    as the record settled them. Curse of Chaos: "that attacking player may
    discard a card. If the player does, they draw a card." The discard is a
    cost paid as the ability resolves (CR 118.12), written as a payment of
    spare cards (the coordinator's ruling G82 of 2026-12-06: "A discard or
    life a player who may be the controller gives up is priced on the
    controller's share as their own"): on the controller's share no condition,
    the draw capped by the cards they can spare; on another player's share
    that player's choice, the condition value."""
    draw = _site("Curse of Chaos", "Draw")
    written = draw.record.after
    assert written is not None
    mine = tm.resolved(draw.record, "you").after
    assert mine is not None
    assert (written.decider, mine.decider) == ("each_player", "you")
    fields = ("on", "relation", "waits_on", "what", "supply", "aligned")
    assert [getattr(mine, f) for f in fields] == [getattr(written, f) for f in fields]
    assert (mine.waits_on, mine.what, mine.supply) == (
        "action",
        ("discard",),
        ("measured",),
    )
    assert not tm.after_is_condition(draw, share="you")
    assert tm.supplies_given(tm._at(draw, "you")) == (("discard", 1),)
    assert tm.after_is_condition(draw, share="another")
    assert tm.supplies_given(tm._at(draw, "another")) == ()
