"""A card's words are never said in other words, and no table holds one card's structure
(the owner, 2026-12-23; docs/adr/0070/2026-12-23-our-parser-reads-the-line-or-nobody-
does.md). Our parser reads the printed words beside phase's parse and writes phase's own
typed form, by a rule for the sentence's pattern, or the line stays unread."""

import ast
import json
import re
from collections.abc import Iterator
from importlib.resources import files
from pathlib import Path

import pytest

import mtg_utils
from mtg_utils._card_ir.open_lines import (
    CASTS,
    FIELDS,
    open_rows,
    reading,
    text_reading,
)
from mtg_utils._card_ir.trees import corrected_record
from mtg_utils.testkit import test_card, test_phase_records

_DATA = Path(str(files("mtg_utils").joinpath("data")))
_CARD_IR = Path(mtg_utils.__file__).parent / "_card_ir"

#: The lines read wrongly that no rule reads yet. A rule that reads one takes it out:
#: the list may only shrink.
OPEN_LINES = 135


def _nodes(value: object) -> Iterator[dict]:
    if isinstance(value, dict):
        yield value
        for held in value.values():
            yield from _nodes(held)
    elif isinstance(value, list):
        for held in value:
            yield from _nodes(held)


def _typed(node: dict) -> bool:
    """Whether ``node`` is written as phase writes a node of a card: a ``type`` in its
    spelling (``DealDamage``) beside what the node holds."""
    tag = node.get("type")
    return isinstance(tag, str) and tag[:1].isupper() and len(node) > 1


@pytest.mark.parametrize("path", sorted(_DATA.glob("*.json")), ids=lambda p: p.name)
def test_no_data_file_holds_a_cards_structure(path):
    found = [n for n in _nodes(json.loads(path.read_bytes())) if _typed(n)]
    assert not found, (
        f"{path.name} holds typed nodes: a card's structure is written by a rule of our "
        "parser over its printed words, never kept in a table"
    )


def _records(name: str) -> list[dict]:
    """phase's records of each face of the card, none for a card it holds no record of."""
    found = []
    for face in dict.fromkeys((name, *name.split(" // "))):
        try:
            found.extend(test_phase_records(face))
        except KeyError:
            continue
    return found


# invariant: the work list holds only lines phase still reads as it did when they were
# opened; a line read otherwise is looked at again, and its row goes or is keyed anew
@pytest.mark.retirement_canary
@pytest.mark.parametrize("row", open_rows().values(), ids=lambda row: row["card"])
def test_an_open_line_still_stands_in_its_card(row):
    held = {
        reading(ability)
        for record in _records(row["card"])
        for field in (*FIELDS, CASTS)
        for ability in record.get(field) or ()
    }
    held |= {text_reading(test_card(row["card"]).get("oracle_text") or "")}
    held |= {
        text_reading(face.get("oracle_text") or "")
        for face in test_card(row["card"]).get("card_faces") or ()
    }
    assert row["read"] in held, row["card"]


def _rewritten(row: dict) -> bool:
    """Whether our correction layer hands the trees another ability than the one the
    row is keyed on."""
    return any(
        reading(ability) == row["read"]
        and ability not in (corrected_record(record).get(field) or ())
        for record in _records(row["card"])
        for field in (*FIELDS, CASTS)
        for ability in record.get(field) or ()
    )


# invariant: a row keys on phase's raw reading, so a line our own rules rewrite would
# stay open unseen: its row says what they mend and what is still wrong, or it goes
@pytest.mark.parametrize("row", open_rows().values(), ids=lambda row: row["card"])
def test_a_row_our_layer_rewrites_says_what_it_mends(row):
    assert _rewritten(row) == bool(row.get("mended", "").strip()), row["card"]


@pytest.mark.parametrize("row", open_rows().values(), ids=lambda row: row["card"])
def test_an_open_line_is_in_its_cards_own_words(row):
    """The words a row prints are phase's copy of the card's, never ours."""
    said = " ".join(str(row["said"] or "").split())
    if not said:
        return  # an ability phase holds without words: found by its reading
    held = [
        " ".join(words.split())
        for record in _records(row["card"])
        for node in _nodes(record)
        for key in ("description", "oracle_text")
        if isinstance(words := node.get(key), str)
    ]
    held += [
        " ".join((face.get("oracle_text") or "").split())
        for card in (test_card(row["card"]),)
        for face in (card, *(card.get("card_faces") or ()))
    ]
    assert any(said in words for words in held), row["card"]


def test_the_open_lines_only_shrink():
    assert len(open_rows()) <= OPEN_LINES


def _oracle_files() -> list[Path]:
    return sorted((_CARD_IR / "oracle").rglob("*.py"))


# invariant: a rule is made of the grammar's pieces, as phase's are of nom's
@pytest.mark.parametrize("path", _oracle_files(), ids=lambda p: p.name)
def test_a_rule_reads_words_by_the_grammar_alone(path):
    tree = ast.parse(path.read_text())
    names = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    assert "re" not in names, f"{path.name}: a regular expression reads no clause"
    asked = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert not asked & {"startswith", "endswith", "find", "split", "partition"}, (
        f"{path.name}: words are read by a production, never by a search in a string"
    )


#: The regular expressions that still read a parked clause outside the grammar
#: (``clause_grammar``, from "Sentences phase parks whole"). They move into productions
#: with the parser's slices; the number may only shrink.
PARKED_EXPRESSIONS = 22


def test_the_parked_expressions_only_shrink():
    source = (_CARD_IR / "clause_grammar.py").read_text()
    _, _, parked = source.partition("Sentences phase parks whole")
    assert parked, "the section's name changed: name it here again"
    assert len(re.findall(r"\bre\.compile\(", parked)) <= PARKED_EXPRESSIONS
