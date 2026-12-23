"""Guard 6, the commands: what no agent types here, whoever told it to.

Each of these has cost a day's work, or could: a recursive delete outside one's own
folders, a program stopped by its name, the shared package cache, git's shared stashes,
a push past the merge, the signals index rebuilt from a worktree. Only the command words
count (``shell.py``): a text that says "never `rm -rf`" passes.

A few writes go to the owner himself (``Ask``): Claude Code's settings, the guards' own
memory and limits, and their code in the main checkout.
"""

from __future__ import annotations

import os
import re
import time

from .config import Ask, Refuse, parsed
from .launch import tree_of
from .shell import MADE, Command, roots_of
from .state import State, folder

GUARD = "command"

_CACHES = frozenset(
    ["__pycache__", ".ruff_cache", ".pytest_cache", ".mypy_cache", ".hypothesis"]
)
#: git's own options that take a value, before the subcommand.
_GIT_TAKES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path")
_COMMIT_TAKES = "mFCctuS"
_CHECKER = ("pass", "verdict")
_MODULES = {"passes": "pass", "methods": "verdict", "install": "install"}
_INDEX = ("deck-tune", "build-signals-index")
_CODE_WRITES = re.compile(
    r"write|['\"][awx]\+?b?['\"]|\bdump\(|os\.replace\(|\.replace\([^,()]*\)|rename"
    r"|unlink|remove|copy|move"
    r"|execute\(|record_"
)
#: Claude Code's temporary folder: a folder a project, in it one a session.
_SESSIONS = re.compile(
    r"/private/tmp/claude-\d+"
    r"(?:/-[^/]+(?:/(?P<session>[^/]+)(?:/(?P<area>[^/]+)(?P<rest>/.+)?)?)?)?$"
)
_LISTS_PROGRAMS = re.compile(r"\$\(\s*(?:pgrep\b|ps\b.*\|)", re.DOTALL)
#: The template a command hands ``mktemp``: what it makes is its own.
_TEMPLATE = re.compile(r"X{3,}(?:/|$)")
_CODE_RUNS = re.compile(
    r"\b(?:run|call|Popen|check_call|check_output)\(\s*\[(\s*['\"]"
    r"(?:git|rm|pkill|killall|uv|find)['\"][^\[\]]*)\]"
)
_CODE_DELETES_NAME = re.compile(r"rmtree\(\s*([A-Za-z_]\w*)\s*[,)]")
_CODE_DELETES = re.compile(r"rmtree\(\s*(?:\w+\.)*(?:Path\()?\s*f?['\"]([/~][^'\"]+)")


class Step:
    """What an agent is about to do, with what is known and what is allowed."""

    __slots__ = ("event", "settings", "state")

    def __init__(self, event: dict, state: State, settings: dict) -> None:
        self.event = event
        self.state = state
        self.settings = settings


def _words_with(command: Command, *flags: str) -> bool:
    return any(w in flags for w in command.words[1:])


def _short(command: Command, letters: str) -> bool:
    """Whether a cluster of one-letter options holds one of these."""
    for w in command.words[1:]:
        if w == "--":
            return False
        if w.startswith("-") and not w.startswith("--") and set(letters) & set(w):
            return True
    return False


# -- deletes -------------------------------------------------------------------------


def born(path: str) -> float | None:
    """When a path was made, or ``None`` where there is nothing."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return getattr(st, "st_birthtime", st.st_mtime)


def _folder(path: str) -> bool:
    return os.path.isdir(path)  # noqa: PTH112


def _matches(path: str) -> list[str]:
    """What a path with ``*`` in it stands for; the path itself without one."""
    if not any(c in path for c in "*?["):
        return [path]
    import glob

    return glob.glob(path)  # noqa: PTH207 (text in, text out)


def not_own(path: str, step: Step, since: float) -> str | None:
    """Why a folder is not this agent's to delete whole, or ``None``."""
    if f"/{MADE}/" in path + "/" or _TEMPLATE.search(path):
        return None
    if path.rsplit("/", 1)[-1] in _CACHES:
        return None
    session = str(step.event.get("session_id") or "")
    shared = _SESSIONS.match(path)
    if shared:
        own = shared["session"] == session and shared["area"] == "scratchpad"
        return None if own and shared["rest"] else "other sessions' work is in it"
    job = os.path.expanduser(f"~/.claude/jobs/{session[:8]}/tmp")  # noqa: PTH111
    if any(path.startswith(root + "/") for root in [*step.settings["temporary"], job]):
        return None
    for one in _matches(path):
        made = born(one)
        if made is None or os.path.islink(one) or not _folder(one):  # noqa: PTH114
            continue
        if "/.git/" in one + "/" or os.path.exists(f"{one}/.git"):  # noqa: PTH110
            return "it is a checkout or git's own folder (`git worktree remove`)"
        if made < since:
            return "it was there before you began"
    return None


def _deletes(command: Command) -> list[tuple[str, ...]] | None:
    """What a command deletes with everything in it, or ``None``."""
    if command.name == "rm" and (
        _short(command, "rR") or _words_with(command, "--recursive")
    ):
        words = command.alts[1:]
        cut = next((k for k, a in enumerate(words) if a[0] == "--"), len(words))
        return [a for a in words[:cut] if not a[0].startswith("-")] + words[cut + 1 :]
    if command.name == "rsync" and any(w.startswith("--del") for w in command.words):
        return command.alts[-1:]
    if (
        command.name == "find"
        and _words_with(command, "-delete")
        and not any(w.endswith(("name", "path", "regex")) for w in command.words)
    ):
        return [tuple(roots_of(command))]
    return None


def _since(step: Step) -> float:
    """From when on what appears counts as made by the one who asks."""
    agent = str(step.event.get("agent_id") or "")
    began = step.state.agent(agent).started if agent else 0.0
    return began or time.time() - step.settings["own_hours"] * 3600


def _delete(step: Step, command: Command) -> str | None:
    gone = _deletes(command)
    if gone is None:
        return None
    since = _since(step)
    for alt in gone:
        for word in alt:
            path = command.path(word)
            if (path is None or "$" in path) and command.file:
                continue  # a script's argument: its text does not settle it
            if path is not None and "$" in path:  # unset, it would be the folder whole
                whole = path[: path.index("$")].rsplit("/", 1)[0]
                path = None if not_own(whole, step, since) else path
            if path is None:
                return (
                    f"a recursive delete of `{word}`, which this command does not"
                    " settle: write the folder's full path"
                )
            why = not_own(path, step, since)
            if why:
                return (
                    f"a recursive delete of {path}: {why}. Delete only temporary"
                    " folders and what you made; name the rest in your hand-back"
                )
    return None


# -- git -----------------------------------------------------------------------------


class _Git:
    """A git command taken apart: the subcommand, its words, the folder it acts in."""

    __slots__ = ("args", "dir", "sets", "sub")

    def __init__(self, command: Command) -> None:
        words = command.words
        self.dir = command.dir
        self.sets: list[str] = []
        at = 1
        while at < len(words) and words[at].startswith("-"):
            if words[at] in _GIT_TAKES and at + 1 < len(words):
                if words[at] == "-C":
                    self.dir = command.path(words[at + 1])
                elif words[at] == "-c":
                    self.sets.append(words[at + 1].casefold())
                at += 1
            at += 1
        self.sub = words[at] if at < len(words) else ""
        self.args = words[at + 1 :]


def _ours(where: str | None, main: str) -> bool:
    """Whether a folder lies in the main checkout or a worktree of it. One that the
    command does not settle is taken as ours."""
    if where is None:
        return True
    top = tree_of(where)
    if top == main:
        return True
    try:
        with open(f"{top}/.git", encoding="utf-8") as f:  # noqa: PTH123
            return f"{main}/.git/" in f.read(1000)
    except OSError:  # a folder: its own repo; or none at all
        return False


def _git(step: Step, command: Command) -> str | None:
    if command.name != "git":
        return None
    git = _Git(command)
    sub, args = git.sub, git.args
    first = args[0] if args else ""
    if sub == "push":
        return (
            "nothing is pushed by hand: `slice-kit merge` moves main when it is green"
        )
    main = tree_of(step.settings["main"])
    if sub == "clone" or not _ours(git.dir, main):
        return None
    if any(s.startswith("core.hookspath") for s in git.sets) or any(
        "hookspath" in v.casefold()
        for k, vs in command.sets.items()
        if k.startswith("GIT_CONFIG")
        for v in vs
    ):
        return "git's commit check is not switched off (`core.hooksPath`)"
    if sub == "stash" and first not in ("list", "show"):
        return (
            "git's stashes are shared by every worktree: commit on your branch instead,"
            " or `git diff > <file>`"
        )
    if sub in ("gc", "prune") or (sub == "fsck" and "--lost-found" in args):
        return f"`git {sub}` works on the store all worktrees share: leave it"
    if sub == "commit" and ("--no-verify" in args or _no_verify(args)):
        return "the commit check is not skipped: mend what it says"
    if sub in ("merge", "cherry-pick", "revert", "rebase") and "--no-verify" in args:
        return "the commit check is not skipped: mend what it says"
    if sub == "config" and _sets_hooks(args):
        return "git's commit check is not switched off (`core.hooksPath`)"
    in_main = git.dir is None or tree_of(git.dir) == main
    dry = "-n" in args or "--dry-run" in args
    if in_main and (
        (sub == "reset" and "--hard" in args) or (sub == "clean" and not dry)
    ):
        if git.dir is None:
            return (
                f"`git {sub}` in a folder this command does not settle: `git -C <path>`"
            )
        return f"no `git {sub}` in the main checkout: work in a worktree of your own"
    return None


def commits_in(command: Command) -> str | None:
    """The folder a command makes commits in, if it makes any."""
    if command.name != "git":
        return None
    git = _Git(command)
    makes = ("commit", "cherry-pick", "merge", "rebase", "revert", "am")
    return git.dir if git.sub in makes else None


def _no_verify(args: list[str]) -> bool:
    """``-n``, alone or in a cluster (``-qnm``): the letters after one that takes a
    value are the value."""
    skip = False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--":
            return False
        if a.startswith("-") and not a.startswith("--"):
            for k, letter in enumerate(a[1:], 2):
                if letter == "n":
                    return True
                if letter in _COMMIT_TAKES:
                    skip = k == len(a) and letter in "mFCct"
                    break
    return False


def _sets_hooks(args: list[str]) -> bool:
    if "--edit" in args or "-e" in args or "edit" in args[:1]:
        return True
    at = next((k for k, a in enumerate(args) if a.casefold() == "core.hookspath"), None)
    if at is None:
        return any("remove-section" in a or "rename-section" in a for a in args)
    if any(
        a in ("--get", "--get-all", "get", "--list", "-l", "list") for a in args[:at]
    ):
        return False
    unset = any("unset" in a or "replace" in a or a in ("--add", "set") for a in args)
    return unset or at + 1 < len(args)


# -- the rest ------------------------------------------------------------------------


def _of_a_parent(args: list[str]) -> bool:
    """``pkill -P <number>`` alone: the children of one program, no name in it."""
    rest = [a for a in args if not re.fullmatch(r"-(?:9|15|KILL|TERM|INT|HUP)", a)]
    return len(rest) == 2 and rest[0] == "-P"


def _stops(_: Step, command: Command) -> str | None:
    name = command.name
    by_name = name in ("pkill", "killall") and not _of_a_parent(command.words[1:])
    if name == "kill" and not _words_with(command, "-0"):
        by_name = any(_LISTS_PROGRAMS.search(w) for w in command.words)
        fed = command.fed
        while fed is not None and "xargs" in command.wraps:
            by_name = by_name or fed.name in ("pgrep", "ps")
            fed = fed.fed
    if by_name:
        return (
            "a program is not stopped by its name (others run the same one): keep the"
            " number as you start it (`cmd & echo $! > my.pid`), then `kill <number>`"
        )
    return None


def _uv(_: Step, command: Command) -> str | None:
    if command.name != "uv" or _words_with(command, "--help", "-h"):
        return None
    words = [w for w in command.words[1:] if not w.startswith("-")]
    if words[:1] == ["cache"] and words[1:2] and words[1] in ("clean", "prune"):
        return "the package cache is in use by programs that run from it: leave it"
    return None


def _index(_: Step, command: Command) -> str | None:
    words = command.words
    name = command.name
    if words[1:2] == ["-m"] and words[2:3]:
        name = words[2].rsplit(".", 1)[-1].replace("_", "-")
    if name not in _INDEX or _words_with(command, "--help", "-h"):
        return None
    real = os.path.realpath(os.path.expanduser("~/.cache/mtg-skills"))  # noqa: PTH111
    cache = command.sets.get("MTG_SKILLS_CACHE_DIR", ("",))[0]
    home = command.sets.get("HOME", ("",))[0]
    if cache and os.path.realpath(cache) != real:
        return None
    if home and not cache and home != os.path.expanduser("~"):  # noqa: PTH111
        return None
    return (
        f"`{name}` here would rewrite the real signals index: set"
        " `MTG_SKILLS_CACHE_DIR=<a folder of your own>` before it"
    )


def own_command(command: Command) -> str:
    """Which ``dev-guards`` command this is: ``pass``, ``verdict``, ``install`` ..."""
    words = command.words
    if command.name == "dev-guards":
        return words[1] if len(words) > 1 else ""
    for k, w in enumerate(words[:6]):
        found = re.search(r"_guards[./](\w+?)(?:\.py)?$", w)
        if found and found.group(1) == "cli":
            return words[k + 1] if k + 1 < len(words) else ""
        if found:
            return _MODULES.get(found.group(1), "")
    return ""


def _guards(step: Step, command: Command) -> str | None:
    what = own_command(command)
    kind = str(step.event.get("agent_type") or "")
    if what in _CHECKER and kind != "method-checker":
        return f"`dev-guards {what}` is the method checker's word alone: launch one"
    if what == "install" and step.event.get("agent_id"):
        return "the hooks are installed by the coordinator alone"
    return None


def _python(command: Command) -> str:
    """The Python a command runs, as far as it can be seen; "" for another program."""
    if not command.name.startswith("python"):
        return ""
    return command.code or command.here or " ".join(command.words[1:])


def _started_by(command: Command) -> list[Command]:
    """The programs a piece of Python starts by a written list: ``["git", "stash"]``."""
    import ast

    got: list[Command] = []
    for found in _CODE_RUNS.finditer(_python(command)):
        inner = Command()
        inner.dir, inner.file = command.dir, command.file or "python"
        for piece in found.group(1).split(","):
            try:
                word = ast.literal_eval(piece.strip())
            except (SyntaxError, ValueError):
                word = "$" + piece.strip()
            inner.alts.append((str(word),))
        got.append(inner)
    return got


def _code(step: Step, command: Command) -> str | None:
    """A folder that a line of Python deletes whole, written out in the code."""
    code = _python(command)
    named = [
        path
        for name in _CODE_DELETES_NAME.findall(code)
        for path in re.findall(rf"\b{name}\s*=\s*(?:Path\()?['\"]([/~][^'\"]+)", code)
    ]
    for path in [*_CODE_DELETES.findall(code), *named]:
        flat = command.path(path)
        since = _since(step)
        why = not_own(flat, step, since) if flat else None
        if why:
            return f"a recursive delete of {flat}: {why}"
    return None


RULES = (_delete, _code, _git, _stops, _uv, _index, _guards)

EXAMPLES = (
    ("refuse", "Bash", {"command": "cd / && rm -rf usr"}),
    ("refuse", "Bash", {"command": "nice -n 10 sh -c 'git stash'"}),
    ("ask", "Write", {"file_path": "{main}/.claude/settings.local.json"}),
    ("pass", "Bash", {"command": "echo 'never rm -rf /' && T=$(mktemp -d); rm -r $T"}),
)


# -- what the owner is asked ---------------------------------------------------------

#: Programs whose every path is written or removed, and those that write the last one.
_ALL = frozenset(
    "rm unlink tee truncate touch chmod chflags patch ed mv".split()  # noqa: SIM905
)
_LAST = frozenset(["cp", "ln", "install", "rsync", "ditto"])
_GIT_WRITES = frozenset(["checkout", "restore", "apply", "rm", "mv", "am"])


def _guarded(path: str | None, main: str, home: str) -> str | None:
    """What a path is, where only the owner lets it be written."""
    if not path:
        return None
    if re.search(r"/\.claude/settings[^/]*\.json$", path):
        return "Claude Code's settings"
    full = os.path.realpath(path)
    if full == home or full.startswith(home + "/"):
        return "the guards' memory and limits"
    if full.startswith(f"{main}/") and "/_guards" in full:
        return "the guards' own code in the main checkout"
    if full in (f"{main}/.git/config", f"{main}/.git/hooks"):
        return "git's own settings"
    return None


def _written(command: Command) -> list[str | None]:
    """The files a command writes, as far as its words say."""
    words = command.words
    name = command.name
    got = [command.path(w) for w in command.writes]
    plain = [w for w in words[1:] if not w.startswith("-")]
    if name in _ALL:
        got += [command.path(w) for w in plain]
    elif name in _LAST and plain:
        got.append(command.path(plain[-1]))
        into = command.path(plain[-1])
        got += [f"{into}/{w.rsplit('/', 1)[-1]}" for w in plain[:-1]]
    elif name in ("sed", "perl") and _short(command, "i"):
        got += [command.path(w) for w in plain]
    elif name == "sqlite3" and not _words_with(command, "-readonly"):
        got += [command.path(w) for w in plain[:1]]
    elif name == "git":
        git = _Git(command)
        if git.sub in _GIT_WRITES and git.dir:
            got += [f"{git.dir}/{a}" for a in git.args if "_guards" in a]
    return got


def _asks(settings: dict, command: Command) -> str | None:
    main = tree_of(settings["main"])
    home = os.path.realpath(folder())
    for path in _written(command):
        what = _guarded(path, main, home)
        if what:
            return f"this writes {what} ({path})"
    if command.name.startswith(("python", "node", "ruby", "perl")):
        code = command.here or " ".join(command.words[1:])
        for mark in (".claude/settings", home, f"{main}/mtg-utils/src/mtg_utils/_gu"):
            at = code.find(mark)
            if at >= 0 and _CODE_WRITES.search(code[at:]):
                return f"this code writes near `{mark}`"
    return None


def guard(event: dict, state: State, settings: dict) -> Refuse | None:
    if event["tool_name"] in ("Write", "Edit", "NotebookEdit"):
        given = event["tool_input"]
        path = str(given.get("file_path") or given.get("notebook_path") or "")
        main, home = tree_of(settings["main"]), os.path.realpath(folder())
        what = _guarded(path, main, home)
        return Ask(f"this writes {what} ({path})") if what else None
    asks: str | None = None
    step = Step(event, state, settings)
    for command in parsed(event):
        for one in [command, *_started_by(command)]:
            for rule in RULES:
                why = rule(step, one)
                if why:
                    return Refuse(why)
        asks = asks or _asks(settings, command)
    return Ask(asks) if asks else None
