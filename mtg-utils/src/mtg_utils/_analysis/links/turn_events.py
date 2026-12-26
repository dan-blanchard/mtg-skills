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
- HOW MANY TOGETHER: :func:`attackers`, your creatures an effect on all of them finds in
  an attack.

THE DECK is the average deck of the sets that print cards asking for the event, each set
weighed by those cards' play: a set's own mechanic is never averaged over sets without
it, and what a deck built for it does more is fit's.

THREE COUNTS OF ONE LINE'S QUESTION stand beside it (``data/sneak_and_off_turn.json``):
:func:`given_back`, the power of the attacker a sneak returns, :func:`off_turn`, whose
spells a card that punishes a spell on another's turn has hit, and
:func:`woken_attack`, the tokens a land's own attack leaves.

This module holds no number but 0 and 1.
"""

from __future__ import annotations

import functools
import json
from importlib.resources import files
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from mtg_utils._analysis.links.impact import Board

_FILE = "data/turn_events.json"
_LINES = "data/sneak_and_off_turn.json"


@functools.cache
def _data(name: str = _FILE) -> dict[str, Any]:
    path = files("mtg_utils").joinpath(name)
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


def curves(event: str) -> dict[str, dict[str, list[float]]] | None:
    """The curves of an event the file counts, on your turns (``own``) and on the
    opponent's after them (``after``): the ``mean`` number of times it happens and the
    ``share`` of turns with one or more; ``None`` for any other event."""
    if event not in known():
        return None
    held = {half: _turns(event, after=half == "after") for half in ("own", "after")}
    return {
        half: {"mean": rows["mean"], "share": rows["share"][0]}
        for half, rows in held.items()
        if rows
    }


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


def attackers(
    turn: int, board: Board | None = None, *, together: bool = False
) -> float:
    """How many creatures of yours attack on your turn ``turn``; ``together``: of the
    turns on which any does, at least that one (whom an effect on all of them finds in
    combat where its player picks the turn). A ``board`` with more creatures of yours
    than limited's has as many times the attackers (STATED)."""
    mean = per_turn("attackers", turn)
    any_does = at_least("attackers", 1, turn) if together else 1.0
    count = mean / any_does if any_does else 0.0
    if board is not None:
        from mtg_utils._analysis.links.impact import LIMITED

        count *= board.your_creatures / LIMITED.your_creatures
    return max(1.0, count) if together else count


def attacker_power(turn: int) -> float:
    """The mean power of one attacker of yours on your turn ``turn``."""
    count = per_turn("attackers", turn)
    return per_turn("attack_power", turn) / count if count else 0.0


def given_back() -> float:
    """The mean printed power of the unblocked attacker returned to its owner's hand for
    a sneak (CR 702.190a), counted: a small one, for its player picks it."""
    return _data(_LINES)["given_back"]["power"]


def off_turn(name: str) -> float | None:
    """Of the hits of card ``name``'s "whenever a player casts a spell, if it's not
    their turn", the share on its own controller; ``None`` for one nobody counted."""
    row = _data(_LINES)["off_turn"].get(name)
    return row["yours_share"] if row else None


def woken_attack() -> float:
    """The creature tokens that stand at the turn's end by the attack of a land its own
    ability makes a creature for that turn ("whenever this creature attacks, create"),
    a use of that ability, counted: uses answered and turns it stayed home are in it."""
    return _data(_LINES)["woken_attack"]["standing"]


def beside_a_creature(event: str, least: int, turn: int) -> float:
    """The share of your turns ``turn`` with a creature spell cast on which at least
    ``least`` of ``event`` came (that spell is one of the ``spells``): what a creature
    that asks for another sees. LOW for a card whose player waits for such a turn."""
    shares = _data()["events"][event]["cast"]["share"]
    return _on(shares[min(least, len(shares)) - 1], turn)


def most(event: str) -> int:
    """The largest number of ``event`` the file counts."""
    return len(_turns(event, after=False).get("share", ()))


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
