"""Tests for the snapshot builder's usage-derived name scan (AST-based)."""

import json
from unittest.mock import patch

from mtg_utils._analysis.bridge_ledger import BRIDGES
from mtg_utils.build_card_snapshot import (
    LEDGER_SOURCE,
    LINES_SOURCE,
    PRESET_SOURCE,
    _existing_names,
    _index_by_name,
    _scan_module,
    main,
    scan_test_usage,
)

# NB: the module under scan is a STRING — the test_card(...) calls inside it are
# data for the scanner, not calls this test file makes, so they must not feed
# the real snapshot. The scanner reads files, never strings in other files.


def test_scans_direct_literal_calls():
    src = 'def test_x():\n    assert test_card("Sol Ring")\n'
    assert _scan_module(src) == {"Sol Ring"}


def test_scans_derived_wrapper_and_apostrophes():
    # A wrapper counts because its DEFINITION forwards a parameter into the
    # testkit core — never because its name is on a hardcoded list (the old
    # list silently dropped any new helper a test file introduced).
    src = (
        "def _ks_real(name):\n"
        "    return {(s.key, s.scope) for s in test_signals(name)}\n"
        "def test_x():\n"
        '    _ks_real("Atraxa, Praetors\' Voice")\n'
    )
    assert _scan_module(src) == {"Atraxa, Praetors' Voice"}


def test_undefined_helper_names_are_not_wrappers():
    # A call to an undefined helper harvests nothing — wrapper status is
    # derived from a local def, not guessed from the name.
    src = 'def test_x():\n    _ks_real("Atraxa, Praetors\' Voice")\n'
    assert _scan_module(src) == set()


def test_scans_kwarg_forwarding_wrapper():
    # The wrapper forwards its own `name` param into the core helper via a
    # `name=` keyword rather than a bare positional — must be detected the
    # same as `test_signals(name)`.
    src = (
        "def _ks_real(name):\n"
        "    return {(s.key, s.scope) for s in test_signals(name=name)}\n"
        "def test_x():\n"
        '    _ks_real("Sol Ring")\n'
    )
    assert _scan_module(src) == {"Sol Ring"}


def test_scans_kwarg_literal_call():
    # A direct core-helper call with the name passed as a keyword literal
    # (`test_card(name="Sol Ring")`) must harvest the same as a bare
    # positional literal call.
    src = 'def test_x():\n    assert test_card(name="Sol Ring")\n'
    assert _scan_module(src) == {"Sol Ring"}


def test_scans_wrapper_of_a_wrapper():
    src = (
        "def _inner(name):\n"
        "    return test_card(name)\n"
        "def _outer(name):\n"
        "    return _inner(name)\n"
        "def test_x():\n"
        '    _outer("Sol Ring")\n'
    )
    assert _scan_module(src) == {"Sol Ring"}


def test_scans_loop_tuple_feeding_a_helper():
    src = (
        "def test_x():\n"
        '    for n in ("Ghalta, Primal Hunger", "Goreclaw, Terror of Qal Sisma"):\n'
        "        assert test_signals(n)\n"
    )
    assert _scan_module(src) == {
        "Ghalta, Primal Hunger",
        "Goreclaw, Terror of Qal Sisma",
    }


def test_ignores_comments_and_docstrings():
    # The old regex scan false-positived on both of these ('…' and a card name
    # mentioned in prose); the AST never sees comments, and a docstring is not
    # a call argument.
    src = (
        '# a comment mentioning test_card("…") stays out\n'
        "def test_x():\n"
        '    """Mentions test_card("Harsh Mentor") in prose only."""\n'
        "    assert True\n"
    )
    assert _scan_module(src) == set()


def test_scans_parametrize_column_feeding_a_helper():
    # Only the column that actually flows into test_card(...) is harvested —
    # the `wanted` labels ("rat") are not card names and stay out.
    src = (
        "@pytest.mark.parametrize(\n"
        '    ("name", "wanted"),\n'
        "    [\n"
        '        ("Daring Saboteur", "rat"),\n'
        '        ("Divination", "orc"),\n'
        "    ],\n"
        ")\n"
        "def test_x(name, wanted):\n"
        "    assert not matches(test_card(name), wanted)\n"
    )
    assert _scan_module(src) == {"Daring Saboteur", "Divination"}


def test_scans_parametrize_comma_string_argnames_and_scalar_rows():
    src = (
        '@pytest.mark.parametrize("name", ["Duress", "Addle"])\n'
        "def test_x(name):\n"
        "    assert test_card_ir(name)\n"
    )
    assert _scan_module(src) == {"Duress", "Addle"}


def test_scans_pytest_param_rows():
    src = (
        '@pytest.mark.parametrize("name", [pytest.param("Peek"), "Telepathy"])\n'
        "def test_x(name):\n"
        "    assert test_signals(name)\n"
    )
    assert _scan_module(src) == {"Peek", "Telepathy"}


def test_scans_parametrize_rows_with_a_non_literal_cell():
    # A predicate beside the name is not a literal; the name column still counts.
    src = (
        '@pytest.mark.parametrize(("name", "pred"), [("Xathrid Demon", has_x)])\n'
        "def test_x(name, pred):\n"
        "    assert pred(test_card_ir(name))\n"
    )
    assert _scan_module(src) == {"Xathrid Demon"}


def test_ignores_parametrize_columns_not_feeding_a_helper():
    # `label` never reaches a helper call, so its values (which could collide
    # with real card names, e.g. "Mountain") are not harvested.
    src = (
        '@pytest.mark.parametrize("label", ["Mountain", "Island"])\n'
        "def test_x(label):\n"
        "    assert label\n"
    )
    assert _scan_module(src) == set()


def test_scans_real_cases_table_values():
    src = (
        "_REAL_CASES: dict[str, str] = {\n"
        '    "hand_disruption": "Duress",\n'
        '    "tap_down": "Yosei, the Morning Star",\n'
        "}\n"
    )
    assert _scan_module(src) == {"Duress", "Yosei, the Morning Star"}


def test_syntax_error_returns_empty():
    assert _scan_module("def broken(:\n") == set()


# ─── existing-snapshot-names union (task #86) ──────────────────────────────
#
# The AST scan is necessarily incomplete: a parametrize table built from a
# dynamic comprehension over imported registry data (e.g.
# ``[card for name in PRESETS for card in PRESETS[name].should_match]``, the
# real shape of ``TestStructuralPresetsAgainstSnapshot`` in
# test_theme_presets.py) has no string literal anywhere in the test file for
# the scanner to find. A bare regen must never silently drop such a name —
# it must be unioned in from the snapshot already on disk.


def test_existing_names_missing_file_returns_empty(tmp_path):
    assert _existing_names(tmp_path / "nope.json") == set()


def test_existing_names_reads_committed_card_keys(tmp_path):
    path = tmp_path / "snap.json"
    path.write_text(json.dumps({"cards": {"Sol Ring": {}, "Duress": {}}}))
    assert _existing_names(path) == {"Sol Ring", "Duress"}


def test_existing_names_malformed_json_returns_empty(tmp_path):
    path = tmp_path / "snap.json"
    path.write_text("not json")
    assert _existing_names(path) == set()


def test_main_carries_forward_a_name_only_the_snapshot_knows(tmp_path):
    """A name present only in the existing committed snapshot (never a scan
    hit, never --names/--names-file) survives a bare regen — the exact trap
    the AST scan can't see around a dynamic-comprehension parametrize table.
    """
    out_path = tmp_path / "card_snapshot.json"
    out_path.write_text(json.dumps({"cards": {"Only-In-Snapshot Card": {}}}))

    captured: dict = {}

    def fake_build_snapshot(names, out):
        captured["names"] = set(names)
        out.write_text(json.dumps({"cards": {n: {} for n in names}}))
        return out, {
            "cards": len(names),
            "requested": len(names),
            "unresolved": [],
            "no_phase_records": [],
            "bytes": out.stat().st_size,
        }

    with (
        patch(
            "mtg_utils.build_card_snapshot._test_file_usage",
            return_value={"Newly Scanned Card": set()},
        ),
        patch(
            "mtg_utils.build_card_snapshot.build_snapshot",
            side_effect=fake_build_snapshot,
        ),
    ):
        rc = main(["--out", str(out_path)])

    assert rc == 0
    assert "Only-In-Snapshot Card" in captured["names"]
    assert "Newly Scanned Card" in captured["names"]


def test_main_prune_drops_names_the_scan_no_longer_supplies(tmp_path):
    out_path = tmp_path / "card_snapshot.json"
    out_path.write_text(json.dumps({"cards": {"Stale Card": {}}}))

    captured: dict = {}

    def fake_build_snapshot(names, out):
        captured["names"] = set(names)
        out.write_text(json.dumps({"cards": {n: {} for n in names}}))
        return out, {
            "cards": len(names),
            "requested": len(names),
            "unresolved": [],
            "no_phase_records": [],
            "bytes": out.stat().st_size,
        }

    with (
        patch(
            "mtg_utils.build_card_snapshot._test_file_usage",
            return_value={"Fresh Card": set()},
        ),
        # The preset registry is a name source of its own; this test is about the
        # scan's names, so give it nothing.
        patch(
            "mtg_utils.build_card_snapshot._preset_fixture_names",
            return_value=set(),
        ),
        # So are the bridge ledger's pin list and the parser's work list.
        patch(
            "mtg_utils.build_card_snapshot._bridge_pin_names",
            return_value=set(),
        ),
        patch(
            "mtg_utils.build_card_snapshot._unread_line_names",
            return_value=set(),
        ),
        patch(
            "mtg_utils.build_card_snapshot.build_snapshot",
            side_effect=fake_build_snapshot,
        ),
    ):
        rc = main(["--out", str(out_path), "--prune"])

    assert rc == 0
    assert captured["names"] == {"Fresh Card"}


def test_main_reads_every_bridge_ledger_pin(tmp_path):
    """test_bridge_ledger parametrizes over the ledger itself, which the AST scan
    cannot see — so the builder reads every pin from the registry."""
    out_path = tmp_path / "card_snapshot.json"
    captured: dict = {}

    def fake_build_snapshot(names, out):
        captured["names"] = set(names)
        out.write_text(json.dumps({"cards": {}}))
        return out, {
            "cards": 0,
            "requested": len(names),
            "unresolved": [],
            "no_phase_records": [],
            "bytes": out.stat().st_size,
        }

    with (
        patch("mtg_utils.build_card_snapshot._test_file_usage", return_value={}),
        patch(
            "mtg_utils.build_card_snapshot._preset_fixture_names",
            return_value=set(),
        ),
        patch(
            "mtg_utils.build_card_snapshot._unread_line_names",
            return_value=set(),
        ),
        patch(
            "mtg_utils.build_card_snapshot.build_snapshot",
            side_effect=fake_build_snapshot,
        ),
    ):
        assert main(["--out", str(out_path)]) == 0

    assert captured["names"] == {pin for b in BRIDGES.values() for pin in b.pins}


def test_scan_test_usage_names_every_source_of_a_card(tmp_path):
    """The bump's "PINNED" bucket reads the same scan the snapshot is built
    from, with provenance: the test modules, a preset fixture, a ledger pin."""
    tests = tmp_path / "tests" / "mtg-utils"
    tests.mkdir(parents=True)
    (tests / "test_a.py").write_text(
        'def test_x():\n    assert test_card("Test Relic")\n'
    )
    (tests / "conftest.py").write_text('CARD = test_card("Test Blade")\n')
    with (
        patch(
            "mtg_utils.build_card_snapshot._preset_fixture_names",
            return_value={"Test Relic"},
        ),
        patch(
            "mtg_utils.build_card_snapshot._bridge_pin_names",
            return_value={"Test Pin"},
        ),
        patch(
            "mtg_utils.build_card_snapshot._unread_line_names",
            return_value={"Test Line"},
        ),
    ):
        usage = scan_test_usage(tmp_path)
    assert usage == {
        "Test Relic": ("tests/mtg-utils/test_a.py", PRESET_SOURCE),
        "Test Blade": ("tests/mtg-utils/conftest.py",),
        "Test Pin": (LEDGER_SOURCE,),
        "Test Line": (LINES_SOURCE,),
    }


# Machinery records: the index's name policy, not any real card's data.
def _printing(name: str, oid: str, layout: str = "normal") -> dict:
    return {"name": name, "oracle_id": oid, "layout": layout}


def test_index_keys_a_back_face_to_its_gameplay_card():
    """A back-face name resolves to the card it is a face of, not to an
    art-series record that shares the name (the Krallenhorde Howler trap)."""
    art = _printing("Back Face // Back Face", "oid-art", "art_series")
    dfc = _printing("Front Face // Back Face", "oid-dfc", "transform")
    index = _index_by_name([art, dfc], {"oid-dfc": [{}]})
    assert index["back face"] is dfc
    assert index["front face"] is dfc


def test_index_prefers_a_standalone_name_then_a_front_face_over_a_back_face():
    back = _printing("Other Card // Shared Name", "oid-back")
    front = _printing("Shared Name // Its Back", "oid-front")
    alone = _printing("Shared Name", "oid-alone")
    groups = {"oid-back": [{}], "oid-front": [{}], "oid-alone": [{}]}
    assert _index_by_name([back, front, alone], groups)["shared name"] is alone
    assert _index_by_name([back, front], groups)["shared name"] is front
