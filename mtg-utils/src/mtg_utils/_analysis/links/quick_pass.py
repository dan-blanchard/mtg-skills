"""The quick pass's table (the owner's decisions 74, 75, 80 and 88): a reading
chosen on purpose for a kind of link its number leaves unsized, marked QUICK PASS,
counted apart and upgradable by a measurement (ADR-0070's amendment "the quick
pass: the one condition value").

ONE pinned file, ``data/quick_pass.json``, holds one ROW a reading: the word the
number gives the link now (``<module>.<CONSTANT>``), its family, its FORMULA, its
LIFT, its FACTOR (a figure's path in ``data/general_inputs.json``, never typed
here), the direction it errs and why it is this kind's reading (decision 13: a
reading chosen on purpose for its kind, never a figure known to be for another).

THE ONE FORMULA (batch Q1, decision 80), ``lifted``: the family's own reading of
the link re-run with its condition LIFTED (:func:`lifted`: ``conditional`` off and
the conservative rule's condition words dropped from ``unpriced``, so no part of
the family reads the condition), times the row's factor, the one condition value
(``condition`` in ``data/general_inputs.json``, the value the removal, draw, life
and mana numbers already read for a condition). The result keeps every amount of
the family's reading (its value, its events, its asked mana) times the factor, its
status QUICK PASS and the row's id among its inputs (:func:`quick`).

A link is read only where its condition is one the batch takes IN
(:func:`admits`): a condition the tree types, on the controller's board or the
game's state. OUT, keeping the number's word: a clause phase parked (``parked``, a
trigger's ``residue`` gate); another player's choice (``opponent_decides``); a
condition the counted cast never meets (``cast_elsewhere``); a condition the
outcomes machinery weighs as an exclusive arm (``branch``); and the condition
kinds the file's ``out`` table names, by the tags of the link's ``condition``
(``terms.condition_leaf``'s signature): untyped, met or never met on the counted
cast, true on its arrival turn only, met by the card's own choice as it enters, an
opponent's payment. A lifted reading the family still leaves unsized (another word
behind the condition: an X amount, a ward, a narrowed pick) keeps the first word.
"""

from __future__ import annotations

import dataclasses
import functools
import importlib
import re
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links.impact import _CONDITION_WORDS, _figure

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

#: The status of a quick-pass reading (``families.RANK``: worse than stated).
QUICK = "quick pass"
#: The one formula of batch Q1: the lifted reading times the row's factor.
LIFTED = "lifted"
#: The families whose numbers read a row (``families.FAMILIES``' names).
BOOST = "boost"
PROTECTION = "protection"
MANA = "mana"
#: A trigger's gate for a clause phase parked in it (``reads.trigger_gates``).
_RESIDUE = "residue"
#: The amounts a reading carries, each multiplied by the factor.
_AMOUNTS = ("value", "events", "asked")
_LINKS = "mtg_utils._analysis.links."


@functools.cache
def table() -> Mapping[str, Any]:
    """The pinned table (``data/quick_pass.json``)."""
    import json
    from importlib.resources import files

    path = files("mtg_utils").joinpath("data/quick_pass.json")
    return json.loads(path.read_text(encoding="utf-8"))


def word_of(row: Mapping[str, Any]) -> str:
    """The word a row reads (its ``<module>.<CONSTANT>`` resolved)."""
    module, name = str(row["word"]).rsplit(".", 1)
    return str(getattr(importlib.import_module(_LINKS + module), name))


@functools.cache
def _rows() -> dict[tuple[str, str], Mapping[str, Any]]:
    return {(str(row["family"]), word_of(row)): row for row in table()["rows"]}


def factor(row: Mapping[str, Any]) -> float:
    """The row's factor: the general input its ``ref`` names."""
    return float(_figure(*row["factor"]["ref"]))


def condition_tags(link: object) -> frozenset[str]:
    """The tags in a link's ``condition`` signature (``terms.condition_leaf``:
    ``Not(SourceIsTapped)``, ``And(DuringYourTurn,HasCounters)``)."""
    return frozenset(
        t for t in re.split(r"[^A-Za-z]+", getattr(link, "condition", "")) if t
    )


def admits(link: object) -> bool:
    """Whether the link's condition is one the quick pass reads (the module's IN)."""
    if (
        getattr(link, "parked", False)
        or getattr(link, "opponent_decides", False)
        or getattr(link, "cast_elsewhere", False)
        or getattr(link, "branch", ())
        or _RESIDUE in getattr(link, "gates", ())
    ):
        return False
    return not condition_tags(link) & frozenset(table()["out"])


def row_for(family: str, word: str, *links: object) -> Mapping[str, Any] | None:
    """The row that reads ``word`` of ``family``, ``None`` where there is none or
    a link's condition is OUT."""
    row = _rows().get((family, word))
    if row is None or not all(admits(link) for link in links):
        return None
    return row


def lifted[P](link: P) -> P:
    """``link`` with its condition lifted: ``conditional`` off and the
    conservative rule's condition words dropped from ``unpriced``."""
    obj = cast("Any", link)
    names = {f.name for f in dataclasses.fields(obj)}
    changes: dict[str, Any] = {"conditional": False}
    if "unpriced" in names:
        unpriced = getattr(obj, "unpriced", ())
        changes["unpriced"] = tuple(w for w in unpriced if w not in _CONDITION_WORDS)
    return cast("P", dataclasses.replace(obj, **changes))


def quick[P](part: P, row: Mapping[str, Any]) -> P:
    """``part`` (a family's sized reading of the lifted link) as the row's quick
    reading: every amount times the factor, status QUICK, the row's id among its
    inputs where the part carries inputs."""
    f = factor(row)
    obj = cast("Any", part)
    names = {fl.name for fl in dataclasses.fields(obj)}
    changes: dict[str, Any] = {
        name: getattr(part, name) * f for name in _AMOUNTS if name in names
    }
    changes["status"] = QUICK
    if "inputs" in names:
        changes["inputs"] = (*getattr(part, "inputs", ()), (str(row["id"]), QUICK))
    return cast("P", dataclasses.replace(obj, **changes))


def reread[P, Q](
    family: str, word: str, link: P, recompute: Callable[[P], Q], *links: object
) -> Q | None:
    """The quick reading of a link its number words ``word``: the family's own
    reading ``recompute`` of the lifted link (:func:`lifted`) through
    :func:`quick`; ``None`` where no row reads it, its condition is OUT, or the
    lifted reading is still unsized (another word behind the condition)."""
    row = row_for(family, word, link, *links)
    if row is None:
        return None
    got = recompute(lifted(link))
    if not getattr(got, "value", 0) or getattr(got, "word", ""):
        return None
    return quick(got, row)


__all__ = [
    "BOOST",
    "LIFTED",
    "MANA",
    "PROTECTION",
    "QUICK",
    "admits",
    "condition_tags",
    "factor",
    "lifted",
    "quick",
    "reread",
    "row_for",
    "table",
    "word_of",
]
