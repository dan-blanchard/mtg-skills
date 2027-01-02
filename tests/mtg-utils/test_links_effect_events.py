"""The generic events family (ADR-0070's amendment "the quick pass: the generic events
family"; the owner's decision 82): the effects no family reads, counted as events per
seen copy, QUICK PASS, on real cards through the public entry on the real boards.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/quick-pass/events/hand.py``
(``hand.txt``): each effect rebuilt as a sister mill-shaped link on the unit read from
the oracle text, its uses from the shared machinery, times the printed count, the
condition value where the ability states one, one player.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import pathlib
from dataclasses import dataclass, replace

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import effect_events as ev
from mtg_utils._analysis.links import effect_events_impact as ei
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils.testkit import test_card

# (the kinds' reading; a card's own count is ``test_links_own_door.py``'s)
LIMITED = im.LIMITED
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]
BOARDS = (LIMITED, BRAWL, COMMANDER)


def _parts(name: str, board: im.Board) -> dict[tuple[str, str], float]:
    return dict(ei.events(test_card(name), board).parts)


# (card, (effect, side), limited, brawl, commander): hand.txt
HAND = [
    ("Part the Waterveil", ("ExtraTurn", "yours"), 0.657830, 0.433305, 0.566602),
    ("Full Throttle", ("AdditionalPhase", "yours"), 1.315660, 0.866609, 1.133205),
    # both extra combats untap the creatures that attacked: 1.83 at six mana and later on
    # limited, as many more on the other boards as you have more creatures there
    ("Full Throttle", ("Untap", "yours"), 2.402337, 1.441007, 2.723002),
    (
        "Staff of Compleation",
        ("Proliferate", "yours"),
        0.851786,
        0.725785,
        0.927963,
    ),  # from the code
    (
        "Formidable Speaker",
        ("Untap", "yours"),
        0.506415,
        0.506219,
        0.480732,
    ),  # from the code
    ("Final Act", ("LoseAllPlayerCounters", "theirs"), 0.657830, 0.433300, 1.699810),
    (
        "Fear of Missing Out",
        ("AdditionalPhase", "yours"),
        0.270065,
        0.244511,
        0.250780,
    ),  # from the code
]


@pytest.mark.parametrize(("name", "part", "lim", "bra", "com"), HAND)
def test_the_hand_values(name, part, lim, bra, com):
    for board, want in zip(BOARDS, (lim, bra, com), strict=True):
        got = _parts(name, board)[part]
        assert want * 0.9999 < got < want * 1.0001, (name, part, board.name, got)


# invariant: the kinds' reading, which no card's own count moves
def test_the_count_and_the_side():
    """Full Throttle's two combats each untap every creature that attacked; Final Act's
    counters removed are each opponent's, never yours, and the opponents' part
    counts every opponent (the hand value above, 1.6998 on Commander's three)."""
    got = _parts("Full Throttle", LIMITED)
    attacked = got[("Untap", "yours")] / got[("AdditionalPhase", "yours")]
    assert 1.7 < attacked < 2
    final = _parts("Final Act", COMMANDER)
    assert ("LoseAllPlayerCounters", "yours") not in final
    assert final[("LoseAllPlayerCounters", "theirs")] > 0
    assert ei.GROUP_TAPPED in ei.events(test_card("Full Throttle"), LIMITED).words
    speaker = ev.card_effect_event_links(test_card("Formidable Speaker"))
    assert [(lk.verb, lk.delivery) for lk in speaker] == [("Untap", "activated")]


# invariant: the kinds' reading, which no card's own count moves
def test_a_condition_is_lifted_and_read_at_the_condition_value():
    link = next(
        lk
        for lk in fm.effect_event_links(test_card("Fear of Missing Out"))
        if lk.verb == "AdditionalPhase"
    )
    assert link.conditional
    plain = ei.link_events(
        test_card("Fear of Missing Out"), replace(link, conditional=False), LIMITED
    )
    got = ei.link_events(test_card("Fear of Missing Out"), link, LIMITED)
    assert got.yours < plain.yours
    assert not any(w.startswith(ei.COUNTED_ONCE) for w in got.words)


# invariant: a side the reads cannot place stays unread
def test_an_unread_side_is_left_with_its_word():
    got = ei.events(test_card("Mirrorwing Dragon"), LIMITED)
    assert got.parts == ()
    assert (ei.UNREAD_SIDE, "CopySpell") in got.left


def test_what_is_never_read_here():
    """A permanent's line typed as a spell's effect (a static by the rules) and a
    kind the table leaves out make no link; an untap of the card itself does."""
    assert ev.card_effect_event_links(test_card("Frenzied Baloth")) == ()
    staff = ev.card_effect_event_links(test_card("Staff of Compleation"))
    assert sorted(lk.verb for lk in staff) == ["Proliferate", "SetTapState/Untap"]


def test_a_unit_another_family_reads_is_not_read_here():
    """The class test: a unit with a link of another family (a mill's, a tap's, a
    blink's) never holds an events link, whatever IN kind it types."""
    for name in (
        "Jace, Vryn's Prodigy // Jace, Telepath Unbound",
        "Tractor Beam",
        "Westvale Abbey // Ormendahl, Profane Prince",
    ):
        card = test_card(name)
        row = fm.card_row(card)
        read = {
            f"{u['face']}|{u['unit']}"
            for u in row["units"]
            if any(lk["family"] != fm.EFFECT_EVENTS for lk in u["links"])
        }
        assert read
        assert not any(lk.unit in read for lk in fm.effect_event_links(card)), name


# invariant: the kinds' reading, which no card's own count moves
def test_the_class_test_reads_itself_once():
    """A spell that can't be countered keeps a part of each of its own numbers
    (the protection number reads every family, this one among them): the class
    test inside it reads no events, so the row is built once, with no loop."""
    card = test_card("Emrakul, the Aeons Torn")
    (link,) = fm.effect_event_links(card)
    assert link.verb == "ExtraTurn"
    got = _parts("Emrakul, the Aeons Torn", LIMITED)[("ExtraTurn", "yours")]
    assert got == pytest.approx(ei.link_events(card, link, LIMITED).yours)
    assert got > 0


@dataclass(frozen=True)
class _Fake:
    unit: str
    verb: str = "fake"


# invariant: the kinds' reading, which no card's own count moves
def test_a_later_family_takes_its_unit_away(monkeypatch):
    """A family added to the registry with a link on the unit: the events part
    goes by itself (no list of kinds to change)."""
    card = test_card("Part the Waterveil")
    assert _parts("Part the Waterveil", LIMITED)
    fake = fm.Family(
        "fake",
        built=lambda c, _s: (
            (_Fake("Part the Waterveil|0"),)
            if c["name"] == "Part the Waterveil"
            else ()
        ),
    )
    monkeypatch.setattr(fm, "FAMILIES", (*fm.FAMILIES, fake))
    assert fm.effect_event_links(card) == ()
    assert ei.events(card, LIMITED).parts == ()


def test_the_unit_is_covered_quick_pass():
    abilities = ac.classify(fm.card_row(test_card("Part the Waterveil")))
    unit = next(a for a in abilities if a.unit == 0)
    assert (unit.cls, unit.input) == (ac.A, ac.QUICK)
    assert fm.EFFECT_EVENTS in unit.families


def test_a_static_no_family_reads_keeps_its_word():
    abilities = ac.classify(fm.card_row(test_card("Enchanted Evening")))
    assert any(
        a.cls == ac.E and a.sub == ac.STATIC_NO_FAMILY and a.group.startswith("static:")
        for a in abilities
    )


def test_the_table_names_each_kind_once_with_a_why():
    path = pathlib.Path(inspect.getfile(ev)).parents[2] / "data/effect_events.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    assert not set(table["in"]) & set(table["out"])
    assert not set(table["unsized"]) & (set(table["in"]) | set(table["out"]))
    assert set(table["resolution"]) <= set(table["in"])
    for block in ("in", "out", "unsized", "resolution"):
        assert all(table[block].values()), block
    assert ev.UNTAP in table["in"]


#: sha256 of data/effect_events.json (the review's T1: the table is pinned as the
#: other inputs are; a change to a kind is a deliberate edit of this line)
TABLE_SHA256 = "f7a8a1ccf6f5225363e9fd884b14cacae874b610da2530f72d20348fe6b4f51b"


def test_the_table_is_pinned():
    path = pathlib.Path(inspect.getfile(ev)).parents[2] / "data/effect_events.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == TABLE_SHA256


@pytest.mark.parametrize("module", [ev, ei])
def test_the_code_holds_no_input_number_of_its_own(module):
    tree = ast.parse(inspect.getsource(module))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads the
    number and the links for the coverage row and the value readout."""
    root = pathlib.Path(inspect.getfile(ei)).parents[2]

    def readers(module: str) -> list[str]:
        imports = (f"import {module} as ", f"links.{module} import")
        return sorted(
            str(path.relative_to(root))
            for path in root.rglob("*.py")
            if path.name != f"{module}.py"
            and any(word in path.read_text(encoding="utf-8") for word in imports)
        )

    # learned.py: the uses alone of an ability whose parked clause the ledger reads
    # cost_impact.py: how often a hideaway's card is played, no figure of this number
    assert readers("effect_events_impact") == [
        # the word of a win that is won already, no figure
        "_analysis/links/ability_classes.py",
        # the uses alone of an ability that taps its own card, which then is not crewed
        "_analysis/links/body_presence.py",
        "_analysis/links/cost_impact.py",
        # the uses alone of an ability whose named creature has to hit
        "_analysis/links/draw_impact.py",
        "_analysis/links/families.py",
        "_analysis/links/fed.py",  # a card's own makers' uses
        "_analysis/links/learned.py",
        "_analysis/links/paid.py",  # the uses alone of what protects its own card
        "_analysis/links/prices.py",  # the uses alone of a line that asks a price
        # the uses alone of an ability whose modes are each taken once in a game
        "_analysis/links/taken_together.py",
        "_analysis/links/token_counts.py",  # the uses alone of a line that makes a Food
    ]
    # answers.py: the table alone (who answers for an effect: the meter's)
    assert (
        readers("effect_events")
        == [
            "_analysis/links/answers.py",
            "_analysis/links/effect_events_impact.py",
            "_analysis/links/errs.py",  # the word of a counter given to an opponent's creature
            # faces.py: when a line prepares its card, no figure of this number
            "_analysis/links/faces.py",
            "_analysis/links/families.py",
            # how often a step puts its counter on (``plain_use``), no figure of this number
            "_analysis/links/nth_event.py",
            "_analysis/links/paid.py",  # the word of an ability that taps its own card
        ]
    )


# ── the fixes of the review (fix round 1; the owner's ruling G322) ─────────────────


def _link(name: str, verb: str, side: str | None = None) -> ev.EffectEventLink:
    return next(
        lk
        for lk in ev.card_effect_event_links(test_card(name))
        if lk.verb == verb and (side is None or lk.side == side)
    )


def _word(name: str, verb: str) -> str:
    link = _link(name, verb)
    return ei.link_events(test_card(name), link, LIMITED).word


@pytest.mark.parametrize(
    ("name", "verb", "how_many", "word"),
    [
        # F1 (G322.1): a repeat by a count, by X, by each heads reads unsized
        ("Echo Storm", "CopySpell", ev.COUNTED, ei.COUNTED_AMOUNT),
        # the X its own cost asks is read (p2-effects-2): no word
        ("Expansion Algorithm", "Proliferate", ev.X_AMOUNT, ""),
        ("Ral Zarek", "ExtraTurn", ev.COUNTED, ei.COUNTED_AMOUNT),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_a_repeat_by_a_count_is_counted_not_one(name, verb, how_many, word):
    link = _link(name, verb)
    assert (link.count, link.how_many) == (None, how_many)
    assert _word(name, verb) == word
    assert fm.effect_event_links(test_card(name))


# invariant: true on the base on purpose, the slice must not break it
def test_a_flip_of_one_coin_and_its_own_part_stay_read():
    """Ral Zarek's flip itself is one event a use; only the instruction an outcome
    repeats by the heads is counted."""
    assert _link("Ral Zarek", "FlipCoins").count == 1
    assert not any(
        lk.whole for lk in ev.card_effect_event_links(test_card("Mana Crypt"))
    )
    assert fm.effect_event_links(test_card("Mana Crypt")) == ()


@pytest.mark.parametrize("name", ["Mana Crypt", "Council's Judgment"])
def test_a_unit_is_read_whole_through_its_nested_instructions(name):
    """F2 (G322.2): the coin flip's lost-flip damage and the vote's exile are under
    the IN kind; one unread instruction keeps the unit open, so no events part and
    no cover by it."""
    card = test_card(name)
    assert fm.effect_event_links(card) == ()
    abilities = ac.classify(fm.card_row(card))
    assert not any(fm.EFFECT_EVENTS in a.families and a.cls == ac.A for a in abilities)


@pytest.mark.parametrize(
    "name", ["Drix Interlacer", "The Millennium Calendar", "Grave Expectations"]
)
def test_fuel_and_a_conjured_card_are_not_events(name):
    """F3 and F5: intensify and a card's own counters multiplied are fuel for its own
    ability (decision 84); a heist is the draws family's kind (G312.6)."""
    assert ev.card_effect_event_links(test_card(name)) == ()


def test_an_emblem_of_no_maximum_hand_size_is_the_no_value_key():
    """F4: decision 85's key, not an events part."""
    card = test_card("Choice of Fortunes")
    assert fm.effect_event_links(card) == ()
    abilities = ac.classify(fm.card_row(card))
    unit = next(a for a in abilities if a.unit == 1)
    assert (unit.cls, unit.sub) == (ac.W, "N15 no maximum hand size")  # learned


# invariant: the kinds' reading, which no card's own count moves
def test_a_meld_is_one_event_at_the_other_card_s_chance():
    """CR 713.1a's counterpart is the deck's other card, seen as seldom as a second
    copy (packet effects-2; before: unsized); once a game, on a land that waits for six
    lands less than .029."""
    card = test_card("Hanweir Battlements")
    got = ei.events(card, LIMITED)
    ((key, melds),) = got.parts
    assert key == ("Meld", "yours")
    assert ei.COUNTERPART in got.words
    assert 0 < melds < LIMITED.second_copy_seen


@pytest.mark.parametrize(
    ("name", "verb", "side", "one"),
    [
        ("Orim's Chant", "AddRestriction", "target_player", True),
        ("Silence", "AddRestriction", "theirs", False),
        ("Replication Technique", "CopySpell", "theirs", True),
        ("Wild Slash", "AddRestriction", "theirs", True),
        ("Stigma Lasher", "GenericEffect/AddStaticMode", "", False),
        ("Mirrorwing Dragon", "CopySpell", "", False),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_an_effect_on_a_player_takes_its_side_from_the_typed_player(
    name, verb, side, one
):
    """F6 (G322.6): a restriction on a target player or your opponents, the demonstrate
    copy the chosen opponent makes; where the tree names no player the side is
    unread, with its word."""
    link = next(
        lk
        for lk in ev.card_effect_event_links(test_card(name))
        if lk.verb == verb and lk.side == side
    )
    assert link.one_player is one
    if not side:
        assert _word(name, verb) == ei.UNREAD_SIDE


def test_a_count_of_counters_is_one_event_a_resolution():
    """G322.7: Way of the Cryomancer empowers Jace with five counters; one event a
    use, not five."""
    link = _link("Way of the Cryomancer", "EmpowerJace")
    assert (link.count, link.how_many) == (1, ev.FIXED)


@pytest.mark.parametrize(
    ("name", "verb", "each"),
    [
        # "Two target creatures you control ... can't be blocked this turn"
        ("Secret Tunnel", "GenericEffect/AddStaticMode", 2),
        # "that player gets two poison counters": the tenth loses the game (CR 122.1f)
        ("Fynn, the Fangbearer", "GivePlayerCounter", 2),
        # "put three stun counters on it": three untaps it does not get (CR 122.1d)
        ("Ambling Stormshell", "PutCounter/stun", 3),
    ],
)
def test_a_use_is_as_many_events_as_its_record_says(name, verb, each):
    """Each target an effect takes, each counter a player gets, by the record's own
    number: ``each`` times the uses its line's own logged count holds."""
    from mtg_utils._analysis.links.impact import LIMITED

    link = _link(name, verb)
    assert (link.count, link.how_many) == (each, ev.FIXED)
    card = test_card(name)
    once = ei.link_events(card, replace(link, count=1), LIMITED)
    got = ei.link_events(card, link, LIMITED)
    assert once.yours + once.theirs > 0
    assert got.yours + got.theirs == pytest.approx(each * (once.yours + once.theirs))


@pytest.mark.parametrize("name", ["Lion Sash", "Rabbit Battery"])
def test_reconfigures_unattach_half_is_not_read(name):
    """G322.8: one keyword (CR 702.151a), the boosts family holds its word on the
    attach half."""
    assert ev.card_effect_event_links(test_card(name))
    assert fm.effect_event_links(test_card(name)) == ()
