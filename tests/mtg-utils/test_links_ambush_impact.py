"""The flash ambush (``links.ambush_impact``; the owner's decision 66; ADR-0070's
amendment "the flash ambush"): a flash creature's arrival on the opponent's turn,
three events per seen copy never added, read from M-F (``data/flash_ambush.json``).

Every hand value below was computed by the plan's own script
(``~/mtg/tuner-work/cause-graph/impact/flash-ambush-number/plan/hand.py``) from the
inputs file and the board, never by this number's code: per band, each timing's
arrival share times its cell's events per single arrival, summed over the two
timings (life kept over the shares of ids with no life link); off limited, times the
board's casts of a seen copy over limited's (``impact.cast_by``, the creature class)."""

from __future__ import annotations

import ast
import hashlib
import inspect
import pathlib
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis import value_readout as vr
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import ambush_impact as am
from mtg_utils._analysis.links import body_presence as bp
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im

LIMITED, BRAWL, COMMANDER = (im.BOARDS[b] for b in ("limited", "brawl", "commander"))


def _between(value: float, hand: float) -> bool:
    """Inside 0.5% either side of the hand value."""
    lo, hi = sorted((hand * 0.995, hand * 1.005))
    return lo < value < hi


def _read(name: str, board: im.Board) -> am.Ambush:
    return am.ambush(testkit.test_card(name), board)


# ── the inputs file ────────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/flash_ambush.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "9e69bba0fcc1cd5c713764c79a4b9cf3aed498c25804462baa6db70bc038cbd6"
    )


def test_the_input_says_what_it_is():
    data = am.ambush_inputs()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["statuses"]["per_arrival"].startswith("MEASURED")
    assert meta["statuses"]["per_seen"].startswith("STATED")
    assert meta["statuses"]["saved"].startswith("INSIDE THE CONTROL'S ERROR")
    assert len(meta["sets"]) == 25
    digests = {s["name"]: s["sha256"] for s in meta["sources"]}
    # the re-derived run (rulings digest, "THE FLASH AMBUSH MEASUREMENT (M-F): DONE
    # AND RE-DERIVED") and the blind re-derivation's answer
    assert digests == {
        "measure": "2c293ee885c4d00118a51374e9a0cbbc9c5ad569afce49195e83c6472a658b21",
        "report": "4ec71009708890455e14e5ec2a1ffb481cb90ae912b8c112f02cd924eb462974",
        "rederive": "0e7107fd3bccf39dab8c6ce5207cc1482c923821856be68d579a2a3b780d749c",
        "own_counts": hashlib.sha256(
            files("mtg_utils").joinpath("data/own_counts.json").read_bytes()
        ).hexdigest(),
    }
    assert all(line.endswith("PASS") for line in data["known_answers"])
    # the run's bands are the body presence file's own edges (``body_presence.band``)
    assert meta["bands"] == bp.body_presence_input()["meta"]["bands"]
    assert not any(
        cell["thin"] for row in data["rows"].values() for cell in row["tau"].values()
    )


def test_three_cells_against_the_run_json():
    """Three cells of the run's rows (its full floats)."""
    rows = am.ambush_inputs()["rows"]
    assert rows["MAIN|small"]["tau"]["oppo_attack"]["kills"] == 0.2817475291951599
    assert rows["MAIN|large"]["share"]["oppo_noattack"] == 0.18671068838450178
    assert rows["MAIN|medium"]["tau"]["oppo_noattack"]["life_kept"] == (
        -0.007560212659958669
    )


@pytest.mark.parametrize("row", ["MAIN|small", "MAIN|medium", "MAIN|large", "MAIN|ALL"])
def test_the_cells_give_the_runs_own_per_seen_figure(row):
    """The formula over the cells reproduces the run's per-seen kills and life kept
    (kills over every id's share, life kept over the shares of ids with no life
    link): the two timings, each share times its cell."""
    r = am.ambush_inputs()["rows"][row]
    for event, share in (("kills", "share"), ("life_kept", "share_nolink")):
        got = sum(r[share][t] * r["tau"][t][event] for t in r[share])
        assert got == pytest.approx(r["per_seen"][event], abs=1e-12)


# ── the number, on real cards ──────────────────────────────────────────────────────
# hand.py's (kills, kept, life) per seen copy
@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.101385, 0.312906)),
        (BRAWL, (0.094772, 0.292497)),
        (COMMANDER, (0.096145, 0.296734)),
    ],
)
def test_a_small_body_reads_its_band_at_both_timings(board, hand):
    """Spectral Sailor (1/1, mana value 1): band small. Excludes the attack timing
    alone (0.0966 kills), the pooled row (0.1065) and the medium band (0.1130); on
    Brawl and Commander the board's casts of a seen copy over limited's (0.9348,
    0.9483)."""
    got = _read("Spectral Sailor", board)
    assert got.row == "MAIN|small"
    assert _between(got.kills, hand[0])
    assert _between(got.life, hand[1])
    assert got.kept == 0


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.113000, 0.291657)),
        (BRAWL, (0.082203, 0.212169)),  # from the code
        (COMMANDER, (0.089071, 0.229897)),  # from the code
    ],
)
def test_a_medium_body_reads_its_band(board, hand):
    """Restoration Angel (3/4, mana value 4): band medium. Excludes the small band
    (0.1014), the large (0.1163) and, off limited, limited's own figure."""
    got = _read("Restoration Angel", board)
    assert got.row == "MAIN|medium"
    assert _between(got.kills, hand[0])
    assert _between(got.life, hand[1])


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.116295, 0.351499)),
        (BRAWL, (0.062848, 0.189957)),  # from the code
        (COMMANDER, (0.085481, 0.258364)),  # from the code
    ],
)
def test_a_large_body_reads_its_band_and_its_boards_casts(board, hand):
    """Jin-Gitaxias, Core Augur (5/4, mana value 10): band large; on Brawl the casts
    of a seen copy are 0.5437 of limited's, on Commander 0.7396 (a ten-drop is cast
    less often than a one-drop: Spectral Sailor's 0.9348)."""
    got = _read("Jin-Gitaxias, Core Augur", board)
    assert got.row == "MAIN|large"
    assert _between(got.kills, hand[0])
    assert _between(got.life, hand[1])


@pytest.mark.parametrize(
    ("name", "row", "hand"),
    [
        ("Snapcaster Mage", "MAIN|small", (0.101385, 0.312906)),
        ("Vendilion Clique", "MAIN|small", (0.101385, 0.312906)),
        ("Enduring Curiosity", "MAIN|medium", (0.113000, 0.291657)),
        ("Gandalf the White", "MAIN|large", (0.116295, 0.351499)),
    ],
)
def test_the_band_is_the_printed_power_and_toughness(name, row, hand):
    """3/1 is small (4), 4/3 medium (7), 4/5 large (9): the body presence file's
    edges."""
    got = _read(name, LIMITED)
    assert got.row == row
    assert _between(got.kills, hand[0])
    assert _between(got.life, hand[1])


def test_saved_reads_nothing_with_its_word():
    """Your creatures kept lie inside the control's error at every band (about
    +-0.05 an arrival; large's attack timing reads +0.059): 0 with its word, never
    the cover."""
    got = _read("Gandalf the White", LIMITED)
    assert got.kept == 0
    assert am.KEPT_IN_ERROR in got.words
    assert got.cover == got.life


@pytest.mark.parametrize(
    ("name", "kills"),
    [("Night Nurse, Healer of Heroes", 0.101385), ("Agent Venom", 0.113000)],
)
def test_a_life_link_of_its_own_reads_no_life_kept(name, kills):
    """Printed lifelink (Night Nurse) and a life loss of its own (Agent Venom): M-F
    read life kept over ids with no life link, so life kept is 0 with its word; the
    kills stand."""
    got = _read(name, LIMITED)
    assert got.life == 0
    assert am.OWN_LIFE_LINK in got.words
    assert _between(got.kills, kills)


def test_only_the_flash_faces_own_links_take_life_kept_away():
    """Hydroelectric Specimen // Hydroelectric Laboratory: the land face pays 3 life
    as it enters; the flash creature face has no life link, so life kept stands (the
    review's hand value, medium band; its mutation that read the links of every face
    survived before this test)."""
    got = _read("Hydroelectric Specimen // Hydroelectric Laboratory", LIMITED)
    assert am.OWN_LIFE_LINK not in got.words
    assert _between(got.kills, 0.113000)
    assert _between(got.life, 0.291657)


def test_an_enters_trigger_another_number_counts_stays_beside():
    """Restoration Angel's blink is the removal family's (permanents of yours
    re-entered), Vendilion Clique's draw the card draw's: the ambush is read beside
    them in its own units, never added."""
    angel = vr.card_readout(testkit.test_card("Restoration Angel"), LIMITED)
    labels = {f.family: f for f in angel.families}
    assert {"removal", "flash ambush"} <= set(labels)
    assert {f.unit for f in labels["flash ambush"].figures} == {
        fm.CREATURES_REMOVED,
        fm.LIFE_POINTS,
    }
    assert all(f.unit == fm.BLINKS for f in labels["removal"].figures)
    clique = vr.card_readout(testkit.test_card("Vendilion Clique"), LIMITED)
    assert {"card draw", "flash ambush"} <= {f.family for f in clique.families}


# invariant: the MAIN rows' exclusions hold for a counted-kill body too
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Tishana's Tidebinder", am.CAST_ON_A_SPELL),
        ("Transcendent Dragon", am.CAST_ON_A_SPELL),
        # (Ertai Resurrected left the list: its counter is one mode of two, so another
        # mode ambushes, row K's life kept: test_links_p2_effects_2.py)
        ("Mithril Coat", am.NONCREATURE),
        ("The Wandering Emperor", am.NONCREATURE),
        ("Dog Umbra", am.NONCREATURE),
    ],
)
@pytest.mark.parametrize("board", [LIMITED, BRAWL])
def test_a_card_out_of_the_population_reads_nothing_with_its_word(name, word, board):
    got = _read(name, board)
    assert got.face
    assert (got.row, got.kills, got.kept, got.life, got.status) == ("", 0, 0, 0, "")
    assert got.word == word


def test_a_card_printing_no_flash_has_no_ambush():
    assert _read("Grizzly Bears", LIMITED) == am.Ambush("")
    assert fm.card_row(testkit.test_card("Grizzly Bears"))["ambush"] is None


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_a_sized_part_is_stated_and_names_its_inputs(board):
    got = _read("Spectral Sailor", board)
    assert got.status == am.STATED
    assert am.AS_PLAYED in got.marks
    inputs = dict(got.inputs)
    assert inputs[am.CARRIED_ARRIVALS] == am.STATED
    if board is LIMITED:
        assert inputs[am.PER_ARRIVAL] == inputs[am.ARRIVAL_SHARE] == am.MEASURED
        assert am.CASTS not in inputs
    else:
        assert inputs[am.PER_ARRIVAL] == inputs[am.TIMING_MIX] == am.CARRIED
        assert inputs[am.CASTS] == am.STATED


# ── the coverage row and the readout ───────────────────────────────────────────────
def _flash_rows(name: str, rules: ac.Rules = ac.DEFAULT) -> list[ac.Ability]:
    row = fm.card_row(testkit.test_card(name))
    return [
        a
        for a in ac.classify(row, rules)
        if a.keyword == "Flash" or a.group == "keyword:Flash"
    ]


def test_the_flash_row_is_covered_where_the_number_sizes_it():
    (sailor,) = _flash_rows("Spectral Sailor")
    assert (sailor.cls, sailor.families, sailor.input) == (ac.A, ac.AMBUSH, am.STATED)
    assert _between(sailor.number or 0, 0.292497)  # Brawl's life kept, the larger part


def test_a_flash_row_on_a_card_that_is_no_creature_is_learned():
    """The number leaves it out; its worth is the refit's (the learned kind)."""
    (row,) = _flash_rows("Mithril Coat")
    assert (row.cls, row.kinds) == (ac.W, ("flash",))


def test_a_flash_row_whose_kill_another_number_counts_is_a_quick_reading():
    """Row K's life kept is a number (quick pass); the kill stays another number's.
    A card with a life link of its own (Orcish Bowmasters' damage) reads it too."""
    (row,) = _flash_rows("Brazen Borrower // Petty Theft")
    assert (row.cls, row.families, row.input) == (ac.A, ac.AMBUSH, "quick pass")
    (row,) = _flash_rows("Orcish Bowmasters")
    assert (row.cls, row.families, row.input) == (ac.A, ac.AMBUSH, "quick pass")


def test_the_census_rules_keep_their_own_reading_of_flash():
    """The census's own definitions (``Rules.census``: its families only, its C1)
    read no ambush."""
    row = fm.card_row(testkit.test_card("Spectral Sailor"))
    census = ac.classify(row, ac.Rules.census())
    assert "C1 timing permission" in {a.sub for a in census}
    assert ac.AMBUSH not in {a.families for a in census}


def test_the_readout_prints_the_family_with_its_words_once():
    sailor = vr.card_readout(testkit.test_card("Spectral Sailor"), LIMITED)
    (fam,) = [f for f in sailor.families if f.family == "flash ambush"]
    assert [f.unit for f in fam.figures] == [fm.CREATURES_REMOVED, fm.LIFE_POINTS]
    assert fam.left == (am.KEPT_IN_ERROR,)
    borrower = vr.card_readout(
        testkit.test_card("Brazen Borrower // Petty Theft"), LIMITED
    )
    (fam,) = [f for f in borrower.families if f.family == "flash ambush"]
    assert [f.unit for f in fam.figures] == [fm.LIFE_POINTS]
    assert fam.left == (am.COUNTED_KILL, am.KEPT_IN_ERROR)


# ── the house rules ────────────────────────────────────────────────────────────────
def test_the_code_holds_no_input_number_of_its_own():
    """Every figure comes from ``data/flash_ambush.json`` or the board: the module's
    only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(am))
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
    the coverage rows and the value readout; the coverage classes read the word
    it gives a flash card that is no creature."""
    root = pathlib.Path(inspect.getfile(am)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "ambush_impact.py"
        and "ambush_impact" in path.read_text(encoding="utf-8")
    )
    assert readers == [
        "_analysis/links/ability_classes.py",
        "_analysis/links/families.py",
    ]
