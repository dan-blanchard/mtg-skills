"""Guard 1, the launch: an agent starts with what it needs, or it does not start.

A launch names its slice, its tree and its order; its kind and effort are the ones the
owner set; and there is room: no more than eight agents at once, his weekly usage under
his line, the disk not nearly full, nobody else in the tree.
"""

from __future__ import annotations

import os
import re
import sys

from .config import Refuse
from .state import Agent, State

GUARD = "launch"

SLICE = re.compile(r"SLICE: ([\w.-]*\w)(?=\s|$)")
TREE = re.compile(r"(?:^|\s)TREE: (\S+)")
VERDICT = re.compile(r"(?:^|\s)VERDICT: (\S+)")
_MD = re.compile(r"[~/][^\s`'\"()<>]*?\.md\b")
_ORDERS_TREE = re.compile(r"\bTREE(?:, READ ONLY)?: (/[^\s,;`)]*[^\s,;`).])")
#: The header stands in the first lines; further down the words are the order's own.
HEADER = 1000
#: How far into a transcript its prompt is looked for.
FIRST_LINES = 20
LEAVE = ("main", "team-lead", "parent")

_LAUNCH = "SLICE: {name} TREE: none VERDICT: {temp}/v.json\nOrder: {order}"
EXAMPLES = (
    (
        "refuse",
        "Agent",
        {"subagent_type": "slice-reviewer", "prompt": "Review the last slice."},
    ),
    ("pass", "Agent", {"subagent_type": "slice-reviewer", "prompt": _LAUNCH}),
    # the self-test's `a0` has stopped, and `a1` works in its tree
    ("refuse", "SendMessage", {"to": "a0", "message": "Go on."}),
    ("pass", "SendMessage", {"to": "a1", "message": "Go on."}),
)


def header(prompt: str) -> tuple[str, str, str]:
    """The slice, the tree and the verdict's path of a launch, each "" where absent."""
    top = prompt[:HEADER]
    name = SLICE.match(top)
    found = [name] + [p.search(top) for p in (TREE, VERDICT)]
    slice_, tree, verdict = [m.group(1) if m else "" for m in found]
    return slice_, tree.rstrip(".,;"), _full(verdict.rstrip(".,;"))


def _full(path: str) -> str:
    if not path:
        return ""
    return os.path.realpath(os.path.expanduser(path))  # noqa: PTH111


def tree_of(path: str) -> str:
    """The checkout a path lies in (itself, where it lies in none); "" for ``none``."""
    if path in ("", "none"):
        return ""
    full = _full(path)
    at = full
    while at != "/":
        if os.path.exists(f"{at}/.git"):  # noqa: PTH110
            return at
        at = os.path.dirname(at)  # noqa: PTH120
    return full


def _order(prompt: str, folder: str) -> str:
    """The start of the order file the prompt names; "" where there is none."""
    home = _full(folder)
    for path in _MD.findall(prompt):
        full = _full(path)
        if full.startswith(home + "/") and os.path.isfile(full):  # noqa: PTH113
            with open(full, encoding="utf-8", errors="replace") as f:  # noqa: PTH123
                return f.read(HEADER * 4)
    return ""


def _other_tree(order: str, tree: str) -> str | None:
    """The tree an order names, where the launch names another or none."""
    named = _ORDERS_TREE.search(order)
    if not named or tree_of(named.group(1)) == tree_of(tree):
        return None
    return f"its order says TREE: {named.group(1)}, the launch TREE: {tree}"


def _header_faults(event: dict, state: State, settings: dict) -> list[str]:
    given = event["tool_input"]
    prompt = str(given.get("prompt") or "")
    kind = str(given.get("subagent_type") or "general-purpose")
    rule = settings["kinds"].get(kind)
    if rule is None:
        known = ", ".join(settings["kinds"])
        return [f"no agent of kind `{kind}` works on this repo; the kinds: {known}"]
    wrong: list[str] = []
    name, tree, verdict = header(prompt)
    if not name:
        wrong.append("the prompt must begin `SLICE: <name> `")
    elif state.name_used(name):
        wrong.append(f"the name `{name}` was used before: take a new one")
    if not tree:
        wrong.append("after the name, `TREE: <path of its checkout>` (or `TREE: none`)")
    elif tree != "none" and not os.path.isdir(_full(tree)):  # noqa: PTH112
        wrong.append(f"TREE: {tree} is no folder")
    if kind == "slice-reviewer" and not verdict:
        wrong.append("`VERDICT: <path of the verdict.json it writes>`")
    if rule["order"]:
        order = _order(prompt, settings["orders"])
        if not order.strip():
            wrong.append(
                "the full path of its order, a file that exists in"
                f" {settings['orders']}/"
            )
        elif tree and _other_tree(order, tree):
            wrong.append(str(_other_tree(order, tree)))
        if given.get("isolation"):
            wrong.append("no `isolation`: it works in the tree the launch names")
    if given.get("model"):
        wrong.append("no `model` argument: the kind's own file sets the model")
    effort = str(given.get("effort") or "")
    if rule["effort"] is not None and effort not in rule["effort"]:
        right = " or ".join(e or "none" for e in rule["effort"])
        wrong.append(f"effort for a {kind} is {right}, not `{effort or 'none'}`")
    return wrong


def _place(
    top: str, kind: str, me: str, running: list[Agent], settings: dict
) -> str | None:
    """What is wrong with an agent of this kind at work in the tree ``top``."""
    if not top:
        return None
    if top == tree_of(settings["gate"]):
        return f"{top} is the merge gate's own folder: no agent works there"
    kinds = settings["kinds"]
    writes = kinds.get(kind, {}).get("writes", True)
    if writes and top == tree_of(settings["main"]):
        return f"{top} is the main checkout: give a builder a worktree of its own"
    for other in running:
        if other.tree != top or (other.id and other.id == me):
            continue
        if writes or kinds.get(other.kind, {}).get("writes", True):
            return f"`{other.name or other.id}` ({other.kind}) is at work in {top}"
    return None


def _room(running: list[Agent], state: State, settings: dict) -> str | None:
    """Whether one more agent may run now."""
    most = settings["most_running"]
    if len(running) >= most:
        names = ", ".join(a.name or a.id or a.kind for a in running)
        return f"{len(running)} agents run ({names}); {most} is the most: wait for one"
    disk = os.statvfs(settings["disk"])
    free = disk.f_bavail * disk.f_frsize / 2**30
    if free < settings["least_free_gb"]:
        return (
            f"{free:.1f} GB of disk is free, under {settings['least_free_gb']}: free"
            " some first (tools/box/disk_report.py says where it went)"
        )
    return _usage(state, settings)


def _usage(state: State, settings: dict) -> str | None:
    """The owner's weekly line, read by his own program and kept for ten minutes."""
    said = state.kept("usage", settings["usage_minutes"])
    if said is None:
        import subprocess

        run = subprocess.run(
            [sys.executable, "-I", settings["quota"]],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if run.returncode not in (0, 3, 4):
            return f"the usage could not be read: `python3 -I {settings['quota']}`"
        last = (run.stdout.strip().splitlines() or [""])[0]
        said = f"{run.returncode} {last}"
        state.keep("usage", said)
    code, _, text = said.partition(" ")
    if code == "3":
        return f"the owner's weekly usage is at his line ({text}): launch nothing"
    return None


def guard(event: dict, state: State, settings: dict) -> Refuse | None:
    """``Agent``: the whole check. A message to a stopped agent, a workflow: room."""
    running = state.running(settings["silent_minutes"])
    if event["tool_name"] == "Workflow":
        why = _room(running, state, settings)
        return (
            Refuse(f"a workflow starts agents of its own, and {why}") if why else None
        )
    if event["tool_name"] == "SendMessage":
        given = event["tool_input"]
        to = str(given.get("to") or given.get("recipient") or "")
        if not to or to in LEAVE or any(to in (a.id, a.name) for a in running):
            return None
        old = state.agent(to)
        why = _place(old.tree, old.kind, old.id, running, settings) or _room(
            running, state, settings
        )
        return Refuse(f"a message starts `{to}` again, and {why}") if why else None
    wrong = _header_faults(event, state, settings)
    if wrong:
        return Refuse("this launch lacks: " + "; ".join(wrong))
    given = event["tool_input"]
    top = tree_of(header(str(given.get("prompt") or ""))[1])
    kind = str(given.get("subagent_type") or "general-purpose")
    why = _place(top, kind, str(event.get("agent_id") or ""), running, settings)
    why = why or _room(running, state, settings)
    return Refuse(why) if why else None


def from_transcript(path: str) -> tuple[str, str, str, float]:
    """The header and the start of an agent the hooks never saw launched: its prompt is
    the first record of type ``user`` in its transcript, whatever stands before it (an
    ``attachment``, since Claude Code 2.1.357). "" and 0.0 where there is none."""
    import json
    from datetime import datetime
    from itertools import islice

    content, began = "", 0.0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:  # noqa: PTH123
            for line in islice(f, FIRST_LINES):
                if '"user"' not in line:
                    continue
                try:
                    one = json.loads(line)
                    if one["type"] != "user" or one.get("isMeta"):
                        continue
                    said = one["message"]["content"]
                    if not isinstance(said, str):
                        said = " ".join(b.get("text", "") for b in said)
                    began = datetime.fromisoformat(one["timestamp"]).timestamp()
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                content = said
                break
    except OSError:
        pass
    name, tree, verdict = header(content)
    return name, tree_of(tree), verdict, began


def note(event: dict, state: State) -> None:
    """Write a launch down as it goes through: it counts from now on."""
    given = event["tool_input"]
    name, tree, verdict = header(str(given.get("prompt") or ""))
    state.record_launch(
        str(event.get("tool_use_id") or ""),
        str(event.get("session_id") or ""),
        str(given.get("subagent_type") or "general-purpose"),
        name,
        tree_of(tree),
        verdict,
    )
