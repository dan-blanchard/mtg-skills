"""The boost number for a one-turn boost of one creature, a combat trick
(``links.trick_impact``; ADR-0070's amendment "the boost number: one-turn boosts"):
its inputs file pinned (``data/trick_inputs.json``, written by
``~/mtg/tuner-work/cause-graph/impact/boost-number-b4/trick_inputs.py`` from the trick
run M-T's ``trick_measure.json``); the ability facts the run's population reads
(``BoostLink.targets``, ``unit_effects``, ``key_units``, ``untaps``); each row on a real
card through the public entry, inside a two-sided range around the hand value
(``~/mtg/tuner-work/cause-graph/impact/boost-number-b4/plan/hand.py`` -> ``hand.txt``:
the run's per-seen-copy figures, and for Brawl and Commander the board's arrival over
limited's, from ``data/arrival.json``); every one-turn link the run left out reading
nothing with its word."""

from __future__ import annotations

import ast
import hashlib
import inspect
import pathlib
from dataclasses import replace
from importlib.resources import files

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import boosts as bo
from mtg_utils._analysis.links import families
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import trick_impact as tr

LIMITED, BRAWL, COMMANDER = (im.BOARDS[b] for b in ("limited", "brawl", "commander"))


def _between(value: float, hand: float) -> bool:
    """Inside 0.5% either side of the hand value (a negative one too)."""
    lo, hi = sorted((hand * 0.995, hand * 1.005))
    return lo < value < hi


def _read(name: str, board: im.Board) -> tr.Tricks:
    return tr.tricks(testkit.test_card(name), board)


def _events(got: tr.Tricks) -> tuple[float, float, float]:
    return got.kills, got.kept, got.damage


def _all_between(got: tr.Tricks, hand: tuple[float, float, float]) -> bool:
    return all(_between(v, h) for v, h in zip(_events(got), hand, strict=True))


# ── the inputs file ────────────────────────────────────────────────────────────────
def test_the_data_file_is_the_scripts_byte_for_byte():
    raw = files("mtg_utils").joinpath("data/trick_inputs.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (
        "0e47f1aedb9520276f4fdcc274dfb9e0a43b66cf54d9bf944a8b65bf1cd8a422"
    )


def test_the_input_says_what_it_is():
    data = tr.trick_inputs()
    meta = data["meta"]
    assert meta["boards"] == {
        "limited": "measured",
        "brawl": "carried",
        "commander": "carried",
    }
    assert meta["statuses"]["per_seen"].startswith("STATED")
    assert len(meta["sets"]) == 25
    digests = {s["name"]: s["sha256"] for s in meta["sources"]}
    # the re-derived run (rulings digest, "THE TRICK MEASUREMENT (M-T): DONE")
    assert digests["measure"] == (
        "eb244cab4410bd9bd8cb82c2875b558274328df5b9d11d9338adf3e081abe40a"
    )
    assert digests["report"] == (
        "491bb5b31230a44e87a1ca9a7a05b97b0b521c598a9ff6ef2df46cb3d59335c2"
    )
    assert all(len(d) == 64 for d in digests.values())
    assert all(line.startswith(("PASS", "INFO")) for line in data["known_answers"])
    # the thin bands and groups read their row pooled (the plan's section 7)
    assert data["read"]["R1"] == {"2": "R1", "3-4": "R1|3-4", "5-6": "R1", "7+": "R1"}
    assert data["read"]["R2"] == {
        "strike": "R2|strike",
        "evasion": "R2|evasion",
        "deathtouch": "R2",
        "other": "R2|other",
    }


def test_three_cells_against_the_run_json():
    """Three cells of the run's ``per_seen`` (its full floats), and a cast share."""
    rows = tr.trick_inputs()["rows"]
    assert rows["R1"]["kills"] == 0.09301676448897149
    assert rows["R2|evasion"]["damage"] == 0.8458662876318304
    assert rows["R3"]["saved"] == -0.00614018089788201
    assert round(rows["R1"]["cast_share"], 6) == 0.714986


# ── the ability facts the run's population reads ─────────────────────────────────
# recomputed: hold's level (the Brawl and Commander hand values below were recomputed by the plan's own hand
# script, `impact/boost-number-b4/hand-after-H/hand.py`, from `arrival.json` after the hold's level merged)
@pytest.mark.parametrize(
    ("name", "targets"),
    [("Giant Growth", 1), ("Ajani's Presence", 2), ("Wolf Strike", 2)],
)
def test_a_boost_link_carries_how_many_creatures_its_ability_targets(name, targets):
    """Giant Growth targets one creature; Ajani's Presence "any number of target
    creatures" (a variable count, CR 601.2c: two or more); Wolf Strike its own
    creature and the one it deals damage to."""
    (lk, *_rest) = bo.card_boost_links(testkit.test_card(name))
    assert lk.targets == targets


def test_a_boost_link_carries_its_abilitys_effects_units_and_untap():
    """Defiant Strike's ability pumps and draws, one unit; Violent Urge's delirium is
    a second unit under its key; Aim High's ``SetTapState`` untaps."""
    (lk,) = bo.card_boost_links(testkit.test_card("Defiant Strike"))
    assert (lk.unit_effects, lk.key_units, lk.untaps) == (("Pump", "Draw"), 1, False)
    assert {
        lk.key_units for lk in bo.card_boost_links(testkit.test_card("Violent Urge"))
    } == {2}
    (lk,) = bo.card_boost_links(testkit.test_card("Aim High"))
    assert lk.untaps
    assert "SetTapState" in lk.unit_effects


# ── the rows, by hand ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.093017, 0.223461, 0.662425)),
        (BRAWL, (0.077202, 0.185470, 0.549800)),
        (COMMANDER, (0.086550, 0.207926, 0.616372)),
    ],
)
def test_a_plain_pump_in_a_thin_band_reads_its_row_pooled(board, hand):
    """Giant Growth (+3/+3: band 5-6, thin) reads R1 pooled per seen copy, its creatures
    kept those of two toughness and more (test_links_what_a_pump_gives.py); on Brawl
    and Commander the board's casts of a seen copy over limited's (instant, mana
    value 1). Excludes its own band (0.1054 kills), a delivered share (0.0884) and
    the board's casts over the row's cast share (Commander 0.1119)."""
    assert _all_between(_read("Giant Growth", board), hand)


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.087841, 0.214040, 0.352259)),
        (COMMANDER, (0.076788, 0.187107, 0.307931)),
    ],
)
def test_a_pump_in_a_band_that_is_not_thin_reads_its_band(board, hand):
    """Act of Heroism (untap, +2/+2, an extra block: band 3-4): R1's band 3-4, the
    untap admitted (the ruling on step 0's R-b). Excludes R1 pooled (0.6624
    damage on limited)."""
    assert _all_between(_read("Act of Heroism", board), hand)


@pytest.mark.parametrize(
    ("name", "board", "hand"),
    [
        ("Aim High", LIMITED, (0.134248, 0.292569, 0.228239)),
        ("Aim High", COMMANDER, (0.117354, 0.255752, 0.199517)),
        ("Brute Strength", LIMITED, (0.110500, 0.119257, 1.242392)),
    ],
)
def test_a_pump_with_a_keyword_reads_its_keyword_group(name, board, hand):
    """Aim High (+2/+2 and reach: other) and Brute Strength (+3/+1 and trample: evasion)
    read their R2 group's cells for what they give; R2 pooled is 0.1027 / 0.2436 /
    0.6846."""
    assert _all_between(_read(name, board), hand)


def test_a_conditional_rider_joins_no_band_sum():
    """Groundswell (+2/+2, and +4/+4 more with a land entered this turn): the band
    sums its unconditional links only (R-a): 2 + 2 = 4, band 3-4, so it reads R1|3-4
    (0.087841 / 0.214040 / 0.352259 on limited, `data/trick_inputs.json`). Counting
    the rider makes 4 + 8 = 12, band 7+ (thin), R1 pooled (0.093017 / 0.223461 /
    0.662425): what it adds is a part of its own, at the condition value .7 (row
    R2B.second): 0.352259 + 0.7 x 0.310166 = 0.569375."""
    got = _read("Groundswell", LIMITED)
    assert _all_between(got, (0.091464, 0.220635, 0.564616))  # reads-cond-2
    first = [p for p in got.parts if p.row and tr.RIDER_MARK not in p.marks]
    assert {p.row for p in first} == {"R1|3-4"}
    assert all(tr.CONDITIONAL_RIDER in p.marks for p in first)


def test_a_conditional_keyword_joins_no_keyword_group():
    """Built to Smash (+3/+3, trample only if the creature is an artifact): a
    conditional keyword joins no group (R-a), so it reads R1 pooled: band 6 is 5-6,
    thin (0.093017 / 0.223461 / 0.662425 on limited). Counting trample reads R2
    evasion: damage 1.242392."""
    assert _all_between(
        _read("Built to Smash", LIMITED), (0.093017, 0.223461, 0.662425)
    )


@pytest.mark.parametrize(
    ("board", "hand"),
    [
        (LIMITED, (0.034871, -0.006140, 0.496549)),
        (COMMANDER, (0.032447, -0.005713, 0.462029)),
    ],
)
def test_a_cantrip_pump_reads_r3(board, hand):
    """Defiant Strike: R3 pooled (its draw is the draw family's own number)."""
    assert _all_between(_read("Defiant Strike", board), hand)


def test_one_ability_is_counted_once():
    """Stolen Vitality's pump and trample are two links of one cast: the card reads the
    pump's figure once, and beside it what the trample adds (it asks that it is your
    turn: a rider, the evasion row less the pump's own at .7, row R2B.second)."""
    got = _read("Stolen Vitality", LIMITED)
    assert [tr.RIDER_MARK in p.marks for p in got.parts] == [False, True]
    assert _all_between(got, (0.099683, 0.127940, 0.817440))  # reads-cond-2


def test_a_sized_part_is_stated_and_names_its_inputs():
    """Decision 25: the carried single-cast figure holds far more than 1% of every
    part, so each is STATED; on Commander the per-cast events are carried and the
    board's casts stated."""
    card = testkit.test_card("Giant Growth")
    (lk,) = bo.card_boost_links(card)
    got = tr.link_trick(lk, card, LIMITED)
    assert got.status == "stated"
    assert dict(got.inputs) == {tr.PER_CAST: "measured", tr.CARRIED_CASTS: "stated"}
    assert {tr.AS_PLAYED, tr.KEPT_UNPRICED, tr.EITHER, tr.POOLED} <= set(got.marks)
    got = tr.link_trick(lk, card, COMMANDER)
    inputs = dict(got.inputs)
    assert inputs[tr.PER_CAST] == inputs[tr.TIMING_MIX] == "carried"
    assert inputs[tr.CASTS] == "stated"
    rows = families.link_rows(families.FAMILIES[_boost()], card)
    assert [(r["state"], r["input"]) for _lk, r in rows] == [("sized", "stated")]


def _boost() -> int:
    return [f.name for f in families.FAMILIES].index("boost")


# ── the words ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("board", [LIMITED, COMMANDER])
@pytest.mark.parametrize(
    ("name", "word"),
    [
        # a pump beside a protective keyword is read alone (row R2B.rider): Shore Up;
        # one before the spell's own bite its life part alone (row W1.bite): Wolf Strike
        ("Blood Frenzy", tr.WITH_REMOVAL),
        ("Hit // Run", tr.WITH_REMOVAL),
        ("Craterhoof Behemoth", tr.NOT_A_SPELL),
        ("Tainted Strike", tr.NO_BAND),
        ("Resistance Reunited", tr.NOT_ONE),
        ("Snakeskin Veil", bo.PROTECTION_WORD),
    ],
)
# invariant: every row's word stands on the base too; Gather Courage's convoke pump,
# this row's NOT_ALONE before, reads its part alone in batch Q2 (row Q2.8)
def test_a_one_turn_link_the_run_left_out_reads_nothing_with_its_word(
    name, word, board
):
    got = _read(name, board)
    assert _events(got) == (0.0, 0.0, 0.0)
    assert word in got.words
    assert not got.status


def test_two_target_creatures_read_nothing():
    """The run's R-d, on Giant Growth's link given a second target (the
    predicate's mechanics: no card in the snapshot passes every other rule with
    two targets)."""
    card = testkit.test_card("Giant Growth")
    (lk,) = bo.card_boost_links(card)
    assert tr.trick_row(lk, card)[0]
    assert tr.trick_row(replace(lk, targets=2), card) == ("", tr.MULTI_TARGET)


# ── what it must not do ────────────────────────────────────────────────────────────
def test_a_counter_beside_a_one_turn_grant_stays_the_counters():
    """Snakeskin Veil: its +1/+1 counter is read once, by the counters' number
    (slice B1); its one-turn hexproof is the protection slice's."""
    card = testkit.test_card("Snakeskin Veil")
    assert bi.boosted(card, LIMITED).yours > 0
    assert _events(tr.tricks(card, LIMITED)) == (0.0, 0.0, 0.0)


def test_a_pump_beside_a_removal_link_adds_no_kill():
    """Wolf Strike: the removal number reads its kill; the trick number none."""
    card = testkit.test_card("Wolf Strike")
    assert im.impact(card, LIMITED, "theirs")[0] > 0
    assert tr.tricks(card, LIMITED).kills == 0


def test_the_code_holds_no_input_number_of_its_own():
    """Every figure comes from ``data/trick_inputs.json`` or the board: the module's
    only numeric literals are 0 and 1."""
    tree = ast.parse(inspect.getsource(tr))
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
    the coverage rows and the value readout."""
    root = pathlib.Path(inspect.getfile(tr)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "trick_impact.py"
        and ("trick_impact" in path.read_text(encoding="utf-8"))
    )
    # the one-turn ability number (slice B5) reads its row's word and the other
    # families' links (itself read by nothing on that path); the flash ambush reads
    # the other families' links (likewise); the one-shot saves read the face's types
    # and the other families' links (likewise); the coverage classes read this
    # module's WORDS, never a figure (the quick pass's Q0)
    assert readers == [
        "_analysis/links/ability_boost_impact.py",
        "_analysis/links/ability_classes.py",
        "_analysis/links/ambush_impact.py",
        # the words it names for who carries whom (no number read)
        "_analysis/links/answers.py",
        "_analysis/links/families.py",
        # a price is not paid where the pump it buys is under the smallest measured
        "_analysis/links/paid.py",
        "_analysis/links/save_impact.py",
    ]
