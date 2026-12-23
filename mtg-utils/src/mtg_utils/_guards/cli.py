"""``dev-guards <command>``: each command is a module here with a ``main(argv)``."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence

COMMANDS = {
    "install": (
        "install",
        "put the hooks in place (the coordinator alone)",
    ),
    "status": ("install", "what is on, and whether it is what the repo says"),
    "selftest": (
        "selftest",
        "each guard fed a step it must refuse and one it must pass",
    ),
    "check": ("files", "the file checks on one tree (exit 3: findings)"),
    "verdict": ("methods", "a method checker's word on a method note"),
    "pass": ("passes", "let one refused step through once (a method checker)"),
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; with none, say what there is."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in COMMANDS:
        for name, (_, what) in COMMANDS.items():
            sys.stdout.write(f"dev-guards {name:9} {what}\n")
        return 0 if not args else 2
    module = importlib.import_module(f"mtg_utils._guards.{COMMANDS[args[0]][0]}")
    return module.main(args)
