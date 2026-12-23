"""The ledger of parked clauses: one row a clause phase leaves unparsed whose place in
the value is known and is no number of ours (ADR-0070's amendment "a ledger of parked
clauses"; the owner's decisions 159 to 170).

A row (``data/parked_ledger.json``) is found by EQUALITY on phase's own parked text (the
``Unimplemented`` node's name and description, spaces normalised), never by a pattern
and never by a card's name: the ``card`` a row prints is for its reader and its canary.
A clause too short to stand alone ("Otherwise") is keyed on its ability's whole text
beside it (``ability``). A clause a number prices (cards, damage, counters, tokens,
life, mana, removal, a counterspell, a body's keyword) gets no row: it waits for a typed
form (``misparsed_shapes``).

The recovery stage calls :func:`mark_parked_lines`, which sets a
:class:`~mtg_utils._card_ir.parked_marks.ParkedLine` on the node; the coverage classes
read it (``unit_text.parked_clauses``) and nothing else does. When phase types a clause
its row fails ``test_parked_ledger.py``'s canary and goes.
"""

from __future__ import annotations

import hashlib
import json
from functools import cache
from importlib.resources import files
from typing import TYPE_CHECKING

from mtg_utils._card_ir.crosswalk.core import tag_of
from mtg_utils._card_ir.parked_marks import PARKED_LINE_ATTR, ParkedLine

if TYPE_CHECKING:
    from mtg_utils._card_ir.crosswalk.core import ConceptTree

#: The table's digest. The tree store's key hashes this module and not the table, so a
#: changed table must change this line: :func:`ledger_rows` refuses any other.
LEDGER_SHA256 = "37179e8359adb8e9a329881b4e224447d0832e55c188efc7211de8e2fd27ec7e"

#: A clause of fewer words says nothing alone: its row states its ability's text.
WORDS_ALONE = 4

Key = tuple[str, str, str]


def spaced(text: object) -> str:
    """``text`` with its spaces normalised, ``""`` for none."""
    return " ".join(str(text or "").split())


@cache
def ledger_rows() -> tuple[dict, ...]:
    """The table's rows, as written."""
    raw = files("mtg_utils").joinpath("data/parked_ledger.json").read_bytes()
    found = hashlib.sha256(raw).hexdigest()
    if found != LEDGER_SHA256:
        msg = f"parked_ledger.json is {found}: write it into LEDGER_SHA256"
        raise ValueError(msg)
    return tuple(json.loads(raw)["rows"])


@cache
def _by_text() -> dict[Key, ParkedLine]:
    out: dict[Key, ParkedLine] = {}
    for row in ledger_rows():
        ability = spaced(row.get("ability"))
        key = (row["name"], spaced(row["clause"]), ability)
        if key in out:
            msg = f"two rows of the parked ledger share a clause: {key}"
            raise ValueError(msg)
        if ability and key[1] not in ability:
            msg = f"a row's ability text does not contain its clause: {key}"
            raise ValueError(msg)
        if not ability and len(key[1].split()) < WORDS_ALONE:
            msg = f"a clause too short to stand alone needs its ability's text: {key}"
            raise ValueError(msg)
        out[key] = ParkedLine(
            kind=row["kind"],
            carrier=row.get("carrier", ""),
            side=row.get("side", ""),
            measure=row.get("measure", ""),
            condition=bool(row.get("condition")),
            whole=bool(ability),
        )
    return out


def line_for(name: str, clause: str, ability: str) -> ParkedLine | None:
    """The row of the clause ``name`` / ``clause`` standing in ``ability``."""
    rows, said = _by_text(), spaced(clause)
    return rows.get((name, said, spaced(ability))) or rows.get((name, said, ""))


def mark_parked_lines(tree: ConceptTree) -> None:
    """Leave each parked clause's ledger row on its node
    (:data:`~mtg_utils._card_ir.parked_marks.PARKED_LINE_ATTR`), wherever it stands
    under its unit: an effect, a cost or a granted ability."""
    for unit in tree.units:
        said = getattr(unit.node, "description", None)
        for node in unit.iter_typed():
            if tag_of(node) != "Unimplemented":
                continue
            line = line_for(
                str(getattr(node, "name", "") or ""),
                str(getattr(node, "description", "") or ""),
                str(said or ""),
            )
            if line is not None:
                object.__setattr__(node, PARKED_LINE_ATTR, line)
