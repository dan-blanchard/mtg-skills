"""Guard 6, the commands: what nobody types here, whoever told him to.

A step is stopped only where it could make card numbers wrong without anyone noticing,
or destroy what cannot be made again; everything else goes through. It is judged by its
own words (``shell.py``), never by what a script or a program holds: a text that says
"never `rm -rf`" passes, and so does the program that does it.

What only the owner allows is put to him (``Step.put``): a delete outside the work
folders or on the keep list, the shared package cache, a pull request, the guards' own
files. The main session alone asks, with one plain command; an agent is told what to do
instead.
"""

from __future__ import annotations

import itertools
import os
import re
import subprocess
import time
from collections.abc import Callable
from fnmatch import fnmatchcase
from functools import cached_property

from .config import Ask, Refuse, parsed
from .launch import tree_of
from .shell import Command, roots_of
from .state import State, folder

GUARD = "command"

_CACHES = frozenset(
    ["__pycache__", ".ruff_cache", ".pytest_cache", ".mypy_cache", ".hypothesis"]
)
#: What is made again in any checkout of this repo but main's.
_REMADE = frozenset([".venv", "node_modules", "dist", "build"])
#: git's own options that take a value, before the subcommand.
_GIT_TAKES = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path")
_COMMIT_TAKES = "mFCctuS"
#: What makes a commit, and so runs git's commit check or skips it.
_COMMITS = ("commit", "cherry-pick", "merge", "rebase", "revert", "am")
_CHECKER = ("pass", "verdict")
_MODULES = {"passes": "pass", "methods": "verdict", "install": "install"}
_INDEX = ("deck-tune", "build-signals-index")
#: (``pgrep -P <number>`` alone lists one program's children: no name in it.)
_LISTS_PROGRAMS = re.compile(
    r"\$\(\s*(?:pgrep\b(?!\s+-P\s+\S+\s*(?:2>/dev/null\s*)?\))|ps\b.*\|)", re.DOTALL
)
#: What makes a typed line more than one plain command (a ``>`` is told apart).
_SEVERAL = re.compile(r"[;&|<`\n]|\$\(")
#: How long the size of what would go is looked for, in seconds.
_LOOK = 2.0


class Step:
    """What is about to be done, by whom, with what is allowed."""

    def __init__(self, event: dict, settings: dict) -> None:
        self.settings = settings
        self.main = tree_of(settings["main"])
        self.agent = str(event.get("agent_id") or "")
        self.kind = str(event.get("agent_type") or "")
        text = str(event["tool_input"].get("command") or "").strip()
        typed = parsed(event) if text else []
        self.redirects = any(c.writes for c in typed)
        asks = event.get("permission_mode") != "bypassPermissions"
        self.alone = asks and not (_SEVERAL.search(text) or typed[1:])

    @cached_property
    def clean(self) -> list[list[str]]:
        """The work folders, each by its parts."""
        return [_parts(entry) for entry in self.settings["clean"]]

    @cached_property
    def keep(self) -> list[list[str]]:
        """What cannot be made again, and the guards' own memory."""
        return [_parts(entry) for entry in [*self.settings["keep"], str(folder())]]

    def put(
        self,
        what: str,
        instead: str,
        said: Callable[[], list[str]],
        *,
        writes: bool = False,
    ) -> Refuse:
        """What only the owner allows: a question from the main session, in three lines
        (what happens, how big it is, whether it can be made again). An agent is
        refused: ``instead`` is what it does. A refusal opens with ``what`` it means.
        ``writes``: a redirect may be."""
        if self.agent:
            return Refuse(f"{what}: {instead}")
        if not self.alone or (self.redirects and not writes):
            return Refuse(
                f"{what}: this needs the owner's yes: send it alone, as one plain"
                " command (no"
                " `;`, `&&`, pipe, `$(...)` or redirect), in a mode that asks him"
            )
        return Ask("\n".join(said()))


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


def _folder(path: str) -> bool:
    return os.path.isdir(path)  # noqa: PTH112


def _parts(entry: str) -> list[str]:
    """An entry of ``clean`` or ``keep`` by its parts: ``*`` stands for any one name."""
    path = os.path.expanduser(os.path.expandvars(entry))  # noqa: PTH111
    return os.path.realpath(path).split("/")


def _like(path: list[str], entry: list[str]) -> bool:
    """Whether two paths are one, or one lies in the other. Either may hold a pattern
    (``**``: any depth); the disk of a Mac tells no capitals apart."""
    for a, b in zip(path, entry, strict=False):
        if a == "**":
            return True
        low, other = a.casefold().replace("[^", "[!"), b.casefold()
        if not (low == other or fnmatchcase(other, low) or fnmatchcase(low, other)):
            return False
    return True


def _in_work(path: str, step: Step) -> bool:
    """Whether a path lies below one of our work folders, and not in what another
    project's sessions keep under ``/tmp/claude-<number>/``."""
    parts = path.split("/")
    held = re.match(r"(?:/private)?/tmp/", path)
    at = held.group().count("/") if held else 0
    if at and (parts[at].startswith("claude-") or fnmatchcase("claude-0", parts[at])):
        project = "".join(parts[at + 1 : at + 2])
        ours = re.sub(r"[^A-Za-z0-9]", "-", step.main)
        if project != ours and project[:1] in ("", *"-*?["):
            return False
    return any(
        len(parts) > len(e) and all(map(fnmatchcase, parts, e)) for e in step.clean
    )


def _kept(path: str, step: Step) -> bool:
    """Whether a path lies in what cannot be made again, or holds some of it."""
    return any(_like(path.split("/"), entry) for entry in step.keep)


def _remade(path: str, step: Step) -> bool:
    """Whether a path is a tool's cache, or lies in what a checkout makes again."""
    if path.rsplit("/", 1)[-1] in _CACHES:
        return True
    top = tree_of(path)
    return (
        top != step.main
        and _ours(top, step.main)
        and not _REMADE.isdisjoint(path[len(top) :].split("/"))
    )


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


def _tree(path: str, step: Step) -> bool:
    """Whether a path lies in a worktree of this repo: git holds what counts there."""
    top = tree_of(path.partition("*")[0].rpartition("/")[0] or "/")
    return top != step.main and _ours(top, step.main)


def _by_pattern(command: Command) -> list[str]:
    """What a command deletes file by file by a pattern."""
    if command.name == "find" and _words_with(command, "-delete"):
        return [f"{root}/**" for root in roots_of(command)]
    if command.name in ("rm", "unlink"):
        return [w for a in command.alts[1:] for w in a if set(w) & set("*?[")]
    return []


def _delete(step: Step, command: Command) -> Refuse | None:
    """A delete of whole folders: free in a work folder, but for the keep list. One by a
    pattern is refused on the keep list and outside the work folders and worktrees."""
    asked: list[str] = []
    for word in _by_pattern(command) if _deletes(command) is None else ():
        path = command.path(word)
        if path is None or "$" in path or _tree(path, step):
            continue
        if _kept(path, step) or not _in_work(path, step):
            return Refuse(_UNTOLD.format("", word))
    for word in [w for alt in _deletes(command) or () for w in alt]:
        path = command.path(word)
        if path is None or word[:1] in "*?[":
            return Refuse(_UNTOLD.format("recursive ", word))
        head, _, last = path.partition("$")[0].rpartition("/")
        if "$" in path:  # unset, it would be the folder whole
            path = os.path.realpath(head or "/")
        elif word.endswith("/"):  # a link is followed
            path = os.path.realpath(path)
        else:
            path = f"{os.path.realpath(head or '/').rstrip('/')}/{last}"
        names = path.rstrip("/").split("/")
        told = next((k for k, n in enumerate(names) if set(n) & set("*?[")), None)
        stands = "/".join(names[:told]) or "/"
        if not _folder(stands) or os.path.islink(stands):  # noqa: PTH114
            continue  # nothing is there, or a single file
        if any(len(names) <= len(e) and _like(names, e) for e in step.clean):
            return Refuse(f"`{word}` takes a whole work folder: name what is in it")
        if _remade(path, step) or (_in_work(path, step) and not _kept(path, step)):
            continue
        if (told is not None or "$" in word) and not (step.agent and _kept(path, step)):
            return Refuse(_UNTOLD.format("recursive ", word))
        asked.append(path)
    if not asked:
        return None
    return step.put(_names(asked), _NOT_YOURS, lambda: _what_goes(asked, step))


_UNTOLD = (
    "a {}delete of `{}`, which this command does not tell: name the full path"
)
_NOT_YOURS = "not yours to delete: name it in your hand-back"


def _names(paths: list[str]) -> str:
    home = os.path.expanduser("~")  # noqa: PTH111
    return ", ".join(re.sub(rf"^{re.escape(home)}(?=/)", "~", p) for p in paths)


def _what_goes(paths: list[str], step: Step) -> list[str]:
    kept = any(_kept(p, step) for p in paths)
    return [
        f"delete {_names(paths)} for good?",
        f"{_size(paths)}.",
        "It is on the list of what cannot be made again"
        if kept
        else "It lies outside the work folders: nothing says it can be made again",
    ]


def _size(paths: list[str]) -> str:
    """How many files lie there and how big they are, as far as a short look tells."""
    files, size, until = 0, 0, time.monotonic() + _LOOK
    for path in paths:
        for at, _, names in os.walk(path):
            for name in names:
                try:
                    size += os.lstat(f"{at}/{name}").st_size
                except OSError:
                    continue
                files += 1
            if time.monotonic() > until:
                return f"More than {files} files, {size / 1e9:.1f} GB"
    big = f"{size / 1e9:.1f} GB" if size > 1e9 else f"{size / 1e6:.1f} MB"
    return f"{files} file{'s' * (files != 1)}, {big}"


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
    main = step.main
    if sub == "clone" or not _ours(git.dir, main):
        return None
    if sub in _COMMITS and (
        any(s.startswith("core.hookspath") for s in git.sets)
        or any(
            "hookspath" in v.casefold()
            for k, vs in command.sets.items()
            if k.startswith("GIT_CONFIG")
            for v in vs
        )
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
    if in_main and sub == "reset" and not step.agent:
        return None if _to_githubs(main, args) else _SET_BACK.format(main=main)
    if (in_main and _changes(sub, args)) or _moves_main(sub, args, here, main=in_main):
        return f"`git {sub}` by hand: {_BY_THE_MERGE.format(main=main)}"
    hard = sub == "reset" and "--hard" in args
    if git.dir is None and (hard or (sub == "clean" and _changes(sub, args))):
        return f"`git {sub}` in a folder this command does not settle: `git -C <path>`"
    return None


_PUSHED = "nothing is pushed by hand: `slice-kit merge` moves main when it is green"
_BY_THE_MERGE = (
    "main and its checkout are changed by the merge alone. Work in a worktree"
    " (`git -C {main} worktree add <path> -b <branch> main`), then `slice-kit merge`"
)
_SET_BACK = (
    "main's checkout goes back to GitHub's version, and to nothing else, by two steps"
    " sent one after the other: `git -C {main} branch stray/<a name> main`, then"
    " `git -C {main} reset --keep origin/main` (`git -C {main} fetch origin` before,"
    " where that is not what the last fetch brought)"
)


def _to_githubs(main: str, args: list[str]) -> bool:
    """Whether a reset sets main's checkout to what the last fetch brought from GitHub,
    while another branch holds the commit it leaves."""

    def ask(*words: str) -> str:
        ran = subprocess.run(
            ["git", "-C", main, *words], capture_output=True, text=True, check=False
        )
        return ran.stdout.strip()

    to = [a for a in args if a not in ("--keep", "-q", "--quiet")]
    theirs = ask("rev-parse", "-q", "--verify", "refs/remotes/origin/main")
    if "--keep" not in args or len(to) != 1 or not theirs:
        return False
    try:
        with open(f"{main}/.git/FETCH_HEAD", encoding="utf-8") as f:  # noqa: PTH123
            fetched = any(
                line.startswith(theirs) and "\tbranch 'main' of " in line for line in f
            )
    except OSError:
        return False
    refs = ("--format=%(refname)", "refs/heads", "refs/remotes/origin/main")
    held = set(ask("for-each-ref", "--contains=HEAD", *refs).split())
    return (
        fetched
        and ask("rev-parse", "-q", "--verify", f"{to[0]}^{{commit}}") == theirs
        and ask("symbolic-ref", "-q", "HEAD") == "refs/heads/main"
        and held > {"refs/heads/main"}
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


def _gh(step: Step, command: Command) -> str | Refuse | None:
    """A change on GitHub that goes past the merge. Reading is free."""
    if command.name != "gh":
        return None
    words = command.words[1:]
    what = [w for w in words if not w.startswith("-")][:2]
    if what[:1] == ["api"]:
        return _WROTE if _api_writes(words, command.here or "") else None
    if what == ["pr", "merge"]:
        n = next((w for w in words if w.isdigit()), "")
        return step.put(f"`gh pr merge {n}`", _PUSHED, lambda: _pull(n)) if n else _PUSHED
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


def _pull(n: str) -> list[str]:
    """The question about a pull request; its size where GitHub says it in time."""
    fields = "title,changedFiles,additions,deletions"
    of = "[.title, .changedFiles, .additions, .deletions] | map(tostring)[]"
    try:
        ran = subprocess.run(
            ["gh", "pr", "view", n, "--json", fields, "--jq", of],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        title, files, more, less = ran.stdout.strip().split("\n")
        size = f"{title}: {files} files, {more} lines more, {less} less."
    except (OSError, subprocess.SubprocessError, ValueError):
        size = f"Its size could not be read (`gh pr view {n}`)."
    return [
        f"merge pull request {n} into GitHub's main, past `slice-kit merge`?",
        size,
        "A revert takes it back; its cards are in every number until then",
    ]


def commits_in(command: Command) -> str | None:
    """The folder a command makes commits in, if it makes any."""
    if command.name != "git":
        return None
    git = _Git(command)
    return git.dir if git.sub in _COMMITS else None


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


def _uv(step: Step, command: Command) -> Refuse | None:
    if command.name != "uv" or _words_with(command, "--help", "-h"):
        return None
    words = [w for w in command.words[1:] if not w.startswith("-")]
    if words[:1] != ["cache"] or words[1:2] not in (["clean"], ["prune"]):
        return None
    what = " ".join(words[2:]) or "everything" * (words[1] == "clean") or "what is old"
    cache = os.environ.get("UV_CACHE_DIR") or os.path.expanduser("~/.cache/uv")  # noqa: PTH111
    return step.put(
        f"`uv cache {words[1]}`",
        "the package cache is in use by programs that run from it: leave it",
        lambda: [
            f"clear uv's package cache of {what}?",
            f"The whole cache: {_size([cache])}.",
            "uv fetches it again when asked; a program that runs from it now breaks",
        ],
    )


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
    """Which ``dev-guards`` command this RUNS: ``pass``, ``verdict``, ``install`` ...

    A command that reads, checks or commits the guards' files runs none of them."""
    words = command.words
    if command.name == "dev-guards":
        return words[1] if len(words) > 1 else ""
    at = 0
    if command.name.startswith("python"):
        at = next((k for k, w in enumerate(words) if k and w[:1] != "-"), 0)
    found = re.search(r"_guards[./](\w+?)(?:\.py)?$", words[at] if words else "")
    if not found or (at and words[at - 1].endswith("c")):
        return ""
    if found.group(1) == "cli":
        return words[at + 1] if at + 1 < len(words) else ""
    return _MODULES.get(found.group(1), "")


def _guards(step: Step, command: Command) -> str | None:
    what = own_command(command)
    if what in _CHECKER and step.kind != "method-checker":
        return f"`dev-guards {what}` is the method checker's word alone: launch one"
    if what == "install" and step.agent:
        return "the hooks are installed by the coordinator alone"
    if what == "install" and "--settings" in command.words:
        # it rewrites the work folders and the keep list: loosening is the owner's
        return step.put(
            "`dev-guards install --settings`",
            "",  # an agent was refused above
            lambda: [
                f"change what the guards let go, by `{' '.join(command.words)}`?",
                "It rewrites the work folders and the list of what is kept",
                "No copy of the old list is kept",
            ],
        )
    return None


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


def _tracked(paths: list[str], main: str) -> str | None:
    """The first file of main's checkout that git tracks among these, by its path."""
    inside = []
    for path in paths:
        if path.startswith(main + "/") and "$" not in path:
            full = os.path.realpath(path)
            if full.startswith(main + "/") and "/.git/" not in full + "/":
                inside.append(full[len(main) + 1 :])
    if not inside:
        return None
    ran = subprocess.run(
        ["git", "-C", main, "ls-files", "-z", "--", *inside],
        capture_output=True,
        text=True,
        check=False,
    )
    return ran.stdout.partition("\0")[0] or None


def _files(step: Step, paths: list[str]) -> str | Refuse | None:
    """A file git tracks in main's checkout, or one of the guards' own, written."""
    held = _tracked(paths, step.main)
    if held:
        return f"{held} in {step.main}: {_BY_THE_MERGE.format(main=step.main)}"
    for path in paths:
        what = _guarded(path, step)
        if what:
            back = "Git brings it back" if "code" in what else "No copy of it is kept"
            said = [
                f"change or delete {', '.join(dict.fromkeys(paths))}?",
                f"It is {what}, and decides what they stop.",
                back,
            ]
            instead = f"{what}: the owner's. Name the change in your hand-back"
            one = len(paths) == 1
            return step.put(path, instead, lambda said=said: said, writes=one)
    return None


def _guarded(path: str, step: Step) -> str | None:
    """What a path is, where only the owner lets it be written."""
    full, home, main = os.path.realpath(path), os.path.realpath(folder()), step.main
    if re.search(r"/\.claude/settings[^/]*\.json$", path):
        made_up = _in_work(full, step) and not full.startswith(f"{main}/")
        return None if made_up else "Claude Code's settings"
    if full == home or full.startswith(home + "/"):
        return "the guards' memory and limits"
    if full.startswith(f"{main}/") and "/_guards" in full:
        return "the guards' own code in the main checkout"
    if full in (f"{main}/.git/config", f"{main}/.git/hooks"):
        return "git's own settings"
    return None


def _writes(step: Step, command: Command) -> str | Refuse | None:
    wrote = _onto(command)
    return _files(step, wrote) if wrote else None


RULES = (_writes, _delete, _git, _gh, _stops, _uv, _index, _guards)

EXAMPLES = (
    ("refuse", "Bash", {"command": "cd / && rm -rf usr"}),
    ("refuse", "Bash", {"command": "nice -n 10 sh -c 'git stash'"}),
    ("refuse", "Bash", {"command": "git -C {main} commit -qam x"}),
    ("refuse", "Edit", {"file_path": "{main}/mtg-utils/a.py"}),
    ("ask", "Write", {"file_path": "{main}/.claude/settings.local.json"}),
    ("ask", "Edit", {"file_path": "{main}/.claude/settings.local.json"}),
    ("ask", "Bash", {"command": "rm -r /usr/bin"}),
    ("refuse", "Bash", {"command": "rm -r /usr/bin; ls"}),
    ("pass", "Bash", {"command": "echo 'never rm -rf /' && T=$(mktemp -d); rm -r $T"}),
)


def guard(event: dict, _: State, settings: dict) -> Refuse | None:
    step = Step(event, settings)
    if event["tool_name"] in ("Write", "Edit", "NotebookEdit"):
        given = event["tool_input"]
        path = str(given.get("file_path") or given.get("notebook_path") or "")
        said = _files(step, [path]) if path else None
        return Refuse(said) if isinstance(said, str) else said
    asked = None  # a refusal beats a question, wherever in the line it stands
    for command in parsed(event):
        for rule in RULES:
            said = rule(step, command)
            if isinstance(said, str):
                if rule is not _writes and said[:1] != "`":  # those name it
                    said = f"`{' '.join(command.words)[:60]}`: {said}"
                return Refuse(said)
            if isinstance(said, Ask):
                asked = asked or said
            elif said:
                return said
    return asked
