"""Extra land plays on the land lead (slice M3; ADR-0070's amendment "extra land
plays: the land lead"): ``data/land_lead.json`` is the output of
``~/mtg/tuner-work/cause-graph/impact/extra-land-plays/plan2/land_lead_inputs.py``
over the land-lead run's own ``land_lead.json`` (run 3, FDN and MKM), its digest
pinned; the hand values are ``plan2/hand.py``'s, which reads the run's file itself
and writes the formula out by hand (``plan2/predict.txt``)."""

from __future__ import annotations

import ast
import hashlib
import inspect
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links.impact import land_lead_input

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]
_BOARDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


# ── the inputs file ─────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/land_lead.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "caa9bf64860e9177dea1a6c7b7560412285d67b13a3f7a7a2fbf83de855f09e7"
    )


def test_the_input_says_what_it_is():
    meta = land_lead_input()["meta"]
    assert meta["boards"] == {
        "limited": "stated",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["sets"] == ["FDN", "MKM"]
    assert meta["measured_one_shot"] == (
        "Kellan, Inquisitive Prodigy // Tail the Suspect"
    )
    digests = {s["path"].rsplit("/", 1)[-1]: s["sha256"] for s in meta["sources"]}
    assert digests["land_lead.json"].startswith("cc9c1ccd")
    assert digests["report.txt"].startswith("36306fb4")
    assert all(len(d) == 64 for d in digests.values())
    # the stated lower end: three times STATE's gap (G261)
    low = meta["range"]["low"]
    assert round(low["one_shot_stated_cells"], 4) == -0.1561
    assert round(low["one_shot_all_cells"], 4) == -0.0914
    assert round(low["static"], 4) == -0.1236
    assert "QUICK PASS" in meta["quick_pass"]


def test_three_cells_against_the_run_json():
    """A one-shot lead cell (h3, own turn 4, u 5), a static cell (k 2, arrived 3,
    out through 4, u 6) and a per-cast take (own turn 4: 884 made of 1,228 casts),
    each the run's own value unchanged."""
    data = land_lead_input()
    assert data["once"]["1"]["lead"]["h3"]["4"]["5"] == 0.4724359102443703
    assert data["static"]["2"]["3"]["4"]["6"] == 0.05553341270915218
    cast = data["once"]["1"]["per_cast"]["4"]
    assert cast["made"] == 0.7198697068403909
    assert cast["casts"] == 1228
    # the offer turn's own cell measured, every offset stated
    assert data["once"]["1"]["status"]["4"]["4"] == "measured"
    assert data["once"]["1"]["status"]["4"]["5"] == "stated"


# ── the hand values ─────────────────────────────────────────────────────────────
#: ``plan2/hand.py``: the point (MIRROR, the upper end), limited / Brawl / Commander
HAND = {
    "Explore": (0.3933, 0.3460, 0.3375),
    "Growth Spiral": (0.3933, 0.3460, 0.3375),
    "Arboreal Grazer": (0.5992, 0.6065, 0.5521),
    "Exploration": (0.6372, 0.7674, 0.7150),
    "Azusa, Lost but Seeking": (0.5902, 0.5945, 0.5591),
    "Dryad of the Ilysian Grove": (0.4700, 0.4760, 0.4453),
}


@pytest.mark.parametrize("name", sorted(HAND))
@pytest.mark.parametrize("board", list(_BOARDS))
def test_the_hand_values(name, board):
    """Within 0.5% of the hand value on each board (the window's reading, mana
    made, Grazer read untapped, Azusa on one play's cells, Explore on the main
    games' pooled lead and Exploration with no take share all fall outside), stated,
    with no word, mana made beside it unmoved."""
    want = HAND[name][list(_BOARDS).index(board)]
    card = testkit.test_card(name)
    got = mu.mana_with_a_use(card, _BOARDS[board])
    assert want * 0.995 < got.yours < want * 1.005
    assert got.status == "stated"
    assert got.left == ()
    assert got.made == mi.mana_made(card, _BOARDS[board])


# invariant: the land lead never reaches mana made (the window stays its reading)
@pytest.mark.parametrize(
    ("name", "made"),
    [
        ("Exploration", 2.1926),
        ("Explore", 0.5362),
        ("Arboreal Grazer", 1.0712),
        ("Azusa, Lost but Seeking", 1.7455),
    ],
)
def test_mana_made_keeps_the_window(name, made):
    assert made - 0.001 < mi.mana_made(testkit.test_card(name), LIMITED) < made + 0.001


def test_a_land_put_tapped_reads_nothing_on_its_own_turn():
    """Arboreal Grazer's land enters tapped: its lead counts from the next own turn
    (G236's odd offer 1); read on its own turn it would be 0.8306 on limited."""
    card = testkit.test_card("Arboreal Grazer")
    assert mu.mana_with_a_use(card, LIMITED).yours < 0.7


def test_a_land_put_from_the_hand_untapped_gets_no_arrival_word():
    """Its own turn is the lead's first cell (G236's odd offer 3)."""
    for name in ("Explore", "Growth Spiral"):
        got = mu.mana_with_a_use(testkit.test_card(name), LIMITED)
        assert got.yours > 0
        assert mu.ARRIVAL not in {word for word, _verb in got.left}


# ── what stays unsized, each with its word ──────────────────────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Burgeoning", mu.PLAY_NO_CELL),
        ("Kiora, the Crashing Wave", mu.PLAY_NO_CELL),
        ("Uro, Titan of Nature's Wrath", mu.PLAY_NO_CELL),
        ("PuPu UFO", mu.PLAY_NO_CELL),
        ("Exploration Broodship", mu.PLAY_CONDITION),
        ("Hearthhull, the Worldseed", mu.PLAY_CONDITION),
        ("Rites of Flourishing", mu.SYMMETRIC),
        ("The Gitrog Monster", mu.PLAY_LANDS_GIVEN),
        ("Fastbond", mu.X_AMOUNT),
    ],
)
@pytest.mark.parametrize("board", sorted(_BOARDS))
def test_what_the_lead_has_no_cell_for_keeps_its_word(name, word, board):
    """The card reads 0 with the word, and so does each early land's own link (the
    coverage row's reading)."""
    card = testkit.test_card(name)
    got = mu.mana_with_a_use(card, _BOARDS[board])
    assert got.yours == 0
    assert word in {w for w, _verb in got.left}
    early = [link for link in mi.counted_links(card) if mi.is_early_land(link)]
    assert early
    for link in early:
        assert mu.link_used(link, card, _BOARDS[board]) == (0.0, word)


# ── the code's own numbers ──────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "fn",
    [
        mi.is_early_land,
        mi.lead_kind,
        mi.lead_cells,
        mi._land_lead,
        mi._lead_once,
        mi._lead_static,
    ],
)
def test_the_lead_holds_no_number_of_its_own(fn):
    tree = ast.parse(inspect.getsource(fn))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}
