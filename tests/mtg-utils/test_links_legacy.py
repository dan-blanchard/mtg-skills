"""The legacy departures of card draw (``links.legacy``, terms slice 2).

The card-draw links read their condition, option, decider and resolving-cost
facts off the terms record; every place card draw's reading departs from the
record is one named row of ``legacy.DRAW``, but for the two the legacy
docstring names (a search's branch from its deciding put, an activation
cost's ``sacrifices``). These tests pin the table's shape,
that every card-draw link is read at a record, and, for each row, a real card
whose link the row alone turns (the row removed, the fact is the record's).
The pool-wide proofs (every fact byte-identical to the reading before slice 2,
the table exhaustive against the literal views) are saved scripts:
``impact/terms-2-fix1/shadow.py``.
"""

from __future__ import annotations

import dataclasses
import re

import pytest

from mtg_utils._analysis.links import draws, legacy
from mtg_utils._analysis.links import terms as tm
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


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
    """Seven rows cannot be deleted without a wrong answer by the card's text
    until a gap in the record or the link's key is fixed (each names it); the
    rest can be deleted once they are ruled on."""
    assert {dep.flag for dep in legacy.DRAW if dep.blocked_by} == {
        "L12b",
        "L19",
        "L19b",
        "L20",
        "L25b",
        "L28",
        "L45b",
    }


def test_an_empty_table_reads_the_record_alone():
    """With no row, each fact is the record's view (Curse of Chaos's draw:
    "that attacking player may discard a card. If the player does, they draw a
    card" waits on an option the record gives each player, so it is no own
    condition, and it is another player's decision)."""
    (link,) = [link for link in _links("Curse of Chaos", ()) if link.verb == "Draw"]
    tree = trees_for(test_card("Curse of Chaos"))[0]
    key = tm.TermsKey(tree.name, "trigger", 0, ("execute", "sub_ability", "effect"))
    found = tm._site(tree, tm.terms(tree), key)
    assert link.conditional is tm.conditional(found) is True
    assert link.own_condition is tm.own_condition(found) is False
    assert link.opponent_decides is tm.decided(found) is True


@pytest.mark.parametrize(
    ("flag", "name", "verb", "field", "with_row", "without"),
    [
        # (flag, card, the link's verb, the field, its value with the table, its
        # value with that row alone removed). Each card's text is its oracle text
        # (``scryfall-lookup``); each value the fact card draw read before slice 2
        # (with) and the record's view (without).
        # "As this enchantment enters, choose Khans or Dragons. • Khans — At the
        # beginning of your upkeep, exile the top card of your library. Until end
        # of turn, you may play that card.": the label chosen is an own condition
        ("L12", "Outpost Siege", "GrantCastingPermission", "conditional", True, False),
        # "Whenever you choose a creature as your Ring-bearer, you may pay 2
        # life. If you do, draw a card.": the Ring-bearer chosen is a condition,
        # not the controller's own
        ("L12b", "Call of the Ring", "Draw", "own_condition", False, True),
        # "As long as Tandem Lookout is paired with another creature, each of
        # those creatures has 'Whenever this creature deals damage to an
        # opponent, draw a card.'": the granted trigger read apart from the "as
        # long as"
        ("L27", "Tandem Lookout", "Draw", "conditional", False, True),
        # "{4}: Scry 1, then reveal the top card of your library. If it's a land
        # card, put it onto the battlefield tapped. Otherwise, draw a card.": the
        # "otherwise" arm is a branch, no condition too
        ("L5", "Thrasios, Triton Hero", "Draw", "conditional", False, True),
        # "Raid — {3}{R}{R}: Return this card from your graveyard to your hand.
        # Activate only if you attacked this turn.": never the controller's own
        ("L9b", "Repeating Barrage", "ChangeZone", "own_condition", False, True),
        # "2+ | {1}, {T}, Sacrifice a land: Draw two cards.": the station tier is
        # no activation restriction card draw reads
        ("L31", "Hearthhull, the Worldseed", "Draw", "conditional", False, True),
        # "You may put that card onto the battlefield if it's a permanent card
        # with mana value 3 or less. Otherwise, put that card into your hand."
        ("L33", "Matter Reshaper", "ChangeZone", "conditional", False, True),
        # "Whenever a player attacks with three or more creatures, you draw a
        # card.": the attackers counted read as an intervening "if"
        ("L48", "Aurelia, the Law Above", "Draw", "conditional", True, False),
        # "that attacking player may discard a card. If the player does, they draw
        # a card."
        ("L53", "Curse of Chaos", "Draw", "own_condition", True, False),
        # "Each player may discard their hand and draw five cards.": the "may"
        # carried to the draw is no other player's decision. True is the
        # record's each_player decider read against no player: blocked
        ("L25b", "Snort", "Draw", "opponent_decides", False, True),
        # "When this creature enters, each player chooses a creature type and
        # returns any number of cards of that type from their graveyard to their
        # hand.": each player's "any number" is no other player's decision
        ("L49", "Grave Sifter", "ChangeZone", "opponent_decides", False, True),
        # "Any player may have Browbeat deal 5 damage to them. If no one does,
        # target player draws three cards."
        ("L43", "Browbeat", "Draw", "opponent_decides", False, True),
        # "Whenever this creature deals combat damage to a player, you may discard
        # a card. If you do, draw a card.": the trigger's "you may" read on the
        # draw too
        ("L45", "Academy Raider", "Draw", "optional", True, False),
        # "… You may reveal a land card from among them and put it into your
        # hand.": the record's "up to", which card draw's optional never read
        ("L10", "Contagious Vorrac", "Dig", "optional", False, True),
        # "Cascade (… You may cast it without paying its mana cost. …)"
        ("L10b", "Bloodbraid Elf", "Cascade", "optional", False, True),
        # "Exploit (When this creature enters, you may sacrifice a creature.) When
        # this creature exploits a creature, you draw two cards and you lose 2
        # life."
        ("L10c", "Vulturous Aven", "Draw", "optional", False, True),
        # "Dredge 3 (If you would draw a card, you may mill three cards instead.
        # If you do, return this card from your graveyard to your hand.)"
        ("L10d", "Life from the Loam", "ChangeZone", "optional", False, True),
        # "Whenever a player casts a spell, they may pay {1}. If the player does,
        # they draw a card at the beginning of the next end step.": the casting
        # player's "may" read as the controller's on the draw
        ("L45b", "Horn of Plenty", "Draw", "optional", True, False),
        # "Gift a card (… If you do, they draw a card before its other effects.)"
        ("L19", "Peerless Recycling", "GiftDelivery", "conditional", True, False),
        # "{G}, {T}: You may play the exiled card without paying its mana cost if
        # creatures you control have total power 10 or greater."
        ("L19b", "Mosswort Bridge", "HideawayConceal", "conditional", True, False),
        # "You may play cards exiled with this enchantment as long as you
        # attacked this turn."
        (
            "L41",
            "Pick Up the Pace",
            "ExileCastPermission",
            "own_condition",
            False,
            True,
        ),
        # "Target player draws three cards. Then that player discards two cards
        # unless they discard a land card.": the unit holds an "unless" another
        # player pays
        ("L20", "Compulsive Research", "Draw", "opponent_decides", True, False),
        # "When this enchantment enters, target opponent may have you draw a card.
        # If they don't, they lose 4 life and you surveil 1.": the shared player
        # read gives the draw to the opponent's decision. False is L25's reading
        # (the clause's "may" the controller's), which L20b undoes: the record's
        # is True, as with the table (``delete_with``; the test below)
        ("L20b", "Tell Me What You See", "Draw", "opponent_decides", True, False),
        # "… If they guessed wrong, they lose life equal to the number they
        # guessed and you draw a card.": a guessed outcome the record cannot place
        ("L28", "The Toymaker's Trap", "Draw", "conditional", True, False),
        # "• You may sacrifice another creature. If you do, scry 2, then draw a
        # card.": card draw never reaches the mode's chain
        ("L54", "Lord Skitter's Butcher", "Draw", "own_condition", False, True),
    ],
)
def test_each_row_turns_a_real_card(flag, name, verb, field, with_row, without):
    """The row alone turns the fact: with the table it is card draw's reading
    before slice 2, with the row removed the record's (L20b's, the reading of
    the row it undoes: :attr:`legacy.Departure.delete_with`)."""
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
    """Six rows must be deleted with or after others: each undoes a row it
    names on some card, or a row it names (L2) reads the fact it turns."""
    assert {dep.flag: dep.delete_with for dep in legacy.DRAW if dep.delete_with} == {
        "L48": ("L27",),
        "L10": ("L2",),
        "L10c": ("L2",),
        "L45": ("L10", "L10c"),
        "L20": ("L43",),
        "L20b": ("L25",),
    }
    assert legacy.deleted_with("L45") == {"L45", "L10", "L10c", "L2"}
    assert legacy.deleted_with("L2") == {"L2"}


@pytest.mark.parametrize(
    ("flag", "name", "verb", "fact"),
    [
        # (row, card, the link's verb, the fact that row alone gives neither
        # reading's value). Each card's text is its oracle text
        # (``scryfall-lookup``).
        # "Whenever H.M.S. Bounty deals combat damage to a player, draw a
        # card." on the "8+" station line: L48 reads the event as the
        # condition L27 drops
        ("L48", "H.M.S. Bounty, Unlikely Timeship", "Draw", "conditional"),
        # "Whenever Weatherlight deals combat damage to a player, look at the
        # top five cards of your library. You may reveal a historic card from
        # among them and put it into your hand.": with L10 gone, the "up to"
        # makes the dig optional, and L2 words it
        (
            "L10",
            "Weatherlight",
            "Dig",
            "unpriced: an optional trigger (plan E35 R6)",
        ),
        # "You may exert this creature as it attacks. When you do, draw a
        # card.": with L10c gone, exert's "may" makes the draw optional, and
        # L2 words it
        (
            "L10c",
            "Watchful Naga",
            "Draw",
            "unpriced: an optional trigger (plan E35 R6)",
        ),
        # "Whenever you sacrifice a Food, you may pay {1}. If you do, look at
        # the top two cards of your library. You may reveal a permanent card
        # from among them and put it into your hand.": L45 puts back the
        # option L10 drops
        ("L45", "Trail of Crumbs", "Dig", "optional"),
        # "Whenever you exert a creature, you may discard a card. If you do,
        # draw a card.": L45 puts back the option L10c drops
        ("L45", "Battlefield Scavenger", "Draw", "optional"),
        # "Whenever a creature deals combat damage to one of your opponents,
        # its controller may pay 1 life. If they do, they draw a card.": L20
        # gives back the decision L43 takes away
        ("L20", "Gix, Yawgmoth Praetor", "Draw", "opponent_decides"),
        # "target opponent may have you draw a card": L20b gives back the
        # decision L25 takes away
        ("L20b", "Tell Me What You See", "Draw", "opponent_decides"),
    ],
)
def test_a_row_deleted_with_the_rows_it_names(flag, name, verb, fact):
    """Deleting the row alone gives a fact that is neither card draw's reading
    nor the record's; deleting it with the rows it names
    (:func:`legacy.deleted_with`) gives none, and neither does deleting any
    other row so on the same card: each row can be deleted with its named rows
    as one visible change."""
    assert (verb, fact) in _neither(name, frozenset({flag}))
    for dep in legacy.DRAW:
        assert _neither(name, legacy.deleted_with(dep.flag)) == [], dep.flag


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


def test_l25_another_players_may_on_the_clause():
    """ "Its controller may draw up to two cards at the beginning of the next
    turn's upkeep." (Arcane Denial): card draw read the clause's "may" as the
    link's own option and no other player's decision (L25)."""
    rest = tuple(dep for dep in legacy.DRAW if dep.flag != "L25")
    full = [
        link for link in _links("Arcane Denial", legacy.DRAW) if link.verb == "Draw"
    ]
    alone = [link for link in _links("Arcane Denial", rest) if link.verb == "Draw"]
    assert [link.optional for link in full] == [True, False]
    assert [link.opponent_decides for link in full] == [False, False]
    assert [link.optional for link in alone] == [False, False]
    assert [link.opponent_decides for link in alone] == [True, False]


def test_l34_a_cast_from_a_graveyard_is_a_condition_too():
    """ "If this spell was cast from a graveyard, instead search your library
    for two cards" (Increasing Ambition): card draw read the condition the
    counted cast never meets as an open one as well (L34)."""
    rest = tuple(dep for dep in legacy.DRAW if dep.flag != "L34")
    full = [
        link.own_condition
        for link in _links("Increasing Ambition", legacy.DRAW)
        if link.verb == "SearchLibrary"
    ]
    alone = [
        link.own_condition
        for link in _links("Increasing Ambition", rest)
        if link.verb == "SearchLibrary"
    ]
    assert full == [False, True]
    assert alone == [False, False]


def test_l2_an_optional_trigger_is_held_back():
    """Academy Raider's optional combat-damage trigger carries plan E35's R6
    word with the table, none without L2."""
    rest = tuple(dep for dep in legacy.DRAW if dep.flag != "L2")
    (full,) = [k for k in _links("Academy Raider", legacy.DRAW) if k.verb == "Draw"]
    (alone,) = [k for k in _links("Academy Raider", rest) if k.verb == "Draw"]
    assert legacy.R6 in full.unpriced
    assert legacy.R6 not in alone.unpriced
