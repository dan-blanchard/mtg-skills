"""A reviewer's verdict file (``_guards/verdicts.py``): every key of it is checked."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mtg_utils._guards import verdicts

HEAD = "0123456789abcdef0123456789abcdef01234567"
GOOD = {
    "slice": "fictional",
    "head": HEAD,
    "verdict": "MERGE",
    "cards_read": ["Divination"],
    "rules_read": ["120.1"],
    "report": "review.md",
}


def write(folder: Path, held: object) -> Path:
    (folder / "review.md").write_text("what was read\n")
    path = folder / "verdict.json"
    path.write_text(held if isinstance(held, str) else json.dumps(held))
    return path


def test_a_whole_verdict_is_read(tmp_path):
    said = verdicts.read(write(tmp_path, GOOD))
    assert (said.slice, said.head, said.verdict) == ("fictional", HEAD, "MERGE")
    assert (said.cards_read, said.rules_read) == (("Divination",), ("120.1",))
    assert said.report == tmp_path.resolve() / "review.md"
    whole = {**GOOD, "report": str(tmp_path / "review.md"), "cards_read": []}
    path = write(tmp_path, {**whole, "no_cards": "a tool: no card's number moves"})
    assert verdicts.read(path).no_cards.startswith("a tool")


@pytest.mark.parametrize("word", verdicts.WORDS)
def test_the_words_are_closed(tmp_path, word):
    assert verdicts.read(write(tmp_path, {**GOOD, "verdict": word})).verdict == word


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ("{", "not JSON"),
        ([], "no JSON object"),
        ({"slice": ""}, "`slice` is missing"),
        ({"head": HEAD[:12]}, "no whole commit"),
        ({"head": HEAD.upper()}, "no whole commit"),
        ({"verdict": "MERGE AFTER TEXT FIXES"}, "not one of MERGE, MEND FIRST"),
        ({"verdict": None}, "`verdict` is missing"),
        ({"cards_read": []}, "no card was read"),
        ({"cards_read": "Divination"}, "`cards_read` is no list"),
        ({"rules_read": None}, "`rules_read` is no list"),
        ({"rules_read": [""]}, "`rules_read` is no list"),
        ({"report": "no-such.md"}, "there is no report"),
        ({"report": ""}, "`report` is missing"),
    ],
)
def test_what_is_wrong_is_one_line(tmp_path, change, why):
    held = {**GOOD, **change} if isinstance(change, dict) else change
    path = write(tmp_path, held)
    with pytest.raises(ValueError) as said:  # noqa: PT011  # its line is read below
        verdicts.read(path)
    assert why in str(said.value)
    assert "\n" not in str(said.value)


def test_no_file_and_an_empty_report_are_wrong(tmp_path):
    with pytest.raises(ValueError, match="no such file"):
        verdicts.read(tmp_path / "verdict.json")
    path = write(tmp_path, GOOD)
    (tmp_path / "review.md").write_text("")
    with pytest.raises(ValueError, match="there is no report"):
        verdicts.read(path)
