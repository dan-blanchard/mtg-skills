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
kinds the file's ``out`` table names (each a tag of the link's ``condition``
(``terms.condition_leaf``'s signature) or a typed read of it,
``reads.condition_reads``): untyped, met or never met on the counted cast, true on
its arrival turn only, met by the card's own choice as it enters, an opponent's
payment (decisions 13, 80); the source met only in another zone, an opponent's
state, a use count this turn, a static's exclusive otherwise arm, a cap on the
card's own counters, a keyword of a card it exiled, a creature subtype, a count of
yours at or above the table's bar (G291); a count of an earlier, counted effect
above one and a full party (G296); the city's blessing (a high bar), a completed
dungeon and a count of a land subtype (the deck's other cards), an opponent's loss of
life, "an opponent controls no creatures" and "any player controls" (the opponents'
board in part) and a source attacking or blocking on a lasting static (G313, G317).
A lifted reading the family still leaves unsized (another word behind the condition:
an X amount, a ward, a narrowed pick) keeps the first word.

A ROW WITH NO ``lift`` (another formula: batch Q2's uses by rule and trick parts,
the arrivals', counters', bodies' and Q3.2/Q3.3 rows) is its number's own reading:
found by :func:`row_for` where its family and word are its own, by id (:func:`row`)
where a word is shared, and marked (:func:`marked`) or factored by its number;
:func:`reread` applies only a row with a ``lift`` (Q1.1-Q1.6, Q3.1).
"""

from __future__ import annotations

import dataclasses
import functools
import importlib
import re
from typing import TYPE_CHECKING, Any, cast

from mtg_utils._analysis.links.impact import _CONDITION_WORDS, _figure
from mtg_utils._card_ir.crosswalk.reads import (
    COND_COMBAT_STEP,
    COND_COUNTER_CAP,
    COND_CREATURE_TYPE,
    COND_EARLIER_AMOUNT,
    COND_FULL_PARTY,
    COND_LAND_SUBTYPE,
    COND_LIFE_AT_MOST,
    COND_OTHER_SUBTYPE,
    COND_THRESHOLD,
)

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
COUNTERING = "countering"
#: The words a link read at the one condition value would NOT be given (G291.6,
#: .7 and G296): its condition names a creature subtype or a full party (the
#: narrowed share of decision 77, a later row's), a count of yours at or above the
#: table's bar, or a count of an earlier effect above one.
TYPE_MATCH = "a type match in the condition: the narrowed share's, a later row"
HIGH_THRESHOLD = "a high threshold: unread"
#: G296.1: a condition comparing an earlier effect's amount with a number above one.
EARLIER_AMOUNT = (
    "a count of an earlier, counted effect: the condition value cannot read it"
)
#: The typed conditions (``condition_tags``) read as a high bar (the city's blessing
#: is ten permanents, CR 702.131a: G291.7) and as a type match of the deck's other
#: cards (a completed dungeon, a count of a land subtype: G291.6) (G313.3).
_HIGH_TAGS: frozenset[str] = frozenset({"HasCityBlessing"})
_MATCH_TAGS: frozenset[str] = frozenset(
    {"CompletedADungeon", COND_LAND_SUBTYPE, COND_OTHER_SUBTYPE}
)
#: The ``out`` block's row for the bar (``{"value": N, "why": ...}``).
_BAR = "threshold_at_least"
#: A trigger's gate for a clause phase parked in it (``reads.trigger_gates``).
_RESIDUE = "residue"
#: The amounts a reading carries, each multiplied by the factor.
_AMOUNTS = ("value", "events", "asked", "life", "uses")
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
    """The rows :func:`reread` applies, by (family, word): the rows that LIFT a
    condition (their ``lift``: batch Q1's, and a static on itself, batch Q3). A row
    with no lift is its number's own reading and is never reread."""
    return {key: row for key, row in _by_word().items() if row.get("lift")}


@functools.cache
def _by_word() -> dict[tuple[str, str], Mapping[str, Any]]:
    """Every row its family and word alone find (:func:`row_for`: the lifted
    rows, the arrivals rows of batch Q4). A word several rows of one family share
    (the uses by rule, batch Q2: one word, a row a kind of trigger) finds none of
    them: their number reads each by id (:func:`row`)."""
    keys = [(str(row["family"]), word_of(row)) for row in table()["rows"]]
    return {
        key: row
        for key, row in zip(keys, table()["rows"], strict=True)
        if keys.count(key) == 1
    }


def row(row_id: str) -> Mapping[str, Any]:
    """The row ``row_id`` (a number's own function reads it: the uses by rule,
    batch Q2)."""
    return next(r for r in table()["rows"] if r["id"] == row_id)


def step(name: str) -> float:
    """A step of the table's ``ladder``: how often a condition nobody counts holds,
    stated by the counted one most like it (``seldom``, ``sometimes``, ``even``),
    where the one condition value is plainly wrong for it."""
    return float(table()["ladder"][name]["value"])


def beyond(name: str) -> int:
    """The bound from which a condition almost never holds (the table's ``beyond``):
    its line reads nothing, with its word."""
    return int(table()["beyond"][name])


def factor(row: Mapping[str, Any]) -> float:
    """The row's factor: a ``step`` of the ladder, the general input its ``ref``
    names, or the stated ``value`` the row itself holds (a find or hold share: the
    arrivals rows; a reading by a family's stated formula, marked: batch Q3)."""
    if "step" in row["factor"]:
        return step(row["factor"]["step"])
    if "value" in row["factor"]:
        return float(row["factor"]["value"])
    return float(_figure(*row["factor"]["ref"]))


def condition_tags(link: object) -> frozenset[str]:
    """The tags in a link's ``condition`` signature (``terms.condition_leaf``:
    ``Not(SourceIsTapped)``, ``And(DuringYourTurn,HasCounters)``)."""
    return frozenset(
        t for t in re.split(r"[^A-Za-z]+", getattr(link, "condition", "")) if t
    )


def _reads(link: object) -> tuple[tuple[str, int], ...]:
    return tuple(getattr(link, "condition_reads", ()))


def _high(link: object) -> bool:
    """Whether a count of yours in the link's condition reaches the table's bar, or
    the condition keeps your life total down at a printed number (G336 F4: hard to
    reach in a game going well, the same word)."""
    bar = int(table()["out"][_BAR]["value"])
    return any(
        (name == COND_THRESHOLD and n >= bar) or name == COND_LIFE_AT_MOST
        for name, n in _reads(link)
    )


def _out_kinds(link: object) -> frozenset[str]:
    """The OUT kinds of the link's condition: its signature's tags and its typed
    reads (``reads.condition_reads``) the ``out`` block names, the bar's row
    among them for a high count, a cap only on a counter placement and a count of
    the source's own counters on any (G309.4, G316)."""
    out = {k for k, why in table()["out"].items() if isinstance(why, str)}
    kinds = set(condition_tags(link) & out)
    for name, _n in _reads(link):
        if name == COND_COUNTER_CAP and getattr(link, "held", "") != "counter":
            continue
        if name == COND_COMBAT_STEP and getattr(link, "held", "") != "static":
            continue
        if name in out:
            kinds.add(name)
    if _high(link):
        kinds.add(_BAR)
    return frozenset(kinds)


def admits(link: object, *, ignore: frozenset[str] = frozenset()) -> bool:
    """Whether the link's condition is one the quick pass reads (the module's IN):
    not parked, not another's choice, not weighed as an arm, and none of the
    :func:`_out_kinds` (``ignore`` leaves kinds out of that, for
    :func:`out_word`)."""
    if (
        getattr(link, "parked", False)
        or getattr(link, "opponent_decides", False)
        or getattr(link, "cast_elsewhere", False)
        or getattr(link, "branch", ())
        or _RESIDUE in getattr(link, "gates", ())
    ):
        return False
    return not _out_kinds(link) - ignore


def out_word(family: str, word: str, *links: object) -> str:
    """The word a link a row reads keeps when the row does not: ``word``, but the
    type-match word where the condition names a creature subtype and the
    high-threshold word where it reaches the bar (G291.6, .7), the type-match word
    for a full party and the earlier-amount word for a count of an earlier effect
    (G296), when nothing else keeps it out; ``word`` for any other word or kind."""
    if (family, word) not in _rows():
        return word
    match = frozenset({COND_CREATURE_TYPE, COND_FULL_PARTY}) | _MATCH_TAGS
    ignore = frozenset({COND_EARLIER_AMOUNT, _BAR}) | match | _HIGH_TAGS
    if not all(admits(link, ignore=ignore) for link in links):
        return word
    if any(match & _out_kinds(link) for link in links):
        return TYPE_MATCH
    if any(COND_EARLIER_AMOUNT in _out_kinds(link) for link in links):
        return EARLIER_AMOUNT
    if any(_high(link) or _HIGH_TAGS & _out_kinds(link) for link in links):
        return HIGH_THRESHOLD
    return word


def row_for(family: str, word: str, *links: object) -> Mapping[str, Any] | None:
    """The row that reads ``word`` of ``family``, ``None`` where there is none or
    a link's condition is OUT."""
    row = _by_word().get((family, word))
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


def marked[P](part: P, row: Mapping[str, Any]) -> P:
    """``part`` (a number's own sized reading under a row of its own formula) as
    the row's reading: status QUICK, the row's id among its inputs, no factor (the
    number's function applied it)."""
    obj = cast("Any", part)
    names = {fl.name for fl in dataclasses.fields(obj)}
    changes: dict[str, Any] = {"status": QUICK}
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
    if row is None or not row.get("lift"):
        # a row with no lift is its family's own reading, marked where it sizes
        return None
    got = recompute(lifted(link))
    sized = getattr(got, "value", 0) or getattr(got, "life", 0)
    if not sized or getattr(got, "word", ""):
        return None
    return quick(got, row)


__all__ = [
    "BOOST",
    "COUNTERING",
    "EARLIER_AMOUNT",
    "HIGH_THRESHOLD",
    "LIFTED",
    "MANA",
    "PROTECTION",
    "QUICK",
    "TYPE_MATCH",
    "admits",
    "condition_tags",
    "factor",
    "lifted",
    "marked",
    "out_word",
    "quick",
    "reread",
    "row",
    "row_for",
    "table",
    "word_of",
]
