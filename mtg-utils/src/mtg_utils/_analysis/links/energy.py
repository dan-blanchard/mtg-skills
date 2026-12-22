"""How often a use that asks ENERGY is paid out of the energy its own card gave
(CR 107.14: "To pay {E}, a player removes one energy counter from themselves").

One pinned file, ``data/energy_uses.json``: own-paid uses of an ability per copy
out, by how many of its controller's own turns the copy has been out (MH3, counted;
its ``meta`` says the unit, who is counted and what is left out). A card the count
holds reads its own curve, keyed by its oracle id; a trigger of a card nobody
counted reads the curve of its event and of how many uses its own energy pays
(quick pass). Energy other cards give is in no curve (decision 77).

:func:`counted` and :func:`by_event` name a curve (``Refill.counted``,
``BoostLink.energy``); :func:`uses_on` reads it. ``impact.use_turns`` is the one
place that turns a curve into a family's uses by turn, for every family;
the one-turn and the growth boosts call :func:`uses_on` on their own rounds.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Mapping
from importlib.resources import files
from typing import Any

#: The part's input: how often a use that asks energy is paid.
PAID = "how often its own energy pays a use, by turn out (the energy count)"
#: A cost nothing on the card pays (``Refill.never``): no use of its own.
NOT_GIVEN = "asks energy its own text is not read to give enough of"
#: A cost one happening of an event no read rates pays: one use, the quick pass's
#: (LOW: the event may happen again).
ONE_EVENT = "one event no read rates pays one use of energy"
#: A cost the card's own entering pays only with other creatures of yours out: one
#: use, on the arrivals where they are (G557; quick pass).
OTHERS_OUT = "energy your other creatures give as it enters pays one use"
#: The word before a curve that is an event's, not one card's.
_EVENT = "event"


@functools.cache
def energy_uses() -> Mapping[str, Any]:
    """The pinned curves (``data/energy_uses.json``)."""
    path = files("mtg_utils").joinpath("data/energy_uses.json")
    return json.loads(path.read_text(encoding="utf-8"))


def counted(oracle_id: str | None, asked: int) -> str:
    """The curve of a card the count holds, for its ability that asks ``asked``
    energy a use; ``""`` where nobody counted it."""
    row = energy_uses()["cards"].get(oracle_id or "")
    held = row is not None and str(asked) in row["by_asked"]
    return f"{oracle_id}|{asked}" if held else ""


def by_event(event: str, paid: int) -> str:
    """The curve of a trigger nobody counted, by its event and the uses its card's own
    energy pays for; past the most uses a counted card pays for, that card's (reads
    low). ``""`` for no use paid or an event with no curve."""
    rows = energy_uses()["events"].get(event, {})
    held = [int(n) for n in rows if int(n) <= paid]
    return f"{_EVENT}:{event}|{max(held)}" if held else ""


def is_event(curve: str) -> bool:
    """Whether a curve is an event's, read for a card nobody counted (quick pass)."""
    return curve.startswith(f"{_EVENT}:")


@functools.cache
def _curve(curve: str) -> tuple[float, ...]:
    """The uses by own turn out: a counted card's lifted by the share of its uses
    that fall on opponents' turns (stated: they fall over its stay as its own turns'
    do), which the file keeps out of the cells."""
    name, _, key = curve.rpartition("|")
    data = energy_uses()
    if is_event(curve):
        return tuple(data["events"][name.partition(":")[2]][key]["u"])
    row = data["cards"][name]
    whole = 1 - row["opponents"]
    return tuple(u / whole for u in row["by_asked"][key]["u"])


def lifted(curve: str) -> bool:
    """Whether a counted curve's uses are lifted by a share on opponents' turns,
    which the lift only states."""
    name = curve.rpartition("|")[0]
    return not is_event(curve) and energy_uses()["cards"][name]["opponents"] > 0


def uses_on(curve: str, later: int) -> float:
    """Own-paid uses on the turn ``later`` own turns after a copy arrived (0 the turn
    it arrives); past the last cell, the last cell."""
    cells = _curve(curve)
    return cells[min(later, len(cells) - 1)]
