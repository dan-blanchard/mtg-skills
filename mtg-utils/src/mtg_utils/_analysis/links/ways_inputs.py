"""The counted inputs of a card's ways to cast it (``data/ways_to_cast.json``;
ADR-0070's amendment "the counted inputs of the ways to cast").

This module only opens the file; ``links/ways.py`` alone reads it (a card cast for
less: ``tests/mtg-utils/test_links_ways_inputs.py`` guards that). Each table's unit and
population are the file's own ``meta.tables``; the counts are limited's: COUNTS ONLY.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from functools import cache
from importlib import resources
from typing import Any


@cache
def table() -> Mapping[str, Any]:
    """The file (``impact/ways-to-cast/inputs.py`` writes it)."""
    path = resources.files("mtg_utils.data").joinpath("ways_to_cast.json")
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def two_way() -> Mapping[str, Mapping[str, float]]:
    """By how many {2/C} symbols a cost has, the shares of its casts that paid so much
    less than two mana a symbol (``data/two_way_hybrid.json``)."""
    path = resources.files("mtg_utils.data").joinpath("two_way_hybrid.json")
    return json.loads(path.read_text(encoding="utf-8"))["mana_off"]


@cache
def _given_file() -> Mapping[str, Any]:
    path = resources.files("mtg_utils.data").joinpath("ways_given.json")
    return json.loads(path.read_text(encoding="utf-8"))


def given() -> Mapping[str, Any]:
    """The payments that are no mana, by phase's cost type and what it asks for
    (``data/ways_given.json``; ``impact/ways-give/make_data.py`` writes it)."""
    return _given_file()["rows"]


def given_row(form: str, oracle_id: str) -> str:
    """The row of a payment of ``form`` on one card: the one that names the card among
    those it was counted on (how often a hand holds a Dragon is its set's), else the
    form's own."""
    named = (key for key, row in given().items() if oracle_id in row.get("cards", ()))
    return next(named, form)


def emerge_given() -> int:
    """The stated mana value of the creature an emerge cost gives up (G611 (e))."""
    return int(_given_file()["emerge"]["given_mana_value"])


def casualty_taken(oracle_id: str, row: str) -> float:
    """Of the casts of a casualty card that could be paid, the share that pay: the
    card's own count, else the pooled one of its ``row`` (the power it asks for)."""
    held = _given_file()["paid_when_it_can"]["casualty"]
    own = held["cards"].get(oracle_id)
    return held["pooled"][row] if own is None else own


def gift_promised(oracle_id: str, gift: str) -> float:
    """Of the casts of a card with gift, the share on which it is promised: the card's
    own count, else the pooled one of its ``gift`` (phase's type of it: STATED); every
    cast for a gift nobody counted (an extra turn)."""
    held = _given_file()["paid_when_it_can"]["gift"]
    own = held["cards"].get(oracle_id)
    return held["pooled"].get(gift, 1.0) if own is None else own


__all__ = ["emerge_given", "gift_promised", "given", "given_row", "table"]
