"""``dev-guards selftest``: each guard is fed a step it must refuse and one it must not.

Through ``hook.py`` as Claude Code runs it, with a memory of its own in a temporary
folder: a guard that stopped refusing is found before a session or a merge relies on it.
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from .config import FILE
from .hook import EVENTS, GUARDS, TESTING, develops
from .install import handler
from .state import FOLDER_VAR, State

MODULES = ("launch", "handback", "rulings", "commands")
HOOK = Path(__file__).resolve().parent / "hook.py"
HELD, OTHER = "selftest-development", "selftest-other"
#: A step to refuse for the tools no guard's example calls. The hook takes ``Monitor``
#: for ``Bash``, so it is in no list of the guards.
ALSO = (
    ("Workflow", {}),  # fed while no room is left
    ("NotebookEdit", {"notebook_path": "{main}/mtg-utils/a.py"}),
    ("Monitor", {"command": "git stash"}),
)


class World:
    """A small checkout, an order and a guards' folder of their own, and the hook run on
    them as Claude Code runs it. The self-test's world, and the tests'."""

    def __init__(self, temp: Path, **settings: object) -> None:
        self.temp = temp.resolve()
        self.main, self.tree = self.temp / "main", self.temp / "tree"
        self.home, self.orders = self.temp / "guards", self.temp / "orders"
        self.uses = 0
        self.hook = HOOK
        for folder in (self.main / ".claude", self.main / "mtg-utils"):
            folder.mkdir(parents=True)
        self.home.mkdir()
        self.orders.mkdir()
        self.order = self.orders / "o.md"
        self.order.write_text("Build it.\n")
        self.quota = self.temp / "quota.py"
        self.quota.write_text("print('weekly all-models: 1%')\n")
        (self.main / "mtg-utils" / "a.py").write_text("A = 1\n")
        self.git(self.temp, "init", "-q", "-b", "main", "main")
        self.commit(self.main, "one")
        self.git(self.main, "worktree", "add", "-q", "-b", "own", str(self.tree))
        self.settings: dict[str, object] = {
            "main": str(self.main),
            "gate": str(self.temp / "gate"),
            "orders": str(self.orders),
            "digest": str(self.temp / "rulings-digest.md"),
            "note": str(self.temp / "note.py"),
            "quota": str(self.quota),
            "names": str(self.temp / "names.txt"),
            "disk": str(self.temp),
            "least_free_gb": 0,
            "sessions": [HELD],
            **settings,
        }
        self.set()

    def set(self, **settings: object) -> None:
        """Change what ``config.json`` says."""
        self.settings.update(settings)
        (self.home / FILE).write_text(json.dumps(self.settings))

    @staticmethod
    def git(where: Path, *args: str) -> str:
        own = "user.name=t user.email=t@t commit.gpgsign=false core.hooksPath=/dev/null"
        sets = [a for one in own.split() for a in ("-c", one)]
        return subprocess.run(
            ["git", "-C", str(where), *sets, *args],
            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self, where: Path, message: str) -> str:
        """Commit all that lies in a checkout; the new head."""
        self.git(where, "add", "-A")
        self.git(where, "commit", "-qm", message)
        return self.git(where, "rev-parse", "HEAD")

    def transcript(
        self, agent: str, prompt: str, *, session: str = HELD, old: bool = False
    ) -> Path:
        """An agent's transcript as Claude Code begins one: something attached, then the
        prompt (``old``: before 2.1.357 the prompt came first)."""
        when = {"timestamp": "2026-12-23T10:00:00Z", "agentId": agent}
        said = {"role": "user", "content": prompt}
        lines = [
            {"type": "attachment", "attachment": {"type": "user"}, **when},
            {"type": "user", "message": said, **when},
            {"type": "user", "isMeta": True, "message": said, **when},
        ]
        folder = self.temp / "transcripts" / session / "subagents"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"agent-{agent}.jsonl"
        path.write_text("".join(json.dumps(one) + "\n" for one in lines[old:]))
        return path

    def say(
        self,
        tool: str,
        given: dict,
        *,
        agent: str = "",
        kind: str = "slice-builder",
        session: str = HELD,
        event: str = "PreToolUse",
        **more: object,
    ) -> tuple[str, str]:
        """What the hook answers to one event: ``refuse``, ``ask``, ``pass`` or
        ``crash``, and its words."""
        self.uses += 1
        told = {
            "hook_event_name": event,
            "tool_name": tool,
            "tool_input": given,
            "tool_use_id": f"use-{self.uses}",
            "session_id": session,
            "transcript_path": str(self.temp / "transcripts" / f"{session}.jsonl"),
            "cwd": str(self.tree),
            **({"agent_id": agent, "agent_type": kind} if agent else {}),
            **more,
        }
        run = handler(sys.executable, self.hook)  # as the settings run it
        ran = subprocess.run(
            [run["command"], *run["args"]],
            input=json.dumps(told),
            capture_output=True,
            text=True,
            env={**os.environ, FOLDER_VAR: str(self.home), TESTING: "1"},
            timeout=20,
            check=False,
        )
        if ran.returncode == 0:
            return ("ask" if '"ask"' in ran.stdout else "pass"), ran.stdout
        return ("refuse" if ran.returncode == 2 else "crash"), ran.stderr

    def fill(self, given: dict[str, str]) -> dict[str, str]:
        """An example's own words for what stands in this world."""
        words = {
            "{main}": str(self.main),
            "{temp}": str(self.temp),
            "{order}": str(self.order),
            "{note}": str(self.settings["note"]),
            "{name}": f"example-{self.uses}",
        }
        got = {}
        for key, text in given.items():
            filled = text
            for mark, real in words.items():
                filled = filled.replace(mark, real)
            got[key] = filled
        return got


def run() -> list[str]:
    """What does not work, a line each; empty where all is well."""
    held = EVENTS["PreToolUse"].split("|")
    wrong = [f"hook: no hook runs for {t}" for t in GUARDS if t not in held]
    with tempfile.TemporaryDirectory(prefix="guards.") as made:
        world = World(Path(made))
        # the hand-back's example: a commit of the agent's own, and a change left lying
        world.transcript("a0", f"SLICE: before TREE: {world.tree}\nBuild it.")
        world.say("", {}, agent="a0", event="SubagentStart")
        world.say("Bash", {"command": "ls"}, agent="a0")
        world.say("", {}, agent="a0", event="SubagentStop")
        world.transcript("a1", f"SLICE: selftest TREE: {world.tree}\nBuild it.")
        world.say("", {}, agent="a1", event="SubagentStart")
        (world.tree / "mtg-utils" / "b.py").write_text("B = 1\n")
        world.commit(world.tree, "two")
        (world.tree / "left.py").write_text("C = 1\n")
        done = {"command": "git commit -qm two"}
        world.say("Bash", done, agent="a1", event="PostToolUse")
        with State(world.home) as state:
            if not state.commit_trees("a1"):
                wrong.append("hook: what runs after a step writes nothing down")
        if "Bash" not in EVENTS.get("PostToolUse", ""):
            wrong.append("hook: no hook runs after a command")
        world.set(most_running=0)
        for tool, example in ALSO:
            got, said = world.say(tool, world.fill(example))
            if got != "refuse" or tool not in held:
                wrong.append(f"hook: {tool} is judged by nobody: {said[-300:]}")
        del world.settings["most_running"]
        world.set()
        for module in MODULES:
            guard = importlib.import_module(f"mtg_utils._guards.{module}")
            for want, tool, example in guard.EXAMPLES:
                given = world.fill(example)
                agent = "a1" if tool == "SubagentHandback" else ""
                got, said = world.say(tool, given, agent=agent)
                if agent and "do not know whose work" in said:
                    got = "an agent whose prompt cannot be read"
                if got != want:
                    wrong.append(f"{module}: {want} expected, {got}: {said[-300:]}")
                if want == "pass" or develops({"tool_name": tool, "tool_input": given}):
                    continue
                other = f"{OTHER}-{world.uses}"
                got, said = world.say(tool, given, agent=agent, session=other)
                if got != "pass" or said:
                    wrong.append(f"{module}: another session is held: {got}")
    try:
        files = importlib.import_module("mtg_utils._guards.files")
    except ModuleNotFoundError:
        return wrong
    return wrong + [f"files: {w}" for w in files.selftest()]


def main(_: Sequence[str]) -> int:
    """Exit 0: every guard works. 1: the ones that do not, a line each."""
    wrong = run()
    for line in wrong:
        sys.stderr.write(f"{line}\n")
    if not wrong:
        sys.stdout.write("every guard refuses what it must and passes the rest\n")
    return 1 if wrong else 0
