"""The count of blinks (``links/blink_impact.py``; ADR-0070's amendment "the count of
blinks", the owner's decision 64, the coordinator's G225): permanents of yours
re-entered by a blink and, apart, the card back in your hand for a re-use, per seen
copy, as events; read on real cards through the public entry, on the real boards.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/blink-events/plan/hand.py``
(``hand.txt``): the share of seen copies cast (``Board.arrival``), a creature of yours
held for (``Board.spread``), a permanent's turns out (``impact.turn_weights``); never
the number's code."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import arrivals_impact as ar
from mtg_utils._analysis.links import blink_impact as bk
from mtg_utils._analysis.links import enters as en
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils.testkit import test_card

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]
BOARDS = (LIMITED, BRAWL, COMMANDER)


def _between(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.99, hand * 1.01))
    return lo <= value <= hi


def _parts(name: str, board: im.Board) -> bk.Reentered:
    return bk.permanents_reentered(test_card(name), board)


# ── one test a kind (the work order's section 1) ──────────────────────────────────
@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Ephemerate", (0.7808, 0.6484, 0.7269)),
        ("Cloudshift", (0.7808, 0.6484, 0.7269)),
    ],
)
def test_a_blink_spell_re_enters_one_creature_of_yours_held_for_one(name, hand):
    """B1: a spell, cast once in the share of seen copies cast, held until a
    creature of yours is there (one re-entry a cast); stated (held)."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.yours, want)
        assert (got.aimed, got.reuse) == (0.0, 0.0)
        assert got.yours_status == "stated"


@pytest.mark.parametrize(
    ("name", "hand", "words"),
    [
        ("Restoration Angel", (0.7758, 0.5659, 0.6166), ()),
        ("Oath of Teferi", (0.6687, 0.5121, 0.5927), (bk.NONCREATURE_FLOOR,)),
    ],
)
def test_an_enter_trigger_blinks_one_of_yours_by_its_narrowing(name, hand, words):
    """B2: the card's own enter trigger, timed with its cast: Restoration Angel's
    non-Angel narrowing read (every creature of yours: 0.7885 on limited, outside
    the range); Oath of Teferi's "permanent" on your creatures alone, a floor."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.yours, want)
        assert got.words == words


@pytest.mark.parametrize(
    ("board", "hand", "status"),
    [
        (LIMITED, 2.2711, "measured"),
        (BRAWL, 2.1166, "stated"),
        (COMMANDER, 2.0690, "stated"),
    ],
)
def test_a_repeating_blink_counts_each_end_step_it_is_out(board, hand, status):
    """B3: Soulherder's "at the beginning of your end step ... exile another target
    creature you control, then return it": each own end step it is out, a creature
    of yours there (the card itself among them); measured on limited (untimed, no
    stated input), stated on Brawl and Commander (own timing)."""
    got = _parts("Soulherder", board)
    assert _between(got.yours, hand)
    assert got.yours_status == status


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 1.6470),  # from the code
        (BRAWL, 1.4679),
        (COMMANDER, 1.6335),
    ],
)
def test_a_blink_of_the_card_itself_counts_each_return(board, hand):
    """B4 (G225 (3)): Obzedat exiles itself each end step and returns: one
    re-entry each turn out, the removal number's "the card leaves once" lifted
    (capped, 1.0 on every board, outside the range)."""
    assert _between(_parts("Obzedat, Ghost Council", board).yours, hand)


@pytest.mark.parametrize(
    ("name", "hand", "words"),
    [
        ("Ghostly Flicker", (1.2889, 0.9381, 1.1464), (bk.NONCREATURE_FLOOR,)),
        ("Eerie Interlude", (0.7628, 0.5950, 0.6816), (bk.AS_ONE,)),
    ],
)
def test_several_of_yours_read_by_their_picks_any_number_as_one(name, hand, words):
    """B5: Ghostly Flicker's two targets, the expected min(2, creatures of yours)
    (one pick: 0.7628 on limited, outside the range); Eerie Interlude's "any
    number" read as one, a stated floor (G225 (4))."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.yours, want)
        assert got.words == words


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        ("Flickerwisp", (0.8372, 0.6539, 0.6852)),
        ("Parting Gust", (0.7307, 0.5345, 0.6055)),
    ],
)
def test_either_sides_blink_is_aimed_at_your_own_and_tempo_on_theirs(name, hand):
    """B6 (G225 (1)): "another target permanent": on your side what it could
    re-enter aimed at your own, never added to ``yours``; the opponents' side 0
    with :data:`bk.TEMPO`."""
    for board, want in zip(BOARDS, hand, strict=True):
        got = _parts(name, board)
        assert _between(got.aimed, want)
        assert got.yours == 0.0
        assert got.aimed_status == "stated"
        assert (bk.TEMPO, "ChangeZone") in got.left


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.6687),
        (BRAWL, 0.5121),
        (COMMANDER, 0.5927),
    ],
)
def test_a_card_returning_itself_to_hand_is_a_re_use_of_its_own(board, hand):
    """S (G225 (5)): Batterskull's "{3}: Return this Equipment to its owner's
    hand": a re-use, its own unit, never a re-entry (it comes back by a re-cast,
    CR 601.2); once a stay, capped at 1."""
    got = _parts("Batterskull", board)
    assert _between(got.reuse, hand)
    assert (got.yours, got.aimed) == (0.0, 0.0)
    assert got.reuse_status == "stated"


def test_a_creatures_own_return_to_hand_is_no_re_use():
    """A creature returning itself to hand (Blinking Spirit) is a loss of yours the
    removal number already counts: this number counts no link of it, so no link
    sits in two numbers."""
    card = test_card("Blinking Spirit")
    assert bk.counted_links(card, "yours") == []
    got = _parts("Blinking Spirit", LIMITED)
    assert (got.yours, got.aimed, got.reuse) == (0.0, 0.0, 0.0)


def test_an_untimed_blink_naming_noncreatures_reads_stated_on_limited():
    """Teleportation Circle's end-step blink takes "target artifact or creature":
    the status is measured only for creatures alone, so on limited it reads stated
    with the floor word."""
    got = _parts("Teleportation Circle", LIMITED)
    assert got.yours > 0
    assert got.yours_status == "stated"
    assert bk.NONCREATURE_FLOOR in got.words


# ── the words ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, 0.8056),
        (BRAWL, 0.6724),
        (COMMANDER, 0.7176),
    ],
)
def test_a_held_back_blink_is_counted_once_with_its_word(board, hand):
    """G225 (2): Estrid's Invocation's blink of itself rides an ability it grants
    (``unpriced``): the shared machinery's once, stated, the word naming why."""
    got = _parts("Estrid's Invocation", board)
    assert _between(got.yours, hand)
    assert got.yours_status == "stated"
    assert got.words == (
        f"{bk.COUNTED_ONCE}: an ability on another permanent or a token",
    )


def test_a_return_on_an_unread_event_is_counted_once_with_its_word():
    """G225 (2) on a re-use: Angelic Destiny's return to hand when its creature
    dies (an enchanted object's event the board has no rate for)."""
    got = _parts("Angelic Destiny", LIMITED)
    assert got.reuse > 0
    assert got.words == (f"{bk.COUNTED_ONCE}: an enchanted or equipped object's event",)


def test_a_blink_that_names_no_creature_reads_nothing_with_its_word():
    """Machinery (the only played card, Don & Leo's artifact row, is not in the
    snapshot): a real blink link with ``creature`` false reads 0 with
    :data:`bk.NONCREATURE_UNREAD`; the same link on the opponents' side reads 0."""
    card = test_card("Ephemerate")
    (link,) = bk.counted_links(card, "yours")
    none = dataclasses.replace(link, creature=False)
    assert bk.link_events(card, none, LIMITED, "yours") == 0.0
    assert bk.zero_word(none, LIMITED) == bk.NONCREATURE_UNREAD
    assert bk.link_events(card, link, LIMITED, "theirs") == 0.0


# ── what must not move ────────────────────────────────────────────────────────────
NAMES = (
    "Ephemerate",
    "Restoration Angel",
    "Soulherder",
    "Obzedat, Ghost Council",
    "Ghostly Flicker",
    "Flickerwisp",
    "Batterskull",
)


@pytest.mark.parametrize("name", NAMES)
def test_no_link_is_counted_by_two_numbers(name):
    """A blink or a re-use is never one the removal number or the count of
    noncreature removals counts (one event, one number)."""
    card = test_card(name)
    for side in ("theirs", "yours"):
        mine = bk.counted_links(card, side)
        others = [
            *im.counted_links(card, share=im.side_share(side)),
            *nc.counted_links(card, side),
        ]
        assert not [link for link in mine if link in others]


# invariant: the removal number's own reading of a self-blink keeps its cap
@pytest.mark.parametrize("board", BOARDS)
def test_the_removal_numbers_self_blink_keeps_its_cap(board):
    """The lifted cap is this number's alone: ``impact.impact`` with ``blinks``
    (the need pages' leave waits) reads Obzedat leaving once."""
    card = test_card("Obzedat, Ghost Council")
    assert im.impact(card, board, "yours", blinks=True)[0] == pytest.approx(1.0)


# invariant: the arrivals number builds no link for a blink's return (enters.py)
@pytest.mark.parametrize("name", ["Ephemerate", "Soulherder", "Flickerwisp"])
def test_the_arrivals_number_reads_no_blink(name):
    """One event, one family: a blink's return is no ``EnterLink``, so the
    arrivals number never counts it beside this one."""
    card = test_card(name)
    blinks = {link.ability for link in bk.counted_links(card, "yours")}
    assert blinks
    assert not [link for link in en.card_enter_links(card) if link.ability in blinks]
    if name == "Ephemerate":
        assert sum(ar.arrivals(card, LIMITED).events()) == 0.0


# ── the registry and the readout ──────────────────────────────────────────────────
def test_the_leave_row_sizes_a_blink_and_a_re_use():
    """The coverage rows (Brawl board): a blink's row and a re-use's sized at this
    number's value, input stated; an either-side blink unsized on the opponents'
    side with :data:`bk.TEMPO`."""
    leave = next(f for f in fm.FAMILIES if f.name == "leave")
    assert leave.units[-2:] == (fm.BLINKS, fm.REUSES)
    for name, hand in (("Ephemerate", 0.6484), ("Batterskull", 0.5121)):
        (yours,) = [
            row
            for _link, row in fm.link_rows(leave, test_card(name))
            if row["side"] == "yours" and row["state"] == "sized"
        ]
        assert _between(yours["value"], hand)
        assert yours["input"] == "stated"
    rows = fm.link_rows(leave, test_card("Flickerwisp"))
    (theirs,) = [row for _l, row in rows if row["side"] == "theirs"]
    assert (theirs["state"], theirs["why"]) == ("unsized", bk.TEMPO)
    (yours,) = [row for _l, row in rows if row["side"] == "yours"]
    assert _between(yours["value"], 0.6539)


def test_the_readout_gives_each_part_its_own_unit():
    """The leave family's figures: re-entered in :data:`fm.BLINKS`, aimed at
    your own apart, back in hand in :data:`fm.REUSES`; never added to the
    removal number's figures."""
    figures = {
        f.part: f
        for f in next(f for f in fm.FAMILIES if f.name == "leave").read(
            test_card("Flickerwisp"), COMMANDER, None
        )
    }
    aimed = figures[f"{fm.AIMED_AT_YOUR_OWN}: {fm.REENTERED}"]
    assert (aimed.unit, aimed.status) == (fm.BLINKS, "stated")
    assert _between(aimed.value, 0.6852)
    assert figures[f"yours: {fm.REENTERED}"].value == 0.0
    assert figures[f"yours: {fm.REUSED}"].unit == fm.REUSES


def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(bk))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the families registry reads it for
    the proof kit's coverage row and the value readout (``deck-tune --values``), and the
    meter knows its word for a blink read on the other side."""
    root = pathlib.Path(inspect.getfile(bk)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "blink_impact.py"
        and "blink_impact" in path.read_text(encoding="utf-8")
    )
    assert readers == [
        "_analysis/links/ability_classes.py",
        "_analysis/links/families.py",
    ]
