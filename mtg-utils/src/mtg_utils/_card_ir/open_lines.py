"""The lines phase reads wrongly that nothing of ours reads yet: OUR PARSER'S WORK LIST.

``data/open_lines.json`` names each such line by phase's own reading of it, whole (a
digest), with the word of what is wrong. It holds no reading of its own: a number leaves
the line out and says the word (``links.opened``), but in the families the row names
under ``stands``, whose figures the wrong word does not touch; and the line counts as
unread. A
parser that reads the line otherwise finds no row (the canary of
``test_no_words_said_otherwise.py`` fails), and a rule of our own parser
(``parked_sentences``, ``misparsed_shapes``) that reads the line's pattern takes its
rows away.

**What a card says is never written here in other words**, and no row holds a structure
of one card: a line is read by a rule for its pattern, from its printed words and
phase's parse, or it is not read (the owner's rule: ADR-0070's amendment "our parser
reads the line, or nobody does")."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Container
from functools import cache
from importlib.resources import files

#: The table's digest. The tree store's key hashes this module and not the table, so a
#: changed table must change this line: :func:`open_rows` refuses any other.
OPEN_SHA256 = "2a4eb87e0c697fe7f91ad436da0e7094e3b1291f06d573d44c4cc3096cafcac2"

#: The lists of a face record that hold abilities.
FIELDS = ("abilities", "triggers", "static_abilities", "replacements")

#: The list of a face record that holds the other ways to cast it.
CASTS = "casting_options"


@cache
def open_rows() -> dict[str, dict]:
    """The rows of ``open_lines.json`` by the reading they key on. ``stands``: the
    families whose figure on the line is right as far as it goes, ``*`` for all."""
    raw = files("mtg_utils").joinpath("data/open_lines.json").read_bytes()
    found = hashlib.sha256(raw).hexdigest()
    if found != OPEN_SHA256:
        msg = f"open_lines.json is {found}: write it into this module"
        raise ValueError(msg)
    return {row["read"]: row for row in json.loads(raw)["rows"]}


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


def reaches(row: dict, names: Container[str]) -> bool:
    """Whether ``row`` is for a card with faces ``names``: one with ``only`` is for the
    card that has a face of that name, and for no other card that holds the same
    ability."""
    return "only" not in row or row["only"] in names


def open_cast(record: dict, option: dict) -> bool:
    """Whether a row opens ``option``, one of the other ways to cast the face of
    ``record``: a part of its price is dropped ("Spend only mana produced by Treasures
    to cast it this way": Security Rhox), so no number reads it."""
    row = open_rows().get(reading(option))
    return row is not None and reaches(row, {str(record.get("name") or "")})
