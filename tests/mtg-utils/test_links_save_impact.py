"""The one-shot saves (``links.save_impact``; the owner's decisions 40 and 73, G249;
ADR-0070's amendment "one-shot protection instants"): an instant saving one chosen
creature of yours, per seen copy, read from M-P3 (``data/protection_saves.json``):
points of win chance (the protection family's number) and four events beside, never
added.

Every hand value below was computed by the plan's own script
(``~/mtg/tuner-work/cause-graph/impact/protection-p3a/plan/hand.py``) from the inputs
file and the board, never by this number's code: per cell, each frame's share of seen
copies times its events per single cast (the no-attack removal frame from the verb
group's row, the no-removal frames from the sub-row's row, a pooled frame its
whose-turn's, a lasting rider's attack frames left out); points = kept x V-bar, V-bar
the kept average creature's stock from the next turn averaged over the instant's cast
turns; off limited, the events times the board's casts of a seen copy over limited's
and V-bar on the board's own cast turns and game length."""

from __future__ import annotations

import ast
import hashlib
import inspect
import pathlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import protection_impact as pi
from mtg_utils._analysis.links import save_impact as si

LIMITED, BRAWL, COMMANDER = (im.BOARDS[b] for b in ("limited", "brawl", "commander"))
EVENTS = ("kept", "kills", "life_kept", "damage")


def _between(value: float, hand: float) -> bool:
    """Inside 0.5% either side of the hand value."""
    lo, hi = sorted((hand * 0.995, hand * 1.005))
    return lo < value < hi


def _read(name: str, board: im.Board) -> pi.Protected:
    return pi.protected(testkit.test_card(name), board)


def _check(got: pi.Protected, hand: tuple[float, float, float, float, float]) -> None:
    """``hand`` = (points, kept, kills, life kept, damage); a 0 is exactly 0."""
    for value, want in zip(
        (got.yours, got.kept, got.kills, got.life, got.damage), hand, strict=True
    ):
        assert value == 0 if want == 0 else _between(value, want)


# ── the inputs file ────────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/protection_saves.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "aab51ab7160008b7773742a4e7e5aaf0e45e59dbfb9113beff659d2a1d3fde15"
    )


def test_the_input_says_what_it_is():
    data = si.save_inputs()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["statuses"]["per_cast"].startswith("MEASURED")
    assert meta["statuses"]["per_seen"].startswith("STATED")
    assert meta["statuses"]["brawl_commander"].startswith("CARRIED (decision 73)")
    assert len(meta["sets"]) == 25
    digests = {s["name"]: s["sha256"] for s in meta["sources"]}
    # the run, its report and the reconciliation that re-derived it (rulings digest,
    # "M-P3: RECONCILED")
    assert digests == {
        "measure": "7288a00c33246e656d41c5e3fc2f1c3e412ad20d25a351e4272d227b60438e6e",
        "report": "7182989a21f2409286acabf26560fdf3346844ad511a25c3d575ad3ca30abc34",
        "reconciled": "2b930fa52b986ee5c694e7cd2a00f4a8fdc14491d270cadab323a9e69cc8ed1a",
    }
    assert len(data["known_answers"]) == 6
    assert all(line.endswith("PASS") for line in data["known_answers"])


def test_three_cells_against_the_run_json():
    """Three cells of the run (its full floats)."""
    data = si.save_inputs()
    assert data["frames"]["ONE|ALL|aimed"]["R|oppo_noattack"]["kept"] == (
        0.7303605473136382
    )
    assert data["cells"]["ONE|kw|destroy"]["share"]["C|oppo_attack"] == (
        0.16150256158326898
    )
    assert data["frames"]["ONE|kw|ALL"]["C|oppo"]["kills"] == 0.49484986672230524
    assert data["frames"]["ONE|kw|ALL"]["C|oppo_noattack"]["pooled"] == "C|oppo"


@pytest.mark.parametrize("row", sorted(si.save_inputs()["cells"]))
def test_the_cells_give_the_runs_own_per_seen_figure(row):
    """Each ONE row's own frames, by the run's read (a pooled frame reads its
    whose-turn's, an unread or printed-not-read one 0), reproduce the run's own
    per-seen events."""
    data = si.save_inputs()
    frames = data["frames"][row]

    def fig(frame: str, event: str) -> float:
        x = frames.get(frame)
        if not x or not x["read"]:
            return 0.0
        if x["pooled"]:
            x = frames.get(x["pooled"])
            if not x or not x["read"] or x["pooled"]:
                return 0.0
        return 0.0 if event in x["printed_not_read"] else x[event]

    cell = data["cells"][row]
    for event in EVENTS:
        got = sum(share * fig(f, event) for f, share in cell["share"].items())
        assert got == pytest.approx(cell["per_seen"][event], abs=1e-12)


# ── the number, on real cards ──────────────────────────────────────────────────────
# hand.py's (points, kept, kills, life kept, damage) per seen copy
@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.426520, 0.048618, 0.095122, 0.346848, -0.005422)),
        (BRAWL, (0.356862, 0.040375, 0.078995, 0.288043, -0.004503)),
        (COMMANDER, (0.405521, 0.045264, 0.088560, 0.322921, -0.005048)),
    ],
)
def test_a_pump_with_hexproof_reads_its_cell(board, hand):
    """Shore Up ({U}: +1/+1 and hexproof, untap it): ONE|pt|aimed, Blossoming
    Defense's cell. Its kept is the removal frame alone (pt's combat kept is printed,
    not read); points = kept x V-bar (8.772881 on limited). Excludes V-bar at the
    stock of the cast turn (0.471826), limited's events on Brawl (0.048618) and
    limited's V-bar on Brawl (0.354207)."""
    got = _read("Shore Up", board)
    assert {p.cell for p in si.saves(testkit.test_card("Shore Up"), board).parts} == {
        "ONE|pt|aimed"
    }
    _check(got, hand)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.460450, 0.052486, 0.093857, 0.268383, -0.018519)),
        (BRAWL, (0.385251, 0.043587, 0.077944, 0.222881, -0.015379)),
        (COMMANDER, (0.437780, 0.048865, 0.087382, 0.249869, -0.017241)),
    ],
)
def test_a_destroy_shield_reads_its_verb_groups_removal_frame(board, hand):
    """Divine Resilience ({W}: indestructible; kicked, all your creatures):
    ONE|kw|destroy, Horrid Vigor's cell, marked kicked (G249.7). The removal frame
    from ONE|ALL|destroy, the no-attack frame pooled over the opponent's turns.
    Excludes the removal frame from ONE|ALL|ALL (kept 0.052940), the pooled frame
    read as 0 (0.051020) and the run's own kw/destroy per seen (0.037039)."""
    got = _read("Divine Resilience", board)
    _check(got, hand)
    assert si.KICKED_OR_X in got.marks
    assert si.POOLED in got.marks


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.536272, 0.061128, 0.056113, 0.287042, -0.006561)),
        (BRAWL, (0.448689, 0.050765, 0.046600, 0.238379, -0.005449)),
        (COMMANDER, (0.509869, 0.056912, 0.052243, 0.267244, -0.006108)),
    ],
)
def test_a_lasting_rider_reads_its_row_whole(board, hand):
    """Snakeskin Veil (a +1/+1 counter) and Royal Treatment (a Role token), ONE|ctr|
    aimed: the combat of the turn it is cast too, counted with the counter there
    (G796). Excludes the no-attack frames alone (kept 0.043815, killed 0). The Role's
    own ward {1} on the turns after stands beside it, .03 to .12 points."""
    got = _read("Snakeskin Veil", board)
    _check(got, hand)
    role = _read("Royal Treatment", board)
    _check(replace(role, yours=got.yours), hand)
    assert 0.03 < role.yours - got.yours < 0.12
    assert si.RIDER_INFO in got.marks


def test_a_life_link_of_its_own_reads_no_life_kept():
    """Tamiyo's Safekeeping gains 2 life (the life family counts it): its life kept
    reads 0 with its mark (G249.8); Gods Willing, the same cell with no life link,
    reads the cell's 0.134106 on limited."""
    tamiyo, gods = (
        _read("Tamiyo's Safekeeping", LIMITED),
        _read("Gods Willing", LIMITED),
    )
    _check(tamiyo, (0.306015, 0.034882, 0.047237, 0.0, -0.006792))
    assert si.LIFE_INFO in tamiyo.marks
    _check(gods, (0.306015, 0.034882, 0.047237, 0.134106, -0.006792))
    assert si.LIFE_INFO not in gods.marks


# invariant: what stays unread here is unread on the base too
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Adanto Vanguard", si.GIVES_UP),
        # its own body for a turn is saved in that body's turns (p4-worth-1)
        ("Gideon, Ally of Zendikar", si.ITS_OWN_BODY),
        ("Basri, Tomorrow's Champion", si.WHEN),
        ("Blizzard Brawl", si.NOT_INSTANT),
        ("Legolas's Quick Reflexes", si.WITH_LEAVE),
        ("Fog", si.FOG),
        ("Crumb and Get It", si.CONDITIONAL),
    ],
)
@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_one_shot_out_of_the_row_reads_nothing_with_its_word(name, word, board):
    got = si.saves(testkit.test_card(name), board)
    assert (got.points, got.kept, got.kills, got.life, got.damage) == (0, 0, 0, 0, 0)
    assert got.status == ""
    assert word in got.words
    assert word in _read(name, board).words


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_a_sized_part_is_stated_and_names_its_inputs(board):
    got = si.saves(testkit.test_card("Shore Up"), board)
    assert got.status == si.STATED == _read("Shore Up", board).status
    assert {si.AS_PLAYED, si.UNREAD_FRAMES, si.SELECTED} <= set(got.marks)
    assert (si.ONE_OPPONENT in got.marks) == (board is COMMANDER)
    inputs = dict(got.inputs)
    assert inputs[si.CARRIED_CASTS] == inputs[si.WORTH] == si.STATED
    if board is LIMITED:
        assert inputs[si.PER_CAST] == inputs[si.FRAME_MIX] == si.MEASURED
        assert inputs[si.CASTS] == si.MEASURED
    else:
        assert inputs[si.PER_CAST] == inputs[si.FRAME_MIX] == si.CARRIED
        assert inputs[si.CASTS] == si.STATED


# ── the coverage row and the readout ───────────────────────────────────────────────
def test_the_save_is_covered_where_the_number_sizes_it():
    rows = [
        a
        for a in ac.classify(fm.card_row(testkit.test_card("Shore Up")))
        if "protection" in a.families.split(",")
    ]
    assert rows
    assert {a.cls for a in rows} == {ac.A}


def test_the_readout_prints_the_events_in_their_own_units():
    fam = next(
        f
        for f in vr.card_readout(testkit.test_card("Shore Up"), LIMITED).families
        if f.family == "protection"
    )
    units = {f.part: f.unit for f in fam.figures}
    assert units == {
        "yours": fm.WIN_POINTS,
        "yours, kept by a save": fm.CREATURES_KEPT,
        "theirs, killed in the saved combat": fm.CREATURES_REMOVED,
        "your life kept by a save": fm.LIFE_POINTS,
        "their life lost in the saved combat": fm.LIFE_POINTS,
    }


# ── the house rules ────────────────────────────────────────────────────────────────
def test_the_code_holds_no_input_number_of_its_own():
    """Every figure comes from ``data/protection_saves.json`` or the board: the
    module's only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(si))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing on the swap loop's path: the protection number dispatches to
    it, the families registry names it for the coverage rows and the readout."""
    root = pathlib.Path(inspect.getfile(si)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "save_impact.py"
        and "save_impact" in path.read_text(encoding="utf-8")
    )
    assert readers == [
        # its word of a save the body it saves already counts
        "_analysis/links/ability_classes.py",
        # a counter beside a counted save begins the turn after it (G796)
        "_analysis/links/boost_impact.py",
        "_analysis/links/families.py",
        "_analysis/links/paid.py",  # its word of a save nothing is seen to ask for
        "_analysis/links/protection_impact.py",
    ]
