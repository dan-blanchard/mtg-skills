"""The count of taps (``links/tap_impact.py``; ADR-0070's amendment "the count of
taps", the owner's decision 67, the coordinator's G231): opposing permanents tapped,
untap steps an opposing permanent skipped and opposing permanents made to enter
tapped, per seen copy, as events in three units never added; read on real cards
through the public entry, on the real boards.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/tap-events/plan/hand.py``
(``hand.txt``): the share of seen copies cast (``Board.arrival``), the opposing
creature counts by turn (``Board.spread``), a permanent's turns out
(``impact.turn_weights``), an activated ability's uses (``impact.use_turns``);
never the number's code."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import tap_impact as ta
from mtg_utils._analysis.links import taps as tp
from mtg_utils.testkit import test_card

# (the kinds' reading; a card's own count is ``test_links_own_door.py``'s)
LIMITED = im.LIMITED
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]
BOARDS = (LIMITED, BRAWL, COMMANDER)


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


def _parts(name: str, board: im.Board) -> ta.Tapped:
    return ta.permanents_tapped(test_card(name), board)


def _left(got: ta.Tapped) -> set[str]:
    return {word for word, _verb in got.left}


# ── TAPPED (the work order's section 2) ───────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Dispatch", (0.7808, 0.6484, 0.7269)),
        ("Floodpits Drowner", (0.8713, 0.7530, 0.7728)),
        ("Dungeon Geists", (0.7885, 0.5785, 0.6269)),
    ],
)
def test_a_one_shot_tap_is_held_for_a_target(name, hand):
    """A spell or the card's own enters trigger: cast once in the share of seen
    copies cast, held until an opposing creature is there (one tapped a cast,
    ``Board.timed_takes``); stated (held). Read as untimed it would be about 0.70
    of this on limited (``Board.at_least("theirs", 1)``)."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.tapped, want)
        assert got.tapped_status == "stated"
        assert got.entered == 0.0


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Cryptic Command", (1.5859, 0.8658, 3.8523)),
        ("Sleep", (1.5859, 0.8658, 1.2841)),
    ],
)
def test_a_group_tap_counts_the_opposing_creatures_there(name, hand):
    """A one-shot "tap all": the cast turn's mean opposing creatures, empty boards
    counted (offer 6 (a)); every opponent's for "creatures your opponents
    control" (Commander: three boards), one board for "target player controls"
    (offer 1 (a): Sleep reads 1.2841 on Commander, not 3.8523)."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.tapped, want)
        assert got.tapped_status == "stated"


@pytest.mark.parametrize(
    ("name", "hand", "limited_status", "words"),
    [
        ("Gideon's Lawkeeper", (0.6339, 0.4127, 0.5531), "measured", ()),
        ("Icy Manipulator", (0.5572, 0.3747, 0.8185), "stated", (ta.CREATURES_ALONE,)),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_a_repeating_tapper_counts_each_turn_a_creature_is_there(
    name, hand, limited_status, words
):
    """An activated tapper: its uses each turn it is out at the board's pooled use
    rate (``Board.use_rate``, G231), each a tap where an opposing creature is
    there that turn (``1 - Board.none_named``). Measured on limited for a tap of
    creatures alone; a mixed filter (an artifact, creature or land) is read on
    creatures alone, stated; Brawl and Commander stated."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.tapped, want)
        assert got.tapped_status == (limited_status if board is LIMITED else "stated")
        assert set(words) <= set(got.words)


# ── KEPT DOWN ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "steps", "word"),
    [
        ("Floodpits Drowner", 1, ""),
        ("Sleep", 1, ta.TARGET_PLAYER),
        ("Kaito, Bane of Nightmares", 2, ""),
    ],
)
def test_a_tap_kept_down_counts_its_riders_steps(name, steps, word):
    """A "doesn't untap during its controller's next untap step" keeps it down one
    step (CR 502.3), each stun counter one (CR 122.1d); KEPT DOWN is the tap's TAPPED times them,
    stated."""
    for board in BOARDS:
        got = _parts(name, board)
        assert got.tapped > 0.0
        assert _between(got.kept, got.tapped * steps)
        assert got.kept_status == "stated"
        if word:
            assert word in got.words


# invariant: a lock held while you control the card lasts its turns out, not one step
@pytest.mark.parametrize("name", ["Dungeon Geists", "Spider-Woman, Secret Agent"])
def test_a_lock_while_you_control_the_card_lasts_its_turns_out(name):
    # a four-mana creature is out 1.17 own turns after the one it came (figures.md),
    # and a target was there for .95 of its casts
    got = _parts(name, LIMITED)
    assert 1.00 < got.kept < 1.22
    assert ta.ITS_TURNS_OUT in got.words
    # a Saga is gone after its last chapter: one step, a floor
    assert ta.ONE_STEP_FLOOR in _parts("Time of Ice", LIMITED).words


def test_an_aura_lock_counts_its_own_turns_out():
    """Bind the Monster: the tap of the creature it is put on, held (an Aura's on
    its host); its "doesn't untap" one untap step each own turn the Aura is out
    after its cast (offer 2 (a); ``turns_out(1, other, wait=1)``)."""
    hand = ((0.8806, 2.2362), (0.8217, 2.6125), (0.8461, 3.2078))
    for board, (tapped, kept) in zip(BOARDS, hand, strict=True):
        got = _parts("Bind the Monster", board)
        assert _between(got.tapped, tapped)
        assert _between(got.kept, kept)
        assert (got.tapped_status, got.kept_status) == ("stated", "stated")


# ── ENTERED TAPPED ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "hand", "limited_status"),
    [
        ("Authority of the Consuls", (1.6831, 2.4382, 13.3780), "measured"),
        ("Imposing Sovereign", (1.5516, 1.8365, 7.8941), "measured"),
        ("Thalia, Heretic Cathar", (1.2718, 1.5028, 6.8277), "stated"),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_opposing_creatures_made_to_enter_tapped(name, hand, limited_status):
    """Every opponent's creature arrivals (``Board.arrivals``, per player) over the
    card's own turns out; measured on limited for creatures alone, stated for a
    mixed filter (Thalia's lands apart: no input) and on Brawl and Commander."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.entered, want)
        assert got.entered_status == (limited_status if board is LIMITED else "stated")
        assert (got.tapped, got.kept) == (0.0, 0.0)
    if name == "Thalia, Heretic Cathar":
        assert ta.NO_ARRIVAL_INPUT in _left(_parts(name, BRAWL))


# ── the unsized words ────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Dread Cacodemon", ta.OWN_TAP),
        ("Rishadan Port", ta.NONCREATURE_TAP),
        ("Nature's Will", ta.UNTAPS_FIRST),  # in your own turn, before their untap step
        ("Tractor Beam", ta.STOLEN),
        ("Reservoir Kraken", ta.UNREAD_SIDE),
        ("Aurelia's Fury", ta.SYMMETRIC),
        ("Charismatic Conqueror", ta.OPPONENT_DECIDES),
        ("Archon of Emeria", ta.NO_ARRIVAL_INPUT),
        ("Intruder Alarm", ta.UNTAPPED_UNREAD),
        ("Web-Shooters", ta.GRANTED),
    ],
)
# invariant: the words' cards; the one that taps artifacts as a price left them
def test_an_unsized_link_reads_nothing_with_its_word(name, word):
    """Each word holds for its card: every part 0 on every board, the word left."""
    for board in BOARDS:
        got = _parts(name, board)
        assert (got.tapped, got.kept, got.entered) == (0.0, 0.0, 0.0)
        assert word in _left(got)


def test_x_stun_counters_leave_the_kept_part_unsized():
    """Chandra, Chill of Compliance's X stun counters: the tap sized, its kept-down
    steps 0 with :data:`ta.X_COUNT`."""
    for board in BOARDS:
        got = _parts("Chandra, Chill of Compliance", board)
        assert got.tapped > 0.0
        assert got.kept == 0.0
        assert ta.X_COUNT in _left(got)


def test_a_symmetric_entry_keeps_your_part_apart():
    """Phyrexian Censor's "non-Phyrexian creatures enter tapped": the opponents'
    part sized, yours beside it as a price (as many as one opponent's), never
    netted."""
    for board in BOARDS:
        got = _parts("Phyrexian Censor", board)
        assert got.entered > 0.0
        assert got.own * board.players("theirs") == pytest.approx(got.entered)
        assert ta.OWN_ENTRY_TAPPED in got.words


# invariant: the kinds' reading, which no card's own count moves
def test_either_sides_tap_is_counted_on_theirs_and_yours_is_apart():
    """Dispatch's "target creature": sized on the opponents' side, your own
    creature's tap left with :data:`ta.OWN_TAP` (offer 3 (a))."""
    assert ta.OWN_TAP in _left(_parts("Dispatch", LIMITED))


# invariant: the kinds' reading, which no card's own count moves
def test_a_narrowing_the_board_does_not_read_is_unsized():
    """Machinery: Dispatch's link with a narrowing no board has a share for."""
    card = test_card("Dispatch")
    (link,) = tp.card_tap_links(card)
    odd = dataclasses.replace(link, narrowed=("NoSuchNarrowing",))
    assert not LIMITED.reads(odd.narrowed)
    got = ta.link_tapped(card, odd, LIMITED)
    assert (got.tapped, got.word) == (0.0, ta.NARROWING_UNREAD)


@pytest.mark.parametrize(
    ("name", "always", "hand"),
    [
        # "When this Aura enters, tap enchanted creature.": every cast
        ("Claustrophobia", 1.0, 2.119),
        # "When this Aura enters, if enchanted creature is red, tap it.": phase taps the
        # Aura, so the tap is unread: of 2.334 steps were every creature tapped, the
        # .636 whose creature is tapped already
        ("Ray of Frost", 0.0, 1.485),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_a_lock_that_taps_under_a_condition_keeps_down_the_share_it_taps(
    name, always, hand
):
    card = test_card(name)
    (keeps,) = [k for k in tp.card_tap_links(card) if k.verb == tp.KEEPS_DOWN]
    share = ta.bearer_tapped(card, keeps, LIMITED)
    assert always <= share <= 1.0
    assert _between(share, always + (1 - always) * 0.636)
    assert _between(_parts(name, LIMITED).kept, hand)


def test_a_lock_and_its_tap_read_one_condition_at_one_chance():
    """ "If there are five or more cards in your graveyard, tap enchanted creature": the
    tap .166 a copy (.2 of the casts), so .2 + .8 x .65 (a creature that is tapped
    already) = .72 of the locks hold, 1.66 steps, where the condition value held 2.08."""
    got = _parts("Locked in the Cemetery", LIMITED)
    assert _between(got.tapped, 0.166)
    assert _between(got.kept, 1.66)


def test_a_locks_tap_nobody_reads_is_counted_nowhere():
    """Ray of Frost's tap went off .254 times a copy that was cast .735 times, and its
    line is unread: the lock holds the creatures that are tapped already, no more."""
    counted = dataclasses.replace(LIMITED, own_counts=True)
    card = test_card("Ray of Frost")
    (keeps,) = [k for k in tp.card_tap_links(card) if k.verb == tp.KEEPS_DOWN]
    by_count = ta.bearer_tapped(card, keeps, counted)
    assert by_count == ta.bearer_tapped(card, keeps, LIMITED)
    assert _between(by_count, 0.636)


# ── the registry and the readout ─────────────────────────────────────────────────
# invariant: a sized tap and an own one that is no price, whichever card shows it
def test_the_taps_row_sizes_a_tap_and_words_the_rest():
    """The coverage rows (Brawl board): a sized tap at this number's value, input
    stated; an own tap unsized with :data:`ta.OWN_TAP`."""
    taps = next(f for f in fm.FAMILIES if f.name == "taps")
    theirs = (fm.TAPPED, fm.KEPT_DOWN, fm.ENTERED_TAPPED)
    assert taps.units == (*theirs, fm.YOURS_TAPPED)
    ((_link, row),) = fm.link_rows(taps, test_card("Dispatch"))
    assert (row["state"], row["input"]) == ("sized", "stated")
    assert _between(row["value"], 0.6484)
    ((_link, row),) = fm.link_rows(taps, test_card("Dread Cacodemon"))
    assert (row["state"], row["why"]) == ("unsized", ta.OWN_TAP)


def test_the_readout_gives_each_part_its_own_unit():
    """Bind the Monster on Commander: tapped and kept down in their own units,
    never added."""
    figures = {
        f.part: f
        for f in next(f for f in fm.FAMILIES if f.name == "taps").read(
            test_card("Bind the Monster"), COMMANDER, None
        )
    }
    assert figures["theirs: tapped"].unit == fm.TAPPED
    assert _between(figures["theirs: tapped"].value, 0.8461)
    assert figures["theirs: kept down"].unit == fm.KEPT_DOWN
    assert _between(figures["theirs: kept down"].value, 3.2078)
    assert figures["theirs: entered tapped"].unit == fm.ENTERED_TAPPED


@pytest.mark.parametrize("module", [ta, tp])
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
    number and the links for the proof kit's coverage row and the value readout
    (``deck-tune --values``)."""
    root = pathlib.Path(inspect.getfile(ta)).parents[2]

    def readers(module: str) -> list[str]:
        imports = (f"import {module} as ", f"links.{module} import")
        return sorted(
            str(path.relative_to(root))
            for path in root.rglob("*.py")
            if path.name != f"{module}.py"
            and any(word in path.read_text(encoding="utf-8") for word in imports)
        )

    assert readers("tap_impact") == [
        "_analysis/links/families.py",
        # an Aura that keeps its creature tapped is a lock (batch B3)
        "_analysis/links/lock_impact.py",
    ]
    assert readers("taps") == [
        # an Aura's shrink on a creature it takes is no gain (``taps._stolen``)
        "_analysis/links/boost_impact.py",
        # the generic event links read the same two record reads
        "_analysis/links/effect_events.py",
        # faces.py: when a line prepares its card, no figure of this number
        "_analysis/links/faces.py",
        "_analysis/links/families.py",
        # "for each tapped creature your opponents control", past its own stun
        "_analysis/links/how_many.py",
        # an Aura that keeps its creature tapped is a lock (batch B3)
        "_analysis/links/lock_impact.py",
        # the lock links read whose creature an Aura holds and its stolen bearer by
        # the tap links' two object reads (``taps._object_facts``, ``taps._stolen``)
        "_analysis/links/locks.py",
        # the mill links read a mill's condition and who decides by the tap
        # links' two record reads (``taps._stated_condition``, ``taps._decided``)
        "_analysis/links/mill.py",
        "_analysis/links/takes.py",
        "_analysis/links/tap_impact.py",
        "_analysis/links/wants.py",
    ]


# invariant: the kinds' reading, which no card's own count moves
def test_a_tap_of_an_object_the_tree_does_not_name_reads_nothing():
    """The word's one real card, Snaremaster Sprite, has its target typed since
    p2-effects-1; the mechanics stand on its link with the object taken away."""
    from dataclasses import replace

    from mtg_utils._analysis.links.taps import card_tap_links

    card = test_card("Snaremaster Sprite")
    (link,) = card_tap_links(card)
    assert ta.zero_word(card, replace(link, who="unknown"), LIMITED) == ta.UNREAD_OBJECT
    assert ta.zero_word(card, link, LIMITED) == ""
