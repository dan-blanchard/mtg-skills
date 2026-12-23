"""An ability holding a clause phase leaves unparsed, as phase reads it once the
clause is said in words it knows.

"That player loses 1 life and mills a card" is parked; "that player loses 1 life. That
player mills a card" is read. ``data/reworded_clauses.json`` holds one row an ability:
the ability as phase holds it, our words, and the ability phase's own parser makes of
them. The file is written by a tool (``tools/box/reworded_rows.py`` beside the
measurements, over phase's own parser at the pinned tag), never by hand, and made again
at a parser bump.

**The key is equality**, never a pattern and never a card's name: the ability's own
words (``said``) and the parked clauses inside it (``parked``), spaces normalised, in
the list of the record it stands in (``field``). The ``card`` a row prints is for its
reader and its canary. A row whose ability phase prints without words is keyed on its
parked clauses alone; the tool refuses a key two different abilities of the pool share.
Cards that print the same ability share its row; a row that is right for one of them
alone names it (``only``: :func:`reaches`).

**A row whose words only stand in for the card's** ("a 2/2" for "a 0/0 that gets +1/+1
for each artifact you control", a discard for "exile a card from your hand") is marked
``numbers``: the numbers read the card with it (``links.opened.near``), and the lanes,
which ask what a card says, read phase's own ability.

**The typed ability stands in the parked one's place** and keeps the card's printed
words, in its descriptions and in its mode texts (the printed modes', else the ability's
words once a mode): our words are shown nowhere. What the new words put in another
list of the record (a static beside an activated ability, a keyword) is added at that
list's end.

The first stage of :func:`~mtg_utils._card_ir.trees.corrected_record`, so a typed
ability runs through every later correction (a renamed shape written back, a dropped
keyword restored) as one phase wrote itself does.
**An ability phase reads in full, and wrongly**, is said in its words the same way
("If it's a land or double-faced card, draw a card" kept the draw and lost its "if").
``data/misread_abilities.json`` holds one row an ability, written by the same tool. Such
an ability may park nothing, so its key is its words and phase's own reading of them,
whole (``read``, a digest): a parser that reads it otherwise finds no row.

``test_reworded_clauses.py``'s canary fails once phase reads the card's own words, or
parks them otherwise: then the row goes, or is made again.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Container, Iterator
from functools import cache
from importlib.resources import files

#: The table's digest. The tree store's key hashes this module and not the table, so a
#: changed table must change this line: :func:`reworded_rows` refuses any other.
REWORDED_SHA256 = "8e7a58d333cc7af52de91b89684723595cd223a07fce1dd2e6fea8118756b8fe"

#: The same for the abilities phase reads wrongly.
MISREAD_SHA256 = "c101253309425511650d511072558e738df1330d2fc4fc0dd58f25f80a3dc9df"

#: The same for the lines read wrongly that are left open.
OPEN_SHA256 = "95a28ca636435cdd255e9b2aab96b4c3c2bab10bebe27d75e62a04dbdc2d7685"

#: The lists of a face record that hold abilities.
FIELDS = ("abilities", "triggers", "static_abilities", "replacements")
#: The other ways to cast a face, of which phase keeps no words (``said`` empty): what a
#: misread row may type beside the abilities.
_MENDED = (*FIELDS, "casting_options")

Key = tuple[str, str, tuple[str, ...]]


def _spaced(text: object) -> str:
    return " ".join(str(text or "").split())


def parked_clauses(node: object) -> Iterator[str]:
    """``label: words`` of each clause phase parks in ``node``, in the record's
    order."""
    if isinstance(node, dict):
        if node.get("type") == "Unimplemented":
            yield f"{node.get('name')}: {_spaced(node.get('description'))}"
        for value in node.values():
            yield from parked_clauses(value)
    elif isinstance(node, list):
        for value in node:
            yield from parked_clauses(value)


def _table(name: str, digest: str) -> tuple[dict, ...]:
    raw = files("mtg_utils").joinpath(f"data/{name}").read_bytes()
    found = hashlib.sha256(raw).hexdigest()
    if found != digest:
        msg = f"{name} is {found}: write it into this module"
        raise ValueError(msg)
    return tuple(json.loads(raw)["rows"])


@cache
def reworded_rows() -> tuple[dict, ...]:
    """The table's rows, as the tool wrote them."""
    return _table("reworded_clauses.json", REWORDED_SHA256)


@cache
def misread_rows() -> tuple[dict, ...]:
    """The rows of the abilities phase reads wrongly, as the tool wrote them."""
    return _table("misread_abilities.json", MISREAD_SHA256)


@cache
def open_rows() -> dict[str, dict]:
    """The rows of ``open_lines.json`` by the reading they key on. ``stands``: the
    families whose figure on the line is right as far as it goes, ``*`` for all."""
    return {row["read"]: row for row in _table("open_lines.json", OPEN_SHA256)}


@cache
def open_words() -> dict[str, str]:
    """The word of each line that is read wrongly and left open, by phase's reading
    of its ability (:func:`reading`), or, for a face phase has no record for, the
    digest of the face's printed text (:func:`text_reading`)."""
    return {read: row["word"] for read, row in open_rows().items()}


def text_reading(text: str) -> str:
    """The digest of a face's printed text, for a face phase has no record for."""
    return hashlib.sha256(text.encode()).hexdigest()


def reading(ability: dict) -> str:
    """The digest of ``ability`` as phase holds it."""
    said = json.dumps(ability, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(said.encode()).hexdigest()


@cache
def _by_reading() -> dict[tuple[str, str], dict[str, dict]]:
    """The misread rows by the list and the words of their ability, then by phase's
    reading of it."""
    out: dict[tuple[str, str], dict[str, dict]] = {}
    for row in misread_rows():
        out.setdefault((row["field"], _spaced(row["said"])), {})[row["read"]] = row
    return out


@cache
def _by_words() -> dict[tuple[str, str], dict[tuple[str, ...], dict]]:
    """The rows by the list and the words of their ability, then by what it parks."""
    out: dict[tuple[str, str], dict[tuple[str, ...], dict]] = {}
    for row in reworded_rows():
        same = out.setdefault((row["field"], _spaced(row["said"])), {})
        shut = tuple(row["parked"])
        if shut in same or not shut:
            msg = f"a reworded row without a key of its own: {row['card']}"
            raise ValueError(msg)
        same[shut] = row
    return out


def reaches(row: dict, names: Container[str]) -> bool:
    """Whether ``row`` is for a card with faces ``names``: one with ``only`` is for the
    card that has a face of that name, and for no other card that holds the same
    ability. The one reading of ``only``, for every table of this module."""
    return "only" not in row or row["only"] in names


def reworded_row(field: str, ability: object, names: Container[str]) -> dict | None:
    """The row of ``ability`` as phase writes it in the list ``field`` of a card with
    faces ``names``."""
    row = _row_of(field, ability)
    return row if row is not None and reaches(row, names) else None


def _row_of(field: str, ability: object) -> dict | None:
    if not isinstance(ability, dict):
        return None
    key = (field, _spaced(ability.get("description")))
    if (read := _by_reading().get(key)) and (row := read.get(reading(ability))):
        return row
    same = _by_words().get(key)
    return same.get(tuple(parked_clauses(ability))) if same else None


def stands_in(rec: dict) -> bool:
    """Whether a row the numbers alone read (``numbers``) types an ability of
    ``rec``."""
    names = (str(rec.get("name") or ""),)
    return any(
        row.get("numbers")
        for field in _MENDED
        for ability in rec.get(field) or ()
        if (row := reworded_row(field, ability, names)) is not None
    )


def mended_words(rec: dict) -> frozenset[str]:
    """The words of each ability of ``rec``, as phase wrote it, a row types: what
    phase warns of there (a condition it dropped) the row has put back."""
    names = (str(rec.get("name") or ""),)
    return frozenset(
        str(ability.get("description"))
        for field in FIELDS
        for ability in rec.get(field) or ()
        if reworded_row(field, ability, names) is not None
        and ability.get("description")
    )


def correct_reworded_clauses(rec: dict, *, near: bool = False) -> dict:
    """``rec`` with each ability a row holds in its typed form (a copy when any); a row
    for the numbers alone only where ``near``."""
    names = (str(rec.get("name") or ""),)
    found = [
        (field, at, row)
        for field in _MENDED
        for at, ability in enumerate(rec.get(field) or ())
        if (row := reworded_row(field, ability, names)) is not None
        and (near or not row.get("numbers"))
    ]
    if not found:
        return rec
    held = [f for f in (*_MENDED, "keywords") if f in rec or f != _MENDED[-1]]
    out = {**rec, **{f: list(rec.get(f) or ()) for f in held}}
    for field, at, row in reversed(found):  # from the end: each place still stands
        typed = copy.deepcopy(row["typed"])
        out[field][at : at + 1] = typed.pop(field, [])
        for other, more in typed.items():
            out[other].extend(more)
    return out
