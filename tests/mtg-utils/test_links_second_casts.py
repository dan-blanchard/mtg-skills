"""A second cast (the owner's decision 83; ADR-0070's amendments "the quick pass:
second casts" and "a second cast comes as often as it was counted"): a card cast again
from a graveyard or exile (flashback, escape, jump-start, retrace, harmonize, rebound,
paradigm, warp, buyback) is its OWN part: every family's figures for the card read again
on the board of its second cast (``impact.cast_again``), QUICK PASS; mayhem and disturb
read nothing, each with its word. How often it comes, and when, is counted: on the
card's own copies (``own_counts.json``), else by the kind of the second cast and its
mana value (``second_casts.json``).

Every hand value below was computed by a script of its own
(``~/mtg/tuner-work/cause-graph/impact/own-casts-2/hand.py``), never by this code: for
each own turn t the board's arrival casts a seen copy on (share s_t), the copies not cast
again yet that the counted row of t casts again on each later turn u, and the family's
own figure for ONE cast pinned on u (``mana_impact._cast_on``) weighted by the sum that
lands on u; a warped cast pinned with its one turn's half round. The removal number is
not linear in the arrival table on limited and Brawl: its range is 3%."""

from __future__ import annotations

import ast
import hashlib
import inspect
import json
import pathlib
import re
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import cast_turn as ct
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import own_counts as oc
from mtg_utils._analysis.links import ways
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
def _casts(name: str, board: im.Board, own: oc.Own | None = None) -> dict[int, float]:
    """The second casts of a seen copy by own turn, in all games (not of those that
    reach the turn)."""
    card = testkit.test_card(name)
    got = ct.second_cast(card, im.printed_value(card))
    on = ways.as_cast(card, im.cast_again(board, got.cost, got.kind, own))
    cls = im.arrival_class(im.stays_as(card))
    turns = on.arrival.turns(im.printed_value(card), on.reaches, cls)
    return {turn: share * on.reaches[turn] for turn, share in turns}


#: How often a copy was cast again, by hand from the logs' lines before the count: one
#: copy in the deck, cast from the hand and listed again (``plan.md`` 5); the last six
#: from the count of all their copies.
LOGGED = [
    ("Dig Site Inventory", 0.609, 0.1),
    ("Unending Whisper", 0.416, 0.11),
    ("Fire Nation Attacks", 0.203, 0.01),
    ("Gysahl Greens", 0.274, 0.01),
    ("Molten Note", 0.202, 0.01),
    ("Channeled Dragonfire", 0.251, 0.01),
    # escape, and a paradigm spell, whose copy is cast turn after turn: past its first
    ("Nethergoyf", 0.099, 0.01),
    ("Improvisation Capstone", 1.016, 0.01),
]


@pytest.mark.parametrize(("name", "logged", "tol"), LOGGED)
def test_a_logged_card_is_cast_again_as_often_as_its_copies_were(name, logged, tol):
    own = oc.of(testkit.test_card(name))
    assert own is not None
    got = _casts(name, im.BOARDS["limited"], own)
    assert _between(sum(got.values()), logged, tol)
    # on the turns the logs have it, too
    assert got == pytest.approx({t: n for t, n in enumerate(own.again, 1) if n})


def test_the_casts_of_one_way_are_its_share_of_the_second_casts():
    """A board that reads fewer first casts than the card was logged with (one way to
    cast it) reads as large a share of its second ones."""
    own = oc.Own((0.0, 0.4, 0.4), 5000, ("AAA",), "the hand", (), (0.0, 0.0, 0.2))
    again = im.cast_again(LIMITED, 3, "flashback", own).arrival
    first = LIMITED.arrival.turns(3, LIMITED.reaches, "spell")
    casts = sum(share * LIMITED.reaches[turn] for turn, share in first)
    ((turn, share),) = again.turns(3, LIMITED.reaches, "spell")
    assert turn == 3
    assert share * LIMITED.reaches[3] == pytest.approx(0.2 * casts / 0.8)


def test_a_card_of_few_copies_is_cast_again_as_often_on_its_kinds_turns():
    """Divine Reckoning: 578 copies, cast .521 times and again .112 times: too few for a
    curve of its own, so its turns are a seven-mana flashback's."""
    own = oc.of(testkit.test_card("Divine Reckoning"))
    assert own is not None
    assert not own.by_turn
    limited = im.BOARDS["limited"]
    got, kind = (_casts("Divine Reckoning", limited, one) for one in (own, None))
    assert _between(sum(got.values()), 0.112, 0.01)
    each = {turn: casts / kind[turn] for turn, casts in got.items()}
    assert max(each.values()) == pytest.approx(min(each.values()))


# ── the table ────────────────────────────────────────────────────────────────────
#: sha256 of data/second_casts.json, written by ``impact/mend-own-casts-2/build.py``
TABLE_SHA256 = "d8dca8db500e8aeb59115b3a7c5547f420e9e7abef517c3fcfd57e16cbc585bf"


def test_the_table_is_the_scripts_byte_for_byte_and_its_rows_give_its_shares():
    raw = files("mtg_utils").joinpath("data/second_casts.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == TABLE_SHA256
    kinds = json.loads(raw)["kinds"]
    assert set(kinds) == {"flashback", "harmonize", "warp", "rebound", "paradigm"}
    for kind, costs in kinds.items():
        for row in costs.values():
            # a row for each own turn of the first cast, as long as turns are left
            assert [len(cells) for cells in row["again"]] == list(range(15, 0, -1))
            shares = [share for cells in row["again"] for share in cells]
            assert all(0 <= share <= 1 for share in shares) or kind == ct.PARADIGM


# ── the general share, by the kind and the cost ──────────────────────────────────
# invariant: the kinds' reading, which no card's own count moves
def test_a_dear_second_cast_comes_late_and_seldom():
    reaches, cls = LIMITED.reaches, im.arrival_class("spell")
    first = LIMITED.arrival.turns(4, reaches, cls)
    casts = sum(share * reaches[turn] for turn, share in first)

    def again(cost: float, kind: str = "flashback") -> tuple[float, float]:
        turns = im.cast_again(LIMITED, cost, kind).arrival.turns(4, reaches, cls)
        seen = {turn: share * reaches[turn] for turn, share in turns}
        total = sum(seen.values())
        return total / casts, sum(turn * n for turn, n in seen.items()) / total

    (cheap, soon), (dear, late) = again(3), again(7)
    # by the table: .636 and .262 of all first casts, whenever they came
    assert 0.55 <= cheap <= 0.68
    assert 0.2 <= dear <= 0.32
    assert late > soon + 1
    # nobody counted ten mana: the nearest counted cost, nine; of a warp card nobody
    # counted eight: of seven and nine, as near, the dearer
    assert again(10) == again(9)
    assert again(8, "warp") == again(9, "warp") != again(7, "warp")
    # nor escape: as flashback's of the same cost
    assert again(4, "escape") == again(4)
    # paradigm's copy is cast again on every turn after
    assert again(0, "paradigm")[0] > 1


def test_a_cell_of_the_table_is_a_share_of_the_copies_still_waiting():
    """A four-mana flashback first cast on own turn 5: what the row leaves is what was
    never cast again, and no copy is cast twice."""
    row = ct.comes_again("flashback", 4)[4]
    waits, again = 1.0, 0.0
    for share in row:
        again, waits = again + waits * share, waits * (1 - share)
    assert again + waits == pytest.approx(1)
    got = im.cast_again(LIMITED, 4, "flashback").arrival._after(5, 16)
    assert sum(share for _turn, share in got) == pytest.approx(again)
    assert [turn for turn, _share in got] == list(range(5, 16))


def test_a_share_nobody_counted_there_says_so():
    limited, brawl = im.BOARDS["limited"], im.BOARDS["brawl"]

    def words(name: str, board: im.Board) -> set[str]:
        return {w for f in _second(name, board) for w in f.words}

    said = {ct.AGAIN_CARRIED, ct.AGAIN_AS_FLASHBACK}
    # its own copies were counted on limited; on Brawl nobody's were
    assert not words("Think Twice", limited) & said
    assert words("Think Twice", brawl) & said == {ct.AGAIN_CARRIED}
    # a kind with no count of its own, and one of its cards that has one
    assert words("Woe Strider", limited) & said == {ct.AGAIN_AS_FLASHBACK}
    assert words("Woe Strider", brawl) & said == said
    assert not words("Nethergoyf", limited) & said


def test_the_readout_says_how_often_a_card_was_cast_again():
    think, drawn = (testkit.test_card(name) for name in ("Think Twice", "Divination"))
    limited = im.BOARDS["limited"]
    assert vr.casts_said(think, limited).startswith(
        "counted: 0.79 a copy, 0.53 cast again, 109,109 copies"
    )
    assert "cast again" not in vr.casts_said(drawn, limited)


# ── the hand values (hand.py), through the registry's read ────────────────────────
HAND = [
    # name, board, part, unit, hand, tolerance
    ("Think Twice", "limited", "flashback", "card draw: yours", fm.CARDS, 0.466376, 0.005),
    ("Think Twice", "brawl", "flashback", "card draw: yours", fm.CARDS, 0.346015, 0.005),
    ("Think Twice", "commander", "flashback", "card draw: yours", fm.CARDS, 0.464722, 0.005),
    ("Sever the Bloodline", "limited", "flashback", "removal: theirs", fm.CREATURES_REMOVED,
     0.178907, 0.03),
    ("Sever the Bloodline", "brawl", "flashback", "removal: theirs", fm.CREATURES_REMOVED,
     0.121464, 0.03),
    ("Sever the Bloodline", "commander", "flashback", "removal: theirs", fm.CREATURES_REMOVED,
     0.314160, 0.005),
    ("Chemister's Insight", "limited", "jumpstart", "card draw: yours", fm.CARDS, 0.763850, 0.005),
    ("Woe Strider", "limited", "escape", "creature body: yours", fm.WIN_POINTS, 3.588822, 0.001),
    # Brawl's own second-cast timing, limited's worth per cast (decision 94)
    ("Woe Strider", "brawl", "escape", "creature body: yours", fm.WIN_POINTS, 2.627301, 0.001),
    ("Ephemerate", "limited", "rebound", "removal: yours: re-entered", fm.BLINKS, 0.653387,
     0.005),
    ("Whispers of the Muse", "limited", "buyback", "card draw: yours", fm.CARDS, 0.350650, 0.005),
    ("Whispers of the Muse", "commander", "buyback", "card draw: yours", fm.CARDS, 0.400932,
     0.005),
    # the warped body is exiled at the turn's end: its draw is what is read again
    # (shapes-4), at your own end step of that whole turn, not half of it
    ("Haliya, Guided by Light", "limited", "warp", "card draw: yours", fm.CARDS, 0.228418,
     0.005),
    ("Haliya, Guided by Light", "commander", "warp", "card draw: yours", fm.CARDS, 0.231161,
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
    on = im.cast_again(BRAWL, cost, "escape")
    assert again == pytest.approx(bp.presence(card, on).value)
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
    # Brawl's draw read again
    assert _between(row.number or 0, 0.182167)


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
        ct.comes_again,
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
        # the creatures tapped for a sorcery's second cast: how often, no figure of it
        "_analysis/links/prices.py",
    ]
    assert sorted(k for k, t in texts.items() if "second_cast(" in t) == [
        "_analysis/links/cast_turn.py",
        "_analysis/links/cost_impact.py",
        "_analysis/links/families.py",
        # whether the life of a keyword's cost is the second cast's, never its number
        "_analysis/links/life_impact.py",
        # a warped copy's stay begins with its later cast
        "_analysis/links/own_casts.py",
        "_analysis/links/prices.py",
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
