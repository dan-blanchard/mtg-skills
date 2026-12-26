"""A second cast (the owner's decision 83; ADR-0070's amendment "the quick pass:
second casts"): a card cast again from a graveyard or exile (flashback, escape,
jump-start, retrace, harmonize, rebound, paradigm, warp, buyback) is its OWN part:
every family's figures for the card read again on the board of its second cast
(``impact.cast_again``: at the second cast's mana value, from the turn after the
first), QUICK PASS; mayhem and disturb read nothing, each with its word.

Every hand value below was computed by the plan's own script
(``~/mtg/tuner-work/cause-graph/impact/quick-pass/second-casts/hand.py``), never by
this slice's code: for each own turn t the board's arrival casts a seen copy on
(share s_t), the second cast on u = max(t + 1, the second cast's first turn), the
family's own figure for ONE cast pinned on u (``mana_impact._cast_on``) weighted by
the s_t that land on u; a body's presence on limited on every board (its carried
total). The removal number is not linear in the arrival table on limited and Brawl
(its own first cast misses that sum by 1.3% and 1.0%): its range is 3%."""

from __future__ import annotations

import ast
import inspect
import pathlib
import re

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links.impact import BRAWL, COMMANDER, LIMITED

# (the kinds' reading; a card's own count is ``test_links_own_door.py``'s)
BOARDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


def _between(value: float, hand: float, tol: float = 0.005) -> bool:
    """Inside ``tol`` either side of the hand value."""
    lo, hi = sorted((hand * (1 - tol), hand * (1 + tol)))
    return lo < value < hi


def _second(name: str, board: im.Board) -> tuple[fm.Figure, ...]:
    """The registry's own read of the second cast (``families.CARD_FAMILIES``)."""
    (fam,) = [f for f in fm.CARD_FAMILIES if f.name == fm.SECOND_CAST]
    return fam.read(testkit.test_card(name), board, None)


def _part(name: str, board: im.Board, part: str, unit: str) -> float:
    (got,) = [
        f.value for f in _second(name, board) if f.part == part and f.unit == unit
    ]
    return got


# ── the reader: which keyword, at what mana value ─────────────────────────────────
@pytest.mark.parametrize(
    ("name", "kind", "cost"),
    [
        ("Think Twice", "flashback", 3),  # Flashback {2}{U}
        ("Deep Analysis", "flashback", 2),  # Flashback {1}{U}, Pay 3 life
        ("Uro, Titan of Nature's Wrath", "escape", 4),  # {G}{G}{U}{U}, exile five
        ("Chemister's Insight", "jumpstart", 4),  # its own mana cost
        ("Oona's Grace", "retrace", 3),  # its own mana cost
        ("Unending Whisper", "harmonize", 6),  # Harmonize {5}{U}
        ("Ephemerate", "rebound", 0),  # free
        ("Improvisation Capstone", "paradigm", 0),  # a free copy
        ("Haliya, Guided by Light", "warp", 3),  # its own mana cost, from exile
        ("Whispers of the Muse", "buyback", 6),  # {U} and Buyback {5}
    ],
)
def test_the_second_cast_s_mana_value(name, kind, cost):
    card = testkit.test_card(name)
    got = ct.second_cast(card, im.printed_value(card))
    assert got is not None
    assert (got.kind, got.cost, got.word) == (kind, cost, "")


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Electro's Bolt", ct.MAYHEM),
        ("Lunarch Veteran // Luminous Phantom", ct.DISTURB),
    ],
)
def test_mayhem_and_disturb_read_nothing_with_their_word(name, word):
    card = testkit.test_card(name)
    got = ct.second_cast(card, im.printed_value(card))
    assert got is not None
    assert (got.cost, got.word) == (None, word)
    for board in BOARDS.values():
        (fig,) = _second(name, board)
        assert (fig.value, fig.status, fig.words) == (0, None, (word,))


# invariant: the kinds' reading, which no card's own count moves
def test_a_card_with_no_second_cast_has_no_part():
    assert ct.second_cast(testkit.test_card("Divination"), 3) is None
    assert _second("Divination", LIMITED) == ()


# ── the board of the second cast ─────────────────────────────────────────────────
# invariant: the kinds' reading, which no card's own count moves
def test_the_second_cast_falls_after_the_first_and_at_its_own_cost():
    reaches = LIMITED.reaches
    cls = im.arrival_class("spell")
    first = dict(LIMITED.arrival.turns(4, reaches, cls))
    again = im.cast_again(LIMITED, 7).arrival
    got = dict(again.turns(4, reaches, cls))
    assert min(got) == 7
    assert min(first) < 7
    # a first cast on turn t >= 7 is cast again on t + 1, with t's share
    late = max(t for t in first if t + 1 < len(reaches) and reaches[t + 1] > 0)
    assert got[late + 1] == pytest.approx(first[late])
    assert again.first(4) == 7
    assert im.cast_again(LIMITED, 0).arrival.first(4) == LIMITED.arrival.first(4) + 1


# ── the hand values (hand.py), through the registry's read ────────────────────────
HAND = [
    # name, board, part, unit, hand, tolerance
    ("Think Twice", "limited", "flashback", "card draw: yours", fm.CARDS, 0.644899, 0.005),
    ("Think Twice", "brawl", "flashback", "card draw: yours", fm.CARDS, 0.499803, 0.005),
    ("Think Twice", "commander", "flashback", "card draw: yours", fm.CARDS, 0.588499, 0.005),
    ("Sever the Bloodline", "limited", "flashback", "removal: theirs", fm.CREATURES_REMOVED,
     0.534422, 0.03),
    ("Sever the Bloodline", "brawl", "flashback", "removal: theirs", fm.CREATURES_REMOVED,
     0.348475, 0.03),
    ("Sever the Bloodline", "commander", "flashback", "removal: theirs", fm.CREATURES_REMOVED,
     0.763188, 0.005),
    ("Chemister's Insight", "limited", "jumpstart", "card draw: yours", fm.CARDS, 1.170649, 0.005),
    ("Woe Strider", "limited", "escape", "creature body: yours", fm.WIN_POINTS, 8.115494, 0.001),
    # Brawl's own second-cast timing, limited's worth per cast (decision 94)
    ("Woe Strider", "brawl", "escape", "creature body: yours", fm.WIN_POINTS, 6.419950, 0.001),
    ("Ephemerate", "limited", "rebound", "removal: yours: re-entered", fm.BLINKS, 0.675654,
     0.005),
    ("Whispers of the Muse", "limited", "buyback", "card draw: yours", fm.CARDS, 0.627912, 0.005),
    ("Whispers of the Muse", "commander", "buyback", "card draw: yours", fm.CARDS, 0.619830,
     0.005),
    # the warped body is exiled at the turn's end: its draw is what is read again
    # (shapes-4), at your own end step of that whole turn, not half of it
    ("Haliya, Guided by Light", "limited", "warp", "card draw: yours", fm.CARDS, 0.470978,
     0.005),
    ("Haliya, Guided by Light", "commander", "warp", "card draw: yours", fm.CARDS, 0.421842,
     0.005),
]  # fmt: skip


@pytest.mark.parametrize(("name", "board", "kind", "part", "unit", "hand", "tol"), HAND)
def test_the_card_s_own_numbers_again(name, board, kind, part, unit, hand, tol):
    got = _part(name, BOARDS[board], f"{fm.SECOND_CAST} ({kind}): {part}", unit)
    assert _between(got, hand, tol)


# invariant: the kinds' reading, which no card's own count moves
def test_a_body_s_second_cast_reads_the_board_s_own_second_cast_timing():
    """The owner's decision 94 ("own timing, carried worth"): on Brawl a body's
    second cast reads Brawl's own second-cast timing (``impact.cast_again`` on
    Brawl) and limited's worth per cast, never limited's second cast's timing,
    and never its first cast's."""
    card = testkit.test_card("Woe Strider")
    first = bp.presence(card, BRAWL).value
    part = "second cast (escape): creature body: yours"
    again = _part("Woe Strider", BRAWL, part, fm.WIN_POINTS)
    cost = ct.second_cast(card, im.printed_value(card)).cost
    assert again == pytest.approx(bp.presence(card, im.cast_again(BRAWL, cost)).value)
    assert again != pytest.approx(_part("Woe Strider", LIMITED, part, fm.WIN_POINTS))
    assert again < first


# invariant: the kinds' reading, which no card's own count moves
def test_a_part_is_quick_and_an_info_part_keeps_its_own_status():
    figs = _second("Uro, Titan of Nature's Wrath", LIMITED)
    info = [f for f in figs if f.unit == fm.MANA_MADE]
    rest = [f for f in figs if f.unit != fm.MANA_MADE]
    assert rest
    assert info
    assert {f.status for f in rest} == {fm.QUICK}
    assert {f.status for f in info} == {fm.UNRECORDED}


# ── the coverage row and the readout ─────────────────────────────────────────────
def _keyword_rows(name: str, keyword: str) -> list[ac.Ability]:
    row = fm.card_row(testkit.test_card(name))
    return [
        a for a in ac.classify(row) if a.unit == -1 and ac.norm(a.keyword) == keyword
    ]


def test_a_second_cast_row_is_covered_where_a_figure_is_read():
    (row,) = _keyword_rows("Faithless Looting", "flashback")
    assert (row.cls, row.families, row.input) == (ac.A, ac.SECOND_CAST, ac.QUICK)
    # Brawl's draw read again (hand.py's method: 0.263359)
    assert _between(row.number or 0, 0.263359)


@pytest.mark.parametrize(
    ("name", "keyword", "word"),
    [
        ("Electro's Bolt", "mayhem", ct.MAYHEM),
        ("Lunarch Veteran // Luminous Phantom", "disturb", ct.DISTURB),
    ],
)
def test_a_second_cast_row_read_as_nothing_says_why(name, keyword, word):
    (row,) = _keyword_rows(name, keyword)
    assert row.cls == ac.Z
    assert row.reasons == (f"{ac.SECOND_CAST}: {word}",)


def test_the_census_rules_read_no_second_cast():
    row = fm.card_row(testkit.test_card("Faithless Looting"))
    census = ac.classify(row, ac.Rules.census())
    assert ac.SECOND_CAST not in {a.families for a in census}


# invariant: the kinds' reading, which no card's own count moves
def test_the_readout_prints_the_second_cast_apart():
    got = vr.card_readout(testkit.test_card("Think Twice"), LIMITED)
    (fam,) = [f for f in got.families if f.family == fm.SECOND_CAST]
    assert [(f.part, f.unit, f.status) for f in fam.figures] == [
        ("second cast (flashback): card draw: yours", fm.CARDS, fm.QUICK)
    ]
    (draw,) = [f for f in got.families if f.family == "card draw"]
    assert all(not f.part.startswith(fm.SECOND_CAST) for f in draw.figures)


# ── the house rules ────────────────────────────────────────────────────────────────
def test_the_code_holds_no_input_number_of_its_own():
    """The slice's code types no number: its only numeric literals are 0 and 1."""
    sources = [
        im.Again,
        im.cast_again,
        ct.second_cast,
        fm._second_cast_read,
        fm._second_cast,
        ac._second_cast_keyword,
        bp.read_on,
    ]
    numbers = {
        node.value
        for src in sources
        for node in ast.walk(ast.parse(inspect.getsource(src).strip()))
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


# invariant: the same readers, looked for by the function's whole name
def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the registry reads it for the
    coverage rows and the value readout (the second cast's board only through
    ``families`` and the body's carried read)."""
    root = pathlib.Path(inspect.getfile(fm)).parents[2]
    texts = {
        str(p.relative_to(root)): p.read_text(encoding="utf-8")
        for p in root.rglob("*.py")
    }
    # by its whole name: ``effect_events`` has a read of its own that ends alike
    assert sorted(k for k, t in texts.items() if re.search(r"\bcast_again\(", t)) == [
        "_analysis/links/families.py",
        "_analysis/links/impact.py",
    ]
    assert sorted(k for k, t in texts.items() if "second_cast(" in t) == [
        "_analysis/links/cast_turn.py",
        "_analysis/links/cost_impact.py",
        "_analysis/links/families.py",
        # whether the life of a keyword's cost is the second cast's, never its number
        "_analysis/links/life_impact.py",
        # a warped copy's stay begins with its later cast
        "_analysis/links/own_casts.py",
    ]
    assert [k for k, t in texts.items() if "_second_cast_read" in t] == [
        "_analysis/links/families.py"
    ]
    # The card families (the body's, the ambush's, the second cast's) are read by
    # the registry's own readers alone: the coverage rows, the readout, the kit.
    assert sorted(k for k, t in texts.items() if "CARD_FAMILIES" in t) == [
        "_analysis/links/ability_classes.py",
        "_analysis/links/families.py",
        # "can't be countered" keeps a share of the card's own numbers: it reads the
        # card families but SKIPS the second cast (the test below)
        "_analysis/links/uncounterable_impact.py",
        "_analysis/value_readout.py",
        "_proof_kit/workers/coverage.py",
        "_slice_kit/declaration.py",
    ]


# invariant: the kinds' reading, which no card's own count moves
def test_the_kept_share_never_reads_the_second_cast():
    """A second cast reads every family again on its own board, the protection
    family (and so "can't be countered"'s kept share) among them: the kept share's
    own figures leave the second cast out, or the two would read each other."""
    from mtg_utils._analysis.links import uncounterable_impact as uk

    card = testkit.test_card("Woe Strider")
    assert _second("Woe Strider", LIMITED)
    parts = [part for part, *_rest in uk.own_figures(card, LIMITED)]
    assert parts
    assert not any(part.startswith(fm.SECOND_CAST) for part in parts)
