"""Guard 3, the hand-back: work is handed back proved, or as not done.

An agent that committed hands back a clean tree whose files pass, whose very commit went
through ``slice-kit pre-review``, and whose new card names and rule numbers it looked up
itself. A reviewer hands back its verdict as a file. ``NOT DONE:`` at the start of the
message lets an agent stop at its limit; its commit then counts as not done.
"""

from __future__ import annotations

import importlib
import os
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

from . import lookups
from .config import Refuse
from .launch import tree_of
from .state import Agent, State

GUARD = "hand-back"
NOT_DONE = "NOT DONE:"
KIND = "hand-back"

EXAMPLES = (
    ("refuse", "SubagentHandback", {"message": "It is built."}),
    ("pass", "SubagentHandback", {"message": "NOT DONE: the tests are left."}),
)

_TESTKIT = re.compile(
    r"\btest_(?:card|card_ir|signals|phase_records)\(\s*['\"]([^'\"]+)"
)
_STRING = re.compile(r"\"((?:[^\"\\\n]|\\.)*)\"|'((?:[^'\\\n]|\\.)*)'")
_DOCS = re.compile(r"^docs/|\.md$")
#: What is read for names and numbers: what an agent writes, not what a program wrote.
_READ = ("*.py", "*.md", "*.toml", "*.svelte", "*.ts")
_MANY = 400


def not_done(message: str) -> bool:
    return message.lstrip().startswith(NOT_DONE)


def git(tree: str, *args: str) -> str:
    run = subprocess.run(
        ["git", "-C", tree, *args], capture_output=True, text=True, check=False
    )
    return run.stdout if run.returncode == 0 else ""


class Work:
    """An agent's own commits in one tree."""

    __slots__ = ("base", "files", "head", "tree")

    def __init__(self, tree: str, since: float) -> None:
        self.tree = tree
        self.head = git(tree, "rev-parse", "HEAD").strip()
        self.base = ""
        self.files: list[str] = []
        args = ["log", "--format=%H", f"--since=@{int(since)}", "HEAD"]
        if git(tree, "rev-parse", "-q", "--verify", "refs/heads/main"):
            args += ["--not", "refs/heads/main"]
        own = git(tree, *args).split()
        if own:
            self.base = git(tree, "rev-parse", f"{own[-1]}^").strip()
            names = git(tree, "diff", "--name-only", f"{self.base}..HEAD")
            self.files = names.splitlines()

    @property
    def dirty(self) -> list[str]:
        return git(self.tree, "status", "--porcelain").splitlines()

    def added(self) -> dict[str, list[str]]:
        """The added lines of what people write, a list a file."""
        text = git(self.tree, "diff", "-U0", f"{self.base}..HEAD", "--", *_READ)
        got: dict[str, list[str]] = {}
        lines: list[str] = []
        for line in text.splitlines():
            if line.startswith("+++ "):
                lines = got.setdefault(line[6:], [])
            elif line.startswith("+"):
                lines.append(line[1:])
        return got

    def there_before(self, words: list[str]) -> set[str]:
        """Which of these the repo already held at the base."""
        held: set[str] = set()
        for at in range(0, len(words), _MANY):
            some = [a for w in words[at : at + _MANY] for a in ("-e", w)]
            out = git(self.tree, "grep", "-hoIF", *some, self.base, "--", ".")
            held.update(out.splitlines())
        return held


def own_work(agent: Agent, kind: str, state: State, settings: dict) -> list[Work]:
    """The trees that hold commits this agent made: the one its launch named, unless its
    kind only reads, and any checkout of the repo the hooks saw it commit in."""
    trees = {tree_of(t) for t in state.commit_trees(agent.id)}
    if agent.tree and settings["kinds"].get(kind, {}).get("writes", True):
        trees.add(agent.tree)
    main = tree_of(settings["main"])
    common = os.path.realpath(f"{main}/.git")
    got: list[Work] = []
    for tree in sorted(trees):
        if not tree or not Path(tree).is_dir():
            continue
        at = git(
            tree, "rev-parse", "--path-format=absolute", "--git-common-dir"
        ).strip()
        if not at or os.path.realpath(at) != common:
            continue
        work = Work(tree, agent.started)
        if work.files:
            got.append(work)
    return got


def _anew(work: Work, settings: dict) -> tuple[list[str], list[str]]:
    """The cards and the rule numbers this work names that the repo did not."""
    added = work.added()
    cards: set[str] = set()
    rules: set[str] = set()
    names = lookups.pool(settings["names"]) or []
    for path, lines in added.items():
        text = "\n".join(lines)
        cards.update(_TESTKIT.findall(text))
        rules |= lookups.cited(text)
        if path.endswith(".md"):
            cards.update(lookups.names_in(text, names))
            continue
        strings = [a or b for a, b in _STRING.findall(text)]
        single = {s for s in strings if s in set(names)} if names else set()
        cards |= {s for s in single if s.casefold() not in lookups.BASICS}
        cards.update(n for n in lookups.names_in("\n".join(strings), names) if " " in n)
    faces = {f for c in cards for f in lookups.faces(c)}
    before = work.there_before(sorted(faces | rules)) if faces | rules else set()
    new = sorted(c for c in cards if not before & set(lookups.faces(c)))
    return new, sorted(rules - before)


def _files(work: Work) -> str | None:
    """What the file checks say of the tree (``files.py``)."""
    try:
        files = importlib.import_module("mtg_utils._guards.files")
    except ModuleNotFoundError:
        return "the file checks (`_guards/files.py`) are missing from the main checkout"
    found = files.check_tree(Path(work.tree))
    if not found:
        return None
    first = found[0]
    more = f" (and {len(found) - 1} more: `dev-guards check`)" if found[1:] else ""
    return f"{first.path}: {first.why}{more}"


def _reviewed(work: Work, state: State) -> str | None:
    """Whether the pre-review ended clean on this very commit."""
    if all(_DOCS.search(f) for f in work.files):
        return None
    runs = [c for c in state.checks("pre-review", work.head) if c.clean]
    if runs and runs[0].code == 0:
        return None
    short = work.head[:9]
    if runs:
        return f"`slice-kit pre-review` ended {runs[0].code} on {short}: mend it"
    return f"run `slice-kit pre-review {work.tree} {work.base[:9]}` on {short}"


def _commits(
    work: Work, looked: tuple[set[str], set[str]], state: State, settings: dict
) -> Iterator[str]:
    """What one tree's commits still lack."""
    dirty = work.dirty
    if dirty:
        yield f"{work.tree} holds {len(dirty)} uncommitted change(s): {dirty[0][3:]}"
    bad = _files(work)
    if bad:
        yield bad
    why = _reviewed(work, state)
    if why:
        yield why
    cards, rules = _anew(work, settings)
    seen, numbers = looked
    cards = [c for c in cards if not {lookups.key(f) for f in lookups.faces(c)} & seen]
    rules = [n for n in rules if not lookups.rule_known(n, numbers)]
    if cards:
        shown = '" "'.join(cards[:12])
        rest = f" and {len(cards) - 12} more" if cards[12:] else ""
        yield f'cards named and never looked up: read_cards.py "{shown}"{rest}'
    if rules:
        shown = " ".join(f"--rule {n}" for n in rules[:12])
        yield f"rules cited and never looked up: rules-lookup {shown}"


def _verdict(agent: Agent) -> str | None:
    """What a reviewer's verdict file lacks."""
    if not agent.verdict:  # launched before the guards were on
        return None
    path = Path(agent.verdict)
    if not path.is_file():
        return f"write your verdict to {path} (docs/dev/guards.md shows its form)"
    if path.stat().st_mtime < agent.started:
        return f"{path} is an older reviewer's: write your own"
    try:
        importlib.import_module("mtg_utils._guards.verdicts").read(path)
    except ValueError as e:
        return f"{path}: {e}"
    return None


def guard(event: dict, state: State, settings: dict) -> Refuse | None:
    message = str(event["tool_input"].get("message") or "")
    if not_done(message):
        return None
    name = str(event.get("agent_id") or "")
    kind = str(event.get("agent_type") or "")
    agent = state.agent(name)
    wrong: list[str] = []
    if kind == "slice-reviewer":
        why = _verdict(agent)
        wrong += [why] if why else []
    looked = state.looked_up(str(event.get("session_id") or ""), name)
    for work in own_work(agent, kind, state, settings):
        wrong += _commits(work, looked, state, settings)
    if not wrong:
        return None
    return Refuse(
        "\n- ".join(["before you hand back:", *wrong])
        + f"\nAt your limit? Begin the message with `{NOT_DONE}` and say what is left."
    )


def note(event: dict, state: State, settings: dict) -> None:
    """Write the hand-back down: a commit handed back, done or not, and a verdict."""
    message = str(event["tool_input"].get("message") or "")
    name = str(event.get("agent_id") or "")
    kind = str(event.get("agent_type") or "")
    agent = state.agent(name)
    done = not not_done(message)
    for work in own_work(agent, kind, state, settings):
        state.record_check(
            KIND, work.head, work.base, 0 if done else 1, clean=not work.dirty
        )
    if kind == "slice-reviewer" and done and agent.verdict:
        path = Path(agent.verdict)
        read = importlib.import_module("mtg_utils._guards.verdicts").read(path)
        state.record_verdict(read.head, read.verdict, path, name, kind)
