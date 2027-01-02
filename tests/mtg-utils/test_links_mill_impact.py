"""The count of mills (``links/mill_impact.py``; ADR-0070's amendment "the mill
events", the owner's decision 76, the coordinator's G255): cards milled from your
library and from the opponents', per seen copy, as events in two parts never
added, a target player's mill aimed at your own beside them as information; read
on real cards through the public entry, on the real boards.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/mill/plan/hand.py``
(``hand.txt``): the share of seen copies cast (``Board.arrival``), a creature's own
leaving (``impact.leave_turns``), an activated ability's or a landfall trigger's
uses (``impact.use_turns``), times the printed number and the opponents; never the
number's code."""

from __future__ import annotations

import ast
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mill as ml
from mtg_utils._analysis.links import mill_impact as mm
from mtg_utils._analysis.value_readout import card_readout
from mtg_utils.testkit import test_card

# (the kinds' reading; a card's own count is ``test_links_own_door.py``'s)
LIMITED = im.LIMITED
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]
BOARDS = (LIMITED, BRAWL, COMMANDER)


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


def _milled(name: str, board: im.Board) -> mm.Milled:
    return mm.cards_milled(test_card(name), board)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # "When this creature enters, mill two cards, then you may return ..."
        ("Acolyte of Affliction", (1.5771, 1.1571, 1.2538)),
        # "When this creature enters or dies, mill three cards": both abilities
        ("Stitcher's Supplier", (4.1509, 3.8911, 4.4160)),
        # "mill four cards. You may put ... from among the milled cards into your
        # hand": all four milled (G255 (1)), not the three left
        ("Dredger's Insight", (3.3198, 3.1310, 3.2686)),
    ],
)
def test_a_mill_of_your_library_counts_every_card_milled(name, hand):
    """YOURS = q x N: a one-shot's q the share of seen copies cast, a dies
    trigger's the share that leaves by each turn; nothing on the opponents' side."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _milled(name, board)
        assert _between(got.yours, want)
        assert (got.theirs, got.aimed) == (0.0, 0.0)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # "each opponent mills two cards": x 3 on Commander
        ("Overwhelmed Apprentice", (1.8033, 1.6857, 5.1304)),
        # .78 casts x (.3 x the unkicked eight + .7 x half of the 27 left of 40, or of
        # the 87 left of 99)
        ("Maddening Cacophony", (9.3830, 20.0868, 66.6893)),
        # a landfall trigger, each opponent
        ("Ruin Crab", (5.2952, 4.6639, 11.0559)),
    ],
)
def test_each_opponent_s_mill_counts_every_opponent(name, hand):
    """THEIRS = q x N x P (``Board.opponents``: 1, 1, 3); nothing on yours."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _milled(name, board)
        assert _between(got.theirs, want)
        assert (got.yours, got.aimed) == (0.0, 0.0)


def test_a_target_player_s_mill_is_one_opponent_and_aimed_at_your_own_beside():
    """Glimpse the Unthinkable ("Target player mills ten cards"): THEIRS one
    library, stated (G255 (5)); the same beside as AIMED, never added to yours."""
    for board, want in zip(BOARDS, (7.8226, 6.1320, 6.8420), strict=True):
        got = _milled("Glimpse the Unthinkable", board)
        assert _between(got.theirs, want)
        assert _between(got.aimed, want)
        assert got.yours == 0.0
        assert mm.TARGET_PLAYER in got.words
        assert got.theirs_status == "stated"


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # "Each player mills ten cards" (a sorcery)
        (
            "Breach the Multiverse",
            ((5.2645, 5.2645), (4.5496, 4.5496), (6.4457, 19.3370)),
        ),
        # "{1}{B}: Each player mills a card"
        (
            "Syr Konrad, the Grim",
            ((0.3338, 0.3338), (0.3627, 0.3627), (0.4229, 1.2688)),  # from the code
        ),
    ],
)
def test_each_player_s_mill_keeps_both_sides_apart(name, hand):
    """A symmetric mill (G255 (3)): YOURS q x N, THEIRS q x N x P, never added."""
    for board, (yours, theirs) in zip(BOARDS, hand, strict=True):
        got = _milled(name, board)
        assert _between(got.yours, yours)
        assert _between(got.theirs, theirs)


# invariant: the kinds' reading, which no card's own count moves
def test_a_mill_s_status_is_its_worst_input():
    """Measured on limited where no input is stated (Breach the Multiverse: the
    measured cast shares); stated on Brawl and Commander, and for a stated reading
    (Glimpse the Unthinkable's target player)."""
    statuses = [
        (got.yours_status, got.theirs_status)
        for got in (_milled("Breach the Multiverse", board) for board in BOARDS)
    ]
    assert statuses == [
        ("measured", "measured"),
        ("stated", "stated"),
        ("stated", "stated"),
    ]
    assert _milled("Glimpse the Unthinkable", LIMITED).theirs_status == "stated"


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Dread Summons", mm.X_COUNT),  # "Each player mills X cards"
        ("Palantír of Orthanc", mm.OPPONENT_DECIDES),  # "target opponent may ..."
        ("Combustible Gearhulk", mm.OPPONENT_DECIDES),
        ("Life from the Loam", mm.REPLACEMENT),  # dredge 3
    ],
)
def test_an_unsized_mill_reads_nothing_with_its_word(name, word):
    for board in BOARDS:
        got = _milled(name, board)
        assert (got.yours, got.theirs, got.aimed) == (0.0, 0.0, 0.0)
        assert word in {w for w, _side in got.left}


@pytest.mark.parametrize("name", ["Mole Man, Moloid Master", "Jace, Vryn's Prodigy"])
def test_a_mill_in_an_ability_the_card_grants_is_unsized(name):
    """A token's (Mole Man) or an emblem's (Jace, Telepath Unbound) own mill is
    not the card's: the link stays, flagged granted, and the number reads 0."""
    links = ml.card_mill_links(test_card(name))
    assert links
    assert all(link.granted for link in links)
    for board in BOARDS:
        got = _milled(name, board)
        assert (got.yours, got.theirs, got.aimed) == (0.0, 0.0, 0.0)
        assert mm.GRANTED in {w for w, _side in got.left}


@pytest.mark.parametrize("name", ["Phenax, God of Deception", "Screeching Sliver"])
def test_a_mill_in_an_ability_a_static_grants_is_unsized(name):
    """A static's grant ("Creatures you control have '{T}: target player mills
    ...'", CR 113.1a): the mill is in an ability the card hands out, read 0 with
    the granted word."""
    links = ml.card_mill_links(test_card(name))
    assert links
    assert all(link.granted and link.delivery == "static" for link in links)
    for board in BOARDS:
        got = _milled(name, board)
        assert (got.yours, got.theirs, got.aimed) == (0.0, 0.0, 0.0)
        assert mm.GRANTED in {w for w, _side in got.left}


def test_a_mill_by_the_events_player_is_unsized_with_its_word():
    """Mesmeric Orb ("that permanent's controller mills a card": the recipient is
    the event's object's controller, every player's permanents untap): neither
    yours nor an opponent's, so its number is 0 with the event-player word."""
    (link,) = ml.card_mill_links(test_card("Mesmeric Orb"))
    assert link.event_player
    assert link.side == ""
    for board in BOARDS:
        got = _milled("Mesmeric Orb", board)
        assert (got.yours, got.theirs, got.aimed) == (0.0, 0.0, 0.0)
        assert mm.EVENT_PLAYER in {w for w, _side in got.left}


@pytest.mark.parametrize("name", ["Didn't Say Please", "Thought Collapse"])
def test_a_targeted_spell_s_controller_mills_as_theirs(name):
    """ "Counter target spell. Its controller mills three cards": the miller is the
    controller of the object the ability targets, read as a target player's would
    be (one opponent, three cards), not the event player's."""
    (link,) = ml.card_mill_links(test_card(name))
    assert not link.event_player
    for board in BOARDS:
        got = _milled(name, board)
        assert got.theirs > 0
        assert got.yours == 0.0
        assert mm.EVENT_PLAYER not in {w for w, _side in got.left}


# invariant: the kinds' reading, which no card's own count moves
def test_a_target_player_s_stated_word_is_printed_with_the_theirs_figure():
    """B1: a card with no "yours" part carries the number's stated words on its
    "theirs" figure through the registry's public read."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "mill"]
    figures = {
        f.part: f for f in fam.read(test_card("Glimpse the Unthinkable"), LIMITED, None)
    }
    assert figures["yours"].value == 0.0
    assert mm.TARGET_PLAYER in figures["theirs"].words


# invariant: the kinds' reading, which no card's own count moves
def test_the_kicked_half_a_library_reads_what_is_left_of_it():
    got = _milled("Maddening Cacophony", LIMITED)
    assert mm.HALF_LIBRARY not in {w for w, _side in got.left}
    (half,) = [
        link
        for link in ml.card_mill_links(test_card("Maddening Cacophony"))
        if link.parts
    ]
    # 40 cards less seven and a card a turn, cut in two and rounded up
    assert [mm._amount(half, {}, LIMITED, turn) for turn in (2, 7)] == [16, 13]


def test_the_registry_reads_the_number():
    """The family's row: one unit, three parts, a link's coverage value the larger
    of its parts (never their sum)."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "mill"]
    assert fam.units == (fm.MILLED,)
    card = test_card("Breach the Multiverse")
    figures = {f.part: f for f in fam.read(card, COMMANDER, None)}
    assert set(figures) == {"yours", "theirs", fm.AIMED_AT_YOUR_OWN}
    assert _between(figures["theirs"].value, 19.3370)
    (link,) = ml.card_mill_links(card)
    value, status = mm.link_value(card, link, COMMANDER)
    assert _between(value, 19.3370)
    assert status == "stated"


@pytest.mark.parametrize("module", [mm, ml])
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
    number and the links for the proof kit's coverage row and the value readout."""
    root = pathlib.Path(inspect.getfile(mm)).parents[2]

    def readers(module: str) -> list[str]:
        imports = (f"import {module} as ", f"links.{module} import")
        return sorted(
            str(path.relative_to(root))
            for path in root.rglob("*.py")
            if path.name != f"{module}.py"
            and any(word in path.read_text(encoding="utf-8") for word in imports)
        )

    assert readers("mill_impact") == ["_analysis/links/families.py"]
    # how_many reads the mill links as facts: does a card fill the graveyard it counts
    assert readers("mill") == [
        "_analysis/links/families.py",
        # the cards a card has milled there itself before it takes one of a kind
        "_analysis/links/graveyard_impact.py",
        "_analysis/links/how_many.py",
        # the lands among the cards a card mills, put onto the battlefield later
        "_analysis/links/mana_impact.py",
        "_analysis/links/mill_impact.py",
        "_analysis/links/takes.py",
    ]


def test_a_look_as_it_is_turned_up_belongs_to_that_casting():
    """ "When this creature is turned face up, look at the top two cards. Put one into
    your hand and the other into your graveyard" (Faerie Snoop, disguise): .433 of its
    own seen copies are turned up, one card each. Without the casting on the link the
    line counted on the face-up casts too: .87."""
    snoop = test_card("Faerie Snoop")
    (link,) = ml.card_mill_links(snoop)
    assert link.option is not None
    readout = card_readout(snoop, im.BOARDS["limited"])
    milled = [
        figure.value
        for one in readout.families
        if one.family == "mill"
        for figure in one.figures
    ]
    assert milled == [pytest.approx(0.433, abs=0.01)]
