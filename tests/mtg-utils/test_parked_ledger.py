"""The ledger of parked clauses (ADR-0070's amendment of that name): a clause phase
leaves unparsed, found by equality on its own text, read by the coverage classes alone."""

from __future__ import annotations

import hashlib
import pathlib

import pytest

import mtg_utils
from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families, learned
from mtg_utils._analysis.links import impact as im
from mtg_utils._card_ir import parked_ledger as pl
from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

W, A, N, D = "W", "A", "N", "D"
#: sha256 of data/parked_ledger.json
TABLE = "240b1409a3d75375e5aceca79fae713c8ff46ec4a513c5cc428f46963c84eb3e"
HAS_ABILITIES = "static:Continuous/GrantAllActivatedAbilitiesOf"


def _classes(name: str) -> dict[int, tuple[str, tuple[str, ...], bool]]:
    row = families.card_row(test_card(name), im.LIMITED)
    return {
        a.unit: (a.cls, a.kinds or (a.key,) * bool(a.key), a.parked)
        for a in ac.classify(row)
        if a.unit >= 0
    }


@pytest.mark.parametrize(
    ("name", "unit", "want"),
    [
        # a whole line, learned: an activated ability, a static
        ("Smoke Teller", 0, (W, ("GenericEffect/AddStaticMode/rules",), False)),
        ("Drana and Linvala", 0, (W, (HAS_ABILITIES,), False)),
        # a clause beside a counted effect: the line stays counted, and learned too
        ("Goldberry, River-Daughter", 1, (A, ("MoveCounters",), False)),
        # its own line's rider: the counted line carries it
        ("Malicious Eclipse", 0, (A, (), False)),
        # carried outside the line: the choice two other lines read
        ("Scheming Fence", 0, (N, ("N6",), False)),
        # one word, two abilities: each keyed on its whole text
        ("Portent Tracker", 1, (W, ("battle counters",), False)),
    ],
)
def test_a_parked_clause_is_filed_by_its_row(name, unit, want):
    assert _classes(name)[unit] == want


# invariant: an "Otherwise" no row files and no read weighs stays parked
def test_the_same_word_in_another_ability_sets_no_mark():
    assert _classes("Matter Reshaper")[0][2] is True


def test_a_step_of_its_own_line_needs_a_counted_line():
    row = families.card_row(test_card("Smoke Teller"), im.LIMITED)
    unit = next(u for u in row["units"] if u["parked"])
    unit["parked"][0][2] = [ac.OWN_LINE, "its own line", "", "", False, False]
    (got,) = [a for a in ac.classify(row) if a.unit == unit["unit"]]
    assert (got.cls, got.parked) == (D, True)


def _amounts(name: str) -> dict[str, float]:
    return {
        x.kind: x.amount for x in learned.learned_lines(test_card(name), im.LIMITED)
    }


# a marked line reads its ability's own uses, at its cost and delivery
@pytest.mark.parametrize(
    ("name", "kind", "low", "high"),
    [
        # counters your creatures hold, put on its tokens: a copy, no proliferate
        # (CR 701.34a)
        ("Exotic Pets", "ReproduceEventCounters", 0.70, 0.83),
        ("Smoke Teller", "GenericEffect/AddStaticMode/rules", 0.60, 0.66),
        ("Prairie Dog", "AddCounter/turn", 0.17, 0.21),
        ("Dúnedain Rangers", "RingTemptsYou", 0.41, 0.46),
        ("Scout's Warning", "GrantNextSpellAbility", 0.5, 1.0),
        ("Elvish Refueler", "static:ModifyActivationLimit", 0.5, 3.0),
    ],
)
def test_a_marked_line_has_its_amount(name, kind, low, high):
    assert low < _amounts(name)[kind] < high


def test_a_marked_ability_is_used_as_often_as_its_typed_sister():
    got = _amounts("Portent Tracker")  # two {T} abilities, one typed
    assert got["battle counters"] == pytest.approx(got["Untap"])


def test_a_row_whose_ability_does_not_hold_its_clause_is_refused(monkeypatch):
    row = {"name": "otherwise", "clause": "Otherwise", "ability": "When ~ enters"}
    monkeypatch.setattr(pl, "ledger_rows", lambda: ({**row, "kind": "N21"},))
    pl._by_text.cache_clear()
    with pytest.raises(ValueError, match="does not contain its clause"):
        pl._by_text()
    pl._by_text.cache_clear()


def test_a_clause_one_word_off_sets_no_mark():
    for row in pl.ledger_rows():
        name, clause, ability = row["name"], row["clause"], row.get("ability", "")
        assert pl.line_for(name, f"  {clause} ", ability).kind == row["kind"]
        assert pl.line_for(name, clause + " again", ability) is None
        assert pl.line_for(name + "s", clause, ability) is None
        if ability:
            assert pl.line_for(name, clause, ability + " again") is None


# invariant: a changed row is a changed digest, here and in parked_ledger.py
def test_the_table_is_the_one_reviewed():
    path = pathlib.Path(mtg_utils.__file__).parent / "data/parked_ledger.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == TABLE


def test_every_row_names_a_kind_and_agrees_with_it():
    for row in pl.ledger_rows():
        kind = ac.LEARNED.get(row["kind"])
        if kind is None:
            assert row["kind"] in ac.COUNTED_ELSEWHERE, row["card"]
            assert row["carrier"], row["card"]
        else:
            assert (row["side"], row["measure"]) == (kind.side, kind.measure)
            assert "carrier" not in row, row["card"]


def test_nothing_reads_the_mark_but_the_coverage_classes():
    """No lane, no number and no family: the mark is a word for the meter."""
    names = (
        "parked_line",
        "ParkedLine",
        "PARKED_LINE_ATTR",
        "parked_ledger",
        "ledger_kinds",
    )
    package = pathlib.Path(mtg_utils.__file__).parent
    found = {
        str(path.relative_to(package))
        for path in package.rglob("*.py")
        if any(name in path.read_text(encoding="utf-8") for name in names)
    }
    assert found == {
        "_card_ir/parked_ledger.py",  # the table
        "_card_ir/parked_marks.py",  # the mark
        "_card_ir/recovery.py",  # sets it
        "_card_ir/unit_text.py",  # the coverage row carries it
        "_analysis/links/learned.py",  # asks which kinds a line carries
        "_analysis/links/ability_classes.py",  # files the ability by it
        "build_card_snapshot.py",  # its rows' cards go into the test snapshot
        "_guards/files.py",  # counts the table's rows: they may only shrink
    }


# invariant: the canary of the cards phase still parks
@pytest.mark.retirement_canary
@pytest.mark.parametrize(
    "name",
    [
        "Portent Tracker",
        "Smoke Teller",
        "Suppression Ray",
        "Elvish Refueler",
        "Prairie Dog",
        "Reiterating Bolt",
        "Flywheel Racer",
        "Dúnedain Rangers",
        "Case File Auditor",
        "Goldberry, River-Daughter",
        "Scheming Fence",
        "Falkenrath Gorger",
        "Herigast, Erupting Nullkite",
        "Drana and Linvala",
        "Malicious Eclipse",
        "Oath of Nissa",
        "Triskaidekaphobia",
        "Transmutation Font",
        "Kaheera, the Orphanguard",
        "Aurelia's Fury",
        "Public Enemy",
        "Scout's Warning",
        "Sharkey, Tyrant of the Shire",
        "Urza Assembles the Titans",
        "Izzet Generatorium",
        "Exotic Pets",
        "Ghostfire Blade",
        "Hold for Ransom",
        "Wumpus Aberration",
        "Say Its Name",
        "Pit Automaton",
    ],
)
def test_phase_still_parks_the_clause_canary(name):
    parked = {
        (
            pl.spaced(getattr(node, "name", "")),
            pl.spaced(node.description),
            pl.spaced(said),
        )
        for tree in trees_for(test_card(name))
        for unit in tree.units
        for said in (getattr(unit.node, "description", None),)
        for node in unit.iter_typed()
        if tag_of(node) == "Unimplemented"
    }
    for row in pl.ledger_rows():
        if row["card"] != name:
            continue
        ability = pl.spaced(row.get("ability", ""))
        assert any(
            (n, c) == (row["name"], pl.spaced(row["clause"])) and ability in ("", said)
            for n, c, said in parked
        ), (
            f"parked_ledger.json: RETIRE-READY: phase no longer parks {row['clause']!r} "
            f"on {name}. Delete the row, and look at what the typed line reads now, "
            "or key it again if phase parks it in other words."
        )


def test_every_row_has_its_canary():
    marks = test_phase_still_parks_the_clause_canary.pytestmark
    (names,) = [m.args[1] for m in marks if m.name == "parametrize"]
    assert {row["card"] for row in pl.ledger_rows()} == set(names)
