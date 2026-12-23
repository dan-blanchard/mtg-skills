"""``dev-guards pass <number> "<why>"``: let one wrongly refused step through once.

A method checker's word alone. Its agent type is not something a program can see, so
the hook writes down who is about to run this (and refuses anyone else); without that
note nothing is passed. The refusals of the merge and of dangerous commands are not
passed by anyone here: they wait for the owner.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence

from .hook import PASSABLE
from .state import State

CHECKER = "method-checker"
SHORTEST = 20


def refused(n: str, why: str, state: State, seen: tuple[str, str] | None) -> str | None:
    """Why this pass is not given, or ``None``. ``seen``: who the hook saw begin it."""
    if seen is None or seen[1] != CHECKER:
        return "only a method-checker agent passes a step, and the hook must see it"
    if not n.isdigit():
        return f"`{n}` is no refusal's number"
    found = state.refusal(int(n))
    if found is None:
        return f"there is no refusal {n}"
    if found.guard not in PASSABLE:
        return f"a refusal of the {found.guard} guard waits for the owner"
    if len(why.strip()) < SHORTEST:
        return "say why the guard is wrong here: the owner reads it"
    return None


def main(argv: Sequence[str]) -> int:
    """Exit 0: the step goes through once. 2: it does not."""
    if len(argv) != 3:
        sys.stderr.write('dev-guards pass <number> "<why the guard is wrong here>"\n')
        return 2
    _, n, why = argv
    with State() as state:
        seen = state.witnessed("pass")
        bad = refused(n, why, state, seen)
        if bad:
            sys.stderr.write(f"REFUSED: {bad}\n")
            return 2
        if not state.record_pass(int(n), seen[0] if seen else "", why):
            sys.stderr.write(f"REFUSED: no. {n} was passed before, and only once\n")
            return 2
        found = state.refusal(int(n))
    step = found.step[:120] if found else ""
    sys.stdout.write(f"no. {n} goes through once, exactly as it was: {step}\n")
    return 0
