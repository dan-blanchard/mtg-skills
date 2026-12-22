"""The counted inputs of a card's ways to cast it (``data/ways_to_cast.json``;
ADR-0070's amendment "the counted inputs of the ways to cast").

This module only opens the file. NOTHING reads it yet: no number, no registry row,
no readout (``tests/mtg-utils/test_links_ways_inputs.py`` guards that), so no figure
moves with it. Each table's unit and population are the file's own
``meta.tables``; the counts are limited's, and COUNTS ONLY.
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


__all__ = ["table"]
