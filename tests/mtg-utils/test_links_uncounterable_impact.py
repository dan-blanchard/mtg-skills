"""The protection number for "can't be countered", slice P4 (ADR-0070's amendment
"can't be countered: the countered share"; ``links.uncounterable_impact``): the
spell keeps ``p_c(kind, band)`` of each of its own numbers, each in its own unit
(its points added to the protection family's points); a group static counts the
counters your spells of its kind dodge, as events.

Hand values: ``~/mtg/tuner-work/cause-graph/impact/p4-ward/plan/hand.py``
(``hand.txt``): ``p_c`` read straight from the countered-share run's JSON, each
card's own numbers from main's proof-kit dump, not by this code. Ranges: 0.1%
either side (the neighbouring wrong base ``p_c / (1 - p_c)`` is 0.5% to 1.5%
higher)."""

from __future__ import annotations

import ast
import hashlib
import inspect
import pathlib
from importlib.resources import files

import pytest

from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import uncounterable_impact as uk
from mtg_utils.testkit import test_card

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]


def _close(value: float, hand: float) -> bool:
    lo, hi = sorted((hand * 0.999, hand * 1.001))
    return lo <= value <= hi


def _parts(name: str, board: im.Board) -> dict[str, tuple[float, str, str]]:
    return {n: (v, u, s) for n, v, u, s in uk.kept(test_card(name), board).parts}


def test_a_spell_that_cant_be_countered_keeps_p_c_of_each_of_its_numbers():
    """Supreme Verdict ({1}{W}{W}{U} sorcery, "This spell can't be countered.
    Destroy all creatures."): p_c(instant or sorcery, 3-4) 0.00504058 (inferred;
    the part reads unrecorded, as its F)
    times the removal number's two sides, each in creatures removed, never added
    (limited's yours .5352 of it: what a full sweep was counted to take of yours);
    carried on Brawl and Commander (decision 86). Excluded: p_c / (1 - p_c)
    (+0.51%), the creature cell 0.01238 (x2.5)."""
    hand = {
        LIMITED: (0.00970386, 0.00380731, fm.UNRECORDED),
        BRAWL: (0.00462130, 0.00414058, fm.UNRECORDED),
        COMMANDER: (0.02280399, 0.00735586, fm.UNRECORDED),
    }
    for board, (theirs, yours, status) in hand.items():
        parts = _parts("Supreme Verdict", board)
        assert set(parts) == {"leave: theirs", "leave: yours"}
        assert _close(parts["leave: theirs"][0], theirs)
        assert _close(parts["leave: yours"][0], yours)
        assert parts["leave: theirs"][1] == fm.CREATURES_REMOVED
        assert parts["leave: theirs"][2] == status
        got = uk.kept(test_card("Supreme Verdict"), board)
        assert got.points == 0
        assert got.dodged == 0


def test_a_creature_that_cant_be_countered_adds_its_kept_points():
    """Toski, Bearer of Secrets ({3}{G} 1/1): p_c(creature, 3-4) 0.01238124 times
    its body's 5.585623 points = 0.06915691, added to the protection family's
    points (2.498712 -> 2.567869); its card draw's 0.765331 cards (limited:
    0.8056 hits of your creatures on its later turns out x 0.95; 0.8075 on
    Brawl, 0.8168 on Commander) kept apart, 0.00947575 cards. Excluded: P1 alone 2.3107, p_c / (1 - p_c)
    0.06753. Brawl and Commander read the body on their own cast timing with
    limited's worth per cast (the owner's decision 94): p_c times its body's
    4.333134 (Brawl) = 0.05364955, 4.530368 (Commander) = 0.05609155."""
    hand = {
        # the same steps at the counted casts of both halves of a card: 1 to 1.1% up
        LIMITED: (0.00958370, 0.06915691, 2.567869),
        BRAWL: (0.00949833, 0.05364955, 2.095769),
        COMMANDER: (0.00960685, 0.05609155, 2.078787),
    }
    for board, (cards, body, yours) in hand.items():
        parts = _parts("Toski, Bearer of Secrets", board)
        assert _close(parts["body: yours"][0], body)
        assert parts["body: yours"][1] == fm.WIN_POINTS
        assert _close(parts["draw: yours"][0], cards)
        assert parts["draw: yours"][1] == fm.CARDS
        got = pi.protected(test_card("Toski, Bearer of Secrets"), board)
        assert _close(got.yours, yours)


def test_a_group_counts_the_counters_its_spells_dodge():
    """Rhythm of the Wild ("Creature spells you control can't be countered"): your
    creature casts over its turns out (the cost family's measured own casts:
    1.347345 on limited, 1.140910 on Brawl, 1.516009 on Commander) times p_c of
    creature spells pooled by the run's casts, 0.01011975: counters dodged, as
    answers stopped. Excluded: every spell's pooled p_c (-23%)."""
    for board, hand in (
        (LIMITED, 0.01363480),
        (BRAWL, 0.01154572),
        (COMMANDER, 0.01534164),
    ):
        got = pi.protected(test_card("Rhythm of the Wild"), board)
        assert _close(got.stops, hand)
        assert got.yours == 0
    assert pi.protected(test_card("Rhythm of the Wild"), LIMITED).status == pi.MEASURED
    assert pi.protected(test_card("Rhythm of the Wild"), BRAWL).status == pi.CARRIED


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Lier, Disciple of the Drowned", uk.SYMMETRIC),
        ("Veil of Summer", uk.FOR_A_TURN),
        ("Domri, Anarch of Bolas", uk.FOR_A_TURN),  # "spells you cast this turn"
    ],
)
def test_a_line_the_number_does_not_read_reads_nothing_with_its_word(name, word):
    """Lier's "Spells can't be countered" reaches every player's spells (the
    opponents' part unread); Veil of Summer's lasts a turn (its casts unread)."""
    card = test_card(name)
    (link,) = [lk for lk in pi.pr.card_protection_links(card) if lk.verb == uk.VERB]
    part = pi.link_protected(link, card, LIMITED)
    assert (part.value, part.word) == (0, word)


def test_the_registry_reads_each_kept_part_in_its_own_unit():
    """The protection row: Supreme Verdict's link is sized by its first kept part
    (creatures removed), its status unrecorded (its F's: the removal figure has none); the readout prints each kept part
    as INFO in its own unit."""
    (fam,) = [f for f in fm.FAMILIES if f.name == "protection"]
    rows = fm.link_rows(fam, test_card("Supreme Verdict"), LIMITED)
    (row,) = [r for _l, r in rows if r["verb"] == uk.VERB]
    assert row["state"] == "sized"
    assert _close(row["value"], 0.00970386)
    assert row["input"] == fm.UNRECORDED
    assert fam.read is not None
    figures = {f.part: f for f in fam.read(test_card("Supreme Verdict"), LIMITED, None)}
    kept = figures["kept from a counter: leave: theirs"]
    assert kept.unit == fm.CREATURES_REMOVED
    assert kept.words == (uk.KEPT_INFO,)
    assert _close(kept.value, 0.00970386)


# ── the inputs file ─────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/countered_share.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "8d587982f3ea484231d08de7e84589222a990713f26a3552728677fb27eb3f1b"
    )


def test_the_input_says_what_it_is():
    meta = uk.countered_share_input()["meta"]
    assert meta["bands"] == ["0-2", "3-4", "5+"]
    assert [s["path"].rsplit("/", 1)[-1] for s in meta["sources"]] == [
        "countered_share.json",
        "report.txt",
        "countered_share_inputs.py",
    ]
    assert meta["sources"][0]["sha256"] == (
        "9394fb0efda315f65b92966a185461f17586f43746e5a4ea3840cc067bd07c18"
    )
    assert uk.countered_share_input()["status"] == {
        "creature": "measured",
        "other": "measured",
        "instant or sorcery": "inferred",
    }


def test_three_cells_against_the_run_json():
    """The run's main part, read by hand from its countered_share.json."""
    p_c = uk.countered_share_input()["p_c"]
    assert p_c["creature"]["3-4"] == pytest.approx(0.01238123542639411, abs=1e-15)
    assert p_c["other"]["0-2"] == pytest.approx(0.0032503684288238874, abs=1e-15)
    assert p_c["instant or sorcery"]["5+"] == pytest.approx(
        0.008349612930348468, abs=1e-15
    )


# ── the house rules ─────────────────────────────────────────────────────────────
def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(uk))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by the protection number and the registry alone: no lane, row, need
    page or swap reads it."""
    root = pathlib.Path(inspect.getfile(uk)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "uncounterable_impact.py"
        and "uncounterable_impact" in path.read_text(encoding="utf-8")
    )
    assert readers == [
        "_analysis/links/families.py",
        "_analysis/links/protection_impact.py",
    ]


@pytest.mark.parametrize(
    ("name", "part"),
    [
        ("Toski, Bearer of Secrets", "draw: yours"),
        ("Surrak, Elusive Hunter", "draw: yours"),
    ],
)
def test_a_kept_part_is_never_better_than_the_number_it_keeps(name, part):
    """The kept part's status is the worse of the share's and F's as the readout
    reads F (``families.figure_status``): the draw number's figure reads STATED
    through its links' inputs, so the part kept of it reads stated, not the share's
    measured (decision 25)."""
    for board in (LIMITED, BRAWL, COMMANDER):
        assert _parts(name, board)[part][2] == uk.STATED


def test_a_kept_part_of_an_unrecorded_figure_reads_unrecorded():
    """Supreme Verdict's removal figure has no status of its own and no sized link's
    input to take one from (``families.UNRECORDED``): the kept part of it reads
    unrecorded, never the share's inferred or carried. Toski's draw part, whose F
    is stated, stays stated."""
    assert uk.UNRECORDED == fm.UNRECORDED
    for board in (LIMITED, BRAWL, COMMANDER):
        got = _parts("Supreme Verdict", board)
        assert got["leave: theirs"][2] == fm.UNRECORDED
        assert got["leave: yours"][2] == fm.UNRECORDED
        assert _parts("Toski, Bearer of Secrets", board)["draw: yours"][2] == uk.STATED
