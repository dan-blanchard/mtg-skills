"""The legacy departures of card draw, mana, removal and the token links
(``links.legacy``, terms slices 2 to 5).

The card-draw and mana links read their condition, option, decider and
resolving-cost facts off the terms record; every place a family's reading
departs from the record is one named row of its table (``legacy.DRAW``,
``legacy.MANA``), but for the departures the legacy docstring names as kept
outside it (a search's branch from its deciding put, an activation cost's
``sacrifices``; the mana links' facts the record does not hold). These tests
pin each table's shape and, for each row, a real card whose link the row alone
turns (the row removed, the fact is the record's). The pool-wide proofs
(every fact byte-identical to the reading before each slice, the table
exhaustive against the literal views, the pair scan) are saved scripts:
``impact/terms-2-fix1/shadow.py``, ``impact/terms-2-fix2/pairscan.py``,
``impact/terms-3/shadow.py`` and ``impact/terms-3/pairscan.py``.
"""

from __future__ import annotations

import dataclasses
import re
import typing

import pytest

from mtg_utils._analysis.links import (
    bodies,
    deaths,
    draw_impact,
    draws,
    legacy,
    mana,
    mana_impact,
    supplies,
)
from mtg_utils._analysis.links import terms as tm
from mtg_utils._card_ir.crosswalk.reads import iter_cost_leaves, tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import snapshot_records, test_card


def _links(name: str, table: tuple[legacy.Departure, ...]) -> list[draws.DrawLink]:
    """Every card-draw link of a card, built with ``table`` as the legacy
    table (the memo on the tree is the record's only, never the links'). A
    plain helper, not a fixture: the snapshot's scan finds the names it is
    called with."""
    saved = legacy.DRAW
    legacy.DRAW = table
    try:
        return [
            link
            for tree in trees_for(test_card(name))
            for link in draws._tree_links(tree)
        ]
    finally:
        legacy.DRAW = saved


def test_the_table_is_well_formed():
    """Each row names its flag, the facts it turns (a derived fact, or the
    count-once words), a reason and the cards it changes, and does one thing:
    rewrites what the derivation reads, sets a value, or adds a word."""
    facts = {*legacy.DERIVED, "branch", "unpriced"}
    for dep in legacy.DRAW:
        assert re.fullmatch(r"L\d+[a-z]?", dep.flag)
        assert dep.facts
        assert set(dep.facts) <= facts
        assert dep.reason
        assert dep.cards > 0
        does = (
            dep.reads is not None,
            dep.sets is not legacy.UNSET,
            dep.words is not None,
        )
        assert sum(does) == 1
        assert isinstance(dep.blocked_by, str)
        assert dep.flag not in dep.delete_with
    flags = [dep.flag for dep in legacy.DRAW]
    assert len(set(flags)) == len(flags)
    assert {f for dep in legacy.DRAW for f in dep.delete_with} <= set(flags)


def test_the_rows_a_gap_blocks():
    """Ten rows cannot be deleted without a wrong answer by the card's text
    until a gap in the record, the link's key, a fact outside the record or a
    number's reading is fixed (each names it); the rest can be deleted once
    they are ruled on. The table step's C3 split L25 by whose the gain is: the
    part on the controller's share went (Shakedown Heavy's "defending player
    may have you draw a card"), and L25d, a gain that is the deciding
    player's own (Harbor Guardian, Sibilant Spirit: "Whenever this creature
    attacks, defending player may draw a card.": their draw, counted on
    another player's share, their own "may" there), went with record fixes,
    part five, fix 2: the record's view reads it so (``terms.resolved``'s
    ``gains``)."""
    assert {dep.flag for dep in legacy.DRAW if dep.blocked_by} == {
        "L2a",
        "L2b",
        "L2c",
        "L2d",
        "L2e",
        "L2g",
        "L2j",
        "L19b",
        "L65",
        "L33b",
    }
    for name in ("Harbor Guardian", "Sibilant Spirit"):
        (draw,) = [link for link in _links(name, legacy.DRAW) if link.verb == "Draw"]
        assert (draw.whose, draw.optional, draw.opponent_decides) == (
            "theirs",
            True,
            False,
        )


def test_an_empty_table_reads_the_record_alone():
    """With no row, each fact is the record's view on the link's share
    (Curse of Chaos's draw: "that attacking player may discard a card. If the
    player does, they draw a card" waits on an option the record gives each
    player; the draw is that player's own (``whose`` each), counted on the
    controller's share, where the option is the controller's: its discard a
    cost priced from spare cards (G82), so no condition and no other
    player's decision; as written, another player's decision and no own
    condition)."""
    (link,) = [link for link in _links("Curse of Chaos", ()) if link.verb == "Draw"]
    tree = trees_for(test_card("Curse of Chaos"))[0]
    key = tm.TermsKey(tree.name, "trigger", 0, ("execute", "sub_ability", "effect"))
    found = tm._site(tree, tm.terms(tree), key)
    assert link.whose == "each"
    assert link.conditional is tm.conditional(found, share="you") is False
    assert link.own_condition is tm.own_condition(found, share="you") is False
    assert link.spends == tm.supplies_given(tm._at(found, "you")) == (("discard", 1),)
    assert link.opponent_decides is tm.decided(found, share="you") is False
    assert (tm.own_condition(found), tm.decided(found)) == (False, True)


@pytest.mark.parametrize(
    ("flag", "name", "verb", "field", "with_row", "without"),
    [
        # (flag, card, the link's verb, the field, its value with the table, its
        # value with that row alone removed). Each card's text is its oracle text
        # (``scryfall-lookup``); each value the fact card draw read before slice 2
        # (with) and the record's view (without).
        # "You may put that card onto the battlefield if it's a permanent card
        # with mana value 3 or less. Otherwise, put that card into your hand.":
        # the recovery stage's mark on the arm after a parked "Otherwise"
        # (blocked: the record holds no outcome for it)
        ("L33b", "Matter Reshaper", "ChangeZone", "conditional", False, True),
        # "Whenever a player attacks with three or more creatures, you draw a
        # card.": the attackers counted read as an intervening "if"
        ("L48", "Aurelia, the Law Above", "Draw", "conditional", True, False),
        # "Whenever this creature deals combat damage to a player, if there are
        # cards exiled with it, you may play one of them without paying its mana
        # cost.": a hideaway whose play the record does not link (Smuggler's
        # Buggy's linked play reads its trigger's event since record fixes,
        # part six, fix 3)
        ("L19b", "Evercoat Ursine", "HideawayConceal", "conditional", True, False),
    ],
)
def test_each_row_turns_a_real_card(flag, name, verb, field, with_row, without):
    """The row alone turns the fact: with the table it is card draw's reading
    before slice 2, with the row removed the record's."""
    rest = tuple(dep for dep in legacy.DRAW if dep.flag != flag)
    full = [
        getattr(link, field) for link in _links(name, legacy.DRAW) if link.verb == verb
    ]
    alone = [getattr(link, field) for link in _links(name, rest) if link.verb == verb]
    assert with_row in full
    assert full != alone
    assert without in alone


def _atoms(links: list[draws.DrawLink], words: set[str]) -> list[dict]:
    """Each link's facts, one per field, and one per count-once word: the
    words of ``unpriced`` are each added by their own reader of their own fact
    (``draws._tree_links``, ``draws._number_words``), so each word's presence
    is a fact apart."""
    out = []
    for link in links:
        facts = {
            f.name: getattr(link, f.name)
            for f in dataclasses.fields(link)
            if f.name != "unpriced"
        }
        facts |= {f"unpriced: {w}": w in link.unpriced for w in words}
        out.append(facts)
    return out


def _neither(name: str, deleted: frozenset[str]) -> list[tuple[str, str]]:
    """The facts of a card's card-draw links that, with the rows ``deleted``,
    are neither card draw's reading (the whole table) nor the record's (an
    empty table): (verb, fact)."""
    full = _links(name, legacy.DRAW)
    empty = _links(name, ())
    gone = _links(name, tuple(d for d in legacy.DRAW if d.flag not in deleted))
    assert len(full) == len(empty) == len(gone)
    words = {w for links in (full, empty, gone) for k in links for w in k.unpriced}
    return [
        (link.verb, fact)
        for link, a, b, c in zip(
            full,
            _atoms(full, words),
            _atoms(empty, words),
            _atoms(gone, words),
            strict=True,
        )
        for fact in a
        if c[fact] not in (a[fact], b[fact])
    ]


def test_the_rows_each_row_is_deleted_with():
    """No row must be deleted with or after another. L10 and L10c, deleted with
    L2 while L2 read the finished link's ``optional``, are deleted alone since
    the table step's C13 narrowed L2: its rows read the option as the table
    read it before (``legacy.tabled_option``); C13 deleted L10 and L45, which
    undid L10 on Trail of Crumbs. L48,
    deleted with L27 until the table step's C12 deleted L27's station tiers,
    is deleted alone. (L20 undid L43 until the table step's B1-3 read Gix,
    Yawgmoth Praetor's and Unifying Theory's each-player payment on the
    controller's share; L20b, which undid L25, went with it in the table
    step's C3.)"""
    assert {dep.flag: dep.delete_with for dep in legacy.DRAW if dep.delete_with} == {}
    assert legacy.deleted_with("L2a") == {"L2a"}


def test_a_row_deleted_alone_gives_either_reading():
    """ "Whenever you sacrifice a Food, you may pay {1}. If you do, look at the
    top two cards of your library. You may reveal a permanent card from among
    them and put it into your hand." (Trail of Crumbs): L45 put back the
    option L10 dropped; since the table step's C13 deleted both, deleting any
    row of the table alone gives each fact either card draw's reading or the
    record's."""
    for dep in legacy.DRAW:
        assert _neither("Trail of Crumbs", legacy.deleted_with(dep.flag)) == [], (
            dep.flag
        )


def test_l9_an_if_you_win_is_an_outcome_of_the_record():
    """ "Flip a coin until you lose a flip or choose to stop flipping. … If you
    win three or more flips, draw nine cards and untap all lands you control."
    (Fiery Gambit): the draw is not certain. The record holds it as an outcome
    of the flips ("won"); card draw read the flips as a condition of chance in
    its place (L9)."""
    rest = tuple(dep for dep in legacy.DRAW if dep.flag != "L9")
    (full,) = [k for k in _links("Fiery Gambit", legacy.DRAW) if k.verb == "Draw"]
    (alone,) = [k for k in _links("Fiery Gambit", rest) if k.verb == "Draw"]
    assert full.conditional is True
    assert [b.kind for b in full.branch] == []
    assert alone.conditional is False
    assert [b.kind for b in alone.branch] == ["won"]


def test_the_may_of_a_named_objects_controller_reads_on_the_share():
    """ "Counter target spell. Its controller may draw up to two cards at the
    beginning of the next turn's upkeep. You draw a card at the beginning of
    the next turn's upkeep." (Arcane Denial): the countered spell's controller,
    who may be the controller of Arcane Denial (the record's
    target_controller, a decider who may be the controller). Since the table
    step's B1-3 no row reads that "may" (DRAW L25c went): the draw is read on
    the share of the player who gains, the countered spell's controller
    (``whose`` controller_of, counted for no one: another player's share),
    where it is another player's decision and no option of the controller's;
    the controller's own draw is neither."""
    assert "target_controller" in legacy.MAY_BE_YOU
    assert "any_player" not in legacy.MAY_BE_YOU
    assert "L25c" not in {dep.flag for dep in legacy.DRAW}
    draws_ = [
        link for link in _links("Arcane Denial", legacy.DRAW) if link.verb == "Draw"
    ]
    assert [link.whose for link in draws_] == ["controller_of", "yours"]
    assert [link.optional for link in draws_] == [False, False]
    assert [link.opponent_decides for link in draws_] == [True, False]


def test_l34_a_cast_from_a_graveyard_is_cast_elsewhere_alone():
    """ "Search your library for a card and put that card into your hand. If
    this spell was cast from a graveyard, instead search your library for two
    cards and put those cards into your hand." (Increasing Ambition): the
    condition the counted cast (from the hand) never meets makes the second
    search ``cast_elsewhere``, and no open condition too, since the table step
    deleted L34 (A3): neither search is conditional or the controller's own
    condition, with the table or without it."""
    assert "L34" not in {dep.flag for dep in legacy.DRAW}
    for table in (legacy.DRAW, ()):
        links = [
            link
            for link in _links("Increasing Ambition", table)
            if link.verb == "SearchLibrary"
        ]
        assert [link.cast_elsewhere for link in links] == [False, True]
        assert [link.conditional for link in links] == [False, False]
        assert [link.own_condition for link in links] == [False, False]


def test_l2_an_optional_trigger_is_no_count_once_reason():
    """Lunar Mystic's optional cast trigger ("you may pay {1}. If you do, draw a
    card": a mana payment on a trigger, no cost the board prices) carried plan
    E35's R6 word by L2; since the table step's C13 narrowed L2 to nine
    families (L2a to L2i), its draw carries none, and keeps "a condition"
    (``test_links_optional_trigger``)."""
    assert "L2" not in {dep.flag for dep in legacy.DRAW}
    (full,) = [k for k in _links("Lunar Mystic", legacy.DRAW) if k.verb == "Draw"]
    assert legacy.R6 not in full.unpriced
    assert "a condition" in full.unpriced


# ── slice 3: mana ──────────────────────────────────────────────────────────────


def _mana_links(name: str, table: tuple[legacy.Departure, ...]) -> list[mana.ManaLink]:
    """Every mana link of a card, built with ``table`` as the mana legacy
    table (``mana._held_links``: the memo on the tree is the record's only).
    A plain helper, not a fixture: the snapshot's scan finds the names it is
    called with."""
    saved = legacy.MANA
    legacy.MANA = table
    try:
        return [
            link
            for tree in trees_for(test_card(name))
            for link in mana._held_links(tree)
        ]
    finally:
        legacy.MANA = saved


def test_the_mana_table_is_well_formed():
    """Each mana row names its flag, the derived facts it turns, a reason
    and the cards it changes, and either rewrites what the derivation reads
    or sets a value; the rows it is deleted with are rows of its table."""
    for dep in legacy.MANA:
        assert re.fullmatch(r"L\d+[a-z]?", dep.flag)
        assert dep.facts
        assert set(dep.facts) <= set(legacy.MANA_DERIVED)
        assert dep.reason
        assert dep.cards > 0
        assert (dep.reads is not None) + (dep.sets is not legacy.UNSET) == 1
        assert dep.words is None
        if isinstance(dep.sets, dict):
            assert set(dep.sets) == set(dep.facts)
        assert dep.flag not in dep.delete_with
    flags = [dep.flag for dep in legacy.MANA]
    assert len(set(flags)) == len(flags)
    assert {f for dep in legacy.MANA for f in dep.delete_with} <= set(flags)


def test_the_mana_rows_a_gap_blocks():
    """One mana row cannot be deleted without a wrong answer by the card's
    text until a gap is fixed: a granting condition the number cannot weigh
    yet (L27b: an upgrade beside a plain form; L27c went with record fixes,
    part four, fix 8). L7 went with record fixes, part five, fix 5 (the
    record carries a wait to an instruction acting on what a waiting one
    chose); L7b with its fix 8: the mana number reads another player's
    decision (``opponent_pays``) at the one condition value, so the
    opponents' option needs no condition of its own; L7h with record fixes,
    part four, fix 5. (L7c, a fact kept outside the record that read the
    same text, ``delay``, went with record fixes, part three, fix 4; L7f with
    its fix 6. L5, a coin flip read as a condition, went with either/or
    outcomes' S7; L10 by the owner's ruling G69.)"""
    assert {dep.flag for dep in legacy.MANA if dep.blocked_by} == {"L27b"}
    # "target opponent may have you create two Lander tokens"; "For each
    # opponent who does, you create a Treasure token.": the record holds the
    # opponents' decision (opponent_pays) and no condition
    for name, verb in (
        ("Terrapact Intimidator", "Lander"),
        ("Tempting Contract", "Treasure"),
    ):
        yours = [
            link
            for link in _mana_links(name, legacy.MANA)
            if link.verb == verb and link.whose == "yours"
        ]
        assert yours
        assert all(link.opponent_pays and not link.conditional for link in yours)


def test_an_empty_mana_table_reads_the_record_alone():
    """With no row, each mana fact is the record's view. Springbloom Druid:
    "When this creature enters, you may sacrifice a land. If you do, search
    your library for up to two basic land cards, put them onto the
    battlefield tapped, then shuffle." The search waits on an option of the
    controller's that gives up a land: a cost priced by the lands past
    those kept (ADR-0070's amendment "costs, part two"), no condition, yet
    one its controller may decline (``terms.may_decline``, which the mana
    links read as ``optional``); no one else decides it; no creature is given
    up for it."""
    (link,) = _mana_links("Springbloom Druid", ())
    tree = trees_for(test_card("Springbloom Druid"))[0]
    key = tm.TermsKey(tree.name, "trigger", 0, ("execute", "sub_ability", "effect"))
    found = tm._site(tree, tm.terms(tree), key)
    assert link.verb == "SearchLibrary"
    assert link.conditional is tm.conditional(found) is False
    assert link.own_condition is tm.own_condition(found) is False
    assert link.optional is tm.may_decline(found) is True
    assert link.opponent_pays is tm.decided(found) is False
    assert link.sacrifices == tm.creatures_given(found) == 0


@pytest.mark.parametrize(
    ("flag", "name", "verb", "field", "with_row", "without"),
    [
        # (flag, card, the link's verb, the field, its value with the table, its
        # value with that row alone removed). Each card's text is its oracle text
        # (``scryfall-lookup``); each value the fact the mana links read before
        # slice 3 (with) and the record's view (without).
        # "Whenever you tap a land for mana while you're the monarch, add an
        # additional one mana of any color.": the event read as an "if"
        ("L48", "Regal Behemoth", "Mana", "conditional", True, False),
        # "As long as this creature is modified, it has "{T}: Add {G}{G}.""
        # (blocked: a condition on the granting card's own state)
        ("L27b", "Orochi Merge-Keeper", "Mana", "conditional", False, True),
    ],
)
def test_each_mana_row_turns_a_real_card(flag, name, verb, field, with_row, without):
    """The row alone turns the fact: with the table it is the mana links'
    reading before slice 3, with the row removed the record's."""
    rest = tuple(dep for dep in legacy.MANA if dep.flag != flag)
    full = [
        getattr(link, field)
        for link in _mana_links(name, legacy.MANA)
        if link.verb == verb
    ]
    alone = [
        getattr(link, field) for link in _mana_links(name, rest) if link.verb == verb
    ]
    assert with_row in full
    assert full != alone
    assert without in alone


def test_every_mana_row_has_a_real_card():
    """The parametrized cases above cover every mana row."""
    cases = {
        mark.args[1][i][0]
        for mark in test_each_mana_row_turns_a_real_card.pytestmark
        if mark.name == "parametrize"
        for i in range(len(mark.args[1]))
    }
    assert cases == {dep.flag for dep in legacy.MANA}


def _mana_neither(name: str, deleted: frozenset[str]) -> list[tuple[str, str]]:
    """The facts of a card's mana links that, with the rows ``deleted``, are
    neither the mana links' reading (the whole table) nor the record's (an
    empty table): (verb, fact)."""
    full = _mana_links(name, legacy.MANA)
    empty = _mana_links(name, ())
    gone = _mana_links(name, tuple(d for d in legacy.MANA if d.flag not in deleted))
    assert len(full) == len(empty) == len(gone)
    words = {w for links in (full, empty, gone) for k in links for w in k.unpriced}
    return [
        (link.verb, fact)
        for link, a, b, c in zip(
            full,
            _atoms(full, words),
            _atoms(empty, words),
            _atoms(gone, words),
            strict=True,
        )
        for fact in a
        if c[fact] not in (a[fact], b[fact])
    ]


def test_the_mana_rows_each_row_is_deleted_with():
    """No mana row must be deleted with another (L7h, which L7b's condition
    was read with, went with record fixes, part four, fix 5, L7b with record
    fixes, part five, fix 8; L56 went with
    L27 in the table step's C12, L45's L10 with record fixes, part two, fix
    round 1, and L45 itself with the table step's C13)."""
    assert {dep.flag: dep.delete_with for dep in legacy.MANA if dep.delete_with} == {}
    assert "L45" not in {dep.flag for dep in legacy.MANA}
    # "For each opponent who does, you create a Treasure token.": no row
    # deleted alone gives a fact neither reading holds
    for dep in legacy.MANA:
        assert _mana_neither("Tempting Contract", frozenset({dep.flag})) == [], dep.flag


def test_the_tables_turn_only_their_own_family():
    """A card-draw row turns no mana link and a mana row no card-draw link
    (each family reads its own table), so no pair of rows across the two
    tables gives a fact neither reading holds. "2+ | {1}, {T}, Sacrifice a
    land: Draw two cards. You may play an additional land this turn."
    (Hearthhull, the Worldseed) has links of both."""
    saved = legacy.DRAW
    legacy.DRAW = ()
    try:
        without_draw = _mana_links("Hearthhull, the Worldseed", legacy.MANA)
    finally:
        legacy.DRAW = saved
    assert without_draw == _mana_links("Hearthhull, the Worldseed", legacy.MANA)
    assert _links("Hearthhull, the Worldseed", legacy.DRAW)
    saved_mana = legacy.MANA
    legacy.MANA = ()
    try:
        without_mana = _links("Hearthhull, the Worldseed", legacy.DRAW)
    finally:
        legacy.MANA = saved_mana
    assert without_mana == _links("Hearthhull, the Worldseed", legacy.DRAW)


def test_a_land_given_up_is_lands_lost_and_no_derived_fact():
    """The record holds Springbloom Druid's sacrificed land ("you may
    sacrifice a land. If you do, search …") as a payment given up as the
    trigger resolves; the mana link holds the same land as ``lands_lost``,
    which owns it (the mana number subtracts it). No fact the record derives
    for the link reads a land payment: it gives up no creature and spends no
    supply."""
    (link,) = _mana_links("Springbloom Druid", legacy.MANA)
    tree = trees_for(test_card("Springbloom Druid"))[0]
    tt = tm.terms(tree)
    sacrifice = tm.TermsKey(tree.name, "trigger", 0, ("execute", "effect"))
    assert tt.payments[sacrifice].what == "land"
    assert tt.payments[sacrifice].when == "resolution"
    assert link.lands_lost == 1.0
    assert link.sacrifices == 0
    assert link.spends == ()


# ── slice 4: removal (the leave and death links) ───────────────────────────────


def _leave_links(
    name: str, table: tuple[legacy.Departure, ...], share: tm.Share | None = None
) -> list:
    """Every leave link of a card, built with ``table`` as ``legacy.DEATH``
    (on ``share``, the record as written with none)."""
    saved = legacy.DEATH
    legacy.DEATH = table
    try:
        return [
            link
            for tree in trees_for(test_card(name))
            for link in deaths.death_links(tree, leaves=True, share=share)
        ]
    finally:
        legacy.DEATH = saved


def test_the_removal_table_is_well_formed():
    """Each removal row names its flag, the derived facts it turns, a reason
    and the cards it changes, and either rewrites what the derivation reads
    or sets a value; the rows it is deleted with are rows of its table. Each
    use row (``legacy.USES``) names the families it turns."""
    for dep in legacy.DEATH:
        assert re.fullmatch(r"L\d+[a-z]?", dep.flag)
        assert dep.facts
        assert set(dep.facts) <= set(legacy.DEATH_DERIVED)
        assert dep.reason
        assert dep.cards > 0
        assert (dep.reads is not None) + (dep.sets is not legacy.UNSET) == 1
        assert dep.words is None
        if isinstance(dep.sets, dict):
            assert set(dep.sets) <= set(dep.facts)
        assert dep.flag not in dep.delete_with
        assert not dep.families
    flags = [dep.flag for dep in legacy.DEATH]
    assert len(set(flags)) == len(flags)
    assert {f for dep in legacy.DEATH for f in dep.delete_with} <= set(flags)
    for dep in legacy.USES:
        assert set(dep.facts) <= set(legacy.USE_DERIVED)
        assert dep.cards > 0
        assert dep.families
        assert set(dep.families) <= {"removal", "card draw", "mana"}
        assert (dep.reads is not None) + (dep.words is not None) == 1


def test_the_removal_rows_a_gap_blocks():
    """Six removal rows cannot be deleted without a wrong answer by the
    card's text until a gap is fixed: in the link (L17c: no narrowing for the
    kinds of permanent a sacrifice names; L13 went with record fixes, part
    three, fix 5, L16b with its fix 8), in the number (L5: no number reads an "if you win" whose
    chance nobody knows, a clash's), in the
    record (L5b: no outcome for a coin flip's outcome the text gives; L8f,
    the "instead" typed on one object where the event it replaces is a sweep,
    went with record fixes, part six, fix 6: ``misparsed_shapes`` writes the
    mass verb; L28c: a static reduction's condition the record
    cannot place, so cannot tell from L32b's or L32c's; L16e: an "if you do" of the
    controller's own read as a condition where the rulings price a cost by its
    supply; L64: a delayed trigger's body read with no wait of the clause that
    creates it where no ruling or no record read settles that wait). (L32c,
    a static's condition on whose turn it is, went with record fixes, part
    five, G96: the record settles it.) (L27c,
    a granting condition on the target or the event, went with record fixes,
    part four, fix 8: the record settles the controller's own pick and what
    the counted event always is.) (A fact kept
    outside the record that read the same text, so that deleting the row read
    it twice, went with record fixes, part three: L8 and L8b with fixes 1
    and 2, the record marking "If X is N or more" as ``x_needed``'s and a
    check of the target on its own clause as ``narrowed``'s; L32b with G91,
    a static's check of its creature as ``narrowed``'s; L8c with record fixes,
    part four, fix 2, an "instead" that changes only how much its one typed
    instruction does as ``amount``'s; ``terms.carried``.)
    The use
    row L60
    likewise (the record holds no payment for a cost leaf phase could not
    parse)."""
    assert {dep.flag for dep in legacy.DEATH if dep.blocked_by} == {
        "L5",
        "L5b",
        "L16e",
        "L17c",
        "L28c",
        "L64",
    }
    blocked = {dep.flag: dep.blocked_by for dep in legacy.DEATH}
    # each names the fact outside the record that reads the same text
    assert {dep.flag for dep in legacy.USES if dep.blocked_by} == {"L60", "L60b"}
    # L5's gap: "Whenever this creature becomes blocked, clash with an
    # opponent. If you win, this creature deals 4 damage to each creature
    # blocking it." With L5 deleted the damage reads as certain; a typed coin
    # flip ("{T}: Flip a coin. If you win the flip, destroy all nonland
    # permanents.") is no condition with the row or without it since
    # either/or outcomes' S7, the number weighing it at its half.
    rest = tuple(dep for dep in legacy.DEATH if dep.flag != "L5")
    (blocking,) = _leave_links("Fire Juggler", rest)
    assert not blocking.conditional
    assert "Fire Juggler" in next(d for d in legacy.DEATH if d.flag == "L5").blocked_by
    sweeps = _leave_links("Boompile", legacy.DEATH)
    (sweep,) = [k for k in sweeps if k.verb == "DestroyAll"]
    assert not sweep.conditional
    # L17c's gap (the table step's C2): "At the beginning of your upkeep, you
    # may sacrifice an artifact, enchantment, or token. If you don't, tap this
    # creature." With L17c deleted the sacrifice is certain (the controller's
    # own "you may", no condition), but the link names no narrowing for the
    # three kinds it may take, so the removal number on your side would take a
    # creature of yours at every upkeep, the card itself (a nontoken Horror)
    # counted among them
    rest = tuple(dep for dep in legacy.DEATH if dep.flag != "L17c")
    (sacrifice,) = [
        k
        for k in _leave_links("Devouring Sugarmaw // Have for Dinner", rest)
        if k.verb == "Sacrifice"
    ]
    assert sacrifice.certain
    assert sacrifice.creature
    assert sacrifice.narrowed == ()
    assert {"Artifact", "Enchantment"} <= set(sacrifice.types)
    assert "Devouring Sugarmaw" in blocked["L17c"]


def test_an_empty_removal_table_reads_the_record_alone():
    """With no row, each removal fact is the record's view. Back for More:
    "Return target creature card from your graveyard to the battlefield.
    When you do, it fights up to one target creature you don't control." The
    fight waits on the return (a "when you do" after a mandatory instruction),
    which the record reads as no condition since the table step's C5
    (``terms.reflexive_on_mandatory``), and no one else's decision; a fight is
    no certain route (``deaths.ROUTES``), so the link is uncertain whoever
    decides."""
    (link,) = [k for k in _leave_links("Back for More", ()) if k.verb == "Fight"]
    tree = trees_for(test_card("Back for More"))[0]
    key = tm.TermsKey(tree.name, "ability", 0, ("sub_ability", "effect"))
    found = tm._site(tree, tm.terms(tree), key)
    assert link.conditional is tm.conditional(found) is False
    assert tm.decided(found) is False
    assert deaths.ROUTES["fight"][1] is False
    assert link.certain is False
    assert link.sacrifices == tm.creatures_given(found) == 0
    assert link.branch == legacy.branches(found) == ()


@pytest.mark.parametrize(
    ("flag", "name", "verb", "field", "with_row", "without"),
    [
        # (flag, card, the link's verb, the field, its value with the table, its
        # value with that row alone removed). Each card's text is its oracle text
        # (``scryfall-lookup``); each value the fact removal read before slice 4
        # (with) and the record's view (without).
        # "Whenever this creature becomes blocked, clash with an opponent. If
        # you win, this creature deals 4 damage to each creature blocking
        # it.": the clash's "if you win" read as a condition
        ("L5", "Fire Juggler", "DamageAll", "conditional", True, False),
        # "{4}, {T}: Flip a coin. If you win the flip, destroy target creature
        # an opponent controls. If you lose the flip, destroy target creature
        # you control unless you pay {3} and repeat this process.": a flip
        # whose loss the record holds no instruction for (the walk skips it as
        # the card's own drawback), read as a condition (blocked)
        ("L5b", "Crooked Scales", "Destroy", "conditional", True, False),
        # "When you control no Swamps, sacrifice this creature.": the state the
        # trigger watches read as an intervening "if"
        ("L48", "Barbarian Outcast", "Sacrifice", "conditional", True, False),
        # "When this creature dies, you may pay {1}{U}. If you do, for each
        # creature that dealt damage to this creature this turn, destroy that
        # creature unless its controller pays 2 life.": mana paid as the
        # trigger resolves (blocked; Ib Halfheart, Goblin Tactician's
        # mandatory sacrifice of its trigger's own Goblin left the row with
        # record fixes, part seven, fix 3)
        (
            "L16e",
            "Giant Albatross",
            "Unimplemented",
            "conditional",
            False,
            True,
        ),
        # "Equipped creature has '{1}, {T}, Sacrifice Ninja's Kunai: …'"
        ("L16c", "Ninja's Kunai", "Unimplemented", "conditional", True, False),
        # "Enchanted creature gets +3/+0 as long as it's attacking. Otherwise, it
        # gets -2/-1.": the static's own condition, which the record cannot place
        # and carries since record fixes part two's fix 4, read as no condition
        # (ruled so by the owner, G68; blocked: the record carries a condition)
        ("L28c", "Tahngarth's Rage", "AddToughness", "conditional", False, True),
        # "At the beginning of your upkeep, you may sacrifice an artifact,
        # enchantment, or token. If you don't, tap this creature.": the
        # controller's own option, of permanents a creature token can be among
        # (Yawgmoth Demon's "an artifact" left the row with record fixes, part
        # five, fix 7)
        (
            "L17c",
            "Devouring Sugarmaw // Have for Dinner",
            "Sacrifice",
            "certain",
            False,
            True,
        ),
        # "Choose X target attacking creatures. For each of those creatures, its
        # controller may pay {1} or {2}. If that player doesn't, destroy that
        # creature at end of combat." (Winter's Chill): a payer the record
        # cannot name, unread in the delayed trigger's body (blocked). Hazoret's Favor's wait on the controller's own free option
        # reads no condition by the record since G62's slice (item 2)
        ("L64", "Winter's Chill", "Destroy", "conditional", False, True),
    ],
)
def test_each_removal_row_turns_a_real_card(flag, name, verb, field, with_row, without):
    """The row alone turns the fact: with the table it is removal's reading
    before slice 4, with the row removed the record's."""
    rest = tuple(dep for dep in legacy.DEATH if dep.flag != flag)
    full = [
        getattr(link, field)
        for link in _leave_links(name, legacy.DEATH)
        if link.verb == verb
    ]
    alone = [
        getattr(link, field) for link in _leave_links(name, rest) if link.verb == verb
    ]
    assert with_row in full
    assert full != alone
    assert without in alone


def test_every_removal_row_has_a_real_card():
    """The parametrized cases above cover every removal row."""
    cases = {
        mark.args[1][i][0]
        for test in (test_each_removal_row_turns_a_real_card,)
        for mark in test.pytestmark
        if mark.name == "parametrize"
        for i in range(len(mark.args[1]))
    }
    assert cases == {dep.flag for dep in legacy.DEATH}


def _removal_neither(name: str, deleted: frozenset[str]) -> list[tuple[str, str]]:
    """The facts of a card's leave links that, with the rows ``deleted``, are
    neither removal's reading (the whole table) nor the record's (an empty
    table): (verb, fact)."""
    full = _leave_links(name, legacy.DEATH)
    empty = _leave_links(name, ())
    gone = _leave_links(name, tuple(d for d in legacy.DEATH if d.flag not in deleted))
    assert len(full) == len(empty) == len(gone)
    words = {w for links in (full, empty, gone) for k in links for w in k.unpriced}
    return [
        (link.verb, fact)
        for link, a, b, c in zip(
            full,
            _atoms(full, words),
            _atoms(empty, words),
            _atoms(gone, words),
            strict=True,
        )
        for fact in a
        if c[fact] not in (a[fact], b[fact])
    ]


def test_the_removal_rows_each_row_is_deleted_with():
    """One removal row must be deleted with another: it undoes a row it names
    on some card (``impact/terms-4/pairscan.py``, every pair). None is left:
    L17b was deleted with L25c until the table step's B1-3 deleted L25c (it
    went with record fixes, part two, fix 6, and came back narrowed, deleted
    alone, in its fix round 1), and L48 with L27 until
    the table step's C12 deleted L27's station tiers."""
    assert {dep.flag: dep.delete_with for dep in legacy.DEATH if dep.delete_with} == {}
    assert legacy.deleted_with("L48", legacy.DEATH) == {"L48"}
    # "3+ | At the beginning of combat on your turn, create a 2/1 red Klingon
    # Warrior creature token with haste. Sacrifice it at the beginning of the
    # next end step.": the station tier is the record's condition now, so L48
    # deleted alone gives no fact neither reading holds
    assert _removal_neither("D-7 Battle Cruiser", frozenset({"L48"})) == []


def test_l48_of_card_draw_is_deleted_alone():
    """Card draw's L48 likewise, since the table step's C12 deleted L27's
    station tiers: "8+ | (...) Whenever H.M.S. Bounty deals combat damage to a
    player, draw a card." (H.M.S. Bounty, Unlikely Timeship) gives no fact
    neither reading holds with L48 deleted alone."""
    assert legacy.deleted_with("L48") == {"L48"}
    assert _neither("H.M.S. Bounty, Unlikely Timeship", frozenset({"L48"})) == []


def _family_links(name: str, **tables: tuple[legacy.Departure, ...]) -> dict:
    """A card's leave, card-draw, mana and body links, each family built with
    the tables given in place of ``legacy``'s."""
    saved = {k: getattr(legacy, k) for k in tables}
    for k, v in tables.items():
        setattr(legacy, k, v)
    try:
        trees = trees_for(test_card(name))
        return {
            "removal": [k for t in trees for k in deaths.death_links(t, leaves=True)],
            "card draw": [k for t in trees for k in draws._tree_links(t)],
            "mana": [k for t in trees for k in mana._held_links(t)],
            "tokens": [k for t in trees for k in bodies.body_links(t)],
        }
    finally:
        for k, v in saved.items():
            setattr(legacy, k, v)


@pytest.mark.parametrize(
    ("flag", "name", "family", "word"),
    [
        # "{T}, Sacrifice a Forest or Plains: Search your library for a land
        # card, put it onto the battlefield": the mana number's land of a land
        # type, a measured supply
        (
            "L30",
            "Knight of the Reliquary",
            "mana",
            "a sacrifice that names a type or quality",
        ),
        # "{T}, Remove a counter from an artifact, creature, land, or
        # planeswalker you control: Draw a card.": the list phase split at its
        # commas after the removal (L60's other cards are legal nowhere; Ion
        # Storm's removal and the grandeur cards' cut names are read since
        # record fixes, part six, fix 7)
        ("L60b", "Soul Diviner", "card draw", "unimplemented"),
    ],
)
def test_each_use_row_turns_a_real_card_of_its_families(flag, name, family, word):
    """A use row turns the count-once word of the family it names: with the
    row the family's reading before slice 4, without it the record's."""
    dep = next(d for d in legacy.USES if d.flag == flag)
    assert family in dep.families
    rest = tuple(d for d in legacy.USES if d.flag != flag)
    full = [word in k.unpriced for k in _family_links(name)[family]]
    alone = [word in k.unpriced for k in _family_links(name, USES=rest)[family]]
    # L30 drops a word the record gives; L60 and L60b add one the record cannot
    adds = flag != "L30"
    assert (True in full) is adds
    assert (True in alone) is not adds


def _activated(name: str) -> list[tuple[object, object]]:
    """Each activated ability of a card, with its tree."""
    return [
        (tree, unit)
        for tree in trees_for(test_card(name))
        for unit in tree.units
        if unit.origin == "ability" and unit.kind == "Activated"
    ]


@pytest.mark.parametrize(
    "name",
    [
        # "{1}{R}, Remove a +1/+1 counter or a charge counter from a permanent
        # you control: …": a cost leaf phase could not parse, read by the
        # shared clause grammar (record fixes, part six, fix 7)
        "Ion Storm",
        # "Grandeur — Discard another card named Korlash, Heir to Blackblade:
        # …" (its cut name written whole, misparsed_shapes)
        "Korlash, Heir to Blackblade",
        # "Grandeur — Discard another card named Page, Loose Leaf: …"
        "Page, Loose Leaf",
        # "{T}, Remove a counter from an artifact, creature, land, or
        # planeswalker you control: …" (L60b)
        "Soul Diviner",
        # "{T}, Sacrifice a Forest or Plains: …" (L30, with any_land_type)
        "Knight of the Reliquary",
        # "{1}{R}, Sacrifice a Goblin creature: …": an unmeasured payment
        "Airdrop Condor",
    ],
)
def test_the_use_words_are_the_whitelists_in_its_order(name):
    """The count-once words of an activated ability's cost, the record's with
    the rows of ``legacy.USES``, are the whitelist's own walk over the cost
    leaves (``supplies.cost_blockers``), word for word and in its order (on
    every card the bulk holds, 26,024 readings:
    ``impact/terms-4-fix1/wordsorder.py``)."""
    found = _activated(name)
    assert found
    for tree, unit in found:
        for any_land_type in (False, True):
            words = deaths.use_record_facts(tree, unit, any_land_type=any_land_type)
            assert words["cost_words"] == supplies.cost_blockers(
                tree, unit.node.cost, any_land_type=any_land_type
            )


def test_a_use_rows_word_takes_its_leafs_place():
    """A word a row of ``legacy.USES`` adds goes where its cost leaf is among
    the record's words, not after them (the review's Mijo, the Bull, whose
    first cost leaf phase could not parse: 'unimplemented' before
    'effectcost'). Airdrop Condor: "{1}{R}, Sacrifice a Goblin creature: …",
    a word for the sacrifice; a word added at the mana leaf comes first, one
    added at no leaf of the cost last."""
    ((tree, unit),) = _activated("Airdrop Condor")
    d = legacy.DeathRead(
        site=tm.site(tree, unit.node), via=legacy.VIA_USE, unit=unit, root=unit.node
    )
    (record_word,) = legacy.use_facts(d)["cost_words"]
    mana_leaf, sacrifice_leaf = iter_cost_leaves(unit.node.cost)
    assert tag_of(mana_leaf) == "Mana"
    assert tag_of(sacrifice_leaf) == "Sacrifice"
    at_mana = [(d.site.terms.key_of(mana_leaf), "a word")]
    assert legacy._in_cost_order(d, d.site, at_mana) == ("a word", record_word)
    nowhere = [(tm.TermsKey(tree.name, "ability", 9, ("costs",)), "a word")]
    assert legacy._in_cost_order(d, d.site, nowhere) == (record_word, "a word")


def test_the_removal_rows_turn_only_removal():
    """A removal row turns no card-draw or mana link, and a card-draw or mana
    row no leave link: "2+ | {1}, {T}, Sacrifice a land: Draw two cards. You
    may play an additional land this turn." (Hearthhull, the Worldseed) has
    links of all three families (``impact/terms-4/usescan.py`` scans every
    card with two or more)."""
    full = _family_links("Hearthhull, the Worldseed")
    assert all(full[family] for family in ("removal", "card draw", "mana"))
    for name, own in (("DEATH", "removal"), ("DRAW", "card draw"), ("MANA", "mana")):
        empty = _family_links("Hearthhull, the Worldseed", **{name: ()})
        for family, links in full.items():
            if family != own:
                assert empty[family] == links, (name, family)


def test_no_link_of_the_snapshot_is_loose():
    """Every link of every family has a record at its key: a leave, death,
    card-draw, mana or body link with none raises ``LookupError``
    (``deaths._record_facts``, ``deaths.use_record_facts``, ``draws``,
    ``mana``), and nothing on the tuner's path catches it, so one loose link
    would stop ``extract_signals``, the signals-index build and ``deck-tune``.
    There are none on the whole bulk (35,454 cards, the review's
    ``impact/review-terms-4/facts.py``); a new one can arrive only with a phase
    pin bump or a correction-layer edit, whose regeneration steps would show
    it. This walks every card of the test snapshot."""
    loose = []
    for card in snapshot_records():
        for build in (
            deaths.card_leave_links,
            deaths.card_death_links,
            draw_impact.card_draw_links,
            mana_impact.card_mana_links,
            bodies.card_body_links,
        ):
            try:
                build(card)
            except LookupError as exc:
                loose.append((card["name"], build.__name__, str(exc)))
    assert loose == []


@pytest.mark.parametrize(
    ("name", "modes"),
    [
        # "At the beginning of combat on your turn, choose one at random —"
        # three modes
        ("Umaro, Raging Yeti", 3),
        # "At the beginning of your upkeep, choose one at random." three tokens
        ("Outlaws' Merriment", 3),
        # "I, II, III — Choose one at random —" three modes
        ("Summon: Magus Sisters", 3),
        # "Whenever a creature you control dies, each other player sacrifices a
        # creature of their choice.": no mode
        ("Grave Pact", 0),
        # "The owner of target permanent shuffles it into their library …": no
        # mode
        ("Chaos Warp", 0),
    ],
)
def test_a_random_mode_is_the_records_branch(name, modes):
    """A mode chosen at random is the record's ``random`` outcome on every
    leave link's instruction, its arms the modes (each value written from
    the card's text first; ``random_modes`` retired with either/or outcomes'
    S3)."""
    links = [
        link
        for link in _leave_links(name, legacy.DEATH)
        if not link.ability.endswith("|saga")  # a Saga's own sacrifice (CR 704.5s)
    ]
    assert links
    assert {
        next((b.arms for b in link.branch if b.kind == "random"), 0) for link in links
    } == {modes}


# ── the table step, phase A: rows deleted with no number moving ────────────────


def _built(table: str, name: str, rows: tuple[legacy.Departure, ...] | None = None):
    """A card's links of the family ``table`` (a name of ``legacy``) reads,
    built with ``rows`` in place of that table (the table as it stands by
    default)."""
    build = {"DRAW": _links, "MANA": _mana_links, "DEATH": _leave_links}[table]
    return build(name, getattr(legacy, table) if rows is None else rows)


@pytest.mark.parametrize(
    ("table", "flag", "name", "verb", "pick", "field", "value"),
    [
        # (the table, the deleted row, card, the link's verb, what else picks
        # out the one link the row turned among the card's links of that verb,
        # the field, its value now). Each card's text is its oracle text
        # (``scryfall-lookup``); each value is what the text says, and the
        # record's view.
        # A1, whose a condition is (the owner's ruling "one value for every
        # condition": the link facts own_condition and gives_up stay as facts
        # and nothing reads them for a value).
        # "Raid — {3}{R}{R}: Return this card from your graveyard to your hand.
        # Activate only if you attacked this turn.": the controller's own
        ("DRAW", "L9b", "Repeating Barrage", "ChangeZone", {}, "own_condition", True),
        # "Whenever a player attacks enchanted player with one or more
        # creatures, that attacking player may discard a card. If the player
        # does, they draw a card.": the attacking player's option, the
        # record's each_player, and the draw is that player's own: on the
        # controller's share, the share the link is counted for, the
        # controller's own option (the table step's B1-3), its discard priced
        # from spare cards (G82): no condition
        ("DRAW", "L53", "Curse of Chaos", "Draw", {}, "own_condition", False),
        # "You may play cards exiled with this enchantment as long as you
        # attacked this turn.": the controller's own
        (
            "DRAW",
            "L41",
            "Pick Up the Pace",
            "ExileCastPermission",
            {},
            "own_condition",
            True,
        ),
        # "When this creature enters, choose one — … • You may sacrifice another
        # creature. If you do, scry 2, then draw a card.": the controller's own
        # option, which since costs part one (item 2) is a cost priced by the
        # creatures you have: no condition at all, the creature on the link
        ("DRAW", "L54", "Lord Skitter's Butcher", "Draw", {}, "own_condition", False),
        ("DRAW", "L54", "Lord Skitter's Butcher", "Draw", {}, "conditional", False),
        ("DRAW", "L54", "Lord Skitter's Butcher", "Draw", {}, "sacrifices", 1),
        # "You may pay {2}{W}{W} rather than pay this spell's mana cost. If the
        # {2}{W}{W} cost was paid, an opponent chooses up to two nonland
        # permanents they control and returns them to their owner's hand.": the
        # return waits on how the spell was paid, an alternative cost of the
        # controller's (CR 118.9: "a cost ... that its controller may pay rather
        # than paying the spell's mana cost")
        ("DEATH", "L8d", "Devastating Mastery", "Bounce", {}, "conditional", True),
        ("DEATH", "L8d", "Devastating Mastery", "Bounce", {}, "own_condition", True),
        # "At the beginning of each player's upkeep, that player may pay {2}. If
        # they do, they put a rope counter on a creature they control.
        # Otherwise, exile this artifact and each creature without a rope
        # counter on it": the exile is an "otherwise" arm, which the record
        # reads as no own condition whoever declines (terms.own_condition
        # counts only an "if you do" / "when you do" of the controller's)
        ("DEATH", "L36", "Fraying Line", "ChangeZone", {}, "own_condition", False),
        # A2, an option is no condition (the same ruling: "A choice the
        # controller makes ("you may") is NOT a condition"): the option the text
        # writes is the link's.
        # "Cascade (When you cast this spell, exile cards from the top of your
        # library until you exile a nonland card that costs less. You may cast
        # it without paying its mana cost. …)": optional
        ("DRAW", "L10b", "Bloodbraid Elf", "Cascade", {}, "optional", True),
        # "Dredge 3 (If you would draw a card, you may mill three cards instead.
        # If you do, return this card from your graveyard to your hand.)": the
        # dredge replacement is optional (the spell's own return is not)
        (
            "DRAW",
            "L10d",
            "Life from the Loam",
            "ChangeZone",
            {"delivery": "replacement"},
            "optional",
            True,
        ),
        # "Whenever this creature becomes tapped, choose one — • You may put a
        # land card from your hand onto the battlefield tapped. • Return target
        # land card from your graveyard to the battlefield tapped.": the first
        # mode, from the hand, is optional (the second is not)
        (
            "MANA",
            "L55",
            "Scaretiller",
            "ChangeZone",
            {"from_zone": "Hand"},
            "optional",
            True,
        ),
        # "Exile the top eight cards of your library. You may put a land card
        # from among them onto the battlefield.": optional
        ("MANA", "L57", "Aminatou's Augury", "ChangeZoneAll", {}, "optional", True),
        # "You may cast it. If you don't, create a Treasure token.": the
        # Treasure is no option of its own
        ("MANA", "L58", "Vaan, Street Thief", "Treasure", {}, "optional", False),
        # "Whenever an opponent draws a card, that player may pay {2}. If the
        # player doesn't, you create a Treasure token.": the opponent's option,
        # not the controller's
        ("MANA", "L58b", "Smothering Tithe", "Treasure", {}, "optional", False),
        # A3, a condition the counted cast or its sentence settles (the
        # amendment "a condition is read where the text puts it").
        # "Exile the top seven cards of your library. Until end of turn, you may
        # cast spells from among them. If this spell was cast from your hand,
        # add ten mana of any one color.": the counted cast is from the hand, so
        # the mana is no condition's
        ("MANA", "L7e", "Apex of Power", "Mana", {}, "conditional", False),
        # "{2}, Sacrifice a creature: Lyzolda deals 2 damage to any target if
        # the sacrificed creature was red.": the sacrifice is in the cost; the
        # "if" is written on the damage
        (
            "DEATH",
            "L26",
            "Lyzolda, the Blood Witch",
            "Sacrifice",
            {"role": "cost"},
            "conditional",
            False,
        ),
        # "{3}, {T}: Choose a card name, then reveal a card at random from your
        # hand. If that card has the chosen name, this artifact deals 2 damage
        # to any target.": the damage to a planeswalker and to a battle waits
        # on the name (the row turned these two; the damage to a creature
        # already waited on it)
        (
            "DEATH",
            "L61",
            "Cursed Scroll",
            "DealDamage",
            {"route": "loyalty"},
            "conditional",
            True,
        ),
        (
            "DEATH",
            "L61",
            "Cursed Scroll",
            "DealDamage",
            {"route": "defense"},
            "conditional",
            True,
        ),
        # "Equipped creature gets +1/+0 and has "Whenever this creature attacks,
        # you may sacrifice Spare Dagger. When you do, this creature deals 1
        # damage to any target."": the handed-out damage to a planeswalker and
        # to a battle waits on the sacrifice (the row turned these two)
        (
            "DEATH",
            "L62",
            "Spare Dagger",
            "DealDamage",
            {"route": "loyalty"},
            "conditional",
            True,
        ),
        (
            "DEATH",
            "L62",
            "Spare Dagger",
            "DealDamage",
            {"route": "defense"},
            "conditional",
            True,
        ),
        # A4, piles are certain (the owner's ruling of 2026-12-04: "Piles are
        # certain; the other player shapes how many"): the view reads no pile's
        # splitter as deciding whether.
        # "Each opponent separates the creatures they control into two piles.
        # For each opponent, you choose one of their piles. Each opponent
        # sacrifices the creatures in their chosen pile. (Piles can be
        # empty.)": certain
        ("DEATH", "L37", "Make an Example", "Sacrifice", {}, "certain", True),
        # The table step, phase C: rows the owner ruled on, each moving a number
        # (the movers' numbers: test_links_table_step_c.py).
        # C1, a condition gates what its sentence says (the amendment "a
        # condition is read where the text puts it", CR 608.2c). "Reveal cards
        # from the top of your library until you reveal a land card. Put that
        # card onto the battlefield and the rest on the bottom of your library in
        # any order. Clash with an opponent. If you win, return Recross the
        # Paths to its owner's hand.": the clash's "if you win" opens the last
        # sentence and gates the return alone; the land is put whatever the
        # clash gives
        ("MANA", "L7g", "Recross the Paths", "RevealUntil", {}, "conditional", False),
        # C4, a free decline is no condition (the amendment "a condition is read
        # where the text puts it", fix round 1: "An "if you don't" after the
        # controller's own free option is no condition"). "exile the top card
        # of that player's library. You may cast it. If you don't, create a
        # Treasure token.": the Treasure is unconditional
        ("MANA", "L7d", "Vaan, Street Thief", "Treasure", {}, "conditional", False),
        # "you may cast a permanent spell with equal or lesser mana value from
        # your hand without paying its mana cost. If you don't, you may put a
        # land card from your hand onto the battlefield.": the land put is
        # unconditional (its own "you may" an option, no condition)
        ("MANA", "L7d", "Kellan, the Kid", "ChangeZone", {}, "conditional", False),
        # C7, a static's or granted trigger's own condition on a state of the
        # game is a condition (the ruling "one value for every condition": "a
        # state of the game"). "Commander creatures you own have 'Whenever this
        # creature attacks a player, if no opponent has more life than that
        # player, you create two Treasure tokens.'": the granted trigger's own
        # intervening "if"
        ("MANA", "L39", "Guild Artisan", "Treasure", {}, "conditional", True),
        # C8, a mode chosen as the card enters is a free choice (the ruling of
        # 2026-12-04: "A mode chosen as the permanent enters (...) is covered by
        # the earlier ruling that such a mode is a free choice, like a modal
        # spell's"). "As this enchantment enters, choose Khans or Dragons. •
        # Khans — At the beginning of your upkeep, exile the top card of your
        # library. Until end of turn, you may play that card. • Dragons —
        # Whenever a creature you control leaves the battlefield, this
        # enchantment deals 1 damage to any target.": no condition on either
        (
            "DRAW",
            "L12",
            "Outpost Siege",
            "GrantCastingPermission",
            {},
            "conditional",
            False,
        ),
        (
            "DEATH",
            "L12",
            "Outpost Siege",
            "DealDamage",
            {"route": "damage"},
            "conditional",
            False,
        ),
        # "• Khans — At the beginning of each of your main phases, add {G}{G}."
        ("MANA", "L12", "Frontier Siege", "Mana", {}, "conditional", False),
        ("MANA", "L12", "Frontier Siege", "Mana", {}, "own_condition", False),
        # C9, the legend rule's link reads the copy's terms (the ruling "one
        # value for every condition"; CR 704.5j: "If two or more legendary
        # permanents with the same name are controlled by the same player,
        # that player chooses one of them, and the rest are put into their
        # owners' graveyards."). "When this creature enters, if it was kicked,
        # create a token that's a copy of target creature you control.": the
        # copy waits on the kicker, and so does the legend rule's link
        ("DEATH", "L15", "Elvish Hydromancer", "CopyTokenOf", {}, "conditional", True),
        # "This creature gets -2/-2 as long as black is the most common color
        # among all permanents or is tied for most common.": a state of the
        # game (Precipitous Drop's "-5/-5 instead as long as you've completed
        # a dungeon", the row's other shape, was L32d's from the fix round to
        # record fixes, part four, fix 3)
        ("DEATH", "L32", "Goham Djinn", "AddToughness", {}, "conditional", True),
        # "Enchanted creature gets -2/-2. It gets -5/-5 instead ...": the
        # -2/-2 is under nothing
        (
            "DEATH",
            "L32",
            "Precipitous Drop",
            "AddToughness",
            {"amount": 2},
            "conditional",
            False,
        ),
        # The table step, phase C, part two. C-G53, a level, a station tier or
        # "Solved" is a condition for now (the owner's ruling of 2026-12-04: the
        # ability waits on a payment made earlier that the numbers do not
        # price). A station tier (CR 721.2a: "As long as this permanent has N
        # or more charge counters on it, it has [abilities]"): "2+ | {1}, {T},
        # Sacrifice a land: Draw two cards."
        ("DRAW", "L31", "Hearthhull, the Worldseed", "Draw", {}, "conditional", True),
        # "12+ | {G}, {T}: Add {G} for each creature you control."
        (
            "MANA",
            "L31",
            "Evendo, Waking Haven",
            "Mana",
            {"amount": None},
            "conditional",
            True,
        ),
        # "Solved" (CR 702.169a; the card's ruling: "Solved — [activated
        # ability]" means "[Activated ability]. Activate only if this Case is
        # solved."): "Solved — {1}{B}, Sacrifice this Case: Search your library
        # for a card, put it into your hand, then shuffle."
        (
            "DRAW",
            "L31",
            "Case of the Stashed Skeleton",
            "SearchLibrary",
            {},
            "conditional",
            True,
        ),
        # A level (CR 711.2a: "As long as this creature has at least N1 level
        # counters on it, but no more than N2 level counters on it, it has
        # ... [abilities]"): "LEVEL 1-4 ... {T}: Add {G}{G}."
        (
            "MANA",
            "L31",
            "Joraga Treespeaker",
            "Mana",
            {"delivery": "activated"},
            "conditional",
            True,
        ),
        # C11, a stated condition the recovery stage marks is a condition (the
        # ruling "one value for every condition"). A limit the typed ability
        # lacks: "{2}, Exile a card from your hand: Return target card from
        # your graveyard to your hand if it shares a card type with the card
        # exiled this way."
        ("DRAW", "L33", "Holistic Wisdom", "ChangeZone", {}, "conditional", True),
        # A clause phase left unparsed reads the record's terms: "That player
        # may pay {X} (...). If they don't pay, the creature attacks this turn if
        # able, and at the beginning of the next end step, destroy it if it
        # didn't attack this turn." The destruction waits on a state of the game
        ("DEATH", "L16", "Arcum's Whistle", "Unimplemented", {}, "conditional", True),
        # "for each creature that dealt damage to this creature this turn,
        # destroy that creature unless its controller pays 2 life": another
        # player's decision, so not certain
        ("DEATH", "L16", "Giant Albatross", "Unimplemented", {}, "certain", False),
        # C12, what grants an ability: its condition is the ability's (the same
        # ruling), on a state of the game. "Lieutenant — As long as you control
        # your commander, this creature gets +2/+2 and has "Whenever this
        # creature becomes blocked, you may draw two cards.""
        ("DRAW", "L27", "Stormsurge Kraken", "Draw", {}, "conditional", True),
        # "As long as the top card of your library is a land card, this
        # creature has "{T}: Add two mana of any one color.""
        ("MANA", "L27", "Mul Daya Channelers", "Mana", {}, "conditional", True),
        # "As long as you control six or more lands, lands you control have
        # "{T}: Add one mana of any color."" (MANA L56, deleted with L27, set
        # the same value: the record's now)
        (
            "MANA",
            "L56",
            "The World Tree",
            "Mana",
            {"delivery": "granted:activated"},
            "conditional",
            True,
        ),
        # "Threshold — As long as there are seven or more cards in your
        # graveyard, this creature gets +1/+1, is black, and has "{2}{B}, {T}:
        # Destroy target red creature.""
        ("DEATH", "L27", "Possessed Barbarian", "Destroy", {}, "conditional", True),
        # "Threshold — (...) has "When this creature becomes the target of a
        # spell or ability, sacrifice it.""
        ("DEATH", "L27", "Boneshard Slasher", "Sacrifice", {}, "conditional", True),
        # Phase C part three, P1: a granting condition on the card's own state
        # is an ordinary condition (the owner's ruling of 2026-12-04). "As long
        # as this creature is enchanted, it has "{T}: This creature deals 2
        # damage to target attacking or blocking creature.""
        ("DEATH", "L27b", "Freewind Equenaut", "DealDamage", {}, "conditional", True),
        # The ruling on a trigger's state condition: "Whenever an opponent draws
        # their first card each turn, if it's not their turn, you create a 1/1
        # red Devil creature token with "When this token dies, it deals 1 damage
        # to any target.""
        (
            "DEATH",
            "L27d",
            "Zurzoth, Chaos Rider",
            "DealDamage",
            {"route": "damage"},
            "conditional",
            True,
        ),
        # P3: damage dealt to players, measured by creatures, is no damage to
        # creatures, so the row that kept Olórin's Searing Light's misread link
        # from reading spell mastery goes. "Each opponent exiles a creature with
        # the greatest power among creatures that player controls. Spell mastery
        # — If there are two or more instant and/or sorcery cards in your
        # graveyard, Olórin's Searing Light deals damage to each opponent equal
        # to the power of the creature they exiled.": the exile, under no
        # condition
        (
            "DEATH",
            "L16g",
            "Olórin's Searing Light",
            "ChangeZone",
            {},
            "conditional",
            False,
        ),
        # P2: "An activation restriction on a state is a condition in every
        # number; one on timing is none" (the owner's ruling of 2026-12-04).
        # "Threshold — {3}{B}: This creature deals 3 damage to each creature and
        # each player. Activate only if there are seven or more cards in your
        # graveyard.": a state
        (
            "DEATH",
            "L3",
            "Infected Vermin",
            "DamageAll",
            {"amount": 3},
            "conditional",
            True,
        ),
        # "{T}: This land deals 1 damage to target attacking creature. Activate
        # only during the end of combat step.": a timing, none
        (
            "DEATH",
            "L3",
            "Desert",
            "DealDamage",
            {"route": "damage"},
            "conditional",
            False,
        ),
        # "{R}: This creature deals 1 damage to target creature defending player
        # controls. Activate only if this creature is attacking.": priced at the
        # attack rate (attacked), no condition on top of it
        (
            "DEATH",
            "L3",
            "Ancient Hellkite",
            "DealDamage",
            {"route": "damage", "attacked": True},
            "conditional",
            False,
        ),
        # "{T}: Create a Treasure token. Activate only if you control a creature
        # that fought this turn.": a state, on the token as on mana
        ("MANA", "L42", "Boxing Ring", "Treasure", {}, "conditional", True),
        # "{T}: Add {C}{C}. Activate only during an opponent's turn.": a timing,
        # none (ManaLink.lasts reads it, alone)
        (
            "MANA",
            "L21",
            "Lavinia, Foil to Conspiracy",
            "Mana",
            {"lasts": "opponent_turn"},
            "conditional",
            False,
        ),
        # C3: "Every condition in every per-card number reads ONE value, 0.70,
        # whoever's the condition is: (...) another player's choice" (the
        # owner's ruling "one value for every condition"). "Whenever this
        # creature attacks, defending player may have you draw a card. If they
        # do, untap this creature and remove it from combat.": your draw,
        # the defending player's decision, and no option of yours
        ("DRAW", "L25", "Shakedown Heavy", "Draw", {}, "opponent_decides", True),
        ("DRAW", "L25", "Shakedown Heavy", "Draw", {}, "optional", False),
        # "When this enchantment enters, target opponent may have you draw a
        # card. If they don't, they lose 4 life and you surveil 1.": the draw
        # the target opponent decides (L20b, deleted with L25)
        (
            "DRAW",
            "L20b",
            "Tell Me What You See",
            "Draw",
            {},
            "opponent_decides",
            True,
        ),
        # "Any player may have Browbeat deal 5 damage to them. If no one does,
        # target player draws three cards.": any player's option, another
        # player's decision whoever controls the card
        ("DRAW", "L43", "Browbeat", "Draw", {}, "opponent_decides", True),
        # "Counter target spell unless its controller pays {2}. If they do, you
        # create a Lander token.": the countered spell's controller decides
        # (CR 118.12a: "[Do something] unless [a player does something else]"
        # means "[A player may do something else]. If [that player doesn't],
        # [do something]."), on your Lander's share too (not the instruction's
        # own player)
        ("MANA", "L44", "Divert Disaster", "Lander", {}, "opponent_pays", True),
        # "Any player may have Breaking Point deal 6 damage to them. If no one
        # does, destroy all creatures.": not certain, another player's decision
        ("DEATH", "L43", "Breaking Point", "DestroyAll", {}, "certain", False),
        # C5: ""Do X. When you do, Y" with X mandatory is no condition" (the
        # owner's ruling of 2026-12-04; CR 603.12: reflexive triggers "trigger
        # based on whether the trigger event or events occurred earlier during
        # the resolution"). "When this land enters, sacrifice it. When you do,
        # search your library for a basic Forest, Plains, or Island card, put
        # it onto the battlefield tapped, then shuffle and you gain 1 life."
        (
            "MANA",
            "L4",
            "Brokers Hideout",
            "SearchLibrary",
            {},
            "conditional",
            False,
        ),
        # "Return target creature card from your graveyard to the battlefield.
        # When you do, it fights up to one target creature you don't control."
        ("DEATH", "L4", "Back for More", "Fight", {}, "conditional", False),
        ("DEATH", "L4", "Back for More", "Fight", {}, "own_condition", False),
        # Costs, part one, item 2: an optional plain creature given up on any
        # unit is a cost priced by the creatures you have (the owner's rulings
        # on costs and on an optional creature cost; CR 118.12). Thomil, the
        # Destroyer's "[0]: You may sacrifice a creature. If you do, add
        # {B}{B}{B}.": the creature on the link, no condition (L29 read the
        # creature and kept the condition)
        ("MANA", "L29", "Thomil, the Destroyer", "Mana", {}, "sacrifices", 1),
        ("MANA", "L29", "Thomil, the Destroyer", "Mana", {}, "conditional", False),
        # Fire Lord Ozai's "Whenever Fire Lord Ozai attacks, you may sacrifice
        # another creature. If you do, add an amount of {R} equal to the
        # sacrificed creature's power.": its controller may decline it
        # (terms.may_decline: the cost is no option of terms.optional's, yet
        # declining it declines the mana)
        ("MANA", "L59", "Fire Lord Ozai", "Mana", {}, "optional", True),
        # Costs, part one, item 4: "Whenever Ambergris, Agent of Tyranny attacks,
        # you may discard your hand and draw two cards. When you do, target
        # creature an opponent controls gets -X/-X until end of turn": the
        # controller's option gives up a whole hand, a cost the board does not
        # price, so the "when you do" reads the one condition value (the owner's
        # ruling on costs); L4x read it as holding
        (
            "DEATH",
            "L4x",
            "Ambergris, Agent of Tyranny",
            "Pump",
            {},
            "conditional",
            True,
        ),
        # Costs, part two, item 4: a mandatory cost of the card's own counters
        # on a repeating ability is capped by the counters it enters with
        # (``terms.counters_given``, the link's ``counter_uses``), as such a
        # cost in an activation cost is, and reads no condition (the owner's
        # ruling on "Do X. If you do"). "At the beginning of your end step,
        # remove a hope counter from this enchantment. If you do, draw a
        # card." (Dawn of a New Age: it enters with a hope counter for each
        # creature you control, the board's count as it arrives: ``creatures``)
        ("DRAW", "L63", "Dawn of a New Age", "Draw", {}, "conditional", False),
        (
            "DRAW",
            "L63",
            "Dawn of a New Age",
            "Draw",
            {},
            "counter_uses",
            "creatures",
        ),
        # "This creature enters with four +1/+1 counters on it. / Whenever this
        # creature attacks or blocks, remove a +1/+1 counter from it. If you
        # do, it deals 1 damage to any target." (Clockwork Hydra)
        (
            "DEATH",
            "L63",
            "Clockwork Hydra",
            "DealDamage",
            {"route": "damage"},
            "conditional",
            False,
        ),
        (
            "DEATH",
            "L63",
            "Clockwork Hydra",
            "DealDamage",
            {"route": "damage"},
            "counter_uses",
            4,
        ),
        # Record fixes, part one, fix 1: "Whenever a player casts a spell, they
        # may pay {1}. If the player does, they draw a card at the beginning of
        # the next end step." The "if the player does" reaches the delayed
        # trigger's body (CR 603.7a); the casting player's option, read on the
        # controller's share (the draw is theirs when they cast): their own
        # condition, no other player's decision (L45b read the "may" as the
        # controller's option, L20 as another player's decision)
        ("DRAW", "L45b", "Horn of Plenty", "Draw", {}, "conditional", True),
        ("DRAW", "L45b", "Horn of Plenty", "Draw", {}, "own_condition", True),
        ("DRAW", "L45b", "Horn of Plenty", "Draw", {}, "optional", False),
        ("DRAW", "L20", "Horn of Plenty", "Draw", {}, "opponent_decides", False),
        # "Target player draws three cards. Then that player discards two cards
        # unless they discard a land card.": the "unless" gates the discard's
        # sentence alone (the owner's ruling "a condition gates what its
        # sentence says it gates"), not the draw
        (
            "DRAW",
            "L20",
            "Compulsive Research",
            "Draw",
            {},
            "opponent_decides",
            False,
        ),
        # Fix 2: "Gift a card (You may promise an opponent a gift as you cast this
        # spell. If you do, they draw a card before its other effects.)" The
        # delivery waits on the gift cost, the controller's own optional
        # additional cost (CR 702.174a: "As an additional cost to cast this
        # spell, you may choose an opponent."; 702.174b): the controller's
        # option, no condition
        (
            "DRAW",
            "L19",
            "Peerless Recycling",
            "GiftDelivery",
            {},
            "conditional",
            False,
        ),
        ("DRAW", "L19", "Peerless Recycling", "GiftDelivery", {}, "optional", True),
        # "Gift a Treasure (You may promise an opponent a gift as you cast this
        # spell. If you do, they create a Treasure token before its other
        # effects. (...))"
        ("MANA", "L19", "Blooming Blast", "GiftDelivery", {}, "conditional", False),
        ("MANA", "L19", "Blooming Blast", "GiftDelivery", {}, "optional", True),
        # Record fixes, part two, fix 1: "Whenever the Ring tempts you, if you
        # chose a creature other than Gandalf as your Ring-bearer, draw a card."
        # The Ring-bearer is chosen as the Ring tempts (CR 701.54a), not as the
        # permanent entered: an intervening "if" (CR 603.4), a condition
        (
            "DRAW",
            "L12b",
            "Gandalf, Friend of the Shire",
            "Draw",
            {},
            "conditional",
            True,
        ),
        (
            "DRAW",
            "L12b",
            "Gandalf, Friend of the Shire",
            "Draw",
            {},
            "own_condition",
            False,
        ),
        ("DRAW", "L12b", "Galadriel of Lothlórien", "Scry", {}, "conditional", True),
        # Fix 2: "When you set this scheme in motion, target opponent chooses self
        # or others. If that player chooses self, the player sacrifices two
        # creatures of their choice. If the player chooses others, each of your
        # other opponents sacrifices a creature of their choice." The label is
        # the target opponent's choice as the ability resolves: their decision,
        # no condition and no mode the controller chose
        (
            "DEATH",
            "L12c",
            "Feed the Machine",
            "Sacrifice",
            {"whose": "either"},
            "certain",
            False,
        ),
        (
            "DEATH",
            "L12c",
            "Feed the Machine",
            "Sacrifice",
            {"whose": "either"},
            "conditional",
            False,
        ),
        # Fix 3: "an opponent guesses which number you chose, then you reveal the
        # number you chose. If they guessed wrong, they lose life equal to the
        # number they guessed and you draw a card. If they guessed right,
        # sacrifice this enchantment.": each outcome of the guess is a condition
        # the guessing player's choice settles, theirs
        ("DRAW", "L28", "The Toymaker's Trap", "Draw", {}, "conditional", True),
        ("DRAW", "L28", "The Toymaker's Trap", "Draw", {}, "own_condition", False),
        ("DEATH", "L28", "The Toymaker's Trap", "Sacrifice", {}, "conditional", True),
        # Fix 4: "If damage would be dealt to Outfitted Jouster while it's equipped,
        # prevent that damage. When damage is prevented this way, sacrifice an
        # Equipment attached to Outfitted Jouster.": the replacement's own
        # condition, which the record cannot place, carried to its instructions
        (
            "DEATH",
            "L28b",
            "Outfitted Jouster",
            "Sacrifice",
            {},
            "conditional",
            True,
        ),
        # Fix 5: "Target opponent chooses any number of creatures they control.
        # (...) At the beginning of that turn's end step, destroy each of the
        # chosen creatures that didn't attack this turn.": the opponent picks
        # which of theirs it reaches, none among them, their decision
        ("DEATH", "L16d", "Oracle en-Vec", "Unimplemented", {}, "certain", False),
        # Fix 7: "{2}{W}: Return Skyblade's Boon to its owner's hand. Activate only
        # if Skyblade's Boon is on the battlefield or in your graveyard.": the
        # zones the ability states it works from (CR 113.6b), no condition
        ("DEATH", "L3b", "Skyblade's Boon", "Bounce", {}, "conditional", False),
        # Fix round 1 (the owner's ruling G69): "You may put a land card from
        # among them onto the battlefield tapped.": the controller's own option
        ("MANA", "L10", "Elvish Rejuvenator", "Dig", {}, "optional", True),
        # Record fixes, part three. Fix 1: "Create X 1/1 white Soldier creature
        # tokens. If X is 5 or more, destroy all other creatures.": the X its
        # caster pays (``x_needed``), no condition
        ("DEATH", "L8", "Martial Coup", "DestroyAll", {}, "conditional", False),
        # Fix 2: "Tap target permanent. If it's an artifact, destroy it.": what
        # the target has to be (``narrowed``), no condition
        ("DEATH", "L8b", "Topple the Statue", "Destroy", {}, "conditional", False),
        # G91: "Enchanted creature gets +2/+2 as long as it's a Vampire.
        # Otherwise, it gets -2/-2.": what the creature it takes has to be
        # (``narrowed``, a non-Vampire), no condition
        ("DEATH", "L32b", "Gift of Fangs", "AddToughness", {}, "conditional", False),
        # Fix 5: "Destroy target nonland permanent if it's a creature or if
        # {G}{W} was spent to cast this spell.": every creature it names meets
        # the condition (``creature``), no condition for a creature
        ("DEATH", "L13", "Mythos of Nethroi", "Destroy", {}, "conditional", False),
        # Fix 6: "that player chooses target player who controls more lands
        # than they do and is their opponent. The first player may search …": a
        # target only some games hold (CR 603.3d), a condition of the game's
        ("MANA", "L7f", "Oath of Lieges", "SearchLibrary", {}, "conditional", True),
        # Fix 8: "each player flips a coin. Each player whose coin comes up tails
        # sacrifices a creature of their choice.": one side of each player's
        # coin, weighed at a half, no condition
        ("DEATH", "L16b", "Goblin Assassin", "Unimplemented", {}, "conditional", False),
        # Fix 4: "Then if it has eight or more night counters on it, remove all
        # of them and create eight … tokens named Replicated Ring": the turns
        # its own upkeep trigger takes to get there (``delay``), no condition
        (
            "MANA",
            "L7c",
            "Replicating Ring",
            "Replicated Ring",
            {},
            "conditional",
            False,
        ),
    ],
)
def test_a_deleted_rows_card_reads_the_record(
    table, flag, name, verb, pick, field, value
):
    """A row the table step deleted is gone, and on the card it turned the
    one link it turned (its verb and ``pick``) holds the fact the text says,
    exactly, with the table as it stands and with the table emptied (the
    record's view): a regression in the row or in the view fails it."""
    assert flag not in {dep.flag for dep in getattr(legacy, table)}

    def picked(rows: tuple[legacy.Departure, ...] | None) -> object:
        (link,) = [
            link
            for link in _built(table, name, rows)
            if link.verb == verb and all(getattr(link, k) == v for k, v in pick.items())
        ]
        return getattr(link, field)

    assert picked(None) == value
    assert picked(()) == value


def test_c7_the_state_rows_other_cards_read_their_condition():
    """C7's state-of-the-game row (DEATH L32, deleted) turned two more shapes
    whose numbers do not move: "Threshold — Enchanted creature gets an
    additional +2/-2 as long as there are seven or more cards in your
    graveyard." (Patriarch's Desire: the additional +2/-2 is conditional, the
    first "+2/-2" not; the two add up, no exclusive arms, but the removal
    number keeps the larger of two -2 links under one key, so the condition
    moves nothing) and "This
    creature gets -2/-2 as long as black is the most common color among all
    permanents or is tied for most common." (Goham Djinn, one of five such
    Djinns), each with the table as it stands and with it emptied."""
    for rows in (legacy.DEATH, ()):
        desire = _leave_links("Patriarch's Desire", rows)
        assert sorted(k.conditional for k in desire if k.verb == "AddToughness") == [
            False,
            True,
        ]
        (djinn,) = [
            k for k in _leave_links("Goham Djinn", rows) if k.verb == "AddToughness"
        ]
        assert djinn.conditional


# ── slice 5: the token links (legacy.BODY) ─────────────────────────────────────


def _body_links(
    name: str, table: tuple[legacy.Departure, ...] | None = None
) -> list[bodies.BodyLink]:
    """Every body link of a card, built afresh (``bodies.body_links``, not the
    per-card memo) with ``table`` as ``legacy.BODY`` (the table as it stands
    by default)."""
    saved = legacy.BODY
    legacy.BODY = saved if table is None else table
    try:
        return [
            link
            for tree in trees_for(test_card(name))
            for link in bodies.body_links(tree)
        ]
    finally:
        legacy.BODY = saved


def _body_facts(link: bodies.BodyLink) -> dict:
    """A body link's record facts (``legacy.BODY_DERIVED``), an outcome by its
    kind."""
    facts = {name: getattr(link, name) for name in legacy.BODY_DERIVED}
    facts["branch"] = tuple(b.kind for b in link.branch)
    return facts


def test_the_body_table_is_well_formed():
    """Each row of ``legacy.BODY`` names its flag (the census's L1, a letter a
    shape), the derived facts it turns, a reason and the cards it changes
    (over the whole bulk), and does one thing: rewrites what the derivation
    reads or sets a value."""
    for dep in legacy.BODY:
        # the census's L1, a letter a shape; L48, the other tables' row of
        # the same name (a trigger's event written as a condition)
        assert re.fullmatch(r"L1[a-z]{1,2}|L48", dep.flag)
        assert dep.facts
        assert set(dep.facts) <= set(legacy.BODY_DERIVED)
        assert dep.reason
        assert dep.cards > 0
        assert (dep.reads is not None) + (dep.sets is not legacy.UNSET) == 1
        assert dep.words is None
        assert dep.flag not in dep.delete_with
    flags = [dep.flag for dep in legacy.BODY]
    assert len(set(flags)) == len(flags)
    assert {f for dep in legacy.BODY for f in dep.delete_with} <= set(flags)
    assert set(legacy.NO_BODY_TERMS) == set(legacy.BODY_DERIVED)


def test_the_body_rows_a_gap_blocks():
    """Twelve rows cannot be deleted without a wrong answer: L1v holds a wait
    on giving up the card itself that the record names nothing for, L1x a
    wait on an "up to" phase's parse drops (both read the condition value
    deleted, where the text gives none), L1y an "if you don't" after an
    option under a condition of its own, which the record's view reads as a
    condition (a free decline by the text), L1z a check the controller meets
    by picking their own object, held by the coordinator's G100 as revised
    (no condition) since the token count's slice 2, L1aa a first clause's
    condition the record carries onto a token the text gives without it,
    L1my the "if you don't" outcome on L1y's links, which weighed beside
    L1y's condition would read it twice, L1eg a mandatory move of a card out
    of a graveyard (Hofri Ghostforge's exile of the card that died), held by
    the coordinator's G105, L1cn two complementary "if"s read as an
    "otherwise" and a condition (Currency Converter), held by the
    coordinator's G103, L1lz the "instead" on L1z's links, whose condition
    L1z reads as none, so weighing the arm it replaces too would read more
    than the text can make (Krothuss, Lord of the Deep), L1pn a coin flip
    the record holds no share for, which the shared weighing would read as
    nothing (Mirror March), held by the coordinator's G102; L1t and L1u hold an
    "unless" the text does not put on the
    instruction that makes the token ("Counter target spell unless its
    controller pays {1}. You create a 1/1 colorless Eldrazi Scion creature
    token." — Abstruse Interference; the made token's own "unless its
    controller pays {1}" — Mage's Attendant)."""
    assert {dep.flag for dep in legacy.BODY if dep.blocked_by} == {
        "L1t",
        "L1u",
        "L1v",
        "L1x",
        "L1y",
        "L1my",
        "L1z",
        "L1aa",
        "L1eg",
        "L1cn",
        "L1lz",
        "L1pn",
    }
    for name in ("Abstruse Interference", "Mage's Attendant"):
        (link,) = _body_links(name, ())
        assert link.opponent_decides is True
        (link,) = _body_links(name)
        assert link.opponent_decides is False


def test_an_empty_body_table_reads_the_record_alone():
    """With no row, each fact is the record's view on the controller's share:
    "Create six 1/1 white Kor Soldier creature tokens. If this spell was
    kicked, create twelve of those tokens instead." (Conqueror's Pledge): the
    twelve wait on the kicker, the controller's own condition, in an
    "instead"; with the table, the condition (read since the token count's
    slice 2) and the outcome (read since its slice 3, L1l deleted)."""
    six, twelve = _body_links("Conqueror's Pledge", ())
    tree = trees_for(test_card("Conqueror's Pledge"))[0]
    found = [
        tm.site(tree, node)
        for unit in tree.units
        for _c, node in deaths.instructions(unit.effects)
        if deaths.makes_creature_tokens(tree, unit, node)
    ]
    assert (six.count, twelve.count) == (6, 12)
    for link, s in zip((six, twelve), found, strict=True):
        assert s is not None
        assert link.conditional is tm.conditional(s, share="you")
        assert link.own_condition is tm.own_condition(s, share="you")
        assert link.branch == legacy.branches(s)
    assert (twelve.conditional, twelve.own_condition) == (True, True)
    assert six.conditional is False
    assert _body_facts(twelve)["branch"] == ("instead",)
    six, twelve = _body_links("Conqueror's Pledge")
    assert _body_facts(six) == {**legacy.NO_BODY_TERMS, "branch": ("instead",)}
    assert _body_facts(twelve) == {
        **legacy.NO_BODY_TERMS,
        "conditional": True,
        "own_condition": True,
        "branch": ("instead",),
    }


#: The rows that ADD a fact the record does not give (the other tables' L48:
#: a trigger's event written as a condition, the owner's G48), with the
#: value they give it; every other row turns a fact back to no term.
ADDED = {"L48": True}


@pytest.mark.parametrize(
    ("flag", "name", "k", "fact", "without"),
    [
        # (the row, card, which of its body links, the fact the row turns, its
        # value with the row removed alone, written from the card's text; with
        # the whole table every fact is no term)
        # "Destroy target artifact. If you controlled that artifact, create
        # three 1/1 red Phyrexian Goblin creature tokens." (a check that the
        # target was the controller's own: the check's filter's controller)
        ("L1z", "Gleeful Demolition", 0, "conditional", True),
        # "Return target creature card from your graveyard to the battlefield.
        # If it's an Elf, create two 1/1 green Elf Warrior creature tokens." (a
        # card the controller picks in their own graveyard)
        ("L1z", "Return Upon the Tide", 0, "conditional", True),
        # "{T}: Put a card exiled with this artifact into its owner's
        # graveyard. If it's a land card, create a Treasure token. If it's a
        # nonland card, create a 2/2 black Rogue creature token." (an
        # "otherwise" whose arm also carries the second "if" as a condition)
        ("L1cn", "Currency Converter", 0, "conditional", True),
        # (the same row holds the "otherwise" outcome too, since L1n was
        # deleted in the token count's slice 3)
        ("L1cn", "Currency Converter", 0, "branch", ("otherwise",)),
        # "Whenever another nontoken creature you control dies, exile it. If
        # you do, create a token that's a copy of that creature" (a mandatory
        # move of a card out of a graveyard, held by the coordinator's
        # G105)
        ("L1eg", "Hofri Ghostforge", 0, "conditional", True),
        # "Whenever another nontoken creature you control dies, exile Liliana,
        # Heretical Healer, then return her to the battlefield transformed
        # under her owner's control. If you do, create a 2/2 black Zombie
        # creature token."
        ("L1v", "Liliana, Heretical Healer", 0, "conditional", True),
        # "At the beginning of your end step, exile up to one target creature
        # card from an opponent's graveyard. If you do, create a token that's a
        # copy of this creature."
        ("L1x", "Uchuulon", 0, "conditional", True),
        # "If it's a permanent card, you may put it onto the battlefield under
        # your control. If you don't, create a 1/1 blue Fish creature token."
        ("L1y", "Fishing Gear", 0, "conditional", True),
        # "you may pay {1}{G} if this permanent is attached to a creature you
        # control. If you do, create a token that's a copy of that creature.
        # If you didn't create a token this way, create a 1/1 green Insect
        # creature token." (the Insect's one open condition is the payment's,
        # carried from the first clause)
        ("L1aa", "Springheart Nantuko", 0, "conditional", True),
        # "Counter target spell unless its controller pays {1}. You create a
        # 1/1 colorless Eldrazi Scion creature token."
        ("L1t", "Abstruse Interference", 0, "opponent_decides", True),
        # "create a 1/1 blue Wizard creature token with "{1}, Sacrifice this
        # token: Counter target noncreature spell unless its controller pays
        # {1}.""
        ("L1u", "Mage's Attendant", 0, "opponent_decides", True),
        # "create a tapped and attacking token that's a copy of another target
        # attacking creature. If that creature is a Kraken, Leviathan,
        # Octopus, or Serpent, create two of those tokens instead." (an
        # "instead" whose condition L1z reads as none)
        (
            "L1lz",
            "Runo Stromkirk // Krothuss, Lord of the Deep",
            1,
            "branch",
            ("instead",),
        ),
        # "If it's a permanent card, you may put it onto the battlefield under
        # your control. If you don't, create a 1/1 blue Fish creature token."
        ("L1my", "Fishing Gear", 0, "branch", ("if_not",)),
        # "flip a coin until you lose a flip. For each flip you won, create a
        # token that's a copy of that creature." (a flip the record holds no
        # share for, held by the coordinator's G102)
        ("L1pn", "Mirror March", 0, "branch", ("flip",)),
        # "When this creature dies during combat, create four 1/1 green Dog
        # creature tokens." (L48 ADDS the condition the record does not
        # place: with the table, the event's qualifier is one; without it,
        # none, :data:`ADDED`)
        ("L48", "Mongrel Pack", 0, "conditional", False),
    ],
)
def test_each_body_row_turns_a_real_card(flag, name, k, fact, without):
    """With the whole table the fact is no term, what the token count reads
    (or, for a row that adds a fact, the value it adds); with the row removed
    alone it is the record's."""
    rest = tuple(d for d in legacy.BODY if d.flag != flag)
    full = ADDED.get(flag, legacy.NO_BODY_TERMS[fact])
    assert _body_facts(_body_links(name)[k])[fact] == full
    assert _body_facts(_body_links(name, rest)[k])[fact] == without


def test_every_body_row_has_a_real_card():
    """Every row has a card above."""
    params = next(
        m
        for m in test_each_body_row_turns_a_real_card.pytestmark
        if m.name == "parametrize"
    )
    assert {row[0] for row in params.args[1]} == {d.flag for d in legacy.BODY}


@pytest.mark.parametrize(
    ("name", "k", "fact", "shown"),
    [
        # (card, which of its body links, the fact, its value with the table
        # as it stands: the rows that turned it back to none, L1i, L1k, L1m
        # and L1r, were deleted in the token count's slice 0, since the token
        # count reads none of them for a value, and the later slices' rows as
        # each reads its fact, written from the card's text)
        # "Whenever one or more +1/+1 counters are put on this creature, you may
        # create a 4/4 green Beast creature token." (a "you may" of the
        # controller's: a fact no number reads for a value)
        ("Herd Baloth", 0, "optional", True),
        # "Whenever you attack, you may sacrifice another creature. When you do,
        # choose two — • Create two 1/1 red and white Soldier creature tokens"
        # (the creature given up as it resolves: priced by supply)
        ("Caesar, Legion's Emperor", 0, "sacrifices", 1),
        # "you may cast a spell with lesser mana value that shares a card type
        # with it from your hand without paying its mana cost. If you don't,
        # create First Mate Ragavan" (after the controller's own free option:
        # the better arm)
        ("Baral and Kari Zev", 0, "branch", ("if_not",)),
        # "For each player, choose friend or foe. Each friend creates a token
        # that's a copy of a creature they control." (the controller's own
        # choice of label: the best)
        ("Zndrsplt's Judgment", 0, "branch", ("labels",)),
        # "If this spell was cast from a graveyard, create ten of those tokens
        # instead." (a cast elsewhere: L1j was deleted in the token count's
        # slice 1, and the number reads it as never, the cast counted being
        # from the hand)
        ("Increasing Devotion", 1, "cast_elsewhere", True),
        # "If this spell was kicked, create twelve of those tokens instead."
        # (an "instead": L1l was deleted in the token count's slice 3, the arm
        # its condition gives at the value and the one it replaces at the rest)
        ("Conqueror's Pledge", 1, "branch", ("instead",)),
        # "Otherwise, create one of those tokens." (an "otherwise": L1n was
        # deleted in the token count's slice 3)
        ("Brood Birthing", 1, "branch", ("otherwise",)),
        # a die's row, a coin flip and a mode chosen at random (L1o, L1p and
        # L1q, deleted in the token count's slice 3): "roll a d20. 1—9 |
        # Create a 1/1 red Goblin creature token."
        ("Swarming Goblins", 0, "branch", ("die",)),
        # "Flip a coin. If you win the flip, create a 5/5 colorless Djinn
        # artifact creature token with flying."
        ("Bottle of Suleiman", 0, "branch", ("flip",)),
        # "Whenever Cult of Skaro attacks, choose one at random — (…) Sec —
        # Create a 3/3 black Dalek artifact creature token with menace."
        ("Cult of Skaro", 0, "branch", ("random",)),
        # "{1}{W}: Create a 4/4 white Angel creature token with flying. Activate
        # only if this enchantment has four or more quest counters on it." (an
        # activation restriction on a state, G52: L1b was deleted in the token
        # count's slice 1)
        ("Luminarch Ascension", 0, "conditional", True),
        # the small "if you do" rows, deleted in the token count's slice 1
        # (G54, ONE-VALUE, COST): "At the beginning of your end step, sacrifice
        # a non-Demon creature. If you do, create a token that's a copy of this
        # creature." (L1e: a sacrifice naming a quality)
        ("Dreadfeast Demon", 0, "conditional", True),
        # "Whenever equipped creature attacks, defending player sacrifices a
        # creature of their choice. If they do, you create a Walker token."
        # (L1w: whether they have one, a state of the game)
        ("Gisa's Favorite Shovel", 0, "conditional", True),
        # "you may look at the top card of your library. If it shares a creature
        # type with this creature, you may reveal it. If you do, create a 2/2
        # green Wolf creature token." (L1f: an option under a condition)
        ("Wolf-Skull Shaman", 0, "conditional", True),
        # "{T}: You get {E}, then you may pay one or more {E}. If you do, create
        # an X/X black Aetherborn creature token" (L1g: an option phase could
        # not parse)
        ("Aether Refinery", 0, "conditional", True),
        # the condition rows, deleted in the token count's slice 2 (ONE-VALUE,
        # COST): "At the beginning of each end step, if you gained 4 or more
        # life this turn, create a 4/4 white Angel creature token with
        # flying." (L1a: a trigger at every player's step)
        ("Angelic Accord", 0, "conditional", True),
        # "At the beginning of combat on your turn, if you control your
        # commander, create two 1/1 red Goblin creature tokens." (L1c)
        ("Siege-Gang Lieutenant", 0, "conditional", True),
        # "Whenever this creature attacks, you may pay {E}{E}. If you do,
        # create a 1/1 colorless Servo artifact creature token." (L1d: a
        # payment the board does not price)
        ("Aether Chaser", 0, "conditional", True),
        # "If a nontoken creature an opponent controls would die, exile it
        # instead. When you do, you may pay {2}. If you do, create a 1/1 black
        # and green Pest creature token" (L1d: the "when you do" after the
        # mandatory replacement is no condition, G47: a payment is left)
        ("Valentin, Dean of the Vein", 0, "conditional", True),
        # "they may tap that permanent. If they don't, you create a 1/1 white
        # Vampire creature token with lifelink." (L1h: another player's
        # decision)
        ("Charismatic Conqueror", 0, "opponent_decides", True),
        # "Destroy target artifact or enchantment. If its mana value is 2 or
        # less, create a 1/1 black and green Pest creature token" (a quality
        # of an opposing target, the one value by the coordinator's G100)
        ("Containment Breach", 0, "conditional", True),
        # "If X is 5 or more, create a token that's a copy of that creature."
        # (the X its caster pays, the link's own fact, ``BodyLink.x_needed``,
        # never a condition: G100)
        ("Blue Sun's Twilight", 0, "conditional", False),
    ],
)
def test_the_body_facts_the_token_count_shows(name, k, fact, shown):
    """The facts the deleted rows turned back to none show on the link with
    the table as it stands, the record's as with no table."""
    assert _body_facts(_body_links(name)[k])[fact] == shown
    assert _body_facts(_body_links(name, ())[k])[fact] == shown


def test_the_outcome_kinds_the_body_rows_turn_back():
    """Since the token count's slice 3 every kind of exclusive outcome the
    record writes (``terms.OutcomeKind``) shows on a body link: its slice 0
    deleted L1r, L1s and L1m (a label, an "if you win", an "if you don't"),
    its slice 3 L1l, L1n, L1o, L1p and L1q (an "instead", an "otherwise", a
    die's row, a coin flip, a mode chosen at random), each weighed as the
    removal and mana numbers weigh it. Three split rows keep one shape off: a
    coin flip the record holds no share for (L1pn, the coordinator's G102),
    an "if you don't" on L1y's links (L1my), an "instead" on L1z's (L1lz).
    No body link of the bulk sits in a vote. Machinery: the coin flip of
    "Flip a coin. If you win the flip, create a 5/5 colorless Djinn artifact
    creature token with flying." (Bottle of Suleiman) is read as each kind in
    turn, and as a flip with no share."""
    tree = trees_for(test_card("Bottle of Suleiman"))[0]
    ((unit, node),) = [
        (unit, node)
        for unit in tree.units
        for _c, node in deaths.instructions(unit.effects)
        if deaths.makes_creature_tokens(tree, unit, node)
    ]
    found = tm.site(tree, node)
    assert found is not None
    (flip,) = found.record.outcome
    for kind, share, shown in [
        *((k, flip.share, True) for k in typing.get_args(tm.OutcomeKind)),
        ("flip", None, False),
    ]:
        record = dataclasses.replace(
            found.record,
            outcome=(dataclasses.replace(flip, kind=kind, share=share),),
        )
        read = legacy.BodyRead(
            dataclasses.replace(found, record=record), unit, unit.node, node
        )
        assert legacy.branches(read.site), kind
        got = legacy.body_facts(read, share="you")["branch"]
        assert got == (legacy.branches(read.site) if shown else ()), kind


def _body_neither(name: str, deleted: frozenset[str]) -> list[tuple[int, str]]:
    """The facts of a card's body links that, with the rows ``deleted``, are
    neither the token count's reading (the whole table) nor the record's (an
    empty table): (link, fact)."""
    full = _body_links(name)
    empty = _body_links(name, ())
    gone = _body_links(name, tuple(d for d in legacy.BODY if d.flag not in deleted))
    assert len(full) == len(empty) == len(gone)
    return [
        (k, fact)
        for k, (a, b, c) in enumerate(
            zip(
                *(map(_body_facts, links) for links in (full, empty, gone)), strict=True
            )
        )
        for fact in a
        if c[fact] not in (a[fact], b[fact])
    ]


def test_the_body_rows_each_row_is_deleted_with():
    """L1y is deleted with L1my (its "if you don't" outcome), L1z with L1lz
    (the "instead" its check gives: "If that creature is a Kraken, Leviathan,
    Octopus, or Serpent, create two of those tokens instead." — Krothuss,
    Lord of the Deep: L1lz deleted alone leaves the record's outcome beside
    L1z's condition read as none). The pairs the
    condition rows made went with them in the token count's slice 2 (L1d and
    L48 with L1c, L1c with L1z): no row alone now gives a fact neither the
    whole table nor the empty one gives on the cards that showed them. "3+ |
    At the beginning of combat on your turn, create a 2/1 red Klingon Warrior
    creature token with haste." (D-7 Battle Cruiser): L48 deleted alone
    leaves the station tier the record places on the granting static, one
    condition as before. "Then if the gift was promised and that creature
    isn't legendary, create a token that's a copy of that creature" (Coiling
    Rebirth): L1z deleted alone leaves the record's two conditions. "if a
    creature died this turn, you may pay {1}. If you do, create" (Death-Priest
    of Myrkul): the record's own. "If it's a nonland card, create a 2/2 black
    Rogue creature token." (Currency Converter): L1cn deleted alone leaves
    the record's condition and outcome."""
    assert {d.flag: d.delete_with for d in legacy.BODY if d.delete_with} == {
        "L1y": ("L1my",),
        "L1z": ("L1lz",),
    }
    for name in (
        "D-7 Battle Cruiser",
        "Coiling Rebirth",
        "Death-Priest of Myrkul",
        "Currency Converter",
        "Runo Stromkirk // Krothuss, Lord of the Deep",
    ):
        for dep in legacy.BODY:
            closure = legacy.deleted_with(dep.flag, legacy.BODY)
            assert _body_neither(name, closure) == [], (name, dep.flag)


def test_the_body_table_turns_only_the_token_links():
    """A row of ``legacy.BODY`` turns no leave, card-draw or mana link, and a
    row of another table no body link: "Draw a card and create a 1/1 white
    Rabbit creature token. Then each opponent may draw a card and create a 1/1
    white Rabbit creature token." (Tempt with Bunnies) and Caesar, Legion's
    Emperor's "Create two 1/1 red and white Soldier creature tokens" beside
    "You draw a card" have links of two families."""
    for name in ("Tempt with Bunnies", "Caesar, Legion's Emperor"):
        full = _family_links(name)
        assert full["tokens"]
        assert full["card draw"]
        for table, own in (
            ("BODY", "tokens"),
            ("DEATH", "removal"),
            ("DRAW", "card draw"),
            ("MANA", "mana"),
            ("USES", ""),
        ):
            empty = _family_links(name, **{table: ()})
            for family, links in full.items():
                if family != own and (table != "USES" or family == "tokens"):
                    assert empty[family] == links, (name, table, family)


def test_every_body_link_of_the_snapshot_has_a_record():
    """Every instruction a body link is built from has a record at its key
    (``terms.site``): a body link with none raises ``LookupError``
    (``bodies._record_facts``, the owner's ruling G50), which nothing on the
    tuner's path catches. None on the whole bulk (3,063 body links,
    ``impact/terms-5-tokens/probe.py``); this walks the test snapshot. With
    the whole table a body link reads no outcome but those whose rows the
    token count's slices deleted (a label, an "if you win", an "if you
    don't" in its slice 0; an "instead", an "otherwise", a die's row, a
    coin flip and a mode chosen at random in its slice 3, a coin flip the
    record holds no share for kept off by L1pn), another player's decision only where the record reads one with
    no table (L1h, deleted in its slice 2), and a condition only where the
    record reads one with no table (the rows its slices 1 and 2 deleted: an
    activation restriction, the small "if you do" rows, the condition rows)
    or where the one row that adds a fact, L48, holds (:data:`ADDED`)."""
    no_added = tuple(d for d in legacy.BODY if d.flag not in ADDED)
    seen = 0
    for card in snapshot_records():
        for tree in trees_for(card):
            for unit in tree.units:
                for _c, node in deaths.instructions(unit.effects):
                    if deaths.makes_creature_tokens(tree, unit, node):
                        assert tm.site(tree, node) is not None, card["name"]
                        seen += 1
            full = bodies.body_links(tree)
            saved = legacy.BODY
            try:
                legacy.BODY = ()
                empty = bodies.body_links(tree)
                legacy.BODY = no_added
                unadded = bodies.body_links(tree)
            finally:
                legacy.BODY = saved
            for link, bare, was in zip(full, empty, unadded, strict=True):
                facts = _body_facts(link)
                assert all(
                    b.share is not None for b in link.branch if b.kind == "flip"
                ), card["name"]
                assert facts["opponent_decides"] in (
                    False,
                    bare.opponent_decides,
                ), card["name"]
                assert (
                    facts["conditional"] in (False, bare.conditional)
                    or was.conditional != facts["conditional"]
                ), card["name"]
                # a row that drops one of two conditions (L1z) can leave the
                # controller's own alone: own_condition, a fact no number
                # reads, only ever beside a condition
                assert facts["conditional"] or not facts["own_condition"], card["name"]
    assert seen > 0
