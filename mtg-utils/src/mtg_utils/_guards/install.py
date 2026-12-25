"""``dev-guards install`` and ``dev-guards status``: the hooks of this checkout.

``install`` writes them into ``<main>/.claude/settings.local.json`` beside what stands
there and points git's ``core.hooksPath`` at the main checkout's ``githooks`` (one
setting for every worktree). It can be run again at any time. The coordinator alone
runs it: it holds the owner's own machine. ``--settings <file>`` lays the limits and
paths of a JSON file over those in the guards' folder: what is kept (``keep``) is the
owner's own and stands nowhere in this repo.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from . import config, launch
from .hook import EVENTS
from .state import State, folder, mark

SETTINGS = Path(".claude") / "settings.local.json"
GUARDS = Path("mtg-utils") / "src" / "mtg_utils" / "_guards"
OLDEST = (3, 12)
SECONDS = 20
#: The settings, and git's ``core.hooksPath`` where it had one, without our hooks.
BEFORE, BEFORE_GIT = "settings-before.json", "hooks-path-before.txt"


class CannotInstallError(Exception):
    """One line: why nothing was changed."""


def python() -> str:
    """An absolute python3 the hooks can count on: not a worktree's own, new enough.

    The path is kept as it is spelled (``/opt/homebrew/bin/python3``): an update moves
    what it points at, and the hooks go on.
    """
    base = getattr(sys, "_base_executable", None)
    found = [shutil.which(f"python3{v}") for v in ("", ".14", ".13", ".12")]
    for path in ["/opt/homebrew/bin/python3", "/usr/local/bin/python3", *found, base]:
        if not path or not os.access(path, os.X_OK) or ".venv" in path:
            continue
        code = "import json, sqlite3, sys; print(*sys.version_info[:2])"
        run = subprocess.run(
            [path, "-I", "-c", code], capture_output=True, text=True, check=False
        )
        if run.returncode == 0 and tuple(map(int, run.stdout.split())) >= OLDEST:
            return path
    raise CannotInstallError(
        "no python3 of 3.12 or later outside a virtual environment"
    )


#: What the settings run: ``sh -c LAUNCH <python> <hook.py>``. The owner may check out a
#: commit that holds no guards, or a broken one, and his own chats run on: without the
#: file every step goes through with a line. A hook that ends neither 0 nor 2 did not
#: judge: refused in a development session (its file under ``sessions/``), let go with a
#: line in any other.
LAUNCH = """\
event=$(cat)
say() {
  case $event in *\\"PreToolUse\\"* | *\\"SessionStart\\"*)
    printf '{"systemMessage": "%s"}' "$1" ;;
  esac
  exit 0
}
[ -f "$1" ] || say "The guards of mtg-skills are not in the checkout ($1): no step is \
judged. To bring them back: git -C ${1%/mtg-utils/src/*} checkout main"
printf %s "$event" | "$0" -I "$1"
code=$?
case $code in 0 | 2) exit $code ;; esac
name=${event#*\\"session_id\\":}
name=${name#*\\"}
name=${name%%\\"*}
if [ -e "${MTG_SKILLS_GUARDS_DIR:-$HOME/mtg-skills-work/guards}/sessions/$name" ]; then
  case $event in *\\"PreToolUse\\"*)
    echo "THE GUARDS OF mtg-skills BROKE (exit $code of $1): no step goes through \
until it is mended." >&2
    exit 2 ;;
  esac
fi
say "The guards of mtg-skills broke (exit $code of $1). The step goes on."
"""


def handler(program: str, hook: Path) -> dict:
    """The one command every hook runs."""
    return {
        "type": "command",
        "command": "/bin/sh",
        "args": ["-c", LAUNCH, program, str(hook)],
        "timeout": SECONDS,
        "onFailure": "block",
    }


def hooks(program: str, main: Path) -> dict[str, list[dict]]:
    """The hooks as they stand in the settings file, an entry an event."""
    one = handler(program, main / GUARDS / "hook.py")
    return {
        event: [{"matcher": tools, "hooks": [one]} if tools else {"hooks": [one]}]
        for event, tools in EVENTS.items()
    }


def _is_ours(entry: dict) -> bool:
    return any(
        str(a).endswith("_guards/hook.py")
        for h in entry.get("hooks", [])
        for a in h.get("args", [])
    )


def _read(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        got = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise CannotInstallError(f"{path} is no JSON: {e}") from None
    if not isinstance(got, dict):
        raise CannotInstallError(f"{path} holds no settings")
    return got


def with_hooks(settings: dict, ours: dict[str, list[dict]]) -> dict:
    """The settings with our hooks in place of older ones, all else as it was."""
    held = {
        event: [e for e in entries if not _is_ours(e)]
        for event, entries in settings.get("hooks", {}).items()
    }
    for event, entries in ours.items():
        held[event] = [*held.get(event, []), *entries]
    held = {k: v for k, v in held.items() if v}
    rest = {k: v for k, v in settings.items() if k != "hooks"}
    return {**rest, "hooks": held} if held or settings.get("hooks") == {} else rest


def _git(main: Path, *args: str) -> str:
    run = subprocess.run(
        ["git", "-C", str(main), *args], capture_output=True, text=True, check=False
    )
    return run.stdout.strip()


def hooks_on(main: Path) -> str | None:
    """``None`` where every hook is on, word for word; else what is missing."""
    main = Path(os.path.realpath(main))
    path = main / SETTINGS
    try:
        settings = _read(path)
        everyone = [settings, _read(main / ".claude" / "settings.json")]
        everyone.append(_read(Path.home() / ".claude" / "settings.json"))
    except CannotInstallError as e:
        return str(e)
    if any(s.get("disableAllHooks") for s in everyone):
        return "`disableAllHooks` is set: no hook runs"
    held = settings.get("hooks", {})
    ours = [e for entries in held.values() for e in entries if _is_ours(e)]
    if not ours:
        return f"no guard stands in {path}: `dev-guards install`"
    program = str(ours[0]["hooks"][0]["args"][-2])
    if not (program.startswith("/") and os.access(program, os.X_OK)):
        return f"the hooks' python is gone ({program}): `dev-guards install`"
    for event, entries in hooks(program, main).items():
        if [e for e in held.get(event, []) if _is_ours(e)] != entries:
            return f"the {event} hook in {path} is not the repo's: `dev-guards install`"
    if not (main / GUARDS / "hook.py").is_file():
        return f"{main / GUARDS}/hook.py is not there"
    commit = main / GUARDS / "githooks"
    if _git(main, "config", "core.hooksPath") != str(commit):
        return "git's `core.hooksPath` is not the repo's: `dev-guards install`"
    if not os.access(commit / "pre-commit", os.X_OK):
        return f"{commit}/pre-commit is not there, or cannot be run"
    try:
        with State() as state:
            state.keep("status", "written")
    except (OSError, ValueError, sqlite3.Error) as e:
        return f"the guards' memory in {folder()} cannot be written: {e}"
    return None


def seed(session: str, state: State) -> int:
    """The names that session's agents already had: none is given twice."""
    found = 0
    for path in Path.home().glob(f".claude/projects/*/{session}/subagents/*.jsonl"):
        name, _, _, _ = launch.from_transcript(str(path))
        if name:
            state.seed_name(name, path.stem.removeprefix("agent-"), session)
            found += 1
    return found


def undo(main: Path, home: Path) -> str:
    """The line that switches every guard off, for a plain terminal: neither ``uv`` nor
    this package has to work. The owner alone runs it."""
    copy, held = shlex.quote(str(home / BEFORE)), shlex.quote(str(main / SETTINGS))
    git = f"git -C {shlex.quote(str(main))} config"
    was = home / BEFORE_GIT
    old = was.read_text(encoding="utf-8").strip() if was.is_file() else ""
    back = f"core.hooksPath {shlex.quote(old)}" if old else "--unset core.hooksPath"
    return f"cp {copy} {held}; {git} {back}"


def _checkout(given: str | None) -> Path:
    main = Path(os.path.realpath(given or config.main_checkout()))
    if not (main / ".git").is_dir():
        raise CannotInstallError(f"{main} is no main checkout (a worktree? --main)")
    if not (main / GUARDS / "hook.py").is_file():
        raise CannotInstallError(f"{main} does not hold the guards yet: merge first")
    return main


def install(
    main: Path, session: str | None, given: dict | None = None, *, dry: bool
) -> list[str]:
    """Put everything in place; what was done, a line each. ``given``: settings that
    are laid over those in the guards' folder."""
    path, home = main / SETTINGS, folder()
    before = _read(path)
    after = with_hooks(before, hooks(python(), main))
    settings = config.defaults(str(main), str(home))
    if given and given.keys() - settings.keys():
        raise CannotInstallError(f"no such setting: {given.keys() - settings.keys()}")
    del settings["kinds"]  # the table stands in the code; the file may set its own
    held = _read(home / config.FILE)
    settings = {**(held or settings), **(given or {})}
    done = [f"hooks in {path}" if after != before else f"{path}: nothing to change"]
    want = str(main / GUARDS / "githooks")
    hooks_path = _git(main, "config", "core.hooksPath")
    if hooks_path != want:
        done.append(f"git's core.hooksPath: {want}")
    if settings != held:
        done.append(f"limits and paths in {home / config.FILE}")
    if dry:
        return [f"would write: {line}" for line in done] + [json.dumps(after, indent=2)]
    home.mkdir(parents=True, exist_ok=True)
    kept = json.dumps(with_hooks(before, {}), indent=2) + "\n"
    (home / BEFORE).write_text(kept, encoding="utf-8")
    if hooks_path != want:
        (home / BEFORE_GIT).write_text(f"{hooks_path}\n", encoding="utf-8")
    if after != before:
        path.parent.mkdir(parents=True, exist_ok=True)
        fresh = path.with_suffix(".new")
        fresh.write_text(json.dumps(after, indent=2) + "\n", encoding="utf-8")
        fresh.replace(path)
    subprocess.run(
        ["git", "-C", str(main), "config", "core.hooksPath", want], check=True
    )
    with State() as state:
        if settings != held:
            fresh = home / f"{config.FILE}.new"
            fresh.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
            fresh.replace(home / config.FILE)
        if session:
            mark(home, session)
            done.append(f"{seed(session, state)} names of session {session} are taken")
    done.append("TO SWITCH THEM OFF, the owner alone, in a plain terminal:")
    done.append(undo(main, home))
    return done


def _option(args: list[str], name: str) -> str | None:
    if name not in args:
        return None
    at = args.index(name)
    if at + 1 >= len(args):
        raise CannotInstallError(f"{name} needs a value")
    value = args[at + 1]
    del args[at : at + 2]
    return value


def status(main: Path) -> int:
    missing = hooks_on(main)
    settings = config.load(folder())
    sys.stdout.write(f"guards of {main}: {missing or 'on'}\n")
    for what, path in (
        ("card names", settings["names"]),
        ("usage program", settings["quota"]),
        ("orders", settings["orders"]),
        ("file checks", str(main / GUARDS / "files.py")),
    ):
        there = (
            "there" if Path(path).exists() else "MISSING: what reads it is not checked"
        )
        sys.stdout.write(f"  {what}: {path}: {there}\n")
    return 1 if missing else 0


def main(argv: Sequence[str]) -> int:
    """``install [--session <id>] [--settings <file>] [--dry-run] [--main <checkout>]``
    or ``status``."""
    args = list(argv)
    try:
        where, session = _option(args, "--main"), _option(args, "--session")
        file = _option(args, "--settings")
        given = json.loads(Path(file).read_text(encoding="utf-8")) if file else None
        checkout = _checkout(where)
        if args[0] == "status":
            return status(checkout)
        for line in install(checkout, session, given, dry="--dry-run" in args):
            sys.stdout.write(f"{line}\n")
    except (CannotInstallError, OSError, ValueError) as e:
        sys.stderr.write(f"REFUSED: {e}\n")
        return 2
    return 0
