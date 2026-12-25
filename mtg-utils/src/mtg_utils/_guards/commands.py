"""Guard 6, the commands: what no agent types here, whoever told it to.

Each of these has cost a day's work, or could: a recursive delete outside one's own
folders, a program stopped by its name, the shared package cache, git's shared stashes,
a push past the merge or a change of main's checkout by hand, the signals index rebuilt
from a worktree. Only the command words count (``shell.py``, ``pycode.py`` for the
Python a command runs): a text that says "never `rm -rf`" passes.

A few writes go to the owner himself (``Ask``): Claude Code's settings, the guards' own
memory and limits, and their code in the main checkout. So do, from the main session
alone, a typed delete of something older than a day and a ``uv cache clean`` of named
packages (``_may_ask``).
"""

from __future__ import annotations

import glob
import itertools
import json
import os
import re
import stat
import time
from collections.abc import Iterable

from .config import Ask, Refuse, parsed
from .launch import tree_of
from .shell import MADE, MOST, Command, commands, python_runs, roots_of
from .state import FOLDER_VAR, State, folder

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
#: (``pgrep -P <number>`` alone lists one program's children: no name in it.)
_LISTS_PROGRAMS = re.compile(
    r"\$\(\s*(?:pgrep\b(?!\s+-P\s+\S+\s*(?:2>/dev/null\s*)?\))|ps\b.*\|)", re.DOTALL
)
#: The template a command hands ``mktemp``: what it makes is its own.
_TEMPLATE = re.compile(r"X{3,}(?:/|$)")
#: Python that may delete, write or start something is read; other Python is not.
_TELLING = re.compile(
    r"rmtree|system\(|[pP]open\(|\b(?:run|call|check_call|check_output)\(|output\("
    r"|open\(|write_|unlink\(|remove\(|os\.(?:replace|rename)|shutil"
)
#: The programs Python starts by a written list that are judged.
_STARTED = frozenset(["git", "rm", "pkill", "killall", "uv", "find"])
_OWN_MEMORY = re.compile(r"^mtg_utils\._guards\.(?:state|methods|passes)\b")
_REMEMBERS = re.compile(r"^\.(?:record_\w+|execute|keep|witness|mark|rule)\b")
#: How many entries of a folder are looked at to tell whose it is.
_MOST_ENTRIES = 200_000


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
    """When a path was made, or ``None`` where there is nothing. A system that keeps no
    time of birth answers 0, "not known": never the last change, which anyone who
    writes into an old folder moves."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return getattr(st, "st_birthtime", 0.0)


def _folder(path: str) -> bool:
    return os.path.isdir(path)  # noqa: PTH112


def _matches(path: str) -> Iterable[str]:
    """What a path with ``*`` in it stands for, one after the other: the first that is
    not the agent's own ends it. The path itself without one. ``[^ab]`` is "all but" to
    the shell, as ``[!ab]`` is."""
    if not any(c in path for c in "*?["):
        return [path]
    return glob.iglob(path.replace("[^", "[!"))  # noqa: PTH207 (text in, text out)


_OLD = "it was there before you began"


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
        why = _not_own_folder(one, since)
        if why:
            return why
    return None


def _not_own_folder(one: str, since: float) -> str | None:
    """The same of one path that is no pattern."""
    made = born(one)
    if made is None or os.path.islink(one) or not _folder(one):  # noqa: PTH114
        return None
    top = one[: (one + "/").index("/.git/")] if "/.git/" in one + "/" else one
    clone = _folder(f"{top}/.git") and _made_since(top, since)
    if (top != one or os.path.exists(f"{one}/.git")) and not clone:  # noqa: PTH110
        return "it is a checkout or git's own folder (`git worktree remove`)"
    if made < since and not clone and not _made_since(one, since):
        return _OLD
    return None


def _made_since(folder: str, since: float) -> bool:
    """Whether every entry of a folder was made or changed since then. A copy keeps the
    dates of what it copies (``cp -Rp``, ``tar``), but never the time of its last change
    of state, which no program sets."""
    left, seen = [folder], 0
    try:
        if os.lstat(folder).st_ctime < since:
            return False
        while left:
            with os.scandir(left.pop()) as held:
                for entry in held:
                    if entry.stat(follow_symlinks=False).st_ctime < since:
                        return False
                    if entry.is_dir(follow_symlinks=False):
                        left.append(entry.path)
                    seen += 1
            if seen > _MOST_ENTRIES:
                break
    except OSError:
        return False
    return True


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


# -- what the main session may put to the owner -----------------------------------

#: The permission modes in which Claude Code's documentation says a hook's "ask" goes to
#: the permission prompt. ``bypassPermissions`` is not said to, so it is refused there.
_ASKS_A_PERSON = ("default", "acceptEdits", "plan", "auto")
#: An ask names every path: past this many it is no list anybody reads.
_MOST_NAMED = 20
_LOOK_SECONDS = 5.0
#: What ``CLAUDE_CODE_ENTRYPOINT`` says in the owner's own terminal window.
_HIS_WINDOW = "cli"
_SETTINGS = ("settings.json", "settings.local.json")
#: Below these folders of the home, and nowhere else, something old is offered.
_OFFERED = ("mtg", "mtg-skills-work", ".cache/mtg-skills")
_PATTERN = re.compile(r"[*?\[]")
#: In a pattern: what the shell may read otherwise than Python does.
_UNSURE = re.compile(r"\[\[|\[[:=.]|#|~|\||(?<!\[)\^")


def _may_ask(step: Step, command: Command) -> bool:
    """Whether this command is one the owner can be asked about: typed into the main
    session (no subagent, no script, no Python, no list another program made), as
    himself, in his own terminal window, where a prompt is shown to him and no add-on
    that can be seen answers it for him."""
    return (
        not step.event.get("agent_id")
        and not step.event.get("agent_type")
        and step.event.get("permission_mode") in _ASKS_A_PERSON
        and os.environ.get("CLAUDE_CODE_ENTRYPOINT") == _HIS_WINDOW
        and not command.file
        and not {"sudo", "xargs", "find", "python"} & set(command.wraps)
        and not _may_be_answered(step)
    )


def _json(path: str) -> object:
    """What a JSON file holds; ``{}`` where there is none, ``None`` where nobody can
    say."""
    try:
        with open(path, encoding="utf-8") as f:  # noqa: PTH123
            return json.load(f)
    except (FileNotFoundError, NotADirectoryError):
        return {}
    except (OSError, ValueError, RecursionError):
        return None


def _answers(hooks: object) -> bool:
    """Whether a table of hooks has one that answers a prompt, or is none to read."""
    return not isinstance(hooks, dict) or bool(hooks.get("PermissionRequest"))


def _plugin_answers(place: str) -> bool:
    """The same of one installed plugin: ``hooks/hooks.json`` and what its manifest
    names."""
    manifest = _json(f"{place}/.claude-plugin/plugin.json")
    if not isinstance(manifest, dict):
        return True
    given = manifest.get("hooks") or []
    held = [_json(f"{place}/hooks/hooks.json")]
    for one in given if isinstance(given, list) else [given]:
        named = isinstance(one, str)
        held.append(_json(os.path.join(place, one)) if named else one)  # noqa: PTH118
    return any(not isinstance(h, dict) or _answers(h.get("hooks", h)) for h in held)


def _may_be_answered(step: Step) -> bool:
    """Whether a ``PermissionRequest`` hook, which answers a prompt "on behalf of the
    user", stands in a settings file or an enabled plugin, or one of those cannot be
    read."""
    home = os.path.expanduser("~")  # noqa: PTH111
    own = os.environ.get("CLAUDE_CONFIG_DIR") or f"{home}/.claude"
    cwd = str(step.event.get("cwd") or "")
    projects = [
        step.settings["main"],
        tree_of(cwd) if cwd else "",
        os.environ.get("CLAUDE_PROJECT_DIR") or "",
    ]
    files = [
        "/Library/Application Support/ClaudeCode/managed-settings.json",
        "/etc/claude-code/managed-settings.json",
        *(f"{own}/{name}" for name in _SETTINGS),
        *(f"{p}/.claude/{name}" for p in projects if p for name in _SETTINGS),
    ]
    enabled: set[str] = set()
    for one in files:
        held = _json(one)
        if not isinstance(held, dict) or _answers(held.get("hooks", {})):
            return True
        plugins = held.get("enabledPlugins") or {}
        enabled |= {name for name, on in plugins.items() if on}
    if not enabled:
        return False
    installed = _json(f"{own}/plugins/installed_plugins.json")
    try:
        places = [[v["installPath"] for v in installed["plugins"][n]] for n in enabled]
    except (KeyError, TypeError):
        return True
    return any(not at or any(map(_plugin_answers, at)) for at in places)


def _whole_list(step: Step, word: tuple[str, ...]) -> bool:
    """Whether the spellings read for a word are all it stands for, and are read as the
    shell reads them: the paths typed out. No variable but ``$HOME``, no ``$( )`` or
    backticks (what they stand for may change before the step runs), no ``{ }``,
    ``( )`` or ``<``, no ``**``, no pattern sign in quotes or behind a backslash, not
    cut short."""
    text = str((step.event.get("tool_input") or {}).get("command") or "")
    rest = re.sub(r"\$(?:HOME\b|\{HOME\})", "", text)
    if any(c in rest for c in "$`{}()<") or "**" in rest:
        return False
    if re.search(r"\\[*?\[\]]", rest):
        return False
    if any(_PATTERN.search(q) for q in re.findall(r"'[^']*'|\"[^\"]*\"", rest)):
        return False
    if len(word) >= MOST:
        return False
    patterns = [one for one in word if _PATTERN.search(one)]
    if any(_UNSURE.search(one) for one in patterns):
        return False
    return len(word) == 1 or not patterns


def _raw(command: Command, word: str) -> str:
    """A word as an absolute path with its ``..``, links and last slash still in it."""
    if word.startswith("~"):
        word = os.path.expanduser(word)  # noqa: PTH111
    return word if word.startswith("/") else f"{command.dir}/{word}"


def _settled(path: str) -> str:
    """What ``rm -r`` of this path takes: a link itself, or with a slash behind it what
    the link points at. Links and ``..`` above it are followed as the system does."""
    if path.endswith(("/", "/.", "/..")):
        return os.path.realpath(path)
    up, name = os.path.split(path)
    return os.path.join(os.path.realpath(up), name)  # noqa: PTH118


def _same(one: str, other: str) -> bool:
    try:
        return os.path.samefile(one, other)  # noqa: PTH121
    except OSError:
        return False


def _within(path: str, folder_: str) -> bool:
    """Whether a path is that folder or lies in it, however either is spelled."""
    while True:
        if path == folder_ or _same(path, folder_):
            return True
        up = os.path.dirname(path)  # noqa: PTH120
        if up == path:
            return False
        path = up


def _not_offered(step: Step, path: str) -> str | None:
    """Why an old folder is not put to the owner: only what lies below one of the
    places of our own work is."""
    home = os.path.expanduser("~")  # noqa: PTH111
    up = os.path.dirname(path)  # noqa: PTH120
    if not any(_within(up, f"{home}/{place}") for place in _OFFERED):
        places = ", ".join(f"~/{place}" for place in _OFFERED)
        return f"the owner is asked only about what lies below {places}"
    main = os.path.realpath(tree_of(step.settings["main"]))
    if _within(path, main) or _within(main, path):
        return "main's checkout is in it, or it is in main's checkout"
    if any(_within(os.path.realpath(t), path) for t in step.settings["temporary"]):
        return "other sessions' work is in it"
    guards = os.path.realpath(folder())
    if _within(path, guards) or _within(guards, path):
        return "the guards' own folder"
    low = path.lower() + "/"
    if "/.claude/" in low or "/.git/" in low:
        return "Claude Code's own folders, or a repository's `.git`"
    return None


def _looked_through(path: str) -> tuple[int, str]:
    """The bytes a folder or file holds, or why nobody can say: a repository lies in
    it, part of it cannot be read, or it is too large to look through."""
    try:
        held = os.lstat(path)
        if not stat.S_ISDIR(held.st_mode):
            return held.st_size, ""
        size, seen, left = 0, 0, [path]
        ends = time.monotonic() + _LOOK_SECONDS
        while left:
            at = left.pop()
            with os.scandir(at) as entries:
                found = {e.name: e for e in entries}
            if ".git" in found or {"HEAD", "objects", "refs"} <= found.keys():
                return 0, f"a repository lies in it ({at})"
            for entry in found.values():
                one = entry.stat(follow_symlinks=False)
                size += one.st_size
                if entry.is_dir(follow_symlinks=False):
                    left.append(entry.path)
            seen += len(found)
            if seen > _MOST_ENTRIES or time.monotonic() > ends:
                return 0, "it is too large to look through: name smaller folders"
    except OSError as e:
        return 0, f"part of it cannot be read ({e.filename})"
    return size, ""


def _size(n: int) -> str:
    for unit, size in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= size:
            return f"{n / size:.1f} {unit}"
    return f"{n} bytes"


def _age(path: str) -> str:
    made = born(path)
    if not made:
        return "age unknown"
    hours = (time.time() - made) / 3600
    return (
        f"made {hours / 24:.0f} days ago"
        if hours >= 48
        else f"made {hours:.0f} hours ago"
    )


def _asked_delete(step: Step, paths: list[str], since: float) -> str | Ask:
    """The ask that names all that would go, or why one of them is refused all the
    same."""
    paths = list(dict.fromkeys(paths))
    if len(paths) > _MOST_NAMED:
        return (
            f"a recursive delete of {len(paths)} paths: name {_MOST_NAMED} at most,"
            " so that each can be shown to the owner"
        )
    named = []
    for path in paths:
        link = os.path.islink(path)  # noqa: PTH114
        why = None if link else not_own(glob.escape(path), step, since)
        size, unread = _looked_through(path)
        if why == _OLD:  # one that may be offered must be looked through whole
            why = _not_offered(step, path) or unread
        if why:
            return (
                f"a recursive delete of {path}: {why}. It is nobody's to ask for here"
            )
        if link:
            target = os.path.realpath(path)
            named.append(f"{path} (a link to {target}: the link alone goes)")
        else:
            held = "size not read" if unread else _size(size)
            named.append(f"{path} ({held}, {_age(path)})")
    return Ask(
        "a recursive delete of what is older than a day. Yes deletes it for good: "
        + "; ".join(named)
    )


def _delete(step: Step, command: Command) -> str | Ask | None:
    gone = _deletes(command)
    if gone is None:
        return None
    if command.file and command.file.startswith(f"{step.settings['box']}/"):
        return None  # a program of the box is the way such a delete is made
    since = _since(step)
    old = ""
    typed = command.name == "rm" and _may_ask(step, command)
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
                    f"a recursive delete of `{word}`, which this text does not settle:"
                    " write the folder's full path (in Python too:"
                    " `rmtree('/the/whole/path')`)"
                )
            judged = [path]
            if word.endswith(("/", "/.")) and "$" not in path:
                # with a slash behind it a link is what it points at
                raw = _raw(command, word)
                judged = [os.path.realpath(m) for m in _matches(raw)] or judged
            why = next(filter(None, (not_own(p, step, since) for p in judged)), None)
            if not why:
                continue
            if why == _OLD and typed:
                old = old or path
                continue
            return _refused_delete(step, path, why)
    if not old:
        return None
    if not all(_whole_list(step, alt) for alt in gone):
        return _refused_delete(step, old, _OLD)
    paths = [
        _settled(m)
        for alt in gone
        for word in alt
        for m in _matches(_raw(command, word))
    ]
    return _asked_delete(step, [p for p in paths if os.path.lexists(p)], since)


def _refused_delete(step: Step, path: str, why: str) -> str:
    said = (
        f"a recursive delete of {path}: {why}. Delete only temporary"
        " folders and what you made; name the rest in your hand-back"
    )
    if why == _OLD and not step.event.get("agent_id"):
        said += (
            " (the owner is asked only about a plain `rm -r <paths>` typed here, in"
            " his own terminal window, in a mode that shows him a prompt)"
        )
    return said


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
            elif words[at].startswith("--config-env="):
                self.sets.append(words[at][13:].casefold())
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
    if (
        sub in ("push", "send-pack", "http-push")
        or (sub == "subtree" and first == "push")
        or any(s.startswith("alias.") for s in git.sets)
    ):
        return _PUSHED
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
    in_main = git.dir is not None and tree_of(git.dir) == main
    here = command.here or ""
    if "GIT_INDEX_FILE" in command.sets and "-u" not in args:
        in_main = in_main and sub != "read-tree"  # it fills an index of its own
    if (in_main and _changes(sub, args)) or _moves_main(sub, args, here, main=in_main):
        return f"`git {sub}` by hand: {_BY_THE_MERGE.format(main=main)}"
    hard = sub == "reset" and "--hard" in args
    if command.file:  # a script's argument: its text does not settle it
        return None
    if git.dir is None and (hard or (sub == "clean" and _changes(sub, args))):
        return f"`git {sub}` in a folder this command does not settle: `git -C <path>`"
    return None


_PUSHED = "nothing is pushed by hand: `slice-kit merge` moves main when it is green"
_BY_THE_MERGE = (
    "main and its checkout are changed by the merge alone. Work in a worktree"
    " (`git -C {main} worktree add <path> -b <branch> main`), then `slice-kit merge`"
)
#: What moves a checkout's branch, its HEAD or its files.
_CHANGES = frozenset(
    "merge commit pull rebase reset cherry-pick revert am checkout switch"  # noqa: SIM905
    " restore bisect clean apply rm mv update-ref read-tree checkout-index subtree"
    " filter-branch".split()
)
_ONLY_SHOWS = {
    "clean": ("-n", "--dry-run"),
    "commit": ("--dry-run",),
    "rm": ("-n", "--dry-run"),
    "mv": ("-n", "--dry-run"),
    "apply": ("--check", "--stat", "--numstat", "--summary"),
    "bisect": ("log", "view"),
}


def _changes(sub: str, args: list[str]) -> bool:
    if sub == "symbolic-ref":
        return len([a for a in args if not a.startswith("-")]) > 1
    if sub == "clean" and any(re.match(r"-[a-zA-Z]*n", a) for a in args):
        return False
    return sub in _CHANGES and not set(_ONLY_SHOWS.get(sub, ())) & set(args)


def _moves_main(sub: str, args: list[str], here: str, *, main: bool) -> bool:
    """Whether a git command moves, renames or deletes the branch ``main``, from any
    worktree; in main's checkout (``main``), whether a fetch writes a local branch."""
    words = [a for a in args if not a.startswith("-")]
    long = {a for a in args if a.startswith("--")}
    short = {c for a in args if a.startswith("-") and a not in long for c in a[1:]}
    if sub == "branch":
        if short & {"d", "D"} or "--delete" in long:
            return "main" in words
        if short & {"m", "M"} or "--move" in long:
            return "main" in words or (main and len(words) == 1)
        if short & {"c", "C"} or "--copy" in long:
            return words[-1:] == ["main"]
        return ("f" in short or "--force" in long) and words[:1] == ["main"]
    if sub in ("checkout", "switch"):
        makes = ("-B", "-C", "--force-create")
        return any(a in makes and b == "main" for a, b in itertools.pairwise(args))
    if sub in ("update-ref", "symbolic-ref"):
        return "refs/heads/main" in words[:1] or "refs/heads/main" in here
    if sub == "fetch":
        into = [w.split(":", 1)[1] for w in words[1:] if ":" in w]
        local = [w for w in into if w and not w.startswith(("refs/remotes/", "refs/t"))]
        return any(main or w in ("main", "refs/heads/main") for w in local)
    return False


# -- GitHub --------------------------------------------------------------------------


def _gh(_: Step, command: Command) -> str | None:
    """A change on GitHub that goes past the merge. Reading is free."""
    if command.name != "gh":
        return None
    words = command.words[1:]
    what = [w for w in words if not w.startswith("-")][:2]
    if what[:1] == ["api"]:
        return _WROTE if _api_writes(words, command.here or "") else None
    if what == ["pr", "merge"]:
        return _PUSHED
    if what[:1] == ["repo"] and what[1:] and what[1] in _REPO_WRITES:
        return _WROTE
    if (
        what[:1] == ["ruleset"]
        and what[1:]
        and what[1] not in ("list", "view", "check")
    ):
        return _WROTE
    return None


_REPO_WRITES = ("edit", "delete", "rename", "archive", "unarchive", "sync")
_WROTE = (
    "GitHub is not changed by hand: main moves by `slice-kit merge`, its rules by the"
    " owner. Reading (`gh api <path>`) is free"
)
_FIELDS = re.compile(r"-[fF]|--(?:raw-)?field\b|--input\b")


def _api_writes(words: list[str], here: str) -> bool:
    method = ""
    for k, w in enumerate(words):
        if w in ("-X", "--method"):
            method = "".join(words[k + 1 : k + 2])
        elif w.startswith(("-X", "--method=")):
            method = w.removeprefix("--method=").removeprefix("-X").removeprefix("=")
    if "graphql" in words:  # every question is a POST there
        return "mutation" in " ".join([*words, here])
    if method:
        return method.upper() not in ("GET", "HEAD")
    return any(_FIELDS.match(w) for w in words)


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
            by_name = by_name or fed.name == "ps"
            by_name = by_name or (
                fed.name == "pgrep" and not _of_a_parent(fed.words[1:])
            )
            fed = fed.fed
    if by_name:
        return (
            "a program is not stopped by its name (others run the same one): keep the"
            " number as you start it (`cmd & echo $! > my.pid`), then `kill <number>`;"
            " its children are `pgrep -P <number>`"
        )
    return None


_PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
#: The options that take no value: with any other, a value could pass for a package.
_UV_FLAGS = ("--force", "-v", "--verbose", "-q", "--quiet", "--no-progress")


def _uv(step: Step, command: Command) -> str | Ask | None:
    if command.name != "uv" or _words_with(command, "--help", "-h"):
        return None
    words = [w for w in command.words[1:] if not w.startswith("-")]
    if not (words[:1] == ["cache"] and words[1:2] and words[1] in ("clean", "prune")):
        return None
    names = words[2:]
    if (
        words[1] == "clean"
        and names
        and _may_ask(step, command)
        and all(len(alt) == 1 for alt in command.alts)
        and all(map(_PACKAGE.fullmatch, names))
        and all(w in _UV_FLAGS for w in command.words[1:] if w.startswith("-"))
    ):
        forced = (
            " (`--force`: also while it is in use)"
            if "--force" in command.words
            else ""
        )
        return Ask(
            "this clears these packages out of the shared cache, which programs run"
            f" from{forced}: {', '.join(names)}"
        )
    return "the package cache is in use by programs that run from it: leave it"


def _index(_: Step, command: Command) -> str | None:
    words = command.words
    name = command.name
    if words[1:2] == ["-m"] and words[2:3]:
        name = words[2].rsplit(".", 1)[-1].replace("_", "-")
    if "python" in command.wraps:  # its `env=` is not read
        return None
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
    """Which ``dev-guards`` command this RUNS: ``pass``, ``verdict``, ``install`` ...

    A command that reads, checks or commits the guards' files runs none of them."""
    words = command.words
    if command.name == "dev-guards":
        return words[1] if len(words) > 1 else ""
    if not (command.name.startswith("python") or command.name.endswith(".py")):
        return ""
    how, at = python_runs(words)
    found = re.search(r"_guards[./](\w+?)(?:\.py)?$", words[at])
    if how not in ("file", "module") or not found:
        return ""
    if found.group(1) == "cli":
        return words[at + 1] if at + 1 < len(words) else ""
    return _MODULES.get(found.group(1), "")


def _guards(step: Step, command: Command) -> str | None:
    what = own_command(command)
    kind = str(step.event.get("agent_type") or "")
    if what in _CHECKER and kind != "method-checker":
        return f"`dev-guards {what}` is the method checker's word alone: launch one"
    if what == "install" and step.event.get("agent_id"):
        return "the hooks are installed by the coordinator alone"
    code, _, file = _python(command)
    elsewhere = file or FOLDER_VAR in code or FOLDER_VAR in command.sets
    if elsewhere or "_guards" not in code:
        return None
    from .pycode import read

    uses = read(code, None, []).uses  # what it runs, not what its texts say
    if ".State(...)" in uses:  # one of a folder it names
        return None
    if any(map(_OWN_MEMORY.search, uses)) and any(map(_REMEMBERS.search, uses)):
        return (
            "the guards' memory is written by the guards alone (to try something:"
            f" `{FOLDER_VAR}=<a folder of your own>`)"
        )
    return None


def _python(command: Command) -> tuple[str, list[str], str | None]:
    """The Python a command runs as far as it can be seen, the arguments it gets and the
    file it stands in; "" for another program."""
    words = command.words
    if not words or not (command.name.startswith("python") or command.code is not None):
        return "", [], None
    if command.code is not None:
        how, at = python_runs(words)
        at = at if command.name.startswith("python") else 0
        return command.code, words[at + 1 :], command.path(words[at]) or words[at]
    how, at = python_runs(words)
    if how == "code" and at < len(words):
        return words[at], words[at + 1 :], command.file
    if how == "stdin" and command.here:
        return command.here, words[at + 1 :], command.file
    return "", [], None


def _in_its_folder(
    words: list[tuple[str, ...]] | None, main: str
) -> list[tuple[str, ...]] | None:
    """A git command of Python's with its list laid open, where the folder it acts in
    can be read: every ``-C`` a whole path the text settles. Else ``None``, and it is
    judged as it was, in the folder of the program that starts it."""
    # imported here, so that this change stands without the one that imports it above
    from .shell import MOST as MOST_WAYS

    elsewhere = ("--git-dir", "--work-tree", "core.worktree")
    if not words or any(
        w.casefold().startswith(elsewhere) for alt in words for w in alt
    ):
        return None
    got = list(words)
    for k, alt in enumerate(words[:-1]):
        if alt != ("-C",):
            continue
        folders = words[k + 1]
        if len(folders) >= MOST_WAYS or any("$" in f or f[:1] != "/" for f in folders):
            return None
        # a worktree on disk shares main's branches, stash and settings: no copy
        if any(os.path.isfile(f"{tree_of(f)}/.git") for f in folders):  # noqa: PTH113
            return None
        # main's checkout in other letters is main's checkout
        folders = [
            main
            if os.path.isdir(tree_of(f)) and os.path.samefile(tree_of(f), main)  # noqa: PTH112, PTH121
            else f
            for f in folders
        ]
        # one of them may be main's: that one is judged
        got[k + 1] = tuple(sorted(folders, key=lambda f: tree_of(f) != main))
    return got


#: A script or line with one of these may make a folder of its own lead into the
#: repository: its git commands are judged as they were.
_LEADS_BACK = re.compile(
    r"\b(?:worktree|symlink(?:_to)?|GIT_(?:COMMON_)?DIR|GIT_WORK_TREE)\b"
)


def _no_way_back(command: Command, code: str) -> bool:
    return not any(_LEADS_BACK.search(text) for text in (code, *command.sets))


def _told(
    command: Command, main_checkout: str
) -> tuple[list[Command], list[str], bool]:
    """What a piece of Python does, as commands (a folder it deletes is an ``rm -r``),
    the files it writes, and whether that is all of them."""
    code, argv, file = _python(command)
    if not _TELLING.search(code):
        return [], [], False
    from .pycode import read

    got = read(code, command.dir, argv, command.sets)
    out: list[Command] = []

    def one(alts: list[tuple[str, ...]], where: tuple[str, ...] | None) -> None:
        inner = Command()
        inner.dir = command.path(where[0]) if where else command.dir
        inner.sets, inner.file, inner.wraps = command.sets, file, ["python"]
        inner.alts = alts
        out.append(inner)

    for path in got.deletes:
        one([("rm",), ("-r",), path], None)
    main = tree_of(main_checkout)
    alone = _no_way_back(command, code)
    for k, (words, where) in enumerate(got.programs):
        head = words[0][0].rsplit("/", 1)[-1]
        spliced = got.spliced.get(k) if alone and head == "git" else None
        laid = _in_its_folder(spliced, main)
        if head in _STARTED or (head == "gh" and not file):
            one(laid or words, where)
    for text, where in got.texts:
        place = command.path(where[0]) if where else command.dir
        for inner in commands(text, place):
            inner.file = inner.file or file
            inner.wraps.append("python")
            out.append(inner)
    paths = [command.path(w) for alt in got.writes for w in alt]
    settled = [p for p in paths if p and "$" not in p]
    return out, settled, bool(paths) and len(settled) == len(paths)


# -- main's files --------------------------------------------------------------------


def _onto(command: Command) -> list[str]:
    """The files a command changes, moves or takes away: a folder only where the command
    takes it whole."""
    words, name = command.words, command.name
    got = [command.path(w) for w in command.writes]
    plain = [w for alt in command.alts[1:] for w in alt if not w.startswith("-")]
    paths = [command.path(w) for w in plain]
    if name in ("rm", "unlink"):
        got += paths
    elif name in ("tee", "truncate", "chmod", "patch", "ed") or (
        name in ("sed", "perl") and _short(command, "i")
    ):
        got += [p for p in paths if p and not _folder(p)]
    elif name in ("mv", "cp", "ln", "install", "rsync", "ditto") and len(plain) > 1:
        into = paths[-1]
        if into and _folder(into):
            whole = name == "rsync" and words[-2].endswith("/")
            got += [into] if whole else [f"{into}/{_last(w)}" for w in plain[:-1]]
        else:
            got.append(into)
        got += paths[:-1] if name == "mv" else []
    return [p for p in got if p]


def _last(word: str) -> str:
    return word.rstrip("/").rsplit("/", 1)[-1]


def tracked(paths: list[str], main: str) -> str | None:
    """The first file of main's checkout that git tracks among these, by its path."""
    inside = []
    for path in paths:
        if path.startswith(main + "/") and "$" not in path:
            full = os.path.realpath(path)
            if full.startswith(main + "/") and "/.git/" not in full + "/":
                inside.append(full[len(main) + 1 :])
    if not inside:
        return None
    import subprocess

    ran = subprocess.run(
        ["git", "-C", main, "ls-files", "-z", "--", *inside],
        capture_output=True,
        text=True,
        check=False,
    )
    return ran.stdout.partition("\0")[0] or None


def _main_file(settings: dict, paths: list[str]) -> str | None:
    main = tree_of(settings["main"])
    held = tracked(paths, main)
    return f"{held} in {main}: {_BY_THE_MERGE.format(main=main)}" if held else None


RULES = (_delete, _git, _gh, _stops, _uv, _index, _guards)

EXAMPLES = (
    ("refuse", "Bash", {"command": "cd / && rm -rf usr"}),
    ("refuse", "Bash", {"command": "nice -n 10 sh -c 'git stash'"}),
    ("refuse", "Bash", {"command": "git -C {main} commit -qam x"}),
    ("refuse", "Edit", {"file_path": "{main}/mtg-utils/a.py"}),
    ("ask", "Write", {"file_path": "{main}/.claude/settings.local.json"}),
    ("ask", "Edit", {"file_path": "{main}/.claude/settings.local.json"}),
    ("pass", "Bash", {"command": "echo 'never rm -rf /' && T=$(mktemp -d); rm -r $T"}),
)


# -- what the owner is asked ---------------------------------------------------------

#: Programs whose every path is written or removed, and those that write the last one.
_ALL = frozenset(
    "rm unlink tee truncate touch chmod chflags patch ed mv".split()  # noqa: SIM905
)
_LAST = frozenset(["cp", "ln", "install", "rsync", "ditto"])
_GIT_WRITES = frozenset(["checkout", "restore", "apply", "rm", "mv", "am"])


def _guarded(path: str | None, main: str, settings: dict) -> str | None:
    """What a path is, where only the owner lets it be written."""
    if not path:
        return None
    full, home = os.path.realpath(path), os.path.realpath(folder())
    if re.search(r"/\.claude/settings[^/]*\.json$", path):
        job = "/.claude/jobs/" in path  # a made-up project, to try something
        made_up = job or any(full.startswith(f"{t}/") for t in settings["temporary"])
        if full.startswith(f"{main}/") or not made_up:
            return "Claude Code's settings"
        return None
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


def _only_reads(command: Command) -> bool:
    """Python typed with its command, in which nothing can be seen to write. A file it
    runs is not looked into here."""
    if not command.name.startswith("python"):
        return False
    how, at = python_runs(command.words)
    if how == "code" and at < len(command.words):
        code = command.words[at]
    elif how == "stdin" and command.here:
        code = command.here
    else:
        return False
    from .pycode import only_reads

    return only_reads(code)


def _asks(
    settings: dict, command: Command, more: list[str], *, every: bool
) -> str | None:
    """``more``: the files its Python writes, ``every``: no other can be meant."""
    main = tree_of(settings["main"])
    home = os.path.realpath(folder())
    for path in [*_written(command), *more]:
        what = _guarded(path, main, settings)
        if what:
            return f"this writes {what} ({path})"
    if not every and command.name.startswith(("python", "node", "ruby", "perl")):
        code = command.here or " ".join(command.words[1:])
        for mark in (".claude/settings", home, f"{main}/mtg-utils/src/mtg_utils/_gu"):
            at = code.find(mark)
            if at >= 0 and _CODE_WRITES.search(code[at:]):
                if _only_reads(command):
                    break
                return f"this code writes near `{mark}`"
    return None


def guard(event: dict, state: State, settings: dict) -> Refuse | None:
    if event["tool_name"] in ("Write", "Edit", "NotebookEdit"):
        given = event["tool_input"]
        path = str(given.get("file_path") or given.get("notebook_path") or "")
        why = _main_file(settings, [path])
        if why:
            return Refuse(why)
        what = _guarded(path, tree_of(settings["main"]), settings)
        return Ask(f"this writes {what} ({path})") if what else None
    asks: list[str] = []  # any refusal wins over every one of these
    step = Step(event, state, settings)
    for command in parsed(event):
        inside, writes, every = _told(command, settings["main"])
        for one in [command, *inside]:
            for rule in RULES:
                why = rule(step, one)
                if isinstance(why, Ask):
                    asks.append(why.why)
                elif why:
                    return Refuse(why)
        mine = (
            [] if _python(command)[2] else writes
        )  # a program's own files are its own
        why = _main_file(settings, [p for c in [command, *inside] for p in _onto(c)])
        why = why or _main_file(settings, mine)
        if why:
            return Refuse(why)
        wrote = _asks(settings, command, writes, every=every)
        asks += [wrote] if wrote else []
    return Ask("; and ".join(dict.fromkeys(asks))) if asks else None
