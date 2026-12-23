"""The list of tests that wait for a rule of our own parser
(``fixtures/waits_for_a_rule.tsv``), or, under ``learn``, for a number to read what
phase types already: each names a test that exists and a card that still has a line
nobody reads, and the list only shrinks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from conftest import waiting_rows

from mtg_utils import testkit
from mtg_utils._card_ir.open_lines import open_rows

HERE = Path(__file__).parent

#: take a row out and lower this; never raise it
MOST = 69

#: phase drops these cards' words with no mark: the line waits while the record's
#: field still does not say the word
DROPPED = {
    "Security Rhox": ("casting_options", "Treasure"),
    # the Wizard token's own "{1}, Sacrifice this token: Counter ..." is not typed
    "Mage's Attendant": ("triggers", '"type": "Counter"'),
    # the trigger's whole sentence stands as an unknown mode
    "Cat Collector": ("triggers", '"mode": "LifeGained"'),
}


def _still_waits(card: str, marked: set[str]) -> bool:
    records = testkit.test_phase_records(card)
    if card in DROPPED:
        field, word = DROPPED[card]
        return all(word not in json.dumps(r.get(field)) for r in records)
    text = json.dumps(records)
    return card in marked or '"Unimplemented"' in text or '"Unrecognized"' in text


def test_the_list_is_sorted_and_only_shrinks():
    rows = waiting_rows()
    assert rows == sorted(set(rows))
    assert len(rows) <= MOST


def test_every_listed_test_exists():
    listed = {test for _rule, _card, test in waiting_rows()}
    files = sorted({str(HERE / test.split("::")[0]) for test in listed})
    got = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            "-p",
            "no:cacheprovider",
            *files,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    found = {
        f"{Path(path).name}::{name}"
        for path, sep, name in (line.partition("::") for line in got.stdout.split("\n"))
        if sep
    }
    assert listed - found == set()


def test_every_listed_card_still_has_a_line_waiting():
    ledger = json.loads(
        (Path(testkit.__file__).parent / "data" / "parked_ledger.json").read_text()
    )
    marked = {row["card"] for row in [*open_rows().values(), *ledger["rows"]]}
    cards = {card for rule, card, _test in waiting_rows() if rule != "learn"}
    assert [c for c in sorted(cards) if not _still_waits(c, marked)] == []
