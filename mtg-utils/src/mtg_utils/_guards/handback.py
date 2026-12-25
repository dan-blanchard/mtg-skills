"""Guard 3, the hand-back: work is handed back proved, or as not done.

An agent that committed hands back a clean tree whose files pass, whose very commit went
through ``slice-kit pre-review``, and whose new card names and rule numbers it looked up
itself. A reviewer hands back its verdict as a file. One nobody can place first says
whose work it is (``_unknown``). ``NOT DONE:`` at the start of the message lets an agent
stop at its limit; its commit then counts as not done.
"""

from __future__ import annotations

import importlib
import os
import re
import shlex
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

from . import lookups
from .config import Refuse
from .launch import header, tree_of
from .state import Agent, State

if TYPE_CHECKING:
    from .verdicts import Verdict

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
#: The card snapshot is 57 MB; the largest file of code is 1 MB.
_LARGE = 4_000_000


def not_done(message: str) -> bool:
    return message.lstrip().startswith(NOT_DONE)


def git(tree: str, *args: str) -> str:
    run = subprocess.run(
        ["git", "-C", tree, *args], capture_output=True, text=True, check=False
    )
    return run.stdout if run.returncode == 0 else ""


def _stands_in(text: bytes, word: bytes) -> bool:
    """As a whole word. (``find``, not a pattern: the text is 40 MB.)"""
    at = text.find(word)
    while at >= 0:
        end = at + len(word)
        if not (text[at - 1 : at].isalnum() or text[end : end + 1].isalnum()):
            return True
        at = text.find(word, end)
    return False


class Work:
    """An agent's own commits in one tree."""

    __slots__ = ("base", "files", "head", "tree", "wrote")

    def __init__(self, tree: str, since: float) -> None:
        self.tree = tree
        self.head = git(tree, "rev-parse", "HEAD").strip()
        self.base = ""
        self.files: list[str] = []
        args = ["log", "--format=%H %at %P", f"--since=@{int(since)}", "HEAD"]
        if git(tree, "rev-parse", "-q", "--verify", "refs/heads/main"):
            args += ["--not", "refs/heads/main"]
        own = [line.split() for line in git(tree, *args).splitlines()]
        #: What it wrote itself, not what it brought over from another's branch.
        self.wrote = [c[0] for c in own if int(c[1]) >= int(since) and len(c) < 4]
        if own:
            self.base = git(tree, "rev-parse", f"{own[-1][0]}^").strip()
            names = git(tree, "diff", "--name-only", f"{self.base}..HEAD")
            self.files = names.splitlines()

    @property
    def dirty(self) -> list[str]:
        return git(self.tree, "status", "--porcelain").splitlines()

    def added(self) -> dict[str, list[str]]:
        """The added lines of what people write, a list a file."""
        if not self.wrote:
            return {}
        text = git(self.tree, "show", "-U0", "--format=", *self.wrote, "--", *_READ)
        got: dict[str, list[str]] = {}
        lines: list[str] = []
        for line in text.splitlines():
            if line.startswith("+++ "):
                lines = got.setdefault(line[6:], [])
            elif line.startswith("+"):
                lines.append(line[1:])
        return got

    def there_before(self, words: list[str]) -> set[str]:
        """Which of these the repo already held at the base, as whole words.

        The test snapshot is left out: a card stands there because a test names it.
        """
        text = self._at_the_base()
        return {word for word in words if _stands_in(text, word.encode())}

    def _at_the_base(self) -> bytes:
        """The text of every file of the base but the few that are very large."""
        listed = git(self.tree, "ls-tree", "-r", "-l", "--full-tree", self.base)
        blobs = []
        for line in listed.splitlines():
            _, kind, sha, size = line.split("\t")[0].split()
            if kind == "blob" and int(size) < _LARGE:
                blobs.append(sha)
        asked = "\n".join(blobs).encode()
        return subprocess.run(
            ["git", "-C", self.tree, "cat-file", "--batch"],
            input=asked,
            capture_output=True,
            check=False,
        ).stdout


def _left_lying(agent: Agent, kind: str, settings: dict) -> str | None:
    """What a writer changed in its own tree and committed nowhere."""
    if not agent.tree or not settings["kinds"].get(kind, {}).get("writes", True):
        return None
    for line in git(agent.tree, "status", "--porcelain", "-uall").splitlines():
        path = Path(agent.tree, line[3:].split(" -> ")[-1].strip('"'))
        if not path.exists() or path.stat().st_mtime >= agent.started:
            return f"{agent.tree} holds uncommitted changes: {line[3:]}"
    return None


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
    pool = set(names)
    for path, lines in added.items():
        text = "\n".join(lines)
        cards.update(_TESTKIT.findall(text))
        rules |= lookups.cited(text)
        if path.endswith(".md"):
            cards.update(lookups.names_in(text, names))
            continue
        strings = [a or b for a, b in _STRING.findall(text)]
        whole = pool & set(strings)
        cards |= {s for s in whole if s.casefold() not in lookups.BASICS}
        cards.update(n for n in lookups.names_in("\n".join(strings), names) if " " in n)
    faces = {f for c in cards for f in lookups.faces(c)}
    before = work.there_before(sorted(faces | rules)) if faces | rules else set()
    new = sorted(c for c in cards if not before & set(lookups.faces(c)))
    return new, sorted(rules - before)


def _kit(settings: dict) -> str:
    """How main's own kit is run: a branch's may be older than what is asked."""
    return f"cd {settings['main']}/mtg-utils && uv run --offline"


def _files(work: Work, settings: dict) -> str | None:
    """What the file checks say of the tree (``files.py``)."""
    try:
        files = importlib.import_module("mtg_utils._guards.files")
    except ModuleNotFoundError:
        return "the file checks (`_guards/files.py`) are missing from the main checkout"
    found = files.check_tree(Path(work.tree))
    if not found:
        return None
    first = found[0]
    every = f"{_kit(settings)} dev-guards check --tree {work.tree}"
    more = f" (and {len(found) - 1} more: `{every}`)" if found[1:] else ""
    return f"{first.path}: {first.why}{more}"


def _pre_review(work: Work, slice_: str, settings: dict) -> str:
    """The command that writes a pre-review down, as it can be pasted: the kit's folder
    and the pool from ``config.json``, else from the variables the kit reads."""
    home = os.path.expanduser("~")  # noqa: PTH111
    orders = Path(settings["orders"])
    root = (
        settings.get("kit_root")
        or os.environ.get("MTG_SKILLS_SLICE_KIT_DIR")
        or f"{home}/mtg-skills-work/slice-kit"
    )
    pool = (
        settings.get("pool")
        or os.environ.get("MTG_SKILLS_PLAYED_POOL")
        or f"{orders.parent.parent}/coverage/out/pool.parquet"
    )
    name = slice_ or Path(work.tree).name
    outputs = orders.parent.parent / "impact" / name
    declared = outputs / "slice.toml"
    base = work.base[:9]
    kit = f"{_kit(settings)} slice-kit"
    words = [work.tree, base, "--root", root, "--slice", str(declared), "--pool", pool]
    command = f"`{kit} pre-review {shlex.join(words)}`"
    if declared.is_file():
        return command
    init = shlex.join([name, "--base", base, "--outputs", str(outputs)])
    return f"{command}\n  no slice.toml? `slice-kit init` first: `{kit} init {init}`"


def _reviewed(work: Work, slice_: str, state: State, settings: dict) -> str | None:
    """Whether the pre-review ended clean on this very commit."""
    if all(_DOCS.search(f) for f in work.files):
        return None
    runs = [c for c in state.checks("pre-review", work.head) if c.clean]
    if runs and runs[0].code == 0:
        return None
    short = work.head[:9]
    if runs:
        return f"`slice-kit pre-review` ended {runs[0].code} on {short}: mend it"
    return (
        f"no pre-review of {short} is written down. Main's kit writes it (a branch's"
        f" may be too old): {_pre_review(work, slice_, settings)}"
    )


def _commits(
    work: Work,
    slice_: str,
    looked: tuple[set[str], set[str]],
    state: State,
    settings: dict,
) -> Iterator[str]:
    """What one tree's commits still lack."""
    dirty = work.dirty
    if dirty:
        yield f"{work.tree} holds {len(dirty)} uncommitted change(s): {dirty[0][3:]}"
    bad = _files(work, settings)
    if bad:
        yield bad
    why = _reviewed(work, slice_, state, settings)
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


def _read_verdict(agent: Agent) -> Verdict:
    """An agent's verdict file. One launched with ``TREE: none`` has no commit."""
    verdicts = importlib.import_module("mtg_utils._guards.verdicts")
    path = Path(agent.verdict)
    return verdicts.read(path) if agent.tree else verdicts.read(path, no_commit=True)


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
        _read_verdict(agent)
    except ValueError as e:
        return f"{path}: {e}"
    return None


def _unknown(agent: Agent, name: str, message: str, state: State) -> str | None:
    """An agent whose launch no hook saw and whose transcript shows no prompt: nobody
    can say which tree or verdict is its own, so it does, and that is checked."""
    slice_, tree, verdict = header(message)
    if slice_ and tree:
        state.adopt(name, slice_, tree_of(tree), verdict, agent.started)
        return None
    return (
        "the guards do not know whose work this is: they saw no launch of"
        f" `{name}`, and its transcript shows no prompt. Begin the message with the"
        " first line of your launch, `SLICE: <name> TREE: <its checkout, or none>`"
        " (a reviewer's adds `VERDICT: <path>`), and hand back again"
    )


def guard(event: dict, state: State, settings: dict) -> Refuse | None:
    message = str(event["tool_input"].get("message") or "")
    if not_done(message):
        return None
    name = str(event.get("agent_id") or "")
    kind = str(event.get("agent_type") or "")
    agent = state.agent(name)
    if not agent.name and settings["kinds"].get(kind, {}).get("order"):
        why = _unknown(agent, name, message, state)
        if why:
            return Refuse(why)
        agent = state.agent(name)
    wrong: list[str] = []
    if kind == "slice-reviewer":
        why = _verdict(agent)
        wrong += [why] if why else []
    looked = state.looked_up(str(event.get("session_id") or ""), name)
    works = own_work(agent, kind, state, settings)
    if agent.tree not in [w.tree for w in works]:
        why = _left_lying(agent, kind, settings)
        wrong += [why] if why else []
    for work in works:
        wrong += _commits(work, agent.name, looked, state, settings)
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
        read = _read_verdict(agent)
        state.record_verdict(read.head, read.verdict, Path(agent.verdict), name, kind)
