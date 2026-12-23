"""How often a thing happens in a turn, counted once for every family (ruling G723;
``data/turn_events.json``, written by ``impact/turn-events/make.py``).

An EVENT is one key of the file: ``attackers``, ``spells``, ``nonland_enters``,
``gave_permanent``, ``enters_artifact``, ``held_artifact`` (how many stand at the turn's
end), ``delirium`` (how many card types your graveyard holds), ``storied`` (you have an
enduring story), ... Two questions are asked of it, by your own turn (1 to the last the
file holds; later ones read the last):

- HOW OFTEN: :func:`per_turn`, the mean number of times on your turn, or on the
  opponent's turn that follows (``after``): what a trigger reads.
- HOW LIKELY: :func:`at_least`, the share of such turns with at least that many: what a
  condition on "this turn" reads. One looked at as its card is cast or enters, whose
  player waits for it, reads :func:`as_cast`: the share of the asking cards' own casts
  made on a turn with it.

THE DECK is the average deck of the sets that print cards asking for the event, each set
weighed by those cards' play: a set's own mechanic is never averaged over sets without
it, and what a deck built for it does more is fit's.

This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
import json
from importlib.resources import files
from typing import Any

_FILE = "data/turn_events.json"


@functools.cache
def _data() -> dict[str, Any]:
    path = files("mtg_utils").joinpath(_FILE)
    return json.loads(path.read_text(encoding="utf-8"))


def known() -> frozenset[str]:
    """Every event the file counts."""
    return frozenset(_data()["events"])


def _on(curve: list[float], turn: int) -> float:
    if turn < 1:
        return 0.0
    return curve[min(turn, len(curve)) - 1]


def _turns(event: str, *, after: bool) -> dict[str, Any]:
    """One event's curves on your turns, or on the opponent's; one that never happens
    there has none."""
    return _data()["events"][event].get("after" if after else "own", {})


def per_turn(event: str, turn: int, *, after: bool = False) -> float:
    """The mean number of times ``event`` happens on your turn ``turn``; ``after``: on
    the opponent's turn that follows it."""
    held = _turns(event, after=after)
    return _on(held["mean"], turn) if held else 0.0


def at_least(event: str, least: int, turn: int, *, after: bool = False) -> float:
    """The share of such turns with at least ``least`` of ``event``. More than the file
    counts reads its last column: HIGH, and rare."""
    if least < 1:
        return 1.0
    shares = _turns(event, after=after).get("share")
    return _on(shares[min(least, len(shares)) - 1], turn) if shares else 0.0


def as_cast(event: str, least: int, turn: int) -> float | None:
    """The share of the asking cards' own casts on your turn ``turn`` made on a turn
    with at least ``least`` of ``event``; ``None`` where no card asks as it is cast."""
    held = _data()["as_cast"].get(event)
    if held is None:
        return None
    if least < 1:
        return 1.0
    shares = held["share"]
    return _on(shares[min(least, len(shares)) - 1], turn)
