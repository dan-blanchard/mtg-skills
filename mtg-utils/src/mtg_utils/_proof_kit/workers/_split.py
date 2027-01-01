"""A worker's cards shared out over processes (``--jobs=N``): the parent loads the pool
and forks, so the cards are shared; each child makes the rows of one block of cards at a
time, and the parent alone writes them, in the cards' order (``map`` keeps it). A card's
own error is the row's to hold (the worker's ``make``); anything else raised in a child,
or a child that dies, ends the worker with a non-zero exit. The executor, not
``multiprocessing.Pool``: a ``Pool`` replaces a dead child and waits for its block for
ever. The children inherit the parent's environment (the private cache, the closed
network) and its process group, so the kit's interrupt ends them with it.
"""

from __future__ import annotations

import gc
import multiprocessing
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor

import _kit_guard  # the kit's own guard, beside this script (never the target's)

BLOCK = 64  # cards a child takes at a time
_work: list = []  # (cards, make): set before the fork, so no card is sent to a child


def jobs_of(args: Sequence[str]) -> int:
    """The ``--jobs=N`` of a worker's arguments (1 without one)."""
    return next((int(a[7:]) for a in args if a.startswith("--jobs=")), 1)


def _block(start: int) -> list:
    cards, make = _work
    try:
        return [make(c) for c in cards[start : start + BLOCK]]
    except BaseException as exc:  # a child's SystemExit(0) must not end the parent well
        raise RuntimeError(
            f"a child process failed in the cards from {start}: {exc!r}"
        ) from exc


def rows(cards: Sequence, make: Callable, jobs: int) -> Iterator:
    """``make(card)`` for every card, in the cards' order, over ``jobs`` processes (1:
    in this one)."""
    if jobs <= 1:
        yield from map(make, cards)
        return
    _work[:] = (cards, make)
    gc.freeze()  # the loaded pool stays shared: no child's collector writes to it
    with ProcessPoolExecutor(
        jobs,
        mp_context=multiprocessing.get_context("fork"),
        initializer=_kit_guard.check,  # first in every process' life
    ) as pool:
        for block in pool.map(_block, range(0, len(cards), BLOCK)):
            yield from block
