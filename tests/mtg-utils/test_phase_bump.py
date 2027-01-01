"""bump-phase-pin (ADR-0049): the pure pieces, and the orchestration as a dry run
over a fake repo with fake subprocess / HTTP seams."""

from __future__ import annotations

import dataclasses
import json
import pickle
import re
import subprocess
import sys
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from mtg_utils import _phase, phase_bump, testkit
from mtg_utils._card_ir.open_lines import reading
from mtg_utils.phase_bump import (
    STEPS,
    BridgeReach,
    BumpContext,
    CardFacts,
    KeyDiff,
    LossBucket,
    ReportData,
    TreeLossKind,
    bridge_reach,
    card_facts,
    changed_slot_lines,
    classify_loss,
    dead_bridges,
    dead_impostor_rows,
    gain_needs_check,
    graduation_rows,
    impostor_census,
    narrow_gap_breadth,
    new_members,
    parse_effect_enum,
    pinned_by,
    render_bridge_reach,
    render_census,
    render_gains_to_check,
    render_graduation,
    render_needs_verdict,
    render_report,
    render_signal_diff,
    render_variants,
    render_zero_instance,
    rewrite_between_markers,
    rewrite_pin,
    run,
    rust_members,
    signal_diff,
    triage,
    wide_gaps,
)

PINNED = LossBucket.PINNED
DROPPED_UPSTREAM = LossBucket.DROPPED_UPSTREAM
VARIANT_CHURN = LossBucket.VARIANT_CHURN
NEEDS_VERDICT = LossBucket.NEEDS_VERDICT

ABILITY_RS = """
pub enum EffectTarget { Single, All }

/// The effect enum.
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "type", content = "data")]
pub enum Effect {
    // a comment with { braces } inside
    StartYourEngines,
    #[serde(rename_all = "camelCase")]
    DealDamage { amount: Qty, target: Target },
    Draw(u32),
    /// doc { comment }
    Token {
        name: String,
        count: Option<Qty>,
    },
    Unimplemented { name: String, description: String }
}

pub enum Other { A, B }
"""


def test_parse_effect_enum_reads_names_in_order_past_attributes_and_comments():
    assert parse_effect_enum(ABILITY_RS) == (
        "StartYourEngines",
        "DealDamage",
        "Draw",
        "Token",
        "Unimplemented",
    )


def test_rust_members_name_what_a_type_holds_and_a_bump_the_new_ones():
    """Every enum and struct of a source, a variant's own fields with it: what a slot
    of ours may be named by one day (``QuantityRef::BattlefieldEntriesThisTurn.window``)."""
    source = """
        #[serde(tag = "type", content = "data")]
        pub enum Qty {
            /// CR 603.4: how many { entered }
            Entries { player: Scope, #[serde(default = "x")] window: Option<Turn> },
            Fixed(i32),
        }
        #[derive(Debug)]
        pub struct Body {
            pub kind: Kind, // spell, or not
            #[serde(default, skip_serializing_if = "Vec::is_empty")]
            pub(crate) steps: BTreeMap<String, Vec<(u8, Step)>>,
        }
        pub enum Turn { This }
        pub struct Id(pub u64);
        impl Body { pub fn enum_like(&self) -> bool { true } }
    """
    members = rust_members(source)
    assert members == {
        "Qty": ("Entries", "Entries.player", "Entries.window", "Fixed"),
        "Body": ("kind", "steps"),
        "Turn": ("This",),
    }
    before = {"Qty": ("Entries", "Entries.player", "Fixed"), "Turn": ("This",)}
    assert new_members(before, members) == {
        "Qty": ("Entries.window",),
        "Body": ("kind", "steps"),
    }


def test_a_slots_line_that_phase_reads_otherwise_is_told_with_both_nodes():
    parked = {"type": "Unimplemented", "name": "unknown", "description": "draw"}
    typed = {"type": "Draw", "count": 2}
    fly, other = {"mode": "Attacks"}, {"mode": "Dies"}

    def data(*parts: object, **held: object) -> list[dict]:
        return [{"name": "Test Relic", "triggers": [*parts], **held}]

    rows = [{"slot": "Qty::New", "card": "Test Relic", "reading": reading(parked)}]
    old = data(fly, {"mode": "Enters", "execute": parked})
    # the same node, moved to another place: phase reads it as before
    assert changed_slot_lines(rows, old, data(parked, fly, other)) == ()
    [line] = changed_slot_lines(rows, old, data(fly, {"execute": typed}))
    assert (line.slot, line.card) == ("Qty::New", "Test Relic")
    assert json.loads(line.old or "") == parked
    assert [json.loads(part) for part in line.new] == [{"execute": typed}]
    text = "\n".join(phase_bump.render_slots([line], {"Qty": ("New",)}))
    assert "- Qty::New: Test Relic\n  - was: {" in text
    assert "types (1)\n- Qty: New" in text
    # the file beside the tests is a pin behind: said, not passed over
    [stale] = changed_slot_lines(rows, data(fly), data(fly))
    assert stale.old is None
    assert "`slot_lines.json` is behind" in "\n".join(
        phase_bump.render_slots([stale], {})
    )


def test_parse_effect_enum_matches_the_committed_roster_shape():
    # The committed variants module is itself the generated form of a real
    # ability.rs; the renderer + marker rewrite must round-trip it exactly.
    from mtg_utils._card_ir.mirror import variants

    text = Path(variants.__file__).read_text(encoding="utf-8")
    roster = phase_bump.parse_effect_enum_from_variants(text)
    assert roster == variants.EFFECT_VARIANTS
    rewritten = rewrite_between_markers(
        text,
        phase_bump.VARIANTS_BEGIN,
        phase_bump.VARIANTS_END,
        render_variants(roster),
    )
    assert rewritten == text
    rewritten = rewrite_between_markers(
        text,
        phase_bump.ZERO_BEGIN,
        phase_bump.ZERO_END,
        render_zero_instance(variants.ZERO_INSTANCE_EFFECTS),
    )
    assert rewritten == text


def test_rewrite_pin_rewrites_every_live_site():
    text = (
        'PHASE_TAG: str = "v0.66.0"  # rewritten by `bump-phase-pin`\n'
        'assert _phase.PHASE_TAG == "v0.66.0"\n'
        "pin (currently v0.66.0, governing …) and (currently `v0.66.0`).\n"
    )
    rewritten, n = rewrite_pin(text, "v0.66.0", "v0.70.0")
    assert n == 4
    assert "v0.66.0" not in rewritten


def test_rewrite_pin_keeps_dated_history_mentions():
    """A mention of the old tag that is NOT a live pin site is history
    ("the v0.66.0 pin bump found …") and survives the bump — the blanket
    replace this rule replaced rewrote such comments into falsehoods."""
    history = "# the v0.66.0 pin bump found the cache still at v0.45.0\n"
    text = 'PHASE_TAG: str = "v0.66.0"\n' + history
    rewritten, n = rewrite_pin(text, "v0.66.0", "v0.70.0")
    assert n == 1
    assert rewritten == 'PHASE_TAG: str = "v0.70.0"\n' + history


def test_rewrite_pin_never_matches_a_longer_tag():
    text = 'PHASE_TAG: str = "v0.66.01"\n(currently v0.66.0.)'
    rewritten, n = rewrite_pin(text, "v0.66.0", "v0.70.0")
    assert n == 1
    assert rewritten == 'PHASE_TAG: str = "v0.66.01"\n(currently v0.70.0.)'


def _rec(name, oid, text, **extra):
    return {"name": name, "scryfall_oracle_id": oid, "oracle_text": text, **extra}


def test_impostor_census_flags_text_that_matches_no_bulk_face():
    bulk = [
        {"oracle_id": "oid-a", "name": "Card A", "oracle_text": "Draw a card."},
        {
            "oracle_id": "oid-dfc",
            "name": "Front // Back",
            "card_faces": [
                {"oracle_text": "Front text."},
                {"oracle_text": "Back text."},
            ],
        },
    ]
    card_data = [
        _rec("Card A", "oid-a", "Draw  a card."),  # whitespace/case drift: fine
        _rec("Back", "oid-dfc", "Back text."),  # a face: fine
        _rec("Card A", "oid-a", "Discard a card, then draw two cards."),  # impostor
        _rec("Unknown", "oid-zzz", "whatever"),  # not in bulk: not flagged
    ]
    rows = impostor_census(card_data, bulk)
    assert [(r.oracle_id, r.record_text) for r in rows] == [
        ("oid-a", "Discard a card, then draw two cards.")
    ]
    assert rows[0].bulk_names == ("Card A",)


def test_impostor_census_names_the_card_whose_text_a_record_carries():
    """A flagged record whose text IS another oracle_id's face text is a likely
    impostor (the Fast // Furious mis-join), sorted first and naming that card;
    a text no card carries is errata drift."""
    bulk = [
        {"oracle_id": "oid-legal", "name": "Test Blade", "oracle_text": "Draw two."},
        {
            "oracle_id": "oid-play",
            "name": "Test Blade // Test Sheath",
            "card_faces": [{"oracle_text": "Haste."}, {"oracle_text": "Trample."}],
        },
        {"oracle_id": "oid-drift", "name": "Test Relic", "oracle_text": "Old words."},
    ]
    card_data = [
        _rec("Test Relic", "oid-drift", "New words."),  # retemplated: drift
        _rec("Test Blade", "oid-legal", "Haste."),  # another card's face text
    ]
    rows = impostor_census(card_data, bulk)
    assert [r.record_name for r in rows] == ["Test Blade", "Test Relic"]
    assert rows[0].likely_impostor
    assert rows[0].needs_decision
    assert rows[0].text_owners == ("Test Blade // Test Sheath (oid-play)",)
    assert not rows[1].likely_impostor


def test_impostor_census_marks_an_already_recorded_impostor():
    """A row already in _IMPOSTOR_RECORDS needs no decision: it sorts after a new
    likely impostor and says so, instead of re-asking every bump."""
    bulk = [
        {"oracle_id": "oid-legal", "name": "Test Blade", "oracle_text": "Draw two."},
        {"oracle_id": "oid-play", "name": "Test Sheath", "oracle_text": "Haste."},
        {"oracle_id": "oid-relic", "name": "Test Relic", "oracle_text": "Draw one."},
    ]
    card_data = [
        _rec("Test Blade", "oid-legal", "Haste."),  # known impostor
        _rec("Test Relic", "oid-relic", "Draw two."),  # new impostor
    ]
    rows = impostor_census(card_data, bulk, {("oid-legal", "Haste.")})
    assert [r.record_name for r in rows] == ["Test Relic", "Test Blade"]
    assert rows[0].needs_decision
    assert rows[1].already_recorded
    assert rows[1].likely_impostor
    assert not rows[1].needs_decision
    text = "\n".join(render_census(rows, ()))
    assert "2 LIKELY IMPOSTOR (1 already recorded)" in text
    assert "already in `_IMPOSTOR_RECORDS` — no decision needed" in text


def test_impostor_census_skips_a_meld_results_copy_under_a_half():
    """Phase copies a meld result under each half's oracle id (``face_index: 1``);
    every consumer drops the copy (``build.is_meld_result_copy``), so it is no
    impostor to decide on."""
    bulk = [{"oracle_id": "oid-half", "name": "Test Half", "oracle_text": "Draw."}]
    card_data = [
        _rec("Test Melded", "oid-half", "Flying.", layout="meld", face_index=1),
        _rec("Test Half", "oid-half", "Haste."),  # a real mismatch: still flagged
    ]
    rows = impostor_census(card_data, bulk)
    assert [r.record_name for r in rows] == ["Test Half"]


def test_dead_impostor_rows_reads_the_raw_records():
    card_data = {
        "a": _rec("Test Blade", "oid-legal", "Haste."),
        "b": _rec("Test Relic", "oid-drift", "New words."),
    }
    live = ("oid-legal", "Haste.")
    dead = ("oid-play", "Draw two.")  # the join flipped: no record carries it
    assert dead_impostor_rows(card_data, {live, dead}) == (dead,)


def _facts(oids, *, old: bool, new: bool) -> CardFacts:
    return CardFacts(oracle_ids=oids, in_old_card_data=old, in_new_card_data=new)


def test_card_facts_aggregates_every_oracle_id_under_a_name():
    names = {"o1": "Test Relic", "o2": "Test Variant", "o3": "Test Variant"}
    facts = card_facts(names, {"o1", "o2"}, {"o2"})
    assert facts["Test Relic"] == _facts(("o1",), old=True, new=False)
    assert facts["Test Variant"] == _facts(("o2", "o3"), old=True, new=True)


def test_classify_loss_buckets_in_priority_order():
    pins = {"Test Blade": ("tests/x.py",), "Back Half": ("tests/y.py",)}
    single = _facts(("o1",), old=True, new=True)
    gone = _facts(("o1",), old=True, new=False)
    variants = _facts(("o1", "o2"), old=True, new=True)
    # a pin wins over every other fact, and a face name pins the whole card
    assert classify_loss("Test Blade", gone, pins) == PINNED
    assert classify_loss("Front Half // Back Half", single, pins) == PINNED
    assert pinned_by("Front Half // Back Half", pins) == ("tests/y.py",)
    assert classify_loss("Test Relic", gone, pins) == DROPPED_UPSTREAM
    # variant churn only when the signal MOVED: the name also gained the key
    assert classify_loss("Test Relic", variants, pins, {"Test Relic"}) == VARIANT_CHURN
    assert classify_loss("Test Relic", variants, pins) == NEEDS_VERDICT
    # a single card losing and gaining one key is a scope change, not churn
    assert classify_loss("Test Relic", single, pins, {"Test Relic"}) == NEEDS_VERDICT
    assert classify_loss("Test Relic", None, pins) == NEEDS_VERDICT


def test_gain_needs_check_on_every_card_parsed_at_both_tags():
    n = "Test Relic"
    assert gain_needs_check(n, _facts(("o1",), old=True, new=True))
    newly = _facts(("o1",), old=False, new=True)
    assert not gain_needs_check(n, newly)
    variants = _facts(("o1", "o2"), old=True, new=True)
    assert not gain_needs_check(n, variants, {n})  # moved between variants
    assert gain_needs_check(n, variants)  # a variant gain nothing lost: check it
    assert not gain_needs_check(n, None)


class _Tree:
    def __init__(self, name: str, *, residue: bool, says: bool) -> None:
        self.name, self.residue, self.says = name, residue, says


class _Row:
    def __init__(self, gap, match) -> None:
        self.gap, self.match = gap, match


def test_bridge_reach_counts_fires_and_gap_only_cards():
    trees = [
        _Tree("Test Pin", residue=True, says=True),
        _Tree("Test Near Miss", residue=True, says=False),
        _Tree("Test Plain", residue=False, says=False),
    ]
    rows = {
        "narrow_row": _Row(lambda t: t.residue, lambda t: t.says),
        "dead_row": _Row(lambda t: t.residue, lambda _t: False),
    }
    reach = bridge_reach(rows, trees)
    assert reach == [
        BridgeReach("narrow_row", 1, 2, ("Test Near Miss",)),
        BridgeReach("dead_row", 0, 2, ("Test Pin", "Test Near Miss")),
    ]
    assert dead_bridges(reach) == ("dead_row",)


def test_narrow_gap_breadth_skips_absence_gaps():
    """A gap true on most of the corpus gates on the ABSENCE of a structure: its
    breadth is by design and never listed; a narrow residue gap is."""
    narrow = BridgeReach("narrow_row", 1, 3, ("Test Near Miss",))
    universal = BridgeReach("absence_row", 1, 90, ("Test Plain",))
    exact = BridgeReach("exact_row", 2, 2, ())
    assert narrow_gap_breadth([universal, exact, narrow], corpus=100) == [narrow]
    # a wide (absence-read) gap is never sampled but always summarised
    assert wide_gaps([universal, exact, narrow], corpus=100) == [universal]
    lines = render_bridge_reach([universal, exact, narrow], 100)
    assert "  - absence_row: gap 90, fires 1" in lines


def test_render_report_asks_for_a_verdict_on_every_unexplained_loss():
    facts = {
        "Test Relic": _facts(("o1",), old=True, new=True),
        "A-Test Relic": _facts(("o2",), old=True, new=False),
        "Test Blade": _facts(("o3",), old=True, new=True),
    }
    text = render_report(
        ReportData(
            old_tag="v0.1.0",
            new_tag="v0.2.0",
            variants_before=1,
            variants_after=1,
            census=(),
            diff=(
                KeyDiff(
                    "ramp",
                    lost=("A-Test Relic", "Test Blade", "Test Relic"),
                    gained=("Test Relic",),
                ),
            ),
            residue_backed={"ramp": ("Test Relic",)},
            dead_impostors=(("oid-x", "Old text."),),
            facts=facts,
            pins={"Test Blade": ("tests/x.py",)},
            reach=(BridgeReach("dead_row", 0, 0, ()),),
            corpus=10,
        )
    )
    assert "- lost (dropped upstream): 1" in text
    assert "A-Test Relic" not in text.split("## Needs a verdict")[1]
    verdicts = text.split("## Needs a verdict")[1].split("## Gains to check")[0]
    assert f"- [{PINNED.label}] ramp: Test Blade" in verdicts
    assert f"- [{NEEDS_VERDICT.label}, residue-backed] ramp: Test Relic" in verdicts
    assert "- ramp: Test Relic" in text.split("## Gains to check")[1]
    assert "DEAD `_IMPOSTOR_RECORDS` row: `oid-x`" in text
    assert "- DEAD — fires on no card: dead_row" in text


def test_triage_classifies_each_card_once_per_key():
    facts = {
        "Test Variant": _facts(("o1", "o2"), old=True, new=True),
        "Test Lone Variant": _facts(("o3", "o4"), old=True, new=True),
    }
    [t] = triage(
        [
            KeyDiff(
                "ramp",
                lost=("Test Lone Variant", "Test Variant"),
                gained=("Test Variant",),
            )
        ],
        {},
        facts,
        {},
    )
    assert t.collapsed[VARIANT_CHURN] == ("Test Variant",)
    assert [v.card for v in t.verdicts] == ["Test Lone Variant"]
    assert t.gains == (("Test Variant", False),)


def test_section_renderers_say_none_when_empty():
    assert render_census((), ())[1:] == [
        "- none flagged",
        "- every `_IMPOSTOR_RECORDS` row still matches a record",
    ]
    assert render_needs_verdict([])[-1] == "- none"
    assert render_gains_to_check([])[-1] == "- none"
    assert render_graduation(())[-1].startswith("- none")
    assert render_bridge_reach((), 0) == []
    assert render_signal_diff([])[1].startswith("- 0 losses / 0 gains")


def test_signal_diff_is_per_key_over_shared_oracle_ids():
    old = {"o1": ("ramp|you|", "draw|you|"), "o2": ("ramp|you|",), "gone": ("x|you|",)}
    new = {
        "o1": ("draw|you|", "lifegain|you|"),
        "o2": ("ramp|you|",),
        "new": ("y|you|",),
    }
    names = {"o1": "Test Relic", "o2": "Mana Vault"}
    diff = signal_diff(old, new, names)
    assert diff == [
        KeyDiff(key="ramp", lost=("Test Relic",), gained=()),
        KeyDiff(key="lifegain", lost=(), gained=("Test Relic",)),
    ]


def test_graduation_rows_reads_retire_ready_bridge_ids():
    out = """
FAILED tests/x.py::test_bridge_still_needed_and_serving[zuko_modal:Zuko] - AssertionError: zuko_modal_unconditional_paylife: RETIRE-READY — the typed
AssertionError: withercrown_unless_lose_life: RETIRE-READY — the typed substrate
E   other_bridge: pattern rot — the gap still holds
"""
    assert graduation_rows(out) == (
        "withercrown_unless_lose_life",
        "zuko_modal_unconditional_paylife",
    )


def test_graduation_rows_reads_a_retirement_canary_name():
    """A canary names its workaround, not a bridge id — the leading underscore
    and the ``AssertionError:`` prefix must not truncate or shift the name."""
    out = (
        "FAILED tests/mtg-utils/test_crosswalk.py::test_generator_servant_split_"
        "rider_canary - AssertionError: _grants_only_to_self: RETIRE-READY — phase\n"
        "E       AssertionError: _grants_only_to_self: RETIRE-READY — phase no\n"
    )
    assert graduation_rows(out) == ("_grants_only_to_self",)


# invariant: asked as phase v0.155.0 says it, and the base has that pin
def test_the_canary_marker_selects_a_retirement_canary():
    """The marker the graduation step selects by is registered and applied — a
    renamed marker would silently select nothing and hide every canary."""
    root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            str(root / phase_bump.CANARY_TESTS),
            "-m",
            phase_bump.CANARY_MARKER,
            "--collect-only",
            "-q",
            "--strict-markers",
            "-p",
            "no:cacheprovider",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert "test_narrowed_permanent_sweeps_canary" in proc.stdout, proc.stdout


# ── the orchestration, dry-run over a fake repo ────────────────────────────────


def _fake_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "mtg-utils/src/mtg_utils/_card_ir/mirror").mkdir(parents=True)
    (repo / "tests/fixtures").mkdir(parents=True)
    (repo / "tests/mtg-utils").mkdir(parents=True)
    (repo / phase_bump.PIN_FILE).write_text('PHASE_TAG = "v0.66.0"\n')
    (repo / "AGENTS.md").write_text(
        "pin (currently v0.66.0); the v0.66.0 bump found a stale cache\n"
    )
    (repo / "docs").mkdir()
    (repo / "docs/architecture.md").write_text(
        "the pin (currently `v0.66.0`) governs both\n"
    )
    (repo / "tests/mtg-utils/test_phase_wrapper.py").write_text(
        'assert _phase.PHASE_TAG == "v0.66.0"\n'
    )
    (repo / phase_bump.VARIANTS_FILE).write_text(
        "# header\n"
        f"{phase_bump.VARIANTS_BEGIN}\n"
        'EFFECT_VARIANTS: tuple[str, ...] = (\n    "Old",\n)\n'
        f"{phase_bump.VARIANTS_END}\n\n"
        f"{phase_bump.ZERO_BEGIN}\n"
        'ZERO_INSTANCE_EFFECTS: frozenset[str] = frozenset(\n    {\n        "Old",\n    }\n)\n'
        f"{phase_bump.ZERO_END}\n"
    )
    (repo / phase_bump.BRIDGE_LEDGER_TEST).write_text("")
    (repo / phase_bump.ROSTER_COUNTS_FILE).write_text(
        "import x\n"
        f"{phase_bump.COUNTS_BEGIN}\n"
        "EFFECT_ROSTER_SIZE = 1\n"
        f"{phase_bump.COUNTS_END}\n"
        "def test_x(): ...\n"
    )
    (repo / phase_bump.SLOT_LINES_FIXTURE).write_text("[]\n")
    (repo / phase_bump.SCHEMA_FIXTURE).write_text(
        json.dumps({"tagged": [{}, {}, {}], "structs": [{}]})
    )
    return repo


def test_dry_run_executes_every_step_in_order_and_writes_the_report(
    tmp_path, monkeypatch
):
    repo = _fake_repo(tmp_path)
    card_data = tmp_path / "card-data-v0.70.0.json"
    card_data.write_text(
        json.dumps(
            {
                "test relic": _rec("Test Relic", "oid-ring", "New text.", abilities=[]),
                "fake": _rec("Fast", "oid-ring", "Wrong card text."),  # impostor
            }
        )
    )
    # The old tag's cached card-data, which step 1 takes the tree baseline from.
    # Neither fake record strict-loads, so the card is short at both pins: listed,
    # not failed.
    old_card_data = tmp_path / "card-data-v0.66.0.json"
    old_card_data.write_text(card_data.read_text())
    bulk = tmp_path / "bulk.json"  # a Scryfall-shaped list, not an MTGJSON file
    bulk.write_text(
        json.dumps(
            [
                {
                    "oracle_id": "oid-ring",
                    "name": "Test Relic",
                    "oracle_text": "New text.",
                    "layout": "normal",
                }
            ]
        )
    )
    pkl = bulk.with_name(bulk.name + ".signals.pkl")
    pkl.write_bytes(pickle.dumps({"version": 1, "index": {"oid-ring": ("ramp|you|",)}}))
    population = repo / phase_bump.POPULATION_FIXTURE

    calls: list[list[str]] = []

    def runner(argv):
        calls.append(list(argv))
        module = argv[2] if len(argv) > 2 else ""
        if module == "mtg_utils.card_ir_substrate_build":
            population.write_text(
                json.dumps({"population": {"StartYourEngines": 3, "Draw": 0}})
            )
        if module == "mtg_utils.signals_index_build":
            pkl.write_bytes(
                pickle.dumps({"version": 1, "index": {"oid-ring": ("draw|you|",)}})
            )
        stdout = ""
        if module == "pytest" and "-m" in argv[3:]:  # the retirement canaries
            stdout = (
                "FAILED tests/mtg-utils/test_crosswalk.py::test_x_canary - "
                "AssertionError: _grants_only_to_self: RETIRE-READY — phase no\n"
            )
        elif module == "pytest":  # the ledger file
            stdout = "E  degavolver_kicker_paylife_regen: RETIRE-READY — the typed\n"
        return subprocess.CompletedProcess(argv, 0, stdout=stdout, stderr="")

    fetched: list[str] = []

    def fetch(url: str) -> bytes:
        fetched.append(url)
        if url.endswith("/mod.rs"):
            return b"pub mod ability;\npub use ability::Effect;\n"
        old = ABILITY_RS.replace("StartYourEngines,", "")
        return (old if "/v0.66.0/" in url else ABILITY_RS).encode()

    monkeypatch.setattr(_phase, "PHASE_TAG", "v0.66.0")
    ctx = BumpContext(
        repo=repo,
        old_tag="v0.66.0",
        new_tag="v0.70.0",
        report_dir=tmp_path / "report",
        runner=runner,
        fetch=fetch,
        card_data_path=lambda: card_data,
        bulk_path=bulk,
    )
    echoed: list[str] = []
    report = run(ctx, echo=echoed.append)

    assert [e.split("] ", 1)[1] for e in echoed] == [name for name, _ in STEPS]
    # step 1: every pin mention rewritten, and this process's own pin moved
    assert (repo / phase_bump.PIN_FILE).read_text() == 'PHASE_TAG = "v0.70.0"\n'
    # …only at the live sites: the dated history mention survives
    assert (repo / "AGENTS.md").read_text() == (
        "pin (currently v0.70.0); the v0.66.0 bump found a stale cache\n"
    )
    assert (repo / "docs/architecture.md").read_text() == (
        "the pin (currently `v0.70.0`) governs both\n"
    )
    assert _phase.PHASE_TAG == "v0.70.0"
    # step 2: roster from ability.rs at the new tag
    raw, sources = phase_bump.PHASE_RAW, ("TYPES_MOD_RS", "ABILITY_RS")
    assert fetched == [f"{raw}/v0.70.0/{phase_bump.ABILITY_RS}"] + [
        f"{raw}/{tag}/{getattr(phase_bump, source)}"
        for tag in ("v0.66.0", "v0.70.0")
        for source in sources
    ]
    variants = (repo / phase_bump.VARIANTS_FILE).read_text()
    assert '"DealDamage",\n' in variants
    assert '"Old"' not in variants
    # step 4: zero-instance from the population zeros (Draw has 0; unseen = 0)
    assert '"Draw",\n' in variants.split(phase_bump.ZERO_BEGIN)[1]
    assert '"StartYourEngines"' not in variants.split(phase_bump.ZERO_BEGIN)[1]
    # …and the mirror test's pinned counts, rewritten from the rosters + fixtures
    counts = (repo / phase_bump.ROSTER_COUNTS_FILE).read_text()
    roster = phase_bump.parse_effect_enum(ABILITY_RS)
    assert f"EFFECT_ROSTER_SIZE = {len(roster)}\n" in counts
    assert f"ZERO_INSTANCE_SIZE = {len(roster) - 1}\n" in counts  # only one seen
    assert "DISTINCT_VARIANTS_OBSERVED = 1\n" in counts
    assert "MIRROR_TAGGED_CLASSES = 3\nMIRROR_STRUCT_CLASSES = 1\n" in counts
    assert counts.startswith("import x\n")
    assert counts.endswith("def test_x(): ...\n")
    # step 6: builders ran in order, old index copied aside
    modules = [c[2] for c in calls]
    assert modules == [
        "mtg_utils.card_ir_substrate_build",
        "mtg_utils.build_card_snapshot",
        "mtg_utils.card_ir_crosswalk_build",
        "mtg_utils.signals_index_build",
        "pytest",  # step 8: the ledger file
        "pytest",  # step 8: the retirement canaries
    ]
    assert (tmp_path / "report" / "signals-v0.66.0.pkl").exists()
    # the old tag is recorded before step 1 rewrites the pin, for --from-step
    assert phase_bump.resume_old_tag(tmp_path / "report") == "v0.66.0"
    # the report carries the census, the diff and the graduation list
    text = report.read_text()
    assert "Wrong card text." in text
    assert "### ramp  (lost 1, gained 0)" in text
    assert "### draw  (lost 0, gained 1)" in text
    assert "- degavolver_kicker_paylife_regen" in text
    # step 8 runs the ledger file, then the marker-selected canaries, and both
    # runs' RETIRE-READY names land in the graduation list
    pytest_runs = [c for c in calls if c[1:3] == ["-m", "pytest"]]
    assert pytest_runs[-2][-1] == str(repo / phase_bump.BRIDGE_LEDGER_TEST)
    assert pytest_runs[-1][-3:] == [
        str(repo / phase_bump.CANARY_TESTS),
        "-m",
        phase_bump.CANARY_MARKER,
    ]
    assert "- _grants_only_to_self" in text
    # what a slot of our own is read against: its cards' lines and the types' members
    assert "- phase reads every line of a slot as before" in text
    assert "types (1)\n- Effect: StartYourEngines" in text
    # the triage sections: every loss bucketed, the reach pass over the corpus
    assert "## Needs a verdict" in text
    assert "## Gains to check" in text
    assert "## Bridge reach" in text
    # the fake card-data carries none of the real table's rows: each reads DEAD
    assert "DEAD `_IMPOSTOR_RECORDS` row" in text
    # step 1 kept the old pin's tree coverage; step 7 lists the short card
    assert (tmp_path / "report" / "trees-v0.66.0.json").exists()
    assert "## Face records with no tree (over 1 cards)" in text
    assert "- Test Relic: 2 of 2 face(s) without a tree" in text
    assert "as short at the old pin" in text


def test_from_step_skips_earlier_steps(tmp_path, monkeypatch):
    repo = _fake_repo(tmp_path)
    monkeypatch.setattr(_phase, "PHASE_TAG", "v0.66.0")
    # Step 9's bridge reach reads the corpus; this test is about step skipping, so
    # it runs over no cards rather than whatever bulk the machine happens to have.
    monkeypatch.setattr(phase_bump, "_bulk_records", lambda _ctx: [])
    calls: list[list[str]] = []
    ctx = BumpContext(
        repo=repo,
        old_tag="v0.66.0",
        new_tag="v0.70.0",
        report_dir=tmp_path / "report",
        runner=lambda argv: (
            calls.append(list(argv)),
            subprocess.CompletedProcess(argv, 0, stdout="", stderr=""),
        )[1],
        fetch=lambda _url: pytest.fail("step 2 must not run"),
        card_data_path=lambda: pytest.fail("step 3 must not run"),
        bulk_path=None,
    )
    run(ctx, from_step=phase_bump._step_number("graduation"), echo=lambda _s: None)
    assert (repo / phase_bump.PIN_FILE).read_text() == 'PHASE_TAG = "v0.66.0"\n'
    assert [c[2] for c in calls] == ["pytest", "pytest"]  # ledger + canaries


# ── tree coverage: a face that builds no tree fails the bump ───────────────────


def _short(name: str, faces: int, *drifted: str) -> phase_bump.ShortCard:
    return phase_bump.ShortCard(name, faces, drifted)


def test_tree_losses_judge_each_short_card_against_the_old_pin():
    old = phase_bump.TreeCoverage(
        frozenset({"oid-doran", "oid-dfc", "oid-odd"}),
        {"oid-odd": _short("Odd Card", 1, "Odd Card")},
    )
    new = phase_bump.TreeCoverage(
        frozenset({"oid-doran", "oid-dfc", "oid-odd", "oid-new"}),
        {
            "oid-doran": _short(
                "Doran, Besieged by Time", 1, "Doran, Besieged by Time"
            ),
            "oid-dfc": _short("Front // Back", 2, "Back"),
            "oid-odd": _short("Odd Card", 1, "Odd Card"),
            "oid-new": _short("Brand New", 1, "Brand New"),
        },
    )
    got = [(t.card.name, t.kind) for t in phase_bump.tree_losses(old, new)]
    assert got == [  # failing ones first, then by name
        ("Brand New", TreeLossKind.NEW_CARD),  # a new short card grows the list
        ("Doran, Besieged by Time", TreeLossKind.REGRESSED),
        ("Front // Back", TreeLossKind.REGRESSED),  # one face of two is enough
        ("Odd Card", TreeLossKind.ALREADY_SHORT),
    ]
    assert [t.kind.fails for t in phase_bump.tree_losses(old, new)] == [
        True,
        True,
        True,
        False,
    ]
    # with no baseline, every short card fails: the healthy state is none
    assert {t.kind for t in phase_bump.tree_losses(None, new)} == {
        TreeLossKind.NO_BASELINE
    }
    assert all(t.kind.fails for t in phase_bump.tree_losses(None, new))


def test_tree_coverage_round_trips_through_its_baseline_file():
    cov = phase_bump.TreeCoverage(
        frozenset({"a", "b"}), {"b": _short("Front // Back", 2, "Back")}
    )
    back = phase_bump.TreeCoverage.from_json(json.loads(json.dumps(cov.to_json())))
    assert back == cov


def test_render_tree_coverage_healthy_and_not_run():
    assert phase_bump.render_tree_coverage(None, 0, "v0.66.0") == []
    text = "\n".join(phase_bump.render_tree_coverage((), 12, "v0.66.0"))
    assert "## Face records with no tree (over 12 cards)" in text
    assert "every face record builds its tree" in text


def _tree_ctx(tmp_path, card_data: dict) -> BumpContext:
    path = tmp_path / "card-data-v0.70.0.json"
    path.write_text(json.dumps(card_data))
    return BumpContext(
        repo=_fake_repo(tmp_path),
        old_tag="v0.66.0",
        new_tag="v0.70.0",
        report_dir=tmp_path / "report",
        runner=lambda argv: pytest.fail(f"ran {argv}"),
        fetch=lambda _url: pytest.fail("no fetch"),
        card_data_path=lambda: path,
        bulk_path=None,
    )


def _drifting(name: str) -> dict:
    """*name*'s real phase record with a field the mirror has never seen: what a
    correction writing a misplaced node leaves the strict load."""
    (rec,) = testkit.test_phase_records(name)
    return {**rec, "not_a_mirror_field": 1}


def test_tree_coverage_step_regression_fails_and_still_writes_the_report(tmp_path):
    (seer,) = testkit.test_phase_records("Viscera Seer")
    doran = _drifting("Doran, Besieged by Time")
    ctx = _tree_ctx(tmp_path, {"seer": seer, "doran": doran})
    # the old pin's baseline: both cards present, every face building its tree
    old = phase_bump.TreeCoverage(
        frozenset({seer["scryfall_oracle_id"], doran["scryfall_oracle_id"]}), {}
    )
    ctx.report_dir.mkdir()
    (ctx.report_dir / "trees-v0.66.0.json").write_text(json.dumps(old.to_json()))
    here = phase_bump._step_number("tree-coverage")
    with pytest.raises(phase_bump.StepFailed) as exc:
        run(ctx, from_step=here, echo=lambda _s: None)
    assert "Doran, Besieged by Time" in exc.value.message
    assert f"--from-step {here + 1}" in exc.value.message  # the escape hatch
    text = (ctx.report_dir / "report.md").read_text()
    assert "## Face records with no tree (over 2 cards)" in text
    assert (
        "- FAILS: Doran, Besieged by Time: 1 of 1 face(s) without a tree "
        "(Doran, Besieged by Time) — fewer trees than at the old pin (v0.66.0)"
    ) in text
    assert "Viscera Seer" not in text


def test_a_run_resumed_past_the_step_still_reports_what_it_found(tmp_path):
    """``--from-step`` past a failed tree-coverage step is the escape hatch: the
    final report keeps the section the failed run wrote, read back from the
    coverage that run kept, and says where it came from."""
    (seer,) = testkit.test_phase_records("Viscera Seer")
    doran = _drifting("Doran, Besieged by Time")
    ctx = _tree_ctx(tmp_path, {"seer": seer, "doran": doran})
    here = phase_bump._step_number("tree-coverage")
    with pytest.raises(phase_bump.StepFailed):
        run(ctx, from_step=here, echo=lambda _s: None)
    section = "- FAILS: Doran, Besieged by Time: 1 of 1 face(s) without a tree"
    assert section in (ctx.report_dir / "report.md").read_text()

    resumed = dataclasses.replace(ctx)  # a new process: a fresh report
    assert resumed.report.tree_losses is None
    phase_bump._recall_tree_coverage(resumed)
    text = phase_bump._write_report(resumed).read_text()
    assert "## Face records with no tree (over 2 cards)" in text
    assert section in text
    assert "as the tree-coverage step last found it" in text
    # With no finding kept (the step never ran), there is nothing to recall.
    fresh = dataclasses.replace(ctx, report_dir=tmp_path / "other-report")
    phase_bump._recall_tree_coverage(fresh)
    assert fresh.report.tree_losses is None


def test_a_resumed_run_reports_the_rosters_and_census_an_earlier_run_found(
    tmp_path,
):
    """A schema change forces every bump to resume past the roster and census
    steps (the generated-mirror guard), so their findings are kept in the report
    dir and read back; a run that never took them says so instead of reporting
    an empty census and a 0 → 0 roster (v0.131.0, v0.133.0)."""
    ctx = _tree_ctx(tmp_path, {})
    row = phase_bump.ImpostorRow(
        "oid-legal", "Test Blade", "Haste.", ("Test Blade",), ("Test Sheath",)
    )
    ctx.report.variants_before, ctx.report.variants_after = 240, 241
    ctx.report.zero_instance = ("Cascade",)
    ctx.report.slot_lines = (phase_bump.SlotLine("Qty::New", "Test", None, ("{}",)),)
    ctx.report.new_members = {"Qty": ("New",)}
    ctx.report.census = (row,)
    ctx.report.dead_impostors = (("oid-play", "Draw two."),)
    phase_bump._save_early_findings(ctx)

    resumed = dataclasses.replace(ctx)  # a new process: a fresh report
    assert resumed.report.census is None
    phase_bump._recall_early_findings(resumed, phase_bump._step_number("rebuild"))
    assert resumed.report.census == (row,)
    text = phase_bump._write_report(resumed).read_text()
    assert "- EFFECT_VARIANTS: 240 → 241" in text
    assert "- Qty::New: Test\n" in text
    assert "types (1)\n- Qty: New" in text
    assert "LIKELY IMPOSTOR — the text of Test Sheath" in text
    assert "DEAD `_IMPOSTOR_RECORDS` row: `oid-play`" in text
    assert (
        "variants, card-data, substrate, impostor-census: as an earlier run of this "
        "bump found them"
    ) in text

    fresh = dataclasses.replace(ctx, report_dir=tmp_path / "other-report")
    phase_bump._recall_early_findings(fresh, phase_bump._step_number("rebuild"))
    text = phase_bump._write_report(fresh).read_text()
    assert text.count("not run in this pass") == 4


def test_run_keeps_the_early_findings_and_a_resume_reads_them_back(
    tmp_path, monkeypatch
):
    """``run`` saves what the census step found after it runs, and a later run
    resumed past it reads that back into its report (the wiring, end to end);
    a resume that takes the census again names no recalled step."""
    row = phase_bump.ImpostorRow("oid-x", "Test Blade", "Haste.", ("Test Blade",))

    def fake_census(ctx):
        ctx.report.census = (row,)

    steps = tuple(
        (name, fake_census if name == "impostor-census" else (lambda _ctx: None))
        for name, _fn in phase_bump.STEPS
    )
    monkeypatch.setattr(phase_bump, "STEPS", steps)
    ctx = _tree_ctx(tmp_path, {})
    run(ctx, from_step=phase_bump._step_number("impostor-census"), echo=lambda _s: None)
    first = (ctx.report_dir / "report.md").read_text()
    assert "as an earlier run" not in first

    resumed = dataclasses.replace(ctx)
    run(
        resumed,
        from_step=phase_bump._step_number("tree-coverage"),
        echo=lambda _s: None,
    )
    text = (ctx.report_dir / "report.md").read_text()
    assert "[errata drift]" in text  # no text owner
    assert "`oid-x` record 'Test Blade'" in text
    assert "impostor-census: as an earlier run of this bump found them" in text


def test_the_signal_diff_reads_the_record_ids_an_earlier_parse_noted(
    tmp_path, monkeypatch
):
    """Any step's parse of a pin's card-data notes the oracle ids its records
    carry, so the signal diff's "which cards have a record at this pin" never
    parses a pin a step already has."""
    (seer,) = testkit.test_phase_records("Viscera Seer")
    ctx = _tree_ctx(tmp_path, {"seer": seer})
    phase_bump.step_tree_coverage(ctx)
    parse = phase_bump._parse_card_data
    monkeypatch.setattr(
        phase_bump, "_parse_card_data", lambda *_a: pytest.fail("parsed again")
    )
    oids = phase_bump._card_data_oids(ctx, ctx.new_tag, ctx.card_data_path())
    assert oids == {seer["scryfall_oracle_id"]}
    # A pin no step has parsed is parsed now, and noted.
    monkeypatch.setattr(phase_bump, "_parse_card_data", parse)
    old = tmp_path / "card-data-v0.66.0.json"
    old.write_text(json.dumps({"seer": seer}))
    assert phase_bump._card_data_oids(ctx, ctx.old_tag, old) == oids
    assert (ctx.report_dir / "records-v0.66.0.json").is_file()
    # ...but never as a tree baseline: only step 1, holding the old pin's mirror
    # and correction layers, can take the old pin's tree coverage.
    assert not (ctx.report_dir / "trees-v0.66.0.json").exists()
    assert phase_bump._card_data_oids(ctx, "v0.1.0", tmp_path / "absent.json") == set()


def test_tree_coverage_step_passes_a_healthy_corpus(tmp_path):
    (seer,) = testkit.test_phase_records("Viscera Seer")
    ctx = _tree_ctx(tmp_path, {"seer": seer})
    phase_bump.step_tree_coverage(ctx)  # no baseline, nothing short: no failure
    assert ctx.report.tree_losses == ()
    assert ctx.report.tree_cards == 1


def test_tree_coverage_step_without_a_baseline_fails_on_any_short_card(tmp_path):
    ctx = _tree_ctx(tmp_path, {"doran": _drifting("Doran, Besieged by Time")})
    with pytest.raises(phase_bump.StepFailed, match="1 card"):
        phase_bump.step_tree_coverage(ctx)
    (loss,) = ctx.report.tree_losses
    assert loss.kind is TreeLossKind.NO_BASELINE


def test_rebuild_resume_keeps_the_first_runs_pre_bump_index(tmp_path):
    # --from-step 6 after a failure: the on-disk index is already rebuilt, so the
    # copy the first run took must survive or the signal diff compares new to new.
    repo = _fake_repo(tmp_path)
    bulk = tmp_path / "bulk.json"
    bulk.write_text("[]")
    pkl = bulk.with_name(bulk.name + ".signals.pkl")
    pkl.write_bytes(pickle.dumps({"version": 1, "index": {"oid": ("draw|you|",)}}))
    report_dir = tmp_path / "report"
    report_dir.mkdir()
    old_copy = report_dir / "signals-v0.66.0.pkl"
    old_copy.write_bytes(pickle.dumps({"version": 1, "index": {"oid": ("ramp|you|",)}}))
    ctx = BumpContext(
        repo=repo,
        old_tag="v0.66.0",
        new_tag="v0.70.0",
        report_dir=report_dir,
        runner=lambda argv: subprocess.CompletedProcess(argv, 0, stdout="", stderr=""),
        fetch=lambda _url: b"",
        card_data_path=lambda: tmp_path / "unused",
        bulk_path=bulk,
    )
    phase_bump.step_rebuild(ctx)
    assert pickle.loads(old_copy.read_bytes())["index"] == {"oid": ("ramp|you|",)}
    assert any("already copied" in n for n in ctx.report.notes)


def test_resume_old_tag_without_a_marker_is_an_actionable_error(tmp_path):
    with pytest.raises(click.ClickException, match="no interrupted bump to resume"):
        phase_bump.resume_old_tag(tmp_path / "report")
    (tmp_path / "report").mkdir()
    (tmp_path / "report" / phase_bump.OLD_TAG_MARKER).write_text("\n")
    with pytest.raises(click.ClickException, match="is empty"):
        phase_bump.resume_old_tag(tmp_path / "report")


def test_main_resumes_from_the_marker_not_the_rewritten_pin(tmp_path, monkeypatch):
    # After step 1 the on-disk pin IS the new tag; a resumed process must not take
    # it as the old tag (the signal diff would compare the new index to itself).
    report_dir = tmp_path / "report"
    report_dir.mkdir()
    (report_dir / phase_bump.OLD_TAG_MARKER).write_text("v0.66.0\n")
    monkeypatch.setattr(_phase, "PHASE_TAG", "v0.70.0")
    monkeypatch.setattr(phase_bump, "_default_report_dir", lambda _tag: report_dir)
    monkeypatch.setattr(phase_bump, "_repo_root", lambda: tmp_path)
    seen: dict[str, str] = {}

    def fake_run(ctx, *, from_step, echo):  # noqa: ARG001 — the seam's shape
        seen.update(old=ctx.old_tag, new=ctx.new_tag)
        return report_dir / "report.md"

    monkeypatch.setattr(phase_bump, "run", fake_run)
    result = CliRunner().invoke(phase_bump.main, ["v0.70.0", "--from-step", "8"])
    assert result.exit_code == 0, result.output
    assert seen == {"old": "v0.66.0", "new": "v0.70.0"}


def test_main_refuses_a_bump_to_the_current_pin(tmp_path, monkeypatch):
    monkeypatch.setattr(_phase, "PHASE_TAG", "v0.66.0")
    monkeypatch.setattr(phase_bump, "_default_report_dir", lambda _tag: tmp_path)
    result = CliRunner().invoke(phase_bump.main, ["v0.66.0"])
    assert result.exit_code != 0
    assert "already v0.66.0" in result.output


# ── recovery fire counts (ADR-0038: fire count → 0 → retire) ───────────────────


def _recovered(token: str, *subject: str, clause: tuple[str, ...] = ()):
    from types import SimpleNamespace

    return SimpleNamespace(recovered_by=token, subject=subject, clause=clause)


def _tree(*effects):
    from types import SimpleNamespace

    return SimpleNamespace(units=(SimpleNamespace(effects=effects),))


def test_roster_counts_read_the_rosters_and_the_substrate_fixtures():
    counts = phase_bump.roster_counts(
        ("Draw", "DealDamage", "Cascade"),
        {"Cascade"},
        {"population": {"Draw": 5, "DealDamage": 2, "Cascade": 0}},
        {"tagged": [{}, {}], "structs": [{}]},
    )
    assert counts == phase_bump.RosterCounts(3, 1, 2, 2, 1)
    text = phase_bump.render_roster_counts(counts, "v0.70.0")
    assert text.startswith("# v0.70.0: written by bump-phase-pin")
    assert "DISTINCT_VARIANTS_OBSERVED = 2\n" in text


def test_the_committed_roster_counts_block_is_the_one_the_bump_rewrites():
    """The real mirror test carries the marker block, and the bump's own render of
    today's rosters and fixtures reproduces it: a hand edit or a stale block fails."""
    repo = Path(__file__).resolve().parents[2]
    text = (repo / phase_bump.ROSTER_COUNTS_FILE).read_text()
    variants = (repo / phase_bump.VARIANTS_FILE).read_text()
    zeros = re.findall(
        r'^        "([A-Za-z0-9_]+)",$',
        variants.split(phase_bump.ZERO_BEGIN)[1],
        re.MULTILINE,
    )
    counts = phase_bump.roster_counts(
        phase_bump.parse_effect_enum_from_variants(variants),
        zeros,
        json.loads((repo / phase_bump.POPULATION_FIXTURE).read_text()),
        json.loads((repo / phase_bump.SCHEMA_FIXTURE).read_text()),
    )
    rewritten = phase_bump.rewrite_between_markers(
        text,
        phase_bump.COUNTS_BEGIN,
        phase_bump.COUNTS_END,
        phase_bump.render_roster_counts(counts, _phase.PHASE_TAG),
    )
    assert rewritten == text


def test_recovery_counts_tokens_and_marks():
    plain = _recovered("")  # a typed node: never counted
    trees = [
        _tree(_recovered("destroy", "Targeted", "Creature"), plain),
        _tree(_recovered("destroy", "Self"), _recovered("draw")),
        # a row reading into ``clause`` (make_token) counts its marks there
        _tree(_recovered("make_token", clause=("OtherPlayer",))),
    ]
    counts = phase_bump.recovery_counts(
        trees,
        ("destroy", "draw", "mill"),
        ("Self", "Targeted", "Player", "OtherPlayer"),
    )
    assert counts.tokens == {"destroy": 2, "draw": 1, "mill": 0}
    assert counts.marks == {"Self": 1, "Targeted": 1, "Player": 0, "OtherPlayer": 1}


def test_render_recovery_flags_zero_counts():
    counts = phase_bump.RecoveryCounts({"destroy": 2, "mill": 0}, {"Player": 0})
    text = "\n".join(phase_bump.render_recovery(counts, 10))
    assert "ZERO — retire-ready (ADR-0038): token mill" in text
    assert "ZERO — retire-ready (ADR-0038): mark Player" in text
    assert "token destroy" not in text.split("- tokens:")[0]


def test_render_recovery_all_firing():
    counts = phase_bump.RecoveryCounts({"destroy": 2}, {"Self": 1})
    text = "\n".join(phase_bump.render_recovery(counts, 10))
    assert "every token and decoration mark fires" in text


def _arena_ctx(tmp_path, monkeypatch, runner):
    archive = tmp_path / "arena"
    (archive / "reports").mkdir(parents=True)
    db = tmp_path / "Raw_CardDatabase_x.mtga"
    db.write_bytes(b"")
    monkeypatch.setenv("MTG_SKILLS_ARENA_CARD_DB", str(db))
    ctx = BumpContext(
        repo=tmp_path,
        old_tag="v0.66.0",
        new_tag="v0.70.0",
        report_dir=tmp_path / "report",
        runner=runner,
        fetch=lambda _url: pytest.fail("no fetch"),
        card_data_path=lambda: pytest.fail("no card data"),
        bulk_path=None,
        arena_archive=archive,
    )
    ctx.report_dir.mkdir()
    return ctx, archive


def _arena_report(status: str) -> dict:
    row = {
        "key": "m#1#0",
        "card": "Lightning Bolt",
        "arena_text": None,
        "status": status,
        "checks": [],
    }
    return {"resolutions": [row], "triggers": []}


def _crosscheck_writing(report: dict, seen: list):
    """A runner standing in for the crosscheck: it keeps the new pin's report."""

    def runner(argv):
        seen.append(list(argv))
        archive = Path(argv[argv.index("--archive") + 1])
        (archive / "reports" / "v0.70.0.json").write_text(json.dumps(report))
        return subprocess.CompletedProcess(argv, 0, stdout="# summary\n", stderr="")

    return runner


def test_arena_step_lists_the_rows_the_new_pin_changed(tmp_path, monkeypatch):
    seen: list = []
    runner = _crosscheck_writing(_arena_report("arena-extra"), seen)
    ctx, archive = _arena_ctx(tmp_path, monkeypatch, runner)
    old = archive / "reports" / "v0.66.0.json"
    old.write_text(json.dumps(_arena_report("agree")))
    phase_bump.step_arena(ctx)
    assert "--no-live" in seen[0]  # archive games only, on both sides of the diff
    (change,) = ctx.report.arena
    assert change["before"]["status"] == "agree"
    assert change["after"]["status"] == "arena-extra"
    text = phase_bump.render_report(ctx.report)
    assert "## Against Arena's game logs" in text
    assert "Lightning Bolt** (resolutions): (spell) — agree → arena-extra" in text
    assert (ctx.report_dir / "arena-crosscheck.md").read_text() == "# summary\n"


def test_arena_step_without_a_baseline_notes_it(tmp_path, monkeypatch):
    runner = _crosscheck_writing(_arena_report("agree"), [])
    ctx, _ = _arena_ctx(tmp_path, monkeypatch, runner)
    phase_bump.step_arena(ctx)
    assert ctx.report.arena is None
    assert any("no report for v0.66.0" in n for n in ctx.report.notes)


def test_arena_step_without_an_archive_is_skipped(tmp_path, monkeypatch):
    ctx, _ = _arena_ctx(tmp_path, monkeypatch, lambda _argv: pytest.fail("ran"))
    ctx.arena_archive = None
    phase_bump.step_arena(ctx)
    assert ctx.report.arena is None
    assert "## Against Arena's game logs" not in phase_bump.render_report(ctx.report)


def test_arena_step_with_no_changes_says_so(tmp_path, monkeypatch):
    runner = _crosscheck_writing(_arena_report("agree"), [])
    ctx, archive = _arena_ctx(tmp_path, monkeypatch, runner)
    (archive / "reports" / "v0.66.0.json").write_text(
        json.dumps(_arena_report("agree"))
    )
    phase_bump.step_arena(ctx)
    assert ctx.report.arena == []
    assert "- no verdict changed on the logged games" in phase_bump.render_report(
        ctx.report
    )


def test_arena_step_survives_a_failed_crosscheck(tmp_path, monkeypatch):
    def runner(argv):
        return subprocess.CompletedProcess(argv, 2, stdout="", stderr="no logs to read")

    ctx, archive = _arena_ctx(tmp_path, monkeypatch, runner)
    (archive / "reports" / "v0.66.0.json").write_text("{not json")
    phase_bump.step_arena(ctx)
    assert ctx.report.arena is None
    assert any("crosscheck failed (no logs to read)" in n for n in ctx.report.notes)


def test_arena_step_survives_a_damaged_baseline(tmp_path, monkeypatch):
    runner = _crosscheck_writing(_arena_report("agree"), [])
    ctx, archive = _arena_ctx(tmp_path, monkeypatch, runner)
    (archive / "reports" / "v0.66.0.json").write_text("{not json")
    phase_bump.step_arena(ctx)
    assert ctx.report.arena is None
    assert any("could not diff the reports" in n for n in ctx.report.notes)
