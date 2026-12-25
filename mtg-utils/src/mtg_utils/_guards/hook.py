"""The one program every Claude Code hook of this repo runs: the event on stdin.

``<python> -I <main checkout>/mtg-utils/src/mtg_utils/_guards/hook.py``. Exit 2 refuses
the step, the reason on stderr; exit 0 with a JSON ``ask`` sends it to the owner. A
guard that breaks refuses in a development session and lets the step go, with a line, in
any other (``run``); where this very file cannot run, the shell line that starts it
(``install.LAUNCH``) does the same. It runs before every shell command of every agent,
so each guard is loaded only for the tools it judges.

Only development sessions are held: one that launched a slice agent or ran one of the
kits. Every other session passes at once.
"""

from __future__ import annotations

import json
import os
import sys
from typing import TYPE_CHECKING

if __name__ == "__main__":
    _src = os.path.realpath(__file__)
    for _ in range(3):
        _src = os.path.dirname(_src)  # noqa: PTH120 (no pathlib in the fast path)
    sys.path.insert(0, _src)

if TYPE_CHECKING:
    from mtg_utils._guards.shell import Command
    from mtg_utils._guards.state import State

#: Which guards judge a tool. ``commands`` has no pass: the owner alone lets it through.
GUARDS = {
    "Bash": ("commands", "rulings"),
    "Write": ("commands", "rulings"),
    "Edit": ("commands", "rulings"),
    "NotebookEdit": ("commands",),
    "Agent": ("launch",),
    "SendMessage": ("launch",),
    "Workflow": ("launch",),
    "SubagentHandback": ("handback",),
}
#: The hooks to install: the event, and the tools it is wanted for ("" for no matcher).
EVENTS = {
    "PreToolUse": "Bash|Monitor|" + "|".join(list(GUARDS)[1:]),
    "PostToolUse": "Bash|Agent|TaskStop",
    "PostToolUseFailure": "Agent",
    "PermissionDenied": "Agent",
    "SubagentStart": "",
    "SubagentStop": "",
    "SessionStart": "",
    "SessionEnd": "",
}
#: The guards whose refusal a method checker may let through once.
PASSABLE = ("launch", "hand-back", "ruling")
#: Set by the self-test, whose own runs must not start another.
TESTING = "MTG_SKILLS_GUARDS_TESTING"

_KITS = ("slice-kit", "proof-kit", "precon-score", "note.py", "tools/box/")
_LOOKUPS = (
    "read_cards.py",
    "card",
    "rulings-lookup",
    "rules-lookup",
    "rules_db.py",
    "comprehensive-rules-",
)
_COMMITS = ("commit", "cherry-pick", "merge", "rebase", "revert", "am")


def _is_kit(command: Command) -> bool:
    """Whether a command runs one of the repo's development programs."""
    if command.name in _KITS:
        return True
    words = command.words
    program = words[0] if words else ""
    if command.name.startswith("python") or command.name in ("sh", "bash", "zsh"):
        program = next((w for w in words[1:] if not w.startswith("-")), "")
    return "tools/box/" in program or program.rsplit("/", 1)[-1] in _KITS


def develops(event: dict) -> bool:
    """Whether this very step makes its session a development session."""
    given = event.get("tool_input") or {}
    tool = event.get("tool_name")
    if tool == "Agent":
        kind = str(given.get("subagent_type") or "")
        return kind.startswith("slice-") or kind in ("parser-builder", "method-checker")
    if tool != "Bash":
        return False
    text = str(given.get("command") or "")
    if not any(k in text for k in _KITS):
        return False
    from mtg_utils._guards.config import parsed

    return any(_is_kit(c) for c in parsed(event))


def _transcript(event: dict) -> str:
    """The agent's own transcript, beside its session's."""
    given = event.get("agent_transcript_path")
    if given:
        return str(given)
    session = str(event.get("transcript_path") or "").removesuffix(".jsonl")
    agent = event.get("agent_id")
    return f"{session}/subagents/agent-{agent}.jsonl" if session else ""


def _step(event: dict) -> str:
    given = event.get("tool_input") or {}
    for part in ("command", "prompt", "message", "file_path"):
        if given.get(part):
            return f"{event.get('tool_name')}: {str(given[part])[:500]}"
    return str(event.get("tool_name"))


def exact(event: dict) -> str:
    """What makes two steps the same one, for a pass."""
    import hashlib

    tool = event["tool_name"]
    given = event["tool_input"]
    what = str(event.get("agent_id")) if tool == "SubagentHandback" else ""
    if tool == "SendMessage":
        what = str(given.get("to"))
    what = what or json.dumps(given, sort_keys=True)
    return hashlib.sha256(f"{tool} {what}".encode()).hexdigest()


def judge(event: dict, state: State, settings: dict) -> int:
    """Put a step before its guards. 0 lets it go, 2 refuses it."""
    import importlib

    from mtg_utils._guards.config import Ask

    ask: Ask | None = None
    session, agent = str(event["session_id"]), str(event.get("agent_id") or "")
    for name in GUARDS.get(event["tool_name"], ()):
        guard = importlib.import_module(f"mtg_utils._guards.{name}")
        said = guard.guard(event, state, settings)
        if said is None:
            continue
        if isinstance(said, Ask):
            ask = said
            continue
        passable = guard.GUARD in PASSABLE
        if passable and state.take_pass(guard.GUARD, session, exact(event)):
            continue
        n = state.record_refusal(
            guard.GUARD, session, agent, _step(event), said.why, exact(event)
        )
        way = (
            f' A false alarm? A method-checker may run `dev-guards pass {n} "<why>"`.'
            if passable
            else " No agent can let this through; if it must be done, tell the owner."
        )
        sys.stderr.write(f"REFUSED ({guard.GUARD} guard, no. {n}): {said.why}.{way}\n")
        return 2
    if ask is not None:
        state.record_refusal("asked", session, agent, _step(event), ask.why, "")
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"The guards ask you: {ask.why}.",
        }
        sys.stdout.write(json.dumps({"hookSpecificOutput": decision}))
    return 0


def before(event: dict, state: State, settings: dict) -> int:
    """PreToolUse: judge the step, and write down the one that goes through."""
    tool = event["tool_name"]
    if tool in ("Agent", "SendMessage"):
        state.alone()  # two launches in one message must count each other
    said = judge(event, state, settings)
    if tool == "Agent" and said == 0:
        from mtg_utils._guards import launch

        launch.note(event, state)
    if tool in ("Agent", "SendMessage"):
        state.done()
    if tool == "SubagentHandback" and said == 0:
        from mtg_utils._guards import handback

        handback.note(event, state, settings)
    text = str((event.get("tool_input") or {}).get("command") or "")
    if said == 0 and ("dev-guards" in text or "_guards" in text):
        from mtg_utils._guards.commands import own_command
        from mtg_utils._guards.config import parsed

        for command in parsed(event):
            what = own_command(command)
            if what:
                agent = str(event.get("agent_id") or "")
                state.witness(what, agent, str(event.get("agent_type") or ""))
    return said


def after(event: dict, state: State) -> None:
    """PostToolUse: what was looked up, who committed where, which agent began."""
    tool, given = event["tool_name"], event.get("tool_input") or {}
    session, agent = str(event["session_id"]), str(event.get("agent_id") or "")
    response = event.get("tool_response")
    if tool == "TaskStop":
        state.stopped(str(given.get("task_id") or given.get("shell_id") or ""))
    elif tool == "Agent" and isinstance(response, dict) and response.get("agentId"):
        begun = str(response["agentId"])
        kind = str(given.get("subagent_type") or "general-purpose")
        path = _transcript({**event, "agent_id": begun})
        state.started(begun, session, kind, path, str(event.get("tool_use_id") or ""))
        if response.get("status") == "completed":
            state.stopped(begun)
    elif tool == "Bash":
        text = str(given.get("command") or "")
        if any(k in text for k in _LOOKUPS):
            from mtg_utils._guards import lookups

            for program, cards, rules, shown in lookups.read(event):
                state.record_lookup(session, agent, program, cards, rules, shown)
        if agent and "git" in text and any(c in text for c in _COMMITS):
            from mtg_utils._guards.commands import commits_in
            from mtg_utils._guards.config import parsed
            from mtg_utils._guards.shell import with_scripts

            for command in with_scripts(parsed(event)):
                where = commits_in(command)
                if where:
                    state.record_commit(agent, where)


def session_starts(state: State) -> None:
    """Each guard is fed its examples before a development session goes on."""
    state.prune()
    if os.environ.get(TESTING):
        return
    from mtg_utils._guards import selftest

    wrong = selftest.run()
    if wrong:
        text = "THE GUARDS DO NOT WORK, tell the owner: " + "; ".join(wrong)
        said = {"hookEventName": "SessionStart", "additionalContext": text}
        sys.stdout.write(json.dumps({"hookSpecificOutput": said}))


def known(event: dict, state: State) -> None:
    """The agent this event comes from runs; one never seen says who it is."""
    agent = str(event.get("agent_id") or "")
    if not agent:
        return
    path = _transcript(event)
    session, kind = str(event["session_id"]), str(event.get("agent_type") or "")
    state.touch(agent, session, kind, path)
    if not state.agent(agent).name:
        from mtg_utils._guards.launch import from_transcript

        name, tree, verdict, began = from_transcript(path)
        if began:
            state.adopt(agent, name, tree, verdict, began)


def handle(event: dict) -> int:
    """One event. The exit code."""
    import sqlite3

    from mtg_utils._guards import config, state

    name = event.get("hook_event_name")
    if event.get("tool_name") == "Monitor":
        event["tool_name"] = "Bash"
    where, session = state.folder(), str(event.get("session_id") or "")
    if not state.is_marked(where, session):
        begins = name == "PreToolUse" and develops(event)
        if not begins and session not in _listed(where):
            return 0
        if begins and not os.environ.get(TESTING):
            from mtg_utils._guards import selftest

            wrong = selftest.run()
            if wrong:
                sys.stderr.write("THE GUARDS DO NOT WORK: " + "; ".join(wrong) + "\n")
                return 2
        state.mark(where, session)
    settings = config.load(where)
    try:
        with state.State(where) as held:
            return dispatch(event, held, settings)
    except sqlite3.Error:
        if name != "PreToolUse" or event["tool_name"] not in ("Bash", "Write", "Edit"):
            raise
    # The memory cannot be written. A full disk must still be cleared, so a command is
    # judged by what it says; nothing is launched or handed back until it can.
    with state.State(where, forgetful=True) as held:
        return dispatch(event, held, settings)


def dispatch(event: dict, state: State, settings: dict) -> int:
    """One event of a held session."""
    name, session = event.get("hook_event_name"), str(event["session_id"])
    agent = str(event.get("agent_id") or "")
    if name == "SubagentStart":
        kind = str(event.get("agent_type") or "")
        state.started(agent, session, kind, _transcript(event))
    elif name == "SubagentStop":
        state.stopped(agent)
    elif name == "SessionStart":
        session_starts(state)
    elif name == "SessionEnd":
        state.session_over(session)
    elif name in ("PostToolUseFailure", "PermissionDenied"):
        state.forget_launch(str(event.get("tool_use_id") or "-"))
    else:
        known(event, state)
        if name == "PreToolUse":
            return before(event, state, settings)
        if name == "PostToolUse":
            after(event, state)
    return 0


def _listed(where: os.PathLike[str]) -> list[str]:
    """The sessions ``config.json`` names. A file that cannot be read names none: a
    session that is no development session never pays for it."""
    from mtg_utils._guards import config

    try:
        return list(config.load(os.fspath(where)).get("sessions") or [])
    except (OSError, ValueError):
        return []


def _held(event: dict) -> bool:
    """Whether a development session is asked for, with nothing of the package loaded:
    a module of it may be what broke."""
    import re

    home = os.path.expanduser("~/mtg-skills-work/guards")  # noqa: PTH111
    where = os.environ.get("MTG_SKILLS_GUARDS_DIR") or home
    name = re.sub(r"[^\w-]", "_", str(event.get("session_id") or ""))
    return bool(name) and os.path.exists(f"{where}/sessions/{name}")  # noqa: PTH110


def run(event: dict) -> int:
    """``handle``, and what a guard that breaks does: in a development session the step
    is refused, in any other it goes through with a line for the owner."""
    try:
        return handle(event)
    except Exception as broke:  # noqa: BLE001
        at = broke.__traceback__
        while at is not None and at.tb_next is not None:
            at = at.tb_next
        where = f"{at.tb_frame.f_code.co_filename}:{at.tb_lineno}" if at else "?"
        what = " ".join(f"{type(broke).__name__}: {broke}".split())
        said = f"THE GUARDS OF mtg-skills BROKE ({what}; {where})"
        if _held(event) and event.get("hook_event_name") == "PreToolUse":
            sys.stderr.write(f"{said}: no step goes through until it is mended.\n")
            return 2
        sys.stdout.write(json.dumps({"systemMessage": f"{said}. The step goes on."}))
        return 0


if __name__ == "__main__":
    sys.exit(run(json.load(sys.stdin)))
