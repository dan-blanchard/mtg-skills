"""The guards' limits and paths, and the two words a guard answers with.

``config.json`` in the guards' folder (``dev-guards install`` writes it) lies over what
``defaults`` works out from the checkout this file stands in, so a missing file switches
nothing off. A changed limit goes there, never into the code.
"""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from .shell import Command

FILE = "config.json"

#: What each kind of agent may be launched with. ``effort``: the words allowed ("" is
#: none given), or null for any; ``writes``: it changes files in its tree; ``order``: it
#: works from an order file.
KINDS: dict[str, dict[str, object]] = {
    "slice-builder": {"effort": ["", "medium"], "writes": True, "order": True},
    "slice-planner": {"effort": ["", "xhigh"], "writes": False, "order": True},
    "slice-reviewer": {"effort": ["", "xhigh"], "writes": False, "order": True},
    "parser-builder": {"effort": ["", "xhigh"], "writes": True, "order": True},
    "method-checker": {"effort": ["", "xhigh"], "writes": False, "order": False},
    "general-purpose": {"effort": ["xhigh"], "writes": True, "order": True},
    "Explore": {"effort": None, "writes": False, "order": False},
    "Plan": {"effort": None, "writes": False, "order": False},
    "web-fetch": {"effort": None, "writes": False, "order": False},
    "claude-code-guide": {"effort": None, "writes": False, "order": False},
    "statusline-setup": {"effort": None, "writes": False, "order": False},
}


#: Our own work folders.
OURS = ("~/mtg-skills-work", "~/mtg/tuner-work", "~/.cache/mtg-skills")


class Refuse:
    """The step does not run; ``why`` says what is missing and what mends it."""

    __slots__ = ("why",)

    def __init__(self, why: str) -> None:
        self.why = why


class Ask(Refuse):
    """The app asks the owner himself."""

    __slots__ = ()


def main_checkout() -> str:
    """The checkout this file stands in: the hooks run the main checkout's copy."""
    here = os.path.realpath(__file__)
    for _ in range(5):
        here = os.path.dirname(here)  # noqa: PTH120 (no pathlib before every command)
    return here


def defaults(main: str, folder: str) -> dict:
    """Every setting, worked out from the main checkout and the guards' folder."""
    home = os.path.expanduser("~")  # noqa: PTH111
    work = f"{home}/mtg/tuner-work/cause-graph"
    return {
        "main": main,
        "gate": f"{main}-review-b",
        "orders": f"{work}/drafts/orders",
        "digest": f"{work}/drafts/rulings-digest.md",
        "note": f"{work}/tools/box/note.py",
        "quota": f"{work}/tools/box/quota.py",
        "names": f"{folder}/names.txt",
        "disk": "/System/Volumes/Data",
        "least_free_gb": 8,
        "most_running": 8,
        "silent_minutes": 90,
        "usage_minutes": 10,
        "lookup_hours": 24,
        # What lies in a work folder is deleted freely, but for `keep`: what cannot be
        # made again. Those paths are the owner's own and stand in the file alone;
        # until it names them, all that lies in our own folders is kept.
        "clean": [*OURS, "/tmp", "$TMPDIR", "~/.claude/jobs/*/tmp"],
        "keep": [*OURS],
        "sessions": [],
        "after_merge": [],  # commands `slice-kit merge` runs last, each a list of words
        "kinds": KINDS,
    }


def load(folder: Path | str) -> dict:
    """The settings: ``config.json`` over the defaults. A broken file is an error that
    names it."""
    settings = defaults(main_checkout(), str(folder))
    path = f"{folder}/{FILE}"
    try:
        with open(path, encoding="utf-8") as f:  # noqa: PTH123
            settings.update(json.load(f))
    except FileNotFoundError:
        pass
    except (ValueError, TypeError) as e:
        why = f"{path} is no JSON of settings ({e}): mend it, or move it away (then the"
        raise ValueError(f"{why} defaults hold)") from None
    return settings


def parsed(event: dict) -> list[Command]:
    """The commands of this step's shell command, read once however many guards ask."""
    got = event.get("_commands")
    if got is None:
        from .shell import commands

        given = event.get("tool_input") or {}
        got = commands(str(given.get("command") or ""), event.get("cwd"))
        event["_commands"] = got
    return got
