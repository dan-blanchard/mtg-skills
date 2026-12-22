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

**The typed ability stands in the parked one's place** and keeps the card's printed
words, in its descriptions and in its mode texts (the printed modes', else the ability's
words once a mode): our words are shown nowhere. What the new words put in another
list of the record (a static beside an activated ability, a keyword) is added at that
list's end.

The first stage of :func:`~mtg_utils._card_ir.trees.corrected_record`, so a typed
ability runs through every later correction (a renamed shape written back, a dropped
keyword restored) as one phase wrote itself does.
``test_reworded_clauses.py``'s canary fails once phase reads the card's own words, or
parks them otherwise: then the row goes, or is made again.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Iterator
from functools import cache
from importlib.resources import files

#: The table's digest. The tree store's key hashes this module and not the table, so a
#: changed table must change this line: :func:`reworded_rows` refuses any other.
REWORDED_SHA256 = "ab23f7d81f408d69e5f19e93e3ccc7c294c595541b5ac5b98c2f71c8582d3048"

#: The lists of a face record that hold abilities.
FIELDS = ("abilities", "triggers", "static_abilities", "replacements")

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


@cache
def reworded_rows() -> tuple[dict, ...]:
    """The table's rows, as the tool wrote them."""
    raw = files("mtg_utils").joinpath("data/reworded_clauses.json").read_bytes()
    found = hashlib.sha256(raw).hexdigest()
    if found != REWORDED_SHA256:
        msg = f"reworded_clauses.json is {found}: write it into REWORDED_SHA256"
        raise ValueError(msg)
    return tuple(json.loads(raw)["rows"])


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


def reworded_row(field: str, ability: object) -> dict | None:
    """The row of ``ability`` as phase writes it in the list ``field``."""
    if not isinstance(ability, dict):
        return None
    same = _by_words().get((field, _spaced(ability.get("description"))))
    return same.get(tuple(parked_clauses(ability))) if same else None


def correct_reworded_clauses(rec: dict) -> dict:
    """``rec`` with each ability a row holds in its typed form (a copy when any)."""
    found = [
        (field, at, row)
        for field in FIELDS
        for at, ability in enumerate(rec.get(field) or ())
        if (row := reworded_row(field, ability)) is not None
    ]
    if not found:
        return rec
    out = {**rec, **{f: list(rec.get(f) or ()) for f in (*FIELDS, "keywords")}}
    for field, at, row in reversed(found):  # from the end: each place still stands
        typed = copy.deepcopy(row["typed"])
        out[field][at : at + 1] = typed.pop(field, [])
        for other, more in typed.items():
            out[other].extend(more)
    return out
